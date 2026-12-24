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

Un système de trading relie des **venues** (bourses, dark pools, brokers), des **participants** (market makers, hedge funds, prop trading), des **fournisseurs de market data**, des **passerelles d'ordres** et des **systèmes de risque et de conformité**. Les flux sont asymétriques : le market data est souvent diffusé en multicast à de nombreux abonnés, tandis que les ordres sont des sessions point à point, authentifiées et séquencées. Chaque venue a ses horaires, ses règles, ses types d'ordres, ses frais et ses messages.

Le **cycle de vie d'un ordre** comprend : décision, contrôles pré-trade, envoi, accusé de réception, exécutions partielles, amendements, annulation, rejet, expiration et réconciliation. Chaque transition doit être traçable : identifiant client, identifiant venue, horodatage, état, quantité, prix, motif de rejet. Un ordre sans identifiant stable est impossible à réconcilier après une reconnexion.

Le **market data** comprend des snapshots et des incréments : meilleures limites, profondeur, trades, statuts de session, indices, données de référence. Les messages sont souvent numérotés par séquence ; un gap doit être détecté et récupéré par snapshot ou replay. La **fraîcheur** compte : un prix vieux de 500 ms peut être inutilisable même s'il est techniquement valide.

La **latence** d'un système de trading se décompose en : propagation réseau, ingestion, décodage, mise à jour du carnet, décision, contrôles de risque, sérialisation, envoi, attente de l'accusé et exécution. Le **tick-to-trade** mesure le temps entre la réception d'un tick et l'envoi de l'ordre ; il ne inclut pas la latence de l'exchange ni l'exécution. Le **round-trip** inclut l'aller-retour vers la venue. Ces métriques doivent être définies précisément et mesurées avec des horloges cohérentes.

La **colocation** réduit la propagation ; le **cloud** apporte l'élasticité mais ajoute de la virtualisation et de la variabilité. Les architectures hybrides sont courantes : recherche et backtest dans le cloud, exécution colocalisée. Le choix dépend du budget de latence, des exigences de conformité, du coût et de la capacité de l'équipe.

## 1.1 Modèle de capacité

Pour dimensionner, estimez par venue : nombre de symboles, taux de mises à jour, taille moyenne des messages, taille des pics, durée de la session, rétention. Le débit en octets/s est `messages/s × octets/message`. Le stockage quotidien est `débit × durée de session`, auquel il faut ajouter les réplicas, les index, les snapshots et la compression. Un facteur de pic de 3 à 10 est fréquent ; ne dimensionnez pas sur la moyenne.

Le **budget de latence** doit être décomposé et versionné. Exemple : 100 µs de réseau, 20 µs d'ingestion, 10 µs de décodage, 15 µs de carnet, 20 µs de décision, 10 µs de risk, 15 µs de sortie, 10 µs de marge, soit 200 µs. Ce budget sert à arbitrer un composant, pas à promettre une latence commerciale.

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

**FIX** est un protocole texte standardisé pour les sessions d'ordres et d'exécution. Chaque message est une suite de champs `tag=valeur` séparés par SOH (ou `|` dans les exemples), avec un en-tête (`8` BeginString, `9` BodyLength, `35` MsgType), un corps et une queue (`10` CheckSum). Les tags portent la sémantique : `11` ClOrdID, `55` Symbol, `54` Side, `38` OrderQty, `40` OrdType, `44` Price, `150` ExecType, `39` OrdStatus. Un message mal formé, un checksum faux ou une séquence inattendue doit être rejeté et tracé.

Une **session FIX** gère l'ouverture (`Logon`), les heartbeats (`0`), les test requests (`1`), les resets de séquence (`4`) et la déconnexion (`5`). Les numéros de séquence entrants et sortants doivent être strictement contrôlés ; un gap déclenche une demande de resend ou une reconnexion selon la politique. Les heartbeats détectent une connexion morte, mais un heartbeat trop agressif consomme du réseau et du CPU. Les `PossDupFlag` et `OrigSendingTime` permettent de gérer les rejeux.

**FIXT** ajoute des extensions et des profils pour des marchés spécifiques. **SBE** (*Simple Binary Encoding*) encode les messages en binaire avec un schéma versionné : champs à offset fixe, longueurs, enums et blocs répétitifs. Il réduit la taille et le coût de parsing, mais impose une gestion stricte du schéma, de l'endianness et des versions. Un décalage de schéma peut produire des valeurs absurdes sans erreur explicite.

