# Version condensée — IA & AIOps en pratique

Lecture 5 minutes. Chaque idée renvoie à la section complète correspondante.

## L'essentiel en 7 idées

### 1. Commencer par une baseline

Une baseline est une référence simple (règle, seuil, recherche textuelle ou humain) mesurée avant tout modèle. Un LLM (Large Language Model, grand modèle de langage) ne se justifie que s'il la bat sur la métrique utile, à coût maîtrisé, et on compare précision, rappel, latence et coût sur le même jeu. On évalue sur un golden set versionné dont une partie tenue de côté évite la contamination.

[Approfondir : cadrer un cas d'usage et une baseline →](cours-complet.html#14-atelier-cadrer-un-cas-dusage-et-definir-une-baseline)

### 2. Observabilité et cardinalité

Une métrique est une valeur horodatée, un log un événement structuré et une trace l'arbre des opérations d'une requête. La cardinalité est le nombre de combinaisons de labels ; mettre `user_id` en label crée des millions de séries et fait exploser coût et requêtes. On garde des labels agrégés et on déplace les identifiants vers logs et traces, où on peut les rechercher ponctuellement.

[Approfondir : cardinalité, schéma et qualité →](cours-complet.html#22-cardinalite-schema-et-qualite)

### 3. Une détection d'anomalies robuste

Une anomalie est un écart au comportement attendu qui mérite investigation. On privilégie la médiane et le MAD (écart absolu médian) plutôt que la moyenne, avec saisonnalité et lissage EWMA (moyenne mobile exponentiellement pondérée). On évalue sur des épisodes avec précision et rappel, et une alerte non actionnable détruit la confiance dans le système.

[Approfondir : méthodes statistiques robustes →](cours-complet.html#32-methodes-statistiques-robustes)

### 4. Corréler avant de conclure

La corrélation constate que deux signaux varient ensemble sans prouver la causalité. La RCA (Root Cause Analysis, analyse de cause racine) croise topologie des services, chronologie, changement candidat, gradient d'exposition et test contrefactuel comme un rollback, en conservant les preuves et en vérifiant le déploiement le plus récent. On cherche une cause probable et démontrée, pas le service le plus bruyant.

[Approfondir : corrélation temporelle et causalité →](cours-complet.html#42-correlation-temporelle-et-causalite)

### 5. RAG : récupérer avant de générer

Un RAG (Retrieval-Augmented Generation, génération augmentée par la récupération) découpe les documents en chunks, les encode en embeddings et retrouve les passages utiles avant de faire répondre le modèle. On mesure séparément le recall@k (bon document dans les k premiers résultats), le classement et l'ancrage des citations. Une ACL (liste de contrôle d'accès) mal appliquée ne se corrige pas par un meilleur prompt : l'index et le découpage sont souvent la cause réelle d'une réponse fausse.

[Approfondir : RAG, récupérer avant de générer →](cours-complet.html#52-rag-recuperer-avant-de-generer)

### 6. Agents : le code décide

Un agent boucle entre modèle, choix d'outil, exécution et observation, et le tool calling produit des arguments structurés. MCP (Model Context Protocol) standardise la connexion aux outils, sans dispenser de valider leurs arguments, et l'on applique la moindre agence en validant chaque action par des politiques avant exécution. Face à une injection de prompt, directe ou cachée dans un document, on évite de réunir données privées, contenu non fiable et capacité de sortie.

[Approfondir : agents, outils et MCP →](cours-complet.html#53-agents-outils-et-mcp)

### 7. SLO, FinOps et rollback

Les MLOps et LLMOps versionnent modèle, données, prompts, index et politiques dans un manifeste de release. On déploie en shadow, canary ou blue/green avec rollback complet. Un SLI (indicateur de niveau de service) mesure disponibilité, latence, validité, ancrage ou coût ; un SLO fixe la cible et le budget d'erreur pilote la fiabilité et le FinOps, avec cache versionné, disjoncteur et dégradation gracieuse pour relier chaque euro à une valeur.

[Approfondir : des SLO adaptés à l'IA →](cours-complet.html#92-des-slo-adaptes-a-lia)

## Les 5 pièges à éviter

- Choisir un modèle sophistiqué sans baseline ni coût comparé.
- Mettre un identifiant unique en label de métrique.
- Tenir le prompt système pour une barrière de sécurité.
- Évaluer sur les cas utilisés pour régler le prompt : golden set contaminé.
- Déployer sans versionner index, prompts et politiques, rendant le rollback incomplet.

## Si vous ne retenez que cinq choses

- Baseline et golden set crédible avant tout modèle.
- Une chaîne d'IA se surveille en qualité, latence, coût et sécurité.
- Le LLM propose, le code valide et décide.
- Un RAG se mesure étage par étage.
- Rien sans manifeste, porte de qualité, canary et rollback.
