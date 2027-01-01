# Module 5 : Horodatage, PTP et synchronisation

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

Deux ordinateurs ne mesurent une durée correctement que s'ils partagent le même temps. **PTP** synchronise les horloges en échangeant quatre timestamps :

- `t1` : départ de la référence ; `t2` : arrivée chez vous ;
- `t3` : départ de votre retour ; `t4` : arrivée chez la référence ;
- `offset = ((t2 − t1) − (t4 − t3)) / 2`.

Trois pièges : l'**offset** (décalage constant), la **dérive** (l'écart grandit, exprimé en ppm) et le **jitter** (variation rapide). Et ne mélangez jamais deux horloges non converties : `CLOCK_REALTIME` peut sauter, `CLOCK_MONOTONIC` mesure une durée locale, la **PHC** de la carte date les paquets au plus près du fil.

![Échange PTP entre un Grandmaster et un serveur : timestamps t1 à t4, offset et délai aller-retour](assets/05-ptp.svg)

## 3. La construction mentale

![Échange PTP et domaines d'horloge](assets/diagrams/ptp.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **5.1 Quatre domaines de temps à ne jamais mélanger**
- **5.2 PTP, BMCA et le rôle des switches**
- **5.3 Offset, dérive, jitter et holdover : lire les chiffres**
- **5.4 Mettre en œuvre, surveiller et sécuriser le temps**

## 4. Le mécanisme réel

### 5.1 Quatre domaines de temps à ne jamais mélanger

Une mesure de latence n'a de sens que si l'on sait **quelle horloge** date chaque événement. Sur une machine de trading cohabitent plusieurs domaines de temps, qui ne reculent pas au même rythme et ne partagent pas la même origine. Le **TSC** (*Time Stamp Counter*) est un compteur de cycles du processeur : il offre une résolution de quelques nanosecondes et un coût de lecture très faible, mais sa fréquence varie avec le turbo et les états de veille, et il n'est pas nécessairement synchronisé entre sockets ou entre machines. Il faut donc vérifier sa constance (`constant_tsc`, `nonstop_tsc` dans `/proc/cpuinfo`) et ne l'utiliser que pour des durées locales, jamais pour comparer deux serveurs. **`CLOCK_MONOTONIC`** est une horloge qui ne recule jamais depuis le démarrage : elle convient aux mesures de durée et aux délais internes. **`CLOCK_REALTIME`** suit l'heure murale UTC et peut sauter lors d'un ajustement NTP ou PTP : utile pour corréler des journaux, dangereuse pour mesurer un intervalle pendant un rattrapage d'heure. Enfin, la **PHC** (*PTP Hardware Clock*) est l'horloge matérielle intégrée à la carte réseau, visible sous `/dev/ptpN` ; elle peut être asservie par PTP et sert de référence au **timestamping matériel**.

Le **timestamping matériel** (*hardware timestamping*) date une trame au plus près de la carte réseau, à l'émission ou à la réception. Le **timestamping logiciel**, lui, date le paquet lorsqu'il atteint la pile ou la socket : il inclut mécaniquement le réveil, l'ordonnanceur, les interruptions et les copies. La différence est considérable sur un flux de market data : un timestamp matériel situe l'arrivée du paquet à quelques dizaines de nanosecondes du fil, tandis qu'un timestamp applicatif mesure tout le chemin parcouru jusqu'à la lecture. Attention toutefois : un timestamp matériel n'est pas magique. Il suppose que la PHC est elle-même synchronisée sur une référence commune, que le pilote et la NIC exposent le bon point de référence (MAC, PHY ou SerDes), et que l'application convertit correctement ce temps dans son domaine. Un timestamp NIC comparé directement à un timestamp applicatif sans conversion produit des latences négatives ou des distributions absurdes ; c'est le premier symptôme d'un mélange de domaines.

| Source de temps | Origine | Résolution / portée | Usage typique | Piège |
|---|---|---|---|---|
| TSC | Cycles CPU | ns, local au cœur/socket | Durées très courtes | Turbo, migration de cœur, non synchronisé entre machines |
| `CLOCK_MONOTONIC` | Noyau, depuis le boot | ns, local à la machine | Mesure de durées, timeouts | Ne se compare pas entre machines |
| `CLOCK_REALTIME` | Noyau, UTC | ns, ajustable | Journaux, corrélation | Peut sauter lors d'un ajustement NTP/PTP |
| PHC | Carte réseau | ns, matériel | Horodatage paquet, PTP | Doit être synchronisée et convertie |
| Horloge exchange | Fournisseur de marché | ns/µs, externe | Latence de bout en bout | Incertitude de synchronisation à documenter |

Une bonne règle est de **déclarer le domaine de chaque timestamp** dans les structures et les logs : `ts_nic_phc`, `ts_app_monotonic`, `ts_exchange_utc`, avec la conversion et l'incertitude associées. Pour la latence d'ingestion, comparez le timestamp NIC converti et le timestamp applicatif dans le même domaine ; entre deux sites, ajoutez l'incertitude des deux horloges. Une latence apparente de 10 µs avec des horloges connues à ±5 µs est une mesure de 10 µs ± 10 µs : cette honnêteté évite de fausses conclusions avant/après.

### 5.2 PTP, BMCA et le rôle des switches

**PTP** (*Precision Time Protocol*, norme IEEE 1588 / IEC 61588) synchronise des horloges sur un réseau local avec une précision allant de la sous-microseconde à la nanoseconde selon le matériel et la configuration. Il s'appuie sur un **grandmaster** (GM), source de temps de référence, et sur un échange de messages horodatés entre maître et esclaves. Le maître envoie un **Sync** à l'instant `t1` ; l'esclave le reçoit à `t2`. En mode *one-step*, le timestamp `t1` est inséré dans le paquet à la volée ; en mode *two-step*, il part dans un message **Follow_Up** ultérieur, car le matériel ne peut souvent pas réécrire la trame en cours d'émission. L'esclave envoie ensuite un **Delay_Req** à `t3` et reçoit un **Delay_Resp** contenant `t4`, l'instant de réception côté maître. En supposant le chemin symétrique, on calcule :

```text
offset = ((t2 - t1) - (t4 - t3)) / 2
délai  = ((t2 - t1) + (t4 - t3)) / 2
```

Le **BMCA** (*Best Master Clock Algorithm*) élit le grandmaster à partir des **Announce** en comparant `priority1`, `clockClass`, `clockAccuracy`, `offsetScaledLogVariance`, `priority2`, puis `clockIdentity`. Forcez le GM attendu via les priorités et filtrez les `Announce` indésirables, sinon une VM ou un switch peut devenir grandmaster. Les messages circulent en Ethernet L2 (EtherType `0x88F7`) ou en UDP/IPv4 (ports `319` et `320`), sur le multicast `224.0.1.129`, TTL 1. Les **domaines PTP** (`domainNumber`) isolent les instances ; un mauvais domaine ou un profil différent (IEEE 1588, G.8275.1/.2, 802.1AS) produit des messages ignorés ou des corrections incohérentes.

Le point crucial est le comportement des **switches**. Un **transparent clock** (TC) mesure le temps de résidence d'un message PTP et l'ajoute au champ **`correctionField`** ; en E2E il corrige maître-esclave, en P2P il mesure aussi le délai de chaque lien. Sans cette correction, la résidence dans les files : des dizaines de microsecondes à quelques millisecondes sous charge : s'ajoute à l'erreur de synchronisation. Une **boundary clock** (BC) termine PTP sur chaque port et régénère le temps : plus précis, plus complexe à exploiter. Vérifiez que le switch « PTP aware » date réellement dans le matériel et corrige la résidence sous charge ; un `correctionField` ignoré ou erroné introduit des microsecondes d'erreur invisibles.

### 5.3 Offset, dérive, jitter et holdover : lire les chiffres

Trois grandeurs décrivent l'état d'une horloge. L'**offset** est l'écart instantané entre l'horloge locale et la référence. La **dérive** (*drift*) est la vitesse de variation de cet écart, exprimée en **ppm** (parties par million) : `1 ppm = 1 µs/s = 3,6 ms/h = 86,4 ms/jour`. Le **jitter** est la dispersion rapide de l'offset autour de sa tendance. Ces trois grandeurs appellent des actions différentes : un offset constant se compense si on le connaît, une dérive lente est corrigée par l'asservissement (*servo*) de `ptp4l` ou `phc2sys`, tandis qu'un saut brutal doit alerter et être corrélé à un événement PTP ou NTP. Une dérive résiduelle de seulement 1 ppm sur une heure décale les horloges de 3,6 ms, soit plusieurs ordres de grandeur au-delà d'un budget de latence de trading : la synchronisation doit être continue, pas ponctuelle.

Le calcul d'offset du TP 5 illustre la lecture attendue. Avec la série `[12, 9, 7, 4, 2, -1, -3, -6]` µs échantillonnée sur 60 secondes, on obtient une moyenne de 3,0 µs, un écart maximal absolu de 12 µs et une pente de `(-6 − 12) / 60 = -0,30 ppm`. Le verdict est `OK` si le seuil d'offset (par exemple 50 µs) est respecté et si la dérive reste sous le seuil (par exemple 1 ppm). Remarquez qu'une moyenne faible peut cacher un jitter ou un saut : il faut regarder la série, le maximum et la tendance, pas seulement la moyenne. Un offset de ±10 µs sur deux machines peut créer jusqu'à ±20 µs d'erreur sur un aller-retour ; une latence négative est presque toujours le signe d'un mauvais domaine, d'un signe inversé ou d'une conversion erronée.

| Critère | PTP | NTP |
|---|---|---|
| Précision typique | Sous-µs à ns avec matériel et TC/BC | Milliseconde en LAN, quelques ms en WAN |
| Horodatage | Matériel NIC/switch, PHC | Logiciel (parfois matériel côté noyau) |
| Infrastructure | GM, switches PTP-aware, domaines, profils | Serveurs NTP/chrony, routeurs |
| Intervalle de synchronisation | Souvent 1 s, ou 125 ms en telecom | 64 s et plus, adaptatif |
| Robustesse WAN | Sensible à la topologie et aux files | Éprouvé, tolère latence et pertes |
| Usage trading | Référence commune pour mesures et logs | Supervision, secours, machines non équipées |

PTP n'est pas « NTP en mieux » en toutes circonstances : sans switches transparents, sans matériel compatible et sans supervision, PTP peut être moins fiable que NTP. En pratique, on exploite souvent les deux : PTP pour la précision et l'horodatage matériel, NTP/chrony pour la supervision et le repli, avec une détection claire du domaine utilisé par chaque mesure. La **seconde intercalaire** (*leap second*) et le **smearing** compliquent les comparaisons : deux systèmes peuvent être « à l'heure » avec des conventions différentes (UTC, TAI, smeared UTC). Documentez la convention et évitez toute comparaison naïve autour d'un saut.

Le **holdover** désigne la capacité de l'horloge locale à continuer de donner l'heure quand la référence disparaît. La qualité de l'oscillateur (TCXO, OCXO, rubidium) et la stabilité thermique déterminent la dérive pendant cette période. Un résidu de 0,3 ppm accumule 1,08 ms par heure ; un oscillateur à 0,01 ppm n'accumule que 36 µs par heure. Définissez une durée maximale de holdover, surveillez l'offset prévu par rapport au budget et dégradez explicitement le comportement (avertir, élargir l'incertitude, suspendre les décisions dépendant de la latence) au lieu de continuer silencieusement. Un pas de rattrapage après holdover doit être identifiable dans les mesures, sinon une latence apparente devient ininterprétable.

