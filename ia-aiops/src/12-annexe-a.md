# Annexe A : Glossaire

<!-- ESSENTIEL:DEBUT -->
## En bref

Ce chapitre (Annexe A : Glossaire) complète le cours : il précise le cadre, les règles ou les ressources utiles.

## Parcours du chapitre

- Lisez le détail ci-dessous pour les exemples, les tableaux et les références.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
| Terme | Définition opérationnelle |
|---|---|
| **AIOps** | Usage de l'IA pour améliorer l'exploitation (détection, corrélation, diagnostic, prévision, triage) et/ou exploitation des systèmes d'IA eux-mêmes. Le modèle assiste la décision ; les actions critiques restent bornées et gouvernées. |
| **AI Act** | Règlement européen sur l'intelligence artificielle, organisé par niveaux de risque (pratiques interdites, haut risque, transparence, modèles à usage général) avec un calendrier progressif ajusté par l'AI Omnibus et des actes d'exécution. Vérifier le droit applicable à la date du déploiement ; ce n'est pas un avis juridique. |
| **AI-BOM** | Inventaire des composants d'un système d'IA : modèle, poids, datasets, adaptateurs, prompts, index, bibliothèques, outils et serveurs MCP, avec versions, sources et hashes. Base de la réponse aux incidents supply chain. |
| **AIPD / DPIA** | Analyse d'impact relative à la protection des données, exigée par le RGPD lorsque le traitement est susceptible d'engendrer un risque élevé pour les droits et libertés. Documente nécessité, proportionnalité, risques et mesures. |
| **Anomalie** | Écart par rapport à un comportement attendu qui justifie une investigation ou une action. Peut être ponctuelle, contextuelle, collective ou une rupture de niveau ; sa définition dépend du contexte et du coût des erreurs. |
| **Baseline** | Comportement de référence appris sur une période propre ou défini par un SLO, servant à comparer une observation. Pour un signal saisonnier, la baseline doit intégrer le cycle (heure, jour, semaine). |
| **Blue/green** | Déploiement sur deux environnements complets avec bascule du trafic de l'un à l'autre et retour arrière rapide. Coûteux mais simple pour les tests de fumée et les migrations. |
| **Budget d'erreur** | Part d'échec autorisée par un SLO sur une période : `(1 - SLO) × période`. Exemple : 99,9 % sur 30 jours ≈ 43,2 minutes d'indisponibilité. |
| **Burn rate** | Vitesse de consommation du budget d'erreur : `taux d'échec observé / (1 - SLO)`. Un burn de 10× consume le budget dix fois plus vite que prévu ; on combine une fenêtre courte et une fenêtre longue. |
| **Canary** | Exposition d'une petite part du trafic à une nouvelle version, avec surveillance de garde-fous et rollback automatique ou humain si un seuil est franchi. |
| **Cardinalité** | Nombre de combinaisons de labels d'une métrique. Les identifiants (`user_id`, `request_id`, URL complète) créent une explosion de séries ; les placer dans les logs/traces, pas dans les labels. |
| **Chunking** | Découpage des documents en unités indexables pour un RAG, idéalement selon la structure (titres, sections), avec chevauchement modéré et conservation des métadonnées de provenance. |
| **Citation** | Référence vérifiable d'une affirmation à une source (identifiant de document, section). La précision exige que la source existe et soutienne l'affirmation, pas seulement qu'un identifiant soit présent. |
| **Concept drift** | Changement de la relation entre entrées et vérité (par exemple un runbook obsolète ou un comportement d'utilisateur nouveau), même si la distribution des entrées semble stable. |
| **Contamination** | Fuite d'exemples d'évaluation dans les données d'entraînement, les prompts ou les décisions de réglage, qui rend les scores optimistes. À limiter par un jeu *held-out* non consulté et des cas frais. |
| **Data drift** | Changement de distribution des entrées (trafic, routes, langue, versions, charges) par rapport à la période d'apprentissage. À surveiller par agrégats et par tranche. |
| **Dégradation gracieuse** | Réduction contrôlée des fonctionnalités en cas de panne ou de saturation : mode lecture seule, réponse extractive, file limitée, désactivation des actions d'écriture, message explicite. |
| **Dérive de fournisseur** | Changement de modèle, de version ou de comportement chez un fournisseur externe, susceptible de modifier les réponses, la latence ou les coûts sans changement de votre code. Épingler les versions et tester. |
| **Embedding** | Vecteur dense représentant un texte, une image ou un document. Les embeddings sont des données dérivées, potentiellement inversables ou permettant des inférences ; ils doivent être protégés et supprimés avec la source. |
| **Épisode (alerte)** | Groupe d'alertes consécutives fusionnées en un événement. La précision par épisode complète la précision point par point pour un incident long. |
| **Faithfulness / ancrage** | Propriété d'une réponse dont chaque affirmation est soutenue par les sources fournies. Différente de l'exactitude (bonne réponse) et de la pertinence (réponse à la question). |
| **FinOps** | Discipline de pilotage du coût par la valeur : mesure du coût unitaire, budgets, prévisions, optimisation et responsabilisation. Pour l'IA : tokens, GPU, index, outils, observabilité et coûts humains. |
| **Golden set** | Jeu d'évaluation de référence, versionné, représentatif et protégé de la contamination, contenant cas fréquents, rares, difficiles, sans réponse et adversariaux. |
| **Injection indirecte** | Instructions malveillantes contenues dans une donnée que le modèle lit (document, ticket, log, page, sortie d'outil), par opposition à l'injection directe de l'utilisateur. Défense architecturale obligatoire. |
| **LLM-as-judge** | Utilisation d'un LLM pour noter des réponses selon une rubrique. Sujet à des biais (position, longueur, auto-préférence, sévérité) ; exige une calibration sur des annotations humaines et un usage borné. |
| **Lethal trifecta** | Combinaison accès à des données privées + traitement de contenu non fiable + capacité de communication sortante, qui rend une exfiltration possible via un agent. Casser au moins une des trois propriétés. |
| **MAD** | Écart absolu médian (`median(|x - médiane|)`). Avec la médiane, il forme un z-score robuste `0,6745 × (x - médiane) / MAD`, résistant aux valeurs extrêmes. |
| **MCP** | *Model Context Protocol* : standard de connexion d'agents à des outils et ressources. À traiter comme une dépendance de confiance (identité, permissions, version, signature, audit). |
| **MLOps / LLMOps** | Pratiques de livraison et d'exploitation des systèmes ML/LLM : versionnement des données, modèles, prompts, index et politiques, évaluation, déploiement progressif, observabilité, rollback et réentraînement. |
| **Moindre agence** | Principe de n'accorder à un agent que les outils, permissions et autonomie strictement nécessaires à sa tâche. Un agent qui résume n'a pas besoin de shell ; un agent qui propose n'a pas besoin de fusionner. |
| **Point de défaillance / porte de qualité** | Critère bloquant ou seuil en CI/CD (sécurité, schéma, qualité, coût, latence) qu'une version doit respecter avant promotion. Les cas de sécurité dangereux sont généralement bloquants sans compensation par la moyenne. |
| **PDP / PEP** | Point de décision et point d'application des politiques : composants de code entre le modèle et les outils qui valident arguments, identité, portée et action, puis autorisent, refusent ou demandent une approbation. |
| **Prompt injection** | Tentative de détourner le comportement du modèle en insérant des instructions dans une entrée. Les filtres d'entrée réduisent le bruit mais ne garantissent rien ; la politique côté code et la limitation des effets de bord sont déterminantes. |
| **Prompt système** | Instructions de plus haut niveau données au modèle. Ce n'est pas un stockage de secrets et il peut être divulgué ou contourné ; il ne remplace pas une politique exécutable. |
| **RAG** | *Retrieval-Augmented Generation* : récupération de documents pertinents puis génération d'une réponse ancrée dans ces documents, avec citations. La qualité se décompose en récupération et génération. |
| **RCA** | *Root Cause Analysis* : démarche structurée pour identifier la cause probable d'un incident à partir de symptômes, chronologie, topologie et changements, avec preuves et tests de confirmation. |
| **Recall@k** | Proportion de requêtes pour lesquelles le document attendu apparaît dans les k premiers résultats. Mesure la récupération, pas la qualité de la réponse générée. |
| **Rerank** | Réordonnancement des candidats récupérés par un modèle plus précis (souvent plus coûteux), après une première recherche lexicale/vectorielle. |
| **Rollback** | Retour à une version antérieure stable d'un modèle, prompt, index, politique ou configuration. Doit être testé et couvrir tous les composants couplés, pas seulement le modèle. |
| **SLO / SLI** | Objectif de niveau de service (cible) et indicateur de niveau de service (mesure). Pour l'IA : disponibilité, latence, validité, ancrage, refus correct, qualité métier, coût, sécurité. |
| **Shadow** | Exécution d'une nouvelle version en parallèle du trafic réel, sans réponse visible à l'utilisateur, pour comparer avant exposition. Coûteuse et sensible aux données ; limiter l'échantillon et les permissions. |
| **Span / trace** | Un span représente une opération (durée, statut, attributs, parent) ; une trace est l'arbre des spans d'une requête. Le temps propre d'un span est sa durée moins celle de ses enfants. |
| **Thermomètre de risque / registre** | Tableau des risques d'un système : scénario, impact, probabilité, contrôles, efficacité testée, risque résiduel, propriétaire, échéance et preuve. |
| **Tool calling** | Capacité d'un modèle à produire un nom d'outil et des arguments structurés que le système valide et exécute. Le modèle propose ; le code décide et exécute. |
| **Tranche (slice)** | Sous-population d'évaluation (tenant, région, langue, version, niveau de risque). Les moyennes globales peuvent masquer une dégradation sur une tranche critique. |
<!-- DETAIL:FIN -->
