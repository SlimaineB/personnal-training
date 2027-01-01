# Version condensée : Low-Latency Networking & Kernel Bypass

Ce parcours essentiel demande entre 2 et 4 heures de lecture active et de prise de notes. Chaque chapitre condense un module du cours complet, avec les définitions, les ordres de grandeur et les pièges qui reviennent le plus souvent. Pour les manipulations guidées, les quiz et les corrigés, suivez les liens « Approfondir » vers les sections précises du cours complet.

## Avant de commencer : les idées simples qui portent tout le cours

Ce cours parle d'un serveur qui reçoit des données d'un marché et doit envoyer des ordres le plus vite possible. Pour comprendre le reste, trois mots suffisent :

- **Latence** : combien de temps un message met pour aller d'un point A à un point B. Exemple : un ordre part à 10 h 00 min 00 s 000 ms et son acquittement revient à 10 h 00 min 00 s 000,2 ms : la latence est de 200 µs.
- **Débit** : combien de messages passent par seconde. Exemple : 100 000 ticks par seconde.
- **Jitter** : à quel point la latence varie. Un système qui répond toujours en 150 µs est plus exploitable qu'un système qui répond en 100 µs en moyenne mais 800 µs une fois sur dix.

Imaginez une livraison : préparer un colis prend cinq minutes, mais si deux cents colis attendent devant l'ouvrier, le client attendra des heures. En réseau, c'est pareil : **le temps total est la somme du temps de traitement et des temps d'attente dans les files**. C'est pour cela que le cours parle tant de *rings*, de *buffers* et de *queues* : votre application n'est souvent pas lente, ce sont les données qui attendent avant de lui parvenir.

Les quatre idées à garder en tête avant de plonger :

1. **Un paquet traverse une chaîne de files** : carte réseau, bus PCIe, mémoire, noyau, socket, application. Chaque étage peut ajouter du service **et** de l'attente.
2. **Un flux unique reste souvent sur un seul cœur** : la carte réseau répartit des flux (RSS), pas les paquets d'un même flux. Huit cœurs ne veulent pas dire huit cœurs pour un seul flux.
3. **Le noyau n'est pas obligatoire pour les paquets critiques** : le *kernel bypass* (DPDK, AF_XDP, Onload, RDMA) les traite en espace utilisateur. On gagne du temps, mais on prend en charge routage, sécurité et observabilité.
4. **On mesure des distributions, pas des moyennes** : le p99, le p999 et la charge ouverte révèlent les attentes que la moyenne cache.

### Les mots à connaître (mini-lexique)

| Mot | Ce que ça veut dire simplement | Image |
|---|---|---|
| **NIC** | La carte réseau | Le quai de déchargement |
| **DMA** | La carte écrit dans la mémoire sans demander au CPU | Un chariot autonome vers l'entrepôt |
| **Ring** | Tableau circulaire de fiches qui pointent vers les paquets | Un tapis roulant avec des fiches de dépôt |
| **IRQ / MSI-X** | Sonnette qui réveille un cœur du CPU | Le carillon d'une file précise |
| **NAPI** | Après la première sonnette, le noyau vide le ring en boucle | L'agent qui vide le tapis sans resonner |
| **RSS / RETA** | Hash des en-têtes et table qui choisit la file | Le répartiteur de colis |
| **NUMA** | Chaque processeur a sa mémoire proche et sa mémoire distante | Deux entrepôts séparés par un couloir |
| **Socket** | La boîte aux lettres de votre application | Une boîte postale |
| **Kernel bypass** | Traiter les paquets sans traverser la pile du noyau | Un coursier dédié qui évite le centre de tri |
| **p99** | Le délai en dessous duquel tombent 99 % des mesures | Le pire 1 % des colis |
| **BDP** | Débit × RTT : les octets à garder « en vol » | Le nombre de camions nécessaires sur la route |

### Comment lire la suite

Chaque chapitre commence par un encadré **« Vue d'ensemble »** : lisez-le d'abord, même si le reste du chapitre vous paraît dense. Les schémas montrent le trajet et les files ; les formules et les commandes sont expliquées avec des exemples numériques. Enfin, chaque lien « Approfondir » mène à la section exacte du cours complet pour les manipulations et les quiz.

## 0. Les bases en 10 minutes : le trajet d'un paquet

Avant de parler budget et tuning, fixons une image commune. Un paquet qui arrive n'est pas « traité par le réseau » : il traverse une chaîne de composants matériels et logiciels, et **chaque flèche est une file d'attente potentielle**.

