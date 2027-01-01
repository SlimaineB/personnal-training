# Module 7 : Pare-feu, NAT, conntrack et nftables

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Un pare-feu Linux moderne combine trois idées : des points d'accrochage dans le trajet des paquets, un suivi d'état des connexions et un langage déclaratif pour exprimer les décisions. Netfilter fournit le cadre, conntrack mémorise les flux et nftables permet d'écrire des règles lisibles, atomiques et efficaces. Ce chapitre montre comment lire un ruleset réel, comprendre pourquoi une règle ne s'applique pas au bon moment, et diagnostiquer un flux bloqué sans vider toutes les règles.

## 2. L'intuition

> **À retenir** : Netfilter place des hooks, nftables exprime des tables, chaînes et verdicts, et conntrack suit les flux pour le retour et le NAT. Un `accept` n'arrête pas les autres chaînes, un DNAT exige le forwarding et une route de retour, et une table conntrack pleine bloque avant les règles. Ne videz jamais le ruleset en production : ajoutez, testez et remplacez atomiquement.

## 3. La construction mentale

![Carte du chapitre : Module 7 : Pare-feu, NAT, conntrack et nftables](assets/parcours/07-pare-feu-nftables.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **7.1 Netfilter et nftables : hooks, tables, chaînes et verdicts**
- **7.2 Conntrack : états, timeouts et dimensionnement**
- **7.3 NAT source, destination et port forwarding**
- **7.4 Écrire un ruleset sûr et diagnostiquer un flux bloqué**
- **7.5 Pièges et méthode du pare-feu**

## 4. Le mécanisme réel

### 7.1 Netfilter et nftables : hooks, tables, chaînes et verdicts

**Netfilter** est le cadre du noyau qui place des points d'accrochage, les **hooks**, sur le chemin d'un paquet. Cinq hooks structurent tout : `prerouting` après réception et avant la décision de routage, `input` pour un paquet destiné à la machine locale, `forward` pour un paquet routé vers une autre machine, `output` pour un paquet produit localement et `postrouting` après routage avant émission. Un paquet entrant traverse donc `prerouting`, puis `input` ou `forward`, puis éventuellement `postrouting` ; un paquet local traverse `output` puis `postrouting`.

**nftables** remplace les anciens outils `iptables`, `ip6tables`, `arptables` et `ebtables` par une syntaxe unique. Une **table** regroupe des chaînes dans une famille (`ip`, `ip6`, `inet` pour les deux, `bridge`, `netdev`). Une **chaîne** possède un hook et une priorité, ou est appelée par une autre chaîne. Les règles sont évaluées dans l'ordre et se terminent par un **verdict** : `accept`, `drop`, `reject`, `jump`, `return` ou `goto`. Un point essentiel est souvent mal compris : un `accept` termine la chaîne courante mais n'arrête pas le parcours des autres chaînes du même hook ; seule une politique `drop` ou un `drop` explicite rejette définitivement.

Les priorités numériques ordonnent les chaînes d'un même hook : `raw` (-300), `conntrack` (-200), `mangle` (-150), `dstnat` (-100), `filter` (0), `security` (50), `srcnat` (100). C'est pourquoi une règle de filtrage placée avant le DNAT voit l'adresse de destination d'origine, tandis qu'une règle placée après voit l'adresse traduite. `nft list ruleset` montre les règles réellement chargées, `nft list tables` la liste des tables, et `nft -a list chain inet filter input` affiche les handles utiles pour modifier une règle précise.

L'**atomicité** est un atout majeur : `nft -f fichier.nft` charge tout le fichier comme une transaction unique. Si une ligne échoue, l'ancien ruleset reste actif, ce qui évite un état intermédiaire dangereux. En revanche, un `flush ruleset` placé dans le fichier peut tout effacer si la suite est incomplète. En production, préférez une table dédiée que vous remplacez entièrement, ou une transaction qui construit la nouvelle table avant de supprimer l'ancienne. Les **sets** (ensembles d'adresses ou de ports) sont indexés efficacement et se mettent à jour sans réécrire tout le ruleset ; les **maps** associent une clé à une valeur ou à un verdict, utiles pour les listes noires ou les décisions par source. Les compteurs et les journaux avec `limit rate` évitent de saturer les logs, et `meta nftrace set 1` avec `nft monitor trace` permet de suivre un paquet dans les règles.

### 7.2 Conntrack : états, timeouts et dimensionnement

**conntrack** est la table du noyau qui suit les connexions : elle associe les paquets à un flux et mémorise les tuples original et traduit, l'état et des compteurs. Les états exposés par `ct state` sont `new` (premier paquet d'un flux), `established` (flux vu dans les deux sens), `related` (flux associé, comme une erreur ICMP ou une connexion de données FTP), `invalid` (paquet incohérent ou hors fenêtre) et `untracked` (paquet explicitement non suivi). Une règle qui autorise `established,related` laisse revenir les réponses d'un flux sortant sans ouvrir de port entrant, mais elle ne remplace pas une règle `new` explicite pour les flux initiés de l'extérieur.

