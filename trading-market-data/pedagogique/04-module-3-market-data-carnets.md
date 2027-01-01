# Module 3 — Market data, multicast et carnets d'ordres

> [← Module 2](03-module-2-fix-sbe-itch.md) · [Index](README.md) · [Module 4 →](05-module-4-order-entry-risk.md)

## 📖 Leçon du jour

Tu sais lire un message ; tu vas maintenant reconstruire **l'état du marché**. Objectif : comprendre les canaux de market data (snapshots, incréments, trades, statuts, référentiel), gérer séquences, gaps, désordre et récupération, reconstruire un carnet d'ordres et décider quand il ne faut **pas** trader.

**Durée** : 4 h 30 · **Prérequis** : modules 1 et 2 · **TP associé** : TP 3.

---

## 🏠 L'analogie du prof : la photo et les avenants

Un carnet d'ordres n'est pas un fichier qu'on lit : c'est une **photo qu'on reconstitue**.

- Le **snapshot** est la **photo complète** du tableau à un instant précis, avec un numéro de séquence `S_snap` écrit au dos.
- Les **incréments** sont des **avenants** numérotés : `101` ajoute une ligne, `102` modifie une quantité, `103` efface. Il faut les appliquer dans l'ordre exact, sans en sauter un ni en appliquer deux fois.
- Si l'avenant `103` manque, tu as un **gap**. Tu peux avoir l'impression que le tableau est lisible, mais **il est faux**. La seule réponse honnête : marquer `INCOMPLET`, mettre les avenants suivants de côté, demander une nouvelle photo ou rejouer le journal.

Et comme le marché bouge en continu, même une photo exacte peut être **périmée**. Un carnet juste mais vieux de deux secondes ne vaut rien pour décider maintenant.

> 💡 **Idée clé** : un message valide n'est pas un état valide. Un état explicitement incomplet vaut toujours mieux qu'un état silencieusement faux.

---

## 3.1 Les canaux du market data

Un flux de production n'est pas un tuyau unique : il combine plusieurs canaux, avec des cadences et des sémantiques différentes.

| Canal | Contenu | Cadence | Usage critique |
|---|---|---|---|
| **Snapshot initial** | État complet du carnet, statuts, références | À la demande ou périodique | Amorçage, récupération |
| **Incréments L2** | Meilleures limites, niveaux agrégés | Événementiel | Top-of-book, profondeur agrégée |
| **Incréments MBO** | Ajout, modification, suppression d'ordres individuels | Événementiel | File d'attente, microstructure |
| **Trades / exécutions** | Prix, quantité, côté agresseur, identifiants | Événementiel | VWAP, TCA, marquage |
| **Statuts de session** | Ouverture, pause, reprise, halt, clôture | Rare | Décision d'envoi, purge des ordres |
| **Données de référence** | Symbole, tick size, lot, devise, calendrier | Journalière / à chaud | Validation des ordres |
| **Indices, news** | VWAP, cours de référence, annonces | Périodique / ad hoc | Contexte, risque |

Les protocoles varient : **FIX** pour les snapshots et flux lents, **SBE** pour les flux binaires à schéma, **ITCH** ou propriétaire pour le multicast, **WebSocket/HTTP** pour les dashboards. Un WebSocket pratique pour un écran n'est pas adapté au chemin de décision latence-sensible. Le choix dépend aussi du **droit de redistribution**, du **SLA** et de la **capacité de rejeu**.

---

## 3.2 Snapshots et incréments : la mécanique de synchronisation

```mermaid
flowchart LR
    S["Snapshot<br/>seq = 100"] --> B["Buffer d'incréments<br/>101, 102, 104..."]
    I["Flux d'incréments"] --> B
    B --> F{"Séquence attendue ?"}
    F -->|"101, 102 OK"| A["Carnet appliqué<br/>seq = 102"]
    F -->|"104 manque 103"| G["GAP : carnet<br/>INCOMPLET"]
    G --> R["Demander un nouveau<br/>snapshot ou rejouer"]
    R --> S
    style F fill:#eef8f8,stroke:#0e7c86
    style G fill:#fdecec,stroke:#b91c1c
```

