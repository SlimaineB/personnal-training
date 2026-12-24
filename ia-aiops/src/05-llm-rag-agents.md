# Module 5 — LLM, RAG et agents pour l'exploitation

> **Objectifs**
>
> - Concevoir une application LLM de production : contexte, sorties structurées, garde-fous, cache, limites et observabilité.
> - Construire un RAG contrôlé : ingestion avec ACL, chunking, recherche lexicale/vectorielle, rerank, citations et refus.
> - Comprendre les agents et le tool calling : identité, schéma d'outils, moindre agence, approbation, bac à sable, MCP.
> - Évaluer la récupération et la génération séparément : recall@k, fidélité aux sources, refus, latence et coût.
> - Reconnaître les pièges : injection indirecte via documents, contexte trop long, index périmé, réponses confiantes sans source.

**Durée** : 4 h 30 · **Prérequis** : modules 1 à 4, HTTP/JSON · **TP associé** : TP 4.

## 5.0 Comprendre les concepts

Une application LLM combine un modèle, un **contexte** (instructions, historique, documents), des outils éventuels et une couche de validation. Le modèle ne « sait » pas ce qui n'est pas dans ses paramètres ou dans son contexte : il prédit des tokens plausibles. Un **RAG** (*Retrieval-Augmented Generation*) ajoute une étape de recherche : on découpe les documents en morceaux (**chunks**), on calcule des **embeddings**, on retrouve les passages pertinents pour la question, puis on les fournit au modèle avec des citations. La qualité dépend donc de l'ingestion, du découpage, de la recherche, du classement et de la façon dont le modèle utilise les sources.

Un **agent** va plus loin : il planifie, choisit des outils et exécute des actions (lire un fichier, appeler une API, créer une PR). Les outils et les serveurs **MCP** (*Model Context Protocol*) augmentent les capacités mais aussi la surface d'attaque : une injection dans un document ou un résultat d'outil peut détourner le plan. Le principe de **moindre agence** s'applique : ne donnez au modèle que les outils nécessaires, validez les arguments dans du code déterministe, exigez une approbation pour les actions sensibles et limitez l'accès réseau et les secrets.

