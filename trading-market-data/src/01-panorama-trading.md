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