📐 **[Schéma : snapshot, incréments, gap et reconstruction du carnet](diagrams/market-data-carnets.svg)**

La procédure correcte, dans l'ordre :

1. **S'abonner d'abord aux incréments** (ou les bufferiser localement) **avant** de demander le snapshot : sinon les messages émis entre la photo et l'abonnement sont perdus.
2. **Recevoir le snapshot** avec son numéro de séquence `S_snap` et l'état des statuts.
3. **Bufferiser** les incréments reçus pendant le transfert, **écarter** ceux de séquence ≤ `S_snap` (déjà inclus) et appliquer strictement à partir de `S_snap + 1`.
4. **Détecter le trou** entre `S_snap` et le premier incrément bufferisé : si le snapshot ne couvre pas la séquence attendue, il est périmé ou le flux a un gap → recommencer ou demander un nouveau snapshot.
5. **Valider** l'état obtenu : spread non croisé, quantités positives, niveaux cohérents, nombre d'ordres ou checksum si fourni.
6. **Basculer atomiquement** le carnet reconstruit vers les consommateurs, sans jamais exposer un état intermédiaire.

Les pièges classiques : snapshot **partiellement appliqué** exposé aux stratégies, snapshot plus ancien que le premier incrément, incrément appliqué deux fois après bascule, changement de session qui invalide les séquences. Le snapshot doit être **versionné** et **immuable** pendant la reconstruction ; toute mise à jour pendant ce temps va dans le buffer.

Le **snapshot de secours** (snapshot plus ancien + replay du journal) est souvent plus rapide et plus fiable qu'un snapshot à chaud en pleine rafale. Conserve un journal local des incréments avec leurs séquences et sache jusqu'où tu peux rejouer.

> ⚠️ **Piège** : un snapshot sans numérotation exploitable est difficile à valider. Préfère les venues qui fournissent une séquence de référence ou un identifiant de vue.

---

## 3.3 Multicast : adhésion, arbre et pertes

Le **multicast IP** diffuse un paquet d'une source vers un groupe d'abonnés. L'adhésion se fait par **IGMP** côté hôte (MLD en IPv6) et **PIM** dans le réseau ; l'arbre de distribution ne duplique que vers les branches où des récepteurs se sont inscrits. L'émetteur économise de la bande passante, mais l'abonné hérite de problèmes spécifiques :

- **Perte de paquets** : UDP ne retransmet pas. Une perte crée un gap de séquence, parfois plusieurs messages dans le même paquet ou dans une rafale.
- **Désordre** : chemins multiples, réplication ou équilibrage peuvent livrer hors ordre ; le récepteur bufferise par séquence.
- **Duplication** : un paquet peut arriver deux fois (redondance réseau, retransmission applicative) ; il faut dédupliquer.
- **Arrivée tardive** : un abonné qui rejoint le groupe ne reçoit pas l'historique ; il lui faut un snapshot.
- **MTU et fragmentation** : un message plus grand que la MTU est fragmenté au niveau IP ; perdre un fragment perd tout le datagramme. Messages bornés et taille maximale testée.
- **Buffer socket et ring NIC** : un consommateur trop lent fait déborder le buffer noyau ou le ring ; les paquets disparaissent silencieusement. Surveille les drops, ajuste buffers, queues et affinité CPU.

Face à cela, le **TCP** simplifie la fiabilité et l'ordre, mais ajoute sessions, acquittements et latence. Le choix dépend de la venue et du contrat.

Pour l'**observabilité**, instrumente : paquets par flux, gaps par séquence, drops NIC/socket, latence de réception, débit par canal. Un flux multicast sans métriques de perte est ingérable : tu ne verras le problème que quand un carnet sera faux.

