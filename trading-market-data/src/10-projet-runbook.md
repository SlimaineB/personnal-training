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
