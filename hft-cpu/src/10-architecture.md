# Module 10 : Concevoir et exploiter un chemin critique HFT

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Un chemin critique HFT n'est pas une collection de micro-optimisations : c'est une **architecture** où chaque étage a un propriétaire, un budget de latence, un mode de défaillance et une mesure. Le flux entrant doit arriver avec un horodatage fiable, être décodé sans allocation, mettre à jour un carnet cohérent, déclencher une décision bornée, passer un contrôle de risque, puis sortir avec une latence maîtrisée. Les techniques des chapitres précédents (localité, NUMA, isolation, pages géantes, anneaux sans verrou, fréquence stable) ne prennent leur sens qu'intégrées dans cette chaîne et validées de bout en bout.

## 2. L'intuition

> **À retenir** : un chemin critique se conçoit par budget d'étages mesurés et marges de queue ; le hot path est court, sans allocation ni I/O, avec un écrivain par donnée et des files bornées à politique explicite ; chaud et froid sont séparés par des canaux sans verrou ; le kernel bypass et les optimisations se choisissent par la mesure ; et un audit reproductible, une exploitation supervisée et une revalidation après chaque changement font partie de l'architecture.

## 3. La construction mentale

![Méthode de diagnostic en cinq étapes](assets/diagrams/diagnostic-latence-cpu.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **11.1 Du besoin métier au budget tick-to-trade**
- **11.2 Architecture de référence et choix techniques**
- **11.3 Audit serveur, exploitation et validation**
- **11.4 Pièges et synthèse**

## 4. Le mécanisme réel

### 11.1 Du besoin métier au budget tick-to-trade

Une exigence « nous voulons être rapides » n'est pas une spécification. Il faut des cibles mesurables : latence par exemple p50 ≤ 5 µs, p99 ≤ 20 µs, p99.9 ≤ 100 µs pour le **tick-to-trade** (de la réception d'un message de marché à l'envoi de l'ordre), débit en messages par seconde en pointe, taille des rafales, taux de pics, perte de messages tolérée, reprise après incident, réconciliation, contraintes de coût et de colocation. Ces chiffres sont des exemples : la faisabilité dépend du matériel, du réseau, du venue, du protocole et du budget. Ne confondez pas le tick-to-trade avec l'**order-to-ack**, qui inclut l'aller-retour réseau et la file de la bourse et se compte en dizaines ou centaines de microsecondes.

Décomposons la chaîne en étages budgétés : (1) **réseau physique** : fibre, switch, câblage, distance (la lumière parcourt environ 5 µs par kilomètre dans la fibre, et le switch ajoute sa latence) ; (2) **réception NIC** : DMA, classification, horodatage matériel, PCIe, pilote, coalescence ; (3) **décodage** : parsing du protocole binaire (ITCH/OUCH, SBE, FIX binaire), branches, copies, allocations ; (4) **carnet et état** : mise à jour du carnet, indexation, localité, cohérence ; (5) **signal et décision** : calcul, règles, branches, pré-calcul ; (6) **risque pré-trade** : contrôles en ligne minimaux ; (7) **émission**, encodage dans un buffer pré-alloué, envoi, `sendmmsg`/TX ring ou kernel bypass ; (8) **journalisation**, audit et persistance hors hot path.

Le budget se construit de bas en haut avec des mesures, puis on ajoute des marges. Exemple chiffré : réception médiane 400 ns / p99 900 ns ; décodage 350 ns / 1 200 ns ; carnet 500 ns / 1 500 ns ; décision 250 ns / 600 ns ; risque 100 ns / 300 ns ; émission 450 ns / 1 100 ns. La somme des médianes vaut 2 050 ns ; la somme des p99 vaut 5 600 ns. Cette somme des p99 est une borne pessimiste si les queues sont indépendantes et une borne supérieure si elles sont parfaitement corrélées ; la réalité se mesure de bout en bout. Pour une cible p99.9 de 20 µs, il reste environ 14 µs de marge au-dessus de la somme des p99 pour absorber les événements rares (IRQ, défaut de page, rafale). Si le bout en bout montre 35 µs alors que les étages totalisent 5,6 µs, l'écart désigne un événement non comptabilisé : attente dans une file, réveil, migration, I/O ou biais de mesure. Le budget devient alors un outil de diagnostic.

### 11.2 Architecture de référence et choix techniques

Les principes d'une architecture de référence sont stables. **Un thread propriétaire par flux de données** (par instrument, par livre ou par shard), épinglé sur un cœur isolé, avec ses buffers locaux au bon nœud NUMA. **Pipeline par messages** : chaque étage reçoit, traite et transmet par une file bornée dont la politique de saturation est explicite (bloquer, abandonner le plus ancien, rejeter le nouveau, passer en mode sûr). **Séparation chaud/froid** : le hot path ne fait que le strict nécessaire ; persistance, télémétrie, réconciliation, logs, reprises et calculs lourds vivent sur d'autres cœurs, reliés par des anneaux SPSC. **Pré-allocation et pools** : tout est réservé, initialisé et touché au démarrage ; aucun `malloc`, `mmap`, `munmap`, `fork`, exception ou I/O dans le hot path. **Zéro copie** autant que possible, avec des messages qui pointent dans les buffers reçus ou des pools et une propriété claire. **Un écrivain par donnée** : carnets et positions mis à jour par un seul thread, les autres recevant mises à jour ou snapshots. **Contrôle simple** : branches prévisibles, pas de chaîne de conditions complexes, tables de dispatch si elles sont mesurées. **Dégradation contrôlée** : file pleine, donnée manquante, échec de risque : on sait quoi faire sans bloquer le pipeline. **Reprise et cohérence** : journal d'entrée/sortie, numéros de séquence, snapshots, réconciliation ; la latence ne doit pas sacrifier la correction. **Observabilité hors chemin** : compteurs par cœur agrégés, traces échantillonnées, jamais de log synchrone dans le hot path.

