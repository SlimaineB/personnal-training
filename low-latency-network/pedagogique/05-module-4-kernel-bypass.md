# Module 4 — Kernel bypass et frameworks

> [← Module 3](04-module-3-tcp-udp.md) · [Index](README.md) · [Module 5 →](06-module-5-ptp.md)

## 📖 Leçon du jour

Le noyau Linux fait beaucoup pour toi : il route, filtre, gère TCP, protège la mémoire et fournit des outils de diagnostic. Ce service coûte **des interruptions, des copies, des réveils et des changements de contexte**. Le kernel bypass consiste à ne plus passer par ce chef d'orchestre pour les paquets critiques.

**Durée** : 4 h 30 · **TP associé** : TP 4 (capacité poll-mode).

---

## ❓ Le problème de départ : où part le temps entre la NIC et ton code ?

Sur un chemin kernel classique, un paquet traverse :

```text
NIC → DMA → ring → IRQ → softirq → IP → TCP/UDP → socket → réveil → ton code
```

Même optimisé, ce chemin paie :

- l'**interruption** et le réveil du softirq ;
- la construction d'un `sk_buff` et les **copies** ;
- la traversée de la pile IP/TCP/UDP ;
- le dépôt dans le buffer du socket ;
- le **réveil de ton processus** et un changement de contexte ;
- éventuellement l'ordonnanceur, qui peut migrer le thread.

Pour un budget de quelques microsecondes, chacun de ces étages compte.

> **L'analogie du courrier :** le chemin kernel est un service postal complet : boîte, centre de tri, camion, facteur, accusé de réception. Le bypass, c'est un coursier dédié qui prend le colis au quai et te le remet en main propre. Tu gagnes du temps, mais tu dois organiser **toi-même** la sécurité, le suivi, les horaires et les imprévus.

![Chemin classique vs kernel bypass](diagrams/chemin-bypass.svg)

---

## ⚖️ 1. Ce qu'on gagne, ce qu'on perd

| Ce qu'on **gagne** | Ce qu'on **perd** |
|---------------------|-------------------|
| moins d'interruptions | routage IP fourni par le noyau |
| moins de copies mémoire | pile TCP prête à l'emploi |
| moins de changements de contexte | pare-feu et netfilter sur le chemin |
| latence plus prévisible (poll mode) | visibilité `tcpdump`, `ss`, `ip -s` |
| débit par cœur souvent supérieur | isolation automatique entre locataires |
| contrôle total du scheduling | simplicité d'exploitation |

**Le kernel bypass n'est pas « le réseau sans le noyau ».** C'est un **déplacement de responsabilités** vers ton application ou ta bibliothèque.

### Les trois questions à se poser avant de bypasser

1. **Quel budget de latence je dois tenir ?** En nanosecondes ? En microsecondes ? Le kernel ne suffit-il vraiment pas ?
2. **Qui fournit TCP, le routage, la sécurité et l'observabilité après ?**
3. **Que se passe-t-il en cas de panne, de mise à jour ou de faille dans le pilote ?** Existe-t-il un chemin de repli kernel ?

> **Idée clé :** un bypass se justifie par un budget chiffré et une analyse des compromis, jamais par « c'est plus rapide ». Un POC qui gagne 20 µs mais empêche de diagnostiquer une panne ou de patcher un pilote n'est pas un bon investissement.

---

## ⚡ 2. Le poll mode : regarder le tapis au lieu d'attendre la sonnette

Sur un chemin classique, la NIC sonne (IRQ), le noyau traite, puis réveille ton thread. En poll mode :

```text
boucle:
  rx_burst(file, paquets[], B)   ← regarde les descripteurs, sans IRQ
  si vide: continue
  traiter les paquets
  tx_burst(file, sortants[], N)
```

### Ce que ça change

