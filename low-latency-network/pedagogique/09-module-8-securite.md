# Module 8 — Sécurité, isolation et durcissement

> [← Module 7](08-module-7-architecture.md) · [Index](README.md) · [Module 9 →](10-module-9-capacite.md)

## 📖 Leçon du jour

Un système de trading ultra-rapide qui exécute des ordres sans contrôle est un **accélérateur de catastrophe**. La sécurité d'un chemin critique ne consiste pas à empiler des pare-feux qui ajoutent des millisecondes : elle consiste à **réduire la surface d'attaque** sans créer de nouveaux points de panne. Et avec le kernel bypass, c'est encore plus vrai : ton application pilote directement la NIC, donc elle contourne une partie des garde-fous du noyau.

**Durée** : 4 h · **Atelier associé** : audit de configuration et plan de remédiation.

---

## 🏰 1. Le problème : penser en zones et en frontières, pas en outils

> **L'analogie du château fort :** tu n'ajoutes pas un fossé à chaque porte au hasard. Tu dessines des **zones** (extérieur, enceinte, donjon, salle du trésor), tu contrôles les **passages** entre zones, et tu appliques une règle : **personne ne peut faire plus que ce que son rôle exige**.

Un système de trading a plusieurs **actifs** à protéger :

| Actif | Menace principale | Impact | Contrôle prioritaire |
|-------|-------------------|--------|----------------------|
| Ordres et positions | injection, altération, rejeu | perte financière, conformité | authentification, intégrité, limites, kill switch |
| Market data | écoute, altération, spam, perte | décision erronée, arrêt | réseau dédié ou mTLS, validation, gestion des gaps |
| Credentials et clés | vol, fuite dans logs/dépôt | compromission de session | coffre, rotation, portée minimale |
| Code et configuration | build altéré, dépendance piégée | exécution arbitraire | build reproductible, signatures, revue, SBOM |
| Journal d'audit | effacement, altération, fuite | non-conformité, perte de preuve | append-only, horodatage, accès restreint |
| Disponibilité | DDoS, saturation, boucle | perte d'opportunité | bornes, backpressure, mode dégradé, redondance |

### Les quatre questions du modèle de menace

1. **Quels actifs protège-t-on ?**
2. **Qui peut les approcher, par où ?** (réseau, fichiers, mémoire, périphériques, humains)
3. **Quel contrôle s'applique à cette frontière ?** (authentification, autorisation, audit)
4. **Que se passe-t-il si le contrôle tombe ?** (*fail-closed* pour les ordres, mode dégradé documenté pour le reste)

### Les acteurs à considérer

- l'attaquant **externe** (Internet, réseau de l'exchange, fournisseur) ;
- l'**insider** malveillant ou négligent ;
- la **chaîne d'approvisionnement** (dépendance, firmware, image, prestataire) ;
- les **défaillances de configuration** ou de processus.

> **Le kernel bypass n'est pas une exception de sécurité.** Une application DPDK qui accède à la NIC en root et ignore le pare-feu est un risque majeur, pas une optimisation.

```mermaid
flowchart TB
    EXT["Internet / Exchange"] -->|"mTLS, filtres, rate limit"| DMZ["DMZ<br/>passerelles, market data"]
    DMZ -->|"firewall / VLAN"| EXEC["Zone d'exécution<br/>NIC/VF + IOMMU<br/>app non-root + seccomp + LSM<br/>risk gateway + kill switch"]
    MGMT["Zone de management<br/>bastion, coffre, journaux"] -.->|"accès restreint et journalisé"| EXEC
    EXEC -.->|"aucun accès direct sortant non maîtrisé"| EXT
    style EXEC fill:#e6f7f7,stroke:#0e7c86
    style MGMT fill:#fff7e8,stroke:#9a5b06
```

![Zones, frontières de confiance et contrôles](diagrams/securite.svg)

---

## 🧅 2. Isolation en profondeur : du matériel à l'application

L'isolation n'est pas un produit, c'est une **pile de couches**. Chaque couche protège quelque chose de différent.

| Niveau | Mécanismes | Ce que ça protège | Piège fréquent |
|--------|------------|-------------------|----------------|
| **Physique** | baie fermée, accès contrôlé, console, alimentation | vol, coupure, altération | console partagée sans traçabilité |
| **CPU / mémoire** | isolation des cœurs, NUMA, `mlock`, hugepages | bruit, fuite de pages, performance | SMT non maîtrisé, pages non verrouillées |
| **Périphérique** | IOMMU, VFIO, groupes IOMMU, ACS | DMA arbitraire, accès NIC | IOMMU désactivé « pour gagner des µs » |
| **Noyau** | namespaces, cgroups v2, capabilities, seccomp, LSM | élévation de privilèges, accès ressources | profil trop large ou non testé |
| **Réseau** | netns, VRF, VLAN, ACL, eBPF cgroup | mouvement latéral, fuite | management sur le même VLAN |
| **Application** | utilisateur dédié, allowlist, validation, limites | injection, crash, abus | secrets en variable d'environnement |