### 5.4 Mettre en œuvre, surveiller et sécuriser le temps

Le timestamping matériel s'active côté socket (`SO_TIMESTAMPING` avec les options matérielles) et côté pilote (`SIOCSHWTSTAMP` ou configuration `ptp4l`). Vérifiez d'abord ce que la NIC déclare savoir faire : `ethtool -T <interface>` liste les capacités (`hardware-transmit`, `hardware-receive`, `hardware-raw-clock`) et l'index de la PHC. Un support déclaré ne garantit pas la précision réelle : mesurez-la sur votre plateforme, avec et sans charge. Ensuite, `ptp4l -i <interface> -m -s` fait fonctionner l'esclave et affiche l'offset maître, le délai de chemin et l'état du servo ; `phc2sys -s <interface> -c CLOCK_REALTIME -m` aligne l'horloge système sur la PHC. Attention au sens de synchronisation : inverser `phc2sys` ou l'asservir sur une mauvaise source crée une boucle ou masque une dérive. Après un démarrage, un pas initial est normal ; un pas en pleine session est un incident à journaliser et à corréler avec les mesures.

```bash
timedatectl
chronyc tracking
ethtool -T eth0
ptp4l -i eth0 -m -s
phc2sys -s eth0 -c CLOCK_REALTIME -m
pmc -u -b 0 'GET TIME_STATUS_NP'
```

