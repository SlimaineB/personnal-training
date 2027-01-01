# Annexe B : Checklists et modèles

<!-- ESSENTIEL:DEBUT -->
## En bref

- [ ] La première rangée répond à « le service est-il sain ? » (SLO, golden signals).
- [ ] Chaque panneau répond à une question précise et possède un titre explicite.
- [ ] Unités, échelles et seuils sont cohérents ; les couleurs ne sont pas le seul codage.
- [ ] Les événements de déploiement et de changement sont visibles.
- [ ] Les séries sont agrégées et filtrables par service, environnement et région.
- [ ] Le nombre de séries par panneau et la plage par défaut sont maîtrisés.
- [ ] Les requêtes coûteuses sont pré-calculées ou mises en cache.
- [ ] Les liens vers traces, logs et runbooks sont présents.
- [ ] Le dashboard est versionné et déployé par pipeline.
- [ ] Un nouvel arrivant comprend le dashboard en moins de deux minutes. - [ ] L'alerte est liée à un SLO, à un symptôme utilisateur ou à un risque imminent actionnable.
- [ ] Elle possède un propriétaire, une sévérité et un runbook.
- [ ] Le seuil et la fenêtre sont justifiés par des données historiques.
- [ ] La durée `for` évite les faux positifs sans retarder excessivement la détection.
- [ ] Les annotations contiennent la valeur observée, le seuil, le service et les liens utiles.
- [ ] La règle est testée (`promtool test rules` ou équivalent) et passée en revue.
- [ ] Une revue d'astreinte a confirmé qu'elle conduit à une action ou à un ticket.
- [ ] Les doublons et alertes dérivées sont gérés par groupement ou inhibition.
- [ ] Les silences éventuels ont une durée, un motif et un auteur.

## Parcours du chapitre

- B.1 Fiche de SLO
- B.2 Revue d'un dashboard
- B.3 Revue d'une alerte
- B.4 Modèle de runbook
- B.5 Modèle de postmortem
- B.6 Passation d'astreinte
- B.7 Checklist sécurité d'un pipeline d'observabilité
- B.8 Checklist FinOps de l'observabilité
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
## B.1 Fiche de SLO

```text
Service / parcours :
Propriétaire (équipe, canal) :
SLI : [événement bon] / [événement total]
Source de mesure (RUM, synthétique, métrique serveur, logs) :
Fenêtre : [30 jours glissants / calendaire / 7 jours]
SLO cible : [99,9 %]
Justification de la cible (historique, attente utilisateur, dépendances) :
Budget d'erreur : [valeur en requêtes, minutes ou événements]
Seuil de page : burn rate [x] sur [fenêtre] et [y] sur [fenêtre]
Seuil de ticket : burn rate [z] sur [fenêtre]
Exclusions documentées :
Politique d'erreur : [actions si budget épuisé ou burn rate critique]
Dashboard : [lien]
Runbooks : [liens]
Dernière revue / prochaine revue :
```

## B.2 Revue d'un dashboard

- [ ] La première rangée répond à « le service est-il sain ? » (SLO, golden signals).
- [ ] Chaque panneau répond à une question précise et possède un titre explicite.
- [ ] Unités, échelles et seuils sont cohérents ; les couleurs ne sont pas le seul codage.
- [ ] Les événements de déploiement et de changement sont visibles.
- [ ] Les séries sont agrégées et filtrables par service, environnement et région.
- [ ] Le nombre de séries par panneau et la plage par défaut sont maîtrisés.
- [ ] Les requêtes coûteuses sont pré-calculées ou mises en cache.
- [ ] Les liens vers traces, logs et runbooks sont présents.
- [ ] Le dashboard est versionné et déployé par pipeline.
- [ ] Un nouvel arrivant comprend le dashboard en moins de deux minutes.

## B.3 Revue d'une alerte

