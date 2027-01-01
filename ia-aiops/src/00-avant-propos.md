# Avant-propos : mode d'emploi

<!-- ESSENTIEL:DEBUT -->
## En bref

Ce cours s'adresse aux **SRE, DevOps, platform engineers, ingénieurs data/IA, administrateurs d'infrastructure et équipes sécurité** qui veulent concevoir, exploiter et gouverner des systèmes d'IA en production, et utiliser l'IA pour améliorer l'exploitation (AIOps) sans sacrifier la fiabilité, la sécurité ni la maîtrise des coûts. Le fil rouge : **un système d'IA est un système distribué avec des composants probabilistes**. Il combine des données, des modèles, des prompts, des index vectoriels, des outils, des files d'attente, des GPU, des API externes et des humains. Une sortie n'est ni déterministe ni automatiquement vraie : elle se mesure, se teste, se surveille et s'encadre. L'AIOps, de son côté, n'est pas « mettre un LLM sur les alertes » : c'est d'abord de la télémétrie fiable, des détections évaluées, des corrélations vérifiables et des boucles d'action sûres.

## Parcours du chapitre

- Parcours et travaux pratiques
- Les principes directeurs
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Ce cours s'adresse aux **SRE, DevOps, platform engineers, ingénieurs data/IA, administrateurs d'infrastructure et équipes sécurité** qui veulent concevoir, exploiter et gouverner des systèmes d'IA en production, et utiliser l'IA pour améliorer l'exploitation (AIOps) sans sacrifier la fiabilité, la sécurité ni la maîtrise des coûts.

Le fil rouge : **un système d'IA est un système distribué avec des composants probabilistes**. Il combine des données, des modèles, des prompts, des index vectoriels, des outils, des files d'attente, des GPU, des API externes et des humains. Une sortie n'est ni déterministe ni automatiquement vraie : elle se mesure, se teste, se surveille et s'encadre. L'AIOps, de son côté, n'est pas « mettre un LLM sur les alertes » : c'est d'abord de la télémétrie fiable, des détections évaluées, des corrélations vérifiables et des boucles d'action sûres.

> **Avertissement**
> Les ateliers manipulent des données, des modèles, des API, des clusters et parfois des agents capables d'agir. Travaillez sur une machine de test ou un compte de laboratoire. N'insérez jamais de secrets, de données personnelles réelles ou de données clients dans un prompt, un jeu d'évaluation, une trace ou un index RAG sans base légale et contrôle d'accès. N'accordez jamais à un agent un pouvoir d'action non borné (suppression, redémarrage, changement réseau, publication) sans approbation humaine et sans possibilité d'arrêt. Vérifiez les versions des bibliothèques, des modèles, des API et le calendrier réglementaire en vigueur avant toute mise en production.

**Durée** : environ 40 heures de contenu structuré, TP inclus (5 jours selon le rythme), plus 2 h d'examen blanc. **Niveau** : intermédiaire à avancé. **Prérequis** : Python, HTTP/JSON, ligne de commande Linux, notions de statistiques, d'observabilité et de systèmes distribués. Kubernetes et TLS sont un plus.

## Parcours et travaux pratiques