Les modes de défaillance à couvrir dans le runbook : perte du GM ou des `Announce` (bascule BMCA, holdover), dérive de l'oscillateur, asymétrie ou `correctionField` erroné, switch non PTP, VLAN/PCP qui filtre PTP, mauvais domaine ou profil, congestion ou CPU saturé, `tx_timestamp_timeout` dépassé, arrêt de `phc2sys`, seconde intercalaire, virtualisation sans `/dev/ptp`, ou NTP activé en parallèle. Chaque mode a un symptôme mesurable, `master offset` qui grandit, `freq` qui sature, `gmPresent=0`, `timeTraceable=0`, et une action associée.

Le temps est aussi une **dépendance de sécurité**. PTP est un protocole de confiance par défaut : un équipement malveillant ou mal configuré peut annoncer un meilleur grandmaster et décaler toute la salle, faussant journaux, signatures et décisions. Mesures : ACL et filtrage des messages PTP, ports inutilisés désactivés, VLAN de management séparé, authentification (TLV d'intégrité, 802.1AS), alerte sur tout changement de GM, accès privilégié restreint et journalisé, protection des récepteurs GNSS contre brouillage et spoofing, mises à jour de firmware. Journalisez l'offset et la qualité de synchronisation **avec** vos mesures de latence : un p99 de 50 µs n'a pas la même valeur si l'horloge dérive de 100 µs. Le TP 5 se conclut par une décision (corriger le servo, alerter, basculer en mode dégradé) et non par un simple chiffre.

> **À retenir** : Une mesure de latence n'est fiable que si les horloges le sont. Déclarez le domaine de chaque timestamp, convertissez vers un référentiel commun, activez l'horodatage matériel quand la NIC le permet, et surveillez séparément offset, dérive et jitter. PTP n'est précis que si les switches corrigent la résidence et si le grandmaster est maîtrisé ; prévoyez la redondance, le holdover et la sécurité du temps.

## 5. L'application

**Objectifs du chapitre**

- Comprendre les sources de temps (TSC, horloge système, PHC, timestamping NIC) et leurs domaines.
- Distinguer offset, dérive, jitter et erreur de mesure, et interpréter PTP/NTP correctement.
- Configurer et vérifier l'horodatage matériel sans casser la mesure.
- Réaliser le TP 5 : analyser des offsets, calculer une dérive et décider d'une action.

**Mise en pratique guidée**

- **5.2 TP 5 : Offsets, dérive et décision** — analyser une série d'offsets, calculer la dérive et appliquer un seuil d'alerte.

## 6. La vérification

1. Quelles sont les différences entre TSC, horloge système et PHC ?
2. Pourquoi le timestamping matériel réduit-il l'incertitude ?
3. Quelle différence entre offset, dérive et jitter ?
4. Pourquoi PTP est-il plus adapté que NTP à la mesure de latence locale ?
5. Que faire si la synchronisation est perdue pendant une session de trading ?

> **À retenir**
> Une mesure de latence n'est fiable que si les **horloges** le sont. Utilisez le timestamping matériel quand c'est possible, surveillez offset et dérive, et documentez la convention de temps avant de comparer des événements.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Comprendre les sources de temps (TSC, horloge système, PHC, timestamping NIC) et leurs domaines.
> - Distinguer offset, dérive, jitter et erreur de mesure, et interpréter PTP/NTP correctement.
> - Configurer et vérifier l'horodatage matériel sans casser la mesure.
> - Réaliser le TP 5 : analyser des offsets, calculer une dérive et décider d'une action.

**Durée** : 4 h · **Prérequis** : modules 1 à 4, notions d'horloges · **TP associé** : TP 5.

## 5.0 Comprendre les concepts

### Vue d'ensemble

Synchroniser des horloges, c'est faire en sorte que deux personnes qui comptent les secondes dans deux pièces différentes comptent **le même chiffre au même moment**. Trois problèmes distincts se cachent derrière :

- **l'offset** : votre montre est en retard de deux secondes (écart constant) ;
- **la dérive** (*drift*) : elle retarde de plus en plus (écart qui grandit, exprimé en ppm) ;
- **le jitter** : elle tremble autour de l'heure (variation rapide).

Le **PTP** (*Precision Time Protocol*) résout ces problèmes en échangeant des messages horodatés entre une horloge de référence (*Grandmaster*) et les machines. L'idée est simple : je vous envoie l'heure de départ, vous notez l'heure d'arrivée, puis vous m'envoyez l'heure de retour et je note la réception.

```text
  A (référence)                                   B (votre serveur)
  t1 : envoi ──────────────────────────────────► t2 : réception
  t4 : réception ◄────────────────────────────── t3 : envoi

  décalage des horloges = ((t2 - t1) - (t4 - t3)) / 2
  délai aller-retour    = ((t2 - t1) + (t4 - t3)) / 2
```

![Échange PTP entre un Grandmaster et un serveur : timestamps t1 à t4, offset et délai aller-retour](assets/05-ptp.svg)

La formule suppose que le chemin aller et le chemin retour sont symétriques : d'où l'importance des switches compatibles PTP et de l'asymétrie du réseau. Ce module distingue aussi **horodatage logiciel** (dans le noyau ou l'application, qui inclut réveil et copies) et **horodatage matériel** (dans la NIC, au plus près du fil). Sans conversion entre l'horloge de la NIC (PHC) et celle de l'application, les timestamps des deux domaines ne se comparent pas.

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 4, savoir convertir µs/ns et ppm, lire une date UTC et comprendre qu'une horloge peut dériver ; les messages PTP sont expliqués ci-dessous.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| TSC | Compteur de cycles du CPU, monotone mais propre à chaque cœur/socket | Base de timestamps très fins, à condition de maîtriser son domaine |
| CLOCK_REALTIME / MONOTONIC | Horloge murale UTC / horloge qui ne recule pas depuis le boot | Réaltime pour corréler les logs, monotonic pour mesurer une durée |
| PHC | Horloge matérielle de la carte réseau, ajustable par PTP | Point de référence précis pour horodater les paquets au plus près du fil |
| PTP (IEEE 1588) | Protocole de synchronisation d'horloges sur réseau local, précision µs à ns | Permet de comparer des timestamps de bout en bout entre serveurs |
| NTP | Synchronisation générale via Internet ou LAN, précision typiquement ms | Suffit pour les logs, insuffisant pour mesurer une latence de trading |
| Grandmaster (GM) | Source de temps de référence élue dans un domaine PTP | Si le GM ou son réseau dérive, tous les participants dérivent |
| BMCA | Algorithme qui élit le meilleur GM et construit l'arbre PTP | Détermine la topologie et les chemins de temps de secours |
| Boundary / transparent clock | Switch qui retransmet PTP ou corrige le temps passé dans le switch | Les switches non compatibles ajoutent résidence et asymétrie |
| Sync / Follow_Up / Delay_Req / Delay_Resp | Les quatre messages qui échangent les timestamps t1 à t4 | De leur exactitude dépend le calcul d'offset et de délai |
| Offset / dérive (ppm) | Écart à la référence / variation lente de cet écart | Un offset constant se compense, une dérive ou un saut est un incident |
| Jitter | Variation rapide de l'offset ou de la latence | Une moyenne stable peut cacher un jitter incompatible avec le budget |
| Holdover | Capacité à garder le temps quand la référence disparaît | Détermine combien de temps le trading reste sûr sans PTP |
| Timestamping HW / SW | Horodatage dans la NIC / dans le kernel ou l'application | Le timestamp logiciel inclut réveil, ordonnanceur et copies |

