# Module 7 — Architecture du chemin critique

> [← Module 6](07-module-6-diagnostic.md) · [Index](README.md) · [Module 8 →](09-module-8-securite.md)

## 📖 Leçon du jour

Jusqu'ici, tu as optimisé des **composants** : une NIC, une socket, un horodatage. Maintenant, tu assembles le **chemin complet**, de la bourse à ton ordre. Le piège : un système composé de dix composants « rapides » peut être lent et fragile si les **files**, les **domaines de panne** et les **dépendances** sont mal pensés.

**Durée** : 4 h 30 · **Atelier associé** : audit d'une conception.

---

## 🗺️ 1. Le problème : le chemin le plus court n'est pas toujours le meilleur

Imagine une course de relais : chaque coureur est rapide, mais si le passage de témoin se fait dans une même porte étroite, tout le monde s'y engouffre. En trading, chaque composant ajoute :

- une **latence de séjour** (traitement, file) ;
- un **jitter** (charge, ordonnancement, contention) ;
- un **point de panne** potentiel ;
- une **frontière de confiance** à contrôler.

> **L'analogie de l'itinéraire :** tu traces une route entre la bourse et ton ordre. Le plus court chemin est inutile si un pont tombe : il faut aussi un **itinéraire de secours**. Et deux itinéraires qui passent par le même pont ne sont pas indépendants.

```mermaid
flowchart LR
    EX["Exchange<br/>market data"] --> WAN["Fibre / cross-connect"]
    WAN --> SWA["Switch A<br/>cut-through"]
    WAN --> SWB["Switch B<br/>secours"]
    SWA --> NICA["NIC A"]
    SWB --> NICB["NIC B"]
    NICA --> APP["Cœur isolé<br/>application"]
    NICB --> APP
    APP --> RISK["Risk gateway"]
    RISK --> OUT["Ordre<br/>émission"]
    MGMT["Plan de management<br/>SSH, logs, PTP"] -.->|"hors chemin critique"| APP
    style APP fill:#e6f7f7,stroke:#0e7c86
    style SWB fill:#fff7e8,stroke:#9a5b06
```

![Architecture du chemin critique et domaines de panne](diagrams/architecture.svg)

---

## 🧩 2. Les briques du chemin critique

| Brique | Ce qu'elle apporte | Ce qu'elle coûte |
|--------|--------------------|------------------|
| **Colocation** | proximité physique de l'exchange, propagation minimale | coût fixe, baie, énergie, câblage, accès |
| **Bare metal** | accès matériel, PTP maîtrisé, pas d'hyperviseur | coût, exploitation, capacité limitée |
| **VM / cloud** | élasticité, industrialisation | virtio, bruit voisin, overlay, contrôle limité |
| **SmartNIC / DPU** | déport du contrôle, virtio accéléré | complexité, dépendance fournisseur |
| **Switch cut-through** | latence plus faible qu'un switch store-and-forward | pas de contrôle d'erreur sur la trame complète |
| **Overlay VXLAN** | segmentation, extension L2 sur L3 | ~50 o d'en-tête, encapsulation/décapsulation, MTU à gérer |
| **Proxy / sidecar** | sécurité, transformation, télémétrie | sauts, files, point de panne |
| **Risk gateway** | limites, conformité, contrôle | latence à intégrer au budget, pas à contourner |

> **Règle :** chaque composant que tu ajoutes sur le chemin critique doit justifier sa latence par une exigence (sécurité, conformité, contrôle). Sinon, il va **à côté** du chemin.

### VXLAN et BGP en clair

- **VXLAN** : encapsule une trame Ethernet dans UDP/IP (port 4789) pour étendre un réseau L2 sur un underlay L3. Ajoute ~50 octets d'en-tête, donc un MTU à ajuster, et un point d'encapsulation/décapsulation avec sa propre variabilité. Sur le chemin critique, on préfère souvent un **underlay L3 explicite** ou un réseau dédié.
- **BGP** : échange des routes entre systèmes autonomes. Sert à la redondance et à l'anycast, mais la convergence se compte en **millisecondes à secondes**, pas en microsecondes. Pour un flux de trading, préfère des routes statiques ou des politiques locales ; réserve BGP à la bordure ou au plan de secours.

---

## 🏗️ 3. Architectures de référence et compromis