Les timeouts par défaut sont généreux et parfois surprenants : `nf_conntrack_tcp_timeout_established` vaut souvent 432 000 secondes, soit cinq jours, tandis que `close` est à 10 secondes, `syn_sent` à 120 secondes, UDP à 30 secondes (120 pour un flux bidirectionnel) et ICMP à 30 secondes. Un serveur qui reçoit beaucoup de connexions courtes ou de scans conserve donc des entrées longtemps après la fin applicative. La table a une capacité `nf_conntrack_max`, souvent 262 144 sur une machine récente, et chaque entrée coûte quelques centaines d'octets : un million d'entrées représente plusieurs centaines de mégaoctets.

Quand la table est pleine, le noyau **drop** les nouveaux paquets avant même d'évaluer les règles nftables et journalise `table full, dropping packet`. Les compteurs `conntrack -S` (`insert_failed`, `early_drop`, `drop`) qui augmentent sont une alerte plus fiable que le débit. L'asymétrie est l'autre piège : si la réponse ne repasse pas par la machine qui a vu la connexion, conntrack ne peut pas appliquer la traduction inverse et le retour peut être rejeté. En multi-homing, utilisez des marques, des règles de routage cohérentes ou évitez le NAT asymétrique. Pour les flux sans état qui n'ont pas besoin de suivi (DNS récursif interne, load balancer transparent), `notrack` ou la famille `raw` réduisent le coût ; pour tout flux NAT, conntrack reste indispensable.

L'analogie du standard téléphonique est utile : conntrack tient un registre des conversations en cours, avec les numéros d'origine et de sortie. Si un appel arrive par une autre ligne que celle enregistrée au retour, le standard ne reconnaît pas la conversation. `conntrack -L` affiche les entrées, `conntrack -S` les statistiques, et `conntrack -D` supprime des entrées, une opération qui casse les flux concernés et doit rester ciblée et planifiée.

### 7.3 NAT source, destination et port forwarding

Le **NAT** (Network Address Translation) réécrit des adresses, et parfois des ports, en s'appuyant sur conntrack. Le **SNAT** modifie l'adresse source à la sortie, dans `postrouting` ou `output` ; **masquerade** choisit dynamiquement l'adresse de l'interface de sortie, ce qui convient quand l'adresse publique change. Le **DNAT** modifie la destination à l'entrée, dans `prerouting`, et permet de publier un service interne ou de faire du port forwarding. Le suivi de connexion applique automatiquement la traduction inverse dans l'autre sens, si bien que le retour retrouve le client d'origine.

Un exemple courant : un réseau interne en `10.10.0.0/24` sort par `eth0` avec `masquerade`, et un service SSH interne en `10.10.0.10:22` est publié sur le port `2222` de l'hôte. La chaîne `postrouting` traduit la source des paquets sortants, tandis qu'une chaîne `prerouting` traduit la destination `eth0:2222` vers `10.10.0.10:22`. Le DNAT seul ne suffit pas : il faut que la machine route vers la destination réelle, que la chaîne `forward` autorise le flux, et que le retour soit routé correctement. Si le serveur interne renvoie directement au client sans passer par le routeur NAT, conntrack ne voit jamais la réponse et la connexion reste bloquée.

Le **hairpin NAT** concerne un client interne qui accède au service via l'adresse publique : le retour doit aussi passer par le routeur NAT, ce qui demande souvent une règle supplémentaire de SNAT pour forcer le chemin. Les règles de NAT s'appliquent une seule fois par flux, à la création de l'entrée conntrack ; modifier le ruleset ne change donc pas la traduction des flux existants, et `conntrack -D` casse les sessions actives. `masquerade` alloue un port source dans la plage des ports éphémères et peut changer de port en cas de collision de tuple ; `snat to <ip>` fige l'adresse pour satisfaire une allowlist distante, mais échoue si l'adresse ou l'interface change.

En IPv6, le NAT est généralement évité au profit de préfixes routés ; NPTv6 existe pour traduire un préfixe, mais il ne résout pas le problème de routage. En IPv4, gardez les règles NAT dans des chaînes distinctes du filtrage pour la lisibilité et l'audit. Le diagnostic d'un NAT bloqué suit toujours le même ordre : la règle s'applique-t-elle dans le bon hook et avec la bonne priorité ? Le paquet arrive-t-il avec les bonnes adresses source et destination ? Le forwarding est-il actif ? La route de retour existe-t-elle ? conntrack a-t-il bien vu le flux dans les deux sens ?

### 7.4 Écrire un ruleset sûr et diagnostiquer un flux bloqué

Un ruleset de base commence par une politique par défaut restrictive et des autorisations explicites. La boucle locale est acceptée, le trafic `established,related` est accepté, l'état `invalid` est rejeté, puis viennent les services nécessaires avec des sources précises et un ensemble d'administration. Un exemple court, à adapter et à tester en laboratoire :

```nft
table inet mon_filtre {
  set admin_nets { type ipv4_addr; flags interval; elements = { 10.0.0.0/8, 192.168.10.0/24 } }
  chain input {
    type filter hook input priority filter; policy drop;
    iifname "lo" accept
    ct state established,related accept
    ct state invalid drop
    ip saddr @admin_nets tcp dport 22 accept
    meta l4proto icmp accept
  }
}
```

Ce ruleset illustre plusieurs bonnes pratiques : une table dédiée, un ensemble pour les sources d'administration, une politique `drop`, et des règles lisibles. Il reste incomplet pour un serveur réel : il faut autoriser les services applicatifs, limiter les ICMP nécessaires (fragmentation, découverte de chemin) et journaliser avec parcimonie. Un `log` sans limite ou un `reject` sur un flux sensible complique le diagnostic ; préférez `drop` sur les flux externes non sollicités et un `reject` sur les flux internes où l'on veut un retour immédiat.

