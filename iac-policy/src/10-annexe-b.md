# Annexe B : Checklists et modèles

<!-- ESSENTIEL:DEBUT -->
## En bref

Modèles pratiques à adapter à votre organisation. Ils ne remplacent pas les procédures internes ni les obligations réglementaires applicables ; ils servent de point de départ pour les revues et les exercices du cours. - [ ] Le changement est motivé (ticket, incident, exigence) et limité à un périmètre relisible.
- [ ] Aucun secret, jeton, clé privée, donnée de marché ou information client n'apparaît dans le diff, les fixtures ou les logs.
- [ ] Les providers, modules et actions CI sont épinglés ; le lock file est à jour et commité.
- [ ] Le plan a été relu : ressources créées, modifiées, remplacées ou détruites ; tout remplacement est expliqué.
- [ ] Les ressources critiques (bases, coffres, états, réseaux) sont protégées contre la destruction accidentelle (`prevent_destroy`, sauvegardes, suppression différée).
- [ ] Les politiques Terraform passent en positif et en négatif ; les exceptions éventuelles sont motivées et datées.
- [ ] Les ressources Kubernetes exposées sont conformes : labels, images, ressources, sécurité des conteneurs, réseau.
- [ ] Le changement est promu par version/artifact, pas par copie manuelle entre environnements.
- [ ] La matrice RACI et les approbations requises sont respectées ; une revue sécurité est demandée si le risque l'exige.
- [ ] Le rollback est possible et décrit (revert + plan/apply, restauration, désactivation de politique) ; le plan de vérification post-déploiement est fourni.
- [ ] La documentation et les runbooks sont mis à jour si le comportement opérationnel change.

## Parcours du chapitre

- B.1 Checklist de revue d'une pull request IaC
- B.2 Checklist de mise en production d'une plateforme IaC
- B.3 Checklist de revue d'une politique
- B.4 Formulaire de demande d'exception
- B.5 Modèle d'ADR (Architecture Decision Record)
- B.6 Modèle de menace simplifié
- B.7 Modèle de runbook
- B.8 Modèle de post-mortem sans blâme
- B.9 Matrice RACI type
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Modèles pratiques à adapter à votre organisation. Ils ne remplacent pas les procédures internes ni les obligations réglementaires applicables ; ils servent de point de départ pour les revues et les exercices du cours.

## B.1 Checklist de revue d'une pull request IaC

- [ ] Le changement est motivé (ticket, incident, exigence) et limité à un périmètre relisible.
- [ ] Aucun secret, jeton, clé privée, donnée de marché ou information client n'apparaît dans le diff, les fixtures ou les logs.
- [ ] Les providers, modules et actions CI sont épinglés ; le lock file est à jour et commité.
- [ ] Le plan a été relu : ressources créées, modifiées, remplacées ou détruites ; tout remplacement est expliqué.
- [ ] Les ressources critiques (bases, coffres, états, réseaux) sont protégées contre la destruction accidentelle (`prevent_destroy`, sauvegardes, suppression différée).
- [ ] Les politiques Terraform passent en positif et en négatif ; les exceptions éventuelles sont motivées et datées.
- [ ] Les ressources Kubernetes exposées sont conformes : labels, images, ressources, sécurité des conteneurs, réseau.
- [ ] Le changement est promu par version/artifact, pas par copie manuelle entre environnements.
- [ ] La matrice RACI et les approbations requises sont respectées ; une revue sécurité est demandée si le risque l'exige.
- [ ] Le rollback est possible et décrit (revert + plan/apply, restauration, désactivation de politique) ; le plan de vérification post-déploiement est fourni.
- [ ] La documentation et les runbooks sont mis à jour si le comportement opérationnel change.

## B.2 Checklist de mise en production d'une plateforme IaC

- [ ] Backends distants séparés par environnement, chiffrés, versionnés, verrouillés, sauvegardés et journalisés.
- [ ] Identités OIDC par environnement et par rôle (`plan`, `apply`, `drift`) ; pas de clé statique longue durée.
- [ ] Approbation de production liée au hash du plan ; l'apply utilise le plan exact approuvé.
- [ ] Politiques critiques en `Deny` et testées ; politiques de convention en `Warn`/observation avec propriétaire et date de bascule.
- [ ] Webhook d'admission résilient : plusieurs réplicas, PDB, anti-affinité, ressources, métriques, alertes.
- [ ] Accès à l'état, aux artifacts et aux journaux restreints et audités ; durée de rétention définie.
- [ ] Job de drift planifié avec rôle lecture seule, alertes et procédure de qualification ; seuil de dérive et ancienneté suivis.
- [ ] Sauvegarde et restauration d'état testées ; clé de chiffrement sauvegardée selon une procédure testée.
- [ ] Runbooks testés : dérive, perte d'état, secret exposé, pipeline compromis, webhook indisponible, urgence.
- [ ] Tableau de bord et SLO en place ; revue mensuelle des exceptions et trimestrielle des politiques/rôles.
- [ ] Plan de sortie/cession documenté (export des états, politiques, journaux, dépendances).

## B.3 Checklist de revue d'une politique