| Architecture | Force | Faiblesse | Usage typique |
|--------------|-------|-----------|---------------|
| **Colocation bare metal** | propagation minimale, PTP maîtrisé, accès matériel | coût fixe, capacité limitée, opérations sur site | exécution d'ordres, market data critique |
| **Colocation VM / nuage privé** | mutualisation, industrialisation | hyperviseur, virtio, bruit voisin | services moins critiques, préproduction |
| **Cloud public** | élasticité, déploiement rapide, services managés | jitter, overlay, contrôle limité, egress | recherche, backtest, analytics, débordement |
| **Hybride** | recherche/backtest dans le cloud, exécution colocalisée | synchronisation, gouvernance | cas le plus fréquent en trading |
| **SmartNIC / DPU** | séparation contrôle/données, isolation | complexité, dépendance fournisseur | grande échelle |

### Le choix se fait par exigence dominante

1. **Latence de propagation** → colocation la plus proche.
2. **Maîtrise du jitter** → bare metal, réseau dédié, pas d'overlay.
3. **Élasticité** → cloud, mais alors accepte un SLO différent.
4. **Coût total** → hybride souvent.
5. **Conformité / sécurité** → zones, ACL, chemins de contrôle dédiés.

Une architecture hybride doit définir explicitement la **frontière de confiance** cloud ↔ colocation : quels flux traversent Internet ou un lien privé, quelles données sont répliquées, quel chemin de secours fonctionne en cas de panne du cloud, et quelle est la latence de reprise. Le cloud peut être un bon **plan de secours dégradé**, à condition d'être testé et de ne pas partager les mêmes dépendances (DNS, identité, bus de messages, région).

### CPU pinning : réserver chaque cœur à un rôle

Le **CPU pinning** consiste à dire : « ce thread, cette IRQ ou ce polling tournera **toujours** sur ce cœur ». Ce n'est pas une optimisation esthétique : sans placement explicite, l'ordonnanceur peut migrer un thread en pleine session, le réveiller sur un cœur froid, ou le faire partager un cœur avec une IRQ ou un collecteur de métriques. Tu ajoutes alors des **cache misses**, des défauts de TLB et des réveils imprévisibles.

| Cœur / ensemble | Rôle typique | Pourquoi le séparer |
|-----------------|--------------|---------------------|
| Cœurs d'IRQ | une file RSS → une IRQ → un cœur | le softirq ne doit pas attendre l'application |
| Cœur de polling | boucle `rx_burst` / application critique | pas de tick, pas d'IRQ, pas de migration |
| Cœurs applicatifs | threads de décision, risk gateway | localité cache et budget de latence stable |
| Cœur système | SSH, collecte, journaux, agent | ne jamais voler le CPU critique |
| Un ou deux cœurs de réserve | bascule, pics, tests | garder de la capacité en mode dégradé |

**Les outils et leur limite :**

- `isolcpus=`, `nohz_full=`, `rcu_nocbs=` (paramètres de démarrage noyau) retirent les cœurs désignés du scheduling général et des ticks : ils ne sont **pas** une isolation parfaite, mais réduisent fortement le bruit.
- Un **cgroup cpuset** (ou `cpuset.cpus` pour un conteneur) réserve un ensemble de cœurs à un service. C'est la bonne approche pour les charges conteneurisées.
- `taskset -pc <pid>` ou `sched_setaffinity()` épingle un thread ou un processus. Attention : `taskset` seul ne protège pas des IRQ, du tick ou des autres processus ; il faut le combiner avec `isolcpus`/cpuset et l'affinité des IRQ.
- Vérifie la **topologie réelle** avant de choisir : `lscpu -e`, `numactl -H`, `lstopo`. Sur un CPU avec SMT, deux threads logiques partagent des unités d'exécution : épingle le **frère** (sibling) du cœur critique ou désactive SMT pour ce cœur.
- Pour les IRQ, l'affinité se lit dans `/proc/irq/<n>/smp_affinity_list` et se règle via `irqbalance --banirq` ou une configuration udev/systemd versionnée. Ne désactive pas `irqbalance` sans répartir les IRQ explicitement.
- Vérifie le résultat en charge réelle : `ps -eo pid,psr,pcpu,comm`, `mpstat -P ALL 1`, `perf sched`, et les compteurs de migrations. Un thread « épinglé » qui change de cœur dans les logs est un thread mal épinglé.

> **Piège :** épingler l'application et le polling sur le **même** cœur les fait se battre pour le même CPU ; les épingler sur des cœurs **frères SMT** partage les unités d'exécution et la mémoire cache. Dessine d'abord la carte des cœurs, puis attribue les rôles.

---

## 🛡️ 4. Redondance et domaines de panne : le piège des fausses garanties

Deux NIC dans le même serveur, reliées au **même switch**, ne protègent pas d'une panne de switch. Deux switches dans la même baie ne protègent pas d'une panne d'alimentation. Deux chemins qui partagent le même Grandmaster PTP ne protègent pas de sa défaillance.

