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