### IOMMU et VFIO : la base du bypass sécurisé

Sans IOMMU, un périphérique (ou un processus qui le pilote via VFIO) peut lire et écrire la mémoire de l'hôte. Avec IOMMU :

- chaque accès DMA est traduit et vérifié ;
- un groupe VFIO ne peut être assigné que si **tous ses membres** sont isolables ;
- une faute DMA est contenue et journalisée.

> **Ne désactive jamais l'IOMMU sur une machine multi-tenant ou exposée sans analyse de risque documentée.** Le mode `iommu=pt` réduit le coût mais retire une partie de la protection.

### Moindre privilège : ce n'est pas juste « pas root »

Un service peut tourner sous un utilisateur dédié et garder des capacités dangereuses. Vérifie les **capacités effectives** :

```bash
getcap /chemin/vers/binaire
getpcaps <pid>
systemctl show <service> -p User -p CapabilityBoundingSet -p NoNewPrivileges
```

Pour un service `systemd`, on peut durcir :

```ini
[Service]
User=trading
Group=trading
NoNewPrivileges=yes
PrivateTmp=yes
ProtectSystem=strict
ProtectHome=yes
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX
SystemCallFilter=@system-service
MemoryDenyWriteExecute=yes
LockPersonality=yes
CapabilityBoundingSet=CAP_NET_RAW CAP_BPF
```

Chaque directive doit être **testée avec la charge réelle** : un profil qui casse le chargement du pilote, les hugepages ou le timestamping ne sera pas maintenu. Un bypass qui exige root doit être isolé sur une machine ou une VM dédiée, avec l'exception documentée.

### eBPF comme contrôle : puissant, mais pas magique

eBPF ne sert pas qu'à observer : un programme **cgroup** peut refuser une connexion sortante (`connect4`, `sendmsg4`), un programme **XDP/TC** peut filtrer ou rediriger tôt, et un programme **LSM** peut appliquer une politique d'accès fine sur des hooks du noyau. C'est très utile pour maintenir une politique de flux là où netfilter ne voit pas les paquets bypassés, ou pour tracer sans instrumenter l'application.

Mais un contrôle eBPF a ses limites :