| Aspect | IRQ / NAPI | Poll mode pur |
|--------|------------|---------------|
| Réveil | coût IRQ + ordonnanceur | aucun |
| Latence à vide | dépend du matériel | le thread voit le paquet en ns/µs |
| CPU à vide | quasi nul | **un cœur à 100 %** |
| Débit par cœur | bon, mais limité par les interruptions | très élevé |
| Chaleur / énergie | modérée | élevée en permanence |
| Prévisibilité | jitter d'IRQ/réveil | excellente si le cœur est isolé |

### Le batch : le compromis latence / débit

Un `rx_burst` récupère jusqu'à `B` paquets d'un coup. Plus `B` est grand, plus tu amortis le coût par paquet (fetch des descripteurs, prefetch, écritures groupées)… mais plus le **dernier** paquet du lot attend.

Exemple : `B = 32`, débit de 10 Mpps sur la file. En moyenne, un paquet attend `(B − 1) / (2λ)` ≈ **1,55 µs** avant même d'être traité. À `B = 1`, cette attente disparaît, mais le débit par cœur s'effondre à cause du coût de boucle.

En pratique : **8 à 32** en latence critique, **32 à 64** en débit, ou un batch adaptatif (petit à vide, grand en charge).

### Isoler le cœur de polling

Un cœur de polling doit être **dédié**. Sinon, chaque tick, IRQ ou callbacks RCU ajoute une pause. Les leviers :

- `isolcpus`, `nohz_full`, `rcu_nocbs` : retirent les cœurs du scheduling général et des ticks ;
- affinité IRQ : aucune IRQ ne doit tomber sur le cœur de polling ;
- `performance` governor et C-states profonds désactivés : moins de jitter de fréquence et de réveil ;
- SMT / hyperthreading : le jumeau d'un cœur chargé partage les unités d'exécution ; isole les deux siblings ou désactive SMT.

> **Piège :** le poll mode ne rend pas un mauvais dimensionnement magique. Un cœur qui « tourne à 100 % » peut être à 100 % **à vide** : regarde les paquets traités par seconde et les cycles par paquet, pas seulement l'utilisation CPU.

---

## 🧰 3. Les grandes familles de frameworks

### AF_XDP : le guichet spécial du noyau

AF_XDP expose à ton processus des **rings en mémoire partagée** : RX, TX, FILL (buffers fournis au noyau) et COMPLETION (buffers rendus). Tu enregistres une zone mémoire, l'`UMEM`, découpée en frames de 2 ou 4 Ko, puis un programme XDP redirige les paquets vers ta socket (`XDP_REDIRECT`).

- **Zero-copy** : la NIC écrit directement dans ton UMEM. C'est le mode rapide.
- **Copy** : le noyau copie le paquet du `sk_buff` vers ton UMEM. Plus lent, mais fonctionne souvent sur plus de pilotes.

AF_XDP reste **intégré au noyau** : tu peux laisser un programme XDP renvoyer le trafic de contrôle vers la pile (`XDP_PASS`) pendant que le flux critique va vers ta socket. En revanche, **AF_XDP ne fournit pas TCP** : ton application gère UDP/IP ou son propre protocole.

```text
NIC → XDP program ──XDP_PASS──→ pile kernel (SSH, contrôle)
                  └─XDP_REDIRECT→ socket AF_XDP → ton application (poll)
```

### DPDK : tu deviens le chauffeur

DPDK fournit des **pilotes poll-mode en espace utilisateur** (PMD), un gestionnaire de mémoire (`mempool` de `mbuf`), des files par cœur (lcores) et des API comme `rte_eth_rx_burst`.

- Tout est en espace utilisateur : tu pilotes la NIC via **VFIO** et l'IOMMU.
- Les paquets sont traités par lots, sans IRQ, sans copie vers un `sk_buff`.
- **Tu fournis tout le reste** : parsing, protocole, gestion des buffers, télémétrie, cycle de vie.

