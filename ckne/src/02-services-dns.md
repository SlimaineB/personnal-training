# Module 2 : Service Networking, DNS et Gateway API

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Le deuxième module répond à une question quotidienne : comment une application en joint une autre sans connaître l'adresse de ses Pods, et comment l'exposer à l'extérieur sans exposer chaque instance ? Trois briques se répondent : le Service pour l'adressage virtuel interne, CoreDNS pour la résolution des noms, et Gateway API pour l'exposition L4/L7.

## 2. L'intuition

> **À retenir** : Un Service est une adresse virtuelle et un ensemble de règles, jamais un processus. Les EndpointSlices, avec leurs états `ready` et `serving`, sont la source de vérité des backends. Un `ping` sur une ClusterIP ne prouve rien : testez en TCP, par nom puis par IP de Pod. Le DNS souffre souvent de `ndots:5`, d'un `forward` cassé ou d'un Egress qui oublie UDP et TCP 53. Enfin, une Gateway ou une route peut être `Accepted` sans que le trafic passe : lisez `Programmed`, `ResolvedRefs`, les certificats, les SAN et testez avec le bon `Host` et le bon SNI.

## 3. La construction mentale

![Carte du chapitre : Module 2 : Service Networking, DNS et Gateway API](assets/parcours/02-services-dns.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **Un Service est une adresse virtuelle, pas un serveur**
- **kube-proxy et les datapaths alternatifs**
- **DNS et CoreDNS**
- **Gateway API : exposer du L4 et du L7**
- **Diagnostic Service et DNS**

## 4. Le mécanisme réel

### Un Service est une adresse virtuelle, pas un serveur

Un **Service** Kubernetes fournit une adresse IP stable, appelée **ClusterIP**, un nom DNS et un ensemble de règles qui traduisent cette adresse vers des backends prêts. Aucun processus n'écoute sur la ClusterIP : le datapath du nœud intercepte le paquet avant la décision de routage, choisit un backend et effectue un **DNAT** (réécriture de l'adresse et du port de destination). Le retour est réécrit grâce à conntrack. Le client ne voit donc jamais les IPs des Pods, mais il dépend entièrement du datapath de son nœud.

Le tableau des types de Service structure la révision.

| Type | Portée | Mécanisme | Usage typique |
|---|---|---|---|
| **ClusterIP** | Interne au cluster | Règles kube-proxy ou eBPF | Communication entre applications |
| **NodePort** | Chaque nœud, port 30000-32767 par défaut | Règles vers les backends | Accès externe simple, laboratoire |
| **LoadBalancer** | Externe | NodePort plus IP fournie par un contrôleur cloud ou MetalLB | Production |
| **ExternalName** | Interne | CNAME DNS, aucun routage | Alias vers un FQDN externe |
| **Headless** (`clusterIP: None`) | Interne | DNS renvoie les IP des Pods | StatefulSets, découverte d'instances |

Un Service **sans selector** ne possède pas d'EndpointSlice géré : on crée Manuellement des EndpointSlices pour joindre une base externe ou un service hors cluster. Un Service **headless** ne fait pas de DNAT : le client reçoit plusieurs IPs et choisit lui-même son backend. C'est la force des StatefulSets, qui ont besoin de noms stables comme `pod-0.web.demo.svc.cluster.local`, mais c'est aussi une limite : pas de retrait automatique côté datapath, et le cache DNS peut conserver quelques secondes une IP disparue après un scale-down.

Le cœur du diagnostic se joue dans les **EndpointSlices**, listes de backends avec IP, port, zone, nœud et états `ready`, `serving`, `terminating`. Le controller observe les Pods sélectionnés par labels et écrit des tranches d'environ 100 endpoints. Un Pod dont la readiness probe échoue reste listé mais avec `ready: false`, et le datapath ne doit pas lui envoyer de nouveau trafic. Pendant une suppression, un Pod peut passer par `terminating: true` et `serving: true` puis `serving: false`, ce qui permet de drainer progressivement les connexions. Le champ `port` est le port appelé par le client ; `targetPort` est le port du conteneur, éventuellement nommé. Un `targetPort` erroné produit un Service parfaitement valide en apparence mais dont les connexions échouent au niveau TCP.

Prenons un exemple chiffré : un Service `web` expose le port `80` mais `targetPort: 8080`. Le client appelle `web:80`, l'EndpointSlice contient pourtant `8080`. Si le conteneur écoute sur `80`, la connexion est refusée même si les Pods sont `Ready`. Inversement, un selector qui ne matche aucun Pod donne zéro endpoint, et le client reçoit souvent un refus ou un timeout sans message Kubernetes explicite. Vérifiez donc systématiquement `get svc`, `get endpointslices -l kubernetes.io/service-name=web` et un test `curl` direct vers un Pod.

Deux champs méritent une attention particulière. `externalTrafficPolicy: Cluster` autorise un nœud d'entrée à router vers un Pod d'un autre nœud, avec un double saut et souvent un SNAT qui masque l'IP source du client. `externalTrafficPolicy: Local` n'envoie le trafic qu'aux Pods du nœud d'entrée : l'IP source est préservée, ce qui est précieux pour les logs et le filtrage, mais si aucun Pod local n'est prêt, le paquet est abandonné. De même, `sessionAffinity: ClientIP` colle les sessions à une IP, mais derrière un proxy tous les clients partagent la même IP et se retrouvent collés au même backend. `internalTrafficPolicy: Local` évite un saut inter-nœuds pour le trafic interne, au risque de déséquilibrer la charge.

### kube-proxy et les datapaths alternatifs

**kube-proxy** est l'agent historique qui programme les règles de load-balancing des Services sur chaque nœud. Cinq modes ou architectures se rencontrent : iptables, nftables, IPVS, eBPF intégré à un CNI comme Cilium, ou absence de kube-proxy au profit du CNI. Le mode se lit dans la ConfigMap `kube-proxy`, les arguments du DaemonSet ou la configuration du CNI. Ne supposez jamais que les chaînes `KUBE-SVC` existent : en eBPF, elles peuvent être absentes ou vides, et les outils de diagnostic sont ceux du CNI.

En mode iptables, le parcours est une cascade de probabilités. Pour N backends, la première règle saute vers le premier `KUBE-SEP` avec une probabilité de `1/N`, la deuxième vers le suivant avec `1/(N-1)`, et la dernière est inconditionnelle. Ce tirage en cascade donne une répartition uniforme sans table de hachage, mais explique pourquoi l'ordre des endpoints change à chaque resynchronisation. La commande `iptables -t nat -L KUBE-SVC-xxxx -n -v` affiche les compteurs de paquets par branche. Si un compteur reste à zéro alors que le Service reçoit du trafic, soit le client n'atteint pas ce nœud, soit le datapath est ailleurs, soit la règle vient d'être recréée et les compteurs ont été remis à zéro.

En mode **IPVS** (IP Virtual Server), une table de virtual servers vit dans le noyau et propose des algorithmes comme round-robin, least-connection ou source-hash. `ipvsadm -Ln` montre les services virtuels et leurs destinations, mais conntrack reste nécessaire pour suivre les flux. En mode **eBPF**, le load-balancing est programmé dans des maps du noyau, ce qui apporte des performances et de l'observabilité, mais impose de changer d'outils : `cilium service list` remplace souvent la lecture des chaînes iptables. Avec certains modes comme **DSR** (Direct Server Return), la réponse repart directement du backend sans repasser par le nœud d'entrée. Une capture naïve sur le nœud d'entrée semble alors asymétrique : vérifiez le mode avant de conclure à une panne.

Le point commun de tous les modes est que les règles sont **par nœud**. Un Service n'est donc pas un point de passage unique, ce qui évite le point de singulier de défaillance mais rend le diagnostic local et dépendant du datapath. Deux nœuds peuvent diverger temporairement pendant une mise à jour d'EndpointSlice. Enfin, n'oubliez pas que kube-proxy recalcule ses règles à chaque changement : sur un cluster à milliers de Services, ce recalcul coûte du CPU et crée une fenêtre où les règles ne sont pas encore à jour.

### DNS et CoreDNS

**CoreDNS** est le serveur DNS du cluster. Il tourne comme Deployment dans `kube-system` et est exposé par le Service `kube-dns`, dont la ClusterIP est souvent `10.96.0.10`. Le kubelet injecte dans chaque Pod un fichier `/etc/resolv.conf` du type suivant : `nameserver 10.96.0.10`, des suffixes `search demo.svc.cluster.local svc.cluster.local cluster.local`, et l'option `ndots:5`.

`ndots` est le nombre de points à partir duquel un nom est considéré comme absolu. Avec `ndots:5`, un nom court comme `web` est essayé successivement avec chaque suffixe de recherche avant d'être tenté en absolu. Un nom externe comme `api.exemple.com`, qui contient trois points, est lui aussi préfixé par tous les suffixes du cluster avant d'être envoyé à l'amont. Résultat : des `NXDOMAIN` normaux, des requêtes multipliées et une latence accrue à cache froid. Les parades sont de terminer un FQDN par un point, de réduire `ndots` via `dnsConfig` pour les Pods concernés, ou d'utiliser `stubDomains` et un `forward` ciblé. Attention : baisser `ndots` globalement change aussi la résolution des noms internes courts, qui peuvent alors partir en absolu trop tôt.

