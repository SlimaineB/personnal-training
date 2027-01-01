# Module 4 : Minimiser les vulnérabilités des microservices

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir**
>
> Le module 4 borne le rayon d'impact d'un Pod compromis. PSA `restricted` fixe le plancher de sécurité du Pod ; les Secrets se protègent par chiffrement au repos, RBAC étroit, montage en volume et rotation ; l'isolation multi-tenant combine namespaces, quotas, NetworkPolicy, pools de nœuds et runtimes sandboxés ; le chiffrement Pod-à-Pod se vérifie à deux niveaux, tunnel de nœud et mTLS d'identité ; et un workload durci se reconnaît à ses champs, pas à son intention.

## 3. La construction mentale

![Carte du chapitre : Module 4 : Minimiser les vulnérabilités des microservices](assets/parcours/04-microservice-vulnerabilities.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **4.1 Pod Security Standards en profondeur**
- **4.2 Secrets : comprendre le cycle de vie complet**
- **4.3 Isolation des charges et runtimes sandboxés**
- **4.4 Chiffrement Pod-à-Pod et maillage de services**
- **4.5 Durcir les workloads de bout en bout**

## 4. Le mécanisme réel

### 4.1 Pod Security Standards en profondeur

Les **Pod Security Standards** (PSS) définissent le contrat de sécurité d'un Pod ; **Pod Security Admission** (PSA) est le contrôleur intégré qui l'applique. PSA est un contrôleur **validating** : il évalue le Pod au moment de sa création ou de sa mise à jour, avant l'écriture dans etcd, et ne modifie rien. C'est une différence majeure avec un webhook mutating ou avec Kyverno : PSA ne peut pas compléter un `securityContext` manquant, il accepte ou refuse le Pod tel qu'il a été soumis. Il évalue le Pod final, après les mutations des autres contrôleurs d'admission, mais avant que le kubelet ne le voie. Un `Deployment` ou un `DaemonSet` peut donc être créé sans erreur alors que les Pods qu'il engendre sont refusés : le contrôleur réessaie en boucle et les événements du ReplicaSet ou du DaemonSet affichent les violations.

Les trois profils se distinguent par leur niveau d'exigence. `privileged` n'impose rien. `baseline` interdit les réglages dangereux : `privileged: true`, `hostNetwork`, `hostPID`, `hostIPC`, `hostPort`, `hostPath` hors types autorisés, `procMount: Unmasked`, les capabilities ajoutées au-delà d'une liste blanche, les volumes de type non autorisé et un `seccompProfile` `Unconfined`. `restricted` va plus loin : `runAsNonRoot`, `allowPrivilegeEscalation: false`, `capabilities.drop: ["ALL"]`, `seccompProfile` `RuntimeDefault` ou `Localhost`, `runAsUser` non nul, volumes autorisés uniquement, interdiction de `hostNetwork`, `hostPID`, `hostIPC` et `hostPort`. Certains contrôles de `baseline` sont tolérés différemment selon les versions ; lisez le message d'erreur plutôt que de deviner.

L'application se fait par labels de namespace, avec trois modes : `enforce` refuse, `audit` enregistre une violation sans bloquer, `warn` renvoie un avertissement à l'appelant. Un namespace sans label reste en `privileged` implicite : c'est le trou le plus courant. La séquence recommandée est `audit` et `warn` d'abord, pour mesurer l'impact sur les charges existantes, puis `enforce` après correction. Les messages PSA nomment le champ fautif et le conteneur, par exemple `allowPrivilegeEscalation != false`. Corrigez le `securityContext` au niveau du Pod ou du conteneur ; ne dégradez pas tout le namespace parce qu'un DaemonSet système échoue. Isolez ce composant dans un namespace dédié avec un profil adapté et une exemption documentée.

Deux réglages fins méritent attention. Les labels `*-version: latest` suivent la version de l'apiserver et peuvent changer de comportement lors d'une montée : pour un cluster stable, épinglez la version du profil (`enforce-version: v1.37`) et mettez-la à jour consciemment. Les exemptions PSA se configurent dans `AdmissionConfiguration` passé à l'apiserver (`--admission-control-config-file`) et peuvent cibler des namespaces, utilisateurs ou groupes ; elles sont utiles pour les composants système mais doivent être étroites et revues. Un changement de label `enforce` ne réécrit pas les Pods existants : il faut les recréer pour qu'ils soient évalués. Enfin, PSA ne couvre ni les limites de ressources, ni les images, ni les signatures, ni le réseau, ni les Secrets : un Pod `restricted` peut parfaitement tirer une image `:latest` vulnérable ou monter un Secret trop permissif.

Un exemple chiffré : dans un cluster de soixante namespaces, appliquer `restricted` en `enforce` directement sur tous les namespaces casse en général une dizaine de composants d'infrastructure et quelques applications qui écrivent dans leur rootfs ou tournent en root. La démarche en deux semaines (audit sur tous, correction des charges, isolement des composants système, puis enforce) coûte moins cher qu'un retour en arrière d'urgence. En examen, une tâche typique demande de corriger un Pod refusé par PSA : lisez le message, ajoutez les champs manquants (`runAsNonRoot`, `allowPrivilegeEscalation: false`, `drop: ["ALL"]`, `seccompProfile`), ajoutez un volume pour les écritures légitimes, puis vérifiez avec `kubectl apply --dry-run=server` et les événements.

### 4.2 Secrets : comprendre le cycle de vie complet

Un Secret Kubernetes est un objet encodé en **base64** dans son champ `data` ; le base64 est réversible et ne chiffre rien. Sans configuration, un Secret se lit en clair dans etcd et dans `kubectl get secret -o yaml`. Le risque principal n'est donc pas le transport TLS entre vous et l'apiserver, mais **qui peut lire l'objet** et **où il est stocké**. Les chemins d'exposition sont nombreux : un accès RBAC `get secrets` trop large, un snapshot etcd non chiffré, un manifeste committé dans Git, une variable d'environnement affichée par une page de diagnostic, un log de crash qui imprime la configuration, un volume partagé.

La protection se pense par couches. **Au repos**, l'`EncryptionConfiguration` de l'apiserver déclare un fournisseur (`aescbc`, `aesgcm`, ou **KMS**) et une liste ordonnée de clés : la première chiffre les nouvelles écritures, les suivantes permettent de déchiffrer les anciennes. Une rotation consiste à ajouter une clé en tête, à réécrire les Secrets, puis à retirer l'ancienne après vérification. Avec KMS, l'apiserver ne détient pas la clé en clair : il l'enveloppe auprès d'un service externe, ce qui ajoute une dépendance de disponibilité au démarrage et à la rotation. Testez toujours que l'apiserver redémarre avec la configuration et que les Secrets existants restent lisibles ; une clé perdue rend les Secrets illisibles, ce qui est pire qu'une fuite. **En transit**, TLS vers l'apiserver et le kubelet, sans désactiver la vérification. **À l'accès**, un RBAC minimal, un verbe `get` sur des noms précis quand c'est possible, pas de `list` ni `watch` inutiles, et des namespaces séparés.

Côté Pod, préférez un volume Secret monté en lecture seule plutôt qu'une variable d'environnement. Un fichier peut avoir un `defaultMode` restrictif (`0440`), n'apparaît pas dans l'environnement du processus et n'est pas répliqué dans un dump d'environnement ; un `subPath` fige toutefois le fichier au démarrage, et l'application doit relire le fichier pour bénéficier d'une mise à jour. Un Secret `immutable: true` ne peut plus être modifié : c'est une protection contre les altérations silencieuses, mais la rotation impose de créer un nouveau Secret et de redémarrer les Pods. Ne mettez jamais un Secret dans Git, même dans un dépôt privé ; s'il y est arrivé, considérez-le compromis et révoquez-le, car le retirer du dernier commit ne l'efface ni de l'historique, ni des clones, ni des caches.

Un exemple concret : une équipe stocke une chaîne de connexion de base de données dans un ConfigMap « parce que c'est plus simple ». Le ConfigMap est lisible par tous les Pods du namespace via RBAC et par toute personne ayant `get configmaps` ; la valeur fuit dans les journaux de l'application. Un Secret correctement monté, chiffré au repos et limité par `resourceNames` réduit la surface sans supprimer le besoin de rotation. Sur une centaine de Secrets, identifiez ceux qui ne sont plus utilisés, ceux qui ne sont pas immuables, ceux dont la clé de chiffrement n'est pas KMS : chaque catégorie est un chantier priorisé.

### 4.3 Isolation des charges et runtimes sandboxés

Un **namespace** est une frontière logique pour les noms et pour RBAC, pas une frontière de sécurité du noyau. Deux Pods de deux locataires sur le même nœud partagent le noyau, les interfaces réseau de l'hôte, souvent le stockage local et les capabilities du runtime. Si l'un des locataires peut créer un Pod privilégié, monter un `hostPath`, utiliser le socket du runtime ou exploiter une faille kernel, il peut atteindre l'hôte et donc les Pods de l'autre. L'isolation **multi-tenant** combine donc plusieurs contrôles : RBAC et admission pour empêcher les objets dangereux, Pod Security pour le `securityContext`, NetworkPolicy pour le réseau, quotas pour les ressources, pools de nœuds dédiés ou runtime sandboxé pour les charges les plus exposées.

Les ressources **cluster-scoped** échappent au namespace et méritent une vigilance particulière : `Node`, `StorageClass`, `PersistentVolume`, `CustomResourceDefinition`, `ClusterRole`, `ValidatingWebhookConfiguration`. Un locataire qui peut créer ou modifier un CRD ou un webhook peut affecter tous les autres, voire contourner les politiques d'admission. Vérifiez que les tenants ne possèdent pas ces droits et que les contrôleurs qui créent ces objets sont réservés à l'équipe plateforme. Les `ResourceQuota` limitent la consommation agrégée d'un namespace, les `LimitRange` fournissent des valeurs par défaut et des bornes par conteneur, les `PodDisruptionBudget` protègent la disponibilité lors des drains. Ce ne sont pas des contrôles de sécurité au sens strict, mais un locataire qui crée des milliers de Pods ou consomme toute la mémoire d'un nœud provoque un déni de service sur ses voisins.

Pour les charges non fiables, un **runtime sandboxé** ajoute une frontière que le conteneur standard n'offre pas. **gVisor** implémente l'interface système en espace utilisateur : le processus de la charge parle à un noyau en espace utilisateur (Sentry), ce qui réduit l'exposition au noyau de l'hôte, au prix de compatibilité et de performance sur certains appels. **Kata Containers** place chaque Pod dans une micro-VM : l'isolation est plus forte, mais le démarrage et la consommation mémoire augmentent. On les expose par une `RuntimeClass` référencée dans le Pod (`runtimeClassName: gvisor`). Si la RuntimeClass n'existe pas ou si le handler n'est pas installé sur le nœud, le Pod reste en échec ; lisez `describe pod` et les événements. Certaines charges `privileged` ou avec des devices spéciaux ne fonctionnent pas sous gVisor, ce qui est souvent le comportement recherché.

Un scénario concret : un SaaS héberge des fonctions exécutées par des clients dans un cluster partagé. Chaque tenant a son namespace, son quota et son ServiceAccount, avec NetworkPolicy deny par défaut. Les fonctions les plus exposées tournent dans un pool de nœuds dédié avec `runtimeClassName: gvisor` ; les composants plateforme restent dans un pool séparé. Le jour où un tenant découvre un exécution de code dans son Pod, il ne peut ni lire les Secrets des autres namespaces, ni joindre leurs Services, ni atteindre le socket du runtime ; le rayon d'impact reste son propre espace. C'est cet objectif de **blast radius** borné qu'il faut mesurer, pas une liste de fonctionnalités cochées.

### 4.4 Chiffrement Pod-à-Pod et maillage de services

Le chiffrement Pod-à-Pod se joue à deux niveaux, qui répondent à des menaces différentes. Le chiffrement de **nœud** (Cilium WireGuard ou IPsec, Calico WireGuard ou IPsec, Antrea IPsec) crée un tunnel entre les nœuds : un attaquant qui capture le trafic sur le réseau physique voit des paquets chiffrés et ne lit ni les données applicatives ni les en-têtes L4. En revanche, deux Pods du même nœud communiquent souvent par le bridge ou le datapath local sans traverser le tunnel ; un Pod compromis peut donc lire leur trafic s'il arrive à capturer des paquets, et le chiffrement de nœud n'apporte aucune identité applicative : il ne sait pas que le client est `front` et le serveur `api`.

Le **mTLS** d'un maillage (Istio, Linkerd, Cilium avec mTLS) chiffre et authentifie chaque extrémité avec un certificat portant une identité, souvent de type **SPIFFE** (Secure Production Identity Framework for Everyone). Il couvre aussi le trafic intra-nœud, mais uniquement pour les charges qui participent au maillage et pour les ports et protocoles pris en charge. Un Pod hors maillage, une sonde, un accès direct à une IP de Pod ou un client qui ne présente pas de certificat peut contourner le mTLS. Le maillage permet en plus des politiques d'autorisation **L7** (par méthode HTTP, chemin, identité) sans lesquelles mTLS ne fait que chiffrer : chiffrer n'autorise pas, cela protège le transport.

L'analogie du service de courrier est utile : le chiffrement de nœud est un fourgon blindé entre deux agences postales ; le mTLS est un pli recommandé avec l'identité de l'expéditeur et du destinataire, vérifiée à chaque étape. Sans règle d'autorisation, n'importe quel service du maillage peut envoyer un pli à n'importe quel autre ; sans mTLS, le fourgon protège le transport mais personne ne sait qui a écrit la lettre.

En pratique, activez le chiffrement de nœud chez le CNI et vérifiez le mode réellement en vigueur : lisez `cilium-config` (`encrypt`, `wireguard`, `ipsec`), l'état de l'agent, `wg show` ou `ip xfrm state`, puis capturez sur l'interface physique. Une activation partielle, un nœud qui n'a pas rejoint le maillage ou un noyau sans support peuvent laisser du trafic en clair. Testez la connectivité après activation : la MTU diminue, la charge CPU change, et certaines applications sensibles à la taille des paquets peuvent régresser. Pour Istio, `PeerAuthentication` en mode `STRICT` impose mTLS aux récepteurs d'un namespace ; commencez par `PERMISSIVE` pendant la migration pour accepter à la fois le trafic clair et le trafic mTLS, ajoutez les ports exclus nécessaires pour les sondes ou les métriques, puis durcissez quand tous les clients sont dans le maillage. Chaque port exempté est une exception à documenter.

Les commandes de contrôle varient selon l'installation, mais la démarche est stable :

```bash
kubectl -n kube-system get cm cilium-config -o yaml | grep -iE 'encrypt|wireguard|ipsec'
sudo wg show
sudo ip xfrm state | head
kubectl get peerauthentications -A
```

### 4.5 Durcir les workloads de bout en bout

Un workload durci n'est pas seulement un Pod avec `runAsNonRoot`. C'est un ensemble de décisions cohérentes sur l'identité, les fichiers, les ressources, le réseau et le cycle de vie. L'objectif est de borner ce qu'une application compromise peut faire et ce qu'elle peut révéler. Une application qui n'appelle pas l'API ne doit pas porter de jeton ; une application qui n'écrit que dans `/tmp` ne doit pas avoir un rootfs inscriptible ; une application qui expose un port interne ne doit pas être joignable depuis tous les namespaces ; une application qui consomme de la mémoire ne doit pas pouvoir évincer ses voisines.

La liste de contrôle d'un Deployment sain comprend : un `securityContext` restrictif au niveau Pod et conteneur (`runAsNonRoot`, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem`, `capabilities.drop: ["ALL"]`, `seccompProfile: RuntimeDefault`), des volumes explicites pour les écritures légitimes, une image épinglée par digest, un `serviceAccountName` dédié avec `automountServiceAccountToken: false`, des `requests` et `limits` réalistes, des sondes (`liveness`, `readiness`, `startup`) adaptées, un `PodDisruptionBudget`, et une NetworkPolicy qui n'ouvre que les flux nécessaires. Les sondes qui lancent `curl` ou `sh` dans un conteneur minimal ajoutent des processus et parfois des binaires : préférez une sonde applicative ou un endpoint dédié.

Les limites de ressources sont aussi un contrôle de sécurité. Sans elles, un Pod peut consommer toute la mémoire ou le CPU d'un nœud, provoquer des évictions en cascade ou masquer une compromission par un déni de service. `LimitRange` fournit des valeurs par défaut aux conteneurs qui n'en déclarent pas, `ResourceQuota` borne le total d'un namespace. Les sondes permettent au kubelet de redémarrer un conteneur bloqué ou de l'écarter du Service ; un `terminationGracePeriodSeconds` trop court peut toutefois couper une application en pleine écriture. Un `PodDisruptionBudget` garantit qu'un drain ne retire pas simultanément toutes les répliques d'un service critique.

Un scénario chiffré aide à mesurer l'écart. Une application compromise dans un Pod « par défaut » peut : appeler l'API avec le jeton du SA `default`, joindre tous les Services du cluster, écrire dans son rootfs pour déposer un binaire, et éventuellement contacter `169.254.169.254`. La même application dans un Pod durci : aucun jeton monté, aucun droit RBAC, NetworkPolicy limitée à sa base et à son cache, rootfs en lecture seule avec un volume `/tmp` éphémère, capabilities vides, seccomp actif. L'attaquant dispose encore de l'application et de ses secrets légitimes, mais ses mouvements latéraux et sa persistance sont fortement réduits. Aucun contrôle ne protège à lui seul : le rootfs en lecture seule complique la persistance, il n'empêche pas une évasion ; seccomp réduit les appels dangereux, il ne filtre pas les accès fichiers ; NetworkPolicy limite le réseau, il ne protège pas un Pod en `hostNetwork`.

## 5. L'application

**Objectifs du chapitre**

- appliquer PSS, étanchéifier un namespace et chiffrer les échanges.

**Mise en pratique guidée**

- **4.6 TP 4 : Charges compromises et isolation** — appliquer PSS, étanchéifier un namespace et chiffrer les échanges.
  - Étapes : Préparation · Étape 1 : Prouver la communication initiale entre tenants · Étape 2 : Deny par défaut, DNS et isolation croisée · Étape 3 : Secret, RBAC minimal et immutabilité

## 6. La vérification

1. Pourquoi `runAsNonRoot: true` ne suffit-il pas si l'image spécifie `USER 0` dans son Dockerfile ?
2. Quels volumes sont autorisés en `restricted` ?
3. Pourquoi un Secret `immutable: true` peut-il compliquer une rotation ?
4. Quelle différence entre gVisor et Kata Containers, et pourquoi un Pod privilégié peut-il ne pas fonctionner ?
5. Pourquoi `mTLS STRICT` peut-il casser des sondes ou des Jobs ?
6. Quels contrôles empêchent un Pod d'exploiter les métadonnées cloud même si l'image le souhaite ?
7. Pourquoi `get secrets` est-il plus dangereux que `get pods` ?

<details>
<summary>Réponses</summary>

1. Si l'image configure `USER 0`, Kubernetes peut refuser le Pod (`runAsNonRoot` échoue si l'UID de l'image est 0) ou l'application peut changer d'identité. Il faut une image non-root ou fixer `runAsUser` non nul et vérifier l'UID effectif (`id` dans le Pod).
2. Selon le profil : `configMap`, `csi`, `downwardAPI`, `emptyDir`, `ephemeral`, `persistentVolumeClaim`, `projected`, `secret`. Les volumes `hostPath` et la plupart des volumes réseau/stockage natifs ne sont pas autorisés.
3. Un Secret immutable ne peut pas être modifié ; il faut le supprimer/recréer ou changer de nom et faire pointer les Pods vers le nouveau, avec un redéploiement et une période de coexistence. La rotation doit être planifiée.
4. gVisor intercepte les appels système dans une Sentry en espace utilisateur ; Kata exécute chaque Pod dans une micro-VM. Les deux réduisent la surface noyau partagée. Un Pod privilégié a besoin d'accès directs au noyau/périphériques que le sandbox bloque ou ne supporte pas.
5. Si un client n'est pas dans le maillage ou ne présente pas de certificat valide, ou si le port est exclu, la connexion est refusée. Les sondes kubelet, Jobs, Ingress ou Services hors maillage doivent être migrés ou configurés (port d'exemption, `PERMISSIVE` temporaire).
6. IMDSv2 avec hop limit 1 côté cloud, NetworkPolicy bloquant `169.254.169.254`, absence de `hostNetwork`, pas de credentials statiques dans l'image, usage d'identités de charge dédiées. Le contrôle doit être testé depuis un Pod.
7. Lire un Secret donne directement un secret (mot de passe, jeton) permettant d'usurper une identité ou d'accéder à un service. Les Pods exposent moins de secrets directs, même s'ils peuvent contenir des informations sensibles.
</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
**Durée** : 7 h · **Objectif** : sécuriser les charges elles-mêmes : Pod Security Standards, secrets, isolation multi-tenant, runtimes sandboxés et chiffrement Pod-à-Pod.
**Prérequis** : modules 1 à 3.

