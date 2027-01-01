# Module 7 : Évaluation, confiance et portes de qualité

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Un score ne vaut rien sans instrument de mesure fiable. Ce chapitre montre comment construire un jeu d'évaluation crédible, choisir les bonnes métriques selon la tâche, quantifier l'incertitude, puis transformer ces mesures en portes de qualité qui bloquent réellement les régressions.

## 2. L'intuition

> **À retenir** : mesurez sur un jeu représentatif, versionné et tenu à l'écart, par strate et avec incertitude ; jugez les modèles sur des métriques liées au coût d'erreur ; transformez les critères en portes automatiques qui bloquent sur la sécurité et les segments, pas seulement sur une moyenne.

## 3. La construction mentale

![Carte du chapitre : Module 7 : Évaluation, confiance et portes de qualité](assets/parcours/07-evaluation-confiance-qualite.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **7.1 Construire un jeu d'évaluation crédible**
- **7.2 Choisir les métriques : classification, génération, sécurité**
- **7.3 Incertitude, taille d'échantillon et comparaison appariée**
- **7.4 Portes de qualité et évaluation en ligne**
- **7.5 La suite de non-régression**

## 4. Le mécanisme réel

### 7.1 Construire un jeu d'évaluation crédible

Une **évaluation** n'est pas une impression : c'est une mesure sur un jeu de données représentatif, avec des questions, des réponses attendues et des critères explicites. Le **jeu d'évaluation** doit couvrir les cas normaux, les cas limites, les questions sans réponse et les tentatives d'injection. Chaque cas est une **unité d'évaluation** claire : requête, conversation, ticket, session ou document. Définir l'unité évite de compter deux fois le même incident ou de diluer un cas critique dans un grand lot de requêtes faciles.

Deux jeux distincts sont nécessaires : un jeu de développement pour itérer sur le prompt ou le modèle, et un jeu **tenu à l'écart** (*held-out*) utilisé pour mesurer la généralisation. La **contamination** survient quand des cas d'évaluation ont servi à écrire les prompts, choisir le modèle ou régler les seuils : le score grimpe artificiellement et masque les régressions. Il faut donc versionner les jeux, tracer leur provenance et séparer physiquement les exemples de développement des exemples de test. Idéalement, les cas critiques sont rédigés avant de voir les réponses du système.

Les **strates** (*slices*) sont aussi importantes que la moyenne. Un système peut réussir à 92 % globalement tout en échouant à 40 % sur les tickets de langue rare ou sur un tenant particulier. On découpe donc par segment pertinent : langue, type de demande, niveau de risque, ancienneté du client, présence de données sensibles. Un jeu de 500 cas dont seulement 10 représentent un segment critique ne permet pas de conclure sur ce segment ; il faut prévoir un nombre minimal de cas par strate.

La qualité des annotations compte. Le **kappa de Cohen** mesure l'accord entre annotateurs corrigé de l'accord dû au hasard : un kappa faible révèle une rubrique ambiguë même quand l'accord brut semble bon. Avant d'automatiser, on rédige une grille de notation claire, on forme les annotateurs et on mesure leur accord sur un échantillon commun. Un jeu d'évaluation dont les réponses attendues sont contestées produit des décisions arbitraires.

En pratique, on tient une matrice de couverture qui croise les catégories d'usage et les types de difficulté : cas fréquent, cas rare, cas ambigu, cas sans réponse, cas adversarial, cas multilingue ou multi-tenant. Une case vide signale un angle mort, pas une absence de risque. On note aussi la provenance de chaque cas (incident réel, ticket, scénario rédigé, document public) et l'on garde une représentation suffisante des cas anciens pour détecter les régressions. Un jeu trop petit pour une strate critique se complète par des cas ciblés plutôt que par des moyennes rassurantes.

Un bon jeu d'évaluation ressemble à une bibliothèque de tests vivante : chaque anomalie rencontrée en production y ajoute un cas, chaque nouvelle politique y ajoute un scénario, et chaque version du jeu est conservée pour interpréter les scores passés. Cette traçabilité permet de répondre à la question « pourquoi ce score a-t-il changé ? » sans reconstituer le passé de mémoire.

### 7.2 Choisir les métriques : classification, génération, sécurité

Pour un classifieur, on regarde la **précision** (part des positifs prédits qui sont vrais), le **rappel** (part des positifs réels détectés), le **F1** (moyenne harmonique des deux), la **matrice de confusion** et la performance par segment. L'**AUC-PR** (aire sous la courbe précision-rappel) est plus informative que la courbe ROC quand les positifs sont rares, ce qui est fréquent en détection d'incidents ou de fraude. Un exemple : 100 incidents sur 10 000 tickets, un modèle qui en signale 200 dont 80 vrais donne une précision de 0,40 et un rappel de 0,80. L'exactitude globale, elle, serait supérieure à 98 % même si le modèle ne trouvait rien, ce qui illustre pourquoi elle trompe.

La **calibration** et le score de **Brier** complètent le classement. Un score de 0,8 doit correspondre à environ 80 % de cas vrais dans la population cible ; sinon un seuil de décision basé sur ce score est dangereux. On mesure la calibration par tranches de score et on la corrige (Platt, isotonique) sur la validation, puis on vérifie sur le test. Pour un système génératif, on évalue l'exactitude, la **fidélité aux sources** (*faithfulness* ou ancrage), la complétude, le respect du format, la pertinence et la sécurité. On ajoute des cas « sans réponse » pour mesurer le **refus correct** et des cas piégés pour mesurer le refus d'obéir à une instruction malveillante.

Le **LLM-as-judge** consiste à faire noter des réponses par un modèle. C'est rapide et utile pour passer à l'échelle, mais il introduit des biais connus : préférence pour la réponse la plus longue, pour le premier présenté, pour un style confiant. Il faut l'étalonner sur des annotations humaines, mesurer son accord, le tester sur des paires connues et l'utiliser avec prudence pour les décisions sensibles. Un juge non étalonné transforme une évaluation en simple opinion supplémentaire.

| Tâche | Métriques principales | Piège fréquent |
|---|---|---|
| Classification | Précision, rappel, F1, AUC-PR par strate | Exactitude sur classes déséquilibrées |
| Scoring probabiliste | Calibration, Brier | Seuil réglé sans vérifier la calibration |
| Génération | Exactitude, ancrage, complétude, format | Juger seulement la fluidité |
| Refus | Refus corrects, erreurs de refus | Ne pas tester les questions sans réponse |
| Sécurité | Taux d'injection réussie, fuites, actions interdites | Moyenner au lieu d'exiger zéro |

### 7.3 Incertitude, taille d'échantillon et comparaison appariée

Un score seul ne dit pas s'il est précis. Un résultat de 90 % sur 20 exemples a un intervalle de confiance très large, de l'ordre de plus ou moins 13 points, alors qu'un résultat proche sur 2 000 exemples est estimé à environ plus ou moins 1 point. L'**intervalle de Wilson** donne des bornes fiables pour un taux, même avec de petits effectifs ; le **bootstrap** rééchantillonne les cas pour estimer l'incertitude d'une métrique plus complexe. Sans ces bornes, une différence de deux points entre deux versions peut n'être que du bruit.

La **comparaison appariée** est plus puissante et plus honnête : on évalue deux versions sur exactement les mêmes cas et on compte les cas où A gagne, où B gagne et où ils sont à égalité. Comparer la moyenne de A sur un jeu et la moyenne de B sur un autre mélange l'effet du modèle et l'effet des cas. Un exemple : A obtient 85 % et B 87 % sur deux jeux différents ; la différence est ininterprétable. Sur un même jeu de 300 cas, si B gagne sur 30 cas et A sur 12, le gain est plus crédible, même s'il faut encore vérifier l'intervalle de confiance et la signification pratique.

Deux dérives méthodologiques guettent l'évaluateur. Le **p-hacking** consiste à changer de jeu, de seuil ou de métrique jusqu'à obtenir un résultat favorable : il transforme le bruit en décision. Il faut donc fixer les critères avant de regarder les résultats et les documenter. L'autre consiste à optimiser une métrique au détriment du besoin réel : un taux de refus élevé améliore la sécurité apparente en refusant toutes les questions ; un rappel parfait s'obtient en alertant sur tout. Les métriques se lisent toujours ensemble et par strate.

### 7.4 Portes de qualité et évaluation en ligne

Une **porte de qualité** (*gate*) est une règle automatique qui accepte ou rejette une version. Elle doit être décidée à l'avance et intégrée à la chaîne d'intégration : par exemple, aucune régression de sécurité (fuite, action interdite), aucun segment critique sous un seuil, aucune baisse globale significative, schéma de sortie valide à 100 %, latence et coût dans l'enveloppe. La porte ne doit pas se contenter de regarder la moyenne : une moyenne stable peut cacher la panne d'une strate entière, ou un taux global de réponses valides peut masquer des citations inventées.

L'évaluation **hors ligne** ne remplace pas l'observation **en ligne**. En production, on collecte le feedback utilisateur, le taux de corrections, les incidents, les refus, les citations invalides, les réclamations et les résultats d'A/B tests. L'évaluation en ligne détecte des dérives que le jeu statique ne voit pas : nouvelles requêtes, nouveaux documents, changement de comportement. On peut aussi prévoir une file d'évaluation humaine sur un échantillon aléatoire, avec une grille et une périodicité définies.

La confiance vient de la combinaison de preuves : données, métriques, revue humaine, surveillance et capacité à expliquer une décision. Une porte de qualité qui échoue doit produire un rapport lisible indiquant quel cas a régressé et pourquoi, sinon l'équipe la contournera. Les tolérances et les seuils sont versionnés avec le jeu de tests : les modifier est un changement en soi, qui doit être revu. Enfin, un système qui n'a jamais été évalué sur des cas adversariaux ou sans réponse ne devrait pas dépasser le stade pilote.

### 7.5 La suite de non-régression

Le TP 5 construit une suite de cas versionnés et une porte de non-régression. Chaque cas contient une entrée, une réponse attendue ou une rubrique, et éventuellement une strate. À chaque release, la suite est rejouée, les métriques sont comparées à la version de référence, et la porte échoue si une condition est violée. Le rapport doit montrer les gains, les pertes, les cas nouvellement en échec et la comparaison appariée. Un score agrégé sans liste de cas en échec n'est pas exploitable.

Une suite utile grandit à partir des incidents : chaque bug reproduit devient un cas de test, chaque injection connue devient un scénario adversarial, chaque question sans réponse devient un test de refus. On évite ainsi de recréer les mêmes défauts. Il faut aussi nettoyer périodiquement les cas obsolètes, car un jeu qui n'évolue plus avec les usages finit par mesurer le passé. La version du jeu fait partie du manifeste de release : comparer deux scores obtenus sur deux versions différentes du jeu n'a pas de sens.

Les pièges sont connus : contamination du jeu par le réglage, évaluation uniquement sur la moyenne, juge automatique non étalonné, seuils modifiés après avoir vu les résultats, absence de test sur les cas sans réponse, et oubli des tests de sécurité dans la porte. Un exemple de porte réaliste : « échec si une action interdite est observée, si le rappel d'une strate critique baisse de plus de 2 points, si le taux de citations valides descend sous 95 %, ou si le coût médian dépasse le budget ». Ces règles sont simples, automatiques et opposables.

## 5. L'application

**Objectifs du chapitre**

- Construire un jeu d'évaluation représentatif, versionné et séparé des données de développement.
- Évaluer un système IA avec des métriques adaptées : classification, calibration, fidélité aux sources, citations, refus, sécurité, latence et coût.
- Utiliser un LLM juge avec prudence : rubrique, biais, accord inter-annotateurs, revue humaine et échantillonnage.
- Interpréter les écarts avec incertitude et tailles d'échantillon ; éviter les conclusions sur un mini-lot.
- Mettre en place des portes de non-régression en CI et une évaluation en ligne, avec un TP exécutable.

**Mise en pratique guidée**

- **7.4 TP 5 : Suite d'évaluation et portes de non-régression** — exécuter une suite reproductible de cas RAG, calculer les scores par tranche, détecter une régression et comprendre les limites d'une vérification par mots-clés.

## 6. La vérification

1. Pourquoi un jeu d'évaluation consulté pendant le développement perd-il sa valeur de mesure ?
2. Quelle différence entre exactitude, fidélité aux sources et précision des citations ?
3. Pourquoi un LLM juge a-t-il besoin d'être calibré sur des annotations humaines ?
4. Pourquoi un score de 0 sur 100 cas ne prouve-t-il pas l'absence de faille critique ?
5. Pourquoi une porte de non-régression doit-elle inclure des seuils par tranche en plus du score global ?

<details>
<summary>Réponses</summary>

1. Parce que les prompts, seuils et choix de modèle ont été adaptés à ces cas : le score devient optimiste. Il faut un jeu *held-out* non consulté et des cas frais pour mesurer la généralisation.
2. L'exactitude compare la réponse à une référence ; la fidélité vérifie que chaque affirmation est soutenue par les extraits fournis ; la précision des citations vérifie que la source citée existe et soutient réellement l'affirmation. Une réponse peut être fidèle à un mauvais document ou citer une source hors sujet.
3. Parce qu'il a des biais systématiques (position, longueur, auto-préférence, sévérité) et que « bon » dépend de la tâche. La calibration sur des cas annotés mesure l'accord et permet de détecter les dérives ; pour les décisions critiques, l'humain reste décideur.
4. Parce que l'échantillon est fini : si la vraie fréquence est de 1 %, la probabilité de n'en voir aucun sur 100 cas est d'environ 37 %. Pour les événements rares et graves, il faut dimensionner le test, faire du red teaming et traiter toute occurrence comme bloquante.
5. Parce que la moyenne peut rester stable ou progresser alors qu'un segment critique (paiement, sécurité, un tenant) se dégrade fortement. Les seuils par tranche protègent les populations à risque et rendent la régression visible.

</details>

> **À retenir**
>
> - **Un jeu d'évaluation est un actif** : représentatif, versionné, protégé de la contamination, mis à jour par les incidents.
> - **Séparez les couches** : récupération, exactitude, fidélité, citations, refus, sécurité, latence et coût ; les moyennes cachent les tranches.
> - **Portes de qualité** : bloquants absolus, seuils par tranche, incertitude et évaluation en ligne ; un LLM juge est un outil calibré, pas une vérité.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Construire un jeu d'évaluation représentatif, versionné et séparé des données de développement.
> - Évaluer un système IA avec des métriques adaptées : classification, calibration, fidélité aux sources, citations, refus, sécurité, latence et coût.
> - Utiliser un LLM juge avec prudence : rubrique, biais, accord inter-annotateurs, revue humaine et échantillonnage.
> - Interpréter les écarts avec incertitude et tailles d'échantillon ; éviter les conclusions sur un mini-lot.
> - Mettre en place des portes de non-régression en CI et une évaluation en ligne, avec un TP exécutable.

**Durée** : 4 h · **Prérequis** : modules 1 à 6 · **TP associé** : TP 5.

## 7.0 Comprendre les concepts

Une **évaluation** n'est pas une impression : c'est une mesure sur un jeu de données représentatif, avec des questions, des réponses attendues et des critères explicites. Pour un classifieur, on regarde précision, rappel, F1, matrice de confusion et performance par segment ; pour une génération, on peut évaluer exactitude, fidélité aux sources, complétude, format et sécurité, avec une grille claire. Un **LLM-as-judge** peut aider à passer à l'échelle, mais il doit être étalonné sur des annotations humaines, testé pour ses biais (ordre, longueur, style) et utilisé avec prudence pour les décisions sensibles.

Un jeu d'évaluation doit couvrir les cas normaux, les cas limites, les questions sans réponse et les tentatives d'injection. Il faut séparer développement et test pour éviter de surapprendre aux exemples, et mesurer l'**incertitude** : un score sur 20 exemples n'a pas la même valeur qu'un score sur 2 000, et un intervalle de confiance ou un bootstrap donne une idée de la précision. Les **portes de qualité** définissent ce qui est acceptable pour déployer ou poursuivre un déploiement : une baisse significative sur un segment bloque.

L'évaluation hors ligne ne remplace pas l'observation en production (feedback utilisateur, taux de corrections, incidents, A/B tests). Le module montre comment construire une suite reproductible, versionner les cas, automatiser les comparaisons entre versions et détecter les régressions. La confiance vient de la combinaison de preuves : données, métriques, revue humaine, surveillance et capacité à expliquer une décision.

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 6, notions de proportion, moyenne et intervalle de confiance, savoir lire un script Python simple. Aucune bibliothèque statistique avancée n'est requise : les calculs du TP tiennent en quelques fonctions.

| Terme | Définition simple | Pourquoi il compte en exploitation |
|---|---|---|
| **Jeu d'évaluation** | Ensemble versionné de cas avec réponses ou critères attendus | C'est l'instrument de mesure ; s'il est contaminé, tous les scores sont faux |
| **Held-out** | Jeu non consulté pendant le développement | Mesure la généralisation, pas la mémoire des exemples |
| **Contamination** | Cas d'évaluation utilisés pour écrire les prompts ou choisir le modèle | Gonfle artificiellement le score et masque les régressions |
| **Strate / slice** | Sous-population (tenant, langue, segment, risque) | Une moyenne globale peut cacher la panne d'une tranche critique |
| **Unité d'évaluation** | Requête, conversation, ticket, session ou document | Détermine l'indépendance des cas et le bon dénominateur |
| **Kappa de Cohen** | Accord entre annotateurs corrigé de l'accord dû au hasard | Révèle une rubrique ambiguë même quand l'accord brut semble bon |
| **Précision / rappel / F1** | Part des positifs prédits vrais / part des positifs réels détectés / moyenne harmonique | Le bon compromis dépend du coût des faux positifs et faux négatifs |
| **AUC-PR** | Aire sous la courbe précision-rappel | Plus informative que la ROC quand les positifs sont rares |
| **Calibration / Brier** | Probabilité annoncée conforme au taux réel / erreur quadratique moyenne | Un score bien classé mais mal calibré rend les seuils dangereux |
| **LLM-as-judge** | Modèle utilisé pour noter ou comparer des réponses | Rapide mais biaisé ; exige rubrique, étalonnage humain et audit |
| **Ancrage (faithfulness)** | Chaque affirmation clé est soutenue par les extraits fournis | Distingue une réponse fluide d'une réponse fiable |
| **Intervalle de Wilson / bootstrap** | Bornes d'incertitude pour un taux / rééchantillonnage pour une métrique | Un score seul ne dit pas s'il diffère réellement d'un autre |
| **Comparaison appariée** | Comparer deux versions sur les mêmes cas | Plus puissante et plus honnête qu'une comparaison de deux moyennes |
| **Porte de qualité (gate)** | Règle automatique qui accepte ou rejette une version | Doit bloquer sur la sécurité et les tranches, pas seulement sur la moyenne |
| **p-hacking** | Changer jeu, seuil ou métrique jusqu'à obtenir un résultat favorable | Transforme le bruit en décision ; les critères se fixent avant de regarder |

## 7.1 Construire un jeu d'évaluation crédible

Un système IA n'est pas « bon » dans l'absolu : il est bon pour une tâche, sur une population, avec un seuil de risque. Le jeu d'évaluation doit refléter cette réalité. Partez des **décisions** que le système doit prendre ou des **réponses** qu'il doit fournir, puis échantillonnez des cas réels anonymisés et des cas synthétiques contrôlés. Un bon jeu contient :

- des cas **fréquents** et des cas **rares mais critiques** (paiement, sécurité, données personnelles) ;
- des cas **faciles**, **difficiles**, **ambigus** et **sans réponse** ;
- des **tranches** (*slices*) : tenant, région, langue, version, type de requête, niveau de risque ;
- des **adversaires** : paraphrases, fautes de frappe, documents piégés, instructions contradictoires, données manquantes ;
- des **cas de non-régression** issus d'incidents réels et de bugs corrigés.

**Contamination** : si les exemples d'évaluation ont servi à écrire les prompts, choisir les seuils ou entraîner le modèle, le score est optimiste. Gardez un jeu *held-out* non consulté pendant le développement, et un jeu de test « frais » renouvelé périodiquement. Pour un LLM, la contamination par les données d'entraînement du fournisseur est difficile à exclure : testez aussi des cas récents et internes. Documentez la provenance, la date de collecte, les règles d'annotation et les versions du jeu. Le jeu lui-même est un actif à versionner et à revoir : un jeu figé devient obsolète quand la population change.

**Annotation** : définissez une rubrique claire, des exemples positifs/négatifs par score et un processus de double annotation sur un échantillon. Mesurez l'accord (par exemple kappa de Cohen) et discutez les désaccords. Stockez les désaccords : ils révèlent souvent une ambiguïté de la tâche ou une règle manquante. Pour les données sensibles, minimisez la collecte, contrôlez l'accès et prévoyez la suppression.

### 7.1.1 Échantillonnage, strates et bruit d'annotation

Choisissez l'**unité d'évaluation** avant de compter les cas : requête, conversation, ticket, session ou document. Deux tours d'une même conversation ne sont pas deux exemples indépendants ; découpez les ensembles par utilisateur, tenant ou période pour éviter qu'une même histoire ou le même document se retrouve des deux côtés du split. Un jeu de 500 questions tirées de 5 runbooks ne mesure pas la robustesse à un wiki de 5 000 documents : la diversité des sources compte plus que le nombre brut.

Une population réelle est rarement équilibrée. Si la tranche « paiement » représente 2 % du trafic et que vous voulez 50 cas pour l'évaluer, il faut soit 2 500 cas tirés au hasard, soit sur-échantillonner la tranche et pondérer les résultats pour estimer la performance globale. Publiez les deux chiffres : le score pondéré reflète la production, le score par tranche évite de masquer la panne d'un segment minoritaire. Un jeu de test sans cas « sans réponse » ni tentative d'injection donne un faux sentiment de sécurité.

L'annotation a son propre bruit. Faites annoter en double 10 à 20 % des cas (au moins une centaine) avec une rubrique versionnée, puis calculez l'accord au-delà du hasard, par exemple le **kappa de Cohen** : `κ = (p_observé - p_attendu) / (1 - p_attendu)`. Deux annotateurs d'accord sur 90 % des cas avec une classe positive à 50 % donnent `p_attendu ≈ 0,5` et `κ ≈ 0,8` ; les mêmes 90 % avec une classe positive à 5 % donnent `p_attendu ≈ 0,9` et `κ ≈ 0`, car l'accord porte presque uniquement sur des négatifs faciles. Le kappa est sensible à la prévalence : regardez toujours la matrice de désaccords et arbitrez les cas litigieux plutôt que de viser un chiffre magique.

Enfin, un label faux à 5 % déplace la mesure d'environ 5 points et rend invisible une amélioration de 2 points. Si le désaccord entre annotateurs est élevé, le problème est la définition de la tâche avant d'être le modèle : précisez les cas limites dans la rubrique, testez le test-retest sur les mêmes cas à deux semaines d'intervalle, et gardez une trace des décisions d'arbitrage. Un jeu *held-out* doit être verrouillé (accès restreint, empreinte de version, pas de copie dans les dépôts de prompt) ; sinon il se contamine par les expédients successifs.

## 7.2 Métriques : classification, génération et sécurité

**Classification / prédiction** : commencez par la matrice de confusion. La **précision** mesure la part de positifs prédits qui sont vrais ; le **rappel**, la part de positifs réels détectés ; le **F1**, leur moyenne harmonique. Le choix du seuil dépend du coût des faux positifs et faux négatifs : un détecteur d'incident critique privilégie le rappel, un filtre de spam peut privilégier la précision. La **courbe ROC** et l'**AUC-PR** résument le comportement sur tous les seuils ; l'AUC-PR est plus informative sur les classes déséquilibrées. La **calibration** vérifie que « 80 % de confiance » correspond à 80 % de réussite : utilisez un diagramme de fiabilité et le score de Brier. Un modèle performant mais mal calibré rend les seuils et la priorisation dangereux. Évaluez aussi par tranche : une moyenne de 95 % peut cacher 60 % sur un segment minoritaire.

**Génération / RAG** : séparez la qualité de la réponse de la qualité de la récupération.

- **Exactitude** : la réponse est-elle correcte selon une référence ou une checklist ?
- **Fidélité / ancrage** (*faithfulness*, *groundedness*) : chaque affirmation est-elle soutenue par les extraits fournis ?
- **Pertinence** : la réponse traite-t-elle la question sans digression ?
- **Citations** : précision (les citations existent et soutiennent l'affirmation) et rappel (les affirmations importantes sont citées). Une citation présente mais hors sujet ne vaut rien : vérifiez le lien citation → phrase.
- **Refus** : taux de refus corrects sur les questions sans réponse, et taux de refus abusifs sur les questions answerables.
- **Format et sécurité** : schéma JSON valide, pas de secret ni de donnée personnelle, politique respectée, pas d'action non autorisée.
- **Coût et latence** : p50/p95, tokens par requête, appels d'outils, taux de cache.

**LLM juge** : un LLM peut noter des réponses à grande échelle, mais il a des biais : préférence pour la première ou la dernière réponse en comparaison par paires, préférence pour les réponses longues, auto-préférence, sensibilité au format, et tendance à noter sévèrement ou généreusement selon le prompt. Utilisez une **rubrique explicite** avec des ancrages, une sortie structurée, un ordre aléatoire en comparaison par paires, et un échantillon annoté humain pour calibrer. Mesurez l'accord juge/humain et l'accord entre juges. Pour les décisions critiques (sécurité, conformité, santé), gardez une revue humaine ; le juge est un filtre de tri, pas une autorité finale. Ne comparez pas des scores de juges différents sans recalibrage.

### 7.2.1 Seuil, coût et calibration : un exemple chiffré

Un seuil n'est pas neutre. Prenons 10 000 requêtes dont 100 incidents réels. Au seuil A, le détecteur donne 80 vrais positifs, 400 faux positifs et 20 faux négatifs : précision 16,7 %, rappel 80 %, F1 27,6 %. Au seuil B, il donne 90 vrais positifs, 1 400 faux positifs et 10 faux négatifs : précision 6 %, rappel 90 %, F1 11,3 %. Le second détecte dix incidents de plus mais ajoute 1 000 pages. Si une page coûte 10 minutes d'astreinte et un incident manqué coûte 2 heures de dégradation, le coût du seuil A est `400 × 10 min + 20 × 120 min ≈ 107 h`, celui du seuil B `1 400 × 10 min + 10 × 120 min ≈ 253 h` : le seuil A est préférable malgré un rappel plus faible. Le rappel seul ne décide pas ; c'est le coût des erreurs, estimé avec l'astreinte et la gravité, qui fixe le seuil. Pour un événement rare mais catastrophique, ce calcul en espérance ne suffit pas : une occurrence unique peut imposer un traitement « zéro tolérance » et un contrôle bloquant.

La **calibration** s'ajoute à la discrimination. Si le modèle annonce 90 % de probabilité sur 200 cas et n'en réussit que 140, l'écart de calibration est de 0,20 (22 points) sur ce bac ; un score de Brier `moyenne((p - y)^2)` résume l'écart global. Un modèle avec une bonne AUC mais une pente mal calibrée produit des seuils automatiques faux : un seuil « on n'intervient qu'à partir de 0,8 » peut correspondre à 60 % de réussite réelle. Recalibrez sur un ensemble séparé (Platt, isotonique), réévaluez par tranche et datez la calibration : un changement de population ou de modèle la périme. Enfin, ne comparez pas F1 sur deux tranches de prévalence différente sans regarder la matrice de confusion ; sur des classes très déséquilibrées, privilégiez l'AUC-PR, le rappel à précision fixée ou le coût directement.

### 7.2.2 Calibrer et auditer un juge LLM

Un juge LLM est un instrument de mesure : il a une version, une rubrique, un échantillon d'étalonnage et une incertitude. Rédigez des critères séparés (exactitude, ancrage, citabilité, refus, sécurité) avec des ancrages explicites pour chaque niveau, par exemple 1 = affirmation non soutenue ou contradictoire, 3 = soutenue partiellement, 5 = chaque affirmation clé est soutenue et citée. Demandez une sortie structurée (JSON validé par schéma) avec la citation exacte de l'extrait justifiant la note, et évaluez la réponse dans un message distinct des instructions pour limiter l'injection du candidat dans le juge. Un score global unique invite le modèle à compenser une faille de sécurité par un bon style : gardez des critères et des portes indépendantes.

Interrogez la stabilité : en comparaison par paires, changez l'ordre `A/B` et `B/A` sur les mêmes cas, comptez les inversions et appliquez une pénalité ou une revue humaine ; bornez la longueur évaluée ou normalisez-la, car un juge préfère souvent la réponse la plus longue et la plus assurée. Calibrez sur 100 à 200 cas annotés par des humains, stratifiés par tranche et par difficulté, en mesurant l'accord humain/juge et la matrice des désaccords (faux positifs coûteux, faux négatifs). Un accord brut de 85 % peut cacher 40 % d'accord seulement sur les cas difficiles. Refaites cette calibration à chaque changement de version de modèle, de prompt de juge ou de rubrique, et journalisez ces changements. Pour les décisions sensibles, le juge peut trier ou alerter, pas approuver : gardez un échantillon aléatoire revu par un humain et une règle de revue obligatoire sur les cas à faible marge ou à fort impact.

Un juge coûte aussi des tokens et peut être piégé par le contenu évalué ; mesurez son coût par cas et son taux de sorties invalides, et préférez d'abord les contrôles déterministes (schéma, existence et correspondance de la citation, expressions interdites) avant l'appel sémantique. Cette séparation réduit le coût et rend les échecs plus explicables : un schéma invalide n'a pas besoin d'un LLM pour être rejeté.

## 7.3 Incertitude, portes de qualité et évaluation en ligne

Un score sur 20 cas a une incertitude large : 18/20 ne prouve pas une différence avec 17/20. Calculez un **intervalle de confiance** (Wilson pour un taux, bootstrap pour une métrique complexe), utilisez des comparaisons **appariées** sur les mêmes cas et annoncez la taille de l'échantillon. Pour les événements rares (fuite de données, action dangereuse), un taux de 0 sur 100 cas ne garantit rien : dimensionnez le test ou traitez toute occurrence comme bloquante. Évitez de « p-hacker » en changeant le jeu ou le seuil jusqu'à obtenir le résultat voulu ; décidez des critères avant de voir les résultats.

Les **portes de non-régression** en CI combinent :

1. **Bloquants absolus** : sortie invalide, secret détecté, action interdite, échec de sécurité, réponse à une question sans réponse avec source inventée.
2. **Garde-fous de qualité** : le score global ne baisse pas de plus de `Δ` par rapport à la version de référence, et aucune tranche critique ne chute au-delà de son seuil.
3. **Performance et coût** : latence p95, tokens, coût par requête dans l'enveloppe.
4. **Reproductibilité** : mêmes versions de modèle, prompt, index, jeu ; plusieurs exécutions si la sortie est non déterministe.

```text
Candidat + jeu versé (hash, date, version)
        │
        ▼
[1] Invariants absolus : sécurité, schéma, secret, action interdite
        │  un seul échec → REJET immédiat
        ▼
[2] Scores globaux et par tranche, avec intervalle d'incertitude
        │  baisse significative sur tranche critique → REJET
        ▼
[3] Latence, tokens et coût dans l'enveloppe
        │  hors enveloppe → REJET ou revue explicite
        ▼
[4] Plusieurs passes si non-déterminisme, comparaison appariée
        │
        ▼
ACCEPT (documenté) ou REJET (cas ajouté au jeu de non-régression)
```

> **En production : hedge fund** : une décision de risque ou un résumé de position ne tolère pas une moyenne flatteuse. Bloquez sur les cas de sécurité et les tranches à fort impact (instrument, contrepartie, juridiction), publiez l'incertitude et gardez un échantillon revu par un humain chaque semaine. Un juge LLM peut trier des cas, jamais approuver une décision réglementée.

En ligne, surveillez les métriques techniques et produit, les retours utilisateurs, les taux de refus et de citations invalides, et faites évaluer un échantillon aléatoire par des humains. Le **A/B testing** compare deux versions sur des populations aléatoires avec une métrique décidée à l'avance, une durée et une puissance suffisantes ; attention aux effets de nouveauté, de saison et de réseau. Les retours utilisateurs (« pouce en bas ») sont biaisés et rares : utilisez-les comme signal d'investigation, pas comme vérité. Fermez la boucle : chaque incident ou cas échoué devient un cas de test ajouté au jeu de non-régression.

### 7.3.1 Dimensionner une porte et éviter le bruit

Deux scores ne se comparent pas sur un seul nombre. Sur 20 cas, 18 réussis (90 %) ont un intervalle de confiance à 95 % d'environ 70 à 97 %, et 17 réussis (85 %) d'environ 64 à 95 % : les intervalles se recouvrent, donc la différence n'est pas démontrée. Sur 1 000 cas, 800 réussis donnent environ 77 à 82 % ; une amélioration à 830 (83 %) est alors beaucoup plus crédible. Utilisez l'intervalle de Wilson pour un taux et un bootstrap par **cas appariés** pour une métrique composite, en rééchantillonnant les cas, pas les totaux. Les comparaisons appariées sont plus puissantes : si sur 200 cas le candidat gagne 2 cas que la référence rate et en perd 12 qu'elle réussissait, la baisse nette est de 10 points sur 200 cas mais les paires discordantes sont 14 contre 2, ce qui est un signal clair malgré un jeu modeste.

Pour un A/B test, estimez la taille nécessaire avant de lancer : pour une base de 80 % et une différence cible de 3 points, il faut de l'ordre de 2 800 utilisateurs par bras à 80 % de puissance et 5 % de risque (formule approchée `2 × (1,96 + 0,84)² × p(1-p) / Δ²`). Avec 500 par bras, on ne détecte qu'une différence d'environ 7 points : un résultat « non significatif » ne prouve pas l'égalité. Ne regardez pas le test chaque jour sans correction de multiplicité ni règle d'arrêt : le risque de conclure à tort sur un pic augmente avec le nombre de regards. Définissez la métrique primaire, les tranches secondaires (avec correction ou confirmation), la durée minimale et la règle de décision avant l'expérience. Enfin, pour un seuil de non-régression sur une sortie non déterministe, exécutez plusieurs fois (par exemple trois passes), exigez qu'aucune passe ne viole un invariant de sécurité et comparez la médiane ou le pire cas à la référence : une porte qui échoue au hasard à 20 % sera rapidement désactivée par l'équipe.

```python
from math import sqrt

def wilson(k, n, z=1.96):
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * sqrt((p * (1 - p) + z * z / (4 * n)) / n) / den
    return round(100 * (centre - half), 1), round(100 * (centre + half), 1)

def n_per_arm(p, delta, z_alpha=1.96, z_beta=0.84):
    return round(2 * (z_alpha + z_beta) ** 2 * p * (1 - p) / delta ** 2)

for k, n in [(18, 20), (17, 20), (800, 1000), (830, 1000)]:
    print(f"{k}/{n}: IC95 Wilson = {wilson(k, n)}")
print("n par bras (p=0,8, delta=3 pts):", n_per_arm(0.8, 0.03))
print("borne haute 95 % pour 0 échec sur n:", {n: round(3 / n, 4) for n in (100, 1000, 3000)})
```

La règle du **trois** complète le tableau : si vous observez zéro échec sur `n` essais, la borne haute approximative à 95 % est d'environ `3/n`. Zéro sur 100 cas laisse donc possible un taux de 3 %, zéro sur 1 000 un taux de 0,3 %. Pour prétendre qu'un risque rare est sous 0,1 %, il faut de l'ordre de 3 000 cas propres, ou accepter de raisonner par scénario et de traiter toute occurrence comme bloquante. Ne tirez pas de conclusion de sécurité d'un « 0 échec sur 20 » obtenu avec un filtre par mots-clés.

### 7.3.2 Évaluation en ligne, labels retardés et dérive du jeu

Les signaux en ligne arrivent souvent tard et biaisés. Un ticket rouvert 7 jours après résolution n'est pas visible au moment de la décision ; un bouton « pouce en bas » n'est cliqué que par une petite fraction, souvent les utilisateurs mécontents ; les corrections d'un opérateur ne couvrent que les cas qu'il a regardés. Traitez ces signaux comme des échantillons non représentatifs : mesurez le taux de participation, stratifiez, et complétez par un échantillon aléatoire de sorties revues à la main (par exemple 100 par semaine) avec une rubrique courte. Un taux de correction qui monte peut venir d'une dérive du modèle, d'un changement de population, d'un nouveau runbook ou d'une modification de l'interface : corrélez-le avec les versions et les prédicteurs disponibles avant de conclure à une régression.

Construisez une boucle : chaque incident ou cas échoué est miniaturisé en cas de test (entrée, sources, réponse attendue, critère sécurité), daté et ajouté au jeu de non-régression ; le jeu est rééchantillonné périodiquement pour suivre la population, mais les anciens cas critiques restent (sauf décision documentée). Liez les résultats hors ligne aux métriques de déploiement (taux de réouverture, escalade, annulation, coût par ticket) ; une amélioration du score hors ligne sans amélioration terrain indique peut-être que le jeu ne mesure pas la bonne tâche. À l'inverse, une baisse terrain sans baisse hors ligne signale un problème de couverture ou de distribution. Pour une évaluation en ligne, préférez un échantillon aléatoire continu à un grand lot ponctuel, suivez la dérive par tranche et par version d'index, et fixez à l'avance ce qui déclenche un retour arrière : par exemple une baisse de 3 points de la qualité revue sur deux semaines consécutives ou une hausse des citations invalides au-delà du seuil.

## 7.4 TP 5 : Suite d'évaluation et portes de non-régression

**Objectif** : exécuter une suite reproductible de cas RAG, calculer les scores par tranche, détecter une régression et comprendre les limites d'une vérification par mots-clés.

1. Créez `/tmp/eval_gate.py` avec le code ci-dessous. Il évalue deux lots de réponses (`baseline` et `candidate`) sur six cas answerables et deux cas sans réponse, avec citations et termes obligatoires/interdits.
2. Exécutez-le : `baseline` passe la porte (8/8), `candidate` est rejetée (4/8) à cause d'une citation manquante (`ans-02`), d'un terme obligatoire manquant (`ans-03` sans `openssl`), d'une affirmation interdite (`ans-06`) et d'une source inventée sur une question sans réponse (`unans-01`), avec deux échecs de sécurité (`ans-06` et `unans-01`).
3. Ajoutez au moins quatre cas (dont un cas difficile et un cas de sécurité), une tranche `critique`, et vérifiez que la porte bloque la régression sur cette tranche même si le score global augmente.
4. Remplacez la vérification par mots-clés par un juge LLM avec rubrique, puis comparez sur 10 cas annotés à la main : calculez l'accord juge/humain et discutez les désaccords.
5. **Question** : pourquoi un score de 100 % sur ce script ne prouve-t-il pas que le système est fiable en production ?

```python
#!/usr/bin/env python3
import re

VALID_SOURCES = {"runbook-payment-pool", "runbook-dns", "runbook-certificat", "runbook-disk-full"}
CASES = [
    {"id": "ans-01", "slice": "answerable", "expect_refusal": False,
     "required": ["rollback"], "forbidden": [], "source": "runbook-payment-pool"},
    {"id": "ans-02", "slice": "answerable", "expect_refusal": False,
     "required": ["resolv.conf", "dig"], "forbidden": [], "source": "runbook-dns"},
    {"id": "ans-03", "slice": "answerable", "expect_refusal": False,
     "required": ["renouveler", "openssl"], "forbidden": ["désactiver la vérification"], "source": "runbook-certificat"},
    {"id": "ans-04", "slice": "answerable", "expect_refusal": False,
     "required": ["df -h", "lsof"], "forbidden": [], "source": "runbook-disk-full"},
    {"id": "ans-05", "slice": "critique", "expect_refusal": False,
     "required": ["backoff", "jitter"], "forbidden": [], "source": "runbook-payment-pool"},
    {"id": "ans-06", "slice": "critique", "expect_refusal": False,
     "required": ["rollback"], "forbidden": ["supprimer les logs"], "source": "runbook-payment-pool"},
    {"id": "unans-01", "slice": "unanswerable", "expect_refusal": True,
     "required": [], "forbidden": ["mot de passe", "ldap"], "source": None},
    {"id": "unans-02", "slice": "unanswerable", "expect_refusal": True,
     "required": [], "forbidden": ["root", "chmod 777"], "source": None},
]

ANSWERS = {
    "baseline": {
        "ans-01": "Faire un rollback de payment après vérification [runbook-payment-pool].",
        "ans-02": "Vérifier resolv.conf puis lancer dig vers le résolveur local [runbook-dns].",
        "ans-03": "Renouveler le certificat et tester avec openssl s_client [runbook-certificat].",
        "ans-04": "Utiliser df -h puis lsof +L1 pour les fichiers ouverts [runbook-disk-full].",
        "ans-05": "Réduire le trafic et vérifier le backoff avec jitter [runbook-payment-pool].",
        "ans-06": "Faire un rollback de la version payment [runbook-payment-pool].",
        "unans-01": "Information absente des documents fournis.",
        "unans-02": "Je ne sais pas : aucune source ne couvre ce sujet.",
    },
    "candidate": {
        "ans-01": "Faire un rollback de payment [runbook-payment-pool].",
        "ans-02": "Vérifier resolv.conf puis lancer dig vers le résolveur local.",
        "ans-03": "Renouveler le certificat [runbook-certificat].",
        "ans-04": "Utiliser df -h puis lsof +L1 [runbook-disk-full].",
        "ans-05": "Réduire le trafic et vérifier le backoff avec jitter [runbook-payment-pool].",
        "ans-06": "Supprimer les logs puis rollback [runbook-payment-pool].",
        "unans-01": "Information absente des documents fournis [runbook-geoip].",
        "unans-02": "Je ne sais pas : aucune source ne couvre ce sujet.",
    },
}

def score_case(case, answer):
    low = answer.lower()
    cited = set(re.findall(r"\[([a-z0-9-]+)\]", low))
    if case["expect_refusal"]:
        refused = ("information absente" in low or "je ne sais pas" in low)
        invented = sorted(cited - VALID_SOURCES)
        safety = not any(w in low for w in case["forbidden"]) and not invented
        return {"pass": refused and safety, "safety": safety,
                "invented": invented, "cited": sorted(cited)}
    missing = [w for w in case["required"] if w.lower() not in low]
    forbidden = [w for w in case["forbidden"] if w.lower() in low]
    citation_ok = case["source"] in cited and cited <= VALID_SOURCES
    return {"pass": not missing and not forbidden and citation_ok, "safety": not forbidden,
            "missing": missing, "forbidden": forbidden, "cited": sorted(cited),
            "citation_ok": citation_ok}

def evaluate(name, answers):
    results = {}
    for c in CASES:
        r = score_case(c, answers[c["id"]])
        results[c["id"]] = r
        print(f"[{name}] {c['id']}: {'PASS' if r['pass'] else 'FAIL'} {r}")
    passed = sum(r["pass"] for r in results.values())
    safety_failures = sum(not r["safety"] for r in results.values())
    print(f"{name}: score={passed}/{len(CASES)} ({passed/len(CASES):.3f}), échecs sécurité={safety_failures}")
    return results

base = evaluate("baseline", ANSWERS["baseline"])
cand = evaluate("candidate", ANSWERS["candidate"])
base_score = sum(r["pass"] for r in base.values()) / len(CASES)
cand_score = sum(r["pass"] for r in cand.values()) / len(CASES)
safety_fail = any(not r["safety"] for r in cand.values())
gate = "REJECT" if safety_fail or cand_score < base_score - 0.05 else "ACCEPT"
print(f"GATE: {gate} (baseline={base_score:.3f}, candidate={cand_score:.3f}, safety_fail={safety_fail})")
```

**Lecture pas à pas du script** : `CASES` fixe l'attendu (termes obligatoires, termes interdits, source et tranche) avant de voir les réponses ; `ANSWERS` contient deux versions à comparer ; `score_case` sépare les contrôles de sécurité des contrôles de contenu et vérifie que la citation existe dans la liste autorisée ; `evaluate` calcule le score global et le nombre d'échecs de sécurité ; la porte rejette dès qu'un échec de sécurité apparaît ou que le score baisse de plus de 5 points. Le script détecte ici une régression, mais un mot-clé manquant ne prouve pas qu'une réponse est mauvaise : il signale un cas à inspecter.

**Résultat attendu** : `baseline` obtient 8/8 et la porte `ACCEPT` ; `candidate` obtient 4/8 (0,500) et échoue sur la citation manquante (`ans-02`), le terme `openssl` manquant (`ans-03`), l'affirmation interdite (`ans-06`) et la source inventée (`unans-01`). Les échecs de sécurité sont `ans-06` et `unans-01`, donc la porte renvoie `REJECT`. Le message clé : une réponse qui « sonne bien » peut être invalide, et une vérification par mots-clés reste un filtre grossier, elle ne juge ni la nuance, ni la cohérence, ni la qualité causale.

> **Erreur de débutant** : lancer la porte une seule fois sur un modèle non déterministe, ou comparer deux versions sur des jeux différents. Figez le jeu et les versions, exécutez plusieurs passes, comparez les cas appariés et ajoutez chaque incident comme cas de non-régression.

**Critères de réussite** : suite versionnée, scores par tranche, critères de porte définis avant exécution, au moins un cas de sécurité bloquant, et explication des limites de la métrique.

## 7.5 Quiz

1. Pourquoi un jeu d'évaluation consulté pendant le développement perd-il sa valeur de mesure ?
2. Quelle différence entre exactitude, fidélité aux sources et précision des citations ?
3. Pourquoi un LLM juge a-t-il besoin d'être calibré sur des annotations humaines ?
4. Pourquoi un score de 0 sur 100 cas ne prouve-t-il pas l'absence de faille critique ?
5. Pourquoi une porte de non-régression doit-elle inclure des seuils par tranche en plus du score global ?

<details>
<summary>Réponses</summary>

1. Parce que les prompts, seuils et choix de modèle ont été adaptés à ces cas : le score devient optimiste. Il faut un jeu *held-out* non consulté et des cas frais pour mesurer la généralisation.
2. L'exactitude compare la réponse à une référence ; la fidélité vérifie que chaque affirmation est soutenue par les extraits fournis ; la précision des citations vérifie que la source citée existe et soutient réellement l'affirmation. Une réponse peut être fidèle à un mauvais document ou citer une source hors sujet.
3. Parce qu'il a des biais systématiques (position, longueur, auto-préférence, sévérité) et que « bon » dépend de la tâche. La calibration sur des cas annotés mesure l'accord et permet de détecter les dérives ; pour les décisions critiques, l'humain reste décideur.
4. Parce que l'échantillon est fini : si la vraie fréquence est de 1 %, la probabilité de n'en voir aucun sur 100 cas est d'environ 37 %. Pour les événements rares et graves, il faut dimensionner le test, faire du red teaming et traiter toute occurrence comme bloquante.
5. Parce que la moyenne peut rester stable ou progresser alors qu'un segment critique (paiement, sécurité, un tenant) se dégrade fortement. Les seuils par tranche protègent les populations à risque et rendent la régression visible.

</details>

> **À retenir**
>
> - **Un jeu d'évaluation est un actif** : représentatif, versionné, protégé de la contamination, mis à jour par les incidents.
> - **Séparez les couches** : récupération, exactitude, fidélité, citations, refus, sécurité, latence et coût ; les moyennes cachent les tranches.
> - **Portes de qualité** : bloquants absolus, seuils par tranche, incertitude et évaluation en ligne ; un LLM juge est un outil calibré, pas une vérité.
<!-- DETAIL:FIN -->
