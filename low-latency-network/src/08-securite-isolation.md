# Module 8 : Sécurité, isolation et durcissement

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

La sécurité d'un système de trading est un château fort : des zones (réseau public, DMZ, zone d'exécution, management), des portes contrôlées et une règle, **le moindre privilège**. Le kernel bypass augmente le risque, car une application qui pilote la NIC contourne les garde-fous du noyau.

- **Qui peut approcher les actifs** (ordres, clés, positions, journaux) et par où : réseau, fichier, mémoire, périphérique, humain ?
- **Quels contrôles** : mTLS, filtrage VLAN, IOMMU, seccomp, LSM, secrets dans un coffre, kill switch indépendant.
- **Que se passe-t-il si un contrôle tombe ?** Refus (*fail-closed*) pour les ordres, mode dégradé documenté pour le reste.

![Zones, frontières et contrôles : extérieur, DMZ, zone d'exécution et plan de management séparé](assets/11-securite.svg)

## 3. La construction mentale

![Zones, frontières et contrôles de sécurité](assets/diagrams/securite.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **8.1 Modèle de menace et frontières de confiance**
- **8.2 Isolation en profondeur : du matériel à l'application**
- **8.3 Segmentation réseau, secrets et journalisation**
- **8.4 Chaîne d'approvisionnement, DDoS, kill switch et audit**

## 4. Le mécanisme réel

### 8.1 Modèle de menace et frontières de confiance

La sécurité d'un système de trading ne se résume pas à un pare-feu. Le modèle de menace inclut l'accès physique à la baie, le vol de secrets, l'altération du code, l'injection d'ordres, la fuite de market data, le déni de service, l'erreur de configuration et l'insider. Un modèle utile part des **actifs** et des **flux**, pas des outils. Les actifs sont l'intégrité des ordres et des positions, les limites de risque, les données de marché, les credentials et clés de session, le code et la configuration, les journaux d'audit, la disponibilité du service et la réputation réglementaire. Les acteurs sont l'attaquant externe, l'insider malveillant ou négligent, la chaîne d'approvisionnement et les défaillances de processus. Le risque se lit comme probabilité × impact, avec une tolérance explicite par actif. L'objectif est de réduire le risque **sans créer un chemin critique plus lent ou plus fragile**.

| Actif | Menace principale | Impact | Contrôle prioritaire |
|---|---|---|---|
| Ordres et positions | Injection, altération, rejeu | Perte financière, conformité | Authentification, intégrité, limites, kill switch |
| Market data | Écoute, altération, spam, perte | Décision erronée, arrêt | Réseau dédié ou mTLS, validation, gaps, débit |
| Credentials et clés | Vol, fuite dans logs ou dépôt | Compromission de session | Coffre, rotation, portée minimale, hors environnement |
| Code et configuration | Altération de build, dépendance piégée | Exécution arbitraire | Build reproductible, signatures, revue, SBOM |
| Journal d'audit | Effacement, altération, fuite | Non-conformité, perte de preuve | Append-only, horodatage, accès restreint |
| Disponibilité | DDoS, saturation, boucle | Perte d'opportunité, incident | Bornes, backpressure, mode dégradé, redondance |

Les **frontières de confiance** doivent apparaître sur le schéma : Internet ou réseau de l'exchange vers la bordure, bordure vers le réseau de données, réseau de données vers le serveur, serveur vers la NIC ou le périphérique virtualisé, serveur vers le plan de management, et pipeline de build vers la production. Chaque franchissement doit avoir un contrôle identifié : filtrage, authentification, chiffrement, journalisation, ou absence physique de route. La méthode **STRIDE** (*Spoofing, Tampering, Repudiation, Information disclosure, Denial of service, Elevation of privilege*, usurpation, altération, répudiation, divulgation, déni de service, élévation de privilèges) aide à couvrir les catégories, mais elle ne remplace pas l'analyse des chemins réels et des modes de défaillance. Un actif sans menace identifiée est souvent un actif oublié.

### 8.2 Isolation en profondeur : du matériel à l'application

L'isolation commence au matériel et descend jusqu'au processus. Au niveau **physique**, baie fermée, accès journalisé, réseau de management séparé et équipements sans Internet non maîtrisé réduisent la surface. Au niveau **CPU et mémoire**, isolation des cœurs (`isolcpus`, `nohz_full`), cohérence NUMA, hugepages et `mlock` protègent la performance et limitent les fuites de pages, sans remplacer une isolation de sécurité. L'**IOMMU** (*Input-Output Memory Management Unit*) protège la mémoire des accès DMA d'un périphérique compromis ou mal configuré ; sans lui, un pilote ou un périphérique VFIO peut lire et écrire la mémoire de l'hôte. Le **VFIO** (*Virtual Function I/O*) expose un périphérique à l'espace utilisateur ou à une VM avec cette traduction ; groupes IOMMU et ACS conditionnent la granularité.

| Niveau | Mécanismes | Ce qui est protégé | Piège fréquent |
|---|---|---|---|
| Physique | Baie, accès, alimentation, console | Vol, coupure, altération | Console partagée sans traçabilité |
| CPU / mémoire | Isolation, NUMA, `mlock`, hugepages | Bruit, fuite de pages, performance | SMT non maîtrisé, pages non verrouillées |
| Périphérique | IOMMU, VFIO, groupes, ACS | DMA arbitraire, accès NIC | IOMMU désactivé pour gagner des µs |
| Noyau | Namespaces, cgroups v2, capabilities, seccomp, LSM | Élévation, accès aux ressources | Profil trop large ou non testé |
| Réseau | Netns, VRF, VLAN, ACL, eBPF cgroup | Mouvement latéral, fuite | Management sur le même VLAN |
| Application | Utilisateur dédié, allowlist, validation, limites | Injection, crash, abus | Secrets en variable d'environnement |

Pour un composant en **kernel bypass**, l'isolation doit être repensée. DPDK accède souvent aux périphériques via VFIO, aux hugepages et à des opérations privilégiées ; AF_XDP charge des programmes eBPF et ouvre des sockets spécifiques. Un processus **root** qui contourne la pile noyau contourne aussi une partie des contrôles réseau traditionnels (netfilter, iptables, certaines ACL locales). Compensez par un filtrage au niveau du switch ou du VF, un network namespace dédié, des **capabilities** minimales (`CAP_NET_RAW`, `CAP_BPF`, parfois `CAP_SYS_ADMIN` seulement si indispensable), un profil **seccomp** autorisant uniquement les appels système nécessaires et un **LSM** (*Linux Security Module* : AppArmor ou SELinux). Si le fournisseur ou le pilote impose root, isolez le composant sur une machine ou une VM dédiée et documentez l'exception comme risque résiduel.

Le **moindre privilège** se vérifie par les capacités effectives et les appels système, pas par le fichier de service. Un service systemd se durcit avec `User=`, `NoNewPrivileges=yes`, `PrivateTmp=yes`, `ProtectSystem=strict`, `ProtectHome=yes`, `RestrictAddressFamilies=`, `SystemCallFilter=`, `MemoryDenyWriteExecute=` et `CapabilityBoundingSet=`. Testez ensuite démarrage, pilotes, hugepages, timestamping et latence : une politique qui casse le chemin chaud ne sera pas maintenue. Pour les conteneurs, évitez `--privileged`, `hostPID`, `hostNetwork` non nécessaires et les montages sensibles. Vérifiez l'état réel avec `getpcaps`, `systemd-analyze security`, `ss -lntp` ou `dmesg | grep -i iommu` plutôt que le fichier de déploiement.

### 8.3 Segmentation réseau, secrets et journalisation

Le plan de **données** (market data, ordres, PTP) et le plan de **management** (SSH, métriques, journaux, déploiement) doivent être séparés physiquement ou par VLAN/VRF avec filtrage. Le management ne doit pas être joignable depuis le plan de données, sauf flux explicitement autorisés et journalisés. Le plan de données applique un **deny par défaut** : seuls les couples source/destination/port nécessaires sont ouverts, et le trafic sortant est filtré lui aussi pour qu'un serveur compromis ne puisse pas exfiltrer vers Internet. Pour les flux critiques, préférez des ACL stateless sur switch ou des filtres matériels aux règles dynamiques d'un hôte qui pourraient être modifiées par une compromission locale. La segmentation ne doit pas créer de dépendance critique : un annuaire ou un contrôleur d'accès placé sur le chemin de données est à la fois un point de panne et une cible. Vérifiez aussi la **fuite de métadonnées** : DNS, NTP, mises à jour automatiques, télémétrie ou journaux de connexion peuvent révéler l'activité.

| Zone | Contenu | Accès autorisé | Contrôle |
|---|---|---|---|
| Management | SSH, Ansible, collecte, sauvegardes | Bastion, comptes nominatifs | MFA, journalisation, VLAN dédié |
| Ingestion marché | Multicast ou unicast exchange | Flux exchange uniquement | ACL, IGMP/SSM, débit, capture déclenchée |
| Sortie ordres | Sessions FIX/TCP vers exchange | Destinations et ports précis | mTLS ou lien dédié, limites, kill switch |
| Temps | Grandmaster et switches PTP | Équipements PTP | Domaine PTP, ACL, surveillance offset |
| Build / artefacts | Registry, dépôt, CI | Production en pull-only | Signature, scan, RBAC |
| Hors bande | Console, alimentation | Astreinte | Accès physique et journal |

Les **secrets** (clés privées, mots de passe de session, jetons d'API) doivent être générés par un générateur cryptographique, stockés dans un coffre ou un KMS, distribués avec une portée minimale et une durée courte, puis lus au démarrage ou à la rotation. Jamais dans un dépôt, une image de conteneur, une variable d'environnement lisible par tous, un fichier en clair ou un argument de ligne de commande visible dans `ps`. Le processus garde le secret en mémoire verrouillée (`mlock`), désactive les core dumps et l'efface après usage. La rotation doit être testée : un secret expiré doit produire une alerte claire et une procédure de renouvellement, pas une panne silencieuse. Les sessions **FIX/TCP** doivent être authentifiées, protégées contre le rejeu et, si le réseau n'est pas physiquement dédié, chiffrées. **mTLS** (*mutual TLS*, TLS mutuel) apporte authentification mutuelle et intégrité, mais ajoute un handshake, de la CPU et une gestion de certificats : mesurez son coût et réutilisez les sessions. Un **rejeu** se prévient par des numéros de séquence ou des identifiants uniques et une fenêtre de validité.

Les **journaux d'audit** doivent être **asynchrones** sur le chemin critique : l'application écrit dans un buffer borné ou un ring buffer local, un collecteur fiable exporte vers un stockage append-only ou WORM (*Write Once Read Many*). Si le buffer est plein, choisissez explicitement entre bloquer (sécurité forte, latence impactée) et abandonner l'événement (latence préservée, preuve incomplète) ; cette décision doit être documentée par type d'événement. Un journal d'audit contient l'horodatage synchronisé, l'identité, l'action, la cible, le résultat et un identifiant de corrélation, et il est protégé en lecture comme en écriture. Les journaux peuvent contenir des ordres et des données sensibles : chiffrez-les au repos, limitez les rôles autorisés, fixez la rétention et journalisez les accès.

### 8.4 Chaîne d'approvisionnement, DDoS, kill switch et audit

La **chaîne d'approvisionnement** inclut dépendances logicielles, images de conteneurs, pilotes, firmwares NIC/BIOS, switches et outils de build. Épinglez versions et empreintes, générez un **SBOM** (*Software Bill of Materials*, inventaire des composants), scannez les vulnérabilités, signez les artefacts et vérifiez les signatures avant déploiement, construisez de façon reproductible et isolez le CI pour qu'une proposition non revue n'accède pas aux secrets de production. Un pilote ou firmware ancien est un risque de sécurité ; un firmware récent mais non testé est un risque de régression. Combinez veille, tests en préproduction, fenêtre de déploiement et rollback. Le **DDoS** peut viser le débit, les ressources (connexions, CPU, mémoire) ou l'application (messages malformés, boucles d'ordres, market data corrompue) : défendez par le filtrage amont, les limites de débit et de rafale, la validation stricte des longueurs et des champs, les files bornées avec backpressure, les timeouts, les quotas et la dégradation contrôlée. Un flux de market data saturé ne doit pas affamer le flux d'ordres : séparez queues, cœurs et budgets.

Le **kill switch** doit pouvoir être déclenché par une personne autorisée ou automatiquement sur seuil, être indépendant du composant en cause, être testé régulièrement, et son déclenchement être journalisé et réversible selon une procédure claire. La réponse à incident suit un cycle : détecter, qualifier (sévérité, périmètre, impact), contenir (kill switch, isolation, révocation de secret), préserver les preuves, éradiquer, rétablir, puis tirer les leçons dans un post-mortem sans blâme. Une procédure qui dépend d'un outil indisponible pendant l'incident doit être doublée d'un plan hors bande. Les exercices de tabletop et les simulations de perte de secret ou de compromission valent mieux qu'une politique non testée.

L'atelier du module 8 audite une configuration fictive : application en root, IOMMU désactivé, seccomp absent, réseau dédié mais mTLS désactivé, secrets en variable d'environnement, journal d'audit activé mais synchrone, dépendances non épinglées et kill switch jamais testé. Le script produit sept constats triés par sévérité, les plus graves étant root, IOMMU, secrets et kill switch. Un contrôle sans test ni preuve est une déclaration d'intention : pour chacun, définissez le mécanisme, la menace couverte, le coût en latence, la méthode de test et la preuve conservée. Les pièges transverses sont de durcir sans mesurer (un profil seccomp peut provoquer un repli silencieux ou un crash différé), de donner root par facilité, de désactiver IOMMU sans analyse, de confondre isolation et performance (épingler IRQ et application sur le même cœur crée une famine), de trop journaliser sur le chemin chaud, et de croire le fichier de déploiement plutôt que l'état effectif. Chaque contrôle doit avoir un propriétaire et une revue périodique, sinon une exception temporaire devient permanente.

> **À retenir** : La sécurité à faible latence est une isolation par couches avec un chemin de contrôle testé. Moindre privilège, sessions authentifiées, secrets dans un coffre et tournants, journalisation asynchrone et kill switch indépendant sont des exigences, pas des options. Le kernel bypass ne dispense ni d'IOMMU, ni de segmentation, ni de preuves : mesurez le coût de chaque contrôle et gardez l'exploitation hors du chemin critique.

## 5. L'application

**Objectifs du chapitre**

- Construire un modèle de menace pour un chemin de trading à faible latence.
- Isoler les composants sans ajouter de sauts inutiles : namespaces, capabilities, seccomp, IOMMU, réseaux dédiés.
- Protéger les sessions, les secrets, les journaux et la chaîne de build.
- Réaliser l'atelier : auditer une configuration et produire un plan de remédiation.

**Mise en pratique guidée**

- **8.2 Atelier : Auditer une configuration** — détecter les écarts majeurs et proposer une remédiation priorisée.
  - Étapes : Plan de remédiation en trois vagues · Vérification après durcissement

## 6. La vérification

1. Pourquoi un bypass kernel peut-il affaiblir la sécurité ?
2. Quels contrôles remplacent un firewall stateful sur le chemin critique ?
3. Comment protéger les secrets sans les mettre dans l'environnement ?
4. Pourquoi le kill switch doit-il être testé et indépendant ?
5. Quels risques crée une dépendance non épinglée ?
6. Quelles frontières de confiance devez-vous identifier sur un schéma de trading ?
7. Pourquoi un processus DPDK root contourne-t-il une partie des contrôles réseau et comment compensez-vous ?
8. Comment concilier audit asynchrone et preuve d'intégrité en cas de crash ?
9. Quels tests prouvent qu'un kill switch est réellement indépendant de l'application ?
10. Quels éléments d'un SBOM et d'un build reproductible réduisent le risque de chaîne d'approvisionnement ?

> **À retenir**
> La sécurité à faible latence est une **isolation par couches** avec un chemin de contrôle testé. Moindre privilège, sessions authentifiées, secrets protégés, journalisation asynchrone et kill switch sont des exigences, pas des options.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Construire un modèle de menace pour un chemin de trading à faible latence.
> - Isoler les composants sans ajouter de sauts inutiles : namespaces, capabilities, seccomp, IOMMU, réseaux dédiés.
> - Protéger les sessions, les secrets, les journaux et la chaîne de build.
> - Réaliser l'atelier : auditer une configuration et produire un plan de remédiation.

**Durée** : 4 h · **Prérequis** : modules 1 à 7, bases sécurité Linux · **Atelier associé** : durcissement.

## 8.0 Comprendre les concepts

### Vue d'ensemble

La sécurité d'un système de trading se pense comme un **château fort** : des zones (le réseau public, la DMZ, la zone d'exécution, le management), des portes contrôlées, et surtout une règle : **personne ne doit pouvoir faire plus que ce que son rôle exige**. Le kernel bypass renforce ce besoin, parce qu'une application qui pilote une carte réseau en espace utilisateur contourne précisément les garde-fous du noyau.

```text
  extérieur / bourse
        │  mTLS, filtres, rate limit
        ▼
  DMZ (passerelles, market data)
        │  firewall / VLAN
        ▼
  zone d'exécution : NIC/VF + IOMMU, processus non-root
                     + seccomp/LSM, kill switch, secrets dans un coffre
        ▲
        │  accès restreint et journalisé
  zone de management (bastion, coffre, journaux)
```

![Zones, frontières et contrôles : extérieur, DMZ, zone d'exécution et plan de management séparé](assets/11-securite.svg)

Quatre questions structurent le module :

1. **Quels actifs protège-t-on ?** (ordres, clés, positions, journaux, disponibilité)
2. **Qui peut les approcher, par où ?** (réseau, fichiers, mémoire, périphériques, humains)
3. **Quel contrôle s'applique à cette frontière ?** (authentification, autorisation, audit)
4. **Que se passe-t-il si le contrôle tombe ?** (*fail-closed* pour les ordres, mode dégradé documenté pour le reste)

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 7, bases Linux (utilisateurs, droits, processus, réseau), et savoir ce qu'est un certificat TLS ; les mécanismes de durcissement sont expliqués ci-dessous.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Modèle de menace | Inventaire des actifs, attaquants, accès et scénarios redoutés | Sans lui, on durcit au hasard et on oublie l'insider ou la baie |
| Actif / surface d'attaque | Ce qu'on protège / tous les points d'entrée exploitables | Un port de management oublié annule le durcissement du chemin critique |
| Frontière de confiance | Séparation entre zones de niveaux de sécurité différents | Détermine où authentifier, journaliser et filtrer |
| Moindre privilège | Chaque processus n'a que les droits strictement nécessaires | Un service compromis ne doit pas devenir root sur tout l'hôte |
| Capabilities | Droits Linux granulaires (au lieu d'être root) | Permet d'ouvrir un port ou une NIC sans donner tous les pouvoirs |
| seccomp | Filtre des appels système autorisés | Réduit la surface d'exploitation du kernel par l'application |
| AppArmor / SELinux | Contrôle d'accès obligatoire par profil | Limite ce qu'un processus peut lire/écrire même s'il est compromis |
| Namespaces / cgroups | Isolation des vues système (réseau, PID) / limites CPU et mémoire | Sépare les environnements et empêche un processus d'écraser le chemin critique |
| IOMMU / VFIO | Traduction DMA et accès utilisateur contrôlé au périphérique | Indispensable quand une application pilote la NIC en espace utilisateur |
| mTLS | TLS où client et serveur présentent chacun un certificat | Authentifie les sessions de trading et empêche l'usurpation d'un pair |
| Coffre / rotation | Stockage chiffré des secrets / changement périodique des clés | Un secret en variable d'environnement ou dans une image est un incident |
| Kill switch | Arrêt contrôlé et indépendant des ordres | Limite la perte quand l'application ou le risque dysfonctionne |
| SBOM / provenance | Inventaire des composants et preuve de leur origine | Un pilote, une dépendance ou une image non tracée est une zone d'ombre |
| Fail-closed | En cas de doute, refuser l'opération plutôt que l'autoriser | Pour les ordres, le mode par défaut d'un contrôle de risque est le refus |

### Schéma : zones, actifs et contrôles

```text
Internet / exchange
   |  mTLS, filtres, rate limit
   v
zone DMZ (passerelles, market data)  --[firewall/VLAN]-->  zone exécution (coeur critique)
                                                             |- NIC/VF + IOMMU
                                                             |- app non-root + seccomp + LSM
                                                             |- risk gateway + kill switch
                                                             +- journaux signés/chiffrés
zone management (accès restreint, bastion, coffre de secrets)
   ^
   |  aucun accès direct depuis la zone exécution ; flux contrôlés et journalisés
```

> **En production / hedge fund** : La sécurité d'une salle de marché se prouve par le contrôle des accès physiques, la séparation des réseaux, des identités par session et des secrets tournants dans un coffre. Les journaux d'audit sont horodatés, intégrés en clair dans une source de temps commune et protégés contre la modification. Le kill switch et la procédure d'arrêt doivent fonctionner même si l'application principale ou le plan de management est indisponible.
>
> **Erreur de débutant** : Lancer l'application en root avec accès à la NIC « parce que DPDK l'exige », stocker les mots de passe FIX en variable d'environnement, ou désactiver le pare-feu et l'IOMMU pour gagner quelques microsecondes sans compensation. Un bypass qui contourne les contrôles est une régression de sécurité, pas une optimisation.
>
> **À savoir expliquer** : Comment construire un modèle de menace pour un flux tick-to-trade, pourquoi le moindre privilège et l'IOMMU restent nécessaires avec le bypass, comment mTLS et la rotation protègent les sessions, et pourquoi le kill switch doit être indépendant. Expliquez aussi quelles traces conserver pour enquêter après un incident sans exposer les secrets.

La sécurité d'un système de trading ne se résume pas à un firewall. Le modèle de menace inclut l'accès physique à la baie, le vol de credentials, l'altération du code, l'injection d'ordres, la fuite de market data, le déni de service, l'erreur de configuration et l'insider. Chaque actif a une valeur et chaque chemin a un coût. L'objectif est de réduire le risque **sans créer un chemin critique plus lent ou plus fragile**.

L'**isolation** repose sur plusieurs couches : machines ou VMs dédiées, namespaces réseau, utilisateurs non privilégiés, capabilities minimales, seccomp/AppArmor/SELinux, IOMMU pour le VFIO, réseaux et VLAN dédiés, ACL, mTLS. Le kernel bypass ne doit pas contourner ces contrôles : une application DPDK qui accède à la NIC en root et ignore le firewall est un risque majeur. Documentez les exceptions et compensez par une isolation réseau et un contrôle d'accès strict.

Les **sessions** FIX/TCP doivent être authentifiées, chiffrées si le réseau n'est pas physiquement dédié, et protégées contre le rejeu. Utilisez des identifiants par session, des secrets stockés dans un coffre (Vault, KMS, secret manager), une rotation, et des journaux d'audit. Ne mettez jamais de credentials dans un dépôt, une image ou une variable d'environnement lisible par tous. Les logs peuvent contenir des ordres et des données sensibles : chiffrez, contrôlez l'accès, fixez la rétention.

La **chaîne d'approvisionnement** est une cible : dépendances, images de conteneurs, firmwares, pilotes, binaires DPDK. Épinglez les versions, vérifiez les signatures, scannez les vulnérabilités, construisez de façon reproductible et testez les mises à jour hors production. Un bypass performant avec un pilote non patché est une dette de sécurité.

Le **déni de service** peut venir d'une rafale de market data, d'un flux malformé, d'une boucle de retransmission ou d'un composant saturé. Prévoyez des limites de débit, des tailles maximales de message, des timeouts, des files bornées et un **kill switch** applicatif. Le kill switch doit être testé et ne doit pas dépendre du composant défaillant.

### Modèle de menace et frontières de confiance

Un modèle de menace utile part des **actifs** et des **flux**, pas des outils. Les actifs sont les ordres et leur intégrité, les positions et limites de risque, les données de marché, les credentials de session et les clés, le code et la configuration, les journaux d'audit, la disponibilité du service et la réputation réglementaire. Les acteurs incluent l'attaquant externe (Internet, réseau de l'exchange, fournisseur), l'insider malveillant ou négligent, la chaîne d'approvisionnement (dépendance, firmware, image, prestataire), et les défaillances de configuration ou de processus. Le risque se lit comme probabilité × impact, avec une tolérance explicite pour chaque actif.

| Actif | Menace principale | Impact | Contrôle prioritaire |
|---|---|---|---|
| Ordres et positions | Injection, altération, rejeu | Perte financière, conformité | Authentification, intégrité, limites, kill switch |
| Market data | Écoute, altération, spam, perte | Décision erronée, arrêt | Réseau dédié ou mTLS, validation, gaps, débit |
| Credentials et clés | Vol, fuite dans logs/dépôt, usage abusif | Compromission de session | Coffre, rotation, portée minimale, pas d'env |
| Code et configuration | Altération de build, dépendance piégée | Exécution arbitraire | Build reproductible, signatures, revue, SBOM |
| Journal d'audit | Effacement, altération, fuite | Non-conformité, perte de preuve | Append-only, horodatage, accès restreint |
| Disponibilité | DDoS, saturation, boucle | Perte d'opportunité, incident | Bornes, backpressure, mode dégradé, redondance |

Les **frontières de confiance** doivent être dessinées sur le schéma : Internet ou réseau de l'exchange vers la bordure, bordure vers le réseau de données, réseau de données vers le serveur, serveur vers la NIC/VF, serveur vers le réseau de management, et pipeline de build vers la production. Chaque franchissement doit avoir un contrôle identifié : filtrage, authentification, chiffrement, journalisation, ou absence physique de route. La méthode STRIDE aide à couvrir les catégories (usurpation, altération, répudiation, divulgation, déni de service, élévation de privilèges) ; elle ne remplace pas une analyse des chemins réels et des modes de défaillance.

### Isolation en profondeur : du matériel à l'application

L'isolation commence au matériel et descend jusqu'au processus. Au niveau physique, une baie fermée, un accès contrôlé et journalisé, un réseau de management séparé et des équipements sans accès Internet non maîtrisé réduisent la surface. Au niveau CPU et mémoire, l'isolation des cœurs (`isolcpus`, `nohz_full`), la cohérence NUMA, les hugepages et `mlock` protègent la performance mais ne remplacent pas une isolation de sécurité ; l'IOMMU protège la mémoire des accès DMA d'un périphérique compromis ou mal configuré. Sans IOMMU, un pilote ou un périphérique en VFIO peut lire et écrire la mémoire de l'hôte : c'est un risque majeur, pas un simple réglage de performance.

| Niveau | Mécanismes | Ce que cela protège | Piège fréquent |
|---|---|---|---|
| Physique | Baie, accès, alimentation, console | Vol, coupure, altération | Accès console partagé sans traçabilité |
| CPU/mémoire | Isolation, NUMA, mlock, hugepages | Bruit, fuite de pages, performance | SMT non maîtrisé, pages non verrouillées |
| Périphérique | IOMMU, VFIO, IOMMU groups, ACS | DMA arbitraire, accès NIC | IOMMU désactivé pour gagner des µs |
| Noyau | Namespaces, cgroups v2, capabilities, seccomp, LSM | Élévation, accès ressources | Profil trop large ou non testé |
| Réseau | Netns, VRF, VLAN, ACL, eBPF cgroup | Mouvement latéral, fuite | Management sur le même VLAN |
| Application | Utilisateur dédié, allowlist, validation, limites | Injection, crash, abus | Secrets en variable d'environnement |

Pour un composant **kernel bypass**, l'isolation doit être repensée : DPDK accède souvent à des périphériques via VFIO, des hugepages et des opérations privilégiées ; AF_XDP charge des programmes eBPF et ouvre des sockets spécifiques. Un processus root qui contourne la pile kernel contourne aussi une partie des contrôles réseau traditionnels (netfilter, iptables, certaines ACL locales). Compensez par un filtrage au niveau du switch ou du VF, un network namespace dédié, des capabilities minimales, un profil seccomp autorisant uniquement les appels nécessaires, et une surveillance externe du trafic. Si le fournisseur ou le pilote impose root, isolez le composant sur une machine ou une VM dédiée et documentez l'exception comme risque résiduel.

Le **moindre privilège** se vérifie par les capacités effectives et les appels système, pas par le fichier de service. Un service `systemd` peut être durci avec `User=`, `Group=`, `NoNewPrivileges=yes`, `PrivateTmp=yes`, `ProtectSystem=strict`, `ProtectHome=yes`, `RestrictAddressFamilies=`, `SystemCallFilter=`, `MemoryDenyWriteExecute=`, `LockPersonality=`, `CapabilityBoundingSet=`. Testez le démarrage, le chargement des pilotes, les hugepages, le timestamping et la latence après durcissement : une politique qui casse le chemin chaud ne sera pas maintenue. Pour les conteneurs, évitez `--privileged`, `hostPID`, `hostNetwork` non nécessaires et les montages importants ; un conteneur de trading n'a pas besoin de voir toute l'API Docker ni les secrets des autres services.

### Segmentation réseau et plan de management

Le plan de données (market data, ordres, PTP) et le plan de management (SSH, métriques, journaux, déploiement) doivent être séparés physiquement ou par VLAN/VRF avec filtrage. Le plan de management ne doit pas être joignable depuis le plan de données, sauf pour des flux explicitement autorisés et journalisés. Le plan de données doit être en **deny par défaut** : seuls les couples source/destination/port nécessaires sont ouverts, et le trafic sortant est filtré lui aussi (un serveur compromis ne doit pas pouvoir exfiltrer vers Internet). Pour les flux critiques, préférez des ACL stateless sur switch ou des filtres matériels aux règles dynamiques d'un hôte qui pourraient être modifiées par une compromission locale.

| Zone | Contenu | Accès autorisé | Contrôle |
|---|---|---|---|
| Management | SSH, Ansible, collecte, sauvegardes | Bastion, comptes nominatifs | MFA, journalisation, VLAN dédié |
| Data ingest | Market data multicast/unicast | Flux exchange uniquement | ACL, IGMP/SSM, débit, capture déclenchée |
| Order egress | Sessions FIX/TCP vers exchange | Destinations et ports précis | mTLS ou lien dédié, limites, kill switch |
| Time | PTP grandmaster et switches | Équipements PTP | Domaine PTP, ACL, surveillance offset |
| Build/artefacts | Registry, dépôt, CI | Production en pull-only | Signature, scan, RBAC |
| Out-of-band | Console, alimentation | Astreinte | Accès physique + journal |

La segmentation ne doit pas créer de dépendance critique : un annuaire ou un contrôleur d'accès sur le chemin de données est un point de panne et une cible. Préférez des ACL statiques, des certificats à durée longue mais renouvelables hors ligne, et des caches locaux bornés. Vérifiez enfin la **fuite de métadonnées** : journaux de connexion, DNS, NTP, mises à jour automatiques ou télémétrie peuvent révéler l'activité ou créer du trafic non désiré. Désactivez ou cloisonnez ce qui n'est pas nécessaire.

### Secrets, sessions et journalisation

Les secrets (clés privées, mots de passe de session, jetons d'API) doivent être stockés dans un coffre ou un KMS, distribués avec une portée minimale et une durée de vie courte, et jamais dans un dépôt, une image de conteneur, une variable d'environnement lisible par tous, un fichier de configuration en clair ou un argument de ligne de commande (visible dans `ps`). Le processus doit lire le secret au démarrage ou à la rotation, le garder en mémoire verrouillée (`mlock`), éviter les core dumps, et l'effacer après usage. La rotation doit être testée : un secret expiré doit produire une alerte claire et une procédure de renouvellement, pas une panne silencieuse.

| Étape du secret | Bonne pratique | Piège |
|---|---|---|
| Création | Généré par un CSPRNG, portée par service | Réutilisation entre environnements |
| Stockage | Coffre/KMS, chiffrement au repos | Fichier `.env`, dépôt Git, image |
| Distribution | Identité de charge de travail, mTLS, jeton court | Copie manuelle, partage par chat |
| Utilisation | Mémoire verrouillée, pas de log | Argument CLI, trace d'exception |
| Rotation | Automatique, double période, testée | Rotation jamais répétée |
| Révocation | Liste de révocation, alerte, audit | Ancien secret encore valide |

Les sessions FIX/TCP doivent être authentifiées, protégées contre le rejeu et, si le réseau n'est pas physiquement dédié, chiffrées. mTLS apporte l'authentification mutuelle et l'intégrité, mais ajoute un handshake, de la CPU et une gestion de certificats ; mesurez son coût et réutilisez les sessions. Les journaux d'audit doivent être **asynchrones** sur le chemin critique : l'application écrit dans un buffer borné ou un ring buffer local, un collecteur fiable exporte vers un stockage append-only ou WORM. Si le buffer est plein, choisissez explicitement entre bloquer (sécurité forte, latence impactée) et abandonner l'événement (latence préservée, preuve incomplète) ; cette décision doit être documentée par type d'événement. Un journal d'audit doit inclure l'horodatage synchronisé, l'identité, l'action, la cible, le résultat et un identifiant de corrélation, et être protégé en lecture comme en écriture.

### Chaîne d'approvisionnement, DDoS et réponse à incident

La **chaîne d'approvisionnement** inclut les dépendances logicielles, les images de conteneurs, les pilotes, les firmwares NIC/BIOS, les switches et les outils de build. Épinglez les versions et les empreintes, générez un SBOM, scannez les vulnérabilités, signez les artefacts et vérifiez les signatures avant déploiement, construisez de façon reproductible et isolez le CI (pas de secret de production accessible à une PR non revue). Un pilote ou un firmware à jour mais non testé sur la plateforme de référence est un risque de régression ; un firmware ancien est un risque de sécurité. Le bon processus combine veille, tests en préproduction, fenêtre de déploiement et rollback.

Le **DDoS** peut viser le débit (volumétrique), les ressources (connexions, CPU, mémoire), ou l'application (messages malformés, ordres en boucle, market data corrompue). Les défenses sont graduées : filtrage amont et capacité, limites de débit et de rafale par source et par session, validation stricte des longueurs et des champs, files bornées avec backpressure, timeouts, quotas par client, et dégradation contrôlée (conflation, réduction de fonctionnalités). Un flux de market data saturé ne doit pas affamer le flux d'ordres : séparez les queues, les cœurs et les budgets. Le **kill switch** doit être actionnable par une personne autorisée ou automatiquement sur seuil, indépendant du composant en cause, testé régulièrement, et son déclenchement doit être journalisé et réversible selon une procédure claire.

La **réponse à incident** suit un cycle : détecter (alerte, métrique, utilisateur), qualifier (sévérité, périmètre, impact), contenir (kill switch, isolation réseau, révocation de secret), préserver les preuves (logs, mémoire, images, compteurs), éradiquer (correction, mise à jour, rotation), rétablir (retour contrôlé, vérification), et tirer les leçons (post-mortem sans blâme, actions datées). Les exercices de tabletop et les simulations de compromission ou de perte de secret valent plus qu'un document de politique non testé. Une réponse à incident qui dépend d'un accès Internet ou d'un outil indisponible pendant l'incident doit être doublée d'une procédure hors bande.

## 8.1 Principes de durcissement

| Contrôle | Objectif | Piège latence |
|---|---|---|
| Utilisateur non root | Réduire l'impact d'une compromission | Capacités à accorder finement |
| `CAP_NET_RAW`/`CAP_BPF` | Limiter les privilèges | Ne pas donner `CAP_SYS_ADMIN` par confort |
| seccomp/AppArmor | Réduire la surface système | Profil trop large ou non testé |
| IOMMU/VFIO | Isoler la DMA | Coût et complexité de configuration |
| mTLS | Authentifier et chiffrer | Handshake et CPU ; sessions persistantes |
| Réseau dédié/VLAN | Segmentation | Ne remplace pas l'authentification |
| Coffre de secrets | Protéger les credentials | Dépendance disponible hors chemin critique |
| Journal d'audit | Traçabilité | Écriture synchrone sur le chemin chaud |
| Limites de ressources | Éviter l'épuisement | Files trop petites = pertes |

Le **moindre privilège** s'applique aussi aux outils d'observation : une capture réseau peut lire des données sensibles ; un accès `perf` peut exposer la mémoire. Accordez ces droits à des comptes dédiés, avec justification et expiration.

### Matrice de contrôle et preuves

Un contrôle de sécurité sans test ni preuve est une déclaration d'intention. Pour chaque contrôle, définissez le mécanisme, la menace couverte, le coût en latence, la méthode de test et la preuve conservée. Cette matrice sert de base à la revue de sécurité et au dossier d'acceptation.

| Contrôle | Menace couverte | Coût nominal | Test / preuve |
|---|---|---|---|
| Utilisateur dédié + capabilities | Élévation, compromission | Faible | `getpcaps`, `systemd-analyze security` |
| seccomp/AppArmor | Exécution de code et syscalls non requis | Faible sauf erreur de profil | Démarrage + charge + audit des refus |
| IOMMU/VFIO | DMA malveillant, accès périphérique | Faible à moyen | `dmesg`, groupes IOMMU, test de bind |
| mTLS | Écoute, usurpation, rejeu | Handshake + CPU | Handshake mesuré, rotation, révocation |
| Réseau dédié/VLAN/VRF | Mouvement latéral | Négligeable | Test de connectivité croisée refusée |
| Coffre de secrets | Vol de credentials | Distribution au démarrage | Rotation testée, absence en env/log |
| Audit asynchrone | Non-répudiation, investigation | Buffer + disque | Test de saturation, intégrité, rétention |
| Limites et files bornées | Épuisement, DDoS | Risque de perte si trop petit | Injection de rafale, métriques de drop |
| Kill switch | Ordres incontrôlés | Nul hors incident | Test hors production, délai, journal |
| Build reproductible | Altération de chaîne | Temps CI | Comparaison d'empreintes, signature |

### Pièges transverses du durcissement

Le premier piège est de **durcir sans mesurer** : un profil seccomp qui bloque un syscall utilisé par le pilote peut provoquer un repli silencieux, une latence dégradée ou un crash au bout de plusieurs heures. Testez toujours avec la charge réelle et une durée suffisante, et surveillez les refus (`journalctl -k`, audit). Le deuxième est de **donner root pour éviter les capabilities** : c'est plus simple à court terme et beaucoup plus dangereux ; identifiez précisément les capacités et les fichiers nécessaires, et isolez le composant si le besoin est irréductible. Le troisième est de **désactiver IOMMU** pour gratter quelques microsecondes sans analyse : mesurez le gain, évaluez le risque DMA, et envisagez une machine dédiée ou un pilote sans VFIO si l'IOMMU est impossible.

Le quatrième est de **confondre isolation et performance** : épingler l'application et les IRQ sur le même cœur peut améliorer un test court et créer une famine en charge réelle ; l'isolation CPU doit laisser des cœurs pour les IRQ, les timers et la supervision. Le cinquième est de **journaliser trop** : un log par message sur le chemin critique ajoute des copies, des verrous et du disque ; préférez des compteurs agrégés et un échantillonnage. Le sixième est de **faire confiance à la configuration** : vérifiez l'état effectif (`/proc`, `ss`, `ethtool`, `getpcaps`, `sysctl`) et non le fichier de déploiement. Enfin, un contrôle de sécurité doit avoir un **propriétaire** et une revue périodique : sans cela, une exception temporaire devient permanente.

## 8.2 Atelier : Auditer une configuration

**Objectif** : détecter les écarts majeurs et proposer une remédiation priorisée.

```python
from __future__ import annotations


config = {
    "runs_as_root": True,
    "iommu_enabled": False,
    "seccomp_enabled": False,
    "network_dedicated": True,
    "mtls_enabled": False,
    "secrets_in_env": True,
    "audit_log_enabled": True,
    "audit_log_sync": True,
    "dependency_pinned": False,
    "kill_switch_tested": False,
}
findings: list[tuple[str, str]] = []
if config["runs_as_root"]:
    findings.append(("haute", "application en root"))
if not config["iommu_enabled"]:
    findings.append(("haute", "IOMMU desactive avec acces direct au peripherique"))
if not config["seccomp_enabled"]:
    findings.append(("moyenne", "seccomp absent"))
if not config["mtls_enabled"] and not config["network_dedicated"]:
    findings.append(("haute", "session non chiffree sur reseau non dedie"))
if config["secrets_in_env"]:
    findings.append(("haute", "secrets dans l'environnement"))
if config["audit_log_sync"]:
    findings.append(("moyenne", "journal d'audit synchrone sur le chemin critique"))
if not config["dependency_pinned"]:
    findings.append(("moyenne", "dependances non epinglees"))
if not config["kill_switch_tested"]:
    findings.append(("haute", "kill switch non teste"))
for severity, message in sorted(findings):
    print(f"[{severity}] {message}")
print(f"total={len(findings)}")
```

**Travail demandé** :

1. Pourquoi `runs_as_root` est-il un constat de sévérité haute même sur un réseau dédié ? Quelles capacités sont réellement nécessaires ?
2. Proposez une remédiation pour les secrets et pour le journal d'audit synchrone, sans ajouter de latence au chemin critique.
3. IOMMU est désactivé pour gagner quelques microsecondes. Quels risques et quelles alternatives ?
4. Comment tester un kill switch sans envoyer d'ordres réels ? Quelles métriques et quels garde-fous ?
5. Classez les constats par risque et effort. Quel plan en trois vagues proposez-vous ?

**Résultat attendu** : sept constats triés par sévérité, dont root, IOMMU, secrets et kill switch en haute. Le script est un point de départ : adaptez les contrôles à votre modèle de menace et à vos obligations réglementaires.

### Plan de remédiation en trois vagues

La remédiation se planifie par vagues pour ne pas tout casser en même temps. La **vague 1** traite les constats à impact élevé et effort faible ou moyen : sortir du root avec un compte dédié et des capabilities minimales, tester le kill switch hors production, déplacer les secrets vers un coffre, vérifier ou activer l'IOMMU après mesure. La **vague 2** traite les contrôles structurels : profil seccomp/AppArmor testé sous charge, dépendances épinglées et SBOM, journal d'audit asynchrone borné, rotation des secrets. La **vague 3** consolide : exercices d'incident, revue des exceptions, automatisation des preuves, tests de restauration et de révocation. Chaque vague se termine par une vérification mesurée et un rollback documenté.

Le scoring ci-dessous illustre une priorisation simple : probabilité (1 à 5) × impact (1 à 5), puis réduction attendue par vague. Les facteurs de réduction sont des hypothèses à valider par les tests, pas des garanties.

```python
from __future__ import annotations

findings = [
    ("application en root", 5, 4, "v1"),
    ("IOMMU desactive", 4, 5, "v1"),
    ("kill switch non teste", 5, 3, "v1"),
    ("secrets dans l'environnement", 4, 4, "v1"),
    ("seccomp absent", 3, 3, "v2"),
    ("dependances non epinglees", 3, 4, "v2"),
    ("journal d'audit synchrone", 2, 3, "v2"),
]
reduce_factor = {"v1": 0.20, "v2": 0.50}
initial = sum(likelihood * impact for _, likelihood, impact, _ in findings)
residual = sum(
    likelihood * impact * reduce_factor.get(wave, 1.0)
    for _, likelihood, impact, wave in findings
)
for wave in ["v1", "v2"]:
    items = [
        f"{name}={likelihood * impact}"
        for name, likelihood, impact, w in findings
        if w == wave
    ]
    print(f"{wave}: {'; '.join(items)}")
print(f"risque_initial={initial} residuel_estime={residual:.1f}")
print(
    f"reduction_pct={(1 - residual / initial) * 100:.1f} "
    f"constats_haut={sum(1 for _, l, i, _ in findings if l * i >= 15)}"
)
```

Sortie attendue :

```text
v1: application en root=20; IOMMU desactive=20; kill switch non teste=15; secrets dans l'environnement=16
v2: seccomp absent=9; dependances non epinglees=12; journal d'audit synchrone=6
risque_initial=98 residuel_estime=27.7
reduction_pct=71.7 constats_haut=4
```

Le chiffre `residuel_estime=27.7` n'est pas une mesure de sécurité : il sert à comparer des scénarios et à justifier l'ordre des travaux. Un constat « haute » ne doit pas être accepté sans compensation documentée et date de réexamen. Le kill switch, en particulier, doit être testé avec des ordres simulés, des limites bloquantes et une observation du délai entre déclenchement, arrêt effectif et confirmation ; un kill switch qui dépend de la même application défaillante n'en est pas un.

### Vérification après durcissement

Après chaque vague, rejouez le TP de latence et le test de charge : vérifiez que le p99 n'a pas dérivé, que les drops sont restés nuls, que le timestamping fonctionne, que les sessions se rétablissent et que les journaux arrivent. Contrôlez aussi que les contrôles sont réellement actifs : `getpcaps` sur le processus, `systemd-analyze security`, lecture des politiques seccomp/AppArmor, `ls` des secrets absents de l'environnement (`/proc/<pid>/environ`), test de connexion interdite entre zones, vérification de l'IOMMU et des groupes VFIO. Conservez les preuves avec la version du binaire et de la configuration.

### Lecture pas à pas de l'atelier 8

| Étape / contrôle | Ce qu'il vérifie | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| Identité et privilèges | Utilisateur du service, capabilities, accès root | Constat si root ou capabilities excessives | Un service « non-root » qui peut `sudo` ou ouvrir `/dev/mem` reste privilégié |
| Isolation kernel | Namespaces, seccomp, LSM, cgroups | Profils actifs et limites cohérentes | Vérifier la configuration déclarée sans vérifier le processus réellement lancé |
| IOMMU / VFIO | Groupes IOMMU, accès périphérique, DMA | IOMMU actif et liaison correcte | Désactiver IOMMU pour gagner quelques µs sans mesure ni compensation |
| Réseau et frontières | VLAN, ACL, ports de management, plan séparé | Aucun management exposé sur le réseau critique | Un firewall sur le management ne protège pas le bypass s'il contourne la pile kernel |
| Secrets | Emplacement, chiffrement, rotation, accès | Secrets dans un coffre, durée de vie bornée | Secrets dans l'image, le dépôt, l'environnement lisible ou les logs |
| Sessions et journaux | mTLS, identité par session, audit, rétention | Traçabilité et accès restreint | Journaliser la charge utile des ordres sans chiffrement |
| Kill switch | Indépendance, test réel, procédure | Arrêt contrôlé même si l'app principale est HS | Kill switch qui dépend du même processus ou des mêmes credentials |
| Script d'audit | Agrège et trie les constats | `sept constats`, dont root, IOMMU, secrets et kill switch en haute | Le script est un point de départ, pas une certification |

Après l'atelier, transformez chaque constat en action : responsable, échéance, test de vérification et impact sur le budget de latence. Un durcissement qui ajoute un saut doit être mesuré ; un contrôle qui ne peut pas être testé en panne ne peut pas être considéré comme acquis.

### Dépannage

- **Application qui ne démarre plus après durcissement** : vérifiez les capabilities, les chemins autorisés par seccomp/AppArmor et les accès réseau.
- **Latence dégradée par le chiffrement** : mesurez le handshake, réutilisez les sessions, vérifiez l'accélération matérielle.
- **Audit incomplet** : les logs asynchrones peuvent perdre des événements en cas de crash ; compensez par un journal local borné et une collecte fiable.

## 8.3 Quiz

1. Pourquoi un bypass kernel peut-il affaiblir la sécurité ?
2. Quels contrôles remplacent un firewall stateful sur le chemin critique ?
3. Comment protéger les secrets sans les mettre dans l'environnement ?
4. Pourquoi le kill switch doit-il être testé et indépendant ?
5. Quels risques crée une dépendance non épinglée ?
6. Quelles frontières de confiance devez-vous identifier sur un schéma de trading ?
7. Pourquoi un processus DPDK root contourne-t-il une partie des contrôles réseau et comment compensez-vous ?
8. Comment concilier audit asynchrone et preuve d'intégrité en cas de crash ?
9. Quels tests prouvent qu'un kill switch est réellement indépendant de l'application ?
10. Quels éléments d'un SBOM et d'un build reproductible réduisent le risque de chaîne d'approvisionnement ?

> **À retenir**
> La sécurité à faible latence est une **isolation par couches** avec un chemin de contrôle testé. Moindre privilège, sessions authentifiées, secrets protégés, journalisation asynchrone et kill switch sont des exigences, pas des options.
<!-- DETAIL:FIN -->