- [ ] Exigence source identifiée (réglementation, norme interne, incident, bon pratique) et propriétaire nommé.
- [ ] Périmètre précis : types de ressources, actions, environnements, exclusions explicites.
- [ ] Le mode d'échec est choisi (`Audit`/`dryrun`/`Warn`/`Deny`) et justifié ; date de bascule prévue.
- [ ] Tests positifs et négatifs présents, fixtures réalistes et anonymisées ; tests des champs absents et des actions `delete`.
- [ ] Messages de refus actionnables : ressource, champ, valeur attendue, ticket ou documentation.
- [ ] Aucun contournement implicite : listes d'exceptions revues, expirées, compensées.
- [ ] Impact sur la disponibilité et la latence du webhook évalué ; capacité et surveillance prévues.
- [ ] Versionnement, revue par sécurité/équipe concernée et déploiement en environnement de test avant production.

## B.4 Formulaire de demande d'exception

```markdown
# Demande d'exception de politique

- **ID / ticket** : SEC-____
- **Demandeur / équipe** : ____
- **Politique et version** : ____
- **Ressource ou périmètre concerné** : ____ (namespace, compte, nom, labels)
- **Justification métier ou technique** : ____
- **Risque accepté et contrôles compensatoires** : ____
- **Durée demandée / date d'expiration** : ____
- **Approbateur sécurité / risk owner** : ____
- **Plan de remédiation et échéance** : ____
- **Preuve de suivi** : lien vers le ticket, rapport PolicyReport, revue datée
```

Règles : une exception nominative, limitée à une politique et à un périmètre, avec expiration et contrôle compensatoire. Les exceptions sans ticket ou expirées doivent être détectées automatiquement et revues.

## B.5 Modèle d'ADR (Architecture Decision Record)

```markdown
# ADR-____ : [décision en une phrase]

- **Statut** : proposé | accepté | remplacé par ADR-____ | déprécié
- **Date** : AAAA-MM-JJ
- **Décideurs** : ____
- **Contexte** : problème, contraintes, exigences de sécurité/conformité, options envisagées
- **Décision** : ce qui est choisi, versions, périmètre
- **Conséquences** : positives, négatives, coûts, dette, risques résiduels
- **Alternatives rejetées** : pourquoi
- **Preuves / références** : tests, benchmarks, documentation, liens internes
```

Exemples d'ADR attendus dans le projet : choix OpenTofu/Terraform ; séparation des états/environnements ; moteur Kubernetes principal ; stratégie d'exceptions ; conservation des preuves.

## B.6 Modèle de menace simplifié

```markdown
| Actif | Flux / points d'entrée | Menace / acteur | Impact | Contrôles préventifs | Contrôles détectifs | Risque résiduel |
|---|---|---|---|---|---|---|
| État IaC prod | Bucket, rôles CI, humains | Lecture/écriture non autorisée, fuite de secrets | Élevé | Chiffrement, IAM, lock, rotation | Logs d'accès, alertes, comparaison de hash | ____ |
| Pipeline CI | Workflows, OIDC, artifacts | Compromission d'un job, substitution d'artifact | Élevé | Permissions minimales, épinglage, environnements protégés | Journal des runs, signature/attestation, alertes | ____ |
| Admission K8s | Webhooks, politiques, exceptions | Contournement, indisponibilité, faux positif | Moyen/élevé | Politiques testées, haute disponibilité, RBAC | PolicyReports, métriques, audit | ____ |
```

## B.7 Modèle de runbook

```markdown
# Runbook — [scénario]

- **Déclencheur / alerte** : ____
- **Impact et sévérité** : ____
- **Rôles** : incident commander, opérateur, sécurité, communication
- **Prérequis / accès** : ____ (rôle temporaire, coffre, procédure break-glass)
- **Étapes** :
  1. Constater et qualifier (commandes exactes, sorties attendues)
  2. Contenir sans aggraver (révocation, isolement, gel des applies)
  3. Remédier (procédure, hash/plan, sauvegarde à restaurer)
  4. Vérifier (critères de sortie mesurables)
  5. Communiquer et tracer
- **Critères de sortie** : ____
- **Révocation des accès temporaires** : ____
- **Post-mortem / leçons** : lien vers le ticket
```

## B.8 Modèle de post-mortem sans blâme

```markdown
# Post-mortem — [incident]

- **Résumé exécutif** : ____
- **Chronologie UTC** : découverte, confinement, remédiation, clôture
- **Impact** : actifs, durée, données, clients, trading
- **Cause racine** : facteur technique ET facteur organisationnel
- **Ce qui a bien fonctionné / ce qui a manqué** : ____
- **Actions correctives** : propriétaire, échéance, preuve de réalisation
- **Détection** : comment l'incident a été vu, délai ; améliorer métriques/alertes
- **Prévention** : politiques, identités, tests, runbooks à mettre à jour
```

## B.9 Matrice RACI type

| Activité | Plateforme | Sécurité | Équipe applicative | Risk/Conformité | Direction |
|---|---|---|---|---|---|
| Modifier un module IaC | R/A | C | C | I | I |
| Approuver un plan de production | R | C | C | I | A (selon seuil) |
| Créer/maintenir une politique | C | R/A | C | C | I |
| Accorder une exception | C | R | C | A | I |
| Répondre à un drift | R/A | C | C | I | I |
| Incident de sécurité | C | R/A | C | C | I |

R = réalise, A = approuve/rend compte, C = consulté, I = informé. Adaptez : une seule personne A par activité, et les seuils d'escalade doivent être écrits.
<!-- DETAIL:FIN -->