Un exemple aide à voir le mécanisme. Un Pod du namespace `demo` exécute `curl http://web:8080`. Le résolveur compte zéro point et interroge successivement `web.demo.svc.cluster.local`, `web.svc.cluster.local`, `web.cluster.local`, puis `web.`. Chaque essai est une requête distincte, souvent en UDP. `dig web` montre les interrogations successives, `dig +short web` seulement le résultat. Pour un nom externe, CoreDNS transmet via son plugin `forward` aux résolveurs du nœud : si ceux-ci sont injoignables, le DNS interne fonctionne mais tous les noms externes échouent.

Le **Corefile** décrit le comportement de CoreDNS par une chaîne de plugins. `kubernetes` répond pour les zones du cluster et peut exposer les IP de Pods. `forward` transmet le reste à l'amont. `cache 30` conserve les réponses trente secondes, ce qui réduit la charge mais peut masquer un changement pendant ce délai. `loop` détecte les boucles, `loadbalance` répartit les réponses, et `reload` recharge la configuration sans redémarrer. Un plugin inconnu ou une syntaxe invalide laisse CoreDNS en `CrashLoopBackOff`. Enfin, le Service `kube-dns` doit avoir des EndpointSlices prêts : un Service DNS sans endpoints produit des timeouts, pas des `NXDOMAIN`.

Les enregistrements utiles sont variés : une ClusterIP pour un Service normal, plusieurs adresses pour un Service headless, un nom par Pod pour un StatefulSet, des enregistrements `SRV` pour un port nommé, et éventuellement des `PTR` pour la résolution inverse. Le diagnostic DNS se résume en quatre questions : le Pod a-t-il un `dnsPolicy` et un `resolv.conf` cohérents ? Le Service `kube-dns` a-t-il des endpoints prêts ? CoreDNS répond-il sur son ClusterIP depuis le Pod ? La requête sort-elle bien en UDP ou TCP 53 et la réponse revient-elle ? Une politique Egress qui oublie le port 53, surtout en UDP et TCP, est un classique après un `default-deny`. `dig +time=2 +tries=1` distingue une erreur DNS d'un timeout, et `dig +tcp` discrimine un blocage UDP d'une réponse tronquée.

**NodeLocal DNSCache** déploie un agent DNS par nœud, souvent sur `169.254.20.10`, et configure le kubelet pour que les Pods le joignent. Il réduit les connexions vers CoreDNS et stabilise la latence, mais devient un composant critique : si l'agent tombe et que `clusterDNS` pointe vers lui, les Pods du nœud perdent le DNS. Vérifiez aussi le `dnsPolicy` : `ClusterFirst` est le défaut, `Default` utilise le DNS du nœud, `ClusterFirstWithHostNet` est requis pour les Pods en `hostNetwork`, et `None` impose un `dnsConfig` explicite.

### Gateway API : exposer du L4 et du L7

La **Gateway API** remplace progressivement Ingress en séparant les responsabilités. Le fournisseur d'infrastructure définit une **GatewayClass** qui désigne le contrôleur (Envoy Gateway, Cilium, NGINX, Traefik, etc.). L'opérateur de cluster crée une **Gateway** qui décrit les listeners, les ports, les protocoles, les certificats TLS et les namespaces autorisés. Le développeur applicatif crée des routes comme **HTTPRoute**, **GRPCRoute**, **TCPRoute**, **UDPRoute** ou **TLSRoute**, qui s'attachent au Gateway et décrivent le routage.

Cette séparation est aussi un contrôle de sécurité : l'infrastructure possède le listener et les certificats, l'application ne possède que sa route. Les objets décrivent une intention ; les conditions de statut disent si le contrôleur les a acceptées et si le datapath est prêt. Pour un Gateway, lisez les listeners, l'adresse puis `Programmed`. Pour une HTTPRoute, vérifiez `Accepted`, `ResolvedRefs` et le parent. Un Gateway peut exister sans adresse ; une route peut être `Accepted` mais avoir `ResolvedRefs: False` si le Service backend est introuvable.

Le couple Gateway/HTTPRoute se lit comme un contrat en plusieurs points. Le `gatewayClassName` doit désigner une GatewayClass existante et acceptée. Les listeners déclarent protocole et port, et `allowedRoutes` restreint les namespaces autorisés à y attacher des routes : sans cette restriction, un autre namespace pourrait détourner le listener. La route utilise `parentRefs` pour désigner son Gateway, éventuellement avec `sectionName` pour cibler un listener précis. `hostnames` filtre sur l'en-tête `Host` ou le SNI : un hôte mal orthographié donne généralement un `404`, pas une erreur d'attachement. `matches` décrit le chemin, les en-têtes ou la méthode, et `backendRefs` désigne le Service cible avec son port.

Un **ReferenceGrant** est nécessaire quand une route d'un namespace veut viser un Service d'un autre namespace. Il se crée dans le namespace cible, celui du Service, et autorise explicitement un `from` précis : groupe, kind et namespace de la route. Un Grant qui autorise `HTTPRoute` depuis `app` ne couvre ni `GRPCRoute`, ni un autre namespace. En cas de refus, `describe httproute` indique souvent `RefNotPermitted` ou `NotAllowedByListeners`, ce qui distingue un problème de Grant d'un problème de listener.

Les filtres permettent la redirection HTTP vers HTTPS, la réécriture d'URL, l'ajout ou la suppression d'en-têtes, et la répartition pondérée entre plusieurs backends pour un canary. Pour gRPC, `GRPCRoute` évite les astuces de chemin. Attention aux redirections : une route HTTP qui redirige tout vers HTTPS alors que le listener HTTPS n'a pas de route correspondante crée une boucle ou une erreur permanente. Le canary par poids ne garantit pas non plus la cohérence de session : un client qui change de backend entre deux requêtes peut voir des caches diverger.

Enfin, distinguez trois familles d'erreurs : un `404` indique généralement qu'aucune route ne correspond à l'hôte ou au chemin ; un `503` indique souvent un listener correct mais aucun backend sain disponible ; une erreur TLS survient avant le routage HTTP, au niveau de la poignée de main. Le TLS du listener et le TLS vers le backend sont deux choses distinctes : terminer TLS au Gateway protège client vers Gateway, mais la connexion Gateway vers Pod peut rester en clair. Pour vérifier le certificat backend, il faut une `BackendTLSPolicy`, détaillée au module 4.

### Diagnostic Service et DNS

La méthode Service suit un ordre simple et évite les conclusions hâtives. D'abord la sélection : les labels des Pods correspondent-ils au selector, et les EndpointSlices contiennent-elles des backends prêts ? Ensuite les ports : `port`, `targetPort`, nom de port et socket réellement en écoute dans le Pod. Puis le datapath : kube-proxy présent, mode, règle pour la ClusterIP, compteurs. Vient la politique réseau : le flux client vers backend est-il autorisé dans les deux directions ? Enfin le DNS : si le nom échoue mais que l'IP du Service fonctionne, tout ce qui précède est probablement sain.

Le test de référence suit la chaîne nom vers ClusterIP vers Pod. Si le Pod backend répond directement mais que la ClusterIP échoue, suspectez EndpointSlice, port ou datapath. Si la ClusterIP répond mais que le FQDN échoue, suspectez DNS, cache ou `resolv.conf`. Si le nom échoue et que l'IP du Pod échoue aussi, remontez au CNI, à la route ou à la politique. Exécutez toujours le test depuis un Pod représentatif du client, pas depuis votre poste : l'IP source, le DNS et les politiques ne sont pas les mêmes.

| Test | Résultat | Interprétation |
|---|---|---|
| `getent hosts web.demo.svc.cluster.local` | Échec | DNS, `resolv.conf`, CoreDNS ou politique 53 |
| `curl http://<ClusterIP>:80` | Échec, Pod OK | EndpointSlice, port, kube-proxy/eBPF, politique |
| `curl http://<PodIP>:8080` | Échec | Application, port d'écoute, CNI, route, politique |
| `dig @10.96.0.10 web...` | OK, nom FQDN KO | `resolv.conf`, `search`, `ndots`, cache |
| `dig +tcp` OK, UDP KO | Échec | Blocage UDP 53, réponse tronquée |

## 5. L'application

**Objectifs du chapitre**

- déployer une application, diagnostiquer un Service, corriger le DNS et exposer via Gateway API.

**Mise en pratique guidée**

- **2.6 TP 2 : Publier une application, DNS et Gateway API** — déployer une application, diagnostiquer un Service, corriger le DNS et exposer via Gateway API.
  - Étapes : Partie A : Services et DNS · Partie B : Gateway API · Critères de réussite

## 6. La vérification

1. Pourquoi un Service clusterIP est-il considéré comme virtuel ? Que se passe-t-il si kube-proxy ne tourne pas et que le CNI ne fait pas d'eBPF ?
2. Qu'est-ce qu'un EndpointSlice et quels champs indiquent qu'un backend est utilisable ?
3. Expliquez l'effet de `ndots:5` sur une requête vers `api.exemple.com` et comment l'atténuer.
4. Quelle différence entre `internalTrafficPolicy: Local` et `externalTrafficPolicy: Local` ?
5. Pourquoi un Service headless est-il nécessaire pour un StatefulSet ?
6. Un `HTTPRoute` est `Accepted: True` mais le trafic renvoie une 503. Que vérifiez-vous ?
7. Quel est le rôle d'un `ReferenceGrant` et dans quel namespace est-il créé ?

