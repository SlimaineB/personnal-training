# Module 5 : Logs, traces et profiling

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir**
> Les logs structurés portent le contexte, les traces relient les opérations, les profils montrent où le code consomme son temps et les événements expliquent les changements. La valeur naît de leurs liens (`trace_id`, `span_id`, exemplars) et d'une discipline de rétention : assez de détail pour diagnostiquer, pas tout conserver pour toujours.

## 3. La construction mentale

![Carte du chapitre : Module 5 : Logs, traces et profiling](assets/parcours/05-logs-traces-profiling.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **5.1 Logs structurés : fidélité, coût et rétention**
- **5.2 Traces, spans et propagation du contexte**
- **5.3 Profilage continu, événements et corrélation**
- **5.4 Méthode d'enquête et pièges de la corrélation**

## 4. Le mécanisme réel

### 5.1 Logs structurés : fidélité, coût et rétention

Les métriques sont agrégées et peu coûteuses, mais elles ne disent ni pourquoi une requête est lente ni quelle instance a échoué. Les **logs** racontent des événements discrets avec un contexte riche ; leur volume et leur indexation coûtent cher. Un **log structuré** encode chaque événement en champs stables (par exemple en JSON) : horodatage UTC, niveau normalisé (`info`, `warn`, `error`), service, version, identifiant de trace, identifiant de span, message, champs métier. Cette structure permet la recherche, l'agrégation et la corrélation. Un log multi-lignes non structuré oblige à des expressions coûteuses au moment de la requête et complique l'analyse pendant un incident.

Le dimensionnement se calcule à partir du débit et de la taille moyenne. Un service à 500 requêtes par seconde qui écrit une ligne de 400 octets par requête produit 200 Ko par seconde, soit environ 17,3 Go par jour avant compression. Avec un facteur de compression de 4 sur du texte structuré et redondant, cela fait environ 4,3 Go par jour, soit 60 Go sur quatorze jours. Diviser la verbosité par deux ou échantillonner les logs de debug réduit la facture proportionnellement. Attention au coût caché du parsing et de l'indexation : un champ extrait dynamiquement à chaque requête consomme du processeur à chaque recherche ; un index trop large ralentit l'ingestion et multiplie l'espace disque.

Le modèle de données des systèmes de logs (Loki, Elasticsearch, etc.) influence la cardinalité. Dans Loki, un **flux** est un ensemble de lignes partageant les mêmes labels ; un label à forte cardinalité comme `trace_id`, `user_id` ou une URL complète crée un flux par valeur et fait exploser l'index. Les identifiants doivent vivre dans le **corps** du log ou dans des métadonnées structurées, pas dans les labels de flux. La **rétention** et le cycle de vie (ILM pour Elasticsearch) distinguent le stockage chaud, tiède et froid ; les logs opérationnels peuvent être conservés quatorze à trente jours, tandis que les logs d'audit exigent une durée conforme, une intégrité et un accès restreint. Séparez ces deux familles dès la conception : un journal d'audit noyé dans les logs applicatifs ne prouve rien.

La **redaction** des données sensibles se fait à la source. Un filtre par expression régulière sur le message brut donne un faux sentiment de sécurité : il rate le JSON `"password": "..."`, les valeurs encodées en URL ou en base64, les en-têtes `Authorization`, les cookies, les jetons en paramètre de requête et les requêtes SQL complètes. La bonne approche est structurelle : ne journalisez pas les corps sensibles, utilisez une liste blanche de champs autorisés, masquez ou hachez les identifiants, tronquez les chaînes longues et appliquez la redaction dans le SDK, le collecteur et le backend. Testez avec de faux secrets canaris en intégration et vérifiez qu'ils n'apparaissent ni dans le stockage ni dans les tableaux de bord.

Les **événements** (déploiements, changements de configuration, expirations de certificat, bascules de trafic) complètent les logs. Horodatés dans le même référentiel temporel que les métriques et les traces, ils transforment une courbe en chronologie d'incident. Les logs d'audit (qui a fait quoi, quand, sur quelle ressource) servent à la sécurité et à la conformité : ils ont leur propre pipeline, leur rétention et leurs contrôles d'accès.

### 5.2 Traces, spans et propagation du contexte

Une **trace** est un arbre de **spans**. Chaque span décrit une opération : nom, service, début, durée, statut, attributs (méthode HTTP, code de statut, requête bases de données expurgée) et événements. Un span enfant représente un appel ou un traitement déclenché par le parent ; le **span racine** couvre la requête entière. Le **contexte de trace** se propage via les en-têtes W3C `traceparent` et `tracestate`, qui transportent le `trace_id`, le `span_id` et le parent. L'instrumentation automatique d'OpenTelemetry couvre de nombreux frameworks HTTP, gRPC, SQL et clients de files, mais elle doit être complétée par des attributs métier et une propagation correcte à travers les proxys, les files et les frontières asynchrones.

Le **chemin critique** est la chaîne de spans qui détermine la durée totale. Un service peut passer 20 millisecondes dans son code et 1 800 millisecondes à attendre un appel aval : la trace le montre immédiatement. Considérez une trace `T-7842` d'une commande : le frontend dure 1 900 ms, l'authentification 120 ms, l'API commandes 1 720 ms, l'autorisation de paiement 1 600 ms avec deux tentatives de 300 ms et 900 ms, et l'insertion en base 60 ms. Le span racine peut afficher un statut OK alors qu'un enfant est en erreur : lisez toujours le statut des enfants le long du chemin critique. Repérez les appels séquentiels qui pourraient être parallélisés, les boucles N+1, les retries et les attentes de verrou. La durée propre d'un span se calcule en retranchant le temps des enfants exécutés dans sa fenêtre, sans compter deux fois des enfants qui se chevauchent.

L'**échantillonnage** réduit le volume. L'échantillonnage en **tête** décide au début de la trace, par exemple 1 à 10 %, et peut rater des erreurs rares. L'échantillonnage en **queue** attend d'avoir vu la trace complète pour décider : il permet de conserver toutes les erreurs et toutes les requêtes lentes, au prix d'un tampon et d'une architecture qui voit tous les spans d'une même trace. La combinaison recommandée est un taux de base faible en tête, puis une politique en queue qui garde les erreurs, les durées élevées et un échantillon de requêtes normales. La décision doit être cohérente par trace, pas par span, sinon les arbres reconstitués sont incomplets. Les métriques restent la source de vérité des taux et des SLO ; les traces servent au diagnostic.

Le volume se chiffre. Vingt spans de 500 octets pèsent 10 Ko par trace, soit 10 Go par jour pour un million de requêtes à 100 %, et 500 Mo à 5 %. L'échantillonnage en queue exige de conserver la trace pendant la fenêtre de décision : à 5 000 traces par seconde pendant trente secondes, cela représente environ 1,5 Go de tampon par passerelle, avant le surcoût du runtime. Prévoyez la mémoire et une architecture de routage par `trace_id` si vous répartissez la charge sur plusieurs réplicas. Synchronisez les horloges par NTP : des spans avec des horodatages incohérents produisent un chemin critique faux.

L'**exemplar** relie un bucket d'histogramme à une trace échantillonnée : quand un p95 dépasse le seuil, on ouvre directement une trace représentative. Le `trace_id` dans les logs permet de passer d'un span à ses lignes et inversement. Ces liens doivent être testés en recette : un identifiant présent mais tronqué, reformaté ou non indexé ne permet pas la jointure. Documentez où trouver quoi et vérifiez la corrélation de bout en bout, pas seulement l'instrumentation isolée de chaque service.

### 5.3 Profilage continu, événements et corrélation

Le **profilage continu** échantillonne périodiquement la pile d'appels d'un processus pour produire des **flame graphs** et des profils agrégés : temps CPU, temps réel, allocations mémoire, contention de verrous, entrées-sorties. Il répond à la question « où le code passe-t-il son temps ? » que les métriques et les traces ne résolvent pas complètement. Un profileur statistique prélève la pile à intervalle régulier, par exemple 99 Hz ; chaque échantillon attribue le temps aux fonctions présentes dans la pile, ce qui donne une estimation proportionnelle avec un surcoût typiquement de 1 à 2 % selon la fréquence et l'agent.

Un flame graph se lit de bas en haut. La largeur d'une barre représente la proportion du temps ou des allocations, pas une durée absolue ; l'axe horizontal est fusionné et généralement trié par ordre alphabétique, pas chronologique. Une barre large en bas indique une fonction fréquemment exécutée ; une pile profonde indique une chaîne d'appels. Comparez les profils avant et après un déploiement : un profil différentiel met en évidence les fonctions qui gagnent ou perdent des échantillons. Sans symboles (binaire strippé, code généré à la volée, JIT), le profil reste difficile à exploiter : conservez les symboles ou l'accès aux sources. Les profils doivent aussi être corrélés aux traces et aux métriques pour relier une régression CPU à un déploiement ou à une route précise.

La **corrélation** est le cœur de l'observabilité. Un log structuré contient un `trace_id` ; un span contient des attributs et des événements d'erreur ; une métrique d'histogramme porte un exemplar ; un profil est lié à un span par le contexte. Les **événements** de déploiement et de changement donnent la dimension temporelle. Sans ces liens, chaque signal reste une énigme séparée et l'enquête prend des heures. La corrélation se prépare avant l'incident : choisir les identifiants, propager le contexte dans les appels, normaliser les noms de services et les niveaux de log, documenter les sources et tester les jointures.

L'enquête type part du symptôme, descend dans la trace, ouvre les logs du span en cause puis le profil si nécessaire. Par exemple, un p99 qui passe de 300 ms à 2 secondes : l'exemplar ouvre une trace où `payments/authorize` dure 1 600 ms, les logs montrent un timeout vers un service tiers, et le profil révèle la saturation d'un pool de connexions. Chaque étape réduit l'hypothèse ; l'objectif est de rendre cette chaîne possible avec un volume maîtrisé.

> **Piège : tracer tout ou échantillonner les erreurs.** Tracer 100 % des requêtes coûte cher et sature le stockage ; échantillonner uniquement en tête élimine justement les traces des erreurs rares. Combinez un taux de base faible avec un échantillonnage en queue pour les erreurs et les lenteurs. Vérifiez aussi que le `trace_id` des logs retrouve bien la trace correspondante.

### 5.4 Méthode d'enquête et pièges de la corrélation

La méthode d'enquête se résume en quatre questions. Que dit le symptôme utilisateur (latence, erreur, parcours cassé) ? Quelle trace illustre une requête représentative ? Quels logs du span en cause expliquent l'échec ? Quel profil ou quelle ressource montre la cause interne ? Les métriques détectent, les traces localisent, les logs expliquent, les profils optimisent. Cette division du travail évite de chercher dans les logs ce que la trace montre en deux clics, ou de demander à une métrique agrégée de raconter une histoire qu'elle ne peut pas contenir.

Les pièges techniques sont nombreux. Des horloges désynchronisées entre nœuds faussent les durées et l'ordre des événements : synchronisez par NTP et préférez les durées mesurées localement. Un span sans parent dans l'arbre signale une propagation manquante ou un échantillonnage partiel. Un `trace_id` présent dans les logs mais absent des traces vient souvent d'un échantillonnage en tête ou d'un réassemblage incohérent. Une trace avec des attributs manquants (ni code HTTP, ni erreur) est souvent un span non instrumenté. Enfin, une trace peut sembler lente alors que le temps est passé dans un appel tiers non instrumenté : ajoutez des spans aux frontières critiques ou instrumentez le client.

Les pièges de rétention et de coût comptent autant. Conserver tous les logs de debug et toutes les traces pendant un an est rarement soutenable ; ne garder que des moyennes agrégées rend le diagnostic impossible. La bonne combinaison est une rétention courte pour le détail, longue pour les agrégats et les événements, un échantillonnage qui préserve les erreurs et les requêtes lentes, et une redaction à la source.

Le TP du module illustre l'analyse d'une trace de commande. On reconstruit l'arbre à partir d'une liste plate de spans, on identifie le chemin critique, on compte les erreurs et on relie une ligne de log à un span par `trace_id` et `span_id`. L'exercice met en évidence que le span racine peut être OK alors que trois spans enfants sont en erreur, et que la latence vient de l'autorisation de paiement et de son retry. La leçon pratique : toujours vérifier la cohérence des statuts le long du chemin critique et ne pas se fier au seul résultat racine.

## 5. L'application

**Objectifs du chapitre**

- Concevoir des logs structurés, corrélables et économiquement maîtrisés.
- Comprendre le modèle de spans, le contexte distribué et les stratégies d'échantillonnage.
- Lire une trace, identifier le chemin critique et corréler logs, métriques et traces.
- Utiliser le profilage continu pour expliquer les coûts CPU, mémoire et verrous.
- Réaliser le TP 5 : analyser une trace distribuée et corréler des logs à un incident.

**Mise en pratique guidée**

- **5.4 TP 5 : Analyser une trace et corréler des logs** — reconstruire un arbre de spans, identifier le chemin critique, localiser l'erreur et relier une ligne de log à un span.

## 6. La vérification

1. Pourquoi les `trace_id` ne doivent-ils pas être des labels Loki ?
2. Quelle différence entre échantillonnage en tête et en queue ?
3. Comment lit-on un flame graph, et que représente la largeur d'une barre ?
4. Quels champs minimaux rendre obligatoires dans un log structuré ?
5. Pourquoi les métriques restent-elles la source de vérité des SLO même avec les traces ?

> **À retenir**
> Les logs, traces et profils sont complémentaires : **les métriques détectent, les traces localisent, les logs expliquent, les profils optimisent**. Leur valeur vient de leurs liens (`trace_id`, `span_id`, exemplaires, événements) et de la discipline de rétention qui les rend abordables.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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

La corrélation se prépare comme un schéma d'identifiants : le serveur génère ou reçoit un `trace_id` à l'entrée, le propage dans chaque appel (en-tête `traceparent`), crée un `span_id` par opération, et journalise ces deux valeurs dans les logs structurés. Les métriques d'histogramme peuvent porter un **exemplaire** contenant un `trace_id` et un `span_id` échantillonnés, ce qui relie un pic de latence à une trace réelle. Cette chaîne n'est fiable que si chaque étage respecte le même format et si l'horloge est synchronisée (NTP) : une trace dont les spans ont des horodatages incohérents produit un chemin critique faux, et un `trace_id` présent dans les logs mais tronqué ou reformaté ne permet plus la jointure. Testez la corrélation de bout en bout en recette, pas seulement l'instrumentation de chaque service isolément.

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 3, savoir lire du JSON et une requête HTTP, comprendre ce qu'est un service et un appel réseau. Aucun backend Loki, Tempo ou Elastic n'est nécessaire : le TP analyse une trace fournie.

| Terme | Définition simple | Pourquoi il compte en exploitation |
|---|---|---|
| **Log structuré** | Ligne JSON ou key=value avec champs stables et horodatage UTC | Permet recherche, agrégation et corrélation fiables |
| **Flux (stream) / label** | Ensemble indexé de lignes partageant les mêmes labels dans Loki | Un label à forte cardinalité crée un flux par identifiant et explose l'index |
| **Index vs corps** | Champs indexés pour trouver vite / texte recherché par filtre | Mettez `trace_id` dans le corps, pas dans un label |
| **Rétention / ILM** | Durée de conservation et cycle de vie des index | Détermine le coût et les obligations légales ou d'audit |
| **Trace** | Arbre de spans d'une même requête | Montre le chemin complet à travers les services |
| **Span** | Une opération avec durée, statut, attributs et événements | Un span sans attribut clé ou en erreur est souvent non instrumenté |
| **Contexte de trace** | `trace_id`, `span_id`, `parent_span_id` propagés en en-têtes W3C | Sans propagation, les spans ne forment pas un arbre |
| **Chemin critique** | Chaîne de spans qui détermine la durée totale | Localise le goulot plus vite qu'une moyenne agrégée |
| **Échantillonnage tête / queue** | Décision au début / après avoir vu la trace complète | Le queue permet de garder toutes les erreurs et traces lentes |
| **Exemplar** | Lien d'un bucket d'histogramme vers une trace échantillonnée | Relie un pic de latence à une trace représentative |
| **Profil / flame graph** | Agrégat d'échantillons de piles d'appels | Montre où le CPU ou la mémoire est réellement consommé |
| **Symboles** | Noms de fonctions associés aux adresses du binaire | Sans symboles, un profil est difficile à exploiter |
| **Événement** | Déploiement, changement, expiration, bascule horodatée | Transforme une courbe en chronologie d'incident |
| **Redaction** | Suppression ou masquage des secrets et données personnelles | À faire dès le SDK, pas seulement dans le backend |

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

Le pipeline de logs transforme des flux en données consultables : un agent (Fluent Bit, Vector, filelog OTel) lit stdout/stderr ou des fichiers, ajoute des métadonnées (namespace, pod, service), parse éventuellement JSON, filtre et redacte, met en tampon, puis expédie vers le backend. Pour Loki, le **flux** (stream) est défini par l'ensemble des labels indexés ; une ligne de log reste dans le corps, compressée dans des chunks, et une requête LogQL choisit d'abord les flux par leurs labels puis filtre les lignes. C'est pour cela qu'un label à forte cardinalité comme `user_id` ou `request_id` explose le nombre de flux et l'index, alors qu'une recherche dans le corps reste possible sans label. Les metadata structurées ou les champs extraits à la requête permettent de filtrer par identifiant sans payer l'indexation.

Le dimensionnement se calcule facilement à partir du débit et de la taille moyenne. Un service à 500 requêtes par seconde qui écrit une ligne de 400 octets par requête produit `500 × 400 = 200 Ko/s`, soit environ 17,3 Go par jour avant compression ; avec un facteur de compression de 4 sur du texte structuré et redondant, cela fait environ 4,3 Go par jour, soit 60 Go sur 14 jours. Diviser la verbosité par deux ou passer les logs de debug en échantillonnage réduit la facture proportionnellement. Attention au coût caché du parsing et de l'indexation : un champ extrait dynamiquement à chaque requête consomme du CPU au moment de la recherche, et un log multi-lignes non structuré oblige à des expressions coûteuses. Préférez un format JSON stable avec des clés courtes et un niveau normalisé, et testez le temps de réponse sur une plage de 24 heures avant de promettre que les logs seront utilisables en incident.

> **En production : hedge fund** : séparez les logs d'audit (qui a consulté une position, modifié un ordre, exporté une donnée) des logs opérationnels. Les premiers exigent intégrité, accès restreint et rétention conforme ; les seconds peuvent être échantillonnés et purgés plus vite. Un identifiant client ou un ordre dans un label Loki coûte cher et expose une donnée sensible dans l'index.

## 5.2 Traces : spans, contexte et échantillonnage

Une **trace** est un arbre de **spans**. Chaque span décrit une opération : nom, service, début, durée, statut, attributs (par exemple `http.method`, `db.statement` expurgé, `http.status_code`) et événements. Un span enfant représente un appel ou un traitement déclenché par le parent ; le **span racine** couvre la requête entière. La propagation du contexte se fait via les en-têtes W3C Trace Context (`traceparent`, `tracestate`), et l'instrumentation automatique d'OpenTelemetry couvre de nombreux frameworks HTTP, gRPC, SQL et clients de files.

Le **chemin critique** d'une trace est la chaîne de spans qui détermine la durée totale. Un service peut passer 20 ms dans son propre code et 1 800 ms en attente d'un appel aval : la trace le montre immédiatement. Cherchez les spans lents, les appels séquentiels qui pourraient être parallélisés, les boucles N+1, les retries et les attentes de verrou. Vérifiez le statut et les événements d'erreur, mais aussi les **attributs manquants** : un span sans code HTTP ni erreur est souvent un span non instrumenté.

```text
trace_id = T-7842
frontend / POST /orders ........ 1 900 ms  [root]
├── auth / POST /verify ............ 120 ms
└── orders-api / create_order .... 1 720 ms  [ERROR]
    ├── payments / authorize ..... 1 600 ms  [ERROR]  ← chemin critique
    │   ├── payments-db / INSERT .... 300 ms
    │   └── payments / retry ........ 900 ms  [ERROR]
    └── orders-db / INSERT ............ 60 ms

Durée propre ≈ durée du span − temps des enfants
Chemin critique = suite d'enfants qui cumule la plus grande durée
```

Un span racine peut afficher un statut OK alors qu'un enfant est en erreur : l'erreur doit remonter ou être agrégée par le code appelant. Lisez toujours le statut des enfants le long du chemin critique, pas seulement le span racine.

L'**échantillonnage** réduit le volume. L'échantillonnage en tête décide au début de la trace (par exemple 1 à 10 %) et peut rater des erreurs rares ; l'échantillonnage en queue décide après avoir vu la trace complète et permet de conserver toutes les traces en erreur ou lentes, au prix d'un buffer. Combinez les deux : un taux de base faible en tête, puis une politique en queue pour les erreurs, les durations élevées et un échantillon de requêtes normales. Ne sacrifiez pas la représentativité des SLO : les métriques restent la source de vérité pour les taux, les traces servent au diagnostic.

Chaque span porte un `trace_id` (souvent 128 bits), un `span_id` (64 bits), un `parent_span_id` et un statut ; la durée propre d'un span se calcule en retranchant les enfants exécutés dans sa fenêtre, sans compter deux fois des enfants qui se chevauchent (parallélisation). Chiffrons l'échantillonnage : 20 spans de 500 octets pèsent 10 Ko par trace, soit 10 Go par jour pour un million de requêtes à 100 % et 500 Mo à 5 %. L'échantillonnage en queue exige de garder la trace complète pendant la fenêtre de décision : à 5 000 traces par seconde pendant 30 s, cela représente 1,5 Go de tampon par passerelle. La décision doit rester cohérente par trace, pas par span, pour que l'arbre reconstitué soit lisible.

L'**exemplar** relie un bucket d'histogramme à une trace : quand un p95 dépasse le seuil, on ouvre directement une trace représentative. OpenTelemetry et Prometheus supportent ce lien. Pour les logs, le `trace_id` permet de passer d'un span à ses lignes, et inversement. Ces liens doivent être testés en recette : un identifiant présent mais non indexé ou non propagé ne sert à rien.

## 5.3 Profiling continu et événements

Le **profilage continu** échantillonne périodiquement la pile d'appels d'un processus pour produire des **flame graphs** et des profils agrégés : CPU, temps réel, allocations mémoire, contention de verrous, I/O. Il répond à la question « où le code passe-t-il son temps ? » que ni les métriques ni les traces ne résolvent parfaitement. Pyroscope, Parca, Polar Signals et les profilers des suites SaaS couvrent plusieurs langages ; l'overhead dépend de la fréquence d'échantillonnage et de l'agent.

Un flame graph se lit de bas en haut : la largeur représente la proportion du temps ou des allocations, pas la durée absolue d'un appel. Une large barre en bas signifie une fonction consommée souvent ; une barre profonde indique une chaîne d'appels. Comparez les profils avant/après un déploiement, corrélez-les avec les traces et les métriques, et conservez-les assez longtemps pour analyser les régressions. Attention aux symboles manquants (binaires strippés, JIT) et aux coûts de stockage des profils.

Un profileur statistique échantillonne la pile d'appels à intervalle régulier (par exemple 99 Hz) : chaque échantillon attribue le temps CPU aux fonctions présentes dans la pile, ce qui donne une estimation proportionnelle avec un overhead typiquement de 1 à 2 % selon la fréquence et l'agent. Sur un flame graph, l'axe horizontal est trié par ordre alphabétique et fusionné, pas chronologique : la largeur exprime une proportion du temps total, et un profil différentiel avant/après déploiement met en évidence les fonctions qui gagnent ou perdent des échantillons. Sans symboles (binaire strippé, code généré à la volée), le profil reste inexploitable au niveau des fonctions ; prévoyez la conservation des symboles ou l'accès aux sources. Pour les événements, horodatez aussi les changements de configuration et les expirations de certificats dans le même référentiel temporel que les traces et les métriques, sinon la corrélation reste manuelle.

Les **événements** complètent le tableau : déploiements, changements de configuration, bascules de trafic, expirations de certificats, migrations. Un flux d'événements horodaté et corrélé aux traces et aux métriques transforme un tableau de bord en chronologie d'incident. Les **logs d'audit** (qui a fait quoi, quand, sur quelle ressource) sont un cas particulier : ils ne servent pas au débogage applicatif mais à la sécurité et à la conformité, avec une rétention et un contrôle d'accès distincts.

## 5.4 TP 5 : Analyser une trace et corréler des logs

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

**Lecture pas à pas du script** : `spans` est une liste plate avec `id`, `parent`, `start`, `dur` et `status` ; `by_parent` reconstruit les enfants et `by_id` permet de retrouver un span par identifiant ; `children_of` trie les enfants par heure de début ; `critical_path` descend récursivement dans l'enfant le plus long, ce qui suppose que la durée d'un parent couvre celle de ses enfants. Le script compte les statuts non OK et relie une ligne de log au span `retry` via `span_id`. Il ne calcule pas les chevauchements ni les enfants parallèles : sur une trace réelle, vérifiez que le chemin critique n'additionne pas des branches concurrentes.

**Travail demandé** :

1. Reconstruisez l'arbre et vérifiez le chemin critique. Pourquoi la durée du span `order` (1 720 ms) est-elle presque égale à celle du span `pay` (1 600 ms) ?
2. Identifiez la cause probable de l'erreur et les deux spans qui montrent une séquence de retry.
3. Proposez une requête de recherche de logs dans Loki et une requête dans Elasticsearch pour retrouver toutes les lignes de cette trace. Quels champs doivent exister dans les logs ?
4. Ajoutez un exemplaire de trace sur un histogramme Prometheus : quel est l'intérêt et quelle est la limite de cette approche ?
5. Rédigez une politique d'échantillonnage : 100 % des erreurs et des requêtes > 2 s, 5 % des requêtes normales, rétention 14 jours pour les traces et 30 jours pour les logs d'erreur.

**Résultat attendu** : `trace_duree=1900ms spans=7 erreurs=3`, `chemin_critique=frontend/POST /orders -> orders-api/create_order -> payments/POST /authorize -> payments/POST /authorize retry`, `span_le_plus_lent=create_order (1720ms)`, `log_correle=T-7842:retry sur payments`. Les trois spans en erreur sont `create_order`, `POST /authorize` et son retry. Le diagnostic est beaucoup plus rapide qu'avec des moyennes agrégées : `create_order` (1 720 ms) englobe l'autorisation de paiement (1 600 ms) puis son retry, qui dominent la latence et portent l'erreur.

> **Erreur de débutant** : tracer tous les spans sans échantillonner, ou échantillonner en tête et perdre précisément les traces en erreur. Combinez un taux de base faible avec un échantillonnage en queue qui conserve les erreurs, les requêtes lentes et un échantillon normal ; testez qu'un `trace_id` de log retrouve bien une trace.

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
<!-- DETAIL:FIN -->