| Module | Contenu | TP / atelier |
|---|---|---|
| **1 : Fondations IA pour l'ingénieur** | ML supervisé/non supervisé, features/baselines, métriques et calibration, embeddings, transformeurs et LLM, tokens/contexte, RAG et agents | Atelier : cadrer un cas d'usage et définir une baseline |
| **2 : Données, télémétrie et observabilité** | Métriques, logs, traces, événements, OpenTelemetry, schémas et cardinalité, qualité des données, horloges, rétention, vie privée | TP 1 : pipeline de télémétrie reproductible et contrôle qualité |
| **3 : Détection d'anomalies et alerting** | Baselines, statistiques robustes, EWMA, saisonnalité, détection multivariée, seuils, fatigue d'alerte, SLO, précision/rappel | TP 2 : détecteur d'anomalies sur métriques synthétiques |
| **4 : Corrélation, topologie et RCA** | Graphe de services, traces, changements, corrélation d'événements, causalité prudente, classement des hypothèses, résumé LLM avec preuves | TP 3 : analyse d'incident reproductible et rapport RCA |
| **5 : LLM, RAG et agents pour l'exploitation** | Architecture LLM, sorties structurées, chunking, embeddings, recherche hybride, reranking, citations, outils, garde-fous, MCP, coûts | TP 4 : RAG local évaluable avec citations et recall@k |
| **6 : MLOps et LLMOps en production** | Cycle de vie, registre, reproductibilité, serving, GPU, batching, quantification, cache, canary/shadow, rollback, drift, CI/CD | Atelier : décision de canary, garde-fous et rollback |
| **7 : Évaluation, confiance et qualité** | Offline/online, jeux d'or, LLM-as-judge, évaluation humaine, calibration, hallucination, robustesse, red teaming, tests statistiques | TP 5 : suite d'évaluation et portes de non-régression |
| **8 : Sécurité et confidentialité de l'IA** | Menaces LLM et agents, injection directe/indirecte, empoisonnement, chaîne d'approvisionnement, sorties non fiables, excès d'agence, PII, audit | Atelier : modèle de menace et tests d'attaque d'un assistant RAG |
| **9 : Exploitation, SLO et FinOps IA** | Observabilité des tokens/latence/GPU/coûts, capacité, cache, routage, limites, incident IA, SLA fournisseurs, modèle de coût, budgets | Atelier : SLO, tableau de bord et modèle de coût d'un service IA |
| **10 : Gouvernance, risque et conformité** | Inventaire, classification, AI Act, AI Omnibus, NIST AI RMF, ISO/IEC 42001, RGPD, DORA/NIS2, model cards, revue, audit, incident | TP 6 : audit de système IA, dossier de risque et exercice d'incident |

Les corrigés des TP et de l'examen sont en **annexe E**. Les annexes comprennent un glossaire (A), des checklists et modèles (B), une bibliographie de sources primaires (C), un aide-mémoire de formules et commandes (D) et les corrigés (E).

## Les principes directeurs

1. **Commencer par la baseline et le problème.** Avant un modèle, mesurer la règle simple, le seuil et le processus humain existants. Un modèle qui bat à peine une heuristique n'est pas une solution ; un modèle qui réduit le temps de détection avec un taux de faux positifs maîtrisé en est une.
2. **Séparer prédiction et action.** Le modèle propose, un code déterministe valide et décide. Une action à effet de bord (redémarrage, changement de route, envoi externe, suppression) exige un contrat, des limites et souvent une approbation humaine.
3. **Mesurer la qualité comme la latence.** Préciser les métriques, le jeu d'or, la période, les segments, les intervalles de confiance et le coût. Une capture d'écran ou une impression ne remplace pas une évaluation reproductible.
4. **Traiter les données et les sorties comme non fiables.** Une page web, un ticket, un log ou un document RAG peut contenir une instruction malveillante ; une sortie de LLM peut contenir du JSON invalide, du code dangereux ou une URL piégée. Validez aux frontières.
5. **Le moindre privilège s'applique aussi aux modèles et agents.** Identités dédiées, jetons courts, outils bornés, réseau restreint, index isolés par tenant, journaux complets. L'IA n'hérite pas des droits de l'utilisateur sans décision explicite.
6. **Observer le système complet.** Un modèle peut dériver parce que les données ont changé, parce qu'un fournisseur a mis à jour son API, parce qu'un GPU throttle, parce qu'un prompt a été modifié ou parce qu'un index est périmé. Corrélez qualité, latence, coût, sécurité et expérience utilisateur.
7. **Savoir arrêter et revenir.** Chaque déploiement de modèle, de prompt, d'index ou d'agent doit avoir un propriétaire, une version, un test de non-régression, un budget, un mode dégradé et une procédure de rollback.
8. **Documenter et gouverner.** Inventaire, classification des risques, preuves d'évaluation, journaux, décisions et limites : la conformité se construit avec l'ingénierie, pas après coup.
<!-- DETAIL:FIN -->
