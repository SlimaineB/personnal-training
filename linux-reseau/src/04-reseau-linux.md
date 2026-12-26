# Module 4 — Réseau Linux : interfaces, namespaces, veth, bridges et routes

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

## 4.4 TP 3 — Construire un réseau virtuel avec namespaces, veth et bridge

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