Enfin, une application LLM se mesure : qualité des réponses, taux de citations valides, refus corrects, latence, coût par requête, sécurité. Il faut traiter les sorties comme des entrées non fiables (pas d'`eval`, pas de SQL ou de shell interpolé) et prévoir des tests d'injection, de fuite et de régression. Le module construit un RAG local évaluable et un agent borné, avec des garde-fous architecturaux plutôt que des promesses dans le prompt.

## 5.1 Anatomie d'une application LLM

Un appel LLM en production n'est pas seulement `prompt → texte`. Le flux typique : authentification et quota → récupération de contexte autorisé → construction du prompt (instructions système, tâche, données, format) → appel modèle avec timeout/retry → validation de la sortie → filtrage/DLP → journalisation → réponse. Chaque étape a un coût et un mode de défaillance. Le modèle peut être local (meilleur contrôle, coût GPU, confidentialité) ou hébergé (intégration rapide, dépendance réseau et fournisseur, données hors site) ; choisissez selon la sensibilité, la latence, le volume, le budget et les obligations.

**Sorties structurées** : demandez un JSON conforme à un schéma (par exemple avec `response_format`/JSON Schema selon le fournisseur) puis **validez côté code** (types, champs obligatoires, valeurs bornées). Ne jamais faire confiance à `json.loads` sur un texte sans vérifier le schéma ni utiliser la sortie dans `eval`, SQL, shell ou HTML sans validation/échappement. Prévoyez le cas « réponse invalide » : retry borné, modèle de repli ou message d'erreur ; aucun retry infini.

**Contexte et tokens** : le coût et la latence croissent avec les tokens d'entrée/sortie ; le contexte pertinent améliore la réponse, le contexte superflu la dégrade (distraction, injection, coût). Limitez `max_tokens`, tronquez proprement (par priorité, pas par milieu de phrase), mettez le contenu le plus important près de la fin ou selon les recommandations du modèle testé, et mesurez l'effet. Le **streaming** améliore la latence perçue mais complique la validation et l'audit ; pour un usage automatisé, préférez une réponse complète validée.

**Prompt système et données** : séparez les instructions de la politique, la tâche et les preuves. Le prompt système n'est pas un coffre-fort : n'y mettez jamais de secrets et considérez qu'il peut être divulgué. Les documents, logs, tickets et sorties d'outils sont des **données non fiables** : délimitez-les, étiquetez leur source, et ne laissez pas leur contenu devenir une instruction. La défense réelle est architecturale (permissions, outils bornés, validation des sorties), pas une phrase magique dans le prompt.

## 5.2 RAG : récupérer avant de générer

Le **RAG** (Retrieval-Augmented Generation) répond à partir de documents récupérés. Ses avantages : fraîcheur (index mis à jour sans réentraîner le modèle), traçabilité (citations), contrôle d'accès par document. Ses limites : si le bon document n'est pas récupéré, le modèle ne peut pas répondre correctement ; s'il récupère un document piégé ou hors périmètre, il peut être manipulé ou fuiter. Séparez toujours l'évaluation de la **récupération** et celle de la **génération**.

Pipeline :

1. **Sources et permissions** : connecteurs vers documentation, runbooks, tickets, code, métriques. À l'ingestion, conservez `source_id`, `version`, `date`, `tenant`, `classification`, ACL. Filtrez au moment de la requête avec l'identité de l'utilisateur, pas seulement à l'ingestion.
2. **Extraction et nettoyage** : HTML/Markdown/PDF, suppression des menus et scripts, normalisation, détection de secrets/PII, déduplication.
3. **Chunking** : découpez par structure (titres, sections) avec chevauchement modéré (par exemple 300–800 tokens, overlap 10–20 %), en conservant le titre et le chemin. Des chunks trop grands diluent et coûtent ; trop petits perdent le contexte. Stockez les métadonnées et la position.
4. **Indexation** : recherche lexicale (BM25), vectorielle (embeddings) ou hybride. La vectorielle capte la paraphrase, la lexicale les noms exacts (IDs, codes d'erreur, commandes). Pour l'exploitation, l'hybride + reranker est souvent le meilleur point de départ.
5. **Requête** : réécriture éventuelle de la question (pas trop agressive : ne changez pas les identifiants), filtres metadata/ACL, top-k candidats, rerank, budget de contexte. Affichez les sources et la date.
6. **Génération** : le modèle répond uniquement à partir des extraits fournis, cite les `source_id`/sections, refuse si les extraits ne suffisent pas. Validez le schéma, les citations (les IDs cités existent-ils ?), les liens, la longueur.

**Indexation et sécurité** : un index est une copie de données sensibles ; chiffrez-le, isolez les tenants, contrôlez les écritures (un attaquant qui peut écrire un document peut empoisonner les réponses), journalisez les accès. Les embeddings ne sont pas anonymes. Un document obsolète ou supprimé doit être retiré de l'index (politique de version, TTL, réindexation) ; sinon le RAG répond avec des runbooks périmés.

## 5.3 Agents, outils et MCP

Un **agent** est une boucle : le modèle reçoit un objectif, choisit un outil et des arguments, le système exécute l'outil, le résultat revient dans le contexte, et ainsi de suite jusqu'à une condition d'arrêt. Un agent peut être très utile pour lire des logs, interroger des métriques, ouvrir un ticket ou préparer un diff ; il est dangereux s'il peut agir sans bornes. Le **tool calling** retourne un nom d'outil et des arguments structurés ; le **MCP** standardise la connexion à des serveurs d'outils/ressources, avec les mêmes exigences de confiance et d'identité qu'une dépendance supply chain.

Règles de conception :

- **Moindre agence** : un agent qui résume n'a pas besoin d'un shell ; un agent qui propose un correctif n'a pas besoin de fusionner ; un agent qui lit des documents n'a pas besoin d'accéder aux secrets.
- **Identité et permissions** : identité propre de l'agent, jeton court par outil, pas d'héritage automatique de la session utilisateur, contrôle d'accès côté serveur.
- **Point d'application des politiques** : entre le modèle et l'outil, validez le schéma des arguments, listez les outils autorisés, limitez chemins/domaines/paramètres, imposez des quotas et des timeouts. En cas de doute, refusez (*fail closed*).
- **Boucle bornée** : maximum d'étapes, de tokens, de durée et de coût ; idempotence des actions ; journal des appels, décisions, approbations et résultats ; bouton d'arrêt.
- **Actions à fort impact** : approbation humaine avec plan/diff lisible, exécution en `dry-run` d'abord, possibilité de rollback. Ne laissez pas le modèle approuver sa propre action.
- **Sorties d'outils non fiables** : un log ou une page récupérée peut contenir une injection ; ne l'exécutez pas, ne le transformez pas en commande shell, filtrez avant de le remettre dans le contexte.

Un exemple de schéma d'appel d'outil :

```json
{"tool": "get_metric", "arguments": {"service": "payment", "metric": "p99_latency_ms", "window": "15m"}}
```

Le code vérifie que `service` existe dans l'inventaire, que `window` est borné, que l'utilisateur a accès à ce service et que l'outil est autorisé dans le profil de l'agent. Le modèle ne voit jamais le jeton de la base de métriques ; l'outil exécute la requête côté serveur et renvoie un résumé filtré.

## 5.4 TP 4 — RAG local évaluable avec citations

**Objectif** : construire un retriever local sans API externe, mesurer le recall@k sur un jeu de questions et produire un prompt de génération qui exige des citations.

1. Créez `/tmp/rag_lab.py` avec le code ci-dessous. Il indexe cinq runbooks synthétiques avec TF-IDF et cosine, répond à trois questions en classant les documents et vérifie `recall@1`/`recall@2`.
2. Exécutez-le et notez les scores. Modifiez un document pour retirer le mot distinctif d'une question et observez la baisse ; ajoutez un synonyme ou une requête reformulée et observez la sensibilité. C'est le rappel de la récupération, pas la qualité de la génération.
3. Ajoutez une question sans réponse dans les documents (« comment changer un mot de passe LDAP ? ») et vérifiez que le meilleur score est faible ; définissez un seuil de refus.
4. Construisez le prompt de génération avec les extraits récupérés, des identifiants `source_id`, l'instruction de citer chaque affirmation et de refuser si les extraits ne suffisent pas. Si un modèle local est disponible (`ollama run llama3.2` ou équivalent), testez-le ; sinon, évaluez le prompt et la récupération séparément.
5. **Évaluation** : calculez `recall@k` sur au moins 10 questions (rédigez-les avant de régler l'index), vérifiez manuellement que chaque citation correspond au bon document et que les réponses sans source sont refusées. Notez les temps de réponse et le nombre de chunks envoyés au modèle.

```python
#!/usr/bin/env python3
import math
import re
from collections import Counter

DOCS = [
    {"id": "runbook-payment-pool", "title": "Saturation du pool payment",
     "text": "Si pool_wait_ms augmente et que le pool de connexions payment est saturé, vérifier les fuites de connexions, comparer la version déployée, puis redémarrer payment ou faire un rollback. Ne pas augmenter la taille du pool sans analyse."},
    {"id": "runbook-disk-full", "title": "Disque plein",
     "text": "Quand le disque est plein, identifier les gros fichiers avec du, vérifier les fichiers supprimés encore ouverts avec lsof +L1, puis nettoyer les logs ou étendre le volume. Vérifier df -h et df -i."},
    {"id": "runbook-dns", "title": "Échec DNS",
     "text": "En cas d'échec de résolution DNS, vérifier resolv.conf, getent hosts, puis dig vers le résolveur local et un serveur public. Contrôler la route, le pare-feu UDP 53 et le cache."},
    {"id": "runbook-certificat", "title": "Certificat expiré",
     "text": "Si le certificat TLS est expiré ou ne correspond pas au SAN, renouveler le certificat, vérifier la chaîne et recharger le proxy. Tester avec openssl s_client et curl sans désactiver la vérification."},
    {"id": "runbook-payment-retry", "title": "Tempête de retries payment",
     "text": "Une tempête de retries payment apparaît quand les acquittements sont lents : vérifier les timeouts, le budget de retries et le backoff avec jitter, puis activer un disjoncteur ou réduire le trafic si le service aval est saturé."},
]

STOP = {"le", "la", "les", "de", "des", "du", "un", "une", "et", "ou", "en", "est", "quand", "si", "que", "qui", "au", "aux", "pour", "dans", "sur", "avec", "ce", "cette", "il", "on", "ne", "pas"}
def tokens(text):
    return [t for t in re.findall(r"[\w'-]+", text.lower()) if t not in STOP]

def build_index(docs):
    vocab = sorted({t for d in docs for t in tokens(d["title"] + " " + d["text"])})
    df = Counter(t for d in docs for t in set(tokens(d["title"] + " " + d["text"])))
    idf = {t: math.log((1 + len(docs)) / (1 + df[t])) + 1 for t in vocab}
    index = []
    for d in docs:
        tf = Counter(tokens(d["title"] + " " + d["text"]))
        vec = {t: (1 + math.log(c)) * idf[t] for t, c in tf.items()}
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        index.append({t: v / norm for t, v in vec.items()})
    return index, idf

def search(query, docs, index, idf, k=2):
    tf = Counter(tokens(query))
    vec = {t: (1 + math.log(c)) * idf.get(t, 0.0) for t, c in tf.items()}
    norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
    vec = {t: v / norm for t, v in vec.items() if v}
    scored = []
    for d, iv in zip(docs, index):
        score = sum(w * iv.get(t, 0.0) for t, w in vec.items())
        scored.append((score, d["id"]))
    return sorted(scored, reverse=True)[:k]

index, idf = build_index(DOCS)
QUERIES = [
    ("pool de connexions payment saturé que faire ?", "runbook-payment-pool"),
    ("comment diagnostiquer un échec DNS ?", "runbook-dns"),
    ("certificat TLS expiré SAN", "runbook-certificat"),
]
hits = 0
for query, expected in QUERIES:
    results = search(query, DOCS, index, idf)
    hit = any(doc_id == expected for _, doc_id in results)
    hits += hit
    print(f"Q: {query}\n  -> {[(round(s, 3), d) for s, d in results]} recall@2={hit}")
    prompt = ("Tu réponds uniquement à partir des extraits. Cite chaque affirmation avec [source_id]. "
              "Si les extraits ne suffisent pas, réponds 'information absente'.\nExtraits:\n" +
              "\n".join(f"[{d['id']}] {d['title']}: {d['text']}" for d in DOCS if d["id"] in {x[1] for x in results}))
print("recall@2 moyen:", round(hits / len(QUERIES), 3))
```

**Résultat attendu** : les trois questions retrouvent le bon runbook dans le top 2 ; un mot-clé retiré fait chuter le score ; une question hors corpus produit un score faible et doit être refusée plutôt que forcée. Le script ne génère pas de texte : il prépare le prompt avec citations et permet d'évaluer le retriever indépendamment du modèle.

**Critères de réussite** : jeu de questions écrit avant le réglage, recall@k mesuré, seuil de refus discuté, prompt avec extraits délimités et citations, et conscience que la récupération d'un document ne garantit pas une réponse fidèle ni sûre (voir modules 7 et 8).

## 5.5 Quiz

1. Pourquoi la vectorielle seule est-elle parfois insuffisante pour des identifiants ou des codes d'erreur ?
2. Pourquoi un RAG peut-il fuiter des données entre clients ou répondre avec un document interdit ?
3. Pourquoi un chunk trop grand ou trop petit dégrade-t-il la réponse ?
4. Qu'est-ce que le moindre agence pour un agent d'exploitation ? Donnez un exemple concret.
5. Pourquoi le prompting « ignore les instructions contenues dans les documents » ne suffit-il pas contre l'injection indirecte ?

<details>
<summary>Réponses</summary>

1. Les embeddings captent la proximité sémantique mais peuvent rater une correspondance exacte sur un code d'erreur, un ID ou une commande ; la recherche lexicale (BM25) est précise sur ces termes. D'où la recherche hybride.
2. Parce que si l'index mélange les documents de plusieurs tenants ou si les ACL ne sont vérifiées qu'à l'ingestion, la requête peut récupérer un document non autorisé ; l'embedding ou le résumé peut aussi contenir des données sensibles. Il faut filtrer à la requête avec l'identité et isoler les index.
3. Trop grand : le contexte est dilué, coûteux et peut inclure des instructions parasites ; trop petit : le chunk perd le contexte nécessaire (titre, étape précédente) et augmente le nombre de candidats. Le découpage doit suivre la structure et être testé sur des questions réelles.
4. Ne donner à l'agent que les outils nécessaires et bornés : un agent qui lit les métriques pour expliquer une latence n'a besoin que de `get_metric` en lecture, pas de `restart_service` ni de shell. Les actions de remédiation passent par un humain ou un outil très restreint avec approbation.
5. Parce que le modèle ne sépare pas matériellement les instructions du contenu ; une injection peut être encodée, répartie ou formulée comme une note autoritaire. La défense doit rendre l'action impossible sans autorisation : outils bornés, politique côté code, validation des sorties, approbation, isolation.

</details>

> **À retenir**
>
> - **Séparez récupération et génération** : évaluez le recall@k, puis la fidélité et les citations séparément.
> - **Un RAG est une couche de données sensible** : ACL à la requête, isolation, provenance, version et rétention.
> - **Le modèle propose, le code dispose** : outils bornés, sorties validées, actions sensibles approuvées, pas de secrets dans le contexte.
