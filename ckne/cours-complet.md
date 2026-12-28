# Avant-propos — mode d'emploi

Ce cours prépare à la certification **CKNE — Certified Kubernetes Network Engineer**, lancée par la CNCF et la Linux Foundation le **10 novembre 2026**. Il s'adresse aux administrateurs Kubernetes, SRE, platform engineers, ingénieurs réseau et sécurité qui savent déjà exploiter un cluster (niveau CKA) et veulent maîtriser la couche réseau : CNI, IPAM, Services, DNS, Gateway API, routage avancé, politiques, chiffrement, identité et observabilité.

L'examen CKNE est **pratique** : deux heures sur un bureau Linux distant, des tâches à résoudre avec le terminal et des interfaces web, sans QCM. Ce cours suit exactement le blueprint officiel et privilégie les gestes, les commandes, les YAML, les chemins de paquets et les méthodes de diagnostic.

> **Avertissement**
> Les commandes de ce cours modifient des clusters, des interfaces, des règles nftables/iptables, des routes et des certificats. Travaillez sur un cluster de lab (kind, k3s, minikube ou cluster jetable), jamais sur un cluster partagé sans autorisation. Les noms de CRD, les versions d'API Gateway API, les fonctionnalités Cilium/Calico/Envoy Gateway et les options du noyau évoluent : vérifiez `kubectl api-resources`, les CRD installés et la documentation de votre version avant l'examen.

## Ce que dit le blueprint officiel

**Examen** : 120 minutes, performance-based, proctorisé, en anglais, bureau Linux distant. Seuil de réussite : **67 %**. Validité : **2 ans**. Un retake inclus, éligibilité de 12 mois. Simulateur Killer.sh : deux tentatives de 36 heures. Prix public : 445 USD (offres pass/PATHWAY selon la Linux Foundation). Aucun prérequis formel, mais le niveau CKA est supposé acquis. À partir du **15 février 2027**, CKNE est requis pour le statut **Kubestronaut**.

| Domaine | Poids | Contenu |
|---|---|---|
| **1 — Core Infrastructure and CNI** | **15 %** | Installer/configurer les plugins CNI, IPAM et Pod CIDR, outils Linux (iptables, ip, tcpdump), connectivité Pod, Pods multi-interfaces |
| **2 — Service Networking and DNS** | **25 %** | Services L4, kube-proxy et alternatives CNI, CoreDNS, diagnostic du trafic Service, disponibilité des endpoints, Gateway API (Gateway, HTTPRoute) |
| **3 — Advanced Traffic Management** | **20 %** | Optimisation du trafic LLM, routage pour exposer les réseaux (BGP), egress gateways, découverte inter-clusters et répartition de charge |
| **4 — Network Security and Policy** | **25 %** | NetworkPolicies, chiffrement au niveau nœud et Pod, certificats TLS pour Gateway API, authentification/autorisation au niveau Pod |
| **5 — Observability** | **15 %** | Santé réseau par métriques, performance de bout en bout par tracing, audit du trafic par logs |

**Durée du cours** : environ 29 heures de contenu structuré, TP inclus (3 à 4 jours selon le rythme), plus 2 h d'examen blanc. **Niveau** : intermédiaire à avancé. **Prérequis** : Linux réseau (namespaces, veth, bridges, routes, iptables/nftables, `ip`, `ss`, `tcpdump`, `dig`), Kubernetes niveau CKA (`kubectl`, YAML, Pods, Services, CoreDNS, NetworkPolicy, EndpointSlices, TLS/PKI).

## Parcours et travaux pratiques

| Module | Contenu | TP |
|---|---|---|
| **1 — Cœur réseau, CNI et IPAM** | Modèle réseau Kubernetes, netns/veth/bridge, spécification CNI, CNI plugins, IPAM/CIDR, Multus et Pods multi-interfaces, diagnostic paquet par paquet | TP 1 : rayons X d'un Pod, CNI, Multus et capture |
| **2 — Services, DNS et Gateway API** | Chemin d'un paquet Service, kube-proxy (iptables/IPVS/nftables) et eBPF, EndpointSlices, CoreDNS, Gateway API L4/L7, diagnostic | TP 2 : publier une application, DNS et Gateway API |
| **3 — Trafic avancé** | Trafic sensible à la latence et LLM, BGP et annonce de routes, egress gateways, multi-cluster (MCS, Cluster Mesh, Submariner) | TP 3 : egress contrôlé, BGP et multi-cluster |
| **4 — Sécurité et politiques** | NetworkPolicy et moindre privilège, AdminNetworkPolicy, chiffrement nœud/Pod, TLS Gateway API, SPIFFE/SPIRE, authn/authz Pod | TP 4 : zéro confiance, TLS et identité de charge |
| **5 — Observabilité** | Métriques réseau, PromQL, tracing OpenTelemetry, logs et audit, corrélation, méthode de diagnostic | TP 5 : incidents réseau et postmortem |

Les corrigés des TP et de l'examen sont en **annexe E**. Les annexes comprennent un glossaire (A), des checklists et modèles YAML (B), une bibliographie de sources primaires (C) et un aide-mémoire de commandes (D).

## Les principes directeurs

1. **Le paquet ne ment pas.** DNS, EndpointSlice, Service, politique, CNI, conntrack : chaque couche a des compteurs et des traces. Remontez le chemin dans l'ordre au lieu de deviner.
2. **Le réseau Kubernetes est un réseau Linux.** netns, veth, routes, iptables/nftables, conntrack et sockets restent la base ; les CRD et les contrôleurs les programment.
3. **Le YAML décrit une intention, un contrôleur la réalise.** Vérifiez les `status`, les événements et les compteurs du datapath ; un objet `Accepted` n'est pas un trafic prêt.
4. **Le moindre privilège réseau est explicite.** Deny par défaut, autoriser le DNS, les sorties et les flux nécessaires ; tester l'absence de flux indésirable.
5. **Le chiffrement ne remplace ni l'identité ni l'autorisation.** WireGuard/IPsec protègent le transport, mTLS/SPIFFE authentifient les charges, les politiques autorisent.
6. **La sécurité de l'examen passe par la maîtrise du temps.** Lisez le contexte, sauvegardez les ressources, vérifiez avec des commandes, nettoyez les états partiels, passez les tâches bloquantes.
7. **Mesurez avant d'optimiser.** Pour l'IA et le temps réel, les métriques utiles sont la latence de queue, le TTFT, le TPOT, les réutilisations de cache et le temps passé dans chaque composant.

# Module 1 — Cœur réseau, CNI et IPAM

**Durée** : 5 h · **Objectif** : comprendre et administrer le réseau des Pods, du namespace Linux au plugin CNI, jusqu'aux Pods multi-interfaces.
**Prérequis** : niveau CKA, Linux réseau, `ip`, `iptables`/`nftables`, `tcpdump`, `nsenter`.

## 1.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> **Ce qu'il faut déjà maîtriser** : les namespaces réseau Linux (`ip netns`), les paires `veth`, les bridges, la table de routage (`ip route`, `ip rule`), `iptables`/`nftables`, `conntrack`, `tcpdump` et `nsenter`. Si un paquet traversant un namespace Linux vous paraît abstrait, revoyez d'abord : interface → route → voisin ARP → sortie sur le lien.
>
> | Terme | Définition précise | Piège / confusion fréquente |
> |---|---|---|
> | **Pod CIDR** | Plage d'adresses IP attribuées aux Pods, découpée en blocs par nœud ou par pool IPAM | Ne jamais la faire chevaucher le Service CIDR, le réseau des nœuds ou le réseau d'entreprise |
> | **Service CIDR** | Plage des IP virtuelles des Services (`ClusterIP`), choisie au démarrage de l'apiserver | Une ClusterIP n'est pas une interface ni un serveur ; elle n'existe que dans le datapath |
> | **Node CIDR** | Plage des adresses des machines qui hébergent les nœuds | Un Pod qui route vers un nœud utilise cette plage, pas le Pod CIDR |
> | **Sandbox** | Ensemble namespace réseau + interface loopback créé avant les conteneurs d'un Pod | Une sandbox peut exister sans conteneur applicatif prêt ; le CNI est appelé à ce stade |
> | **CNI** | Spécification d'exécutables (`ADD`, `DEL`, `CHECK`, `VERSION`) appelés par le kubelet pour brancher une sandbox | CNI n'est pas un produit : c'est un contrat ; un plugin l'implémente |
> | **Plugin CNI / conflist** | Binaire et fichier JSON décrivant la chaîne de plugins (`bridge`, `calico`, `cilium`, `portmap`…) | Le premier fichier `.conflist` par ordre lexicographique dans `/etc/cni/net.d/` est celui qui compte |
> | **IPAM** | Gestion des adresses : réserver, attribuer, libérer et éviter les doublons | Un Pod en `ContainerCreating` peut être un épuisement IPAM, pas un problème d'image |
> | **netns** | Namespace réseau Linux isolant interfaces, routes, règles, sockets et compteurs | Deux Pods sur le même nœud ne partagent ni table de routage ni cache ARP |
> | **veth** | Paire d'interfaces virtuelles formant un câble : une extrémité dans le Pod, l'autre dans l'hôte | `veth` n'est pas un bridge : le bridge agrège plusieurs extrémités hôte |
> | **Bridge** | Commutateur L2 logiciel (`cni0`, `docker0`, `br-*`) reliant les veth d'un même nœud | Un bridge ne route pas seul : il faut une IP de passerelle et `ip_forward=1` |
> | **Overlay** | Encapsulation des paquets Pod dans un en-tête externe (VXLAN, IPIP, Geneve, WireGuard) | Ajoute une surcharge : la MTU du Pod doit être réduite d'autant |
> | **Routage natif** | Les préfixes de Pods sont routés par le réseau sous-jacent (statique ou BGP), sans tunnel | Le réseau de retour doit connaître le préfixe, sinon le flux est asymétrique ou perdu |
> | **MTU** | Taille maximale d'une unité de transmission sur un lien | Une MTU trop grande laisse passer DNS/petits paquets mais bloque TLS et grosses réponses |
> | **conntrack** | Table du noyau suivant les connexions et leurs traductions NAT | Une connexion établie survit souvent à la suppression d'une règle jusqu'à expiration |
> | **eBPF** | Programmes vérifiés exécutés dans le noyau pour routage, filtrage, load-balancing et observabilité | Le datapath eBPF ne se lit pas avec `iptables-save` ; utilisez les outils du CNI |
> | **Multus / NAD** | Méta-plugin CNI et CRD `NetworkAttachmentDefinition` ajoutant des interfaces secondaires | Une interface secondaire a sa propre route et ses propres politiques ; identifiez quelle interface porte quel flux |
>
> **Analogie de départ** : un Pod est un appartement avec sa propre adresse (IP), la paire `veth` est le câble privé qui le relie au couloir, le bridge est le commutateur d'étage, et le CNI est le technicien qui branche le câble et installe les panneaux de signalisation (routes). Le Service, vu au module 2, sera plutôt un standard téléphonique : un numéro stable qui ne correspond à aucun appartement.
>
> **Lien avec le diagnostic** : chaque terme ci-dessus correspond à un point de contrôle. IPAM → `IPPool`/blocs épuisés ; veth/bridge → `ip -br link` et compteurs ; route → `ip route get` ; MTU → `ping -M do` ; conntrack → `conntrack -L -S` ; CNI → journaux kubelet/containerd et `FailedCreatePodSandBox`. Le module suit ce chemin dans l'ordre.

Le modèle réseau de Kubernetes repose sur une promesse simple : chaque **Pod** reçoit une adresse IP propre et peut joindre les autres Pods sans NAT. Pour tenir cette promesse, le cluster superpose trois plans d'adresses qui ne doivent jamais se chevaucher : le **Pod CIDR** (adresses des Pods, découpé par nœud ou par pool IPAM), le **Service CIDR** (adresses virtuelles des Services) et le **Node CIDR** (adresses des machines). Un chevauchement crée des routes ambiguës : un paquet destiné à un service ou à un Pod peut partir vers le mauvais réseau.

Le **CNI** (*Container Network Interface*) est un contrat entre le kubelet et un plugin réseau : à la création d'une sandbox, le kubelet appelle `ADD` avec un identifiant de sandbox ; le plugin crée les interfaces, routes et règles, puis renvoie l'IP, le masque, la passerelle et les routes. `DEL` libère l'interface et l'adresse. Le plugin peut utiliser des primitives Linux (namespaces, veth, bridges, iptables/nftables, routes) ou un datapath eBPF, et il délègue souvent l'attribution des adresses à un **IPAM** (par nœud, par pool, par CRD). Le Pod n'est donc pas « dans Kubernetes » : c'est un processus dans un namespace réseau Linux, relié aux autres par un câble virtuel et des routes.

Comprendre ce chemin est indispensable au diagnostic. Un Pod sans connectivité peut avoir un problème d'IPAM épuisé, de CNI non installé, de route absente, de politique réseau, de DNS ou de MTU d'encapsulation. Le module suit le paquet couche par couche et montre comment lire les interfaces, les routes, les voisinages et les compteurs côté nœud et côté Pod. Les Pods multi-interfaces (Multus) ajoutent plusieurs attachements CNI, chacun avec son réseau et ses politiques : il faut alors savoir quelle interface porte quel trafic.

## 1.1 Le modèle réseau de Kubernetes

Kubernetes impose quatre règles : chaque Pod a une **adresse IP unique dans le cluster**, chaque Pod peut joindre tous les autres **sans NAT**, les nœuds peuvent joindre les Pods (et inversement selon les politiques), et un Pod voit son propre trafic sortant et entrant avec la **même adresse**.

Le cluster superpose trois plans d'adresses distincts.

| Plan | Rôle | Exemple | Qui l'alloue |
|---|---|---|---|
| **Pod CIDR** (cluster CIDR) | Adresses des Pods | `10.244.0.0/16` | Le contrôleur ou le CNI selon le mode |
| **Service CIDR** | Adresses virtuelles des Services ClusterIP | `10.96.0.0/12` | kube-apiserver (`--service-cluster-ip-range`) |
| **Node CIDR** | Adresses des nœuds | `192.168.50.0/24` | L'infrastructure |

