# Module 6 : MLOps et LLMOps : livrer, déployer, revenir en arrière

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Un système d'IA en production est un assemblage de code, de données, de modèles, de prompts, d'index et de politiques. Ce chapitre montre comment versionner cet ensemble, choisir une stratégie de déploiement progressive, dimensionner le serving, et garantir un rollback complet face à la dérive.

## 2. L'intuition

> **À retenir** : versionnez le système entier dans un manifeste, déployez progressivement avec des critères de succès écrits, mesurez TTFT et TPOT sans oublier la qualité, et garantissez un rollback atomique testé face à la dérive.

## 3. La construction mentale

![Carte du chapitre : Module 6 : MLOps et LLMOps : livrer, déployer, revenir en arrière](assets/parcours/06-mlops-llmops-production.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **6.1 Versionner le système, pas seulement le poids**
- **6.2 Déployer avec des portes : shadow, canary, blue/green et A/B**
- **6.3 Servir le modèle : GPU, TTFT, batching et quantification**
- **6.4 Rollback atomique et dérive**
- **6.5 Observabilité et pièges de production**

## 4. Le mécanisme réel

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

### 6.3 Servir le modèle : GPU, TTFT, batching et quantification

Le serving d'un LLM a ses contraintes propres. L'inférence se décompose en **prefill** (traitement parallèle du prompt) et **decode** (génération token par token). Le prefill est limité par le calcul, le decode par la bande passante mémoire. On mesure le **TTFT** (Time To First Token, temps jusqu'au premier token) et le **TPOT** (Time Per Output Token, temps par token de sortie) : un p95 de bout en bout correct peut cacher un TTFT ou un TPOT mauvais, et un service rapide à démarrer mais lent à finir paraît vert à tort.

Le **cache KV** mémorise les clés et valeurs d'attention pour éviter de recalculer le contexte ; il consomme de la mémoire GPU et dépend de la longueur de contexte et de la concurrence. Le **batching continu** ajoute et retire des requêtes à chaque pas de génération pour améliorer le débit et l'utilisation GPU, mais un lot trop agressif dégrade le TPOT des requêtes interactives. La **quantification** représente poids et parfois cache en FP8, INT8 ou INT4 : elle réduit la mémoire et accélère souvent, mais peut dégrader la qualité et dépend du support matériel. Il faut toujours réévaluer la qualité après quantification.

Le **démarrage à froid** (téléchargement du modèle, compilation des noyaux, chargement mémoire) peut coûter minutes de latence : un scale-to-zero sur GPU provoque des timeouts. **KServe** orchestre l'exposition, le canary et l'autoscaling autour d'un moteur comme vLLM ou SGLang ; il n'accélère pas les tokens. Le dimensionnement doit prévoir une marge (**headroom**) entre la charge normale et la saturation, ainsi que des files bornées et des timeouts explicites.

### 6.4 Rollback atomique et dérive

Le **rollback** doit être rapide et atomique. On revient à un manifeste connu : version du modèle, prompt, index, configuration et politiques basculent ensemble. Un retour arrière partiel peut être pire que l'état dégradé, par exemple un ancien modèle avec un nouvel index dont les citations ne correspondent plus. Les procédures de rollback se testent en préproduction avec le même index et les mêmes données, et l'on vérifie que le trafic bascule bien vers la version stable.

La **dérive** désigne l'écart entre la distribution ou la relation apprise et la réalité actuelle. On distingue la dérive des données d'entrée (nouveau fournisseur, nouvelle saison, changement de comportement utilisateur), la dérive des prédictions (distribution des scores ou des réponses) et la dégradation de qualité (le service reste disponible mais devient faux). Une dérive de données peut précéder une baisse de qualité ; surveiller les deux donne une alerte précoce. Il faut suivre les distributions par segment, comparer à une fenêtre de référence et relier chaque alerte à une version de manifeste.

Les signaux utiles sont le taux de sorties invalides, les refus, les citations manquantes, la latence, le coût, les corrections humaines et les réclamations. Une revue périodique compare les métriques en ligne au jeu d'évaluation hors ligne. Quand une dérive est confirmée, on peut ajuster les seuils, réentraîner, changer de prompt, enrichir l'index ou revenir en arrière. La décision doit être documentée avec la version et la preuve.

### 6.5 Observabilité et pièges de production

L'observabilité d'un système d'IA relie une décision métier à une version précise. On trace par requête le modèle, le prompt, l'index, la latence, les tokens, le coût, le résultat de validation et les actions éventuelles. On agrège ces informations dans des tableaux de bord par tenant et par version, sans exposer de données sensibles. Une alerte doit être liée à une conséquence utilisateur ou à un risque de sécurité, pas seulement à une métrique interne.

Les pièges fréquents sont : croire qu'un canary sans erreur HTTP est sain alors que la qualité a chuté ; déployer un nouveau prompt sans version ni test ; laisser un feature flag actif pendant des mois ; oublier que le shadow consomme et reçoit des données sensibles ; optimiser le débit au détriment du TPOT ; ou rollbacker le modèle sans l'index. Un autre piège consiste à mesurer la latence moyenne alors que la queue p95/p99 détermine l'expérience des utilisateurs lents.

Enfin, la capacité doit être testée en charge réaliste, avec des requêtes longues et des pics, et les modes dégradés doivent être exercés. Un système qui n'a jamais tourné en mode repli ne sait pas s'il tient. La production se prépare par des exercices : canary interrompu, fournisseur indisponible, index corrompu, latence multipliée.

Une release se prépare comme un changement à risque : manifeste relu, tests unitaires et suite d'évaluation passés, comparaison appariée avec la version stable, plan de canary et de rollback écrits, responsable joignable et tableau de bord prêt. Après le déploiement, une revue courte vérifie les métriques réelles, les écarts par rapport aux attentes et les incidents éventuels. Les journaux de décision (qui a approuvé quoi, sur quelle preuve, à quelle version) permettent de reconstituer un changement des semaines plus tard. Cette discipline ralentit un peu la première mise en production mais accélère les suivantes, car chaque release devient reproductible et réversible.

## 5. L'application

**Objectifs du chapitre**

- Versionner et tracer données, features, modèles, prompts, index et agents d'un même système.
- Choisir une stratégie de mise en production : shadow, canary, blue/green, A/B, feature flag, et définir des critères de rollback.
- Surveiller performance technique, qualité métier, dérive, coût et sécurité sans collecter de données sensibles.
- Dimensionner l'inférence (GPU, batching, quantification, TTFT, cache KV) et choisir entre capacité réservée et à la demande.
- Choisir une stack de serving pragmatique : un moteur, une plateforme K8s ou managée, des GPU et de l'observabilité, sans multiplier les outils.
- Organiser le réentraînement, la réindexation et les tests continus avec des seuils explicites.
- Réaliser un atelier de décision canary reproductible avec garde-fous et retour arrière.

**Mise en pratique guidée**

- **6.5 Atelier 6 : Décision de canary et rollback** — automatiser une décision de promotion sur des garde-fous, avec volume minimal et rollback.

## 6. La vérification

1. Pourquoi versionner le prompt et l'index fait-il partie du versionnement du modèle ?
2. Quelle différence entre shadow et canary ? Quand choisir l'un plutôt que l'autre ?
3. Pourquoi un canary avec 50 requêtes est-il dangereux pour décider sur un taux d'erreur de 1 % ?
4. Pourquoi un réentraînement automatique peut-il aggraver un incident ou une attaque ?
5. Pourquoi un cache sémantique doit-il être filtré par version de politique et de prompt ?
6. Pourquoi KServe n'est-il pas un moteur d'inférence, et quel problème résout-il ?

<details>
<summary>Réponses</summary>

1. Parce que la réponse dépend autant du prompt, des documents indexés et de la politique d'outils que des poids du modèle. Sans versionner ces éléments, on ne peut ni reproduire, ni expliquer, ni restaurer un comportement.
2. Shadow exécute en parallèle sans impact utilisateur, utile pour comparer et tester sans risque ; canary expose une petite part du trafic réel, utile pour valider en conditions réelles avec des garde-fous et un rollback. Shadow coûte cher et peut recevoir des données sensibles ; canary expose des utilisateurs et exige des seuils fiables.
3. Parce que l'incertitude d'un taux d'erreur sur 50 requêtes est énorme : 0 ou 1 erreur change fortement le taux observé et ne permet pas de distinguer 1 % de 2 %. Il faut un volume minimal ou une méthode séquentielle/bayésienne pour décider sans se tromper.
4. Parce qu'il peut apprendre des données empoisonnées, des étiquettes bruitées ou un concept drift temporaire, et propager une régression sans validation humaine. Il peut aussi amplifier une attaque si l'attaquant contrôle des données d'entraînement.
5. Parce que la même question peut avoir une réponse différente selon la version du prompt, des documents ou de la politique ; une réponse en cache produite sous une ancienne politique peut être incorrecte, non conforme ou citer des sources obsolètes.
6. KServe orchestre le service sur Kubernetes : déploiement, exposition, autoscaling, canary et multi-modèles. Le calcul des tokens est fait par le moteur (vLLM, SGLang, TensorRT-LLM) ; KServe pilote et expose ce moteur, il ne l'accélère pas.

</details>

> **À retenir**
>
> - **Versionnez le système complet** : données, modèle, prompt, index, politique, outils et évaluations.
> - **Déployez petit, mesurez, revenez vite** : shadow/canary avec garde-fous, volume minimal et rollback testé.
> - **La qualité dérive même quand le service est disponible** : surveillez performance, dérive, coût et sécurité, et gardez une porte d'évaluation.
> - **Séparez moteur, plateforme et infrastructure** : commencez par vLLM + KServe, ajoutez llm-d, Dynamo ou Ray Serve seulement sur un besoin mesuré.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Versionner et tracer données, features, modèles, prompts, index et agents d'un même système.
> - Choisir une stratégie de mise en production : shadow, canary, blue/green, A/B, feature flag, et définir des critères de rollback.
> - Surveiller performance technique, qualité métier, dérive, coût et sécurité sans collecter de données sensibles.
> - Dimensionner l'inférence (GPU, batching, quantification, TTFT, cache KV) et choisir entre capacité réservée et à la demande.
> - Choisir une stack de serving pragmatique : un moteur, une plateforme K8s ou managée, des GPU et de l'observabilité, sans multiplier les outils.
> - Organiser le réentraînement, la réindexation et les tests continus avec des seuils explicites.
> - Réaliser un atelier de décision canary reproductible avec garde-fous et retour arrière.

**Durée** : 4 h · **Prérequis** : modules 1 à 5 · **Atelier** : décision canary.

## 6.0 Comprendre les concepts

**MLOps** et **LLMOps** appliquent les principes du génie logiciel au cycle de vie des systèmes d'IA : versionner, tester, déployer, observer et revenir en arrière. Un système d'IA n'est pas seulement un poids de modèle : c'est une combinaison de code, de données, de modèle, de prompt, d'index de recherche, de configuration et de dépendances. Reproductibilité signifie pouvoir recréer une prédiction ou une réponse à partir d'une version identifiée de chacun de ces éléments.

Les stratégies de déploiement (blue/green, canary, shadow, A/B) permettent de réduire le risque, mais elles doivent être adaptées : un canary sur un modèle peut comparer qualité, latence et coût, pas seulement le taux d'erreur HTTP. Il faut savoir **revenir en arrière** rapidement et de façon atomique : version de modèle, prompt, index et configuration doivent être coordonnés. Le serving ajoute ses propres contraintes : GPU, batching, quantification, mémoire du KV cache, files d'attente, timeouts et capacité ; une optimisation de débit peut dégrader la latence de queue.

En production, on surveille la **dérive** des données et des prédictions, la qualité des réponses, les coûts, les latences et les incidents. Un changement de distribution (nouveau fournisseur, nouvelle saison, nouveau comportement utilisateur) peut dégrader le modèle sans erreur technique. Le module montre comment construire un registre, des portes de déploiement, un plan de rollback et une observabilité qui relie une décision métier à une version précise du système.

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 5, savoir lire un JSON, un YAML et une commande shell, connaître les bases d'un déploiement conteneurisé (image, pod, service). Aucun GPU n'est nécessaire : l'atelier simule les décisions avec des statistiques.

| Terme | Définition simple | Pourquoi il compte en exploitation |
|---|---|---|
| **MLOps / LLMOps** | Pratiques pour versionner, tester, déployer et exploiter un système d'IA | Le modèle n'est qu'un composant parmi le code, les données, les prompts et l'index |
| **Manifeste de release** | Fichier qui épingle les versions de tous les composants déployés | Permet de reproduire, d'expliquer un changement et de rollbacker de façon atomique |
| **Registre de modèles** | Catalogue versionné des artefacts avec métadonnées et provenance | Évite les fichiers perdus sur un poste et relie une version à ses évaluations |
| **Shadow** | Le nouveau système reçoit une copie du trafic sans réponse visible | Compare sur données réelles, mais consomme et peut recevoir des données sensibles |
| **Canary** | Une petite part du trafic réel va sur la nouvelle version | Valide en conditions réelles avec des garde-fous et un volume minimal |
| **Blue/green** | Deux environnements complets, bascule puis conservation de l'ancien | Retour arrière simple, coût d'infrastructure doublé |
| **A/B test** | Deux variantes sur des populations aléatoires avec métrique métier | Exige durée, taille d'échantillon et analyse décidée à l'avance |
| **Feature flag** | Interrupteur qui active un comportement sans redéployer | Utile pour prompts et outils, mais doit être audité et nettoyé |
| **Prefill / decode** | Traitement parallèle du prompt / génération token par token | Le prefill limite par le calcul, le decode par la bande passante mémoire |
| **TTFT / TPOT** | Temps jusqu'au premier token / temps par token de sortie | Un p95 de bout en bout correct peut cacher un TTFT ou un TPOT mauvais |
| **Cache KV** | Clés et valeurs d'attention mémorisées pour éviter de recalculer le contexte | Consomme la mémoire GPU et dépend de la longueur de contexte et de la concurrence |
| **Batching continu** | Ajout et retrait de requêtes à chaque pas de génération | Augmente le débit et l'utilisation GPU, mais un lot trop agressif dégrade le TPOT |
| **Quantification** | Poids et parfois cache KV représentés en FP8/INT8/INT4 | Baisse la mémoire et souvent accélère, mais change la qualité et le support matériel |
| **Dérive** | Écart entre la distribution ou la relation apprise et la réalité actuelle | Un service peut rester disponible tout en devenant faux |
| **Démarrage à froid** | Temps de téléchargement du modèle, compilation des noyaux et chargement en mémoire | Un scale-to-zero sur GPU peut coûter minutes de latence et des timeouts |
| **KServe** | Couche Kubernetes d'exposition, de canary et d'autoscaling autour d'un moteur | Orchestre le service ; n'accélère pas les tokens, rôle du moteur (vLLM, SGLang) |

## 6.1 Versionner tout le système, pas seulement le modèle

Un système d'IA en production est un ensemble de composants qui évoluent séparément : code applicatif, données d'entraînement, pipeline de features, poids du modèle ou adaptateurs LoRA, tokenizer, prompts système, schémas de sortie, index de documents, embeddings, outils et politiques d'agents. Si vous versionnez seulement le modèle, vous ne pouvez pas expliquer pourquoi une réponse a changé mardi : le prompt a été modifié, l'index a été réindexé avec un nouvel embedding, ou un runbook a été mis à jour.

Versionnez avec un **identifiant immuable** et reliez les composants dans un manifeste de déploiement :

```json
{
  "release": "ia-aiops-prod-2026.12.24-3",
  "app_image": "registry.example/assistant@sha256:...",
  "model": {"name": "ops-model", "revision": "r42", "quantization": "int8"},
  "prompt": {"template": "rca-v7", "sha256": "..."},
  "retrieval_index": {"name": "runbooks", "snapshot": "2026-12-23T18:00Z", "embedding": "e5-v3"},
  "policy": {"tools": "readonly-v4", "schema": "rca-output-v2"},
  "evaluation": {"suite": "rca-golden-v5", "score": 0.86}
}
```

**Lecture pas à pas** : `release` identifie le déploiement, pas seulement le modèle ; `app_image` est épinglée par digest pour que le code ne change pas sous vos pieds ; `model.revision` et `quantization` disent exactement quels poids tournent ; `prompt.sha256` relie le comportement au texte réel, même si le fichier est modifié plus tard ; `retrieval_index.snapshot` et `embedding` figent le corpus et la méthode de vectorisation ; `policy` borne les outils et le schéma de sortie ; `evaluation` atteste la porte franchie avant promotion. Si un incident survient, ce manifeste donne la première question à poser : « quelle version de quel composant a changé ? ».

Les données et features doivent avoir une **lignée** : quelle version du pipeline a produit tel dataset, quelles transformations, quels filtres. Un modèle doit pouvoir être réentraîné à l'identique (graine, dépendances, données), et un index doit pouvoir être reconstruit. Stockez les artefacts dans un registre ou un stockage objet versionné, pas dans le dossier personnel d'un ingénieur. Les prompts sont du code : revue, tests, changelog, propriétaire. Les évaluations sont des tests : elles bloquent la promotion si elles régressent.

Environnements : développement (données synthétiques ou anonymisées), staging (copie représentative, accès restreint), production. Les mêmes images et politiques doivent traverser les environnements ; seules la configuration, les identifiants et les volumes changent. Les données de production ne doivent pas être copiées librement dans les postes de développement : utilisez masquage, échantillonnage, environnements isolés et journalisation des accès.

## 6.2 Stratégies de déploiement et rollback

**Shadow** : le nouveau modèle ou la nouvelle politique reçoit une copie du trafic en parallèle, sans réponse visible à l'utilisateur. On compare réponses, latence, coût et taux d'erreur sur des données réelles en toute sécurité. Attention : le shadow peut effectuer des appels coûteux et recevoir des données sensibles ; limitez l'échantillon et les permissions.

**Canary** : une petite part du trafic (par exemple 1 %, puis 5 %, 20 %, 50 %) utilise la nouvelle version. On surveille des **garde-fous** : taux d'erreur HTTP, erreurs de validation de sortie, latence p95/p99, coût par requête, taux de refus, plaintes, et si disponibles des métriques de qualité. Si un seuil est franchi, on **rollback** automatiquement vers la version stable. Le canary doit être assez long pour voir les effets, mais pas au point de laisser un problème toucher trop d'utilisateurs ; prévoyez un arrêt d'urgence et une décision humaine pour les cas ambigus. Un canary sur 30 requêtes ne permet pas de conclure sur un taux d'erreur de 1 % : calculez la puissance ou fixez un volume minimal.

**Blue/green** : deux environnements complets, on bascule le trafic de bleu vers vert puis on garde bleu prêt pour le retour arrière. Coûteux en infrastructure mais simple pour les migrations et les tests de fumée. **A/B** : compare deux variantes sur des populations aléatoires avec une métrique métier ; nécessite une durée, une taille d'échantillon et une analyse correcte (ne pas arrêter dès que le résultat est joli). **Feature flag** : active une fonctionnalité sans redéployer, utile pour les prompts et les outils d'agent, mais le flag doit être audité et nettoyé.

Le **rollback** doit être testé, pas supposé. Pour un modèle : basculer le pointeur de version. Pour un prompt : restaurer la version précédente et vérifier les schémas. Pour un index RAG : restaurer un snapshot ou un alias d'index ; attention, les documents peuvent avoir changé depuis. Pour une base de données ou un état d'agent : prévoyez la compatibilité descendante et des migrations réversibles. Un rollback qui restaure le modèle mais laisse un index corrompu ne résout rien. Documentez le runbook, le temps cible de rétablissement et le propriétaire de la décision.

**Schéma de décision d'une release** :

```text
Modification (modèle, prompt, index, politique)
        │
        ▼
[Porte CI] évaluations + tests sécurité + manifeste signé
        │  refus → on ne déploie pas
        ▼
[Shadow] copie échantillonnée, comparaison sans impact utilisateur
        │
        ▼
[Canary] 1 % → 5 % → 20 % → 50 % avec volume minimal et garde-fous
        │                         │
        │ seuils tenus            │ seuil franchi ou volume insuffisant
        ▼                         ▼
[Promotion]              [Rollback automatique] + gel + postmortem
```

> **En production : hedge fund** : sur une chaîne de recherche ou de risque, une régression de qualité peut coûter plus qu'une panne HTTP. Reliez chaque release à un manifeste, testez le rollback sur une préproduction avec le même index, et considérez un canary comme un essai statistique : sans volume minimal ni comparaison contemporaine, un taux d'erreur apparemment nul ne prouve rien.

## 6.3 Servir le modèle : GPU, batching, quantification et capacité

Un service d'inférence LLM se dimensionne sur des **tokens**, pas sur des requêtes : le temps est dominé par le préremplissage du prompt (*prefill*) et la génération autoregressive, avec un **cache KV** qui occupe la mémoire GPU en plus des poids du modèle. Pour une GPU, la mémoire disponible = poids (quantifiés éventuellement) + cache KV + activations + fragmentation ; saturer la mémoire provoque des préemptions ou des OOM. Mesurez le temps jusqu'au premier token (**TTFT**), la latence par token (**TPOT/ITL**), les tokens/seconde, la taille de file, la longueur des prompts/sorties et le taux de requêtes rejetées. Un p95 de bout en bout correct peut cacher un TTFT élevé et un débit faible.

Leviers de capacité : **batching continu** (regrouper les requêtes en cours de génération plutôt que d'attendre un lot complet), **cache de préfixes** (utile pour un prompt système long et stable), **quantification** (int8/int4 selon le moteur, avec mesure de la qualité), **distillation** ou modèle plus petit pour les tâches simples, **routage** (règle ou classifieur léger avant le LLM), mise en cache des réponses sûres, plafonds de tokens et de concurrence. Un moteur comme vLLM, TGI, SGLang ou llama.cpp/Ollama, selon le cas, implémente tout ou partie de ces mécanismes : vérifiez la version, les licences, la maturité et les correctifs de sécurité. Pour les embeddings, le batching et le stockage précalculé sont plus simples ; pour un reranker, le coût croît avec le nombre de candidats passés, d'où l'intérêt de limiter le top-k avant rerank.

Le **scaling** doit suivre la file et le tokens/seconde, pas le CPU : une instance peut avoir un CPU bas et être saturée sur sa mémoire GPU ou son batch. Prévoyez le démarrage à froid (chargement des poids, compilation), les pics de trafic, la capacité de repli et les quotas par tenant. Un modèle réservé ou un nœud GPU dédié a un coût fixe même sans trafic ; l'inférence à la demande a un coût variable mais des limites de quota. Comparez les deux avec des mesures de charge réalistes (longueur de contexte, sortie, concurrence), pas avec un seul prompt court. Enfin, l'installation d'un modèle ou d'un moteur est un acte de supply chain : provenance, hash, licence, permissions et scan d'artefacts avant chargement (voir module 8).

### 6.3.1 Choisir le moteur et la plateforme de serving

Une stack de serving tient en trois choix séparés : le **moteur** exécute le modèle sur GPU, la **plateforme** expose, répartit et fait monter en charge les instances, l'**infrastructure** fournit les GPU, le stockage et l'observabilité. Ne mélangez pas les rôles : KServe n'accélère pas les tokens et vLLM ne gère pas les quotas multi-tenant à votre place.

**Choix par défaut dans ce cours** : **vLLM** (API compatible OpenAI) + **KServe** sur Kubernetes, avec **NVIDIA GPU Operator**, **Karpenter** ou Cluster Autoscaler, **Prometheus/Grafana** et **Gateway API**. Pour un seul modèle et une seule équipe, un Deployment vLLM + Service + Gateway suffit : ajoutez KServe quand vous avez plusieurs modèles, du canary ou du multi-tenant à opérer. Si vous n'avez pas d'équipe infra ou de contrainte de souveraineté, une API managée (Bedrock, Vertex AI, Azure AI Foundry) est souvent le choix le plus rentable.

**Comprendre ce que fait un moteur d'inférence.** Un moteur découpe la requête en deux phases. Le **prefill** traite tout le prompt en parallèle, calcule les matrices d'attention et remplit le **cache KV** (les clés et valeurs d'attention de chaque token). Le **decode** génère ensuite un token à la fois : chaque nouveau token relit le cache KV au lieu de recalculer tout le contexte. Le prefill est plutôt limité par le calcul GPU ; le decode est plutôt limité par la bande passante mémoire et par la taille du cache KV. C'est pour cela qu'une réponse peut avoir un TTFT correct et un TPOT médiocre, ou l'inverse.

Le **batching continu** (continuous batching) consiste à ajouter et retirer des requêtes du lot à chaque pas de génération, au lieu d'attendre qu'un lot entier soit terminé. Il augmente le débit et l'utilisation GPU, mais partage la mémoire et les cycles entre plus de séquences : un lot trop agressif dégrade le temps par token. Le **cache de préfixes** réutilise le cache KV d'un prompt système ou d'un document déjà vu ; il est très utile pour un RAG où le même contexte est répété, mais il ne faut pas confondre cache de préfixes et cache de réponses complètes. Un routeur **KV-cache-aware** envoie les requêtes qui partagent un préfixe vers le même replica pour augmenter les hits, au prix d'un équilibrage de charge moins naïf.

**La mémoire GPU gouverne le dimensionnement.** Un modèle en FP16 occupe environ `2 × paramètres` octets : un modèle de 8 milliards de paramètres pèse environ 16 Go, un 70 B environ 140 Go. Le cache KV s'ajoute : pour un modèle de type Llama 8B (32 couches, 8 têtes KV, dimension de tête 128) en FP16, chaque token coûte environ `2 × 32 × 8 × 128 × 2 ≈ 131 072` octets, soit 128 Kio par token ; une séquence de 8 192 tokens consomme donc environ 1 Gio de cache KV. Sur une GPU de 80 Go, après les poids, les activations et la fragmentation, il reste typiquement quelques dizaines de Gio pour le cache : le nombre de requêtes simultanées et la longueur de contexte sont donc des paramètres de capacité, pas des détails. Un modèle trop grand pour une GPU se répartit avec le **tensor parallel** (découper les matrices entre GPU d'un même nœud, avec NVLink de préférence) ou le **pipeline parallel** (découper les couches entre nœuds) ; le **data parallel** consiste simplement à dupliquer des replicas. Chaque parallélisme a un coût de communication et ne se devine pas sans mesure.

La **quantification** réduit les poids et parfois le cache KV (FP8, INT8, INT4). Elle baisse la mémoire et augmente souvent le débit, mais elle change la qualité et la disponibilité des noyaux optimisés selon le modèle et le matériel. Testez la qualité sur votre suite d'évaluation avant de gagner de la mémoire. Pour le **prefill et decode séparés** (disaggregated serving), on dédie des pools de GPU au prefill et d'autres au decode : le prefill supporte mieux le calcul parallèle, le decode supporte mieux la mémoire et les longs contextes. C'est utile à très grande échelle, mais cela ajoute du transfert de cache KV sur le réseau et une orchestration complexe ; ne le mettez pas en place pour un seul modèle.

| Moteur | Ce qu'il apporte | Quand le choisir, et à quelle condition |
| --- | --- | --- |
| **vLLM** | Batching continu, PagedAttention, cache de préfixes, API OpenAI-compatible, large support matériel | Choix par défaut pour une API LLM sur GPU ; vérifiez la version et le support de votre modèle. |
| **SGLang** | Cache de préfixes (RadixAttention), débit élevé, bon support des sorties structurées | À tester si le prefix caching, les sorties structurées ou le débit sont votre goulot ; comparez sur votre charge réelle. |
| **TensorRT-LLM** | Noyaux compilés pour NVIDIA, batching et quantification avancés | Stack 100 % NVIDIA et recherche de performance maximale ; intégration et débogage plus lourds. |
| **TGI** | Moteur Hugging Face, batching continu, intégration à l'écosystème HF | Déjà dans une stack Hugging Face ou besoin de ses fonctionnalités ; vérifiez la feuille de route et les correctifs. |
| **llama.cpp / Ollama** | Exécution locale, CPU/GPU modeste, prototypage rapide | Poste de développement, edge ou petite équipe ; pas un service multi-tenant à forte concurrence. |
| **Triton Inference Server** | Serveur multi-modèles et multi-frameworks, backends NVIDIA | Déjà une plateforme NVIDIA avec plusieurs types de modèles ; ne l'ajoutez pas juste pour servir un LLM. |

**Ce que la plateforme ajoute vraiment.** Le moteur sait calculer une requête ; il ne sait pas, tout seul, faire du canari, gérer des quotas multi-équipes, exposer une API stable, retirer un pod malade ou router selon le cache KV. **KServe** apporte des ressources Kubernetes (`InferenceService`), un contrôleur, des sondes, l'autoscaling et des mécanismes de déploiement progressif autour du conteneur vLLM. **Ray Serve** apporte une composition d'acteurs Python et un scaling applicatif, utile quand une requête traverse plusieurs modèles ou étapes (retrieval, rerank, agent). **llm-d** est une pile d'inférence distribuée native Kubernetes autour de vLLM : routage compatible Gateway API, prise en compte du cache KV et coordination multi-nœuds. **NVIDIA Dynamo** cible le serving distribué à grande échelle sur NVIDIA, notamment le prefill/decode séparé et le routage. Les API managées (Bedrock, Vertex AI, Azure AI Foundry) déplacent le moteur, les GPU et une partie de l'exploitation chez le fournisseur.

| Situation | Choix pragmatique | Pourquoi, et quand changer |
| --- | --- | --- |
| POC local, prototype | vLLM en conteneur, ou Ollama/llama.cpp pour un poste | Valider le modèle et les prompts vite ; ne pas dimensionner une plateforme avant d'avoir mesuré. |
| API interne sur K8s, un ou quelques modèles | **vLLM + KServe** | Standard K8s, exposition stable, autoscaling et canary ; passer à une plateforme distribuée seulement si un pod GPU ne suffit plus. |
| Plusieurs nœuds GPU, TTFT/TPOT stricts, cache de préfixes | **llm-d** avec vLLM, ou **NVIDIA Dynamo** | Routage KV-cache-aware, parallélisme multi-nœuds, prefill/decode séparés ; complexité et coût opérationnel à justifier par la mesure. |
| Pipeline RAG/agents avec plusieurs modèles et étapes Python | **Ray Serve** (souvent avec vLLM) | Compose les étapes et l'autoscaling applicatif ; Ray ajoute une couche à exploiter, réservez-le aux pipelines réels. |
| Pas d'équipe infra, charge variable | API managée | Moins d'exploitation et élasticité ; vérifier résidence des données, coût par token et dépendance fournisseur. |

**Stack Kubernetes de référence** :

```text
Client
  → Gateway API ou Ingress (streaming, timeouts longs, retries limités)
  → KServe InferenceService (ou routeur llm-d pour le multi-nœuds)
  → Pods vLLM (1 GPU par pod, tensor parallel si le modèle dépasse la GPU)
  → GPU Operator + DCGM Exporter
  → Prometheus / Grafana + OpenTelemetry
```

- **Moteur** : image vLLM épinglée, modèle téléchargé depuis un stockage objet avec hash et licence, cache local NVMe pour le démarrage. Le temps de téléchargement et de compilation des noyaux fait partie du démarrage à froid : préchauffez les nœuds et gardez le modèle en cache si le démarrage est fréquent.
- **Serving** : readiness qui attend le chargement complet du modèle ; canary et rollback au niveau KServe ; ne pas exposer vLLM directement sur Internet. Un Pod qui répond sur `/health` avant d'avoir chargé les poids envoie du trafic vers un backend inutilisable.
- **GPU** : GPU Operator pour driver, container toolkit, device plugin et DCGM ; MIG si vous isolez des petits modèles sur une GPU découpée ; surveillez la mémoire, la température et le throttling.
- **Scaling** : Karpenter pour les nœuds GPU, HPA/KEDA sur la file, les tokens/seconde ou le TTFT, jamais sur le CPU ; Kueue pour les quotas et les files d'attente multi-équipes. Un nœud GPU coûte cher même à vide : le scale-to-zero n'est réaliste que si le chargement du modèle reste acceptable.
- **Réseau** : streaming sans buffering, timeouts supérieurs à la génération la plus longue, retries plafonnés, NetworkPolicy et mTLS entre composants. Un proxy qui bufferise la réponse détruit le TTFT perçu même si le moteur est rapide.
- **Observabilité** : TTFT, TPOT/ITL, tokens/seconde, longueur de file, cache KV utilisé, GPU saturés, erreurs de validation et coût par requête. Les métriques doivent être par modèle, par version et par tenant si vous êtes multi-tenant.

**Exemple minimal** pour valider un modèle sur une GPU avant de déployer :

```bash
vllm serve Qwen/Qwen2.5-7B-Instruct \
  --served-model-name ops-llm \
  --max-model-len 8192 \
  --enable-prefix-caching
```

`--max-model-len` plafonne la longueur de contexte et donc le cache KV ; `--enable-prefix-caching` réutilise les préfixes communs. Ajoutez `--tensor-parallel-size 2` seulement si le modèle ne tient pas sur une GPU, et ajustez la concurrence avec les paramètres de batching du moteur. Testez avec des prompts et des sorties de longueur réaliste, puis reportez les métriques dans la plateforme. Un benchmark avec un prompt de 10 tokens ne prédit ni le TTFT ni la mémoire KV cache en production.

**Chemin de progression pragmatique** : 1) vLLM sur une GPU avec un benchmark réaliste ; 2) vLLM + KServe sur K8s dès qu'il faut exposer, versionner et mettre à l'échelle ; 3) llm-d, Dynamo ou Ray Serve uniquement si le profil de charge montre un besoin de multi-nœuds, de routage KV-aware, de pipelines ou de prefill/decode séparés. Chaque couche ajoutée doit résoudre un problème mesuré, pas anticiper une échelle hypothétique.

