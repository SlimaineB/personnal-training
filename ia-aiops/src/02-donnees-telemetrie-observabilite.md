# Module 2 — Données, télémétrie et observabilité

> **Objectifs**
>
> - Concevoir une télémétrie exploitable par l'IA : métriques, logs, traces et événements de changement.
> - Comprendre OpenTelemetry, le rôle du collecteur, l'échantillonnage, la cardinalité et le coût de stockage.
> - Définir et contrôler la qualité des données : fraîcheur, complétude, doublons, horloges, schéma, cohérence de labels.
> - Intégrer la confidentialité et la rétention dès la conception (minimisation, PII, isolation multi-tenant, chiffrement).
> - Construire un jeu de données reproductible pour l'AIOps et distinguer télémétrie et vérité terrain.

**Durée** : 3 h 30 · **Prérequis** : module 1, Linux et HTTP/JSON · **TP associé** : TP 1.

## 2.0 Comprendre les concepts

L'observabilité repose sur des **signaux** : métriques (séries temporelles), logs (événements), traces (parcours distribués) et parfois profils ou événements métier. Une métrique est peu coûteuse à agréger mais perd le détail ; un log garde le contexte mais coûte cher en stockage et en indexation ; une trace relie les étapes d'une requête mais doit être échantillonnée. La qualité et la cohérence de ces signaux comptent plus que leur volume : un mauvais horodatage, un schéma instable ou une étiquette incohérente rendent les analyses fausses.

La **cardinalité** est le nombre de combinaisons d'étiquettes d'une métrique. Mettre `user_id`, `trace_id` ou un chemin d'URL non normalisé dans une métrique peut créer des millions de séries et faire exploser la mémoire et le coût. Il faut choisir des dimensions agrégées (service, endpoint, code, région), stocker le détail dans les logs ou traces, et normaliser les valeurs. Les **labels** d'une trace ou d'un log doivent suivre des conventions (OpenTelemetry, noms de services, environnements) pour permettre la corrélation.

Un pipeline de télémétrie comporte des producteurs, des collecteurs, de l'échantillonnage, du filtrage, du routage et une rétention. La **confidentialité** et la gouvernance des données s'appliquent dès la collecte : ne pas ingérer de secrets, minimiser les données personnelles, limiter la durée de vie, contrôler les accès et documenter les usages. Le module montre comment concevoir un pipeline reproductible et contrôler sa qualité avant de construire des alertes ou des modèles par-dessus.

## 2.1 Les signaux de l'observabilité

Un système AIOps consomme quatre familles de signaux :

1. **Métriques** : séries temporelles numériques (`http_requests_total`, `http_request_duration_seconds_bucket`, `node_memory_working_set_bytes`). Compactes, adaptées aux tendances, seuils et prévisions, mais pauvres en contexte.
2. **Logs** : événements horodatés, structurés si possible (`timestamp`, `severity`, `service`, `trace_id`, `event`, attributs). Riches en détails, coûteux en volume et en nettoyage.
3. **Traces** : arbres de spans avec `trace_id`/`span_id`, durée, statut, attributs et liens parent-enfant. Elles montrent le chemin d'une requête entre services, files, bases et appels externes.
4. **Événements de changement** : déploiements, changements de configuration, certificats, bascules DNS, règles de pare-feu, montées de version, incidents déclarés. Sans eux, un modèle corrèle des symptômes sans trouver la cause probable.

**OpenTelemetry (OTel)** standardise la collecte : SDK/auto-instrumentation dans les applications, protocole OTLP, collecteur avec `receivers`, `processors` et `exporters`. Le contexte de trace se propage via l'en-tête W3C `traceparent` ; les attributs de ressource identifient le service, l'environnement, la version et le cluster. Le collecteur est un point central de contrôle : filtrage, échantillonnage, masquage des données sensibles, enrichissement (déploiement, zone, tenant), routage vers plusieurs backends. Attention : un collecteur mal dimensionné ou sans buffer est un point de perte ; surveillez sa file, ses refus et ses erreurs d'export.