- il exige des privilèges (`CAP_BPF`, `CAP_PERFMON`, `CAP_NET_ADMIN` selon l'usage) : un attaquant qui les obtient peut modifier la politique ;
- un programme doit être **versionné, testé et déployé** comme un composant de sécurité, avec un plan de retour arrière ;
- un bug dans une règle peut bloquer un flux légitime (par exemple une session de secours) ;
- le **vérificateur** et les versions de noyau imposent des contraintes : ce qui compile aujourd'hui peut être refusé demain ;
- eBPF voit les paquets qui traversent le noyau, **pas** ceux qui sont traités entièrement en espace utilisateur par DPDK/RDMA. Pour un chemin bypass, la politique doit aussi vivre dans le switch, le VF ou l'application.

> **Règle :** un contrôle eBPF doit avoir un propriétaire, des tests de non-régression, une journalisation des refus et une procédure de désactivation d'urgence. Sinon, c'est un point de panne supplémentaire déguisé en sécurité.

### Conteneurs : les pièges

- `--privileged` : donne tous les accès à l'hôte, à éviter.
- `hostPID`, `hostNetwork` : utiles parfois, mais à justifier.
- montages sensibles (`/dev`, `/proc`, socket Docker) : surface d'attaque.
- un conteneur de trading n'a besoin ni de l'API Docker de l'hôte ni des secrets des autres services.

---

## 🌐 3. Segmentation réseau et plan de management

Le **plan de données** (market data, ordres, PTP) et le **plan de management** (SSH, métriques, journaux, déploiement) doivent être séparés par VLAN, VRF ou réseau physique, avec filtrage.

| Zone | Contenu | Accès autorisé | Contrôle |
|------|---------|----------------|----------|
| Management | SSH, Ansible, collecte, sauvegardes | bastion, comptes nominatifs | MFA, journalisation, VLAN dédié |
| Data ingest | market data multicast/unicast | flux exchange uniquement | ACL, IGMP/SSM, débit, capture déclenchée |
| Order egress | sessions FIX/TCP vers exchange | destinations et ports précis | mTLS ou lien dédié, limites, kill switch |
| Time | Grandmaster et switches PTP | équipements PTP | domaine, ACL, surveillance offset |
| Build / artefacts | registry, dépôt CI | production en pull-only | signature, scan, RBAC |
| Out-of-band | console, alimentation | astreinte | accès physique + journal |

**Principes :**

- **Deny par défaut** sur le plan de données : seuls les flux nécessaires sont ouverts, dans les deux sens. Un serveur compromis ne doit pas pouvoir exfiltrer vers Internet.
- **Pas de management depuis le plan de données** sauf flux explicites et journalisés.
- **Pas de dépendance critique** sur le chemin chaud : un annuaire, un contrôleur d'accès ou un collecteur de logs ne doit pas bloquer le trading s'il tombe.
- **Préférer les ACL stateless** sur switch aux règles dynamiques d'un hôte qui pourraient être modifiées par une compromission locale.
- **Surveiller les fuites de métadonnées** : DNS, NTP, mises à jour automatiques, télémétrie peuvent révéler l'activité ou créer du trafic non désiré.

---

## 🔐 4. Secrets, sessions et journalisation

### Le cycle de vie d'un secret

| Étape | Bonne pratique | Piège |
|-------|----------------|-------|
| Création | généré par un CSPRNG, portée par service | réutilisation entre environnements |
| Stockage | coffre / KMS, chiffré au repos | fichier `.env`, dépôt Git, image |
| Distribution | identité de charge de travail, jeton court | copie manuelle, partage par chat |
| Utilisation | mémoire verrouillée (`mlock`), jamais loggé | argument CLI (visible dans `ps`), trace d'exception |
| Rotation | automatique, double période, testée | rotation jamais répétée |
| Révocation | liste de révocation, alerte, audit | ancien secret encore valide |

> **Jamais** de mot de passe dans un dépôt, une image de conteneur, une variable d'environnement lisible par tous, un fichier de configuration en clair ou un argument de ligne de commande.

### Sessions de trading

Les sessions FIX/TCP doivent être :

- **authentifiées** (mTLS ou identifiants par session) ;
- **protégées contre le rejeu** (numéros de séquence, identifiants de message) ;
- **chiffrées** si le réseau n'est pas physiquement dédié ;
- **surveillées** : heartbeat, taux d'erreur, désynchronisation, reconnexion.

mTLS apporte l'authentification mutuelle et l'intégrité, mais ajoute un **handshake**, de la CPU et une gestion de certificats. Mesure son coût et **réutilise les sessions** : ne fais pas un handshake TLS par ordre.

### Journalisation d'audit

Un journal d'audit doit contenir : horodatage synchronisé, identité, action, cible, résultat, identifiant de corrélation. Il doit être **protégé en lecture et en écriture** (append-only, WORM, collecte externalisée).

**Mais** : l'écriture synchrone sur le chemin critique coûte de la latence. La bonne pratique :

```text
application → buffer borné en mémoire → collecteur asynchrone → stockage append-only
```

Si le buffer est plein, choisis explicitement :

- **bloquer** l'application (sécurité forte, latence impactée) ;
- ou **abandonner l'événement** (latence préservée, preuve incomplète).

Cette décision doit être **documentée par type d'événement** (un ordre peut-être pas, une métrique oui).

---

## 📦 5. Chaîne d'approvisionnement, DDoS et kill switch

### Chaîne d'approvisionnement

La chaîne inclut les dépendances, images de conteneurs, pilotes, firmwares NIC/BIOS, switches et outils de build.

- épingle les versions et empreintes ;
- génère un **SBOM** ;
- scanne les vulnérabilités ;
- signe les artefacts et vérifie les signatures au déploiement ;
- construis de façon reproductible ;
- isole le CI (pas de secret de production accessible à une PR non revue).

Un pilote ou firmware **à jour mais non testé** est un risque de régression ; un firmware **ancien** est un risque de sécurité. Le bon processus combine veille, test en préproduction, fenêtre de déploiement et rollback.

### DDoS et saturation

Le DDoS peut viser :

- le **débit** (volumétrique) ;
- les **ressources** (connexions, CPU, mémoire) ;
- la **logique applicative** (messages malformés, ordres en boucle, market data corrompue).

Défenses graduées : filtrage amont, limites de débit et de rafale par source/session, validation stricte des longueurs et des champs, files bornées avec backpressure, timeouts, quotas par client, dégradation contrôlée (conflation, réduction de fonctionnalités). Sépare les queues et les budgets pour qu'un flux de market data saturé n'affame pas le flux d'ordres.

### Kill switch

Le **kill switch** est un mécanisme d'arrêt ou de limitation des ordres. Il doit être :

- actionnable par une personne autorisée, ou automatique sur seuil ;
- **indépendant** du composant défaillant ;
- testé régulièrement ;
- journalisé et réversible selon une procédure claire.

> Un kill switch qui dépend de l'application qu'il doit arrêter n'est pas un kill switch.

---

## 🚨 6. Réponse à incident

Le cycle : **détecter → qualifier → contenir → préserver les preuves → éradiquer → rétablir → tirer les leçons**.

- **Détecter** : alerte, métrique, utilisateur.
- **Qualifier** : sévérité, périmètre, impact.
- **Contenir** : kill switch, isolation réseau, révocation de secret.
- **Préserver** : logs, mémoire, images, compteurs — avant qu'ils disparaissent.
- **Éradiquer** : correction, mise à jour, rotation.
- **Rétablir** : retour contrôlé, vérification.
- **Leçons** : post-mortem sans blâme, actions datées.

Les exercices de tabletop et les simulations (perte de secret, compromission, panne PTP) valent plus qu'un document de politique non testé. Une réponse à incident qui dépend d'un outil indisponible pendant l'incident doit avoir une procédure **hors bande**.

---

## 🧪 7. Atelier — auditer une configuration

### Scénario

```text
- application trading lancée en root, avec accès à /dev/vfio/*
- IOMMU activé, mais un pilote en mode iommu=pt
- mot de passe de session FIX dans une variable d'environnement
- SSH ouvert sur le VLAN de données
- logs applicatifs écrits en synchrone sur le même disque que les captures
- aucune rotation de certificat depuis 2 ans
- conteneur de collecte lancé avec --privileged et hostNetwork
- pas de test de kill switch depuis 6 mois
```

### Questions

1. Classe les constats par gravité.
2. Pour chacun, propose un contrôle de remédiation et une preuve de vérification.
3. Quels contrôles peux-tu appliquer sans dégrader le p99 ? Lesquels demandent une fenêtre de test ?
4. Pourquoi `iommu=pt` est-il un compromis, et que faut-il documenter ?
5. Comment traiter le secret FIX sans casser le démarrage automatisé ?

<details>
<summary>Voir une correction raisonnable</summary>

**1. Gravité (du plus critique au moins critique).**
- Critique : application root avec accès VFIO ; IOMMU en `pt` non analysé ; secret FIX en variable d'environnement ; conteneur `--privileged` + `hostNetwork`.
- Élevé : SSH sur le VLAN de données ; certificats non tournés ; kill switch non testé.
- Moyen : journalisation synchrone sur le disque des captures (risque de latence et de saturation disque).

**2. Remédiation et preuve.**
- Root/VFIO → utilisateur dédié, capabilities minimales, groupes VFIO isolés ; preuve : `getpcaps`, test d'accès refusé hors groupe.
- `iommu=pt` → évaluer le coût réel de la traduction, revenir à IOMMU complet si possible ; preuve : benchmark A/B et analyse de risque signée.
- Secret en env → coffre/KMS, injection au démarrage, `mlock`, rotation ; preuve : variable absente de `ps`, audit de rotation.
- SSH sur VLAN data → management hors bande/VLAN dédié, bastion, MFA ; preuve : test de connexion refusée depuis le VLAN data.
- Certificats → rotation automatique, double période, alerte d'expiration ; preuve : rotation testée hors production.
- Kill switch → test trimestriel documenté ; preuve : chronologie, temps de réaction.
- Conteneur privilégié → retirer `--privileged`, réduire `hostNetwork`, profil seccomp ; preuve : `docker inspect`/manifeste.
- Logs synchrones → buffer asynchrone borné, disque séparé, rétention ; preuve : test de saturation du buffer et mesure du p99.

**3. Sans dégrader le p99 :** séparation management, coffre (hors chemin critique), rotation de certificats hors session, arrêt du conteneur privilégié, journalisation asynchrone. Avec fenêtre de test : réduction des privilèges, durcissement seccomp, IOMMU complet, kill switch.

**4. `iommu=pt`** : réduit le coût de traduction pour les périphériques en passthrough, mais n'offre plus la même isolation DMA. Documente la décision, le périmètre, les locataires et la surveillance.

**5. Secret FIX** : coffre/KMS, identité de charge de travail, injection dans un buffer mémoire verrouillé au démarrage ou à la rotation, jamais dans l'environnement ni les logs. Prévois un mode de repli si le coffre est indisponible (secret local chiffré avec durée courte, procédure d'urgence).