**Erreurs fréquentes** : autoscaler sur le CPU ou le nombre de requêtes HTTP alors que la saturation est dans la file GPU ; croire que KServe est un moteur ; lancer un modèle trop grand sur une seule GPU sans tensor parallel ; laisser un timeout de 60 s ou un proxy bufferiser le stream ; partager un namespace et une file sans quotas entre équipes ; benchmarker sans mesurer la queue ; installer un modèle ou une image sans vérifier provenance, hash et licence. Enfin, ne confondez pas **débit** (tokens/s agrégés) et **latence** (TTFT, TPOT) : un réglage qui améliore le premier peut dégrader le second, et inversement.

## 6.4 Observabilité et dérive

Surveillez trois couches :

- **Système** : disponibilité, latence, débit, erreurs, files, GPU/CPU/mémoire, saturation, timeouts, reprises.
- **Système IA** : taux de sorties invalides, refus, réponses vides, longueur, tokens par requête, coût, cache hit, latence de récupération, nombre de chunks, recall estimé sur un échantillon, taux de citations vérifiées, taux d'outils refusés, boucles d'agent.
- **Métier** : précision des prédictions, rappel, faux positifs d'alerte, temps de résolution, satisfaction, conversions, incidents évités. Les étiquettes arrivent souvent en retard : utilisez des indicateurs intermédiaires et expliquez le délai.

