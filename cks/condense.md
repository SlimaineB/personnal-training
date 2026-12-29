# Version condensée — CKS — Kubernetes Security Specialist

Ce parcours essentiel se lit en deux à quatre heures et couvre l'ossature de la certification CKS (Certified Kubernetes Security Specialist). Chaque chapitre condense un module du cours complet et renvoie aux sections détaillées pour les laboratoires, les commandes et les corrigés. Les liens « Approfondir » pointent vers la version HTML du cours.

## 1. Cluster Setup : bâtir un socle vérifiable

### 1.1 Cartographier la surface et raisonner par zones

Avant de toucher à un drapeau ou à un manifeste, il faut une carte. La **surface d'attaque** d'un cluster est l'ensemble des chemins par lesquels un acteur peut entrer, lire, modifier ou pivoter : API, kubelet, nœuds, réseau, admission, charges, registres et stockage. Un inventaire de ports n'est pas une carte ; ce qui compte est le triplet « qui peut joindre quoi, avec quelle identité, et quelles données cela expose ». Un port oublié sans identité puissante est moins grave qu'une API parfaitement chiffrée dont le jeton donne accès à tous les Secrets.

Pour organiser la réflexion, découpez le cluster en quatre **zones de confiance** :

- le **plan de contrôle** (control plane) décide : kube-apiserver, etcd, scheduler, controller-manager ;
- les **nœuds** exécutent et détiennent souvent des identifiants cloud, des sockets de runtime et des clés SSH ;
- les **charges** (workloads) sont la zone la plus exposée, car elles exécutent du code applicatif ;
- la **chaîne logistique** alimente les trois autres en images, binaires et manifestes.

Le **data plane** regroupe les nœuds, les Pods, le réseau CNI (Container Network Interface) et le stockage. Une compromission typique combine trois mouvements : un accès initial (image piégée, Pod exposé, clé volée), une latéralisation (réseau plat, jeton de ServiceAccount trop large) et une persistance (webhook, DaemonSet, Secret modifié). La surface utile est donc le produit de ces chemins, pas la somme des services ouverts.

L'analogie du bâtiment reste efficace : le plan de contrôle est le poste de garde avec ses badges et ses caméras ; etcd est le coffre des registres ; les nœuds sont les bureaux ; le CNI est la plomberie ; l'admission est le règlement d'ameublement ; la supply chain est le contrôle des colis livrés. Un immeuble peut avoir une belle porte blindée et une fenêtre de cave ouverte : c'est exactement ce que produit un kubelet accessible sans authentification ou un Pod en `hostNetwork`.

Prenons un cluster d'ordre courant : trois nœuds de contrôle, cinq nœuds de travail, cent vingt Pods répartis dans une quarantaine de namespaces. Si le kubelet du nœud 3 expose son port 10255 en lecture seule, l'attaquant qui atteint le réseau interne peut lire la liste des Pods, leurs noms et parfois leurs journaux, soit un point de départ pour viser un Pod qui détient un jeton ou un Secret. Si un seul de ces Pods peut lire les Secrets de son namespace, les identifiants de base de données deviennent accessibles sans jamais toucher à etcd.

Trois commandes donnent une première photographie, sans prétendre remplacer un audit :

```bash
kubectl get nodes -o wide
kubectl get pods,svc -A -o wide
kubectl get clusterrolebindings,rolebindings -A
```

La première révèle les versions et les adresses des nœuds ; la deuxième expose les Services de type `NodePort`, `LoadBalancer`, les Pods en `hostNetwork` et les images réellement déployées ; la troisième liste les identités qui ont reçu des droits globaux. Complétez par `kubectl api-resources | grep -Ei 'networkpolicy|podsecurity|gateway|admission'` pour savoir quelles API de sécurité existent dans ce cluster. Une ressource acceptée par l'apiserver n'est pour autant pas une preuve que le contrôle agit : une NetworkPolicy stockée sans CNI compatible ne filtre aucun paquet, et une politique Kyverno sans contrôleur déployé ne s'exécute jamais.