C'est l'approche la plus performante, et la plus exigeante. Les pilotes « bifurcated » (ex. mlx5) gardent une partie du contrôle dans le noyau ; leur compatibilité dépend de la version du firmware et du pilote.

### RDMA / RoCE : écrire directement dans la mémoire d'une autre machine

Avec **RDMA** (*Remote Direct Memory Access*), la NIC d'une machine écrit directement dans la mémoire d'une autre. L'application travaille avec des **Queue Pairs** (QP) et des **Completion Queues** (CQ), et enregistre des régions mémoire (`MR`, clé `rkey`).

- Les opérations **one-sided** (`RDMA_WRITE`, `RDMA_READ`) n'utilisent pas le CPU de la cible.
- Latence et CPU très faibles.
- **RoCE** transporte RDMA sur Ethernet : il exige un réseau correctement configuré (PFC, ECN/DCQCN, MTU, isolation des QP). Un mauvais réglage PFC peut geler un lien entier par propagation de pause.
- InfiniBand est plus déterministe mais impose son écosystème.

### Onload : accélérer TCP sans réécrire l'application

Onload (Solarflare / XtremeScale) intercepte l'API socket (`LD_PRELOAD` ou liaison directe) et fait tourner la pile TCP en espace utilisateur sur du matériel compatible. L'application garde ses sockets et une grande partie de son outillage ; on gagne le chemin utilisateur et l'affinité. Dépendances : matériel, licence, versions de noyau, outillage spécifique.

C'est souvent le compromis **le moins invasif** quand l'application est déjà en sockets et que la latence TCP doit baisser.

### io_uring : un guichet plus rapide, pas un bypass

io_uring partage des files de soumission et de complétion entre l'application et le noyau, avec des opérations comme `IORING_OP_SEND/RECV`, `SEND_ZC`, et un mode `SQPOLL`. Il réduit le coût des appels système et des copies… mais **TCP/UDP restent dans le noyau**, avec les mêmes files et la même congestion.

Utile pour un serveur à haut débit de requêtes ou pour préparer des E/S. Rarement le levier décisif pour la latence d'un paquet critique. Un `SQPOLL` mal configuré consomme un cœur et peut ajouter du réveil.

### eBPF / XDP : le videur programmable à l'entrée

Un programme eBPF attaché tôt (pilote, generic, offload) décide du sort d'un paquet : `XDP_PASS`, `XDP_DROP`, `XDP_TX`, `XDP_REDIRECT` (vers un autre port, une `cpumap`, une socket AF_XDP), `XDP_ABORTED`.

- Coût très bas, avant la pile.
- Idéal pour le **filtrage**, les **compteurs**, la **redirection** et la **politique**.
- XDP ne remplace pas une pile TCP complète.
- Modes d'attachement : le mode **native** est le plus rapide ; le mode **generic** copie et arrive plus tard.

### VFIO : donner les clés de la NIC, sous garde

VFIO permet à un processus utilisateur de piloter un périphérique PCIe : groupes, conteneurs, régions DMA mappées par l'IOMMU, interruptions via `eventfd`. C'est la base du contrôle d'une NIC par DPDK ou d'une VM passthrough.

> **Sans IOMMU ou avec des groupes VFIO mal isolés, un accès utilisateur à la NIC peut lire/écrire n'importe quelle mémoire physique.** C'est un accès équivalent à root. À traiter comme tel.

---

## 🧠 4. Mémoire, hugepages, mempool et batch

### Hugepages : moins de page walks

Avec des pages de 4 Ko, 512 entrées de TLB couvrent 2 Mo. Avec des pages de 2 Mo, elles couvrent 1 Go ; avec des pages de 1 Go, 512 Go. Un pool de plusieurs centaines de Mo en 4 Ko provoque des milliers de *page walks*.

```bash
grep -i huge /proc/meminfo
cat /sys/kernel/mm/hugepages/hugepages-2048kB/nr_hugepages
```

