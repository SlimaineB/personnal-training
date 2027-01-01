# Module 4 : Sécurité réseau et politiques

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Le quatrième module applique le moindre privilège au réseau. Le fil directeur est de séparer trois questions trop souvent confondues : qui a le droit de parler à qui, le transport est-il chiffré, et la charge est-elle authentifiée et autorisée ? Une NetworkPolicy répond à la première, WireGuard ou IPsec à la deuxième, mTLS et SPIFFE à la troisième.

## 2. L'intuition

> **À retenir** : NetworkPolicy est une intention additive : deny par défaut, OU entre éléments d'une liste, ET entre sélecteurs d'un même élément, et un oubli de DNS en UDP et TCP 53 casse tout. L'objet n'a d'effet que si le CNI l'implémente ; AdminNetworkPolicy et les règles L7 ajoutent un niveau d'administration et d'inspection, pas de magie. Chiffrer, authentifier et autoriser sont trois contrôles distincts : un tunnel WireGuard protège le transport mais n'empêche pas un Pod compromis de parler à ses voisins. mTLS et SPIFFE fournissent l'identité, pas la permission ; le RBAC protège l'API, pas le réseau des Pods. Enfin, un certificat valide au mauvais nom échoue : contrôlez toujours les SAN et la chaîne.

## 3. La construction mentale