### Schéma : l'échange PTP et le calcul

```text
Master (GM)                                   Esclave (serveur)
    | t1 : Sync (ou timestamp matériel) ------------->
    |     Follow_Up(t1) ---------------------------->
    | <----------------------------- Delay_Req (t3)
    | t4 : Delay_Resp(t4) --------------------------->
    |                                               t2 = réception de Sync

offset ≈ ((t2 - t1) - (t4 - t3)) / 2
délai  ≈ ((t2 - t1) + (t4 - t3)) / 2
```

> **En production / hedge fund** : Chaque timestamp publié est accompagné de son domaine et de sa source (`PHC`, `HW`, `REALTIME`). Les serveurs de trading ont généralement un GM redondant, des switches PTP-compatibles, un suivi d'offset et de dérive en alerte, et une procédure de holdover. En revue d'incident, la première question est : « les deux horloges comparées venaient-elles du même domaine, synchronisées comment ? »
>
> **Erreur de débutant** : Comparer directement un timestamp NIC et un timestamp applicatif sans conversion, ou conclure qu'un PTP est mauvais parce qu'un offset dépasse le seuil pendant une seconde lors d'un ajustement. Un offset isolé n'est pas une dérive ; regardez la tendance, le jitter et le domaine.
>
> **À savoir expliquer** : Pourquoi le timestamping matériel réduit l'incertitude sans supprimer la synchronisation, comment on calcule un offset à partir de t1–t4, la différence entre offset, dérive en ppm et jitter, et pourquoi un switch transparent/boundary clock change la précision. Expliquez aussi le risque de comparer des mesures prises pendant un saut NTP/PTP.