Chaque principe a un coût. Un étage de pipeline ajoute une file, une copie ou un déplacement, et une attente ; si le consommateur poll, cela coûte quelques dizaines à quelques centaines de nanosecondes par étage ; s'il dort et est réveillé, cela monte en microsecondes et devient variable. Gardez donc peu d'étages sur le chemin critique. Augmenter la taille d'une file repousse la saturation mais augmente la latence de queue et l'empreinte cache : préférez une file courte avec une politique de rejet ou de dégradation explicite. La séparation chaud/froid pose la question de l'audit : si l'anneau de log est plein, attendre réintroduit la dépendance à l'I/O ; abandonner accepte une perte d'audit qu'il faut documenter. De même, la réconciliation des positions et la reprise après incident ne sont pas des détails hors performance : un système qui perd un message ou applique deux fois un ordre pour gagner quelques microsecondes crée un risque financier bien supérieur à un pic de latence.

Le **kernel bypass** (DPDK, AF_XDP zéro-copie, Onload/ef_vi, RDMA/RoCE, modes de polling des pilotes) réduit interruptions et copies, mais ajoute des contraintes matérielles (NIC compatible, IOMMU, huge pages, cœurs épinglés), de la complexité et des compétences d'exploitation. Une pile noyau bien réglée (IRQ steering, `SO_BUSY_POLL`, `io_uring`, buffers adaptés) suffit souvent ; le choix se fait par la mesure et la maîtrise opérationnelle, pas par la mode. Une NIC programmable ou un FPGA peut réduire encore, au prix d'un autre cycle de développement et de validation. Enfin, **colocation et temps** : la distance au matching engine et le switch comptent souvent plus que des micro-optimisations logicielles ; synchronisez les horloges (PTP, GPS, PPS), documentez la précision et sachez à quel point du chemin le timestamp est pris.

### 11.3 Audit serveur, exploitation et validation

Le **TP 6** demande un audit reproductible d'un serveur de test et un budget tick-to-trade mesuré. L'audit couvre cinq volets : inventaire matériel et firmware (CPU, cœurs, SMT, sockets, NUMA, PCIe de la NIC, BIOS, microcode, mitigations, `cmdline`) ; configuration système (governor, turbo, C-states, THP, `numa_balancing`, swap, HugePages, IRQ, SMT) avec écarts par rapport à la cible ; isolation et bruit (`/proc/interrupts`, `/proc/softirqs`, `cyclictest`, kthreads par cœur) ; mesure du pipeline par étage et de bout en bout sur trente minutes avec charges calme, nominale et rafale, en corrigeant la coordinated omission ; et rapport de deux à quatre pages avec résumé, topologie, tableau cible/réel, budget, analyse des queues, recommandations priorisées et limites. Le rapport doit être reproductible par un tiers avec les commandes fournies, conserver les données brutes ou les histogrammes, et ne jamais affirmer une optimisation sans mesure.

L'**exploitation** prolonge la conception : déploiement versionné des réglages (BIOS, noyau, `cmdline`, profils `tuned`, affinités, IRQ), supervision hors hot path, alertes sur la queue et les pertes, tests de charge avant mise en production, injection de pannes et procédure de rollback. Un incident de latence se traite avec le runbook : vérifier d'abord la charge et la fréquence, puis les IRQ et kthreads sur le cœur critique, les migrations et context switches, les pertes réseau et les files, les défauts de page et shootdowns, les logs noyau et la télémétrie, avant de modifier la configuration. Chaque changement de BIOS, de microcode, de noyau ou de bibliothèque exige de relire la baseline : les performances ne sont pas une propriété acquise.

### 11.4 Pièges et synthèse

Les pièges de bout en bout : optimiser un étage déjà rapide alors que la file se forme ailleurs ; empiler des réglages sans hypothèse ni mesure ; augmenter les files pour masquer un producteur trop lent ; logger ou allouer dans le hot path « juste pour déboguer » et laisser le code en production ; mesurer le p50 et découvrir un p99.9 catastrophique ; confondre tick-to-trade et order-to-ack ; oublier la coordinated omission ; désactiver une mitigation ou le turbo sans documenter le risque et sans re-mesurer ; croire qu'une architecture rapide est exploitable sans observabilité ni reprise ; ou négliger la réconciliation des positions. Un système HFT réussi est celui dont on peut expliquer chaque microseconde par un mécanisme, mesurer chaque étage, borner la queue, et revenir à un état sûr quand quelque chose dévie.

## 5. L'application

**Objectifs du chapitre**