L'application à chaud doit être réversible. Avant de charger un nouveau ruleset, vérifiez-le avec `nft -c -f fichier.nft` si la version le permet, gardez une session de secours ouverte, et n'utilisez jamais `flush ruleset` sur une machine distante sans plan de retour. En cas de doute, créez une table temporaire, testez le flux depuis une autre machine, puis basculez. Les tables créées par Docker, Kubernetes, Cilium, libvirt ou fail2ban doivent être identifiées avant toute modification : un nettoyage global casse l'orchestration.

Pour diagnostiquer un flux bloqué, suivez le paquet : `ss -lntp` confirme l'écoute, `ip route get` confirme la route, `nft list ruleset` montre les règles, `ct state` dans une règle de trace montre l'état, `nft monitor trace` suit la décision, `tcpdump` montre ce qui arrive réellement, et `conntrack -L` montre le flux suivi. Un `SYN` qui arrive mais aucune réponse locale oriente vers un `drop` dans `input` ou un service absent ; un `SYN` qui n'arrive pas oriente vers le routage, le pare-feu amont ou le NAT. Un `RST` immédiat peut venir d'un `reject` ou d'un port fermé.

| Symptôme | Vérification | Cause probable |
|---|---|---|
| `SYN` sans réponse | `tcpdump`, `nft list ruleset` | `drop`, route, NAT |
| `RST` immédiat | `ss`, règle `reject` | Port fermé ou rejet explicite |
| Flux sortant sans retour | `conntrack -L`, `rp_filter` | Asymétrie ou NAT incomplet |
| Connexions qui échouent en masse | `conntrack -S`, `dmesg` | Table conntrack pleine |
| Nouveau service inaccessible | `nft list ruleset`, politique | Règle `new` manquante |

### 7.5 Pièges et méthode du pare-feu

Le premier piège est de croire qu'un `accept` dans une chaîne annule un `drop` dans une autre chaîne du même hook : ce n'est pas le cas, seule la politique ou un verdict final décide. Le deuxième est d'oublier `ct state established,related` pour le retour, puis d'ouvrir trop de ports pour compenser. Le troisième est de confondre `masquerade`, `snat` et `dnat` : la première suit l'adresse de l'interface, la deuxième fige une adresse, et la troisième change la destination. Le quatrième est de modifier les règles sans tenir compte des flux déjà établis et des entrées conntrack. Enfin, un `flush ruleset` en production peut couper l'accès d'administration et effacer des compteurs utiles au diagnostic.

Une méthode fiable consiste à partir d'un besoin écrit noir sur blanc : quelles sources, quelles destinations, quels ports, dans quel sens ? On traduit ce besoin en règles dans les bonnes chaînes, on teste avec un flux réel depuis une source autorisée et une source refusée, on vérifie les compteurs et on journalise seulement les rejets utiles. Les règles doivent être versionnées, relues et testées avant application. Un pare-feu n'est pas un objectif en soi : c'est une politique explicite qui doit rester compréhensible par la personne qui répondra à l'incident.

## 5. L'application

**Objectifs du chapitre**

- Comprendre le chemin d'un paquet dans netfilter : hooks, priorités, tables et chaînes.
- Écrire un ensemble de règles `nftables` lisible, atomique et filtrable (`inet`), avec compteurs.
- Maîtriser `ct state` (`established`, `new`, `related`, `invalid`) et le NAT source/destination.
- Diagnostiquer un flux bloqué sans vider le ruleset de production.

**Mise en pratique guidée**

- **7.4 TP 5 : Filtrer et NATer un réseau de namespaces** — router deux réseaux de namespaces, n'autoriser que le nécessaire et vérifier le NAT.

## 6. La vérification

1. Pourquoi une règle `accept` dans une chaîne `input` n'empêche-t-elle pas une autre chaîne du même hook de bloquer le paquet ?
2. À quoi sert `ct state established,related accept` ? Pourquoi ne dispense-t-il pas d'une règle pour le trafic `new` ?
3. Pourquoi le DNAT seul ne rend-il pas un service accessible depuis une autre machine ?
4. Quelle différence entre `masquerade` et `snat to <ip>` ?
5. Pourquoi `conntrack -L` peut-il montrer des flux qui ne correspondent plus à des connexions applicatives actives ?

<details>
<summary>Réponses</summary>

1. Parce que les chaînes d'un même hook s'exécutent toutes dans l'ordre de priorité ; `accept` termine la chaîne courante mais continue le parcours, sauf verdict final ou politique. Pour arrêter immédiatement, on utilise un verdict adapté ou on structure les chaînes pour que le `drop` ne s'applique pas.
2. Il autorise les paquets de retour d'une connexion déjà vue et les erreurs associées, ce qui est indispensable pour un pare-feu à politique `drop`. Il ne couvre pas le premier paquet d'une nouvelle connexion, qui doit être explicitement autorisé sinon elle ne sera jamais créée.
3. Parce que le paquet réécrit doit être routé vers la destination réelle, traverser `forward` et que le retour doit être routé et filtré ; sans ces étapes, le service reste injoignable. Le DNAT ne fait que réécrire la destination à l'entrée.
4. `snat to <ip>` fixe l'adresse source à une IP précise ; `masquerade` utilise l'adresse de l'interface de sortie et convient aux IP dynamiques (PPP, DHCP), avec un peu plus de surcoût.
5. Parce que conntrack conserve des entrées selon des timeouts (TCP `TIME_WAIT`, UDP, ICMP) même après la fin de l'application, et peut garder des flux expirés ou orphelins jusqu'à leur purge.