<details>
<summary>Réponses</summary>

1. Aucune interface ne porte le ClusterIP ; les paquets sont interceptés et DNATés par les règles d'un nœud (kube-proxy ou CNI). Sans règles ni eBPF, le nœud ne sait pas router le ClusterIP et les connexions échouent (souvent timeout ou ICMP unreachable).
2. Un objet discovery.k8s.io/v1 qui regroupe des endpoints (IP, port, node, zone) pour un Service. Un backend sain est `ready: true` ; `serving`/`terminating` précisent l'état pendant l'arrêt.
3. Le résolveur essaie d'abord chaque suffixe de recherche pour un nom qui contient moins de cinq points, générant des requêtes inutiles avant le nom absolu. Atténuation : utiliser un FQDN avec point final, configurer `ndots:2`, ou un stub domain/forward ciblé.
4. `internalTrafficPolicy` s'applique au trafic Pod→Service et privilégie les Pods du nœud du client ; `externalTrafficPolicy` s'applique au trafic externe entrant sur un nœud NodePort/LoadBalancer et décide s'il peut être envoyé à un Pod d'un autre nœud.
5. Le Service headless ne fournit pas d'IP virtuelle et publie les A/AAAA des Pods, permettant des noms stables et la découverte individuelle des instances.
6. `ResolvedRefs`, existence du Service et de ses endpoints, bons ports, politique réseau, TLS/backend protocol, et statut du contrôleur Gateway.
7. Il autorise une ressource (par exemple un HTTPRoute d'un namespace) à référencer une ressource (Service) d'un autre namespace. Il est créé dans le namespace de la ressource cible.
</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
**Durée** : 7 h · **Objectif** : maîtriser la publication d'applications, du Service L4 à Gateway API, et diagnostiquer DNS et équilibrage de charge.
**Prérequis** : module 1, notions de TCP/UDP, TLS, HTTP.

## 2.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> **Ce qu'il faut déjà maîtriser** : TCP et UDP (handshake, ports, retransmissions), DNS (requête/réponse, TTL, types A/AAAA/SRV/CNAME, résolveur et suffixes de recherche), HTTP (méthode, hôte, chemin, en-tête `Host`), TLS (SNI, certificat, SAN) et le modèle Pod/Service de base de Kubernetes.
>
> | Terme | Définition précise | Piège / confusion fréquente |
> |---|---|---|
> | **Service** | Objet qui donne une IP virtuelle stable (ou un nom DNS) et un ensemble de règles vers des backends | Ce n'est pas un processus : aucun serveur n'écoute sur la ClusterIP |
> | **ClusterIP** | Adresse virtuelle interne d'un Service, prise dans le Service CIDR | Un `ping` sur une ClusterIP ne prouve rien (ICMP n'est pas DNATé comme TCP/UDP) |
> | **NodePort** | Type de Service ouvrant un port (30000-32767 par défaut) sur chaque nœud | Joindre n'importe quel nœud ne garantit pas un backend local si la politique est `Local` |
> | **LoadBalancer** | Type de Service qui demande une IP externe à un contrôleur (cloud, MetalLB) | L'IP externe peut être annoncée par un seul nœud (L2) ou par BGP/ECMP |
> | **ExternalName** | Service renvoyant un CNAME DNS, sans routage ni proxy | Aucune règle de datapath n'est créée ; la résolution dépend du client et de son DNS |
> | **Headless Service** | Service avec `clusterIP: None` ; le DNS renvoie les IP des Pods | Pas de DNAT ni de load-balancing : le client choisit lui-même et garde le cache DNS |
> | **Selector** | Labels qui sélectionnent les Pods membres d'un Service | Un selector qui ne matche rien laisse un Service sans EndpointSlice utile |
> | **EndpointSlice** | Objet listant les IP/ports des backends, avec `ready`, `serving`, `terminating`, zone et nœud | Une EndpointSlice peut exister mais être `ready: false` ou pointer vers un mauvais port |
> | **DNAT** | Réécriture de l'adresse/port de destination d'un paquet | Le client ne voit jamais l'IP du Pod ; le retour est réécrit grâce à conntrack |
> | **kube-proxy** | Agent qui programme le load-balancing des Services sur chaque nœud (iptables, nftables, IPVS) ou est remplacé par un CNI eBPF | Les règles sont par nœud : deux nœuds peuvent diverger temporairement |
> | **Datapath** | Le chemin réellement programmé pour faire passer les paquets (iptables/nftables, IPVS, eBPF) | Le YAML décrit une intention ; le datapath est ce qui décide du flux |
> | **CoreDNS** | Serveur DNS du cluster, configuré par le ConfigMap `coredns` (Corefile) | Un CoreDNS vivant peut échouer vers l'amont si `forward` ou le réseau est cassé |
> | **Corefile** | Fichier texte décrivant les blocs de zones et les plugins CoreDNS | Un plugin inconnu ou une syntaxe invalide donne `CrashLoopBackOff` |
> | **ndots / search** | Paramètres de `/etc/resolv.conf` déterminant les suffixes essayés avant le nom absolu | Avec `ndots:5`, un nom externe à 3 points génère d'abord des requêtes internes |
> | **Gateway API** | API d'exposition L4/L7 : `GatewayClass`, `Gateway`, `HTTPRoute`, `GRPCRoute`, etc. | Un `Gateway` et une route sont deux objets distincts, avec deux statuts à lire |
> | **ReferenceGrant** | Autorisation explicite d'une route d'un namespace à référencer un backend d'un autre namespace | Il se crée dans le namespace cible et ne couvre qu'un `from` précis |
> | **L4 / L7** | L4 = transport (IP, port, TCP/UDP) ; L7 = application (HTTP, gRPC, hôte, chemin, en-tête) | Une NetworkPolicy est L3/L4 ; un HTTPRoute et un filtre TLS sont L7 |
> | **TLS termination / passthrough** | Terminaison : le proxy déchiffre et lit le L7 ; passthrough : il ne voit que le SNI | En passthrough, pas de routage par chemin ni de filtre HTTP |
>
> **Analogie de départ** : le Service est un standard téléphonique : le client compose un numéro stable (`10.96.0.10`), l'annuaire (`EndpointSlice`) liste les postes disponibles, et le standard (`kube-proxy`/CNI) transfère l'appel à un poste prêt. Le DNS est l'annuaire qui donne le numéro du standard ; la Gateway API est la réception qui lit le nom du destinataire et la demande (chemin, en-tête) avant d'orienter.
>
> **Lien avec le diagnostic** : testez toujours dans l'ordre nom → ClusterIP → Pod backend. Un échec au nom seul pointe DNS/cache ; un échec à la ClusterIP alors que le Pod répond pointe EndpointSlice/port/datapath ; un échec au Pod seul pointe CNI/route/politique. Les sections suivantes donnent les commandes de chaque étape.

Un **Service** Kubernetes n'est pas un serveur : c'est une adresse IP virtuelle stable et un ensemble de règles qui traduisent cette adresse vers des backends (Pods). Aucun processus n'écoute sur la ClusterIP ; le datapath du nœud (iptables, nftables, IPVS ou eBPF selon kube-proxy/CNI) intercepte le paquet, choisit un endpoint prêt et effectue un DNAT, tandis que **conntrack** mémorise la traduction pour réécrire la réponse. Le client ne connaît donc jamais les IPs des Pods, mais il dépend du datapath de son nœud : des règles désynchronisées peuvent produire des comportements différents pour le même Service.

Les **EndpointSlices** sont la source de vérité des backends : elles portent les IPs, ports, zones et états (`ready`, `serving`, `terminating`). Un Service sélectionne des Pods par labels ; un `targetPort` erroné ou une readiness qui échoue retire le backend du trafic, même si le Service existe. Un Service **headless** (`clusterIP: None`) ne fait pas de DNAT : le DNS renvoie directement les IPs des Pods, ce qui convient aux StatefulSets et aux clients qui veulent choisir leurs instances, mais reporte la logique de retrait et de cache DNS côté client.

Le **DNS** est le point d'entrée habituel : CoreDNS résout les noms de Services et de Pods, avec des règles de `ndots`, de recherche et de cache qui expliquent beaucoup de lenteurs ou d'échecs. Au-dessus, la **Gateway API** (Gateway, HTTPRoute, etc.) gère l'exposition L4/L7, le TLS, le routage par en-tête ou chemin et les timeouts. Il faut distinguer le plan de contrôle (objets et contrôleurs) du plan de données (règles réellement installées) : un objet `Accepted` ne garantit pas que le trafic passe. Le module fournit une méthode de diagnostic du nom jusqu'au paquet.

## 2.1 Service : une adresse virtuelle, pas un serveur

Un Service Kubernetes ne crée pas de processus : il fournit une **adresse IP virtuelle stable** (ClusterIP), un nom DNS et un ensemble de règles de traduction/équilibrage vers des backends (Pods). Quatre types :