- Traduire une exigence de latence en budget temps par étage (tick-to-trade) et en choix d'architecture.
- Concevoir un pipeline déterministe : ingestion, décodage, carnet, décision, risque, émission, journalisation.
- Réaliser un audit serveur complet et un budget tick-to-trade mesuré sur une machine de test.
- Organiser le déploiement, l'exploitation et la supervision sans polluer le hot path.
- Préparer la suite : TP 6 (audit + budget), examen final.

**Mise en pratique guidée**

- **10.3 TP 6 : Audit serveur et budget tick-to-trade** — produire un rapport d'audit reproductible d'un serveur de test et un budget de latence tick-to-trade mesuré, avec les commandes et les résultats.
  - Étapes : Script d'audit et budget prêts à copier

## 6. La vérification

1. Pourquoi un budget de latence doit-il être mesuré étage par étage plutôt que global ?
2. Quels éléments du hot path doivent être absolument pré-alloués ou pré-touchés, et pourquoi ?
3. Pourquoi la journalisation synchrone dans le thread critique est-elle une mauvaise idée ?
4. Quels compromis implique le kernel bypass, et comment décider s'il est pertinent ?
5. Pourquoi la colocation et le choix du switch peuvent-ils dominer les optimisations logicielles ?
6. Que doit contenir un rapport d'audit pour être reproductible ?

<details>
<summary>Réponses</summary>

1. Parce qu'un budget global ne dit pas où agir :
    - La décomposition identifie l'étage dominant, les pics et les leviers, et permet de valider chaque hypothèse par la mesure.

2. Buffers, files, structures de carnet, pools, pages de sortie, journaux :
    - Pour éviter les défauts de page, allocations, `mmap`/`munmap`, TLB shootdowns, compaction et contention au moment critique.

3. Parce que l'I/O, les verrous, les copies et les syscalls introduisent des latences imprévisibles et bloquent le thread critique :
    - La journalisation doit être asynchrone, bufferisée, hors hot path, avec récupération et durabilité gérées séparément.

4. Il réduit les interruptions, copies et couches noyau, mais impose du matériel/pilotes compatibles, plus de complexité, des contraintes d'isolation (huge pages, IOMMU, CPU pinnés) et des compétences d'exploitation
    - Il se justifie par un gain mesuré et une maîtrise opérationnelle.

5. Parce que la latence de propagation et de commutation est un plancher physique que le logiciel ne peut pas réduire :
    - Être plus proche du venue et sur un switch à faible latence peut dominer des gains de quelques microsecondes dans le code.

6. L'inventaire matériel/firmware, la configuration système, la topologie, les commandes exécutées, la charge et la durée, les résultats détaillés (distributions, compteurs), les limites et les recommandations, le tout daté et versionné.


> **À retenir**
> - **Un budget mesuré, pas une intuition** : chaque étage, chaque pic, chaque marge.
> - **Hot path minimal et pré-alloué** ; tout le reste (logs, supervision, persistance) sur des chemins et des cœurs dédiés.
> - **La correction et la reprise** font partie du système ; la latence ne justifie pas de perdre des messages ou de fausser les positions.
> - **Le réseau et la colocation** fixent souvent le plancher ; optimisez le logiciel en connaissance de cause.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Traduire une exigence de latence en budget temps par étage (tick-to-trade) et en choix d'architecture.
> - Concevoir un pipeline déterministe : ingestion, décodage, carnet, décision, risque, émission, journalisation.
> - Réaliser un audit serveur complet et un budget tick-to-trade mesuré sur une machine de test.
> - Organiser le déploiement, l'exploitation et la supervision sans polluer le hot path.
> - Préparer la suite : TP 6 (audit + budget), examen final.

**Durée** : 5 h · **Prérequis** : Modules 1-9 · **TP associé** : TP 6.

## 10.0 Comprendre les concepts

Un chemin critique HFT n'est pas une collection de micro-optimisations : c'est une **architecture** dont chaque étage a une propriété claire. Le flux entrant doit arriver avec un horodatage fiable, être décodé sans allocation, mettre à jour un carnet cohérent, déclencher une décision bornée, passer un contrôle de risque, puis sortir avec une latence maîtrisée. À chaque frontière, il faut savoir qui possède la donnée, quel est le budget de latence, quel est le mode de défaillance et comment le mesurer.

Le **kernel bypass**, les NIC intelligentes, le polling, le matériel dédié et les horloges matérielles (PTP) réduisent des coûts réels, mais ils augmentent la complexité, diminuent la portée des outils standard et créent de nouveaux risques : perte de paquets dans un ring, désynchronisation d'horloges, panne d'un cœur isolé, comportement inattendu d'un firmware. Un système rapide mais difficile à observer ou à faire basculer n'est pas un bon système de production. La **validation** (tests de charge, injection de pannes, rollback, comparaison avec la baseline) fait partie de l'architecture au même titre que le choix du parseur.

Enfin, sécurité et latence s'arbitrent explicitement. Désactiver une mitigation, le SMT ou un C-state peut gagner des microsecondes mais change le profil de risque et de stabilité ; il faut le documenter et le compenser. Le module invite à raisonner en **budget de bout en bout**, avec des hypothèses mesurées, des marges de queue et des preuves reproductibles, plutôt qu'à empiler des réglages trouvés en ligne.

