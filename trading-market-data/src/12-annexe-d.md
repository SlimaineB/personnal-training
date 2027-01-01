# Annexe D : Aide-mémoire messages et commandes

<!-- ESSENTIEL:DEBUT -->
## En bref

Le séparateur réel est SOH (`\x01`). Le `BodyLength` et le checksum doivent être calculés sur les bonnes portions et vérifiés avant usage. import math

## Parcours du chapitre

- D.1 Champs FIX fréquents
- D.2 Squelette de message FIX
- D.3 Commandes d'exploitation
- D.4 Calculs Python utiles
- D.5 Contrôles avant envoi
- D.6 Schéma de tick minimal
- D.7 Types de messages FIX et valeurs fréquentes
- D.8 Correspondance fonctionnelle ITCH / OUCH
- D.9 Commandes de diagnostic complémentaires
- D.10 Snippets Python de contrôle
- D.11 Aide-mémoire de calculs et de contrôles
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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
<!-- DETAIL:FIN -->