Le **temps** d'un système n'est pas unique : le TSC compte des cycles CPU, l'horloge système (`CLOCK_REALTIME`) suit NTP/PTP, la NIC possède une horloge matérielle (PHC), et l'exchange a la sienne. Comparer des timestamps de domaines différents sans conversion produit des latences négatives ou des distributions absurdes. La première question d'une mesure de latence est donc : **quel timestamp, pris où, dans quel domaine, synchronisé comment ?**

Le **timestamping matériel** date un paquet au plus près de la NIC, à la réception ou à l'émission. Il réduit l'incertitude liée au réveil, à l'ordonnanceur et aux copies. Le timestamping logiciel du kernel est plus disponible mais inclut davantage de chemin. `SO_TIMESTAMPING` expose plusieurs modes ; vérifiez le support avec `ethtool -T` et testez la précision réelle. Un timestamp matériel non converti vers l'horloge applicative reste inutilisable pour une latence de bout en bout.

**PTP** (*Precision Time Protocol*, IEEE 1588) synchronise des horloges sur un réseau local avec une précision de l'ordre de la sous-microseconde à la nanoseconde selon le matériel et la configuration. **NTP** est plus simple et convient à la synchronisation générale, mais sa précision est généralement de l'ordre de la milliseconde. PTP dépend de la topologie, des switches transparents, du grandmaster et de la qualité des timestamps ; un switch non compatible peut dégrader la précision.

**Offset** : écart entre l'horloge locale et la référence. **Dérive** (*drift*) : variation de cet écart dans le temps, souvent exprimée en ppm. **Jitter** : variation rapide de l'offset. Une dérive lente peut être corrigée par l'asservissement ; un saut brutal doit alerter. **Leap seconds** et **smearing** compliquent les comparaisons : deux systèmes peuvent être « à l'heure » avec des conventions différentes. Documentez la convention et évitez les comparaisons naïves autour d'un saut.

### 5.0.1 La pile PTP : messages, transports et calcul

PTP (IEEE 1588 / IEC 61588) échange des messages horodatés entre un maître (ou grandmaster) et des esclaves :

- **Sync** : le maître annonce son temps d'émission ; en mode *two-step*, le timestamp exact d'émission part dans un **Follow_Up** (le matériel ne peut souvent pas insérer le timestamp dans le paquet en cours). En mode *one-step*, le timestamp est inséré à la volée.
- **Delay_Req / Delay_Resp** : l'esclave mesure son temps d'envoi `t3` et de réception `t4` de la réponse ; avec `t1` (Sync) et `t2` (réception du Sync), il obtient l'offset et le délai moyen.
- **Pdelay_Req / Pdelay_Resp / Pdelay_Resp_Follow_Up** : variante *peer-to-peer* qui mesure le délai du lien entre deux ports voisins, plutôt que de bout en bout.
- **Announce** : transporte la qualité et l'identité de l'horloge pour le BMCA.
- **Signaling** et **Management** : négociation (unicast, taux), interrogation par `pmc`.

Le calcul classique, en supposant le chemin symétrique, est :

`offset = ((t2 − t1) − (t4 − t3)) / 2` et `delay = ((t2 − t1) + (t4 − t3)) / 2`.

Le terme `correctionField` transporte les corrections des transparent clocks et des one-step ; ignorez-le et vous introduisez jusqu'à des microsecondes d'erreur. Les transports sont Ethernet L2 (EtherType `0x88F7`), UDP/IPv4 (`319` pour les événements, `320` pour le général) ou IPv6 ; le multicast standard est `224.0.1.129` avec TTL 1, ce qui limite le domaine au lien local. Les **domain numbers** isolent plusieurs instances PTP sur le même réseau : un mauvais domaine est une cause fréquente de « pas de synchronisation ». Les profils imposent des contraintes : IEEE 1588 default, telecom G.8275.1 (P2P, L2, transparent clocks), G.8275.2 (UDP unicast), 802.1AS/gPTP (bridges et audio/vidéo). Un profil mal aligné entre l'esclave et le réseau produit des messages ignorés ou des corrections incohérentes.

