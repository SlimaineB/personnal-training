# Module 9 — Sécurité, gouvernance et coût de l'observabilité

> **Objectifs**
>
> - Identifier les menaces propres aux pipelines d'observabilité et appliquer les contrôles adaptés.
> - Concevoir l'authentification, l'autorisation, l'isolation multi-tenant et la protection des données sensibles.
> - Mettre en place une gouvernance des données, des accès et des changements conforme aux exigences légales.
> - Piloter le coût de l'observabilité avec des indicateurs d'unit economics, du showback/chargeback et des budgets.
> - Réaliser l'atelier : sécuriser un pipeline et construire un tableau de bord de coût par équipe.

**Durée** : 4 h · **Prérequis** : modules 3, 4 et 8 · **Atelier associé** : pipeline sécurisé et maîtrise des coûts.

## 9.0 Comprendre les concepts

Une plateforme d'observabilité voit **tout** : identités, secrets parfois, données métier, traces de paiement, journaux d'audit, topologie réseau, versions de bibliothèques. C'est une cible de choix pour un attaquant et une source de risque de conformité. Les menaces incluent l'accès non autorisé aux logs contenant des données personnelles, l'injection de métriques falsifiées, l'exfiltration via un exportateur compromis, le déni de service par explosion de cardinalité, la fuite de secrets dans des attributs de trace, ou l'utilisation d'un collecteur comme rebond réseau. La sécurité doit être conçue dans le pipeline, pas ajoutée après l'incident.

La **gouvernance** répond à : qui possède chaque signal, quelle est sa classification, combien de temps le conserver, qui peut le consulter, comment les changements sont approuvés et comment les accès sont revus. Le **coût** est une dimension de gouvernance : sans allocation par équipe ou par service, les producteurs n'ont aucune incitation à réduire la cardinalité ou les logs verbeux, et la facture devient un sujet politique au lieu d'un sujet d'ingénierie.

Le **FinOps de l'observabilité** applique les principes FinOps : visibilité, allocation, optimisation, prévision. On mesure le coût par service, par équipe, par tenant et par type de signal ; on compare ce coût à la valeur (MTTR réduit, incidents évités, conformité) ; on optimise par la conception (cardinalité, rétention, échantillonnage, tiering) ; on prévoit les pics et les lancements. Le fournisseur, le contrat et les remises font partie du levier, mais l'architecture détermine l'essentiel.

## 9.1 Sécuriser le pipeline

**Authentification et autorisation** : n'exposez jamais Prometheus, Alertmanager, Grafana, Loki, Tempo ou un collecteur sans authentification sur Internet. Utilisez OIDC/SSO pour les humains, des rôles RBAC par équipe, par environnement et par type de données, et des comptes de service à privilèges minimaux pour les machines. Séparez les rôles de lecture, d'écriture de règles, d'administration et d'exploration de logs sensibles. Activez l'authentification mutuelle TLS (mTLS) entre collecteurs et backend, ou au minimum TLS avec jetons à rotation courte stockés dans un gestionnaire de secrets, jamais dans un fichier YAML versionné.

**Surface d'attaque** : les exportateurs et les endpoints `/metrics` peuvent fuiter des informations (versions, noms internes, chemins, variables d'environnement). Restreignez l'accès réseau, utilisez des NetworkPolicies, des principes de moindre privilège Kubernetes (service accounts dédiés, pas de `cluster-admin` pour un collecteur), et n'exposez pas les ports d'administration du collecteur. Un collecteur qui reçoit des données OTLP doit être authentifié, limité en taille de message et en débit, et protégé contre les attributs malformés. Mettez à jour les composants : les collecteurs, Grafana, Prometheus et les bibliothèques d'instrumentation ont des CVE régulières ; intégrez-les à votre gestion de vulnérabilités et produisez un SBOM si nécessaire.

**Protection des données** : classez les données avant de les collecter. Les logs et traces ne doivent pas contenir de mots de passe, jetons, numéros de carte, données de santé ou identifiants personnels inutiles. Appliquez une **redaction** à la source (filtres de logs, processeurs OTel `attributes`/`redaction`, masquage dans les bibliothèques), puis une défense en profondeur côté backend. Chiffrez au repos et en transit, gérez les clés (KMS/HSM), et limitez la rétention des données sensibles. Les **exemplaires** et les **profils** peuvent révéler des noms de fonctions, des chemins ou des requêtes : traitez-les avec la même rigueur.

**Multi-tenant** : isolez les données par tenant ou par équipe avec des labels et des politiques d'accès, mais vérifiez que l'isolation est réellement appliquée côté requêtes et côté stockage. Les limites par tenant (séries, ingestion, requêtes, rétention) protègent la plateforme contre un voisin bruyant et contre une facture incontrôlée. Auditez les accès et les exportations de données ; journalisez les changements de règles, de dashboards et de silences.

## 9.2 Gouvernance, conformité et cycle de vie

Un **catalogue de signaux** (data catalog) documente pour chaque métrique, log ou trace : propriétaire, description, classification, source, rétention, consommateurs, SLO associés. Il réduit les doublons, facilite les revues de coût et permet de savoir quoi supprimer sans casser un dashboard. Les labels de coût et d'ownership doivent être cohérents : `team`, `service`, `env`, `cost_center` si nécessaire, sans créer une cardinalité inutile.