![Carte du chapitre : Module 4 : Sécurité réseau et politiques](assets/parcours/04-securite-policy.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **NetworkPolicy : le modèle additif et ses pièges**
- **Au-delà de NetworkPolicy : AdminNetworkPolicy et L7**
- **Chiffrement au niveau nœud et Pod**
- **TLS pour Gateway API**
- **Identité des charges : SPIFFE/SPIRE, mTLS et autorisation**

## 4. Le mécanisme réel

<!-- CONCEPT:kubernetes-pod-security -->

<!-- CONCEPT:pki-mtls -->

### NetworkPolicy : le modèle additif et ses pièges

Une **NetworkPolicy** sélectionne des Pods dans un namespace et autorise des flux en L3/L4, c'est-à-dire par adresse, protocole et port. Dès qu'une politique sélectionne un Pod pour une direction, `Ingress` ou `Egress`, ce Pod devient isolé dans cette direction : seul ce qui est explicitement autorisé passe. Une politique qui ne sélectionne aucun Pod n'a aucun effet. La sémantique est **additive** et directionnelle : plusieurs politiques qui sélectionnent le même Pod s'unionnent, et l'ordre de création n'a aucune importance. Il n'existe pas de règle `DENY` prioritaire dans l'API standard.

Conséquence pratique : ajouter une politique plus permissive ne rétablit pas le trafic si une autre politique isole déjà le Pod dans une direction où elle n'autorise rien. Pour déboguer, listez toutes les politiques du namespace et vérifiez celles qui sélectionnent le Pod, pas seulement celle que vous venez d'écrire. Un `policyTypes: [Egress]` sans section `egress` refuse tout le sortant. Le **default-deny** classique s'écrit avec `podSelector: {}` et `policyTypes: [Ingress, Egress]` : il isole tous les Pods du namespace, puis il faut rouvrir explicitement les flux utiles, y compris le DNS.

Les sélecteurs demandent une lecture logique précise. Plusieurs éléments d'une liste `from` ou `to` sont reliés par un **OU** ; dans un même élément, un `namespaceSelector` et un `podSelector` sont reliés par un **ET**. Un `namespaceSelector: {}` vide désigne tous les namespaces ; un `podSelector: {}` vide désigne tous les Pods du namespace courant s'il n'est pas accompagné d'un namespaceSelector. Un `podSelector: {}` placé dans un namespaceSelector sélectionne tous les Pods des namespaces retenus. Confondre ET et OU ouvre ou ferme le mauvais périmètre.

L'exemple suivant illustre le raisonnement. Un Pod `front` du namespace `front` appelle `web` dans le namespace `app` sur TCP 8080. Une politique Ingress sur `web` autorise les Pods `app: front` du namespace `front` sur le port 8080, et une autre autorise `app: monitoring` sur 9100. Les deux politiques s'additionnent : `web` accepte les deux familles de flux. Mais si un default-deny existe aussi sur `front`, il faut en plus autoriser l'Egress de `front` vers `web`. C'est un oubli fréquent : on rouvre l'entrée du serveur et on oublie que le client est lui aussi isolé en sortie. La réponse d'une connexion établie est généralement autorisée par conntrack, mais ce caractère stateful dépend du CNI et du mode ; testez une nouvelle connexion.

Le DNS est le second piège classique. CoreDNS écoute en UDP et TCP 53 ; les réponses volumineuses peuvent basculer en TCP. Un Egress qui n'autorise pas les deux protocoles casse la résolution, souvent avec un délai car le cache client fonctionne encore quelques secondes. Autorisez le port 53 vers le namespace `kube-system` et les Pods `k8s-app: kube-dns`, ou vers le cache local, plutôt que vers `0.0.0.0/0` qui ouvrirait aussi le DNS externe. Pensez aux probes de kubelet : elles arrivent de l'IP du nœud, pas d'un Pod, et peuvent être bloquées par un default-deny selon le CNI. Un `ipBlock` s'applique aux adresses après NAT pour le trafic externe : une source peut apparaître avec l'IP du LoadBalancer ou du nœud, pas celle du client.

Last but not least, l'objet NetworkPolicy est une **intention**. C'est le CNI qui la traduit en règles dans le datapath. Un CNI qui ignore les NetworkPolicy accepte l'objet sans filtrer un paquet ; certains CRD exigent un mode eBPF ou un proxy L7. Vérifiez le support réel, les logs et le comportement sur un flux autorisé et sur un flux voisin qui doit rester fermé.

### Au-delà de NetworkPolicy : AdminNetworkPolicy et L7

La NetworkPolicy standard reste limitée au namespace et aux couches L3/L4. Des CRD étendent le modèle. Les plus structurantes sont **AdminNetworkPolicy** et **BaselineAdminNetworkPolicy** : des politiques de niveau cluster, écrites par l'administrateur, évaluées avant les NetworkPolicy applicatives. Leur but est organisationnel : une équipe applicative ne doit pas pouvoir annuler une règle globale de sécurité en créant une politique plus permissive. Les actions sont `Allow`, `Deny` et `Pass` ; une règle `Deny` l'emporte sur les autorisations applicatives, tandis que `Pass` laisse la main aux politiques suivantes. La Baseline fournit un filet de sécurité par défaut. Leur disponibilité dépend de la version des CRD et du support du CNI : vérifiez avec `kubectl get crd | grep policy.networking.k8s.io` et testez un flux réel.

Les politiques **L7** vont plus loin en inspectant HTTP, gRPC, DNS ou des noms de domaine. Avec Cilium, une `CiliumNetworkPolicy` peut filtrer une méthode HTTP, un chemin ou un en-tête ; avec Calico ou Antrea, des variantes existent selon l'édition. Techniquement, le datapath L3/L4 redirige le flux vers un proxy Envoy intégré qui analyse la requête. Cette capacité exige que le proxy L7 soit activé et que le trafic soit lisible : un TLS de bout en bout non terminé ne peut pas être inspecté en L7. Les règles par FQDN s'appuient sur le proxy DNS : le CNI observe la résolution et autorise temporairement les IP correspondantes. Une nouvelle IP peut être bloquée le temps du cache, ou une ancienne IP rester autorisée après expiration. Ce n'est pas un filtrage magique au niveau du paquet.

La méthode de test d'une politique tient en cinq gestes. Identifiez les labels exacts du client et du serveur, le namespace et le port réel. Testez avec et sans politique, puis en ajoutant ou retirant une règle. Exécutez le test depuis un Pod représentatif, pas depuis votre poste. Vérifiez le DNS séparément. Contrôlez aussi le flux de retour et les probes. Un test réussi doit inclure un cas positif et un cas négatif : démontrer que le flux autorisé passe ne prouve pas que le voisin reste fermé.

### Chiffrement au niveau nœud et Pod

Le chiffrement protège la confidentialité et l'intégrité en transit, mais ne remplace ni l'authentification des charges ni l'autorisation. Quatre couches se complètent. Le chiffrement de lien ou de nœud, avec **WireGuard** ou **IPsec**, protège tous les paquets entre nœuds, y compris le trafic Pod-à-Pod encapsulé. Le transport applicatif, avec TLS ou mTLS, protège le contenu de bout en bout. Un maillage comme Istio ou Linkerd automatise mTLS et l'identité. Le chiffrement de volume protège les données au repos, pas le trafic.

WireGuard échange des clés statiques par paire de nœuds et chiffre chaque paquet avec un numéro de séquence ; IPsec peut fonctionner en mode tunnel ou transport avec IKE, au prix d'une configuration de SAs, de clés et d'algorithmes. Dans les deux cas, l'encapsulation ajoute un en-tête, réduit la MTU et consomme du CPU. La rotation des clés fait partie de l'exploitation : un nœud compromis détient les clés et peut déchiffrer le trafic qui le traverse. Le chiffrement de nœud ne protège ni le trafic entre deux Pods du même nœud, ni le trafic sortant sans TLS, ni les journaux applicatifs.

Le modèle de menace est clair : WireGuard ou IPsec empêchent l'écoute passive sur le réseau physique, mais n'arrêtent ni un nœud compromis, ni une erreur d'autorisation entre charges légitimes, ni une fuite de données applicatives. C'est le rôle de mTLS, de SPIFFE et des politiques d'autorisation. Dans les CNI, Cilium expose un mode WireGuard ou IPsec et Calico propose WireGuard via Felix ou IPsec. Vérifiez `wg show`, les interfaces, l'état `xfrm` ou les commandes du CNI, puis contrôlez la MTU.

### TLS pour Gateway API

Gateway API sépare le certificat de la route. Un listener HTTPS référence un Secret TLS contenant `tls.crt` et `tls.key`, et le contrôleur charge ce certificat dans son datapath. En production, cert-manager émet et renouvelle les certificats ; sinon, le Secret doit être renouvelé manuellement.

Le trajet d'une connexion HTTPS aide à localiser les pannes. Le client résout le nom vers l'adresse du Gateway, ouvre une connexion TCP sur 443 et envoie un `ClientHello` avec le SNI, par exemple `web.example.com`. Le proxy choisit le listener correspondant, présente le certificat et termine la poignée TLS. Il ne peut router sur le `Host` ou le chemin HTTP qu'après avoir déchiffré la requête. Si aucun listener ne correspond au SNI, le client reçoit le certificat par défaut ou une erreur de handshake. Si le certificat ne contient pas le nom demandé dans ses **SAN** (Subject Alternative Names), le client échoue avant même d'envoyer la requête HTTP. Le Secret doit être dans le namespace du Gateway, sinon le listener reste en `InvalidCertificateRef`.

Deux modes de TLS existent. En **terminaison**, le Gateway présente son certificat, lit le L7 et peut router par chemin ou en-tête ; la clé privée est chargée dans le proxy. En **passthrough**, le listener est en protocole TLS avec `tls.mode: Passthrough` ; le proxy ne voit que le SNI, route éventuellement avec `TLSRoute`, et le certificat présenté au client est celui du backend. La clé ne quitte pas le backend, ce qui peut être exigé par conformité, mais il n'y a ni routage par chemin ni filtre HTTP. Quel que soit le mode, terminer TLS au Gateway ne chiffre pas forcément Gateway vers Pod : pour vérifier le certificat backend et chiffrer ce segment, il faut une `BackendTLSPolicy` avec le nom de serveur et la CA.

Les pièges TLS sont nombreux mais vérifiables. Un certificat expiré est une panne de « réseau » classique : contrôlez `notBefore` et `notAfter` avec `openssl s_client`, la chaîne complète et les SAN. Un intermédiaire manquant donne une erreur de chaîne même si le feuillet est valide. Un `curl -k` masque précisément le problème à ne pas masquer ; préférez `curl --resolve web.example.com:443:<ip-gw> https://web.example.com/` pour isoler DNS, TLS et routage. Une redirection HTTP vers HTTPS sans certificat valide peut aussi masquer la cause réelle : testez les deux schémas.

### Identité des charges : SPIFFE/SPIRE, mTLS et autorisation

Les certificats de charge donnent une identité forte, renouvelable et de courte durée, indépendante des IPs et des noms. **SPIFFE** définit le modèle : un identifiant `spiffe://<trust-domain>/<path>` et un document X.509-SVID ou JWT-SVID. **SPIRE** est une implémentation : un serveur qui joue le rôle de CA et de registre, et des agents sur chaque nœud qui attestent les charges et délivrent les SVID. Les sélecteurs ressemblent à `k8s:ns:app`, `k8s:sa:web` ou un label de Pod. Le serveur ne signe que les identités enregistrées ; l'agent expose une Workload API locale, souvent un socket monté dans le Pod, et renouvelle les SVID avant expiration.

Le déroulement précis éclaire les pannes. Au démarrage, l'agent s'atteste auprès du serveur avec une preuve de nœud, puis ouvre la Workload API. Un Pod qui monte le socket appelle l'API et présente ses sélecteurs ; l'agent vérifie qu'ils correspondent à une entrée de registre et émet un SVID avec une durée de vie courte. L'application ou un sidecar le recharge et l'utilise pour mTLS. Un label manquant donne « no identity issued » ; un socket inaccessible ou des permissions trop strictes bloquent l'application ; un trust domain incohérent entre émetteur et vérificateur fait échouer la validation. Le SVID porte l'identité dans le SAN URI, ce qui permet d'autoriser une identité plutôt qu'une IP. Mais un SVID ne prouve que l'identité : il ne dit pas ce que la charge a le droit de faire.

**mTLS** (TLS mutuel) signifie que chaque côté vérifie le certificat de l'autre. Une erreur classique est un client qui présente un certificat valide mais dont l'identité n'est pas autorisée : mauvaise ServiceAccount, mauvais trust domain, SAN absent. Lisez les logs du proxy et la politique d'autorisation, pas seulement le certificat.

Trois couches doivent être distinguées. L'**authentification** répond à « qui parle » : mTLS, SPIFFE, JWT/OIDC, jeton de ServiceAccount. L'**autorisation** répond à « que peut-elle faire » : politiques L7 comme Istio `AuthorizationPolicy`, règles Cilium L7, OPA/Kyverno, et RBAC pour l'API Kubernetes. L'**audit** enregistre qui a fait quoi. Un jeton de ServiceAccount projeté sert à l'API Kubernetes ou à un service qui accepte cet émetteur ; le **RBAC** contrôle les appels à l'API, pas le trafic Pod-à-Pod. Un Pod peut donc respecter parfaitement une NetworkPolicy tout en ayant un ServiceAccount trop permissif, ou l'inverse. Ne montez pas de jetons inutiles (`automountServiceAccountToken: false`) et limitez les audiences et les durées.

Avec Istio, une `AuthorizationPolicy` s'applique après l'authentification mTLS. Les `principals` désignent l'identité SPIFFE du maillage, par exemple `cluster.local/ns/front/sa/front`, pas une IP. La règle peut restreindre la méthode HTTP, le chemin ou l'audience. La sémantique est additive : dès qu'une politique `ALLOW` s'applique à une charge, toute requête qui ne correspond à aucune règle est refusée ; les politiques `DENY` s'évaluent avant. Le mode mTLS `STRICT` garantit que toute connexion entrante est chiffrée, mais il ne crée aucune règle d'autorisation : il faut encore restreindre les identités.

**Vérifier la chaîne de sécurité.** Avant de modifier une politique, répondez à quatre questions : quel Pod est sélectionné, quelle direction est isolée, quel pair et quel port sont autorisés, et le CNI applique-t-il réellement l'objet ? Après la modification, testez un flux nouvellement ouvert et un flux voisin qui doit rester fermé. Pour TLS, contrôlez le Secret, le listener, le SAN, la chaîne et la date, puis testez avec le bon SNI et le bon `Host`. Pour l'identité, vérifiez le socket monté, les sélecteurs, le renouvellement du certificat et l'identité citée par la politique d'autorisation. Une preuve utile combine un test depuis un Pod, les logs CNI, `openssl s_client` et `kubectl auth can-i`.

## 5. L'application

**Objectifs du chapitre**

- mettre en place un modèle deny-by-default, exposer en HTTPS, chiffrer les communications et vérifier l'identité.

**Mise en pratique guidée**

- **4.7 TP 4 : Zéro confiance, TLS et identité de charge** — mettre en place un modèle deny-by-default, exposer en HTTPS, chiffrer les communications et vérifier l'identité.
  - Étapes : Partie A : NetworkPolicy · Partie B : TLS et Gateway · Partie C : mTLS et identité · Critères de réussite

## 6. La vérification

1. Que se passe-t-il dès qu'une NetworkPolicy sélectionne un Pod en Ingress sans règle `ingress` ?
2. Pourquoi un `namespaceSelector: {}` combiné à un `podSelector: {}` n'a-t-il pas la même portée qu'un `podSelector: {}` seul ?
3. Une politique d'egress autorise `port: 53` en UDP seulement. Quel scénario casse et comment le corriger ?
4. Pourquoi WireGuard entre nœuds ne protège-t-il pas le trafic entre deux Pods du même nœud ? Comment couvrir ce cas ?
5. Que vérifiez-vous quand un listener Gateway HTTPS est en `InvalidCertificateRef` ?
6. Quelle est la différence entre une `AuthorizationPolicy` Istio et une NetworkPolicy Kubernetes ?
7. Comment un ServiceAccount de Pod peut-il être utilisé pour s'authentifier auprès d'un service externe sans partager de secret statique ?

<details>
<summary>Réponses</summary>

1. Le Pod devient isolé pour l'Ingress : tout trafic entrant est refusé, y compris depuis son namespace, sauf si une autre politique l'autorise.
2. `namespaceSelector: {}` sélectionne tous les namespaces ; combiné à `podSelector: {}`, il autorise tous les Pods de tous les namespaces. `podSelector: {}` seul limite aux Pods du namespace de la politique.
3. Les réponses DNS dépassant la taille UDP peuvent basculer en TCP, et certains résolveurs ou clients essaient TCP ; la résolution échoue ou est lente. Autorisez UDP et TCP sur 53, et vérifiez les serveurs/search.
4. WireGuard de nœud chiffre les paquets qui traversent l'interface WireGuard entre nœuds ; le trafic local entre Pods d'un même nœud passe par le bridge/veth et n'emprunte pas ce tunnel. Pour le couvrir : chiffrement de Pod à Pod (mTLS applicatif, maillage, IPsec en mode transport si supporté, ou chiffrement de la charge applicative).
5. L'existence du Secret dans le bon namespace, les clés `tls.crt`/`tls.key`, la validité et le SAN du certificat, les droits du contrôleur, et si le contrôleur accepte ce Secret (référence autorisée).
6. NetworkPolicy opère en L3/L4 sur des IP/ports/labels de Pods et ne voit pas HTTP. `AuthorizationPolicy` opère en L7 sur l'identité mTLS et les attributs de requête (méthode, chemin, en-têtes, JWT), après authentification par le maillage.
7. Par jetons projetés à audience et durée de vie courtes (OIDC federation) : le service externe fait confiance à l'émetteur Kubernetes pour l'audience donnée, le Pod présente le jeton, sans secret statique partagé.
</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
**Durée** : 7 h · **Objectif** : appliquer le moindre privilège réseau, chiffrer les communications, sécuriser Gateway API avec TLS et mettre en place l'identité des charges.
**Prérequis** : modules 1 à 3, TLS/PKI, notions de mTLS et OIDC.

## 4.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> **Ce qu'il faut déjà maîtriser** : modules 1 à 3, TCP/UDP, notions de PKI (CA, certificat, SAN, chaîne de confiance), TLS, HTTP et le principe d'identité/authentification/autorisation.
>
> | Terme | Définition précise | Piège / confusion fréquente |
> |---|---|---|
> | **NetworkPolicy** | Objet L3/L4 sélectionnant des Pods et autorisant certains flux ingress/egress | C'est une intention : le CNI doit l'implémenter ; un objet accepté ne filtre pas forcément |
> | **Isolation par direction** | Dès qu'une politique sélectionne un Pod pour `Ingress` (ou `Egress`), tout le reste est refusé dans cette direction | Une politique ayant `policyTypes: [Egress]` sans règles refuse tout le sortant |
> | **Additivité** | Plusieurs politiques sélectionnant le même Pod s'unionnent ; l'ordre de création n'importe pas | Il n'existe pas de `deny` prioritaire en NetworkPolicy standard |
> | **ET / OU** | Plusieurs éléments d'une liste `from`/`to` = OU ; `namespaceSelector` + `podSelector` dans un même élément = ET | Confondre les deux ouvre ou ferme le mauvais namespace |
> | **podSelector / namespaceSelector** | Sélection par labels de Pods, respectivement de namespaces | `podSelector: {}` dans un `namespaceSelector` cible tous les Pods de ces namespaces |
> | **ipBlock** | Plage CIDR source/destination, avec `except` optionnel | Pour le trafic externe, les IP peuvent être vues après NAT ; ne raisonnez pas sur l'IP du client |
> | **AdminNetworkPolicy / BaselineAdminNetworkPolicy** | Politiques cluster-wide évaluées avant les NetworkPolicy applicatives (`Allow`, `Deny`, `Pass`) | Support dépendant du CNI et des CRD ; ne supposez pas la priorité sans tester |
> | **Politique L7** | Règle sur méthode HTTP, chemin, en-tête, gRPC ou FQDN (Cilium, maillage) | Nécessite un proxy ou un terminaison L7 ; elle ne lit pas du TLS non terminé |
> | **Chiffrement de nœud** | Tunnel WireGuard/IPsec entre nœuds protégeant les paquets Pod-à-Pod inter-nœuds | Ne couvre ni le trafic intra-nœud ni l'identité applicative |
> | **mTLS** | TLS mutuel : chaque côté vérifie le certificat de l'autre | mTLS sans politique d'autorisation ne définit pas qui a le droit de faire quoi |
> | **PKI / CA / SAN** | Autorité de certification, chaîne de confiance, noms couverts par le certificat | Un certificat valide au mauvais nom échoue côté client ; un SAN absent n'est pas négociable |
> | **Terminaison / passthrough TLS** | Terminaison : le proxy présente le certificat et lit le L7 ; passthrough : il relaie le TLS et ne voit que le SNI | En passthrough, le certificat présenté est celui du backend |
> | **BackendTLSPolicy** | Politique qui impose au proxy de vérifier TLS/le nom du backend | Sans elle, Gateway→backend peut être en clair ou TLS non vérifié |
> | **SPIFFE / SPIRE** | Identité de charge `spiffe://trust-domain/path`, SVID X.509/JWT ; SPIRE émet et renouvelle ces identités | Un SVID prouve l'identité, pas l'autorisation ; sélecteurs et trust domain doivent correspondre |
> | **Authentification / autorisation** | AuthN = qui parle ; AuthZ = ce qu'il peut faire | mTLS/SPIFFE = AuthN ; NetworkPolicy/AuthZPolicy/RBAC = AuthZ |
> | **RBAC / ServiceAccount** | Identité d'un Pod pour l'API Kubernetes, avec permissions RBAC | RBAC ne contrôle pas le trafic Pod-à-Pod ; NetworkPolicy ne contrôle pas l'API |
>
> **Analogie de départ** : une NetworkPolicy est une liste d'invités par porte (entrée/sortie), appliquée par le videur (CNI). Le chiffrement de nœud est un tunnel blindé entre immeubles ; le mTLS est un badge vérifié dans les deux sens ; SPIFFE est l'identité portée par ce badge ; l'autorisation L7 est le règles internes qui disent quels couloirs un badge peut emprunter.
>
> **Règle de lecture** : avant de modifier une politique, répondez à quatre questions : *quel Pod est sélectionné*, *quelle direction est isolée*, *quel pair et quel port sont autorisés*, *le CNI applique-t-il réellement cet objet* ? Puis testez un flux nouvellement ouvert **et** un flux voisin qui doit rester fermé.

La sécurité réseau Kubernetes part d'un principe : **deny par défaut, autoriser explicitement**. Une **NetworkPolicy** sélectionne des Pods et définit ce qui peut entrer ou sortir en L3/L4. Dès qu'une politique sélectionne un Pod dans une direction, tout le reste est refusé dans cette direction ; plusieurs politiques qui sélectionnent le même Pod s'additionnent (union des règles), et l'ordre de création n'a aucune importance. Les sélecteurs `podSelector`, `namespaceSelector` et `ipBlock` se combinent avec des règles booléennes qu'il faut lire attentivement : plusieurs éléments d'une liste sont en OU, mais deux sélecteurs dans un même élément sont en ET.

L'objet NetworkPolicy n'est qu'une **intention** : ce sont les contrôleurs du CNI (Calico, Cilium, Antrea, etc.) qui traduisent les politiques en règles dans le datapath (eBPF, iptables/nftables). Un CNI qui ignore les NetworkPolicy peut afficher des objets sans filtrer aucun paquet. Les politiques s'appliquent au trafic des Pods, pas automatiquement aux nœuds, aux Services ou au trafic hors cluster ; les politiques d'administration (AdminNetworkPolicy, CiliumNetworkPolicy) et les politiques d'egress complètent le modèle.

La **confidentialité** du transport ne remplace pas l'identité ni l'autorisation. IPsec ou WireGuard chiffrent le lien entre nœuds ou Pods, mTLS/SPIFFE authentifient les charges et permettent des politiques par identité, et TLS sur la Gateway protège l'exposition externe. L'authentification et l'autorisation des charges (ServiceAccounts, jetons, mTLS, autorisation L7) sont des couches distinctes. Le module montre comment tester à la fois ce qui est autorisé et ce qui est refusé, et comment éviter les pièges de sélecteurs, de DNS ou d'IP de Service.

## 4.1 NetworkPolicy : le modèle et ses pièges

Une `NetworkPolicy` s'applique aux Pods **sélectionnés** dans son namespace. Dès qu'une politique sélectionne un Pod pour une direction (Ingress ou Egress), ce Pod devient **isolé** pour cette direction : seul le trafic explicitement autorisé passe. Une politique qui ne sélectionne aucun Pod n'a aucun effet.

Le modèle est volontairement additif et directionnel. Il n'existe pas de politique « DENY » prioritaire dans l'API standard : une politique isole, puis toutes les politiques qui sélectionnent le Pod ajoutent des autorisations. Un Pod peut donc être sélectionné par deux politiques, l'une autorisant les frontends sur 8080 et l'autre la supervision sur 9100, sans qu'aucune n'annule l'autre. En revanche, une politique qui sélectionne le Pod en Ingress avec une liste `ingress` vide isole complètement ce Pod en entrée : c'est le `default-deny` par sélection. Cette sémantique surprend souvent : ajouter une politique plus permissive ne restaure pas le trafic si une autre politique isole déjà le Pod dans une direction où elle n'autorise rien. Pour un débogage, listez **toutes** les politiques du namespace et vérifiez celles qui sélectionnent le Pod, pas seulement celle que vous venez de créer. Le modèle ne connaît ni les noms DNS ni les Services : il raisonne sur des labels de Pods, des namespaces et des blocs d'IP. Enfin, l'application est déléguée au CNI : kube-apiserver accepte toujours l'objet, même si le CNI ne l'implémente pas ou l'implémente partiellement. Vérifiez donc le support réel de votre CNI et ses logs avant de conclure qu'une politique a produit un effet.

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny
  namespace: app
spec:
  podSelector: {}
  policyTypes: [Ingress, Egress]
```

Ce `default-deny` isole tous les Pods du namespace pour les deux directions. Il faut ensuite autoriser explicitement, y compris le **DNS**.

### Ingress et Egress

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: web-allow-front
  namespace: app
spec:
  podSelector:
    matchLabels: { app: web }
  policyTypes: [Ingress]
  ingress:
  - from:
    - namespaceSelector:
        matchLabels: { kubernetes.io/metadata.name: front }
      podSelector:
        matchLabels: { app: front }
    ports:
    - protocol: TCP
      port: 8080
  - from:
    - podSelector:
        matchLabels: { app: monitoring }
    ports:
    - protocol: TCP
      port: 9100
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: egress-dns-external
  namespace: app
spec:
  podSelector:
    matchLabels: { app: web }
  policyTypes: [Egress]
  egress:
  - to:
    - namespaceSelector:
        matchLabels: { kubernetes.io/metadata.name: kube-system }
      podSelector:
        matchLabels: { k8s-app: kube-dns }
    ports:
    - { protocol: UDP, port: 53 }
    - { protocol: TCP, port: 53 }
  - to:
    - ipBlock:
        cidr: 203.0.113.0/24
    ports:
    - { protocol: TCP, port: 443 }
```

Points clés :

- `from`/`to` sont des listes de pairs ; une entrée de `ingress`/`egress` est un **OU** de pairs et une liste de ports (ET/OU logique à maîtriser : chaque élément de `from`/`to` est un OU).
- Un `namespaceSelector` vide (`{}`) sélectionne **tous** les namespaces ; un `podSelector` vide sélectionne tous les Pods de ce namespace (et, avec `namespaceSelector`, de tous les namespaces sélectionnés). `podSelector: {}` sans `namespaceSelector` = tous les Pods du namespace de la politique.
- `ipBlock` s'applique aux IP source/destination **après** NAT pour le trafic externe, et ne peut pas exprimer de règles sur les IP internes des Pods de façon fiable dans certains CNI. `except` exclut des sous-réseaux.
- Une politique ne peut pas cibler un Service ; elle cible des IP de Pods. Un nom DNS ou un Service n'est pas un pair valide.
- `policyTypes` omis est déduit : `Ingress` si `ingress` est présent, `Egress` si `egress` est présent. Si `policyTypes` contient `Egress` sans section `egress`, tout le trafic sortant est refusé.

### Ce qui se passe réellement sur un flux

Prenons un Pod `front` du namespace `front` qui appelle `web` dans `app` sur TCP 8080. Le paquet quitte `front` avec source Pod/port aléatoire et destination IP du Pod `web`/8080. Le nœud du Pod `web` (ou le datapath du CNI) évalue les politiques Ingress qui sélectionnent `web` : si au moins une existe, il cherche une règle autorisant ce couple source/destination/port. La règle `web-allow-front` correspond car `namespaceSelector` cible `kubernetes.io/metadata.name: front` et `podSelector` cible `app: front`, et le port 8080 est autorisé. Si le CNI évalue aussi l'Egress du client, il vérifie de la même façon qu'une politique sortante n'interdit pas ce flux ; avec le default-deny complet, il faudrait donc autoriser l'Egress de `front` vers `web` en plus de l'Ingress de `web`. C'est un piège fréquent : on autorise l'ingress et on oublie que le client est lui aussi isolé en sortie. La réponse de `web` vers `front` est généralement autorisée par le suivi de connexion du datapath (conntrack) parce qu'elle appartient à une connexion établie ; les politiques ne réévaluent pas chaque paquet retour comme une nouvelle connexion. Cette statefulness varie toutefois selon le CNI et le mode L7 : en cas de doute, testez une nouvelle connexion et lisez les journaux de politique du CNI. Un autre point pratique concerne les probes kubelet : elles arrivent depuis l'IP du nœud, pas depuis un Pod. Selon le CNI, une politique `default-deny` peut les bloquer et rendre le Pod `NotReady` ; il faut alors autoriser l'IP du nœud ou vérifier que le CNI exempte les probes. Enfin, `ipBlock` s'applique aux adresses après NAT pour le trafic externe : une source externe peut apparaître avec l'IP du LoadBalancer ou du nœud, pas celle du client.

### Le DNS et les règles implicites

Le DNS cluster utilise généralement UDP et TCP 53 vers CoreDNS. Une politique d'egress qui n'autorise pas les deux peut casser la résolution. Les réponses UDP volumineuses peuvent basculer en TCP ; autorisez les deux protocoles. De même, si les nœuds ou les sondes kubelet doivent joindre les Pods, vérifiez l'effet des politiques sur les probes (`kubelet` vient de l'IP du nœud, souvent dans `ipBlock`) : selon le CNI, les probes peuvent être exemptées ou pas.

