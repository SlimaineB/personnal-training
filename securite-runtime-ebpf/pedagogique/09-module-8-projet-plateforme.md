# Module 8 — Projet : plateforme de détection et réponse

> [← Module 7](08-module-7-performance-production.md) · [Index](README.md) · [Examen final →](10-examen-final.md)

## 📖 Leçon du jour

Tu as les briques (eBPF, Falco, Tetragon, Cilium/Hubble, corrélation, performance) : il reste à les assembler en une **plateforme multi-tenant** exploitable, mesurable et opposable. Tu vas concevoir l'architecture, la gouverner par GitOps, la mesurer par des SLO et produire le dossier de projet (12 à 16 h hors cours, démonstration de 10 minutes). Aucun TP supplémentaire : tu réutilises les six TP déjà réalisés.

## 🏭 L'analogie du prof : l'aéroport à plusieurs terminaux

Plusieurs compagnies partagent les caméras, le contrôle d'accès et les secours. Les politiques as code sont le règlement ; le SIEM est la salle de supervision ; les preuves d'audit sont les enregistrements réglementaires. Un terminal mal isolé contamine tous les vols, et une caméra éteinte ne doit jamais s'afficher « verte ». Pour un hedge fund : détecter une compromission de moteur d'ordres ou de clé courtier **en minutes**, sans jitter, sans mélange entre deux fonds, avec un dossier défendable devant la direction des risques.

## 8.1 Architecture multi-tenant et frontières de confiance

📐 **[Schéma : architecture cible de la plateforme multi-tenant](diagrams/plateforme-multi-tenant.svg)**

```mermaid
flowchart TD
    G["GitOps : politiques, tests, signatures"] -->|"réconciliation"| C["Cluster Kubernetes partagé"]
    subgraph C["Cluster partagé : trading-a et research-b"]
        CIL["Cilium : datapath, identités, politiques"]
        HUB["Hubble : flux, verdicts, DNS"]
        TET["Tetragon : exec, fichiers, réseau"]
        FAL["Falco : règles comportementales"]
        OTC["OTel Collector DaemonSet : file, redaction"]
    end
    C --> GW["Passerelle OTel par zone : auth, tenant_id, quotas"]
    GW --> SIEM["SIEM / lac : corrélation, cas, preuves"]
    GW --> PROM["Prometheus : SLO, drops, coût"]
    SIEM --> RESP["Réponse : runbooks, quarantaine, break-glass"]
```

| Composant | Rôle | Défaillance principale |
|---|---|---|
| **Cilium** | Identités, politiques L3/L4/L7/DNS, chiffrement, isolation | Politique trop large, `kubeProxyReplacement` mal configuré |
| **Hubble** | Verdicts, flux, DNS, L7, preuves de refus | Relay indisponible, rétention courte |
| **Tetragon** | Processus, fichiers, capacités, actions noyau | Sélecteur trop large, `Sigkill` involontaire |
| **Falco** | Règles comportementales, exceptions, alertes | Sonde inactive, exception trop large, buffer saturé |
| **OTel Collector** | Réception, redaction, batch, file locale, export | Mémoire saturée, disque plein, perte silencieuse |
| **SIEM / lac** | Corrélation, cas, rétention, preuves | Coût, lenteur, accès tenants mal séparés |
| **GitOps** | Source de vérité, revue, réconciliation, rollback | Dérive manuelle, secret en clair, sync non testée |

**Frontières de confiance.** Un namespace isole des ressources, pas les nœuds : les DaemonSets eBPF sont des composants **de confiance partagés** qui voient l'hôte entier. Deux fonds ne partagent ni ServiceAccount, ni namespace de production, ni clé de chiffrement, ni routes par défaut. Les labels `tenant` sont posés **à l'admission** et propagés dans les événements ; politiques Cilium et accès SIEM s'appuient sur eux, pas sur une convention de nommage. Un attaquant avec `CAP_SYS_ADMIN` ou un accès au nœud observe l'hôte : isole les charges sensibles sur des nœuds dédiés et protège les DaemonSets.

Une politique type combine `pod-security.kubernetes.io/enforce: restricted` sur le namespace et une `CiliumNetworkPolicy` en allow-list (`endpointSelector: {}`) qui n'autorise, par défaut, que l'intra-tenant sélectionné par labels, l'API Kubernetes et les services nécessaires. `fromEndpoints`/`toEndpoints` filtrent par labels, pas par IP.

> ⚠️ **Piège** : un pod `Running` et un DaemonSet `1/1` ne garantissent ni la détection ni l'absence de pertes. Vérifie `kubectl get ns --show-labels`, `kubectl get cnp -A`, `hubble observe --namespace trading-a --last 50`, `cilium status`, `kubectl get tracingpolicy` et les logs Falco. Teste un **flux légitime** avant l'enforcement.