</details>

> **À retenir**
>
> - **Politique `drop` + `established,related` + règles `new` explicites** : la base d'un filtrage lisible.
> - **NAT = conntrack** : vérifiez `prerouting`/`postrouting`, le routage et le retour ; `masquerade` pour les IP dynamiques.
> - **Ne videz jamais le ruleset en production** : isolez vos tables, appliquez de façon atomique et lisez les compteurs.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Comprendre le chemin d'un paquet dans netfilter : hooks, priorités, tables et chaînes.
> - Écrire un ensemble de règles `nftables` lisible, atomique et filtrable (`inet`), avec compteurs.
> - Maîtriser `ct state` (`established`, `new`, `related`, `invalid`) et le NAT source/destination.
> - Diagnostiquer un flux bloqué sans vider le ruleset de production.

**Durée** : 4 h 30 · **Prérequis** : modules 4 et 5 · **TP associé** : TP 5.

## 7.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 4 et 5, savoir lire une adresse IP, un port, une route et l'état d'une socket ; les hooks netfilter et conntrack sont introduits ci-dessous.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Netfilter / hook | Points d'accrochage du noyau sur le chemin d'un paquet (prerouting, input, forward, output, postrouting) | Détermine à quel moment et sur quel trafic une règle s'applique |
| nftables | Langage et outil pour programmer tables, chaînes et règles | Permet un ruleset atomique, lisible et sans chevauchement de plusieurs outils |
| Table / chaîne / règle | Groupe de chaînes / suite ordonnée de règles rattachée à un hook et une priorité / condition + verdict | Une règle dans la mauvaise chaîne ou trop tôt dans l'ordre ne protège rien |
| Verdict | Décision finale ou intermédiaire : `accept`, `drop`, `reject`, `jump`, `return` | `drop` silencieux vs `reject` (RST/ICMP) change le diagnostic et le ressenti client |
| Priorité | Ordre d'exécution des chaînes sur un même hook | Une chaîne `drop` traitée avant une chaîne d'acceptation gagne |
| Conntrack / `ct state` | Table des connexions suivi par le noyau : `new`, `established`, `related`, `invalid` | Autoriser `established,related` couvre le retour ; le trafic `new` doit être explicitement permis |
| NAT source / `masquerade` | Réécrit l'adresse source à la sortie | Permet à un réseau privé de sortir ; `masquerade` suit l'adresse dynamique de l'interface |
| DNAT / port forwarding | Réécrit la destination vers un service interne | Ne suffit pas si le retour, la route ou le forwarding ne sont pas autorisés |
| Ensemble (`set`) / map | Liste ou table de correspondance évaluée efficacement | Utile pour de grandes listes d'adresses/ports ; à maintenir et versionner |
| Flush atomique | Remplacement complet du ruleset en une transaction | Évite une fenêtre où le serveur n'a plus aucune règle ou se coupe de l'admin |
| `rp_filter` / routage asymétrique | Filtre de chemin inverse / retour par un autre chemin que l'aller | Peut rejeter du trafic légitime multi-homed ou NATé |
| Politique par défaut | Verdict appliqué quand aucune règle ne correspond | Une politique `drop` est la base d'un filtrage sûr |

### Schéma : hooks et traversée d'un paquet routé

```text
entrée réseau -> prerouting -> [routage] -> input -> processus local
                                |
                                +-> forward -> postrouting -> sortie réseau
processus local -> output -> [routage] -> postrouting -> sortie réseau

NAT source (masquerade) : postrouting
NAT destination           : prerouting / output
conntrack                 : suit le flux avant les règles ; le retour est "established"
```

> **En production / hedge fund** : Le ruleset est versionné et appliqué atomiquement, avec une politique par défaut `drop`, des règles explicites pour les flux métier et un accès de management protégé par une règle et une source précises. Les compteurs et logs limités (rate limit) servent au diagnostic sans saturer le disque ou noyer les journaux. Conntrack est dimensionné et surveillé : une table pleine fait perdre des paquets valides et peut couper les sessions de trading.
>
> **Erreur de débutant** : Faire `flush ruleset` sur une session SSH de production, croire qu'un `accept` dans `input` empêche une autre chaîne de `drop` sur le même hook, ou oublier `established,related` pour le retour. Ajouter un `log` sans limite ou un `reject` sur un flux sensible complique aussi l'incident.
>
> **À savoir expliquer** : L'ordre des hooks et des chaînes, pourquoi `ct state established,related` est indispensable mais ne remplace pas une règle `new`, la différence entre `masquerade`, `snat` et `dnat`, et comment diagnostiquer un flux bloqué sans vider le ruleset. Expliquez aussi l'effet d'un paquet asymétrique et de `rp_filter`.

**Netfilter** est le cadre du noyau qui place des points d'accrochage (hooks) sur le chemin d'un paquet : entrée, forwarding, sortie, pré et post-routage. **nftables** est le langage et l'outil qui programment ces hooks sous forme de tables, chaînes et règles. Une table regroupe des chaînes ; une chaîne a un type (filter, nat, route), un hook et une priorité ; les règles sont évaluées dans l'ordre et peuvent accepter, rejeter, abandonner ou sauter vers une autre chaîne. Un paquet peut traverser plusieurs hooks et plusieurs chaînes.