### Table des domaines de panne

| Domaine | Composants affectés | Prévention | Temps de reprise attendu |
|---------|---------------------|------------|---------------------------|
| Cœur / CPU | thread, IRQ, polling | isolation, redondance serveur, N+1 | secondes à minutes |
| Carte NIC / PCIe | queue, timestamping, lien | deux NIC, deux slots, pilotes testés | secondes |
| Switch / ToR | tous les liens du rack | deux ToR, MLAG ou routage redondé | ms à secondes |
| Lien / optique | flux traversant le lien | deux liens, deux chemins, BFD | ms à secondes |
| Alimentation / froid | baie entière | deux arrivées, onduleur, baie distincte | minutes à heures |
| Horloge | timestamps, ordonnancement | deux GM, holdover, GNSS | µs (bascule PTP) |
| Configuration | tous les serveurs | versionnement, déploiement progressif, rollback | minutes |
| Dépendance externe | session, DNS, auth | cache, chemin de secours, suppression du chemin critique | variable, à borner |

### Les trois temps à mesurer

1. **Détection** : combien de temps avant de savoir que le composant est mort ?
2. **Convergence** : combien de temps avant que le trafic arrive ailleurs ?
3. **Rétablissement applicatif** : combien de temps avant que la session FIX soit de nouveau exploitable, sans ordre dupliqué ?

Le budget de bout en bout doit inclure le **pire cas** de ces trois temps, pas seulement le nominal.

### Modes de redondance

| Mode | Principe | Piège |
|------|----------|-------|
| **Actif / passif** | le standby est chaud, prêt à reprendre | détection dépendante du composant fautif ; sessions à rétablir |
| **Actif / actif** | deux chemins traitent en parallèle | symétrie des chemins, retour par le même équipement, capacité après perte |
| **Bonding LACP (802.3ad)** | agrégation avec hash | un **flux unique** reste sur un seul lien : sa perte coupe le flux même si l'agrégat existe |
| **Anycast / BGP** | même adresse annoncée depuis plusieurs sites | convergence lente, changement de chemin en cours de session |
| **Bascule PTP** | second GM | risque de step ou de dérive temporaire |

> **Un basculement non testé est une hypothèse, pas une garantie.** Teste à froid, puis à chaud, et mesure la perte de session et le temps de reprise.

---

## 📡 5. Multicast de production

Le multicast est le mode naturel du market data : un émetteur, plusieurs abonnés, un arbre de distribution.

### ASM vs SSM

| Mode | Principe | Complexité | Sécurité |
|------|----------|------------|----------|
| **ASM** | n'importe quelle source peut envoyer au groupe ; un rendez-vous (RP) construit l'arbre | plus complexe (RP, états) | à filtrer par source |
| **SSM** | l'abonné spécifie la source (`(S,G)`) | plus simple, arbre direct | meilleure maîtrise de la source |

### Ce qu'il faut vérifier sur le réseau

- TTL, frontières de domaine, filtrage par source et par groupe ;
- PIM sur chaque switch, capacité des tables multicast ;
- IGMP snooping et querier ;
- comportement en cas de lien redondant (asserts PIM) ;
- priorité/QoS du flux multicast par rapport à l'unicast.

### La perte multicast est silencieuse

UDP n'accuse pas réception. L'application doit :

1. tenir un **numéro de séquence** par canal ;
2. détecter les **gaps** ;
3. distinguer perte, déséquencement et doublon ;
4. déclencher une récupération : snapshot cohérent, canal de replay, ou abandon jusqu'à resynchronisation.

Un flux de marché peut tolérer une perte si la décision n'est pas prise sur un état incomplet. Un flux d'ordres ne le tolère pas. Documente le **SLA de récupération** et teste-le en injectant des pertes contrôlées.

> **Conflation :** ne garder que le dernier état par instrument réduit la charge, mais introduit de la latence et perd la séquence. Distingue bien conflation et perte.

---

## 🧱 6. Firewall et contrôle : hors du chemin, pas dedans

Un firewall *stateful* qui inspecte chaque paquet sur le chemin critique ajoute latence, mémoire et point de panne. La bonne approche : **séparer la politique du chemin des données**.

