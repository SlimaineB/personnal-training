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
