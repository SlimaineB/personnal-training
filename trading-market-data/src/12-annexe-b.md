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