| Type | Portée | Mécanisme | Usage |
|---|---|---|---|
| **ClusterIP** | Interne au cluster | Règles kube-proxy/eBPF | Communication entre charges |
| **NodePort** | Chaque nœud sur un port 30000-32767 | Règles vers backends | Accès externe simple, lab, derrière LB |
| **LoadBalancer** | Externe | NodePort + IP externe fournie par un contrôleur cloud/MetalLB | Production |
| **ExternalName** | Interne | CNAME DNS, aucun routage | Alias vers FQDN externe |

Un Service **sans selector** n'a pas d'EndpointSlice géré : on crée manuellement des EndpointSlices (ou endpoints via CRD) pour joindre des services externes, des bases de données ou des backends hors cluster.

### Flux d'un paquet vers un Service

```text
Pod client → DNS (CoreDNS) → ClusterIP 10.96.0.10
   → iptables/nftables/eBPF (kube-proxy ou CNI)
   → sélection aléatoire / hash d'un backend prêt
   → DNAT vers IP:port du Pod
   → routage vers le nœud du backend → CNI → Pod serveur
   → retour : conntrack inverse le NAT
```

Les règles sont **par nœud**. Un Service n'est donc pas un point de passage unique, ce qui évite le SPOF mais rend le diagnostic local au nœud et dépendant du datapath.

Le mot « virtuel » signifie qu'aucune interface, aucun processus et aucun serveur n'écoute sur l'adresse ClusterIP. Quand un Pod client envoie un paquet à `10.96.0.10:80`, le noyau du nœud ne trouve aucune route locale vers cette adresse : avant toute décision de routage, le point d'accrochage du datapath (chaîne `PREROUTING` en iptables/nftables, ou programme eBPF) reconnaît l'adresse et exécute un DNAT vers l'IP et le port d'un Pod backend sain. La table de routage route alors le paquet vers ce Pod, localement ou via le CNI, et conntrack conserve la traduction pour réécrire la réponse dans l'autre sens. C'est pour cela qu'un `ping` vers une ClusterIP ne donne rien d'utile : le Service n'est pas une machine, et ICMP n'est pas traduit comme TCP/UDP. C'est aussi pour cela qu'un pod qui appelle sa propre IP de Service peut nécessiter `hairpinMode` ou un traitement spécifique selon le CNI : le paquet sort, est DNATé vers un backend, parfois le Pod lui-même, et le retour doit être cohérent. Le client n'a donc jamais besoin de connaître les IPs des Pods, mais il dépend entièrement du datapath du nœud où il s'exécute : deux nœuds avec des règles désynchronisées peuvent produire un comportement différent pour le même Service.

### Selector, ports et EndpointSlices

```yaml
apiVersion: v1
kind: Service
metadata:
  name: web
  namespace: demo
spec:
  type: ClusterIP
  selector:
    app: web
  ports:
  - name: http
    port: 80
    targetPort: 8080
    protocol: TCP
```

- `port` : port du Service (celui que le client appelle).
- `targetPort` : port du conteneur (numéro ou nom de port du Pod).
- Le selector doit correspondre aux **labels** des Pods ; un `targetPort` erroné ne se voit que côté connexion.
- L'EndpointSlice contient les adresses IP, les ports, `ready`, `serving`, `terminating`, `nodeName`, `zone`. En Kubernetes récent, le contrôleur crée une EndpointSlice par tranche (100 endpoints par défaut).

**Lecture pas à pas du manifeste Service** :
1. `apiVersion: v1` / `kind: Service` : objet central, pas de CRD requise ; son contrôleur est intégré au control plane.
2. `metadata.namespace: demo` : un Service ne voit que les Pods **du même namespace** ; un selector identique dans un autre namespace ne matche pas.
3. `spec.type: ClusterIP` : adresse virtuelle interne. Changer en `LoadBalancer` ajoute une allocation externe (contrôleur cloud/MetalLB) sans changer le sélecteur.
4. `spec.selector: {app: web}` : filtre les Pods par labels. **Erreur de débutant** : oublier un label dans le Deployment crée un Service avec zéro endpoint, qui répond `connection refused` ou timeout sans message Kubernetes explicite.
5. `ports[].port: 80` : ce que le client appelle. `targetPort: 8080` : ce que le conteneur écoute. **Piège** : ces deux nombres peuvent différer légitimement ; vérifiez toujours l'EndpointSlice pour voir le port final.
6. **Vérification en trois commandes** : `get svc` (ClusterIP/ports), `get endpointslice -l kubernetes.io/service-name=web` (backends et `ready`), `exec ... curl` vers le Service puis vers un Pod directement pour séparer datapath et application.

> **En production / hedge fund**
> Un Service mal sélectionné peut passer les tests unitaires et échouer en production : le hedge fund perd l'accès à un flux de marché ou à un moteur de risque. Surveillez en continu `endpoints ready == 0` par Service critique (règle kube-state-metrics), et documentez pour chaque Service critique son propriétaire, son port `targetPort` et le contrat de disponibilité. En audit, la cartographie des Services et de leurs backends est une pièce de la segmentation : elle montre quels composants exposent quels ports et à qui.

```bash
kubectl -n demo get svc web -o wide
kubectl -n demo get endpointslices -l kubernetes.io/service-name=web -o wide
kubectl -n demo get endpointslice -l kubernetes.io/service-name=web -o yaml
kubectl -n demo get pod -l app=web --show-labels
```

Derrière ces commandes, le contrôleur d'EndpointSlice observe les Pods et le selector du Service, puis écrit les endpoints dans des tranches. Un Pod dont la readiness probe échoue reste dans l'EndpointSlice mais avec `ready: false` ; le datapath ne doit pas l'utiliser pour du nouveau trafic. Pendant un arrêt, le Pod peut passer `terminating: true` et `serving: true` puis `serving: false` selon la séquence de suppression : cela permet au kube-proxy/CNI de retirer progressivement le backend tout en laissant les connexions en cours se terminer. Le champ `targetPort` est résolu à partir du Pod, pas du Service : si le Service dit `targetPort: 8080` et que le conteneur écoute sur `80`, l'EndpointSlice contient `8080` et la connexion échoue au niveau TCP, même si le selector est bon. Un `port` nommé (`http`) suit le nom déclaré dans le conteneur et peut différer d'un Pod à l'autre ; en cas de doute, lisez l'EndpointSlice réel plutôt que le manifeste.

> **Piège**
> Des EndpointSlices existantes ne garantissent pas que le Service fonctionne : elles peuvent être `not ready`, pointer sur un mauvais port, ou être bloquées par une NetworkPolicy. Vérifiez les deux extrémités avec `curl` depuis un Pod et `kubectl exec` vers le Pod backend.

### Service headless et StatefulSet

`clusterIP: None` crée un Service **headless** : pas d'IP virtuelle, DNS renvoie directement les IP des Pods. Indispensable pour les StatefulSets qui ont besoin de noms stables (`web-0.web.demo.svc.cluster.local` pour le Pod 0 du StatefulSet `web` dans le namespace `demo`). Les enregistrements A/AAAA sont publiés pour les Pods prêts ; vérifiez `publishNotReadyAddresses` si vous voulez joindre les Pods non prêts.

Un client qui résout un Service headless reçoit plusieurs adresses et choisit lui-même un backend, souvent en essayant la première puis en basculant ; il n'y a pas de DNAT ni de répartition par kube-proxy. C'est à la fois la force (le client voit les instances, peut cibler une réplique précise ou implémenter sa propre logique) et la limite (pas de retrait automatique côté datapath, comportement dépendant du client et du cache DNS). Pour un StatefulSet, le Service headless donne un nom par Pod (`pod-0`, `pod-1`), ce qui permet aux membres d'un cluster applicatif de se découvrir individuellement ; le Service headless global permet, lui, d'obtenir la liste des réplicas. Le TTL DNS et la mise en cache comptent : après un scale-down, un client peut encore résoudre une IP disparue pendant quelques secondes.

### `externalTrafficPolicy`, `sessionAffinity`, `topology`

| Champ | Effet | Piège |
|---|---|---|
| `externalTrafficPolicy: Local` | Le trafic externe n'est envoyé qu'aux Pods du nœud qui reçoit | Préserve l'IP source, mais si aucun Pod local, perte ; nécessite un LB réparti |
| `externalTrafficPolicy: Cluster` | Peut router un nœud vers un Pod d'un autre nœud | Double saut, SNAT, IP source masquée |
| `sessionAffinity: ClientIP` | Sticky sessions par IP | Derrière un proxy, tous les clients ont la même IP ; `sessionAffinityConfig.timeoutSeconds` |
| `topologyKeys`/`internalTrafficPolicy: Local` | Priorise proximité nœud/zone | Déséquilibre possible si les Pods sont inégalement répartis |

`externalTrafficPolicy: Local` mérite un schéma mental précis : un paquet arrive sur le nœud par NodePort ou par l'IP LoadBalancer, est DNATé vers un backend. En mode `Cluster`, si le backend choisi est sur un autre nœud, le paquet est encapsulé ou routé, et le nœud d'entrée doit souvent SNATer pour que le retour revienne par lui ; le serveur voit alors l'IP du nœud, pas celle du client. En mode `Local`, seuls les Pods du nœud d'entrée sont candidats ; si aucun n'est prêt, le paquet est abandonné, mais l'IP source du client est préservée, ce qui est indispensable pour les logs, le rate-limiting ou certaines applications. Le compromis est donc entre disponibilité (répartir sur tous les nœuds) et fidélité de l'IP source. De la même manière, `internalTrafficPolicy: Local` évite un saut inter-nœuds pour le trafic interne mais peut diriger tout le trafic d'un nœud vers un seul Pod local, d'où un déséquilibre si les réplicas ne sont pas répartis. Ces champs se combinent avec la topologie des nœuds : vérifiez toujours où sont réellement les Pods avant de les activer.