Réserve-les **au démarrage** : `default_hugepagesz=1G hugepagesz=1G hugepages=8` ou `vm.nr_hugepages=...` pour les 2 Mo. Réserver après coup fonctionne si la mémoire n'est pas fragmentée ; sinon `HugePages_Free` reste bas et l'allocation échoue.

### Mempool : compter les buffers avant de manquer

Un `mempool` DPDK contient des `mbuf` préalloués. Dimensionne par file :

```text
4 files × 2 048 descripteurs      = 8 192 mbufs (rings)
+ bursts en cours (4 × 4 096)     = 16 384 mbufs
+ buffers applicatifs en vol      = quelques milliers
→ souvent plus de 30 000 mbufs, ~60 Mo à 2 Ko hors en-têtes
```

Un mempool trop petit donne des drops **silencieux** (`rte_eth_stats.rx_nombuf`) alors que le CPU n'est pas saturé.

### NUMA et premier contact

Alloue pools, rings et buffers sur le **nœud de la NIC**, et touche les pages depuis le thread qui les utilisera. Vérifie avec :

```bash
cat /sys/class/net/eth0/device/numa_node
lstopo --of console 2>/dev/null
numactl -H
```

### Alignement et verrouillage

Sépare les structures chaudes par cœur sur des lignes de cache (64 o) pour éviter le *false sharing*. `mlockall` / `MAP_LOCKED` évitent le swap mais butent sur `RLIMIT_MEMLOCK` et les limites des conteneurs.

---

## 🎛️ 5. Flow steering et placement des flux

Le flow steering choisit la file d'un flux : RSS/RETA, règles `ntuple` ou `rte_flow` (match MAC/IP/port/VLAN → action file/drop), `tc flower` offloadé.

Pour un flux critique :

1. Épingle-le sur une **file dédiée** (règle matérielle si le pilote le permet).
2. Associe cette file à un **cœur isolé**.
3. Place buffers et application sur le **même nœud NUMA**.
4. Garde une file « par défaut » ou un chemin kernel pour le contrôle, le management et le repli.
5. Vérifie les limites matérielles : nombre de règles, champs supportés, collisions de priorité.

> **Piège :** modifier la RETA en cours de session déplace des flux en vol et peut casser l'ordre ou la localité. Change-la hors fenêtre critique, ou pas du tout.

---

## 📊 6. Capacité : combien de cœurs, combien de paquets ?

### Formule de base

```text
capacité par cœur ≈ fréquence / cycles par paquet
```

Exemple : cœur à 3,2 GHz, 180 cycles/paquet (profil DPDK) →

```text
3,2e9 / 180 ≈ 17,8 Mpps par cœur
```

Avec 1 200 cycles/paquet (profil kernel) →

```text
3,2e9 / 1200 ≈ 2,67 Mpps par cœur
```

### Attention au « profil »

Les chiffres de cycles par paquet dépendent du matériel, de la taille des paquets, du parsing, des accès mémoire et du batch. Ce sont des ordres de grandeur, pas des garanties. Mesure sur ta plateforme avec ton trafic.

### Line rate et taille des paquets

| Lien | 64 o | 256 o | 1 500 o | IMIX ~420 o |
|------|-----:|------:|--------:|------------:|
| 10 Gbit/s | 14,88 Mpps | 4,53 Mpps | 0,81 Mpps | 2,80 Mpps |
| 25 Gbit/s | 37,20 Mpps | 11,33 Mpps | 2,03 Mpps | 7,01 Mpps |
| 100 Gbit/s | 148,81 Mpps | 45,32 Mpps | 8,13 Mpps | 28,05 Mpps |

Un flux de 14 Mpps en paquets de 1 500 o représente ~170 Gbit/s, pas 10 Gbit/s. Documente toujours la **taille moyenne**, la **distribution** et le **sens**.

### La limite mono-flux

Un flux TCP ou UDP atterrit sur **une seule file RSS**, donc sur un seul lcore. Même si 8 cœurs offrent 8 × 17,8 = 142 Mpps théoriques, un flux unique ne dépassera pas la capacité d'un cœur. Pour aller au-delà :

