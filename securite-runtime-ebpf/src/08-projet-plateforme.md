# Module 8 : Projet : plateforme de détection et réponse

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir**
> Un namespace n'est pas une frontière de sécurité. La plateforme combine politiques as code, tests positif/négatif/voisin, normalisation UTC, déduplication et preuves hashées. La rétention est une décision de risque et de coût ; les SLO de perte, de latence et de couverture complètent la disponibilité. Chaque étage doit avoir une HA, un RPO/RTO et un retour arrière testés.

## 3. La construction mentale

![Plateforme eBPF multi-tenant](assets/diagrams/plateforme-multi-tenant.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **8.1 Architecture multi-tenant et rôle de chaque composant**
- **8.2 Politiques as code, GitOps et tests**
- **8.3 Pipeline de collecte, normalisation et corrélation d'alertes**
- **8.4 Rétention, coût, SLO, HA/DR et preuves d'audit**

## 4. Le mécanisme réel

### 8.1 Architecture multi-tenant et rôle de chaque composant

Une plateforme runtime multi-tenant partage des capteurs et des pipelines entre plusieurs équipes, entités ou stratégies, tout en isolant les identités, les réseaux, les données et les politiques. Un **namespace** Kubernetes ne suffit pas à constituer une frontière de sécurité complète : sans RBAC étroit, admission, politiques réseau, filtrage des données et séparation des accès au SIEM, un tenant peut lire les événements de l'autre ou lancer un pod privilégié qui observe l'hôte. Le **plan de contrôle sécurité** regroupe les politiques, règles, configurations et exceptions versionnées qui pilotent les capteurs. Le **GitOps** fait du dépôt Git la source de vérité et charge un contrôleur de réconcilier l'état du cluster avec les commits approuvés. Le **policy as code** exprime politiques réseau, `TracingPolicy`, règles Falco, RBAC et admission comme du code testé et revu.

L'architecture combine plusieurs couches. Cilium assure la connectivité, les identités, les politiques L3/L4/L7/DNS, le chiffrement et l'isolation des tenants. Hubble fournit les verdicts, les flux, le DNS, le L7 et les preuves de refus. Tetragon apporte le traçage précis des processus, fichiers et capacités, et des actions noyau ciblées. Falco apporte des règles comportementales, des macros, des listes et des exceptions. Un collecteur OpenTelemetry reçoit, redacte, met en lots, met en file et exporte les logs et événements. Le SIEM ou le lac de données corrèle, détecte, gère les cas et conserve les preuves. Les métriques Prometheus suivent les SLO, les pertes et le coût. GitOps pilote le tout avec revue, traçabilité et retour arrière.

L'analogie de l'aéroport à plusieurs terminaux est utile : chaque compagnie a ses portes, ses badges et ses bagages, mais les caméras, le contrôle d'accès et les secours sont partagés. Les politiques par code sont le règlement de l'aéroport ; le SIEM est la salle de supervision ; les preuves d'audit sont les enregistrements réglementaires. Un terminal mal isolé contamine tous les vols, et une caméra éteinte ne doit jamais être affichée comme verte. Sur un hedge fund, la plateforme doit détecter une compromission de moteur de marché ou de clé courtier en minutes, sans ajouter de jitter aux ordres, sans mélanger les données de deux fonds et en produisant un dossier opposable à la direction des risques et au régulateur.

### 8.2 Politiques as code, GitOps et tests

Le dépôt contient tout ce qui peut modifier la sécurité ou la visibilité : politiques Cilium, `TracingPolicy`, règles Falco, exceptions, RBAC, quotas, configuration OTel, tableaux de bord et runbooks. Les secrets n'y sont jamais en clair ; ils sont référencés par un gestionnaire de secrets et une identité de workload. Le dépôt est organisé par cluster, par tenant, par type de politique et par environnement, avec des tests et des preuves séparés. Chaque chemin a un propriétaire. Une politique d'enforcement Tetragon, une règle Falco bloquante ou une politique réseau de refus suivent un circuit d'approbation renforcé, avec mode observation préalable et test de retour arrière.

Le pipeline de changement comporte plusieurs contrôles. La revue de code exige au moins deux relecteurs dont un profil sécurité, avec discussion et commit liés. La validation statique utilise le dry-run serveur, le rendu Helm, le lint YAML, les schémas et des règles de politique interdite en CI. Les tests de politiques s'exécutent sur un cluster éphémère avec un cas positif, un cas négatif et un test de non-régression. L'admission refuse les pods privilégiés, les montages `hostPath`, les capacités dangereuses et les images non approuvées. Le déploiement avance par vagues, du laboratoire au canari puis au pilote et au général, avec approbation manuelle pour l'enforcement. Enfin, la dérive est surveillée : une modification manuelle hors dépôt doit être détectée ou corrigée, et une correction silencieuse ne doit pas masquer un incident.

Les tests sont le cœur de la démarche. Une règle arrive avec au moins un test positif qui vérifie qu'elle déclenche, un test négatif qui vérifie qu'un cas légitime ne déclenche pas, et un test de non-régression si elle remplace une règle existante. Une exception est un fichier versionné avec un propriétaire, une justification, une date d'expiration, un périmètre étroit et une revue périodique. Une exception sans date d'expiration est un angle mort permanent. Les tests doivent tourner sur un cluster représentatif des versions de noyau, de CNI et de runtime ; un dry-run statique ne détecte pas un sélecteur qui correspond à tout ou une politique qui ne sélectionne aucun label. Les résultats de test sont horodatés et conservés comme preuves.

### 8.3 Pipeline de collecte, normalisation et corrélation d'alertes

Le pipeline reçoit des événements hétérogènes : JSON Falco, JSON Tetragon, flux Hubble, audit Kubernetes, métriques. Il doit produire des alertes dédupliquées, enrichies, attribuées à un tenant et horodatées en UTC. La règle d'or est que l'événement brut est conservé dans le lac et que l'alerte est une vue dérivée et rejouable. Chaque événement normalisé porte au minimum l'heure UTC au format ISO 8601, le tenant, le cluster, le namespace, l'UID de pod, le conteneur, le nœud, le processus ou l'identifiant d'exécution, la source, la sévérité, la règle et une référence à l'événement brut. L'adresse IP et le nom de pod sont des attributs secondaires, car ils se recyclent ; les clés de jointure sont l'UID de pod, le cgroup et l'identifiant d'exécution.

Le collecteur local assure la réception, la masquage, la mise en lots et une file de secours. Un limiteur de mémoire protège le nœud : un collecteur qui consomme la mémoire d'un serveur de trading provoque plus de dégâts que l'événement manqué. La suppression d'attributs sensibles doit être revue : certains arguments sont nécessaires à l'investigation, et une masquage trop large détruit la preuve. Préférez une masquage ciblée, documentée, et une file disque avec rotation et surveillance de l'espace. Le collecteur exporte vers une passerelle par zone qui authentifie, attribue le tenant, limite le débit, met en tampon et relaie vers le SIEM. Surveillez les métriques d'acceptation, d'envoi, d'échec et de taille de file : une file qui grandit avec un taux d'échec non nul annonce une perte.

La corrélation combine plusieurs signaux dans une fenêtre temporelle. Un shell suspect suivi d'une sortie réseau sur deux minutes peut déclencher une alerte haute ; un vol de jeton réunissant audit Kubernetes, lecture de fichier et appel inhabituel sur cinq minutes peut déclencher une alerte critique ; un mouvement latéral sur dix minutes s'évalue par rapport à la ligne de base et à l'identité ; une exfiltration sur quinze minutes combine DNS/HTTP, volume sortant et accès aux secrets. La déduplication utilise une clé stable (règle, UID de pod, processus, fenêtre) et un score de risque qui combine confiance de la source, gravité de la règle, sensibilité de l'actif et comportement de l'identité. Une alerte non attribuée à un propriétaire n'existe pas.

Le routage suit une matrice de sévérité : critique pour une page immédiate et un canal hors bande, haute pour un ticket prioritaire, moyenne pour une revue quotidienne, basse pour un agrégat. Ne confondez pas « aucune alerte » et « aucun événement » : interrogez le volume par source et le heartbeat des capteurs. Ajoutez une alerte de perte ou de « dead man's switch » sur chaque source critique, un plafond de débit par tenant et un chemin de secours local chiffré. Les événements critiques (exécution dans un pod de trading, accès aux secrets, changement de politique réseau) ne doivent jamais être échantillonnés à la baisse sans décision signée. Un pipeline qui tombe pendant une séance de marché est un incident en soi, avec un runbook et une communication dédiée.

### 8.4 Rétention, coût, SLO, HA/DR et preuves d'audit

La rétention se décide par classe de données, pas par commodité. Les preuves d'incident, paquets d'incident, chronologies UTC, hashes et décisions, suivent une politique légale et réglementaire souvent pluriannuelle et sont conservées dans une archive immuable avec copie hors site. Les alertes et cas SIEM se gardent un à trois ans selon les obligations, dans un SIEM chaud puis une archive. Les événements runtime critiques, exécutions suspectes, accès secrets, refus réseau et changements de politique, se gardent de quatre-vingt-dix jours à un an, avec une période chaude de quelques jours à un mois. Les événements volumineux et les métriques suivent des durées plus courtes, avec agrégats et échantillons. Les métriques et SLO se gardent au moins treize mois pour couvrir la saisonnalité.

Le coût se calcule en volume brut journalier : débit d'événements par seconde multiplié par la taille moyenne et par 86 400. Cinq mille événements par seconde de 800 octets représentent environ 345 Go par jour avant indexation et réplication ; avec trois réplicas et trente jours chauds, le stockage devient vite majeur. Les leviers sont le filtrage au bon endroit, l'agrégation, la séparation des classes, l'archivage compressé et la suppression des règles sans valeur. Ajoutez le coût CPU, la bande passante, les licences SIEM et le temps d'investigation. Un événement sans propriétaire ni requête d'usage est un coût pur. À l'inverse, couper la collecte des sources critiques pour tenir un budget est un risque à documenter et à faire accepter, pas une économie silencieuse.

Les SLO de sécurité mesurent ce que le métier attend : détecter, alerter et prouver. Un SLO de disponibilité de collecte vise par exemple 99,9 % par mois avec heartbeat par source critique. Un SLO de perte d'événements critiques vise moins de 0,01 % avec alerte sur toute perte. Un SLO de latence de détection vise moins de soixante secondes pour les alertes critiques et moins de cinq minutes pour les hautes. Un SLO de notification vise moins de deux minutes pour les critiques. Un SLO de fraîcheur des politiques vise moins de quinze minutes entre commit approuvé et application. Un SLO de faux positifs vise moins de 20 % d'alertes haute gravité classées faux positifs. Chaque SLO a une fenêtre, une source de mesure, un propriétaire et une action si le budget d'erreur est consommé.

La haute disponibilité s'applique à chaque étage : capteurs par nœud en DaemonSet, collecteurs avec file disque locale, passerelle OTel multi-réplique, SIEM répliqué, contrôleur GitOps en HA, métriques avec stockage distant. Les scénarios de reprise après sinistre incluent la perte d'un nœud de trading, la panne d'une zone, la saturation du SIEM, la corruption d'un index, la suppression accidentelle d'un namespace, une politique Cilium bloquant le cluster, une montée de version incompatible et la perte du contrôleur GitOps. Pour chacun, on connaît la détection, la décision, le contournement, la restauration, la validation fonctionnelle et la communication. Les RPO et RTO sont définis par criticité et validés par la direction des risques. Une sauvegarde jamais restaurée n'est qu'une hypothèse ; la restauration se teste dans un environnement isolé, avec vérification des preuves, des hashes et de l'horodatage UTC.

Les preuves d'audit ne répondent pas à « avez-vous un outil ? » mais à « montrez-moi que le contrôle a fonctionné pendant la période, sur les systèmes concernés, et que vous pouvez le prouver ». Le dossier comprend l'inventaire et la couverture des actifs, les politiques réseau versionnées et leurs tests, les règles de détection et leurs tests, les cas d'incident avec chronologie UTC, la maîtrise des changements, l'intégrité et la disponibilité des journaux, la gestion des accès, les preuves de formation et d'exercice. Chaque paquet porte la source, la commande ou l'export, l'heure UTC, l'opérateur, le hash SHA-256, la taille, l'emplacement d'archive, le niveau d'accès et la durée de conservation. Un manifeste de preuve lui-même conservé et signé permet de vérifier l'intégrité.

Enfin, le déploiement suit des paliers réversibles. On installe d'abord les capacités de preuve et de mesure (Cilium/Hubble, collecte, métriques, sauvegardes) avant d'activer des blocages. Puis on déploie les capteurs en observation, on branche la corrélation et le SIEM, on généralise par vagues, et on n'active l'enforcement que sur un périmètre étroit revu, avec double validation. Les critères de retour arrière sont objectifs : perte d'événements critique, dépassement du budget de latence ou de CPU, flux métier coupé, erreur de chargement BPF, faux positifs incontrôlés, corruption d'événements ou SIEM indisponible. Le retour arrière se décide vite, se documente et n'efface pas les journaux déjà collectés. Un plan non chronométré n'est pas un plan : testez-le en laboratoire et mesurez le temps de reprise.

## 5. L'application

**Mise en pratique guidée**

- **8.10 Énoncé du projet final : Plateforme de détection et réponse**
  - Étapes : Livrables attendus · Architecture attendue · Scénarios de test obligatoires · Barème et critères d'évaluation

## 6. La vérification

1. Pourquoi un namespace Kubernetes ne constitue-t-il pas à lui seul une frontière de sécurité multi-tenant, et quelles couches complètent l'isolation ?
2. Comment garantissez-vous qu'une alerte Falco et un événement Tetragon portant sur la même action ne sont pas comptés comme deux faits indépendants dans le SIEM ?
3. Quels critères vous conduisent à conserver un événement 7 jours, 1 an ou plusieurs années, et comment justifiez-vous le coût correspondant ?
4. Proposez trois SLO mesurables pour la plateforme et indiquez ce qui déclenche une action si leur budget d'erreur est consommé.
5. Décrivez un plan de rollback en cas de politique Cilium coupant un flux légitime en production, en précisant les preuves à conserver et le délai cible.

<details><summary>Réponses</summary>

1. Un namespace isole des ressources Kubernetes, mais les nœuds, les DaemonSets, le trafic et les identités restent partagés ; un pod privilégié ou un accès au nœud voit l'hôte. L'isolation exige RBAC étroit, admission (Pod Security, politiques), politiques réseau Cilium allow-list et chiffrement, séparation des ServiceAccounts et secrets, filtrage des données par tenant dans le pipeline OTel et accès restreints au SIEM, voire des pools de nœuds dédiés pour les charges les plus sensibles.
2. En normalisant les événements avec une clé de déduplication (règle, pod UID, processus/`exec_id`, fenêtre UTC) et en conservant la source de chaque preuve. L'alerte corrélée cite les deux événements comme deux captures du même fait, pas comme deux comportements distincts ; un événement sans source traçable est écarté ou marqué comme non attribué.
3. La rétention dépend de la valeur de preuve et des obligations : les événements volumineux et banals restent chauds peu de temps (7 à 30 jours) car leur valeur décroît vite ; les événements critiques et alertes sont conservés 90 jours à quelques années ; les preuves d'incident et pièces comptables ou réglementaires suivent la politique légale (souvent plusieurs années) dans une archive immuable. Le coût se justifie par la classe de données, le risque de non-conservation, la fréquence d'accès et l'utilisation d'un stockage froid ou immuable pour les longues durées.
4. Par exemple : disponibilité de collecte ≥ 99,9 % (heartbeat par source), perte d'événements critiques < 0,01 % (compteur émis/reçu), latence de détection critique p99 < 60 s. Une alerte de budget ou un dépassement du seuil déclenche une page, une revue de capacité (buffers, files, CPU, SIEM) et le gel des règles non critiques ; la cause et l'action sont consignées dans le journal UTC. Un SLO de couverture (agents prêts sur nœuds attendus) complète le dispositif.
5. Détecter via Hubble/alertes et confirmer le flux coupé ; prévenir l'astreinte et le trading ; restaurer immédiatement la politique précédente depuis Git (revert du commit fautif ou rollback GitOps), sans supprimer les journaux. Vérifier les flux avec un test positif, contrôler les verdicts Hubble, archiver les événements et la politique ayant causé l'incident, puis documenter la décision en UTC. Délai cible : quelques minutes en heures de marché, avec critère de déclenchement objectif et sans réunion supplémentaire ; un test de rollback est rejoué en lab avant de réappliquer une politique corrigée.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
## 8.0 Comprendre les concepts

> **Prérequis et vocabulaire**
> Modules 1 à 7 maîtrisés : modèles eBPF, Falco, Tetragon, Cilium/Hubble, corrélation, preuve et budget de performance. Le projet final s'appuie sur les six TP déjà réalisés ; aucun TP supplémentaire n'est demandé. Prévoir un dépôt Git, un cluster kind ou un lab jetable, un stockage d'artefacts et, si possible, un collecteur OpenTelemetry et un SIEM local.

| Terme | Définition précise | Piège ou confusion |
|---|---|---|
| **Multi-tenant** | Plusieurs équipes, entités ou stratégies partagent la plateforme avec isolation logique des identités, réseaux, données et politiques. | Un namespace n'est pas une frontière de sécurité complète ; les nœuds et les agents voient l'hôte entier. |
| **Plan de contrôle sécurité** | Ensemble versionné des politiques, règles, configurations et exceptions qui pilote les capteurs. | Un `kubectl apply` manuel hors dépôt crée une dérive invisible et non auditée. |
| **GitOps** | Le dépôt Git est la source de vérité ; un contrôleur réconcilie l'état du cluster avec les commits approuvés. | Un `sync` automatique sans tests ni approbation peut propager une erreur à tous les tenants. |
| **Policy as code** | Politiques Cilium, `TracingPolicy`, règles Falco, RBAC et admission exprimées comme du code testé et revu. | Une politique syntaxiquement valide peut être fonctionnellement dangereuse (sélecteur trop large). |
| **Normalisation** | Mise au format commun des événements (horodatage UTC, identité, pod, tenant, source, sévérité) avant corrélation. | Corréler sur l'IP seule ou sur un nom de pod recyclé crée des faux rapprochements. |
| **Corrélation** | Rapprochement de plusieurs signaux dans une fenêtre temporelle pour produire une alerte de plus haute confiance. | Deux capteurs qui voient la même action ne sont pas deux faits indépendants. |
| **SIEM / lac de données** | Stockage et moteur de détection central des journaux de sécurité, avec rétention et accès contrôlés. | Le SIEM n'est pas une sauvegarde : sans plan de restauration, une corruption efface la preuve. |
| **OpenTelemetry** | Standard et SDK/collecteur pour collecter, transformer et exporter métriques, traces et logs. | Les logs runtime ne sont pas des traces applicatives : ne confondez pas schéma et sémantique. |
| **SLO / budget d'erreur** | Objectif mesurable de disponibilité ou de latence, et marge d'échec acceptée sur une fenêtre. | Un SLO sans mesure de la perte d'événements donne une fausse assurance. |
| **RPO / RTO** | Perte de données maximale admissible et durée maximale de reprise après sinistre. | Un RPO de 5 minutes exige une réplication testée, pas seulement une sauvegarde nocturne. |
| **Preuve d'audit** | Artefact horodaté UTC, sourcé, hashé et à accès restreint démontrant qu'un contrôle a fonctionné. | Une capture d'écran sans date, sans source ni hash n'est pas une preuve défendable. |

**Analogie.** Une plateforme multi-tenant avec Cilium, Hubble, Tetragon et Falco ressemble à un **aéroport avec plusieurs terminaux** : chaque compagnie a ses portes, ses badges et ses bagages, mais les caméras, le contrôle d'accès et les secours sont partagés. Les politiques par code sont le règlement de l'aéroport ; le SIEM est la salle de supervision ; les preuves d'audit sont les enregistrements réglementaires. Un terminal mal isolé contamine tous les vols, et une caméra éteinte ne doit jamais être signalée comme « verte ».

**Enjeu hedge fund.** La plateforme doit détecter une compromission de moteur de marché ou de clé courtier en minutes, sans ajouter de jitter aux ordres, sans mélanger les données de deux fonds ou stratégies, et en produisant un dossier opposable à la direction des risques et au régulateur. Chaque choix d'architecture se justifie par un **risque couvert**, un **coût chiffré**, un **propriétaire** et une **preuve rejouable**.

## 8.1 Architecture multi-tenant : Cilium, Tetragon, Falco, Hubble, SIEM et OpenTelemetry

```text
  +------------------------- Plan de contrôle GitOps -------------------------+
  |  depot politiques (Cilium, Tetragon, Falco, RBAC, OTel, exceptions)      |
  |  CI: lint + tests politiques + signatures + approbation               |
  |  CD: reconciliation par tenant, vagues de deploiement, rollback       |
  +------------------------------------+------------------------------------+
                                       | applique / surveille
  +------------------------------------v------------------------------------+
  | Cluster Kubernetes partage (tenants A et B)                           |
  |  - Cilium: datapath, identites, politiques L3/L4/L7, quotas           |
  |  - Hubble: flux, verdicts, DNS, preuve reseau                          |
  |  - Tetragon: exec/fichier/reseau, Post puis enforcement cible          |
  |  - Falco: regles comportementales, exceptions etroites                 |
  |  - RBAC + admission: empeche les workloads et politiques interdits     |
  |  - OTel Collector DaemonSet: collecte locale, file, redaction          |
  +----+----------------------+----------------------+---------------------+
       | node-local           | node-local           | node-local
       v                      v                      v
  +---------+            +---------+            +---------+
  | Tenant A|            | Tenant B|            | Systeme |
  | flux    |            | flux    |            | agents  |
  +----+----+            +----+----+            +----+----+
       \                      |                      /
        +---------------------+---------------------+
                              v
              +-------------------------------+
              | Passerelle OTel (par zone)    |
              | auth, tenant_id, taux, buffer |
              +---------------+---------------+
                              v
        +---------------------+----------------------+
        |  SIEM / lac evenements  |  Metriques Prometheus |
        |  correlation, alertes   |  SLO, drops, cout     |
        |  cas, preuves, rétention |  tableaux de bord     |
        +--------------------------------------------+
                              |
                              v
        +--------------------------------------------+
        | Reponse: runbooks, quarantaine, break-glass|
        | journal de decision UTC, dossier d'audit   |
        +--------------------------------------------+
```

| Composant | Responsabilité | Portée | Mode de défaillance principal |
|---|---|---|---|
| **Cilium** | Connectivité, identités, politiques L3/L4/L7/DNS, chiffrement, isolation des tenants. | Cluster, par nœud, par endpoint. | Politique trop large ou `kubeProxyReplacement` mal configuré coupe le trafic légitime. |
| **Hubble** | Verdicts, flux, DNS, L7, métriques réseau et preuves de refus. | Agent par nœud, relay cluster, UI/API. | Relay indisponible ou rétention courte : preuve réseau perdue ou incomplète. |
| **Tetragon** | Traçage précis des processus, fichiers, capacités et actions noyau. | Cluster ou namespace selon la politique. | Sélecteur trop large, `Sigkill` involontaire, événements perdus en rafale. |
| **Falco** | Règles comportementales, macros/listes, alertes et intégration SIEM. | DaemonSet par nœud, règles cluster. | Sonde non active, exception trop large, ring buffer saturé. |
| **OTel Collector** | Réception, enrichissement, redaction, batch, file d'attente, export. | DaemonSet local + passerelle. | Saturation mémoire, disque de file plein, perte silencieuse à l'export. |
| **SIEM / lac** | Corrélation, détection, cas, rétention chaude/froide, preuves. | Central, multi-tenant. | Coût ingérable, requêtes lentes, mauvaise séparation des accès tenants. |
| **GitOps** | Source de vérité, revue, traçabilité, réconciliation et rollback. | Dépôt et contrôleur. | Dérive manuelle, secret en clair, synchronisation d'une politique non testée. |

**Isolation multi-tenant.** Les workloads de deux fonds ou de deux stratégies ne partagent ni ServiceAccount, ni namespace de production, ni clé de chiffrement, ni routes réseau par défaut. Les labels `tenant` sont posés à l'admission et propagés dans les événements ; les politiques Cilium et les règles d'accès au SIEM s'appuient sur ces labels, pas sur une convention de nommage fragile. Les agents restent des composants de confiance partagés : un attaquant qui obtient `CAP_SYS_ADMIN` ou un accès au nœud peut observer l'hôte, d'où l'importance de séparer les nœuds sensibles et de protéger les DaemonSets.

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: trading-a
  labels:
    tenant: fonds-a
    tier: trading
    pod-security.kubernetes.io/enforce: restricted
---
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata:
  name: deny-cross-tenant
  namespace: trading-a
spec:
  endpointSelector: {}
  ingress:
    - fromEndpoints:
        - matchLabels:
            tenant: fonds-a
  egress:
    - toEndpoints:
        - matchLabels:
            tenant: fonds-a
    - toEntities:
        - kube-apiserver
```

- `pod-security.kubernetes.io/enforce: restricted` bloque les pods privilégiés ; ce n'est pas suffisant seul, mais c'est une barrière d'admission peu coûteuse.
- Le `CiliumNetworkPolicy` n'autorise, par défaut, que les flux intra-tenant explicitement sélectionnés, l'API Kubernetes et les services de cluster nécessaires. Adaptez les règles DNS et sorties métier ; testez toujours un flux légitime avant l'enforcement.
- La portée réelle dépend du sélecteur : `endpointSelector: {}` cible tous les endpoints du namespace ; une politique cluster-wide `CiliumClusterwideNetworkPolicy` doit être réservée aux règles transverses revues et limitées.

**Lecture pas à pas.** `kubectl get ns --show-labels` vérifie que chaque tenant porte un label opposable. `kubectl get cnp -A` montre la couverture ; grep sur les noms ne prouve rien, lisez les sélecteurs. `hubble observe --namespace trading-a --last 50` montre les flux autorisés et refusés. `cilium status` confirme le datapath, Hubble et l'encryption. `kubectl get tracingpolicy` et `kubectl -n falco logs ds/falco -c falco` confirment que les capteurs sont chargés et qu'aucune erreur de règle n'est remontée. Piège : un pod `Running` et un DaemonSet `1/1` ne garantissent ni la détection, ni l'absence de pertes.

> **En production / hedge fund**
> Définissez une matrice de tenancy explicite : entités, données autorisées, réseaux autorisés, équipe d'exploitation, rétention et accès au SIEM. Un tenant « trading » peut être sur des nœuds dédiés ou des pools isolés ; un tenant « recherche » ne doit pas voir les jetons de production. Testez l'isolation avec un test positif (le flux intra-tenant passe) et un test négatif (le flux inter-tenant est refusé et Hubble le prouve). Ne partagez jamais une clé de chiffrement de journaux entre deux entités réglementées.

> **Erreur de débutant**
> Croire qu'un namespace par équipe suffit à faire du multi-tenant. Sans RBAC étroit, admission, policies réseau, filtrage des données dans le pipeline et séparation des accès au SIEM, un tenant peut lire les événements de l'autre ou lancer un pod privilégié qui observe l'hôte.

## 8.2 Politiques as code et GitOps

Le dépôt contient tout ce qui peut modifier la sécurité ou la visibilité : politiques Cilium, `TracingPolicy`, règles Falco, exceptions, RBAC, quotas, configuration OTel et tableaux de bord. Les secrets n'y sont jamais en clair ; ils sont référencés par un gestionnaire de secrets et une identité de workload.

```text
plateforme-runtime/
  clusters/
    prod/
      kustomization.yaml
      tenants/trading-a/
      tenants/research-b/
  policies/
    cilium/base/ tenant-isolation.yaml allow-dns.yaml
    tetragon/base/ exec-observe.yaml enforcement/
    falco/rules/ exceptions/ values.yaml
  observability/
    otel/collector.yaml
    dashboards/ slo.yaml
  tests/
    positif/ negatif/ scenarios/
  runbooks/
  evidence/
```

| Étape du pipeline | Contrôle | Preuve attendue |
|---|---|---|
| Revue de code | Deux relecteurs dont un sécurité ; propriétaire par chemin. | Pull request approuvée, discussion et commit liés. |
| Validation statique | `kubectl apply --dry-run=server`, `helm template`, lint YAML, schémas JSON, politique interdite en CI. | Sortie CI verte attachée à la PR. |
| Tests de politiques | Cluster éphémère : test positif, test négatif, non-régression des règles modifiées. | Rapport de test et événements horodatés UTC. |
| Admission | Refus des pods privilégiés, `hostPath`, capacités dangereuses, images non approuvées. | Événement de refus et règle d'admission versionnée. |
| Déploiement | Synchronisation par vagues : lab, canari, pilote, général ; approbation manuelle pour l'enforcement. | Historique GitOps, diff, identité de l'opérateur, heure UTC. |
| Observation | Dérive, échecs de réconciliation, volume et faux positifs. | Tableau de bord et alerte de dérive. |

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: policies-prod
  namespace: argocd
spec:
  project: security-platform
  source:
    repoURL: https://git.example.internal/platform/runtime-policies.git
    targetRevision: main
    path: clusters/prod
  destination:
    server: https://kubernetes.default.svc
    namespace: security-system
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
    syncOptions:
      - CreateNamespace=true
      - ApplyOutOfSyncOnly=true
```

- `targetRevision` doit être un commit épinglé ou une branche protégée, jamais une branche personnelle.
- `selfHeal` corrige une modification manuelle, mais ne remplace pas l'alerte de dérive : une correction silencieuse peut masquer une intrusion ou un incident.
- Les politiques d'enforcement Tetragon, les règles Falco bloquantes et les politiques réseau de refus passent par une approbation explicite et un mode observation préalable.

**Tests et exceptions.** Chaque règle arrive avec au moins un test positif (elle doit déclencher), un test négatif (un cas légitime ne doit pas déclencher) et un test de non-régression si elle remplace une règle existante. Les exceptions sont des fichiers versionnés avec un propriétaire, une justification, une date d'expiration, un périmètre étroit (binaire, image, namespace, parent) et une revue périodique. Une exception sans date d'expiration est un angle mort permanent.

```bash
# Verification locale avant revue (outils selon votre depot)
kubectl apply --dry-run=server -f policies/cilium/base/tenant-isolation.yaml
helm template falco falcosecurity/falco -n falco -f policies/falco/values.yaml >/tmp/falco-rendu.yaml
kubectl apply --dry-run=server -f policies/tetragon/base/exec-observe.yaml
kubectl diff -f clusters/prod/tenants/trading-a/ || true
```

**Lecture pas à pas.** Le dry-run serveur vérifie le schéma et l'admission sans appliquer ; il ne prouve pas le comportement réseau. `helm template` rend les manifests pour relire les valeurs effectives avant déploiement. `kubectl diff` montre ce qui changerait dans le cluster ; une différence inattendue révèle une dérive ou un manifeste incomplet. En CI, utilisez un cluster éphémère pour exécuter les tests positifs et négatifs, puis détruisez-le : un test uniquement statique ne détecte pas un sélecteur qui matche tout.

> **Erreur de débutant**
> Mettre les politiques dans le dépôt mais continuer à appliquer des correctifs urgents en `kubectl apply` direct. Le dépôt devient une documentation obsolète, la dérive n'est pas auditable et le prochain `selfHeal` annule silencieusement le correctif. Tout changement d'urgence passe par une procédure break-glass journalisée, puis est régularisé dans Git.

## 8.3 Pipeline de collecte, normalisation et corrélation d'alertes

Le pipeline reçoit des événements hétérogènes (JSON Falco, JSON Tetragon, flux Hubble, audit Kubernetes, métriques) et doit produire des alertes **dédupliquées, enrichies, attribuées à un tenant et horodatées UTC**. La règle d'or : l'événement brut est conservé dans le lac, l'alerte est une vue dérivée et rejouable.

```text
Falco ---> sidecar/agent ---+
Tetragon -> export-stdout --+--> OTel Collector (noeud) --+
Hubble --> export/flux -----+    - file/otlp receivers    |
Audit K8s -> webhook/OTel --+    - redaction, batch       |
Metriques -> Prometheus ----+    - file locale + memlim   |
                                        |                  |
                                        v                  v
                                Passerelle OTel (zone) --> SIEM (correlation)
                                        |                     |
                                        +--> Object store <---+
                                             (preuves brutes,
                                              archive, rejeu)
```

**Normalisation minimale.** Chaque événement normalisé porte : `time` UTC ISO 8601, `tenant`, `cluster`, `namespace`, `pod_uid`, `container`, `node`, `process` ou `exec_id`, `source` (falco, tetragon, hubble, audit), `severity`, `rule_id`, `raw_ref`. L'IP et le nom de pod sont des attributs secondaires : ils se recyclent. Les identités de processus et le pod UID sont les clés de jointure stables.

```yaml
receivers:
  filelog:
    include:
      - /var/log/pods/security-*/*/*.log
    start_at: end
    operators:
      - type: json_parser
        parse_from: body
      - type: move
        from: attributes.time
        to: timestamp
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
processors:
  memory_limiter:
    check_interval: 5s
    limit_mib: 512
    spike_limit_mib: 128
  resource:
    attributes:
      - key: tenant
        from_attribute: k8s.namespace.labels.tenant
        action: upsert
  attributes:
    actions:
      - key: process.args
        action: delete
      - key: k8s.secret
        action: delete
  batch:
    send_batch_size: 2000
    timeout: 5s
exporters:
  otlphttp:
    endpoint: https://collector-gw.security-system.svc:4318
  file:
    path: /var/lib/otel/queue/falco.jsonl
service:
  pipelines:
    logs:
      receivers: [filelog, otlp]
      processors: [memory_limiter, resource, attributes, batch]
      exporters: [otlphttp, file]
```

- `memory_limiter` protège le nœud ; un collecteur qui mange la mémoire d'un nœud de trading provoque plus de dégâts que l'événement manqué.
- La suppression d'attributs sensibles (`process.args`, secrets, jetons) doit être revue : certains arguments sont nécessaires à l'investigation. Préférez une redaction ciblée à une suppression globale, et documentez ce qui n'est jamais collecté.
- L'export `file` local est une **file de secours**, pas une sauvegarde définitive : surveillance de l'espace disque et rotation obligatoires.
- Les champs exacts varient selon les versions de Falco, Tetragon et Hubble ; normalisez dans une couche dédiée et testez les schémas à chaque montée de version.

| Corrélation | Signaux | Fenêtre | Décision |
|---|---|---|---|
| **Shell suspect + sortie** | Falco shell dans conteneur, Tetragon `execve`, Hubble flux sortant. | 2 min | Alerte haute : vérifier parent, utilisateur, destination, image. |
| **Vol de jeton** | Audit K8s `get secrets`, Tetragon lecture fichier token, Hubble appel inhabituel. | 5 min | Alerte critique si le pod n'est pas une source de service légitime. |
| **Mouvement latéral** | Hubble connexion interne nouvelle, Tetragon exec, audit RBAC. | 10 min | Évaluer la ligne de base et l'identité ; ne pas bloquer sur la seule IP. |
| **Exfiltration** | Hubble DNS/HTTP, volume sortant, Tetragon accès secrets. | 15 min | Alerte critique, confinement réseau graduel après collecte. |
| **Bruit ou test** | Même règle, pod d'exploitation connu, fenêtre de maintenance. | selon fenêtre | Exception étroite et expirante, pas suppression de règle. |

**Déduplication et sévérité.** Une même action vue par Falco et Tetragon produit deux événements bruts mais une seule alerte corrélée avec deux preuves. Utilisez une clé de déduplication stable (règle, pod UID, processus, fenêtre) et un score de risque qui combine confiance de la source, gravité de la règle, sensibilité de l'actif et comportement de l'identité. Les notifications suivent une matrice claire : critique = page immédiate et canal hors bande ; haute = ticket prioritaire ; moyenne = revue quotidienne ; basse = agrégat. Une alerte non attribuée à un propriétaire n'existe pas.

**Lecture pas à pas.** `kubectl -n falco logs ds/falco -c falco --tail=50` montre les alertes et erreurs de chargement. `kubectl -n kube-system logs ds/tetragon -c export-stdout --tail=50` vérifie les événements Tetragon. `hubble observe --namespace trading-a --last 50 -o json | jq` inspecte les champs disponibles avant normalisation. Côté OTel, surveillez les métriques `otelcol_receiver_accepted_log_records`, `otelcol_exporter_sent_log_records`, `otelcol_exporter_send_failed_log_records` et `otelcol_exporter_queue_size` (noms susceptibles de varier selon la version). Une file qui grandit avec un taux d'échec d'export non nul annonce une perte. Ne confondez pas « aucune alerte » et « aucun événement » : interrogez aussi le volume par source et le heartbeat des capteurs.

> **En production / hedge fund**
> Un pipeline de sécurité qui tombe pendant une séance de marché doit être un incident en soi. Ajoutez une alerte de perte (« dead man's switch ») sur chaque source critique, un plafond de débit par tenant, et un chemin de secours local chiffré. Les événements critiques (exec dans un pod de trading, accès secrets, changement de politique réseau) ne doivent jamais être échantillonnés à la baisse sans décision signée.

## 8.4 Rétention, coûts et conformité

La rétention se décide par **classe de données**, pas par commodité. Un événement brut, une alerte corrélée, une preuve d'incident et une métrique n'ont ni la même valeur ni le même coût.

| Classe | Contenu | Rétention indicative | Stockage | Accès |
|---|---|---|---|---|
| **Preuve d'incident** | Paquet d'incident, chronologie UTC, hashes, captures, décisions. | Selon politique légale et DORA/NIS2 ; souvent plusieurs années. | Archive immuable (WORM) + copie hors site. | Restreint : sécurité, juridique, direction des risques. |
| **Alertes et cas SIEM** | Alertes corrélées, statut, assignation, clôture. | 1 à 3 ans selon obligation. | SIEM chaud puis archive. | Équipe sécurité, audit. |
| **Événements runtime critiques** | Exec suspects, accès secrets, refus réseau, changements de politique. | 90 jours à 1 an. | Chaud 7 à 30 jours, froid ensuite. | Sécurité et tenant concerné, vue filtrée. |
| **Événements runtime volumineux** | Flux réseau, appels systèmes banaux, métriques. | 7 à 30 jours. | Agrégats et échantillons, pas le brut exhaustif. | Exploitation et performance. |
| **Métriques et SLO** | Débit, pertes, latence, coût. | 13 mois pour la saisonnalité. | Prometheus/TSDB avec rétention et downsampling. | Plateforme, SRE, sécurité. |

**Estimation de coût.** Volume brut journalier = débit d'événements/s × taille moyenne × 86 400. Exemple : 5 000 événements/s × 800 octets ≈ 345 Go/jour avant indexation et réplication. Avec 3× de réplication et 30 jours chauds, le stockage explose vite ; la bonne réponse n'est pas seulement d'acheter du disque, mais de **filtrer au bon endroit** (noyau, règle, collecteur), d'agréger, de séparer les classes et d'archiver compressé. Chiffrez aussi le CPU, la bande passante, les licences SIEM et le temps d'investigation. Un événement sans propriétaire ni requête d'usage est un coût pur.

```text
cout mensuel = (volume_ingere_Go_j x prix_Go_ingestion
               + volume_stocke_Go x prix_Go_mois x duree_mois
               + requetes/CPU SIEM
               + egress/archive/restauration)
```

**Leviers d'optimisation.** Filtrer les sources bruyantes dans le noyau ou l'agent, agréger les événements répétitifs, réduire la rétention chaude des événements volumineux, utiliser une rétention froide compressée, échantillonner uniquement les événements non critiques avec accord écrit, et supprimer les règles qui ne produisent jamais d'action. À l'inverse, ne coupez jamais la collecte des sources critiques pour tenir un budget : c'est un risque, pas une économie.

**Conformité.** Pour DORA et NIS2, documentez la finalité de chaque collecte, la base légale, la durée, les accès, les sous-traitants, les transferts, les mesures d'intégrité et les procédures de restauration. Pour les données personnelles (identifiants utilisateurs, adresses, contenu de commande), appliquez minimisation, redaction et durée. La conformité ne se décrète pas dans un tableau : elle se prouve par des captures de configuration, des journaux d'accès, des tests de restauration et des revues périodiques. Faites valider les durées par le juridique et la conformité de votre institution avant tout engagement contractuel.

> **Erreur de débutant**
> Activer l'export exhaustif de tous les événements vers le SIEM « pour ne rien manquer », puis découvrir une facture ingérable et désactiver des sources la veille d'un audit. La rétention et le budget se conçoivent avec la valeur de détection, des classes de données, des indicateurs de perte et une revue mensuelle.

## 8.5 SLO, métriques et exploitation

Un SLO de sécurité mesure ce que le métier attend : **détecter, alerter et prouver**. Il ne remplace pas les SLO applicatifs, mais il doit être visible dans le même comité de risque. Chaque SLO a une fenêtre, une source de mesure, un propriétaire et une action si le budget d'erreur est consommé.

| SLO | SLI (mesure) | Cible indicative | Réponse si budget épuisé |
|---|---|---|---|
| **Disponibilité de collecte** | Fraction du temps où chaque source critique livre des événements (heartbeat). | 99,9 % par mois. | Page, mode dégradé local, revue de capacité. |
| **Perte d'événements critiques** | Événements reçus / événements émis sur un canari ou compteur noyau. | Perte < 0,01 %, alerte sur toute perte. | Réduire ports/filtres, augmenter capacité, geler les règles non critiques. |
| **Latence de détection** | Temps entre événement et alerte disponible dans le SIEM, p99. | < 60 s pour critique, < 5 min pour haute. | Investiguer backlog, file, export, indexation. |
| **Latence de notification** | Temps entre alerte et page/ticket, p99. | < 2 min pour critique. | Vérifier routage, intégrations, canal hors bande. |
| **Fraîcheur des politiques** | Temps entre commit approuvé et application effective. | < 15 min en production. | Alerter sur dérive, corriger le contrôleur GitOps. |
| **Faux positifs** | Part des alertes haute gravité classées faux positifs. | < 20 % et tendance stable. | Tuning ciblé, exception étroite, revue des règles. |
| **Disponibilité du SIEM** | Requêtes et ingestion disponibles. | 99,9 % sur les heures de marché. | Bascule, cache local, communication. |

**Métriques d'exploitation.** Surveillez par nœud et par tenant : CPU/mémoire des agents, événements/s, drops/pertes, occupation du ring buffer et de la file OTel, latence d'export, taux d'erreur d'export, espace disque de la file locale, erreurs de chargement BPF, nombre de règles/politiques chargées, dérive GitOps, âge de la dernière preuve de test. Ajoutez une métrique de **couverture** : nœuds avec agent prêt / nœuds attendus, workloads couverts par une politique réseau / workloads totaux, namespaces avec règle Falco active / namespaces totaux.

```promql
# Exemple illustratif : adapter les noms de metriques a votre installation
sum(rate(falco_events_total[5m])) by (namespace)
sum(rate(falco_events_dropped_total[5m])) by (node)
sum(otelcol_exporter_send_failed_log_records[5m]) by (exporter)
kube_daemonset_status_number_ready{daemonset="falco"} / kube_daemonset_status_desired_number_scheduled{daemonset="falco"}
```

**Lecture pas à pas.** Les noms de métriques varient selon les versions et les exporters ; vérifiez `/metrics` avant d'écrire une alerte. Les deux premiers calculent débit et pertes par périmètre : une perte non nulle sur une source critique déclenche une alerte, pas seulement un graphique. Le troisième détecte un export qui échoue ; le quatrième une couverture incomplète. Un ratio de couverture à 90 % signifie que 10 % des nœuds ou des cibles sont aveugles, même si tous les dashboards applicatifs sont verts. Piège : une alerte sur `rate(...)` peut rater un événement unique ; complétez par un compteur cumulatif et des seuils adaptés aux faibles volumes.

**Tableaux de bord.** Un tableau de bord « direction » montre SLO, budget, couverture et coût ; un tableau « plateforme » montre agents, drops, files, CPU, versions et dérives ; un tableau « SOC » montre volumes, alertes par règle/tenant, temps de triage et faux positifs. Chaque alerte opérationnelle doit être actionnable et référencer un runbook. Une alerte qui ne change jamais de statut ou que tout le monde ignore est du bruit à supprimer.

## 8.6 HA, DR et montée de version

La haute disponibilité s'applique à **chaque étage** : capteurs, collecte, passerelle, SIEM, métriques et plan de contrôle GitOps. Un SIEM disponible avec des collecteurs en panne ne voit rien ; des collecteurs disponibles avec un SIEM saturé ne stocke rien ; un plan de contrôle indisponible ne peut pas corriger une règle dangereuse.

| Étage | Mode HA | Point de défaillance | RPO/RTO indicatifs |
|---|---|---|---|
| **Capteurs par nœud** | DaemonSet, redémarrage automatique, sondes eBPF rechargées. | Nœud perdu, noyau incompatible, agent en CrashLoop. | RPO événements local : proche de 0 si file locale ; RTO : recréation du pod. |
| **Collecteurs** | DaemonSet + file disque locale + passerelle multi-réplique. | Saturation disque/mémoire, perte d'un nœud. | RPO selon flush disque (secondes/minutes) ; RTO minutes. |
| **Passerelle OTel** | Plusieurs répliques, équilibrage, backpressure, zone-aware. | Surcharge, panne d'une zone. | RPO : file amont ; RTO : minutes. |
| **SIEM / lac** | Cluster multi-nœuds, réplication, stockage objet versionné. | Corruption d'index, perte de zone. | RPO : selon réplication (minutes) ; RTO : heures à valider. |
| **GitOps** | Dépôt répliqué, contrôleur en HA, sauvegarde des secrets. | Perte du contrôleur ou du dépôt. | RPO : commits répliqués ; RTO : heures. |
| **Métriques** | Prometheus HA ou répliqué + stockage distant. | Perte de la TSDB locale. | RPO : selon stockage distant ; RTO : minutes/heures. |

**Sauvegardes et restauration.** Sauvegardez le dépôt GitOps et ses secrets (chiffrés, hors du cluster), les configurations des contrôleurs, les tableaux de bord, les règles, les exports de politiques et les preuves d'incident. Sauvegarder une politique Kubernetes ne suffit pas si elle n'est pas accompagnée de la version des CRD, de la chart et du noyau cible. Testez la restauration **régulièrement** dans un environnement isolé : une sauvegarde jamais restaurée n'est qu'une hypothèse. Vérifiez que les preuves restaurées restent lisibles, horodatées UTC et hashées.

**Scénarios de DR à rejouer.** Perte d'un nœud de trading, panne d'une zone, saturation du SIEM, corruption d'un index, suppression accidentelle d'un namespace, politique Cilium bloquant tout le cluster, montée de version Falco/Tetragon incompatible avec le noyau, perte du contrôleur GitOps. Pour chacun : détection, décision, contournement, restauration, validation fonctionnelle, communication et post-mortem.

**Montée de version.** Épinglez les versions des charts et des images, lisez les notes de version pour les changements de CRD, de driver eBPF et de format d'événement, testez sur un cluster de lab avec le noyau cible, puis déployez en canari par nœud ou par tenant. Prévoyez un plan de retour arrière avant de toucher la production.

```bash
helm history falco -n falco
kubectl -n falco rollout status ds/falco --timeout=120s
helm history tetragon -n kube-system
kubectl -n kube-system rollout status ds/tetragon --timeout=120s
helm history cilium -n kube-system
kubectl -n kube-system get pods -l k8s-app=cilium -o wide
```

**Lecture pas à pas.** `helm history` montre les révisions et permet de choisir une version antérieure. `rollout status` vérifie que le DaemonSet converge sans boucle de redémarrage ; un rollout « vert » ne prouve pas que les programmes eBPF sont attachés ni que les événements arrivent. Croisez avec `kubectl get pods -o wide`, les logs de démarrage, les métriques de drops et un test positif/négatif sur le canari. `cilium` est souvent déployé avec Helm ou Cilium CLI ; adaptez la commande à votre installation. Un rollback de chart peut être insuffisant si une migration de CRD ou de données a eu lieu : lisez les notes de version et prévoyez la restauration de la configuration, pas seulement de l'image.

> **En production / hedge fund**
> Définissez des RTO/RPO par criticité et faites-les valider par la direction des risques. Maintenez un mode dégradé : file locale chiffrée, journalisation minimale, alerte de perte et canal de communication hors bande. Pendant les heures de marché, les changements de plateforme de sécurité suivent une fenêtre de gel ou une procédure de changement d'urgence testée. Un exercice de DR annuel sans mesure du temps réel de reprise n'est pas une preuve.

## 8.7 Menaces, angles morts et limites

| Menace | Impact | Contre-mesure | Limite résiduelle |
|---|---|---|---|
| **Attaquant privilégié sur un nœud** | Désactive agents, lit secrets, contourne eBPF, attaque noyau. | Nœuds dédiés, admission stricte, moindre privilège, durcissement, détection d'arrêt d'agent, isolation des tenants. | Un attaquant root/noyau peut rester invisible à un capteur hébergé sur le même hôte. |
| **Attaquant dans un conteneur** | Exec suspect, vol de jeton, mouvement latéral, exfiltration. | Falco, Tetragon, Cilium, audit K8s, corrélation, confinement gradué. | Les actions légitimes et les faux positifs exigent une ligne de base. |
| **Événements perdus ou retardés** | Fausse assurance, chronologie incomplète. | Compteurs de drops, heartbeats, files locales, tests de charge, SLO de perte. | Les buffers sont finis et les pannes peuvent être simultanées. |
| **Données sensibles dans les journaux** | Fuite de secrets ou de données clients. | Redaction ciblée, minimisation, chiffrement, accès restreint, rétention courte. | Une redaction trop agressive détruit la preuve ; il faut tester les deux côtés. |
| **Chaîne d'approvisionnement** | Image ou chart compromise, politique malveillante. | Signatures, SBOM, dépôt protégé, revue, versions épinglées, admission. | La compromission d'un mainteneur ou d'une clé de signature reste possible. |
| **Dérive de configuration** | Politique silencieusement désactivée ou élargie. | GitOps, `selfHeal`, alertes de dérive, revue des exceptions, contrôle d'accès au cluster. | Un accès break-glass légitime peut créer une fenêtre de dérive. |
| **Abus de privilèges internes** | Modifications non autorisées, accès aux données d'un autre tenant. | RBAC étroit, séparation des rôles, journal d'audit, double validation, revue trimestrielle. | Les comptes de service partagés restent un risque si mal gouvernés. |
| **Saturation ou coût** | Perte de collecte, page d'astreinte, budget dépassé. | Filtres, agrégation, quotas, backpressure, SLO et revue de coût. | Une menace de déni de service peut précéder l'incident. |

**Ce que la plateforme ne voit pas.** Un flux chiffré de bout en bout sans terminaison TLS n'est pas lisible en L7 ; seul le flux L3/L4, le DNS et les métadonnées sont visibles. Les conteneurs éphémères peuvent disparaître avant l'investigation : la collecte doit être continue et les preuves archivées. Les charges hors Kubernetes, les postes de travail, les services managés et les systèmes non Linux échappent aux sondes eBPF ; ils exigent d'autres sources. Un noyau non supporté, un BTF absent ou une politique trop étroite crée un angle mort qu'il faut documenter, pas masquer.

**Modèle de menace du projet.** Livrez une matrice menaces × actifs × contrôles × preuves × risques résiduels, avec un propriétaire et une décision d'acceptation. Les menaces à traiter en priorité pour un hedge fund sont : vol de clé ou de jeton, exfiltration de données de marché ou clients, compromission d'un moteur d'ordres, modification non autorisée d'une politique de sécurité, désactivation d'un capteur et accès d'un tenant aux données d'un autre tenant.

> **À savoir expliquer**
> Pourquoi un namespace ne suffit pas à isoler deux tenants ; comment le pipeline garantit l'unicité et la traçabilité d'une alerte ; pourquoi la rétention est une décision de risque et de coût ; comment un SLO de perte d'événements complète un SLO de disponibilité ; et pourquoi un capteur sur l'hôte compromis ne peut pas être la seule preuve.

## 8.8 Preuves d'audit pour un hedge fund

Un audit ne demande pas « avez-vous un outil ? » mais « montrez-moi que le contrôle a fonctionné pendant la période, sur les systèmes concernés, et que vous pouvez le prouver ». Le dossier de preuves doit être **complet, horodaté UTC, hashé, à accès restreint, conservé selon la politique et restaurable**.

| Contrôle attendu | Preuve à produire | Source | Fréquence |
|---|---|---|---|
| Inventaire et couverture des actifs | Liste des clusters/nœuds/workloads, agents prêts, politiques appliquées, écarts justifiés. | CMDB/Kubernetes/GitOps | Mensuelle et sur changement. |
| Politique réseau et isolation | Politiques versionnées, tests positif/négatif, verdicts Hubble de refus, revue des exceptions. | Git, CI, Hubble | À chaque changement et trimestrielle. |
| Détection runtime | Règles Falco/Tetragon versionnées, tests positifs/négatifs, alertes réelles, taux de faux positifs. | Git, logs, SIEM | À chaque changement et mensuelle. |
| Réponse à incident | Cas, chronologie UTC, décisions, actions de confinement, communication, post-mortem. | SIEM, journal d'incident, preuves | Par incident et test annuel. |
| Maîtrise des changements | PR approuvées, tests CI, historique GitOps, déploiement canari et rollback. | Git, CI, Argo/Helm | À chaque changement. |
| Intégrité et disponibilité des journaux | Hashes, stockage immuable, contrôle d'accès, tests de restauration, SLO et pertes. | Journal d'audit, object store, Prometheus | Mensuelle et sur test de DR. |
| Gestion des accès | Revue des rôles, MFA, comptes de service, accès break-glass journalisés. | IAM, audit K8s, SIEM | Trimestrielle. |
| Preuves de formation et d'exercice | Participants, scénarios, résultats, actions correctives. | SIRH/registre, rapports de test | Annuelle et à chaque exercice. |

**Chaîne de preuve.** Pour chaque paquet : source, commande ou export, heure UTC, opérateur, hash SHA-256, taille, emplacement d'archive, niveau d'accès et durée de conservation. Les preuves sont écrites dans un stockage immuable ou versionné ; toute copie de travail est identifiée. Les secrets, jetons et données clients sont redacts avant diffusion, mais l'original reste conservé sous contrôle d'accès. Un manifeste de preuve peut ressembler à ceci :

```yaml
incident_id: INC-2026-014
period_utc: "2026-03-01/2026-03-31"
tenant: trading-a
controls:
  - id: runtime-detection
    evidence: evidence/falco-alerts-2026-03.jsonl
    sha256: "remplacer-par-le-hash-calcule"
    source: siem-export
    collected_by: soc-oncall
    collected_at_utc: "2026-04-01T08:12:00Z"
    access: restricted-security
  - id: network-isolation
    evidence: evidence/hubble-dropped-2026-03.jsonl
    sha256: "remplacer-par-le-hash-calcule"
    source: hubble-export
    collected_by: platform-oncall
    collected_at_utc: "2026-04-01T08:20:00Z"
    access: restricted-security
```

```bash
find evidence -type f -print0 | sort -z | xargs -0 sha256sum > evidence/SHA256SUMS
date -u +%Y-%m-%dT%H:%M:%SZ > evidence/collecte_utc.txt
wc -c evidence/* >> evidence/collecte_utc.txt
```

**Lecture pas à pas.** `sha256sum` produit une empreinte vérifiable de chaque fichier ; le manifeste doit être lui-même conservé et idéalement signé. L'horodatage UTC fixe le moment de la collecte, pas le moment de l'événement. La taille aide à détecter une troncature. Vérifiez périodiquement l'intégrité par `sha256sum -c evidence/SHA256SUMS`, et testez la restauration depuis l'archive, pas seulement la lecture du fichier courant. Piège : un export SIEM tronqué ou filtré par la requête de recherche ne remplace pas l'export complet de la période ; documentez la requête et le périmètre.

**DORA/NIS2 et revue de risque.** Reliez chaque contrôle à une exigence ou à un risque interne, sans confondre conformité et sécurité : un contrôle documenté mais non testé ne réduit pas le risque. Préparez un dossier de restitution par exercice ou par trimestre, avec les écarts, les risques acceptés, les actions et leurs échéances. Le comité de risque doit pouvoir lire en une page : couverture, SLO, incidents, pertes, coûts, exceptions et décisions en attente.

## 8.9 Plan de déploiement, rollout et rollback

Le déploiement se fait par **paliers réversibles**, avec des critères de sortie mesurés et un propriétaire par étape. L'ordre recommandé est : observabilité réseau, capteurs en observation seule, corrélation et SIEM, puis confinement et enforcement progressif.

| Phase | Périmètre | Actions | Critères de sortie | Retour arrière |
|---|---|---|---|---|
| **0. Préparation** | Lab + préproduction | Noyaux/BTF, capacités, versions, sauvegardes, runbooks, tests de charge, matrice de tenants. | Tous les prérequis validés, budget capacité et coût approuvé. | Aucun changement en production. |
| **1. Piliers** | Cluster pilote | Cilium + Hubble, RBAC/admission, OTel, SIEM branché, dashboards et alertes de perte. | Flux et refus prouvés, aucun flux légitime coupé, pertes nulles sur sources critiques. | Suppression des politiques réseau en observation, retour à la politique par défaut. |
| **2. Observation** | 1 tenant, 1 nœud canari | Falco et Tetragon en `Post`/alerte seule, règles critiques et tests positifs/négatifs. | Détections attendues, faux positifs qualifiés, CPU/p99 dans le budget. | Désactivation des règles ajoutées, retour à la révision précédente. |
| **3. Corrélation** | Tenant pilote | Normalisation, enrichissement, règles de corrélation, routage, cas et astreinte. | Latence de détection et de notification dans le SLO, déduplication prouvée. | Désactivation des règles de corrélation, conservation des alertes brutes. |
| **4. Généralisation** | Tous tenants, vagues | Extension par namespace/pool, revue des exceptions, montée en charge. | Couverture complète, SLO tenus, coût dans l'enveloppe, aucun incident majeur. | Retrait vague par vague, gel des règles non validées. |
| **5. Enforcement** | Périmètre étroit revu | `Sigkill`/`Override` ou quarantaine Cilium uniquement sur cas validés, double validation. | Tests d'enforcement, rollback testé, preuves et runbooks à jour. | Désactivation immédiate de l'action, retour en observation. |
| **6. Exploitation** | Production | Revues périodiques, exercices, tuning, gestion des exceptions, DR. | SLO et audit revus, actions suivies, risques résiduels acceptés. | Procédure d'incident et de changement standard. |

**Ordre et dépendances.** Installez d'abord les capacités de preuve et de mesure (Cilium/Hubble, OTel, métriques, sauvegardes) avant d'activer des blocages. Les politiques réseau en allow-list doivent être testées en mode observation ou sur un namespace canari avant généralisation. Tetragon et Falco peuvent fonctionner en parallèle ; évitez d'activer deux actions d'enforcement sur le même événement sans coordination. Les règles de corrélation ne doivent pas dépendre d'une seule source sans chemin de repli.

**Critères de rollback.** Prévoyez des déclencheurs objectifs : perte d'événements critique, dépassement du budget de latence ou de CPU, flux métier coupé, erreur de chargement BPF, augmentation incontrôlée des faux positifs, corruption d'événements ou dépendance SIEM indisponible. Le rollback se décide vite et se documente : qui décide, comment, en combien de minutes, quelles preuves conserver. Un retour arrière de politique ne doit pas effacer les journaux déjà collectés : archivez les événements avant de désactiver une source.

```bash
helm history falco -n falco
helm rollback falco 3 -n falco
kubectl -n falco rollout status ds/falco --timeout=120s

kubectl get cnp -A -o yaml > /tmp/cnp-avant-rollback.yaml
kubectl delete cnp quarantine-trading-a -n trading-a --ignore-not-found

# Si Argo CD est utilise
argocd app history policies-prod
argocd app rollback policies-prod 12
argocd app diff policies-prod
```

**Lecture pas à pas.** `helm history` identifie la révision saine ; `helm rollback` restaure les manifests mais vérifiez toujours le DaemonSet et les événements après coup. Conserver les politiques réseau dans un fichier avant modification facilite la comparaison et la restauration. `argocd app rollback` revient à une révision GitOps ; `argocd app diff` montre l'écart restant. Piège : un rollback GitOps peut être annulé par une synchronisation automatique si le commit courant n'est pas corrigé dans le dépôt (« revert » du commit fautif). Testez le rollback en lab et chronométrez-le ; un plan non chronométré n'est pas un plan.

> **En production / hedge fund**
> Planifiez les changements hors séance ou dans une fenêtre validée par le trading, avec un canari sur un nœud non critique. Prévenez le SOC, la plateforme et le trading ; gardez un canal hors bande et un journal de décision UTC. Le rollback est autorisé sans réunion supplémentaire dès qu'un critère objectif est franchi ; la décision est ensuite revue. Ne laissez jamais un enforcement actif sans preuve de test de désactivation.

## 8.10 Énoncé du projet final : Plateforme de détection et réponse

**Contexte.** Une société de gestion multi-stratégies exploite des charges Kubernetes contenant des moteurs de marché, des services de données et des outils de recherche. Elle veut une plateforme runtime commune, isolée par entité, capable de détecter et de contenir une compromission en quelques minutes, de tenir un budget de performance sur les nœuds de trading et de produire des preuves d'audit. Le projet final évalue votre capacité à **concevoir, implémenter et prouver** cette plateforme ; il réutilise les briques des TP 1 à 6 et ne constitue pas un TP supplémentaire.

**Périmètre et contraintes.** Travail individuel ou en binôme, durée indicative 12 à 16 heures hors cours, restitution écrite et démonstration de 10 minutes. Environnement : cluster kind (2 à 3 nœuds) ou lab jetable équivalent, deux tenants (`trading-a`, `research-b`), SIEM local ou stockage d'événements + moteur de recherche simple accepté si les fonctions de corrélation, rétention et preuve sont démontrées. Aucune donnée réelle, aucun secret réel, aucune action destructive hors du cluster de lab. Les versions des composants sont épinglées et documentées.

### Livrables attendus

| Livrable | Contenu minimal | Format |
|---|---|---|
| **L1 : Dossier d'architecture** | Schéma multi-tenant, composants, flux de données, frontières de confiance, modèle de menace, limites, décisions et alternatives écartées. | Markdown/PDF, 4 à 6 pages, schémas ASCII ou images versionnées. |
| **L2 : Dépôt GitOps** | Politiques Cilium, Tetragon, Falco, RBAC/admission, configuration OTel, dashboards, tests et documentation de déploiement. | Dépôt ou archive contenant l'historique des commits. |
| **L3 : Plateforme exécutable** | Déploiement reproductible en une commande documentée, deux tenants isolés, capteurs opérationnels, pipeline vers SIEM/stockage. | Scripts + README + sortie de validation. |
| **L4 : Détection et corrélation** | Au moins trois scénarios de détection multi-sources, règles versionnées, alertes dédupliquées, routage et sévérité. | Règles + captures d'alertes + rapport. |
| **L5 : Réponse et preuves** | Runbooks, scénario d'incident rejoué, chronologie UTC, confinement gradué, collecte hashée et dossier d'audit. | Rapport d'incident + manifeste des preuves. |
| **L6 : Exploitation** | SLO, métriques de perte/couverture/coût, estimation de rétention, plan HA/DR, plan de rollout/rollback testé. | Tableau de bord ou captures + document. |
| **L7 : Soutenance** | Démonstration de 10 minutes : isolation, détection, corrélation, preuve, rollback ; questions du jury. | Slides et démonstration. |

### Architecture attendue

```text
  +------------------- GitOps (source de verite) -------------------+
  | policies/ tests/ observability/ runbooks/  --> CI + approbation  |
  +-------------------------------+----------------------------------+
                                  | reconciliation
  +-------------------------------v----------------------------------+
  | Cluster kind / lab         tenant=trading-a  tenant=research-b    |
  |   Cilium + Hubble        (isolation, verdicts, flux)             |
  |   Tetragon + Falco       (processus, fichiers, reseau, regles)    |
  |   OTel Collector local   (redaction, batch, file de secours)      |
  +-------------------------------+----------------------------------+
                                  | OTLP/HTTP (TLS ou tunnel lab)
  +-------------------------------v----------------------------------+
  | Passerelle / SIEM local       | Prometheus / metriques SLO        |
  | correlation, cas, rétention   | drops, latence, couverture, cout  |
  +-------------------------------+----------------------------------+
                                  |
  +-------------------------------v----------------------------------+
  | Stockage de preuves hashées   | Runbooks + journal de decision    |
  +------------------------------------------------------------------+
```

L'architecture doit montrer **où sont appliquées** les politiques, **où sont stockées** les données, **qui peut y accéder**, **comment un tenant est isolé**, **comment les preuves sont protégées** et **comment le rollback est déclenché**. Une architecture uniquement théorique sans implémentation ni preuve est refusée.

### Scénarios de test obligatoires

| # | Scénario | Attendu | Preuve attendue |
|---|---|---|---|
| **S1** | Isolation de tenants | Un pod de `trading-a` ne peut pas joindre un Service de `research-b` ; le flux légitime intra-tenant fonctionne. | Politique versionnée, test positif et négatif, verdict Hubble `DROPPED`. |
| **S2** | Détection processus suspect | Un shell ou binaire non autorisé dans un pod déclenche Falco et/ou Tetragon en observation. | Événements horodatés UTC, règle et sélecteur étroits, test négatif sur un cas légitime. |
| **S3** | Accès à un secret et corrélation | Lecture d'un jeton ou d'un secret dans le mauvais pod corrélée avec audit K8s et flux réseau ; une alerte priorisée, pas deux doublons. | Alertes brutes + alerte corrélée dédupliquée, clés pod UID/exec_id/fenêtre UTC. |
| **S4** | Confinement sans destruction | Le pod suspect reste `Running`, le réseau est isolé, `curl` échoue et la preuve de refus est exportée. | Politique de quarantaine, verdict Hubble, fichiers collectés et hashés avant action. |
| **S5** | Perte et reprise de collecte | Une rafale ou l'arrêt du SIEM ne provoque pas de perte silencieuse ; reprise de l'export et compteurs visibles. | Injection de charge, métriques de drops/file, alerte de perte ou de reprise. |
| **S6** | Dérive et rollback | Une modification manuelle d'une politique est détectée ou corrigée ; un retour à la révision précédente est chronométré et validé. | Alerte ou historique de dérive, diff GitOps, preuve de rollback et test après retour. |
| **S7** | Accès et preuve d'audit | Un compte non autorisé ne peut pas lire les preuves ; un auditeur accède au dossier, vérifie les hashes et restaure un échantillon. | Journal d'accès, manifeste de preuves, `sha256sum -c` réussi. |
| **S8** | Menace hors périmètre | Un scenario non couvert (flux chiffré de bout en bout, nœud compromis ou charge hors cluster) est identifié avec un angle mort et une mitigation. | Analyse de limite dans le dossier de menace, pas de fausse promesse. |

### Barème et critères d'évaluation

| Axe | Points | Critères de réussite | Signaux d'échec |
|---|---|---|---|
| **Architecture et multi-tenant** | 15 | Schéma complet, frontières de confiance, isolation démontrée, données par tenant, pas de promesse irréaliste. | Un seul namespace par tenant présenté comme isolation complète ; pas de modèle de menace. |
| **Politiques as code et GitOps** | 15 | Tout est versionné, revu, testé ; pas de secret en clair ; dérive et rollback démontrés. | Commandes manuelles non reproductibles ; politiques sans tests ; exceptions permanentes. |
| **Pipeline et corrélation** | 15 | Normalisation UTC, redaction, déduplication, enrichissement, sévérité et routage documentés ; schéma testé. | Empilement d'outils sans corrélation ; doublons comptés comme confirmations ; noms de pods utilisés comme clés. |
| **Détection, réponse et preuves** | 20 | Scénarios S2 à S4 fonctionnels, collecte avant destruction, confinement gradué, runbook, hashes et chronologie UTC. | Suppression du pod avant collecte ; confinement non prouvé ; preuves sans source ni hash. |
| **SLO, performance et coût** | 10 | SLO mesurés, métriques de pertes/couverture, budget CPU/latence, estimation de coût et rétention argumentée. | Aucune mesure de perte ; coût non chiffré ; rétention illimitée ou non justifiée. |
| **HA, DR, menaces et limites** | 10 | Scénarios de panne, RPO/RTO, sauvegarde/restauration testée, limites et risques résiduels expliqués. | « Kubernetes est HA » sans preuve ; angles morts ignorés. |
| **Soutenance et démonstration** | 10 | Démonstration claire, reproductible, réponses précises, propriétaire et prochaine étape identifiés. | Démonstration dépendant de l'état caché du cluster ; aucune preuve en direct. |
| **Documentation et reproductibilité** | 5 | Un tiers relance le lab, lit les résultats et retrouve les preuves ; nettoyage documenté. | README incomplet ; versions non épinglées ; ressources orphelines. |
| **Total** | **100** | **Seuil de validation : 70/100**, avec les axes « détection, réponse et preuves » et « architecture/multi-tenant » réussis. | Note inférieure au seuil ou absence de scénario de preuve. |

**Critères transverses.** Le jury valorise la clarté des décisions et la capacité à dire ce que la plateforme **ne couvre pas**. Aucun point n'est accordé pour un outil installé sans test ni preuve. Une démonstration qui détruit des preuves, partage des secrets ou applique un enforcement sans ciblage étroit peut entraîner l'invalidation du projet. Le rendu final précise le rôle de chacun en binôme et la répartition des contributions.

## 8.11 Quiz

1. Pourquoi un namespace Kubernetes ne constitue-t-il pas à lui seul une frontière de sécurité multi-tenant, et quelles couches complètent l'isolation ?
2. Comment garantissez-vous qu'une alerte Falco et un événement Tetragon portant sur la même action ne sont pas comptés comme deux faits indépendants dans le SIEM ?
3. Quels critères vous conduisent à conserver un événement 7 jours, 1 an ou plusieurs années, et comment justifiez-vous le coût correspondant ?
4. Proposez trois SLO mesurables pour la plateforme et indiquez ce qui déclenche une action si leur budget d'erreur est consommé.
5. Décrivez un plan de rollback en cas de politique Cilium coupant un flux légitime en production, en précisant les preuves à conserver et le délai cible.

<details><summary>Réponses</summary>

1. Un namespace isole des ressources Kubernetes, mais les nœuds, les DaemonSets, le trafic et les identités restent partagés ; un pod privilégié ou un accès au nœud voit l'hôte. L'isolation exige RBAC étroit, admission (Pod Security, politiques), politiques réseau Cilium allow-list et chiffrement, séparation des ServiceAccounts et secrets, filtrage des données par tenant dans le pipeline OTel et accès restreints au SIEM, voire des pools de nœuds dédiés pour les charges les plus sensibles.
2. En normalisant les événements avec une clé de déduplication (règle, pod UID, processus/`exec_id`, fenêtre UTC) et en conservant la source de chaque preuve. L'alerte corrélée cite les deux événements comme deux captures du même fait, pas comme deux comportements distincts ; un événement sans source traçable est écarté ou marqué comme non attribué.
3. La rétention dépend de la valeur de preuve et des obligations : les événements volumineux et banals restent chauds peu de temps (7 à 30 jours) car leur valeur décroît vite ; les événements critiques et alertes sont conservés 90 jours à quelques années ; les preuves d'incident et pièces comptables ou réglementaires suivent la politique légale (souvent plusieurs années) dans une archive immuable. Le coût se justifie par la classe de données, le risque de non-conservation, la fréquence d'accès et l'utilisation d'un stockage froid ou immuable pour les longues durées.
4. Par exemple : disponibilité de collecte ≥ 99,9 % (heartbeat par source), perte d'événements critiques < 0,01 % (compteur émis/reçu), latence de détection critique p99 < 60 s. Une alerte de budget ou un dépassement du seuil déclenche une page, une revue de capacité (buffers, files, CPU, SIEM) et le gel des règles non critiques ; la cause et l'action sont consignées dans le journal UTC. Un SLO de couverture (agents prêts sur nœuds attendus) complète le dispositif.
5. Détecter via Hubble/alertes et confirmer le flux coupé ; prévenir l'astreinte et le trading ; restaurer immédiatement la politique précédente depuis Git (revert du commit fautif ou rollback GitOps), sans supprimer les journaux. Vérifier les flux avec un test positif, contrôler les verdicts Hubble, archiver les événements et la politique ayant causé l'incident, puis documenter la décision en UTC. Délai cible : quelques minutes en heures de marché, avec critère de déclenchement objectif et sans réunion supplémentaire ; un test de rollback est rejoué en lab avant de réappliquer une politique corrigée.

</details>
<!-- DETAIL:FIN -->