Ces plages **ne doivent jamais se chevaucher**, ni entre elles, ni avec les réseaux que les Pods doivent joindre (réseau d'entreprise, VPC, services externes, plage des métadonnées cloud `169.254.169.254`). Un chevauchement provoque des routes ambiguës : le paquet part vers le Pod au lieu du service, ou l'inverse.

Le Pod CIDR est découpé par nœud. Dans le mode classique, chaque nœud reçoit un bloc (`10.244.3.0/24` par exemple) et le CNI installe une route vers le bloc de chaque autre nœud. Les Pods d'un même nœud passent par le bridge local ; entre nœuds, le paquet est encapsulé (VXLAN, IPIP, Geneve, WireGuard) ou routé nativement (BGP, réseau L3 sous-jacent).

### Ce que « sans NAT » veut dire en pratique

Prenons un Pod client `10.244.1.5` sur le nœud A qui joint un Pod serveur `10.244.2.7` sur le nœud B. Le client route vers la passerelle du bridge (`10.244.1.1`), le paquet traverse la paire veth, arrive sur `cni0`, puis la table du nœud A reconnaît `10.244.2.0/24` et l'envoie vers le tunnel ou le next-hop L3 du nœud B, qui le livre au Pod serveur. L'adresse source reste `10.244.1.5` de bout en bout : c'est la règle « sans NAT » entre Pods, et c'est ce qui permet aux NetworkPolicies de raisonner sur des IP de Pods stables. Les exceptions sont le trafic externe NodePort/LoadBalancer (SNAT selon `externalTrafficPolicy`) et l'egress gateway (module 3). En overlay, l'en-tête externe transporte le paquet original : la MTU doit être réduite et une capture sur l'interface physique montre l'encapsulation.

```text
Pod A (10.244.1.5)                    Nœud A                         Nœud B                 Pod B (10.244.2.7)
┌──────────────┐   veth    ┌──────────────┐   vxlan/ipip    ┌──────────────┐   veth   ┌──────────────┐
│ eth0         │──────────▶│ caliA → cni0 │───────────────▶│ tunnel→cni0  │─────────▶│ eth0         │
│ route: def   │  sourçage │ route get    │  outer: nodeA  │ decap → veth │  L2      │ réponse vers │
│ via 10.244. │  natif    │ 10.244.2.7   │  → nodeB       │              │          │ 10.244.1.5   │
│              │           │ → tunnel eth0│                │              │          │              │
└──────────────┘           └──────────────┘                └──────────────┘          └──────────────┘
   src=10.244.1.5            MTU = 1500 - surcharge         retour: route inverse (conntrack / symétrie)
```

Lecture du schéma en quatre contrôles : (1) **Pod** — `ip route` montre-t-il la bonne passerelle et `ip neigh` la bonne MAC ? (2) **Nœud source** — `ip route get <PodB>` sort-il par le bon tunnel ou next-hop, avec l'encapsulation attendue ? (3) **Nœud destination** — le dé-encapsulation est-elle visible et le paquet livré au bon veth ? (4) **Retour** — la route de `PodB` vers `PodA` emprunte-t-elle le même chemin (symétrie) et conntrack est-il cohérent ? C'est exactement l'ordre des captures de la section 1.7.

> **En production / hedge fund**
> Dans une infrastructure de trading régulée, ce schéma est la pièce à produire lors d'un audit de segmentation : *quel flux, de quelle IP à quelle IP, par quel chemin, avec quel contrôle et quelle trace ?* Conservez la topologie du datapath (overlay vs routage natif, BGP annoncé, plages) dans le dossier d'architecture. Un auditeur DORA/NIS2 ne se contente pas d'un « c'est isolé » : il demande la preuve que le chemin inter-nœuds est bien celui attendu et que la capture ou les flow logs confirment le refus.

### Cycle de vie d'une adresse de Pod

```text
scheduler → liaison Pod/nœud → kubelet → sandbox → CNI ADD → IP attribuée
                                                    ↓
                                           IPAM réserve, datapath installé
```

1. Le scheduler choisit un nœud.
2. Le kubelet crée la sandbox : un namespace réseau et une interface loopback.
3. Le kubelet appelle le binaire CNI configuré avec `ADD` et un identifiant de sandbox.
4. Le plugin crée veth, bridge, routes et règles, puis renvoie l'IP, le masque, la passerelle et les routes.
5. Le kubelet crée les conteneurs et la sandbox est prête.
6. À la suppression, `DEL` libère l'interface et l'IPAM récupère l'adresse.

> **À l'examen**
> Une tâche « le Pod n'a pas de connectivité » peut venir d'une IPAM épuisée, d'un CNI en échec, d'une politique, d'un DNS ou d'une route. Le symptôme visible est identique ; la méthode de diagnostic doit discriminer la couche.

## 1.2 Les primitives Linux sous-jacentes

### Namespaces, veth et bridge

Un conteneur vit dans un namespace réseau : interfaces, routes, règles, sockets et compteurs conntrack lui sont propres. Le kubelet le manipule souvent via `nsenter -t <pid> -n`. Un Pod n'a pas de processus PID utilisable dans un nœud distant : sur le nœud, on retrouve le namespace du Pod via `/var/run/netns/cni-*` ou via le conteneur `pause`.

```bash
# Sur le nœud, lister les namespaces réseau des Pods vus par CRI
sudo crictl pods
sudo crictl inspectp <pod-id> | jq -r '.info.pid' 2>/dev/null
# ou en cgroup v2, retrouver le PID d'un conteneur pause
ps -ef | grep -E 'pause|/pause' | head

# Entrer dans le namespace et examiner interface, routes, voisins
sudo nsenter -t <pid> -n ip -br addr
sudo nsenter -t <pid> -n ip route
sudo nsenter -t <pid> -n ip neigh
sudo nsenter -t <pid> -n ss -lntup
```

**Lecture pas à pas** :
- `crictl pods` liste les sandboxes vues par le runtime CRI sur ce nœud ; chaque Pod y possède un identifiant de sandbox, distinct de l'UID Kubernetes.
- `crictl inspectp <pod-id> | jq -r '.info.pid'` extrait le PID du processus `pause` qui tient le namespace réseau. Si la sortie est vide, le Pod n'a pas de sandbox active : retournez aux événements (`FailedCreatePodSandBox`).
- `nsenter -t <pid> -n` exécute la commande **dans le namespace réseau du Pod**, pas sur l'hôte. C'est la seule façon fiable de voir ce que le conteneur voit.
- `ip -br addr` doit montrer `lo` et `eth0` avec l'IP du Pod ; une adresse manquante ou `DOWN` pointe vers le CNI ou le veth hôte.
- `ip route` doit montrer la route par défaut via la passerelle du CNI. Sans route par défaut, le Pod ne sort pas ; avec une route inattendue, vérifiez `ip rule`.
- `ip neigh` vide après un ping échoué révèle un problème ARP/L2 local (bridge, VLAN, veth down).
- `ss -lntup` vérifie que l'application écoute réellement sur le port attendu, et sur quelle adresse (`0.0.0.0` vs `127.0.0.1` — un piège classique où le Pod répond à lui-même mais pas aux autres).

**Sortie attendue** : une interface `eth0` avec `10.244.x.y/24`, une route `default via 10.244.x.1`, et le socket d'écoute. **Piège** : lancer `ip addr` sur l'hôte ne montre jamais l'IP du Pod (seulement le veth pair) ; il faut entrer dans le namespace. **Vérification** : `nsenter ... ip route get <ip-distante>` doit indiquer l'interface et la source attendues.

Côté hôte, le pair veth du Pod est visible avec `ip -br link` (souvent `lxc*`, `veth*` ou `cali*`). Son index :

```bash
ip -d link show cali1234abcd
ip link show | grep -E '^[0-9]+:' | head
cat /sys/class/net/cali1234abcd/iflink    # index de l'extrémité Pod
```

Un bridge local (`cni0`, `docker0`, `br-*`) relie les veth des Pods d'un même nœud. Un bridge n'a pas de routage par lui-même : il faut une IP sur une interface du bridge, une route dans le Pod via cette IP, et une route de retour sur le nœud.

Une paire veth est un câble virtuel : `eth0` vit dans le namespace du Pod, l'autre extrémité (`veth*`, `cali*`) dans l'hôte et est rattachée au bridge. Le bridge apprend les MAC en L2 et dirige le paquet vers le bon port ou la passerelle. Il ne décide jamais d'une route IP : si la destination n'est pas dans le sous-réseau du Pod, celui-ci passe par sa route par défaut, l'IP du bridge, et le noyau hôte effectue la recherche dans sa table. D'où la nécessité d'une IP de passerelle côté hôte et de `net.ipv4.ip_forward=1`. Chaque Pod a sa propre table de routage, son cache ARP et son suivi conntrack ; deux Pods du même nœud ne partagent ni routes ni compteurs.

### Routage

```bash
ip route show table main
ip route get 10.244.2.7
ip -4 route show default
ip rule show
sysctl net.ipv4.ip_forward
```

`net.ipv4.ip_forward=1` est nécessaire sur le nœud pour router entre interfaces. Le paquet d'un Pod vers un autre nœud suit : route du Pod → passerelle (IP du bridge ou adresse de lien) → table du nœud → route du bloc Pod distant → interface physique ou tunnel.

`ip route get 10.244.2.7` indique le chemin que le noyau choisirait, depuis quelle source et sur quelle interface ; un `via` inattendu doit faire examiner `ip rule show` et les tables secondaires. Vérifiez aussi `rp_filter` : en mode strict, un paquet dont la source n'est pas cohérente avec l'interface d'arrivée peut être jeté silencieusement, d'où des pannes asymétriques. Enfin, la route de retour doit exister : installer un préfixe de Pods sans retour vers le nœud source ne produit aucun trafic.

### iptables, nftables et conntrack

Selon la version de kube-proxy et la distribution, les règles peuvent être en **iptables legacy**, **iptables-nft**, **nftables** natif, en **IPVS**, ou remplacées par un datapath **eBPF**. Ne supposez jamais le mode : observez.

```bash
# Mode de kube-proxy
kubectl -n kube-system get configmap kube-proxy -o yaml | grep 'mode:'
# Compter les règles (attention : peut être très volumineux)
sudo iptables-save | wc -l
sudo iptables -t nat -S KUBE-SERVICES | head -40
sudo nft list tables
# Conntrack : suivre les traductions
sudo conntrack -L -p tcp --orig-port-dst 80 2>/dev/null | head
sudo conntrack -S
```

Le conntrack est le point de corrélation entre NAT de Service, politiques de trafic et retours asymétriques. Une entrée `ESTABLISHED` vers une IP de Pod inexistante est un symptôme classique d'EndpointSlice obsolète ou de Service sans endpoint.

Le noyau crée une entrée conntrack à partir du quintuplet (source, destination, protocole, ports) et y attache la traduction NAT. Quand un DNAT transforme `ClusterIP:80` en `PodIP:8080`, conntrack mémorise la correspondance ; le retour du Pod est reconverti vers `ClusterIP` sans règle inverse explicite. C'est aussi pourquoi supprimer une règle iptables ne coupe pas toujours une connexion établie : le flux reste dans conntrack jusqu'à expiration. `conntrack -L` affiche les tuples et compteurs, `conntrack -S` les échecs d'insertion ; vider conntrack (`-F`) coupe tous les flux du nœud.

### MTU

Chaque encapsulation (VXLAN = +50 octets, IPIP = +20, WireGuard = +60 à 80, Geneve = +50) réduit la MTU utile. Une MTU mal réglée bloque les gros paquets et les handshakes TLS : `curl` échoue sur les réponses volumineuses, DNS (souvent UDP 512/1232 octets) passe, `ping -M do` révèle la limite.

```bash
ip link show eth0 | grep mtu
ip link show cni0 | grep mtu
ping -M do -s 1472 10.244.2.7    # 1500 - 20 (IP) - 8 (ICMP)
ping -M do -s 1432 10.244.2.7    # 1460 = 1500 - 40 VXLAN/IPv4
```

Pour une MTU physique 1500 : bridge local 1500, VXLAN 1450 (1500 - 50) voire 1400 si surcharge ; WireGuard 1420 (1500 - 60 - 20 pour IP externe) selon l'implémentation. Calico et Cilium exposent la MTU dans leurs CNI networks/ConfigMap ou en mode auto.

> **Piège**
> `ip route get` affiche le chemin, pas nécessairement que le paquet l'emprunte : règles `ip rule`, VRF, table personnalisée ou route dans un autre namespace peuvent modifier le résultat. Vérifiez les tables si le résultat vous surprend.

## 1.3 La spécification CNI

CNI (Container Network Interface) est une **spécification d'exécutable** : le kubelet (ou le CRI) appelle un binaire avec des variables d'environnement et un document JSON d'entrée, et lit un document JSON de sortie. Un plugin n'est pas un composant Kubernetes persistant qui « possède » le réseau ; c'est un appel de commande idempotent sur un nœud.

### Commandes

| Commande | Rôle |
|---|---|
| `ADD` | Attacher une interface au namespace, attribuer une IP, configurer le datapath |
| `DEL` | Détacher, libérer l'IP, supprimer les règles ; doit être idempotente |
| `CHECK` | Vérifier l'état attendu depuis la 1.0 (optionnel mais recommandé) |
| `VERSION` | Renvoyer la version de la spec supportée |

Le kubelet passe notamment `CNI_COMMAND`, `CNI_CONTAINERID`, `CNI_NETNS`, `CNI_IFNAME` (souvent `eth0`), `CNI_PATH` (répertoire des binaires) et `CNI_ARGS` (`K8S_POD_NAMESPACE`, `K8S_POD_NAME`, `K8S_POD_INFRA_CONTAINER_ID`).

### Configuration

Le CNI par défaut se trouve dans `/etc/cni/net.d/` ; les binaires dans `/opt/cni/bin/`. Un fichier `10-xxx.conflist` décrit une **chaîne** de plugins.

```json
{
  "cniVersion": "1.0.0",
  "name": "lab-net",
  "plugins": [
    {
      "type": "bridge",
      "bridge": "cni0",
      "isGateway": true,
      "ipMasq": true,
      "hairpinMode": true,
      "ipam": {
        "type": "host-local",
        "ranges": [[{ "subnet": "10.244.1.0/24", "gateway": "10.244.1.1" }]],
        "routes": [{ "dst": "0.0.0.0/0" }]
      }
    },
    {
      "type": "portmap",
      "capabilities": { "portMappings": true }
    }
  ]
}
```

Un plugin peut être **châiné** : le premier attribue l'interface et l'IP, les suivants ajustent (bande passante, portmap, tuning, firewall). `portmap` implémente `hostPort` ; il exige que le plugin précédent déclare la capacité `portMappings`. La sortie du `ADD` est un objet `result` avec `cniVersion`, `interfaces`, `ips`, `routes` et éventuellement `dns`.

**Lecture pas à pas du `conflist` ci-dessus** :
1. `cniVersion` : contrat de version entre kubelet et plugins. Un plugin trop ancien ou incompatible échoue au chargement — vérifiez-le dans les logs kubelet.
2. `name` : nom logique du réseau, sans effet de routage mais utilisé dans les fichiers d'état (`/var/lib/cni/networks/<name>/`).
3. `plugins[0].type = "bridge"` : crée un bridge `cni0` et y branche l'extrémité hôte du veth. `isGateway: true` fait du bridge la passerelle du Pod ; `ipMasq: true` ajoute du NAT pour la sortie externe ; `hairpinMode: true` permet à un Pod de joindre un autre Pod via le même bridge dans certains cas de port mapping.
4. `ipam.type = "host-local"` : l'IP est attribuée depuis les plages locales du nœud (`ranges`), avec `gateway` et `routes` (défaut `0.0.0.0/0`).
5. `plugins[1].type = "portmap"` : plugin chaîné qui ajoute les règles `hostPort`. Sans `capabilities.portMappings: true` sur le plugin précédent, il ne peut pas fonctionner : c'est un piège de diagnostic classique pour un `hostPort` muet.
6. **Erreur de débutant** : éditer `/etc/cni/net.d/10-xxx.conflist` à la main sur un nœud seulement. Sur un cluster géré par DaemonSet/Helm, le fichier est réécrit au redémarrage de l'agent ; modifiez la source (ConfigMap, CRD, chart) et vérifiez le résultat sur **chaque** nœud.

> **À savoir expliquer**
> « Un `conflist` n'est pas une configuration de routage Kubernetes : c'est la recette que le kubelet passe à des binaires lors de la création de la sandbox. Le premier plugin pose l'interface et l'IP ; les plugins suivants empilent des capacités (portmap, tuning, firewall) sur la même interface. Un échec à n'importe quelle étape laisse le Pod en `ContainerCreating`. »

Ce mécanisme explique les symptômes côté kubelet. L'appel CNI a lieu pendant la création de la sandbox, avant les conteneurs : binaire absent, configuration invalide, IPAM épuisé ou plugin chaîné en échec laissent le Pod en `ContainerCreating` avec `FailedCreatePodSandBox`, et kubelet réessaie en boucle. `bridge` crée l'interface et l'IP, `portmap` ajoute les règles `hostPort`, `tuning` ajuste MTU ou sysctls. Chaque plugin doit être idempotent sur `DEL`, car kubelet peut l'appeler après un `ADD` partiel. Pour diagnostiquer, regardez l'ordre lexicographique des `.conflist` (le premier est chargé par kubelet), `cniVersion` et les journaux kubelet/containerd ; le test manuel avec `ip netns add` isole le plugin de l'appel kubelet.

```bash
# Inspecter la configuration réellement déployée sur un nœud
sudo ls -l /etc/cni/net.d/
sudo jq . /etc/cni/net.d/*.conflist 2>/dev/null | head -80
ls -l /opt/cni/bin/
# Tester un plugin seul dans un namespace jetable (exemple bridge)
sudo ip netns add demo
sudo CNI_COMMAND=ADD CNI_CONTAINERID=demo1 CNI_NETNS=/var/run/netns/demo \
  CNI_IFNAME=eth0 CNI_PATH=/opt/cni/bin \
  /opt/cni/bin/bridge < /etc/cni/net.d/10-lab.conflist
sudo ip netns del demo
```

**Lecture pas à pas de ce test manuel** : `ip netns add demo` crée un namespace vide ; `CNI_NETNS=/var/run/netns/demo` est le chemin que le plugin ouvrira pour y placer `eth0` ; `CNI_COMMAND=ADD` est le contrat (pas une option) ; le JSON arrive sur stdin. La sortie JSON du plugin contient `ips[0].address` et `interfaces`. **Erreur fréquente** : tester un `conflist` avec `bridge` seul échoue si le fichier contient `portmap` en second, car le binaire `bridge` ne chaîne pas les plugins — il faut un vrai runtime CNI (ou tester chaque plugin séparément). **Comment vérifier** : `sudo ip netns exec demo ip -br addr` puis `ip netns delete demo` ; un échec doit être lu avec le code retour du binaire et les logs du runtime.

L'écriture d'un `conflist` manuel est un excellent TP, mais en production on installe le manifeste du CNI (DaemonSet + CRD + ConfigMap) ou un chart Helm, puis on vérifie les pods du namespace `kube-system` et les fichiers réellement déposés.

### Où trouver les journaux CNI

| Emplacement | Contenu |
|---|---|
| `journalctl -u kubelet -u containerd` | Erreurs d'appel CNI, sandbox, image pull, mount |
| `/var/log/pods/<ns>_<pod>_<uid>/<container>/*.log` | Journaux des conteneurs, dont le pod CNI |
| `kubectl -n kube-system logs ds/<cni> -c <container>` | Logs du DaemonSet CNI (souvent `calico-node`, `cilium-agent`, `kube-flannel`, `antrea-agent`) |
| `/var/lib/cni/`, `/var/lib/calico/`, `/var/run/calico/` | État local CNI selon le plugin |
| `kubectl describe pod` / `kubectl get events` | `FailedCreatePodSandBox`, `failed to setup network`, IP pool exhausted |

## 1.4 Les plugins CNI : choisir et vérifier

| Plugin | Datapath | Forces | Points d'attention |
|---|---|---|---|
| **bridge + host-local** | Bridge Linux + iptables | Pédagogique, maîtrisable, aucun composant | Pas de multi-nœud prêt à l'emploi, IPAM local, à réserver au lab |
| **Calico** | Routage L3, BGP ou encapsulation IPIP/VXLAN, eBPF optionnel | Politiques riches, BGP, IPPools, mode route | ASN/peering, pools, encapsulation, MTU, Felix/health |
| **Cilium** | eBPF, tunnels ou native routing, LB eBPF | Observabilité Hubble, NetworkPolicy L7, cluster mesh, Gateway API | Version noyau, modes d'IPAM, remplacement de kube-proxy, CRD |
| **Flannel** | VXLAN, host-gw, WireGuard | Simple, léger | Pas de NetworkPolicynative, fonctionnalités limitées |
| **Antrea** | Open vSwitch, ou eBPF | Politiques, observabilité, multi-cluster | OVS, certificats, CRD |

Tous doivent respecter le modèle réseau Kubernetes. La certification ne vous demande pas de réécrire un CNI, mais de **vérifier qu'il fonctionne**, de lire sa configuration, de comprendre son mode d'IPAM et de diagnostiquer un Pod.

Le choix entre overlay et routage natif est un compromis de conception, pas une préférence. Un overlay (VXLAN, Geneve, IPIP) fonctionne sur n'importe quel réseau L2/L3 sans que l'infrastructure connaisse les préfixes de Pods ; en contrepartie, il ajoute un en-tête, réduit la MTU, masque les adresses internes à la capture et consomme un peu de CPU pour l'encapsulation. Le routage natif (BGP ou routes statiques) expose les préfixes de Pods au réseau : pas d'en-tête ni de perte de MTU, trafic observé directement, ECMP possible, mais l'infrastructure doit accepter ces routes et le retour doit être cohérent. Un datapath eBPF (Cilium) supprime une partie des règles iptables et permet des services/load-balancing plus directs, au prix d'une dépendance forte au noyau et d'outils de diagnostic différents (`cilium`, maps BPF) ; il ne faut pas le traiter comme un kube-proxy invisible. Enfin, un CNI qui ne supporte pas les NetworkPolicies ou les applique seulement en mode eBPF change complètement le modèle de sécurité : vérifiez la documentation et le mode réellement activé avant de conclure qu'une politique est appliquée.

### Vérifications de base

```bash
# Pods système du CNI
kubectl -n kube-system get pods -o wide | grep -Ei 'calico|cilium|flannel|antrea'
# DaemonSet disponible et prêt sur chaque nœud
kubectl -n kube-system get ds
# Configuration CNI sur le nœud
sudo ls /etc/cni/net.d/
# CIDR des Pods et mode d'IPAM selon le CNI
kubectl get nodes -o jsonpath='{range .items[*]}{.metadata.name}{" podCIDR="}{.spec.podCIDR}{" "}{.spec.podCIDRs}{"\n"}{end}'
```

Avec Calico :

```bash
kubectl get ippools.crd.projectcalico.org -o wide
kubectl get ipamblocks.crd.projectcalico.org -o wide | head
kubectl get felixconfiguration default -o yaml | grep -E 'ipipEnabled|vxlanEnabled|bpfEnabled|mtu' -A1
kubectl -n kube-system logs ds/calico-node -c calico-node --tail=100 | grep -Ei 'error|fail|BGP'
kubectl get bgpconfiguration default -o yaml
```

Avec Cilium :

```bash
kubectl -n kube-system get cm cilium-config -o yaml | grep -E 'ipam|routing-mode|tunnel|kube-proxy|mtu'
kubectl -n kube-system exec ds/cilium -- cilium status --verbose
kubectl -n kube-system exec ds/cilium -- cilium ip list | head
kubectl -n kube-system exec ds/cilium -- cilium service list
kubectl -n kube-system exec ds/cilium -- cilium bpf tunnel list
```

> **À l'examen**
> Sachez lire `cilium status` et les événements d'un pod CNI sans dépendre d'Internet. Les commandes `cilium` sont disponibles dans le conteneur agent ; pour Calico, `calicoctl` n'est pas toujours installé, mais les CRD et les logs le sont.

## 1.5 IPAM et découpage du Pod CIDR

L'IPAM (IP Address Management) attribue, réserve et libère les adresses des Pods. Trois familles :

1. **IPAM local au nœud** (`host-local`) : chaque nœud possède un bloc fixe, alloué par le contrôleur. Simple, mais un nœud peut être plein alors que d'autres ont de la place.
2. **IPAM distribué avec blocs** (Calico IPPools/Ipamblocks, Cilium cluster-pool) : les blocs sont pris dans un pool et attribués dynamiquement aux nœuds ; meilleure utilisation.
3. **IPAM cloud/NIC** (Cilium ENI/Azure IPAM, Calico AWS) : les IP sont des adresses d'interfaces cloud attachées aux nœuds ; la plage et le nombre d'IP sont limités par le cloud.

### Dimensionner un Pod CIDR

Pour un CIDR `10.244.0.0/16` :

- 65 536 adresses, dont 2 réservées par sous-réseau (adresse réseau et broadcast pour IPv4).
- Avec des blocs `/24` par nœud : **256 nœuds**, **254 Pods utilisables par nœud** maximum.
- Avec des blocs `/26` : **1 024 nœuds**, 62 Pods utilisables par nœud.
- Attention aux adresses réservées par le CNI (passerelle, premier IP, IP de service) et à la réutilisation.

| Besoin | Bloc nœud | Nœuds max dans /16 | Pods max par nœud (théorique) |
|---|---|---|---|
| Petits labs | /24 | 256 | 254 |
| Cluster moyen | /24 | 256 | 254 |
| Très grand nombre de nœuds | /26 | 1 024 | 62 |
| Très grands nœuds | /22 | 64 | 1 022 |

Le nombre de Pods par nœud est aussi limité par `--max-pods` de kubelet, la mémoire et les CIDR. Calico accepte un `blockSize` par IPPool (par défaut /26 dans les installations récentes) ; un pool `/16` avec blockSize 26 donne 1 024 blocs. Cilium `cluster-pool` a `cluster-pool-ipv4-cidr` et `cluster-pool-ipv4-mask-size` (par défaut /24 par nœud).

Le mécanisme d'allocation par blocs explique les pannes d'IPAM qui ne ressemblent pas à une panne réseau. Avec `host-local`, le contrôleur découpe le Pod CIDR en blocs et en attribue un à chaque nœud ; ce nœud ne peut pas emprunter le bloc d'un autre, même si celui-ci est presque vide. Un nœud qui héberge beaucoup de Pods s'épuise donc alors que la capacité cluster reste disponible. Avec un IPAM distribué (Calico, Cilium), un nœud prend dynamiquement des blocs dans un pool commun ; il faut toutefois surveiller les blocs libérés, car une adresse peut rester « utilisée » si un Pod ou une allocation orpheline n'a pas été nettoyé par `DEL`. Le symptôme côté utilisateur est un Pod bloqué en `ContainerCreating` avec un message d'épuisement, pas une erreur de routage : lisez `kubectl describe pod` et les événements avant de chercher une route. Vérifiez aussi que la taille des blocs est compatible avec le nombre de Pods par nœud (`--max-pods`) et que le pool ne chevauche ni les Services ni le réseau de destination.

```bash
# Voir la consommation IPAM réelle
# Calico
kubectl get ipamblocks.crd.projectcalico.org -o custom-columns=BLOCK:.cidr,STATE:.spec,NAME:.metadata.name | head
# Cilium
kubectl -n kube-system exec ds/cilium -- cilium ipam status 2>/dev/null
kubectl -n kube-system exec ds/cilium -- cilium status | grep -i ipam
```

### IPv6 et dual-stack

Le dual-stack attribue une IPv4 et une IPv6 au Pod. Points vérifiés :

- kube-apiserver : `--service-cluster-ip-range=10.96.0.0/12,fd00:10:96::/112` (selon le plan).
- kube-controller-manager : `--cluster-cidr=10.244.0.0/16,fd00:10:244::/56` et `--node-cidr-mask-size-ipv4`/`-ipv6`.
- kubelet : `--node-ip` ou détection automatique.
- Le CNI doit être en mode dual-stack (Calico, Cilium, Flannel récent).
- Les Services ont un `ipFamilies: [IPv4, IPv6]` et un `ipFamilyPolicy: RequireDualStack` / `PreferDualStack`.
- Les NetworkPolicy et les ACL doivent autoriser les deux familles ; ne recopiez pas une politique IPv4 en oubliant IPv6.

```bash
kubectl get svc kubernetes -o yaml | grep -A4 ipFamilies
kubectl get pods -o wide
kubectl get nodes -o jsonpath='{range .items[*]}{.metadata.name}{" "}{.spec.podCIDRs}{"\n"}{end}'
```

> **Piège**
> Agrandir un Pod CIDR n'est pas une opération anodine : on ne peut pas ajouter un bloc à un pool existant si le bloc chevauche déjà des allocations, et changer le Service CIDR impose de reconfigurer l'apiserver et les composants. En examen, vérifiez les plages existantes avant de créer un IPPool ou un PodCIDR.

## 1.6 Pods multi-interfaces avec Multus

Un Pod normal a une seule interface `eth0`, attribuée par le CNI par défaut. Certaines charges ont besoin de plusieurs réseaux : un plan de gestion et un plan de données, un réseau de stockage, un réseau SR-IOV/DPDK pour les fonctions réseau, une interface dédiée à un partenaire.

**Multus** est un méta-plugin CNI : il lit des CRD `NetworkAttachmentDefinition` (NAD) et appelle un ou plusieurs plugins pour créer des interfaces supplémentaires. L'interface `eth0` reste le réseau par défaut ; les interfaces ajoutées sont nommées `net1`, `net2`, etc., ou selon `interface` dans l'annotation.

### Installation

```bash
# Exemple avec le manifeste officiel (vérifier la version avant utilisation)
kubectl apply -f https://raw.githubusercontent.com/k8snetworkplumbingwg/multus-cni/master/deployments/multus-daemonset.yml
kubectl -n kube-system get pods -l app=multus
kubectl get crd network-attachment-definitions.k8s.cni.cncf.io
```

Le DaemonSet installe le binaire Multus et configure `/etc/cni/net.d/00-multus.conf` pour que le kubelet appelle Multus comme CNI principal. Vérifiez que le fichier est bien le premier dans l'ordre lexicographique ; sinon le CNI par défaut sera utilisé et les annotations ignorées.

Quand Multus est CNI principal, il reçoit l'appel `ADD` du kubelet, lit la configuration du CNI par défaut qui y est référencée, puis crée `eth0` avec ce plugin. Il examine ensuite l'annotation `k8s.v1.cni.cncf.io/networks` du Pod : pour chaque entrée, il résout le `NetworkAttachmentDefinition` dans le namespace indiqué ou, par défaut, dans celui du Pod, et appelle le plugin décrit dans son champ `config` avec un nom d'interface distinct (`net1`, `net2`…). Un Pod sans annotation ne reçoit que l'interface par défaut ; un Pod avec une NAD absente ou invalide reste en échec. Comme la résolution est locale au nœud (Multus lit l'objet via l'API et le cache), vérifiez que la NAD existe au moment de la création et que le namespace est correct : une NAD dans `prod` n'est pas visible implicitement depuis `dev`. L'ordre d'application compte aussi : installer Multus modifie le CNI principal de tous les Pods suivants, et le fichier `00-multus.conf` doit être relu par kubelet (redémarrage du service) après installation.

### Déclarer un réseau

```yaml
apiVersion: k8s.cni.cncf.io/v1
kind: NetworkAttachmentDefinition
metadata:
  name: vlan-100
  namespace: demo
spec:
  config: |
    {
      "cniVersion": "1.0.0",
      "type": "macvlan",
      "master": "eth1",
      "mode": "bridge",
      "ipam": {
        "type": "whereabouts",
        "range": "192.168.100.0/24",
        "gateway": "192.168.100.1"
      }
    }
```

`whereabouts` est un plugin IPAM distribué qui évite les doublons d'IP entre nœuds pour un même range. Sans lui, `host-local` convient à un réseau limité à un nœud. `ipvlan` est préférable à `macvlan` quand la carte parente ou le switch n'acceptent pas les MAC multiples (macvlan exige parfois le mode promiscuous et limite la communication hôte↔Pod). `sriov` nécessite des VF SR-IOV, un device plugin et une configuration spécifique.

### Attacher au Pod

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: multi
  namespace: demo
  annotations:
    k8s.v1.cni.cncf.io/networks: vlan-100
spec:
  containers:
  - name: app
    image: ghcr.io/nicolaka/netshoot
    command: ["sleep", "infinity"]
```

Pour des réglages fins (IP statique, interface renommée, routes), l'annotation accepte un JSON :

```yaml
metadata:
  annotations:
    k8s.v1.cni.cncf.io/networks: |
      [
        {
          "name": "vlan-100",
          "namespace": "demo",
          "interface": "net1",
          "ips": ["192.168.100.50/24"],
          "gateways": ["192.168.100.1"]
        }
      ]
```

Vérification :

```bash
kubectl get pod multi -o jsonpath='{.metadata.annotations.k8s\.v1\.cni\.cncf\.io/network-status}' | jq
kubectl exec multi -- ip -br addr
kubectl exec multi -- ip route
```

La route par défaut reste sur `eth0` en général. Pour sortir par `net1`, ajoutez une route (souvent via un initContainer ou un CNI tuning/route) ou une politique de routage. Un Pod multi-homed ne devient pas automatiquement un routeur : `net.ipv4.ip_forward` dans le Pod et des routes de retour sont nécessaires.

En pratique, les deux interfaces d'un Pod vivent dans le même namespace réseau mais sur des sous-réseaux indépendants. Chaque interface a sa MAC, son adresse et sa table ARP ; le noyau choisit la sortie par la route la plus spécifique. Si `net1` est sur `192.168.100.0/24`, tout paquet vers cette plage part par `net1`, mais Internet continue de partir par `eth0` tant qu'aucune route par défaut concurrente n'est ajoutée. Les réponses à un flux entrant par `net1` reviennent naturellement par `net1` tant que la source de la connexion correspond à cette adresse ; un flux qui aurait été SNATé ou routé asymétriquement est un signe de configuration de routage à revoir. Sur le réseau `macvlan`/`ipvlan`, vérifiez aussi que le switch accepte plusieurs MAC par port ou que le mode `ipvlan` est choisi, et que l'hôte peut joindre le réseau secondaire.

> **À l'examen**
> Un Pod avec une NAD inexistante reste en `ContainerCreating` avec un événement `failed to find network attachment definition`. Un plugin `macvlan` sans `master` ou avec une interface absente échoue au moment de l'ADD. Lisez les événements et les logs Multus avant de modifier le YAML.

## 1.7 Méthode de diagnostic « paquet par paquet »

Face à un Pod injoignable, procédez dans cet ordre : état de l'objet, réseau du Pod, nommage/DNS, adressage/route, datapath local, datapath inter-nœuds, politique, Service.

```bash
kubectl get pod -o wide -n demo
kubectl describe pod -n demo
kubectl get events -n demo --sort-by=.lastTimestamp | tail -30
kubectl exec -n demo deploy/client -- ping -c2 10.244.2.7
kubectl exec -n demo deploy/client -- ip -br addr
kubectl exec -n demo deploy/client -- ip route
kubectl exec -n demo deploy/client -- cat /etc/resolv.conf
kubectl exec -n demo deploy/client -- getent hosts server.demo.svc.cluster.local
kubectl exec -n demo deploy/client -- curl -sS -m2 http://server.demo.svc.cluster.local
```

Si le nom DNS échoue mais l'IP fonctionne, le problème est DNS (module 2). Si ni l'un ni l'autre ne fonctionne, comparez avec un Pod du même nœud et un Pod d'un autre nœud. Cette comparaison localise immédiatement le plan fautif.

L'ordre de cette séquence n'est pas arbitraire : il va du moins coûteux et du plus fiable (état de l'objet, événements) au plus intrusif (capture). `kubectl get pod -o wide` donne immédiatement IP et nœud ; `describe` et `events` révèlent les échecs de sandbox, de CNI ou de montage ; `ip -br addr` et `ip route` dans le Pod montrent ce que la charge croit réellement, indépendamment de ce que le YAML promet. Un test `ping` distingue une panne L3 d'une panne applicative, et un `getent hosts` sépare le DNS du reste. Comparer un Pod du même nœud et un Pod d'un autre nœud est souvent décisif : si le même nœud fonctionne et l'autre non, le suspect est le tunnel, la route inter-nœuds ou la MTU ; si aucun ne fonctionne, le suspect est le Pod, sa politique ou le CNI local. Ne modifiez rien avant d'avoir cette photo : un `kubectl apply` réussi masque l'état initial et rend la comparaison impossible.

### Capture ciblée

```bash
# Sur le nœud du Pod client
sudo tcpdump -ni any -c 20 'host 10.244.2.7 and icmp'
# Sur l'interface veth du Pod (côté hôte)
sudo tcpdump -ni cali1234abcd -c 20 'icmp or arp'
# Entrer dans le namespace du Pod pour voir la réception réelle
sudo nsenter -t <pid> -n tcpdump -ni eth0 -c 20 icmp
```

Un paquet visible sur `cali*` côté hôte mais absent dans le namespace Pod indique un problème d'interface, de bridge ou de filtrage local. Visible sur le client mais pas sur le serveur : encapsulation, route, MTU, règle intermédiaire ou politique sur le nœud destination.

Lire une sortie `tcpdump` demande de repérer les trois choses utiles : la direction (`10.244.1.5 > 10.244.2.7` pour la requête, l'inverse pour la réponse), l'interface et les drapeaux TCP. Un `ICMP echo request` qui part sans `reply` signifie que le retour manque ou que la destination ne reçoit pas ; un `ARP` qui répète « who has » sans réponse indique un problème L2 local, souvent un mauvais bridge ou une interface down. Sur un tunnel, une capture sur `any` peut montrer le paquet encapsulé et le paquet interne, ce qui prête à confusion : précisez l'interface (`-i vxlan.calico`, `-i cilium_vxlan`, `-i eth0`). En cas de perte de gros paquets, pensez à `tcpdump -s 0 -v` pour voir la taille et à `ping -M do` pour confirmer ; un `SYN` qui part mais dont le `SYN-ACK` n'arrive jamais peut être un filtrage, une route de retour absente ou une MTU qui laisse passer les petits paquets ICMP mais pas la négociation TLS. Enfin, une capture sur un seul nœud ne prouve pas l'absence de trafic : vérifiez le chemin de retour et les interfaces d'encapsulation.

### Points de contrôle typiques

| Symptôme | Première vérification | Cause fréquente |
|---|---|---|
| Pod jamais `Running` | `kubectl describe pod`, logs CNI | IPAM épuisé, binaire CNI absent, netns, CNI plugin en CrashLoop |
| Pod sans IP | `kubectl get pod -o wide`, événements | CNI non configuré, NAD invalide |
| Ping Pod même nœud KO | `ip -br addr`, bridge, `ip route` | `ip_forward` à 0, bridge down, pare-feu hôte, veth |
| Ping Pod autre nœud KO | routes du nœud, tunnel, MTU, `tcpdump` | route manquante, mauvais CIDR, tunnel down, pare-feu cloud |
| Gros paquets bloqués | `ping -M do`, MTU Pod/nœud | MTU sous-estimée pour VXLAN/WireGuard |
| DNS KO seulement | `/etc/resolv.conf`, EndpointSlice CoreDNS, port 53 | CoreDNS, politiques bloquant 53, `ndots` élevé |
| Service KO, Pods OK | EndpointSlice, kube-proxy, conntrack | mauvais selector, port cible, règles, IPVS |
| Trafic asymétrique | `tcpdump` client/serveur, `conntrack`, `rp_filter` | retour par autre chemin, nat, routage multi-chemins |

### Vérifier un CNI au-delà de l'instinct

- **Contrôleur CNI** : pods en `Running` et `Ready` sur chaque nœud, pas seulement le leader.
- **Certificats** : les composants CNI ont des secrets TLS ; un certificat expiré coupe la communication agent/contrôleur.
- **Ressources** : CPU/mémoire du DaemonSet, nombre de flux, épuisement des maps eBPF (Cilium), nœuds en `NotReady`.
- **Version et compatibilité** : noyau, mode de kube-proxy, version de Kubernetes, fonctionnalités activées.
- **MTU** : sur les nœuds et dans les interfaces CNI ; incohérence = perte silencieuse des gros paquets.

> **Méthode d'examen**
> Avant de modifier, **constatez** ; après avoir modifié, **vérifiez avec une commande**. Un `kubectl apply` qui réussit ne prouve pas que le trafic passe. Préparez une commande de test reproductible (ping, curl, `tcpdump -c`) et notez l'état initial pour pouvoir revenir.

## 1.8 TP 1 — Rayons X d'un Pod, CNI, Multus et capture

**Objectif** : observer de bout en bout le réseau d'un Pod et créer un Pod à deux interfaces.
**Durée** : 50 à 70 minutes. **Cluster** : kind ou k3s à 2 nœuds avec Calico ou Cilium (adaptez les noms d'interface). Ne réalisez la partie Multus que sur un cluster de lab.

### Partie A — Observer

1. Déployez deux Pods et notez leurs nœuds :

```bash
kubectl create ns tp1
kubectl -n tp1 run client --image=ghcr.io/nicolaka/netshoot --command -- sleep 3600
kubectl -n tp1 run server --image=ghcr.io/nicolaka/netshoot --command -- sleep 3600
kubectl -n tp1 get pods -o wide
```

2. Relevez l'IP, le nœud, le CIDR de nœud et le CNI :

```bash
kubectl get nodes -o custom-columns=NODE:.metadata.name,PODCIDR:.spec.podCIDR
kubectl get pods -A -o wide | grep -Ei 'calico|cilium|flannel|multus'
kubectl -n tp1 exec client -- ip -br addr
kubectl -n tp1 exec client -- ip route
kubectl -n tp1 exec client -- cat /etc/resolv.conf
```

3. Testez la connectivité et la MTU :

```bash
IP=$(kubectl -n tp1 get pod server -o jsonpath='{.status.podIP}')
kubectl -n tp1 exec client -- ping -c3 "$IP"
kubectl -n tp1 exec client -- ping -M do -s 1472 -c2 "$IP"
kubectl -n tp1 exec client -- curl -sS -m3 -o /dev/null -w '%{http_code}\n' "http://$IP:80" || true
```

4. Sur le nœud du client, identifiez le veth et capturez :

```bash
kubectl -n tp1 get pod client -o jsonpath='{.spec.nodeName}'; echo
# Sur le nœud (remplacez cali* par l'interface du Pod)
sudo ip -br link | grep -E 'cali|veth|lxc'
sudo tcpdump -ni any -c 4 "host $IP and icmp" &
kubectl -n tp1 exec client -- ping -c3 "$IP"
wait
```

5. Provoquez une panne contrôlée : supprimez le Pod `server`, observez le temps de disparition de l'EndpointSlice et testez le Service si vous en créez un.

### Partie B — Multus

6. Installez Multus sur un cluster de lab, puis créez une NAD `macvlan` sur un réseau de lab (vérifiez d'abord l'interface et le range disponibles ; ne réutilisez pas un réseau de production).

```bash
kubectl get crd network-attachment-definitions.k8s.cni.cncf.io
kubectl apply -f - <<'EOF'
apiVersion: k8s.cni.cncf.io/v1
kind: NetworkAttachmentDefinition
metadata:
  name: lab-macvlan
  namespace: tp1
spec:
  config: |
    {"cniVersion":"1.0.0","type":"macvlan","master":"eth0","mode":"bridge",
     "ipam":{"type":"host-local","range":"172.30.0.0/24","gateway":"172.30.0.1"}}
EOF
```

7. Créez un Pod avec l'annotation `k8s.v1.cni.cncf.io/networks: lab-macvlan` et vérifiez `ip -br addr`, l'annotation `network-status` et la joignabilité. Expliquez pourquoi la route par défaut reste sur `eth0` et comment router `172.30.0.0/24` via `net1`.

8. Documentez : nom du CNI, mode de datapath, CIDR des nœuds, MTU observée, résultat des captures, erreurs éventuelles et correctif.

**Ce que le TP démontre, et comment l'utiliser en audit ou incident** :

| Étape | Ce qui est prouvé | Usage audit / incident |
|---|---|---|
| Partie A.2 (`ip -br addr`, `ip route`, `resolv.conf`) | Le Pod a une IP unique, une route cohérente et un résolveur | Constat initial à joindre au ticket d'incident ; preuve de conformité du plan d'adressage |
| Partie A.3 (`ping`, `ping -M do`, `curl`) | La connectivité L3 et la MTU réelle fonctionnent | Isoler une panne L3 d'une panne applicative ; prouver qu'un flux autorisé passe après politique |
| Partie A.4 (`tcpdump` nœud/namespace) | Le paquet emprunte bien le veth et le tunnel attendus | Prouver en incident si un paquet est filtré, encapsulé ou perdu ; pièce d'audit de segmentation |
| Partie A.5 (suppression du serveur) | Le délai de convergence EndpointSlice/Service est observable | Chronométrer la propagation pour un objectif de disponibilité ; détecter un endpoint fantôme |
| Partie B (Multus) | Un Pod peut porter plusieurs réseaux isolés | Vérifier la séparation plan de données / plan de gestion ; tracer quel flux sort par quelle interface |

> **À savoir expliquer**
> En entretien DevSecOps, la question est souvent : « comment prouvez-vous qu'un trafic traverse bien le chemin attendu et qu'il est cloisonné ? » La réponse ne se limite pas à `kubectl get pod`. Elle déroule : objet → namespace réseau → routes → captures côte à côte → flow logs / politiques → preuve horodatée conservée.

### Critères de réussite

- [ ] Vous avez identifié le CNI et son mode de datapath sans supposer.
- [ ] Vous avez montré IP, route, DNS et MTU du Pod.
- [ ] Vous avez capturé le trafic ICMP sur le nœud et dans le namespace.
- [ ] Vous avez créé un Pod multi-interface et vérifié ses deux adresses.
- [ ] Vous avez expliqué le chemin d'un paquet entre deux nœuds.

## 1.9 Quiz

1. Pourquoi une plage de Service CIDR ne doit-elle pas chevaucher le Pod CIDR ou le réseau de destination ?
2. Que se passe-t-il si `net.ipv4.ip_forward=0` sur un nœud ?
3. Quelles sont les quatre commandes principales de la spécification CNI et que doit garantir `DEL` ?
4. Un `NetworkAttachmentDefinition` est créé dans le namespace `prod` ; un Pod dans `dev` peut-il l'utiliser sans référence explicite au namespace ? Pourquoi ?
5. Pourquoi `macvlan` peut-il empêcher l'hôte de communiquer avec ses Pods ? Quelle alternative existe ?
6. Un Pod joint le Service mais le serveur ne répond pas ; quelles vérifications faites-vous dans l'ordre ?
7. Vous devez accueillir 400 nœuds avec 40 Pods chacun ; quel découpage du Pod CIDR proposez-vous ? Justifiez.

<details>
<summary>Réponses</summary>

1. Le routage deviendrait ambigu : le nœud enverrait vers le Service des paquets destinés à une IP réelle (ou l'inverse), et les politiques NAT/sans NAT pourraient boucler.
2. Les paquets entre deux interfaces du nœud ne sont pas routés : Pods sur des bridges ou nœuds différents ne communiquent pas, sauf si le trafic passe entièrement par un datapath qui n'utilise pas la pile de routage (eBPF native routing selon les cas) ou par encapsulation gérée au-delà.
3. `ADD`, `DEL`, `CHECK`, `VERSION`. `DEL` doit être idempotente : supprimer un Pod déjà supprimé, une interface absente ou une IP déjà libérée ne doit pas échouer, et doit libérer l'IPAM.
4. Non, sauf si la NAD est marquée comme réseau global ou si une NAD est créée/référencée dans le namespace du Pod ; Multus résout la référence par nom et namespace. En pratique, créez la NAD dans le même namespace ou utilisez un nom qualifié autorisé par la configuration Multus.
5. macvlan crée des interfaces avec des MAC enfants sur la même carte parente ; l'hôte et le parent ne voient pas toujours les échanges internes. `ipvlan` (mode L3/L2) ou un bridge Linux avec veth évite cette limitation ; vérifiez toutefois le support du switch.
6. EndpointSlice du Service et ports, règles kube-proxy/conntrack, écoute du serveur (`ss -lntp`), politique réseau, tables de routage et `tcpdump` des deux côtés.
7. /18 pour 40 Pods : /18 offre 16 382 adresses, largement 400 nœuds dans un /16 (256 blocs /24 = 400 insuffisant). Choisir un Pod CIDR plus grand, par exemple /14, avec des blocs /24 (1 024 nœuds) ; vérifier le chevauchement et la compatibilité CNI.
</details>

# Module 2 — Service Networking, DNS et Gateway API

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

`clusterIP: None` crée un Service **headless** : pas d'IP virtuelle, DNS renvoie directement les IP des Pods. Indispensable pour les StatefulSets qui ont besoin de noms stables (`pod-0.svc.ns.svc.cluster.local`). Les enregistrements A/AAAA sont publiés pour les Pods prêts ; vérifiez `publishNotReadyAddresses` si vous voulez joindre les Pods non prêts.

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
2. `listeners[].protocol/port` : ce que le contrôleur écoute réellement (et le port du Service d'infrastructure généré). `allowedRoutes.namespaces.from: Same` limite les routes au namespace du Gateway — c'est un contrôle de sécurité : un autre namespace ne peut pas détourner le listener.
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

## 2.6 TP 2 — Publier une application, DNS et Gateway API

**Objectif** : déployer une application, diagnostiquer un Service, corriger le DNS et exposer via Gateway API.
**Durée** : 1 h 30. **Cluster** : lab 2 nœuds avec un contrôleur Gateway API disponible (sinon installez-en un dans le lab ou limitez-vous à la partie A).

### Partie A — Services et DNS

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

### Partie B — Gateway API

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

# Module 3 — Gestion avancée du trafic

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

Cilium dispose d'un contrôleur BGP (souvent `BGPClusterConfig`, `BGPPeerConfig`, `BGPAdvertisement`, `BGPPeer` selon version). Il peut annoncer des Services LoadBalancer, des PodCIDR et des IP de Gateway. Vérifiez le mode `bgpControlPlane` et les ressources.

```bash
kubectl get crd | grep cilium.io | grep -i bgp
kubectl get bgpclusterconfigs.cilium.io,bgpAdvertisements.cilium.io 2>/dev/null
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

### MCS API en pratique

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

## 3.5 TP 3 — Egress contrôlé, BGP et multi-cluster

**Objectif** : maîtriser les sorties, l'exposition L3 et la découverte inter-clusters.
**Durée** : 1 h 45. **Lab** : deux clusters kind/k3s avec un CNI supportant egress/multi-cluster (Cilium recommandé pour les parties B/C), plus un routeur BGP de lab (FRR dans un conteneur ou une VM). Adaptez selon vos capacités ; certaines parties peuvent être faites en simulation/lecture si le lab ne le permet pas.

### Partie A — Egress

1. Déployez deux Pods dans des namespaces différents, `payment` et `batch`, avec le même label `app` ou des labels différents. Vérifiez leur IP source vue à l'extérieur (endpoint de test ou Pod « echo » exposé via un Service NodePort sur le réseau du lab).
2. Écrivez une politique d'egress ne sélectionnant que `payment`, avec un nœud egress étiqueté. Vérifiez que `payment` sort avec l'IP du nœud egress et que `batch` non.
3. Ajoutez une destination interdite ou un namespace non sélectionné, vérifiez le comportement. Retirez la politique et vérifiez le retour à la normale.
4. Comparez avec une approche passerelle L7 ou un Service externe proxifié : quels logs obtient-on en plus, quel coût, quels contournements ?

### Partie B — BGP et LoadBalancer

5. Configurez MetalLB ou le BGP du CNI avec un pair de lab (FRR). Annoncez une plage d'IP LoadBalancer.
6. Créez un Service `LoadBalancer` et vérifiez l'IP externe, les sessions BGP, les routes apprises sur le routeur et l'ECMP.
7. Simulez l'absence de route de retour ou un mauvais AS : documentez le symptôme côté client et côté contrôleur. Corrigez.
8. Vérifiez qu'un client hors cluster peut joindre le Service et qu'un client qui contourne le LB n'obtient pas l'IP.

### Partie C — Multi-cluster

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

# Module 4 — Sécurité réseau et politiques

**Durée** : 7 h · **Objectif** : appliquer le moindre privilège réseau, chiffrer les communications, sécuriser Gateway API avec TLS et mettre en place l'identité des charges.
**Prérequis** : modules 1 à 3, TLS/PKI, notions de mTLS et OIDC.

## 4.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> **Ce qu'il faut déjà maîtriser** : modules 1 à 3, TCP/UDP, notions de PKI (CA, certificat, SAN, chaîne de confiance), TLS, HTTP et le principe d'identité/authentification/autorisation.
>
> | Terme | Définition précise | Piège / confusion fréquente |
> |---|---|---|
> | **NetworkPolicy** | Objet L3/L4 sélectionnant des Pods et autorisant certains flux ingress/egress | C'est une intention : le CNI doit l'implémenter ; un objet accepté ne filtre pas forcément |
> | **Isolation par direction** | Dès qu'une politique sélectionne un Pod pour `Ingress` (ou `Egress`), tout le reste est refusé dans cette direction | Une politique ayant `policyTypes: [Egress]` sans règles refuse tout le sortant |
> | **Additivité** | Plusieurs politiques sélectionnant le même Pod s'unionnent ; l'ordre de création n'importe pas | Il n'existe pas de `deny` prioritaire en NetworkPolicy standard |
> | **ET / OU** | Plusieurs éléments d'une liste `from`/`to` = OU ; `namespaceSelector` + `podSelector` dans un même élément = ET | Confondre les deux ouvre ou ferme le mauvais namespace |
> | **podSelector / namespaceSelector** | Sélection par labels de Pods, respectivement de namespaces | `podSelector: {}` dans un `namespaceSelector` cible tous les Pods de ces namespaces |
> | **ipBlock** | Plage CIDR source/destination, avec `except` optionnel | Pour le trafic externe, les IP peuvent être vues après NAT ; ne raisonnez pas sur l'IP du client |
> | **AdminNetworkPolicy / BaselineAdminNetworkPolicy** | Politiques cluster-wide évaluées avant les NetworkPolicy applicatives (`Allow`, `Deny`, `Pass`) | Support dépendant du CNI et des CRD ; ne supposez pas la priorité sans tester |
> | **Politique L7** | Règle sur méthode HTTP, chemin, en-tête, gRPC ou FQDN (Cilium, maillage) | Nécessite un proxy ou un terminaison L7 ; elle ne lit pas du TLS non terminé |
> | **Chiffrement de nœud** | Tunnel WireGuard/IPsec entre nœuds protégeant les paquets Pod-à-Pod inter-nœuds | Ne couvre ni le trafic intra-nœud ni l'identité applicative |
> | **mTLS** | TLS mutuel : chaque côté vérifie le certificat de l'autre | mTLS sans politique d'autorisation ne définit pas qui a le droit de faire quoi |
> | **PKI / CA / SAN** | Autorité de certification, chaîne de confiance, noms couverts par le certificat | Un certificat valide au mauvais nom échoue côté client ; un SAN absent n'est pas négociable |
> | **Terminaison / passthrough TLS** | Terminaison : le proxy présente le certificat et lit le L7 ; passthrough : il relaie le TLS et ne voit que le SNI | En passthrough, le certificat présenté est celui du backend |
> | **BackendTLSPolicy** | Politique qui impose au proxy de vérifier TLS/le nom du backend | Sans elle, Gateway→backend peut être en clair ou TLS non vérifié |
> | **SPIFFE / SPIRE** | Identité de charge `spiffe://trust-domain/path`, SVID X.509/JWT ; SPIRE émet et renouvelle ces identités | Un SVID prouve l'identité, pas l'autorisation ; sélecteurs et trust domain doivent correspondre |
> | **Authentification / autorisation** | AuthN = qui parle ; AuthZ = ce qu'il peut faire | mTLS/SPIFFE = AuthN ; NetworkPolicy/AuthZPolicy/RBAC = AuthZ |
> | **RBAC / ServiceAccount** | Identité d'un Pod pour l'API Kubernetes, avec permissions RBAC | RBAC ne contrôle pas le trafic Pod-à-Pod ; NetworkPolicy ne contrôle pas l'API |
>
> **Analogie de départ** : une NetworkPolicy est une liste d'invités par porte (entrée/sortie), appliquée par le videur (CNI). Le chiffrement de nœud est un tunnel blindé entre immeubles ; le mTLS est un badge vérifié dans les deux sens ; SPIFFE est l'identité portée par ce badge ; l'autorisation L7 est le règles internes qui disent quels couloirs un badge peut emprunter.
>
> **Règle de lecture** : avant de modifier une politique, répondez à quatre questions : *quel Pod est sélectionné*, *quelle direction est isolée*, *quel pair et quel port sont autorisés*, *le CNI applique-t-il réellement cet objet* ? Puis testez un flux nouvellement ouvert **et** un flux voisin qui doit rester fermé.

La sécurité réseau Kubernetes part d'un principe : **deny par défaut, autoriser explicitement**. Une **NetworkPolicy** sélectionne des Pods et définit ce qui peut entrer ou sortir en L3/L4. Dès qu'une politique sélectionne un Pod dans une direction, tout le reste est refusé dans cette direction ; plusieurs politiques qui sélectionnent le même Pod s'additionnent (union des règles), et l'ordre de création n'a aucune importance. Les sélecteurs `podSelector`, `namespaceSelector` et `ipBlock` se combinent avec des règles booléennes qu'il faut lire attentivement : plusieurs éléments d'une liste sont en OU, mais deux sélecteurs dans un même élément sont en ET.

L'objet NetworkPolicy n'est qu'une **intention** : ce sont les contrôleurs du CNI (Calico, Cilium, Antrea, etc.) qui traduisent les politiques en règles dans le datapath (eBPF, iptables/nftables). Un CNI qui ignore les NetworkPolicy peut afficher des objets sans filtrer aucun paquet. Les politiques s'appliquent au trafic des Pods, pas automatiquement aux nœuds, aux Services ou au trafic hors cluster ; les politiques d'administration (AdminNetworkPolicy, CiliumNetworkPolicy) et les politiques d'egress complètent le modèle.

La **confidentialité** du transport ne remplace pas l'identité ni l'autorisation. IPsec ou WireGuard chiffrent le lien entre nœuds ou Pods, mTLS/SPIFFE authentifient les charges et permettent des politiques par identité, et TLS sur la Gateway protège l'exposition externe. L'authentification et l'autorisation des charges (ServiceAccounts, jetons, mTLS, autorisation L7) sont des couches distinctes. Le module montre comment tester à la fois ce qui est autorisé et ce qui est refusé, et comment éviter les pièges de sélecteurs, de DNS ou d'IP de Service.

## 4.1 NetworkPolicy : le modèle et ses pièges

Une `NetworkPolicy` s'applique aux Pods **sélectionnés** dans son namespace. Dès qu'une politique sélectionne un Pod pour une direction (Ingress ou Egress), ce Pod devient **isolé** pour cette direction : seul le trafic explicitement autorisé passe. Une politique qui ne sélectionne aucun Pod n'a aucun effet.

Le modèle est volontairement additif et directionnel. Il n'existe pas de politique « DENY » prioritaire dans l'API standard : une politique isole, puis toutes les politiques qui sélectionnent le Pod ajoutent des autorisations. Un Pod peut donc être sélectionné par deux politiques, l'une autorisant les frontends sur 8080 et l'autre la supervision sur 9100, sans qu'aucune n'annule l'autre. En revanche, une politique qui sélectionne le Pod en Ingress avec une liste `ingress` vide isole complètement ce Pod en entrée : c'est le `default-deny` par sélection. Cette sémantique surprend souvent : ajouter une politique plus permissive ne restaure pas le trafic si une autre politique isole déjà le Pod dans une direction où elle n'autorise rien. Pour un débogage, listez **toutes** les politiques du namespace et vérifiez celles qui sélectionnent le Pod, pas seulement celle que vous venez de créer. Le modèle ne connaît ni les noms DNS ni les Services : il raisonne sur des labels de Pods, des namespaces et des blocs d'IP. Enfin, l'application est déléguée au CNI : kube-apiserver accepte toujours l'objet, même si le CNI ne l'implémente pas ou l'implémente partiellement. Vérifiez donc le support réel de votre CNI et ses logs avant de conclure qu'une politique a produit un effet.

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny
  namespace: app
spec:
  podSelector: {}
  policyTypes: [Ingress, Egress]
```

Ce `default-deny` isole tous les Pods du namespace pour les deux directions. Il faut ensuite autoriser explicitement, y compris le **DNS**.

### Ingress et Egress

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: web-allow-front
  namespace: app
spec:
  podSelector:
    matchLabels: { app: web }
  policyTypes: [Ingress]
  ingress:
  - from:
    - namespaceSelector:
        matchLabels: { kubernetes.io/metadata.name: front }
      podSelector:
        matchLabels: { app: front }
    ports:
    - protocol: TCP
      port: 8080
  - from:
    - podSelector:
        matchLabels: { app: monitoring }
    ports:
    - protocol: TCP
      port: 9100
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: egress-dns-external
  namespace: app
spec:
  podSelector:
    matchLabels: { app: web }
  policyTypes: [Egress]
  egress:
  - to:
    - namespaceSelector:
        matchLabels: { kubernetes.io/metadata.name: kube-system }
      podSelector:
        matchLabels: { k8s-app: kube-dns }
    ports:
    - { protocol: UDP, port: 53 }
    - { protocol: TCP, port: 53 }
  - to:
    - ipBlock:
        cidr: 203.0.113.0/24
    ports:
    - { protocol: TCP, port: 443 }
```

Points clés :

- `from`/`to` sont des listes de pairs ; une entrée de `ingress`/`egress` est un **OU** de pairs et une liste de ports (ET/OU logique à maîtriser : chaque élément de `from`/`to` est un OU).
- Un `namespaceSelector` vide (`{}`) sélectionne **tous** les namespaces ; un `podSelector` vide sélectionne tous les Pods de ce namespace (et, avec `namespaceSelector`, de tous les namespaces sélectionnés). `podSelector: {}` sans `namespaceSelector` = tous les Pods du namespace de la politique.
- `ipBlock` s'applique aux IP source/destination **après** NAT pour le trafic externe, et ne peut pas exprimer de règles sur les IP internes des Pods de façon fiable dans certains CNI. `except` exclut des sous-réseaux.
- Une politique ne peut pas cibler un Service ; elle cible des IP de Pods. Un nom DNS ou un Service n'est pas un pair valide.
- `policyTypes` omis est déduit : `Ingress` si `ingress` est présent, `Egress` si `egress` est présent. Si `policyTypes` contient `Egress` sans section `egress`, tout le trafic sortant est refusé.

### Ce qui se passe réellement sur un flux

Prenons un Pod `front` du namespace `front` qui appelle `web` dans `app` sur TCP 8080. Le paquet quitte `front` avec source Pod/port aléatoire et destination IP du Pod `web`/8080. Le nœud du Pod `web` (ou le datapath du CNI) évalue les politiques Ingress qui sélectionnent `web` : si au moins une existe, il cherche une règle autorisant ce couple source/destination/port. La règle `web-allow-front` correspond car `namespaceSelector` cible `kubernetes.io/metadata.name: front` et `podSelector` cible `app: front`, et le port 8080 est autorisé. Si le CNI évalue aussi l'Egress du client, il vérifie de la même façon qu'une politique sortante n'interdit pas ce flux ; avec le default-deny complet, il faudrait donc autoriser l'Egress de `front` vers `web` en plus de l'Ingress de `web`. C'est un piège fréquent : on autorise l'ingress et on oublie que le client est lui aussi isolé en sortie. La réponse de `web` vers `front` est généralement autorisée par le suivi de connexion du datapath (conntrack) parce qu'elle appartient à une connexion établie ; les politiques ne réévaluent pas chaque paquet retour comme une nouvelle connexion. Cette statefulness varie toutefois selon le CNI et le mode L7 : en cas de doute, testez une nouvelle connexion et lisez les journaux de politique du CNI. Un autre point pratique concerne les probes kubelet : elles arrivent depuis l'IP du nœud, pas depuis un Pod. Selon le CNI, une politique `default-deny` peut les bloquer et rendre le Pod `NotReady` ; il faut alors autoriser l'IP du nœud ou vérifier que le CNI exempte les probes. Enfin, `ipBlock` s'applique aux adresses après NAT pour le trafic externe : une source externe peut apparaître avec l'IP du LoadBalancer ou du nœud, pas celle du client.

### Le DNS et les règles implicites

Le DNS cluster utilise généralement UDP et TCP 53 vers CoreDNS. Une politique d'egress qui n'autorise pas les deux peut casser la résolution. Les réponses UDP volumineuses peuvent basculer en TCP ; autorisez les deux protocoles. De même, si les nœuds ou les sondes kubelet doivent joindre les Pods, vérifiez l'effet des politiques sur les probes (`kubelet` vient de l'IP du nœud, souvent dans `ipBlock`) : selon le CNI, les probes peuvent être exemptées ou pas.

