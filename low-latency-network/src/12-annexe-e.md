# Annexe E : Corrigés des TP, ateliers et examen

<!-- ESSENTIEL:DEBUT -->
## En bref

Sortie attendue : Le p99 est plus utile qu'une moyenne car il décrit la queue.
- Une moyenne de 810 µs peut cacher 1 % de messages à 1 200 µs.
- Un p999 et un compteur de dépassements complètent l'analyse
- Avec 12 échantillons, le p999 n'a pas de sens statistique.
- Un budget doit être versionné et accompagné de la méthode de percentile, de la fenêtre et du point de mesure.

## Parcours du chapitre

- E.1 TP 1 : Budget et percentiles
- E.2 TP 2 : Audit RSS, IRQ
- E.3 TP 3 : BDP et buffers
- E.4 TP 4 : Capacité poll-mode
- E.5 TP 5 : Offsets et dérive
- E.6 TP 6 : Capacité et latence de queue
- E.7 Ateliers
- E.8 Corrigé de l'examen
- E.9 Corrigés des questions de synthèse
- E.10 Cas supplémentaires : éléments de corrigé
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
## E.1 TP 1 : Budget et percentiles

Sortie attendue :

```text
n=12 p50=810 p95=1200 p99=1200 max=1200
budget_us=1500 reste_us=300 marge_pct=20.0
verdict=OK
```

Le p99 est plus utile qu'une moyenne car il décrit la queue.
- Une moyenne de 810 µs peut cacher 1 % de messages à 1 200 µs.
- Un p999 et un compteur de dépassements complètent l'analyse
- Avec 12 échantillons, le p999 n'a pas de sens statistique.
- Un budget doit être versionné et accompagné de la méthode de percentile, de la fenêtre et du point de mesure.


## E.2 TP 2 : Audit RSS, IRQ

Sortie attendue :

```text
total_paquets=2580000 cpus_utilises=3/8
par_cpu={0: 2350000, 2: 120000, 3: 110000}
cpu_chaud=0 desequilibre_pct=95.3
cible_par_cpu=322500
affinite_proposee={'eth0-TxRx-0': 0, 'eth0-TxRx-1': 1, 'eth0-TxRx-2': 2, 'eth0-TxRx-3': 3}
```

Deux queues sur le même CPU créent un déséquilibre même si la NIC a quatre queues : RSS choisit la queue, mais l'affinité des IRQ décide du CPU.
- Une politique raisonnable réserve des cœurs aux IRQ, un ou deux au polling, et place l'application sur des cœurs isolés, avec une NUMA cohérente.
- Les drops avec CPU à 40 % peuvent venir d'un ring trop petit, d'une rafale, de pause frames ou d'un NAPI mal réglé.


## E.3 TP 3 : BDP et buffers

Sortie attendue :

```text
colo: bdp_bytes=100000 buffer_bytes=200000 paquets_en_vol=67
wan: bdp_bytes=3125000 buffer_bytes=6250000 paquets_en_vol=2084
```

Le buffer de 2 × BDP est un point de départ, pas une règle : il doit être partagé entre flux, cohérent avec la fenêtre TCP et les rings, et ne pas créer de bufferbloat.
- Un buffer trop grand ajoute de la latence de queue et masque la congestion.
- Pour un ordre de 200 octets, `TCP_NODELAY` et un buffer borné sont pertinents
- L'horodatage doit être vérifié avec `ethtool -T`.


## E.4 TP 4 : Capacité poll-mode

Sortie attendue :

```text
kernel: pps_par_coeur=2.67M coeurs_necessaires=6 utilisation=65.6%
af_xdp: pps_par_coeur=9.14M coeurs_necessaires=2 utilisation=19.1%
dpdk: pps_par_coeur=17.78M coeurs_necessaires=1 utilisation=9.8%
```