Le suivi de connexion (**conntrack**) enregistre l'état des flux (nouveau, établi, lié, invalide) et permet des règles stateful : autoriser les réponses d'une connexion sortante sans ouvrir tous les ports. **NAT** source réécrit l'adresse de sortie (masquerade), NAT destination redirige vers un service interne, et le port forwarding combine les deux. Le NAT dépend de conntrack et de l'ordre des hooks : une règle mal placée ou un paquet asymétrique peut casser une connexion.

Un pare-feu utile combine une politique par défaut restrictive, des règles explicites pour les services nécessaires, du rate limiting, de la journalisation et une procédure de test. Les tables et ensembles nftables permettent de traiter de grands ensembles d'adresses ou de ports efficacement, mais la lisibilité et la réversibilité comptent : une règle appliquée à chaud peut couper l'accès d'administration. Le module montre comment lire les règles réellement chargées, suivre conntrack et diagnostiquer un paquet bloqué sans désactiver tout le filtrage.

## 7.1 Netfilter et nftables : le modèle

Netfilter est le cadre du noyau qui place des points d'accroche (**hooks**) sur le chemin des paquets :

| Hook | Moment | Cas typique |
|---|---|---|
| `prerouting` | après réception, avant la décision de routage | DNAT, marquage, filtrage d'entrée brut |
| `input` | paquet destiné à la machine locale | filtrer les services exposés |
| `forward` | paquet routé vers une autre machine | filtrer le transit entre zones |
| `output` | paquet produit par la machine | filtrer le trafic sortant |
| `postrouting` | après routage, avant émission | SNAT/masquerade, QoS |

`nftables` remplace `iptables`/`ip6tables`/`arptables`/`ebtables` par une unique syntaxe. Il utilise des **tables** (famille `ip`, `ip6`, `inet` pour IPv4+IPv6, `bridge`, `netdev`), des **chaînes** avec un hook et une priorité (`priority filter`, `mangle`, `srcnat`, `dstnat` ou un entier), et des **expressions** déclaratives. Un paquet traverse toutes les chaînes du même hook dans l'ordre de priorité. Un `accept` dans une chaîne n'arrête pas les autres chaînes du même hook ; seule la politique ou un verdict final décide.

```bash
sudo nft list ruleset
sudo nft list tables
sudo nft -a list chain inet filter input
```

Écrire un fichier `.nft` et l'appliquer avec `nft -f` est **atomique** : soit toutes les commandes passent, soit aucune. Utilisez `flush ruleset` uniquement dans un namespace ou une machine de lab ; en production, créez ou remplacez une table dédiée (`table inet mon_filtre`) et évitez de mélanger des règles `iptables-nft` et `nftables` sans inventaire. Les tables créées par Docker, Kubernetes/Cilium, libvirt ou fail2ban doivent être identifiées avant toute modification.

Un ensemble `nft` de base :

```nft
table inet filter {
  set admin_nets { type ipv4_addr; flags interval; elements = { 10.0.0.0/8, 192.168.10.0/24 } }
  chain input {
    type filter hook input priority filter; policy drop;
    iifname "lo" accept
    ct state established,related accept
    ct state invalid drop
    ip saddr @admin_nets tcp dport 22 accept
    meta l4proto icmp accept
    counter comment "drops input"
  }
}
```

Les **sets** (listes, intervalles, adresses) sont indexés en O(1) ou logarithmique et se mettent à jour sans réécrire tout le ruleset (`nft add element ...`). Les **maps** et **verdict maps** associent une clé à une valeur ou à une décision (`accept`, `drop`, `jump`), utiles pour les listes noires ou les tables de routage par source. Les **compteurs** et le logging avec `limit rate` évitent de saturer les journaux. `nft monitor trace` et `meta nftrace set 1` dans une règle permettent de tracer un paquet.

### 7.1.1 Ordre réel des hooks, verdicts et atomicité

Les priorités numériques fixent l'ordre dans un même hook : `raw` (-300), `conntrack` (-200), `mangle` (-150), `dstnat` (-100), `filter` (0), `security` (50), `srcnat` (100). Un paquet entrant traverse ainsi `prerouting` (où conntrack le suit et où le DNAT peut réécrire la destination), puis la décision de routage choisit `input` s'il est local ou `forward` s'il transite, avant de finir en `postrouting` pour un éventuel SNAT. Un paquet généré localement passe par `output` puis `postrouting` ; conntrack voit aussi ce flux dans `output`. Comprendre cet ordre explique pourquoi une règle de filtrage placée avant le DNAT voit l'adresse d'origine, tandis qu'une règle placée après voit l'adresse traduite selon la chaîne concernée.

Un verdict `accept` termine la chaîne courante mais ne stoppe pas le parcours des autres chaînes du même hook ni des hooks suivants : seule une politique `drop` en fin de chaîne ou un `drop` explicite rejette définitivement. `nft -f` charge un fichier comme une transaction unique identifiée par une génération : si une ligne échoue, l'ancien ruleset reste actif, ce qui évite un état intermédiaire ; à l'inverse, `flush ruleset` dans la même transaction peut tout effacer si le fichier est incomplet. En production, créez une table dédiée et remplacez-la (`add table` puis `delete table` dans un fichier atomique) plutôt que de vider l'ensemble. La famille `inet` compile les règles pour IPv4 et IPv6, mais un `ip saddr` reste spécifique à IPv4 ; utilisez `meta nfproto ipv4` ou des expressions adaptées pour un filtrage réellement bi-stack.