Un scénario classique après un `default-deny` est le suivant : le Pod continue de résoudre `web` pendant quelques secondes grâce au cache DNS du client ou de NodeLocal, puis les nouvelles résolutions échouent ; `curl` affiche `Could not resolve host`. Si vous testez avec l'IP, le flux fonctionne peut-être, mais l'Egress est lui aussi isolé et bloque la connexion vers le Pod. La correction consiste à autoriser explicitement l'Egress DNS vers le namespace `kube-system` et les pods `k8s-app: kube-dns` (ou le cache local), sur UDP et TCP 53, puis l'Egress applicatif vers le Service ou les Pods cibles. Ne vous contentez pas d'autoriser le port 53 vers `0.0.0.0/0` : cela ouvre aussi le DNS externe. Vérifiez la résolution avec `getent hosts` et l'accès applicatif avec la nouvelle connexion dans le même test.

### La sémantique du refus

- **Défaut** : tout est autorisé.
- **Isolation** : dès qu'une politique sélectionne le Pod pour une direction, tout le reste est refusé.
- **Ajout** : les politiques s'additionnent ; une seconde politique ne « surcharge » pas la première, elle ajoute des autorisations.
- **Ports** : un port numérique ou nommé (`port: http`, le nom du port du **conteneur**) ; pas de port `0` magique.
- **Fin de vie d'une connexion** : selon le datapath, une connexion établie avant la politique peut continuer ou être coupée ; testez avec une nouvelle connexion.

