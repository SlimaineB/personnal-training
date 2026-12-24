# Module 3 — Market data, multicast et carnets d'ordres

> **Objectifs**
>
> - Comprendre les flux de market data : snapshots, incréments, trades, statuts et données de référence.
> - Gérer les séquences, les gaps, le désordre et la récupération par snapshot ou replay.
> - Reconstruire un carnet d'ordres à partir d'événements et calculer les meilleures limites.
> - Réaliser le TP 3 : reconstruire un carnet et détecter un gap.

**Durée** : 4 h 30 · **Prérequis** : modules 1 et 2 · **TP associé** : TP 3.

## 3.0 Comprendre les concepts

Le **market data** décrit l'état du marché : meilleures limites (best bid/ask), profondeur, trades, volumes, statuts de session, indices et données de référence. Les venues diffusent souvent un **snapshot** initial puis des **incréments** numérotés. L'abonné doit appliquer les incréments dans l'ordre, détecter les gaps et récupérer un snapshot si nécessaire. Un carnet reconstruit à partir d'un flux incomplet est un carnet faux, même si les messages reçus sont valides.

Le **multicast** permet à un émetteur de servir de nombreux abonnés via un arbre de distribution. Il réduit la charge de l'émetteur mais complique la perte, la sécurité et l'observabilité. Les abonnés doivent gérer l'adhésion (IGMP/PIM), les gaps de séquence, la récupération et parfois l'arbitrage entre plusieurs sources. Le **TCP** simplifie la fiabilité et l'ordre, mais ajoute des sessions et de la latence ; le choix dépend de la venue et du contrat.

Le **carnet d'ordres** contient des niveaux de prix avec des quantités. Les messages peuvent être des ajouts, modifications, suppressions, exécutions ou trades. Les prix doivent être représentés de façon exacte (entiers en ticks ou décimales), pas en flottants approximatifs. Les quantités et les identifiants doivent être validés. Un carnet peut être **conflated** (agrégé) ou **full depth** ; le niveau de détail dépend de l'usage.

## 3.1 Séquences, gaps et récupération

La **latence de market data** inclut la propagation, la réception, le décodage, la mise à jour du carnet et la publication interne. La **fraîcheur** est aussi importante : un message tardif peut être appliqué après une décision et produire un ordre sur un prix obsolète. Ajoutez un timestamp de venue, un timestamp de réception et un timestamp d'application, et comparez-les.

La **récupération** doit être testée : snapshot, replay, redémarrage, reconnexion, doublons, messages hors ordre. Un gap non récupéré doit rendre le carnet **indisponible** plutôt que silencieusement faux. Les consommateurs doivent pouvoir demander un snapshot ou signaler un état dégradé.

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
