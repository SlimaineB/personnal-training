# Module 9 : Capacité, benchmarks et validation

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

Un chiffre de capacité sans protocole est un slogan. Un benchmark répond à : « à quelle charge, avec quel trafic, sur quelle topologie, pendant combien de temps, pour quel p99 et quel taux d'erreur ? »

- **Charge ouverte** : envoyer à cadence fixe, même si le service ralentit → la file et la latence se voient.
- **Charge fermée** : attendre la réponse avant d'envoyer → les requêtes qui auraient dû partir pendant un gel sont oubliées (*coordinated omission*) et le p99 est sous-estimé.
- **Capacité sûre** : charge qui respecte le budget avec une marge, pas le débit maximum observé. Entre capacité sûre et point de rupture, il y a une zone de risque.

![Charge ouverte et charge fermée : le gel du service crée un trou de mesure si le générateur attend la réponse](assets/07-charge-ouverte-fermee.svg)

## 3. La construction mentale

![Capacité, NUMA et chemins de données](assets/diagrams/architecture-numa.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **9.1 Charge ouverte, charge fermée et omission coordonnée**
- **9.2 Histogrammes, percentiles et validité statistique**
- **9.3 Modèle de file, capacité sûre et marge**
- **9.4 Protocole de benchmark, test de saturation et critères d'acceptation**

## 4. Le mécanisme réel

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

> **À retenir** : Un benchmark est une expérience contrôlée, pas une capture de chiffres. Mesurez en charge ouverte avec des échéances planifiées pour corriger l'omission coordonnée, publiez les percentiles avec leur effectif et leur variance, convertissez un budget en messages en vol par la loi de Little, et choisissez une capacité sûre avec marge après avoir testé la saturation et le mode dégradé.

## 5. L'application

**Objectifs du chapitre**

- Concevoir un benchmark représentatif : charge ouverte, warmup, durée, percentiles, erreurs et ressources.
- Éviter les pièges classiques : coordinated omission, système fermé, mesure locale, trafic irréaliste.
- Déterminer une capacité sûre et un point de rupture, puis définir des seuils d'alerte.
- Réaliser le TP 6 : modéliser la latence de queue selon la charge et choisir une capacité cible.

**Mise en pratique guidée**

- **9.2 TP 6 : Capacité et latence de queue** — calculer le p99 d'attente pour plusieurs taux de charge et identifier la charge qui respecte un budget.
  - Étapes : Extension : file finie et coordinated omission · Plan de test de saturation

## 6. La vérification

1. Quelle différence entre charge ouverte et charge fermée ?
2. Qu'est-ce que le coordinated omission ?
3. Pourquoi une capacité sûre doit-elle inclure une marge ?
4. Quels paramètres doivent être versionnés pour un benchmark reproductible ?
5. Que doit faire un système en saturation pour « échouer proprement » ?
6. Pourquoi un test en charge fermée ne prouve-t-il pas un SLO de latence à débit imposé ?
7. Combien de requêtes faut-il observer pour avoir 95 % de chances de voir un dépassement du p999 ?
8. Comment une file finie transforme-t-elle une partie de l'attente en perte, et comment choisir sa taille ?
9. Quelles signatures distinguent une saturation de ring NIC, de backlog kernel et de file applicative ?
10. Quels éléments rendent un test de saturation réussi plutôt qu'incidentel ?

> **À retenir**
> Un benchmark est une **expérience contrôlée**, pas une capture de chiffres. Mesurez en charge ouverte, incluez les queues, versionnez la configuration et choisissez une capacité avec marge et un comportement de saturation testé.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Concevoir un benchmark représentatif : charge ouverte, warmup, durée, percentiles, erreurs et ressources.
> - Éviter les pièges classiques : coordinated omission, système fermé, mesure locale, trafic irréaliste.
> - Déterminer une capacité sûre et un point de rupture, puis définir des seuils d'alerte.
> - Réaliser le TP 6 : modéliser la latence de queue selon la charge et choisir une capacité cible.

**Durée** : 4 h 30 · **Prérequis** : modules 1 à 8 · **TP associé** : TP 6.

## 9.0 Comprendre les concepts

### Vue d'ensemble

Un chiffre de capacité sans protocole est un slogan. Pour qu'un benchmark prouve quelque chose, il faut savoir **combien on envoie**, **comment on l'envoie**, **sur quelle topologie**, **pendant combien de temps** et **quel percentile on regarde**.

L'image du restaurant aide : la capacité d'une cuisine n'est pas « 500 clients » si les clients arrivent tous à 20 h. Il faut distinguer :

- la **charge moyenne** (clients par heure) ;
- le **pic** (clients simultanés) ;
- la **file** (temps d'attente avant d'être servi) ;
- la **marge** (capacité gardée libre pour un imprévu).

```text
  charge ouverte :  | | | | | | | | | |   arrivent à cadence fixe
                    même si le service ralentit → la file se voit

  charge fermée :   | -> réponse -> | -> réponse -> |   le client attend
                    quand le service ralentit, les envois ralentissent
                    → la latence mesurée reste artificiellement basse
```

![Charge ouverte et charge fermée : le gel du service crée un trou de mesure si le générateur attend la réponse](assets/07-charge-ouverte-fermee.svg)

Deux notions à retenir : la **capacité sûre** est la charge maximale qui respecte le budget avec une marge, pas le débit maximal observé ; et un **point de rupture** doit être connu avant la panne pour que la saturation se traduise par un rejet contrôlé et tracé, pas par un effondrement.

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 8, savoir calculer une moyenne, un percentile et un ratio ; les notions de file d'attente et de charge sont introduites ici.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Charge ouverte | Le générateur envoie à cadence imposée même si le système ralentit | Révèle la vraie latence de queue sous le débit cible |
| Charge fermée | Chaque client attend sa réponse avant d'envoyer la suivante | Sous-estime la latence quand le système sature, car le débit chute |
| Warmup | Période de montée en charge avant de mesurer | JIT, caches, connexions et tables se stabilisent ; sinon le début fausse les stats |
| Soak / durée | Maintien de la charge pendant minutes ou heures | Révèle fuites, dérives, saturation de rings ou de disque |
| Run-to-run | Écart entre plusieurs exécutions identiques | Un gain de 5 µs est du bruit si la variance entre runs est de 20 µs |
| Queue / rho (ρ) | Utilisation moyenne du serveur (`λ × service`) | À ρ proche de 1, l'attente explose de façon non linéaire |
| M/M/1 | Modèle file d'attente simple pour estimer l'ordre de grandeur | Donne une intuition de la marge, pas une preuve sur votre trafic |
| Coordinated omission | Oublier les requêtes qui auraient dû partir pendant une pause | Fausse le p99 en supprimant précisément les pires latences |
| Histogramme / HdrHistogram | Distribution compressée avec percentiles précis | Une moyenne cache la queue ; le p99/p999 décide du risque |
| Saturation | Le système n'arrive plus à absorber la charge | Le comportement doit être connu avant la panne : rejet contrôlé, pas effondrement |
| Point de rupture | Charge où la latence ou les erreurs deviennent inacceptables | Sert à fixer une limite d'exploitation et des alertes |
| Capacité sûre | Charge maximale respectant le budget avec une marge | C'est la valeur à publier et à réserver, pas le maximum mesuré |
| Marge | Écart entre charge normale, capacité sûre et point de rupture | Absorbe pics, pertes de redondance et dérives de trafic |
| CI / intervalle de confiance | Fourchette d'incertitude sur une mesure | Évite de conclure sur une différence non significative |

### Schéma : charge ouverte, charge fermée et coordinated omission

```text
charge ouverte :  émissions planifiées t=0, 1, 2, 3 ms  (même si t=1 ms répond à 5 ms)
                  latence = réponse - émission planifiée  <-- inclut l'attente

charge fermée :   t=0 -> requête -> réponse à 5 ms -> requête suivante à 5 ms
                  le débit baisse quand la latence monte : biais optimiste

coordinated omission : pause de 100 ms
   planifié : | | | | | | | | ... (requêtes non envoyées)
   mesuré   : |               |   <- on ne compte que la requête réellement partie
```

> **En production / hedge fund** : Un chiffre de capacité n'est publiable qu'avec son protocole : charge ouverte, mélange de messages, durée, warmup, version du code/kernel/firmware, topologie, ressources et intervalle de confiance. On réserve une marge pour absorber une panne de redondance ou un pic de volatilité, et on teste la saturation pour vérifier que les rejets sont propres et tracés.
>
> **Erreur de débutant** : Faire tourner un générateur en boucle fermée, mesurer 30 secondes sans warmup, ne regarder que la moyenne, ou comparer deux runs sans contrôle de variance. Le générateur peut lui-même être le goulot d'étranglement : mesurez son CPU et ses drops.
>
> **À savoir expliquer** : Pourquoi la charge ouverte est nécessaire pour mesurer la latence sous débit imposé, comment le coordinated omission déforme le p99, pourquoi le point de rupture n'est pas la capacité sûre, et comment une marge se justifie par le risque et les incidents. Sachez dire ce que ρ représente et pourquoi l'attente diverge quand ρ approche 1.

Un benchmark de latence répond à une question précise : « à quelle charge, avec quel trafic, sur quelle topologie, quel p99 et quel taux d'erreur ? ». Sans ces paramètres, un chiffre est un slogan. La **charge ouverte** envoie des requêtes à un rythme indépendant du temps de réponse ; la **charge fermée** attend la réponse avant d'envoyer la suivante. La charge fermée sous-estime la latence quand le système ralentit, car elle réduit naturellement le débit. Utilisez une charge ouverte pour mesurer la latence sous débit imposé.

Le **coordinated omission** est le biais qui consiste à ne pas mesurer les requêtes qui auraient dû être envoyées pendant une pause. Si le générateur attend, il rate les pires latences. Corrigez avec des timestamps d'émission planifiés et un histogramme qui inclut l'attente. Les benchmarks doivent aussi inclure le **warmup** (JIT, caches, connexions), une **durée suffisante** (minutes à heures), des **périodes de repos**, et une mesure des ressources (CPU, mémoire, réseau, drops).

La **capacité sûre** est la charge maximale qui respecte le budget de latence et le taux d'erreur avec une marge. Le **point de rupture** est la charge où la queue explose ou les erreurs deviennent inacceptables. Entre les deux, il y a une zone de risque. Définissez des seuils d'alerte sur le p99, le taux d'erreur, la profondeur de file et les drops, et testez le comportement en **saturation** : le système doit échouer proprement, pas s'effondrer silencieusement.

Un benchmark doit être **reproductible** : version du code, du kernel, du firmware, de la NIC, de la configuration, du générateur, de la topologie et de la charge. Conservez les résultats et comparez à configuration égale. Un gain de 5 µs peut être du bruit si la variance run-to-run est de 20 µs. Utilisez plusieurs runs, des intervalles de confiance et des histogrammes, pas seulement une moyenne.

### Charge ouverte, charge fermée et générateur

En **charge ouverte**, le générateur planifie les envois à des instants indépendants de la réponse : `t_i = t_0 + i / λ`. Si le service ralentit, les requêtes continuent d'arriver et la file grandit, ce qui révèle la vraie dégradation. En **charge fermée**, chaque client attend la réponse avant d'envoyer la suivante ; si le service ralentit, le débit baisse automatiquement, et la latence mesurée reste artificiellement contenue. La charge fermée est utile pour mesurer avec `N` clients simultanés (saturation, concurrence) mais elle ne doit pas servir à affirmer un SLO de latence à débit imposé. En charge ouverte, le débit est une variable de contrôle et la latence est la réponse ; en charge fermée, la concurrence est la variable de contrôle.

Un générateur doit être **indépendant du système mesuré** : processus ou machine séparés, CPU et réseau dimensionnés, horloge synchronisée, pas de collecte lourde sur le générateur. Vérifiez qu'il n'est pas lui-même le goulot : envoyez à vide vers une cible de référence, mesurez sa dérive d'émission et sa file interne. Pour un trafic réaliste, reproduisez la distribution des tailles de messages, les rafales (par exemple une rafale de marché à l'ouverture ou après une annonce), la proportion de messages de contrôle, les sessions multiples, et les erreurs ou reprises. Un générateur qui envoie des messages de taille fixe à débit constant ne représente pas un flux de marché et peut surestimer fortement la capacité.