```mermaid
flowchart TD
    V["Venue<br/>émetteur multicast"] --> R["Réseau PIM<br/>arbre de distribution"]
    R --> A["Abonné A<br/>IGMP join"]
    R --> B["Abonné B<br/>IGMP join"]
    R --> C["Abonné C<br/>IGMP join"]
    A --> D["Gap / doublon<br/>désordre possible"]
    D --> E["Buffer par séquence<br/>+ détection gap"]
    E --> F["Carnet sain<br/>ou INCOMPLET"]
    style D fill:#fff7e8,stroke:#9a5b06
    style F fill:#e8f7f1,stroke:#047857
```

---

## 3.4 Conflation, profondeur et structures de carnet

La **conflation** garde seulement la dernière valeur d'un symbole ou d'un niveau pendant une fenêtre au lieu de transmettre chaque mise à jour. Elle réduit bande passante et CPU, mais **perd de l'information** : trades intermédiaires, ordre des mises à jour, variations de profondeur. Une conflation à 10 ms peut suffire à un dashboard ; elle est inacceptable pour du market making ou un calcul de file d'attente.

| Vue | Contenu | Avantage | Limite |
|---|---|---|---|
| **Top-of-book** | Meilleur bid/ask et quantités | Peu coûteux | Insuffisant pour la liquidité réelle |
| **L2 agrégé** | Niveaux de prix → quantité totale | Compact, routage, profondeur | Ne dit pas combien d'ordres ni leur âge |
| **MBO** | Chaque ordre individuel, priorité d'arrivée | File d'attente, simulation, microstructure | Très volumineux, sensible aux gaps |

La conflation doit être **déclarée dans le contrat de données** : fenêtre, clé, politique en rafale, timestamp conservé (dernier événement ou début de fenêtre), impact sur les séquences. Ne mélange jamais messages conflátés et exécutions dans un même VWAP sans documenter la source.

### Algorithme L2 et MBO

Un carnet **L2** se représente par deux dictionnaires `prix → quantité` (bid et ask). En Python, l'accès est O(1) mais le meilleur niveau exige un tri O(n log n) ou une structure triée ; en C++/Rust, une carte ordonnée ou un tas indexé donne O(log n) ou O(1) amorti.

Un carnet **MBO** ajoute une table `order_id → (prix, côté, quantité, priorité, timestamp)` et des index par prix. Chaque `add`, `modify`, `delete`, `execute` est validé : `delete` sur un ordre inconnu, `execute` supérieur à la quantité restante, `add` avec un identifiant déjà présent sont des **signaux d'incohérence**. Pour la file d'attente, l'ordre d'arrivée au même prix doit être préservé : un agrégat L2 ne le permet pas.

Erreurs classiques :

- **flottants** pour les prix (arrondis, égalités fausses) → entiers en ticks ou décimaux exacts ;
- oublier de supprimer un niveau quand la quantité tombe à **zéro** ;
- appliquer un `modify` comme suppression/insertion et **perdre la priorité** ;
- mélanger les unités (centimes vs unités, ticks vs prix) ;
- exposer une référence mutable sans **isolation** aux consommateurs.

---

## 3.5 Séquences, gaps et récupération

La **latence de market data** inclut propagation, réception, décodage, mise à jour du carnet et publication interne. La **fraîcheur** compte autant : un message tardif appliqué après une décision produit un ordre sur un prix obsolète. Ajoute un timestamp **venue**, un timestamp **réception** et un timestamp **application**, et compare-les.

### Matrice de décision face à une anomalie de séquence

