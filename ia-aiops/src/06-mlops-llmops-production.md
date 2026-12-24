# Module 6 — MLOps et LLMOps : livrer, déployer, revenir en arrière

> **Objectifs**
>
> - Versionner et tracer données, features, modèles, prompts, index et agents d'un même système.
> - Choisir une stratégie de mise en production : shadow, canary, blue/green, A/B, feature flag, et définir des critères de rollback.
> - Surveiller performance technique, qualité métier, dérive, coût et sécurité sans collecter de données sensibles.
> - Dimensionner l'inférence (GPU, batching, quantification, TTFT, cache KV) et choisir entre capacité réservée et à la demande.
> - Organiser le réentraînement, la réindexation et les tests continus avec des seuils explicites.
> - Réaliser un atelier de décision canary reproductible avec garde-fous et retour arrière.

**Durée** : 4 h · **Prérequis** : modules 1 à 5 · **Atelier** : décision canary.

## 6.0 Comprendre les concepts

**MLOps** et **LLMOps** appliquent les principes du génie logiciel au cycle de vie des systèmes d'IA : versionner, tester, déployer, observer et revenir en arrière. Un système d'IA n'est pas seulement un poids de modèle : c'est une combinaison de code, de données, de modèle, de prompt, d'index de recherche, de configuration et de dépendances. Reproductibilité signifie pouvoir recréer une prédiction ou une réponse à partir d'une version identifiée de chacun de ces éléments.

Les stratégies de déploiement (blue/green, canary, shadow, A/B) permettent de réduire le risque, mais elles doivent être adaptées : un canary sur un modèle peut comparer qualité, latence et coût, pas seulement le taux d'erreur HTTP. Il faut savoir **revenir en arrière** rapidement et de façon atomique : version de modèle, prompt, index et configuration doivent être coordonnés. Le serving ajoute ses propres contraintes : GPU, batching, quantification, mémoire du KV cache, files d'attente, timeouts et capacité ; une optimisation de débit peut dégrader la latence de queue.

En production, on surveille la **dérive** des données et des prédictions, la qualité des réponses, les coûts, les latences et les incidents. Un changement de distribution (nouveau fournisseur, nouvelle saison, nouveau comportement utilisateur) peut dégrader le modèle sans erreur technique. Le module montre comment construire un registre, des portes de déploiement, un plan de rollback et une observabilité qui relie une décision métier à une version précise du système.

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

Les données et features doivent avoir une **lignée** : quelle version du pipeline a produit tel dataset, quelles transformations, quels filtres. Un modèle doit pouvoir être réentraîné à l'identique (graine, dépendances, données), et un index doit pouvoir être reconstruit. Stockez les artefacts dans un registre ou un stockage objet versionné, pas dans le dossier personnel d'un ingénieur. Les prompts sont du code : revue, tests, changelog, propriétaire. Les évaluations sont des tests : elles bloquent la promotion si elles régressent.

Environnements : développement (données synthétiques ou anonymisées), staging (copie représentative, accès restreint), production. Les mêmes images et politiques doivent traverser les environnements ; seules la configuration, les identifiants et les volumes changent. Les données de production ne doivent pas être copiées librement dans les postes de développement : utilisez masquage, échantillonnage, environnements isolés et journalisation des accès.

## 6.2 Stratégies de déploiement et rollback

**Shadow** : le nouveau modèle ou la nouvelle politique reçoit une copie du trafic en parallèle, sans réponse visible à l'utilisateur. On compare réponses, latence, coût et taux d'erreur sur des données réelles en toute sécurité. Attention : le shadow peut effectuer des appels coûteux et recevoir des données sensibles ; limitez l'échantillon et les permissions.

**Canary** : une petite part du trafic (par exemple 1 %, puis 5 %, 20 %, 50 %) utilise la nouvelle version. On surveille des **garde-fous** : taux d'erreur HTTP, erreurs de validation de sortie, latence p95/p99, coût par requête, taux de refus, plaintes, et si disponibles des métriques de qualité. Si un seuil est franchi, on **rollback** automatiquement vers la version stable. Le canary doit être assez long pour voir les effets, mais pas au point de laisser un problème toucher trop d'utilisateurs ; prévoyez un arrêt d'urgence et une décision humaine pour les cas ambigus. Un canary sur 30 requêtes ne permet pas de conclure sur un taux d'erreur de 1 % : calculez la puissance ou fixez un volume minimal.

