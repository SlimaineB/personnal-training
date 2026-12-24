# Module 5 — Logs, traces et profiling

> **Objectifs**
>
> - Concevoir des logs structurés, corrélables et économiquement maîtrisés.
> - Comprendre le modèle de spans, le contexte distribué et les stratégies d'échantillonnage.
> - Lire une trace, identifier le chemin critique et corréler logs, métriques et traces.
> - Utiliser le profilage continu pour expliquer les coûts CPU, mémoire et verrous.
> - Réaliser le TP 5 : analyser une trace distribuée et corréler des logs à un incident.

**Durée** : 4 h · **Prérequis** : modules 1 à 3, HTTP, JSON · **TP associé** : TP 5.

## 5.0 Comprendre les concepts

Les métriques sont agrégées et peu coûteuses, mais elles ne disent pas **pourquoi** une requête est lente ni **quelle** instance a échoué. Les logs racontent des événements discrets avec un contexte riche, mais leur volume et leur indexation coûtent cher. Les traces relient les opérations d'une même requête à travers plusieurs services et permettent de voir le chemin critique et les goulots. Les **profils** montrent où le temps CPU ou la mémoire est consommé à l'intérieur d'un processus. Les **événements** (déploiements, changements, incidents) expliquent les corrélations temporelles.

La clé de l'observabilité n'est pas d'accumuler les signaux, mais de les **corréler**. Un identifiant de trace dans une ligne de log, un `trace_id` dans une erreur, un exemplaire de trace attaché à une métrique d'histogramme, un profil lié à un span : ces liens transforment une enquête de plusieurs heures en quelques requêtes. La corrélation se prépare **avant** l'incident : choisissez les identifiants, propagez-les dans les appels, normalisez les noms de service et les niveaux, et documentez où trouver quoi.

Le compromis central est **fidélité contre coût**. Conserver tous les logs de debug et toutes les traces pendant un an est rarement soutenable ; ne conserver que des moyennes agrégées rend le diagnostic impossible. La bonne approche est de combiner : rétention courte pour les données détaillées, rétention longue pour les agrégats et les événements importants, échantillonnage intelligent pour les traces (garder toutes les erreurs et les requêtes lentes), et redaction des données sensibles à la source.

## 5.1 Logs : structure, rétention et coût

Un log exploitable est **structuré** (JSON ou key=value), écrit sur stdout/stderr pour les applications conteneurisées, avec un horodatage UTC, un niveau, un service, un environnement, un identifiant de requête et, si possible, `trace_id` et `span_id`. Évitez les messages multi-lignes non structurés et les empilements d'exceptions concaténés : les parseurs et les recherches en souffrent. Utilisez des niveaux cohérents (`DEBUG`, `INFO`, `WARN`, `ERROR`, `FATAL`) et ne journalisez pas de secrets, jetons, numéros de carte ou données personnelles inutiles.

Pour Loki, les **labels** indexent les flux : ils doivent être peu cardinaux (`namespace`, `app`, `level`, `env`). Ne mettez jamais `trace_id`, `user_id`, `request_id` ou une URL complète dans les labels : cela crée un flux par identifiant et explose l'index. Ces valeurs restent dans le corps du log et se cherchent avec des filtres. Pour Elasticsearch/OpenSearch, le mapping, les index et la rétention par cycle de vie (ILM/ISM) déterminent le coût ; attention aux champs dynamiques non maîtrisés.

```json
{
  "ts": "2026-12-24T10:15:03.412Z",
  "level": "ERROR",
  "service": "orders-api",
  "env": "prod",
  "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736",
  "span_id": "00f067aa0ba902b7",
  "msg": "payment authorization failed",
  "order_id": "ord-7842",
  "duration_ms": 1840,
  "error.type": "timeout",
  "error.upstream": "payments"
}
```

Politiques utiles : échantillonner les logs `DEBUG` par service et par période ; agréger les logs répétitifs (par exemple ne pas écrire une ligne par requête réussie si les métriques suffisent) ; appliquer une rétention courte (7 à 30 jours) pour le brut et archiver les logs d'audit selon les obligations légales ; chiffrer au repos et en transit ; restreindre l'accès par tenant ou par équipe. Mesurez le coût par GB ingéré et par service, car le log est souvent le poste le plus cher de la facture.

## 5.2 Traces : spans, contexte et échantillonnage