Le profil kernel inclut interruptions, copies, pile réseau et changements de contexte.
- Le bypass supprime une partie de ces coûts mais déplace la complexité vers l'application.
- La capacité réelle peut être inférieure à cause des accès mémoire, du PCIe, des batches, du parsing, des drops et de la NUMA.
- Gardez toujours des cœurs de réserve et un plan d'observabilité.


## E.5 TP 5 : Offsets et dérive

Sortie attendue :

```text
n=8 mean_us=3.0 max_abs_us=12 derive_ppm=-0.30 statut=OK
```

Une dérive de 1 ppm vaut 1 µs/s, soit 3,6 ms/h
- Quelques ppm suffisent à fausser une mesure horaire.
- Pour une latence d'ingestion, comparez des timestamps du même domaine ou convertissez-les explicitement.
- Si le grandmaster disparaît, passez en holdover, alertez, surveillez la dérive et suspendez les décisions si l'offset dépasse le seuil métier.


## E.6 TP 6 : Capacité et latence de queue

Sortie attendue :

```text
rho=0.50 lambda_pps=83,333 attente_p99_us=46.9 statut=OK
rho=0.70 lambda_pps=116,667 attente_p99_us=85.0 statut=OK
rho=0.80 lambda_pps=133,333 attente_p99_us=131.5 statut=OK
rho=0.90 lambda_pps=150,000 attente_p99_us=270.0 statut=DEPASSEMENT
rho=0.95 lambda_pps=158,333 attente_p99_us=546.5 statut=DEPASSEMENT
```

Avec un budget de 250 µs, la charge de 0,80 est la dernière à passer dans ce modèle.
- Il faut encore retirer une marge pour les rafales et les erreurs.
- Une file finie introduit des drops quand elle est pleine
- Un benchmark en charge fermée peut sous-estimer la latence.
- En saturation, le système doit ralentir l'amont, borner les files et alerter, pas s'effondrer.


## E.7 Ateliers

### Atelier 6 : Trace synthétique

```text
paquets=10 gaps=[12, 11, 12, 15, 20, 25, 35, 50, 70]
gap_max_us=70 jitter_us=19.26 retards=[20, 25, 35, 50, 70]
sequences_manquantes=[(1007, 1007)]
diagnostic=gap de sequence
```

Un gap de séquence indique une perte ou un saut de traitement
- L'application doit détecter, journaliser et récupérer via snapshot/replay.
- Une arrivée tardive peut être tolérable si la décision n'est pas prise sur une donnée périmée.
- Vérifiez les timestamps matériels, les drops NIC, les IRQ et la charge du cœur avant d'accuser le réseau.


### Atelier 7 : Audit de conception

```text
constats=7 bdp_bytes=100000
- NUMA: NIC et application sur des noeuds differents
- IRQ: interruption sur un coeur applicatif critique
- Redondance: NIC ou switch unique
- Temps: source PTP unique
- Observabilite: capture permanente couteuse
- Securite: firewall stateful sur le chemin critique
- Buffer: surdimensionne par rapport au BDP
```

À retenir :
- Priorisez la redondance, le temps et l'isolation ; un firewall stateful peut être déporté hors du chemin critique avec une politique adaptée.
- Testez le basculement et le rollback avant de considérer la conception comme validée.

### Atelier 8 : Durcissement

```text
[haute] IOMMU desactive avec acces direct au peripherique
[haute] application en root
[haute] kill switch non teste
[haute] secrets dans l'environnement
[moyenne] dependances non epinglees
[moyenne] journal d'audit synchrone sur le chemin critique
[moyenne] seccomp absent
total=7
```

Remédiations : utilisateur dédié et capabilities minimales, IOMMU si VFIO, secrets dans un coffre, journalisation asynchrone bornée, dépendances épinglées et kill switch testé hors production.
- Le chiffrement et le durcissement doivent être mesurés, pas supposés gratuits.


### Atelier 10 : Validation finale

