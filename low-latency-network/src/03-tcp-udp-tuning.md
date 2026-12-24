# Module 3 — TCP/UDP et tuning socket

> **Objectifs**
>
> - Comprendre les coûts du stack TCP/UDP et les options qui influencent la latence.
> - Dimensionner les buffers avec le produit bande passante × délai (BDP) et éviter les pièges de l'autotuning.
> - Utiliser `TCP_NODELAY`, `SO_BUSY_POLL`, l'horodatage, le pacing et le zerocopy à bon escient.
> - Réaliser le TP 3 : calculer le BDP et les buffers recommandés pour plusieurs chemins.

**Durée** : 4 h · **Prérequis** : modules 1 et 2, TCP/IP · **TP associé** : TP 3.

## 3.0 Comprendre les concepts

TCP garantit l'ordre et la fiabilité au prix de l'acquittement, de la retransmission, de la fenêtre et de la congestion. Pour un flux d'ordres, une retransmission peut coûter des millisecondes ; pour un flux de market data, une perte non détectée est pire qu'une perte détectée. UDP supprime la connexion et les acquittements, mais laisse à l'application la gestion des séquences, de la perte, de la duplication et de la sécurité. Le choix dépend du contrat : un ordre doit souvent être fiable et idempotent ; un flux de prix peut préférer l'UDP multicast avec récupération de gap.

Le **BDP** (*Bandwidth-Delay Product*) est la quantité de données « en vol » pour remplir un lien : `BDP = bande passante × RTT`. Sur un lien 10 Gbit/s avec 80 µs de RTT, le BDP est de 100 000 octets. Un buffer trop petit limite le débit ; un buffer trop grand ajoute de la latence de queue et masque la congestion. Le buffer socket n'est qu'une partie du chemin : rings NIC, `net.core.rmem_max`, `tcp_rmem`, `tcp_wmem` et la fenêtre TCP doivent être cohérents.

`TCP_NODELAY` désactive l'algorithme de Nagle : les petits messages partent immédiatement, au prix d'un plus grand nombre de paquets. Pour un ordre ou un acquittement, c'est généralement souhaitable ; pour un flux bulk, Nagle peut améliorer l'efficacité. `TCP_QUICKACK` réduit l'attente d'acquittement, mais son effet est transitoire. `TCP_USER_TIMEOUT` borne le temps avant abandon d'une connexion bloquée ; `SO_KEEPALIVE` détecte une connexion morte mais avec des délais longs.

Les options de **busy polling** (`SO_BUSY_POLL`) font attendre le kernel en polling sur le socket pendant un temps borné, ce qui réduit la latence de réveil au prix du CPU. Le **pacing** (`SO_TXTIME`, `tc`) espace les paquets pour éviter les rafales et la pression sur les files du switch. Le **zerocopy** (`MSG_ZEROCOPY`, `sendfile`, `splice`) évite certaines copies user/kernel, mais complique la gestion des buffers et n'est pas toujours plus rapide pour de petits messages.

L'**horodatage** (`SO_TIMESTAMPING`) permet de dater les paquets au plus près de la NIC (hardware) ou du kernel (software). Sans horodatage matériel, la mesure de latence inclut le réveil, l'ordonnanceur et les copies ; elle ne permet pas de distinguer le réseau de l'application. Activez-le sur les flux critiques et vérifiez que la NIC et le pilote le supportent.

**GRO/GSO/TSO** agrègent des segments pour réduire le coût par paquet ; ils peuvent ajouter de la latence et fausser la visibilité des petits messages. Sur un chemin de trading, mesurez avec et sans, et désactivez sélectivement si le profil de trafic est composé de petits messages. **Jumbo frames** réduisent le nombre de paquets mais exigent un MTU de bout en bout ; un MTU mal aligné provoque des fragmentations ou des drops silencieux.

## 3.1 Options et pièges