Un scénario classique après un `default-deny` est le suivant : le Pod continue de résoudre `web` pendant quelques secondes grâce au cache DNS du client ou de NodeLocal, puis les nouvelles résolutions échouent ; `curl` affiche `Could not resolve host`. Si vous testez avec l'IP, le flux fonctionne peut-être, mais l'Egress est lui aussi isolé et bloque la connexion vers le Pod. La correction consiste à autoriser explicitement l'Egress DNS vers le namespace `kube-system` et les pods `k8s-app: kube-dns` (ou le cache local), sur UDP et TCP 53, puis l'Egress applicatif vers le Service ou les Pods cibles. Ne vous contentez pas d'autoriser le port 53 vers `0.0.0.0/0` : cela ouvre aussi le DNS externe. Vérifiez la résolution avec `getent hosts` et l'accès applicatif avec la nouvelle connexion dans le même test.

### La sémantique du refus

- **Défaut** : tout est autorisé.
- **Isolation** : dès qu'une politique sélectionne le Pod pour une direction, tout le reste est refusé.
- **Ajout** : les politiques s'additionnent ; une seconde politique ne « surcharge » pas la première, elle ajoute des autorisations.
- **Ports** : un port numérique ou nommé (`port: http`, le nom du port du **conteneur**) ; pas de port `0` magique.
- **Fin de vie d'une connexion** : selon le datapath, une connexion établie avant la politique peut continuer ou être coupée ; testez avec une nouvelle connexion.