```text
latence=OK
drops=OK
horloge=OK
basculement=OK
rollback=OK
securite=OK
runbook=OK
marge=OK
verdict=PRET
```

Un p99 sous budget ne suffit pas :
- Zéro drop sur la durée définie.
- Offset PTP sous seuil.
- Basculement et rollback testés.
- Revue sécurité sans constat bloquant.
- Runbook complet.

Le verdict doit être confirmé par une revue humaine.


## E.8 Corrigé de l'examen

### Partie 1 : Éléments de réponse

1. Une moyenne basse cache une queue :
    - Un p99 de 5 ms signifie que 1 % des ordres sont très lents.
    - Suivez p99/p999, le taux de dépassement, les drops, le jitter et la latence par étage.

2. RSS distribue côté NIC :
    - RPS le fait en software
    - RFS ajoute la localité applicative
    - XPS choisit le CPU d'émission.
    - Utilisez-les selon le matériel et le profil de flux.

3. Le coalescing regroupe les paquets et réduit les IRQ, mais retarde le premier paquet.
    - Mesurez p50/p99 avec et sans, à charge égale, et vérifiez les drops et le CPU.

4. Un buffer trop grand crée de la latence de queue et peut masquer la congestion.
    - Mesurez l'occupation, les drops, `ss -ti`, et comparez plusieurs tailles à charge contrôlée.

5. AF_XDP : bon compromis, intégration kernel :
    - DPDK : très performant mais complexe et moins observable
    - RDMA : latence très faible, configuration et sécurité plus délicates.

6. Le timestamp matériel date au plus près de la NIC et évite le réveil, les copies et l'ordonnanceur.
    - Il faut une NIC/pilote compatible, `SO_TIMESTAMPING`, une conversion vers l'horloge applicative et une synchronisation PTP.

7. Offset = écart instantané :
    - Dérive = variation lente
    - Jitter = variation rapide.
    - Un offset constant est facile à corriger
    - Une dérive fausse les mesures longues
    - Un jitter élevé crée des pics.

8. Une capture permanente coûte du CPU, du disque et expose des données.
    - Préférez des compteurs, des traces déclenchées, un snaplen réduit et une capture bornée avec accès contrôlé.

9. Causes : perte dans le switch, gap de séquence, filtrage, buffer applicatif, déséquencement, ou capture incomplète.
    - Vérifiez les compteurs NIC/switch, les séquences, les logs et la charge.

10. Un basculement non testé peut perdre les sessions, hasher sur le mauvais lien ou ne pas converger.
    - Vérifiez les timeouts, l'état des sessions, le hash de bonding, les routes et le temps de convergence.


### Partie 2 : Calculs

**2.1** BDP = `10e9/8 × 120e-6 = 150 000` octets ; `150 000/1500 = 100` paquets. Buffer de départ : 300 000 octets (2 × BDP). Marge : `(1500-1420)/1500 = 5,33 %`, insuffisante pour une rafale ou un changement de charge. Un buffer à 10 × BDP peut créer du bufferbloat ; testez 2 × BDP, mesurez la queue et vérifiez le switch et le qdisc.

**2.2** DPDK : `3,2e9/180 = 17,78 Mpps` par cœur ; kernel : `3,2e9/1200 = 2,67 Mpps`. Pour 12 Mpps : DPDK 1 cœur, kernel 5 cœurs. Gardez au moins un cœur de réserve et testez la capacité réelle. Les écarts viennent de la mémoire, du PCIe, des batches, du parsing, des drops et de la NUMA.

**2.3** Moyenne = `(10+8+6+4+2+0-2-4)/8 = 3 µs` ; max absolu = 10 µs ; dérive = `(-4-10)/60 = -0,233 ppm`. Statut OK car `0,233 < 1` et `10 < 50`. Si le grandmaster disparaît 10 minutes, passez en holdover, alertez, surveillez la dérive et suspendez les décisions si l'offset dépasse le seuil.

### Partie 3 : Études de cas