Une **trace** est un arbre de **spans**. Chaque span décrit une opération : nom, service, début, durée, statut, attributs (par exemple `http.method`, `db.statement` expurgé, `http.status_code`) et événements. Un span enfant représente un appel ou un traitement déclenché par le parent ; le **span racine** couvre la requête entière. La propagation du contexte se fait via les en-têtes W3C Trace Context (`traceparent`, `tracestate`), et l'instrumentation automatique d'OpenTelemetry couvre de nombreux frameworks HTTP, gRPC, SQL et clients de files.

Le **chemin critique** d'une trace est la chaîne de spans qui détermine la durée totale. Un service peut passer 20 ms dans son propre code et 1 800 ms en attente d'un appel aval : la trace le montre immédiatement. Cherchez les spans lents, les appels séquentiels qui pourraient être parallélisés, les boucles N+1, les retries et les attentes de verrou. Vérifiez le statut et les événements d'erreur, mais aussi les **attributs manquants** : un span sans code HTTP ni erreur est souvent un span non instrumenté.

L'**échantillonnage** réduit le volume. L'échantillonnage en tête décide au début de la trace (par exemple 1 à 10 %) et peut rater des erreurs rares ; l'échantillonnage en queue décide après avoir vu la trace complète et permet de conserver toutes les traces en erreur ou lentes, au prix d'un buffer. Combinez les deux : un taux de base faible en tête, puis une politique en queue pour les erreurs, les durations élevées et un échantillon de requêtes normales. Ne sacrifiez pas la représentativité des SLO : les métriques restent la source de vérité pour les taux, les traces servent au diagnostic.

L'**exemplar** relie un bucket d'histogramme à une trace : quand un p95 dépasse le seuil, on ouvre directement une trace représentative. OpenTelemetry et Prometheus supportent ce lien. Pour les logs, le `trace_id` permet de passer d'un span à ses lignes, et inversement. Ces liens doivent être testés en recette : un identifiant présent mais non indexé ou non propagé ne sert à rien.

## 5.3 Profiling continu et événements

Le **profilage continu** échantillonne périodiquement la pile d'appels d'un processus pour produire des **flame graphs** et des profils agrégés : CPU, temps réel, allocations mémoire, contention de verrous, I/O. Il répond à la question « où le code passe-t-il son temps ? » que ni les métriques ni les traces ne résolvent parfaitement. Pyroscope, Parca, Polar Signals et les profilers des suites SaaS couvrent plusieurs langages ; l'overhead dépend de la fréquence d'échantillonnage et de l'agent.

Un flame graph se lit de bas en haut : la largeur représente la proportion du temps ou des allocations, pas la durée absolue d'un appel. Une large barre en bas signifie une fonction consommée souvent ; une barre profonde indique une chaîne d'appels. Comparez les profils avant/après un déploiement, corrélez-les avec les traces et les métriques, et conservez-les assez longtemps pour analyser les régressions. Attention aux symboles manquants (binaires strippés, JIT) et aux coûts de stockage des profils.

Les **événements** complètent le tableau : déploiements, changements de configuration, bascules de trafic, expirations de certificats, migrations. Un flux d'événements horodaté et corrélé aux traces et aux métriques transforme un tableau de bord en chronologie d'incident. Les **logs d'audit** (qui a fait quoi, quand, sur quelle ressource) sont un cas particulier : ils ne servent pas au débogage applicatif mais à la sécurité et à la conformité, avec une rétention et un contrôle d'accès distincts.

## 5.4 TP 5 — Analyser une trace et corréler des logs

**Objectif** : reconstruire un arbre de spans, identifier le chemin critique, localiser l'erreur et relier une ligne de log à un span.

Le script suivant analyse une trace synthétique de commande. Les durées sont en millisecondes et les relations parent/enfant sont explicites.