## 10.1 Du besoin métier au budget

Une exigence « nous voulons être rapides » n'est pas une spécification. Un système HFT se conçoit à partir de contraintes mesurables :

- **Latence cible** : par exemple p50 ≤ 5 µs, p99 ≤ 20 µs, p99.9 ≤ 100 µs pour le tick-to-trade, selon le marché et la stratégie. Ces chiffres sont des exemples, pas des promesses : la faisabilité dépend du matériel, du réseau, du venue, du protocole et du budget.
- **Débit** : messages de marché par seconde en pointe (Mpps), ordres par seconde, taille des rafales.
- **Déterminisme** : taux de pics, latence maximale, comportement en cas de rafale ou de panne.
- **Fiabilité** : perte de messages tolérée ? reprise après crash ? réconciliation ? limites de risque ?
- **Coût** : cœurs, sockets, NIC, colocation, énergie, maintenance.

**Décomposer tick-to-trade** :

| Étage | Ce qui se passe | Sources de latence | Leviers |
|---|---|---|---|
| 1. Réseau physique | Fibre, switch, câblage, distance | Propagation (~5 µs/km dans la fibre), commutation | Colocation, câblage, switches à faible latence |
| 2. Réception NIC | DMA, classification, timestamp matériel | PCIe, pilote, buffers, coalescence | Kernel bypass, timestamps HW, polling, RSS/flow steering |
| 3. Décodage | Parsing du protocole (ITCH/OUCH, SBE, FIX binaire) | Branches, copies, allocations, cache | Parseur zéro-copie, messages mappés, décodage paresseux, pré-allocation |
| 4. Carnet / état | Mise à jour du carnet, indexation | Localité, taille des structures, cohérence | Structures compactes, pool, sharding, un écrivain par livre |
| 5. Signal / décision | Calcul du signal, règles, risque pré-trade | Calculs, branches, verrous, appels | Pré-calcul, branches prévisibles, pas d'allocation, vérification de risque en ligne minimale |
| 6. Émission | Encodage de l'ordre, envoi | Sérialisation, syscalls, confirmations | Encodage dans un buffer pré-alloué, `sendmmsg`/TX ring, contournement du noyau |
| 7. Confirmation | Ack, exécution | Aller-retour réseau | Mesure séparée ; ne pas confondre avec tick-to-trade |
| 8. Journalisation | Audit, persistance | I/O, copies, verrous | Hors hot path, buffer asynchrone, cœur dédié |

Le budget se construit **de bas en haut** : mesurez chaque étage sur votre plateforme, puis allouez des marges. Un budget théorique qui ne laisse aucune place aux rafales et aux IRQ est un budget faux. La latence de propagation réseau et les switches imposent souvent un plancher que le logiciel ne peut pas réduire ; l'objectif est de ne pas ajouter un ordre de grandeur au-dessus.

