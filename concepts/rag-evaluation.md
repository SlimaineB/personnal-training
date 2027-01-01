# LLM, RAG et évaluation

## Comprendre

Un **LLM** génère du texte à partir d'un contexte. Sans contexte pertinent, il peut inventer ; le **RAG** (*Retrieval-Augmented Generation*) consiste à récupérer des documents ou des données de l'entreprise puis à les fournir au modèle pour répondre avec des sources.

Un système RAG n'est pas un modèle : c'est une chaîne d'ingénierie. La qualité dépend autant de l'indexation, de la recherche, du découpage, du filtrage d'accès et de l'évaluation que du modèle choisi. Une réponse fluide mais non fondée est plus dangereuse qu'un échec explicite.

## Maîtriser

- Découper les documents en unités cohérentes, conserver les métadonnées et les droits d'accès ; filtrer avant la génération, pas après.
- Évaluer séparément la récupération (rappel, précision) et la génération (fidélité aux sources, refus, format).
- Construire un jeu d'évaluation reproductible avec cas réels, questions pièges et absence de réponse attendue.
- Borner les prompts, imposer des citations, gérer les timeouts et les coûts, journaliser les traces sans fuiter de secrets.
- Prévoir garde-fous : injection de prompt, accès aux outils, actions à impact, approbation humaine.

## Approfondir

Le chunking naïf par taille fixe coupe les tableaux et les procédures ; préférez la structure du document et des métadonnées riches. La recherche hybride (lexicale + vectorielle) et le reranking améliorent souvent le rappel et la précision, au prix de la latence. Les évaluations par LLM juge doivent être calibrées sur des exemples humains et complétées par des tests déterministes. Pour les agents, la surface de risque augmente avec les outils : moindre privilège, confirmation des actions irréversibles, journalisation et limites de boucle. Enfin, mesurez le coût par requête, la latence de bout en bout et la qualité dans le temps ; un modèle ou un index qui change peut dégrader silencieusement le système.