| Type de charge | Variable contrôlée | Ce qu'elle révèle | Piège |
|---|---|---|---|
| Ouverte à débit constant | Débit d'émission | Latence et file sous débit imposé | Générateur en retard, coordinated omission |
| Ouverte en rafales | Profil temporel | Absorption des pics, drops | Rafale non reproductible |
| Fermée à N clients | Concurrence | Débit maximal, saturation | Latence flatteuse si le système ralentit |
| Fermée à durée fixe | Pensée/cycles | Débit et coût par requête | Ne teste pas un débit cible |
| Mixte | Plusieurs classes | Priorités, head-of-line | Complexité d'interprétation |

### Coordinated omission et mesure corrigée

Le **coordinated omission** apparaît quand le générateur attend la réponse ou décale son émission après une pause du système. Exemple : un générateur doit envoyer toutes les 1 ms ; le système se bloque 100 ms ; le générateur, en charge fermée ou bloqué sur une écriture, n'envoie que 1 requête au lieu de 100. Les 99 requêtes « manquées » ne sont jamais mesurées, alors qu'elles auraient subi la pause. Le p99 observé peut rester faible alors que l'expérience utilisateur ou le marché a subi une latence de 100 ms.

La correction consiste à mesurer la latence depuis l'instant **planifié** et non depuis l'instant réel d'envoi : `latence_corrigée = fin - t_planifié`, ou à enregistrer, pour chaque requête, `latence_observée + retard_d_émission`. Avec un histogramme, on enregistre `recordValueWithExpectedInterval` (ou l'équivalent) pour imputer les requêtes manquées entre deux échantillons. La méthode conserve la distribution complète et n'invente pas de valeurs arbitraires : elle ajoute les latences que les requêtes omises auraient eues si elles avaient été envoyées à leur cadence prévue. Documentez toujours si vos chiffres sont corrigés ou non, et ne comparez pas un p99 corrigé à un p99 brut.

