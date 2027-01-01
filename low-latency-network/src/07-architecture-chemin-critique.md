# Module 7 : Architecture du chemin critique

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

Concevoir le chemin critique, c'est tracer un itinéraire : bourse → switch → NIC → ring → cœur isolé → application → risque → ordre. Trois questions guident toutes les décisions :

- **Quel est le chemin le plus court** qui respecte la sécurité et le contrôle ? Chaque proxy, sidecar, pare-feu ou overlay ajoute des files, de la latence et des pannes.
- **Quels sont les domaines de panne ?** Deux liens qui passent par le même switch ne sont pas deux chemins indépendants.
- **Comment bascule-t-on ?** Une redondance non testée est une hypothèse. Le plan de management (logs, PTP, capture) reste hors du chemin critique.

![Architecture redondée : deux chemins distincts, un ring, un cœur isolé et un plan de management séparé](assets/08-architecture.svg)

## 3. La construction mentale

![Architecture d'un chemin réseau critique](assets/diagrams/architecture.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **7.1 Le chemin de bout en bout et le choix d'hébergement**
- **7.2 Redondance, domaines de panne et temps de convergence**
- **7.3 Multicast, BGP, sécurité et contrôle hors du chemin**
- **7.4 Modèle de conception, ADR et revue par propriétés**

## 4. Le mécanisme réel

### 7.1 Le chemin de bout en bout et le choix d'hébergement

Une architecture de trading à faible latence se conçoit **de bout en bout**, pas composant par composant. Le chemin critique relie l'exchange, le réseau, la NIC, le noyau ou le bypass, l'application, la **risk gateway** (passerelle de contrôle des risques), l'émission des ordres et l'accusé de réception. Chaque élément ajouté (pare-feu, proxy, équilibreur de charge, sidecar, chiffrement, collecteur synchrone) ajoute un saut, une file et un point de panne. La bonne question n'est donc pas « quel composant est le plus rapide ? » mais « quel chemin le plus court et le plus déterministe satisfait les exigences de sécurité, de contrôle et de supervision ? ». Un chemin plus long mais stable peut battre un chemin court dont le p99 s'envole sous charge.

Le choix d'hébergement découle de l'exigence dominante. La **colocation** rapproche les serveurs de l'exchange : elle réduit la propagation (quelques dizaines de microsecondes par centaine de kilomètres de fibre) et donne accès au matériel, à la NIC et à PTP, au prix de contraintes de baie et d'exploitation. Le **cloud public** apporte élasticité et déploiement rapide, mais ajoute virtualisation, overlay et bruit voisin : il convient à la recherche et au backtest. L'architecture **hybride** combine recherche dans le cloud et exécution colocalisée sur bare metal. Une **VM** convient aux services non critiques ; une **SmartNIC/DPU** déporte contrôle et isolation, avec plus de complexité. Définissez toujours la frontière de confiance entre environnements et vérifiez que le secours ne partage pas les dépendances (DNS, annuaire, messagerie, région) du site primaire.

| Architecture | Force | Faiblesse | Usage typique |
|---|---|---|---|
| Colocation bare metal | Propagation minimale, matériel et PTP maîtrisés | Coût fixe, capacité limitée, opérations sur site | Exécution d'ordres, market data critique |
| Colocation VM / nuage privé | Mutualisation, industrialisation | Hyperviseur, virtio, bruit voisin, IOMMU | Services moins critiques, préproduction |
| Cloud public | Élasticité, déploiement rapide, services managés | Jitter, overlay, contrôle limité, sortie coûteuse | Recherche, backtest, analytics, débordement |
| Hybride | Recherche cloud, exécution colocalisée | Complexité de synchronisation et de gouvernance | Cas le plus fréquent en trading |
| SmartNIC / DPU | Déport du contrôle, isolation, virtio accéléré | Complexité, dépendance fournisseur, observabilité | Séparation contrôle/données à grande échelle |

Le budget de latence rend ces compromis mesurables. Pour un flux d'ordre de bout en bout avec une enveloppe de 400 µs, on peut répartir par exemple 30 µs pour la propagation et les switches, 20 µs pour la NIC et PCIe, 40 µs pour la pile noyau et la socket, 120 µs pour le parsing et la décision, 50 µs pour le contrôle des risques, 60 µs pour la sérialisation et l'émission, et 80 µs de marge. Ce budget n'est pas une prévision : c'est un **contrat de mesure** qui précise la charge, la taille des messages, la définition du p99, la fenêtre, le nombre d'échantillons et la précision des horloges. Si la mesure de bout en bout dépasse la somme des segments, il manque un étage non instrumenté (proxy, switch, attente de verrou, ordonnanceur) ou une différence d'horloge. À chaque changement de pilote, de version ou de switch, comparez chaque étage à son enveloppe, pas seulement le total.

### 7.2 Redondance, domaines de panne et temps de convergence

La redondance utile se raisonne en **domaines de panne**, pas en nombre de composants. Deux NIC dans le même serveur reliées au même switch ne protègent pas d'une panne de switch ; deux switches dans la même baie ne protègent pas d'une coupure d'alimentation ou de refroidissement ; deux chemins qui partagent le même grandmaster PTP ou le même routeur de bordure ne protègent pas de leur défaillance. Pour chaque composant, demandez ce qui tombe avec lui : alimentation, baie, ToR (*Top of Rack*), spine, transceiver, firmware, outil de configuration ou opération humaine. Une architecture se juge sur son **pire chemin** et sur l'indépendance réelle de ses secours. Un système à 90 % d'utilisation nominale n'a pas de marge pour absorber la panne d'un pair : gardez au moins un cœur de réserve pour les IRQ, la supervision et les pics, et définissez le **mode dégradé**, quels flux sont abandonnés, quels ordres sont bloqués, quelles fonctions sont désactivées, comment on décide du retour à la normale.

| Domaine de panne | Composants affectés | Prévention | Reprise attendue |
|---|---|---|---|
| Cœur / CPU | Thread applicatif, IRQ, polling | Isolation, redondance serveur, N+1 | Secondes à minutes |
| NIC / PCIe | Queue, timestamping, lien | Deux NIC, deux slots, pilotes testés | Secondes |
| Switch / ToR | Tous les liens du rack | Deux ToR, MLAG ou routage redondé | Millisecondes à secondes |
| Lien / optique | Flux traversant le lien | Deux liens, deux chemins, BFD | Millisecondes à secondes |
| Alimentation / refroidissement | Baie entière | Deux arrivées, onduleur, baie distincte | Minutes à heures |
| Horloge | Timestamps, ordonnancement | Deux grands maîtres, holdover, GNSS | Microsecondes à secondes |
| Configuration | Plusieurs serveurs | Versionnement, déploiement progressif, rollback | Minutes |
| Dépendance externe | Session, DNS, authentification | Cache, chemin de secours, suppression du chemin critique | À borner explicitement |

Le **mode de redondance** change le comportement pendant la panne. En actif/passif, le standby doit être chaud : configuration chargée, sessions établies ou rapidement rétablies : et la détection indépendante du composant fautif. En actif/actif, vérifiez la symétrie des chemins et le retour par le même équipement, sinon TCP souffre du déséquencement, ainsi que la capacité restante après perte d'un membre. En **bonding** 802.3ad (LACP), le hash répartit les flux : un flux unique reste sur un seul lien, donc la perte de ce lien coupe le flux même si l'agrégat existe ; le mode actif/passif bascule tout le trafic mais peut exiger des timeouts ARP ou des annonces gratuites. En **anycast**, la convergence BGP peut être plus lente que la détection locale et déplace le trafic sans prévenir.

Mesurez trois temps distincts : la **détection**, la **convergence** (le trafic arrive ailleurs) et le **rétablissement applicatif** (la session FIX redevient exploitable sans ordre dupliqué). Le budget doit couvrir leur pire cas. Les **RTO** (*Recovery Time Objective*, délai de reprise visé) et **RPO** (*Recovery Point Objective*, perte de données tolérée) se testent par injections de panne : coupure de lien ou de switch, arrêt de NIC, perte du grandmaster PTP, saturation d'une file, perte de 0,1 % des paquets multicast, arrêt du collecteur de journaux. Testez aussi le **retour à la normale** : une bascule réussie suivie d'un retour raté reste un incident.

### 7.3 Multicast, BGP, sécurité et contrôle hors du chemin

Le **multicast** sert le market data : un émetteur, plusieurs abonnés, un arbre de distribution. Entre **ASM** (*Any Source Multicast*, IGMPv2/v3 avec rendez-vous) et **SSM** (*Source-Specific Multicast*, IGMPv3 avec source spécifiée), SSM simplifie l'arbre et le filtrage ; ASM ajoute un point de rendez-vous (**RP**). Vérifiez le TTL, le filtrage par source et groupe, le support **PIM** (*Protocol Independent Multicast*), les tables multicast et le comportement en lien redondant (IGMP snooping, querier). La perte multicast est **silencieuse** côté UDP : l'application doit gérer un numéro de séquence par canal, détecter les gaps, distinguer perte, déséquencement et doublon, puis récupérer par snapshot ou rejeu. Un nouvel abonné reçoit le flux à partir du paquet suivant et doit attendre un snapshot. La **conflation** (ne garder que le dernier état par instrument) réduit la charge mais ajoute du retard et perd la séquence : distinguez-la d'une perte.

**BGP** (*Border Gateway Protocol*) et anycast servent à distribuer un service sur plusieurs sites, absorber un DDoS ou fournir un secours géographique, pas à optimiser la latence nominale. La convergence BGP (timers, détection de lien (**BFD**, *Bidirectional Forwarding Detection*), routeurs, préfixes) prend de quelques centaines de millisecondes à plusieurs dizaines de secondes, et le secours peut avoir une latence très différente. Préférez une topologie explicite et déterministe, et réservez BGP à la bordure. En anycast, vérifiez **symétrie** et **persistance** : une route qui change en cours de session casse TCP ; drainez proprement (retrait d'annonces, baisse de local-pref, BFD). Le **VXLAN** encapsule une trame Ethernet dans UDP/IP sur un underlay L3 : environ 50 octets d'en-tête (MTU à ajuster), un point d'encapsulation et de la variabilité ; sur un chemin ultra-critique, préférez souvent un underlay L3 explicite ou un réseau dédié.

La **sécurité** ne s'ajoute pas au milieu du chemin sans mesure. Un pare-feu *stateful* inspecte chaque paquet et ajoute latence, mémoire et point de panne. Séparez la politique du chemin des données : **ACL** stateless sur le switch, miroir **SPAN** ou tap vers une sonde **IDS** (*Intrusion Detection System*) hors ligne, broker de paquets, pare-feu bypass *fail-open*, ou proxy applicatif quand l'inspection du contenu l'exige. Le plan de **management** (SSH, collecte, déploiement) passe par un réseau hors bande ou un VLAN dédié, avec authentification forte et journalisation ; le plan de données applique un **deny par défaut** testé pour ne pas bloquer la récupération. Ne placez jamais DNS, annuaire ou collecteur de logs sur le chemin critique.

| Option de contrôle | Latence ajoutée | Sécurité | Comportement en panne | Piège |
|---|---|---|---|---|
| ACL switch stateless | Négligeable | Filtrage L3/L4, pas d'inspection | Forwarding selon la règle | Journal applicatif limité |
| Tap / SPAN + IDS | Nulle sur le flux | Détection, pas de blocage | La sonde peut tomber sans impact | Le miroir peut saturer le switch |
| Broker de paquets | Faible à moyenne | Filtrage centralisé, journalisation | Dépend du mode bypass | Latence de file si buffer |
| Pare-feu bypass fail-open | Faible en nominal | Stateful, inspection | Fail-open = perte de contrôle | Dérive de politique |
| Proxy applicatif | Élevée | Contenu, authentification, audit | Point de panne unique | Handshake, mémoire, sessions |

### 7.4 Modèle de conception, ADR et revue par propriétés

Un modèle simple décrit chaque flux en cinq couches. **Entrée** : NIC dédiée, queue RSS, IRQ sur un cœur dédié, ring dimensionné, timestamp matériel. **Traitement** : cœur isolé, mémoire NUMA locale, zéro copie si possible, parsing borné, aucune allocation dans le chemin chaud. **Sortie** : socket ou queue dédiée, `TCP_NODELAY`, pacing, buffer dimensionné, horodatage, acquittement. **Contrôle** : risk gateway, limites, **kill switch** (arrêt d'urgence), journal d'audit, métriques. **Secours** : deuxième NIC ou switch, chemin de secours, basculement testé, rollback documenté. Les points de rupture typiques se lisent dans ce modèle : un seul switch, une seule NIC, toutes les IRQ sur un cœur, un pare-feu stateful en ligne, un DNS ou un annuaire sur le chemin, un collecteur de logs synchrone, un disque partagé lent ou une configuration non versionnée.

La **revue de conception** vérifie des propriétés, pas des goûts. L'auteur fournit le schéma (données, management, temps), la liste des flux (source, destination, port, protocole, débit, budget), les composants et leur redondance, les décisions et le budget par étage. On parcourt chaque flux de bout en bout en demandant : où peut-il être perdu, retardé, altéré ? comment le sait-on ? comment revient-on à un état sain ? Les constats sont **classés** avec propriétaire, échéance et critère de vérification : « ajouter un compteur de drops par queue et une alerte à zéro, vérifiée par injection de perte » est actionnable ; « plus de supervision » ne l'est pas.

L'**ADR** (*Architecture Decision Record*) capture le contexte, la décision, les options écartées, les conséquences et le statut. Un ADR minimal contient : titre, date, statut (`proposé`, `accepté`, `remplacé`), contexte et forces, décision, alternatives écartées, conséquences, risques et plan de vérification. Exemples : colocation contre cloud, noyau contre AF_XDP ou DPDK, multicast contre unicast, PTP sur NIC dédiée contre horloge système, pare-feu stateful hors chemin, actif/passif contre bonding, politique de capture. Les ADR se versionnent avec le code et se lient aux tickets et aux runbooks.

L'atelier du module 7 audite une conception : NIC sur le nœud NUMA 0, application sur le nœud 1, IRQ sur les cœurs critiques, NIC et switch uniques, source PTP unique, capture permanente, pare-feu stateful et buffer de 8 Mo pour un lien 10 Gbit/s avec 80 µs de RTT. Le **BDP** vaut `10e9 / 8 × 80e-6 = 100 000` octets ; 8 Mo représentent 80 fois le BDP et ajoutent potentiellement des millisecondes de file. Le script produit sept constats, à classer selon l'impact (probabilité × gravité) et l'effort : les correctifs à fort impact et faible effort (affinité IRQ, capture réduite, buffer dimensionné, documentation) se traitent immédiatement ; ceux à fort impact et fort effort (redondance NIC/switch, second grandmaster) exigent un plan daté et un mode dégradé documenté. Chaque remédiation a un test de vérification : « IRQ réparties » se prouve par `/proc/interrupts` et une charge ; « redondance testée » par une coupure contrôlée et la mesure du temps de bascule et de perte de session.

> **À retenir** : Une architecture faible latence est un chemin court, déterministe et observable, avec une redondance testée et des contrôles de sécurité placés intelligemment. Raisonnez en domaines de panne et en temps de détection, de convergence et de rétablissement applicatif ; documentez chaque décision dans un ADR, mesurez chaque étage contre son budget et n'ajoutez un saut que s'il est justifié.

## 5. L'application

**Objectifs du chapitre**

- Concevoir une topologie réseau à faible latence : NIC, queues, CPU, NUMA, switches et redondance.
- Comprendre les compromis entre colocation, cloud, bare metal et virtualisation.
- Organiser le multicast, le failover, la supervision et les chemins de secours.
- Réaliser l'atelier : auditer une conception et identifier les points de rupture.

**Mise en pratique guidée**

- **7.2 Atelier : Auditer une conception** — évaluer une description de plateforme et produire des constats priorisés.
  - Étapes : Priorisation et plan de remédiation · Plan de basculement type · Injections de défaillance et métriques de validation

## 6. La vérification

1. Pourquoi le chemin le plus court n'est-il pas toujours le meilleur ?
2. Quels sont les risques du multicast pour le market data ?
3. Pourquoi un basculement non testé est-il une fausse redondance ?
4. Quels composants doivent être hors du chemin critique ?
5. Comment concilier sécurité et latence pour un firewall ?
6. Quels sont les domaines de panne à considérer au-delà des NIC et des switches ?
7. Quelle différence entre temps de détection, de convergence et de rétablissement applicatif ?
8. Quelles décisions méritent une ADR et comment la reliez-vous au runbook ?
9. Pourquoi anycast peut-il dégrader une session TCP longue ?
10. Comment vérifier qu'un plan de secours cloud ne partage pas les dépendances du chemin primaire ?

> **À retenir**
> Une architecture faible latence est un **chemin court, déterministe et observable**, avec une redondance testée et des contrôles de sécurité placés intelligemment. Chaque saut doit être justifié par un besoin et mesuré.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Concevoir une topologie réseau à faible latence : NIC, queues, CPU, NUMA, switches et redondance.
> - Comprendre les compromis entre colocation, cloud, bare metal et virtualisation.
> - Organiser le multicast, le failover, la supervision et les chemins de secours.
> - Réaliser l'atelier : auditer une conception et identifier les points de rupture.

**Durée** : 4 h 30 · **Prérequis** : modules 1 à 6 · **Atelier associé** : conception.

## 7.0 Comprendre les concepts

### Vue d'ensemble

Concevoir un chemin critique, c'est tracer **un itinéraire** sur une carte : entre l'endroit où naît le signal et l'endroit où arrive votre ordre, chaque composant est un carrefour avec sa propre latence, ses files et ses pannes possibles. Un bon itinéraire n'est pas seulement le plus court ; il doit aussi rester praticable si un pont est fermé.

```text
  bourse ──► fibre ──► switch A ──► NIC A ──► ring ──► cœur isolé ──► application
                          │                                  │
                          │ (domaine de panne distinct)      ├──► contrôle de risque
                          ▼                                  │
                        switch B (secours)                   └──► émission ordre
```

![Architecture redondée : deux chemins distincts, un ring, un cœur isolé et un plan de management séparé](assets/08-architecture.svg)

Trois idées à garder en tête :

- **Un maillon partagé est un point de panne commun.** Deux liens qui passent par le même switch ne sont pas deux chemins indépendants.
- **Chaque étage ajoute une file.** Ajouter un proxy, un sidecar ou une encapsulation VXLAN ajoute de la latence, du jitter et une surface d'attaque.
- **La redondance se teste.** Deux chemins ne valent que si le basculement est mesuré, documenté et répété.

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 6, bases de routage/commutation, savoir ce qu'est une adresse IP, un port, un VLAN et un flux TCP/UDP ; multicast, BGP et VXLAN sont définis ci-dessous.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Chemin critique | Suite d'étapes qu'un tick ou un ordre doit traverser pour produire l'effet attendu | Chaque saut, file ou chiffrement s'additionne au budget de latence |
| Saut / hop | Passage par un composant supplémentaire (switch, proxy, firewall, sidecar) | Ajoute latence, jitter, point de panne et surface d'attaque |
| Colocation | Hébergement physique près de l'exchange ou du lieu d'exécution | Réduit la propagation ; impose baie, énergie, froid et accès |
| Cloud / bare metal | Infrastructure virtualisée partagée / serveur dédié maîtrisé | Le cloud apporte élasticité mais variabilité et overlay ; le bare metal donne le contrôle |
| Overlay / VXLAN | Encapsulation L2 dans UDP/IP, port 4789, environ 50 octets d'overhead | Ajoute de l'encapsulation/décapsulation et un MTU à gérer ; peu adapté au chemin le plus critique |
| BGP | Protocole d'échange de routes entre systèmes autonomes | Utilisé pour anycast/redondance WAN ; la convergence se compte en ms à s, pas en µs |
| ASM / SSM (multicast) | Arbre multicast partagé / abonnement à une source précise | Le market data multicast exige adhésion, gestion des gaps et filtrage |
| IGMP / PIM | Signal d'adhésion d'un hôte / protocoles de construction d'arbre multicast | Un mauvais PIM ou IGMP crée des pertes ou des flux inutiles |
| Bonding LACP | Agrégation de liens avec répartition par hash | Un hash inadapté envoie tout un flux sur un lien saturé |
| Actif/passif, actif/actif | Secours qui ne traite rien / deux chemins qui traitent en parallèle | Détermine le temps de bascule et l'état des sessions TCP/FIX |
| RTO / RPO | Temps de reprise cible / perte de données acceptable | Cadre le choix de redondance, de réplication et de stockage |
| Domaine de panne | Ensemble de composants qui peuvent tomber ensemble | Deux liens qui partagent le même switch ne sont pas deux domaines |
| SLA / SLO | Engagement contractuel / objectif interne mesurable | Un budget de latence n'a de sens que rattaché à un SLO mesuré |
| Frontière de confiance | Coupe entre zones de niveaux de sécurité différents | Le chemin critique doit traverser le moins de frontières possible, mais les traverser proprement |

**VXLAN et BGP en clair** : VXLAN encapsule une trame Ethernet dans un paquet UDP/IP pour étendre un réseau L2 sur un underlay L3. Pratique pour le cloud et la segmentation, il ajoute un en-tête (environ 50 octets, donc un MTU à ajuster), un point d'encapsulation/décapsulation et de la variabilité : sur un chemin de trading ultra-critique, on préfère souvent un underlay L3 explicite ou un réseau dédié. BGP, lui, échange des routes entre AS ; il sert à la redondance et à l'anycast, mais sa convergence n'est pas instantanée et doit être testée en cas de panne de lien ou de session.

### Schéma : traversée complète et domaines de panne

```text
exchange
  |  lien physique / cross-connect           [domaine A]
  v
switch A (cut-through) ══ switch B (secours)  [domaine B distinct]
  |  VLAN/underlay dédié (pas d'overlay ici)
  v
NIC A / NIC B -> ring -> cœur isolé -> app
  |                                      |
  |                                      +-> risk gateway -> sortie ordre
  v
capture/PTP <-- plan de management séparé (kernel, firewall, logs)

chaque boîte = latence de séjour + file + point de panne + frontière de confiance
```

> **En production / hedge fund** : Une architecture se juge sur son pire chemin et ses domaines de panne : deux alimentations, deux switches, deux NIC, deux chemins de temps, deux liens, mais surtout des chemins réellement indépendants. Le plan de management, les logs et les sauvegardes ne passent pas par le chemin critique. Les bascules sont testées à froid puis à chaud, avec un objectif de perte de session borné et une mesure du temps de convergence.
>
> **Erreur de débutant** : Additionner des redondances qui partagent le même switch, le même rack ou le même PTP, ou mettre un proxy/overlay « pour la sécurité » sur le chemin le plus sensible sans mesurer son coût. Un basculement non testé est une hypothèse, pas une garantie.
>
> **À savoir expliquer** : Pourquoi le chemin le plus court n'est pas toujours le meilleur si la sécurité ou le contrôle exigent un saut, où placer chaque composant (switch, NIC, bypass, risk gateway), et comment VXLAN/BGP/multicast/bonding changent le MTU, la convergence, la perte et l'observabilité. Sachez aussi justifier colocation vs cloud et actif/passif vs actif/actif avec RTO/RPO et budget de latence.

Une architecture de trading à faible latence se conçoit **de bout en bout**, pas composant par composant. Le chemin critique relie l'exchange, le réseau, la NIC, le kernel/bypass, l'application, la risk gateway, l'ordre de sortie et l'accusé. Chaque ajout (firewall, proxy, load balancer, sidecar, encryption) ajoute des sauts, des files et des points de panne. La question n'est pas « quel est le composant le plus rapide ? » mais « quel est le chemin le plus court et le plus déterministe qui satisfait les exigences de sécurité et de contrôle ? ».

La **colocation** place les serveurs près de l'exchange pour réduire la propagation ; elle impose des contraintes de baie, d'alimentation, de refroidissement, de câblage et d'accès. Le **cloud** offre l'élasticité mais ajoute de la virtualisation, du réseau overlay et une variabilité de performance souvent incompatible avec les budgets les plus stricts. Une architecture hybride est fréquente : recherche/backtest dans le cloud, exécution colocalisée sur bare metal.

Le **multicast** est courant pour le market data : un émetteur, plusieurs abonnés, un arbre de distribution. Il faut gérer l'adhésion (IGMP/PIM), la perte, les gaps de séquence, la récupération (snapshot, replay), le filtrage et la sécurité. Le **unicast** simplifie la sécurité et le contrôle de flux mais multiplie les flux et la charge. Le choix dépend de la venue, du nombre de consommateurs et du besoin de scalabilité.

La **redondance** doit être testée : deux NIC, deux switches, deux liens, deux alimentations, deux chemins de temps. Un basculement non testé est une hypothèse. Définissez le mode (actif/passif, actif/actif, anycast, bonding LACP), le temps de détection, le temps de convergence et le comportement des sessions TCP/FIX pendant le basculement. Un `bonding` mal configuré peut hasher les flux sur un lien saturé ; un `failover` peut perdre les sessions.

La **supervision** doit être sur le chemin ou à côté sans le perturber : compteurs NIC, drops, offsets PTP, latence par segment, profondeur de file, taux de messages, gaps de séquence, état des sessions, erreurs applicatives. Les captures et traces lourdes doivent être déclenchées, pas permanentes.

### Architectures de référence et compromis

Trois familles couvrent la plupart des besoins, avec des variantes intermédiaires (VM dédiée, conteneur sur bare metal, SmartNIC, cross-connect physique, cloud dédié avec placement affinity). Le choix se fait par **exigence dominante** : latence de propagation, maîtrise du jitter, contrôle de la configuration, coût total ou élasticité.

| Architecture | Force | Faiblesse | Usage typique |
|---|---|---|---|
| Colocation bare metal | Propagation minimale, accès matériel, PTP maîtrisé | Coût fixe, capacité limitée, opérations sur site | Exécution d'ordres, market data critique |
| Colocation VM/nuage privé | Mutualisation, industrialisation | Hyperviseur, virtio, bruit voisin, IOMMU | Services moins critiques, préproduction |
| Cloud public | Élasticité, déploiement rapide, services managés | Jitter, réseau overlay, contrôle limité, sortie coûteuse | Recherche, backtest, analytics, débordement |
| Hybride | Recherche/backtest dans le cloud, exécution colocalisée | Complexité de synchronisation et de gouvernance | Cas le plus fréquent en trading |
| SmartNIC/DPU | Déport du contrôle, virtio accéléré, isolation | Complexité, dépendance fournisseur, observabilité | Séparation contrôle/données à grande échelle |

Une architecture hybride doit définir explicitement la **frontière de confiance** entre le cloud et la colocation : quels flux traversent Internet ou un lien privé, quelles données sont répliquées, quel chemin de secours est utilisable pendant une panne du cloud, et quelle est la latence de reprise. Le cloud peut être un excellent plan de secours **dégradé** (capacité réduite, modes limités, pas de trading haute fréquence), à condition d'être testé et de ne pas partager les mêmes dépendances (DNS, identity provider, message bus, region) que le chemin primaire.

### Redondance, domaines de panne et temps de convergence

La redondance utile se raisonne en **domaines de panne**, pas en nombre de composants. Deux NIC dans le même serveur, reliées au même switch, ne protègent pas d'une panne de switch ; deux switches dans la même baie ne protègent pas d'une panne d'alimentation ou de refroidissement ; deux chemins qui partagent le même grandmaster PTP ou le même routeur de bordure ne protègent pas de leur défaillance. Identifiez pour chaque composant ce qui tombe avec lui : alimentation, baie, ToR, spine, transceiver, firmware, configuration poussée par le même outil, opération humaine.

| Domaine de panne | Composants affectés | Contrôle de prévention | Temps de reprise attendu |
|---|---|---|---|
| Cœur/CPU | Thread applicatif, IRQ, polling | Isolation, redondance de serveur, N+1 | Secondes à minutes (bascule) |
| Carte NIC/PCIe | Queue, timestamping, lien | Deux NIC, deux slots, deux pilotes testés | Secondes (failover) |
| Switch/ToR | Tous les liens du rack | Deux ToR, MLAG ou routage redondé, deux alimentations | Millisecondes à secondes |
| Lien/optique | Flux traversant le lien | Deux liens, deux chemins, BFD | Millisecondes à secondes |
| Alimentation/refroidissement | Baie entière | Deux arrivées, onduleur, baie distincte | Minutes à heures |
| Horloge | Timestamps, ordonnancement | Deux grands maîtres, holdover, GNSS | Microsecondes (bascule PTP) |
| Configuration | Tous les serveurs | Versionnement, déploiement progressif, rollback | Minutes |
| Dépendance externe | Session, DNS, authentification | Cache, chemin de secours, suppression du chemin critique | Variable, à borner |

Le **mode de redondance** change le comportement pendant la panne. En actif/passif, le standby doit être chaud (configuration chargée, sessions établies ou rétablies rapidement) et la détection doit être indépendante du composant fautif. En actif/actif, il faut vérifier la symétrie des chemins, le retour par le même équipement (sinon TCP souffre du déséquencement) et la capacité restante après perte d'un membre. En bonding, le mode 802.3ad (LACP) répartit par hash : un flux unique reste sur un seul lien, donc la perte de ce lien coupe le flux même si l'agrégat existe ; le mode actif/passif bascule tout le trafic mais peut nécessiter des timeouts ARP ou des annonces gratuites. En anycast, la convergence BGP peut être plus lente que le temps de détection local et peut déplacer le trafic sans prévenir.

Mesurez toujours trois temps distincts : **détection** (combien de temps avant de savoir que le composant est mort), **convergence** (combien de temps avant que le trafic arrive ailleurs) et **rétablissement applicatif** (combien de temps avant que la session FIX soit de nouveau exploitable et qu'aucun ordre ne soit dupliqué). Le budget de bout en bout doit inclure le pire cas de ces trois temps, pas seulement le temps nominal.

### Multicast de production

Le multicast de marché repose sur un arbre de distribution et sur la capacité de chaque abonné à détecter et récupérer les pertes. Le choix entre ASM (IGMPv2/v3 avec rendez-vous) et SSM (IGMPv3, source spécifiée) détermine la complexité : SSM simplifie l'arbre et la sécurité, ASM ajoute un RP et des états. En production, vérifiez le TTL, les frontières de domaine, le filtrage par source et par groupe, le contrôle de tempête, la prise en charge PIM sur chaque switch, la capacité des tables multicast et le comportement en cas de lien redondant (asserts PIM, IGMP snooping, querier).

La perte multicast est **silencieuse** côté UDP : aucun accusé de réception, aucun retransmission automatique. L'application doit donc gérer un numéro de séquence par canal, détecter les gaps, distinguer une perte d'un déséquencement ou d'un doublon, et déclencher une récupération : snapshot cohérent, canal de replay, ou abandon du flux jusqu'à resynchronisation. Un flux de marché peut tolérer une perte si la décision n'est pas prise sur l'état incomplet ; un flux d'ordres ne le tolère pas. Documentez le SLA de récupération et testez-le en injectant des pertes contrôlées (filtre, tc netem, coupure de lien).

Les pièges de capacité sont fréquents : un switch dont le buffer est partagé peut dropper un flux multicast prioritaire au profit d'une rafale unicast ; la réplication d'un même flux vers de nombreux abonnés multiplie la charge de sortie ; un abonné qui rejoint un groupe en cours de session reçoit le flux à partir du prochain paquet et doit attendre un snapshot. Le **conflation** (ne conserver que le dernier état par instrument) réduit la charge applicative mais introduit une latence de traitement et perd la séquence ; il faut le distinguer d'une perte. Enfin, le chiffrement ou l'authentification au niveau du flux (par exemple MACsec) peut être pertinent sur un réseau partagé, mais ajoute du coût et de la complexité de clés.

### BGP, anycast et chemins de secours

BGP et anycast ne sont pas la réponse par défaut à un besoin de faible latence : ils servent surtout à distribuer un service à plusieurs sites, à absorber un DDoS ou à fournir un plan de secours géographique. Le temps de convergence BGP dépend des timers, de la détection de lien (BFD), de la capacité de calcul des routeurs et du nombre de préfixes ; un basculement BGP peut prendre de quelques centaines de millisecondes à plusieurs dizaines de secondes, et le chemin de secours peut avoir une latence très différente. Pour un flux de trading, préférez une topologie explicite et déterministe, avec des routes statiques ou des politiques locales, et réservez BGP à la bordure ou au plan de secours.

Si anycast est utilisé, vérifiez la **symétrie** et la **persistance** : un même client peut voir sa route changer en cours de session, ce qui casse les sessions TCP longues ou déplace le traitement. Utilisez des mécanismes de drainage (retrait des annonces, réduction du local-pref, BFD) plutôt qu'une coupure brutale, et testez la convergence avec des sessions réelles. Ne placez jamais DNS, authentification, métadonnées ou collecteur de logs sur le chemin critique : ces dépendances ajoutent des sauts, des timeouts et des modes de panne hors du contrôle du réseau de trading.

### Firewall et contrôle hors du chemin

Un firewall stateful qui inspecte chaque paquet sur le chemin critique ajoute de la latence, de la mémoire et un point de panne. La bonne approche consiste à **séparer la politique du chemin des données**. Options, par ordre croissant de couplage : ACL stateless sur le switch (filtrage L3/L4, comptage, aucune session), miroir/SPAN ou tap vers une sonde IDS hors ligne, broker de paquets qui reçoit tout le trafic et le réémet avec filtrage, firewall en mode bypass avec fail-open physique, ou proxy applicatif pour les flux qui exigent une inspection de contenu. Chaque option doit être évaluée sur le temps ajouté, le comportement en panne, la visibilité et la conformité.

| Option | Latence ajoutée | Sécurité | Comportement en panne | Piège |
|---|---|---|---|---|
| ACL switch stateless | Négligeable | Filtrante L3/L4, pas d'inspection | Le switch reste forwardant selon la règle | Pas de journal applicatif riche |
| Tap/SPAN + IDS | Nulle sur le flux | Détection, pas de blocage | La sonde peut tomber sans impact | Miroir peut saturer le switch |
| Broker de paquets | Faible à moyenne | Filtrage centralisé, journalisation | Dépend du mode bypass | Latence de queue si buffer |
| Firewall bypass fail-open | Faible en nominal | Stateful, inspection | Fail-open = perte de contrôle | Risque de dérive de politique |
| Proxy applicatif | Élevée | Contenu, authentification, audit | Point de panne unique | Handshake, mémoire, sessions |

La politique de management (SSH, collecte, déploiement) doit être sur un réseau hors bande ou un VLAN dédié, avec authentification forte, journalisation et accès limité. Le plan de données doit avoir une politique **par défaut refus** sur les flux non nécessaires, mais cette politique doit être appliquée au plus près du matériel et testée pour ne pas bloquer la récupération. Pour un flux FIX, l'authentification et l'intégrité sont souvent assurées par TLS/mTLS ou par un réseau physiquement dédié ; dans les deux cas, le handshake doit être mesuré et les sessions réutilisées.

### Temps, capacité et supervision intégrés

Le temps est un composant d'architecture : deux sources PTP, un grandmaster redondant, une ou plusieurs interfaces PTP, un plan de holdover et une surveillance de l'offset et de la dérive. Séparez les domaines PTP si plusieurs populations ont des besoins différents, et ne mélangez pas des équipements non synchronisés dans une même mesure sans conversion documentée. Le budget de latence doit indiquer la part allouée à chaque étage et la marge restante ; la supervision doit mesurer les mêmes points que ceux du budget, sinon la comparaison est impossible.

La **capacité** se dimensionne avec une marge sur le débit soutenable et sur la charge par cœur : gardez au moins un cœur de réserve pour les IRQ, la supervision et les pics, et vérifiez que la perte d'un serveur ou d'un lien laisse une capacité suffisante pour le mode dégradé. Un système à 90 % d'utilisation nominale n'a pas de marge pour absorber la panne d'un pair. Définissez le mode dégradé : quels flux sont abandonnés, quels ordres sont bloqués, quelles fonctions sont désactivées, et comment le retour à la normale est décidé.

## 7.1 Modèle de conception

Un modèle simple par flux :

1. **Entrée** : NIC dédiée, queue RSS, IRQ sur un cœur dédié, ring dimensionné, timestamp matériel.
2. **Traitement** : cœur isolé, mémoire NUMA locale, zéro copie si possible, parsing borné, pas d'allocation dans le chemin chaud.
3. **Sortie** : socket/queue dédiée, `TCP_NODELAY`, pacing, buffer dimensionné, horodatage, acquittement.
4. **Contrôle** : risk gateway, limites, kill switch, journal d'audit, métriques.
5. **Secours** : deuxième NIC/switch, chemin de secours, basculement testé, rollback documenté.

Les **points de rupture** typiques : un seul switch, une seule NIC, un seul cœur pour toutes les IRQ, un firewall stateful sur le chemin critique, un DNS ou un annuaire sur le chemin, un collecteur de logs synchrone, un disque partagé lent, ou une dépendance de configuration non versionnée.

### Méthode de revue de conception

Une revue de conception efficace vérifie des **propriétés**, pas des goûts. Avant la réunion, l'auteur fournit : le schéma de topologie avec plans de management et de données, la liste des flux avec source/destination/port/protocole/débit/budget, le tableau des composants et de leur redondance, les ADR des choix majeurs, le budget de latence par étage, les modes de défaillance et les procédures de basculement/rollback. Pendant la revue, on parcourt chaque flux de bout en bout et on pose cinq questions : où peut-il être perdu, où peut-il être retardé, où peut-il être altéré, comment le sait-on, et comment revient-on à un état sain ?

La revue doit produire des **constats classés** avec un propriétaire, une échéance et un critère de vérification. Un constat « il faudrait plus de supervision » n'est pas actionnable ; « ajouter un compteur de drops par queue et une alerte à 0 sur les flux de marché, vérifié par injection de perte » l'est. Les critères de sortie typiques : aucun composant unique sur le chemin critique sans mode dégradé documenté, aucun contrôle de sécurité bloquant non compensé, budget de latence inférieur au seuil avec marge, basculement et rollback testés en préproduction, et runbook validé par une personne différente de l'auteur.

### ADR et traçabilité des décisions

Un **ADR** (*Architecture Decision Record*) capture le contexte, la décision, les options écartées, les conséquences et le statut. Elle évite les débats récurrents et permet de savoir pourquoi une contrainte apparemment arbitraire existe. Modèle minimal : titre, date, statut (`proposé`, `accepté`, `remplacé`), contexte et forces en présence, décision, alternatives et raisons du rejet, conséquences positives et négatives, risques et plan de vérification. Les ADR se versionnent avec le code et se lient aux tickets et aux runbooks.

Exemples de décisions qui méritent une ADR : colocation bare metal contre cloud ; kernel contre AF_XDP contre DPDK ; multicast contre unicast ; PTP sur NIC dédiée contre horloge système ; firewall stateful hors chemin avec ACL switch ; deux NIC actif/passif contre bonding ; politique de capture et de rétention. Un ADR n'est pas un document figé : si la décision change, marquez l'ancienne comme `remplacée` et liez la nouvelle. Relisez les ADR lors de chaque revue de conception et lors des post-mortems.

### Matrices de décision

Les matrices ci-dessous ne remplacent pas l'analyse, mais elles rendent les arbitrages explicites et évitent de redécouvrir les mêmes compromis à chaque projet.

| Contrainte dominante | Option à privilégier | Option à éviter | Raison |
|---|---|---|---|
| Latence minimale sur un site | Colocation bare metal, kernel bypass maîtrisé | Cloud public avec overlay | Propagation et jitter |
| Élasticité et coût variable | Cloud pour recherche/backtest | Cloud pour ordres critiques | Jitter et contrôle |
| Nombreux abonnés market data | Multicast SSM avec récupération | Unicast dupliqué | Charge réseau et fanout |
| Contrôle de sécurité fort | ACL switch, tap, broker, mTLS | Firewall stateful sur le chemin | Latence et point de panne |
| Facilité d'exploitation | Kernel standard, outils connus | Bypass sans observabilité | Compétences et diagnostic |
| Budget serré | Une NIC, un switch, surveillance | Redondance partout sans priorisation | Coût et complexité |

| Besoin de redondance | Mode | Vérifications clés |
|---|---|---|
| Continuité simple sans session | Actif/passif, DNS/route | Détection, bascule, retour |
| Sessions TCP/FIX longues | Deux serveurs, deux NIC, deux switches | État des sessions, timeouts, reprise |
| Débit soutenu et symétrie | Actif/actif avec hash maîtrisé | Flux uniques, déséquencement, capacité résiduelle |
| Présence multi-site | Anycast ou GSLB | Convergence, persistance, drainage |
| Horloge critique | Deux grandmasters, holdover | Offset, dérive, bascule |

### Budget de latence par étage

Un budget de latence se construit de haut en bas puis se vérifie de bas en haut. Exemple pour un flux d'ordre de bout en bout avec une enveloppe de 400 µs : propagation et switches 30 µs, NIC et PCIe 20 µs, pile kernel et socket 40 µs, parsing et décision 120 µs, risk check 50 µs, sérialisation et émission 60 µs, marge 80 µs. Chaque étage reçoit une cible et un seuil d'alerte, et chaque point de mesure doit être défini sans ambiguïté. Si la mesure de bout en bout dépasse la somme, cherchez un étage non instrumenté (proxy, switch, attente de verrou, ordonnanceur) ou une différence d'horloge.

Un budget n'est pas une prévision : c'est un **contrat de mesure**. Il faut préciser la charge, la taille des messages, la définition du p99, la fenêtre, le nombre d'échantillons et la précision des horloges. Sans cela, deux équipes peuvent mesurer le même flux et obtenir des chiffres incompatibles sans qu'aucune ne soit fautive. Lors d'un changement (nouveau pilote, nouvelle version, nouveau switch), comparez chaque étage au budget et pas seulement le total.

## 7.2 Atelier : Auditer une conception

**Objectif** : évaluer une description de plateforme et produire des constats priorisés.

```python
from __future__ import annotations


design = {
    "nic_numa": 0,
    "app_numa": 1,
    "critical_cores": [2, 3],
    "irq_on_critical_cores": True,
    "redundant_nics": 1,
    "redundant_switches": 1,
    "ptp_sources": 1,
    "capture_permanent": True,
    "stateful_firewall_on_path": True,
    "buffer_bytes": 8_000_000,
    "rtt_us": 80,
    "bandwidth_gbps": 10,
}
findings: list[str] = []
if design["nic_numa"] != design["app_numa"]:
    findings.append("NUMA: NIC et application sur des noeuds differents")
if design["irq_on_critical_cores"]:
    findings.append("IRQ: interruption sur un coeur applicatif critique")
if design["redundant_nics"] < 2 or design["redundant_switches"] < 2:
    findings.append("Redondance: NIC ou switch unique")
if design["ptp_sources"] < 2:
    findings.append("Temps: source PTP unique")
if design["capture_permanent"]:
    findings.append("Observabilite: capture permanente couteuse")
if design["stateful_firewall_on_path"]:
    findings.append("Securite: firewall stateful sur le chemin critique")
bdp = int(design["bandwidth_gbps"] * 1e9 / 8 * design["rtt_us"] / 1e6)
if design["buffer_bytes"] > bdp * 4:
    findings.append("Buffer: surdimensionne par rapport au BDP")
print(f"constats={len(findings)} bdp_bytes={bdp}")
for finding in findings:
    print(f"- {finding}")
```

**Travail demandé** :

1. Pourquoi l'application et la NIC doivent-elles être sur la même NUMA ? Que mesure-t-on si ce n'est pas le cas ?
2. Proposez une topologie redondée pour une passerelle d'ordres : NIC, switches, PTP, alimentation, sessions.
3. Un firewall stateful est exigé par la sécurité. Quelles options permettent de le sortir du chemin critique tout en gardant le contrôle ?
4. Comment tester un basculement sans perturber la production ? Décrivez le plan et les métriques.
5. Quelles métriques placeriez-vous sur un dashboard de chemin critique, et à quelle fréquence ?

**Résultat attendu** : `constats=7 bdp_bytes=100000`, puis les sept constats : NUMA, IRQ, redondance, PTP, capture, firewall et buffer. Tous ne sont pas également graves ; priorisez selon le budget de latence et le risque.

### Priorisation et plan de remédiation

Classez chaque constat selon deux axes : **impact** (probabilité × gravité sur le flux, la sécurité ou la conformité) et **effort** (changement matériel, logiciel, processus, risque de régression). Les constats à fort impact et faible effort se traitent immédiatement (affinité IRQ, réduction de capture, buffer dimensionné, documentation). Les constats à fort impact et fort effort (redondance NIC/switch, second grandmaster) nécessitent un plan daté et un mode dégradé documenté en attendant. Les constats à faible impact attendent ou sont acceptés explicitement comme risque résiduel avec un propriétaire.

Chaque action doit avoir un test de vérification : « IRQ réparties » se vérifie par `/proc/interrupts` et un test de charge ; « capture maîtrisée » se vérifie par le débit d'écriture et le p99 avec/sans capture ; « redondance testée » se vérifie par une coupure contrôlée et la mesure du temps de bascule et de la perte de session. Un plan sans test de vérification est une intention, pas une remédiation.

### Plan de basculement type

Un basculement contrôlé suit une séquence reproductible : (1) vérifier que le standby est sain (compteurs, horloge, configuration, capacité) ; (2) annoncer et geler les changements ; (3) détecter ou déclencher la bascule selon un seuil documenté ; (4) basculer le trafic et observer les métriques de perte, de latence et de session ; (5) vérifier que les ordres ne sont ni perdus ni dupliqués et que les acquittements arrivent ; (6) décider de poursuivre ou de revenir arrière dans une fenêtre définie ; (7) mettre à jour le runbook et consigner l'événement. Le temps de décision doit être borné : au-delà d'un seuil, on revient à l'état connu plutôt que d'improviser.

Les pièges de convergence à vérifier avant de considérer la redondance comme acquise : le hash de bonding envoie un flux sur un seul lien ; ARP ou ND non mis à jour laisse le trafic partir sur l'ancien chemin ; une session FIX survit au niveau TCP mais reste bloquée faute de réponse applicative ; une route de secours existe mais pointe vers un composant saturé ; le standby n'a pas la même version de configuration ou le même état de session ; le grandmaster PTP de secours n'est pas verrouillé à la bonne phase. Testez aussi le retour à la normale, car une bascule réussie suivie d'un retour raté reste un incident.

### Injections de défaillance et métriques de validation

Avant la production, simulez au moins : coupure d'un lien, coupure d'un switch, arrêt d'une NIC, redémarrage d'un pilote, perte du grandmaster PTP, saturation d'une file, perte de 0,1 % des paquets multicast, et arrêt du collecteur de journaux. Pour chaque scénario, notez le temps de détection, le temps de bascule, la perte de messages, la latence p99 après bascule, l'état des sessions et le temps de retour à la normale. Les injections doivent se faire sur une réplique de production ou en fenêtre de maintenance, avec un plan de rollback et un critère d'arrêt. Une architecture qui ne tolère pas l'arrêt du collecteur de métriques est fragile même si elle est rapide.

### Lecture pas à pas de l'atelier 7 et des arbitrages

| Étape / contrôle | Ce qu'il vérifie | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| Lecture de la topologie | Chemin de bout en bout, nombre de sauts, zones et plan de management | Schéma unique et à jour | Une topologie dessinée à la main oublie les chemins de secours réels |
| Audit NUMA / IRQ | NIC, queues et cœurs chauds sur le même nœud, IRQ réparties | Pas de constat NUMA/IRQ critique | Un contrôle vert ne prouve pas la tenue sous charge |
| Redondance | Liens, switches, NIC, alimentations et PTP dans des domaines distincts | Constats sur les domaines partagés | Deux composants redondants sur le même switch = un seul domaine |
| Horloge | GM, switches PTP, holdover et supervision de dérive | Chemin de temps redondant | Une redondance PTP qui partage le même GM n'en est pas une |
| Capture / observabilité | Points de mesure, coût et accès aux captures | Capture déclenchable sans saturer le critique | Capturer tout en permanence sur le chemin critique |
| Firewall / overlay | Sauts ajoutés, VXLAN, MTU, règles traversant le chemin | Chaque saut justifié par un besoin de sécurité/contrôle | Ajouter un proxy ou un overlay « par principe » sans mesurer |
| Buffer / BDP | Adéquation buffers, RTT et débit | BDP cohérent avec le lien | Surdimensionner le buffer masque la perte et ajoute de la file |
| Priorisation | Classement par budget de latence et risque | `constats=7`, `bdp_bytes=100000`, puis actions ordonnées | Traiter tous les constats au même niveau sans chiffrer l'impact |

L'atelier 7 ne consiste pas à cocher une checklist : chaque constat doit être relié à un scénario de panne (perte de NIC, de switch, de PTP, de capture, d'un flux multicast) et à un temps de détection/rétablissement. Pour VXLAN et BGP, demandez toujours : où se trouve l'encapsulation, quel est le MTU effectif, et combien de temps prend la convergence en cas de panne ? Si la réponse n'est pas dans le dossier, le constat est ouvert.

### Dépannage

- **Basculement qui perd les sessions** : vérifiez le mode de bonding, le hash, les timeouts TCP et l'état des sessions FIX.
- **Multicast qui ne converge pas** : vérifiez IGMP/PIM, le TTL, les ACL et le rendu de l'arbre.
- **Latence qui varie selon le jour** : charge du switch, PTP, voisinage, ou captures permanentes.

## 7.3 Quiz

1. Pourquoi le chemin le plus court n'est-il pas toujours le meilleur ?
2. Quels sont les risques du multicast pour le market data ?
3. Pourquoi un basculement non testé est-il une fausse redondance ?
4. Quels composants doivent être hors du chemin critique ?
5. Comment concilier sécurité et latence pour un firewall ?
6. Quels sont les domaines de panne à considérer au-delà des NIC et des switches ?
7. Quelle différence entre temps de détection, de convergence et de rétablissement applicatif ?
8. Quelles décisions méritent une ADR et comment la reliez-vous au runbook ?
9. Pourquoi anycast peut-il dégrader une session TCP longue ?
10. Comment vérifier qu'un plan de secours cloud ne partage pas les dépendances du chemin primaire ?

> **À retenir**
> Une architecture faible latence est un **chemin court, déterministe et observable**, avec une redondance testée et des contrôles de sécurité placés intelligemment. Chaque saut doit être justifié par un besoin et mesuré.
<!-- DETAIL:FIN -->