```yaml
# extrait de configuration OTel Collector (à adapter aux versions/exporters)
receivers:
  otlp:
    protocols:
      grpc:
      http:
processors:
  batch: {}
  memory_limiter:
    check_interval: 1s
    limit_mib: 512
  attributes/drop_pii:
    actions:
      - key: user.email
        action: delete
      - key: http.request.header.authorization
        action: delete
exporters:
  otlphttp/metrics:
    endpoint: "http://metrics-backend:4318"
  otlphttp/traces:
    endpoint: "http://traces-backend:4318"
service:
  pipelines:
    metrics:
      receivers: [otlp]
      processors: [memory_limiter, batch]
      exporters: [otlphttp/metrics]
    traces:
      receivers: [otlp]
      processors: [memory_limiter, attributes/drop_pii, batch]
      exporters: [otlphttp/traces]
```

**Échantillonnage** : tracer 100 % d'un fort trafic est souvent trop coûteux. Échantillonnez par probabilité (tête), par queue selon les erreurs/latences, ou par trace complète pour les incidents ; conservez toujours les compteurs exacts dans les métriques et les logs critiques. Un échantillonnage tête trop agressif peut faire disparaître justement la requête lente ; combinez avec des règles de rétention et des déclencheurs.

### 2.1.1 Types de métriques et pièges d'agrégation

Le type d'une métrique détermine les requêtes correctes. Un **compteur** (`http_requests_total`) ne fait qu'augmenter : on l'interroge par `rate`/`increase`, en tenant compte des remises à zéro au redémarrage, sinon un redémarrage ressemble à une chute de trafic ou à une valeur négative. Une **jauge** (`temperature`, `queue_depth`, `working_set_bytes`) représente une valeur instantanée : on peut la moyenner dans le temps, mais pas la dériver comme un compteur. Un **histogramme** stocke des compteurs par seau (`_bucket`) plus `_sum` et `_count` ; il permet d'agréger plusieurs instances en fusionnant les seaux avant de calculer le quantile, mais un quantile déjà calculé (**summary** ou p95 pré-calculé) ne s'additionne pas et ne se moyenne pas. Deux instances dont les p95 valent 100 ms et 500 ms ne donnent pas un p95 global de 300 ms : le résultat dépend du volume et de la forme des distributions.

```python
def p95(xs):
    xs = sorted(xs)
    return xs[int(0.95 * (len(xs) - 1))]

fast = [100] * 95 + [110] * 5
slow = [500] * 95 + [510] * 5
print(p95(fast), p95(slow), round((p95(fast) + p95(slow)) / 2, 1), p95(fast + slow))
```

Dans cet exemple, la moyenne des p95 donne 300 ms alors que le p95 global vaut 500 ms. Pour un tableau de bord fiable, conservez les seaux ou les séries brutes et agrégez avant de calculer le quantile ; pour un benchmark de modèle ou d'API, calculez le quantile sur l'ensemble des requêtes de la fenêtre. Les **exemplaires** (*exemplars*) relient une mesure agrégée à un `trace_id` : ils permettent de retrouver une requête lente sans transformer `trace_id` en label de métrique.

## 2.2 Cardinalité, schéma et qualité