| Option | Latence ajoutée | Sécurité | Panne | Piège |
|--------|-----------------|----------|-------|-------|
| ACL stateless sur switch | négligeable | filtrage L3/L4 | le switch continue de forwarder | pas de journal applicatif riche |
| Tap / SPAN + IDS hors ligne | nulle sur le flux | détection, pas de blocage | la sonde tombe sans impact | le miroir peut saturer le switch |
| Broker de paquets | faible à moyenne | filtrage centralisé, logs | dépend du mode bypass | file si buffer |
| Firewall bypass fail-open | faible en nominal | stateful | **fail-open = perte de contrôle** | risque de dérive de politique |
| Proxy applicatif | élevée | contenu, auth, audit | point de panne unique | handshake, sessions, mémoire |

Le plan de management (SSH, collecte, déploiement) passe par un **réseau hors bande** ou un VLAN dédié, avec authentification forte et journalisation. Le plan de données applique un **deny par défaut** sur les flux non nécessaires, mais cette politique doit être testée pour ne pas bloquer la récupération.

---

## ⏱️ 7. Temps, capacité et supervision intégrés

Une architecture se juge aussi sur ce qui l'entoure :

- **Temps** : deux sources PTP, GM redondant, plan de holdover, surveillance de l'offset et de la dérive. Ne mélange pas des équipements non synchronisés dans une même mesure.
- **Capacité** : garde au moins **un cœur de réserve** pour les IRQ, la supervision et les pics. Vérifie que la perte d'un serveur ou d'un lien laisse une capacité suffisante pour le mode dégradé. Un système à 90 % au nominal n'a aucune marge pour absorber la panne d'un pair.
- **Supervision** : les métriques doivent mesurer **les mêmes points** que le budget de latence, sinon la comparaison est impossible. Compteurs NIC, drops, offsets PTP, latence par segment, profondeur de file, gaps, état des sessions.
- **Mode dégradé** : définis à l'avance quels flux sont abandonnés, quels ordres sont bloqués, quelles fonctions sont désactivées, et comment on décide du retour à la normale.

---

## 🧮 8. Budget de latence et SLO

Un budget de latence est un contrat par étage. Exemple pour un flux d'ordres :

| Étage | Budget | Métrique de supervision | Propriétaire |
|-------|-------:|-------------------------|--------------|
| Propagation + switches | 60 µs | RTT switch, timestamp NIC | réseau |
| NIC + PCIe | 80 µs | timestamp matériel, PCIe | infra |
| Pile ou bypass | 90 µs | `sk_buff` → app, cycles/paquet | système |
| Application + risque | 200 µs | p50/p99 par étape | dev |
| Sérialisation + émission | 40 µs | timestamp Tx, ACK | dev |
| Marge rafales | 30 µs | profondeur de file | tous |
| **Total** | **500 µs** | p99 de bout en bout | — |

**Règles :**

- Chaque étage a un **propriétaire** et un **instrument**.
- On ne compare que des mesures dans le **même domaine temporel**.
- Le budget est écrit en **distribution** : « p50 < 150 µs, p99 < 500 µs, p999 < 1 ms », avec la charge, la fenêtre et la topologie.
- La **marge** n'est pas du gaspillage : c'est ce qui absorbe les rafales et les bascules.

Convertir le budget en SLO : « p99 de bout en bout < 500 µs pendant 99,9 % des fenêtres de 5 minutes ». Le module 10 détaille SLI, SLO et budget d'erreur.

---

## 🧪 9. Atelier — auditer une conception

### Le schéma fourni

```text
Exchange → switch unique (cut-through) → baie A
  serveur unique → NIC unique → 8 cœurs
  app + risk gateway sur le même serveur
  capture permanente sur le même disque que les logs
  PTP : un seul grandmaster, sans holdover documenté
  management : VLAN du plan de données
  ordres : TCP sans pool de connexions
  aucun test de bascule documenté
```

### Questions

1. Cite trois **domaines de panne** non couverts.
2. Pourquoi le management sur le VLAN de données est-il un problème ?
3. Quels sont les trois temps à mesurer lors d'une bascule ?
4. Le PTP unique est-il acceptable ? Que propose-tu ?
5. Pourquoi le TCP sans pool de connexions est-il un problème pour la latence ?
6. Propose une version cible en 6 points, avec les compromis.

<details>
<summary>Voir une correction raisonnable</summary>