**Blue/green** : deux environnements complets, on bascule le trafic de bleu vers vert puis on garde bleu prêt pour le retour arrière. Coûteux en infrastructure mais simple pour les migrations et les tests de fumée. **A/B** : compare deux variantes sur des populations aléatoires avec une métrique métier ; nécessite une durée, une taille d'échantillon et une analyse correcte (ne pas arrêter dès que le résultat est joli). **Feature flag** : active une fonctionnalité sans redéployer, utile pour les prompts et les outils d'agent, mais le flag doit être audité et nettoyé.

Le **rollback** doit être testé, pas supposé. Pour un modèle : basculer le pointeur de version. Pour un prompt : restaurer la version précédente et vérifier les schémas. Pour un index RAG : restaurer un snapshot ou un alias d'index ; attention, les documents peuvent avoir changé depuis. Pour une base de données ou un état d'agent : prévoyez la compatibilité descendante et des migrations réversibles. Un rollback qui restaure le modèle mais laisse un index corrompu ne résout rien. Documentez le runbook, le temps cible de rétablissement et le propriétaire de la décision.

## 6.3 Servir le modèle : GPU, batching, quantification et capacité

Un service d'inférence LLM se dimensionne sur des **tokens**, pas sur des requêtes : le temps est dominé par le préremplissage du prompt (*prefill*) et la génération autoregressive, avec un **cache KV** qui occupe la mémoire GPU en plus des poids du modèle. Pour une GPU, la mémoire disponible = poids (quantifiés éventuellement) + cache KV + activations + fragmentation ; saturer la mémoire provoque des préemptions ou des OOM. Mesurez le temps jusqu'au premier token (**TTFT**), la latence par token (**TPOT/ITL**), les tokens/seconde, la taille de file, la longueur des prompts/sorties et le taux de requêtes rejetées. Un p95 de bout en bout correct peut cacher un TTFT élevé et un débit faible.

Leviers de capacité : **batching continu** (regrouper les requêtes en cours de génération plutôt que d'attendre un lot complet), **cache de préfixes** (utile pour un prompt système long et stable), **quantification** (int8/int4 selon le moteur, avec mesure de la qualité), **distillation** ou modèle plus petit pour les tâches simples, **routage** (règle ou classifieur léger avant le LLM), mise en cache des réponses sûres, plafonds de tokens et de concurrence. Un moteur comme vLLM, TGI, SGLang ou llama.cpp/Ollama, selon le cas, implémente tout ou partie de ces mécanismes : vérifiez la version, les licences, la maturité et les correctifs de sécurité. Pour les embeddings, le batching et le stockage précalculé sont plus simples ; pour un reranker, le coût croît avec le nombre de candidats passés, d'où l'intérêt de limiter le top-k avant rerank.

Le **scaling** doit suivre la file et le tokens/seconde, pas le CPU : une instance peut avoir un CPU bas et être saturée sur sa mémoire GPU ou son batch. Prévoyez le démarrage à froid (chargement des poids, compilation), les pics de trafic, la capacité de repli et les quotas par tenant. Un modèle réservé ou un nœud GPU dédié a un coût fixe même sans trafic ; l'inférence à la demande a un coût variable mais des limites de quota. Comparez les deux avec des mesures de charge réalistes (longueur de contexte, sortie, concurrence), pas avec un seul prompt court. Enfin, l'installation d'un modèle ou d'un moteur est un acte de supply chain : provenance, hash, licence, permissions et scan d'artefacts avant chargement (voir module 8).

## 6.4 Observabilité et dérive

Surveillez trois couches :

- **Système** : disponibilité, latence, débit, erreurs, files, GPU/CPU/mémoire, saturation, timeouts, reprises.
- **Système IA** : taux de sorties invalides, refus, réponses vides, longueur, tokens par requête, coût, cache hit, latence de récupération, nombre de chunks, recall estimé sur un échantillon, taux de citations vérifiées, taux d'outils refusés, boucles d'agent.
- **Métier** : précision des prédictions, rappel, faux positifs d'alerte, temps de résolution, satisfaction, conversions, incidents évités. Les étiquettes arrivent souvent en retard : utilisez des indicateurs intermédiaires et expliquez le délai.

La **dérive des données** (*data drift*) est un changement de distribution des entrées ; la **dérive de concept** (*concept drift*) est un changement de la relation entrée → vérité, par exemple un runbook obsolète ou un comportement d'utilisateur différent. Un modèle peut être stable en apparence et devenu faux. Surveillez les distributions agrégées (pas les valeurs individuelles sensibles), les performances par segment (tenant, région, version, langue), et les retours utilisateurs. Pour un RAG, surveillez les questions sans réponse, les documents obsolètes, les conflits entre sources et les taux de citation. Pour un LLM, la **dérive de fournisseur** (changement de modèle chez l'hébergeur) est réelle : épinglez une version, testez avant de migrer, gardez une évaluation de non-régression.