| Option | Effet | Coût / risque |
|---|---|---|
| `TCP_NODELAY` | Envoi immédiat des petits messages | Plus de paquets, moins d'agrégation |
| `SO_RCVBUF` / `SO_SNDBUF` | Taille des buffers socket | Latence de queue si trop grand |
| `SO_BUSY_POLL` | Polling kernel borné | CPU, consommation, configuration |
| `SO_TIMESTAMPING` | Timestamps kernel/NIC | Support matériel, complexité |
| `TCP_USER_TIMEOUT` | Abandon plus rapide d'une connexion | Peut couper une connexion lente mais valide |
| `MSG_ZEROCOPY` | Réduit les copies d'émission | Gestion des buffers, gains variables |
| `SO_REUSEPORT` | Plusieurs sockets sur le même port | Répartition, sécurité, ordre |

Ne réglez pas `net.ipv4.tcp_low_latency` ou des paramètres obscurs sans mesure : beaucoup sont obsolètes ou ont des effets de bord. Préférez les options par socket pour les flux critiques et gardez les réglages globaux documentés. Testez chaque changement avec un profil de charge réaliste, pas avec un `ping`.

## 3.2 TP 3 — Dimensionner le BDP et les buffers

**Objectif** : calculer le BDP, le buffer socket recommandé et le nombre de paquets en vol pour deux chemins.

```python
from __future__ import annotations


paths = [
    {"name": "colo", "rtt_us": 80, "bandwidth_gbps": 10.0, "mtu": 1500},
    {"name": "wan", "rtt_us": 25_000, "bandwidth_gbps": 1.0, "mtu": 1500},
]
for path in paths:
    bdp_bytes = int(path["bandwidth_gbps"] * 1_000_000_000 / 8 * path["rtt_us"] / 1_000_000)
    buffer_bytes = bdp_bytes * 2
    packets = (bdp_bytes + path["mtu"] - 1) // path["mtu"]
    print(
        f"{path['name']}: bdp_bytes={bdp_bytes} buffer_bytes={buffer_bytes} "
        f"paquets_en_vol={packets}"
    )
```

**Travail demandé** :

1. Pourquoi un buffer de 2 × BDP est-il un point de départ et pas une règle absolue ? Que se passe-t-il si le buffer est partagé par plusieurs flux ?
2. Calculez le BDP pour un lien 25 Gbit/s avec 40 µs de RTT. Combien de paquets de 1500 octets sont en vol ?
3. Le débit est bon mais le p99 se dégrade après augmentation du buffer. Expliquez et proposez une mesure de queue.
4. Pour un flux d'ordres de 200 octets, quelles options activez-vous ? Justifiez `TCP_NODELAY`, le buffer et l'horodatage.
5. Pourquoi GRO/TSO peut-il fausser une mesure de latence applicative ? Comment le détecter ?

**Résultat attendu** : `colo: bdp_bytes=100000 buffer_bytes=200000 paquets_en_vol=67`, `wan: bdp_bytes=3125000 buffer_bytes=6250000 paquets_en_vol=2084`. Ces valeurs sont des ordres de grandeur ; vérifiez la configuration réelle du kernel et de la NIC.

### Dépannage

- **Débit plafonné malgré un lien rapide** : buffer trop petit, fenêtre TCP, pertes, ou RTT sous-estimé.
- **Latence qui explose après tuning** : buffer trop grand, queue dans le switch ou coalescing.
- **Horodatage absent** : la NIC ou le pilote ne supporte pas le timestamping matériel ; vérifiez `ethtool -T`.

## 3.3 Quiz

1. Pourquoi `TCP_NODELAY` est-il souvent activé pour les ordres ?
2. Qu'est-ce que le BDP, et comment dimensionne-t-il un buffer ?
3. Quel est le compromis du busy polling ?
4. Pourquoi le zerocopy n'est-il pas toujours plus rapide ?
5. Comment vérifier que l'horodatage matériel est réellement utilisé ?

> **À retenir**
> Le tuning socket est un compromis entre **latence, débit, mémoire et CPU**. Partez du BDP et du profil de messages, activez les options par socket, et validez chaque changement avec des mesures de queue et de tail latency.