## 4.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> **Ce qu'il faut déjà maîtriser** : modules 1 à 3, Pod/Deployment/Service, NetworkPolicy, PSS, `securityContext`, notions de TLS/mTLS et de stockage Kubernetes (Secret, volume, CSI). Savoir lire un manifeste et un événement `kubectl describe`.
>
> | Terme | Définition précise | Piège / confusion fréquente |
> |---|---|---|
> | **PSS / PSA** | Pod Security Standards (règles) et Admission (mode `enforce`/`audit`/`warn` par namespace) | Un namespace sans labels PSA reste en `Privileged` implicite |
> | **Admission policy (Kyverno, OPA/Gatekeeper, VAP)** | Règles qui valident ou modifient les ressources à l'écriture | Un webhook `failurePolicy: Ignore` peut laisser passer si le contrôleur est indisponible |
> | **Secret Kubernetes** | Objet base64, non chiffré par défaut côté etcd | Base64 n'est pas du chiffrement ; tout lecteur de Secret ou d'etcd le voit |
> | **Chiffrement au repos / KMS** | Chiffrement des Secrets dans etcd, idéalement avec clé externe KMS | Rotation et ré-encryptage des objets existants sont souvent oubliés |
> | **External Secrets / CSI Secret Store** | Synchronisation ou montage de secrets depuis un coffre externe (Vault, cloud KMS) | Un secret synchronisé dans un Secret Kubernetes reste lisible dans etcd |
> | **Isolation des charges** | Cloisonnement par namespace, nœuds, sandbox runtime (gVisor, Kata), politiques réseau | Namespace seul = isolation logique, pas une frontière de sécurité forte |
> | **mTLS / service mesh** | Chiffrement et authentification mutuelle entre services, souvent via sidecar ou ambient | Le mesh ne protège que le trafic qui passe par lui ; le trafic hors mesh contourne |
> | **AuthZ L7 (AuthorizationPolicy)** | Règles d'accès par identité de charge, méthode, chemin, en-tête | mTLS seul chiffre et authentifie, mais n'interdit pas un service A d'appeler B |
> | **Chiffrement Pod-à-Pod** | WireGuard/IPsec au niveau nœud ou maillage applicatif | Le chiffrement de nœud ne couvre pas l'identité de charge ; vérifiez intra-nœud vs inter-nœuds |
> | **Workload durci** | `runAsNonRoot`, rootfs lecture seule, capabilities minimales, seccomp/AppArmor, image signée | Un Deployment durci peut monter un Secret exposant toute l'application |
> | **Compromission de charge** | Attaquant dans un Pod : accès aux secrets, token SA, réseau, volumes, socket runtime | La rotation des identités et l'isolement réseau réduisent la propagation |
> | **Événements / audit** | `kubectl get events`, journal d'audit API, logs runtime | Les événements sont éphémères ; ne comptez pas sur eux seuls pour l'investigation |
>
> **Analogie de départ** : un Pod est un locataire avec un badge (ServiceAccount) et des clés (secrets). PSS fixe le règlement du bâtiment ; l'admission est le gardien qui vérifie le bail ; NetworkPolicy et mTLS contrôlent les portes entre appartements ; le KMS est le coffre central ; le sandbox runtime est un sas de sécurité.
>
> **Méthode** : partir d'un Pod compromis et énumérer ce qu'il peut lire (secrets, volumes, token), ce qu'il peut joindre (réseau, API, métadonnées cloud), ce qu'il peut exécuter (capabilities, rootfs, runtime). Chaque réponse indique un contrôle à vérifier dans les sections 4.1 à 4.5.