| Situation | Diagnostic probable | Action immédiate | Action de fond |
|---|---|---|---|
| Gap de 1 à quelques séquences | Perte UDP ou rafale | Bufferiser, demander resend/snapshot | Surveiller taux de perte, ring NIC, arbre multicast |
| Gap large ou croissant | Session désynchronisée, source changée, arrêt/reprise | Marquer le carnet **indisponible**, couper la décision | Resynchroniser par snapshot, vérifier source et logs |
| Message dupliqué | Redondance réseau ou rejeu | Ignorer si déjà appliqué (cache de séquences) | Corriger topologie ou politique de rejeu |
| Message hors ordre | Chemins multiples ou jitter | Buffer borné par séquence, timeout de réassemblage | Investiguer QoS, réplication, désordre |
| Séquence qui recule | Reset de session ou bascule de source | Bloquer les décisions, ne pas écraser l'état | Reconstruire depuis snapshot, alerter |
| Snapshot de séquence antérieure | Snapshot périmé | Demander un nouveau snapshot, garder le buffer | Automatiser la validation de séquence |
| Timestamp futur ou très ancien | Horloge non synchronisée ou source suspecte | Quarantaine, alerte | Corriger PTP/NTP, surveiller dérive et saut |

```mermaid
stateDiagram-v2
    [*] --> OK: snapshot + incréments appliqués
    OK --> BUFFERING: message hors ordre
    OK --> INCOMPLET: gap de séquence
    BUFFERING --> OK: trou comblé dans le timeout
    BUFFERING --> INCOMPLET: timeout
    INCOMPLET --> RECOVERING: demande snapshot / replay
    RECOVERING --> OK: nouvelle base validée et bascule atomique
    INCOMPLET --> UNAVAILABLE: récupération échouée
    UNAVAILABLE --> RECOVERING: nouvelle tentative
    OK --> UNAVAILABLE: fraîcheur dépassée
```

La règle d'or : une anomalie de séquence n'est **jamais** « auto-réparée » par un `try/except` silencieux. L'état du carnet porte un **statut de santé** (`ok`, `buffering`, `recovering`, `unavailable`) et une **raison**, consultables par les consommateurs. La stratégie vérifie ce statut avant de décider ; à défaut, le risque ou le moteur d'exécution refuse d'envoyer sur un carnet non sain.

---

## 3.6 Qualité, fraîcheur et arbitrage de sources

La qualité se mesure à quatre niveaux :

- **Ingestion** : taux de messages invalides, erreurs de parsing, gaps, doublons, hors bornes.
- **État** : carnet croisé (best bid ≥ best ask), spread négatif, quantité nulle ou négative, profondeur aberrante, ordre orphelin.
- **Fraîcheur** : âge du dernier message par symbole, retard vs horodatage venue, dérive entre flux.
- **Disponibilité** : temps passé en `unavailable`, temps de récupération, nombre de bascules de source.

Définis des **SLO** explicites : par exemple ≥ 99,9 % du temps un carnet sain par symbole liquide, récupération d'un gap en moins de 500 ms, taux de messages invalides < 10⁻⁶, âge p99 < 100 ms. Un dashboard qui n'affiche que le débit moyen masque les gaps et les carnets croisés.

### L'âge actionnable

Chaque événement devrait porter : timestamp **venue** (source), timestamp **réception** (NIC ou application), timestamp **application** (mise à jour du carnet) et, si possible, timestamp de **publication** interne. Quatre temps qui permettent de calculer latence de transport, latence de traitement, âge au moment de la décision et délai de bout en bout.

L'**âge actionnable** est l'écart entre le dernier événement reçu pour un symbole et l'instant présent (ou de décision). Un âge élevé peut être normal sur un symbole peu liquide : il faut une politique **par symbole et par régime de marché**, avec seuils d'alerte et de blocage. Compare aussi l'âge du carnet à la vitesse du marché : si le prix bouge plus vite que ton temps de traitement, ton carnet est structurellement en retard même s'il est « à jour » à quelques millisecondes près.

### Arbitrage entre sources A et B

De nombreuses plateformes reçoivent le même marché par deux sources (deux lignes, deux fournisseurs, primaire + secours). Une politique robuste combine :

