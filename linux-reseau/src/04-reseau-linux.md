# Module 4 : Réseau Linux : interfaces, namespaces, veth, bridges et routes

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Le réseau Linux se lit couche par couche : une interface porte des adresses, le voisinage associe une adresse IP à une adresse MAC, la table de routage choisit le prochain saut et le forwarding transmet les paquets entre interfaces. Comprendre cet empilement permet de diagnostiquer un conteneur isolé, un pont qui ne commute pas ou une route qui semble absente sans mélanger les couches. Ce chapitre construit un laboratoire mental avec des namespaces, des paires `veth` et un bridge, puis montre comment suivre un paquet de bout en bout.

## 2. L'intuition

> **À retenir** : le réseau Linux se diagnostique dans l'ordre lien, adresse, route, voisin, pont, forwarding, MTU. Un `veth` est un câble qui exige deux extrémités actives, un bridge commute au niveau 2 et ne route que s'il porte une adresse avec le forwarding actif. La table de routage choisit le préfixe le plus long, et le retour doit être vérifié autant que l'aller.

## 3. La construction mentale

![Carte du chapitre : Module 4 : Réseau Linux : interfaces, namespaces, veth, bridges et routes](assets/parcours/04-reseau-linux.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **4.1 Interfaces, adresses, voisinage et MTU**
- **4.2 Namespaces réseau et paires veth**
- **4.3 Bridges, forwarding, tables de routage et politique**
- **4.4 Construire et diagnostiquer un réseau virtuel**
- **4.5 Pièges et modèle mental du réseau Linux**

## 4. Le mécanisme réel

### 4.1 Interfaces, adresses, voisinage et MTU

Une **interface** est un objet du noyau (`lo`, `eth0`, `ens3`, `veth...`, `br0`, `vxlan...`) qui porte des adresses IPv4 et IPv6, des routes, des compteurs et des files. Deux indicateurs sont souvent confondus : `UP` signifie que l'interface est activée administrativement, tandis que `LOWER_UP` indique que le support ou le pair est présent. Une interface `UP` sans `LOWER_UP` ne peut pas transmettre, ce qui explique bien des pannes de `veth`. `ip -br link`, `ip -br addr`, `ip -s link` et `ip neigh` donnent respectivement l'état, les adresses, les compteurs et le cache de voisinage.

Le **voisinage** résout l'adresse IP du prochain saut en adresse MAC : **ARP** (Address Resolution Protocol) pour IPv4, **ND** (Neighbor Discovery) pour IPv6. On ne résout jamais la MAC de la destination finale si elle est derrière un routeur : on résout celle de la passerelle. Les états d'une entrée voisine racontent son histoire : `REACHABLE` est utilisée, `STALE` doit être vérifiée, `DELAY` et `PROBE` envoient des sollicitations, et `FAILED` ou `INCOMPLETE` signalent une résolution impossible, souvent à cause d'un mauvais sous-réseau, d'un VLAN ou d'un filtrage.

Une **route** est choisie par le préfixe le plus long : pour `10.10.0.5`, une route `10.10.0.0/24` l'emporte sur `10.0.0.0/8`, elle-même prioritaire sur le défaut `0.0.0.0/0`. À préfixe égal, la métrique la plus basse gagne. `ip route get 10.10.0.5` demande au noyau la décision réelle, avec l'interface, la source et la passerelle : c'est la commande à lancer avant de lire une table de routage à plat. Une route `link` indique une destination directement attachée ; sinon, une passerelle `via` doit être joignable dans le même sous-réseau, faute de quoi le noyau refuse la route avec `Nexthop has invalid gateway`.

La **MTU** (Maximum Transmission Unit) est la taille maximale d'une unité IP sur un lien : 1500 octets sur Ethernet standard, 65536 sur loopback, environ 1450 pour VXLAN, 1420 pour WireGuard. Le **MSS** (Maximum Segment Size) est la taille maximale des données TCP dans un segment, généralement MTU moins 40 octets d'en-têtes IP et TCP. Pour tester une MTU de 1500 sans fragmentation, `ping -M do -s 1472` envoie 1472 octets de charge utile, soit 1500 avec les 28 octets IP et ICMP. Une MTU incohérente entre deux extrémités peut laisser passer les petits paquets et bloquer silencieusement les gros.

### 4.2 Namespaces réseau et paires veth

Un **namespace réseau** possède sa propre pile : interfaces, adresses, routes, voisinage, règles de filtrage, ports d'écoute et compteurs. Un processus dans ce namespace ne voit que ses interfaces, et l'hôte ne voit pas sa `lo`. C'est la primitive qui isole les conteneurs et qui permet de construire des laboratoires sans toucher au réseau réel. `ip netns add lab-a` crée un namespace nommé, conservé par un montage sous `/var/run/netns/` ; `ip netns exec lab-a <commande>` exécute une commande dedans, et `nsenter -t <pid> -n` entre dans celui d'un processus.

Un namespace neuf n'a qu'une interface `lo`, désactivée. Sans `ip link set lo up`, même `127.0.0.1` ne répond pas, ce qui surprend au premier essai. Une paire **veth** (virtual Ethernet) est un câble virtuel point à point : chaque extrémité est une interface, et une trame envoyée sur l'une arrive sur l'autre avec les mêmes règles de liaison de données (adresse de destination, MTU, VLAN). Déplacer une extrémité dans un namespace la fait disparaître de la vue de l'hôte et change son index ; c'est normal, et `ip -d link` montre le lien entre les deux extrémités.

Le montage typique consiste à créer `veth-a` et `veth-a-br`, à déplacer `veth-a` dans le namespace `lab-a`, puis à attacher `veth-a-br` à un bridge côté hôte. Les deux extrémités doivent être `UP` et avoir un carrier : une seule extrémité `DOWN` coupe le lien. Les compteurs sont indépendants à chaque bout, ce qui est un outil de localisation : un paquet émis sur `veth-a` incrémente `TX` côté `veth-a` et `RX` côté `veth-a-br`. Si `TX` monte d'un côté mais pas `RX` de l'autre, la perte est au niveau de la paire ou du pont.

L'analogie du fil électrique est fidèle : le `veth` transporte, mais ne décide ni de l'adresse ni de la route. Un serveur qui écoute sur `0.0.0.0:8080` dans un namespace n'est joignable depuis l'hôte que si une adresse et une route existent sur le lien, et si le pare-feu l'autorise. `readlink /proc/<pid>/ns/net` identifie le namespace réseau d'un processus, tandis que `nsenter -n -m -u -i -p` permet d'entrer dans la vue d'un conteneur pour comparer avec l'hôte.

### 4.3 Bridges, forwarding, tables de routage et politique

Un **bridge** Linux est un commutateur logiciel de niveau 2 : il apprend les adresses MAC source et les associe à ses ports dans une **FDB** (Forwarding Database). Si la MAC destination est connue, la trame est envoyée sur le seul port concerné ; sinon elle est inondée vers tous les autres ports, comme une diffusion. `bridge link`, `bridge fdb show` et `ip -d link show br0` montrent les ports et les apprentissages. Un bridge peut aussi porter une adresse IP : il sert alors de passerelle aux machines ou aux namespaces attachés. Sans port actif, il ne commute rien ; sans adresse IP et sans forwarding, il ne route pas vers d'autres réseaux.

Le **forwarding** est désactivé par défaut (`net.ipv4.ip_forward=0`). Pour qu'une machine route entre deux interfaces, il faut l'activer, idéalement seulement sur la machine prévue et de façon persistante dans `/etc/sysctl.d/`. Un point crucial : activer le forwarding ne fournit pas Internet à un réseau privé ; il faut aussi une route de retour et, si les adresses sont privées, du NAT ou un routage explicite. Un bridge Linux n'active pas STP par défaut : une boucle de câbles peut créer une tempête de trames. Le forwarding se vérifie avec `sysctl net.ipv4.ip_forward` et en observant les compteurs des interfaces.

Le **rp_filter** (reverse path filtering) vérifie que le paquet arrive par l'interface par laquelle la route de retour sortirait. En mode strict (`1`), il rejette le trafic asymétrique ou multi-homed ; en mode lâche (`2`), il exige seulement qu'une route de retour existe sur une autre interface ; `0` désactive le contrôle. Sur un hôte avec deux liens dans le même sous-réseau, une réponse peut sortir par le mauvais lien : le `ping` sortant fonctionne, mais les réponses manquent. Ne désactivez pas `rp_filter` sans comprendre l'asymétrie ni documenter la raison.

Les tables et règles de routage vont plus loin que la table `main`. `ip rule` sélectionne une table selon la source, la destination, le marqueur ou l'interface d'entrée, puis `ip route show table all` affiche toutes les tables. Les priorités par défaut consultent d'abord la table `local` (priorité 0), puis `main` (32766), puis `default` (32767). Une règle `from 10.20.0.0/24 lookup 100` permet un routage par politique, utile au multi-homing, aux VPN et aux architectures à plusieurs zones. Le piège est de créer une règle sans route de retour ou de rendre une route asymétrique sans prévoir le `rp_filter`.

Un bridge qui doit servir de routeur cumule donc deux rôles : commutation L2 entre ses ports et routage L3 s'il porte une adresse et que le forwarding est actif. Le paquet traverse d'abord la décision de routage, qui choisit une livraison locale ou une transmission, puis la sortie. En cas de panne, distinguez toujours : le port est-il actif, la MAC est-elle apprise, l'adresse est-elle portée par la bonne interface, la route existe-t-elle, le forwarding est-il actif, et le retour passe-t-il par le même chemin ?

### 4.4 Construire et diagnostiquer un réseau virtuel

Le laboratoire de référence relie deux namespaces à un bridge de l'hôte. Le plan d'adressage peut être `10.10.0.0/24` : `br0` en `10.10.0.1`, `lab-a` en `10.10.0.2`, `lab-b` en `10.10.0.3`. Pour chaque namespace, vérifiez `lo` active, l'adresse sur `veth`, l'état du lien et la route par défaut vers `10.10.0.1`. Côté hôte, créez `br0`, attachez les extrémités `veth-a-br` et `veth-b-br`, activez le forwarding si les namespaces doivent sortir du sous-réseau, et vérifiez `bridge fdb show` après un premier `ping`.

La méthode de diagnostic suit le paquet couche par couche :

1. **Lien** : `ip -br link` et `ip -s link` ; les deux extrémités du `veth` sont-elles `UP` et `LOWER_UP` ? Les `TX` d'un côté correspondent-ils aux `RX` de l'autre ?
2. **Adresse** : `ip -br addr` ; l'interface attendue porte-t-elle la bonne adresse et le bon préfixe ?
3. **Route** : `ip route get <destination>` ; l'interface, la source et la passerelle sont-elles celles attendues dans les deux sens ?
4. **Voisin** : `ip neigh` ; une entrée `INCOMPLETE` ou `FAILED` indique un problème L2 ou de sous-réseau.
5. **Pont** : `bridge fdb show` et `bridge link` ; le port est-il actif et la MAC destination apprise ?
6. **Filtrage et MTU** : `ping -M do -s <taille>` et une capture ciblée `tcpdump -i <iface> -nn icmp` pour voir où le paquet s'arrête.

Un exemple chiffré aide à raisonner : un `veth` avec une MTU 1500 dans un tunnel VXLAN de MTU 1450 laisse passer le handshake TCP et les petites requêtes, mais les segments de 1460 octets de données disparaissent si l'ICMP `fragmentation needed` est filtré. Le symptôme « la connexion s'établit mais se fige au premier gros transfert » est donc un problème de MTU, pas de routage. De même, un bridge sans adresse IP peut commuter des trames entre `lab-a` et `lab-b` sans permettre à ces derniers de joindre l'hôte ou Internet.

| Symptôme | Première vérification | Cause fréquente |
|---|---|---|
| `INCOMPLETE` dans `ip neigh` | `ip -br addr`, sous-réseau | Mauvaise adresse ou VLAN |
| `TX` monte, pas `RX` | `ip -s link` des deux bouts | `veth` opposé `DOWN` |
| Ping local OK, extérieur KO | `ip route get`, forwarding | Route absente ou `ip_forward=0` |
| Ping sortant OK, réponses KO | `rp_filter`, routes retour | Asymétrie multi-homed |
| Handshake OK, gros flux bloqué | `ping -M do -s 1472` | MTU tunnel ou PMTU |

### 4.5 Pièges et modèle mental du réseau Linux

Le premier piège est de confondre les couches : une interface `UP` ne dit rien sur la route, une route correcte ne dit rien sur le voisin, et un voisin résolu ne dit rien sur le forwarding. Le deuxième est de croire qu'une route par défaut gagne toujours : elle ne s'applique qu'en dernier recours, après toutes les routes plus spécifiques. Le troisième est d'activer le forwarding en oubliant le NAT ou la route de retour : dans un laboratoire, un namespace peut joindre l'hôte mais pas le réseau externe. Le quatrième est de modifier une interface ou une route à chaud sans noter l'état initial, ce qui rend toute marche arrière difficile.

Pour progresser, adoptez un rituel : `ip -br link`, `ip -br addr`, `ip route get`, `ip neigh`, puis capture ciblée. À chaque étape, formulez une hypothèse et cherchez la commande qui la réfute. Un `ip route get` montre la décision pour une destination et une source données ; n'oubliez pas de tester le chemin retour depuis la destination. Un namespace ou un conteneur est un processus comme un autre : vérifiez dans quel namespace vous exécutez réellement la commande, car `ip addr` dans votre shell ne voit pas la pile d'un conteneur.

## 5. L'application

**Objectifs du chapitre**

- Lire et configurer interfaces, adresses, voisinage ARP/ND et tables de routage avec `ip`.
- Créer des namespaces réseau, des paires `veth`, des bridges et des routes statiques.
- Comprendre le forwarding, `rp_filter`, les tables de routage et le routage par politique.
- Diagnostiquer un paquet qui ne sort pas ou qui ne revient pas, couche par couche.

**Mise en pratique guidée**

- **4.4 TP 3 : Construire un réseau virtuel avec namespaces, veth et bridge** — créer deux conteneurs-namespaces reliés par un bridge, leur donner des adresses, tester le L2 et le routage, puis observer les ralentissements et les pannes.

## 6. La vérification

1. Pourquoi `ip -br link` peut-il afficher `DOWN` sur une interface alors qu'elle a une adresse IP ?
2. Quelle différence entre une route ajoutée par `ip route add` et le forwarding activé par `sysctl` ?
3. Un hôte a deux interfaces dans le même sous-réseau ; pourquoi cela peut-il créer des réponses asymétriques ?
4. Que signifie un voisin ARP `FAILED` ? Citez trois causes.
5. Pourquoi un bridge Linux a-t-il besoin d'une adresse IP pour être une passerelle, alors qu'un switch physique n'en a pas besoin pour commuter ?

<details>
<summary>Réponses</summary>

1. Une interface `DOWN` peut conserver ses adresses mais ne transmet pas de paquets. L'adresse IP est une configuration, pas une preuve d'état opérationnel ; il faut vérifier `UP` et `LOWER_UP`.
2. Une route indique où envoyer un paquet pour une destination ; le forwarding autorise le noyau à **recevoir** un paquet destiné à une autre machine et à le retransmettre. Les deux sont nécessaires pour router.
3. Les réponses peuvent sortir par une interface différente de celle où la requête est arrivée ; le client ou `rp_filter` peut rejeter la réponse, et les tables ARP peuvent se mélanger.
4. Que la résolution d'adresse L2 n'a pas abouti : mauvais sous-réseau, VLAN absent, interface opposée `DOWN`, filtrage ARP/ND, ou voisin inexistant.
5. Un switch physique commute des trames sans les router ; le bridge Linux peut commuter **et** router. Pour router, il lui faut une adresse IP dans le sous-réseau et des routes ; pour commuter seulement, aucun IP n'est requis.

</details>

> **À retenir**
>
> - **`ip route get`** dit exactement ce que le noyau va faire ; vérifiez les deux extrémités d'un `veth` et l'état `UP`/`LOWER_UP`.
> - **Namespaces + veth + bridge** reproduisent un réseau de conteneurs sur une seule machine ; le forwarding et les routes par défaut sont deux réglages distincts.
> - **MTU, ARP/ND et `rp_filter`** sont les causes fréquentes de pannes « invisibles » ; mesurez avant de changer une route.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Lire et configurer interfaces, adresses, voisinage ARP/ND et tables de routage avec `ip`.
> - Créer des namespaces réseau, des paires `veth`, des bridges et des routes statiques.
> - Comprendre le forwarding, `rp_filter`, les tables de routage et le routage par politique.
> - Diagnostiquer un paquet qui ne sort pas ou qui ne revient pas, couche par couche.

**Durée** : 4 h · **Prérequis** : modules 1 et 2, notions d'adressage IP · **TP associé** : TP 3.

## 4.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 1 et 2, savoir lire une adresse IPv4/IPv6, un préfixe CIDR et une adresse MAC.

| Terme | Définition | Piège fréquent |
|---|---|---|
| Interface | Objet noyau portant des adresses, des routes et des compteurs (`eth0`, `veth`, `br0`). | `UP` ne signifie pas que le câble ou le pair est présent (`LOWER_UP`). |
| Table de routage | Ensemble de préfixes et de next hops consultés par plus long préfixe. | Une route par défaut ne gagne jamais contre une route plus spécifique. |
| Voisin (ARP/ND) | Correspondance entre adresse IP et adresse MAC sur un lien local. | On ne résout que le MAC du prochain saut, pas celui de la destination finale. |
| Namespace réseau | Pile réseau isolée avec ses interfaces, routes, voisins et sockets. | Un namespace neuf a `lo` désactivée par défaut. |
| `veth` | Paire d'interfaces virtuelles formant un câble point à point. | Il faut vérifier l'état et le carrier des deux extrémités. |
| Bridge | Commutateur logiciel L2 qui apprend les MAC et commute ou inonde les trames. | Sans adresse IP et forwarding, il ne route pas vers d'autres réseaux. |
| `rp_filter` | Filtrage par chemin inverse qui rejette les sources incohérentes. | Le mode strict casse le trafic asymétrique et multi-homed. |
| MTU / MSS | Taille maximale d'une unité de transmission et d'un segment TCP utile. | Une MTU incohérente peut bloquer les gros paquets sans couper le handshake. |

### Schéma : deux namespaces reliés par un pont

```text
namespace lab-a                    hote                         namespace lab-b
+------------------+        +----------------------+        +------------------+
| lo               |        | br0 10.10.0.1/24     |        | lo               |
| veth-a 10.10.0.2 |<------>|  |                   |        | veth-b 10.10.0.3 |
| route defaut     |  veth  |  +-- veth-a-br       |  veth  | route defaut     |
+------------------+        |  +-- veth-b-br       |<------>|                  |
                            +----------------------+        +------------------+

paquet -> route (plus long prefixe) -> voisin ARP/ND -> bridge/FDB -> interface
```

### Lecture pas à pas : suivre un paquet couche par couche

1. Relevez l'état avec `ip -br link`, `ip -br addr`, `ip route show table main` et `ip neigh show` : séparez un problème d'adresse, de route et de résolution L2.
2. Demandez la décision réelle du noyau avec `ip route get <destination>` : lisez interface, source, passerelle et éventuel `via`.
3. Créez deux namespaces, une paire `veth` et un bridge, puis vérifiez `ip -s link` aux deux extrémités : `TX` d'un côté doit correspondre à `RX` de l'autre.
4. Activez le forwarding dans le laboratoire seulement, puis testez `ping` et une capture ciblée avec `tcpdump -i <interface> -nn icmp` pour voir où le paquet s'arrête.
5. Vérifiez la MTU de bout en bout avec `ping -M do -s <taille>` et observez les compteurs `ip -s link` et `bridge fdb show` : un bridge sans port actif ne commute rien.
6. Pour le TP, notez pour chaque panne la couche fautive (interface, route, voisin, forwarding, MTU, filtrage) et la commande qui l'a prouvée.

**Point de contrôle** : vous devez pouvoir expliquer pourquoi un conteneur ne joint pas Internet alors que son `veth` est `UP`, pourquoi un ping échoue avec `INCOMPLETE`, et comment distinguer une route absente d'un forwarding désactivé.

Le réseau Linux s'organise en couches : une **interface** porte une adresse et des routes ; le voisinage (ARP en IPv4, NDP en IPv6) associe une adresse IP à une adresse MAC ; la table de routage choisit le prochain saut ; le forwarding transmet les paquets entre interfaces. Une route par défaut ne s'applique que si aucune route plus spécifique ne correspond ; les métriques, les tables multiples et les règles de politique permettent de router selon la source, le type de service ou l'interface.

Un **namespace réseau** isole interfaces, routes, voisinage, sockets et règles ; une paire **veth** est un câble virtuel entre deux namespaces ; un **bridge** relie plusieurs ports en L2 et apprend les MAC. Un conteneur ou une VM repose souvent sur ces primitives : l'interface du conteneur est une extrémité du veth, l'autre est rattachée au bridge ou au datapath du CNI. Comprendre ce montage permet de lire `ip addr`, `ip route`, `ip neigh`, `bridge fdb` et `conntrack` sans mélanger les couches.

Le diagnostic doit suivre le paquet : quelle interface, quelle source, quelle destination, quelle route, quelle passerelle, quel voisin, quel NAT, quel filtrage ? Une route absente, un `rp_filter` strict, un forwarding désactivé, un MTU trop grand ou un bridge sans adresse de passerelle expliquent la plupart des pannes. Le module construit un laboratoire avec network namespaces et montre comment reproduire, observer et corriger un chemin réseau de bout en bout.

## 4.1 Interfaces, adresses et voisinage

Le noyau Linux représente chaque interface par un objet `net_device` : `lo`, `eth0`, `ens3`, `veth...`, `br...`, `vxlan...`, `tun...`. Une interface peut être `UP` (administrativement activée) et `LOWER_UP` (support/carrier présent). Elle peut porter plusieurs adresses, IPv4 et IPv6, des routes, des règles de filtrage et des files d'attente.

```bash
ip -br link
ip -br addr
ip route show table main
ip -6 route show
ip neigh show
ip -s link show dev eth0
```

`ip -br` donne une vue compacte. `ip -s link` sépare les compteurs `RX`/`TX` : paquets, erreurs, drops, collisions. Des `dropped` qui augmentent avec `RX`/`TX` normaux orientent vers des ring buffers saturés, des règles de filtrage ou une file qdisc ; des `errors`/`crc` vers la couche physique ou virtuelle. `ip neigh` montre les entrées ARP (IPv4) et NDP (IPv6) : un voisin en `FAILED` ou `INCOMPLETE` signifie qu'une résolution L2 manque, souvent à cause d'un VLAN, d'un sous-réseau différent ou d'un filtrage.

Chaque interface a une **MTU**. Ethernet standard : 1500 ; VXLAN : 1450 ou moins selon la surcharge ; WireGuard : 1420 typique ; loopback : 65536. Une MTU incohérente entre deux extrémités provoque des paquets perdus silencieusement ou des fragments. Vérifiez avec `ip link show dev eth0`, `ping -M do -s 1472` (1500 moins 20 IP et 8 ICMP) et `tracepath` (qui tente de découvrir la PMTU). Le champ `MSS` négocié en TCP vaut généralement MTU - 40.

### 4.1.1 Route, voisinage et cycle de vie d'une entrée ARP

La table de routage est consultée par **plus long préfixe** : pour `10.10.0.5`, une route `10.10.0.0/24 dev veth-a` l'emporte sur `10.0.0.0/8`, elle-même avant le défaut `0.0.0.0/0`. À préfixe égal, la métrique la plus basse gagne ; une route `link` indique que la destination est attachée directement à l'interface, sinon il faut une passerelle `via`. `ip route get 10.10.0.5` affiche la décision complète (interface, source, passerelle), ce qui évite de deviner en lisant `ip route` à plat.

Quand la route pointe vers un voisin du même L2, le noyau consulte le cache ARP/ND : une entrée `REACHABLE` est utilisée directement, `STALE` déclenche une vérification, `DELAY`/`PROBE` envoie des sollicitations et `FAILED` signifie que la résolution n'a pas abouti. Une requête ARP est un broadcast limité au domaine de diffusion : un hôte ne résout jamais l'adresse MAC d'une machine située derrière un routeur, seulement celle de sa passerelle. Un voisin qui ne répond pas génère une file de paquets en attente puis un `FAILED` ; les entrées expirent et sont purgées par le ramasse-miettes du voisinage (`gc_stale_time`). Les compteurs `ip -s link` complètent la lecture : `RX dropped` peut venir d'un ring saturé ou d'un filtrage, tandis qu'une erreur CRC oriente vers le média ou la virtualisation.

## 4.2 Namespaces réseau et paires veth

Un namespace réseau possède sa propre pile : interfaces, adresses, routes, règles `netfilter`, ports d'écoute, compteurs. Un processus dans un namespace ne voit que ses interfaces ; un processus hôte ne voit pas `lo` du namespace. C'est la base des conteneurs et de tout lab réseau isolé.

```bash
sudo ip netns add lab-a
sudo ip netns list
sudo ip netns exec lab-a ip -br link
sudo ip netns exec lab-a ip link set lo up
```

Une paire **veth** est un câble virtuel : chaque extrémité est une interface, et un paquet envoyé sur une extrémité arrive sur l'autre. Pour relier un namespace à l'hôte :

```bash
sudo ip link add veth-a type veth peer name veth-a-br
sudo ip link set veth-a netns lab-a
sudo ip link set veth-a-br up
sudo ip netns exec lab-a ip link set veth-a up
sudo ip netns exec lab-a ip addr add 10.10.0.1/24 dev veth-a
```

Les extrémités doivent être dans le même sous-réseau ou reliées par des routes. Si vous déplacez une interface dans un namespace, elle disparaît de la vue de l'hôte ; c'est normal. Pour entrer dans le namespace avec un shell, `sudo nsenter -t <pid> -n -m -u -i -p bash` ou `sudo ip netns exec lab-a bash`.

### 4.2.1 Ce que transporte réellement un veth

Une paire `veth` relie deux `net_device` par leur fonction de transmission : une trame déposée sur une extrémité est remise à l'autre comme si elle arrivait d'un câble, avec les mêmes règles L2 (adresse destination, VLAN, MTU). Les deux extrémités doivent être `UP` **et** avoir un carrier ; une extrémité `DOWN` coupe le lien même si l'autre est configurée. Les compteurs `ip -s link` sont indépendants à chaque bout : un paquet émis sur `veth-a` incrémente `TX` côté `veth-a` et `RX` côté `veth-a-br`, ce qui permet de localiser une perte avant ou après le pont. Un `veth` peut fonctionner en point à point sans bridge, ou être rattaché à un bridge par `master br0` ; le nom de l'interface n'a aucune incidence sur le routage.

Le namespace réseau isole aussi les sockets : un serveur qui écoute sur `0.0.0.0:8080` dans `ns-a` n'est pas joignable depuis l'hôte sans route ni adresse sur le lien correspondant. Un processus peut rester dans le namespace de montage de l'hôte tout en étant dans un namespace réseau différent ; l'identité se lit par l'inode de `/proc/<pid>/ns/net`, que `nsenter -n` utilise pour rattacher un shell à un conteneur.

## 4.3 Bridges, forwarding et tables de routage

Un **bridge Linux** est un commutateur logiciel de niveau 2 : il apprend les adresses MAC et commute les trames entre ses ports. Il peut aussi porter une adresse IP pour que l'hôte communique avec les namespaces qui y sont attachés. Les noms de ports et leurs états sont visibles dans `bridge link`, `bridge fdb show` et `ip -d link show br0`.

Le **forwarding** est désactivé par défaut par interface et globalement pour IPv4 (`net.ipv4.ip_forward=0`). Pour router entre deux interfaces, il faut l'activer, sur la machine de lab uniquement :

```bash
sudo sysctl -w net.ipv4.ip_forward=1
sudo sysctl -w net.ipv6.conf.all.forwarding=1
sudo sysctl -w net.ipv4.conf.all.rp_filter=2
```

`rp_filter` (reverse path filtering) vérifie que le paquet arrive par l'interface par laquelle la route de retour sortirait. En mode strict (`1`), un trafic asymétrique ou multi-homed est rejeté ; en mode lâche (`2`), la vérification porte sur l'existence d'une route de retour. Ne le désactivez pas sans comprendre pourquoi : il protège contre l'usurpation d'adresse.

La table `main` contient les routes ordinaires. `ip route get 10.10.0.5` demande au noyau quelle décision il prendrait pour cette destination, avec l'interface, la passerelle et l'adresse source. C'est la première commande à lancer quand une route semble mauvaise. Les **règles** (`ip rule`) choisissent une table selon la source, la destination, le marquage (`fwmark`) ou l'interface d'entrée ; `ip route show table all` montre toutes les tables. Ce mécanisme sert au multi-homing, aux VPN et au routage par politique.

```bash
ip route get 8.8.8.8
ip route show table all
ip rule show
ip -6 route get 2001:4860:4860::8888
```

**Pièges classiques** : une route par défaut vers une passerelle qui n'est pas dans le même sous-réseau est ignorée (`Nexthop has invalid gateway`) ; deux interfaces dans le même sous-réseau créent des routes ambiguës ; le forwarding activé sans NAT n'offre pas Internet aux namespaces ; un bridge sans port `UP` ne commute rien ; il faut vérifier les deux extrémités d'un `veth` (une extrémité `DOWN` suffit à tout bloquer).

### 4.3.1 Apprentissage du bridge, forwarding et règles de routage

Un bridge Linux apprend en observant les trames : à chaque trame reçue, il enregistre le couple adresse source/port dans sa **FDB** (`bridge fdb show`) avec un temps de vieillissement. Si la MAC destination est connue, la trame est envoyée sur le seul port concerné ; sinon elle est **inondée** vers tous les autres ports (unknown unicast flooding), de même que les diffusions. Le STP n'est pas actif par défaut sur un bridge Linux (`stp_state 0`) : une boucle de câbles peut donc créer une tempête de trames. Le bridge commute au L2 ; pour qu'il serve de passerelle, il porte une adresse IP et le noyau route les paquets qui lui sont destinés, ou qui traversent ses ports si `ip_forward` est actif.

Le chemin d'un paquet routé se décompose ainsi : décision de routage d'entrée, livraison locale si la destination est une adresse locale (table `local`, priorité 0), sinon transmission si `net.ipv4.ip_forward=1` et si la route de sortie existe, avec décrément du TTL. Les règles `ip rule` s'appliquent avant les tables : la règle 0 consulte `local`, la 32766 consulte `main`, la 32767 consulte `default` ; une règle `from 10.20.0.0/24 lookup 100` peut imposer une autre table pour une source donnée. `rp_filter=1` (strict) exige que la route de retour vers la source sorte par l'interface d'arrivée, `2` (lâche) vérifie seulement qu'une route de retour existe dans n'importe quelle interface, `0` désactive le contrôle. Sur un hôte multi-homed avec deux liens dans le même sous-réseau, le trafic retour peut emprunter le mauvais lien (asymétrie) : la strict reverse path le rejette et le client voit des réponses manquantes, alors que le `ping` sortant fonctionne.

## 4.4 TP 3 : Construire un réseau virtuel avec namespaces, veth et bridge

**Objectif** : créer deux conteneurs-namespaces reliés par un bridge, leur donner des adresses, tester le L2 et le routage, puis observer les ralentissements et les pannes.

1. Créez deux namespaces et le bridge :

```bash
sudo ip netns add ns-a
sudo ip netns add ns-b
sudo ip link add br-lab type bridge
sudo ip link set br-lab up
sudo ip addr add 10.10.0.254/24 dev br-lab
```

2. Créez deux paires `veth`, placez une extrémité dans chaque namespace, l'autre dans le bridge :

```bash
sudo ip link add veth-a type veth peer name veth-a-br
sudo ip link add veth-b type veth peer name veth-b-br
sudo ip link set veth-a netns ns-a
sudo ip link set veth-b netns ns-b
sudo ip link set veth-a-br master br-lab
sudo ip link set veth-b-br master br-lab
sudo ip link set veth-a-br up
sudo ip link set veth-b-br up
```

3. Configurez les interfaces internes, les adresses et les routes par défaut :

```bash
for ns in ns-a ns-b; do
  sudo ip netns exec "$ns" ip link set lo up
done
sudo ip netns exec ns-a ip addr add 10.10.0.1/24 dev veth-a
sudo ip netns exec ns-b ip addr add 10.10.0.2/24 dev veth-b
sudo ip netns exec ns-a ip link set veth-a up
sudo ip netns exec ns-b ip link set veth-b up
sudo ip netns exec ns-a ip route add default via 10.10.0.254
sudo ip netns exec ns-b ip route add default via 10.10.0.254
```

4. Vérifiez la connectivité et le chemin :

```bash
ip -br link
ip -br addr
bridge link
bridge fdb show br br-lab
sudo ip netns exec ns-a ip -br addr
sudo ip netns exec ns-a ip route get 10.10.0.2
sudo ip netns exec ns-a ping -c 3 10.10.0.2
sudo ip netns exec ns-a ping -c 3 10.10.0.254
sudo ip netns exec ns-a ping -c 3 -M do -s 1472 10.10.0.2
sudo ip netns exec ns-a ip neigh
```

5. **Observer une panne de forwarding et une panne de route**. Coupez une extrémité (`sudo ip link set veth-b-br down`) et observez `ping`/`ip neigh` ; remettez-la. Supprimez la route par défaut de `ns-a` (`sudo ip netns exec ns-a ip route del default`) et vérifiez que `ns-a` joint toujours `10.10.0.2` mais plus la passerelle ; remettez la route. Expliquez chaque symptôme avec `ip route get` et `ip neigh`.

6. **Routage entre deux sous-réseaux**. Ajoutez un troisième namespace `ns-r` avec deux paires `veth` : l'une dans un bridge `br-a` avec `ns-a` (par exemple `10.20.0.0/24`), l'autre dans un bridge `br-b` avec `ns-b` (`10.30.0.0/24`). Activez `ip_forward` dans `ns-r`, ajoutez les routes dans `ns-a`/`ns-b` et testez. Dessinez le chemin des paquets et indiquez où placer un pare-feu et un NAT (module 7).

7. Nettoyez dans l'ordre :

```bash
sudo ip netns del ns-a || true
sudo ip netns del ns-b || true
sudo ip netns del ns-r || true
sudo ip link del br-lab || true
sudo ip link del br-a || true
sudo ip link del br-b || true
```

**Critères de réussite** : les namespaces se joignent en L2 et via la passerelle ; vous savez expliquer pourquoi `ping` échoue quand un `veth` est `DOWN`, quand la route par défaut manque, quand la MTU est trop grande ou quand le forwarding est désactivé. Vous savez lire `bridge fdb`, `ip neigh`, `ip route get` et `ip -s link`.

## 4.5 Quiz

1. Pourquoi `ip -br link` peut-il afficher `DOWN` sur une interface alors qu'elle a une adresse IP ?
2. Quelle différence entre une route ajoutée par `ip route add` et le forwarding activé par `sysctl` ?
3. Un hôte a deux interfaces dans le même sous-réseau ; pourquoi cela peut-il créer des réponses asymétriques ?
4. Que signifie un voisin ARP `FAILED` ? Citez trois causes.
5. Pourquoi un bridge Linux a-t-il besoin d'une adresse IP pour être une passerelle, alors qu'un switch physique n'en a pas besoin pour commuter ?

<details>
<summary>Réponses</summary>

1. Une interface `DOWN` peut conserver ses adresses mais ne transmet pas de paquets. L'adresse IP est une configuration, pas une preuve d'état opérationnel ; il faut vérifier `UP` et `LOWER_UP`.
2. Une route indique où envoyer un paquet pour une destination ; le forwarding autorise le noyau à **recevoir** un paquet destiné à une autre machine et à le retransmettre. Les deux sont nécessaires pour router.
3. Les réponses peuvent sortir par une interface différente de celle où la requête est arrivée ; le client ou `rp_filter` peut rejeter la réponse, et les tables ARP peuvent se mélanger.
4. Que la résolution d'adresse L2 n'a pas abouti : mauvais sous-réseau, VLAN absent, interface opposée `DOWN`, filtrage ARP/ND, ou voisin inexistant.
5. Un switch physique commute des trames sans les router ; le bridge Linux peut commuter **et** router. Pour router, il lui faut une adresse IP dans le sous-réseau et des routes ; pour commuter seulement, aucun IP n'est requis.

</details>

> **À retenir**
>
> - **`ip route get`** dit exactement ce que le noyau va faire ; vérifiez les deux extrémités d'un `veth` et l'état `UP`/`LOWER_UP`.
> - **Namespaces + veth + bridge** reproduisent un réseau de conteneurs sur une seule machine ; le forwarding et les routes par défaut sont deux réglages distincts.
> - **MTU, ARP/ND et `rp_filter`** sont les causes fréquentes de pannes « invisibles » ; mesurez avant de changer une route.
<!-- DETAIL:FIN -->