- plusieurs flux (sessions, instruments, clients) ;
- un hash plus fin si le matériel le permet ;
- un découpage applicatif ;
- ou accepter la limite.

> **C'est l'erreur de dimensionnement la plus fréquente :** regarder la moyenne de la machine (« 9,8 % de 8 cœurs ») alors que le cœur du flux critique est à 79 %.

### Le budget de cœurs

Prévois :

- les cœurs de **polling** ;
- les cœurs **applicatifs** ;
- au moins un cœur pour le **système**, l'observabilité et le management ;
- un ou deux cœurs de **réserve** pour le basculement et les pics.

Ne planifie jamais un système à 100 % de tous les cœurs : tu perds la capacité de diagnostiquer et de basculer.

---

## 🧪 7. TP 4 — Comparer des profils de capacité

### Énoncé

Cible : **12 Mpps**, 8 cœurs à 3,2 GHz. Trois profils :

| Profil | Cycles / paquet | Capacité par cœur | Cœurs pour 12 Mpps | Utilisation |
|--------|----------------:|------------------:|-------------------:|------------:|
| Kernel classique | 1 200 | 2,67 Mpps | 5 | 12 / (5 × 2,67) ≈ 90 % |
| AF_XDP | 350 | 9,14 Mpps | 2 | 66 % |
| DPDK | 180 | 17,78 Mpps | 1 | 67 % |

### Lecture

- En kernel classique, il faut 5 cœurs **théoriques** rien que pour le traitement : il ne reste presque rien pour l'application et le système. En pratique, il faut plus de cœurs ou réduire la cible.
- En AF_XDP, 2 cœurs suffisent pour le traitement, avec une marge pour l'application.
- En DPDK, 1 cœur traite le flux… **si c'est un seul flux**. Attention : si ce flux est un flux unique et que le taux par cœur est proche de la limite, le p99 explose avant la saturation moyenne.

### Questions

1. Pourquoi la capacité réelle est-elle souvent inférieure au calcul théorique ?
2. Quelle marge gardes-tu entre la charge nominale et la capacité ?
3. Pourquoi un flux unique change-t-il complètement le calcul ?
4. Que se passe-t-il si le mempool est sous-dimensionné ?

<details>
<summary>Voir les réponses</summary>

1. Cycles réels supérieurs au profil (cache misses, accès NUMA, PCIe), fréquence qui baisse (turbo, thermique), hyperthreading partagé, latence mémoire, batchs trop petits, et travail de contrôle (IRQ, logs, management).
2. Une règle courante est de viser **60–70 %** de la capacité mesurée pour le nominal, avec test du mode dégradé. La marge absorbe les rafales, la perte de redondance et les pics.
3. Un flux unique ne peut pas être réparti par RSS sur plusieurs cœurs : sa capacité est celle d'un seul lcore, même si la machine a 8 cœurs. Il faut plusieurs flux ou accepter la limite.
4. Les buffers libres manquent : `rx_nombuf` augmente et les paquets sont jetés silencieusement, alors que le CPU n'est pas saturé. C'est un drop « bête » qui ressemble à une panne réseau.

</details>

---

## 🩺 8. Observabilité et sécurité d'un chemin bypass

### Le problème : ton paquet n'existe plus pour les outils kernel

Un paquet traité en espace utilisateur **n'apparaît pas** dans `tcpdump`, `ss` ou `ip -s link`. Si tu ne prévois pas d'observabilité dès la conception, tu pilotes sans tableau de bord.

À prévoir :