</details>

---

## ⚠️ 8. Pièges classiques

- **« On est en bypass, donc plus besoin de pare-feu. »** Tu as supprimé le contrôle. Reproduis-le au niveau switch, VF ou application.
- **« Le processus tourne sous un utilisateur dédié, donc il est sans privilèges. »** Vérifie `getpcaps` et les capabilities héritées.
- **« L'IOMMU coûte trop cher, on le désactive. »** Analyse le risque avant, pas après l'incident.
- **« Les logs, on verra plus tard. »** Un journal synchrone peut coûter des µs ; un journal absent coûte une enquête.
- **« mTLS protège tout. »** mTLS authentifie et chiffre, mais ne protège ni d'un endpoint compromis, ni d'un rejeu applicatif, ni d'un mauvais usage des sessions.
- **« Le kill switch, c'est le bouton d'arrêt du serveur. »** Il doit arrêter les ordres, pas seulement la machine, et être indépendant du composant défaillant.
- **« La rotation de secrets, on la fera manuellement. »** Non testée = non fiable.

---

## 🧠 Quiz de sortie

1. Pourquoi l'IOMMU est-il indispensable quand une application pilote une NIC via VFIO ?
2. Quelle différence entre `CAP_NET_RAW`, `CAP_BPF` et `CAP_SYS_ADMIN` ? Pourquoi éviter ce dernier ?
3. Pourquoi le management ne doit-il pas partager le VLAN du plan de données ?
4. Pourquoi un journal d'audit synchrone est-il un piège sur le chemin critique ? Quelle alternative ?
5. Qu'est-ce qu'un kill switch indépendant ?
6. Pourquoi la chaîne d'approvisionnement est-elle une cible pour un système de trading ?
7. Pourquoi `--privileged` sur un conteneur est-il dangereux ?
8. Que dois-tu faire avant de désactiver une protection de sécurité pour gagner des µs ?

