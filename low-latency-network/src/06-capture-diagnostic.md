# Module 6 : Capture, observabilité et diagnostic

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

Diagnostiquer une latence, c'est un travail de détective : on part d'un symptôme (« le p99 monte ») et on cherche une **preuve horodatée**. Chaque outil éclaire un étage différent :

- `ethtool -S` : compteurs de la carte réseau (drops, erreurs, ring) ;
- `ss -tin` et `nstat -az` : sockets, retransmissions, files, RTT ;
- `perf`, `ftrace` et eBPF : réveils, ordonnanceur, fonctions chaudes ;
- `tcpdump` : le contenu exact des paquets, mais attention : capturer consomme du CPU et peut créer le ralentissement que vous cherchez.

Deux règles d'or : **lire les compteurs en deltas corrélés à la charge** (pas un instantané isolé), et relier les mesures par une **horloge commune**. Un `drop` sur la NIC, une latence applicative et un retard de timestamp peuvent décrire le même incident à trois endroits différents.

![Du symptôme à la preuve : les quatre étages à interroger et la règle de l'horloge commune](assets/10-diagnostic.svg)

## 3. La construction mentale

![Du symptôme à la preuve dans le réseau](assets/diagrams/diagnostic.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **6.1 Niveaux d'observabilité et budget d'instrumentation**
- **6.2 Compteurs NIC et noyau : lire en deltas, pas en instantanés**
- **6.3 eBPF, perf et ftrace : portée, coût et sécurité**
- **6.4 Captures bornées, diagnostic de bout en bout et analyse de trace**

## 4. Le mécanisme réel

### 6.1 Niveaux d'observabilité et budget d'instrumentation

Observer un système à faible latence est un compromis permanent : une capture complète peut saturer le disque, le CPU et la NIC ; un échantillonnage trop discret rate l'événement rare qui explique le p99. La bonne stratégie est **multi-niveaux** et **asynchrone**. Les compteurs matériels et noyau tournent en permanence parce qu'ils coûtent peu ; les traces et les captures sont déclenchées par un seuil, une erreur ou une fenêtre de diagnostic, et elles sont **bornées** en durée, en taille et en filtre. Le diagnostic doit pouvoir répondre à quatre questions distinctes : le paquet est-il arrivé ? quand ? a-t-il été rejeté, et où ? combien de temps a-t-il attendu à chaque étage ? où l'application l'a-t-elle traité ? Une capture ne doit jamais être la seule source de vérité : si les compteurs sont muets, on ne sait pas si l'outil d'observation a manqué l'événement ou si le système est réellement sain.

| Couche | Ce qu'elle prouve | Coût typique | Fréquence | Rétention |
|---|---|---|---|---|
| Physique / NIC | Trame reçue, CRC, pause, négociation, lien | Quasi nul (registres) | 1 à 10 s | Semaines |
| Ring / pilote | Débit accepté, drops, coalescing, NAPI | Faible | 1 à 10 s | Semaines |
| Noyau / socket | Files, retransmissions, erreurs, réveils | Faible à moyen | 1 à 10 s | Jours à semaines |
| Application | Latence par étage, gaps, profondeur de file | Moyen (compteurs par cœur) | 100 ms à 1 s | Jours |
| Trace ponctuelle | Chemin exact d'un paquet ou d'un échec | Moyen à élevé | Déclenchée | Heures à jours |
| Capture paquet | Contenu, séquence, acquittement, timing fin | Élevé (CPU, disque, I/O) | Déclenchée et bornée | Minutes à heures |

Le **budget d'instrumentation** se chiffre lui aussi. Sur un cœur à 3,2 GHz, visez moins de 0,5 % de CPU pour les compteurs permanents, moins de 2 % pour un échantillonnage `perf` à 99 Hz pendant un diagnostic, et acceptez ponctuellement 5 à 15 % pour une capture complète déclenchée sur un serveur dédié. Ces valeurs ne sont pas des lois : elles se mesurent en comparant débit et p99 avec et sans instrumentation, à charge identique, sur une machine de référence. Trois principes limitent la dérive : **borner** chaque source (taille, durée, cardinalité des étiquettes), **séparer** la collecte du chemin critique (buffer asynchrone, disque dédié, export hors bande) et **corréler** les couches par un identifiant commun, session, numéro de séquence, timestamp matériel, identifiant de transaction.

Avant toute manipulation, **préservez l'état** : compteurs NIC, `ss -ti`, `nstat`, `/proc/interrupts`, journaux applicatifs et offset PTP. Un redémarrage efface les files et réinitialise les compteurs. De même, une instrumentation sur le chemin chaud (log par message, écriture synchrone, sérialisation JSON) devient une source de retard. Préférez des compteurs agrégés par cœur, des histogrammes en mémoire et un export périodique.

### 6.2 Compteurs NIC et noyau : lire en deltas, pas en instantanés

`ethtool -S <interface>` expose des compteurs de sémantique différente qu'il faut classer avant de les interpréter : réception (`rx_packets`, `rx_bytes`, `rx_discards`, `rx_errors`, `rx_missed_errors`, `rx_out_of_buffer`, `rx_no_buffer_count` selon le pilote), transmission (`tx_discards`, `tx_errors`, `tx_timeout`), contrôle et pause (`rx_pause`, `tx_pause`, `rx_prio*_pause`), et parfois des compteurs par queue. Un `rx_missed_errors` qui augmente signale généralement un ring plein ou un cœur trop lent à vider les descripteurs, pas une erreur physique ; un compteur CRC/FCS en hausse oriente vers un câble, une optique ou un transceiver ; un `tx_discards` peut venir d'un ring d'émission plein. Beaucoup de compteurs matériels sont des entiers 32 bits qui **débordent** (wrap), et ils ne sont pas lus atomiquement : collectez par **delta** sur une fenêtre courte, avec gestion explicite du wrap, et ne comparez jamais deux instantanés pris à des moments différents sur deux machines sans tenir compte du décalage.

Complétez par `ethtool -g` (tailles des rings), `ethtool -c` (coalescing), `ethtool -l` (queues), `ethtool -T` (timestamping), `ethtool -i` (pilote, firmware, bus) et `ethtool -x` (RSS). Côté noyau, `/proc/net/softnet_stat` donne par cœur les paquets traités, les drops de backlog (`dropped`), les **`time_squeeze`** (budget NAPI épuisé avant que le ring soit vide) et les `cpu_collision`. Un `time_squeeze` élevé signifie que le polling NAPI n'a pas fini dans son budget : on peut ajuster `net.core.netdev_budget` et `net.core.netdev_budget_usecs` avec prudence, mais la vraie réponse est souvent de réduire la charge par queue ou de répartir les flux. `/proc/net/snmp` et `/proc/net/netstat` exposent les compteurs TCP/UDP/IP (`RcvbufErrors`, `InErrors`, `ListenDrops`, retransmissions) ; `nstat -az` fournit des deltas et inclut les compteurs désactivés ; `ss -ti` montre par socket fenêtres, RTT, `cwnd`, `bytes_acked`, `unacked` et état des files. Attention, `ss` est un instantané : il ne remplace pas une série temporelle.

| Indice observé | Première hypothèse | Vérification / contre-mesure |
|---|---|---|
| `rx_out_of_buffer` en hausse | Ring RX trop petit ou cœur trop lent | Débit par queue, ring, affinité IRQ, NAPI |
| `time_squeeze` en hausse | Budget NAPI insuffisant ou rafale | Compter par cœur, répartir, ajuster le budget |
| `RcvbufErrors` / drops socket | Buffer applicatif plein, lecture trop lente | `ss -ti`, temps de traitement, ralentir l'amont |
| Retransmissions TCP en hausse | Perte, congestion, RTT mal estimé | `ss -ti`, compteurs NIC/switch, capture ciblée |
| CRC/FCS en hausse | Physique, optique, transceiver | Câble, optique, température, FEC |
| Pause frames en hausse | Congestion aval, buffer de switch | Queues, PFC/ECN, priorités, débits |

```bash
ethtool -S eth0 | grep -Ei 'err|drop|miss|pause|buf'
ethtool -g eth0; ethtool -l eth0; ethtool -x eth0
awk 'NR>1 {print $1, $2, $3, $4, $5}' /proc/net/softnet_stat
nstat -az | grep -E 'TcpRetrans|Listen|Rcvbuf|InErrors'
ss -tin
```

La lecture **cohérente** raisonne en variations corrélées au débit et à la charge : un drop isolé peut être bénin, un `time_squeeze` qui croît à chaque rafale est un incident. Affichez chaque compteur avec sa charge et sa fenêtre : un delta sans dénominateur ne prouve rien. Vérifiez aussi que le compteur n'agrège pas plusieurs causes et que le pilote ou le firmware n'a pas renommé les files ; revalidez la correspondance compteur → cause après chaque mise à jour.

### 6.3 eBPF, perf et ftrace : portée, coût et sécurité

Les trois outils n'observent pas au même endroit. **ftrace** trace des fonctions du noyau et des événements prédéfinis ; `function_graph` produit un graphe d'appels très riche mais très coûteux, à réserver à un appel ciblé pendant quelques secondes. **perf** échantillonne des cycles, des cache-misses, des branches ou des événements logiciels et produit des profils statistiques : `perf stat -a -- sleep 5` lit les compteurs matériels, `perf record -F 99 -g` échantillonne à 99 Hz, `perf top` donne une vue live. Un échantillonnage à 1 000 Hz sur tous les cœurs dégrade déjà un système tendu ; commencez bas et montez seulement si le phénomène est rare. Pour un problème de réveil ou d'ordonnancement, `perf sched` et les tracepoints `sched:sched_switch`, `sched:sched_wakeup`, `irq:softirq_*` sont souvent plus utiles qu'un flame graph global.

**eBPF** attache des programmes vérifiés à des tracepoints, kprobes, uprobes, sockets, programmes XDP ou cgroups, avec des maps par cœur et un ring buffer vers l'espace utilisateur. C'est l'outil le plus précis pour corréler un événement noyau et un processus, mais chaque sonde a un coût et chaque map a une cardinalité. Les pièges sont classiques : une sonde placée sur une fonction appelée par paquet coûte par paquet ; une map indexée par flux explose en mémoire ; une `kprobe` sur une fonction en ligne ou renommée casse silencieusement au changement de noyau ; un programme qui écrit trop dans le ring buffer perd des événements et fausse l'analyse. Préférez les **tracepoints stables** aux kprobes, agrégez dans le noyau avec des maps `percpu`, échantillonnez avec un aléatoire, et mesurez toujours le surcoût en A/B. Les programmes eBPF exigent des privilèges contrôlés (`CAP_BPF`, `CAP_PERFMON` selon la version du noyau) ; une erreur du vérificateur est un signal de sécurité, pas un obstacle à contourner.

`perf` et ftrace lisent adresses et symboles : `kptr_restrict`, `perf_event_paranoid` et `lockdown` encadrent cet accès. En production, ouvrez ces droits à un compte dédié, pendant une fenêtre journalisée, puis refermez-les. Gardez aussi en tête la limite du **flame graph** : il montre où passe le CPU sur une durée, pas quand ni pourquoi un paquet a été retardé. Choisissez l'observation selon la question : « qui consomme le CPU ? » ou « pourquoi ce paquet est-il en retard ? », et non par habitude.

### 6.4 Captures bornées, diagnostic de bout en bout et analyse de trace

Une capture se dimensionne **avant** d'être lancée. Le débit écrit approximatif vaut `paquets/s × (snaplen + en-têtes de capture) × 8` bits/s. À 250 000 paquets/s avec un `snaplen` de 128 octets et 64 octets d'en-tête de capture, on écrit environ 48 Mo/s, soit 2,9 Go/min : une capture « de quelques minutes » peut remplir un disque et perturber les journaux. Avec un `snaplen` de 64 octets et un filtre limité à un port, le volume chute d'un ordre de grandeur. Le **filtre** doit être posé au plus tôt (`pcap-filter` compilé en BPF dans le noyau, ou filtre XDP/eBPF avant la pile), puis on borne le `snaplen`, la durée, la taille et la rotation. Pour un flux de marché, capturer les en-têtes et les numéros de séquence suffit à diagnostiquer les gaps ; pour un ordre, la conservation de la charge utile peut être une obligation réglementaire, à traiter avec chiffrement au repos, contrôle d'accès, rétention et journal d'accès.

```text
#Capture bornée : filtre strict, buffer noyau, rotation, arrêt automatique
tcpdump -i eth0 -nn -tttt -s 128 -B 131072 -C 200 -W 5 -G 60 \
  -w /data/captures/flow_%Y%m%d_%H%M%S.pcap 'udp port 12345 and host 10.20.0.5'
```

Les options dépendent de la version de `tcpdump` : `-B` fixe le buffer noyau en KiB, `-C` la rotation en Mo, `-W` le nombre de fichiers, `-G` la durée par fichier. Testez la commande sur une machine de référence. `dumpcap` gère les anneaux ; `tshark` peut n'écrire que des champs ciblés. Écrivez sur un disque dédié, surveillez l'espace libre et arrêtez automatiquement si le disque se remplit. En conteneur, vérifiez le namespace réseau et les capacités (`CAP_NET_RAW`, `CAP_NET_ADMIN`). Une capture oubliée est un risque de sécurité et une source de bruit.

Le vocabulaire du diagnostic doit être précis, car les remèdes diffèrent. Un **drop** est un rejet explicite (ring plein, buffer socket plein, limite de débit, ACL) ; une **perte** est un paquet qui n'arrive jamais à l'application (physique, switch, route, filtre, mauvaise session) ; un **retard** est un paquet livré plus tard que prévu (file, coalescing, ordonnanceur, réveil, verrou) ; une **attente applicative** est un paquet arrivé à temps mais traité tard (backlog, parsing, garbage collector, journal synchrone). Un même symptôme « p99 élevé » peut venir de ces quatre familles, et une capture qui montre un paquet tardif ne prouve pas que le réseau est coupable. Procédez dans l'ordre du chemin : trame arrivée ? NIC l'a-t-elle acceptée ? noyau l'a-t-il traitée ? socket l'a-t-elle reçue ? application l'a-t-elle lue et traitée ? chemin retour en cause ? À chaque étape, notez la métrique qui confirme ou **infirme** l'hypothèse, et ne changez qu'un paramètre à la fois.

Le cas de l'analyse de trace du module 6 illustre la méthode. Sur les arrivées `[0, 12, 23, 35, 50, 70, 95, 130, 180, 250]` µs avec un intervalle attendu de 12 µs, les intervalles sont `[12, 11, 12, 15, 20, 25, 35, 50, 70]` µs : le retard devient visible à partir du sixième paquet et culmine à 70 µs, avec un écart-type (`jitter`) d'environ 19,26 µs. Les séquences `1001` à `1006` puis `1008` à `1011` révèlent un trou `(1007, 1007)` : il y a à la fois **retard** et **perte**. Pour un flux de market data, un gap de séquence est plus grave qu'une arrivée tardive car l'application doit décider si elle peut continuer sur un état incomplet ou déclencher une récupération (snapshot, rejeu). Pour un flux à 10 000 messages/s, une fenêtre de 60 secondes donne 600 000 échantillons et rend un p999 interprétable ; pour un flux à 10 messages/s, un p99 sur une minute ne repose que sur quelques observations.

Enfin, le **coût de l'observation** est une variable de performance : comparez p99 et débit avec et sans instrumentation, à charge et durée égales. Si l'écart est du même ordre que le phénomène étudié, l'outil fait partie du problème : réduisez la granularité, échantillonnez, agrégez dans le noyau ou déportez la collecte vers un port miroir. Consignez commande, heure, version, résultat, limite et décision. Le piège final est de conclure trop vite sur un échantillon trop mince ou une capture qui a créé le retard qu'elle prétend mesurer.

> **À retenir** : Diagnostiquez du symptôme vers la mesure : compteurs en permanence, traces et captures déclenchées et bornées. Lisez les compteurs en deltas corrélés à la charge, distinguez drop, perte, retard et attente applicative, alignez tous les timestamps dans un même domaine, et vérifiez que l'outil d'observation ne crée pas la latence que vous cherchez.

## 5. L'application

**Objectifs du chapitre**

- Choisir le bon niveau de capture et de métriques sans perturber le chemin critique.
- Utiliser `tcpdump`, `tshark`, `perf`, `ftrace`, eBPF et les compteurs NIC pour localiser une latence.
- Distinguer perte, retransmission, drop, coalescing et attente applicative.
- Réaliser l'atelier : analyser une trace synthétique et produire un diagnostic.

**Mise en pratique guidée**

- **6.2 Atelier : Analyser une trace synthétique** — calculer les inter-arrivées, le jitter, les gaps de séquence et proposer un diagnostic.
  - Étapes : Décomposition de la latence et dimensionnement de capture

## 6. La vérification

1. Pourquoi faut-il plusieurs niveaux d'observation ?
2. Quels compteurs distinguent un drop NIC d'une perte applicative ?
3. Pourquoi les timestamps de capture peuvent-ils induire en erreur ?
4. Quand une capture complète est-elle justifiée, et comment la protéger ?
5. Que révèle un flame graph qu'un compteur global ne montre pas ?
6. Pourquoi la somme des p99 par étage ne donne-t-elle pas le p99 de bout en bout ?
7. Comment dimensionner une capture pour un flux à 500 000 paquets/s sans saturer le disque ?
8. Quels compteurs permettent de distinguer un drop de ring NIC d'un drop de backlog kernel et d'un drop de buffer socket ?
9. Quels sont les risques d'une sonde eBPF attachée à chaque paquet sur le chemin critique ?
10. Pourquoi un offset PTP stable mais faux ne se voit-il pas dans une mesure d'intervalle local ?

> **À retenir**
> Diagnostiquez du **symptôme vers la mesure** : compteurs, queues, traces, captures. Filtrez tôt, bornez le coût, vérifiez les horloges et ne confondez jamais perte, retard et attente applicative.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Choisir le bon niveau de capture et de métriques sans perturber le chemin critique.
> - Utiliser `tcpdump`, `tshark`, `perf`, `ftrace`, eBPF et les compteurs NIC pour localiser une latence.
> - Distinguer perte, retransmission, drop, coalescing et attente applicative.
> - Réaliser l'atelier : analyser une trace synthétique et produire un diagnostic.

**Durée** : 4 h · **Prérequis** : modules 1 à 5 · **Atelier associé** : analyse de traces.

## 6.0 Comprendre les concepts

### Vue d'ensemble

Diagnostiquer une latence, c'est un travail de **détective** : on a un symptôme (« le p99 monte »), plusieurs suspects (ring, IRQ, pile TCP, application, switch, horloge) et des instruments qui, chacun, éclairent un étage différent sans voir les autres.

Deux principes simples avant tout outil :

1. **Le symptôme n'est pas la cause.** Un `drop` compté sur la NIC, une latence applicative et un retard de timestamp peuvent décrire le même incident à trois endroits différents. Il faut relier les mesures par une **horloge commune** et un même instant.
2. **Observer change le système.** `tcpdump`, `perf` et eBPF consomment du CPU, des buffers et de la bande passante. Une capture complète pendant un pic peut créer la latence que vous cherchez. Préférez des fenêtres courtes, des filtres, des compteurs et des captures déclenchées.

```text
 symptôme (p99, drop, retransmission, latence applicative)
      │
      ▼
 [ compteurs NIC ]  →  drop matériel, erreur physique, ring plein ?
      │
      ▼
 [ noyau ]          →  softirq en retard, time_squeeze, retransmissions, socket bloqué ?
      │
      ▼
 [ application ]    →  file applicative, allocation, GC, verrou, réveil tardif ?
      │
      ▼
 [ réseau/externe ] →  switch, bourse, PTP, perte de lien ?
```

![Du symptôme à la preuve : les quatre étages à interroger et la règle de l'horloge commune](assets/10-diagnostic.svg)

Ce module fournit les outils de chaque étage (compteurs, `ss`, eBPF, `perf`, captures) et un playbook pour partir du symptôme sans se perdre.

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 5, savoir lire un en-tête UDP/TCP (ports, séquence, ACK), utiliser `tcpdump` et `ss` de base, et interpréter un percentile.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Observabilité multi-niveaux | Combiner compteurs matériels, métriques kernel, traces et captures | Chaque outil seul est soit trop coûteux, soit trop aveugle |
| Compteur NIC (`ethtool -S`) | Compteurs internes de la carte : drops, erreurs, pause, ring | Révèle une perte avant le kernel ou un ring saturé |
| Compteur kernel (`ss`, `nstat`) | Retransmissions, pertes, erreurs, files et RTT par socket | Distingue un problème réseau d'un problème applicatif |
| BPF / filtre de capture | Programme ou filtre qui ne copie que les paquets utiles | Un filtre trop tardif sature le CPU et le disque |
| AF_PACKET / raw socket | Accès kernel aux trames pour une capture ou un outil spécialisé | Puissant mais coûteux et sensible : à borner et protéger |
| Ring buffer de capture | File mémoire entre la NIC/kernel et l'outil de capture | Trop petite = drops de capture silencieux |
| `snaplen` | Nombre d'octets conservés par paquet | Garder 64 octets suffit pour les en-têtes, mais pas pour un FIX complet |
| Source de timestamp | Horloge système, NIC ou horodatage de capture | Deux captures avec des sources différentes ne se comparent pas |
| Gap de séquence | Numéro manquant dans un flux ordonné | Signature d'une perte, d'un filtre ou d'un décalage de capture |
| Attente / file | Temps passé entre réception et traitement applicatif | Un paquet arrivé à l'heure peut être traité trop tard |
| `perf` / `ftrace` / eBPF | Traces des fonctions, réveils et chemins chauds | Localise le kernel et les réveils quand les captures ne suffisent pas |
| Échantillonnage | Ne tracer qu'une fraction des événements | Réduit le coût, mais peut rater l'événement rare qui cause l'incident |
| Artefact de capture | Fichier borné, horodaté, avec version de config et source | Sans métadonnées, une trace n'est pas reproductible |

### Schéma : du symptôme à la preuve

```text
symptôme (p99, perte, ordre en retard)
   |
   +-> compteurs NIC : drops ? erreurs ? pause ? ring ?
   +-> compteurs kernel/socket : retrans ? rcvbuf ? rtt ?
   +-> métriques app : file, temps de décodage, attente risk
   +-> capture ciblée : le paquet est-il arrivé, quand, dans quel ordre ?
   +-> trace kernel/eBPF : réveil, ordonnanceur, fonction chaude
   |
   v
corréler MÊME fenêtre + MÊME source de temps -> hypothèse -> test borné
```

> **En production / hedge fund** : Les compteurs tournent en permanence car ils coûtent peu ; la capture est déclenchée par un seuil ou une erreur et limitée en durée, taille et filtre. Sur des flux d'ordres, la charge utile est chiffrée, l'accès aux captures est restreint et les artefacts sont conservés avec la version de configuration. On ne laisse jamais `tcpdump -w` sans limite sur un serveur critique.
>
> **Erreur de débutant** : Lancer une capture complète pendant un pic, lire des compteurs absolus sans delta, ou comparer un timestamp d'application avec un timestamp de capture sans vérifier leur source. La capture elle-même peut créer la latence que l'on cherche.
>
> **À savoir expliquer** : La question à laquelle répond chaque niveau : le paquet est-il arrivé (capture/compteur NIC), a-t-il été dropé (compteur), combien de temps a-t-il attendu (files/traces), quand l'application l'a-t-elle traité (métrique applicative). Expliquez aussi pourquoi une capture timée par le kernel ne prouve pas un timestamp matériel.

Observer un système à faible latence est un compromis : une capture complète peut saturer le disque, le CPU et la NIC ; un échantillonnage trop agressif rate l'événement rare. La bonne stratégie est **multi-niveaux** : compteurs matériels peu coûteux en permanence, métriques kernel agrégées, traces applicatives échantillonnées, captures déclenchées sur seuil ou sur erreur. Le diagnostic doit pouvoir répondre à : le paquet est-il arrivé ? quand ? a-t-il été dropé ? combien de temps est-il resté dans chaque file ? où l'application l'a-t-elle traité ?

Les **compteurs NIC** (`ethtool -S`) révèlent les drops, erreurs, pause frames et événements de ring. Les compteurs kernel (`ss -ti`, `nstat`, `netstat -s`) montrent retransmissions, pertes, erreurs de socket et files. Les **traces** (`perf`, `ftrace`, eBPF) montrent les fonctions, les réveils et les chemins chauds. Les **captures** (`tcpdump`, `tshark`, AF_PACKET) donnent le contenu et les timestamps, mais ajoutent du coût et peuvent exposer des données sensibles.

La **capture** doit être filtrée au plus tôt (BPF), bornée en taille et en durée, et si possible écrite sur un disque dédié. Pour un flux de marché, capturez les en-têtes ou un échantillon, pas nécessairement la charge utile complète. Pour un ordre, la traçabilité peut exiger la capture complète, mais avec chiffrement et contrôle d'accès. Ne laissez pas une capture `tcpdump -w` illimitée sur un serveur de production.

Les **timestamps** de capture ont leur propre précision : `tcpdump` peut utiliser l'horloge système ou un timestamp matériel selon l'option et la plateforme. Vérifiez la source avant de conclure. Une différence de 50 µs entre deux captures peut être une différence d'horloge, pas de réseau.

### Niveaux d'observabilité et budget d'instrumentation

Un système de trading se surveille par **couches découplées**, chacune répondant à une question différente avec un coût différent. La règle de conception est de rendre l'observation permanente quasi gratuite et l'observation profonde déclenchable à distance, sans jamais dépendre d'une capture pour savoir si le système est sain.

| Couche | Ce qu'elle prouve | Coût typique | Fréquence | Rétention |
|---|---|---|---|---|
| Physique/NIC | Trame reçue, CRC, pause, negotiation, lien | Quasi nul (registres) | 1 s à 10 s | Semaines |
| Ring/pilote | Débit accepté, drops, coalescing, NAPI | Faible | 1 s à 10 s | Semaines |
| Kernel/socket | Files, retransmissions, erreurs, wakeups | Faible à moyen | 1 s à 10 s | Jours à semaines |
| Application | Latence par étage, gaps, profondeur de traitement | Moyen (compteurs/percpu) | 100 ms à 1 s | Jours |
| Trace ponctuelle | Chemin exact d'un paquet ou d'un échec | Moyen à élevé | Déclenchée (minutes) | Heures à jours |
| Capture paquet | Contenu, séquence, acquittement, timing fin | Élevé (CPU, disque, I/O) | Déclenchée et bornée | Minutes à heures |

Le **budget d'instrumentation** se chiffre : sur un cœur à 3,2 GHz, viser moins de 0,5 % de CPU pour les compteurs permanents, moins de 2 % pour un échantillonnage `perf` à 99 Hz pendant un diagnostic, et accepter ponctuellement 5 à 15 % pour une capture complète déclenchée sur un serveur dédié au diagnostic. Ces valeurs se mesurent en comparant le débit et le p99 avec et sans instrumentation, à charge identique, sur une machine de référence. Une instrumentation non mesurée est une hypothèse, pas une garantie.

Trois principes évitent la dérive : **borner** chaque source (taille, durée, cardinalité des labels), **séparer** le chemin de collecte du chemin critique (buffer asynchrone, disque dédié, collecte hors bande) et **corréler** par un identifiant commun (session, séquence, timestamp matériel). Les métriques agrégées disent « quelque chose se dégrade » ; seules des traces ou une capture bornée disent « ce paquet-là, à cet étage-là ».

### Compteurs NIC et lecture cohérente

`ethtool -S eth0` expose des compteurs qui n'ont pas tous la même sémantique. Distinguez les compteurs **de reception** (`rx_packets`, `rx_bytes`, `rx_discards`, `rx_errors`, `rx_missed_errors`, `rx_out_of_buffer`, `rx_no_buffer_count` selon le pilote), les compteurs **de transmission** (`tx_discards`, `tx_errors`, `tx_timeout`), les compteurs **de pause et de contrôle** (`rx_pause`, `tx_pause`, `rx_prio*_pause`), et les compteurs **par queue** quand le pilote les expose. Un `rx_missed_errors` qui augmente indique généralement un ring plein ou un CPU incapable de vider les descripteurs, pas une erreur physique ; un compteur CRC/FCS qui augmente indique un problème de câble, d'optique ou de transceiver. Un `tx_discards` peut venir d'un ring TX plein ou d'une politique de queue.

Les compteurs matériels sont souvent des entiers 32 bits qui **débordent** (wrap) et ne sont pas lus atomiquement. Collectez par delta sur une fenêtre courte, avec un compteur 64 bits ou une gestion explicite du wrap, et évitez de comparer des instantanés pris à des moments différents sur deux machines sans tenir compte du décalage. `ethtool -S --json` (si votre version le supporte) facilite l'export vers le collecteur ; sinon normalisez la sortie texte. Complétez par `ethtool -g` (tailles de rings), `ethtool -c` (coalescing), `ethtool -l` (queues), `ethtool -T` (timestamping) et `ethtool -i` (pilote, firmware, bus).

Côté kernel, `/proc/net/softnet_stat` expose par cœur les paquets traités, les drops de backlog (`dropped`), les `time_squeeze` (budget NAPI épuisé) et les `cpu_collision`. Un `time_squeeze` élevé signifie que le polling NAPI n'a pas vidé le ring dans son budget : augmentez `net.core.netdev_budget` ou `net.core.netdev_budget_usecs` avec prudence, ou réduisez la charge par queue. `/proc/net/snmp` et `/proc/net/netstat` donnent les compteurs TCP/UDP/IP (retransmissions, `RcvbufErrors`, `InErrors`, `ListenDrops`), `nstat -az` fournit les deltas et les compteurs désactivés, et `ss -ti` montre pour chaque socket la fenêtre, le RTT, la cwnd, les retransmissions, le `bytes_acked` et l'état des files. `/proc/net/sockstat` et `ss -tm` complètent la vue mémoire (`mem` en pages, bloc `skmem`: `r/rb/t/tb/w/bl/d`) : une file pleine ou une allocation qui grimpe sans hausse de sockets désigne une application lente. Attention : `ss` échantillonne un instant, il ne remplace pas une série temporelle.

| Indice observé | Première hypothèse | Contre-mesure de diagnostic |
|---|---|---|
| `rx_out_of_buffer` en hausse | Ring RX trop petit ou cœur trop lent | Baisser la charge par queue, augmenter le ring, vérifier IRQ/NAPI |
| `time_squeeze` en hausse | Budget NAPI insuffisant ou rafale | Mesurer le débit par cœur, ajuster budget, répartir les flux |
| `RcvbufErrors` / drops socket | Buffer applicatif plein, lecture trop lente | `ss -ti`, temps de traitement, taille de file, ralentir l'amont |
| Retransmissions TCP en hausse | Perte, congestion, ou RTT mal estimé | `ss -ti`, compteurs NIC/switch, capture TCP ciblée |
| CRC/FCS en hausse | Physique, optique, transceiver | Remplacer câble/optique, vérifier température et FEC |
| Pause frames en hausse | Congestion aval, buffer switch | Vérifier queues, PFC/ECN, débits et priorités |

### eBPF, perf et ftrace : portée, coût et sécurité

Les trois outils n'observent pas au même endroit. **ftrace** trace des fonctions du noyau et des événements prédéfinis ; `function_graph` donne un graphe d'appels très riche mais très coûteux, à réserver à un appel ciblé et à une durée courte. **perf** échantillonne des cycles, des cache-misses, des branches ou des événements logiciels et produit des profils statistiques ; `perf stat -a -- sleep 5` donne les compteurs matériels, `perf record -F 99 -g` un profil à 99 Hz, `perf top` une vue live. Un échantillonnage à 1 000 Hz sur tous les cœurs peut déjà dégrader un système déjà tendu ; commencez bas et augmentez seulement si le phénomène est rare. **eBPF** attache des programmes à des tracepoints, kprobes, uprobes, sockets, XDP ou cgroups, avec des maps par cœur et un ring buffer vers l'espace utilisateur. C'est l'outil le plus précis pour corréler un événement noyau et un PID, mais chaque sonde ajoute un coût et chaque map a une cardinalité.

Les pièges de l'eBPF sont classiques : une sonde sur une fonction appelée par paquet coûte par paquet ; une map avec une clé par flux explose en mémoire ; une sonde `kprobe` sur une fonction inline ou changée de nom casse silencieusement au changement de noyau ; un programme qui écrit trop dans un ring buffer perd des événements et fausse l'analyse. Préférez les **tracepoints stables** aux kprobes quand ils existent, agrègez dans le noyau avec des maps `percpu`, échantillonnez avec `bpf_get_prandom_u32()` ou un compteur, et mesurez toujours le surcoût par une comparaison A/B. Les programmes eBPF doivent être chargés avec des privilèges contrôlés (`CAP_BPF`, `CAP_PERFMON` selon la version du noyau) et le vérificateur impose des limites de complexité ; une erreur de vérification est un signal de sécurité, pas un obstacle à contourner.

`perf` et ftrace lisent aussi des adresses et des symboles : `kptr_restrict`, `perf_event_paranoid` et le verrouillage du noyau (`lockdown`) encadrent cet accès. Sur un serveur de production, ouvrez ces droits à un compte dédié, pendant une fenêtre définie, avec journalisation. Pour un problème de réveil ou d'ordonnancement, `perf sched` et les tracepoints `sched:sched_switch`, `sched:sched_wakeup`, `irq:softirq_*` sont plus adaptés qu'un flame graph global. Pour un problème d'allocation ou de verrou dans l'application, `perf record -g` avec symboles et un filtre de PID, ou des uprobes ciblées, sont préférables à une trace système complète. Enfin, un **flame graph** agrège des échantillons sur une durée : il montre où le CPU passe, pas quand ni pourquoi un paquet précis a été retardé. Un pic de latence invisible sur la moyenne CPU peut venir d'un réveil, d'un verrou ou d'une IRQ, que le flame graph ne met pas en évidence sans événements dédiés.

### Captures bornées et maîtrise du risque

Une capture se dimensionne avant d'être lancée. Le débit écrit vaut approximativement `paquets/s × (snaplen + en-têtes de capture) × 8` bits/s. À 250 000 paquets/s avec un snaplen de 128 octets et 64 octets d'en-tête de capture, on écrit environ 48 Mo/s, soit 2,9 Go/min : une capture « de quelques minutes » peut remplir un disque et perturber l'écriture des journaux. Avec un snaplen de 64 octets et un filtre limité à un port, le volume peut chuter d'un ordre de grandeur. Il faut donc choisir : le filtre **au plus tôt** (expression `pcap-filter` compilée en BPF dans le noyau, ou filtre XDP/eBPF avant la pile), le **snaplen** (en-têtes seuls pour le diagnostic, charge utile seulement si l'audit l'exige), la **durée**, la **taille** et la **rotation**.

```text
# Capture bornée : filtre strict, ring buffer, rotation, arrêt automatique
tcpdump -i eth0 -nn -tttt -s 128 -B 131072 -C 200 -W 5 -G 60 \
  -w /data/captures/flow_%Y%m%d_%H%M%S.pcap 'udp port 12345 and host 10.20.0.5'
```

Les options ci-dessus sont illustratives et dépendent de la version : `-B` fixe le buffer kernel en KiB, `-C` la taille de rotation en Mo, `-W` le nombre de fichiers, `-G` la durée par fichier. Vérifiez toujours la sémantique exacte de votre `tcpdump` avant de l'utiliser en production et testez la commande sur une machine de référence. `dumpcap` (Wireshark) gère nativement des anneaux de fichiers et des limites ; `tshark` permet d'écrire des champs ciblés plutôt que des paquets complets, ce qui réduit souvent le volume et l'exposition. Pour un flux de marché, capturer les en-têtes et les numéros de séquence suffit à diagnostiquer les gaps ; pour un ordre, la conservation de la charge utile peut être une obligation réglementaire, à traiter alors avec chiffrement au repos, contrôle d'accès, durée de rétention et journal d'accès.

La capture ne doit pas être un composant critique : disque dédié ou partition réservée, écriture asynchrone, surveillance de l'espace libre et arrêt automatique si le disque se remplit. Évitez de capturer sur le même disque que les journaux d'audit et le binaire ; évitez `-w -` vers un tube lent. En conteneur, vérifiez le namespace réseau et les permissions (`CAP_NET_RAW` ou `CAP_NET_ADMIN` selon l'outil), sinon la capture est vide ou voit le mauvais trafic. Enfin, une capture contient des données sensibles : chiffrez les fichiers au repos, limitez les accès par rôle, notez qui a capturé quoi et pourquoi, et supprimez selon la politique de rétention. Une capture oubliée est à la fois un risque de sécurité et une source de bruit de mesure.

### Diagnostic de bout en bout : drops, retards, pertes

Le vocabulaire doit être précis, car les remédiations diffèrent. Un **drop** est un rejet explicite (ring plein, buffer socket plein, limite de débit, ACL) ; une **perte** est un paquet qui n'arrive jamais à l'application (physique, switch, route, filtre, mauvaise session) ; un **retard** est un paquet livré mais plus tard que prévu (queue, coalescing, ordonnanceur, réveil, verrou) ; une **attente applicative** est un paquet arrivé à temps mais traité tard (backlog, parsing, GC, journal synchrone). Un même symptôme « p99 élevé » peut venir de chacune de ces quatre familles, et une capture qui montre un paquet tardif ne prouve pas que le réseau est coupable.

Procédez dans l'ordre du chemin : (1) la trame est-elle arrivée ? compteurs PHY/CRC/FEC et compteurs de réception ; (2) la NIC l'a-t-elle acceptée ? `rx_out_of_buffer`, ring, pauses ; (3) le kernel l'a-t-il traitée ? `softnet_stat`, `time_squeeze`, IRQ, RPS/NAPI ; (4) la socket l'a-t-elle reçue ? `ss -ti`, `RcvbufErrors`, retransmissions, fenêtre ; (5) l'application l'a-t-elle lue et traitée ? temps de file applicative, timestamps d'entrée/sortie, CPU, verrous, logs ; (6) le chemin retour ou la sortie est-il en cause ? queues TX, pacing, sessions, acquittement. À chaque étape, notez la métrique qui **infirme** ou **confirme** l'hypothèse. Ne changez qu'un paramètre à la fois et comparez la distribution complète, pas seulement la moyenne.

| Signature observée | Où regarder d'abord | Ce que cela élimine |
|---|---|---|
| Gaps de séquence sans drop NIC | Switch, multicast, filtre, buffer app | Ring NIC et CPU local si compteurs propres |
| Drops NIC avec CPU bas | Ring, rafale, pause, NAPI | Application et parsing |
| CPU à 100 % sur un cœur, IRQ concentrées | Affinité IRQ, RSS, isolation | Réseau et horloge |
| p99 élevé, p50 stable, pas de drop | Queue, coalescing, réveil, verrou | Perte de paquets |
| Timestamps incohérents entre deux points | Source d'horloge, dérive, offset | Latence réseau réelle |
| Retransmissions TCP et RTT stable | Perte amont, congestion, buffer | Application seule |

### Analyse de trace et décomposition de la latence

Une trace utile relie des événements dans un **même domaine temporel**. Le timestamp matériel de la NIC (`SO_TIMESTAMPING` avec `SOF_TIMESTAMPING_RX_HARDWARE`) date la réception au plus près de la PHY ; le timestamp logiciel date la remise à la pile ou à la socket ; le timestamp applicatif date la lecture ou la décision. Si vous mélangez une horloge PTP et une horloge murale non synchronisée, vous mesurez l'écart entre horloges, pas la latence. Deux méthodes saines : convertir tous les timestamps vers un domaine commun avec un offset mesuré et une incertitude, ou comparer des intervalles dans un même domaine (latence NIC-à-NIC, ou application-à-application) et documenter la partie non couverte.

Décomposez ensuite la latence en **segments additifs** : `t_phy → t_ring → t_kernel → t_socket → t_app_read → t_decision → t_tx_queue → t_wire`. Chaque segment doit être mesurable ou borné par une hypothèse explicite. La somme des segments doit retrouver la latence totale à quelques microsecondes près ; un écart important révèle une horloge décalée, un segment manquant (par exemple le temps passé dans un proxy ou un switch) ou une erreur de définition. Pour les flux UDP de marché, la séquence permet de détecter les pertes que la NIC ne voit pas ; pour TCP, les numéros de séquence et d'acquittement permettent de distinguer retransmission, déséquencement et attente de fenêtre.

Le **coût de l'observation** doit être mesuré comme une variable de performance : une capture `tcpdump` sur un flux à fort débit peut ajouter des copies, des réveils et de la pression disque ; un `perf record` à fréquence élevée peut masquer ou créer des pics ; un `bpftrace` avec une sortie par paquet peut saturer le ring buffer. La méthode est simple : mesurer le p99 et le débit sans instrumentation, puis avec, sur la même charge et la même durée. Si l'écart est du même ordre que le phénomène étudié, l'outil fait partie du problème. Dans ce cas, réduisez la granularité (agrégation dans le noyau, échantillonnage, filtre plus strict), déportez la collecte ou utilisez un port miroir sur un switch vers une machine d'analyse.

## 6.1 Du symptôme à la mesure

| Symptôme | Première mesure | Piège |
|---|---|---|
| p99 élevé, moyenne correcte | histogramme, queue, drops | Regarder seulement la moyenne |
| Perte de messages | séquences, compteurs NIC/kernel | Confondre perte et retard |
| Jitter | inter-arrivée, réveils, IRQ | Capture trop lente |
| Débit plafonné | BDP, fenêtre, retransmissions | Buffer trop grand |
| Latence applicative | traces, timestamps, profilage | Mélanger les horloges |
| CPU saturé | `perf top`, flame graph, IRQ | Optimiser sans profil |

Commandes utiles (à adapter, certaines sont coûteuses) :

```bash
tcpdump -i eth0 -nn -tttt -c 1000 'udp port 12345'
tshark -i eth0 -f 'tcp port 4001' -T fields -e frame.time_epoch -e tcp.seq -e tcp.ack
ss -ti
ss -tm
cat /proc/net/sockstat
cat /proc/net/softnet_stat
nstat -az
perf top
perf record -g -p <pid> -- sleep 10
perf script | stackcollapse-perf.pl | flamegraph.pl > flame.svg
bpftrace -e 'tracepoint:syscalls:sys_enter_recvfrom { @[pid] = count(); }'
```

### Matrice de métriques par couche

Une métrique utile est **actionnable**, **peu coûteuse** et **attribuable** à une couche. Le tableau ci-dessous sert de point de départ pour un tableau de bord et pour un runbook. Les seuils doivent être dérivés du budget de latence et de la baseline, pas copiés d'un autre système.

| Couche | Métriques minimales | Seuil d'alerte typique | Piège |
|---|---|---|---|
| Lien/NIC | Débit RX/TX, erreurs, CRC, pause, drops, rings | Drops > 0, CRC > 0, pause soutenue | Compteurs cumulés non remis à zéro |
| Files kernel | `softnet_stat` drops, `time_squeeze`, backlog | Toute hausse de drop ou de squeeze | Confondre avec des drops NIC |
| TCP/socket | Retransmissions, RTT, cwnd, `RcvbufErrors`, bytes ack | Retrans > baseline ou RTT soutenu | RTT moyen masque les pics |
| Application | Latence par étage, profondeur de file, gaps, taux d'erreur | p99 > budget, gap > 0, file > borne | Mesurer seulement la moyenne |
| Horloge | Offset PTP, dérive, état de verrouillage, source active | Offset > seuil, holdover prolongé | Comparer deux horloges non alignées |
| Sécurité | Échecs d'authentification, accès aux secrets, audit | Anomalie ou pic d'échecs | Journal synchrone sur le chemin chaud |

### Playbooks d'incident ciblés

**Playbook 1 : p99 en hausse, débit stable, aucun drop.** Qualifier la fenêtre et le flux touché, vérifier si le p50 a bougé (dégradation globale) ou seulement la queue (phénomène transitoire). Regarder la profondeur de file applicative, les réveils (`perf sched`), le coalescing, les IRQ et l'offset PTP. Une capture bornée de 10 secondes sur un port ciblé permet de chercher un motif périodique (GC, snapshot, timer, rotation de log, collecte de métriques). Comparer avec la même heure la veille pour distinguer une charge récurrente d'un changement de configuration. Ne redémarrez pas avant d'avoir conservé les compteurs et les journaux.

**Playbook 2 : gaps de séquence sans drop NIC.** Vérifier d'abord si le flux est multicast : un switch peut dropper discrètement sur une queue congestionnée, ou le flux peut être filtré par une ACL ou un IGMP mal rejoint. Côté hôte, vérifier `ethtool -S`, `softnet_stat`, les filtres matériels et les compteurs par queue. Côté application, vérifier la détection de gap, la politique de récupération (snapshot, replay) et les journaux. Si les gaps sont corrélés à une charge CPU ou à une capture, le problème est local ; s'ils sont corrélés à un switch ou à un autre abonné, le problème est réseau ou émetteur.

**Playbook 3 : jitter et réveils.** Mesurer les inter-arrivées à la NIC et à l'application, puis comparer à la périodicité attendue. Vérifier `isolcpus`/`nohz_full`, l'affinité des IRQ, `irqbalance`, les C-states, la fréquence, les migrations de threads et les verrous de l'application. Un jitter qui augmente avec la charge sans perte est souvent un problème d'ordonnanceur ou de mémoire (NUMA, TLB, allocation) plutôt que de réseau. `perf sched latency` et les tracepoints de réveil donnent la distribution des attentes ; l'objectif est de savoir si le retard naît avant ou après la lecture de la socket.

**Playbook 4 : capture suspectée de dégrader le service.** Comparer la latence et le CPU avec et sans capture sur une fenêtre courte, réduire le snaplen et le filtre, déplacer l'écriture sur un disque dédié, vérifier que le ring buffer de capture ne déborde pas (`-B`) et que le disque n'est pas saturé. Si le service est déjà en incident, arrêter la capture permanente, conserver les fichiers utiles et passer à une capture déclenchée. Une capture ne doit jamais être la seule source de vérité : les compteurs doivent rester disponibles.

**Playbook 5 : saut d'horloge ou offset PTP.** Vérifier la source active, l'état de verrouillage, la bascule grandmaster, l'historique de l'offset et la présence d'un holdover. Un saut de plusieurs dizaines de microsecondes invalide les mesures de latence de la fenêtre : marquez les données concernées, ne comparez pas des runs avant/après sans recalibrer, et vérifiez si l'application utilise une horloge monotone ou l'heure réelle. Un offset stable mais faux décale toutes les mesures de la même quantité ; une dérive lente fausse les tendances longues.

**Playbook 6 : saturation d'un cœur ou IRQ storm.** Identifier le cœur chaud (`mpstat -P ALL`, `/proc/interrupts`, `softnet_stat`), la source (IRQ NIC, softirq, timer, processus), et si les flux sont correctement répartis. Vérifier RSS/RPS/RFS, le nombre de queues, l'affinité des IRQ et la présence d'un processus de capture ou de supervision sur le même cœur. Une IRQ storm peut venir d'un pilote, d'un firmware, d'un lien instable ou d'un flux mal filtré ; ne masquez pas l'IRQ sans comprendre la source. Toute correction doit être suivie d'une mesure de p99 et de drops sur une durée représentative.

### Analyse de trace : méthode reproductible

1. **Geler le périmètre** : noter l'heure, le flux, le nombre de messages, la version du binaire et de la configuration, les changements récents.
2. **Préserver** : copier les compteurs NIC, `ss -ti`, `nstat`, `/proc/interrupts`, les journaux applicatifs et l'offset PTP avant toute modification.
3. **Échantillonner** : choisir une fenêtre courte et représentative, avec un filtre strict et un débit d'écriture borné.
4. **Aligner** : convertir les timestamps vers un domaine commun documenté ; conserver l'incertitude de conversion.
5. **Décomposer** : calculer les segments de latence et les gaps ; rechercher périodicité, corrélation avec la charge et avec les IRQ.
6. **Tester** : une hypothèse, un changement, une mesure ; comparer p50, p99, p999, drops et erreurs.
7. **Tracer** : consigner la commande exacte, l'heure, le résultat, la limite de l'expérience et la décision.

Le piège classique est de **conclure trop vite** : un paquet vu tardivement dans une capture peut être un artefact de la capture, un paquet manquant dans une trace peut être un filtre trop strict, et un p99 calculé sur peu d'échantillons peut être dominé par un seul événement. Pour un flux à 10 000 messages/s, une fenêtre de 60 secondes donne 600 000 échantillons, ce qui rend un p999 interprétable ; pour un flux à 10 messages/s, un p99 sur une minute ne repose que sur quelques observations. Indiquez toujours le nombre d'échantillons et l'intervalle de confiance approximatif.

## 6.2 Atelier : Analyser une trace synthétique

**Objectif** : calculer les inter-arrivées, le jitter, les gaps de séquence et proposer un diagnostic.

```python
from __future__ import annotations

import statistics


arrivals_us = [0, 12, 23, 35, 50, 70, 95, 130, 180, 250]
sequences = [1001, 1002, 1003, 1004, 1005, 1006, 1008, 1009, 1010, 1011]
expected_interval_us = 12.0
gaps = [b - a for a, b in zip(arrivals_us, arrivals_us[1:])]
late = [gap for gap in gaps if gap > expected_interval_us * 1.5]
missing = [
    (a + 1, b - 1)
    for a, b in zip(sequences, sequences[1:])
    if b != a + 1
]
jitter_us = statistics.pstdev(gaps)
print(f"paquets={len(arrivals_us)} gaps={gaps}")
print(f"gap_max_us={max(gaps)} jitter_us={jitter_us:.2f} retards={late}")
print(f"sequences_manquantes={missing}")
print(f"diagnostic={'gap de sequence' if missing else 'latence'}")
```

**Travail demandé** :

1. Pourquoi un gap de séquence est-il plus grave qu'une arrivée tardive pour un flux de market data ? Que doit faire l'application ?
2. Ajoutez un timestamp matériel et un timestamp applicatif ; comment calculer la latence d'ingestion et la latence de traitement ?
3. Le jitter augmente mais les gaps sont stables. Quelles causes privilégiez-vous : réseau, IRQ, ordonnanceur, application ?
4. Proposez une politique de capture pour un flux d'ordres et un flux de market data. Quelles données masquez-vous ?
5. Comment vérifier que la capture elle-même ne crée pas la latence observée ?

**Résultat attendu** : `paquets=10 gaps=[12, 11, 12, 15, 20, 25, 35, 50, 70]`, `gap_max_us=70 jitter_us=19.26 retards=[20, 25, 35, 50, 70]`, `sequences_manquantes=[(1007, 1007)]`, `diagnostic=gap de sequence`. Le jitter et les retards indiquent une perturbation à partir du paquet 6 ; le gap de séquence confirme une perte.

### Décomposition de la latence et dimensionnement de capture

Le script ci-dessous reprend une trace horodatée dans un même domaine PTP et calcule les segments de latence, le p99 de bout en bout et le coût de capture correspondant. Il illustre deux règles : un percentile par étage ne s'additionne pas pour donner le percentile de bout en bout (les pires paquets diffèrent souvent selon l'étage), et le débit d'écriture d'une capture se calcule avant de lancer l'outil.

```python
from __future__ import annotations

import math


hw_rx = [0, 12, 23, 35, 50, 70, 95, 130, 180, 250]
app_rx = [9, 21, 33, 46, 62, 83, 109, 145, 196, 267]
decision = [24, 37, 49, 63, 80, 102, 129, 166, 218, 290]
wire_tx = [31, 45, 57, 72, 89, 112, 140, 178, 231, 304]


def pct(values: list[float], q: float) -> float:
    ordered = sorted(values)
    index = max(0, math.ceil(q / 100 * len(ordered)) - 1)
    return ordered[index]


wire_to_app = [a - h for h, a in zip(hw_rx, app_rx)]
processing = [d - a for a, d in zip(app_rx, decision)]
tx_path = [w - d for d, w in zip(decision, wire_tx)]
total = [w - h for h, w in zip(hw_rx, wire_tx)]
print(
    f"n={len(total)} total_p99_us={pct(total, 99)} total_max_us={max(total)}"
)
print(
    f"wire_to_app_p99_us={pct(wire_to_app, 99)} "
    f"processing_p99_us={pct(processing, 99)} tx_p99_us={pct(tx_path, 99)}"
)
dominant = "wire_to_app" if pct(wire_to_app, 99) >= pct(processing, 99) else "traitement"
print(f"etage_dominant={dominant}")

pps = 250_000
snaplen = 128
overhead = 64
mb_per_s = pps * (snaplen + overhead) / 1_000_000
print(f"capture_mb_par_s={mb_per_s:.1f} capture_60s_go={mb_per_s * 60 / 1000:.2f}")
```

Sortie attendue :

```text
n=10 total_p99_us=54 total_max_us=54
wire_to_app_p99_us=17 processing_p99_us=23 tx_p99_us=14
etage_dominant=traitement
capture_mb_par_s=48.0 capture_60s_go=2.88
```

Ici le p99 de bout en bout (54 µs) est égal à la somme des p99 par étage (17 + 23 + 14 = 54) par coïncidence sur cet échantillon ; en général la somme des p99 par étage surestime le p99 global car les paquets lents ne sont pas les mêmes à chaque étage. Pour interpréter, calculez toujours le percentile sur la latence totale **par paquet**, puis regardez la contribution des étages sur les paquets du dernier centile. La capture coûte 48 Mo/s, soit 2,88 Go en une minute : sans rotation ni disque dédié, elle peut saturer le stockage et fausser l'incident.

### Lecture pas à pas des commandes de capture et du diagnostic

| Étape / commande | Ce qu'elle fait | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| `tcpdump -i <if> -nn -tt -s <snaplen> -c <N>` | Capture bornée, sans résolution DNS, avec date et taille limitée | N paquets, horodatage, ports visibles | Sans `-c`/`-G`, la capture tourne indéfiniment ; `-s 0` copie tout |
| Filtre BPF (`host`, `port`, `tcp[tcpflags]`) | Ne copie que le flux utile | Volume réduit et ciblé | Un filtre trop restrictif masque le paquet d'erreur (ICMP, RST) |
| `tshark -r ... -T fields` | Extrait les champs et l'horodatage d'un pcap | Séquences, ACK, délais, retransmissions | Les timestamps restent ceux de la capture, pas ceux de la NIC |
| `ss -tin` | Lit les files, RTT, `cwnd`, `retrans`, `unacked` | Une socket avec file anormalement remplie | Un instantané unique ne montre pas l'évolution |
| `nstat -az` / `ethtool -S` | Compteurs cumulés kernel et NIC | `TcpRetransSegs`, drops, `time_squeeze` en delta | Lire des valeurs absolues au lieu de deltas corrélés au débit |
| `perf` / `ftrace` / eBPF | Trace les réveils, fonctions chaudes et chemins kernel | Latence entre réception et réveil applicatif | Coût de la trace lui-même ; échantillonner et borner |
| Script du TP 6 | Trie les arrivées, calcule gaps, jitter et retards | `paquets=10`, `gap_max_us=70`, `sequences_manquantes=[(1007, 1007)]` | Confondre jitter réseau et attente applicative dans la même mesure |
| Verdict | Croise gap de séquence et retards | `diagnostic=gap de sequence` | Un gap de capture peut venir de la capture elle-même : vérifiez ses drops |

En diagnostic réel, commencez par les compteurs (peu coûteux), puis capturez sur un seuil et sur une fenêtre courte. Pour chaque anomalie, notez la source du timestamp et l'endroit exact où il est pris. Un `gap` de séquence prouve une perte dans le flux observé, pas nécessairement dans le réseau : il peut venir de la capture, d'un filtre ou d'un buffer applicatif.

### Dépannage

- **Capture vide** : filtre trop restrictif, interface incorrecte ou trafic sur un autre namespace.
- **Timestamps incohérents** : source d'horloge différente entre capture et application.
- **Capture qui sature le CPU** : filtre BPF plus strict, snaplen réduit, écriture disque dédiée, échantillonnage.

## 6.3 Quiz

1. Pourquoi faut-il plusieurs niveaux d'observation ?
2. Quels compteurs distinguent un drop NIC d'une perte applicative ?
3. Pourquoi les timestamps de capture peuvent-ils induire en erreur ?
4. Quand une capture complète est-elle justifiée, et comment la protéger ?
5. Que révèle un flame graph qu'un compteur global ne montre pas ?
6. Pourquoi la somme des p99 par étage ne donne-t-elle pas le p99 de bout en bout ?
7. Comment dimensionner une capture pour un flux à 500 000 paquets/s sans saturer le disque ?
8. Quels compteurs permettent de distinguer un drop de ring NIC d'un drop de backlog kernel et d'un drop de buffer socket ?
9. Quels sont les risques d'une sonde eBPF attachée à chaque paquet sur le chemin critique ?
10. Pourquoi un offset PTP stable mais faux ne se voit-il pas dans une mesure d'intervalle local ?

> **À retenir**
> Diagnostiquez du **symptôme vers la mesure** : compteurs, queues, traces, captures. Filtrez tôt, bornez le coût, vérifiez les horloges et ne confondez jamais perte, retard et attente applicative.
<!-- DETAIL:FIN -->