### 5.0.2 BMCA : élection du grandmaster et topologie

Le **BMCA** (*Best Master Clock Algorithm*) compare les `Announce` reçus selon une hiérarchie d'attributs : `priority1`, `clockClass`, `clockAccuracy`, `offsetScaledLogVariance`, `priority2`, puis `clockIdentity` (départage). Chaque port décide s'il est maître, esclave ou passif ; dans un réseau correct, tous convergent vers le même grandmaster, et un changement de GM se traduit par une courte période de reconfiguration, potentiellement un pas ou une dérive temporaire. En pratique :

- `priority1` et `priority2` servent à forcer un GM préféré (par exemple un récepteur GNSS) ; `clockClass` encode la qualité (par exemple 6 pour une horloge verrouillée GNSS, valeurs dégradées en holdover).
- Un réseau plat sans frontière de domaine peut élire un GM inattendu (un switch, une VM, un équipement non désiré) : filtrez les `Announce` indésirables et contrôlez les interfaces.
- Les boucles ou les topologies redondantes exigent des boundary clocks/transparent clocks bien configurés ; un mauvais port peut créer des oscillations de rôle.
- Les événements normaux (bascule GM, perte d'`Announce`, changement de qualité) doivent être alertés : la synchro peut rester « verte » en offset courant alors que la traceabilité (`timeTraceable`, `frequencyTraceable`) a chuté.

### 5.0.3 Transparent clocks, boundary clocks et switches

Un **transparent clock** (TC) mesure le temps de résidence d'un message PTP dans le switch et ajoute cette valeur au `correctionField`. En **E2E**, il corrige les messages entre maître et esclaves ; en **P2P**, il fournit aussi la mesure du délai de chaque lien. Sans TC, la résidence dans les files du switch (souvent des dizaines de µs à quelques ms sous charge) se retrouve intégralement dans l'erreur de synchronisation. Une **boundary clock** (BC) termine PTP sur chaque port et régénère le temps, ce qui segmente les domaines et isole les délais ; c'est plus précis mais plus complexe à opérer.

Points de vigilance : la précision du timestamping du switch (souvent au niveau MAC/PCS, avec un point de référence différent de celui de la NIC), l'**asymétrie** des chemins (fibres, queues, VLAN, nombres de sauts), la prise en charge matérielle réelle (un switch « PTP aware » peut n'être qu'un TC logiciel limité), la priorité/QoS des messages PTP (VLAN avec PCP élevé), et la stabilité sous charge : un `correctionField` précis ne sert à rien si le switch émet parfois des résidences erratiques ou perd des paquets PTP. Vérifiez la configuration du switch (TC/BC, profil, domain, VLAN, PTP priority) et mesurez l'offset **à travers** le switch, pas seulement sur la liaison directe.

### 5.0.4 Timestamping matériel, PHC et servomécanisme

Une NIC compatible expose une **PHC** (*PTP Hardware Clock*), visible sous `/dev/ptpN` et souvent liée à `CLOCK_REALTIME` par le kernel ; `ethtool -T <if>` indique le `PHC index` et les capacités (`hardware-transmit`, `hardware-receive`, `hardware-raw-clock`). Pour dater un paquet au plus près de la ligne, activez le timestamping matériel côté socket (`SO_TIMESTAMPING` avec `RAW_HARDWARE`/`SYS_HARDWARE`) et côté driver (`SIOCSHWTSTAMP` ou outillage `ptp4l`). Le point de timestamp est important : MAC, PHY ou SerDes ; deux NICs de constructeurs différents n'ont pas le même point de référence, donc une latence « matérielle » peut inclure un délai fixe d'interface.

L'asservissement (servo) ne se contente pas de lire l'offset : il pilote la fréquence de l'horloge locale (et parfois la phase) pour converger sans sauts permanents. `ptp4l` implémente un PI (voire `linreg`) avec un pas initial ou un slew ; `phc2sys` asservit `CLOCK_REALTIME` (ou `CLOCK_MONOTONIC`) à la PHC, ou inverse ; `ts2phc` cale la PHC sur une source externe (GNSS 1PPS). Réglez les gains et les taux de poll avec prudence : trop agressif, le servo amplifie le bruit de mesure et la charge ; trop lent, il ne suit pas la dérive thermique. Après un démarrage, un step initial est normal ; un step en pleine session est un incident à journaliser et à corréler avec les mesures. Surveillez `offset`, `freq` (en ppb/ppm selon l'outil), `path delay`, et l'état du servo. Vérifiez la convention d'échelle : TAI vs UTC et le nombre de secondes intercalaires ; mélanger les deux fausse toute comparaison temporelle.

### 5.0.5 Offset, dérive, jitter et PTP face à NTP