```python
from collections import defaultdict

spans = [
    {"id": "root", "parent": None, "service": "frontend", "op": "POST /orders", "start": 0, "dur": 1900, "status": "OK"},
    {"id": "auth", "parent": "root", "service": "auth", "op": "POST /verify", "start": 20, "dur": 120, "status": "OK"},
    {"id": "order", "parent": "root", "service": "orders-api", "op": "create_order", "start": 150, "dur": 1720, "status": "ERROR"},
    {"id": "pay", "parent": "order", "service": "payments", "op": "POST /authorize", "start": 200, "dur": 1600, "status": "ERROR"},
    {"id": "db_pay", "parent": "pay", "service": "payments-db", "op": "INSERT payment", "start": 230, "dur": 300, "status": "OK"},
    {"id": "retry", "parent": "pay", "service": "payments", "op": "POST /authorize retry", "start": 850, "dur": 900, "status": "ERROR"},
    {"id": "db_order", "parent": "order", "service": "orders-db", "op": "INSERT order", "start": 1780, "dur": 60, "status": "OK"},
]

by_parent = defaultdict(list)
by_id = {}
for s in spans:
    by_parent[s["parent"]].append(s)
    by_id[s["id"]] = s

def children_of(node):
    return sorted(by_parent.get(node, []), key=lambda x: x["start"])

def critical_path(span):
    kids = children_of(span["id"])
    if not kids:
        return [span]
    slowest_kid = max(kids, key=lambda s: s["dur"])
    return [span] + critical_path(slowest_kid)

root = by_id["root"]
path = critical_path(root)
total = root["dur"]
errors = [s for s in spans if s["status"] != "OK"]
slowest_non_root = max((s for s in spans if s["parent"]), key=lambda s: s["dur"])
log_line = {
    "ts": "2026-12-24T10:15:03.412Z",
    "level": "ERROR",
    "service": "payments",
    "trace_id": "T-7842",
    "span_id": "retry",
    "msg": "upstream timeout after retry",
}

print(f"trace_duree={total}ms spans={len(spans)} erreurs={len(errors)}")
print("chemin_critique=" + " -> ".join(f"{s['service']}/{s['op']}" for s in path))
print(f"span_le_plus_lent={slowest_non_root['op']} ({slowest_non_root['dur']}ms)")
print(f"log_correle={log_line['trace_id']}:{log_line['span_id']} sur {by_id[log_line['span_id']]['service']}")
```

**Travail demandé** :

1. Reconstruisez l'arbre et vérifiez le chemin critique. Pourquoi la durée du span `order` (1 720 ms) est-elle presque égale à celle du span `pay` (1 600 ms) ?
2. Identifiez la cause probable de l'erreur et les deux spans qui montrent une séquence de retry.
3. Proposez une requête de recherche de logs dans Loki et une requête dans Elasticsearch pour retrouver toutes les lignes de cette trace. Quels champs doivent exister dans les logs ?
4. Ajoutez un exemplaire de trace sur un histogramme Prometheus : quel est l'intérêt et quelle est la limite de cette approche ?
5. Rédigez une politique d'échantillonnage : 100 % des erreurs et des requêtes > 2 s, 5 % des requêtes normales, rétention 14 jours pour les traces et 30 jours pour les logs d'erreur.

**Résultat attendu** : `trace_duree=1900ms spans=7 erreurs=3`, `chemin_critique=frontend/POST /orders -> orders-api/create_order -> payments/POST /authorize -> payments/POST /authorize retry`, `span_le_plus_lent=create_order (1720ms)`, `log_correle=T-7842:retry sur payments`. Les trois spans en erreur sont `create_order`, `POST /authorize` et son retry. Le diagnostic est beaucoup plus rapide qu'avec des moyennes agrégées : `create_order` (1 720 ms) englobe l'autorisation de paiement (1 600 ms) puis son retry, qui dominent la latence et portent l'erreur.

### Dépannage

- Si un span n'apparaît pas dans l'arbre, son `parent` est inconnu ou la trace a été échantillonnée partiellement : vérifiez la propagation du contexte et la politique d'échantillonnage.
- Des horloges désynchronisées entre nœuds faussent start/durée : synchronisez NTP et préférez les durées mesurées localement.
- Un `trace_id` dans les logs mais absent des traces signifie souvent que l'échantillonnage en tête a éliminé la trace : utilisez l'échantillonnage en queue pour les erreurs.

## 5.5 Quiz

1. Pourquoi les `trace_id` ne doivent-ils pas être des labels Loki ?
2. Quelle différence entre échantillonnage en tête et en queue ?
3. Comment lit-on un flame graph, et que représente la largeur d'une barre ?
4. Quels champs minimaux rendre obligatoires dans un log structuré ?
5. Pourquoi les métriques restent-elles la source de vérité des SLO même avec les traces ?

> **À retenir**
> Les logs, traces et profils sont complémentaires : **les métriques détectent, les traces localisent, les logs expliquent, les profils optimisent**. Leur valeur vient de leurs liens (`trace_id`, `span_id`, exemplaires, événements) et de la discipline de rétention qui les rend abordables.