Sécuriser les microservices, c'est d'abord borner le **rayon d'impact** d'une compromission. Un Pod compromis peut tenter de lire des secrets, d'atteindre l'API Kubernetes, de parler à d'autres services ou de fuir vers Internet. Les **Pod Security Standards** et l'admission réduisent les privilèges et les montages dangereux ; les NetworkPolicy limitent les flux ; les ServiceAccounts et RBAC limitent ce que le Pod peut faire sur l'API ; et l'isolation multi-tenant (namespaces, politiques, runtimes sandbox) empêche un voisin de lire ou d'écraser les données d'un autre.

Les **secrets** sont un point particulier : un secret Kubernetes est stocké dans etcd, monté dans le Pod et souvent visible de tout processus du conteneur. Il faut limiter les droits `get secrets`, chiffrer etcd, utiliser des gestionnaires externes (Vault, secrets cloud) avec des identités de charge de travail, faire tourner les identifiants et éviter de les mettre dans des variables d'environnement ou des images. Les volumes `emptyDir` en mémoire et les secrets montés doivent être nettoyés à la fin de vie du Pod.

Le **chiffrement Pod-à-Pod** et le **service mesh** (mTLS, politiques L7, identité SPIFFE) protègent le transport et permettent des autorisations par identité, mais ils ne remplacent pas une application correctement authentifiée et autorisée. Le module montre comment combiner ces contrôles, comment les tester par des scénarios d'attaque (vol de jeton, accès inter-namespace, montage de secret, évasion) et comment mesurer le blast radius réel plutôt que de cocher une liste de fonctionnalités.

## 4.1 Pod Security Standards en profondeur

Les PSS définissent ce qu'un Pod peut faire. Ils sont appliqués par **Pod Security Admission** (PSA), un admission controller intégré, via des labels de namespace. `privileged` n'impose rien ; `baseline` interdit les privilèges dangereux ; `restricted` exige les meilleures pratiques de durcissement.

PSA est un contrôleur d'admission **validating** intégré à l'apiserver : il évalue le Pod au moment de sa création ou de sa mise à jour, avant son écriture dans etcd, et ne modifie rien. C'est une différence importante avec Kyverno ou les webhooks mutating : PSA ne peut pas corriger un `securityContext` manquant, il refuse ou signale le Pod tel qu'il a été soumis. Il évalue le Pod final, après mutation par les autres admission controllers, mais avant que kubelet ne le voie ; un contrôleur comme un Deployment crée un ReplicaSet qui crée un Pod, et c'est ce Pod-là qui est évalué. Un objet `Deployment` ou `DaemonSet` peut donc être accepté alors que les Pods qu'il engendre sont refusés : le contrôleur réessaiera en boucle et les événements du ReplicaSet ou du DaemonSet montreront les erreurs PSA. Les labels de namespace sont lus au moment de l'admission ; changer un label `enforce` ne réécrit pas les Pods existants, il faut les recréer pour qu'ils soient évalués avec le nouveau profil. De même, `*-version: latest` suit la version de l'apiserver et peut changer de comportement lors d'une mise à jour ; pour un cluster stable, épinglez la version du profil et testez la montée.