**ITCH** est un protocole de market data souvent binaire, avec des messages d'ajout, modification, annulation, exécution et statut. **OUCH** est un protocole d'ordre binaire. Les deux utilisent des identifiants et des séquences ; la perte d'un message doit être détectée et corrigée par snapshot ou replay. Les messages de marché sont généralement diffusés en multicast, tandis que les ordres passent par des sessions dédiées.

Le choix d'encodage dépend du contrat et du profil : FIX est lisible, interopérable et riche, mais plus coûteux à parser ; SBE/ITCH/OUCH sont compacts et rapides, mais moins lisibles et plus sensibles au schéma. Beaucoup de plateformes utilisent FIX pour le contrôle et le post-trade, et un binaire pour le chemin critique.

## 2.1 Sécurité et contrôle des messages

Ne faites jamais confiance à un message externe : validez la longueur, les champs obligatoires, les types, les enums, les plages de prix et de quantité, et la cohérence des identifiants. Rejetez les messages trop grands, les tags inconnus critiques, les séquences dupliquées et les timestamps aberrants. Journalisez le message brut (ou une empreinte) et la décision de validation, avec une rétention conforme.

Une session FIX doit être authentifiée et, si le réseau n'est pas dédié, chiffrée. Les credentials ne doivent pas être dans le code ou les logs. Un **kill switch** doit pouvoir annuler les ordres ouverts et bloquer les nouveaux envois, indépendamment du composant défaillant.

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

# Module 5 — Stockage et traitement des ticks

> **Objectifs**
>
> - Concevoir un schéma de tick data stable, versionné et rejouable.
> - Choisir un format et un partitionnement adaptés au volume, à la latence et aux requêtes.
> - Comprendre les garanties de Kafka, du batch et du streaming, et les pièges de la réconciliation.
> - Réaliser le TP 5 : écrire des ticks en Parquet, les relire et calculer un VWAP.

**Durée** : 4 h 30 · **Prérequis** : modules 1 à 4, pandas/Parquet · **TP associé** : TP 5.

## 5.0 Comprendre les concepts

Un **tick** est un événement de marché horodaté : trade, mise à jour de carnet, statut, référence. Un schéma minimal contient : venue, symbole, type d'événement, timestamp de venue, timestamp de réception, séquence, prix, quantité, side, identifiant d'événement et version de schéma. Les timestamps doivent avoir une timezone explicite (UTC) et une unité documentée (nanosecondes, microsecondes ou millisecondes). Un tick sans séquence ni source est difficile à dédupliquer et à rejouer.

**Parquet** est un format colonnaire compressé, adapté au stockage analytique et au rejeu. Il préserve un schéma, supporte les types nullable et se partitionne par date, venue ou symbole. Le partitionnement améliore les requêtes mais multiplie les petits fichiers ; évitez les partitions trop fines. La compression (zstd, snappy) réduit le coût de stockage mais ajoute du CPU au moment de l'écriture/lecture. Un fichier Parquet doit être **immutable** et versionné ; les mises à jour se font par nouveaux fichiers ou tables transactionnelles.

**Kafka** est un journal distribué adapté au streaming et au replay. Les garanties dépendent de la configuration : `acks`, réplication, idempotence du producteur, transactions, et sémantique de consommation. « Exactly-once » n'est pas magique : il faut un identifiant d'événement, une déduplication et une gestion des offsets. Un consommateur qui commit avant de traiter peut perdre des données ; un consommateur qui traite avant de commit peut dupliquer. Choisissez explicitement at-least-once ou exactly-once et testez les pannes.

## 5.1 Schéma, qualité et rejeu

La **qualité** des données est un contrôle de premier ordre : séquences, doublons, prix nuls, quantités négatives, timestamps dans le futur, gaps, incohérences de symbole. Un pipeline qui stocke tout sans validation stocke aussi les erreurs. Ajoutez des métriques de qualité et un quarantine pour les événements rejetés.

Le **VWAP** (*Volume-Weighted Average Price*) est la moyenne des prix pondérée par les quantités : `Σ(prix × quantité) / Σ(quantité)`. Il sert de référence d'exécution, mais il dépend de la fenêtre, de la source et du type d'événement. Documentez la définition et les filtres.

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