Les unités doivent être explicites : `1 ppm = 1 µs/s = 3,6 ms/h = 86,4 ms/jour`. Une dérive résiduelle de 1 ppm sur une heure décale les horloges de 3,6 ms, bien au-delà de tout budget de latence de trading ; c'est pourquoi la synchronisation doit être continue, pas ponctuelle. L'**offset** est l'écart instantané ; la **dérive** (fréquence) est la pente de l'offset ; le **jitter** est la dispersion rapide autour de la tendance (important pour la reproductibilité des mesures et pour la stabilité du servo). Sur une mesure de latence, l'erreur d'horloge s'ajoute directement : un offset de ±10 µs sur deux machines peut créer ±20 µs d'erreur sur un aller-retour, et une latence négative est le signe d'un offset ou d'une conversion de domaine erronée.

| Critère | PTP | NTP |
|---|---|---|
| Précision typique | Sous-µs à ns avec matériel et TC/BC | Milliseconde (LAN) à quelques ms (WAN) |
| Horodatage | Matériel NIC/switch, PHC | Logiciel (parfois HW timestamp en kernel) |
| Infrastructure | Switches PTP-aware, GM, domaines, profils | Serveurs NTP/chrony, routeurs, Internet |
| Intervalle de sync | Souvent 1 s ou 125 ms (profils telecom) | 64 s et plus, adaptatif |
| Robustesse WAN | Plus sensible à la topologie et aux files | Éprouvé, tolérant à la latence et aux pertes |
| Usage trading | Référence commune pour mesures et logs | Synchronisation générale, journaux, secours |

PTP n'est pas « NTP en mieux » dans tous les contextes : sans switches transparents, sans matériel compatible et sans surveillance, PTP peut être moins fiable que NTP. Souvent, on exploite les deux : PTP pour la précision et les timestamps matériels, NTP/chrony pour la supervision, le fallback et les machines non équipées, avec une détection claire du domaine utilisé par chaque mesure.

### 5.0.6 Architecture, modes de défaillance, sécurité et holdover

**Architecture de référence** : une ou deux sources GNSS (redondées) alimentent un grandmaster ; des boundary clocks ou transparent clocks distribuent le temps ; chaque NIC de trading possède sa PHC synchronisée, et `phc2sys`/`ts2phc` aligne l'horloge système ; les applications comparent des timestamps convertis dans un domaine documenté. Prévoyez la redondance (deux GMs, deux chemins, deux récepteurs GNSS) et une supervision qui compare les sources, pas seulement l'offset local.

**Modes de défaillance** : perte du GM ou de l'`Announce` (bascule BMCA, holdover) ; dérive de l'oscillateur en holdover ; asymétrie de chemin ou erreur de `correctionField` ; switch non PTP ou mal configuré (résidence non corrigée) ; VLAN/PCP qui perd les messages PTP ; mauvais domaine ou profil ; perte de messages par congestion ou CPU saturé ; `tx_timestamp_timeout` dépassé (timestamp matériel non récupéré) ; dérive entre PHC et horloge système si `phc2sys` s'arrête ; step inattendu ; seconde intercalaire ; virtualisation (horloge PTP émulée, `/dev/ptp` absent) ; NTP activé sur la même machine qui « corrige » l'horloge en parallèle de PTP. Chaque mode doit avoir un symptôme mesurable (`master offset` qui grandit, `freq` qui sature, `gmPresent=0`, `timeTraceable=0`) et une action associée dans le runbook.