La **cardinalité** est le nombre de combinaisons de labels. Mettre `user_id`, `request_id`, `email`, `URL complète` ou `message d'erreur` en label de métrique explose le nombre de séries, le stockage et la latence des requêtes. Les identifiants vont dans les traces/logs (avec contrôle d'accès) ou dans des exemplaires, pas dans les labels de métriques. Utilisez des labels bornés (`service`, `route` normalisée, `status_class`, `region`, `environment`), des histogrammes et des agrégations.

Un **schéma** minimal de télémétrie doit définir : noms et types des champs, unités (secondes, octets, millisecondes), sémantique des codes (HTTP, gRPC), fuseau et format temporel (UTC, RFC 3339), identifiants de corrélation (`trace_id`, `span_id`, `request_id`), niveau de sensibilité et politique de rétention. Documentez les `resource attributes` et appliquez un schéma validé à l'ingestion ; un champ libre `message` est nécessaire pour les logs, mais les champs structurés doivent être préférés pour les filtres et les modèles.

Dimensions de **qualité des données** :

- **fraîcheur** : délai entre l'événement et sa disponibilité (`ingest_lag`) ;
- **complétude** : trous dans une série, services qui n'émettent plus, spans orphelins ;
- **exactitude/cohérence** : unités incohérentes, labels renommés, doublons d'ingestion ;
- **unicité** : livraison « au moins une fois » (retries) ⇒ dédupliquez sur une clé stable ;
- **ordre temporel** : événements en retard ou désordonnés ; fenêtres d'agrégation et watermark ;
- **dérive** : changement de distribution des valeurs, des routes, des versions ou des volumes.

Les **horloges** sont critiques : sans NTP/PTP, les traces et les logs ne se corrèlent pas. Stockez l'horodatage de l'événement et l'horodatage d'ingestion ; en cas de décalage, préférez l'horodatage source pour la chronologie et signalez l'écart. Ne mélangez pas les unités (ms vs s) : c'est l'une des causes les plus fréquentes de faux pics dans les détecteurs.

### 2.2.1 Temps événement, retard et déduplication

Distinguez le **temps événement** (quand la chose s'est produite, sur l'hôte source) du **temps d'ingestion** (quand le backend l'a reçue). Un retard de 20 minutes peut venir d'un exportateur qui accumule, d'une file saturée ou d'une horloge décalée ; sans les deux timestamps, on ne sait pas si l'incident est ancien ou si la télémétrie est en panne. Un agrégateur par fenêtres utilise un **watermark** (par exemple « je considère la fenêtre 10:00–10:05 complète après 10:07 ») : les événements plus tardifs sont soit gardés en tampon, soit comptés à part, soit rejetés. Si vous ignorez les rejets, un retard réseau se transforme en trou dans la courbe puis en faux pic quand le lot arrive.

La livraison « au moins une fois » impose une **clé de déduplication** stable (`event_id`, ou `trace_id` + `span_id` + rôle) appliquée à l'ingestion ou au stockage. Un lot rejoué après erreur d'export double sinon les compteurs et les coûts. À l'inverse, une déduplication trop agressive sur un couple service + timestamp peut fusionner deux événements légitimes simultanés. En cas de trou suspect, vérifiez dans l'ordre l'horloge source, le `ingest_lag`, la file et les rejets du collecteur, les redémarrages d'exportateur, puis seulement le système observé.

## 2.3 Confidentialité, rétention et gouvernance des données

La télémétrie contient souvent des données personnelles ou secrètes : URL avec paramètres, en-têtes `Authorization`, cookies, e-mails, identifiants clients, contenu de tickets, chemins de fichiers. Appliquez la **minimisation** dès la collecte : ne collectez pas ce qui n'est pas nécessaire, masquez ou hachez les identifiants, supprimez les en-têtes sensibles dans le collecteur, séparez les environnements et les tenants. Le masquage naïf par regex ne suffit pas : un jeton peut apparaître dans un message libre, un stack trace ou une URL encodée.

Définissez une **politique de rétention** par signal : métriques agrégées 13 mois, traces détaillées 7 à 30 jours, logs d'audit plus longtemps, captures d'incident isolées et chiffrées. Le coût du stockage et la conformité (RGPD, secteur, contrats) imposent des durées et des accès différenciés. Chiffrez au repos et en transit, limitez les rôles, journalisez les accès aux données sensibles, et documentez les flux (qui envoie quoi à quel fournisseur de modèle). Pour les modèles hébergés hors de votre infrastructure, vérifiez la localisation, la rétention et l'usage des données par le fournisseur ; ne faites pas passer de secrets dans un prompt.

### 2.3.1 Provenance et diagnostic du pipeline