- **santé** : fraîcheur, gaps, débit, erreurs de parsing ;
- **cohérence** : comparaison des meilleures limites, séquences, trades ;
- **hystérésis** : ne pas basculer pour un écart transitoire d'un message ;
- **hystérésis de retour** : attendre une stabilité avant de revenir à la source primaire ;
- **journalisation** de chaque bascule avec sa cause et l'état des deux sources.

Une bascule trop sensible oscille ; une bascule trop lente laisse la stratégie sur une source morte. Deux sources peuvent différer **légitimement** (latence, conflation, périmètre, session). Si elles divergent durablement, **ne mélange pas leurs incréments** : choisis une source et marque l'autre comme non fiable. Un état **dégradé** explicite vaut mieux qu'un carnet construit sur deux histoires incohérentes.

> 🏦 **En production** : un moteur de carnet valide avant d'appliquer chaque incrément — numéro attendu, version de schéma, prix entiers, quantités positives, cohérence croisée. En cas de gap : bascule sur la source B, demande de snapshot, ou marque le symbole **non tradable**. Snapshots et incréments sont journalisés avec leur séquence pour le rejeu exact et l'analyse post-incident.

---

## 3.7 TP 3 — Reconstruire un carnet et détecter un gap

**Objectif** : appliquer des événements synthétiques, calculer best bid/ask et spread, puis détecter un trou de séquence.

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

**Résultat attendu** :

```text
best_bid=10010 best_ask=10050 spread_cents=40
niveaux_bid=[(10010, 150), (10000, 200)]
niveaux_ask=[(10050, 90)]
gap=(7, 7) etat=INCOMPLET
```

Le gap est détecté avant d'appliquer l'événement 8 ; le carnet ne doit pas être utilisé pour décider.

### Travail demandé

1. Pourquoi marquer le carnet incomplet après un gap ? Que doit faire le consommateur ?
2. Ajouter un message de trade et un message de statut de session, sans les confondre avec des ordres.
3. Un prix encodé en flottant rend deux niveaux « égaux » à tort. Expliquer et corriger.
4. Le flux arrive dans le désordre : quelles stratégies de buffer, de séquence et de timeout ?
5. Comment mesurer la fraîcheur et alerter si le marché bouge plus vite que le traitement ?

### Complément — MBO, exécution partielle et incohérence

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

L'exécution partielle de `O2` réduit sa quantité restante sans supprimer l'ordre ; `O4` s'agrège à `10 010` avec `O1`. Le trou `(14, 14)` est détecté avant `seq=15` ; le carnet est marqué incomplet et ne doit pas être utilisé, même si les niveaux affichés semblent plausibles. Si `best_bid >= best_ask`, c'est une **incohérence critique** (gap, ordre croisé autorisé par la venue, ou bug) : alerter et bloquer la décision.

| Étape | Ce qu'elle fait | Attendu | Piège |
|---|---|---|---|
| Initialisation | Applique le snapshot avec sa séquence | Carnet avec bids/asks triés | Démarrer sur un incrément sans snapshot |
| Incréments | Ajoute, modifie, supprime au numéro attendu | Best bid `10010`, ask `10050`, spread `40` | Appliquer avant de vérifier la séquence |
| Gap | Compare reçu vs attendu avant d'appliquer | `gap=(7, 7) etat=INCOMPLET` | Appliquer l'événement 8 malgré le gap |
| Meilleures limites | Prend le meilleur prix de chaque côté | Bid `[(10010, 150), (10000, 200)]`, ask `[(10050, 90)]` | Côté vide non géré, tri inversé |
| Décision | Interdit de décider sur un carnet incomplet | État incomplet signalé | Trader parce que le prix « semble » cohérent |
| MBO | Exécution partielle, agrégation par niveau | Quantités restantes cohérentes, ordre supprimé à zéro | Confondre MBP et MBO |
| Cohérence | Détecte croisement, quantité négative, prix hors tick | Anomalie signalée et quarantaine | Corriger le carnet sans corriger la source |

