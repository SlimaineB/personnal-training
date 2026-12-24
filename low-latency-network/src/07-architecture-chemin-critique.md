# Module 7 — Architecture du chemin critique

> **Objectifs**
>
> - Concevoir une topologie réseau à faible latence : NIC, queues, CPU, NUMA, switches et redondance.
> - Comprendre les compromis entre colocation, cloud, bare metal et virtualisation.
> - Organiser le multicast, le failover, la supervision et les chemins de secours.
> - Réaliser l'atelier : auditer une conception et identifier les points de rupture.

**Durée** : 4 h 30 · **Prérequis** : modules 1 à 6 · **Atelier associé** : conception.

## 7.0 Comprendre les concepts

Une architecture de trading à faible latence se conçoit **de bout en bout**, pas composant par composant. Le chemin critique relie l'exchange, le réseau, la NIC, le kernel/bypass, l'application, la risk gateway, l'ordre de sortie et l'accusé. Chaque ajout (firewall, proxy, load balancer, sidecar, encryption) ajoute des sauts, des files et des points de panne. La question n'est pas « quel est le composant le plus rapide ? » mais « quel est le chemin le plus court et le plus déterministe qui satisfait les exigences de sécurité et de contrôle ? ».

La **colocation** place les serveurs près de l'exchange pour réduire la propagation ; elle impose des contraintes de baie, d'alimentation, de refroidissement, de câblage et d'accès. Le **cloud** offre l'élasticité mais ajoute de la virtualisation, du réseau overlay et une variabilité de performance souvent incompatible avec les budgets les plus stricts. Une architecture hybride est fréquente : recherche/backtest dans le cloud, exécution colocalisée sur bare metal.

Le **multicast** est courant pour le market data : un émetteur, plusieurs abonnés, un arbre de distribution. Il faut gérer l'adhésion (IGMP/PIM), la perte, les gaps de séquence, la récupération (snapshot, replay), le filtrage et la sécurité. Le **unicast** simplifie la sécurité et le contrôle de flux mais multiplie les flux et la charge. Le choix dépend de la venue, du nombre de consommateurs et du besoin de scalabilité.

La **redondance** doit être testée : deux NIC, deux switches, deux liens, deux alimentations, deux chemins de temps. Un basculement non testé est une hypothèse. Définissez le mode (actif/passif, actif/actif, anycast, bonding LACP), le temps de détection, le temps de convergence et le comportement des sessions TCP/FIX pendant le basculement. Un `bonding` mal configuré peut hasher les flux sur un lien saturé ; un `failover` peut perdre les sessions.

La **supervision** doit être sur le chemin ou à côté sans le perturber : compteurs NIC, drops, offsets PTP, latence par segment, profondeur de file, taux de messages, gaps de séquence, état des sessions, erreurs applicatives. Les captures et traces lourdes doivent être déclenchées, pas permanentes.

## 7.1 Modèle de conception

Un modèle simple par flux :

1. **Entrée** : NIC dédiée, queue RSS, IRQ sur un cœur dédié, ring dimensionné, timestamp matériel.
2. **Traitement** : cœur isolé, mémoire NUMA locale, zéro copie si possible, parsing borné, pas d'allocation dans le chemin chaud.
3. **Sortie** : socket/queue dédiée, `TCP_NODELAY`, pacing, buffer dimensionné, horodatage, acquittement.
4. **Contrôle** : risk gateway, limites, kill switch, journal d'audit, métriques.
5. **Secours** : deuxième NIC/switch, chemin de secours, basculement testé, rollback documenté.

Les **points de rupture** typiques : un seul switch, une seule NIC, un seul cœur pour toutes les IRQ, un firewall stateful sur le chemin critique, un DNS ou un annuaire sur le chemin, un collecteur de logs synchrone, un disque partagé lent, ou une dépendance de configuration non versionnée.

## 7.2 Atelier — Auditer une conception

**Objectif** : évaluer une description de plateforme et produire des constats priorisés.

```python
from __future__ import annotations


design = {
    "nic_numa": 0,
    "app_numa": 1,
    "critical_cores": [2, 3],
    "irq_on_critical_cores": True,
    "redundant_nics": 1,
    "redundant_switches": 1,
    "ptp_sources": 1,
    "capture_permanent": True,
    "stateful_firewall_on_path": True,
    "buffer_bytes": 8_000_000,
    "rtt_us": 80,
    "bandwidth_gbps": 10,
}
findings: list[str] = []
if design["nic_numa"] != design["app_numa"]:
    findings.append("NUMA: NIC et application sur des noeuds differents")
if design["irq_on_critical_cores"]:
    findings.append("IRQ: interruption sur un coeur applicatif critique")
if design["redundant_nics"] < 2 or design["redundant_switches"] < 2:
    findings.append("Redondance: NIC ou switch unique")
if design["ptp_sources"] < 2:
    findings.append("Temps: source PTP unique")
if design["capture_permanent"]:
    findings.append("Observabilite: capture permanente couteuse")
if design["stateful_firewall_on_path"]:
    findings.append("Securite: firewall stateful sur le chemin critique")
bdp = int(design["bandwidth_gbps"] * 1e9 / 8 * design["rtt_us"] / 1e6)
if design["buffer_bytes"] > bdp * 4:
    findings.append("Buffer: surdimensionne par rapport au BDP")
print(f"constats={len(findings)} bdp_bytes={bdp}")
for finding in findings:
    print(f"- {finding}")
```

**Travail demandé** :

1. Pourquoi l'application et la NIC doivent-elles être sur la même NUMA ? Que mesure-t-on si ce n'est pas le cas ?
2. Proposez une topologie redondée pour une passerelle d'ordres : NIC, switches, PTP, alimentation, sessions.
3. Un firewall stateful est exigé par la sécurité. Quelles options permettent de le sortir du chemin critique tout en gardant le contrôle ?
4. Comment tester un basculement sans perturber la production ? Décrivez le plan et les métriques.
5. Quelles métriques placeriez-vous sur un dashboard de chemin critique, et à quelle fréquence ?

**Résultat attendu** : `constats=7 bdp_bytes=100000`, puis les sept constats : NUMA, IRQ, redondance, PTP, capture, firewall et buffer. Tous ne sont pas également graves ; priorisez selon le budget de latence et le risque.

### Dépannage

- **Basculement qui perd les sessions** : vérifiez le mode de bonding, le hash, les timeouts TCP et l'état des sessions FIX.
- **Multicast qui ne converge pas** : vérifiez IGMP/PIM, le TTL, les ACL et le rendu de l'arbre.
- **Latence qui varie selon le jour** : charge du switch, PTP, voisinage, ou captures permanentes.

## 7.3 Quiz

1. Pourquoi le chemin le plus court n'est-il pas toujours le meilleur ?
2. Quels sont les risques du multicast pour le market data ?
3. Pourquoi un basculement non testé est-il une fausse redondance ?
4. Quels composants doivent être hors du chemin critique ?
5. Comment concilier sécurité et latence pour un firewall ?

> **À retenir**
> Une architecture faible latence est un **chemin court, déterministe et observable**, avec une redondance testée et des contrôles de sécurité placés intelligemment. Chaque saut doit être justifié par un besoin et mesuré.