## 7.2 Conntrack et états

`conntrack` suit les connexions et permet à `ct state` d'être efficace : une règle qui n'autorise que `established,related` laisse revenir les réponses sans ouvrir de port. Les états :

- `new` : premier paquet d'une connexion (SYN TCP, premier UDP/ICMP) ;
- `established` : connexion vue dans les deux sens ;
- `related` : connexion associée (ICMP d'erreur, FTP, etc.) ;
- `invalid` : paquet qui ne correspond à aucune entrée valide (souvent malformé ou hors fenêtre) ;
- `untracked` : paquet explicitement non suivi (`raw`/`notrack`).

La table de conntrack a une taille (`nf_conntrack_max`) et expire les entrées (`nf_conntrack_tcp_timeout_*`). Une table pleine fait chuter des paquets **avant** vos règles de filtrage : surveillez `conntrack -S` et `dmesg`. Les règles NAT créent des entrées conntrack ; un `drop` dans `forward` pour les paquets `invalid` évite de propager des paquets incohérents.

```bash
sudo conntrack -L 2>/dev/null | head
sudo conntrack -S 2>/dev/null | head
sysctl net.netfilter.nf_conntrack_max 2>/dev/null
```

**Asymétrie** : si la réponse ne repasse pas par la machine qui a vu la connexion, conntrack ne peut pas rétablir le NAT et le `forward` peut la rejeter. En multi-homing, utilisez des marques (`ct mark`, `meta mark`), des règles de routage ou évitez le NAT asymétrique.

### 7.2.1 Taille, timeouts et coût mémoire de conntrack

Une entrée conntrack est indexée par le tuple de la connexion (adresses, protocoles, ports, zone) et stockée dans une table de hachage ; elle contient les tuples original et traduit, l'état, les compteurs et des marqueurs. Les timeouts par défaut sont généreux : `nf_conntrack_tcp_timeout_established` vaut souvent 432 000 s (5 jours), `close` 10 s, `syn_sent` 120 s, `udp` 30 s (120 s pour un flux UDP bidirectionnel), `icmp` 30 s. Un serveur qui voit beaucoup de connexions courtes ou de scans garde donc des entrées longtemps alors que l'application a fini ; dimensionnez ces timeouts selon le trafic réel.

La table a une capacité `nf_conntrack_max` (souvent 262 144 sur une machine récente) et un nombre de buckets (`hashsize`) ; quand elle est pleine, le noyau **drop** les paquets nouveaux avant même d'atteindre vos règles nftables et journalise `table full, dropping packet`. `conntrack -S` expose `insert_failed`, `early_drop` et `drop` : ces compteurs qui montent sont une alerte plus fiable que le débit. Chaque entrée coûte quelques centaines d'octets : un million d'entrées représente plusieurs centaines de Mio, à arbitrer avec la RAM. Pour les flux sans état (DNS récursif interne, load balancer en mode transparent), `notrack` évite le coût ; pour les flux à NAT, conntrack reste indispensable.

## 7.3 NAT source, destination et port forwarding

Le **SNAT** réécrit l'adresse source à la sortie (`postrouting` ou `output`) ; `masquerade` choisit dynamiquement l'adresse de l'interface de sortie, utile quand l'IP publique change. Le **DNAT** réécrit la destination à l'entrée (`prerouting`), typiquement pour publier un service ou faire du port forwarding. Le suivi conntrack inverse automatiquement la réécriture dans l'autre sens.

```nft
table inet nat {
  chain postrouting {
    type nat hook postrouting priority srcnat; policy accept;
    oifname "eth0" ip saddr 10.10.0.0/24 masquerade
  }
  chain prerouting {
    type nat hook prerouting priority dstnat; policy accept;
    iifname "eth0" tcp dport 2222 dnat ip to 10.10.0.10:22
    iifname "eth0" tcp dport 8080 dnat ip to 10.10.0.20:80
  }
}
```

Le DNAT seul ne suffit pas : il faut que la machine route vers la destination réelle, que le `forward` l'autorise et que le retour soit routé correctement. Le **hairpin NAT** (un client interne qui accède au service via l'IP publique) exige souvent une règle supplémentaire de SNAT. Les règles de NAT s'appliquent une seule fois par flux, à la création de l'entrée conntrack ; modifier une règle ne casse pas forcément les flux existants (voir `conntrack -D` avec prudence).

### 7.3.1 Réécriture, ports et cas limites du NAT

Quand une règle NAT s'applique, le noyau réécrit l'adresse et parfois le port, ajuste les sommes de contrôle IP/TCP/UDP de façon incrémentale et mémorise la correspondance dans l'entrée conntrack ; au retour, il applique la traduction inverse avant que le paquet n'atteigne le routage ou le filtrage local. Le premier paquet d'un flux crée la correspondance : c'est pourquoi une règle `ct state new` dans une chaîne NAT ne voit ensuite plus les paquets `established`, et pourquoi modifier le ruleset laisse les flux existants sur leur ancienne traduction. `conntrack -D` casse donc les flux actifs ; préférez une purge ciblée et planifiée.