**Dépannage** : carnet vide → snapshot manquant, mauvaise séquence initiale, côté inversé, prix mal parsé. Gap récurrent → perte multicast, buffer trop petit, filtre incorrect, session désynchronisée. Meilleure limite fausse → niveau supprimé non retiré, mise à jour au mauvais prix ou doublon.

---

## 3.8 Pièges de production

- **Appliquer un incrément après un gap** parce que « les niveaux ont l'air normaux » : c'est la façon la plus sûre de coter sur un carnet faux.
- **Prix en flottants** : arrondis, égalités fausses, agrégations inexactes. Entiers en ticks ou décimaux exacts.
- **Snapshot partiel exposé** : bascule atomique obligatoire, ou les stratégies voient un état intermédiaire.
- **Oublier le statut `INCOMPLET`** : un carnet faux mais silencieux est pire qu'un carnet indisponible.
- **Flux multicast sans métriques de perte** : drops NIC/socket et gaps invisibles jusqu'à l'incident de trading.
- **Mélanger deux sources divergentes** dans le même carnet : deux histoires incohérentes produisent un état qui n'existe nulle part.
- **Conflation non déclarée** : comparer un VWAP confláté à un VWAP d'exécutions fausse le TCA.
- **Ignorer les règles de marché** : bandes de prix, disjoncteurs et halts changent la sémantique du carnet et des ordres ; intègre-les au risque et aux tests.
- **Rester sur un carnet périmé** : l'âge actionnable fait partie de la qualité ; un carnet juste mais vieux n'est pas tradable.

---

## 🧠 Vérifie ta compréhension

**1.** Quelle différence entre snapshot et incrément ? Pourquoi faut-il les deux ?

<details><summary>Voir la réponse</summary>

Le snapshot est une **photo complète** du carnet à une séquence `S_snap` ; l'incrément décrit **un changement** (ajout, modification, suppression, trade) numéroté. Le snapshot donne un point de départ cohérent ; les incréments maintiennent l'état à jour. Sans snapshot initial, un carnet reconstruit uniquement sur des incréments est incomplet ; sans incréments, le snapshot est périmé dès qu'il est reçu.

</details>

**2.** Pourquoi la séquence est-elle aussi importante que le contenu du message ?

<details><summary>Voir la réponse</summary>

Parce qu'un message valide peut être appliqué dans le mauvais ordre, deux fois, ou manquer. La séquence permet de détecter un **gap**, un **doublon**, un **désordre** ou une **séquence qui recule** (reset de session). Sans elle, tu appliques des incréments plausibles mais tu ne sais pas si l'état est complet ; un carnet faux reste silencieux.

</details>

**3.** Quels risques le multicast présente-t-il pour la récupération ?

<details><summary>Voir la réponse</summary>

UDP ne retransmet pas : pertes et gaps ; chemins multiples : désordre ; redondance : doublons ; arrivée tardive : pas d'historique, il faut un snapshot ; fragmentation MTU : un fragment perdu perd tout le datagramme ; buffer socket ou ring NIC trop petit : drops silencieux quand le consommateur est lent. Chaque cas exige détection par séquence et métriques, puis buffer/rejeu/snapshot.

</details>

**4.** Pourquoi faut-il éviter les flottants pour les prix, et que privilégier ?

<details><summary>Voir la réponse</summary>

Un flottant binaire ne représente pas exactement les décimales : deux prix censément égaux peuvent différer, les additions accumulent des arrondis et un niveau peut ne pas être supprimé ou être mal comparé. On utilise des **entiers en ticks** (ou en unité mineure comme les centimes) avec un `tick_size` documenté, ou des décimaux exacts sérialisés en entier/chaîne. L'unité est normalisée à l'ingestion.

</details>

**5.** Que doit faire un consommateur face à un gap non récupérable ?

<details><summary>Voir la réponse</summary>