### HdrHistogram et lecture des percentiles

Un **HdrHistogram** stocke les valeurs dans des buckets logarithmiques à précision configurable (par exemple 3 chiffres significatifs), ce qui permet de couvrir une large plage (microsecondes à secondes) avec une mémoire bornée, de fusionner des histogrammes de plusieurs threads ou machines, et de calculer p50, p99, p999, max et moyennes sans conserver chaque échantillon. Pour des latences en microsecondes, choisissez l'unité et la précision avant la mesure, et vérifiez l'erreur d'arrondi maximale. Un histogramme brut sans correction de coordinated omission reste biaisé ; un histogramme corrigé sans indication de la cadence attendue n'est pas reproductible.

Interprétez les percentiles avec le nombre d'échantillons. Pour affirmer qu'un p99 est sous un seuil avec une confiance de 95 %, il faut avoir observé suffisamment d'événements : si la probabilité de dépassement est 1 %, la probabilité de n'en voir aucun sur `n` requêtes est `0,99^n` ; il faut environ 299 requêtes pour avoir 95 % de chances d'observer au moins un dépassement du p99, et environ 2 996 pour le p999. Avec 12 échantillons, un p999 n'a aucun sens. Pour un flux à faible taux (quelques messages par seconde), mesurez sur des heures ou utilisez des compteurs d'événements rares et des seuils explicites plutôt que des percentiles instables.