## 4.2 Au-delà de NetworkPolicy : AdminNetworkPolicy et politiques L7

NetworkPolicy standard reste L3/L4 et au namespace. Des CRD étendent :

- **AdminNetworkPolicy / BaselineAdminNetworkPolicy** (Kubernetes Network Policy API, selon version) : politiques de niveau cluster par administrateur, prioritaires sur les NetworkPolicy, utiles pour imposer des règles de base que les applications ne peuvent pas contourner. Vérifiez les CRD et le support du CNI (`kubectl get crd | grep policy.networking.k8s.io`).
- **CiliumNetworkPolicy** : L7 (HTTP, gRPC, DNS), identités de sécurité (labels), règles cluster-wide (`CiliumClusterwideNetworkPolicy`), déni DNS, règles par FQDN. Attention : les règles DNS/FQDN nécessitent le proxy DNS et une gestion de cache ; une résolution changer d'IP peut ouvrir/fermer des flux.
- **Calico NetworkPolicy** : ordre, actions allow/deny/log, règles globales, règles basées sur les services applicatifs (selon édition), étiquettes.
- **Antrea NetworkPolicy** : règles L7, priorité, `ClusterNetworkPolicy`.

Les politiques d'administration répondent à un problème organisationnel : une équipe applicative ne doit pas pouvoir annuler une règle globale de sécurité en créant une NetworkPolicy plus permissive. `AdminNetworkPolicy` s'évalue avant les NetworkPolicy avec des actions `Allow`, `Deny` et `Pass` ; une règle `Deny` l'emporte sur les autorisations applicatives, et `Pass` laisse la main aux politiques suivantes. `BaselineAdminNetworkPolicy` fournit un filet de sécurité par défaut, généralement en refusant ce qui n'a été autorisé nulle part. Ces objets sont cluster-wide et écrits par les administrateurs ; leur prise en charge dépend du CNI et de la version des CRD, d'où l'intérêt de vérifier `kubectl get crd | grep policy.networking.k8s.io` et de tester réellement un flux. Avec Cilium, les règles L7 sont implémentées en redirigeant le trafic vers un proxy Envoy intégré : les couches L3/L4 sont évaluées dans le datapath, puis les requêtes HTTP/gRPC sont analysées par le proxy selon la méthode, le chemin ou les en-têtes. Cette capacité n'existe que si le proxy L7 est activé et si le trafic est en clair ou terminé par un proxy capable de lire le protocole ; du TLS de bout en bout non terminé ne peut pas être inspecté L7, sauf terminaison. Les règles par FQDN fonctionnent via le proxy DNS : Cilium observe la résolution et autorise les IP correspondantes pendant une durée de cache, ce qui explique les cas où un nom résout vers une nouvelle IP et où le flux est temporairement bloqué ou, à l'inverse, une IP ancienne reste autorisée jusqu'à expiration. Ce n'est pas un filtrage magique au niveau du paquet.

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: api-allow-get
  namespace: app
