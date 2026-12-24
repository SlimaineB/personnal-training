# Module 1 — Fondations IA pour l'ingénieur

> **Objectifs**
>
> - Distinguer IA symbolique, machine learning, deep learning, LLM et agents, et savoir quel problème chacun adresse.
> - Formuler un problème en prédiction, décision ou génération, avec une baseline, des métriques et un coût d'erreur.
> - Comprendre les bases : features, entraînement/test, sur-apprentissage, métriques, calibration, embeddings et similarité.
> - Expliquer le fonctionnement d'un LLM à haut niveau : tokens, contexte, probabilités, température, sorties structurées et limites.
> - Éviter les erreurs de cadrage : fuite de données, métrique décorrélée du besoin, automatisation d'une décision sensible.

**Durée** : 3 h 30 · **Prérequis** : Python, statistiques de base · **Atelier associé** : cadrage et baseline.

## 1.0 Comprendre les concepts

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

Un **LLM** prédit la distribution du token suivant à partir d'un contexte de tokens (prompt, historique, documents récupérés). Il n'a pas de base de données interne fiable ni de notion garantie de vérité ; il génère du texte plausible. Le **contexte** est la fenêtre maximale (entrée + sortie) ; sa taille, son coût et sa qualité déterminent l'architecture. Les paramètres de décodage (`temperature`, `top_p`, `max_tokens`) contrôlent le compromis diversité/déterminisme : pour une extraction structurée ou une classification, température basse, schéma strict et validation ; pour une brainstorm, température plus élevée.

Les limites sont structurelles : **hallucination** (affirmation fausse mais fluide), **sensibilité au prompt** (ordre, formulation, langue), **fuite de contexte** (données présentes dans le prompt peuvent être répétées), **injection** (un contenu externe peut contenir une instruction), **biais** (données d'entraînement), **coût et latence** (tokens, appels réseau, GPU). D'où les patterns de production : sorties structurées validées par schéma, récupération avec citations et contrôle d'accès, outils bornés, garde-fous déterministes, évaluations reproductibles et humain dans la boucle pour les décisions sensibles.

### 1.3.1 Budget de contexte et coût d'un appel LLM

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

Le prompt occupe ici 3 010 tokens, la réservation 400 et il reste 4 782 tokens de marge ; le pire cas coûte 0,002305 EUR contre 0,001865 EUR pour 180 tokens de sortie. Une `max_tokens` trop grande allonge latence et coût, une limite trop petite tronque les JSON : réglez-la au niveau de la tâche, validez le schéma, et traitez une sortie à la limite comme incomplète.

## 1.4 Atelier — Cadrer un cas d'usage et définir une baseline

**Objectif** : transformer une demande vague en expérience mesurable.

1. Choisissez un cas parmi : tri d'alertes, résumé de postmortem, aide au diagnostic d'incident, recherche dans la documentation interne, génération de runbook. Rédigez une fiche de cadrage comme celle de la section 1.2.
2. Décrivez la **baseline déterministe** actuelle ou une heuristique simple (seuils, règles, `grep`, arbre de décision). Définissez comment vous la mesurerez sur 100 exemples réels ou synthétiques.
3. Définissez les **coûts d'erreur** : faux positif, faux négatif, latence, coût par appel, confidentialité. Traduisez-les en métrique unique si possible (score de coût) et en contraintes dures.
4. Découpez un jeu de 100 exemples en `dev` (50) et `test` (50), avec un déséquilibre réaliste. Écrivez les champs du jeu : entrée, contexte, étiquette ou réponse attendue, source, date, niveau de confiance. Supprimez les secrets et identifiants personnels.
5. Calculez la baseline et le coût sur `dev` uniquement ; notez la métrique et l'intervalle de confiance (voir module 7). Puis testez un modèle simple ou un LLM sur `dev` et comparez. Verrouillez `test` pour la fin.
6. **Livrable** : fiche de cadrage, jeu de données anonymisé, résultats baseline, hypothèses de gain, risques, critère de succès et critère d'abandon (par exemple : « si le coût des faux négatifs dépasse celui de la règle, on abandonne »).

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