La **dérive des données** (*data drift*) est un changement de distribution des entrées ; la **dérive de concept** (*concept drift*) est un changement de la relation entrée → vérité, par exemple un runbook obsolète ou un comportement d'utilisateur différent. Un modèle peut être stable en apparence et devenu faux. Surveillez les distributions agrégées (pas les valeurs individuelles sensibles), les performances par segment (tenant, région, version, langue), et les retours utilisateurs. Pour un RAG, surveillez les questions sans réponse, les documents obsolètes, les conflits entre sources et les taux de citation. Pour un LLM, la **dérive de fournisseur** (changement de modèle chez l'hébergeur) est réelle : épinglez une version, testez avant de migrer, gardez une évaluation de non-régression.

Définissez des **déclencheurs** de réentraînement ou de mise à jour : baisse de qualité sur la suite d'évaluation, dérive statistique au-delà d'un seuil, arrivée de nouvelles données étiquetées, incident ou nouvelle réglementation. Réentraîner n'est pas toujours la réponse : parfois il faut corriger les données, le prompt, la politique ou la documentation. Un réentraînement automatique sans validation peut propager une attaque par empoisonnement ou une biais ; gardez une porte d'évaluation et une approbation proportionnée au risque.

**Coût** : mesurez le coût par requête et par unité de valeur (incident résolu, ticket évité). Les leviers : limiter les tokens, mettre en cache les réponses sûres et les embeddings, router les requêtes simples vers un petit modèle, réserver le grand modèle aux cas complexes, batcher, quantifier, compresser le contexte, expirer les index. Un cache sémantique peut retourner une réponse à une question légèrement différente : filtrez par clé exacte de politique/version et surveillez les faux positifs. Un budget sans alarme est une surprise garantie.