<details>
<summary>Voir les réponses</summary>

1. Parce que sans IOMMU, le processus qui pilote la NIC peut programmer des DMA vers n'importe quelle adresse physique : il peut lire et écrire toute la mémoire, comme root.
2. `CAP_NET_RAW` permet d'ouvrir des sockets brutes ; `CAP_BPF` autorise le chargement de programmes eBPF ; `CAP_SYS_ADMIN` regroupe une masse de privilèges (montages, namespaces, réglages système). On évite ce dernier car il équivaut presque à root et transforme une compromission applicative en compromission de l'hôte.
3. Parce qu'une compromission du serveur exposé au plan de données donnerait accès à SSH, aux logs ou au déploiement. La séparation limite le mouvement latéral et permet de tracer les accès administratifs.
4. L'écriture synchrone (fsync, réseau, stockage) ajoute une latence variable et un point de panne. Alternative : buffer borné en mémoire + collecteur asynchrone + stockage append-only, avec politique explicite si le buffer déborde.
5. Un mécanisme d'arrêt des ordres qui ne dépend pas de l'application défaillante : déclenchement humain ou automatique sur seuil, testé, journalisé, réversible.
6. Parce qu'une dépendance, une image, un pilote ou un firmware compromise s'exécute avec les privilèges du service et peut exfiltrer des secrets ou injecter des ordres. D'où build reproductible, signatures, SBOM et isolation du CI.
7. Parce qu'il donne au conteneur tous les accès de l'hôte (périphériques, capabilities, /proc, etc.) : une évasion ou une erreur de configuration compromet la machine.
8. Documenter l'analyse de risque (menaces, actifs, locataires, durée), mesurer le gain réel, prévoir une compensation et un plan de rollback. La décision doit être signée, pas implicite.

</details>

---

## ✅ Ce que tu sais faire maintenant

- Construire un modèle de menace par actifs et frontières de confiance.
- Empiler les isolations : physique, CPU/mémoire, IOMMU/VFIO, noyau, réseau, application.
- Séparer les plans de données et de management, et vérifier les capacités réelles.
- Gérer le cycle de vie des secrets et des sessions.
- Concevoir un journal d'audit asynchrone et un kill switch indépendant.
- Auditer une configuration et produire un plan de remédiation priorisé avec preuves.

> **À retenir :** la sécurité d'un système faible latence n'est pas un ralentisseur à ajouter au bout : c'est une **propriété de l'architecture**. Le bypass déplace les responsabilités ; il ne supprime ni les contrôles, ni la traçabilité, ni la nécessité d'un plan de réponse à incident.

---

[← Module 7](08-module-7-architecture.md) · [Index](README.md) · [Module 9 →](10-module-9-capacite.md)