[Approfondir : Cartographier la surface d'attaque →](cours-complet.html#11-cartographier-la-surface-dattaque)

### 1.2 NetworkPolicy : deny par défaut, sémantique et limites

Les **NetworkPolicy** sont des objets déclaratifs qui filtrent le trafic **L3/L4** entre Pods et vers l'extérieur, sur la base d'adresses IP, de ports et de sélecteurs de labels. L3/L4 signifie couche réseau et transport du modèle OSI : on décide sur l'IP et le port, pas sur le contenu HTTP ni sur l'identité applicative. Elles ne remplacent donc ni TLS, ni une authentification, ni une autorisation par service.

Un point technique explique la plupart des surprises : la NetworkPolicy n'est qu'une intention stockée par l'apiserver. Ce sont le kubelet et kube-proxy qui ne la filtrent pas ; c'est le contrôleur du **CNI** (Calico, Cilium, Antrea, etc.) qui la traduit en règles dans le datapath du nœud, en eBPF ou en iptables/nftables. Si le CNI ignore les NetworkPolicy, `kubectl get networkpolicy` affichera des objets parfaitement valides et le trafic passera quand même. Testez toujours le comportement réel et consultez les logs du DaemonSet réseau si le résultat contredit la politique.

La sémantique est **additive** et **ferme une direction dès qu'un Pod est sélectionné dans cette direction**. Une politique qui sélectionne `app=web` en `Ingress` sans règle `ingress` bloque tout trafic entrant vers ce Pod. Une seconde politique qui sélectionne aussi `web` n'annule pas la première : les autorisations s'unionnent, les sélections ferment. Pour obtenir un « deny par défaut », il faut une politique avec `podSelector: {}` et `policyTypes: [Ingress, Egress]` sans aucune règle, puis des politiques séparées qui rouvrent uniquement les flux nécessaires.

La construction de référence comporte donc trois couches : un refus global, une autorisation DNS vers CoreDNS, et des autorisations applicatives ciblées. Voici la logique réduite :

```yaml
spec:
  podSelector: {}
  policyTypes: [Ingress, Egress]
```

Puis une politique d'egress autorise le port 53 UDP/TCP vers les Pods `k8s-app: kube-dns` dans `kube-system`. Une politique d'ingress autorise le port 8080 de `app=web` uniquement depuis les Pods `app=client` du même namespace. L'ordre de création n'a aucune importance ; seule l'union des règles compte.

La grammaire des sélecteurs est une source classique d'erreur. Plusieurs éléments dans une liste `from:` sont reliés par **OU**. En revanche, `namespaceSelector` et `podSelector` placés dans un **même** élément sont reliés par **ET**. Écrire les deux sélecteurs dans le même bloc signifie « un Pod qui est à la fois dans le namespace monitoring et étiqueté `app=web` ». Pour autoriser tout le namespace `monitoring`, mettez `namespaceSelector` seul ; pour autoriser tous les Pods du namespace de la politique, un `podSelector: {}` seul suffit. Un `ipBlock` autorise une plage CIDR, avec une liste `except` pour exclure des sous-plages.

Le cas le plus important en CKS est la protection des **métadonnées cloud**. Par défaut, un Pod peut souvent joindre `169.254.169.254`, le service de métadonnées de l'instance, et récupérer les identifiants du nœud. Une règle d'egress avec `ipBlock: 0.0.0.0/0` et `except: [169.254.169.254/32]` ferme cette porte, mais elle doit être adaptée : bloquer tout `10.0.0.0/8` peut couper CoreDNS, l'apiserver ou les webhooks. Ajoutez aussi les plages des nœuds et des Services si elles sont nécessaires, et testez le DNS et l'appel à l'API après chaque changement.

La NetworkPolicy n'est pas une barrière d'évasion. Un Pod en `hostNetwork: true` utilise directement la pile réseau de l'hôte et contourne le filtrage des Pods. Un Pod qui obtient le droit de créer d'autres Pods peut lancer un Pod en `hostNetwork` hors du périmètre couvert. Le service de métadonnées peut exiger IMDSv2, ce qui complique une SSRF simple mais n'empêche pas un Pod d'obtenir un jeton s'il atteint l'endpoint. Combinez donc la politique réseau avec l'admission sur `hostNetwork`/`hostPID`, le RBAC sur `create pods`, et si possible une identité de charge de travail (IRSA, Workload Identity) qui ne donne pas les clés du nœud.

Sur un cluster de quarante namespaces et deux cents Pods, l'absence de deny par défaut donne à chaque Pod compromis un chemin direct vers tous les autres. Avec un deny par namespace et deux ou trois flux autorisés par application, le même Pod ne voit plus que ses dépendances déclarées. Le gain se mesure par un test : depuis un Pod client autorisé, la requête aboutit ; depuis un Pod d'un autre namespace, elle expire ou est refusée. Attention : un `kubectl exec` depuis votre poste ne reproduit pas l'IP source du Pod ; faites le test depuis un Pod témoin dans le namespace concerné.

[Approfondir : NetworkPolicy de bout en bout →](cours-complet.html#12-networkpolicy-restreindre-lacces-au-niveau-cluster)

### 1.3 CIS Benchmark, kube-bench et exposition TLS

Le **CIS Kubernetes Benchmark** (Center for Internet Security) est un référentiel de contrôles de configuration pour l'apiserver, etcd, le scheduler, le controller-manager, le kubelet et les politiques du cluster. **kube-bench** compare automatiquement la configuration réelle (fichiers, drapeaux, permissions) à ce référentiel et rend un rapport `PASS`, `FAIL` ou `WARN`. C'est un excellent détecteur de dérives de configuration, pas une preuve de sécurité globale : un score élevé peut coexister avec un réseau plat, une image vulnérable ou un RBAC trop large.

Les contrôles qui reviennent le plus souvent en examen concernent l'authentification anonyme, le mode d'autorisation, TLS, les admissions, etcd et le kubelet. Quelques flags et réglages typiques :

```yaml
--anonymous-auth=false
--authorization-mode=Node,RBAC
--tls-min-version=VersionTLS12
--enable-admission-plugins=NodeRestriction
```

Côté kubelet, vérifiez `readOnlyPort: 0`, `authentication.anonymous.enabled: false`, `authentication.x509.clientCAFile` et `authorization.mode: Webhook`. Le port 10255 en HTTP read-only est un vestige qui exposait les Pods et les logs sans authentification ; s'il répond encore, un Pod qui atteint l'IP du nœud peut lire les métadonnées de ses voisins. Le port 10250 doit être filtré par pare-feu ou groupe de sécurité, car une NetworkPolicy ne s'applique pas aux ports de l'hôte.

L'**Ingress** et la **Gateway API** exposent des services HTTP(S) ; le curriculum attend la maîtrise de TLS sur cette couche. Un Ingress TLS référence un Secret du même namespace contenant `tls.crt` et `tls.key`, avec un certificat valide dont le **SAN** (Subject Alternative Name) couvre le nom d'hôte servi. Sans bloc `tls`, le trafic client peut rester en clair ; sans redirection HTTP vers HTTPS, un utilisateur distrait envoie ses cookies et jetons en clair. Le contrôleur doit aussi présenter une version de TLS raisonnable (1.2 minimum, 1.3 si possible) et des suites modernes.

Quelques vérifications utiles, à adapter au nom et au namespace :

```bash
kubectl -n app get secret app-tls -o jsonpath='{.data.tls\.crt}' | base64 -d | openssl x509 -noout -dates -ext subjectAltName
curl -vk --resolve app.example.com:443:10.0.0.12 https://app.example.com/
curl -sI --resolve app.example.com:80:10.0.0.12 http://app.example.com/ | head
```

La première commande vérifie les dates et le SAN du certificat, la deuxième observe la chaîne TLS et le nom présenté, la troisième vérifie la redirection. En production, ne masquez jamais une erreur de certificat avec `curl -k` : c'est le symptôme d'un problème que les utilisateurs rencontreront. Avec Gateway API, contrôlez les conditions `Programmed`, `Accepted` et `ResolvedRefs` de la `Gateway` et de la `HTTPRoute`, et vérifiez que le certificat référencé est bien résolu.

Trois pièges reviennent : un certificat au bon nom mais expiré (surveillez l'expiration et renouvelez avant terme) ; un Ingress qui redirige HTTP vers HTTPS en boucle parce que la règle de redirection matche aussi le listener HTTPS ; un backend joint en HTTP en clair alors que le client est en HTTPS, ce qui laisse la dernière portion exposée. Les en-têtes HSTS, `X-Content-Type-Options` et `X-Frame-Options` complètent le tableau selon le besoin, mais ils ne remplacent ni un certificat valide ni une redirection correcte.

[Approfondir : CIS Benchmark et kube-bench →](cours-complet.html#13-cis-benchmark-et-kube-bench)

### 1.4 PSS, secrets et chiffrement Pod-à-Pod

Les **Pod Security Standards** (PSS) décrivent trois profils : `privileged` (aucune contrainte), `baseline` (interdit les privilèges dangereux) et `restricted` (exige non-root, seccomp, capabilities minimales). Ils sont appliqués par **Pod Security Admission** (PSA), un contrôleur intégré activé par des labels de namespace. Chaque mode a un rôle : `enforce` refuse, `audit` journalise, `warn` renvoie un avertissement. Un namespace sans aucun label reste implicitement en `privileged` : c'est l'erreur de configuration la plus fréquente.

La méthode saine consiste à étiqueter d'abord en `audit` et `warn`, à déployer les charges, à lire les événements et les messages, à corriger les `securityContext`, puis seulement à passer en `enforce`. Le message PSA indique le champ fautif et le conteneur concerné, par exemple `allowPrivilegeEscalation != false`. Corrigez le champ au niveau du Pod ou du conteneur plutôt que de dégrader tout le namespace. Si un DaemonSet système a légitimement besoin de privilèges, isolez-le dans un namespace dédié avec un profil adapté et documentez l'exception. Un label `enforce` modifié ne réécrit pas les Pods existants : il faut les recréer pour qu'ils soient réévalués. Épinglez aussi la version du profil (`enforce-version: v1.37` par exemple) plutôt que `latest`, sinon une mise à jour du cluster peut changer le comportement sans revue.

Les **Secrets** Kubernetes sont encodés en base64, ce qui est un encodage réversible et non un chiffrement. Sans configuration dédiée, un Secret est stocké lisible dans etcd, et quiconque obtient un snapshot ou un accès `get secrets` lit la valeur. La protection se joue sur plusieurs plans : chiffrement d'etcd au repos via `EncryptionConfiguration` (AES-CBC, AES-GCM ou fournisseur **KMS**, Key Management Service), protection et rotation de la clé de chiffrement, RBAC restrictif, réduction du nombre de Secrets, montage en volumes plutôt qu'en variables d'environnement, et `immutable: true` quand la valeur ne doit plus changer. Un Secret monté en volume est lisible par les processus du conteneur mais n'est pas exposé dans l'environnement ; un `defaultMode: 0440` limite les permissions.

Pour le **chiffrement Pod-à-Pod**, distinguez deux familles. Le chiffrement de nœud (Cilium WireGuard/IPsec, Calico WireGuard/IPsec, Antrea IPsec) crée un tunnel entre nœuds : il protège les paquets sur le réseau physique, mais pas le trafic entre deux Pods du même nœud, et il ne fournit aucune identité applicative. Le **mTLS** d'un maillage (Istio, Linkerd, Cilium) chiffre et authentifie de bout en bout entre charges, avec une identité de type SPIFFE, et permet des politiques d'autorisation L7. Le premier protège le transport, le second permet de dire « seul le service `front` peut appeler `api` en `GET /orders` ».

Trois précautions de vérification. Pour Cilium, lisez l'état réel de l'agent et de `cilium-config` (`encrypt`, `wireguard`, `ipsec`) puis capturez sur l'interface physique : vous devez voir des paquets chiffrés, pas le contenu applicatif. Pour Istio, `PeerAuthentication` en mode `STRICT` impose mTLS aux récepteurs, mais casse les clients hors maillage, les sondes et certains Ingress ; passez par `PERMISSIVE` pendant la migration, documentez chaque port exclu, puis durcissez. Enfin, une signature ou un digest vérifié avant déploiement complète le socle : une image doit être identifiée par son digest `sha256:...` et provenir d'une source vérifiée, pas d'un tag mutable.

[Approfondir : Pod Security Standards et secrets →](cours-complet.html#16-pod-security-standards-et-secrets)

> **À retenir**
>
> Le socle du module 1 tient en quatre contrôles testés : une carte des chemins et des identités, un deny réseau par défaut avec DNS et métadonnées bloquées, un kubelet et un apiserver sans porte anonyme, des Pods sous PSS `restricted` avec des Secrets chiffrés au repos. Chaque contrôle doit être prouvé par un cas autorisé et un cas refusé ; un objet créé dans l'API n'est pas un contrôle actif.

## 2. Cluster Hardening : identités, RBAC et API

### 2.1 Les trois portes d'une requête API

Chaque requête adressée au kube-apiserver franchit trois contrôles successifs, et chacun échoue avec un code différent. L'**authentification** (AuthN) répond à « qui parle ? » : certificat client X.509, jeton de ServiceAccount, jeton **OIDC** (OpenID Connect), jeton statique ou webhook. Un échec renvoie `401 Unauthorized` : l'identité n'a pas été acceptée. L'**autorisation** (AuthZ) répond à « cette identité a-t-elle le droit de faire ce verbe sur cette ressource dans ce périmètre ? ». Un échec renvoie `403 Forbidden`, même si l'identité est valide. L'**admission** intervient en dernier : la requête est déjà authentifiée et autorisée, mais un contrôleur peut la rejeter parce qu'elle viole Pod Security, une politique Kyverno ou un webhook de validation.

Cette séparation évite de chercher la panne au mauvais endroit. Un `Forbidden` ne se corrige pas en réémettant un certificat : il faut ajuster un binding ou le rôle. Un Pod refusé par PSA échoue avec un message de validation alors que le compte possède bien `create pods`, et modifier le Role n'y changera rien. Symétriquement, un échec d'admission ne prouve pas que l'identité est puissante ou faible : c'est une couche indépendante.

Côté technique, l'apiserver construit un `user.Info` à partir de la requête : un nom, un UID, des groupes et parfois des champs `extra`. Un utilisateur humain n'est pas un objet Kubernetes ; il vit dans un certificat ou dans un fournisseur d'identité, et ses groupes viennent des claims du certificat (`O=...`) ou du jeton OIDC. Un **ServiceAccount** (SA), lui, est un objet namespacé ; son nom d'utilisateur est toujours `system:serviceaccount:<namespace>:<nom>`, et il appartient notamment aux groupes `system:serviceaccounts` et `system:serviceaccounts:<namespace>`. Relier un ClusterRole à ce dernier groupe donne donc des droits à tous les ServiceAccounts du namespace, ce qui est rarement voulu. Les groupes `system:authenticated`, `system:unauthenticated` et surtout `system:masters` sont également sensibles ; `system:masters` contourne RBAC et ne doit jamais être accordé à une application.

L'autorisation combine des modules configurables par `--authorization-mode`. En pratique, `Node,RBAC` est la base : le module `Node` traite les identités de kubelet (`system:node:...`) et limite chaque kubelet à ses propres Pods, tandis que `RBAC` traite le reste. `AlwaysAllow` est inacceptable en production. L'admission s'exécute ensuite : d'abord les contrôleurs **mutating**, qui peuvent modifier l'objet (injecter un sidecar, appliquer des valeurs par défaut), puis les contrôleurs **validating**, qui acceptent ou refusent. Un webhook mutating peut donc réintroduire un champ que vous croyiez absent, par exemple un jeton monté ou un `securityContext` permissif.

Une requête d'exemple aide à fixer les idées. Une application monte un fichier de configuration dans un volume partagé, un attaquant y dépose un script, puis lance `kubectl exec`. L'`exec` passe par l'API : authentification par jeton du ServiceAccount, autorisation par RBAC sur `pods/exec`, admission par le webhook éventuel. Si le Pod a `automountServiceAccountToken: false` et que le RBAC n'accorde rien, l'attaquant peut rester dans le conteneur mais ne peut pas appeler l'API avec cette identité. Si le SA dispose de `get secrets`, il peut lire les identifiants du namespace ; si le token est projeté avec une audience et une durée courtes, la fenêtre d'exploitation se réduit, sans disparaître pour autant.

L'outil `kubectl auth can-i` interroge les API `SelfSubjectAccessReview` ou `SubjectAccessReview`. Il évalue donc l'autorisation RBAC, pas l'authentification réelle d'un tiers, pas l'admission, et pas ce qu'un webhook fera de la requête. Avec `--as=system:serviceaccount:app:app`, vous simulez un ServiceAccount à condition d'avoir vous-même le droit `impersonate`. `kubectl auth can-i --list` montre les règles effectives pour le contexte courant, ce qui est plus fiable que la lecture rapide de dix bindings, mais ne détecte pas les chemins indirects : créer un Pod qui monte un Secret, créer un RoleBinding vers un rôle plus puissant, ou utiliser `pods/exec` pour entrer dans un Pod qui détient un jeton.

[Approfondir : Le modèle d'accès à l'API →](cours-complet.html#21-le-modele-dacces-a-lapi)

### 2.2 RBAC : additif, portée et chemins d'escalade

Le **RBAC** (Role-Based Access Control) associe des règles (`apiGroups`, `resources`, `verbs`, éventuellement `resourceNames`) à des rôles, puis relie ces rôles à des sujets par des bindings. Un `Role` vit dans un namespace ; un `ClusterRole` est global ou sert de modèle réutilisable. Un `RoleBinding` projette les règles dans son namespace, même s'il référence un ClusterRole ; un `ClusterRoleBinding` accorde les droits dans tout le cluster, y compris sur les ressources namespacées de chaque namespace. Pour les ressources cluster-scoped (`nodes`, `persistentvolumes`, `customresourcedefinitions`, `storageclasses`), seul un ClusterRoleBinding peut accorder l'accès.

RBAC est **exclusivement additif** : il n'existe pas de règle `deny`. Les droits sont l'union de tous les bindings applicables, et supprimer un RoleBinding ne révoque rien si un autre binding ou une agrégation continue d'accorder le même droit. Cherchez donc les droits par sujet et par ressource, puis remontez chaque binding qui y contribue. Les rôles agrégés (`aggregationRule`) combinent automatiquement les règles d'autres ClusterRoles ; ils rendent les droits effectifs difficiles à lire sans inspecter les rôles sources. Lors d'un audit, ne vous arrêtez pas au fichier que vous venez de supprimer.

Les erreurs les plus fréquentes tiennent à la portée et aux verbes. `get secrets` dans un namespace permet de lire tous les Secrets de ce namespace, et `list secrets` permet d'en découvrir les noms. `create pods` n'est jamais anodin : un Pod peut monter n'importe quel Secret, utiliser un ServiceAccount plus privilégié, ou exposer un volume `hostPath` si l'admission le permet. `create pods/exec`, `create pods/portforward`, `create serviceaccounts/token`, `impersonate`, `escalate` et `bind` sont des chemins d'escalade indirects. `resourceNames` restreint `get`, `update`, `patch` et `delete` à des noms précis, mais ne peut pas restreindre `list`, `watch` ou `create`, car ces opérations ne portent pas sur un objet nommé existant. Une règle `verbs: ["get","list"]` avec `resourceNames: ["mon-secret"]` autorise donc `list` sur tous les Secrets.

Un rôle de lecture minimal dans un namespace illustre la bonne granularité :

```yaml
rules:
- apiGroups: [""]
  resources: ["pods", "pods/log"]
  verbs: ["get", "list", "watch"]
```

Le sujet du binding doit être précis. Pour un ServiceAccount, indiquez toujours `kind: ServiceAccount`, le `name` et le `namespace` ; un binding qui omet le namespace vise le namespace du binding, ce qui crée parfois une identité inattendue. Les noms de ressources sont au pluriel (`pods`, `secrets`, `networkpolicies`) et les sous-ressources s'écrivent `pods/log`, `pods/exec`, `deployments/scale`. Évitez `*` dans `verbs`, `resources` ou `apiGroups`, qui élargit généralement beaucoup trop.

Méthode d'audit : listez d'abord les `cluster-admin`, puis les ClusterRoleBindings qui donnent `*` ou des droits d'écriture sur `nodes`, `secrets`, `pods/exec` ou `serviceaccounts/token`. Vérifiez ensuite les bindings applicatifs namespace par namespace. Pour chaque ServiceAccount, demandez quels verbes sont réellement nécessaires à l'application : souvent `get` sur un ConfigMap nommé ou aucun droit du tout. Enfin, testez avec `kubectl auth can-i --as=system:serviceaccount:<ns>:<sa> <verbe> <ressource> -n <ns>` et lisez le résultat. Un audit qui se limite à grep `cluster-admin` rate les escalades indirectes et les rôles agrégés.

Deux commandes utiles pour retrouver les sujets sensibles :

```bash
kubectl get clusterrolebindings -o json | jq -r '.items[] | select(.roleRef.name=="cluster-admin") | .subjects[]? | [.kind,.namespace,.name] | @tsv'
kubectl auth can-i create pods/exec -n app --as=system:serviceaccount:app:app
```

[Approfondir : RBAC, principes et pièges →](cours-complet.html#22-rbac-principes-et-pieges)

### 2.3 ServiceAccounts et jetons : l'identité des Pods

Un **ServiceAccount** donne une identité aux Pods qui appellent l'API ou un service externe. Chaque namespace possède un SA `default`, et tout Pod qui ne déclare pas `serviceAccountName` l'utilise. Le jeton est un **JWT** (JSON Web Token) signé par l'apiserver, dont les claims portent le namespace, le nom du SA, l'audience et l'expiration. Dans les versions modernes, le kubelet projette un jeton à durée limitée via le volume `serviceAccountToken` et l'API `TokenRequest`, puis le renouvelle ; l'ancien jeton stocké dans un Secret `type: kubernetes.io/service-account-token` n'est plus monté par défaut et ne doit pas être recréé pour contourner le mécanisme.

La règle de précédence de l'automount mérite d'être mémorisée : si le Pod définit explicitement `automountServiceAccountToken`, sa valeur l'emporte dans les deux sens ; sinon, la valeur du ServiceAccount s'applique ; si ni l'un ni l'autre n'est défini, le contrôleur d'admission monte le jeton. Attention aux contrôleurs : dans un Deployment, le champ doit être dans le `podTemplate`, pas seulement au niveau du Deployment, et un webhook mutating peut le réintroduire. Vérifiez toujours le Pod effectivement créé. Une application qui n'appelle pas l'API doit avoir `automountServiceAccountToken: false` ; si elle a besoin de l'API, donnez-lui un SA dédié avec un RBAC minimal et un jeton projeté à audience et durée courtes.

Un jeton monté reste un **bearer token** : quiconque lit `/var/run/secrets/kubernetes.io/serviceaccount/token` dans le Pod peut appeler l'API avec cette identité jusqu'à expiration. Un `exec`, une lecture de volume partagé, une application qui logue son environnement ou une page de diagnostic suffisent à le récupérer. Le jeton projeté réduit la fenêtre mais ne change pas la nature du risque. Ne partagez jamais un SA entre applications de privilèges différents : compromettre l'une donne les droits de l'autre, et faire tourner le jeton de l'une casse l'autre. Ne donnez aucun rôle au SA `default` ; si une application n'a besoin de rien, laissez-le sans droits et désactivez l'automount.

Pour inspecter l'existant :

```bash
kubectl -n app get sa
kubectl -n app get pod web -o jsonpath='{.spec.serviceAccountName} {.spec.automountServiceAccountToken}{"\n"}'
kubectl -n app get rolebindings,clusterrolebindings -o json | jq -r '.items[] | select(.subjects[]? | .kind=="ServiceAccount") | .metadata.name'
```

La deuxième commande révèle la valeur effective sur le Pod, pas sur le template ; la troisième liste les bindings qui mentionnent un ServiceAccount. Complétez par `kubectl auth can-i --list --as=system:serviceaccount:app:web -n app` pour voir les droits réels. En examen, vérifiez systématiquement que le Pod créé après correction a bien le champ attendu et que les droits ont disparu, sans casser l'accès légitime.

[Approfondir : ServiceAccounts →](cours-complet.html#23-serviceaccounts)

### 2.4 Durcir l'apiserver et le kubelet

L'apiserver est la porte d'entrée principale du cluster ; son fichier de manifeste statique (sur kubeadm, `/etc/kubernetes/manifests/kube-apiserver.yaml`) et ses drapeaux doivent être connus. Les réglages de base : `--anonymous-auth=false` pour ne pas créer d'identité `system:anonymous` ; `--authorization-mode=Node,RBAC` pour combiner la limitation des kubelets et RBAC ; `--tls-min-version=VersionTLS12` au minimum ; `--client-ca-file` pour valider les certificats clients ; `--service-account-issuer` et les clés associées pour les jetons de SA ; `--audit-policy-file` et `--audit-log-path` pour la traçabilité ; `--enable-admission-plugins=NodeRestriction` pour limiter ce qu'un kubelet peut modifier. Vérifiez aussi que les anciens ports non sécurisés n'écoutent plus et que l'API n'est pas exposée directement à Internet sans pare-feu ni liste d'autorisations.

Chaque drapeau ferme une porte précise. `--anonymous-auth=false` empêche qu'une requête sans identifiants obtienne l'identité anonyme et, si un binding trop généreux existe, lise des informations ou déclenche une action. `Node` dans le mode d'autorisation limite chaque kubelet à ses propres Pods et aux objets nécessaires ; il ne remplace pas RBAC pour les humains et les applications. `--client-ca-file` doit contenir la CA qui a signé les certificats clients, pas une liste de certificats feuilles. Changer l'issuer des jetons de ServiceAccount casse les jetons existants et les projections OIDC : planifiez la rotation. Les flags varient selon les versions et les distributions : lisez la commande réelle et les logs du composant avant de conclure.

Le kubelet possède sa propre chaîne d'authentification et d'autorisation, indépendante de celle de l'apiserver. Son serveur HTTPS sur 10250 accepte les certificats clients signés par `authentication.x509.clientCAFile`, les jetons de ServiceAccount validés par webhook, et éventuellement l'anonyme si `anonymous.enabled` est vrai. Côté autorisation, `authorization.mode: Webhook` délègue les décisions à l'apiserver ; `AlwaysAllow` ouvre l'API du nœud à toute identité authentifiée et est inacceptable. `readOnlyPort: 0` supprime le port HTTP 10255 qui exposait Pods, logs et métriques sans authentification. Comme le kubelet écoute sur l'interface du nœud, protégez 10250 par pare-feu ou groupe de sécurité : une NetworkPolicy ne filtre pas les ports de l'hôte et ne protège pas un Pod en `hostNetwork`.

Les **kubeconfigs** sont des portes d'entrée négligées. Un `admin.conf` contient un certificat client dans le groupe `system:masters`, qui contourne RBAC ; le copier sur un poste, dans une image ou dans un dépôt revient à donner les clés du cluster. Utilisez des identités nominatives via OIDC ou des certificats par personne, des contextes séparés par cluster, et `--kubeconfig` explicite dans les scripts pour éviter de dépendre du contexte courant. Vérifiez régulièrement les permissions des fichiers sensibles (`/etc/kubernetes/pki`, kubeconfigs, configuration de chiffrement, journaux d'audit) : `600` ou `700` selon le cas, propriétaire dédié.

Quelques vérifications rapides :

```bash
sudo grep -n -- '--' /etc/kubernetes/manifests/kube-apiserver.yaml | head -40
sudo ss -lntp | grep -E '6443|8080|10250|2379|2380'
curl -sk https://127.0.0.1:6443/api
curl -sk https://127.0.0.1:6443/api -H "Authorization: Bearer <token>"
```

La première commande montre les drapeaux effectifs ; la deuxième vérifie qu'aucun port oublié n'écoute ; les deux dernières comparent un accès anonyme (qui doit échouer) et un accès authentifié. Sur un kubelet, testez `curl -k https://<node>:10250/pods` et l'ancien `http://<node>:10255/pods` : le second doit être refusé. Si vous devez modifier un manifeste statique, le kubelet redémarre le composant : faites-le de façon contrôlée et vérifiez la reprise des Pods système, des webhooks et des charges critiques.

[Approfondir : Restreindre l'accès à l'API →](cours-complet.html#24-restreindre-lacces-a-lapi)

### 2.5 Mises à niveau et réponse aux vulnérabilités

Une mise à niveau Kubernetes est une opération distribuée : l'apiserver, etcd, les contrôleurs, le scheduler, le kubelet, kube-proxy et le runtime évoluent ensemble, avec une fenêtre pendant laquelle les versions diffèrent. La règle de **skew de version** encadre cette fenêtre : le kubelet ne doit jamais être plus récent que l'apiserver, et l'écart maximal entre composants est documenté par version. En pratique, on monte d'abord le plan de contrôle, puis les nœuds de travail un par un, puis les composants additionnels (CNI, CoreDNS, Ingress, opérateurs) qui ont leurs propres matrices de compatibilité. Sauter un minor n'est pas supporté par kubeadm : passez de `1.36` à `1.37`, puis à `1.38`, avec une vérification à chaque étape.

Avant toute montée, sauvegardez etcd avec `etcdctl snapshot save` sur un support hors du nœud, notez les versions et les drapeaux actuels, lisez les notes de version et les dépréciations (pluto, kubent, `kubectl api-resources`), et vérifiez que les manifestes statiques ne contiennent pas de flag supprimé. Le drain d'un nœud évince les Pods, sauf les DaemonSets ; assurez-vous que les charges ont une réplication suffisante ou un `PodDisruptionBudget`. `--delete-emptydir-data` supprime les données éphémères : utilisez-le en connaissance de cause. Après la montée, contrôlez `kubectl get nodes`, les Pods système, les certificats, les webhooks, le DNS et les charges critiques. Un retour arrière n'est pas une simple remise à la version précédente : etcd et les API peuvent avoir été migrés. La vraie protection reste la sauvegarde et un test en préproduction.

La gestion des vulnérabilités fait partie du durcissement. Surveillez les avis Kubernetes et CNCF, les CVE des composants (CNI, Ingress, runtime, images), utilisez des versions supportées et supprimez les fonctionnalités dangereuses inutiles. Scannez les images et les configurations, priorisez les vulnérabilités exploitables et les privilèges. En cas de compromission, isolez (cordon, drain, NetworkPolicy de quarantaine), révoquez les identités (jetons, certificats, Secrets), conservez les preuves, puis remédiez et reconstruisez. Un cluster durci n'est pas seulement bien configuré le jour de l'installation : il est maintenu, observé et capable de dire qui a fait quoi.

> **À retenir**
>
> Le module 2 se résume en trois réflexes. Distinguez AuthN (`401`), AuthZ (`403`) et admission pour corriger au bon endroit. Traitez RBAC comme un système additif : cherchez tous les chemins, y compris `create pods`, `pods/exec`, `serviceaccounts/token`, `impersonate`, `escalate` et `bind`, et testez avec `auth can-i --as`. Enfin, désactivez l'automount inutile, donnez des jetons courts et dédiés, et fermez l'apiserver comme le kubelet (anonyme, `AlwaysAllow`, port 10255).

## 3. System Hardening : hôte, noyau et Pods

### 3.1 Réduire l'empreinte du nœud

Un nœud Kubernetes est une machine Linux complète : le kubelet, le runtime de conteneurs (containerd ou CRI-O), le CNI et les agents de sécurité y tournent souvent en root ou avec des capacités élevées, et parlent à l'apiserver avec des identités puissantes. Les conteneurs partagent le noyau de l'hôte : une faille kernel, un montage `hostPath`, un socket de runtime monté ou un conteneur `privileged` peut transformer une compromission applicative en compromission du nœud, puis du cluster. Réduire l'empreinte ne remplace pas l'isolation des Pods, mais elle diminue ce qu'un attaquant trouve après y être parvenu : moins de binaires à détourner, moins de services à pivoter, moins de comptes et de clés à voler.

Le raisonnement par défaut est celui du **moindre privilège** à tous les étages. Sur l'hôte, cela signifie : une image système minimale ou immuable (Talos, Bottlerocket, Flatcar, distribution durcie) ; pas de compilateur, de shell interactif ni de gestionnaire de paquets inutiles ; les services qui ne servent pas sont désactivés ; SSH restreint aux clés nominatives, avec `PermitRootLogin no` et `PasswordAuthentication no` ; `sudo` journalisé et limité. Un nœud immuable complique aussi la vie de l'administrateur : la mise à jour passe par l'image système, le débogage par des conteneurs éphémères ou un accès hors bande. Le compromis doit être explicite, pas subi.

L'inventaire doit être concret. Relevez les paquets installés et les services actifs, les comptes avec shell ou UID 0, les clés autorisées dans `authorized_keys`, les ports en écoute (`ss -lntup`), les modules noyau chargés, les binaires setuid, les permissions des fichiers sensibles. Sur un nœud de lab, une commande comme `ss -lntup` révèle vite un kubelet en 10250, un runtime sur son socket Unix, parfois un port de métriques ou un serveur de debug oublié. Les fichiers qui comptent — `/etc/kubernetes/pki`, les kubeconfigs, `/etc/kubernetes/encryption-config.yaml`, les journaux d'audit, les clés SSH — doivent être en `600` ou `700` selon le cas, avec un propriétaire dédié. Un fichier de configuration lisible par tous peut contenir une clé de chiffrement ou un jeton d'administration.

Le socket du runtime est l'équivalent d'un accès root : `/run/containerd/containerd.sock` permet de créer, d'inspecter ou de supprimer des conteneurs, et donc souvent de monter le système de fichiers de l'hôte. Ne le montez jamais dans un Pod, et vérifiez qu'aucun `hostPath` ne l'expose. De la même manière, `hostPID` permet de voir et de signaler les processus de l'hôte, `hostNetwork` partage sa pile réseau et ses ports, `hostIPC` partage la mémoire inter-processus. Ces champs sont des frontières de confiance : chacun doit être justifié par un besoin précis et listé dans une exception. Un audit utile consiste à lister tous les Pods qui utilisent un `hostPath`, `hostNetwork`, `hostPID` ou `privileged` et à expliquer pourquoi ; dans un cluster bien tenu, cette liste est courte et connue.

[Approfondir : Réduire l'empreinte de l'hôte →](cours-complet.html#31-reduire-lempreinte-de-lhote)

### 3.2 AppArmor : un règlement de copropriété par chemins

**AppArmor** est un module **LSM** (Linux Security Module) qui restreint les opérations d'un processus : accès aux fichiers, capabilities, réseau, montages. Contrairement à SELinux, qui raisonne par étiquettes et par types, AppArmor raisonne par **chemins** et par opérations : un profil autorise `/etc/** r` en lecture, `/tmp/** rw` en lecture-écriture, et refuse `deny /usr/bin/** x`. Le profil est compilé par `apparmor_parser` puis chargé dans le noyau ; le runtime de conteneurs l'attache au processus du conteneur au démarrage, et les processus enfants en héritent.

Un profil peut être en mode `enforce` (les accès non autorisés sont refusés et journalisés) ou en mode `complain` (les accès sont autorisés mais journalisés). Le mode `complain` est utile pour construire et tester un profil sur un workload réel avant de le durcir, comme un mode « observation » d'un pare-feu. Dans Kubernetes, `securityContext.appArmorProfile` accepte trois types : `RuntimeDefault` (profil par défaut du runtime, qui interdit déjà certains montages et accès), `Localhost` (profil nommé que vous avez installé sur le nœud) et `Unconfined` (confinement désactivé, à éviter). Les versions anciennes utilisaient l'annotation `container.apparmor.security.beta.kubernetes.io/<conteneur>: localhost/<profil>` ; connaissez-la pour lire les manifestes existants.

La difficulté principale est opérationnelle : un profil `Localhost` doit exister sur **chaque nœud** où un Pod peut être programmé. Sur un cluster autoscalé ou hétérogène, si le profil manque sur un nouveau nœud, le Pod échoue avec une erreur du type « profile not found » ou « apparmor denied ». Il faut donc distribuer les profils par l'image du nœud, un DaemonSet ou une configuration de machine, et prévoir leur mise à jour. Modifier un profil sur le nœud n'affecte pas forcément les conteneurs déjà démarrés : leur processus a hérité du profil au lancement, et un redémarrage du Pod est souvent nécessaire. Les refus se lisent dans `dmesg` ou `journalctl -k` (`apparmor="DENIED"`), dans les événements du Pod et parfois dans les logs du runtime.

Exemple minimal de référencement :

```yaml
securityContext:
  appArmorProfile:
    type: Localhost
    localhostProfile: cks-deny-write
```

Testez toujours avec un Pod de démonstration sur chaque type de nœud. Un profil qui refuse l'écriture dans `/tmp` doit faire échouer `touch /tmp/x`, tandis qu'un Pod sans restriction réussit. Vérifiez que l'application ne casse pas sur ses écritures légitimes (cache, sockets, fichiers temporaires) : un profil trop strict produit des erreurs peu explicites et des redémarrages en boucle. En production, commencez par `RuntimeDefault` pour toutes les charges, puis ajoutez des profils `Localhost` là où le besoin de confinement est justifié, avec un test et une revue documentés.

[Approfondir : AppArmor →](cours-complet.html#32-apparmor)

### 3.3 seccomp : filtrer les appels système

**seccomp** (secure computing mode) est un mécanisme du noyau qui filtre les **appels système** (syscalls). Un filtre BPF attaché au processus examine à chaque appel le numéro de l'appel, et éventuellement quelques arguments scalaires, puis renvoie une action : `ALLOW`, `ERRNO` (l'appel échoue avec une erreur), `KILL_PROCESS`, `TRAP` ou `LOG`. Le filtre s'applique au thread et est hérité par les threads et processus enfants. Il ne peut pas inspecter le contenu pointé par un argument — un chemin de fichier, un buffer — ce qui explique pourquoi seccomp ne remplace ni AppArmor ni les permissions Unix.

Dans Kubernetes, `securityContext.seccompProfile` propose `RuntimeDefault` (profil raisonnable fourni par le runtime, recommandé et exigé par PSS `restricted`), `Unconfined` (aucun filtre, à éviter) et `Localhost` (profil JSON placé sur le nœud). Le mode `RuntimeDefault` ne demande aucun fichier et bloque déjà plusieurs appels dangereux comme `ptrace`, `mount`, `kexec_load` ou `bpf` selon les versions. Un profil `Localhost` doit être déposé dans le répertoire de seccomp du kubelet (souvent `/var/lib/kubelet/seccomp/`) sur chaque nœud et référencé par un chemin relatif à ce répertoire ; le Pod échoue au démarrage si le fichier manque ou si le JSON est invalide.

Un profil personnalisé se construit à partir d'une trace réelle, pas d'une liste théorique. L'approche saine : exécuter l'application sous `strace` ou un outil équivalent, relever les appels réellement utilisés, autoriser ceux-là et renvoyer `ERRNO` pour le reste, puis élargir progressivement en écoutant les erreurs. Un profil minimal qui n'autorise que `read`, `write`, `exit`, `futex` ou `mmap` cassera vite une application qui utilise `epoll_wait`, `socket`, `clone`, `openat` ou `getrandom`. Le mode `SCMP_ACT_LOG` permet d'observer les appels qui seraient bloqués avant de passer à un refus effectif, ce qui réduit les mauvaises surprises. Testez les images qui embarquent leur propre runtime (Java, Go avec cgo, navigateurs headless) : elles peuvent appeler des syscalls bloqués et échouer avec un `Operation not permitted` peu explicite.

Vérifier le profil effectif demande de regarder à la fois le manifeste et le processus :

```bash
kubectl get pod app -o jsonpath='{.spec.securityContext.seccompProfile}{"\n"}'
kubectl exec app -- grep -E 'Seccomp|Cap' /proc/self/status
```

`Seccomp: 2` indique qu'un filtre est actif ; `Seccomp: 0` indique aucun filtre. Les champs `CapEff`, `CapPrm` et `CapBnd` montrent les capabilities effectives. En cas d'échec au démarrage avec un message mentionnant seccomp, lisez `kubectl describe pod` et les événements : le profil `Localhost` est probablement absent ou invalide. La remédiation consiste soit à fournir le profil sur le nœud, soit à revenir à `RuntimeDefault` si la tâche le permet. Ne désactivez pas seccomp pour faire taire une erreur sans comprendre quel appel est bloqué : un conteneur sans filtre conserve une surface d'exploitation noyau bien plus large.

[Approfondir : seccomp →](cours-complet.html#33-seccomp)

### 3.4 Capabilities et securityContext

Les **capabilities** Linux découpent les pouvoirs de root en privilèges nommés : `CAP_NET_ADMIN` pour administrer le réseau, `CAP_SYS_PTRACE` pour tracer des processus, `CAP_DAC_READ_SEARCH` pour contourner certaines lectures de fichiers, `CAP_CHOWN` pour changer de propriétaire, `CAP_NET_BIND_SERVICE` pour écouter sur un port inférieur à 1024. Un processus root possède typiquement un ensemble de capabilities effectives, permises et héritables ; un processus non-root peut en recevoir via un binaire setuid, un fichier marqué par `setcap` ou l'héritage. Un runtime de conteneurs accorde par défaut un ensemble limité (souvent `CHOWN`, `DAC_OVERRIDE`, `FOWNER`, `FSETID`, `KILL`, `SETGID`, `SETUID`, `SETFCAP`, `NET_BIND_SERVICE`, `NET_RAW`, `SYS_CHROOT`, `MKNOD`, `AUDIT_WRITE`). `capabilities.drop: ["ALL"]` retire tout, puis `add` réintroduit uniquement le nécessaire. L'ordre compte : ajouter `NET_BIND_SERVICE` sans supprimer `ALL` conserve aussi les capabilities par défaut.

Un `securityContext` durci combine plusieurs verrous complémentaires. `runAsNonRoot: true` est vérifié par le kubelet au démarrage : si l'image a `USER 0` ou si `runAsUser: 0` est explicite, le conteneur est refusé. `runAsUser`, `runAsGroup` et `fsGroup` fixent des UID/GID non nuls et les droits des volumes. `allowPrivilegeEscalation: false` positionne `no_new_privs` : un binaire setuid ou un fichier avec capabilities ne peut plus élever ses privilèges, même si le bit setuid est présent dans l'image. `readOnlyRootFilesystem: true` monte la racine du conteneur en lecture seule : l'application doit écrire dans des volumes montés (`emptyDir`, PVC) ou des chemins déclarés ; cela bloque une partie des techniques de persistance dans `/tmp` ou `/usr/local/bin`, mais pas l'écriture dans un volume inscriptible. `seccompProfile` et `appArmorProfile` ajoutent respectivement le filtrage des syscalls et le confinement par chemins.

Exemple de Pod durci, à adapter à l'application :

```yaml
securityContext:
  runAsNonRoot: true
  seccompProfile: {type: RuntimeDefault}
containers:
- name: app
  securityContext:
    allowPrivilegeEscalation: false
    readOnlyRootFilesystem: true
    capabilities: {drop: ["ALL"]}
```

`privileged: true` est un cas à part : il donne tous les devices, désactive seccomp et AppArmor et monte `/sys` et `/proc` avec des permissions larges. Il doit être interdit par défaut et audité comme une exception. `hostNetwork`, `hostPID` et `hostIPC` cassent chacun une frontière d'isolation et doivent être justifiés individuellement. `procMount: Unmasked` expose des parties de `/proc` normalement masquées ; `hostPath` en écriture peut modifier le nœud. Enfin, les volumes montés doivent rester cohérents avec `runAsNonRoot` : un volume appartenant à root et inscriptible par tous peut annuler une partie du bénéfice.

L'analogie des clés spéciales aide à mémoriser : root n'est plus un trousseau universel mais une série de clés séparées, et le bon `securityContext` ne laisse sur le porte-clés que celles que l'application utilise vraiment. Une application qui écoute sur 8080 n'a pas besoin de `NET_BIND_SERVICE` ; une application qui n'écrit que dans `/tmp` n'a pas besoin d'un rootfs inscriptible ; une application qui n'appelle pas l'API n'a pas besoin de jeton de ServiceAccount. Chaque capacité retirée réduit le rayon d'action d'une compromission.

Vérifiez les capabilities effectives après démarrage :

```bash
kubectl exec app -- grep Cap /proc/self/status
kubectl exec app -- sh -c 'id; touch /tmp/x 2>&1 || true'
```

Un `CapEff` à `0000000000000000` (ou très réduit) et un `touch` refusé sur un rootfs en lecture seule confirment le durcissement. Si l'application a besoin d'écrire, montez un `emptyDir` sur le chemin concerné plutôt que de rendre toute la racine inscriptible. Si elle a besoin d'un port privilégié, préférez un port supérieur à 1024 ou ajoutez seulement `NET_BIND_SERVICE` après `drop: ["ALL"]`.

[Approfondir : Capabilities et securityContext →](cours-complet.html#34-capabilities-et-securitycontext)

### 3.5 Analyse statique : utile mais pas suffisante

Les outils d'analyse statique lisent un manifeste ou une image avant déploiement et signalent des mauvaises configurations. **Kubesec** attribue un score numérique à un Pod ; **kube-linter** et **kube-score** appliquent des règles de bonnes pratiques (limites, sondes, `securityContext`, tag d'image) ; **Trivy** analyse images, systèmes de fichiers et configurations IaC ; **Checkov** couvre Kubernetes et Terraform ; **Conftest/OPA** permet des politiques personnalisées sur du YAML. Leur intérêt est de donner un retour rapide en CI et de rendre les règles explicites. Leur limite est double : ils lisent le texte déclaré, pas le comportement réel, et ils produisent des faux positifs, notamment sur les DaemonSets système qui ont légitimement besoin de privilèges.

Un score élevé n'est pas une mesure de sécurité. Kubesec peut attribuer un bon score à un Pod dont l'image contient une backdoor ou une CVE critique, ou à un manifeste qui sera muté par un webhook après le scan. Un scanner de configuration ne voit ni les valeurs injectées par Helm ou Kustomize, ni les mutations à l'admission, ni l'image réellement tirée. Un scanner d'image détecte des vulnérabilités connues dans les paquets et bibliothèques, pas un comportement malveillant ni une configuration dangereuse de l'application. Les sévérités dépendent de la base de vulnérabilités et du moment du scan : une CVE `CRITICAL` dans une bibliothèque non exposée n'a pas le même poids qu'une CVE `HIGH` dans un composant accessible depuis Internet.

Exemples d'usage en CI :

```bash
kube-linter lint manifests/
kubesec scan pod.yaml | jq '.[0].score, .[0].advice'
trivy config --severity HIGH,CRITICAL manifests/
```

Définissez des seuils et des exceptions explicites : échec sur les règles critiques (privileged, `hostNetwork`, `runAsUser: 0`, absence de seccomp, Secret en clair), avertissement sur les règles de qualité (limites, sondes). Versionnez le fichier d'exceptions avec un propriétaire et une date de revue. Évitez les `|| true` dans les scripts CI, qui transforment un contrôle en simple information et masquent les régressions. Archivez les rapports avec le commit ou le digest de l'image pour pouvoir répondre à la question « cette image a-t-elle été scannée dans cet état ? ».

> **À retenir**
>
> Le module 3 durcit trois couches : l'hôte (surface minimale, accès root exceptionnel, socket runtime interdit aux Pods), le noyau (AppArmor par chemins, seccomp par syscalls, capabilities réduites à zéro puis ajoutées au strict nécessaire) et le manifeste (`runAsNonRoot`, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem`, seccomp `RuntimeDefault`). Les scanners statiques donnent un signal rapide, mais seuls l'admission et la vérification à l'exécution imposent réellement la politique.

## 4. Minimiser les vulnérabilités des microservices

### 4.1 Pod Security Standards en profondeur

Les **Pod Security Standards** (PSS) définissent le contrat de sécurité d'un Pod ; **Pod Security Admission** (PSA) est le contrôleur intégré qui l'applique. PSA est un contrôleur **validating** : il évalue le Pod au moment de sa création ou de sa mise à jour, avant l'écriture dans etcd, et ne modifie rien. C'est une différence majeure avec un webhook mutating ou avec Kyverno : PSA ne peut pas compléter un `securityContext` manquant, il accepte ou refuse le Pod tel qu'il a été soumis. Il évalue le Pod final, après les mutations des autres contrôleurs d'admission, mais avant que le kubelet ne le voie. Un `Deployment` ou un `DaemonSet` peut donc être créé sans erreur alors que les Pods qu'il engendre sont refusés : le contrôleur réessaie en boucle et les événements du ReplicaSet ou du DaemonSet affichent les violations.

Les trois profils se distinguent par leur niveau d'exigence. `privileged` n'impose rien. `baseline` interdit les réglages dangereux : `privileged: true`, `hostNetwork`, `hostPID`, `hostIPC`, `hostPort`, `hostPath` hors types autorisés, `procMount: Unmasked`, les capabilities ajoutées au-delà d'une liste blanche, les volumes de type non autorisé et un `seccompProfile` `Unconfined`. `restricted` va plus loin : `runAsNonRoot`, `allowPrivilegeEscalation: false`, `capabilities.drop: ["ALL"]`, `seccompProfile` `RuntimeDefault` ou `Localhost`, `runAsUser` non nul, volumes autorisés uniquement, interdiction de `hostNetwork`, `hostPID`, `hostIPC` et `hostPort`. Certains contrôles de `baseline` sont tolérés différemment selon les versions ; lisez le message d'erreur plutôt que de deviner.

L'application se fait par labels de namespace, avec trois modes : `enforce` refuse, `audit` enregistre une violation sans bloquer, `warn` renvoie un avertissement à l'appelant. Un namespace sans label reste en `privileged` implicite : c'est le trou le plus courant. La séquence recommandée est `audit` et `warn` d'abord, pour mesurer l'impact sur les charges existantes, puis `enforce` après correction. Les messages PSA nomment le champ fautif et le conteneur, par exemple `allowPrivilegeEscalation != false`. Corrigez le `securityContext` au niveau du Pod ou du conteneur ; ne dégradez pas tout le namespace parce qu'un DaemonSet système échoue. Isolez ce composant dans un namespace dédié avec un profil adapté et une exemption documentée.

Deux réglages fins méritent attention. Les labels `*-version: latest` suivent la version de l'apiserver et peuvent changer de comportement lors d'une montée : pour un cluster stable, épinglez la version du profil (`enforce-version: v1.37`) et mettez-la à jour consciemment. Les exemptions PSA se configurent dans `AdmissionConfiguration` passé à l'apiserver (`--admission-control-config-file`) et peuvent cibler des namespaces, utilisateurs ou groupes ; elles sont utiles pour les composants système mais doivent être étroites et revues. Un changement de label `enforce` ne réécrit pas les Pods existants : il faut les recréer pour qu'ils soient évalués. Enfin, PSA ne couvre ni les limites de ressources, ni les images, ni les signatures, ni le réseau, ni les Secrets : un Pod `restricted` peut parfaitement tirer une image `:latest` vulnérable ou monter un Secret trop permissif.

Un exemple chiffré : dans un cluster de soixante namespaces, appliquer `restricted` en `enforce` directement sur tous les namespaces casse en général une dizaine de composants d'infrastructure et quelques applications qui écrivent dans leur rootfs ou tournent en root. La démarche en deux semaines — audit sur tous, correction des charges, isolement des composants système, puis enforce — coûte moins cher qu'un retour en arrière d'urgence. En examen, une tâche typique demande de corriger un Pod refusé par PSA : lisez le message, ajoutez les champs manquants (`runAsNonRoot`, `allowPrivilegeEscalation: false`, `drop: ["ALL"]`, `seccompProfile`), ajoutez un volume pour les écritures légitimes, puis vérifiez avec `kubectl apply --dry-run=server` et les événements.

[Approfondir : Pod Security Standards en profondeur →](cours-complet.html#41-pod-security-standards-en-profondeur)

### 4.2 Secrets : comprendre le cycle de vie complet

Un Secret Kubernetes est un objet encodé en **base64** dans son champ `data` ; le base64 est réversible et ne chiffre rien. Sans configuration, un Secret se lit en clair dans etcd et dans `kubectl get secret -o yaml`. Le risque principal n'est donc pas le transport TLS entre vous et l'apiserver, mais **qui peut lire l'objet** et **où il est stocké**. Les chemins d'exposition sont nombreux : un accès RBAC `get secrets` trop large, un snapshot etcd non chiffré, un manifeste committé dans Git, une variable d'environnement affichée par une page de diagnostic, un log de crash qui imprime la configuration, un volume partagé.

La protection se pense par couches. **Au repos**, l'`EncryptionConfiguration` de l'apiserver déclare un fournisseur (`aescbc`, `aesgcm`, ou **KMS**) et une liste ordonnée de clés : la première chiffre les nouvelles écritures, les suivantes permettent de déchiffrer les anciennes. Une rotation consiste à ajouter une clé en tête, à réécrire les Secrets, puis à retirer l'ancienne après vérification. Avec KMS, l'apiserver ne détient pas la clé en clair : il l'enveloppe auprès d'un service externe, ce qui ajoute une dépendance de disponibilité au démarrage et à la rotation. Testez toujours que l'apiserver redémarre avec la configuration et que les Secrets existants restent lisibles ; une clé perdue rend les Secrets illisibles, ce qui est pire qu'une fuite. **En transit**, TLS vers l'apiserver et le kubelet, sans désactiver la vérification. **À l'accès**, un RBAC minimal, un verbe `get` sur des noms précis quand c'est possible, pas de `list` ni `watch` inutiles, et des namespaces séparés.

Côté Pod, préférez un volume Secret monté en lecture seule plutôt qu'une variable d'environnement. Un fichier peut avoir un `defaultMode` restrictif (`0440`), n'apparaît pas dans l'environnement du processus et n'est pas répliqué dans un dump d'environnement ; un `subPath` fige toutefois le fichier au démarrage, et l'application doit relire le fichier pour bénéficier d'une mise à jour. Un Secret `immutable: true` ne peut plus être modifié : c'est une protection contre les altérations silencieuses, mais la rotation impose de créer un nouveau Secret et de redémarrer les Pods. Ne mettez jamais un Secret dans Git, même dans un dépôt privé ; s'il y est arrivé, considérez-le compromis et révoquez-le, car le retirer du dernier commit ne l'efface ni de l'historique, ni des clones, ni des caches.

Un exemple concret : une équipe stocke une chaîne de connexion de base de données dans un ConfigMap « parce que c'est plus simple ». Le ConfigMap est lisible par tous les Pods du namespace via RBAC et par toute personne ayant `get configmaps` ; la valeur fuit dans les journaux de l'application. Un Secret correctement monté, chiffré au repos et limité par `resourceNames` réduit la surface sans supprimer le besoin de rotation. Sur une centaine de Secrets, identifiez ceux qui ne sont plus utilisés, ceux qui ne sont pas immuables, ceux dont la clé de chiffrement n'est pas KMS : chaque catégorie est un chantier priorisé.

[Approfondir : Secrets, protection de bout en bout →](cours-complet.html#42-secrets-protection-de-bout-en-bout)

### 4.3 Isolation des charges et runtimes sandboxés

Un **namespace** est une frontière logique pour les noms et pour RBAC, pas une frontière de sécurité du noyau. Deux Pods de deux locataires sur le même nœud partagent le noyau, les interfaces réseau de l'hôte, souvent le stockage local et les capabilities du runtime. Si l'un des locataires peut créer un Pod privilégié, monter un `hostPath`, utiliser le socket du runtime ou exploiter une faille kernel, il peut atteindre l'hôte et donc les Pods de l'autre. L'isolation **multi-tenant** combine donc plusieurs contrôles : RBAC et admission pour empêcher les objets dangereux, Pod Security pour le `securityContext`, NetworkPolicy pour le réseau, quotas pour les ressources, pools de nœuds dédiés ou runtime sandboxé pour les charges les plus exposées.

Les ressources **cluster-scoped** échappent au namespace et méritent une vigilance particulière : `Node`, `StorageClass`, `PersistentVolume`, `CustomResourceDefinition`, `ClusterRole`, `ValidatingWebhookConfiguration`. Un locataire qui peut créer ou modifier un CRD ou un webhook peut affecter tous les autres, voire contourner les politiques d'admission. Vérifiez que les tenants ne possèdent pas ces droits et que les contrôleurs qui créent ces objets sont réservés à l'équipe plateforme. Les `ResourceQuota` limitent la consommation agrégée d'un namespace, les `LimitRange` fournissent des valeurs par défaut et des bornes par conteneur, les `PodDisruptionBudget` protègent la disponibilité lors des drains. Ce ne sont pas des contrôles de sécurité au sens strict, mais un locataire qui crée des milliers de Pods ou consomme toute la mémoire d'un nœud provoque un déni de service sur ses voisins.

Pour les charges non fiables, un **runtime sandboxé** ajoute une frontière que le conteneur standard n'offre pas. **gVisor** implémente l'interface système en espace utilisateur : le processus de la charge parle à un noyau en espace utilisateur (Sentry), ce qui réduit l'exposition au noyau de l'hôte, au prix de compatibilité et de performance sur certains appels. **Kata Containers** place chaque Pod dans une micro-VM : l'isolation est plus forte, mais le démarrage et la consommation mémoire augmentent. On les expose par une `RuntimeClass` référencée dans le Pod (`runtimeClassName: gvisor`). Si la RuntimeClass n'existe pas ou si le handler n'est pas installé sur le nœud, le Pod reste en échec ; lisez `describe pod` et les événements. Certaines charges `privileged` ou avec des devices spéciaux ne fonctionnent pas sous gVisor, ce qui est souvent le comportement recherché.

Un scénario concret : un SaaS héberge des fonctions exécutées par des clients dans un cluster partagé. Chaque tenant a son namespace, son quota et son ServiceAccount, avec NetworkPolicy deny par défaut. Les fonctions les plus exposées tournent dans un pool de nœuds dédié avec `runtimeClassName: gvisor` ; les composants plateforme restent dans un pool séparé. Le jour où un tenant découvre un exécution de code dans son Pod, il ne peut ni lire les Secrets des autres namespaces, ni joindre leurs Services, ni atteindre le socket du runtime ; le rayon d'impact reste son propre espace. C'est cet objectif de **blast radius** borné qu'il faut mesurer, pas une liste de fonctionnalités cochées.

[Approfondir : Isolation des charges →](cours-complet.html#43-isolation-des-charges)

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

[Approfondir : Chiffrement Pod-à-Pod →](cours-complet.html#44-chiffrement-pod-a-pod)

### 4.5 Durcir les workloads de bout en bout

Un workload durci n'est pas seulement un Pod avec `runAsNonRoot`. C'est un ensemble de décisions cohérentes sur l'identité, les fichiers, les ressources, le réseau et le cycle de vie. L'objectif est de borner ce qu'une application compromise peut faire et ce qu'elle peut révéler. Une application qui n'appelle pas l'API ne doit pas porter de jeton ; une application qui n'écrit que dans `/tmp` ne doit pas avoir un rootfs inscriptible ; une application qui expose un port interne ne doit pas être joignable depuis tous les namespaces ; une application qui consomme de la mémoire ne doit pas pouvoir évincer ses voisines.

La liste de contrôle d'un Deployment sain comprend : un `securityContext` restrictif au niveau Pod et conteneur (`runAsNonRoot`, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem`, `capabilities.drop: ["ALL"]`, `seccompProfile: RuntimeDefault`), des volumes explicites pour les écritures légitimes, une image épinglée par digest, un `serviceAccountName` dédié avec `automountServiceAccountToken: false`, des `requests` et `limits` réalistes, des sondes (`liveness`, `readiness`, `startup`) adaptées, un `PodDisruptionBudget`, et une NetworkPolicy qui n'ouvre que les flux nécessaires. Les sondes qui lancent `curl` ou `sh` dans un conteneur minimal ajoutent des processus et parfois des binaires : préférez une sonde applicative ou un endpoint dédié.

Les limites de ressources sont aussi un contrôle de sécurité. Sans elles, un Pod peut consommer toute la mémoire ou le CPU d'un nœud, provoquer des évictions en cascade ou masquer une compromission par un déni de service. `LimitRange` fournit des valeurs par défaut aux conteneurs qui n'en déclarent pas, `ResourceQuota` borne le total d'un namespace. Les sondes permettent au kubelet de redémarrer un conteneur bloqué ou de l'écarter du Service ; un `terminationGracePeriodSeconds` trop court peut toutefois couper une application en pleine écriture. Un `PodDisruptionBudget` garantit qu'un drain ne retire pas simultanément toutes les répliques d'un service critique.

Un scénario chiffré aide à mesurer l'écart. Une application compromise dans un Pod « par défaut » peut : appeler l'API avec le jeton du SA `default`, joindre tous les Services du cluster, écrire dans son rootfs pour déposer un binaire, et éventuellement contacter `169.254.169.254`. La même application dans un Pod durci : aucun jeton monté, aucun droit RBAC, NetworkPolicy limitée à sa base et à son cache, rootfs en lecture seule avec un volume `/tmp` éphémère, capabilities vides, seccomp actif. L'attaquant dispose encore de l'application et de ses secrets légitimes, mais ses mouvements latéraux et sa persistance sont fortement réduits. Aucun contrôle ne protège à lui seul : le rootfs en lecture seule complique la persistance, il n'empêche pas une évasion ; seccomp réduit les appels dangereux, il ne filtre pas les accès fichiers ; NetworkPolicy limite le réseau, il ne protège pas un Pod en `hostNetwork`.

> **À retenir**
>
> Le module 4 borne le rayon d'impact d'un Pod compromis. PSA `restricted` fixe le plancher de sécurité du Pod ; les Secrets se protègent par chiffrement au repos, RBAC étroit, montage en volume et rotation ; l'isolation multi-tenant combine namespaces, quotas, NetworkPolicy, pools de nœuds et runtimes sandboxés ; le chiffrement Pod-à-Pod se vérifie à deux niveaux, tunnel de nœud et mTLS d'identité ; et un workload durci se reconnaît à ses champs, pas à son intention.

## 5. Sécurité de la chaîne d'approvisionnement

### 5.1 Le modèle de menace : une confiance transitive

La **chaîne logistique logicielle** (supply chain) couvre tout ce qui entre dans le cluster : code source, dépendances, images de base, binaires, outils de build, registre et pipeline. Le problème central est la **confiance transitive** : le cluster fait confiance à l'image parce qu'elle vient du registre, le registre fait confiance au pipeline parce qu'il détient les identifiants, le pipeline fait confiance au dépôt et aux dépendances. Si un maillon est compromis, l'attaquant n'a pas besoin d'exploiter une faille dans le cluster : il fabrique un artefact qui ressemble à une mise à jour légitime et le déploiement l'accepte. Les attaques SolarWinds, xz ou les actions tierces de CI compromises ne ressemblent pas à des intrusions ; elles ressemblent à des livraisons normales.

Chaque maillon a ses menaces et ses contrôles. Le tableau suivant sert de grille de lecture :

| Maillon | Menace typique | Contrôle |
|---|---|---|
| Code et dépendances | Dépendance malveillante, typosquatting, secret committé | Revue, lockfiles, analyse SCA, signatures de paquets |
| Build | Runner compromis, cache empoisonné, action tierce non épinglée | Runner isolé et éphémère, permissions minimales, provenance |
| Image | Base vulnérable, binaire ajouté, tag mutable | Image minimale, digest, scan, signature |
| Registre | Push anonyme, écrasement de tag, image remplacée | Authentification, immutabilité des tags, scan, signature |
| Déploiement | Manifeste modifié, image non signée, `:latest` | GitOps relu, admission avec vérification, digest |
| Runtime | Charge compromise, latéralisation | PSS, NetworkPolicy, Falco, immutabilité |

Le **digest** est l'identité immuable d'une image : une empreinte SHA-256 du contenu (`sha256:...`). Un tag comme `v1.2` ou `latest` est un pointeur mutable : le registre peut le faire pointer vers une autre image entre le scan et le déploiement. Un attaquant qui obtient un droit de push, ou qui compromet un miroir, réécrit le tag et livre son image sous un nom familier. Épingler par digest ne suffit pas si le registre lui-même est compromis, mais cela ferme la porte de la substitution silencieuse et rend la vérification de signature significative. La première question d'un modèle de menace est donc : qui peut écrire dans le registre, modifier le pipeline, créer un tag ou changer une politique d'admission ?

Les menaces internes et les erreurs de configuration sont aussi fréquentes que les attaques externes. Un développeur qui pousse un Secret dans une branche, un pipeline qui utilise un jeton CI avec des droits `write-all`, un registre qui autorise l'écrasement des tags, un webhook d'admission qui échoue en mode ouvert, une image de base non mise à jour pendant six mois : chacun crée un chemin d'exploitation. La sécurité de la chaîne ne s'arrête pas à la frontière du cluster ; elle inclut les accès légitimes, la séparation des rôles, les environnements protégés et la revue des changements de pipeline. Une signature prouve qui a signé, pas que le build était sain : si le pipeline est compromis, l'artefact sera signé et malveillant. La défense consiste à rendre la chaîne **vérifiable** de bout en bout, pas à empiler des badges.

[Approfondir : Le modèle de menace de la chaîne logistique →](cours-complet.html#51-le-modele-de-menace-de-la-chaine-logistique)

### 5.2 Images minimales et build reproductible

Une image conteneur est une pile de couches. Une couche de base vulnérable ou un outil de build compromis contamine tout ce qui en dérive. La première défense est de **réduire la surface** : image finale minimale ou **distroless**, sans shell ni gestionnaire de paquets ni compilateur, utilisateur non root, aucun Secret dans les couches, fichiers inutiles supprimés. Une image Debian complète embarque parfois des centaines de paquets et des milliers de fichiers ; une image distroless Go peut se limiter à un binaire et aux certificats, avec un écart de taille d'un facteur dix à trente (par exemple 900 Mo contre 25 Mo). Le nombre de CVE connues suit souvent la même pente : moins de composants, moins de bibliothèques à scanner et à corriger.

La réduction n'est pas une garantie d'innocuité. Une image minimale peut contenir un binaire setuid oublié, un shell conservé par erreur ou une porte dérobée ajoutée lors du build ; vérifiez le contenu réel avec `docker history`, `syft` ou `dive` plutôt que de vous fier au nom de la distribution. Un autre compromis est le débogage : sans shell, `kubectl exec -it pod -- sh` échoue. Il faut alors utiliser un conteneur éphémère (`kubectl debug`) ou une image de debug séparée qui ne doit jamais être déployée en production. Prévoyez cette procédure avant l'incident, pas pendant.

Un build sain est multi-étapes : l'image de compilation contient les outils, l'image finale ne reçoit que le binaire et les fichiers d'exécution. Les dépendances sont verrouillées (`go.sum`, `Cargo.lock`, `package-lock.json` ou équivalents) et l'installation en CI utilise le mode verrouillé. Les secrets de build ne passent jamais par `ARG`, `ENV` ou `COPY` : une couche d'image conserve l'historique et peut être extraite même si un fichier est supprimé plus tard. Utilisez les secrets BuildKit ou une injection au moment de l'exécution. Pour la **reproductibilité**, un même commit, les mêmes dépendances verrouillées et le même builder doivent produire le même digest ; une différence devient alors un signal d'altération ou de dérive. `SOURCE_DATE_EPOCH`, un ordre de couches stable et un build sans copie de secrets y contribuent.

Exemple de principe, réduit à l'essentiel :

```dockerfile
FROM golang:1.24-bookworm AS build
RUN go mod download && go mod verify
FROM gcr.io/distroless/static-debian12:nonroot
COPY --from=build /out/app /app
USER 65532:65532
ENTRYPOINT ["/app"]
```

L'image finale distroless n'a pas de shell, tourne en UID non nul et ne contient ni compilateur ni code source. La base elle-même doit être mise à jour régulièrement et rescannée après reconstruction : une image minimale construite il y a deux ans reste vulnérable même si elle a peu de paquets. Le pipeline doit pouvoir reconstruire et republier rapidement en cas de CVE critique dans la base ou une dépendance directe. Enfin, ne versionnez jamais de clés SSH, de kubeconfig, de fichier `.env` ou de certificats dans l'image ; un secret dans une couche est un secret exposé.

[Approfondir : Images minimales →](cours-complet.html#52-images-minimales)

### 5.3 SBOM, provenance et signatures

Une **SBOM** (Software Bill of Materials) est l'inventaire des composants, versions, licences et relations d'un artefact, aux formats **SPDX** ou **CycloneDX**. Elle répond vite à la question « suis-je affecté par la CVE X ? » et permet de retrouver quelles images déployées contiennent un composant donné, dans quelle version et depuis quand. Un outil comme Syft analyse une image et produit une SBOM ; Trivy peut en générer une et scanner les vulnérabilités ; Grype consomme une SBOM pour évaluer les CVE. Deux outils peuvent produire des SBOM différentes pour la même image, car ils ne détectent pas les mêmes composants (binaires Go statiques, jars Java, wheels Python, dépendances embarquées sans métadonnées). Croisez les résultats et rattachez la SBOM au **digest**, pas au tag ; une SBOM sans correspondance avec l'image réellement exécutée ne sert à rien.

La **provenance** décrit comment l'artefact a été construit : dépôt, commit, workflow, builder, paramètres. Elle se matérialise par une attestation signée, souvent au format in-toto. **SLSA** (Supply-chain Levels for Software Artifacts) définit des niveaux de garantie croissants sur le processus de build : provenance non vérifiée, provenance signée par le build, build hébergé avec isolation, build vérifiable avec sources et paramètres contrôlés. Une attestation SLSA produite par un builder géré indique le dépôt, le commit et le workflow ; `cosign verify-attestation` vérifie la signature et permet à l'admission de contrôler que l'image vient bien du dépôt et de la branche attendus. Une attestation est aussi forte que l'identité qui la signe : un pipeline compromis peut produire une attestation valide pour une image malveillante. Le **VEX** (Vulnerability Exploitability eXchange) documente en plus les vulnérabilités jugées non exploitables dans un contexte donné, avec justification.

Une **signature** lie un artefact à une identité. L'outil de référence est **cosign** dans l'écosystème **Sigstore**, avec **Fulcio** (autorité de certification éphémère) et **Rekor** (journal de transparence). Le mode **keyless** utilise l'identité **OIDC** du runner (GitHub Actions, GitLab, Google) pour obtenir un certificat éphémère lié au workflow : aucune clé privée n'est stockée, mais le certificat porte le sujet et l'émetteur, qui doivent être vérifiés explicitement. Vérifier avec `--certificate-identity-regexp '.*'` et `--certificate-oidc-issuer-regexp '.*'` revient à accepter n'importe quelle identité signée par n'importe qui : utile pour un test, inacceptable pour une politique de production. Avec une clé, la clé privée doit vivre dans un HSM, un KMS ou un coffre, jamais dans le dépôt ou les variables CI en clair.

On signe le **digest**, jamais le tag seul. La signature est stockée à côté de l'image dans le registre (objet OCI) et porte sur le manifeste ou le digest ; la vérification récupère la signature, valide la chaîne de confiance et compare le digest. Rekor ajoute un journal des signatures qui permet de détecter une signature émise sans autorisation et de prouver l'existence d'une signature à un instant donné ; en environnement hors ligne, on peut utiliser un Rekor interne ou désactiver l'upload, mais on perd cette détectabilité a posteriori. Exemple de vérification exigeante :

```bash
cosign verify \
  --certificate-identity=https://github.com/org/repo/.github/workflows/release.yml@refs/heads/main \
  --certificate-oidc-issuer=https://token.actions.githubusercontent.com \
  registry.example/app@sha256:0123456789abcdef
```

La SBOM, la provenance et la signature ne bloquent rien en elles-mêmes : elles rendent l'artefact identifiable et vérifiable. Le blocage vient de l'admission et de la politique de déploiement, qui doivent refuser une image non signée, un digest inattendu ou une identité de signataire incorrecte.

[Approfondir : SBOM et provenance →](cours-complet.html#53-comprendre-et-produire-la-chaine-sbom-et-provenance)

[Approfondir : Signer et vérifier les artefacts →](cours-complet.html#54-signer-et-verifier-les-artefacts)

### 5.4 Admission, registre de confiance et analyse statique

La vérification à l'**admission** est le point où la chaîne devient une barrière. Une politique Kyverno `verifyImages` vérifie la signature et l'identité du signataire ; une règle de validation impose que l'image soit référencée par digest et provienne d'un registre autorisé. OPA Gatekeeper applique des contraintes Rego via `ConstraintTemplate` et `Constraint` ; les `ValidatingAdmissionPolicy` natives de Kubernetes permettent des contrôles CEL sans webhook pour les règles simples (digest, registre, labels). Avant de passer en `Enforce`, testez en `Audit` ou `Warn`, mesurez les refus et corrigez les images ou les manifestes. Excluez les namespaces système avec parcimonie et documentez chaque exclusion : une politique qui matche seulement les `Deployment` ou qui exclut trop largement laisse passer des initContainers, des sidecars injectés ou des Pods créés par un contrôleur.

La politique ne protège que si elle s'applique à tous les chemins de création. Un webhook d'admission peut être contourné par un composant privilégié, par un Pod créé directement, ou par une image déjà en cache sur le nœud si le contrôle ne s'applique qu'au pull. Combinez la vérification à l'admission avec une politique de pull restreinte, un contrôle des images des contrôleurs et une surveillance runtime. Pensez aussi à la disponibilité : une politique qui exige une signature échoue si le webhook de vérification ou le registre est indisponible, selon `failurePolicy`. En production, rendez le contrôle hautement disponible, mettez les décisions en cache et prévoyez une procédure de secours plutôt que de désactiver la sécurité en cas d'incident.

Le **registre de confiance** est le maillon logistique. Un registre interne (Harbor, Artifact Registry, ECR, ACR, GCR) doit imposer l'authentification, le contrôle d'accès en écriture, des tags immuables, une politique de rétention, un scan et la conservation des signatures. Les clusters ne devraient tirer que depuis des registres autorisés ; les `imagePullSecrets` sont dédiés par namespace ou par tenant, à durée courte et à rotation. Un miroir interne doit préserver les digests et les signatures. Un registre « interne » qui accepte les pushes anonymes ou l'écrasement des tags n'est pas plus sûr qu'un registre public.

L'**analyse statique** complète la chaîne en amont : `trivy image` pour les vulnérabilités des images, `grype` sur SBOM, `kube-linter`, `kubesec`, `checkov` ou `conftest` pour les manifestes et l'IaC. Elle ne remplace ni une politique d'admission à l'exécution, ni une revue humaine : elle détecte des motifs connus, pas le comportement d'une application. Définissez des seuils et une procédure d'exception revue par l'équipe sécurité, archivez les rapports avec le digest, et évitez les `|| true` qui désarment les contrôles en CI. En CD, revérifiez la signature et le digest au moment du déploiement, même si l'image a déjà été scannée : entre le build et le déploiement, le registre a pu changer, le tag être déplacé ou la politique modifiée.

Un scénario d'audit utile : une image est poussée avec un tag `v2`, scannée propre, puis le tag est réécrit vers une image piégée avant le déploiement. Sans digest ni signature, le cluster tire la nouvelle image sans alerte. Avec digest épinglé dans le manifeste, identité de signataire vérifiée à l'admission et registre à tags immuables, la substitution échoue à trois endroits. C'est cette redondance qui fait la robustesse de la chaîne, pas un outil unique.

> **À retenir**
>
> Le module 5 transforme une chaîne de confiance aveugle en chaîne vérifiable : image minimale et non root, dépendances verrouillées, build sans secrets, image identifiée par digest, SBOM et provenance rattachées à ce digest, signature keyless vérifiée par identité et émetteur, registre à tags immuables, et admission qui refuse ce qui n'est pas prouvé. Une signature ne prouve pas l'innocuité ; elle prouve l'origine, à condition de vérifier qui a signé.

## 6. Monitoring, logging et sécurité runtime

### 6.1 Journal d'audit de l'apiserver

Le journal d'audit Kubernetes enregistre les requêtes adressées à l'apiserver : qui (utilisateur, groupes, ServiceAccount), quoi (verbe, ressource, namespace, nom), quand, depuis quelle adresse (`sourceIPs`) et avec quel résultat (`responseStatus`). C'est un registre des visites au guichet, pas une caméra dans les couloirs : il ne voit ni l'intérieur des conteneurs, ni les commandes exécutées directement via le runtime, ni un accès SSH au nœud, ni une lecture directe d'etcd. Pour une vue complète, corrélez-le avec les journaux applicatifs, l'audit Linux (`auditd`), les journaux du runtime et les alertes de détection.

Le pipeline d'audit émet des événements à plusieurs étapes : `RequestReceived`, puis `ResponseStarted` et/ou `ResponseComplete` selon la politique. Chaque événement traverse les règles dans l'ordre ; la **première règle qui correspond** détermine le niveau et les champs enregistrés, puis le traitement s'arrête. L'ordre des règles est donc critique : une règle générale `level: Metadata` placée avant une règle spécifique `level: Request` pour les Secrets ou les Pods l'emportera et empêchera la règle spécifique de s'appliquer. Les niveaux se cumulent en détail : `None` ignore l'événement, `Metadata` enregistre l'identité et les métadonnées sans corps, `Request` ajoute le corps de la requête, `RequestResponse` ajoute le corps de la réponse.

`RequestResponse` est tentant pour l'investigation mais dangereux : sur les Secrets et les `serviceaccounts/token`, il écrirait les valeurs et les jetons en clair dans les journaux. Le journal d'audit est lui-même une source sensible à protéger : même en `Metadata`, les noms de Secrets et les identités qui les lisent y figurent. Pour `pods/exec`, le contenu de la session interactive passe par un flux SPDY ou websocket et peut ne pas être intégralement présent dans l'événement : ne comptez pas sur l'audit seul pour reconstituer une session. Configurez plutôt `Metadata` par défaut, `Request` pour les écritures sensibles hors Secrets, et jamais `RequestResponse` sur les objets porteurs de secrets.

Les événements sont envoyés vers un backend fichier (`--audit-log-path`) et/ou webhook (`--audit-webhook-config-file`). Le fichier doit être protégé contre la modification, tourné (rotation) et dimensionné : `--audit-log-maxage`, `--audit-log-maxbackup`, `--audit-log-maxsize`. Un disque plein peut empêcher l'apiserver de démarrer ou de fonctionner. Le tampon d'événements a une taille limitée : si le backend est lent ou indisponible, des événements peuvent être perdus ou des requêtes retardées selon la configuration (`--audit-webhook-batch-max-wait`, mode). Surveillez les erreurs de backend, la taille des fichiers et l'espace disque. Pour un cluster exposé, exportez les journaux hors du cluster vers un stockage en écriture seule, avec une horloge fiable, sinon un attaquant qui obtient un accès au nœud peut effacer ses traces.

Exemple de flags à connaître sur un manifeste statique d'apiserver :

```yaml
- --audit-policy-file=/etc/kubernetes/audit/policy.yaml
- --audit-log-path=/var/log/kubernetes/audit.log
- --audit-log-maxage=7
- --audit-log-maxsize=100
```

Vérifiez que le volume de la politique et le répertoire des journaux sont montés dans le Pod de l'apiserver ; sinon, le composant ne démarre pas ou écrit à un endroit inattendu. Après activation, testez avec une action connue (`kubectl get secrets`, `kubectl exec`, création d'un RoleBinding) et retrouvez-la dans le journal : identité, verbe, ressource, code de réponse. Un audit activé mais muet est pire qu'une absence d'audit, car il donne une fausse assurance. Enfin, définissez qui peut lire et supprimer les journaux d'audit : ce sont des données sensibles et des preuves potentielles.

[Approfondir : Journal d'audit Kubernetes →](cours-complet.html#61-journal-daudit-kubernetes)

### 6.2 Falco : détecter le comportement réel

Les contrôles statiques réduisent la surface, mais un conteneur légitime peut être compromis et agir avec ses droits. La **sécurité runtime** observe ce qui se passe réellement : processus lancés, appels système, connexions réseau, écritures de fichiers, montages, chargements de modules. **Falco** est l'outil de référence pour cette détection : un agent par nœud (DaemonSet) capture les événements du noyau via **eBPF** (programmes filtrés dans le noyau), un module noyau ou une sonde en espace utilisateur, puis un moteur de règles évalue chaque événement et émet une alerte avec ses champs (conteneur, Pod, namespace, commande, utilisateur).

Le pipeline comporte deux parties : le **driver** et les **règles**. Le driver est la partie la plus sensible au déploiement : `ebpf` ou `modern_ebpf` demande un noyau récent et des permissions adaptées ; `kmod` charge un module noyau ; `nodriver` n'observe rien et ne sert qu'à tester la syntaxe des règles. Vérifiez dans les logs du DaemonSet le driver réellement chargé et les erreurs de sonde : un Falco qui démarre sans driver ne détecte aucun comportement. Les règles combinent une condition sur les champs de l'événement et une sortie formatée, avec une priorité. Exemple simplifié pour un shell lancé dans un conteneur :

```yaml
- rule: Shell dans un conteneur
  condition: spawned_process and container and proc.name in (bash, sh, dash, zsh)
  output: "shell container=%container.name pod=%k8s.pod.name cmd=%proc.cmdline"
  priority: WARNING
```

Les règles par défaut couvrent de nombreux comportements suspects : shell dans un conteneur, écriture dans `/etc` ou `/bin`, connexion sortante inhabituelle, montage, élévation de privilèges, accès au socket Docker, lecture de `/etc/shadow`. Elles produisent aussi du bruit sur des workloads légitimes : un debugger, un agent de télémétrie, un conteneur qui lance un shell au démarrage, un script de sauvegarde qui écrit dans `/etc`. La méthode saine est de déployer en mode observation, mesurer le volume, créer des exceptions ciblées par namespace, image ou processus, puis élever les règles à fort signal en alertes. Une exception trop large (`k8s.ns.name=production`) annule la détection ; préférez une condition sur le binaire ou le chemin exact, avec une date de revue.

Falco **détecte et alerte**, il ne bloque pas par défaut. Pour bloquer, il faut une réponse automatisée (webhook vers un orchestrateur, Tetragon, isolation réseau, politique d'admission) ou un runtime qui refuse l'action. Ne confondez pas détection et prévention : une alerte non traitée n'a aucun effet préventif. Les alertes doivent être routées, dédupliquées et corrélées avec l'audit Kubernetes, les journaux applicatifs et les métriques de flux ; sinon, le bruit les rend inutiles. Testez régulièrement la chaîne de bout en bout : lancer un shell ou `curl` dans un Pod de test doit produire une alerte visible dans le backend, avec le bon Pod et le bon nœud. Un test qui ne déclenche rien signale un driver, une règle ou une sortie cassés.

Falco est lui-même un composant à surveiller. Vérifiez que le DaemonSet tourne sur tous les nœuds, que les règles et la configuration n'ont pas été modifiées ou désactivées, que le driver est chargé et que la sortie n'est pas saturée, tronquée ou supprimée. Un attaquant qui désactive Falco ou bouche son canal de sortie obtient le silence. Protégez la configuration par RBAC et audit, et comparez-la à une baseline connue.

[Approfondir : Détection runtime avec Falco →](cours-complet.html#62-detection-runtime-falco)

### 6.3 Enquêter sans détruire les preuves : analyse comportementale

La détection d'une anomalie n'est pas une conclusion. Un shell dans un conteneur peut être un débogage légitime ; une écriture dans `/tmp` peut venir d'une application normale. L'**analyse comportementale** consiste à établir une **baseline** par type de workload : processus attendus au démarrage, ports en écoute, chemins écrits, destinations sortantes, utilisateurs. Une déviation (shell, `curl`, écriture dans `/usr/bin`, écoute sur un port inconnu, connexion vers une IP rare) devient suspecte. Cette approche détecte des comportements inconnus sans dépendre d'une signature, mais elle a ses limites : une baseline apprise sur un environnement déjà compromis peut intégrer l'attaquant, une nouvelle version de l'application génère des faux positifs, et un attaquant patient peut imiter le comportement normal. Combinez plusieurs signaux et gardez un jugement humain.

Les événements runtime sont **volatils** : un processus terminé, une connexion fermée ou un fichier supprimé disparaît rapidement. Collectez les alertes et les journaux en continu vers un stockage centralisé, synchronisez les horloges (NTP ou chrony) pour corréler entre nœuds et avec l'audit, et horodatez les preuves dès leur collecte. Sans horloge fiable, une chronologie d'incident est difficile à reconstituer et contestable. Les sources de signaux se complètent : audit API (actions, `exec`, création de rôles, accès aux Secrets), Falco ou Tetragon (syscalls, processus, réseau), journaux applicatifs et système, métriques et flux réseau (NetFlow, Cilium Hubble), intégrité de l'hôte (binaires, unités systemd, configuration).

Le réflexe des trois premières minutes structure l'investigation : **qualifier et corréler** (Pod, nœud, identité, heure), **préserver** (journaux, audit, snapshot, événements), **contenir sans détruire** (isoler réseau ou service), puis seulement **remédier**. Un `kubectl exec` crée un processus supplémentaire dans le conteneur, peut écrire dans `/tmp` ou dans les logs, et un attaquant peut détecter la session ou effacer des fichiers. Un `kubectl delete pod` détruit l'état en mémoire et peut laisser l'attaquant persister ailleurs (DaemonSet, CronJob, webhook, ServiceAccount, image). Privilégiez les copies : `kubectl get pod -o yaml`, journaux, audit, snapshot du volume ou du conteneur, capture réseau, inspection du nœud avec `crictl`, `ps`, `ss`, `lsof`. Utilisez `kubectl debug` ou une copie de l'image plutôt que d'exécuter des binaires dans le conteneur suspect.

Quelques commandes de collecte encadrent la démarche :

```bash
kubectl -n prod get pod suspect -o yaml > /tmp/suspect.yaml
kubectl -n prod get events --sort-by=.lastTimestamp | tail
crictl ps -a
tcpdump -ni any 'host 10.244.1.37' -w /tmp/suspect.pcap -c 200
```

La première fige la définition du Pod, la deuxième conserve les événements (éphémères), la troisième identifie les conteneurs et leurs identifiants côté nœud, la quatrième capture les échanges réseau. Pour la **chaîne de custody**, notez qui a collecté quoi, quand, depuis quel nœud, et calculez une empreinte (SHA-256) des fichiers de preuve. Une capture sans hash ni journal n'est pas une preuve fiable. Analysez ensuite hors ligne ou dans un environnement de test isolé, pas sur le cluster de production.

L'isolement sans suppression est un art : appliquer une NetworkPolicy de quarantaine qui coupe tout sauf l'accès de collecte, retirer le Pod d'un Service ou de l'Ingress, cordonner le nœud pour éviter de nouveaux Pods, mais ne pas supprimer tant que les preuves ne sont pas sécurisées. Vérifiez aussi la persistance dans le cluster et hors du cluster : rôles et bindings créés récemment, webhooks ajoutés, ServiceAccounts ou Secrets modifiés, DaemonSets et CronJobs inconnus, images tirées, clés SSH ou unités systemd sur les nœuds. Un Pod compromis reconstruit sans rotation des identités ni correction de la cause sera compromis à nouveau.

[Approfondir : Analyse comportementale et investigation →](cours-complet.html#63-analyse-comportementale-et-investigation)

### 6.4 Réponse à incident et immuabilité

La réponse à incident suit un cycle que l'on peut résumer en six étapes : **préparer** (procédures, contacts, journaux centralisés, horloges synchronisées, sauvegardes, accès de secours) ; **détecter et trier** (alerte, périmètre, gravité, faux positif) ; **confiner** (cordonner ou drainer un nœud, appliquer une NetworkPolicy de quarantaine, révoquer les ServiceAccounts et Secrets compromis, retirer un nœud du load balancer) sans détruire les preuves ; **éradiquer** (reconstruire les nœuds et Pods à partir d'images saines plutôt que nettoyer, corriger la cause, faire tourner les identifiants) ; **récupérer** (redéployer, vérifier l'intégrité, surveiller étroitement) ; **apprendre** (chronologie, postmortem sans blâme, détections ajoutées, contrôles renforcés). Chaque étape laisse une trace et évite de détruire des preuves utiles à la compréhension ou à la conformité.

La révocation est souvent oubliée. Si un jeton de ServiceAccount a fui, supprimer le Pod ne suffit pas : le jeton projeté reste valide jusqu'à expiration, et un jeton durable ou un Secret peut rester utilisable. Supprimez ou faites tourner le Secret, recréez le ServiceAccount ou révoquez ses droits, changez les identifiants de base de données et les clés d'API concernés, retirez les clés SSH et les certificats émis pour l'incident. Vérifiez que l'attaquant n'a pas créé de nouveau ServiceAccount, de ClusterRoleBinding ou de webhook pour se maintenir. Un incident de supply chain peut nécessiter de retirer une image de tous les clusters et de reconstruire depuis un commit sain.

L'**immuabilité** et l'**intégrité** réduisent la persistance et rendent les altérations détectables. Au niveau du conteneur, `readOnlyRootFilesystem: true` empêche l'écriture dans la couche éphémère, mais laisse les volumes inscriptibles : limitez les montages et fixez des `defaultMode` restrictifs pour les Secrets et ConfigMaps. Au niveau du nœud, `chattr +i` protège un binaire critique contre la modification ou la suppression, même par root, mais un root compromis peut le retirer ; les images système immuables (ostree, Bottlerocket, Talos) rendent la modification persistante plus difficile et facilitent la reconstruction. **IMA** (Integrity Measurement Architecture) et dm-verity vérifient l'intégrité des fichiers au chargement, au prix de complexité et de performance. Au niveau Kubernetes, les politiques d'admission et les ValidatingAdmissionPolicies protègent certains objets ; les webhooks eux-mêmes sont sensibles, car un webhook compromis peut modifier toutes les créations ou désactiver un contrôle. Surveillez leur configuration, leurs certificats et leur `failurePolicy`.

Les journaux doivent être centralisés, en écriture seule pour les composants du cluster, avec une rétention suffisante et un horodatage fiable. Vérifiez aussi les composants de surveillance eux-mêmes : un Falco désactivé, un DaemonSet de logs supprimé ou un webhook modifié peuvent aveugler la détection. Comparez périodiquement l'état observé à l'état désiré (GitOps), surveillez les ressources système créées ou modifiées (`kubectl get events`, audit, diff), et testez la restauration des sauvegardes. Une réponse à incident réussie ne se mesure pas au temps de suppression du Pod, mais à la capacité de prouver ce qui s'est passé, de couper la propagation et d'empêcher le retour.

> **À retenir**
>
> Le module 6 complète la prévention par la preuve. L'audit de l'apiserver dit qui a fait quoi via l'API, avec un niveau choisi et des règles ordonnées ; Falco voit le comportement réel mais ne bloque pas par défaut ; l'investigation préserve d'abord les preuves et isole sans supprimer ; la réponse à incident révoque les identités, reconstruit depuis une source saine et corrige la cause. Un cluster sûr est un cluster qui sait aussi raconter et prouver ce qui lui est arrivé.

## Parcours de révision

Ce condensé se travaille en deux à quatre heures, idéalement en quatre séances courtes avec un cluster de laboratoire sous la main. Voici une progression réaliste.

| Séance | Durée | Contenu | Point de contrôle |
|---|---|---|---|
| 1 | 45 min | Chapitres 1 et 2 | Un namespace en deny réseau, un kubelet sans port 10255, un Role minimal testé avec `auth can-i` |
| 2 | 45 min | Chapitre 3 | Un Pod conforme à `restricted` avec `CapEff` vide, rootfs en lecture seule et seccomp actif |
| 3 | 45 min | Chapitres 4 et 5 | Une politique d'admission qui refuse une image non signée, un Secret chiffré au repos |
| 4 | 30 à 60 min | Chapitre 6 | Une action API retrouvée dans l'audit, un shell détecté par Falco, une preuve mise en quarantaine |

Méthode de révision active : pour chaque chapitre, relisez d'abord le bloc « À retenir », puis fermez le document et expliquez à voix haute les trois idées clés et leurs pièges. Ouvrez ensuite le cours complet uniquement pour les sections dont vous avez trébuché. Pour chaque contrôle, préparez un cas autorisé et un cas refusé : c'est le format attendu à l'examen pratique, où il faut agir vite et prouver que le résultat est correct. Terminez chaque séance par une question de diagnostic : « si ce Pod est compromis, que peut-il lire, joindre et exécuter ? ». Vos réponses indiquent les contrôles à renforcer en priorité : RBAC et jetons, réseau, secrets, rootfs et noyau, chaîne logistique, détection.

Le jour de l'examen, gardez une routine : lire la consigne en entier, noter le namespace et le contexte courant, vérifier `kubectl config current-context`, sauvegarder avant de modifier un manifeste statique, tester après chaque changement, et ne jamais supprimer les preuves d'un incident. Les commandes de l'annexe D du cours complet et les corrigés de l'annexe E servent de filet de sécurité ; les liens « Approfondir » de chaque chapitre mènent directement aux sections correspondantes.

## Si vous ne retenez que dix choses

1. Cartographiez les chemins et les identités avant de cocher des ports : la surface utile est le produit de l'accès initial, de la latéralisation et de la persistance.
2. Une NetworkPolicy n'existe que si le CNI l'applique ; partez d'un deny `Ingress` et `Egress`, rouvrez le DNS et les flux nécessaires, et bloquez la métadonnée cloud.
3. `401` est une authentification refusée, `403` une autorisation refusée, un message de validation est une admission refusée : corrigez la bonne couche.
4. RBAC est additif : supprimez ou ajustez tous les chemins qui accordent un droit, et méfiez-vous de `create pods`, `pods/exec`, `serviceaccounts/token`, `impersonate`, `escalate` et `bind`.
5. Désactivez l'automount inutile, donnez un ServiceAccount dédié par charge et des jetons projetés courts ; ne laissez jamais `system:masters` ou `admin.conf` circuler.
6. Un namespace sans label PSA reste en `privileged` ; appliquez `restricted` après une phase `audit` et `warn`, en corrigeant les `securityContext` plutôt que le namespace entier.
7. Un Secret est encodé en base64, pas chiffré : chiffrez etcd avec une clé protégée, restreignez `get secrets`, montez des volumes à permissions réduites et faites tourner les valeurs.
8. Une image minimale non root se construit en multi-étapes et s'identifie par digest ; vérifiez la signature par identité et émetteur, pas avec une expression régulière qui accepte tout le monde.
9. L'audit API voit les actions via l'apiserver, Falco voit les comportements dans les conteneurs : corrélez les deux, synchronisez les horloges et testez vos règles.
10. En incident, préservez d'abord les preuves, isolez sans supprimer, révoquez les identités et reconstruisez depuis une source saine ; un Pod recréé sans rotation ni correction de la cause sera compromis à nouveau.
