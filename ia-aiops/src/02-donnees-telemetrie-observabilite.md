# Module 2 : Données, télémétrie et observabilité

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Un diagnostic ne vaut que par la qualité des signaux qui le nourrissent. Ce chapitre montre comment distinguer métriques, logs et traces, maîtriser la cardinalité, fiabiliser un pipeline de télémétrie et intégrer confidentialité et gouvernance dès la collecte.

## 2. L'intuition

> **À retenir** : métriques, logs et traces répondent à des questions différentes ; bornez la cardinalité, agrégez avant de calculer les quantiles, normalisez et documentez le pipeline, et traitez confidentialité, rétention et qualité dès la collecte.

## 3. La construction mentale

![Carte du chapitre : Module 2 : Données, télémétrie et observabilité](assets/parcours/02-donnees-telemetrie-observabilite.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **2.1 Trois signaux, trois usages complémentaires**
- **2.2 La cardinalité, cet impôt invisible**
- **2.3 Types de métriques et calcul des quantiles**
- **2.4 Un pipeline reproductible, de la collecte à la rétention**
- **2.5 Les pièges d'un pipeline mal maîtrisé**

## 4. Le mécanisme réel

### 2.1 Trois signaux, trois usages complémentaires

Une **métrique** est une valeur numérique horodatée, généralement agrégée (CPU, latence, nombre de requêtes). Un **log** est un événement horodaté accompagné d'un message et de champs structurés. Une **trace** représente le parcours d'une requête à travers plusieurs services ; elle est composée de **spans**, chacun décrivant une opération avec un identifiant, un parent, une durée et des attributs. Les métriques sont peu coûteuses à agréger mais perdent le détail individuel ; les logs conservent le contexte mais pèsent sur le stockage et l'indexation ; les traces relient les étapes d'une requête mais doivent souvent être échantillonnées.

Une analogie simple est celle du système de santé d'une ville : les métriques sont les compteurs (température moyenne, nombre de passages aux urgences), les logs sont les fiches de chaque patient, et les traces sont le parcours d'un patient d'un service à l'autre. Aucun de ces outils ne suffit seul. Une hausse de latence moyenne sans trace ne dit pas quel service a ralenti ; une trace isolée sans métrique ne dit pas si le phénomène est massif ou marginal.

Il faut y ajouter les **événements de changement** : déploiement, modification de configuration, renouvellement de certificat, montée de charge, incident déclaré. Sans eux, on corrèle des symptômes sans identifier de cause candidate. Les attributs doivent suivre des conventions stables (nom du service, environnement, route, région, statut) pour que les signaux restent joignables entre eux. Enfin, un écart entre **temps événement** (heure de production) et **temps d'ingestion** (heure de réception) révèle une file saturée, un exportateur bloqué ou une horloge décalée : ce contrôle de qualité élémentaire évite des corrélations fausses.

### 2.2 La cardinalité, cet impôt invisible

La **cardinalité** d'une métrique est le nombre de combinaisons de valeurs de ses labels. Elle se multiplie : un service, vingt routes, cinq codes de statut et trois régions donnent déjà 300 séries par métrique ; ajouter un label `user_id` à un million de valeurs fait exploser ce nombre à 300 millions de séries possibles. Chaque série consomme mémoire, index et temps de requête, et la facture monte sans que la valeur du tableau de bord augmente.

La bonne pratique consiste à choisir des dimensions agrégées et stables : service, endpoint normalisé, méthode HTTP, code de statut, région, version. Les identifiants utiles au diagnostic (`user_id`, `trace_id`, `request_id`) doivent aller dans les logs ou les traces, où ils sont interrogeables ponctuellement. Les **exemplars** permettent de relier un bucket d'histogramme à un `trace_id` sans transformer ce dernier en label de métrique. Pour les URL, on normalise les paramètres variables (`/orders/123` devient `/orders/{id}`) afin qu'un identifiant ne crée pas une nouvelle série à chaque requête.

Un exemple chiffré montre l'enjeu : si `user_id` produit 28 valeurs distinctes sur 29 lignes d'un petit jeu de test, le taux de séries uniques frôle 100 %, ce qui annonce une explosion en production. Les contrôles de cardinalité doivent être automatisés : compter les valeurs uniques par label, alerter sur les labels à forte croissance et refuser en amont les hautes cardinalités dans les métriques. Les logs acceptent davantage de dimensions, mais leur schéma et leur volume doivent aussi être gouvernés.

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

### 2.4 Un pipeline reproductible, de la collecte à la rétention

**OpenTelemetry** (OTel) fournit un SDK, un protocole (OTLP) et un collecteur standard. Un collecteur enchaîne des `receivers` (ce qui entre), des `processors` (batch, masquage, filtrage, échantillonnage, routage) et des `exporters` (ce qui sort vers une base de métriques, un stockage de traces ou un index de logs). Cette standardisation facilite l'interopérabilité mais ne garantit pas la qualité des données : les contrôles restent à chaque étage.

L'**échantillonnage** mérite une décision explicite. L'échantillonnage en tête décide avant de voir la trace complète : il est peu coûteux mais aveugle aux erreurs rares. L'échantillonnage en queue attend la fin de la trace pour conserver en priorité les erreurs et les latences élevées : il améliore la valeur du diagnostic mais exige un tampon mémoire et une politique claire. Un bon pipeline combine souvent un échantillonnage de base et une conservation prioritaire des traces anormales.

La **confidentialité** et la **gouvernance** commencent dès la collecte. On n'ingère pas de secrets ni de mots de passe dans les logs, on minimise les données personnelles, on masque les champs sensibles avant export, on limite la rétention et on contrôle les accès. Un **watermark** indique à partir de quand une fenêtre temporelle est jugée complète ; les événements tardifs doivent être comptés ou rejetés selon une règle écrite, pas ignorés silencieusement. La **déduplication** s'appuie sur une clé stable suffisamment fine pour ne pas fusionner deux événements légitimes. Enfin, la **provenance** (source, transformations, stockage) permet de distinguer une panne applicative d'un changement de pipeline.

### 2.5 Les pièges d'un pipeline mal maîtrisé

Un pipeline qui ingère tout sans contrôle devient rapidement un coût et un risque. Les erreurs fréquentes sont : mettre un identifiant unique en label de métrique, oublier de normaliser les routes, laisser des données personnelles dans les logs, moyenner des quantiles, ignorer les trous et les doublons, ou saturer le collecteur jusqu'à créer une perte de télémétrie pendant l'incident même qu'on cherchait à observer. Ce dernier point est critique : la télémétrie doit être dimensionnée pour les pics, car c'est au moment où tout va mal qu'elle est la plus sollicitée.

Un contrôle qualité utile consiste à mesurer, pour chaque flux, le volume attendu, le volume reçu, le taux de rejets, la latence d'ingestion et la fraîcheur des données. Ces indicateurs se surveillent comme un service : une alerte sur la télémétrie manquante vaut souvent mieux qu'une alerte sur une métrique isolée. Une checklist courte avant mise en production (horloge UTC, unités, labels bornés, PII masquée, rétention définie, provenance conservée, capacité du collecteur testée) évite la majorité des incidents de données.

Une bonne pratique consiste à traiter le pipeline de télémétrie comme un service à part entière. On surveille son débit d'ingestion, son taux de rejet, sa latence de bout en bout, la fraîcheur des derniers points et la saturation de ses collecteurs. Un pipeline en surcharge peut perdre précisément les signaux de l'incident en cours ; prévoyez de la marge, des files bornées et une alerte sur la télémétrie manquante. Documentez aussi les transformations appliquées (masquage, filtrage, échantillonnage) pour qu'un chiffre affiché puisse être relié à sa source.

| Contrôle | Question posée | Signal d'alerte |
|---|---|---|
| Fraîcheur | Quand le dernier point est-il arrivé ? | Retard supérieur à deux pas de collecte |
| Volume | Reçoit-on le débit attendu par service ? | Chute soudaine ou absence de logs |
| Rejets | Combien d'événements sont écartés et pourquoi ? | Taux de rejet anormal ou silencieux |
| Cardinalité | Combien de valeurs uniques par label ? | Croissance rapide d'un label |
| Sensibilité | Des secrets ou des PII partent-ils ? | Détection DLP ou audit de schéma |

Testez le pipeline avec des données dégradées : horodatage en heure locale, doublon, valeur manquante, route non normalisée, pic de volume. Un système qui ne sait pas expliquer ce qu'il a rejeté ou corrigé n'est pas observable ; il donne seulement l'illusion de la visibilité.

## 5. L'application

**Objectifs du chapitre**

- Concevoir une télémétrie exploitable par l'IA : métriques, logs, traces et événements de changement.
- Comprendre OpenTelemetry, le rôle du collecteur, l'échantillonnage, la cardinalité et le coût de stockage.
- Définir et contrôler la qualité des données : fraîcheur, complétude, doublons, horloges, schéma, cohérence de labels.
- Intégrer la confidentialité et la rétention dès la conception (minimisation, PII, isolation multi-tenant, chiffrement).
- Construire un jeu de données reproductible pour l'AIOps et distinguer télémétrie et vérité terrain.

**Mise en pratique guidée**

- **2.4 TP 1 : Pipeline de télémétrie reproductible et contrôle qualité** — générer un jeu de télémétrie synthétique réaliste, détecter les défauts et calculer un indicateur fiable.

## 6. La vérification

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
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Concevoir une télémétrie exploitable par l'IA : métriques, logs, traces et événements de changement.
> - Comprendre OpenTelemetry, le rôle du collecteur, l'échantillonnage, la cardinalité et le coût de stockage.
> - Définir et contrôler la qualité des données : fraîcheur, complétude, doublons, horloges, schéma, cohérence de labels.
> - Intégrer la confidentialité et la rétention dès la conception (minimisation, PII, isolation multi-tenant, chiffrement).
> - Construire un jeu de données reproductible pour l'AIOps et distinguer télémétrie et vérité terrain.

**Durée** : 3 h 30 · **Prérequis** : module 1, Linux et HTTP/JSON · **TP associé** : TP 1.

## 2.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : module 1, savoir lire du JSON et un fichier YAML, comprendre HTTP (en-têtes, codes) et une série temporelle simple.

| Terme | Définition | Piège associé |
|---|---|---|
| **Métrique** | Valeur numérique horodatée, souvent agrégée | Perd le contexte individuel ; type et unité doivent être corrects |
| **Log** | Événement horodaté avec un message et des champs | Volume et PII ; un texte libre est peu interrogeable |
| **Trace / span** | Arbre d'opérations d'une même requête ; un span = une opération | Échantillonnage et horloges faussent la reconstruction |
| **Événement de changement** | Déploiement, configuration, certificat, incident déclaré | Sans lui, on corrèle des symptômes sans cause candidate |
| **Label / attribut** | Dimension clé-valeur (service, route, statut, région) | Valeur unique par requête = explosion de cardinalité |
| **Cardinalité** | Nombre de combinaisons de labels, donc de séries | Se multiplie par les dimensions, pas seulement par les lignes |
| **OTel** | OpenTelemetry : SDK, protocole OTLP et collecteur standard | Standardise la collecte, pas la qualité des données |
| **Collecteur** | Composant `receivers` → `processors` → `exporters` | Peut devenir un point de perte unique s'il sature |
| **Échantillonnage tête / queue** | Décision au début de la trace / après avoir vu la trace complète | Tête aveugle aux erreurs rares ; queue coûte un buffer |
| **Exemplar** | Lien d'un bucket de métrique vers un `trace_id` | Permet de retrouver une trace sans mettre `trace_id` en label |
| **Temps événement / ingestion** | Heure de production / heure de réception | Un écart révèle file, exportateur ou horloge décalée |
| **Watermark** | Seuil après lequel une fenêtre temporelle est jugée complète | Les événements tardifs doivent être comptés ou rejetés explicitement |
| **Déduplication** | Suppression des doublons via une clé stable | Une clé trop grossière fusionne des événements légitimes |
| **Provenance** | Traçabilité source → transformations → stockage | Indispensable pour distinguer panne système et changement de pipeline |
| **PII / rétention** | Données personnelles / durée de conservation | Se conçoivent dès la collecte, pas après l'incident |

La **cardinalité** (`service × route × statut × région`) se calcule comme un produit ; ajouter un label `user_id` à 1 000 valeurs multiplie le nombre de séries par 1 000.

L'observabilité repose sur des **signaux** : métriques (séries temporelles), logs (événements), traces (parcours distribués) et parfois profils ou événements métier. Une métrique est peu coûteuse à agréger mais perd le détail ; un log garde le contexte mais coûte cher en stockage et en indexation ; une trace relie les étapes d'une requête mais doit être échantillonnée. La qualité et la cohérence de ces signaux comptent plus que leur volume : un mauvais horodatage, un schéma instable ou une étiquette incohérente rendent les analyses fausses.

La **cardinalité** est le nombre de combinaisons d'étiquettes d'une métrique. Mettre `user_id`, `trace_id` ou un chemin d'URL non normalisé dans une métrique peut créer des millions de séries et faire exploser la mémoire et le coût. Il faut choisir des dimensions agrégées (service, endpoint, code, région), stocker le détail dans les logs ou traces, et normaliser les valeurs. Les **labels** d'une trace ou d'un log doivent suivre des conventions (OpenTelemetry, noms de services, environnements) pour permettre la corrélation.

Un pipeline de télémétrie comporte des producteurs, des collecteurs, de l'échantillonnage, du filtrage, du routage et une rétention. La **confidentialité** et la gouvernance des données s'appliquent dès la collecte : ne pas ingérer de secrets, minimiser les données personnelles, limiter la durée de vie, contrôler les accès et documenter les usages. Le module montre comment concevoir un pipeline reproductible et contrôler sa qualité avant de construire des alertes ou des modèles par-dessus.

```text
 Applications / hôtes / équipements
   │ SDK OTel, exporters, fichiers, agents
   ▼
 Collecteurs OTel (agent par nœud, puis passerelle)
   │  receivers ─► processors ─► exporters
   │  mémoire limitée, batch, masquage PII, échantillonnage, routage
   ├──────────────► métriques (Prometheus/Mimir, TSDB)
   ├──────────────► traces (Tempo/Jaeger, stockage objet)
   └──────────────► logs (Loki/Elastic, index + chunks)
                     │
                     ▼
              Requêtes, dashboards, alertes, modèles AIOps
   ▲
   └── événements de changement (déploiements, configs, incidents)

Points de contrôle à chaque flèche : format, horloge UTC, unités, cardinalité,
latence d'ingestion, rejets, doublons, données sensibles, rétention.
```

La qualité d'un diagnostic dépend moins du volume que de la cohérence de ce flux : un signal sans provenance ou avec une horloge fausse contamine tout ce qui le consomme.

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

**Lecture pas à pas de la configuration** (lisez-la comme un pipeline, pas comme une liste de clés) :

- `receivers.otlp` ouvre deux portes d'entrée, gRPC et HTTP, pour les applications instrumentées avec OTel. Sans receiver, aucune donnée n'entre.
- `processors.memory_limiter` vérifie toutes les secondes l'usage mémoire et plafonne à 512 Mio : il protège le collecteur avant qu'il ne soit tué par l'OOM. Il doit rester placé avant les processeurs coûteux.
- `batch: {}` regroupe les données en lots pour réduire le nombre d'appels réseau et améliorer le débit ; le regrouper après `memory_limiter` évite de remplir la mémoire avant de la contrôler.
- `attributes/drop_pii` supprime deux attributs sensibles (`user.email`, en-tête `Authorization`). C'est une défense en profondeur : un champ libre, une URL ou un autre nom d'attribut peut encore contenir un secret.
- `exporters.otlphttp/metrics` et `otlphttp/traces` envoient chaque type de signal à un backend distinct. Si l'un tombe, le pipeline correspondant peut perdre ou mettre en file des données selon la configuration de file.
- `service.pipelines.metrics` relie `otlp` → `memory_limiter`, `batch` → `exporters.metrics` ; le pipeline `traces` ajoute le masquage PII. **Piège** : un receiver ou un exporter déclaré mais absent de `service.pipelines` ne reçoit/envoie rien ; inversement, ajouter `attributes/drop_pii` au pipeline `metrics` ne le ferait pas s'exécuter si le processeur n'accepte pas ce type. Vérifiez la validation de configuration et les métriques internes du collecteur.
- **Résultat attendu** : les métriques arrivent au backend métriques sans les attributs supprimés ; les traces arrivent à Tempo/Jaeger avec les attributs sensibles retirés. Le YAML ne prouve pas que le masquage est complet : il faut un test avec de faux secrets dans les logs et traces.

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

**Exemple chiffré** : une métrique `http_requests_total` avec 10 services, 20 routes, 5 classes de statut et 30 régions produit `10 × 20 × 5 × 30 = 30 000` séries. Ajouter un label `user_id` avec 5 000 utilisateurs porterait le total à 150 millions de séries : le serveur meurt bien avant. **Analogie** : le label est une clé d'index ; mettre un identifiant unique dans une clé d'index revient à créer un dossier par courrier au lieu d'un dossier par service. **Erreur fréquente** : normaliser la route (`/users/:id`) mais laisser un identifiant dans une query string ou un nom de pod recréé à chaque déploiement. **Lien diagnostic** : si la mémoire Prometheus croît sans hausse de trafic, cherchez d'abord un label qui a gagné des valeurs uniques récentes.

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

## 2.4 TP 1 : Pipeline de télémétrie reproductible et contrôle qualité

**Objectif** : générer un jeu de télémétrie synthétique réaliste, détecter les défauts et calculer un indicateur fiable.

1. Écrivez `/tmp/telemetry_lab.py` avec le code ci-dessous. Il crée 30 points de métrique (5 min d'intervalle) avec un trou, un doublon, une valeur nulle, un désordre temporel et un label à forte cardinalité.
2. Exécutez-le et lisez le rapport : nombre de lignes, doublons, trous, valeurs invalides, cardinalité des labels, champs ressemblant à des données personnelles.
3. Ajoutez un contrôle de cohérence d'unité (latence en ms < 60 000) et un contrôle de fraîcheur (`now - max(timestamp) < 15 min` paramétrable).
4. Calculez le p95 de la latence sur les points valides et comparez avec/sans déduplication et avec/sans suppression du trou. Expliquez l'impact d'un `NaN` ou d'un doublon sur un z-score (module 3).

**Ce que chaque étape cherche à démontrer** : l'étape 1 force à voir qu'une télémétrie réaliste contient déjà des défauts ; l'étape 2 apprend à lire un rapport de qualité plutôt qu'une valeur unique ; l'étape 3 ajoute les contrôles de plausibilité (unité, fraîcheur) qui manquent presque toujours dans les scripts de démonstration ; l'étape 4 mesure la sensibilité du p95 et du futur z-score au nettoyage. Un pipeline qui ne sait pas expliquer ses rejets ou ses doublons n'est pas observable.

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

**Lecture pas à pas du jeu de données et des scripts** :

1. **Génération** : la boucle parcourt 30 index. À `i=12`, aucune ligne n'est écrite : c'est un trou de collecte. À `i=17`, l'horodatage recule de 7 minutes, produisant un point désordonné. À `i=20`, la valeur est `None`. À `i=24`, la valeur vaut environ 400 ms au lieu de 120–152 ms : c'est un pic injecté. À `i=5`, la ligne est ajoutée deux fois pour simuler une livraison « au moins une fois ».
2. **Déduplication** : la clé `(timestamp, service, metric)` identifie la ligne dupliquée. Les doublons ne sont pas supprimés de `rows`, seulement comptés ; le script de contrôle les exclut donc encore du calcul. En production, il faut décider explicitement la stratégie (dédupliquer avant agrégation, ou compter deux fois un événement légitime).
3. **Validation** : `valid` retire la valeur nulle, les conversions impossibles et les valeurs hors bornes `[0, 60 000]` ms. Retirer une ligne ne supprime pas le trou temporel ; cela crée même un trou supplémentaire autour de `i=20`.
4. **Trous** : les timestamps valides sont triés avant comparaison. On observe trois écarts > 6 min : celui du `i=12` manquant (55 → 65 min), celui autour du `i=17` décalé (le point passe à 78 min et laisse un écart de 10 min entre 80 et 90 min), et celui du `i=20` exclu (95 → 105 min). Le point décalé est aussi une « déséquence » dans l'ordre du fichier.
5. **Cardinalité et PII** : `cardinality["user_id"]` contient 28 valeurs uniques sur 29 lignes valides (le doublon `u005` et la ligne exclue `u020` réduisent le compte). La détection PII se limite ici à une liste de noms de clés : un email glissé dans `route` ne serait pas vu.
6. **p95** : la liste triée compte 29 valeurs ; l'indice `int(0,95 × 28) = 26`, soit `152,0`. Avec le doublon ou sans filtrage, la position de l'indice change et le p95 peut varier. **Pièges** : un p95 sur 29 points est très instable ; les trous et le point décalé doivent être traités avant toute corrélation temporelle ; un `NaN` dans un z-score contamine toute la série ou fait échouer silencieusement le calcul.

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
<!-- DETAIL:FIN -->
