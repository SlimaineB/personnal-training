# Module 5 — Horodatage, PTP et synchronisation

> [← Module 4](05-module-4-kernel-bypass.md) · [Index](README.md) · [Module 6 →](07-module-6-diagnostic.md)

## 📖 Leçon du jour

Deux serveurs mesurent la même latence. L'un annonce **40 µs**, l'autre **−15 µs**. Qui a raison ? Peut-être aucun des deux : leurs horloges ne racontent pas la même histoire. Dans ce module, tu vas apprendre à distinguer **offset**, **dérive** et **jitter**, à comprendre l'échange PTP qui cale les horloges, et à ne plus jamais comparer deux timestamps qui ne vivent pas dans le même domaine temporel.

**Durée** : 4 h · **TP associé** : TP 5 (offsets, dérive et décision).

---

## 🕰️ 1. Le problème : « l'heure » n'existe pas, il n'y a que des horloges

Dans une machine Linux, il y a au moins quatre sources de temps :

| Source | Ce que c'est | Usage | Piège |
|--------|--------------|-------|-------|
| **TSC** | compteur de cycles du CPU | mesures très fines | peut varier avec la fréquence, diffère entre cœurs/sockets |
| **`CLOCK_MONOTONIC`** | temps depuis le boot, qui ne recule pas | mesurer des **durées** | ne dit pas l'heure civile |
| **`CLOCK_REALTIME`** | heure murale UTC | logs, corrélation | peut sauter (NTP, PTP, mise à l'heure manuelle) |
| **PHC** | horloge matérielle de la NIC (`/dev/ptpN`) | horodatage des paquets | domaine propre, à convertir |

Et à l'autre bout du réseau, il y a **l'horloge de l'exchange**, qui est encore une autre horloge.

> **L'analogie du prof :** deux personnes comptent les secondes dans deux pièces différentes. Même si leurs montres sont réglées, l'une retarde de deux secondes (**offset**), l'autre retarde de plus en plus parce que son balancier est lent (**dérive**), et toutes les deux tremblent autour de la vraie heure (**jitter**).

### Les trois mots à ne plus confondre

| Terme | Définition | Unité | Symptôme |
|-------|------------|-------|----------|
| **Offset** | écart instantané entre l'horloge locale et la référence | ns, µs, ms | « ma latence est décalée de +20 µs » |
| **Dérive** (*drift*) | vitesse à laquelle l'offset change | **ppm** | « l'écart grandit de 3,6 ms par heure » |
| **Jitter** | variation rapide de l'offset ou de la latence | ns, µs | « la moyenne est stable mais les mesures sautent » |

Conversion à connaître par cœur :

```text
1 ppm = 1 µs par seconde = 3,6 ms par heure = 86,4 ms par jour
```

Un résidu de dérive de seulement **1 ppm** décale deux horloges de 3,6 ms en une heure. Pour un budget de latence de 500 µs, c'est énorme. C'est pour ça que la synchronisation doit être **continue**, pas ponctuelle.

---

## 🧮 2. Comment PTP calcule l'écart : l'échange à quatre timestamps

**PTP** (*Precision Time Protocol*, IEEE 1588) échange des messages horodatés entre une horloge de référence — le **Grandmaster** (GM) — et des esclaves.

```mermaid
sequenceDiagram
    participant M as Master (Grandmaster)
    participant S as Esclave (ton serveur)
    Note over M: t1 = heure d'émission du Sync
    M->>S: Sync
    Note over S: t2 = heure de réception
    M->>S: Follow_Up (contient t1) — en mode two-step
    Note over S: t3 = heure d'émission du Delay_Req
    S->>M: Delay_Req
    Note over M: t4 = heure de réception
    M->>S: Delay_Resp (contient t4)
    Note over S: offset = ((t2−t1) − (t4−t3)) / 2
```

### Les formules

```text
aller  : t2 − t1 = offset + délai_aller
retour : t4 − t3 = −offset + délai_retour

offset = ((t2 − t1) − (t4 − t3)) / 2
délai  = ((t2 − t1) + (t4 − t3)) / 2
```

**L'hypothèse cachée :** le chemin aller et le chemin retour ont le **même délai**. Si l'aller est plus lent que le retour (files, asymétrie de fibre, nombre de sauts différent), l'offset calculé est faux de la moitié de l'asymétrie. C'est pour ça que les switches PTP-compatibles et une topologie symétrique comptent.

### Exemple chiffré

```text
t1 = 1 000,000 000 ms
t2 = 1 000,080 000 ms   → t2 − t1 = 80,0 µs
t3 = 1 000,120 000 ms
t4 = 1 000,180 000 ms   → t4 − t3 = 60,0 µs

offset = (80 − 60) / 2 = +10,0 µs   (l'esclave est en retard de 10 µs)
délai  = (80 + 60) / 2 = 70,0 µs    (aller-retour de 70 µs)
```

Si l'esclave estime que l'aller a duré 40 µs et le retour 30 µs (asymétrie de 10 µs), son offset est faux de 5 µs.

### Les messages PTP

| Message | Rôle |
|---------|------|
| **Sync** | le maître annonce son temps d'émission |
| **Follow_Up** | en mode *two-step*, transporte le timestamp exact d'émission que le matériel n'a pas pu insérer dans le Sync |
| **Delay_Req** / **Delay_Resp** | mesurent le délai moyen aller-retour |
| **Announce** | transporte l'identité et la qualité de l'horloge pour l'élection du GM (BMCA) |
| **Pdelay_Req / Resp / Resp_Follow_Up** | variante *peer-to-peer* qui mesure le délai du lien entre deux ports voisins |
| **Signaling / Management** | négociation et interrogation (`pmc`) |

Le champ **`correctionField`** transporte les corrections des transparent clocks. L'ignorer, c'est introduire jusqu'à des microsecondes d'erreur. Le **domaine PTP** (`domainNumber`) isole plusieurs instances sur le même réseau : un mauvais domaine est une cause fréquente de « PTP ne synchronise pas ».

### Les transports

- **L2 Ethernet** : EtherType `0x88F7` (souvent le plus précis).
- **UDP/IPv4** : port `319` pour les événements, `320` pour le général.
- **IPv6** possible.
- **Multicast standard** : `224.0.1.129`, TTL 1 (limité au lien local).

Les profils courants : IEEE 1588 default, telecom G.8275.1 (P2P, L2, transparent clocks), G.8275.2 (UDP unicast), 802.1AS/gPTP (bridges, audio/vidéo, automobile). Un profil mal aligné entre l'esclave et le réseau produit des messages ignorés ou des corrections incohérentes.

---

## 🏆 3. BMCA, transparent clocks et boundary clocks

### BMCA : qui devient Grandmaster ?

Le **BMCA** (*Best Master Clock Algorithm*) compare les `Announce` reçus selon une hiérarchie : `priority1`, `clockClass`, `clockAccuracy`, `offsetScaledLogVariance`, `priority2`, puis `clockIdentity`.

- `priority1` et `priority2` permettent de forcer un GM préféré (par exemple un récepteur GNSS).
- `clockClass` encode la qualité (6 pour une horloge verrouillée GNSS, valeurs dégradées en holdover).
- Un réseau plat peut élire un GM inattendu (un switch, une VM). Filtre les `Announce` indésirables et contrôle les interfaces.

Un changement de GM provoque une reconfiguration : pas ou dérive temporaire. Ce n'est pas anodin en pleine séance ; il faut l'alerter.

### Pourquoi les switches doivent être « PTP aware »

Un message PTP traverse des files dans les switches. Sans correction, le temps de résidence dans un switch chargé (dizaines de µs à quelques ms) s'ajoute à l'erreur de synchronisation.

| Rôle du switch | Ce qu'il fait | Précision / complexité |
|----------------|---------------|------------------------|
| **Switch non PTP** | ne fait rien | la résidence non mesurée dégrade l'offset |
| **Transparent clock (TC)** | mesure le temps de résidence et l'ajoute au `correctionField` | bonne précision, plus simple |
| **Boundary clock (BC)** | termine PTP sur chaque port et régénère le temps | meilleure segmentation, plus complexe |

Points de vigilance : **asymétrie** des chemins, point de timestamp différent selon le matériel (MAC, PHY, SerDes), priorité/QoS des messages PTP (souvent VLAN avec PCP élevé), et stabilité **sous charge**. Un switch « PTP aware » sur la fiche technique peut n'être qu'un TC logiciel limité.

![PTP : le Grandmaster, les messages et le calcul d'offset](diagrams/ptp.svg)

---

## 🎯 4. PHC et timestamping matériel : dater au plus près du fil

Une NIC compatible expose une **PHC** (*PTP Hardware Clock*), visible sous `/dev/ptpN`. Pour dater un paquet au plus près de la ligne, il faut activer le timestamping matériel **des deux côtés** :

1. côté socket : `SO_TIMESTAMPING` avec `SOF_TIMESTAMPING_RX_HARDWARE` / `TX_HARDWARE` / `RAW_HARDWARE` ;
2. côté driver : configuration du mode hardware timestamping (`SIOCSHWTSTAMP` ou outillage `ptp4l` / `hwstamp_ctl`).

```bash
ethtool -T eth0
```

La sortie indique le `PHC index` et les capacités : `hardware-transmit`, `hardware-receive`, `hardware-raw-clock`. Vérifie-les avant de promettre une mesure nanoseconde.

### Le point de timestamp n'est pas le même partout

Une NIC date au niveau du MAC, du PHY ou du SerDes. Deux cartes de constructeurs différents n'ont pas le même point de référence : une latence « matérielle » entre deux NIC peut inclure un délai fixe d'interface. C'est mesurable et compensable, mais il faut le savoir.

### PHC ≠ horloge système

La PHC est une horloge à part. Pour que `CLOCK_REALTIME` et la PHC racontent la même chose, on utilise :

- **`ptp4l`** : synchronise la PHC de la NIC sur le réseau PTP ;
- **`phc2sys`** : asservit `CLOCK_REALTIME` (ou `CLOCK_MONOTONIC`) à la PHC, ou l'inverse ;
- **`ts2phc`** : cale la PHC sur une source externe (GNSS 1PPS).

```bash
# Lecture / diagnostic
timedatectl
chronyc tracking
chronyc sources -v
ethtool -T eth0
pmc -u -b 0 'GET TIME_STATUS_NP'

# Exemple de lancement (à adapter, privilèges requis)
ptp4l -i eth0 -m -s
phc2sys -s eth0 -c CLOCK_REALTIME -m
```

Le **servomécanisme** de PTP ne lit pas seulement l'offset : il ajuste la **fréquence** de l'horloge locale pour converger sans sauts permanents. Un step initial au démarrage est normal ; un **step en pleine session** est un incident à journaliser et à corréler avec les mesures.

---

## ⏳ 5. Holdover, pannes et sécurité

### Holdover : continuer à compter quand la référence disparaît

À la perte du Grandmaster, l'oscillateur local continue sur sa dernière fréquence connue. La qualité de l'oscillateur (TCXO, OCXO, rubidium) et la stabilité thermique déterminent la dérive pendant cette période.

| Résidu de dérive | Erreur accumulée en 1 h |
|-----------------:|------------------------:|
| 1 ppm | 3,6 ms |
| 0,3 ppm | 1,08 ms |
| 0,1 ppm | 360 µs |
| 0,01 ppm | 36 µs |

Définis une **durée maximale de holdover** et dégrade explicitement le comportement (alerte, élargissement de l'incertitude, suspension des décisions basées sur la latence) au lieu de continuer silencieusement.

### Les modes de défaillance à connaître

- perte du GM ou des `Announce` → bascule BMCA, holdover ;
- dérive de l'oscillateur en holdover ;
- asymétrie de chemin ou `correctionField` erroné ;
- switch non PTP ou mal configuré ;
- VLAN/PCP qui perd les messages PTP ;
- mauvais domaine ou profil ;
- perte de messages PTP par congestion ou CPU saturé ;
- timestamp matériel non récupéré (`tx_timestamp_timeout` dépassé) ;
- `phc2sys` arrêté → dérive entre PHC et horloge système ;
- NTP qui « corrige » l'horloge en parallèle de PTP ;
- seconde intercalaire (*leap second*) et *smearing* : deux systèmes peuvent être « à l'heure » avec des conventions différentes.

### Seconde intercalaire et smearing : deux « à l'heure » incompatibles

Une **seconde intercalaire** (*leap second*) est une seconde ajoutée (ou retirée) pour recaler le temps civil UTC sur la rotation de la Terre. Elle crée un saut dans l'échelle de temps : une durée mesurée à cheval sur ce saut peut devenir fausse, et la comparaison entre deux machines qui ne l'ont pas vécue au même instant devient incohérente.

Le **smearing** évite le saut en étalant la seconde sur une durée plus longue — par exemple 24 heures : l'horloge ralentit ou accélère très légèrement au lieu de sauter. C'est plus doux pour les applications, mais **ce n'est plus la même heure** que l'UTC strict. Deux systèmes dont l'un *smear* et l'autre non peuvent différer de plusieurs centaines de millisecondes au milieu de la fenêtre.

**Ce que tu dois documenter et vérifier :** l'échelle de temps utilisée (UTC strict, POSIX, TAI, GPS, UTC *smeared*), la convention de smearing et sa fenêtre, et l'outil qui pilote l'horloge. Pour des logs et des corrélations entre machines, une échelle **monotone et continue** (comme TAI/GPS ou une échelle PTP dédiée) est souvent préférable pour les durées, tandis que l'heure civile reste nécessaire pour l'audit. Ne compare jamais deux timestamps sans savoir s'ils ont traversé le même traitement de la seconde intercalaire.

### Sécurité : PTP est un protocole de confiance

Un équipement malveillant ou mal configuré peut annoncer un « meilleur » GM et décaler toute la salle. Mesures :

- ACL et filtrage des messages PTP sur les ports ;
- VLAN de management séparé ;
- contrôle des `Announce` et alerte sur les changements de GM ;
- authentification quand elle est disponible (TLV d'intégrité, 802.1AS) ;
- protection physique des récepteurs GNSS (brouillage, spoofing) ;
- accès privilégié restreint aux équipements réseau et aux fichiers de configuration.

> Le temps est une dépendance de sécurité : une horloge compromise fausse les logs, les signatures et les décisions de trading.

---

## 🆚 6. PTP vs NTP : ce n'est pas « la même chose en mieux »

| Critère | PTP | NTP |
|---------|-----|-----|
| Précision typique | sous-µs à ns (avec matériel et TC/BC) | ms en LAN, quelques ms en WAN |
| Horodatage | matériel NIC/switch, PHC | logiciel (parfois matériel) |
| Infrastructure | switches PTP-aware, GM, domaines, profils | serveurs NTP/chrony, routeurs |
| Intervalle de sync | souvent 1 s ou 125 ms | 64 s et plus, adaptatif |
| Robustesse WAN | sensible à la topologie et aux files | éprouvé, tolérant à la latence et aux pertes |
| Usage trading | référence commune, timestamps matériels | logs, secours, machines non équipées |

PTP mal déployé (sans switch transparent, sans matériel, sans supervision) peut être **moins fiable** que NTP. En pratique, on exploite souvent les deux : PTP pour la précision et les timestamps, NTP/chrony pour la supervision et le repli.

---

## 🧪 7. TP 5 — Lire des offsets, calculer une dérive, décider

### Énoncé

On relève les offsets PTP (en µs) sur **60 secondes** :

```text
[10, 8, 6, 4, 2, 0, −2, −4]
```

Seuil d'alerte : dérive > **1 ppm**. Offset maximal admissible : **50 µs**.

### Calculs

```text
moyenne = (10+8+6+4+2+0−2−4) / 8 = 24 / 8 = 3 µs
offset absolu max = 10 µs
dérive ≈ (offset_final − offset_initial) / durée
       = (−4 − 10) µs / 60 s
       = −14 / 60 µs/s
       = −0,233 µs/s = −0,233 ppm
```

### Décision

- Offset max 10 µs < 50 µs → **OK**.
- Dérive |−0,233| ppm < 1 ppm → **OK** pour la fenêtre mesurée.
- Mais la tendance est **monotone** : l'offset décroît régulièrement. Ce n'est pas du bruit, c'est une dérive. À surveiller : si elle persiste, elle atteindra 50 µs en un peu plus de 3 minutes.

```text
temps pour atteindre 50 µs à 0,233 µs/s ≈ 50 / 0,233 ≈ 215 s ≈ 3 min 35 s
```

**Réponse nuancée attendue :** statut OK à l'instant t, mais **alerte de tendance** à investiguer. Le seuil ppm doit être lu sur une fenêtre suffisante et comparé à la pente, pas seulement à la valeur instantanée.

### Holdover

Si le Grandmaster disparaît pendant **10 minutes** :

- à 0,233 ppm, l'erreur supplémentaire est `0,233 × 600 ≈ 140 µs` ;
- à 0,3 ppm, elle serait de `1,08 ms` sur une heure, soit ~180 µs sur 10 minutes ;
- à 0,01 ppm (OCXO), elle ne serait que ~6 µs sur 10 minutes.

**Comportement recommandé :** basculer sur le GM de secours si disponible, sinon passer en holdover avec une limite explicite (par exemple 60 s pour un flux dont le budget d'incertitude est de 50 µs), alerter, et suspendre ou dégrader toute décision qui dépend d'une comparaison fine inter-serveurs.

---

## 🩺 8. Mesurer et vérifier sans se tromper

```bash
# Lecture seule
timedatectl
chronyc tracking
chronyc sources -v
ethtool -T eth0
cat /sys/class/net/eth0/device/ptp/ptp*/clock_name 2>/dev/null
ls /sys/class/net/eth0/device/ptp/ 2>/dev/null
pmc -u -b 0 'GET TIME_STATUS_NP'   # si linuxptp installé et PTP actif

# Outils d'administration (prudence, privilèges)
ptp4l -i eth0 -m -s
phc2sys -s eth0 -c CLOCK_REALTIME -m
```

### Ce qu'il faut regarder dans `ptp4l`

- `master offset` : l'offset courant (ns) ;
- `freq` : la correction de fréquence appliquée (ppb ou ppm selon l'outil) ;
- `path delay` : le délai estimé ;
- l'état du servo et le rôle du port (`MASTER`, `SLAVE`, `PASSIVE`, `LISTENING`) ;
- les changements de `gmPresent` ou `timeTraceable`.

### Les pièges de mesure

- **Comparer deux machines non synchronisées** : tu mesures l'écart d'horloges, pas la latence.
- **Mélanger PHC et `CLOCK_MONOTONIC`** sans conversion : latences négatives ou absurdes.
- **Conclure sur un offset isolé** : un pic pendant un ajustement n'est pas une dérive.
- **Mesurer au mauvais point** : le timestamp exchange, le timestamp NIC et le timestamp applicatif sont trois choses différentes. La différence NIC → application est ta latence d'ingestion, pas la latence de l'exchange.
- **Oublier de journaliser l'offset avec la mesure** : un p99 de 50 µs n'a pas la même valeur si l'horloge dérive de 100 µs.

---

## ⚠️ 9. Pièges classiques

1. **« PTP synchronise les ordinateurs, donc les timestamps sont comparables. »** Seulement s'ils sont dans le même domaine, convertis correctement, et si l'offset est surveillé.
2. **« L'offset est nul, donc tout va bien. »** L'offset peut être masqué par une asymétrie de chemin ; regarde aussi `freq`, `path delay` et la tendance.
3. **« 1 ppm, c'est petit. »** 1 ppm = 3,6 ms par heure, soit 7 fois un budget de 500 µs.
4. **« Le holdover durera bien quelques minutes. »** Cela dépend de l'oscillateur et du budget d'incertitude. Calcule-le.
5. **« NTP et PTP peuvent corriger la même horloge en parallèle. »** Non : choisis qui pilote `CLOCK_REALTIME` et documente-le.
6. **« Le switch est PTP-aware, donc la précision est garantie. »** Vérifie le rôle réel (TC vs BC), le profil, le domaine, la QoS et mesure **à travers** le switch.

---

## 🧠 Quiz de sortie

1. Quelle différence entre offset, dérive et jitter ?
2. Écris les formules de l'offset et du délai PTP à partir de t1, t2, t3, t4.
3. Pourquoi l'asymétrie du chemin fausse-t-elle l'offset ?
4. Que fait un transparent clock ?
5. Pourquoi le timestamping matériel seul ne suffit-il pas à comparer deux machines ?
6. Qu'est-ce que le holdover ? Quel paramètre le borne ?
7. Pourquoi faut-il se méfier de NTP activé en parallèle de PTP ?
8. Combien de temps met une dérive de 0,5 ppm à créer une erreur de 100 µs ?

<details>
<summary>Voir les réponses</summary>

1. L'offset est l'écart instantané à la référence ; la dérive est la vitesse de variation de cet écart (ppm) ; le jitter est la variation rapide autour de la tendance.
2. `offset = ((t2−t1) − (t4−t3)) / 2` et `délai = ((t2−t1) + (t4−t3)) / 2`.
3. La formule suppose que l'aller et le retour ont le même délai. Si l'aller est plus lent de δ, l'offset calculé est faux de δ/2.
4. Il mesure le temps de résidence d'un message PTP dans le switch et ajoute cette valeur au `correctionField`, pour que l'esclave ne l'attribue pas au réseau.
5. Parce que chaque NIC a sa propre horloge matérielle (PHC) et son propre point de timestamp (MAC, PHY, SerDes). Il faut synchroniser les PHC (PTP) et convertir les domaines avant de comparer.
6. C'est le maintien de l'horloge sur sa dernière fréquence stable quand la référence disparaît. La dérive de l'oscillateur et la durée maximale de holdover le bornent.
7. Parce que deux mécanismes asservissent la même horloge : ils peuvent se battre, créer des steps ou des sauts inattendus. Il faut choisir un maître et documenter la conversion.
8. `0,5 ppm = 0,5 µs/s` ; pour 100 µs il faut `100 / 0,5 = 200 s`, soit 3 min 20 s.

</details>

---

## ✅ Ce que tu sais faire maintenant

- Distinguer TSC, MONOTONIC, REALTIME et PHC, et dire dans quel domaine tu mesures.
- Calculer offset, délai, dérive en ppm et temps d'erreur accumulée.
- Expliquer l'échange PTP, l'hypothèse de symétrie, le BMCA et le rôle des switches.
- Décrire le timestamping matériel, la PHC, `ptp4l` et `phc2sys`.
- Interpréter un offset, une dérive et un holdover, et décider.

> **À retenir :** une latence n'a de sens qu'avec **son domaine temporel**. Note toujours : quel timestamp, pris où, dans quelle horloge, synchronisé comment. Un chiffre sans cette information n'est pas une mesure, c'est une opinion.

---

[← Module 4](05-module-4-kernel-bypass.md) · [Index](README.md) · [Module 6 →](07-module-6-diagnostic.md)