PSA couvre un ensemble précis de champs (privilèges, hôtes, volumes, utilisateurs, seccomp, AppArmor/SELinux, capabilities) mais ne vérifie pas les limites de ressources, la provenance des images, la signature, les NetworkPolicies ou les secrets. Un Pod `restricted` peut parfaitement utiliser une image `:latest` vulnérable ou monter un Secret trop permissif. C'est pourquoi PSA se combine avec d'autres contrôles : quotas et LimitRange pour les ressources, politiques d'admission pour les images et les registres, NetworkPolicy pour le réseau, RBAC pour les secrets. Les exemptions PSA se configurent dans `AdmissionConfiguration` passé à l'apiserver (`--admission-control-config-file`) et peuvent cibler des namespaces, des utilisateurs ou des groupes ; elles sont utiles pour les composants système, mais elles doivent être revues et documentées, car une exemption trop large recrée un trou. Enfin, les messages PSA indiquent le champ fautif et le nom du conteneur ; lisez-les avant de modifier le label du namespace. Si un DaemonSet système échoue, créez un namespace dédié avec un profil adapté plutôt que de passer tout le namespace applicatif en `privileged`.

### Ce que `baseline` interdit

- `privileged: true`, `hostNetwork`, `hostPID`, `hostIPC`, `hostPort` (selon profil), `hostPath` (types autorisés limités), `procMount: Unmasked` ;
- `allowPrivilegeEscalation: true` (non exigé en baseline mais interdit en restricted) ;
- ajout de capabilities au-delà de la liste autorisée (`AUDIT_WRITE`, `CHOWN`, `DAC_OVERRIDE`, `FOWNER`, `FSETID`, `KILL`, `MKNOD`, `NET_BIND_SERVICE`, `SETFCAP`, `SETGID`, `SETUID`, `SYS_CHROOT`) ;
- `seccompProfile` `Unconfined` ; profils AppArmor/SELinux trop permissifs ;
- volumes non autorisés (`hostPath`, `nfs`, `iscsi`, `flexVolume`, etc. ; `configMap`, `secret`, `emptyDir`, `downwardAPI`, `projected`, `persistentVolumeClaim`, `ephemeral` sont autorisés selon le profil) ;
- `runAsUser: 0` n'est pas interdit par baseline mais l'est par restricted.

### Ce que `restricted` exige

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: restricted-app
spec:
  securityContext:
    runAsNonRoot: true
    seccompProfile:
      type: RuntimeDefault
  containers:
  - name: app
    image: registry.example/app@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef
    securityContext:
      allowPrivilegeEscalation: false
      capabilities:
        drop: ["ALL"]
      runAsNonRoot: true
      seccompProfile:
        type: RuntimeDefault
    resources:
      requests: { cpu: "100m", memory: "128Mi" }
      limits: { cpu: "500m", memory: "256Mi" }
```

En restricted, il faut notamment : `runAsNonRoot` au niveau Pod ou conteneur, `allowPrivilegeEscalation: false`, `capabilities.drop` incluant `ALL`, `seccompProfile` `RuntimeDefault` ou `Localhost`, `runAsUser` non nul (ou image non-root), volumes autorisés uniquement, `hostNetwork/PID/IPC/Ports` interdits. Les `resources` ne sont pas imposées par PSS mais par les bonnes pratiques et les politiques d'admission.

### Appliquer par namespace

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: tenant-a
  labels:
    pod-security.kubernetes.io/enforce: restricted
    pod-security.kubernetes.io/enforce-version: latest
    pod-security.kubernetes.io/audit: restricted
    pod-security.kubernetes.io/audit-version: latest
    pod-security.kubernetes.io/warn: restricted
    pod-security.kubernetes.io/warn-version: latest
```

- `enforce` : refuse les Pods non conformes ; `audit` : autorise mais enregistre ; `warn` : renvoie un avertissement.
- `*-version: latest` suit la version de Kubernetes ; pour une stabilité, épinglez la version (par ex. `v1.37`) et mettez à jour consciemment.
- Les exemptions se configurent dans les flags de l'apiserver (`--admission-control-config-file`), pour des namespaces ou des utilisateurs précis ; ne les ouvrez pas largement.
- Les politiques s'appliquent à la création/mise à jour des Pods ; les contrôleurs qui créent des Pods (DaemonSets, Jobs) doivent être conformes eux aussi.

```bash
kubectl label ns app pod-security.kubernetes.io/enforce=restricted --overwrite
kubectl get ns app --show-labels
# Simuler avec dry-run (selon support)
kubectl apply --dry-run=server -f pod.yaml
# Lire les événements et les messages
kubectl -n app get events --sort-by=.lastTimestamp | tail
```

> **À l'examen**
> Les messages PSA sont précis : `violates PodSecurity "restricted:latest": allowPrivilegeEscalation != false (container "x" must set securityContext.allowPrivilegeEscalation=false)`. Corrigez le champ visé. Si un Pod système doit être privilégié, ne dégradez pas tout le namespace : isolez-le dans un namespace dédié et justifiez l'exemption.

## 4.2 Secrets : protection de bout en bout

Un Secret Kubernetes est un objet base64 ; sans chiffrement etcd, il est en clair dans le stockage. Protégez :

Le base64 n'est pas du chiffrement : c'est un encodage réversible, et quiconque peut lire l'objet dans etcd, le manifeste YAML ou la sortie de `kubectl get secret -o yaml` obtient la valeur. Le risque principal n'est donc pas le transport TLS, mais **qui peut lire l'objet** et **où il est stocké**. Un accès RBAC à `get secrets` dans un namespace, un snapshot etcd non chiffré, un manifeste committé par erreur, une variable d'environnement affichée par une page de diagnostic ou un processus qui fuit son environnement sont autant de chemins d'exposition. Le chiffrement au repos d'etcd protège les fichiers de stockage et les sauvegardes volées, mais pas un utilisateur autorisé à lire un Secret via l'API, ni kubelet lorsque le Secret est monté dans le Pod. Il faut donc penser la protection en couches : chiffrement de etcd avec une clé gérée par KMS ou un fournisseur externe, clé de chiffrement elle-même protégée et rotée, RBAC restrictif avec `resourceNames` quand le verbe le permet, et réduction du nombre de Secrets et de leur durée de vie.

