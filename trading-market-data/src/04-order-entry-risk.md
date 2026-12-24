# Module 4 — Order entry, gateways et contrôles de risque

> **Objectifs**
>
> - Décrire le cycle d'un ordre et les messages d'envoi, d'amendement et d'annulation.
> - Concevoir une passerelle idempotente, avec des identifiants stables et une réconciliation.
> - Implémenter des contrôles pré-trade : quantité, notionnel, position, débit, prix et kill switch.
> - Réaliser le TP 4 : appliquer une chaîne de contrôles et expliquer chaque rejet.

**Durée** : 4 h 30 · **Prérequis** : modules 1 à 3 · **TP associé** : TP 4.

## 4.0 Comprendre les concepts

Une **passerelle d'ordres** traduit une intention interne en message venue (FIX, OUCH, API propriétaire), gère la session, les séquences, les accusés et les rejets, puis met à jour l'état de l'ordre. Elle doit être **idempotente** : un retry ne doit pas créer un deuxième ordre. Pour cela, un identifiant client unique (`ClOrdID`) est associé à une intention, et la passerelle conserve la correspondance avec l'identifiant venue (`OrderID`).

Les **types d'ordres** varient : marché, limite, stop, iceberg, pegged, post-only, IOC/FOK. Chaque type a une sémantique de prix et de quantité, et des règles de rejet. Un ordre « market » sans protection peut traverser le carnet et créer une perte massive ; un ordre limite mal arrondi peut être rejeté ou mal classé. Les règles de tick size, de lot size et de prix limite sont spécifiques à la venue.

Les **contrôles pré-trade** s'exécutent avant l'envoi : quantité maximale, notionnel maximal, position projetée, exposition par symbole, débit d'ordres, prix aberrant, instrument autorisé, session ouverte, compte autorisé, et kill switch. Ils doivent être **déterministes**, **journalisés** et **testés**. Un contrôle qui échoue doit rejeter avec un motif clair, pas envoyer l'ordre « pour voir ».

## 4.1 Cycle de vie, idempotence et réconciliation

Le **kill switch** peut être global, par stratégie, par symbole ou par venue. Il doit pouvoir annuler les ordres ouverts et bloquer les nouveaux, même si le composant de décision est défaillant. Testez-le régulièrement, y compris le chemin de secours et la reprise. Un kill switch non testé est une fausse sécurité.

La **réconciliation** compare l'état interne, les accusés venue, les exécutions et les positions. Les écarts doivent être détectés, expliqués et corrigés. Un ordre inconnu ou une exécution non rapprochée est un incident, pas un détail comptable. Conservez les messages bruts et les décisions de contrôle pour l'audit.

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
