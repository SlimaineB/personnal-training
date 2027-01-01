# Module 8 : Capture, traçage et analyse réseau

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Une capture de paquets est une preuve chronologique, pas une explication. Elle devient utile quand on sait où observer, quel filtre poser, quelle taille conserver et quelles couches lire. Ce chapitre montre comment capturer proprement avec `tcpdump`, comment interpréter un flux TCP, ICMP, DNS ou TLS, et comment croiser la capture avec les sockets, les routes et les journaux pour réduire une panne à une preuve vérifiable.

## 2. L'intuition

> **À retenir** : choisissez le bon point d'observation, filtrez avec BPF, bornez la durée et la taille. Lisez d'abord les couches et les flags : `RST` = refus, silence = `drop`, `win=0` = application lente, retransmissions = perte ou congestion. Croisez toujours la capture avec `ss`, les routes, conntrack et les journaux ; une capture seule n'est pas une preuve complète.

## 3. La construction mentale

![Carte du chapitre : Module 8 : Capture, traçage et analyse réseau](assets/parcours/08-capture-analyse.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **8.1 Capturer proprement avec `tcpdump`**
- **8.2 Lire une capture : TCP, ICMP, DNS et TLS**
- **8.3 Outils complémentaires : chemins, sockets, syscalls et noyau**
- **8.4 Réduire une panne réseau à une preuve**
- **8.5 Pièges, confidentialité et bonnes pratiques**

## 4. Le mécanisme réel

### 8.1 Capturer proprement avec `tcpdump`

`tcpdump` utilise `libpcap` et un filtre **BPF** (Berkeley Packet Filter) compilé dans le noyau : le filtre s'exécute avant la copie des paquets vers l'espace utilisateur, ce qui réduit fortement le volume. Les options essentielles sont `-i <interface>` pour choisir l'interface, `-nn` pour ne pas résoudre noms et ports, `-c <n>` pour s'arrêter après un nombre de paquets, `-s <octets>` pour tronquer la capture (96 octets suffisent souvent pour les en-têtes), `-w fichier.pcap` pour écrire en binaire et `-r` pour relire. `-B` dimensionne le tampon de capture, et `-Z <utilisateur>` abandonne les privilèges après l'ouverture.

Les filtres BPF se composent avec `and`, `or`, `not` et des parenthèses : `host 10.10.0.10`, `net 10.10.0.0/24`, `port 443`, `portrange 8000-8100`, `tcp`, `udp`, `icmp`, `arp`. Un filtre trop large sur un serveur chargé remplit le disque et ajoute de la latence ; bornez toujours par `-c`, par une durée (`timeout 30`) ou par une rotation (`-C` et `-W`). Le filtre est écrit entre guillemets simples pour que le shell ne l'interprète pas. Au-delà d'un simple `tcp port`, des expressions comme `tcp[tcpflags] & (tcp-syn|tcp-ack) == tcp-syn` ciblent les `SYN` purs, et `icmp[icmptype] == icmp-unreach` les messages d'erreur.

Le **point d'observation** compte autant que le filtre. Une trame vue sur `eth0` côté hôte n'est pas forcément la même que celle vue dans le namespace d'un conteneur, sur un bridge ou à l'intérieur d'un tunnel. La **promiscuité** permet de recevoir les trames qui ne sont pas destinées à la carte sur un segment partagé, mais dans un réseau commuté le switch n'envoie que les diffusions et les trames destinées à votre MAC, sauf miroir de port. Une capture sur un bridge ou un tunnel montre une encapsulation différente de l'original.

Les privilèges nécessaires sont `CAP_NET_RAW`, parfois `CAP_NET_ADMIN`. Plutôt que de donner `sudo` complet, on peut accorder ces capabilities au binaire ou utiliser un groupe dédié avec `dumpcap`. Une capture peut contenir des cookies de session, des identifiants en clair ou des données personnelles : stockez-la dans un répertoire en `0700`, chiffrez-la si elle quitte la machine et définissez une durée de rétention. Si `libpcap` indique des paquets perdus (`pcap_stats`), ce n'est pas la preuve que le réseau les a perdus : c'est peut-être l'analyse qui n'a pas suivi le débit.

### 8.2 Lire une capture : TCP, ICMP, DNS et TLS

Dans un flux TCP sain, on lit `SYN`, `SYN-ACK`, `ACK`, puis des segments de données acquittés, et enfin `FIN`/`FIN-ACK`/`ACK` ou `RST`. Les numéros de séquence numérotent les **octets**, pas les paquets : après un `SYN` de séquence initiale `x`, le premier octet de données porte `x+1`, et un segment de 1 448 octets est acquitté par `ACK = x+1+1448`. `SYN` et `FIN` consomment aussi un numéro de séquence. Wireshark affiche souvent des numéros relatifs, mais la relation `ACK = SEG.SEQ + SEG.LEN` reste la clé pour repérer un octet manquant.

Les signatures sont parlantes. Un port fermé répond souvent par un `RST` immédiat après le `SYN`. Un port filtré par un `drop` laisse des `SYN` répétés sans réponse, ce qui produit un timeout côté client. Une **retransmission** réémet le même numéro de séquence avec les mêmes données, souvent après un timeout ou trois `dup ACK` ; les `dup ACK` répètent le même acquittement et déclenchent une retransmission rapide, avec parfois des blocs SACK qui indiquent les plages reçues. Un segment hors séquence porte un numéro plus élevé et est tamponné avant réassemblage : ce n'est pas forcément une perte définitive.

Une fenêtre annoncée à zéro (`win=0`, **zero window**) signifie que l'application réceptrice ne lit plus ; l'émetteur attend et sonde la fenêtre. C'est un symptôme applicatif, pas réseau. Un `RST` peut venir d'un port fermé, d'un `reject` ou d'une application qui coupe. Des `SYN` répétés sans réponse signalent un `drop`, une route absente ou une MTU impossible. Un message ICMP `Fragmentation Needed` indique qu'un routeur a rejeté un paquet trop grand avec `DF` : c'est la piste PMTU. Un ICMP `Destination Unreachable` peut venir d'un routeur ou d'un hôte, et son code précise la cause.

Pour DNS et TLS, la capture montre les requêtes et réponses sans nécessairement le contenu chiffré. DNS apparaît en UDP ou TCP sur le port 53 : on peut lire le nom demandé, le type, le code de réponse (`NXDOMAIN`, `SERVFAIL`, `NOERROR`) et le TTL. Pour TLS, on voit le `ClientHello` avec le **SNI** et l'**ALPN**, puis le `ServerHello` et le certificat si le handshake n'est pas chiffré dans la version considérée ; le reste du trafic est chiffré. `tshark` lit les fichiers pcap avec des filtres d'affichage (`-Y`) différents des filtres de capture (`-f`) : `tcp.analysis.retransmission`, `tcp.flags.syn == 1 and tcp.flags.ack == 0`, `dns.flags.rcode`, `tls.handshake.extensions_server_name`. Le déchiffrement TLS n'est possible qu'avec les clés de session (`SSLKEYLOGFILE`), à manipuler avec un contrôle d'accès strict.

### 8.3 Outils complémentaires : chemins, sockets, syscalls et noyau

La capture ne dit pas tout : elle montre ce qui passe sur une interface, pas ce que voit l'application ni ce que décide le noyau. `ss -tinp` relie le flux à son processus et à ses files ; `ip route get`, `ip neigh` et `bridge fdb` expliquent le chemin ; `conntrack -L` montre l'état suivi ; `nft list ruleset` montre le filtrage. `mtr` combine `traceroute` et `ping` par saut, et `tracepath` tente de découvrir la PMTU. Attention : un routeur peut déprioriser les réponses ICMP, donc une perte affichée sur un saut intermédiaire n'est pas forcément une perte réelle du trafic applicatif ; la preuve se trouve sur la destination et dans les retransmissions.

`strace -f -e trace=network -p <pid>` montre les appels système réseau d'un processus et leurs codes d'erreur : `ECONNREFUSED` correspond à un `RST` (port fermé ou rejet), `ETIMEDOUT` à des `SYN` sans réponse (drop, route, MTU), `EAGAIN` sur une socket non bloquante à une file vide. `strace` ne voit ni les paquets perdus après émission ni le routage, et le `ptrace` a un coût en performance ; corrélez-le avec `ss`, `tcpdump` et `ip route get`. `socat -v TCP-LISTEN:9001,reuseaddr,fork TCP:127.0.0.1:9000` permet de relayer un flux et d'observer ce qui passe, utile pour isoler un problème applicatif.

`perf` et `bpftrace` observent le noyau sans copier tous les paquets. Par exemple, `bpftrace -e 'kprobe:tcp_retransmit_skb { @[comm] = count(); }'` compte les retransmissions par processus, et des kprobes sur `tcp_connect` ou `napi_poll` éclairent le chemin. Ces outils exigent des privilèges, un noyau avec BTF pour bpftrace, et une instrumentation bornée : une sonde trop large coûte du CPU et peut créer la panne qu'on cherche. Les horloges doivent être synchronisées (NTP/chrony) pour comparer deux machines ou deux captures ; à défaut, utilisez une trace monotone locale et documentez le décalage.

L'analogie du diagnostic médical aide : la capture est une radio, `ss` est l'examen des organes internes, `strace` est une biopsie des appels, et les compteurs sont les analyses de sang. Aucun examen unique ne suffit ; c'est le croisement de plusieurs observations dans la même fenêtre temporelle qui produit une preuve solide.

### 8.4 Réduire une panne réseau à une preuve

La méthode d'atelier consiste à partir d'un symptôme, formuler une hypothèse et choisir l'observation qui la réfute. Exemple : un service HTTP sur le port 8080 est inaccessible depuis un namespace. Première hypothèse, le service n'écoute pas : `ss -lntp` dans le bon namespace montre ou non l'écoute. Deuxième hypothèse, la route manque : `ip route get` depuis le client et depuis le serveur vérifie l'aller et le retour. Troisième hypothèse, un pare-feu bloque : une capture sur l'interface du client montre un `SYN` émis, et une capture côté serveur montre s'il arrive. Si le `SYN` arrive mais rien ne repart, le `drop` est local ; s'il n'arrive pas, le filtrage ou le routage est en amont.

Un scénario classique oppose trois causes au même symptôme « connexion refusée ou bloquée ». Port fermé : `SYN` puis `RST` immédiat dans la capture, `ss` ne montre aucune écoute. Port filtré : `SYN` répétés sans réponse, timeout côté client. Application lente : le handshake aboutit, les données partent, puis la fenêtre tombe à zéro et `Recv-Q` est plein côté serveur. Un quatrième cas est le trou noir PMTU : handshake et petites requêtes réussissent, les gros transferts se figent, et une capture montre des segments de taille maximale sans acquittement tandis que l'ICMP `fragmentation needed` est absent.

Pour transformer une observation en preuve, horodatez, notez l'interface, le namespace et le filtre, conservez le pcap et les sorties de commandes dans un même dossier, et rédigez une chronologie courte : heure, événement, source d'observation, conclusion intermédiaire. Une capture sans métadonnées ni contexte est difficile à exploiter ; une capture avec filtre trop étroit peut avoir caché la cause, par exemple si l'on a filtré sur un port alors que le problème était DNS. Vérifiez aussi que la capture n'a pas elle-même perdu des paquets et que les horloges des deux extrémités sont comparables.

| Observation | Interprétation | Action de vérification |
|---|---|---|
| `SYN` puis `RST` | Port fermé ou rejet | `ss -lntp`, règle `reject` |
| `SYN` répétés, pas de réponse | `drop` ou route | `nft`, `ip route get` |
| Handshake OK, `win=0` | Application lente | `ss -tn`, logs applicatifs |
| Gros paquets bloqués, petits OK | PMTU | `ping -M do`, `tracepath` |
| Retransmissions et `dup ACK` | Perte ou congestion | `ss -ti`, compteurs NIC |

### 8.5 Pièges, confidentialité et bonnes pratiques

Le piège le plus fréquent est de capturer trop large, trop longtemps, sans rotation, puis de conclure à partir d'une capture incomplète. Un filtre trop étroit est l'erreur symétrique : il masque la cause. Lire la charge utile sans regarder les flags mène à des conclusions fausses ; comparer deux captures prises sur des interfaces ou des horloges différentes fabrique de fausses latences. Enfin, croire qu'une capture prise sur l'hôte voit le trafic d'un conteneur est une erreur de point d'observation : le namespace, le bridge et le tunnel changent ce qui est visible.

La confidentialité est une exigence technique et légale : une capture peut contenir des données personnelles, des secrets ou des identifiants. Limitez la durée, tronquez avec `-s`, stockez dans un répertoire `0700`, chiffrez au repos, contrôlez l'accès et effacez selon une politique définie à l'avance. Ne laissez pas un `tcpdump` oublié tourner en production. Pour toute analyse, privilégiez des captures courtes et ciblées, complétées par des compteurs et des journaux.

## 5. L'application

**Objectifs du chapitre**

- Capturer le minimum utile avec `tcpdump` et des filtres BPF précis, sans saturer le système.
- Lire une capture : handshake TCP, options, retransmissions, `RST`, ICMP, ARP/ND, DNS, TLS.
- Croiser capture, `ss`, `mtr`/`tracepath`, `strace` et `bpftrace` pour isoler la couche fautive.
- Appliquer les règles de sécurité et de preuve : portée, durée, taille, conservation.

**Mise en pratique guidée**

- **8.4 Atelier : Réduire une panne réseau à une preuve** — produire une capture courte et une conclusion chiffrée pour trois symptômes : port fermé, perte, MTU trop faible.

## 6. La vérification

1. Pourquoi le filtre BPF est-il préférable à un `grep` sur la sortie de `tcpdump` ?
2. Que signifient un `SYN` répété sans réponse et un `RST` immédiat après un `SYN` ?
3. Pourquoi `tcpdump -i any` peut-il manquer du trafic loopback ou afficher des paquets en double selon la version ?
4. Pourquoi une capture pcap doit-elle être protégée même sur un réseau interne ?
5. Quelle différence entre `mtr` et `tcpdump` pour diagnostiquer une perte ?

<details>
<summary>Réponses</summary>

1. Parce que BPF filtre dans le noyau avant de copier les paquets vers l'espace utilisateur : moins de CPU, moins de volume, moins de paquets perdus par la capture, et la sortie reste lisible.
2. `SYN` répété sans réponse : paquets perdus ou filtrés en `drop` (route, pare-feu, MTU, serveur saturé). `RST` immédiat : port fermé ou rejet explicite (`reject`) par un pare-feu/une application.
3. Selon la version et les interfaces, `any` utilise une capture agrégée qui peut ne pas voir tout le loopback ou dupliquer les paquets sur ingress/egress ; capturez sur `lo` ou l'interface précise pour un diagnostic ciblé.
4. Parce qu'un pcap peut contenir des identifiants, cookies, noms internes et données personnelles ; il doit être stocké avec des droits restrictifs, chiffré hors machine et supprimé après usage.
5. `mtr` mesure la perte et la latence par saut via ICMP/UDP/TCP mais ne montre pas le contenu ni les flags ; `tcpdump` montre les paquets exacts et permet de corréler une perte avec une retransmission ou un `RST`.

</details>

> **À retenir**
>
> - **Filtrez dans le noyau, bornez la capture et lisez les flags** : un pcap court et ciblé vaut mieux qu'un fichier de plusieurs gigaoctets.
> - **`RST` ≠ `drop`**, **retransmission ≠ perte définitive** : corrélez capture, `ss -ti` et compteurs.
> - **Une capture est une donnée sensible** : portée, durée, stockage et suppression sont partie du diagnostic.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Capturer le minimum utile avec `tcpdump` et des filtres BPF précis, sans saturer le système.
> - Lire une capture : handshake TCP, options, retransmissions, `RST`, ICMP, ARP/ND, DNS, TLS.
> - Croiser capture, `ss`, `mtr`/`tracepath`, `strace` et `bpftrace` pour isoler la couche fautive.
> - Appliquer les règles de sécurité et de preuve : portée, durée, taille, conservation.

**Durée** : 3 h 30 · **Prérequis** : modules 4, 5 et 6 · **Atelier inclus**.

## 8.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 4, 5 et 6, connaître le handshake TCP, lire une adresse IP/un port et utiliser `tcpdump` ou `ping` de base ; les flags et anomalies TCP sont expliqués ici.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Point d'observation | Interface, namespace, hook ou pont où la capture est prise | Un paquet vu dans un namespace peut ne pas être le même que côté hôte |
| Mode promiscuité | La carte remonte aussi les trames qui ne lui sont pas destinées | Utile sur un segment partagé, inutile dans un réseau commuté pour voir tout le trafic |
| Filtre BPF | Programme qui sélectionne les paquets avant copie | Réduit le volume et le coût ; un filtre trop étroit peut cacher la cause |
| `snaplen` | Octets conservés par paquet | 96 octets suffisent pour les en-têtes, pas pour une charge utile complète |
| Fichier pcap / rotation | Fichier de capture / découpage et borne de taille | Une capture illimitée remplit le disque et dégrade le système observé |
| Horodatage de capture | Horloge système ou matérielle associée au paquet | Deux captures de sources différentes ne se comparent pas directement |
| Flags TCP / SEQ / ACK | `SYN`, `ACK`, `FIN`, `RST`, numéros de séquence et d'acquittement | Permettent de suivre handshake, perte, retransmission et fermeture |
| Retransmission / dup ACK | Réémission d'un segment / accusé répété du même numéro | Signature possible d'une perte, mais aussi d'un réseau qui réordonne ou d'une capture incomplète |
| Zero window | Fenêtre de réception annoncée à zéro par le receiver | L'émetteur attend que l'application consomme ses données |
| `RST` | Réinitialisation brusque d'une connexion | Immédiat après `SYN` = port fermé (ou refus) ; son absence avec SYN répétés = filtrage/drop possible |
| ICMP unreachable / fragmentation needed | Message d'erreur réseau / MTU trop petit sur le chemin | Un ICMP filtré crée un trou noir PMTU où les petits paquets passent et les gros bloquent |
| Encapsulation / tunnel | En-tête supplémentaire (VLAN, VXLAN, GRE) qui change ce que l'on voit | Sur un bridge ou un tunnel, la capture montre une trame différente de l'original |
| Preuve / chaîne de conservation | Capture, compteurs, logs et métadonnées horodatées et protégés | Une capture sans contexte ni accès contrôlé n'est pas une preuve exploitable |

### Schéma : lire une panne TCP dans la capture

```text
port ouvert        : SYN -> SYN-ACK -> ACK -> requête -> réponse -> FIN/RST
port fermé         : SYN -> RST (immédiat, aucun écouteur)
port filtré (drop) : SYN -> ... SYN -> ... (aucune réponse ; timeouts)
perte / congestion : réémissions, dup ACK, fenêtre réduite
zero window        : fenêtre annoncée 0, l'émetteur attend le réveil applicatif
MTU blackhole      : handshake et petits paquets OK ; gros paquets bloqués, ICMP absent
```

> **En production / hedge fund** : Une capture est déclenchée pour une durée et un filtre bornés, sur l'interface et le namespace réellement traversés, avec `-s` maîtrisé et un stockage chiffré à accès restreint. On croise la capture avec `ss`, les compteurs NIC/kernel et les journaux applicatifs dans la même fenêtre temporelle. Les captures peuvent contenir des données sensibles ou réglementées : rétention et effacement sont définis à l'avance.
>
> **Erreur de débutant** : Capturer tout sur toutes les interfaces sans borne, lire la charge utile sans regarder les flags, ou conclure à une perte réseau alors que la capture elle-même a droppé des paquets. Comparer deux captures avec des horloges différentes fabrique aussi de fausses latences.
>
> **À savoir expliquer** : Pourquoi le point d'observation change ce que l'on voit, comment distinguer port fermé (`RST`), port filtré (silence) et application lente (zero window), et comment un MTU incohérent crée un trou noir. Expliquez aussi ce qu'un fichier pcap prouve, et ce qu'il ne prouve pas.

Capturer des paquets, c'est choisir un **point d'observation** : quelle interface, quel namespace, quel hook, avec quel filtre et quel horodatage. Un paquet vu sur `eth0` côté hôte n'est pas forcément le même que celui vu dans le namespace du conteneur, et une capture sur un bridge ou un tunnel montre une encapsulation différente. La **promiscuité** permet de voir le trafic qui ne vous est pas destiné sur un segment, mais elle ne garantit pas de voir tout le trafic dans un réseau commuté ou encapsulé.

Une capture est une chronologie de paquets, pas une explication. Il faut lire les couches : Ethernet, IP, TCP/UDP, DNS, TLS (sans déchiffrer le contenu), et reconnaître les symptômes (retransmissions, dup ACK, zero window, RST, ICMP unreachable, fragmentation, MTU). Les filtres de capture BPF réduisent le volume, mais un filtre trop étroit peut masquer la cause ; les fichiers **pcap** avec rotation et taille bornée évitent de remplir le disque, et les horodatages doivent être comparés avec la même base de temps.

La capture se combine avec d'autres preuves : sockets (`ss`), conntrack, routes, voisinage, journaux applicatifs, traces et compteurs noyau. L'analyse doit respecter la confidentialité et le cadre légal : une capture peut contenir des données personnelles ou des secrets ; chiffrez-la, limitez sa rétention et contrôlez l'accès. Le module entraîne à formuler une hypothèse, capturer au bon endroit, lire la preuve et distinguer un problème réseau d'un problème applicatif.

## 8.1 Capturer proprement avec tcpdump

`tcpdump` utilise libpcap et un filtre BPF compilé dans le noyau pour ne remonter que les paquets utiles. Les options essentielles :

- `-i <iface>` : interface (`any` capture toutes les interfaces, mais pas les paquets de loopback sur toutes les versions) ;
- `-nn` : pas de résolution DNS/port, sortie stable et rapide ;
- `-s 0` : capture entière (par défaut depuis longtemps), `-s 96` suffit pour les en-têtes et limite le volume ;
- `-c <n>` : nombre de paquets puis arrêt ;
- `-w fichier.pcap` : écriture binaire, `-r` relecture, `-tttt` horodatage lisible ;
- `-B <Kio>` : buffer de capture, `-Z <user>` : baisse de privilèges après ouverture.

```bash
sudo tcpdump -D
sudo tcpdump -i eth0 -nn -c 20 'tcp port 443'
sudo tcpdump -i any -nn -s 96 -w /tmp/cap.pcap 'host 10.10.0.10 and (tcp port 8080 or icmp)'
sudo tcpdump -nn -tttt -r /tmp/cap.pcap
```

Les filtres BPF se combinent avec `and`, `or`, `not`, parenthèses : `src host`, `dst net 10.10.0.0/16`, `portrange 8000-8100`, `ip[6:2] & 0x1fff != 0` (fragments), `tcp[tcpflags] & (tcp-syn|tcp-ack) == tcp-syn` (SYN seuls), `icmp[icmptype] == icmp-unreach`, `arp`. Écrivez le filtre entre guillemets simples pour que le shell ne l'interprète pas. Un filtre trop large (`tcpdump -i any`) sur un serveur chargé remplit le disque et ajoute de la latence ; bornez toujours par `-c`, `-w` avec `-C`/`-W` en rotation, ou un timeout (`timeout 30 tcpdump ...`).

**Privilèges** : la capture exige `CAP_NET_RAW` (et souvent `CAP_NET_ADMIN`). Plutôt que `sudo` pour tout, accordez la capability au binaire (`setcap cap_net_raw,cap_net_admin=eip /usr/bin/tcpdump`) ou utilisez un groupe dédié avec `dumpcap` (Wireshark). Une capture contient des données sensibles (Session cookies, identifiants en clair, télémetrie) : stockez-la dans un répertoire `0700`, chiffrez-la si elle quitte la machine, et supprimez-la après analyse.

### 8.1.1 Ce que libpcap fait entre la carte et le fichier

`tcpdump` ouvre une socket `AF_PACKET`, attache le filtre BPF compilé côté noyau, puis lit un tampon circulaire de paquets copiés depuis le ring de la NIC. Le filtre s'exécute **avant** la copie vers l'espace utilisateur : `tcp port 443` évite de remonter le reste, mais ne voit que les paquets arrivés jusqu'à la socket. `-s 96` tronque chaque paquet à 96 octets, assez pour IP/TCP et bien moins coûteux ; `-B` dimensionne le tampon. Si l'analyse ne suit pas le débit, libpcap compte des paquets perdus (`pcap_stats`) : ce n'est pas une preuve que le réseau les a perdus.

Le mode promiscuous active `IFF_PROMISC` pour recevoir les trames non destinées sur un segment partagé ; sur un réseau commuté, le switch n'envoie que diffusions et trames pour votre MAC, sauf miroir/VLAN. Une même trame n'a ni la même forme ni le même horodatage sur `eth0` et sur le `veth` d'un conteneur. Les filtres se composent : `ip[6:2] & 0x1fff != 0` cible les fragments et `tcp[tcpflags] & (tcp-syn|tcp-ack) == tcp-syn` les `SYN` purs. `-Z` abandonne les privilèges après l'ouverture.

## 8.2 Lire une capture : TCP, ICMP, DNS, TLS

Ouvrez la capture dans Wireshark/`tshark` pour les protocoles, mais sachez lire les lignes brutes :

```bash
sudo tshark -r /tmp/cap.pcap -q -z io,stat,0
sudo tshark -r /tmp/cap.pcap -Y 'tcp.flags.syn == 1 and tcp.flags.ack == 0'
sudo tshark -r /tmp/cap.pcap -Y 'tcp.analysis.retransmission' -T fields -e frame.time_relative -e ip.src -e ip.dst -e tcp.seq -e tcp.len
sudo tshark -r /tmp/cap.pcap -Y 'dns' -T fields -e frame.time_relative -e dns.qry.name -e dns.flags.rcode
```

Un flux TCP sain montre `SYN`, `SYN-ACK`, `ACK`, puis des segments de données acquittés, puis `FIN`/`FIN-ACK`/`ACK` (ou `RST`). Repérez :

- **retransmissions** (`tcp.analysis.retransmission`) : pertes, latence ou congestion ; corrélez avec `ss -ti` (`retrans`) ;
- **dup ACK / fast retransmit** : perte isolée récupérée sans attendre le timeout ;
- **zero window / window full** : l'application ne lit pas assez vite (voir module 5) ;
- **RST** : port fermé, rejet par un pare-feu stateful ou application qui coupe ;
- **`SYN` sans réponse** : route absente, pare-feu `drop`, MTU/fragmentation, serveur saturé ;
- **ICMP `fragmentation needed`** : PMTU à ajuster ;
- **DNS `SERVFAIL`/timeout** : résolveur, DNSSEC, pare-feu UDP 53.

`tshark` applique des **display filters** (`-Y`) différents des filtres de capture (`-f`) : par exemple `tcp.port == 443 && tls.handshake.extensions_server_name == "example.com"`. Il peut déchiffrer TLS uniquement si vous fournissez la clé de session (`keylog_filename`, `SSLKEYLOGFILE` côté client) ; ne l'activez pas en production sans contrôle d'accès.

### 8.2.1 Numéros de séquence, ACK et diagnostic des pertes

TCP numérote les **octets**, pas les paquets : après un `SYN` de séquence initiale `x`, le premier octet de données porte `x+1` ; un segment de 1 448 octets `SEQ=x+1` est acquitté par `ACK=x+1+1448`. `SYN` et `FIN` consomment aussi un numéro. Wireshark affiche des numéros relatifs à partir de 0, mais `ACK = SEG.SEQ + SEG.LEN` reste la clé pour vérifier qu'aucun octet ne manque.

Une **retransmission** réémet le même numéro de séquence avec les mêmes données, souvent après un `RTO` ou trois `dup ACK` ; un segment **hors séquence** porte un numéro plus élevé et est tamponné avant réassemblage, sans être forcément une perte définitive. Trois `dup ACK` (même `ACK` répété) déclenchent la retransmission rapide et les blocs SACK indiquent les plages reçues. `win=0` signifie que l'application réceptrice ne lit plus ; le pair sonde la fenêtre. Un `RST` peut venir d'un port fermé, d'un `reject` ou d'une application qui coupe ; des `SYN` répétés sans réponse signalent un `drop`, une route absente ou une MTU impossible. La *window scaling* négociée au handshake change la lecture de `win`.

## 8.3 Outils complémentaires : chemins, sockets, syscalls, noyau

`mtr` combine `traceroute` et `ping` par saut ; `tracepath` découvre la PMTU ; `socat` relie des flux pour isoler un problème ; `strace` montre les appels réseau d'un processus ; `perf`/`bpftrace` attrapent des événements noyau sans capturer tout le trafic.

```bash
mtr -rwzc 20 198.51.100.10
tracepath -n 198.51.100.10
socat -v TCP-LISTEN:9001,reuseaddr,fork TCP:127.0.0.1:9000
strace -f -e trace=network -p "$PID" 2>&1 | head -40
sudo bpftrace -e 'kprobe:tcp_retransmit_skb { @[comm] = count(); }'
sudo ss -tinp state established '( sport = :9000 or dport = :9000 )'
```

`mtr` distingue une perte locale d'une perte sur un saut intermédiaire (attention : les routeurs dépriorisent souvent ICMP). `strace` montre les `connect()`, `sendto()`, `recvfrom()`, `setsockopt()` et leurs codes d'erreur (`EAGAIN`, `ECONNREFUSED`, `ETIMEDOUT`). `bpftrace` exige le noyau avec BTF et des privilèges ; utilisez des scripts bornés et lisez la version de `bpftrace`. Ne laissez pas une sonde `kprobe` en production sans test de charge.

### 8.3.1 Croiser les preuves sans se tromper de couche

`strace` relie un appel système à son résultat : `ECONNREFUSED` correspond à un `RST` (port fermé ou `reject`), `ETIMEDOUT` à des `SYN` sans réponse (drop, route, MTU), et un `EAGAIN` sur `recvfrom()` à une socket non bloquante vide. Il ne voit ni les paquets perdus après émission ni le routage : corrélez avec `ss`, `tcpdump` et `ip route get`. Attention au coût de `ptrace` et à `CAP_SYS_PTRACE`/`yama.ptrace_scope`.

`mtr` mesure la latence par saut ; une perte sur un routeur intermédiaire peut venir de son rate limiting ICMP alors que le trafic applicatif passe. La preuve reste la perte sur la destination et la retransmission dans la capture. `bpftrace`/`perf` observent le noyau sans copier les paquets, mais les kprobes varient selon la version et l'instrumentation coûte du CPU ; bornez les scripts et comparez à `ethtool -S` et `nstat`. Comparer deux machines exige des horloges synchronisées (NTP/chrony) ou une trace monotone locale.

## 8.4 Atelier : Réduire une panne réseau à une preuve

**Objectif** : produire une capture courte et une conclusion chiffrée pour trois symptômes : port fermé, perte, MTU trop faible.

1. Préparez un serveur local et un client, puis capturez le handshake et la requête :

```bash
python3 -m http.server 8080 --bind 127.0.0.1 >/tmp/http.log 2>&1 &
HPID=$!
sudo timeout 8 tcpdump -i lo -nn -tttt -s 96 -w /tmp/http.pcap 'tcp port 8080' &
TPID=$!
sleep 1
curl -sS -o /dev/null -w 'code=%{http_code} total=%{time_total}\n' http://127.0.0.1:8080/
wait $TPID || true
kill $HPID
```

Analysez la capture et remplissez un tableau : heure relative, direction, flags, numéro de séquence, taille, acquittement. Identifiez les trois paquets du handshake, la requête HTTP et le `FIN` ou `RST`.

```bash
sudo tcpdump -nn -tttt -r /tmp/http.pcap
command -v tshark >/dev/null && tshark -r /tmp/http.pcap -Y 'tcp.flags.syn == 1' || true
```

2. **Port fermé vs port filtré**. Lancez `curl http://127.0.0.1:9999/` sous capture : un `RST` immédiat signifie port fermé (aucun écouteur) ; un silence avec `SYN` répétés et aucun `RST` évoque un `drop` de pare-feu. Comparez avec `ss -lntp 'sport = :9999'` et, dans un namespace avec `nft`, une règle `drop` vs `reject`.

3. **Perte contrôlée**. Si `netem` est disponible, appliquez une perte de 10 % sur une interface de lab, transférez un fichier et relevez le nombre de retransmissions et le débit. Sinon, documentez la commande et utilisez une capture sur un lien Wi-Fi ou un namespace avec `tc`.

```bash
sudo tc qdisc add dev lo root netem loss 10% 2>/dev/null || echo "netem indisponible"
timeout 6 sudo tcpdump -i lo -nn -w /tmp/loss.pcap 'tcp port 8080' &
sleep 1
curl -sS --max-time 5 -o /dev/null http://127.0.0.1:8080/ || true
sleep 6
sudo tc qdisc del dev lo root 2>/dev/null || true
```

4. **MTU**. Testez `ping -M do -s 1472` puis `ping -M do -s 1400` vers une cible de lab, et lisez `ip link`. Si seul le grand paquet échoue, vérifiez si ICMP `fragmentation needed` est filtré et quelle valeur de MTU/MSS règle le problème.

5. **Restitution**. Rédigez un mini-rapport : symptôme observé, hypothèses testées, commande et preuve (fichier pcap, compteur, ligne de log), conclusion, action corrective, risque de l'action. Supprimez les captures et arrêtez les processus de test.

**Critères de réussite** : vous savez capturer sans capturer tout, distinguer `RST` et `drop`, lire les flags TCP et les retransmissions, et produire une preuve reproductible plutôt qu'une intuition.

### Lecture pas à pas de l'atelier 8 et des captures

| Étape / commande | Ce qu'elle fait | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| `python3 -m http.server 8080` | Lance un serveur local pour générer un flux connu | Serveur prêt avant le `curl` | Un port déjà occupé fait échouer le test sans que la capture le montre |
| `timeout 8 tcpdump -i lo -nn -tttt -s 96 -w /tmp/http.pcap 'tcp port 8080'` | Capture bornée en durée, sans DNS, avec timestamp et `snaplen` réduit | Fichier pcap contenant uniquement le flux 8080 | Sans `timeout`/`-c`, la capture reste active ; un `snaplen` trop petit coupe la charge utile |
| `curl -w 'code=... total=...'` | Génère un échange HTTP et donne le code et la durée | `code=200`, temps total mesuré | En cas de proxy, le flux observé sur `lo` peut ne pas être celui attendu |
| `tcpdump -r /tmp/http.pcap` | Relit la capture et montre les paquets horodatés | Handshake SYN/SYN-ACK/ACK, requête, réponse, FIN/RST | Le timestamp est celui de la capture, pas celui de l'application |
| `tshark ... -Y 'tcp.flags.syn == 1'` | Isole les paquets SYN pour repérer tentatives et réponses | SYN sans SYN-ACK = filtrage/perte ; SYN puis RST = refus | Tshark peut manquer si le filtre d'affichage est mal écrit |
| `ss -lntp 'sport = :9999'` | Vérifie qu'aucun service n'écoute sur le port test | Aucune socket en écoute | `ss` montre l'état local, pas ce que le pare-feu distant laisse passer |
| `tc qdisc add ... netem loss 10%` | Injecte une perte contrôlée pour observer les retransmissions | Augmentation des retransmissions et baisse du débit | Appliquer `netem` sur la mauvaise interface ou oublier de le retirer |
| `ping -M do -s 1472` puis `1400` | Teste la fragmentation et la MTU du chemin | Grand paquet échoue, petit passe → suspecter MTU/ICMP filtré | `ping` local ne teste pas la MTU d'un chemin distant |
| Rapport final | Relie symptôme, hypothèse, commande, preuve et action | Conclusion reproductible avec le pcap et les compteurs | Livrer une capture sans horodatage, filtre ni conclusion n'est pas une preuve |

Dans l'atelier, distinguez toujours une perte réelle d'une perte de capture : vérifiez si le buffer de capture a dropé, si le filtre est trop étroit et si le point d'observation voit bien les deux sens. Une capture réussie ne prouve que ce qui passe à cet endroit précis.

## 8.5 Quiz

1. Pourquoi le filtre BPF est-il préférable à un `grep` sur la sortie de `tcpdump` ?
2. Que signifient un `SYN` répété sans réponse et un `RST` immédiat après un `SYN` ?
3. Pourquoi `tcpdump -i any` peut-il manquer du trafic loopback ou afficher des paquets en double selon la version ?
4. Pourquoi une capture pcap doit-elle être protégée même sur un réseau interne ?
5. Quelle différence entre `mtr` et `tcpdump` pour diagnostiquer une perte ?

<details>
<summary>Réponses</summary>

1. Parce que BPF filtre dans le noyau avant de copier les paquets vers l'espace utilisateur : moins de CPU, moins de volume, moins de paquets perdus par la capture, et la sortie reste lisible.
2. `SYN` répété sans réponse : paquets perdus ou filtrés en `drop` (route, pare-feu, MTU, serveur saturé). `RST` immédiat : port fermé ou rejet explicite (`reject`) par un pare-feu/une application.
3. Selon la version et les interfaces, `any` utilise une capture agrégée qui peut ne pas voir tout le loopback ou dupliquer les paquets sur ingress/egress ; capturez sur `lo` ou l'interface précise pour un diagnostic ciblé.
4. Parce qu'un pcap peut contenir des identifiants, cookies, noms internes et données personnelles ; il doit être stocké avec des droits restrictifs, chiffré hors machine et supprimé après usage.
5. `mtr` mesure la perte et la latence par saut via ICMP/UDP/TCP mais ne montre pas le contenu ni les flags ; `tcpdump` montre les paquets exacts et permet de corréler une perte avec une retransmission ou un `RST`.

</details>

> **À retenir**
>
> - **Filtrez dans le noyau, bornez la capture et lisez les flags** : un pcap court et ciblé vaut mieux qu'un fichier de plusieurs gigaoctets.
> - **`RST` ≠ `drop`**, **retransmission ≠ perte définitive** : corrélez capture, `ss -ti` et compteurs.
> - **Une capture est une donnée sensible** : portée, durée, stockage et suppression sont partie du diagnostic.
<!-- DETAIL:FIN -->
