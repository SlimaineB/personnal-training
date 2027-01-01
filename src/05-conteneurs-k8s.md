# Module 6 : Conteneurs et Kubernetes : de l'image à l'exécution

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Un conteneur n'est pas une machine virtuelle : c'est un processus isolé par des **namespaces** et limité par des **cgroups**, qui partage le noyau de l'hôte. Cette légèreté est sa force et sa fragilité : une évasion atteint le nœud, et tous les conteneurs d'un même nœud partagent le même noyau. Kubernetes ajoute un plan de contrôle, des identités, du réseau, des politiques et de l'observabilité, mais chaque contrôle a une sémantique précise et des contournements possibles. Ce chapitre suit une charge de l'image jusqu'à l'exécution et montre comment réduire le rayon d'impact d'une compromission.

## 2. L'intuition

> **À retenir**
> - Un conteneur partage le noyau : namespaces et cgroups isolent, ils ne remplacent pas la réduction de surface.
> - Image minimale, non-root, sans secret dans les couches, référencée par digest et signée.
> - PSS `restricted`, ServiceAccount sans jeton monté, RBAC minimal, secrets chiffrés dans etcd.
> - NetworkPolicy en refus par défaut, additive dans les deux directions, et seulement si le CNI l'applique réellement.
> - L'admission doit être en `Enforce`, GitOps protégé et la détection runtime corrélée aux événements Kubernetes.

## 3. La construction mentale