spec:
  endpointSelector:
    matchLabels: { app: api }
  ingress:
  - fromEndpoints:
    - matchLabels: { app: front }
    toPorts:
    - ports: [{ port: "8080", protocol: TCP }]
      rules:
        http:
        - method: GET
          path: "/api/v1/.*"
```

> **À l'examen**
> Ne confondez pas « la politique est appliquée par le CNI » et « la politique est créée ». Vérifiez que le CNI supporte l'objet (certains ignorent les CRD, d'autres exigent un mode eBPF) et lisez les événements/status. Une NetworkPolicy standard non supportée est acceptée par l'API mais n'a aucun effet : c'est un piège classique.

### Méthode de test d'une politique

1. Identifiez les labels exacts du client et du serveur (`--show-labels`), le namespace et le port réel.
2. Testez avec et sans politique, puis retirez/ajoutez une règle.
3. Utilisez `kubectl exec` depuis un Pod représentatif, pas depuis votre poste (l'IP source n'est pas la même).
4. Vérifiez le DNS séparément : une panne DNS après application d'un default-deny est souvent un oubli de port 53.
5. Contrôlez aussi le retour (Egress du serveur pour les réponses d'une connexion établie) : dans le modèle stateful L3/L4, le retour d'une connexion autorisée est permis par le suivi de connexion ; les politiques L7 et certains datapaths peuvent être plus stricts.

## 4.3 Chiffrement au niveau nœud et Pod

### Pourquoi

Les politiques autorisent, mais le transport peut être écouté sur le réseau sous-jacent (cloud, datacenter, lien inter-sites). Le chiffrement protège la confidentialité et l'intégrité en transit ; il ne remplace ni l'authentification des charges ni l'autorisation.

### Couches de chiffrement

| Couche | Exemple | Ce qui est protégé | Ce qui ne l'est pas |
|---|---|---|---|
| **Lien/nœud** | WireGuard, IPsec (Calico, Cilium, Antrea), MACsec | Tous les paquets entre nœuds, y compris Pod-to-Pod | Trafic à l'intérieur du nœud, identité applicative, autorisation |
| **Transport applicatif** | TLS, mTLS entre charges | Contenu applicatif de bout en bout | Métadonnées réseau, disponibilité, autorisation |
| **Maillage** | Istio/Linkerd mTLS automatique | Identité de charge via certificats, chiffrement | Configuration, autorisation à définir, hors maillage |
| **Chiffrement de volume** | CSI/LUKS | Données au repos | Trafic |

Ces couches se complètent et ne se substituent pas. Le chiffrement de nœud (WireGuard ou IPsec) protège tout ce qui traverse le tunnel entre deux nœuds, y compris les paquets de Pods encapsulés : un attaquant qui capture sur le réseau physique voit des paquets chiffrés, sans savoir quels Pods communiquent ni quel protocole applicatif est utilisé. En revanche, il ne protège pas le trafic entre deux Pods du même nœud, qui reste dans le bridge ou le veth local, ni le trafic qui sort du cluster sans passer par un nœud chiffré (par exemple vers un service Internet sans TLS), ni les données au repos sur le disque. WireGuard fonctionne par échange de clés statiques par pair de nœuds et chiffre chaque paquet avec un numéro de séquence ; IPsec peut fonctionner en mode tunnel ou transport avec IKE, ce qui demande plus de configuration (SA, clés, algorithmes). Dans les deux cas, l'encapsulation ajoute un en-tête et réduit la MTU, et le chiffrement consomme du CPU proportionnellement au trafic. La rotation des clés et la distribution des clés publiques font partie de l'exploitation : une clé de nœud compromise permet de déchiffrer le trafic vers ce nœud. Enfin, l'observabilité réseau (captures, logs de flux) peut voir les métadonnées avant chiffrement ou après déchiffrement sur le nœud ; le chiffrement de nœud ne rend pas les journaux applicatifs confidentiels.

### WireGuard/IPsec dans les CNI

Cilium propose `encryption.enabled` avec `encryption.type: wireguard` ou `ipsec` (selon version/plateforme). Calico propose WireGuard (`felixconfiguration`: `wireguardEnabled`, `wireguardEnabledV6`) ou IPsec. Vérifiez l'état et les interfaces :

```bash
# WireGuard côté nœud
sudo wg show
ip -br link show type wireguard
sudo ip xfrm state | head
# Cilium
kubectl -n kube-system exec ds/cilium -- cilium status | grep -i encryption
kubectl -n kube-system get cm cilium-config -o yaml | grep -iE 'encrypt|wireguard|ipsec'
# Calico
kubectl get felixconfiguration default -o yaml | grep -iE 'wireguard|ipsec|encryption'
kubectl -n kube-system get ds calico-node -o yaml | grep -i wireguard
```

Points d'attention : MTU réduite (module 1), compatibilité noyau, performances CPU, clés et rotation, trafic entre Pods du même nœud (souvent non chiffré par WireGuard de nœud), trafic vers l'extérieur du cluster (à chiffrer au niveau applicatif/TLS), et journaux/observabilité qui peuvent voir le trafic avant chiffrement.

### Se souvenir du modèle de menace

Le chiffrement de nœud empêche l'écoute passive sur le réseau physique. Il ne stoppe pas un nœud compromis (qui détient les clés), ni une erreur d'autorisation entre deux charges légitimes, ni une fuite de données applicatives. mTLS/SPIFFE y répondent en liant le certificat à l'identité de la charge.

## 4.4 TLS pour Gateway API

Gateway API sépare le certificat (Secret TLS) de la route. Un listener HTTPS référence un Secret contenant `tls.crt` et `tls.key` ; le contrôleur le charge dans son dataplane. En production, cert-manager émet et renouvelle les certificats ; sans lui, le Secret doit être créé et renouvelé manuellement.

Le trajet d'une connexion HTTPS est le suivant. Le client résout le nom du service vers l'adresse du Gateway, ouvre une connexion TCP vers le port 443, puis envoie un `ClientHello` avec le SNI (`web.example.com`). Le proxy du Gateway choisit le listener dont le nom d'hôte correspond, présente le certificat du Secret référencé et termine la poignée TLS. Il ne peut router sur le `Host` ou le chemin HTTP qu'après avoir déchiffré la requête. Si aucun listener ne correspond au SNI, le client peut recevoir le certificat par défaut ou une erreur de handshake ; si le certificat ne contient pas le nom demandé dans ses SAN, le client échoue avant même d'envoyer la requête. Le contrôleur surveille le Secret et recharge le certificat quand il change ; cert-manager renouvelle le Secret et le contrôleur met à jour le datapath, mais un cache ou un proxy peut conserver l'ancien certificat quelques instants. C'est pourquoi un renouvellement doit être testé avec `openssl s_client` et la date d'expiration, pas seulement par le statut du Certificate. Le Secret doit être dans le namespace du Gateway ; sinon le listener reste en `InvalidCertificateRef` ou en erreur de référence. Enfin, terminer TLS au Gateway expose le trafic en clair entre le Gateway et le Pod si ce dernier n'est pas aussi en TLS : pour une politique de bout en bout, ajoutez TLS côté backend et vérifiez le certificat avec `BackendTLSPolicy`.

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: secure-gw
  namespace: demo
spec:
  gatewayClassName: envoy-gateway
  listeners:
  - name: https
    protocol: HTTPS
    port: 443
    tls:
      mode: Terminate
      certificateRefs:
      - kind: Secret
        name: web-tls
    allowedRoutes:
      namespaces:
        from: Same
```