1. Switch unique (panne de commutation), serveur unique (panne CPU/OS), NIC unique, baie unique (alimentation/froid), GM PTP unique, capture sur le même disque (remplit le disque et perturbe les logs).
2. Le plan de management doit être séparé : un accès compromis au plan de données ne doit pas donner SSH ou accès aux logs. VLAN dédié ou réseau hors bande, bastion, MFA, journalisation.
3. Détection, convergence, rétablissement applicatif (session FIX exploitable, aucun ordre dupliqué).
4. Un seul GM sans holdover documenté est un point de panne unique. Propose deux sources GNSS / deux GM, switches PTP-aware, surveillance de l'offset, durée de holdover et comportement dégradé explicite.
5. Chaque nouvelle connexion TCP paie un handshake (au moins 1 RTT) et l'initialisation de la congestion. Sur un flux d'ordres, la connexion doit être établie et maintenue à l'avance.
6. Version cible : (a) deux switches sur domaines distincts ; (b) deux serveurs ou au moins deux NIC/chemins ; (c) plan de management séparé ; (d) PTP redondé + holdover ; (e) capture déclenchée, bornée, hors disque des logs ; (f) pool de connexions, budget par étage, tests de bascule et de rollback documentés.

</details>

---

## ⚠️ 10. Pièges classiques

- **« On a deux liens, donc on est redondants. »** S'ils passent par le même switch, la même baie ou le même GM, non.
- **« On ajoute un proxy pour la sécurité. »** Tu ajoutes une file, un saut et un point de panne ; mesure-le et place-le hors du chemin si possible.
- **« Le cloud suffit pour le trading. »** Peut-être pour le backtest ; pour l'exécution, le jitter et la virtualisation sont souvent incompatibles avec un budget en µs.
- **« Le bonding me protège. »** Un flux unique reste sur un seul lien membre ; sa perte coupe le flux.
- **« Le multicast est fiable. »** Non : la perte est silencieuse, l'application doit détecter et récupérer.
- **« On verra le mode dégradé en cas de panne. »** Il se conçoit avant, et se teste.
- **« La supervision est sur le chemin critique. »** Elle doit être à côté, pas devant.

---

## 🧠 Quiz de sortie

1. Qu'est-ce qu'un domaine de panne ? Donne un exemple de fausse redondance.
2. Quels sont les trois temps d'une bascule ?
3. Pourquoi un flux unique peut-il être coupé alors que le bonding LACP est monté ?
4. Quelle est la différence entre ASM et SSM ?
5. Comment une perte multicast est-elle détectée ? Comment est-elle récupérée ?
6. Pourquoi un firewall stateful sur le chemin critique est-il risqué ?
7. Pourquoi faut-il garder un cœur de réserve et une marge de capacité ?
8. Pourquoi un overlay VXLAN peut-il être problématique sur un flux critique ?

<details>
<summary>Voir les réponses</summary>

1. Un ensemble de composants qui peuvent tomber ensemble. Exemple de fausse redondance : deux NIC branchées sur le même switch, ou deux switches dans la même baie avec la même alimentation.
2. Détection, convergence du trafic, rétablissement applicatif (session exploitable, pas de doublon).
3. Parce que LACP répartit par hash : un flux unique est haché sur un seul lien membre. Si ce lien tombe, le flux est coupé même si l'agrégat existe.
4. ASM permet à n'importe quelle source d'envoyer au groupe via un rendez-vous (RP) ; SSM impose à l'abonné de spécifier la source `(S,G)`, ce qui simplifie l'arbre et la sécurité.
5. Par numéro de séquence applicatif. Récupération par snapshot cohérent et/ou canal de replay, ou abandon jusqu'à resynchronisation.
6. Il ajoute de la latence, de la mémoire et un point de panne. En mode fail-open, une panne supprime le contrôle ; en mode fail-closed, elle coupe le flux.
7. Pour que les pics, les IRQ, la supervision et la perte d'un pair restent absorbables. Un système sans marge sature dès le premier imprévu et ne laisse plus de capacité pour diagnostiquer.
8. Il ajoute ~50 octets d'encapsulation, un MTU à gérer, une décapsulation et de la variabilité. Sur un flux critique, on préfère un underlay L3 explicite.

</details>

---

## ✅ Ce que tu sais faire maintenant

- Tracer un chemin critique complet de l'exchange à l'ordre, avec ses files et ses domaines de panne.
- Comparer colocation, cloud, hybride et bare metal selon les exigences.
- Expliquer ASM/SSM, la détection de gaps multicast et la récupération.
- Choisir où placer firewall, supervision et management sans casser le budget.
- Définir un budget par étage avec propriétaire, instrument et marge, et le traduire en SLO.
- Auditer une conception et proposer des corrections priorisées.

> **À retenir :** une architecture se juge sur son **pire chemin** et ses **domaines de panne**, pas sur la somme des fiches techniques. Le plus court chemin qui satisfait la sécurité et le contrôle, avec une redondance réellement indépendante et testée, voilà la cible.

---

[← Module 6](07-module-6-diagnostic.md) · [Index](README.md) · [Module 8 →](09-module-8-securite.md)