> 🏦 **En production** : matrice de tenancy explicite (entités, données, réseaux, exploitation, rétention, accès SIEM). Prouve l'isolation par un test positif (intra-tenant passe) et un test négatif (inter-tenant refusé, verdict Hubble à l'appui). Jamais de clé de chiffrement de journaux partagée entre deux entités réglementées.

## 8.2 Politiques as code et GitOps

Le dépôt versionne tout ce qui modifie la sécurité ou la visibilité : politiques Cilium, `TracingPolicy`, règles Falco, exceptions, RBAC, quotas, configuration OTel, dashboards. Les secrets n'y sont jamais en clair : référencés via un gestionnaire de secrets et une identité de workload.

| Étape | Contrôle | Preuve |
|---|---|---|
| Revue | Deux relecteurs dont un sécurité, propriétaire par chemin | PR approuvée, commits liés |
| Validation statique | `kubectl apply --dry-run=server`, `helm template`, lint YAML, **signature** des artefacts | Sortie CI verte attachée |
| Tests | Cluster éphémère : positif, négatif, non-régression | Rapport, événements UTC |
| Admission | Refus pods privilégiés, `hostPath`, capacités dangereuses, images non approuvées | Événement de refus, règle versionnée |
| Déploiement | Vagues lab → canari → pilote → général ; approbation manuelle pour l'enforcement | Historique GitOps, diff, opérateur, UTC |
| Observation | Dérive, échecs de réconciliation, volume, faux positifs | Dashboard et alerte de dérive |

Argo CD réconcilie le dépôt (`prune: true`, `selfHeal: true`), mais `targetRevision` doit être un commit épinglé ou une branche protégée, jamais une branche personnelle. `selfHeal` corrige une modification manuelle **sans remplacer l'alerte de dérive** : une correction silencieuse peut masquer une intrusion. L'enforcement Tetragon, les règles Falco bloquantes et les politiques de refus exigent une approbation explicite et un mode observation préalable. Contrôles locaux avant revue : `kubectl apply --dry-run=server`, `helm template`, `kubectl diff`. Le dry-run vérifie le schéma, pas le comportement réseau : les tests positifs/négatifs tournent sur un cluster éphémère.

Chaque règle a un test **positif** (déclenche), un test **négatif** (cas légitime silencieux) et un test de non-régression si elle remplace une règle existante. Une exception est versionnée avec propriétaire, justification, date d'expiration et périmètre étroit (binaire, image, namespace, parent) : **sans expiration, c'est un angle mort permanent**. Un `kubectl apply` manuel rend le dépôt obsolète, la dérive inauditable, et le prochain `selfHeal` annule le correctif : toute urgence passe par un **break-glass journalisé**, puis une régularisation dans Git.

## 8.3 Pipeline de collecte, normalisation et corrélation

```mermaid
flowchart LR
    F["Falco"] --> OTC["OTel Collector nœud : file, redaction, batch"]
    T["Tetragon"] --> OTC
    H["Hubble"] --> OTC
    A["Audit Kubernetes"] --> OTC
    OTC -->|"OTLP/HTTP"| GW["Passerelle OTel : tenant_id, quotas"]
    GW --> SIEM["SIEM : corrélation, déduplication, cas"]
    GW --> OBJ["Stockage objet : preuves brutes, rejeu"]
    SIEM --> OBJ
```

Règle d'or : **l'événement brut est conservé dans le lac ; l'alerte est une vue dérivée et rejouable.** Chaque événement normalisé porte `time` UTC ISO 8601, `tenant`, `cluster`, `namespace`, `pod_uid`, `container`, `node`, `process` ou `exec_id`, `source`, `severity`, `rule_id`, `raw_ref`. L'IP et le nom de pod sont **secondaires** (ils se recyclent) ; les clés de jointure stables sont pod UID, container ID, `exec_id` et identifiant cgroup.

Le collecteur local applique `memory_limiter` (exemple `limit_mib: 512`, `spike_limit_mib: 128`), enrichit `tenant` depuis les labels, redacte les attributs sensibles, batche (`send_batch_size: 2000`, `timeout: 5s`) et exporte en OTLP/HTTP vers la passerelle **plus** une file locale de secours. La redaction doit être revue : certains arguments sont utiles à l'enquête ; documente ce qui n'est jamais collecté. La file locale n'est pas une sauvegarde : surveille l'espace disque et la rotation.

