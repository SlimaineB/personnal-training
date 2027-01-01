# Module 3 : Gestion avancée du trafic

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Le troisième module s'intéresse aux flux qui ne ressemblent pas à du HTTP court : inférence de modèles de langage, échanges de routes avec le réseau physique, sorties contrôlées et communication entre clusters. Le fil conducteur est le même : le trafic réel ne suit pas toujours l'intention de l'objet, et il faut vérifier la route, le retour et la source observée de l'extérieur.

## 2. L'intuition

> **À retenir** : Le trafic LLM est long, streamé et coûteux : le buffering, les timeouts courts et les retries automatiques sont des pannes silencieuses. Le KV cache justifie une affinité raisonnée, pas une répartition aveugle. En BGP, session, filtre, annonce et route de retour sont quatre contrôles distincts ; MetalLB L2 est simple mais centralise, BGP répartit mais dépend de la convergence. Une egress gateway fixe l'IP source et audit la sortie, à condition que le CNI applique réellement la politique et que le trafic ne puisse pas la contourner. En multi-cluster, l'API de découverte ne remplace pas le connecteur, et des CIDR qui se chevauchent ruinent tout.

## 3. La construction mentale

![Carte du chapitre : Module 3 : Gestion avancée du trafic](assets/parcours/03-traffic-management.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **Trafic LLM et charges streamées**
- **BGP et MetalLB**
- **Egress gateways**
- **Multi-cluster : découverte et équilibrage**
- **Diagnostic et pièges transverses**

## 4. Le mécanisme réel

### Trafic LLM et charges streamées

Une requête d'inférence **LLM** (Large Language Model) dure souvent de plusieurs secondes à plusieurs minutes et sa réponse est **streamée** par SSE, HTTP/2 ou gRPC. Le serveur procède en deux phases : le **prefill** traite tout le prompt et remplit le cache d'attention, puis le **decode** génère les tokens un par un. Deux métriques structurent le diagnostic. Le **TTFT** (Time To First Token) mesure le délai jusqu'au premier token ; il dépend de la file d'attente, du prefill, du routage et du premier trajet réseau. Le **TPOT** (Time Per Output Token) ou **ITL** (Inter-Token Latency) mesure le rythme entre deux tokens ; il dépend du GPU, de la mémoire et de la bande passante.

L'analogie de la cuisine aide : le prefill prépare tous les ingrédients, le decode sert les plats un à un. Un client peut donc avoir un excellent temps jusqu'au premier octet et un mauvais temps total, ou l'inverse. Le piège principal est le proxy configuré pour du HTTP court. S'il bufferise la réponse, il accumule les petits événements avant de renvoyer le corps : le statut est `200`, les logs montrent une requête réussie, mais l'utilisateur attend plusieurs secondes puis reçoit tout d'un coup. De même, un timeout de 60 secondes adapté à une page web coupe une génération de trois minutes. Il faut aligner les timeouts du client, du Gateway, du Service et du serveur sur la durée légitime la plus longue, tout en gardant un plafond.

Le routage doit être conscient du **KV cache**, la mémoire des tenseurs d'attention calculés pour un préfixe. Si deux requêtes partagent une longue consigne système ou un même historique de conversation, un backend qui a déjà le préfixe en cache peut réduire fortement le prefill et donc le TTFT. Envoyer une même conversation au même backend améliore le cache hit mais concentre la charge et complique le basculement. Répartir uniformément entre backends recalcule souvent le préfixe et gaspille du GPU. Les routeurs spécialisés utilisent des signaux de cache, de file et de charge, parfois des algorithmes de puissance de deux choix. Le compromis est le même que pour l'affinité de session : il faut mesurer la réutilisation du cache, le TTFT par backend et la longueur des files.

Les autres pertes de temps sont plus classiques. Les **retries** automatiques sur un modèle coûteux doublent la charge et la facture ; préférez des retries limités et un budget d'erreur. Les connexions courtes répètent TCP, TLS et HTTP/2 : activez le keepalive. Les gros prompts TLS sont sensibles à la MTU ; `ss -ti` et `nstat` révèlent retransmissions et files. Le DNS amont doit être rapide. Enfin, l'équilibrage naïf sature les backends : limites de concurrence, files bornées et réponses `429` sont des contrôles de trafic.

| Métrique | Ce qu'elle mesure | Où regarder |
|---|---|---|
| **TTFT** | Attente du premier token | File du proxy, prefill, routage, cache, GPU |
| **TPOT / ITL** | Temps moyen entre tokens | GPU, mémoire, réseau, charge |
| **Tokens/s** | Débit de génération | Dimensionnement, autoscaling |
| **Réutilisation du cache** | Part de préfixe servie depuis le cache | Choix du backend, affinité |
| **429 / 5xx** | Saturation ou erreur | Retries, backpressure, files |

Côté Gateway API, selon le contrôleur et la version des CRD, des champs de timeouts bornent la requête. `timeouts.request` borne la durée vue par le client et `backendRequest` l'attente côté backend ; si le premier est plus court que la génération, le proxy coupe le flux alors que le backend continue. Testez avec `curl -N` sur un flux réel de plusieurs dizaines de secondes : un `curl` complet peut renvoyer `200` alors que le proxy bufferise.

### BGP et MetalLB

**BGP** (Border Gateway Protocol) permet d'annoncer des préfixes IP au réseau sous-jacent. Dans Kubernetes, il sert à exposer des blocs de Pods, des IP de Services LoadBalancer ou des IP de Gateway sans tunnel, avec routage natif, ECMP et intégration aux routeurs d'entreprise ou cloud. Un **AS** (Autonomous System) est un domaine de routage identifié par un numéro ; une session eBGP relie deux AS différents, une session iBGP reste dans le même AS. La session s'établit sur TCP 179, échange des messages `OPEN`, `UPDATE`, `KEEPALIVE` et `NOTIFICATION`, et transporte des préfixes avec des attributs comme le next-hop, l'AS-path, les communautés, le local-pref et le MED.

Établir une session ne suffit pas. Il faut que le préfixe soit annoncé, accepté par un filtre, installé dans la table du routeur, et surtout que la **route de retour** existe vers l'IP source du Pod ou du Service. Un nœud peut annoncer une IP LoadBalancer sans que le routeur sache revenir vers lui : les logs semblent bons, mais aucun paquet ne revient. En eBGP, le next-hop est généralement modifié à chaque saut ; en iBGP, il faut de la récursivité ou de l'ECMP. L'**ECMP** (Equal-Cost Multi-Path) répartit plusieurs chemins de même coût par hachage de flux, souvent sur les cinq tuples : la répartition se fait par flux, pas par paquet.

**MetalLB** fournit des IP de type LoadBalancer en environnement bare metal, selon deux modes. En **L2** (ARP/NDP), un nœud leader répond aux requêtes ARP pour l'IP virtuelle et reçoit tout le trafic ; c'est simple, mais le nœud est un point de passage et le basculement dépend de l'élection et de l'expiration des entrées ARP, ce qui peut prendre quelques secondes. En **BGP**, chaque speaker annonce les IP au routeur avec lui-même comme next-hop, et le routeur répartit éventuellement par ECMP. La panne d'un nœud retire son annonce ; la convergence dépend des timers BGP et éventuellement de BFD.

Prenons un exemple d'adressage : un pool `192.168.60.100-192.168.60.120`, un pair BGP local en AS 64512 et un routeur en AS 64513. Le Service LoadBalancer reçoit une IP du pool, le speaker établit la session vers le routeur, annonce le préfixe, et le routeur l'installe. Si `externalTrafficPolicy: Local` est activé et qu'aucun Pod n'est sur le nœud qui reçoit le paquet, celui-ci est abandonné. Testez toujours avec plusieurs réplicas répartis et vérifiez ce que voit le routeur, pas seulement `kubectl get svc`.

Calico peut annoncer des IP de Pods via ses IPPools et des IP de Services, avec des objets `BGPPeer` et `BGPConfiguration`. Cilium dispose de son propre contrôleur BGP et de ressources dédiées selon la version. Dans les deux cas, les commandes utiles sont côté CNI : état des sessions, préfixes annoncés, next-hop, filtres. Les logs du speaker ou de l'agent sont souvent plus parlants que l'objet Kubernetes lui-même.

| Vérification | Commande ou source | Ce qu'on cherche |
|---|---|---|
| Pool attribué | `kubectl get svc -A` | IP externe cohérente avec le pool |
| Session BGP | Logs du speaker, `cilium bgp peers`, `calicoctl node status` | `Established`, AS, next-hop |
| Préfixe annoncé | Outils du CNI, `show ip bgp` sur le routeur | Préfixe présent et accepté |
| Route de retour | Table du routeur | Retour vers le nœud ou le Pod |
| Politique de routage | Équipement réseau | Filtres, local-pref, max-prefix |

Sécuriser une annonce est aussi important que la faire fonctionner : ne jamais annoncer un préfixe public par erreur, filtrer les annonces entrantes et sortantes, réserver des plages dédiées aux LoadBalancer et aux Pods, configurer un `max-prefix`, documenter les AS et les pairs, et tester depuis un client hors du cluster comme depuis l'intérieur.

### Egress gateways

Par défaut, le trafic sortant d'un Pod peut emprunter des chemins variés : SNAT sur le nœud local, sortie par une passerelle cloud, IP publique du nœud qui l'héberge. Un partenaire peut exiger une **IP source stable** dans son allowlist ; le Pod redémarre sur un autre nœud, l'IP publique change, et les appels sont refusés. Une **egress gateway** centralise la sortie des Pods sélectionnés sur un ou quelques nœuds dédiés, avec une IP de sortie stable, du filtrage et de l'audit. L'analogie est celle d'un bâtiment dont une seule porte de sortie est autorisée et surveillée.

Les modèles diffèrent par le niveau de contrôle. Le NAT de nœud ou la passerelle cloud est simple mais partage l'IP et ne distingue pas les Pods. L'egress gateway intégrée au CNI (Cilium, Calico selon édition) sélectionne les Pods par labels ou namespace et les destinations par CIDR, puis dirige leur trafic vers un nœud egress qui applique un SNAT avec une IP stable. Une passerelle L7 (Istio Egress Gateway, Envoy) ajoute la terminaison TLS, la journalisation par requête, l'authentification et le filtrage par nom de domaine, mais elle doit être imposée par une politique réseau ou un proxy transparent, sinon les Pods peuvent sortir directement.

Le datapath d'une egress gateway CNI se comprend en trois étages. Le nœud d'origine marque le paquet du Pod sélectionné et l'achemine vers le nœud egress, souvent par un tunnel, en conservant l'IP du Pod comme source à l'intérieur du transport. Sur le nœud egress, le paquet subit un SNAT vers l'IP de sortie configurée, puis part vers la destination. Le retour arrive sur le nœud egress, dont conntrack reconvertit la destination vers l'IP du Pod et renvoie le paquet vers le nœud d'origine. Cette chaîne explique les pannes : si le label du Pod ne correspond pas, le trafic sort normalement par le nœud local et la politique semble ignorée ; si le nœud egress est injoignable ou non éligible, le flux est abandonné ou emprunte un autre chemin ; si le retour manque, le handshake TCP échoue.

Avec Cilium, une politique typique sélectionne les Pods par `podSelector`, les destinations par `destinationCIDRs`, et désigne un nœud egress par `nodeSelector` et parfois une interface. Le mode egress gateway doit être activé dans le CNI avant de créer la politique. Vérifiez les nœuds étiquetés, l'état de l'agent et surtout les entrées chargées dans le datapath : une politique présente dans l'API mais absente des cartes eBPF n'est pas appliquée. Pour prouver l'effet, testez depuis un Pod sélectionné et depuis un Pod non sélectionné vers un service externe qui renvoie l'IP source, puis comparez. Si les deux voient la même IP, la sélection ne correspond pas ou le trafic contourne le datapath. Si le Pod sélectionné perd toute connectivité, vérifiez le nœud egress et la route de retour avant de modifier la politique.

Deux pièges reviennent souvent. D'une part, une politique qui ne cible que des `destinationCIDRs` publics n'attrape pas un nom résolu vers une IP privée, ni un redirecteur de proxy, ni toutes les adresses d'un DNS qui répond plusieurs IPs. D'autre part, une passerelle L7 n'impose rien par elle-même : sans politique réseau empêchant les Pods de sortir directement, un Pod peut contourner le proxy. Enfin, une egress gateway ajoute un saut et un point de défaillance : prévoyez la redondance et testez le basculement.

### Multi-cluster : découverte et équilibrage

Plusieurs clusters se justifient par la séparation des environnements, des régions, des équipes, la conformité, la résilience ou une migration. Le défi est que les Pods et Services d'un cluster ne connaissent ni les noms ni les IPs de l'autre. Quatre problèmes doivent être résolus ensemble : la **découverte** des Services, la **connectivité** entre clusters, la **confiance** (certificats, identités) et l'**équilibrage** (proximité, basculement).

Prenons un appel de `front` dans le cluster A vers `web.demo` hébergé dans le cluster B. Le Pod résout `web.demo.svc.clusterset.local`. La réponse contient une adresse joignable depuis A : cela peut être une ClusterIP agrégée, une VIP de passerelle ou directement l'IP d'un Pod de B selon la solution. Le paquet traverse ensuite un tunnel ou un lien inter-clusters jusqu'au Pod de B, et la réponse revient. Chaque étape est un point de diagnostic : le nom ne résout pas, la réponse est vide, la connexion échoue, ou la session casse après avoir fonctionné.

L'API **MCS** (Multicluster Services) normalise la découverte avec `ServiceExport` et `ServiceImport`. Le `ServiceExport` se crée dans le namespace du Service ; le contrôleur crée un `ServiceImport` et le nom devient visible dans le cluster set sous la forme `<service>.<namespace>.svc.clusterset.local`. Mais l'API ne fournit pas le datapath : un connecteur comme Submariner, Cilium ou un autre doit créer les endpoints distants, établir les tunnels et programmer les routes. Sans connecteur, un `ServiceExport` ne crée pas de connectivité. Vérifiez donc séparément l'export, l'import et l'agrégation des endpoints, puis le trafic réel.

**Cilium Cluster Mesh** relie les clusters avec des tunnels eBPF ou du routage natif. Il exige des CIDR de Pods et de Services disjoints, une connectivité entre nœuds, des certificats et une CA cohérente, ainsi qu'un nom et un identifiant de cluster uniques. Un Service est exposé globalement par une annotation, et une option d'affinité locale privilégie les backends du cluster du client tant qu'ils sont disponibles. L'affinité réduit la latence et le trafic inter-clusters, mais peut concentrer la charge sur un cluster saturé ou envoyer tout le trafic vers un cluster qui va tomber. Sans affinité, la répartition est plus large, au prix d'appels inter-régions coûteux. Testez les deux modes avec une panne simulée et observez le cache DNS et les connexions persistantes, qui peuvent continuer à pointer vers l'ancien cluster.

**Submariner** déploie des passerelles par cluster, établit des tunnels chiffrés IPsec ou WireGuard et synchronise les Services exportés et les EndpointSlices. Le composant `submariner-gateway` termine les tunnels et le routage inter-clusters, `submariner-route-agent` programme les routes sur les nœuds, et `lighthouse` publie le DNS et les endpoints. Une panne typique se lit en deux temps : un nom qui résout mais un trafic qui n'arrive pas pointe le tunnel ou la route ; un trafic qui passe mais un nom introuvable pointe le DNS ou l'export.

Les défis transverses sont bien connus. Le **chevauchement de CIDR** est la première cause d'échec : deux clusters en `10.244.0.0/16` ne peuvent pas se joindre directement sans NAT, proxy ou réadressage, et un paquet peut partir vers le mauvais cluster sans erreur visible. Le DNS doit servir `clusterset.local` aux clients concernés, et les `search`/`ndots` peuvent gêner. La latence inter-régions impose des politiques de proximité. La sécurité exige le chiffrement des liens, l'authentification des clusters et des politiques réseau inter-clusters ; un Pod distant n'est pas autorisé parce qu'il est dans le mesh. Enfin, un **split-brain** où deux clusters croient l'autre disponible doit être testé avant la production.

| Approche | Découverte | Connectivité | Point d'attention |
|---|---|---|---|
| MCS + connecteur | `ServiceExport`/`ServiceImport`, DNS clusterset | Dépend du connecteur | API commune, datapath à part |
| Cilium Cluster Mesh | Services/Pods exposés, DNS global | Tunnels ou routage natif | CIDR disjoints, confiance, affinité |
| Submariner | Lighthouse, `ServiceExport` | Passerelles IPsec/WireGuard | Plages disjointes, tunnels et routes |
| Istio multi-cluster | Services Istio, DNS | Passerelles est-ouest, mTLS | Contrôle L7, complexité |
| DNS externe / ExternalDNS | Enregistrements DNS | LB ou Gateway | Pas de découverte des endpoints |

### Diagnostic et pièges transverses

Trois réflexes traversent ce module. Sur une latence LLM, demandez d'abord où le temps a été passé : file d'attente, prefill, proxy, réseau, buffers ou retries. Un bon TTFB avec un mauvais total oriente vers le débit de tokens, le réseau ou les timeouts ; un mauvais TTFB oriente vers la file, le routage, le cache ou le GPU. Sur BGP, vérifiez la chaîne complète session, filtre, table locale, table du routeur, route de retour : une session établie ne garantit pas qu'un préfixe est accepté, et un préfixe accepté ne garantit pas que le retour existe. Sur l'egress et le multi-cluster, demandez toujours quelle IP source sort réellement et qui connaît la route de retour. Enfin, testez depuis le bon endroit : un Pod sélectionné, un Pod non sélectionné, un client hors cluster et un client dans le cluster.

## 5. L'application

**Objectifs du chapitre**

- maîtriser les sorties, l'exposition L3 et la découverte inter-clusters.

**Mise en pratique guidée**

- **3.5 TP 3 : Egress contrôlé, BGP et multi-cluster** — maîtriser les sorties, l'exposition L3 et la découverte inter-clusters.
  - Étapes : Partie A : Egress · Partie B : BGP et LoadBalancer · Partie C : Multi-cluster · Critères de réussite

## 6. La vérification

1. Pourquoi le buffering d'un proxy dégrade-t-il l'expérience d'un LLM streamé, et comment le vérifier ?
2. Quels réglages de timeout faut-il revoir pour une génération qui dure plusieurs minutes ?
3. Expliquez la différence entre MetalLB en mode L2 et en mode BGP.
4. Qu'est-ce qu'un egress gateway et comment prouver qu'un Pod sort par l'IP attendue ?
5. Pourquoi les CIDR de Pods et de Services doivent-ils être disjoints en multi-cluster ? Que faire s'ils se chevauchent ?
6. À quoi sert l'affinité de cluster dans Cilium Cluster Mesh ?
7. Quels risques de sécurité accompagne l'annonce BGP d'IP internes ?

<details>
<summary>Réponses</summary>

1. Le proxy attend d'avoir assez de données (ou la fin de la réponse) avant de renvoyer, ce qui retarde le premier octet et casse l'effet de streaming. Vérifiez avec `curl -N` et `time_starttransfer`/TTFB, ou en observant les chunks arriver ; désactivez le buffering ou utilisez un mode compatible.
2. Le read/idle timeout du proxy et du LoadBalancer, le timeout de requête/backend de la route, le keepalive des connexions, les timeouts d'écriture et de réponse ; ils doivent dépasser la durée légitime de la requête sans être infinis.
3. En L2, un nœud répond en ARP/NDP pour l'IP et tout le trafic passe par lui. En BGP, les nœuds annoncent l'IP au réseau et les routeurs peuvent répartir par ECMP et converger en cas de panne.
4. Un point de sortie contrôlé pour tout ou partie du trafic. On le prouve avec une politique sélective, un nœud egress identifié, et une observation de l'IP source par un service externe (ou capture), plus les compteurs/politiques du CNI.
5. Pour éviter que deux Pods de clusters différents aient la même IP et que les routes/DNS ne sachent plus vers quel cluster envoyer. En cas de chevauchement : réadressage d'un cluster, NAT/proxy, ou architecture à passerelles applicatives ; le plus sûr est de planifier des plages disjointes.
6. Elle privilégie les endpoints du cluster local pour un Service global et ne bascule vers l'autre cluster que si nécessaire, réduisant la latence et le trafic inter-cluster.
7. Fuite de préfixes internes vers l'Internet ou attraction de trafic non souhaité, détournement de trafic, blocage par filtres, et exposition d'IP de Pods à des réseaux non autorisés. Filtrez les annonces, utilisez des plages dédiées, max-prefix et communautés.
</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
**Durée** : 6 h · **Objectif** : acheminer le trafic sensible à la latence et au débit (LLM/IA), exposer des réseaux avec BGP, contrôler les sorties et relier plusieurs clusters.
**Prérequis** : modules 1 et 2, notions BGP, HTTP, TLS.

## 3.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> **Ce qu'il faut déjà maîtriser** : modules 1 et 2 (Service, EndpointSlice, datapath, DNS, Gateway API), TCP/UDP et HTTP, notions de TLS, et au moins une vue intuitive du routage IP (préfixe, next-hop, métrique).
>
> | Terme | Définition précise | Piège / confusion fréquente |
> |---|---|---|
> | **Prefill / decode** | Prefill : traitement de tout le prompt et remplissage du cache KV ; decode : génération token par token | Un TTFT mauvais peut venir du prefill, de la file ou du réseau initial, pas du débit de sortie |
> | **TTFT** | *Time To First Token* : délai entre la requête et le premier token reçu | Un proxy qui bufferise fait exploser le TTFT perçu malgré un backend rapide |
> | **TPOT / ITL** | Temps moyen par token de sortie (ou inter-token latency) | Un TPOT élevé peut venir du GPU, de la mémoire ou du réseau selon la topologie |
> | **KV cache** | Cache des tenseurs d'attention d'un préfixe, réutilisable si la requête suivante partage ce préfixe | Un routage uniforme entre backends détruit le cache hit ; trop d'affinité concentre la charge |
> | **SSE / streaming** | Envoi progressif de la réponse (Server-Sent Events, HTTP/2, gRPC) | Les timeouts et buffers conçus pour du HTTP court cassent le flux |
> | **Backpressure** | Mécanisme qui ralentit ou refuse les entrées quand la sortie sature (429, files bornées) | Les retries automatiques sur surcharge amplifient la panne |
> | **AS** | *Autonomous System* : domaine de routage identifié par un numéro | Deux pairs BGP ont chacun leur AS local et distant |
> | **Session BGP** | Échange TCP 179 avec messages `OPEN`, `UPDATE`, `KEEPALIVE`, `NOTIFICATION` | Établir la session ne suffit pas : il faut que le préfixe soit accepté et la route de retour présente |
> | **Préfixe / next-hop** | Réseau annoncé et adresse du prochain saut pour l'atteindre | Un next-hop non résoluble rend une annonce inutile |
> | **AS-path / local-pref / MED** | Attributs intervenant dans le choix de la meilleure route | Une annonce plus spécifique ou une local-pref inattendue peut détourner le trafic |
> | **ECMP** | Plusieurs chemins de coût égal, répartis par hachage de flux (souvent 5-tuple) | Répartition par flux, pas par paquet : un même flux reste sur un chemin |
> | **MetalLB L2 / BGP** | L2 : un nœud leader répond en ARP/NDP ; BGP : les nœuds annoncent les IP | En L2, le nœud leader est un point de passage ; le basculement dépend de l'ARP |
> | **DSR** | *Direct Server Return* : la réponse repart directement du backend, sans repasser par le nœud d'entrée | Une capture sur le nœud d'entrée semble asymétrique : vérifiez le mode avant de conclure |
> | **Egress gateway** | Point de sortie désigné pour un sous-ensemble de Pods, avec IP source stable et politiques | Le trafic intra-cluster ou routé autrement peut contourner la passerelle ; testez depuis le Pod |
> | **MCS** | *Multicluster Services* : `ServiceExport`/`ServiceImport` pour exposer un Service entre clusters | Nécessite connectivité, DNS et préfixes disjoints ; ce n'est pas un cluster unique étendu |
> | **Cluster Mesh / Submariner** | Solutions multi-clusters de Cilium / de tunneling et service discovery | Des CIDR qui se chevauchent ou des trust domains incohérents cassent la découverte |
>
> **Analogie de départ** : pour le LLM, l'inférence est une cuisine : le prefill prépare tous les ingrédients, le decode sert les plats un par un. Pour BGP, chaque réseau est un opérateur qui publie des panneaux « ce préfixe est joignable par ici » ; ECMP, ce sont plusieurs routes de même coût ; l'egress gateway est la seule sortie autorisée d'un bâtiment.
>
> **Lien avec le diagnostic** : sur une latence LLM, demandez-vous d'abord *où le temps est passé* (file, prefill, réseau, buffers, retries). Sur BGP, vérifiez *session → filtre → table locale → table du routeur → retour*. Sur l'egress/multi-cluster, vérifiez *quelle IP source sort réellement* et *qui connaît la route de retour*.

Les charges modernes, notamment l'inférence **LLM**, ne se comportent pas comme du HTTP court. Une requête peut durer plusieurs minutes et être **streamée** (SSE, HTTP/2, gRPC) ; le temps jusqu'au premier token (**TTFT**) dépend du prefill, de la file d'attente et du routage, tandis que le temps par token (**TPOT**) dépend du GPU, de la mémoire et du réseau. Un proxy qui bufferise la réponse, applique un timeout web de 60 secondes ou réessaie automatiquement une requête coûteuse peut dégrader l'expérience ou multiplier la facture sans afficher d'erreur explicite.

Le routage doit donc être conscient de la **session**, du **cache** (préfixe ou KV cache) et de la charge : envoyer une conversation au même backend peut améliorer le cache hit mais concentrer le trafic et compliquer le basculement ; répartir uniformément peut recalculer le préfixe à chaque fois. Les algorithmes de type least-request, power-of-two choices, les limites de concurrence et les files bornées sont des contrôles de trafic, pas de simples optimisations.

Au niveau infrastructure, **BGP** permet d'annoncer des routes de Pods ou de Services à un réseau L3 sous-jacent (Calico, Cilium, MetalLB, routeurs), l'**egress gateway** centralise et contrôle les sorties, et les solutions **multi-cluster** (MCS, Cluster Mesh, Submariner) relient des clusters sans exposer tout le réseau. Chaque mécanisme a un mode de défaillance : boucle de routage, route non annoncée, NAT asymétrique, MTU, DNS inter-cluster. Le module aide à choisir la solution selon le besoin (performance, isolation, conformité) et à vérifier le trafic réel.

## 3.1 Trafic LLM et charges modernes

Les charges d'inférence LLM se distinguent du HTTP classique par plusieurs traits : requêtes longues et **streamées** (SSE, HTTP/2, gRPC), **TTFT** (time to first token) critique pour la perception utilisateur, **TPOT** (time per output token) sensible au débit de sortie, très gros payloads (prompts, embeddings, images), connexions persistantes, et une **mémoire KV cache** coûteuse qui rend le routage « au hasard » sous-optimal.

Pour un ingénieur réseau, la différence tient au découpage temporel d'une requête. Le serveur d'inférence reçoit le prompt, exécute une phase de **prefill** qui traite tous les tokens d'entrée et remplit le KV cache, puis génère les tokens de sortie un par un (phase de **decode**). Le TTFT mesure l'attente jusqu'au premier token : il inclut la file d'attente dans le proxy ou le serveur, le temps de prefill et le trajet réseau initial. Le TPOT mesure le rythme entre deux tokens : il dépend du débit du GPU, de la bande passante mémoire et du réseau si les tokens traversent plusieurs sauts. Une requête peut donc avoir un excellent TTFB et un très mauvais temps total, ou l'inverse. Le streaming (SSE, HTTP/2, gRPC) change aussi la forme du trafic : une réponse de plusieurs minutes reste une seule connexion persistante, et le proxy doit transmettre chaque chunk dès qu'il arrive. Un équilibreur qui raisonne en requêtes HTTP classiques, avec un timeout court ou une mise en tampon, casse ce comportement sans afficher d'erreur explicite. Enfin, la taille des prompts et des réponses rend la MTU, la compression et la mémoire des proxys significatives : un buffer qui retient une réponse entière peut coûter des gigaoctets sur un pool de requêtes concurrentes.

### Métriques à connaître

| Métrique | Définition | Ce qu'elle influence |
|---|---|---|
| **TTFT** | Temps entre la requête et le premier token | Timeouts d'entrée, routage, file d'attente, warmup |
| **TPOT / ITL** | Temps moyen par token de sortie | Timeouts d'idle, débit réseau, charge GPU |
| **Latence de queue** | Attente dans le proxy ou le serveur | Équilibrage, limites de concurrence |
| **Tokens/s** | Débit de génération | Dimensionnement, autoscaling |
| **Réutilisation du cache** | Proportion de tokens servis depuis un cache de préfixe ou KV | Choix du backend, affinité |
| **Taux d'erreur 429/5xx** | Saturation ou dépassement | Retries, backpressure |

### Chemins où l'on perd du temps

```text
Client → Gateway/Ingress → Service → Pod vLLM/TGI → GPU
             ↑                    ↑
   buffering, timeouts,     keepalive, files, limites
   retries, TLS, en-têtes
```

1. **Reverse proxy avec buffering** : les réponses streamées sont mises en mémoire avant d'être renvoyées, ce qui détruit la latence perçue. Désactivez le buffering (`proxy_buffering off`, `response-buffering` selon le contrôleur) ou utilisez un protocole compatible.
2. **Timeouts trop courts** : un `idle timeout` de 60 s coupe une génération longue ; un `read timeout` côté proxy ou LoadBalancer peut interrompre un stream. Réglez-les en fonction de la durée maximale d'inférence, pas des valeurs par défaut web.
3. **Retries automatiques** : un LLM est coûteux ; un retry sur timeout ou 5xx peut doubler la charge et la facture. Utilisez des retries limités, idempotents, avec budget.
4. **Connexions courtes** : refaire TCP/TLS/HTTP2 à chaque requête ajoute de la latence. Activez keepalive, réutilisez les connexions, surveillez `conntrack` et les tables de suivi.
5. **MTU et transports** : les gros prompts et réponses TLS sont sensibles à la MTU (module 1) ; `ping -M do` et les compteurs de retransmission TCP (`nstat`, `ss -ti`) révèlent la fragmentation.
6. **DNS en amont** : chaque requête vers un backend doit résoudre vite ; cache DNS, `ndots` maîtrisé, NodeLocal DNSCache.
7. **Équilibrage naïf** : round-robin envoie des requêtes lourdes vers un backend déjà saturé. Préférez les algorithmes sensibles à la charge (least-request, EWMA, puissance de deux choix), les limites de concurrence et le routage conscient du cache.

Le mécanisme du buffering mérite d'être visualisé. Un reverse proxy configuré pour mettre les réponses en mémoire attend souvent que le backend ait envoyé un bloc complet ou fermé la connexion avant de renvoyer le corps au client. Or le serveur LLM émet un petit événement SSE par token, souvent toutes les dizaines de millisecondes : le proxy les accumule, le client ne voit rien pendant plusieurs secondes, puis reçoit tout d'un coup. Le statut HTTP est 200, les journaux du proxy montrent une requête réussie, et pourtant l'expérience utilisateur est celle d'une latence catastrophique. À l'inverse, supprimer le buffering expose le proxy à des écritures petites et fréquentes, et il faut vérifier que le serveur et le proxy gèrent correctement la compression, le gzip sur du streaming pouvant lui-même retarder les chunks. Les timeouts suivent la même logique : un `idle timeout` ou un `read timeout` de 60 secondes est adapté à une page web, pas à une génération de trois minutes. Il faut fixer des seuils supérieurs à la durée légitime la plus longue, tout en gardant un plafond pour libérer les connexions mortes, et aligner les valeurs entre le client, le Gateway, le Service et le serveur. Si les quatre couches ont des timeouts différents, la plus courte coupe et les journaux des autres couches n'affichent qu'une fermeture de connexion.

### Routage conscient du cache et de la session

- **Affinité de session** : pour un même utilisateur ou une même conversation, envoyer vers le même backend permet de réutiliser le cache KV ou de préfixe. Cela peut se faire par hash de cookie/clé d'API au niveau Gateway/LB ou par un service de routage applicatif.
- **Routage par préfixe** : si les requêtes partagent un long préfixe système, un routeur qui connaît les blocs de cache (vLLM `--enable-prefix-caching`, routeurs spécialisés) peut maximiser les hits. Ne l'inventez pas en examen : sachez expliquer le compromis entre réutilisation de cache et répartition de charge.
- **Séparation des modèles** : ne routez pas un petit modèle et un grand modèle vers le même backend ; utilisez des Services/Gateway/HTTPRoute distincts ou des en-têtes, et partitionnez les quotas par modèle.
- **Files et backpressure** : un backend saturé doit renvoyer 429 ou faire patienter, pas s'effondrer. Les limites de concurrence et l'autoscaling (KEDA, HPA sur métriques personnalisées) sont des contrôles de trafic.

Le KV cache est la raison technique de l'affinité. Lors du prefill, le serveur calcule des tenseurs d'attention pour chaque couche et les stocke en mémoire GPU ; si la requête suivante partage un long préfixe (même consigne système, même document, même historique de conversation), un serveur qui a déjà ce préfixe en cache peut le réutiliser et réduire fortement le prefill, donc le TTFT. Un routeur naïf envoie la requête à un autre backend, qui doit recalculer tout le préfixe. Envoyer toujours le même utilisateur au même backend améliore le cache hit mais concentre la charge et empêche la reprise immédiate si ce backend tombe ; la répartition par hash de clé d'API ou de cookie est un compromis, pas une garantie. Les routeurs spécialisés utilisent des signaux de cache (blocs de préfixe, longueur, charge, modèle) et parfois power-of-two choices : choisir entre deux backends celui qui a le plus de cache ou le moins de file. Pour l'examen, retenez le raisonnement et les métriques (réutilisation de cache, files d'attente, TTFT par backend, débit de tokens) plutôt qu'une implémentation précise. Séparez aussi les modèles : un petit modèle et un grand modèle n'ont ni le même coût de prefill ni la même mémoire, et les mélanger sur un même Service fausse l'équilibrage et les quotas.

### Gateway API et filtres utiles

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: llm
  namespace: ai
spec:
  parentRefs:
  - name: ai-gw
  rules:
  - matches:
    - path: { type: PathPrefix, value: /v1 }
    backendRefs:
    - name: vllm
      port: 8000
    timeouts:
      request: 300s
      backendRequest: 300s
```

Selon la version des CRD et le contrôleur, des champs de timeouts, retries, limite de taille ou buffering existent ; certains sont des `BackendTLSPolicy`, `BackendTrafficPolicy` (provider-specific) ou des annotations. Vérifiez avec `kubectl explain` et la documentation du contrôleur installé. Pour un backend LLM, testez **le stream** et pas seulement un `curl` complet : un proxy peut répondre 200 et bufferiser.

Le champ `timeouts.request` borne la durée totale vue par le client, tandis que `backendRequest` borne l'attente côté backend ; si le premier est plus court que la génération, le proxy coupe la réponse streamée alors que le backend continue de produire. Essayez toujours la configuration sur un flux réel de plusieurs dizaines de secondes, avec `curl -N`, et observez les événements arriver dans le terminal au rythme des tokens. Les CRD étant jeunes, un champ présent dans un exemple public peut être inconnu de la version installée : `kubectl explain httproute.spec.rules.timeouts` et `kubectl get crd httproute... -o yaml` indiquent ce que le cluster accepte réellement. Un test de charge léger (plusieurs clients concurrents, requêtes longues) révèle aussi les limites de concurrence, les files et les erreurs 429 mieux qu'un benchmark d'une seule requête.

### Diagnostic LLM

```bash
# Vérifier le temps jusqu'au premier octet et le comportement streamé
kubectl -n ai exec deploy/client -- \
  curl -sS -N -w '\nTTFB=%{time_starttransfer}s TOTAL=%{time_total}s\n' \
  -H 'Content-Type: application/json' \
  -d '{"model":"m","prompt":"hello","max_tokens":64}' \
  http://vllm.ai.svc.cluster.local:8000/v1/completions
# Connexions et retransmissions
kubectl -n ai exec deploy/client -- ss -tin state established | head -30
# Côté nœud : conntrack, drops, files d'attente
sudo conntrack -S | head
sudo nstat -az | grep -E 'Retrans|ListenOverflows|Drop'
```

Si le TTFB est bon mais le total mauvais, regardez le débit de tokens, le réseau et les timeouts. Si le TTFB est mauvais, regardez la file, le routage, le proxy, le cache et la charge GPU.

## 3.2 Exposer des réseaux avec BGP et MetalLB

### Pourquoi BGP dans Kubernetes

BGP permet aux nœuds ou aux routeurs de contrôle de **annoncer des préfixes** (IP de Pods, IP de Services LoadBalancer, IP de Gateway) au réseau sous-jacent. On obtient une intégration L3 native : pas de tunnel, ECMP, convergence, intégration avec les routeurs d'entreprise ou le cloud. Inconvénients : la topologie et les politiques de routage deviennent critiques, et une annonce erronée peut attirer du trafic indésirable.

Le fonctionnement concret d'une session BGP tient en quelques étapes. Un pair ouvre une session TCP 179 vers son voisin, échange des messages `OPEN` (AS, hold time, capabilities) puis des `UPDATE` qui contiennent les préfixes annoncés et retirés avec leurs attributs (next-hop, AS path, communautés, MED). Chaque camp applique sa politique d'import/export et choisit une meilleure route selon local-pref, longueur d'AS path, origine, MED, etc. Pour Kubernetes, l'annonce d'un préfixe n'est que la moitié du travail : il faut aussi que le routeur du réseau ait une route de retour vers l'IP source du Pod ou du Service, et que les filtres autorisent ce préfixe. Si le nœud annonce une IP LoadBalancer mais que le routeur n'a pas de route vers le nœud pour le retour, ou si l'annonce est rejetée par un filtre, le service semble « annoncé » dans les logs mais le trafic ne revient pas. L'ECMP permet à plusieurs nœuds d'annoncer le même préfixe avec le même coût ; le routeur répartit alors les flux par hachage (souvent 5-tuple), ce qui donne un équilibrage par flux et non par paquet. Enfin, le next-hop est crucial : en eBGP, il est généralement modifié à chaque saut ; en iBGP, il faut de la récursivité ou de l'ECMP. Vérifiez toujours la route telle que le routeur la voit, pas seulement l'état de la session.

### Notions indispensables

- **AS** (Autonomous System) : domaine de routage ; chaque pair BGP a un AS local et un AS distant.
- **Session eBGP** entre AS différents, **iBGP** dans un même AS ; sessions établies sur TCP 179.
- **Préfixes** annoncés, **next-hop**, **communautés**, **MED**, **local-pref** pour les décisions.
- **ECMP** : plusieurs chemins de même coût vers un préfixe, utile pour répartir vers plusieurs nœuds.
- **Max-prefix** : garde-fou contre une fuite de routage ; à configurer côté voisin.
- **Graceful restart / BFD** : convergence plus rapide, mais dépend de l'équipement.

### MetalLB

MetalLB fournit des IP LoadBalancer en bare metal via deux modes :

- **L2 (ARP/NDP)** : un nœud « leader » répond aux ARP pour l'IP ; le trafic arrive sur ce nœud. Simple, mais le nœud est un point de passage et le basculement dépend de la détection de panne.
- **BGP** : les nœuds annoncent les IP LoadBalancer au réseau ; répartition par ECMP possible. Recommandé pour l'intégration réseau.

En L2, MetalLB élit un nœud leader par Service (ou par groupe d'IP) : ce nœud répond aux requêtes ARP/NDP pour l'IP virtuelle et reçoit tout le trafic, puis kube-proxy ou le CNI le dirige vers un Pod, local ou distant. Le basculement se fait par élection et par expiration des annonces ARP ; il peut prendre quelques secondes et dépend de la table ARP des clients, ce qui explique des coupures résiduelles après un changement de leader. En BGP, chaque nœud (speaker) annonce les IP des Services LoadBalancer au routeur pair avec lui-même comme next-hop ; le routeur répartit par ECMP entre les nœuds sains. La panne d'un nœud retire son annonce et la convergence dépend des timers BGP (hold time, BFD éventuel). Dans les deux modes, le nœud qui reçoit le paquet doit pouvoir joindre un Pod : si `externalTrafficPolicy: Local` est activé et qu'aucun Pod n'est local, le paquet est abandonné. Testez donc toujours avec un Service à plusieurs réplicas réparties et vérifiez ce que voit le routeur (`show ip bgp`, `show route`), pas seulement le `kubectl get svc`.

```yaml
apiVersion: metallb.io/v1beta1
kind: IPAddressPool
metadata:
  name: lb-pool
  namespace: metallb-system
spec:
  addresses:
  - 192.168.60.100-192.168.60.120
---
apiVersion: metallb.io/v1beta1
kind: BGPAdvertisement
metadata:
  name: lb-adv
  namespace: metallb-system
spec:
  ipAddressPools:
  - lb-pool
---
apiVersion: metallb.io/v1beta2
kind: BGPPeer
metadata:
  name: router
  namespace: metallb-system
spec:
  myASN: 64512
  peerASN: 64513
  peerAddress: 192.168.50.1
```

Vérifiez les CRD réellement installées (`kubectl get crd | grep metallb.io`) : `BGPPeer` est en `v1beta2` selon les versions, `BGPAdvertisement` en `v1beta1`. Contrôlez les sessions et annonces :

```bash
kubectl -n metallb-system get pods
kubectl -n metallb-system logs deploy/controller --tail=50
kubectl -n metallb-system logs ds/speaker --tail=50
kubectl -n metallb-system get ipaddresspools,bgpadvertisements,bgppeers
kubectl get svc -A | grep LoadBalancer
```

Les logs du `speaker` sont souvent les plus parlants : on y cherche l'état de session (`Established`, `Active`, `Connect`), le next-hop, les préfixes annoncés et les erreurs d'authentification ou de hold time. Un contrôleur qui attribue une IP externe mais dont les speakers ne parviennent pas à établir la session laisse le Service en attente ou annoncé nulle part ; un speaker qui voit une session `Active` boucle souvent sur un problème TCP 179 (pare-feu, adresse locale, AS, route). Côté `IPAddressPool`, vérifiez que l'IP demandée appartient au pool et qu'aucun autre Service ne la revendique ; côté routeur, vérifiez que le préfixe appris correspond exactement au pool et que la route est installée dans la table de routage et pas seulement dans la table BGP. Un piège classique est l'annonce d'un pool entier vers un réseau qui n'a pas de route de retour vers les nœuds : le paquet arrive au routeur, mais le retour échoue. Testez avec un client hors cluster et un `traceroute`/`tcpdump` pour confirmer le chemin.

### Calico BGP

Calico peut annoncer les IP de Pods (IPPool) et/ou les IP de Services (si `--announce-services` / Service advertisement activé). Concepts : `BGPPeer`, `BGPConfiguration` (AS local, communautés, `nodeToNodeMeshEnabled`, `serviceClusterIPs`), `IPPool` (`natOutgoing`, `disabled`, `advertise`). En mode route native, les blocs de Pods sont annoncés et le réseau doit router les préfixes ; en mode overlay, BGP peut n'être utilisé que pour l'exposition ou l'appairage.

```bash
kubectl get bgpconfiguration default -o yaml | grep -E 'asNumber|nodeToNodeMeshEnabled|serviceClusterIPs' -A3
kubectl get bgppeers.crd.projectcalico.org -o wide
kubectl get ippools.crd.projectcalico.org -o yaml | grep -E 'cidr|natOutgoing|disabled' 
kubectl -n kube-system logs ds/calico-node -c calico-node --tail=100 | grep -i bgp
sudo calicoctl node status 2>/dev/null || true
```

### Cilium BGP

Cilium dispose d'un contrôleur BGP (souvent `CiliumBGPClusterConfig`, `CiliumBGPPeerConfig`, `CiliumBGPAdvertisement`, ou l'ancien `CiliumBGPPeeringPolicy` selon version). Il peut annoncer des Services LoadBalancer, des PodCIDR et des IP de Gateway. Vérifiez le mode `bgpControlPlane` et les ressources.

```bash
kubectl get crd | grep cilium.io | grep -i bgp
kubectl get ciliumbgpclusterconfigs.cilium.io,ciliumbgpadvertisements.cilium.io,ciliumbgppeerconfigs.cilium.io 2>/dev/null
kubectl -n kube-system exec ds/cilium -- cilium bgp peers 2>/dev/null
kubectl -n kube-system exec ds/cilium -- cilium bgp routes advertised 2>/dev/null | head
```

> **À l'examen**
> « Le Service LoadBalancer a une IP externe mais n'est pas joignable depuis l'extérieur » : vérifiez le pool, l'annonce, la session BGP, le next-hop, la route de retour, la politique de routage du réseau et le port. Une IP annoncée sans route de retour ne fonctionne pas.

### Sécuriser une annonce

- Ne jamais annoncer un préfixe public par erreur ; filtrez les annonces sortantes et entrantes (prefix-lists, max-prefix).
- Réservez des plages dédiées aux LoadBalancer et aux Pods.
- Documentez les AS, les pairs et les préfixes.
- Testez depuis un client **hors** du cluster et depuis un client **dans** le cluster.

## 3.3 Egress gateways

### Le problème

Par défaut, le trafic sortant d'un Pod peut suivre des chemins variés : SNAT sur le nœud, sortie via le nœud qui héberge le Pod, IP publique du nœud ou du NAT gateway. Cela pose plusieurs problèmes : les partenaires exigent une **IP source fixe**, on veut **filtrer** et **auditer** les sorties, éviter que des Pods contournent un proxy, ou sortir par un réseau dédié.

Le point clé est que l'IP source vue à l'extérieur dépend du chemin, pas seulement du Pod. Si le Pod est déplacé sur un autre nœud après un redémarrage, son IP de Pod change déjà, et l'IP publique du nœud de sortie peut changer aussi ; un partenaire qui a allowlisté une IP verra soudain des refus. De même, si le cluster a plusieurs nœuds avec des IP publiques différentes ou un autoscaling de nœuds, la sortie varie dans le temps. Une egress gateway résout cela en fixant un point de sortie (ou un petit ensemble de points) et en y concentrant le trafic des Pods désignés. Mais elle ajoute un saut et un point de défaillance : si le nœud egress tombe et que la politique ne prévoit pas de secours, tous les Pods sélectionnés perdent leur connectivité. Il faut donc dimensionner la redondance et tester le basculement. Une passerelle L7 (Envoy/Istio) apporte en plus la terminaison TLS, la journalisation par requête, l'authentification et le filtrage par nom de domaine ; en contrepartie, le Pod doit être forcé à passer par elle (politique réseau, DNS, proxy transparent) sinon il peut sortir directement.

### Modèles

| Modèle | Mécanisme | Avantages | Limites |
|---|---|---|---|
| **NAT gateway / NAT de nœud** | Routage/SDN au niveau infra | Simple, géré | IP partagée, granularité limitée, pas de politique par Pod |
| **Egress gateway CNI (Cilium, Calico)** | Les Paquets des Pods sélectionnés sont dirigés vers un ou des nœuds egress, puis SNAT avec leur IP | Sélectif par namespace/label/Pod, IP stable | Dépend du CNI, dimensionnement/HA du ou des nœuds |
| **Passerelle L7 (Istio Egress Gateway, Envoy)** | Le trafic est envoyé à un proxy de sortie (souvent via un Service), qui applique TLS origination, politique, logs | Contrôle L7, audit, mTLS | Configuration plus lourde, contournement possible si non imposé |
| **Service externe + proxy** | Service sans selector vers un proxy/ NAT | Portable | Ne force pas le trafic ; sécurité à assurer |

Le datapath d'une egress gateway CNI se comprend en trois étages. Quand un Pod sélectionné émet un paquet vers une destination couverte par la politique, l'agent du nœud d'origine (ou le programme eBPF) le marque et l'achemine vers le nœud egress désigné, souvent par un tunnel ou une route dédiée, en conservant l'IP du Pod comme source à l'intérieur du transport. Sur le nœud egress, le paquet subit le SNAT vers l'IP de sortie configurée (`interface`, IP du nœud ou IP dédiée), puis sort vers la destination. Le retour arrive sur le nœud egress, dont conntrack reconvertit la destination vers l'IP du Pod et renvoie le paquet vers le nœud d'origine par le même chemin. Cette chaîne explique les pannes : si le nœud d'origine ne sélectionne pas le Pod (label faux, namespace différent), le trafic sort normalement par le nœud local et la politique semble ignorée ; si le nœud egress n'est pas joignable ou n'est pas éligible, le trafic est abandonné ou reprend un autre chemin selon le mode ; si le retour ne revient pas, la connexion TCP échoue au handshake. Le mode egress gateway doit être activé dans le CNI avant de créer la politique : un CRD accepté sans fonctionnalité active peut rester silencieux.

### Cilium Egress Gateway

Ressources typiques : `CiliumEgressGatewayPolicy` (sélection des Pods sources, destinations autorisées, nœud egress), éventuellement `CiliumEnvoyConfig` pour le L7. La politique s'applique aux Pods correspondant au `podSelector` et aux destinations du `destinationCIDRs` ; le nœud egress doit être joignable et Cilium doit être configuré avec le mode egress gateway (`egressGateway.enabled`, selon version/installation).

```yaml
apiVersion: cilium.io/v2
kind: CiliumEgressGatewayPolicy
metadata:
  name: egress-payment
spec:
  selectors:
  - podSelector:
      matchLabels:
        app: payment
  destinationCIDRs:
  - 0.0.0.0/0
  egressGateway:
    nodeSelector:
      matchLabels:
        egress.cilium.io: "true"
    interface: eth0
```

Vérifiez les nœuds étiquetés, la disponibilité du nœud egress et les flux :

```bash
kubectl get ciliumegressgatewaypolicies.cilium.io -o wide
kubectl get nodes -l egress.cilium.io=true
kubectl -n kube-system exec ds/cilium -- cilium status | grep -i egress
kubectl -n kube-system exec ds/cilium -- cilium bpf egress list 2>/dev/null
```

Le `nodeSelector` de la politique désigne les nœuds candidats ; si plusieurs nœuds portent le label, Cilium choisit un nœud egress disponible et peut basculer. Vérifiez que le nœud existe, qu'il est `Ready`, que l'interface indiquée existe et que le CNI a bien activé le mode egress gateway (`egressGateway.enabled=true` dans la ConfigMap ou le chart). La commande `cilium bpf egress list` montre les entrées de politique chargées dans le datapath : une politique absente de cette liste n'est pas appliquée, même si l'objet Kubernetes existe. Pour prouver l'effet, testez depuis le Pod sélectionné et depuis un Pod non sélectionné vers un service externe qui renvoie l'IP source, puis comparez. Si les deux voient la même IP, la politique ne matche pas ou le trafic contourne le datapath (par exemple via un proxy ou une route qui sort avant). Si le Pod sélectionné perd complètement la connectivité, vérifiez le nœud egress et la route de retour avant de modifier la politique.

### Calico Egress Gateway

Calico Enterprise/Calico fournit une fonctionnalité d'egress gateway (selon édition/version) avec des objets de politique et une sélection de nœuds. Selon l'installation, on peut aussi obtenir une sortie maîtrisée par un NAT gateway infra ou un `IPPool` avec `natOutgoing`. Vérifiez les CRD et la documentation de votre version : ne supposez pas que la fonctionnalité est disponible dans toutes les éditions.

### Passerelle de sortie L7

Avec Istio, on envoie le trafic sortant vers un `ServiceEntry` et un `Gateway` de type egress (un Deployment Envoy). Le contrôle se fait par `VirtualService`, `DestinationRule` (mTLS vers l'origine ou pas), `Sidecar`/`exportTo`. Pour forcer tout le trafic à passer par la passerelle, on peut utiliser une politique de sortie (mode `REGISTRY_ONLY` avec des `ServiceEntry` explicites) et des NetworkPolicies qui empêchent les Pods de joindre Internet directement.

```yaml
apiVersion: networking.istio.io/v1
kind: ServiceEntry
metadata:
  name: api-partner
  namespace: payment
spec:
  hosts:
  - api.partner.example
  ports:
  - number: 443
    name: https
    protocol: TLS
  resolution: DNS
  location: MESH_EXTERNAL
```

### Vérifier une politique d'egress

1. Le trafic sort du Pod vers la bonne destination (capture côté Pod).
2. La politique correspond bien aux labels du Pod et à la destination (pas de CIDR oublié, pas de DNS résolu vers une autre IP).
3. Le nœud egress est healthy et éligible ; la politique n'est pas en conflit avec une autre.
4. L'IP source vue par le partenaire est bien l'IP attendue (`curl ifconfig.me` depuis le Pod, ou endpoint de test du partenaire).
5. Les retours arrivent (conntrack, NAT, routage) ; les journaux d'audit L7 contiennent la requête.

> **Piège**
> Une politique d'egress qui ne sélectionne que des `destinationCIDRs` publics n'attrape pas les noms résolus vers des IP privées ou les redirecteurs de proxy. Et si le DNS résout vers plusieurs IP, seule une partie peut correspondre. Testez avec l'IP réellement utilisée et vérifiez la résolution.

## 3.4 Multi-cluster : découverte et équilibrage

### Pourquoi plusieurs clusters

Séparation des environnements, régions, équipes, conformité, résilience, migration, ou besoin de proximité. Le défi : les Pods et Services d'un cluster ne connaissent pas les noms/IP de l'autre. Il faut résoudre **la découverte de Services**, **la connectivité** (souvent des tunnels ou un réseau partagé), **la confiance** (certificats, identités) et **l'équilibrage** (proximité, basculement).

Prenons un appel de `front` dans le cluster A vers un Service `web.demo` hébergé dans le cluster B. Le Pod de A résout `web.demo.svc.clusterset.local` : la réponse doit contenir une IP joignable depuis A, qui peut être une ClusterIP virtuelle du cluster A agrégeant des endpoints locaux et distants, une VIP de passerelle, ou directement les IP de Pods de B selon la solution. Le paquet est ensuite routé vers la passerelle est-ouest ou le tunnel, traverse le lien inter-clusters, délivre au Pod de B ou à son nœud, et la réponse revient. Chaque étape est un point de diagnostic : le nom ne résout pas (contrôleur MCS/DNS), aucune IP n'est renvoyée (Service non exporté ou EndpointSlice distant absent), le nom résout mais la connexion échoue (connectivité, tunnel, politique, CIDR qui se chevauchent), le trafic arrive mais la session casse (identité, certificat, asymétrie). Les modèles diffèrent surtout sur qui fournit le datapath : MCS normalise l'API de découverte, mais il faut un connecteur (Submariner, Cilium, autre) pour transporter les paquets et synchroniser les endpoints. Sans connecteur, un `ServiceExport` ne crée pas magiquement de la connectivité.

### Modèles

| Approche | Découverte | Connectivité | Remarques |
|---|---|---|---|
| **Gateway API multicluster** (selon implémentation) | Ressources `ServiceImport`/contrôleurs | Passerelles est-ouest | Standard en évolution ; support variable |
| **SIG MCS (Multicluster Services) API** | `ServiceExport`, `ServiceImport`, DNS `svc.clusterset.local` | Dépend du connecteur (Submariner, Cilium, etc.) | API commune ; l'implémentation assure le datapath |
| **Cilium Cluster Mesh** | Services et Pods exposés, DNS global | Tunnels/eBPF entre clusters | IP de Pods non chevauchantes, confiance via certificats |
| **Submariner** | `ServiceExport`/`ServiceImport`, DNS | Passerelles IPsec/WireGuard entre clusters | Nécessite des passerelles et des plages non chevauchantes |
| **Istio multi-cluster** | Services Istio, DNS | Passerelles est-ouest, mTLS | Contrôle L7, complexité |
| **DNS externe / ExternalDNS** | Enregistrements publics/privés | DNS + LB/Gateway | Simple mais latence et dépendance DNS, pas de découverte des endpoints |
| **Fédération / maillage applicatif** | Spécifique | Spécifique | À réserver aux besoins précis |

### MCS API : utilisation

```yaml
apiVersion: multicluster.x-k8s.io/v1alpha1
kind: ServiceExport
metadata:
  name: web
  namespace: demo
```

Une fois exporté, le Service devient visible dans les clusters du cluster set sous le nom DNS `<service>.<namespace>.svc.clusterset.local` (selon configuration DNS). Un `ServiceImport` est créé par le contrôleur ; le connecteur (Submariner, Cilium, etc.) crée les endpoints distants et programmes le datapath.

Le `ServiceImport` décrit le Service agrégé et son type (`ClusterSetIP` ou `Headless`), tandis que le connecteur publie les endpoints distants sous forme d'EndpointSlices (souvent avec une adresse de passerelle ou l'IP du Pod distant) et programme le routage. Un détail compte en examen : `ServiceExport` est créé dans le namespace du Service, et le nom DNS inclut toujours le namespace source (`web.demo.svc.clusterset.local`), ce qui évite les collisions entre namespaces. Si deux clusters exportent le même Service, le `ServiceImport` agrège les deux ensembles d'endpoints ; le comportement de basculement dépend de l'affinité et de la santé des endpoints. Un Service exporté sans cluster B prêt à le consommer n'a aucun effet visible ; à l'inverse, un `ServiceImport` sans `ServiceExport` correspondant ou sans connecteur ne produit pas de trafic. Vérifiez donc les trois couches séparément : l'export, l'import/agrégation, puis les endpoints et la connectivité réelle.

```bash
kubectl get serviceexports.multicluster.x-k8s.io -A
kubectl get serviceimports.multicluster.x-k8s.io -A -o wide
kubectl get svc -n demo web -o yaml
kubectl run t --rm -it --image=ghcr.io/nicolaka/netshoot -- \
  dig +short web.demo.svc.clusterset.local
```

### Cilium Cluster Mesh

Prérequis : CIDR de Pods et de Services **disjoints** entre clusters, connectivité entre nœuds (souvent via un réseau ou des tunnels), certificats partagés (CA commune ou échange de secrets), `cluster.name` et `cluster.id` uniques. Les Services peuvent être exposés globalement via l'annotation `service.cilium.io/global: "true"` (et `shared`/`affinity` selon besoins).

```bash
kubectl -n kube-system exec ds/cilium -- cilium clustermesh status
kubectl -n kube-system exec ds/cilium -- cilium service list | head
kubectl get svc -A -o json | jq '.items[] | select(.metadata.annotations["service.cilium.io/global"]=="true") | .metadata.name'
```

Avec l'affinité de cluster, le trafic reste local tant que des endpoints locaux sont disponibles et bascule vers l'autre cluster sinon. Sans affinité, le trafic peut être réparti entre clusters. Vérifiez le comportement de basculement et les politiques réseau inter-clusters.

Dans Cluster Mesh, chaque agent connaît les endpoints des autres clusters et les identités des Pods distants ; le trafic inter-clusters peut passer par des tunnels entre nœuds ou par le réseau natif si les plages sont routables. L'annotation `service.cilium.io/global: "true"` expose le Service dans tout le mesh, et `service.cilium.io/affinity: "local"` privilégie les backends du cluster du client. Le compromis est explicite : l'affinité locale réduit la latence et le trafic inter-cluster mais peut envoyer tout le trafic vers un cluster dont les backends sont saturés ou qui va tomber ; sans affinité, la répartition est plus large mais chaque requête peut traverser un lien coûteux. Testez les deux modes avec une panne simulée et observez la convergence DNS/Endpoints : un cache DNS ou des connexions persistantes peuvent continuer à pointer vers l'ancien cluster après le basculement. Côté sécurité, les politiques réseau doivent être comprises par les deux clusters, et les identités (labels, certificats) doivent être cohérentes ; un Pod distant n'est pas automatiquement autorisé parce qu'il est dans le mesh.

### Submariner

Submariner déploie des passerelles (un nœud par cluster en général), établit des tunnels chiffrés entre clusters, et synchronise les Services exportés et les EndpointSlices. Les plages de Pods/Services doivent être disjointes, et la connectivité du plan de contrôle/datapath entre passerelles doit être assurée. Diagnostiquez avec les CRD et les logs des pods `submariner-gateway`, `submariner-route-agent`, `lighthouse`.

Le rôle des composants se lit dans le trafic : `submariner-gateway` termine les tunnels IPsec/WireGuard et le routage inter-clusters ; `submariner-route-agent` programme les routes sur les nœuds pour envoyer les préfixes distants vers la passerelle ; `lighthouse` est le contrôleur DNS/EndpointSlice qui publie les Services exportés dans la zone `clusterset.local`. Une panne typique se manifeste par un nom qui résout (Lighthouse fonctionne) mais un trafic qui n'arrive pas (tunnel ou route défaillant), ou l'inverse. Vérifiez l'état des nœuds passerelles, la connectivité des ports du tunnel et les tables de routage des nœuds. Le chiffrement du tunnel protège le transport mais ne remplace pas l'autorisation applicative ; les politiques réseau doivent être évaluées aussi pour le trafic inter-clusters. Comme toujours, les plages disjointes sont un prérequis : si les CIDR se chevauchent, le trafic peut partir vers le mauvais cluster sans erreur visible.

### Défis transverses

- **CIDR overlap** : si deux clusters utilisent `10.244.0.0/16`, il faut des mécanismes de traduction (NAT, proxies, réadressage) ; c'est une cause majeure d'échec. Planifiez les plages dès le départ.
- **DNS** : chaque cluster résout localement ; la zone `clusterset.local` doit être servie à tous les clients concernés, et les search paths/`ndots` peuvent gêner.
- **Latence et proximité** : équilibrage global sans affinité = trafic inter-régions inutile. Utilisez l'affinité de cluster, des politiques de topologie ou des routes préférentielles.
- **Sécurité** : chiffrement des liens inter-clusters, authentification des clusters (CA/mTLS), politiques réseau et autorisations applicatives ; ne pas exposer les Services globalement par défaut.
- **Observabilité** : latences inter-clusters, taux de basculement, pertes, désynchronisation DNS/ServiceImport. Testez les pannes de cluster et de lien.
- **Split-brain** : deux clusters croient l'autre disponible ; les politiques d'affinité et de basculement doivent être testées.

## 3.5 TP 3 : Egress contrôlé, BGP et multi-cluster

**Objectif** : maîtriser les sorties, l'exposition L3 et la découverte inter-clusters.
**Durée** : 1 h 45. **Lab** : deux clusters kind/k3s avec un CNI supportant egress/multi-cluster (Cilium recommandé pour les parties B/C), plus un routeur BGP de lab (FRR dans un conteneur ou une VM). Adaptez selon vos capacités ; certaines parties peuvent être faites en simulation/lecture si le lab ne le permet pas.

### Partie A : Egress

1. Déployez deux Pods dans des namespaces différents, `payment` et `batch`, avec le même label `app` ou des labels différents. Vérifiez leur IP source vue à l'extérieur (endpoint de test ou Pod « echo » exposé via un Service NodePort sur le réseau du lab).
2. Écrivez une politique d'egress ne sélectionnant que `payment`, avec un nœud egress étiqueté. Vérifiez que `payment` sort avec l'IP du nœud egress et que `batch` non.
3. Ajoutez une destination interdite ou un namespace non sélectionné, vérifiez le comportement. Retirez la politique et vérifiez le retour à la normale.
4. Comparez avec une approche passerelle L7 ou un Service externe proxifié : quels logs obtient-on en plus, quel coût, quels contournements ?

### Partie B : BGP et LoadBalancer

5. Configurez MetalLB ou le BGP du CNI avec un pair de lab (FRR). Annoncez une plage d'IP LoadBalancer.
6. Créez un Service `LoadBalancer` et vérifiez l'IP externe, les sessions BGP, les routes apprises sur le routeur et l'ECMP.
7. Simulez l'absence de route de retour ou un mauvais AS : documentez le symptôme côté client et côté contrôleur. Corrigez.
8. Vérifiez qu'un client hors cluster peut joindre le Service et qu'un client qui contourne le LB n'obtient pas l'IP.

### Partie C : Multi-cluster

9. Créez deux clusters avec des CIDR **disjoints** (par exemple `10.10.0.0/16` et `10.20.0.0/16`) et un DNS/MCS ou Cilium Cluster Mesh.
10. Exportez un Service du cluster A, vérifiez la résolution `clusterset.local` depuis le cluster B et le trafic effectif.
11. Coupez le cluster A ou le lien, vérifiez le basculement si vous avez un backend dans le cluster B, le temps de convergence et l'état DNS/ServiceImport.
12. Rédigez un tableau : prérequis, découverte, datapath, chiffrement, basculement, limites de votre solution.

### Critères de réussite

- [ ] Vous avez sélectionné les Pods d'egress par politique et vérifié l'IP source réelle.
- [ ] Vous avez annoncé et vérifié un préfixe BGP et une route de retour.
- [ ] Vous avez résolu et joint un Service inter-cluster avec des CIDR disjoints.
- [ ] Vous avez identifié au moins un risque (CIDR overlap, DNS, confiance, latence) et son contrôle.

## 3.6 Quiz

1. Pourquoi le buffering d'un proxy dégrade-t-il l'expérience d'un LLM streamé, et comment le vérifier ?
2. Quels réglages de timeout faut-il revoir pour une génération qui dure plusieurs minutes ?
3. Expliquez la différence entre MetalLB en mode L2 et en mode BGP.
4. Qu'est-ce qu'un egress gateway et comment prouver qu'un Pod sort par l'IP attendue ?
5. Pourquoi les CIDR de Pods et de Services doivent-ils être disjoints en multi-cluster ? Que faire s'ils se chevauchent ?
6. À quoi sert l'affinité de cluster dans Cilium Cluster Mesh ?
7. Quels risques de sécurité accompagne l'annonce BGP d'IP internes ?

<details>
<summary>Réponses</summary>

1. Le proxy attend d'avoir assez de données (ou la fin de la réponse) avant de renvoyer, ce qui retarde le premier octet et casse l'effet de streaming. Vérifiez avec `curl -N` et `time_starttransfer`/TTFB, ou en observant les chunks arriver ; désactivez le buffering ou utilisez un mode compatible.
2. Le read/idle timeout du proxy et du LoadBalancer, le timeout de requête/backend de la route, le keepalive des connexions, les timeouts d'écriture et de réponse ; ils doivent dépasser la durée légitime de la requête sans être infinis.
3. En L2, un nœud répond en ARP/NDP pour l'IP et tout le trafic passe par lui. En BGP, les nœuds annoncent l'IP au réseau et les routeurs peuvent répartir par ECMP et converger en cas de panne.
4. Un point de sortie contrôlé pour tout ou partie du trafic. On le prouve avec une politique sélective, un nœud egress identifié, et une observation de l'IP source par un service externe (ou capture), plus les compteurs/politiques du CNI.
5. Pour éviter que deux Pods de clusters différents aient la même IP et que les routes/DNS ne sachent plus vers quel cluster envoyer. En cas de chevauchement : réadressage d'un cluster, NAT/proxy, ou architecture à passerelles applicatives ; le plus sûr est de planifier des plages disjointes.
6. Elle privilégie les endpoints du cluster local pour un Service global et ne bascule vers l'autre cluster que si nécessaire, réduisant la latence et le trafic inter-cluster.
7. Fuite de préfixes internes vers l'Internet ou attraction de trafic non souhaité, détournement de trafic, blocage par filtres, et exposition d'IP de Pods à des réseaux non autorisés. Filtrez les annonces, utilisez des plages dédiées, max-prefix et communautés.
</details>
<!-- DETAIL:FIN -->
