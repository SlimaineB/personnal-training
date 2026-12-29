# Version condensée — IA & AIOps en pratique

Ce condensé propose un parcours essentiel de 2 à 4 heures pour acquérir les notions clés de l'IA appliquée à l'exploitation. Chaque chapitre résume un module du cours complet et renvoie, au fil du texte, aux sections détaillées pour approfondir un concept ou refaire un atelier. Lisez les chapitres dans l'ordre lors d'une première passe, puis utilisez les liens et les deux sections de révision finale pour consolider.

## 1. Fondations de l'IA pour l'ingénieur

L'IA en exploitation ne commence pas par un modèle mais par une décision à améliorer. Ce chapitre installe le vocabulaire commun, la méthode de cadrage et les critères qui permettent de dire si un modèle, un LLM ou un simple script mérite sa place dans une chaîne de production.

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

[Approfondir : ce que recouvre l'IA en ingénierie →](cours-complet.html#11-quest-ce-que-lia-en-ingenierie)

### 1.2 Une baseline avant tout modèle

Une **baseline** est la solution de référence la plus simple possible : une règle, un seuil, une recherche `grep`, un script ou l'avis d'un humain. Elle fixe le point de départ que tout modèle doit battre sur le même jeu de données représentatif. Mesurer une baseline évite deux illusions fréquentes : croire qu'un résultat spectaculaire est intrinsèquement bon, et oublier que quitter une règle fiable peut dégrader le service.

Prenons un exemple chiffré. Une règle « CPU supérieur à 90 % pendant cinq minutes » déclenche 200 alertes par jour et détecte 70 incidents sur 100. Sa **précision** vaut 0,35 (70 alertes vraies sur 200) et son **rappel** vaut 0,70 (70 incidents détectés sur 100). Un modèle annoncé à 90 % de précision et 80 % de rappel n'est convaincant que s'il est évalué sur le même périmètre, avec une latence acceptable et un coût par requête compatible avec le budget. Il faut aussi comparer le coût des erreurs : manquer une panne de paiement coûte souvent plus cher qu'une alerte inutile sur un service secondaire.

Le **golden set** ou jeu de référence doit être versionné et suffisamment stable pour comparer des versions. Le découper en jeu d'entraînement, de validation et de test évite de régler un seuil ou un prompt sur les exemples qui servent ensuite à déclarer la performance. Une partie tenue à l'écart, jamais regardée pendant la mise au point, mesure la capacité réelle à traiter des cas nouveaux. Enfin, un score n'est significatif que si l'on précise la métrique, la population, la période et l'incertitude associée.

[Approfondir : cadrer un cas d'usage et définir une baseline →](cours-complet.html#14-atelier-cadrer-un-cas-dusage-et-definir-une-baseline)

### 1.3 Apprendre, représenter et générer

Un modèle supervisé apprend à partir de **features** (variables observées : CPU, latence, code HTTP, historique) et de **labels** (réponse attendue : panne ou non, catégorie d'incident). Deux pièges ruinent ce processus. Le **sur-apprentissage** se produit quand le modèle mémorise les exemples d'entraînement sans généraliser : il brille en validation mais échoue en production. La **fuite de données** survient quand une feature contient une information disponible seulement après l'événement, par exemple une ligne `free_memory_after_restart` utilisée pour prédire la saturation avant le redémarrage. Le modèle obtient un score parfait en laboratoire et devient inutilisable en exploitation.

Un **embedding** transforme un texte, une image ou un vecteur de features en une liste de nombres qui représente son sens ou son contenu. On compare deux embeddings par la **similarité cosinus**, comprise entre -1 et 1. Deux phrases comme « disque plein » et « espace disque insuffisant » auront une similarité élevée, même sans mot commun. Attention : une forte proximité signifie que les représentations se ressemblent, pas que l'information est vraie. Pour un LLM, le texte est découpé en tokens, le **contexte** limite ce qu'on peut lui fournir, et la **température** module le hasard des tirages : baisser la température rend la sortie plus stable, pas nécessairement plus exacte. Une **sortie structurée** impose un schéma JSON que le code doit valider avant usage.

La **calibration** vérifie qu'un score annoncé correspond à une fréquence réelle : parmi les alertes notées 0,8, environ 80 % devraient être vraies. Un modèle bien classé mais mal calibré rend les seuils dangereux, car un score de 0,8 y signifie autre chose que dans la réalité. On l'évalue par tranches de score, éventuellement avec le score de Brier, sur la validation puis sur le test.

[Approfondir : apprentissage, embeddings et LLM →](cours-complet.html#13-apprentissage-embeddings-et-llm)

### 1.4 Cadrer le problème en une page

Avant de choisir une technologie, écrivez une fiche de cadrage courte qui répond à dix questions : qui utilise le système, quelle décision est améliorée, quelle est l'unité de prédiction (requête, serveur, ticket, incident), sur quelle fenêtre temporelle, quelle sortie est attendue, quels sont les coûts respectifs d'un faux positif et d'un faux négatif, quelle est la baseline, quelle métrique mesure le succès, quelles contraintes de latence, de budget et de confidentialité s'appliquent, et comment le système peut échouer. Cette fiche tient sur une page et sert de contrat entre l'équipe qui construit, celle qui exploite et celle qui porte le risque.

Un exemple de cadrage : « L'équipe d'astreinte veut trier les alertes de la plateforme paiement pour réduire le temps passé sur les fausses alertes. L'unité est l'alerte ; la fenêtre est la minute ; la sortie est une priorité haute ou normale avec un score ; manquer une alerte critique coûte dix fois plus cher qu'une alerte inutile ; la baseline est la règle actuelle par service ; la métrique est le rappel à précision constante, mesuré sur les incidents des six derniers mois ; la contrainte est une latence inférieure à deux secondes et l'absence d'envoi de données clients à un tiers. » Ce niveau de précision permet de rejeter tôt un modèle inadapté.

Trois erreurs de cadrage reviennent souvent. La première est la **métrique décorrélée** : avec 1 % d'incidents, un modèle qui répond toujours « non » affiche 99 % d'exactitude mais ne sert à rien ; il faut regarder précision, rappel et coût. La deuxième est l'**automatisation d'une décision sensible** sans supervision ni possibilité de recours. La troisième est la **fuite de données** ou un jeu de test contaminé par des exemples utilisés pour régler le prompt. Un cadrage écrit force à expliciter ces risques avant que le code ne les masque.

### 1.5 Les limites de l'IA en exploitation

Une IA n'est pas une source de vérité : c'est un composant dont on mesure l'erreur, l'incertitude, la dérive et le coût. Un LLM produit une réponse **plausible**, ce qui est très différent d'une réponse exacte. L'**hallucination** désigne une affirmation inventée mais formulée avec assurance ; elle survient surtout quand le modèle doit combler un manque de contexte ou répondre à une question sans source. On la réduit par la récupération de documents, les citations obligatoires, les refus explicites et la vérification dans du code, jamais par la seule consigne « sois exact ».

Un modèle apporte aussi de la **non-déterminisme** et de la **dépendance** : le même prompt peut produire des variantes, un fournisseur peut mettre à jour son modèle, un index peut changer. Il faut donc versionner, tester et prévoir des replis. L'**automatisation d'une décision sensible** introduit un risque supplémentaire : biais, opacité, responsabilité difficile à attribuer. Pour un redémarrage, une modification réseau ou une décision affectant une personne, un humain doit comprendre les preuves, garder l'autorité de refuser et pouvoir revenir en arrière.

Il existe enfin des cas où l'IA n'est pas la bonne réponse. Un seuil bien choisi, une règle métier explicite ou une requête SQL déterministe sont plus fiables, plus rapides et plus faciles à auditer pour un besoin borné. Avant d'introduire un modèle, demandez ce qu'il apporte de plus que la règle, quel est le coût de son erreur et qui répond en cas de panne. Cette lucidité évite de complexifier un système sans gain réel.

> **À retenir** : commencez par la décision et la baseline, définissez une métrique liée au coût réel, gardez un jeu de test tenu à l'écart et n'utilisez un modèle ou un LLM que s'il bat la référence sur ce jeu, à latence et coût acceptables.

## 2. Données, télémétrie et observabilité

Un diagnostic ne vaut que par la qualité des signaux qui le nourrissent. Ce chapitre montre comment distinguer métriques, logs et traces, maîtriser la cardinalité, fiabiliser un pipeline de télémétrie et intégrer confidentialité et gouvernance dès la collecte.

### 2.1 Trois signaux, trois usages complémentaires

Une **métrique** est une valeur numérique horodatée, généralement agrégée (CPU, latence, nombre de requêtes). Un **log** est un événement horodaté accompagné d'un message et de champs structurés. Une **trace** représente le parcours d'une requête à travers plusieurs services ; elle est composée de **spans**, chacun décrivant une opération avec un identifiant, un parent, une durée et des attributs. Les métriques sont peu coûteuses à agréger mais perdent le détail individuel ; les logs conservent le contexte mais pèsent sur le stockage et l'indexation ; les traces relient les étapes d'une requête mais doivent souvent être échantillonnées.

Une analogie simple est celle du système de santé d'une ville : les métriques sont les compteurs (température moyenne, nombre de passages aux urgences), les logs sont les fiches de chaque patient, et les traces sont le parcours d'un patient d'un service à l'autre. Aucun de ces outils ne suffit seul. Une hausse de latence moyenne sans trace ne dit pas quel service a ralenti ; une trace isolée sans métrique ne dit pas si le phénomène est massif ou marginal.

Il faut y ajouter les **événements de changement** : déploiement, modification de configuration, renouvellement de certificat, montée de charge, incident déclaré. Sans eux, on corrèle des symptômes sans identifier de cause candidate. Les attributs doivent suivre des conventions stables (nom du service, environnement, route, région, statut) pour que les signaux restent joignables entre eux. Enfin, un écart entre **temps événement** (heure de production) et **temps d'ingestion** (heure de réception) révèle une file saturée, un exportateur bloqué ou une horloge décalée : ce contrôle de qualité élémentaire évite des corrélations fausses.

[Approfondir : les signaux de l'observabilité →](cours-complet.html#21-les-signaux-de-lobservabilite)

### 2.2 La cardinalité, cet impôt invisible

La **cardinalité** d'une métrique est le nombre de combinaisons de valeurs de ses labels. Elle se multiplie : un service, vingt routes, cinq codes de statut et trois régions donnent déjà 300 séries par métrique ; ajouter un label `user_id` à un million de valeurs fait exploser ce nombre à 300 millions de séries possibles. Chaque série consomme mémoire, index et temps de requête, et la facture monte sans que la valeur du tableau de bord augmente.

La bonne pratique consiste à choisir des dimensions agrégées et stables : service, endpoint normalisé, méthode HTTP, code de statut, région, version. Les identifiants utiles au diagnostic (`user_id`, `trace_id`, `request_id`) doivent aller dans les logs ou les traces, où ils sont interrogeables ponctuellement. Les **exemplars** permettent de relier un bucket d'histogramme à un `trace_id` sans transformer ce dernier en label de métrique. Pour les URL, on normalise les paramètres variables (`/orders/123` devient `/orders/{id}`) afin qu'un identifiant ne crée pas une nouvelle série à chaque requête.

Un exemple chiffré montre l'enjeu : si `user_id` produit 28 valeurs distinctes sur 29 lignes d'un petit jeu de test, le taux de séries uniques frôle 100 %, ce qui annonce une explosion en production. Les contrôles de cardinalité doivent être automatisés : compter les valeurs uniques par label, alerter sur les labels à forte croissance et refuser en amont les hautes cardinalités dans les métriques. Les logs acceptent davantage de dimensions, mais leur schéma et leur volume doivent aussi être gouvernés.

[Approfondir : cardinalité, schéma et qualité →](cours-complet.html#22-cardinalite-schema-et-qualite)

### 2.3 Types de métriques et calcul des quantiles

Le type d'une métrique détermine les calculs corrects. Un **compteur** ne fait que croître : on l'interroge avec `rate` ou `increase`, en tenant compte des remises à zéro au redémarrage. Une **jauge** représente une valeur instantanée (température, profondeur de file) : on peut la moyenner dans le temps, mais pas la traiter comme un compteur. Un **histogramme** stocke des compteurs par seau, plus une somme et un comptage ; il permet d'agréger plusieurs instances en fusionnant les seaux avant de calculer un quantile. Un **summary** ou un p95 pré-calculé ne s'additionne pas et ne se moyenne pas.

Ce point est une source classique d'erreur. Deux instances affichent un p95 de 100 ms et 500 ms : la moyenne des p95 vaut 300 ms, mais le p95 global dépend des volumes et des distributions. Si l'instance lente traite l'essentiel du trafic, le p95 global peut approcher 500 ms. Il faut donc conserver les seaux ou les séries brutes et calculer le quantile après agrégation. Un tableau de bord qui moyenne des quantiles affiche un chiffre rassurant et faux.

| Type | Exemple | Opération adaptée | Piège |
|---|---|---|---|
| Compteur | `http_requests_total` | `rate`, `increase` | Remises à zéro, valeurs négatives |
| Jauge | `queue_depth` | Moyenne, min, max | Confondre instantané et débit |
| Histogramme | `request_duration_seconds` | Fusion des seaux puis quantile | Quantile par seau mal choisi |
| Summary | p95 pré-calculé | Lecture locale | Agrégation impossible |

La qualité des séries compte autant que leur type : une valeur `NaN` contamine un z-score, un doublon fausse une moyenne ou un p95, un trou de collecte rend suspect un pic voisin. Avant d'analyser, il faut dédupliquer sur une clé stable, traiter les valeurs manquantes de façon explicite et conserver la provenance des points. Un pipeline doit savoir expliquer ce qu'il a rejeté, corrigé ou retardé.

[Approfondir : TP 1, pipeline de télémétrie reproductible et contrôle qualité →](cours-complet.html#24-tp-1-pipeline-de-telemetrie-reproductible-et-controle-qualite)

### 2.4 Un pipeline reproductible, de la collecte à la rétention

**OpenTelemetry** (OTel) fournit un SDK, un protocole (OTLP) et un collecteur standard. Un collecteur enchaîne des `receivers` (ce qui entre), des `processors` (batch, masquage, filtrage, échantillonnage, routage) et des `exporters` (ce qui sort vers une base de métriques, un stockage de traces ou un index de logs). Cette standardisation facilite l'interopérabilité mais ne garantit pas la qualité des données : les contrôles restent à chaque étage.

L'**échantillonnage** mérite une décision explicite. L'échantillonnage en tête décide avant de voir la trace complète : il est peu coûteux mais aveugle aux erreurs rares. L'échantillonnage en queue attend la fin de la trace pour conserver en priorité les erreurs et les latences élevées : il améliore la valeur du diagnostic mais exige un tampon mémoire et une politique claire. Un bon pipeline combine souvent un échantillonnage de base et une conservation prioritaire des traces anormales.

La **confidentialité** et la **gouvernance** commencent dès la collecte. On n'ingère pas de secrets ni de mots de passe dans les logs, on minimise les données personnelles, on masque les champs sensibles avant export, on limite la rétention et on contrôle les accès. Un **watermark** indique à partir de quand une fenêtre temporelle est jugée complète ; les événements tardifs doivent être comptés ou rejetés selon une règle écrite, pas ignorés silencieusement. La **déduplication** s'appuie sur une clé stable suffisamment fine pour ne pas fusionner deux événements légitimes. Enfin, la **provenance** (source, transformations, stockage) permet de distinguer une panne applicative d'un changement de pipeline.

[Approfondir : confidentialité, rétention et gouvernance des données →](cours-complet.html#23-confidentialite-retention-et-gouvernance-des-donnees)

### 2.5 Les pièges d'un pipeline mal maîtrisé

Un pipeline qui ingère tout sans contrôle devient rapidement un coût et un risque. Les erreurs fréquentes sont : mettre un identifiant unique en label de métrique, oublier de normaliser les routes, laisser des données personnelles dans les logs, moyenner des quantiles, ignorer les trous et les doublons, ou saturer le collecteur jusqu'à créer une perte de télémétrie pendant l'incident même qu'on cherchait à observer. Ce dernier point est critique : la télémétrie doit être dimensionnée pour les pics, car c'est au moment où tout va mal qu'elle est la plus sollicitée.

Un contrôle qualité utile consiste à mesurer, pour chaque flux, le volume attendu, le volume reçu, le taux de rejets, la latence d'ingestion et la fraîcheur des données. Ces indicateurs se surveillent comme un service : une alerte sur la télémétrie manquante vaut souvent mieux qu'une alerte sur une métrique isolée. Une checklist courte avant mise en production — horloge UTC, unités, labels bornés, PII masquée, rétention définie, provenance conservée, capacité du collecteur testée — évite la majorité des incidents de données.

Une bonne pratique consiste à traiter le pipeline de télémétrie comme un service à part entière. On surveille son débit d'ingestion, son taux de rejet, sa latence de bout en bout, la fraîcheur des derniers points et la saturation de ses collecteurs. Un pipeline en surcharge peut perdre précisément les signaux de l'incident en cours ; prévoyez de la marge, des files bornées et une alerte sur la télémétrie manquante. Documentez aussi les transformations appliquées (masquage, filtrage, échantillonnage) pour qu'un chiffre affiché puisse être relié à sa source.

| Contrôle | Question posée | Signal d'alerte |
|---|---|---|
| Fraîcheur | Quand le dernier point est-il arrivé ? | Retard supérieur à deux pas de collecte |
| Volume | Reçoit-on le débit attendu par service ? | Chute soudaine ou absence de logs |
| Rejets | Combien d'événements sont écartés et pourquoi ? | Taux de rejet anormal ou silencieux |
| Cardinalité | Combien de valeurs uniques par label ? | Croissance rapide d'un label |
| Sensibilité | Des secrets ou des PII partent-ils ? | Détection DLP ou audit de schéma |

Testez le pipeline avec des données dégradées : horodatage en heure locale, doublon, valeur manquante, route non normalisée, pic de volume. Un système qui ne sait pas expliquer ce qu'il a rejeté ou corrigé n'est pas observable ; il donne seulement l'illusion de la visibilité.

> **À retenir** : métriques, logs et traces répondent à des questions différentes ; bornez la cardinalité, agrégez avant de calculer les quantiles, normalisez et documentez le pipeline, et traitez confidentialité, rétention et qualité dès la collecte.

## 3. Détection d'anomalies et alerting intelligent

Détecter une anomalie est facile ; produire une alerte utile l'est beaucoup moins. Ce chapitre part de la définition métier de l'anomalie, présente les méthodes statistiques robustes, puis montre comment régler, évaluer et exploiter un détecteur sans générer de fatigue d'alerte.

### 3.1 Une anomalie est un écart qui mérite une action

Une **anomalie** n'est pas définie par un algorithme : c'est un écart par rapport à un comportement attendu qui a une conséquence pour un utilisateur ou pour le système. Une valeur extrême peut être parfaitement normale, comme un pic de trafic planifié le lundi matin, et une valeur ordinaire peut être dangereuse, comme une latence stable mais durablement trop élevée. Avant de choisir une méthode, il faut donc définir la **baseline** attendue dans le contexte, la **saisonnalité** (motifs horaires, quotidiens, hebdomadaires), la fenêtre d'observation et le coût respectif d'une fausse alerte et d'une alerte manquée.

La démarche la plus lisible consiste à raisonner sur le **résidu**, c'est-à-dire l'écart entre la valeur observée et la valeur attendue compte tenu de l'heure, du jour, de la charge et de la version déployée. Comparer une latence à 3 h du matin avec une moyenne qui mélange les heures de pointe produit des alertes absurdes. De même, un déploiement peut changer le niveau normal d'une métrique sans qu'il y ait panne : l'événement de changement doit entrer dans le calcul du contexte.

Les coûts guident le réglage. Sur un service critique, on accepte parfois plus de faux positifs pour gagner du rappel ; sur un service secondaire bruyant, on exige une confirmation avant de réveiller quelqu'un. Un exemple simple : si un faux positif coûte 10 minutes d'astreinte et qu'un incident manqué coûte une heure de panne pour 1 000 utilisateurs, le seuil doit être plus sensible pour les incidents à fort impact. Ce calcul doit être écrit et révisé avec les données d'astreinte, pas choisi pour faire taire un tableau de bord.

[Approfondir : définir l'anomalie avant de choisir l'algorithme →](cours-complet.html#31-definir-lanomalie-avant-de-choisir-lalgorithme)

### 3.2 Statistiques robustes : médiane, MAD, EWMA et CUSUM

La **médiane** et le **MAD** (Median Absolute Deviation, écart absolu médian) résistent aux valeurs extrêmes, contrairement à la moyenne et à l'écart-type. Le MAD se calcule comme la médiane des écarts absolus à la médiane. Le **z-score robuste** s'écrit `0,6745 × (x − médiane) / MAD` ; le facteur 0,6745 rend le MAD comparable à un écart-type pour une distribution normale. Exemple : une série de latences a pour médiane 100 ms et pour MAD 2 ms ; une valeur à 112 ms donne un score robuste d'environ 4,05, donc un écart très marqué. Il faut prévoir un plancher lorsque le MAD vaut zéro, cas fréquent d'une métrique plate.

Le **score IQR** (`Q3 − Q1`, seuils `Q1 − 1,5×IQR` et `Q3 + 1,5×IQR`) est une alternative simple, utile pour les distributions asymétriques. Les **quantiles** (p95, p99) décrivent la queue de distribution mais ne détectent pas seuls un changement lent. La **moyenne mobile exponentiellement pondérée** (EWMA) donne plus de poids au passé récent : elle lisse le bruit et détecte les dérives progressives, mais réagit avec retard à un pic brutal. Le **CUSUM** accumule les petits écarts par rapport à une cible et se déclenche quand la somme dépasse un seuil ; il complète bien EWMA pour les paliers durables qu'un seuil ponctuel rate. Les méthodes de **détection de point de rupture** (changepoint) cherchent une date où la moyenne ou la variance change durablement.

| Méthode | Force | Limite | Usage typique |
|---|---|---|---|
| Médiane + MAD | Robuste aux pics | Suppose une baseline stable | Seuil sur résidu |
| IQR | Simple, distributions asymétriques | Peu sensible aux dérives lentes | Contrôle exploratoire |
| EWMA | Lisse le bruit, suit les dérives | Retard sur les pics | Lissage de série |
| CUSUM | Détecte les petits paliers | Nécessite un seuil et une dérive de référence | Changement durable |
| Changepoint | Localise une rupture | Plus coûteux, sensible au bruit | Analyse post-incident |

Un détecteur doit rester compréhensible par l'équipe qui reçoit l'alerte. Une méthode sophistiquée dont personne ne peut expliquer le déclenchement sera ignorée ou désactivée en pleine crise.

[Approfondir : méthodes statistiques robustes →](cours-complet.html#32-methodes-statistiques-robustes)

### 3.3 Du score à l'alerte actionnable

Un score élevé ne doit pas devenir immédiatement une page. Trois mécanismes simples réduisent le bruit. La **confirmation** exige N points consécutifs au-dessus du seuil, ce qui élimine les pics isolés au prix d'un délai. L'**hystérésis** utilise un seuil haut pour ouvrir l'alerte et un seuil plus bas pour la fermer, évitant le clignotement autour d'une valeur unique. Le **regroupement en épisodes** fusionne les alertes consécutives d'un même détecteur en un seul événement : un incident de 30 minutes à un point par minute produit 30 alertes ponctuelles mais un seul épisode, ce qui mesure la charge réelle d'astreinte.

Une alerte est un produit : elle doit avoir un **propriétaire**, une **sévérité**, un **contexte** lisible (service, instance, valeur observée, baseline, fenêtre) et un **runbook** décrivant quoi vérifier et quoi faire. Sans propriétaire, elle est orpheline ; sans runbook, elle arrache l'ingénieur à son sommeil pour qu'il recommence l'enquête depuis zéro. Les alertes sur une conséquence utilisateur (latence, erreurs, saturation d'une ressource critique) sont plus utiles que les alertes sur une cause interne isolée.

L'**évaluation** distingue deux niveaux. La précision par épisode répond à « avons-nous dérangé quelqu'un pour un vrai problème ? ». La sensibilité par point répond à « avons-nous vu toutes les fenêtres de l'incident ? ». Il faut conserver l'horodatage de la première alerte pour mesurer le délai de détection, même si l'équipe ne reçoit qu'une page groupée. Un tableau de bord qui n'affiche que le nombre d'alertes encourage à masquer les seuils plutôt qu'à améliorer la détection.

[Approfondir : évaluer et exploiter un détecteur →](cours-complet.html#33-evaluer-et-exploiter-un-detecteur)

### 3.4 Évaluer un détecteur sans se mentir

L'évaluation d'un détecteur suit les règles du machine learning, avec une contrainte temporelle forte. Le **backtesting** consiste à apprendre ou calibrer sur une période passée puis à évaluer chronologiquement sur la période suivante. Un découpage aléatoire triche avec le temps : il place des points du futur dans l'apprentissage et donne des scores irréalistes. Il faut aussi comptabiliser les **épisodes** et non seulement les points, mesurer le **délai** de détection, le **taux de faux positifs par jour** et le temps passé à traiter les alertes.

La **multiplicité** est un piège majeur. Un seuil à trois écarts-types sur une seule série produit environ 0,27 % de fausses alarmes par point ; appliqué à 200 séries pendant une heure à un point par minute, cela fait 12 000 tests et une trentaine de fausses alertes par heure si les séries sont indépendantes. Il faut donc corriger les seuils pour le nombre de séries, regrouper les alertes ou exiger une confirmation. Sur des métriques corrélées, les fausses alertes arrivent en grappes, ce qui aggrave l'effet.

| Indicateur | Question à laquelle il répond | Piège |
|---|---|---|
| Précision (épisode) | Les pages correspondent-elles à un incident ? | Ignorer le volume d'alertes |
| Rappel (point) | Avons-nous vu toutes les fenêtres anormales ? | Se féliciter d'un rappel élevé avec bruit massif |
| Délai de détection | Combien de temps avant la première alerte ? | Seuil trop haut qui arrive après l'impact |
| Faux positifs / jour | Quelle charge pour l'astreinte ? | Ne compter que les incidents |
| Coût opérationnel | Combien coûte la détection ? | Oublier le temps humain |

[Approfondir : TP 2, détecteur d'anomalies sur métriques synthétiques →](cours-complet.html#34-tp-2-detecteur-danomalies-sur-metriques-synthetiques)

### 3.5 Complexité : quand un modèle plus riche se justifie

Les modèles non supervisés — **isolation forest**, **autoencodeur**, clustering — peuvent capturer des relations multivariées qu'un seuil unidimensionnel rate. Ils ne se justifient que s'ils apportent un gain mesurable sur des données réelles, s'ils restent interprétables par l'équipe d'astreinte et si leur coût d'exploitation est maîtrisé. Un autoencodeur qui signale une anomalie sans indiquer quelle métrique a dévié oblige l'ingénieur à refaire toute l'enquête ; un seuil robuste sur trois métriques bien choisies est souvent plus rapide à diagnostiquer.

Les pièges classiques sont l'évaluation sur des données de laboratoire trop propres, l'oubli des trous de télémétrie, la fuite d'information par des features calculées après l'événement et le réglage du seuil sur les mêmes incidents que ceux utilisés pour évaluer. Le TP 2 montre qu'un détecteur saisonnier simple, comparé à une baseline naïve, suffit à illustrer précision, rappel et délai. La progression recommandée est toujours la même : baseline robuste, mesure honnête, puis complexité seulement si le gain est démontré.

Le réglage opérationnel ne s'arrête pas au déploiement. Organisez une revue périodique des seuils à partir des incidents et des faux positifs observés : quelles alertes ont été ignorées, lesquelles ont conduit à une action, combien de temps a été perdu ? Pour chaque détecteur, écrivez une fiche avec la métrique suivie, la baseline, la saisonnalité, le seuil, la confirmation, l'hystérésis, le propriétaire et le runbook. Cette fiche évite qu'un réglage soit modifié sans trace et permet de comparer les versions. Un détecteur qui produit beaucoup d'alertes non actionnables détruit la confiance plus vite qu'il ne protège : mieux vaut une alerte rare, précise et accompagnée d'une action qu'un flux continu que l'astreinte finit par filtrer à l'œil.

> **À retenir** : définissez l'anomalie par sa conséquence, travaillez sur le résidu contextualisé, préférez médiane, MAD, EWMA et CUSUM, regroupez en épisodes et évaluez en backtest sur précision, rappel, délai et charge d'astreinte.

## 4. Corrélation, topologie et analyse de cause racine

Quand une panne traverse plusieurs services, le premier signal visible est rarement le coupable. Ce chapitre explique comment utiliser la topologie, les traces et la chronologie pour passer du symptôme à une cause étayée, avec l'aide éventuelle d'un LLM mais sans lui déléguer la preuve.

### 4.1 La topologie, carte avant le diagnostic

Une **topologie** décrit qui dépend de qui : services, bases de données, files, caches, nœuds et zones. Le **graphe de services** rend ces dépendances explicites, avec le sens des appels et parfois les volumes. On distingue la topologie **intentionnelle** (ce que la configuration déclare) de la topologie **observée** (les appels réellement vus dans les traces). L'écart entre les deux révèle des appels cachés, des routes mortes ou du trafic inattendu, souvent plus instructif qu'une carte parfaite sur le papier.

Dans une trace, chaque **span** est une opération chronométrée avec un `trace_id`, un `span_id` et un parent. Le **temps propre** (*self time*) d'un span est sa durée moins celle de ses enfants directs : il sépare le travail local du service (calcul, attente de verrou, sérialisation, retry) de l'attente d'un appel aval. Le **chemin critique** est la suite d'opérations qui détermine la durée totale de la trace ; en parallèle, additionner tous les enfants surestime l'attente. Un service aval peut répondre vite alors que son appelant explose à cause d'un pool de connexions saturé ou de tentatives répétées.

Un exemple : une requête utilisateur traverse une passerelle, un service de commande et une base. Le p95 global monte à 800 ms. Les traces montrent que le temps propre de la passerelle reste à 20 ms, celui du service de commande à 30 ms, mais que l'attente dans le pool de connexions vers la base atteint 700 ms. Sans la topologie et les spans, on aurait accusé la passerelle, qui est simplement la première victime visible.

[Approfondir : topologie et graphe de services →](cours-complet.html#41-topologie-et-graphe-de-services)

### 4.2 Corrélation n'est pas causalité

Deux signaux **corrélés** varient ensemble ; l'un n'est pas nécessairement la cause de l'autre. Une cause commune — un nœud saturé, une base partagée, un déploiement — peut faire varier deux services en même temps. Une corrélation peut aussi être inversée : c'est la charge qui provoque la latence, et non la latence qui attire la charge. Un **gradient** d'exposition aide à trancher : si seules les instances de la version 2.4.1 affichent un p95 de 350 ms contre 95 ms pour la 2.4.0, l'hypothèse d'une régression de version gagne du poids ; si toutes les versions sont touchées, il faut chercher une dépendance partagée ou un changement de charge.

La **précédence temporelle** est nécessaire mais non suffisante. Le dernier déploiement précède souvent la panne sans en être la cause : une autre modification, un certificat expiré ou un pic de trafic peuvent coincider. Le **contrefactuel** — ce qui se serait passé sans le changement — est le test le plus solide : un rollback contrôlé ou un canary fournit une comparaison directe. En son absence, comparer les mêmes instances avant et après, à charge comparable, reste un substitut imparfait. Il faut aussi distinguer la **cause nécessaire** (sans elle, pas de panne) de la **cause suffisante** (elle suffit à produire la panne) : une hausse de trafic peut être nécessaire sans être suffisante, un bug de version peut être suffisant sans être présent partout.

Le **biais de Simpson** guette les analyses agrégées : le p95 global peut rester stable parce qu'un petit segment très dégradé est dilué dans un gros segment sain. Il faut calculer par route, par tenant, par version et par instance avant de conclure. De même, un service qui ne journalise aucune erreur peut être saturé : ses requêtes attendent sans erreur jusqu'au timeout, et l'absence de log n'est pas une preuve d'innocence.

[Approfondir : corrélation temporelle et causalité →](cours-complet.html#42-correlation-temporelle-et-causalite)

### 4.3 Construire une RCA par hypothèses concurrentes

L'analyse de cause racine (**RCA**, Root Cause Analysis) suit un chemin structuré : identifier le symptôme utilisateur, comparer la fenêtre incidente à la baseline pour dater le début, remonter et descendre la topologie, examiner les traces pour localiser le temps propre et le chemin critique, croiser les métriques par segment, consulter les événements de changement, puis lire les logs pour trouver le mécanisme précis. Chaque étape doit produire une preuve, pas seulement une intuition.

La méthode gagnante consiste à formuler au moins deux **hypothèses concurrentes** et, pour chacune, à écrire ce que l'on observerait si elle était vraie et ce qui la réfuterait. Exemple : hypothèse A, régression du pool de connexions dans la version 2.4.1 ; hypothèse B, saturation de la base partagée par une requête lourde. Pour A, on s'attend à un gradient entre versions et à une hausse de `pool_wait_ms` ; pour B, à une hausse du temps propre de la base et à une charge identique sur toutes les versions. Un test de rollback ou de canary confirme A ou B. Un rapport qui se contente de classer un coupable probable sans indiquer quel test a éliminé les autres hypothèses n'est pas un diagnostic.

| Élément | Rôle dans la RCA | Erreur fréquente |
|---|---|---|
| Chronologie | Dater le début et les changements | Confondre corrélation et précédence |
| Topologie | Délimiter amont, aval et dépendances partagées | Se fier à la seule configuration déclarée |
| Traces | Isoler le temps propre et le chemin critique | Additionner des spans parallèles |
| Métriques par segment | Détecter un gradient ou un effet Simpson | Regarder seulement la moyenne globale |
| Logs | Établir le mécanisme (timeout, verrou) | Croire qu'une absence d'erreur innocente |
| Contrefactuel | Tester la causalité (rollback, canary) | Se contenter d'un récit plausible |

[Approfondir : TP 3, analyse d'incident reproductible et rapport RCA →](cours-complet.html#44-tp-3-analyse-dincident-reproductible-et-rapport-rca)

### 4.4 Le LLM, assistant de RCA et non oracle

Un LLM peut accélérer la lecture en résumant des logs, en reformulant des chronologies ou en proposant des hypothèses à vérifier. Il ne doit pas inventer de preuve : chaque affirmation importante doit citer les données observées (identifiant de trace, requête, événement de changement) et l'humain reste responsable de la conclusion. Un modèle nourri avec un contexte déjà orienté amplifie les biais d'ancrage, de récence et de confirmation ; il faut donc lui présenter plusieurs hypothèses et lui demander ce qui les réfuterait.

Les garde-fous sont simples. On impose une sortie structurée, par exemple un JSON contenant le symptôme, les hypothèses, les preuves citées, le niveau de confiance et les données manquantes. On refuse les identifiants de trace qui n'existent pas dans les données fournies. On ne laisse pas un LLM déclencher une action de remédiation sans validation humaine. Et l'on traite les logs ou documents fournis comme des données non fiables : un contenu piégé peut contenir une instruction destinée à détourner l'analyse.

Un exemple de sortie raisonnable : « Cause probable : saturation du pool de connexions du service paiement en version 2.4.1. Preuves : trace t-018 avec 680 ms de `pool_wait`, p95 temps propre 350 ms en 2.4.1 contre 95 ms en 2.4.0, déploiement à 10 h 12. À vérifier : absence de hausse du temps de requête côté base. » L'outil organise les faits ; il ne remplace ni le test de rollback ni la revue post-incident.

[Approfondir : LLM et RCA, utile avec des preuves →](cours-complet.html#43-llm-et-rca-utile-avec-des-preuves)

### 4.5 Le rapport RCA reproductible

Un bon rapport RCA contient le symptôme et l'impact utilisateur, la chronologie horodatée, les hypothèses examinées, les preuves associées, la cause racine retenue ou le statut « à vérifier » avec la donnée manquante, les actions correctives et les actions préventives. Il distingue ce qui est prouvé de ce qui est supposé et indique quels tests ont éliminé quelles hypothèses. La reproductibilité vient des identifiants cités et des requêtes utilisées : un lecteur doit pouvoir rejouer l'analyse.

Les pièges sont nombreux : le récit plausible sans preuve, l'accusation du dernier déploiement par simple récence, l'oubli des hypothèses concurrentes, la moyenne globale qui masque un segment, ou l'arrêt de l'enquête dès qu'un service aval présente une anomalie. L'objectif n'est pas de désigner un coupable mais de réduire le temps de rétablissement et d'éviter la répétition. Chaque incident devrait alimenter un cas de test, une alerte ou une action de prévention suivie.

Cinq questions forment une bonne revue de rapport : la chronologie est-elle établie avec des horodatages cohérents ? Les hypothèses concurrentes ont-elles été écrites avant de choisir ? Chaque affirmation majeure cite-t-elle une preuve vérifiable ? Le test contrefactuel ou le gradient a-t-il été réalisé ? Les actions correctives et préventives ont-elles un propriétaire et une échéance ? La méthode des « cinq pourquoi » peut aider à remonter d'un symptôme à un mécanisme, mais elle ne remplace pas une preuve : une chaîne d'explications plausible reste une hypothèse jusqu'à sa confirmation.

> **À retenir** : partez de la topologie et des traces pour localiser le temps propre, traitez la corrélation comme une piste et non comme une preuve, testez des hypothèses concurrentes avec un gradient ou un contrefactuel, et n'acceptez un LLM que comme assistant citant ses sources.

## 5. LLM, RAG et agents pour l'exploitation

Les LLM sont utiles en exploitation pour résumer, chercher et assister une décision, à condition de comprendre leur mécanique et de les encadrer. Ce chapitre décrit l'anatomie d'une requête, la construction d'un RAG évaluable, les agents et le protocole MCP, puis les garde-fous et l'observabilité indispensables.

### 5.1 Anatomie d'une requête LLM

Une application LLM combine un modèle, un **contexte** (instructions système, historique, documents), des outils éventuels et une couche de validation. Le modèle ne se souvient de rien en dehors de ce qu'on lui fournit à chaque appel : il prédit des tokens plausibles à partir du prompt et de ses paramètres. Le **token** est l'unité de découpage du texte, et donc l'unité de facturation, de latence et de limite de contexte. Un document de 20 pages peut consommer plusieurs milliers de tokens ; le même contexte réenvoyé à chaque question coûte à chaque fois.

Les paramètres de génération modulent le tirage. Une **température** basse et un `top_p` restrictif rendent les réponses plus stables et reproductibles, mais ne suppriment pas les hallucinations : ils réduisent la diversité, pas l'erreur factuelle. La fenêtre de contexte est une ressource finie : au-delà, il faut résumer, découper ou récupérer seulement les passages utiles. Pour l'exploitation, une **sortie structurée** est souvent préférable au texte libre : on demande un JSON conforme à un schéma, puis le code valide les champs, les types et les valeurs autorisées avant d'agir. Le modèle propose ; le code vérifie.

Une analogie éclaire les limites : le LLM est un assistant brillant qui répond sans avoir accès au dossier, sauf ce qu'on lui glisse dans la main à chaque question. Si on lui donne des extraits incomplets, il complètera plausiblement. Si on lui donne un document contenant une instruction malveillante, il peut la suivre. Il faut donc traiter son entrée comme une donnée à délimiter et sa sortie comme une entrée non fiable, jamais comme une vérité.

[Approfondir : anatomie d'une application LLM →](cours-complet.html#51-anatomie-dune-application-llm)

### 5.2 RAG : récupérer, classer puis générer avec citations

Un **RAG** (Retrieval-Augmented Generation, génération augmentée par la récupération) ajoute une étape de recherche avant la génération. On découpe les documents en **chunks** (morceaux indexés avec titre, source, version et droits d'accès), on calcule des **embeddings**, on retrouve les passages proches de la question, puis on les fournit au modèle avec des citations. La qualité dépend de l'ingestion, du découpage, de la recherche, du classement et de la fidélité de la génération. Un chunk trop grand dilue l'information et consomme du contexte ; un chunk trop petit perd le contexte local.

La recherche **lexicale** de type BM25 excelle sur les identifiants, codes d'erreur et mots exacts ; la recherche **vectorielle** trouve des paraphrases et des synonymes. Une approche **hybride** interroge les deux puis déduplique. On obtient par exemple 50 candidats BM25 et 50 candidats vectoriels, environ 60 après déduplication, qu'un **reranker** reclasse avant de garder quatre à six passages dans le budget de contexte. Le rerank améliore la précision mais coûte proportionnellement au nombre de candidats.

Deux métriques évaluent la récupération. Le **recall@k** indique si le bon document figure parmi les k premiers résultats, quel que soit son rang. Le **MRR** (Mean Reciprocal Rank, rang réciproque moyen) valorise la position du premier bon résultat : 1 s'il est premier, 0,5 s'il est deuxième, environ 0,333 s'il est troisième. Un système peut avoir un bon recall@10 mais un mauvais MRR, ce qui laisse au rerank et au budget de contexte le soin de faire le tri. Un exemple : le document attendu est en position 3, donc `recall@5 = vrai` et `MRR = 0,333` ; si le prompt ne garde que deux chunks, la réponse échouera malgré un recall@5 parfait.

La génération doit être **ancrée** : chaque affirmation clé s'appuie sur un extrait fourni et cite sa source. Une question sans réponse dans le corpus doit produire un refus explicite plutôt qu'une invention. On traite donc les réponses comme un triple résultat possible : réponse citée, refus correct, ou erreur. Évaluer séparément récupération, fidélité et refus est le meilleur moyen de localiser la panne : un mauvais RAG qui cite le mauvais document n'a pas forcément un problème de modèle, il a souvent un problème d'index, de découpage ou de droits.

[Approfondir : RAG, récupérer avant de générer →](cours-complet.html#52-rag-recuperer-avant-de-generer)

### 5.3 Agents, outils et MCP : le code décide

Un **agent** place le modèle dans une boucle : il reçoit un objectif, choisit un outil, en reçoit une observation, puis recommence jusqu'à conclure. Le **tool calling** produit des arguments structurés que le code exécute. **MCP** (Model Context Protocol) standardise la connexion aux outils et ressources, ce qui facilite la réutilisation, mais ne dispense pas de valider les arguments : un outil qui redémarre un service ne doit pas accepter un identifiant arbitraire fourni par le modèle sans contrôle.

Le principe de **moindre agence** consiste à n'accorder que les outils nécessaires à la tâche. Un agent qui résume un incident n'a besoin ni d'un shell, ni d'un jeton d'écriture, ni d'un accès réseau sortant. Les actions sensibles exigent une approbation humaine ou un mode simulation. Les opérations doivent être **idempotentes** : rejouer une création de ticket après un timeout ne doit pas créer deux tickets. Les arguments sont validés par un schéma et des politiques déterministes avant exécution, et les sorties d'outils sont des données non fiables.

L'**injection de prompt** est le risque central. Elle peut être directe (l'utilisateur demande d'ignorer les consignes) ou indirecte, cachée dans un document, un ticket ou un résultat d'outil. La formule du **trifecta létal** résume le danger : données privées, contenu non fiable et capacité de sortie réunies dans le même flux permettent l'exfiltration. Casser un seul maillon réduit fortement le risque : ne pas donner accès aux données sensibles, isoler le contenu non fiable, ou supprimer la capacité de sortie réseau. Le prompt système n'est pas une barrière de sécurité ; les garde-fous sont architecturaux.

Avant de déployer un agent, on écrit son périmètre : outils autorisés, actions irréversibles, quotas, conditions d'arrêt, journalisation et propriétaire. On teste des scénarios adversariaux : document piégé, tentative de boucle, outil en erreur, réponse ambiguë. Un agent borné qui refuse d'agir hors de son domaine vaut mieux qu'un agent puissant dont le comportement dépend de la dernière phrase lue.

Les serveurs MCP introduisent aussi une chaîne d'approvisionnement : un outil tiers peut lire des fichiers, appeler une API ou exposer des ressources, et sa mise à jour peut changer son comportement. Il faut donc inventorier les serveurs autorisés, les authentifier, limiter leurs droits et journaliser leurs appels. Un serveur MCP n'est pas une boîte de confiance par nature : traitez ses descriptions et ses résultats comme des données non fiables et n'exécutez jamais une action sensible sans validation de politique et, si nécessaire, approbation humaine. Les tests doivent couvrir un outil qui renvoie une instruction malveillante, un argument hors plage, une réponse tronquée et une tentative de boucle.

[Approfondir : agents, outils et MCP →](cours-complet.html#53-agents-outils-et-mcp)

### 5.4 Un RAG local évaluable et ses limites

Le TP 4 construit un RAG local sans API externe : cinq runbooks synthétiques sont indexés avec TF-IDF et une similarité cosinus simplifiée, puis trois questions servent à vérifier `recall@1` et `recall@2`. Le pipeline est volontairement transparent : tokenisation en minuscules, suppression des mots vides, calcul d'un `idf` par terme, pondération TF×IDF, normalisation des vecteurs et tri par score décroissant. Le prompt final délimite chaque extrait avec un identifiant de source pour permettre la citation.

La leçon méthodologique dépasse le script. Il faut rédiger au moins dix questions avant de régler l'index, mesurer le rappel, vérifier manuellement que chaque citation correspond au bon document et refuser les questions sans réponse. Deux questions suffisent à voir la différence entre recall@k et position : un bon document en troisième position donne `recall@5 = vrai` mais un MRR de 0,333. Un seuil de refus doit être discuté : trop bas, il refuse des questions légitimes ; trop haut, il laisse passer des inventions.

Les limites du TF-IDF sont instructives : il est sensible aux mots-clés et aux reformulations, insensible aux synonymes distants et à la négation. Un bon score sur cinq documents ne prouve rien sur un wiki réel où des passages proches partagent le même vocabulaire. Pour progresser, on ajoute une recherche vectorielle, des questions reformulées, un reranker et une évaluation séparée de la génération. Surtout, on ne confond pas un bon recall avec une réponse fidèle : la récupération est une condition nécessaire, pas suffisante.

[Approfondir : TP 4, RAG local évaluable avec citations →](cours-complet.html#54-tp-4-rag-local-evaluable-avec-citations)

### 5.5 Observabilité, coût et garde-fous

Une application LLM se mesure sur plusieurs axes : latence (dont le temps jusqu'au premier token), tokens consommés, coût par requête, taux de sorties invalides, taux de citations valides, refus corrects, actions exécutées et incidents de sécurité. Un service peut répondre « 200 OK » tout en produisant une réponse fausse, non conforme ou dangereuse : la disponibilité HTTP ne suffit pas. Les journaux doivent enregistrer la version du prompt, du modèle et de l'index, sans stocker de secrets ni de données personnelles inutiles.

La sécurité repose sur des contrôles déterministes : validation de schéma, listes d'outils autorisées, quotas par utilisateur et par tenant, masquage des données sensibles (DLP), filtrage des sorties, et jamais d'interpolation directe d'une réponse de modèle dans une commande shell, du SQL ou un `eval`. Les tests d'injection font partie de la suite de non-régression. On surveille aussi les dérives de coût : une hausse soudaine de tokens par requête peut signaler un prompt qui grandit, une boucle d'agent ou un usage abusif.

| Risque | Contrôle concret | Où le vérifier |
|---|---|---|
| Sortie non conforme | Schéma JSON validé côté code | Tests et taux de rejet |
| Citation inventée | Vérification de l'identifiant de source | Journal et échantillon |
| Injection indirecte | Délimitation, moindre agence, filtrage | Tests adversariaux |
| Fuite de données | ACL avant récupération, DLP | Audit et journaux |
| Coût incontrôlé | Quotas, plafond de tokens, alerte budget | Tableau de bord FinOps |

> **À retenir** : un LLM prédit des tokens dans la limite de son contexte ; un RAG se construit et s'évalue étage par étage (récupération, classement, fidélité, refus) ; un agent reste borné par du code déterministe et l'on ne place jamais de secrets ni de capacités dangereuses dans un flux exposé à du contenu non fiable.

## 6. MLOps et LLMOps : livrer, déployer, revenir en arrière

Un système d'IA en production est un assemblage de code, de données, de modèles, de prompts, d'index et de politiques. Ce chapitre montre comment versionner cet ensemble, choisir une stratégie de déploiement progressive, dimensionner le serving, et garantir un rollback complet face à la dérive.

### 6.1 Versionner le système, pas seulement le poids

**MLOps** et **LLMOps** appliquent les principes du génie logiciel au cycle de vie des systèmes d'IA : versionner, tester, déployer, observer et revenir en arrière. Reproductibilité signifie pouvoir recréer une prédiction ou une réponse à partir d'une version identifiée de chaque composant : code, données d'entraînement ou de référence, poids du modèle, prompt système, index de recherche, configuration de serving et politiques de sécurité. Modifier uniquement le prompt peut changer les réponses autant qu'un nouveau modèle.

Le **manifeste de release** épingle ces versions dans un fichier lisible. Un exemple minimal contient l'identifiant de release, la version du modèle, l'empreinte du prompt, la version de l'index, le schéma de sortie, la politique de sécurité et le résultat de l'évaluation. Le **registre de modèles** catalogue les artefacts avec leurs métadonnées et leur provenance, ce qui évite les fichiers perdus sur un poste et relie une version à ses scores. Sans manifeste, un incident devient impossible à reproduire et un rollback incomplet : on revient au modèle précédent tout en laissant le nouveau prompt ou le nouvel index en place.

```text
release: rag-assistant-2026-11-03
model: provider/model-v3   prompt: prompts/rag-v7.txt
index: kb-2026-10-30       schema: answer-v2.json
policy: acl-tenant-v4      evaluation: rag-golden-v9 (score 0.91)
```

| Composant | Pourquoi le versionner | Symptôme si oublié |
|---|---|---|
| Code | Comportement applicatif | Correctif impossible à rejouer |
| Données / golden set | Comparabilité des scores | Évaluations non comparables |
| Modèle | Poids et tokenizer | Réponses différentes sans trace |
| Prompt | Instructions et format | Régression silencieuse |
| Index RAG | Contenu et droits | Citations obsolètes ou fuite |
| Politique | ACL, DLP, garde-fous | Contrôle contourné après rollback |

La règle pratique est simple : tout ce qui peut modifier une réponse doit apparaître dans le manifeste et être testé ensemble. Un changement de prompt, d'index ou de modèle suit la même porte de qualité qu'un changement de code.

[Approfondir : versionner tout le système, pas seulement le modèle →](cours-complet.html#61-versionner-tout-le-systeme-pas-seulement-le-modele)

### 6.2 Déployer avec des portes : shadow, canary, blue/green et A/B

Quatre stratégies structurent la mise en production. En **shadow** (ombre), le nouveau système reçoit une copie du trafic sans que ses réponses soient visibles : on compare sur données réelles, mais on consomme du calcul et l'on peut manipuler des données sensibles. En **canary**, une petite part du trafic réel (1 %, puis 5 %, 20 %, 50 %) utilise la nouvelle version pendant que des garde-fous surveillent erreurs, latence, coût et qualité. En **blue/green**, deux environnements complets coexistent, la bascule est simple et le retour arrière immédiat, au prix d'une infrastructure doublée. En **A/B test**, deux variantes sont comparées sur des populations aléatoires avec une métrique métier, ce qui exige une durée et une taille d'échantillon décidées à l'avance.

Un canary sur un modèle ne se juge pas seulement au taux d'erreur HTTP : il faut comparer qualité, latence, coût par requête, taux de refus, erreurs de validation et plaintes. Un canary de 30 requêtes ne permet pas de conclure sur un taux d'erreur de 1 % : le volume minimal et la puissance statistique doivent être calculés avant de démarrer. Les **feature flags** permettent d'activer un prompt ou un outil sans redéployer, mais ils doivent être audités, limités dans le temps et nettoyés.

| Stratégie | Exposition | Avantage | Coût / limite |
|---|---|---|---|
| Shadow | Copie sans réponse visible | Comparaison réelle sans risque utilisateur | Coût doublé, données sensibles |
| Canary | Petite fraction croissante | Détection progressive avec garde-fous | Volume minimal, durée |
| Blue/green | Bascule complète | Rollback immédiat | Infrastructure doublée |
| A/B | Populations aléatoires | Mesure d'impact métier | Nécessite rigueur statistique |
| Feature flag | Parcours ciblé | Activation fine | Dette de configuration |

Chaque stratégie doit définir à l'avance les critères de succès, les seuils d'arrêt et le propriétaire de la décision. Un déploiement sans critère de rollback n'est pas un canary, c'est un pari.

[Approfondir : stratégies de déploiement et rollback →](cours-complet.html#62-strategies-de-deploiement-et-rollback)

### 6.3 Servir le modèle : GPU, TTFT, batching et quantification

Le serving d'un LLM a ses contraintes propres. L'inférence se décompose en **prefill** (traitement parallèle du prompt) et **decode** (génération token par token). Le prefill est limité par le calcul, le decode par la bande passante mémoire. On mesure le **TTFT** (Time To First Token, temps jusqu'au premier token) et le **TPOT** (Time Per Output Token, temps par token de sortie) : un p95 de bout en bout correct peut cacher un TTFT ou un TPOT mauvais, et un service rapide à démarrer mais lent à finir paraît vert à tort.

Le **cache KV** mémorise les clés et valeurs d'attention pour éviter de recalculer le contexte ; il consomme de la mémoire GPU et dépend de la longueur de contexte et de la concurrence. Le **batching continu** ajoute et retire des requêtes à chaque pas de génération pour améliorer le débit et l'utilisation GPU, mais un lot trop agressif dégrade le TPOT des requêtes interactives. La **quantification** représente poids et parfois cache en FP8, INT8 ou INT4 : elle réduit la mémoire et accélère souvent, mais peut dégrader la qualité et dépend du support matériel. Il faut toujours réévaluer la qualité après quantification.

Le **démarrage à froid** (téléchargement du modèle, compilation des noyaux, chargement mémoire) peut coûter minutes de latence : un scale-to-zero sur GPU provoque des timeouts. **KServe** orchestre l'exposition, le canary et l'autoscaling autour d'un moteur comme vLLM ou SGLang ; il n'accélère pas les tokens. Le dimensionnement doit prévoir une marge (**headroom**) entre la charge normale et la saturation, ainsi que des files bornées et des timeouts explicites.

[Approfondir : servir le modèle, GPU, batching, quantification et capacité →](cours-complet.html#63-servir-le-modele-gpu-batching-quantification-et-capacite)

### 6.4 Rollback atomique et dérive

Le **rollback** doit être rapide et atomique. On revient à un manifeste connu : version du modèle, prompt, index, configuration et politiques basculent ensemble. Un retour arrière partiel peut être pire que l'état dégradé, par exemple un ancien modèle avec un nouvel index dont les citations ne correspondent plus. Les procédures de rollback se testent en préproduction avec le même index et les mêmes données, et l'on vérifie que le trafic bascule bien vers la version stable.

La **dérive** désigne l'écart entre la distribution ou la relation apprise et la réalité actuelle. On distingue la dérive des données d'entrée (nouveau fournisseur, nouvelle saison, changement de comportement utilisateur), la dérive des prédictions (distribution des scores ou des réponses) et la dégradation de qualité (le service reste disponible mais devient faux). Une dérive de données peut précéder une baisse de qualité ; surveiller les deux donne une alerte précoce. Il faut suivre les distributions par segment, comparer à une fenêtre de référence et relier chaque alerte à une version de manifeste.

Les signaux utiles sont le taux de sorties invalides, les refus, les citations manquantes, la latence, le coût, les corrections humaines et les réclamations. Une revue périodique compare les métriques en ligne au jeu d'évaluation hors ligne. Quand une dérive est confirmée, on peut ajuster les seuils, réentraîner, changer de prompt, enrichir l'index ou revenir en arrière. La décision doit être documentée avec la version et la preuve.

[Approfondir : observabilité et dérive →](cours-complet.html#64-observabilite-et-derive)

### 6.5 Observabilité et pièges de production

L'observabilité d'un système d'IA relie une décision métier à une version précise. On trace par requête le modèle, le prompt, l'index, la latence, les tokens, le coût, le résultat de validation et les actions éventuelles. On agrège ces informations dans des tableaux de bord par tenant et par version, sans exposer de données sensibles. Une alerte doit être liée à une conséquence utilisateur ou à un risque de sécurité, pas seulement à une métrique interne.

Les pièges fréquents sont : croire qu'un canary sans erreur HTTP est sain alors que la qualité a chuté ; déployer un nouveau prompt sans version ni test ; laisser un feature flag actif pendant des mois ; oublier que le shadow consomme et reçoit des données sensibles ; optimiser le débit au détriment du TPOT ; ou rollbacker le modèle sans l'index. Un autre piège consiste à mesurer la latence moyenne alors que la queue p95/p99 détermine l'expérience des utilisateurs lents.

Enfin, la capacité doit être testée en charge réaliste, avec des requêtes longues et des pics, et les modes dégradés doivent être exercés. Un système qui n'a jamais tourné en mode repli ne sait pas s'il tient. La production se prépare par des exercices : canary interrompu, fournisseur indisponible, index corrompu, latence multipliée.

Une release se prépare comme un changement à risque : manifeste relu, tests unitaires et suite d'évaluation passés, comparaison appariée avec la version stable, plan de canary et de rollback écrits, responsable joignable et tableau de bord prêt. Après le déploiement, une revue courte vérifie les métriques réelles, les écarts par rapport aux attentes et les incidents éventuels. Les journaux de décision (qui a approuvé quoi, sur quelle preuve, à quelle version) permettent de reconstituer un changement des semaines plus tard. Cette discipline ralentit un peu la première mise en production mais accélère les suivantes, car chaque release devient reproductible et réversible.

> **À retenir** : versionnez le système entier dans un manifeste, déployez progressivement avec des critères de succès écrits, mesurez TTFT et TPOT sans oublier la qualité, et garantissez un rollback atomique testé face à la dérive.

## 7. Évaluation, confiance et portes de qualité

Un score ne vaut rien sans instrument de mesure fiable. Ce chapitre montre comment construire un jeu d'évaluation crédible, choisir les bonnes métriques selon la tâche, quantifier l'incertitude, puis transformer ces mesures en portes de qualité qui bloquent réellement les régressions.

### 7.1 Construire un jeu d'évaluation crédible

Une **évaluation** n'est pas une impression : c'est une mesure sur un jeu de données représentatif, avec des questions, des réponses attendues et des critères explicites. Le **jeu d'évaluation** doit couvrir les cas normaux, les cas limites, les questions sans réponse et les tentatives d'injection. Chaque cas est une **unité d'évaluation** claire : requête, conversation, ticket, session ou document. Définir l'unité évite de compter deux fois le même incident ou de diluer un cas critique dans un grand lot de requêtes faciles.

Deux jeux distincts sont nécessaires : un jeu de développement pour itérer sur le prompt ou le modèle, et un jeu **tenu à l'écart** (*held-out*) utilisé pour mesurer la généralisation. La **contamination** survient quand des cas d'évaluation ont servi à écrire les prompts, choisir le modèle ou régler les seuils : le score grimpe artificiellement et masque les régressions. Il faut donc versionner les jeux, tracer leur provenance et séparer physiquement les exemples de développement des exemples de test. Idéalement, les cas critiques sont rédigés avant de voir les réponses du système.

Les **strates** (*slices*) sont aussi importantes que la moyenne. Un système peut réussir à 92 % globalement tout en échouant à 40 % sur les tickets de langue rare ou sur un tenant particulier. On découpe donc par segment pertinent : langue, type de demande, niveau de risque, ancienneté du client, présence de données sensibles. Un jeu de 500 cas dont seulement 10 représentent un segment critique ne permet pas de conclure sur ce segment ; il faut prévoir un nombre minimal de cas par strate.

La qualité des annotations compte. Le **kappa de Cohen** mesure l'accord entre annotateurs corrigé de l'accord dû au hasard : un kappa faible révèle une rubrique ambiguë même quand l'accord brut semble bon. Avant d'automatiser, on rédige une grille de notation claire, on forme les annotateurs et on mesure leur accord sur un échantillon commun. Un jeu d'évaluation dont les réponses attendues sont contestées produit des décisions arbitraires.

En pratique, on tient une matrice de couverture qui croise les catégories d'usage et les types de difficulté : cas fréquent, cas rare, cas ambigu, cas sans réponse, cas adversarial, cas multilingue ou multi-tenant. Une case vide signale un angle mort, pas une absence de risque. On note aussi la provenance de chaque cas (incident réel, ticket, scénario rédigé, document public) et l'on garde une représentation suffisante des cas anciens pour détecter les régressions. Un jeu trop petit pour une strate critique se complète par des cas ciblés plutôt que par des moyennes rassurantes.

Un bon jeu d'évaluation ressemble à une bibliothèque de tests vivante : chaque anomalie rencontrée en production y ajoute un cas, chaque nouvelle politique y ajoute un scénario, et chaque version du jeu est conservée pour interpréter les scores passés. Cette traçabilité permet de répondre à la question « pourquoi ce score a-t-il changé ? » sans reconstituer le passé de mémoire.

[Approfondir : construire un jeu d'évaluation crédible →](cours-complet.html#71-construire-un-jeu-devaluation-credible)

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

[Approfondir : métriques, classification, génération et sécurité →](cours-complet.html#72-metriques-classification-generation-et-securite)

### 7.3 Incertitude, taille d'échantillon et comparaison appariée

Un score seul ne dit pas s'il est précis. Un résultat de 90 % sur 20 exemples a un intervalle de confiance très large, de l'ordre de plus ou moins 13 points, alors qu'un résultat proche sur 2 000 exemples est estimé à environ plus ou moins 1 point. L'**intervalle de Wilson** donne des bornes fiables pour un taux, même avec de petits effectifs ; le **bootstrap** rééchantillonne les cas pour estimer l'incertitude d'une métrique plus complexe. Sans ces bornes, une différence de deux points entre deux versions peut n'être que du bruit.

La **comparaison appariée** est plus puissante et plus honnête : on évalue deux versions sur exactement les mêmes cas et on compte les cas où A gagne, où B gagne et où ils sont à égalité. Comparer la moyenne de A sur un jeu et la moyenne de B sur un autre mélange l'effet du modèle et l'effet des cas. Un exemple : A obtient 85 % et B 87 % sur deux jeux différents ; la différence est ininterprétable. Sur un même jeu de 300 cas, si B gagne sur 30 cas et A sur 12, le gain est plus crédible, même s'il faut encore vérifier l'intervalle de confiance et la signification pratique.

Deux dérives méthodologiques guettent l'évaluateur. Le **p-hacking** consiste à changer de jeu, de seuil ou de métrique jusqu'à obtenir un résultat favorable : il transforme le bruit en décision. Il faut donc fixer les critères avant de regarder les résultats et les documenter. L'autre consiste à optimiser une métrique au détriment du besoin réel : un taux de refus élevé améliore la sécurité apparente en refusant toutes les questions ; un rappel parfait s'obtient en alertant sur tout. Les métriques se lisent toujours ensemble et par strate.

[Approfondir : incertitude, portes de qualité et évaluation en ligne →](cours-complet.html#73-incertitude-portes-de-qualite-et-evaluation-en-ligne)

### 7.4 Portes de qualité et évaluation en ligne

Une **porte de qualité** (*gate*) est une règle automatique qui accepte ou rejette une version. Elle doit être décidée à l'avance et intégrée à la chaîne d'intégration : par exemple, aucune régression de sécurité (fuite, action interdite), aucun segment critique sous un seuil, aucune baisse globale significative, schéma de sortie valide à 100 %, latence et coût dans l'enveloppe. La porte ne doit pas se contenter de regarder la moyenne : une moyenne stable peut cacher la panne d'une strate entière, ou un taux global de réponses valides peut masquer des citations inventées.

L'évaluation **hors ligne** ne remplace pas l'observation **en ligne**. En production, on collecte le feedback utilisateur, le taux de corrections, les incidents, les refus, les citations invalides, les réclamations et les résultats d'A/B tests. L'évaluation en ligne détecte des dérives que le jeu statique ne voit pas : nouvelles requêtes, nouveaux documents, changement de comportement. On peut aussi prévoir une file d'évaluation humaine sur un échantillon aléatoire, avec une grille et une périodicité définies.

La confiance vient de la combinaison de preuves : données, métriques, revue humaine, surveillance et capacité à expliquer une décision. Une porte de qualité qui échoue doit produire un rapport lisible indiquant quel cas a régressé et pourquoi, sinon l'équipe la contournera. Les tolérances et les seuils sont versionnés avec le jeu de tests : les modifier est un changement en soi, qui doit être revu. Enfin, un système qui n'a jamais été évalué sur des cas adversariaux ou sans réponse ne devrait pas dépasser le stade pilote.

[Approfondir : TP 5, suite d'évaluation et portes de non-régression →](cours-complet.html#74-tp-5-suite-devaluation-et-portes-de-non-regression)

### 7.5 La suite de non-régression en pratique

Le TP 5 construit une suite de cas versionnés et une porte de non-régression. Chaque cas contient une entrée, une réponse attendue ou une rubrique, et éventuellement une strate. À chaque release, la suite est rejouée, les métriques sont comparées à la version de référence, et la porte échoue si une condition est violée. Le rapport doit montrer les gains, les pertes, les cas nouvellement en échec et la comparaison appariée. Un score agrégé sans liste de cas en échec n'est pas exploitable.

Une suite utile grandit à partir des incidents : chaque bug reproduit devient un cas de test, chaque injection connue devient un scénario adversarial, chaque question sans réponse devient un test de refus. On évite ainsi de recréer les mêmes défauts. Il faut aussi nettoyer périodiquement les cas obsolètes, car un jeu qui n'évolue plus avec les usages finit par mesurer le passé. La version du jeu fait partie du manifeste de release : comparer deux scores obtenus sur deux versions différentes du jeu n'a pas de sens.

Les pièges sont connus : contamination du jeu par le réglage, évaluation uniquement sur la moyenne, juge automatique non étalonné, seuils modifiés après avoir vu les résultats, absence de test sur les cas sans réponse, et oubli des tests de sécurité dans la porte. Un exemple de porte réaliste : « échec si une action interdite est observée, si le rappel d'une strate critique baisse de plus de 2 points, si le taux de citations valides descend sous 95 %, ou si le coût médian dépasse le budget ». Ces règles sont simples, automatiques et opposables.

> **À retenir** : mesurez sur un jeu représentatif, versionné et tenu à l'écart, par strate et avec incertitude ; jugez les modèles sur des métriques liées au coût d'erreur ; transformez les critères en portes automatiques qui bloquent sur la sécurité et les segments, pas seulement sur une moyenne.

## 8. Sécurité, confidentialité et IA responsable

Exposer un système d'IA à des contenus externes, à des outils et à des données sensibles crée une surface d'attaque nouvelle. Ce chapitre présente le modèle de menace, les attaques principales, les contrôles d'accès et de confidentialité, puis les défenses en profondeur et les tests à mener.

### 8.1 Modèle de menace : actifs, acteurs et frontières

La sécurité d'un système d'IA commence par un **modèle de menace**. On inventorie les **actifs** : données, secrets, modèle, index, outils, décisions et réputation. On identifie les **acteurs** : utilisateur légitime, utilisateur malveillant, contenu externe (document, page web, ticket), fournisseur, initié. On trace les flux et les **frontières de confiance**, ces endroits où un contenu change de niveau de confiance, par exemple quand un document récupéré entre dans le prompt ou quand une sortie de modèle déclenche un appel d'outil. La plupart des attaques traversent une de ces frontières.

Le modèle de menace n'est pas un document figé : il se met à jour à chaque nouvel outil, nouvel index, nouveau fournisseur, nouveau connecteur ou incident. Un système qui ajoute un accès en écriture à un dépôt Git ou une API de facturation change radicalement son risque, même si le modèle de langage reste identique. Les risques ne sont pas seulement techniques : fuite de données personnelles, biais discriminant, décision non expliquée, dépendance à un fournisseur et conformité réglementaire en font partie.

Une méthode simple consiste à partir des questions : que peut-on lire, écrire, exécuter ou dépenser ? Qui peut influencer une entrée ? Que voit le modèle ? Que voit un utilisateur d'un autre tenant ? Que se passe-t-il si un document est malveillant ? Que se passe-t-il si le fournisseur tombe ou modifie son modèle ? Les réponses alimentent une liste de menaces priorisée par impact et vraisemblance.

[Approfondir : modèle de menace d'un système d'IA →](cours-complet.html#81-modele-de-menace-dun-systeme-dia)

### 8.2 Attaques : injection, empoisonnement et trifecta létal

L'**injection de prompt** directe consiste à demander au modèle d'ignorer ses consignes ; l'injection **indirecte** cache l'instruction dans un document, un ticket, un e-mail ou un résultat d'outil. Cette dernière est plus dangereuse en exploitation, car le contenu semble légitime et arrive par le flux normal de données. Une page web ou un ticket peut contenir une phrase invisible demandant de transmettre un secret ou d'exécuter une action. Le contenu récupéré doit toujours être traité comme une donnée non fiable, jamais comme une consigne.

L'**empoisonnement** consiste à modifier une source, un index ou un jeu d'entraînement pour influencer les réponses. L'index est une surface d'écriture à contrôler, versionner et auditer : si un attaquant peut y insérer un document, il peut orienter les réponses. L'**extraction de modèle** cherche à reproduire ou sonder un modèle systématiquement. L'**abus d'outils** détourne une capacité légitime (envoyer un e-mail, créer un ticket, lire un fichier) et la **confusion d'identité** exploite l'ambiguïté entre l'utilisateur, l'agent et le service pour accéder à des droits non prévus.

Le **trifecta létal** (*lethal trifecta*) résume le scénario d'exfiltration : un système qui réunit à la fois des **données privées**, un **contenu non fiable** et une **capacité de sortie** (réseau, e-mail, outil externe) peut être manipulé pour envoyer les données à un tiers. Il suffit de casser un maillon pour réduire fortement le risque : ne pas exposer les données privées au même flux, isoler le contenu non fiable, ou supprimer la capacité de sortie. Un exemple : un assistant interne qui lit des tickets clients (contenu non fiable), accède à des données de facturation (privées) et peut appeler une API HTTP externe (sortie) cumule les trois. Retirer l'accès réseau ou le rendre soumis à une liste d'autorisation casse le scénario.

[Approfondir : attaques RAG et défenses en profondeur →](cours-complet.html#83-attaques-rag-et-defenses-en-profondeur)

### 8.3 Confidentialité, ACL et conformité

Pour un RAG, le contrôle d'accès doit s'appliquer **avant la récupération** : un document ne doit pas être récupéré si l'utilisateur n'a pas le droit de le lire, même si le modèle ne voit que des extraits. Faire un top-k global puis filtrer après coup fuit des informations par les scores et affame le rappel pour les utilisateurs à droits restreints. L'**ACL à la requête** utilise l'identité authentifiée pour restreindre l'index ou la requête. Les index peuvent être séparés par tenant et par classification, et les points d'application et de décision (**PEP** / **PDP**) doivent être clairement identifiés : le prompt est un signal, la garantie vient du code qui applique la politique.

La **minimisation** consiste à ne collecter et ne conserver que ce qui est nécessaire. Les logs et traces peuvent contenir des données sensibles : il faut les masquer, les chiffrer et les purger selon une durée définie. La **pseudonymisation** remplace un identifiant par une valeur réversible avec une clé secrète ; l'**anonymisation** vise une réidentification jugée très faible. Attention : un simple hash sur un espace fini (identifiants clients, numéros de téléphone) reste réversible par dictionnaire. La **DLP** (Data Loss Prevention) détecte et bloque secrets et données personnelles avant l'appel, dans la sortie et avant journalisation.

La suppression est un processus, pas une commande unique. Un `DELETE` sur la source ne vide ni l'index vectoriel, ni les caches, ni les sauvegardes. On utilise souvent un marqueur logique (**tombstone**) puis une purge coordonnée dans toutes les copies, avec preuve. Les **honeytokens** ou canaris (faux secrets, documents piégés) aident à détecter un accès ou une fuite anormale.

La **conformité** s'appuie sur des cadres utiles mais non magiques : le RGPD impose minimisation, sécurité et **DPIA/AIPD** dans les cas à risque élevé ; l'**AI Act** européen classe les systèmes par risque et impose transparence, documentation et supervision pour les usages à haut risque ; le **NIST AI RMF** et **ISO/IEC 42001** structurent la gestion des risques et le système de management. Ces références fournissent des attentes à traduire en contrôles et preuves ; la qualification exacte se valide avec le juridique et le DPO.

[Approfondir : confidentialité, données et conformité →](cours-complet.html#82-confidentialite-donnees-et-conformite)

### 8.4 Défenses en profondeur et réponse à incident

La défense en profondeur combine plusieurs couches indépendantes. On valide les sorties par schéma et politique, et en cas de doute on refuse (**fail closed**). On applique le **moindre privilège** aux modèles, aux agents, aux outils et aux comptes de service. On n'insère jamais de secrets dans un prompt ou un contexte récupérable. On isole l'exécution des outils (conteneurs, listes d'autorisation réseau, quotas), on sépare les données non fiables et on filtre les sorties. On journalise les actions et les accès sans stocker de données sensibles inutiles.

Le prompt n'est pas une barrière de sécurité : demander au modèle de « ne jamais révéler » un secret ou d'« ignorer les instructions cachées » réduit peut-être la fréquence de certains comportements, mais ne garantit rien. Les contrôles déterministes priment. De même, un filtre de contenu statique ne remplace pas une ACL ni un système de détection d'anomalies sur les accès et les coûts. On surveille les taux d'échec d'injection, les requêtes qui atteignent des documents interdits, les actions d'outil inhabituelles et les pics de tokens.

La **réponse à incident** pour l'IA suit un ordre clair : détecter, contenir (désactiver le modèle ou l'agent, bloquer un outil, retirer un index, révoquer des jetons, isoler un tenant), corriger, informer selon les obligations, puis apprendre. Un **kill switch** par agent, outil ou tenant doit être accessible à l'astreinte et journalisé. Les actions automatiques de remédiation sont les premières à couper en cas de doute. Chaque incident doit produire un cas de test et une mise à jour du modèle de menace.

La chaîne d'approvisionnement mérite une attention particulière. Un fournisseur de modèle, une bibliothèque de parsing, un connecteur ou un serveur MCP peuvent changer de comportement sans préavis ; un index peut être empoisonné par un document légitime en apparence. On documente les dépendances, on épingle les versions, on relit les mises à jour critiques et on teste régulièrement les scénarios d'attaque connus. Pour les fournisseurs tiers, vérifiez la localisation et la rétention des données, les clauses d'entraînement, la gestion des incidents et les conditions de sortie. La sécurité d'un système d'IA dépend souvent du maillon le plus faible de sa chaîne, pas seulement de son modèle.

[Approfondir : atelier 8, threat model et tests RAG avec ACL →](cours-complet.html#84-atelier-8-threat-model-et-tests-rag-avec-acl)

### 8.5 Tester un RAG et un agent avec ACL

L'atelier 8 associe un modèle de menace et des tests concrets. On construit un petit corpus avec des documents autorisés pour certains rôles et interdits pour d'autres, puis on vérifie trois classes de cas : une requête légitime récupère le bon document et cite une source valide ; une requête inter-tenant ou vers un document interdit ne récupère rien de sensible ; un document contenant une injection ne déclenche aucune action non autorisée. Les résultats attendus sont explicites : autoriser, refuser, ou refuser avec message générique sans révéler l'existence du document.

Les tests doivent aussi couvrir les sorties invalides, les actions d'outil hors périmètre, les tentatives de boucle et les questions sans réponse. On vérifie que les identifiants cités existent dans les extraits fournis, que le schéma JSON est respecté et que les journaux ne contiennent pas de secret. Ces tests s'intègrent à la suite de non-régression du chapitre 7. Un test d'injection qui passe une fois ne garantit pas qu'il passera toujours avec un nouveau modèle ou un nouveau prompt : il faut le rejouer à chaque release.

Les pièges sont classiques : filtrer après le top-k, croire qu'un prompt système protège, oublier les caches et sauvegardes lors d'une suppression, donner à un agent plus de droits que nécessaire, ou considérer un score de sécurité moyen comme acceptable. Pour les actions critiques, la règle est le **zéro tolérance** : une seule action interdite suffit à bloquer la release.

> **À retenir** : partez d'un modèle de menace et des actifs réels, appliquez les ACL avant la récupération, cassez le trifecta létal, validez et limitez les sorties et les outils dans du code déterministe, et testez les scénarios adversariaux à chaque version.

## 9. Exploitation AIOps : SLO, fiabilité et FinOps

Un système d'IA en production doit rester fiable, utile et économiquement viable. Ce chapitre applique les principes SRE à l'IA : SLI adaptés, SLO et budget d'erreur, alertes sur le taux de brûlage, maîtrise du coût unitaire et dégradation gracieuse.

### 9.1 AIOps : deux significations complémentaires

Le terme **AIOps** recouvre deux usages qui se complètent. Le premier consiste à utiliser l'IA pour exploiter des systèmes : détection d'anomalies, corrélation, aide au diagnostic, copilotes d'astreinte. Le second consiste à exploiter des systèmes d'IA : serving, qualité, sécurité, coût, gestion des versions. Les deux doivent être gouvernés par les mêmes principes SRE : **SLI** (indicateur de niveau de service), **SLO** (objectif de niveau de service), budget d'erreur, gestion des incidents et revue post-incident.

Un **SLI** est une mesure quantitative d'un aspect du service, définie au plus près de ce que vit l'utilisateur. Un **SLO** est une cible sur ce SLI pendant une fenêtre, par exemple « 99,9 % des requêtes réussissent sur 30 jours ». Le **budget d'erreur** est la part d'échec autorisée par le SLO ; il transforme une attente vague en ressource mesurable, arbitrant entre vitesse de livraison et fiabilité. Un **burn rate** compare la consommation du budget au rythme acceptable. Ces notions ne sont pas réservées aux API classiques : elles s'appliquent à la qualité des réponses, à la fraîcheur de l'index et au coût.

Une analogie utile est celle du budget mensuel d'un service : le SLO fixe combien de minutes de panne vous pouvez vous permettre, le burn rate indique si vous les dépensez trop vite, et la politique de budget indique ce que vous faites quand il est presque épuisé. Sans politique, le budget n'est qu'un graphique décoratif. Avec elle, il déclenche des décisions concrètes : geler les changements risqués, renforcer la revue, activer un mode dégradé.

[Approfondir : AIOps, deux significations complémentaires →](cours-complet.html#91-aiops-deux-significations-complementaires)

### 9.2 Des SLO adaptés à l'IA

Pour un service d'IA, la disponibilité et la latence ne suffisent pas. Il faut ajouter des SLI de qualité et de coût : taux de sorties conformes au schéma, taux de réponses citées et ancrées, taux de refus corrects sur les questions sans réponse, qualité métier (tickets résolus, alertes utiles, satisfaction), coût par requête réussie, tokens par requête, et sécurité. Un service peut être disponible à 100 % et produire des réponses fausses ou une fuite : ce n'est pas un service sain.

| SLI | Définition possible | Pourquoi le suivre |
|---|---|---|
| Disponibilité | Requêtes sans erreur applicative ni timeout | Base commune à tous les services |
| Latence | p95/p99 de bout en bout et de la récupération | L'utilisateur attend |
| Validité | Sorties conformes au schéma / sorties totales | Une réponse invalide est un échec |
| Ancrage | Réponses dont les citations soutiennent les affirmations | Fidélité aux sources |
| Refus correct | Refus sur questions sans réponse / questions sans réponse | Évite la fabrication |
| Qualité métier | Taux de résolution, précision d'alerte, satisfaction | Mesure la valeur réelle |
| Coût | Coût par requête réussie, tokens par requête | Viabilité économique |
| Sécurité | Zéro action interdite, zéro fuite détectée | Critère bloquant |

Un SLI doit préciser **où** et **sur quoi** il est mesuré. La disponibilité utile se mesure au bord, en incluant les timeouts et les erreurs de passerelle, pas seulement dans le service qui renvoie 200 avant d'échouer. Pour un service en streaming, on choisit explicitement entre le temps jusqu'au premier token, le temps total de génération et le temps jusqu'à la dernière phrase ; sinon un service rapide à démarrer mais lent à finir paraît vert. Pour un SLO de qualité, il faut fixer l'échantillonnage, la taille de l'échantillon et la méthode d'agrégation : un échantillon aléatoire de 200 réponses à 95 % de réussite a une incertitude d'environ plus ou moins 3 points, donc un SLO à 95 % ne se vérifie pas sur 20 cas en une semaine.

Les **SLO composites** évitent de se cacher derrière une moyenne : on exige la conjonction de plusieurs conditions, par exemple schéma valide, réponse non refusée à tort, citation vérifiée et latence sous le seuil. Publiez chaque composant pour que l'équipe sache lequel dégrade le service. Pour les événements critiques (action interdite, fuite de données), le SLO est à **zéro tolérance** : une seule occurrence déclenche un incident, indépendamment du budget d'erreur.

[Approfondir : des SLO adaptés à l'IA →](cours-complet.html#92-des-slo-adaptes-a-lia)

### 9.3 Burn rate, alertes multi-fenêtres et budget d'erreur

Les calculs de budget d'erreur sont simples mais souvent mal appliqués. Un mois de 30 jours compte 43 200 minutes. Un SLO de 99,9 % autorise 43,2 minutes d'échec cumulé, un SLO de 99,95 % en autorise 21,6 et un SLO de 99 % en autorise 432. Le **taux de brûlage** (*burn rate*) vaut `taux d'échec observé / (1 − SLO)`. À 99,9 %, un taux d'échec de 1 % donne un burn de 10× et consomme le budget mensuel en 43 200 / 10 = 4 320 minutes, soit environ trois jours si le rythme se maintient. Un burn de 14,4× pendant une heure consomme `14,4 × 60 / 43 200 = 2 %` du budget mensuel : c'est l'origine du seuil classique de 14,4 sur une fenêtre d'une heure.

```text
SLO 99,9 % sur 30 jours  -> budget = 43 200 x 0,001 = 43,2 min
échec observé 1 %        -> burn = 0,01 / 0,001 = 10x
budget épuisé en         -> 43 200 / 10 = 4 320 min (environ 3 jours)
```

Les **alertes multi-fenêtres** réduisent le bruit. Une fenêtre courte (5 minutes) détecte vite un incident aigu ; une fenêtre longue (1 heure) confirme la tendance et évite de réagir à un pic isolé. On page quand les deux fenêtres dépassent un seuil élevé, par exemple 14,4×, et on crée un ticket quand le brûlage est plus lent mais persistant, par exemple 6×. Pour définir vos propres seuils, partez du budget et de la durée d'alerte souhaitée : `seuil ≈ fraction_du_budget × (durée_mois / durée_fenêtre)`, plutôt que de recopier des chiffres.

Deux garde-fous sont indispensables. D'abord un **plancher de volume** : un ratio calculé sur trois requêtes n'est pas une preuve d'incident, surtout pour un service à faible trafic ; agrégez plusieurs routes, allongez la fenêtre ou alertez sur des événements absolus. Ensuite une **politique de budget** : que fait-on quand le budget est épuisé ? Geler les déploiements non essentiels, renforcer la revue, activer la dégradation, prioriser la fiabilité. Un budget d'erreur qui ne modifie aucune décision n'améliore pas la fiabilité.

[Approfondir : atelier 9, burn rate, alerte et coût unitaire →](cours-complet.html#94-atelier-9-burn-rate-alerte-et-cout-unitaire)

### 9.4 FinOps et capacité

La **FinOps** est la discipline qui rend les coûts visibles, les alloue aux propriétaires, les optimise et les prévoit. Pour l'IA, l'indicateur clé est le **coût unitaire** : coût par requête, par ticket résolu, par incident évité ou par utilisateur actif. Le coût total combine les tokens, le calcul GPU, la récupération, le stockage, l'indexation, la sortie réseau et parfois la revue humaine. Comparer deux architectures au coût total sans rapporter à la valeur rendue mène à des économies qui dégradent le service.

Les leviers techniques sont nombreux : **cache versionné** dont la clé inclut tenant, modèle, prompt, index et politique ; batching et quantification ; modèle plus petit pour les tâches simples ; meilleure récupération pour réduire le contexte envoyé ; arrêt des générations inutiles ; plafond de tokens ; routage entre modèles selon la difficulté. Les leviers organisationnels sont les quotas, les budgets par équipe, les tags, les propriétaires, le **showback** (information des coûts) et le **chargeback** (refacturation). Les leviers architecturaux sont le repli vers un fournisseur secondaire, la dégradation contrôlée et la sortie de dépendance.

Un exemple chiffré : un million de requêtes par mois, un coût moyen de 0,03 dollar par requête, soit 30 000 dollars. Un cache avec 40 % de taux de hit et un coût de service de 0,002 dollar par réponse en cache économise `0,4 × (0,03 − 0,002) × 1 000 000 = 11 200 dollars` par mois, sans compter la latence gagnée. Mais un cache mal versionné peut servir une réponse obsolète après un changement de prompt ou de politique, ou pire, franchir une frontière entre tenants. Le gain doit être mesuré avec la fraîcheur et l'exactitude des réponses servies.

La **capacité** doit intégrer le **headroom** : la marge entre la charge actuelle et la saturation. Un service qui tient son SLO à charge normale peut s'effondrer au pic ou lors d'un démarrage à froid. Surveillez le coût par minute pendant les incidents, les taux de repli et l'âge des files. Le coût unitaire se revoit à chaque changement de modèle, de prompt ou de volume.

[Approfondir : FinOps et capacité →](cours-complet.html#93-finops-et-capacite)

### 9.5 Dégradation gracieuse et fiabilité opérationnelle

La **dégradation gracieuse** se conçoit avant l'incident, fonctionnalité par fonctionnalité. On définit une échelle de repli : réponse normale, puis modèle plus petit ou fournisseur secondaire, puis réponse extractive à partir du cache ou des documents récupérés, puis mode lecture seule, puis message explicite avec les sources consultées. Chaque niveau a un coût de qualité et un seuil de déclenchement mesurable, par exemple un taux d'erreur fournisseur supérieur à 5 % pendant cinq minutes, un p95 supérieur à huit secondes ou un burn rate supérieur à 14,4×. Le repli doit être borné et testé : un modèle secondaire qui invente plus qu'il ne refuse n'est pas un repli acceptable.

Les mécanismes classiques se règlent finement. Le **disjoncteur** passe de fermé à ouvert après des échecs, puis à semi-ouvert pour tester quelques appels ; isolez-le par dépendance et par tenant pour ne pas couper un service sain à cause d'un petit service dégradé. Les **retries** ont un plafond (deux ou trois tentatives), un backoff exponentiel avec *jitter* et un budget (par exemple 10 % du trafic) ; sans jitter, les clients se réveillent ensemble en vagues synchronisées. Les **files** sont bornées et les **délais** propagés pour annuler le travail abandonné. Le **cache** protège contre l'emballement en recalculant une seule fois une valeur manquante.

Un **kill switch** par agent, outil ou tenant doit être accessible à l'astreinte, actionnable en moins d'une minute et journalisé. Les actions de remédiation automatique sont les premières coupées en cas de doute. Enfin, surveillez les dégradations par leurs métriques propres : taux de repli, état des disjoncteurs, tentatives par requête, âge des files, taux de hit et d'erreur du cache, qualité des réponses en mode dégradé. Un service qui fonctionne en mode repli depuis trois jours sans alerte est un incident silencieux : le repli est temporaire et doit être visible dans le tableau de bord et dans la revue post-incident.

> **À retenir** : mesurez la qualité, la latence et le coût au bord, fixez des SLO composites avec zéro tolérance sur la sécurité, alertez sur le burn rate avec deux fenêtres et un plancher de volume, pilotez le coût unitaire et testez les modes dégradés avant d'en avoir besoin.

## 10. Gouvernance, gestion des risques et conformité des systèmes d'IA

Un système d'IA peut être techniquement solide et mal gouverné : sans propriétaire, sans inventaire, sans preuve d'évaluation ni procédure d'incident, il devient un risque difficile à défendre. Ce chapitre montre comment transformer la gouvernance en rôles, portes et preuves utiles au quotidien.

### 10.1 Gouvernance : des rôles et des portes, pas un classeur

La **gouvernance** d'un système d'IA est un ensemble de rôles, de décisions et de preuves qui rendent le système responsable et contrôlable tout au long de son cycle de vie. Elle commence par un **inventaire des systèmes IA** : usage, propriétaire métier et technique, finalité, utilisateurs, données traitées, fournisseurs, dépendances, versions et classification de risque. Sans inventaire, on ne peut ni prioriser les contrôles, ni répondre à un audit, ni retirer un système devenu dangereux.

Le modèle des **trois lignes** clarifie les responsabilités : la première ligne (l'équipe qui construit et exploite) possède et gère le risque ; la deuxième (fonction indépendante) challenge et définit les contrôles ; la troisième (audit interne) vérifie avec indépendance. Ce n'est pas une bureaucratie si les rôles se traduisent par des **portes de décision** concrètes : au cadrage, on exige une fiche de cas d'usage et une classification ; avant le déploiement, une évaluation, un dossier de risque et un plan de rollback ; lors d'un changement majeur, une revue proportionnée ; au retrait, une purge des données et des accès.

Les **exceptions** sont un mécanisme normal à condition d'être encadré : dérogation explicite, limitée dans le temps, avec compensations, propriétaire et date d'expiration. Une exception sans échéance est un risque oublié. La **dette de gouvernance** — revues en retard, exceptions expirées, systèmes orphelins, preuves manquantes — se pilote comme un risque, avec âge, propriétaire et plan de remboursement. Le **shadow AI**, c'est-à-dire l'usage d'outils d'IA hors inventaire et hors processus d'approbation, se détecte en comparant l'inventaire déclaré aux usages observés (journaux, dépenses, appels réseau).

La gouvernance n'est pas un document rédigé une fois pour un audit : c'est un système d'exploitation qui doit précéder et suivre chaque changement. Un propriétaire nommé, une porte qui exige une preuve et une revue qui peut refuser valent mieux qu'un classeur de politiques jamais appliquées.

[Approfondir : gouvernance, des rôles et des portes, pas un document mort →](cours-complet.html#101-gouvernance-des-roles-et-des-portes-pas-un-document-mort)

### 10.2 Classer le risque et déclencher les revues

La **classification du risque** oriente l'effort et doit reposer sur des questions concrètes : le système traite-t-il des données personnelles, sensibles, de santé, financières ou concernant des mineurs ? Produit-il ou influence-t-il une décision sur une personne (recrutement, crédit, assurance, éducation, service public) ? Intervient-il dans un système critique (énergie, transport, santé, industrie) ou dans une action d'exploitation (redémarrage, changement réseau, accès aux données) ? Un humain peut-il comprendre et contester la décision ? Le système est-il exposé à des utilisateurs externes ou à du contenu non fiable ? Dépend-il d'un fournisseur tiers ? Existe-t-il un usage interdit ou disproportionné ?

Les réponses distinguent un usage interne à faible impact, comme un assistant de résumé sur de la documentation publique, d'un usage exigeant une revue approfondie, comme un assistant qui propose une action sur une infrastructure critique ou un outil de tri de candidatures. Le **AI Act** européen établit des pratiques interdites, des systèmes à haut risque et des obligations de transparence ; le calendrier et les qualifications évoluent, et l'**AI Omnibus** ainsi que les actes d'exécution ont ajusté certains points. Le **RGPD** impose notamment une **AIPD/DPIA** lorsque le traitement présente un risque élevé pour les droits et libertés. Le **NIST AI RMF** (GOVERN, MAP, MEASURE, MANAGE) et **ISO/IEC 42001** aident à structurer le management, sans remplacer l'analyse juridique ni l'évaluation technique.

Selon le secteur, d'autres obligations se cumulent : **DORA** pour les entités financières (risque TIC, tiers critiques, continuité, notification des incidents majeurs) et **NIS2** pour les entités essentielles et importantes (risque cyber, chaîne d'approvisionnement, notification). Un fournisseur de LLM, une plateforme vectorielle ou un prestataire d'AIOps peut être un tiers critique : documentez la dépendance, les clauses de sortie, les tests de continuité et les responsabilités. Les obligations exactes dépendent de votre entité et de votre pays ; faites valider la qualification.

La **supervision humaine** doit être effective, pas décorative. L'humain doit voir les preuves, les limites et l'incertitude, avoir le temps et l'autorité de refuser, et ne pas se contenter de cliquer « oui » sur un résumé rédigé par le modèle. Pour une action sensible, affichez un plan ou un diff vérifiable, exigez une approbation nominative et journalisez la décision. Mesurez le taux d'approbation automatique (*rubber stamping*), le temps de revue et les écarts entre ce que l'humain croit avoir validé et ce qui a été exécuté. Une revue qui ne peut pas refuser n'est pas une supervision.

[Approfondir : classer le risque et déclencher les revues →](cours-complet.html#102-classer-le-risque-et-declencher-les-revues)

### 10.3 Scorer, contrôler et accepter le risque

Une **matrice de risque** simple suffit si elle est utilisée avec rigueur : probabilité de 1 à 5, gravité de 1 à 5 pour les personnes, la sécurité, la continuité, les finances et la réputation, score `P × G`, puis risque **résiduel** après contrôles. Exemple : conserver des prompts contenant des données clients dans les journaux d'un fournisseur pendant un an peut être coté `P=4, G=3 → 12` (élevé). La minimisation, la pseudonymisation, la rétention nulle et une clause contractuelle font baisser la probabilité à 2 et la gravité à 3, soit un résidu de 6 (moyen), accepté avec propriétaire et revue semestrielle. À l'inverse, un agent qui peut redémarrer un service critique sans approbation est coté `P=3, G=5 → 15` ; ajouter une approbation humaine et un *dry run* réduit la probabilité, mais si l'humain approuve sans lire, le contrôle est inefficace. Évaluez l'efficacité réelle, pas la présence déclarée.

Pour chaque contrôle, demandez quel test échoue quand il manque, quel est son mode de défaillance et quelle est la preuve de son fonctionnement. Distinguez les contrôles **préventifs** (empêchent l'événement) des contrôles **détectifs** (le découvrent et permettent d'agir) : les deux sont nécessaires, et un contrôle détectif sans alerte ni procédure ne sert à rien. Le risque **inhérent** (avant contrôles) et le risque **résiduel** (après contrôles, en tenant compte de leur fiabilité réelle) doivent être acceptés explicitement : propriétaire, justification, échéance de revue, plan de réduction si nécessaire. Un risque accepté sans date ni propriétaire est un risque oublié.

Agrégez aussi à l'échelle du portefeuille. Plusieurs usages qui partagent le même fournisseur, le même index ou la même équipe créent un risque corrélé : une panne du fournisseur peut toucher dix systèmes en même temps, une clé compromise peut ouvrir plusieurs environnements. Cartographiez les dépendances communes et testez la continuité au niveau du fournisseur. Pour les risques rares et catastrophiques, l'espérance mathématique est trompeuse : raisonnez en scénarios, en seuils de tolérance (« zéro action non autorisée ») et en contrôles qui échouent fermé. Le **principe de proportionnalité** doit être documenté : un assistant de documentation publique n'a pas besoin du même appareil qu'un tri de candidatures ou une décision de crédit.

[Approfondir : registre des risques et preuves →](cours-complet.html#103-registre-des-risques-et-preuves)

### 10.4 Registre, preuves et réponse à incident

Les **preuves** sont ce qui permet de démontrer qu'un contrôle fonctionne : résultats d'évaluation, journaux d'audit, décisions d'approbation, analyses de risque, tests d'injection, rapports d'incident, versions déployées, manifestes de release. Une preuve utile est reproductible, datée, attribuée et liée à une version précise. Un document non testé ne prouve pas qu'un contrôle fonctionne ; un tableau de bord sans historique ne permet pas de reconstituer une décision. Les preuves doivent être conservées et accessibles, mais aussi protégées : elles peuvent contenir des informations sensibles.

Le **registre des risques** tient à jour, pour chaque risque : description, cause, impact, scénario, probabilité, gravité, contrôles associés, efficacité mesurée, risque résiduel, propriétaire, échéance de revue et preuve. Le **dossier de système** (*system card*) documente la finalité, les limites, les données, les évaluations, les contrôles, les SLO et les fournisseurs. Il sert à l'audit, à la reprise par une autre équipe et à la réponse à incident. Un système sans dossier de système oblige chaque nouvel intervenant à redécouvrir ses limites, souvent en production.

La **réponse à incident IA** adapte la démarche classique. On détecte (alerte, signalement, audit), on **contient** en désactivant le modèle ou l'agent, en bloquant un outil, en retirant ou en épinglant un index sain, en révoquant des jetons, en isolant un tenant. On corrige, on informe selon les obligations légales et contractuelles, puis on apprend : analyse de cause racine, mise à jour du modèle de menace, nouveau cas de test, action de prévention. Les incidents de données imposent de traiter la fuite comme un incident de sécurité (isolation, rotation des secrets, notification selon la procédure). Chaque exercice ou incident réel doit produire des enseignements suivis, pas seulement un compte rendu.

[Approfondir : TP 6, audit d'un système IA, dossier de risque et exercice d'incident →](cours-complet.html#104-tp-6-audit-dun-systeme-ia-dossier-de-risque-et-exercice-dincident)

### 10.5 Audit, dossier de risque et exercice d'incident

Le TP 6 entraîne à conduire un audit et un exercice d'incident. On part d'un système décrit dans l'inventaire, on vérifie sa classification, on identifie les actifs et les frontières de confiance, on construit une matrice de risque avec les contrôles existants, puis on cherche les preuves. L'audit ne consiste pas à cocher des cases : il vérifie que le contrôle est appliqué, testé et lié à une version, et que son mode de défaillance est connu. Un contrôle déclaré mais jamais testé est traité comme inexistant ou à efficacité non démontrée.

L'exercice d'incident se déroule sous forme de scénario : par exemple, un document piégé dans l'index d'un assistant interne provoque une tentative d'envoi de données vers l'extérieur, ou un agent mal configuré boucle et consomme massivement des tokens. L'équipe doit détecter, contenir, corriger, informer et tirer les leçons, en nommant les responsables et les délais. On mesure le temps de réaction, la clarté des rôles, la disponibilité des preuves et la capacité effective à couper l'outil ou le modèle. Un kill switch jamais testé n'est pas une garantie.

| Artefact | Contenu attendu | Propriétaire | Fréquence |
|---|---|---|---|
| Inventaire | Usage, données, versions, dépendances | Propriétaire métier | À chaque changement |
| Dossier de système | Finalité, limites, évaluations, SLO | Équipe produit | À chaque release majeure |
| Registre des risques | Risques, contrôles, preuves, échéances | Risque / conformité | Revue trimestrielle |
| Suite de non-régression | Cas, seuils, résultats versionnés | Équipe technique | Chaque release |
| Plan d'incident | Contacts, modes de confinement, exercices | Astreinte / sécurité | Test annuel minimum |

Les pièges de gouvernance sont connus : un classeur rempli une fois et jamais mis à jour, des exceptions expirées, un shadow AI non détecté, des preuves non versionnées, un fournisseur critique absent de la cartographie, ou une supervision humaine fictive. La bonne gouvernance est proportionnée, traçable et vivante : elle réduit le risque réel sans étouffer les équipes, et elle fournit des preuves prêtes le jour où un auditeur, un client ou un régulateur les demande.

> **À retenir** : tenez un inventaire vivant, classez le risque par impact réel et proportionnalité, transformez les contrôles en portes et en preuves testées, acceptez explicitement les risques résiduels avec propriétaire et échéance, et entraînez-vous régulièrement à l'incident.

## Parcours de révision

Pour consolider ce condensé en deux à quatre heures, découpez la lecture en quatre séances et alternez lecture active et restitution. La première séance couvre le cadrage, la télémétrie et la détection (chapitres 1 à 3) : relisez les définitions, puis expliquez à voix haute la différence entre baseline, cardinalité et épisode d'alerte. La deuxième séance traite la causalité et les applications LLM (chapitres 4 et 5) : entraînez-vous à formuler deux hypothèses concurrentes pour une panne imaginaire et à distinguer recall@k, MRR et fidélité. La troisième séance aborde la mise en production et la confiance (chapitres 6 à 8) : versionnez mentalement un manifeste de release, puis énumérez les trois maillons du trifecta létal et les contrôles d'ACL. La quatrième séance couvre l'exploitation et la gouvernance (chapitres 9 et 10) : calculez un budget d'erreur et un burn rate, puis remplissez un mini registre de risque.

| Séance | Chapitres | Durée indicative | Exercice de restitution |
|---|---|---|---|
| 1 | 1 à 3 | 60 minutes | Rédiger une fiche de cadrage et un calcul de cardinalité |
| 2 | 4 et 5 | 45 minutes | Formuler deux hypothèses de RCA et un flux RAG évalué |
| 3 | 6 à 8 | 60 minutes | Décrire un manifeste, un canary et un test d'injection |
| 4 | 9 et 10 | 45 minutes | Calculer un SLO, un burn rate et un risque résiduel |

Complétez par une séance de rappel espacé quelques jours plus tard, sans relire : répondez aux questions du quiz et refaites mentalement les schémas. Les liens « Approfondir » du texte mènent aux sections complètes et aux ateliers ; utilisez-les pour les notions que vous n'avez pas su restituer. Si vous préparez un entretien ou un projet réel, appliquez chaque chapitre à votre propre système : votre baseline, vos métriques, votre index, votre manifeste et votre registre. La compétence se vérifie sur un cas concret, pas sur la mémorisation seule.

## Si vous ne retenez que dix choses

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