## 2.2 kube-proxy et les datapaths alternatifs

### Modes de kube-proxy

| Mode | Fonctionnement | Forces | Limites |
|---|---|---|---|
| **iptables** | Chaînes `KUBE-SERVICES`, `KUBE-SVC-*`, `KUBE-SEP-*` ; sélection aléatoire | Répandu, facile à inspecter | Recalcul complet des règles, latence à grande échelle |
| **nftables** | Règles nft, moins de recalculs | Moderne, performances | Disponibilité selon version/distribution |
| **IPVS** | Table de virtual servers dans le noyau | Performances, algorithmes (rr, lc, sh) | Conntrack, règles ipset, débogage spécifique |
| **eBPF (CNI)** | Remplace kube-proxy (Cilium) | Performances, observabilité, DSR possible | Dépend du CNI et du noyau, moindre lisibilité iptables |
| **Sans kube-proxy (nftables/eBPF)** | Kube-proxy supprimé au profit du CNI ou de nftables intégré | Moins de composants | Diagnostic différent, vérifier la compatibilité |

Le choix se voit dans la ConfigMap `kube-proxy`, les arguments du DaemonSet, ou l'absence de kube-proxy avec `cilium-config: kube-proxy-replacement: true` (selon version).

```bash
kubectl -n kube-system get cm kube-proxy -o yaml | grep -E 'mode:|scheduler:|strictARP'
kubectl -n kube-system get ds kube-proxy -o yaml | grep -A3 -- '--proxy-mode'
sudo iptables -t nat -S KUBE-SERVICES | head -30
sudo ipvsadm -Ln 2>/dev/null | head -30
sudo nft list chain ip nat KUBE-SERVICES 2>/dev/null | head -30
kubectl -n kube-system exec ds/cilium -- cilium service list 2>/dev/null | head
```

### Lire les règles iptables sans se noyer

```bash
SVC_IP=$(kubectl -n demo get svc web -o jsonpath='{.spec.clusterIP}')
sudo iptables-save -t nat | grep -n "$SVC_IP"
# Exemple de chaîne KUBE-SVC-xxxx : elle renvoie vers des KUBE-SEP-xxxx
sudo iptables -t nat -L KUBE-SVC-xxxx -n -v
```

Chaque `KUBE-SVC` contient une probabilité (`--probability`) puis des sauts vers les `KUBE-SEP` ; chaque `KUBE-SEP` fait le DNAT vers IP:port et le MASQUERADE pour le trafic nodeport/loadbalancer selon le cas. Les compteurs `pkts` révèlent si une règle est atteinte.

**Lecture pas à pas des commandes** :
- `SVC_IP=$(... jsonpath='{.spec.clusterIP}')` : récupère l'adresse virtuelle réelle, jamais codée en dur (elle peut changer à la recréation).
- `iptables-save -t nat | grep -n "$SVC_IP"` : trouve la chaîne `KUBE-SERVICES` qui contient la correspondance `ClusterIP:port → KUBE-SVC-xxxx`. **Sortie attendue** : une ligne `-A KUBE-SERVICES -d 10.96.x.y/32 -p tcp --dport 80 -j KUBE-SVC-xxxx`.
- `iptables -t nat -L KUBE-SVC-xxxx -n -v` : affiche les branches de répartition et leurs compteurs. **Piège** : si les compteurs sont tous à zéro alors qu'un client envoie du trafic, votre client n'atteint pas ce nœud (ou le datapath est eBPF et les chaînes ne sont pas utilisées).
- **Vérification croisée** : `conntrack -L -p tcp --orig-port-dst 80` doit montrer la traduction vers l'IP d'un Pod prêt de l'EndpointSlice.

> **Erreur de débutant**
> Tester un Service avec `ping <ClusterIP>` ne prouve rien : ICMP n'est pas DNATé comme TCP/UDP, et la ClusterIP n'est pas une interface. Utilisez `curl`/`nc` sur le bon port, et comparez avec l'IP d'un Pod backend pour savoir si le problème est le Service ou le backend.

La lecture d'une chaîne `KUBE-SVC-xxxx` suit toujours le même motif : pour N backends, la première règle saute vers le premier `KUBE-SEP` avec une probabilité de `1/N`, la deuxième vers le suivant avec `1/(N-1)`, et la dernière est un saut inconditionnel. Ce tirage en cascade donne une répartition uniforme sans table de hachage ; il explique pourquoi l'ordre des endpoints change à chaque resynchronisation et pourquoi une capture peut montrer des flux répartis différemment après un redémarrage de kube-proxy. En mode iptables, kube-proxy recalcule l'ensemble des chaînes à chaque changement de Service ou d'EndpointSlice : sur un cluster avec des milliers de Services, ce recalcul coûte du CPU et crée une fenêtre où les règles ne sont pas encore à jour. La commande `iptables -t nat -L KUBE-SVC-xxxx -n -v` affiche les compteurs `pkts`/`bytes` par branche : si une branche reste à zéro alors que le Service reçoit du trafic, la règle n'est jamais atteinte ou le backend n'est pas sélectionné. Attention au sens : les compteurs sont remis à zéro au redémarrage ou à la réécriture des chaînes, donc ne concluez pas d'un compteur nul ancien sans vérifier l'activité récente. En mode IPVS, `ipvsadm -Ln` montre les virtual servers et leurs destinations avec les poids et l'algorithme ; la logique est dans le noyau, mais conntrack reste nécessaire pour les flux. En mode eBPF, ces chaînes peuvent être absentes ou vides : ne cherchez pas `KUBE-SVC` et utilisez les commandes du CNI (`cilium service list`, cartes BPF) à la place.

### kube-proxy « sans règles » et DSR

Avec eBPF et certains modes (DSR, Maglev), le retour peut ne pas passer par le nœud d'entrée et l'IP source peut être conservée. Les captures naïves sur le nœud d'entrée peuvent donc montrer un trafic asymétrique. En examen, vérifiez le mode du CNI et ne concluez pas à une panne à partir d'une seule capture.

## 2.3 DNS dans Kubernetes

CoreDNS tourne comme Deployment dans `kube-system`, exposé par un Service `kube-dns` (ClusterIP, souvent `10.96.0.10`). Le `kubelet` injecte dans chaque Pod `/etc/resolv.conf` :

```text
nameserver 10.96.0.10
search demo.svc.cluster.local svc.cluster.local cluster.local
options ndots:5
```

Ainsi `web` devient `web.demo.svc.cluster.local`, `web.demo` est essayé, etc. `ndots:5` signifie que tout nom avec moins de cinq points est d'abord essayé avec chaque suffixe de recherche, puis en absolu : un FQDN externe comme `api.exemple.com` (3 points) génère des requêtes `api.exemple.com.demo.svc.cluster.local`, etc., avant la requête correcte. C'est une source fréquente de latence et de charge.

Déroulons une requête `curl http://web:8080` depuis un Pod du namespace `demo`. Le résolveur lit `/etc/resolv.conf`, compte les points du nom `web` (zéro, donc moins de cinq) et interroge successivement `web.demo.svc.cluster.local`, `web.svc.cluster.local`, `web.cluster.local`, puis `web.` si aucun résultat n'est trouvé. Chaque essai est une requête DNS distincte, souvent en UDP ; les premiers peuvent retourner `NXDOMAIN` et le dernier aboutir, ou le client peut s'arrêter dès qu'une réponse positive arrive. Avec `dig web`, la trace montre les interrogations successives ; avec `getent hosts web`, on voit seulement le résultat final. Pour un nom externe comme `api.exemple.com`, le résolveur fait la même chose avec les suffixes du cluster avant d'envoyer le nom absolu vers le `forward` de CoreDNS : d'où des `NXDOMAIN` normaux dans les métriques et une latence accrue si le cache est froid. Les parades sont connues : utiliser un point final (`api.exemple.com.`), réduire `ndots` via `dnsConfig` pour les Pods concernés, ou configurer un `stubDomains`/`forward` ciblé. Attention toutefois : baisser `ndots` globalement change la résolution des noms courts internes, qui peuvent alors partir en absolu avant d'essayer les suffixes du cluster. Mesurez avec `dig` et les logs CoreDNS plutôt que de modifier `ndots` à l'aveugle.

### Types d'enregistrements

| Nom | Type | Cas |
|---|---|---|
| `web.demo.svc.cluster.local` | A/AAAA | ClusterIP du Service |
| `web.demo.svc` | A | Raccourci via search |
| `web.demo.svc.cluster.local` (headless) | A/AAAA multiples | IP des Pods prêts |
| `pod-0.web.demo.svc.cluster.local` | A | Pod individuel (StatefulSet) |
| `_http._tcp.web.demo.svc.cluster.local` | SRV | Port nommé et cible |
| `<ip>.in-addr.arpa` | PTR | Résolution inverse (si activée) |

### CoreDNS : configuration et plugins