Chaque enregistrement doit pouvoir répondre à « d'où vient cette valeur et quelles transformations a-t-elle subies ? ». Conservez au minimum la source, le tenant, l'environnement, la version du collecteur et de la configuration, le timestamp d'origine, le timestamp d'ingestion et un indicateur de traitement (masqué, échantillonné, agrégé). Cette **provenance** n'est pas du remplissage : le jour où une alerte change de comportement, elle permet de distinguer une dérive du système d'un changement de pipeline, d'un nouveau nom de route ou d'une règle de masquage déployée la veille. Les transformations doivent être versionnées comme du code et testées sur un corpus de télémétrie contenant des secrets, des identifiants personnels, des entrées malformées et des unités incohérentes.

Les modes de défaillance du pipeline se diagnostiquent par les métriques du pipeline lui-même, pas par celles de l'application : taux de dépassement du `memory_limiter`, lots rejetés par l'exportateur, taille de file, latence d'ingestion, taux de doublons, erreurs de validation de schéma, nombre de champs masqués. Un collecteur qui perd 5 % de ses lots crée des trous que les détecteurs interpréteront comme des baisses de trafic ; un exportateur qui rejoue des lots crée des doubles comptages ; un renommage de label casse silencieusement les jointures et les tableaux de bord. Ajoutez un contrôle de cohérence (`sum(rate)` par service ≈ volume du load balancer) et une alerte sur le pipeline lui-même avant de faire confiance aux analyses IA qui le consomment.

## 2.4 TP 1 — Pipeline de télémétrie reproductible et contrôle qualité

**Objectif** : générer un jeu de télémétrie synthétique réaliste, détecter les défauts et calculer un indicateur fiable.

