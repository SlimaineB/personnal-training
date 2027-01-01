# Module 1 : Panorama du trading et de l'infrastructure

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir** : Un système de trading relie deux flux asymétriques : un market data diffusé et reconstructible, un order entry authentifié et non idempotent par nature. Le vocabulaire (carnet, spread, liquidité, tick, slippage, TCA) fixe les exigences techniques ; la microstructure et les types d'ordres dictent les contrôles ; la latence n'a de sens que décomposée et mesurée sur des horloges cohérentes ; et la conformité fait partie du produit, pas de l'emballage.

## 3. La construction mentale

![Chaîne de valeur du trading](assets/diagrams/chaine-valeur-trading.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **1.1 Le vocabulaire qui structure tout le reste**
- **1.2 Deux chemins séparés : market data et order entry**
- **1.3 Microstructure, types d'ordres et venues**
- **1.4 Cycle de vie d'un ordre, latence et horloges**
- **1.5 Capacité, conformité et coût opérationnel**
- **Pièges fréquents du panorama**

## 4. Le mécanisme réel

### 1.1 Le vocabulaire qui structure tout le reste

Avant de parler de serveurs, de réseaux ou de protocoles, il faut nommer les objets métier. Une **venue** est le lieu où un ordre peut s'exécuter : bourse électronique, dark pool, internalisateur, système de négociation alternatif ou même un système interne. Un **carnet d'ordres** (limit order book, LOB) est la liste des intentions d'achat et de vente, organisée par prix puis par priorité d'arrivée. Le **best bid** (meilleure offre d'achat) et le **best ask** (meilleure offre de vente) sont les deux extrêmes visibles de ce carnet ; leur différence est le **spread**, coût implicite d'une exécution immédiate. La **liquidité** mesure la capacité à exécuter une quantité sans déplacer fortement le prix, et le **slippage** est l'écart entre le prix espéré et le prix réellement obtenu. Un **tick** est un événement de marché horodaté : un trade, une modification du carnet, un changement de statut de session. Enfin, le **tick-to-trade** est le délai entre la réception d'un tick et l'envoi d'un ordre ; c'est la métrique cardinale pour juger un pipeline de décision.

analogie utile : le carnet est un marché aux poissons où chaque vendeur affiche un prix et une quantité, et où les acheteurs font la queue derrière le meilleur prix. Le prix affiché n'est pas une vérité économique, seulement le point d'intersection local de l'offre et de la demande à cet instant. Dès qu'un ordre arrive, qu'une annulation tombe ou qu'une exécution survient, l'équilibre change. C'est pourquoi une plateforme ne manipule pas une « photo » abstraite du marché, mais un flux d'événements ordonnés qu'elle doit reconstruire exactement.

Le vocabulaire complète ce tableau avec l'**exécution** (confirmation totale ou partielle d'un ordre), la **TCA** (Transaction Cost Analysis, analyse des coûts d'exécution), le **VWAP** (Volume Weighted Average Price, prix moyen pondéré par les volumes), la **colocation** (hébergement des serveurs au plus près des moteurs de la venue) et la **conformité** (ensemble des obligations légales et réglementaires : audit, conservation, reporting). Pour chaque terme, posez-vous la question : quelle décision technique dépend de sa précision ? Un prix stocké en flottant rend les égalités dangereuses ; une séquence absente rend le rejeu impossible ; un horodatage sans fuseau rend toute la télémétrie fausse.

### 1.2 Deux chemins séparés : market data et order entry

Un système de trading n'est pas un tuyau unique. Il relie deux familles de flux aux propriétés opposées. Le **market data** est le plus souvent diffusé en **multicast** (un émetteur envoie un paquet à un groupe d'abonnés) vers de nombreux consommateurs : c'est un flux descendant, tolérant à une architecture de diffusion large, mais où la perte de paquets et la récupération deviennent des problèmes applicatifs. L'**order entry** est au contraire une session point à point, authentifiée et séquencée, entre la passerelle et la venue : c'est un flux montant où chaque message a une conséquence financière. Le market data peut être perdu puis récupéré par snapshot ; un ordre ne se « rattrape » pas par un simple retry aveugle.

Cette asymétrie explique les choix d'architecture. Le chemin market data privilégie la bande passante, la localité et la latence de propagation ; le chemin ordre privilégie la fiabilité, l'identification stable et la traçabilité. Une passerelle qui traite les deux avec le même modèle de session ou le même mécanisme de retry commet une erreur de conception. De même, la colocation a un sens seulement si l'ensemble de la chaîne (propagation, ingestion, décision, risque, sortie) est mesuré : un étage à 5 ms annule le bénéfice d'un maillon à 5 µs.

```text
venue --market data--> réception -> décodage -> carnet -> signal
                                                  |
                                            décision de trading
                                                  v
order entry -> contrôles pré-trade -> session venue -> ordre
                                                  |
         accusé <- venue <- exécutions, rejets, amendements
                                                  v
                    position -> réconciliation -> stockage et audit
```

Chaque flèche de ce schéma correspond à un composant qui a un état, un budget de latence et un mode de panne. Un bon réflexe consiste à dessiner ce schéma pour chaque stratégie, puis à annoter chaque flèche avec son protocole, sa séquence, son horodatage et son propriétaire. Les confusions les plus fréquentes naissent là : comparer un délai de bout en bout mesuré sur le market data à un accusé d'ordre mesuré sur une autre horloge, ou croire qu'un carnet valide il y a une seconde est encore exploitable.

### 1.3 Microstructure, types d'ordres et venues

La **microstructure** étudie la façon dont le mécanisme d'appariement transforme les intentions en prix et en exécutions. Deux notions comptent pour l'ingénieur : la **priorité** (prix d'abord, puis temps d'arrivée, parfois taille ou contrepartie) et la **sélection adverse** (le fournisseur de liquidité risque d'être exécuté précisément quand le prix va bouger contre lui). La **liquidité cachée** : icebergs, ordres pegged, dark pools : montre que le carnet visible n'est qu'une partie de l'offre. La **fragmentation** répartit cette liquidité entre plusieurs venues, et le **routage intelligent** (Smart Order Router, SOR) la choisit selon le prix, la taille, les frais et la latence. Un ordre routé sur plusieurs venues n'est pas atomique : un reliquat peut rester non couvert, c'est le **risque de legging**.

Les types d'ordres forment un catalogue de sémantiques à connaître avant d'écrire un seul contrôle :

| Type | Comportement | Piège principal |
| --- | --- | --- |
| Market | Exécute au mieux disponible, sans limite de prix | Balayage du carnet, slippage extrême en marché mince |
| Limit | Prix maximal à l'achat, minimal à la vente | Rejet si le prix n'est pas un multiple du tick |
| Stop / stop-limit | Déclenché par un prix de référence, puis market ou limit | Le déclenchement peut être sauté par un gap |
| Iceberg / réserve | Affiche une pointe et recharge la partie cachée | La partie cachée perd souvent la priorité |
| Pegged | Suit une référence (bid, ask, mid) avec décalage | Repricing en rafale, explosion du débit de messages |
| Post-only | Refuse de croiser ; reste maker | Rejets en boucle si la stratégie réessaie aussitôt |
| IOC / FOK | Exécute immédiatement le disponible / exige tout | Gestion des reliquats et des échecs partiels |
| GTC / GTD / GTT | Durée de vie explicite | Ordre purgé par la venue, à réconcilier chaque jour |

Les **venues** elles-mêmes ont des profils différents : bourses « lit » à carnet visible, dark pools à carnet caché, internalisateurs, systèmes de type ECN/ATS, plateformes de demande de cotation (RFQ), enchères périodiques. Choisir une venue n'est pas comparer un spread, mais un coût total par exécution : frais maker/taker, connectivité, données, taux de fill, profondeur, conformité et risque de contrepartie. Un ordre post-only qui devient taker, ou un ordre caché exécuté au mauvais moment, peut coûter plus cher que le spread affiché ne le laisse croire.

### 1.4 Cycle de vie d'un ordre, latence et horloges

Le **cycle de vie d'un ordre** est une succession d'états chacun porteur d'une preuve : intention interne, contrôles pré-trade, envoi, attente d'accusé, accepté, partiellement exécuté, exécuté totalement, annulation demandée ou confirmée, remplacé, rejeté, expiré. Deux pièges reviennent sans cesse. D'abord la **course condition** : un ordre d'annulation peut arriver après une exécution partielle ou totale ; la réalité de la venue (le fill) primer sur l'optimisme local (l'annulation). Ensuite la persistance des identifiants : la correspondance entre l'identifiant client (`ClOrdID`) et l'identifiant attribué par la venue (`OrderID`) doit être écrite avant l'envoi, jamais après, sinon un crash rend l'ordre impossible à retrouver.

La **latence** se décompose en étages : propagation réseau, pile noyau et ingestion, décodage, mise à jour du carnet, décision, contrôle de risque, sérialisation, envoi, appariement chez la venue, retour de l'exécution. Chaque étage a une médiane et une **queue** (p99, p99.9) très différentes : un budget qui ne regarde que la moyenne masque les incidents qui coûtent de l'argent. Les **horloges** sont l'autre source d'erreur majeure. NTP (Network Time Protocol) donne une précision de l'ordre de la milliseconde à la dizaine de millisecondes ; PTP (Precision Time Protocol, IEEE 1588) atteint la submicroseconde en colocation avec un grandmaster dédié et des commutateurs compatibles. Soustraire un horodatage de venue d'un horodatage local sans bornage de l'offset mesure surtout l'écart d'horloge. Enfin, l'**âge** d'une donnée compte autant que son exactitude : un prix juste mais vieux de 500 ms peut être plus dangereux qu'une absence de prix.

### 1.5 Capacité, conformité et coût opérationnel

Le **modèle de capacité** répond à une question simple : combien de messages par seconde, combien de symboles, combien de gigaoctets par jour, avec quelle marge pour les rafales ? On le construit en partant du nombre de symboles suivis, du taux de messages par symbole en régime nominal et en pic (ouverture, clôture, annonce macroéconomique), du taux de rafale, puis en dimensionnant chaque étage : réception réseau, décodage, carnet, stockage, réplication, requêtes analytiques. Le **budget de latence** se fait dans l'autre sens : on fixe le p99 cible de bout en bout, puis on le répartit entre étages et on vérifie chaque étage par la mesure. Un budget sans mesure n'est qu'un vœu.

La **conformité** n'est pas un module ajouté à la fin : c'est un produit du système. Les régimes varient selon la juridiction, en Europe, MiFID II / MiFIR encadrent la meilleure exécution, la transparence, la déclaration des transactions, la conservation et la synchronisation des horloges, avec des précisions opérationnelles dans les normes techniques RTS (Regulatory Technical Standards) ; aux États-Unis, la Reg NMS structure la fragmentation et la Rule 15c3-5 impose des contrôles pré-trade pour l'accès direct au marché. Le socle commun est toujours le même : chaque ordre, amendement, annulation, rejet et changement de configuration doit être horodaté, attribuable et conservé dans un journal protégé contre l'altération. Un système rapide mais non auditable est inutilisable en production.

Enfin, le **coût total de possession** (TCO, Total Cost of Ownership) dépasse la facture des serveurs : colocation, fibres, alimentation, refroidissement, licences de données, stockage des ticks, observabilité, environnements de recette, astreinte et audits. La question n'est jamais « quelle est la latence la plus faible ? » mais « quelle latence est nécessaire pour la valeur créée, et à quel coût durable ? ». Une architecture hybride (recherche et backtests dans le cloud, exécution et market data critique en colocation) est souvent le compromis raisonnable, à condition de documenter les domaines de défaillance et de tester la cohérence des sessions lors des bascules.

```bash
# Exemple de vérification minimale d'une synchronisation d'horloge
chronyc tracking        # dérive et offset NTP
timedatectl status      # état de la synchronisation système
```

### Pièges fréquents du panorama

- Confondre **latence** (délai d'un événement) et **débit** (volume par seconde) : un système peut être très rapide sur chaque message et incapable d'absorber une rafale.
- Comparer un **tick-to-trade** local avec un **round-trip** vers la venue : ce ne sont ni les mêmes points de départ, ni les mêmes horloges.
- Utiliser un **carnet** après un gap de séquence parce que « le prix a l'air normal ». Un prix plausible peut être faux.
- Représenter les **prix** en flottants binaires et croire que l'égalité ou la somme seront exactes.
- Oublier qu'une **venue** peut suspendre un instrument, élargir ses bandes de prix ou purger des ordres en fin de séance : le statut de session est une donnée de trading à part entière.
- Dessiner une architecture sans annoter les **budgets de latence**, les modes de panne et les propriétaires : le schéma devient une illustration, pas un document de conception.

## 5. L'application

**Objectifs du chapitre**

- Situer les acteurs, les venues et les flux d'un système de trading.
- Décrire le cycle de vie d'un ordre et les données de marché associées.
- Construire un modèle de capacité et un budget de latence pour une plateforme.
- Réaliser le TP 1 : estimer débit, bande passante, stockage et marge de latence.

**Mise en pratique guidée**

- **1.2 TP 1 : Modèle de flux et budget** — calculer le débit, la bande passante, le stockage quotidien et vérifier un budget de latence.

## 6. La vérification

1. Quels acteurs et flux composent une plateforme de trading ?
2. Quelles étapes séparent un tick d'une exécution ?
3. Pourquoi un gap de séquence est-il un incident de données ?
4. Quels facteurs choisir pour dimensionner le stockage ?
5. Pourquoi le cloud n'est-il pas toujours adapté au chemin d'exécution ?

> **À retenir**
> Une plateforme de trading est un **système de flux et de contrats** : market data périssable, ordres idempotents, risk avant envoi, traces et réconciliation. Dimensionnez avec des pics, mesurez des distributions et gardez une marge.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Situer les acteurs, les venues et les flux d'un système de trading.
> - Décrire le cycle de vie d'un ordre et les données de marché associées.
> - Construire un modèle de capacité et un budget de latence pour une plateforme.
> - Réaliser le TP 1 : estimer débit, bande passante, stockage et marge de latence.

**Durée** : 4 h · **Prérequis** : Linux, réseau, notions de marchés · **TP associé** : TP 1.

## 1.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : Linux et réseau de base (processus, TCP/UDP, latence), savoir lire un tableau et un pourcentage. Aucune connaissance des marchés financiers n'est supposée : les termes métier sont définis ici.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Venue | Lieu d'exécution : bourse, dark pool, broker, système interne | Chaque venue a ses règles, horaires, frais, protocoles et sa propre latence |
| Carnet d'ordres | Liste des ordres d'achat et de vente triés par prix puis par priorité | C'est l'état du marché à partir duquel on calcule le prix exécutable |
| Best bid / ask | Meilleur prix acheteur / meilleur prix vendeur | Leur écart est le spread ; un carnet incomplet donne un faux prix |
| Spread | Écart entre best ask et best bid | Coût implicite de l'exécution immédiate et indicateur de liquidité |
| Liquidité | Capacité à exécuter une quantité sans trop déplacer le prix | Détermine la taille exécutable et le slippage attendu |
| Tick | Événement de marché horodaté : trade, mise à jour de carnet, statut | Unité de base du market data et du rejeu |
| Market maker / hedge fund | Fournisseur de liquidité / investisseur cherchant un avantage ou une couverture | Leurs besoins (faire/prendre, vitesse, discrétion) dictent l'architecture |
| Ordre / exécution | Instruction d'achat ou de vente / confirmation totale ou partielle | Le cycle ordre → accusé → exécution → réconciliation doit être traçable |
| Slippage | Écart entre prix attendu et prix exécuté | Mesure le coût réel de la latence et de l'impact de marché |
| TCA / VWAP | Analyse des coûts de transaction / prix moyen pondéré par les volumes | Sert à évaluer la qualité d'exécution sans confondre performance et chance |
| Tick-to-trade | Temps entre réception d'un tick et envoi de l'ordre | Chaîne critique qui relie données, décision, risque et order entry |
| Colocation | Serveurs placés près de la venue et de ses switches | Réduit la propagation ; impose coût, baie, énergie et exploitation |
| Conformité | Obligations légales et règles de marché (audit, conservation, reporting) | Une plateforme rapide mais non auditable est inutilisable en production |

### Schéma : du tick à l'exécution

```text
venue --market data (multicast/TCP)--> réception -> carnet -> signal
                                                         |
                                                   décision de trader
                                                         v
order entry -> contrôles pré-trade/risk -> session venue -> ordre
                                                         |
              accusé <- venue <- exécution partielle/totale/rejet
                 v
        mise à jour position/état -> réconciliation -> stockage/audit/TCA
```

> **En production / hedge fund** : Un desk distingue toujours le chemin **market data** (souvent multicast, un émetteur pour plusieurs abonnés) du chemin **order entry** (sessions point à point, authentifiées et séquencées). Les deux ont des budgets de latence et des modes de panne séparés. La colocation n'a de sens que si le budget complet (venue, réseau, décision, risque, sortie) est mesuré ; un maillon lent annule le gain des autres.
>
> **Erreur de débutant** : Confondre latence et débit, comparer un tick-to-trade avec un round-trip, ou croire qu'un carnet peut être utilisé alors qu'il vient de recevoir un gap de séquence. Un prix « valide » mais vieux de plusieurs centaines de millisecondes peut être plus dangereux qu'une absence de prix.
>
> **À savoir expliquer** : Le cycle de vie d'un ordre de bout en bout, la différence entre snapshot et incrément, pourquoi on représente les prix en entiers de ticks, et comment la microstructure (spread, liquidité, slippage) influence la conception technique. Expliquez aussi pourquoi market data et ordres ne suivent pas le même modèle de transport.

Un système de trading relie des **venues** (bourses, dark pools, brokers), des **participants** (market makers, hedge funds, prop trading), des **fournisseurs de market data**, des **passerelles d'ordres** et des **systèmes de risque et de conformité**. Les flux sont asymétriques : le market data est souvent diffusé en multicast à de nombreux abonnés, tandis que les ordres sont des sessions point à point, authentifiées et séquencées. Chaque venue a ses horaires, ses règles, ses types d'ordres, ses frais et ses messages.

Le **cycle de vie d'un ordre** comprend : décision, contrôles pré-trade, envoi, accusé de réception, exécutions partielles, amendements, annulation, rejet, expiration et réconciliation. Chaque transition doit être traçable : identifiant client, identifiant venue, horodatage, état, quantité, prix, motif de rejet. Un ordre sans identifiant stable est impossible à réconcilier après une reconnexion.

Le **market data** comprend des snapshots et des incréments : meilleures limites, profondeur, trades, statuts de session, indices, données de référence. Les messages sont souvent numérotés par séquence ; un gap doit être détecté et récupéré par snapshot ou replay. La **fraîcheur** compte : un prix vieux de 500 ms peut être inutilisable même s'il est techniquement valide.

La **latence** d'un système de trading se décompose en : propagation réseau, ingestion, décodage, mise à jour du carnet, décision, contrôles de risque, sérialisation, envoi, attente de l'accusé et exécution. Le **tick-to-trade** mesure le temps entre la réception d'un tick et l'envoi de l'ordre ; il ne inclut pas la latence de l'exchange ni l'exécution. Le **round-trip** inclut l'aller-retour vers la venue. Ces métriques doivent être définies précisément et mesurées avec des horloges cohérentes.

La **colocation** réduit la propagation ; le **cloud** apporte l'élasticité mais ajoute de la virtualisation et de la variabilité. Les architectures hybrides sont courantes : recherche et backtest dans le cloud, exécution colocalisée. Le choix dépend du budget de latence, des exigences de conformité, du coût et de la capacité de l'équipe.

### Microstructure : carnet, liquidité et découverte de prix

Le **carnet d'ordres limite** (limit order book, LOB) est la structure centrale des marchés électroniques en continu. Il agrège les intentions d'achat et de vente par prix, et le moteur d'appariement applique une règle de priorité (prix, puis temps, parfois taille ou contrepartie). Le **spread** bid-ask rémunère la fourniture de liquidité et l'inventaire du market maker ; la **profondeur** visible à chaque niveau renseigne sur la capacité à absorber un flux. Un carnet n'est pas une photo statique : c'est un système dynamique où chaque annulation, chaque exécution et chaque insertion modifie l'équilibre. Le prix affiché n'est donc qu'un point de consensus local, pas une vérité économique.

La distinction entre **liquidité visible** et **cachée** est structurante : icebergs, pegged et dark pools exécutent sans afficher toute leur taille. La **sélection adverse** frappe le fournisseur de liquidité exécuté quand le prix bouge contre lui, d'où un spread plus large et des tailles réduites en cas de volatilité ou d'incertitude. Le **flux informé** ne se lit pas dans FIX ; on l'infère par les corrélations entre trades, carnet et mouvements ultérieurs.

La **fragmentation** répartit la liquidité entre bourses, MTF, dark pools et internalisateurs. Le **routage intelligent** (SOR) choisit la venue selon prix, taille, frais, probabilité de fill et latence. Un ordre routé n'est pas atomique : une exécution multi-venues peut laisser une position partiellement couverte (**risque de legging**). Le prix consolidé (NBBO ou équivalent) est une construction, jamais une garantie d'exécution simultanée.

Les **enchères** (ouverture, clôture, suspension) accumulent les ordres puis calculent un prix d'équilibre maximisant le volume exécutable, avec allocation par priorité et pro rata. Les **halts** et **LULD** imposent bandes de prix et pauses ; le carnet peut être gelé ou rouvert par enchère. Le statut de session est donc une donnée de premier ordre.

### Typologie des venues et modèles d'exécution

| Type de venue | Visibilité | Priorité / appariement | Latence typique | Usage principal | Risques spécifiques |
| --- | --- | --- | --- | --- | --- |
| Bourse électronique lit | Carnet visible | Prix-temps | Faible à très faible | Découverte de prix, exécution | Fragmentation, latence, frais |
| Dark pool / MTF dark | Carnet caché | Prix-temps, midpoint | Faible | Réduction d'impact | Liquidité incertaine, contrôle de contrepartie |
| Internaliste / SI | Flux client | Contrepartie maison | Faible | Exécution retail, flux non informé | Conflit d'intérêt, qualité de prix |
| ECN / ATS | Carnet visible ou semi | Variable | Faible | Collecte de liquidité | Réglementation locale, règles d'accès |
| RFQ / plateforme de demande | Cotation sur demande | Négociation | Moyenne | Produits OTC, tailles importantes | Latence de réponse, fuite d'information |
| Enchère périodique | Carnet pré-enchère | Prix d'équilibre, pro rata | Non critique | Ouverture/clôture, marchés peu liquides | Complexité de l'allocation, horaires |
| Marché de détail / dark pool régulé | Flux agrégé | Meilleure exécution | Faible | Exécution client | Meilleure exécution, transparence |

Le choix d'une venue combine **frais** (maker/taker, rebates, données, connectivité), **latence**, **profondeur**, **taux de fill**, **conformité** et **risque de contrepartie**. Modélisez le coût total par exécution, pas seulement le spread affiché : un post-only qui devient taker ou un ordre caché peut coûter plus cher qu'il n'y paraît.

### Types d'ordres : sémantique, priorité et pièges

- **Market** : exécute au mieux disponible, sans limite de prix. Risque de balayage du carnet, de slippage extrême en cas de liquidité mince ou de gap. À interdire ou encadrer par des limites de prix et de quantité, surtout en ouverture et en volatilité.
- **Limit** : prix maximal à l'achat, minimal à la vente. Peut rester au carnet ; la priorité dépend du prix puis du temps. Un prix hors tick size ou hors bande est rejeté par la venue.
- **Stop** et **stop-limit** : se déclenche sur un prix de référence (dernier trade, bid/ask) puis devient market ou limit. Le risque est le **gap** : le prix de déclenchement peut être traversé sans exécution au niveau espéré. Le stop-limit peut ne jamais s'exécuter dans un marché en chute libre.
- **Iceberg / réserves** : affiche une pointe et recharge à mesure des exécutions. La partie cachée perd souvent la priorité et peut être détectée par les participants ; le paramétrage de la pointe est un arbitrage entre discrétion et risque d'exécution.
- **Pegged** : le prix suit une référence (bid, ask, midpoint) avec un décalage. Le risque est le **repricing** en rafale et l'explosion du débit de messages ; il faut un throttle et une politique de déconnexion.
- **Post-only** : refuse de devenir taker ; si le prix croise, l'ordre est rejeté ou repricé selon la venue. Utile pour garantir le rôle de maker, mais peut créer des rejets massifs en marché rapide.
- **IOC / FOK** : Immediate-Or-Cancel exécute ce qui est possible puis annule le reste ; Fill-Or-Kill exige une exécution totale immédiate. Attention aux **partiels** et à la gestion des reliquats dans les stratégies.
- **GTD / GTT / GTC** : durée de vie explicite. Un GTC peut survivre à la session mais être purgé par la venue ; il faut réconcilier après chaque journée.
- **Ordres conditionnels et paniers** : dépendent d'un événement ou d'un lot ; leur sémantique est propriétaire et doit être testée venue par venue.

### Participants et contraintes opérationnelles

| Participant | Objectif | Horizon | Sensibilité latence | Contraintes dominantes |
| --- | --- | --- | --- | --- |
| Market maker | Fournir la liquidité, capturer le spread | Intraday, secondes à minutes | Très forte | Inventaire, marge, obligations de cotation, sélection adverse |
| HFT / prop | Arbitrage, market making, signal court terme | Microsecondes à secondes | Extrême | Coût technique, risk limits, conformité, accès |
| Hedge fund / asset manager | Alpha, exécution de flux | Minutes à jours | Moyenne | Impact, TCA, meilleure exécution, frais |
| Broker | Exécuter pour le client | Variable | Moyenne | Meilleure exécution, ségrégation, reporting |
| Trésorerie / corporate | Couverture, gestion de risque | Jours à mois | Faible | Contrepartie, comptabilité, conformité |
| Opérateur de marché | Organiser le marché, diffuser les données | Continu | Forte | Stabilité, équité, réglementation, capacité |

Chaque participant impose des contraintes propres : **repricing** et latence pour le market maker, **preuves TCA** pour l'asset manager, **audit trail** et ségrégation pour le broker, **capacité** et **équité** pour l'opérateur. Un système conçu pour un seul profil est rarement extensible aux autres.

### Cycle de vie détaillé d'un ordre

| État | Signification | Événements d'entrée | Événements de sortie | Notes de contrôle |
| --- | --- | --- | --- | --- |
| Draft / Intent | Intention interne, pas encore envoyée | Décision, contrôle pré-trade | Envoi ou abandon | Doit porter un identifiant interne stable |
| PendingNew | Envoyé, accusé non reçu | Envoi FIX/OUCH | Ack, Reject, timeout | Retry idempotent avec même ClOrdID |
| New / Accepted | Accepté par la venue | ExecutionReport(New) | Fill, Cancel, Replace, Expire | OrderID venue à conserver |
| PartiallyFilled | Exécution partielle | ExecutionReport(Partial) | Fill total, Cancel, Replace | Cumul quantité exécutée et reste |
| Filled | Quantité totale exécutée | Dernier fill | Aucun | Position et PnL mis à jour |
| PendingCancel | Annulation envoyée | CancelRequest | Canceled, Reject, Fill | Course entre fill et cancel |
| PendingReplace | Amendement envoyé | ReplaceRequest | Replaced, Reject | Vérifier que l'OrderID ne change pas |
| Canceled / Expired / Rejected | État terminal | Cancel, Expire, Reject | Aucun | Motif et horodatage obligatoires |
| Suspended / Halted | Marché ou instrument suspendu | Statut de session, halt | Reprise ou expiration | Ne pas envoyer d'ordre tant que suspendu |

Le **course condition** est un piège classique : un `CancelRequest` peut arriver après un fill partiel ou total. La plateforme doit accepter l'état réel de la venue (le fill gagne) et ne pas écraser la position avec une annulation locale optimiste. De même, un `Replace` peut être rejeté alors que l'ordre initial reste actif ; ne jamais supprimer l'état initial avant l'accusé de remplacement. Les identifiants doivent être **uniques par jour et par session**, et la correspondance `ClOrdID` interne ↔ `OrderID` venue doit être persistée avant l'envoi, pas après.

### Chaîne de latence, horloges et horodatage

Décomposer la latence en étages mesurables est indispensable pour arbitrer. Un pipeline typique comporte : réception NIC (capture matérielle), pile réseau et noyau, ingestion/conversion, décodage, mise à jour du carnet, moteur de décision, contrôles de risque, sérialisation, envoi NIC, propagation, appariement venue, retour d'exécution. Chaque étage a une latence médiane et une **queue** (p99, p99.9) très différente. Un budget qui ne considère que la médiane masque les incidents.

Les **horloges** sont une source d'erreur majeure. NTP offre une précision de l'ordre de la milliseconde à la dizaine de millisecondes, insuffisante pour comparer des timestamps de venues à la microseconde. PTP (IEEE 1588) avec grandmaster dédié et switches boundary/transparent atteint la submicroseconde en colocation. Surveillez **offset**, **skew**, fréquence et sauts d'horloge ; documentez la source et l'incertitude.

| Étage | Source de latence | Facteur de variabilité | Mesure recommandée |
| --- | --- | --- | --- |
| Réseau entrant | Propagation, fibres, switching | Distance, congestion, microbursts | Timestamp NIC, sondes PTP |
| Noyau / ingestion | Syscalls, IRQ, copies mémoire | Charge CPU, affinéité, noyau | Compteurs matériels, traces |
| Décodage | Format, branchements, cache | Taille message, schéma, CPU | Histogrammes par type |
| Carnet | Structures, allocations | Profondeur, GC, contention | Profilage, p99 par symbole |
| Décision | Algorithme, données | Complexité, I/O | Temps CPU et wall-clock |
| Risk | Règles, verrous, persistance | Contention, disque | Latence par règle |
| Sortie | Sérialisation, NIC, queue | Backpressure, MTU | Timestamp NIC sortant |

Le **tick-to-trade** se mesure du timestamp de réception du tick (idéalement matériel) à l'émission de l'ordre. Le **round-trip** ajoute le réseau aller, l'appariement et le retour de l'accusé. Le **tick-to-fill** ajoute l'exécution. Aucune de ces métriques ne mesure la latence perçue par l'utilisateur final, qui inclut la décision humaine ou amont, la file d'attente de la passerelle et la confirmation UI. Définissez chaque métrique dans un glossaire versionné et mesurez-les avec la même base temporelle.

### Régulation, conformité et obligations

Les exigences varient par juridiction, mais un socle revient. **MiFID II / MiFIR** en Europe impose la meilleure exécution, la transparence, la déclaration des transactions, la conservation des enregistrements, la synchronisation des horloges (avec des tolérances selon l'activité), des contrôles pré-trade et un kill switch pour les membres de marché, ainsi que des tests algorithmiques documentés. **RTS 6** précise les exigences de contrôle et de gouvernance pour les firmes d'investissement. **RTS 27/28** encadrent la publication de données de qualité d'exécution. Aux États-Unis, la **Reg NMS** structure la fragmentation et la meilleure exécution, et la **Rule 15c3-5** (market access) exige des contrôles de risque pré-trade pour l'accès direct.

La conformité est un **produit du système** : chaque ordre, amendement, annulation, rejet, contrôle et changement de configuration doit être horodaté, attribuable et conservé selon la durée légale. Les **journaux d'audit** doivent être immuables ou scellés et protégés contre les modifications.

### TCA, impact de marché et coûts

L'analyse **TCA** décompose le coût : spread payé, slippage vs arrivée/VWAP/TWAP/close, impact temporaire et permanent, frais et coût d'opportunité. L'**implementation shortfall** compare le prix de décision au prix moyen exécuté, ordres non exécutés valorisés au prix final. VWAP et TWAP sont des benchmarks de participation, manipulables si la stratégie influence le volume ; l'arrival price est plus fidèle à la décision mais sensible à la volatilité.

L'**impact de marché** croît avec la participation au volume et la taille relative à la liquidité. Mesurez la **participation**, le **taux de fill**, le **temps de complétion**, le **slippage réalisé** et la **réversion post-trade**. Un TCA honnête compare des distributions et des contre-factuels, et documente source de prix, fenêtre et filtres.

### Données de référence et référentiels

Les **données de référence** comprennent l'identité de l'instrument (ISIN, CUSIP, SEDOL, FIGI, ticker local, MIC), la classe d'actif, la devise, la place de cotation, le tick size, le lot size, les horaires et calendriers, les bandes de prix, les frais, les corporate actions et les mappings entre identifiants. Le **symbologue** est un point de défaillance fréquent : un ticker peut être réutilisé, un ISIN couvrir plusieurs lignes, un MIC désigner une plateforme ou un segment. Il faut une **golden source** et un rapprochement avec les référentiels des venues. Calendriers et **corporate actions** (split, dividende, fusion) doivent être **versionnés** avec une date d'effet pour rendre les calculs historiques reproductibles.

### Colocation, cloud et topologie

La **colocation** place les serveurs près des moteurs de la venue (fibres dédiées, switches faible latence, PTP), réduisant la propagation à quelques microsecondes au prix du coût, de l'espace, du refroidissement et de la sécurité physique. La **redondance** (cages, fibres, switches) évite le point unique de défaillance mais complique la cohérence entre chemins.

Le **cloud** apporte élasticité et présence mondiale, mais virtualisation, partage réseau et variabilité augmentent la latence et sa **queue**. Les architectures **hybrides** combinent cloud pour la recherche et colocation/bare metal pour l'exécution et le market data critique. Documentez les **domaines de défaillance**, les chemins réseau et les procédures de bascule ; un plan de reprise non testé pour la cohérence des sessions et séquences est une fausse assurance.

## 1.1 Modèle de capacité

Pour dimensionner, estimez par venue : nombre de symboles, taux de mises à jour, taille moyenne des messages, taille des pics, durée de la session, rétention. Le débit en octets/s est `messages/s × octets/message`. Le stockage quotidien est `débit × durée de session`, auquel il faut ajouter les réplicas, les index, les snapshots et la compression. Un facteur de pic de 3 à 10 est fréquent ; ne dimensionnez pas sur la moyenne.

Le **budget de latence** doit être décomposé et versionné. Exemple : 100 µs de réseau, 20 µs d'ingestion, 10 µs de décodage, 15 µs de carnet, 20 µs de décision, 10 µs de risk, 15 µs de sortie, 10 µs de marge, soit 200 µs. Ce budget sert à arbitrer un composant, pas à promettre une latence commerciale.

### Formulation complète du dimensionnement

Le calcul de capacité doit expliciter toutes les hypothèses :

- **Débit nominal** : `Σ (mises à jour/s par flux)` pour chaque venue, chaque canal (données, exécutions, statuts) et chaque environnement (production, replay, test).
- **Facteur de pic** : multiplicateur appliqué au nominal pour couvrir les ouvertures, les annonces macroéconomiques, les rafales d'annulations et les incidents de venue. Un facteur de 3 à 10 est courant ; mesurez-le sur vos propres histogrammes par minute plutôt que de recopier une valeur.
- **Taille de message** : taille moyenne et taille p99. Pour un encodage binaire à longueur variable, la taille moyenne cache les messages exceptionnels ; dimensionnez sur la bande passante p99.
- **Rétention** : jours en ligne, mois en archive et en cold storage, avec coûts de stockage et de restauration.
- **Réplication** : copies synchrones/asynchrones, index, snapshots et métadonnées ; facteur 2 à 3 sur le stockage brut.
- **Compression** : ratio réel mesuré par flux (zstd pour le compromis, snappy pour la vitesse) ; coût CPU à l'écriture et à la lecture.
- **Marge opérationnelle** : capacité pour absorber panne de réplica, rejeu ou migration ; visez 50 à 70 % d'utilisation nominale.

La **loi de Little** relie le nombre d'éléments dans un système à l'arrivée et au temps de séjour : `L = λ × W`. Dans un pipeline, si le débit d'arrivée dépasse durablement le débit de service, les files croissent sans limite et la latence explose. Le taux d'utilisation `ρ = λ / μ` doit rester nettement inférieur à 1 ; à `ρ = 0,9`, les temps d'attente deviennent très sensibles aux rafales. Mesurez la **profondeur des files** par étage, pas seulement le débit global.

### Budget de latence : construction et mesure

Un budget de latence est un **contrat entre composants**. On le construit en partant de l'objectif global (par exemple 200 µs tick-to-trade au p99), en allouant des enveloppes par étage, puis en mesurant chaque étage avec la même base temporelle. Il faut distinguer :

- **Médiane, p99/p99.9 et jitter** : la médiane décrit le chemin, la queue reflète interruptions, garbage collector, contention, défauts de page et congestion.
- **Débit maximal soutenable** : charge à laquelle p99 reste dans le budget, distincte du pic ponctuel.

Les pièges classiques sont : horloges non synchronisées, temps d'attente en file non déclaré, télémétrie trop coûteuse, mesure à vide ou comparaison d'étages différents. Versionnez le budget avec sa configuration et testez-le en charge réaliste.

### Exercice complémentaire : capacité avec réplicas, compression et file

```python
from __future__ import annotations

feeds = [
    {"venue": "XNAS", "updates_per_s": 90_000, "msg_bytes": 80},
    {"venue": "XEUR", "updates_per_s": 45_000, "msg_bytes": 64},
]
session_seconds = int(6.5 * 3600)
peak_factor = 4
replicas = 2
compression_ratio = 3
target_utilization = 0.7

total_peak_pps = 0
for feed in feeds:
    peak_pps = feed["updates_per_s"] * peak_factor
    peak_bytes_s = peak_pps * feed["msg_bytes"]
    daily_gb_raw = peak_bytes_s * session_seconds / 1_000_000_000
    daily_gb_stored = daily_gb_raw * replicas / compression_ratio
    total_peak_pps += peak_pps
    print(
        f"{feed['venue']}: peak_pps={peak_pps:,} peak_mbps={peak_bytes_s * 8 / 1e6:.1f} "
        f"go_jour_brut={daily_gb_raw:.1f} go_jour_stocke={daily_gb_stored:.1f}"
    )

service_pps = total_peak_pps / target_utilization
rho = total_peak_pps / service_pps
queue_delay_ms = rho / (service_pps - total_peak_pps) * 1_000
print(f"peak_pps_total={total_peak_pps:,} service_pps_cible={service_pps:,.0f} rho={rho:.2f}")
print(f"attente_file_moyenne_ms={queue_delay_ms:.3f}")
```

**Lecture** : avec un facteur de pic de 4, le débit de pointe atteint `540 000` messages/s. Le stockage quotidien avec pic est de `943,49 Go/jour` bruts, puis `628,99 Go/jour` après deux réplicas et compression de 3 (`943,49 × 2 / 3`), soit un facteur net de `2/3` et non une division par 6. Le temps d'attente moyen en file M/M/1 vaut `ρ / (μ - λ)` et explose quand la marge de service `μ - λ` se réduit : dimensionnez les consommateurs et le replay, pas une promesse de latence.

## 1.2 TP 1 : Modèle de flux et budget

**Objectif** : calculer le débit, la bande passante, le stockage quotidien et vérifier un budget de latence.

```python
from __future__ import annotations


feeds = [
    {"venue": "XNAS", "symbols": 800, "updates_per_s": 90_000, "msg_bytes": 80},
    {"venue": "XEUR", "symbols": 300, "updates_per_s": 45_000, "msg_bytes": 64},
]
session_seconds = int(6.5 * 3600)
total_pps = 0
total_bytes_s = 0
for feed in feeds:
    bytes_s = feed["updates_per_s"] * feed["msg_bytes"]
    daily_gb = bytes_s * session_seconds / 1_000_000_000
    per_symbol = feed["updates_per_s"] / feed["symbols"]
    total_pps += feed["updates_per_s"]
    total_bytes_s += bytes_s
    print(
        f"{feed['venue']}: pps={feed['updates_per_s']:,} "
        f"mbps={bytes_s * 8 / 1_000_000:.1f} "
        f"stockage_go_jour={daily_gb:.2f} maj_par_symbole={per_symbol:.1f}"
    )
budget_us = {"reseau": 100, "ingestion": 20, "decodage": 10, "carnet": 15, "decision": 20, "risk": 10, "sortie": 15}
marge_us = 200 - sum(budget_us.values())
print(f"total_pps={total_pps:,} debit_mbps={total_bytes_s * 8 / 1_000_000:.2f}")
print(f"budget_us={sum(budget_us.values())} marge_us={marge_us}")
print(f"verdict={'OK' if marge_us >= 0 else 'DEPASSEMENT'}")
```

**Travail demandé** :

1. Pourquoi dimensionne-t-on sur un facteur de pic plutôt que sur la moyenne ? Quel facteur choisissez-vous pour un flux de market data ?
2. Ajoutez deux réplicas et un facteur de compression de 3 pour le stockage. Combien de Go par jour obtenez-vous ?
3. Le budget est dépassé de 20 µs. Quelles options privilégiez-vous : réduire la marge, optimiser un étage, ou changer d'architecture ? Justifiez.
4. Pourquoi le tick-to-trade n'est-il pas la latence totale perçue par le trader ? Quelles étapes manquent ?
5. Quelles données de référence et quels horodatages devez-vous stocker pour pouvoir rejouer une décision ?

**Résultat attendu** : `XNAS: pps=90,000 mbps=57.6 stockage_go_jour=168.48 maj_par_symbole=112.5`, `XEUR: pps=45,000 mbps=23.0 stockage_go_jour=67.39 maj_par_symbole=150.0`, `total_pps=135,000 debit_mbps=80.64`, `budget_us=190 marge_us=10`, `verdict=OK`.

### Lecture pas à pas du TP 1 et du budget de latence

| Étape / calcul | Ce qu'elle fait | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| Débit par venue | Multiplie messages/s, symboles et mises à jour par seconde | `XNAS: pps=90,000`, `XEUR: pps=45,000`, `total_pps=135,000` | Oublier les snapshots, trades ou messages de statut dans le mélange |
| `mbps` | Convertit le débit de paquets en Mbit/s avec la taille moyenne | `XNAS: 57.6`, `XEUR: 23.0`, `debit_mbps=80.64` | Confondre bits et octets, ou ignorer l'en-tête et l'overhead |
| Stockage par jour | Multiplie octets/s par la durée de séance et convertit en Go | `168.48 Go/jour` et `67.39 Go/jour` | Mélanger 1 000 et 1 024, ou oublier réplicas, compression et rétention |
| Mises à jour par symbole | Vérifie que le débit par symbole reste réaliste | `maj_par_symbole=112.5` et `150.0` | Un symbole concentré peut saturer une queue ou un thread |
| Budget de latence | Répartit le budget total entre les étages et calcule la marge | `budget_us=190`, `marge_us=10`, `verdict=OK` | Une marge nulle ou négative impose de revoir l'architecture, pas de l'arrondir |
| Lecture du verdict | Relie capacité, débit et latence au scénario de trading | Les deux venues tiennent dans le modèle fourni | Un modèle moyen ne prouve pas le p99 sous rafale de volatilité |

Dans le TP 1, faites varier le taux de mises à jour et la part des snapshots : si le stockage ou la bande passante double, le goulot peut devenir le disque ou la NIC avant la latence. Le budget `190 µs` doit être présenté comme une cible par étage (`réseau`, `kernel`, `application`, `risk`, `sortie`), sinon un dépassement ne dit pas où agir.

### Dépannage

- **Capacité sous-estimée** : pics de volatilité, rafales d'ouvertures, messages de référence, réplicas et index oubliés.
- **Budget irréaliste** : latence mesurée sans horloge commune ou sans compter l'attente dans les files.
- **Stockage qui explose** : rétention non définie, doublons, snapshots trop fréquents ou absence de compression.

## 1.3 Quiz

1. Quels acteurs et flux composent une plateforme de trading ?
2. Quelles étapes séparent un tick d'une exécution ?
3. Pourquoi un gap de séquence est-il un incident de données ?
4. Quels facteurs choisir pour dimensionner le stockage ?
5. Pourquoi le cloud n'est-il pas toujours adapté au chemin d'exécution ?

> **À retenir**
> Une plateforme de trading est un **système de flux et de contrats** : market data périssable, ordres idempotents, risk avant envoi, traces et réconciliation. Dimensionnez avec des pics, mesurez des distributions et gardez une marge.
<!-- DETAIL:FIN -->