Pour le **TLS passthrough**, le listener est `protocol: TLS` et `tls.mode: Passthrough` ; le contrôleur ne déchiffre pas et ne peut pas router sur le SNI/path. Utilisez `TLSRoute` (selon CRD) pour router par SNI. Pour mTLS vers le backend, utilisez `BackendTLSPolicy` (selon version/contrôleur) qui indique le nom de serveur et la CA et vérifie le certificat du backend. Vérifiez la disponibilité de ces ressources :

En passthrough, le proxy ne voit que l'en-tête SNI du `ClientHello` (et parfois l'ALPN) tant que le chiffrement n'est pas terminé : il peut choisir un backend par SNI, mais pas par chemin HTTP, en-tête ou méthode. Le certificat présenté au client est celui du backend, pas celui du Gateway ; il doit donc être valide pour le nom demandé et le client doit faire confiance à sa chaîne. Le Gateway ne peut pas appliquer de filtre HTTP ni lire le contenu, ce qui limite l'observabilité L7 ; en contrepartie, la clé privée ne quitte pas le backend, ce qui peut être exigé par une politique de conformité. En mode `Terminate`, le Gateway présente son propre certificat et peut router en L7, mais la clé est chargée dans le proxy. `BackendTLSPolicy` ajoute une vérification du certificat backend : le proxy se comporte comme un client TLS et vérifie le SAN et la CA, ce qui permet de détecter un backend qui présente un certificat expiré ou d'un autre nom. Sans cette vérification, le Gateway peut terminer TLS côté client et parler en TLS non vérifié au backend, ce qui donne une fausse impression de sécurité de bout en bout.

```bash
kubectl get crd | grep -E 'backendtlspolicies|tlsroutes|grpcroutes'
kubectl -n demo get gateway secure-gw -o yaml | grep -A20 status
kubectl -n demo describe gateway secure-gw
# Vérifier le certificat servi
openssl s_client -connect <adresse-gw>:443 -servername web.example.com -showcerts </dev/null 2>/dev/null | openssl x509 -noout -subject -issuer -dates -ext subjectAltName
```

### Pièges TLS

- Le Secret doit être dans le **namespace du Gateway** (ou autorisé par un `ReferenceGrant` selon le contrôleur) et contenir les clés `tls.crt`/`tls.key` ; un Secret de mauvaise forme donne un listener `InvalidCertificateRef`.
- Le nom DNS demandé doit figurer dans les SAN du certificat ; sinon le client échoue même si le routage est bon.
- Les certificats expirés sont une panne de « réseau » classique en examen : vérifiez `notAfter`.
- Le listener doit être `Programmed` et la route attachée (`Accepted`), et le protocole backend correct (`appProtocol`, `BackendTLSPolicy`).
- Rediriger HTTP vers HTTPS sans certificat valide peut masquer le problème ; testez les deux schémas.

Pour lire la sortie de `openssl s_client`, regardez d'abord le sujet et l'émetteur : le sujet ou un SAN doit correspondre au nom demandé, et l'émetteur doit être une CA de confiance du client (système ou CA privée montée). Vérifiez `notBefore`/`notAfter` avec la date du jour, puis la chaîne complète (`-showcerts`) : un certificat intermédiaire manquant donne une erreur de chaîne même si le feuillet est valide. Le message `Verify return code` indique la raison exacte ; `verify error:num=20:unable to get local issuer certificate` pointe souvent une CA intermédiaire absente, tandis qu'une erreur de nom pointe les SAN. Côté serveur, si la poignée TLS n'aboutit pas, le client reçoit une erreur de handshake et le proxy peut ne rien journaliser côté HTTP : vérifiez les logs TLS du contrôleur et que le listener est bien `Programmed`. Un test avec `curl --resolve web.example.com:443:<ip-gw> https://web.example.com/` contourne le DNS et isole la couche TLS/routage ; ajouter `-k` masque précisément le problème de certificat à ne pas masquer.