1. Écrivez `/tmp/telemetry_lab.py` avec le code ci-dessous. Il crée 30 points de métrique (5 min d'intervalle) avec un trou, un doublon, une valeur nulle, un désordre temporel et un label à forte cardinalité.
2. Exécutez-le et lisez le rapport : nombre de lignes, doublons, trous, valeurs invalides, cardinalité des labels, champs ressemblant à des données personnelles.
3. Ajoutez un contrôle de cohérence d'unité (latence en ms < 60 000) et un contrôle de fraîcheur (`now - max(timestamp) < 15 min` paramétrable).
4. Calculez le p95 de la latence sur les points valides et comparez avec/sans déduplication et avec/sans suppression du trou. Expliquez l'impact d'un `NaN` ou d'un doublon sur un z-score (module 3).

```python
#!/usr/bin/env python3
import json
from datetime import datetime, timedelta, timezone
from statistics import median

START = datetime(2026, 12, 24, 8, 0, tzinfo=timezone.utc)
STEP = timedelta(minutes=5)
rows = []
for i in range(30):
    if i == 12:                       # trou de télémétrie
        continue
    ts = START + i * STEP
    if i == 17:
        ts = ts - timedelta(minutes=7)  # point en retard/désordonné
    row = {
        "timestamp": ts.isoformat().replace("+00:00", "Z"),
        "service": "checkout",
        "metric": "http_request_duration_ms",
        "value": None if i == 20 else 120 + (i % 5) * 8 + (250 if i == 24 else 0),
        "labels": {"route": "/pay", "status": "200", "user_id": f"u{i:03d}"},
        "trace_id": f"trace-{i:03d}",
    }
    rows.append(row)
    if i == 5:
        rows.append(dict(row))        # doublon de livraison
with open("/tmp/telemetry_lab.jsonl", "w", encoding="utf-8") as f:
    for r in rows:
        f.write(json.dumps(r) + "\n")
print("généré:", len(rows), "lignes")
```

```python
#!/usr/bin/env python3
import json
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from statistics import median

def parse_ts(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))

rows = [json.loads(line) for line in open("/tmp/telemetry_lab.jsonl", encoding="utf-8")]
keys = [(r["timestamp"], r["service"], r["metric"]) for r in rows]
dups = [k for k, n in Counter(keys).items() if n > 1]
valid = []
for r in rows:
    if r["value"] is None:
        continue
    try:
        v = float(r["value"])
    except (TypeError, ValueError):
        continue
    if v < 0 or v > 60_000:
        continue
    valid.append(r)

timestamps = sorted(parse_ts(r["timestamp"]) for r in valid)
gaps = [b - a for a, b in zip(timestamps, timestamps[1:]) if b - a > timedelta(minutes=6)]
cardinality = defaultdict(set)
for r in valid:
    for k, v in r["labels"].items():
        cardinality[k].add(str(v))

lat = sorted(float(r["value"]) for r in valid)
p95 = lat[int(0.95 * (len(lat) - 1))] if lat else None
pii_keys = {"user_id", "email", "phone", "token", "authorization"}
pii = sorted({k for r in rows for k in r["labels"] if k.lower() in pii_keys})
print({"lignes": len(rows), "doublons": len(dups), "valides": len(valid),
       "trous": len(gaps), "desequences": sum(parse_ts(b["timestamp"]) < parse_ts(a["timestamp"]) for a, b in zip(rows, rows[1:])),
       "p95_ms": p95, "max_labels_uniques": max((len(v) for k, v in cardinality.items() if k == "user_id"), default=0),
       "labels_sensibles": pii})
```

**Résultat attendu** : `doublons=1`, `valides=29`, au moins un trou/écart anormal (3 écarts > 6 min, dont l'effet du point décalé), `desequences=1`, une valeur nulle exclue, `p95_ms=152.0`, `max_labels_uniques=28` (28 valeurs distinctes de `user_id` sur 29 lignes valides) et `labels_sensibles=['user_id']`. Le p95 ne doit pas être calculé sur les `None` ni sur les doublons ; après nettoyage, comparez les valeurs et notez que dédupliquer change le poids des mesures. Un point décalé peut créer un faux trou et un faux pic : triez et dédupliquez avant de calculer les intervalles.

**Critères de réussite** : vous savez expliquer pourquoi `user_id` ne doit pas devenir un label métrique, comment un doublon fausse une moyenne/p95, pourquoi un trou rend une détection de pic suspecte, et quelle métadonnée de provenance vous conserveriez pour auditer le pipeline. Nettoyez `/tmp/telemetry_lab.*` à la fin si vous le souhaitez.

## 2.5 Quiz

1. Quelle différence entre métrique, log et trace pour le diagnostic d'une latence élevée ?
2. Pourquoi mettre `request_id` en label Prometheus est-il problématique ? Où le placer ?
3. Que signifie une livraison « au moins une fois » pour un pipeline de logs, et comment la rendre idempotente ?
4. Pourquoi faut-il conserver les événements de déploiement dans la télémétrie AIOps ?
5. Pourquoi masquer les en-têtes `Authorization` dans le collecteur ne suffit-il pas à protéger les secrets ?

<details>
<summary>Réponses</summary>

1. La métrique montre une tendance agrégée et alerte, le log donne le détail d'un événement (message, exception), la trace montre le chemin et le temps passé par chaque span/service. On combine : métrique pour détecter, trace pour localiser, log pour expliquer.
2. Chaque `request_id` crée une série distincte : explosion de cardinalité, stockage, mémoire et requêtes. Placez-le dans les logs/traces ou dans un champ d'exemplaire, pas dans les labels d'une métrique.
3. Le producteur/collecteur peut renvoyer un lot après un échec, créant des doublons. Rendez l'ingestion idempotente avec une clé stable (`event_id`, `trace_id`+`span_id`, hash du log) et une déduplication côté stockage, ou acceptez les doublons avec une politique de comptage explicite.
4. Parce qu'un symptôme (latence, erreur) suit souvent un déploiement, un changement de configuration, de certificat ou de route. Sans ces événements, la corrélation est incomplète et la cause probable reste invisible.
5. Parce que le secret peut apparaître dans un message libre, une URL, un stack trace, un corps de requête ou un champ custom ; le masquage doit couvrir tous les chemins, être testé, et idéalement le secret ne doit jamais être collecté.

</details>

> **À retenir**
>
> - **Métriques pour détecter, traces pour localiser, logs pour expliquer, changements pour corréler.**
> - **La cardinalité et les horloges déterminent la qualité** : labels bornés, UTC, déduplication, contrôle des trous.
> - **La minimisation et la rétention se conçoivent dès la collecte** ; ne collectez pas ce que vous ne pouvez pas protéger.
