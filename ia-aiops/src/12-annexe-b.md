# Annexe B : Checklists et modèles

<!-- ESSENTIEL:DEBUT -->
## En bref

- [ ] Finalité, utilisateurs, décisions assistées et limites documentées ; ce que le système ne doit jamais faire est explicite.
- [ ] Propriétaire produit, propriétaire modèle/système, propriétaire des données, sponsor et point de contact identifiés.
- [ ] Données utilisées : catégories, sensibilité, source, base légale, rétention, localisation, flux vers les fournisseurs.
- [ ] Déclencheurs de revue examinés : données personnelles, décision à effet juridique, publics vulnérables, santé, biométrie, sécurité, infrastructure critique, usage interdit ou disproportionné.
- [ ] DPIA/AIPD et qualification AI Act évaluées avec les fonctions juridiques/DPO ; conclusions et preuves archivées.
- [ ] Fournisseurs, modèles, sous-traitants, conditions de rétention/entraînement et stratégie de sortie évalués.
- [ ] Estimation du bénéfice, du coût unitaire, des risques et des alternatives (règle déterministe, achat, modèle plus petit) documentée.
- [ ] Décision de poursuite/arrêt et conditions de revue à date fixée. **Données et accès**

## Parcours du chapitre

- B.1 Cadrage et qualification d'un usage IA
- B.2 Sécurisation d'un RAG et d'un agent
- B.3 Évaluation et porte de non-régression
- B.4 Release, canary et rollback
- B.5 Réponse à incident IA : modèle
- B.6 System card et registre des risques : modèle
- B.7 Tableau de bord AIOps et FinOps
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
## B.1 Cadrage et qualification d'un usage IA

- [ ] Finalité, utilisateurs, décisions assistées et limites documentées ; ce que le système ne doit jamais faire est explicite.
- [ ] Propriétaire produit, propriétaire modèle/système, propriétaire des données, sponsor et point de contact identifiés.
- [ ] Données utilisées : catégories, sensibilité, source, base légale, rétention, localisation, flux vers les fournisseurs.
- [ ] Déclencheurs de revue examinés : données personnelles, décision à effet juridique, publics vulnérables, santé, biométrie, sécurité, infrastructure critique, usage interdit ou disproportionné.
- [ ] DPIA/AIPD et qualification AI Act évaluées avec les fonctions juridiques/DPO ; conclusions et preuves archivées.
- [ ] Fournisseurs, modèles, sous-traitants, conditions de rétention/entraînement et stratégie de sortie évalués.
- [ ] Estimation du bénéfice, du coût unitaire, des risques et des alternatives (règle déterministe, achat, modèle plus petit) documentée.
- [ ] Décision de poursuite/arrêt et conditions de revue à date fixée.

## B.2 Sécurisation d'un RAG et d'un agent

**Données et accès**

- [ ] Inventaire des sources, propriétaire, classification, ACL à l'ingestion et **filtre ACL à la requête** avec l'identité authentifiée.
- [ ] Isolation des index ou partitionnement par tenant ; tests d'accès croisés entre deux tenants.
- [ ] Index, embeddings, snapshots, caches et journaux chiffrés, accès restreints, rétention définie, suppression testée de bout en bout.
- [ ] Contrôle des écritures dans les sources et l'index ; provenance, version, revue ou signature des documents sensibles.
- [ ] Pas de secrets, jetons, mots de passe ou données personnelles inutiles dans les prompts, logs, traces et évaluations.

**Injection et sorties**