**Sécurité** : PTP est un protocole de confiance par défaut ; un équipement malveillant ou mal configuré peut annoncer un meilleur GM et décaler toute la salle. Mesures : ACL et filtrage des messages PTP sur les ports, désactivation des ports non utilisés, VLAN de management séparé, authentification (TLV d'intégrité, 802.1AS), contrôle des `Announce` et surveillance des changements de GM, accès privilégié restreint aux équipements réseau et aux fichiers de configuration, journalisation des commandes de management, protection physique des récepteurs GNSS (attaque par brouillage ou spoofing), mises à jour de firmware. Le temps est une dépendance de sécurité : une horloge compromise peut fausser les logs, les signatures et les décisions de trading.

**Holdover** : à la perte de la référence, l'oscillateur local continue sur sa dernière fréquence connue. La qualité de l'oscillateur (TCXO, OCXO, rubidium) et la stabilité thermique déterminent la dérive pendant cette période. Exemple : un résidu de 0,3 ppm accumule 1,08 ms par heure ; un oscillateur à 0,01 ppm n'accumule que 36 µs par heure. Définissez une durée maximale de holdover, surveillez l'offset prévu par rapport au budget, et dégradez explicitement le comportement (avertir, élargir l'incertitude, suspendre les décisions basées sur la latence) au lieu de continuer silencieusement. Un step de rattrapage après holdover doit être identifiable dans les mesures : sinon une latence apparente devient ininterprétable.

## 5.1 Mesurer et vérifier

Vérifications de base :

```bash
timedatectl
chronyc tracking
chronyc sources -v
pmc -u -b 0 'GET TIME_STATUS_NP'
ethtool -T eth0
ptp4l -i eth0 -m -s
phc2sys -s eth0 -c CLOCK_REALTIME -m
```

Ne comparez pas des timestamps pris sur des machines non synchronisées. Pour une latence de bout en bout, utilisez une source de temps commune (PTP) ou mesurez des segments séparés avec leurs propres horloges. Pour un flux de market data, distinguez le timestamp exchange, le timestamp NIC à la réception et le timestamp applicatif ; la différence entre les deux derniers est votre latence d'ingestion, pas la latence exchange.

Une bonne pratique est de **journaliser l'offset et la qualité de synchronisation** avec les mesures. Une latence p99 de 50 µs n'a pas la même valeur si l'horloge dérive de 100 µs. Ajoutez des alertes sur l'offset maximal, la perte de grandmaster et la qualité des sources.

## 5.2 TP 5 : Offsets, dérive et décision

**Objectif** : analyser une série d'offsets, calculer la dérive et appliquer un seuil d'alerte.

```python
from __future__ import annotations

import statistics


offsets_us = [12, 9, 7, 4, 2, -1, -3, -6]
elapsed_s = 60
threshold_ppm = 1.0
mean_us = statistics.mean(offsets_us)
max_abs_us = max(abs(value) for value in offsets_us)
delta_us = offsets_us[-1] - offsets_us[0]
drift_ppm = delta_us / elapsed_s
status = "OK" if abs(drift_ppm) <= threshold_ppm and max_abs_us <= 50 else "ALERTE"
print(
    f"n={len(offsets_us)} mean_us={mean_us:.1f} max_abs_us={max_abs_us} "
    f"derive_ppm={drift_ppm:.2f} statut={status}"
)
```

**Travail demandé** :

1. Pourquoi une dérive de quelques ppm peut-elle fausser une mesure de latence sur une heure ? Faites le calcul.
2. Ajoutez un timestamp exchange et un timestamp NIC ; comment calculer la latence d'ingestion sans mélanger les horloges ?
3. Le grandmaster PTP disparaît. Que doivent faire l'application et l'alerting ? Quel comportement par défaut choisissez-vous ?
4. Pourquoi `chronyc tracking` et `pmc` peuvent-ils afficher des informations différentes ? Laquelle utilisez-vous pour une mesure de trading ?
5. Un saut d'offset de 2 ms est observé. Est-ce un problème de dérive ou un saut d'horloge ? Quelles vérifications ?

**Résultat attendu** : `n=8 mean_us=3.0 max_abs_us=12 derive_ppm=-0.30 statut=OK`. Le seuil de 50 µs est un exemple ; adaptez-le à votre budget et à votre matériel.

### Lecture pas à pas du TP 5 et des commandes

| Étape / commande | Ce qu'elle fait | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| `timedatectl` | Montre l'heure, le fuseau et le service de synchronisation actif | `NTP service: active`, horloge synchronisée | Une horloge « synchronisée » ne dit pas si c'est PTP ou NTP |
| `chronyc tracking` | Lit l'offset, la fréquence et la référence NTP | Offset faible et stable, référence joignable | Un offset négatif n'est pas une erreur de signe : lisez le sens |
| `ethtool -T <if>` | Liste les capacités de timestamping de la NIC | `hardware-transmit`, `hardware-receive`, `hardware-raw-clock` | Support déclaré ≠ précision réelle mesurée |
| `ptp4l -m` / `pmc` | Supervise l'esclave PTP et interroge le GM | `master offset` proche de zéro, pas de saut brutal | Un GM non redondant ou un switch non PTP dégrade tout |
| `phc2sys` | Recale l'horloge système sur la PHC (ou l'inverse) | Convergence douce, pas de saut en production | Inverser le sens de synchronisation crée une boucle |
| Calcul d'offset par échantillon | Compare timestamp local et référence | `mean_us=3.0`, `max_abs_us=12` | Un offset moyen faible peut cacher un jitter ou un saut |
| Dérive en ppm | Estime la pente de l'offset dans le temps | `derive_ppm=-0.30` | Un échantillon trop court ou un saut NTP fausse la pente |
| Verdict | Compare offset, dérive et jitter aux seuils | `statut=OK` pour le jeu de données fourni | Le seuil de 50 µs est un exemple : adaptez-le au budget et au matériel |

Dans le TP 5, séparez toujours l'analyse en trois questions : l'offset est-il dans le budget, dérive-t-il lentement, ou saute-t-il ? Une dérive lente se corrige par l'asservissement ; un saut brutal déclenche une alerte et doit être corrélé aux événements PTP/NTP. Ne comparez jamais des timestamps de domaines différents avant conversion.

### Dépannage

- **Latences négatives** : timestamps de domaines différents ou ordre de capture inversé.
- **Offset instable** : congestion du réseau PTP, switch non transparent, source de temps mauvaise, ou charge CPU excessive.
- **Timestamp matériel absent** : pilote/NIC non compatible, ou option non activée dans l'application.

## 5.3 Quiz

1. Quelles sont les différences entre TSC, horloge système et PHC ?
2. Pourquoi le timestamping matériel réduit-il l'incertitude ?
3. Quelle différence entre offset, dérive et jitter ?
4. Pourquoi PTP est-il plus adapté que NTP à la mesure de latence locale ?
5. Que faire si la synchronisation est perdue pendant une session de trading ?

> **À retenir**
> Une mesure de latence n'est fiable que si les **horloges** le sont. Utilisez le timestamping matériel quand c'est possible, surveillez offset et dérive, et documentez la convention de temps avant de comparer des événements.
<!-- DETAIL:FIN -->
