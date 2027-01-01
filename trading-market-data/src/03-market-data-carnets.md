# Module 3 : Market data, multicast et carnets d'ordres

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir** : Un carnet valide est un triplet (snapshot, incréments, séquence) reconstruit de façon atomique. Un seul gap suffit à rendre l'état suspect : on gèle la décision, on récupère, on reprend à la bonne séquence. Le multicast est économique mais non fiable par construction ; la conflation détruit de l'information ; MBO donne le détail au prix du volume. La qualité se mesure (gaps, fraîcheur, drops) et l'arbitrage de sources obéit à une politique explicite, jamais à l'improvisation.

## 3. La construction mentale

![Market data, multicast et carnet d'ordres](assets/diagrams/market-data-carnets.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **3.1 Snapshot, incréments et séquence : la mécanique de synchronisation**
- **3.2 Canaux, protocoles et types de flux**
- **3.3 Multicast : adhésion, pertes et observabilité**
- **3.4 MBP, MBO, conflation et algorithmes de carnet**
- **Pièges fréquents du market data**

## 4. Le mécanisme réel

### 3.1 Snapshot, incréments et séquence : la mécanique de synchronisation

Le market data n'est pas une suite de cotations indépendantes : c'est un **état complet** (le **snapshot**) accompagné de **changements** (les **incréments**), numérotés par une **séquence** croissante. Le snapshot donne le carnet à un instant et à une séquence de référence `S_snap` ; chaque incrément décrit un ajout, une modification, une suppression ou une exécution. Le **gap de séquence** est un saut dans la numérotation attendue : le carnet est alors incomplet ou incohérent, même si chaque message reçu est syntaxiquement valide. Un **carnet croisé** (best bid supérieur ou égal au best ask) est un autre symptôme d'incohérence : il rend toute décision dangereuse.

La procédure correcte de synchronisation tient en six gestes. D'abord, **s'abonner aux incréments** (ou les mettre en buffer) avant de demander le snapshot, sinon la fenêtre entre l'image et l'abonnement est perdue. Ensuite, recevoir le snapshot avec sa séquence `S_snap`. Puis bufferiser les incréments arrivés pendant le transfert, écarter ceux de séquence inférieure ou égale à `S_snap` (déjà inclus), et appliquer strictement ceux de `S_snap+1` à la suite. Vérifier qu'aucun trou ne sépare le snapshot du premier incrément : sinon le snapshot est périmé ou le flux a un gap, et il faut recommencer. Valider l'état (spread non croisé, quantités positives, niveaux cohérents, checksum si fourni). Enfin, **basculer atomiquement** le carnet reconstruit vers les consommateurs, sans jamais exposer un état intermédiaire.

```text
flux: snapshot(100) -> inc(101) -> inc(102) -> [103 perdu] -> inc(104)
carnet:    valide       valide      valide      GAP détecté
                                                  |
                       geler la décision, marquer INCOMPLET,
                       demander un snapshot ou un replay, reprendre >= 104
```

Le **replay** (rediffusion d'un flux ou d'un historique) sert à la fois à récupérer et à tester. Un snapshot de secours (un snapshot plus ancien complété par le journal local des incréments) est souvent plus rapide et plus fiable qu'un snapshot à chaud en pleine rafale. Conservez donc un journal local numéroté et sachez jusqu'où vous pouvez remonter. Le piège classique est de reconstruire le carnet uniquement à partir d'incréments depuis le démarrage : sans snapshot initial, l'état de départ est faux, et rien ne le signale.

### 3.2 Canaux, protocoles et types de flux

Un flux de production combine plusieurs **canaux** qui n'ont ni la même cadence, ni la même sémantique, ni le même mode de défaillance. Les confondre conduit à des erreurs subtiles : mélanger des trades confl atés avec des incréments complets fausse un VWAP ; ignorer un flux de statut de session conduit à envoyer un ordre sur un marché en pause.

| Canal | Contenu | Cadence | Rôle critique |
| --- | --- | --- | --- |
| Snapshot | État complet, statuts, références | À la demande / périodique | Amorçage et récupération |
| Incréments L2 | Meilleures limites et niveaux agrégés | Événementiel | Top-of-book et profondeur |
| Incréments MBO | Ordres individuels (ajout, modification, suppression) | Événementiel | File d'attente et simulation d'exécution |
| Trades et exécutions | Prix, quantité, côté agresseur, identifiants | Événementiel | VWAP, TCA, marquage |
| Statuts de session | Ouverture, pause, reprise, clôture | Rare | Autorisation d'envoi, gestion des ordres |
| Données de référence | Tick size, lot, devise, calendrier | Journalière / à chaud | Validation des ordres |
| News et événements | Annonces, suspensions, corporate actions | Ad hoc | Contexte et risque |

Le choix du protocole n'est pas neutre : **FIX** convient aux snapshots et aux flux lents, **SBE** aux flux binaires à schéma, **ITCH** ou des protocoles propriétaires au multicast haut débit, **WebSocket/HTTP** à la distribution externe et aux tableaux de bord. Un flux WebSocket pratique pour un écran n'a pas sa place dans le chemin de décision d'une stratégie sensible à la latence. Les contraintes contractuelles : droits de redistribution, niveau de service, capacité de rejeu, observabilité : pèsent autant que la performance brute. Vérifiez aussi les **licences** : un flux acheté pour l'affichage n'est pas toujours utilisable pour du trading automatisé ou revendu. L'**équité d'accès** et les règles de marché (limites de débit, bandes de prix, disjoncteurs) font partie du contrat au même titre que la spécification technique.

### 3.3 Multicast : adhésion, pertes et observabilité

Le **multicast IP** permet à un émetteur de diffuser un paquet vers un groupe d'abonnés sans dupliquer le trafic à la source. L'adhésion se fait côté hôte par **IGMP** (Internet Group Management Protocol) en IPv4, ou MLD en IPv6, et dans le réseau par **PIM** (Protocol Independent Multicast) qui construit l'arbre de distribution. Les routeurs ne dupliquent les paquets que vers les branches où des récepteurs sont inscrits. C'est efficace pour l'émetteur, mais cela crée des modes de panne spécifiques.

D'abord la **perte** : UDP ne retransmet pas, et un paquet perdu crée un gap de séquence, parfois plusieurs messages dans une rafale. Ensuite le **désordre** : plusieurs chemins ou mécanismes de réplication peuvent livrer les paquets hors ordre ; le récepteur doit bufferiser par séquence. Vient la **duplication** : un paquet peut arriver deux fois, il faut dédupliquer. Le **fan-out** joue aussi : un abonné qui rejoint le groupe tard ne reçoit pas l'historique et doit demander un snapshot. La **fragmentation** IP est dangereuse : un message plus grand que la MTU est découpé et la perte d'un fragment perd tout le datagramme ; préférez des messages bornés et testez la taille maximale. Enfin les **buffers** : un consommateur trop lent fait déborder le buffer noyau ou le ring de la carte réseau, et les paquets disparaissent silencieusement.

Analogie : le multicast ressemble à une diffusion radio. L'émetteur parle une fois, tout le monde entend, mais celui qui branche son poste en retard a manqué le début et celui qui a du bruit perd des mots. La responsabilité de la récupération appartient à l'auditeur, pas à la station. D'où l'importance de l'**observabilité** : compteurs de paquets par flux, gaps par séquence, drops NIC (Network Interface Card, carte réseau) et socket, latence de réception, débit par canal. Un flux multicast sans métriques de perte est ingérable : vous ne découvrirez le problème que le jour où un carnet sera faux.

```bash
# Diagnostiquer l'adhésion et les pertes côté hôte
ip maddr show dev eth0          # groupes multicast rejoints
ip -s link show eth0            # compteurs RX/TX et erreurs
ethtool -S eth0 | grep -i drop  # drops détaillés par la carte
cat /proc/net/igmp              # adhésions IGMP vues par le noyau
```

### 3.4 MBP, MBO, conflation et algorithmes de carnet

Deux niveaux de détail coexistent. Le **MBP** (Market By Price) agrège les ordres par niveau de prix : c'est la **profondeur** L2, compacte et suffisante pour le top-of-book. Le **MBO** (Market By Order) conserve chaque ordre individuellement avec son identifiant, sa quantité, sa priorité et son horodatage ; il permet de reconstituer la file d'attente à un prix, de simuler des exécutions et d'étudier la microstructure, au prix d'un volume et d'une sensibilité aux gaps bien plus élevés. La **conflation** consiste à ne garder que la dernière valeur d'un symbole ou d'un niveau sur une fenêtre, réduisant le débit mais supprimant les états intermédiaires. Elle est acceptable pour un tableau de bord, inacceptable pour un calcul de file d'attente ou de market making. Si la venue conflate, l'information est perdue avant vous ; si vous conflatez localement, vous maîtrisez la politique mais payez le débit d'entrée. Dans tous les cas, la conflation doit être déclarée : fenêtre, clé, timestamp conservé, effet sur les séquences.

Un carnet **L2** se représente par deux tables `prix -> quantité` (bid et ask) avec accès au meilleur niveau, mise à jour, suppression et itération des `k` meilleurs niveaux. En Python, un dictionnaire donne un accès O(1) mais le meilleur niveau exige un tri ou une structure ordonnée ; en C++ ou Rust, une carte ordonnée, un arbre ou un tas indexé donne O(log n) ou O(1) amorti. Un carnet **MBO** ajoute une table `order_id -> (prix, côté, quantité, priorité, timestamp)` et des index par prix. Les événements doivent être validés : un `delete` sur un ordre inconnu, une exécution supérieure à la quantité restante, un `add` avec un identifiant déjà présent sont des signaux d'incohérence à journaliser et à traiter.

| Erreur courante | Conséquence | Remède |
| --- | --- | --- |
| Prix en flottant binaire | Arrondis, égalités fausses | Entiers en ticks ou décimaux exacts |
| Niveau à quantité zéro non supprimé | Meilleur niveau fantôme | Supprimer dès la quantité nulle |
| `modify` traité comme delete + add | Perte de priorité | Appliquer la sémantique de modification |
| Unités mélangées (centimes, ticks, unités) | Prix ou quantité faux | Normaliser à l'ingestion, documenter l'unité |
| Carnet partagé sans isolation | Mutation concurrente | Copie immuable ou structure dédiée par consommateur |

Enfin, la **redondance de sources** (flux A et flux B, ou primaire et secours) ne doit pas être un mélange aveugle. Une politique robuste combine **santé** (fraîcheur, gaps, débit, erreurs de parsing), **cohérence** (comparaison des meilleures limites et des séquences), **hystérésis** (ne pas basculer sur un écart transitoire), **hystérésis de retour** (attendre la stabilité avant de revenir au primaire) et **journalisation** de chaque bascule. Deux sources peuvent différer légitimement (latence, conflation, périmètre, horaire de session) ; comparez ce qui est comparable, ne mélangez jamais les incréments de deux sources dans un même carnet, et préférez un état **dégradé** explicite à un carnet construit sur deux histoires incohérentes.

### Pièges fréquents du market data

- **Décider sur un carnet incomplet** ou croisé parce que « le prix est encore plausible » : c'est le scénario type de perte silencieuse.
- **Appliquer un incrément deux fois** après une bascule de snapshot non atomique, ou exposer un carnet partiellement reconstruit aux consommateurs.
- **Oublier de s'abonner avant de demander le snapshot** et perdre les incréments de la fenêtre de recouvrement.
- **Utiliser une donnée fraîche mais sans âge borné** : un cadencement irrégulier rend un prix exact inutilisable s'il a trop de retard.
- **Basculer entre sources sans hystérésis** : oscillations, carnets mélangés, décisions instables.
- **Ignorer les messages de statut de session** : un carnet correct pendant une pause ou un halt n'autorise pas l'envoi.

## 5. L'application

**Objectifs du chapitre**

- Comprendre les flux de market data : snapshots, incréments, trades, statuts et données de référence.
- Gérer les séquences, les gaps, le désordre et la récupération par snapshot ou replay.
- Reconstruire un carnet d'ordres à partir d'événements et calculer les meilleures limites.
- Réaliser le TP 3 : reconstruire un carnet et détecter un gap.

**Mise en pratique guidée**

- **3.2 TP 3 : Reconstruire un carnet** — appliquer des événements synthétiques, calculer le meilleur bid/ask et le spread, puis détecter un trou de séquence.
  - Étapes : Complément : carnet MBO, exécution partielle et détection d'incohérence

## 6. La vérification

1. Quelle différence entre snapshot et incrément ?
2. Pourquoi la séquence est-elle aussi importante que le contenu ?
3. Quels risques présente le multicast pour la récupération ?
4. Pourquoi faut-il éviter les flottants pour les prix ?
5. Que doit faire un consommateur face à un gap non récupérable ?

> **À retenir**
> Un carnet est un **état dérivé** d'un flux ordonné. Sans séquence, sans récupération et sans gestion des gaps, il devient une source de décisions fausses. Préférez un état explicitement incomplet à un état silencieusement faux.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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

> **En production / hedge fund** : Un moteur de carnet valide le flux avant d'appliquer chaque incrément : numéro attendu, version de schéma, prix en entiers, quantités positives, cohérence croisée. En cas de gap, il peut basculer sur une source B, demander un snapshot, ou marquer le symbole comme non tradable. Les snapshots et incréments sont journalisés avec leur séquence pour permettre un rejeu exact et une analyse post-incident.
>
> **Erreur de débutant** : Appliquer les messages dès qu'ils arrivent même si la séquence a sauté, utiliser des flottants pour les prix, ou reconstruire le carnet uniquement à partir d'incréments sans snapshot initial. On obtient un carnetqui « a l'air » normal mais dont le meilleur prix est faux.
>
> **À savoir expliquer** : Pourquoi snapshot et incréments vont ensemble, comment on détecte et récupère un gap, la différence entre MBP et MBO, l'effet de la conflation, et pourquoi un carnet croisé ou périmé doit bloquer la décision. Expliquez aussi le compromis multicast (scalabilité, perte) vs TCP (fiabilité, sessions).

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

## 3.2 TP 3 : Reconstruire un carnet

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

### Complément : carnet MBO, exécution partielle et détection d'incohérence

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
<!-- DETAIL:FIN -->