- compteurs **par file** et matériels (`ethtool -S`, `rte_eth_xstats`, télémétrie DPDK) ;
- métriques applicatives par cœur : pps, Gbit/s, cycles/paquet, profondeur de file, p50/p99/p999 ;
- **heartbeat** par lcore : un cœur bloqué ne génère plus de paquets, il faut le voir ;
- **capture** par miroir de port (SPAN), tap ou capture matérielle vers un port dédié ;
- profilage `perf` sur les lcores, en tenant compte de son coût ;
- télémétrie de contrôle : versions firmware/pilote, fréquence, température, état des liens, erreurs PCIe/AER.

### Sécurité : ce que le bypass contourne

Un pare-feu kernel ne voit pas les paquets bypass. Si tu ne reproduis pas les ACL dans le matériel ou l'application, **tu as supprimé le contrôle**. Exige :

- IOMMU activé, groupes VFIO isolés ;
- processus non-root avec capacités minimales ;
- firmware signé et à jour ;
- règles de flow versionnées et relues ;
- séparation contrôle / données et chemin d'exception auditable ;
- nettoyage des secrets en mémoire après usage ;
- plan de repli vers le kernel.

### Le plan de repli

Même un bypass réussi a besoin d'un chemin de secours : carte de management, interface kernel dédiée, seconde machine, ou bascule vers la pile standard. Teste ce repli **avant** d'en avoir besoin.

---

## 🧭 9. Matrice de sélection

| Framework | Latence | Débit | TCP fourni ? | Changement appli | Observabilité | Risque |
|-----------|---------|-------|--------------|------------------|---------------|--------|
| AF_XDP | très basse | élevé | non (UDP/IP ou app) | moyen à fort | moyenne | support pilote, fallback copy |
| DPDK | très basse | très élevé | non (à écrire) | très fort | à construire | élevé (PMD, firmware, cœurs) |
| RDMA/RoCE | la plus basse | très élevé | non (verbs) | très fort | moyenne | élevé (PFC/ECN, réseau dédié) |
| Onload | basse | élevé | oui (API socket) | faible | bonne (outils dédiés) | moyen (matériel, licence) |
| io_uring | proche kernel | élevé (requêtes) | oui | moyen | bonne | faible à moyen |
| eBPF/XDP | basse (politique) | très élevé (filtrage) | non | moyen | bonne | moyen (vérificateur, limites) |

**Comment choisir :**

- **Tu veux garder ton application sockets et gagner en TCP** → Onload, ou d'abord un tuning kernel sérieux.
- **Tu veux du débit par cœur et tu contrôles ton protocole** → AF_XDP, puis DPDK si nécessaire.
- **Tu veux filtrer/compter/rediriger sans quitter le kernel** → eBPF/XDP.
- **Tu es sur un cluster dédié et tu veux écrire dans la mémoire distante** → RDMA/RoCE, avec l'équipe réseau qui va avec.
- **Tu veux juste réduire les appels système** → io_uring, sans illusion sur la pile TCP.

---

## 🧾 10. Concevoir un benchmark qui tient

1. **Séparer générateur et cible.** Vérifie la capacité maximale du générateur à vide, sinon c'est lui qui plafonne.
2. **Profil réaliste** : tailles, nombre de flux, rafales, sessions, pertes.
3. **Mesurer trois axes** : débit (pps/Gbit/s), latence (p50/p99/p999 + histogramme) et CPU (cycles/paquet, cœurs, fréquence).
4. **Éviter les artefacts** : TSO/GRO non documentés, turbo, hyperthreading, cache chaud, échantillon trop petit, coordinated omission, warm-up non séparé.
5. **Tester les pannes** : perte de paquet, flux inattendu, mempool plein, ring plein, surcharge d'un lcore, bascule de lien.
6. **Archiver** : version du code, firmware, pilote, noyau, config, graine, résultats. Un résultat non reproductible n'est pas une preuve.

---

## ⚠️ 11. Pièges classiques

