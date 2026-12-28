# À retenir — IA & AIOps en pratique

Cette fiche résume les idées à maîtriser avant un entretien ou une revue technique sur un système d'IA en production. Elle se lit seule et définit chaque terme, mais ne remplace pas les travaux pratiques (TP). Gardez-la comme carte de révision, pas comme procédure aveugle.

## Les notions expliquées simplement

**1. Un système d'IA est un système distribué probabiliste.** Il combine données, modèle, prompts, index, outils, GPU (processeurs graphiques) et API (interfaces de programmation). La même entrée peut produire des sorties différentes, plausibles mais fausses. C'est une chaîne de montage dont un poste improviserait : on contrôle tout. En hedge fund, une sortie crédible mais fausse peut déclencher une mauvaise décision.

**2. Baseline, évaluation et portes de qualité.** La baseline est la référence simple (seuil, règle, `grep`, humain) mesurée avant tout modèle. Un golden set est un jeu de cas versionné ; sa partie held-out évite la contamination qui gonfle les scores. Un LLM-as-judge note selon une rubrique mais doit être calibré humainement. Une porte de qualité bloque une version si un critère échoue, sans laisser une moyenne masquer une tranche critique (tenant, langue, risque).

**3. Observabilité et cardinalité.** Une métrique est une valeur horodatée, un log un événement structuré, une trace l'arbre des opérations d'une requête. La cardinalité est le nombre de combinaisons de labels (dimensions clé-valeur) : un label `user_id` crée des millions de séries et fait exploser mémoire, stockage et coût. C'est une boîte d'archive par facture : on ne retrouve plus rien. On garde des labels agrégés et on déplace les identifiants vers logs et traces.

**4. Détection d'anomalies robuste.** Une anomalie est un écart au comportement attendu qui mérite investigation. On utilise la médiane et le MAD (écart absolu médian) plutôt que la moyenne, plus l'EWMA (moyenne mobile exponentiellement pondérée) et la saisonnalité (motif quotidien ou hebdomadaire). C'est un thermomètre qui juge une fièvre sur plusieurs relevés. On évalue sur des épisodes avec précision et rappel, car trop de fausses alertes épuisent l'astreinte.

**5. Corrélation, topologie et RCA.** Corréler constate que deux signaux varient ensemble, sans prouver la causalité. La topologie est le graphe des services et dépendances ; la RCA (Root Cause Analysis, analyse de cause racine) croise chronologie, changement candidat, gradient d'exposition et test contrefactuel (rollback). Exemple : la latence monte à 14 h 02, un déploiement a eu lieu à 14 h 00 et seules les nouvelles instances souffrent. En hedge fund, confondre corrélation et cause coûte du temps.

**6. LLM et RAG.** Un LLM (Large Language Model, grand modèle de langage) prédit le token suivant, morceau de texte facturé et compté dans le contexte. Le RAG (Retrieval-Augmented Generation, génération augmentée par la récupération) découpe les documents en chunks, calcule des embeddings (vecteurs de sens), retrouve les passages utiles (BM25 ou recherche vectorielle), les reclasse (rerank) puis fait répondre avec citations. C'est un examen à livres ouverts : bibliothèque et index comptent autant que le rédacteur. On mesure séparément le recall@k (bon document dans les k premiers résultats) et l'ancrage (source qui soutient l'affirmation). Une ACL (liste de contrôle d'accès) mal appliquée ne se répare pas par un meilleur prompt.

**7. Agents, outils et sécurité.** Un agent boucle entre modèle, choix d'outil, exécution et observation ; le tool calling produit des arguments structurés, MCP (Model Context Protocol) standardisant la connexion aux outils. La moindre agence n'accorde que le nécessaire : un agent qui résume n'a pas besoin d'un shell. L'injection de prompt est une instruction malveillante dans une entrée, indirecte si elle vient d'un document ou d'un log. La triade létale combine données privées, contenu non fiable et capacité de sortie : il faut en casser une. Des points de décision et d'application des politiques (PDP/PEP) valident arguments et portée avant action. En hedge fund, un agent mal borné pourrait envoyer positions ou données clients : approbation humaine et kill switch.