**Cas 1**

- Causes probables : IRQ concentrées sur un cœur déjà chargé, ring/queue mal réglé, buffer socket trop grand, capture permanente, coalescing, NUMA, switch saturé, gap multicast.
- Plan : vérifier `/proc/interrupts`, `ethtool -S`, `ss -ti`, les compteurs du switch, l'offset PTP, la charge par cœur, puis tester un changement à la fois.
- Corrections : répartir les IRQ, isoler les cœurs, réduire la capture, ajuster les buffers/rings, ajouter une récupération de gap, tester le rollback.


**Cas 2**

- La médiane peut baisser car le chemin moyen est plus court, tandis que le p99 se dégrade à cause des batches, de la mémoire, des drops, des queues ou d'un cœur saturé.
- Les facteurs négligés sont l'observabilité, la sécurité, la maintenance, la compatibilité, le rollback et les compétences.
- Plan de retour : geler les changements, restaurer la version précédente, vérifier les sessions et les flux, comparer les métriques, documenter l'incident.
- Recommandations : budget de latence, benchmark réaliste, observabilité dès la conception, revue sécurité, rollback testé et formation.


## E.9 Corrigés des questions de synthèse

1. **Gaps multicast à 2 % aux heures de pointe.** Niveau réseau : vérifier les compteurs des switches (drops par queue, PFC/ECN, saturation des liens, table multicast), la congruence de l'arbre et les micro-rafales.
    - Niveau hôte : `ethtool -S`, `softnet_stat`, drops de ring/backlog, affinité IRQ, CPU par cœur, coalescing.
    - Niveau application : détection des gaps, profondeur de file, temps de traitement, politique de récupération.
    - La métrique qui tranche : corrélation temporelle entre les gaps et les compteurs de drop du switch d'une part, et entre les gaps et les drops/CPU de l'hôte d'autre part.
    - Si les gaps sont vus par plusieurs abonnés au même instant, suspecter switch ou émetteur
    - Si un seul abonné est touché, regarder son hôte et sa session.

2. **Migration vers un bypass kernel.** Étape 1 : benchmark en environnement de référence avec le trafic réel, en charge ouverte, en comparant p50/p99, drops, CPU, mémoire et capacité.
    - Étape 2 : validation de l'observabilité (compteurs, traces, captures déclenchées) et de la sécurité (isolation, VFIO/IOMMU, capabilities, mises à jour).
    - Étape 3 : déploiement canari ou shadow avec comparaison de métriques et réconciliation.
    - Critères d'arrêt : p99 au-delà du budget, drops non nuls, perte d'observabilité critique, échec de test de basculement ou de rollback.
    - Rollback : version kernel précédente conservée, configuration figée, sessions drainées, vérification des flux et des ordres en vol.