## 4.2 Au-delà de NetworkPolicy : AdminNetworkPolicy et politiques L7

NetworkPolicy standard reste L3/L4 et au namespace. Des CRD étendent :

- **AdminNetworkPolicy / BaselineAdminNetworkPolicy** (Kubernetes Network Policy API, selon version) : politiques de niveau cluster par administrateur, prioritaires sur les NetworkPolicy, utiles pour imposer des règles de base que les applications ne peuvent pas contourner. Vérifiez les CRD et le support du CNI (`kubectl get crd | grep policy.networking.k8s.io`).
- **CiliumNetworkPolicy** : L7 (HTTP, gRPC, DNS), identités de sécurité (labels), règles cluster-wide (`CiliumClusterwideNetworkPolicy`), déni DNS, règles par FQDN. Attention : les règles DNS/FQDN nécessitent le proxy DNS et une gestion de cache ; une résolution changer d'IP peut ouvrir/fermer des flux.
- **Calico NetworkPolicy** : ordre, actions allow/deny/log, règles globales, règles basées sur les services applicatifs (selon édition), étiquettes.
- **Antrea NetworkPolicy** : règles L7, priorité, `ClusterNetworkPolicy`.

Les politiques d'administration répondent à un problème organisationnel : une équipe applicative ne doit pas pouvoir annuler une règle globale de sécurité en créant une NetworkPolicy plus permissive. `AdminNetworkPolicy` s'évalue avant les NetworkPolicy avec des actions `Allow`, `Deny` et `Pass` ; une règle `Deny` l'emporte sur les autorisations applicatives, et `Pass` laisse la main aux politiques suivantes. `BaselineAdminNetworkPolicy` fournit un filet de sécurité par défaut, généralement en refusant ce qui n'a été autorisé nulle part. Ces objets sont cluster-wide et écrits par les administrateurs ; leur prise en charge dépend du CNI et de la version des CRD, d'où l'intérêt de vérifier `kubectl get crd | grep policy.networking.k8s.io` et de tester réellement un flux. Avec Cilium, les règles L7 sont implémentées en redirigeant le trafic vers un proxy Envoy intégré : les couches L3/L4 sont évaluées dans le datapath, puis les requêtes HTTP/gRPC sont analysées par le proxy selon la méthode, le chemin ou les en-têtes. Cette capacité n'existe que si le proxy L7 est activé et si le trafic est en clair ou terminé par un proxy capable de lire le protocole ; du TLS de bout en bout non terminé ne peut pas être inspecté L7, sauf terminaison. Les règles par FQDN fonctionnent via le proxy DNS : Cilium observe la résolution et autorise les IP correspondantes pendant une durée de cache, ce qui explique les cas où un nom résout vers une nouvelle IP et où le flux est temporairement bloqué ou, à l'inverse, une IP ancienne reste autorisée jusqu'à expiration. Ce n'est pas un filtrage magique au niveau du paquet.

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: api-allow-get
  namespace: app