| Corrélation | Signaux | Fenêtre | Décision |
|---|---|---|---|
| Shell suspect + sortie | Falco shell, Tetragon `execve`, Hubble sortant | 2 min | Alerte haute : parent, utilisateur, destination, image |
| Vol de jeton | Audit `get secrets`, Tetragon token, Hubble appel inhabituel | 5 min | Critique si le pod n'est pas une source légitime |
| Mouvement latéral | Hubble flux interne nouveau, Tetragon exec, audit RBAC | 10 min | Ligne de base et identité, pas l'IP seule |
| Exfiltration | Hubble DNS/HTTP, volume sortant, Tetragon secrets | 15 min | Critique, confinement graduel après collecte |
| Bruit ou test | Même règle, pod d'exploitation connu, maintenance | Selon fenêtre | Exception étroite et expirante |

**Déduplication.** Une même action vue par Falco et Tetragon = deux événements bruts, **une seule alerte corrélée avec deux preuves**. Clé stable : règle, pod UID, processus, fenêtre UTC. Score de risque : confiance de la source, gravité de la règle, sensibilité de l'actif, comportement de l'identité. Routage : critique = page immédiate + canal hors bande ; haute = ticket prioritaire ; moyenne = revue quotidienne ; basse = agrégat. **Une alerte sans propriétaire n'existe pas.** Les faux positifs se traitent par exception étroite et expirante ou tuning de règle, jamais par suppression silencieuse.

Surveille `otelcol_receiver_accepted_log_records`, `otelcol_exporter_sent_log_records`, `otelcol_exporter_send_failed_log_records` et `otelcol_exporter_queue_size` (noms variables selon les versions). Une file qui grandit avec un taux d'échec non nul annonce une perte. Ne confonds pas « aucune alerte » et « aucun événement » : interroge le volume par source et le **heartbeat** des capteurs. Un pipeline qui tombe pendant une séance de marché est un incident : ajoute un **dead man's switch** par source critique, un plafond de débit par tenant et un chemin de secours local chiffré ; les événements critiques ne sont jamais échantillonnés à la baisse sans décision signée.

## 8.4 Rétention, coûts et conformité

La rétention se décide par **classe de données**.

| Classe | Rétention indicative | Stockage | Accès |
|---|---|---|---|
| Preuve d'incident | Politique légale (DORA/NIS2), souvent plusieurs années | WORM + copie hors site | Sécurité, juridique, risques |
| Alertes et cas SIEM | 1 à 3 ans | SIEM chaud puis archive | Sécurité, audit |
| Événements critiques (exec, secrets, refus, changements) | 90 jours à 1 an | Chaud 7 à 30 j, froid ensuite | Sécurité + tenant filtré |
| Événements volumineux (flux, appels banals, métriques) | 7 à 30 jours | Agrégats, échantillons | Exploitation |
| Métriques et SLO | 13 mois | TSDB avec downsampling | Plateforme, SRE, sécurité |

**Chiffres.** Volume brut/jour = débit × taille moyenne × 86 400. Le cours donne 5 000 événements/s × 800 octets ≈ **345 Go/jour** avant indexation et réplication. Avec 3× de réplication et 30 jours chauds, le stockage explose : la réponse est de **filtrer au bon endroit** (noyau, règle, collecteur), agréger, séparer les classes et archiver compressé. Le coût mensuel additionne ingestion, stockage (prix/Go/mois × durée), requêtes/CPU SIEM et egress/archive/restauration. Leviers : filtrer le bruyant, agréger, réduire la rétention chaude du volumineux, froid compressé, échantillonner **uniquement** le non-critique avec accord écrit, supprimer les règles sans action. Ne coupe jamais les sources critiques pour tenir un budget : c'est un risque, pas une économie.

**Conformité.** Pour DORA et NIS2, documente finalité, base légale, durée, accès, sous-traitants, transferts, intégrité et restauration. Pour les données personnelles : minimisation, redaction, durée. La conformité se prouve par des captures de configuration, des journaux d'accès, des tests de restauration et des revues périodiques ; fais valider les durées par le juridique.

## 8.5 SLO, métriques et santé des capteurs

Un SLO de sécurité mesure ce que le métier attend : **détecter, alerter et prouver**.

| SLO | SLI | Cible indicative | Si budget épuisé |
|---|---|---|---|
| Disponibilité de collecte | Sources critiques qui livrent (heartbeat) | 99,9 %/mois | Page, mode dégradé, revue de capacité |
| Perte d'événements critiques | Reçus / émis (canari, compteur noyau) | < 0,01 %, alerte sur toute perte | Réduire filtres, augmenter capacité, geler le non-critique |
| Latence de détection | Événement → alerte SIEM, p99 | < 60 s critique, < 5 min haute | Backlog, file, export, indexation |
| Latence de notification | Alerte → page/ticket, p99 | < 2 min critique | Routage, intégrations, canal hors bande |
| Fraîcheur des politiques | Commit approuvé → application | < 15 min | Alerte dérive, corriger le contrôleur |
| Faux positifs | Part des alertes haute gravité | < 20 %, tendance stable | Tuning, exception étroite, revue |
| Disponibilité SIEM | Requêtes et ingestion | 99,9 % heures de marché | Bascule, cache local, communication |