> **Erreur de débutant** : surveiller uniquement le taux d'erreur HTTP et le CPU. Un service peut être à 100 % de disponibilité technique, avec un TTFT correct, tout en produisant des sorties invalides ou en dérivant. Ajoutez toujours un indicateur de qualité échantillonné, un coût par requête et une alerte sur la file ou le cache KV.

## 6.5 Atelier 6 : Décision de canary et rollback

**Objectif** : automatiser une décision de promotion sur des garde-fous, avec volume minimal et rollback.

1. Créez `/tmp/canary_lab.py` avec le code ci-dessous. Il compare une version stable et un canary sur deux fenêtres et applique des seuils de taux d'erreur, de latence et de coût.
2. Exécutez-le : la première fenêtre est promue, la seconde doit déclencher un rollback (erreur de validation et latence au-dessus du seuil).
3. Modifiez `MIN_REQUESTS` et les seuils pour voir comment une petite fenêtre ou un seuil trop laxiste laisse passer une régression. Ajoutez un garde-fou sur le taux de refus ou de citations invalides.
4. Rédigez le runbook de rollback : qui décide, quelles commandes/API, comment vérifier que le trafic est bien revenu, quel snapshot d'index restaurer, et comment communiquer.

```python
#!/usr/bin/env python3
BASELINE = {"error_rate": 0.010, "p95_ms": 210, "cost_per_1k": 1.20, "refusal_rate": 0.02}
LIMITS = {"error_rate_max": 0.020, "p95_multiplier": 1.25, "cost_multiplier": 1.30,
          "refusal_max": 0.05, "min_requests": 1000}

def decide(name, stats):
    reasons = []
    if stats["requests"] < LIMITS["min_requests"]:
        reasons.append(f"volume insuffisant ({stats['requests']})")
    er = stats["errors"] / stats["requests"]
    refusal = stats["refusals"] / stats["requests"]
    if er > LIMITS["error_rate_max"]:
        reasons.append(f"taux d'erreur {er:.3f} > {LIMITS['error_rate_max']}")
    if stats["p95_ms"] > BASELINE["p95_ms"] * LIMITS["p95_multiplier"]:
        reasons.append(f"p95 {stats['p95_ms']} ms trop élevé")
    if stats["cost_per_1k"] > BASELINE["cost_per_1k"] * LIMITS["cost_multiplier"]:
        reasons.append(f"coût par 1k {stats['cost_per_1k']} trop élevé")
    if refusal > LIMITS["refusal_max"]:
        reasons.append(f"taux de refus {refusal:.3f} > {LIMITS['refusal_max']}")
    if stats["invalid_outputs"] > 0.005 * stats["requests"]:
        reasons.append("trop de sorties invalides")
    action = "ROLLBACK" if reasons else "PROMOTE"
    print(f"[{name}] {action} — requêtes={stats['requests']}, erreur={er:.3f}, "
          f"p95={stats['p95_ms']} ms, coût/1k={stats['cost_per_1k']}")
    for r in reasons:
        print("  -", r)
    return action == "PROMOTE"

# Fenêtre 1 : canary sain, volume suffisant.
decide("canary-sain", {"requests": 2000, "errors": 18, "refusals": 30, "invalid_outputs": 2,
                       "p95_ms": 235, "cost_per_1k": 1.35})
# Fenêtre 2 : régression de qualité et de latence.
decide("canary-dégradé", {"requests": 2000, "errors": 62, "refusals": 135, "invalid_outputs": 26,
                          "p95_ms": 310, "cost_per_1k": 1.48})
```

