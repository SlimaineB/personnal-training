# Version condensée — Kubernetes Networking (préparation CKNE)

Ce document propose un **parcours essentiel de 2 à 4 heures** pour réviser le réseau Kubernetes avant l'examen CKNE, un entretien ou un incident. Chaque chapitre condense un module du cours complet, conserve les idées, les gestes et les pièges les plus utiles, et renvoie aux sections détaillées pour approfondir.

## 1. Cœur réseau, CNI et IPAM

Le premier module installe le socle : un Pod est un processus isolé dans un namespace réseau Linux, relié aux autres par des interfaces virtuelles et des routes, puis branché par un plugin CNI. Comprendre ce chemin évite de chercher un « bug Kubernetes » là où il n'y a qu'une route absente, une MTU trop grande ou un pool d'adresses épuisé.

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

[Approfondir : le modèle réseau et les plans d'adressage →](cours-complet.html#11-le-modele-reseau-de-kubernetes)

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

[Approfondir : la spécification CNI →](cours-complet.html#13-la-specification-cni) · [Approfondir : IPAM et découpage du Pod CIDR →](cours-complet.html#15-ipam-et-decoupage-du-pod-cidr)

### Multus et Pods multi-interfaces

**Multus** est un méta-plugin CNI qui ajoute des interfaces secondaires à un Pod. Il lit des objets `NetworkAttachmentDefinition` (**NAD**), une CRD qui décrit un réseau supplémentaire, puis appelle un ou plusieurs plugins pour créer `net1`, `net2`, etc. `eth0` reste l'interface par défaut. Pour l'activer, Multus s'installe comme DaemonSet et dépose un fichier `00-multus.conf` en tête de `/etc/cni/net.d/` ; s'il n'est pas le premier fichier chargé, les annotations sont ignorées.

Un cas d'usage typique est un Pod qui a un plan de gestion sur `eth0` et un plan de données sur un VLAN dédié. La NAD peut utiliser `macvlan`, `ipvlan`, `sriov` ou un autre plugin, avec un IPAM comme `whereabouts` pour éviter les doublons entre nœuds. Le Pod déclare ses réseaux dans l'annotation `k8s.v1.cni.cncf.io/networks`. La route par défaut reste généralement sur `eth0` ; pour sortir par `net1`, il faut ajouter une route ou une politique de routage, et un Pod multi-interface ne devient pas routeur sans `ip_forward` et routes de retour.

Les pannes sont souvent lisibles dans les événements : une NAD absente ou dans un autre namespace laisse le Pod en `ContainerCreating` avec `failed to find network attachment definition`. Un plugin `macvlan` sans interface parente valide échoue au moment de l'`ADD`. Vérifiez le réseau réellement attaché avec l'annotation `network-status`, puis `ip -br addr` et `ip route` dans le Pod.

[Approfondir : Pods multi-interfaces avec Multus →](cours-complet.html#16-pods-multi-interfaces-avec-multus)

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

> **À retenir** — Le réseau Kubernetes est d'abord du Linux : namespaces, paires veth, bridges, routes, conntrack et MTU sont les vraies preuves. Le CNI est un contrat appelé par le kubelet, pas un routeur magique. Trois plans d'adresses ne doivent jamais se chevaucher : Pod CIDR, Service CIDR et réseau des nœuds. Un Pod bloqué avant d'être `Running` accuse souvent l'IPAM ou la sandbox, pas l'application. Enfin, un diagnostic se mène dans l'ordre : objet, adresses, routes, datapath, politique, puis capture.

## 2. Services, DNS et Gateway API

Le deuxième module répond à une question quotidienne : comment une application en joint une autre sans connaître l'adresse de ses Pods, et comment l'exposer à l'extérieur sans exposer chaque instance ? Trois briques se répondent : le Service pour l'adressage virtuel interne, CoreDNS pour la résolution des noms, et Gateway API pour l'exposition L4/L7.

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

[Approfondir : Service, une adresse virtuelle →](cours-complet.html#21-service-une-adresse-virtuelle-pas-un-serveur)

### kube-proxy et les datapaths alternatifs

**kube-proxy** est l'agent historique qui programme les règles de load-balancing des Services sur chaque nœud. Cinq modes ou architectures se rencontrent : iptables, nftables, IPVS, eBPF intégré à un CNI comme Cilium, ou absence de kube-proxy au profit du CNI. Le mode se lit dans la ConfigMap `kube-proxy`, les arguments du DaemonSet ou la configuration du CNI. Ne supposez jamais que les chaînes `KUBE-SVC` existent : en eBPF, elles peuvent être absentes ou vides, et les outils de diagnostic sont ceux du CNI.

En mode iptables, le parcours est une cascade de probabilités. Pour N backends, la première règle saute vers le premier `KUBE-SEP` avec une probabilité de `1/N`, la deuxième vers le suivant avec `1/(N-1)`, et la dernière est inconditionnelle. Ce tirage en cascade donne une répartition uniforme sans table de hachage, mais explique pourquoi l'ordre des endpoints change à chaque resynchronisation. La commande `iptables -t nat -L KUBE-SVC-xxxx -n -v` affiche les compteurs de paquets par branche. Si un compteur reste à zéro alors que le Service reçoit du trafic, soit le client n'atteint pas ce nœud, soit le datapath est ailleurs, soit la règle vient d'être recréée et les compteurs ont été remis à zéro.

En mode **IPVS** (IP Virtual Server), une table de virtual servers vit dans le noyau et propose des algorithmes comme round-robin, least-connection ou source-hash. `ipvsadm -Ln` montre les services virtuels et leurs destinations, mais conntrack reste nécessaire pour suivre les flux. En mode **eBPF**, le load-balancing est programmé dans des maps du noyau, ce qui apporte des performances et de l'observabilité, mais impose de changer d'outils : `cilium service list` remplace souvent la lecture des chaînes iptables. Avec certains modes comme **DSR** (Direct Server Return), la réponse repart directement du backend sans repasser par le nœud d'entrée. Une capture naïve sur le nœud d'entrée semble alors asymétrique : vérifiez le mode avant de conclure à une panne.

Le point commun de tous les modes est que les règles sont **par nœud**. Un Service n'est donc pas un point de passage unique, ce qui évite le point de singulier de défaillance mais rend le diagnostic local et dépendant du datapath. Deux nœuds peuvent diverger temporairement pendant une mise à jour d'EndpointSlice. Enfin, n'oubliez pas que kube-proxy recalcule ses règles à chaque changement : sur un cluster à milliers de Services, ce recalcul coûte du CPU et crée une fenêtre où les règles ne sont pas encore à jour.

[Approfondir : kube-proxy et les datapaths alternatifs →](cours-complet.html#22-kube-proxy-et-les-datapaths-alternatifs)

### DNS et CoreDNS

**CoreDNS** est le serveur DNS du cluster. Il tourne comme Deployment dans `kube-system` et est exposé par le Service `kube-dns`, dont la ClusterIP est souvent `10.96.0.10`. Le kubelet injecte dans chaque Pod un fichier `/etc/resolv.conf` du type suivant : `nameserver 10.96.0.10`, des suffixes `search demo.svc.cluster.local svc.cluster.local cluster.local`, et l'option `ndots:5`.

`ndots` est le nombre de points à partir duquel un nom est considéré comme absolu. Avec `ndots:5`, un nom court comme `web` est essayé successivement avec chaque suffixe de recherche avant d'être tenté en absolu. Un nom externe comme `api.exemple.com`, qui contient trois points, est lui aussi préfixé par tous les suffixes du cluster avant d'être envoyé à l'amont. Résultat : des `NXDOMAIN` normaux, des requêtes multipliées et une latence accrue à cache froid. Les parades sont de terminer un FQDN par un point, de réduire `ndots` via `dnsConfig` pour les Pods concernés, ou d'utiliser `stubDomains` et un `forward` ciblé. Attention : baisser `ndots` globalement change aussi la résolution des noms internes courts, qui peuvent alors partir en absolu trop tôt.

Un exemple aide à voir le mécanisme. Un Pod du namespace `demo` exécute `curl http://web:8080`. Le résolveur compte zéro point et interroge successivement `web.demo.svc.cluster.local`, `web.svc.cluster.local`, `web.cluster.local`, puis `web.`. Chaque essai est une requête distincte, souvent en UDP. `dig web` montre les interrogations successives, `dig +short web` seulement le résultat. Pour un nom externe, CoreDNS transmet via son plugin `forward` aux résolveurs du nœud : si ceux-ci sont injoignables, le DNS interne fonctionne mais tous les noms externes échouent.

Le **Corefile** décrit le comportement de CoreDNS par une chaîne de plugins. `kubernetes` répond pour les zones du cluster et peut exposer les IP de Pods. `forward` transmet le reste à l'amont. `cache 30` conserve les réponses trente secondes, ce qui réduit la charge mais peut masquer un changement pendant ce délai. `loop` détecte les boucles, `loadbalance` répartit les réponses, et `reload` recharge la configuration sans redémarrer. Un plugin inconnu ou une syntaxe invalide laisse CoreDNS en `CrashLoopBackOff`. Enfin, le Service `kube-dns` doit avoir des EndpointSlices prêts : un Service DNS sans endpoints produit des timeouts, pas des `NXDOMAIN`.

Les enregistrements utiles sont variés : une ClusterIP pour un Service normal, plusieurs adresses pour un Service headless, un nom par Pod pour un StatefulSet, des enregistrements `SRV` pour un port nommé, et éventuellement des `PTR` pour la résolution inverse. Le diagnostic DNS se résume en quatre questions : le Pod a-t-il un `dnsPolicy` et un `resolv.conf` cohérents ? Le Service `kube-dns` a-t-il des endpoints prêts ? CoreDNS répond-il sur son ClusterIP depuis le Pod ? La requête sort-elle bien en UDP ou TCP 53 et la réponse revient-elle ? Une politique Egress qui oublie le port 53, surtout en UDP et TCP, est un classique après un `default-deny`. `dig +time=2 +tries=1` distingue une erreur DNS d'un timeout, et `dig +tcp` discrimine un blocage UDP d'une réponse tronquée.

**NodeLocal DNSCache** déploie un agent DNS par nœud, souvent sur `169.254.20.10`, et configure le kubelet pour que les Pods le joignent. Il réduit les connexions vers CoreDNS et stabilise la latence, mais devient un composant critique : si l'agent tombe et que `clusterDNS` pointe vers lui, les Pods du nœud perdent le DNS. Vérifiez aussi le `dnsPolicy` : `ClusterFirst` est le défaut, `Default` utilise le DNS du nœud, `ClusterFirstWithHostNet` est requis pour les Pods en `hostNetwork`, et `None` impose un `dnsConfig` explicite.

[Approfondir : DNS dans Kubernetes →](cours-complet.html#23-dns-dans-kubernetes)

### Gateway API : exposer du L4 et du L7

La **Gateway API** remplace progressivement Ingress en séparant les responsabilités. Le fournisseur d'infrastructure définit une **GatewayClass** qui désigne le contrôleur (Envoy Gateway, Cilium, NGINX, Traefik, etc.). L'opérateur de cluster crée une **Gateway** qui décrit les listeners, les ports, les protocoles, les certificats TLS et les namespaces autorisés. Le développeur applicatif crée des routes comme **HTTPRoute**, **GRPCRoute**, **TCPRoute**, **UDPRoute** ou **TLSRoute**, qui s'attachent au Gateway et décrivent le routage.

Cette séparation est aussi un contrôle de sécurité : l'infrastructure possède le listener et les certificats, l'application ne possède que sa route. Les objets décrivent une intention ; les conditions de statut disent si le contrôleur les a acceptées et si le datapath est prêt. Pour un Gateway, lisez les listeners, l'adresse puis `Programmed`. Pour une HTTPRoute, vérifiez `Accepted`, `ResolvedRefs` et le parent. Un Gateway peut exister sans adresse ; une route peut être `Accepted` mais avoir `ResolvedRefs: False` si le Service backend est introuvable.

Le couple Gateway/HTTPRoute se lit comme un contrat en plusieurs points. Le `gatewayClassName` doit désigner une GatewayClass existante et acceptée. Les listeners déclarent protocole et port, et `allowedRoutes` restreint les namespaces autorisés à y attacher des routes : sans cette restriction, un autre namespace pourrait détourner le listener. La route utilise `parentRefs` pour désigner son Gateway, éventuellement avec `sectionName` pour cibler un listener précis. `hostnames` filtre sur l'en-tête `Host` ou le SNI : un hôte mal orthographié donne généralement un `404`, pas une erreur d'attachement. `matches` décrit le chemin, les en-têtes ou la méthode, et `backendRefs` désigne le Service cible avec son port.

Un **ReferenceGrant** est nécessaire quand une route d'un namespace veut viser un Service d'un autre namespace. Il se crée dans le namespace cible, celui du Service, et autorise explicitement un `from` précis : groupe, kind et namespace de la route. Un Grant qui autorise `HTTPRoute` depuis `app` ne couvre ni `GRPCRoute`, ni un autre namespace. En cas de refus, `describe httproute` indique souvent `RefNotPermitted` ou `NotAllowedByListeners`, ce qui distingue un problème de Grant d'un problème de listener.

Les filtres permettent la redirection HTTP vers HTTPS, la réécriture d'URL, l'ajout ou la suppression d'en-têtes, et la répartition pondérée entre plusieurs backends pour un canary. Pour gRPC, `GRPCRoute` évite les astuces de chemin. Attention aux redirections : une route HTTP qui redirige tout vers HTTPS alors que le listener HTTPS n'a pas de route correspondante crée une boucle ou une erreur permanente. Le canary par poids ne garantit pas non plus la cohérence de session : un client qui change de backend entre deux requêtes peut voir des caches diverger.

Enfin, distinguez trois familles d'erreurs : un `404` indique généralement qu'aucune route ne correspond à l'hôte ou au chemin ; un `503` indique souvent un listener correct mais aucun backend sain disponible ; une erreur TLS survient avant le routage HTTP, au niveau de la poignée de main. Le TLS du listener et le TLS vers le backend sont deux choses distinctes : terminer TLS au Gateway protège client vers Gateway, mais la connexion Gateway vers Pod peut rester en clair. Pour vérifier le certificat backend, il faut une `BackendTLSPolicy`, détaillée au module 4.

[Approfondir : Gateway API, L4 et L7 →](cours-complet.html#24-gateway-api-exposer-du-l4-et-du-l7)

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

> **À retenir** — Un Service est une adresse virtuelle et un ensemble de règles, jamais un processus. Les EndpointSlices, avec leurs états `ready` et `serving`, sont la source de vérité des backends. Un `ping` sur une ClusterIP ne prouve rien : testez en TCP, par nom puis par IP de Pod. Le DNS souffre souvent de `ndots:5`, d'un `forward` cassé ou d'un Egress qui oublie UDP et TCP 53. Enfin, une Gateway ou une route peut être `Accepted` sans que le trafic passe : lisez `Programmed`, `ResolvedRefs`, les certificats, les SAN et testez avec le bon `Host` et le bon SNI.

## 3. Gestion avancée du trafic

Le troisième module s'intéresse aux flux qui ne ressemblent pas à du HTTP court : inférence de modèles de langage, échanges de routes avec le réseau physique, sorties contrôlées et communication entre clusters. Le fil conducteur est le même : le trafic réel ne suit pas toujours l'intention de l'objet, et il faut vérifier la route, le retour et la source observée de l'extérieur.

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

[Approfondir : trafic LLM et charges modernes →](cours-complet.html#31-trafic-llm-et-charges-modernes)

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

[Approfondir : BGP et MetalLB →](cours-complet.html#32-exposer-des-reseaux-avec-bgp-et-metallb)

### Egress gateways

Par défaut, le trafic sortant d'un Pod peut emprunter des chemins variés : SNAT sur le nœud local, sortie par une passerelle cloud, IP publique du nœud qui l'héberge. Un partenaire peut exiger une **IP source stable** dans son allowlist ; le Pod redémarre sur un autre nœud, l'IP publique change, et les appels sont refusés. Une **egress gateway** centralise la sortie des Pods sélectionnés sur un ou quelques nœuds dédiés, avec une IP de sortie stable, du filtrage et de l'audit. L'analogie est celle d'un bâtiment dont une seule porte de sortie est autorisée et surveillée.

Les modèles diffèrent par le niveau de contrôle. Le NAT de nœud ou la passerelle cloud est simple mais partage l'IP et ne distingue pas les Pods. L'egress gateway intégrée au CNI (Cilium, Calico selon édition) sélectionne les Pods par labels ou namespace et les destinations par CIDR, puis dirige leur trafic vers un nœud egress qui applique un SNAT avec une IP stable. Une passerelle L7 (Istio Egress Gateway, Envoy) ajoute la terminaison TLS, la journalisation par requête, l'authentification et le filtrage par nom de domaine, mais elle doit être imposée par une politique réseau ou un proxy transparent, sinon les Pods peuvent sortir directement.

Le datapath d'une egress gateway CNI se comprend en trois étages. Le nœud d'origine marque le paquet du Pod sélectionné et l'achemine vers le nœud egress, souvent par un tunnel, en conservant l'IP du Pod comme source à l'intérieur du transport. Sur le nœud egress, le paquet subit un SNAT vers l'IP de sortie configurée, puis part vers la destination. Le retour arrive sur le nœud egress, dont conntrack reconvertit la destination vers l'IP du Pod et renvoie le paquet vers le nœud d'origine. Cette chaîne explique les pannes : si le label du Pod ne correspond pas, le trafic sort normalement par le nœud local et la politique semble ignorée ; si le nœud egress est injoignable ou non éligible, le flux est abandonné ou emprunte un autre chemin ; si le retour manque, le handshake TCP échoue.

Avec Cilium, une politique typique sélectionne les Pods par `podSelector`, les destinations par `destinationCIDRs`, et désigne un nœud egress par `nodeSelector` et parfois une interface. Le mode egress gateway doit être activé dans le CNI avant de créer la politique. Vérifiez les nœuds étiquetés, l'état de l'agent et surtout les entrées chargées dans le datapath : une politique présente dans l'API mais absente des cartes eBPF n'est pas appliquée. Pour prouver l'effet, testez depuis un Pod sélectionné et depuis un Pod non sélectionné vers un service externe qui renvoie l'IP source, puis comparez. Si les deux voient la même IP, la sélection ne correspond pas ou le trafic contourne le datapath. Si le Pod sélectionné perd toute connectivité, vérifiez le nœud egress et la route de retour avant de modifier la politique.

Deux pièges reviennent souvent. D'une part, une politique qui ne cible que des `destinationCIDRs` publics n'attrape pas un nom résolu vers une IP privée, ni un redirecteur de proxy, ni toutes les adresses d'un DNS qui répond plusieurs IPs. D'autre part, une passerelle L7 n'impose rien par elle-même : sans politique réseau empêchant les Pods de sortir directement, un Pod peut contourner le proxy. Enfin, une egress gateway ajoute un saut et un point de défaillance : prévoyez la redondance et testez le basculement.

[Approfondir : egress gateways →](cours-complet.html#33-egress-gateways)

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

[Approfondir : multi-cluster, découverte et équilibrage →](cours-complet.html#34-multi-cluster-decouverte-et-equilibrage)

### Diagnostic et pièges transverses

Trois réflexes traversent ce module. Sur une latence LLM, demandez d'abord où le temps a été passé : file d'attente, prefill, proxy, réseau, buffers ou retries. Un bon TTFB avec un mauvais total oriente vers le débit de tokens, le réseau ou les timeouts ; un mauvais TTFB oriente vers la file, le routage, le cache ou le GPU. Sur BGP, vérifiez la chaîne complète session, filtre, table locale, table du routeur, route de retour : une session établie ne garantit pas qu'un préfixe est accepté, et un préfixe accepté ne garantit pas que le retour existe. Sur l'egress et le multi-cluster, demandez toujours quelle IP source sort réellement et qui connaît la route de retour. Enfin, testez depuis le bon endroit : un Pod sélectionné, un Pod non sélectionné, un client hors cluster et un client dans le cluster.

> **À retenir** — Le trafic LLM est long, streamé et coûteux : le buffering, les timeouts courts et les retries automatiques sont des pannes silencieuses. Le KV cache justifie une affinité raisonnée, pas une répartition aveugle. En BGP, session, filtre, annonce et route de retour sont quatre contrôles distincts ; MetalLB L2 est simple mais centralise, BGP répartit mais dépend de la convergence. Une egress gateway fixe l'IP source et audit la sortie, à condition que le CNI applique réellement la politique et que le trafic ne puisse pas la contourner. En multi-cluster, l'API de découverte ne remplace pas le connecteur, et des CIDR qui se chevauchent ruinent tout.

## 4. Sécurité réseau et politiques

Le quatrième module applique le moindre privilège au réseau. Le fil directeur est de séparer trois questions trop souvent confondues : qui a le droit de parler à qui, le transport est-il chiffré, et la charge est-elle authentifiée et autorisée ? Une NetworkPolicy répond à la première, WireGuard ou IPsec à la deuxième, mTLS et SPIFFE à la troisième.

### NetworkPolicy : le modèle additif et ses pièges

Une **NetworkPolicy** sélectionne des Pods dans un namespace et autorise des flux en L3/L4, c'est-à-dire par adresse, protocole et port. Dès qu'une politique sélectionne un Pod pour une direction, `Ingress` ou `Egress`, ce Pod devient isolé dans cette direction : seul ce qui est explicitement autorisé passe. Une politique qui ne sélectionne aucun Pod n'a aucun effet. La sémantique est **additive** et directionnelle : plusieurs politiques qui sélectionnent le même Pod s'unionnent, et l'ordre de création n'a aucune importance. Il n'existe pas de règle `DENY` prioritaire dans l'API standard.

Conséquence pratique : ajouter une politique plus permissive ne rétablit pas le trafic si une autre politique isole déjà le Pod dans une direction où elle n'autorise rien. Pour déboguer, listez toutes les politiques du namespace et vérifiez celles qui sélectionnent le Pod, pas seulement celle que vous venez d'écrire. Un `policyTypes: [Egress]` sans section `egress` refuse tout le sortant. Le **default-deny** classique s'écrit avec `podSelector: {}` et `policyTypes: [Ingress, Egress]` : il isole tous les Pods du namespace, puis il faut rouvrir explicitement les flux utiles, y compris le DNS.

Les sélecteurs demandent une lecture logique précise. Plusieurs éléments d'une liste `from` ou `to` sont reliés par un **OU** ; dans un même élément, un `namespaceSelector` et un `podSelector` sont reliés par un **ET**. Un `namespaceSelector: {}` vide désigne tous les namespaces ; un `podSelector: {}` vide désigne tous les Pods du namespace courant s'il n'est pas accompagné d'un namespaceSelector. Un `podSelector: {}` placé dans un namespaceSelector sélectionne tous les Pods des namespaces retenus. Confondre ET et OU ouvre ou ferme le mauvais périmètre.

L'exemple suivant illustre le raisonnement. Un Pod `front` du namespace `front` appelle `web` dans le namespace `app` sur TCP 8080. Une politique Ingress sur `web` autorise les Pods `app: front` du namespace `front` sur le port 8080, et une autre autorise `app: monitoring` sur 9100. Les deux politiques s'additionnent : `web` accepte les deux familles de flux. Mais si un default-deny existe aussi sur `front`, il faut en plus autoriser l'Egress de `front` vers `web`. C'est un oubli fréquent : on rouvre l'entrée du serveur et on oublie que le client est lui aussi isolé en sortie. La réponse d'une connexion établie est généralement autorisée par conntrack, mais ce caractère stateful dépend du CNI et du mode ; testez une nouvelle connexion.

Le DNS est le second piège classique. CoreDNS écoute en UDP et TCP 53 ; les réponses volumineuses peuvent basculer en TCP. Un Egress qui n'autorise pas les deux protocoles casse la résolution, souvent avec un délai car le cache client fonctionne encore quelques secondes. Autorisez le port 53 vers le namespace `kube-system` et les Pods `k8s-app: kube-dns`, ou vers le cache local, plutôt que vers `0.0.0.0/0` qui ouvrirait aussi le DNS externe. Pensez aux probes de kubelet : elles arrivent de l'IP du nœud, pas d'un Pod, et peuvent être bloquées par un default-deny selon le CNI. Un `ipBlock` s'applique aux adresses après NAT pour le trafic externe : une source peut apparaître avec l'IP du LoadBalancer ou du nœud, pas celle du client.

Last but not least, l'objet NetworkPolicy est une **intention**. C'est le CNI qui la traduit en règles dans le datapath. Un CNI qui ignore les NetworkPolicy accepte l'objet sans filtrer un paquet ; certains CRD exigent un mode eBPF ou un proxy L7. Vérifiez le support réel, les logs et le comportement sur un flux autorisé et sur un flux voisin qui doit rester fermé.

[Approfondir : NetworkPolicy, le modèle et ses pièges →](cours-complet.html#41-networkpolicy-le-modele-et-ses-pieges)

### Au-delà de NetworkPolicy : AdminNetworkPolicy et L7

La NetworkPolicy standard reste limitée au namespace et aux couches L3/L4. Des CRD étendent le modèle. Les plus structurantes sont **AdminNetworkPolicy** et **BaselineAdminNetworkPolicy** : des politiques de niveau cluster, écrites par l'administrateur, évaluées avant les NetworkPolicy applicatives. Leur but est organisationnel : une équipe applicative ne doit pas pouvoir annuler une règle globale de sécurité en créant une politique plus permissive. Les actions sont `Allow`, `Deny` et `Pass` ; une règle `Deny` l'emporte sur les autorisations applicatives, tandis que `Pass` laisse la main aux politiques suivantes. La Baseline fournit un filet de sécurité par défaut. Leur disponibilité dépend de la version des CRD et du support du CNI : vérifiez avec `kubectl get crd | grep policy.networking.k8s.io` et testez un flux réel.

Les politiques **L7** vont plus loin en inspectant HTTP, gRPC, DNS ou des noms de domaine. Avec Cilium, une `CiliumNetworkPolicy` peut filtrer une méthode HTTP, un chemin ou un en-tête ; avec Calico ou Antrea, des variantes existent selon l'édition. Techniquement, le datapath L3/L4 redirige le flux vers un proxy Envoy intégré qui analyse la requête. Cette capacité exige que le proxy L7 soit activé et que le trafic soit lisible : un TLS de bout en bout non terminé ne peut pas être inspecté en L7. Les règles par FQDN s'appuient sur le proxy DNS : le CNI observe la résolution et autorise temporairement les IP correspondantes. Une nouvelle IP peut être bloquée le temps du cache, ou une ancienne IP rester autorisée après expiration. Ce n'est pas un filtrage magique au niveau du paquet.

La méthode de test d'une politique tient en cinq gestes. Identifiez les labels exacts du client et du serveur, le namespace et le port réel. Testez avec et sans politique, puis en ajoutant ou retirant une règle. Exécutez le test depuis un Pod représentatif, pas depuis votre poste. Vérifiez le DNS séparément. Contrôlez aussi le flux de retour et les probes. Un test réussi doit inclure un cas positif et un cas négatif : démontrer que le flux autorisé passe ne prouve pas que le voisin reste fermé.

[Approfondir : AdminNetworkPolicy et politiques L7 →](cours-complet.html#42-au-dela-de-networkpolicy-adminnetworkpolicy-et-politiques-l7)

### Chiffrement au niveau nœud et Pod

Le chiffrement protège la confidentialité et l'intégrité en transit, mais ne remplace ni l'authentification des charges ni l'autorisation. Quatre couches se complètent. Le chiffrement de lien ou de nœud, avec **WireGuard** ou **IPsec**, protège tous les paquets entre nœuds, y compris le trafic Pod-à-Pod encapsulé. Le transport applicatif, avec TLS ou mTLS, protège le contenu de bout en bout. Un maillage comme Istio ou Linkerd automatise mTLS et l'identité. Le chiffrement de volume protège les données au repos, pas le trafic.

WireGuard échange des clés statiques par paire de nœuds et chiffre chaque paquet avec un numéro de séquence ; IPsec peut fonctionner en mode tunnel ou transport avec IKE, au prix d'une configuration de SAs, de clés et d'algorithmes. Dans les deux cas, l'encapsulation ajoute un en-tête, réduit la MTU et consomme du CPU. La rotation des clés fait partie de l'exploitation : un nœud compromis détient les clés et peut déchiffrer le trafic qui le traverse. Le chiffrement de nœud ne protège ni le trafic entre deux Pods du même nœud, ni le trafic sortant sans TLS, ni les journaux applicatifs.

Le modèle de menace est clair : WireGuard ou IPsec empêchent l'écoute passive sur le réseau physique, mais n'arrêtent ni un nœud compromis, ni une erreur d'autorisation entre charges légitimes, ni une fuite de données applicatives. C'est le rôle de mTLS, de SPIFFE et des politiques d'autorisation. Dans les CNI, Cilium expose un mode WireGuard ou IPsec et Calico propose WireGuard via Felix ou IPsec. Vérifiez `wg show`, les interfaces, l'état `xfrm` ou les commandes du CNI, puis contrôlez la MTU.

### TLS pour Gateway API

Gateway API sépare le certificat de la route. Un listener HTTPS référence un Secret TLS contenant `tls.crt` et `tls.key`, et le contrôleur charge ce certificat dans son datapath. En production, cert-manager émet et renouvelle les certificats ; sinon, le Secret doit être renouvelé manuellement.

Le trajet d'une connexion HTTPS aide à localiser les pannes. Le client résout le nom vers l'adresse du Gateway, ouvre une connexion TCP sur 443 et envoie un `ClientHello` avec le SNI, par exemple `web.example.com`. Le proxy choisit le listener correspondant, présente le certificat et termine la poignée TLS. Il ne peut router sur le `Host` ou le chemin HTTP qu'après avoir déchiffré la requête. Si aucun listener ne correspond au SNI, le client reçoit le certificat par défaut ou une erreur de handshake. Si le certificat ne contient pas le nom demandé dans ses **SAN** (Subject Alternative Names), le client échoue avant même d'envoyer la requête HTTP. Le Secret doit être dans le namespace du Gateway, sinon le listener reste en `InvalidCertificateRef`.

Deux modes de TLS existent. En **terminaison**, le Gateway présente son certificat, lit le L7 et peut router par chemin ou en-tête ; la clé privée est chargée dans le proxy. En **passthrough**, le listener est en protocole TLS avec `tls.mode: Passthrough` ; le proxy ne voit que le SNI, route éventuellement avec `TLSRoute`, et le certificat présenté au client est celui du backend. La clé ne quitte pas le backend, ce qui peut être exigé par conformité, mais il n'y a ni routage par chemin ni filtre HTTP. Quel que soit le mode, terminer TLS au Gateway ne chiffre pas forcément Gateway vers Pod : pour vérifier le certificat backend et chiffrer ce segment, il faut une `BackendTLSPolicy` avec le nom de serveur et la CA.

Les pièges TLS sont nombreux mais vérifiables. Un certificat expiré est une panne de « réseau » classique : contrôlez `notBefore` et `notAfter` avec `openssl s_client`, la chaîne complète et les SAN. Un intermédiaire manquant donne une erreur de chaîne même si le feuillet est valide. Un `curl -k` masque précisément le problème à ne pas masquer ; préférez `curl --resolve web.example.com:443:<ip-gw> https://web.example.com/` pour isoler DNS, TLS et routage. Une redirection HTTP vers HTTPS sans certificat valide peut aussi masquer la cause réelle : testez les deux schémas.

[Approfondir : TLS pour Gateway API →](cours-complet.html#44-tls-pour-gateway-api)

### Identité des charges : SPIFFE/SPIRE, mTLS et autorisation

Les certificats de charge donnent une identité forte, renouvelable et de courte durée, indépendante des IPs et des noms. **SPIFFE** définit le modèle : un identifiant `spiffe://<trust-domain>/<path>` et un document X.509-SVID ou JWT-SVID. **SPIRE** est une implémentation : un serveur qui joue le rôle de CA et de registre, et des agents sur chaque nœud qui attestent les charges et délivrent les SVID. Les sélecteurs ressemblent à `k8s:ns:app`, `k8s:sa:web` ou un label de Pod. Le serveur ne signe que les identités enregistrées ; l'agent expose une Workload API locale, souvent un socket monté dans le Pod, et renouvelle les SVID avant expiration.

Le déroulement précis éclaire les pannes. Au démarrage, l'agent s'atteste auprès du serveur avec une preuve de nœud, puis ouvre la Workload API. Un Pod qui monte le socket appelle l'API et présente ses sélecteurs ; l'agent vérifie qu'ils correspondent à une entrée de registre et émet un SVID avec une durée de vie courte. L'application ou un sidecar le recharge et l'utilise pour mTLS. Un label manquant donne « no identity issued » ; un socket inaccessible ou des permissions trop strictes bloquent l'application ; un trust domain incohérent entre émetteur et vérificateur fait échouer la validation. Le SVID porte l'identité dans le SAN URI, ce qui permet d'autoriser une identité plutôt qu'une IP. Mais un SVID ne prouve que l'identité : il ne dit pas ce que la charge a le droit de faire.

**mTLS** (TLS mutuel) signifie que chaque côté vérifie le certificat de l'autre. Une erreur classique est un client qui présente un certificat valide mais dont l'identité n'est pas autorisée : mauvaise ServiceAccount, mauvais trust domain, SAN absent. Lisez les logs du proxy et la politique d'autorisation, pas seulement le certificat.

Trois couches doivent être distinguées. L'**authentification** répond à « qui parle » : mTLS, SPIFFE, JWT/OIDC, jeton de ServiceAccount. L'**autorisation** répond à « que peut-elle faire » : politiques L7 comme Istio `AuthorizationPolicy`, règles Cilium L7, OPA/Kyverno, et RBAC pour l'API Kubernetes. L'**audit** enregistre qui a fait quoi. Un jeton de ServiceAccount projeté sert à l'API Kubernetes ou à un service qui accepte cet émetteur ; le **RBAC** contrôle les appels à l'API, pas le trafic Pod-à-Pod. Un Pod peut donc respecter parfaitement une NetworkPolicy tout en ayant un ServiceAccount trop permissif, ou l'inverse. Ne montez pas de jetons inutiles (`automountServiceAccountToken: false`) et limitez les audiences et les durées.

Avec Istio, une `AuthorizationPolicy` s'applique après l'authentification mTLS. Les `principals` désignent l'identité SPIFFE du maillage, par exemple `cluster.local/ns/front/sa/front`, pas une IP. La règle peut restreindre la méthode HTTP, le chemin ou l'audience. La sémantique est additive : dès qu'une politique `ALLOW` s'applique à une charge, toute requête qui ne correspond à aucune règle est refusée ; les politiques `DENY` s'évaluent avant. Le mode mTLS `STRICT` garantit que toute connexion entrante est chiffrée, mais il ne crée aucune règle d'autorisation : il faut encore restreindre les identités.

[Approfondir : SPIFFE/SPIRE et mTLS →](cours-complet.html#45-identite-des-charges-spiffespire-et-mtls)

**Vérifier la chaîne de sécurité.** Avant de modifier une politique, répondez à quatre questions : quel Pod est sélectionné, quelle direction est isolée, quel pair et quel port sont autorisés, et le CNI applique-t-il réellement l'objet ? Après la modification, testez un flux nouvellement ouvert et un flux voisin qui doit rester fermé. Pour TLS, contrôlez le Secret, le listener, le SAN, la chaîne et la date, puis testez avec le bon SNI et le bon `Host`. Pour l'identité, vérifiez le socket monté, les sélecteurs, le renouvellement du certificat et l'identité citée par la politique d'autorisation. Une preuve utile combine un test depuis un Pod, les logs CNI, `openssl s_client` et `kubectl auth can-i`.

> **À retenir** — NetworkPolicy est une intention additive : deny par défaut, OU entre éléments d'une liste, ET entre sélecteurs d'un même élément, et un oubli de DNS en UDP et TCP 53 casse tout. L'objet n'a d'effet que si le CNI l'implémente ; AdminNetworkPolicy et les règles L7 ajoutent un niveau d'administration et d'inspection, pas de magie. Chiffrer, authentifier et autoriser sont trois contrôles distincts : un tunnel WireGuard protège le transport mais n'empêche pas un Pod compromis de parler à ses voisins. mTLS et SPIFFE fournissent l'identité, pas la permission ; le RBAC protège l'API, pas le réseau des Pods. Enfin, un certificat valide au mauvais nom échoue : contrôlez toujours les SAN et la chaîne.

## 5. Observabilité réseau

Le cinquième module transforme les commandes de diagnostic en méthode. Le réseau est transversal : la même panne peut apparaître comme une latence applicative, un `502` du proxy, un timeout TCP ou une erreur DNS. Observer consiste à choisir le bon signal, au bon endroit, avec les mêmes étiquettes et la même horloge.

### Trois signaux, trois angles morts

Les **métriques** sont des séries temporelles étiquetées ; elles répondent à « est-ce que ça va, à quelle vitesse, depuis quand ? ». Les **traces** suivent une requête de bout en bout ; elles répondent à « par où passe-t-elle et où attend-elle ? ». Les **logs** racontent un événement horodaté ; ils répondent à « que s'est-il passé exactement ? ». L'analogie du tableau de bord, du journal de bord et de l'itinéraire GPS résume la complémentarité.

Chaque signal a son angle mort. Une métrique agrégée ne dit pas quelle requête a échoué ni quel saut a pris du temps ; une moyenne stable peut cacher 1 % de requêtes à plusieurs secondes. Une trace n'existe que si chaque saut est instrumenté et propage le contexte : un DNS ou un pare-feu n'émet pas de span, et l'échantillonnage peut ne garder que les requêtes rapides. Un log est local à un composant : un refus de politique peut n'apparaître que dans le log du CNI alors que le client ne voit qu'un timeout. La méthode consiste donc à partir du symptôme utilisateur, formuler une hypothèse de couche, puis demander au signal le moins coûteux la preuve qui confirme ou réfute l'hypothèse.

Les priorités de mesure sont concrètes. Pour la **santé**, surveillez la disponibilité des composants CNI, CoreDNS, kube-proxy et Gateway, leurs redémarrages et leurs erreurs. Pour le **trafic**, regardez requêtes par seconde, octets, paquets, connexions établies, taux d'erreur et latence p50, p95 et p99. Pour la **saturation**, surveillez CPU et mémoire des composants réseau, conntrack, files d'attente, drops, épuisement IPAM, maps eBPF et limites de débit. Pour le **DNS**, suivez les requêtes, les `NXDOMAIN`, les `SERVFAIL`, la latence et les cache hits. Pour la **fiabilité**, regardez retransmissions TCP, resets, timeouts et paquets perdus. Enfin, pour la **configuration**, comptez les Endpoints prêts, les Services sans endpoints, les politiques en échec et les certificats proches de l'expiration.

Attention à la **cardinalité**, le nombre de combinaisons uniques d'étiquettes. Une étiquette `pod`, `service`, `node` ou `zone` est utile ; ajouter `client_ip` ou `request_id` peut créer des millions de séries et faire exploser le stockage Prometheus. Une étiquette `pod` devient de plus en plus bruitée après les redéploiements, alors qu'une étiquette `service` ou `app` reste stable. Préférez agréger par Service pour les tableaux de bord et garder le détail par Pod pour l'investigation, avec une rétention plus courte.

[Approfondir : les trois signaux appliqués au réseau →](cours-complet.html#51-les-trois-signaux-appliques-au-reseau)

### Prometheus et PromQL pour le réseau

Avant d'écrire une requête, vérifiez le type de métrique. Un **compteur** ne fait que croître : lisez-le avec `rate()` ou `increase()`. Une **jauge** monte et descend : lisez-la directement, ou utilisez `delta()` pour sa variation. Un **histogramme** expose des buckets et se lit avec `histogram_quantile()`. Appliquer `rate()` à une jauge donne des résultats absurdes. Une fenêtre `rate()` doit contenir au moins deux échantillons et rester cohérente avec l'intervalle de scrape ; un `rate()` trop court après un scrape manqué produit des trous ou des pics.

Prenons quelques requêtes et ce qu'elles révèlent. `rate(container_network_receive_bytes_total{namespace="app"}[5m])` agrégé par Pod donne les débits ; précisez `interface="eth0"` pour le trafic applicatif. `rate(container_network_receive_packets_dropped_total[5m])` doit être corrélé avec la congestion, la MTU, les retransmissions TCP et les politiques. Pour CoreDNS, un `coredns_dns_responses_total{rcode!="NOERROR"}` qui monte est un signal ; `NXDOMAIN` peut être normal avec les suffixes de recherche, mais `SERVFAIL` et les timeouts ne le sont pas. Un `histogram_quantile(0.99, sum by (le) (rate(coredns_dns_request_duration_seconds_bucket[5m])))` donne la queue de latence, à condition que les buckets couvrent la plage observée.

Les signaux de saturation sont souvent les plus prédictifs. La jauge `node_nf_conntrack_entries` comparée à `node_nf_conntrack_entries_limit` dépasse 0,8 puis 0,9 avant que les insertions n'échouent. Les redémarrages de CoreDNS ou d'un agent CNI expliquent souvent des trous de métriques : cherchez la cause, OOM ou CrashLoop, plutôt que de lisser le signal. Un EndpointSlice sans adresse prête ou un IPAM épuisé annonce une panne avant le premier `ContainerCreating`. Les certificats expirant sous quatorze jours et les Services sans endpoint prêt sont des alertes simples et utiles.

Pour chaque Service critique, appliquez les **golden signals** : latence client en p50, p95 et p99, trafic et sa répartition entre backends, erreurs `5xx`, timeouts, resets, refus DNS, et saturation CPU, mémoire, connexions, files ou GPU. Ajoutez un **SLI** (indicateur mesuré) et un **SLO** (objectif sur une fenêtre), par exemple « 99 % des requêtes HTTP réussissent en moins de 500 ms sur 28 jours ». Un SLO sans fenêtre ni définition du succès est inexploitable ; le budget d'erreur restant aide à prioriser.

[Approfondir : Prometheus et PromQL pour le réseau →](cours-complet.html#52-prometheus-et-promql-pour-le-reseau)

### Tracing de bout en bout

Une **trace** est un arbre de **spans** partageant un `trace_id`. Chaque span porte une durée, un parent, un nom d'opération et des attributs : méthode, route, code, pair, Pod, nœud. On lit un arbre en comparant les durées et les heures de début, pas seulement la durée totale. Si le span racine du client dure 2 secondes, celui du Gateway 1,9 seconde et celui du backend 200 millisecondes, le temps est passé dans la file du Gateway, une résolution DNS, une connexion TCP/TLS ou le réseau. Si le span Gateway commence 1,7 seconde après la racine, le trou est entre le client et le Gateway. Si le backend dure 1,8 seconde, le temps est applicatif ou dans un appel aval non instrumenté.

**OpenTelemetry** fournit les API, SDK et le collecteur pour corréler métriques, logs et traces. La **propagation de contexte** transmet l'en-tête W3C `traceparent`, complété éventuellement par `tracestate`, de saut en saut. Un proxy qui supprime cet en-tête casse l'arbre : le composant aval démarre une nouvelle trace. L'en-tête a la forme `00-<trace-id 32 hex>-<parent-span-id 16 hex>-01`. Les horloges doivent être synchronisées par NTP, sinon les sons apparaissent en avance ou en retard et les durées relatives deviennent fausses.

L'**échantillonnage** est un compromis de coût. L'échantillonnage par tête décide au départ, selon un pourcentage, et ne peut pas rattraper une erreur survenue plus tard ; il est simple mais manque souvent les incidents rares. L'échantillonnage par queue bufferise les spans d'une trace dans le collecteur et décide lorsque la trace est complète : il peut conserver toutes les traces en erreur ou lentes et échantillonner le reste. Il coûte de la mémoire et du délai. Pour le diagnostic réseau, la queue est souvent préférable, car les incidents sont rares et les traces intéressantes sont justement lentes ou en erreur.

Un span en erreur doit porter le code et la raison, par exemple `http.status_code` ou `grpc.status_code`, sans exposer de secrets ni de données personnelles. Les attributs utiles sont le namespace, le Pod, le nœud, le service, le pair, l'IP, le port et la taille des messages. Un span manquant laisse un trou que l'on comble avec les métriques du proxy, les logs d'accès et, en dernier recours, une capture ciblée.

[Approfondir : tracing de bout en bout →](cours-complet.html#53-tracing-de-bout-en-bout)

### Logs, flow logs et audit

Chaque source de log répond à une famille de symptômes. Les logs applicatifs confirment l'impact et l'heure, mais ne voient pas le réseau avant l'application. Les logs du proxy montrent accès L7, backends, temps de réponse et retries. Ceux du CNI révèlent politiques, drops, erreurs BGP ou IPAM. CoreDNS journalise requêtes et erreurs d'amont ; kubelet et containerd racontent les échecs de sandbox. Le noyau expose OOM, drops et saturation de conntrack.

Le réflexe est de choisir la source selon le symptôme. Un `502` oriente vers le proxy et le backend ; un timeout sans réponse vers le CNI, la politique, conntrack et une capture ; un échec de résolution vers CoreDNS et `/etc/resolv.conf` ; un Pod qui ne démarre pas vers kubelet, containerd et les événements ; une modification suspecte vers l'audit. N'activez les logs détaillés de politique que le temps du diagnostic, filtrés par namespace ou par Pod : le volume peut être énorme et les journaux peuvent exposer des noms internes.

Les **flow logs** comblent le trou entre le paquet et l'application. Cilium Hubble expose source, destination, verdict et politique ; Calico propose des logs de politique et, selon l'édition, des flow logs. Dans une sortie Hubble, lisez d'abord le verdict : `FORWARDED`, `DROPPED` ou `AUDIT`. Un `DROPPED` avec une politique nommée est un refus explicite ; sans politique, il peut venir d'une route, de la MTU, de conntrack ou d'un chargement en cours. Le mode `AUDIT` teste une politique sans bloquer le trafic. Filtrez par namespace, Pod, protocole ou fenêtre, et rappelez-vous que le retour d'une connexion autorisée apparaît séparément.

L'**audit Kubernetes** enregistre les requêtes à l'apiserver avec l'utilisateur, le verbe, la ressource et le statut. Il est indispensable pour savoir qui a modifié un Service, une NetworkPolicy, un Gateway, un Secret TLS ou une annotation Multus. Ses niveaux vont de `Metadata`, qui garde qui, quand, quoi, sans le corps, à `Request` puis `RequestResponse`, qui ajoutent la requête et la réponse. En production, montez le niveau pour les ressources réseau critiques et restez à `Metadata` ailleurs, pour limiter le coût et ne pas exposer de Secrets. L'audit ne voit pas le trafic Pod-à-Pod : il explique une intention ou une modification, pas un paquet perdu.

Enfin, définissez ce qui est conservé, combien de temps et à quel coût ; masquez secrets et données personnelles et indexez par labels utiles.

[Approfondir : logs et audit du trafic →](cours-complet.html#54-logs-et-audit-du-trafic)

### Méthode d'incident et postmortem

Un incident réseau se traite avec six questions. **Quoi** : quel symptôme exact, depuis quand, pour qui ? **Où** : quel saut du chemin, DNS, Service, Gateway, politique, CNI, nœud ou application ? **Quand** : corréler avec un déploiement, un changement de politique, un certificat ou une charge. **Quelle ampleur** : un Pod, un nœud, un namespace, un cluster, tous les clusters ? **Quelle couche** : L3/L4, DNS, TLS, identité ou L7 ? **Quelle preuve** : métrique, trace, log, capture ou compteur ?

Prenons un exemple concret. Des utilisateurs reçoivent des `503` depuis 10 h 05, juste après un déploiement de `web`. Les métriques montrent zéro endpoint prêt pour le Service ; les EndpointSlices sont vides ou `ready: false` ; le Gateway journalise « no healthy upstream ». Les Pods `web` sont `Running`, mais leur readiness probe échoue, ou le selector du Service ne correspond plus aux nouveaux labels. Le `503` vient du Gateway sans backend sain, pas du DNS ni de la politique. Une trace aurait montré un span Gateway en erreur sans span backend ; une capture n'aurait rien apporté. Si le déploiement avait changé le port du conteneur, les endpoints auraient été présents mais le `targetPort` aurait été faux, et il aurait fallu tester directement le Pod.

L'arbre de décision simplifié suit la chaîne de résolution. Le nom DNS se résout-il ? Sinon, regardez `resolv.conf`, CoreDNS, le Service `kube-dns`, la politique 53 et l'amont. S'il se résout, l'IP du Pod répond-elle ? Sinon, regardez CNI, route, politique, MTU, nœud et charge. Si oui, le Service répond-il ? Sinon, regardez EndpointSlice, port, kube-proxy ou eBPF et politique. S'il répond, le FQDN du Service répond-il ? Sinon, regardez DNS, endpoints et cache. Si oui, montez au L7 : statut du Gateway et de la route, certificat, backend, timeouts. Chaque branche doit être prouvée par une commande ou une métrique, et le test doit partir d'un Pod représentatif, pas du poste de travail.

Pendant l'incident, stabilisez d'abord si nécessaire, puis comprenez ; conservez les preuves avant de modifier. Ne changez qu'une chose à la fois, vérifiez immédiatement et gardez un retour arrière possible. Notez la chronologie et communiquez. Après l'incident, rédigez un **postmortem** sans blâme : impact, chronologie, cause racine, facteurs contributifs, ce qui a bien fonctionné, actions correctives avec responsables et échéances. Ajoutez un test de non-régression — politique, alerte, test synthétique — car un incident réseau qui se répète révèle souvent un contrôle manquant.

> **À retenir** — Métriques, traces et logs ont chacun un angle mort : corrélez-les par labels et par horodatage avec NTP. Lisez les compteurs avec `rate()`, les jauges directement et les histogrammes en quantiles ; une moyenne cache les queues. Maîtrisez la cardinalité et l'échantillonnage : les traces en erreur valent plus que le volume. Les flow logs montrent les verdicts, l'audit montre les intentions et les modifications, l'application montre l'impact. Enfin, un diagnostic est une méthode : symptôme, hypothèse, preuve la moins coûteuse, une modification à la fois, puis postmortem et test de non-régression.

## Parcours de révision

Pour une session de **2 heures**, consacrez environ 25 minutes au cœur CNI et IPAM, 30 minutes aux Services, DNS et Gateway API, 20 minutes à la gestion avancée du trafic, 25 minutes à la sécurité et 20 minutes à l'observabilité. Lisez chaque chapitre, récitez le bloc « À retenir », puis vérifiez que vous savez expliquer sans notes : la différence entre Pod CIDR, Service CIDR et Node CIDR ; pourquoi une ClusterIP n'est pas un serveur ; comment `ndots:5` multiplie les requêtes ; la différence entre ET et OU dans une NetworkPolicy ; et pourquoi une session BGP établie ne garantit pas un service joignable.

Pour une session de **4 heures**, ajoutez des exercices sur un cluster de laboratoire. Première heure : créez un Pod, entrez dans son namespace avec `nsenter`, inspectez `ip addr`, `ip route` et `ip neigh`, puis capturez sur le veth. Deuxième heure : déployez un Service à plusieurs réplicas, cassez le selector puis le `targetPort`, lisez les EndpointSlices, testez le DNS avec `dig` et `ndots`. Troisième heure : appliquez un default-deny, ajoutez l'Egress DNS et l'Ingress applicatif, testez un flux autorisé et un flux refusé, puis vérifiez un TLS Gateway avec `openssl s_client`. Quatrième heure : testez une politique d'egress ou une annonce BGP avec un client hors cluster, puis simulez un « 503 après déploiement » et rédigez un postmortem court.

Une fiche utile tient sur une page. Commandes réflexes : `kubectl get pod -o wide`, `describe pod`, `get events --sort-by=.lastTimestamp`, `get endpointslices`, `exec ... -- ip route`, `exec ... -- cat /etc/resolv.conf`, `exec ... -- getent hosts`, `exec ... -- curl -v`, `sudo conntrack -L`, `sudo tcpdump -ni any`, `kubectl get gateway,httproute -o yaml`, `kubectl get networkpolicies -A`, `openssl s_client`, `hubble observe` et `kubectl auth can-i`. Les cinq pièges coûteux : croire qu'un `ping` sur une ClusterIP prouve quelque chose ; oublier le DNS en UDP et TCP 53 ; confondre ET et OU ; conclure depuis `Accepted` sans vérifier `Programmed`, `ResolvedRefs`, SAN et ReferenceGrant ; diagnostiquer sans lire DNS, EndpointSlices, datapath, routes et capture dans le bon namespace.

## Si vous ne retenez que dix choses

1. **Le réseau Kubernetes est du Linux.** Namespaces, paires veth, bridges, routes, règles, conntrack et MTU sont les preuves de base ; `nsenter` et `tcpdump` montrent le chemin réel.
2. **Trois plans d'adresses ne doivent jamais se chevaucher** : Pod CIDR, Service CIDR et réseau des nœuds, sans oublier les réseaux que les Pods doivent joindre.
3. **Le CNI est un contrat, pas un produit.** Le kubelet appelle `ADD` et `DEL` ; un Pod en `ContainerCreating` accuse souvent l'IPAM, la sandbox ou la configuration CNI.
4. **Un Service est une adresse virtuelle et des règles.** Aucun processus n'écoute sur la ClusterIP ; les EndpointSlices avec `ready` et `serving` sont la source de vérité des backends.
5. **Testez toujours dans l'ordre nom, ClusterIP, Pod backend.** Un échec au nom seul pointe le DNS ou le cache ; un échec à la ClusterIP alors que le Pod répond pointe EndpointSlice, port ou datapath.
6. **Le DNS est un suspect majeur.** `ndots:5`, les suffixes `search`, un `forward` cassé, un `kube-dns` sans endpoints ou un Egress qui oublie UDP et TCP 53 expliquent beaucoup de « Services tombés ».
7. **Gateway API sépare infrastructure et application.** Lisez `Programmed` côté Gateway, `Accepted` et `ResolvedRefs` côté route, vérifiez le `Host`, le SNI, les SAN, le certificat et le `ReferenceGrant`.
8. **En BGP et en egress, vérifiez le retour et l'IP source réelle.** Une session établie ne garantit pas qu'un préfixe est accepté ; une annonce acceptée ne garantit pas la route de retour ; un NAT ne fixe pas l'IP source sans politique appliquée.
9. **NetworkPolicy est additive et directionnelle.** Deny par défaut, OU entre éléments d'une liste, ET entre sélecteurs d'un même élément, DNS explicite, et vérification que le CNI applique réellement l'objet.
10. **Chiffrer, authentifier et autoriser sont trois contrôles distincts.** WireGuard ou IPsec protègent le transport, mTLS et SPIFFE authentifient la charge, les politiques L7 et le RBAC autorisent ; aucun ne remplace les autres. Et un bon diagnostic finit toujours par un postmortem et un test de non-régression.