Construisons un budget chiffré avec marges pour voir comment raisonner. Prenons un étage de réception dont la médiane mesurée est de 400 ns et le p99 de 900 ns, un décodage médian de 350 ns et p99 de 1 200 ns, une mise à jour de carnet médiane de 500 ns et p99 de 1 500 ns, une décision médiane de 250 ns et p99 de 600 ns, un risque médian de 100 ns et p99 de 300 ns, une émission médiane de 450 ns et p99 de 1 100 ns. La somme des médianes vaut 2 050 ns ; la somme des p99 vaut 5 600 ns. La somme des p99 est une borne supérieure pessimiste si les queues étaient parfaitement corrélées, et une borne très conservatrice si elles étaient indépendantes ; la réalité se situe entre les deux, et il faut la mesurer de bout en bout. Pour fixer un objectif p99.9 de 20 µs, il reste environ 14 µs de marge au-dessus de la somme des p99, ce qui absorbe quelques événements rares (IRQ, défaut de page, rafale) sans dépasser la cible. Si la mesure de bout en bout montre un p99.9 de 35 µs alors que les étages totalisent 5,6 µs, le problème n'est pas dans le calcul mais dans un événement non comptabilisé par les étages : attente dans une file, réveil, migration, I/O, ou biais de mesure. Le budget devient alors un outil de diagnostic : l'écart entre la somme des étages et le bout en bout indique précisément où chercher. Attention aussi à la différence entre *tick-to-trade* (de l'arrivée d'un événement de marché à l'envoi de l'ordre) et *order-to-ack* (de l'envoi à la confirmation boursière) : le second inclut l'aller-retour réseau et la file du venue, typiquement des dizaines à des centaines de microsecondes, et ne doit pas être mélangé avec le budget logiciel.

**Exemple de budget (illustratif, à remplacer par vos mesures)** : sur un chemin colocalisé avec kernel bypass, on peut viser quelques microsecondes pour la réception et le décodage, quelques microsecondes pour la décision, et quelques microsecondes pour l'émission, soit un tick-to-trade logiciel de l'ordre de 10-30 µs p99 avec des matériels et des implémentations maîtrisés. Sans kernel bypass, les syscalls, le noyau, les IRQ et les copies ajoutent souvent des dizaines à des centaines de microsecondes. Ces ordres de grandeur servent à discuter, pas à garantir.

## 10.2 Architecture de référence

**Principes** :

1. **Un thread propriétaire par flux de données** (par instrument, par livre ou par shard), épinglé sur un cœur isolé, avec ses buffers locaux NUMA.
2. **Pipeline par messages** : chaque étage reçoit des messages d'une file, les traite, transmet ; les files sont bornées et la politique de saturation est explicite (bloquer, abandonner, alerter).
3. **Chemins chaud et froid séparés** : le hot path ne fait que le strict nécessaire ; la persistance, la télémétrie, la réconciliation, les logs, les reprises et les calculs lourds sont hors du thread critique.
4. **Pré-allocation et pools** : tout est réservé, initialisé et touché au démarrage ; pas de `malloc`, `mmap`, `munmap`, `fork`, exceptions ou I/O dans le hot path.
5. **Zéro copie autant que possible** : les messages décodés pointent dans les buffers reçus ou dans des pools ; les copies sont mesurées et justifiées.
6. **Un écrivain par donnée** : les carnets et les positions sont mis à jour par un thread ; les autres reçoivent des mises à jour ou des snapshots.
7. **Simplicité du contrôle** : branches prévisibles, pas de chaînes de conditions complexes ni de virtualisation excessive sur le hot path ; les tables de dispatch et les fonctions en ligne peuvent aider, à condition de mesurer.
8. **Dégradation contrôlée** : si la file est pleine, si une donnée manque ou si un check de risque échoue, on sait quoi faire (rejeter l'ordre, passer en mode sûr, alerter) sans bloquer le pipeline.
9. **Reprise et cohérence** : journal d'entrée/sortie, numéros de séquence, snapshots, réconciliation des positions et des ordres ouverts ; la latence ne doit pas sacrifier la correction.
10. **Observabilité hors chemin** : métriques agrégées en mémoire (compteurs par cœur), exportées par un thread dédié ; traces échantillonnées, jamais de log synchrone dans le hot path.

Ces principes ont un coût et un ordre de grandeur qu'il faut comprendre. Un pipeline par messages ajoute de la latence à chaque étage : un événement traverse une file, est copié ou déplacé, puis est traité par l'étage suivant. Si le consommateur poll sa file, la latence ajoutée est de l'ordre de quelques dizaines à quelques centaines de nanosecondes par étage ; s'il dort et est réveillé, elle monte en microsecondes et devient variable. Le nombre d'étages doit donc rester petit sur le chemin critique, et chaque file doit avoir une taille et une politique de saturation explicites. Une file bornée qui se remplit doit déclencher une décision métier : bloquer le producteur (et propager la contre-pression), abandonner le message le plus ancien, rejeter le nouveau, ou passer en mode dégradé. Choisir « augmenter la file » repousse le problème et augmente la latence de queue : plus la file est longue, plus un message peut attendre avant d'être traité, et la mémoire/le cache consommés augmentent.

La séparation chaud/froid est une propriété de conception avant d'être une optimisation. Le thread critique ne doit pas partager son cache avec des logs ou des structures de supervision ; il ne doit pas allouer ni bloquer ; toute opération dont la durée n'est pas bornée doit être déportée. Une architecture où le thread critique écrit ses événements dans un anneau SPSC et un thread dédié les journalise est plus déterministe qu'un log synchrone, mais elle introduit une responsabilité : que se passe-t-il si l'anneau de log est plein ? Si la réponse est « on attend », le hot path dépend à nouveau de l'I/O ; si la réponse est « on abandonne », il faut accepter une perte d'audit et la documenter. De même, la reprise après incident et la réconciliation des positions ne sont pas des détails hors performance : un système qui perd un message ou applique deux fois un ordre pour gagner quelques microsecondes crée un risque financier bien plus grand qu'un pic de latence. La conception doit donc expliciter, pour chaque file et chaque état partagé, le propriétaire, la politique de saturation, le mécanisme de reprise et la façon dont la correction est vérifiée. C'est cet ensemble, et pas seulement le nombre de nanosecondes par étage, qui fait un système HFT exploitable.

**Kernel bypass ou pile noyau ?** Les technologies comme DPDK, AF_XDP (zéro-copie avec `XDP_TX`/`XDP_REDIRECT`), Solarflare/Onload, ef_vi, RDMA (RoCE) ou les modes de polling des pilotes permettent de réduire les interruptions et les copies. Elles ajoutent de la complexité, des contraintes matérielles (NIC compatible, IOMMU, huge pages, CPU pinnés) et des compétences d'exploitation. Pour beaucoup de cas, une pile noyau bien réglée (polling, IRQ steering, `io_uring`, `SO_BUSY_POLL`, buffer tuning) suffit ; le choix se fait par la mesure et la maîtrise opérationnelle, pas par la mode. Une architecture à base de FPGA ou de NIC programmable peut réduire encore, au prix d'un tout autre cycle de développement et de validation.

**Colocation et temps** : la distance au matching engine, le choix du fournisseur et du switch comptent souvent plus que des micro-optimisations logicielles. Synchronisez les horloges (PTP, GPS, PPS) et documentez la précision ; les timestamps matériels de la NIC et du switch aident à mesurer chaque segment. Attention aux dérives de fréquence et aux sauts d'horloge dans les mesures.

## 10.3 TP 6 : Audit serveur et budget tick-to-trade

**Objectif** : produire un rapport d'audit reproductible d'un serveur de test et un budget de latence tick-to-trade mesuré, avec les commandes et les résultats.

**Étape 1 : Inventaire matériel et firmware**.

```bash
lscpu
lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE
numactl -H
lspci -vvv | grep -E 'Ethernet|Network|InfiniBand' -A3
ethtool -i <if>
ethtool -k <if> | head
dmidecode -t bios -t system   # droits root
cat /proc/cmdline
uname -a
grep -i microcode /proc/cpuinfo | head -1
cat /sys/devices/system/cpu/vulnerabilities/*
```

Consignez : CPU (modèle, cœurs, SMT), sockets, nœuds NUMA, topologie NIC (PCIe attaché à quel socket/CCD), version BIOS/microcode, modèle NIC et pilote, options de boot, mitigations.

**Étape 2 : Configuration système**.

```bash
tuned-adm active 2>/dev/null || true
cpupower frequency-info | head -30
cat /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor | sort | uniq -c
cat /sys/devices/system/cpu/intel_pstate/no_turbo 2>/dev/null
cat /sys/kernel/mm/transparent_hugepage/enabled
cat /sys/kernel/mm/transparent_hugepage/defrag
cat /proc/sys/kernel/numa_balancing
cat /proc/sys/vm/swappiness
cat /proc/meminfo | grep -E 'Huge|MemTotal|MemAvailable'
systemctl status irqbalance --no-pager 2>/dev/null | head
ps -eo pid,psr,cls,rtprio,comm --sort=-rtprio | head -20
```

Consignez les écarts par rapport à la politique cible (gouverneur, turbo, C-states, THP, NUMA balancing, swap, HugePages, IRQ, SMT).

**Étape 3 : Isolation et bruit**.

```bash
cat /sys/devices/system/cpu/isolated
cat /sys/devices/system/cpu/nohz_full
cat /proc/interrupts | head -20
cat /proc/softirqs | head -20
sudo cyclictest -t 1 -p 80 -a <cpu_isolé> -i 1000 -m -n -D 60
```

Consignez les IRQ/softirqs sur le cœur critique, la distribution de `cyclictest` (min/avg/max, nombre de pics), la présence de kthreads sur le cœur (`ps -eo psr,cls,comm | awk '$1==<cpu>'`).

**Étape 4 : Mesure du pipeline**. Utilisez une application de test ou votre service en mode simulation, instrumenté aux étapes clés (arrivée, décodage, décision, émission) avec des horodatages TSC ou `CLOCK_MONOTONIC_RAW`. Mesurez sur au moins 30 minutes, avec des charges calme, nominale et en rafale. Calculez p50, p99, p99.9, p99.99 et max par étage et de bout en bout. Vérifiez la coordinated omission.

```bash
perf stat -e cycles,instructions,branches,branch-misses,\
cache-misses,LLC-load-misses,dTLB-load-misses,context-switches,cpu-migrations \
taskset -c <cpu> ./pipeline_sim --duration 1800 --load nominal
```

**Étape 5 : Rapport**. Rédigez un document d'environ 2 à 4 pages avec :

- résumé exécutif : configuration, points forts, risques, écarts ;
- topologie et chemins (cœur ↔ NIC ↔ nœud mémoire ↔ consommateur) ;
- tableau de configuration (cible vs réel) ;
- budget de latence par étage avec valeurs mesurées et écarts/pics ;
- analyse des queues : causes identifiées, hypothèses restantes ;
- recommandations priorisées (impact vs effort), avec commandes de vérification ;
- limites : ce qui n'a pas été mesuré (VM, autre trafic, charge réelle, etc.).

**Critères de réussite** : le rapport est reproductible par un tiers avec les commandes fournies ; le budget est cohérent avec les mesures ; les risques (IRQ, throttling, NUMA, SMT, THP, dépendances) sont identifiés ; aucune optimisation n'est affirmée sans mesure.

Pourquoi insister sur la reproductibilité du rapport ? Parce qu'un audit HFT est souvent relu des mois plus tard, après un changement de firmware, de noyau ou de charge, et que la question sera « pourquoi cette machine était-elle plus lente en mars qu'en janvier ? ». Un rapport qui ne contient que « p99 = 12 µs » ne permet pas de répondre ; un rapport qui contient la version du BIOS, le microcode, `/proc/cmdline`, le governor, la topologie NUMA, les versions de compilateur et de bibliothèques, la charge exacte et les commandes de mesure le permet. Il faut aussi conserver les données brutes ou au moins les histogrammes, pas seulement les valeurs agrégées : si la définition de la métrique change ou si un percentile doit être recalculé, les brutes restent exploitables. Un piège fréquent est de mesurer une machine « propre » sans charge de fond, puis de déployer sur une machine qui exécute un agent de supervision, des sauvegardes ou un collecteur de métriques sur les mêmes cœurs ; le budget mesuré n'est alors pas celui de la production. Un autre est de conclure sur un seul run : un p99.9 sur trente minutes peut être dominé par un ou deux événements, et un second run peut donner un chiffre très différent. Le rapport doit donc indiquer la durée, le nombre d'événements, le nombre de runs et l'écart observé, et signaler explicitement toute mesure non répétable. Enfin, les recommandations doivent être priorisées par impact mesuré et coût opérationnel : une modification qui améliore le p50 de 2 % mais ajoute un service à maintenir est souvent moins prioritaire qu'une correction qui supprime des pics de 5 ms dus à une IRQ mal routée.

### Script d'audit et budget prêts à copier

Ce script collecte un inventaire reproductible d'un serveur de test. Passez l'interface réseau critique en argument (par exemple `eth0`) ; tout est écrit dans un fichier horodaté.

```bash
cat > /tmp/audit-hft.sh <<'EOF'
#!/usr/bin/env bash
set -u
IFACE="${1:-}"
OUT="${2:-/tmp/audit-hft-$(date +%F-%H%M%S).txt}"
{
  echo "== Date =="; date -Is
  echo "== Noyau =="; uname -a
  echo "== CPU =="; lscpu; lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE
  echo "== NUMA =="; numactl -H; numastat -m 2>/dev/null || true
  echo "== Mémoire =="; grep -E 'MemTotal|MemAvailable|Huge|AnonHuge' /proc/meminfo
  echo "== Boot =="; cat /proc/cmdline
  echo "== Microcode =="; grep -m1 microcode /proc/cpuinfo
  echo "== Vulnérabilités =="; cat /sys/devices/system/cpu/vulnerabilities/* 2>/dev/null || true
  echo "== Fréquence =="; cat /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor 2>/dev/null | sort | uniq -c
  grep -E 'MHz' /proc/cpuinfo | sort -u | head
  echo "== THP =="; cat /sys/kernel/mm/transparent_hugepage/enabled 2>/dev/null || true
  cat /sys/kernel/mm/transparent_hugepage/defrag 2>/dev/null || true
  echo "== Isolation =="; cat /sys/devices/system/cpu/isolated 2>/dev/null || true
  cat /sys/devices/system/cpu/nohz_full 2>/dev/null || true
  echo "== PCI réseau =="; lspci -nn | grep -Ei 'ethernet|network|infiniband' || true
  if [ -n "$IFACE" ]; then
    echo "== Interface $IFACE =="
    ethtool -i "$IFACE" 2>/dev/null || true
    ethtool -k "$IFACE" 2>/dev/null | head -40 || true
    ethtool -l "$IFACE" 2>/dev/null || true
    ethtool -x "$IFACE" 2>/dev/null || true
  fi
  echo "== IRQ =="; grep -Ei 'eth|mlx|nvme|nmi|timer' /proc/interrupts | head -40
  echo "== Processus RT =="; ps -eo pid,psr,cls,rtprio,comm --sort=-rtprio | head -20
} >"$OUT"
echo "Rapport écrit dans $OUT"
EOF
chmod +x /tmp/audit-hft.sh
/tmp/audit-hft.sh eth0
```

Le budget tick-to-trade se calcule ensuite à partir des mesures p99/p99.9 de chaque étage. Ce script Python applique une marge et affiche le budget restant :

```python
#!/usr/bin/env python3
etages = {
    "nic_rx": 3.0,
    "decode": 2.0,
    "strategie": 8.0,
    "emission": 2.0,
    "nic_tx": 2.0,
}
budget_us = 50.0
marge_pct = 0.20

somme = sum(etages.values())
marge = somme * marge_pct
total = somme + marge
for nom, valeur in etages.items():
    print(f"{nom:12s} {valeur:6.1f} us  ({valeur / budget_us:.1%})")
print(f"sous-total mesuré : {somme:.1f} us")
print(f"marge             : {marge:.1f} us ({marge_pct:.0%})")
print(f"total avec marge  : {total:.1f} us")
print(f"budget            : {budget_us:.1f} us")
print(f"disponible        : {budget_us - total:.1f} us")
if total > budget_us:
    print("ALERTE : le budget est dépassé, réduire ou déporter un étage")
```

Remplacez les valeurs par vos mesures p99.9 (et gardez les brutes pour recalculer). Si le total dépasse le budget, la marge et les étages d'architecture doivent être revus avant d'optimiser le code.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| `dmidecode`/`ethtool` refusent | Droits insuffisants | Utiliser `sudo` sur machine de test ; ne pas élargir les droits en production |
| Budget incohérent avec mesures | Horodatages biaisés, étages mal définis, charge irréaliste | Revoir la définition des points de mesure, synchroniser les horloges, randomiser |
| Pics non expliqués | IRQ, throttling, hyperviseur, autre service | Corréler avec ftrace/turbostat/monitoring, isoler davantage |
| Impossible d'isoler (VM) | Hyperviseur, co-tenants | Documenter la limite, utiliser une machine physique pour les mesures de référence |
| Résultats non reproductibles | Fréquence, cache, charge de fond, ordre des tests | Fixer la fréquence, A/B/B/A, plusieurs runs, documenter l'environnement |

## 10.4 Exploitation et suite

**Déploiement** : versions reproductibles (binaire, bibliothèques, configuration, modèle de CPU, noyau, firmware), déploiement automatisé et testé, rollback, vérification post-démarrage (affinité, mlock, NUMA, THP, IRQ, horloge). Un serveur HFT redémarre rarement mais doit redémarrer proprement : scripts d'initialisation, pré-touch, warm-up, vérification des connexions et des séquences.

Une vérification post-démarrage mérite d'être scriptée et exécutée à chaque boot, car les réglages peuvent être perdus ou modifiés par une mise à jour. Le script doit vérifier, avant d'autoriser la connexion au marché, que les cœurs critiques sont bien isolés et que les threads y sont épinglés, que les pages critiques sont résidentes et verrouillées, que les buffers sont sur le bon nœud NUMA, que les IRQ de la NIC ne tombent pas sur le cœur critique, que la fréquence est dans la plage attendue, que les C-states profonds sont désactivés sur ces cœurs, que les mitigations correspondent à la politique documentée et que l'horloge est synchronisée dans la tolérance. Chaque vérification doit produire un code de sortie non nul en cas d'écart, et le déploiement doit refuser de démarrer en trading tant que les vérifications bloquantes ne sont pas passées. Pour un rollout, préférez un déploiement progressif (canari sur une machine ou un flux secondaire), comparez les distributions de latence et les compteurs à la version précédente, et gardez un retour arrière simple. Un changement de BIOS ou de microcode est un changement de version à part entière : il peut modifier les fréquences, les mitigations et même la topologie NUMA exposée, et doit être testé avec le même protocole avant d'être généralisé.

**Supervision** : indicateurs par cœur (latence, occupation, pertes, files), santé système (température, fréquence, throttling, erreurs NIC, drops), alertes sur dérives et seuils. Les métriques doivent être collectées **hors** des cœurs critiques (thread dédié, carte dédiée, push asynchrone) et leur coût mesuré. Les logs doivent être structurés, limités en volume et ne jamais contenir de secrets ; les journaux d'audit doivent être intègres et horodatés.

**Gestion des incidents** : procédures de désactivation, de passage en mode sûr, de réconciliation, de redémarrage et de post-mortem. Conserver les traces minimales nécessaires (échantillons, compteurs, journaux d' événements) sans stocker de données sensibles inutiles. Le temps passé à réagir à un incident peut coûter plus cher qu'une micro-optimisation.

**Pistes avancées** : FPGA/NIC programmable pour le parsing et le pré-traitement ; timestamps matériels ; kernel bypass ; tuning du bus et de la mémoire ; placement des IRQ et des flows ; ordonnancement `SCHED_DEADLINE` pour des tâches périodiques ; cohérence de bout en bout avec le risque et les référentiels. Chaque piste doit être justifiée par un gain mesuré et un coût opérationnel maîtrisé.

Le TP 6 clôt la partie pratique ; l'examen final propose des études de cas et des questions de synthèse. Les annexes regroupent glossaire, checklists, bibliographie et corrigés.

## 10.5 Vérifiez votre compréhension

1. Pourquoi un budget de latence doit-il être mesuré étage par étage plutôt que global ?
2. Quels éléments du hot path doivent être absolument pré-alloués ou pré-touchés, et pourquoi ?
3. Pourquoi la journalisation synchrone dans le thread critique est-elle une mauvaise idée ?
4. Quels compromis implique le kernel bypass, et comment décider s'il est pertinent ?
5. Pourquoi la colocation et le choix du switch peuvent-ils dominer les optimisations logicielles ?
6. Que doit contenir un rapport d'audit pour être reproductible ?

**Éléments de réponse**

1. Parce qu'un budget global ne dit pas où agir :
    - La décomposition identifie l'étage dominant, les pics et les leviers, et permet de valider chaque hypothèse par la mesure.

2. Buffers, files, structures de carnet, pools, pages de sortie, journaux :
    - Pour éviter les défauts de page, allocations, `mmap`/`munmap`, TLB shootdowns, compaction et contention au moment critique.

3. Parce que l'I/O, les verrous, les copies et les syscalls introduisent des latences imprévisibles et bloquent le thread critique :
    - La journalisation doit être asynchrone, bufferisée, hors hot path, avec récupération et durabilité gérées séparément.

4. Il réduit les interruptions, copies et couches noyau, mais impose du matériel/pilotes compatibles, plus de complexité, des contraintes d'isolation (huge pages, IOMMU, CPU pinnés) et des compétences d'exploitation
    - Il se justifie par un gain mesuré et une maîtrise opérationnelle.

5. Parce que la latence de propagation et de commutation est un plancher physique que le logiciel ne peut pas réduire :
    - Être plus proche du venue et sur un switch à faible latence peut dominer des gains de quelques microsecondes dans le code.

6. L'inventaire matériel/firmware, la configuration système, la topologie, les commandes exécutées, la charge et la durée, les résultats détaillés (distributions, compteurs), les limites et les recommandations, le tout daté et versionné.


> **À retenir**
> - **Un budget mesuré, pas une intuition** : chaque étage, chaque pic, chaque marge.
> - **Hot path minimal et pré-alloué** ; tout le reste (logs, supervision, persistance) sur des chemins et des cœurs dédiés.
> - **La correction et la reprise** font partie du système ; la latence ne justifie pas de perdre des messages ou de fausser les positions.
> - **Le réseau et la colocation** fixent souvent le plancher ; optimisez le logiciel en connaissance de cause.
<!-- DETAIL:FIN -->