- [ ] Contenu externe (documents, logs, tickets, sorties d'outils) traité comme non fiable et délimité ; pas d'instruction exécutée depuis une donnée.
- [ ] Sorties validées par schéma ; encodage HTML ; aucune interpolation dans shell, SQL, `eval` ou URL sans validation.
- [ ] Liens/images externes limités par allowlist ou désactivés ; DLP en sortie ; pas de fuite de secrets.
- [ ] Tests d'injection directs/indirects, paraphrases, encodages, accès hors ACL, demandes de secrets et boucles d'outils exécutés en CI.

**Outils et agents**

- [ ] Profil d'outils par agent : liste fermée, moindre agence, arguments validés (types, bornes, chemins, domaines), quotas et timeouts.
- [ ] Politique appliquée côté code (PDP/PEP), *fail closed*, journal des décisions et des approbations.
- [ ] Identité non humaine dédiée, jetons courts et limités par outil, jamais exposés au modèle ; pas d'héritage de session utilisateur.
- [ ] Actions à fort impact : `dry-run`/diff, approbation humaine nominative, plan lisible, rollback, plafond d'étapes/tokens/coût, kill switch.
- [ ] Agent isolé (bac à sable, réseau/egress restreint, pas de secrets) et surveillé : taux d'outils refusés, coût, actions inhabituelles.

## B.3 Évaluation et porte de non-régression

- [ ] Jeu d'évaluation versionné, représentatif, séparé du réglage ; cas fréquents, difficiles, sans réponse, critiques et adversariaux ; tranches définies.
- [ ] Annotation documentée et accord inter-annotateurs mesuré ; juge LLM calibré sur un échantillon humain et rubrique stable.
- [ ] Métriques séparées : récupération (`recall@k`, MRR), exactitude, fidélité/ancrage, précision des citations, refus corrects, format, sécurité, latence, coût.
- [ ] Intervalle de confiance ou taille d'échantillon discuté ; pas de conclusion sur un mini-lot ; événements rares traités comme bloquants.
- [ ] Porte bloquante : sortie invalide, secret, action interdite, source inventée, accès inter-tenant ; seuils par tranche critique ; pas de régression globale au-delà de `Δ`.
- [ ] Mêmes versions de modèle, prompt, index, politique et jeu ; exécutions répétées si non-déterminisme ; résultats archivés avec la release.
- [ ] Chaque incident et bug corrigé devient un cas de non-régression ; revue périodique de la fraîcheur du jeu.

## B.4 Release, canary et rollback

- [ ] Manifeste de release : image, modèle/révision, prompt/hash, index/snapshot, embedding, politique d'outils, jeu d'évaluation, score.
- [ ] Tests unitaires, évaluation, tests de sécurité et de charge passés ; changelog et propriétaire d'astreinte identifiés.
- [ ] Stratégie choisie (shadow, canary, blue/green, flag) justifiée ; volume minimal et durée d'observation définis.
- [ ] Garde-fous : taux d'erreur, sorties invalides, refus, citations invalides, latence p95/p99, coût, plaintes ; seuils décidés avant le déploiement.
- [ ] Rollback testé : version précédente prête, compatibilité des schémas/migrations, snapshot d'index, commande/API, vérification du retour du trafic.
- [ ] Runbook d'incident à jour : propriétaire, canal, kill switch, désactivation des outils d'écriture, données à préserver, communication.
- [ ] Surveillance post-déploiement : dérive, qualité, coût, sécurité ; revue à J+1 et décision de poursuite/rollback.

## B.5 Réponse à incident IA : modèle

1. **Déclencher et qualifier** : impact, services/tenants touchés, données concernées, sécurité ou disponibilité, sévérité, heure, propriétaire.
2. **Préserver** : journaux, traces, versions de prompt/index/modèle, décisions d'outils, approbation, captures ; ne pas supprimer ni redémarrer avant capture si possible.
3. **Confiner** : désactiver l'outil ou l'agent, révoquer les jetons, isoler le tenant, couper l'index ou basculer sur un snapshot sain, limiter le trafic, passer en lecture seule.
4. **Diagnostiquer** : chronologie, changements, traces, documents récupérés, ACL, journaux d'outils, coût, dérive ; distinguer corrélation et causalité.
5. **Éradiquer et rétablir** : rollback version, correction ACL/index/prompt, rotation des secrets, réindexation, tests de non-régression, canary avant retour complet.
6. **Notifier et décider** : sécurité, DPO, juridique, direction, clients selon les obligations (RGPD, contrats, secteur) ; consigner les décisions et les délais.
7. **Apprendre** : postmortem sans blâme, cause racine et causes contributives, actions datées avec propriétaires, nouveaux cas d'évaluation, mise à jour du registre des risques et du runbook.

## B.6 System card et registre des risques : modèle

```text
SYSTEM CARD
Nom / version / date de revue :
Propriétaires (produit, système, données, exploitation) :
Finalité et utilisateurs :
Décisions assistées et limites (ce que le système ne fait pas) :
Architecture (modèle, RAG, outils, fournisseurs, environnements) :
Données (sources, sensibilité, rétention, localisation) :
Évaluations (jeu, version, scores, tranches, limites, sécurité) :
SLO et coûts (cible, budget, coût unitaire) :
Contrôles et approbations (ACL, outils, humains, rollback) :
Incidents connus et cas de non-régression :
Qualification risque / DPIA / AI Act et décisions :
Date de prochaine revue / conditions de retrait :

REGISTRE DES RISQUES
| Risque | Scénario/cause | Impact | Prob. | Contrôles | Preuve/efficacité | Résiduel | Propriétaire | Échéance |
|---|---|---|---|---|---|---|---|---|
```

## B.7 Tableau de bord AIOps et FinOps

- [ ] Une page par service : SLO, budget restant, burn rate 5 min/1 h, p95/p99, erreurs, sorties invalides, refus, citations invalides, latence de récupération.
- [ ] Coût par requête, par ticket résolu et par tenant ; tokens entrée/sortie ; cache hit ; top consommateurs ; budget et prévision.
- [ ] Dérive : distribution des requêtes, questions sans réponse, documents obsolètes, qualité par tranche, version de modèle/prompt.
- [ ] Sécurité : actions refusées, tentatives hors ACL, documents hors périmètre, pics de coût, erreurs de politique.
- [ ] Chaque alerte a un propriétaire, un runbook, un canal et une action ; les panneaux sans décision associée sont supprimés.
<!-- DETAIL:FIN -->