`masquerade` choisit l'adresse de l'interface de sortie et alloue un port source dans la plage des ports éphémères ; en cas de collision de tuple, le noyau essaie un autre port. `snat to <ip>` fige l'adresse, utile quand la sortie doit être stable (allowlist distante), mais échoue si l'interface ou l'adresse change. Un retour mal routé est le piège principal : avec un DNAT vers un serveur interne, le serveur doit renvoyer sa réponse via le routeur NAT, sinon conntrack ne voit jamais le paquet retour et la connexion reste bloquée. Le hairpin ajoute un SNAT pour forcer ce retour par le routeur et éviter que le serveur réponde directement au client interne. En IPv6, le NAT est généralement évité au profit de préfixes routés et de NPTv6 pour la traduction de préfixe ; en IPv4, gardez la table NAT dans une chaîne `prerouting`/`postrouting` distincte du filtrage pour la lisibilité.

## 7.4 TP 5 : Filtrer et NATer un réseau de namespaces

**Objectif** : router deux réseaux de namespaces, n'autoriser que le nécessaire et vérifier le NAT.

1. Créez trois namespaces et deux paires `veth` :

```bash
sudo ip netns add ns-client
sudo ip netns add ns-router
sudo ip netns add ns-server
sudo ip link add veth-c type veth peer name veth-c-r
sudo ip link add veth-s type veth peer name veth-s-r
sudo ip link set veth-c netns ns-client
sudo ip link set veth-c-r netns ns-router
sudo ip link set veth-s netns ns-server
sudo ip link set veth-s-r netns ns-router
```

2. Configurez les adresses, les routes et le forwarding dans le routeur uniquement :

```bash
sudo ip netns exec ns-client ip link set lo up
sudo ip netns exec ns-client ip addr add 10.10.1.2/24 dev veth-c
sudo ip netns exec ns-client ip link set veth-c up
sudo ip netns exec ns-client ip route add default via 10.10.1.1

sudo ip netns exec ns-server ip link set lo up
sudo ip netns exec ns-server ip addr add 10.10.2.2/24 dev veth-s
sudo ip netns exec ns-server ip link set veth-s up
sudo ip netns exec ns-server ip route add default via 10.10.2.1

sudo ip netns exec ns-router ip link set lo up
sudo ip netns exec ns-router ip addr add 10.10.1.1/24 dev veth-c-r
sudo ip netns exec ns-router ip addr add 10.10.2.1/24 dev veth-s-r
sudo ip netns exec ns-router ip link set veth-c-r up
sudo ip netns exec ns-router ip link set veth-s-r up
sudo ip netns exec ns-router sysctl -w net.ipv4.ip_forward=1
sudo ip netns exec ns-router sysctl -w net.ipv4.conf.all.rp_filter=2
```

3. Lancez un serveur HTTP dans `ns-server` :

```bash
sudo ip netns exec ns-server python3 -m http.server 8080 --bind 0.0.0.0 >/tmp/http-lab.log 2>&1 &
SERVER_PID=$!
sleep 1
```

4. Écrivez le ruleset suivant dans `/tmp/lab.nft` et chargez-le **dans `ns-router`** :

```nft
flush ruleset

table inet lab {
  chain input {
    type filter hook input priority filter; policy drop;
    iifname "lo" accept
    ct state established,related accept
    ip protocol icmp accept
  }

  chain forward {
    type filter hook forward priority filter; policy drop;
    ct state established,related accept
    ip saddr 10.10.1.2 ip daddr 10.10.2.2 tcp dport 8080 ct state new accept
    ip protocol icmp accept
    counter comment "forward drops"
  }

  chain output {
    type filter hook output priority filter; policy accept;
  }

  chain postrouting {
    type nat hook postrouting priority srcnat; policy accept;
    ip saddr 10.10.1.0/24 oifname "veth-s-r" masquerade
  }
}
```

```bash
sudo ip netns exec ns-router nft -f /tmp/lab.nft
sudo ip netns exec ns-router nft list ruleset
```

5. Testez depuis `ns-client` :

```bash
sudo ip netns exec ns-client ping -c 2 10.10.2.2
sudo ip netns exec ns-client curl -sS --max-time 5 http://10.10.2.2:8080/ | head -5
sudo ip netns exec ns-client curl -sS --max-time 3 http://10.10.2.2:9999/ || echo "port 9999 bloqué"
```

Le ping et HTTP/8080 doivent fonctionner sans NAT visible côté client ; HTTP/9999 doit être bloqué par la politique `forward`. Dans `/tmp/http-lab.log`, l'adresse source vue par le serveur doit être `10.10.2.1` (le routeur), preuve du masquerade. Vérifiez les compteurs :

```bash
sudo ip netns exec ns-router nft -a list chain inet lab forward
sudo ip netns exec ns-router nft list chain inet lab postrouting
sudo ip netns exec ns-router wc -l /proc/net/nf_conntrack
```

6. **Exercice de panne** : remettez `forward` en `policy accept` et retirez la règle `ct state established,related accept`. Pourquoi le retour HTTP échoue-t-il malgré une règle qui accepte le trafic sortant du client ? Remettez les règles correctes. Ajoutez une règle de log limitée (`limit rate 5/second`) avant le `drop` et lisez `journalctl -k`.

7. Nettoyez :