Marquer le carnet **incomplet/indisponible** avec la raison, bufferiser les messages suivants, cesser de décider sur ce symbole et alerter. Il peut demander un nouveau snapshot, rejouer depuis un journal local, ou basculer sur une source B selon une politique documentée ; il ne reprend que lorsque l'état est reconstruit et validé. Un état explicitement incomplet vaut mieux qu'un état faux.

</details>

**6.** Explique la différence entre MBP (L2) et MBO, et l'effet de la conflation.

<details><summary>Voir la réponse</summary>

En **MBP/L2**, le carnet agrège les quantités par niveau de prix : compact, suffisant pour le top-of-book et la profondeur, mais incapable de dire combien d'ordres composent un niveau ni leur ordre d'arrivée. En **MBO**, chaque ordre est suivi avec identifiant et priorité : on peut reconstruire la file d'attente et simuler des exécutions, au prix d'un volume bien plus élevé et d'une sensibilité accrue aux gaps. La **conflation** ne garde que la dernière valeur sur une fenêtre : elle réduit le débit mais masque les états intermédiaires et les trades ; elle doit être déclarée dans le contrat.

</details>

**7.** Pourquoi un carnet croisé (`best_bid >= best_ask`) ou périmé doit-il bloquer la décision ?

<details><summary>Voir la réponse</summary>

Un carnet croisé est incohérent : il peut venir d'un gap, d'un bug d'application, d'une désynchronisation de source ou d'un ordre croisé légitime selon les règles de la venue. Décider dessus produit un ordre à un prix qui n'existe pas ou un arbitrage imaginaire. Un carnet périmé conduit à un ordre sur un prix obsolète, donc du slippage ou un rejet. Dans les deux cas, la bonne réponse est alerte + état dégradé + blocage de la décision, pas une correction silencieuse.

</details>

---

## ✅ Synthèse

- Le market data combine plusieurs **canaux** : snapshots, incréments L2/MBO, trades, statuts, référentiel ; le choix du protocole dépend aussi du contrat de redistribution et du SLA.
- **Snapshot + incréments** : s'abonner d'abord, bufferiser, écarter les séquences ≤ `S_snap`, appliquer à partir de `S_snap + 1`, valider, basculer **atomiquement**.
- **Multicast** : pertes, désordre, doublons, arrivée tardive, fragmentation, drops de buffer ; sans métriques de perte, un flux multicast est ingérable.
- **Gap** : marquer le carnet `INCOMPLET`/`indisponible` avec sa raison ; buffer, snapshot ou replay ; ne jamais appliquer l'événement suivant à l'aveugle.
- **Séquences** : détecter gap, doublon, désordre et recul ; matrice de décision et machine d'état explicites (`OK`, `buffering`, `recovering`, `unavailable`).
- **Conflation / profondeur** : top-of-book, L2 agrégé, MBO ; la conflation doit être déclarée dans le contrat de données.
- **Structures** : prix en **entiers en ticks**, suppression à zéro, `modify` qui ne perd pas la priorité, isolation des consommateurs.
- **Qualité** : ingestion, état, fraîcheur, disponibilité ; SLO mesurables ; âge actionnable par symbole et régime ; quatre timestamps.
- **Arbitrage A/B** : santé, cohérence, hystérésis, hystérésis de retour, journalisation ; ne jamais mélanger deux sources divergentes.
- **TP 3** : `best_bid=10010 best_ask=10050 spread_cents=40`, gap `(7, 7) etat=INCOMPLET` ; le complément MBO détecte `(14, 14)` et le croisement.

> **À retenir :** un carnet est un **état dérivé** d'un flux ordonné. Sans séquence, sans récupération et sans gestion des gaps, il devient une source de décisions fausses. Préfère un état explicitement incomplet à un état silencieusement faux.

> [← Module 2](03-module-2-fix-sbe-itch.md) · [Index](README.md) · [Module 4 →](05-module-4-order-entry-risk.md)