**Résultat attendu** : `canary-sain → PROMOTE`, `canary-dégradé → ROLLBACK` avec plusieurs raisons. Le script est volontairement simple : en production, remplacez les seuils par des critères statistiques adaptés au volume, intégrez les métriques métier et exigez une fenêtre d'observation suffisante. Le rollback automatique ne doit couvrir que les garde-fous clairs ; les régressions ambiguës remontent à un humain.

**Critères de réussite** : manifeste de release, stratégie de déploiement choisie avec justification, seuils et volume minimal, runbook de rollback testé et surveillance de la dérive et du coût.

## 6.6 Quiz

1. Pourquoi versionner le prompt et l'index fait-il partie du versionnement du modèle ?
2. Quelle différence entre shadow et canary ? Quand choisir l'un plutôt que l'autre ?
3. Pourquoi un canary avec 50 requêtes est-il dangereux pour décider sur un taux d'erreur de 1 % ?
4. Pourquoi un réentraînement automatique peut-il aggraver un incident ou une attaque ?
5. Pourquoi un cache sémantique doit-il être filtré par version de politique et de prompt ?
6. Pourquoi KServe n'est-il pas un moteur d'inférence, et quel problème résout-il ?

<details>
<summary>Réponses</summary>

1. Parce que la réponse dépend autant du prompt, des documents indexés et de la politique d'outils que des poids du modèle. Sans versionner ces éléments, on ne peut ni reproduire, ni expliquer, ni restaurer un comportement.
2. Shadow exécute en parallèle sans impact utilisateur, utile pour comparer et tester sans risque ; canary expose une petite part du trafic réel, utile pour valider en conditions réelles avec des garde-fous et un rollback. Shadow coûte cher et peut recevoir des données sensibles ; canary expose des utilisateurs et exige des seuils fiables.
3. Parce que l'incertitude d'un taux d'erreur sur 50 requêtes est énorme : 0 ou 1 erreur change fortement le taux observé et ne permet pas de distinguer 1 % de 2 %. Il faut un volume minimal ou une méthode séquentielle/bayésienne pour décider sans se tromper.
4. Parce qu'il peut apprendre des données empoisonnées, des étiquettes bruitées ou un concept drift temporaire, et propager une régression sans validation humaine. Il peut aussi amplifier une attaque si l'attaquant contrôle des données d'entraînement.
5. Parce que la même question peut avoir une réponse différente selon la version du prompt, des documents ou de la politique ; une réponse en cache produite sous une ancienne politique peut être incorrecte, non conforme ou citer des sources obsolètes.
6. KServe orchestre le service sur Kubernetes : déploiement, exposition, autoscaling, canary et multi-modèles. Le calcul des tokens est fait par le moteur (vLLM, SGLang, TensorRT-LLM) ; KServe pilote et expose ce moteur, il ne l'accélère pas.

</details>

> **À retenir**
>
> - **Versionnez le système complet** : données, modèle, prompt, index, politique, outils et évaluations.
> - **Déployez petit, mesurez, revenez vite** : shadow/canary avec garde-fous, volume minimal et rollback testé.
> - **La qualité dérive même quand le service est disponible** : surveillez performance, dérive, coût et sécurité, et gardez une porte d'évaluation.
> - **Séparez moteur, plateforme et infrastructure** : commencez par vLLM + KServe, ajoutez llm-d, Dynamo ou Ray Serve seulement sur un besoin mesuré.
<!-- DETAIL:FIN -->