spec:
  endpointSelector:
    matchLabels: { app: api }
  ingress:
  - fromEndpoints:
    - matchLabels: { app: front }
    toPorts:
    - ports: [{ port: "8080", protocol: TCP }]
      rules:
        http:
        - method: GET
          path: "/api/v1/.*"
```

> **À l'examen**
> Ne confondez pas « la politique est appliquée par le CNI » et « la politique est créée ». Vérifiez que le CNI supporte l'objet (certains ignorent les CRD, d'autres exigent un mode eBPF) et lisez les événements/status. Une NetworkPolicy standard non supportée est acceptée par l'API mais n'a aucun effet : c'est un piège classique.

### Méthode de test d'une politique

1. Identifiez les labels exacts du client et du serveur (`--show-labels`), le namespace et le port réel.
2. Testez avec et sans politique, puis retirez/ajoutez une règle.
3. Utilisez `kubectl exec` depuis un Pod représentatif, pas depuis votre poste (l'IP source n'est pas la même).
4. Vérifiez le DNS séparément : une panne DNS après application d'un default-deny est souvent un oubli de port 53.
5. Contrôlez aussi le retour (Egress du serveur pour les réponses d'une connexion établie) : dans le modèle stateful L3/L4, le retour d'une connexion autorisée est permis par le suivi de connexion ; les politiques L7 et certains datapaths peuvent être plus stricts.

## 4.3 Chiffrement au niveau nœud et Pod

### Pourquoi

Les politiques autorisent, mais le transport peut être écouté sur le réseau sous-jacent (cloud, datacenter, lien inter-sites). Le chiffrement protège la confidentialité et l'intégrité en transit ; il ne remplace ni l'authentification des charges ni l'autorisation.

### Couches de chiffrement

| Couche | Exemple | Ce qui est protégé | Ce qui ne l'est pas |
|---|---|---|---|
| **Lien/nœud** | WireGuard, IPsec (Calico, Cilium, Antrea), MACsec | Tous les paquets entre nœuds, y compris Pod-to-Pod | Trafic à l'intérieur du nœud, identité applicative, autorisation |
| **Transport applicatif** | TLS, mTLS entre charges | Contenu applicatif de bout en bout | Métadonnées réseau, disponibilité, autorisation |
| **Maillage** | Istio/Linkerd mTLS automatique | Identité de charge via certificats, chiffrement | Configuration, autorisation à définir, hors maillage |
| **Chiffrement de volume** | CSI/LUKS | Données au repos | Trafic |

Ces couches se complètent et ne se substituent pas. Le chiffrement de nœud (WireGuard ou IPsec) protège tout ce qui traverse le tunnel entre deux nœuds, y compris les paquets de Pods encapsulés : un attaquant qui capture sur le réseau physique voit des paquets chiffrés, sans savoir quels Pods communiquent ni quel protocole applicatif est utilisé. En revanche, il ne protège pas le trafic entre deux Pods du même nœud, qui reste dans le bridge ou le veth local, ni le trafic qui sort du cluster sans passer par un nœud chiffré (par exemple vers un service Internet sans TLS), ni les données au repos sur le disque. WireGuard fonctionne par échange de clés statiques par pair de nœuds et chiffre chaque paquet avec un numéro de séquence ; IPsec peut fonctionner en mode tunnel ou transport avec IKE, ce qui demande plus de configuration (SA, clés, algorithmes). Dans les deux cas, l'encapsulation ajoute un en-tête et réduit la MTU, et le chiffrement consomme du CPU proportionnellement au trafic. La rotation des clés et la distribution des clés publiques font partie de l'exploitation : une clé de nœud compromise permet de déchiffrer le trafic vers ce nœud. Enfin, l'observabilité réseau (captures, logs de flux) peut voir les métadonnées avant chiffrement ou après déchiffrement sur le nœud ; le chiffrement de nœud ne rend pas les journaux applicatifs confidentiels.

### WireGuard/IPsec dans les CNI

Cilium propose `encryption.enabled` avec `encryption.type: wireguard` ou `ipsec` (selon version/plateforme). Calico propose WireGuard (`felixconfiguration`: `wireguardEnabled`, `wireguardEnabledV6`) ou IPsec. Vérifiez l'état et les interfaces :

```bash
# WireGuard côté nœud
sudo wg show
ip -br link show type wireguard
sudo ip xfrm state | head
# Cilium
kubectl -n kube-system exec ds/cilium -- cilium status | grep -i encryption
kubectl -n kube-system get cm cilium-config -o yaml | grep -iE 'encrypt|wireguard|ipsec'
# Calico
kubectl get felixconfiguration default -o yaml | grep -iE 'wireguard|ipsec|encryption'
kubectl -n kube-system get ds calico-node -o yaml | grep -i wireguard
```

Points d'attention : MTU réduite (module 1), compatibilité noyau, performances CPU, clés et rotation, trafic entre Pods du même nœud (souvent non chiffré par WireGuard de nœud), trafic vers l'extérieur du cluster (à chiffrer au niveau applicatif/TLS), et journaux/observabilité qui peuvent voir le trafic avant chiffrement.

### Se souvenir du modèle de menace

Le chiffrement de nœud empêche l'écoute passive sur le réseau physique. Il ne stoppe pas un nœud compromis (qui détient les clés), ni une erreur d'autorisation entre deux charges légitimes, ni une fuite de données applicatives. mTLS/SPIFFE y répondent en liant le certificat à l'identité de la charge.

## 4.4 TLS pour Gateway API

Gateway API sépare le certificat (Secret TLS) de la route. Un listener HTTPS référence un Secret contenant `tls.crt` et `tls.key` ; le contrôleur le charge dans son dataplane. En production, cert-manager émet et renouvelle les certificats ; sans lui, le Secret doit être créé et renouvelé manuellement.

Le trajet d'une connexion HTTPS est le suivant. Le client résout le nom du service vers l'adresse du Gateway, ouvre une connexion TCP vers le port 443, puis envoie un `ClientHello` avec le SNI (`web.example.com`). Le proxy du Gateway choisit le listener dont le nom d'hôte correspond, présente le certificat du Secret référencé et termine la poignée TLS. Il ne peut router sur le `Host` ou le chemin HTTP qu'après avoir déchiffré la requête. Si aucun listener ne correspond au SNI, le client peut recevoir le certificat par défaut ou une erreur de handshake ; si le certificat ne contient pas le nom demandé dans ses SAN, le client échoue avant même d'envoyer la requête. Le contrôleur surveille le Secret et recharge le certificat quand il change ; cert-manager renouvelle le Secret et le contrôleur met à jour le datapath, mais un cache ou un proxy peut conserver l'ancien certificat quelques instants. C'est pourquoi un renouvellement doit être testé avec `openssl s_client` et la date d'expiration, pas seulement par le statut du Certificate. Le Secret doit être dans le namespace du Gateway ; sinon le listener reste en `InvalidCertificateRef` ou en erreur de référence. Enfin, terminer TLS au Gateway expose le trafic en clair entre le Gateway et le Pod si ce dernier n'est pas aussi en TLS : pour une politique de bout en bout, ajoutez TLS côté backend et vérifiez le certificat avec `BackendTLSPolicy`.

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: secure-gw
  namespace: demo
spec:
  gatewayClassName: envoy-gateway
  listeners:
  - name: https
    protocol: HTTPS
    port: 443
    tls:
      mode: Terminate
      certificateRefs:
      - kind: Secret
        name: web-tls
    allowedRoutes:
      namespaces:
        from: Same
```

Pour le **TLS passthrough**, le listener est `protocol: TLS` et `tls.mode: Passthrough` ; le contrôleur ne déchiffre pas et ne peut pas router sur le SNI/path. Utilisez `TLSRoute` (selon CRD) pour router par SNI. Pour mTLS vers le backend, utilisez `BackendTLSPolicy` (selon version/contrôleur) qui indique le nom de serveur et la CA et vérifie le certificat du backend. Vérifiez la disponibilité de ces ressources :

En passthrough, le proxy ne voit que l'en-tête SNI du `ClientHello` (et parfois l'ALPN) tant que le chiffrement n'est pas terminé : il peut choisir un backend par SNI, mais pas par chemin HTTP, en-tête ou méthode. Le certificat présenté au client est celui du backend, pas celui du Gateway ; il doit donc être valide pour le nom demandé et le client doit faire confiance à sa chaîne. Le Gateway ne peut pas appliquer de filtre HTTP ni lire le contenu, ce qui limite l'observabilité L7 ; en contrepartie, la clé privée ne quitte pas le backend, ce qui peut être exigé par une politique de conformité. En mode `Terminate`, le Gateway présente son propre certificat et peut router en L7, mais la clé est chargée dans le proxy. `BackendTLSPolicy` ajoute une vérification du certificat backend : le proxy se comporte comme un client TLS et vérifie le SAN et la CA, ce qui permet de détecter un backend qui présente un certificat expiré ou d'un autre nom. Sans cette vérification, le Gateway peut terminer TLS côté client et parler en TLS non vérifié au backend, ce qui donne une fausse impression de sécurité de bout en bout.

```bash
kubectl get crd | grep -E 'backendtlspolicies|tlsroutes|grpcroutes'
kubectl -n demo get gateway secure-gw -o yaml | grep -A20 status
kubectl -n demo describe gateway secure-gw
# Vérifier le certificat servi
openssl s_client -connect <adresse-gw>:443 -servername web.example.com -showcerts </dev/null 2>/dev/null | openssl x509 -noout -subject -issuer -dates -ext subjectAltName
```

### Pièges TLS

- Le Secret doit être dans le **namespace du Gateway** (ou autorisé par un `ReferenceGrant` selon le contrôleur) et contenir les clés `tls.crt`/`tls.key` ; un Secret de mauvaise forme donne un listener `InvalidCertificateRef`.
- Le nom DNS demandé doit figurer dans les SAN du certificat ; sinon le client échoue même si le routage est bon.
- Les certificats expirés sont une panne de « réseau » classique en examen : vérifiez `notAfter`.
- Le listener doit être `Programmed` et la route attachée (`Accepted`), et le protocole backend correct (`appProtocol`, `BackendTLSPolicy`).
- Rediriger HTTP vers HTTPS sans certificat valide peut masquer le problème ; testez les deux schémas.

Pour lire la sortie de `openssl s_client`, regardez d'abord le sujet et l'émetteur : le sujet ou un SAN doit correspondre au nom demandé, et l'émetteur doit être une CA de confiance du client (système ou CA privée montée). Vérifiez `notBefore`/`notAfter` avec la date du jour, puis la chaîne complète (`-showcerts`) : un certificat intermédiaire manquant donne une erreur de chaîne même si le feuillet est valide. Le message `Verify return code` indique la raison exacte ; `verify error:num=20:unable to get local issuer certificate` pointe souvent une CA intermédiaire absente, tandis qu'une erreur de nom pointe les SAN. Côté serveur, si la poignée TLS n'aboutit pas, le client reçoit une erreur de handshake et le proxy peut ne rien journaliser côté HTTP : vérifiez les logs TLS du contrôleur et que le listener est bien `Programmed`. Un test avec `curl --resolve web.example.com:443:<ip-gw> https://web.example.com/` contourne le DNS et isole la couche TLS/routage ; ajouter `-k` masque précisément le problème de certificat à ne pas masquer.

## 4.5 Identité des charges : SPIFFE/SPIRE et mTLS

Les certificats de charges (workload identity) donnent une identité forte, renouvelable et courte durée à chaque charge, indépendante des IP et des noms. **SPIFFE** définit le modèle : un identifiant `spiffe://<trust-domain>/<path>` et un document X.509-SVID/JWT-SVID. **SPIRE** est l'implémentation : un serveur (CA, registre) et des agents sur chaque nœud attestent les charges (par sélecteur : Kubernetes namespace/service account/Pod labels) et délivrent les SVID.

### Modèle

```text
Pod → agent SPIRE (socket Workload API) → SVID X.509/JWT
Sélecteurs : k8s:ns:app, k8s:sa:web, k8s:pod-label:app=web
Trust domain : example.org
```

Le serveur SPIRE ne signe que les identités enregistrées ; l'agent vérifie l'attestation du nœud et expose la Workload API (volume monté ou Unix socket) aux Pods autorisés. Les SVID sont renouvelés automatiquement avant expiration.

Le déroulement est plus précis qu'il n'y paraît. Au démarrage, l'agent SPIRE sur chaque nœud s'atteste auprès du serveur avec une preuve (identité du nœud, join token ou attestation cloud) ; une fois accepté, il reçoit sa propre identité et ouvre la Workload API locale. Un Pod qui monte le socket appelle l'API et présente ses sélecteurs (namespace, ServiceAccount, labels de Pod) ; l'agent vérifie que ces sélecteurs correspondent à une entrée de registre, puis génère un SVID X.509 (certificat et clé) ou JWT, avec une durée de vie courte et un renouvellement automatique. L'application peut charger ce SVID et l'utiliser pour mTLS, ou un proxy sidecar le fait à sa place. Plusieurs points conditionnent le succès : le Pod doit pouvoir accéder au socket (volume monté, permissions), les sélecteurs doivent correspondre exactement (un label manquant donne « no identity issued »), et le trust domain doit être cohérent entre l'émetteur et le vérificateur. Le SVID porte l'identité `spiffe://<trust-domain>/<path>` dans le SAN URI ; une autorisation peut donc autoriser cette identité plutôt qu'une IP. La rotation est automatique, mais l'application doit recharger le certificat ou utiliser une bibliothèque qui le fait ; un fichier monté sans rechargement peut expirer en mémoire. Enfin, un SVID ne prouve que l'identité : il ne dit pas ce que la charge a le droit de faire, d'où la nécessité d'une politique d'autorisation séparée.

### Exemple de registration

```yaml
apiVersion: spire.spiffe.io/v1alpha1
kind: ClusterSPIFFEID
metadata:
  name: web
spec:
  spiffeIDTemplate: "spiffe://example.org/ns/{{ .PodMeta.Namespace }}/sa/{{ .PodSpec.ServiceAccountName }}"
  podSelector:
    matchLabels: { app: web }
  workloadSelectorTemplates:
  - "k8s:ns:app"
  - "k8s:sa:web"
```

Selon l'installation, ces objets sont fournis par le SPIFFE CSI driver ou par le contrôleur SPIRE. Vérifiez la présence du socket et l'identité vue par l'application :

```bash
kubectl -n spire get pods
kubectl get crd | grep -i spiffe
kubectl -n app exec deploy/web -- ls -l /run/spire/sockets 2>/dev/null
# Exemple avec spiffe-helper ou une app qui expose son SVID
openssl x509 -in /run/spiffe/certs/svid.pem -noout -subject -dates -ext subjectAltName 2>/dev/null
```

Les identités SPIFFE s'intègrent à Envoy/Istio, Linkerd, Cilium (mutual auth via mTLS), et aux applications via bibliothèques. Un maillage (Istio, Linkerd) fournit souvent son propre système de certificats et d'identités ; l'examen attend que vous sachiez **ce que fait mTLS** et comment vérifier la configuration, pas que vous déployiez SPIRE de zéro.

> **À l'examen**
> mTLS = authentification mutuelle : le client vérifie le serveur et le serveur vérifie le client. Une erreur classique est un client qui présente un certificat dont l'identité n'est pas autorisée par la politique (mauvaise ServiceAccount, mauvais trust domain, SAN absent). Lisez les logs du proxy et la politique d'autorisation.

## 4.6 Authentification et autorisation au niveau Pod

Trois couches complémentaires :

| Couche | Question | Outil |
|---|---|---|
| **Authentification** | Qui est la charge ? | mTLS, SPIFFE, JWT/OIDC, service account tokens |
| **Autorisation** | Que peut-elle faire ? | politiques d'autorisation L7 (Istio `AuthorizationPolicy`, Cilium L7, OPA/Kyverno), RBAC pour l'API Kubernetes |
| **Audit** | Qui a fait quoi ? | logs d'accès, audit Kubernetes, télémétrie L7 |