### Modèle de file : au-delà de M/M/1

M/M/1 suppose des arrivées de Poisson, des temps de service exponentiels, un serveur unique et une file infinie. En réalité, les files sont bornées, les services ont une variabilité propre et les arrivées sont corrélées (rafales). Pour raisonner, retenez la **formule de Kingman** : le temps d'attente moyen croît avec `ρ/(1-ρ)` et avec la somme des carrés des coefficients de variation des arrivées et des services. Deux systèmes au même `ρ` peuvent avoir des queues très différentes si l'un a des services très variables ou des rafales. Réduire la variabilité (lissage, pacing, tailles bornées) peut être plus efficace que réduire la charge moyenne.

| Modèle | Hypothèse | Attente moyenne indicative | Enseignement |
|---|---|---|---|
| M/M/1 | Poisson, service exponentiel, file infinie | `ρ / (μ - λ)` | La queue diverge quand `ρ → 1` |
| M/D/1 | Service déterministe | `ρ / (2(μ - λ))` | Réduire la variabilité divise l'attente |
| M/M/c | `c` serveurs parallèles | Formule d'Erlang C | Le pooling aide, mais chaque serveur reste saturé à `ρ → 1` |
| M/M/1/K | File finie à `K` places | Blocage dès que pleine | La perte remplace l'attente ; dimensionner le compromis |
| G/G/1 (Kingman) | Variabilité générale | `≈ ρ/(1-ρ) × (Ca²+Cs²)/2 × 1/μ` | La variabilité et les rafales dominent |

Pour une file finie M/M/1/K, la probabilité de blocage vaut `P_K = (1-ρ)ρ^K / (1-ρ^(K+1))` pour `ρ ≠ 1` (et `1/(K+1)` si `ρ = 1`). Le débit effectif est `λ(1-P_K)` : augmenter la charge au-delà d'un certain point n'augmente plus le débit utile et ne fait que croître la perte. C'est le fondement du dimensionnement par la **capacité sûre** : on choisit une charge et une taille de file telles que le p99 d'attente reste sous budget et que la perte reste sous le seuil, avec une marge pour les rafales.