## 4.5 Identité des charges : SPIFFE/SPIRE et mTLS

Les certificats de charges (workload identity) donnent une identité forte, renouvelable et courte durée à chaque charge, indépendante des IP et des noms. **SPIFFE** définit le modèle : un identifiant `spiffe://<trust-domain>/<path>` et un document X.509-SVID/JWT-SVID. **SPIRE** est l'implémentation : un serveur (CA, registre) et des agents sur chaque nœud attestent les charges (par sélecteur : Kubernetes namespace/service account/Pod labels) et délivrent les SVID.

### Modèle

```text
Pod → agent SPIRE (socket Workload API) → SVID X.509/JWT
Sélecteurs : k8s:ns:app, k8s:sa:web, k8s:pod-label:app=web
Trust domain : example.org
```

Le serveur SPIRE ne signe que les identités enregistrées ; l'agent vérifie l'attestation du nœud et expose la Workload API (volume monté ou Unix socket) aux Pods autorisés. Les SVID sont renouvelés automatiquement avant expiration.

Le déroulement est plus précis qu'il n'y paraît. Au démarrage, l'agent SPIRE sur chaque nœud s'atteste auprès du serveur avec une preuve (identité du nœud, join token ou attestation cloud) ; une fois accepté, il reçoit sa propre identité et ouvre la Workload API locale. Un Pod qui monte le socket appelle l'API et présente ses sélecteurs (namespace, ServiceAccount, labels de Pod) ; l'agent vérifie que ces sélecteurs correspondent à une entrée de registre, puis génère un SVID X.509 (certificat et clé) ou JWT, avec une durée de vie courte et un renouvellement automatique. L'application peut charger ce SVID et l'utiliser pour mTLS, ou un proxy sidecar le fait à sa place. Plusieurs points conditionnent le succès : le Pod doit pouvoir accéder au socket (volume monté, permissions), les sélecteurs doivent correspondre exactement (un label manquant donne « no identity issued »), et le trust domain doit être cohérent entre l'émetteur et le vérificateur. Le SVID porte l'identité `spiffe://<trust-domain>/<path>` dans le SAN URI ; une autorisation peut donc autoriser cette identité plutôt qu'une IP. La rotation est automatique, mais l'application doit recharger le certificat ou utiliser une bibliothèque qui le fait ; un fichier monté sans rechargement peut expirer en mémoire. Enfin, un SVID ne prouve que l'identité : il ne dit pas ce que la charge a le droit de faire, d'où la nécessité d'une politique d'autorisation séparée.

### Exemple de registration

```yaml
apiVersion: spire.spiffe.io/v1alpha1
kind: ClusterSPIFFEID
metadata:
  name: web
spec:
  spiffeIDTemplate: "spiffe://example.org/ns/{{ .PodMeta.Namespace }}/sa/{{ .PodSpec.ServiceAccountName }}"
  podSelector:
    matchLabels: { app: web }
  workloadSelectorTemplates:
  - "k8s:ns:app"
  - "k8s:sa:web"
```

Selon l'installation, ces objets sont fournis par le SPIFFE CSI driver ou par le contrôleur SPIRE. Vérifiez la présence du socket et l'identité vue par l'application :

```bash
kubectl -n spire get pods
kubectl get crd | grep -i spiffe
kubectl -n app exec deploy/web -- ls -l /run/spire/sockets 2>/dev/null
# Exemple avec spiffe-helper ou une app qui expose son SVID
openssl x509 -in /run/spiffe/certs/svid.pem -noout -subject -dates -ext subjectAltName 2>/dev/null
```

Les identités SPIFFE s'intègrent à Envoy/Istio, Linkerd, Cilium (mutual auth via mTLS), et aux applications via bibliothèques. Un maillage (Istio, Linkerd) fournit souvent son propre système de certificats et d'identités ; l'examen attend que vous sachiez **ce que fait mTLS** et comment vérifier la configuration, pas que vous déployiez SPIRE de zéro.

> **À l'examen**
> mTLS = authentification mutuelle : le client vérifie le serveur et le serveur vérifie le client. Une erreur classique est un client qui présente un certificat dont l'identité n'est pas autorisée par la politique (mauvaise ServiceAccount, mauvais trust domain, SAN absent). Lisez les logs du proxy et la politique d'autorisation.

## 4.6 Authentification et autorisation au niveau Pod

Trois couches complémentaires :

| Couche | Question | Outil |
|---|---|---|
| **Authentification** | Qui est la charge ? | mTLS, SPIFFE, JWT/OIDC, service account tokens |
| **Autorisation** | Que peut-elle faire ? | politiques d'autorisation L7 (Istio `AuthorizationPolicy`, Cilium L7, OPA/Kyverno), RBAC pour l'API Kubernetes |
| **Audit** | Qui a fait quoi ? | logs d'accès, audit Kubernetes, télémétrie L7 |