Ces trois questions se posent dans cet ordre, et il ne faut pas confondre les mécanismes. L'authentification réseau (mTLS, SPIFFE) dit « je suis le ServiceAccount `front` du namespace `front` » ; elle ne dit pas « j'ai le droit d'appeler `/api/v1/admin` ». L'autorisation L7 répond à la seconde question, en s'appuyant sur l'identité authentifiée et sur la requête (méthode, chemin, en-tête, audience). Un jeton JWT/OIDC peut aussi porter l'identité vers des services hors maillage, tandis qu'un jeton de ServiceAccount projeté est destiné à l'API Kubernetes ou à un service qui accepte cet émetteur. Le RBAC Kubernetes, lui, autorise les appels à l'API (créer un Pod, lire un Secret) et n'a aucun effet sur le trafic Pod-to-Pod. Un Pod peut donc être parfaitement conforme à une NetworkPolicy et pourtant avoir un ServiceAccount avec trop de droits RBAC, ou l'inverse. Le contrôle réseau ne remplace pas le moindre privilège de l'identité, et le moindre privilège RBAC ne remplace pas le contrôle réseau. Enfin, les politiques d'autorisation de type `ALLOW` sont généralement additives et activent un refus par défaut dès qu'elles s'appliquent à une charge : une requête qui ne correspond à aucune règle `ALLOW` est refusée, même si le maillage est en mode permissif. Vérifiez ce comportement dans les logs du proxy (souvent un 403 avec l'identité et la règle).

### ServiceAccounts et jetons

Un Pod s'exécute avec un ServiceAccount. Le jeton projeté (audience, expiration) permet l'authentification auprès de l'API Kubernetes et auprès de services externes (OIDC federation). Ne montez pas de jetons inutiles (`automountServiceAccountToken: false`), utilisez des audiences et des durées courtes, et n'accordez pas de RBAC excessif. Le réseau ne doit pas être le seul contrôle : un Pod autorisé par NetworkPolicy peut quand même appeler l'API avec trop de droits.

### Politiques d'autorisation L7

Avec Istio, `AuthorizationPolicy` s'applique après l'authentification mTLS :

```yaml
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: api-only-front
  namespace: app
spec:
  selector:
    matchLabels: { app: api }
  action: ALLOW
  rules:
  - from:
    - source:
        principals: ["cluster.local/ns/front/sa/front"]
    to:
    - operation:
        methods: ["GET"]
        paths: ["/api/v1/*"]
```

`principals` correspond à l'identité SPIFFE du maillage (`cluster.local/ns/<ns>/sa/<sa>`), pas à une IP. C'est un contrôle L7 plus fin que NetworkPolicy : méthode HTTP, chemin, en-tête, audience JWT. Vérifiez le mode du maillage (`STRICT` mTLS), la politique à l'échelle du namespace/mesh, et les logs du proxy.

Un point de sémantique important : dans Istio, si une charge a au moins une `AuthorizationPolicy` `ALLOW`, toute requête qui ne correspond à aucune règle est refusée ; les politiques `DENY` s'évaluent avant et refusent même ce qui serait autorisé. Sans aucune politique, le trafic est autorisé. Le `principal` est vérifié sur le certificat mTLS présenté par le client : si le client n'est pas dans le maillage ou si le mode mTLS est permissif, il peut ne pas avoir de principal et être refusé par une règle qui l'exige. Le mode `STRICT` garantit que toute connexion entrante est en mTLS, mais il ne crée pas de règle d'autorisation : il faut quand même une politique pour restreindre les identités. Testez avec un Pod portant le bon ServiceAccount mais pas le bon namespace, puis avec le bon principal et un mauvais chemin : les deux doivent échouer avec des raisons différentes dans les logs Envoy. Côté Cilium, les règles L7 fonctionnent avec l'identité d'endpoint (labels) et le proxy Envoy ; côté OPA/Kyverno, l'extension porte souvent sur l'admission ou l'autorisation applicative, pas sur le datapath réseau.

Avec Cilium, les règles L7 dans `CiliumNetworkPolicy` (comme vu plus haut) s'appuient sur l'identité des endpoints (labels) et le proxy Envoy intégré. Avec OPA/Kyverno, on étend l'admission et parfois l'autorisation applicative ; ne confondez pas admission (création d'objets) et autorisation réseau.

```bash
kubectl get peerauthentications,authorizationpolicies -A 2>/dev/null
kubectl get pods -A | grep -E 'istiod|ztunnel|linkerd'
kubectl -n app exec deploy/web -- ls /var/run/secrets/tokens 2>/dev/null
kubectl auth can-i --as=system:serviceaccount:app:web get pods -n app
```

## 4.7 TP 4 — Zéro confiance, TLS et identité de charge

**Objectif** : mettre en place un modèle deny-by-default, exposer en HTTPS, chiffrer les communications et vérifier l'identité.
**Durée** : 2 h. **Lab** : kind/k3s avec CNI supportant NetworkPolicy (Calico/Cilium), cert-manager facultatif, un contrôleur Gateway API et, si possible, Istio ou Cilium pour mTLS/L7.

### Partie A — NetworkPolicy

1. Créez trois namespaces `front`, `app`, `data` et déployez un Pod `client` dans `front`, un Service `web` dans `app`, un Pod `db` dans `data`. Testez les flux initiaux.
2. Appliquez un `default-deny` Ingress/Egress dans `app`. Vérifiez que le DNS est cassé, puis ajoutez l'autorisation DNS vers `kube-system` (UDP/TCP 53). Vérifiez que le DNS fonctionne à nouveau mais que le Service web est injoignable.
3. Autorisez l'Ingress vers `web` depuis `front` uniquement sur le port du conteneur. Testez depuis `front` et depuis `data` (doit échouer). Ajoutez l'Egress du Pod `db` uniquement vers le Pod `web` et le DNS ; testez.
4. Écrivez une politique qui autorise par `ipBlock` une source externe (un Pod sur le réseau du lab), vérifiez la différence entre `ipBlock` et `namespaceSelector`. Documentez la sémantique d'addition des politiques.

### Partie B — TLS et Gateway

5. Créez un certificat auto-signé pour `web.example.com` (ou cert-manager avec un ClusterIssuer de lab) et un Secret TLS dans le namespace du Gateway. Créez un listener HTTPS et une HTTPRoute. Testez avec `curl --resolve` et vérifiez la chaîne avec `openssl s_client`.
6. Supprimez le certificat ou rendez-le invalide (mauvais nom) ; observez les conditions du Gateway et les erreurs du contrôleur. Réparez.
7. Ajoutez une redirection HTTP→HTTPS et vérifiez qu'elle ne crée pas de boucle. Testez le mode `TLS` passthrough si le contrôleur le supporte, et comparez les possibilités de routage.

### Partie C — mTLS et identité

8. Si le lab dispose d'un maillage : activez `STRICT` mTLS, créez une `AuthorizationPolicy` qui n'autorise que le ServiceAccount `front` sur `GET /`, vérifiez qu'un autre appel est refusé (403) et lisez les logs. Sinon, déployez SPIRE si possible, ou décrivez précisément les sélecteurs et le socket Workload API attendus pour `app:web`.
9. Vérifiez le certificateur et l'identité présentés (SAN/SPIFFE), la durée de vie, et testez l'échec avec un certificat d'un autre trust domain.
10. Rédigez une conclusion : quel contrôle protège contre l'écoute réseau, quel contrôle contre l'usurpation, quel contrôle contre une erreur d'autorisation applicative.

### Critères de réussite

- [ ] Le default-deny isole réellement les Pods et le DNS est autorisé explicitement.
- [ ] Vous avez démontré qu'une politique additionnelle n'écrase pas les autres.
- [ ] Le Gateway sert un certificat valide, les conditions sont lues, et la redirection fonctionne sans boucle.
- [ ] Vous avez distingué chiffrement de nœud, mTLS et autorisation L7.
- [ ] Vous avez identifié les identités (ServiceAccount, SPIFFE) et vérifié un refus.

## 4.8 Quiz

1. Que se passe-t-il dès qu'une NetworkPolicy sélectionne un Pod en Ingress sans règle `ingress` ?
2. Pourquoi un `namespaceSelector: {}` combiné à un `podSelector: {}` n'a-t-il pas la même portée qu'un `podSelector: {}` seul ?
3. Une politique d'egress autorise `port: 53` en UDP seulement. Quel scénario casse et comment le corriger ?
4. Pourquoi WireGuard entre nœuds ne protège-t-il pas le trafic entre deux Pods du même nœud ? Comment couvrir ce cas ?
5. Que vérifiez-vous quand un listener Gateway HTTPS est en `InvalidCertificateRef` ?
6. Quelle est la différence entre une `AuthorizationPolicy` Istio et une NetworkPolicy Kubernetes ?
7. Comment un ServiceAccount de Pod peut-il être utilisé pour s'authentifier auprès d'un service externe sans partager de secret statique ?

<details>
<summary>Réponses</summary>

1. Le Pod devient isolé pour l'Ingress : tout trafic entrant est refusé, y compris depuis son namespace, sauf si une autre politique l'autorise.
2. `namespaceSelector: {}` sélectionne tous les namespaces ; combiné à `podSelector: {}`, il autorise tous les Pods de tous les namespaces. `podSelector: {}` seul limite aux Pods du namespace de la politique.
3. Les réponses DNS dépassant la taille UDP peuvent basculer en TCP, et certains résolveurs ou clients essaient TCP ; la résolution échoue ou est lente. Autorisez UDP et TCP sur 53, et vérifiez les serveurs/search.
4. WireGuard de nœud chiffre les paquets qui traversent l'interface WireGuard entre nœuds ; le trafic local entre Pods d'un même nœud passe par le bridge/veth et n'emprunte pas ce tunnel. Pour le couvrir : chiffrement de Pod à Pod (mTLS applicatif, maillage, IPsec en mode transport si supporté, ou chiffrement de la charge applicative).
5. L'existence du Secret dans le bon namespace, les clés `tls.crt`/`tls.key`, la validité et le SAN du certificat, les droits du contrôleur, et si le contrôleur accepte ce Secret (référence autorisée).
6. NetworkPolicy opère en L3/L4 sur des IP/ports/labels de Pods et ne voit pas HTTP. `AuthorizationPolicy` opère en L7 sur l'identité mTLS et les attributs de requête (méthode, chemin, en-têtes, JWT), après authentification par le maillage.
7. Par jetons projetés à audience et durée de vie courtes (OIDC federation) : le service externe fait confiance à l'émetteur Kubernetes pour l'audience donnée, le Pod présente le jeton, sans secret statique partagé.
</details>

# Module 5 — Observabilité réseau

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
> **Méthode** : partir du symptôme utilisateur, formuler une hypothèse de couche, choisir le signal le moins coûteux qui la confirme ou la réfute, puis corréler par labels et horodatage (NTP). En cas de doute, une capture ciblée est la preuve ultime — mais elle ne remplace pas les compteurs du datapath.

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

## 5.6 TP 5 — Incidents réseau et postmortem

**Objectif** : diagnostiquer avec métriques, traces et logs, puis documenter.
**Durée** : 1 h 15. **Lab** : cluster de TP avec Prometheus/Grafana (kube-prometheus-stack) et, si possible, Hubble ou Istio/Jaeger.

### Partie A — Observer

1. Déployez une application `web` (nginx) et un client. Générez du trafic (boucle `curl`, éventuellement avec des noms DNS valides et invalides).
2. Interrogez Prometheus : trafic par Pod, erreurs DNS, endpoints prêts, redémarrages. Trouvez au moins trois métriques pertinentes et écrivez une requête PromQL pour chacune.
3. Activez ou utilisez le tracing disponible. Envoyez une requête avec un `traceparent`, retrouvez la trace et listez les spans. Si le tracing n'est pas disponible, décrivez les spans attendus et les attributs utiles.

### Partie B — Trois pannes

4. **Panne DNS** : appliquez une NetworkPolicy qui bloque UDP/TCP 53 pour le client. Constatez avec `dig`, logs CoreDNS et métriques. Corrigez.
5. **Panne Service** : modifiez le selector pour qu'il ne corresponde à aucun Pod. Observez les EndpointSlices, les métriques `kube_endpoint_address_available`, les logs éventuels. Corrigez.
6. **Panne TLS/Gateway** : rendez le Secret TLS invalide ou expirez le certificat. Observez les conditions, les logs du contrôleur et l'erreur client (`curl -v`, `openssl s_client`). Corrigez.
7. Pour chaque panne, notez : heure, symptôme, signal utilisé, hypothèse, test, cause, correctif, temps de résolution.

### Partie C — Postmortem et alerte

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

# Examen final — Simulation CKNE

**Durée** : 2 h · **Barème** : 100 points · **Seuil de réussite** : 67/100 · **Documents autorisés** : documentation Kubernetes et CNI officielle uniquement, si votre contexte d'entraînement le permet ; en conditions réelles, vérifiez les règles de l'examen CKNE avant de vous y présenter.
**Consignes** : répondez dans un fichier `reponses.md` ou directement dans votre terminal pour les exercices pratiques. Pour chaque tâche, indiquez les commandes exécutées, les observations et la conclusion. Ne modifiez pas les composants `kube-system` sans nécessité et sauvegardez les objets avant de les modifier.

> Cet examen blanc est un entraînement. Il ne reproduit pas les questions officielles et ne garantit pas la réussite. Les noms de CRD, les versions d'API et les contrôleurs varient : adaptez selon le cluster fourni.

## Partie 1 — Questions courtes (30 points, 3 points chacune)

1. Expliquez pourquoi une adresse ClusterIP n'apparaît sur aucune interface et comment un paquet atteint un Pod backend.
2. Une NetworkPolicy avec `policyTypes: [Ingress]` et aucune règle `ingress` est appliquée à un Pod. Décrivez précisément l'effet et une exception à vérifier côté kubelet.
3. Pourquoi un Service headless est-il utile pour un StatefulSet ? Donnez le nom DNS d'un Pod `db-0` du Service `db` dans le namespace `data`.
4. Un Pod doit joindre un partenaire externe qui n'accepte que l'IP `203.0.113.10`. Décrivez le mécanisme Kubernetes/CNI et les vérifications nécessaires.
5. Quelles sont les différences entre le chiffrement WireGuard entre nœuds et mTLS entre charges ? Que manque-t-il à chacun ?
6. Un `Gateway` HTTPS est `Programmed: True`, la route est `Accepted: True`, mais le client reçoit une erreur de certificat. Citez trois causes possibles et la commande de vérification.
7. Pourquoi `ndots:5` peut-il ralentir les résolutions de noms externes ? Comment le constater sans modifier le cluster ?
8. Que signifient `ResolvedRefs: False` et `Accepted: False` sur un HTTPRoute ? Donnez une cause pour chacun.
9. Un Service a 3 EndpointSlices avec des adresses prêtes, mais le trafic échoue. Citez quatre vérifications au niveau du Service/datapath.
10. Vous voyez des paquets visibles sur le veth côté hôte mais pas dans le namespace du Pod. Quelles causes suspectez-vous et comment confirmer ?

## Partie 2 — Exercices pratiques (40 points)

### Exercice 1 — Service et NetworkPolicy (15 points)

Dans le namespace `ex1`, un Deployment `api` (image nginx, 2 réplicas, labels `app=api`) doit être joignable :

- par les Pods du namespace `front` portant `role=client`, sur TCP 80 ;
- par le DNS du cluster (CoreDNS dans `kube-system`) sur UDP/TCP 53 pour les requêtes sortantes de `api` ;
- par personne d'autre, y compris les Pods du namespace `ex1` non marqués `role=client`.

Écrivez les objets Service et NetworkPolicy nécessaires, appliquez-les, testez depuis `front`/`role=client`, depuis un Pod `front`/`role=other` et depuis un Pod `ex1` non marqué. Expliquez la sémantique d'addition et donnez les commandes de preuve. Assurez-vous que le DNS de `api` fonctionne après application du default-deny.

### Exercice 2 — DNS, Gateway et TLS (15 points)

1. Un Service `web` dans `ex2` n'est pas résolu par le nom `web.ex2.svc.cluster.local`. Rédigez une séquence de diagnostic ordonnée (max 8 commandes) qui couvre le Pod client, les EndpointSlices, le Service DNS et CoreDNS.
2. Créez un `Gateway` HTTPS (port 443) et une `HTTPRoute` pour `app.ex2.example` vers le Service `web` (port 80). Utilisez un certificat auto-signé contenant le SAN `app.ex2.example`. Vérifiez avec `curl --resolve` et `openssl s_client`.
3. Ajoutez une redirection HTTP→HTTPS sur le port 80. Expliquez pourquoi il ne faut pas créer de boucle entre les listeners et la route.

### Exercice 3 — Trafic avancé et observabilité (10 points)

1. Un Pod `payment` doit sortir par un nœud egress dédié. Écrivez une politique d'egress compatible avec votre CNI et décrivez deux vérifications prouvant que le trafic sort bien par ce nœud.
2. Écrivez trois requêtes PromQL : latence p99 DNS, taux de réponses DNS non `NOERROR`, services sans endpoint prêt. Justifiez les fenêtres et les seuils.

## Partie 3 — Cas d'incident (30 points, 15 points chacun)

### Cas A — « Le Service répond une fois sur deux »

Contexte : une application `shop` (5 réplicas) est exposée par un Service. Les EndpointSlices montrent 5 adresses prêtes, toutes sur des nœuds A, B et C. Environ la moitié des requêtes échouent en timeout, depuis tous les nœuds. Aucun changement récent de politique. Les métriques montrent que les règles kube-proxy se synchronisent correctement. Le trafic vers l'IP des Pods depuis un Pod client fonctionne pour certains, pas pour d'autres.

1. Proposez trois hypothèses classées par probabilité.
2. Rédigez les commandes de diagnostic (max 10) qui discriminent ces hypothèses.
3. Pour chaque hypothèse, indiquez le correctif probable et la vérification.

### Cas B — « Le LLM est lent à démarrer mais rapide ensuite »

Contexte : un Service LLM streamé est exposé par un Gateway. Le TTFB est parfois de 8 à 15 secondes, puis les tokens arrivent rapidement. Le CPU/GPU des backends est stable. Les métriques du proxy montrent des temps d'attente avant le premier octet ; les logs du proxy ne montrent pas d'erreur.

1. Citez quatre causes possibles côté proxy/équilibrage et deux côté backend.
2. Quelles observations (métriques, traces, commandes) feraient la différence entre un problème de buffering et un problème de routage/file d'attente ?
3. Proposez deux changements de configuration et un test A/B mesurant le TTFB avant/après.

<details>
<summary>Voir le corrigé (à ne consulter qu'après avoir rédigé vos réponses)</summary>

Le corrigé détaillé se trouve en **annexe E**, section « Examen blanc ».
</details>

# Annexe A — Glossaire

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

# Annexe B — Checklists et modèles YAML

## B.1 Checklist avant de modifier un cluster

- [ ] J'ai noté l'état initial (objets, métriques, captures) et la commande de retour arrière.
- [ ] Je travaille sur le bon contexte (`kubectl config current-context`) et le bon namespace.
- [ ] Le CNI supporte les objets que je vais créer (NetworkPolicy standard, CRD L7, egress gateway).
- [ ] Je n'annonce aucun préfixe public par erreur ; les plages sont réservées.
- [ ] Mes changements DNS / Gateway / politiques sont testés depuis un Pod, pas seulement depuis mon poste.
- [ ] Je n'expose pas de Secret ni de données sensibles dans les logs, traces ou annotations.
- [ ] Les certificats ont un SAN correct et ne sont pas proches de l'expiration.
- [ ] Je sais quelle commande prouvera que le changement fonctionne.

## B.2 Checklist de diagnostic réseau

- [ ] `kubectl get pod -o wide`, `describe`, événements.
- [ ] Namespace réseau du Pod, interfaces, routes, DNS (`/etc/resolv.conf`).
- [ ] Joignabilité IP du Pod, puis nom du Service, puis nom du Pod.
- [ ] EndpointSlices prêtes et ports corrects.
- [ ] NetworkPolicy dans le namespace du client et du serveur, y compris le DNS.
- [ ] Composants CNI en bonne santé, logs sans erreur, pas d'IPAM épuisé.
- [ ] Règles kube-proxy/eBPF pour le Service, compteurs, conntrack.
- [ ] MTU et pertes de gros paquets (`ping -M do`, compteurs d'interface).
- [ ] Capture sur le client, sur le nœud, dans le namespace du serveur.
- [ ] Si le nom échoue et l'IP fonctionne : DNS ; si l'IP du Pod fonctionne et le Service non : datapath Service.

## B.3 Modèle — Service, Deployment et NetworkPolicy

```yaml
apiVersion: v1
kind: Service
metadata:
  name: web
  namespace: app
spec:
  selector:
    app: web
  ports:
  - name: http
    port: 80
    targetPort: http
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: web
  namespace: app
spec:
  podSelector:
    matchLabels:
      app: web
  policyTypes: [Ingress, Egress]
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: front
      podSelector:
        matchLabels:
          app: front
    ports:
    - protocol: TCP
      port: 8080
  egress:
  - to:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: kube-system
    ports:
    - protocol: UDP
      port: 53
    - protocol: TCP
      port: 53
```

Le `targetPort` est ici un **nom de port** du conteneur (`http`), ce qui évite de désynchroniser Service et Pod. Le port de la politique est le port du **Pod**, pas le port du Service.

## B.4 Modèle — Gateway API avec TLS et redirection

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: app-gw
  namespace: app
spec:
  gatewayClassName: envoy-gateway
  listeners:
  - name: http
    protocol: HTTP
    port: 80
    allowedRoutes:
      namespaces:
        from: Same
  - name: https
    protocol: HTTPS
    port: 443
    tls:
      mode: Terminate
      certificateRefs:
      - kind: Secret
        name: app-tls
    allowedRoutes:
      namespaces:
        from: Same
---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: app
  namespace: app
spec:
  parentRefs:
  - name: app-gw
  hostnames:
  - app.example.com
  rules:
  - matches:
    - path:
        type: PathPrefix
        value: /
    filters:
    - type: RequestRedirect
      requestRedirect:
        scheme: https
        statusCode: 301
---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: app-https
  namespace: app
spec:
  parentRefs:
  - name: app-gw
  hostnames:
  - app.example.com
  rules:
  - matches:
    - path:
        type: PathPrefix
        value: /
    backendRefs:
    - name: web
      port: 80
```

## B.5 Modèle — Pod multi-interface

```yaml
apiVersion: k8s.cni.cncf.io/v1
kind: NetworkAttachmentDefinition
metadata:
  name: data-net
  namespace: app
spec:
  config: |
    {
      "cniVersion": "1.0.0",
      "type": "macvlan",
      "master": "eth1",
      "mode": "bridge",
      "ipam": {
        "type": "whereabouts",
        "range": "192.168.200.0/24",
        "gateway": "192.168.200.1"
      }
    }
---
apiVersion: v1
kind: Pod
metadata:
  name: multi
  namespace: app
  annotations:
    k8s.v1.cni.cncf.io/networks: data-net
spec:
  containers:
  - name: app
    image: ghcr.io/nicolaka/netshoot
    command: ["sleep", "infinity"]
```

## B.6 Modèle — Egress gateway Cilium

```yaml
apiVersion: cilium.io/v2
kind: CiliumEgressGatewayPolicy
metadata:
  name: payment-egress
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

Étiquetez le nœud egress (`kubectl label node <n> egress.cilium.io=true`) et vérifiez que Cilium est configuré pour l'egress gateway. Adaptez les champs à votre version.

## B.7 Modèle — PromQL d'alerte

```yaml
groups:
- name: network
  rules:
  - alert: ServiceWithoutReadyEndpoints
    expr: kube_endpoint_address_available{namespace!~"kube-system"} == 0
    for: 5m
    labels:
      severity: warning
    annotations:
      summary: "Service sans endpoint prêt"
      description: "{{ $labels.namespace }}/{{ $labels.endpoint }} n'a aucun backend prêt."
  - alert: CoreDNSServfailRate
    expr: |
      sum(rate(coredns_dns_responses_total{rcode="SERVFAIL"}[5m]))
      /
      clamp_min(sum(rate(coredns_dns_requests_total[5m])), 1) > 0.01
    for: 10m
    labels:
      severity: critical
    annotations:
      summary: "Taux de SERVFAIL DNS supérieur à 1 %"
```

Vérifiez les noms de métriques et de labels de votre installation avant de déployer ces règles.

# Annexe C — Bibliographie et sources primaires

Les liens ci-dessous pointent vers les sources officielles ou les projets de référence. Les versions évoluent : vérifiez la date de consultation et la version de Kubernetes/CNI de votre cluster.

## Certification et curriculum

- CNCF — Certified Kubernetes Network Engineer (CKNE) : https://www.cncf.io/training/certification/ckne/
- Linux Foundation — CKNE : https://training.linuxfoundation.org/certification/certified-kubernetes-network-engineer-ckne/
- Curriculum CKNE (CNCF) : https://raw.githubusercontent.com/cncf/curriculum/master/CKNE_Curriculum.pdf
- Annonce CNCF du 10 novembre 2026 : https://www.cncf.io/announcements/2026/11/10/cncf-launches-certified-kubernetes-network-engineer-certification-ckne-to-advance-production-ready-networking-skills-for-ai-era/
- Kubernetes — Training and certification : https://kubernetes.io/training/

## Kubernetes réseau

- Documentation Kubernetes — Services, Load Balancing, and Networking : https://kubernetes.io/docs/concepts/services-networking/
- Service : https://kubernetes.io/docs/concepts/services-networking/service/
- DNS for Services and Pods : https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/
- Network Policies : https://kubernetes.io/docs/concepts/services-networking/network-policies/
- Gateway API (documentation Kubernetes) : https://kubernetes.io/docs/concepts/services-networking/gateway/
- EndpointSlices : https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/
- kube-proxy : https://kubernetes.io/docs/reference/networking/virtual-ips/
- Debug Services : https://kubernetes.io/docs/tasks/debug/debug-application/debug-service/
- Cluster Networking : https://kubernetes.io/docs/concepts/cluster-administration/networking/

## CNI et projets

- Spécification CNI : https://github.com/containernetworking/cni/blob/main/SPEC.md
- Plugins CNI : https://www.cni.dev/plugins/current/
- CNI — Network plugins (Kubernetes) : https://kubernetes.io/docs/concepts/extend-kubernetes/compute-storage-net/network-plugins/
- Calico : https://docs.tigera.io/calico/latest/about/
- Calico — BGP : https://docs.tigera.io/calico/latest/networking/configuring/bgp
- Calico — IPAM : https://docs.tigera.io/calico/latest/networking/ipam/get-started-ip-addresses
- Cilium : https://docs.cilium.io/en/stable/
- Cilium — IPAM : https://docs.cilium.io/en/stable/network/concepts/ipam/
- Cilium — BGP : https://docs.cilium.io/en/stable/network/bgp-control-plane/
- Cilium — Egress Gateway : https://docs.cilium.io/en/stable/network/egress-gateway/
- Cilium — Encryption : https://docs.cilium.io/en/stable/security/network/encryption/
- Cilium — Cluster Mesh : https://docs.cilium.io/en/stable/network/clustermesh/
- Cilium — Hubble : https://docs.cilium.io/en/stable/observability/hubble/
- Flannel : https://github.com/flannel-io/flannel
- Antrea : https://antrea.io/docs/
- Multus CNI : https://github.com/k8snetworkplumbingwg/multus-cni
- Whereabouts : https://github.com/k8snetworkplumbingwg/whereabouts

## Gateway API et exposition

- Gateway API : https://gateway-api.sigs.k8s.io/
- Gateway API — HTTPRoute : https://gateway-api.sigs.k8s.io/reference/spec/#httproute
- Gateway API — ReferenceGrant : https://gateway-api.sigs.k8s.io/api-types/referencegrant/
- Envoy Gateway : https://gateway.envoyproxy.io/docs/
- MetalLB : https://metallb.io/
- MetalLB — BGP : https://metallb.io/concepts/bgp/
- ingress-nginx : https://kubernetes.github.io/ingress-nginx/

## Multi-cluster

- Kubernetes Multicluster Services API : https://github.com/kubernetes-sigs/mcs-api
- Submariner : https://submariner.io/
- Istio — Multi-cluster : https://istio.io/latest/docs/setup/install/multicluster/
- Istio — ServiceEntry : https://istio.io/latest/docs/reference/config/networking/service-entry/
- Istio — Egress : https://istio.io/latest/docs/tasks/traffic-management/egress/

## Sécurité et identité

- SPIFFE : https://spiffe.io/docs/latest/spiffe-about/overview/
- SPIRE : https://spiffe.io/docs/latest/spire-about/spire-concepts/
- Istio — Authentication : https://istio.io/latest/docs/concepts/security/
- Istio — AuthorizationPolicy : https://istio.io/latest/docs/reference/config/security/authorization-policy/
- cert-manager : https://cert-manager.io/docs/
- Kubernetes — Service Accounts : https://kubernetes.io/docs/concepts/security/service-accounts/
- Kubernetes — RBAC : https://kubernetes.io/docs/reference/access-authn-authz/rbac/
- Kubernetes — Audit : https://kubernetes.io/docs/tasks/debug/debug-cluster/audit/
- Cilium — Network Policy : https://docs.cilium.io/en/stable/security/policy/
- Calico — Network Policy : https://docs.tigera.io/calico/latest/network-policy/

## Observabilité

- Prometheus — Querying basics : https://prometheus.io/docs/prometheus/latest/querying/basics/
- OpenTelemetry — Concepts : https://opentelemetry.io/docs/concepts/
- OpenTelemetry — Propagation : https://www.w3.org/TR/trace-context/
- Jaeger : https://www.jaegertracing.io/docs/
- Grafana Tempo : https://grafana.com/docs/tempo/latest/
- kube-state-metrics : https://github.com/kubernetes/kube-state-metrics
- node_exporter : https://github.com/prometheus/node_exporter
- Hubble — Observe : https://docs.cilium.io/en/stable/observability/hubble/hubble-cli/

## Outils de lab

- kind : https://kind.sigs.k8s.io/
- minikube : https://minikube.sigs.k8s.io/docs/
- k3s : https://docs.k3s.io/
- netshoot : https://github.com/nicolaka/netshoot
- kube-prometheus-stack : https://github.com/prometheus-community/helm-charts/tree/main/charts/kube-prometheus-stack
- FRR (BGP de lab) : https://docs.frrouting.org/
- Killer.sh (simulateur associé aux certifications Linux Foundation) : https://killer.sh/

# Annexe D — Aide-mémoire des commandes

## Contexte et inspection

```bash
kubectl config current-context
kubectl get pods -A -o wide
kubectl -n <ns> get svc,ep,endpointslice,pods -o wide
kubectl -n <ns> describe pod <pod>
kubectl -n <ns> get events --sort-by=.lastTimestamp | tail -30
kubectl -n <ns> get pod <pod> -o yaml
kubectl api-resources | grep -Ei 'network|gateway|cilium|calico'
kubectl explain <resource>.spec --recursive
```

## Namespace réseau et nœud

```bash
sudo ls -l /etc/cni/net.d/
ls -l /opt/cni/bin/
sudo crictl pods
sudo nsenter -t <pid> -n ip -br addr
sudo nsenter -t <pid> -n ip route
sudo nsenter -t <pid> -n ss -lntup
sudo nsenter -t <pid> -n cat /etc/resolv.conf
sudo ip -br link
sudo ip -d link show <veth>
cat /sys/class/net/<veth>/iflink
ip -4 route show
ip rule show
sysctl net.ipv4.ip_forward
ip link show | grep -E 'mtu|vxlan|wg'
sudo wg show
sudo ip xfrm state | head
```

## CNI, IPAM et BGP

```bash
kubectl -n kube-system get pods -o wide | grep -Ei 'calico|cilium|flannel|antrea|multus'
kubectl -n kube-system get ds
kubectl -n kube-system logs ds/calico-node -c calico-node --tail=100
kubectl -n kube-system logs ds/cilium --tail=100
kubectl -n kube-system exec ds/cilium -- cilium status --verbose
kubectl -n kube-system exec ds/cilium -- cilium ipam status
kubectl -n kube-system exec ds/cilium -- cilium service list
kubectl -n kube-system exec ds/cilium -- cilium bgp peers
kubectl -n kube-system exec ds/cilium -- cilium clustermesh status
kubectl get nodes -o custom-columns=NODE:.metadata.name,PODCIDR:.spec.podCIDR
kubectl get ippools.crd.projectcalico.org -o wide
kubectl get ipamblocks.crd.projectcalico.org | head
kubectl get bgpconfiguration default -o yaml
kubectl get bgppeers.crd.projectcalico.org -o wide
kubectl get network-attachment-definitions.k8s.cni.cncf.io -A
kubectl get crd | grep -E 'gateway.networking|cilium.io|metallb.io|multicluster'
```

## Services, DNS et règles

```bash
kubectl get pod -l <selector> --show-labels
kubectl get endpointslice -l kubernetes.io/service-name=<svc> -o yaml
kubectl -n kube-system get cm kube-proxy -o yaml | grep 'mode:'
kubectl -n kube-system get cm coredns -o yaml
kubectl -n kube-system logs deploy/coredns --tail=100
sudo iptables-save -t nat | grep <clusterip>
sudo iptables -t nat -L KUBE-SVC-xxxx -n -v
sudo ipvsadm -Ln
sudo nft list tables
sudo conntrack -L | head
sudo conntrack -S
kubectl run t --rm -it --image=ghcr.io/nicolaka/netshoot -- dig +short <nom>
kubectl run t --rm -it --image=ghcr.io/nicolaka/netshoot -- dig @<dns-ip> <nom>
kubectl run t --rm -it --image=ghcr.io/nicolaka/netshoot -- curl -v --max-time 3 http://<svc>
```

## Multus

```bash
kubectl get crd network-attachment-definitions.k8s.cni.cncf.io
kubectl -n kube-system get pods -l app=multus
kubectl get pod <pod> -o jsonpath='{.metadata.annotations.k8s\.v1\.cni\.cncf\.io/network-status}' | jq
kubectl exec <pod> -- ip -br addr
```

## Gateway API et TLS

```bash
kubectl get gatewayclasses
kubectl get gateway,httproute,grpcroute -A
kubectl get gateway <gw> -o yaml | grep -A20 status
kubectl get httproute <route> -o yaml | grep -A25 status
kubectl get secret <tls> -o jsonpath='{.data.tls\.crt}' | base64 -d | openssl x509 -noout -subject -issuer -dates -ext subjectAltName
openssl s_client -connect <addr>:443 -servername <host> -showcerts </dev/null 2>/dev/null | openssl x509 -noout -subject -dates -ext subjectAltName
curl -vk --resolve <host>:443:<addr> https://<host>/
kubectl -n <ns> get events --sort-by=.lastTimestamp | grep -i gateway
```

## Politiques

```bash
kubectl get networkpolicies -A
kubectl get networkpolicies -n <ns> -o yaml
kubectl get adminnetworkpolicies,banp -A 2>/dev/null
kubectl get ciliumnetworkpolicies,ciliumclusterwidenetworkpolicies -A 2>/dev/null
kubectl get authorizationpolicies,peerauthentications -A 2>/dev/null
kubectl auth can-i --as=system:serviceaccount:<ns>:<sa> <verb> <resource> -n <ns>
```

## Capture et réseau

```bash
sudo tcpdump -ni any -c 20 'host <ip>'
sudo tcpdump -ni any 'udp port 53 or tcp port 53' -c 20
sudo tcpdump -ni <veth> -c 20 icmp
sudo nsenter -t <pid> -n tcpdump -ni eth0 -c 20 icmp
ping -M do -s 1472 <ip>
ping -M do -s 1432 <ip>
ss -tin state established
nstat -az | grep -E 'Retrans|Drop|Overflow'
ip -s link show <iface>
```

## Observabilité

```bash
kubectl -n monitoring port-forward svc/prometheus-kube-prometheus-prometheus 9090:9090
curl -s 'http://127.0.0.1:9090/api/v1/query?query=up' | jq
kubectl -n kube-system exec ds/cilium -- hubble observe --namespace <ns> --last 50
kubectl -n kube-system exec ds/cilium -- hubble observe --verdict DROPPED --last 50
kubectl -n kube-system exec ds/cilium -- hubble observe --to-pod <ns>/<pod> --protocol http --last 20
kubectl top pods -A
kubectl top nodes
kubectl logs <pod> --tail=100
kubectl -n kube-system logs deploy/coredns --tail=100
```

## PromQL à adapter

```promql
sum by (pod, namespace) (rate(container_network_receive_bytes_total[5m]))
sum by (pod) (rate(container_network_receive_packets_dropped_total[5m]))
sum(rate(coredns_dns_responses_total{rcode!="NOERROR"}[5m]))
histogram_quantile(0.99, sum(rate(coredns_dns_request_duration_seconds_bucket[5m])) by (le))
node_nf_conntrack_entries / node_nf_conntrack_entries_limit
kube_endpoint_address_available{namespace!~"kube-system"} == 0
sum by (pod) (increase(kube_pod_container_status_restarts_total{namespace="kube-system"}[15m])) > 0
```

## Sécurité et contexte d'examen

- `kubectl create` / `kubectl apply` : vérifiez le namespace courant (`kubectl config set-context --current --namespace=<ns>`).
- Avant de modifier un objet : `kubectl get <res> <nom> -o yaml > /tmp/<nom>.yaml`.
- Après modification : `kubectl diff -f <fichier>` puis `kubectl apply -f <fichier>`.
- Ne supprimez pas les ressources système ; lisez les conditions et les événements.
- Gérez le temps : une tâche bloquée = notez l'hypothèse, passez, revenez ensuite.
- Vérifiez chaque tâche par une commande observable.

# Annexe E — Corrigés des TP et de l'examen blanc

Les corrigés donnent une démarche et des commandes représentatives. Les noms d'interfaces, de contrôleurs, de CRD et les sorties exactes varient selon votre cluster : l'important est la méthode, la preuve et la vérification.

## E.1 Corrigé du TP 1 — Rayons X d'un Pod, CNI, Multus et capture

### Partie A

1. Les Pods sont dans `tp1` :
    - `kubectl get pods -o wide` donne l'IP et le nœud.
    - Le CNI est identifié par les DaemonSets de `kube-system` (Calico, Cilium, Flannel, etc.) et par `/etc/cni/net.d/` sur le nœud.

2. Le CIDR des Pods vient de `kubectl get nodes -o custom-columns=...` et de la configuration du CNI (IPPools Calico, `cilium-config`).
    - Les plages Service et Pod ne doivent pas se chevaucher.

3. `ip -br addr` montre `eth0` et `lo` :
    - La passerelle est l'IP du bridge ou du next-hop fourni par le CNI.
    - Le DNS pointe vers le ClusterIP de `kube-dns`.
    - La MTU des veth/bridges est souvent celle du nœud ou réduite de l'encapsulation
    - On la compare avec `ip link show`.

4. Si le ping ICMP passe mais `ping -M do -s 1472` échoue : la MTU effective est inférieure à 1500 ou l'ICMP de fragmentation est filtré.
    - Testez 1432 (VXLAN) ou 1372 (WireGuard + surcharge), et vérifiez la MTU du CNI et de l'interface physique.

5. La capture côté nœud montre ICMP echo request/reply entre l'IP du client et celle du serveur.
    - Pour capturer dans le namespace, utilisez `nsenter -t <pid> -n tcpdump -ni eth0`
    - Le PID est celui du conteneur pause ou du sandbox.
    - Un paquet visible côté hôte mais pas dans le namespace indique un problème d'interface/bridge/filtrage avant le namespace.

6. En supprimant `server`, l'EndpointSlice passe à zéro backend prêt (ou supprime l'adresse) après la mise à jour de l'objet Pod/EndpointSlice.
    - Un Service survit avec zéro endpoint : les connexions échouent jusqu'au retour d'un Pod prêt.


### Partie B

7. La NAD doit être dans le namespace du Pod ou référencée explicitement.
    - `master: eth0` est un exemple : sur un nœud réel, l'interface parente doit exister et supporter macvlan
    - En kind, les interfaces virtuelles ne supportent pas toujours macvlan.
    - Adaptez ou utilisez un bridge/NAD plus simple selon le lab.

8. L'annotation `network-status` liste les interfaces et IPs.
    - `ip -br addr` montre `eth0` (réseau Kubernetes) et `net1` (macvlan).
    - La route par défaut reste sur `eth0` : pour router `172.30.0.0/24` via `net1`, ajoutez une route dans le Pod (`ip route add 172.30.0.0/24 dev net1`) ou configurez-la via le plugin CNI (routes dans la NAD)
    - Le retour depuis les autres nœuds exige une route vers l'IP du Pod sur `net1` (ou un routeur qui la connaît).

9. Documentez : CNI, mode (VXLAN/IPIP/eBPF), CIDR, MTU, captures, erreurs.
    - Un Pod `ContainerCreating` avec `failed to find network attachment definition` = NAD absente ou mauvais namespace
    - `failed to create sandbox` = CNI/IPAM/noyau.


## E.2 Corrigé du TP 2 — Publier une application, DNS et Gateway API

### Partie A

1. Le Service `web` a un ClusterIP, un ou plusieurs EndpointSlices avec les 3 IP de Pods et le port 80.

2. `curl` et `dig` depuis le Pod `client` fonctionnent.

3. **Panne 1** : selector `app: broken` → aucun Pod sélectionné → EndpointSlices sans adresses prêtes.
    - `curl` échoue (timeout ou connexion refusée selon le datapath).
    - Correctif : rétablir `app: web`.
    - Preuve : EndpointSlices et `curl` OK.

4. **Panne 2** : `targetPort` vers un port fermé → EndpointSlices pointent sur un port sans écouteur.
    - `curl` reçoit une connexion refusée (ou un timeout si le datapath/iptables rejette selon le cas).
    - Vérifier l'écoute avec `kubectl exec <pod> -- ss -lntp`.
    - Correctif : `targetPort: 80`.

5. **Panne 3** : la NetworkPolicy `default-deny` isole les Pods :
    - Sans règle ingress, `client` échoue aussi.
    - La règle autorisant `namespaceSelector` `tp2` + port TCP 80 rétablit le trafic local du namespace.
    - Un Pod d'un autre namespace échoue tant qu'aucune règle ne l'autorise.
    - Vérifier que le DNS n'est pas oublié (Egress 53).

6. `dnsPolicy: None` avec un `nameserver` invalide → `dig`/`getent` échouent :
    - Avec un nameserver correct dans `dnsConfig`, la résolution fonctionne.
    - Un Service headless retourne les A des Pods prêts
    - En supprimant les Pods, les réponses disparaissent ou changent.
    - Le Service headless n'a pas de ClusterIP.

7. Le Corefile montre les plugins :
    - Les logs CoreDNS peuvent montrer les requêtes et erreurs.
    - Un plugin `loop` détecte les boucles
    - Un `forward` vers un résolveur mort fait échouer les noms externes.


### Partie B

8. Le Gateway n'est effectif que si `gatewayClassName` correspond à une GatewayClass acceptée et si le contrôleur tourne.
    - Conditions attendues : `Accepted: True`, `Programmed: True`, adresse dans `status.addresses`.

9. L'HTTPRoute doit être `Accepted: True` et `ResolvedRefs: True` :
    - Le Service `web` doit exister dans le même namespace (ou être autorisé par `ReferenceGrant`), et le port doit correspondre.
    - La redirection HTTP→HTTPS se fait par un HTTPRoute sur le listener HTTP avec `RequestRedirect scheme: https`.
    - Le listener HTTPS doit avoir une route valide pour le même hostname, sinon boucle ou erreur.

10. Si la route pointe vers un Service inexistant, `ResolvedRefs: False` (`BackendNotFound`).
    - Si `allowedRoutes` ou le namespace l'interdit, `Accepted: False` (`NotAllowedByListeners`).
    - Sans certificat valide, le listener HTTPS est `InvalidCertificateRef` ou le handshake échoue.

11. `kubectl delete ns tp2` et vérification des ressources de test restantes :
    - Le contrôleur Gateway peut rester installé si vous en avez besoin pour d'autres TPs.


## E.3 Corrigé du TP 3 — Egress, BGP et multi-cluster

### Partie A

Une politique Cilium `CiliumEgressGatewayPolicy` sélectionne les Pods `app: payment` et un nœud étiqueté `egress.cilium.io=true`.
- Vérifications : `kubectl get ciliumegressgatewaypolicies`, `cilium status | grep -i egress`, capture/observation de l'IP source depuis un service externe (l'IP doit être celle du nœud egress), et vérification que `batch` sort avec une autre IP.
- En cas d'échec : politique non supportée par le mode Cilium, nœud non étiqueté/inapte, CIDR destination mal ciblé, routage de retour absent.


### Partie B

MetalLB BGP : pool + `BGPAdvertisement` + `BGPPeer` (versions à vérifier).
- Le Service `LoadBalancer` reçoit une IP du pool
- Le routeur doit apprendre le préfixe via la session BGP et le next-hop doit être joignable pour le retour.
- Vérifier `kubectl -n metallb-system logs ds/speaker`, les sessions sur le routeur (`show ip bgp summary`), et la route chez le client.
- Sans route de retour, le Service est injoignable de l'extérieur même si la session est `Established`.


### Partie C

Avec Cilium Cluster Mesh : clusters aux CIDR disjoints, certificats partagés (ou CA commune), `cluster.name`/`cluster.id` uniques, connectivité entre nœuds.
- `cilium clustermesh status` doit montrer les clusters connectés.
- Un Service annoté `service.cilium.io/global: "true"` est résolu/joint depuis l'autre cluster
- L'affinité (`service.cilium.io/affinity: local`) privilégie le cluster local.
- En cas de panne, vérifier les tunnels, l'état des agents et les EndpointSlices distants.
- Avec MCS/Submariner : `ServiceExport`/`ServiceImport`, DNS `clusterset.local`, pods `submariner-gateway`/`route-agent`/`lighthouse` en bonne santé.


## E.4 Corrigé du TP 4 — Zéro confiance, TLS et identité

### Partie A

Un `default-deny` Ingress/Egress dans `app` isole tous les Pods.
- Le DNS casse jusqu'à l'ajout d'une règle Egress vers `kube-system` (UDP et TCP 53).
- L'Ingress vers `web` est autorisé depuis `front` sur le port du conteneur
- `data` échoue.
- L'Egress de `db` est limité vers `web` et le DNS
- Le reste échoue.
- Les politiques s'additionnent : retirer une règle ou ajouter une nouvelle politique ne « remplace » pas les précédentes.
- `ipBlock` autorise une plage d'IP externes, pas des labels Kubernetes
- Le trafic des Pods vers un nœud peut être traduit par NAT selon le CNI, ce qui complique l'usage d'`ipBlock` pour du Pod-à-Pod inter-nœuds.


### Partie B

Le certificat auto-signé doit contenir `subjectAltName=DNS:web.example.com` et être placé dans un Secret TLS du namespace du Gateway.
- `curl --resolve web.example.com:443:<ip> https://web.example.com` avec `-k` (ou `--cacert`) vérifie le handshake.
- `openssl s_client` montre la chaîne, les dates et les SAN.
- Sans le SAN ou avec un certificat expiré, le client échoue.
- La redirection HTTP→HTTPS : le listener HTTP a une route avec filtre `RequestRedirect` et le listener HTTPS a une route vers le backend
- S'il n'y a qu'une route de redirection ou si elle matche aussi le listener HTTPS, boucle ou échec.
- Vérifiez les conditions et les logs du contrôleur.


### Partie C

Avec un maillage : `PeerAuthentication` en `STRICT` impose mTLS
- `AuthorizationPolicy` en `ALLOW` limite aux principaux `cluster.local/ns/front/sa/front` et aux méthodes/chemins.
- Un appel avec un autre ServiceAccount reçoit un refus (403 ou connexion fermée selon le cas) et les logs du proxy montrent l'identité refusée.
- Vérifiez que le sidecar/ztunnel est injecté et que le port est capturé.
- Sans maillage, SPIRE : les sélecteurs `k8s:ns`, `k8s:sa`, labels attestent le Pod
- L'application lit la Workload API montée.
- Un certificat d'un autre trust domain échoue à la vérification.


## E.5 Corrigé du TP 5 — Incidents et postmortem

- **Panne DNS** : `dig` vers le Service DNS et vers l'IP du Service DNS, `/etc/resolv.conf`, logs CoreDNS, capture UDP/TCP 53. La politique bloquant 53 est visible dans les logs de refus (CNI) et le correctif est d'autoriser UDP et TCP 53 vers `kube-system`.
- **Panne Service** : EndpointSlices vides, `kube_endpoint_address_available == 0`, selector incorrect. Preuve : `kubectl get pod -l app=web` ne retourne rien ; correctif : restaurer le selector.
- **Panne TLS/Gateway** : conditions `InvalidCertificateRef`, logs du contrôleur, `openssl s_client` (certificat expiré/mauvais SAN). Correctif : renouveler/corriger le Secret et vérifier `Programmed`/`Accepted`.
- **Alerte** : endpoints nuls depuis 5 min ; taux de SERVFAIL > 1 % pendant 10 min. Un seuil trop bas alerte sur des incidents transitoires ; trop haut ou trop long-rate les pannes réelles.
- **Test synthétique** : CronJob ou blackbox exporter qui résout le nom, se connecte en HTTPS, vérifie le code et le contenu, et expose une métrique. Il détecte une panne avant les utilisateurs et ne dépend pas du trafic réel.

## E.6 Corrigé de l'examen blanc

### Partie 1 — Questions

1. Le ClusterIP est une adresse virtuelle sans interface :
    - Les paquets sont interceptés sur le nœud (iptables/nftables/eBPF) et DNATés vers une IP:port de Pod prête sélectionnée par EndpointSlice, puis routés par le CNI.
    - Le retour passe par conntrack.

2. Le Pod est isolé en Ingress : tout trafic entrant est refusé.
    - Les sondes kubelet peuvent parfois être exemptées ou non selon le CNI
    - Vérifiez aussi qu'aucune autre politique n'ajoute d'autorisation.

3. Les Pods StatefulSet ont des noms stables et nécessitent une découverte individuelle :
    - Un Service headless publie les A/AAAA par Pod.
    - DNS : `db-0.db.data.svc.cluster.local`.

4. Egress gateway (Cilium/Calico) ou passerelle L7 avec NAT/SNAT via un nœud/IP fixe, ou NAT infra dédié.
    - Vérifier la politique sélective, le nœud egress healthy, l'IP source observée par le partenaire, la route de retour et les logs/refus.

5. WireGuard de nœud chiffre les paquets entre nœuds et ne fournit pas d'identité applicative ni de chiffrement intra-nœud.
    - MTLS authentifie et chiffre de bout en bout entre charges, mais ne remplace pas l'autorisation ni le chiffrement de tous les flux non instrumentés.
    - Ensemble, ils couvrent mieux : chiffrement + identité + politique.

6. Secret absent/mauvais namespace ou mauvaise clé, certificat expiré, SAN ne correspondant pas au nom, CA non reconnue.
    - Vérifier `kubectl describe gateway`, logs du contrôleur, `openssl s_client`.

7. Avec moins de 5 points, le résolveur essaie chaque suffixe de recherche avant le nom absolu, générant des requêtes NXDOMAIN et de la latence.
    - Le constater avec `dig` (montrer les tentatives), `tcpdump port 53`, ou les logs CoreDNS.

8. `ResolvedRefs: False` : la référence backend/TLS/Service est introuvable ou invalide :
    - `Accepted: False` : la route n'est pas acceptée par le listener/parent (namespace non autorisé, hostname incompatible, parent absent).

9. EndpointSlice : bons ports, adresses prêtes :
    - Politique réseau (client et backend)
    - Règles kube-proxy/eBPF et conntrack
    - Routage/CNI et MTU
    - Le Pod écoute-t-il réellement (`ss -lntp`).

10. Causes : interface/veth non connectée au bon bridge, netns incorrect, bridge down, filtrage local, mauvais pair veth, ou le trafic observé n'est pas celui du Pod (IP source/destination).
    - Confirmer avec `ip -d link`, `iflink`, `bridge link`, compteurs de l'interface, capture dans le namespace par `nsenter`.


### Partie 2 — Exercices

#### Exercice 1

```yaml
apiVersion: v1
kind: Service
metadata:
  name: api
  namespace: ex1
spec:
  selector:
    app: api
  ports:
  - name: http
    port: 80
    targetPort: 80
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny
  namespace: ex1
spec:
  podSelector: {}
  policyTypes: [Ingress, Egress]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: api
  namespace: ex1
spec:
  podSelector:
    matchLabels:
      app: api
  policyTypes: [Ingress, Egress]
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: front
      podSelector:
        matchLabels:
          role: client
    ports:
    - protocol: TCP
      port: 80
  egress:
  - to:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: kube-system
    ports:
    - { protocol: UDP, port: 53 }
    - { protocol: TCP, port: 53 }
```

Preuves : `kubectl -n front exec <client> -- curl http://api.ex1.svc.cluster.local` OK
- Un Pod `role=other` dans `front` échoue
- Un Pod `ex1` non marqué échoue
- `dig` depuis `api` vers `kubernetes.default` ou un nom externe fonctionne (UDP).
- La politique `api` s'ajoute au `default-deny`, elle ne le remplace pas.
- Attention : si le client DNS de `api` est CoreDNS, l'Egress vers `kube-system` doit être autorisé
- Vérifiez aussi que les Pods `api` n'ont pas besoin d'autres sorties.


#### Exercice 2

Diagnostic DNS :

```bash
kubectl -n ex2 exec <client> -- cat /etc/resolv.conf
kubectl -n ex2 exec <client> -- dig +search web.ex2.svc.cluster.local
kubectl -n ex2 exec <client> -- dig @<clusterip-kube-dns> web.ex2.svc.cluster.local
kubectl -n ex2 get svc,endpointslice web
kubectl -n kube-system get pods -l k8s-app=kube-dns
kubectl -n kube-system logs deploy/coredns --tail=50
kubectl -n kube-system get cm coredns -o yaml | grep -A25 Corefile
```

On vérifie dans l'ordre :
- DNS configuré côté client
- Nom résolu avec le search path
- EndpointSlices prêtes
- CoreDNS prêt et répondant
- Logs et Corefile
- Politique réseau autorisant le port 53 et les flux vers CoreDNS

À ne pas confondre :
- Un nom de Service inexistant donne NXDOMAIN.
- Un Service sans endpoints peut donner NXDOMAIN ou une IP sans réponse selon la configuration (`publishNotReadyAddresses`).


TLS HTTPS :
- Générer une clé et un certificat avec `openssl req -x509 -newkey rsa:2048 -nodes -days 30 -keyout tls.key -out tls.crt -subj '/CN=app.ex2.example' -addext 'subjectAltName=DNS:app.ex2.example'`.
- Créer le Secret avec `kubectl -n ex2 create secret tls app-tls --cert=tls.crt --key=tls.key`.
- Créer le `Gateway` HTTPS avec le certificat `app-tls` et un `HTTPRoute` pour `app.ex2.example` vers le Service `web:80`.
- Tester avec `curl -vk --resolve app.ex2.example:443:<ip> https://app.ex2.example/` et `openssl s_client`.
- Ajouter un listener HTTP ou un `HTTPRoute` de redirection avec `RequestRedirect`.
- Vérifier que le listener HTTPS a une route correspondante et que les `allowedRoutes` et hostnames correspondent, sinon boucle ou 404.


#### Exercice 3

1. Politique Cilium egress (voir TP3) ou politique du CNI installé.
    - Preuves : IP source observée via un echo externe = IP du nœud egress
    - `cilium bpf egress list`/logs montrent l'entrée
    - Un Pod non sélectionné sort par une autre IP.
    - Vérifier la route de retour et le nœud éligible.

2. Requêtes :
    - Latence DNS p99 : `histogram_quantile(0.99, sum(rate(coredns_dns_request_duration_seconds_bucket[5m])) by (le))`
    - Taux non NOERROR : `sum(rate(coredns_dns_responses_total{rcode!="NOERROR"}[5m])) / clamp_min(sum(rate(coredns_dns_requests_total[5m])),1)`
    - Endpoints nuls : `kube_endpoint_address_available{namespace!~"kube-system"} == 0`
    - Fenêtres de 5 à 10 min pour lisser le scrape
    - Seuils à ajuster sur la baseline, alerte sur une durée (`for`) pour éviter les faux positifs.


### Partie 3 — Cas d'incident

#### Cas A — « Le Service répond une fois sur deux »

Hypothèses probables :

1. **Politique réseau** sélective sur certains Pods ou certains nœuds (politique appliquée à un sous-ensemble, ou flux de retour bloqué).
    - Vérifier les politiques dans le namespace serveur et client, les labels des Pods, et tester depuis un Pod client vers chaque IP de Pod.
    - Correctif : corriger la politique ou les labels
    - Preuve : EndpointSlices et `curl` vers toutes les IP.

2. **Problème de datapath / règle kube-proxy** sur un nœud (règle absente, conntrack, table pleine, MTU, asymétrie) alors que la synchronisation « réussit ».
    - Vérifier les règles pour le ClusterIP, `conntrack -S`, `dmesg`, `nstat`, captures sur les nœuds
    - Comparer les nœuds.
    - Correctif : réparer le nœud/la règle, redémarrer kube-proxy/CNI si nécessaire
    - Preuve : tests répétés par nœud.

3. **Backend défaillant** (un ou plusieurs Pods ne répondent pas, port/application, probe) ou **répartition inégale** (certains Pods lents/timeouts).
    - Vérifier `curl` vers chaque IP de Pod, `ss -lntp`, logs applicatifs, `kubectl describe pod` et événements, probes.
    - Correctif : corriger le Pod/Deployment, rollout, preuve : chaque IP répond.


Commandes utiles :
- `kubectl get endpointslice -l ... -o yaml`
- `kubectl get pods -o wide --show-labels`
- `kubectl get networkpolicies -n ... -o yaml`
- `kubectl exec client -- sh -c 'for ip in ...; do curl ...; done'`
- `kubectl -n kube-system logs ds/kube-proxy`
- `sudo iptables-save -t nat | grep <clusterip>`
- `sudo conntrack -S`
- `kubectl top pods`, `kubectl logs`
- `sudo tcpdump` sur les nœuds

Un test par IP de backend et par nœud localise rapidement la couche.


#### Cas B — « LLM lent à démarrer, rapide ensuite »

Causes côté proxy/équilibrage :
- Buffering de réponse : le proxy attend des données avant de renvoyer.
- Mauvais algorithme d'équilibrage : round-robin vers un backend saturé.
- File d'attente ou limite de concurrence.
- Timeouts et retries qui retardent le premier octet.
- Keepalive, connexions froides ou DNS lent.
- Routage vers un backend distant ou froid (cache vide).

Côté backend :
- Chargement du modèle et warmup.
- Cache de préfixe/KV non réutilisé.
- GPU saturé ou file d'attente interne.
- Taille du prompt.


Observations décisives :
- Comparer le TTFB avec et sans proxy, en appelant directement le Service ou le Pod.
- Regarder si les chunks arrivent immédiatement (stream) ou seulement à la fin (buffering).
- Consulter les métriques de latence de queue et de concurrence par backend.
- Comparer les traces : span Gateway contre span backend.
- Lire les logs du proxy : temps d'attente et taille de buffer.
- Utiliser `curl -N` et `time_starttransfer`.
- Un TTFB élevé avec span backend court = proxy/file/réseau
- TTFB élevé avec span backend long = backend/file.


Changements : désactiver le buffering et augmenter les timeouts de lecture/écriture
- Adopter un équilibrage sensible à la charge/least-request et une affinité ou un routage conscient du cache
- Augmenter les réplicas/limites selon le goulot.
- Test A/B : même prompt, même backend, 20 à 50 requêtes, mesurer TTFB p50/p95 et débit de tokens avant/après, en contrôlant la charge.