3. **Dégradation après activation de mTLS.** Mesurer séparément le handshake (nouvelles connexions par seconde, durée de handshake, CPU) et le coût par paquet (taille des records, chiffrement, latence d'émission).
    - Vérifier si les sessions sont réutilisées ou si le taux de renégociation explose, si le handshake se fait sur un cœur déjà chargé, et si le certificat ou la vérification de chaîne ajoute une dépendance.
    - Une dégradation du p99 avec un handshake coûteux mais rare évoque un problème de nouvelle connexion ou de renégociation
    - Une dégradation proportionnelle au débit évoque le coût de chiffrement par paquet ou une copie supplémentaire.

4. **Preuve que la capture n'a pas faussé le diagnostic.** Expérience témoin : mesurez p99, drops et CPU sans capture, puis avec la même charge et la même durée, avec un filtre et un snaplen identiques à ceux du diagnostic.
    - Si l'écart est négligeable devant l'effet étudié, la capture n'explique pas le phénomène.
    - Complétez par un test sur machine de référence, vérifiez que le disque de capture ne sature pas, que le ring buffer de capture ne perd pas d'événements et que la capture ne partage pas les cœurs critiques.
    - Consignez les deux séries et la variance.

5. **Suppression de la redondance PTP.** Argumenter en trois temps : le coût direct évité :
    - Le risque d'offset, de holdover et de décisions prises sur une horloge non fiable
    - Le coût d'un incident (ordres erronés, mesures invalides, perte de confiance).
    - Proposer des alternatives chiffrées : second grandmaster mutualisé, surveillance de l'offset, séparation des domaines, horloge locale de secours avec seuil de suspension des décisions.
    - Une décision d'acceptation du risque doit être écrite, datée et limitée dans le temps.

6. **Post-mortem de 40 minutes.** Actions vérifiables : (a) réduire le délai de détection par une alerte sur le précurseur mesuré (p99, file, offset) testée en injection
    - (b) ajouter au runbook la procédure manquante et la faire tester par un tiers
    - (c) corriger et tester le rollback avec données réelles
    - (d) ajouter un exercice de basculement trimestriel avec mesure du temps de retour
    - (e) revoir la cause racine technique et la supervision associée.
    - Chaque action a un propriétaire, une échéance et un test.


## E.10 Cas supplémentaires : éléments de corrigé

**Cas A : Fuite de secret et rotation en échec.** L'audit révèle un secret dans l'environnement d'un processus et une rotation qui ne s'applique pas. Éléments attendus : contenir (révoquer le secret, isoler l'hôte si nécessaire, préserver les preuves), comprendre pourquoi la rotation n'a pas été prise en compte (cache, variable d'environnement, configuration statique, dépendance), corriger en déplaçant le secret vers un coffre et en rechargeant à chaud, ajouter une alerte sur l'échec de rotation et un test régulier. Vérifier l'absence du secret dans les journaux, les images, les dépôts et les sauvegardes, et documenter l'impact (fenêtre d'exposition, actions effectuées avec le secret).

**Cas B : Capture qui remplit le disque.** La capture permanente a rempli le disque ; les journaux ne s'écrivent plus et le p99 augmente. Éléments : arrêter la capture, préserver les fichiers utiles, libérer de l'espace, vérifier l'intégrité des journaux et la continuité d'audit, identifier le débit d'écriture et la politique de rotation manquante. Correction : capture déclenchée uniquement, filtre et snaplen, disque dédié, seuil d'espace libre, arrêt automatique, chiffrement et rétention. Prévention : test de saturation du disque de capture et alerte sur l'espace libre, sans dépendance au même disque que les journaux.

**Cas C : Perte du grandmaster PTP.** L'offset reste stable puis dérive ; le grandmaster de secours n'est pas verrouillé. Éléments : détecter la perte, passer en holdover, alerter, surveiller l'offset et la dérive, vérifier le second grandmaster et la convergence, suspendre les décisions sensibles si le seuil métier est dépassé, documenter la fenêtre de données non fiables. Correction : tester la bascule de grandmaster, configurer deux sources et un holdover borné, surveiller l'état de verrouillage, former l'astreinte au comportement attendu. Ne jamais « corriger » une dérive en modifiant l'heure sans procédure.

**Cas D : Micro-rafales et saturation d'un switch.** Les compteurs NIC et applicatifs sont propres mais des gaps multicast apparaissent lors des annonces. Éléments : rechercher des drops de queue sur le switch, des micro-rafales (débit moyen faible mais pics à l'échelle de la microseconde), un buffer partagé insuffisant, une priorisation absente ou du trafic non prioritaire qui consomme le buffer. Vérifier les compteurs de queues, la configuration ECN/PFC, le dimensionnement des buffers et le fanout multicast. Correction : QoS/priorisation, séparation des classes, adaptation du buffer et de la charge, surveillance des pics à granularité fine, test d'injection de rafale. Éviter de conclure « pas de drop NIC donc pas de perte » : un switch peut perdre avant l'hôte.
<!-- DETAIL:FIN -->