```bash
sudo ip netns pids ns-server | xargs -r sudo kill
sudo ip netns pids ns-client | xargs -r sudo kill
sudo ip netns pids ns-router | xargs -r sudo kill
sudo ip netns del ns-client || true
sudo ip netns del ns-router || true
sudo ip netns del ns-server || true
rm -f /tmp/http-lab.log /tmp/lab.nft
```

**Critères de réussite** : le client joint le serveur uniquement sur le port autorisé, le serveur voit l'adresse NATée, et vous savez expliquer le rôle de `conntrack`, de `postrouting` et de la politique `forward`.

### Lecture pas à pas du TP 5 et du ruleset nftables

| Étape / commande | Ce qu'elle fait | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| `ip netns add` / `ip link add ... type veth` | Crée les trois namespaces et les deux câbles virtuels | `ns-client`, `ns-router`, `ns-server` existent | Oublier d'activer `lo` ou de placer la bonne extrémité dans le bon namespace |
| `ip addr add` / `ip route add default via` | Configure les adresses et routes de chaque côté | Client et serveur joignent le routeur 10.10.1.1 / 10.10.2.1 | Une route manquante fait échouer avant le pare-feu |
| `ip_forward=1` / `rp_filter=2` | Autorise le routage et tolère un retour asymétrique en lab | Le routeur peut transmettre entre les deux réseaux | Sur un hôte de production, `rp_filter=2` affaiblit la protection anti-spoofing |
| `python3 -m http.server` | Lance un serveur de test dans `ns-server` | Écoute sur le port 8080 | Le serveur doit être lancé **dans** `ns-server`, pas dans le namespace hôte |
| `nft -f /tmp/lab.nft` | Charge atomiquement le ruleset dans `ns-router` | Table `inet lab` chargée, politiques `drop` | Charger la table dans le mauvais namespace ne filtre rien |
| `nft list ruleset` / `nft -a list chain` | Relit les règles réellement chargées et leurs handles | Règles et compteurs présents dans l'ordre attendu | Ne pas vérifier la relecture après chargement |
| `ping` / `curl :8080` / `curl :9999` | Teste ICMP, le port autorisé et le port interdit | 8080 réussit, 9999 est bloqué | Un `reject` renvoie un RST/ICMP ; un `drop` laisse un timeout |
| `/tmp/http-lab.log` | Montre l'adresse source vue par le serveur | Source = `10.10.2.1` (routeur), preuve du masquerade | Lire l'IP privée du client signifie que le NAT ne s'applique pas |
| `wc -l /proc/net/nf_conntrack` | Vérifie que le flux est suivi | Entrées de conntrack pour le flux de test | Une table conntrack pleine casse des flux valides en production |
| Exercice de panne | Retire `ct state established,related` sur `forward` | Le retour HTTP échoue malgré l'aller autorisé | Autoriser un seul sens sans le retour `established` est l'erreur classique |

Documentez chaque verdict par une preuve : règle relue, compteur, log ou capture. En production, testez un ruleset dans un namespace ou une table séparée avant de l'appliquer, et gardez une règle d'administration explicite pour ne pas vous couper l'accès.

## 7.5 Quiz

1. Pourquoi une règle `accept` dans une chaîne `input` n'empêche-t-elle pas une autre chaîne du même hook de bloquer le paquet ?
2. À quoi sert `ct state established,related accept` ? Pourquoi ne dispense-t-il pas d'une règle pour le trafic `new` ?
3. Pourquoi le DNAT seul ne rend-il pas un service accessible depuis une autre machine ?
4. Quelle différence entre `masquerade` et `snat to <ip>` ?
5. Pourquoi `conntrack -L` peut-il montrer des flux qui ne correspondent plus à des connexions applicatives actives ?

<details>
<summary>Réponses</summary>

1. Parce que les chaînes d'un même hook s'exécutent toutes dans l'ordre de priorité ; `accept` termine la chaîne courante mais continue le parcours, sauf verdict final ou politique. Pour arrêter immédiatement, on utilise un verdict adapté ou on structure les chaînes pour que le `drop` ne s'applique pas.
2. Il autorise les paquets de retour d'une connexion déjà vue et les erreurs associées, ce qui est indispensable pour un pare-feu à politique `drop`. Il ne couvre pas le premier paquet d'une nouvelle connexion, qui doit être explicitement autorisé sinon elle ne sera jamais créée.
3. Parce que le paquet réécrit doit être routé vers la destination réelle, traverser `forward` et que le retour doit être routé et filtré ; sans ces étapes, le service reste injoignable. Le DNAT ne fait que réécrire la destination à l'entrée.
4. `snat to <ip>` fixe l'adresse source à une IP précise ; `masquerade` utilise l'adresse de l'interface de sortie et convient aux IP dynamiques (PPP, DHCP), avec un peu plus de surcoût.
5. Parce que conntrack conserve des entrées selon des timeouts (TCP `TIME_WAIT`, UDP, ICMP) même après la fin de l'application, et peut garder des flux expirés ou orphelins jusqu'à leur purge.

</details>

> **À retenir**
>
> - **Politique `drop` + `established,related` + règles `new` explicites** : la base d'un filtrage lisible.
> - **NAT = conntrack** : vérifiez `prerouting`/`postrouting`, le routage et le retour ; `masquerade` pour les IP dynamiques.
> - **Ne videz jamais le ruleset en production** : isolez vos tables, appliquez de façon atomique et lisez les compteurs.
<!-- DETAIL:FIN -->
