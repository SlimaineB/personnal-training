# Parcours de révision : iac-policy

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Comment consolider tout le cours en une lecture active, sans relire chaque page, tout en sachant retrouver la preuve ou le mécanisme précis ?

## 2. L'intuition

Relisez d'abord les dix idées, puis revenez sur les mécanismes et les mesures qui les justifient.

## 3. La construction mentale

1. **Le code exprime l'intention, l'état garde la mémoire.** Un `apply` n'est fiable que si l'état associe correctement les adresses logiques aux objets réels.
2. **Le plan se lit avant d'être appliqué.** Symboles, remplacements forcés, valeurs inconnues et dépendances comptent plus que le résumé « 3 to add ».
3. **La dérive se détecte et se réconcilie, elle ne se cache pas.** Un plan périodique en lecture seule, un ticket et un retour par le code ou par une restauration contrôlée.
4. **L'état et le plan sont des secrets.** Backend chiffré, verrouillé, versionné, accès minimal, sauvegarde testée ; `sensitive = true` masque l'affichage mais ne chiffre rien.
5. **Les environnements se séparent par comptes, backends, rôles et approbations.** Un workspace partage le backend et n'est pas une frontière de sécurité.
6. **Les modules ont une interface étroite, des tests et des versions immuables.** Pas de configuration de fournisseur dans l'enfant, pas de `ref=main` en production, pas de renommage sans `moved`.
7. **OIDC remplace les clés longue durée.** Rôles plan, apply et dérive séparés, sujets étroits, `id-token: write` limité au job concerné, aucune identité privilégiée sur une PR non fiable.
8. **L'approbation porte sur un hash de plan, pas sur une branche.** Le plan est analysé par les politiques avant approbation, puis appliqué exactement, sans replanification.
9. **Une politique est du code testé, observable et gouverné.** `default allow := false`, messages actionnables, cas positifs et négatifs, déploiement progressif `dryrun`/`Audit`/`Warn` vers `Deny`, exceptions datées et compensées.
10. **Kyverno 1.20+ et Gatekeeper ne se devinent pas.** Gatekeeper valide et audite avec Rego ; Kyverno valide, mute, génère et vérifie les images avec CEL. Vérifiez les types actifs, la couverture, `failurePolicy`, les rapports et les limites avant de partir en production.

Ces dix points tiennent en une page, mais chacun se démontre par une preuve : journal de plan, hash d'approbation, rapport de politique, test de restauration, runbook répété et tableau de bord. Le reste du cours fournit les ateliers, les corrigés et les modèles pour transformer cette liste en pratique.

## 4. Le mécanisme réel

Pour réviser en 2 heures, relisez les huit résumés « À retenir », puis reconstruisez de mémoire la chaîne complète sur une feuille : intention dans Git, modules et environnements, plan relu et hashé, politiques OPA/Conftest, identité OIDC, application séparée, admission Gatekeeper ou Kyverno, dérive et audit. Pour chaque maillon, notez l'actif, la menace, le contrôle et la preuve attendue.

Pour réviser en 4 heures, ajoutez des exercices courts. Écrivez un plan de trois ressources avec un tag manquant et une politique Rego qui le refuse, avec un test positif et un test négatif. Rédigez une politique Gatekeeper ou Kyverno qui exige un label, puis expliquez comment vous la déployez en `dryrun` avant `deny`. Dessinez un flux OIDC entre un job de CI, un fournisseur d'identité et deux rôles distincts. Rédigez enfin un runbook de dérive avec déclencheur, qualification, confinement, réconciliation et clôture. Ces exercices valent mieux qu'une relecture passive : ils révèlent les zones où les définitions restent floues.

Un planning simple : 30 minutes pour les chapitres 1 et 2 (fondations, HCL, cycle de vie), 30 minutes pour les chapitres 3 et 4 (modules, environnements, état, sécurité), 30 minutes pour les chapitres 5 et 6 (OPA/Rego, Conftest, Gatekeeper), 30 minutes pour les chapitres 7 et 8 (Kyverno, projet, opérations), puis 30 à 90 minutes d'exercices et de schémas. Revenez au cours complet pour les TP 1 à 6 dès que vous devez manipuler les commandes : le présent condensé donne les concepts et les réflexes, pas la maîtrise opérationnelle.  et  restent utiles pendant les exercices.

## 5. L'application

- Refaire les TP et les ateliers du cours en cachant les corrigés.
- Produire une fiche d'une page : définitions, ordres de grandeur, commandes réflexes et pièges.
- Répondre aux quiz des chapitres puis à l'examen final sans relire.

## 6. La vérification

- [ ] Je peux expliquer sans notes : **Le code exprime l'intention, l'état garde la mémoire.**.
- [ ] Je peux expliquer sans notes : **Le plan se lit avant d'être appliqué.**.
- [ ] Je peux expliquer sans notes : **La dérive se détecte et se réconcilie, elle ne se cache pas.**.
- [ ] Je peux expliquer sans notes : **L'état et le plan sont des secrets.**.
- [ ] Je peux expliquer sans notes : **Les environnements se séparent par comptes, backends, rôles et approbations.**.
- [ ] Je peux expliquer sans notes : **Les modules ont une interface étroite, des tests et des versions immuables.**.
- [ ] Je peux expliquer sans notes : **OIDC remplace les clés longue durée.**.
- [ ] Je peux expliquer sans notes : **L'approbation porte sur un hash de plan, pas sur une branche.**.
- [ ] Je peux expliquer sans notes : **Une politique est du code testé, observable et gouverné.**.
- [ ] Je peux expliquer sans notes : **Kyverno 1.20+ et Gatekeeper ne se devinent pas.**.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->

<!-- DETAIL:FIN -->