![Vue d'ensemble du trajet d'un paquet, en réception et en émission, avec les files d'attente possibles](assets/01-trajet-paquet.svg)

```text
 fibre ──► PHY/MAC ──► DMA vers RAM (ring + descripteurs)
                                 │
                     MSI-X (IRQ) ou polling
                                 ▼
                    pilote + NAPI ──► pile IP/TCP ──► socket
                                                        │
                                                        ▼
                                                 votre application
 émission : application -> send() -> qdisc -> ring Tx -> DMA -> NIC -> fibre
```

Le **DMA** (*Direct Memory Access*) permet à la NIC d'écrire le paquet en mémoire sans le CPU : le paquet est en RAM **avant** que le noyau ne le sache. Le **ring** est un tableau circulaire de **descripteurs** ; chaque descripteur pointe vers un buffer (souvent 2 Ko) et indique s'il est prêt. Si le CPU ne rend pas les descripteurs assez vite, le ring se remplit et la NIC jette des paquets. Un **petit ring** favorise la latence mais supporte mal les rafales ; un **grand ring** absorbe les rafales mais transforme un drop en millisecondes d'attente cachée.

Côté répartition, **RSS** calcule un hash sur le quadruplet source/destination et choisit une file via une table, la **RETA**. Chaque file a sa propre **IRQ MSI-X**, associée à un cœur. Conséquence essentielle : **un flux unique reste sur une seule file, donc sur un seul cœur** ; huit queues servent huit flux, pas un. **NAPI** évite la tempête d'IRQ : après la première sonnette, le pilote désactive l'IRQ et vide le ring par polling borné. Le **coalescing** regroupe plusieurs paquets avant de sonner (moins de CPU, plus de latence pour le premier) ; le **busy polling** fait attendre le thread sans sonnette (latence minimale, cœur occupé en permanence).

Côté mémoire, les **pages** de 4 Ko sont traduites par la **MMU** et mises en cache dans le **TLB** ; les **hugepages** (2 Mo ou 1 Go) réduisent les traductions manquées. En **NUMA**, la NIC et la mémoire sont rattachées à un socket : un buffer alloué et touché sur l'autre nœud coûte plus cher à chaque accès (**first-touch**). L'**IOMMU** traduit et protège les accès DMA ; il est indispensable au **VFIO**, qui donne à un processus utilisateur le contrôle d'une NIC pour faire du kernel bypass.

Enfin, les unités : un lien 10 Gbit/s transporte 1,25 Go/s ; un paquet de 64 octets occupe 84 octets sur le fil (20 octets de préambule/SFD/IFG), soit environ 14,88 Mpps à 10 Gbit/s, contre 0,81 Mpps pour des paquets de 1 500 octets. Le **BDP** (`débit × RTT`) donne la quantité d'octets à garder « en vol » : 10 Gbit/s × 80 µs = 100 000 octets.

Le **kernel bypass** consiste à traiter les paquets critiques en espace utilisateur sans traverser la pile du noyau : on supprime interruptions, copies et réveils, mais on perd le routage, le pare-feu, TCP prêt à l'emploi et les outils de capture. **DPDK** pilote la NIC entièrement en espace utilisateur (poll mode) ; **AF_XDP** partage des rings via un socket kernel ; **RDMA** écrit directement dans la mémoire d'une autre machine ; **Onload** imite les sockets ; **eBPF/XDP** filtre tôt dans le chemin ; **io_uring** accélère les I/O mais reste dans le noyau.

[Approfondir : les bases réseau et kernel indispensables →](cours-complet.html#p1-le-trajet-dun-paquet-vu-de-lexterieur)

## 1. Fondations : budget de latence et mesure honnête

### Vue d'ensemble

Mesurer la latence, c'est mesurer **combien de temps un message met**, pas seulement **combien de temps votre code met à le traiter**. Imaginez une livraison : préparer un colis prend cinq minutes, mais si deux cents colis attendent devant l'ouvrier, le client attend des heures. En réseau, les paquets attendent dans des files : ring de la carte, pile du noyau, buffer du socket, file de votre application.

- **Latence** = temps total ; **débit** = combien par seconde ; **jitter** = irrégularité.
- **Service vs attente** : optimiser le code ne sert à rien si 2 ms sont passées dans une file.
- **p99** : le temps en dessous duquel se situent 99 % des messages. C'est lui qui décide, pas la moyenne.
- **Charge ouverte** : on continue à envoyer à cadence fixe même quand le système ralentit, sinon on masque les pires latences (*coordinated omission*).

![Charge ouverte et charge fermée : en boucle ouverte, les envois continuent pendant un gel et la latence mesurée reste honnête](assets/07-charge-ouverte-fermee.svg)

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

[Approfondir : décomposer le chemin et poser un budget →](cours-complet.html#11-decomposer-le-chemin-et-poser-un-budget)

### 1.3 Files d'attente, loi de Little et intuition des percentiles

La **loi de Little** relie trois grandeurs observables : le nombre moyen d'éléments dans un système (`L`), le débit moyen (`λ`) et le temps moyen passé dans le système (`W`). Elle s'écrit `L = λ × W` et reste vraie pour tout système stable, sans hypothèse sur la forme des distributions. C'est un outil de contrôle de cohérence remarquable. Si une file de réception contient 4 Mo et que le débit est de 1,25 Go/s (10 Gbit/s), le temps moyen de vidange est de `4 Mo / 1,25 Go/s ≈ 3,2 ms`. Si l'application prétend traiter en 300 µs, il y a contradiction : soit le débit réel est plus faible, soit la file n'est pas vidée au rythme annoncé, soit la mesure ne couvre pas le même périmètre. La loi de Little ne prouve pas la cause, mais elle signale rapidement une incohérence.

La **théorie des files** explique pourquoi la latence explose quand l'utilisation approche 100 %. Notons `ρ` (rho) l'utilisation moyenne d'un serveur, égale au débit divisé par la capacité de service. Dans le modèle le plus simple, M/M/1 (arrivées de Poisson, temps de service exponentiel, un seul serveur, file infinie), l'attente moyenne en file vaut `Wq = ρ / (1 − ρ) × (1/μ)`, où `1/μ` est le temps de service moyen. Avec un service de 10 µs, une utilisation de 50 % donne 10 µs d'attente, mais 90 % donne déjà 90 µs, 95 % donne 190 µs et 99 % donne 990 µs. Chaque point d'utilisation gagné au-delà de 90 % coûte beaucoup plus cher que le précédent.

Le modèle M/D/1, où le temps de service est constant, divise environ l'attente par deux : 45 µs à 90 % au lieu de 90 µs. C'est une leçon d'ingénierie : réduire la **variance** du temps de service (préallocation, traitement sans allocation dynamique, lots de taille bornée) rapporte souvent plus qu'augmenter le débit nominal. Le modèle général M/G/1 montre que l'attente dépend du second moment du service : un composant à 10 µs de moyenne mais avec des pics à 100 µs coûte bien plus cher qu'un composant régulier à 12 µs.

En pratique, les files sont en cascade : ring de la carte réseau, file du noyau, socket, file applicative. Le p99 final reflète le premier étage saturé. C'est pourquoi mesurer la profondeur de chaque file et son débit est souvent plus instructif qu'un profil CPU. Une file qui contient 200 messages à 50 000 messages par seconde implique 4 ms d'attente, même si le traitement ne prend que 5 µs.

[Approfondir : mesurer des percentiles sans se tromper →](cours-complet.html#12-mesurer-des-percentiles-sans-se-tromper)

### 1.4 Mesurer sans se tromper : échantillon, charge ouverte et omission coordonnée

La précision d'un percentile dépend du nombre d'échantillons. Avec 1 000 observations, le p99 repose sur une dizaine de points et bouge fortement d'une fenêtre à l'autre. Pour un p999, il faut viser au moins `n ≥ 1000 / (1 − q)` observations dans la queue, soit de l'ordre d'un million d'échantillons pour une garantie sérieuse ; quelques dizaines de milliers donnent déjà un ordre de grandeur. Un p99 calculé minute par minute sur 6 000 messages est bruité ; un p99 horaire lisse un incident de 30 secondes. Le bon réflexe est de conserver les deux résolutions et de toujours afficher l'effectif à côté du percentile.

Le piège majeur est le **coordinated omission**, ou omission coordonnée. Un générateur en boucle **fermée** envoie une requête, attend la réponse, puis envoie la suivante. Si le système se fige pendant 100 ms, aucune requête n'est planifiée durant ce gel : les requêtes qui **auraient dû** partir ne sont jamais comptées, et la queue est sous-estimée de plusieurs ordres de grandeur. Exemple classique : une requête par milliseconde pendant une seconde, 900 réponses en 1 ms, puis un gel de 100 ms suivi de 100 requêtes en 1 ms. La mesure naïve annonce un p99 et un p999 de 1 ms. La mesure corrigée, qui part de la date d'émission prévue, montre des requêtes étagées jusqu'à environ 100 ms, avec un p99 autour de 10 ms et un p999 proche de 90 à 100 ms.

Le remède est la **charge ouverte** : le générateur planifie les envois à des instants fixes, `t_i = t_0 + i / λ`, indépendamment des réponses. Si le service ralentit, les requêtes continuent d'arriver et la file grandit, ce qui révèle la vraie dégradation. Il faut aussi vérifier que le générateur tient lui-même la cadence : mesurez son CPU, sa dérive d'émission et ses propres files. Un générateur qui s'effondre produit des chiffres aussi faux qu'un générateur en boucle fermée. Documentez toujours si un percentile est corrigé ou brut, et ne comparez jamais un chiffre corrigé avec un chiffre brut.

[Approfondir : TP 1, budget et percentiles →](cours-complet.html#13-tp-1-budget-et-percentiles)

### 1.5 Horloges, pièges statistiques et protocole minimal

Quatre domaines de temps cohabitent sur une machine : le **TSC** (Time Stamp Counter, compteur de cycles du processeur, dont il faut vérifier la constance et la synchronisation entre sockets), `CLOCK_MONOTONIC` (horloge monotone, adaptée aux durées locales), `CLOCK_REALTIME` (horloge murale, qui peut sauter lors d'un ajustement d'heure) et la **PHC** (PTP Hardware Clock, horloge matérielle de la carte réseau, détaillée au chapitre 5). Comparer deux temps issus de domaines différents sans conversion produit des latences négatives ou des distributions absurdes. Entre deux machines, l'erreur résiduelle de synchronisation fait partie du résultat : ±2 µs d'incertitude sur une mesure de 10 µs représente 20 % d'erreur, et sur 500 ns la mesure n'a plus de sens.

Les pièges statistiques classiques sont nombreux. **Moyenner des percentiles** n'a aucun sens : le p99 moyen de dix machines n'est pas le p99 global ; seuls des histogrammes fusionnables (HDRHistogram, DDSketch, t-digest, buckets identiques) permettent de recomposer une distribution. **Comparer des fenêtres différentes** ou des charges différentes conduit à des conclusions inverses. **Oublier le warm-up** (montée en charge initiale où le JIT, les caches et les connexions se stabilisent) fausse le début de la mesure. **Confondre corrélation et causalité** sur une courbe de latence peut faire attribuer un gain à un réglage alors que la charge a simplement changé.

Un protocole de mesure minimal tient en sept points : définir exactement la latence mesurée (service, ingestion, aller-retour) et ses bornes ; nommer chaque point de capture (timestamp NIC, entrée noyau, entrée et sortie applicative, réponse de la bourse) ; documenter la charge (débit, profil de rafale, tailles de messages, mélange, pertes, durée des paliers) ; documenter les horloges (source, offset, dérive, holdover) ; fixer boucle ouverte, fréquence, durée, warm-up et répétitions ; archiver versions du noyau, du pilote, du firmware, du CPU, du Turbo, de la NUMA, des IRQ, du switch et du MTU ; publier percentiles, histogramme, dépassements, distribution par cœur, par queue et par flux, et incertitude.

Un même débit moyen injecté selon trois profils (régulier, poissonnien, rafales d'une milliseconde) peut révéler des p99 très différents. Caractérisez donc la charge, pas seulement sa moyenne. Enfin, gardez en tête qu'un percentile ne s'additionne pas : on additionne des temps par étage sur un même message, pas des p99 entre étages.

> **À retenir** : La latence est une distribution et un budget de bout en bout. Séparez temps de service et temps d'attente, surveillez la profondeur des files, mesurez en charge ouverte avec des timestamps prévus pour corriger l'omission coordonnée, et documentez horloges, effectifs et versions avant de comparer quoi que ce soit.

## 2. NIC, PCIe, queues et interruptions : le pipeline matériel

### Vue d'ensemble

Vous savez déjà qu'un paquet « arrive ». En réalité, la carte réseau est une petite usine :

- le **PHY** transforme le signal électrique ou optique en bits ;
- le **MAC** vérifie la trame, le CRC et les adresses ;
- le **DMA** écrit le paquet directement dans la RAM, sans le CPU ;
- le **ring** est un tableau de fiches (*descripteurs*) qui disent « le paquet est là » ;
- une **IRQ** (ou le polling) prévient le CPU ;
- **RSS** choisit la file (et donc le cœur) selon un hash des adresses et des ports.

Retenez deux choses : **le paquet est déjà en mémoire avant que le CPU soit prévenu**, et **un flux unique reste sur un seul cœur**. Si le CPU ne vide pas le ring assez vite, la carte jette les paquets suivants : c'est un *drop* souvent invisible pour l'application.

![Ring Rx, buffers et DMA : la carte écrit la trame en RAM et met à jour un descripteur](assets/02-ring-dma.svg)

![RSS, RETA, files et IRQ : un flux reste sur une file et un cœur](assets/03-rss-irq.svg)

### 2.1 La carte réseau est un pipeline, pas une prise

La **NIC** (Network Interface Card, carte réseau) moderne est un système à part entière : un émetteur physique (**PHY**) qui sérialise et désérialise les signaux, une logique de trame (**MAC**) qui vérifie le CRC et traite les en-têtes, un moteur de **DMA** (Direct Memory Access, accès direct à la mémoire) qui écrit les données sans passer par le processeur, des **rings** de descripteurs, des filtres, un moteur de répartition et une horloge matérielle. Comprendre ce pipeline est indispensable, car un paquet arrive en mémoire **avant** toute interruption : le temps passé dans le DMA et le ring fait partie de la latence, et les drops matériels sont souvent silencieux pour l'application.

La première étape est la réception physique. Sur un lien 25 Gbit/s, une trame de 64 octets, préambule et intervalle inter-trame inclus, occupe le fil pendant environ `84 × 8 / 25 Gbit/s ≈ 27 ns` ; sur 10 Gbit/s, comptez environ 67 ns. En mode *store-and-forward*, la NIC attend la trame complète avant de la présenter au pipeline ; en *cut-through*, elle commence à transmettre après quelques dizaines d'octets, ce qui réduit la latence sur les gros paquets mais expose aux erreurs de trame. Vient ensuite l'analyse des en-têtes : calcul du hash pour la répartition, filtres (MAC, VLAN, règles ntuple), compteurs, priorité, et éventuellement horodatage matériel.

La troisième étape est le **DMA** vers les buffers en mémoire, accompagné de l'écriture d'un descripteur de complétion. Les écritures PCIe sont dites *posted* : le processeur ne les attend pas, mais leur cohérence est garantie par des barrières et le *writeback* du descripteur. La quatrième étape est le signalement : une interruption **MSI-X** (Message Signaled Interrupts Extended) peut réveiller un cœur par file, ou la NIC peut attendre un délai de regroupement. La cinquième étape, à l'émission, voit l'application remplir un buffer, le pilote construire un descripteur, puis sonner une porte (*doorbell*) pour que la NIC lise les données par DMA et les transmette.

Le **PCIe** (Peripheral Component Interconnect Express) qui relie la NIC au processeur est un lien commuté : chaque transaction a un coût et la bande utile dépend de la génération et de la largeur. Un lien Gen3 x8 offre environ 7,9 Go/s utiles, un Gen4 x16 environ 31,5 Go/s. À 100 Gbit/s plein duplex, soit 12,5 Go/s par direction, il faut au moins du Gen4 x8 ou du Gen5 x4, et le trafic de descripteurs et de *writebacks* s'ajoute aux données. Vérifiez la largeur et la vitesse réellement négociées (`LnkSta` dans `lspci -vv`) plutôt que la capacité théorique du slot, et évitez de partager la même racine PCIe avec un GPU ou du stockage bavard.

[Approfondir : comprendre les concepts du module 2 →](cours-complet.html#20-comprendre-les-concepts)

### 2.2 Rings, descripteurs et drops : le bon dimensionnement

Un **ring** est un tableau circulaire de **descripteurs**, chacun décrivant un buffer où lire ou écrire un paquet. Deux index gèrent le cycle : un producteur (la NIC en réception, le pilote en émission) et un consommateur (le pilote en réception, la NIC en émission). Un bit de propriété et une porte (*doorbell*) synchronisent les deux côtés. Un descripteur courant fait 16 ou 32 octets ; avec 4 096 entrées, le ring pèse 64 à 128 Ko, ce qui commence à compter pour le cache et la TLB (Translation Lookaside Buffer, cache des traductions d'adresses).

Le dimensionnement du ring est un compromis direct entre **drops** et **latence de file**. Trop petit, le ring se remplit dès qu'une rafale arrive et la NIC jette des paquets : les compteurs `rx_no_buffer_count`, `rx_missed_errors` ou `rx_out_of_buffer` augmentent selon le pilote. Trop grand, le ring stocke des paquets pendant que le processeur les traite, ce qui ajoute de l'attente et masque la congestion : c'est le mécanisme du *bufferbloat*, où des files surdimensionnées transforment une perte franche et visible en latence rampante. Un ring de 4 096 descripteurs de 2 Ko représente 8 Mo ; rempli à moitié à 1,3 Go/s, il contient environ 3 ms de paquets, ce qui est énorme face à un budget de quelques centaines de microsecondes.

Côté réception, les buffers sont souvent séparés des descripteurs. Un MTU (Maximum Transmission Unit, taille maximale d'une unité de transmission) de 1 500 octets tient dans une page de 2 Ko, tandis qu'une trame jumbo de 9 000 octets exige environ 16 Ko ou des buffers composés, ce qui complique le chemin et peut perturber l'horodatage ou l'agrégation. Le **refill** (rendre rapidement les descripteurs consommés au pilote) est critique : un refill trop lent vide le ring et provoque des drops, un refill trop agressif consomme du CPU. Les *page pools* et le recyclage de buffers amortissent ce coût. Avec un **IOMMU** (Input-Output Memory Management Unit, unité de gestion mémoire pour les entrées-sorties), des mappings courts et nombreux remplissent l'IOTLB et provoquent des défauts coûteux ; réutiliser des buffers pré-mappés est souvent plus efficace qu'un réglage de coalescing. Enfin, aligner les rings sur les lignes de cache évite le *false sharing* entre producteur et consommateur.

[Approfondir : rings, drops et diagnostic →](cours-complet.html#21-rings-drops-et-diagnostic)

### 2.3 RSS, RPS, RFS, XPS et aRFS : qui traite quel flux

Quand une NIC a plusieurs files, il faut décider quelle file et quel cœur traitent chaque paquet. **RSS** (Receive Side Scaling) est la mécanique matérielle : la NIC calcule un hash (souvent Toeplitz) sur les en-têtes du paquet, par exemple le quadruplet adresse source, adresse destination, port source, port destination, puis choisit une file via une table d'indirection appelée **RETA**. Un flux TCP ou UDP conserve la même file tant que la table ne change pas, ce qui préserve l'ordre de ses paquets. Vérifiez la table avec `ethtool -x <interface>` et le nombre de files avec `ethtool -l <interface>`. Une RETA biaisée ou un nombre de files inférieur au nombre de cœurs concentre les flux sur quelques cœurs.

**RPS** (Receive Packet Steering) fait le même travail en logiciel lorsque la NIC n'a pas assez de files : le pilote répartit les paquets vers les cœurs via les fichiers `rps_cpus`. RPS coûte une **IPI** (Inter-Processor Interrupt, interruption entre processeurs) et un passage de paquet entre cœurs. C'est utile pour le débit, souvent nuisible pour la latence d'un flux critique ; sur ce type de flux, préférez régler RSS et l'affinité des interruptions plutôt que d'empiler RPS. **RFS** (Receive Flow Steering) oriente RPS vers le cœur qui a traité le flux, ce qui améliore la localité du cache applicatif ; c'est pertinent sur un serveur multi-flux, inutile ou contre-productif sur un flux unique. **aRFS** (accelerated RFS) est la variante matérielle de RFS, dépendante du couple NIC/pilote.

À l'émission, **XPS** (Transmit Packet Steering) choisit la file et le cœur en fonction du socket émetteur, via les fichiers `xps_cpus`. Sur un flux d'ordres, XPS évite qu'un thread du nœud NUMA 0 utilise une file d'émission rattachée au nœud 1. Vérifiez que les tables XPS correspondent aux cœurs réels et ne se recouvrent pas. Un dernier piège est le **hash et sa polarisation** : plusieurs flux peuvent tomber sur la même file par collision, ou parce que leurs quadruplets sont identiques après un NAT (Network Address Translation). Mesurez la distribution par file, pas seulement le total. Si le pilote le permet, une règle ntuple ou *flow director* peut épingler un flux critique, avec un plan de repli si la règle ne s'applique pas.

[Approfondir : TP 2, audit RSS, IRQ et équilibrage →](cours-complet.html#22-tp-2-audit-rss-irq-et-equilibrage)

### 2.4 IRQ, MSI-X, NAPI, coalescing et polling

Chaque file de réception peut disposer d'un vecteur **MSI-X** visible dans `/proc/interrupts` sous des noms comme `eth0-TxRx-0` ou `mlx5_comp0@pci:...`. L'**IRQ** (Interrupt Request, demande d'interruption) est le signal matériel qui réveille un processeur. Trois vérifications s'imposent : l'interruption est-elle dirigée vers le bon cœur (`smp_affinity_list` et affinité effective), ce cœur est-il sur le même nœud NUMA que la NIC et la mémoire, et le taux d'interruptions par seconde est-il compatible avec le budget CPU. Attention à `irqbalance` : ce service déplace périodiquement les interruptions pour équilibrer la charge et peut défaire un placement soigneusement construit en pleine session. Sur un chemin critique, on le désactive ou on le maîtrise, puis on épingle les interruptions à la main et on teste sous charge.

Le regroupement, ou **coalescing** (interrupt coalescing), consiste à attendre plusieurs paquets avant de déclencher une interruption. Il réduit le coût CPU et le nombre d'interruptions, mais ajoute de la latence au premier paquet d'un lot. Sur un flux de trading, on le réduit ou on le désactive sur les files critiques, au prix d'un CPU plus sollicité. La commande `ethtool -c <interface>` montre les paramètres, `ethtool -C` permet de les ajuster. Le **busy polling** (`SO_BUSY_POLL` côté socket, ou polling mode côté pilote) fait tourner un thread ou le noyau qui vérifie les descripteurs sans attendre d'interruption : la latence de réveil baisse, mais un cœur est consommé en permanence et la consommation énergétique grimpe.

Le **NAPI** (New API) alterne interruption et interrogation bornée du ring pour éviter les tempêtes d'interruptions. Une fois réveillé, le noyau traite les paquets dans un budget limité (`net.core.netdev_budget` paquets et `net.core.netdev_budget_usecs` microsecondes). Si le budget est épuisé avant que le ring soit vide, le compteur **time_squeeze** de `/proc/net/softnet_stat` augmente : le cœur ne vide pas les files assez vite. On peut ajuster le budget avec prudence, mais la vraie solution est souvent de réduire la charge par file ou de répartir les flux. Les compteurs `dropped` et `cpu_collision` du même fichier indiquent respectivement des paquets perdus faute de budget et des collisions de traitement.

Un tableau de diagnostic simple relie symptôme et première hypothèse. `rx_out_of_buffer` ou `rx_missed_errors` en hausse évoque un ring trop petit ou un cœur trop lent. `time_squeeze` en hausse évoque un budget NAPI insuffisant ou une rafale. Un CPU à 100 % sur un seul cœur avec les autres presque vides évoque une IRQ ou une RETA mal répartie. Des `tx_dropped` ou `tx_timeout` évoquent un ring d'émission plein ou un nettoyage de complétions trop tardif.

### 2.5 NUMA, PCIe et pièges d'audit

La **NUMA** (Non-Uniform Memory Access) désigne une architecture où chaque processeur accède plus vite à la mémoire de son nœud qu'à celle des autres. La NIC est rattachée à un nœud PCIe, et les accès à la mémoire distante coûtent des dizaines de nanosecondes de plus que la mémoire locale. La règle est simple : la NIC, la file, le cœur qui traite l'interruption, le thread applicatif et les buffers doivent rester sur le même nœud. Vérifiez avec `lstopo`, `numactl -H` et la lecture de `/sys/class/net/<interface>/device/numa_node`. Un placement NUMA incorrect ne provoque pas d'erreur visible, seulement une latence et un jitter accrus.

L'**IOMMU** protège la mémoire des accès DMA arbitraires et rend possible **VFIO** (Virtual Function I/O), l'accès contrôlé à un périphérique depuis l'espace utilisateur. Il ajoute parfois de la latence à cause des traductions et des défauts d'IOTLB, mais on ne le désactive jamais sans analyse de sécurité : sans IOMMU, un pilote ou un périphérique peut lire et écrire n'importe quelle mémoire. Ici encore, mesurez avant et après, et documentez l'exception si elle existe.

[Approfondir : rings, drops et diagnostic →](cours-complet.html#21-rings-drops-et-diagnostic)

Les pièges fréquents de ce module se lisent presque tous dans les deltas : désactiver `irqbalance` sans répartir les IRQ, agrandir les rings pour masquer un CPU trop lent, empiler RPS sur un flux critique, laisser le coalescing par défaut sur une file temps réel, ou oublier de vérifier la largeur PCIe réellement négociée. Lisez `ethtool -S`, `/proc/interrupts` et `/proc/net/softnet_stat` **en variation corrélée au débit** : un drop isolé peut être bénin, un `time_squeeze` qui croît pendant chaque rafale est déjà un incident. Un upgrade de pilote ou de firmware peut renommer les files et déplacer les compteurs : revalidez la configuration après chaque changement.

> **À retenir** : La NIC écrit les paquets en mémoire par DMA avant de réveiller le processeur. Rings, RSS, affinité des IRQ, NAPI et coalescing forment une chaîne où chaque réglage échange latence contre CPU ou débit. Dimensionnez les rings sans créer de bufferbloat, placez flux, IRQ, cœurs et mémoire sur le même nœud NUMA, et lisez les compteurs en deltas corrélés à la charge.

## 3. TCP, UDP et réglage des sockets : le contrat de transport

### Vue d'ensemble

TCP et UDP sont deux contrats de livraison :

- **TCP** = recommandé avec accusé de réception : fiable et ordonné, mais une perte bloque les messages suivants (*head-of-line blocking*).
- **UDP** = carte postale : pas de garantie, mais pas d'attente ; l'application gère les trous de séquence. C'est la norme du market data multicast.

Deux mécanismes expliquent la plupart des lenteurs « inexpliquées » :

- **Nagle + ACK différé** peuvent ajouter jusqu'à ~40 ms à un petit message → activez `TCP_NODELAY` sur un flux d'ordres.
- **BDP = débit × RTT** : la quantité d'octets à garder « en vol ». Sur 10 Gbit/s avec 80 µs de RTT, il faut 100 000 octets de fenêtre ; en dessous, le débit plafonne même si le lien est rapide.

![BDP : le débit multiplié par le RTT donne la quantité de données à garder en vol](assets/09-bdp.svg)

### 3.1 Deux contrats différents : fiabilité contre fraîcheur

**TCP** (Transmission Control Protocol) garantit un flux fiable et ordonné : établissement en trois messages (`SYN`, `SYN-ACK`, `ACK`), numéros de séquence, accusés de réception cumulatifs, retransmission en cas de perte, contrôle de congestion et de flux. Ce confort a un prix : une perte déclenche une retransmission après un délai qui se compte en millisecondes, et tant que le segment manquant n'est pas reçu, les suivants restent bloqués dans les buffers de réception même s'ils sont arrivés. C'est le **head-of-line blocking** (blocage en tête de file). Pour un flux d'ordres, ce comportement est généralement souhaitable : un ordre doit arriver, être acquitté et rester idempotent. **UDP** (User Datagram Protocol) supprime la connexion, les accusés et le contrôle de congestion : chaque datagramme est indépendant. Pour le market data multicast, c'est la norme, car la fraîcheur prime sur la complétude : mieux vaut détecter un **gap** (trou de séquence) et récupérer par snapshot ou rejeu que bloquer tout le flux derrière un paquet perdu.

Le choix dépend donc du **contrat** applicatif, pas d'une préférence technique. Un flux de prix peut accepter une perte visible mais bornée, à condition que l'application gère numéros de séquence, détection de trou, duplication et récupération. Un flux d'ordres préfère la fiabilité, mais celle-ci ne dispense pas de concevoir des messages idempotents et de prévoir les doublons en cas de retransmission applicative. Un transport fiable ne garantit pas non plus la **fraîcheur** : un message livré fidèlement peut arriver trop tard pour être exploitable.

La machine à états TCP a des conséquences directes sur la latence. Le handshake coûte un aller-retour, ce qui est inacceptable au moment critique : on maintient donc un **pool de connexions** déjà établies, dont on teste la santé en continu. `TCP_FASTOPEN` permet d'envoyer des données dans le `SYN`, mais le support des équipements intermédiaires est incertain. À la fermeture, `TIME_WAIT` dure traditionnellement `2 × MSL` (Maximum Segment Lifetime, durée de vie maximale d'un segment), souvent 60 secondes sous Linux, pour éviter qu'un ancien segment contamine une nouvelle connexion. Multiplier les connexions courtes épuise les ports et remplit les tables ; pour un flux de trading, la persistance est la bonne réponse.

Les files d'écoute méritent aussi un contrôle. `ss -lnt` affiche `Recv-Q` (demandes en attente d'acceptation) et `Send-Q` (taille maximale). Un `Recv-Q` proche de `Send-Q` signifie que l'application n'accepte pas assez vite, et les `SYN` suivants peuvent être perdus ; les compteurs `ListenOverflows` et `ListenDrops` de `nstat -az` le confirment. Réglez `net.core.somaxconn` et `net.ipv4.tcp_max_syn_backlog` de façon cohérente, mais surtout acceptez vite. Sur les sockets établies, `ss -tin` donne `cwnd`, `ssthresh`, `rtt`, `rttvar`, `minrtt`, `bytes_retrans`, `unacked` et `rwnd` ; ces chiffres permettent de distinguer une perte, un récepteur saturé et un délai réseau.

[Approfondir : comprendre les concepts du module 3 →](cours-complet.html#30-comprendre-les-concepts)

### 3.2 BDP, fenêtres et contrôle de congestion

Le **BDP** (Bandwidth-Delay Product, produit bande passante × délai) est la quantité de données qu'il faut avoir « en vol » pour remplir un lien : `BDP = débit × RTT`. Le **RTT** (Round-Trip Time, temps d'aller-retour) est mesuré par TCP et visible dans `ss -ti`. Le débit utile d'une connexion est borné par `min(cwnd, rwnd) / RTT`, où `cwnd` est la fenêtre de congestion gérée par l'émetteur et `rwnd` la fenêtre de réception annoncée par le destinataire. La capacité du lien plafonne le tout. Sur un lien 10 Gbit/s avec 80 µs de RTT, le BDP vaut 100 000 octets, soit environ 70 segments de 1 448 octets (la taille MSS, Maximum Segment Size, usuelle avec Ethernet). Sans **window scaling** (RFC 7323), la fenêtre TCP maximale est de 65 535 octets, ce qui plafonne le débit à `65 535 × 8 / 80 µs ≈ 6,5 Gbit/s` même avec un lien 10 Gbit/s.

Le piège se multiplie sur les longues distances. Pour un WAN à 1 Gbit/s et 25 ms de RTT, le BDP est de 3 125 000 octets, soit environ 2 160 segments de 1 448 octets. Si `tcp_rmem` laisse la fenêtre à 128 Ko, le débit plafonne à `128 000 × 8 / 25 ms ≈ 41 Mbit/s`. Le réflexe « le lien est rapide mais le débit est bas » commence donc par la vérification de `rwnd` et `cwnd`, pas par le CPU. Un buffer trop petit limite le débit ; un buffer trop grand ajoute de la latence de file et masque la congestion. Les réglages doivent être cohérents à tous les niveaux : rings NIC, `net.core.rmem_max`, `net.core.wmem_max`, `net.ipv4.tcp_rmem`, `net.ipv4.tcp_wmem`, `net.ipv4.tcp_mem`, et par socket `SO_RCVBUF`/`SO_SNDBUF`. Attention, le noyau double la valeur demandée par socket et impose un minimum, et positionner `SO_RCVBUF` désactive l'autotuning pour cette socket.

Les algorithmes de congestion changent le comportement sous charge. Les algorithmes **loss-based** comme CUBIC, défaut de nombreux systèmes Linux, augmentent `cwnd` jusqu'à une perte puis la réduisent : simples et éprouvés, ils remplissent les buffers pour sonder la capacité et ajoutent donc de la latence sur un réseau local sans perte. **BBR** (Bottleneck Bandwidth and Round-trip propagation time) estime le débit et le RTT minimal pour viser la bande passante sans maintenir de file ; il suppose un `minrtt` propre et peut se montrer agressif face à d'autres flux. **ECN** (Explicit Congestion Notification) et **DCTCP** (Data Center TCP) réagissent à un marquage plutôt qu'à une perte, mais exigent un support de bout en bout et des équipements compatibles. Enfin, on peut choisir l'algorithme par socket avec `TCP_CONGESTION` et limiter les octets non envoyés avec `TCP_NOTSENT_LOWAT` ; toute modification se valide sous charge réelle en regardant `rtt`, `retrans` et le p99, pas seulement le débit.

[Approfondir : dimensionner le BDP et les buffers →](cours-complet.html#32-tp-3-dimensionner-le-bdp-et-les-buffers)

### 3.3 Options socket : Nagle, ACK, pacing, TSQ et zerocopy

L'algorithme de **Nagle** regroupe les petits envois tant qu'un accusé de réception n'est pas revenu ; le **delayed ACK** retarde l'accusé de réception de l'autre côté. Leur combinaison peut ajouter jusqu'à environ 40 ms à un petit message : c'est le piège classique du trader qui envoie un ordre minuscule et attend. `TCP_NODELAY` désactive Nagle : les petits messages partent immédiatement, au prix d'un plus grand nombre de paquets. C'est généralement le bon réglage pour un flux d'ordres et un acquittement, mais pas nécessairement pour un flux en gros volume où Nagle améliore l'efficacité. `TCP_QUICKACK` réduit l'attente d'acquittement, mais son effet est transitoire et doit être réarmé. `TCP_USER_TIMEOUT` borne le temps avant d'abandonner une connexion bloquée, retransmissions comprises, tandis que `SO_KEEPALIVE` détecte une connexion morte avec des délais par défaut de l'ordre de plusieurs heures et ne remplace pas un heartbeat applicatif.

Le **pacing** consiste à espacer les envois pour ne pas déverser d'un coup une fenêtre entière. Une rafale remplit le qdisc (file d'attente de discipline de sortie), le ring d'émission et les buffers des switches, créant une file pour son propre flux et pour les autres. Linux propose le pacing via BBR, les qdisc `fq` et `fq_codel`, ou `SO_TXTIME` avec un qdisc de type ETF ou taprio (Time-Sensitive Networking). Le piège est symétrique : un pacing trop lent ajoute de la latence, un pacing mal aligné sur le débit du lien crée des micro-rafales. Mesurez le p99 et la gigue, pas seulement le débit moyen.

**TSQ** (TCP Small Queues) limite les octets d'un socket en attente dans le qdisc et le pilote, via `net.ipv4.tcp_limit_output_bytes` (typiquement 1 Mo, valeurs plus basses sur un chemin de latence). Le noyau n'empile plus des mégaoctets au nom d'un seul flux : la contre-pression revient à l'application et la latence d'émission reste bornée. Pour un flux d'ordres, quelques dizaines de Ko sont souvent pertinents. Conséquence pratique : `send()` peut bloquer plus tôt, ce qui impose un mode non bloquant, `epoll` et un tampon applicatif dimensionné. `TCP_NOTSENT_LOWAT` applique la même idée au niveau socket en limitant les octets non encore envoyés.

Le **zerocopy** évite certaines copies entre espace utilisateur et espace noyau : `MSG_ZEROCOPY`, `sendfile` ou `splice` selon les cas. C'est utile pour de gros volumes, mais la gestion des buffers et des complétions est coûteuse et le gain est souvent nul ou négatif pour un ordre de 200 octets. De même, l'horodatage par `SO_TIMESTAMPING` permet de dater les paquets au plus près de la NIC (mode matériel) ou du noyau (mode logiciel). Sans lui, la mesure inclut le réveil, l'ordonnanceur et les copies, et on ne peut pas distinguer le réseau de l'application.

### 3.4 Agrégation, segmentation et MTU : ce qui retarde les petits paquets

**TSO** (TCP Segmentation Offload), **GSO** (Generic Segmentation Offload) et **GRO** (Generic Receive Offload) regroupent ou découpent des segments pour réduire le coût par paquet. **LRO** (Large Receive Offload) fait la même agrégation au niveau matériel. Le bénéfice est réel pour le débit CPU, mais l'effet secondaire est important sur un chemin de trading : un petit paquet peut être retardé par l'agrégation, et une capture peut montrer des paquets fusionnés qui ne ressemblent plus à ce qui circule sur le fil. Mesurez avec et sans, et désactivez sélectivement si le profil est composé de petits messages ou si l'horodatage matériel est utilisé.

Les **jumbo frames** (trames de plus grande taille, MTU 9 000 au lieu de 1 500) réduisent le nombre de paquets et le coût par octet. Elles exigent un MTU cohérent de bout en bout, y compris sur les switches, les VLAN et les overlays. Un MTU mal aligné provoque de la fragmentation, des paquets jetés ou des pertes silencieuses, notamment lorsqu'un en-tête d'encapsulation s'ajoute. Choisissez le MTU en fonction du plus petit paquet critique et de l'infrastructure réellement traversée, pas de la valeur maximale supportée par la NIC.

Enfin, les buffers de socket et les ring NIC ne sont pas indépendants. Un `rwnd` généreux sur un ring étroit, ou un ring large avec un `rwnd` fermé, déplace le goulot sans le supprimer. Dimensionnez l'ensemble à partir du BDP et du profil de trafic, puis vérifiez par la mesure : occupation des files, `unacked`, `rtt`, retransmissions et p99. Les valeurs par défaut sont un point de départ, pas une configuration.

### 3.5 Diagnostic et pièges fréquents

Les outils de diagnostic TCP se lisent par session et par delta. `ss -tin` montre l'état d'une socket : fenêtres, RTT, retransmissions et files. `nstat -az` expose les compteurs agrégés comme `TcpRetransSegs`, `TcpExtTCPTimeouts`, `TcpExtListenOverflows` ou `TcpExtTCPAbortOnTimeout`. `ss -tan` donne les états de la machine à états, utile pour repérer une accumulation de `TIME_WAIT` ou de `CLOSE_WAIT`. Un `cwnd` qui ne croît pas, des `unacked` persistants ou un `rwnd` proche de zéro orientent immédiatement le diagnostic. Attention : `ss` est un instantané, il ne remplace pas une série temporelle.

```bash
ss -tin
nstat -az | grep -E 'TcpRetrans|Listen|Abort'
sysctl net.ipv4.tcp_rmem net.ipv4.tcp_wmem net.core.rmem_max
```

Les pièges les plus fréquents : augmenter tous les buffers « pour la latence » et créer du bufferbloat ; oublier le window scaling ou laisser un `rwnd` trop petit sur un lien rapide et long ; croire que `TCP_NODELAY` remplace le dimensionnement du BDP ; activer `tcp_tw_reuse` comme solution à un flux de trading alors que la persistance des connexions est la vraie réponse ; confondre débit et fraîcheur ; ou mesurer sans vérifier que les rings NIC et les buffers de socket sont cohérents. Un dernier piège est de régler un paramètre noyau sans redémarrer l'application ou sans vérifier que la socket a bien hérité du réglage.

[Approfondir : options et pièges →](cours-complet.html#31-options-et-pieges)

> **À retenir** : TCP échange fiabilité et ordre contre retransmission et blocage en tête de file ; UDP échange garantie contre fraîcheur et récupération applicative. Le BDP fixe les octets en vol et donc les fenêtres et buffers, tandis que `TCP_NODELAY`, le pacing, TSQ et l'horodatage matériel agissent sur des coûts différents. Dimensionnez avec le BDP, lisez `ss -tin` et `nstat`, et validez chaque réglage sous charge réelle.

## 4. Kernel bypass : quitter le noyau sans perdre le contrôle

### Vue d'ensemble

Le noyau est un excellent chef d'orchestre : il route, filtre, protège, garantit TCP et fournit des outils de diagnostic. Mais chaque paquet y subit des interruptions, des copies et des réveils. Le **kernel bypass** consiste à confier les paquets critiques à votre application, qui pilote directement la carte réseau.

- **Ce qu'on gagne** : moins d'interruptions, moins de copies, moins de changements de contexte, donc une latence plus basse et plus régulière.
- **Ce qu'on perd** : routage, pare-feu, TCP prêt à l'emploi, `tcpdump` et compteurs habituels, une partie de l'isolation.
- **Les familles** : **AF_XDP** garde un pied dans le noyau via des rings partagés ; **DPDK** pilote tout en espace utilisateur ; **RDMA** écrit directement dans la mémoire d'une autre machine ; **Onload** imite les sockets ; **eBPF/XDP** filtre très tôt dans le chemin.

![Chemin kernel et kernel bypass : ce qui disparaît du chemin critique et ce qui reste à votre charge](assets/04-kernel-vs-bypass.svg)

### 4.1 Ce que l'on gagne et ce que l'on perd

Le **kernel bypass** consiste à traiter les paquets dans une application ou un pilote en espace utilisateur, sans traverser la pile réseau du noyau. Le motif est clair : supprimer les interruptions, les copies mémoire, les changements de contexte et les réveils qui dominent le p99. Dans le même mouvement, on perd les services du noyau : routage, pare-feu, pile TCP, API de sockets, outils de diagnostic et une partie de l'isolation. C'est un choix d'architecture, pas un réglage de performance. Un bypass mal isolé peut contourner des politiques de sécurité et rendre l'observation difficile.

Le **poll mode** est le mécanisme central : au lieu d'attendre une interruption, un cœur demande en boucle si un descripteur est prêt. La latence de réveil disparaît, mais un cœur est dédié et consomme en permanence, même sans trafic. La capacité se raisonne en cycles par paquet, en nombre de cœurs et en taille de lots. Le **batch** (traiter plusieurs paquets à la fois) amortit les coûts de boucle et de cache, mais un lot trop grand ajoute de la latence au premier paquet arrivé. La **backpressure** (contre-pression) est la politique qui dit quoi faire quand le consommateur ne suit plus : ralentir le producteur, jeter des paquets de façon contrôlée, ou laisser la file grandir. Un bypass sans politique de perte explicite peut échouer silencieusement.

Le vocabulaire minimal pour lire la suite : **DPDK** (Data Plane Development Kit) est une bibliothèque de pilotes poll-mode et de gestion mémoire en espace utilisateur ; **AF_XDP** est un socket du noyau qui expose des rings de paquets à l'utilisateur ; **XDP** (eXpress Data Path) est un point d'exécution eBPF très tôt dans la réception ; **RDMA** (Remote Direct Memory Access) permet d'accéder à la mémoire d'une autre machine via la carte réseau, avec **RoCE** (RDMA over Converged Ethernet) comme variante sur Ethernet ; **Onload** accélère TCP en espace utilisateur tout en gardant l'API socket ; **io_uring** est une file de soumission et de complétion asynchrone pour les entrées-sorties, mais ce n'est pas un contournement de la pile TCP.

[Approfondir : comprendre les concepts du module 4 →](cours-complet.html#40-comprendre-les-concepts)

### 4.2 Les grandes familles, de AF_XDP à Onload

**AF_XDP** expose quatre rings : RX et TX pour les paquets, FILL pour les buffers fournis au noyau et COMPLETION pour les buffers rendus. L'utilisateur enregistre une zone mémoire appelée **UMEM**, découpée en trames de 2 ou 4 Ko, attache un programme XDP qui redirige les paquets vers la socket via `XDP_REDIRECT`, puis interroge les rings. En mode **zero-copy**, la NIC écrit directement dans l'UMEM par DMA ; en mode **copy**, le noyau copie depuis `sk_buff`, ce qui reste souvent plus rapide qu'un socket classique mais conserve une partie du coût. Vérifiez le mode réellement actif, car un repli silencieux en mode copie change la latence. AF_XDP ne fournit pas TCP : l'application gère le protocole ou s'en tient à UDP/IP brut, et un chemin `XDP_PASS` peut conserver l'accès au noyau pour le contrôle et le management.

**DPDK** fournit des pilotes poll-mode (PMD), un environnement d'abstraction EAL pour les cœurs, la mémoire et le PCI, des **mempools** de tampons `mbuf`, des fonctions de réception et d'émission par lots (`rx_burst`/`tx_burst`), des règles `rte_flow` et un chemin d'exception pour le management. Il donne un très haut débit par cœur mais l'application doit tout prendre en charge : analyse des en-têtes, buffers, ordonnancement, télémétrie et cycle de vie. Certains pilotes sont dits *bifurcated* : le contrôle reste dans le noyau avec des contraintes de version de pilote et de firmware. Prévoyez la montée en compétence et l'outillage avant de choisir DPDK.

**RDMA/RoCE** repose sur les *verbs* : paires de files (**QP**, Queue Pair) et files de complétion (**CQ**, Completion Queue). L'application enregistre des régions mémoire (**MR**, Memory Region) et une clé d'accès (`rkey`), puis poste des opérations `SEND`, `RECV`, `WRITE` ou `READ` ; les opérations *one-sided* comme `READ` et `WRITE` n'utilisent pas le processeur de la cible. La latence est très faible et le CPU libéré, mais le réseau doit être configuré avec soin : **PFC** (Priority Flow Control) pour éviter les pertes, **ECN** et **DCQCN** pour la congestion, MTU et isolation des QP. Un RoCEv2 sans perte ou avec une congestion mal réglée peut geler un lien par boucle de PFC. InfiniBand est plus déterministe mais impose son écosystème.

**Onload** accélère TCP sur les NIC Solarflare/XtremeScale via une bibliothèque qui intercepte l'API socket (`LD_PRELOAD` ou liaison directe), avec des chemins partagés et un repli vers le noyau. L'application garde TCP, les sockets et une grande partie de l'outillage ; le gain vient du chemin utilisateur et de l'affinité. Le coût est une dépendance matérielle, une licence, des versions de noyau à suivre et une observabilité spécifique (`onload_stackdump`, compteurs dédiés). C'est souvent le compromis le moins invasif quand l'application est déjà en sockets et que la latence TCP doit baisser.

**eBPF/XDP** attache un programme vérifié tôt dans la réception (mode pilote, générique ou déchargé dans la carte) et décide `XDP_PASS`, `XDP_DROP`, `XDP_TX`, `XDP_REDIRECT` (vers un autre port, une `cpumap` ou une socket AF_XDP) ou `XDP_ABORTED`. Le mode générique copie davantage et arrive plus tard que le mode pilote. XDP ne remplace pas une pile TCP complète : c'est un outil de filtrage, de politique, d'équilibrage et d'observabilité à coût très bas. Le vérificateur, les limites d'instructions, l'absence de nombres flottants et la gestion des *maps* imposent une discipline de développement. Enfin, **io_uring** réduit les coûts d'appels système et de copies avec des files partagées et des opérations `SEND`/`RECV`/`SEND_ZC`, mais TCP et UDP restent dans le noyau avec les mêmes files et la même congestion. Un `SQPOLL` mal configuré consomme un cœur et peut ajouter de la latence de réveil.

### 4.3 Mémoire, hugepages, NUMA et premier contact

Le chemin poll-mode est très sensible aux défauts de page, à la TLB et à la localité mémoire. Les **hugepages** sont des pages de 2 Mo ou 1 Go au lieu des pages usuelles de 4 Ko. L'ordre de grandeur est frappant : 512 entrées de TLB couvrent 2 Mo avec des pages de 4 Ko, mais 1 Go avec des pages de 2 Mo, et 512 Go avec des pages de 1 Go. Un pool de plusieurs centaines de mégaoctets en pages de 4 Ko provoque des milliers de parcours de tables de pages ; en hugepages, ces coûts disparaissent presque.

La réservation se fait idéalement au démarrage, par exemple avec les paramètres noyau `default_hugepagesz=1G hugepagesz=1G hugepages=8`, ou après démarrage via `vm.nr_hugepages` pour les pages de 2 Mo. Réserver après coup fonctionne si la mémoire est peu fragmentée ; sinon `HugePages_Free` reste bas et l'allocation échoue. Vérifiez `/proc/meminfo` (`HugePages_Total`, `HugePages_Free`, `HugePages_Resv`) et `/sys/kernel/mm/hugepages/`. Un montage `hugetlbfs` avec des permissions correctes est nécessaire. DPDK accepte `--socket-mem` et `--huge-dir` ; `--huge-unlink` accélère le redémarrage mais empêche le partage entre processus.

Le **mempool** doit être dimensionné par file : additionnez les descripteurs des rings RX et TX, les lots en cours, les buffers applicatifs en vol et les caches par cœur. Quatre files avec 2 048 descripteurs représentent déjà 8 192 mbufs ; ajoutez par exemple 4 × 4 096 buffers en vol et vous dépassez 30 000 mbufs, soit environ 60 Mo à 2 Ko hors en-têtes. Les buffers doivent être préalloués et recyclés, jamais alloués dans le chemin chaud. Côté processeur, l'isolation (`isolcpus`, `nohz_full`, `rcu_nocbs`) évite que l'ordonnanceur, les timers ou les interruptions perturbent le polling ; l'affinité et la localité NUMA entre NIC, cœurs et mémoire restent aussi critiques qu'au chapitre 2.

```text
NIC -> DMA -> ring RX -> poll (cœur isolé) -> lot -> décision -> ring TX -> DMA -> NIC
                 ^                                   |
                 +---- buffers préalloués (mempool) ----+
```

### 4.4 Capacité, dimensionnement et profils

La capacité d'un chemin bypass se calcule rarement à partir du seul débit brut. Il faut des **cycles par paquet** (parfois appelés cycles/pkt), la fréquence du cœur, la taille des lots et le taux d'utilisation que l'on accepte. Un cœur à 3 GHz qui traite un paquet en 100 cycles peut théoriquement en traiter 30 millions par seconde, soit 120 Gbit/s pour des paquets de 64 octets, en supposant aucun autre coût, aucune contention mémoire et un lot parfait. En pratique, les accès mémoire, les défauts de cache, les écritures PCIe et les files d'attente réduisent fortement ce chiffre. Mesurez la capacité par profil : paquets de 64 octets, tailles réalistes de messages, lots de 1, 8, 32, 64.

Le **dimensionnement** doit couvrir trois régimes : la charge nominale avec marge, la rafale (burst) qui remplit temporairement les rings, et la saturation avec politique de rejet. Pour chaque régime, vérifiez le p99, les drops, l'occupation des rings et le CPU par cœur. Un système qui tient le débit mais dont un cœur sature dès la rafale n'a pas de capacité sûre. Un système qui jette proprement les paquets au-delà d'un seuil et le journalise est souvent préférable à un système qui s'effondre silencieusement.

```bash
cat /proc/meminfo | grep -i huge
numactl -H
ethtool -l eth0
```

Les compromis à documenter avant d'adopter un bypass sont : le gain mesuré, la complexité de build et de déploiement, le support des pilotes et firmwares, l'observabilité (compteurs, captures), la sécurité (IOMMU, privilèges, root), les compétences nécessaires, le coût matériel et la capacité de retour arrière. Un bypass qui gagne 20 µs mais empêche de diagnostiquer une panne ou de patcher un pilote n'est pas un bon investissement. Un bon dossier prévoit les compteurs applicatifs, les métriques de ring et de drops, un chemin de management sur le noyau, et un **plan de repli** testé, par exemple un retour à la pile kernel ou à une NIC secondaire.

### 4.5 Pièges fréquents et validation

Le piège numéro un est de croire que DPDK ou AF_XDP est « automatiquement plus rapide ». Sans hugepages montées, sans placement NUMA, avec un ring trop petit ou un CPU sur un mauvais nœud, on obtient un système rapide en moyenne et aveugle en cas d'incident. Le deuxième piège est de croire au mode zero-copy sans vérifier le mode réellement actif : un repli silencieux en copie ou en mode générique change à la fois la latence et la consommation CPU. Le troisième est d'oublier le **cycle de vie** : buffers non libérés, memory leaks dans un mempool, descripteurs non rendus, logs dans le chemin chaud.

Un autre piège est de traiter le bypass comme une optimisation locale alors qu'il change l'architecture. Les paquets qui ne passent plus par le noyau échappent au pare-feu, aux règles de routage, à la comptabilité réseau et à une partie des sondes. Il faut donc compenser : filtrage au niveau du switch ou de la machine virtuelle, compteurs applicatifs, télémétrie dédiée, chemins de management séparés. Enfin, les versions de pilote, de firmware et de bibliothèque font partie de la définition du système : un `rte_flow` qui fonctionne avec une version échoue silencieusement avec une autre.

[Approfondir : capacité et dimensionnement →](cours-complet.html#41-capacite-et-dimensionnement)

[Approfondir : TP 4, comparer des profils de capacité →](cours-complet.html#42-tp-4-comparer-des-profils-de-capacite)

> **À retenir** : Le kernel bypass échange des interruptions et des copies contre la perte des services du noyau. Choisissez la famille selon le besoin réel : AF_XDP pour rester intégré, DPDK pour la performance extrême, RDMA pour la mémoire distante, Onload pour accélérer TCP sans réécrire l'application, XDP pour filtrer tôt. Poll mode, hugepages, NUMA et mempool sont indissociables, et un bypass sans observabilité, isolation et retour arrière n'est pas prêt pour la production.

## 5. Horodatage, PTP et synchronisation : mesurer dans un temps fiable

### Vue d'ensemble

Deux ordinateurs ne mesurent une durée correctement que s'ils partagent le même temps. **PTP** synchronise les horloges en échangeant quatre timestamps :

- `t1` : départ de la référence ; `t2` : arrivée chez vous ;
- `t3` : départ de votre retour ; `t4` : arrivée chez la référence ;
- `offset = ((t2 − t1) − (t4 − t3)) / 2`.

Trois pièges : l'**offset** (décalage constant), la **dérive** (l'écart grandit, exprimé en ppm) et le **jitter** (variation rapide). Et ne mélangez jamais deux horloges non converties : `CLOCK_REALTIME` peut sauter, `CLOCK_MONOTONIC` mesure une durée locale, la **PHC** de la carte date les paquets au plus près du fil.

![Échange PTP entre un Grandmaster et un serveur : timestamps t1 à t4, offset et délai aller-retour](assets/05-ptp.svg)

### 5.1 Quatre domaines de temps à ne jamais mélanger

Une mesure de latence n'a de sens que si l'on sait **quelle horloge** date chaque événement. Sur une machine de trading cohabitent plusieurs domaines de temps, qui ne reculent pas au même rythme et ne partagent pas la même origine. Le **TSC** (*Time Stamp Counter*) est un compteur de cycles du processeur : il offre une résolution de quelques nanosecondes et un coût de lecture très faible, mais sa fréquence varie avec le turbo et les états de veille, et il n'est pas nécessairement synchronisé entre sockets ou entre machines. Il faut donc vérifier sa constance (`constant_tsc`, `nonstop_tsc` dans `/proc/cpuinfo`) et ne l'utiliser que pour des durées locales, jamais pour comparer deux serveurs. **`CLOCK_MONOTONIC`** est une horloge qui ne recule jamais depuis le démarrage : elle convient aux mesures de durée et aux délais internes. **`CLOCK_REALTIME`** suit l'heure murale UTC et peut sauter lors d'un ajustement NTP ou PTP : utile pour corréler des journaux, dangereuse pour mesurer un intervalle pendant un rattrapage d'heure. Enfin, la **PHC** (*PTP Hardware Clock*) est l'horloge matérielle intégrée à la carte réseau, visible sous `/dev/ptpN` ; elle peut être asservie par PTP et sert de référence au **timestamping matériel**.

Le **timestamping matériel** (*hardware timestamping*) date une trame au plus près de la carte réseau, à l'émission ou à la réception. Le **timestamping logiciel**, lui, date le paquet lorsqu'il atteint la pile ou la socket : il inclut mécaniquement le réveil, l'ordonnanceur, les interruptions et les copies. La différence est considérable sur un flux de market data : un timestamp matériel situe l'arrivée du paquet à quelques dizaines de nanosecondes du fil, tandis qu'un timestamp applicatif mesure tout le chemin parcouru jusqu'à la lecture. Attention toutefois : un timestamp matériel n'est pas magique. Il suppose que la PHC est elle-même synchronisée sur une référence commune, que le pilote et la NIC exposent le bon point de référence (MAC, PHY ou SerDes), et que l'application convertit correctement ce temps dans son domaine. Un timestamp NIC comparé directement à un timestamp applicatif sans conversion produit des latences négatives ou des distributions absurdes ; c'est le premier symptôme d'un mélange de domaines.

| Source de temps | Origine | Résolution / portée | Usage typique | Piège |
|---|---|---|---|---|
| TSC | Cycles CPU | ns, local au cœur/socket | Durées très courtes | Turbo, migration de cœur, non synchronisé entre machines |
| `CLOCK_MONOTONIC` | Noyau, depuis le boot | ns, local à la machine | Mesure de durées, timeouts | Ne se compare pas entre machines |
| `CLOCK_REALTIME` | Noyau, UTC | ns, ajustable | Journaux, corrélation | Peut sauter lors d'un ajustement NTP/PTP |
| PHC | Carte réseau | ns, matériel | Horodatage paquet, PTP | Doit être synchronisée et convertie |
| Horloge exchange | Fournisseur de marché | ns/µs, externe | Latence de bout en bout | Incertitude de synchronisation à documenter |

Une bonne règle est de **déclarer le domaine de chaque timestamp** dans les structures et les logs : `ts_nic_phc`, `ts_app_monotonic`, `ts_exchange_utc`, avec la conversion et l'incertitude associées. Pour la latence d'ingestion, comparez le timestamp NIC converti et le timestamp applicatif dans le même domaine ; entre deux sites, ajoutez l'incertitude des deux horloges. Une latence apparente de 10 µs avec des horloges connues à ±5 µs est une mesure de 10 µs ± 10 µs : cette honnêteté évite de fausses conclusions avant/après.

### 5.2 PTP, BMCA et le rôle des switches

**PTP** (*Precision Time Protocol*, norme IEEE 1588 / IEC 61588) synchronise des horloges sur un réseau local avec une précision allant de la sous-microseconde à la nanoseconde selon le matériel et la configuration. Il s'appuie sur un **grandmaster** (GM), source de temps de référence, et sur un échange de messages horodatés entre maître et esclaves. Le maître envoie un **Sync** à l'instant `t1` ; l'esclave le reçoit à `t2`. En mode *one-step*, le timestamp `t1` est inséré dans le paquet à la volée ; en mode *two-step*, il part dans un message **Follow_Up** ultérieur, car le matériel ne peut souvent pas réécrire la trame en cours d'émission. L'esclave envoie ensuite un **Delay_Req** à `t3` et reçoit un **Delay_Resp** contenant `t4`, l'instant de réception côté maître. En supposant le chemin symétrique, on calcule :

```text
offset = ((t2 - t1) - (t4 - t3)) / 2
délai  = ((t2 - t1) + (t4 - t3)) / 2
```

Le **BMCA** (*Best Master Clock Algorithm*) élit le grandmaster à partir des **Announce** en comparant `priority1`, `clockClass`, `clockAccuracy`, `offsetScaledLogVariance`, `priority2`, puis `clockIdentity`. Forcez le GM attendu via les priorités et filtrez les `Announce` indésirables, sinon une VM ou un switch peut devenir grandmaster. Les messages circulent en Ethernet L2 (EtherType `0x88F7`) ou en UDP/IPv4 (ports `319` et `320`), sur le multicast `224.0.1.129`, TTL 1. Les **domaines PTP** (`domainNumber`) isolent les instances ; un mauvais domaine ou un profil différent (IEEE 1588, G.8275.1/.2, 802.1AS) produit des messages ignorés ou des corrections incohérentes.

Le point crucial est le comportement des **switches**. Un **transparent clock** (TC) mesure le temps de résidence d'un message PTP et l'ajoute au champ **`correctionField`** ; en E2E il corrige maître-esclave, en P2P il mesure aussi le délai de chaque lien. Sans cette correction, la résidence dans les files : des dizaines de microsecondes à quelques millisecondes sous charge : s'ajoute à l'erreur de synchronisation. Une **boundary clock** (BC) termine PTP sur chaque port et régénère le temps : plus précis, plus complexe à exploiter. Vérifiez que le switch « PTP aware » date réellement dans le matériel et corrige la résidence sous charge ; un `correctionField` ignoré ou erroné introduit des microsecondes d'erreur invisibles.

### 5.3 Offset, dérive, jitter et holdover : lire les chiffres

Trois grandeurs décrivent l'état d'une horloge. L'**offset** est l'écart instantané entre l'horloge locale et la référence. La **dérive** (*drift*) est la vitesse de variation de cet écart, exprimée en **ppm** (parties par million) : `1 ppm = 1 µs/s = 3,6 ms/h = 86,4 ms/jour`. Le **jitter** est la dispersion rapide de l'offset autour de sa tendance. Ces trois grandeurs appellent des actions différentes : un offset constant se compense si on le connaît, une dérive lente est corrigée par l'asservissement (*servo*) de `ptp4l` ou `phc2sys`, tandis qu'un saut brutal doit alerter et être corrélé à un événement PTP ou NTP. Une dérive résiduelle de seulement 1 ppm sur une heure décale les horloges de 3,6 ms, soit plusieurs ordres de grandeur au-delà d'un budget de latence de trading : la synchronisation doit être continue, pas ponctuelle.

Le calcul d'offset du TP 5 illustre la lecture attendue. Avec la série `[12, 9, 7, 4, 2, -1, -3, -6]` µs échantillonnée sur 60 secondes, on obtient une moyenne de 3,0 µs, un écart maximal absolu de 12 µs et une pente de `(-6 − 12) / 60 = -0,30 ppm`. Le verdict est `OK` si le seuil d'offset (par exemple 50 µs) est respecté et si la dérive reste sous le seuil (par exemple 1 ppm). Remarquez qu'une moyenne faible peut cacher un jitter ou un saut : il faut regarder la série, le maximum et la tendance, pas seulement la moyenne. Un offset de ±10 µs sur deux machines peut créer jusqu'à ±20 µs d'erreur sur un aller-retour ; une latence négative est presque toujours le signe d'un mauvais domaine, d'un signe inversé ou d'une conversion erronée.

| Critère | PTP | NTP |
|---|---|---|
| Précision typique | Sous-µs à ns avec matériel et TC/BC | Milliseconde en LAN, quelques ms en WAN |
| Horodatage | Matériel NIC/switch, PHC | Logiciel (parfois matériel côté noyau) |
| Infrastructure | GM, switches PTP-aware, domaines, profils | Serveurs NTP/chrony, routeurs |
| Intervalle de synchronisation | Souvent 1 s, ou 125 ms en telecom | 64 s et plus, adaptatif |
| Robustesse WAN | Sensible à la topologie et aux files | Éprouvé, tolère latence et pertes |
| Usage trading | Référence commune pour mesures et logs | Supervision, secours, machines non équipées |

PTP n'est pas « NTP en mieux » en toutes circonstances : sans switches transparents, sans matériel compatible et sans supervision, PTP peut être moins fiable que NTP. En pratique, on exploite souvent les deux : PTP pour la précision et l'horodatage matériel, NTP/chrony pour la supervision et le repli, avec une détection claire du domaine utilisé par chaque mesure. La **seconde intercalaire** (*leap second*) et le **smearing** compliquent les comparaisons : deux systèmes peuvent être « à l'heure » avec des conventions différentes (UTC, TAI, smeared UTC). Documentez la convention et évitez toute comparaison naïve autour d'un saut.

Le **holdover** désigne la capacité de l'horloge locale à continuer de donner l'heure quand la référence disparaît. La qualité de l'oscillateur (TCXO, OCXO, rubidium) et la stabilité thermique déterminent la dérive pendant cette période. Un résidu de 0,3 ppm accumule 1,08 ms par heure ; un oscillateur à 0,01 ppm n'accumule que 36 µs par heure. Définissez une durée maximale de holdover, surveillez l'offset prévu par rapport au budget et dégradez explicitement le comportement (avertir, élargir l'incertitude, suspendre les décisions dépendant de la latence) au lieu de continuer silencieusement. Un pas de rattrapage après holdover doit être identifiable dans les mesures, sinon une latence apparente devient ininterprétable.

### 5.4 Mettre en œuvre, surveiller et sécuriser le temps

Le timestamping matériel s'active côté socket (`SO_TIMESTAMPING` avec les options matérielles) et côté pilote (`SIOCSHWTSTAMP` ou configuration `ptp4l`). Vérifiez d'abord ce que la NIC déclare savoir faire : `ethtool -T <interface>` liste les capacités (`hardware-transmit`, `hardware-receive`, `hardware-raw-clock`) et l'index de la PHC. Un support déclaré ne garantit pas la précision réelle : mesurez-la sur votre plateforme, avec et sans charge. Ensuite, `ptp4l -i <interface> -m -s` fait fonctionner l'esclave et affiche l'offset maître, le délai de chemin et l'état du servo ; `phc2sys -s <interface> -c CLOCK_REALTIME -m` aligne l'horloge système sur la PHC. Attention au sens de synchronisation : inverser `phc2sys` ou l'asservir sur une mauvaise source crée une boucle ou masque une dérive. Après un démarrage, un pas initial est normal ; un pas en pleine session est un incident à journaliser et à corréler avec les mesures.

```bash
timedatectl
chronyc tracking
ethtool -T eth0
ptp4l -i eth0 -m -s
phc2sys -s eth0 -c CLOCK_REALTIME -m
pmc -u -b 0 'GET TIME_STATUS_NP'
```

Les modes de défaillance à couvrir dans le runbook : perte du GM ou des `Announce` (bascule BMCA, holdover), dérive de l'oscillateur, asymétrie ou `correctionField` erroné, switch non PTP, VLAN/PCP qui filtre PTP, mauvais domaine ou profil, congestion ou CPU saturé, `tx_timestamp_timeout` dépassé, arrêt de `phc2sys`, seconde intercalaire, virtualisation sans `/dev/ptp`, ou NTP activé en parallèle. Chaque mode a un symptôme mesurable, `master offset` qui grandit, `freq` qui sature, `gmPresent=0`, `timeTraceable=0`, et une action associée.

Le temps est aussi une **dépendance de sécurité**. PTP est un protocole de confiance par défaut : un équipement malveillant ou mal configuré peut annoncer un meilleur grandmaster et décaler toute la salle, faussant journaux, signatures et décisions. Mesures : ACL et filtrage des messages PTP, ports inutilisés désactivés, VLAN de management séparé, authentification (TLV d'intégrité, 802.1AS), alerte sur tout changement de GM, accès privilégié restreint et journalisé, protection des récepteurs GNSS contre brouillage et spoofing, mises à jour de firmware. Journalisez l'offset et la qualité de synchronisation **avec** vos mesures de latence : un p99 de 50 µs n'a pas la même valeur si l'horloge dérive de 100 µs. Le TP 5 se conclut par une décision (corriger le servo, alerter, basculer en mode dégradé) et non par un simple chiffre.

[Approfondir : comprendre les concepts du module 5 →](cours-complet.html#50-comprendre-les-concepts)

[Approfondir : mesurer et vérifier PTP →](cours-complet.html#51-mesurer-et-verifier)

[Approfondir : TP 5, offsets, dérive et décision →](cours-complet.html#52-tp-5-offsets-derive-et-decision)

> **À retenir** : Une mesure de latence n'est fiable que si les horloges le sont. Déclarez le domaine de chaque timestamp, convertissez vers un référentiel commun, activez l'horodatage matériel quand la NIC le permet, et surveillez séparément offset, dérive et jitter. PTP n'est précis que si les switches corrigent la résidence et si le grandmaster est maîtrisé ; prévoyez la redondance, le holdover et la sécurité du temps.

## 6. Capture, observabilité et diagnostic : trouver la preuve sans créer le problème

### Vue d'ensemble

Diagnostiquer une latence, c'est un travail de détective : on part d'un symptôme (« le p99 monte ») et on cherche une **preuve horodatée**. Chaque outil éclaire un étage différent :

- `ethtool -S` : compteurs de la carte réseau (drops, erreurs, ring) ;
- `ss -tin` et `nstat -az` : sockets, retransmissions, files, RTT ;
- `perf`, `ftrace` et eBPF : réveils, ordonnanceur, fonctions chaudes ;
- `tcpdump` : le contenu exact des paquets, mais attention : capturer consomme du CPU et peut créer le ralentissement que vous cherchez.

Deux règles d'or : **lire les compteurs en deltas corrélés à la charge** (pas un instantané isolé), et relier les mesures par une **horloge commune**. Un `drop` sur la NIC, une latence applicative et un retard de timestamp peuvent décrire le même incident à trois endroits différents.

![Du symptôme à la preuve : les quatre étages à interroger et la règle de l'horloge commune](assets/10-diagnostic.svg)

### 6.1 Niveaux d'observabilité et budget d'instrumentation

Observer un système à faible latence est un compromis permanent : une capture complète peut saturer le disque, le CPU et la NIC ; un échantillonnage trop discret rate l'événement rare qui explique le p99. La bonne stratégie est **multi-niveaux** et **asynchrone**. Les compteurs matériels et noyau tournent en permanence parce qu'ils coûtent peu ; les traces et les captures sont déclenchées par un seuil, une erreur ou une fenêtre de diagnostic, et elles sont **bornées** en durée, en taille et en filtre. Le diagnostic doit pouvoir répondre à quatre questions distinctes : le paquet est-il arrivé ? quand ? a-t-il été rejeté, et où ? combien de temps a-t-il attendu à chaque étage ? où l'application l'a-t-elle traité ? Une capture ne doit jamais être la seule source de vérité : si les compteurs sont muets, on ne sait pas si l'outil d'observation a manqué l'événement ou si le système est réellement sain.

| Couche | Ce qu'elle prouve | Coût typique | Fréquence | Rétention |
|---|---|---|---|---|
| Physique / NIC | Trame reçue, CRC, pause, négociation, lien | Quasi nul (registres) | 1 à 10 s | Semaines |
| Ring / pilote | Débit accepté, drops, coalescing, NAPI | Faible | 1 à 10 s | Semaines |
| Noyau / socket | Files, retransmissions, erreurs, réveils | Faible à moyen | 1 à 10 s | Jours à semaines |
| Application | Latence par étage, gaps, profondeur de file | Moyen (compteurs par cœur) | 100 ms à 1 s | Jours |
| Trace ponctuelle | Chemin exact d'un paquet ou d'un échec | Moyen à élevé | Déclenchée | Heures à jours |
| Capture paquet | Contenu, séquence, acquittement, timing fin | Élevé (CPU, disque, I/O) | Déclenchée et bornée | Minutes à heures |

Le **budget d'instrumentation** se chiffre lui aussi. Sur un cœur à 3,2 GHz, visez moins de 0,5 % de CPU pour les compteurs permanents, moins de 2 % pour un échantillonnage `perf` à 99 Hz pendant un diagnostic, et acceptez ponctuellement 5 à 15 % pour une capture complète déclenchée sur un serveur dédié. Ces valeurs ne sont pas des lois : elles se mesurent en comparant débit et p99 avec et sans instrumentation, à charge identique, sur une machine de référence. Trois principes limitent la dérive : **borner** chaque source (taille, durée, cardinalité des étiquettes), **séparer** la collecte du chemin critique (buffer asynchrone, disque dédié, export hors bande) et **corréler** les couches par un identifiant commun, session, numéro de séquence, timestamp matériel, identifiant de transaction.

Avant toute manipulation, **préservez l'état** : compteurs NIC, `ss -ti`, `nstat`, `/proc/interrupts`, journaux applicatifs et offset PTP. Un redémarrage efface les files et réinitialise les compteurs. De même, une instrumentation sur le chemin chaud (log par message, écriture synchrone, sérialisation JSON) devient une source de retard. Préférez des compteurs agrégés par cœur, des histogrammes en mémoire et un export périodique.

### 6.2 Compteurs NIC et noyau : lire en deltas, pas en instantanés

`ethtool -S <interface>` expose des compteurs de sémantique différente qu'il faut classer avant de les interpréter : réception (`rx_packets`, `rx_bytes`, `rx_discards`, `rx_errors`, `rx_missed_errors`, `rx_out_of_buffer`, `rx_no_buffer_count` selon le pilote), transmission (`tx_discards`, `tx_errors`, `tx_timeout`), contrôle et pause (`rx_pause`, `tx_pause`, `rx_prio*_pause`), et parfois des compteurs par queue. Un `rx_missed_errors` qui augmente signale généralement un ring plein ou un cœur trop lent à vider les descripteurs, pas une erreur physique ; un compteur CRC/FCS en hausse oriente vers un câble, une optique ou un transceiver ; un `tx_discards` peut venir d'un ring d'émission plein. Beaucoup de compteurs matériels sont des entiers 32 bits qui **débordent** (wrap), et ils ne sont pas lus atomiquement : collectez par **delta** sur une fenêtre courte, avec gestion explicite du wrap, et ne comparez jamais deux instantanés pris à des moments différents sur deux machines sans tenir compte du décalage.

Complétez par `ethtool -g` (tailles des rings), `ethtool -c` (coalescing), `ethtool -l` (queues), `ethtool -T` (timestamping), `ethtool -i` (pilote, firmware, bus) et `ethtool -x` (RSS). Côté noyau, `/proc/net/softnet_stat` donne par cœur les paquets traités, les drops de backlog (`dropped`), les **`time_squeeze`** (budget NAPI épuisé avant que le ring soit vide) et les `cpu_collision`. Un `time_squeeze` élevé signifie que le polling NAPI n'a pas fini dans son budget : on peut ajuster `net.core.netdev_budget` et `net.core.netdev_budget_usecs` avec prudence, mais la vraie réponse est souvent de réduire la charge par queue ou de répartir les flux. `/proc/net/snmp` et `/proc/net/netstat` exposent les compteurs TCP/UDP/IP (`RcvbufErrors`, `InErrors`, `ListenDrops`, retransmissions) ; `nstat -az` fournit des deltas et inclut les compteurs désactivés ; `ss -ti` montre par socket fenêtres, RTT, `cwnd`, `bytes_acked`, `unacked` et état des files. Attention, `ss` est un instantané : il ne remplace pas une série temporelle.

| Indice observé | Première hypothèse | Vérification / contre-mesure |
|---|---|---|
| `rx_out_of_buffer` en hausse | Ring RX trop petit ou cœur trop lent | Débit par queue, ring, affinité IRQ, NAPI |
| `time_squeeze` en hausse | Budget NAPI insuffisant ou rafale | Compter par cœur, répartir, ajuster le budget |
| `RcvbufErrors` / drops socket | Buffer applicatif plein, lecture trop lente | `ss -ti`, temps de traitement, ralentir l'amont |
| Retransmissions TCP en hausse | Perte, congestion, RTT mal estimé | `ss -ti`, compteurs NIC/switch, capture ciblée |
| CRC/FCS en hausse | Physique, optique, transceiver | Câble, optique, température, FEC |
| Pause frames en hausse | Congestion aval, buffer de switch | Queues, PFC/ECN, priorités, débits |

```bash
ethtool -S eth0 | grep -Ei 'err|drop|miss|pause|buf'
ethtool -g eth0; ethtool -l eth0; ethtool -x eth0
awk 'NR>1 {print $1, $2, $3, $4, $5}' /proc/net/softnet_stat
nstat -az | grep -E 'TcpRetrans|Listen|Rcvbuf|InErrors'
ss -tin
```

La lecture **cohérente** raisonne en variations corrélées au débit et à la charge : un drop isolé peut être bénin, un `time_squeeze` qui croît à chaque rafale est un incident. Affichez chaque compteur avec sa charge et sa fenêtre : un delta sans dénominateur ne prouve rien. Vérifiez aussi que le compteur n'agrège pas plusieurs causes et que le pilote ou le firmware n'a pas renommé les files ; revalidez la correspondance compteur → cause après chaque mise à jour.

### 6.3 eBPF, perf et ftrace : portée, coût et sécurité

Les trois outils n'observent pas au même endroit. **ftrace** trace des fonctions du noyau et des événements prédéfinis ; `function_graph` produit un graphe d'appels très riche mais très coûteux, à réserver à un appel ciblé pendant quelques secondes. **perf** échantillonne des cycles, des cache-misses, des branches ou des événements logiciels et produit des profils statistiques : `perf stat -a -- sleep 5` lit les compteurs matériels, `perf record -F 99 -g` échantillonne à 99 Hz, `perf top` donne une vue live. Un échantillonnage à 1 000 Hz sur tous les cœurs dégrade déjà un système tendu ; commencez bas et montez seulement si le phénomène est rare. Pour un problème de réveil ou d'ordonnancement, `perf sched` et les tracepoints `sched:sched_switch`, `sched:sched_wakeup`, `irq:softirq_*` sont souvent plus utiles qu'un flame graph global.

**eBPF** attache des programmes vérifiés à des tracepoints, kprobes, uprobes, sockets, programmes XDP ou cgroups, avec des maps par cœur et un ring buffer vers l'espace utilisateur. C'est l'outil le plus précis pour corréler un événement noyau et un processus, mais chaque sonde a un coût et chaque map a une cardinalité. Les pièges sont classiques : une sonde placée sur une fonction appelée par paquet coûte par paquet ; une map indexée par flux explose en mémoire ; une `kprobe` sur une fonction en ligne ou renommée casse silencieusement au changement de noyau ; un programme qui écrit trop dans le ring buffer perd des événements et fausse l'analyse. Préférez les **tracepoints stables** aux kprobes, agrégez dans le noyau avec des maps `percpu`, échantillonnez avec un aléatoire, et mesurez toujours le surcoût en A/B. Les programmes eBPF exigent des privilèges contrôlés (`CAP_BPF`, `CAP_PERFMON` selon la version du noyau) ; une erreur du vérificateur est un signal de sécurité, pas un obstacle à contourner.

`perf` et ftrace lisent adresses et symboles : `kptr_restrict`, `perf_event_paranoid` et `lockdown` encadrent cet accès. En production, ouvrez ces droits à un compte dédié, pendant une fenêtre journalisée, puis refermez-les. Gardez aussi en tête la limite du **flame graph** : il montre où passe le CPU sur une durée, pas quand ni pourquoi un paquet a été retardé. Choisissez l'observation selon la question : « qui consomme le CPU ? » ou « pourquoi ce paquet est-il en retard ? », et non par habitude.

### 6.4 Captures bornées, diagnostic de bout en bout et analyse de trace

Une capture se dimensionne **avant** d'être lancée. Le débit écrit approximatif vaut `paquets/s × (snaplen + en-têtes de capture) × 8` bits/s. À 250 000 paquets/s avec un `snaplen` de 128 octets et 64 octets d'en-tête de capture, on écrit environ 48 Mo/s, soit 2,9 Go/min : une capture « de quelques minutes » peut remplir un disque et perturber les journaux. Avec un `snaplen` de 64 octets et un filtre limité à un port, le volume chute d'un ordre de grandeur. Le **filtre** doit être posé au plus tôt (`pcap-filter` compilé en BPF dans le noyau, ou filtre XDP/eBPF avant la pile), puis on borne le `snaplen`, la durée, la taille et la rotation. Pour un flux de marché, capturer les en-têtes et les numéros de séquence suffit à diagnostiquer les gaps ; pour un ordre, la conservation de la charge utile peut être une obligation réglementaire, à traiter avec chiffrement au repos, contrôle d'accès, rétention et journal d'accès.

```text
#Capture bornée : filtre strict, buffer noyau, rotation, arrêt automatique
tcpdump -i eth0 -nn -tttt -s 128 -B 131072 -C 200 -W 5 -G 60 \
  -w /data/captures/flow_%Y%m%d_%H%M%S.pcap 'udp port 12345 and host 10.20.0.5'
```

Les options dépendent de la version de `tcpdump` : `-B` fixe le buffer noyau en KiB, `-C` la rotation en Mo, `-W` le nombre de fichiers, `-G` la durée par fichier. Testez la commande sur une machine de référence. `dumpcap` gère les anneaux ; `tshark` peut n'écrire que des champs ciblés. Écrivez sur un disque dédié, surveillez l'espace libre et arrêtez automatiquement si le disque se remplit. En conteneur, vérifiez le namespace réseau et les capacités (`CAP_NET_RAW`, `CAP_NET_ADMIN`). Une capture oubliée est un risque de sécurité et une source de bruit.

Le vocabulaire du diagnostic doit être précis, car les remèdes diffèrent. Un **drop** est un rejet explicite (ring plein, buffer socket plein, limite de débit, ACL) ; une **perte** est un paquet qui n'arrive jamais à l'application (physique, switch, route, filtre, mauvaise session) ; un **retard** est un paquet livré plus tard que prévu (file, coalescing, ordonnanceur, réveil, verrou) ; une **attente applicative** est un paquet arrivé à temps mais traité tard (backlog, parsing, garbage collector, journal synchrone). Un même symptôme « p99 élevé » peut venir de ces quatre familles, et une capture qui montre un paquet tardif ne prouve pas que le réseau est coupable. Procédez dans l'ordre du chemin : trame arrivée ? NIC l'a-t-elle acceptée ? noyau l'a-t-il traitée ? socket l'a-t-elle reçue ? application l'a-t-elle lue et traitée ? chemin retour en cause ? À chaque étape, notez la métrique qui confirme ou **infirme** l'hypothèse, et ne changez qu'un paramètre à la fois.

Le cas de l'analyse de trace du module 6 illustre la méthode. Sur les arrivées `[0, 12, 23, 35, 50, 70, 95, 130, 180, 250]` µs avec un intervalle attendu de 12 µs, les intervalles sont `[12, 11, 12, 15, 20, 25, 35, 50, 70]` µs : le retard devient visible à partir du sixième paquet et culmine à 70 µs, avec un écart-type (`jitter`) d'environ 19,26 µs. Les séquences `1001` à `1006` puis `1008` à `1011` révèlent un trou `(1007, 1007)` : il y a à la fois **retard** et **perte**. Pour un flux de market data, un gap de séquence est plus grave qu'une arrivée tardive car l'application doit décider si elle peut continuer sur un état incomplet ou déclencher une récupération (snapshot, rejeu). Pour un flux à 10 000 messages/s, une fenêtre de 60 secondes donne 600 000 échantillons et rend un p999 interprétable ; pour un flux à 10 messages/s, un p99 sur une minute ne repose que sur quelques observations.

Enfin, le **coût de l'observation** est une variable de performance : comparez p99 et débit avec et sans instrumentation, à charge et durée égales. Si l'écart est du même ordre que le phénomène étudié, l'outil fait partie du problème : réduisez la granularité, échantillonnez, agrégez dans le noyau ou déportez la collecte vers un port miroir. Consignez commande, heure, version, résultat, limite et décision. Le piège final est de conclure trop vite sur un échantillon trop mince ou une capture qui a créé le retard qu'elle prétend mesurer.

[Approfondir : comprendre les concepts du module 6 →](cours-complet.html#60-comprendre-les-concepts)

[Approfondir : du symptôme à la mesure →](cours-complet.html#61-du-symptome-a-la-mesure)

[Approfondir : atelier, analyser une trace synthétique →](cours-complet.html#62-atelier-analyser-une-trace-synthetique)

> **À retenir** : Diagnostiquez du symptôme vers la mesure : compteurs en permanence, traces et captures déclenchées et bornées. Lisez les compteurs en deltas corrélés à la charge, distinguez drop, perte, retard et attente applicative, alignez tous les timestamps dans un même domaine, et vérifiez que l'outil d'observation ne crée pas la latence que vous cherchez.

## 7. Architecture du chemin critique : concevoir un parcours court, redondé et observable

### Vue d'ensemble

Concevoir le chemin critique, c'est tracer un itinéraire : bourse → switch → NIC → ring → cœur isolé → application → risque → ordre. Trois questions guident toutes les décisions :

- **Quel est le chemin le plus court** qui respecte la sécurité et le contrôle ? Chaque proxy, sidecar, pare-feu ou overlay ajoute des files, de la latence et des pannes.
- **Quels sont les domaines de panne ?** Deux liens qui passent par le même switch ne sont pas deux chemins indépendants.
- **Comment bascule-t-on ?** Une redondance non testée est une hypothèse. Le plan de management (logs, PTP, capture) reste hors du chemin critique.

![Architecture redondée : deux chemins distincts, un ring, un cœur isolé et un plan de management séparé](assets/08-architecture.svg)

### 7.1 Le chemin de bout en bout et le choix d'hébergement

Une architecture de trading à faible latence se conçoit **de bout en bout**, pas composant par composant. Le chemin critique relie l'exchange, le réseau, la NIC, le noyau ou le bypass, l'application, la **risk gateway** (passerelle de contrôle des risques), l'émission des ordres et l'accusé de réception. Chaque élément ajouté (pare-feu, proxy, équilibreur de charge, sidecar, chiffrement, collecteur synchrone) ajoute un saut, une file et un point de panne. La bonne question n'est donc pas « quel composant est le plus rapide ? » mais « quel chemin le plus court et le plus déterministe satisfait les exigences de sécurité, de contrôle et de supervision ? ». Un chemin plus long mais stable peut battre un chemin court dont le p99 s'envole sous charge.

Le choix d'hébergement découle de l'exigence dominante. La **colocation** rapproche les serveurs de l'exchange : elle réduit la propagation (quelques dizaines de microsecondes par centaine de kilomètres de fibre) et donne accès au matériel, à la NIC et à PTP, au prix de contraintes de baie et d'exploitation. Le **cloud public** apporte élasticité et déploiement rapide, mais ajoute virtualisation, overlay et bruit voisin : il convient à la recherche et au backtest. L'architecture **hybride** combine recherche dans le cloud et exécution colocalisée sur bare metal. Une **VM** convient aux services non critiques ; une **SmartNIC/DPU** déporte contrôle et isolation, avec plus de complexité. Définissez toujours la frontière de confiance entre environnements et vérifiez que le secours ne partage pas les dépendances (DNS, annuaire, messagerie, région) du site primaire.

| Architecture | Force | Faiblesse | Usage typique |
|---|---|---|---|
| Colocation bare metal | Propagation minimale, matériel et PTP maîtrisés | Coût fixe, capacité limitée, opérations sur site | Exécution d'ordres, market data critique |
| Colocation VM / nuage privé | Mutualisation, industrialisation | Hyperviseur, virtio, bruit voisin, IOMMU | Services moins critiques, préproduction |
| Cloud public | Élasticité, déploiement rapide, services managés | Jitter, overlay, contrôle limité, sortie coûteuse | Recherche, backtest, analytics, débordement |
| Hybride | Recherche cloud, exécution colocalisée | Complexité de synchronisation et de gouvernance | Cas le plus fréquent en trading |
| SmartNIC / DPU | Déport du contrôle, isolation, virtio accéléré | Complexité, dépendance fournisseur, observabilité | Séparation contrôle/données à grande échelle |

Le budget de latence rend ces compromis mesurables. Pour un flux d'ordre de bout en bout avec une enveloppe de 400 µs, on peut répartir par exemple 30 µs pour la propagation et les switches, 20 µs pour la NIC et PCIe, 40 µs pour la pile noyau et la socket, 120 µs pour le parsing et la décision, 50 µs pour le contrôle des risques, 60 µs pour la sérialisation et l'émission, et 80 µs de marge. Ce budget n'est pas une prévision : c'est un **contrat de mesure** qui précise la charge, la taille des messages, la définition du p99, la fenêtre, le nombre d'échantillons et la précision des horloges. Si la mesure de bout en bout dépasse la somme des segments, il manque un étage non instrumenté (proxy, switch, attente de verrou, ordonnanceur) ou une différence d'horloge. À chaque changement de pilote, de version ou de switch, comparez chaque étage à son enveloppe, pas seulement le total.

### 7.2 Redondance, domaines de panne et temps de convergence

La redondance utile se raisonne en **domaines de panne**, pas en nombre de composants. Deux NIC dans le même serveur reliées au même switch ne protègent pas d'une panne de switch ; deux switches dans la même baie ne protègent pas d'une coupure d'alimentation ou de refroidissement ; deux chemins qui partagent le même grandmaster PTP ou le même routeur de bordure ne protègent pas de leur défaillance. Pour chaque composant, demandez ce qui tombe avec lui : alimentation, baie, ToR (*Top of Rack*), spine, transceiver, firmware, outil de configuration ou opération humaine. Une architecture se juge sur son **pire chemin** et sur l'indépendance réelle de ses secours. Un système à 90 % d'utilisation nominale n'a pas de marge pour absorber la panne d'un pair : gardez au moins un cœur de réserve pour les IRQ, la supervision et les pics, et définissez le **mode dégradé**, quels flux sont abandonnés, quels ordres sont bloqués, quelles fonctions sont désactivées, comment on décide du retour à la normale.

| Domaine de panne | Composants affectés | Prévention | Reprise attendue |
|---|---|---|---|
| Cœur / CPU | Thread applicatif, IRQ, polling | Isolation, redondance serveur, N+1 | Secondes à minutes |
| NIC / PCIe | Queue, timestamping, lien | Deux NIC, deux slots, pilotes testés | Secondes |
| Switch / ToR | Tous les liens du rack | Deux ToR, MLAG ou routage redondé | Millisecondes à secondes |
| Lien / optique | Flux traversant le lien | Deux liens, deux chemins, BFD | Millisecondes à secondes |
| Alimentation / refroidissement | Baie entière | Deux arrivées, onduleur, baie distincte | Minutes à heures |
| Horloge | Timestamps, ordonnancement | Deux grands maîtres, holdover, GNSS | Microsecondes à secondes |
| Configuration | Plusieurs serveurs | Versionnement, déploiement progressif, rollback | Minutes |
| Dépendance externe | Session, DNS, authentification | Cache, chemin de secours, suppression du chemin critique | À borner explicitement |

Le **mode de redondance** change le comportement pendant la panne. En actif/passif, le standby doit être chaud : configuration chargée, sessions établies ou rapidement rétablies : et la détection indépendante du composant fautif. En actif/actif, vérifiez la symétrie des chemins et le retour par le même équipement, sinon TCP souffre du déséquencement, ainsi que la capacité restante après perte d'un membre. En **bonding** 802.3ad (LACP), le hash répartit les flux : un flux unique reste sur un seul lien, donc la perte de ce lien coupe le flux même si l'agrégat existe ; le mode actif/passif bascule tout le trafic mais peut exiger des timeouts ARP ou des annonces gratuites. En **anycast**, la convergence BGP peut être plus lente que la détection locale et déplace le trafic sans prévenir.

Mesurez trois temps distincts : la **détection**, la **convergence** (le trafic arrive ailleurs) et le **rétablissement applicatif** (la session FIX redevient exploitable sans ordre dupliqué). Le budget doit couvrir leur pire cas. Les **RTO** (*Recovery Time Objective*, délai de reprise visé) et **RPO** (*Recovery Point Objective*, perte de données tolérée) se testent par injections de panne : coupure de lien ou de switch, arrêt de NIC, perte du grandmaster PTP, saturation d'une file, perte de 0,1 % des paquets multicast, arrêt du collecteur de journaux. Testez aussi le **retour à la normale** : une bascule réussie suivie d'un retour raté reste un incident.

### 7.3 Multicast, BGP, sécurité et contrôle hors du chemin

Le **multicast** sert le market data : un émetteur, plusieurs abonnés, un arbre de distribution. Entre **ASM** (*Any Source Multicast*, IGMPv2/v3 avec rendez-vous) et **SSM** (*Source-Specific Multicast*, IGMPv3 avec source spécifiée), SSM simplifie l'arbre et le filtrage ; ASM ajoute un point de rendez-vous (**RP**). Vérifiez le TTL, le filtrage par source et groupe, le support **PIM** (*Protocol Independent Multicast*), les tables multicast et le comportement en lien redondant (IGMP snooping, querier). La perte multicast est **silencieuse** côté UDP : l'application doit gérer un numéro de séquence par canal, détecter les gaps, distinguer perte, déséquencement et doublon, puis récupérer par snapshot ou rejeu. Un nouvel abonné reçoit le flux à partir du paquet suivant et doit attendre un snapshot. La **conflation** (ne garder que le dernier état par instrument) réduit la charge mais ajoute du retard et perd la séquence : distinguez-la d'une perte.

**BGP** (*Border Gateway Protocol*) et anycast servent à distribuer un service sur plusieurs sites, absorber un DDoS ou fournir un secours géographique, pas à optimiser la latence nominale. La convergence BGP (timers, détection de lien (**BFD**, *Bidirectional Forwarding Detection*), routeurs, préfixes) prend de quelques centaines de millisecondes à plusieurs dizaines de secondes, et le secours peut avoir une latence très différente. Préférez une topologie explicite et déterministe, et réservez BGP à la bordure. En anycast, vérifiez **symétrie** et **persistance** : une route qui change en cours de session casse TCP ; drainez proprement (retrait d'annonces, baisse de local-pref, BFD). Le **VXLAN** encapsule une trame Ethernet dans UDP/IP sur un underlay L3 : environ 50 octets d'en-tête (MTU à ajuster), un point d'encapsulation et de la variabilité ; sur un chemin ultra-critique, préférez souvent un underlay L3 explicite ou un réseau dédié.

La **sécurité** ne s'ajoute pas au milieu du chemin sans mesure. Un pare-feu *stateful* inspecte chaque paquet et ajoute latence, mémoire et point de panne. Séparez la politique du chemin des données : **ACL** stateless sur le switch, miroir **SPAN** ou tap vers une sonde **IDS** (*Intrusion Detection System*) hors ligne, broker de paquets, pare-feu bypass *fail-open*, ou proxy applicatif quand l'inspection du contenu l'exige. Le plan de **management** (SSH, collecte, déploiement) passe par un réseau hors bande ou un VLAN dédié, avec authentification forte et journalisation ; le plan de données applique un **deny par défaut** testé pour ne pas bloquer la récupération. Ne placez jamais DNS, annuaire ou collecteur de logs sur le chemin critique.

| Option de contrôle | Latence ajoutée | Sécurité | Comportement en panne | Piège |
|---|---|---|---|---|
| ACL switch stateless | Négligeable | Filtrage L3/L4, pas d'inspection | Forwarding selon la règle | Journal applicatif limité |
| Tap / SPAN + IDS | Nulle sur le flux | Détection, pas de blocage | La sonde peut tomber sans impact | Le miroir peut saturer le switch |
| Broker de paquets | Faible à moyenne | Filtrage centralisé, journalisation | Dépend du mode bypass | Latence de file si buffer |
| Pare-feu bypass fail-open | Faible en nominal | Stateful, inspection | Fail-open = perte de contrôle | Dérive de politique |
| Proxy applicatif | Élevée | Contenu, authentification, audit | Point de panne unique | Handshake, mémoire, sessions |

### 7.4 Modèle de conception, ADR et revue par propriétés

Un modèle simple décrit chaque flux en cinq couches. **Entrée** : NIC dédiée, queue RSS, IRQ sur un cœur dédié, ring dimensionné, timestamp matériel. **Traitement** : cœur isolé, mémoire NUMA locale, zéro copie si possible, parsing borné, aucune allocation dans le chemin chaud. **Sortie** : socket ou queue dédiée, `TCP_NODELAY`, pacing, buffer dimensionné, horodatage, acquittement. **Contrôle** : risk gateway, limites, **kill switch** (arrêt d'urgence), journal d'audit, métriques. **Secours** : deuxième NIC ou switch, chemin de secours, basculement testé, rollback documenté. Les points de rupture typiques se lisent dans ce modèle : un seul switch, une seule NIC, toutes les IRQ sur un cœur, un pare-feu stateful en ligne, un DNS ou un annuaire sur le chemin, un collecteur de logs synchrone, un disque partagé lent ou une configuration non versionnée.

La **revue de conception** vérifie des propriétés, pas des goûts. L'auteur fournit le schéma (données, management, temps), la liste des flux (source, destination, port, protocole, débit, budget), les composants et leur redondance, les décisions et le budget par étage. On parcourt chaque flux de bout en bout en demandant : où peut-il être perdu, retardé, altéré ? comment le sait-on ? comment revient-on à un état sain ? Les constats sont **classés** avec propriétaire, échéance et critère de vérification : « ajouter un compteur de drops par queue et une alerte à zéro, vérifiée par injection de perte » est actionnable ; « plus de supervision » ne l'est pas.

L'**ADR** (*Architecture Decision Record*) capture le contexte, la décision, les options écartées, les conséquences et le statut. Un ADR minimal contient : titre, date, statut (`proposé`, `accepté`, `remplacé`), contexte et forces, décision, alternatives écartées, conséquences, risques et plan de vérification. Exemples : colocation contre cloud, noyau contre AF_XDP ou DPDK, multicast contre unicast, PTP sur NIC dédiée contre horloge système, pare-feu stateful hors chemin, actif/passif contre bonding, politique de capture. Les ADR se versionnent avec le code et se lient aux tickets et aux runbooks.

L'atelier du module 7 audite une conception : NIC sur le nœud NUMA 0, application sur le nœud 1, IRQ sur les cœurs critiques, NIC et switch uniques, source PTP unique, capture permanente, pare-feu stateful et buffer de 8 Mo pour un lien 10 Gbit/s avec 80 µs de RTT. Le **BDP** vaut `10e9 / 8 × 80e-6 = 100 000` octets ; 8 Mo représentent 80 fois le BDP et ajoutent potentiellement des millisecondes de file. Le script produit sept constats, à classer selon l'impact (probabilité × gravité) et l'effort : les correctifs à fort impact et faible effort (affinité IRQ, capture réduite, buffer dimensionné, documentation) se traitent immédiatement ; ceux à fort impact et fort effort (redondance NIC/switch, second grandmaster) exigent un plan daté et un mode dégradé documenté. Chaque remédiation a un test de vérification : « IRQ réparties » se prouve par `/proc/interrupts` et une charge ; « redondance testée » par une coupure contrôlée et la mesure du temps de bascule et de perte de session.

[Approfondir : comprendre les concepts du module 7 →](cours-complet.html#70-comprendre-les-concepts)

[Approfondir : modèle de conception et ADR →](cours-complet.html#71-modele-de-conception)

[Approfondir : atelier, auditer une conception →](cours-complet.html#72-atelier-auditer-une-conception)

> **À retenir** : Une architecture faible latence est un chemin court, déterministe et observable, avec une redondance testée et des contrôles de sécurité placés intelligemment. Raisonnez en domaines de panne et en temps de détection, de convergence et de rétablissement applicatif ; documentez chaque décision dans un ADR, mesurez chaque étage contre son budget et n'ajoutez un saut que s'il est justifié.

## 8. Sécurité, isolation et durcissement : protéger sans ralentir le chemin

### Vue d'ensemble

La sécurité d'un système de trading est un château fort : des zones (réseau public, DMZ, zone d'exécution, management), des portes contrôlées et une règle, **le moindre privilège**. Le kernel bypass augmente le risque, car une application qui pilote la NIC contourne les garde-fous du noyau.

- **Qui peut approcher les actifs** (ordres, clés, positions, journaux) et par où : réseau, fichier, mémoire, périphérique, humain ?
- **Quels contrôles** : mTLS, filtrage VLAN, IOMMU, seccomp, LSM, secrets dans un coffre, kill switch indépendant.
- **Que se passe-t-il si un contrôle tombe ?** Refus (*fail-closed*) pour les ordres, mode dégradé documenté pour le reste.

![Zones, frontières et contrôles : extérieur, DMZ, zone d'exécution et plan de management séparé](assets/11-securite.svg)

### 8.1 Modèle de menace et frontières de confiance

La sécurité d'un système de trading ne se résume pas à un pare-feu. Le modèle de menace inclut l'accès physique à la baie, le vol de secrets, l'altération du code, l'injection d'ordres, la fuite de market data, le déni de service, l'erreur de configuration et l'insider. Un modèle utile part des **actifs** et des **flux**, pas des outils. Les actifs sont l'intégrité des ordres et des positions, les limites de risque, les données de marché, les credentials et clés de session, le code et la configuration, les journaux d'audit, la disponibilité du service et la réputation réglementaire. Les acteurs sont l'attaquant externe, l'insider malveillant ou négligent, la chaîne d'approvisionnement et les défaillances de processus. Le risque se lit comme probabilité × impact, avec une tolérance explicite par actif. L'objectif est de réduire le risque **sans créer un chemin critique plus lent ou plus fragile**.

| Actif | Menace principale | Impact | Contrôle prioritaire |
|---|---|---|---|
| Ordres et positions | Injection, altération, rejeu | Perte financière, conformité | Authentification, intégrité, limites, kill switch |
| Market data | Écoute, altération, spam, perte | Décision erronée, arrêt | Réseau dédié ou mTLS, validation, gaps, débit |
| Credentials et clés | Vol, fuite dans logs ou dépôt | Compromission de session | Coffre, rotation, portée minimale, hors environnement |
| Code et configuration | Altération de build, dépendance piégée | Exécution arbitraire | Build reproductible, signatures, revue, SBOM |
| Journal d'audit | Effacement, altération, fuite | Non-conformité, perte de preuve | Append-only, horodatage, accès restreint |
| Disponibilité | DDoS, saturation, boucle | Perte d'opportunité, incident | Bornes, backpressure, mode dégradé, redondance |

Les **frontières de confiance** doivent apparaître sur le schéma : Internet ou réseau de l'exchange vers la bordure, bordure vers le réseau de données, réseau de données vers le serveur, serveur vers la NIC ou le périphérique virtualisé, serveur vers le plan de management, et pipeline de build vers la production. Chaque franchissement doit avoir un contrôle identifié : filtrage, authentification, chiffrement, journalisation, ou absence physique de route. La méthode **STRIDE** (*Spoofing, Tampering, Repudiation, Information disclosure, Denial of service, Elevation of privilege*, usurpation, altération, répudiation, divulgation, déni de service, élévation de privilèges) aide à couvrir les catégories, mais elle ne remplace pas l'analyse des chemins réels et des modes de défaillance. Un actif sans menace identifiée est souvent un actif oublié.

### 8.2 Isolation en profondeur : du matériel à l'application

L'isolation commence au matériel et descend jusqu'au processus. Au niveau **physique**, baie fermée, accès journalisé, réseau de management séparé et équipements sans Internet non maîtrisé réduisent la surface. Au niveau **CPU et mémoire**, isolation des cœurs (`isolcpus`, `nohz_full`), cohérence NUMA, hugepages et `mlock` protègent la performance et limitent les fuites de pages, sans remplacer une isolation de sécurité. L'**IOMMU** (*Input-Output Memory Management Unit*) protège la mémoire des accès DMA d'un périphérique compromis ou mal configuré ; sans lui, un pilote ou un périphérique VFIO peut lire et écrire la mémoire de l'hôte. Le **VFIO** (*Virtual Function I/O*) expose un périphérique à l'espace utilisateur ou à une VM avec cette traduction ; groupes IOMMU et ACS conditionnent la granularité.

| Niveau | Mécanismes | Ce qui est protégé | Piège fréquent |
|---|---|---|---|
| Physique | Baie, accès, alimentation, console | Vol, coupure, altération | Console partagée sans traçabilité |
| CPU / mémoire | Isolation, NUMA, `mlock`, hugepages | Bruit, fuite de pages, performance | SMT non maîtrisé, pages non verrouillées |
| Périphérique | IOMMU, VFIO, groupes, ACS | DMA arbitraire, accès NIC | IOMMU désactivé pour gagner des µs |
| Noyau | Namespaces, cgroups v2, capabilities, seccomp, LSM | Élévation, accès aux ressources | Profil trop large ou non testé |
| Réseau | Netns, VRF, VLAN, ACL, eBPF cgroup | Mouvement latéral, fuite | Management sur le même VLAN |
| Application | Utilisateur dédié, allowlist, validation, limites | Injection, crash, abus | Secrets en variable d'environnement |

Pour un composant en **kernel bypass**, l'isolation doit être repensée. DPDK accède souvent aux périphériques via VFIO, aux hugepages et à des opérations privilégiées ; AF_XDP charge des programmes eBPF et ouvre des sockets spécifiques. Un processus **root** qui contourne la pile noyau contourne aussi une partie des contrôles réseau traditionnels (netfilter, iptables, certaines ACL locales). Compensez par un filtrage au niveau du switch ou du VF, un network namespace dédié, des **capabilities** minimales (`CAP_NET_RAW`, `CAP_BPF`, parfois `CAP_SYS_ADMIN` seulement si indispensable), un profil **seccomp** autorisant uniquement les appels système nécessaires et un **LSM** (*Linux Security Module* : AppArmor ou SELinux). Si le fournisseur ou le pilote impose root, isolez le composant sur une machine ou une VM dédiée et documentez l'exception comme risque résiduel.

Le **moindre privilège** se vérifie par les capacités effectives et les appels système, pas par le fichier de service. Un service systemd se durcit avec `User=`, `NoNewPrivileges=yes`, `PrivateTmp=yes`, `ProtectSystem=strict`, `ProtectHome=yes`, `RestrictAddressFamilies=`, `SystemCallFilter=`, `MemoryDenyWriteExecute=` et `CapabilityBoundingSet=`. Testez ensuite démarrage, pilotes, hugepages, timestamping et latence : une politique qui casse le chemin chaud ne sera pas maintenue. Pour les conteneurs, évitez `--privileged`, `hostPID`, `hostNetwork` non nécessaires et les montages sensibles. Vérifiez l'état réel avec `getpcaps`, `systemd-analyze security`, `ss -lntp` ou `dmesg | grep -i iommu` plutôt que le fichier de déploiement.

### 8.3 Segmentation réseau, secrets et journalisation

Le plan de **données** (market data, ordres, PTP) et le plan de **management** (SSH, métriques, journaux, déploiement) doivent être séparés physiquement ou par VLAN/VRF avec filtrage. Le management ne doit pas être joignable depuis le plan de données, sauf flux explicitement autorisés et journalisés. Le plan de données applique un **deny par défaut** : seuls les couples source/destination/port nécessaires sont ouverts, et le trafic sortant est filtré lui aussi pour qu'un serveur compromis ne puisse pas exfiltrer vers Internet. Pour les flux critiques, préférez des ACL stateless sur switch ou des filtres matériels aux règles dynamiques d'un hôte qui pourraient être modifiées par une compromission locale. La segmentation ne doit pas créer de dépendance critique : un annuaire ou un contrôleur d'accès placé sur le chemin de données est à la fois un point de panne et une cible. Vérifiez aussi la **fuite de métadonnées** : DNS, NTP, mises à jour automatiques, télémétrie ou journaux de connexion peuvent révéler l'activité.

| Zone | Contenu | Accès autorisé | Contrôle |
|---|---|---|---|
| Management | SSH, Ansible, collecte, sauvegardes | Bastion, comptes nominatifs | MFA, journalisation, VLAN dédié |
| Ingestion marché | Multicast ou unicast exchange | Flux exchange uniquement | ACL, IGMP/SSM, débit, capture déclenchée |
| Sortie ordres | Sessions FIX/TCP vers exchange | Destinations et ports précis | mTLS ou lien dédié, limites, kill switch |
| Temps | Grandmaster et switches PTP | Équipements PTP | Domaine PTP, ACL, surveillance offset |
| Build / artefacts | Registry, dépôt, CI | Production en pull-only | Signature, scan, RBAC |
| Hors bande | Console, alimentation | Astreinte | Accès physique et journal |

Les **secrets** (clés privées, mots de passe de session, jetons d'API) doivent être générés par un générateur cryptographique, stockés dans un coffre ou un KMS, distribués avec une portée minimale et une durée courte, puis lus au démarrage ou à la rotation. Jamais dans un dépôt, une image de conteneur, une variable d'environnement lisible par tous, un fichier en clair ou un argument de ligne de commande visible dans `ps`. Le processus garde le secret en mémoire verrouillée (`mlock`), désactive les core dumps et l'efface après usage. La rotation doit être testée : un secret expiré doit produire une alerte claire et une procédure de renouvellement, pas une panne silencieuse. Les sessions **FIX/TCP** doivent être authentifiées, protégées contre le rejeu et, si le réseau n'est pas physiquement dédié, chiffrées. **mTLS** (*mutual TLS*, TLS mutuel) apporte authentification mutuelle et intégrité, mais ajoute un handshake, de la CPU et une gestion de certificats : mesurez son coût et réutilisez les sessions. Un **rejeu** se prévient par des numéros de séquence ou des identifiants uniques et une fenêtre de validité.

Les **journaux d'audit** doivent être **asynchrones** sur le chemin critique : l'application écrit dans un buffer borné ou un ring buffer local, un collecteur fiable exporte vers un stockage append-only ou WORM (*Write Once Read Many*). Si le buffer est plein, choisissez explicitement entre bloquer (sécurité forte, latence impactée) et abandonner l'événement (latence préservée, preuve incomplète) ; cette décision doit être documentée par type d'événement. Un journal d'audit contient l'horodatage synchronisé, l'identité, l'action, la cible, le résultat et un identifiant de corrélation, et il est protégé en lecture comme en écriture. Les journaux peuvent contenir des ordres et des données sensibles : chiffrez-les au repos, limitez les rôles autorisés, fixez la rétention et journalisez les accès.

### 8.4 Chaîne d'approvisionnement, DDoS, kill switch et audit

La **chaîne d'approvisionnement** inclut dépendances logicielles, images de conteneurs, pilotes, firmwares NIC/BIOS, switches et outils de build. Épinglez versions et empreintes, générez un **SBOM** (*Software Bill of Materials*, inventaire des composants), scannez les vulnérabilités, signez les artefacts et vérifiez les signatures avant déploiement, construisez de façon reproductible et isolez le CI pour qu'une proposition non revue n'accède pas aux secrets de production. Un pilote ou firmware ancien est un risque de sécurité ; un firmware récent mais non testé est un risque de régression. Combinez veille, tests en préproduction, fenêtre de déploiement et rollback. Le **DDoS** peut viser le débit, les ressources (connexions, CPU, mémoire) ou l'application (messages malformés, boucles d'ordres, market data corrompue) : défendez par le filtrage amont, les limites de débit et de rafale, la validation stricte des longueurs et des champs, les files bornées avec backpressure, les timeouts, les quotas et la dégradation contrôlée. Un flux de market data saturé ne doit pas affamer le flux d'ordres : séparez queues, cœurs et budgets.

Le **kill switch** doit pouvoir être déclenché par une personne autorisée ou automatiquement sur seuil, être indépendant du composant en cause, être testé régulièrement, et son déclenchement être journalisé et réversible selon une procédure claire. La réponse à incident suit un cycle : détecter, qualifier (sévérité, périmètre, impact), contenir (kill switch, isolation, révocation de secret), préserver les preuves, éradiquer, rétablir, puis tirer les leçons dans un post-mortem sans blâme. Une procédure qui dépend d'un outil indisponible pendant l'incident doit être doublée d'un plan hors bande. Les exercices de tabletop et les simulations de perte de secret ou de compromission valent mieux qu'une politique non testée.

L'atelier du module 8 audite une configuration fictive : application en root, IOMMU désactivé, seccomp absent, réseau dédié mais mTLS désactivé, secrets en variable d'environnement, journal d'audit activé mais synchrone, dépendances non épinglées et kill switch jamais testé. Le script produit sept constats triés par sévérité, les plus graves étant root, IOMMU, secrets et kill switch. Un contrôle sans test ni preuve est une déclaration d'intention : pour chacun, définissez le mécanisme, la menace couverte, le coût en latence, la méthode de test et la preuve conservée. Les pièges transverses sont de durcir sans mesurer (un profil seccomp peut provoquer un repli silencieux ou un crash différé), de donner root par facilité, de désactiver IOMMU sans analyse, de confondre isolation et performance (épingler IRQ et application sur le même cœur crée une famine), de trop journaliser sur le chemin chaud, et de croire le fichier de déploiement plutôt que l'état effectif. Chaque contrôle doit avoir un propriétaire et une revue périodique, sinon une exception temporaire devient permanente.

[Approfondir : comprendre les concepts du module 8 →](cours-complet.html#80-comprendre-les-concepts)

[Approfondir : principes de durcissement →](cours-complet.html#81-principes-de-durcissement)

[Approfondir : atelier, auditer une configuration →](cours-complet.html#82-atelier-auditer-une-configuration)

> **À retenir** : La sécurité à faible latence est une isolation par couches avec un chemin de contrôle testé. Moindre privilège, sessions authentifiées, secrets dans un coffre et tournants, journalisation asynchrone et kill switch indépendant sont des exigences, pas des options. Le kernel bypass ne dispense ni d'IOMMU, ni de segmentation, ni de preuves : mesurez le coût de chaque contrôle et gardez l'exploitation hors du chemin critique.

## 9. Capacité, benchmarks et validation : transformer un chiffre en preuve

### Vue d'ensemble

Un chiffre de capacité sans protocole est un slogan. Un benchmark répond à : « à quelle charge, avec quel trafic, sur quelle topologie, pendant combien de temps, pour quel p99 et quel taux d'erreur ? »

- **Charge ouverte** : envoyer à cadence fixe, même si le service ralentit → la file et la latence se voient.
- **Charge fermée** : attendre la réponse avant d'envoyer → les requêtes qui auraient dû partir pendant un gel sont oubliées (*coordinated omission*) et le p99 est sous-estimé.
- **Capacité sûre** : charge qui respecte le budget avec une marge, pas le débit maximum observé. Entre capacité sûre et point de rupture, il y a une zone de risque.

![Charge ouverte et charge fermée : le gel du service crée un trou de mesure si le générateur attend la réponse](assets/07-charge-ouverte-fermee.svg)

### 9.1 Charge ouverte, charge fermée et omission coordonnée

Un benchmark de latence répond à une question précise : « à quelle charge, avec quel trafic, sur quelle topologie, quel p99 et quel taux d'erreur ? ». La **charge ouverte** envoie des requêtes à des instants planifiés, indépendamment du temps de réponse : `t_i = t_0 + i / λ`. Le débit est la variable de contrôle et la latence est la réponse. La **charge fermée** attend la réponse avant d'envoyer la suivante : la concurrence est la variable de contrôle, et si le service ralentit, le débit baisse automatiquement, ce qui donne une latence artificiellement flatteuse. Elle est utile pour mesurer le débit maximal avec `N` clients ou une saturation, mais pas pour affirmer un **SLO** (*Service Level Objective*, objectif de niveau de service) à débit imposé. Un flux de marché suit la cadence des événements : mesurez-le en charge ouverte.

Le **coordinated omission** (omission coordonnée) est le biais qui consiste à ne pas mesurer les requêtes qui **auraient dû** être envoyées pendant une pause. Un générateur doit envoyer toutes les millisecondes ; le service se fige 100 ms ; un générateur bloqué n'envoie qu'une requête au lieu de cent. Les 99 requêtes manquées ne sont jamais comptées, alors qu'elles auraient subi la pause : le p99 observé reste faible alors que l'expérience réelle a subi 100 ms. Le script du module 9 le montre : dix requêtes donnent une latence brute de 500 µs partout, mais une latence corrigée par rapport à l'échéance planifiée qui atteint **100 ms** au p99. La correction mesure depuis l'instant planifié, `latence_corrigée = fin − t_planifié`, ou enregistre le retard d'émission avec chaque échantillon, par exemple avec `recordValueWithExpectedInterval`. Documentez toujours si un chiffre est corrigé ou brut et ne comparez jamais les deux.

| Type de charge | Variable contrôlée | Ce qu'elle révèle | Piège |
|---|---|---|---|
| Ouverte à débit constant | Débit d'émission | Latence et file sous débit imposé | Générateur en retard, omission coordonnée |
| Ouverte en rafales | Profil temporel | Absorption des pics, drops | Rafale non reproductible |
| Fermée à N clients | Concurrence | Débit maximal, saturation | Latence flatteuse quand le service ralentit |
| Fermée à durée fixe | Cycles ou itérations | Débit et coût par requête | Ne teste pas un débit cible |
| Mixte | Plusieurs classes | Priorités, blocage en tête de file | Interprétation complexe |

Le générateur doit être **indépendant** du système mesuré : processus ou machine séparés, CPU et réseau dimensionnés, horloge synchronisée, pas de collecte lourde. Vérifiez qu'il n'est pas lui-même le goulot en envoyant à vide vers une cible de référence et en mesurant sa dérive d'émission, son CPU et sa file interne. Pour un trafic réaliste, reproduisez la distribution des tailles de messages, les rafales (ouverture de marché, annonce), la proportion de messages de contrôle, les sessions multiples et les reprises après erreur. Un générateur qui envoie des messages de taille fixe à débit constant peut surestimer fortement la capacité.

### 9.2 Histogrammes, percentiles et validité statistique

Un **HdrHistogram** stocke les valeurs dans des buckets logarithmiques à précision configurable (par exemple trois chiffres significatifs), ce qui couvre une large plage : microsecondes à secondes : avec une mémoire bornée, permet de **fusionner** des histogrammes de plusieurs threads ou machines et de calculer p50, p99, p999, maximum et moyenne sans conserver chaque échantillon. Choisissez l'unité et la précision avant la mesure et vérifiez l'erreur d'arrondi maximale. Un histogramme brut sans correction d'omission coordonnée reste biaisé ; un histogramme corrigé sans indication de la cadence attendue n'est pas reproductible. Un **percentile** ne s'additionne pas : le p99 de bout en bout n'est pas la somme des p99 par étage, car les pires paquets diffèrent souvent d'un étage à l'autre. Additionnez des temps mesurés sur le **même** message ou recomposez la distribution complète.

La taille de l'échantillon borne ce que l'on peut affirmer. Pour qu'un p99 soit interprétable, il faut des centaines d'observations dans la zone concernée ; pour un p999, il en faut des milliers. Si la probabilité de dépassement est de 1 %, la probabilité de n'en observer aucun sur `n` requêtes est `0,99^n` : il faut environ **299 requêtes** pour avoir 95 % de chances d'observer au moins un dépassement du p99, et environ **2 996** pour le p999. Avec douze échantillons, un p999 n'a aucun sens. Pour un flux à dix messages par seconde, un p99 sur une minute ne repose que sur quelques points : mesurez sur des heures ou utilisez des compteurs d'événements rares et des seuils explicites.

La **validité statistique** distingue le signal du bruit. Mesurez la variance sur au moins 5 à 10 runs, calculez un intervalle de confiance (bootstrap) et comparez des distributions plutôt que des moyennes : un gain de 10 µs avec une dispersion de 30 µs n'est pas démontré. Tester dix réglages et retenir le meilleur crée un biais de sélection ; pré-enregistrez les hypothèses, alternez les variantes (A/B/A/B) et conservez les données brutes. Un test de **soak** dure des heures ou des jours et révèle fuites mémoire, descripteurs non libérés, dérive thermique ou d'horloge, disque plein. Un test de **chaos** injecte des pannes contrôlées (`tc netem`, coupure de lien, saturation CPU, saut d'horloge) avec hypothèse, périmètre, critère d'arrêt et rollback : il cible une propriété et vérifie qu'elle tient.

### 9.3 Modèle de file, capacité sûre et marge

Le modèle **M/M/1** suppose des arrivées de Poisson, un service exponentiel, un serveur unique et une file infinie. Avec un taux d'arrivée `λ`, un taux de service `μ` et une utilisation `ρ = λ / μ`, l'attente moyenne vaut `W = ρ / (μ − λ)`, et le quantile d'attente peut être approché par `t_q = ln(1 / ((1 − q) ρ)) / (μ − λ)`. Le message essentiel est que la queue **diverge quand ρ approche 1** : un système à 95 % d'utilisation n'a presque plus de marge pour les rafales. Le TP 6 le chiffre avec un temps de service de 6 µs et un budget de p99 de 250 µs : à `ρ = 0,50` l'attente p99 est de 46,9 µs (`OK`), à 0,70 de 85,0 µs (`OK`), à 0,80 de 131,5 µs (`OK`), mais à 0,90 elle atteint 270,0 µs (`DÉPASSEMENT`) et à 0,95 546,5 µs. Le modèle est une approximation : il sert à **raisonner** et à choisir un ordre de grandeur, tandis que le benchmark sert à **décider**.

| Modèle | Hypothèse | Attente moyenne indicative | Enseignement |
|---|---|---|---|
| M/M/1 | Poisson, service exponentiel, file infinie | `ρ / (μ − λ)` | La queue diverge quand `ρ → 1` |
| M/D/1 | Service déterministe | `ρ / (2(μ − λ))` | Réduire la variance divise l'attente |
| M/M/c | `c` serveurs parallèles | Erlang C | Le pooling aide, chaque serveur reste saturé à `ρ → 1` |
| M/M/1/K | File finie à `K` places | Blocage quand pleine | La perte remplace l'attente |
| G/G/1 (Kingman) | Variabilité générale | `≈ ρ/(1−ρ) × (Ca² + Cs²)/2 × 1/μ` | Les rafales et la variabilité dominent |

La **formule de Kingman** rappelle que deux systèmes au même `ρ` peuvent avoir des queues très différentes si l'un a des services variables ou des arrivées corrélées. Réduire la variance (lissage, pacing, tailles bornées, préallocation) peut rapporter plus que réduire la charge moyenne. Pour une **file finie** M/M/1/K, la probabilité de blocage vaut `P_K = (1 − ρ) ρ^K / (1 − ρ^(K+1))` (et `1/(K+1)` si `ρ = 1`) ; le débit effectif est `λ (1 − P_K)`. Avec `K = 10` et un service de 6 µs, le TP 6 obtient une probabilité de blocage de 0,05 % à `ρ = 0,50`, 2,35 % à 0,80 et 6,94 % à 0,95 : le séjour moyen reste borné, mais la perte augmente. Le choix de `K` est donc un arbitrage explicite entre attente et perte. La **loi de Little** `L = λ W` convertit un budget en nombre de messages en vol : à 100 000 messages/s et 200 µs de budget, il y a en moyenne 20 messages dans le système ; à 2 Ko chacun, cela représente 40 Ko de données en traitement, hors buffers de transport. Vérifiez cette cohérence : un `L` mesuré très supérieur à `λ W` révèle une file cachée ou une mesure incomplète.

La **capacité sûre** est la charge maximale qui respecte le budget de latence et le taux d'erreur avec une marge ; le **point de rupture** est la charge où la queue explose ou les erreurs deviennent inacceptables. Entre les deux se trouve une zone de risque. Une règle courante est de viser au plus **60 à 70 %** de la capacité mesurée pour le trafic nominal, avec un test explicite du mode dégradé à capacité réduite. Cette marge absorbe les rafales, la perte d'un pair, la maintenance et la dérive de configuration ; elle doit être justifiée par des mesures de rafales, pas choisie arbitrairement. La saturation apparaît souvent **localement** avant d'être globale : un cœur qui traite les IRQ, une queue RSS qui concentre un flux, un ring trop petit, une file par session ou un buffer de switch partagé. Mesurez donc par cœur, par queue, par flux et par étage, pas seulement au niveau du serveur. Séparez aussi les classes de trafic (market data, ordres, contrôle) pour éviter le **head-of-line blocking** où un message lent bloque tous les suivants.

### 9.4 Protocole de benchmark, test de saturation et critères d'acceptation

Un benchmark reproductible archive versions du code, du noyau, du firmware, de la NIC, de la configuration, du générateur, de la topologie et de la charge. Il inclut un **warm-up** (JIT, caches, connexions), une durée suffisante (minutes à heures), des périodes de repos et la mesure des ressources. Le **plan de test de saturation** procède par paliers (par exemple 50, 70, 80, 90, 100 et 110 % de la capacité cible, 5 à 15 minutes chacun) en observant p50/p99/p999, débit effectif, drops à chaque couche, profondeur des files, CPU, retransmissions, gaps et offset PTP ; il s'arrête si le p99 ou les drops franchissent le seuil, si une file reste saturée ou si le système ne revient pas à la baseline ; il teste ensuite le mode dégradé (coupure d'un pair ou d'un lien), puis restaure et consigne courbes, capacité sûre, marge et limites. Le critère d'arrêt est automatique ou confié à un opérateur désigné : un test qui finit en effondrement non maîtrisé est un incident, pas un résultat.

Un critère d'acceptation typique combine : à `λ` messages/s pendant une heure, p99 sous budget, p999 sous `budget × 1,5`, zéro drop NIC, zéro gap non récupéré, erreur applicative inférieure ou égale à `10⁻⁶`, CPU par cœur sous 70 %, mémoire stable, offset PTP dans le seuil et rollback testé. Pour un flux d'ordres, ajoutez zéro perte, zéro duplication et comportement de saturation vérifié. Le **mode d'échec accepté** doit être explicite : en saturation, ralentir l'amont, borner les files, rejeter avec un code d'erreur ou déclencher le kill switch, préserver l'audit et rester diagnosticable. Un système qui « tient » jusqu'à 100 % puis perd des messages sans le signaler échoue, même si sa moyenne est excellente. Le rapport contient configuration complète, conditions de charge, résultats par étage, drops et erreurs, variance, limites et décision. Pièges : boucle fermée, absence de warm-up, moyenne seule, comparaison sans contrôle de variance, générateur goulot et oubli des saturations locales.

[Approfondir : comprendre les concepts du module 9 →](cours-complet.html#90-comprendre-les-concepts)

[Approfondir : modèle de queue et capacité →](cours-complet.html#91-modele-de-queue-et-capacite)

[Approfondir : TP 6, capacité et latence de queue →](cours-complet.html#92-tp-6-capacite-et-latence-de-queue)

> **À retenir** : Un benchmark est une expérience contrôlée, pas une capture de chiffres. Mesurez en charge ouverte avec des échéances planifiées pour corriger l'omission coordonnée, publiez les percentiles avec leur effectif et leur variance, convertissez un budget en messages en vol par la loi de Little, et choisissez une capacité sûre avec marge après avoir testé la saturation et le mode dégradé.

## 10. Projet réel et runbook : livrer un système exploitable et réversible

### Vue d'ensemble

Un système n'est pas livré quand le benchmark est vert, mais quand une personne de garde, réveillée à 3 h du matin, peut comprendre ce qui se passe, décider et revenir à un état sain. Le runbook est la **checklist de l'équipage d'avion** : on l'écrit à froid, on le teste à blanc, on le suit sous stress.

- **Preuves** : p99, drops, PTP, bascule, sécurité, rollback testé.
- **Exploitation** : SLI (ce qu'on mesure) → SLO (ce qu'on promet) → alertes sur le budget d'erreur.
- **Incident** : détecter → décider (bascule, rollback, kill switch) → post-mortem sans blâme → actions datées.
- **Trois distinctions** : rollback (revenir) vs roll-forward (corriger en avançant) ; RTO (temps de reprise) vs RPO (données perdues) ; SLI vs SLO.

### 10.1 Le dossier de conception : un livrable vérifiable

Un projet de réseau à faible latence ne se termine pas avec un benchmark. Il se termine avec un **système exploitable** : une architecture documentée, des métriques, des alertes, des procédures de basculement, un plan de capacité, une revue de sécurité et une preuve de rollback. Le **dossier de conception** décrit le chemin critique, les flux, les composants, les budgets, les dépendances, les modes de défaillance et les choix. Il contient un schéma de topologie (données, management, temps), les adresses et ports, les VLAN, les sessions, les horloges, les files, les cœurs, la NUMA, les limites et les procédures. Il est versionné avec le code et mis à jour à chaque changement ; une configuration modifiée à la main sans trace est un incident en attente.

Le projet final est une **passerelle de market data et d'ordres** qui assemble le cours : deux NIC, deux switches, deux sources de temps, cœurs isolés, NUMA cohérente ; entrée multicast ou TCP avec RSS, IRQ dédiées, timestamping matériel et gestion des gaps ; traitement à parsing borné, carnet et contrôles de risque sans allocation dans le chemin chaud ; sortie FIX/TCP avec `TCP_NODELAY`, pacing, buffers dimensionnés et acquittement ; exploitation avec métriques, alertes, captures déclenchées et runbook ; sécurité par moindre privilège, secrets protégés, mTLS ou réseau dédié, audit et kill switch testé ; validation par benchmark en charge ouverte, saturation, basculement et reprise.

| Section du dossier | Contenu attendu | Critère de complétude |
|---|---|---|
| Contexte et exigences | Charges, latences cibles, sécurité, contraintes réglementaires | Chiffré, versionné, validé par le métier |
| Topologie | Schéma données/management/temps, redondance, domaines de panne | Chaque composant a un secours ou un risque accepté |
| Flux et budgets | Source, destination, port, débit et latence par étage | Somme des budgets plus marge sous l'enveloppe |
| Composants | Machines, NIC, firmware, pilotes, cœurs, NUMA, switches | Versions précises, écart à la référence documenté |
| Sécurité | Modèle de menace, frontières, contrôles, secrets, audit | Risques résiduels explicites, preuves de test |
| Exploitation | Métriques, alertes, captures, runbook, astreinte | Runbook testé par un tiers, seuils justifiés |
| Réversibilité | Rollback code, configuration, données, durée | Test de rollback réussi et critères de déclenchement |
| Validation | Benchmarks, saturation, basculement, sécurité, soak | Résultats reproductibles, versions et limites consignées |
| Coût | TCO, capacité, coût par transaction, hypothèses | Comparaison documentée à une alternative |

La complétude se juge à la capacité d'un **tiers** à relire le dossier et vérifier chaque affirmation. Chaque livrable a un propriétaire, une version, une date de revue et un lien vers ses preuves : dossier de conception, inventaire et **CMDB** (*Configuration Management Database*), configuration versionnée, runbook, plan de capacité, dossier de sécurité, plan de test, post-mortem. Les changements de configuration suivent le même circuit que le code : revue, test en préproduction, fenêtre de déploiement, rollback et mise à jour du runbook.

### 10.2 Runbook, rôles et gestion d'incident

Le **runbook** est le contrat opérationnel : il permet à une personne de garde de comprendre l'état du système, de diagnostiquer et de revenir à un état sain sans improviser. Il commence par une **fiche d'identité** (service, propriétaire, astreinte, dépendances, adresses et ports paramétrés, liens vers dashboards et ADR), puis donne prérequis et vérifications avant démarrage, ordre de démarrage, contrôles de santé et sorties attendues, métriques et seuils, diagnostic par symptôme, basculement, rollback, maintenance et réponse à incident. Les commandes sont copiables, paramétrées et accompagnées de leur sortie attendue et de leurs précautions. Un bon runbook dit aussi ce qu'il ne faut **pas** faire : capture illimitée, redémarrage avant conservation des compteurs, modification d'horloge pendant une mesure, désactivation du kill switch sans autorisation, deux changements à la fois. Testez-le avec une personne qui ne connaît pas le projet : chaque hésitation devient une amélioration.

Les **rôles** se définissent avant l'incident : un responsable technique ou **incident commander** qui décide et communique, un opérateur qui exécute, un **scribe** qui horodate actions et observations, et un contact métier ou conformité. La décision de rollback ou de kill switch reste tracée avec son auteur et son motif. La **sévérité** déclenche un mode de fonctionnement : S1 (perte d'ordres, exposition incontrôlée, arrêt total), S2 (dégradation forte ou perte de redondance), S3 (dégradation partielle sans perte financière), S4 (anomalie de supervision). Séparez la **stabilisation** (kill switch, bascule, rollback, réduction de charge) de l'**investigation** de la cause racine : l'enquête ne doit pas retarder la protection du système. La **chronologie** (détection, alerte, décisions, actions, communications, retour à la normale) est un livrable, et les preuves sont conservées avant de disparaître. Les communications restent factuelles et régulières : « incident confirmé, périmètre X, mesure Y en cours, prochaine mise à jour à Z ». À la clôture, vérifiez l'état sain, la cohérence des données et sessions, le rapprochement des ordres en vol et le fonctionnement de la surveillance.

### 10.3 SLI, SLO, budget d'erreur et décision opérationnelle

Un **SLI** (*Service Level Indicator*) est une mesure précise d'un comportement observable ; un **SLO** (*Service Level Objective*) est la cible associée sur une fenêtre ; un **budget d'erreur** est la quantité de dégradation tolérée avant que le SLO soit menacé. Pour un flux de trading, les SLI pertinents sont le taux de messages traités dans le budget de latence, le p99 par étage, le taux de gaps non récupérés, le taux d'ordres rejetés pour cause technique, la disponibilité des sessions et l'offset PTP. Un SLO comme « 99,9 % des ordres traités en moins de 350 µs de bout en bout sur des fenêtres de 5 minutes, zéro perte, zéro duplication, session disponible 99,95 % du mois, offset PTP inférieur à 20 µs » est plus actionnable qu'une moyenne mensuelle. Un SLO de 99,9 % autorise environ **43 minutes** d'indisponibilité par mois, soit un budget d'erreur qu'il faut suivre activement.

Le **burn rate** compare la consommation du budget d'erreur à la vitesse tolérée. Avec un SLO de 99,9 % et 50 millions de requêtes par jour, le budget vaut `50 000 000 × 0,001 = 50 000` erreurs par jour, soit environ 2 083 par heure. Le script du module 10 montre qu'avec 500 erreurs dans l'heure le burn rate est de 0,2 (`OK`) ; avec 15 000, il monte à 7,2 (`ALERTE`) ; avec 80 000, il atteint 38,4 (`ROLLBACK`) et consomme **160 %** du budget journalier en une heure. Le SLO est épuisé même si le service reste disponible : décidez avant la fin de la fenêtre. Seuils usuels : 14,4× sur une heure en alerte critique, 6× sur six heures pour un ticket. Ajoutez des alertes **préventives** sur les précurseurs : file applicative au-delà de 60 %, p99 au-delà de 80 % du budget, marge de capacité sous 25 %, offset PTP au-delà de la moitié du seuil. Chaque alerte renvoie vers une **fiche de décision** testée : symptôme, vérifications, action immédiate, rollback, escalade, critère de sortie.

### 10.4 Réversibilité, migration, coût et apprentissage

La **réversibilité** se conçoit avant le changement. Distinguez le rollback de code, de configuration (paramètres noyau, IRQ, NIC, PTP), de données (schéma, fichiers, état de session) et d'infrastructure (DNS, routes, switch, pare-feu). Un rollback n'est valide que s'il est **testé**, borné dans le temps et compatible avec les données écrites par la nouvelle version ; une migration de format sans compatibilité descendante peut rendre le retour impossible. Les stratégies classiques sont le **canary** (petite fraction du trafic sur la nouvelle version, attention au biais d'échantillon et aux sessions non représentatives), le **shadow** (la nouvelle version reçoit une copie mais n'émet pas, coût et confidentialité en plus), le **blue/green** (deux environnements, bascule du trafic, rollback rapide mais état de session et données partagées à gérer), le **feature flag** (activation progressive par fonction, risque de dérive et de flags oubliés) et la **migration par étapes** (déplacement progressif des flux, complexité de coexistence). Le plan de migration précise phases, critères de passage, métriques, rollback par phase et durée maximale ; les critères de rollback sont définis à l'avance (p99 hors budget, drops non nuls, erreurs de session, offset PTP hors seuil, écart de réconciliation). Une migration qui dure indéfiniment en mode mixte cumule les risques : fixez une date de fin et un plan de sortie.

Le **coût total de possession** (*TCO*, *Total Cost of Ownership*) dépasse le prix des serveurs : colocation et énergie, liens, matériel, licences, cloud et sortie de données, stockage des logs, supervision, sécurité, astreinte, ingénierie et formation. Un composant qui économise 10 µs mais ajoute une expertise rare, une complexité ou un risque peut coûter plus cher qu'il ne rapporte : comparez au coût par transaction ou par million de messages, à service et risque équivalents. Un post-mortem **sans blâme** cherche les causes systémiques : conditions, décisions, signaux ignorés, procédures ambiguës, dette de configuration. Structurez-le en résumé, impact chiffré, chronologie, détection, réponse, cause racine, facteurs contributifs, ce qui a fonctionné ou manqué, actions avec propriétaire et échéance. Distinguez la cause déclenchante des causes profondes (absence de test de bascule, supervision incomplète, runbook obsolète) et suivez chaque action dans un ticket.

L'atelier final valide un dossier à partir de huit preuves : p99 210 µs pour un budget de 250 µs, taux de drop nul, offset PTP 8 µs pour un seuil de 50 µs, basculement testé, rollback testé, aucun constat de sécurité bloquant, runbook complet et marge de capacité de 25 % (seuil minimal 20 %). Le script affiche huit `OK` et `verdict=PRET`, mais ce verdict ne remplace ni une revue humaine ni un plan de communication. La validation d'un runbook se fait par **simulation** : un binôme joue l'incident (perte du grandmaster PTP, IRQ storm, rafale avec drops, perte de session FIX, bascule de switch, disque de capture plein, secret expiré, compromission suspectée) tandis qu'un observateur note les temps de détection, de qualification, d'action et de rétablissement, ainsi que les étapes non documentées. Le critère de sortie n'est pas « l'incident est résolu » mais « l'opérateur a trouvé la procédure, l'a exécutée sans improvisation dangereuse, a vérifié le résultat et a mis à jour le runbook ». Un incident de sécurité, une perte d'ordre ou une exposition non maîtrisée déclenche le kill switch ou le rollback indépendamment du budget d'erreur. Un système faible latence est **conçu, mesuré, exploité et réversible** : sans preuve de rollback, il n'est pas prêt pour la production.

[Approfondir : comprendre les concepts du module 10 →](cours-complet.html#100-comprendre-les-concepts)

[Approfondir : structure du projet final →](cours-complet.html#101-structure-du-projet-final)

[Approfondir : atelier, valider un dossier et un runbook →](cours-complet.html#102-atelier-valider-un-dossier-et-un-runbook)

> **À retenir** : Un système faible latence se juge à son dossier de conception vérifiable, son runbook testé, ses SLO mesurés et sa capacité à revenir en arrière. Définissez rôles, sévérités, preuves d'acceptation et critères de rollback avant l'incident ; suivez le burn rate et les signaux précurseurs ; et n'oubliez pas que la sécurité, la perte d'ordre ou une exposition non maîtrisée priment sur le budget d'erreur.

## Parcours de révision

Pour consolider ce parcours en quelques sessions, alternez lecture active, calculs et mise en pratique. **Session 1 : Mesure et temps** (chap. 1, 5) : refaire le calcul de budget de latence, convertir des ppm en millisecondes par heure, analyser la série d'offsets du TP 5 et rédiger la règle de domaine temporel qui s'appliquera à tous vos rapports. **Session 2 : Pipeline matériel et transport** (chap. 2, 3) : relire les tableaux de symptômes NIC/IRQ et les formules de BDP, vérifier sur une machine les rings, RSS, IRQ, coalescing, puis calculer les fenêtres nécessaires pour un lien rapide et long. **Session 3 : Bypass et architecture** (chap. 4, 7) : comparer AF_XDP, DPDK, RDMA, Onload et XDP sur un cas concret, puis dérouler la revue en cinq questions sur un flux d'ordres et rédiger deux ADR. **Session 4 : Sécurité et capture** (chap. 6, 8) : transformer le modèle de menace en matrice de contrôles avec preuves, dimensionner une capture bornée à partir d'un débit et d'un snaplen, et vérifier qu'un audit de configuration distingue root, IOMMU, secrets et kill switch. **Session 5 : Capacité et exploitation** (chap. 9, 10) : refaire les calculs M/M/1 et M/M/1/K, corriger une série touchée par l'omission coordonnée, puis jouer un incident à blanc avec un runbook et calculer le burn rate. Terminez par les quiz et les TP du cours complet pour les modules dont les réponses ne vous viennent pas spontanément, et conservez vos calculs et vos décisions dans un dossier versionné.

## Si vous ne retenez que dix choses

1. **La latence est une distribution**, pas une moyenne : raisonnez en p50, p99, p999, avec l'effectif et la fenêtre, et posez un budget par étage avec une marge.
2. **Séparez temps de service et temps d'attente** : la somme des files fabrique le p99 ; mesurez la profondeur de chaque file avant d'optimiser le code.
3. **Mesurez en charge ouverte** avec des échéances planifiées pour corriger l'omission coordonnée, et vérifiez que le générateur n'est pas le goulot.
4. **La NIC écrit en mémoire avant de réveiller le CPU** : rings, RSS, IRQ, NAPI, coalescing, NUMA et PCIe forment une chaîne où chaque réglage échange latence contre CPU ou débit.
5. **Le transport est un contrat** : TCP pour l'ordre et la fiabilité, UDP pour la fraîcheur ; dimensionnez avec le BDP, activez `TCP_NODELAY` quand il faut, bornez les files avec TSQ et le pacing.
6. **Le kernel bypass échange des interruptions contre la perte des services du noyau** : choisissez la famille selon le besoin et n'oubliez jamais hugepages, localité NUMA, mempool et plan de repli.
7. **Sans horloges fiables, pas de mesure fiable** : déclarez le domaine de chaque timestamp, utilisez le timestamping matériel quand c'est possible et surveillez offset, dérive et holdover.
8. **Diagnostiquez du symptôme vers la mesure** : compteurs en deltas, traces et captures déclenchées et bornées ; distinguez drop, perte, retard et attente applicative, et vérifiez que l'observation ne crée pas le problème.
9. **Concevez le chemin critique de bout en bout** : chemin court et déterministe, redondance par domaines de panne réellement indépendants, contrôles de sécurité hors du chemin, décisions tracées en ADR et remédiations priorisées.
10. **Un système n'est prêt que s'il est exploitable et réversible** : dossier vérifiable, runbook testé par un tiers, SLI/SLO avec budget d'erreur et burn rate, kill switch indépendant, et preuve de rollback réussie.