La **politique de rétention** découle des obligations légales, des besoins d'investigation et du coût. Distinguez les données opérationnelles (courtes), les données d'audit (souvent longues et immuables), les données de sécurité (rétention spécifique) et les agrégats de capacité (longue durée). Documentez les durées, les mécanismes de suppression et les procédures d'export. Vérifiez la conformité au RGPD et aux autres régimes applicables : base légale, minimisation, droits des personnes, contrats de sous-traitance, transferts hors UE, résidence des données, journaux d'accès. Pour un SaaS, vérifiez les sous-traitants, les certifications, les clauses de sortie et la localisation des sauvegardes.

Les **revues d'accès** périodiques, la séparation des environnements, la revue des changements de règles d'alerte et de silences, et la gestion des secrets font partie du contrôle interne. Les silences Alertmanager doivent être tracés (auteur, motif, expiration) ; les règles d'alerte et les dashboards doivent être versionnés et revus comme du code. Prévoyez un processus de réponse à incident de sécurité pour la plateforme elle-même : que faire si un jeton de collecteur fuit, si un tableau de bord expose des données, si un exportateur est compromis ?

## 9.3 FinOps de l'observabilité

Les principaux postes de coût sont l'ingestion, le stockage, les requêtes, les licences par siège ou par hôte et le temps d'exploitation. Les leviers techniques : réduire la cardinalité, ajuster la rétention, échantillonner logs et traces, utiliser des paliers de stockage (chaud/froid), compresser, dédupliquer, supprimer les données non consultées, choisir des résolutions adaptées et éviter les dashboards qui interrogent des plages inutiles. Les leviers organisationnels : facturation interne (chargeback) ou refacturation (showback), budgets par équipe, revue mensuelle des coûts, critères d'acceptation des nouvelles métriques et logs, formation des développeurs.

Définissez des **indicateurs** : coût par service, coût par requête ou par transaction, coût par utilisateur, coût par GB ingéré, coût par série active, pourcentage du budget, prévision à 3 mois. Comparez ces indicateurs à la valeur : réduction du MTTR, incidents évités, satisfaction des équipes, conformité. Un coût qui augmente avec le trafic peut être sain si le coût par transaction diminue ; un coût qui augmente plus vite que le trafic signale une dérive de cardinalité, de rétention ou de mauvaise configuration.

Le **budget** doit être un garde-fou, pas une surprise. Alertes de dépassement (50 %, 80 %, 100 %), revue des pics, contrôle des environnements de test (souvent oubliés), expiration des données de debug, et négociation des engagements si le volume est prévisible. Attention aux effets de bord : couper la rétention des logs d'audit peut créer un risque de conformité ; réduire l'échantillonnage des traces peut augmenter le MTTR. Arbitrez explicitement avec les parties prenantes.

## 9.4 Atelier — Sécuriser un pipeline et maîtriser les coûts

**Contexte** : une entreprise de 400 personnes exploite Prometheus et Grafana auto-hébergés, Loki pour les logs et un SaaS de traces. Trois équipes produit, une équipe plateforme, un environnement de test, des données de paiement dans les logs et une facture d'observabilité en hausse de 60 % en six mois.

**Travail demandé** :

1. Réalisez une analyse de menaces simple : actifs, menaces, vulnérabilités, contrôles existants, contrôles manquants. Priorisez trois risques majeurs.
2. Proposez une architecture cible : OIDC pour les humains, mTLS/jetons pour les collecteurs, RBAC par équipe, redaction des logs à la source, séparation des données d'audit, isolation des environnements. Quels composants restent auto-hébergés et lesquels passent en SaaS ?
3. Définissez une politique de rétention par type de données et justifiez-la (opérationnel, audit, sécurité, capacité).
4. Construisez un tableau de coût par équipe : ingestion, stockage, licences, temps d'exploitation. Quels labels utilisez-vous pour l'allocation ? Quelles données manquent ?
5. Choisissez cinq actions de réduction de coût avec un gain estimé, un effort et un risque. Par exemple : supprimer `user_id` des métriques, échantillonner les traces à 10 % hors erreurs, passer les logs de debug en rétention 7 jours, migrer les métriques anciennes vers un stockage froid, renégocier le contrat SaaS.
6. Rédigez une alerte de budget et un processus de revue mensuelle : qui regarde quoi, quelles décisions, comment éviter que la réduction du coût ne dégrade la fiabilité.

**Livrable** : un dossier de deux pages (risques, architecture, rétention, coûts, plan d'action) et un tableau de bord de suivi. **Critères de réussite** : les contrôles sont proportionnés aux risques, les données sensibles sont protégées, les coûts sont attribués et les actions de réduction ont un plan de vérification.

## 9.5 Quiz

1. Pourquoi un collecteur d'observabilité doit-il être traité comme un composant de sécurité critique ?
2. Quelle différence entre authentification et autorisation dans une plateforme multi-équipe ?
3. Quelles données ne doivent jamais apparaître dans des logs ou des traces, et comment les protéger en profondeur ?
4. Quels indicateurs de coût utilisez-vous pour piloter l'observabilité ?
5. Pourquoi une réduction de coût peut-elle augmenter le risque opérationnel ou de conformité ?

> **À retenir**
> Une plateforme d'observabilité est à la fois un **actif critique** et un **centre de coûts**. Protégez les données et les accès dès la conception, documentez la propriété et la rétention, et pilotez le coût par la valeur et la conception plutôt que par des coupes budgétaires aveugles.