### Soak, chaos et validité statistique

Un test de **soak** dure des heures ou des jours à charge réaliste : il révèle les fuites mémoire, les descripteurs non libérés, la fragmentation, les dérives de fréquence ou de température, les logs qui remplissent le disque, les tables de sessions qui s'accumulent et les horloges qui dérivent. Un test de **chaos** injecte des pannes contrôlées : perte de paquets, latence et jitter réseau (`tc netem` sur un environnement de test), coupure de lien, saturation CPU, disque plein, saut d'horloge, arrêt d'un processus, redémarrage d'un switch. Chaque expérience a une hypothèse, un périmètre (blast radius), une durée, un critère d'arrêt et un plan de rollback. Le chaos n'est pas aléatoire : il cible une propriété du système et vérifie qu'elle tient.

La **validité statistique** exige de distinguer le signal du bruit. Mesurez la variance run-to-run sur au moins 5 à 10 exécutions, calculez un intervalle de confiance (bootstrap sur les échantillons ou sur les runs), et comparez des distributions plutôt que des moyennes. Un gain de 10 µs avec une dispersion de 30 µs n'est pas démontré ; un p99 qui varie de 20 % entre runs ne permet pas de conclure sur un réglage mineur. Attention aux comparaisons multiples : tester dix réglages et retenir le meilleur produit un biais de sélection. Pré-enregistrez les hypothèses et les critères d'acceptation, alternez les variantes (A/B/A/B) pour annuler la dérive temporelle, et conservez les données brutes.

### Critères d'acceptation d'un benchmark