La **latence tick-to-trade** est le temps entre la réception d'un tick de marché et l'envoi de l'ordre. Elle se décompose en : réception, décodage, mise à jour du carnet, décision, contrôles de risque, sérialisation et envoi. Le **round-trip** ajoute l'aller-retour vers la venue et l'accusé. Le **tick-to-ack** inclut l'attente de l'accusé. Ces métriques ne sont pas interchangeables : un tick-to-trade de 50 µs avec un round-trip de 2 ms ne signifie pas que l'ordre est exécuté en 50 µs.

Les **horloges** doivent être cohérentes. Utilisez PTP/NTP, un timestamp matériel à la réception et un timestamp applicatif au moment de la décision. Si les timestamps viennent de machines différentes, convertissez-les ou mesurez des segments séparés. Un timestamp de venue et un timestamp local ne sont pas dans le même domaine ; leur différence inclut l'offset d'horloge, pas seulement la latence.

La **mesure** doit inclure les files et les attentes. Un générateur qui attend la réponse avant d'envoyer la suivante sous-estime la latence (charge fermée). Le **coordinated omission** se produit quand les événements qui auraient dû être émis pendant une pause ne sont pas comptés. Utilisez des timestamps d'émission planifiés, une charge ouverte et des histogrammes.

Le **warm-up** (caches, JIT, connexions, carnets) doit être séparé de la mesure. Les premiers messages sont souvent plus lents ; les inclure dans le p99 peut être trompeur, mais les ignorer peut masquer un problème de démarrage. Mesurez les deux : démarrage et régime stable. Définissez la fenêtre, le percentile, la charge et la topologie.

## 6.1 Définir les métriques et les SLO

Les **SLO** de latence doivent être liés à une décision métier : par exemple, 99 % des ticks traités en moins de 100 µs à la charge de référence, avec un taux d'erreur et une fraîcheur maximale. Une alerte sur le p99 sans contexte de charge produit du bruit. Ajoutez la profondeur de file, les drops, l'offset d'horloge et le taux de messages.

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

Le déploiement d'un système de trading est un changement à risque : il peut envoyer des ordres, perdre des données ou bloquer une stratégie. Les environnements doivent être séparés : développement, intégration, recette, production, avec des venues de test ou des sessions simulées. Une configuration validée en recette ne doit pas être modifiée à la main en production sans trace.

La **configuration** doit être versionnée, typée et validée au démarrage : venues, sessions, symboles, limites, timeouts, tailles de files, chemins, secrets. Les valeurs sensibles ne doivent pas être dans le dépôt ni dans les images. Utilisez un coffre ou un gestionnaire de secrets, avec rotation et contrôle d'accès. Un fichier de configuration non versionné est une source d'incident et un problème d'audit.

## 7.1 Changement, vérifications et rollback

Le **déploiement** doit être reproductible : binaire signé, image ou artefact immuable, dépendances épinglées, migrations de schéma compatibles, et procédure de rollback. Les changements de protocole ou de schéma doivent être déployés de façon compatible (expand/contract) pour éviter qu'un ancien composant lise mal un nouveau message.

Les **vérifications de démarrage** incluent : connectivité aux venues, authentification, séquences, horloge, carnets, limites de risque, kill switch, files, stockage, métriques et logs. Un feu vert automatique ne remplace pas une vérification humaine pour les changements majeurs. Définissez des critères d'ouverture et de fermeture explicites.

La **supervision** doit couvrir les flux, la latence, les gaps, les rejets, les positions, les ordres ouverts, les erreurs de session, la capacité et la sécurité. Les alertes doivent être actionnables et liées à un runbook. Une alerte sans propriétaire est du bruit.

Le **rollback** doit être testé : version précédente, configuration précédente, schéma compatible, données rejouables, sessions réconciliées. Un rollback qui perd des ordres ou des exécutions n'est pas un rollback.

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

Les défaillances d'une plateforme de trading sont rarement isolées : une session tombe, un flux de market data saute, une position diverge, un ordre reste inconnu, un composant de risque devient indisponible. La **résilience** consiste à détecter, contenir et récupérer sans créer de risque supplémentaire. Un redémarrage automatique qui renvoie des ordres non réconciliés peut aggraver l'incident.

Les **modes de défaillance** fréquents : perte de connexion venue, gap de market data, ordre en timeout, accusé perdu, exécution partielle, position incohérente, saturation de file, panne d'horloge, indisponibilité du risk, erreur de configuration, défaillance du stockage. Chaque mode doit avoir un détecteur, un seuil, une action automatique bornée et une action humaine.