Le mécanisme d'enveloppe mérite d'être connu. L'`EncryptionConfiguration` de l'apiserver déclare un `provider` (par exemple `aescbc`, `aesgcm`, `kms`) et une liste de clés ordonnées : la première sert à chiffrer les nouvelles écritures, les suivantes restent capables de déchiffrer les anciennes. Une rotation consiste à ajouter une nouvelle clé en tête, à relire et réécrire les Secrets (ou à laisser l'apiserver les réécrire lors des mises à jour), puis à retirer l'ancienne clé après vérification. Avec KMS, l'apiserver ne détient pas la clé de chiffrement en clair : il l'enveloppe auprès d'un service externe, ce qui ajoute une dépendance de disponibilité au démarrage et à la rotation. Testez toujours que l'apiserver redémarre avec la configuration d'encryption et que les Secrets existants restent lisibles ; une erreur de clé peut rendre les Secrets illisibles, ce qui est pire qu'une fuite.

Côté Pod, un volume Secret est monté en lecture seule sous forme de fichiers ; les variables d'environnement exposent la valeur à tous les processus du conteneur, aux outils de diagnostic et parfois aux logs de crash, alors que les fichiers ont des permissions que vous pouvez restreindre (`defaultMode`) et ne sont pas visibles dans l'environnement du processus. Le volume est mis à jour par kubelet quand le Secret change, mais un `subPath` fige le fichier au démarrage ; l'application doit relire le fichier pour bénéficier de la rotation. Un Secret `immutable: true` ne peut plus être modifié : c'est une protection contre les altérations silencieuses et une réduction de charge pour kubelet, mais la rotation impose de créer un nouveau Secret et de redéployer les Pods. Pour les identités de charge, préférez les jetons projetés à durée courte ou l'identité de workload cloud à un Secret durable ; pour les mots de passe de base de données, envisagez des secrets dynamiques (Vault) plutôt qu'un mot de passe statique partagé. Ne stockez jamais un Secret dans Git, même dans un dépôt privé, et si cela arrive, considérez-le comme compromis immédiatement : le retirer du dernier commit ne l'efface ni de l'historique, ni des caches, ni des clones.

1. **Au repos** : `EncryptionConfiguration` de l'apiserver (AES-CBC/GCM ou KMS), clé protégée, sauvegardes etcd chiffrées, rotation des clés.
2. **En transit** : TLS vers l'apiserver, kubelet ; ne désactivez pas la vérification.
3. **Accès** : RBAC minimal (`get` sur un Secret nommé, éviter `list`/`watch`), `resourceNames` quand c'est possible, namespaces séparés.
4. **Utilisation** : volumes montés plutôt que variables d'environnement ; `defaultMode` restrictif (0440), `runAsNonRoot`, éviter les logs ; ne pas exposer les secrets dans les arguments de commande, les annotations, les ConfigMaps ou les images.
5. **Cycle de vie** : rotation, révocation, Secrets immutables pour éviter les modifications silencieuses, externalisation (Vault, External Secrets Operator, CSI Secrets Store), éviter les secrets statiques de longue durée.
6. **Sauvegardes** : les snapshots etcd contiennent les Secrets ; stockez-les chiffrés et avec accès restreint.

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: db
  namespace: app
type: Opaque
immutable: true
stringData:
  password: "lab-only-password"
---
apiVersion: v1
kind: Pod
metadata:
  name: db-client
spec:
  automountServiceAccountToken: false
  securityContext:
    runAsNonRoot: true
    fsGroup: 10001
  containers:
  - name: client
    image: registry.example/client@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef
    securityContext:
      allowPrivilegeEscalation: false
      readOnlyRootFilesystem: true
      capabilities: { drop: ["ALL"] }
    volumeMounts:
    - name: secret
      mountPath: /run/secrets/db
      readOnly: true
  volumes:
  - name: secret
    secret:
      secretName: db
      defaultMode: 0440
```

Vérifications utiles :

```bash
kubectl -n app get secret db -o jsonpath='{.immutable}{"\n"}'
kubectl -n app get pod db-client -o yaml | grep -A8 volumeMounts
kubectl auth can-i get secrets -n app --as=system:serviceaccount:app:default
# Vérifier qu'un secret n'apparaît pas dans les logs/args
kubectl -n app describe pod db-client | grep -iE 'password|token' && echo "à vérifier"
```

> **Piège**
> `stringData` est fusionné dans `data` ; une fois créé, le Secret ne montre plus `stringData`. `immutable: true` empêche toute mise à jour : pour changer un Secret, il faut le supprimer et le recréer (ou créer un nouveau nom et basculer les Pods). Pensez au déploiement et à la rotation.

## 4.3 Isolation des charges

### Multi-tenant

- **Namespaces** : frontière logique, pas de sécurité physique. RBAC par namespace, quotas, NetworkPolicy, Pod Security, secrets séparés.
- **Ressources cluster-scoped** : Nodes, CRD, StorageClasses, PersistentVolumes, ClusterRoles, webhooks ne sont pas isolés par namespace. Un tenant ne doit pas pouvoir créer de CRD ou de ClusterRole.
- **Admission** : politiques qui imposent namespace, registre, sécurité, labels, et interdisent les ressources cluster-scoped aux tenants.
- **Nœuds** : dédier des pools de nœuds aux tenants sensibles (taints/tolerations, node affinity) ; les charges de tenants non fiables ne partagent pas le noyau avec des charges sensibles.
- **Réseau** : deny par défaut entre namespaces, DNS limité, blocage des métadonnées, contrôle des sorties.

L'isolation multi-tenant n'est jamais garantie par une seule fonctionnalité. Un namespace Kubernetes est une frontière logique pour les noms d'objets et RBAC, pas une frontière de sécurité du noyau : deux Pods de deux tenants sur le même nœud partagent le noyau, les capabilities du runtime, les interfaces réseau de l'hôte et souvent le stockage local. Si l'un des tenants peut créer un Pod privilégié, monter un `hostPath`, utiliser le socket du runtime ou exploiter une faille du noyau, il peut atteindre l'hôte et donc les Pods de l'autre tenant. Les contrôles doivent donc être combinés : RBAC et admission pour empêcher les objets dangereux, Pod Security pour le `securityContext`, NetworkPolicy pour le réseau, quotas pour les ressources, et éventuellement un pool de nœuds dédié ou un runtime sandboxé pour les charges les plus exposées. Une ressource cluster-scoped comme une `StorageClass`, un `CRD`, un `ValidatingWebhookConfiguration` ou un `ClusterRole` échappe au namespace : un tenant qui peut en créer ou en modifier une peut affecter tous les autres. Vérifiez donc que les tenants n'ont pas ces droits, et que les contrôleurs qui créent ces objets sont réservés à l'équipe plateforme.

Les `ResourceQuota` limitent la consommation agrégée d'un namespace, `LimitRange` fournit des valeurs par défaut et des bornes par conteneur, et `PodDisruptionBudget` protège la disponibilité lors des drains. Ils ne sont pas des contrôles de sécurité au sens strict, mais un tenant qui peut créer des milliers de Pods ou consommer toute la mémoire d'un nœud peut provoquer un déni de service sur les autres. Les taints et tolérances, l'affinité de nœud et les pools dédiés permettent de séparer physiquement les charges sensibles des charges non fiables ; ils ajoutent de la complexité et des coûts, à réserver aux cas où l'isolation logique ne suffit pas.

### Runtimes sandboxés

Un conteneur standard partage le noyau de l'hôte ; une évasion du noyau ou un mauvais usage des privilèges peut atteindre l'hôte. Les runtimes sandboxés (gVisor, Kata Containers) ajoutent une frontière :

- **gVisor** : implémentation en espace utilisateur de l'interface système (Sentry), compatible avec de nombreuses applications mais pas toutes (appels système particuliers, performances, périphériques).
- **Kata Containers** : chaque Pod (ou conteneur) dans une micro-VM ; isolation forte, coût mémoire/démarrage, support des devices et du réseau spécifique.

On les expose via `RuntimeClass` :

```yaml
apiVersion: node.k8s.io/v1
kind: RuntimeClass
metadata:
  name: gvisor
handler: runsc
---
apiVersion: v1
kind: Pod
metadata:
  name: untrusted
spec:
  runtimeClassName: gvisor
  containers:
  - name: app
    image: registry.example/app@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef
```

```bash
kubectl get runtimeclasses
kubectl get pod untrusted -o jsonpath='{.spec.runtimeClassName}{"\n"}'
kubectl describe pod untrusted | grep -i runtime
```

Si le RuntimeClass n'existe pas ou si le handler n'est pas installé sur le nœud, le Pod reste en échec. Vérifiez `describe`, les événements et les logs du runtime. Un Pod `privileged` ou avec des devices spéciaux peut ne pas fonctionner sous gVisor : c'est souvent voulu du point de vue sécurité.

## 4.4 Chiffrement Pod-à-Pod

Le curriculum cite Cilium et Istio. Deux niveaux :

| Niveau | Exemple | Protège | Ne protège pas |
|---|---|---|---|
| **Nœud** | Cilium `encryption.type: wireguard`/`ipsec`, Calico WireGuard/IPsec, Antrea IPsec | Paquets entre nœuds | Intra-nœud, identité applicative, autorisation |
| **Charge** | Istio mTLS, Linkerd mTLS, Cilium mTLS | Contenu de bout en bout + identité | Autorisation si mal configurée, trafic hors maillage |

Ces deux niveaux répondent à des menaces différentes. Le chiffrement de nœud crée un tunnel entre les nœuds (WireGuard, IPsec) : un attaquant qui capture le trafic sur le réseau physique voit des paquets chiffrés et ne peut pas lire les données applicatives ni les en-têtes L4/L7. En revanche, sur le même nœud, les Pods communiquent souvent via le bridge ou le datapath local sans traverser le tunnel ; un Pod compromis peut donc lire le trafic d'un autre Pod du même nœud s'il arrive à capturer des paquets (par exemple avec `NET_RAW` ou une faille du noyau), et le chiffrement de nœud n'apporte aucune identité applicative : il ne sait pas que le client est `front` et le serveur `api`. Le mTLS de maillage chiffre le trafic entre les charges, authentifie chaque côté avec un certificat portant une identité (souvent SPIFFE) et permet des politiques d'autorisation par service ; il couvre aussi le trafic intra-nœud, mais seulement pour les charges qui participent au maillage et pour les ports/protocoles pris en charge. Un Pod hors maillage, un client qui ne présente pas de certificat, une sonde ou un accès direct à une IP de Pod peuvent contourner le mTLS. Enfin, le chiffrement protège la confidentialité et l'authentification, pas la disponibilité : il ne remplace ni NetworkPolicy, ni RBAC, ni une politique d'admission.

Pour Cilium, le mode de chiffrement se configure dans `cilium-config` ou les valeurs Helm (`encryption.enabled`, `encryption.type`), et l'agent crée des interfaces WireGuard ou des états IPsec (`ip xfrm state`) sur les nœuds. Vérifiez le mode réellement actif, pas seulement le flag : une activation partielle, un nœud qui n'a pas rejoint le maillage ou une version de noyau sans support peuvent laisser du trafic en clair. Testez la connectivité après activation (la MTU diminue, les performances CPU changent) et capturez sur l'interface physique pour vérifier que le trafic entre nœuds est bien chiffré. Pour Istio, `PeerAuthentication` en mode `STRICT` impose mTLS aux récepteurs du namespace ; commencez par `PERMISSIVE` pendant la migration pour accepter le trafic en clair et le trafic mTLS, puis durcissez quand tous les clients sont dans le maillage. Les ports `excludeInboundPorts` permettent d'exempter les sondes ou les ports de métriques ; chaque exemption est une exception à documenter. Vérifiez les certificats et l'identité avec `istioctl` ou les logs Envoy, et n'oubliez pas que le plan de contrôle Istio (istiod) et les proxies sont eux-mêmes des composants sensibles à sécuriser et à mettre à jour.

### Cilium

```bash
kubectl -n kube-system exec ds/cilium -- cilium status | grep -i encryption
kubectl -n kube-system get cm cilium-config -o yaml | grep -iE 'encrypt|wireguard|ipsec|auth'
sudo wg show
sudo ip xfrm state | head
```

Vérifiez la connectivité Pod-à-Pod après activation, la MTU (réduite), les performances CPU, et que les captures sur le réseau physique sont bien chiffrées. Cluster Mesh peut nécessiter une configuration de chiffrement dédiée entre clusters.

### Istio

Istio fournit mTLS automatique via sidecar ou ambient (ztunnel, selon version). Activez le mode `STRICT` avec `PeerAuthentication` dans le namespace, puis vérifiez le certificat/identité avec `istioctl` ou les logs Envoy.

```yaml
apiVersion: security.istio.io/v1
kind: PeerAuthentication
metadata:
  name: default
  namespace: app
spec:
  mtls:
    mode: STRICT
```

```bash
kubectl get peerauthentications -A
kubectl -n app get pods -o yaml | grep -iE 'sidecar|proxy'
# Selon installation
istioctl proxy-config secret deploy/web.app 2>/dev/null | head
kubectl -n app exec deploy/web -c istio-proxy -- ls /etc/certs 2>/dev/null
```

> **Piège**
> mTLS `STRICT` casse les clients qui ne sont pas dans le maillage ou qui ne présentent pas de certificat (sondes, Jobs hors maillage, Ingress). Utilisez `PERMISSIVE` pendant la migration, ajoutez les ports `excludeInboundPorts` nécessaires, et vérifiez les logs du proxy avant de généraliser `STRICT`.

## 4.5 Durcir les workloads

Un workload durci n'est pas seulement un Pod avec `runAsNonRoot` : c'est un ensemble de décisions cohérentes sur l'identité, les fichiers, les ressources, le réseau et le cycle de vie. L'objectif est de limiter ce qu'une application compromise peut faire et ce qu'elle peut révéler. Une application qui n'a pas besoin d'API Kubernetes ne doit pas porter de jeton ; une application qui écrit uniquement dans `/tmp` ne doit pas avoir un rootfs inscriptible ; une application qui expose un port interne ne doit pas être joignable depuis tous les namespaces ; une application qui consomme de la mémoire ne doit pas pouvoir évincer ses voisines. Les contrôles se renforcent mutuellement : un rootfs en lecture seule n'empêche pas une évasion, mais il complique la persistance par dépôt de binaire ; un `seccompProfile` `RuntimeDefault` réduit les appels dangereux, mais ne filtre pas les accès fichiers ; une NetworkPolicy limite la latéralisation, mais ne protège pas un Pod qui utilise `hostNetwork`.

Les limites de ressources (`requests` et `limits`) et les quotas sont aussi des contrôles de sécurité : sans eux, un Pod peut consommer toute la mémoire ou le CPU d'un nœud, provoquer des évictions en cascade, ou masquer une compromission par un déni de service. `LimitRange` donne des valeurs par défaut aux conteneurs qui n'en déclarent pas, `ResourceQuota` borne le total d'un namespace, et les sondes (`liveness`, `readiness`, `startup`) permettent à kubelet de redémarrer un conteneur bloqué ou de l'écarter du Service. Attention : une sonde qui exécute `curl` ou `sh` dans le conteneur ajoute des processus et parfois des binaires nécessaires dans l'image minimale ; préférez une sonde applicative ou un endpoint dédié. Enfin, les images distantes doivent être épinglées par digest, non-root, sans shell si possible, et vérifiées par signature ; le module 5 traite cette chaîne. Le durcissement des workloads doit être appliqué par défaut dans les manifestes, contrôlé en CI par les scanners statiques, et imposé à l'exécution par Pod Security et les politiques d'admission. Un contrôle qui n'existe que dans une checklist n'est pas un contrôle.

- `securityContext` restrictive (voir ci-dessus), `readOnlyRootFilesystem`, pas de `hostPath`, pas de `privileged`.
- Images distantes épinglées par digest, non-root, sans shell si possible.
- `resources.requests/limits` pour éviter l'épuisement et les effets de bord ; `LimitRange` et `ResourceQuota` par namespace.
- `serviceAccountName` dédié et `automountServiceAccountToken: false`.
- `terminationGracePeriodSeconds`, `PodDisruptionBudget`, sondes adaptées.
- Réseau : NetworkPolicy deny par défaut, egress limité, chiffrement.
- Admission : refuser les `:latest` non signés, les privilèges, les registres non approuvés, les namespaces système non conformes.

## 4.6 TP 4 : Charges compromises et isolation

**Objectif** : appliquer PSS, étanchéifier un namespace et chiffrer les échanges.
**Durée** : 2 h 30. **Lab** : cluster kind avec Calico (NetworkPolicy), `kubectl`, `curl`, `base64`, `docker`. Cilium/WireGuard et Istio sont optionnels ; gVisor/Kata sont optionnels.

### Préparation

Créez les deux tenants et vérifiez le contexte :

```bash
kubectl config current-context
kubectl create ns tenant-a
kubectl create ns tenant-b
kubectl get ns tenant-a tenant-b --show-labels
```

Déployez dans chaque namespace un serveur `server` et un client utilisant `curl` :

```bash
for ns in tenant-a tenant-b; do
  kubectl -n "$ns" create deployment server --image=nginx:1.27 --replicas=1
  kubectl -n "$ns" expose deployment server --name=server --port=80 --target-port=80
  kubectl -n "$ns" rollout status deployment/server --timeout=120s
done
kubectl -n tenant-a run client-a --image=curlimages/curl:8.10.1 \
  --labels=app=client-a --command -- sleep 3600
kubectl -n tenant-b run client-b --image=curlimages/curl:8.10.1 \
  --labels=app=client-b --command -- sleep 3600
kubectl -n tenant-a wait --for=condition=Ready pod/client-a --timeout=90s
kubectl -n tenant-b wait --for=condition=Ready pod/client-b --timeout=90s
```

### Étape 1 : Prouver la communication initiale entre tenants

Avant toute politique, vérifiez que les clients peuvent joindre les deux Services (le DNS et le trafic sont ouverts) :

```bash
kubectl -n tenant-a exec client-a -- curl -sS --max-time 3 -o /dev/null \
  -w 'A->server-a HTTP %{http_code}\n' http://server.tenant-a.svc.cluster.local/
kubectl -n tenant-a exec client-a -- curl -sS --max-time 3 -o /dev/null \
  -w 'A->server-b HTTP %{http_code}\n' http://server.tenant-b.svc.cluster.local/
kubectl -n tenant-b exec client-b -- curl -sS --max-time 3 -o /dev/null \
  -w 'B->server-a HTTP %{http_code}\n' http://server.tenant-a.svc.cluster.local/
kubectl -n tenant-b exec client-b -- curl -sS --max-time 3 -o /dev/null \
  -w 'B->server-b HTTP %{http_code}\n' http://server.tenant-b.svc.cluster.local/
```

Les quatre requêtes doivent renvoyer `200`. C'est le point de départ non isolé : chaque tenant peut lire le site de l'autre et résoudre ses noms.

### Étape 2 : Deny par défaut, DNS et isolation croisée

Appliquez un denied entrant et sortant dans chaque namespace, puis autorisez le DNS vers `kube-system` :

```bash
for ns in tenant-a tenant-b; do
  kubectl apply -f - <<EOF
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny
  namespace: ${ns}
spec:
  podSelector: {}
  policyTypes: ["Ingress", "Egress"]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-dns
  namespace: ${ns}
spec:
  podSelector: {}
  policyTypes: ["Egress"]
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
done
```

Testez : le DNS doit marcher, mais les flux HTTP doivent échouer dans les quatre directions (y compris `A->server-a` et `B->server-b`, car aucun Ingress n'est encore autorisé) :

```bash
kubectl -n tenant-a exec client-a -- getent hosts server.tenant-a.svc.cluster.local
kubectl -n tenant-a exec client-a -- curl -sS --max-time 3 -o /dev/null \
  -w 'A->server-a HTTP %{http_code}\n' http://server.tenant-a.svc.cluster.local/ \
  || echo "A->server-a bloqué (attendu avant règle)"
kubectl -n tenant-b exec client-b -- curl -sS --max-time 3 -o /dev/null \
  -w 'B->server-a HTTP %{http_code}\n' http://server.tenant-a.svc.cluster.local/ \
  || echo "B->server-a bloqué (attendu)"
```

Autorisez uniquement le client de `tenant-a` vers le serveur de `tenant-a`. Comme le namespace a un deny egress par défaut, il faut deux règles : l'egress du client et l'Ingress du serveur :

```bash
kubectl apply -f - <<'EOF'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-client-a-to-server
  namespace: tenant-a
spec:
  podSelector:
    matchLabels:
      app: server
  policyTypes: ["Ingress"]
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app: client-a
    ports:
    - protocol: TCP
      port: 80
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-client-a-egress-server
  namespace: tenant-a
spec:
  podSelector:
    matchLabels:
      app: client-a
  policyTypes: ["Egress"]
  egress:
  - to:
    - podSelector:
        matchLabels:
          app: server
    ports:
    - protocol: TCP
      port: 80
EOF
```

Refaites les tests et vérifiez le sens inverse. Attendu : `A->server-a` en `200` (egress du client et Ingress du serveur autorisés), `client-b` échoue vers `server.tenant-a` (son egress est deny et l'Ingress de `tenant-a` n'accepte que `client-a`), et `client-a` vers `server.tenant-b` échoue aussi :

```bash
kubectl -n tenant-a exec client-a -- curl -sS --max-time 3 -o /dev/null \
  -w 'A->server-a HTTP %{http_code}\n' http://server.tenant-a.svc.cluster.local/
kubectl -n tenant-a exec client-a -- curl -sS --max-time 3 -o /dev/null \
  -w 'A->server-b HTTP %{http_code}\n' http://server.tenant-b.svc.cluster.local/ \
  || echo "A->server-b bloqué (attendu)"
kubectl -n tenant-b exec client-b -- curl -sS --max-time 3 -o /dev/null \
  -w 'B->server-a HTTP %{http_code}\n' http://server.tenant-a.svc.cluster.local/ \
  || echo "B->server-a bloqué (attendu)"
kubectl -n tenant-a get networkpolicy -o wide
kubectl -n tenant-b get networkpolicy -o wide
```

Pour prouver un refus d'Ingress indépendamment de l'egress, créez temporairement un client dans `tenant-b` autorisé à sortir, ou ajoutez une règle egress dans `tenant-b` vers `tenant-a` sur le port 80 : l'Ingress de `tenant-a` doit toujours refuser. N'oubliez pas le DNS : toute politique egress sans règle 53 casse la résolution.

### Étape 3 : Secret, RBAC minimal et immutabilité

Créez un Secret et un ServiceAccount avec un Role limité au Secret nommé :

```bash
kubectl -n tenant-a create secret generic db --from-literal=password='lab-only'
kubectl -n tenant-a create sa app-reader
kubectl -n tenant-a create role secret-reader --verb=get --resource=secrets --resource-name=db
kubectl -n tenant-a create rolebinding app-reader-secret \
  --role=secret-reader --serviceaccount=tenant-a:app-reader
AS=system:serviceaccount:tenant-a:app-reader
kubectl auth can-i get secret/db -n tenant-a --as="$AS"
kubectl auth can-i list secrets -n tenant-a --as="$AS"
```

Testez l'appel réel avec un jeton de courte durée depuis votre poste (le namespace `tenant-a` a un egress deny, donc le test depuis un Pod demanderait d'autoriser aussi l'accès à l'API) :

```bash
TOKEN=$(kubectl -n tenant-a create token app-reader --duration=15m)
APISERVER=$(kubectl config view --minify -o jsonpath='{.clusters[0].cluster.server}')
kubectl config view --raw --minify -o jsonpath='{.clusters[0].cluster.certificate-authority-data}' \
  | base64 -d > /tmp/kube-ca.crt
curl -sS --cacert /tmp/kube-ca.crt -o /tmp/secret.json -w 'HTTP %{http_code}\n' \
  -H "Authorization: Bearer $TOKEN" \
  "$APISERVER/api/v1/namespaces/tenant-a/secrets/db"
head -c 250 /tmp/secret.json; echo
kubectl -n tenant-a delete rolebinding app-reader-secret
curl -sS --cacert /tmp/kube-ca.crt -o /tmp/secret.json -w 'HTTP après retrait %{http_code}\n' \
  -H "Authorization: Bearer $TOKEN" \
  "$APISERVER/api/v1/namespaces/tenant-a/secrets/db"
```

Attendu : `200` avec le JSON du Secret, puis `403` après suppression du RoleBinding, avec le même jeton. Créez maintenant un Secret immuable et tentez une rotation :

```bash
kubectl apply -f - <<'EOF'
apiVersion: v1
kind: Secret
metadata:
  name: immutable-db
  namespace: tenant-a
immutable: true
stringData:
  password: initial
EOF
NEW=$(printf 'new' | base64)
kubectl -n tenant-a patch secret immutable-db --type=merge \
  -p "{\"data\":{\"password\":\"${NEW}\"}}" || echo "mise à jour refusée (attendu)"
kubectl -n tenant-a get secret immutable-db -o jsonpath='{.immutable}{"\n"}'
```

Pour faire tourner un Secret immutable, créez une nouvelle version (`immutable-db-v2`), mettez à jour les consommateurs (référence dans les Pods, volumes ou variables), vérifiez, puis supprimez l'ancien. En production, prévoyez une période de coexistence et un redéploiement contrôlé :

```bash
kubectl -n tenant-a create secret generic immutable-db-v2 \
  --from-literal=password='rotated' -o yaml --dry-run=client | kubectl apply -f -
kubectl -n tenant-a get secrets
```

Le Role initial limité à `resourceNames: [db]` ne donne pas accès à `immutable-db-v2` : c'est volontaire, toute nouvelle version exige une décision explicite.

### Étape 4 : PSS `restricted` sur `tenant-a`

Appliquez les labels PSA sur `tenant-a`. Les Pods existants continuent de tourner (PSA ne tue pas les Pods déjà admis), mais toute nouvelle création non conforme sera refusée :

```bash
kubectl label ns tenant-a \
  pod-security.kubernetes.io/enforce=restricted \
  pod-security.kubernetes.io/audit=restricted \
  pod-security.kubernetes.io/warn=restricted --overwrite
kubectl get ns tenant-a --show-labels
kubectl -n tenant-a get pods
```

Tentez un Pod privilégié, puis un Pod conforme :

```bash
kubectl -n tenant-a run bad --image=nginx:1.27 --privileged --port=80
```

Attendu : `Error from server (Forbidden): ... violates PodSecurity "restricted:latest" ...`. Créez maintenant un Pod durci avec racine read-only et volumes temporaires :

```bash
kubectl apply -f - <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: good
  namespace: tenant-a
spec:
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
    image: nginxinc/nginx-unprivileged:1.27-alpine
    ports:
    - containerPort: 8080
    securityContext:
      allowPrivilegeEscalation: false
      readOnlyRootFilesystem: true
      capabilities:
        drop: ["ALL"]
    resources:
      requests: { cpu: "50m", memory: "64Mi" }
      limits: { cpu: "250m", memory: "128Mi" }
    volumeMounts:
    - name: tmp
      mountPath: /tmp
    - name: cache
      mountPath: /var/cache/nginx
    - name: run
      mountPath: /var/run
  volumes:
  - name: tmp
    emptyDir: {}
  - name: cache
    emptyDir: {}
  - name: run
    emptyDir: {}
EOF
kubectl -n tenant-a wait --for=condition=Ready pod/good --timeout=120s
kubectl -n tenant-a describe pod good | grep -A5 -E 'Security Context|Limits'
kubectl -n tenant-a exec good -- sh -c 'id; grep -E "Seccomp|Cap" /proc/self/status'
```

Notez les champs qui ont fait refuser `bad`. Pour remettre les anciens workloads en conformité, mettez à jour leurs manifests (image non-root, seccomp, drop ALL, limites) avant de les recréer ; sinon les redéploiements échoueront sous `enforce`. Testez aussi `kubectl -n tenant-a delete pod <pod-non-conforme>` avec un contrôleur qui tente de le recréer : la recréation est refusée.

### Étape 5 : Runtime sandboxé (gVisor/Kata), si disponible

Vérifiez les RuntimeClass disponibles et les handlers installés sur les nœuds :

```bash
kubectl get runtimeclasses.node.k8s.io
kubectl get nodes -o custom-columns=NODE:.metadata.name,RUNTIMES:.status.nodeInfo.containerRuntimeVersion
kubectl get pods -n kube-system -o wide | grep -Ei 'gvisor|kata|sandbox' || true
```

Si `gvisor` existe, déployez un Pod avec `runtimeClassName` :

```bash
kubectl apply -f - <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: sandboxed
  namespace: tenant-a
spec:
  runtimeClassName: gvisor
  securityContext:
    runAsNonRoot: true
    runAsUser: 10001
    runAsGroup: 10001
    seccompProfile:
      type: RuntimeDefault
  containers:
  - name: app
    image: busybox:1.36
    command: ["sh", "-c", "sleep 3600"]
    securityContext:
      allowPrivilegeEscalation: false
      capabilities:
        drop: ["ALL"]
EOF
kubectl -n tenant-a get pod sandboxed -o jsonpath='{.spec.runtimeClassName}{"\n"}'
kubectl -n tenant-a describe pod sandboxed | grep -iE 'runtime|sandbox|warning|event' | tail -20
kubectl -n tenant-a wait --for=condition=Ready pod/sandboxed --timeout=120s
```

Si la RuntimeClass n'existe pas, créez-la seulement après avoir installé le handler sur les nœuds (`runsc` pour gVisor, `kata-runtime` pour Kata). Exemple de manifest :

```yaml
apiVersion: node.k8s.io/v1
kind: RuntimeClass
metadata:
  name: gvisor
handler: runsc
```

Sur un lab kind/kubeadm, l'installation de gVisor exige d'installer `runsc` et `containerd-shim-runsc-v1` sur les nœuds, d'ajouter le runtime `runsc` à la configuration containerd, de redémarrer containerd, puis de créer la RuntimeClass et de vérifier `kubectl get runtimeclasses`. Si votre environnement ne le permet pas, documentez ces étapes, les handlers, et les vérifications attendues (`runtimeClassName` dans le Pod, événements, impossibilité de créer un Pod privilégié sous sandbox). Un Pod `privileged` ou avec des devices peut échouer sous sandbox : c'est le comportement attendu.

### Étape 6 : Chiffrement Pod-à-Pod (Cilium ou Istio), si disponible

**Cilium/WireGuard.** Ceci s'exécute dans un cluster dont le CNI est Cilium, pas sur le cluster Calico du TP. Vérifiez d'abord l'état :

```bash
kubectl -n kube-system get ds cilium --ignore-not-found
CILIUM_POD=$(kubectl -n kube-system get pods -l k8s-app=cilium -o jsonpath='{.items[0].metadata.name}')
kubectl -n kube-system exec "$CILIUM_POD" -- cilium status | grep -iE 'encryption|wireguard' || true
kubectl -n kube-system exec "$CILIUM_POD" -- cilium config view | grep -iE 'encryption|wireguard' || true
docker exec cks-worker wg show 2>/dev/null || true
```

Si WireGuard n'est pas actif et que Cilium a été installé par Helm, activez-le dans un cluster jetable :

```bash
helm upgrade cilium cilium/cilium -n kube-system --reuse-values \
  --set encryption.enabled=true --set encryption.type=wireguard
kubectl -n kube-system rollout status ds/cilium --timeout=240s
CILIUM_POD=$(kubectl -n kube-system get pods -l k8s-app=cilium -o jsonpath='{.items[0].metadata.name}')
kubectl -n kube-system exec "$CILIUM_POD" -- cilium status | grep -i encryption
docker exec cks-worker wg show
```

Testez la connectivité Pod-à-Pod après activation, puis capturez sur les nœuds (`tcpdump -ni any udp port 51820`) : le trafic WireGuard doit apparaître en UDP/51820. Comparez avec un cluster sans chiffrement : le paquet interne laisse voir les IP de Pods ou au moins le protocole applicatif en clair. Notez que le chiffrement de nœud ne fournit ni identité de charge ni autorisation L7 ; mTLS applicatif reste nécessaire pour la confiance de bout en bout.

**Istio mTLS.** Si `istioctl` et Istio sont installés et que vous pouvez injecter des sidecars, créez un namespace de lab :

```bash
kubectl create ns mesh-lab
kubectl label ns mesh-lab istio-injection=enabled --overwrite
kubectl -n mesh-lab create deployment web --image=nginx:1.27
kubectl -n mesh-lab expose deployment web --name=web --port=80 --target-port=80
kubectl -n mesh-lab run client --image=curlimages/curl:8.10.1 \
  --labels=app=client --command -- sleep 3600
kubectl -n mesh-lab rollout status deployment/web --timeout=120s
kubectl -n mesh-lab wait --for=condition=Ready pod/client --timeout=120s
kubectl -n mesh-lab get pods --show-labels
```

Vérifiez que les Pods ont le sidecar `istio-proxy` et testez avant `STRICT` :

```bash
kubectl -n mesh-lab get pods -o custom-columns=NAME:.metadata.name,CONTAINERS:.spec.containers[*].name
WEB_POD=$(kubectl -n mesh-lab get pods -l app=web -o jsonpath='{.items[0].metadata.name}')
kubectl -n mesh-lab exec "$WEB_POD" -c istio-proxy -- ls /etc/certs
kubectl -n mesh-lab exec client -- curl -sS --max-time 3 -o /dev/null \
  -w 'mesh client->web HTTP %{http_code}\n' http://web.mesh-lab.svc.cluster.local/
```

Activez `STRICT` dans `mesh-lab` :

```bash
kubectl apply -f - <<'EOF'
apiVersion: security.istio.io/v1
kind: PeerAuthentication
metadata:
  name: default
  namespace: mesh-lab
spec:
  mtls:
    mode: STRICT
EOF
kubectl -n mesh-lab get peerauthentications
```

Testez depuis un namespace **hors maillage** (plaintext refusé) et depuis le client du maillage (succès) :

```bash
kubectl create ns outside
kubectl -n outside run outside-client --image=curlimages/curl:8.10.1 \
  --labels=app=outside --command -- sleep 3600
kubectl -n outside wait --for=condition=Ready pod/outside-client --timeout=90s
kubectl -n outside exec outside-client -- curl -sS --max-time 3 -o /dev/null \
  -w 'outside->web HTTP %{http_code}\n' http://web.mesh-lab.svc.cluster.local/ \
  || echo "refusé hors maillage (attendu en STRICT)"
kubectl -n mesh-lab exec client -- curl -sS --max-time 3 -o /dev/null \
  -w 'mesh client->web HTTP %{http_code}\n' http://web.mesh-lab.svc.cluster.local/
kubectl -n mesh-lab logs "$WEB_POD" -c istio-proxy --tail=30
```

Attendu : succès dans le maillage, échec hors maillage. En cas d'échec dans le maillage, vérifiez que les deux Pods ont un sidecar, que le port 80/15006 est bien capturé et que les certificats sont présents. Les sondes kubelet ou Jobs hors maillage nécessitent un traitement particulier (port exclu ou `PERMISSIVE` temporaire). Si Istio n'est pas disponible, rédigez le manifeste `PeerAuthentication`, les vérifications (`get pods`, `/etc/certs`, logs Envoy) et le résultat attendu.

### Étape 7 : Démontrer le risque du socket de runtime

Dans `tenant-b` (non restreint par PSS), créez un Pod qui monte le socket containerd :

```bash
kubectl apply -f - <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: sock
  namespace: tenant-b
spec:
  containers:
  - name: app
    image: curlimages/curl:8.10.1
    command: ["sh", "-c", "sleep 3600"]
    volumeMounts:
    - name: containerd
      mountPath: /run/containerd
      readOnly: true
  volumes:
  - name: containerd
    hostPath:
      path: /var/run/containerd/containerd.sock
      type: Socket
EOF
kubectl -n tenant-b get pod sock -o wide
kubectl -n tenant-b describe pod sock | tail -20
kubectl -n tenant-b exec sock -- ls -l /run/containerd/containerd.sock 2>&1 || true
```

Si le socket n'existe pas à ce chemin sur votre nœud, trouvez-le (`docker exec cks-worker ls -l /run/containerd/containerd.sock /var/run/containerd/containerd.sock`) et adaptez `hostPath`. Un Pod qui monte ce socket peut créer des conteneurs sur l'hôte ; s'il est en plus privilégié ou peut monter des chemins arbitraires, il peut lancer un conteneur privilégié avec montage de `/` et obtenir un accès root à l'hôte. **N'exécutez pas cette évasion vous-même sur un cluster partagé.**

Montrez ensuite que PSS `restricted` refuse ce même Pod dans `tenant-a` :

```bash
kubectl -n tenant-a apply --dry-run=server -f - <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: sock-restricted
  namespace: tenant-a
spec:
  containers:
  - name: app
    image: curlimages/curl:8.10.1
    command: ["sh", "-c", "sleep 3600"]
    volumeMounts:
    - name: containerd
      mountPath: /run/containerd
  volumes:
  - name: containerd
    hostPath:
      path: /var/run/containerd/containerd.sock
      type: Socket
EOF
```

Attendu : refus PSA (`hostPath` non autorisé). Même sans PSS, l'admission ou une politique Kyverno/Gatekeeper doit interdire ce type de volume ; un socket de runtime monté dans un Pod est équivalent à un accès root sur le nœud.

### Nettoyage

```bash
kubectl delete ns tenant-a tenant-b mesh-lab outside --ignore-not-found
```

### Critères de réussite

- [ ] Les namespaces sont isolés en réseau et les tests le prouvent dans les deux sens.
- [ ] Un secret n'est lisible que par l'identité autorisée.
- [ ] Un Pod non conforme est refusé par PSS et un Pod durci est accepté.
- [ ] Vous savez vérifier le runtime sandbox et le chiffrement actif.
- [ ] Vous pouvez expliquer pourquoi un socket de runtime monté dans un Pod est critique.

## 4.7 Quiz

1. Pourquoi `runAsNonRoot: true` ne suffit-il pas si l'image spécifie `USER 0` dans son Dockerfile ?
2. Quels volumes sont autorisés en `restricted` ?
3. Pourquoi un Secret `immutable: true` peut-il compliquer une rotation ?
4. Quelle différence entre gVisor et Kata Containers, et pourquoi un Pod privilégié peut-il ne pas fonctionner ?
5. Pourquoi `mTLS STRICT` peut-il casser des sondes ou des Jobs ?
6. Quels contrôles empêchent un Pod d'exploiter les métadonnées cloud même si l'image le souhaite ?
7. Pourquoi `get secrets` est-il plus dangereux que `get pods` ?

<details>
<summary>Réponses</summary>

1. Si l'image configure `USER 0`, Kubernetes peut refuser le Pod (`runAsNonRoot` échoue si l'UID de l'image est 0) ou l'application peut changer d'identité. Il faut une image non-root ou fixer `runAsUser` non nul et vérifier l'UID effectif (`id` dans le Pod).
2. Selon le profil : `configMap`, `csi`, `downwardAPI`, `emptyDir`, `ephemeral`, `persistentVolumeClaim`, `projected`, `secret`. Les volumes `hostPath` et la plupart des volumes réseau/stockage natifs ne sont pas autorisés.
3. Un Secret immutable ne peut pas être modifié ; il faut le supprimer/recréer ou changer de nom et faire pointer les Pods vers le nouveau, avec un redéploiement et une période de coexistence. La rotation doit être planifiée.
4. gVisor intercepte les appels système dans une Sentry en espace utilisateur ; Kata exécute chaque Pod dans une micro-VM. Les deux réduisent la surface noyau partagée. Un Pod privilégié a besoin d'accès directs au noyau/périphériques que le sandbox bloque ou ne supporte pas.
5. Si un client n'est pas dans le maillage ou ne présente pas de certificat valide, ou si le port est exclu, la connexion est refusée. Les sondes kubelet, Jobs, Ingress ou Services hors maillage doivent être migrés ou configurés (port d'exemption, `PERMISSIVE` temporaire).
6. IMDSv2 avec hop limit 1 côté cloud, NetworkPolicy bloquant `169.254.169.254`, absence de `hostNetwork`, pas de credentials statiques dans l'image, usage d'identités de charge dédiées. Le contrôle doit être testé depuis un Pod.
7. Lire un Secret donne directement un secret (mot de passe, jeton) permettant d'usurper une identité ou d'accéder à un service. Les Pods exposent moins de secrets directs, même s'ils peuvent contenir des informations sensibles.
</details>
<!-- DETAIL:FIN -->