Un résultat n'est acceptable que s'il est **comparable, complet et reproductible**. Un critère d'acceptation typique pour un flux de marché : à `λ` messages/s pendant 1 heure, p99 de bout en bout ≤ budget, p999 ≤ budget × 1,5, zéro drop NIC et zéro gap non récupéré, taux d'erreur applicatif ≤ 10⁻⁶, CPU par cœur ≤ 70 %, mémoire stable, offset PTP dans le seuil, et rollback testé. Pour un flux d'ordres, ajoutez : aucune perte d'ordre, aucune duplication, latence de session FIX dans le budget, et comportement vérifié en saturation (blocage des nouveaux ordres plutôt qu'effondrement silencieux).

Définissez aussi le **mode d'échec accepté** : en saturation, le système doit ralentir l'amont, borner les files, rejeter explicitement avec un code d'erreur ou déclencher le kill switch, préserver l'audit et rester diagnosticable. Un système qui « tient » jusqu'à 100 % puis perd des messages sans le signaler échoue au critère, même si la moyenne est bonne. Le rapport de benchmark doit contenir la configuration complète, les conditions de charge, les résultats par étage, les drops et erreurs, la variance, les limites connues et la décision.

## 9.1 Modèle de queue et capacité

Pour une file M/M/1 de taux d'arrivée `λ` et de taux de service `μ`, l'utilisation est `ρ = λ/μ`. Le temps d'attente moyen est `W = ρ / (μ - λ)`, et le quantile de temps d'attente peut être estimé par `t_q = ln(1/(1-q) / ρ) / (μ - λ)` lorsque `ρ < 1`. Ces formules sont simplificatrices mais montrent l'essentiel : quand `ρ` approche 1, la queue croît fortement et le p99 devient très sensible à la charge. Un système à 95 % d'utilisation n'a presque plus de marge pour les rafales.

En pratique, mesurez la distribution complète, pas seulement le modèle. Le trafic de marché est bursty, les services ne sont pas exponentiels et les files sont finies. Le modèle sert à **raisonner** et à choisir des ordres de grandeur ; le benchmark sert à **décider**.

### Marge, saturations locales et files finies

La capacité sûre ne se déduit pas seulement de la moyenne : elle doit laisser une marge pour la variabilité, la perte d'un pair, les pics de marché, les opérations de maintenance et la dérive de configuration. Une règle courante est de viser au plus 60 à 70 % de la capacité mesurée pour le trafic nominal, avec un test explicite du mode dégradé à capacité réduite. Cette marge n'est pas perdue : elle diminue la probabilité d'entrer dans la zone où le p99 s'envole et elle laisse le temps de réagir avant la saturation. Elle doit être justifiée par des mesures de rafales et non choisie arbitrairement.

En pratique, la saturation apparaît souvent **localement** avant d'apparaître globalement : un cœur traite les IRQ, une queue RSS concentre un flux, un ring est trop petit, une file applicative par session se remplit, ou un switch a un buffer partagé. Un test de capacité doit donc mesurer par cœur, par queue, par flux et par étage, pas seulement le total du serveur. Le **head-of-line blocking** est un cas fréquent : un message lent ou un traitement bloquant dans une file unique retarde tous les messages derrière lui, y compris ceux qui ont un budget plus serré. Séparez les classes de trafic (market data, ordres, contrôle) par file, cœur ou priorité, et vérifiez que la priorisation ne crée pas de famine.

Les files finies introduisent un compromis explicite entre **attente** et **perte** : une file plus grande absorbe les rafales mais augmente la latence des messages qui attendent ; une file plus petite protège la latence mais augmente les drops. Le bon réglage dépend du coût d'un message perdu et du budget de latence. Pour un flux de marché, un message périmé a souvent moins de valeur qu'un message récent : la **conflation** ou l'abandon des messages anciens peut être préférable à l'accumulation. Pour un flux d'ordres, la perte n'est pas acceptable : mieux vaut ralentir l'amont ou refuser explicitement que traiter un ordre en retard sans le savoir. Dans tous les cas, le comportement en saturation doit être **observable** : compteur de drops, code d'erreur, alerte, journal.

| Phénomène | Signature | Remède |
|---|---|---|
| Saturation d'un cœur | CPU 100 % sur un cœur, autres faibles | Répartir IRQ/queues, isoler, réduire le travail par paquet |
| Ring NIC plein | `rx_out_of_buffer`, drops NIC | Augmenter le ring ou réduire la rafale/le débit par queue |
| Backlog kernel plein | drops `softnet_stat`, `time_squeeze` | Ajuster NAPI/RPS, répartir, augmenter budget avec mesure |
| File applicative pleine | drops app, latence stable puis refus | Backpressure, borner, conflation, séparer les classes |
| Buffer TCP trop grand | p99 et RTT en hausse, débit stable | Réduire buffer, vérifier BDP et congestion |
| Bufferbloat switch | latence qui monte avec la charge | QoS, ECN/PFC, dimensionner, surveiller les files |

### Dimensionnement par la concurrence et la loi de Little

La **loi de Little** `L = λW` relie le nombre moyen d'éléments dans le système (`L`), le débit (`λ`) et le temps moyen passé (`W`). Elle permet de convertir un budget de latence en nombre de messages en vol : à 100 000 messages/s et 200 µs de budget, il y a en moyenne 20 messages dans le système ; si chaque message occupe 2 Ko, cela représente 40 Ko de données en traitement, hors buffers de transport. Elle permet aussi de dimensionner le nombre de workers : si un worker traite 5 000 messages/s et que la latence cible impose au plus 4 messages en vol par worker, il faut au moins `100000 / 5000 = 20` workers en débit, et vérifier que la concurrence par worker reste bornée.

Attention aux unités et aux moyennes : la loi de Little s'applique aux moyennes en régime stable. Un système en rafale ou en saturation n'est pas en régime stable ; utilisez-la pour un ordre de grandeur et pour vérifier la cohérence de vos mesures (par exemple, un `L` mesuré très supérieur à `λW` suggère une file cachée ou une mesure incomplète). Le nombre de messages en vol dans le kernel, dans le NIC et dans l'application doit être suivi séparément : un budget de latence qui ne compte que le traitement applicatif ignore les queues en amont.

## 9.2 TP 6 : Capacité et latence de queue

**Objectif** : calculer le p99 d'attente pour plusieurs taux de charge et identifier la charge qui respecte un budget.

```python
from __future__ import annotations

import math


service_us = 6.0
budget_p99_us = 250.0
mu = 1_000_000 / service_us
for rho in [0.50, 0.70, 0.80, 0.90, 0.95]:
    lam = rho * mu
    wait_p99_us = math.log(100 * rho) / (mu - lam) * 1_000_000
    status = "OK" if wait_p99_us <= budget_p99_us else "DEPASSEMENT"
    print(
        f"rho={rho:.2f} lambda_pps={lam:,.0f} "
        f"attente_p99_us={wait_p99_us:.1f} statut={status}"
    )
```

**Travail demandé** :

1. Pourquoi le p99 d'attente augmente-t-il fortement entre 0,80 et 0,95 ? Que signifie « garder de la marge » en capacité ?
2. Le budget est 250 µs. Quelle charge maximale retenez-vous, et quelle marge appliquez-vous pour les rafales ?
3. Ajoutez une file finie et un taux de drop. Comment le résultat change-t-il quand la file est pleine ?
4. Pourquoi un benchmark en charge fermée peut-il afficher un p99 flatteur ? Comment le corriger ?
5. Proposez un plan de test de saturation : étapes, métriques, critères d'arrêt et rollback.

**Résultat attendu** : `rho=0.50 ... attente_p99_us=46.9 statut=OK`, `rho=0.70 ... 85.0 OK`, `rho=0.80 ... 131.5 OK`, `rho=0.90 ... 270.0 DEPASSEMENT`, `rho=0.95 ... 546.5 DEPASSEMENT`. Retenez la tendance et la nécessité d'une marge. Le modèle M/M/1 est une approximation : validez avec votre trafic réel.

### Extension : file finie et coordinated omission

Le premier script étend le modèle à une file finie de `K=10` places : au lieu d'une attente infinie, une partie des messages est bloquée. Le second montre l'effet du coordinated omission sur une même série : la latence brute reste à 500 µs alors que la latence corrigée par rapport à l'échéance planifiée atteint 100 ms.

```python
from __future__ import annotations

import math


service_us = 6.0
mu = 1_000_000 / service_us
K = 10
for rho in [0.50, 0.70, 0.80, 0.90, 0.95]:
    lam = rho * mu
    p_block = (1 - rho) * rho ** K / (1 - rho ** (K + 1))
    eff = lam * (1 - p_block)
    mean_in_sys = rho / (1 - rho) - (K + 1) * rho ** (K + 1) / (
        1 - rho ** (K + 1)
    )
    wait_us = mean_in_sys / eff * 1_000_000
    print(
        f"rho={rho:.2f} p_block={p_block:.4f} "
        f"debit_eff_pps={eff:,.0f} sejour_moy_us={wait_us:.1f}"
    )

scheduled = [i * 1000 for i in range(10)]
raw_latency: list[int] = []
corrected_latency: list[int] = []
for i, planned in enumerate(scheduled):
    if planned < 2500:
        send = planned
    else:
        send = 102_500 + (i - 3) * 500
    end = send + 500
    raw_latency.append(end - send)
    corrected_latency.append(end - planned)


def pct(values: list[int], q: float) -> int:
    ordered = sorted(values)
    return ordered[max(0, math.ceil(q / 100 * len(ordered)) - 1)]


print(
    f"n={len(scheduled)} raw_p99_us={pct(raw_latency, 99)} "
    f"corrected_p99_us={pct(corrected_latency, 99)} "
    f"corrected_max_us={max(corrected_latency)}"
)
```

Sortie attendue :

```text
rho=0.50 p_block=0.0005 debit_eff_pps=83,293 sejour_moy_us=11.9
rho=0.70 p_block=0.0086 debit_eff_pps=115,658 sejour_moy_us=18.3
rho=0.80 p_block=0.0235 debit_eff_pps=130,201 sejour_moy_us=22.8
rho=0.90 p_block=0.0508 debit_eff_pps=142,378 sejour_moy_us=27.9
rho=0.95 p_block=0.0694 debit_eff_pps=147,341 sejour_moy_us=30.5
n=10 raw_p99_us=500 corrected_p99_us=100000 corrected_max_us=100000
```

Avec une file finie, le séjour moyen reste borné mais la perte augmente avec la charge : à `ρ=0,95`, environ 6,9 % des messages sont rejetés. Le choix de `K` est donc un arbitrage explicite entre latence et perte. Le second résultat rappelle qu'un générateur bloqué pendant la pause mesure 500 µs partout alors que les requêtes ont subi jusqu'à 100 ms de retard par rapport à leur échéance. Si votre outil ne permet pas la correction, mesurez au minimum le retard d'émission (`send_time - planned_time`) et publiez-le avec les percentiles.

### Plan de test de saturation

1. **Préparer** : baseline à charge nominale, configuration figée, métriques par cœur/queue/étage, seuils d'arrêt, rollback et fenêtre.
2. **Palier** : augmenter la charge par paliers (par exemple 50 %, 70 %, 80 %, 90 %, 100 %, 110 % de la capacité cible), chaque palier durant assez longtemps pour dépasser les transitoires (5 à 15 minutes), avec un retour à vide entre paliers si nécessaire.
3. **Observer** : p50/p99/p999, débit effectif, drops NIC/kernel/socket/app, profondeur de file, CPU/fréquence, retransmissions, gaps, latence de session et offset PTP.
4. **Décider** : arrêter le palier si le p99 dépasse le seuil critique, si les drops dépassent le seuil, si une file reste saturée, ou si le système ne revient pas à la baseline après diminution de charge.
5. **Tester le mode dégradé** : couper un pair ou un lien, vérifier que la capacité restante et les priorités tiennent, que les ordres sont refusés proprement et que l'audit continue.
6. **Restaurer et conclure** : revenir à la configuration nominale, vérifier la baseline, consigner les courbes, la capacité sûre retenue, la marge et les limites.

Le critère d'arrêt doit être **automatique** ou déclenché par un opérateur désigné, pas laissé à l'appréciation en temps réel. Un test de saturation qui se termine par un effondrement non maîtrisé n'est pas un test réussi : c'est un incident. Le bon résultat est une courbe de dégradation connue, avec un point de rupture identifié et un comportement prévisible avant et après.

### Lecture pas à pas du TP 6 et du protocole de benchmark

| Étape / calcul | Ce qu'elle fait | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| `lambda` et `mu` | Convertit la charge et le temps de service en événements par seconde | Débit cible et capacité de service cohérents | Mélanger µs et s, ou oublier que `mu` dépend de la charge |
| `rho = lambda / mu` | Calcule le taux d'utilisation | `rho=0.50` à `0.95` dans le jeu fourni | Un ρ proche de 1 n'est pas tenable sans file et sans perte |
| `Wq` / p99 | Estime l'attente de queue et son percentile | p99 de `46.9 µs` à `546.5 µs` selon ρ | Le modèle M/M/1 suppose des arrivées et services exponentielles |
| Seuil / verdict | Compare au budget | `OK` jusqu'à `0.80`, `DEPASSEMENT` à `0.90` et `0.95` | Le verdict du modèle ne remplace pas une mesure sur le trafic réel |
| Warmup | Monte en charge avant de collecter | Caches/JIT stabilisés, pas de biais de démarrage | Commencer à mesurer dès la première requête |
| Charge ouverte | Émet selon un calendrier planifié | Latence calculée depuis l'heure d'émission prévue | Générer la requête suivante après la réponse (boucle fermée) |
| Collecte des ressources | CPU, mémoire, drops NIC, files, erreurs | Le générateur n'est pas le goulot d'étranglement | Oublier de mesurer le générateur lui-même |
| Répétition / CI | Plusieurs runs avec variance et intervalle de confiance | Décision robuste au bruit | Conclure sur un seul run ou sur une différence de 5 µs sans variance |

Pour le TP 6, retrouvez le point de rupture en augmentant ρ puis en vérifiant que la tendance du modèle est confirmée par une mesure réelle. La capacité sûre se choisit avec une marge : si `rho=0.80` est `OK` dans le modèle, votre limite d'exploitation doit encore tenir compte d'un pic de volatilité, d'une perte de redondance et de la variance entre runs. Documentez le protocole complet avec chaque résultat.

### Dépannage

- **Résultats instables** : warmup insuffisant, charge non contrôlée, bruit système, voisinage, ou durée trop courte.
- **Latence locale bonne, latence externe mauvaise** : le générateur ou la mesure ne représentent pas le chemin réel.
- **Débit qui s'effondre en saturation** : files non bornées, retransmissions, thrashing, ou absence de backpressure.

## 9.3 Quiz

1. Quelle différence entre charge ouverte et charge fermée ?
2. Qu'est-ce que le coordinated omission ?
3. Pourquoi une capacité sûre doit-elle inclure une marge ?
4. Quels paramètres doivent être versionnés pour un benchmark reproductible ?
5. Que doit faire un système en saturation pour « échouer proprement » ?
6. Pourquoi un test en charge fermée ne prouve-t-il pas un SLO de latence à débit imposé ?
7. Combien de requêtes faut-il observer pour avoir 95 % de chances de voir un dépassement du p999 ?
8. Comment une file finie transforme-t-elle une partie de l'attente en perte, et comment choisir sa taille ?
9. Quelles signatures distinguent une saturation de ring NIC, de backlog kernel et de file applicative ?
10. Quels éléments rendent un test de saturation réussi plutôt qu'incidentel ?

> **À retenir**
> Un benchmark est une **expérience contrôlée**, pas une capture de chiffres. Mesurez en charge ouverte, incluez les queues, versionnez la configuration et choisissez une capacité avec marge et un comportement de saturation testé.
<!-- DETAIL:FIN -->
