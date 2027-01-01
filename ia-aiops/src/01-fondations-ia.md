# Module 1 : Fondations IA pour l'ingénieur

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

L'IA en exploitation ne commence pas par un modèle mais par une décision à améliorer. Ce chapitre installe le vocabulaire commun, la méthode de cadrage et les critères qui permettent de dire si un modèle, un LLM ou un simple script mérite sa place dans une chaîne de production.

## 2. L'intuition

> **À retenir** : commencez par la décision et la baseline, définissez une métrique liée au coût réel, gardez un jeu de test tenu à l'écart et n'utilisez un modèle ou un LLM que s'il bat la référence sur ce jeu, à latence et coût acceptables.

## 3. La construction mentale

![Carte du chapitre : Module 1 : Fondations IA pour l'ingénieur](assets/parcours/01-fondations-ia.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **1.1 IA, ML, deep learning et LLM : quatre niveaux à ne pas confondre**
- **1.2 Une baseline avant tout modèle**
- **1.3 Apprendre, représenter et générer**
- **1.4 Cadrer le problème en une page**
- **1.5 Les limites de l'IA en exploitation**

## 4. Le mécanisme réel

### 1.1 IA, ML, deep learning et LLM : quatre niveaux à ne pas confondre

L'**intelligence artificielle** désigne le domaine général des systèmes qui réalisent des tâches associées à l'intelligence. Le **machine learning** (ML, apprentissage automatique) en est une branche : au lieu d'écrire toutes les règles à la main, on fournit des exemples à un algorithme qui ajuste une fonction de prédiction. Le **deep learning** utilise des réseaux de neurones à nombreuses couches, particulièrement adaptés aux textes, images et signaux bruts. Un **LLM** (Large Language Model, grand modèle de langage) est un réseau profond entraîné à prédire le prochain **token**, c'est-à-dire un morceau de mot, un mot ou une ponctuation. Enfin, un **agent** place un modèle dans une boucle : il choisit un outil, observe le résultat et recommence jusqu'à remplir un objectif.

Une analogie utile consiste à imaginer un poste de conduite. Un thermostat mécanique applique une règle fixe : c'est du déterministe, pas de l'IA. Un apprenti qui observe des milliers de trajets pour anticiper les embouteillages ressemble au machine learning. Un copilote qui rédige une synthèse à partir de notes et d'outils ressemble à un LLM ou un agent. Chaque niveau répond à un problème différent et introduit ses propres risques : opacité, dépendance aux données, hallucination, surface d'action.

| Niveau | Principe | Usage typique en exploitation | Risque dominant |
|---|---|---|---|
| Règle déterministe | Condition explicite écrite par un humain | Seuil disque, redémarrage planifié | Rigidité face à la variété |
| Machine learning | Fonction apprise sur des exemples | Classement d'alertes, prévision de charge | Biais des données, dérive |
| Deep learning | Réseaux profonds sur données brutes | Analyse de logs, vision, séries complexes | Coût de calcul, manque d'explications |
| LLM | Prédiction probabiliste de tokens | Résumé, recherche documentaire, assistance | Hallucination, fuite, injection |
| Agent | Modèle + outils + boucle de décision | Diagnostic assisté, remédiation encadrée | Action destructrice, boucle incontrôlée |

La règle déterministe reste souvent la meilleure réponse pour un besoin borné : elle est prévisible, testable, peu coûteuse et facile à auditer. Un modèle ne devient pertinent que lorsqu'il apporte un gain mesurable sur une tâche que les règles traitent mal, par exemple classer des milliers de tickets hétérogènes ou résumer un incident multi-signaux. Il faut également se rappeler qu'un LLM produit du texte plausible, pas une vérité vérifiée : ses affirmations doivent être confrontées à des sources ou à des données observées.

### 1.2 Une baseline avant tout modèle

Une **baseline** est la solution de référence la plus simple possible : une règle, un seuil, une recherche `grep`, un script ou l'avis d'un humain. Elle fixe le point de départ que tout modèle doit battre sur le même jeu de données représentatif. Mesurer une baseline évite deux illusions fréquentes : croire qu'un résultat spectaculaire est intrinsèquement bon, et oublier que quitter une règle fiable peut dégrader le service.

Prenons un exemple chiffré. Une règle « CPU supérieur à 90 % pendant cinq minutes » déclenche 200 alertes par jour et détecte 70 incidents sur 100. Sa **précision** vaut 0,35 (70 alertes vraies sur 200) et son **rappel** vaut 0,70 (70 incidents détectés sur 100). Un modèle annoncé à 90 % de précision et 80 % de rappel n'est convaincant que s'il est évalué sur le même périmètre, avec une latence acceptable et un coût par requête compatible avec le budget. Il faut aussi comparer le coût des erreurs : manquer une panne de paiement coûte souvent plus cher qu'une alerte inutile sur un service secondaire.

Le **golden set** ou jeu de référence doit être versionné et suffisamment stable pour comparer des versions. Le découper en jeu d'entraînement, de validation et de test évite de régler un seuil ou un prompt sur les exemples qui servent ensuite à déclarer la performance. Une partie tenue à l'écart, jamais regardée pendant la mise au point, mesure la capacité réelle à traiter des cas nouveaux. Enfin, un score n'est significatif que si l'on précise la métrique, la population, la période et l'incertitude associée.

### 1.3 Apprendre, représenter et générer

Un modèle supervisé apprend à partir de **features** (variables observées : CPU, latence, code HTTP, historique) et de **labels** (réponse attendue : panne ou non, catégorie d'incident). Deux pièges ruinent ce processus. Le **sur-apprentissage** se produit quand le modèle mémorise les exemples d'entraînement sans généraliser : il brille en validation mais échoue en production. La **fuite de données** survient quand une feature contient une information disponible seulement après l'événement, par exemple une ligne `free_memory_after_restart` utilisée pour prédire la saturation avant le redémarrage. Le modèle obtient un score parfait en laboratoire et devient inutilisable en exploitation.

Un **embedding** transforme un texte, une image ou un vecteur de features en une liste de nombres qui représente son sens ou son contenu. On compare deux embeddings par la **similarité cosinus**, comprise entre -1 et 1. Deux phrases comme « disque plein » et « espace disque insuffisant » auront une similarité élevée, même sans mot commun. Attention : une forte proximité signifie que les représentations se ressemblent, pas que l'information est vraie. Pour un LLM, le texte est découpé en tokens, le **contexte** limite ce qu'on peut lui fournir, et la **température** module le hasard des tirages : baisser la température rend la sortie plus stable, pas nécessairement plus exacte. Une **sortie structurée** impose un schéma JSON que le code doit valider avant usage.

La **calibration** vérifie qu'un score annoncé correspond à une fréquence réelle : parmi les alertes notées 0,8, environ 80 % devraient être vraies. Un modèle bien classé mais mal calibré rend les seuils dangereux, car un score de 0,8 y signifie autre chose que dans la réalité. On l'évalue par tranches de score, éventuellement avec le score de Brier, sur la validation puis sur le test.

### 1.4 Cadrer le problème en une page

Avant de choisir une technologie, écrivez une fiche de cadrage courte qui répond à dix questions : qui utilise le système, quelle décision est améliorée, quelle est l'unité de prédiction (requête, serveur, ticket, incident), sur quelle fenêtre temporelle, quelle sortie est attendue, quels sont les coûts respectifs d'un faux positif et d'un faux négatif, quelle est la baseline, quelle métrique mesure le succès, quelles contraintes de latence, de budget et de confidentialité s'appliquent, et comment le système peut échouer. Cette fiche tient sur une page et sert de contrat entre l'équipe qui construit, celle qui exploite et celle qui porte le risque.

Un exemple de cadrage : « L'équipe d'astreinte veut trier les alertes de la plateforme paiement pour réduire le temps passé sur les fausses alertes. L'unité est l'alerte ; la fenêtre est la minute ; la sortie est une priorité haute ou normale avec un score ; manquer une alerte critique coûte dix fois plus cher qu'une alerte inutile ; la baseline est la règle actuelle par service ; la métrique est le rappel à précision constante, mesuré sur les incidents des six derniers mois ; la contrainte est une latence inférieure à deux secondes et l'absence d'envoi de données clients à un tiers. » Ce niveau de précision permet de rejeter tôt un modèle inadapté.

Trois erreurs de cadrage reviennent souvent. La première est la **métrique décorrélée** : avec 1 % d'incidents, un modèle qui répond toujours « non » affiche 99 % d'exactitude mais ne sert à rien ; il faut regarder précision, rappel et coût. La deuxième est l'**automatisation d'une décision sensible** sans supervision ni possibilité de recours. La troisième est la **fuite de données** ou un jeu de test contaminé par des exemples utilisés pour régler le prompt. Un cadrage écrit force à expliciter ces risques avant que le code ne les masque.

### 1.5 Les limites de l'IA en exploitation

Une IA n'est pas une source de vérité : c'est un composant dont on mesure l'erreur, l'incertitude, la dérive et le coût. Un LLM produit une réponse **plausible**, ce qui est très différent d'une réponse exacte. L'**hallucination** désigne une affirmation inventée mais formulée avec assurance ; elle survient surtout quand le modèle doit combler un manque de contexte ou répondre à une question sans source. On la réduit par la récupération de documents, les citations obligatoires, les refus explicites et la vérification dans du code, jamais par la seule consigne « sois exact ».

Un modèle apporte aussi de la **non-déterminisme** et de la **dépendance** : le même prompt peut produire des variantes, un fournisseur peut mettre à jour son modèle, un index peut changer. Il faut donc versionner, tester et prévoir des replis. L'**automatisation d'une décision sensible** introduit un risque supplémentaire : biais, opacité, responsabilité difficile à attribuer. Pour un redémarrage, une modification réseau ou une décision affectant une personne, un humain doit comprendre les preuves, garder l'autorité de refuser et pouvoir revenir en arrière.

Il existe enfin des cas où l'IA n'est pas la bonne réponse. Un seuil bien choisi, une règle métier explicite ou une requête SQL déterministe sont plus fiables, plus rapides et plus faciles à auditer pour un besoin borné. Avant d'introduire un modèle, demandez ce qu'il apporte de plus que la règle, quel est le coût de son erreur et qui répond en cas de panne. Cette lucidité évite de complexifier un système sans gain réel.

## 5. L'application

**Objectifs du chapitre**

- Distinguer IA symbolique, machine learning, deep learning, LLM et agents, et savoir quel problème chacun adresse.
- Formuler un problème en prédiction, décision ou génération, avec une baseline, des métriques et un coût d'erreur.
- Comprendre les bases : features, entraînement/test, sur-apprentissage, métriques, calibration, embeddings et similarité.
- Expliquer le fonctionnement d'un LLM à haut niveau : tokens, contexte, probabilités, température, sorties structurées et limites.
- Éviter les erreurs de cadrage : fuite de données, métrique décorrélée du besoin, automatisation d'une décision sensible.

**Mise en pratique guidée**

- **1.4 Atelier : Cadrer un cas d'usage et définir une baseline** — transformer une demande vague en expérience mesurable.
  - Étapes : 1.4.1 Choisir la complexité minimale

## 6. La vérification

1. Pourquoi l'accuracy peut-elle être trompeuse sur un jeu déséquilibré ? Donnez un exemple chiffré.
2. Qu'est-ce qu'une fuite de données dans un jeu d'entraînement ? Citez deux exemples dans le contexte AIOps.
3. Pourquoi un embedding n'est-il pas une garantie de vérité ou d'anonymat ?
4. Que contrôle la température d'un LLM, et quel réglage privilégier pour une extraction JSON ?
5. Pourquoi une règle déterministe peut-elle être préférable à un LLM pour une action de remédiation ?

<details>
<summary>Réponses</summary>

1. Si 99,9 % des événements sont normaux, un modèle qui prédit toujours « normal » affiche 99,9 % d'accuracy mais 0 % de rappel sur les anomalies. Il faut regarder précision/rappel, matrice de confusion et coût métier.
2. Une information du futur ou de l'étiquette entre dans les features : par exemple le nombre d'erreurs dans les 5 minutes suivantes pour prédire une panne, ou un champ `incident_id` qui n'existe qu'après l'incident. Le modèle paraît performant et échoue en production.
3. Un embedding est une représentation statistique apprise : des textes proches peuvent être faux ou nuisibles, et des vecteurs peuvent conserver des informations sensibles (mémorisation, inférence). La similarité mesure une proximité apprise, pas une vérité.
4. Elle contrôle le caractère aléatoire/la diversité du décodage : proche de 0 = plus déterministe et concentré, plus élevée = plus varié. Pour une extraction JSON ou une classification, température basse + sorties structurées + validation de schéma.
5. Parce qu'une règle est prévisible, testable, auditée et bornée ; une action de remédiation (redémarrage, changement de route, suppression) peut avoir des effets irréversibles. Le LLM peut proposer un plan ou une explication, mais le code déterministe ou un humain doit exécuter l'action.

</details>

> **À retenir**
>
> - **Partez du problème, de la baseline et du coût d'erreur** ; l'IA est un composant mesurable, pas une fin.
> - **Embeddings et LLM ne sont pas des oracles** : similarité, plausibilité et vérité sont trois choses différentes.
> - **Séparez données d'entraînement, de validation et de test**, et méfiez-vous des fuites temporelles.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Distinguer IA symbolique, machine learning, deep learning, LLM et agents, et savoir quel problème chacun adresse.
> - Formuler un problème en prédiction, décision ou génération, avec une baseline, des métriques et un coût d'erreur.
> - Comprendre les bases : features, entraînement/test, sur-apprentissage, métriques, calibration, embeddings et similarité.
> - Expliquer le fonctionnement d'un LLM à haut niveau : tokens, contexte, probabilités, température, sorties structurées et limites.
> - Éviter les erreurs de cadrage : fuite de données, métrique décorrélée du besoin, automatisation d'une décision sensible.

**Durée** : 3 h 30 · **Prérequis** : Python, statistiques de base · **Atelier associé** : cadrage et baseline.

## 1.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : savoir lire du Python (fonctions, listes, dictionnaires), comprendre ce qu'est une moyenne, un écart-type et un jeu de données. Aucune connaissance des réseaux de neurones n'est supposée.

| Terme | Définition simple | Pourquoi il compte ici |
|---|---|---|
| **IA** | Domaine général des systèmes qui accomplissent des tâches associées à l'intelligence | Un mot trop large pour décider d'une architecture |
| **Machine learning (ML)** | Algorithmes qui apprennent des régularités à partir d'exemples au lieu d'être programmés règle par règle | Nécessite des données, une métrique et une propagation vers l'inconnu |
| **Deep learning** | ML à base de réseaux de neurones à nombreuses couches | Adapté aux textes, images, signaux ; plus gourmand en données et calcul |
| **LLM** | Grand modèle de langage qui prédit le token suivant | Génère du texte plausible, pas une base de faits vérifiée |
| **Token** | Morceau de texte (mot, sous-mot, ponctuation) manipulé par le modèle | Unité de coût, de latence et de limite de contexte |
| **Feature** | Variable observée en entrée d'un modèle (CPU, latence, code HTTP, historique) | Une feature mal définie ou connue après l'événement ruine le modèle |
| **Label** | Réponse attendue (panne/non panne, classe d'incident) | Nécessite des données étiquetées, souvent rares et bruitées |
| **Baseline** | Solution de référence simple (règle, seuil, `grep`, humain) | Un modèle ne mérite d'être déployé que s'il la bat sur un jeu représentatif |
| **Entraînement / inférence** | Apprentissage hors ligne / utilisation du modèle en production | Coûts, risques et modes de panne très différents |
| **Embedding** | Vecteur de nombres représentant le sens d'un texte ou d'un objet | Sert à la recherche sémantique et au RAG ; mesure une proximité, pas une vérité |
| **Similarité cosinus** | Mesure de l'angle entre deux vecteurs, de -1 à 1 | Compare deux embeddings ; élevée ne veut pas dire « vrai » |
| **Calibration** | Capacité d'un score à correspondre à une fréquence réelle (score 0,8 = 80 % de vrais) | Sans calibration, un seuil de décision est trompeur |
| **Jeu train / validation / test** | Découpage des données pour apprendre / régler / évaluer une seule fois | Éviter d'évaluer un modèle sur les données qui ont servi à le régler |
| **Fuite de données** | Information du futur ou de l'étiquette présente dans les features | Donne des scores excellents en laboratoire et un échec en production |
| **RAG** | Génération augmentée par la récupération de documents | Sera détaillé au module 5 ; retenez qu'on sépare récupération et génération |
| **Agent** | Modèle qui choisit des outils et agit en boucle jusqu'à un objectif | Augmente les capacités et la surface d'action ; exige des bornes |

**Schéma mental du module** : chaque flèche est une porte de décision, pas une étape décorative.

```text
Problème réel
   │  « quelle décision, pour quel utilisateur, avec quel coût d'erreur ? »
   ▼
Décision mesurable + baseline reproductible
   │  « que gagne-t-on à faire mieux ? »
   ▼
Données représentatives (train / validation / test) + features sans fuite
   │
   ▼
Modèle ou LLM + seuil + coût d'erreur
   │  « précision, rappel, latence, coût, calibration sur données non vues »
   ▼
Déploiement surveillé (dérive, erreurs, incidents) ──► boucle d'amélioration
```

Il faut distinguer plusieurs mots souvent employés comme synonymes. L'**intelligence artificielle** est le domaine général ; le **machine learning** regroupe les méthodes qui apprennent des régularités à partir de données ; le **deep learning** utilise des réseaux de neurones à nombreuses couches ; un **LLM** est un grand modèle de langage entraîné à prédire des tokens et utilisé pour générer, résumer, classer ou dialoguer. Une règle métier déterministe n'est pas de l'IA : elle est souvent plus fiable, moins chère et plus explicable pour un besoin borné.

Un modèle apprend à partir d'exemples (**features**, **labels**), puis généralise à des données qu'il n'a pas vues. En exploitation, on distingue l'**entraînement** (coûteux, hors ligne) de l'**inférence** (servir le modèle en production). Pour un LLM, l'inférence passe par une tokenisation, un **contexte** limité et un calcul d'attention qui produit le token suivant ; c'est pour cela que le coût, la latence et la fenêtre de contexte sont des contraintes d'architecture. Un **embedding** transforme un texte ou un objet en vecteur pour mesurer une proximité sémantique, ce qui sert à la recherche et au RAG.

L'ingénieur doit partir du problème, pas du modèle : quel décision veut-on améliorer, quel est le **baseline** (règle simple, recherche exacte, humain), quelle erreur est acceptable, comment mesure-t-on le succès, quelles données sont disponibles et à jour ? Un modèle qui n'améliore pas le baseline sur un jeu représentatif n'a pas de raison d'être déployé. Le module construit ce vocabulaire et cette méthode de cadrage avant d'aborder la télémétrie et les détecteurs.

## 1.1 Qu'est-ce que l'IA en ingénierie ?

L'**IA symbolique** applique des règles explicites (« si latence > 500 ms et taux d'erreur > 5 %, alerter »). Elle est prévisible, auditable et rapide, mais rigide face à la variété. Le **machine learning (ML)** apprend une fonction à partir d'exemples : un modèle supervisé prédit une étiquette (`panne`/`pas panne`, `fraude`/`normal`), un modèle non supervisé cherche des structures ou des anomalies, un modèle de génération produit du texte ou du code. Le **deep learning** utilise des réseaux de neurones à plusieurs couches, adaptés aux données non structurées (texte, images, signaux). Les **LLM** (Large Language Models) sont des modèles probabilistes de suites de tokens, entraînés sur de grands corpus ; les **agents** ajoutent une boucle de décision et des outils (recherche, API, shell) autour du modèle.

Le choix doit découler du problème, pas de la mode. Pour détecter un seuil de saturation disque, une règle `df` ou un SLO suffit. Pour classer des milliers de tickets en catégories hétérogènes, un classifieur peut battre une liste de mots-clés. Pour résumer un incident à partir de logs et de traces, un LLM peut accélérer la lecture, mais ses affirmations doivent être citées et vérifiées. **Une IA n'est pas une source de vérité** : c'est un composant dont on mesure l'erreur, l'incertitude, la dérive et le coût.

| Problème | Baseline déterministe | Approche IA possible | Risque principal |
|---|---|---|---|
| Détecter disque plein | Seuil `df` + tendance | Prévision de saturation, détection multivariée | Faux positifs, données manquantes |
| Trier des alertes | Règles par service/équipe | Classement, corrélation, résumé | Silence sur une alerte critique |
| Chercher dans la documentation | `grep`, index plein texte | RAG, embeddings, rerank | Réponse non sourcée, fuite de données |
| Résumer un incident | Script de chronologie | LLM + citations + vérification | Hallucination, manipulation par un log |
| Décider d'un redémarrage | Runbook approuvé | Agent avec outil | Action destructrice, boucle d'actions |

## 1.2 Formuler un problème mesurable

Un bon cadrage contient : **l'utilisateur et la décision**, l'**unité** (requête, serveur, Incident, ticket), la **fenêtre temporelle**, la **sortie attendue** (classe, score, texte, action), les **coûts** (faux positif vs faux négatif), la **baseline**, la **métrique**, la **contrainte** (latence, budget, confidentialité) et le **mode de défaillance**. Écrivez-le avant de coder :

```text
Objectif : réduire le temps de qualification des alertes de latence de 15 min à 3 min.
Unité : alerte par service et fenêtre de 5 min.
Sortie : priorité {P1,P2,P3} + 3 preuves (métrique, trace, changement).
Baseline : règles existantes (P1 si SLO brûlé > 5 %, sinon P3).
Métriques : précision P1 > 0,9 ; rappel P1 > 0,95 ; latence < 2 s ; coût < 0,01 EUR/alerte.
Coût d'erreur : manquer un P1 coûte 100× plus qu'un faux P1 ; ne jamais supprimer une alerte sans trace.
Contraintes : logs sans PII dans le prompt ; revue humaine avant escalade ; journal des décisions.
```

**Séparer entraînement, validation et test.** Le jeu de test ne sert qu'à évaluer à la fin ; le jeu de validation sert à choisir seuils et hyperparamètres. Si vous choisissez le seuil sur le test, vous surestimez la performance. Attention à la **fuite de données** : une feature calculée après l'événement (nombre d'erreurs futures), un identifiant qui code l'étiquette, une normalisation ajustée sur tout le jeu, ou un découpage aléatoire de séries temporelles qui met le futur dans l'entraînement.

**Le déséquilibre est la norme** : 0,1 % d'anomalies rend l'accuracy inutile (99,9 % en prédisant « normal »). Utilisez précision, rappel, F1, score de coût, matrice de confusion, courbe précision-rappel. Pour un score probabiliste, évaluez la **calibration** : parmi les alertes annoncées à 80 % de risque, 80 % doivent être vraies ; sinon, le score n'est pas interprétable comme une probabilité.

```python
def confusion(y_true, y_pred, positive=1):
    tp = sum(t == positive and p == positive for t, p in zip(y_true, y_pred))
    fp = sum(t != positive and p == positive for t, p in zip(y_true, y_pred))
    fn = sum(t == positive and p != positive for t, p in zip(y_true, y_pred))
    tn = sum(t != positive and p != positive for t, p in zip(y_true, y_pred))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    cost = 10 * fn + 1 * fp          # exemple : manquer coûte 10 fois plus
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "precision": round(precision, 3), "recall": round(recall, 3), "cost": cost}

print(confusion([1, 0, 1, 1, 0, 0], [1, 1, 1, 0, 0, 0]))
```

#### Lecture pas à pas du calcul de confusion

- `y_true` et `y_pred` sont deux listes alignées : pour chaque position, la vérité puis la prédiction. Ici la classe positive est `1`.
- `tp` compte les positions où les deux valent `1` ; `fp` où la vérité vaut `0` mais la prédiction `1` ; `fn` où la vérité vaut `1` mais la prédiction `0` ; `tn` le reste.
- `precision = tp / (tp + fp)` répond à « parmi les alertes émises, combien sont vraies ? ». `recall = tp / (tp + fn)` répond à « parmi les vrais incidents, combien sont détectés ? ». La garde `if ... else 0.0` évite une division par zéro quand un dénominateur est vide.
- `cost = 10 * fn + 1 * fp` traduit l'asymétrie métier : manquer un vrai incident coûte dix fois plus qu'une fausse alerte.
- **Résultat attendu** : `tp=2` (positions 0 et 2), `fp=1` (position 1), `fn=1` (position 3), `tn=2`, `precision=0.667`, `recall=0.667`, `cost=11`.
- **Pièges** : choisir la mauvaise classe positive inverse précision et rappel ; un coût codé en dur n'est valable que pour un contexte donné ; le script suppose des prédictions déjà seuillées, il ne montre pas le réglage du seuil (sous-section suivante).
- **Lien diagnostic** : un classifieur d'alertes avec `precision=0.667` peut encore manquer un P1 (`fn=1`) ; c'est le coût pondéré, pas le seul F1, qui doit guider la décision.

### 1.2.1 Coût d'erreur, seuil et calibration

Un score n'est pas encore une décision : entre les deux, il y a un **seuil** et un **coût**. Écrivez le coût attendu `C = c_FN × FN + c_FP × FP + c_action × alertes`, où `c_action` est le temps d'enquête par alerte. Sur 10 000 alertes contenant 100 incidents, avec `c_FN = 100`, `c_FP = 1` et `c_action = 1` : au seuil 0,5, 70 vrais positifs, 30 faux négatifs et 300 faux positifs coûtent `30×100 + 300 = 3 300` ; au seuil 0,2, 95 vrais positifs, 5 faux négatifs et 1 500 faux positifs coûtent `500 + 1 500 = 2 000`. La précision chute de 0,19 à 0,06, mais le coût baisse de 40 %. Choisissez donc le seuil selon le coût total et le volume d'alertes réellement traitable.

Ce calcul suppose le score interprétable : un score de 0,8 signifie « 80 % de chances d'incident » seulement si le modèle est **calibré** sur la population cible (parmi les alertes notées 0,8, 80 % sont vraies). Mesurez la calibration sur la validation par tranches de score et score de Brier ; corrigez-la (Platt, isotonique) sur la validation, puis vérifiez sur le test. Un seuil réglé sur quelques dizaines d'incidents doit être revu quand la population change.

## 1.3 Apprentissage, embeddings et LLM

Un modèle supervisé apprend une fonction `f(x) → y` en minimisant une perte sur des exemples. Les **features** sont les variables observées (CPU, mémoire, latence, code HTTP, historique). Le **sur-apprentissage** apparaît quand le modèle mémorise le bruit : performance excellente en entraînement, mauvaise en test. Régularisation, validation croisée, jeux de données plus grands et modèles plus simples sont les remèdes de base. La **dérive** (*drift*) peut venir des données (`covariate shift`), des relations apprises (`concept drift`) ou des étiquettes ; elle exige une surveillance continue, pas seulement un test avant déploiement.

Un **embedding** projette un texte, une image ou un identifiant dans un vecteur dense tel que des éléments sémantiquement proches aient un produit scalaire ou une similarité cosinus élevée. Les embeddings servent à la recherche sémantique, au clustering, à la déduplication et au RAG. Ils ne sont ni un oracle ni anonymes : ils peuvent mémoriser des données sensibles et leur similarité ne garantit pas la vérité. Pour la recherche documentaire, combinez souvent une recherche lexicale (BM25) et vectorielle (**hybride**), puis un **reranker** sur les meilleurs candidats.

```python
import math

def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0

doc_a = [0.9, 0.1, 0.0]   # vecteur illustratif, pas un vrai embedding
doc_b = [0.8, 0.2, 0.0]
doc_c = [0.0, 0.9, 0.4]
print(round(cosine(doc_a, doc_b), 3), round(cosine(doc_a, doc_c), 3))
```

**Lecture pas à pas** : `dot` somme les produits terme à terme ; `na` et `nb` sont les normes euclidiennes (longueurs) des vecteurs. Le quotient divise le produit scalaire par le produit des normes : il ne dépend donc que de la direction, pas de la longueur. `doc_a` et `doc_b` pointent presque dans la même direction (résultat ≈ `0,991`), alors que `doc_c` est presque orthogonal (≈ `0,101`). Les valeurs `[0.9, 0.1, 0.0]` sont un jouet à trois dimensions : un vrai embedding en compte des centaines ou milliers et des mots proches sémantiquement ont un cosinus élevé. **Pièges** : similarité élevée ne signifie pas que le document est correct ou à jour ; deux textes peuvent se ressembler sans contenir la preuve cherchée ; un vecteur peut mémoriser des fragments sensibles. **Lien diagnostic** : pour un RAG qui cite le mauvais document, regardez d'abord le classement des embeddings avant d'accuser le LLM.

Un **LLM** prédit la distribution du token suivant à partir d'un contexte de tokens (prompt, historique, documents récupérés). Il n'a pas de base de données interne fiable ni de notion garantie de vérité ; il génère du texte plausible. Le **contexte** est la fenêtre maximale (entrée + sortie) ; sa taille, son coût et sa qualité déterminent l'architecture. Les paramètres de décodage (`temperature`, `top_p`, `max_tokens`) contrôlent le compromis diversité/déterminisme : pour une extraction structurée ou une classification, température basse, schéma strict et validation ; pour une brainstorm, température plus élevée.

Les limites sont structurelles : **hallucination** (affirmation fausse mais fluide), **sensibilité au prompt** (ordre, formulation, langue), **fuite de contexte** (données présentes dans le prompt peuvent être répétées), **injection** (un contenu externe peut contenir une instruction), **biais** (données d'entraînement), **coût et latence** (tokens, appels réseau, GPU). D'où les patterns de production : sorties structurées validées par schéma, récupération avec citations et contrôle d'accès, outils bornés, garde-fous déterministes, évaluations reproductibles et humain dans la boucle pour les décisions sensibles.

### 1.3.1 Budget de contexte et coût d'un appel LLM

Avant de calculer un budget, voici le **mécanisme d'un appel LLM** étape par étape. **Analogie** : un LLM ressemble à un autocomplete géant qui propose le mot suivant le plus plausible selon tout ce qu'il a lu dans le prompt, pas à un moteur de base de données qui vérifie des faits.

1. **Tokenisation** : le texte d'entrée est découpé en tokens selon le tokenizer du modèle. Un accent, une URL, un UUID ou un fragment JSON peuvent produire plusieurs tokens.
2. **Projection** : chaque token devient un vecteur (embedding) et une position est ajoutée ; le modèle ne « voit » que cette séquence numérique.
3. **Attention** : couche après couche, chaque token combine les informations des tokens précédents ; c'est ce qui permet de relier « il » à son antécédent ou une question à un extrait.
4. **Logits et probabilités** : en sortie, le modèle produit un score pour chaque token du vocabulaire, transformé en distribution de probabilités.
5. **Décodage** : `temperature` et `top_p` échantillonnent un token dans cette distribution ; `max_tokens` borne le nombre de tokens générés.
6. **Détokenisation** : les tokens sont recollés en texte. Le modèle n'a aucune mémoire de l'appel précédent en dehors de ce qu'on remet dans le contexte.

**Erreur fréquente** : croire qu'une température proche de 0 « garantit la vérité ». Elle réduit seulement la diversité du tirage ; le modèle peut répéter avec assurance une information absente ou fausse. **Lien diagnostic** : si la réponse est fausse, vérifiez dans l'ordre la présence de la preuve dans le contexte, la fidélité de la récupération, puis la formulation du prompt ; le modèle lui-même n'est qu'une des causes possibles.

La fenêtre de contexte est un budget partagé entre l'entrée et la sortie : avec un modèle à 8 192 tokens et `max_tokens = 1024`, l'entrée est plafonnée à 7 168. Réservez ce plafond **avant** d'ajouter système, historique, question, extraits et sortie ; sinon le dépassement produit une erreur ou une troncature qui coupe la preuve attendue. Accents, code, UUID, JSON et ponctuation se découpent en plusieurs tokens : mesurez avec le tokenizer du modèle plutôt qu'en caractères.

Le coût ne dépend pas seulement des tokens facturés : le **préremplissage** traite le prompt d'un coup, puis le décodage relit un cache de clés/valeurs proportionnel à sa longueur. Un contexte plus long allonge le temps jusqu'au premier token et occupe plus de mémoire GPU ; 3 000 tokens bien sélectionnés avec quatre extraits datés valent souvent mieux qu'un dump de 30 000 tokens. Le script suivant calcule la marge et le coût selon des tarifs d'entrée et de sortie distincts ; `max_out` borne le pire cas.

```python
CONTEXT_LIMIT = 8192
system_tokens, history_tokens, question_tokens = 800, 600, 100
chunks_tokens = [520, 480, 510]
max_out = 400
prompt_tokens = system_tokens + history_tokens + question_tokens + sum(chunks_tokens)
print({
    "prompt_tokens": prompt_tokens,
    "reserve_sortie": max_out,
    "total_pire_cas": prompt_tokens + max_out,
    "marge": CONTEXT_LIMIT - prompt_tokens - max_out,
})
price_in_m, price_out_m = 0.50, 2.00
worst_cost = (prompt_tokens * price_in_m + max_out * price_out_m) / 1_000_000
typical_cost = (prompt_tokens * price_in_m + 180 * price_out_m) / 1_000_000
print(round(worst_cost, 6), round(typical_cost, 6))
```

**Lecture pas à pas** : `prompt_tokens` additionne le prompt système, l'historique, la question et les trois chunks (`800 + 600 + 100 + 520 + 480 + 510 = 3 010`). `reserve_sortie` réserve le pire cas `max_out = 400`, d'où `total_pire_cas = 3 410` et `marge = 8 192 - 3 410 = 4 782`. Le coût divise par `1_000_000` parce que les prix sont exprimés par million de tokens ; le pire cas facture 400 tokens de sortie, le cas typique 180. **Résultat attendu** : `prompt_tokens=3010`, `marge=4782`, `worst_cost=0.002305`, `typical_cost=0.001865`. **Pièges** : les octets ou caractères ne sont pas des tokens ; les instructions système réellement envoyées et les appels de retrieval/rerank s'ajoutent à la facture ; un chunk qui déborde est tronqué silencieusement si l'application ne vérifie pas la marge. **Lien diagnostic** : une erreur « contexte dépassé » ou une réponse tronquée vient souvent de la réservation oubliée, pas du modèle.

Le prompt occupe ici 3 010 tokens, la réservation 400 et il reste 4 782 tokens de marge ; le pire cas coûte 0,002305 EUR contre 0,001865 EUR pour 180 tokens de sortie. Une `max_tokens` trop grande allonge latence et coût, une limite trop petite tronque les JSON : réglez-la au niveau de la tâche, validez le schéma, et traitez une sortie à la limite comme incomplète.

## 1.4 Atelier : Cadrer un cas d'usage et définir une baseline

**Objectif** : transformer une demande vague en expérience mesurable.

1. Choisissez un cas parmi : tri d'alertes, résumé de postmortem, aide au diagnostic d'incident, recherche dans la documentation interne, génération de runbook. Rédigez une fiche de cadrage comme celle de la section 1.2.
2. Décrivez la **baseline déterministe** actuelle ou une heuristique simple (seuils, règles, `grep`, arbre de décision). Définissez comment vous la mesurerez sur 100 exemples réels ou synthétiques.
3. Définissez les **coûts d'erreur** : faux positif, faux négatif, latence, coût par appel, confidentialité. Traduisez-les en métrique unique si possible (score de coût) et en contraintes dures.
4. Découpez un jeu de 100 exemples en `dev` (50) et `test` (50), avec un déséquilibre réaliste. Écrivez les champs du jeu : entrée, contexte, étiquette ou réponse attendue, source, date, niveau de confiance. Supprimez les secrets et identifiants personnels.
5. Calculez la baseline et le coût sur `dev` uniquement ; notez la métrique et l'intervalle de confiance (voir module 7). Puis testez un modèle simple ou un LLM sur `dev` et comparez. Verrouillez `test` pour la fin.
6. **Livrable** : fiche de cadrage, jeu de données anonymisé, résultats baseline, hypothèses de gain, risques, critère de succès et critère d'abandon (par exemple : « si le coût des faux négatifs dépasse celui de la règle, on abandonne »).

**Ce que chaque étape cherche à démontrer** : les étapes 1 à 3 transforment une idée floue en décision mesurable et forcent à écrire le coût d'erreur avant de coder ; l'étape 4 vérifie que le jeu contient des cas réalistes et déséquilibrés sans données sensibles ; l'étape 5 mesure la baseline et le modèle sur `dev` seulement, pour éviter de choisir la solution après avoir vu le test ; l'étape 6 rend le résultat falsifiable avec un critère d'abandon explicite. Si une étape ne produit pas de chiffre vérifiable, ce n'est pas encore un cadrage.

**Critères de réussite** : la cible est une décision mesurable, pas « utiliser l'IA » ; la baseline est reproductible ; les coûts d'erreur sont explicites ; les données de test ne sont pas utilisées pour le réglage.

### 1.4.1 Choisir la complexité minimale

Le tableau ci-dessous aide à trancher tôt entre règle, modèle classique, LLM et agent : il indique les conditions qui rendent chaque option défendable et le mode d'échec prioritaire.

| Option | Quand elle est adaptée | Ce qu'elle exige pour être déployée | Mode d'échec typique |
|---|---|---|---|
| Règle déterministe | Sortie bornée, logique connue, auditabilité forte | Tests, revue des seuils, propriétaire | Rigidité, cas nouveaux non couverts |
| Modèle supervisé / statistique | Décision répétitive avec exemples étiquetés | Jeu représentatif, métrique et seuil, surveillance de dérive | Étiquettes bruitées, fuite temporelle, dérive |
| LLM + récupération | Tâche textuelle ouverte, résumé, recherche, assistance | RAG contrôlé, citations, validation, évaluation | Hallucination, injection, coût incontrôlé |
| Agent avec outils | Enchaînement d'étapes et d'appels limités | Moindre agence, outils bornés, approbations, journal | Boucle, action interdite, exfiltration |

Avant de monter d'un niveau, vérifiez que l'option précédente ne suffit pas : un script de seuil ou une requête SQL résout souvent l'essentiel pour une fraction du coût, tandis qu'une règle sature l'astreinte dès que le problème est multi-dimensionnel. Corrigez la fiche avant de coder si la métrique change à chaque réunion, si le responsable de l'action est inconnu, si le test contient un champ créé après l'incident, ou si le gain n'est pas comparé à la baseline.

## 1.5 Quiz

1. Pourquoi l'accuracy peut-elle être trompeuse sur un jeu déséquilibré ? Donnez un exemple chiffré.
2. Qu'est-ce qu'une fuite de données dans un jeu d'entraînement ? Citez deux exemples dans le contexte AIOps.
3. Pourquoi un embedding n'est-il pas une garantie de vérité ou d'anonymat ?
4. Que contrôle la température d'un LLM, et quel réglage privilégier pour une extraction JSON ?
5. Pourquoi une règle déterministe peut-elle être préférable à un LLM pour une action de remédiation ?

<details>
<summary>Réponses</summary>

1. Si 99,9 % des événements sont normaux, un modèle qui prédit toujours « normal » affiche 99,9 % d'accuracy mais 0 % de rappel sur les anomalies. Il faut regarder précision/rappel, matrice de confusion et coût métier.
2. Une information du futur ou de l'étiquette entre dans les features : par exemple le nombre d'erreurs dans les 5 minutes suivantes pour prédire une panne, ou un champ `incident_id` qui n'existe qu'après l'incident. Le modèle paraît performant et échoue en production.
3. Un embedding est une représentation statistique apprise : des textes proches peuvent être faux ou nuisibles, et des vecteurs peuvent conserver des informations sensibles (mémorisation, inférence). La similarité mesure une proximité apprise, pas une vérité.
4. Elle contrôle le caractère aléatoire/la diversité du décodage : proche de 0 = plus déterministe et concentré, plus élevée = plus varié. Pour une extraction JSON ou une classification, température basse + sorties structurées + validation de schéma.
5. Parce qu'une règle est prévisible, testable, auditée et bornée ; une action de remédiation (redémarrage, changement de route, suppression) peut avoir des effets irréversibles. Le LLM peut proposer un plan ou une explication, mais le code déterministe ou un humain doit exécuter l'action.

</details>

> **À retenir**
>
> - **Partez du problème, de la baseline et du coût d'erreur** ; l'IA est un composant mesurable, pas une fin.
> - **Embeddings et LLM ne sont pas des oracles** : similarité, plausibilité et vérité sont trois choses différentes.
> - **Séparez données d'entraînement, de validation et de test**, et méfiez-vous des fuites temporelles.
<!-- DETAIL:FIN -->
