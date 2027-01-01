# Module 5 : Observabilité réseau

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Le cinquième module transforme les commandes de diagnostic en méthode. Le réseau est transversal : la même panne peut apparaître comme une latence applicative, un `502` du proxy, un timeout TCP ou une erreur DNS. Observer consiste à choisir le bon signal, au bon endroit, avec les mêmes étiquettes et la même horloge.

## 2. L'intuition

> **À retenir** : Métriques, traces et logs ont chacun un angle mort : corrélez-les par labels et par horodatage avec NTP. Lisez les compteurs avec `rate()`, les jauges directement et les histogrammes en quantiles ; une moyenne cache les queues. Maîtrisez la cardinalité et l'échantillonnage : les traces en erreur valent plus que le volume. Les flow logs montrent les verdicts, l'audit montre les intentions et les modifications, l'application montre l'impact. Enfin, un diagnostic est une méthode : symptôme, hypothèse, preuve la moins coûteuse, une modification à la fois, puis postmortem et test de non-régression.

## 3. La construction mentale

![Carte du chapitre : Module 5 : Observabilité réseau](assets/parcours/05-observabilite.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **Trois signaux, trois angles morts**
- **Prometheus et PromQL pour le réseau**
- **Tracing de bout en bout**
- **Logs, flow logs et audit**
- **Méthode d'incident et postmortem**

## 4. Le mécanisme réel

<!-- CONCEPT:ebpf -->

### Trois signaux, trois angles morts

Les **métriques** sont des séries temporelles étiquetées ; elles répondent à « est-ce que ça va, à quelle vitesse, depuis quand ? ». Les **traces** suivent une requête de bout en bout ; elles répondent à « par où passe-t-elle et où attend-elle ? ». Les **logs** racontent un événement horodaté ; ils répondent à « que s'est-il passé exactement ? ». L'analogie du tableau de bord, du journal de bord et de l'itinéraire GPS résume la complémentarité.

Chaque signal a son angle mort. Une métrique agrégée ne dit pas quelle requête a échoué ni quel saut a pris du temps ; une moyenne stable peut cacher 1 % de requêtes à plusieurs secondes. Une trace n'existe que si chaque saut est instrumenté et propage le contexte : un DNS ou un pare-feu n'émet pas de span, et l'échantillonnage peut ne garder que les requêtes rapides. Un log est local à un composant : un refus de politique peut n'apparaître que dans le log du CNI alors que le client ne voit qu'un timeout. La méthode consiste donc à partir du symptôme utilisateur, formuler une hypothèse de couche, puis demander au signal le moins coûteux la preuve qui confirme ou réfute l'hypothèse.

Les priorités de mesure sont concrètes. Pour la **santé**, surveillez la disponibilité des composants CNI, CoreDNS, kube-proxy et Gateway, leurs redémarrages et leurs erreurs. Pour le **trafic**, regardez requêtes par seconde, octets, paquets, connexions établies, taux d'erreur et latence p50, p95 et p99. Pour la **saturation**, surveillez CPU et mémoire des composants réseau, conntrack, files d'attente, drops, épuisement IPAM, maps eBPF et limites de débit. Pour le **DNS**, suivez les requêtes, les `NXDOMAIN`, les `SERVFAIL`, la latence et les cache hits. Pour la **fiabilité**, regardez retransmissions TCP, resets, timeouts et paquets perdus. Enfin, pour la **configuration**, comptez les Endpoints prêts, les Services sans endpoints, les politiques en échec et les certificats proches de l'expiration.

Attention à la **cardinalité**, le nombre de combinaisons uniques d'étiquettes. Une étiquette `pod`, `service`, `node` ou `zone` est utile ; ajouter `client_ip` ou `request_id` peut créer des millions de séries et faire exploser le stockage Prometheus. Une étiquette `pod` devient de plus en plus bruitée après les redéploiements, alors qu'une étiquette `service` ou `app` reste stable. Préférez agréger par Service pour les tableaux de bord et garder le détail par Pod pour l'investigation, avec une rétention plus courte.

### Prometheus et PromQL pour le réseau

Avant d'écrire une requête, vérifiez le type de métrique. Un **compteur** ne fait que croître : lisez-le avec `rate()` ou `increase()`. Une **jauge** monte et descend : lisez-la directement, ou utilisez `delta()` pour sa variation. Un **histogramme** expose des buckets et se lit avec `histogram_quantile()`. Appliquer `rate()` à une jauge donne des résultats absurdes. Une fenêtre `rate()` doit contenir au moins deux échantillons et rester cohérente avec l'intervalle de scrape ; un `rate()` trop court après un scrape manqué produit des trous ou des pics.

Prenons quelques requêtes et ce qu'elles révèlent. `rate(container_network_receive_bytes_total{namespace="app"}[5m])` agrégé par Pod donne les débits ; précisez `interface="eth0"` pour le trafic applicatif. `rate(container_network_receive_packets_dropped_total[5m])` doit être corrélé avec la congestion, la MTU, les retransmissions TCP et les politiques. Pour CoreDNS, un `coredns_dns_responses_total{rcode!="NOERROR"}` qui monte est un signal ; `NXDOMAIN` peut être normal avec les suffixes de recherche, mais `SERVFAIL` et les timeouts ne le sont pas. Un `histogram_quantile(0.99, sum by (le) (rate(coredns_dns_request_duration_seconds_bucket[5m])))` donne la queue de latence, à condition que les buckets couvrent la plage observée.

Les signaux de saturation sont souvent les plus prédictifs. La jauge `node_nf_conntrack_entries` comparée à `node_nf_conntrack_entries_limit` dépasse 0,8 puis 0,9 avant que les insertions n'échouent. Les redémarrages de CoreDNS ou d'un agent CNI expliquent souvent des trous de métriques : cherchez la cause, OOM ou CrashLoop, plutôt que de lisser le signal. Un EndpointSlice sans adresse prête ou un IPAM épuisé annonce une panne avant le premier `ContainerCreating`. Les certificats expirant sous quatorze jours et les Services sans endpoint prêt sont des alertes simples et utiles.

Pour chaque Service critique, appliquez les **golden signals** : latence client en p50, p95 et p99, trafic et sa répartition entre backends, erreurs `5xx`, timeouts, resets, refus DNS, et saturation CPU, mémoire, connexions, files ou GPU. Ajoutez un **SLI** (indicateur mesuré) et un **SLO** (objectif sur une fenêtre), par exemple « 99 % des requêtes HTTP réussissent en moins de 500 ms sur 28 jours ». Un SLO sans fenêtre ni définition du succès est inexploitable ; le budget d'erreur restant aide à prioriser.

### Tracing de bout en bout

Une **trace** est un arbre de **spans** partageant un `trace_id`. Chaque span porte une durée, un parent, un nom d'opération et des attributs : méthode, route, code, pair, Pod, nœud. On lit un arbre en comparant les durées et les heures de début, pas seulement la durée totale. Si le span racine du client dure 2 secondes, celui du Gateway 1,9 seconde et celui du backend 200 millisecondes, le temps est passé dans la file du Gateway, une résolution DNS, une connexion TCP/TLS ou le réseau. Si le span Gateway commence 1,7 seconde après la racine, le trou est entre le client et le Gateway. Si le backend dure 1,8 seconde, le temps est applicatif ou dans un appel aval non instrumenté.

**OpenTelemetry** fournit les API, SDK et le collecteur pour corréler métriques, logs et traces. La **propagation de contexte** transmet l'en-tête W3C `traceparent`, complété éventuellement par `tracestate`, de saut en saut. Un proxy qui supprime cet en-tête casse l'arbre : le composant aval démarre une nouvelle trace. L'en-tête a la forme `00-<trace-id 32 hex>-<parent-span-id 16 hex>-01`. Les horloges doivent être synchronisées par NTP, sinon les sons apparaissent en avance ou en retard et les durées relatives deviennent fausses.

L'**échantillonnage** est un compromis de coût. L'échantillonnage par tête décide au départ, selon un pourcentage, et ne peut pas rattraper une erreur survenue plus tard ; il est simple mais manque souvent les incidents rares. L'échantillonnage par queue bufferise les spans d'une trace dans le collecteur et décide lorsque la trace est complète : il peut conserver toutes les traces en erreur ou lentes et échantillonner le reste. Il coûte de la mémoire et du délai. Pour le diagnostic réseau, la queue est souvent préférable, car les incidents sont rares et les traces intéressantes sont justement lentes ou en erreur.

Un span en erreur doit porter le code et la raison, par exemple `http.status_code` ou `grpc.status_code`, sans exposer de secrets ni de données personnelles. Les attributs utiles sont le namespace, le Pod, le nœud, le service, le pair, l'IP, le port et la taille des messages. Un span manquant laisse un trou que l'on comble avec les métriques du proxy, les logs d'accès et, en dernier recours, une capture ciblée.

### Logs, flow logs et audit

Chaque source de log répond à une famille de symptômes. Les logs applicatifs confirment l'impact et l'heure, mais ne voient pas le réseau avant l'application. Les logs du proxy montrent accès L7, backends, temps de réponse et retries. Ceux du CNI révèlent politiques, drops, erreurs BGP ou IPAM. CoreDNS journalise requêtes et erreurs d'amont ; kubelet et containerd racontent les échecs de sandbox. Le noyau expose OOM, drops et saturation de conntrack.

Le réflexe est de choisir la source selon le symptôme. Un `502` oriente vers le proxy et le backend ; un timeout sans réponse vers le CNI, la politique, conntrack et une capture ; un échec de résolution vers CoreDNS et `/etc/resolv.conf` ; un Pod qui ne démarre pas vers kubelet, containerd et les événements ; une modification suspecte vers l'audit. N'activez les logs détaillés de politique que le temps du diagnostic, filtrés par namespace ou par Pod : le volume peut être énorme et les journaux peuvent exposer des noms internes.

Les **flow logs** comblent le trou entre le paquet et l'application. Cilium Hubble expose source, destination, verdict et politique ; Calico propose des logs de politique et, selon l'édition, des flow logs. Dans une sortie Hubble, lisez d'abord le verdict : `FORWARDED`, `DROPPED` ou `AUDIT`. Un `DROPPED` avec une politique nommée est un refus explicite ; sans politique, il peut venir d'une route, de la MTU, de conntrack ou d'un chargement en cours. Le mode `AUDIT` teste une politique sans bloquer le trafic. Filtrez par namespace, Pod, protocole ou fenêtre, et rappelez-vous que le retour d'une connexion autorisée apparaît séparément.

L'**audit Kubernetes** enregistre les requêtes à l'apiserver avec l'utilisateur, le verbe, la ressource et le statut. Il est indispensable pour savoir qui a modifié un Service, une NetworkPolicy, un Gateway, un Secret TLS ou une annotation Multus. Ses niveaux vont de `Metadata`, qui garde qui, quand, quoi, sans le corps, à `Request` puis `RequestResponse`, qui ajoutent la requête et la réponse. En production, montez le niveau pour les ressources réseau critiques et restez à `Metadata` ailleurs, pour limiter le coût et ne pas exposer de Secrets. L'audit ne voit pas le trafic Pod-à-Pod : il explique une intention ou une modification, pas un paquet perdu.

Enfin, définissez ce qui est conservé, combien de temps et à quel coût ; masquez secrets et données personnelles et indexez par labels utiles.

### Méthode d'incident et postmortem

Un incident réseau se traite avec six questions. **Quoi** : quel symptôme exact, depuis quand, pour qui ? **Où** : quel saut du chemin, DNS, Service, Gateway, politique, CNI, nœud ou application ? **Quand** : corréler avec un déploiement, un changement de politique, un certificat ou une charge. **Quelle ampleur** : un Pod, un nœud, un namespace, un cluster, tous les clusters ? **Quelle couche** : L3/L4, DNS, TLS, identité ou L7 ? **Quelle preuve** : métrique, trace, log, capture ou compteur ?

Prenons un exemple concret. Des utilisateurs reçoivent des `503` depuis 10 h 05, juste après un déploiement de `web`. Les métriques montrent zéro endpoint prêt pour le Service ; les EndpointSlices sont vides ou `ready: false` ; le Gateway journalise « no healthy upstream ». Les Pods `web` sont `Running`, mais leur readiness probe échoue, ou le selector du Service ne correspond plus aux nouveaux labels. Le `503` vient du Gateway sans backend sain, pas du DNS ni de la politique. Une trace aurait montré un span Gateway en erreur sans span backend ; une capture n'aurait rien apporté. Si le déploiement avait changé le port du conteneur, les endpoints auraient été présents mais le `targetPort` aurait été faux, et il aurait fallu tester directement le Pod.

L'arbre de décision simplifié suit la chaîne de résolution. Le nom DNS se résout-il ? Sinon, regardez `resolv.conf`, CoreDNS, le Service `kube-dns`, la politique 53 et l'amont. S'il se résout, l'IP du Pod répond-elle ? Sinon, regardez CNI, route, politique, MTU, nœud et charge. Si oui, le Service répond-il ? Sinon, regardez EndpointSlice, port, kube-proxy ou eBPF et politique. S'il répond, le FQDN du Service répond-il ? Sinon, regardez DNS, endpoints et cache. Si oui, montez au L7 : statut du Gateway et de la route, certificat, backend, timeouts. Chaque branche doit être prouvée par une commande ou une métrique, et le test doit partir d'un Pod représentatif, pas du poste de travail.

Pendant l'incident, stabilisez d'abord si nécessaire, puis comprenez ; conservez les preuves avant de modifier. Ne changez qu'une chose à la fois, vérifiez immédiatement et gardez un retour arrière possible. Notez la chronologie et communiquez. Après l'incident, rédigez un **postmortem** sans blâme : impact, chronologie, cause racine, facteurs contributifs, ce qui a bien fonctionné, actions correctives avec responsables et échéances. Ajoutez un test de non-régression (politique, alerte, test synthétique) car un incident réseau qui se répète révèle souvent un contrôle manquant.

## 5. L'application

**Objectifs du chapitre**

- diagnostiquer avec métriques, traces et logs, puis documenter.

**Mise en pratique guidée**

- **5.6 TP 5 : Incidents réseau et postmortem** — diagnostiquer avec métriques, traces et logs, puis documenter.
  - Étapes : Partie A : Observer · Partie B : Trois pannes · Partie C : Postmortem et alerte · Critères de réussite

## 6. La vérification

1. Pourquoi une moyenne de latence est-elle insuffisante pour un Service réseau ? Quelles métriques préférez-vous ?
2. Que signifie un taux élevé de `NXDOMAIN` vs `SERVFAIL` dans CoreDNS ?
3. Un span client dure 2 s, le span serveur 200 ms, aucun span intermédiaire. Que suspectez-vous et comment confirmer ?
4. Pourquoi l'audit Kubernetes ne suffit-il pas à observer le trafic des Pods ?
5. Quelles métriques et commandes utilisez-vous pour détecter la saturation du suivi de connexions ?
6. Qu'est-ce qu'un échantillonnage de traces par queue et quel avantage apporte-t-il ?
7. Citez trois actions de prévention après un incident réseau.

<details>
<summary>Réponses</summary>

1. Une moyenne masque les queues et les minorités lentes ; utilisez p50/p95/p99, la distribution (histogramme), le taux d'erreur et la saturation, corrélés par Service/Pod/zone.
2. `NXDOMAIN` = nom inexistant (peut être normal avec les search paths ou une faute de nom), `SERVFAIL`/timeouts = échec de résolution (CoreDNS, upstream, politique, surcharge), à investiguer.
3. Le temps est passé entre le client et le serveur ou dans un intermédiaire non instrumenté (proxy, DNS, LB, réseau, file). Confirmez avec des métriques proxy/LB, des captures réseau et le tracing du saut manquant.
4. L'audit enregistre les appels à l'apiserver (création/modification d'objets), pas les paquets entre Pods ; il faut les flow logs, métriques, traces et logs d'accès.
5. `node_nf_conntrack_entries`/`limit`, `conntrack -S` (insert_failed, drop), `dmesg` (table full), `sysctl net.netfilter.nf_conntrack_max`, et les métriques de drops/erreurs.
6. L'échantillonnage décide de conserver ou non une trace après l'avoir vue en entier (par exemple dans le collecteur), ce qui permet de garder toutes les traces lentes ou en erreur tout en échantillonnant les traces normales.
7. Par exemple : alerte/test synthétique sur le Service, revue de changement des politiques/certificats, documentation et runbook, formation, postmortem sans blâme, contrôle automatisé (CI) des manifestes réseau.
</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
**Durée** : 4 h · **Objectif** : mesurer la santé réseau, tracer une requête de bout en bout, exploiter les logs et l'audit, et mener un diagnostic structuré.
**Prérequis** : modules 1 à 4, Prometheus/PromQL de base, notions de tracing distribué.

## 5.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> **Ce qu'il faut déjà maîtriser** : modules 1 à 4, Prometheus/PromQL de base (instantané, plage, labels, agrégation), notions de logs structurés et de tracing distribué (trace, span, contexte).
>
> | Terme | Définition précise | Piège / confusion fréquente |
> |---|---|---|
> | **Métrique** | Série temporelle étiquetée : compteur, jauge, histogramme | Une moyenne cache les queues ; une étiquette trop fine explose la cardinalité |
> | **Compteur / jauge / histogramme** | Compteur : croît (à lire avec `rate`/`increase`) ; jauge : monte/descend (à lire direct) ; histogramme : buckets pour les quantiles | Appliquer `rate()` à une jauge, ou lire une moyenne au lieu de p99 |
> | **Cardinalité** | Nombre de combinaisons uniques d'étiquettes | Ajouter `pod`, `client_ip` ou `request_id` à une métrique peut coûter très cher |
> | **Golden signals** | Latence, trafic, erreurs, saturation | Un compteur d'erreurs sans volume de trafic n'est pas interprétable |
> | **SLI / SLO / budget d'erreur** | Indicateur mesuré, objectif sur une fenêtre, marge d'erreur autorisée | Un SLO sans fenêtre ni définition du succès est inexploitable |
> | **Trace / span / trace_id** | Arbre d'opérations parent/enfant partageant un identifiant de trace | Un span manquant laisse un trou que les métriques du proxy doivent combler |
> | **Propagation de contexte** | Transmission des en-têtes W3C `traceparent`/`tracestate` entre composants | Un proxy qui supprime ces en-têtes casse la trace |
> | **Échantillonnage tête / queue** | Tête : décision au départ ; queue : décision après avoir vu la trace complète | L'échantillonnage par tête manque souvent les erreurs rares |
> | **OpenTelemetry (OTel)** | API/SDK et collecteur pour métriques, logs et traces corrélés | Un collecteur saturé perd des données ; vérifiez ses métriques internes |
> | **Audit Kubernetes** | Journal des requêtes API (identité, verbe, ressource, résultat) | Ne voit pas le trafic Pod-à-Pod ni les actions SSH/etcd |
> | **Flow logs** | Résumé des flux réseau (Cilium Hubble, Calico, etc.) avec verdicts | Ne remplace pas une capture de paquets ni les logs applicatifs |
> | **NXDOMAIN / SERVFAIL** | Nom inexistant / échec du serveur DNS | NXDOMAIN peut être normal avec les suffixes de recherche ; SERVFAIL ne l'est pas |
> | **Postmortem** | Analyse sans blâme : impact, chronologie, cause racine, actions | Sans test de non-régression, la même panne revient |
>
> **Analogie de départ** : les métriques sont le tableau de bord (vitesse, carburant, voyants), les logs sont le journal de bord horodaté, les traces sont l'itinéraire GPS d'une requête. Une trace sans métrique ne dit pas combien d'usagers sont touchés ; une métrique sans log ni trace dit qu'il y a un problème sans dire lequel.
>
> **Méthode** : partir du symptôme utilisateur, formuler une hypothèse de couche, choisir le signal le moins coûteux qui la confirme ou la réfute, puis corréler par labels et horodatage (NTP). En cas de doute, une capture ciblée est la preuve ultime, mais elle ne remplace pas les compteurs du datapath.

L'observabilité réseau repose sur trois signaux complémentaires : les **métriques** (compteurs, débits, latences, erreurs), les **logs** (événements, décisions, refus) et les **traces** (chemin d'une requête à travers les composants). Une métrique répond à « combien et à quelle vitesse ? », une trace à « par où est passée cette requête et où a-t-elle attendu ? », un log à « que s'est-il passé à cet instant ? ». Aucun des trois ne suffit seul : un taux d'erreur élevé sans trace donne le symptôme, une trace sans métrique ne dit pas l'ampleur.

Dans Kubernetes, il faut instrumenter des couches différentes : nœuds et CNI, Services et EndpointSlices, CoreDNS, kube-proxy/eBPF, Gateway, applications. Les conventions **OpenTelemetry** (métriques, logs, traces, contexte de propagation) permettent de corréler les signaux, mais le coût et la **cardinalité** explosent vite : une étiquette `pod` ou `user_id` multipliée par des chemins et des codes peut créer des millions de séries. Il faut choisir les dimensions utiles, agréger au bon endroit et échantillonner les traces sans perdre les erreurs.

Le diagnostic doit être une **méthode**, pas une collection de commandes : partir du symptôme, délimiter le périmètre (un Pod, un nœud, un Service, un namespace), vérifier le DNS, les EndpointSlices, les politiques, le datapath, les routes et le MTU, puis corréler avec les changements récents. Les tableaux de bord doivent guider cette enquête (golden signals, saturation, erreurs par Service) plutôt qu'afficher des dizaines de graphes sans hiérarchie. Le module entraîne à formuler une hypothèse, choisir la preuve suivante et conclure sans confondre corrélation et cause.

## 5.1 Les trois signaux, appliqués au réseau

| Signal | Question | Sources typiques |
|---|---|---|
| **Métriques** | Est-ce que ça va, à quelle vitesse, depuis quand ? | kube-state-metrics, cAdvisor, kubelet, CoreDNS, kube-proxy, Calico/Cilium, Envoy/Gateway, nœud (node_exporter), conntrack, eBPF |
| **Traces** | Par où passe la requête et où passe le temps ? | OpenTelemetry, Jaeger/Tempo, Envoy, Istio, Linkerd, instrumentation applicative |
| **Logs** | Que s'est-il passé exactement ? | logs conteneurs, logs CNI/CoreDNS/kube-proxy, journaux d'accès L7, Flow Logs (Cilium Hubble, Calico), audit Kubernetes |

Le réseau est **transversal** : la même panne peut apparaître comme une latence applicative, un 502 du proxy, une erreur DNS ou un timeout TCP. Corréler les signaux avec les **mêmes étiquettes** (namespace, pod, service, node, zone) est la clé.

Chaque signal a un angle mort qu'il faut connaître avant d'interpréter. Les métriques sont agrégées et peu coûteuses, mais elles ne disent pas quelle requête a échoué ni quel saut a pris du temps : un compteur de drops élevé ne prouve pas que le flux utilisateur est touché, et une latence moyenne stable peut cacher 1 % de requêtes à 30 secondes. Les traces montrent le chemin d'une requête, mais seulement si chaque saut est instrumenté et propage le contexte ; un DNS ou un pare-feu n'émet pas de span, et l'échantillonnage peut ne garder que les requêtes rapides. Les logs donnent le détail exact, mais ils sont volumineux, parfois asynchrones et souvent locaux à un composant : un refus de politique réseau peut n'apparaître que dans le log du CNI, tandis que le client ne voit qu'un timeout. La méthode efficace consiste à partir du symptôme utilisateur, à formuler une hypothèse sur la couche, puis à demander au signal le moins coûteux qui peut la confirmer ou la réfuter : d'abord une métrique de santé ou de saturation, ensuite une trace ou un log ciblé, enfin une capture si les trois ne tranchent pas. Corréler par les labels et par l'horodatage (avec NTP) évite de comparer deux entités différentes ou deux fenêtres décalées.

### Ce qu'il faut mesurer en priorité

- **Santé** : disponibilité des composants CNI, CoreDNS, kube-proxy/Gateway ; redémarrages, `Ready`, erreurs de configuration.
- **Trafic** : requêtes/s, octets/s, paquets/s, connexions établies, taux d'erreur, latence p50/p95/p99.
- **Saturation** : CPU/mémoire des composants réseau, conntrack (`nf_conntrack_count`/`max`), files d'attente, drops/overruns, épuisement des IPAM, maps eBPF, limites de débit.
- **DNS** : requêtes/s, réponses NXDOMAIN/SERVFAIL, latence, cache hits, upstream.
- **Fiabilité du chemin** : retransmissions TCP, reset, timeouts, paquets droppés (`/proc/net/softnet_stat`, `ip -s link`, `nstat`).
- **Configuration** : nombre d'Endpoints prêts, Services sans endpoints, politiques en échec, certificats proches de l'expiration.

Le choix des étiquettes est un compromis entre précision et coût. Une métrique par Pod, par Service, par nœud et par zone est utile, mais ajouter une étiquette `client_ip` ou `request_id` fait exploser la cardinalité et le stockage Prometheus ; une étiquette `pod` seule devient inutilisable après quelques redéploiements (les noms changent), tandis qu'une étiquette `service`/`app` reste stable. Préférez agréger au niveau du Service pour les tableaux de bord et garder le détail par Pod pour l'investigation, avec une rétention plus courte. Pour le réseau, les métriques de compteurs (octets, paquets, requêtes) doivent être lues en taux, les jauges (connexions établies, entrées conntrack, endpoints prêts) en niveau, et les histogrammes en quantiles. Une métrique de disponibilité qui ne distingue pas « aucun trafic » de « trafic en erreur » n'est pas exploitable : combinez toujours volume et erreur.

## 5.2 Prometheus et PromQL pour le réseau

### Découvrir les métriques disponibles

```bash
# Ports-forward vers Prometheus ou utilisation de l'API
kubectl -n monitoring get svc
kubectl -n monitoring port-forward svc/prometheus-kube-prometheus-prometheus 9090:9090 &
# Lister des métriques (adapter le nom du Service)
curl -s 'http://127.0.0.1:9090/api/v1/label/__name__/values' | jq -r '.data[]' | grep -Ei 'coredns|kube_proxy|cilium|calico|conntrack|container_network' | head -60
```

Requêtes utiles (les noms exacts dépendent des exporters installés) :

Avant d'écrire une requête, vérifiez le type de métrique et ses labels avec `curl -s 'http://127.0.0.1:9090/api/v1/series?match[]=...'` ou l'autocomplétion de l'UI. Un compteur (`*_total`) ne fait que croître : `rate()` calcule la dérivée par seconde sur la fenêtre et gère les redémarrages du processus, mais il exige au moins deux échantillons et une fenêtre au moins quatre fois supérieure au scrape interval pour être lisse. Une jauge (`*_entries`, `*_available`) se lit directement, et une variation se calcule avec `delta()` ou `deriv()` ; appliquer `rate()` à une jauge donne des résultats absurdes. Un histogramme (`*_bucket`) s'accompagne de `_sum` et `_count` ; `histogram_quantile(0.99, sum by (le) (rate(..._bucket[5m])))` estime le 99e centile, à condition que les buckets soient adaptés à la latence observée. Si le centile tombe systématiquement dans le dernier bucket, augmentez la résolution des buckets ou changez les bornes. Attention aussi aux jointures et aux filtres : `sum by (pod)` agrège tous les conteneurs d'un même Pod, et un label absent d'une série ne s'apparie pas dans une opération entre métriques. Les métriques kubelet/cAdvisor sont des compteurs par interface et peuvent inclure les interfaces virtuelles du Pod (`eth0`, `lo`) ; précisez `interface="eth0"` quand vous voulez le trafic applicatif. Enfin, un `rate()` sur une fenêtre trop courte après un scrape manqué produit des trous ou des pics : utilisez la même fenêtre et la même résolution dans les alertes et les tableaux de bord.

```promql
# Trafic réseau par Pod (cAdvisor via kubelet)
sum by (pod, namespace) (rate(container_network_receive_bytes_total{namespace="app"}[5m]))
sum by (pod, namespace) (rate(container_network_transmit_bytes_total{namespace="app"}[5m]))

# Paquets et drops réseau par interface de Pod
sum by (pod) (rate(container_network_receive_packets_dropped_total{namespace="app"}[5m]))

# Erreurs CoreDNS
sum by (instance) (rate(coredns_dns_responses_total{rcode!="NOERROR"}[5m]))
sum(rate(coredns_dns_requests_total[5m])) by (type, proto)
histogram_quantile(0.99, sum(rate(coredns_dns_request_duration_seconds_bucket[5m])) by (le))

# kube-proxy (selon les métriques exposées)
sum by (instance) (rate(kubeproxy_sync_proxy_rules_duration_seconds_count[5m]))
histogram_quantile(0.99, sum(rate(kubeproxy_sync_proxy_rules_duration_seconds_bucket[5m])) by (le))

# Saturation conntrack (node_exporter)
node_nf_conntrack_entries / node_nf_conntrack_entries_limit > 0.8

# Certificats qui expirent dans moins de 14 jours (selon exportateur)
(certmanager_certificate_expiration_timestamp_seconds - time()) / 86400 < 14

# Services dont le nombre d'endpoints prêts est nul (kube-state-metrics)
kube_endpoint_address_available{namespace!~"kube-system"} == 0

# Redémarrages des composants réseau
sum by (pod) (increase(kube_pod_container_status_restarts_total{namespace="kube-system"}[15m])) > 0
```

### Interpréter correctement

- **`rate()` sur un compteur** : toujours sur une fenêtre assez longue (5m, 10m) pour lisser les scrapes ; un compteur qui redémarre crée des artefacts, utilisez `increase()` avec prudence et les métriques de redémarrage.
- **Latence** : p50/p95/p99 via `histogram_quantile` ; une moyenne cache les queues. Regardez la distribution et l'évolution.
- **Erreurs DNS** : `NXDOMAIN` peut être normal (recherches avec search paths) ; `SERVFAIL` et timeouts sont anormaux. Comparez avec les changements de configuration.
- **Drops** : un taux non nul et croissant est un signal ; corrélez avec CPU, conntrack, tailles de paquets et MTU.
- **Saturation** : les seuils fixes sont trompeurs ; une latence qui monte avant la saturation est plus utile qu'un pourcentage unique.

Prenons une lecture typique : `rate(coredns_dns_responses_total{rcode="SERVFAIL"}[5m])` monte brutalement, `coredns_dns_request_duration_seconds` s'allonge, et `node_nf_conntrack_entries/limit` dépasse 0,9 sur un nœud. Le rapprochement suggère une saturation du suivi de connexions ou de l'amont DNS plutôt qu'un problème de zone cluster, mais il faut confirmer : `conntrack -S` montre `insert_failed` et les drops, `dmesg` peut afficher « table full », et les logs CoreDNS indiquent si `forward` échoue ou si les requêtes expirant viennent d'un client particulier. À l'inverse, un `NXDOMAIN` élevé avec une latence normale et un trafic stable est souvent bénin (search paths, noms inexistants supprimés) et ne doit pas déclencher une alerte sans comparaison avec un changement de configuration ou une augmentation soudaine. Un taux de drops `container_network_receive_packets_dropped_total` non nul sur un Pod peut venir de la congestion, d'une MTU ou d'une politique ; corrélez-le avec les retransmissions TCP (`ss -ti`, `nstat`) et la taille des paquets avant de conclure. Enfin, une métrique de redémarrage (`kube_pod_container_status_restarts_total`) qui augmente sur CoreDNS ou un agent CNI explique souvent des trous de métriques ou des erreurs ponctuelles : cherchez la cause du redémarrage (OOM, CrashLoop, perte de nœud) plutôt que de lisser le signal.

### Golden signals pour un Service

Pour chaque Service critique, surveillez :

1. **Latence** côté client (et côté serveur si possible) en p50/p95/p99.
2. **Trafic** (requêtes/s, octets/s) et sa répartition entre backends.
3. **Erreurs** (5xx, timeouts, resets, DNS, connexions refusées).
4. **Saturation** (CPU, mémoire, connexions, files, GPU pour l'inférence).

Ajoutez la dimension **SLI/SLO** : par exemple « 99 % des requêtes HTTP réussissent en moins de 500 ms sur 28 jours ». Les fenêtres de budget d'erreur guident la priorisation des incidents.

## 5.3 Tracing de bout en bout

Une trace est un arbre de **spans** partageant un `trace_id` : client → DNS → Gateway/Proxy → Service → backend. Chaque span porte une durée, un parent, des attributs (méthode, route, code, peer, pod, nœud). Le tracing distribué permet de répondre à « où passe le temps ? » sans deviner.

Un arbre de spans se lit en regardant les écarts entre parent et enfant, pas seulement la durée totale. Si le span racine du client dure 2 s, que le span du Gateway dure 1,9 s et que le span du backend dure 200 ms, alors l'essentiel du temps est passé avant ou après le backend : dans la file du Gateway, dans une résolution DNS, dans la connexion TCP/TLS ou dans le réseau. Si le span Gateway commence 1,7 s après le span racine, le trou est entre le client et le Gateway (DNS, connexion, proxy intermédiaire). Si le span backend dure 1,8 s et que le client 2 s, le temps est applicatif ou dans un appel aval non instrumenté. Les spans doivent être ordonnés par heure de début avec des horloges synchronisées : un décalage NTP de quelques centaines de millisecondes crée des « temps négatifs » ou des chevauchements impossibles. Un ou plusieurs sauts manquants laissent un trou que l'on comble avec les métriques du proxy, les logs d'accès et une capture ciblée. Enfin, un span en erreur doit porter le code et la raison (`error`, `http.status_code`, `grpc.status_code`) : sans attribut d'erreur, la trace est lente mais ne dit pas pourquoi.

### OpenTelemetry en bref

- **Instrumentation** : SDK dans l'application (auto ou manuelle) ou collecteur/sidecar pour les protocoles non instrumentés.
- **Propagation** : en-têtes W3C `traceparent`/`tracestate` (ou B3 selon l'écosystème). Un proxy doit propager les en-têtes, pas les effacer.
- **Collecte** : OTel Collector (récepteurs, processeurs, exporteurs) ou agent du maillage ; échantillonnage (head-based, tail-based).
- **Stockage** : Jaeger, Tempo, backend propriétaire ; corrélation avec les logs via `trace_id`.

Le collecteur est l'endroit où l'on décide du coût et de la valeur. Un échantillonnage par tête décide au départ, à partir d'un tirage ou d'un pourcentage, et ne peut pas rattraper une erreur survenue plus tard ; il est simple, peu coûteux, mais peut manquer précisément les traces intéressantes. Un échantillonnage par queue bufferise les spans d'une trace dans le collecteur et décide quand la trace est complète : il peut conserver toutes les traces en erreur ou au-delà d'un seuil de latence et échantillonner le reste. Le compromis est la mémoire du collecteur et le délai de décision ; il faut dimensionner et prévoir la perte si le collecteur est saturé. Pour le diagnostic réseau, un échantillonnage par queue est souvent préférable, car les incidents sont rares et les traces lentes ou en erreur sont celles qu'on veut garder. Vérifiez aussi la propagation : si un proxy ou un middleware supprime les en-têtes `traceparent`, le span aval devient une nouvelle trace et l'arbre est cassé. Les attributs doivent rester de cardinalité raisonnable : un `error.message` libre est utile mais peut contenir des secrets ou des données personnelles ; un `pod` ou `node` est acceptable, un identifiant de requête par span ne l'est pas pour l'agrégation.

### Points d'attention réseau

- **Spans manquants** : un saut non instrumenté (DNS, proxy sans tracing, base de données) n'apparaît pas ; la propagation s'arrête si un intermédiaire supprime les en-têtes.
- **Horloges** : les spans de nœuds différents nécessitent des horloges synchronisées (NTP) ; sinon les durées relatives et l'ordre sont faux.
- **Échantillonnage** : 100 % coûte cher ; un échantillonnage par tête peut manquer les erreurs, un échantillonnage par queue (dans le collecteur) garde les traces lentes/erronées. Expliquez le compromis.
- **Attributs utiles** : namespace, pod, node, service.name, peer.service, adresse IP, port, `net.peer.name`, code HTTP/gRPC, `error`, taille des messages. Évitez les données personnelles ou secrets dans les attributs.
- **Latence réseau vs applicative** : un span client long et un span serveur court suggèrent réseau/file d'attente/proxy ; inversement, un span serveur long pointe l'application.

```bash
# Exemple : envoyer une requête avec un traceparent et la retrouver dans Jaeger/Tempo
TRACE=$(openssl rand -hex 16); SPAN=$(openssl rand -hex 8)
kubectl -n app exec deploy/client -- curl -s -o /dev/null \
  -H "traceparent: 00-${TRACE}-${SPAN}-01" http://web.app.svc.cluster.local/
echo "$TRACE"
```

Interrogez ensuite le backend de traces (UI ou API) avec ce `trace_id` et vérifiez chaque span, ses attributs et les écarts de durée. En examen, on peut vous demander de lire une trace ou d'identifier un saut manquant.

L'en-tête `traceparent` a le format `00-<trace-id 32 hex>-<parent-span-id 16 hex>-01` : la version, l'identifiant de trace, l'identifiant du span parent et les flags (échantillonné). En injecter un à la main ne suffit pas : il faut que le premier composant instrumenté l'accepte et crée une trace, puis que chaque saut le propage. Si la trace n'apparaît pas, vérifiez que l'échantillonnage n'a pas rejeté la requête, que le collecteur exporte bien vers le stockage, que le service instrumenté lit les en-têtes entrants (certains frameworks doivent être configurés pour l'extraction W3C/B3) et que le `traceparent` n'est pas écrasé par un proxy. Pour un test rapide, un en-tête `00-<32 hex>-<16 hex>-01` valide et un service qui propage vers un backend instrumenté donnent généralement une trace visible ; sinon, cherchez dans les logs du collecteur les erreurs d'export ou de pipeline.

## 5.4 Logs et audit du trafic

### Logs à connaître

| Source | Ce qu'elle révèle | Commande |
|---|---|---|
| Application | Erreurs, codes de retour, latence interne | `kubectl logs` |
| Proxy/Gateway/Ingress | Accès L7, upstream, temps de réponse, retries | logs du contrôleur, pod Envoy/NGINX |
| CNI (Calico/Cilium) | Politiques, gouttes, drops, erreurs BGP/IPAM, flux | `kubectl -n kube-system logs ds/...` |
| CoreDNS | Requêtes, erreurs, upstream | logs CoreDNS |
| kube-proxy | Synchronisation des règles, erreurs | logs kube-proxy |
| kubelet/containerd | Sandbox, CNI, probes | `journalctl -u kubelet -u containerd` |
| Nœud | OOM, soft lockups, drops, conntrack | `journalctl -k`, `dmesg` |
| Audit Kubernetes | Qui a créé/modifié un Service, une politique, un Secret | fichier/journal d'audit de l'apiserver |

Le réflexe utile est de choisir la source en fonction du symptôme plutôt que de tout parcourir. Une erreur 502 côté proxy renvoie d'abord aux logs du proxy et du backend (connexion refusée, reset, timeout) ; un timeout sans réponse renvoie aux logs du CNI/politique, à conntrack et à une capture ; un échec de résolution renvoie à CoreDNS et à `/etc/resolv.conf` ; un Pod qui ne démarre pas renvoie à kubelet/containerd et aux événements ; une modification suspecte d'objet renvoie à l'audit de l'apiserver. Les logs applicatifs sont utiles pour confirmer l'impact et l'heure, mais ils ne voient pas ce que le réseau a fait avant d'arriver à l'application : un paquet jeté par une politique ne produit aucune ligne applicative, seulement un refus côté CNI ou un timeout côté client. Inversement, les logs CNI peuvent être très volumineux et exposer des noms internes ; activez les logs de politique seulement le temps du diagnostic, avec un filtre par namespace ou par pod. Les flow logs (Hubble, flow logs Calico selon édition) comblent le trou entre le paquet et l'application en indiquant source, destination, verdict et politique ; leur intérêt est de montrer les flux refusés et acceptés sans capturer chaque paquet, mais leur rétention et leur coût doivent être calibrés.

### Flow logs et audit réseau

Cilium Hubble expose les flux (source, destination, verdict, politique, L7) et permet des requêtes très précises. Calico propose des logs de politique et, selon l'édition, des flow logs. Vérifiez l'activation, la rétention et le coût.

```bash
# Cilium Hubble (si activé)
kubectl -n kube-system exec ds/cilium -- hubble observe --namespace app --last 50
kubectl -n kube-system exec ds/cilium -- hubble observe --verdict DROPPED --last 50
kubectl -n kube-system exec ds/cilium -- hubble observe --to-pod app/web --protocol http --last 20
# Politiques et verdicts
kubectl get networkpolicies -n app
```

Sans Hubble, activez les logs de politique du CNI (par exemple `policyAuditMode`/logs Felix selon configuration) avec prudence : le volume peut être énorme. Un log de refus doit indiquer la politique et le flux ; corrélez avec le test client.

Dans une sortie Hubble, lisez d'abord la colonne verdict (`FORWARDED`, `DROPPED`, `AUDIT`), puis la source et la destination avec le namespace et le type (`pod`, `service`, `world`), le protocole et le port, et enfin la politique ou la raison. Un `DROPPED` avec une politique nommée est un refus explicite ; un `DROPPED` sans politique peut venir d'un autre mécanisme (route, MTU, conntrack, policy enforcement en cours de chargement). `AUDIT` est précieux pour tester une politique sans bloquer le trafic : on observe ce qui serait refusé avant de passer en mode appliqué. Filtrez par namespace, pod ou protocole (`--protocol http`) pour réduire le bruit, et utilisez `--last` avec une fenêtre cohérente avec l'heure du test. Attention au sens : `--to-pod` et `--from-pod` ne sont pas symétriques, et le trafic de retour d'une connexion autorisée peut apparaître séparément. Enfin, un flux accepté par une politique L3/L4 mais refusé par une règle L7 apparaît comme `DROPPED` avec une raison différente ; croisez avec les logs du proxy Envoy si Cilium L7 est actif.

### Audit Kubernetes

L'audit de l'apiserver enregistre les requêtes (`RequestResponse`, `Metadata`, `Request`) avec utilisateur, verbe, ressource, statut. Pour le réseau, il est utile pour : création/modification de Services, NetworkPolicies, Gateways, secrets TLS, annotations Multus, RBAC. Il ne voit **pas** le trafic des Pods (sauf à travers l'API). Configurez une politique d'audit ciblée pour éviter le bruit.

Le niveau d'audit détermine ce que vous pourrez reconstituer. `Metadata` enregistre qui, quand, quel verbe et quelle ressource, mais pas le contenu de la requête ; `Request` ajoute le corps de la requête ; `RequestResponse` ajoute aussi la réponse. En production, un audit `RequestResponse` sur toutes les ressources coûte cher et peut contenir des Secrets ou des données sensibles ; définissez une politique qui monte le niveau pour les ressources réseau critiques (Services, NetworkPolicies, Gateways, Secrets TLS, CRD CNI) et reste à `Metadata` ailleurs. L'audit est la source pour répondre à « qui a changé la politique à 14 h 02 ? » : corrélez l'horodatage et l'utilisateur avec les logs du contrôleur et les événements Kubernetes. Il ne remplace pas les flow logs pour le trafic, et il n'explique pas un paquet perdu : il explique une intention ou une modification d'objet.

### Rétention et coût

Logs et traces peuvent coûter plus cher que l'infrastructure. Définissez : ce qui est conservé, combien de temps, à quel niveau, avec quel échantillonnage ; masquez les secrets et données personnelles ; utilisez des index par labels utiles (namespace, service) et non par contenu arbitraire.

## 5.5 Méthode de diagnostic d'incident

### Les six questions

1. **Quoi** : symptôme exact, depuis quand, pour qui (namespace, service, utilisateur) ?
2. **Où** : quel saut du chemin ? (DNS, Service, Gateway, politique, CNI, nœud, application)
3. **Quand** : corréler avec un déploiement, un changement de politique, un certificat, une charge, une panne d'infrastructure.
4. **Quelle ampleur** : un Pod, un nœud, un namespace, un cluster, tous les clusters ?
5. **Quelle couche** : L3/L4/L7, DNS, TLS, identité ?
6. **Quelle preuve** : métrique, trace, log, capture, compteur.

Prenons un incident concret : « les utilisateurs de `front` reçoivent des 503 depuis 10 h 05 ; le déploiement de `web` a eu lieu à 10 h ». Les six questions orientent immédiatement : quoi (503 sur un Service), où (probablement le Service/endpoints ou un backend), quand (juste après un déploiement), quelle ampleur (tous les clients ou un namespace ?), quelle couche (L7 ou L4), quelle preuve. Les métriques montrent `kube_endpoint_address_available{service="web"} == 0` ; les EndpointSlices sont vides ou `ready: false` ; les logs du Gateway montrent des erreurs de connexion vers des backends ou « no healthy upstream ». On vérifie alors les Pods `web` : ils sont `Running` mais leur readiness probe échoue, ou bien le selector du Service ne correspond plus aux labels du nouveau déploiement. Le 503 vient du Gateway qui n'a aucun backend sain, pas de la politique réseau ni du DNS. Une trace aurait montré un span Gateway long ou en erreur sans span backend ; une capture n'aurait rien apporté. Cet exemple illustre la règle : partir du symptôme, vérifier l'objet et ses endpoints, puis descendre dans le datapath seulement si nécessaire. Si le déploiement avait changé le port du conteneur, le Service aurait des endpoints mais le `targetPort` serait faux : la métrique d'endpoints serait normale et il faudrait lire les ports de l'EndpointSlice et tester une connexion directe au Pod.

### Arbre de décision simplifié

```text
Le nom DNS se résout ?
├─ non → /etc/resolv.conf, CoreDNS, Service kube-dns, politique 53, upstream
└─ oui → L'IP du Pod répond ?
   ├─ non → CNI, route, politique, MTU, nœud, charge
   └─ oui → Le Service répond ?
      ├─ non → EndpointSlice, port, kube-proxy/eBPF, politique
      └─ oui → Le nom du Service répond ?
         ├─ non → DNS du Service, EndpointSlice, cache
          └─ oui → Gateway/HTTP : status, certificat, route, backend, timeouts
```

Cet arbre est un ordre de tests, pas une garantie que la couche fautive est unique. Par exemple, un nom DNS peut se résoudre mais vers une ancienne IP à cause d'un cache, ou le Service peut répondre mais avec un backend lent. Chaque branche doit être validée par une commande ou une métrique : « le nom se résout » se prouve avec `dig`/`getent` depuis le Pod, « l'IP du Pod répond » avec `ping`/`curl` direct, « le Service répond » avec `curl` sur la ClusterIP, « le nom du Service répond » avec `curl` sur le FQDN. En cas de succès partiel, notez la différence exacte entre les deux tests : c'est elle qui désigne la couche. Attention aux tests depuis le poste de travail : l'IP source, le DNS et les politiques ne sont pas ceux du Pod ; exécutez toujours depuis un Pod représentatif du namespace et du ServiceAccount concernés. Si un test échoue, capturez la sortie complète et l'heure avant de modifier, puis refaites le même test après chaque changement.

### Pendant l'incident

- **Stabiliser** d'abord si nécessaire (rollback, scale, retrait d'une politique), puis comprendre ; conservez les preuves (logs, captures, métriques).
- **Une modification à la fois**, avec une vérification immédiate et un retour arrière possible.
- **Notez la chronologie** : heure de début, changements, actions, observations.
- **Communiquez** avec les équipes concernées ; en examen, gérez le temps et ne restez pas bloqué sur une tâche.

### Après l'incident

Rédigez un postmortem sans blâme : impact, chronologie, cause racine, facteurs contributifs, ce qui a bien fonctionné, actions correctives avec responsables et échéances. Ajoutez des tests de non-régression (politique, alerte, test synthétique). Un incident réseau qui se reproduit est souvent un contrôle manquant : métrique absente, alerte trop tardive, documentation incomplète, ou règle appliquée sans test.

## 5.6 TP 5 : Incidents réseau et postmortem

**Objectif** : diagnostiquer avec métriques, traces et logs, puis documenter.
**Durée** : 1 h 15. **Lab** : cluster de TP avec Prometheus/Grafana (kube-prometheus-stack) et, si possible, Hubble ou Istio/Jaeger.

### Partie A : Observer

1. Déployez une application `web` (nginx) et un client. Générez du trafic (boucle `curl`, éventuellement avec des noms DNS valides et invalides).
2. Interrogez Prometheus : trafic par Pod, erreurs DNS, endpoints prêts, redémarrages. Trouvez au moins trois métriques pertinentes et écrivez une requête PromQL pour chacune.
3. Activez ou utilisez le tracing disponible. Envoyez une requête avec un `traceparent`, retrouvez la trace et listez les spans. Si le tracing n'est pas disponible, décrivez les spans attendus et les attributs utiles.

### Partie B : Trois pannes

4. **Panne DNS** : appliquez une NetworkPolicy qui bloque UDP/TCP 53 pour le client. Constatez avec `dig`, logs CoreDNS et métriques. Corrigez.
5. **Panne Service** : modifiez le selector pour qu'il ne corresponde à aucun Pod. Observez les EndpointSlices, les métriques `kube_endpoint_address_available`, les logs éventuels. Corrigez.
6. **Panne TLS/Gateway** : rendez le Secret TLS invalide ou expirez le certificat. Observez les conditions, les logs du contrôleur et l'erreur client (`curl -v`, `openssl s_client`). Corrigez.
7. Pour chaque panne, notez : heure, symptôme, signal utilisé, hypothèse, test, cause, correctif, temps de résolution.

### Partie C : Postmortem et alerte

8. Rédigez un postmortem d'une page pour la panne Service : impact, chronologie, cause racine, actions.
9. Écrivez deux règles d'alerte Prometheus pertinentes (par exemple endpoints nuls sur un Service critique, taux de SERVFAIL DNS anormal) avec un seuil justifié et une durée. Expliquez pourquoi un seuil trop sensible ou trop lent est problématique.
10. Proposez un test synthétique (blackbox exporter ou CronJob) qui aurait détecté la panne avant les utilisateurs.

### Critères de réussite

- [ ] Vous avez corrélé au moins deux signaux (métriques + logs ou trace) pour une panne.
- [ ] Vous avez identifié la couche fautive sans modifier au hasard.
- [ ] Vous avez rédigé un postmortem clair et des actions concrètes.
- [ ] Vous avez écrit une requête PromQL et une alerte justifiée.
- [ ] Vous avez expliqué ce que l'observabilité réseau ne peut pas voir (par exemple du chiffrement de bout en bout sans terminaison).

## 5.7 Quiz

1. Pourquoi une moyenne de latence est-elle insuffisante pour un Service réseau ? Quelles métriques préférez-vous ?
2. Que signifie un taux élevé de `NXDOMAIN` vs `SERVFAIL` dans CoreDNS ?
3. Un span client dure 2 s, le span serveur 200 ms, aucun span intermédiaire. Que suspectez-vous et comment confirmer ?
4. Pourquoi l'audit Kubernetes ne suffit-il pas à observer le trafic des Pods ?
5. Quelles métriques et commandes utilisez-vous pour détecter la saturation du suivi de connexions ?
6. Qu'est-ce qu'un échantillonnage de traces par queue et quel avantage apporte-t-il ?
7. Citez trois actions de prévention après un incident réseau.

<details>
<summary>Réponses</summary>

1. Une moyenne masque les queues et les minorités lentes ; utilisez p50/p95/p99, la distribution (histogramme), le taux d'erreur et la saturation, corrélés par Service/Pod/zone.
2. `NXDOMAIN` = nom inexistant (peut être normal avec les search paths ou une faute de nom), `SERVFAIL`/timeouts = échec de résolution (CoreDNS, upstream, politique, surcharge), à investiguer.
3. Le temps est passé entre le client et le serveur ou dans un intermédiaire non instrumenté (proxy, DNS, LB, réseau, file). Confirmez avec des métriques proxy/LB, des captures réseau et le tracing du saut manquant.
4. L'audit enregistre les appels à l'apiserver (création/modification d'objets), pas les paquets entre Pods ; il faut les flow logs, métriques, traces et logs d'accès.
5. `node_nf_conntrack_entries`/`limit`, `conntrack -S` (insert_failed, drop), `dmesg` (table full), `sysctl net.netfilter.nf_conntrack_max`, et les métriques de drops/erreurs.
6. L'échantillonnage décide de conserver ou non une trace après l'avoir vue en entier (par exemple dans le collecteur), ce qui permet de garder toutes les traces lentes ou en erreur tout en échantillonnant les traces normales.
7. Par exemple : alerte/test synthétique sur le Service, revue de changement des politiques/certificats, documentation et runbook, formation, postmortem sans blâme, contrôle automatisé (CI) des manifestes réseau.
</details>
<!-- DETAIL:FIN -->