Ces trois questions se posent dans cet ordre, et il ne faut pas confondre les mécanismes. L'authentification réseau (mTLS, SPIFFE) dit « je suis le ServiceAccount `front` du namespace `front` » ; elle ne dit pas « j'ai le droit d'appeler `/api/v1/admin` ». L'autorisation L7 répond à la seconde question, en s'appuyant sur l'identité authentifiée et sur la requête (méthode, chemin, en-tête, audience). Un jeton JWT/OIDC peut aussi porter l'identité vers des services hors maillage, tandis qu'un jeton de ServiceAccount projeté est destiné à l'API Kubernetes ou à un service qui accepte cet émetteur. Le RBAC Kubernetes, lui, autorise les appels à l'API (créer un Pod, lire un Secret) et n'a aucun effet sur le trafic Pod-to-Pod. Un Pod peut donc être parfaitement conforme à une NetworkPolicy et pourtant avoir un ServiceAccount avec trop de droits RBAC, ou l'inverse. Le contrôle réseau ne remplace pas le moindre privilège de l'identité, et le moindre privilège RBAC ne remplace pas le contrôle réseau. Enfin, les politiques d'autorisation de type `ALLOW` sont généralement additives et activent un refus par défaut dès qu'elles s'appliquent à une charge : une requête qui ne correspond à aucune règle `ALLOW` est refusée, même si le maillage est en mode permissif. Vérifiez ce comportement dans les logs du proxy (souvent un 403 avec l'identité et la règle).

### ServiceAccounts et jetons

Un Pod s'exécute avec un ServiceAccount. Le jeton projeté (audience, expiration) permet l'authentification auprès de l'API Kubernetes et auprès de services externes (OIDC federation). Ne montez pas de jetons inutiles (`automountServiceAccountToken: false`), utilisez des audiences et des durées courtes, et n'accordez pas de RBAC excessif. Le réseau ne doit pas être le seul contrôle : un Pod autorisé par NetworkPolicy peut quand même appeler l'API avec trop de droits.

### Politiques d'autorisation L7

Avec Istio, `AuthorizationPolicy` s'applique après l'authentification mTLS :

```yaml
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: api-only-front
  namespace: app
spec:
  selector:
    matchLabels: { app: api }
  action: ALLOW
  rules:
  - from:
    - source:
        principals: ["cluster.local/ns/front/sa/front"]
    to:
    - operation:
        methods: ["GET"]
        paths: ["/api/v1/*"]
```

`principals` correspond à l'identité SPIFFE du maillage (`cluster.local/ns/<ns>/sa/<sa>`), pas à une IP. C'est un contrôle L7 plus fin que NetworkPolicy : méthode HTTP, chemin, en-tête, audience JWT. Vérifiez le mode du maillage (`STRICT` mTLS), la politique à l'échelle du namespace/mesh, et les logs du proxy.

Un point de sémantique important : dans Istio, si une charge a au moins une `AuthorizationPolicy` `ALLOW`, toute requête qui ne correspond à aucune règle est refusée ; les politiques `DENY` s'évaluent avant et refusent même ce qui serait autorisé. Sans aucune politique, le trafic est autorisé. Le `principal` est vérifié sur le certificat mTLS présenté par le client : si le client n'est pas dans le maillage ou si le mode mTLS est permissif, il peut ne pas avoir de principal et être refusé par une règle qui l'exige. Le mode `STRICT` garantit que toute connexion entrante est en mTLS, mais il ne crée pas de règle d'autorisation : il faut quand même une politique pour restreindre les identités. Testez avec un Pod portant le bon ServiceAccount mais pas le bon namespace, puis avec le bon principal et un mauvais chemin : les deux doivent échouer avec des raisons différentes dans les logs Envoy. Côté Cilium, les règles L7 fonctionnent avec l'identité d'endpoint (labels) et le proxy Envoy ; côté OPA/Kyverno, l'extension porte souvent sur l'admission ou l'autorisation applicative, pas sur le datapath réseau.

Avec Cilium, les règles L7 dans `CiliumNetworkPolicy` (comme vu plus haut) s'appuient sur l'identité des endpoints (labels) et le proxy Envoy intégré. Avec OPA/Kyverno, on étend l'admission et parfois l'autorisation applicative ; ne confondez pas admission (création d'objets) et autorisation réseau.

```bash
kubectl get peerauthentications,authorizationpolicies -A 2>/dev/null
kubectl get pods -A | grep -E 'istiod|ztunnel|linkerd'
kubectl -n app exec deploy/web -- ls /var/run/secrets/tokens 2>/dev/null
kubectl auth can-i --as=system:serviceaccount:app:web get pods -n app
```

## 4.7 TP 4 : Zéro confiance, TLS et identité de charge

**Objectif** : mettre en place un modèle deny-by-default, exposer en HTTPS, chiffrer les communications et vérifier l'identité.
**Durée** : 2 h. **Lab** : kind/k3s avec CNI supportant NetworkPolicy (Calico/Cilium), cert-manager facultatif, un contrôleur Gateway API et, si possible, Istio ou Cilium pour mTLS/L7.

### Partie A : NetworkPolicy

1. Créez trois namespaces `front`, `app`, `data` et déployez un Pod `client` dans `front`, un Service `web` dans `app`, un Pod `db` dans `data`. Testez les flux initiaux.
2. Appliquez un `default-deny` Ingress/Egress dans `app`. Vérifiez que le DNS est cassé, puis ajoutez l'autorisation DNS vers `kube-system` (UDP/TCP 53). Vérifiez que le DNS fonctionne à nouveau mais que le Service web est injoignable.
3. Autorisez l'Ingress vers `web` depuis `front` uniquement sur le port du conteneur. Testez depuis `front` et depuis `data` (doit échouer). Ajoutez l'Egress du Pod `db` uniquement vers le Pod `web` et le DNS ; testez.
4. Écrivez une politique qui autorise par `ipBlock` une source externe (un Pod sur le réseau du lab), vérifiez la différence entre `ipBlock` et `namespaceSelector`. Documentez la sémantique d'addition des politiques.

### Partie B : TLS et Gateway

5. Créez un certificat auto-signé pour `web.example.com` (ou cert-manager avec un ClusterIssuer de lab) et un Secret TLS dans le namespace du Gateway. Créez un listener HTTPS et une HTTPRoute. Testez avec `curl --resolve` et vérifiez la chaîne avec `openssl s_client`.
6. Supprimez le certificat ou rendez-le invalide (mauvais nom) ; observez les conditions du Gateway et les erreurs du contrôleur. Réparez.
7. Ajoutez une redirection HTTP→HTTPS et vérifiez qu'elle ne crée pas de boucle. Testez le mode `TLS` passthrough si le contrôleur le supporte, et comparez les possibilités de routage.

### Partie C : mTLS et identité

8. Si le lab dispose d'un maillage : activez `STRICT` mTLS, créez une `AuthorizationPolicy` qui n'autorise que le ServiceAccount `front` sur `GET /`, vérifiez qu'un autre appel est refusé (403) et lisez les logs. Sinon, déployez SPIRE si possible, ou décrivez précisément les sélecteurs et le socket Workload API attendus pour `app:web`.
9. Vérifiez le certificateur et l'identité présentés (SAN/SPIFFE), la durée de vie, et testez l'échec avec un certificat d'un autre trust domain.
10. Rédigez une conclusion : quel contrôle protège contre l'écoute réseau, quel contrôle contre l'usurpation, quel contrôle contre une erreur d'autorisation applicative.

### Critères de réussite

- [ ] Le default-deny isole réellement les Pods et le DNS est autorisé explicitement.
- [ ] Vous avez démontré qu'une politique additionnelle n'écrase pas les autres.
- [ ] Le Gateway sert un certificat valide, les conditions sont lues, et la redirection fonctionne sans boucle.
- [ ] Vous avez distingué chiffrement de nœud, mTLS et autorisation L7.
- [ ] Vous avez identifié les identités (ServiceAccount, SPIFFE) et vérifié un refus.

## 4.8 Quiz

1. Que se passe-t-il dès qu'une NetworkPolicy sélectionne un Pod en Ingress sans règle `ingress` ?
2. Pourquoi un `namespaceSelector: {}` combiné à un `podSelector: {}` n'a-t-il pas la même portée qu'un `podSelector: {}` seul ?
3. Une politique d'egress autorise `port: 53` en UDP seulement. Quel scénario casse et comment le corriger ?
4. Pourquoi WireGuard entre nœuds ne protège-t-il pas le trafic entre deux Pods du même nœud ? Comment couvrir ce cas ?
5. Que vérifiez-vous quand un listener Gateway HTTPS est en `InvalidCertificateRef` ?
6. Quelle est la différence entre une `AuthorizationPolicy` Istio et une NetworkPolicy Kubernetes ?
7. Comment un ServiceAccount de Pod peut-il être utilisé pour s'authentifier auprès d'un service externe sans partager de secret statique ?

<details>
<summary>Réponses</summary>

1. Le Pod devient isolé pour l'Ingress : tout trafic entrant est refusé, y compris depuis son namespace, sauf si une autre politique l'autorise.
2. `namespaceSelector: {}` sélectionne tous les namespaces ; combiné à `podSelector: {}`, il autorise tous les Pods de tous les namespaces. `podSelector: {}` seul limite aux Pods du namespace de la politique.
3. Les réponses DNS dépassant la taille UDP peuvent basculer en TCP, et certains résolveurs ou clients essaient TCP ; la résolution échoue ou est lente. Autorisez UDP et TCP sur 53, et vérifiez les serveurs/search.
4. WireGuard de nœud chiffre les paquets qui traversent l'interface WireGuard entre nœuds ; le trafic local entre Pods d'un même nœud passe par le bridge/veth et n'emprunte pas ce tunnel. Pour le couvrir : chiffrement de Pod à Pod (mTLS applicatif, maillage, IPsec en mode transport si supporté, ou chiffrement de la charge applicative).
5. L'existence du Secret dans le bon namespace, les clés `tls.crt`/`tls.key`, la validité et le SAN du certificat, les droits du contrôleur, et si le contrôleur accepte ce Secret (référence autorisée).
6. NetworkPolicy opère en L3/L4 sur des IP/ports/labels de Pods et ne voit pas HTTP. `AuthorizationPolicy` opère en L7 sur l'identité mTLS et les attributs de requête (méthode, chemin, en-têtes, JWT), après authentification par le maillage.
7. Par jetons projetés à audience et durée de vie courtes (OIDC federation) : le service externe fait confiance à l'émetteur Kubernetes pour l'audience donnée, le Pod présente le jeton, sans secret statique partagé.
</details>
<!-- DETAIL:FIN -->