La **reconnexion** doit gérer les séquences, les messages manqués, les ordres ouverts et les exécutions. Ne renvoyez pas aveuglément un ordre dont l'accusé est inconnu : utilisez l'identifiant client, interrogez la venue ou attendez la réconciliation. Un **kill switch** peut être nécessaire pour arrêter les nouveaux ordres pendant l'investigation.

La **réconciliation** compare positions, ordres, exécutions, soldes et journaux. Les écarts doivent être expliqués et corrigés avec une trace. Un écart non résolu est un risque financier et réglementaire. Conservez les messages bruts, les décisions de contrôle, les horodatages et les versions de configuration.

La **conformité** varie selon la juridiction et l'activité : journal des ordres, meilleure exécution, rétention, reporting, contrôle des accès, séparation des duties, gestion des incidents, horodatage. Les preuves doivent être **complètes, horodatées, intégres et accessibles** aux personnes autorisées. Un log qui peut être modifié sans trace n'est pas une preuve fiable.

## 8.1 Réconciliation, preuves et incident

L'**incident** doit avoir un commandant, un canal, une chronologie, des décisions et une communication. Séparez la mitigation de la cause racine. Après l'incident, produisez un post-mortem sans blâme, avec actions, propriétaires et échéances.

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

Une plateforme de trading est une cible de choix : un ordre non autorisé peut coûter cher, une fuite de stratégie peut détruire un avantage, une indisponibilité peut bloquer une position. Le modèle de menace inclut l'attaquant externe, l'insider, le fournisseur compromis, la dépendance logicielle, l'erreur de configuration, le vol de credentials et le déni de service. Chaque actif (ordres, positions, market data, secrets, code) a une valeur et chaque accès doit être justifié.

Les **sessions** doivent être authentifiées, autorisées et, si le réseau n'est pas physiquement dédié, chiffrées. Utilisez des identités par session, des secrets dans un coffre, une rotation, et une séparation des rôles. Ne partagez pas un compte entre stratégies ou environnements. Un message d'ordre doit être validé et signé si le protocole le permet ; l'**injection** d'un ordre ou d'un champ malformé doit être rejetée avant d'atteindre la venue.

Le **moindre privilège** s'applique aux humains et aux services : un service de market data n'a pas besoin d'envoyer des ordres ; un opérateur de supervision n'a pas besoin de modifier les limites de risque. Les accès d'urgence doivent être tracés et révoqués après usage. Les **secrets** ne doivent pas apparaître dans les logs, les images, les variables d'environnement lisibles ou le code.

La **chaîne de build** est une cible : dépendances, images, binaires, schémas, scripts de déploiement. Épinglez les versions, vérifiez les signatures, scannez les vulnérabilités, construisez de façon reproductible et testez les mises à jour. Un composant non patché sur le chemin des ordres est un risque majeur.

Le **kill switch** et les contrôles de risque sont des actifs de sécurité : ils doivent être indépendants du chemin de décision, testés, protégés contre l'usage non autorisé et capables de fonctionner en mode dégradé. Un attaquant qui peut désactiver le risk avant d'envoyer des ordres contourne toute la sécurité.

## 9.1 Détection, réponse et preuves

La **détection** doit couvrir les connexions anormales, les changements de configuration, les pics d'ordres, les rejets, les erreurs d'authentification, les accès aux secrets et les exports de données. Les logs doivent être protégés en intégrité et conservés selon les obligations.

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

Le projet final relie les flux : ingestion de market data, reconstruction de carnet, décision, contrôles pré-trade, envoi d'ordres, gestion des accusés et exécutions, stockage des ticks, supervision, sécurité et conformité. Le livrable n'est pas seulement du code : c'est un **système exploitable** avec une architecture, des contrats, des preuves et des procédures.

Le **dossier de conception** décrit les venues, les symboles, les sessions, les flux, les schémas de messages, les séquences, les files, les budgets de latence, les limites de risque, les dépendances, les modes de défaillance et les choix. Il inclut un schéma de topologie, les identités, les secrets, les environnements et les procédures de déploiement.

Le **runbook** contient : vérifications avant ouverture, ordre de démarrage, contrôles de santé, diagnostic par symptôme, gestion des gaps, reconnexion, réconciliation, kill switch, basculement, rollback, contacts et escalade. Les commandes et les identifiants de configuration doivent être paramétrés, pas mémorisés.

Les **preuves d'acceptation** sont mesurables : latence tick-to-trade sous budget à la charge cible, taux de gaps récupérés, zéro écart de réconciliation sur la fenêtre de test, contrôles pré-trade testés, kill switch testé, audit complet, sécurité sans constat bloquant, et rollback réussi. Une preuve non mesurée n'existe pas.

