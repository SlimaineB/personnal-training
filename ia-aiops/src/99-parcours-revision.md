# Parcours de révision : ia-aiops

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Comment consolider tout le cours en une lecture active, sans relire chaque page, tout en sachant retrouver la preuve ou le mécanisme précis ?

## 2. L'intuition

Relisez d'abord les dix idées, puis revenez sur les mécanismes et les mesures qui les justifient.

## 3. La construction mentale

1. **La baseline d'abord** : un modèle ou un LLM ne se justifie que s'il bat une référence simple sur un jeu représentatif, à latence et coût acceptables.
2. **La télémétrie est un produit** : métriques, logs et traces se complètent ; bornez la cardinalité, agrégez avant les quantiles et gouvernez la qualité dès la collecte.
3. **Une anomalie est un écart qui mérite une action** : contextualisez par la saisonnalité et la charge, utilisez médiane, MAD, EWMA et CUSUM, puis regroupez en épisodes.
4. **Corrélation n'est pas causalité** : dater, cartographier la topologie, isoler le temps propre, chercher un gradient et un test contrefactuel comme le rollback.
5. **Un RAG se mesure étage par étage** : récupération (recall@k, MRR), classement, fidélité aux sources, refus correct et sécurité ; le prompt n'est pas une barrière.
6. **Le LLM propose, le code décide** : validez schémas et arguments, appliquez la moindre agence, cassez le trifecta létal et traitez le contenu récupéré comme non fiable.
7. **Tout le système est versionné** : code, données, modèle, prompt, index, configuration et politiques dans un manifeste pour permettre un rollback atomique.
8. **Déployez progressivement** : shadow, canary, blue/green ou A/B avec des critères écrits, un volume minimal, des garde-fous de qualité et un plan de retour arrière testé.
9. **La confiance se mesure et se porte** : jeu tenu à l'écart, métriques par strate, incertitude, portes de non-régression, SLO adaptés à l'IA et coût unitaire suivi.
10. **La gouvernance est un système vivant** : inventaire, rôles et portes, risque résiduel accepté avec propriétaire et échéance, preuves testées et exercices d'incident réguliers.

## 4. Le mécanisme réel

Pour consolider ce condensé en deux à quatre heures, découpez la lecture en quatre séances et alternez lecture active et restitution. La première séance couvre le cadrage, la télémétrie et la détection (chapitres 1 à 3) : relisez les définitions, puis expliquez à voix haute la différence entre baseline, cardinalité et épisode d'alerte. La deuxième séance traite la causalité et les applications LLM (chapitres 4 et 5) : entraînez-vous à formuler deux hypothèses concurrentes pour une panne imaginaire et à distinguer recall@k, MRR et fidélité. La troisième séance aborde la mise en production et la confiance (chapitres 6 à 8) : versionnez mentalement un manifeste de release, puis énumérez les trois maillons du trifecta létal et les contrôles d'ACL. La quatrième séance couvre l'exploitation et la gouvernance (chapitres 9 et 10) : calculez un budget d'erreur et un burn rate, puis remplissez un mini registre de risque.

| Séance | Chapitres | Durée indicative | Exercice de restitution |
|---|---|---|---|
| 1 | 1 à 3 | 60 minutes | Rédiger une fiche de cadrage et un calcul de cardinalité |
| 2 | 4 et 5 | 45 minutes | Formuler deux hypothèses de RCA et un flux RAG évalué |
| 3 | 6 à 8 | 60 minutes | Décrire un manifeste, un canary et un test d'injection |
| 4 | 9 et 10 | 45 minutes | Calculer un SLO, un burn rate et un risque résiduel |

Complétez par une séance de rappel espacé quelques jours plus tard, sans relire : répondez aux questions du quiz et refaites mentalement les schémas. Les liens « Approfondir » du texte mènent aux sections complètes et aux ateliers ; utilisez-les pour les notions que vous n'avez pas su restituer. Si vous préparez un entretien ou un projet réel, appliquez chaque chapitre à votre propre système : votre baseline, vos métriques, votre index, votre manifeste et votre registre. La compétence se vérifie sur un cas concret, pas sur la mémorisation seule.

## 5. L'application

- Refaire les TP et les ateliers du cours en cachant les corrigés.
- Produire une fiche d'une page : définitions, ordres de grandeur, commandes réflexes et pièges.
- Répondre aux quiz des chapitres puis à l'examen final sans relire.

## 6. La vérification

- [ ] Je peux expliquer sans notes : **La baseline d'abord**.
- [ ] Je peux expliquer sans notes : **La télémétrie est un produit**.
- [ ] Je peux expliquer sans notes : **Une anomalie est un écart qui mérite une action**.
- [ ] Je peux expliquer sans notes : **Corrélation n'est pas causalité**.
- [ ] Je peux expliquer sans notes : **Un RAG se mesure étage par étage**.
- [ ] Je peux expliquer sans notes : **Le LLM propose, le code décide**.
- [ ] Je peux expliquer sans notes : **Tout le système est versionné**.
- [ ] Je peux expliquer sans notes : **Déployez progressivement**.
- [ ] Je peux expliquer sans notes : **La confiance se mesure et se porte**.
- [ ] Je peux expliquer sans notes : **La gouvernance est un système vivant**.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->

<!-- DETAIL:FIN -->
