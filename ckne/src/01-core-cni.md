# Module 1 : Cœur réseau, CNI et IPAM

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Le premier module installe le socle : un Pod est un processus isolé dans un namespace réseau Linux, relié aux autres par des interfaces virtuelles et des routes, puis branché par un plugin CNI. Comprendre ce chemin évite de chercher un « bug Kubernetes » là où il n'y a qu'une route absente, une MTU trop grande ou un pool d'adresses épuisé.

## 2. L'intuition

> **À retenir** : Le réseau Kubernetes est d'abord du Linux : namespaces, paires veth, bridges, routes, conntrack et MTU sont les vraies preuves. Le CNI est un contrat appelé par le kubelet, pas un routeur magique. Trois plans d'adresses ne doivent jamais se chevaucher : Pod CIDR, Service CIDR et réseau des nœuds. Un Pod bloqué avant d'être `Running` accuse souvent l'IPAM ou la sandbox, pas l'application. Enfin, un diagnostic se mène dans l'ordre : objet, adresses, routes, datapath, politique, puis capture.

## 3. La construction mentale

![Carte du chapitre : Module 1 : Cœur réseau, CNI et IPAM](assets/parcours/01-core-cni.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **Le modèle réseau et les trois plans d'adresses**
- **Namespaces, veth, bridge et routage**
- **CNI, configuration et IPAM**
- **Multus et Pods multi-interfaces**
- **Diagnostiquer paquet par paquet**

## 4. Le mécanisme réel

### Le modèle réseau et les trois plans d'adresses

Kubernetes promet quatre choses aux Pods : une **adresse IP unique dans le cluster**, la capacité de joindre tout autre Pod **sans NAT**, la possibilité pour les nœuds et les Pods de communiquer, et une adresse source identique pour un flux vu de l'extérieur et pour son propre trafic entrant. Pour tenir cette promesse, le cluster sépare trois espaces d'adressage qu'il ne faut jamais faire se chevaucher.

| Plan | À quoi il sert | Exemple courant | Qui l'attribue |
|---|---|---|---|
| **Pod CIDR** | Adresse de chaque Pod | `10.244.0.0/16` | Contrôleur ou CNI selon le mode d'IPAM |
| **Service CIDR** | Adresse virtuelle des Services ClusterIP | `10.96.0.0/12` | kube-apiserver au démarrage |
| **Node CIDR** | Adresse des machines hébergeant les nœuds | `192.168.50.0/24` | Réseau ou cloud sous-jacent |

Un chevauchement entre ces plages, ou avec le réseau d'entreprise, un VPC ou la plage de métadonnées cloud `169.254.169.254`, produit des routes ambiguës : un paquet censé joindre un service part vers un Pod, ou l'inverse. Le diagnostic devient alors trompeur, car chaque couche semble fonctionner isolément.

Le Pod CIDR est découpé en blocs attribués aux nœuds. Avec un bloc `/24` par nœud dans un `/16`, on obtient 256 blocs et au plus 254 adresses utilisables par nœud après retrait de l'adresse réseau et du broadcast. En mode overlay, les Pods d'un même nœud se parlent via un bridge local, tandis que le trafic inter-nœuds est encapsulé dans VXLAN, Geneve, IPIP ou WireGuard. En routage natif, les préfixes des blocs sont annoncés au réseau par des routes statiques ou par BGP, sans tunnel. Un **overlay** économise la configuration réseau mais ajoute un en-tête, consomme du CPU et réduit la MTU utile ; le routage natif expose les préfixes Pods au réseau et demande que le retour soit correctement routé.

L'expression « sans NAT » mérite un exemple chiffré. Un Pod client `10.244.1.5` sur le nœud A envoie un paquet à un Pod serveur `10.244.2.7` sur le nœud B. Le client route vers sa passerelle locale, en général `10.244.1.1`, le paquet traverse la paire veth et arrive sur le bridge ou l'interface de l'hôte. La table de routage du nœud A reconnaît le bloc `10.244.2.0/24` et l'envoie vers le tunnel ou le next-hop L3 du nœud B. Là, le paquet est dé-encapsulé et livré au bon veth. L'adresse source reste `10.244.1.5` de bout en bout : c'est ce qui permet aux politiques réseau de raisonner sur des adresses de Pods stables. Les exceptions à cette règle concernent surtout le trafic externe via NodePort ou LoadBalancer, et les passerelles de sortie qui pratiquent un SNAT volontaire.

Le cycle de vie d'une adresse de Pod suit la création de la **sandbox**. Le scheduler place le Pod sur un nœud, le kubelet crée un namespace réseau avec l'interface `lo`, puis appelle le plugin CNI avec la commande `ADD`. Le plugin crée les interfaces, attribue l'adresse, installe les routes et les règles, et renvoie l'IP, le masque, la passerelle et les routes. Le kubelet démarre ensuite les conteneurs. À la suppression, `DEL` nettoie l'interface et l'IPAM récupère l'adresse. Un échec à ce stade laisse le Pod en `ContainerCreating` avec un événement comme `FailedCreatePodSandBox` : ce n'est pas un problème d'application, mais de branchement réseau.

### Namespaces, veth, bridge et routage

Un **namespace réseau** est un compartiment Linux isolant les interfaces, les routes, les règles de routage, les sockets et les compteurs de connexions. Deux Pods sur le même nœud ne partagent donc ni table de routage ni cache ARP. Sur le nœud, on entre dans ce compartiment avec `nsenter -t <pid> -n`, où `<pid>` est celui du processus `pause` qui tient la sandbox, repéré par `crictl pods` et `crictl inspectp`.

Une paire **veth** (virtual Ethernet) est un câble virtuel à deux extrémités : l'une s'appelle `eth0` dans le Pod, l'autre porte un nom comme `veth*`, `cali*` ou `lxc*` sur l'hôte. Un **bridge** (`cni0`, `docker0`, `br-*`) est un commutateur logiciel de couche 2 qui relie les extrémités des Pods d'un même nœud. Attention à l'analogie : le câble veth relie l'appartement au couloir, le bridge est le commutateur d'étage, mais ce n'est pas un routeur. Pour qu'un Pod sorte de son sous-réseau, il faut une route par défaut vers l'IP du bridge, une adresse sur ce bridge côté hôte, et `net.ipv4.ip_forward=1`. Le bridge apprend les adresses MAC et dirige les trames ; c'est le noyau de l'hôte qui prend la décision IP et envoie vers le tunnel ou l'interface physique.

Pour lire un chemin, utilisez `ip route get <destination>`. La commande indique l'interface de sortie, la passerelle et l'adresse source choisies. Un résultat inattendu doit faire examiner `ip rule show` et les tables secondaires, car des règles de routage ou une VRF peuvent modifier le trajet. Vérifiez aussi `rp_filter` : en mode strict, un paquet dont l'adresse source n'est pas cohérente avec l'interface d'arrivée est rejeté silencieusement, ce qui provoque des pannes asymétriques difficiles à voir. Enfin, une route de retour doit exister : annoncer un préfixe de Pods sans que le réseau sache revenir vers le nœud source ne produit aucun flux utile.

Les règles de filtrage et de traduction peuvent être en `iptables` classique, `iptables-nft`, `nftables`, IPVS ou eBPF. Ne présumez jamais le mode : lisez la ConfigMap `kube-proxy`, les arguments du DaemonSet ou l'état du CNI. **conntrack** (connection tracking) est la table du noyau qui suit les connexions et mémorise les traductions. Quand un DNAT transforme une ClusterIP en IP de Pod, conntrack garde la correspondance pour réécrire les paquets de retour. C'est aussi pour cela que supprimer une règle ne coupe pas toujours une connexion établie : le flux reste suivi jusqu'à expiration. `conntrack -L` montre les tuples, `conntrack -S` les échecs d'insertion, et vider la table avec `-F` coupe tous les flux du nœud.

La **MTU** (Maximum Transmission Unit) est la taille maximale d'un paquet sur un lien. Chaque encapsulation réduit la taille utile : VXLAN et Geneve ajoutent environ 50 octets, IPIP environ 20, WireGuard 60 à 80 selon l'adressage externe. Avec une MTU physique de 1500, un tunnel VXLAN laisse environ 1450 octets utiles ; WireGuard descend souvent autour de 1420. Le piège est vicieux : les petits paquets comme DNS ou ICMP passent, mais les réponses volumineuses et les handshakes TLS échouent. Le test `ping -M do -s 1472` vérifie une MTU de 1500 (1472 + 20 octets IP + 8 octets ICMP), et `ping -M do -s 1432` teste environ 1450. Dans le doute, comparez la MTU du Pod, de l'interface de l'hôte, du bridge et du tunnel.

### CNI, configuration et IPAM

**CNI** (Container Network Interface) n'est pas un produit mais une spécification d'exécutables. Le kubelet appelle un binaire avec des variables d'environnement et un document JSON sur l'entrée standard, puis lit un JSON de sortie. Quatre commandes structurent le contrat : `ADD` attache l'interface et configure le réseau, `DEL` détache et libère les ressources en devant rester idempotente, `CHECK` vérifie l'état attendu, et `VERSION` déclare la version de spécification supportée. Les variables importantes sont `CNI_COMMAND`, `CNI_CONTAINERID`, `CNI_NETNS`, `CNI_IFNAME` (souvent `eth0`), `CNI_PATH` et `CNI_ARGS` qui porte notamment le namespace et le nom du Pod.

La configuration par défaut se lit dans `/etc/cni/net.d/` et les binaires vivent généralement dans `/opt/cni/bin/`. Le premier fichier `.conflist` par ordre lexicographique est celui que le kubelet charge. Un `conflist` décrit une **chaîne de plugins** : le premier pose l'interface et l'IP, les suivants ajoutent des capacités comme `portmap` pour les ports d'hôte, `tuning` pour la MTU ou les sysctls, ou un plugin de sécurité. Un piège fréquent est d'éditer ce fichier à la main sur un seul nœud : un cluster géré par DaemonSet ou Helm le réécrit au redémarrage. Modifiez la source et vérifiez le résultat sur chaque nœud.

Le mode `bridge` avec IPAM `host-local` est pédagogique : il crée `cni0`, branche le veth, attribue une adresse depuis une plage locale et installe une route par défaut. En production, les CNI courants ont des profils différents. **Calico** fait du routage L3 avec BGP ou de l'encapsulation IPIP/VXLAN, des IPPools et des politiques riches. **Cilium** s'appuie sur eBPF pour le datapath, le load-balancing et l'observabilité, avec des politiques L7 et un maillage multi-cluster. **Flannel** reste simple, souvent en VXLAN, mais sans NetworkPolicy native complète. **Antrea** utilise Open vSwitch ou eBPF. Le choix entre overlay et routage natif est un compromis d'exploitation : l'overlay est portable, le routage natif est plus direct mais dépend de l'infrastructure.

**IPAM** (IP Address Management) attribue, réserve et libère les adresses. Trois familles existent : l'IPAM local au nœud, où chaque nœud possède un bloc fixe ; l'IPAM distribué à blocs, où les nœuds prennent dynamiquement des blocs dans un pool commun (Calico, Cilium) ; et l'IPAM cloud, où les adresses sont attachées aux interfaces du fournisseur. L'IPAM local explique une panne contre-intuitive : un nœud sature son bloc alors que le cluster a encore de la place, car il ne peut pas emprunter le bloc d'un autre. Le symptôme est un Pod bloqué en `ContainerCreating` avec un message d'épuisement, pas une erreur de routage.

Pour dimensionner, prenez un Pod CIDR `10.244.0.0/16` : il offre 65 536 adresses. Des blocs `/24` donnent 256 nœuds et 254 Pods utilisables par nœud ; des blocs `/26` donnent 1 024 nœuds mais seulement 62 Pods par nœud ; des blocs `/22` tombent à 64 nœuds pour environ 1 022 Pods par nœud. Le nombre réel de Pods dépend aussi de `--max-pods` de kubelet et de la mémoire. Calico utilise souvent un `blockSize` de `/26` par défaut, Cilium un masque `/24` par nœud dans son mode `cluster-pool`. En **dual-stack**, le Pod reçoit une IPv4 et une IPv6 : les plages apiserver, contrôleur, kubelet et CNI doivent toutes être activées, et les politiques comme les ACL doivent autoriser les deux familles. Agrandir un Pod CIDR ou changer le Service CIDR n'est pas anodin : cela impose de vérifier les chevauchements et de reconfigurer les composants.

### Multus et Pods multi-interfaces

**Multus** est un méta-plugin CNI qui ajoute des interfaces secondaires à un Pod. Il lit des objets `NetworkAttachmentDefinition` (**NAD**), une CRD qui décrit un réseau supplémentaire, puis appelle un ou plusieurs plugins pour créer `net1`, `net2`, etc. `eth0` reste l'interface par défaut. Pour l'activer, Multus s'installe comme DaemonSet et dépose un fichier `00-multus.conf` en tête de `/etc/cni/net.d/` ; s'il n'est pas le premier fichier chargé, les annotations sont ignorées.

Un cas d'usage typique est un Pod qui a un plan de gestion sur `eth0` et un plan de données sur un VLAN dédié. La NAD peut utiliser `macvlan`, `ipvlan`, `sriov` ou un autre plugin, avec un IPAM comme `whereabouts` pour éviter les doublons entre nœuds. Le Pod déclare ses réseaux dans l'annotation `k8s.v1.cni.cncf.io/networks`. La route par défaut reste généralement sur `eth0` ; pour sortir par `net1`, il faut ajouter une route ou une politique de routage, et un Pod multi-interface ne devient pas routeur sans `ip_forward` et routes de retour.

Les pannes sont souvent lisibles dans les événements : une NAD absente ou dans un autre namespace laisse le Pod en `ContainerCreating` avec `failed to find network attachment definition`. Un plugin `macvlan` sans interface parente valide échoue au moment de l'`ADD`. Vérifiez le réseau réellement attaché avec l'annotation `network-status`, puis `ip -br addr` et `ip route` dans le Pod.

### Diagnostiquer paquet par paquet

Face à un Pod injoignable, procédez du moins intrusif au plus intrusif : état de l'objet et événements, réseau du Pod, DNS, adressage et route, datapath local, datapath inter-nœuds, politique, puis Service. `kubectl get pod -o wide` donne l'IP et le nœud ; `describe` et `get events` révèlent les échecs de sandbox ou de CNI ; `nsenter` ou `kubectl exec` montrent ce que voit réellement le Pod. Ne modifiez rien avant d'avoir cette photographie, sinon vous masquez l'état initial.

Une comparaison simple localise le fautif : si un Pod du même nœud communique et qu'un Pod d'un autre nœud échoue, le suspect est le tunnel, la route inter-nœuds ou la MTU. Si aucun ne communique, regardez le Pod, sa politique ou le CNI local. Si le nom DNS échoue mais que l'IP fonctionne, le problème est DNS. Si le Pod répond mais pas le Service, regardez les EndpointSlices, le port et les règles du datapath.

La capture ciblée est la preuve ultime : `tcpdump` sur l'interface veth côté hôte, dans le namespace du Pod, ou sur l'interface de tunnel. Un paquet visible sur le veth mais absent dans le Pod indique un filtrage ou une interface locale ; visible chez le client mais pas chez le serveur, il pointe l'encapsulation, la route, la MTU ou une règle intermédiaire. Sur un tunnel, précisez l'interface, car une capture sur `any` montre à la fois le paquet externe et le paquet interne. Un `ICMP echo request` sans réponse peut venir du retour manquant ; un ARP répété sans réponse pointe un problème L2 local ; un `SYN` sans `SYN-ACK` peut venir d'un filtrage, d'une route de retour ou d'une MTU qui laisse passer les petits paquets mais pas TLS.

| Symptôme | Première vérification | Cause fréquente |
|---|---|---|
| Pod bloqué en `ContainerCreating` | Événements, logs CNI | IPAM épuisé, binaire CNI absent, NAD invalide |
| Pod sans IP | `get pod -o wide`, événements | CNI non configuré, sandbox en échec |
| Ping même nœud KO | `ip addr`, bridge, `ip route` | `ip_forward` à 0, bridge down, pare-feu hôte |
| Ping autre nœud KO | Routes, tunnel, MTU, capture | Route manquante, mauvais CIDR, tunnel down |
| Gros paquets bloqués | `ping -M do`, MTU | Encapsulation sous-estimée |
| DNS KO seulement | `/etc/resolv.conf`, CoreDNS, port 53 | Politique bloquant 53, `ndots`, cache |
| Service KO, Pods OK | EndpointSlice, datapath, conntrack | Mauvais selector, port cible, règles |
| Trafic asymétrique | Captures des deux côtés, conntrack | Retour par un autre chemin, NAT, `rp_filter` |

## 5. L'application

**Objectifs du chapitre**

- observer de bout en bout le réseau d'un Pod et créer un Pod à deux interfaces.

**Mise en pratique guidée**

- **1.8 TP 1 : Rayons X d'un Pod, CNI, Multus et capture** — observer de bout en bout le réseau d'un Pod et créer un Pod à deux interfaces.
  - Étapes : Partie A : Observer · Partie B : Multus · Critères de réussite

## 6. La vérification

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
7. 400 nœuds × 40 Pods = 16 000 Pods : un /18 ne suffit pas dès qu'on aligne les blocs par nœud. Avec un /24 par nœud (256 adresses), il faut 400 blocs /24 : un /16 n'en contient que 256, donc prévoir au moins un /15 (512 blocs /24) ou, avec marge, un /14 (1 024 blocs /24). Avec un /26 par nœud (64 adresses, suffisant pour 40 Pods), il faut 400 blocs /26 : un /17 en contient 512, alors qu'un /18 n'en contient que 256. Choisir un Pod CIDR plus grand que /18 (par exemple /14 en /24 par nœud, ou /17 en /26 par nœud), vérifier le chevauchement et la compatibilité CNI.
</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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

### Ce que « sans NAT » veut dire concrètement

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

Lecture du schéma en quatre contrôles : (1) **Pod**, `ip route` montre-t-il la bonne passerelle et `ip neigh` la bonne MAC ? (2) **Nœud source**, `ip route get <PodB>` sort-il par le bon tunnel ou next-hop, avec l'encapsulation attendue ? (3) **Nœud destination** : le dé-encapsulation est-elle visible et le paquet livré au bon veth ? (4) **Retour**, la route de `PodB` vers `PodA` emprunte-t-elle le même chemin (symétrie) et conntrack est-il cohérent ? C'est exactement l'ordre des captures de la section 1.7.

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
- `ss -lntup` vérifie que l'application écoute réellement sur le port attendu, et sur quelle adresse (`0.0.0.0` vs `127.0.0.1`, un piège classique où le Pod répond à lui-même mais pas aux autres).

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
1. `cniVersion` : contrat de version entre kubelet et plugins. Un plugin trop ancien ou incompatible échoue au chargement, vérifiez-le dans les logs kubelet.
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
sudo jq '.plugins[0] + {cniVersion: .cniVersion, name: .name}' \
  /etc/cni/net.d/10-lab.conflist > /tmp/bridge-only.conflist
sudo CNI_COMMAND=ADD CNI_CONTAINERID=demo1 CNI_NETNS=/var/run/netns/demo \
  CNI_IFNAME=eth0 CNI_PATH=/opt/cni/bin \
  /opt/cni/bin/bridge < /tmp/bridge-only.conflist
sudo ip netns del demo
rm -f /tmp/bridge-only.conflist
```

**Lecture pas à pas de ce test manuel** : `ip netns add demo` crée un namespace vide ; `CNI_NETNS=/var/run/netns/demo` est le chemin que le plugin ouvrira pour y placer `eth0` ; `CNI_COMMAND=ADD` est le contrat (pas une option) ; le JSON arrive sur stdin. La sortie JSON du plugin contient `ips[0].address` et `interfaces`. **Erreur fréquente** : passer tout le `conflist` à `bridge` seul échoue si le fichier contient `portmap` en second, car le binaire `bridge` ne chaîne pas les plugins ; l'exemple extrait donc `.plugins[0]` avec `jq` en réinjectant `cniVersion` et `name`. Pour tester la chaîne complète, il faut un vrai runtime CNI. **Comment vérifier** : `sudo ip netns exec demo ip -br addr` puis `ip netns delete demo` ; un échec doit être lu avec le code retour du binaire et les logs du runtime.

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

## 1.8 TP 1 : Rayons X d'un Pod, CNI, Multus et capture

**Objectif** : observer de bout en bout le réseau d'un Pod et créer un Pod à deux interfaces.
**Durée** : 50 à 70 minutes. **Cluster** : kind ou k3s à 2 nœuds avec Calico ou Cilium (adaptez les noms d'interface). Ne réalisez la partie Multus que sur un cluster de lab.

### Partie A : Observer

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

### Partie B : Multus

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
7. 400 nœuds × 40 Pods = 16 000 Pods : un /18 ne suffit pas dès qu'on aligne les blocs par nœud. Avec un /24 par nœud (256 adresses), il faut 400 blocs /24 : un /16 n'en contient que 256, donc prévoir au moins un /15 (512 blocs /24) ou, avec marge, un /14 (1 024 blocs /24). Avec un /26 par nœud (64 adresses, suffisant pour 40 Pods), il faut 400 blocs /26 : un /17 en contient 512, alors qu'un /18 n'en contient que 256. Choisir un Pod CIDR plus grand que /18 (par exemple /14 en /24 par nœud, ou /17 en /26 par nœud), vérifier le chevauchement et la compatibilité CNI.
</details>
<!-- DETAIL:FIN -->