```bash
kubectl -n kube-system get cm coredns -o yaml
kubectl -n kube-system get pods -l k8s-app=kube-dns -o wide
kubectl -n kube-system logs deploy/coredns --tail=100
kubectl -n kube-system describe pod -l k8s-app=kube-dns
```

Extrait typique du `Corefile` :

```text
.:53 {
    errors
    health
    ready
    kubernetes cluster.local in-addr.arpa ip6.arpa {
        pods insecure
        fallthrough in-addr.arpa ip6.arpa
    }
    forward . /etc/resolv.conf
    cache 30
    loop
    reload
    loadbalance
}
```

- `kubernetes` répond pour les zones du cluster ; `pods insecure` autorise la résolution des IP de Pods.
- `forward` envoie le reste vers les résolveurs du nœud ; si ceux-ci sont injoignables, les noms externes échouent même si le DNS interne fonctionne.
- `cache`, `loop`, `loadbalance` sont des plugins ; un fichier invalide empêche CoreDNS de démarrer (CrashLoopBackOff).
- Le Service `kube-dns` doit avoir des EndpointSlices prêts. Un CoreDNS qui répond mais dont les requêtes vers les Pods échouent indique souvent une politique réseau ou un problème réseau général.

Le `Corefile` se lit comme une chaîne de plugins : pour une requête dans un bloc serveur, chaque plugin est appelé dans l'ordre. `errors` journalise les échecs, `health`/`ready` exposent l'état, `kubernetes` répond pour les zones du cluster et, s'il ne connaît pas le nom, `fallthrough` laisse passer vers le plugin suivant. `forward` envoie alors la requête vers les résolveurs du nœud ou de l'amont configuré. `cache 30` conserve les réponses trente secondes, ce qui réduit la charge mais peut masquer un changement pendant ce délai ; `loop` détecte les boucles de requêtes (un CoreDNS qui se renvoie à lui-même), et `reload` recharge le Corefile sans redémarrer le Pod. Un `forward` qui pointe vers `/etc/resolv.conf` hérite des résolveurs du nœud : dans un conteneur CoreDNS, ce fichier est celui du Pod, pas nécessairement celui de l'hôte, et une politique ou un mauvais DNS amont peut casser uniquement les noms externes. Activez les logs (`log` ou l'observabilité) avec parcimonie : en production, journaliser chaque requête coûte cher en CPU et en stockage, mais c'est invaluable pendant un diagnostic ciblé. Vérifiez aussi que le Service `kube-dns` a bien des EndpointSlices prêts : si le Service existe mais n'a aucun endpoint, les requêtes partent dans le vide et les clients voient des timeouts plutôt qu'un `NXDOMAIN`.

```bash
kubectl run dnstest --rm -it --image=ghcr.io/nicolaka/netshoot --restart=Never -- \
  dig +short web.demo.svc.cluster.local
kubectl run dnstest --rm -it --image=ghcr.io/nicolaka/netshoot --restart=Never -- \
  dig @10.96.0.10 web.demo.svc.cluster.local
kubectl run dnstest --rm -it --image=ghcr.io/nicolaka/netshoot --restart=Never -- \
  nslookup kubernetes.default.svc.cluster.local
```

### NodeLocal DNSCache et résolution des nœuds

NodeLocal DNSCache déploie un agent DNS par nœud (DaemonSet, IP link-local `169.254.20.10` ou une IP dédiée) et configure le kubelet pour que les Pods l'utilisent. Avantages : moins de connexions UDP vers CoreDNS, cache local, latence réduite, résilience. Vérifiez `clusterDNS` du kubelet et la présence éventuelle d'un `dnsConfig`/`dnsPolicy` au niveau du Pod.

```bash
kubectl -n kube-system get ds node-local-dns
kubectl -n kube-system get cm node-local-dns -o yaml | head -40
kubectl get pod web -o jsonpath='{.spec.dnsPolicy} {.spec.dnsConfig}{"\n"}'
```

`dnsPolicy: ClusterFirst` (défaut) utilise le DNS cluster avec les search paths ; `Default` utilise le DNS du nœud ; `ClusterFirstWithHostNet` est requis pour les Pods `hostNetwork` ; `None` exige `dnsConfig` explicite.

NodeLocal DNSCache résout plusieurs problèmes à la fois : il déplace le cache et la première requête sur le nœud, réduit le nombre de connexions UDP vers les Pods CoreDNS et stabilise la latence. Le DaemonSet écoute sur une IP locale du nœud (`169.254.20.10`), et kubelet configure `clusterDNS` pour que les Pods l'utilisent ; l'agent transmet les requêtes internes au DNS du cluster et les requêtes externes à l'amont. Vérifiez que l'agent est prêt sur chaque nœud et que `/etc/resolv.conf` du Pod pointe bien vers cette IP ; si `clusterDNS` n'a pas été modifié, les Pods continuent d'aller directement à CoreDNS et le cache n'est jamais utilisé. En cas de panne de l'agent, les Pods du nœud peuvent perdre tout le DNS : surveillez ses redémarrages comme un composant critique, pas comme un simple cache.

### Diagnostic DNS en quatre questions

1. Le Pod a-t-il un `dnsPolicy`/`dnsConfig` correct et `/etc/resolv.conf` cohérent ?
2. Le Service `kube-dns` a-t-il des EndpointSlices prêts ?
3. CoreDNS répond-il sur son ClusterIP (depuis le Pod) et journalise-t-il des erreurs ?
4. La requête sort-elle (capture UDP/TCP 53) et la réponse revient-elle ? Une politique bloquant le port 53 est un classique.

```bash
kubectl exec -n demo deploy/client -- cat /etc/resolv.conf
kubectl exec -n demo deploy/client -- dig +time=2 +tries=1 web.demo.svc.cluster.local
kubectl exec -n demo deploy/client -- dig +tcp web.demo.svc.cluster.local
sudo tcpdump -ni any 'udp port 53 or tcp port 53' -c 20
```

Si `dig` fonctionne par IP de serveur mais pas par nom configuré, suspectez `/etc/resolv.conf`, `ndots`/search ou le cache. Si UDP 53 échoue alors que TCP 53 réussit, pensez à une taille de réponse ou à une politique qui ne permet que TCP. En production, utilisez `dig +tcp` pour discriminer.

**Lecture pas à pas des quatre commandes de diagnostic** :
- `cat /etc/resolv.conf` : vérifie le `nameserver` (CoreDNS ou NodeLocal), les `search` et `ndots`. Un `nameserver` qui n'est pas l'IP attendue suffit à tout expliquer.
- `dig +time=2 +tries=1 web.demo.svc.cluster.local` : force un délai court et une seule tentative pour distinguer erreur (`NXDOMAIN`, `SERVFAIL`) et timeout (paquet perdu). **Sortie attendue** : `status: NOERROR` avec une section `ANSWER` contenant la ClusterIP.
- `dig +tcp ...` : discrimine un blocage UDP 53 (fréquent dans les NetworkPolicies) d'un problème de taille de réponse (UDP tronqué, `TC` bit).
- `tcpdump -ni any 'udp port 53 or tcp port 53'` : montre si la requête part, si la réponse revient, et de quelle IP. **Piège** : sur un nœud avec NodeLocal, le trafic peut être local et ne jamais apparaître sur l'interface physique ; capturez aussi `lo` ou l'interface link-local.