## 10.1 Rejeu, preuves et runbook

Le **projet** doit aussi démontrer la **rejouabilité** : à partir des ticks stockés, on doit pouvoir reconstruire un carnet et rejouer une décision dans les mêmes conditions. Sans version de schéma, de configuration et de code, le rejeu n'est pas reproductible.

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

# Annexe E — Corrigés des TP, ateliers et examen

## E.1 TP 1 — Modèle de flux et budget

```text
XNAS: pps=90,000 mbps=57.6 stockage_go_jour=168.48 maj_par_symbole=112.5
XEUR: pps=45,000 mbps=23.0 stockage_go_jour=67.39 maj_par_symbole=150.0
total_pps=135,000 debit_mbps=80.64
budget_us=190 marge_us=10
verdict=OK
```

Le dimensionnement doit inclure un facteur de pic, les réplicas, les index, les snapshots et la compression. Le tick-to-trade n'inclut ni la latence venue, ni l'exécution, ni l'accusé. Pour rejouer une décision, stockez les ticks, les données de référence, la version du code et de la configuration, ainsi que les timestamps de venue et de réception.

## E.2 TP 2 — Message FIX

```text
type=D id=ORD-0001 symbole=AAPL
side=1 qty=100 prix=150.25
checksum=102 valide=True manquants=[]
statut=OK
```

Le checksum dépend du séparateur et de l'encodage ; il doit être calculé sur le message complet jusqu'au champ `10`. Un champ ajouté change la longueur et le checksum. Une séquence inattendue doit déclencher une demande de resend ou une reconnexion selon la politique, avec journalisation des deux côtés. FIX est lisible et interopérable ; SBE est compact mais impose un schéma strict et versionné.

## E.3 TP 3 — Carnet

```text
best_bid=10010 best_ask=10050 spread_cents=40
niveaux_bid=[(10010, 150), (10000, 200)]
niveaux_ask=[(10050, 90)]
gap=(7, 7) etat=INCOMPLET
```

Le gap est détecté avant l'application de l'événement 8 ; le carnet doit être marqué incomplet et ne pas être utilisé pour décider. Une récupération par snapshot ou replay est nécessaire. Les prix doivent être des entiers en ticks ou des décimales exactes, pas des flottants approximatifs.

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

La position projetée inclut l'ordre courant et les ordres ouverts non exécutés. Un retry doit utiliser le même `ClOrdID` et un cache persistant. Le contrôle de prix aberrant compare au meilleur bid/ask et à un seuil de ticks ; le tick size et le lot size sont spécifiques à la venue. Le kill switch doit laisser passer les annulations et la réconciliation.

## E.5 TP 5 — Ticks Parquet

```text
lignes=5 partitions=['date=2026-12-24']
colonnes=['symbol', 'price_cents', 'qty', 'notional_cents', 'date']
AAPL: ticks=3 qty=350 vwap=100.1429
MSFT: ticks=2 qty=30 vwap=200.0667
```

Le VWAP est calculé sur les ticks de trade, pas sur les quotes. Le partitionnement par date limite le nombre de fichiers ; un partitionnement par symbole peut créer des milliers de petits fichiers. Kafka doit choisir explicitement at-least-once ou exactly-once, avec un identifiant d'événement et une déduplication.

## E.6 TP 6 — Latence tick-to-trade

```text
E1: ingestion=12 carnet=13 decision=15 sortie=18 tick_to_trade=58
E2: ingestion=15 carnet=15 decision=15 sortie=20 tick_to_trade=65
E3: ingestion=10 carnet=18 decision=20 sortie=14 tick_to_trade=62
E4: ingestion=30 carnet=30 decision=30 sortie=30 tick_to_trade=120
E5: ingestion=15 carnet=15 decision=20 sortie=20 tick_to_trade=70
ingestion_p50=15 tick_to_trade_p50=65 tick_to_trade_p99=120 tick_to_ack_p99=500
```

Le p99 du tick-to-trade et celui du tick-to-ack ne s'additionnent pas : ce sont des distributions différentes. Le p99 du tick-to-ack inclut l'attente de l'accusé et la latence venue. Une mesure en charge fermée peut sous-estimer la queue ; utilisez une charge ouverte et des timestamps planifiés.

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

