# Module 2 : Cluster Hardening

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir**
>
> Le module 2 se résume en trois réflexes. Distinguez AuthN (`401`), AuthZ (`403`) et admission pour corriger au bon endroit. Traitez RBAC comme un système additif : cherchez tous les chemins, y compris `create pods`, `pods/exec`, `serviceaccounts/token`, `impersonate`, `escalate` et `bind`, et testez avec `auth can-i --as`. Enfin, désactivez l'automount inutile, donnez des jetons courts et dédiés, et fermez l'apiserver comme le kubelet (anonyme, `AlwaysAllow`, port 10255).

## 3. La construction mentale

![Carte du chapitre : Module 2 : Cluster Hardening](assets/parcours/02-cluster-hardening.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **2.1 Les trois portes d'une requête API**
- **2.2 RBAC : additif, portée et chemins d'escalade**
- **2.3 ServiceAccounts et jetons : l'identité des Pods**
- **2.4 Durcir l'apiserver et le kubelet**
- **2.5 Mises à niveau et réponse aux vulnérabilités**

## 4. Le mécanisme réel

### 2.1 Les trois portes d'une requête API

Chaque requête adressée au kube-apiserver franchit trois contrôles successifs, et chacun échoue avec un code différent. L'**authentification** (AuthN) répond à « qui parle ? » : certificat client X.509, jeton de ServiceAccount, jeton **OIDC** (OpenID Connect), jeton statique ou webhook. Un échec renvoie `401 Unauthorized` : l'identité n'a pas été acceptée. L'**autorisation** (AuthZ) répond à « cette identité a-t-elle le droit de faire ce verbe sur cette ressource dans ce périmètre ? ». Un échec renvoie `403 Forbidden`, même si l'identité est valide. L'**admission** intervient en dernier : la requête est déjà authentifiée et autorisée, mais un contrôleur peut la rejeter parce qu'elle viole Pod Security, une politique Kyverno ou un webhook de validation.

Cette séparation évite de chercher la panne au mauvais endroit. Un `Forbidden` ne se corrige pas en réémettant un certificat : il faut ajuster un binding ou le rôle. Un Pod refusé par PSA échoue avec un message de validation alors que le compte possède bien `create pods`, et modifier le Role n'y changera rien. Symétriquement, un échec d'admission ne prouve pas que l'identité est puissante ou faible : c'est une couche indépendante.

Côté technique, l'apiserver construit un `user.Info` à partir de la requête : un nom, un UID, des groupes et parfois des champs `extra`. Un utilisateur humain n'est pas un objet Kubernetes ; il vit dans un certificat ou dans un fournisseur d'identité, et ses groupes viennent des claims du certificat (`O=...`) ou du jeton OIDC. Un **ServiceAccount** (SA), lui, est un objet namespacé ; son nom d'utilisateur est toujours `system:serviceaccount:<namespace>:<nom>`, et il appartient notamment aux groupes `system:serviceaccounts` et `system:serviceaccounts:<namespace>`. Relier un ClusterRole à ce dernier groupe donne donc des droits à tous les ServiceAccounts du namespace, ce qui est rarement voulu. Les groupes `system:authenticated`, `system:unauthenticated` et surtout `system:masters` sont également sensibles ; `system:masters` contourne RBAC et ne doit jamais être accordé à une application.

L'autorisation combine des modules configurables par `--authorization-mode`. En pratique, `Node,RBAC` est la base : le module `Node` traite les identités de kubelet (`system:node:...`) et limite chaque kubelet à ses propres Pods, tandis que `RBAC` traite le reste. `AlwaysAllow` est inacceptable en production. L'admission s'exécute ensuite : d'abord les contrôleurs **mutating**, qui peuvent modifier l'objet (injecter un sidecar, appliquer des valeurs par défaut), puis les contrôleurs **validating**, qui acceptent ou refusent. Un webhook mutating peut donc réintroduire un champ que vous croyiez absent, par exemple un jeton monté ou un `securityContext` permissif.

Une requête d'exemple aide à fixer les idées. Une application monte un fichier de configuration dans un volume partagé, un attaquant y dépose un script, puis lance `kubectl exec`. L'`exec` passe par l'API : authentification par jeton du ServiceAccount, autorisation par RBAC sur `pods/exec`, admission par le webhook éventuel. Si le Pod a `automountServiceAccountToken: false` et que le RBAC n'accorde rien, l'attaquant peut rester dans le conteneur mais ne peut pas appeler l'API avec cette identité. Si le SA dispose de `get secrets`, il peut lire les identifiants du namespace ; si le token est projeté avec une audience et une durée courtes, la fenêtre d'exploitation se réduit, sans disparaître pour autant.

L'outil `kubectl auth can-i` interroge les API `SelfSubjectAccessReview` ou `SubjectAccessReview`. Il évalue donc l'autorisation RBAC, pas l'authentification réelle d'un tiers, pas l'admission, et pas ce qu'un webhook fera de la requête. Avec `--as=system:serviceaccount:app:app`, vous simulez un ServiceAccount à condition d'avoir vous-même le droit `impersonate`. `kubectl auth can-i --list` montre les règles effectives pour le contexte courant, ce qui est plus fiable que la lecture rapide de dix bindings, mais ne détecte pas les chemins indirects : créer un Pod qui monte un Secret, créer un RoleBinding vers un rôle plus puissant, ou utiliser `pods/exec` pour entrer dans un Pod qui détient un jeton.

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

### 2.5 Mises à niveau et réponse aux vulnérabilités

Une mise à niveau Kubernetes est une opération distribuée : l'apiserver, etcd, les contrôleurs, le scheduler, le kubelet, kube-proxy et le runtime évoluent ensemble, avec une fenêtre pendant laquelle les versions diffèrent. La règle de **skew de version** encadre cette fenêtre : le kubelet ne doit jamais être plus récent que l'apiserver, et l'écart maximal entre composants est documenté par version. En pratique, on monte d'abord le plan de contrôle, puis les nœuds de travail un par un, puis les composants additionnels (CNI, CoreDNS, Ingress, opérateurs) qui ont leurs propres matrices de compatibilité. Sauter un minor n'est pas supporté par kubeadm : passez de `1.36` à `1.37`, puis à `1.38`, avec une vérification à chaque étape.

Avant toute montée, sauvegardez etcd avec `etcdctl snapshot save` sur un support hors du nœud, notez les versions et les drapeaux actuels, lisez les notes de version et les dépréciations (pluto, kubent, `kubectl api-resources`), et vérifiez que les manifestes statiques ne contiennent pas de flag supprimé. Le drain d'un nœud évince les Pods, sauf les DaemonSets ; assurez-vous que les charges ont une réplication suffisante ou un `PodDisruptionBudget`. `--delete-emptydir-data` supprime les données éphémères : utilisez-le en connaissance de cause. Après la montée, contrôlez `kubectl get nodes`, les Pods système, les certificats, les webhooks, le DNS et les charges critiques. Un retour arrière n'est pas une simple remise à la version précédente : etcd et les API peuvent avoir été migrés. La vraie protection reste la sauvegarde et un test en préproduction.

La gestion des vulnérabilités fait partie du durcissement. Surveillez les avis Kubernetes et CNCF, les CVE des composants (CNI, Ingress, runtime, images), utilisez des versions supportées et supprimez les fonctionnalités dangereuses inutiles. Scannez les images et les configurations, priorisez les vulnérabilités exploitables et les privilèges. En cas de compromission, isolez (cordon, drain, NetworkPolicy de quarantaine), révoquez les identités (jetons, certificats, Secrets), conservez les preuves, puis remédiez et reconstruisez. Un cluster durci n'est pas seulement bien configuré le jour de l'installation : il est maintenu, observé et capable de dire qui a fait quoi.

## 5. L'application

**Objectifs du chapitre**

- réduire les droits et vérifier les accès.

**Mise en pratique guidée**

- **2.6 TP 2 : Durcir les identités et l'API** — réduire les droits et vérifier les accès.
  - Étapes : Préparation · Étape 1 : Vérifier les droits avec `auth can-i` · Étape 2 : Prouver l'accès réel à un Secret, puis le retirer · Étape 3 : Automount des jetons et précédence

## 6. La vérification

1. Pourquoi `create pods` est-il un droit dangereux, même sans accès aux Secrets ?
2. Quelle différence entre `RoleBinding` vers un `ClusterRole` et `ClusterRoleBinding` ?
3. Comment simuler les droits d'un ServiceAccount avec `kubectl` ?
4. Pourquoi le SA `default` ne doit-il pas avoir de rôles ?
5. Quels flags de l'apiserver empêchent l'accès anonyme et l'autorisation trop permissive ?
6. Pourquoi le kubelet en mode `AlwaysAllow` est-il critique ?
7. Que faut-il vérifier avant et après une montée de version Kubernetes ?

<details>
<summary>Réponses</summary>

1. Un Pod peut monter des volumes, utiliser un ServiceAccount, `hostPath`, `hostNetwork`, ou exécuter une image qui appelle l'API avec le jeton monté ; selon les admissions, cela peut mener à l'évasion ou à l'élévation de privilèges. Un droit `create pods` doit être traité comme sensible.
2. Un `RoleBinding` vers un `ClusterRole` accorde les rules du ClusterRole **dans le namespace** du binding. Un `ClusterRoleBinding` accorde les règles au niveau du cluster à tous les namespaces et aux ressources cluster-scoped.
3. `kubectl auth can-i <verbe> <ressource> -n <ns> --as=system:serviceaccount:<ns>:<sa>` ; `--list` pour la liste.
4. Le SA `default` est monté par défaut dans de nombreux Pods ; lui donner des droits élargit la surface à toutes les charges qui ne spécifient pas de SA. Utilisez des SA dédiés et sans droits par défaut.
5. `--anonymous-auth=false` et `--authorization-mode=Node,RBAC` (ou mieux, sans `AlwaysAllow`) ; `--insecure-port` doit être absent/désactivé.
6. Le kubelet peut exécuter des Pods, lire des Secrets montés, exposer des logs ; `AlwaysAllow` permet à quiconque atteint le port 10250 (ou 10255) d'agir sans authentification. Utilisez `Webhook` + TLS, et `readOnlyPort: 0`.
7. Avant : sauvegarde etcd, compatibilité des versions, notes de version, état des composants et charges. Après : versions des composants, Pods système, certificats, santé des nœuds et des charges critiques, et absence de régression d'API.
</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
**Durée** : 5 h · **Objectif** : maîtriser RBAC, les ServiceAccounts, les accès à l'API et le cycle de mise à niveau.
**Prérequis** : module 1, notions d'authentification et d'autorisation, TLS.

## 2.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> **Ce qu'il faut déjà maîtriser** : module 1, API Kubernetes (`kubectl get/describe`, verbes HTTP, ressources et sous-ressources) et notions de TLS. Savoir lire un `Role`, un `RoleBinding` et un manifeste YAML avec `apiVersion`, `kind`, `metadata`, `spec`.
>
> | Terme | Définition précise | Piège / confusion fréquente |
> |---|---|---|
> | **Authentification (AuthN)** | Vérifier l'identité : certificat client, token de ServiceAccount, OIDC, jeton de bootstrap | Une identité valide n'a aucun droit tant qu'aucun RBAC ne l'autorise |
> | **Autorisation (AuthZ)** | Décider si l'identité peut faire un verbe sur une ressource dans un scope | `kubectl auth can-i --as` teste l'identité, mais pas l'admission ni le webhook |
> | **SubjectAccessReview / SelfSubjectAccessReview** | Requêtes API pour tester une autorisation effective | `--as` nécessite vous-même le droit d'emprunter l'identité |
> | **Role / ClusterRole** | Ensemble de règles (`apiGroups`, `resources`, `verbs`) limité à un namespace ou global | `ClusterRole` + `RoleBinding` limite le rôle à un namespace ; `ClusterRoleBinding` l'étend au cluster |
> | **RoleBinding / ClusterRoleBinding** | Association sujets (`User`, `Group`, `ServiceAccount`) → rôle | Un ServiceAccount doit être référencé avec son namespace ; un nom nu prête à confusion |
> | **Agrégation RBAC** | Un ClusterRole peut agréger d'autres rôles via `aggregationRule` | Les droits ajoutés par agrégation sont difficiles à voir sans inspecter les rôles sources |
> | **Escalade de privilèges RBAC** | Toute permission `create`/`update`/`patch` sur `rolebindings`, `roles`, `pods/exec`, `serviceaccounts/token`, etc. peut mener à plus de droits | `escalate`, `bind` et `impersonate` sont des verbes sensibles à traiter comme des droits d'administration |
> | **ServiceAccount** | Identité d'un Pod pour appeler l'API, associée à des tokens projetés | Ce n'est pas un utilisateur humain ; par défaut, un Pod peut souvent monter un token |
> | **Token projeté / TokenRequest** | Jeton à durée limitée, audience et chemin configurable, émis par l'API | Un token monté reste volable si le Pod ou le nœud est compromis |
> | **`automountServiceAccountToken`** | Permet de désactiver le montage automatique du token | Le désactiver sur un Pod qui utilise un client Kubernetes casse l'application |
> | **Kubelet / API d'accès nœud** | Le kubelet expose des ressources et l'exécution de Pods ; il s'authentifie et doit être autorisé | `anonymous-auth` et `authorization-mode` mal réglés ouvrent l'accès aux Pods et aux logs |
> | **Dépréciation / CVE** | Une version ancienne accumule des failles ; les API dépréciées cassent aux mises à niveau | Planifier version N→N+1, tester les dépréciations et vérifier les images |
>
> **Analogie de départ** : l'apiserver est un guichet. L'AuthN vérifie votre pièce d'identité, l'AuthZ consulte la liste des guichets que vous pouvez utiliser, l'admission est le contrôle qualité qui refuse un dossier mal rempli même si vous avez le bon badge. Le ServiceAccount est le badge du robot, pas celui de l'employé.
>
> **Lecture pas à pas d'un RBAC** : 1) qui est le sujet (utilisateur, groupe, ServiceAccount + namespace) ? 2) le binding est-il dans le namespace ou global ? 3) quels verbes, ressources et sous-ressources ? 4) quelles ressources sensibles (secrets, exec, token, escalate) ? 5) tester avec `kubectl auth can-i` depuis l'identité réelle, puis auditer les logs API.

Toute requête vers l'API Kubernetes traverse trois questions distinctes : **authentification** (qui parle ?), **autorisation** (cette identité a-t-elle le droit ?) et **admission** (la requête est-elle valide et conforme aux politiques ?). Un `401` signifie que l'identité n'a pas été acceptée ; un `403` qu'elle est valide mais n'a pas le droit ; un refus d'admission intervient après, alors que l'identité était autorisée. Comprendre cette séparation évite de corriger un problème au mauvais endroit.

**RBAC** est exclusivement additif : il n'existe pas de règle `deny`, seulement l'union des droits accordés par les bindings. Un `RoleBinding` limite les règles à un namespace, même s'il référence un `ClusterRole` ; un `ClusterRoleBinding` accorde les droits dans tout le cluster. Les **ServiceAccounts** sont des identités namespacées, avec des noms comme `system:serviceaccount:<ns>:<nom>` ; les jetons montés dans les Pods doivent être désactivés ou limités quand ils ne servent pas. Les chemins d'escalade sont souvent indirects : `create pods` peut permettre de monter un secret ou un volume, `pods/exec`, `serviceaccounts/token`, `impersonate`, `escalate` et `bind` sont des droits sensibles. `resourceNames` ne restreint pas `list`, `watch` ou `create`.

Enfin, la mise à niveau fait partie du durcissement : versions, CVE, composants retirés, certificats et journaux d'audit. Un cluster sûr n'est pas seulement bien configuré le jour de l'installation, il est maintenu, observé et capable de prouver qui a fait quoi. Le module montre comment auditer les droits effectifs plutôt que les intentions.

## 2.1 Le modèle d'accès à l'API

Toute requête vers le kube-apiserver suit trois étapes :

1. **Authentification** : qui est l'appelant ? Certificat client X.509, jeton de ServiceAccount, OIDC, jeton static, webhook.
2. **Autorisation** : a-t-il le droit ? Les modes courants sont `Node`, `RBAC` et `Webhook` ; `AlwaysAllow` ne doit pas être utilisé.
3. **Admission** : la requête est-elle valide et conforme aux politiques ? Mutating puis validating admission controllers (y compris les webhooks et les ValidatingAdmissionPolicies).

Il faut distinguer ces trois étapes, car chacune répond à une question différente et échoue avec un code différent. L'**authentification** répond à « qui parle ? » : un échec renvoie `401 Unauthorized` et signifie que le certificat, le jeton ou la signature OIDC n'a pas été accepté. L'**autorisation** répond à « cette identité a-t-elle le droit de faire cette action sur cette ressource ? » : un échec renvoie `403 Forbidden`, même si l'identité est valide. L'**admission** intervient ensuite, quand l'utilisateur est déjà authentifié et autorisé : elle peut rejeter une requête pourtant permise par RBAC parce que le Pod ne respecte pas Pod Security, parce qu'une politique Kyverno refuse l'image, ou parce qu'un webhook refuse la création. Cette séparation explique pourquoi un `Forbidden` ne se corrige pas en touchant au certificat, et pourquoi un Pod refusé par PSA échoue avec un message de validation alors que le compte a bien le droit `create pods`.

Concrètement, une requête HTTPS arrive sur le port 6443 avec un en-tête `Authorization` (jalon de ServiceAccount, jeton OIDC) ou un certificat client. L'apiserver construit un `user.Info` (`username`, `uid`, `groups`, éventuellement `extra`) puis appelle la chaîne d'autorisation configurée par `--authorization-mode` : chaque module peut approuver, refuser ou s'abstenir ; un seul refus suffit. Avec `Node,RBAC`, le module `Node` traite les identités des kubelets (préfixe `system:node:`) et `RBAC` traite les autres. Les admission controllers s'exécutent après l'autorisation : les mutating peuvent modifier l'objet (injection de sidecar, valeurs par défaut), puis les validating le contrôlent. Un webhook d'admission mal configuré peut donc bloquer toutes les créations de Pods, même pour `cluster-admin` : c'est un point de défaillance à surveiller au même titre que l'apiserver.

L'identité d'un utilisateur humain est un ensemble `username`, `uid`, `groups`. Un utilisateur n'est **pas** un objet Kubernetes : il vit dans les certificats ou l'IdP, et ses groupes sont portés par le certificat (`O=...`) ou les claims OIDC. RBAC ne connaît que ces chaînes et les sujets des bindings ; il n'y a pas de table d'utilisateurs dans etcd à mettre à jour quand quelqu'un quitte l'organisation. Un ServiceAccount est en revanche un objet dans un namespace, et son jeton est monté dans le Pod (sauf si désactivé). Le nom d'utilisateur d'un ServiceAccount est toujours `system:serviceaccount:<namespace>:<nom>` et ses groupes incluent `system:serviceaccounts` et `system:serviceaccounts:<namespace>` : les bindings peuvent donc cibler un SA précis ou tous les SA d'un namespace, ce qui est rarement souhaitable.

La commande `kubectl auth can-i` est un outil d'auto-évaluation : elle interroge l'API `SelfSubjectAccessReview` (ou `SubjectAccessReview` avec `--as`), donc elle teste l'autorisation RBAC, pas l'authentification réelle d'un tiers, pas l'admission, et pas ce que le kubelet ou un webhook fera de la requête. Avec `--as`, vous devez vous-même avoir le droit `impersonate` sur l'utilisateur ou le groupe simulé ; un administrateur l'a souvent via `cluster-admin`, un compte limité non. Enfin, `kubectl auth can-i --list` montre les règles effectives pour la ressource et le namespace courants, ce qui est plus fiable qu'une lecture rapide des bindings, mais ne détecte pas les accès indirects : créer un Pod qui monte un Secret, créer un RoleBinding vers un rôle plus puissant, ou utiliser `pods/exec` pour entrer dans un Pod qui détient un jeton.

```bash
kubectl config view --minify
kubectl auth whoami
kubectl auth can-i --list
kubectl auth can-i --list --as=system:serviceaccount:app:default -n app
kubectl get clusterroles,roles -A | head
```

## 2.2 RBAC : principes et pièges

RBAC associe des **règles** (`apiGroups`, `resources`, `verbs`, `resourceNames`) à des **rôles** (`Role` limité au namespace, `ClusterRole` global/pour ressources cluster) via des **bindings** (`RoleBinding`, `ClusterRoleBinding`).

RBAC est un système **exclusivement additif** : il n'existe pas de règle `deny` qui retirerait un droit accordé par un autre binding. Si un utilisateur obtient `get secrets` par un ClusterRoleBinding et que vous voulez le lui retirer, il faut trouver et modifier ou supprimer le binding qui l'accorde (ou changer le rôle référencé, ce qui affecte tous ses utilisateurs). Les bindings ne s'additionnent pas en « dernier écrit gagne » : l'union de toutes les règles applicables forme l'ensemble des droits. C'est une source fréquente d'erreur lors d'un audit : on supprime un RoleBinding et on croit avoir révoqué l'accès, alors qu'un ClusterRoleBinding ou une agrégation continue de l'accorder. Cherchez donc toujours les droits par sujet et par ressource, puis remontez tous les bindings qui y contribuent.

La portée d'un binding est déterminée par son **type**, pas par le type du rôle référencé. Un `RoleBinding` placé dans le namespace `app` peut référencer un `ClusterRole` : les règles du ClusterRole sont alors projetées dans `app` uniquement. C'est le mécanisme recommandé pour réutiliser un rôle commun (par exemple `view` ou un rôle applicatif) dans plusieurs namespaces sans dupliquer les règles. À l'inverse, un `ClusterRoleBinding` référence toujours un ClusterRole et accorde les droits dans tout le cluster, y compris sur les ressources namespacées de tous les namespaces. Le sujet `ServiceAccount` d'un RoleBinding doit spécifier son namespace, car un même nom de SA existe dans chaque namespace ; un binding qui omet ce namespace vise le namespace du binding, ce qui peut créer une identité inattendue. Pour les ressources cluster-scoped (`nodes`, `persistentvolumes`, `customresourcedefinitions`, `clusterroles`), seuls les ClusterRoleBindings peuvent accorder des droits : un RoleBinding dans un namespace ne les rend pas accessibles.

La colonne `resourceNames` mérite une attention particulière : elle restreint une règle à des objets nommés, mais elle ne s'applique pas de la même façon à tous les verbes. Elle fonctionne pour `get`, `update`, `patch`, `delete` sur des ressources nommées, mais **ne peut pas restreindre** `list`, `watch` ou `create`, car ces opérations ne portent pas sur un nom précis (pour `list`, le nom est vide ; pour `create`, l'objet n'existe pas encore). Une règle `verbs: ["get","list"]`, `resourceNames: ["mon-secret"]` autorise donc `list` sur tous les Secrets du namespace si le verbe n'est pas retiré. De même, `create pods` n'est pas limité par `resourceNames` : le droit de créer un Pod permet de choisir n'importe quelle image, n'importe quel volume et n'importe quel ServiceAccount du namespace. C'est pour cette raison que `create pods` est souvent équivalent à un accès beaucoup plus large qu'il n'y paraît : un Pod peut monter un Secret, un volume `hostPath` (si le profil de sécurité le permet), ou utiliser un ServiceAccount plus privilégié. Le chemin d'escalade passe aussi par les sous-ressources : `create pods/exec` permet d'exécuter des commandes dans les Pods, `create pods/portforward` d'accéder à leurs ports, `create serviceaccounts/token` de fabriquer un jeton pour un autre SA, `impersonate` d'agir comme un autre utilisateur, `escalate` de modifier un rôle au-delà de ses propres droits, et `bind` de créer un binding vers un rôle qu'on ne possède pas. Un audit RBAC doit donc rechercher ces droits autant que `secrets` et `*`.

### Moindre privilège

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: pod-reader
  namespace: app
rules:
- apiGroups: [""]
  resources: ["pods", "pods/log"]
  verbs: ["get", "list", "watch"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: app-pod-reader
  namespace: app
subjects:
- kind: ServiceAccount
  name: app
  namespace: app
roleRef:
  kind: Role
  name: pod-reader
  apiGroup: rbac.authorization.k8s.io
```

Points d'examen :

- Les noms de ressources sont **plural** (`pods`, `secrets`, `networkpolicies`) et les sous-ressources s'écrivent `pods/log`, `pods/exec`, `deployments/scale`.
- `*` dans `verbs`, `resources` ou `apiGroups` élargit beaucoup trop ; évitez-le.
- `get secrets` permet de lire **tous** les secrets du namespace ; `list secrets` aussi, et permet de découvrir les noms. Un accès à `secrets` doit être très restreint.
- `create pods` peut permettre de monter n'importe quel volume ou ServiceAccount, voire d'obtenir des privilèges : ce n'est pas un droit anodin. De même `create pods/exec`, `create pods/portforward`, `create serviceaccounts/token`, `impersonate`, `escalate`, `bind`.
- `RoleBinding` peut référencer un `ClusterRole` : les règles sont alors limitées au namespace du binding. `ClusterRoleBinding` est global.
- Les sujets peuvent être `User`, `Group` ou `ServiceAccount`. Un compte système `system:serviceaccount:<ns>:<name>` apparaît comme utilisateur pour l'audit.
- Les rôles agrégés (`aggregationRule`) combinent des rules ; vérifiez les contrôleurs qui modifient les rôles.
- Les groupes `system:authenticated`, `system:unauthenticated`, `system:serviceaccounts`, `system:masters` sont sensibles. Ne donnez jamais `system:masters` à une charge ou à un utilisateur applicatif.
- `kubectl auth can-i` sans `--as` teste l'identité courante ; avec `--as` et `--as-group`, il simule un utilisateur. Pour un ServiceAccount, utilisez `--as=system:serviceaccount:<ns>:<sa>`.

### Tester et auditer RBAC

```bash
# Tester des droits précis
kubectl auth can-i get secrets -n app --as=system:serviceaccount:app:app
kubectl auth can-i create pods/exec -n app --as=system:serviceaccount:app:app
# Lister les sujets d'un binding
kubectl get clusterrolebinding cluster-admin -o yaml
# Chercher des rights dangereux dans les ClusterRoleBindings
kubectl get clusterrolebindings -o json | jq -r '.items[] | select(.roleRef.name=="cluster-admin") | .subjects[]? | [.kind,.namespace,.name] | @tsv'
# Voir les règles d'un rôle
kubectl get clusterrole system:node-proxier -o yaml
kubectl explain role.rules
```

Pour un audit rapide, recherchez : `cluster-admin` lié à des utilisateurs ou à des ServiceAccounts applicatifs, `verbs: ["*"]` ou `resources: ["*"]`, accès `secrets`, `pods/exec`, `serviceaccounts/token`, `escalate`, `bind`, `impersonate`, `nodes/proxy`, `nodes` en écriture, `namespaces` en suppression. Réduisez ces droits ou justifiez-les.

> **À l'examen**
> Une tâche type : « le ServiceAccount X peut lire les secrets du namespace Y ; retirez-lui ce droit tout en lui laissant lire les Pods ». Modifiez le Role/RoleBinding, ne supprimez pas le ServiceAccount. Vérifiez avec `kubectl auth can-i --as=system:serviceaccount:...` et lisez les erreurs.

## 2.3 ServiceAccounts

Un ServiceAccount (SA) donne une identité aux Pods. Par défaut, le SA `default` existe dans chaque namespace et le jeton est monté automatiquement dans les Pods qui ne spécifient pas `serviceAccountName`.

Il faut comprendre la différence entre l'objet ServiceAccount et le **jeton** qui prouve cette identité. L'objet est un enregistrement dans un namespace ; le jeton est un JWT signé par l'apiserver, dont les claims indiquent le namespace, le nom du SA, l'audience et la date d'expiration. Dans les versions modernes, kubelet projette un jeton à durée limitée via le volume `serviceAccountToken` (API `TokenRequest`) et le renouvelle périodiquement ; l'ancien jeton stocké dans un Secret `type: kubernetes.io/service-account-token` n'est plus monté par défaut et ne doit pas être recréé pour contourner le mécanisme. Le jeton projeté est lié à une audience (`audience`) et à une durée (`expirationSeconds`), ce qui limite sa fenêtre d'utilisation s'il est volé, mais il reste un bearer token : quiconque lit `/var/run/secrets/kubernetes.io/serviceaccount/token` dans le Pod peut appeler l'API avec l'identité du SA jusqu'à expiration. Un attaquant qui obtient `exec` dans le Pod, qui lit un volume partagé ou qui exploite une application qui logue ses variables d'environnement peut donc récupérer ce jeton. C'est pourquoi le RBAC du SA doit être minimal et pourquoi `automountServiceAccountToken: false` est la bonne valeur par défaut pour une application qui n'a pas besoin de l'API.

La règle de précédence de l'automount est simple mais souvent mal retenue : le champ `automountServiceAccountToken` peut être défini sur le ServiceAccount et sur le Pod. Si le Pod le définit explicitement, sa valeur l'emporte dans les deux sens ; sinon, la valeur du ServiceAccount s'applique ; si aucun des deux n'est défini, le comportement par défaut du contrôleur d'admission monte le jeton. Attention aux contrôleurs qui créent des Pods (Deployment, Job, CronJob, ReplicaSet) : le champ doit être présent dans le `podTemplate`, pas seulement sur le Deployment, et un webhook mutating peut le réintroduire après coup. Vérifiez toujours le Pod effectivement créé (`kubectl get pod -o jsonpath=...`) et non le template. Dans les namespaces où des workloads non fiables tournent, un profil d'admission qui exige `automountServiceAccountToken: false` ou un SA dédié est plus fiable qu'une convention documentée. Enfin, ne partagez jamais un SA entre applications de privilèges différents : le jeton d'une application compromise donnerait immédiatement les droits de l'autre, et la rotation d'un jeton pour l'une casserait l'autre.

```yaml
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
  name: web
  namespace: app
spec:
  serviceAccountName: app
  automountServiceAccountToken: false
  containers:
  - name: web
    image: registry.example/web:1.0.0
```

Bonnes pratiques :

- Créez un ServiceAccount dédié par charge et désactivez l'automount si l'application n'a pas besoin de l'API.
- Ne donnez aucun rôle au SA `default` ; utilisez-le uniquement comme identité sans droits si nécessaire.
- Utilisez des jetons projetés à audience et durée de vie courtes (`serviceAccountToken` volume, `audience`, `expirationSeconds`) ou l'authentification OIDC de charge pour les services externes.
- Ne partagez pas le même SA entre plusieurs applications de privilèges différents ; ne stockez pas de jeton de SA dans un Secret durable ou dans Git.
- `imagePullSecrets` est un Secret d'un autre type ; ne le confondez pas avec le jeton du SA.
- Auditez les SA avec `kubectl get serviceaccounts -A` et les rôles qui les lient.

```bash
kubectl -n app get sa
kubectl -n app get pod web -o jsonpath='{.spec.serviceAccountName} {.spec.automountServiceAccountToken}{"\n"}'
kubectl -n app exec web -- ls -l /var/run/secrets/kubernetes.io/serviceaccount 2>/dev/null
kubectl -n app get rolebindings,clusterrolebindings -o json | jq -r '.items[] | select(.subjects[]? | .kind=="ServiceAccount") | .metadata.name'
```

> **Piège**
> `automountServiceAccountToken: true` au niveau du Pod écrase `false` au niveau du SA. `automountServiceAccountToken: false` au niveau du Pod l'emporte sur le SA. Vérifiez les deux. Le jeton monté peut être utilisé pour appeler l'API si le RBAC ou le réseau le permet.

## 2.4 Restreindre l'accès à l'API

### Flags de l'apiserver

Dans `/etc/kubernetes/manifests/kube-apiserver.yaml` (kubeadm) ou le manifeste de votre distribution :

```text
--authorization-mode=Node,RBAC
--anonymous-auth=false
--tls-cert-file=...
--tls-private-key-file=...
--tls-min-version=VersionTLS12
--client-ca-file=...
--service-account-issuer=...
--service-account-signing-key-file=...
--service-account-key-file=...
--audit-policy-file=...
--audit-log-path=...
--enable-admission-plugins=NodeRestriction,...
```

Selon la version, certains flags changent. Vérifiez la commande réelle et les logs du composant. `--insecure-port` n'a plus lieu d'être dans les versions récentes : assurez-vous qu'aucun port HTTP en clair n'écoute.

Ces flags ne sont pas une liste à recopier : chacun ferme une porte précise. `--anonymous-auth=false` empêche la création d'une identité `system:anonymous` pour les requêtes sans credentials ; sans ce flag, une requête anonyme peut atteindre l'apiserver et, si un binding lui accorde des droits (par exemple `system:public-info-viewer` ou une erreur de configuration), lire des informations ou déclencher une action non journalisée comme authentifiée. `--authorization-mode=Node,RBAC` active le module `Node`, qui limite chaque kubelet à ses propres Pods (et à certains objets nécessaires), puis RBAC pour tout le reste ; `Node` n'est pas un substitut à RBAC, et `Webhook` s'ajoute quand un service d'autorisation externe est utilisé. `--tls-min-version=VersionTLS12` interdit TLS 1.0/1.1, mais vérifiez aussi les suites et les certificats des clients : un client ancien peut échouer après le changement. `--client-ca-file` définit l'autorité qui valide les certificats clients ; il doit contenir la CA de vos utilisateurs et non une liste de certificats feuilles. Enfin, `--service-account-issuer` et les clés associées conditionnent la validation des jetons de ServiceAccount par les composants ; changer l'issuer casse les jetons existants et les projections OIDC.

Le kubelet a sa propre chaîne d'authentification et d'autorisation, indépendante de celle de l'apiserver. Son serveur HTTPS sur 10250 accepte les certificats clients signés par `authentication.x509.clientCAFile`, les jetons de ServiceAccount (validés via `authentication.webhook` ou `tokenFile` selon configuration), et éventuellement l'anonyme si `anonymous.enabled` est vrai. Côté autorisation, `mode: Webhook` délègue à l'apiserver les décisions `SubjectAccessReview` pour les identités qui appellent le kubelet ; `AlwaysAllow` transforme le kubelet en API ouverte à toute identité authentifiée, ce qui est inacceptable. Le port `readOnlyPort: 0` supprime l'ancien port HTTP 10255 qui exposait les Pods, les logs et les métriques sans authentification ; s'il reste non nul, un Pod qui atteint l'IP du nœud peut lire les métadonnées des autres Pods et parfois les journaux. Comme le kubelet écoute sur l'interface du nœud, protégez aussi le port 10250 par un pare-feu ou un groupe de sécurité : une NetworkPolicy ne filtre pas les ports de l'hôte et ne protège pas un Pod en `hostNetwork`.

Enfin, les kubeconfigs sont des portes d'entrée souvent négligées. Un fichier `admin.conf` contient un certificat client avec le groupe `system:masters`, qui contourne RBAC ; le copier sur un poste de développeur, dans une image ou dans un dépôt Git revient à donner les clés du cluster. Utilisez des identités nominatives via OIDC ou des certificats par personne, des contextes séparés pour chaque cluster, et `--kubeconfig` explicite dans les scripts pour éviter de dépendre du contexte courant. Les webhooks d'authentification et d'admission doivent être supervisés : un webhook en panne avec `failurePolicy: Fail` peut empêcher toutes les connexions ou toutes les créations de Pods, tandis qu'un `failurePolicy: Ignore` peut laisser passer une requête non vérifiée si le webhook tombe. Ce compromis disponibilité/sécurité doit être explicite et testé, pas subi.

```bash
sudo grep -n -- '--' /etc/kubernetes/manifests/kube-apiserver.yaml | head -40
sudo ss -lntp | grep -E '6443|8080|10250|2379|2380'
curl -sk https://127.0.0.1:6443/api
curl -sk https://127.0.0.1:6443/api -H "Authorization: Bearer <token>"
```

### Kubelet et contrôle de réseau

Le kubelet expose l'API sur 10250 (HTTPS) et éventuellement 10255 (HTTP read-only obsolète). Assurez :

- `authentication.x509.clientCAFile` configuré et `anonymous.enabled: false` ;
- `authorization.mode: Webhook` (et non `AlwaysAllow`) ;
- `readOnlyPort: 0` ;
- accès réseau limité au plan de contrôle et aux nœuds : filtrage pare-feu, NetworkPolicy ne s'applique pas aux ports de l'hôte.

```yaml
# /var/lib/kubelet/config.yaml (extrait)
authentication:
  anonymous:
    enabled: false
  x509:
    clientCAFile: /etc/kubernetes/pki/ca.crt
authorization:
  mode: Webhook
readOnlyPort: 0
```

Vérifiez aussi que l'apiserver n'est pas exposé à Internet : load balancer ou IP publique uniquement avec pare-feu, listes d'autorisation et authentification forte. Un accès direct au port 6443 depuis l'extérieur est un risque majeur.

### Kubeconfigs et identités humaines

- Ne partagez pas `admin.conf` ; utilisez des utilisateurs nominatifs via OIDC ou des certificats par personne.
- Les groupes dans les certificats (`O=...`) déterminent les droits : ne mettez pas un utilisateur dans `system:masters` par facilité.
- Utilisez `--kubeconfig` explicite ou des contextes séparés ; vérifiez `kubectl config current-context`.
- Les webhooks d'authentification et d'admission doivent être hautement disponibles ; un webhook en panne peut bloquer l'API ou les créations de Pods (selon `failurePolicy`). Sécurisez-les avec TLS et des timeouts adaptés.

## 2.5 Mises à niveau et vulnérabilités

Le CKS attend que vous sachiez planifier et exécuter une mise à niveau sans casser le cluster.

Une mise à niveau Kubernetes est une opération distribuée, pas un simple `apt upgrade`. Chaque nœud exécute plusieurs binaires (kube-apiserver, kube-controller-manager, kube-scheduler, etcd, kubelet, kube-proxy, runtime) et le cluster doit rester cohérent pendant que les versions diffèrent temporairement. La règle de **skew** encadre cette fenêtre : kubelet ne doit jamais être plus récent que kube-apiserver, et l'écart maximal entre composants est documenté par version (par exemple apiserver en `1.37` peut parler à des kubelets en `1.36`/`1.35` selon la politique du moment). En pratique, on monte d'abord le plan de contrôle (apiserver, contrôleurs, scheduler, etcd selon la procédure), puis les nœuds de travail un par un, puis les workloads et les composants additionnels (CNI, CoreDNS, ingress, opérateurs) qui ont leurs propres matrices de compatibilité. Sauter un minor (passer de `1.35` à `1.37`) n'est pas supporté par kubeadm et peut laisser des objets ou des API dans un état intermédiaire non testé.

Avant toute montée, sauvegardez etcd avec `etcdctl snapshot save` sur un support hors du nœud, notez les versions et les flags actuels, lisez les notes de version et les dépréciations (`kubectl api-resources`, `pluto`/`kubent`), et vérifiez que les manifestes statiques ne contiennent pas de flag supprimé. Le drain d'un nœud de travail évince les Pods (sauf DaemonSets) ; il faut donc un `PodDisruptionBudget` ou une réplication suffisante pour que les charges survivent, et `--delete-emptydir-data` doit être utilisé en connaissance de cause car il supprime les données éphémères. Après la montée, contrôlez non seulement `kubectl get nodes`, mais aussi les Pods système, les certificats, les webhooks, le CNI, le DNS, les journaux d'audit et les charges critiques. Un plan de retour arrière n'est jamais une simple remise à la version précédente : etcd et les API peuvent avoir été migrés, et redescendre un minor n'est généralement pas supporté. La vraie protection est de tester la montée sur un cluster de préproduction représentatif et de conserver la sauvegarde etcd.

### Règles de version

- kubelet ne doit pas être plus récent que kube-apiserver ; les composants suivent une fenêtre de version (skew) documentée.
- Mettez à jour **un minor à la fois** : apiserver/contrôleurs d'abord, puis kubelet et kube-proxy sur les nœuds, puis les charges.
- Lisez les notes de version et les changements d'API dépréciées avant la montée ; sauvegardez etcd.
- Après mise à jour, vérifiez les composants, les Pods système, les certificats et les charges critiques.

```bash
# Versions
kubectl version --output=yaml
kubeadm version
kubelet --version
kubectl get nodes -o wide
# Plan de montée kubeadm (à vérifier avant d'exécuter)
sudo kubeadm upgrade plan
sudo kubeadm upgrade apply v1.37.x
# Sur chaque nœud de travail : drain, upgrade kubelet/kube-proxy, uncordon
kubectl drain node1 --ignore-daemonsets --delete-emptydir-data
sudo apt-get update && sudo apt-get install -y kubelet=1.37.x-1.1 kubeadm=1.37.x-1.1 kubectl=1.37.x-1.1
sudo kubeadm upgrade node
sudo systemctl daemon-reload && sudo systemctl restart kubelet
kubectl uncordon node1
```

Les commandes de paquets varient selon la distribution ; ne recopiez pas une version sans vérifier la disponibilité. Sauvegardez etcd avant toute montée (`etcdctl snapshot save`), testez la restauration sur un lab.

### Vulnérabilités et réponse

- Surveillez les avis de sécurité Kubernetes/CNCF et les CVE des composants (CNI, ingress, runtime, images).
- Utilisez des versions supportées, appliquez les correctifs, retirez les fonctionnalités dépréciées.
- Scannez les images et les configurations (`trivy`, `kube-bench`, `kubectl auth can-i`), priorisez les vulnérabilités exploitables et les privilèges.
- Désactivez les fonctionnalités dangereuses inutiles : API dépréciées, `hostPath`, `hostNetwork`, `hostPID`, `privileged`, admission controllers non nécessaires, anonymous auth.
- En cas de compromission : isolez le nœud/Pod (cordon, drain, NetworkPolicy, quarantine), révoquez les identités (jetons, certificats, secrets), conservez les preuves (logs, audit, images, processus), puis remédiez et reconstruisez.

## 2.6 TP 2 : Durcir les identités et l'API

**Objectif** : réduire les droits et vérifier les accès.
**Durée** : 2 h. **Lab** : cluster kind/k3s avec accès admin, `kubectl`, `jq`, `curl`, `openssl`, `docker` (pour les nœuds kind). Réutilisez le cluster du TP 1 ou créez-en un nouveau avec Calico.

### Préparation

Vérifiez le contexte et créez le namespace de travail :

```bash
kubectl config current-context
kubectl get nodes -o wide
kubectl create ns rbac-lab
```

Créez le ServiceAccount `reader` et le Role initial. Le Role sépare les droits sur les Pods et sur leurs logs :

```bash
kubectl -n rbac-lab create sa reader
kubectl apply -f - <<'EOF'
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: pod-reader
  namespace: rbac-lab
rules:
- apiGroups: [""]
  resources: ["pods"]
  verbs: ["get", "list", "watch"]
- apiGroups: [""]
  resources: ["pods/log"]
  verbs: ["get"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: reader-pod-reader
  namespace: rbac-lab
subjects:
- kind: ServiceAccount
  name: reader
  namespace: rbac-lab
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: Role
  name: pod-reader
EOF
kubectl -n rbac-lab get sa,role,rolebinding
```

### Étape 1 : Vérifier les droits avec `auth can-i`

Testez les permissions autorisées, les permissions refusées et l'absence de portée hors namespace :

```bash
AS=system:serviceaccount:rbac-lab:reader
for verb_res in \
  "list pods" \
  "get pods" \
  "get pods/log" \
  "create pods" \
  "delete pods" \
  "get secrets" \
  "list secrets" \
  "get configmaps"; do
  printf '%-18s -> ' "$verb_res"
  kubectl auth can-i $verb_res -n rbac-lab --as="$AS"
done
kubectl auth can-i list pods -n default --as="$AS"
kubectl auth can-i list pods --all-namespaces --as="$AS"
```

Attendu : `yes` pour `list/get pods` et `get pods/log`, `no` pour les autres, et `no` hors de `rbac-lab` (sauf réponse spécifique liée aux droits cluster-scoped). Vérifiez aussi que le SA n'a aucun droit par défaut hors du namespace :

```bash
kubectl auth can-i --list -n rbac-lab --as="$AS"
```

### Étape 2 : Prouver l'accès réel à un Secret, puis le retirer

Créez un Secret et un Pod client qui utilise `serviceAccountName: reader` et son jeton monté :

```bash
kubectl -n rbac-lab create secret generic db --from-literal=password='lab-only-password'
kubectl apply -f - <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: api-client
  namespace: rbac-lab
spec:
  serviceAccountName: reader
  containers:
  - name: curl
    image: curlimages/curl:8.10.1
    command: ["sh", "-c", "sleep 3600"]
EOF
kubectl -n rbac-lab wait --for=condition=Ready pod/api-client --timeout=90s
```

Définissez une commande de test réutilisable qui appelle l'API avec le jeton du Pod :

```bash
API_TEST='TOKEN=$(cat /var/run/secrets/kubernetes.io/serviceaccount/token); \
CA=/var/run/secrets/kubernetes.io/serviceaccount/ca.crt; \
curl -sS --cacert "$CA" -o /tmp/out -w "HTTP %{http_code}\n" \
  -H "Authorization: Bearer $TOKEN" \
  https://kubernetes.default.svc/api/v1/namespaces/rbac-lab/secrets/db; \
head -c 300 /tmp/out; echo'
```

Avant d'ajouter le droit, la lecture doit être refusée :

```bash
kubectl -n rbac-lab exec api-client -- sh -c "$API_TEST"
```

Attendu : `HTTP 403`. Ajoutez un Role et un RoleBinding limités au Secret `db` :

```bash
kubectl -n rbac-lab create role secret-reader --verb=get --resource=secrets --resource-name=db
kubectl -n rbac-lab create rolebinding reader-secret-reader \
  --role=secret-reader --serviceaccount=rbac-lab:reader
kubectl auth can-i get secret/db -n rbac-lab --as="$AS"
kubectl auth can-i list secrets -n rbac-lab --as="$AS"
kubectl -n rbac-lab exec api-client -- sh -c "$API_TEST"
```

Attendu : `yes` pour `get secret/db`, `no` pour `list secrets`, et `HTTP 200` avec le JSON du Secret (`data.password` en base64). Retirez maintenant la liaison et le rôle :

```bash
kubectl -n rbac-lab delete rolebinding reader-secret-reader
kubectl -n rbac-lab delete role secret-reader
kubectl auth can-i get secret/db -n rbac-lab --as="$AS"
kubectl -n rbac-lab exec api-client -- sh -c "$API_TEST"
```

Attendu : `no` et `HTTP 403` immédiatement, sans recréer le jeton : RBAC est évalué à chaque requête. Expliquez pourquoi `list secrets` est plus dangereux que `get` sur un nom précis : lister renvoie tous les Secrets du namespace (donc tous leurs contenus), et `resourceNames` ne restreint pas `list`/`watch` de la même manière.

### Étape 3 : Automount des jetons et précédence

Créez un Pod avec `automountServiceAccountToken: false` :

```bash
cat > /tmp/no-token.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: no-token
  namespace: rbac-lab
spec:
  serviceAccountName: reader
  automountServiceAccountToken: false
  containers:
  - name: app
    image: curlimages/curl:8.10.1
    command: ["sh", "-c", "sleep 3600"]
EOF
kubectl apply -f /tmp/no-token.yaml
kubectl -n rbac-lab wait --for=condition=Ready pod/no-token --timeout=90s
kubectl -n rbac-lab exec no-token -- sh -c \
  'test -f /var/run/secrets/kubernetes.io/serviceaccount/token && echo TOKEN_PRESENT || echo NO_TOKEN'
```

Attendu : `NO_TOKEN`. Désactivez maintenant l'automount au niveau du ServiceAccount, puis créez deux Pods pour démontrer la précédence :

```bash
kubectl -n rbac-lab patch sa reader -p '{"automountServiceAccountToken": false}'
kubectl apply -f - <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: auto-from-sa
  namespace: rbac-lab
spec:
  serviceAccountName: reader
  containers:
  - name: app
    image: curlimages/curl:8.10.1
    command: ["sh", "-c", "sleep 3600"]
---
apiVersion: v1
kind: Pod
metadata:
  name: override-pod
  namespace: rbac-lab
spec:
  serviceAccountName: reader
  automountServiceAccountToken: true
  containers:
  - name: app
    image: curlimages/curl:8.10.1
    command: ["sh", "-c", "sleep 3600"]
EOF
kubectl -n rbac-lab wait --for=condition=Ready pod/auto-from-sa pod/override-pod --timeout=90s
for p in auto-from-sa override-pod; do
  printf '%s: ' "$p"
  kubectl -n rbac-lab exec "$p" -- sh -c \
    'test -f /var/run/secrets/kubernetes.io/serviceaccount/token && echo TOKEN_PRESENT || echo NO_TOKEN'
done
```

Attendu : `NO_TOKEN` pour `auto-from-sa` (le SA désactive), `TOKEN_PRESENT` pour `override-pod` (le Pod active explicitement, sa valeur est prioritaire). Rétablissez le SA à la fin de l'étape :

```bash
kubectl -n rbac-lab patch sa reader --type=json -p='[{"op":"remove","path":"/automountServiceAccountToken"}]'
```

### Étape 4 : Inventorier les `cluster-admin`

Recherchez toutes les liaisons `cluster-admin`, puis isolez celles qui ne concernent pas les composants système :

```bash
kubectl get clusterrolebindings -o json | jq -r '
  .items[] | select(.roleRef.name=="cluster-admin") |
  [.metadata.name,
   ((.subjects // []) | map(.kind + ":" + (.namespace // "-") + ":" + .name) | join(","))]
  | @tsv' | tee /tmp/cluster-admin-bindings.tsv
```

Inspectez les liaisons non système et leurs sujets :

```bash
kubectl get clusterrolebindings -o yaml | grep -B3 -A8 'name: cluster-admin' | head -80
kubectl describe clusterrolebinding <nom-de-liaison>
```

Notez trois sujets non indispensables (utilisateurs, groupes ou ServiceAccounts) et proposez pour chacun un rôle plus étroit. Exemple de Role de déploiement limité à un namespace, à créer uniquement si un tel besoin existe :

```bash
kubectl apply -f - <<'EOF'
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: ci-deployer
  namespace: rbac-lab
rules:
- apiGroups: ["apps"]
  resources: ["deployments"]
  verbs: ["get", "list", "watch", "create", "update", "patch"]
- apiGroups: [""]
  resources: ["pods"]
  verbs: ["get", "list", "watch"]
EOF
```

Ne supprimez pas les liaisons système tant que vous n'avez pas identifié leur rôle (elles peuvent maintenir le cluster opérationnel). Ne modifiez jamais la liaison `cluster-admin` du compte avec lequel vous travaillez sans avoir un compte de secours.

### Étape 5 : Flags de l'apiserver, kubelet et accès anonyme

Inspectez les flags de l'apiserver (cluster kind ; sur kubeadm, remplacez `docker exec` par `sudo` sur le nœud) :

```bash
NODE_CP=cks-control-plane
docker exec "$NODE_CP" grep -nE 'anonymous-auth|authorization-mode|profiling|secure-port' \
  /etc/kubernetes/manifests/kube-apiserver.yaml
kubectl -n kube-system get pod -l component=kube-apiserver -o wide
```

Inspectez la configuration du kubelet sur un nœud :

```bash
NODE=cks-worker
NODE_IP=$(kubectl get node "$NODE" -o jsonpath='{.status.addresses[?(@.type=="InternalIP")].address}')
echo "NODE_IP=$NODE_IP"
docker exec "$NODE" sh -c "grep -nE 'readOnlyPort|anonymous|authorization|mode:' /var/lib/kubelet/config.yaml; \
  grep -nE 'read-only-port|anonymous-auth|authorization-mode' /var/lib/kubelet/kubeadm-flags.env 2>/dev/null || true"
kubectl -n kube-system get cm kubelet-config -o yaml | grep -nE 'readOnlyPort|anonymous|mode:' | head -30
```

Testez l'accès non authentifié à l'API et les ports du kubelet :

```bash
API_SERVER=$(kubectl config view --minify -o jsonpath='{.clusters[0].cluster.server}')
echo "API_SERVER=$API_SERVER"
curl -sk -o /dev/null -w 'API sans jeton: HTTP %{http_code}\n' "$API_SERVER/api"
curl -sk -o /dev/null -w 'API /version sans jeton: HTTP %{http_code}\n' "$API_SERVER/version"
curl -sS --max-time 3 -o /tmp/k10255.out -w '10255: HTTP %{http_code}\n' "http://$NODE_IP:10255/pods" \
  || echo "10255 fermé (attendu)"
curl -sk --max-time 3 -o /tmp/k10250.out -w '10250: HTTP %{http_code}\n' "https://$NODE_IP:10250/pods" \
  || echo "10250 injoignable"
head -c 200 /tmp/k10250.out; echo
```

Attendu : `401`/`403` sur `/api` sans jeton, port `10255` fermé ou refusé, port `10250` en `401`/`403` sans jeton. Selon la version et la configuration, `/version` peut rester public : vérifiez surtout qu'aucune ressource n'est lisible anonymement (`kubectl auth can-i list pods --as=system:anonymous -n default` → `no`). Un `200` sur `/api` ou sur `10255` est une anomalie.

Si une anomalie est confirmée, corrigez-la avec sauvegarde. Pour l'apiserver, éditez le manifeste statique après copie :

```bash
docker exec "$NODE_CP" cp /etc/kubernetes/manifests/kube-apiserver.yaml /root/kube-apiserver.yaml.bak
# Vérifiez la présence de --anonymous-auth=false et d'un mode d'autorisation incluant RBAC/Node
docker exec "$NODE_CP" grep -nE 'anonymous-auth|authorization-mode' /etc/kubernetes/manifests/kube-apiserver.yaml
# Si nécessaire, éditez le manifeste (vi/nano dans le conteneur, ou docker cp vers l'hôte puis retour)
```

Pour le kubelet, copiez la configuration sur l'hôte, éditez-la, renvoyez-la et redémarrez :

```bash
docker cp "$NODE":/var/lib/kubelet/config.yaml /tmp/kubelet-config.yaml
# Éditez /tmp/kubelet-config.yaml : readOnlyPort: 0, authentication.anonymous.enabled: false, authorization.mode: Webhook
docker cp /tmp/kubelet-config.yaml "$NODE":/var/lib/kubelet/config.yaml
docker exec "$NODE" systemctl restart kubelet
docker exec "$NODE" systemctl is-active kubelet
kubectl wait --for=condition=Ready node/"$NODE" --timeout=120s
kubectl get nodes
```

Extrait attendu dans la configuration kubelet :

```yaml
readOnlyPort: 0
authentication:
  anonymous:
    enabled: false
  webhook:
    enabled: true
authorization:
  mode: Webhook
```

Après redémarrage, refaites les tests `curl` ci-dessus. Si l'apiserver ne revient pas, restaurez le manifeste depuis `/root/kube-apiserver.yaml.bak` ; si le nœud ne revient pas `Ready`, inspectez `docker exec "$NODE" journalctl -u kubelet --no-pager | tail -80`.

### Étape 6 : Simulation de montée de version et sauvegarde etcd

Sauvegardez etcd avant toute manipulation. Localisez le Pod etcd, puis exécutez le snapshot dans le conteneur etcd :

```bash
ETCD_POD=$(kubectl -n kube-system get pods -l component=etcd -o jsonpath='{.items[0].metadata.name}')
echo "$ETCD_POD"
kubectl -n kube-system exec "$ETCD_POD" -- sh -c 'export ETCDCTL_API=3; \
  etcdctl --endpoints=https://127.0.0.1:2379 \
    --cacert=/etc/kubernetes/pki/etcd/ca.crt \
    --cert=/etc/kubernetes/pki/etcd/server.crt \
    --key=/etc/kubernetes/pki/etcd/server.key \
    snapshot save /var/lib/etcd/cks-snapshot.db && \
  etcdctl --endpoints=https://127.0.0.1:2379 \
    --cacert=/etc/kubernetes/pki/etcd/ca.crt \
    --cert=/etc/kubernetes/pki/etcd/server.crt \
    --key=/etc/kubernetes/pki/etcd/server.key \
    snapshot status /var/lib/etcd/cks-snapshot.db --write-out=table'
kubectl -n kube-system exec "$ETCD_POD" -- ls -lh /var/lib/etcd/cks-snapshot.db
docker exec "$NODE_CP" df -h /var/lib/etcd
```

Attendu : snapshot sauvegardé et statut `db size`, `keys`, `revision` affiché. Copiez-le hors du nœud pour un vrai laboratoire : `docker cp "$NODE_CP":/var/lib/etcd/cks-snapshot.db /tmp/cks-snapshot.db` (ou `kubectl cp` si le chemin est accessible).

Lisez le plan de montée de version (ne l'appliquez pas sur kind) :

```bash
docker exec "$NODE_CP" kubeadm upgrade plan 2>&1 | tee /tmp/upgrade-plan.txt | head -80
```

Simulez l'évacuation d'un nœud worker (vérifiez d'abord qu'il ne porte pas de charge critique) :

```bash
kubectl get pods -A -o wide --field-selector spec.nodeName="$NODE"
kubectl drain "$NODE" --ignore-daemonsets --delete-emptydir-data --force
kubectl get nodes
kubectl get pods -A -o wide --field-selector spec.nodeName="$NODE"
kubectl uncordon "$NODE"
kubectl get nodes
```

Sur un cluster kubeadm réel, l'ordre est : sauvegarde etcd et manifestes, `kubeadm upgrade plan`, mise à jour du plan de contrôle (`kubeadm upgrade apply v1.37.x`), mise à jour des paquets `kubelet`/`kubectl` et redémarrage du kubelet sur le plan de contrôle, puis pour chaque worker : `drain`, `kubeadm upgrade node`, mise à jour des paquets kubelet, redémarrage du kubelet, `uncordon`. Vérifiez les versions avec `kubectl version --short` (ou `kubectl version`) et `kubeadm version` à chaque étape. N'exécutez pas ces commandes de mise à niveau sur kind ou sur un cluster managé.

### Nettoyage

```bash
kubectl delete ns rbac-lab --ignore-not-found
kubectl delete job kube-bench -n default --ignore-not-found
```

### Critères de réussite

- [ ] Les droits sont testés avec `kubectl auth can-i --as=...`.
- [ ] Un Secret n'est plus lisible après retrait du droit.
- [ ] Le jeton de SA est absent quand l'automount est désactivé et la précédence est expliquée.
- [ ] Les flags dangereux de l'API/kubelet sont identifiés et testés.
- [ ] Vous savez ordonner une montée de version et sauvegarder etcd.

## 2.7 Quiz

1. Pourquoi `create pods` est-il un droit dangereux, même sans accès aux Secrets ?
2. Quelle différence entre `RoleBinding` vers un `ClusterRole` et `ClusterRoleBinding` ?
3. Comment simuler les droits d'un ServiceAccount avec `kubectl` ?
4. Pourquoi le SA `default` ne doit-il pas avoir de rôles ?
5. Quels flags de l'apiserver empêchent l'accès anonyme et l'autorisation trop permissive ?
6. Pourquoi le kubelet en mode `AlwaysAllow` est-il critique ?
7. Que faut-il vérifier avant et après une montée de version Kubernetes ?

<details>
<summary>Réponses</summary>

1. Un Pod peut monter des volumes, utiliser un ServiceAccount, `hostPath`, `hostNetwork`, ou exécuter une image qui appelle l'API avec le jeton monté ; selon les admissions, cela peut mener à l'évasion ou à l'élévation de privilèges. Un droit `create pods` doit être traité comme sensible.
2. Un `RoleBinding` vers un `ClusterRole` accorde les rules du ClusterRole **dans le namespace** du binding. Un `ClusterRoleBinding` accorde les règles au niveau du cluster à tous les namespaces et aux ressources cluster-scoped.
3. `kubectl auth can-i <verbe> <ressource> -n <ns> --as=system:serviceaccount:<ns>:<sa>` ; `--list` pour la liste.
4. Le SA `default` est monté par défaut dans de nombreux Pods ; lui donner des droits élargit la surface à toutes les charges qui ne spécifient pas de SA. Utilisez des SA dédiés et sans droits par défaut.
5. `--anonymous-auth=false` et `--authorization-mode=Node,RBAC` (ou mieux, sans `AlwaysAllow`) ; `--insecure-port` doit être absent/désactivé.
6. Le kubelet peut exécuter des Pods, lire des Secrets montés, exposer des logs ; `AlwaysAllow` permet à quiconque atteint le port 10250 (ou 10255) d'agir sans authentification. Utilisez `Webhook` + TLS, et `readOnlyPort: 0`.
7. Avant : sauvegarde etcd, compatibilité des versions, notes de version, état des composants et charges. Après : versions des composants, Pods système, certificats, santé des nœuds et des charges critiques, et absence de régression d'API.
</details>
<!-- DETAIL:FIN -->
