# Annexe A : Glossaire

<!-- ESSENTIEL:DEBUT -->
## En bref

Ce chapitre (Annexe A : Glossaire) complète le cours : il précise le cadre, les règles ou les ressources utiles.

## Parcours du chapitre

- Lisez le détail ci-dessous pour les exemples, les tableaux et les références.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
| Terme | Définition |
|---|---|
| **ACL** | Liste de contrôle d'accès ; filtre le trafic selon des critères (source, destination, port, protocole). |
| **AdminNetworkPolicy** | CRD de politique réseau de niveau cluster, prioritaire sur les NetworkPolicy, pour imposer des règles de base. |
| **AS** | Autonomous System ; domaine de routage BGP identifié par un numéro. |
| **BGP** | Border Gateway Protocol ; protocole d'échange de routes entre systèmes autonomes, utilisé pour annoncer des préfixes de Pods, de Services ou de LoadBalancer. |
| **Calico** | CNI et moteur de politique réseau (L3/BGP, IPIP, VXLAN, eBPF) avec IPAM et ressources CRD. |
| **Cilium** | CNI basé sur eBPF, avec politique L7, observabilité Hubble, BGP et multi-cluster. |
| **CNI** | Container Network Interface ; spécification d'exécutables appelés par le kubelet pour attacher un Pod au réseau. |
| **ClusterIP** | Adresse virtuelle d'un Service dans le cluster, gérée par kube-proxy ou un datapath eBPF. |
| **CoreDNS** | Serveur DNS du cluster, configurable par le ConfigMap `coredns` (Corefile). |
| **conntrack** | Suivi des connexions du noyau ; essentiel pour le NAT, les politiques et le diagnostic. |
| **Dataplane** | Chemin réel des paquets (bridge, veth, iptables/nftables, eBPF, règles de commutateur). |
| **Dual-stack** | Attribution simultanée d'une IPv4 et d'une IPv6 à un Pod ou un Service. |
| **eBPF** | Exécution de programmes vérifiés dans le noyau, utilisée pour le routage, le load-balancing et l'observabilité. |
| **Egress gateway** | Point de sortie contrôlé pour le trafic d'un sous-ensemble de Pods, permettant une IP source stable et des politiques. |
| **EndpointSlice** | Objet discovery.k8s.io découpant les endpoints d'un Service, avec informations de disponibilité et de topologie. |
| **ExternalName** | Type de Service renvoyant un CNAME DNS, sans routage IP. |
| **Gateway API** | Ensemble de ressources (GatewayClass, Gateway, HTTPRoute, etc.) pour exposer des applications en L4/L7. |
| **Geneve** | Protocole d'encapsulation (UDP) utilisé par certains CNI (OVN, Antrea). |
| **Headless Service** | Service avec `clusterIP: None` ; le DNS renvoie les IP des Pods. |
| **Hubble** | Observabilité réseau de Cilium : flux, verdicts, métriques et dépendances. |
| **Ingress** | Ancienne ressource d'exposition HTTP ; remplacée progressivement par Gateway API. |
| **IPAM** | IP Address Management ; attribution, réservation et libération des adresses de Pods. |
| **IPIP** | Encapsulation IP-dans-IP utilisée notamment par Calico. |
| **IPVS** | Virtual Server du noyau Linux, mode possible de kube-proxy. |
| **kube-proxy** | Composant (DaemonSet) qui programme le load-balancing des Services sur chaque nœud, sauf s'il est remplacé. |
| **kubelet** | Agent de nœud qui crée les Pods et appelle le CNI. |
| **LoadBalancer** | Type de Service exposant une adresse externe via un contrôleur (cloud, MetalLB, etc.). |
| **MetalLB** | Implémentation de LoadBalancer pour clusters bare metal, en L2 ou BGP. |
| **mTLS** | TLS mutuel : le client et le serveur présentent et vérifient chacun un certificat. |
| **Multus** | Méta-plugin CNI créant des interfaces réseau supplémentaires via des NetworkAttachmentDefinition. |
| **Multicluster Services (MCS)** | API (ServiceExport/ServiceImport) pour découvrir et joindre des Services entre clusters. |
| **Namespace (Linux)** | Isolation des interfaces, routes et sockets dans un conteneur ou une sandbox. |
| **NetworkAttachmentDefinition** | CRD Multus décrivant un réseau secondaire (type de plugin, IPAM, master). |
| **NetworkPolicy** | Ressource Kubernetes contrôlant le trafic L3/L4 entrant et sortant des Pods sélectionnés. |
| **nftables** | Cadre de filtrage de paquets du noyau, successeur d'iptables, intégrable à kube-proxy. |
| **NodePort** | Type de Service ouvrant un port sur chaque nœud. |
| **OpenTelemetry** | Standards et SDK pour métriques, traces et logs ; propagation W3C `traceparent`. |
| **Pod CIDR** | Plage d'adresses allouée aux Pods du cluster, découpée en blocs par nœud. |
| **PromQL** | Langage de requête de Prometheus. |
| **Service CIDR** | Plage des adresses ClusterIP, distincte du Pod CIDR. |
| **Service Mesh** | Couche proxy (Envoy, Linkerd, etc.) fournissant mTLS, routage L7, politiques et télémétrie. |
| **SPIFFE** | Standard d'identité de charge (`spiffe://trust-domain/path`) avec SVID X.509/JWT. |
| **SPIRE** | Implémentation de SPIFFE (serveur, agents, attestation, Workload API). |
| **StatefulSet** | Contrôleur donnant des noms et identités stables aux Pods ; souvent associé à un Service headless. |
| **Submariner** | Connecteur multi-cluster (passerelles, tunnels chiffrés, ServiceExport/ServiceImport, DNS). |
| **SVID** | SPIFFE Verifiable Identity Document ; certificat ou jeton portant l'identité SPIFFE. |
| **Topology-aware routing** | Acheminement privilégiant les backends proches (même nœud ou même zone) pour réduire latence et coûts. |
| **TTFT** | Time To First Token ; délai avant le premier token d'une réponse LLM. |
| **TPOT** | Time Per Output Token ; délai moyen entre tokens générés. |
| **veth** | Paire d'interfaces virtuelles reliant un namespace réseau à un bridge ou à l'hôte. |
| **VXLAN** | Encapsulation L2-dans-UDP utilisée par de nombreux CNI pour créer un réseau overlay. |
| **WireGuard** | VPN moderne du noyau, utilisé pour chiffrer le trafic entre nœuds. |
| **Zone** | Domaine de défaillance (souvent un datacenter ou une zone cloud) utilisé par la topologie. |
<!-- DETAIL:FIN -->