Le kill switch bloque les nouveaux ordres mais doit laisser passer les annulations et la réconciliation. Conservez les messages bruts, les IDs, les timestamps, les logs, la configuration et les captures. La réconciliation doit être signée et documentée.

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

1. Sans séquence, impossible de détecter un gap, un doublon ou un désordre ; le carnet peut être faux sans erreur visible. La séquence et la récupération sont indispensables.
2. Un snapshot est une image complète ; un incrément est une mise à jour. Un gap se récupère par snapshot, replay ou resynchronisation, et le carnet est marqué incomplet entre-temps.
3. Un ordre idempotent ne crée pas de doublon si le retry est répété. Sans idempotence, un timeout suivi d'un retry peut envoyer deux ordres identiques.
4. Quantité, notionnel, position projetée, prix/tick, compte/instrument, session, débit, kill switch. Priorité aux limites qui peuvent causer une perte immédiate.
5. Le VWAP dépend de la fenêtre, des filtres (trades/quotes), de la source et de l'unité de prix. Un VWAP sur trades et un VWAP sur quotes divergent.
6. Tick-to-trade = tick → envoi ; tick-to-ack = tick → accusé ; round-trip = aller-retour venue. Ils ne s'additionnent pas car ce sont des distributions et des périmètres différents.
7. Un redémarrage peut renvoyer des ordres non réconciliés, créer des doublons ou aggraver une position incohérente. Il doit être contrôlé et idempotent.
8. Messages bruts, `ClOrdID`, `OrderID`, séquences, timestamps, logs de session, accusés, exécutions, configuration et captures.
9. Le market data ne doit pas pouvoir envoyer d'ordres : séparation des rôles, identités, réseau et permissions. Une compromission de flux ne doit pas devenir une compromission d'ordres.
10. Un rejeu est reproductible avec les ticks, le schéma versionné, la configuration, le code, les données de référence et les horloges documentées.

### Partie 2 — Calculs

**2.1** XA : `60 000 × 90 = 5 400 000` o/s = 43,2 Mbit/s ; XB : `25 000 × 70 = 1 750 000` o/s = 14 Mbit/s. Total : 85 000 msg/s et 57,2 Mbit/s. Stockage moyen : XA `5,4e6 × 23 400 / 1e9 = 126,36 Go` ; XB `1,75e6 × 23 400 / 1e9 = 40,95 Go` ; total 167,31 Go/jour. Avec pic ×4 : 669,24 Go/jour. Avec 3 copies et compression 2,5 : `167,31 × 3 / 2,5 = 200,77 Go/jour` en moyenne, ou `669,24 × 3 / 2,5 = 803,09 Go/jour` si l'on applique le pic. Documentez le choix.

**2.2** Best bid 100,10 ; best ask 100,30 ; spread 0,20. Position projetée `1 000 + 100 = 1 100`, donc acceptable à la limite. Une exécution partielle à 100,30 puis 100,40 porte la position à 1 100 si la quantité totale est 100 ; toute quantité supplémentaire doit être bloquée. Contrôles : notionnel, prix/tick, lot, session, instrument, débit, kill switch, pouvoir d'achat.

**2.3** Latences : `[60, 70, 65, 130, 80]` µs ; moyenne `405/5 = 81` µs. Tri : `[60, 65, 70, 80, 130]` ; p50 = 70 µs (index 2), p99 = 130 µs (index 4). Un timestamp venue supérieur au local peut venir d'un offset d'horloge, d'une unité/timezone erronée, d'un timestamp futur ou d'un domaine différent. Vérifiez PTP/NTP, l'unité, la timezone et le point de capture ; ne traitez pas une latence négative comme réelle.

### Partie 3 — Études de cas

**Cas 1** : causes possibles : perte multicast, buffer, filtre, désynchronisation, switch, redémarrage. Contrôles : séquence, gap, fraîcheur, état du carnet, compteurs NIC/switch. Réponse : marquer le carnet incomplet, bloquer les décisions, demander un snapshot, alerter le risk, envisager le kill switch, communiquer. Corrections : surveillance des gaps, récupération automatique bornée, tests de perte, runbook, preuves.

**Cas 2** : sans idempotence, le retry crée un deuxième ordre. Actions : activer le kill switch pour les nouveaux ordres, conserver les annulations et la réconciliation, identifier les deux ordres, interroger la venue, corriger la position avec validation et trace. Prévention : `ClOrdID` stable, cache persistant, tests de reconnexion, réconciliation automatique, runbook et revue.