Définissez des **déclencheurs** de réentraînement ou de mise à jour : baisse de qualité sur la suite d'évaluation, dérive statistique au-delà d'un seuil, arrivée de nouvelles données étiquetées, incident ou nouvelle réglementation. Réentraîner n'est pas toujours la réponse : parfois il faut corriger les données, le prompt, la politique ou la documentation. Un réentraînement automatique sans validation peut propager une attaque par empoisonnement ou une biais ; gardez une porte d'évaluation et une approbation proportionnée au risque.

**Coût** : mesurez le coût par requête et par unité de valeur (incident résolu, ticket évité). Les leviers : limiter les tokens, mettre en cache les réponses sûres et les embeddings, router les requêtes simples vers un petit modèle, réserver le grand modèle aux cas complexes, batcher, quantifier, compresser le contexte, expirer les index. Un cache sémantique peut retourner une réponse à une question légèrement différente : filtrez par clé exacte de politique/version et surveillez les faux positifs. Un budget sans alarme est une surprise garantie.

## 6.5 Atelier 6 — Décision de canary et rollback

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

<details>
<summary>Réponses</summary>

1. Parce que la réponse dépend autant du prompt, des documents indexés et de la politique d'outils que des poids du modèle. Sans versionner ces éléments, on ne peut ni reproduire, ni expliquer, ni restaurer un comportement.
2. Shadow exécute en parallèle sans impact utilisateur, utile pour comparer et tester sans risque ; canary expose une petite part du trafic réel, utile pour valider en conditions réelles avec des garde-fous et un rollback. Shadow coûte cher et peut recevoir des données sensibles ; canary expose des utilisateurs et exige des seuils fiables.
3. Parce que l'incertitude d'un taux d'erreur sur 50 requêtes est énorme : 0 ou 1 erreur change fortement le taux observé et ne permet pas de distinguer 1 % de 2 %. Il faut un volume minimal ou une méthode séquentielle/bayésienne pour décider sans se tromper.
4. Parce qu'il peut apprendre des données empoisonnées, des étiquettes bruitées ou un concept drift temporaire, et propager une régression sans validation humaine. Il peut aussi amplifier une attaque si l'attaquant contrôle des données d'entraînement.
5. Parce que la même question peut avoir une réponse différente selon la version du prompt, des documents ou de la politique ; une réponse en cache produite sous une ancienne politique peut être incorrecte, non conforme ou citer des sources obsolètes.

</details>

> **À retenir**
>
> - **Versionnez le système complet** : données, modèle, prompt, index, politique, outils et évaluations.
> - **Déployez petit, mesurez, revenez vite** : shadow/canary avec garde-fous, volume minimal et rollback testé.
> - **La qualité dérive même quand le service est disponible** : surveillez performance, dérive, coût et sécurité, et gardez une porte d'évaluation.