**8. MLOps, dérive, SLO et gouvernance.** Les MLOps et LLMOps versionnent modèle, données, prompts, index et politiques dans un manifeste de release ; on teste en shadow (copie du trafic sans réponse), en canary (petite part du trafic réel avec garde-fous et rollback) ou en blue/green (deux environnements complets). La dérive vient des données (data drift), de la relation entrée-vérité (concept drift) ou d'un fournisseur qui met à jour son modèle. Un SLI (indicateur de niveau de service) mesure disponibilité, latence, validité d'un JSON (format d'échange de données), ancrage ou coût ; un SLO (objectif de niveau de service) fixe une cible, le budget d'erreur est la marge autorisée et le burn rate sa vitesse de consommation. Le FinOps relie chaque euro à une valeur via cache versionné, disjoncteur et dégradation gracieuse ; la gouvernance fournit preuves et revues sous RGPD (protection des données) et AI Act.

## L'essentiel en 10 idées

1. **Commencer par la baseline.** Un modèle se justifie s'il bat une règle simple sur une métrique utile, à coût maîtrisé ; sinon, c'est un gadget.
2. **Un système d'IA est une chaîne.** Données, prompts, index, outils et fournisseurs dérivent : on surveille qualité, latence, coût et sécurité ensemble.
3. **La télémétrie est un produit.** Schémas stables, faible cardinalité et gouvernance valent mieux qu'un océan de logs.
4. **Détecter, c'est arbitrer.** On définit l'anomalie et son coût, puis on évalue sur des épisodes ; une alerte non actionnable détruit la confiance.
5. **Corréler n'est pas prouver.** Topologie, chronologie, gradient et contrefactuel transforment une hypothèse en cause probable, pas le service le plus bruyant.
6. **Un LLM propose, le code décide.** Schéma, citations, refus et politiques encadrent les sorties ; le prompt système n'est pas une sécurité.
7. **Le RAG se juge par étage.** Récupération (recall@k), classement, fidélité et citations se mesurent séparément : l'index périmé ou l'ACL explique souvent l'échec.
8. **Les données non fiables sont normales.** Un ticket ou un log peut contenir une injection indirecte ; on délimite les extraits et on casse la triade létale.
9. **Rien sans preuve ni retour arrière.** Golden set non contaminé, tranches, portes de qualité, canary et rollback complet sont le minimum.
10. **Fiabilité et coût se pilotent.** SLO composites, burn rate, coût unitaire, quotas, cache et dégradation gracieuse, avec des preuves gouvernées.

## Le modèle mental en une page

```text
Données & télémétrie (métriques, logs, traces, changements)
        │  qualité, schéma, cardinalité, confidentialité
        ▼
Détection d'anomalies ──► Corrélation / topologie ──► RCA avec preuves
        │                                                 │
        └──────────────► LLM / RAG / agent ◄─────────────┘
                         (contexte borné, citations)
                                  │
                    Garde-fous : schéma, ACL, PDP/PEP,
                    moindre agence, approbation, kill switch
                                  │
                                  ▼
                 Évaluation : golden set, recall@k, ancrage,
                 tranches, portes de qualité, juge calibré
                                  │
                                  ▼
                 MLOps : manifeste, shadow, canary, rollback,
                 dérive, observabilité qualité/latence/coût
                                  │
                                  ▼
                 SLO & FinOps & gouvernance : burn rate,
                 coût unitaire, registre des risques, preuves
```

Lisez-le de haut en bas pour suivre les signaux, puis de bas en haut pour voir les exigences qui redescendent sur chaque étage. Un incident se diagnostique en parcourant cette chaîne, pas en rejouant le prompt au hasard.

## Gestes et commandes réflexes

| Situation | Commande / action | Ce qu'on regarde | Piège |
|---|---|---|---|
| Avant de lancer un modèle | Comparer à une règle simple sur le même jeu | Précision, rappel, coût, latence de la baseline | Sauter la baseline et surestimer le gain |
| Contrôler la télémétrie | `python3 /tmp/telemetry_lab.py && python3 /tmp/telemetry_lab_check.py` | Schéma, doublons, valeurs manquantes, PII | Laisser secrets ou données personnelles dans les logs |
| Incident de latence ou d'erreur | `python3 /tmp/rca_lab.py` puis lire traces et changements | Chemin critique, temps propre, précédence du déploiement | Confondre corrélation et cause |
| Réponse RAG fausse | `python3 /tmp/rag_lab.py` et inspecter les citations | recall@k, provenance, extrait réellement fourni | Blâmer le LLM alors que la récupération a échoué |
| Nouvelle version de prompt ou modèle | `python3 /tmp/eval_gate.py` avant promotion | Portes de qualité par tranche, sécurité, coût | Se fier à la moyenne globale qui masque une tranche |
| Coût des tokens en hausse | Requêter tokens et coût par requête, regarder retries et cache | Tokens entrée/sortie, taux de cache, top consommateurs | Couper l'observabilité pour économiser |
| Agent en boucle ou action anormale | Activer le kill switch, révoquer les jetons, isoler | Journaux d'actions, outils appelés, arguments | Laisser tourner « pour voir » et aggraver l'exfiltration |
| Fuite de données ou index pollué | Isoler tenant/index, préserver les preuves, alerter sécurité | Périmètre touché, ACL, horodatage, accès | Supprimer les journaux et perdre les preuves |

## Erreurs fréquentes et corrections

| Erreur | Conséquence | Correction |
|---|---|---|
| Choisir un modèle sophistiqué sans baseline | Gain incertain, complexité et coût ajoutés | Mesurer d'abord la règle ou le processus humain sur le même jeu |
| Mettre `user_id` ou `order_id` en label | Explosion de cardinalité, mémoire et facture | Labels agrégés, identifiants dans les logs ou traces |
| Traiter le prompt système comme une sécurité | Injection, fuite ou action interdite | Politique exécutable côté code (PDP/PEP), moindre agence |
| Évaluer sur des cas utilisés pour régler le prompt | Scores optimistes, fausse confiance | Golden set protégé, held-out et tranches séparées |
| Déployer sans versionner prompt, index et politiques | Rollback impossible ou incomplet | Manifeste de release épinglant tous les composants |
| Alerter uniquement sur CPU ou tokens | Panne de qualité invisible | SLO sur disponibilité, latence, validité, ancrage, refus, coût |

## Ce qu'il faut savoir expliquer à l'oral

**Pourquoi un système d'IA est-il probabiliste ?** La même entrée peut donner des sorties différentes et plausibles sans être vraies ; il faut mesurer, valider et encadrer.

**Quelle différence entre corrélation et causalité ?** La corrélation constate une variation commune ; la causalité demande chronologie, mécanisme, gradient et test contrefactuel.

**Comment fonctionne un RAG et où échoue-t-il ?** Il récupère des chunks puis génère une réponse citée ; l'échec vient de l'ingestion, du chunking, de la recherche, du rerank ou de la génération.

**Pourquoi le prompt système ne protège-t-il pas ?** Il peut être divulgué ou contourné, et un contenu non fiable peut contenir une injection ; la sécurité repose sur du code déterministe.

**Que mesure recall@k, et que ne mesure-t-il pas ?** La part de questions où le bon document est dans les k premiers résultats ; pas la fidélité ni les citations.

**Que contient une porte de qualité ?** Des seuils sur un golden set non contaminé, des critères de sécurité bloquants, des tranches critiques et une comparaison appariée.

## Mini-scénario

1. **09 h 10 — Alerte qualité.** Le burn rate du SLO « 95 % des réponses RAG citées correctement en moins de 3 s » dépasse le seuil ; latence et citations valides se dégradent.
2. **09 h 12 — Déploiement suspect.** Un nouvel index documentaire a été publié à 09 h 00 ; le manifeste montre un changement de version d'index et de prompt.
3. **09 h 15 — Diagnostic retrieval.** Les traces montrent des chunks d'une ancienne version, le recall@k chute et des citations pointent vers des documents absents.
4. **09 h 20 — Confinement et preuves.** Retour au snapshot d'index précédent, arrêt des actions d'écriture de l'agent, journaux conservés et ACL vérifiées ; tout le manifeste est rollbacké.
5. **09 h 25 — Vérification.** Les garde-fous repassent au vert, les utilisateurs sont informés, et le postmortem du lendemain ajoute une porte recall@k et ACL avant publication d'index.

## Si vous ne retenez que cinq choses

1. **Une baseline et un jeu d'évaluation crédible valent mieux qu'un modèle impressionnant sans preuve.**
2. **Un système d'IA est une chaîne : on surveille qualité, latence, coût et sécurité ensemble.**
3. **Le LLM propose, le code valide et décide : schéma, ACL, politiques, moindre agence et approbation humaine.**
4. **Un RAG se mesure étage par étage, et une réponse doit être ancrée dans des sources vérifiables.**
5. **Rien ne se déploie sans version, porte de qualité, canary, observabilité et rollback complet.**
