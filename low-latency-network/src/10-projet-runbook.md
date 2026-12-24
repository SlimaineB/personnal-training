# Module 10 — Projet réel et runbook

> **Objectifs**
>
> - Assembler les briques du cours dans une conception complète et justifiée.
> - Produire un runbook exploitable : démarrage, supervision, incident, basculement, rollback.
> - Définir les preuves d'acceptation et les critères de mise en production.
> - Réaliser l'atelier final : valider un dossier de conception et un runbook.

**Durée** : 5 h · **Prérequis** : modules 1 à 9 · **Atelier associé** : projet final.

## 10.0 Comprendre les concepts

Un projet de réseau à faible latence ne se termine pas avec un benchmark. Il se termine avec un **système exploitable** : une architecture documentée, des métriques, des alertes, des procédures de basculement, un plan de capacité, une revue de sécurité et une preuve de rollback. Le runbook est le contrat opérationnel : il doit permettre à une personne de garde de comprendre l'état du système, de diagnostiquer un incident et de revenir à un état sain sans improviser.

Le **dossier de conception** décrit le chemin critique, les flux, les composants, les budgets, les dépendances, les modes de défaillance et les choix. Il inclut un schéma de topologie, les adresses/ports, les VLAN, les sessions, les horloges, les files, les cœurs, la NUMA, les limites et les procédures. Il doit être versionné avec le code et mis à jour à chaque changement.

Le **runbook** contient au minimum : prérequis et vérifications avant démarrage, ordre de démarrage, vérifications de santé, métriques et seuils, diagnostic par symptôme, procédure de basculement, procédure de rollback, contacts et escalade, et un journal des changements. Les commandes doivent être copiables et testées ; les chemins et noms d'interface doivent être paramétrés, pas codés en dur dans la tête de l'opérateur.

Les **preuves d'acceptation** sont mesurables : p99 sous budget à la charge cible, zéro drop sur une durée définie, offset PTP sous seuil, basculement réussi avec perte de session bornée, capture/diagnostic fonctionnel, revue de sécurité sans constat bloquant, et test de rollback réussi. Un projet sans preuve de rollback n'est pas prêt pour la production.

## 10.1 Structure du projet final

Le projet demandé consiste à concevoir une **passerelle de market data et d'ordres** à faible latence, avec :

1. **Topologie** : deux NIC, deux switches, deux sources de temps, cœurs isolés, NUMA cohérente, réseau de management séparé.
2. **Chemin d'entrée** : multicast ou TCP, queues RSS, IRQ dédiées, timestamping matériel, gestion des gaps et snapshot.
3. **Traitement** : parsing borné, order book, filtres, risk checks, pas d'allocation dans le chemin chaud.
4. **Chemin de sortie** : session FIX/TCP, `TCP_NODELAY`, pacing, buffers dimensionnés, acquittement et journal.
5. **Exploitation** : métriques, alertes, captures déclenchées, runbook, basculement et rollback.
6. **Sécurité** : moindre privilège, secrets, mTLS ou réseau dédié, audit, kill switch testé.
7. **Validation** : benchmark en charge ouverte, test de saturation, test de basculement, test de reprise.

Livrables : schéma, tableau des flux et budgets, configuration versionnée, runbook, résultats de benchmark, rapport d'incident simulé, et liste des risques résiduels.

## 10.2 Atelier — Valider un dossier et un runbook

**Objectif** : vérifier les preuves minimales et rendre un verdict de mise en production.

```python
from __future__ import annotations


evidence = {
    "p99_us": 210,
    "budget_us": 250,
    "drop_rate": 0.0,
    "ptp_offset_us": 8,
    "ptp_threshold_us": 50,
    "failover_tested": True,
    "rollback_tested": True,
    "security_blocking_findings": 0,
    "runbook_complete": True,
    "capacity_margin_pct": 25,
}
checks = {
    "latence": evidence["p99_us"] <= evidence["budget_us"],
    "drops": evidence["drop_rate"] == 0,
    "horloge": evidence["ptp_offset_us"] <= evidence["ptp_threshold_us"],
    "basculement": evidence["failover_tested"],
    "rollback": evidence["rollback_tested"],
    "securite": evidence["security_blocking_findings"] == 0,
    "runbook": evidence["runbook_complete"],
    "marge": evidence["capacity_margin_pct"] >= 20,
}
for name, ok in checks.items():
    print(f"{name}={'OK' if ok else 'KO'}")
print(f"verdict={'PRET' if all(checks.values()) else 'NON PRET'}")
```

**Travail demandé** :

1. Pourquoi un p99 sous budget ne suffit-il pas à valider la mise en production ? Citez trois preuves supplémentaires.
2. Rédigez la procédure de basculement : détection, décision, action, vérification, retour arrière.
3. Un incident provoque une hausse du p99 mais aucun drop. Quelles hypothèses et quelles mesures ?
4. Le rollback échoue en préproduction. Que faites-vous avant la mise en production ?
5. Proposez trois alertes qui détectent un début de dégradation avant que le p99 ne dépasse le budget.

**Résultat attendu** : huit `OK` et `verdict=PRET` pour le jeu de preuves fourni. En réalité, le verdict doit être accompagné d'une revue humaine et d'un plan de communication.

### Dépannage

- **Runbook incomplet** : simulez un incident avec une personne qui ne connaît pas le projet ; notez chaque blocage.
- **Basculement non concluant** : vérifiez les timeouts, l'état des sessions, le hash de bonding et la convergence du réseau.
- **Métriques absentes** : ajoutez-les avant la production ; une preuve non mesurée n'existe pas.

## 10.3 Quiz

1. Quels éléments sont indispensables dans un runbook ?
2. Pourquoi le rollback doit-il être testé avant la production ?
3. Quelles preuves d'acceptation sont mesurables ?
4. Comment documenter les risques résiduels ?
5. Que faire si une preuve est manquante mais la pression de mise en production est forte ?

> **À retenir**
> Un système faible latence est **conçu, mesuré, exploité et réversible**. Le dossier de conception, le runbook, les preuves d'acceptation et le rollback font partie du livrable, pas de la décoration.