![Carte du chapitre : Module 6 : Conteneurs et Kubernetes : de l'image à l'exécution](assets/parcours/05-conteneurs-k8s.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **Le modèle de menace d'un cluster**
- **Image minimale, non-root et preuve d'intégrité**
- **Le socle Kubernetes : PSS, RBAC et réseau**
- **Admission, GitOps et posture du cluster**
- **Détection runtime et réduction du rayon d'impact**

## 4. Le mécanisme réel

<!-- CONCEPT:kubernetes-pod-security -->

### Le modèle de menace d'un cluster

L'analogie de l'immeuble aide à organiser les couches : le nœud est l'immeuble, les namespaces séparent les pièces, les cgroups limitent l'eau et l'électricité, et le noyau est la fondation commune. Si la fondation fissure, tous les appartements sont concernés. L'admission joue le règlement de copropriété, les NetworkPolicy les portes coupe-feu, le RBAC les badges d'accès au bureau du syndic. Cette image rappelle qu'une couche ne compense pas l'autre : un RBAC parfait dans un cluster dont l'API server est exposé anonymement ne protège rien, et une image propre exécutée avec un compte `cluster-admin` reste compromise.

La chaîne d'attaque type depuis un Pod tient en six étapes. L'attaquant cherche d'abord à s'échapper vers le nœud via un conteneur privilégié, un socket de runtime, un montage `hostPath`, `hostPID` ou `hostNetwork`, ou une faille du noyau. Il lit ensuite le jeton du ServiceAccount monté et interroge l'API server pour découvrir d'autres charges, secrets et droits. Il rebondit vers le cloud en exploitant une identité de charge de travail trop large (IRSA, Workload Identity, Azure Workload Identity) ou des secrets montés. Il se déplace latéralement faute de NetworkPolicy, persiste par un DaemonSet, un webhook d'admission ou un CronJob, puis exfiltre secrets et données par le réseau sortant.

Le scénario de l'endpoint qui télécharge une URL fournie par l'utilisateur montre où placer les contrôles. Une dépendance vulnérable donne une exécution de commande dans le conteneur. Premier réflexe : lire `/var/run/secrets/kubernetes.io/serviceaccount/token` et appeler l'API. Si le ServiceAccount peut lister les Pods, il découvre les services ; s'il peut créer un Pod ou lire des Secrets, il obtient des identifiants ; avec une identité cloud large, il passe dans le compte cloud ; sans NetworkPolicy, il atteint directement la base. À l'inverse, une image distroless sans shell, un jeton non monté, aucun droit RBAC et un réseau refusé par défaut contiennent la même vulnérabilité à un seul conteneur. C'est cette réduction en chaîne, mesurée par le **rayon d'impact**, qu'il faut évaluer plutôt qu'un score de conformité abstrait.

### Image minimale, non-root et preuve d'intégrité

Une image conteneur est un artefact logiciel complet : base système, paquets, bibliothèques, binaire et configuration. Chaque couche ajoute des vulnérabilités et des outils utiles à un attaquant, shell, `curl`, gestionnaire de paquets, compilateur. Le **build multi-étapes** compile dans une image de construction puis copie seulement le binaire et ses bibliothèques d'exécution dans une image finale minimale. Choisissez une base `distroless`, Chainguard, UBI micro ou `scratch` pour un binaire statique ; Alpine n'est pas une garantie magique, car musl peut gêner la compatibilité et l'image reste plus fournie qu'une distroless. Exécutez avec un utilisateur numérique dédié, sans `sudo` ni shell inutile, et montez le système de fichiers en lecture seule avec des volumes éphémères ciblés pour `/tmp` et les caches.

Ne mettez jamais de secret dans une couche : ni `ARG` ou `ENV` sensible, ni `.env`, ni clé SSH. Un `RUN --mount=type=secret` monte un secret le temps d'une commande de build, mais le cache BuildKit peut en garder une trace : protégez ou nettoyez ce cache. Le modèle de couches explique aussi pourquoi certaines corrections sont illusoires. Supprimer un fichier dans une couche ultérieure n'efface pas les octets de la couche précédente ; un secret copié puis supprimé reste extractible de l'image. De même, un `COPY . .` sans `.dockerignore` capture `.git`, les fichiers d'environnement et les clés ; utilisez un `.dockerignore` agressif et vérifiez l'image avec `docker history`, un scan de secrets et un scan de vulnérabilités.

La reproductibilité parfaite (même digest pour les mêmes entrées) demande de figer les versions de paquets, la base par digest et les options de build. En pratique, visez une reconstruction déterministe des dépendances et l'enregistrement des entrées plutôt qu'une égalité garantie. Reconstruisez régulièrement, mais épinglez la base dans le build et mettez-la à jour par une pull request revue : un `FROM alpine:3.20` peut changer de patch sans que vous contrôliez lequel. Enfin, référencez l'image par digest, ajoutez des labels de provenance et attachez le SBOM et l'attestation. Une image minimale facilite le débogage via des conteneurs éphémères, mais elle ne remplace ni l'admission, ni le réseau, ni la détection runtime.

### Le socle Kubernetes : PSS, RBAC et réseau

Les **Pod Security Standards** proposent trois profils : `privileged`, `baseline` et `restricted`. Le profil `restricted` exige notamment `runAsNonRoot`, `allowPrivilegeEscalation: false`, la suppression de toutes les capacités, `seccompProfile: RuntimeDefault`, l'absence de `hostPath`, `hostNetwork` et `hostPID`, et interdit les volumes de type `hostPath`. Appliquez-le par label de namespace, en épinglant la version du profil et en passant d'abord par `audit` et `warn` avant `enforce`. PSS inspecte les champs déclarés, pas le comportement : il ne remplace ni l'image minimale, ni le runtime, ni le réseau. Son intérêt est de fermer les configurations qui donnent un accès direct au nœud et de rendre l'exception visible. Prévoyez aussi les volumes d'écriture nécessaires pour `/tmp` et un UID numérique, faute de quoi le profil casse des applications légitimes.

Côté identités, un **ServiceAccount** dédié par charge de travail et `automountServiceAccountToken: false` par défaut constituent le socle. Si l'application doit appeler l'API, montez un jeton projeté à audience et expiration courtes, ou préférez une identité cloud ou SPIFFE. Le **RBAC** reste namespace-scoped, sans `cluster-admin` pour les applications ni pour les pipelines, avec `resourceNames` quand c'est possible. Certaines permissions valent un privilège de cluster : `create pods` permet de monter n'importe quel ServiceAccount, `get secrets` lit tous les secrets, `create serviceaccounts/token` fabrique un jeton, `impersonate`, `escalate` et `bind` contournent le RBAC, `nodes/proxy` atteint le kubelet. Auditez régulièrement ces droits. Activez aussi le chiffrement des `Secret` dans etcd avec une clé KMS et limitez l'accès aux sauvegardes : sans cela, un dump d'etcd donne tous les secrets du cluster.

Le réseau obéit à une sémantique souvent mal comprise. Sans politique, tous les Pods communiquent entre eux et vers Internet. Créez un **default deny** ingress et egress par namespace, puis autorisez explicitement le DNS et les dépendances. Les NetworkPolicy sont **additives** : pour qu'un flux A vers B passe, il faut à la fois une autorisation egress dans la politique de A et une autorisation ingress dans celle de B ; oublier un côté produit un time-out difficile à lire. Les sélecteurs doivent être protégés, car un tenant capable de modifier les labels de ses Pods peut contourner l'intention de la politique. Surtout, les politiques ne sont appliquées que par un CNI compatible : vérifiez par un test réel que votre CNI les fait respecter, car un `default-deny` déclaré mais non appliqué donne une fausse assurance. La politique DNS ne filtre pas les noms résolus ; limiter l'exfiltration par DNS demande une politique de couche 7 ou un résolveur en liste blanche.

### Admission, GitOps et posture du cluster

L'**admission** transforme une règle en refus effectif. Les **ValidatingAdmissionPolicy** en CEL, intégrées à Kubernetes, conviennent aux règles simples sans contrôleur tiers : par exemple exiger un digest `@sha256:` et refuser `:latest` sur les Pods. **Kyverno** et **OPA Gatekeeper** ajoutent la vérification d'images signées et de provenance ; un contrôleur de politique Sigstore peut jouer le même rôle. Attention à trois pièges : l'ordre d'admission applique d'abord la mutation puis la validation, donc une politique qui inspecte un champ injecté par un mutateur doit en tenir compte ; un webhook avec `failurePolicy: Fail` dont le backend ou le registre devient inaccessible peut bloquer toutes les créations de Pod, surtout s'il s'applique aux namespaces système ; et une politique en mode `Audit` ne bloque rien. Passez en `Enforce` sur un périmètre applicatif, testez le refus avec une image non signée et résolvez le digest plutôt que le tag.

**GitOps** fait du dépôt de manifestes une cible de premier ordre : qui contrôle le dépôt, ou le compte du contrôleur Argo CD ou Flux, contrôle la production. Séparez dépôt applicatif, dépôt de configuration et dépôt de politiques, avec des accès distincts par environnement. Restreignez les contrôleurs : SSO et RBAC, compte admin désactivé, `AppProject` limitant sources, destinations et ressources cluster, versions tenues à jour, pas de secret en clair : SOPS, Sealed Secrets ou External Secrets. Activez la détection de dérive et d'alerte, ou l'auto-réparation si le modèle opérationnel le permet, et vérifiez que les manifestes référencent bien des digests signés : un tag mutable dans Git annule la politique d'admission. La posture du plan de contrôle et des nœuds complète le tableau : API server non exposé publiquement, journaux d'audit exportés hors du cluster, kubelet sans authentification anonyme, OS minimal et immuable si possible, mises à jour planifiées, etcd chiffré et sauvegardé avec test de restauration, `kube-bench` pour les benchmarks CIS et quotas pour limiter l'épuisement de ressources.

### Détection runtime et réduction du rayon d'impact

Les contrôles de configuration ne suffisent pas : une image conforme peut exécuter un binaire inattendu ou ouvrir une connexion sortante malveillante. **Falco** observe les comportements, shell dans un conteneur, écriture dans `/etc`, lecture de `/proc/*/environ`, accès au jeton de ServiceAccount, montage, connexions inattendues, et produit des événements. **Tetragon**, construit sur eBPF, ajoute l'application de politiques en ligne avec blocage de processus ou de flux et une traçabilité fine des accès fichiers et réseau. Le principe d'eBPF est d'exécuter des programmes filtrés dans le noyau sans charger de module : l'observation est proche du système et peu coûteuse, mais elle exige un noyau récent et une maîtrise des politiques pour éviter le bruit.

La valeur d'une alerte dépend du contexte. « Shell interactif dans un conteneur, namespace `app`, image et digest connus » ne dit pas s'il s'agit d'un `kubectl exec` de débogage, d'un job de maintenance ou d'une intrusion. Corrélez avec les journaux d'audit Kubernetes, qui a demandé `pods/exec`, l'identité, et le comportement suivant : lecture de secrets, connexions sortantes, téléchargement. Les événements à surveiller en priorité sont les processus inattendus, l'accès aux secrets et variables d'environnement, les appels à l'API server depuis un Pod applicatif, les résolutions DNS anormales, les connexions sortantes inconnues, les montages sensibles et la création de Pods par un ServiceAccount applicatif.

La réponse doit être préparée : isoler un Pod sans détruire les preuves (via une politique réseau ou une quarantaine, en préservant les journaux et l'état), révoquer l'identité du ServiceAccount et les jetons cloud associés, vérifier l'absence de persistance par DaemonSet, webhook ou CronJob, puis corriger l'admission pour empêcher le retour du même défaut. Réduire le rayon d'impact se joue donc sur toute la chaîne : image minimale, identités courtes et minimales, réseau refusé par défaut, admission stricte et détection corrélée.

## 5. L'application

**Objectifs du chapitre**

- Construire des images minimales, non-root, reproductibles, sans secrets, référencées par digest et signées.
- Expliquer le modèle de sécurité Kubernetes : API server, ServiceAccounts, RBAC, Secrets, PSS, NetworkPolicy.
- Mettre en œuvre l'admission : PSS `restricted`, politiques de configuration, vérification des signatures et de la provenance, refus des tags mobiles.
- Sécuriser la chaîne GitOps (Argo CD/Flux) et la posture du plan de contrôle et des nœuds.
- Détecter les comportements anormaux à l'exécution (Falco/Tetragon), corréler au contexte Kubernetes et savoir quoi faire.
- Appliquer ces contrôles dans un cluster local et **prouver chaque refus**.

**Mise en pratique guidée**

- **6.8 TP 6 : Cluster durci de bout en bout** — appliquer les contrôles de bout en bout sur un cluster local et vérifier chaque refus (admission, réseau, RBAC, jeton, runtime).
  - Étapes : Étape 1 : Cluster et namespace (15 min) · Étape 2 : Prouver le refus PSS (20 min) · Étape 3 : Vérifier le jeton et le RBAC (15 min) · Étape 4 : Réseau : refus par défaut et autorisation explicite (20 min)

## 6. La vérification

1. Pourquoi une image `distroless` réduit-elle la surface d'attaque, et quelles limites cela ne lève-t-il pas ?
2. Quelles sont les différences entre `privileged`, `baseline` et `restricted` dans les Pod Security Standards ?
3. Pourquoi un ServiceAccount avec `create pods` est-il presque aussi puissant qu'un administrateur dans un namespace ?
4. Pourquoi `automountServiceAccountToken: false` ne suffit-il pas à supprimer le risque lié au jeton ?
5. Que faut-il vérifier pour qu'une politique `verifyImages` soit réellement efficace ?
6. Pourquoi un `default-deny` NetworkPolicy peut-il être appliqué sans être respecté ?
7. Quels sont les avantages et les limites d'une règle Falco « shell dans un conteneur » ?
8. Pourquoi le chiffrement des Secrets dans etcd est-il critique, et pourquoi les sauvegardes etcd doivent-elles être protégées ?

<details>
<summary>Réponses</summary>

1. Elle supprime shell, gestionnaires de paquets et outils inutiles, ce qui réduit les CVE et les actions post-exploitation.
    - Elle ne protège pas contre un binaire applicatif vulnérable, une faille du noyau, une identité trop permissive, un volume sensible monté ou une erreur de configuration.

2. `privileged` n'impose aucune restriction :
    - `baseline` interdit les capacités dangereuses, `hostPath`, `hostNetwork`, `hostPID`, conteneurs privilégiés et quelques champs
    - `restricted` ajoute `runAsNonRoot`, `allowPrivilegeEscalation: false`, `capabilities.drop: ["ALL"]`, `seccompProfile: RuntimeDefault`, etc.

3. Parce qu'il peut créer un Pod qui monte n'importe quel ServiceAccount du namespace (ou un volume de secrets) et obtenir ainsi ses droits, voire s'exécuter sur un nœud selon les politiques
    - C'est une escalade horizontale et verticale.

4. Parce que l'application peut avoir besoin d'un jeton, qu'un jeton projeté peut être monté explicitement, ou qu'un autre volume (secret, configuration) contient des identifiants
    - Et un SA sans droits reste utile pour découvrir l'API si le montage est activé.
    - Le contrôle principal est le RBAC minimal et l'absence de secrets inutiles.

5. Le mode `Enforce`, la couverture exacte des namespaces/workloads, la vérification du digest, l'accès du webhook au registre, la politique d'identité (keyless ou clés), la vérification des attestations de provenance, et des tests positifs et négatifs.

6. Parce que l'application des NetworkPolicy dépend du CNI :
    - Certains CNI ignorent ces objets.
    - Il faut un CNI qui les supporte et vérifier par un test réel.

7. Avantage : signal simple et à faible bruit pour détecter un shell interactif.
    - Limites : un attaquant peut utiliser un binaire sans shell, un shell non interactif (`sh -c`), un `exec` sans TTY
    - Les équipes utilisent `kubectl exec` en exploitation, d'où le bruit
    - Il faut corréler avec l'audit et le comportement.

8. Sans chiffrement KMS, un accès à etcd (ou à une sauvegarde) expose tous les Secrets en clair.
    - Les sauvegardes contiennent l'ensemble de l'état du cluster et doivent être chiffrées, contrôlées, testées et conservées comme des données de production.


> **À retenir**
> - **Image minimale, non-root, en lecture seule, par digest, signée** : le socle.
> - **Admission = application** : PSS `restricted` + politiques (Kyverno/OPA/CEL) + vérification des signatures, testées en négatif.
> - **Réseau refusé par défaut**, identités de workload explicites, secrets chiffrés et minimisés.
> - **Runtime** : surveillez les comportements, pas seulement les configurations, et corréliez au contexte Kubernetes.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Construire des images minimales, non-root, reproductibles, sans secrets, référencées par digest et signées.
> - Expliquer le modèle de sécurité Kubernetes : API server, ServiceAccounts, RBAC, Secrets, PSS, NetworkPolicy.
> - Mettre en œuvre l'admission : PSS `restricted`, politiques de configuration, vérification des signatures et de la provenance, refus des tags mobiles.
> - Sécuriser la chaîne GitOps (Argo CD/Flux) et la posture du plan de contrôle et des nœuds.
> - Détecter les comportements anormaux à l'exécution (Falco/Tetragon), corréler au contexte Kubernetes et savoir quoi faire.
> - Appliquer ces contrôles dans un cluster local et **prouver chaque refus**.

**Durée** : 4 h · **Prérequis** : Modules 4-5 · **TP associé** : TP 6.

## 6.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> **Ce qu'il faut déjà maîtriser** : modules 4 et 5, Linux (processus, namespaces, cgroups, permissions), images OCI, Pods/Deployments/Services, `kubectl` et notions de réseau Kubernetes.
>
> | Terme | Définition précise | Piège / confusion fréquente |
> |---|---|---|
> | **Namespace / cgroup** | Isolation de la vue (PID, réseau, montages…) / limitation et comptabilité des ressources | Un conteneur partage le noyau : une faille noyau peut toucher l'hôte |
> | **Couche d'image** | Différences empilées formant le système de fichiers | Un secret supprimé dans une couche supérieure reste dans les couches inférieures de l'image |
> | **Image minimale / distroless** | Image sans shell, paquets ou outils inutiles | Moins de surface, mais débogage via conteneurs éphémères |
> | **Admission** | Contrôle à la création/mise à jour d'un objet (PSS, webhooks, Kyverno/OPA) | Un webhook en échec ou en `warn` peut ne pas bloquer |
> | **Pod Security Standards** | Profils `Privileged`, `Baseline`, `Restricted` par namespace | PSS ne vérifie pas les images, le réseau ni les secrets |
> | **RBAC / ServiceAccount** | Autorisation API / identité du Pod auprès de l'API | RBAC ne filtre pas le trafic Pod-à-Pod ; un token monté est une cible |
> | **NetworkPolicy** | Filtre L3/L4 additif par Pod, direction et pair | Sans CNI compatible ou politique par défaut, le refus n'est pas garanti |
> | **Secret / chiffrement etcd** | Objet sensible / protection au repos | Base64 n'est pas du chiffrement ; l'accès `get secrets` reste critique |
> | **securityContext** | `runAsNonRoot`, capabilities, `allowPrivilegeEscalation`, rootfs lecture seule | Un Pod durci sans seccomp/AppArmor garde une surface noyau large |
> | **RuntimeClass / sandbox** | Choix du runtime (runc, gVisor, Kata) pour une charge | Sandbox réduit le risque d'évasion, mais coûte en compatibilité/performance |
> | **`privileged` / `hostPath` / `hostNetwork`** | Accès élevé à l'hôte, système de fichiers ou réseau | Ce sont des frontières de confiance : à interdire sauf exception prouvée |
> | **Audit / événements / logs** | Traces d'API, d'état et d'exécution | Les événements sont éphémères ; l'absence de logs n'est pas une preuve de non-incident |
> | **Rayon d'impact (blast radius)** | Ensemble des ressources et données atteignables après compromission d'un Pod | C'est la métrique pratique pour prioriser isolation et identités |
>
> **Analogie de départ** : le conteneur est un appartement dans un immeuble (le nœud). Les namespaces séparent les pièces, les cgroups limitent l'eau et l'électricité. Le noyau est la fondation commune : si elle fissure, tous les appartements sont concernés. L'admission est le règlement de copropriété, NetworkPolicy les portes coupe-feu, RBAC les badges d'accès au bureau du syndic.
>
> **Parcours pas à pas d'une charge** : 1) l'image vient-elle d'un digest signé et du bon registre ? 2) le Pod respecte-t-il `Restricted` (non root, capabilities, rootfs, seccomp) ? 3) monte-t-il des secrets ou volumes inutiles ? 4) quel ServiceAccount et quels droits API ? 5) quels flux réseau entrants/sortants sont réellement nécessaires ? 6) quel runtime et quelle isolation ? 7) quelles traces en cas d'incident et comment isoler le Pod sans détruire les preuves ?

Un conteneur n'est pas une VM : c'est un processus Linux isolé par des **namespaces** et limité par des **cgroups**, partageant le noyau de l'hôte. Cette légèreté est sa force et sa fragilité : une évasion du conteneur atteint le nœud, et tous les conteneurs d'un nœud partagent le même noyau. Les couches d'une image contiennent le système de fichiers, mais aussi d'éventuels secrets oubliés, binaires inutiles et vulnérabilités ; une image minimale, non root, sans outils de compilation et épinglée par digest réduit la surface.

Kubernetes ajoute un plan de contrôle et de nombreuses couches de sécurité : **admission** (Pod Security, politiques), **RBAC** et ServiceAccounts, **NetworkPolicy**, gestion des secrets, limites de ressources, isolation par namespace, runtime class (gVisor, Kata) et chiffrement. Chaque contrôle a une sémantique précise : une NetworkPolicy est additive et appliquée par le CNI ; un Pod `privileged`, un montage `hostPath`, un socket de runtime ou un jeton trop large peuvent annuler une grande partie des protections. Il faut tester ce qui est autorisé et ce qui est refusé, pas seulement vérifier que l'objet existe.

L'observabilité et la réponse à incident sont aussi des contrôles de sécurité : journaux d'audit, événements, détection runtime, capacité à isoler un Pod et à révoquer une identité. Le module suit le cycle de vie d'une charge, de l'image à l'exécution, et montre comment réduire le rayon d'impact d'une compromission.

## 6.1 Le modèle de menace d'un cluster

Un cluster Kubernetes est un système distribué avec plusieurs couches de confiance : le plan de contrôle (API server, etcd, scheduler, contrôleurs), les nœuds (kubelet, runtime de conteneurs, OS), les charges (Pods, ServiceAccounts, volumes) et la chaîne de déploiement (GitOps, admission, registre). Un attaquant qui obtient l'exécution dans un Pod cherche généralement à :

1. **s'échapper du conteneur** vers le nœud (conteneur privilégié, socket Docker/containerd, `hostPath`, `hostPID`, `hostNetwork`, noyau vulnérable, montage de `/proc`) ;
2. **voler le jeton du ServiceAccount** et interroger l'API server pour découvrir d'autres charges, secrets et droits ;
3. **rebondir vers le cloud** via les identités de charge de travail (IRSA, Workload Identity, Azure Workload Identity) ou les secrets montés ;
4. **latéraliser** vers d'autres services (absence de NetworkPolicy, maillage mal configuré, DNS non protégé) ;
5. **persister** par un DaemonSet, un webhook d'admission, une ressource de webhook, un CronJob, un ServiceAccount ou une clé de déploiement ;
6. **exfiltrer** secrets, données et jetons via le réseau de sortie.

Les contrôles de ce module suivent cette chaîne : réduire la surface de l'image, limiter les identités et les permissions, bloquer les configurations dangereuses à l'admission sur la supply chain, refuser le réseau par défaut, observer l'exécution, et durcir le plan de contrôle et les nœuds. Aucune couche ne suffit seule : une image propre exécutée avec un ServiceAccount `cluster-admin` reste compromise ; un RBAC parfait dans un cluster dont l'API server est exposé anonymement ne protège rien.

Un scénario concret aide à voir où placer les contrôles. Une application expose un endpoint qui télécharge une URL fournie par l'utilisateur. Une dépendance vulnérable permet à l'attaquant d'exécuter une commande dans le conteneur. Premier réflexe de l'attaquant : lire `/var/run/secrets/kubernetes.io/serviceaccount/token` et interroger l'API server. Si le ServiceAccount peut lister les Pods, il découvre les autres services et leurs adresses ; s'il peut créer un Pod ou lire des Secrets, il obtient les identifiants d'une base ou d'un registre. Avec un jeton cloud monté (IRSA/Workload Identity) et un rôle trop large, il passe dans le compte cloud. Avec une NetworkPolicy absente, il atteint directement la base de données. Si l'image est distroless, sans shell et non-root, l'attaquant ne dispose pas d'outils mais son code arbitraire peut toujours faire des appels système ; s'il n'y a pas de jeton monté, pas de droit RBAC et un réseau refusé par défaut, la même vulnérabilité d'application reste contenue à un conteneur. C'est cette réduction en chaîne qu'il faut mesurer, patch par patch, et non un score de conformité abstrait.

## 6.2 Image : réduire la surface et prouver l'intégrité

Une image conteneur est un artefact logiciel complet : système de base, paquets, bibliothèques, binaire applicatif, configuration. Chaque couche ajoute des CVE potentielles et des outils utilisables par un attaquant (shell, `curl`, gestionnaire de paquets, compilateur). Les principes :

- **Multi-stage** : compiler dans une image de build, copier uniquement le binaire et ses dépendances d'exécution dans une image finale minimale.
- **Bases minimales** : `distroless`, images Chainguard, UBI micro, ou `scratch` pour un binaire statique. Alpine n'est pas magique : musl peut poser des problèmes de compatibilité, et l'image reste plus fournie qu'une distroless.
- **Non-root** : utilisateur numérique dédié (UID fixe, pas de dépendance à `/etc/passwd`), `USER 10001:10001`, pas de `sudo`, pas de shell si inutile.
- **Système de fichiers en lecture seule** au runtime, avec des volumes éphémères ciblés pour `/tmp` et les caches.
- **Pas de secrets dans les couches** : ni `ARG`/`ENV` sensibles, ni `.env`, ni clé SSH. Utilisez des montages de secrets au runtime, des identités de workload, ou `RUN --mount=type=secret` pour un accès éphémère au moment du build.
- **Pas de gestionnaire de paquets ni d'outils de compilation** dans l'image finale.
- **Métadonnées OCI** : labels de provenance (`org.opencontainers.image.source`, révision, version), et SBOM attaché par attestation.
- **Digest, pas de tag mobile** en production : `image: ghcr.io/acme/app@sha256:...`.
- **Reconstruction régulière** : même sans changement de code, la base et les dépendances doivent être reconstruites pour absorber les correctifs (souvent automatisé par un bot ou une planification).

**Exemple de Dockerfile (Go, multi-stage, distroless non-root).**

```dockerfile
# syntax=docker/dockerfile:1
FROM golang:1.25-alpine AS build
WORKDIR /src
COPY go.mod go.sum ./
RUN go mod download && go mod verify
COPY . .
RUN CGO_ENABLED=0 go build -trimpath -ldflags="-s -w -buildid=" -o /out/app ./cmd/app

FROM gcr.io/distroless/static-debian12:nonroot
COPY --from=build /out/app /app
USER 65532:65532
EXPOSE 8080
ENTRYPOINT ["/app"]
```

**Secret de build sans persistance** : un `RUN --mount=type=secret` monte le secret le temps de la commande, sans l'inscrire dans une couche. Le secret n'est pas dans l'image, mais il peut rester dans le cache BuildKit : protégez le cache de build comme une donnée sensible, ou nettoyez-le.

Le modèle de couches explique aussi pourquoi certaines « corrections » d'image sont illusoires. Chaque instruction crée une couche empilée en lecture seule ; supprimer un fichier dans une couche ultérieure ajoute un marqueur de suppression mais ne retire pas les octets de la couche précédente. Un `RUN apt-get update && apt-get install ... && rm -rf /var/lib/apt/lists/*` dans une même étape évite d'ajouter les listes à la couche, mais un secret copié puis supprimé dans une étape suivante reste extractible de l'image. De même, un `COPY . .` capture tout ce que le contexte contient, y compris les fichiers ignorés par Git si le `.dockerignore` ne les exclut pas. La reproductibilité complète (même digest pour les mêmes entrées) exige de figer les versions des paquets, la base par digest et les options de build ; en pratique, on vise plutôt une reconstruction déterministe des dépendances et un enregistrement des entrées (SBOM, provenance) qu'une égalité de digest garantie. Enfin, reconstruire régulièrement l'image ne sert que si la base est référencée par digest ou mise à jour explicitement : un `FROM alpine:3.20` reconstruit peut changer de patch sans que vous contrôliez lequel. Épinglez la base dans le build, mettez-la à jour par une PR revue, et laissez le scan de l'image décider si elle est acceptable.

```dockerfile
# syntax=docker/dockerfile:1
FROM python:3.12-slim AS build
WORKDIR /src
COPY requirements.txt .
RUN --mount=type=secret,id=pip_token \
    pip install --no-cache-dir --require-hashes \
      --index-url "https://__token__:$(cat /run/secrets/pip_token)@registry.acme.internal/simple" \
      -r requirements.txt
```

```bash
DOCKER_BUILDKIT=1 docker build --secret id=pip_token,src="$PIP_TOKEN_FILE" -t app:build .
```

> **Piège**
> `COPY . .` sans `.dockerignore` copie `.git`, `.env`, clés et fichiers de build dans l'image. Ajoutez un `.dockerignore` agressif, vérifiez avec `docker history` et scannez les secrets de l'image (`trivy image --scanners secret`). Un secret dans une couche reste dans l'historique de l'image même s'il est supprimé par une couche ultérieure : une image est un empilement de couches, pas un système de fichiers nettoyé.

**Vérifier l'image produite** :

```bash
docker history --no-trunc localhost:5000/app:v1
docker run --rm -it --entrypoint /bin/sh localhost:5000/app:v1 -c 'id; ls -la /'  # uniquement si un shell est présent
trivy image --scanners vuln,secret,misconfig --severity HIGH,CRITICAL localhost:5000/app:v1
```

Sur une image distroless, il n'y a pas de shell : c'est un avantage, car un attaquant ne peut pas facilement lancer d'outils. Attention toutefois : l'absence de shell ne remplace pas l'isolation ; un binaire compromis peut faire des appels système directs.

## 6.3 Kubernetes : le socle de sécurité

### Pod Security Standards (PSS)

Kubernetes propose trois profils intégrés : `privileged`, `baseline`, `restricted`. Le profil `restricted` exige notamment : `runAsNonRoot`, `allowPrivilegeEscalation: false`, `capabilities.drop: ["ALL"]`, `seccompProfile: RuntimeDefault`, pas de `hostPath`, `hostNetwork`, `hostPID`, ni de volumes de type `hostPath` ; il interdit aussi l'ajout de capacités autre que `NET_BIND_SERVICE`. Appliquez-le via les labels du namespace :

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: app
  labels:
    pod-security.kubernetes.io/enforce: restricted
    pod-security.kubernetes.io/enforce-version: latest
    pod-security.kubernetes.io/audit: restricted
    pod-security.kubernetes.io/warn: restricted
```

Le label `enforce-version` épingle la version du profil (par exemple `v1.32`) : évitez `latest` en production, car une mise à jour de Kubernetes peut durcir les règles et casser des charges sans préavis. En migration, utilisez `audit`/`warn` d'abord, corrigez, puis passez en `enforce`.

**Exemple de Pod conforme `restricted`.**

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: app
  namespace: app
spec:
  serviceAccountName: app
  automountServiceAccountToken: false
  securityContext:
    runAsNonRoot: true
    runAsUser: 10001
    runAsGroup: 10001
    fsGroup: 10001
    seccompProfile:
      type: RuntimeDefault
  containers:
    - name: app
      image: ghcr.io/acme/app@sha256:<digest>
      securityContext:
        allowPrivilegeEscalation: false
        readOnlyRootFilesystem: true
        capabilities:
          drop: ["ALL"]
      resources:
        requests: {cpu: 50m, memory: 64Mi}
        limits: {cpu: 500m, memory: 256Mi}
      volumeMounts:
        - name: tmp
          mountPath: /tmp
  volumes:
    - name: tmp
      emptyDir: {}
```

Il faut comprendre ce que PSS fait et ne fait pas. Le contrôle s'applique à l'admission, sur les champs du Pod et des conteneurs : il vérifie des valeurs déclarées (`privileged`, `capabilities`, `runAsNonRoot`, types de volumes), pas le comportement à l'exécution. Un conteneur déclaré non-root peut quand même exécuter un binaire vulnérable ; un volume `emptyDir` peut servir à écrire un web shell si l'application est compromise ; une image sans `readOnlyRootFilesystem` peut modifier son propre système de fichiers. PSS ne remplace donc ni l'image minimale, ni le runtime, ni les politiques réseau. Son intérêt est de fermer les configurations qui donnent un accès direct au nœud ou au noyau (`privileged`, `hostPath`, `hostPID`, `hostNetwork`, ajout de capacités) et de rendre l'exception visible : un namespace `privileged` doit être nommé, justifié et revu, pas obtenu par défaut. En mode `restricted`, prévoyez aussi les volumes d'écriture nécessaires (`emptyDir` pour `/tmp`) et les UID de l'image : un `runAsNonRoot: true` sans UID numérique échoue si l'image ne déclare pas d'utilisateur, et un `readOnlyRootFilesystem` casse les applications qui écrivent dans leur répertoire de travail.

### Identités et RBAC

- **ServiceAccount dédié par workload**, `automountServiceAccountToken: false` par défaut ; montez un jeton projeté à audience et durée courtes uniquement si l'application doit appeler l'API Kubernetes ou s'authentifier auprès d'un cloud (auquel cas préférez l'identité de charge de travail cloud ou SPIFFE).
- **RBAC minimal** : pas de `cluster-admin` pour les applications ni pour les pipelines ; rôles namespace-scoped, `resourceNames` quand c'est possible, pas de wildcard sur les verbes et ressources.

**Les permissions Kubernetes qui valent un privilège de cluster** : un ServiceAccount avec `create pods` peut monter n'importe quel ServiceAccount du namespace ; avec `get secrets`, il lit tous les secrets ; avec `create serviceaccounts/token`, il fabrique un jeton pour un autre SA ; avec `impersonate`, `escalate`, `bind`, il contourne le RBAC ; avec `nodes/proxy`, il peut atteindre le kubelet ; avec `create csr` + approbation, il peut obtenir un certificat. Auditez régulièrement ces droits. `kubectl auth can-i --list --as=system:serviceaccount:app:app -n app` et `kubectl auth reconcile` sont vos alliés.

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: app-deployer
  namespace: app
rules:
  - apiGroups: ["apps"]
    resources: ["deployments"]
    verbs: ["get", "list", "watch", "update", "patch"]
    resourceNames: ["app"]
  - apiGroups: [""]
    resources: ["pods", "pods/log"]
    verbs: ["get", "list", "watch"]
---
apiVersion: v1
kind: ServiceAccount
metadata:
  name: app
  namespace: app
automountServiceAccountToken: false
```

**Jetons projetés** : le montage automatique d'un jeton de ServiceAccount dans chaque Pod est un défaut historique. Depuis Kubernetes 1.24, les jetons sont des jetons projetés à durée limitée, liés à l'audience et au Pod ; mais un jeton volé reste utilisable pendant sa durée de vie. Désactivez le montage automatique, et si l'application a besoin de l'API, montez un jeton projeté explicite avec une audience et une expiration courtes :

```yaml
volumes:
  - name: kube-api-access
    projected:
      defaultMode: 0400
      sources:
        - serviceAccountToken:
            audience: https://kubernetes.default.svc
            expirationSeconds: 600
            path: token
```

- **Comptes humains** : fédération SSO/OIDC vers l'API server, groupes, pas de certificats clients de longue durée, `system:masters` réservé au bris de glace.
- **Chiffrement au repos** : activer le chiffrement des `Secret` dans etcd avec un fournisseur KMS (`encryptionConfiguration`, KMS v2) ; limiter l'accès à etcd et à ses sauvegardes. Sans chiffrement KMS, un accès à etcd ou à une sauvegarde donne tous les secrets du cluster.

### Réseau : refus par défaut

Sans politique réseau, tous les Pods communiquent entre eux et vers Internet. En production, commencez par un **deny all** ingress/egress par namespace, puis autorisez explicitement DNS, dépendances nécessaires et flux d'ingress.

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny
  namespace: app
spec:
  podSelector: {}
  policyTypes: [Ingress, Egress]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-dns
  namespace: app
spec:
  podSelector: {}
  policyTypes: [Egress]
  egress:
    - to:
        - namespaceSelector:
            matchLabels:
              kubernetes.io/metadata.name: kube-system
          podSelector:
            matchLabels:
              k8s-app: kube-dns
      ports:
        - protocol: UDP
          port: 53
        - protocol: TCP
          port: 53
```

> **Piège**
> Les `NetworkPolicy` ne sont appliquées que par le CNI. Le CNI par défaut de `kind` (kindnet) ne les applique pas dans de nombreuses configurations ; installez Calico, Cilium ou un autre CNI compatible (par exemple `minikube --cni=calico`), ou vérifiez explicitement votre CNI par un test réel avant de croire qu'un `default-deny` protège quoi que ce soit. Un cluster où les politiques sont « appliquées » mais non « enforced » donne une fausse assurance.

Cilium (avec ou sans service mesh) apporte des politiques de couche 7 (HTTP, DNS, identité), l'observabilité réseau et le mTLS via SPIFFE. Un maillage de services (Istio, Linkerd, Cilium) apporte le mTLS, l'autorisation par identité de charge de travail et des politiques d'accès entre services. Ce sont des investissements justifiés par le besoin de **zero trust** interne ; ne les déployez pas sans compétence d'exploitation.

Le sémantique des NetworkPolicy surprend souvent : il n'existe pas de règle de refus explicite. Une politique qui sélectionne un Pod et déclare `policyTypes: [Ingress, Egress]` avec une section vide isole ce Pod pour la direction concernée ; les règles de plusieurs politiques applicables s'**additionnent** (union des autorisations). Pour une communication A vers B, il faut donc que la politique d'A autorise l'egress vers B **et** que celle de B autorise l'ingress depuis A. Oublier l'un des deux côtes produit un time-out difficile à lire : les logs applicatifs ne montrent rien, le DNS peut échouer lui aussi si l'egress vers `kube-dns` n'est pas autorisé. Dans un cluster multi-tenant, les labels utilisés par les sélecteurs doivent être protégés (RBAC sur les Pods, admission) : un tenant qui peut étiqueter son Pod avec le label d'un autre namespace peut contourner l'intention de la politique. Enfin, la politique DNS ne filtre pas les noms résolus ; pour limiter l'exfiltration par DNS ou l'accès à des domaines arbitraires, il faut une politique L7 (Cilium) ou un résolveur qui applique une liste blanche, sinon l'egress autorisé vers le DNS reste un canal de sortie.

## 6.4 Admission : exécuter les politiques

Les politiques d'admission sont le point d'application qui transforme « nous avons des règles » en « le cluster refuse ce qui ne respecte pas les règles ». Options en 2026 :

- **Pod Security Admission** : intégré, simple, couvre le socle `restricted`. À activer partout où c'est possible.
- **Kyverno** : politiques YAML natives de Kubernetes, validation, mutation, génération, suppression de ressources, et **vérification d'images signées** (`verifyImages`, ou `ImageValidatingPolicy` selon la version). Vérifiez la syntaxe contre la version installée.
- **OPA Gatekeeper** : politiques Rego, très expressives, adaptées aux organisations qui maîtrisent déjà OPA/Conftest.
- **ValidatingAdmissionPolicy / CEL** : politiques déclaratives intégrées à Kubernetes, sans contrôleur tiers, utiles pour des règles simples à coût d'exploitation nul.

### Exemple de ValidatingAdmissionPolicy (CEL)

```yaml
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicy
metadata:
  name: images-par-digest
spec:
  failurePolicy: Fail
  matchConstraints:
    resourceRules:
      - apiGroups: [""]
        apiVersions: ["v1"]
        operations: ["CREATE", "UPDATE"]
        resources: ["pods"]
  validations:
    - expression: "object.spec.containers.all(c, c.image.contains('@sha256:') && !c.image.matches(':latest$'))"
      message: "Les images doivent être référencées par digest et ne peuvent pas utiliser le tag :latest."
---
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicyBinding
metadata:
  name: images-par-digest-binding
spec:
  policyName: images-par-digest
  validationActions: [Deny]
```

Cette politique est déclarative, sans webhook tiers, et bloquante (`validationActions: [Deny]`). Elle ne vérifie pas la signature : pour cela, il faut une politique Kyverno/Gatekeeper ou un webhook de vérification (Sigstore policy-controller) qui interroge le registre et vérifie le certificat et les attestations.

L'ordre d'admission de Kubernetes importe pour raisonner sur les politiques. La requête passe d'abord par les plugins de mutation (les valeurs par défaut sont injectées, un sidecar ou des labels peuvent être ajoutés), puis par la validation, avant l'écriture dans etcd. Une politique qui inspecte un champ absent avant mutation verra l'état brut ; une politique qui exige une ressource dérivée doit s'assurer que le contrôleur de mutation a bien tourné. ValidatingAdmissionPolicy/CEL évalue des expressions sur l'objet et peut aussi comparer l'ancien et le nouveau (`oldObject`) pour interdire certaines modifications, mais elle n'a pas accès au registre ni aux services externes : elle ne peut pas vérifier une signature. Les webhooks, eux, ont un `failurePolicy` (`Ignore` ou `Fail`), un `timeoutSeconds` et une portée (`namespaceSelector`, `objectSelector`). Un webhook de vérification en `Fail` qui interroge un registre inaccessible bloque toute création de Pod dans son périmètre ; en `Ignore`, il laisse passer une image non vérifiée dès que le backend tombe. La bonne pratique est de limiter le périmètre aux namespaces applicatifs, d'exclure `kube-system` et les opérateurs, de surveiller la disponibilité du webhook, et de tester régulièrement le refus avec un manifeste non signé. CEL peut aussi avoir un coût d'évaluation ; gardez les expressions simples et couvrez `containers` comme `initContainers` et `ephemeralContainers`.

### Exemple Kyverno : exiger un digest et une signature

```yaml
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: supply-chain-app
spec:
  validationFailureAction: Enforce
  background: true
  rules:
    - name: exiger-digest
      match:
        any:
          - resources:
              kinds: [Pod]
      validate:
        message: "L'image doit être référencée par un digest sha256."
        pattern:
          spec:
            containers:
              - image: "*@sha256:*"

    - name: verifier-signature
      match:
        any:
          - resources:
              kinds: [Pod]
      verifyImages:
        - imageReferences:
            - "ghcr.io/acme/*"
          attestors:
            - entries:
                - keyless:
                    subject: "https://github.com/acme/app/.github/workflows/release.yml@refs/tags/v*"
                    issuer: "https://token.actions.githubusercontent.com"
```

Pour un TP hors ligne ou un registre privé, remplacez `keyless` par une clé publique (`keys.publicKeys`) ou une autorité de certification privée. En production, préférez `keyless` avec une identité de workflow précise, et ajoutez la vérification d'une **attestation de provenance** (dépôt, workflow, builder) pour ne pas accepter une image signée par un autre pipeline.

> **Piège**
> Les politiques `verifyImages` en mode `Audit` ne bloquent rien : vérifiez que `validationFailureAction` (ou l'équivalent selon la version de Kyverno) est en `Enforce`, testez avec une image non signée, et contrôlez que la politique ne s'applique pas par erreur aux namespaces système (`kube-system`, opérateurs) au risque de casser le cluster. Un webhook d'admission mal configuré (`failurePolicy: Fail` et backend indisponible) peut aussi bloquer tout le cluster : surveillez les webhooks et prévoyez une procédure de secours.

**Autres garde-fous d'admission utiles** : interdiction des `hostPath`, `hostNetwork`, `hostPID`, conteneurs privilégiés, montée du socket Docker/containerd, ajout de capacités, images provenant de registres non autorisés, absence de `limits`/`requests`, namespaces réservés, Ingress wildcard, `LoadBalancer` non approuvé, création de ClusterRoleBinding par des tenants, montage des jetons de ServiceAccount. Pour les charges par lot, appliquez aussi des quotas (`ResourceQuota`, `LimitRange`) pour éviter l'épuisement de ressources.

### Vérification à la création du Pod

Le contrôleur d'admission reçoit le Pod **avant** son enregistrement dans etcd, donc **avant** la planification par le scheduler et **avant** l'exécution par le kubelet. Pour la signature, le webhook peut inspecter le manifeste (digest) et, selon sa configuration, interroger le registre pour vérifier la signature, le certificat, l'identité et éventuellement les attestations ; le pull effectif de l'image reste ensuite réalisé par le kubelet sur le nœud choisi. Points d'attention :

- **Le webhook doit avoir accès au registre** (réseau, authentification, TLS). Un registre privé inaccessible transforme chaque création de Pod en échec si `failurePolicy: Fail` ; isolez les namespaces système.
- **Vérifiez le digest, pas le tag** : l'image peut être résolue par tag au moment de la vérification puis changer avant le pull. Le policy-controller/Kyverno doit résoudre le digest et l'épingler, ou exiger un digest dans le manifeste.
- **Les images système** (`kube-system`, CNI, CSI, opérateurs) doivent avoir une politique dédiée, sinon vous ne pourrez plus faire tourner le cluster.

## 6.5 GitOps : sécuriser la chaîne de déploiement

Argo CD et Flux appliquent l'état déclaré du dépôt Git dans le cluster. Ils deviennent donc une cible de premier ordre : qui contrôle le dépôt (ou la clé du cluster) contrôle la production.

Le modèle de menace de GitOps est celui d'une chaîne de confiance qui traverse trois domaines : le dépôt et ses auteurs, le contrôleur GitOps et ses identifiants, l'API server et l'admission. Un attaquant qui obtient un commit sur le dépôt de déploiement (via un compte de mainteneur, une PR approuvée trop vite ou une clé de déploiement) peut créer un Pod privilégié ou modifier une politique. Le contrôleur GitOps, lui, possède un compte de service souvent large dans le cluster ; s'il est compromis, il applique tout ce que l'attaquant veut, même sans accès au dépôt. La réconciliation ajoute un risque de « dérive invisible » : une modification manuelle dans le cluster est soit écrasée (ce qui casse des procédures non documentées), soit conservée si le contrôleur ne la gère pas, et dans les deux cas l'écart entre Git et la réalité peut devenir une porte d'entrée. Enfin, l'admission reste dans le chemin : un manifeste malveillant dans Git ne doit pas pouvoir créer un Pod privilégié ou utiliser une image non signée. C'est pourquoi les politiques d'admission et les règles d'approbation des dépôts de déploiement sont complémentaires, et pourquoi l'auto-réparation doit être couplée à une alerte sur les changements inattendus.

- **Séparer les dépôts** : dépôt applicatif ≠ dépôt de configuration/manifests ≠ dépôt de politiques. Credentials et accès distincts par environnement.
- **Argo CD** : SSO et RBAC granulaires, `admin.enabled: false`, suppression des comptes par défaut, `AppProject` avec sources, destinations et namespaces autorisés, restriction des `clusterResourceWhitelist`, désactivation des ressources `ApplicationSet` non contrôlées, mises à jour régulières (les versions d'Argo CD ont eu des CVE critiques, notamment des contournements de permissions).
- **Flux** : `Kustomization` et `HelmRelease` limités en sources et namespaces, `decryption` SOPS avec clés bien gérées, contrôle RBAC du contrôleur.
- **Signature de Git** : commits signés et revue obligatoire ; à terme, vérification cryptographique des sources (par exemple avec gittuf ou des politiques de vérification de signatures) avant réconciliation.
- **Secrets** : pas de secret en clair dans Git. Utilisez SOPS+age, Sealed Secrets ou External Secrets avec le coffre central.
- **Dérive** : activez la détection de dérive et alertez, ou l'auto-réparation si votre modèle opérationnel le permet ; une dérive non détectée est souvent le signe d'une action manuelle non tracée.
- **Images** : les manifests référencent des **digests** signés ; un contrôleur d'admission vérifie la signature au moment de la création du Pod. Un tag `latest` ou un tag mutable dans Git annule de fait la politique.

**Exemple d'AppProject Argo CD minimisant la surface** :

```yaml
apiVersion: argoproj.io/v1alpha1
kind: AppProject
metadata:
  name: app-prod
  namespace: argocd
spec:
  description: "Applications de production"
  sourceRepos:
    - "https://github.com/acme/deploy-prod.git"
  destinations:
    - namespace: app
      server: https://kubernetes.default.svc
  clusterResourceWhitelist: []
  namespaceResourceBlacklist:
    - group: ""
      kind: Secret
  roles:
    - name: read-only
      policies:
        - p, proj:app-prod:read-only, applications, get, app-prod/*, allow
```

## 6.6 Posture du plan de contrôle et du nœud

- **API server** : exposition restreinte (pas d'IP publique, ou réseau autorisé et authentification forte), audit logs envoyés hors du cluster, chiffrement des secrets avec KMS, désactivation des anonymes (`--anonymous-auth=false` sur le kubelet et l'API server selon la distribution), admission plugins à jour.
- **CIS Benchmarks** : `kube-bench` pour le plan de contrôle et les nœuds ; `kubescape` ou `trivy k8s` pour une vue posture et des risques.
- **Nœuds** : systèmes d'exploitation immuables et minimaux si possible (Talos, Bottlerocket, Flatcar), mises à jour planifiées, SSH restreint ou désactivé, kubelet configuré avec rotation des certificats et autorisation RBAC (`--authorization-mode=Webhook`), conteneur runtime durci.
- **etcd** : accès client TLS, sauvegardes chiffrées et testées, pas d'exposition réseau. Testez la restauration, pas seulement la sauvegarde.
- **Secrets** : chiffrés au repos, RBAC restreint, jamais dans les ConfigMaps, rotation, préférence pour les identités de charge de travail à la place des secrets statiques.
- **Multi-tenancy** : namespaces par équipe, quotas, politiques réseau, admission, pas de clusters partagés entre tenants de confiance très différente sans isolation forte (nœuds dédiés, politiques strictes, RuntimeClass, sandboxes).

**Exemple de politique réseau par application** (à compléter) : autoriser l'ingress uniquement depuis l'ingress controller vers le port 8080, autoriser l'egress uniquement vers le DNS et la base de données, refuser tout le reste.

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: app-allow
  namespace: app
spec:
  podSelector:
    matchLabels: {app: app}
  policyTypes: [Ingress, Egress]
  ingress:
    - from:
        - namespaceSelector:
            matchLabels: {kubernetes.io/metadata.name: ingress-nginx}
      ports:
        - protocol: TCP
          port: 8080
  egress:
    - to:
        - namespaceSelector:
            matchLabels: {kubernetes.io/metadata.name: kube-system}
      ports:
        - protocol: UDP
          port: 53
        - protocol: TCP
          port: 53
    - to:
        - podSelector:
            matchLabels: {app: postgres}
      ports:
        - protocol: TCP
          port: 5432
```

## 6.7 Détection à l'exécution : Falco, Tetragon, eBPF

Les contrôles de configuration et l'admission ne suffisent pas : une image conforme peut exécuter un binaire inattendu ou faire une connexion sortante malveillante. La sécurité runtime observe les comportements (appels système, réseau, processus) via eBPF ou modules noyau et produit des événements exploitables.

- **Falco** : règles comportementales (shell dans un conteneur, écriture dans `/etc`, lecture de `/proc/*/environ`, connexion vers une IP non autorisée, montage, `setuid`, accès au jeton de ServiceAccount, etc.). Déployez-le en DaemonSet, routez les alertes vers le SIEM, ajustez les règles pour réduire le bruit, écrivez des règles par application.
- **Tetragon** (Cilium) : observation et application de politiques eBPF, blocage en ligne (`kill` d'un processus, refus d'accès réseau), traçabilité des accès fichiers/réseau, adapté aux environnements à haute exigence.
- **Intégration** : les événements runtime ont une valeur maximale quand ils sont corrélés aux métadonnées Kubernetes (namespace, workload, image, digest, identité). Sans contexte, une alerte « shell détecté » est inexploitable.

### Exemple de règles Falco

```yaml
- rule: Terminal shell in container
  desc: Un shell interactif a été lancé dans un conteneur
  condition: spawned_process and container and proc.name in (bash, sh, dash) and proc.tty != 0
  output: >-
    Shell interactif dans un conteneur
    (user=%user.name container=%container.name image=%container.image.repository
     digest=%container.image.digest namespace=%k8s.ns.name pod=%k8s.pod.name
     cmd=%proc.cmdline parent=%proc.pname)
  priority: Notice
  tags: [container, shell]

- rule: Lecture du jeton de ServiceAccount
  desc: Un processus lit le jeton monté du ServiceAccount
  condition: open_read and container and fd.name startswith /var/run/secrets/kubernetes.io/serviceaccount
  output: >-
    Jeton de ServiceAccount lu
    (user=%user.name proc=%proc.name cmd=%proc.cmdline container=%container.name
     namespace=%k8s.ns.name pod=%k8s.pod.name image=%container.image.repository)
  priority: Warning
  tags: [container, kubernetes, credential-access]
```

**Lecture d'une alerte** : `Shell interactif dans un conteneur (user=root container=app image=... digest=sha256:... namespace=app pod=app-... cmd=sh parent=containerd-shim)` indique un shell lancé dans un conteneur. Est-ce un `kubectl exec` légitime de débogage, un job de maintenance, ou une intrusion ? L'alerte seule ne le dit pas : corrélez avec les journaux d'audit Kubernetes (`pods/exec`), l'identité qui a exécuté la commande, et le comportement qui suit (lecture de secrets, connexions sortantes, téléchargement). Une règle « shell » en `Notice` est un signal ; le passage à l'action dépend de la politique de l'organisation.

> **Risque 2026 : un scanneur dans le cluster**
> Les charges malveillantes modernes ciblent la CI (vol de jetons, exfiltration de secrets) et les développeurs (scripts d'installation). Côté Kubernetes, les événements à surveiller en priorité sont : processus inattendus dans un conteneur, accès aux secrets et aux variables d'environnement, appels à l'API server depuis un Pod applicatif, résolution DNS anormale, connexions sortantes vers des destinations inconnues, montages de volumes sensibles, création de Pods depuis un ServiceAccount applicatif. Pour une réponse structurée, voir le Module 8.

## 6.8 TP 6 : Cluster durci de bout en bout

**Objectif** : appliquer les contrôles de bout en bout sur un cluster local et vérifier chaque refus (admission, réseau, RBAC, jeton, runtime).

**Prérequis** : `minikube` (driver Docker), `kubectl`, `helm`, `cosign` et l'image signée du TP 5 (ou une image équivalente). Le CNI doit appliquer les NetworkPolicy : `minikube --cni=calico` est utilisé ici. Avec `kind`, le CNI par défaut n'applique pas les NetworkPolicy ; installez Calico/Cilium ou sautez l'étape réseau.

### Étape 1 : Cluster et namespace (15 min)

```bash
minikube start --cni=calico --driver=docker \
  --insecure-registry="host.minikube.internal:5000"
kubectl create namespace app
kubectl label namespace app \
  pod-security.kubernetes.io/enforce=restricted \
  pod-security.kubernetes.io/enforce-version=latest \
  pod-security.kubernetes.io/audit=restricted \
  pod-security.kubernetes.io/warn=restricted
```

Si vous réutilisez le registre local du TP 5, vérifiez que `host.minikube.internal:5000` répond depuis minikube (`minikube ssh -- 'wget -qO- http://host.minikube.internal:5000/v2/'`). Sinon, construisez une image minimale, poussez-la sur le registre et récupérez le digest.

```bash
mkdir -p tp6 && cd tp6
cat > Dockerfile <<'EOF'
FROM nginxinc/nginx-unprivileged:1.27-alpine
EOF
docker build -t localhost:5000/app:v1 .
DIGEST=$(docker push localhost:5000/app:v1 | awk '/digest:/ {print $3}')
echo "$DIGEST"
# Pour Kyverno, signez cette image (clé du TP 5 ou keyless) :
# cosign sign --yes --key ../tp5/cosign.key --tlog-upload=false --allow-insecure-registry "localhost:5000/app@${DIGEST}"
```

### Étape 2 : Prouver le refus PSS (20 min)

```bash
kubectl apply -n app -f - <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: bad
spec:
  containers:
    - name: bad
      image: nginx:latest
      securityContext:
        privileged: true
EOF
```

**Résultat attendu** : `Error from server (Forbidden): error when creating ... pods "bad" is forbidden: violates PodSecurity "restricted:latest": allowPrivilegeEscalation != false (container "bad" must set securityContext.allowPrivilegeEscalation=false), ... privileged (container "bad" must not set securityContext.privileged=true), runAsNonRoot != true ...`. Le Pod n'est pas créé. Créez maintenant le Pod conforme avec l'image par digest, le ServiceAccount `app` et le système de fichiers en lecture seule :

```bash
REG=host.minikube.internal:5000
cat > app-pod.yaml <<'EOF'
apiVersion: v1
kind: ServiceAccount
metadata:
  name: app
  namespace: app
automountServiceAccountToken: false
---
apiVersion: v1
kind: Pod
metadata:
  name: app
  namespace: app
  labels: {app: app}
spec:
  serviceAccountName: app
  automountServiceAccountToken: false
  securityContext:
    runAsNonRoot: true
    runAsUser: 101
    runAsGroup: 101
    seccompProfile:
      type: RuntimeDefault
  containers:
    - name: app
      image: __IMAGE__
      ports:
        - containerPort: 8080
      securityContext:
        allowPrivilegeEscalation: false
        readOnlyRootFilesystem: true
        capabilities:
          drop: ["ALL"]
      resources:
        requests: {cpu: 50m, memory: 64Mi}
        limits: {cpu: 500m, memory: 256Mi}
      volumeMounts:
        - name: tmp
          mountPath: /tmp
  volumes:
    - name: tmp
      emptyDir: {}
EOF
sed -i "s|__IMAGE__|${REG}/app@${DIGEST}|" app-pod.yaml
kubectl apply -f app-pod.yaml
kubectl wait --for=condition=Ready pod/app -n app --timeout=90s
kubectl get pod app -n app -o jsonpath='{.spec.containers[0].image}{"\n"}'
# host.minikube.internal:5000/app@sha256:...
```

**Résultat attendu** : le Pod devient `Ready`. S'il reste en `ImagePullBackOff`, le registre n'est pas joignable depuis minikube ou l'insecure-registry n'est pas pris en compte : voir le dépannage.

### Étape 3 : Vérifier le jeton et le RBAC (15 min)

```bash
kubectl exec -n app app -- sh -c 'ls -la /var/run/secrets/kubernetes.io/serviceaccount 2>&1 || true'
# ls: /var/run/secrets/kubernetes.io/serviceaccount: No such file or directory

kubectl auth can-i list secrets --as=system:serviceaccount:app:app -n app
# no

kubectl auth can-i create pods --as=system:serviceaccount:app:app -n app
# no

kubectl auth can-i --list --as=system:serviceaccount:app:app -n app
# Ressources: aucune (ou uniquement des droits non sensibles si vous en avez ajouté)
```

Ajoutez ensuite un `Role`/`RoleBinding` de lecture des Pods à ce SA et montrez que `can-i list pods` devient `yes`, tandis que `get secrets` reste `no`. Comprenez pourquoi `create pods` est presque équivalent à `cluster-admin` dans un namespace : un Pod créé peut monter n'importe quel ServiceAccount du namespace, y compris un SA plus privilégié.

### Étape 4 : Réseau : refus par défaut et autorisation explicite (20 min)

```bash
kubectl apply -n app -f - <<'EOF'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny
  namespace: app
spec:
  podSelector: {}
  policyTypes: [Ingress, Egress]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-dns
  namespace: app
spec:
  podSelector: {}
  policyTypes: [Egress]
  egress:
    - to:
        - namespaceSelector:
            matchLabels:
              kubernetes.io/metadata.name: kube-system
          podSelector:
            matchLabels:
              k8s-app: kube-dns
      ports:
        - protocol: UDP
          port: 53
        - protocol: TCP
          port: 53
EOF

kubectl run client -n app --image=nicolaka/netshoot:v0.13 --restart=Never --command -- sleep 3600
kubectl wait --for=condition=Ready pod/client -n app --timeout=90s
IP=$(kubectl get pod app -n app -o jsonpath='{.status.podIP}')
kubectl exec -n app client -- curl -sS --max-time 3 "http://${IP}:8080" >/dev/null; echo "exit=$?"
# exit=28 (timeout) : le trafic Pod -> Pod est bloqué par default-deny

kubectl apply -n app -f - <<'EOF'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-client-to-app
  namespace: app
spec:
  podSelector:
    matchLabels: {app: app}
  policyTypes: [Ingress]
  ingress:
    - from:
        - podSelector:
            matchLabels: {access: client}
      ports:
        - protocol: TCP
          port: 8080
EOF
kubectl label pod client -n app access=client
kubectl exec -n app client -- curl -sS --max-time 3 -o /dev/null -w '%{http_code}\n' "http://${IP}:8080"
# 200  (ou 403/404 selon l'image, mais la connexion aboutit)
```

**Résultat attendu** : timeout sans autorisation, code HTTP sans erreur de connexion après autorisation. Si le premier `curl` réussit avant toute politique, votre CNI n'applique pas les NetworkPolicy : vérifiez Calico/Cilium.

### Étape 5 : Admission Kyverno : digest et signature (30 min)

Installez Kyverno (version épinglée, par exemple via Helm) puis appliquez la politique. Pour le TP, utilisez la clé publique du TP 5 ; en production, remplacez par `keyless` avec l'identité de votre workflow de release.

```bash
helm repo add kyverno https://kyverno.github.io/kyverno/
helm repo update
helm install kyverno kyverno/kyverno -n kyverno --create-namespace --version <version-epinglee>
kubectl wait --for=condition=Ready pod -l app.kubernetes.io/component=admission-controller -n kyverno --timeout=180s
```

```yaml
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: verifier-image-app
spec:
  validationFailureAction: Enforce
  background: false
  rules:
    - name: verifier-signature
      match:
        any:
          - resources:
              kinds: [Pod]
              namespaces: [app]
      verifyImages:
        - imageReferences:
            - "host.minikube.internal:5000/app*"
          attestors:
            - entries:
                - keys:
                    publicKeys: |-
                      -----BEGIN PUBLIC KEY-----
                      <contenu de cosign.pub>
                      -----END PUBLIC KEY-----
```

Testez :

1. Le Pod `app` conforme (image signée) doit être admis.
2. Reconstruisez une image modifiée, poussez-la sous un nouveau digest **sans la signer**, créez un Pod qui l'utilise : il doit être refusé par Kyverno.
3. Créez un Pod avec un tag mobile (`host.minikube.internal:5000/app:v1`) : la politique de digest (section 6.4) ou Kyverno doit le refuser.

**Résultat attendu (refus)** : `admission webhook "validate.kyverno.svc-fail" denied the request: ... image signature verification failed` ou un message de politique `L'image doit être référencée par un digest sha256`. Vérifiez les logs Kyverno en cas d'erreur de clé ou d'accès au registre.

### Étape 6 : Posture et runtime (35 min)

**kube-bench** (exécuté comme Job, version épinglée) :

```bash
kubectl apply -f https://raw.githubusercontent.com/aquasecurity/kube-bench/<tag-epingle>/job.yaml
kubectl wait --for=condition=complete job/kube-bench --timeout=180s
kubectl logs job/kube-bench | grep -E '^\[(FAIL|WARN)\]' | head -20
```

**Résultat attendu** : des `[WARN]` et `[FAIL]` liés à la configuration du plan de contrôle et des nœuds (fichiers de configuration, permissions, options de l'API server, kubelet, etc.). Listez 5 écarts, expliquez le risque et la correction pour chacun. `trivy k8s --report summary cluster` complète par une vue orientée risques (images vulnérables, secrets, RBAC).

**Falco** : déployez-le avec Helm et ajoutez les règles de la section 6.7 via un fichier de valeurs :

```yaml
# values-falco.yaml
customRules:
  custom_rules.yaml: |-
    - rule: Terminal shell in container
      desc: Un shell interactif a été lancé dans un conteneur
      condition: spawned_process and container and proc.name in (bash, sh, dash) and proc.tty != 0
      output: >-
        Shell interactif (user=%user.name container=%container.name image=%container.image.repository
        namespace=%k8s.ns.name pod=%k8s.pod.name cmd=%proc.cmdline parent=%proc.pname)
      priority: Notice
      tags: [container, shell]
```

```bash
helm repo add falcosecurity https://falcosecurity.github.io/charts
helm repo update
helm upgrade --install falco falcosecurity/falco -n falco --create-namespace \
  -f values-falco.yaml --set driver.kind=modern_ebpf --set tty=true
# Déclencher un shell interactif
kubectl exec -n app -it app -- sh
# (quitter avec exit)
kubectl logs -n falco -l app.kubernetes.io/name=falco -c falco --tail=50 | grep -i 'Shell interactif'
```

**Résultat attendu** : une ligne d'alerte contenant `Shell interactif`, le namespace `app`, le pod `app`, l'image et le digest, la commande `sh` et le processus parent. Si aucun événement n'apparaît, vérifiez que le driver Falco fonctionne (`kubectl logs` du pod Falco), que l'image du conteneur est bien celle de `app` et que vous avez utilisé `-it` (TTY). Rédigez la première étape de réponse : corréler avec l'audit Kubernetes `pods/exec` pour savoir qui a lancé le shell et depuis quelle identité.

### Étape 7 : Optionnel : GitOps (20 min)

Installez Argo CD (version épinglée), désactivez l'admin local, configurez SSO ou un compte RBAC en lecture seule, créez un `AppProject` limité au namespace `app` et vérifiez qu'un manifeste qui cible `kube-system` ou une ressource hors périmètre est refusé à la synchronisation. Vérifiez aussi que les manifests référencent des digests et que la politique d'admission s'applique aux Pods créés par Argo CD (même chemin d'admission que les Pods manuels).

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| Pod en `ImagePullBackOff` depuis le registre local | `insecure-registry` non pris en compte, registre non exposé ou alias `host.minikube.internal` | Recréer minikube avec `--insecure-registry`, vérifier `curl http://host.minikube.internal:5000/v2/` depuis minikube, vérifier le pare-feu de l'hôte |
| Pod conforme en `CrashLoopBackOff` avec `readOnlyRootFilesystem` | L'application écrit dans le rootfs (cache, pid, logs) | Ajouter un `emptyDir` ciblé ou configurer l'application pour écrire dans `/tmp` |
| Kyverno refuse l'image signée | Clé publique mal collée, mauvais digest, signature absente du registre, image pas encore poussée | Vérifier `cosign verify` depuis l'hôte, `cosign tree`, les logs Kyverno, l'indentation de la clé PEM |
| La politique Kyverno bloque les Pods système | `match` trop large | Ajouter `namespaces` ou `exclude` pour `kube-system`, `kyverno`, `falco` ; tester avant `Enforce` |
| `curl` Pod-à-Pod réussit malgré `default-deny` | CNI sans support NetworkPolicy | Utiliser minikube `--cni=calico` ou installer Calico/Cilium/Cilium ; vérifier les politiques avec `kubectl get netpol` |
| Falco ne remonte rien | Driver eBPF non chargé, règle non chargée, shell non interactif | Consulter les logs Falco, essayer `driver.kind=ebpf` ou `modern_ebpf` selon le noyau, utiliser `kubectl exec -it` |
| `kubectl exec` échoue | PSS restreint ou RBAC, ou conteneur sans shell (distroless) | C'est parfois le comportement attendu ; utiliser un Pod de debug avec un shell et un ServiceAccount sans privilèges |
| La politique CEL refuse tout | Expression trop stricte ou champ absent (initContainers non couverts) | Tester avec `kubectl --dry-run=server`, couvrir `containers` et `initContainers`, vérifier la version Kubernetes |

**Critères de réussite** : les refus sont observables (admission, réseau, RBAC, jeton) ; la politique de signature est en `Enforce` et testée positivement et négativement ; les images de production sont par digest ; un événement runtime est corrélé à un workload précis ; aucune correction n'a cassé les namespaces système.

## 6.9 Vérifiez votre compréhension

1. Pourquoi une image `distroless` réduit-elle la surface d'attaque, et quelles limites cela ne lève-t-il pas ?
2. Quelles sont les différences entre `privileged`, `baseline` et `restricted` dans les Pod Security Standards ?
3. Pourquoi un ServiceAccount avec `create pods` est-il presque aussi puissant qu'un administrateur dans un namespace ?
4. Pourquoi `automountServiceAccountToken: false` ne suffit-il pas à supprimer le risque lié au jeton ?
5. Que faut-il vérifier pour qu'une politique `verifyImages` soit réellement efficace ?
6. Pourquoi un `default-deny` NetworkPolicy peut-il être appliqué sans être respecté ?
7. Quels sont les avantages et les limites d'une règle Falco « shell dans un conteneur » ?
8. Pourquoi le chiffrement des Secrets dans etcd est-il critique, et pourquoi les sauvegardes etcd doivent-elles être protégées ?

**Éléments de réponse**

1. Elle supprime shell, gestionnaires de paquets et outils inutiles, ce qui réduit les CVE et les actions post-exploitation.
    - Elle ne protège pas contre un binaire applicatif vulnérable, une faille du noyau, une identité trop permissive, un volume sensible monté ou une erreur de configuration.

2. `privileged` n'impose aucune restriction :
    - `baseline` interdit les capacités dangereuses, `hostPath`, `hostNetwork`, `hostPID`, conteneurs privilégiés et quelques champs
    - `restricted` ajoute `runAsNonRoot`, `allowPrivilegeEscalation: false`, `capabilities.drop: ["ALL"]`, `seccompProfile: RuntimeDefault`, etc.

3. Parce qu'il peut créer un Pod qui monte n'importe quel ServiceAccount du namespace (ou un volume de secrets) et obtenir ainsi ses droits, voire s'exécuter sur un nœud selon les politiques
    - C'est une escalade horizontale et verticale.

4. Parce que l'application peut avoir besoin d'un jeton, qu'un jeton projeté peut être monté explicitement, ou qu'un autre volume (secret, configuration) contient des identifiants
    - Et un SA sans droits reste utile pour découvrir l'API si le montage est activé.
    - Le contrôle principal est le RBAC minimal et l'absence de secrets inutiles.

5. Le mode `Enforce`, la couverture exacte des namespaces/workloads, la vérification du digest, l'accès du webhook au registre, la politique d'identité (keyless ou clés), la vérification des attestations de provenance, et des tests positifs et négatifs.

6. Parce que l'application des NetworkPolicy dépend du CNI :
    - Certains CNI ignorent ces objets.
    - Il faut un CNI qui les supporte et vérifier par un test réel.

7. Avantage : signal simple et à faible bruit pour détecter un shell interactif.
    - Limites : un attaquant peut utiliser un binaire sans shell, un shell non interactif (`sh -c`), un `exec` sans TTY
    - Les équipes utilisent `kubectl exec` en exploitation, d'où le bruit
    - Il faut corréler avec l'audit et le comportement.

8. Sans chiffrement KMS, un accès à etcd (ou à une sauvegarde) expose tous les Secrets en clair.
    - Les sauvegardes contiennent l'ensemble de l'état du cluster et doivent être chiffrées, contrôlées, testées et conservées comme des données de production.


> **À retenir**
> - **Image minimale, non-root, en lecture seule, par digest, signée** : le socle.
> - **Admission = application** : PSS `restricted` + politiques (Kyverno/OPA/CEL) + vérification des signatures, testées en négatif.
> - **Réseau refusé par défaut**, identités de workload explicites, secrets chiffrés et minimisés.
> - **Runtime** : surveillez les comportements, pas seulement les configurations, et corréliez au contexte Kubernetes.
<!-- DETAIL:FIN -->
