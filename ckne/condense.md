# Version condensée — Kubernetes Networking (préparation CKNE)

Lecture 5 minutes. Chaque idée renvoie à la section complète correspondante. Un parcours rapide pour réviser avant l'examen, un entretien ou un incident réseau.

## L'essentiel en 7 idées

### 1. CNI, IPAM et briques Linux
Un **CNI** (Container Network Interface) est le contrat par lequel kubelet appelle un plugin pour brancher chaque Pod au réseau ; l'**IPAM** (IP Address Management) attribue les adresses du **Pod CIDR**, la plage des Pods. En dessous, un namespace réseau isole les interfaces, une **veth** (câble virtuel) relie le conteneur au bridge, et le noyau route les paquets. Pensez à un appartement relié au couloir par un câble : `nsenter`, `ip route` et `tcpdump` montrent le vrai chemin.

[Approfondir : CNI, IPAM et primitives Linux →](cours-complet.html#13-la-specification-cni)

### 2. Service et datapath
Un **Service** offre une adresse virtuelle stable, la **ClusterIP**, et un nom DNS, mais aucun processus n'écoute sur cette adresse. kube-proxy programme alors des règles iptables, nftables ou **IPVS** (IP Virtual Server), ou un CNI à base d'**eBPF** (programmes filtrés exécutés dans le noyau) réécrit la destination vers un Pod prêt, tandis que conntrack (table des connexions suivies) mémorise la traduction. Un Service n'est pas un serveur : vérifiez les **EndpointSlices** (listes de backends prêts) et le datapath.

[Approfondir : Service, kube-proxy et datapath →](cours-complet.html#21-service-une-adresse-virtuelle-pas-un-serveur)

### 3. DNS et CoreDNS
**CoreDNS** est le serveur DNS (Domain Name System) du cluster : il résout les noms des Services et des Pods. Le fichier `/etc/resolv.conf` des Pods contient les suffixes `search` et `ndots:5`, qui décident de l'ordre des essais et peuvent multiplier les requêtes. Beaucoup de « Services tombés » sont des pannes DNS, souvent aggravées par un filtrage Egress qui oublie le port 53.

[Approfondir : DNS et CoreDNS →](cours-complet.html#23-dns-dans-kubernetes)

### 4. NetworkPolicy et AdminNetworkPolicy
Une **NetworkPolicy** sélectionne des Pods par labels et autorise des flux dans les couches IP et transport (L3/L4) ; dès qu'elle couvre une direction (Ingress ou Egress), tout le reste y est refusé. Les politiques s'additionnent, avec un ET à l'intérieur d'un bloc et un OU entre les éléments d'une liste. Une **AdminNetworkPolicy** impose des règles à l'échelle du cluster, mais seul un CNI qui l'implémente la rend effective.

[Approfondir : NetworkPolicy et pièges →](cours-complet.html#41-networkpolicy-le-modele-et-ses-pieges)

### 5. Gateway API et TLS
La **Gateway API** expose le trafic en **L4** (transport TCP/UDP) et **L7** (application HTTP/gRPC) via les objets GatewayClass, Gateway et HTTPRoute. **TLS** (Transport Layer Security) est terminé par le proxy ou passé en transparence, et un **ReferenceGrant** autorise une route à viser un backend d'un autre namespace. Le statut `Accepted` ne suffit pas : contrôlez aussi le **SAN** (nom couvert par le certificat), la chaîne et la route complète.

[Approfondir : Gateway API et TLS →](cours-complet.html#24-gateway-api-exposer-du-l4-et-du-l7)

### 6. BGP, egress et multi-cluster
**BGP** (Border Gateway Protocol) échange des routes entre systèmes autonomes et annonce les préfixes de Pods ou Services au réseau physique. MetalLB fournit des adresses de type LoadBalancer et un egress gateway impose une IP source stable, parfois exigée par un partenaire. En multi-cluster, les **MCS** (Multicluster Services) exposent un Service entre clusters, mais une session BGP établie ne garantit pas que le préfixe soit accepté.

[Approfondir : BGP, egress et multi-cluster →](cours-complet.html#32-exposer-des-reseaux-avec-bgp-et-metallb)

### 7. Chiffrement, identité et observabilité
WireGuard ou IPsec chiffrent le transport entre nœuds sans prouver l'identité applicative ; **mTLS** (TLS mutuel) et **SPIFFE/SPIRE** (cadre d'identité de charge) fournissent des certificats tournants, les **SVID**, pour authentifier les charges. L'observabilité complète le tableau avec les métriques **PromQL** (langage de requête Prometheus), les traces OpenTelemetry et les logs de flux. Chiffrer, authentifier et autoriser sont trois contrôles séparés : un tunnel n'empêche pas un Pod compromis de parler à ses voisins.

[Approfondir : Identité des charges et mTLS →](cours-complet.html#45-identite-des-charges-spiffespire-et-mtls)

## Les 5 pièges à éviter

- Croire qu'un `ping` vers la ClusterIP prouve qu'un Service fonctionne : testez en TCP, par nom puis par IP de Pod.
- Oublier l'Egress UDP et TCP 53 vers CoreDNS après un `default-deny`, puis accuser Kubernetes.
- Confondre ET et OU dans les sélecteurs d'une NetworkPolicy, ou la croire appliquée sans vérifier le CNI.
- Conclure depuis `Accepted` sur une Gateway ou un HTTPRoute sans contrôler SAN, ReferenceGrant et certificat.
- Diagnostiquer au hasard sans lire DNS, EndpointSlice, règles du datapath, routes et capture dans le bon namespace.

## Si vous ne retenez que cinq choses

- Le réseau Kubernetes est du Linux : namespaces, veth, routes et conntrack sont les preuves.
- Un Service traduit vers des endpoints prêts ; la ClusterIP n'est pas un serveur.
- Une NetworkPolicy est une intention additive : deny par défaut, DNS explicite, tests positifs et négatifs.
- Chiffrer, authentifier et autoriser sont trois contrôles distincts.
- On prouve un chemin par DNS, EndpointSlice, datapath et capture.
