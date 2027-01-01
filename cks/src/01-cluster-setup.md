# Module 1 : Cluster Setup

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir**
>
> Le socle du module 1 tient en quatre contrôles testés : une carte des chemins et des identités, un deny réseau par défaut avec DNS et métadonnées bloquées, un kubelet et un apiserver sans porte anonyme, des Pods sous PSS `restricted` avec des Secrets chiffrés au repos. Chaque contrôle doit être prouvé par un cas autorisé et un cas refusé ; un objet créé dans l'API n'est pas un contrôle actif.

## 3. La construction mentale

![Carte du chapitre : Module 1 : Cluster Setup](assets/parcours/01-cluster-setup.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **1.1 Cartographier la surface et raisonner par zones**
- **1.2 NetworkPolicy : deny par défaut, sémantique et limites**
- **1.3 CIS Benchmark, kube-bench et exposition TLS**
- **1.4 PSS, secrets et chiffrement Pod-à-Pod**

## 4. Le mécanisme réel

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

### 1.4 PSS, secrets et chiffrement Pod-à-Pod

Les **Pod Security Standards** (PSS) décrivent trois profils : `privileged` (aucune contrainte), `baseline` (interdit les privilèges dangereux) et `restricted` (exige non-root, seccomp, capabilities minimales). Ils sont appliqués par **Pod Security Admission** (PSA), un contrôleur intégré activé par des labels de namespace. Chaque mode a un rôle : `enforce` refuse, `audit` journalise, `warn` renvoie un avertissement. Un namespace sans aucun label reste implicitement en `privileged` : c'est l'erreur de configuration la plus fréquente.

La méthode saine consiste à étiqueter d'abord en `audit` et `warn`, à déployer les charges, à lire les événements et les messages, à corriger les `securityContext`, puis seulement à passer en `enforce`. Le message PSA indique le champ fautif et le conteneur concerné, par exemple `allowPrivilegeEscalation != false`. Corrigez le champ au niveau du Pod ou du conteneur plutôt que de dégrader tout le namespace. Si un DaemonSet système a légitimement besoin de privilèges, isolez-le dans un namespace dédié avec un profil adapté et documentez l'exception. Un label `enforce` modifié ne réécrit pas les Pods existants : il faut les recréer pour qu'ils soient réévalués. Épinglez aussi la version du profil (`enforce-version: v1.37` par exemple) plutôt que `latest`, sinon une mise à jour du cluster peut changer le comportement sans revue.

Les **Secrets** Kubernetes sont encodés en base64, ce qui est un encodage réversible et non un chiffrement. Sans configuration dédiée, un Secret est stocké lisible dans etcd, et quiconque obtient un snapshot ou un accès `get secrets` lit la valeur. La protection se joue sur plusieurs plans : chiffrement d'etcd au repos via `EncryptionConfiguration` (AES-CBC, AES-GCM ou fournisseur **KMS**, Key Management Service), protection et rotation de la clé de chiffrement, RBAC restrictif, réduction du nombre de Secrets, montage en volumes plutôt qu'en variables d'environnement, et `immutable: true` quand la valeur ne doit plus changer. Un Secret monté en volume est lisible par les processus du conteneur mais n'est pas exposé dans l'environnement ; un `defaultMode: 0440` limite les permissions.

Pour le **chiffrement Pod-à-Pod**, distinguez deux familles. Le chiffrement de nœud (Cilium WireGuard/IPsec, Calico WireGuard/IPsec, Antrea IPsec) crée un tunnel entre nœuds : il protège les paquets sur le réseau physique, mais pas le trafic entre deux Pods du même nœud, et il ne fournit aucune identité applicative. Le **mTLS** d'un maillage (Istio, Linkerd, Cilium) chiffre et authentifie de bout en bout entre charges, avec une identité de type SPIFFE, et permet des politiques d'autorisation L7. Le premier protège le transport, le second permet de dire « seul le service `front` peut appeler `api` en `GET /orders` ».

Trois précautions de vérification. Pour Cilium, lisez l'état réel de l'agent et de `cilium-config` (`encrypt`, `wireguard`, `ipsec`) puis capturez sur l'interface physique : vous devez voir des paquets chiffrés, pas le contenu applicatif. Pour Istio, `PeerAuthentication` en mode `STRICT` impose mTLS aux récepteurs, mais casse les clients hors maillage, les sondes et certains Ingress ; passez par `PERMISSIVE` pendant la migration, documentez chaque port exclu, puis durcissez. Enfin, une signature ou un digest vérifié avant déploiement complète le socle : une image doit être identifiée par son digest `sha256:...` et provenir d'une source vérifiée, pas d'un tag mutable.

## 5. L'application

**Objectifs du chapitre**

- appliquer les contrôles de base et prouver leur effet.

**Mise en pratique guidée**

- **1.8 TP 1 : Socle sécurisé** — appliquer les contrôles de base et prouver leur effet.
  - Étapes : Préparation du cluster · Étape 1 : Namespaces, charges et flux initiaux · Étape 2 : Default-deny, DNS et autorisation ciblée · Étape 3 : Bloquer les métadonnées cloud

## 6. La vérification

1. Pourquoi une NetworkPolicy avec `policyTypes: [Ingress]` et sans section `ingress` bloque-t-elle tout le trafic entrant ?
2. Que se passe-t-il si le trafic sortant d'un Pod est autorisé vers `10.0.0.0/8` mais que le DNS pointe vers `10.96.0.10` et que la politique n'autorise pas le port 53 ?
3. Pourquoi le `readOnlyPort` du kubelet doit-il être désactivé ? Quelle commande permet de détecter qu'il est encore ouvert ?
4. Un Secret Kubernetes est-il chiffré par défaut ? Que faut-il configurer pour qu'il le soit au repos ?
5. Quelle différence entre `pod-security.kubernetes.io/enforce` et `audit` ?
6. Pourquoi `hostNetwork: true` réduit-il l'efficacité des NetworkPolicy ?
7. Comment vérifier qu'un trafic entre deux Pods est bien chiffré par WireGuard au niveau des nœuds ?

<details>
<summary>Réponses</summary>

1. La politique sélectionne les Pods pour l'Ingress ; l'absence de règle `ingress` signifie qu'aucun pair n'est autorisé, donc tout est refusé. Les autres politiques peuvent ajouter des autorisations.
2. Si le port 53 n'est pas autorisé, les requêtes DNS échouent : le Pod ne résout plus les noms, même si l'IP du Service est dans la plage autorisée. Le DNS utilise UDP/TCP 53 et les search paths génèrent des requêtes.
3. Le port read-only 10255 expose des informations sur les Pods et l'état du nœud sans authentification. On le détecte avec `curl -k http://<node>:10255/pods` ; une réponse impose `readOnlyPort: 0` et le redémarrage de kubelet.
4. Non : le Secret est encodé en base64 dans etcd. Il faut activer un `EncryptionConfiguration` côté apiserver, avec un provider local (`aescbc`, `aesgcm`) ou KMS.
5. `enforce` refuse la création des Pods non conformes ; `audit` les autorise mais journalise l'événement et le champ en cause. `warn` ajoute un avertissement côté client.
6. Le Pod utilise directement la pile réseau de l'hôte et son IP est celle du nœud ; les politiques qui ciblent les Pods et les interfaces CNI ne contrôlent pas ce trafic. Il faut restreindre les ports de l'hôte et éviter `hostNetwork` sauf nécessité.
7. Vérifier `wg show` (handshakes, pairs) et capturer sur l'interface physique : les paquets doivent être WireGuard/UDP et non applicatifs lisibles. Comparer avec une capture sans chiffrement et vérifier la MTU.
</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
**Durée** : 6 h · **Objectif** : poser un socle sécurisé : politiques réseau, référentiel CIS, exposition TLS, protection des métadonnées, vérification des binaires, Pod Security, secrets, isolation et chiffrement Pod-à-Pod.
**Prérequis** : CKA, Linux, réseau Kubernetes, TLS/PKI.

## 1.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> **Ce qu'il faut déjà maîtriser** : anatomie d'un cluster (apiserver, etcd, scheduler, controller-manager, kubelet, kube-proxy/CNI), Pods, Namespaces, Services, Ingress, `kubectl` et notions de TLS. Avoir déjà lu l'avant-propos CKS pour situer les domaines de l'examen.
>
> | Terme | Définition précise | Piège / confusion fréquente |
> |---|---|---|
> | **Surface d'attaque du cluster** | Ensemble des points d'entrée et des composants capables d'agir : API, kubelet, nœuds, CNI, admission, workloads, registres, secrets | Une base durcie mais un kubelet exposé ou un Pod privilégié annule l'effort |
> | **Control plane / data plane** | Control plane : API, etcd, scheduler, contrôleurs ; data plane : nœuds, Pods, CNI, stockage | Compromettre un nœud donne souvent accès à ses secrets et aux identités des Pods |
> | **CIS Kubernetes Benchmark** | Référentiel de contrôles de configuration pour composants et nœuds | Un score kube-bench élevé ne prouve pas la segmentation réseau ni la supply chain |
> | **kube-bench** | Outil qui compare la configuration (fichiers, drapeaux, permissions) au benchmark CIS | Le résultat dépend de la version du benchmark et de l'environnement managé |
> | **NetworkPolicy** | Filtrage L3/L4 déclaratif entre Pods et vers l'extérieur | Sans CNI compatible ou sans politique par défaut, l'objet peut être accepté sans effet |
> | **Ingress / Gateway API** | Exposition L7 et terminaison TLS | Un Ingress sans `tls` ni `BackendTLSPolicy` peut exposer du HTTP en clair côté client ou backend |
> | **Pod Security Standards (PSS)** | Profils `Privileged`, `Baseline`, `Restricted` appliqués via l'admission | PSS ne couvre ni les images, ni le réseau, ni les secrets montés par des CSI |
> | **Admission controller** | Webhook ou contrôle intégré qui accepte, rejette ou modifie une ressource au moment de l'écriture | Un webhook en échec peut bloquer les déploiements ; l'ordre des webhooks compte |
> | **Chiffrement des secrets au repos** | Chiffrement des objets Secret dans etcd via `EncryptionConfiguration` | La clé doit être protégée elle-même (KMS) et les écritures anciennes migrées |
> | **RBAC / ServiceAccount** | Autorisation sur l'API pour des humains et des identités de Pods | Un ServiceAccount avec le secret de son token monté par défaut est une cible |
> | **Image / digest / signature** | Une image est identifiée par un digest ; une signature atteste de son origine | `latest` est mutable ; vérifier avant admission, pas seulement en CI |
> | **Isolation Pod-à-Pod** | Segmentation réseau, mTLS, politiques d'autorisation | Le chiffrement de nœud ne donne pas d'identité applicative ; mTLS sans AuthZ reste insuffisant |
> | **etcd** | Base clé-valeur du cluster, exposant des secrets et l'état complet | Un accès direct à etcd contourne l'apiserver, le RBAC et l'audit |
>
> **Analogie de départ** : le cluster est un bâtiment. Le control plane est le poste de garde (apiserver, badges RBAC, caméras d'audit) ; etcd est le coffre des registres ; les nœuds sont les bureaux ; le CNI est la plomberie entre bureaux ; PSS et admission sont les règles d'ameublement ; la supply chain est le contrôle des colis livrés.
>
> **Lecture pas à pas** : pour chaque composant, demandez *qui peut l'atteindre*, *quelle identité l'authentifie*, *quelle règle l'autorise* et *quelle trace il laisse*. Les sections 1.1 à 1.7 reprennent cette grille et le TP 1 la met en pratique.

Durcir un cluster commence par une **carte de la surface d'attaque** : qui peut parler à quoi, avec quelle identité, par quel chemin, et quelles données ou actions sont accessibles si un composant est compromis. Le plan de contrôle décide, les nœuds exécutent et détiennent souvent des identifiants cloud, les charges exécutent du code applicatif et la chaîne logistique alimente tout le reste. Une compromission combine généralement un accès initial, un mouvement latéral et une persistance : la surface est le produit de ces chemins, pas la simple somme des ports ouverts.

Les **NetworkPolicy** sont une intention L3/L4 appliquée par le CNI : dès qu'une politique sélectionne un Pod dans une direction, le reste est refusé dans cette direction, et plusieurs politiques s'unionnent. Elles ne remplacent ni l'authentification, ni le chiffrement, ni l'autorisation applicative. Les **Pod Security Standards** (Privileged, Baseline, Restricted) imposent un profil de sécurité aux Pods via l'admission ; les secrets doivent être chiffrés au repos, limités en accès et protégés contre les montages excessifs ; le service de métadonnées cloud doit être restreint pour éviter qu'un Pod récupère les identifiants du nœud.

Les **binaires et images** doivent venir de sources vérifiées et être épinglés par digest plutôt que par tag. La vérification d'intégrité, les signatures et l'admission empêchent qu'un artefact modifié soit exécuté. Enfin, le chiffrement Pod-à-Pod (IPsec, WireGuard, mTLS) protège le transport mais ne dit rien de l'identité ni des droits : sécurité réseau, identité et autorisation sont des couches complémentaires. Le module entraîne à raisonner par **défense en profondeur** et à tester chaque contrôle par un cas autorisé et un cas refusé.

## 1.1 Cartographier la surface d'attaque

Durcir un cluster ne consiste pas à cocher une liste de flags : il faut d'abord comprendre **qui peut parler à quoi, avec quelle identité, et par quel chemin**. Un composant qui n'est pas joignable n'a pas besoin d'être parfaitement configuré ; à l'inverse, un port ouvert avec une authentification faible devient une porte d'entrée même si tout le reste du cluster est verrouillé. La cartographie sert donc à prioriser : on protège d'abord ce qui est exposé au réseau ou qui détient une identité puissante, puis on réduit la surface du reste.

Pensez en **zones de confiance** plutôt qu'en liste de composants. Le plan de contrôle est la zone qui décide ; les nœuds sont la zone qui exécute et qui détient souvent des credentials cloud ; les charges sont la zone la moins fiable, car elles exécutent du code applicatif et peuvent être compromises ; la chaîne logistique est la zone qui alimente toutes les autres. Une compromission se propage rarement par un seul saut : elle combine un accès initial (une image piégée, un Pod exposé), un mouvement latéral (réseau plat, jeton de ServiceAccount trop large) et une persistance (webhook, DaemonSet, Secret modifié). La surface d'attaque est donc le produit de ces chemins, pas seulement la somme des ports ouverts.

La table ci-dessous donne une lecture initiale. Pour chaque ligne, demandez-vous : « si cet élément est compromis, quelles données puis-je lire, quelles actions puis-je faire, et comment puis-je rebondir vers un autre nœud ou vers le cloud ? ». C'est cette question qui guide le choix des contrôles et l'ordre du TP.

| Surface | Composants | Risque principal |
|---|---|---|
| **Plan de contrôle** | kube-apiserver (6443), etcd (2379/2380), kubelet (10250), scheduler/controller-manager | Accès non authentifié, certificats faibles, API trop permissive |
| **Nœuds** | SSH, kubelet, runtime, ports hostNetwork, métadonnées cloud | Rebond depuis un Pod, fuite de credentials cloud |
| **Charges** | Pods, Services, Ingress/Gateway, volumes | Conteneur privilégié, évasion, latéralisation |
| **Identités** | utilisateurs, groupes, ServiceAccounts, webhooks | RBAC trop large, jetons volés |
| **Chaîne logistique** | images, registres, CI, artefacts | Image piégée, tag mutable, dépendance compromise |
| **Données** | secrets, ConfigMaps, volumes, etcd | Secrets en clair, accès RBAC excessif, sauvegardes non chiffrées |

Trois commandes de départ :

```bash
kubectl get nodes -o wide
kubectl get pods,svc -A -o wide
kubectl get clusterrolebindings,rolebindings -A
kubectl api-resources | grep -Ei 'networkpolicy|podsecurity|gateway|admission'
```

Ces commandes ne sont pas une checklist à copier : elles répondent à trois questions concrètes. `get pods,svc -A -o wide` révèle les Services `NodePort`, `LoadBalancer` et `externalIPs`, les Pods `hostNetwork` et les images réellement déployées. `get clusterrolebindings,rolebindings -A` permet de repérer les identités qui ont reçu des droits de cluster au lieu d'un rôle limité à un namespace. `api-resources` indique quelles API de sécurité sont installées : une NetworkPolicy n'a aucun effet si le CNI ne l'implémente pas, et une `ClusterPolicy` Kyverno n'existe pas si le contrôleur n'est pas déployé. Une ressource acceptée par l'apiserver n'est donc pas une preuve que le contrôle est actif.

## 1.2 NetworkPolicy : restreindre l'accès au niveau cluster

Les NetworkPolicy opèrent en L3/L4 sur des Pods sélectionnés. Dès qu'une politique sélectionne un Pod pour une direction, tout le reste est refusé dans cette direction. Une politique sans règle `ingress` ou `egress` est donc un **deny** pour cette direction.

Pour comprendre ce comportement, il faut savoir **où** la politique est appliquée. La NetworkPolicy n'est qu'un objet d'API : ce n'est ni le kubelet ni kube-proxy qui filtrent les paquets. L'apiserver stocke l'objet, puis le contrôleur du CNI (Felix pour Calico, l'agent Cilium, Antrea, etc.) le traduit en règles dans le datapath du nœud : eBPF, iptables/nftables, ou les deux selon le mode. Au passage d'un paquet, la règle est évaluée à l'entrée ou à la sortie du Pod, selon que le trafic est en ingress ou en egress. C'est pour cela qu'un CNI qui ignore les NetworkPolicy peut afficher `kubectl get networkpolicy` avec succès alors qu'aucun paquet n'est filtré : l'objet existe, le contrôle n'existe pas. Vérifiez toujours le comportement par un test, et regardez les logs du DaemonSet CNI si le résultat contredit la politique.

Le modèle est **additif et par défaut ouvert tant qu'aucune politique ne sélectionne le Pod dans cette direction**. Dès qu'une politique possède `policyTypes: [Ingress]` et sélectionne `app=web`, tout ingress vers `web` est refusé sauf ce que les règles `ingress` autorisent, et ce pour tous les Pods sélectionnés par cette politique. Une autre politique qui sélectionne aussi `web` n'écrase pas la première : les règles de toutes les politiques applicables s'unionnent. Pour fermer complètement un namespace, il faut donc une politique `podSelector: {}` avec `Ingress` et `Egress` sans règles, puis des politiques séparées qui rouvrent uniquement les flux légitimes. L'ordre de création n'a aucune importance ; seule l'union des règles compte.

Le mot `from`/`to` accepte plusieurs formes : `podSelector`, `namespaceSelector`, `ipBlock` et, depuis les versions récentes, `namespaceSelector` et `podSelector` dans le même élément. Attention à la sémantique booléenne, source d'erreurs classiques : plusieurs éléments dans une liste `from:` sont reliés par **OU**, tandis que `namespaceSelector` et `podSelector` dans un **même** élément sont reliés par **ET**. Ainsi, autoriser le namespace `monitoring` à joindre le port 9090 et autoriser tous les Pods `app=web` à joindre le port 8080 nécessite deux blocs distincts ; mettre les deux sélecteurs dans le même bloc signifierait « un Pod qui est à la fois dans `monitoring` et étiqueté `app=web` ». De même, un `podSelector` vide `{}` dans un élément contenant un `namespaceSelector` sélectionne tous les Pods de ce namespace ; seul, il reste limité au namespace de la politique.

### Modèle de base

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
    - { protocol: UDP, port: 53 }
    - { protocol: TCP, port: 53 }
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-app-web
  namespace: app
spec:
  podSelector:
    matchLabels:
      app: web
  policyTypes: [Ingress]
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: app
      podSelector:
        matchLabels:
          app: client
    ports:
    - { protocol: TCP, port: 8080 }
```

Points d'examen :

- `namespaceSelector: {}` sélectionne **tous** les namespaces ; combiné à un `podSelector`, il s'applique à tous les Pods de tous les namespaces. `podSelector: {}` seul reste dans le namespace de la politique.
- Les règles s'**additionnent** ; une seconde politique n'écrase pas la première.
- Les politiques ne ciblent pas des noms DNS ou des Services, mais des IP de Pods ou des `ipBlock`. Le trafic sortant vers Internet passe par NAT : l'`ipBlock` vu par le CNI peut être l'IP après traduction selon le cas.
- Autorisez UDP **et** TCP 53 pour le DNS (réponses tronquées, bascule TCP).
- `hostNetwork: true` contourne le réseau des Pods : une politique ne protège pas un Pod qui utilise directement la pile de l'hôte.
- Une politique peut ne pas être supportée par le CNI : vérifiez les logs et le comportement, pas seulement la création de l'objet.

Prenons le YAML ci-dessus pour suivre un paquet concret. Un Pod `client` du namespace `app` appelle `http://web:8080`. Le paquet sort du namespace réseau du client, arrive dans le datapath du CNI, traverse le bridge ou le tunnel vers le nœud du Pod `web`, puis entre dans le namespace réseau de `web`. La politique `allow-app-web` est évaluée à l'ingress de `web` : l'IP source appartient au namespace `app` (grâce au label automatique `kubernetes.io/metadata.name`) et le Pod source porte `app=client`, donc la destination et le port correspondent ; le paquet est accepté. Si le client appelle un autre port, même depuis le bon Pod, il est refusé. Si un Pod `app=client` du namespace `front` appelle `web`, le `namespaceSelector` ne correspond pas et le paquet est refusé, même si les étiquettes du Pod sont identiques. C'est cette double dimension (appartenance au namespace et labels du Pod) qui fait la différence entre une isolation par équipe et une isolation par application.

Attention aussi au retour du trafic. Une connexion TCP acceptée en ingress doit pouvoir renvoyer ses paquets vers le client sans qu'une politique egress trop stricte ne coupe la réponse. La plupart des CNI suivent l'état de la connexion et autorisent les paquets de retour d'une connexion établie ; néanmoins, si vous ajoutez un deny egress global, testez le trafic applicatif dans les deux sens, pas seulement le handshake. Les politiques ne remplacent pas un pare-feu L7 : elles ne lisent ni le nom d'hôte, ni le chemin HTTP, ni le contenu TLS. Pour autoriser `api.example.com` mais pas `evil.example.com` derrière la même IP, il faut un composant de niveau supérieur (Cilium FQDN policy, maillage de service, proxy sortant) et non une NetworkPolicy standard.

### Restreindre le plan de contrôle et les métadonnées

Par défaut, un Pod peut souvent joindre le réseau des nœuds, les ports du kubelet et le service de métadonnées cloud **169.254.169.254**. Bloquez les sorties non nécessaires et les plages sensibles :

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: block-metadata
  namespace: app
spec:
  podSelector: {}
  policyTypes: [Egress]
  egress:
  - to:
    - ipBlock:
        cidr: 0.0.0.0/0
        except:
        - 169.254.169.254/32
        - 10.0.0.0/8
        - 172.16.0.0/12
        - 192.168.0.0/16
```

En pratique, adaptez les plages à votre cluster : les CIDR des Pods et des Services doivent être autorisés quand ils sont nécessaires. Une politique qui bloque tout le trafic privé peut casser CoreDNS, l'apiserver ou les webhooks. Testez toujours le DNS et les appels à l'API après un deny.

> **À l'examen**
> On peut vous demander d'isoler un namespace, d'autoriser un seul Service ou de bloquer l'accès aux métadonnées. Vérifiez avec un Pod client dans un namespace autorisé et un autre dans un namespace interdit ; `kubectl exec` depuis votre poste ne reproduit pas l'IP source du Pod.

Bloquer `169.254.169.254` protège contre un Pod qui appellerait directement le service de métadonnées du fournisseur cloud pour récupérer les credentials du nœud. Cette défense est nécessaire mais pas suffisante : si le Pod tourne avec `hostNetwork: true`, il utilise directement la pile réseau de l'hôte et **contourne la NetworkPolicy** ; il peut aussi joindre le kubelet en `127.0.0.1:10250` ou le socket du runtime. De même, un Pod qui peut créer un autre Pod (par exemple via un ServiceAccount autorisé à créer des Pods) peut lancer ce second Pod avec `hostNetwork` ou dans un namespace non couvert par votre deny. La politique réseau est donc une couche de latéralisation, pas une barrière d'évasion : elle doit être complétée par RBAC, Pod Security et une politique d'admission sur `hostNetwork`/`hostPID`.

Sur les clusters cloud récents, le service de métadonnées peut exiger IMDSv2 (session token) et refuser IMDSv1 ; cela réduit le risque de SSRF simple côté application, mais n'empêche pas un Pod de demander un token s'il peut joindre l'endpoint. En parallèle du blocage réseau, imposez donc IMDSv2, réduisez les permissions de l'instance IAM et, si possible, utilisez un mécanisme d'identité de charge (IRSA, Workload Identity, SPIFFE) qui ne donne pas accès à l'API de métadonnées du nœud. Enfin, n'oubliez pas les autres plages sensibles : le réseau des nœuds, les Services `kubernetes.default.svc`, les ports du kubelet, les dashboards et les interfaces d'administration internes. La bonne pratique est de partir d'un deny egress, puis d'ajouter une règle par destination réellement nécessaire.

## 1.3 CIS Benchmark et kube-bench

Le **CIS Kubernetes Benchmark** est un référentiel de contrôles de configuration pour l'apiserver, etcd, kubelet, kube-scheduler, le contrôleur et les politiques. **kube-bench** automatise une partie des contrôles et produit un rapport `PASS`/`FAIL`/`WARN`.

```bash
# Exemple : kube-bench en Job ou en binaire sur le nœud
kubectl apply -f https://raw.githubusercontent.com/aquasecurity/kube-bench/main/job.yaml
kubectl logs job/kube-bench
# Sur un nœud
sudo kube-bench --config-dir /etc/kube-bench/cfg --config /etc/kube-bench/cfg/config.yaml
# Cibler les contrôles du plan de contrôle ou des nœuds selon la version de kube-bench
sudo kube-bench run --targets master
sudo kube-bench run --targets node
```

Selon la version, les options et les chemins de configuration changent. Lisez le rapport et **corrigez la configuration réelle** : drapeaux des manifestes statiques (`/etc/kubernetes/manifests/*.yaml`), fichiers de configuration kubelet (`/var/lib/kubelet/config.yaml`), unités systemd, permissions de fichiers, certificats.

### Contrôles fréquents et correctifs

| Contrôle | Vérification | Correctif typique |
|---|---|---|
| Accès anonyme à l'API | `--anonymous-auth=false` sur kube-apiserver | Ajouter le flag dans le manifeste statique ; l'API redémarre |
| Autorisation API | `--authorization-mode=Node,RBAC` | Pas de `AlwaysAllow` ; redémarrer l'apiserver |
| TLS API | `--tls-cert-file`, `--tls-private-key-file`, TLS ≥ 1.2 | Fournir les fichiers et la version minimale |
| Admissions | `--enable-admission-plugins` (NodeRestriction, etc.) | Activer les plugins requis, redémarrer |
| etcd | `--client-cert-auth=true`, fichiers cert/key/CA, peer TLS | Configurer dans le manifeste etcd |
| Kubelet | `authentication.x509.clientCAFile`, `authorization.mode=Webhook`, `readOnlyPort: 0`, `anonymous.enabled: false` | Modifier `config.yaml`, redémarrer kubelet |
| Certificats | Dates et permissions des fichiers dans `/etc/kubernetes/pki` | Renouveler, corriger les droits (600/700 selon le cas) |
| Permissions | Fichiers de configuration et kubeconfig non lisibles par tous | `chmod`, propriétaires dédiés |
| Audit | Politique d'audit et journal configurés | `--audit-policy-file`, `--audit-log-path`, etc. |

```bash
# Lire les manifestes statiques et les flags
sudo grep -R "anonymous-auth\|authorization-mode\|insecure-port\|audit" /etc/kubernetes/manifests/
sudo grep -n "readOnlyPort\|authentication\|authorization" /var/lib/kubelet/config.yaml
# Vérifier l'état de l'API sans authentification (doit échouer)
curl -k https://127.0.0.1:6443/healthz
curl -k https://127.0.0.1:6443/api
# Kubelet
curl -k https://<node>:10250/pods
curl -k http://<node>:10255/pods
```

Le dernier `http://<node>:10255` doit être refusé si le port read-only est désactivé ; s'il répond, corrigez `readOnlyPort: 0`. Attention : modifier un manifeste statique provoque le redémarrage du composant par le kubelet ; sur un cluster de lab, vérifiez que les autres composants restent disponibles.

> **Piège**
> `kube-bench` donne parfois `FAIL` pour un contrôle non applicable à votre distribution ou à votre version de Kubernetes. Lisez la justification du contrôle et adaptez le remédiation ; ne modifiez pas une configuration critique sans comprendre l'impact (notamment les flags de l'apiserver et d'etcd).

## 1.4 Ingress et TLS

Le curriculum cite Ingress avec TLS ; Gateway API est le successeur fonctionnel et reste exigé dans de nombreux clusters. Dans les deux cas, le certificat doit être valide, au bon nom, dans le bon namespace, et le trafic HTTP redirigé.

### Ingress TLS

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: web
  namespace: app
  annotations:
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
spec:
  ingressClassName: nginx
  tls:
  - hosts: [app.example.com]
    secretName: app-tls
  rules:
  - host: app.example.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: web
            port:
              number: 80
```

Le Secret TLS doit contenir `tls.crt` et `tls.key` dans le namespace de l'Ingress (ou être référencé selon le contrôleur), avec un SAN `app.example.com`. Utilisez cert-manager ou un certificat d'entreprise ; contrôlez l'expiration.

```bash
kubectl -n app get secret app-tls -o jsonpath='{.data.tls\.crt}' | base64 -d | openssl x509 -noout -subject -issuer -dates -ext subjectAltName
kubectl -n app describe ingress web
kubectl get pods -A | grep -Ei 'ingress|gateway|envoy|nginx'
curl -vk --resolve app.example.com:443:<ip> https://app.example.com/
# Vérifier la redirection HTTP -> HTTPS
curl -sI --resolve app.example.com:80:<ip> http://app.example.com/ | head
```

Avec Gateway API, référez-vous à `Gateway` (listener HTTPS + `certificateRefs`) et `HTTPRoute` ; le certificat est chargé par le contrôleur. Vérifiez les conditions `Programmed`, `Accepted`, `ResolvedRefs` et le SAN via `openssl s_client`.

### TLS : au-delà du cadenas

- **Versions et suites** : TLS 1.2 minimum, TLS 1.3 si le contrôleur le permet ; désactivez les protocoles obsolètes.
- **Redirection** : HTTP→HTTPS ; attention aux boucles si la route de redirection matche aussi le listener HTTPS.
- **En-têtes** : HSTS, `X-Content-Type-Options`, `X-Frame-Options` selon le besoin ; ne masquez pas les erreurs de certificat par un `curl -k` en production.
- **mTLS** : pour un accès client authentifié, le contrôleur doit vérifier le certificat client ; le Ingress standard ne le fait pas toujours, Gateway API/Envoy le permet.
- **Certificats automatiques** : cert-manager + `Certificate` + `Issuer`/`ClusterIssuer` ; surveillez l'expiration (`certmanager_certificate_expiration_timestamp_seconds`).

## 1.5 Vérifier les binaires et les images avant déploiement

Un binaire ou une image peut être remplacé (supply chain, miroir compromis). Vérifiez l'intégrité et la provenance :

```bash
# Somme de contrôle d'un binaire téléchargé
sha256sum kubectl
sha256sum -c kubectl.sha256
# Signature Sigstore/cosign d'une image ou d'un binaire
cosign verify --certificate-identity-regexp '.*' --certificate-oidc-issuer-regexp '.*' registry.example/app:1.2.3
cosign verify-blob --certificate kubectl.crt --signature kubectl.sig kubectl
# Provenance SLSA / attestation
cosign verify-attestation --type slsaprovenance registry.example/app:1.2.3
# Vérifier les images utilisées par les manifestes statiques
sudo crictl images
```

Pour les binaires Kubernetes, téléchargez depuis les URL officielles, vérifiez les sommes SHA et les signatures, et n'utilisez pas de miroir non vérifié. Pour les images, préférez un **digest** (`image@sha256:...`) à un tag mutable et signez les images en CI. En admission, une politique (Kyverno `verifyImages`, Gatekeeper, `imagePolicyWebhook`) peut refuser les images non signées ou non digestées. Le module 5 approfondit la chaîne logistique.

## 1.6 Pod Security Standards et secrets

Les **Pod Security Standards** définissent trois profils : `privileged` (aucune restriction), `baseline` (interdit les privilèges dangereux), `restricted` (durcissement fort, non-root, seccomp, capabilities minimales). Pod Security Admission (PSA) s'applique par namespace via des labels :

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

- `enforce` refuse ; `audit` journalise ; `warn` renvoie un avertissement.
- Utilisez `audit`/`warn` d'abord pour mesurer l'impact, puis `enforce`.
- Les Pods système (`kube-system`) ont souvent besoin d'exemptions ; ne cassez pas le plan de contrôle en imposant `restricted` partout sans vérifier.
- Un Pod `privileged` ou avec `hostPID`/`hostNetwork` doit être une exception documentée.

### Gérer les secrets

```bash
# Vérifier le chiffrement au repos dans etcd
sudo grep -n "encryption-provider-config\|encryption-config" /etc/kubernetes/manifests/kube-apiserver.yaml
# Voir la configuration de chiffrement (elle ne doit pas être lisible par tous)
sudo cat /etc/kubernetes/encryption-config.yaml 2>/dev/null
# Tester qu'un Secret n'est pas stocké en clair dans etcd (lab)
sudo ETCDCTL_API=3 etcdctl --cacert=/etc/kubernetes/pki/etcd/ca.crt \
  --cert=/etc/kubernetes/pki/etcd/server.crt --key=/etc/kubernetes/pki/etcd/server.key \
  get /registry/secrets/default/mon-secret | strings | head
```

Bonnes pratiques : chiffrement d'etcd au repos (provider `aescbc`/`aesgcm`/KMS selon version), RBAC minimal sur `get/list/watch` des Secrets, éviter les secrets dans les variables d'environnement et les logs, monter les secrets en volumes avec permissions restrictives, rotation régulière, Secrets immutables (`immutable: true`) quand la valeur ne change pas, externalisation (Vault, External Secrets Operator, CSI Secrets Store) et jamais de Secret dans Git en clair. Un Secret Kubernetes est encodé en base64, **pas chiffré** par défaut.

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: app-secret
  namespace: app
type: Opaque
immutable: true
stringData:
  token: "valeur-de-lab"
```

> **À l'examen**
> Si une tâche demande de corriger un Pod refusé par PSA, lisez le message d'erreur : il indique précisément le champ interdit (`allowPrivilegeEscalation`, `runAsNonRoot`, `seccompProfile`, `capabilities`). Corrigez le `securityContext` au niveau Pod/conteneur ou, si c'est légitime, ajustez le label du namespace. Ne désactivez pas `restricted` pour un Pod applicatif sans justification.

## 1.7 Isolation et chiffrement Pod-à-Pod

### Isolation multi-tenant

- **Namespaces + RBAC** : un tenant ne doit pas pouvoir lire les objets d'un autre ; attention aux ressources cluster-scoped (Nodes, StorageClasses, CRD) non isolées par namespace.
- **NetworkPolicy** : deny inter-tenants par défaut, autoriser explicitement les flux nécessaires.
- **Quotas et limites** : `ResourceQuota`, `LimitRange`, `PodDisruptionBudget` pour éviter la famine et la noisy neighbor.
- **Placement** : taints/tolerations, node affinity, namespaces dédiés pour isoler les charges sensibles.
- **Runtime** : `RuntimeClass` avec gVisor ou Kata Containers pour les charges non fiables ; attention aux performances (appels système, réseau) et à la compatibilité.
- **Secrets** : un Secret par namespace, pas de Secret partagé globalement ; chiffrement au repos et RBAC strict.

### Chiffrement Pod-à-Pod

Deux familles :

1. **Chiffrement de nœud** (Cilium WireGuard/IPsec, Calico WireGuard/IPsec, Antrea IPsec) : protège le trafic traversant le réseau entre nœuds. Il ne couvre pas le trafic intra-nœud et ne fournit pas d'identité applicative.
2. **mTLS de maillage** (Istio, Linkerd, Cilium avec mTLS) : chiffre et authentifie de bout en bout entre charges, avec identité SPIFFE. Il nécessite que les charges soient dans le maillage et que les ports soient correctement configurés.

```bash
# Cilium : vérifier le chiffrement
kubectl -n kube-system exec ds/cilium -- cilium status | grep -iE 'encryption|wireguard|ipsec'
kubectl -n kube-system get cm cilium-config -o yaml | grep -iE 'encrypt|wireguard|ipsec'
sudo wg show
# Calico : vérifier Felix
kubectl get felixconfiguration default -o yaml | grep -iE 'wireguard|ipsec'
# Vérifier le chiffrement effectif : capture sur le nœud
sudo tcpdump -ni eth0 -c 5 port 53
```

Une capture sur l'interface physique doit montrer du trafic chiffré (WireGuard/IPsec) et non les paquets applicatifs lisibles. Testez aussi la connectivité après activation : MTU réduite, noyau compatible, clés/certificats valides.

## 1.8 TP 1 : Socle sécurisé

**Objectif** : appliquer les contrôles de base et prouver leur effet.
**Durée** : 2 h. **Lab** : cluster kind avec Calico (NetworkPolicy), `kubectl`, `docker`, `curl`, `openssl`, accès Internet pour les images. Pour l'étape 7, un cluster Cilium avec WireGuard (optionnel).

### Préparation du cluster

Créez un cluster kind sans CNI par défaut, puis installez Calico (versions à adapter à votre environnement) :

```bash
kind create cluster --name cks --config - <<'EOF'
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
networking:
  disableDefaultCNI: true
  podSubnet: 192.168.0.0/16
nodes:
- role: control-plane
- role: worker
- role: worker
EOF
kubectl cluster-info
kubectl get nodes -o wide
```

Installez Calico, puis attendez que les nœuds soient `Ready` :

```bash
CALICO_VERSION=v3.30.0
kubectl apply -f "https://raw.githubusercontent.com/projectcalico/calico/${CALICO_VERSION}/manifests/calico.yaml"
kubectl -n kube-system rollout status ds/calico-node --timeout=240s
kubectl wait --for=condition=Ready nodes --all --timeout=240s
kubectl get nodes -o wide
kubectl get pods -n kube-system
```

Si les nœuds restent `NotReady`, vérifiez `kubectl -n kube-system logs ds/calico-node --tail=100` et le CIDR Pod (il doit correspondre à `podSubnet`). Vérifiez que les commandes kind fonctionnent : `docker ps --format '{{.Names}}' | grep cks`.

### Étape 1 : Namespaces, charges et flux initiaux

Créez les trois namespaces et les charges de test :

```bash
kubectl create ns front
kubectl create ns app
kubectl create ns sensitive
```

Déployez `web` dans `app`, avec 2 réplicas et un Service :

```bash
kubectl -n app create deployment web --image=nginx:1.27 --replicas=2
kubectl -n app expose deployment web --name=web --port=80 --target-port=80
kubectl -n app rollout status deployment/web --timeout=120s
kubectl -n app get pods,svc -o wide
```

Créez les clients `client` dans `front` et `secret-app` dans `sensitive` (ils dorment, utilisez `exec` pour lancer les tests) :

```bash
kubectl -n front run client --image=curlimages/curl:8.10.1 \
  --labels=app=client --command -- sleep 3600
kubectl -n sensitive run secret-app --image=curlimages/curl:8.10.1 \
  --labels=app=secret-app --command -- sleep 3600
kubectl -n front wait --for=condition=Ready pod/client --timeout=90s
kubectl -n sensitive wait --for=condition=Ready pod/secret-app --timeout=90s
```

Testez les flux avant toute politique :

```bash
WEB="http://web.app.svc.cluster.local/"
kubectl -n front exec client -- curl -sS --max-time 3 "$WEB" | head -5
kubectl -n sensitive exec secret-app -- curl -sS --max-time 3 "$WEB" | head -5
kubectl -n front exec client -- getent hosts web.app.svc.cluster.local
```

Les deux `curl` doivent renvoyer du HTML nginx et le DNS doit résoudre l'adresse. Si le DNS échoue avant les politiques, corrigez CoreDNS (`kubectl -n kube-system logs deploy/coredns --tail=80`) avant de continuer.

### Étape 2 : Default-deny, DNS et autorisation ciblée

Dans `app`, appliquez un deny par défaut entrant et sortant :

```bash
kubectl -n app apply -f - <<'EOF'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny
  namespace: app
spec:
  podSelector: {}
  policyTypes: ["Ingress", "Egress"]
EOF
```

Tant que le DNS n'est pas autorisé, testez l'effet :

```bash
kubectl -n front exec client -- curl -sS --max-time 3 -o /dev/null -w '%{http_code}\n' "$WEB" || true
kubectl -n app exec deploy/web -- getent hosts web 2>&1 || true
```

Attendez-vous à un timeout/échec de connexion et à un échec DNS dans `app`. Ajoutez maintenant l'autorisation DNS puis l'Ingress de `front` vers `web` :

```bash
kubectl apply -f - <<'EOF'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-dns
  namespace: app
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
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-front-to-web
  namespace: app
spec:
  podSelector:
    matchLabels:
      app: web
  policyTypes: ["Ingress"]
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: front
    ports:
    - protocol: TCP
      port: 80
EOF
```

Vérifiez que les labels de namespace existent (Kubernetes les ajoute automatiquement) et testez les quatre cas :

```bash
kubectl get ns front app kube-system --show-labels
kubectl -n front exec client -- curl -sS --max-time 3 -o /dev/null -w 'front->web %{http_code}\n' "$WEB"
kubectl -n sensitive exec secret-app -- curl -sS --max-time 3 -o /dev/null -w 'sensitive->web %{http_code}\n' "$WEB" || echo "sensitive->web bloqué (attendu)"
kubectl -n app exec deploy/web -- getent hosts web.app.svc.cluster.local
kubectl -n front exec client -- getent hosts web.app.svc.cluster.local
```

`front` doit recevoir `200`, `sensitive` doit expirer, et le DNS doit fonctionner depuis `app` et `front`. Testez aussi un Pod de `app` non prévu par une règle : par exemple `kubectl -n app run probe --rm --restart=Never --image=curlimages/curl:8.10.1 --command -- curl -sS --max-time 3 http://web || echo "probe bloqué (attendu)"` : il échoue car l'Ingress n'autorise que le namespace `front`.

### Étape 3 : Bloquer les métadonnées cloud

Expliquez le risque avant de l'appliquer : un Pod qui atteint `169.254.169.254` peut obtenir l'identité de l'instance (surtout avec IMDSv1 ou un hop limit trop élevé) et donc des credentials cloud.

Créez dans `sensitive` une politique qui interdit les métadonnées tout en autorisant le reste (DNS compris), afin que le test soit lisible :

```bash
kubectl apply -f - <<'EOF'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-all-except-imds
  namespace: sensitive
spec:
  podSelector: {}
  policyTypes: ["Egress"]
  egress:
  - to:
    - ipBlock:
        cidr: 0.0.0.0/0
        except:
        - 169.254.169.254/32
EOF
```

Testez la destination métadonnées et le DNS :

```bash
kubectl -n sensitive exec secret-app -- curl -sS --max-time 2 http://169.254.169.254/latest/meta-data/ || echo "IMDS bloqué ou absent (attendu)"
kubectl -n sensitive exec secret-app -- getent hosts web.app.svc.cluster.local
```

> **Preuve en lab**
> Sur kind, aucun service IMDS n'écoute sur `169.254.169.254` : le timeout ne distingue donc pas « bloqué » de « rien ne répond ». Dans un cluster cloud, le test avant/après politique est probant. En lab, remplacez temporairement l'IP par celle d'un serveur HTTP de test accessible depuis le Pod, vérifiez le timeout après politique, puis remettez `169.254.169.254/32`. Documentez le protocole de test retenu.

### Étape 4 : kube-bench et correction d'un FAIL

Déployez le Job officiel kube-bench, lisez le rapport et choisissez un écart réel de votre cluster :

```bash
kubectl delete job kube-bench -n default --ignore-not-found
kubectl apply -f https://raw.githubusercontent.com/aquasecurity/kube-bench/main/job.yaml
kubectl -n default wait --for=condition=complete job/kube-bench --timeout=240s || true
kubectl -n default get pods -l job-name=kube-bench
POD=$(kubectl -n default get pods -l job-name=kube-bench -o jsonpath='{.items[0].metadata.name}')
kubectl -n default logs "$POD" | tee /tmp/kube-bench.txt | grep -E '^\[(FAIL|WARN)\]' | head -30
kubectl -n default logs "$POD" | grep -B2 -A4 '\[FAIL\]' | head -80
```

Exemple de correction sûr sur kind : désactiver le profiling de l'apiserver s'il est activé. Sauvegardez toujours le manifeste avant de le modifier :

```bash
NODE_CP=cks-control-plane
docker exec "$NODE_CP" cp /etc/kubernetes/manifests/kube-apiserver.yaml /root/kube-apiserver.yaml.bak
docker exec "$NODE_CP" grep -nE 'profiling|anonymous-auth|authorization-mode' /etc/kubernetes/manifests/kube-apiserver.yaml
docker exec "$NODE_CP" sh -c "sed -i '/--profiling=/d' /etc/kubernetes/manifests/kube-apiserver.yaml; \
  sed -i '/- kube-apiserver/a\    - --profiling=false' /etc/kubernetes/manifests/kube-apiserver.yaml"
docker exec "$NODE_CP" grep -nE 'profiling' /etc/kubernetes/manifests/kube-apiserver.yaml
```

Kubelet recrée le conteneur statique après modification du manifeste. Attendez le retour de l'API et vérifiez le flag :

```bash
kubectl wait --for=condition=Ready pod -n kube-system -l component=kube-apiserver --timeout=180s
docker exec "$NODE_CP" grep -nE 'profiling|anonymous-auth' /etc/kubernetes/manifests/kube-apiserver.yaml
kubectl get --raw='/readyz?verbose' | tail -5
```

En cas d'échec (API indisponible), restaurez immédiatement :

```bash
docker exec "$NODE_CP" cp /root/kube-apiserver.yaml.bak /etc/kubernetes/manifests/kube-apiserver.yaml
kubectl wait --for=condition=Ready pod -n kube-system -l component=kube-apiserver --timeout=180s
```

Relancez le Job pour vérifier l'écart corrigé :

```bash
kubectl delete job kube-bench -n default --ignore-not-found
kubectl apply -f https://raw.githubusercontent.com/aquasecurity/kube-bench/main/job.yaml
kubectl -n default wait --for=condition=complete job/kube-bench --timeout=240s || true
POD=$(kubectl -n default get pods -l job-name=kube-bench -o jsonpath='{.items[0].metadata.name}')
kubectl -n default logs "$POD" | grep -iE 'profiling|FAIL|SUMMARY' | head -30
```

Notez dans votre compte rendu le contrôle, la valeur avant/après, la commande de vérification et le risque. Ne « corrigez » pas un contrôle critique sans comprendre son impact (audit, certificats, etc.).

### Étape 5 : Ingress, TLS et redirection

Installez un contrôleur Ingress (ingress-nginx) dans le cluster de lab :

```bash
kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/main/deploy/static/provider/kind/deploy.yaml
kubectl -n ingress-nginx rollout status deployment/ingress-nginx-controller --timeout=240s
kubectl -n ingress-nginx get pods,svc
```

Générez un certificat auto-signé contenant le SAN attendu et créez le Secret TLS dans `app` :

```bash
openssl req -x509 -newkey rsa:2048 -nodes -days 2 \
  -keyout /tmp/app.key -out /tmp/app.crt \
  -subj "/CN=app.example.com" \
  -addext "subjectAltName=DNS:app.example.com"
kubectl -n app create secret tls web-tls --cert=/tmp/app.crt --key=/tmp/app.key
```

Créez l'Ingress avec TLS et redirection HTTP→HTTPS :

```bash
kubectl apply -f - <<'EOF'
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: web
  namespace: app
  annotations:
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
spec:
  ingressClassName: nginx
  tls:
  - hosts:
    - app.example.com
    secretName: web-tls
  rules:
  - host: app.example.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: web
            port:
              number: 80
EOF
kubectl -n app describe ingress web
```

Ouvrez un tunnel local vers le contrôleur Ingress, puis testez HTTPS (avec le certificat comme CA) et la redirection :

```bash
kubectl -n ingress-nginx port-forward svc/ingress-nginx-controller 8080:80 8443:443 >/tmp/ingress-pf.log 2>&1 &
PF_PID=$!
sleep 2
curl -sS --cacert /tmp/app.crt --resolve app.example.com:8443:127.0.0.1 \
  https://app.example.com:8443/ | head -5
curl -sS -I --resolve app.example.com:8080:127.0.0.1 \
  http://app.example.com:8080/ | head -10
openssl s_client -connect 127.0.0.1:8443 -servername app.example.com \
  -CAfile /tmp/app.crt </dev/null 2>/dev/null | \
  openssl x509 -noout -subject -ext subjectAltName -dates
kill "$PF_PID"
```

Attendu : `200` en HTTPS, `301`/`308` avec `Location: https://...` en HTTP, et un certificat avec `DNS:app.example.com`. Si `curl` échoue, lisez `kubectl -n ingress-nginx logs deploy/ingress-nginx-controller --tail=100` et vérifiez que le Secret est dans le même namespace que l'Ingress.

### Étape 6 : Pod Security Standards en `restricted`

Créez le namespace et appliquez les trois modes `enforce`, `audit` et `warn` :

```bash
kubectl create ns restricted-app
kubectl label ns restricted-app \
  pod-security.kubernetes.io/enforce=restricted \
  pod-security.kubernetes.io/audit=restricted \
  pod-security.kubernetes.io/warn=restricted
kubectl label ns restricted-app pod-security.kubernetes.io/enforce-version=latest --overwrite
kubectl get ns restricted-app --show-labels
```

Tentez un Pod privilégié ; il doit être refusé avec un message PSA :

```bash
kubectl -n restricted-app run bad --image=nginx:1.27 --privileged --port=80
```

Créez ensuite un Pod conforme (`runAsNonRoot`, seccomp, capabilities drop, racine read-only) :

```bash
kubectl apply -f - <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: good
  namespace: restricted-app
spec:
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
kubectl -n restricted-app wait --for=condition=Ready pod/good --timeout=120s
kubectl -n restricted-app get pod good -o jsonpath='{.spec.securityContext.seccompProfile.type}{"\n"}'
kubectl -n restricted-app exec good -- sh -c 'id; grep -E "Seccomp|Cap" /proc/self/status'
```

Si le Pod ne démarre pas, lisez `kubectl -n restricted-app describe pod good` (souvent un chemin non monté en read-only). Notez les champs qui ont fait échouer `bad` dans le message PSA.

### Étape 7 : Chiffrement de nœud (optionnel, Cilium WireGuard)

Si votre lab utilise Cilium avec WireGuard, vérifiez la configuration et le chiffrement actif :

```bash
kubectl -n kube-system get ds cilium
CILIUM_POD=$(kubectl -n kube-system get pods -l k8s-app=cilium -o jsonpath='{.items[0].metadata.name}')
kubectl -n kube-system exec "$CILIUM_POD" -- cilium status | grep -iE 'encryption|wireguard'
kubectl -n kube-system exec "$CILIUM_POD" -- cilium config view | grep -iE 'encryption|wireguard'
docker exec cks-worker wg show
kubectl -n kube-system exec "$CILIUM_POD" -- hubble observe --last 5 2>/dev/null || true
```

`wg show` doit afficher des pairs et des transferts de données. Pour comparer, créez un second cluster Cilium sans chiffrement (ou désactivez WireGuard dans un cluster jetable) et capturez le trafic entre deux nœuds avec `tcpdump` : avec WireGuard, le paquet externe est UDP/51820 et le contenu ne montre pas l'IP du Pod. Sans Cilium/WireGuard, rédigez dans votre rapport la commande attendue, la configuration Helm (`encryption.enabled=true`, `encryption.type=wireguard`, `kubeProxyReplacement=true`) et la preuve à fournir.

### Nettoyage

```bash
kubectl delete ns front app sensitive restricted-app --ignore-not-found
kubectl delete job kube-bench -n default --ignore-not-found
# Contrôleur Ingress (optionnel)
kubectl delete -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/main/deploy/static/provider/kind/deploy.yaml --ignore-not-found
# Cluster complet (supprime tout)
# kind delete cluster --name cks
```

### Critères de réussite

- [ ] Une politique default-deny et ses autorisations sont prouvées par des tests Pod-à-Pod.
- [ ] Vous savez lire et corriger un contrôle CIS sans casser l'apiserver.
- [ ] Le certificat TLS est valide, au bon SAN, et la redirection ne boucle pas.
- [ ] Un Pod privilégié est refusé en `restricted` et un Pod conforme est accepté.
- [ ] Vous distinguez chiffrement de nœud et mTLS, et savez vérifier chacun.

## 1.9 Quiz

1. Pourquoi une NetworkPolicy avec `policyTypes: [Ingress]` et sans section `ingress` bloque-t-elle tout le trafic entrant ?
2. Que se passe-t-il si le trafic sortant d'un Pod est autorisé vers `10.0.0.0/8` mais que le DNS pointe vers `10.96.0.10` et que la politique n'autorise pas le port 53 ?
3. Pourquoi le `readOnlyPort` du kubelet doit-il être désactivé ? Quelle commande permet de détecter qu'il est encore ouvert ?
4. Un Secret Kubernetes est-il chiffré par défaut ? Que faut-il configurer pour qu'il le soit au repos ?
5. Quelle différence entre `pod-security.kubernetes.io/enforce` et `audit` ?
6. Pourquoi `hostNetwork: true` réduit-il l'efficacité des NetworkPolicy ?
7. Comment vérifier qu'un trafic entre deux Pods est bien chiffré par WireGuard au niveau des nœuds ?

<details>
<summary>Réponses</summary>

1. La politique sélectionne les Pods pour l'Ingress ; l'absence de règle `ingress` signifie qu'aucun pair n'est autorisé, donc tout est refusé. Les autres politiques peuvent ajouter des autorisations.
2. Si le port 53 n'est pas autorisé, les requêtes DNS échouent : le Pod ne résout plus les noms, même si l'IP du Service est dans la plage autorisée. Le DNS utilise UDP/TCP 53 et les search paths génèrent des requêtes.
3. Le port read-only 10255 expose des informations sur les Pods et l'état du nœud sans authentification. On le détecte avec `curl -k http://<node>:10255/pods` ; une réponse impose `readOnlyPort: 0` et le redémarrage de kubelet.
4. Non : le Secret est encodé en base64 dans etcd. Il faut activer un `EncryptionConfiguration` côté apiserver, avec un provider local (`aescbc`, `aesgcm`) ou KMS.
5. `enforce` refuse la création des Pods non conformes ; `audit` les autorise mais journalise l'événement et le champ en cause. `warn` ajoute un avertissement côté client.
6. Le Pod utilise directement la pile réseau de l'hôte et son IP est celle du nœud ; les politiques qui ciblent les Pods et les interfaces CNI ne contrôlent pas ce trafic. Il faut restreindre les ports de l'hôte et éviter `hostNetwork` sauf nécessité.
7. Vérifier `wg show` (handshakes, pairs) et capturer sur l'interface physique : les paquets doivent être WireGuard/UDP et non applicatifs lisibles. Comparer avec une capture sans chiffrement et vérifier la MTU.
</details>
<!-- DETAIL:FIN -->