> **En production / hedge fund**
> Une panne DNS peut ressembler à une panne réseau ou applicative et toucher simultanément tous les services (résolution des contreparties, des API de marché, des dépôts d'artefacts). Documentez un runbook DNS distinct (résoudre par IP, vérifier CoreDNS et NodeLocal, basculer `ndots`), surveillez la latence p99 DNS et les `SERVFAIL`/`NXDOMAIN` anormaux, et séparez les résolveurs internes et externes pour que la compromission d'un domaine externe ne pollue pas les noms internes (`ndots` et `search` sont aussi une surface de sécurité : un nom court peut être résolu par un domaine externe si la recherche échoue).

## 2.4 Gateway API : exposer du L4 et du L7

Gateway API remplace progressivement Ingress avec des rôles séparés et des ressources extensibles. Trois acteurs :

- **Auteur d'infrastructure** : `GatewayClass` (qui contrôle : Envoy Gateway, Cilium, NGINX, Traefik, etc.).
- **Opérateur de cluster** : `Gateway` (adresses d'écoute, ports, protocoles, certificats TLS, namespaces autorisés).
- **Développeur d'application** : `HTTPRoute`, `GRPCRoute`, `TCPRoute`, `UDPRoute`, `TLSRoute` (règles de routage et filtres).

Cette séparation est la vraie différence avec Ingress : le Gateway est un objet partagé qui appartient à l'infrastructure, et les routes sont des objets applicatifs qui s'y attachent. Le contrôleur de Gateway (Envoy Gateway, Cilium, NGINX, Traefik…) surveille ces objets et programme son dataplane. Concrètement, il choisit un pod/Service pour le Gateway, écrit les listeners dans sa configuration, puis pour chaque HTTPRoute valide il ajoute les règles de routage. Les objets Kubernetes ne font pas le trafic : ce sont les `status` et les conditions qui disent si le contrôleur a accepté la ressource et si le datapath est prêt. Un `Gateway` peut exister sans adresse si le service d'infrastructure n'a pas encore été créé, et une `HTTPRoute` peut être `Accepted` par un listener tout en ayant `ResolvedRefs: False` à cause d'un backend introuvable. Lisez toujours les conditions dans l'ordre : le Gateway d'abord (listener accepté, adresse), puis la route (attachée au bon parent, références résolues), puis le backend (Service, endpoints, port).

### Vérifier le contrôleur et les CRD

```bash
kubectl get gatewayclasses
kubectl get crd | grep -E 'gateway.networking.k8s.io'
kubectl get pods -A | grep -Ei 'envoy|gateway|nginx|traefik|cilium'
kubectl explain gateway.spec --recursive | head -80
```

Les versions des CRD et des champs varient (v1, v1beta1, v1alpha2 selon les ressources et les versions). En examen, lisez les `apiVersion` installées dans le cluster ; ne recopiez pas un exemple trouvé en ligne sans l'adapter.

### Gateway et HTTPRoute

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: web-gw
  namespace: demo
spec:
  gatewayClassName: envoy-gateway
  listeners:
  - name: http
    protocol: HTTP
    port: 80
    allowedRoutes:
      namespaces:
        from: Same
---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: web-route
  namespace: demo
spec:
  parentRefs:
  - name: web-gw
  hostnames:
  - web.example.com
  rules:
  - matches:
    - path:
        type: PathPrefix
        value: /
    backendRefs:
    - name: web
      port: 80
```

Après application :

```bash
kubectl get gateway -n demo -o yaml | grep -A12 status
kubectl get httproute -n demo -o yaml | grep -A20 status
kubectl get svc -n demo | grep -i web-gw
```

Un `Gateway` `Programmed: True` signifie que le contrôleur a configuré le datapath. Pour un `HTTPRoute`, vérifiez `Accepted` et `ResolvedRefs` dans les conditions ; une `backendRef` vers un Service inexistant donne `ResolvedRefs: False`.

**Lecture pas à pas du couple Gateway/HTTPRoute** :
1. `Gateway.spec.gatewayClassName` : désigne le contrôleur (`GatewayClass`). Si la classe n'existe pas ou n'est pas `Accepted`, le Gateway reste sans adresse.
2. `listeners[].protocol/port` : ce que le contrôleur écoute réellement (et le port du Service d'infrastructure généré). `allowedRoutes.namespaces.from: Same` limite les routes au namespace du Gateway, c'est un contrôle de sécurité : un autre namespace ne peut pas détourner le listener.
3. `HTTPRoute.spec.parentRefs`: rattache la route au Gateway. Sans `sectionName`, la route peut s'attacher à n'importe quel listener compatible ; précisez-le si plusieurs listeners coexistent (HTTP/HTTPS).
4. `hostnames` : filtre sur l'en-tête `Host`/SNI. **Piège** : un hôte absent ou mal orthographié produit un `404` du contrôleur, pas une erreur d'attache.
5. `matches` : règles de routage (préfixe, en-tête, méthode). L'ordre et la spécificité comptent selon l'implémentation ; testez le chemin réel.
6. `backendRefs` : Service cible **dans le même namespace** (sauf ReferenceGrant explicite). Vérifiez `port` et l'existence du Service.
7. **Diagnostic** : `kubectl get gateway,httproute -n demo -o wide` puis `describe` pour les conditions ; en cas de TLS, vérifiez le Secret, la chaîne de certification et le SNI. Les logs du contrôleur (Envoy/NGINX/Cilium) montrent la requête réellement routée.

> **À savoir expliquer**
> « Un objet Gateway `Accepted` ne garantit pas que le trafic passe : il faut vérifier `Programmed` côté contrôleur, `Accepted`/`ResolvedRefs` côté route, puis un test HTTP réel avec le bon en-tête `Host` et le bon SNI. La Gateway API sépare l'infrastructure (Gateway) des routes applicatives (HTTPRoute) pour appliquer le moindre privilège : l'équipe infra possède le listener et le certificat, l'équipe applicative ne possède que sa route. »

Le parcours d'une requête HTTP montre l'ordre des vérifications. Le client se connecte à l'adresse du Gateway (un Service de type LoadBalancer ou NodePort), le proxy écoute sur le port du listener, choisit un listener en fonction du port et du SNI ou de l'en-tête `Host`, puis cherche une HTTPRoute attachée à ce parent dont l'hôte et le chemin correspondent. Si plusieurs routes correspondent, la plus spécifique l'emporte ; si aucune ne correspond, le proxy renvoie généralement 404. Ensuite il applique les filtres (redirection, réécriture, en-têtes), sélectionne un backendRef et répartit selon `weight`, puis ouvre une connexion vers l'IP du Pod backend via le Service (donc via le DNS/ClusterIP ou une résolution directe selon le contrôleur). Un 503 signifie souvent que le listener a accepté la route mais qu'aucun backend sain n'est disponible, ou que le Service n'a pas d'endpoint ; un 404 indique plutôt qu'aucune route ne correspond à l'hôte ou au chemin ; une erreur TLS se situe avant le routage HTTP. Distinguer ces trois familles d'erreurs évite de modifier la mauvaise ressource.

### Namespaces et ReferenceGrant

Par défaut, une route ne peut référencer que des backends de son namespace. Pour qu'une route du namespace `app` pointe vers un Service du namespace `backend`, créez un `ReferenceGrant` dans le **namespace cible** (celui du Service) :

```yaml
apiVersion: gateway.networking.k8s.io/v1beta1
kind: ReferenceGrant
metadata:
  name: allow-app-routes
  namespace: backend
spec:
  from:
  - group: gateway.networking.k8s.io
    kind: HTTPRoute
    namespace: app
  to:
  - group: ""
    kind: Service
```

Le `Gateway` peut aussi autoriser les routes d'autres namespaces via `listeners[].allowedRoutes.namespaces.from: All` ou `Selector`. Sans autorisation, la route reste `Accepted: False` avec une raison `NotAllowedByListeners` ou `RefNotPermitted`.

Cette règle répond à un besoin de sécurité concret : sans elle, un namespace applicatif pourrait créer une route qui capture le trafic d'un autre namespace ou qui pointe vers un Service auquel il n'a pas accès, simplement en le référençant. Le `ReferenceGrant` est donc asymétrique : il est créé dans le namespace qui expose la ressource cible (le propriétaire du Service décide), et il autorise un `from` précis (le groupe, le kind et le namespace de la route). Un `ReferenceGrant` qui autorise `HTTPRoute` depuis `app` ne couvre ni `GRPCRoute`, ni un autre namespace ; il faut l'écrire explicitement. Vérifiez aussi que le Gateway autorise les routes de ce namespace via `allowedRoutes` : les deux contrôles sont indépendants et doivent être satisfaits. En cas de refus, `describe httproute` affiche la raison exacte (`RefNotPermitted`, `NotAllowedByListeners`, `InvalidBackendRef`), ce qui indique s'il faut corriger le Grant ou le listener.

### TLS, redirection et filtres

Pour HTTPS, le contrôleur a besoin d'un certificat, typiquement un Secret TLS dans le namespace du Gateway (ou un mécanisme de certificat automatique comme cert-manager). Un Gateway peut terminer TLS puis rediriger HTTP vers HTTPS via un second listener et un filtre `RequestRedirect` sur une route HTTP.

```yaml
# Extrait HTTPRoute : redirection globale
rules:
- filters:
  - type: RequestRedirect
    requestRedirect:
      scheme: https
      statusCode: 301
```

Les filtres `RequestHeaderModifier`, `ResponseHeaderModifier`, `URLRewrite`, `RequestMirror` (selon version) modifient le trafic ; les matches peuvent porter sur path, headers, query params, méthode. Les poids `weight` dans `backendRefs` répartissent un pourcentage vers plusieurs Services (utile pour un canary). Pour gRPC, `GRPCRoute` remplace les astuces de path. Pour les protocoles non HTTP, `TCPRoute`/`UDPRoute`/`TLSRoute` existent selon les CRD et le support du contrôleur ; ils ne sont pas portables partout.

Deux points pratiques reviennent à l'examen. D'abord, le TLS du listener et le TLS vers le backend sont deux choses distinctes : terminer TLS au Gateway protège client→Gateway, mais la connexion Gateway→Pod peut être en clair ; pour la chiffrer et vérifier l'identité du backend, il faut `BackendTLSPolicy` et un certificat valide côté Pod (module 4). Ensuite, le canary par `weight` ne garantit pas la cohérence de session : si un même client change de backend entre deux requêtes, les caches et les états applicatifs peuvent diverger ; pour un flux à état, combinez poids et affinité ou envoyez un en-tête de routage. Les filtres de redirection doivent être testés sur les deux listeners : un HTTPRoute qui redirige tout vers HTTPS alors que le listener HTTPS n'a pas de route correspondante crée une boucle ou une 404 permanente. Enfin, les `parentRefs` peuvent inclure un `sectionName` pour n'attacher la route qu'à un listener précis ; sans cela, une route peut s'attacher à tous les listeners du Gateway dont l'hôte correspond, ce qui surprend quand un Gateway sert plusieurs sites.

### Bonnes pratiques Gateway API

- Un `Gateway` par périmètre de sécurité (interne/externe, TLS distinct), pas un Gateway géant fourre-tout.
- Certificats dans le namespace du Gateway ; les routes n'ont pas à manipuler les clés.
- `allowedRoutes` restrictif ; `ReferenceGrant` explicite pour les backends inter-namespaces.
- Toujours vérifier `status` et les conditions ; un objet `kubectl get` « présent » n'est pas un routage opérationnel.
- Attention aux redirections infinies : un HTTPRoute qui redirige `/` vers HTTPS et un listener HTTPS qui n'a pas de route valide donne une boucle ou une page d'erreur.
- L'IP externe du Gateway peut être dans le `status.addresses` ou nécessiter un LoadBalancer/MetalLB/NodePort selon l'environnement.

## 2.5 Méthode de diagnostic Service et DNS

### Service

1. **Sélection** : `kubectl get pod -l <selector> --show-labels` et EndpointSlices. Zéro endpoint = mauvais selector/labels ou Pods non prêts.
2. **Ports** : `port`/`targetPort`, nom de port, container qui écoute réellement (`ss -lntp` dans le Pod).
3. **Règles du nœud** : kube-proxy présent, mode, règles pour le ClusterIP, compteurs.
4. **Politique réseau** : autorise-t-elle le trafic client → Pod backend sur le port cible ? Le trafic sortant du client et l'entrant du serveur.
5. **Datapath** : règles iptables/eBPF, conntrack, asymétrie, MTU.
6. **DNS** : si le nom échoue mais l'IP du Service fonctionne, tout ce qui précède est probablement bon.

```bash
kubectl -n demo get svc,endpointslices,pods -o wide
kubectl -n demo describe svc web
kubectl -n demo get pod -l app=web -o custom-columns=NAME:.metadata.name,IP:.status.podIP,READY:.status.containerStatuses[0].ready
kubectl -n demo exec client -- getent hosts web.demo.svc.cluster.local
kubectl -n demo exec client -- curl -v --max-time 3 http://web.demo.svc.cluster.local
```

### DNS

1. `/etc/resolv.conf` du Pod : nameserver, search, options, `ndots`.
2. `kube-dns` a des endpoints et CoreDNS est prêt.
3. Réponse directe sur le ClusterIP du DNS.
4. Requêtes reçues par CoreDNS et logs.
5. Requêtes externes (`forward`) et résolveurs du nœud.
6. Politiques réseau et éventuel cache par nœud.

> **À l'examen**
> Si un Service ne répond pas, testez l'IP du Pod backend avant le Service. Cela sépare en un test la couche Pod/CNI/politique de la couche Service/DNS. Si le Pod répond et le Service non : EndpointSlice, port, règles, politique. Si le nom échoue et l'IP fonctionne : DNS.

## 2.6 TP 2 : Publier une application, DNS et Gateway API

**Objectif** : déployer une application, diagnostiquer un Service, corriger le DNS et exposer via Gateway API.
**Durée** : 1 h 30. **Cluster** : lab 2 nœuds avec un contrôleur Gateway API disponible (sinon installez-en un dans le lab ou limitez-vous à la partie A).

### Partie A : Services et DNS

1. Déployez :

```bash
kubectl create ns tp2
kubectl -n tp2 create deployment web --image=nginx:1.27-alpine --replicas=3
kubectl -n tp2 expose deployment web --name=web --port=80 --target-port=80
kubectl -n tp2 run client --image=ghcr.io/nicolaka/netshoot --command -- sleep 3600
```

2. Vérifiez Service, EndpointSlices et connectivité :

```bash
kubectl -n tp2 get svc web -o wide
kubectl -n tp2 get endpointslice -l kubernetes.io/service-name=web -o wide
kubectl -n tp2 exec client -- curl -sI http://web.tp2.svc.cluster.local
kubectl -n tp2 exec client -- dig +short web.tp2.svc.cluster.local
```

3. **Panne 1** : modifiez le selector du Service pour qu'il ne corresponde plus à aucun Pod (`kubectl -n tp2 patch svc web -p '{"spec":{"selector":{"app":"broken"}}}'`). Observez EndpointSlices et le comportement de `curl`. Expliquez pourquoi la connexion expire ou est refusée selon le datapath. Corrigez.

4. **Panne 2** : modifiez le `targetPort` vers un port fermé. Vérifiez l'écoute réelle dans un Pod. Corrigez.

5. **Panne 3** : créez une NetworkPolicy qui refuse tout le trafic entrant vers les Pods web, testez, puis autorisez uniquement le namespace `tp2` sur TCP 80. Vérifiez que `client` (même namespace) fonctionne et qu'un Pod d'un autre namespace échoue.

6. **DNS** : créez un Pod avec `dnsPolicy: None` et une configuration volontairement incorrecte ; observez. Puis créez un Service headless pour le Deployment et comparez `dig` avant/après suppression des Pods.

```bash
kubectl -n tp2 get pod -l app=web -o wide
kubectl -n tp2 get ingress
```

7. Observez le Corefile et les logs CoreDNS autour de vos requêtes :

```bash
kubectl -n kube-system get cm coredns -o yaml | grep -A20 Corefile
kubectl -n kube-system logs deploy/coredns --tail=30
```

### Partie B : Gateway API

8. Créez un Gateway et une HTTPRoute vers le Service `web` comme dans la partie théorique. Utilisez la `gatewayClassName` réellement installée.

9. Vérifiez `status` du Gateway et de la route, puis testez avec l'adresse fournie par le contrôleur (port-forward ou IP du Service du contrôleur si nécessaire).

```bash
kubectl -n tp2 get gateway,httproute -o wide
kubectl -n tp2 get httproute web-route -o yaml | grep -A25 status
SVC=$(kubectl -n tp2 get svc -l gateway.networking.k8s.io/gateway-name=web-gw -o jsonpath='{.items[0].metadata.name}' 2>/dev/null); echo "$SVC"
# Adapter selon le contrôleur : kubectl -n tp2 port-forward svc/<svc-du-gateway> 8080:80
curl -sI -H 'Host: web.example.com' http://127.0.0.1:8080/
```

10. Ajoutez une route vers un Service inexistant et observez la condition `ResolvedRefs`. Corrigez. Ajoutez un filtre de redirection HTTP→HTTPS et expliquez ce qui se passe avec un certificat absent.

11. Supprimez le namespace du TP et vérifiez que rien d'essentiel n'a été laissé dans `kube-system`.

### Critères de réussite

- [ ] Vous savez expliquer le chemin DNS → ClusterIP → EndpointSlice → Pod.
- [ ] Vous avez reproduit et corrigé un Service sans endpoints et un mauvais `targetPort`.
- [ ] Vous avez distingué une panne DNS d'une panne Service.
- [ ] Vous avez créé un Gateway et une HTTPRoute, lu leurs conditions et corrigé une référence invalide.
- [ ] Vous avez compris l'effet d'une NetworkPolicy sur la chaîne DNS et Service.

## 2.7 Quiz

1. Pourquoi un Service clusterIP est-il considéré comme virtuel ? Que se passe-t-il si kube-proxy ne tourne pas et que le CNI ne fait pas d'eBPF ?
2. Qu'est-ce qu'un EndpointSlice et quels champs indiquent qu'un backend est utilisable ?
3. Expliquez l'effet de `ndots:5` sur une requête vers `api.exemple.com` et comment l'atténuer.
4. Quelle différence entre `internalTrafficPolicy: Local` et `externalTrafficPolicy: Local` ?
5. Pourquoi un Service headless est-il nécessaire pour un StatefulSet ?
6. Un `HTTPRoute` est `Accepted: True` mais le trafic renvoie une 503. Que vérifiez-vous ?
7. Quel est le rôle d'un `ReferenceGrant` et dans quel namespace est-il créé ?

<details>
<summary>Réponses</summary>

1. Aucune interface ne porte le ClusterIP ; les paquets sont interceptés et DNATés par les règles d'un nœud (kube-proxy ou CNI). Sans règles ni eBPF, le nœud ne sait pas router le ClusterIP et les connexions échouent (souvent timeout ou ICMP unreachable).
2. Un objet discovery.k8s.io/v1 qui regroupe des endpoints (IP, port, node, zone) pour un Service. Un backend sain est `ready: true` ; `serving`/`terminating` précisent l'état pendant l'arrêt.
3. Le résolveur essaie d'abord chaque suffixe de recherche pour un nom qui contient moins de cinq points, générant des requêtes inutiles avant le nom absolu. Atténuation : utiliser un FQDN avec point final, configurer `ndots:2`, ou un stub domain/forward ciblé.
4. `internalTrafficPolicy` s'applique au trafic Pod→Service et privilégie les Pods du nœud du client ; `externalTrafficPolicy` s'applique au trafic externe entrant sur un nœud NodePort/LoadBalancer et décide s'il peut être envoyé à un Pod d'un autre nœud.
5. Le Service headless ne fournit pas d'IP virtuelle et publie les A/AAAA des Pods, permettant des noms stables et la découverte individuelle des instances.
6. `ResolvedRefs`, existence du Service et de ses endpoints, bons ports, politique réseau, TLS/backend protocol, et statut du contrôleur Gateway.
7. Il autorise une ressource (par exemple un HTTPRoute d'un namespace) à référencer une ressource (Service) d'un autre namespace. Il est créé dans le namespace de la ressource cible.
</details>
<!-- DETAIL:FIN -->