- [ ] L'alerte est liée à un SLO, à un symptôme utilisateur ou à un risque imminent actionnable.
- [ ] Elle possède un propriétaire, une sévérité et un runbook.
- [ ] Le seuil et la fenêtre sont justifiés par des données historiques.
- [ ] La durée `for` évite les faux positifs sans retarder excessivement la détection.
- [ ] Les annotations contiennent la valeur observée, le seuil, le service et les liens utiles.
- [ ] La règle est testée (`promtool test rules` ou équivalent) et passée en revue.
- [ ] Une revue d'astreinte a confirmé qu'elle conduit à une action ou à un ticket.
- [ ] Les doublons et alertes dérivées sont gérés par groupement ou inhibition.
- [ ] Les silences éventuels ont une durée, un motif et un auteur.

## B.4 Modèle de runbook

```text
Titre de l'alerte :
Service et propriétaire :
Impact utilisateur attendu :

Symptômes et confirmations :
  1.
  2.

Diagnostic :
  - Dashboard :
  - Requêtes PromQL / logs / traces :
  - Commandes de vérification :

Actions de remédiation :
  1. [action] — commande ou procédure — résultat attendu
  2. ...

Rollback :
  - Condition de déclenchement :
  - Procédure :
  - Vérification après rollback :

Escalade :
  - Après [durée] sans progrès, contacter [équipe / personne] via [canal].

Critères de résolution :
  - SLO revenu à [cible] pendant [durée].
  - Alertes éteintes.
  - Communication de fin effectuée.

Dernier test du runbook :
```

## B.5 Modèle de postmortem

```text
Titre :
Date / durée / sévérité :
Commandant d'incident / participants :

Résumé (3 phrases) :
Impact (utilisateurs, revenus, conformité, réputation) :
Détection (heure, moyen, délai) :
Rétablissement (heure, action, durée) :

Chronologie (UTC) :
  HH:MM — événement / décision

Causes contributives (système, processus, technique) :
  1.
  2.

Ce qui a bien fonctionné :
Ce qui a manqué ou a été difficile :

Actions :
  | Action | Propriétaire | Échéance | Critère de vérification |
  |---|---|---|---|

Décisions / arbitrages :
Partage et suivi :
```

## B.6 Passation d'astreinte

- [ ] État des incidents en cours et des alertes silencées (avec expiration).
- [ ] Changements récents ou prévus pendant la période.
- [ ] Risques connus : dépendances, capacité, certificats, migrations.
- [ ] Actions de postmortem en attente et échéances.
- [ ] Alertes connues comme bruyantes ou cassées, avec contournement.
- [ ] Accès vérifiés : VPN, SSO, outils, téléphonie, runbooks.
- [ ] Canal de communication et personne à escalader en cas de doute.
- [ ] Confirmation écrite de la passation.

## B.7 Checklist sécurité d'un pipeline d'observabilité

- [ ] Authentification forte pour les humains (OIDC/SSO, MFA).
- [ ] RBAC par équipe, environnement et type de données ; principe du moindre privilège.
- [ ] TLS/mTLS ou jetons courts entre collecteurs et backend ; secrets hors du code.
- [ ] Endpoints de collecte non exposés à Internet ; NetworkPolicies et filtrage.
- [ ] Redaction des données sensibles à la source et contrôle des attributs de trace/log.
- [ ] Chiffrement au repos et en transit ; gestion des clés documentée.
- [ ] Politique de rétention par type de données et procédure de suppression.
- [ ] Journal d'audit des changements de règles, dashboards, silences et accès.
- [ ] Gestion des vulnérabilités et des CVE des composants d'observabilité.
- [ ] Limites par tenant (séries, débit, requêtes) et protection contre l'explosion de cardinalité.
- [ ] Procédure de réponse à incident si un jeton ou un collecteur est compromis.

## B.8 Checklist FinOps de l'observabilité

- [ ] Coût par service, équipe et type de signal visible chaque mois.
- [ ] Labels d'allocation cohérents et documentés.
- [ ] Budgets et alertes de dépassement définis.
- [ ] Top contributeurs de cardinalité, volume de logs et traces identifiés.
- [ ] Envs de test et de développement limités en rétention et en volume.
- [ ] Politique de rétention par palier appliquée et vérifiée.
- [ ] Échantillonnage des traces et logs revu.
- [ ] Requêtes et dashboards coûteux revus.
- [ ] Coût comparé à la valeur (MTTR, incidents évités, conformité).
- [ ] Décisions de réduction avec propriétaire, gain estimé et risque documenté.
<!-- DETAIL:FIN -->