Surveille par nœud et par tenant : CPU/mémoire des agents, événements/s, drops, ring buffer, file OTel, latence et échec d'export, espace disque, erreurs de chargement BPF, règles chargées, dérive GitOps, âge de la dernière preuve de test. Ajoute la **couverture** : nœuds avec agent prêt / attendus, workloads couverts par politique réseau / total, namespaces avec règle Falco active / total.

```promql
sum(rate(falco_events_total[5m])) by (namespace)
sum(rate(falco_events_dropped_total[5m])) by (node)
sum(otelcol_exporter_send_failed_log_records[5m]) by (exporter)
kube_daemonset_status_number_ready{daemonset="falco"} / kube_daemonset_status_desired_number_scheduled{daemonset="falco"}
```

Vérifie `/metrics` avant d'écrire une alerte. Une couverture de 90 % signifie que **10 % des nœuds ou cibles sont aveugles**. Une alerte sur `rate(...)` peut rater un événement unique : complète par un compteur cumulatif. Trois dashboards : « direction » (SLO, budget, couverture, coût), « plateforme » (agents, drops, files, versions, dérives), « SOC » (volumes, alertes par règle/tenant, triage, faux positifs). Chaque alerte référence un runbook.

## 8.6 HA, DR et montées de version

La haute disponibilité s'applique à **chaque étage** : un SIEM disponible avec des collecteurs en panne ne voit rien ; un GitOps indisponible ne peut pas corriger une règle dangereuse.

| Étage | Mode HA | RPO/RTO indicatifs |
|---|---|---|
| Capteurs par nœud | DaemonSet, redémarrage, sondes rechargées | RPO ≈ 0 si file locale ; RTO recréation |
| Collecteurs | DaemonSet + file disque + passerelle multi-réplique | RPO selon flush (s/min) ; RTO minutes |
| Passerelle OTel | Répliques, équilibrage, backpressure, zone-aware | RPO file amont ; RTO minutes |
| SIEM / lac | Cluster multi-nœuds, réplication, objet versionné | RPO minutes ; RTO heures à valider |
| GitOps | Dépôt répliqué, contrôleur HA, secrets sauvegardés | RPO commits répliqués ; RTO heures |
| Métriques | Prometheus HA + stockage distant | RPO stockage distant ; RTO minutes/heures |

**Sauvegarde et restauration.** Sauvegarde dépôt GitOps et secrets (chiffrés, hors cluster), configurations, dashboards, règles, exports de politiques et preuves. Une politique ne suffit pas sans la version des CRD, de la chart et du noyau cible. Teste la restauration en environnement isolé : **une sauvegarde jamais restaurée n'est qu'une hypothèse**. Vérifie que les preuves restaurées restent lisibles, horodatées UTC et hashées.

Scénarios de DR à rejouer : perte d'un nœud de trading, panne de zone, saturation SIEM, corruption d'index, suppression d'un namespace, politique Cilium bloquant tout, version incompatible avec le noyau, perte du contrôleur GitOps. Pour chacun : détection, décision, contournement, restauration, validation, communication, post-mortem.

