# Avant-propos — mode d'emploi

Ce cours s'adresse aux ingénieurs qui construisent ou exploitent une infrastructure de trading : market data, passerelles d'ordres, stockage de ticks, supervision et sécurité. Il relie les **protocoles** (FIX, SBE, ITCH, OUCH), les **flux** (multicast, order books), les **contrôles** (risk, conformité), le **stockage** (Parquet, Kafka) et l'**exploitation** (latence, incidents, runbook). L'objectif n'est pas de réimplémenter un matching engine, mais de comprendre les contrats, les points de rupture et les décisions d'architecture qui rendent une plateforme fiable et défendable.

Le fil rouge est une plateforme de trading multi-venues : ingestion de market data, reconstruction de carnets, passerelle d'ordres FIX, contrôles pré-trade, journal d'audit, stockage de ticks et supervision. Chaque module ajoute une couche : panorama, protocoles, market data, ordres et risk, stockage, temps et latence, déploiement, résilience et conformité, sécurité, puis projet final. Les exemples Python 3.10 sont exécutables avec des données synthétiques ; les connexions réelles à un exchange, à Kafka ou à un broker ne sont jamais exécutées dans le support.

> **Avertissement**
> Les systèmes de trading manipulent de l'argent, des ordres et des données réglementées. Les exemples sont pédagogiques et ne constituent ni un conseil d'investissement ni une implémentation certifiée. Ne testez jamais une passerelle, un contrôle de risque ou un changement de protocole sur une connexion de production sans environnement de recette, limites, kill switch et procédure de rollback.

**Durée** : environ 40 heures, TP inclus, plus 2 heures d'examen blanc. **Niveau** : intermédiaire à avancé. **Prérequis** : Linux, réseau TCP/IP, Python, notions de finance de marché et de données.

## Parcours et travaux pratiques

| Module | Contenu | TP / atelier |
|---|---|---|
| **1 — Panorama du trading et de l'infrastructure** | Venues, acteurs, cycle de vie d'un ordre, market data, colocation, latence, réglementation | TP 1 : modèle de flux et budget |
| **2 — FIX, FIXT, SBE, ITCH, OUCH** | Sessions FIX, tags, heartbeats, séquences, encodage binaire, messages de marché | TP 2 : parseur FIX et contrôle |
| **3 — Market data, multicast et carnets** | Snapshots, incréments, séquences, gaps, reconstruction, best bid/ask, profondeur | TP 3 : reconstruction de carnet |
| **4 — Order entry, gateways et risk** | Nouvel ordre, amendement, annulation, idempotence, limites, pré-trade, kill switch | TP 4 : contrôles pré-trade |
| **5 — Stockage et traitement des ticks** | Schémas, Parquet, partitions, Kafka, rejeu, qualité, VWAP, agrégats | TP 5 : ticks Parquet et VWAP |
| **6 — Temps et latence de bout en bout** | Horodatage, ingestion, décision, sortie, percentiles, mesure, biais | TP 6 : latence tick-to-trade |
| **7 — Déploiement et exploitation** | Environnements, configuration, secrets, déploiement, supervision, capacité | Atelier : plan de déploiement |
| **8 — Résilience, incident et conformité** | Panne, reconnexion, gaps, réconciliation, audit, rétention, réglementation | Atelier : incident et preuves |
| **9 — Sécurité des systèmes de trading** | Identités, sessions, secrets, segmentation, menaces, kill switch, revue | Atelier : audit sécurité |
| **10 — Projet réel** | Plateforme market data et passerelle d'ordres, acceptance, runbook, rollback | Atelier final |

Les corrigés des TP, ateliers et de l'examen sont en **annexe E**. Les annexes comprennent un glossaire (A), des checklists et modèles (B), une bibliographie (C) et un aide-mémoire des messages et commandes (D).

## Les principes directeurs

1. **Un ordre est un contrat.** Chaque message a une sémantique, un identifiant, un état et une trace. L'idempotence et la réconciliation ne sont pas optionnelles.
2. **La donnée de marché est périssable.** Un prix tardif peut être plus dangereux qu'une absence de prix ; la fraîcheur et la séquence font partie de la donnée.
3. **La latence se mesure de bout en bout.** Séparez ingestion, décision, risque, sortie et acquittement, avec des horloges cohérentes.
4. **Le risk est un chemin, pas un formulaire.** Les limites doivent être appliquées avant l'envoi, avec un kill switch testé et une trace auditable.
5. **La perte et le désordre sont normaux.** Séquences, gaps, snapshots, rejeu et idempotence doivent être conçus dès le départ.
6. **Le stockage doit être rejouable.** Un tick stocké sans schéma, sans version et sans horodatage est difficile à défendre.
7. **La conformité se prouve.** Journaux, rétention, horodatage, contrôle d'accès et procédures doivent résister à un audit.
8. **La sécurité protège l'argent et la réputation.** Une session compromise peut envoyer des ordres ; le moindre privilège et la surveillance sont essentiels.
9. **L'exploitation fait partie du produit.** Runbook, basculement, supervision et rollback sont livrés avec le code.
10. **Mesurez, puis décidez.** Un benchmark sans charge, sans horloge et sans distribution n'est pas une preuve.

À la fin du cours, vous devez être capable de décrire un flux de market data, parser et contrôler des messages FIX, reconstruire un carnet, appliquer des contrôles pré-trade, stocker et rejouer des ticks, mesurer une latence tick-to-trade, préparer un déploiement et répondre à un incident avec des preuves.

# Module 1 — Panorama du trading et de l'infrastructure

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

> **En production / hedge fund** — Un desk distingue toujours le chemin **market data** (souvent multicast, un émetteur pour plusieurs abonnés) du chemin **order entry** (sessions point à point, authentifiées et séquencées). Les deux ont des budgets de latence et des modes de panne séparés. La colocation n'a de sens que si le budget complet (venue, réseau, décision, risque, sortie) est mesuré ; un maillon lent annule le gain des autres.
>
> **Erreur de débutant** — Confondre latence et débit, comparer un tick-to-trade avec un round-trip, ou croire qu'un carnet peut être utilisé alors qu'il vient de recevoir un gap de séquence. Un prix « valide » mais vieux de plusieurs centaines de millisecondes peut être plus dangereux qu'une absence de prix.
>
> **À savoir expliquer** — Le cycle de vie d'un ordre de bout en bout, la différence entre snapshot et incrément, pourquoi on représente les prix en entiers de ticks, et comment la microstructure (spread, liquidité, slippage) influence la conception technique. Expliquez aussi pourquoi market data et ordres ne suivent pas le même modèle de transport.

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

### Exercice complémentaire — capacité avec réplicas, compression et file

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
queue_delay_ms = 1_000 / (service_pps - total_peak_pps)
print(f"peak_pps_total={total_peak_pps:,} service_pps_cible={service_pps:,.0f}")
print(f"attente_file_moyenne_ms={queue_delay_ms:.3f}")
```

**Lecture** : avec un facteur de pic de 4, le débit de pointe atteint `540 000` messages/s et le stockage quotidien est divisé par environ 6 après réplication/compression. La file `1 / (μ - λ)` explose quand la marge de service se réduit : dimensionnez les consommateurs et le replay, pas une promesse de latence.

## 1.2 TP 1 — Modèle de flux et budget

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

# Module 2 — FIX, FIXT, SBE, ITCH et OUCH

> **Objectifs**
>
> - Lire et produire des messages FIX/FIXT en comprenant les sessions, les séquences et les heartbeats.
> - Distinguer les protocoles texte et binaires, et choisir un encodage selon la latence et le contrat.
> - Reconnaître les messages de market data et d'ordre (ITCH/OUCH, SBE) et leurs champs critiques.
> - Réaliser le TP 2 : construire, parser et valider un message FIX synthétique.

**Durée** : 4 h · **Prérequis** : module 1, réseau, formats de données · **TP associé** : TP 2.

## 2.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : module 1, savoir lire de l'ASCII et de l'hexadécimal, comprendre TCP (flux ordonné) et une session applicative ; l'endianness et les schémas binaires sont expliqués ci-dessous.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| FIX | Protocole texte standard de messages `tag=valeur` pour sessions d'ordres et d'exécution | Format lisible mais coûteux à parser ; chaque tag a une sémantique précise |
| En-tête / queue FIX | `8` BeginString, `9` BodyLength, `35` MsgType en tête ; `10` CheckSum en fin | Un checksum ou une longueur invalide impose le rejet et l'alerte |
| Session FIX | Connexion logique avec Logon, Heartbeat, TestRequest, ResendRequest, Logout | Une session sans contrôle de séquence peut perdre ou dupliquer des ordres |
| Numéro de séquence | Compteur croissant des messages émis et reçus dans chaque sens | Un gap déclenche resend ou reconnexion ; un reset non maîtrisé crée un trou |
| `PossDupFlag` / `OrigSendingTime` | Marque un message rejoué et donne son heure d'origine | Permet de détecter un rejeu tout en acceptant un vrai retransmis |
| FIXT | Extension de FIX pour des marchés/venues spécifiques | Même logique, mais attributs et règles supplémentaires à versionner |
| SBE | Encodage binaire à schéma versionné : champs à offsets fixes, entiers, blocs répétitifs | Très rapide et compact, mais un décalage de schéma produit des valeurs absurdes |
| ITCH | Flux de market data binaire d'une venue : ajouts, suppressions, exécutions, statuts | Conçu pour le haut débit ; chaque message a un type et une longueur connus |
| OUCH | Protocole binaire d'order entry d'une venue : envoi, amendement, annulation | Latence minimale, mais identifiants et états d'ordre à gérer strictement |
| Endianness | Ordre des octets d'un entier (big/little endian) | Lire un entier dans le mauvais sens donne un prix ou une quantité faux |
| Schéma versionné | Description explicite des champs, types, offsets et longueurs | Sans version, un déploiement peut casser silencieusement le décodage |
| Multicast | Diffusion d'un flux à plusieurs abonnés via un arbre réseau | Adapté au market data ; la perte et la récupération deviennent applicatives |

### Schéma : session FIX et message binaire

```text
session FIX (TCP)                         message SBE / ITCH (binaire)
  Logon 8=... 35=A 34=1 ...                 +--------+--------+---------+
  <---------------- Heartbeat 35=0          | type   | seq    | champs  |
  Heartbeat 35=0 -------------->            +--------+--------+---------+
  <---------------- TestRequest 35=1        | offset fixe selon schéma |
  <---------------- ResendRequest 35=2      +--------+--------+---------+
  <---- rejeu avec PossDupFlag=Y (43=Y)      longueur et endianness connues
  Logout 35=5 <---------------->            (toute ambiguity = rejet/alerte)
```

> **En production / hedge fund** — Les passerelles FIX conservent les numéros de séquence et l'état des ordres dans un stockage durable avant d'envoyer un accusé. Les messages rejoués sont acceptés uniquement selon la politique de session, et les rejets sont tracés avec le tag fautif. Pour SBE/ITCH/OUCH, le schéma est épinglé par version et le décodeur est testé avec des messages tronqués, invalides et de mauvaise endianness avant chaque mise à jour.
>
> **Erreur de débutant** — Parser FIX avec `split('|')` sans vérifier `BodyLength`/checksum, ignorer un gap de séquence, ou réutiliser un schéma SBE plus récent que le flux. En binaire, un décalage d'un octet ne plante pas toujours : il fabrique un prix ou une quantité plausible mais faux.
>
> **À savoir expliquer** — La différence entre FIX (texte, sessions) et SBE/ITCH/OUCH (binaire, schéma), le rôle de `ClOrdID`/`OrderID`, pourquoi un `ResendRequest` et `PossDupFlag` existent, et pourquoi le contrôle de séquence est une protection contre la perte et le rejeu. Expliquez aussi pourquoi ITCH sert le market data et OUCH l'order entry.

**FIX** est un protocole texte standardisé pour les sessions d'ordres et d'exécution. Chaque message est une suite de champs `tag=valeur` séparés par SOH (ou `|` dans les exemples), avec un en-tête (`8` BeginString, `9` BodyLength, `35` MsgType), un corps et une queue (`10` CheckSum). Les tags portent la sémantique : `11` ClOrdID, `55` Symbol, `54` Side, `38` OrderQty, `40` OrdType, `44` Price, `150` ExecType, `39` OrdStatus. Un message mal formé, un checksum faux ou une séquence inattendue doit être rejeté et tracé.

Une **session FIX** gère l'ouverture (`Logon`), les heartbeats (`0`), les test requests (`1`), les resets de séquence (`4`) et la déconnexion (`5`). Les numéros de séquence entrants et sortants doivent être strictement contrôlés ; un gap déclenche une demande de resend ou une reconnexion selon la politique. Les heartbeats détectent une connexion morte, mais un heartbeat trop agressif consomme du réseau et du CPU. Les `PossDupFlag` et `OrigSendingTime` permettent de gérer les rejeux.

**FIXT** ajoute des extensions et des profils pour des marchés spécifiques. **SBE** (*Simple Binary Encoding*) encode les messages en binaire avec un schéma versionné : champs à offset fixe, longueurs, enums et blocs répétitifs. Il réduit la taille et le coût de parsing, mais impose une gestion stricte du schéma, de l'endianness et des versions. Un décalage de schéma peut produire des valeurs absurdes sans erreur explicite.

**ITCH** est un protocole de market data souvent binaire, avec des messages d'ajout, modification, annulation, exécution et statut. **OUCH** est un protocole d'ordre binaire. Les deux utilisent des identifiants et des séquences ; la perte d'un message doit être détectée et corrigée par snapshot ou replay. Les messages de marché sont généralement diffusés en multicast, tandis que les ordres passent par des sessions dédiées.

Le choix d'encodage dépend du contrat et du profil : FIX est lisible, interopérable et riche, mais plus coûteux à parser ; SBE/ITCH/OUCH sont compacts et rapides, mais moins lisibles et plus sensibles au schéma. Beaucoup de plateformes utilisent FIX pour le contrôle et le post-trade, et un binaire pour le chemin critique.

### Anatomie d'un message FIX : en-tête, corps et queue

Un message FIX se lit de gauche à droite, mais sa validité se vérifie par couches. L'**en-tête standard** contient `8` (BeginString, version du protocole, toujours en premier), `9` (BodyLength, longueur en octets du message depuis le tag `35` jusqu'au délimiteur précédant `10`), `35` (MsgType, type de message), `49` (SenderCompID), `56` (TargetCompID), `34` (MsgSeqNum), `52` (SendingTime) et éventuellement `43` (PossDupFlag), `97` (PossResend), `122` (OrigSendingTime). Le **corps** dépend du MsgType : par exemple `11` ClOrdID, `55` Symbol, `54` Side, `38` OrderQty, `40` OrdType, `44` Price, `59` TimeInForce, `60` TransactTime, `21` HandlInst, `15` Currency, `207` SecurityExchange. La **queue** contient `10` CheckSum, sur trois chiffres, toujours en dernier.

| Tag | Nom | Rôle | Piège fréquent |
| --- | --- | --- | --- |
| 8 | BeginString | Version FIX | Mauvais début de message, rejet immédiat |
| 9 | BodyLength | Longueur du corps en octets | Calculé sur des caractères au lieu d'octets |
| 35 | MsgType | Type de message | Valeur inconnue, traitement générique dangereux |
| 49 / 56 | SenderCompID / TargetCompID | Identités de session | Inversion des CompID, boucle de logon |
| 34 | MsgSeqNum | Séquence du message | Reset sauvage, doublons non détectés |
| 52 | SendingTime | Heure d'envoi | Horloge non synchronisée, décalage |
| 10 | CheckSum | Somme modulo 256 | Séparateur ou champ modifié après calcul |
| 11 | ClOrdID | Identifiant client de l'ordre | Non unique, réutilisé après retry |
| 17 | ExecID | Identifiant d'exécution | Non persisté, réconciliation impossible |
| 37 | OrderID | Identifiant venue de l'ordre | Écrasé lors d'un replace mal géré |
| 150 / 39 | ExecType / OrdStatus | Type d'exécution / statut ordre | Confondre les deux lors du parsing |

Le **BodyLength** et le **CheckSum** ont des périmètres différents : `BodyLength` couvre le corps `35` à la fin du corps (hors `8`, `9` et `10`), tandis que le checksum couvre tout le message jusqu'au délimiteur SOH précédant `10`. Un `BodyLength` faux peut faire lire au parseur un message tronqué ou fusionner deux messages dans un flux TCP ; un checksum faux signale une corruption ou un mauvais calcul, mais ne protège pas contre un attaquant qui recalcule le checksum. Le checksum est un contrôle d'intégrité, pas un mécanisme d'authentification.

Le séparateur réel est le caractère SOH (octet 0x01), pas le caractère `|`. Les exemples pédagogiques remplacent SOH par `|` pour la lisibilité ; les implémentations de production doivent gérer exactement l'octet et ne jamais supposer un encodage ASCII pur si le dictionnaire autorise UTF-8 ou des champs binaires (par exemple `RawData` tag 96). Le **dictionnaire de données** (DataDictionary) décrit les types, les valeurs autorisées, les champs obligatoires et l'ordre des champs ; il doit être versionné et associé à la version FIX négociée au logon.

### Machine à états d'une session FIX

| État | Événement attendu | Action | État suivant |
| --- | --- | --- | --- |
| Déconnecté | Ouverture TCP | Démarrer timers, initier Logon | Logon envoyé |
| Logon envoyé | Logon accepté | Vérifier HeartBtInt, séquences, NextExpectedMsgSeqNum | Actif |
| Logon envoyé | Logon rejeté / timeout | Journaliser, backoff | Déconnecté |
| Actif | Message applicatif | Valider séquence, traiter, mettre à jour compteurs | Actif |
| Actif | Gap de séquence entrant | Envoyer ResendRequest ou séquence reset selon politique | Récupération |
| Actif | Heartbeat manquant | Envoyer TestRequest | Test en attente |
| Test en attente | Heartbeat reçu | Réinitialiser timer | Actif |
| Test en attente | Timeout | Déconnecter, alerter | Déconnecté |
| Actif | Logout reçu / envoyé | Attendre confirmation, fermer proprement | Déconnecté |
| Récupération | Messages rejoués reçus | Vérifier PossDupFlag, OrigSendingTime, appliquer ou ignorer | Actif |

Une session FIX est **duplex** : chaque côté maintient deux compteurs, `MsgSeqNum` sortant (incrémenté à chaque message émis, y compris Logon, Heartbeat, ResendRequest, Reject) et `MsgSeqNum` entrant attendu. Une désynchronisation peut venir d'un crash avant persistance du compteur, d'un reset non coordonné ou d'un bug de rejeu. La politique doit être **négociée au Logon** (par exemple `141=Y` ResetOnLogon, `789` NextExpectedMsgSeqNum) et documentée dans le contrat de session.

### Séquences, gaps, ResendRequest et PossDupFlag

Quand un message arrive avec `34` supérieur à la séquence attendue, plusieurs options existent :

1. **ResendRequest classique** : envoyer `35=2` avec `7=BeginSeqNo` et `16=EndSeqNo` (0 pour « jusqu'à la fin »), mettre en file les messages hors séquence, puis rejouer dans l'ordre.
2. **NextExpectedMsgSeqNum** : signaler la séquence attendue au Logon (`789`) et laisser le pair renvoyer uniquement ce qui manque.
3. **Reconnexion complète** : si l'écart est trop grand ou si le pair ne supporte pas le resend, couper la session et refaire un Logon avec reset explicite.
4. **SéquenceReset-GapFill** : le pair peut combler un trou de messages administratifs avec `35=4` et `123=Y` ; ne pas confondre avec un `SequenceReset-Reset` (`123=N`) qui force la séquence et peut masquer une perte de messages applicatifs.

Les messages rejoués portent `43=Y` (PossDupFlag) et `122=OrigSendingTime`. Le récepteur doit éviter de **réappliquer** un message déjà traité : il conserve un cache des identifiants applicatifs (ClOrdID, ExecID, OrderID) ou un journal de séquences traitées. Un doublon de `NewOrderSingle` non filtré crée un double ordre ; un doublon d'`ExecutionReport` double la position. Le `PossDupFlag` indique une possibilité de duplication, pas une certitude : la déduplication doit être applicative et persistante, pas seulement en mémoire.

Cas d'échec fréquent : le pair envoie un `ResendRequest` pour une plage incluant des messages de session (Logon, Heartbeat) qui ne doivent pas être rejoués applicativement. Le standard prévoit qu'ils soient remplacés par un `SequenceReset-GapFill`. Si votre implémentation rejoue un Logon ou un Heartbeat comme un message applicatif, vous créez des effets de bord. Autre piège : un `SequenceReset-Reset` reçu avec une séquence inférieure à l'attendue doit déclencher une alerte de sécurité et non un silence.

### Heartbeats, TestRequest et timers

`HeartBtInt` (tag `108`) est négocié au Logon et exprime l'intervalle en secondes entre messages. En pratique, chaque côté envoie un Heartbeat (`35=0`) s'il n'a pas émis d'autre message pendant l'intervalle, et considère la session morte après un multiple de l'intervalle (souvent 1,5 à 2,5 fois) sans réception. Un `TestRequest` (`35=1`, `112=TestReqID`) force le pair à répondre immédiatement par un Heartbeat contenant le même `112`. Le couple TestRequest/Heartbeat permet de distinguer une session silencieuse d'une session morte.

Les timers doivent être monotones (horloge murale pour l'audit, horloge monotone pour les timeouts). Les valeurs trop agressives (par exemple 1 seconde) génèrent du trafic et des faux positifs pendant les pics ; les valeurs trop laxistes retardent la détection de panne et laissent des ordres orphelins. Un heartbeat ne prouve pas que la logique applicative fonctionne : coupez aussi des contrôles de bout en bout (echo applicatif, statut de séquence, fraîcheur des messages) et surveillez le **temps depuis le dernier message utile**, pas seulement depuis le dernier Heartbeat.

### SBE : schémas versionnés et compatibilité

**SBE** (Simple Binary Encoding) décrit les messages dans un schéma XML : type de message, champs avec offsets, types primitifs, longueurs, constantes, enums, blocs répétitifs (groups) et dimensions variables. Le schéma est compilé en code généré ou interprété par un décodeur. Les gains sont réels : pas de parsing texte, tailles réduites, localité mémoire, possibilité de lecture directe par accès à offset fixe.

Les risques sont tout aussi réels :

- **Version de schéma** : un champ ajouté déplace les offsets suivants si le schéma n'a pas prévu d'espace de réserve. Utilisez des blocs versionnés (`sinceVersion`, `blockLength`, `numInGroup`) et des champs d'extension en fin de bloc.
- **Endianness et alignement** : SBE est généralement little-endian avec des types packed ou alignés ; un mauvais alignement ou un buffer non aligné peut ralentir ou produire des valeurs fausses.
- **Longueurs et bornes** : chaque champ à longueur variable (string, array) doit être borné avant lecture ; un acteur malveillant peut annoncer une longueur supérieure au buffer.
- **Valeurs sentinelles** : les types SBE utilisent souvent des valeurs nulles/sentinelles (`nullValue`, `minValue`, `maxValue`) ; les confondre avec des valeurs métier crée des prix ou quantités aberrants.
- **Groupes répétitifs** : la taille d'un groupe doit être validée contre le nombre d'éléments restants ; les compteurs négatifs ou énormes sont des vecteurs de déni de service.

Un déploiement SBE doit embarquer le **hash du schéma** dans le handshake ou dans les métadonnées, vérifier la compatibilité au démarrage, et refuser un message dont la version n'est pas supportée plutôt que de deviner. Les schémas doivent être stockés dans un registre versionné, avec des tests de compatibilité ascendante/descendante et des jeux d'essai golden.

### ITCH et OUCH : types de messages et sémantique

**ITCH** est un flux de market data binaire, généralement diffusé en multicast, organisé par séquence de messages. Les types varient selon la venue (NASDAQ ITCH, Cboe, etc.), mais on retrouve les familles suivantes :

| Famille | Rôle | Champs typiques | Point d'attention |
| --- | --- | --- | --- |
| System Event | Statut de session (ouverture, pause, fermeture) | Type, code d'événement | À traiter avant les messages de carnet |
| Stock Directory / Reference | Référence instrument, tick size, lot, localisation | Symbole, lot, côté | Versionner, rapprocher du référentiel |
| Add Order | Ajout d'un ordre au carnet | OrderReference, side, qty, prix, symbole | Identifiant unique dans la session |
| Add Order (MPID) | Ajout attribué à un participant | MPID, OrderReference | Ne pas confondre avec l'ordre anonyme |
| Order Executed | Exécution partielle/totale | OrderReference, qty exécutée, ExecID | Réduire la quantité au prix d'origine |
| Order Cancel | Annulation de tout ou partie | OrderReference, qty annulée | Vérifier la quantité restante |
| Order Delete | Suppression du carnet | OrderReference | Peut arriver après exécution totale |
| Trade | Trade non lié à un ordre visible | Prix, qty, symbole | Peut représenter un trade hors carnet |
| Cross Trade / NOII | Enchère d'ouverture/clôture | Prix, volume, side | Horaires et règles spécifiques |

**OUCH** est un protocole d'ordre binaire point à point (ou sur session dédiée), avec des messages tels que `Enter Order`, `Cancel Order`, `Modify Order`, `Replace Order`, et des réponses `Accepted`, `Rejected`, `Executed`, `Canceled`, `Pending New`, `Pending Replace`, `Pending Cancel`. Les identifiants `User Order Reference` / `Order Token` sont porteurs de la corrélation avec l'ordre interne. La sémantique de modification (quantité, prix, priorité perdue) et de cancel/replace diffère de FIX ; il faut la tester venue par venue et ne pas supposer qu'un `Modify` conserve la priorité au carnet.

### Parsing défensif et validation

Un parseur binaire ne doit jamais faire confiance aux longueurs ni aux compteurs. La procédure minimale est : vérifier la taille totale du buffer contre l'en-tête, vérifier que chaque offset et chaque longueur tiennent dans le buffer, valider les enums et les bornes métier, puis seulement construire l'objet applicatif. Refusez les messages tronqués, les longueurs nulles inattendues, les groupes répétitifs incohérents et les champs obligatoires absents. Pour les flux partagés, isolez chaque message dans une unité de traitement et journalisez l'empreinte brute en cas de rejet.

Le **parsing FIX** ajoute ses propres pièges : champs répétés (certains tags autorisés plusieurs fois, d'autres non), ordre des champs non significatif sauf pour l'en-tête, valeurs contenant le séparateur (échappement interdit en FIX classique, donc `RawData` binaire doit être encodé ou délimité selon le dictionnaire), tags personnalisés (`TUX` ou plages réservées) mal documentés. Utilisez un parseur qui retourne une erreur typée avec le tag fautif, pas un `IndexError` ou un `KeyError` non maîtrisé.

### Sécurité des sessions et des flux

Une session FIX de production doit être **authentifiée** par combination d'identifiants de session, mot de passe/secret tournant ou certificat TLS mutuel, et **chiffrée** si le réseau n'est pas physiquement isolé (TLS ou tunnel dédié). Les credentials ne doivent jamais apparaître dans les logs, les messages de rejet ou les métriques. Le **principe du moindre privilège** s'applique aux CompID : une session de market data ne doit pas pouvoir envoyer d'ordres ; une session de compensation ne doit pas pouvoir annuler des ordres.

Les protections réseau incluent : filtrage par adresse source, rate limiting par session, inspection de la taille des messages, détection de réutilisation de séquence, certificats révoqués, rotation des secrets et séparation des environnements (UAT, production, rejeu). Un flux multicast non authentifié peut être injecté ou empoisonné si l'accès au réseau n'est pas contrôlé : utilisez une segmentation VLAN/VRF, de l'IGMP snooping, voire des signatures ou des filtres si la venue les propose. Journalisez les connexions, les échecs de logon et les resets de séquence dans un système d'alerte.

### Tests d'interopérabilité et certification

Un adaptateur FIX/SBE/ITCH/OUCH ne se valide pas sur un seul message heureux. Construisez une **matrice de tests d'interopérabilité** :

- Logon nominal, mauvais mot de passe, CompID inversés, version refusée, HeartBtInt invalide, ResetOnLogon.
- Gap simple, gap multiple, resend pendant le trafic, doublons avec `PossDupFlag`, `SequenceReset-GapFill`, `SequenceReset-Reset`, message hors séquence.
- Heartbeat manquant, TestRequest sans réponse, coupure TCP brutale, demi-fermeture, reconnexion avec séquence non resynchronisée.
- Ordres : New, Replace (prix, quantité, rejet), Cancel, Cancel/Replace en course avec un fill, rejet de prix hors tick, rejet de quantité, rejet de session fermée.
- Market data : add/modify/delete, exécution partielle suivie d'une suppression, gap, snapshot + incréments, redémarrage pendant le snapshot.
- SBE : schéma ancien/nouveau, champ d'extension absent, longueur variable maximale, groupe vide, valeur sentinelle, endianness.
- Fuzzing : messages tronqués, longueurs négatives ou énormes, tags inconnus, valeurs non numériques, checksum faux.

Chaque test doit avoir une **oracle** : état attendu, sortie attendue, code de rejet attendu et trace attendue. Automatisez-les dans la CI et exécutez-les contre un banc de test de la venue ou un simulateur conforme au dictionnaire. Un adaptateur qui n'a jamais vu de gap ni de doublon en test ne les gérera pas en production.

## 2.1 Sécurité et contrôle des messages

Ne faites jamais confiance à un message externe : validez la longueur, les champs obligatoires, les types, les enums, les plages de prix et de quantité, et la cohérence des identifiants. Rejetez les messages trop grands, les tags inconnus critiques, les séquences dupliquées et les timestamps aberrants. Journalisez le message brut (ou une empreinte) et la décision de validation, avec une rétention conforme.

Une session FIX doit être authentifiée et, si le réseau n'est pas dédié, chiffrée. Les credentials ne doivent pas être dans le code ou les logs. Un **kill switch** doit pouvoir annuler les ordres ouverts et bloquer les nouveaux envois, indépendamment du composant défaillant.

### Modèle de menace et contre-mesures

Les menaces sur une passerelle de messages sont à la fois **externes** et **internes**. Côté externe : injection de faux messages sur un flux multicast mal isolé, rejeu de séquences, épuisement de ressources par messages énormes ou groupes répétitifs, exploitation d'un parseur non borné, vol de credentials, attaque par déni de service sur le Logon. Côté interne : bug de sérialisation, configuration erronée d'un CompID, schéma SBE déployé sur un seul côté, journalisation de secrets, absence de contrôle d'accès sur le replay.

Les contre-mesures sont surtout **structurelles** : segmentation réseau, authentification mutuelle, validation bornée avant allocation, quotas par session, séparation des rôles, rotation des secrets, journal immuable et revue des schémas. Un contrôle de sanity sur les prix, quantités et horodatages complète la validation syntaxique : un message syntaxiquement valide mais économiquement absurde (prix à 0, quantité à 10^9, timestamp dans le futur) doit être rejeté ou quarantiné, avec un motif exploitable par le support. Ne stockez pas de données sensibles inutilement : tronquez ou hash ez les identifiants de compte dans les logs lorsque ce n'est pas nécessaire à l'audit, et chiffrez les journaux contenant des données client.

## 2.2 TP 2 — Construire et parser un message FIX

**Objectif** : générer un `NewOrderSingle` synthétique, calculer le checksum, le parser et vérifier les champs critiques.

```python
from __future__ import annotations


fields = [
    "35=D",
    "49=CLIENT",
    "56=VENUE",
    "34=1",
    "52=20261224-10:00:00.000",
    "11=ORD-0001",
    "55=AAPL",
    "54=1",
    "38=100",
    "40=2",
    "44=150.25",
]
body = "|".join(fields)
prefix = f"8=FIX.4.4|9={len(body)}|"
checksum = sum((prefix + body + "|").encode("ascii")) % 256
message = f"{prefix}{body}|10={checksum:03d}"


def parse_fix(raw: str) -> dict[str, str]:
    parsed: dict[str, str] = {}
    for part in raw.split("|"):
        if "=" not in part:
            raise ValueError(f"champ invalide: {part!r}")
        tag, value = part.split("=", 1)
        parsed[tag] = value
    return parsed


parsed = parse_fix(message)
required = {"8", "9", "35", "11", "55", "54", "38", "44", "10"}
missing = required - parsed.keys()
valid_checksum = parsed["10"] == f"{checksum:03d}"
print(f"type={parsed['35']} id={parsed['11']} symbole={parsed['55']}")
print(f"side={parsed['54']} qty={parsed['38']} prix={parsed['44']}")
print(f"checksum={parsed['10']} valide={valid_checksum} manquants={sorted(missing)}")
print(f"statut={'OK' if not missing and valid_checksum else 'REJET'}")
```

**Travail demandé** :

1. Pourquoi le `BodyLength` et le checksum sont-ils calculés sur des portions différentes du message ? Quel risque si l'un est faux ?
2. Ajoutez un champ `59=1` (TimeInForce) et vérifiez que le checksum change. Pourquoi un simple ajout de champ peut-il casser un parser naïf ?
3. Un message arrive avec `34=5` alors que la séquence attendue est `34=4`. Quelles actions et quels logs ?
4. Comparez FIX et SBE pour un flux de 500 000 messages/s : taille, CPU, lisibilité, schéma, diagnostic.
5. Quels champs devez-vous journaliser pour reconstituer un ordre après incident, sans stocker de données sensibles inutiles ?

**Résultat attendu** : `type=D id=ORD-0001 symbole=AAPL`, `side=1 qty=100 prix=150.25`, `checksum` valide, `manquants=[]`, `statut=OK`. La valeur exacte du checksum dépend de l'encodage et du séparateur ; vérifiez toujours avec le message complet.

### Complément — séquenceur de session et gestion des gaps

```python
from __future__ import annotations

expected = 1
processed: list[int] = []
buffer: dict[int, int] = {}
events: list[str] = []


def receive(seq: int) -> None:
    global expected
    if seq < expected or seq in buffer:
        events.append(f"seq={seq} doublon_ignore")
        return
    if seq > expected:
        buffer[seq] = seq
        events.append(f"seq={seq} hors_ordre_gap_attendu={expected}")
        return
    processed.append(seq)
    events.append(f"seq={seq} applique")
    expected += 1
    while expected in buffer:
        buffer.pop(expected)
        processed.append(expected)
        events.append(f"seq={expected} buffer_applique")
        expected += 1


for incoming in [1, 2, 3, 5, 6, 5, 7, 4]:
    receive(incoming)
print("\n".join(events))
print(f"expected={expected} processed={processed} buffer_restant={sorted(buffer)}")
```

**Lecture** : à la réception de `seq=5` alors que `expected=4`, le message est mis en quarantaine et un `ResendRequest(4, 4)` serait émis ; les messages `6` et `7` suivants restent bufférisés sans être appliqués. Le doublon `5` est ignoré. Quand `4` arrive, le tampon est vidé dans l'ordre. En production, le tampon doit être borné (taille et durée) : un trou non comblé doit mener à une reconnexion ou à un snapshot plutôt qu'à une croissance mémoire non bornée.

### Lecture pas à pas du TP 2 et des messages binaires

| Étape / contrôle | Ce qu'il fait | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| Découpage des champs | Sépare les `tag=valeur` et repère l'en-tête et la queue | `type=D`, `id=ORD-0001`, `symbole=AAPL` | Un séparateur ou un champ vide mal géré décale tous les tags |
| Champs obligatoires | Vérifie la présence de `8`, `9`, `35`, `10` et des tags métier | `manquants=[]`, `statut=OK` | Un message sans `BodyLength` ou `CheckSum` ne doit jamais être accepté |
| Longueur et checksum | Recalcule la longueur du corps et la somme de contrôle | Checksum valide pour le message fourni | La valeur exacte dépend du séparateur et de l'encodage : testez le message complet |
| Décodage métier | Convertit `Side=1`, `OrderQty=100`, `Price=150.25` | `side=1 qty=100 prix=150.25` | Un prix en flottant ou des unités différentes (cents vs unités) fausse le contrôle |
| Session et séquence | Vérifie le numéro attendu, détecte gap, doublon ou rejeu | Comportement ResendRequest/PossDup conforme à la politique | Un `PossDupFlag=Y` ne signifie pas « ordre à exécuter deux fois » |
| Schéma SBE/ITCH | Lit les champs à offsets fixes selon la version et l'endianness | Champs cohérents avec le type de message | Un schéma décalé ou un mauvais endianness produit des valeurs plausibles mais fausses |
| Validation finale | Rejette ou accepte le message et trace le motif | `statut=OK` pour le message de test | Ne pas journaliser le message brut en cas de rejet rend le diagnostic impossible |

Pour le TP 2, ajoutez un test avec un checksum faux, un champ manquant et un numéro de séquence inattendu. Pour ITCH/OUCH et SBE, testez aussi un message tronqué et un message d'une version de schéma différente : le décodeur doit échouer explicitement, jamais fabriquer un prix ou une quantité.

### Dépannage

- **Checksum faux** : séparateur, encodage, champs ajoutés ou longueur incorrecte.
- **Session qui boucle** : séquence, heartbeats, logon ou credentials ; inspectez les deux côtés et les logs bruts.
- **Champ illisible** : tag inconnu, valeur vide, mauvais type ou schéma SBE incompatible.

## 2.3 Quiz

1. Quels champs composent l'en-tête et la queue FIX ?
2. À quoi servent les heartbeats et les test requests ?
3. Pourquoi les numéros de séquence sont-ils critiques ?
4. Quel est l'intérêt de SBE, et quel risque introduit-il ?
5. Pourquoi faut-il valider un message avant de l'utiliser ?

> **À retenir**
> Un message de trading est un **contrat versionné** : champs obligatoires, séquence, checksum, schéma et validation. Le format binaire réduit le coût mais augmente l'exigence de discipline sur les schémas et les versions.

# Module 3 — Market data, multicast et carnets d'ordres

> **Objectifs**
>
> - Comprendre les flux de market data : snapshots, incréments, trades, statuts et données de référence.
> - Gérer les séquences, les gaps, le désordre et la récupération par snapshot ou replay.
> - Reconstruire un carnet d'ordres à partir d'événements et calculer les meilleures limites.
> - Réaliser le TP 3 : reconstruire un carnet et détecter un gap.

**Durée** : 4 h 30 · **Prérequis** : modules 1 et 2 · **TP associé** : TP 3.

## 3.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 1 et 2, savoir ce qu'est une séquence, un paquet UDP/TCP et une structure de dictionnaire ; les notions de snapshot, carnet et conflation sont introduites ici.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Snapshot | Photo complète du carnet à un instant et à une séquence donnés | Point de départ pour reconstruire un état cohérent après gap ou démarrage |
| Incrément | Message décrivant un changement : ajout, modification, suppression, trade | Appliqué dans l'ordre exact, il maintient le carnet à jour |
| Numéro de séquence | Compteur croissant des messages d'un flux | Permet de détecter un gap, un doublon ou un désordre |
| Gap de séquence | Saut dans les numéros attendus | Le carnet devient incomplet : ne pas décider sur cet état |
| Replay | Rediffusion d'un flux ou d'un historique pour reconstruire l'état | Sert à récupérer après incident et à tester la logique de manière déterministe |
| Multicast / IGMP / PIM | Diffusion à plusieurs abonnés / adhésion d'un hôte / construction de l'arbre | Le market data est souvent multicast : perte et adhésion deviennent critiques |
| MBP / MBO | Carnet par niveaux de prix agrégés / par ordres individuels | MBO donne plus de détail et de volume ; MBP agrège la profondeur |
| Conflation | Fusion de plusieurs mises à jour en un seul message agrégé | Réduit le débit mais peut masquer des états intermédiaires |
| Fraîcheur | Âge d'une donnée par rapport à maintenant ou au moment de la décision | Un carnet exact mais trop vieux n'est pas actionnable |
| Carnet croisé | Best bid supérieur ou égal au best ask | Signale un état incohérent, un gap ou une erreur de traitement |
| Arbitrage de sources | Choix/validation entre plusieurs flux (A/B) du même marché | Permet de détecter une source dégradée sans basculer aveuglément |
| Recovery | Procédure de récupération : snapshot + incréments ou replay | Une recovery mal bornée peut bloquer le flux pendant une rafale |

### Schéma : snapshot, incréments et gap

```text
flux :  snapshot(seq=100) -- inc(101) -- inc(102) -- [103 manquant] -- inc(104)
                                    |                    |
                                    v                    v
carnet :  état valide              état valide      GAP détecté
                                                      |
                                      +---------------+----------------+
                                      |                                |
                              bufferiser/demander un snapshot     marquer INCOMPLET
                              puis appliquer >= 104              (interdire la décision)
```

> **En production / hedge fund** — Un moteur de carnet valide le flux avant d'appliquer chaque incrément : numéro attendu, version de schéma, prix en entiers, quantités positives, cohérence croisée. En cas de gap, il peut basculer sur une source B, demander un snapshot, ou marquer le symbole comme non tradable. Les snapshots et incréments sont journalisés avec leur séquence pour permettre un rejeu exact et une analyse post-incident.
>
> **Erreur de débutant** — Appliquer les messages dès qu'ils arrivent même si la séquence a sauté, utiliser des flottants pour les prix, ou reconstruire le carnet uniquement à partir d'incréments sans snapshot initial. On obtient un carnetqui « a l'air » normal mais dont le meilleur prix est faux.
>
> **À savoir expliquer** — Pourquoi snapshot et incréments vont ensemble, comment on détecte et récupère un gap, la différence entre MBP et MBO, l'effet de la conflation, et pourquoi un carnet croisé ou périmé doit bloquer la décision. Expliquez aussi le compromis multicast (scalabilité, perte) vs TCP (fiabilité, sessions).

Le **market data** décrit l'état du marché : meilleures limites (best bid/ask), profondeur, trades, volumes, statuts de session, indices et données de référence. Les venues diffusent souvent un **snapshot** initial puis des **incréments** numérotés. L'abonné doit appliquer les incréments dans l'ordre, détecter les gaps et récupérer un snapshot si nécessaire. Un carnet reconstruit à partir d'un flux incomplet est un carnet faux, même si les messages reçus sont valides.

Le **multicast** permet à un émetteur de servir de nombreux abonnés via un arbre de distribution. Il réduit la charge de l'émetteur mais complique la perte, la sécurité et l'observabilité. Les abonnés doivent gérer l'adhésion (IGMP/PIM), les gaps de séquence, la récupération et parfois l'arbitrage entre plusieurs sources. Le **TCP** simplifie la fiabilité et l'ordre, mais ajoute des sessions et de la latence ; le choix dépend de la venue et du contrat.

Le **carnet d'ordres** contient des niveaux de prix avec des quantités. Les messages peuvent être des ajouts, modifications, suppressions, exécutions ou trades. Les prix doivent être représentés de façon exacte (entiers en ticks ou décimales), pas en flottants approximatifs. Les quantités et les identifiants doivent être validés. Un carnet peut être **conflated** (agrégé) ou **full depth** ; le niveau de détail dépend de l'usage.

### Canaux, protocoles et types de flux

Un flux de market data de production n'est pas un tuyau unique : il combine plusieurs **canaux** avec des sémantiques et des cadences différentes.

| Canal | Contenu | Cadence | Ordre / séquence | Usage critique |
| --- | --- | --- | --- | --- |
| Snapshot initial | État complet du carnet, des statuts, des références | À la demande ou périodique | Numéro de séquence associé | Amorçage et récupération |
| Incréments L2 | Meilleures limites, niveaux agrégés | Événementiel | Séquence par canal | Top-of-book, profondeur agrégée |
| Incréments MBO | Ajout/modification/suppression d'ordre individuel | Événementiel | Séquence par canal | Reconstruction niveau ordre, files |
| Trades et exécutions | Prix, quantité, side agresseur, identifiants | Événementiel | Séquence ou horodatage | VWAP, TCA, marquage |
| Statuts de session | Ouverture, pause, reprise, clôture, halt | Rare | Séquence | Décision d'envoi, gestion des ordres |
| Données de référence | Symbole, tick size, lot, devise, calendrier | Journalière / à chaud | Version | Validation des ordres et calculs |
| Indices et synthétiques | Indices, VWAP, cours de référence | Périodique | Horodatage | Benchmarks, dérivés |
| News / événements | Annonces, suspensions, corporate actions | Ad hoc | Horodatage | Contexte, risque |

Les protocoles varient : **FIX** pour les snapshots ou les flux lents, **SBE** pour les flux binaires à schéma, **ITCH** ou protocoles propriétaires pour le multicast, **WebSocket/HTTP** pour la distribution externe ou les outils. Le choix n'est pas seulement technique : il dépend des **droits de redistribution**, du **contrat de niveau de service**, de la **capacité de rejeu** et de l'**observabilité**. Un flux WebSocket pratique pour un dashboard n'est pas adapté au chemin de décision d'une stratégie latence-sensible.

### Snapshots et incréments : mécanique de synchronisation

La reconstruction correcte d'un carnet à partir d'un snapshot et d'incréments suit une procédure précise :

1. **Souscrire aux incréments** (ou les bufferiser localement) avant de demander le snapshot, sinon des messages entre la photo et l'abonnement sont perdus.
2. **Recevoir le snapshot** avec son numéro de séquence `S_snap` (ou son timestamp/offset de journal) et l'état des statuts.
3. **Bufferiser** tous les incréments reçus pendant le transfert, puis **écarter** ceux dont la séquence est antérieure ou égale à `S_snap` (déjà inclus dans le snapshot) et appliquer strictement ceux de `S_snap+1` à la suite.
4. **Détecter un trou** entre `S_snap` et le premier incrément bufferisé : si le snapshot ne couvre pas la séquence attendue, il est **périmé** ou le flux a un gap ; recommencer ou demander un nouveau snapshot.
5. **Valider** l'état obtenu : spread non croisé, quantités positives, niveaux cohérents, nombre d'ordres attendu, checksum si fourni.
6. **Basculer atomiquement** le carnet reconstruit vers les consommateurs, sans exposer un état intermédiaire.

Les pièges sont nombreux : un snapshot **partiellement appliqué** exposé aux stratégies, un snapshot plus ancien que le premier incrément, un incrément appliqué deux fois après bascule, ou un changement de session qui invalide les séquences. Le snapshot doit être **versionné** et **immutable** pendant la reconstruction ; toute mise à jour pendant ce temps va dans un journal ou un buffer. Si le snapshot est demandé via un canal différent (TCP) de celui des incréments (multicast), leurs horloges et séquences peuvent diverger : documentez le mécanisme de synchronisation fourni par la venue et testez la fenêtre de recouvrement.

Le **snapshot de secours** (snapshot plus ancien + replay de journal) est souvent plus rapide et plus fiable qu'un snapshot à chaud en pleine rafale. Conservez un journal local des incréments avec leurs séquences, et sachez jusqu'où vous pouvez rejouer. Un snapshot sans numérotation exploitable est difficile à valider : préférez les venues qui fournissent une séquence de référence ou un identifiant de vue.

### Multicast : adhésion, arbre et pertes

Le **multicast IP** diffuse un paquet d'une source vers un groupe d'abonnés. Au niveau réseau, l'adhésion se fait par **IGMP** côté hôte (ou MLD en IPv6) et par **PIM** (PIM-SM, PIM-SSM, bidirectionnel) dans le réseau. L'arbre de distribution duplique les paquets seulement aux branches où des récepteurs se sont inscrits. Ce modèle optimise la bande passante de l'émetteur mais introduit des points d'échec et des comportements spécifiques :

- **Perte de paquets** : UDP ne retransmet pas. Une perte crée un gap de séquence, parfois plusieurs messages perdus dans le même paquet ou dans une rafale.
- **Désordre** : plusieurs chemins, réplication ou équilibrage peuvent livrer les paquets hors ordre ; le récepteur doit bufferiser par séquence.
- **Duplication** : un même paquet peut arriver deux fois (redondance réseau, retransmission applicative) ; il faut dédupliquer.
- **Filtrage et fan-out** : un abonné qui rejoint le groupe trop tard ne reçoit pas l'historique ; il doit obtenir un snapshot.
- **MTU et fragmentation** : des messages plus grands que la MTU sont fragmentés au niveau IP ; une perte d'un fragment perd tout le datagramme. Préférez des messages bornés et testez la taille maximale.
- **Buffer socket et ring NIC** : un consommateur trop lent fait déborder le buffer noyau ou le ring ; les paquets sont silencieusement perdus. Surveillez les compteurs de drops et adaptez la taille des buffers, le nombre de queues et l'affinité CPU.

Pour l'**observabilité**, instrumentez : compteurs de paquets par flux, gaps par séquence, drops NIC/socket, latence de réception, débit par canal. Un flux multicast sans métriques de perte est ingérable : vous ne verrez le problème qu'au moment où un carnet sera faux.

### Conflation, agrégation et profondeur

La **conflation** consiste à ne conserver que la dernière valeur d'un symbole ou d'un niveau pendant une fenêtre, au lieu de transmettre chaque mise à jour. Elle réduit la bande passante et la charge CPU, mais introduit une **perte d'information** : les trades intermédiaires, l'ordre des mises à jour et les variations de profondeur disparaissent. Pour un flux de cotation, une conflation par symbole à 10 ms peut suffire à un dashboard ; pour une stratégie de market making ou un calcul de file d'attente, elle est inacceptable.

Il faut distinguer :

- **Top-of-book** : meilleur bid/ask et quantités. Peu coûteux, mais insuffisant pour estimer la liquidité réelle ou l'impact.
- **L2 agrégé** : niveaux de prix avec quantité totale. Compact, adapté au routage et à l'estimation de profondeur ; ne permet pas de savoir combien d'ordres composent un niveau ni leur âge.
- **MBO (market by order)** : chaque ordre individuel avec identifiant, priorité d'arrivée et quantité. Permet de reconstruire la file, de simuler des exécutions et d'étudier la microstructure ; beaucoup plus volumineux et sensible aux gaps.
- **Conflation côté venue ou côté abonné** : si la venue conflate, l'information est perdue avant vous ; si vous conflatez localement, vous maîtrisez la politique mais vous payez le débit d'entrée.

La conflation doit être **déclarée dans le contrat de données** : fenêtre, clé (symbole, niveau), politique en cas de rafale, timestamp conservé (dernier événement ou début de fenêtre), et impact sur les séquences. Ne mélangez jamais des messages conflátés et des messages d'exécution dans un même calcul de VWAP sans documenter la source.

### Algorithmes de carnet et structures de données

Un carnet **L2** peut être représenté par deux dictionnaires `prix -> quantité` (bid et ask), avec un accès au meilleur niveau par tri ou par structure ordonnée. Les opérations sont : insertion/mise à jour d'un niveau, suppression, lecture du meilleur, itération des `k` meilleurs niveaux, calcul de volume cumulé. En Python, un dictionnaire donne O(1) pour l'accès mais le meilleur niveau exige un tri O(n log n) ou une structure triée ; en C++/Rust, une carte ordonnée, un arbre ou un tas indexé donne O(log n) ou O(1) amorti. Le choix dépend de la latence cible, de la profondeur et du langage.

Un carnet **MBO** ajoute une table `order_id -> (prix, côté, quantité, priorité, timestamp)` et des index par prix. Les événements `add`, `modify`, `delete`, `execute` doivent être appliqués avec validation : un `delete` sur un ordre inconnu, un `execute` supérieur à la quantité restante, un `add` avec un identifiant déjà présent sont des signaux d'incohérence. Pour les files d'attente, il faut préserver l'ordre d'arrivée des ordres au même prix ; un simple agrégat L2 ne le permet pas.

Les erreurs classiques sont : utiliser des flottants pour les prix (arrondis, comparaisons d'égalité), oublier de supprimer un niveau quand la quantité tombe à zéro, appliquer un `modify` comme une suppression/insertion et perdre la priorité, mélanger les unités (centimes vs unités, ticks vs prix), ou copier le carnet pour un consommateur sans isolation (mutation concurrente). Utilisez des **entiers en ticks** ou des décimaux exacts, normalisez les unités à l'ingestion, et documentez la convention de prix.

### Arbitrage de sources et redondance

De nombreuses plateformes reçoivent le même marché par deux sources : un flux **A** et un flux **B** (deux lignes, deux fournisseurs, deux chemins réseau), ou un flux **primaire** et un flux **de secours**. L'arbitrage consiste à choisir la source qui alimente le carnet de décision, à détecter les divergences et à basculer selon une politique explicite.

Une politique robuste combine : **santé** (fraîcheur, gaps, débit, erreurs de parsing), **cohérence** (comparaison des meilleures limites, des séquences, des trades), **hystérésis** (ne pas basculer pour un écart transitoire d'un message), **hystérésis de retour** (attendre une stabilité avant de revenir à la source primaire), et **journalisation** de chaque bascule avec la cause et l'état des deux sources. Une bascule trop sensible crée des oscillations ; une bascule trop lente laisse la stratégie sur une source morte.

Attention : deux sources peuvent différer légitimement (latence, conflation, périmètre de symboles, heure de session). Comparez ce qui est comparable et documentez les tolérances. Si les deux sources divergent durablement, ne mélangez pas leurs incréments dans le même carnet : choisissez une source et marquez l'autre comme non fiable. En cas de doute, l'état **dégradé** explicite vaut mieux qu'un carnet construit à partir de deux histoires incohérentes.

### Équité, transparence et règles de marché

Les opérateurs de marché imposent des règles d'**équité d'accès** : mêmes informations et mêmes latences pour tous les participants d'un même niveau de service, pas de priorité cachée, pas de données préférentielles non déclarées. La colocation, les frais et les niveaux de service doivent être publics et non discriminatoires. Pour le market data, la **licence** encadre l'usage, la redistribution, le stockage et le rejeu ; un flux acheté pour l'affichage ne peut pas toujours être utilisé pour du trading automatisé ou revendu. Vérifiez les droits avant de construire un produit.

Les **throttles** et les limites de débit (messages/s, rafales, nombre de connexions) sont des règles de marché autant que des protections techniques. Les dépasser peut entraîner un ralentissement, une déconnexion ou une sanction. Les **bandes de prix** et les **disjoncteurs** (halts, LULD, seuils de volatilité) modifient la sémantique du carnet et des ordres : un ordre limite peut être rejeté hors bande, un marché peut être suspendu, les ordres non exécutés peuvent être purgés. Intégrez ces règles dans le modèle de risque et dans les tests.

## 3.1 Séquences, gaps et récupération

La **latence de market data** inclut la propagation, la réception, le décodage, la mise à jour du carnet et la publication interne. La **fraîcheur** est aussi importante : un message tardif peut être appliqué après une décision et produire un ordre sur un prix obsolète. Ajoutez un timestamp de venue, un timestamp de réception et un timestamp d'application, et comparez-les.

La **récupération** doit être testée : snapshot, replay, redémarrage, reconnexion, doublons, messages hors ordre. Un gap non récupéré doit rendre le carnet **indisponible** plutôt que silencieusement faux. Les consommateurs doivent pouvoir demander un snapshot ou signaler un état dégradé.

### Matrice de décision face à une anomalie de séquence

| Situation observée | Diagnostic probable | Action immédiate | Action de fond |
| --- | --- | --- | --- |
| Gap de 1 à quelques séquences | Perte de paquet UDP ou rafale | Bufferiser, demander resend/snapshot si supporté | Surveiller taux de perte, ring NIC, arbre multicast |
| Gap large ou croissant | Session désynchronisée, source changée, arrêt/reprise | Marquer le carnet indisponible, couper la décision | Resynchroniser par snapshot, vérifier la source et les logs |
| Message dupliqué | Redondance réseau ou rejeu | Ignorer si déjà appliqué (cache de séquences) | Corriger la topologie ou la politique de rejeu |
| Message hors ordre | Chemins multiples ou jitter | Buffer borné par séquence, timeout de réassemblage | Investiguer QoS, réplication, désordre réseau |
| Séquence qui recule | Reset de session ou bascule de source | Bloquer les décisions, ne pas écraser l'état | Reconstruire depuis snapshot, alerter |
| Snapshot avec séquence antérieure | Snapshot périmé | Demander un nouveau snapshot, garder le buffer | Automatiser la validation de séquence du snapshot |
| Timestamp dans le futur ou très ancien | Horloge non synchronisée ou source suspecte | Quarantaine, alerte | Corriger PTP/NTP, surveiller dérive et saut |

La règle d'or : une anomalie de séquence n'est jamais « auto-réparée » par un `try/except` silencieux. L'état du carnet doit porter un **statut de santé** (`ok`, `buffering`, `recovering`, `unavailable`) et une **raison**, consultables par les consommateurs. Une stratégie doit pouvoir vérifier ce statut avant de prendre une décision ; à défaut, le composant de risque ou le moteur d'exécution doit refuser d'envoyer sur un carnet non sain.

### Qualité de données : contrôles et métriques

La qualité se mesure à plusieurs niveaux. À l'**ingestion** : taux de messages invalides, erreurs de parsing, gaps, doublons, messages hors bornes. À l'**état** : carnet croisé (meilleur bid ≥ meilleur ask), spread négatif, quantité nulle ou négative, profondeur aberrante, ordre orphelin. À la **fraîcheur** : âge du dernier message par symbole, retard par rapport à l'horodatage venue, dérive entre flux. À la **disponibilité** : temps passé en `unavailable`, temps de récupération, nombre de bascules de source.

Définissez des **SLO** explicites : par exemple, au moins 99,9 % du temps un carnet sain par symbole liquide, récupération d'un gap en moins de 500 ms, taux de messages invalides inférieur à 10^-6, âge p99 inférieur à 100 ms. Ces seuils dépendent du marché et de l'usage ; l'important est de les rendre mesurables, alertables et testables. Un tableau de bord qui montre seulement le débit moyen masque les gaps et les carnets croisés.

### Fraîcheur, horodatage et âge actionnable

Chaque événement devrait porter au moins : timestamp **venue** (source), timestamp de **réception** (NIC ou application), timestamp d'**application** (mise à jour du carnet) et, si possible, timestamp de **publication** interne. Ces quatre temps permettent de calculer la latence de transport, la latence de traitement, l'âge du message au moment de la décision et le **délai de bout en bout**. Sans timestamp venue, vous ne pouvez pas distinguer un marché lent d'un système lent ; sans timestamp de réception fiable, vous ne pouvez pas mesurer la file.

L'**âge actionnable** est l'écart entre le dernier événement reçu pour un symbole et l'instant présent (ou l'instant de décision). Un âge élevé peut être normal sur un symbole peu liquide ; il faut donc une politique par symbole et par régime de marché, avec des seuils d'alerte et de blocage. Comparez aussi l'âge du carnet à la vitesse du marché : si le prix bouge plus vite que votre temps de traitement, votre carnet est structurellement en retard, même s'il est « à jour » à quelques millisecondes près.

## 3.2 TP 3 — Reconstruire un carnet

**Objectif** : appliquer des événements synthétiques, calculer le meilleur bid/ask et le spread, puis détecter un trou de séquence.

```python
from __future__ import annotations


events = [
    {"seq": 1, "action": "add", "side": "B", "price_cents": 10010, "qty": 100},
    {"seq": 2, "action": "add", "side": "S", "price_cents": 10030, "qty": 120},
    {"seq": 3, "action": "add", "side": "B", "price_cents": 10000, "qty": 200},
    {"seq": 4, "action": "update", "side": "B", "price_cents": 10010, "qty": 150},
    {"seq": 5, "action": "delete", "side": "S", "price_cents": 10030, "qty": 0},
    {"seq": 6, "action": "add", "side": "S", "price_cents": 10050, "qty": 90},
    {"seq": 8, "action": "add", "side": "S", "price_cents": 10040, "qty": 80},
]
book: dict[str, dict[int, int]] = {"B": {}, "S": {}}
last_seq = 0
gap = None
for event in events:
    if event["seq"] != last_seq + 1:
        gap = (last_seq + 1, event["seq"] - 1)
        break
    side = book[event["side"]]
    price = event["price_cents"]
    if event["action"] == "delete" or event["qty"] == 0:
        side.pop(price, None)
    else:
        side[price] = event["qty"]
    last_seq = event["seq"]
best_bid = max(book["B"]) if book["B"] else None
best_ask = min(book["S"]) if book["S"] else None
spread = best_ask - best_bid if best_bid is not None and best_ask is not None else None
print(f"best_bid={best_bid} best_ask={best_ask} spread_cents={spread}")
print(f"niveaux_bid={sorted(book['B'].items(), reverse=True)}")
print(f"niveaux_ask={sorted(book['S'].items())}")
print(f"gap={gap} etat={'INCOMPLET' if gap else 'OK'}")
```

**Travail demandé** :

1. Pourquoi le carnet doit-il être marqué incomplet après un gap ? Que doit faire le consommateur ?
2. Ajoutez un message de trade et un message de statut de session. Comment les représenter sans les confondre avec des ordres ?
3. Un prix est encodé en flottant et deux niveaux se retrouvent « égaux » alors qu'ils ne le sont pas. Expliquez et corrigez.
4. Le flux arrive dans le désordre. Quelles stratégies de buffer, de séquence et de timeout proposez-vous ?
5. Comment mesurer la fraîcheur d'un carnet et déclencher une alerte si le marché bouge plus vite que le traitement ?

**Résultat attendu** : `best_bid=10010 best_ask=10050 spread_cents=40`, les niveaux bid `[(10010, 150), (10000, 200)]`, ask `[(10050, 90)]`, `gap=(7, 7) etat=INCOMPLET`. Le gap est détecté avant d'appliquer l'événement 8 ; le carnet ne doit pas être utilisé pour décider.

### Complément — carnet MBO, exécution partielle et détection d'incohérence

```python
from __future__ import annotations

orders: dict[str, dict[str, int | str]] = {
    "O1": {"side": "B", "price": 10_010, "qty": 100},
    "O2": {"side": "S", "price": 10_030, "qty": 120},
}
last_seq = 10
buffer: list[dict] = [
    {"seq": 11, "action": "add", "id": "O3", "side": "S", "price": 10_040, "qty": 50},
    {"seq": 12, "action": "execute", "id": "O2", "qty": 30},
    {"seq": 13, "action": "add", "id": "O4", "side": "B", "price": 10_010, "qty": 80},
    {"seq": 15, "action": "add", "id": "O5", "side": "S", "price": 10_020, "qty": 40},
]
gap = None
for event in buffer:
    if event["seq"] != last_seq + 1:
        gap = (last_seq + 1, event["seq"] - 1)
        break
    action = event["action"]
    if action == "add":
        orders[event["id"]] = {
            "side": event["side"],
            "price": event["price"],
            "qty": event["qty"],
        }
    elif action == "execute":
        orders[event["id"]]["qty"] -= event["qty"]
        if orders[event["id"]]["qty"] == 0:
            del orders[event["id"]]
    last_seq = event["seq"]

levels: dict[str, dict[int, int]] = {"B": {}, "S": {}}
for order in orders.values():
    side = str(order["side"])
    price = int(order["price"])
    levels[side][price] = levels[side].get(price, 0) + int(order["qty"])
best_bid = max(levels["B"]) if levels["B"] else None
best_ask = min(levels["S"]) if levels["S"] else None
crossed = best_bid is not None and best_ask is not None and best_bid >= best_ask
print(f"ordres={sorted(orders)} niveaux_bid={sorted(levels['B'].items(), reverse=True)}")
print(f"niveaux_ask={sorted(levels['S'].items())}")
print(f"gap={gap} carnet_croise={crossed} etat={'INCOMPLET' if gap else 'OK'}")
```

**Lecture** : l'exécution partielle de `O2` réduit sa quantité restante sans supprimer l'ordre ; `O4` s'agrège au niveau `10 010` avec `O1`. Le trou `(14, 14)` est détecté avant `seq=15` ; le carnet est marqué incomplet et ne doit pas être utilisé, même si les niveaux affichés semblent plausibles. Si `best_bid >= best_ask`, c'est une incohérence critique : elle peut venir d'un gap, d'un ordre croisé légitime (si la venue l'autorise) ou d'un bug d'application ; dans tous les cas, alertez et bloquez la décision.

### Lecture pas à pas du TP 3 et de la reconstruction de carnet

| Étape / contrôle | Ce qu'il fait | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| Initialisation | Applique le snapshot initial avec sa séquence de référence | Carnet avec bids et asks triés | Démarrer sur un incrément sans snapshot laisse un état incomplet |
| Application des incréments | Ajoute, modifie ou supprime un niveau à la séquence attendue | Best bid `10010`, best ask `10050`, spread `40` cents | Appliquer un incrément avant de vérifier la séquence ou utiliser des flottants |
| Détection du gap | Compare le numéro reçu au numéro attendu avant d'appliquer | `gap=(7, 7) etat=INCOMPLET` | Appliquer l'événement 8 malgré le gap rend le carnet faux |
| Calcul des meilleures limites | Prend le meilleur prix côté bid et côté ask | Niveaux bid `[(10010, 150), (10000, 200)]`, ask `[(10050, 90)]` | Un carnet trié à l'envers ou un côté vide fait échouer le calcul |
| Décision d'exploitation | Interdit la décision sur un carnet incomplet | Le TP doit signaler l'état incomplet | Continuer à trader parce que le prix « semble » cohérent |
| Complément MBO | Applique les événements par ordre individuel, y compris exécution partielle | Quantités restantes cohérentes, ordre supprimé à zéro | Confondre MBP agrégé et MBO : un ordre annulé ne retire pas tout le niveau |
| Cohérence | Détecte croisement bid/ask, quantité négative, prix hors tick | Anomalie signalée et carnet mis en quarantaine | Corriger l'anomalie en modifiant le carnet sans corriger la source |

Le TP 3 illustre la règle centrale du market data : **un message valide n'est pas un état valide**. Après un gap, bufferisez les messages suivants, demandez un snapshot ou changez de source, puis reprenez uniquement à la séquence couverte par le snapshot. Documentez la séquence du snapshot et la première séquence appliquée.

### Dépannage

- **Carnet vide ou incohérent** : snapshot manquant, séquence initiale incorrecte, side inversé ou prix mal parsé.
- **Gap récurrent** : perte multicast, buffer trop petit, filtre incorrect ou désynchronisation de session.
- **Meilleure limite fausse** : niveau supprimé non retiré, quantité mise à jour au mauvais prix ou doublon.

## 3.3 Quiz

1. Quelle différence entre snapshot et incrément ?
2. Pourquoi la séquence est-elle aussi importante que le contenu ?
3. Quels risques présente le multicast pour la récupération ?
4. Pourquoi faut-il éviter les flottants pour les prix ?
5. Que doit faire un consommateur face à un gap non récupérable ?

> **À retenir**
> Un carnet est un **état dérivé** d'un flux ordonné. Sans séquence, sans récupération et sans gestion des gaps, il devient une source de décisions fausses. Préférez un état explicitement incomplet à un état silencieusement faux.

# Module 4 — Order entry, gateways et contrôles de risque

> **Objectifs**
>
> - Décrire le cycle d'un ordre et les messages d'envoi, d'amendement et d'annulation.
> - Concevoir une passerelle idempotente, avec des identifiants stables et une réconciliation.
> - Implémenter des contrôles pré-trade : quantité, notionnel, position, débit, prix et kill switch.
> - Réaliser le TP 4 : appliquer une chaîne de contrôles et expliquer chaque rejet.

**Durée** : 4 h 30 · **Prérequis** : modules 1 à 3 · **TP associé** : TP 4.

## 4.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 3, connaître le cycle d'un ordre et les messages FIX/OUCH, et savoir ce qu'est une position ; les notions d'idempotence et de contrôle pré-trade sont expliquées ci-dessous.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Order entry / passerelle | Composant qui traduit une intention en message venue et suit l'état de l'ordre | Point unique où se jouent identifiants, séquences, retries et rejets |
| `ClOrdID` | Identifiant client unique d'une intention d'ordre | Permet d'éviter les doublons et de retrouver l'ordre après reconnexion |
| `OrderID` / `ExecID` | Identifiant de l'ordre côté venue / identifiant d'une exécution | Nécessaires à la corrélation et à la réconciliation |
| Idempotence | Rejouer la même requête ne crée pas un second effet | Un retry après timeout ne doit jamais créer un deuxième ordre |
| Accusé inconnu | On ne sait pas si la venue a reçu l'ordre (timeout, coupure) | Ne pas renvoyer aveuglément : interroger, réconcilier ou attendre |
| Outbox / WAL | Journal durable des intentions et des transitions avant envoi | Permet de reprendre après crash sans perdre ni dupliquer un ordre |
| Contrôle pré-trade | Vérification avant envoi : quantité, notionnel, position, prix, débit, session | Dernière barrière avant un ordre potentiellement dangereux |
| Position projetée | Position actuelle + ordres ouverts + nouvel ordre | Un contrôle sur la position seule ignore les ordres en vol |
| Throttle / token bucket | Limitation du débit d'ordres et lissage des rafales | Protège la session venue et le risk ; un rejet pour débit doit être tracé |
| Fat finger / prix aberrant | Ordre à un prix ou une taille manifestement anormal | Un prix mal saisi peut traverser tout le carnet |
| Kill switch | Dispositif d'arrêt des nouveaux ordres, indépendant du chemin normal | Limite la perte quand la logique ou le risque dysfonctionne |
| Réconciliation | Comparaison ordres/positions/exécutions internes et venue | Détecte les écarts après reconnexion, rejeu ou accusé perdu |
| Fail-closed | En cas de doute ou de panne d'un contrôle, refuser l'envoi | Le mode par défaut d'un contrôle de risque doit être le refus |

### Schéma : envoyer sans créer de doublon

```text
intention interne (ClOrdID=ABC)
   -> contrôles pré-trade (position projetée, notionnel, débit, prix, kill switch)
   -> écriture WAL/outbox : PENDING
   -> envoi à la venue
        | succès -> ACK (OrderID) -> états ACKNOWLEDGED -> FILLED/PARTIAL/CANCELLED
        | timeout/accusé inconnu -> NE PAS RENVOYER avec un nouveau ClOrdID
        |                          -> requête d'état / reconnexion / réconciliation
        + rejet -> motif tracé, position inchangée, compteurs ajustés
```

> **En production / hedge fund** — Les limites pré-trade sont versionnées, revues et déployées comme du code ; toute exception est tracée et expire. Les contrôles s'exécutent dans un ordre déterministe et le motif de rejet est conservé avec l'état de la position au moment du contrôle. Le kill switch possède un chemin et une autorisation distincts, testés régulièrement, et la réconciliation tourne au démarrage, après reconnexion et à intervalle régulier.
>
> **Erreur de débutant** — Réessayer un ordre en timeout avec un nouveau `ClOrdID`, mettre à jour la position avant l'accusé, ou vérifier le risque après avoir envoyé « pour voir ». Un contrôle qui lit une position locale non réconciliée peut laisser passer une exposition réelle.
>
> **À savoir expliquer** — Pourquoi un `ClOrdID` stable rend l'envoi idempotent, comment on traite un accusé perdu, dans quel ordre s'enchaînent les contrôles pré-trade, et pourquoi la position projetée inclut les ordres en vol. Expliquez aussi la différence entre un rejet risk, un rejet venue et un kill switch.

Une **passerelle d'ordres** traduit une intention interne en message venue (FIX, OUCH, API propriétaire), gère la session, les séquences, les accusés et les rejets, puis met à jour l'état de l'ordre. Elle doit être **idempotente** : un retry ne doit pas créer un deuxième ordre. Pour cela, un identifiant client unique (`ClOrdID`) est associé à une intention, et la passerelle conserve la correspondance avec l'identifiant venue (`OrderID`).

Les **types d'ordres** varient : marché, limite, stop, iceberg, pegged, post-only, IOC/FOK. Chaque type a une sémantique de prix et de quantité, et des règles de rejet. Un ordre « market » sans protection peut traverser le carnet et créer une perte massive ; un ordre limite mal arrondi peut être rejeté ou mal classé. Les règles de tick size, de lot size et de prix limite sont spécifiques à la venue.

Les **contrôles pré-trade** s'exécutent avant l'envoi : quantité maximale, notionnel maximal, position projetée, exposition par symbole, débit d'ordres, prix aberrant, instrument autorisé, session ouverte, compte autorisé, et kill switch. Ils doivent être **déterministes**, **journalisés** et **testés**. Un contrôle qui échoue doit rejeter avec un motif clair, pas envoyer l'ordre « pour voir ».

### Cycle de vie et machine d'état de la passerelle

Une passerelle d'ordres doit modéliser explicitement les états, les transitions et les événements qui les déclenchent. Un état local optimiste (« envoyé donc accepté ») est la cause racine de nombreux doublons et positions fausses.

| État local | Déclencheur d'entrée | Transition | Preuve conservée |
| --- | --- | --- | --- |
| Reçu | Intention interne validée | Contrôles pré-trade | Identifiant interne, timestamp, paramètres |
| Rejeté pré-trade | Échec d'un contrôle | Aucun envoi | Règle, seuil, valeur, motif |
| Envoi en cours | Passage des contrôles | Écriture WAL/outbox puis envoi | ClOrdID, session, payload ou hash |
| Envoyé | Message remis au transport | Attente d'accusé | Compteur de séquence, timestamp d'émission |
| Accepté | ExecutionReport(New) | Ordre actif | OrderID venue, quantité restante |
| Partiellement exécuté | ExecutionReport(Partial) | Ordre actif | Cumul exécuté, dernier ExecID |
| En cours d'annulation | CancelRequest envoyé | Attente de réponse | ClOrdID d'origine, CancelClOrdID |
| En cours de remplacement | ReplaceRequest envoyé | Attente de réponse | Ancien/nouvel OrderID, version |
| Terminé | Fill, Cancel, Reject, Expire | Fermeture | État final, motif, horodatage |
| Inconnu / Orphelin | Timeout sans accusé | Réconciliation obligatoire | Dernier état connu, tentative |

Le passage à l'état « Envoyé » ne doit se faire qu'après **persistance** de l'intention et de l'identifiant, sinon un crash entre l'envoi et l'écriture disque rend l'ordre impossible à retrouver. Le passage à « Accepté » ne doit se faire que sur un accusé de la venue, jamais sur une supposition locale. Un **timeout** ne signifie pas que l'ordre a échoué : il signifie que l'état est inconnu. La passerelle doit alors interroger la venue (OrderStatusRequest ou réconciliation) avant toute réémission.

### Identifiants et corrélation

Les identifiants sont la colonne vertébrale de l'idempotence, de la réconciliation et de l'audit. Il faut distinguer :

- **ClOrdID** : identifiant client unique porté par le message d'ordre. Il doit être **stable pour une intention donnée** et **jamais réutilisé** pour une intention différente. Beaucoup de venues l'exigent unique par session ou par jour ; d'autres l'utilisent dans une fenêtre glissante. Utilisez une génération déterministe ou un UUID/ULID stocké avec l'intention, pas un compteur en mémoire volatile.
- **OrderID** : identifiant attribué par la venue, à conserver dans la table de correspondance. Il change ou reste stable selon les règles de replace ; ne l'écrasez pas avant l'accusé du remplacement.
- **ExecID** : identifiant unique d'une exécution. C'est la clé de déduplication des fills et de la réconciliation des positions. Un ExecID réutilisé ou manquant est un incident.
- **SecondaryClOrdID / ClOrdLinkID** : identifiants de regroupement (paire, stratégie, panier). Utiles pour annuler un ensemble, à documenter avec la venue.
- **Identifiants internes** : stratégie, compte, trader, algorithme, version de décision. Ils rattachent l'ordre à une décision et à une preuve d'audit, mais ne doivent pas contenir de données personnelles superflues.

La génération doit résister aux collisions après redémarrage : préfixe par instance/session, partie temporelle ou séquentielle persistée, suffixe aléatoire éventuel. Un ClOrdID réutilisé après un timeout peut faire croire à la venue qu'il s'agit d'un doublon ou d'un nouvel ordre selon sa politique : c'est un comportement à tester contractuellement.

### Idempotence : mécanismes et pièges

L'idempotence signifie qu'appliquer la même intention plusieurs fois produit le même état final qu'une seule application. Elle se construit à plusieurs niveaux :

1. **Clé d'idempotence** : identifiant stable de l'intention (par exemple ClOrdID) persisté avant l'envoi.
2. **Journal d'intention (WAL/outbox)** : écrire l'ordre et son identifiant dans un journal durable avant de l'envoyer. Après crash, relire le journal et réconcilier, sans recréer une nouvelle intention.
3. **Cache de déduplication** : conserver le statut et l'identifiant venue par ClOrdID ; un retry avec le même ClOrdID retourne le statut existant au lieu d'envoyer à nouveau.
4. **Déduplication à la réception** : côté venue ou adaptateur, filtrer les messages rejoués (`PossDupFlag`, même ClOrdID, même ExecID).
5. **Effets de bord atomiques** : la mise à jour de position, de PnL et d'état doit être transactionnelle avec l'enregistrement de l'exécution ; sinon un crash entre les deux crée un écart.

Les pièges classiques : un cache en mémoire perdu au redémarrage ; une clé basée sur un compteur qui redémarre à zéro ; un retry qui génère un **nouveau** ClOrdID pour le même ordre ; un cancel traité comme un nouvel ordre ; une exécution partielle rejouée qui double la quantité ; un « exactly-once » supposé au niveau transport alors que la venue est at-least-once. Testez systématiquement les scénarios : perte d'accusé, accusé dupliqué, fill arrivé avant l'accusé de création, crash entre envoi et persistance, reconnexion avec resend.

### Types d'ordres avancés et règles de rejet

Les règles de validation varient fortement selon le type d'ordre et la venue :

- **Tick size** : pas de cotation minimum ; un prix qui n'est pas un multiple du tick est rejeté ou arrondi selon la politique. Attention aux arrondis directionnels : un arrondi au plus proche peut transformer un ordre agressif en ordre passif ou l'inverse.
- **Lot size / step size** : quantité minimale et incrément ; un ordre de quantité non multiple est rejeté. Certaines venues autorisent des fractions ou des quantités aléatoires pour limiter l'inférence.
- **Bandes de prix** : limites dynamiques ou statiques par rapport au dernier prix ou à la meilleure limite ; un prix hors bande est refusé. En cas de volatilité, la bande peut être élargie ou le marché suspendu.
- **Post-only** : l'ordre ne doit pas croiser. Un post-only qui croise peut être rejeté (et non repricé) ; si votre stratégie réessaie immédiatement, vous créez une boucle de rejets et de messages.
- **IOC/FOK** : la quantité affichée n'est pas la quantité garantie ; un FOK peut échouer entièrement, un IOC peut laisser un reliquat. La stratégie doit gérer l'absence de fill et le reliquat.
- **Stop / stop-limit** : le prix de déclenchement n'est pas une garantie d'exécution ; un gap peut exécuter à un prix très différent. Un stop-limit peut rester non exécuté dans un marché qui s'effondre.
- **Pegged / iceberg** : le repricing et le rechargement génèrent des messages nombreux ; vérifiez les limites de débit et le comportement en cas de modification de la référence. La priorité d'un ordre repricé est souvent perdue.
- **Self-trade prevention** : la venue peut annuler ou rejeter un ordre qui se croiserait avec un ordre du même compte. Une stratégie qui ne le prévoit pas peut voir ses ordres disparaître ou ses fills changer.

### Contrôles pré-trade : catalogue et matrice

| Contrôle | Portée | Donnée nécessaire | Défaillance typique | Preuve à conserver |
| --- | --- | --- | --- | --- |
| Quantité max | Ordre | Paramètres instrument, limites | Lot/tick non vérifiés | Valeur, seuil, décision |
| Notionnel max | Ordre | Prix, quantité, devise, taux | Devise ou unité erronée | Notionnel calculé, devise |
| Position projetée | Compte/symbole | Position actuelle + ordres ouverts + fills | Fill non appliqué | Position avant/après, formule |
| Exposition nette/brute | Portefeuille | Positions, prix, corrélations | Prix périmé, oubli d'un produit | Snapshot de risque versionné |
| Prix aberrant | Ordre | Référence (bid/ask, dernier, VWAP) | Référence absente ou stale | Écart en % ou ticks |
| Tick/lot | Ordre | Référentiel instrument | Version de référentiel périmée | Version, valeurs |
| Débit | Session/stratégie/symbole | Compteurs fenêtre | Horloge, rafale, retry | Compteur, limite, action |
| Session/instrument | Ordre | Calendrier, statut de session | Halt non reçu | Statut, timestamp |
| Instrument autorisé | Compte | Liste blanche, restrictions | Liste non mise à jour | Liste versionnée |
| Kill switch | Global | État du switch | État non partagé entre nœuds | État, source, timestamp |
| Crédit/marge | Compte | Buying power, marge intraday | Valorisation retardée | Solde, exposition, règle |

La chaîne de contrôles doit être **ordonnée** et **déterministe** : par exemple validation syntaxique, tick/lot, instrument/session, quantité, prix, notionnel, position projetée, débit, crédit, kill switch. L'ordre influence les motifs de rejet et la charge ; documentez-le et testez-le. Chaque contrôle doit être **fail-closed** : si la donnée nécessaire est indisponible ou périmée, l'ordre est rejeté ou mis en attente, pas accepté par défaut. Un contrôle qui « passe si la donnée est absente » est une faille.

### Throttles, shaping et backpressure

Les limites de débit s'appliquent à plusieurs granularités : globale, par session, par compte, par symbole, par type de message. Un **token bucket** ou un **sliding window** permet de lisser les rafales tout en autorisant une capacité de burst. Le throttle doit être appliqué **avant** l'envoi réseau, avec une file bornée et une politique explicite quand elle est pleine : rejet immédiat, mise en attente avec timeout, ou priorisation par stratégie.

Attention aux interactions : un throttle par stratégie peut être contourné par plusieurs processus ou comptes ; un throttle local ne protège pas la venue si plusieurs instances partagent la même session ; un throttle trop serré pendant une rafale de cancel/repricing peut empêcher de réduire une position risquée. Distinguez les messages **critiques** (cancel, kill switch) des messages **best-effort** (nouveaux ordres) et réservez une voie ou un quota pour les annulations. Mesurez les rejets de throttle et les temps d'attente ; un throttle invisible est un risque caché.

### Fat finger, prix aberrants et bandes de référence

Le **fat finger** est une erreur de saisie ou de paramétrage (quantité en trop, prix décalé d'une décimale, mauvaise devise, mauvais instrument). Les contrôles efficaces combinent plusieurs signaux :

- **Écart au prix de référence** : comparer au meilleur bid/ask, au dernier trade, au VWAP ou à une moyenne mobile ; rejeter au-delà d'un seuil en ticks ou en pourcentage. Choisissez la référence selon l'instrument et la liquidité, et gérez l'absence de référence (instrument nouvellement listé, marché fermé).
- **Notionnel et taille relative** : un notionnel élevé par rapport au budget ou à la liquidité attendue ; comparer à la taille moyenne des ordres de la stratégie et au volume de la journée.
- **Cohérence de côté et de prix** : un achat très au-dessus du marché ou une vente très en dessous doit déclencher une alerte, même si le prix est dans la bande statique.
- **Double validation** : pour les ordres au-delà d'un seuil, exiger une confirmation humaine ou une seconde signature applicative (four-eyes), avec traçabilité de l'approbation.
- **Kill switch automatique** : si le taux de rejets, la volatilité ou les pertes dépassent un seuil, bloquer temporairement la stratégie et exiger une revue.

Un contrôle trop laxiste laisse passer une erreur coûteuse ; trop strict, il rejette des ordres légitimes. Calibrez les seuils par instrument et par régime, testez-les sur des scénarios historiques et tracez toute dérogation.

### Crédit, marge et limites d'exposition

Le contrôle de crédit pré-trade vérifie que l'ordre peut être exécuté sans dépasser les limites de compte : buying power, marge intraday, exposition nette et brute, concentration par émetteur ou secteur, limites de perte. Il doit utiliser une **position projetée** incluant les ordres ouverts et les fills non encore rapprochés. Pour les produits dérivés, il faut le notionnel, la marge requise, les grecs (delta, gamma, vega) et les scénarios de stress ; pour les actions, le cash, le prêt de titres et le risque de règlement.

Les pièges sont la **valorisation retardée** (un prix de référence périmé sous-estime le risque), les **positions non rapprochées**, les **devises multiples** (taux de change et conversion), les **produits composés** (options, futures, CFD) et les **limites partagées** entre plusieurs stratégies. Le calcul de crédit doit être cohérent avec le moteur de risque officiel ; sinon, vous prenez des positions que le back-office refusera ou que la marge ne couvre pas. Conservez un snapshot des entrées de risque (prix, position, limites) pour chaque décision.

### Sécurité de la passerelle

La passerelle est un composant à privilèges élevés : elle peut créer des ordres et engager du capital. Elle doit appliquer le **moindre privilège** (une stratégie ne peut envoyer que sur ses instruments et comptes), l'**authentification forte** des opérateurs, la **séparation des rôles** (développement, déploiement, trading, risque), et la **revue à quatre yeux** pour les changements de limites ou de configuration sensibles. Les secrets (clés API, mots de passe FIX, certificats) doivent être dans un coffre ou un gestionnaire de secrets, jamais dans le code, les variables d'environnement lisibles ou les logs.

Les messages et journaux doivent être protégés en intégrité et en confidentialité : signature ou MAC si le canal n'est pas de bout en bout protégé, chiffrement au repos pour les données client, contrôle d'accès en lecture. Les changements de code et de configuration doivent être versionnés, revus et déployables de façon reproductible. Prévoyez un mode **dégradé** sûr : si la passerelle perd la connexion au moteur de risque, elle refuse les nouveaux ordres et tente d'annuler les ordres ouverts selon la politique, plutôt que de continuer sans contrôle.

## 4.1 Cycle de vie, idempotence et réconciliation

Le **kill switch** peut être global, par stratégie, par symbole ou par venue. Il doit pouvoir annuler les ordres ouverts et bloquer les nouveaux, même si le composant de décision est défaillant. Testez-le régulièrement, y compris le chemin de secours et la reprise. Un kill switch non testé est une fausse sécurité.

La **réconciliation** compare l'état interne, les accusés venue, les exécutions et les positions. Les écarts doivent être détectés, expliqués et corrigés. Un ordre inconnu ou une exécution non rapprochée est un incident, pas un détail comptable. Conservez les messages bruts et les décisions de contrôle pour l'audit.

### Réconciliation : niveaux, cadence et taxonomie des écarts

La réconciliation opère à plusieurs niveaux et cadences. **Intraday** : vérifier périodiquement que les ordres ouverts, les quantités restantes et les exécutions correspondent aux messages de la venue ; détecter les ordres orphelins (connus de la venue, inconnus localement) et les ordres fantômes (locaux, absents de la venue). **Fin de journée** : rapprocher l'ensemble des ordres, les fills, les positions, le cash et les frais avec le back-office et le dépositaire. **Post-incident** : rejouer les journaux pour expliquer chaque écart et produire une piste d'audit.

| Niveau | Source locale | Source de vérité | Différence typique | Action |
| --- | --- | --- | --- | --- |
| Ordres | Table d'ordres, WAL | Accusés et statuts venue | OrderID manquant, statut divergence | Rejouer, corriger, alerter |
| Exécutions | Cache ExecID | Fills venue / back-office | ExecID dupliqué ou absent | Dédupliquer, enquêter |
| Positions | Position projetée | Positions courtier/dépositaire | Fill non appliqué, cancel tardif | Recalculer, geler le trading si écart matériel |
| Cash / marge | Trésorerie interne | Relevés broker | Frais, FX, règlement | Rapprochement comptable |
| Référentiel | Instruments locaux | Référentiel venue | Tick/lot, symbole, devise | Mettre à jour, bloquer l'instrument |

La taxonomie des écarts doit être **actionnable** : `duplicate_fill`, `missing_fill`, `late_cancel`, `orphan_order`, `unknown_order`, `position_mismatch`, `currency_mismatch`, `stale_reference`. Chaque écart a un propriétaire, un seuil de matérialité et une procédure. Un écart de position au-delà d'un seuil doit déclencher un **gel** des nouvelles prises de risque et une escalade, pas une correction silencieuse.

### Kill switch : conception, portée et preuve

Un kill switch doit être **fail-safe** : en cas de doute, il bloque. Il combine un **arrêt des nouveaux ordres** (global, par stratégie, par symbole, par compte) et une **annulation des ordres ouverts** (cancel all) avec une politique pour les ordres en cours d'exécution. Il doit fonctionner même si le moteur de décision est mort : le mécanisme d'arrêt ne peut pas dépendre du composant défaillant. Prévoyez un déclenchement manuel (bouton, commande signée, double confirmation) et des déclencheurs automatiques (limite de perte, taux de rejets, latence anormale, écart de réconciliation, perte de flux).

La **preuve** du kill switch comprend : horodatage, source, portée, liste des ordres annulés et statut final, et confirmation de l'état final par la venue. Un kill switch sans journal de preuve est difficile à défendre en audit. Testez-le en conditions réalistes (rafale, connexion dégradée, redémarrage), mesurez le temps de blocage et de cancel, vérifiez l'idempotence et la procédure de réarmement.

### Conformité, conservation et preuves

La conservation doit couvrir au minimum : l'ordre brut et ses amendements/annulations, les identifiants, les timestamps d'événement et de réception, les décisions de contrôle (règle, seuil, valeur, résultat), les exécutions, les changements de configuration et les accès opérateurs. Les journaux doivent être **immuables** (WORM, stockage objet avec verrouillage ou journal append-only signé), horodatés avec une source traçable et protégés contre la suppression. La durée de rétention dépend de la réglementation et du contrat ; prévoyez aussi l'archivage et la restitution pour les demandes d'audit.

Évitez les données personnelles et secrets dans les journaux techniques ; pseudonymisez les identifiants si nécessaire et limitez l'accès. Un audit réussi permet de **reconstruire** une décision et de la relier à un ordre, un compte et une règle à une date donnée.

## 4.2 TP 4 — Chaîne de contrôles pré-trade

**Objectif** : appliquer des limites de quantité, notionnel, position et débit, puis mettre à jour la position des ordres acceptés.

```python
from __future__ import annotations


limits = {
    "max_qty": 1_000,
    "max_notional_cents": 20_000_000,
    "max_position": 1_500,
    "max_orders_per_s": 3,
}
position = 1_200
accepted_count = 0
orders = [
    {"id": "O1", "side": "B", "qty": 200, "price_cents": 15_025},
    {"id": "O2", "side": "B", "qty": 500, "price_cents": 15_025},
    {"id": "O3", "side": "S", "qty": 400, "price_cents": 15_020},
    {"id": "O4", "side": "B", "qty": 1_001, "price_cents": 15_000},
    {"id": "O5", "side": "B", "qty": 100, "price_cents": 15_000},
    {"id": "O6", "side": "B", "qty": 100, "price_cents": 15_000},
]
for order in orders:
    reason = None
    signed_qty = order["qty"] if order["side"] == "B" else -order["qty"]
    notional = order["qty"] * order["price_cents"]
    if order["qty"] > limits["max_qty"]:
        reason = "quantite"
    elif notional > limits["max_notional_cents"]:
        reason = "notionnel"
    elif position + signed_qty > limits["max_position"]:
        reason = "position"
    elif accepted_count >= limits["max_orders_per_s"]:
        reason = "debit"
    if reason:
        print(f"{order['id']}: REJET motif={reason}")
        continue
    position += signed_qty
    accepted_count += 1
    print(f"{order['id']}: ACCEPTE position={position} notionnel={notional}")
print(f"position_finale={position} acceptes={accepted_count}")
```

**Travail demandé** :

1. Pourquoi le contrôle de position doit-il utiliser la position **projetée** et non seulement la position actuelle ? Quels cas limites ?
2. Un ordre est accepté, puis la connexion tombe avant l'accusé. Comment éviter un doublon au retry ?
3. Ajoutez un contrôle de prix aberrant par rapport à la meilleure limite et un contrôle de tick size. Quels seuils choisissez-vous ?
4. Le kill switch est déclenché pendant une rafale. Quelles opérations sont autorisées, lesquelles sont bloquées, et comment prouver l'état final ?
5. Quels journaux et identifiants conservez-vous pour réconcilier un ordre rejeté par la venue ?

**Résultat attendu** : `O1` accepté, `O2` rejeté pour position, `O3` accepté, `O4` rejeté pour quantité, `O5` accepté, `O6` rejeté pour débit, `position_finale=1100`, `acceptes=3`. Les rejets doivent être tracés avec le motif et l'état de la position au moment du contrôle.

### Complément — idempotence de bout en bout et reprise après accusé perdu

```python
from __future__ import annotations

idempotency_store: dict[str, dict[str, object]] = {}
sent_to_venue: list[dict[str, object]] = []


def submit(clord_id: str, symbol: str, qty: int) -> dict[str, object]:
    if clord_id in idempotency_store:
        record = idempotency_store[clord_id]
        record["retries"] = int(record["retries"]) + 1
        print(f"{clord_id}: deja_conserve statut={record['status']} retries={record['retries']}")
        return record
    record = {"clord_id": clord_id, "symbol": symbol, "qty": qty, "status": "SENT", "retries": 0}
    idempotency_store[clord_id] = record
    sent_to_venue.append(record)
    print(f"{clord_id}: envoye_venue qty={qty}")
    return record


submit("C-100", "AAPL", 100)
submit("C-100", "AAPL", 100)
idempotency_store["C-100"]["status"] = "ACCEPTED"
submit("C-100", "AAPL", 100)
submit("C-200", "AAPL", 50)

print(f"messages_envoyes_venue={len(sent_to_venue)} cles={sorted(idempotency_store)}")
print(f"statuts={ {k: v['status'] for k, v in idempotency_store.items()} }")
```

**Lecture** : le troisième appel avec `C-100` est un retry après perte d'accusé : la passerelle retourne l'état existant sans renvoyer de message à la venue. Seuls deux messages atteignent la venue. En production, le magasin d'idempotence doit être **durable** (base ou journal), sinon un redémarrage entre l'envoi et l'accusé recrée un doublon. La clé doit être générée avant l'envoi et réutilisée strictement ; changer de clé sur un retry annule la garantie.

### Lecture pas à pas du TP 4 et de la chaîne pré-trade

| Ordre / contrôle | Ce qu'il vérifie | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| O1 | Quantité, prix et position projetée dans les limites | Accepté | Un ordre accepté sans mise à jour de la position projetée laisse passer le suivant |
| O2 | Exposition après ajout de l'ordre | Rejeté pour position | Vérifier la position actuelle seule au lieu de la position projetée |
| O3 | Ordre suivant conforme après le rejet de O2 | Accepté | Incrémenter la position lors d'un rejet fausse tous les contrôles suivants |
| O4 | Quantité maximale par ordre | Rejeté pour quantité | Comparer en flottant ou oublier l'arrondi au lot |
| O5 | Ordre limite dans les bandes de prix | Accepté | Un prix aberrant doit être rejeté avant l'envoi |
| O6 | Débit d'ordres (throttle) | Rejeté pour débit | Le rejet doit être tracé et ne doit pas consommer la position |
| État final | Somme des seuls ordres acceptés | `position_finale=1100`, `acceptes=3` | Mettre à jour la position avant l'accusé ou sur un ordre rejeté |
| Journal | Conserve l'ordre, le motif et l'état au moment du contrôle | Un enregistrement par décision | Un rejet sans état de position ne permet pas l'audit |

Le TP 4 doit être déterministe : pour un même état initial et les mêmes ordres, l'ordre des contrôles et les motifs de rejet sont identiques. Le complément sur l'accusé perdu rappelle qu'un timeout ne prouve pas le rejet : on interroge la venue ou on réconcilie, on ne renvoie pas avec un nouveau `ClOrdID`.

### Dépannage

- **Doublons après retry** : identifiant non stable, cache d'idempotence absent ou non persistant.
- **Position incohérente** : exécutions partielles non appliquées, annulations non traitées ou réconciliation incomplète.
- **Rejets massifs** : limite trop stricte, tick size, lot size, session fermée ou prix hors limites.

## 4.3 Quiz

1. Pourquoi une passerelle doit-elle être idempotente ?
2. Quels contrôles pré-trade sont indispensables avant un envoi ?
3. Comment un kill switch doit-il être testé ?
4. Que compare une réconciliation ?
5. Pourquoi un ordre marché sans protection est-il dangereux ?

> **À retenir**
> Une passerelle d'ordres est un **système de contrôle et de trace**, pas un simple traducteur de messages. Idempotence, contrôles pré-trade, kill switch testé et réconciliation sont des exigences de sécurité et de conformité.

# Module 5 — Stockage et traitement des ticks

> **Objectifs**
>
> - Concevoir un schéma de tick data stable, versionné et rejouable.
> - Choisir un format et un partitionnement adaptés au volume, à la latence et aux requêtes.
> - Comprendre les garanties de Kafka, du batch et du streaming, et les pièges de la réconciliation.
> - Réaliser le TP 5 : écrire des ticks en Parquet, les relire et calculer un VWAP.

**Durée** : 4 h 30 · **Prérequis** : modules 1 à 4, pandas/Parquet · **TP associé** : TP 5.

## 5.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 4, savoir lire un tableau de données (lignes/colonnes) et utiliser Python/pandas de base ; les formats colonnaires et Kafka sont expliqués ici.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Tick | Événement de marché horodaté avec venue, symbole, type, séquence, prix, quantité | Unité de rejeu, d'audit et de calcul des agrégats |
| Schéma versionné | Définition explicite des colonnes, types et unités | Une évolution non maîtrisée casse le rejeu et l'analyse |
| Timestamp événement / ingestion | Heure de l'événement chez la venue / heure de réception locale | Deux temps différents : ne pas les confondre dans les calculs |
| Parquet | Format colonnaire compressé, organisé en row groups et encodages | Compact et rapide à lire pour l'analytique, mais fichiers immutables |
| Partitionnement | Découpage en répertoires (date, venue, symbole) | Accélère les requêtes mais trop de petites partitions multiplient les fichiers |
| Row group / encodage | Bloc de lignes / compression par dictionnaire, RLE, deltas | Influence le débit de lecture et la taille ; des ticks similaires compressent bien |
| Kafka topic / partition / offset | Flux nommé / sous-flux ordonné / position dans une partition | Base du stockage streaming et du replay ; la clé choisit la partition |
| `acks` / réplication | Niveau de confirmation d'écriture / copies du topic | Détermine la durabilité en cas de panne broker |
| At-least-once / at-most-once / exactly-once | Livraison avec doublon possible / avec perte possible / effet unique | Choisir explicitement, puis dédupliquer avec un identifiant d'événement |
| Déduplication | Suppression des événements déjà traités via une clé stable | Rend un pipeline at-least-once exploitable sans double comptage |
| Replay | Relire les événements dans l'ordre pour reconstruire un état | Exige des données immuables, horodatées et versionnées |
| VWAP | Prix moyen pondéré par les quantités échangées | Agrégat de référence, mais sa fenêtre et son arrondi doivent être définis |
| Rétention / tiering | Durée de conservation et stockage chaud/froid | Arbitre coût, capacité et obligation de rejeu/audit |
| Lignage (lineage) | Traçabilité de la source aux agrégats | Permet de comprendre et corriger un chiffre contesté |

### Schéma : ingestion, stockage et rejeu

```text
venues -> collecteur -> normalisation (schéma, UTC, prix en ticks)
                             |
                             +-> Kafka (clé=venue+symbole+seq, acks, réplication)
                             |        |
                             |        +-> consommateur avec offset + déduplication
                             v
                    Parquet partitionné date=/venue=/symbole=
                             |
                             +-> lecture filtrée -> VWAP / analytics / rejeu exact
                                   (données immuables, version de schéma enregistrée)
```

> **En production / hedge fund** — Le stockage de ticks est un actif de conformité et de recherche : schéma versionné, identifiant d'événement, unités documentées, partitionnement revu pour éviter les petits fichiers, et données source immuables. Un incident de pipeline se diagnostique en comparant les offsets Kafka, les fichiers Parquet et les agrégats ; la quarantaine isole les enregistrements invalides sans arrêter tout le flux.
>
> **Erreur de débutant** — Stocker les prix en flottants, omettre la timezone ou la séquence, configurer Kafka en at-least-once sans déduplication, ou rejouer un fichier modifié sur place. Un VWAP sans définition de fenêtre ni contrôle de doublons n'est pas reproductible.
>
> **À savoir expliquer** — Pourquoi Parquet est colonnaire et immutable, comment Kafka garantit (ou non) l'ordre et la livraison, la différence entre timestamp événement et ingestion, et comment on rend un rejeu déterministe. Expliquez aussi comment on calcule un VWAP et pourquoi le choix de la partition affecte l'ordre.

Un **tick** est un événement de marché horodaté : trade, mise à jour de carnet, statut, référence. Un schéma minimal contient : venue, symbole, type d'événement, timestamp de venue, timestamp de réception, séquence, prix, quantité, side, identifiant d'événement et version de schéma. Les timestamps doivent avoir une timezone explicite (UTC) et une unité documentée (nanosecondes, microsecondes ou millisecondes). Un tick sans séquence ni source est difficile à dédupliquer et à rejouer.

**Parquet** est un format colonnaire compressé, adapté au stockage analytique et au rejeu. Il préserve un schéma, supporte les types nullable et se partitionne par date, venue ou symbole. Le partitionnement améliore les requêtes mais multiplie les petits fichiers ; évitez les partitions trop fines. La compression (zstd, snappy) réduit le coût de stockage mais ajoute du CPU au moment de l'écriture/lecture. Un fichier Parquet doit être **immutable** et versionné ; les mises à jour se font par nouveaux fichiers ou tables transactionnelles.

**Kafka** est un journal distribué adapté au streaming et au replay. Les garanties dépendent de la configuration : `acks`, réplication, idempotence du producteur, transactions, et sémantique de consommation. « Exactly-once » n'est pas magique : il faut un identifiant d'événement, une déduplication et une gestion des offsets. Un consommateur qui commit avant de traiter peut perdre des données ; un consommateur qui traite avant de commit peut dupliquer. Choisissez explicitement at-least-once ou exactly-once et testez les pannes.

### Schéma de tick : spécification, unités et versionnement

Un schéma de tick exploitable en production doit être **explicite**, **typé**, **versionné** et **documenté champ par champ**. Un schéma minimal réel contient au moins :

| Champ | Type | Unité / format | Obligatoire | Rôle |
| --- | --- | --- | --- | --- |
| `schema_version` | entier | `1`, `2`, ... | Oui | Compatibilité de lecture et migration |
| `event_id` | chaîne ou UUID | stable, unique | Oui | Déduplication et idempotence |
| `source` | chaîne | venue/feed/canal | Oui | Origine et arbitrage de sources |
| `venue` | chaîne | MIC ou code interne | Oui | Routage, comparaison, référentiel |
| `instrument_id` | chaîne | identifiant stable | Oui | Jointure indépendante du ticker |
| `symbol` | chaîne | ticker local | Utile | Lisibilité, debug |
| `event_type` | enum | trade, quote, book_add, book_del, status, reference | Oui | Sémantique et filtrage |
| `exchange_ts` | entier 64 bits | ns depuis epoch UTC | Oui si fourni | Temps événementiel |
| `receive_ts` | entier 64 bits | ns depuis epoch UTC | Oui | Temps d'ingestion, latence |
| `process_ts` | entier 64 bits | ns depuis epoch UTC | Recommandé | Temps de traitement |
| `sequence` | entier 64 bits | séquence de canal | Oui | Ordre et détection de gap |
| `price` | entier ou décimal | ticks ou unité mineure, jamais flottant | Selon type | Prix exact |
| `quantity` | entier ou décimal | unité instrument, > 0 | Selon type | Taille |
| `side` | enum | B/S/N | Selon type | Sens |
| `order_id` | chaîne | identifiant venue | Pour MBO | Suivi d'ordre |
| `trade_id` | chaîne | identifiant trade | Pour trades | Déduplication |
| `currency` | chaîne | ISO 4217 | Recommandé | Multi-devises |
| `payload_hash` | chaîne | hash du message brut | Recommandé | Intégrité et audit |

Les **unités** doivent être uniques et documentées : prix en ticks entiers avec un `tick_size` de référence, quantité en unités de l'instrument, timestamps en nanosecondes UTC depuis l'epoch. Ne mélangez jamais millisecondes et nanosecondes dans la même colonne ; ne stockez pas un prix en flottant binaire (`float64`) si vous avez besoin d'égalité ou de sommation exacte : utilisez un entier en ticks ou un `Decimal` sérialisé en chaîne/entier. Pour les volumes agrégés, précisez si la quantité est en actions, en lots ou en notionnel.

Le **versionnement** doit être sémantique : `schema_version` est écrit dans chaque fichier et chaque message. Une évolution de schéma ajoute des champs optionnels avec une valeur par défaut ou nulle, sans changer la signification d'un champ existant ; un changement de sémantique (par exemple passer d'un prix en centimes à des ticks) exige une nouvelle version majeure et une migration explicite. Conservez la spécification dans un registre de schémas, avec un propriétaire et des tests de compatibilité. Un tick sans version est difficile à relire des mois plus tard lorsque le producteur a changé.

### Parquet : structure interne, encodage et pièges

Parquet est un format **colonnaire** organisé en fichiers, eux-mêmes découpés en **row groups** (ensembles de lignes) et **column chunks** (données d'une colonne dans un row group). Chaque column chunk contient des **pages** encodées et compressées, avec des métadonnées (min/max, nombre de valeurs, encodages, tailles). Le fichier se termine par un **footer** contenant le schéma et les métadonnées des row groups. Cette structure explique plusieurs comportements :

- **Projection de colonnes** : ne lire que quelques colonnes réduit fortement l'I/O, car les colonnes non lues ne sont pas décodées.
- **Predicate pushdown** : les statistiques min/max par row group permettent d'ignorer des blocs entiers pour un filtre de date, de symbole ou de prix.
- **Compression et encodage** : dictionary encoding pour les faibles cardinalités (symbole, venue, type), RLE/delta pour les entiers, zstd pour un bon compromis taille/vitesse. L'encodage est choisi par colonne ; testez le ratio réel sur vos données.
- **Immutabilité et évolution** : un Parquet ne se met pas à jour en place ; une correction crée un nouveau fichier ou une nouvelle version de table. Ajouter une colonne nullable reste lisible, changer un type ou renommer casse les lecteurs.

Les statistiques min/max peuvent être peu utiles sur les chaînes à forte cardinalité ; pour les requêtes par instrument, un tri ou un partitionnement est souvent plus efficace qu'un index secondaire. Parquet ne garantit pas l'ordre de lecture : triez explicitement si l'ordre temporel est critique.

### Partitionnement, layout et formats de table

Le **partitionnement** découpe les données sur disque selon des valeurs (date, venue, heure, symbole). Il accélère les requêtes en limitant les fichiers lus (partition pruning) et facilite la rétention (suppression d'une partition). Mais il a un coût : chaque combinaison de valeurs crée un répertoire et des fichiers ; un partitionnement par symbole sur des milliers d'instruments produit des milliers de petits fichiers et ralentit les lectures analytiques globales. Les schémas courants sont :

- **Par date** : simple, adapté à la rétention et aux requêtes par journée. Pour un volume élevé, ajouter éventuellement l'heure ou un hash de partition.
- **Par date + venue** : utile pour comparer les venues et isoler les incidents d'un flux.
- **Par date + symbole** : pratique pour les requêtes par instrument, mais attention au nombre de fichiers et à la compaction ; souvent réservé aux instruments très liquides ou à un stockage spécialisé.
- **Par hash/bucket** : répartit uniformément les gros volumes pour le parallélisme, au prix de requêtes par instrument moins localisées.

Un **format de table** (Delta, Iceberg, Hudi) ajoute métadonnées transactionnelles, snapshots, évolution de schéma et time travel, mais impose aussi compaction et gestion des snapshots. Pour un stockage analytique simple, un layout Hive `date=YYYY-MM-DD/venue=.../*.parquet` avec compaction planifiée suffit ; pour des mises à jour, suppressions réglementaires ou lectures concurrentes, un format de table est préférable.

Définissez la **rétention** par type de donnée et par obligation légale. Le stockage froid réduit le coût mais augmente la restauration : testez le RTO/RPO. Ne supprimez une partition que si les agrégats dérivés et preuves d'audit sont conservés ou reconstructibles.

### Kafka : topics, clés, offsets et garanties

Kafka est un **journal distribué** partitionné et répliqué. Un topic est découpé en **partitions** ; chaque partition est un log ordonné et immuable, identifié par un **offset** croissant. Les producteurs écrivent à la fin, les consommateurs lisent à leur rythme et committent leur offset. Les choix de conception structurants sont :

- **Clé de message** : détermine la partition. `instrument_id` garantit l'ordre par instrument mais peut créer des partitions chaudes ; `event_id` répartit la charge mais impose un réordonnancement côté consommateur.
- **Partitions et réplication** : le nombre de partitions fixe le parallélisme ; `replication.factor ≥ 3`, `min.insync.replicas ≥ 2` et `acks=all` évitent la perte de messages acquittés, contrairement à `acks=1`.
- **Idempotence producteur** : `enable.idempotence=true` supprime les doublons de retry producteur, pas l'exactly-once de bout en bout vers un sink externe.
- **Consommation** : un consumer group répartit les partitions ; committer avant le traitement peut perdre, committer après peut dupliquer. Choisissez explicitement et rendez le traitement idempotent.
- **Rétention et compaction** : `retention.ms`/`bytes` pour les flux ; `cleanup.policy=compact` garde la dernière valeur par clé pour les états. Un topic compacté ne garantit pas l'ordre global.
- **Lag et backpressure** : surveillez le lag par partition, les erreurs de désérialisation et les rebalances ; un lag croissant est un incident.

Le **gabarit de topic** documente nom, clé, schéma, partitions, réplication, rétention, compaction, propriétaire et SLO de fraîcheur.

### Exactly-once, at-least-once et déduplication

Les garanties de livraison se raisonnent **de bout en bout**, pas composant par composant. Un producteur Kafka idempotent + des transactions Kafka + un consommateur qui écrit dans Kafka avec `read_committed` peuvent donner un exactly-once **à l'intérieur de Kafka**. Mais dès que vous écrivez dans un système externe (base, Parquet, API), vous devez rendre cette écriture idempotente ou transactionnelle avec l'offset.

| Garantie | Comportement en cas de panne | Risque | Usage typique |
| --- | --- | --- | --- |
| At-most-once | Commit avant traitement | Perte de messages | Métriques, données tolérantes à la perte |
| At-least-once | Traitement puis commit | Doublons | Flux d'ordres avec déduplication applicative |
| Exactly-once (Kafka) | Transactions + offsets dans la transaction | Complexité, limites de sink | Pipeline Kafka → Kafka |
| Exactly-once effectif | Déduplication par clé stable côté sink | Besoin d'un identifiant unique et d'un stockage d'état | Ticks, exécutions, états de compte |

Pour les ticks, l'approche pragmatique est : producteur idempotent, consommation at-least-once, déduplication par `event_id` à l'écriture (clé primaire ou upsert), puis contrôle des compteurs. Pour les ordres et positions, l'idempotence doit être **forte et persistante** : un fill dupliqué fausse position et PnL.

Les **transactions** Kafka exigent `isolation.level=read_committed`, des offsets commités dans la transaction et un sink idempotent ou transactionnel. Testez le crash entre production, commit et écriture sink : un exactly-once non testé est souvent un at-least-once déguisé.

### Replay et reproductibilité

Le **replay** consiste à rejouer un journal d'événements pour reconstruire un état, tester une stratégie ou corriger un pipeline. Il exige :

1. **Journal brut conservé** : messages originaux avec leur schéma, leur source, leur séquence et leurs timestamps. Un journal qui ne conserve que des agrégats ne permet pas de rejouer les décisions.
2. **Transformations déterministes** : même entrée, code et référentiel ⇒ même sortie. Évitez l'heure courante, les `Set` non ordonnés, l'aléatoire non seedé et les appels réseau non enregistrés.
3. **Versions figées** : schéma, code, référentiel et paramètres ; le lineage doit retrouver ces versions par date.
4. **Isolation** : le replay doit écrire dans un environnement séparé (topic, table, dossier) pour ne pas polluer la production ni les agrégats officiels.
5. **Contrôles de cohérence** : comparer les sorties rejouées aux sorties historiques (checksums, nombre d'événements, agrégats, positions) et expliquer les écarts.

Un **event sourcing** bien mis en œuvre stocke les événements comme source de vérité et reconstruit les vues par projection. C'est puissant pour l'audit et le replay, mais coûteux en stockage et en discipline de schéma. Pour les ticks de marché, le journal brut + des tables dérivées versionnées offre souvent un bon compromis : le brut garantit la reproductibilité, les dérivés accélèrent les requêtes.

## 5.1 Schéma, qualité et rejeu

La **qualité** des données est un contrôle de premier ordre : séquences, doublons, prix nuls, quantités négatives, timestamps dans le futur, gaps, incohérences de symbole. Un pipeline qui stocke tout sans validation stocke aussi les erreurs. Ajoutez des métriques de qualité et un quarantine pour les événements rejetés.

Le **VWAP** (*Volume-Weighted Average Price*) est la moyenne des prix pondérée par les quantités : `Σ(prix × quantité) / Σ(quantité)`. Il sert de référence d'exécution, mais il dépend de la fenêtre, de la source et du type d'événement. Documentez la définition et les filtres.

### Qualité des données : dimensions, règles et quarantaine

La qualité se contrôle sur six dimensions : **complétude** (champs obligatoires présents, aucune journée manquante), **validité** (types, plages, enums), **unicité** (pas de doublon d'`event_id`), **fraîcheur** (âge par rapport à l'événement), **cohérence** (spread non croisé, séquence continue, quantité cohérente) et **exactitude** (correspondance avec une source de référence ou un échantillon). Chaque règle doit avoir un identifiant, une expression exécutable, une sévérité (`warn`, `reject`, `quarantine`) et une action documentée.

Les violations ne sont jamais supprimées silencieusement : routez-les vers une **quarantaine** avec message brut, règle et contexte (topic, partition, offset, timestamp). Surveillez son volume et traitez les causes racines. Pour une anomalie non bloquante, flaguez l'événement plutôt que de l'écarter, afin de ne pas fausser volumes et VWAP sans le documenter.

### VWAP et agrégats : définitions, fenêtres et pièges

Le **VWAP** est `Σ(prix × quantité) / Σ(quantité)` sur un ensemble d'événements et une fenêtre donnés. Il faut préciser : le type d'événements inclus (trades exécutés uniquement, quotes, trades hors carnet, enchères), la fenêtre (session, horaire, rolling, par instrument), les filtres (devise, venue, blocs, corrections), la source et l'unité de prix. Un VWAP calculé sur des **quotes** mesure un prix moyen affiché, pas un prix exécutable ; il ne doit pas être comparé directement à un VWAP de trades.

| Variante | Événements | Usage | Piège |
| --- | --- | --- | --- |
| VWAP session | Trades de la journée | Benchmark de participation | Horaires de session et enchères à définir |
| VWAP fenêtré | Trades sur N minutes | Suivi intraday | Fenêtre glissante et bord de journée |
| VWAP venue | Trades d'une seule venue | Comparaison de qualité | Fragmentation non représentée |
| VWAP consolidé | Trades multi-venues | Référence globale | Doublons inter-venues, latence |
| Midpoint VWAP | Quotes mid | Étude de microstructure | Pas un prix exécutable |
| TWAP | Prix moyen temporel | Exécution régulière | Ignore le volume, biais en marché directionnel |

Choisissez le **timestamp** de rattachement : événementiel (`exchange_ts`) pour refléter le marché, ou réception (`receive_ts`) pour mesurer ce que votre système a vu. Les deux donnent des VWAP différents en cas de latence ou de retard. Documentez le traitement des **trades tardifs** (late reports), des **corrections** et des **annulations** : un trade corrigé après coup doit-il être réintégré, remplacer l'ancien, ou être exclu ? Sans politique explicite, deux calculs du même VWAP divergent.

### Séries temporelles, temps événementiel et agrégats

Les données de marché sont des **séries temporelles irrégulières** : les événements arrivent à des instants arbitraires, parfois en rafale, parfois hors ordre. Les agrégats (barres OHLCV, VWAP par minute, compteurs) doivent distinguer le **temps événementiel** (timestamp de la venue) du **temps de traitement** (timestamp d'ingestion). Un agrégat calculé sur le temps de traitement est reproductible côté système mais pas côté marché ; un agrégat événementiel est plus fidèle mais sensible aux événements tardifs.

Utilisez des **watermarks** ou une tolérance pour décider qu'une fenêtre est complète, et permettez son recalcul si un événement tardif arrive. Pour les jointures entre flux, utilisez une jointure **as-of** sur le timestamp événementiel avec tolérance documentée. Stockez en UTC, convertissez à l'affichage et utilisez un calendrier de marché explicite (sessions, demi-journées, fériés, changements d'heure). Une seule unité de durée (nanosecondes) par colonne.

### Rétention, coûts et tiering

Le coût du stockage dépend du volume brut, de la compression, de la réplication, des index, des snapshots et des lectures. Réduisez-le par la **compression** (zstd), le **partitionnement** (pruning), la **déduplication**, la **compaction** des petits fichiers et le **tiering** : données chaudes sur stockage rapide, données tièdes sur stockage objet, archives froides pour la conformité. Chaque niveau a un coût de restauration et une latence de lecture ; un archive mal indexé peut coûter plus cher en temps d'exploitation qu'en stockage.

Définissez la rétention par type de donnée et par obligation. La suppression doit être **prouvable** (politique, journal, vérification). Évitez la duplication d'un même tick dans plusieurs couches ; le lineage et un catalogue indiquent quoi supprimer sans casser les dépendances.

### Évolution de schéma, lineage et gouvernance

Un **registre de schémas** (par exemple compatible Avro/Protobuf/JSON Schema) impose des règles de compatibilité : **backward** (un nouveau lecteur lit les anciens messages), **forward** (un ancien lecteur lit les nouveaux messages), **full** (les deux). En pratique, ajoutez des champs optionnels avec valeur par défaut, ne supprimez pas un champ sans période de dépréciation, ne changez pas le type d'un champ existant, et versionnez les énumérations de manière additive. Pour Parquet, le schéma est porté par le fichier ; un catalogue de tables et une politique de migration guident les lecteurs.

Le **lineage** relie chaque table à ses sources, transformations et versions de code : d'où vient ce chiffre, quel changement l'a affecté, que rejouer après correction ? Le **catalogue** documente propriétaire, schéma, sensibilité, fréquence, SLO et contacts. Classez, minimisez et tracez l'accès aux données personnelles ; une donnée de marché peut aussi révéler positions ou stratégies et mérite le même contrôle d'accès.

## 5.2 TP 5 — Écrire, relire et agréger des ticks

**Objectif** : créer un DataFrame de ticks, l'écrire en Parquet partitionné, le relire et calculer un VWAP par symbole.

```python
from __future__ import annotations

import tempfile
from pathlib import Path

import pandas as pd


ticks = pd.DataFrame(
    [
        {"date": "2026-12-24", "symbol": "AAPL", "price_cents": 10_010, "qty": 100},
        {"date": "2026-12-24", "symbol": "AAPL", "price_cents": 10_020, "qty": 50},
        {"date": "2026-12-24", "symbol": "AAPL", "price_cents": 10_015, "qty": 200},
        {"date": "2026-12-24", "symbol": "MSFT", "price_cents": 20_000, "qty": 10},
        {"date": "2026-12-24", "symbol": "MSFT", "price_cents": 20_010, "qty": 20},
    ]
)
ticks["notional_cents"] = ticks["price_cents"] * ticks["qty"]
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "ticks"
    ticks.to_parquet(path, partition_cols=["date"], compression="zstd", index=False)
    loaded = pd.read_parquet(path)
    partitions = sorted(p.name for p in path.iterdir())
    print(f"lignes={len(loaded)} partitions={partitions}")
    print(f"colonnes={list(loaded.columns)}")
    agg = loaded.groupby("symbol").agg(
        ticks=("qty", "size"),
        qty=("qty", "sum"),
        notional_cents=("notional_cents", "sum"),
    )
    agg["vwap"] = agg["notional_cents"] / agg["qty"] / 100
    for symbol, row in agg.iterrows():
        print(
            f"{symbol}: ticks={int(row['ticks'])} qty={int(row['qty'])} "
            f"vwap={row['vwap']:.4f}"
        )
```

**Travail demandé** :

1. Pourquoi un tick doit-il avoir un timestamp de venue et un timestamp de réception ? Lequel utilisez-vous pour le VWAP ?
2. Ajoutez un identifiant d'événement et dédupliquez les ticks. Quelles garanties de Kafka devez-vous choisir ?
3. Le partitionnement par symbole crée des milliers de petits fichiers. Quelles alternatives et quels compromis ?
4. Un prix négatif et un timestamp futur apparaissent. Où placez-vous les contrôles : producteur, consommateur, stockage ou requête ?
5. Pourquoi le VWAP calculé sur des ticks de trade diffère-t-il d'un VWAP calculé sur des quotes ?

**Résultat attendu** : `lignes=5 partitions=['date=2026-12-24']`, les colonnes incluent `notional_cents`, puis `AAPL: ticks=3 qty=350 vwap=100.1429` et `MSFT: ticks=2 qty=30 vwap=200.0667`. Les valeurs exactes dépendent de la définition du VWAP et de la fenêtre.

### Complément — déduplication, quarantaine et VWAP reproductible

```python
from __future__ import annotations

import pandas as pd

raw = pd.DataFrame(
    [
        {"event_id": "E1", "symbol": "AAPL", "price_cents": 10_010, "qty": 100, "ts": "2026-12-24T15:00:00Z"},
        {"event_id": "E1", "symbol": "AAPL", "price_cents": 10_010, "qty": 100, "ts": "2026-12-24T15:00:00Z"},
        {"event_id": "E2", "symbol": "AAPL", "price_cents": 10_020, "qty": 50, "ts": "2026-12-24T15:00:01Z"},
        {"event_id": "E3", "symbol": "MSFT", "price_cents": -20_000, "qty": 10, "ts": "2026-12-24T15:00:01Z"},
        {"event_id": "E4", "symbol": "MSFT", "price_cents": 20_000, "qty": 0, "ts": "2026-12-24T15:00:02Z"},
        {"event_id": "E5", "symbol": "AAPL", "price_cents": 10_015, "qty": 200, "ts": "2026-12-25T10:00:00Z"},
        {"event_id": "E6", "symbol": "MSFT", "price_cents": 20_010, "qty": 20, "ts": "2026-12-24T15:00:03Z"},
        {"event_id": "E7", "symbol": "MSFT", "price_cents": 20_000, "qty": 10, "ts": "2026-12-24T15:00:04Z"},
    ]
)
raw["ts"] = pd.to_datetime(raw["ts"], utc=True)
reference = pd.Timestamp("2026-12-24T16:00:00Z")

is_duplicate = raw.duplicated(subset=["event_id"], keep="first")
is_bad_price = raw["price_cents"] <= 0
is_bad_qty = raw["qty"] <= 0
is_future = raw["ts"] > reference
invalid_mask = is_duplicate | is_bad_price | is_bad_qty | is_future

clean = raw[~invalid_mask].copy()
quarantine = raw[invalid_mask].copy()
clean["notional_cents"] = clean["price_cents"] * clean["qty"]
vwap = (
    clean.groupby("symbol")
    .agg(ticks=("event_id", "count"), qty=("qty", "sum"), notional_cents=("notional_cents", "sum"))
    .assign(vwap=lambda df: df["notional_cents"] / df["qty"] / 100)
)
print(f"bruts={len(raw)} valides={len(clean)} quarantaine={len(quarantine)}")
print(f"raisons_quarantaine={ {'doublon': int(is_duplicate.sum()), 'prix': int(is_bad_price.sum()), 'qty': int(is_bad_qty.sum()), 'futur': int(is_future.sum())} }")
for symbol, row in vwap.iterrows():
    print(f"{symbol}: ticks={int(row['ticks'])} qty={int(row['qty'])} vwap={row['vwap']:.4f}")
```

**Lecture** : `E1` est dédoublonné sur `event_id`, `E3` et `E4` sont rejetés pour prix et quantité invalides, `E5` pour timestamp futur. Le calcul sur les seuls événements valides donne un VWAP reproductible ; en production, la quarantaine doit être persistée avec le motif et le message brut, et la règle de timestamp futur doit utiliser une tolérance d'horloge explicite plutôt qu'une égalité stricte.

### Lecture pas à pas du TP 5, du rejeu et du VWAP

| Étape / calcul | Ce qu'elle fait | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| Normalisation | Convertit les prix en cents et calcule `notional_cents = prix_cents × quantité` | Colonne `notional_cents` présente | Faire les calculs en flottant et perdre l'exactitude au centime |
| Partitionnement | Écrit les ticks sous `date=AAAA-MM-JJ` | `lignes=5`, `partitions=['date=2026-12-24']` | Partitionner par tick ou par seconde crée une multitude de petits fichiers |
| Écriture Parquet | Enregistre un fichier immuable avec schéma et types explicites | Cinq lignes relues sans perte | Modifier le fichier sur place ou changer les unités sans versionner |
| Relecture filtrée | Ne lit que les colonnes et partitions utiles | Mêmes ticks que ceux écrits | Oublier que lire tout le fichier peut dominer le temps de calcul |
| Agrégat VWAP | Somme `prix × quantité` divisée par la quantité totale, par symbole | `AAPL: ticks=3 qty=350 vwap=100.1429`, `MSFT: ticks=2 qty=30 vwap=200.0667` | Définir la fenêtre après coup, ignorer les doublons ou arrondir trop tôt |
| Qualité / quarantaine | Rejette les ticks sans séquence, timestamp ou prix valide | Enregistrements invalides isolés, compteur d'anomalies | Supprimer silencieusement une ligne invalide fausse les volumes |
| Rejeu | Relit le fichier avec le même code et la même version de schéma | Résultat identique au premier calcul | Dépendre de l'ordre d'arrivée ou d'une horloge locale |

Dans le complément, testez la déduplication avec un identifiant stable `(venue, symbole, séquence, type)` et vérifiez que le VWAP reste identique après réingestion du même lot. Un agrégat financier doit toujours indiquer sa définition, sa fenêtre, son unité et la version des données utilisées.

### Dépannage

- **Parquet illisible** : version de schéma, type incompatible, fichier corrompu ou partition sans fichier.
- **Doublons** : absence d'identifiant, retry producteur ou consommateur qui ne déduplique pas.
- **VWAP faux** : filtre d'événements incorrect, quantité nulle, prix en unités différentes ou fenêtre mal définie.

## 5.3 Quiz

1. Quels champs minimaux composer un tick ?
2. Pourquoi Parquet est-il adapté au rejeu ?
3. Quelles garanties Kafka choisir pour un flux d'ordres ?
4. Pourquoi les petits fichiers sont-ils un problème ?
5. Comment documenter un VWAP pour qu'il soit reproductible ?

> **À retenir**
> Un tick est un **événement versionné et horodaté**. Le stockage doit préserver le schéma, la séquence et la source ; le streaming doit choisir explicitement ses garanties. Un agrégat n'est reproductible que si sa définition et ses filtres le sont.

# Module 6 — Temps et latence de bout en bout

> **Objectifs**
>
> - Décomposer une latence tick-to-trade et round-trip avec des timestamps cohérents.
> - Éviter les pièges de mesure : horloges différentes, coordinated omission, warm-up, queue.
> - Définir des SLI/SLO de latence et des alertes utiles pour le trading.
> - Réaliser le TP 6 : calculer les latences par étage et les percentiles.

**Durée** : 4 h 30 · **Prérequis** : modules 1 à 5 · **TP associé** : TP 6.

## 6.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 5, savoir calculer une moyenne et un percentile, lire un timestamp et convertir µs/ms. Les notions de charge ouverte et de coordinated omission sont définies ici.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Tick-to-trade | Temps entre réception d'un tick et envoi d'un ordre | Mesure le chemin de décision complet, pas l'exécution chez la venue |
| Tick-to-ack | Temps entre réception du tick et accusé de l'ordre | Inclut l'aller-retour réseau et l'attente de la venue |
| Round-trip | Temps entre envoi d'un ordre et réception de l'accusé/exécution | Utile pour la session d'ordres, distinct du tick-to-trade |
| Ingestion | Temps entre arrivée réseau et disponibilité dans le système | Localise le coût du kernel, du décodage et du carnet |
| Domaine d'horloge | Ensemble d'horloges synchronisées entre elles (même source/domaine PTP) | Soustraire deux timestamps de domaines différents mesure un offset |
| PTP / NTP | Synchronisation fine (µs–ns) sur LAN / générale (ms) | Conditionne la validité de toute latence de bout en bout |
| Charge ouverte / fermée | Émission à cadence imposée / attente de réponse avant la suivante | La charge fermée sous-estime la latence quand le système ralentit |
| Coordinated omission | Omission des requêtes qui auraient dû partir pendant une pause | Supprime artificiellement les pires latences du p99 |
| Warm-up | Période de montée en charge avant mesure | Évite de mesurer le démarrage des caches, JIT et connexions |
| Histogramme / p50 / p99 / p999 | Distribution des latences et ses percentiles | La moyenne cache les événements rares qui coûtent de l'argent |
| SLI / SLO / budget d'erreur | Indicateur / objectif / marge de dépassement tolérée | Transforme un chiffre en alerte et en décision d'exploitation |
| Saturation / file | Système qui n'absorbe plus la charge / attente avant service | Le p99 explose avant la moyenne quand la file s'allonge |
| Little | `L = λ × W` : éléments en système = débit × temps moyen | Vérifie la cohérence entre débit, concurrence et latence mesurée |

### Schéma : décomposer sans mélanger les horloges

```text
venue t_v --(propagation)--> NIC t_rx -> kernel -> app t_start
                                                   |
                                            décision + carnet + risk
                                                   v
                                             app t_send -> NIC Tx -> venue t_ack
tick-to-trade = t_send - t_rx         (même domaine d'horloge requis)
tick-to-ack   = t_ack  - t_rx         (venue incluse, autre domaine !)
round-trip    = t_ack  - t_send
ingestion     = t_start - t_rx        (kernel + décodage + file)

chaque flèche peut contenir une file ; mesurez le p99 par étage, pas seulement le total
```

> **En production / hedge fund** — Les SLO sont définis par flux et par stratégie : un p99 tick-to-trade, un p99 tick-to-ack et un taux de dépassement avec fenêtre d'évaluation. Les métriques sont collectées en charge ouverte avec des timestamps d'émission planifiés et des histogrammes ; les alertes se déclenchent sur la consommation du budget d'erreur, pas sur un pic isolé. Toute comparaison entre deux machines exige de documenter le domaine d'horloge et la source de timestamp.
>
> **Erreur de débutant** — Comparer le tick-to-trade d'une machine à l'ack d'une autre sans convertir les horloges, ne regarder que la moyenne, ou mesurer avec un client qui attend la réponse avant d'envoyer. Un p99 calculé sur un mélange de charges (ouverture, clôture, volatilité) ne représente aucun régime réel.
>
> **À savoir expliquer** — La différence entre tick-to-trade, tick-to-ack et round-trip, pourquoi un timestamp matériel et un timestamp applicatif ne se soustraient pas sans conversion, et comment une charge ouverte corrige le coordinated omission. Expliquez aussi comment un SLO et un budget d'erreur se traduisent en alerte.

La **latence tick-to-trade** est le temps entre la réception d'un tick de marché et l'envoi de l'ordre. Elle se décompose en : réception, décodage, mise à jour du carnet, décision, contrôles de risque, sérialisation et envoi. Le **round-trip** ajoute l'aller-retour vers la venue et l'accusé. Le **tick-to-ack** inclut l'attente de l'accusé. Ces métriques ne sont pas interchangeables : un tick-to-trade de 50 µs avec un round-trip de 2 ms ne signifie pas que l'ordre est exécuté en 50 µs.

Les **horloges** doivent être cohérentes. Utilisez PTP/NTP, un timestamp matériel à la réception et un timestamp applicatif au moment de la décision. Si les timestamps viennent de machines différentes, convertissez-les ou mesurez des segments séparés. Un timestamp de venue et un timestamp local ne sont pas dans le même domaine ; leur différence inclut l'offset d'horloge, pas seulement la latence.

La **mesure** doit inclure les files et les attentes. Un générateur qui attend la réponse avant d'envoyer la suivante sous-estime la latence (charge fermée). Le **coordinated omission** se produit quand les événements qui auraient dû être émis pendant une pause ne sont pas comptés. Utilisez des timestamps d'émission planifiés, une charge ouverte et des histogrammes.

Le **warm-up** (caches, JIT, connexions, carnets) doit être séparé de la mesure. Les premiers messages sont souvent plus lents ; les inclure dans le p99 peut être trompeur, mais les ignorer peut masquer un problème de démarrage. Mesurez les deux : démarrage et régime stable. Définissez la fenêtre, le percentile, la charge et la topologie.

### Décomposition fine et conventions de mesure

Pour éviter les comparaisons invalides, fixez une convention de mesure et nommez chaque point de capture. Une décomposition exploitable utilise au minimum : `t_venue` (horodatage de la venue ou du flux), `t_nic` (horodatage matériel à la réception, si disponible), `t_rx` (réception applicative), `t_decoded` (message décodé et validé), `t_book` (carnet mis à jour), `t_decision` (stratégie satisfaite), `t_risk` (contrôles pré-trade terminés), `t_sent` (écriture socket réussie), `t_ack` (accusé de la venue) et `t_fill` (exécution). Les latences par étage sont les différences entre points adjacents ; la latence de bout en bout est la différence entre le point de départ et le point final choisis.

| Segment | Formule | Ce qu'il contient | Piège fréquent |
|---|---|---|---|
| Ingestion | `t_rx - t_nic` | démultiplication, copie, réveil de l'application | timestamps noyau désactivés ou horloge non matérielle |
| Décodage | `t_decoded - t_rx` | parsing, validation de schéma, allocation | allocations et GC dans le chemin chaud |
| Carnet | `t_book - t_decoded` | recherche d'instrument, application, tri | copie complète du carnet ou lock global |
| Décision | `t_decision - t_book` | calcul de signal, lecture de référence | rafraîchissement de configuration à chaud |
| Pré-trade | `t_risk - t_decision` | limites, position projetée, débit | appel réseau synchrone ou cache froid |
| Sortie | `t_sent - t_risk` | sérialisation, file, écriture socket | batching, Nagle, contrôle de congestion |
| Aller venue | `t_ack - t_sent` | propagation, moteur, file venue, réponse | comparer un ack FIX à un ack multicast |
| Exécution | `t_fill - t_ack` | mise en attente, matching, publication | confondre accusé et exécution |

Un `tick-to-trade` s'arrête à l'écriture socket ou à la sortie du processus selon la convention ; documentez laquelle. Un `tick-to-ack` inclut l'aller-retour réseau, la file d'entrée de la venue et le temps de traitement de la venue. Un `round-trip` se mesure idéalement avec une sonde de latence vers la venue ou un timestamp matériel de boucle ; il ne se déduit pas d'un `tick-to-trade`. Un `cancel-to-ack` et un `replace-to-ack` sont des SLI distincts : l'annulation est souvent plus critique que l'envoi, car elle limite l'exposition.

Ne sommez jamais des percentiles : `p99(A+B) != p99(A) + p99(B)`. Les queues peuvent être corrélées (un pic de charge ralentit plusieurs étages simultanément) ou décorrélées (la queue d'un étage est absorbée par un tampon en aval). Pour présenter une latence de bout en bout, mesurez directement la distribution complète sur le même échantillon, ou conservez les histogrammes par étage et recomposez la distribution si vous stockez les événements corrélés par identifiant. Présentez toujours le couple `(médiane, p99)` voire `(p50, p99, p99.9, max)` avec le nombre d'événements et la charge. Une moyenne de 60 µs avec un p99.9 de 3 ms peut être inacceptable pour une stratégie sensible à la queue, alors qu'une moyenne de 90 µs avec un p99.9 de 150 µs peut être acceptable.

### Domaines d'horloge, PTP et incertitude

Trois horloges coexistent : l'horloge murale (`CLOCK_REALTIME`, UTC, sujette aux sauts NTP et aux secondes intercalaires), l'horloge monotone (`CLOCK_MONOTONIC`, parfaite pour mesurer des durées sur une même machine) et l'horloge matérielle du NIC (PHC, souvent PTP). Sur une même machine, mesurez les durées avec l'horloge monotone pour éviter les sauts ; pour corréler avec des événements externes, utilisez un timestamp matériel et une source PTP.

Un timestamp de venue et un timestamp local appartiennent à deux domaines. La différence `t_local - t_venue` vaut `latence_vraie + (C_local - C_venue)` ; sans borne sur l'offset, elle n'est pas interprétable. Avec PTP, l'offset résiduel typique est de l'ordre de quelques centaines de nanosecondes à quelques microsecondes selon le réseau, les commutateurs et la charge. Si votre SLO est de 100 µs, un offset non borné de 2 ms rend la mesure inutile. Bornes l'incertitude : si `|offset| <= e` et `|skew| <= s`, la latence vraie appartient à `[mesure - e - s, mesure + e + s]`. Documentez `e`, la qualité de synchronisation et la date de dernière synchronisation.

PTP (IEEE 1588) utilise un grandmaster, des messages `Sync`/`Follow_Up`, `Delay_Req`/`Delay_Resp` et, en mode transparent ou boundary clock, des commutateurs qui compensent le temps de traversée. Les points à contrôler : profil PTP, domaine, priorité du grandmaster, redondance des sources, holdover en cas de perte de grandmaster, dérive de l'oscillateur en ppm, et horodatage matériel à la réception (les piles logicielles ajoutent de la gigue et de la latence de file). Une dérive de 10 ppm produit 36 ms par heure ; une dérive de 100 ppb produit 0,36 ms par heure. Activez la surveillance de l'offset et de la fréquence, et alertez avant que l'incertitude ne dépasse le budget de mesure.

Pour mesurer l'ingestion sans mélanger les domaines, stockez `t_nic` (matériel), `t_rx` (applicatif) et `t_venue` avec leur domaine d'horloge et l'offset mesuré au moment de l'événement. Calculez `t_rx - t_nic` localement (même domaine), puis `t_venue -> t_nic` uniquement si vous avez une borne d'offset ; sinon présentez la latence d'ingestion locale et la latence réseau comme deux segments distincts avec leur incertitude. Marquez les échantillons dont l'offset dépasse le seuil comme invalides plutôt que de les moyenner. En stockage analytique (Parquet, entrepôt), conservez le domaine, la source et la qualité de l'horodatage ; un timestamp sans domaine est une dette de mesure.

### Charge ouverte, coordinated omission et histogrammes

Un générateur en **charge fermée** attend la fin d'une requête avant d'émettre la suivante. Si le système ralentit, le générateur ralentit aussi : le nombre d'événements en attente diminue, et la latence mesurée exclut l'effet d'accumulation. Un générateur en **charge ouverte** émet selon un calendrier indépendant de la réponse, comme le marché réel. La latence correcte d'un événement est `t_completion - t_scheduled`, pas `t_completion - t_actual_start`. Le **coordinated omission** apparaît quand les événements planifiés pendant une pause ne sont jamais comptés ou sont comptés avec un départ décalé. Exemple : un flux planifié toutes les 1 ms subit une pause de 100 ms ; 100 événements sont dus pendant la pause. Un générateur naïf n'en enregistre qu'un ou aucun, et sous-estime massivement le p99.

Les remèdes sont mécaniques : horloge de planification, file d'événements due par timestamp, correction explicite par `t_scheduled`, charge ouverte contrôlée, et histogrammes qui conservent la queue. Un histogramme à buckets fixes ou logarithmiques (HdrHistogram, t-digest) permet de fusionner des fenêtres et des hôtes sans moyenne de percentiles. Choisissez la précision en fonction du SLO : des buckets de 1 µs sous 1 ms, puis logarithmiques au-delà, avec un maximum enregistré et un compteur de dépassements. Ne tronquez pas les queues avec un `reservoir sampling` : un échantillon aléatoire de 1 000 événements perd les rares pauses de 200 ms qui intéressent justement le trading. Pour les mesures exactes sur de petits volumes, triez ; pour les volumes élevés, exportez des histogrammes versionnés et mergez-les.

```python
from __future__ import annotations

import math


def percentile(values: list[int], q: float) -> int:
    ordered = sorted(values)
    index = math.ceil(q / 100 * len(ordered)) - 1
    return ordered[max(0, index)]


scheduled = [i * 1_000 for i in range(200)]
completed: list[int] = []
for i, s in enumerate(scheduled):
    if 5 <= i < 15:
        completed.append(105_000 + (i - 5) * 1_000)
    elif i >= 15:
        completed.append(max(s + 1_000, 115_000 + (i - 15) * 100))
    else:
        completed.append(s + 1_000)

corrected = [c - s for s, c in zip(scheduled, completed)]
naive = [completed[i] - completed[i - 1] for i in range(1, len(completed))]
print(f"n={len(corrected)} p50_corrige={percentile(corrected, 50)} p99_corrige={percentile(corrected, 99)}")
print(f"n={len(naive)} p50_naif={percentile(naive, 50)} p99_naif={percentile(naive, 99)}")
print(f"evenements_omettables={sum(1 for v in corrected if v > 10_000)}")
```

Ce bloc montre l'écart entre une mesure corrigée par le temps planifié et une mesure naïve qui ne voit la pause qu'à travers l'espacement des réponses. En production, exportez à la fois le nombre d'événements planifiés, le nombre complétés, le nombre en retard et le maximum de latence : un déficit entre planifiés et complétés est un signal de saturation ou de perte.

### Warm-up, reproductibilité et protocole de test

Le **warm-up** couvre le démarrage du processus, le chargement des bibliothèques, la compilation JIT éventuelle, les fautes de page, l'ouverture des connexions, la réception du snapshot et la reconstruction du carnet. Séparez trois fenêtres : démarrage (les N premiers événements), montée en charge (ramp) et régime stable. Publiez les métriques des deux premières pour détecter les régressions de démarrage, et excluez-les explicitement du SLO de régime stable avec une justification écrite. Un système qui met 40 s à rattraper un carnet après redémarrage n'est pas prêt à trader à la première milliseconde.

Le protocole de test doit spécifier : version du code et de la configuration, taille et distribution des messages, taux et rafales, nombre de connexions, température du système, gouvernance CPU (frequency scaling, C-states, turbo), affinité IRQ et CPU, huge pages, isolation NUMA, présence d'un noyau temps réel ou d'un bypass, et coût de l'outil de mesure. Une mesure qui ajoute 20 µs de log ou de copie n'est pas une mesure du système non instrumenté. Testez avec un générateur sur une machine distincte ou des cœurs isolés, et vérifiez l'impact de la capture (tcpdump, miroir de port) sur la latence.

Répétez les essais pour estimer la variabilité : au moins cinq runs, avec intervalles de confiance ou simple étendue min/max des p99. Un p99 issu de 200 événements n'a pas la même précision qu'un p99 issu de 2 millions ; indiquez toujours `n`. Comparez les versions avec le même matériel, la même charge et la même graine de génération. Un gain de 5 µs sur un bruit de ±15 µs n'est pas démontré.

## 6.1 Définir les métriques et les SLO

Les **SLO** de latence doivent être liés à une décision métier : par exemple, 99 % des ticks traités en moins de 100 µs à la charge de référence, avec un taux d'erreur et une fraîcheur maximale. Une alerte sur le p99 sans contexte de charge produit du bruit. Ajoutez la profondeur de file, les drops, l'offset d'horloge et le taux de messages.

### Décliner les SLI, les SLO et le budget d'erreur

Un **SLI** est une mesure quantitative définie sur des événements valides : proportion de ticks traités sous `T` à la charge `L`, proportion d'accusés reçus sous `T`, fraîcheur maximale du carnet, taux de gaps non récupérés, taux de rejets techniques. Un **SLO** fixe une cible et une fenêtre sur ce SLI. Un **budget d'erreur** est le complément : un SLO de 99 % sur 30 jours autorise environ 7 h 12 min de non-conformité cumulée ; un SLO de 99,9 % autorise environ 43 min. Le budget transforme la latence en décision d'exploitation : quand il est consommé, on gèle les déploiements à risque, on renforce la capacité ou on réduit le périmètre.

| SLI | Définition | Cible exemple | Fenêtre | Signal d'alerte associé |
|---|---|---|---|---|
| Tick-to-trade | % de ticks décidés et envoyés < 100 µs | 99 % | 30 j | p99 glissant 5 min + profondeur de file |
| Tick-to-ack | % d'accusés reçus < 5 ms | 99 % | 30 j | timeout en hausse, RTT venue |
| Fraîcheur | âge du dernier tick < 250 ms en session | 99,9 % | 1 j | compteur de staleness, horloge |
| Intégrité carnet | % de séquences sans gap non résolu | 100 % | session | gap détecté, resync en cours |
| Rejets techniques | % d'ordres rejetés pour raison technique | < 0,01 % | 1 j | pic de rejets par code |
| Incertitude horloge | offset PTP absolu < 1 µs | 99,9 % | 1 j | offset, dérive, holdover |

Utilisez des alertes à **burn rate** multi-fenêtre plutôt qu'un seuil unique sur le p99 : une alerte rapide (fenêtre courte, budget consommé 14 fois plus vite que prévu) réveille l'astreinte, une alerte lente (fenêtre longue, consommation 2 fois plus vite) ouvre un ticket. Complétez par des indicateurs avancés : profondeur de file en événements et en microsecondes, temps d'attente avant décodage, taux de drops NIC, utilisation CPU par cœur, stall de GC ou d'allocation, offset PTP, débit de messages comparé au débit nominal, et nombre de symboles actifs. Un p99 stable mais une file qui croît monotone annonce une dégradation imminente.

Définissez aussi la **politique de disponibilité des données** : un carnet incomplet ne doit pas produire de décision, même si le processus est techniquement vivant. Un SLI de « ticks traités » sans contrôle de fraîcheur et d'intégrité peut rester vert alors que les stratégies tradent sur un carnet faux. Liez le SLO de latence à un SLO de correction : une latence faible sur des données erronées n'a aucune valeur.

### Capacité, saturation et loi de Little

La latence d'un système en file d'attente se dégrade non linéairement à mesure que l'utilisation approche 1. La **loi de Little** `L = λ × W` relie le nombre moyen d'éléments dans le système `L`, le débit `λ` et le temps de séjour moyen `W`. Si une passerelle traite 20 000 messages/s et que la latence moyenne tolérée est 200 µs, le nombre moyen de messages en vol est `20 000 × 0,0002 = 4`. Une file de 10 000 messages avec un débit de 20 000/s implique 500 ms d'attente, incompatible avec un SLO de 100 µs. Dimensionnez les files en fonction de la latence maximale acceptable, pas seulement de la mémoire disponible.

Un test de capacité par paliers (par exemple 25 %, 50 %, 75 %, 100 %, 125 %, 150 % de la charge cible) révèle le **genou** où la latence décolle. Au-delà, choisissez explicitement la politique : backpressure (ralentir la source), drop (jeter les mises à jour et marquer le carnet incomplet), conflation (agréger), ou dégradation du périmètre (moins de symboles). Une file non bornée transforme une surcharge en latence inacceptable et en risque de mémoire ; une file trop courte transforme la surcharge en pertes, ce qui peut être préférable si le carnet est marqué invalide. Documentez le seuil de déclenchement et le mécanisme de retour à la normale.

```python
from __future__ import annotations


def little_in_flight(rate_per_s: float, latency_us: float) -> float:
    return rate_per_s * latency_us / 1_000_000


def headroom(rate_per_s: float, capacity_per_s: float) -> float:
    return (capacity_per_s - rate_per_s) / capacity_per_s


rate = 20_000
capacity = 35_000
latency_us = 200
print(f"in_flight={little_in_flight(rate, latency_us):.2f}")
print(f"headroom={headroom(rate, capacity):.1%}")
print(f"max_backlog_events={rate * 0.0001:.1f} pour 100us")
```

La marge (« headroom ») cible usuellement au moins 30 à 50 % au-dessus du pic prévu, en tenant compte des rafales, des redémarrages et de la perte d'un nœud. La capacité doit être mesurée avec la même topologie, les mêmes règles de risque et la même distribution de messages que la production ; un débit synthétique de messages identiques surestime souvent la capacité réelle.

## 6.2 TP 6 — Latence tick-to-trade

**Objectif** : calculer les latences par étage et les percentiles à partir d'événements synthétiques.

```python
from __future__ import annotations

import math


events = [
    {"arrival": 1_000, "decoded": 1_012, "book": 1_025, "decision": 1_040, "sent": 1_058, "ack": 1_300},
    {"arrival": 2_000, "decoded": 2_015, "book": 2_030, "decision": 2_045, "sent": 2_065, "ack": 2_300},
    {"arrival": 3_000, "decoded": 3_010, "book": 3_028, "decision": 3_048, "sent": 3_062, "ack": 3_300},
    {"arrival": 4_000, "decoded": 4_030, "book": 4_060, "decision": 4_090, "sent": 4_120, "ack": 4_500},
    {"arrival": 5_000, "decoded": 5_015, "book": 5_030, "decision": 5_050, "sent": 5_070, "ack": 5_500},
]


def percentile(values: list[int], q: float) -> int:
    ordered = sorted(values)
    index = math.ceil(q / 100 * len(ordered)) - 1
    return ordered[max(0, index)]


tick_to_trade = [event["sent"] - event["arrival"] for event in events]
tick_to_ack = [event["ack"] - event["arrival"] for event in events]
ingest = [event["decoded"] - event["arrival"] for event in events]
for i, event in enumerate(events, 1):
    print(
        f"E{i}: ingestion={event['decoded'] - event['arrival']} "
        f"carnet={event['book'] - event['decoded']} "
        f"decision={event['decision'] - event['book']} "
        f"sortie={event['sent'] - event['decision']} "
        f"tick_to_trade={event['sent'] - event['arrival']}"
    )
print(
    f"ingestion_p50={percentile(ingest, 50)} "
    f"tick_to_trade_p50={percentile(tick_to_trade, 50)} "
    f"tick_to_trade_p99={percentile(tick_to_trade, 99)} "
    f"tick_to_ack_p99={percentile(tick_to_ack, 99)}"
)
```

**Travail demandé** :

1. Pourquoi le p99 du tick-to-trade et le p99 du tick-to-ack ne s'additionnent-ils pas ? Comment présenter les deux ?
2. Ajoutez un timestamp de venue et un timestamp matériel de réception. Comment calculez-vous la latence d'ingestion sans mélanger les horloges ?
3. Le p99 augmente pendant les pics de volatilité. Quelles métriques corréler : débit, profondeur de file, drops, CPU, offset PTP ?
4. Un benchmark en charge fermée affiche un p99 de 80 µs. Pourquoi est-il peut-être faux ? Comment le corriger ?
5. Proposez un SLO de latence et deux alertes qui détectent une dégradation avant le dépassement.

**Résultat attendu** : `E1` tick-to-trade 58 µs, `E2` 65 µs, `E3` 62 µs, `E4` 120 µs, `E5` 70 µs ; `ingestion_p50=15`, `tick_to_trade_p50=65`, `tick_to_trade_p99=120`, `tick_to_ack_p99=500`. Le p99 du tick-to-ack inclut l'attente de l'accusé et ne doit pas être comparé directement au tick-to-trade.

### Extension du TP — horodatage matériel et correction de queue

Pour relier les événements du TP à une mesure réaliste, ajoutez un timestamp matériel `hw` (même domaine que `arrival`) et un timestamp de venue `venue_ts` dans un domaine distinct avec un offset connu. Calculez `rx_to_hw = hw - arrival` comme latence locale d'ingestion, et `venue_to_hw = hw - venue_ts - offset` uniquement si l'offset est borné. Ajoutez ensuite des événements planifiés `scheduled` pour corriger le coordinated omission : la latence corrigée est `sent - scheduled`, pas `sent - arrival` quand `arrival` a été retardé par la file.

```python
from __future__ import annotations

import math


def percentile(values: list[int], q: float) -> int:
    ordered = sorted(values)
    index = math.ceil(q / 100 * len(ordered)) - 1
    return ordered[max(0, index)]


events = [
    {"scheduled": 0, "arrival": 8, "decoded": 20, "book": 33, "decision": 48, "sent": 66, "hw": 4, "venue_ts": -200, "offset": 0},
    {"scheduled": 1_000, "arrival": 1_012, "decoded": 1_027, "book": 1_042, "decision": 1_057, "sent": 1_077, "hw": 1_008, "venue_ts": 800, "offset": 0},
    {"scheduled": 2_000, "arrival": 2_060, "decoded": 2_090, "book": 2_120, "decision": 2_150, "sent": 2_180, "hw": 2_010, "venue_ts": 1_800, "offset": 0},
    {"scheduled": 3_000, "arrival": 3_010, "decoded": 3_025, "book": 3_040, "decision": 3_055, "sent": 3_075, "hw": 3_006, "venue_ts": 2_800, "offset": 0},
    {"scheduled": 4_000, "arrival": 4_020, "decoded": 4_035, "book": 4_050, "decision": 4_070, "sent": 4_090, "hw": 4_016, "venue_ts": 3_800, "offset": 0},
]
corrected = [e["sent"] - e["scheduled"] for e in events]
local_ingest = [e["arrival"] - e["hw"] for e in events]
venue_to_hw = [e["hw"] - e["venue_ts"] - e["offset"] for e in events]
for i, e in enumerate(events, 1):
    print(f"E{i}: local_ingest={e['arrival'] - e['hw']} venue_to_hw={e['hw'] - e['venue_ts'] - e['offset']} corrige={e['sent'] - e['scheduled']}")
print(
    f"local_ingest_p50={percentile(local_ingest, 50)} "
    f"corrige_p50={percentile(corrected, 50)} "
    f"corrige_p99={percentile(corrected, 99)} "
    f"venue_to_hw_p99={percentile(venue_to_hw, 99)}"
)
```

Le point important n'est pas la valeur exacte de ce jeu synthétique, mais la séparation des domaines : `venue_to_hw` n'est valide que si `offset` est lui-même borné et mesuré. Si l'offset est inconnu, ne l'affichez pas comme une latence ; affichez `local_ingest` et le RTT mesuré par sonde. Pour un TP plus complet, ajoutez un champ `offset_uncertainty_us` et rejetez les échantillons dont l'incertitude dépasse 20 % du SLO.

### Pièges de benchmark

| Piège | Effet | Correction |
|---|---|---|
| Charge fermée | sous-estime la queue et masque l'accumulation | charge ouverte, temps planifié |
| Moyenne de percentiles | lisse les mauvais hôtes | fusion d'histogrammes, pire hôte suivi |
| Échantillon trop petit | p99 = maximum du bruit | indiquer `n`, augmenter la durée, CI |
| Warm-up inclus | fausse le p99 vers le haut | fenêtre de warm-up séparée |
| Outil instrumenté | ajoute de la latence et de la gigue | timestamp matériel, échantillonnage |
| Taille de message fixe | ignore les rafales et gros messages | distribution réaliste, bursts |
| CPU partagé | bruit des voisins et préemptions | isolation, affinité, noyau dédié |
| Turbo/C-states | latence dépendante de la fréquence | gouverneur fixe, tests reproductibles |
| Batching | bon débit, mauvaise latence unitaire | mesurer p99 par événement et débit |
| Comparaison de versions | conditions différentes | même matériel, même charge, même graine |
| Horloge non bornée | latences négatives ou gonflées | PTP, borne d'offset, exclusion |
| Queue non mesurée | latence applicative flatteuse | file d'entrée, temps d'attente, drops |

Un benchmark doit aussi mesurer le **coût de l'outil** : exécutez une campagne avec instrumentation complète et une campagne avec échantillonnage réduit ; l'écart indique la perturbation. Pour les tests réseau, méfiez-vous des offloads, de la segmentation, de la coalescence d'interruptions et de la virtualisation : le timestamp applicatif peut précéder ou suivre la réception réelle selon la pile. Le timestamp matériel du NIC ou d'une sonde externe est la référence pour les segments réseau.

### Incident type — dégradation de latence en pic de volatilité

À 09:31:12, le p99 passe de 80 µs à 1,2 ms : débit ×2,5, file de 5 à 4 000 événements, un cœur à 99 %, drops NIC et offset PTP à 4 µs. Les ordres restent valides mais arrivent après le mouvement. Réponse : constat burn-rate, contrôle horloge/fraîcheur, identification du cœur saturé (décodage et allocations), mode dégradé borné (conflation ou réduction du périmètre), vérification du carnet et des gaps, alerte risk, puis collecte des histogrammes et post-mortem. Causes probables : rafale CPU, allocations, file non bornée, batching aval, perte multicast. Mitigation réversible et corrections structurelles : budget CPU par étage, structures sans allocation, files bornées avec politique de drop, alertes sur file et débit, tests de rafales et replay au runbook.

### Lecture pas à pas du TP 6 et des percentiles

| Étape / calcul | Ce qu'elle fait | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| Décomposition d'un événement | Soustrait le timestamp de tick de chaque étape (ingestion, décision, envoi) | `E1=58 µs`, `E2=65 µs`, `E3=62 µs`, `E4=120 µs`, `E5=70 µs` | Soustraire deux horloges de domaines différents produit une latence négative |
| Ingestion | Mesure le temps entre réception NIC et disponibilité dans l'application | `ingestion_p50=15 µs` | Inclure ou exclure la file applicative sans le dire |
| Tick-to-trade | Additionne décision, risk et sérialisation jusqu'à l'envoi | `tick_to_trade_p50=65 µs`, `p99=120 µs` | Prendre la moyenne ou comparer des fenêtres de trafic différentes |
| Tick-to-ack | Ajoute l'aller-retour venue et l'attente de l'accusé | `tick_to_ack_p99=500 µs` | Le comparer directement au tick-to-trade : il contient un autre chemin |
| Percentiles | Trie les durées et calcule p50/p99 | Le p99 de E4 (`120 µs`) domine le p50 | Un percentile ne s'additionne pas entre étages ni entre machines |
| Correction de queue | Ajoute l'attente entre réception et début de traitement | Latence corrigée supérieure à la latence de service | Oublier le coordinated omission dans un générateur fermé |
| Horodatage matériel / warm-up | Vérifie le point de capture et la stabilité des premiers événements | Mesure reproductible après montée en charge | Mesurer le JIT, les caches froids ou une connexion en cours d'établissement |
| Incident type | Compare le p99 d'avant et pendant un pic de volatilité | Dégradation corrélée au débit, aux files et au CPU | Conclure à un problème réseau sans vérifier la queue applicative |

Dans le TP 6, présentez toujours les latences sous forme de distribution par flux et par régime de marché. Un `tick_to_ack_p99` de 500 µs n'est pas une anomalie du tick-to-trade : il mesure une autre grandeur. Si une latence devient négative, cherchez d'abord l'offset d'horloge, puis l'ordre des timestamps.

### Dépannage

- **Latences négatives** : timestamps de domaines différents ou événements enregistrés dans le désordre.
- **p99 instable** : échantillon trop petit, fenêtre trop courte, charge non contrôlée ou coordinated omission.
- **Mesure qui perturbe** : logs synchrones, captures complètes, instrumentation lourde sur le chemin critique.

## 6.3 Quiz

1. Quelle différence entre tick-to-trade, tick-to-ack et round-trip ?
2. Pourquoi les horloges doivent-elles être synchronisées ?
3. Qu'est-ce que le coordinated omission ?
4. Pourquoi le warm-up doit-il être mesuré séparément ?
5. Quels SLI accompagner votre SLO de latence ?

> **À retenir**
> La latence est une **distribution par étage** mesurée avec des horloges cohérentes. Séparez tick-to-trade, tick-to-ack et round-trip, incluez les files, évitez le biais de charge fermée et liez les SLO à la charge et à la fraîcheur.

# Module 7 — Déploiement et exploitation

> **Objectifs**
>
> - Déployer une plateforme de trading avec des environnements, une configuration versionnée et des secrets protégés.
> - Définir les vérifications de démarrage, la supervision et les critères d'ouverture.
> - Préparer un changement, une fenêtre de déploiement et un rollback testé.
> - Réaliser l'atelier : valider un plan de déploiement.

**Durée** : 4 h · **Prérequis** : modules 1 à 6 · **Atelier associé** : plan de déploiement.

## 7.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 6, savoir lancer un service, lire un fichier de configuration et comprendre une procédure de rollback ; les notions de promotion et de cutover sont expliquées ici.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Environnements / parité | Dev, intégration, recette, production séparés avec configurations et données réalistes | Une configuration validée en recette doit se retrouver à l'identique en production |
| Configuration versionnée | Paramètres dans un dépôt, typés, validés au démarrage, avec hash | Évite les modifications manuelles non tracées et les dérives silencieuses |
| Secret / coffre / rotation | Mot de passe ou clé stocké chiffré et renouvelé périodiquement | Un secret dans le dépôt, l'image ou les logs est une compromission |
| CI/CD / artefact | Chaîne de build testée / binaire ou image signé et reproductible | Garantit que la version déployée est celle qui a été testée |
| Readiness / liveness / startup | Sondes de disponibilité, de vie et de démarrage | Évite d'ouvrir le trafic avant que les carnets, sessions et horloges soient prêts |
| Canary / shadow | Petite fraction de trafic / trafic mirroir sans effet réel | Limite le risque d'un changement et valide le comportement réel |
| Fenêtre de changement / go-no-go | Créneau approuvé et revue formelle avant déploiement | Interdit un déploiement pendant une séance ouverte sans accord |
| Rollback / roll-forward | Retour à la version précédente / correction en avançant | Le rollback doit être testé ; le roll-forward exige une migration compatible |
| Expand/contract | Ajouter un champ compatible, migrer, puis retirer l'ancien | Permet de déployer sans casser les données ni les lecteurs existants |
| Feature flag | Activation conditionnelle d'une fonctionnalité | Permet de désactiver un comportement sans redéployer |
| RTO / RPO | Temps de reprise cible / perte de données acceptable | Dimensionne les sauvegardes, la réplication et la procédure de secours |

### Schéma : promotion et porte de sortie

```text
commit + tests -> artefact signé -> recette (config + données de test)
                                          |
                               preuves : tests, config validée, secrets, fenêtre
                                          v
                                     go/no-go humain
                                    /            \
                              canary/shadow    rollback prêt
                                    \            /
                                  production -> santé -> ouverture
                                       |              |
                                 surveillance     incident -> retour arrière
```

> **En production / hedge fund** — Un déploiement est un changement contrôlé : version d'artefact, hash de configuration, identité des secrets (sans leur valeur), fenêtre approuvée, plan de rollback et critères d'ouverture. Les secrets sont injectés par le coffre au démarrage, jamais dans l'image ni dans le dépôt. Les vérifications post-déploiement comprennent les sessions FIX, la fraîcheur du market data, les horloges, les limites de risque et le kill switch.
>
> **Erreur de débutant** — Modifier un fichier en production à la main, déployer pendant une séance active sans fenêtre ni go/no-go, ou supposer qu'un rollback suffit alors que le schéma de données a changé. Un déploiement sans procédure de retour testée n'est pas réversible.
>
> **À savoir expliquer** — La différence entre environnement, parité et configuration validée, pourquoi les secrets ne sont jamais dans l'artefact, à quoi servent readiness/liveness/startup, et comment expand/contract permet un rollback sûr. Expliquez aussi qui décide du go/no-go et sur quelles preuves.

Le déploiement d'un système de trading est un changement à risque : il peut envoyer des ordres, perdre des données ou bloquer une stratégie. Les environnements doivent être séparés : développement, intégration, recette, production, avec des venues de test ou des sessions simulées. Une configuration validée en recette ne doit pas être modifiée à la main en production sans trace.

La **configuration** doit être versionnée, typée et validée au démarrage : venues, sessions, symboles, limites, timeouts, tailles de files, chemins, secrets. Les valeurs sensibles ne doivent pas être dans le dépôt ni dans les images. Utilisez un coffre ou un gestionnaire de secrets, avec rotation et contrôle d'accès. Un fichier de configuration non versionné est une source d'incident et un problème d'audit.

### Environnements, parité et promotion

Séparez au minimum développement, intégration, recette et production, et documentez pour chacun : les venues et sessions utilisées, les données de marché (réelles, différées, synthétiques), les identités et secrets, les limites de risque, les niveaux de log et la durée de rétention. Une recette qui utilise les credentials de production annule la séparation ; une intégration qui reçoit du multicast de production sans contrôle peut déclencher des décisions réelles si le code n'est pas isolé. Utilisez des sessions de test fournies par la venue, des comptes simulés, ou des flux synthétiques rejouables avec des séquences et des gaps connus.

La **parité** entre recette et production porte sur le binaire, l'image, les schémas, la topologie réseau, les versions de bibliothèques, les paramètres noyau et la configuration. Elle ne signifie pas que les valeurs sont identiques : les endpoints, limites, tailles de file et identités diffèrent, mais la structure et les contrats doivent être les mêmes. Un écart de version de schéma ou de bibliothèque découvert en production est un défaut de promotion. Construisez une fois, promouvez l'artefact par digest ou signature, et ne reconstruisez pas à chaque environnement.

| Environnement | Données | Venue | Secrets | Objectif | Interdits |
|---|---|---|---|---|---|
| Développement | synthétiques | mock/sim | coffre dev | itérer, tests unitaires | credentials prod, données clients |
| Intégration | rejeu enregistré | simulateur | coffre int | contrats, flux, reprise | accès réseau prod non filtré |
| Recette | proche prod, désynchronisée | test venue | coffre recette | acceptation, charge, rollback | envoi réel non autorisé |
| Production | temps réel | production | coffre prod, rotation | exploiter | debug manuel non tracé |

La **dérive de configuration** (drift) se détecte en comparant périodiquement l'état observé au dépôt et à l'artefact déployé : fichiers, variables, limites, secrets référencés, version de schéma. Toute modification manuelle en production doit être interdite ou passer par un mécanisme d'urgence tracé qui produit un changement dans le dépôt dans les 24 h. Un système qui a divergé de sa source de vérité ne peut pas être reproduit ni rollbacké de façon fiable.

### Configuration versionnée, typée et validée

La configuration est un artefact de code : elle vit dans Git, passe par revue, possède un numéro de version ou un hash, et est empaquetée ou référencée au déploiement. Séparez les couches : configuration par défaut non sensible, configuration par environnement, surcharges explicites et références de secrets. La précédence doit être déterministe et testée. Refusez les champs inconnus, les types implicites, les valeurs vides et les coordonnées ambiguës ; une faute de frappe dans un nom de venue ou un symbole doit échouer au démarrage, pas produire un comportement silencieux.

Validez au démarrage : schéma, plages numériques (tailles de file, timeouts, taux maximaux), cohérence croisée (symboles déclarés dans une venue, limites de position par stratégie, devise de compte), présence des secrets référencés et compatibilité de version de schéma. Affichez au démarrage le hash de configuration, la version du code et de l'artefact, l'environnement, les sessions et les limites chargées ; journalisez ces valeurs sans secrets. Un **snapshot immuable** de la configuration active est conservé avec chaque session pour l'audit et le rejeu. Pour un changement à chaud, comparez l'ancienne et la nouvelle configuration, rejetez les changements de schéma non compatibles et tracez qui a modifié quoi, quand et pourquoi.

Les **feature flags** doivent être typés, limités en nombre, journalisés et nettoyés après stabilisation. Un flag oublié devient une configuration cachée non testée. Les limites de risque ne doivent jamais être modifiables par un chemin non authentifié ou non audité ; un fichier local modifiable par le processus de trading ouvre une voie de contournement du risk. Utilisez un magasin en lecture seule pour le processus, mis à jour par un contrôleur séparé, avec approbation et journal.

### Secrets, rotation et moindre exposition

Les secrets (clés FIX, certificats, mots de passe, jetons, clés de chiffrement) ne doivent apparaître ni dans Git, ni dans une image, ni dans un fichier de configuration en clair, ni dans les logs, ni dans la ligne de commande, ni dans les variables d'environnement lisibles par tout le processus. Préférez un coffre avec authentification forte, identités de service à durée courte et secrets dynamiques. Le processus récupère une référence au démarrage, garde le secret en mémoire protégée, et le coffre journalise chaque accès.

La **rotation** se prépare avec un mécanisme de double secret : l'ancien et le nouveau sont valides pendant une fenêtre de grâce, les connexions existantes continuent avec l'ancien jusqu'à leur renouvellement, les nouvelles utilisent le nouveau. Faites valider le nouveau secret par un test de connexion avant de révoquer l'ancien ; surveillez les erreurs d'authentification pendant la bascule ; raccourcissez les caches au-delà de la fenêtre de grâce. En cas d'urgence, une procédure de révocation immédiate doit exister, avec un plan pour redémarrer ou renouveler les sessions proprement. Un secret compromis ne se rotationne pas seul : il faut aussi révoquer, chercher les usages anormaux, vérifier l'intégrité des ordres et des logs, et documenter l'incident.

Pour les accès humains, exigez MFA, sessions nominatives, durée limitée et journal d'audit. Les **accès de secours** (break-glass) sont rangés dans un coffre à usage exceptionnel, déclenchent une alerte, exigent une justification et sont révoqués automatiquement après la fenêtre. Un compte partagé entre opérateurs rend l'attribution impossible et constitue un constat d'audit majeur. Les secrets de build et de déploiement sont distincts des secrets de trading : un pipeline compromis ne doit pas pouvoir ouvrir une session d'ordres ni lire les clés de production.

## 7.1 Changement, vérifications et rollback

Le **déploiement** doit être reproductible : binaire signé, image ou artefact immuable, dépendances épinglées, migrations de schéma compatibles, et procédure de rollback. Les changements de protocole ou de schéma doivent être déployés de façon compatible (expand/contract) pour éviter qu'un ancien composant lise mal un nouveau message.

Les **vérifications de démarrage** incluent : connectivité aux venues, authentification, séquences, horloge, carnets, limites de risque, kill switch, files, stockage, métriques et logs. Un feu vert automatique ne remplace pas une vérification humaine pour les changements majeurs. Définissez des critères d'ouverture et de fermeture explicites.

La **supervision** doit couvrir les flux, la latence, les gaps, les rejets, les positions, les ordres ouverts, les erreurs de session, la capacité et la sécurité. Les alertes doivent être actionnables et liées à un runbook. Une alerte sans propriétaire est du bruit.

Le **rollback** doit être testé : version précédente, configuration précédente, schéma compatible, données rejouables, sessions réconciliées. Un rollback qui perd des ordres ou des exécutions n'est pas un rollback.

### Canary, ombre et déploiement progressif

Un déploiement de trading ne se juge pas au démarrage du processus mais à la qualité des décisions et à l'absence d'ordres indésirables. Utilisez d'abord un mode **ombre** (shadow) : le nouveau binaire reçoit les mêmes ticks, reconstruit le carnet et calcule les décisions, mais n'envoie aucun ordre ; comparez les décisions, les messages sérialisés et les timings avec la version de référence. Les écarts attendus doivent être expliqués par une différence de configuration ou de version ; les écarts inexpliqués bloquent la promotion. Un mode ombre qui consomme les mêmes files que la production doit être isolé pour ne pas voler des messages ou saturer la file réelle.

Le **canary** expose une fraction bornée du risque : un symbole peu liquide, une stratégie secondaire, une venue de test, ou un pourcentage du notionnel avec un plafond dur. Définissez des critères de succès mesurables sur une fenêtre : latence, taux de rejets, erreurs de session, gaps, écarts de réconciliation, nombre d'ordres, position maximale, alertes. Définissez aussi des critères d'abandon automatiques : dépassement de seuil, erreur de connexion, divergence de position, boucle de retry, ou absence de heartbeat. Un canary sans plafond de risque n'est pas un canary. Pour les systèmes avec état (carnet, position, file), le basculement doit drainer les ordres ouverts, transférer ou reconstruire l'état, et ne pas laisser deux instances envoyer des ordres pour le même compte.

Les stratégies de livraison se choisissent selon l'état : **rolling** pour des composants sans état ou avec reprise idempotente, **blue/green** pour les services de décision avec bascule contrôlée, **expand/contract** pour les schémas et protocoles. Un rolling mal conçu sur des sessions FIX peut provoquer deux connexions concurrentes et des séquences incohérentes ; un blue/green sans drainage peut laisser des ordres orphelins. Dans tous les cas, le déploiement doit être réversible et observable avant d'augmenter le trafic.

### Health checks, readiness et critères d'ouverture

Distinguez trois sondes : **liveness** (le processus est-il vivant, faut-il le redémarrer ?), **readiness** (peut-il recevoir du trafic ou trader maintenant ?) et **startup** (a-t-il fini son initialisation lente ?). Un liveness trop agressif redémarre un processus qui rattrape un snapshot ; un readiness trop permissif envoie des décisions sur un carnet incomplet. La readiness doit vérifier des conditions métier : session authentifiée, séquences cohérentes, carnet complet et frais, horloge sous seuil, limites de risque chargées, stockage disponible, files sous contrôle, kill switch joignable, réconciliation initiale terminée. Un contrôle de santé qui envoie un ordre réel est dangereux ; utilisez une sonde de test dédiée ou une session de test.

Les **critères d'ouverture** d'une session sont une liste ordonnée avec un responsable : connectivité et authentification, réception du snapshot et rattrapage, vérification de l'horloge et de l'offset, chargement et hash de configuration, vérification des positions et ordres ouverts, test du kill switch, supervision et alertes vertes, stockage et rétention, fenêtre approuvée. Les **critères de fermeture** : plus de nouveaux ordres, annulation ou conservation explicite des ordres ouverts, attente des accusés et exécutions, réconciliation finale, sauvegarde des journaux, arrêt ordonné des consommateurs, contrôle des positions. Un feu vert automatique peut accélérer la routine mais ne remplace pas une revue humaine pour un changement majeur, une nouvelle venue ou une modification de risque.

### Gestion du changement et communication

Classez les changements : standard (procédure éprouvée, risque faible, pré-autorisé), normal (revue et approbation, fenêtre planifiée), urgent (incident en cours, approbation réduite, post-revue obligatoire). Chaque changement comporte un identifiant, un objectif, un périmètre, une analyse de risque, un plan de test, un plan de rollback, une fenêtre, des communications avant/pendant/après et des preuves. Les périodes sensibles (ouverture, clôture, annonces macroéconomiques, événements de volatilité) sont des fenêtres gelées : un changement non urgent n'y est pas autorisé.

La communication doit atteindre les bonnes personnes : trading, risk, exploitation, conformité, et éventuellement la venue. Définissez un canal unique, un responsable de la communication et un format court (quoi, impact, heure, action attendue). Pendant le changement, publiez l'état (en cours, vérifié, terminé, annulé) et les métriques clés. Après, archivez le compte rendu et mettez à jour le runbook et l'inventaire. Un changement réussi sans mise à jour de la documentation laisse une dette qui se paiera lors du prochain incident.

### Observabilité et alertes actionnables

L'observabilité combine métriques, logs structurés, traces et événements d'audit. Les métriques couvrent les **signaux d'or** : latence, trafic, erreurs, saturation, plus les signaux spécifiques au trading (fraîcheur, gaps, séquences, positions, ordres ouverts, rejets, accusés manquants, offset d'horloge, état du kill switch). Les logs doivent être structurés (clé/valeur ou JSON), horodatés avec domaine et corrélés par `ClOrdID`, `OrderID` et identifiant de session. Séparez les logs de debug des journaux d'audit : l'audit doit être fiable, protégé en intégrité, conservé selon la politique et ne pas dépendre d'un échantillonnage.

Contrôlez la cardinalité : un label par `ClOrdID` ou par prix explose la mémoire du système de métriques. Utilisez des identifiants dans les logs et des agrégats dans les métriques. Chaque alerte doit avoir un propriétaire, un seuil justifié, une fenêtre, un runbook, un canal et un test périodique. Distinguez les alertes **symptôme** (p99 dégradé, gap non récupéré, position divergente) des alertes **cause** (CPU, file, GC, offset PTP) : les premières déclenchent l'action, les secondes orientent le diagnostic. Testez les alertes en injectant des pannes ; une alerte jamais déclenchée n'est pas une preuve. Surveillez aussi la supervision elle-même (absence de métriques, retard de collecte, disque plein du collecteur).

### Rollback, reprise et capacité

Le rollback se décide sur des critères prédéfinis : augmentation des rejets, latence hors SLO, écart de réconciliation, erreur de session, comportement anormal des ordres. Le **roll-forward** (correctif immédiat) peut être préférable si le retour arrière est plus risqué, mais il doit être décidé consciemment. Un rollback réussi exige : artefact précédent conservé et signé, configuration précédente versionnée, schéma de données compatible ou migration réversible, ordres en vol traités, positions réconciliées, consommateurs et producteurs en versions compatibles. Pour un système avec état, le rollback ne doit pas remettre un carnet ancien en face d'un flux nouveau sans resynchronisation.

Définissez les objectifs de reprise (**RTO** : durée acceptable avant service ; **RPO** : perte de données acceptable) par composant. Un moteur de décision peut tolérer quelques secondes d'arrêt mais pas une position incohérente ; un stockage de ticks peut tolérer une reprise plus longue avec un rejeu idempotent. Testez le rollback à chaque version majeure et au moins périodiquement, avec un scénario réaliste : session ouverte, ordres en vol, gap en cours, position non réconciliée. Chronométrez le rollback et conservez la trace comme preuve d'acceptation.

La **capacité** se planifie sur la croissance des symboles, des débits, de la rétention et des réplicas, mais aussi sur les limites des venues (taux d'ordres, taille de session, nombre de connexions) et du réseau (multicast, bande passante, buffers). Revoyez trimestriellement les courbes de débit, de stockage et de latence, et simulez la perte d'un site ou d'un nœud. Un plan de capacité doit dire ce qui se dégrade d'abord quand la limite est atteinte, quelle est la marge de manœuvre et quelle action est prévue (réduire le périmètre, ajouter un nœud, archiver, négocier une limite venue).

## 7.2 Atelier — Valider un plan de déploiement

**Objectif** : vérifier les preuves minimales avant d'ouvrir une session.

```python
from __future__ import annotations


plan = {
    "config_versioned": True,
    "secrets_in_vault": True,
    "artifact_signed": True,
    "rollback_tested": True,
    "venue_connectivity_tested": True,
    "clock_synced": True,
    "risk_limits_loaded": True,
    "kill_switch_tested": True,
    "monitoring_ready": True,
    "reconciliation_ready": True,
    "change_window_approved": False,
}
checks = {
    "configuration": plan["config_versioned"],
    "secrets": plan["secrets_in_vault"],
    "artefact": plan["artifact_signed"],
    "rollback": plan["rollback_tested"],
    "connectivite": plan["venue_connectivity_tested"],
    "horloge": plan["clock_synced"],
    "risk": plan["risk_limits_loaded"],
    "kill_switch": plan["kill_switch_tested"],
    "supervision": plan["monitoring_ready"],
    "reconciliation": plan["reconciliation_ready"],
    "fenetre": plan["change_window_approved"],
}
for name, ok in checks.items():
    print(f"{name}={'OK' if ok else 'KO'}")
print(f"verdict={'PRET' if all(checks.values()) else 'BLOQUE'}")
```

**Travail demandé** :

1. Pourquoi la fenêtre de changement est-elle un contrôle bloquant, même si tout le reste est vert ?
2. Ajoutez une vérification de séquence et de carnet initial. Que faites-vous si le carnet est incomplet ?
3. Un secret doit être tourné pendant la session. Comment procédez-vous sans interrompre les ordres ?
4. Quels critères d'ouverture et de fermeture proposez-vous pour une journée de trading ?
5. Le rollback échoue en recette. Que faites-vous avant la production ?

**Résultat attendu** : dix `OK`, `fenetre=KO`, `verdict=BLOQUE`. Le plan est bloqué tant que la fenêtre n'est pas approuvée ; en production, ajoutez une revue humaine et un plan de communication.

### Extension de l'atelier — porte de déploiement et preuves

Le contrôle binaire `PRET/BLOQUE` ci-dessus doit être complété par des contrôles de cohérence et par la détection des avertissements non bloquants. Le bloc suivant modélise une porte de déploiement : validation des champs de configuration, références de secrets, compatibilité de schéma, critères de rollback et hash de configuration. Il distingue les contrôles **bloquants** des **avertissements** et exige une preuve pour chaque ligne.

```python
from __future__ import annotations


config = {
    "environment": "production",
    "schema_version": 3,
    "min_compatible_reader": 2,
    "venues": ["XA", "XB"],
    "symbols": ["AAPL", "MSFT"],
    "secret_refs": ["vault:fix/xa/key", "vault:fix/xb/key"],
    "risk_limits_loaded": True,
    "config_hash": "9f2c1a7e",
}
release = {
    "artifact_digest": "sha256:abc123",
    "artifact_signed": True,
    "config_hash": "9f2c1a7e",
    "rollback_artifact_present": True,
    "rollback_criteria": ["rejets > 1%", "position divergente"],
    "change_window_approved": True,
    "on_call_notified": False,
    "schema_reader_version": 2,
}
blocking: list[str] = []
warnings: list[str] = []
if not config["venues"] or not config["symbols"]:
    blocking.append("perimetre vide")
if any(not ref.startswith("vault:") for ref in config["secret_refs"]):
    blocking.append("secret hors coffre")
if config["schema_version"] < config["min_compatible_reader"]:
    blocking.append("schema incompatible")
if release["schema_reader_version"] < config["min_compatible_reader"]:
    blocking.append("lecteur trop ancien")
if release["config_hash"] != config["config_hash"]:
    blocking.append("hash de configuration divergent")
if not release["artifact_signed"]:
    blocking.append("artefact non signe")
if not release["rollback_artifact_present"] or not release["rollback_criteria"]:
    blocking.append("rollback incomplet")
if not release["change_window_approved"]:
    blocking.append("fenetre non approuvee")
if not config["risk_limits_loaded"]:
    blocking.append("limites de risque non chargees")
if not release["on_call_notified"]:
    warnings.append("astreinte non notifiee")
print(f"blocking={len(blocking)} warnings={len(warnings)}")
for item in blocking:
    print(f"BLOQUANT: {item}")
for item in warnings:
    print(f"AVERTISSEMENT: {item}")
print(f"verdict={'PRET' if not blocking and not warnings else 'BLOQUE' if blocking else 'PRET_SOUS_RESERVE'}")
```

Dans la réalité, ne laissez pas le processus de déploiement lire directement le coffre avec les droits de production : utilisez une identité de déploiement au moindre privilège qui vérifie l'existence des références sans révéler les valeurs, et faites injecter les secrets par un agent dédié. Un écart de hash entre l'artefact et la configuration approuvée est bloquant, car il rend le rollback et l'audit imprécis.

### Cas d'incident — rotation de secret pendant une session ouverte

Un secret de session FIX doit être tourné en pleine journée. La procédure sûre est : préparer le nouveau secret dans le coffre ; vérifier que le client et la venue acceptent deux secrets ou que la venue autorise une fenêtre de coexistence ; ouvrir une nouvelle connexion de test avec le nouveau secret sans couper l'ancienne ; basculer les nouvelles connexions ; laisser les connexions existantes terminer leurs échanges ou les drainer à un moment calme ; révoquer l'ancien secret après la fenêtre de grâce ; surveiller les rejets d'authentification, les erreurs de session et les ordres en vol ; consigner l'heure, les versions et les preuves. Si la venue ne supporte pas le double secret, planifiez un redémarrage contrôlé hors des périodes sensibles : bloquer les nouveaux ordres, attendre les accusés, réconcilier, basculer, vérifier. Ne jamais couper brutalement une session avec des ordres ouverts sans avoir vérifié leur état.

### Piège classique — la recette qui ne voit pas le carnet

Un déploiement peut réussir tous les contrôles techniques et échouer en production parce que la recette reçoit un flux synthétique sans gaps ni rafales. Ajoutez des tests de charge avec pertes, désordre, doublons et retards, et des tests de démarrage avec snapshot lent. Un readiness qui ne vérifie que le port TCP est vert alors que le carnet n'est pas rattrapé : la passerelle accepte des décisions sur un état incomplet. Le contrôle d'ouverture doit inclure la **fraîcheur maximale** et l'**état de séquence**, pas seulement la connectivité.

### Lecture pas à pas de l'atelier 7 et du plan de déploiement

| Étape / contrôle | Ce qu'elle vérifie | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| Configuration | Schéma, types, venues, symboles, limites et timeouts | Contrôle `OK` | Une valeur par défaut silencieuse peut ouvrir un symbole non autorisé |
| Secrets | Présence dans le coffre, absence du dépôt et de l'image | Contrôle `OK`, jamais la valeur affichée | Un log qui imprime la configuration peut exposer un mot de passe |
| Parité d'environnement | Même version d'artefact et règles entre recette et production | Contrôle `OK` | Une variable d'environnement locale modifie le comportement sans trace |
| Pré-vérifications | Sessions, horloges, market data, risk et stockage prêts | Contrôles `OK` | Ouvrir les ordres avant que le carnet et le risk soient synchronisés |
| Santé et supervision | Sondes, alertes SLO, tableau de bord et contacts | Contrôle `OK` | Surveiller le processus sans surveiller la latence et les rejets |
| Rollback | Procédure testée, version précédente disponible, données compatibles | Contrôle `OK` | Rollback impossible après une migration de schéma non rétrocompatible |
| Fenêtre de changement | Créneau approuvé et absent des heures critiques | `fenetre=KO`, `verdict=BLOQUE` | Déployer hors fenêtre en espérant que le contrôle soit ignoré |
| Verdict global | Agrège les preuves et bloque si une porte est rouge | Dix `OK` mais verdict `BLOQUE` si la fenêtre manque | Un score majoritairement vert ne doit pas masquer un contrôle bloquant |

Le plan de déploiement est un contrat : chaque ligne a un responsable, une commande ou une vérification, et un critère de passage. Pour un changement de schéma, appliquez expand/contract (ajouter compatible, migrer, basculer, retirer plus tard) afin que le rollback reste possible. La fenêtre et le go/no-go sont des décisions humaines tracées, pas des cases à cocher automatiquement.

### Dépannage

- **Déploiement qui passe mais session qui échoue** : configuration, credentials, séquences ou horloge.
- **Rollback impossible** : migration de schéma non compatible, artefact non conservé ou configuration non versionnée.
- **Alertes inutiles** : seuils sans contexte de charge, doublons, absence de propriétaire ou de runbook.

## 7.3 Quiz

1. Pourquoi la configuration doit-elle être versionnée et validée ?
2. Quelles vérifications faire avant d'ouvrir une session ?
3. Pourquoi un rollback doit-il être testé ?
4. Quels risques crée un changement de schéma non compatible ?
5. Quelles qualités une alerte de trading doit-elle avoir ?

> **À retenir**
> Un déploiement de trading est un **changement contrôlé** : artefact reproductible, configuration versionnée, secrets protégés, vérifications de démarrage, supervision et rollback testé. La fenêtre et la revue humaine font partie du contrôle.

# Module 8 — Résilience, incident et conformité

> **Objectifs**
>
> - Identifier les modes de défaillance d'une plateforme de trading et les réponses associées.
> - Organiser la détection, la décision, la communication et la réconciliation d'un incident.
> - Produire des preuves exploitables pour l'audit et la conformité.
> - Réaliser l'atelier : qualifier un incident et choisir les actions immédiates.

**Durée** : 4 h 30 · **Prérequis** : modules 1 à 7 · **Atelier associé** : incident et preuves.

## 8.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 7, connaître le cycle d'un ordre, la reconnexion FIX et la notion de position ; les modes de défaillance et preuves d'audit sont définis ci-dessous.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Mode de défaillance | Façon dont un composant peut échouer (session, gap, timeout, stockage, horloge) | Chaque mode doit avoir un détecteur, une réponse bornée et un responsable |
| Détection / MTTD | Alerte ou contrôle qui révèle l'anomalie / temps moyen pour la voir | Un incident non détecté peut envoyer des ordres pendant des minutes |
| Contention / confinement | Actions immédiates qui limitent l'impact (kill switch, isolement) | Empêche qu'un incident local devienne une perte de capital |
| Reconnexion | Rétablissement d'une session en récupérant séquences, ordres et exécutions | Renvoyer un ordre inconnu pendant la reconnexion crée un doublon |
| Ordre inconnu | Ordre dont l'état final (accepté, rejeté, exécuté) n'est pas confirmé | Décision critique : ne jamais réémettre sans preuve |
| Réconciliation | Comparaison ordres/positions/exécutions internes avec la venue | Restaure une vérité partagée avant de reprendre le trading |
| Preuve / audit trail | Trace horodatée et intacte des décisions, messages et états | Exigée par les régulateurs et nécessaire à l'enquête |
| Chaîne de conservation | Suite documentée des détenteurs et traitements d'une preuve | Prouve qu'un enregistrement n'a pas été modifié après l'incident |
| WORM / rétention | Support non réinscriptible / durée de conservation obligatoire | Protège les journaux contre l'altération et la suppression prématurée |
| Sévérité (SEV1...) | Niveau d'impact et d'urgence d'un incident | Déclenche les bons moyens, l'escalade et le rythme de communication |
| Incident commander | Personne qui coordonne la réponse et les décisions | Évite les actions contradictoires entre trading, tech et conformité |
| RTO / RPO | Temps de reprise cible / perte de données acceptable | Cadre les choix de redondance et la reprise après sinistre |
| Post-mortem | Analyse sans blâme des causes et actions correctives | Transforme l'incident en amélioration mesurable |

### Schéma : boucle de réponse et ordre inconnu

```text
détection (Alerte/SLI, écart de position, coupure)
   -> qualifier : impact, sévérité, actifs concernés
   -> contenir : kill switch, nouveaux ordres suspendus, session isolée
   -> établir la vérité : interrogent venue, snapshot, réconciliation
         |
         +-- ordre inconnu : NE PAS réémettre
         |      -> requête d'état / reconnexion / attendre la réconciliation
         +-- position divergente : investiguer, corriger avec preuve
   -> reprendre de façon contrôlée (limites réduites, surveillance rapprochée)
   -> preuves conservées -> post-mortem -> actions
```

> **En production / hedge fund** — Le kill switch est actionnable par une personne autorisée, indépendamment de l'application de trading, et testé. Les incidents sont horodatés dans une chronologie commune avec les décisions et les communications au desk, au risque et à la conformité. Les journaux d'audit sont chiffrés, à accès restreint et à rétention conforme ; une position divergente ne se corrige pas par un « ajustement » sans trace.
>
> **Erreur de débutant** — Redémarrer automatiquement et renvoyer les ordres en attente, écraser des logs pour « repartir propre », ou déclarer l'incident terminé dès que le prix revient sans réconcilier les exécutions. Un ordre inconnu renvoyé avec un nouveau `ClOrdID` peut doubler la position.
>
> **À savoir expliquer** — Comment qualifier un mode de défaillance et choisir une réponse bornée, pourquoi un ordre inconnu ne doit jamais être réémis à l'aveugle, ce que contient une réconciliation et comment on préserve une chaîne de preuves. Expliquez aussi le rôle de l'incident commander, de la sévérité et du post-mortem.

Les défaillances d'une plateforme de trading sont rarement isolées : une session tombe, un flux de market data saute, une position diverge, un ordre reste inconnu, un composant de risque devient indisponible. La **résilience** consiste à détecter, contenir et récupérer sans créer de risque supplémentaire. Un redémarrage automatique qui renvoie des ordres non réconciliés peut aggraver l'incident.

Les **modes de défaillance** fréquents : perte de connexion venue, gap de market data, ordre en timeout, accusé perdu, exécution partielle, position incohérente, saturation de file, panne d'horloge, indisponibilité du risk, erreur de configuration, défaillance du stockage. Chaque mode doit avoir un détecteur, un seuil, une action automatique bornée et une action humaine.

La **reconnexion** doit gérer les séquences, les messages manqués, les ordres ouverts et les exécutions. Ne renvoyez pas aveuglément un ordre dont l'accusé est inconnu : utilisez l'identifiant client, interrogez la venue ou attendez la réconciliation. Un **kill switch** peut être nécessaire pour arrêter les nouveaux ordres pendant l'investigation.

La **réconciliation** compare positions, ordres, exécutions, soldes et journaux. Les écarts doivent être expliqués et corrigés avec une trace. Un écart non résolu est un risque financier et réglementaire. Conservez les messages bruts, les décisions de contrôle, les horodatages et les versions de configuration.

La **conformité** varie selon la juridiction et l'activité : journal des ordres, meilleure exécution, rétention, reporting, contrôle des accès, séparation des duties, gestion des incidents, horodatage. Les preuves doivent être **complètes, horodatées, intégres et accessibles** aux personnes autorisées. Un log qui peut être modifié sans trace n'est pas une preuve fiable.

### Taxonomie des défaillances et réponses bornées

Une réponse résiliente associe à chaque défaillance un détecteur, un seuil, une action automatique **bornée**, une action humaine et une preuve. « Bornée » signifie que l'action a une limite de durée, de volume ou de périmètre, et qu'elle est réversible ou escaladée. Un redémarrage automatique en boucle sur une file saturée, une reconnexion qui rejoue des ordres non réconciliés ou une resynchronisation qui écrase le carnet sans snapshot valide transforment une panne en perte financière.

| Défaillance | Détecteur | Réponse automatique bornée | Décision humaine |
|---|---|---|---|
| Session venue perdue | heartbeat, erreur TCP/TLS, logout | arrêt des envois, marquage session DOWN, reconnexion avec backoff | vérifier séquence, ordres ouverts, réconcilier |
| Gap de market data | saut de séquence, compteur | marquer carnet incomplet, geler décisions, demander snapshot | valider snapshot, reprendre ou réduire périmètre |
| Accusé perdu / timeout | timer par `ClOrdID` | geler le retry, interroger la venue | réconcilier, annuler ou confirmer |
| Exécution partielle | cumul des fills | mettre à jour position et ordre résiduel | vérifier règle de reliquat, prix, risque |
| Position incohérente | comparaison périodique | kill switch nouveaux ordres, alerte SEV1 | investiguer, corriger avec trace |
| Saturation de file | profondeur, latence d'attente | backpressure ou drop marqué | réduire périmètre, augmenter capacité |
| Panne d'horloge | offset/dérive PTP | marquer mesures invalides, alerte | requalifier les timestamps, vérifier les décisions |
| Risk indisponible | heartbeat/timeout | bloquer les nouveaux ordres ou mode statique borné | décider reprise ou arrêt selon politique |
| Stockage indisponible | erreur d'écriture, espace | buffer borné puis arrêt si plein | basculer, purger, rejouer, préserver les preuves |
| Configuration invalide | validation au démarrage | refus de démarrer | corriger version, revoir, redéployer |

Le **split-brain** est un mode de défaillance spécifique aux systèmes actifs/actifs ou aux bascules automatiques : deux instances croient être leaders et envoient des ordres pour le même compte. Protégez-vous par un mécanisme de leader élection avec quorum, un jeton de fencing (epoch) refusé par la venue ou par le composant d'envoi, et une vérification d'identité de session. Un basculement sans fencing doit être interdit sur le chemin des ordres. De même, un redémarrage automatique doit être conditionné à l'état de réconciliation : si l'état local est inconnu, le redémarrage passe en mode observation (lecture seule) et n'envoie rien jusqu'à validation.

La **dégradation** doit être ordonnée et documentée : quels flux continuent, quels symboles sont gelés, quelles stratégies passent en lecture seule, quelles limites sont réduites. Un mode dégradé qui laisse une stratégie trader sans carnet fiable est plus dangereux que l'arrêt. Définissez les transitions et les critères de retour à la normale ; évitez les bascules automatiques répétées (flapping) avec hystérésis, backoff et verrou manuel après N échecs. Chaque transition produit un événement horodaté et une alerte, même si l'état revient à la normale.

### Reconnexion, resynchronisation et idempotence

La reconnexion se déroule en phases contrôlées. D'abord **détecter** et geler les nouveaux envois pour la session concernée. Ensuite **authentifier** et établir la session en vérifiant les séquences attendues ; en cas de trou, demander un resend ou décider d'une resynchronisation complète selon la politique. Puis **réconcilier les ordres** : lister les ordres ouverts et les ordres dont l'accusé est inconnu à partir des journaux locaux et des identifiants client ; interroger la venue (ordre par `ClOrdID`, `OrderID`, statut, exécutions) ; ne jamais réémettre un ordre inconnu avec un nouvel identifiant. Enfin **reconstruire le carnet** par snapshot puis replay des incréments, vérifier la séquence et la fraîcheur, et seulement alors réautoriser les décisions.

L'**idempotence** repose sur des identifiants stables et un cache persistant : `ClOrdID` généré avant l'envoi, jamais régénéré lors d'un retry ; mapping `ClOrdID -> OrderID` ; journal d'état par ordre avec transitions ; réponse à un doublon comme un accusé de l'ordre existant. Un cache en mémoire perdu au redémarrage ne suffit pas : persistez-le ou utilisez l'identifiant côté venue comme source de vérité. Un retry doit avoir une politique explicite : nombre maximal, backoff avec jitter, fenêtre de validité, et arrêt sur erreur de validation (un rejet métier n'est pas un timeout). Les timeouts ne signifient pas « ordre non envoyé » ; ils signifient « état inconnu » et déclenchent une interrogation, pas une réémission aveugle.

Pour les flux de market data, la resynchronisation par snapshot doit gérer le **snapshot + incréments** : demander un snapshot avec numéro de séquence, mettre en tampon les incréments reçus pendant la récupération, appliquer les incréments postérieurs au snapshot, détecter les trous et marquer le carnet invalide jusqu'à complétude. Un snapshot ancien appliqué sans tampon perd les mises à jour intermédiaires. Un snapshot nouveau appliqué sans vérifier la séquence peut créer un état incohérent avec les messages déjà appliqués. Documentez le comportement en cas de snapshot indisponible : attendre, retenter avec backoff, ou arrêter la stratégie ; ne jamais continuer sur un carnet marqué incomplet.

### Réconciliation, preuves et conformité

La réconciliation compare au moins quatre sources : les journaux locaux d'ordres et de décisions, les accusés et exécutions de la venue, les positions et soldes du compte, et les enregistrements de compensation ou de back-office. Les écarts peuvent être de quantité, de prix, de statut, de frais, d'horodatage ou d'identifiant. Chaque écart doit avoir un statut (ouvert, expliqué, corrigé, accepté avec justification), un propriétaire, une échéance et une preuve. Une réconciliation automatique peut proposer une correction, mais une correction de position financière doit être validée par un humain autorisé et tracée.

Les **preuves** doivent être complètes, horodatées, intègres et accessibles aux personnes autorisées. « Intègres » implique un stockage en ajout seul ou avec chaînage de hachages, un contrôle d'accès en lecture, une journalisation des accès et une rétention adaptée. Horodatez avec un domaine d'horloge identifié et conservez la synchronisation associée. Un log applicatif reconstruit après incident ou stocké dans un système où un opérateur peut modifier sans trace n'est pas une preuve fiable. Séparez les journaux d'audit des journaux de debug, et protégez les clés de signature ou d'horodatage.

Les obligations de **conformité** dépendent de la juridiction, de l'instrument et du statut de l'entité : conservation des ordres et exécutions, meilleure exécution, surveillance des abus de marché, reporting transactionnel, contrôle des accès, gestion des incidents, continuité, protection des données. Le cours ne remplace pas un avis juridique : identifiez les exigences applicables avec conformité, transformez-les en contrôles techniques et en preuves testables, et documentez les durées de rétention, les procédures de gel (legal hold) et les destinataires autorisés. Un changement de rétention ou de schéma de journal doit être validé par conformité avant déploiement.

## 8.1 Réconciliation, preuves et incident

L'**incident** doit avoir un commandant, un canal, une chronologie, des décisions et une communication. Séparez la mitigation de la cause racine. Après l'incident, produisez un post-mortem sans blâme, avec actions, propriétaires et échéances.

### Commandement d'incident et communication

Un incident de trading se pilote avec des rôles explicites, même en petite équipe. Le **commandant d'incident** coordonne, décide et arbitre ; il ne fait pas le diagnostic technique en même temps. L'**officier technique** (ou les experts par composant) investigue et propose des actions. Le **responsable communication** prépare les messages vers le trading, le risk, la direction, la conformité et la venue. Le **scribe** tient une chronologie horodatée des faits, hypothèses, décisions, actions et preuves. En cas d'incident prolongé, prévoyez la relève et un journal de passation. L'objectif n'est pas la bureaucratie : c'est d'éviter les décisions contradictoires et les actions non tracées qui aggravent la position.

Les communications doivent être courtes, factuelles et datées : état actuel, impact connu ou estimé, actions en cours, prochaine mise à jour, demande éventuelle. Ne diffusez pas d'hypothèse non vérifiée comme un fait. Distinguez la communication interne de la communication réglementaire ou client, qui suit des procédures et des délais propres. Conservez les messages envoyés dans le dossier d'incident, car ils font partie des preuves. Pour les incidents touchant des ordres, des positions ou des données personnelles, vérifiez l'obligation de notification et le délai applicable auprès de conformité.

### Sévérité, chronologie et post-mortem

La sévérité doit refléter l'impact réel et potentiel : perte financière, exposition non maîtrisée, ordres non réconciliés, données de marché invalides exploitées, indisponibilité d'une venue, atteinte à la sécurité ou à la conformité. Un score automatique comme celui de l'atelier est une aide ; il ne remplace pas un jugement humain, et il doit être réévalué à mesure que l'impact se précise. Une même panne peut passer de SEV3 à SEV1 quand on découvre que des stratégies ont tradé sur un carnet faux. Définissez pour chaque niveau : délai de prise en charge, autorité décisionnelle, canal, fréquence de communication, obligation de post-mortem et de notification.

La chronologie d'incident doit inclure au minimum : détection (heure, source, première alerte), qualification (impact, périmètre, sévérité), confinement (actions immédiates, kill switch, gel), diagnostic (hypothèses testées, preuves), correction (changement appliqué, validation), réconciliation (ordres, positions, soldes, sign-off), reprise (critères et heure), clôture (leçons, actions préventives). Notez les temps **d'horloge** et précisez le domaine ; pour les événements venus de systèmes différents, conservez les timestamps bruts. Les décisions doivent être explicitement attribuées à un acteur, avec l'information disponible à ce moment-là : cela permet de distinguer une erreur de jugement d'un défaut de procédure ou de donnée.

Le **post-mortem** est sans blâme mais exigeant sur les faits et les contrôles. Il répond à : que s'est-il passé, pourquoi les contrôles existants n'ont pas détecté ou contenu plus tôt, quel a été l'impact chiffré, quelles hypothèses se sont révélées fausses, quelles actions préventives corrigent la cause et lesquelles réduisent la détection ou l'impact. Chaque action a un propriétaire, une échéance, un critère de vérification et un suivi. Une action « faire plus attention » n'est pas une action. Ajoutez des tests de non-régression : scénario de chaos, test de reconnexion, alerte injectée, exercice de rollback.

### Preuves d'audit et chaîne de conservation

Pour un audit, préparez un **dossier de preuves** structuré par incident ou par période : journaux d'ordres et d'exécutions, messages bruts, journaux de session FIX, configurations versionnées avec hash, versions de code et d'artefacts, journaux d'accès, alertes et acquittements, captures de métriques, chronologie, décisions, communications, réconciliations signées et corrections. Chaque élément doit indiquer sa source, son horodatage, son domaine d'horloge, son format, son emplacement et son contrôl d'intégrité (hash, signature, sceau). Une copie extraite d'un système doit être accompagnée de la preuve de son origine et de sa non-altération.

Organisez la **chaîne de conservation** : qui a accédé aux preuves, quand, pour quel motif, et comment l'intégrité est vérifiée. Utilisez un stockage immuable ou WORM, des sauvegardes chiffrées, des clés d'accès séparées et une procédure de gel en cas de litige ou d'enquête. Testez périodiquement la restauration des journaux et la lisibilité des archives : une rétention de sept ans sur un format illisible ou sans schéma est inutile. Documentez les durées de rétention par type de donnée, les règles de purge et les exceptions.

Pour la réconciliation, la complétude se prouve par un rapprochement exhaustif et un sign-off : nombre d'ordres locaux comparés au nombre d'ordres venus, somme des quantités, positions par compte et par instrument, soldes, frais, exécutions orphelines, ordres ouverts, horodatage de la clôture et responsable de la validation. Un contrôle de complétude qui ne compare que les totaux peut masquer deux erreurs qui se compensent ; comparez aussi les ensembles d'identifiants et les transitions d'état. Conservez la trace de la version de l'algorithme de réconciliation et des règles appliquées.

## 8.2 Atelier — Qualifier un incident

**Objectif** : calculer une sévérité, choisir les actions immédiates et lister les preuves à conserver.

```python
from __future__ import annotations


incident = {
    "session_down": True,
    "market_data_gap": True,
    "position_mismatch": True,
    "orders_unknown": 3,
    "client_impact": True,
    "kill_switch_available": True,
}
score = 0
score += 3 if incident["session_down"] else 0
score += 2 if incident["market_data_gap"] else 0
score += 3 if incident["position_mismatch"] else 0
score += 2 if incident["orders_unknown"] > 0 else 0
score += 2 if incident["client_impact"] else 0
severity = "SEV1" if score >= 8 else "SEV2" if score >= 5 else "SEV3"
actions = []
if incident["kill_switch_available"] and (incident["position_mismatch"] or incident["orders_unknown"]):
    actions.append("activer le kill switch pour les nouveaux ordres")
if incident["session_down"]:
    actions.append("verifier la session, les sequences et les ordres ouverts")
if incident["market_data_gap"]:
    actions.append("demander un snapshot et marquer le carnet incomplet")
if incident["position_mismatch"]:
    actions.append("lancer la reconciliation positions/ordres/executions")
actions.append("ouvrir un journal d'incident horodate et nommer un commandant")
print(f"score={score} severite={severity}")
for action in actions:
    print(f"- {action}")
```

**Travail demandé** :

1. Pourquoi le kill switch est-il prioritaire en cas de position incohérente ? Quelles opérations doivent rester possibles ?
2. Ajoutez un mode `risk_indisponible`. Faut-il bloquer les ordres, utiliser un risk de secours ou continuer avec des limites statiques ? Justifiez.
3. Quelles preuves conservez-vous pour un ordre inconnu : messages, IDs, timestamps, logs, configuration, captures ?
4. Comment prouver que la réconciliation est complète ? Quels contrôles et quels sign-offs ?
5. Rédigez une chronologie d'incident en cinq étapes, de la détection à la clôture.

**Résultat attendu** : `score=12 severite=SEV1`, puis les actions : kill switch, vérification de session, snapshot, réconciliation et journal d'incident. La sévérité doit être revue par un humain ; le score est une aide à la décision, pas une politique.

### Extension de l'atelier — risk indisponible et actions autorisées

Le mode `risk_indisponible` ne doit pas être traité comme un simple booléen « continuer ». Trois politiques sont possibles : bloquer tous les nouveaux ordres (la plus sûre), utiliser un risk de secours avec des limites statiques plus basses, ou continuer avec les limites statiques existantes si elles ont été testées et si la politique métier l'autorise. Le choix dépend de l'autorité, de la durée prévue et de la possibilité de annuler. Dans tous les cas, les **annulations**, les demandes de statut et la **réconciliation** doivent rester possibles : un kill switch qui bloque aussi les annulations transforme une exposition en position non gérable. Le bloc suivant calcule une sévérité paramétrée et applique la politique d'action.

```python
from __future__ import annotations


weights = {
    "session_down": 3,
    "market_data_gap": 2,
    "position_mismatch": 3,
    "orders_unknown": 2,
    "client_impact": 2,
    "risk_unavailable": 3,
    "security_suspicion": 4,
}
incident = {
    "session_down": True,
    "market_data_gap": True,
    "position_mismatch": True,
    "orders_unknown": 3,
    "client_impact": True,
    "risk_unavailable": True,
    "security_suspicion": False,
}
score = sum(weight for key, weight in weights.items() if incident.get(key))
severity = "SEV1" if score >= 10 else "SEV2" if score >= 6 else "SEV3"
allowed_ops = ["annulation", "statut_ordre", "reconciliation", "lecture_marche"]
if incident.get("risk_unavailable"):
    allowed_ops.append("aucun_nouvel_ordre_sauf_politique_secours_bornee")
if incident.get("position_mismatch"):
    allowed_ops.append("flatten_controle_avec_validation_humaine")
print(f"score={score} severity={severity}")
print(f"ops_autorisees={sorted(allowed_ops)}")
print(f"kill_switch={'requis' if severity == 'SEV1' else 'a_evaluer'}")
```

Le score doit être journalisé avec la version des poids utilisée, car un changement de pondération change la qualification rétrospective. Pour un incident sécurité (suspicion de compromission), ne vous limitez pas au trading : isolez les identités, préservez les preuves, révoquez les secrets et impliquez l'équipe sécurité avant toute reprise.

### Cas d'incident — position divergente après reconnexion

À 14:02, une passerelle se reconnecte après une coupure réseau de 45 s. Elle interroge la venue et retrouve deux ordres ouverts, mais sa position locale diffère de 200 unités de la position venue. L'opérateur active le kill switch pour les nouveaux ordres tout en laissant les annulations et les interrogations. L'équipe gèle les stratégies concernées, compare les journaux locaux et les exécutions de la venue, identifie une exécution partielle reçue pendant la coupure et non appliquée localement. Elle corrige la position dans le système de référence après validation par le risk, annule l'ordre résiduel si la stratégie n'est plus valide, met à jour le carnet à partir d'un snapshot, puis signe la réconciliation. Les preuves conservées incluent : messages bruts de session, journaux locaux, captures des ordres, exécutions, positions avant/après, alertes, chronologie, décisions et hash de configuration.

Les erreurs à éviter : réémettre l'ordre inconnu avec un nouvel identifiant, reprendre les décisions avant validation du carnet, corriger manuellement la position sans journal, ou considérer le kill switch comme un « bouton d'arrêt total » qui empêche les annulations. Un écart de 1 action n'est pas anodin du point de vue de la réconciliation : il peut révéler un bug de traitement des exécutions partielles, un doublon, une fraîcheur de carnet ou une erreur de mapping d'instrument. Documentez-le, corrigez-le et ajoutez un contrôle de non-régression.

### Lecture pas à pas de l'atelier 8 et de la réponse à incident

| Étape / calcul | Ce qu'elle fait | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| Qualification | Évalue l'impact, les actifs touchés et la propagation possible | `score=12 severite=SEV1` | La sévérité est une aide : un humain doit la confirmer selon le risque réel |
| Contention | Actions immédiates : kill switch, suspension des nouveaux ordres | Nouveaux ordres bloqués, positions existantes protégées | Un kill switch qui laisse passer les amendements ou annulations non prévus |
| Vérification de session | Contrôle séquences, état de connexion et messages en attente | Session qualifiée, gap ou rejeu identifié | Se reconnecter sans gérer les séquences et les ordres ouverts |
| Snapshot et réconciliation | Compare ordres/positions/exécutions internes avec la venue | Écarts listés et expliqués | Corriger une position sans preuve ni journal de la correction |
| Journal d'incident | Horodate détections, décisions, commandes et communications | Chronologie unique et lisible | Plusieurs fuseaux ou horloges non synchronisées dans la même chronologie |
| Risk indisponible | Vérifie si le risque peut autoriser ou bloquer les ordres | Mode fail-closed, limites réduites ou arrêt | Continuer à envoyer en contournant le risk |
| Position divergente | Compare la position attendue et la position venue après reconnexion | Écart identifié, ordre inconnu traité sans réémission aveugle | Réémettre l'ordre ou « corriger » la position locale sans preuve |
| Clôture | Vérifie le retour dans le SLO et la réconciliation complète | Décision de reprise tracée | Déclarer la fin dès que le prix revient, avant d'avoir réconcilié |

La réponse à incident suit toujours le même ordre : **détecter, qualifier, contenir, établir la vérité, reprendre de façon contrôlée, préserver les preuves**. Le score de sévérité n'est pas une politique automatique : un incident peut être financièrement limité mais toucher la conformité ou l'intégrité des données, ce qui change la réponse.

### Dépannage

- **Reconnexion qui crée des doublons** : identifiants non stables, cache d'idempotence absent ou réconciliation incomplète.
- **Gap non récupéré** : snapshot indisponible, séquence initiale incorrecte ou file saturée.
- **Preuves incomplètes** : logs asynchrones perdus, horodatage incohérent ou rétention trop courte.

## 8.3 Quiz

1. Quels modes de défaillance devez-vous détecter en priorité ?
2. Pourquoi un redémarrage automatique peut-il aggraver un incident ?
3. Que compare une réconciliation ?
4. Quelles preuves conserver pour un audit ?
5. Pourquoi séparer mitigation et cause racine ?

> **À retenir**
> La résilience est une **chaîne de détection, contention, récupération et preuve**. Le kill switch, la réconciliation et la traçabilité sont des contrôles de sécurité ; un incident sans preuves est un incident non maîtrisé.

# Module 9 — Sécurité des systèmes de trading

> **Objectifs**
>
> - Construire un modèle de menace pour une plateforme de trading.
> - Protéger les sessions, les identités, les secrets et les ordres contre l'injection et l'usurpation.
> - Sécuriser la chaîne de build, les accès et le kill switch sans dégrader la capacité de réponse.
> - Réaliser l'atelier : auditer une configuration et prioriser les remédiations.

**Durée** : 4 h · **Prérequis** : modules 1 à 8, bases sécurité · **Atelier associé** : audit sécurité.

## 9.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 8, bases de sécurité Linux et TLS, savoir ce qu'est un certificat et une authentification ; le modèle de menace est introduit ici.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Modèle de menace | Inventaire des actifs, adversaires, accès et scénarios redoutés | Sans lui, on protège des composants secondaires et on oublie l'ordre |
| Actif / frontière de confiance | Ce qu'on protège / séparation entre zones de sécurité | Un ordre est un actif à haute valeur ; sa traversée doit être contrôlée |
| Identité de session | Credential propre à une session/stratégie/environnement | Un compte partagé empêche d'attribuer un ordre et facilite l'usurpation |
| mTLS / certificat | TLS mutuel où chaque côté présente un certificat | Authentifie la passerelle et la venue, protège les ordres en transit |
| Injection / rejeu | Message malformé ou ajouté / réémission d'un message capturé | Un champ non validé ou un ordre rejoué peut créer une exposition |
| MFA / accès d'urgence | Facteur supplémentaire / accès exceptionnel tracé | Un accès d'urgence sans expiration ni révocation est une porte dérobée |
| Moindre privilège / séparation des rôles | Chaque service/personne n'a que ses droits utiles | Le market data ne doit pas pouvoir envoyer d'ordres ; l'ops ne modifie pas les limites |
| Coffre / rotation des secrets | Stockage chiffré et renouvellement contrôlé des clés | Un secret exposé dans les logs ou l'environnement permet un ordre frauduleux |
| SBOM / provenance | Inventaire des dépendances et preuve de leur origine | Un fournisseur ou une dépendance compromise peut altérer le code |
| Kill switch indépendant | Arrêt des ordres qui ne dépend pas de l'application compromise | En cas d'intrusion, on doit pouvoir arrêter le trading même si le service est contrôlé |
| Détection comportementale | Surveillance des écarts d'ordre, de débit, de taille, de comportement | Un fraudeur authentifié est détecté par ses actions, pas par son mot de passe |
| Preuve / audit | Journal horodaté, protégé, à accès limité | Permet l'enquête et la réponse réglementaire sans exposer les secrets |

### Schéma : chemin d'un ordre et frontières

```text
zone stratégie (identité, limites) --mTLS--> zone passerelle d'ordres
                                               |- validation stricte des champs
                                               |- contrôle de risque
                                               |- journal d'audit protégé
                                               v
                                           zone venue (mTLS / session)
                                               ^
accès humain : bastion + MFA + moindre privilège, coffre de secrets, sessions tracées
kills switch : chemin séparé, actionnable sans l'application principale
```

> **En production / hedge fund** — Les secrets sont courts, stockés dans un coffre et jamais dans le code, les images ou les variables lisibles. Les identités sont séparées par stratégie, session et environnement, avec un processus de révocation immédiat. Le kill switch, la détection comportementale et les journaux d'audit sont testés comme des contrôles critiques. Une revue de code ou un test d'intrusion cherche l'ordre non autorisé, le rejeu de session et l'élévation de privilèges, pas seulement la compromission du serveur.
>
> **Erreur de débutant** — Utiliser un même compte pour toutes les stratégies, mettre une clé de session dans une variable d'environnement, journaliser des ordres en clair avec les secrets, ou croire qu'un pare-feu protège suffisamment parce que le réseau est « interne ». Une authentification MFA désactivée pour un accès d'urgence non révoqué reste une brèche.
>
> **À savoir expliquer** — Comment un modèle de menace se traduit en contrôles pour les ordres, pourquoi la validation des messages et l'anti-rejeu sont indispensables, comment mTLS et le coffre protègent les sessions, et pourquoi le kill switch doit être indépendant. Expliquez aussi comment on détecte un compte authentifié qui se comporte anormalement.

Une plateforme de trading est une cible de choix : un ordre non autorisé peut coûter cher, une fuite de stratégie peut détruire un avantage, une indisponibilité peut bloquer une position. Le modèle de menace inclut l'attaquant externe, l'insider, le fournisseur compromis, la dépendance logicielle, l'erreur de configuration, le vol de credentials et le déni de service. Chaque actif (ordres, positions, market data, secrets, code) a une valeur et chaque accès doit être justifié.

Les **sessions** doivent être authentifiées, autorisées et, si le réseau n'est pas physiquement dédié, chiffrées. Utilisez des identités par session, des secrets dans un coffre, une rotation, et une séparation des rôles. Ne partagez pas un compte entre stratégies ou environnements. Un message d'ordre doit être validé et signé si le protocole le permet ; l'**injection** d'un ordre ou d'un champ malformé doit être rejetée avant d'atteindre la venue.

Le **moindre privilège** s'applique aux humains et aux services : un service de market data n'a pas besoin d'envoyer des ordres ; un opérateur de supervision n'a pas besoin de modifier les limites de risque. Les accès d'urgence doivent être tracés et révoqués après usage. Les **secrets** ne doivent pas apparaître dans les logs, les images, les variables d'environnement lisibles ou le code.

La **chaîne de build** est une cible : dépendances, images, binaires, schémas, scripts de déploiement. Épinglez les versions, vérifiez les signatures, scannez les vulnérabilités, construisez de façon reproductible et testez les mises à jour. Un composant non patché sur le chemin des ordres est un risque majeur.

Le **kill switch** et les contrôles de risque sont des actifs de sécurité : ils doivent être indépendants du chemin de décision, testés, protégés contre l'usage non autorisé et capables de fonctionner en mode dégradé. Un attaquant qui peut désactiver le risk avant d'envoyer des ordres contourne toute la sécurité.

### Modèle de menace, actifs et frontières de confiance

Un modèle de menace utile part des actifs et des chemins d'attaque, pas d'une liste de produits. Les actifs prioritaires sont : les ordres et leur intention (stratégie, signal, quantité, prix), les positions et soldes, les credentials de session et clés de signature, les limites de risque et le kill switch, le code et les artefacts de build, les données de marché et leur intégrité, les journaux d'audit, et les données de référence. Pour chaque actif, notez la valeur pour l'attaquant, la confidentialité attendue, l'intégrité attendue, la disponibilité attendue et le propriétaire.

Les acteurs incluent l'attaquant externe opportuniste ou ciblé, l'insider malveillant ou négligent, le fournisseur ou prestataire compromis, la chaîne d'approvisionnement logicielle, le compte de service mal configuré, et l'erreur d'exploitation. Les frontières de confiance sont : Internet et accès distants, réseau bureautique, réseau de production, zone de market data, zone d'ordres, zone d'administration, zone de build et de déploiement, et coffre de secrets. Chaque traversée de frontière doit être identifiée, authentifiée, autorisée, chiffrée si nécessaire et journalisée.

| Menace | Exemple concret | Contrôle préventif | Détection |
|---|---|---|---|
| Usurpation de session | vol de clé FIX, fixation de session | mTLS, clé par session, IP allowlist, rotation | erreurs d'auth, nouvelle IP, double session |
| Injection d'ordre | champ malformé, prix/quantité aberrants | validation de schéma, contrôles pré-trade, rejet | rejets, ordres hors limites, `ClOrdID` inattendu |
| Rejeu de message | rejeu d'un ordre valide | séquence, nonce, horodatage, idempotence | doublons, séquence incohérente, âge du message |
| Élévation de privilèges | service market data autorisé à trader | identités séparées, ACL réseau, moindre privilège | appel d'API interdit, changement de rôle |
| Compromission de build | dépendance malveillante, artefact modifié | lockfile, signature, provenance, revue | écart de hash, dépendance nouvelle, alerte scanner |
| Abus insider | modification de limite, export de stratégie | MFA, séparation des tâches, double validation | accès hors horaires, export anormal, changement de config |
| Déni de service | saturation de la passerelle, épuisement de file | quotas, backpressure, limitation de débit | latence, drops, épuisement ressource |
| Fuite de secrets | secret dans un log ou une image | masquage, coffre, scan de secrets | alerte scanner, accès coffre anormal |

Les **chemins d'attaque** se documentent par scénario : « un attaquant obtient un accès en lecture au dépôt ; peut-il modifier un artefact déployé ? », « un fournisseur de market data est compromis ; peut-il envoyer un ordre ? », « un opérateur possède un accès de supervision ; peut-il désactiver le risk ? ». Pour chaque scénario, identifiez les contrôles qui cassent la chaîne et ceux qui ne font que ralentir. Un contrôle qui n'est ni testé ni surveillé n'est pas une garantie.

### Sessions, identités et validation des messages

Une session de trading doit être **nominative pour le service** : une identité par stratégie, par environnement et si possible par venue, pas un compte partagé. Authentifiez mutuellement les parties lorsque le protocole le permet (mTLS), chiffrez le transport si le réseau n'est pas physiquement dédié, et restreignez les sources par adresse ou par attestation d'identité. Les clés et certificats ont une durée de vie courte et sont renouvelés sans interruption. Côté FIX, vérifiez `SenderCompID`, `TargetCompID`, séquences, `SendingTime` avec une tolérance de dérive, `PossDupFlag` et `OrigSendingTime` ; refusez les messages dont l'horodatage est trop ancien ou trop futur, et journalisez le rejet sans divulguer de secret.

La **validation des messages** se fait avant tout effet de bord : schéma, types, bornes, champs obligatoires, taille maximale, cohérence croisée (symbole autorisé pour le compte, quantité multiple du lot, prix multiple du tick, devise, côté), et refus des champs inconnus selon la politique. Un message valide syntaxiquement mais absurde métier (prix à 0, quantité négative, notionnel énorme, instrument non autorisé) doit être rejeté par le pré-trade, pas par la venue. L'**injection** peut venir d'un champ texte, d'un identifiant, d'une désérialisation ou d'un format parseur ; n'utilisez pas d'évaluation dynamique, limitez la taille des messages et traitez les erreurs de parsing comme des événements de sécurité.

Contrôlez le **débit et la répétition** : quota par session et par stratégie, limite de messages par seconde, détection de rafale anormale, protection contre le rejeu par séquence et idempotence. Une session compromise peut envoyer des ordres valides ; la détection repose sur le comportement (volume, instruments, horaires, prix, annulations) et sur la capacité à révoquer rapidement l'identité. Prévoyez une procédure de **révocation de session** : couper l'identité, invalider les clés, annuler les ordres ouverts via un canal séparé, réconcilier et préserver les preuves.

### Secrets, chiffrement et accès d'urgence

Un secret ne doit exister qu'à l'endroit où il est utilisé et pour la durée nécessaire. Utilisez un coffre ou un HSM pour les racines de confiance, des secrets dynamiques à durée courte pour les sessions et les bases de données, et une enveloppe de chiffrement avec rotation des clés de données. Le processus de trading reçoit une référence ou un jeton éphémère, pas un mot de passe permanent. En mémoire, évitez les copies inutiles, les logs et les dumps ; en cas de compromission, considérez que tout secret chargé peut avoir fui et rotationnez-le. Les variables d'environnement sont lisibles par le processus et parfois par des diagnostics : préférez un agent local ou une API de coffre avec attestation.

Les **logs** doivent être filtrés à la source : liste noire de champs sensibles (mot de passe, clé, jeton, compte), masquage structurelle, pas de dump de message brut contenant un secret, et contrôle des journaux de debug en production. Scannez les dépôts, images et artefacts à la recherche de secrets ; un secret trouvé dans l'historique Git reste compromis même après suppression du fichier, il faut le rotationner. Les sauvegardes et exports sont chiffrés et soumis aux mêmes contrôles d'accès que la production.

L'**accès d'urgence** (break-glass) est un cas à part : il doit être possible quand le coffre ou l'authentification normale est indisponible, mais jamais silencieux. Concevez-le avec une identité dédiée, un secret scellé, une double validation ou un code à usage unique, une alerte immédiate, une durée de validité courte et une révocation automatique. L'usage doit être justifié, revu après coup et limité aux opérations nécessaires (par exemple annuler des ordres ou activer le kill switch), pas à la modification des limites ou à l'export des données. Testez la procédure et vérifiez que l'alerte arrive réellement.

### Segmentation, moindre privilège et sécurité du risk

Segmentez le réseau et les identités par fonction : zone market data en lecture seule, zone d'ordres, zone de risque, zone d'administration, zone de stockage, zone de build. Un service de market data ne doit posséder ni identité d'envoi d'ordres, ni route réseau vers la passerelle d'ordres, ni permission de modifier les limites. Un service de décision ne doit pas pouvoir modifier sa propre limite de risque ni désactiver le kill switch. Les flux sortants (egress) doivent être limités aux destinations nécessaires : une exfiltration de données ou un appel de commande vers l'extérieur est un signal fort.

Appliquez le **moindre privilège** aux humains et aux services : rôles séparés entre développeur, déployeur, opérateur de supervision, risk manager et auditeur ; séparation des tâches pour les changements de limites, les ajouts de contreparties et les corrections de position ; revue périodique des droits ; suppression des comptes inactifs. Les accès en lecture aux données de stratégie et aux positions sont aussi sensibles que l'envoi d'ordres. Utilisez des sessions d'administration avec bastion, enregistrement et MFA, et jamais un accès direct depuis un poste bureautique au réseau de production.

Le **kill switch** et le **risk** sont des actifs de sécurité de premier ordre. Ils doivent être indépendants du chemin de décision, hébergés sur un composant ou un canal distinct, protégés contre la modification non autorisée, et capables de fonctionner en mode dégradé. Un kill switch qui dépend du même processus, de la même base ou de la même identité que la stratégie peut être désactivé par la même compromission. Prévoyez au moins deux mécanismes : un arrêt logiciel avec authentification forte et double validation, et un arrêt d'infrastructure (coupure réseau ou arrêt de session côté venue) documenté. Le kill switch doit laisser passer les annulations, les interrogations de statut et la réconciliation ; il doit être testé périodiquement, y compris en conditions dégradées, et son état doit être visible et journalisé.

### Chaîne d'approvisionnement et risque fournisseur

La **chaîne de build** transforme du code et des dépendances en artefact exécuté. Protégez chaque étape : dépôts avec revue obligatoire, branches protégées, lockfiles et versions épinglées, dépendances internes miroirées et scannées, construction reproductible dans un environnement isolé, artefacts signés et publiés avec provenance (SBOM, attestation de build), déploiement qui vérifie la signature et le digest. Un pipeline compromis peut modifier le code sans toucher au dépôt ; limitez les droits du pipeline, séparez les secrets de build des secrets de production, et journalisez les accès aux artefacts. Les mises à jour de dépendances passent par une revue et des tests, pas par un merge automatique sans contrôle.

Le **risque fournisseur** couvre les logiciels, les données de marché, les venues, les hébergeurs et les prestataires. Évaluez la sécurité et la continuité, les exigences contractuelles (notification d'incident, audit, localisation des données, réversibilité), les dépendances critiques et les plans de sortie. Pour une venue ou un fournisseur de market data, vérifiez l'authentification, l'intégrité du flux, la séparation des flux, les procédures en cas de compromission et la capacité à fournir des preuves. Un fournisseur compromis peut injecter des données ou des messages : traitez ses entrées comme non fiables et validez-les comme toute autre source.

## 9.1 Détection, réponse et preuves

La **détection** doit couvrir les connexions anormales, les changements de configuration, les pics d'ordres, les rejets, les erreurs d'authentification, les accès aux secrets et les exports de données. Les logs doivent être protégés en intégrité et conservés selon les obligations.

### Détection comportementale et corrélation

La détection d'un abus sur une plateforme de trading ne se limite pas aux signatures : un ordre autorisé peut être malveillant. Construisez des détections sur les comportements et les invariants métier. Exemples : ordre sur un instrument hors du périmètre de la stratégie, quantité ou notionnel dépassant l'historique, pic d'annulations, envoi depuis une nouvelle adresse ou une nouvelle session, connexion hors horaires, changement de limite de risque hors procédure, accès au coffre sans déploiement associé, export massif de ticks ou de positions, lecture de secrets par un service qui ne les utilise pas, apparition d'un binaire non signé, modification de configuration sans changement approuvé. Chaque détection doit préciser la source, le seuil, la fenêtre, le risque de faux positif et la réponse attendue.

Corrélez les journaux de session, d'ordres, d'accès, de configuration, de build et d'infrastructure dans un système central avec horodatage cohérent et identifiants communs (`ClOrdID`, identité de service, session, adresse, hash d'artefact). Une alerte isolée sur un rejet est du bruit ; la même identité qui obtient une erreur d'authentification, puis se reconnecte depuis une autre adresse et envoie un ordre hors limite est une chaîne d'attaque. Utilisez des **tokens canaris** (credentials factices, fichiers leurres, comptes de test) pour détecter les accès non autorisés et les exfiltrations. Surveillez aussi les contrôles eux-mêmes : un kill switch désactivé, un journal d'audit arrêté, un agent de sécurité absent ou une horloge non synchronisée sont des alertes de sécurité de haute gravité.

Les alertes doivent être classées par gravité et par conséquence : accès non autorisé à une capacité d'envoi d'ordres, modification du risk ou du kill switch, fuite de secret, altération d'artefact, exfiltration de données de marché, déni de service. Pour chaque gravité, définissez un délai d'accusé, un canal, un responsable et une procédure d'escalade. Testez les détections avec des exercices contrôlés (red team, tabletop, injection d'événements synthétiques) et mesurez le taux de faux positifs et le temps de détection. Une règle qui n'a jamais été testée ne fait pas partie du dispositif.

### Réponse à incident de sécurité et preuves

En cas de suspicion de compromission, la priorité est de protéger les actifs et de préserver les preuves, pas de rétablir le service le plus vite possible. Construisez une séquence : **détecter et qualifier** (quelles identités, quels ordres, quelles données, quelle gravité) ; **contenir** (révoquer les identités et secrets concernés, isoler les hôtes, bloquer les flux, activer le kill switch si des ordres peuvent être émis) ; **préserver** (copier les journaux, images mémoire si nécessaire, captures réseau, horodatages, configurations, hashes) ; **éradiquer** (corriger la vulnérabilité, reconstruire les systèmes à partir d'artefacts propres) ; **récupérer** (réconciliation complète, vérification des positions et ordres, surveillance renforcée) ; **clôturer** (rapport, actions, notification réglementaire si requise). Ne réutilisez pas une machine compromise sans reconstruction vérifiée ; ne rotationnez pas un secret avant d'avoir compris son usage, sauf risque immédiat, car vous perdriez une preuve.

Les **preuves** de sécurité comprennent : journaux d'authentification et de session, journaux d'accès au coffre, journaux de configuration et de changement, alertes et acquittements, captures réseau, hashes des artefacts déployés, résultats de scan, SBOM, rapports d'analyse, chronologie et décisions. Préservez l'intégrité par hash ou signature et documentez la chaîne de conservation. Pour les journaux de trading liés à un incident, appliquez un gel de rétention et empêchez toute purge automatique. Vérifiez que les preuves restent lisibles avec leurs schémas et versions d'outils.

## 9.2 Atelier — Auditer une configuration

**Objectif** : identifier les écarts et proposer un plan de remédiation priorisé.

```python
from __future__ import annotations


config = {
    "mfa_for_operators": False,
    "session_encrypted": True,
    "secrets_in_vault": False,
    "least_privilege": True,
    "kill_switch_tested": True,
    "audit_log_protected": True,
    "code_signed": False,
    "vendor_review_done": True,
    "market_data_can_send_orders": True,
}
findings: list[tuple[str, str]] = []
if not config["mfa_for_operators"]:
    findings.append(("haute", "MFA absente pour les operateurs"))
if not config["session_encrypted"]:
    findings.append(("haute", "session non chiffree"))
if not config["secrets_in_vault"]:
    findings.append(("haute", "secrets hors coffre"))
if not config["least_privilege"]:
    findings.append(("haute", "moindre privilege non applique"))
if not config["kill_switch_tested"]:
    findings.append(("haute", "kill switch non teste"))
if not config["audit_log_protected"]:
    findings.append(("moyenne", "journal d'audit non protege"))
if not config["code_signed"]:
    findings.append(("moyenne", "artefacts non signes"))
if not config["vendor_review_done"]:
    findings.append(("moyenne", "revue fournisseur absente"))
if config["market_data_can_send_orders"]:
    findings.append(("haute", "service market data autorise a envoyer des ordres"))
for severity, message in sorted(findings):
    print(f"[{severity}] {message}")
print(f"total={len(findings)}")
```

**Travail demandé** :

1. Pourquoi un service de market data ne doit-il jamais pouvoir envoyer d'ordres ? Quelles frontières réseau et identités appliquez-vous ?
2. Proposez une rotation de secrets sans interrompre les sessions. Quels mécanismes de double secret ou de grâce ?
3. Un opérateur a besoin d'un accès d'urgence pour annuler des ordres. Comment le concevoir, le tracer et le révoquer ?
4. Quelles alertes de sécurité sont pertinentes pour une passerelle d'ordres ? Classez-les par gravité.
5. Comment vérifier qu'un binaire déployé est bien celui qui a été construit et revu ?

**Résultat attendu** : quatre constats, dont MFA, secrets et séparation market data/ordres en haute, et signature en moyenne. Le tri `sorted` affiche les sévérités par ordre alphabétique ; en production, triez par risque métier et effort.

### Extension de l'atelier — priorisation par risque et effort

Le tri alphabétique du code d'atelier n'est pas une priorisation. En production, classez les remédiations par **risque** (impact potentiel × probabilité) et par **effort** (coût et délai), puis par dépendance. Une faille qui permet d'envoyer des ordres est plus prioritaire qu'une signature manquante qui permet seulement de détecter une altération après coup. Le bloc suivant calcule un score et propose un ordre de traitement, en séparant les actions d'urgence, les actions planifiées et les preuves à conserver.

```python
from __future__ import annotations


findings = [
    {"id": "F1", "label": "MFA absente operateurs", "impact": 4, "probabilite": 4, "effort": 2, "bloquant": True},
    {"id": "F2", "label": "secrets hors coffre", "impact": 5, "probabilite": 3, "effort": 3, "bloquant": True},
    {"id": "F3", "label": "market data peut trader", "impact": 5, "probabilite": 5, "effort": 2, "bloquant": True},
    {"id": "F4", "label": "artefacts non signes", "impact": 4, "probabilite": 3, "effort": 2, "bloquant": False},
]


def priorite(finding: dict) -> tuple[int, int, str]:
    risque = finding["impact"] * finding["probabilite"]
    return (-risque, finding["effort"], finding["id"])


for finding in sorted(findings, key=priorite):
    risque = finding["impact"] * finding["probabilite"]
    delai = "immediat" if finding["bloquant"] or risque >= 20 else "planifie_30j"
    print(f"{finding['id']} risque={risque:02d} effort={finding['effort']} delai={delai} {finding['label']}")
print(f"bloquants={sum(1 for f in findings if f['bloquant'])}")
```

Ce classement doit être revu par le propriétaire du risque et non uniquement par l'équipe technique : un impact de 5 sur la capacité d'envoi d'ordres justifie une remédiation immédiate, même si l'effort est élevé. Pour chaque constat, conservez la preuve de correction : capture de configuration, résultat de test, journal de déploiement, validation du kill switch, test de séparation réseau. Un constat fermé sans test de non-régression peut réapparaître lors d'une reconstruction ou d'un changement d'identité.

### Cas d'incident — clé de session exfiltrée

Un secret de session FIX apparaît dans un journal de debug conservé sur un serveur de supervision. L'analyse attribue l'exposition à une capture de message trop verbeuse activée lors d'un incident précédent. Les actions sont : révoquer et rotationner la clé, invalider les sessions dépendantes, examiner les journaux d'ordres et de session pour toute activité anormale sur la période d'exposition, activer le kill switch si des ordres suspects sont détectés, préserver les journaux et captures, vérifier qui a eu accès au serveur, corriger la masquage et le niveau de log, ajouter un scan de secrets et une règle de détection d'accès au coffre. La leçon n'est pas seulement « ne pas logger de secret » : c'est que les journaux de debug de production sont un actif sensible et doivent avoir une durée de vie courte, un accès restreint et une masquage par défaut.

### Pièges fréquents

- **Croire que le chiffrement suffit** : une session chiffrée avec un secret volé reste usurpable. Combinez chiffrement, authentification forte, autorisation par comportement et rotation.
- **Mettre le kill switch dans le même processus que la stratégie** : une compromission ou un crash du processus désactive aussi la protection.
- **Accès de secours permanent** : un compte partagé ou une clé statique « au cas où » devient la voie d'accès la moins contrôlée.
- **Scanner seulement les images finales** : les dépendances et secrets peuvent être dans les couches, les caches de build ou les dépôts internes.
- **Journaliser trop** : trop de données sans protection augmente la surface de fuite et noie les alertes ; journalisez ce qui est nécessaire, protégez l'audit séparément.

### Lecture pas à pas de l'atelier 9 et de l'audit de sécurité

| Constat / contrôle | Ce qu'il vérifie | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| MFA et accès humains | Facteurs, comptes nominatifs, accès d'urgence | Constat en haute si MFA absent | Un accès d'urgence permanent non révoqué annule le contrôle |
| Secrets | Coffre, rotation, absence dans le dépôt, l'image et les logs | Constat en haute si secret exposé | Un secret présent dans un historique Git reste exploitable après suppression du fichier |
| Séparation market data / ordres | Identités et droits distincts par service | Constat en haute si le market data peut envoyer des ordres | Un même certificat partagé entre lecture et écriture |
| Signature / intégrité | Signature des messages ou des artefacts critiques | Constat en moyenne pour le jeu fourni | Une signature non vérifiée à la réception n'apporte aucune garantie |
| Priorisation | Croise sévérité, risque métier, exploitabilité et effort | Actions ordonnées par risque réel | Le tri alphabétique (`sorted`) n'est pas une priorisation de risque |
| Extension pondérée | Ajoute probabilité, impact et coût de remédiation | Classement argumenté | Un score pondéré sans justification reste une opinion |
| Cas clé exfiltrée | Révoque et fait tourner la clé, vérifie les logs, évalue les ordres émis | Mesures tracées, pas d'ordre non autorisé | Faire tourner la clé sans préserver les preuves ni vérifier l'usage abusif |
| Réponse complète | Kill switch si nécessaire, notification, correction, contrôle ultérieur | Incident clos avec preuves | Se limiter à la rotation de clé sans vérifier les sessions actives |

Un audit de sécurité produit des constats **vérifiés par des preuves**, pas des déclarations de configuration. Pour chaque constat, indiquez comment vous l'avez observé, l'impact concret sur les ordres ou les données, la correction proposée et le test qui prouvera la correction.

### Dépannage

- **Service qui ne démarre plus après restriction** : identités, capabilities, chemins autorisés ou secrets.
- **Rotation qui casse les sessions** : absence de double secret, cache trop long ou redémarrage non coordonné.
- **Audit incomplet** : logs non protégés, horodatage incohérent ou rétention trop courte.

## 9.3 Quiz

1. Quels actifs protéger en priorité dans une plateforme de trading ?
2. Pourquoi la séparation market data / ordres est-elle critique ?
3. Comment protéger les secrets et les sessions ?
4. Pourquoi le kill switch doit-il être indépendant du chemin de décision ?
5. Quelles preuves de sécurité conserver pour un audit ?

> **À retenir**
> La sécurité d'une plateforme de trading est une **séparation des privilèges et des chemins** : identités fortes, secrets protégés, sessions chiffrées, build signé, kill switch testé et détection des abus. Un ordre autorisé à tort est déjà un incident.

# Module 10 — Projet réel et runbook

> **Objectifs**
>
> - Assembler les briques du cours dans une plateforme de market data et de passerelle d'ordres.
> - Produire un dossier de conception, un runbook et des preuves d'acceptation.
> - Définir les critères de mise en production, de basculement et de rollback.
> - Réaliser l'atelier final : valider les preuves et rendre un verdict.

**Durée** : 5 h · **Prérequis** : modules 1 à 9 · **Atelier associé** : projet final.

## 10.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 9, savoir lire un dossier d'architecture, un tableau de métriques et une procédure d'exploitation ; les notions de preuve et de cutover sont définies ici.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Dossier de conception | Document versionné : flux, schémas, sessions, budgets, risques, modes de panne, décisions | Permet de relire et défendre le système sans dépendre d'une personne |
| ADR | Décision d'architecture avec contexte, options, choix et conséquences | Trace pourquoi on a choisi tel protocole, telle colocation ou tel stockage |
| Contrat / schéma | Définition explicite des messages, champs, unités et versions | Une incompatibilité de contrat peut produire un ordre ou un tick faux |
| Rejeu déterministe | Rejouer les mêmes données et la même version de code donne le même résultat | Prouve qu'un incident peut être analysé et qu'un backtest est reproductible |
| Données de référence | Référentiels des instruments, venues, horaires, ticks sizes, calendars | Un référentiel périmé rejette ou transforme mal les ordres |
| Preuve d'acceptation | Test ou mesure reproductible qui autorise le go-live | Un « ça marche » verbal ne survit pas à une revue ou un incident |
| Traçabilité | Lien entre exigence, conception, test, preuve et version | Permet de savoir quelle preuve couvre quel risque |
| Runbook | Procédure de démarrage, diagnostic, reconnexion, réconciliation, bascule, rollback | Le système doit rester exploitable quand l'auteur n'est pas disponible |
| Migration / cutover | Passage contrôlé de l'ancien au nouveau système, avec bascule et retour | Un cutover non testé peut bloquer les ordres ou perdre des exécutions |
| Rollback / roll-forward | Retour arrière / correction en avançant | Exige des preuves et une procédure testée, pas une intuition |
| Go/no-go | Revue formelle des preuves et risques résiduels avant mise en production | Décision nommée, horodatée et documentée |
| TCO | Coût total : matériel, réseau, baie, licences, exploitation, support | Un gain de latence doit être justifié par sa valeur et son coût durable |
| Post-mortem | Analyse sans blâme et plan d'actions après incident | Ferme la boucle entre exploitation et conception |

### Schéma : du marché à la preuve opérationnelle

```text
market data -> carnet -> décision -> contrôles risk -> order entry -> venue -> exécution
                                                                    |
stockage ticks + journaux d'audit + réconciliation <----------------+
         |
         v
rejeu déterministe -> preuves (p99, gaps, rejeu, rollback, sécurité)
         |
         v
revue go/no-go -> cutover/canary -> exploitation -> runbook -> post-mortem
```

> **En production / hedge fund** — Le dossier de conception et le runbook sont des livrables de première classe, versionnés avec le code. Chaque preuve est liée à une version de code, de configuration et de données ; les exercices de panne (perte de session, gap, position divergente, rollback) sont chronométrés. En revue finale, on demande moins « combien de tests passent ? » que « quelle preuve couvre ce risque et comment le sait-on ? ».
>
> **Erreur de débutant** — Livrer seulement du code, considérer qu'une démo vaut une preuve d'acceptation, ou rédiger un runbook que personne n'a exécuté. Un rejeu qui dépend d'un fichier modifié à la main ou d'une horloge locale n'est pas déterministe.
>
> **À savoir expliquer** — Ce qui rend un rejeu déterministe, comment une exigence se relie à une preuve et à une version, ce que contient un runbook utile en incident, et comment se décide un go/no-go. Expliquez aussi pourquoi un cutover exige un plan de rollback et comment le TCO influence les choix de latence.

Le projet final relie les flux : ingestion de market data, reconstruction de carnet, décision, contrôles pré-trade, envoi d'ordres, gestion des accusés et exécutions, stockage des ticks, supervision, sécurité et conformité. Le livrable n'est pas seulement du code : c'est un **système exploitable** avec une architecture, des contrats, des preuves et des procédures.

Le **dossier de conception** décrit les venues, les symboles, les sessions, les flux, les schémas de messages, les séquences, les files, les budgets de latence, les limites de risque, les dépendances, les modes de défaillance et les choix. Il inclut un schéma de topologie, les identités, les secrets, les environnements et les procédures de déploiement.

Le **runbook** contient : vérifications avant ouverture, ordre de démarrage, contrôles de santé, diagnostic par symptôme, gestion des gaps, reconnexion, réconciliation, kill switch, basculement, rollback, contacts et escalade. Les commandes et les identifiants de configuration doivent être paramétrés, pas mémorisés.

Les **preuves d'acceptation** sont mesurables : latence tick-to-trade sous budget à la charge cible, taux de gaps récupérés, zéro écart de réconciliation sur la fenêtre de test, contrôles pré-trade testés, kill switch testé, audit complet, sécurité sans constat bloquant, et rollback réussi. Une preuve non mesurée n'existe pas.

### Architecture, contrats et décisions

Le dossier d'architecture doit permettre à un ingénieur qui n'a pas participé au projet de comprendre le système et de l'exploiter. Commencez par le contexte et les flux : sources de market data, protocoles, venues, frontières de confiance, composants de décision, de risque, de passerelle d'ordres, de stockage, de supervision et de reporting. Décrivez chaque composant par sa responsabilité, son état, ses entrées/sorties, ses contrats, ses dépendances, son budget de latence et son mode de défaillance. Un schéma unique trop détaillé devient illisible ; préférez un schéma de contexte, un schéma de conteneurs et des séquences pour les flux critiques (ingestion, décision, ordre, accusé, exécution, gap, reconnexion, réconciliation).

Les **contrats** incluent les schémas de messages avec version, les unités (prix en ticks ou en centimes, quantités entières, timestamps en nanosecondes avec domaine), les contraintes (champs obligatoires, bornes, cardinalités), les garanties de livraison (au plus une fois, au moins une fois, exactly-once avec idempotence), les ordres de séquence, les règles de compatibilité et les exemples valides et invalides. Un contrat sans test de validation n'est pas un contrat. Les contrats entre composants internes doivent être aussi explicites que ceux avec la venue : c'est souvent à l'interface entre le carnet, la décision et le risk que naissent les incohérences.

Les **décisions d'architecture** (ADR) consignent le problème, les options, les critères, la décision, les conséquences et les conditions de révision. Exemples : choix d'un bus de messages, d'un format binaire, d'un modèle de stockage, d'une topologie active/passive ou active/active, d'un mécanisme d'idempotence, d'une stratégie de partitionnement. Une décision réversible a un coût de retour arrière ; une décision irréversible (format de données historique, protocole de session, modèle d'identité) mérite plus de preuves. La revue d'architecture doit inclure un représentant exploitation, un représentant sécurité et un représentant risk, pas seulement des développeurs.

Les **exigences non fonctionnelles** sont chiffrées : budget de latence par étage, débit soutenu et en rafale, disponibilité attendue, RTO/RPO, rétention, capacité de stockage, nombre de symboles, limites de la venue, coût mensuel cible, niveau de sécurité, observabilité et maintenabilité. « Rapide », « fiable » ou « scalable » ne sont pas des exigences. Reliez chaque exigence à un test d'acceptation et à une preuve. Si une exigence ne peut pas être mesurée dans l'environnement de recette, indiquez la méthode de mesure en production et le risque résiduel.

### Critères d'acceptation et traçabilité

Un critère d'acceptation doit être **observable**, **reproductible** et **défini avant l'exécution** : condition initiale, action, résultat attendu, tolérance, preuve. « Le carnet est correct » n'est pas un critère ; « après un snapshot et le replay de 10 000 incréments avec 3 gaps injectés, le carnet reconstruit est identique au carnet de référence sur tous les niveaux et la séquence finale est 20 007 » en est un. Les tests d'acceptation couvrent les chemins nominaux, les erreurs, les limites, les pannes et les transitions : démarrage à froid, warm-up, gap, reconnexion, doublon, timeout, rejet, exécution partielle, saturation, rotation de secret, rollback, rejeu.

Construisez une **matrice de traçabilité** reliant besoin, exigence, test, résultat, preuve et responsable. Une exigence sans test est un risque non couvert ; un test sans exigence peut être un test exploratoire utile mais ne prouve pas l'acceptation. Pour chaque preuve, indiquez l'emplacement, le format, l'horodatage, la version du code et de la configuration, et l'environnement. Les résultats de tests doivent être reproductibles : un rapport sans version d'artefact ni jeu de données n'est pas une preuve exploitable.

| Domaine | Preuve attendue | Tolérance exemple | Piège |
|---|---|---|---|
| Latence | histogrammes avec charge, n, fenêtre | p99 <= budget à charge cible | moyenne seule, charge fermée |
| Intégrité carnet | replay + comparaison de référence | 0 écart sur séquences | ignorer les gaps injectés |
| Risk | scénarios limites et rejets | 100 % des limites testées | tester seulement le cas nominal |
| Reconnexion | scénario coupure + ordres en vol | 0 doublon, 0 ordre inconnu | ne pas tester l'accusé perdu |
| Sécurité | scan, SBOM, signature, audit | 0 constat bloquant | preuve non liée à l'artefact |
| Rollback | exercice chronométré | RTO défini, réconciliation OK | procédure jamais exécutée |

### Coût, capacité et exploitation

Le **coût total** d'une plateforme de trading dépasse la facture de calcul : stockage des ticks et des journaux, réplication, bande passante et multicast, licences, environnements de recette, outils d'observabilité, coffre et HSM, audits, temps d'astreinte et coût des incidents. Modélisez le coût unitaire (par gigaoctet ingéré, par million de messages, par symbole, par ordre) et vérifiez qu'il reste compatible avec la valeur de la stratégie. Une rétention trop longue sans compression ni archivage peut coûter plus que la valeur des données ; une rétention trop courte peut empêcher le rejeu et la conformité.

La **capacité** se dimensionne avec les pics, les réplicas, les snapshots, les compactions, les rejeux et la marge d'exploitation. N'oubliez pas les coûts de rafale : une réindexation, un rattrapage après panne ou un rejeu de plusieurs jours consomment beaucoup plus que le régime nominal. Documentez les profils de charge, les limites de la venue, les quotas et les procédures de montée en charge. Pour chaque composant, sachez quel est le goulot d'étranglement en premier et quelle action le soulage (horizontal, vertical, archivage, réduction de périmètre).

L'**exploitabilité** se conçoit dès l'architecture : journaux structurés, métriques, traces, sondes de santé, commandes de diagnostic, procédures de sauvegarde et restauration, mécanisme de drainage, moyens de désactiver proprement un composant. Un système sans mode « lecture seule » ou sans moyen de geler une stratégie individuellement oblige à des arrêts brutaux. Prévoyez des points de contrôle d'exploitation dans les revues de conception et un **Operational Readiness Review** avant la mise en production : runbook testé, astreinte formée, alertes acquittées, accès vérifiés, sauvegardes restaurées, rollback exercé.

## 10.1 Rejeu, preuves et runbook

Le **projet** doit aussi démontrer la **rejouabilité** : à partir des ticks stockés, on doit pouvoir reconstruire un carnet et rejouer une décision dans les mêmes conditions. Sans version de schéma, de configuration et de code, le rejeu n'est pas reproductible.

### Rejeu déterministe et données de référence

Un rejeu reproductible exige de figer toutes les entrées : ticks avec timestamps de venue et de réception, carnets initiaux, données de référence (symboles, tick size, lot size, calendriers, limites), versions de schéma, code et artefacts, configuration, graine de génération, paramètres de stratégie, et fuseau ou domaine d'horloge. Le rejeu doit être **déterministe** : mêmes entrées, mêmes sorties décisionnelles, mêmes messages d'ordre, aux timestamps près si l'horloge est exclue. Si le système utilise l'heure courante, l'aléatoire, un cache partagé, un ordre non déterministe de dictionnaire ou une file concurrente, rendez ces facteurs explicites ou corrigez-les avant de conclure que le rejeu est fiable.

Organisez le rejeu en trois niveaux : **rejeu brut** (relire les événements et vérifier le décodage et les séquences), **rejeu de carnet** (reconstruire les carnets et comparer aux snapshots de référence), **rejeu de décision** (exécuter la stratégie et comparer les ordres émis, avec les contrôles pré-trade). Pour chaque niveau, définissez un critère de comparaison : égalité exacte des champs, tolérance sur les timestamps, ensemble des ordres, ou métriques agrégées. Une comparaison qui ignore les timestamps peut manquer un changement de latence ; une comparaison exacte des IDs peut échouer à cause d'un compteur non réinitialisé. Documentez le critère.

Le **stockage** doit préserver l'ordre et la version : Parquet partitionné par date et par venue, colonnes typées, schéma versionné et compatible, métadonnées de provenance. Évitez de modifier les données historiques en place ; créez des versions ou des vues. Pour les données personnelles ou sensibles, appliquez la minimisation, le chiffrement et la rétention ; un rejeu de production en environnement de développement doit être anonymisé ou limité à des données synthétiques. Conservez les fichiers de référence et les snapshots nécessaires ; sans eux, le rejeu ne peut pas reconstruire l'état initial.

### Runbook : structure, diagnostic et commandes

Un runbook utile est organisé par **symptôme**, pas par composant seul. Pour chaque symptôme (pas de ticks, latence élevée, gap, session down, accuse manquant, position divergente, rejet en masse, kill switch actif, stockage saturé, alerte sécurité), donnez : signaux observables, questions de qualification, actions immédiates ordonnées, actions interdites, critères d'escalade, propriétaire, commandes paramétrées et preuves à collecter. Les commandes ne doivent pas contenir d'identifiants en dur ni de secrets ; utilisez des variables d'environnement ou un outil d'exploitation qui résout les identifiants via le coffre.

Le diagnostic procède par élimination : vérifier d'abord la cohérence temporelle et la fraîcheur, puis la connectivité et l'authentification, puis les séquences et le carnet, puis les files et la capacité, puis le risk et les limites, puis le stockage. Ne redémarrez jamais un composant avant d'avoir conservé les journaux et l'état, et vérifiez si le redémarrage peut réémettre des ordres ou perdre un carnet en cours de rattrapage. Un runbook doit inclure des **arbres de décision** simples : par exemple, si le gap est récupérable par snapshot en moins de X ms, resynchroniser et reprendre ; sinon, geler la stratégie et escalader. Définissez X en fonction du risque et de la volatilité, pas au hasard.

Les procédures de **basculement** et de **rollback** doivent préciser l'ordre exact : geler les nouveaux ordres, drainer ou annuler selon la politique, attendre les accusés, réconcilier, basculer la session ou le leader, vérifier l'identité et le fencing, reconstruire le carnet, vérifier les positions, reprendre progressivement. Chaque étape a un critère de succès et un point de non-retour. Testez le runbook avec une personne qui n'a pas écrit le système : les ambiguïtés et les connaissances tacites apparaissent immédiatement. Datez et versionnez le runbook ; un runbook périmé est dangereux.

### Migration, cutover et décommissionnement

Une migration (nouvelle passerelle, nouveau format, nouveau stockage, nouvelle venue) se fait par étapes réversibles : préparer les deux chemins, exécuter en parallèle ou en ombre, comparer, basculer un périmètre limité, étendre, puis décommissionner. Le **cutover** doit prévoir une fenêtre, un gel des changements, une communication, un plan de retour arrière et une réconciliation post-bascule. Si les deux systèmes peuvent envoyer des ordres, assurez-vous qu'un seul est autorisé à le faire pour chaque compte à tout instant, avec un fencing vérifiable.

La **migration de données** respecte expand/contract : ajouter le nouveau schéma ou champ sans casser les lecteurs, écrire dans les deux formats pendant une période, migrer par lots avec reprise et contrôle de comptage, basculer la lecture, puis retirer l'ancien format après vérification. Conservez les données sources jusqu'à validation et prévoyez un moyen de rejouer ou de restaurer. Le décommissionnement inclut la révocation des identifiants, la suppression ou l'archivage des données selon la rétention, la mise à jour de l'inventaire, des runbooks, des alertes et des tests. Un ancien système oublié avec une connexion active est une porte dérobée opérationnelle et un risque de sécurité.

## 10.2 Atelier — Valider les preuves finales

**Objectif** : vérifier les preuves minimales et rendre un verdict de mise en production.

```python
from __future__ import annotations


evidence = {
    "tick_to_trade_p99_us": 95,
    "budget_us": 120,
    "gap_recovery_rate_pct": 100,
    "reconciliation_breaks": 0,
    "risk_checks_tested": True,
    "kill_switch_tested": True,
    "audit_complete": True,
    "security_blocking_findings": 0,
    "rollback_tested": True,
    "runbook_complete": True,
}
checks = {
    "latence": evidence["tick_to_trade_p99_us"] <= evidence["budget_us"],
    "gaps": evidence["gap_recovery_rate_pct"] >= 99,
    "reconciliation": evidence["reconciliation_breaks"] == 0,
    "risk": evidence["risk_checks_tested"],
    "kill_switch": evidence["kill_switch_tested"],
    "audit": evidence["audit_complete"],
    "securite": evidence["security_blocking_findings"] == 0,
    "rollback": evidence["rollback_tested"],
    "runbook": evidence["runbook_complete"],
}
for name, ok in checks.items():
    print(f"{name}={'OK' if ok else 'KO'}")
print(f"verdict={'PRET' if all(checks.values()) else 'NON PRET'}")
```

**Travail demandé** :

1. Pourquoi un taux de gaps récupérés de 100 % sur une fenêtre de test ne garantit-il pas la production ? Quelles conditions supplémentaires ?
2. Rédigez la procédure de reconnexion : détection, décision, resynchronisation, vérification des ordres ouverts, réconciliation.
3. Un écart de réconciliation de 1 action apparaît. Est-ce bloquant ? Comment l'investiguer et le documenter ?
4. Le rollback échoue en recette. Que faites-vous avant la mise en production ?
5. Proposez trois indicateurs de santé et trois alertes pour la première semaine d'exploitation.

**Résultat attendu** : neuf `OK` et `verdict=PRET` pour le jeu de preuves fourni. En réalité, le verdict doit être confirmé par une revue humaine, un plan de communication et une fenêtre approuvée.

### Extension de l'atelier — preuves pondérées, hypothèses et coût

Le verdict binaire `PRET/NON PRET` du code principal masque la qualité des preuves : une preuve déclarée « OK » sans mesure, sans fichier source ni sans version n'a pas la même valeur qu'une preuve chiffrée et reproductible. Le bloc suivant associe à chaque preuve un poids, une source et un statut, calcule le score d'acceptation, distingue les preuves manquantes des preuves insuffisantes, et estime le coût de stockage avec les hypothèses retenues.

```python
from __future__ import annotations


evidence = {
    "latence": {"weight": 3, "status": "OK", "source": "histogrammes/run-42.json", "mandatory": True},
    "gaps": {"weight": 2, "status": "OK", "source": "tests/gaps-report.txt", "mandatory": True},
    "reconciliation": {"weight": 3, "status": "OK", "source": "recon/signoff-2026-12-24.pdf", "mandatory": True},
    "rollback": {"weight": 3, "status": "OK", "source": "drills/rollback-17.log", "mandatory": True},
    "securite": {"weight": 3, "status": "KO", "source": "audit/open-findings.md", "mandatory": True},
    "runbook": {"weight": 1, "status": "OK", "source": "runbook/v1.4.md", "mandatory": False},
}
total = sum(item["weight"] for item in evidence.values())
earned = sum(item["weight"] for item in evidence.values() if item["status"] == "OK")
mandatory_ko = [name for name, item in evidence.items() if item["mandatory"] and item["status"] != "OK"]
missing_source = [name for name, item in evidence.items() if item["status"] == "OK" and not item["source"]]
print(f"score_acceptation={earned}/{total}={earned / total:.1%}")
print(f"mandatory_ko={sorted(mandatory_ko)}")
print(f"missing_source={sorted(missing_source)}")
print(f"verdict={'PRET' if not mandatory_ko and not missing_source and earned / total >= 0.8 else 'NON PRET'}")

budget_go = 803.09
replicas = 3
compression = 2.5
retention_days = 30
raw_go_day = budget_go * compression / replicas
archived_go = raw_go_day * retention_days
print(f"stockage_moyen_estime_go_jour={raw_go_day:.2f} taille_30j={archived_go:.1f} Go")
print(f"hypotheses=pic_x4,replicas={replicas},compression={compression},retention={retention_days}j")
```

Notez que ce calcul réutilise une hypothèse de stockage avec pic : en acceptation, documentez si le chiffre retenu est une moyenne, un pic ou une enveloppe de capacité. Un verdict `NON PRET` avec un score de 83 % illustre le principe des **contrôles obligatoires** : une preuve de sécurité manquante ne se compense pas par la qualité des autres. Le score ne remplace ni la revue humaine ni la décision d'exploitation.

### Post-mortem de projet et préparation de l'exploitation

Avant la mise en production, faites un post-mortem de la phase de projet : quels tests ont révélé des défauts tard, quelles hypothèses de latence ou de capacité se sont révélées fausses, quels incidents de recette ont eu lieu, quelles actions restent ouvertes. Le post-mortem n'est pas un rapport de faute : il identifie les contrôles qui manquaient et les connaissances à transférer. Inventoriez aussi les **risques résiduels** acceptés : un fournisseur non audité, une dépendance non patchée, un scénario de panne non testé, une charge de pointe estimée mais non mesurée. Chaque risque accepté a un propriétaire, une justification et une date de réexamen.

Préparez la première semaine d'exploitation avec un plan de surveillance renforcée : revue quotidienne des métriques, des gaps, des rejets, des positions et des alertes ; astreinte identifiée ; critères de sortie de la période de stabilisation ; et procédure de retour arrière toujours disponible. Définissez les indicateurs et alertes de la semaine 1 : par exemple, taux de gaps récupérés, p99 tick-to-trade à la charge réelle, écarts de réconciliation, nombre d'ordres rejetés, latence de reconnexion, dérive d'horloge. Fixez un seuil d'escalade et une revue de fin de semaine pour décider si le périmètre peut être étendu.

Le **rejeu de production** doit être rester possible après la mise en production : conservez les ticks, les décisions, les ordres et les configurations avec leur version. Un rejeu qui ne fonctionne que sur les données de test ne prouve rien sur la production. Testez périodiquement un rejeu d'une journée récente et comparez les résultats à la trace de production ; un écart devient une opportunité de détecter une dérive de configuration, de code ou de données de référence.

### Pièges fréquents du projet

- **Preuve auto-déclarée** : un tableau de « OK » sans fichier, sans date et sans version n'est pas une preuve.
- **Recette trop propre** : pas de gaps, pas de doublons, pas de rafales, pas de coupures ; le système semble prêt mais échoue au premier incident.
- **Rejeu non déterministe** : horloge, aléatoire, concurrence ou ordre de dictionnaire non maîtrisés.
- **Runbook théorique** : jamais exécuté par une personne différente de l'auteur, commandes non testées.
- **Rollback non testé** : documenté mais jamais chronométré avec des ordres en vol et un schéma migré.
- **Coût oublié** : réplicas, snapshots, rejeux, observabilité, recette et astreinte absents du budget.
- **Transition d'exploitation** : pas de propriétaire, pas d'astreinte, pas de canal ni de procédure de passation.

### Lecture pas à pas de l'atelier 10 et du verdict final

| Étape / preuve | Ce qu'elle vérifie | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| Preuves fonctionnelles | Cycle ordre, carnet, risk, stockage et rejeu | Neuf `OK` sur le jeu fourni | Une démo manuelle ne remplace pas un test reproductible |
| Rejeu déterministe | Même code, même schéma, mêmes données donnent le même résultat | Résultat identique, version tracée | Dépendre d'un fichier modifié, d'une horloge locale ou d'un ordre non déterministe |
| Performance | p99 tick-to-trade et tick-to-ack sous budget | Mesures dans les seuils et la marge | Comparer des percentiles de régimes de marché différents |
| Résilience | Perte de session, gap, ordre inconnu, rollback | Procédures exécutées avec temps borné | Scénario de panne non testé ou rollback jamais rejoué |
| Sécurité / conformité | Séparation des rôles, secrets, audit et preuves conservées | Aucun constat bloquant | Considérer un contrôle déclaré sans preuve d'exécution |
| Coût et capacité | Capacité sûre, stockage, marge et TCO | Décision argumentée | Retenir le maximum mesuré sans réserve pour panne ou pic |
| Runbook et exploitation | Commandes, diagnostic, contacts, bascule, kill switch | Mode d'emploi testé par une autre personne | Runbook non relu ou chemins non paramétrés |
| Extension pondérée | Preuves critiques pondérées, hypothèses et incertitudes | Verdict robuste, pas seulement une moyenne | Un score global élevé peut masquer une preuve critique manquante |
| Verdict | Synthèse et décision humaine | `verdict=PRET` pour le jeu fourni, avec revue humaine | Confondre « prêt techniquement » et « autorisé à ouvrir » |

La méthode attendue est moins « le script affiche PRET » que « voici la preuve, sa version, son résultat, ce qu'elle ne couvre pas et qui l'a revue ». Classez les preuves par criticité (intégrité des ordres, sécurité, capacité, reprise) et refusez un go-live si une preuve bloquante est manquante, même si la moyenne pondérée est bonne.

### Dépannage

- **Preuves incomplètes** : tests non exécutés, logs manquants, horodatage incohérent ou environnement non représentatif.
- **Rejeu non reproductible** : version de schéma, de code ou de configuration absente.
- **Rollback non testé** : procédure théorique, données non sauvegardées ou sessions non réconciliées.

## 10.3 Quiz

1. Quels éléments composer le dossier de conception ?
2. Quelles preuves sont nécessaires avant la production ?
3. Pourquoi le rejeu doit-il être reproductible ?
4. Que doit contenir le runbook de reconnexion ?
5. Pourquoi un verdict automatique ne suffit-il pas ?

> **À retenir**
> Le livrable d'une plateforme de trading est un **système prouvé et réversible** : architecture, contrats, runbook, preuves d'acceptation, sécurité et rollback. La mise en production est une décision humaine fondée sur des preuves, pas sur un feu vert automatique.

# À retenir — Trading & Market Data Infrastructure

Cette fiche synthétise les contrats, flux et réflexes d'exploitation d'une plateforme de trading et de market data. Elle sert à réviser avant un entretien ou à cadrer un incident, sans remplacer les TP : les exemples sont pédagogiques. Utilisez-la pour retrouver les identifiants, les contrôles et les pièges coûteux.

## Les notions expliquées simplement

### 1. Ordre, identifiants et cycle de vie
Un ordre est un contrat : chaque intention reçoit un `ClOrdID` (Client Order ID, identifiant client stable), la venue attribue un `OrderID` et chaque exécution un `ExecID`, tous persistés avant l'envoi. Son cycle de vie va de l'intention à l'accusé (ACK, acknowledgement), à l'exécution partielle, à l'annulation ou au rejet, comme un bon de commande numéroté dont on garde la trace même si le serveur ne répond pas. Pourquoi ça compte : changer d'identifiant après un timeout crée un doublon ou une position fantôme ; un ordre n'est jamais acquis avant l'accusé.

### 2. Market data : snapshot, incréments et fraîcheur
Un flux de market data combine un snapshot (état complet du carnet à une séquence donnée) et des incréments séquentiels décrivant chaque modification. Si un numéro de séquence saute (gap), le carnet devient incomplet ou croisé (meilleur achat ≥ meilleure vente), comme un album photos complet auquel manque une retouche numérotée. Pourquoi ça compte : un prix valide mais vieux ou incomplet vaut moins qu'une absence de prix ; on gèle la décision, on demande un snapshot et on reprend après le gap.

### 3. FIX : session avant format
FIX (Financial Information eXchange) est un protocole texte à tags, avec en-tête, corps, longueur `BodyLength`, checksum et numéro de séquence `MsgSeqNum`. C'est aussi une session à états : Logon (connexion), Heartbeat (santé), TestRequest, ResendRequest (renvoi des messages manquants) et `PossDupFlag` (doublon possible), comme un recommandé numéroté avec accusé de réception plutôt qu'un SMS. Pourquoi ça compte : parser avec `split('|')` sans contrôles casse la session, et rejouer sans déduplication persistante peut compter une exécution deux fois.

### 4. Protocoles binaires : SBE, ITCH et OUCH
SBE (Simple Binary Encoding), ITCH et OUCH encodent les messages en binaire compact, avec offsets fixes, endianness (ordre des octets) précise et schéma versionné ; ITCH diffuse le market data et OUCH porte les ordres. Un décalage d'un octet ne plante pas : il produit un prix ou une quantité plausibles mais faux, comme lire un formulaire quadrillé avec une case de décalage. Pourquoi ça compte : un schéma mal versionné ou un offset faux fausse les décisions sans erreur visible ; on valide version et champs à la réception.

### 5. Passerelle d'ordres idempotente
Une passerelle d'ordres est idempotente quand renvoyer la même intention ne crée pas un second ordre : `ClOrdID` stable, journal d'intention WAL (Write-Ahead Log, journal d'écriture anticipée) et cache persistant `ClOrdID -> état` le garantissent. Les contrôles pré-trade (avant envoi) sont déterministes et le système échoue fermé (fail-closed : refuse en cas de doute), comme un guichet qui reconnaît votre numéro de dossier au lieu d'en ouvrir un nouveau. Pourquoi ça compte : en timeout, réémettre avec un nouveau `ClOrdID` double l'exposition ; on interroge la venue ou on réconcilie avant toute reprise.

### 6. Risque pré-trade et kill switch
Avant l'envoi, le risque vérifie quantité, notionnel (valeur de l'ordre), prix, débit, instrument, session, position projetée (position actuelle plus ordres ouverts) et prix aberrants, dans un ordre connu, avec rejet journalisé. Le kill switch est un arrêt d'urgence qui bloque les nouveaux ordres et doit être indépendant du composant de trading, comme un disjoncteur général séparé de la machine qu'il protège. Pourquoi ça compte : contrôler la position courante seule laisse passer une limite avant exécution, et un kill switch dans le processus fautif peut tomber avec lui.

### 7. Stockage de ticks rejouable
Un tick est un événement de marché horodaté ; pour le rejouer à l'identique, on stocke un schéma versionné, des unités explicites, des prix entiers en ticks (unités minimales de cotation), un `event_id`, une séquence et deux temps (événement et ingestion). Le format Parquet est immuable une fois écrit, donc on crée une nouvelle version plutôt que de modifier un fichier en place, comme un carnet de bord numéroté. Pourquoi ça compte : des flottants ou une séquence oubliée rendent rejeu et sommation inexacts, donc les backtests et post-mortems faux.

### 8. Segments de latence et horloges
La latence se découpe en segments définis : le tick-to-trade s'arrête à l'envoi de l'ordre, le tick-to-ack ajoute le réseau et la venue, et le round-trip mesure l'aller-retour. On les exprime en percentiles (p99 = délai respecté par 99 % des mesures) sur des horloges d'un même domaine et en charge ouverte, comme chronométrer chaque étape d'un relais plutôt que le seul vainqueur. Pourquoi ça compte : soustraire des horloges différentes, moyenner des percentiles ou mesurer en charge fermée produit un chiffre ininterprétable et un p99 flatteur.

### 9. Incident et réconciliation
Face à un ordre inconnu, on gèle les envois, on interroge la venue et on réconcilie ordres, exécutions et positions avec des preuves horodatées ; on ne réémet jamais à l'aveugle. C'est un commissaire de course qui vérifie les temps officiels avant de valider un classement, au lieu de relancer la course. Pourquoi ça compte : redémarrer et renvoyer les ordres en attente crée des doublons et des positions divergentes, et effacer les logs détruit la preuve nécessaire au post-mortem.

### 10. Exploitation et sécurité
Le déploiement fait partie du produit : configuration versionnée, secrets dans un coffre, mTLS (TLS mutuel, authentification des deux côtés), moindre privilège, canary/shadow (déploiement partiel ou en parallèle), rollback testé et runbook (procédure d'exploitation) réduisent le risque. C'est un avion dont chaque modification est validée sur un pilote réduit avant le vol commercial. Pourquoi ça compte : une modification manuelle en production, un secret exposé ou un flux market data autorisé à envoyer des ordres peuvent contourner toutes les protections applicatives ; un go-live sans rollback prouvé n'est pas un go-live.

## L'essentiel en 10 idées

1. **Un ordre est un contrat et un cycle de vie.** Chaque intention a un `ClOrdID` stable, un état local explicite et des identifiants venue (`OrderID`, `ExecID`) persistés avant l'envoi. Le piège est de croire un ordre « accepté » dès l'envoi ou de changer d'identifiant après un timeout, créant doublon ou position fantôme.

2. **La donnée de marché est périssable.** Un flux combine un snapshot et des incréments séquencés ; un prix valide mais vieux ou incomplet est plus dangereux qu'une absence de prix. Le piège est d'appliquer un incrément après un gap ou de décider sur un carnet croisé ou incomplet.

3. **FIX est une session avant d'être un format.** En-tête, corps, `BodyLength`, checksum, `MsgSeqNum`, Logon, Heartbeat, TestRequest et ResendRequest forment un protocole d'état. Le piège est de parser avec `split('|')` sans contrôles, ou de rejouer sans `PossDupFlag` ni déduplication persistante.

4. **Les protocoles binaires échangent lisibilité contre vitesse et schéma.** SBE, ITCH et OUCH sont compacts mais sensibles à l'endianness, aux offsets et à la version de schéma. Un décalage d'un octet ne plante pas : il produit un prix ou une quantité plausibles mais faux, et ITCH (market data) ne se confond pas avec OUCH (ordres).

5. **Une passerelle d'ordres doit être idempotente.** Journal d'intention ou WAL, cache persistant `ClOrdID -> état`, contrôles pré-trade déterministes et fail-closed protègent contre les retries. Le piège est de renvoyer un ordre en timeout avec un nouveau `ClOrdID` ou de mettre à jour la position avant l'accusé.

6. **Le risque est un chemin appliqué avant l'envoi.** Quantité, notionnel, prix, débit, instrument, session, position projetée et prix aberrants s'exécutent dans un ordre connu, avec rejet journalisé. Le piège est de vérifier « après pour voir », de lire une position non réconciliée ou d'avoir un kill switch dépendant du composant défaillant.

7. **Le stockage de ticks doit être rejouable.** Un schéma versionné, des unités explicites, des prix entiers, un `event_id`, une séquence et deux temps (événement et ingestion) rendent le rejeu déterministe. Le piège est de stocker des flottants, d'oublier timezone ou séquence, ou de modifier un Parquet en place.

8. **La latence est un ensemble de segments définis, pas un chiffre unique.** Tick-to-trade s'arrête à l'envoi de l'ordre ; tick-to-ack ajoute le réseau et la venue ; round-trip mesure l'aller-retour. Le piège est de soustraire des horloges de domaines différents, de moyenner des percentiles ou de mesurer en charge fermée.

9. **Un incident se contient puis se prouve.** Un ordre inconnu ne se réémet jamais à l'aveugle ; on gèle les envois, on interroge la venue et on réconcilie ordres, exécutions et positions avec preuves horodatées. Le piège est de redémarrer et renvoyer les ordres en attente, d'écraser les logs ou de corriger une position sans trace.

10. **Déploiement, sécurité et exploitation font partie du produit.** Configuration versionnée, secrets dans un coffre, mTLS, moindre privilège, canary/shadow, rollback testé et runbook réduisent le risque de changement. Le piège est la modification manuelle en production, un secret exposé, un flux market data autorisé à envoyer des ordres, ou un go-live sans rollback prouvé.

## Le modèle mental en une page

```text
venue --market data (multicast/TCP)--> collecteur -> normalisation -> carnet
                                                        |
                                                  fraîcheur, gaps, séquence
                                                        v
                                                   décision / signal
                                                        v
intention --ClOrdID--> contrôles pré-trade -> WAL/outbox -> passerelle FIX/OUCH
                                                        |
                                                        v
                                                    venue / matching
                                                        |
                        ACK / exécution / rejet <--------+
                                                        v
                            position, PnL, réconciliation, audit, stockage ticks
                                    |
                                    +--> rejeu déterministe, preuves, post-mortem

contrats partagés : identifiants, séquences, unités, domaine d'horloge, version de schéma
```

Le chemin market data et le chemin order entry ont des transports, des budgets de latence et des modes de panne séparés. Ce qui les relie est un contrat de données et d'identifiants explicite : un carnet incomplet doit geler la décision, et un ordre dont l'état est inconnu doit déclencher une réconciliation, pas une réémission.

## Gestes et commandes réflexes

| Situation | Commande / action | Ce qu'on regarde | Piège |
|---|---|---|---|
| Session FIX suspecte | `journalctl -u trading-gateway --since '10 minutes ago'`, logs session | séquences `34`, Logon, Logout, heartbeats, rejets | confondre heartbeat et santé métier |
| Valider un message FIX | parseur + contrôle `9`, `10`, dictionnaire | longueur, checksum, tags obligatoires, types | parser avec un simple split sans contrôles |
| Gap de market data | compteurs de séquence par flux, profondeur carnet | saut, doublon, carnet croisé, fraîcheur | continuer à décider sur un carnet incomplet |
| Ordre sans accusé | interroger la venue par `ClOrdID`, logs et WAL | `OrderID`, `ExecID`, statut, position projetée | réémettre avec un nouveau `ClOrdID` |
| Réconcilier en fin de session | comparer ensembles d'ID, quantités, prix, positions | écarts par ordre, pas seulement les totaux | corriger une position sans justification tracée |
| Vérifier le kill switch | test isolé hors production, mesure du délai | blocage des nouveaux ordres, annulations autorisées | kill switch dans le même processus que le trading |
| Contrôler les ticks stockés | `pq.read_schema`, comptages, filtres de séquence | version, unités, doublons, timezone | fichier modifié sur place ou prix flottants |
| Mesurer la latence | histogrammes par étage, logs horodatés | p50/p99/p999, `n`, domaine d'horloge | comparer deux domaines sans conversion |
| Vérifier l'horloge | `chronyc tracking`, `ptp4l -m`, `pmc` | offset, dérive, holdover, source | horloge non bornée sur un SLO serré |
| Auditer la sécurité | identités, certificats, coffre, `ss -lntp`, logs | privilèges, secrets, flux autorisés | même compte pour toutes les stratégies |

## Erreurs fréquentes et corrections

| Erreur | Conséquence | Correction |
|---|---|---|
| Renvoyer un ordre en timeout avec un nouveau `ClOrdID` | double ordre, exposition non maîtrisée | `ClOrdID` stable, journal durable, requête d'état, réconciliation |
| Appliquer des incréments après un gap | carnet faux, décisions sur prix inexistant | geler la décision, demander un snapshot, rejouer `S_snap+1` |
| Position locale optimiste avant accusé | position fausse, risque contourné | machine d'état explicite, état « inconnu » réconcilié |
| Ignorer `PossDupFlag` ou rejouer sans déduplication | exécution comptée deux fois | cache persistant par `ClOrdID`/`ExecID`, test des rejeux |
| Stocker prix en flottants et sans séquence | rejeu et sommation inexacts, doublons | entiers en ticks, `event_id`, `sequence`, schéma versionné |
| Mesurer en charge fermée ou mélanger les horloges | p99 flatteur, latence non interprétable | charge ouverte, émission planifiée, domaine documenté |
| Redémarrer et renvoyer les ordres en attente | duplication et position divergence | passer en lecture seule, réconcilier avant de reprendre |

## Ce qu'il faut savoir expliquer à l'oral

**Pourquoi un `ClOrdID` stable rend-il l'envoi idempotent ?** Parce qu'il identifie l'intention et non la tentative : un retry est reconnu comme le même ordre ou renvoyé vers l'état existant. Cache et journal doivent être persistants, sinon un crash réintroduit le doublon.

**Comment traite-t-on un accusé perdu ?** On considère l'ordre comme étant dans un état inconnu, pas comme échoué. On interroge la venue ou on réconcilie avant toute réémission, sans changer le `ClOrdID`.

**Pourquoi séparer snapshot et incréments ?** Le snapshot donne un état complet à une séquence donnée, les incréments suivent les changements. Il faut bufferiser pendant la récupération, écarter ceux déjà inclus et appliquer strictement la suite sans trou.

**Quelle différence entre FIX, SBE, ITCH et OUCH ?** FIX est un protocole texte de session d'ordres ; SBE est un encodage binaire à schéma versionné ; ITCH diffuse le market data et OUCH porte les ordres. Identifiants et contrats ne sont pas interchangeables.

**Pourquoi la position projetée et non la position courante ?** Parce que les ordres ouverts et le nouvel ordre peuvent déjà créer une exposition. Contrôler la position seule laisse passer une limite dépassée avant l'exécution.

**Qu'est-ce que le coordinated omission et comment l'évite-t-on ?** C'est l'omission des événements qui auraient dû être émis pendant une pause, ce qui supprime les pires latences. On le corrige par charge ouverte, instants d'émission planifiés et histogrammes.

**Pourquoi un ordre inconnu ne doit-il jamais être réémis à l'aveugle ?** Parce que la venue a peut-être déjà accepté ou exécuté l'ordre malgré le timeout. Une réémission créerait un doublon et une position divergente ; il faut d'abord établir la vérité.

## Mini-scénario

Pendant une rafale de volatilité, une passerelle d'ordres ne reçoit pas l'accusé d'un ordre après un timeout, puis la session FIX se reconnecte.

1. **Détecter et contenir** : l'ordre passe en état inconnu, les nouveaux envois de la stratégie sont suspendus et le kill switch est armé si l'exposition n'est pas bornée. Annulations et réconciliation restent autorisées.
2. **Préserver la preuve** : figer journaux, WAL, messages bruts, configuration et horodatage avant toute manipulation. On note le `ClOrdID`, la session et la séquence attendue.
3. **Reconstituer l'état** : authentifier la session, vérifier séquences et messages manquants, puis interroger la venue sur l'ordre par `ClOrdID` et `OrderID`.
4. **Réconcilier** : comparer ordres locaux, ordres de la venue, exécutions et positions ; chaque écart est qualifié avec propriétaire et trace. On ne réémet pas l'ordre inconnu.
5. **Décider** : si l'ordre est accepté ou exécuté, mettre à jour état et position ; s'il est absent, annuler proprement ou laisser expirer selon la politique, avec validation.
6. **Reprendre et prévenir** : rouvrir les envois avec limites réduites et surveillance rapprochée, puis corriger la cause (idempotence, cache persistant) et mettre à jour le runbook.

## Si vous ne retenez que cinq choses

Un ordre est un contrat identifié et idempotent : sans `ClOrdID` stable ni journal durable, un timeout devient un doublon. Le market data exige séquence continue et fraîcheur vérifiée ; un carnet incomplet gèle la décision. Le risque s'applique avant l'envoi, sur la position projetée, avec un kill switch indépendant. La latence n'a de sens qu'entre horloges d'un domaine connu, en charge ouverte. Un incident se règle par contenance, réconciliation et preuves, jamais par réémission.

# Examen final — Trading & Market Data Infrastructure

**Durée conseillée** : 2 h · **Sans documents** pour la partie 1, **avec documents et calculatrice** pour les parties 2 et 3. Les corrigés détaillés sont en **annexe E**.

**Barème indicatif** : partie 1 : 30 points ; partie 2 : 30 points ; partie 3 : 40 points. Seuil de réussite suggéré : 70/100. L'objectif est de démontrer un raisonnement rigoureux : hypothèse, mesure, interprétation, décision, limites.

## Partie 1 — Questions de compréhension (30 points)

Répondez en 3 à 6 lignes par question, en justifiant.

1. **(3 pts)** Pourquoi un tick de market data sans séquence est-il difficile à exploiter ? Quels risques pour le carnet ?
2. **(3 pts)** Expliquez la différence entre un snapshot et un incrément. Comment récupérez-vous un gap ?
3. **(3 pts)** Pourquoi un ordre doit-il être idempotent ? Donnez un scénario de retry qui crée un doublon sans idempotence.
4. **(3 pts)** Quels contrôles pré-trade sont indispensables avant d'envoyer un ordre ? Classez-les par priorité.
5. **(3 pts)** Pourquoi le VWAP doit-il être documenté avec sa fenêtre et ses filtres ? Donnez un exemple de divergence.
6. **(3 pts)** Quelle différence entre tick-to-trade, tick-to-ack et round-trip ? Pourquoi ne pas les additionner ?
7. **(3 pts)** Pourquoi un redémarrage automatique d'une passerelle peut-il aggraver un incident ?
8. **(3 pts)** Quelles preuves conserver pour réconcilier un ordre inconnu après une reconnexion ?
9. **(3 pts)** Pourquoi un service de market data ne doit-il pas pouvoir envoyer des ordres ?
10. **(3 pts)** Quels critères rendent un rejeu de ticks reproductible ?

## Partie 2 — Analyse et calcul (30 points)

### Exercice 2.1 — Capacité et stockage (12 points)

Deux venues diffusent :

| Venue | Symboles | Mises à jour/s | Taille moyenne |
|---|---:|---:|---:|
| XA | 500 | 60 000 | 90 octets |
| XB | 200 | 25 000 | 70 octets |

La session dure 6,5 h. Un facteur de pic de 4 est appliqué pour le dimensionnement.

1. **(4 pts)** Calculez le débit total en messages/s et en Mbit/s (moyenne).
2. **(4 pts)** Calculez le stockage quotidien moyen en Go, puis avec le facteur de pic de 4.
3. **(4 pts)** Ajoutez deux réplicas et une compression de 2,5. Quel stockage quotidien retenez-vous ? Quelles hypothèses documentez-vous ?

### Exercice 2.2 — Carnet et risk (10 points)

Un carnet contient les niveaux suivants : bids `100,10 × 200`, `100,00 × 300` ; asks `100,30 × 150`, `100,40 × 250`. Un ordre d'achat limite de 100 unités à 100,30 arrive. La position actuelle est de 1 000 et la limite de position est de 1 100.

1. **(3 pts)** Quel est le best bid, le best ask et le spread ?
2. **(4 pts)** L'ordre est-il acceptable du point de vue de la position projetée ? Que se passe-t-il s'il est exécuté partiellement à 100,30 puis à 100,40 ?
3. **(3 pts)** Quels autres contrôles pré-trade devez-vous appliquer avant l'envoi ?

### Exercice 2.3 — Latence et horloges (8 points)

Cinq ticks ont les timestamps suivants (µs) : réception `[1000, 2000, 3000, 4000, 5000]`, envoi d'ordre `[1060, 2070, 3065, 4130, 5080]`.

1. **(3 pts)** Calculez les latences tick-to-trade et leur moyenne.
2. **(3 pts)** Calculez le p50 et le p99 avec la méthode nearest-rank.
3. **(2 pts)** Un tick a un timestamp de venue supérieur au timestamp local de réception. Quelles explications et quelles vérifications ?

## Partie 3 — Études de cas (40 points)

### Cas 1 — Le gap qui fausse le carnet (20 points)

Une plateforme de market data reçoit un flux multicast. À 10:15, elle détecte un saut de séquence de 50 messages. Le carnet continue d'être mis à jour avec les messages suivants. Les stratégies voient un best bid qui semble trop haut et envoient des ordres. Le snapshot de secours est disponible mais prend 800 ms. Le risk n'a pas été alerté.

**Questions** :

1. **(6 pts)** Quelles causes plausibles du gap et quels contrôles auraient dû se déclencher ?
2. **(7 pts)** Décrivez la réponse immédiate : carnet, stratégies, risk, kill switch, communication.
3. **(7 pts)** Proposez des corrections structurelles et des preuves pour éviter la récidive.

### Cas 2 — L'ordre fantôme (20 points)

Après une reconnexion, une passerelle renvoie un ordre dont l'accusé n'avait pas été reçu. La venue exécute les deux ordres. La position diverge de 200 unités. Le kill switch est disponible mais l'opérateur hésite car il craint de bloquer les annulations.

**Questions** :

1. **(5 pts)** Expliquez comment l'absence d'idempotence a créé le doublon.
2. **(5 pts)** Quelles actions immédiates et quelles opérations doivent rester autorisées malgré le kill switch ?
3. **(5 pts)** Comment réconcilier les deux ordres et prouver l'état final ?
4. **(5 pts)** Rédigez cinq mesures préventives pour la passerelle et le runbook.

## Grille d'évaluation

| Critère | Insuffisant | Correct | Solide |
|---|---|---|---|
| Diagnostic | Affirmations sans mécanisme | Mécanismes corrects, hypothèses claires | Hiérarchise, relie les couches, identifie les limites |
| Mesure | Aucune métrique ou métrique inadaptée | Métriques pertinentes, protocole simple | Protocole contrôlé, queues, biais, coût de l'outil |
| Correction | Solution unique non justifiée | Plusieurs options, arbitrages | Décision argumentée, risque, réversibilité, prévention |
| Sécurité | Ignorée | Mentionnée | Intégrée aux arbitrages, pas de raccourci dangereux |
| Communication | Confus | Claire | Synthétique, priorisée, actionnable |

> **Consigne de correction** : toute réponse qui propose une optimisation sans mesure, ou qui désactive une protection de sécurité sans analyse de risque documentée, ne peut pas obtenir la note maximale sur le critère concerné.

## Barème détaillé — Partie 1 (30 points)

Chaque question vaut 3 points. La correction attend un mécanisme, une conséquence et, lorsque c'est pertinent, un contrôle ou une preuve. Les points se répartissent généralement ainsi : 1,5 point pour le mécanisme correct, 1 point pour le risque ou la conséquence, 0,5 point pour le contrôle, la mesure ou la limite.

| Question | Attendu principal | Points partiels | Erreur fréquente |
|---|---|---|---|
| 1 | Saut, doublon et désordre indétectables ; carnet faux sans erreur visible. | 1,5 mécanisme ; 1 risque ; 0,5 séquence/reprise. | Répondre « il manque des données » sans lien avec le carnet. |
| 2 | Snapshot = état complet ; incrément = delta ; gap récupéré par snapshot + replay/tampon. | 1 distinction ; 1,5 procédure ; 0,5 carnet marqué incomplet. | Appliquer un snapshot sans gérer les incréments intermédiaires. |
| 3 | `ClOrdID` stable, cache/registre, retry ne crée pas de second effet. | 1,5 définition ; 1,5 scénario timeout + retry. | Proposer un nouvel ID à chaque retry. |
| 4 | Quantité, notionnel, position projetée, prix/tick, instrument/session, débit, kill switch. | 2 contrôles priorisés ; 1 justification. | Lister seulement la validation de schéma. |
| 5 | Fenêtre, source, filtres trades/quotes, unité, volume ; divergence documentée. | 1,5 définition ; 1,5 exemple chiffré ou concret. | Croire que le VWAP est unique sans convention. |
| 6 | Trois périmètres distincts ; distributions non additives ; venue incluse dans ack/round-trip. | 2 définitions ; 1 non-additivité. | Additionner p99 tick-to-trade et p99 réseau. |
| 7 | Redémarrage rejoue ordres non réconciliés, crée doublons, perd l'état de carnet ou de session. | 1,5 mécanisme ; 1,5 garde-fou (idempotence, réconciliation). | Répondre « ça crée du downtime » sans risque de position. |
| 8 | Messages bruts, IDs, séquences, timestamps, accusés, exécutions, logs, config, captures. | 2 liste ; 1 intégrité/chaîne de conservation. | Oublier les timestamps ou la configuration active. |
| 9 | Séparation des privilèges, identités, réseau, permissions ; compromission market data ne doit pas devenir ordre. | 2 contrôle ; 1 scénario d'attaque. | Se limiter à « c'est plus propre » ou à un pare-feu unique. |
| 10 | Ticks, schéma versionné, config, code/artefact, données de référence, horloges, déterminisme. | 2 liste ; 1 déterminisme/version. | Citer seulement les ticks. |

## Barème détaillé — Partie 2 (30 points)

### Exercice 2.1 — Capacité et stockage (12 points)

1. Débit : 4 points, dont 1,5 pour le calcul par venue, 1 pour le total messages/s, 1,5 pour la conversion en Mbit/s avec unités (`octets × 8 / 1e6`). Une erreur d'unité unique (facteur 8 ou 1e6) coûte au maximum 1 point si le raisonnement et les autres calculs sont cohérents.
2. Stockage moyen : 4 points, dont 2 pour la formule par venue (`débit_octets × secondes / 1e9`), 1 pour le total, 1 pour l'application du facteur de pic ×4. La durée de 6,5 h = 23 400 s doit être explicite.
3. Réplicas et compression : 4 points, dont 1,5 pour l'application des deux facteurs, 1 pour le choix moyen/pic, 1,5 pour les hypothèses documentées (réplicas, compression, rétention, index, snapshots, marge). Accepter un choix différent s'il est justifié et cohérent.

### Exercice 2.2 — Carnet et risk (10 points)

1. Best bid 100,10 ; best ask 100,30 ; spread 0,20 : 3 points (1 par valeur, avec unité).
2. Position projetée 1 100, donc à la limite : 2 points. Exécution partielle 100 @ 100,30 puis 100 @ 100,40 : 2 points pour la nouvelle position 1 100 et le contrôle du reliquat ; bloquer toute quantité supplémentaire. Si l'étudiant considère que l'ordre de 100 unités s'exécute entièrement à 100,30, accorder les points si le principe de limite et de quantité résiduelle est correctement discuté.
3. Autres contrôles : 3 points, au moins quatre contrôles pertinents parmi notionnel, prix/tick, lot, session, instrument, compte, débit, kill switch, pouvoir d'achat, auto-trader.

### Exercice 2.3 — Latence et horloges (8 points)

1. Latences `[60, 70, 65, 130, 80]` : 2 points ; moyenne 81 µs : 1 point.
2. Tri, p50 = 70 µs, p99 = 130 µs avec méthode nearest-rank explicitée : 3 points (1 tri, 1 p50, 1 p99). Une méthode d'interpolation différente est acceptée si elle est nommée et cohérente.
3. Explications : offset d'horloge, unité/timezone, domaine différent, timestamp futur, point de capture, latence négative non réelle : 1 point pour au moins deux explications ; 1 point pour les vérifications (PTP/NTP, unité, source, ne pas interpréter la différence comme une latence).

## Barème détaillé — Partie 3 (40 points)

### Cas 1 — Le gap qui fausse le carnet (20 points)

1. Causes et contrôles (6 pts) : 3 points pour au moins trois causes plausibles (perte multicast, buffer, filtre, désynchronisation, switch, saturation, redémarrage) ; 3 points pour les contrôles attendus (séquence, gap, fraîcheur, état du carnet, compteurs NIC/switch, alerte). Une réponse qui propose seulement « redémarrer » n'obtient pas les points de contrôle.
2. Réponse immédiate (7 pts) : 2 points pour marquer le carnet incomplet et geler les décisions ; 2 points pour snapshot/replay sans utiliser le carnet faux ; 1,5 point pour alerter le risk et envisager le kill switch ; 1,5 point pour communication, chronologie et conservation des preuves. Les actions doivent être ordonnées et ne pas aggraver l'exposition.
3. Corrections structurelles et preuves (7 pts) : 3 points pour les corrections (récupération automatique bornée, détection précoce, tests de perte, runbook, surveillance) ; 2 points pour les preuves (logs, compteurs, horodatage, configuration, post-mortem) ; 2 points pour la prévention et la vérification (test de non-régression, exercice, suivi des actions).

### Cas 2 — L'ordre fantôme (20 points)

1. Mécanisme du doublon (5 pts) : 2 points pour l'absence d'idempotence et l'identifiant instable ; 2 points pour le scénario timeout/retry ; 1 point pour la conséquence (deux ordres, position +200).
2. Actions immédiates et opérations autorisées (5 pts) : 2 points pour kill switch des nouveaux ordres ; 2 points pour maintien des annulations, statuts et réconciliation ; 1 point pour l'identification et la préservation des preuves. Bloquer les annulations est une erreur éliminant au moins 2 points.
3. Réconciliation et preuve (5 pts) : 2 points pour l'interrogation de la venue et la comparaison ordres/exécutions/positions ; 2 points pour la correction tracée et validée ; 1 point pour le sign-off et les preuves conservées.
4. Mesures préventives (5 pts) : 1 point par mesure solide et actionnable parmi `ClOrdID` stable, cache persistant, interrogation avant retry, tests de reconnexion, réconciliation automatique, runbook, alerte sur ordres inconnus, fencing. Éviter les mesures vagues.

## Indications de correction et gestion du temps

La note finale est sur 100 points, seuil suggéré 70/100. La durée conseillée reste de 2 h, sans changement de format. Répartition indicative : 25 minutes pour la partie 1, 35 minutes pour la partie 2, 50 minutes pour la partie 3, 10 minutes pour la relecture. En partie 1, une réponse de 3 à 6 lignes suffit : pénaliser la paraphrase sans mécanisme, pas la concision. En partie 2, exiger les unités et accepter les erreurs d'arrondi mineures si la méthode est correcte ; une erreur reportée dans un calcul ultérieur ne doit pas être pénalisée deux fois si la formule reste juste. En partie 3, valoriser les réponses qui hiérarchisent les actions, distinguent mitigation et cause racine, préservent les preuves et proposent une prévention testable. Retirer des points sur le critère sécurité si la réponse désactive le risk, le kill switch ou la réconciliation sans analyse de risque. Ne pas exiger un contenu hors programme ; en revanche, une réponse qui invente une mesure non reproductible ou un chiffre sans hypothèse ne peut pas obtenir la note maximale sur le critère mesure.

# Annexe A — Glossaire

| Terme | Définition opérationnelle |
|---|---|
| **Best bid / best ask** | Meilleur prix acheteur et meilleur prix vendeur d'un carnet. |
| **Carnet d'ordres** | État des niveaux de prix et des quantités en attente pour un instrument. |
| **ClOrdID** | Identifiant client d'un ordre, utilisé pour l'idempotence et la réconciliation. |
| **Colocation** | Placement d'un serveur près de la venue pour réduire la propagation. |
| **Conflation** | Agrégation de mises à jour pour réduire le débit, au prix d'une perte de détail. |
| **Coordinated omission** | Biais où les événements retardés ou non émis ne sont pas comptés dans la mesure. |
| **FIX** | Protocole texte standardisé pour les sessions d'ordres et d'exécution. |
| **FIXT** | Extension de FIX pour des marchés ou des profils spécifiques. |
| **Gap de séquence** | Absence d'un ou plusieurs messages dans un flux numéroté. |
| **Idempotence** | Propriété qui garantit qu'un retry ne crée pas un effet supplémentaire. |
| **ITCH** | Protocole de market data binaire, souvent utilisé pour les carnets. |
| **Kill switch** | Mécanisme qui bloque ou annule des ordres en cas d'incident. |
| **Latence** | Temps entre un événement et son effet observable. |
| **Market data** | Données de marché : prix, profondeur, trades, statuts, référence. |
| **Multicast** | Diffusion d'un flux à plusieurs abonnés via un arbre de distribution. |
| **OUCH** | Protocole binaire d'envoi d'ordres. |
| **Parquet** | Format colonnaire compressé adapté au stockage et au rejeu. |
| **Pré-trade** | Contrôles effectués avant l'envoi d'un ordre. |
| **Reconnexion** | Rétablissement d'une session après une coupure, avec resynchronisation. |
| **Réconciliation** | Comparaison des états internes, des accusés, des exécutions et des positions. |
| **SBE** | *Simple Binary Encoding* : encodage binaire avec schéma versionné. |
| **Séquence** | Numéro d'ordre d'un message dans un flux. |
| **Snapshot** | Image complète de l'état du marché à un instant donné. |
| **Spread** | Écart entre best ask et best bid. |
| **Tick** | Événement de marché horodaté. |
| **Tick-to-trade** | Temps entre la réception d'un tick et l'envoi d'un ordre. |
| **Tick-to-ack** | Temps entre la réception d'un tick et l'accusé de l'ordre. |
| **VWAP** | Prix moyen pondéré par les volumes sur une fenêtre définie. |

## A.1 Termes de mesure et de latence

| Terme | Définition opérationnelle |
|---|---|
| **Backpressure** | Mécanisme qui ralentit ou bloque la source lorsqu'un consommateur est saturé, plutôt que de laisser croître une file. |
| **Batching** | Regroupement de plusieurs messages ou ordres en un envoi ; améliore le débit mais peut dégrader la latence unitaire. |
| **Burn rate** | Vitesse de consommation d'un budget d'erreur par rapport au rythme prévu ; sert aux alertes multi-fenêtre. |
| **Charge fermée** | Générateur qui n'émet la requête suivante qu'après la réponse ; sous-estime les files et la queue. |
| **Charge ouverte** | Générateur qui émet selon un calendrier indépendant des réponses ; représente mieux un flux de marché. |
| **Coordinated omission** | Biais où les événements retardés ou non émis pendant une pause ne sont pas comptés dans la mesure. |
| **Dérive d'horloge** | Écart progressif entre deux horloges, exprimé en ppm ou en µs/s ; distinct de l'offset instantané. |
| **Domaine d'horloge** | Ensemble d'horloges supposées synchronisées ; un timestamp sans domaine n'est pas interprétable. |
| **HdrHistogram** | Bibliothèque d'histogrammes à buckets et précision configurable, adaptée aux queues et à la fusion. |
| **Histogramme** | Agrégat de distribution conservant les percentiles ; se fusionne sans moyenne des p99. |
| **Loi de Little** | `L = λ × W` : nombre moyen d'éléments en vol = débit × temps de séjour moyen. |
| **Offset d'horloge** | Décalage instantané entre deux horloges ; à ne pas confondre avec la latence. |
| **Open loop** | Voir charge ouverte. |
| **Percentile** | Valeur sous laquelle se trouve un pourcentage donné des observations ; toujours préciser `n`, fenêtre et méthode. |
| **PTP** | *Precision Time Protocol* (IEEE 1588) : synchronisation fine avec horodatage matériel et compensation réseau. |
| **Warm-up** | Période de démarrage (caches, JIT, connexions, carnet) à mesurer séparément du régime stable. |
| **SLI / SLO** | Indicateur mesuré / objectif cible associé à une fenêtre et à un budget d'erreur. |

## A.2 Termes d'exploitation et de résilience

| Terme | Définition opérationnelle |
|---|---|
| **ADR** | *Architecture Decision Record* : décision, options, conséquences et conditions de révision. |
| **Canary** | Déploiement progressif sur un périmètre ou un risque borné, avec critères de succès et d'abandon. |
| **Cutover** | Bascule planifiée d'un ancien système vers un nouveau, avec gel, communication et plan de retour. |
| **Expand/contract** | Migration de schéma en deux temps : ajouter compatible, puis retirer après migration des lecteurs. |
| **Fencing** | Jeton ou époque qui empêche une ancienne instance devenue obsolète d'envoyer des ordres. |
| **Kill switch** | Dispositif indépendant qui bloque les nouveaux ordres tout en laissant annulations et réconciliation. |
| **Readiness** | Sonde indiquant que le service peut recevoir du trafic ou trader, au-delà de la simple vie du processus. |
| **Replay** | Rejeu déterministe d'événements et de décisions à partir de données stockées et versionnées. |
| **RPO / RTO** | Perte de données acceptable / durée de reprise acceptable pour un composant. |
| **Runbook** | Procédure par symptôme : qualification, actions, interdits, escalade, commandes et preuves. |
| **SBOM** | *Software Bill of Materials* : inventaire des composants d'un artefact pour la chaîne d'approvisionnement. |
| **Shadow / ombre** | Exécution d'une nouvelle version sans envoi réel, comparaison avec la version de référence. |
| **WORM** | *Write Once Read Many* : stockage en ajout seul, utilisé pour l'intégrité des preuves. |

# Annexe B — Checklists et modèles

## B.1 Checklist de conception d'une plateforme

- [ ] Venues, sessions, symboles, horaires et règles de marché documentés.
- [ ] Schémas de messages, versions, champs obligatoires et séquences.
- [ ] Flux market data : snapshot, incréments, gaps, récupération, fraîcheur.
- [ ] Flux ordres : envoi, accusé, exécution, annulation, amendement, rejet.
- [ ] Idempotence, identifiants, cache, réconciliation et rejeu.
- [ ] Contrôles pré-trade : quantité, notionnel, position, prix, débit, compte.
- [ ] Kill switch, limites de secours, séparation des rôles.
- [ ] Stockage : schéma, partitionnement, compression, rétention, rejeu.
- [ ] Latence : budget par étage, horloges, mesure, SLO.
- [ ] Sécurité : identités, secrets, chiffrement, segmentation, build signé.
- [ ] Exploitation : supervision, alertes, runbook, basculement, rollback.
- [ ] Conformité : journaux, rétention, accès, preuves, reporting.

## B.2 Checklist avant ouverture

- [ ] Sessions connectées et authentifiées, séquences cohérentes.
- [ ] Market data frais, carnet complet, gaps récupérés.
- [ ] Horloge synchronisée, offset sous seuil.
- [ ] Limites de risque chargées et vérifiées.
- [ ] Kill switch testé et accessible.
- [ ] Positions et ordres ouverts réconciliés.
- [ ] Stockage et files disponibles, supervision verte.
- [ ] Fenêtre approuvée, communication et rollback prêts.

## B.3 Runbook d'incident « ordre inconnu »

1. **Détecter** : ordre sans accusé, timeout, exécution non rapprochée, position divergente.
2. **Contenir** : bloquer les nouveaux ordres si nécessaire, conserver les annulations et la réconciliation.
3. **Identifier** : ClOrdID, OrderID venue, session, séquence, timestamps, messages bruts.
4. **Réconcilier** : interroger la venue, comparer ordres/positions/exécutions, documenter chaque écart.
5. **Décider** : annuler, laisser expirer, corriger la position avec validation et trace.
6. **Prouver** : journal, captures, logs, configuration, sign-off.
7. **Prévenir** : idempotence, cache persistant, tests de reconnexion, mise à jour du runbook.

## B.4 Modèle de rapport d'incident

```text
Titre :
Sévérité :
Détection :
Impact :
Chronologie :
- HH:MM événement, décision, acteur
Systèmes et versions :
Données et ordres concernés :
Actions immédiates :
Réconciliation :
Cause racine :
Actions préventives (propriétaire, échéance) :
Preuves et emplacements :
```

## B.5 Checklist de mise en production

- [ ] Artefact construit une fois, signé, digest vérifié au déploiement.
- [ ] Configuration versionnée, hash comparé à l'artefact, validation de schéma réussie.
- [ ] Secrets référencés dans le coffre, rotation testée, aucun secret dans les logs ou images.
- [ ] Environnements séparés, venues de test validées, parité de bibliothèques et noyau vérifiée.
- [ ] Tests de charge ouverts avec rafales, gaps, doublons et retards exécutés.
- [ ] Récupération de gap, reconnexion, ordre inconnu et exécution partielle testés.
- [ ] Kill switch testé en conditions nominales et dégradées, annulations autorisées.
- [ ] Réconciliation initiale, contrôles de complétude et sign-off prêts.
- [ ] Supervision, alertes, dashboards, propriétaires et astreinte en place.
- [ ] Runbook testé par une personne autre que l'auteur, commandes paramétrées.
- [ ] Rollback exercé et chronométré avec ordres en vol et données migrées.
- [ ] Fenêtre approuvée, communications prêtes, gel des changements appliqué.

## B.6 Checklist de sécurité avant session

- [ ] Identités nominatives par service, séparées par environnement et par capacité.
- [ ] MFA active pour les opérateurs, sessions d'administration via bastion et enregistrées.
- [ ] Market data sans droit d'envoi d'ordres ni route vers la passerelle d'ordres.
- [ ] Risk et kill switch indépendants, protégés, état visible et journalisé.
- [ ] Accès d'urgence scellé, alertant, temporaire et révocable.
- [ ] Certificats et clés valides, dates d'expiration surveillées, double secret prêt.
- [ ] Journaux d'audit actifs, protégés en intégrité, rétention conforme, accès journalisés.
- [ ] Alertes de sécurité actives : auth, coffre, configuration, ordres hors périmètre, export.
- [ ] Artefacts déployés issus du build signé, pas de binaire ou script non tracé.

## B.7 Checklist de réconciliation de fin de session

- [ ] Plus aucun nouvel ordre envoyé ; ordres ouverts listés et traités selon la politique.
- [ ] Accusés et exécutions attendus reçus ou déclarés manquants et investigués.
- [ ] Ensemble des `ClOrdID` locaux comparé à l'ensemble des ordres de la venue (pas seulement les totaux).
- [ ] Quantités, prix, frais, soldes et positions comparés par compte et par instrument.
- [ ] Chaque écart expliqué, corrigé ou accepté avec justification et propriétaire.
- [ ] Journaux, messages bruts, configuration et versions archivés avec hash.
- [ ] Rapport de réconciliation signé par le responsable autorisé.
- [ ] Actions issues des écarts créées avec échéance et test de non-régression.

## B.8 Modèle de preuve d'acceptation

```text
Identifiant de preuve :
Exigence / critère :
Environnement et topologie :
Artefact (digest, version) :
Configuration (hash, version) :
Jeu de données (source, version, taille) :
Protocole et charge (ouvert/fermé, rafales) :
Résultat mesuré (médiane, p99, p99.9, n, fenêtre) :
Critère et tolérance :
Verdict (OK/KO) et justification :
Emplacement des données brutes et de l'analyse :
Date, auteur, relecteur :
```

## B.9 Modèle de fiche de changement

```text
Identifiant :
Type (standard / normal / urgent) :
Objectif et périmètre :
Risque et impact (trading, risk, données, sécurité) :
Fenêtre proposée et gel applicable :
Artefact et configuration cibles :
Vérifications avant (checks, hash, secrets) :
Plan de test et critères de succès :
Plan de rollback (artefact, config, données, sessions) :
Communication (destinataires, canal, heure) :
Approbateurs :
Résultat observé et preuves :
Suivi des actions :
```

# Annexe C — Bibliographie et sources

## Standards et documentation

- FIX Trading Community : spécifications FIX, FIXT et profils de marché.
- Spécifications ITCH et OUCH publiées par les venues et fournisseurs.
- Documentation Apache Parquet : `https://parquet.apache.org/docs/`.
- Documentation Apache Kafka : `https://kafka.apache.org/documentation/`.
- Documentation pandas et PyArrow : `https://pandas.pydata.org/docs/` et `https://arrow.apache.org/docs/python/`.
- Documentation Prometheus et OpenTelemetry pour la supervision.
- Règlements et guides de conformité applicables à votre juridiction (MiFID II/MiFIR, SEC, régulateurs locaux).

## Livres et articles

- Larry Harris, *Trading and Exchanges: Market Microstructure for Practitioners*.
- Robert Kissell, *The Science of Algorithmic Trading and Portfolio Management*.
- Maureen O'Hara, *Market Microstructure Theory*.
- Martin Fowler, articles sur l'idempotence, les retries et les sagas.
- Gil Tene, travaux sur la mesure de latence et la coordinated omission.
- Articles publics de venues et de fournisseurs sur les gaps de market data et la réconciliation.

## Outils

```bash
sudo apt install python3-pandas python3-pyarrow tcpdump tshark jq
```

Pour Kafka, Parquet distribué et bases de données, utilisez un environnement de laboratoire et des données synthétiques. Ne connectez jamais un TP à une venue de production.

## Pour aller plus loin

- Rejouer un carnet à partir d'un fichier Parquet et comparer les décisions.
- Construire un simulateur de venue avec rejets, exécutions partielles et doublons.
- Tester la reconnexion, les gaps, les timeouts et le kill switch en chaos engineering.
- Mesurer la latence de bout en bout avec des horloges synchronisées.

## Normes, cadres et pratiques à consulter

- IEEE 1588 (PTP) et IEEE 802.1AS (gPTP) pour la synchronisation et les profils temps réel.
- Recommandations NIST SP 800-63 sur l'identité et l'authentification ; NIST SP 800-207 sur le zéro confiance.
- Cadres de gestion des incidents et de la continuité : ISO 22301, NIST SP 800-34, pratiques ITIL/SRE (post-mortem, SLO, budgets d'erreur).
- Sécurité de la chaîne d'approvisionnement : SLSA, SBOM SPDX/CycloneDX, cadres de gestion du risque fournisseur.
- Stockage et formats : spécifications Parquet, Avro, Protobuf, SBE et bonnes pratiques de partitionnement.
- Observabilité : OpenTelemetry (traces, métriques, logs), Prometheus, méthodes de mesure de latence (histogrammes, charge ouverte).
- Réglementation : identifiez avec votre service conformité les textes applicables à votre entité et à vos instruments (par exemple MiFID II/MiFIR, réglementation sur les abus de marché, exigences de conservation et de reporting). Cette liste est indicative et ne constitue pas un avis juridique.

# Annexe D — Aide-mémoire messages et commandes

## D.1 Champs FIX fréquents

| Tag | Signification | Exemple |
|---|---|---|
| `8` | BeginString | `FIX.4.4` |
| `9` | BodyLength | `120` |
| `35` | MsgType | `D` (NewOrderSingle) |
| `11` | ClOrdID | `ORD-0001` |
| `55` | Symbol | `AAPL` |
| `54` | Side | `1` achat, `2` vente |
| `38` | OrderQty | `100` |
| `40` | OrdType | `2` limite |
| `44` | Price | `150.25` |
| `59` | TimeInForce | `0` jour, `1` IOC |
| `150` | ExecType | `0` nouveau, `F` rempli |
| `39` | OrdStatus | `0` nouveau, `2` rempli |
| `10` | CheckSum | `123` |

## D.2 Squelette de message FIX

```text
8=FIX.4.4|9=<longueur>|35=D|49=CLIENT|56=VENUE|34=1|
52=20261224-10:00:00.000|11=ORD-0001|55=AAPL|54=1|
38=100|40=2|44=150.25|10=<checksum>
```

Le séparateur réel est SOH (`\x01`). Le `BodyLength` et le checksum doivent être calculés sur les bonnes portions et vérifiés avant usage.

## D.3 Commandes d'exploitation

```bash
ss -ti
nstat -az
tcpdump -i eth0 -nn -tttt -c 500 'tcp port 4001'
tshark -i eth0 -f 'tcp port 4001' -T fields -e frame.time_epoch -e tcp.seq
journalctl -u trading-gateway --since '10 minutes ago'
systemctl status trading-gateway
```

## D.4 Calculs Python utiles

```python
from __future__ import annotations

import math


def percentile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    index = math.ceil(q / 100 * len(ordered)) - 1
    return ordered[max(0, index)]


def vwap(prices_cents: list[int], quantities: list[int]) -> float:
    return sum(p * q for p, q in zip(prices_cents, quantities)) / sum(quantities) / 100


print(percentile([58, 65, 62, 120, 70], 99))
print(vwap([10_010, 10_020, 10_015], [100, 50, 200]))
```

## D.5 Contrôles avant envoi

- [ ] Instrument autorisé, session ouverte, compte autorisé.
- [ ] Quantité > 0, lot size, tick size, prix dans les limites.
- [ ] Notionnel et position projetée sous limites.
- [ ] Débit d'ordres sous limite.
- [ ] ClOrdID unique et idempotent.
- [ ] Kill switch non actif.
- [ ] Message sérialisé et validé selon le schéma.
- [ ] Journal d'audit écrit de façon fiable.

## D.6 Schéma de tick minimal

```text
venue, symbol, event_type, venue_ts_ns, recv_ts_ns, sequence,
price_cents, qty, side, event_id, schema_version
```

Documentez l'unité, la timezone, la source et la définition des champs. Un tick sans `event_id` ni `sequence` est difficile à dédupliquer et à rejouer.

## D.7 Types de messages FIX et valeurs fréquentes

| Tag `35` | Message | Usage | Piège |
|---|---|---|---|
| `0` | Heartbeat | maintien de session | confondre heartbeat et santé métier |
| `1` | TestRequest | vérifier la vivacité du pair | ne pas répondre avec le bon `112` |
| `2` | ResendRequest | demander les messages manquants | boucle de resend sans limite |
| `3` | Reject | rejet de message | confondre rejet de message et rejet d'ordre |
| `4` | SequenceReset | resynchroniser les séquences | `GapFillFlag` mal utilisé |
| `5` | Logout | fermeture propre | couper sans drainer les ordres |
| `8` | ExecutionReport | accusé, exécution, annulation, rejet | lire `150` et `39` ensemble |
| `9` | OrderCancelReject | échec d'annulation | croire que l'ordre est annulé |
| `A` | Logon | ouverture de session | séquence initiale non vérifiée |
| `D` | NewOrderSingle | nouvel ordre | `ClOrdID` non idempotent |
| `F` | OrderCancelRequest | annulation | ne pas conserver l'`OrderID` d'origine |
| `G` | OrderCancelReplaceRequest | amendement | conflit de version ou de priorité |

Valeurs utiles : `54` Side `1` achat, `2` vente ; `40` OrdType `1` market, `2` limit, `3` stop, `4` stop limit ; `59` TimeInForce `0` jour, `1` IOC, `3` FOK, `4` GTC ; `39` OrdStatus `0` nouveau, `1` partiellement rempli, `2` rempli, `4` annulé, `8` rejeté ; `150` ExecType `0` nouveau, `F` rempli, `8` rejeté, `4` annulé. Les valeurs exactes dépendent de la version FIX et du profil de la venue : vérifiez la spécification locale.

## D.8 Correspondance fonctionnelle ITCH / OUCH

| Concept | Market data (type ITCH) | Ordres (type OUCH) |
|---|---|---|
| Ajout d'ordre | Add Order / Add Order MPID | Enter Order |
| Modification | Order Replace | Replace Order |
| Réduction ou suppression | Order Cancel / Order Delete | Cancel Order |
| Exécution | Trade / Order Executed | Executed / Partially Filled |
| Annulation venue | Order Cancel | Canceled / Rejected |
| État système | System Event / Market Participant Position | Login / Accepted / Rejected |
| Référence | Order Reference Number | User Order Reference / Exchange Order ID |

ITCH est orienté diffusion de carnet (souvent multicast, avec séquence et snapshot), OUCH est orienté session d'ordres (accusés, rejets, exécutions). Ne mélangez pas les identifiants entre les deux : le numéro de référence d'un ordre dans le flux de marché n'est pas nécessairement le même que l'identifiant de session côté ordres. Documentez le mapping et testez-le sur les cas d'annulation et de remplacement.

## D.9 Commandes de diagnostic complémentaires

```bash
ethtool -S eth0
tc -s qdisc show dev eth0
chronyc tracking
chronyc sources -v
ptp4l -i eth0 -m -H -s
phc_ctl eth0 get
perf stat -p <pid> -e cycles,instructions,cache-misses -I 1000
cat /proc/interrupts
taskset -pc <pid>
jq '.orders[] | select(.status=="UNKNOWN")' orders.json
python3 -c "import pyarrow.parquet as pq; print(pq.read_schema('ticks.parquet'))"
```

Vérifiez les unités et les droits avant d'utiliser une commande ; `perf`, `tc` et `ptp4l` peuvent modifier le comportement du système ou nécessiter des privilèges. En production, privilégiez des commandes en lecture et journalisez leur exécution.

## D.10 Snippets Python de contrôle

```python
from __future__ import annotations


def fix_checksum(body_without_checksum: str, sep: str = "\x01") -> int:
    total = sum(ord(ch) for ch in body_without_checksum)
    return total % 256


def validate_order(order: dict, seen: dict[str, str]) -> tuple[bool, str]:
    clordid = order.get("clordid")
    if not clordid:
        return False, "clordid manquant"
    if clordid in seen:
        return True, f"doublon idempotent -> {seen[clordid]}"
    if order.get("qty", 0) <= 0:
        return False, "quantite invalide"
    if order.get("price_cents", 0) <= 0:
        return False, "prix invalide"
    return True, "accepte"


def reconcile(local: dict[str, int], venue: dict[str, int]) -> dict[str, tuple[int, int]]:
    keys = set(local) | set(venue)
    return {k: (local.get(k, 0), venue.get(k, 0)) for k in sorted(keys) if local.get(k, 0) != venue.get(k, 0)}


seen: dict[str, str] = {}
for order in [
    {"clordid": "ORD-1", "qty": 100, "price_cents": 10_030},
    {"clordid": "ORD-1", "qty": 100, "price_cents": 10_030},
    {"clordid": "ORD-2", "qty": 0, "price_cents": 10_040},
]:
    ok, reason = validate_order(order, seen)
    if ok and reason == "accepte":
        seen[order["clordid"]] = "ACK-1"
    print(f"{order['clordid']}: ok={ok} motif={reason}")
print("checksum_test=", fix_checksum("8=FIX.4.4|35=D|"))
print("ecarts=", reconcile({"AAPL": 1000, "MSFT": 200}, {"AAPL": 1000, "MSFT": 150}))
```

Le snippet d'idempotence est volontairement minimal : en production, le registre est persistant, indexé par `ClOrdID`, et la décision de retry tient compte de l'état de l'ordre (envoyé, accusé, exécuté, rejeté). Le calcul de checksum doit être appliqué au message sérialisé avec le séparateur réel et avant le champ `10` ; vérifiez-le toujours sur un exemple issu de la spécification de la venue.

## D.11 Aide-mémoire de calculs et de contrôles

- Débit : `messages/s × taille_moyenne_octets × 8 / 1_000_000` = Mbit/s.
- Stockage : `débit_octets/s × durée_session_s / 1e9` = Go par jour ; multiplier par réplicas et diviser par le taux de compression, puis appliquer le facteur de pic si l'on dimensionne une enveloppe.
- Loi de Little : `L = λ × W` ; vérifier qu'une file de capacité finie reste compatible avec la latence cible.
- Percentile nearest-rank : trier, prendre l'index `ceil(q/100 × n) - 1`, borner à zéro ; toujours donner `n`.
- Position projetée : position courante + ordres ouverts non exécutés + ordre entrant ; vérifier les limites avant l'envoi et après chaque exécution partielle.
- Réconciliation : comparer les ensembles d'identifiants, les quantités, les prix, les statuts, les positions, les soldes et les frais ; un total égal ne garantit pas l'absence de deux erreurs compensées.
- Kill switch : bloquer les nouveaux ordres, autoriser annulations, statuts, réconciliation et flatten contrôlé ; tester régulièrement.
- Sécurité : pas de secret dans les logs, market data sans capacité d'ordre, risque et kill switch indépendants, artefacts signés et vérifiés.

# Annexe E — Corrigés des TP, ateliers et examen

## E.1 TP 1 — Modèle de flux et budget

```text
XNAS: pps=90,000 mbps=57.6 stockage_go_jour=168.48 maj_par_symbole=112.5
XEUR: pps=45,000 mbps=23.0 stockage_go_jour=67.39 maj_par_symbole=150.0
total_pps=135,000 debit_mbps=80.64
budget_us=190 marge_us=10
verdict=OK
```

Le dimensionnement doit inclure un facteur de pic, les réplicas, les index, les snapshots et la compression.
- Le tick-to-trade n'inclut ni la latence venue, ni l'exécution, ni l'accusé.
- Pour rejouer une décision, stockez les ticks, les données de référence, la version du code et de la configuration, ainsi que les timestamps de venue et de réception.


## E.2 TP 2 — Message FIX

```text
type=D id=ORD-0001 symbole=AAPL
side=1 qty=100 prix=150.25
checksum=102 valide=True manquants=[]
statut=OK
```

Le checksum dépend du séparateur et de l'encodage
- Il doit être calculé sur le message complet jusqu'au champ `10`.
- Un champ ajouté change la longueur et le checksum.
- Une séquence inattendue doit déclencher une demande de resend ou une reconnexion selon la politique, avec journalisation des deux côtés.
- FIX est lisible et interopérable
- SBE est compact mais impose un schéma strict et versionné.


## E.3 TP 3 — Carnet

```text
best_bid=10010 best_ask=10050 spread_cents=40
niveaux_bid=[(10010, 150), (10000, 200)]
niveaux_ask=[(10050, 90)]
gap=(7, 7) etat=INCOMPLET
```

Le gap est détecté avant l'application de l'événement 8
- Le carnet doit être marqué incomplet et ne pas être utilisé pour décider.
- Une récupération par snapshot ou replay est nécessaire.
- Les prix doivent être des entiers en ticks ou des décimales exactes, pas des flottants approximatifs.


## E.4 TP 4 — Contrôles pré-trade

```text
O1: ACCEPTE position=1400 notionnel=3005000
O2: REJET motif=position
O3: ACCEPTE position=1000 notionnel=6008000
O4: REJET motif=quantite
O5: ACCEPTE position=1100 notionnel=1500000
O6: REJET motif=debit
position_finale=1100 acceptes=3
```

La position projetée inclut l'ordre courant et les ordres ouverts non exécutés.
- Un retry doit utiliser le même `ClOrdID` et un cache persistant.
- Le contrôle de prix aberrant compare au meilleur bid/ask et à un seuil de ticks
- Le tick size et le lot size sont spécifiques à la venue.
- Le kill switch doit laisser passer les annulations et la réconciliation.


## E.5 TP 5 — Ticks Parquet

```text
lignes=5 partitions=['date=2026-12-24']
colonnes=['symbol', 'price_cents', 'qty', 'notional_cents', 'date']
AAPL: ticks=3 qty=350 vwap=100.1429
MSFT: ticks=2 qty=30 vwap=200.0667
```

Le VWAP est calculé sur les ticks de trade, pas sur les quotes.
- Le partitionnement par date limite le nombre de fichiers
- Un partitionnement par symbole peut créer des milliers de petits fichiers.
- Kafka doit choisir explicitement at-least-once ou exactly-once, avec un identifiant d'événement et une déduplication.


## E.6 TP 6 — Latence tick-to-trade

```text
E1: ingestion=12 carnet=13 decision=15 sortie=18 tick_to_trade=58
E2: ingestion=15 carnet=15 decision=15 sortie=20 tick_to_trade=65
E3: ingestion=10 carnet=18 decision=20 sortie=14 tick_to_trade=62
E4: ingestion=30 carnet=30 decision=30 sortie=30 tick_to_trade=120
E5: ingestion=15 carnet=15 decision=20 sortie=20 tick_to_trade=70
ingestion_p50=15 tick_to_trade_p50=65 tick_to_trade_p99=120 tick_to_ack_p99=500
```

Le p99 du tick-to-trade et celui du tick-to-ack ne s'additionnent pas : ce sont des distributions différentes.
- Le p99 du tick-to-ack inclut l'attente de l'accusé et la latence venue.
- Une mesure en charge fermée peut sous-estimer la queue
- Utilisez une charge ouverte et des timestamps planifiés.


## E.7 Ateliers

### Atelier 7 — Plan de déploiement

```text
configuration=OK
secrets=OK
artefact=OK
rollback=OK
connectivite=OK
horloge=OK
risk=OK
kill_switch=OK
supervision=OK
reconciliation=OK
fenetre=KO
verdict=BLOQUE
```

La fenêtre non approuvée bloque le déploiement. Avant l'ouverture, vérifiez les séquences, le carnet initial, l'horloge, les limites et le kill switch. Un changement de schéma doit être compatible ou déployé en expand/contract.

### Atelier 8 — Incident

```text
score=12 severite=SEV1
- activer le kill switch pour les nouveaux ordres
- verifier la session, les sequences et les ordres ouverts
- demander un snapshot et marquer le carnet incomplet
- lancer la reconciliation positions/ordres/executions
- ouvrir un journal d'incident horodate et nommer un commandant
```

À retenir :
- Le kill switch bloque les nouveaux ordres mais doit laisser passer les annulations et la réconciliation.
- Conservez les messages bruts, les IDs, les timestamps, les logs, la configuration et les captures.
- La réconciliation doit être signée et documentée.

### Atelier 9 — Audit sécurité

```text
[haute] MFA absente pour les operateurs
[haute] secrets hors coffre
[haute] service market data autorise a envoyer des ordres
[moyenne] artefacts non signes
total=4
```

Priorisez la séparation market data / ordres, les secrets et la MFA. Un accès d'urgence doit être temporaire, tracé et révoqué. Les artefacts doivent être signés et vérifiés au déploiement.

### Atelier 10 — Preuves finales

```text
latence=OK
gaps=OK
reconciliation=OK
risk=OK
kill_switch=OK
audit=OK
securite=OK
rollback=OK
runbook=OK
verdict=PRET
```

Un verdict automatique ne remplace pas une revue humaine, un plan de communication et une fenêtre approuvée. Le rejeu doit être reproductible avec les versions de schéma, de code et de configuration.

## E.8 Corrigé de l'examen

### Partie 1 — Éléments de réponse

1. Sans séquence, impossible de détecter un gap, un doublon ou un désordre :
    - Le carnet peut être faux sans erreur visible.
    - La séquence et la récupération sont indispensables.

2. Un snapshot est une image complète :
    - Un incrément est une mise à jour.
    - Un gap se récupère par snapshot, replay ou resynchronisation, et le carnet est marqué incomplet entre-temps.

3. Un ordre idempotent ne crée pas de doublon si le retry est répété.
    - Sans idempotence, un timeout suivi d'un retry peut envoyer deux ordres identiques.

4. Quantité, notionnel, position projetée, prix/tick, compte/instrument, session, débit, kill switch.
    - Priorité aux limites qui peuvent causer une perte immédiate.

5. Le VWAP dépend de la fenêtre, des filtres (trades/quotes), de la source et de l'unité de prix.
    - Un VWAP sur trades et un VWAP sur quotes divergent.

6. Tick-to-trade = tick → envoi :
    - Tick-to-ack = tick → accusé
    - Round-trip = aller-retour venue.
    - Ils ne s'additionnent pas car ce sont des distributions et des périmètres différents.

7. Un redémarrage peut renvoyer des ordres non réconciliés, créer des doublons ou aggraver une position incohérente.
    - Il doit être contrôlé et idempotent.

8. Messages bruts, `ClOrdID`, `OrderID`, séquences, timestamps, logs de session, accusés, exécutions, configuration et captures.

9. Le market data ne doit pas pouvoir envoyer d'ordres : séparation des rôles, identités, réseau et permissions.
    - Une compromission de flux ne doit pas devenir une compromission d'ordres.

10. Un rejeu est reproductible avec les ticks, le schéma versionné, la configuration, le code, les données de référence et les horloges documentées.


### Partie 2 — Calculs

**2.1** XA : `60 000 × 90 = 5 400 000` o/s = 43,2 Mbit/s ; XB : `25 000 × 70 = 1 750 000` o/s = 14 Mbit/s. Total : 85 000 msg/s et 57,2 Mbit/s. Stockage moyen : XA `5,4e6 × 23 400 / 1e9 = 126,36 Go` ; XB `1,75e6 × 23 400 / 1e9 = 40,95 Go` ; total 167,31 Go/jour. Avec pic ×4 : 669,24 Go/jour. Avec 3 copies et compression 2,5 : `167,31 × 3 / 2,5 = 200,77 Go/jour` en moyenne, ou `669,24 × 3 / 2,5 = 803,09 Go/jour` si l'on applique le pic. Documentez le choix.

**2.2** Best bid 100,10 ; best ask 100,30 ; spread 0,20. Position projetée `1 000 + 100 = 1 100`, donc acceptable à la limite. Une exécution partielle à 100,30 puis 100,40 porte la position à 1 100 si la quantité totale est 100 ; toute quantité supplémentaire doit être bloquée. Contrôles : notionnel, prix/tick, lot, session, instrument, débit, kill switch, pouvoir d'achat.

**2.3** Latences : `[60, 70, 65, 130, 80]` µs ; moyenne `405/5 = 81` µs. Tri : `[60, 65, 70, 80, 130]` ; p50 = 70 µs (index 2), p99 = 130 µs (index 4). Un timestamp venue supérieur au local peut venir d'un offset d'horloge, d'une unité/timezone erronée, d'un timestamp futur ou d'un domaine différent. Vérifiez PTP/NTP, l'unité, la timezone et le point de capture ; ne traitez pas une latence négative comme réelle.

### Partie 3 — Études de cas

**Cas 1**

- Causes possibles : perte multicast, buffer, filtre, désynchronisation, switch, redémarrage.
- Contrôles : séquence, gap, fraîcheur, état du carnet, compteurs NIC/switch.
- Réponse : marquer le carnet incomplet, bloquer les décisions, demander un snapshot, alerter le risk, envisager le kill switch, communiquer.
- Corrections : surveillance des gaps, récupération automatique bornée, tests de perte, runbook, preuves.


**Cas 2**

- Sans idempotence, le retry crée un deuxième ordre.
- Actions : activer le kill switch pour les nouveaux ordres, conserver les annulations et la réconciliation, identifier les deux ordres, interroger la venue, corriger la position avec validation et trace.
- Prévention : `ClOrdID` stable, cache persistant, tests de reconnexion, réconciliation automatique, runbook et revue.


## E.9 Cas supplémentaires — corrigés détaillés

Ces cas peuvent être utilisés en entraînement, en examen blanc ou en exercice d'équipe.
- Ils ne modifient ni la durée de 2 h ni le format de 100 points de l'examen principal.
- Pour chaque cas, la correction valorise le raisonnement, l'ordre des actions, la préservation des preuves et la prévention
- Les points indiqués sont une proposition de barème.


### Cas 3 — Le risk indisponible en pleine séance (20 points)

**Énoncé**

- À 11:40, le heartbeat du service de risk disparaît.
- Les stratégies continuent d'envoyer des ordres
- La passerelle accepte car le cache de limites local est encore présent.
- Douze secondes plus tard, l'astreinte constate que le risk principal est arrêté et que le risk de secours n'a jamais été testé.
- Le book est calme mais une annonce macroéconomique est prévue dans dix minutes.


**Corrigé attendu** :

1. **Qualification et containment (6 pts)** : identifier l'impact (aucun contrôle dynamique de position/notionnel), l'heure de perte, les stratégies concernées, les ordres envoyés depuis la panne et les positions projetées.
    - Utiliser le kill switch pour bloquer les nouveaux ordres, tout en laissant annulations, statuts et réconciliation.
    - Ne pas s'appuyer sur le cache local comme preuve de contrôle si sa fraîcheur ou sa version n'est pas vérifiée (2 pts pour le kill switch et les opérations conservées, 2 pts pour l'identification du périmètre, 2 pts pour la préservation des logs et de l'état).

2. **Décision risk (7 pts)** : choisir entre attendre la reprise, basculer sur un risk de secours testé, ou utiliser des limites statiques bornées avec validation humaine.
    - Justifier selon l'impact, la durée et la proximité de l'annonce.
    - Réduire le périmètre (symboles/stratégies) et les limites si la reprise n'est pas immédiate.
    - Vérifier la version de configuration, l'horloge et les positions avant toute reprise.
    - Ranger explicitement l'option « continuer avec le cache sans contrôle » comme inacceptable sans analyse et plafond (3 pts décision argumentée, 2 pts limites/périmètre, 2 pts vérifications avant reprise).

3. **Reprise et preuves (7 pts)** : ne rouvrir qu'après heartbeat stable, réconciliation des ordres envoyés pendant la panne, contrôle des positions et test du risk.
    - Conserver la chronologie, les messages, les logs, l'état du cache, la configuration et la décision signée.
    - Post-mortem : pourquoi le risk de secours n'était pas testé, pourquoi la bascule n'est pas automatique ou encadrée, comment détecter plus vite.
    - Actions : redondance testée, watchdog avec alerte, mode fail-closed ou limites statiques documentées, exercice de bascule (3 pts reprise contrôlée, 2 pts preuves, 2 pts actions préventives).


### Cas 4 — La clé de session dans les logs (20 points)

**Énoncé**

- Un développeur découvre qu'un champ `RawMessage` contenant la clé de session FIX apparaît dans les logs de debug d'un service de supervision.
- Les logs sont conservés 30 jours sur un serveur accessible à l'équipe d'exploitation.
- Aucune alerte n'a été déclenchée.


**Corrigé attendu** :

1. **Évaluation (5 pts)** : qualifier l'exposition (secret, durée, nombre de lecteurs, accès externes éventuels, utilisation de la clé), considérer la clé comme compromise, identifier les sessions et comptes concernés, vérifier si des ordres ont été envoyés pendant la période (2 pts qualification, 2 pts périmètre, 1 pt horodatage/domaine).

2. **Confinement (5 pts)** : révoquer et rotationner la clé avec la procédure de double secret ou une fenêtre de bascule :
    - Invalider les sessions concernées si nécessaire
    - Examiner les journaux de session et d'ordres
    - Activer le kill switch si activité suspecte
    - Restreindre l'accès au serveur de logs et préserver les preuves (2 pts révocation/rotation, 2 pts examen des ordres, 1 pt preuves).

3. **Correction et prévention (7 pts)** : supprimer le log du champ sensible, activer la masquage par défaut, revoir les niveaux de log en production, réduire la rétention des logs de debug, restreindre l'accès et chiffrer, ajouter un scan de secrets dans le code et les logs, tester la détection d'accès au coffre et d'exfiltration, ajouter une alerte sur l'usage anormal de la clé.
    - Documenter la leçon : les logs de debug sont un actif sensible (3 pts correction immédiate, 2 pts contrôles de prévention, 2 pts détection/test).

4. **Preuves et notification (3 pts)** : dossier d'incident, chronologie, décisions, hashes des logs, accès au serveur, notification conformité/sécurité selon la politique, actions avec propriétaires et échéances.


### Barème indicatif des cas supplémentaires

Chaque cas est noté sur 20 points avec la même logique que l'examen : 40 % pour le diagnostic et la qualification, 35 % pour la décision et les actions immédiates, 25 % pour les preuves et la prévention.
- Un cas supplémentaire réussi exige au moins un mécanisme correct, une action ordonnée, une preuve conservée et une mesure préventive testable.
- Une réponse qui propose de désactiver le risk, le kill switch ou les annulations sans analyse de risque documentée perd les points de sécurité et de décision.
