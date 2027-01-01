# Annexe B : Checklists et modèles

<!-- ESSENTIEL:DEBUT -->
## En bref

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
- [ ] Conformité : journaux, rétention, accès, preuves, reporting. - [ ] Sessions connectées et authentifiées, séquences cohérentes.
- [ ] Market data frais, carnet complet, gaps récupérés.
- [ ] Horloge synchronisée, offset sous seuil.
- [ ] Limites de risque chargées et vérifiées.
- [ ] Kill switch testé et accessible.
- [ ] Positions et ordres ouverts réconciliés.
- [ ] Stockage et files disponibles, supervision verte.
- [ ] Fenêtre approuvée, communication et rollback prêts.

## Parcours du chapitre

- B.1 Checklist de conception d'une plateforme
- B.2 Checklist avant ouverture
- B.3 Runbook d'incident « ordre inconnu »
- B.4 Modèle de rapport d'incident
- B.5 Checklist de mise en production
- B.6 Checklist de sécurité avant session
- B.7 Checklist de réconciliation de fin de session
- B.8 Modèle de preuve d'acceptation
- B.9 Modèle de fiche de changement
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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

## B.5 Checklist de mise en production

- [ ] Artefact construit une fois, signé, digest vérifié au déploiement.
- [ ] Configuration versionnée, hash comparé à l'artefact, validation de schéma réussie.
- [ ] Secrets référencés dans le coffre, rotation testée, aucun secret dans les logs ou images.
- [ ] Environnements séparés, venues de test validées, parité de bibliothèques et noyau vérifiée.
- [ ] Tests de charge ouverts avec rafales, gaps, doublons et retards exécutés.
- [ ] Récupération de gap, reconnexion, ordre inconnu et exécution partielle testés.
- [ ] Kill switch testé en conditions nominales et dégradées, annulations autorisées.
- [ ] Réconciliation initiale, contrôles de complétude et sign-off prêts.
- [ ] Supervision, alertes, dashboards, propriétaires et astreinte en place.
- [ ] Runbook testé par une personne autre que l'auteur, commandes paramétrées.
- [ ] Rollback exercé et chronométré avec ordres en vol et données migrées.
- [ ] Fenêtre approuvée, communications prêtes, gel des changements appliqué.

## B.6 Checklist de sécurité avant session

- [ ] Identités nominatives par service, séparées par environnement et par capacité.
- [ ] MFA active pour les opérateurs, sessions d'administration via bastion et enregistrées.
- [ ] Market data sans droit d'envoi d'ordres ni route vers la passerelle d'ordres.
- [ ] Risk et kill switch indépendants, protégés, état visible et journalisé.
- [ ] Accès d'urgence scellé, alertant, temporaire et révocable.
- [ ] Certificats et clés valides, dates d'expiration surveillées, double secret prêt.
- [ ] Journaux d'audit actifs, protégés en intégrité, rétention conforme, accès journalisés.
- [ ] Alertes de sécurité actives : auth, coffre, configuration, ordres hors périmètre, export.
- [ ] Artefacts déployés issus du build signé, pas de binaire ou script non tracé.

## B.7 Checklist de réconciliation de fin de session

- [ ] Plus aucun nouvel ordre envoyé ; ordres ouverts listés et traités selon la politique.
- [ ] Accusés et exécutions attendus reçus ou déclarés manquants et investigués.
- [ ] Ensemble des `ClOrdID` locaux comparé à l'ensemble des ordres de la venue (pas seulement les totaux).
- [ ] Quantités, prix, frais, soldes et positions comparés par compte et par instrument.
- [ ] Chaque écart expliqué, corrigé ou accepté avec justification et propriétaire.
- [ ] Journaux, messages bruts, configuration et versions archivés avec hash.
- [ ] Rapport de réconciliation signé par le responsable autorisé.
- [ ] Actions issues des écarts créées avec échéance et test de non-régression.

## B.8 Modèle de preuve d'acceptation

```text
Identifiant de preuve :
Exigence / critère :
Environnement et topologie :
Artefact (digest, version) :
Configuration (hash, version) :
Jeu de données (source, version, taille) :
Protocole et charge (ouvert/fermé, rafales) :
Résultat mesuré (médiane, p99, p99.9, n, fenêtre) :
Critère et tolérance :
Verdict (OK/KO) et justification :
Emplacement des données brutes et de l'analyse :
Date, auteur, relecteur :
```

## B.9 Modèle de fiche de changement

```text
Identifiant :
Type (standard / normal / urgent) :
Objectif et périmètre :
Risque et impact (trading, risk, données, sécurité) :
Fenêtre proposée et gel applicable :
Artefact et configuration cibles :
Vérifications avant (checks, hash, secrets) :
Plan de test et critères de succès :
Plan de rollback (artefact, config, données, sessions) :
Communication (destinataires, canal, heure) :
Approbateurs :
Résultat observé et preuves :
Suivi des actions :
```
<!-- DETAIL:FIN -->