- **« DPDK est plus rapide, donc DPDK est mieux. »** Sans budget, sans compétences, sans observabilité ni rollback, c'est une dette technique.
- **« Le polling coûte moins cher. »** Il coûte un cœur **en permanence**, même sans trafic.
- **« AF_XDP est toujours zero-copy. »** Vérifie le mode réellement actif : un fallback silencieux en copy change la latence.
- **« On n'a plus besoin de pare-feu, on est en bypass. »** Tu as surtout supprimé le pare-feu. Reproduis les ACL ailleurs.
- **« On verra les paquets avec tcpdump. »** Non : le chemin bypass ne passe pas par la pile kernel.
- **« IOMMU désactivé pour gagner quelques µs. »** C'est un accès mémoire arbitraire potentiel. Jamais sans analyse de sécurité documentée.
- **« Un flux unique utilisera 8 cœurs. »** Non : une file RSS, un lcore.

---

## 🧠 Quiz de sortie

1. Cite trois coûts du chemin kernel que le bypass supprime, et trois services qu'il fait perdre.
2. Pourquoi le poll mode pur consomme-t-il 100 % d'un cœur même sans trafic ?
3. Quelle est la différence entre AF_XDP et DPDK ?
4. Qu'est-ce que l'UMEM dans AF_XDP ?
5. Pourquoi RDMA/RoCE exige-t-il PFC et ECN ?
6. Pourquoi io_uring n'est-il pas un kernel bypass ?
7. Un cœur à 3,2 GHz traite 200 cycles par paquet. Quelle est sa capacité théorique en Mpps ?
8. Pourquoi un mempool sous-dimensionné est-il dangereux ?

<details>
<summary>Voir les réponses</summary>

1. Gagné : moins d'interruptions, moins de copies, moins de changements de contexte (aussi : moins de traversée de pile). Perdu : routage IP, pile TCP, pare-feu/netfilter, visibilité tcpdump/ss/ip, isolation automatique.
2. Parce qu'il interroge les descripteurs en boucle, sans mécanisme de réveil passif : le cœur exécute des instructions en continu.
3. AF_XDP reste intégré au noyau via une socket et des rings partagés, avec un programme XDP qui redirige ; DPDK fournit des pilotes poll-mode entièrement en espace utilisateur et laisse toute la pile à l'application.
4. C'est la zone mémoire enregistrée par l'application, découpée en frames (souvent 2 ou 4 Ko), dans laquelle la NIC (zero-copy) ou le noyau (copy) écrit les paquets.
5. Parce que RDMA suppose un réseau sans perte et une congestion maîtrisée. PFC évite les drops en émettant des pauses par priorité ; ECN/DCQCN signale la congestion. Mal réglés, ils créent des blocages en cascade.
6. Parce que les opérations réseau (TCP/UDP) restent exécutées par la pile du noyau. io_uring optimise la soumission et la complétion des appels, pas la traversée de la pile.
7. `3,2e9 / 200 = 16 Mpps` théoriques.
8. Parce que les buffers manquent à l'arrivée : `rx_nombuf` augmente et les paquets sont jetés silencieusement, même si le CPU et le réseau ont de la marge.

</details>

---

## ✅ Ce que tu sais faire maintenant

- Expliquer ce qu'un bypass supprime, ce qu'il déplace et ce qu'il coûte.
- Distinguer AF_XDP, DPDK, RDMA/RoCE, Onload, io_uring et eBPF/XDP, et choisir selon le besoin.
- Décrire le poll mode, le batch, les hugepages, le mempool et le placement NUMA.
- Estimer une capacité en pps par cœur et repérer la limite mono-flux.
- Lister les obligations d'observabilité et de sécurité d'un chemin bypass.

> **À retenir :** le kernel bypass est un **choix d'architecture**, pas un réglage. Il échange des services du noyau contre de la latence. Tu ne gagnes que si tu sais quelle latence tu vises, qui fournit TCP, routage, sécurité et observabilité, et comment tu reviens en arrière.

---

[← Module 3](04-module-3-tcp-udp.md) · [Index](README.md) · [Module 5 →](06-module-5-ptp.md)