**Montée de version.** Épingle charts et images, lis les notes (CRD, driver eBPF, format d'événement), teste en lab avec le noyau cible, puis canari par nœud ou par tenant. Prépare le retour arrière avant de toucher la production (`helm history`, `helm rollback`, `kubectl rollout status ds/...`). Un rollout « vert » ne prouve pas que les programmes eBPF sont attachés ni que les événements arrivent : croise logs, métriques de drops et test positif/négatif sur le canari. Un rollback de chart peut être insuffisant après migration de CRD.

> 🏦 **En production** : RTO/RPO validés par la direction des risques, mode dégradé (file locale chiffrée, alerte de perte, canal hors bande), gel des changements ou procédure d'urgence testée pendant les heures de marché. Un exercice de DR sans mesure du temps réel de reprise n'est pas une preuve.

## 8.7 Menaces, angles morts et preuves d'audit

| Menace | Contre-mesure | Limite résiduelle |
|---|---|---|
| Attaquant privilégié sur un nœud | Nœuds dédiés, admission, moindre privilège, détection d'arrêt d'agent | Un root/noyau peut rester invisible au capteur local |
| Attaquant dans un conteneur | Falco, Tetragon, Cilium, audit, corrélation, confinement gradué | Ligne de base nécessaire, faux positifs |
| Événements perdus ou retardés | Drops, heartbeats, files, tests de charge, SLO de perte | Buffers finis, pannes simultanées |
| Données sensibles dans les logs | Redaction ciblée, minimisation, chiffrement, accès restreint | Une redaction trop agressive détruit la preuve |
| Chaîne d'approvisionnement | Signatures, SBOM, dépôt protégé, versions épinglées | Compromission d'un mainteneur ou d'une clé |
| Dérive de configuration | GitOps, `selfHeal`, alerte, revue des exceptions | Fenêtre de dérive via break-glass |
| Abus de privilèges internes | RBAC étroit, séparation des rôles, audit, double validation | Comptes de service partagés |
| Saturation ou coût | Filtres, agrégation, quotas, backpressure, SLO | Un déni de service peut précéder l'incident |

**Angles morts.** Un flux chiffré de bout en bout sans terminaison TLS n'est pas lisible en L7 (restent L3/L4, DNS, métadonnées). Les conteneurs éphémères disparaissent avant l'enquête : collecte continue et preuves archivées. Les charges hors Kubernetes, postes de travail, services managés et systèmes non Linux échappent aux sondes eBPF. Un noyau non supporté, un BTF absent ou une politique trop étroite crée un angle mort à **documenter, pas à masquer**. Livre une matrice menaces × actifs × contrôles × preuves × risques résiduels avec propriétaire et acceptation.

**Preuves pour un hedge fund.** L'auditeur demande : « montrez-moi que le contrôle a fonctionné pendant la période, sur les systèmes concernés ». Le dossier doit être complet, horodaté UTC, hashé, à accès restreint, conservé selon la politique et **restaurable**.

| Contrôle | Preuve | Source | Fréquence |
|---|---|---|---|
| Inventaire et couverture | Agents prêts, politiques, écarts justifiés | CMDB/K8s/GitOps | Mensuelle, sur changement |
| Isolation réseau | Politiques, tests positif/négatif, verdicts Hubble | Git, CI, Hubble | À chaque changement, trimestrielle |
| Détection runtime | Règles, exceptions, alertes réelles, taux de FP | Git, logs, SIEM | À chaque changement, mensuelle |
| Réponse à incident | Cas, chronologie UTC, décisions, post-mortem | SIEM, journal, preuves | Par incident, test annuel |
| Maîtrise des changements | PR, tests CI, historique GitOps, canari, rollback | Git, CI, Argo/Helm | À chaque changement |
| Intégrité des journaux | Hashes, stockage immuable, accès, restauration, SLO | Audit, object store, Prometheus | Mensuelle, test DR |
| Gestion des accès | Rôles, MFA, comptes de service, break-glass | IAM, audit K8s, SIEM | Trimestrielle |
| Formation et exercices | Participants, scénarios, résultats, actions | Registre, rapports | Annuelle, chaque exercice |

**Chaîne de preuve.** Chaque paquet porte source, commande ou export, heure UTC, opérateur, hash SHA-256, taille, emplacement d'archive, niveau d'accès et durée. Stockage immuable ou versionné ; copie de travail identifiée ; original conservé sous contrôle d'accès même si la diffusion est redactée. Un manifeste porte `incident_id`, `period_utc`, `tenant`, puis par contrôle `evidence`, `sha256`, `source`, `collected_by`, `collected_at_utc`, `access`. On le produit avec `sha256sum` sur chaque fichier, un horodatage UTC et la taille (`wc -c`), puis on vérifie par `sha256sum -c`. Le manifeste doit lui-même être conservé et idéalement signé. L'horodatage UTC fixe le **moment de la collecte**, pas celui de l'événement ; la taille détecte une troncature. Teste la restauration depuis l'archive. Un export SIEM filtré par la requête ne remplace pas l'export complet de la période : documente la requête et le périmètre. Un contrôle documenté mais non testé ne réduit pas le risque.

## 8.8 Plan de déploiement, rollout et rollback

Paliers réversibles, critères de sortie mesurés, propriétaire par étape : observabilité réseau, capteurs en observation, corrélation/SIEM, puis confinement et enforcement progressif.

| Phase | Périmètre | Critères de sortie | Retour arrière |
|---|---|---|---|
| 0. Préparation | Lab + préprod | Noyaux/BTF, versions, sauvegardes, runbooks, tests de charge, matrice tenants, budget | Aucun changement prod |
| 1. Piliers | Cluster pilote | Cilium + Hubble, RBAC/admission, OTel, SIEM, dashboards, alertes de perte | Retrait des politiques en observation |
| 2. Observation | 1 tenant, 1 nœud canari | Falco/Tetragon en `Post`/alerte seule ; détections attendues, FP qualifiés, CPU/p99 dans le budget | Règles ajoutées désactivées, révision précédente |
| 3. Corrélation | Tenant pilote | Normalisation, corrélation, routage, cas, astreinte ; latences dans le SLO | Règles de corrélation désactivées, alertes brutes conservées |
| 4. Généralisation | Tous tenants, par vagues | Couverture complète, SLO tenus, coût dans l'enveloppe | Retrait vague par vague, règles non validées gelées |
| 5. Enforcement | Périmètre étroit revu | `Sigkill`/`Override` ou quarantaine Cilium sur cas validés, double validation, rollback testé | Désactivation immédiate, retour en observation |
| 6. Exploitation | Production | Revues, exercices, tuning, exceptions, DR | Procédure standard |

Déclencheurs objectifs de rollback : perte critique d'événements, dépassement du budget latence/CPU, flux métier coupé, erreur de chargement BPF, explosion des faux positifs, corruption d'événements, SIEM indisponible. Le rollback se décide vite et se documente : qui, comment, en combien de minutes, quelles preuves conserver. Un retour arrière **n'efface pas** les journaux déjà collectés : archive-les avant de désactiver une source. Outils : `helm history`/`helm rollback`, `kubectl rollout status`, `kubectl get cnp -A -o yaml` avant retrait, `argocd app history|rollback|diff`.

> ⚠️ **Piège** : un rollback GitOps peut être annulé par la synchronisation automatique si le commit fautif n'est pas corrigé dans le dépôt (revert). Teste le rollback en lab et **chronomètre-le** : un plan non chronométré n'est pas un plan. Change hors séance ou dans une fenêtre validée par le trading, canari non critique, SOC et plateforme prévenus, canal hors bande et journal de décision UTC.

## 8.9 Le projet final : énoncé, livrables, scénarios et barème

**Contexte.** Une société de gestion multi-stratégies exploite des moteurs de marché, services de données et outils de recherche sur Kubernetes. Elle veut une plateforme runtime commune, isolée par entité, détectant et contenant une compromission en quelques minutes, tenant un budget de performance sur les nœuds de trading et produisant des preuves d'audit.

**Contraintes.** Individuel ou binôme, **12 à 16 h hors cours**, restitution écrite et démonstration de **10 minutes**. Cluster kind (2 à 3 nœuds) ou lab jetable, deux tenants (`trading-a`, `research-b`), SIEM local ou stockage + moteur de recherche simple accepté si corrélation, rétention et preuve sont démontrées. Aucune donnée réelle, aucun secret réel, aucune action destructive hors du lab. Versions épinglées et documentées.

| Livrable | Contenu minimal | Format |
|---|---|---|
| **L1 — Architecture** | Schéma multi-tenant, composants, flux, frontières, modèle de menace, limites, alternatives écartées | Markdown/PDF, 4 à 6 pages |
| **L2 — Dépôt GitOps** | Cilium, Tetragon, Falco, RBAC/admission, OTel, dashboards, tests, déploiement | Dépôt ou archive avec historique |
| **L3 — Plateforme exécutable** | Déploiement en une commande, deux tenants isolés, capteurs, pipeline vers SIEM | Scripts, README, sortie de validation |
| **L4 — Détection et corrélation** | ≥ 3 scénarios multi-sources, règles versionnées, alertes dédupliquées, routage, sévérité | Règles, captures, rapport |
| **L5 — Réponse et preuves** | Runbooks, incident rejoué, chronologie UTC, confinement gradué, collecte hashée, dossier d'audit | Rapport, manifeste des preuves |
| **L6 — Exploitation** | SLO, pertes/couverture/coût, rétention, plan HA/DR, rollout/rollback testé | Dashboards ou captures, document |
| **L7 — Soutenance** | Démo de 10 min : isolation, détection, corrélation, preuve, rollback | Slides et démonstration |

L'architecture attendue montre ce qui est **appliqué** (Cilium, Tetragon, Falco), **stocké** (SIEM, lac, preuves), **qui accède** (RBAC, SIEM), **comment un tenant est isolé**, **comment les preuves sont protégées** et **comment le rollback est déclenché** : GitOps → cluster kind (capteurs + OTel local) → passerelle/SIEM local + Prometheus → stockage hashé + runbooks. Une architecture théorique sans implémentation ni preuve est refusée.

| # | Scénario | Attendu / preuve |
|---|---|---|
| **S1** | Isolation de tenants | Un pod de `trading-a` ne joint pas un Service de `research-b` ; intra-tenant fonctionne. Politique versionnée, tests positif/négatif, verdict Hubble `DROPPED`. |
| **S2** | Processus suspect | Shell/binaire non autorisé déclenche Falco et/ou Tetragon en observation. Événements UTC, sélecteur étroit, test négatif légitime. |
| **S3** | Accès secret et corrélation | Lecture de jeton/secret corrélée avec audit K8s et flux réseau ; une alerte priorisée, pas deux doublons. Clés pod UID/`exec_id`/fenêtre UTC. |
| **S4** | Confinement sans destruction | Pod `Running`, réseau isolé, `curl` échoue, preuve de refus ; fichiers collectés et hashés avant action. |
| **S5** | Perte et reprise | Rafale ou arrêt du SIEM sans perte silencieuse ; reprise de l'export, compteurs visibles. Injection de charge, métriques drops/file, alerte. |
| **S6** | Dérive et rollback | Modification manuelle détectée ou corrigée ; retour à la révision précédente chronométré et validé. Alerte, diff GitOps, test après retour. |
| **S7** | Accès et preuve d'audit | Compte non autorisé ne lit pas les preuves ; l'auditeur vérifie les hashes et restaure un échantillon. Journal d'accès, manifeste, `sha256sum -c` réussi. |
| **S8** | Menace hors périmètre | Scénario non couvert (TLS de bout en bout, nœud compromis, hors cluster) identifié avec angle mort et mitigation. |

**Barème (100 points, seuil 70/100, axes architecture et détection/réponse/preuves réussis).**

| Axe | Pts | Critères de réussite | Signaux d'échec |
|---|---|---|---|
| Architecture et multi-tenant | 15 | Schéma complet, frontières, isolation démontrée, données par tenant | Un namespace = isolation ; pas de modèle de menace |
| Politiques as code et GitOps | 15 | Tout versionné, revu, testé ; pas de secret en clair ; dérive et rollback | Manuels non reproductibles, règles sans tests, exceptions permanentes |
| Pipeline et corrélation | 15 | UTC, redaction, déduplication, enrichissement, routage, schéma testé | Outils empilés, doublons comptés, noms de pods comme clés |
| Détection, réponse et preuves | 20 | S2–S4 fonctionnels, collecte avant destruction, confinement gradué, runbook, hashes, UTC | Pod supprimé avant collecte, confinement non prouvé, preuves sans hash |
| SLO, performance et coût | 10 | SLO mesurés, pertes/couverture, budget CPU/latence, coût et rétention argumentés | Aucune mesure de perte, coût non chiffré, rétention injustifiée |
| HA, DR, menaces et limites | 10 | Pannes, RPO/RTO, restauration testée, angles morts et risques résiduels | « Kubernetes est HA » sans preuve, angles morts ignorés |
| Soutenance et démonstration | 10 | Démo claire, reproductible, réponses précises, propriétaire et prochaine étape | Démo dépendant d'un état caché, aucune preuve en direct |
| Documentation et reproductibilité | 5 | Un tiers relance le lab, lit les résultats, retrouve les preuves, nettoie | README incomplet, versions non épinglées, ressources orphelines |

Aucun point pour un outil installé sans test ni preuve ; une démo qui détruit des preuves, partage des secrets ou applique un enforcement sans ciblage étroit peut entraîner l'invalidation. Précise le rôle de chacun en binôme.

<details><summary>Voir la réponse</summary>

**Auto-évaluation express avant de rendre.** Sais-tu montrer en direct : (1) tests positif et négatif d'isolation S1 avec verdict Hubble ; (2) alerte S3 unique citant deux sources et un `correlation_id` ; (3) pod S4 toujours `Running` après quarantaine, `sha256sum -c` réussi ; (4) rollback S6 chronométré et `argocd app diff` propre ; (5) estimation de coût et de rétention par classe, SLO de perte mesuré ? Chaque point manquant est un gros poste de perte.

</details>

## 🧠 Vérifie ta compréhension

1. Pourquoi un namespace ne suffit-il pas à isoler deux tenants, et quelles couches complètent l'isolation ?

<details><summary>Voir la réponse</summary>

Un namespace isole des ressources, mais nœuds, DaemonSets, trafic et identités restent partagés ; un pod privilégié ou un accès au nœud voit l'hôte. Il faut RBAC étroit, admission, politiques Cilium allow-list et chiffrement, ServiceAccounts et secrets séparés, filtrage par tenant dans OTel, accès restreints au SIEM, voire des pools de nœuds dédiés.

</details>

2. Comment garantis-tu qu'une alerte Falco et un événement Tetragon sur la même action ne sont pas comptés comme deux faits indépendants ?

<details><summary>Voir la réponse</summary>

On normalise les événements et on déduplique sur une clé stable (règle, pod UID, processus/`exec_id`, fenêtre UTC) en conservant la source de chaque preuve. L'alerte corrélée cite les deux événements comme deux captures du même fait ; un événement sans source traçable est écarté ou marqué non attribué. On distingue aussi les faits réellement distincts (lecture, exécution, flux).

</details>

3. Quels critères conduisent à conserver un événement 7 jours, 1 an ou plusieurs années, et comment justifies-tu le coût ?

<details><summary>Voir la réponse</summary>

La valeur de preuve et les obligations : le volumineux reste chaud 7 à 30 jours, les événements critiques et alertes 90 jours à quelques années, les preuves d'incident et pièces réglementaires plusieurs années en archive immuable. Le coût se justifie par classe de données, risque de non-conservation, fréquence d'accès et stockage froid ou WORM.

</details>

4. Propose trois SLO mesurables et dis ce qui déclenche une action si le budget d'erreur est consommé.

<details><summary>Voir la réponse</summary>

Par exemple disponibilité de collecte ≥ 99,9 % (heartbeat par source), perte d'événements critiques < 0,01 % (compteur émis/reçu), latence de détection critique p99 < 60 s. Un dépassement déclenche une page, une revue de capacité (buffers, files, CPU, SIEM) et le gel des règles non critiques, avec cause et action consignées en UTC. Un SLO de couverture complète le dispositif.

</details>

5. Décris un rollback si une politique Cilium coupe un flux légitime en production, avec preuves et délai cible.

<details><summary>Voir la réponse</summary>

Détecter via Hubble/alertes et confirmer la coupure ; prévenir astreinte et trading ; restaurer immédiatement la politique précédente depuis Git (revert du commit fautif ou rollback GitOps) sans supprimer les journaux. Vérifier par un test positif et les verdicts Hubble, archiver événements et politique fautive, documenter la décision en UTC. Délai cible : quelques minutes en heures de marché, déclenchement objectif sans réunion supplémentaire, puis test du rollback en lab avant de réappliquer une politique corrigée.

</details>

6. Pourquoi `selfHeal` ne dispense-t-il pas d'une alerte de dérive, et que faire des correctifs urgents ?

<details><summary>Voir la réponse</summary>

Parce qu'une correction silencieuse peut masquer une intrusion : il faut savoir qu'une modification manuelle a eu lieu et l'investiguer. Les urgences passent par un break-glass journalisé (qui, quand, pourquoi), puis une régularisation dans Git ; sinon le dépôt devient obsolète et le prochain `selfHeal` annule le correctif sans trace.

</details>

7. Quelles preuves minimales constitues-tu pour un audit, et comment vérifies-tu leur intégrité ?

<details><summary>Voir la réponse</summary>

Un manifeste par incident ou période avec source, commande/export, heure UTC, opérateur, hash SHA-256, taille, emplacement, niveau d'accès et durée ; les originaux dans un stockage immuable ou versionné. On vérifie avec `sha256sum -c evidence/SHA256SUMS`, on teste la restauration depuis l'archive et on documente la requête d'export et les lacunes (drops, file OTel).

</details>

## ✅ Synthèse

- **Multi-tenant** = isolation des identités, réseaux, données et politiques ; un namespace n'est qu'une brique, les DaemonSets eBPF restent des composants de confiance partagés.
- **Policy as code** : tout versionné, relu à deux, signé, testé (positif, négatif, non-régression), déployé par vagues ; exception = propriétaire + périmètre étroit + date d'expiration.
- **GitOps** : dépôt source de vérité, commit épinglé, `selfHeal` + **alerte de dérive**, break-glass journalisé, rollback chronométré et testé.
- **Pipeline** : brut conservé dans le lac, alerte dérivée et rejouable ; clés `pod_uid`/container ID/`exec_id`/cgroup, UTC, `tenant` posé à l'admission.
- **Déduplication** : une action vue par deux capteurs = une alerte corrélée, deux preuves ; ne jamais compter deux fois le même fait.
- **Chiffres** : 5 000 évt/s × 800 octets ≈ 345 Go/jour ; rétention 7–30 j (volumineux), 90 j–1 an (critique), plusieurs années (preuves) ; SLO 99,9 %, perte < 0,01 %, détection critique p99 < 60 s, alerte critique < 2 min, fraîcheur < 15 min, FP < 20 %.
- **Exploitation** : HA à chaque étage, RPO/RTO validés, sauvegarde **restaurée**, montées de version en canari, RTO mesuré.
- **Limites** : TLS sans terminaison, conteneurs éphémères, hors Kubernetes, nœud compromis, buffers finis — documentées avec mitigation et risque résiduel.
- **Projet final** : 7 livrables, 2 tenants, 8 scénarios S1–S8, 100 points, seuil 70/100 avec les axes architecture et détection/réponse/preuves réussis.

> [← Module 7](08-module-7-performance-production.md) · [Index](README.md) · [Examen final →](10-examen-final.md)
