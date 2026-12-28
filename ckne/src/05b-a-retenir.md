# À retenir — Kubernetes Networking (préparation CKNE)

Cette fiche résume l'essentiel avant l'examen CKNE (*Certified Kubernetes Network Engineer*), un entretien ou une revue. Elle ne remplace pas les TP : on vérifie un chemin réseau en manipulant CNI, Services, politiques et captures. Dans un hedge fund, une coupure de flux marché coûte cher : on diagnostique par preuves observables.

## Les notions expliquées simplement

### 1. CNI, IPAM et briques Linux
Un **CNI** (*Container Network Interface*) est le contrat par lequel le kubelet, l'agent de nœud, appelle un plugin pour brancher chaque Pod ; l'**IPAM** (*IP Address Management*) attribue les adresses du **Pod CIDR**, sans NAT (traduction d'adresses) entre Pods. Dessous, un **namespace réseau** isole les interfaces du conteneur, une **veth** (*virtual Ethernet*) est une paire d'interfaces virtuelles reliée comme un câble à un bridge ou à l'hôte, et le noyau route selon sa table. **Analogie** : appartement, câble vers le couloir, plan de l'immeuble. **Pourquoi ça compte** : `nsenter`, `ip route` et `tcpdump` montrent le vrai chemin ; un pool épuisé coupe la connectivité.

### 2. Service, kube-proxy et datapath
Un **Service** offre une adresse virtuelle stable, la **ClusterIP**, et un nom DNS, mais aucun processus n'écoute dessus. **kube-proxy** programme les règles de chaque nœud dans **iptables**/**nftables** ou **IPVS** (*IP Virtual Server*), ou un CNI à base d'**eBPF** (programmes filtrés exécutés dans le noyau) prend le relais : un **DNAT** réécrit la destination vers un Pod, et **conntrack** mémorise la traduction. **Analogie** : un standard et son annuaire, l'**EndpointSlice** des postes prêts. **Pourquoi ça compte** : un endpoint non prêt, un `targetPort` faux ou des règles désynchronisées créent des timeouts intermittents.

### 3. DNS et CoreDNS
**CoreDNS** est le serveur DNS (*Domain Name System*) du cluster et résout Services et Pods. Le fichier `/etc/resolv.conf` des Pods contient les suffixes `search` et `ndots:5`, qui dictent l'ordre d'essai des noms. **Analogie** : un annuaire avec ses règles de recherche. **Pourquoi ça compte** : beaucoup de « Services tombés » sont des pannes DNS, et un `default-deny` sans UDP ni TCP 53 vers CoreDNS casse tout dès que le cache expire.

### 4. Gateway API et TLS
La **Gateway API** expose en **L4** (transport TCP/UDP) et **L7** (application HTTP/gRPC) via **GatewayClass**, **Gateway** (écouteur) et **HTTPRoute** (règles). **TLS** (*Transport Layer Security*) est soit terminé par le proxy qui lit la requête, soit passé en transparence ; un **ReferenceGrant** autorise une route à viser un backend d'un autre namespace. **Analogie** : réception, panneau d'orientation, badge. **Pourquoi ça compte** : `Accepted` ne prouve pas que le trafic passe ; un mauvais **SAN** (nom couvert) ou une route orpheline cassent l'exposition.

### 5. Trafic LLM et streaming
Un **LLM** (grand modèle de langage) répond souvent en flux continu (**SSE**, *Server-Sent Events*) pendant plusieurs minutes. On mesure le **TTFT** (*Time To First Token*, délai avant le premier token) et le **TPOT** (*Time Per Output Token*, rythme entre tokens), que le **KV cache** (cache des préfixes) influence ; la **backpressure** ralentit quand le backend sature. **Analogie** : prefill prépare les ingrédients, decode sert les plats un par un. **Pourquoi ça compte** : buffering, timeout court ou retries automatiques dégradent le signal et peuvent doubler la facture GPU.

### 6. BGP, egress et multi-cluster
**BGP** (*Border Gateway Protocol*) échange des routes entre **AS** (*Autonomous Systems*, domaines de routage) et annonce les préfixes de Pods ou Services au réseau physique ; **MetalLB** fournit des IP de LoadBalancer, et un **egress gateway** impose une IP source stable. Les **MCS** (*Multicluster Services*) exposent un Service entre clusters via `ServiceExport`/`ServiceImport`, tandis que **Cluster Mesh** et **Submariner** relient les clusters par tunnels. **Analogie** : panneaux routiers, portail unique, annuaire partagé. **Pourquoi ça compte** : un partenaire peut exiger une IP en liste blanche, et un préfixe non accepté rend le failover inopérant.

### 7. NetworkPolicy et AdminNetworkPolicy
Une **NetworkPolicy** sélectionne des Pods par labels et autorise des flux en L3/L4. Dès qu'elle couvre une direction (entrée ou sortie), le reste est refusé dans cette direction ; les politiques s'additionnent, avec un ET dans un bloc et un OU entre éléments d'une liste. Une **AdminNetworkPolicy** impose des règles cluster-wide avant les politiques applicatives. **Analogie** : chaque porte a sa liste d'invités, le videur (le CNI) applique le contrôle. **Pourquoi ça compte** : un oubli d'Egress DNS ou un CNI qui ignore la politique donne une fausse sécurité ; testez aussi un flux voisin refusé.

### 8. Chiffrement, identité et observabilité
**WireGuard** ou **IPsec** chiffre le transport entre nœuds sans prouver l'identité applicative ; **mTLS** (*TLS mutuel*) et **SPIFFE/SPIRE** (*Secure Production Identity Framework for Everyone*, certificats **SVID**) authentifient les charges, puis une politique autorise ou refuse. L'observabilité combine métriques (**PromQL**, langage de requête Prometheus), traces (OpenTelemetry, spans) et logs ou flux (Hubble). **Analogie** : un tunnel, un badge, des caméras. **Pourquoi ça compte** : chiffrer n'empêche pas un Pod compromis de parler à ses voisins ; sans traces, le client découvre la panne avant vous.

## L'essentiel en 10 idées

1. **Chaque Pod a une IP joignable directement.** CNI et IPAM réalisent cette promesse ; le piège est de raisonner en NAT ou d'ignorer l'épuisement.

2. **Le réseau Kubernetes reste un réseau Linux.** Namespaces, veth, routes et conntrack sont la réalité ; le piège est d'accuser Kubernetes sans inspecter le noyau.

3. **Un Service n'est pas un serveur.** La ClusterIP est une règle de traduction ; un `ping` dessus ne prouve rien. Vérifiez l'EndpointSlice et le datapath.

4. **Un Service sain a des endpoints prêts.** Un selector ou un `targetPort` faux retire les backends sans message ; testez le nom, la ClusterIP, puis le Pod.

5. **Le DNS est le premier suspect.** `ndots` et `search` multiplient les requêtes ; autorisez UDP et TCP 53 vers CoreDNS en Egress.

6. **La politique est une intention, pas une garantie.** Le CNI doit l'implémenter ; un objet accepté peut ne rien filtrer. Testez l'autorisé et le refusé.

7. **Chiffrement, identité et autorisation sont séparés.** WireGuard protège le lien, mTLS/SPIFFE prouve l'identité, la politique décide de l'accès.

8. **Gateway API sépare l'infrastructure de la route.** Lisez les statuts du Gateway et de l'HTTPRoute, le SAN et le ReferenceGrant avant de conclure.

9. **Le streaming LLM a son propre budget de latence.** Sans buffering, avec timeouts longs, retries bornés et routage conscient du KV cache, TTFT et TPOT tiennent.

10. **BGP et multi-cluster se vérifient de bout en bout.** Session établie ne veut pas dire préfixe accepté ; contrôlez l'IP source réelle et l'absence de chevauchement de CIDR.

## Le modèle mental en une page

```text
Client (Pod A) ── nom DNS → CoreDNS → ClusterIP
   ▼
kube-proxy / eBPF : backend ready (EndpointSlice) + DNAT
   ▼
CNI : veth → bridge/overlay → nœud distant (WireGuard/IPsec)
   ▼
Pod B (targetPort) → retour via conntrack

Transverse : NetworkPolicy, mTLS/SPIFFE, métriques, traces, flow logs
```

Lisez le flux du nom vers le Pod avec un signal par étage : DNS, EndpointSlice, règles, route, capture. Politiques et identité encadrent le trajet ; métriques, traces et logs disent où le paquet s'est perdu.

## Gestes et commandes réflexes

| Situation | Commande / action | Ce qu'on regarde | Piège |
|---|---|---|---|
| Pod sans connectivité | `kubectl describe pod`, événements, `/etc/cni/net.d/` | Erreurs CNI, IP | Lire sans les événements |
| Échec DNS | `netshoot` : `dig`, `getent hosts`, `/etc/resolv.conf` | `NXDOMAIN`/`SERVFAIL`, `ndots` | Oublier TCP 53 ou le cache |
| Service muet | `get svc`, `get endpointslice -o yaml`, `curl` nom puis IP | Endpoints `ready`, `targetPort` | Conclure depuis un `ping` |
| Flux refusé | Toutes les politiques, logs CNI, `hubble observe` | Politique qui sélectionne le Pod, DROP | Ne lire que la politique créée |
| Paquet perdu | `tcpdump -ni any`, `nsenter -t <pid> -n` | Interface, MTU, retrans | Capturer dans le mauvais namespace |
| Exposition Gateway | `get gateway,httproute -o yaml`, `openssl s_client` | Conditions, SAN, ReferenceGrant | Lire seulement `Accepted` |
| BGP ou egress | `cilium bgp peers`, `ip route`, service d'écho | Préfixe accepté, IP source réelle | Session BGP up mais route absente |
| Latence LLM | Métriques TTFT/TPOT, logs proxy, `ss -tin` | Buffering, timeouts, retries, files | Retry automatique sur surcharge |

## Erreurs fréquentes et corrections

| Erreur | Conséquence | Correction |
|---|---|---|
| Croire qu'une NetworkPolicy s'applique | Fausse assurance, trafic non filtré | Vérifier le support du CNI, tester autorisé et refusé |
| `policyTypes: [Egress]` sans règle DNS | Résolution cassée après quelques secondes | Autoriser UDP et TCP 53 vers CoreDNS |
| Confondre ET et OU dans les sélecteurs | Namespace ou Pod ouvert trop largement | Relire chaque bloc, tester par labels |
| Diagnostiquer un Service au `ping` | Conclusion erronée | Tester en TCP par nom puis IP |
| Certificat valide mais mauvais SAN | Échec TLS | Vérifier SAN et chaîne avec `openssl` |
| Proxy qui bufferise un flux LLM | TTFT catastrophique | Désactiver le buffering, allonger les timeouts |

## Ce qu'il faut savoir expliquer à l'oral

**Comment un paquet atteint-il un Service ?** CoreDNS donne la ClusterIP ; les règles du nœud choisissent un backend prêt, appliquent un DNAT, et conntrack réécrit le retour.

**Quelle différence entre Ingress et Egress ?** L'Ingress contrôle l'entrée vers le Pod, l'Egress la sortie ; dès qu'une politique couvre une direction, le reste y est refusé et les politiques s'additionnent.

**Pourquoi un Service sans endpoints ?** Le selector ne matche aucun Pod, la readiness échoue ou le `targetPort` est faux ; `ready` vaut `false` ou pointe vers un mauvais port.

**Chiffrement de nœud, mTLS et SPIFFE : quelle différence ?** WireGuard/IPsec protège le transport ; mTLS authentifie mutuellement les services ; SPIFFE/SPIRE fournit une identité de charge rotative, à combiner avec une autorisation.

**Comment diagnostiquer une latence LLM ?** Distinguer file, prefill et réseau, lire TTFT et TPOT, vérifier buffering, timeouts, retries et cache hit.

**Comment vérifier une exposition Gateway ?** Lire les conditions du Gateway et de l'HTTPRoute, le SAN et le ReferenceGrant, puis tester avec `curl --resolve` ou `openssl s_client`.

## Mini-scénario

1. **Alerte** : après un durcissement, le moteur de risque subit des timeouts vers un service de prix ; le p99 passe de 20 ms à 2 s.
2. **Constater** : les endpoints sont prêts et le Pod répond en direct ; `curl` par nom échoue parfois, par IP de Pod il fonctionne.
3. **Confirmer** : un `default-deny` sélectionne le client en Egress ; le flux applicatif est autorisé mais DNS manque ; les logs CNI montrent des drops UDP 53.
4. **Corriger** : ajouter l'Egress UDP et TCP 53 vers CoreDNS, valider par `getent hosts` et `curl`, et vérifier qu'un flux voisin reste refusé.
5. **Vérifier et apprendre** : le p99 revient à 20 ms ; on ajoute un test DNS à la checklist.

## Si vous ne retenez que cinq choses

Le réseau Kubernetes est du Linux : namespaces, veth, routes et conntrack sont vos premières preuves.

Un Service traduit vers des endpoints prêts ; ce n'est jamais un serveur sur la ClusterIP.

Une politique réseau est une intention additive appliquée par le CNI : `default-deny`, DNS explicite, tests positif et négatif.

Chiffrer, authentifier et autoriser sont trois contrôles distincts : tunnel, mTLS/SPIFFE, puis politique.

On prouve un chemin par DNS, EndpointSlice, datapath et capture, et on mesure le streaming LLM en TTFT et TPOT.
