# Module 4 : Identité de charge avec SPIFFE/SPIRE

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Les approches classiques d'identité de service échouent en production : l'adresse IP change avec les conteneurs et les migrations, le nom d'hôte ne prouve pas le processus, le compte partagé empêche toute attribution et le certificat manuel d'un an se retrouve dans une image ou sur un volume. **SPIFFE** (Secure Production Identity Framework for Everyone) est un standard ouvert qui définit des identifiants, des documents d'identité et une API de distribution pour les charges ; **SPIRE** est son implémentation de référence, composée d'un serveur, d'agents, d'attestateurs et d'entrées d'enregistrement. SPIRE délivre des identités, pas des secrets applicatifs : il répond à « qui parle ? », pas à « quel mot de passe utiliser ? ».

## 2. L'intuition

> **À retenir** : SPIFFE définit l'identité, SPIRE la délivre après attestation du nœud et de la charge. Un SPIFFE ID est stable, un SVID est court et renouvelable, un bundle est la clé de vérification. La révocation repose sur les TTL courts et la suppression des entrées, car un SVID déjà émis reste valide jusqu'à expiration ; l'autorisation métier reste une politique séparée.

## 3. La construction mentale

![Carte du chapitre : Module 4 : Identité de charge avec SPIFFE/SPIRE](assets/parcours/04-spiffe-spire-workload-identity.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **4.1 Pourquoi une identité de charge dédiée**
- **4.2 Trust domains, identifiants, SVID et bundles**
- **4.3 Architecture, attestation et entrées d'enregistrement**
- **4.4 Cycle de vie, rotation, révocation et fédération**

## 4. Le mécanisme réel

### 4.1 Pourquoi une identité de charge dédiée

Une identité de charge est l'identité cryptographique d'un processus ou d'un service, distincte de l'identité de l'utilisateur. Elle doit être stable et lisible, prouvée par une preuve courte et renouvelable, et liée à ce que la charge est réellement en train d'exécuter. Sans cela, un service compromis sur le même réseau peut usurper une adresse IP, et un Pare-feu par IP décrit une topologie plutôt qu'une identité. Le compte de service partagé, lui, rend la rotation globale et l'enquête impossibles : impossible de savoir qui a lu une table, et une fuite expose tous les services à la fois.

La promesse de SPIFFE tient en trois propriétés : un identifiant stable (le SPIFFE ID), une preuve courte et renouvelable (le SVID), et une attestation continue par la plateforme. Le certificat **X.509-SVID** permet du mTLS entre services sans mot de passe ; le **JWT-SVID** couvre les appels HTTP, les proxys et les API qui valident un jeton, lorsque le mTLS de bout en bout n'est pas disponible. Dans les deux cas, l'autorisation reste une politique séparée : un SVID valide ne dit pas si le service peut lire la table des positions du desk actions. Un déploiement SPIFFE sans politiques d'autorisation par identité produit du mTLS décoratif.

| Besoin | Approche classique | Avec SPIFFE/SPIRE |
|---|---|---|
| Service à service | Mot de passe partagé, IP, réseau de confiance | X.509-SVID en mTLS, autorisation sur le SPIFFE ID |
| Pod Kubernetes | Jeton de ServiceAccount statique ou monté | Entrée liée au namespace et au ServiceAccount, SVID court |
| Machine ou processus | Certificat manuel, clé SSH, compte local | Agent attesté, X.509-SVID renouvelé |
| Appel à une API externe | Clé d'API statique | JWT-SVID court avec audience, ou fédération OIDC |
| Multi-cloud | PKI et annuaires hétérogènes | Trust domain fédéré, identité portable |

### 4.2 Trust domains, identifiants, SVID et bundles

Un **trust domain** est un espace de noms de confiance, par exemple `hedgefund.prod` ou `hedgefund.staging`. Chaque domaine possède sa propre autorité d'émission ; par défaut, un service de production ne fait pas confiance à un service de staging, ce qui est volontaire. Pour coopérer, on fédère explicitement certains identifiants. Le **SPIFFE ID** est une URI de la forme `spiffe://<trust-domain>/<chemin>`, par exemple `spiffe://hedgefund.prod/payments/api`. Le chemin n'est pas un nom DNS : il doit être stable pendant la vie du service, ne pas contenir d'information sensible comme un numéro de compte ou un identifiant client, et ne pas inclure le numéro de Pod ou l'adresse IP, qui changent.

Un identifiant par service et par environnement est la règle pratique. La hiérarchie du chemin peut refléter l'organisation (`/desk/equities/...`), mais l'autorisation doit rester explicite : le chemin ne doit pas être interprété comme une permission implicite. Le **SVID** (SPIFFE Verifiable Identity Document) est la preuve d'identité. Le X.509-SVID est un certificat émis par la CA du trust domain, portant le SPIFFE ID dans un SAN de type URI, avec une durée courte (par défaut une heure dans SPIRE, réglable par entrée) et des usages adaptés au mTLS. Les SAN DNS peuvent être ajoutés si un nom classique est nécessaire, mais l'identité SPIFFE est l'URI. Le JWT-SVID est un JWT signé par la clé du domaine : le claim `sub` porte le SPIFFE ID, `aud` l'audience attendue, `exp` l'expiration (par défaut cinq minutes) et `iat` l'émission. Il n'est pas chiffré : n'y mettez pas de données sensibles, et rappelez-vous qu'un JWT-SVID est un jeton porteur, rejouable jusqu'à expiration s'il fuit.

Un **bundle** regroupe les clés publiques de confiance d'un trust domain : certificats de CA pour X.509, clés publiques de signature pour JWT. L'agent récupère les bundles auprès du serveur, les met en cache et les sert aux charges via la Workload API. Un bundle obsolète provoque des échecs de vérification ; sa distribution et sa rotation sont donc des sujets opérationnels critiques. La **Workload API** est une API locale sur socket Unix, pas un service réseau exposé : l'agent est la racine de confiance du nœud, et quiconque contrôle ce socket avec les bons sélecteurs peut obtenir une identité.

### 4.3 Architecture, attestation et entrées d'enregistrement

Le serveur SPIRE détient la CA du trust domain (souvent via un KeyManager HSM, KMS ou Vault) et le registre des entrées. Il ne contacte pas directement les charges : chaque **agent** tourne sur un nœud, s'atteste une première fois auprès du serveur, reçoit sa propre identité d'agent et les bundles, puis sert la Workload API sur un socket Unix local. La **charge** se connecte à ce socket ; l'agent applique ses attestateurs pour déterminer les sélecteurs du processus, par exemple l'UID et le GID en mode Unix, ou le namespace, le ServiceAccount, les labels de Pod et l'image en mode Kubernetes. Si une entrée du serveur correspond à ces sélecteurs, l'agent délivre le SVID ; sinon, il refuse. Le serveur ne stocke pas de secrets de charge : il stocke des règles d'identité, et la clé privée du SVID est générée côté agent ou dans un KeyManager.

L'**attestation de nœud** prouve qu'un agent tourne sur une machine légitime : jeton d'adhésion (`join_token`) pour le développement et l'amorçage contrôlé, certificat de machine (`x509pop`), identité cloud (`aws_iid`, `gcp_iit`, `azure_msi`), jeton de ServiceAccount projeté (`k8s_psat`) ou matériel (`tpm_devid`). En production, choisissez une attestation liée à la plateforme ou au matériel et réservez le join token au démarrage. L'**attestation de charge** combine des sélecteurs par ET logique : `k8s:ns:payments` ET `k8s:sa:payments-api` ET `k8s:pod-label:app:payments` est bien plus fort qu'un sélecteur unique. Un sélecteur comme `unix:uid:0` ou `k8s:sa:default` est trop large : il donne l'identité à root ou à tous les Pods utilisant le compte par défaut.

Les **entrées d'enregistrement** associent des sélecteurs à un SPIFFE ID, un parent (l'identité de l'agent), des TTL et éventuellement des domaines fédérés. Une entrée trop large est une usurpation en attente ; une entrée orpheline ou oubliée est une identité fantôme. Relisez périodiquement les entrées avec `spire-server entry show` et supprimez celles qui ne correspondent plus à un service. L'agent lui-même doit être durci : un accès root sur le nœud ou un socket Workload API monté dans un conteneur non fiable permet d'obtenir l'identité d'une autre charge. En Kubernetes, interdisez `hostPID`, `hostNetwork` et le montage du socket dans les conteneurs qui n'en ont pas besoin.

### 4.4 Cycle de vie, rotation, révocation et fédération

Le cycle de vie suit six étapes. On enregistre d'abord l'entrée sur le serveur avec le parent, le SPIFFE ID, les sélecteurs et les TTL. L'agent s'atteste ensuite auprès du serveur et reçoit son identité. Au moment où un processus se connecte à la Workload API, l'agent collecte ses attributs et l'atteste. Le serveur ou l'agent autorise alors l'émission d'un X.509-SVID et/ou d'un JWT-SVID. La charge utilise le SVID via une bibliothèque (`go-spiffe`, `spiffe-helper`, proxy ou maillage) ou un fichier synchronisé par un sidecar ; elle ne doit jamais copier la clé privée dans une image, un volume partagé ou un journal. Enfin, on révoque en supprimant l'entrée (plus de nouveaux SVID), en évacuant l'agent compromis (`spire-server agent evict`), en faisant tourner les clés compromises et en attendant l'expiration des SVID déjà émis.

La **révocation** est le point faible à bien comprendre : il n'y a pas de CRL globale par défaut dans SPIRE. Supprimer une entrée n'invalide pas un SVID déjà délivré ; elle empêche seulement d'en obtenir de nouveaux. La protection repose donc sur des TTL courts, la suppression des entrées, l'éviction des agents et, en dernier recours, le remplacement de la CA du trust domain. Les TTL doivent rester inférieurs à environ un sixième de la durée de vie de la CA, avec un plafond de sept jours : avec une CA de 24 heures, la limite est de 4 heures, et un SVID d'une heure est confortable. Un JWT-SVID de cinq minutes réduit le rejeu mais exige des horloges précises ; prévoyez une tolérance de dérive de 60 secondes au maximum. Un SVID de 15 minutes pour des charges très sensibles est possible, au prix d'une charge accrue sur l'agent et le serveur.

Côté disponibilité, le serveur SPIRE doit être répliqué (plusieurs instances partageant une base PostgreSQL derrière un répartiteur mTLS), avec sauvegarde de la base et des clés de CA ou un KeyManager KMS/HSM. Si le serveur est indisponible, un agent peut continuer avec son cache jusqu'à expiration ; dimensionnez les TTL et le mécanisme de disponibilité en conséquence. Pour des charges de trading, préchargez le SVID au démarrage et prévoyez un mode dégradé explicite plutôt qu'un appel bloquant.

La **fédération** relie deux trust domains via des endpoints de bundle (HTTPS avec profil `https_spiffe` ou `https_web`). Un serveur s'abonne au bundle d'un partenaire et une entrée déclare `federatesWith spiffe://partner.example` pour que l'agent fournisse ce bundle à la charge. La fédération ne donne pas un accès global : elle permet de vérifier une identité distante, l'autorisation restant locale. Enfin, SPIRE ne remplace pas les identités cloud natives : il fournit une identité uniforme entre Kubernetes, machines virtuelles et multi-cloud, tandis que les rôles IAM ou Workload Identity restent utiles pour les services managés. L'important est d'avoir une chaîne d'attestation claire et un inventaire unique, pas trois systèmes d'identité parallèles.

## 5. L'application

**Objectifs du chapitre**

- lancer un serveur et un agent SPIRE en local, attester l'agent avec un join token, enregistrer une charge par UID, obtenir un X.509-SVID et un JWT-SVID, vérifier l'identité, prouver qu'une autre identité n'est pas délivrée, observer la rotation, et comparer avec une identité cloud.

**Mise en pratique guidée**

- **4.7 TP 3 : SPIRE en local : entrées, X.509-SVID, JWT-SVID, refus et rotation** — lancer un serveur et un agent SPIRE en local, attester l'agent avec un join token, enregistrer une charge par UID, obtenir un X.509-SVID et un JWT-SVID, vérifier l'identité, prouver qu'une autre identité n'est pas délivrée, observer la rotation, et comparer avec une identité cloud.
  - Étapes : Étape 1 : Préparer les binaires et les répertoires · Étape 2 : Configurer et démarrer le serveur · Étape 3 : Configurer, attester et démarrer l'agent · Étape 4 : Enregistrer la charge et obtenir un X.509-SVID

## 6. La vérification

1. Quelle est la différence entre un X.509-SVID et un JWT-SVID ? Dans quels cas utilisez-vous l'un plutôt que l'autre ?
2. Pourquoi un sélecteur `unix:uid:$(id -u)` seul peut-il être dangereux sur un serveur multi-utilisateurs ? Comment le renforcer ?
3. Que se passe-t-il pour les SVID déjà émis lorsqu'on supprime une entrée ou qu'on évince un agent ? Pourquoi les TTL courts sont-ils critiques ?
4. Pourquoi la fédération entre trust domains ne suffit-elle pas à autoriser un partenaire ? Quel mécanisme faut-il en plus ?
5. Comparez SPIRE et AWS IRSA pour l'identification d'un Pod. Quels critères vous feraient choisir SPIRE, IRSA, ou les deux ?

<details>
<summary>Réponses</summary>

1. L'X.509-SVID est un certificat court avec le SPIFFE ID dans l'URI SAN, utilisé en mTLS (authentification mutuelle, chiffrement, liaison de canal). Le JWT-SVID est un jeton signé court, porteur, adapté aux appels HTTP/gRPC sans mTLS ou aux API qui valident des JWT. On préfère X.509-SVID quand les deux extrémités peuvent faire mTLS et que l'on veut une identité liée au canal ; on utilise JWT-SVID pour traverser des proxys/L7, appeler une API qui n'accepte que des JWT, ou avec une audience explicite, en sachant qu'il est rejouable jusqu'à expiration.

2. Parce que tous les processus du même UID (par exemple root ou un compte de service partagé) obtiennent alors la même identité ; un processus compromis peut usurper le service. Renforcez avec des sélecteurs supplémentaires (groupe, chemin binaire et hash si activé, label de conteneur, namespace et ServiceAccount Kubernetes), des UID dédiés par service, un agent par nœud/tenant, et des contrôles d'accès sur le socket Workload API.

3. La suppression d'une entrée empêche l'émission de nouveaux SVID pour cette identité ; l'éviction de l'agent empêche l'agent de se resynchroniser et d'obtenir de nouveaux SVID. Les SVID déjà émis restent vérifiables jusqu'à leur expiration (et les pairs peuvent continuer à les accepter s'ils n'ont pas d'autre source de révocation). Les TTL courts limitent cette fenêtre ; c'est pourquoi on combine TTL courts, suppression d'entrée/éviction, et rotation des clés de CA en cas de compromission grave.

4. La fédération permet à un domaine de vérifier les bundles/SVID d'un autre domaine, mais elle n'accorde aucun droit automatique. Il faut en plus : une entrée de charge avec `-federatesWith` pour recevoir le bundle fédéré, et une politique d'autorisation côté service qui accepte explicitement certaines SPIFFE ID fédérées pour certaines actions. Sans politique, le service refuse (ou accepte tout, ce qui serait une erreur).

5. IRSA est natif AWS, simple à opérer dans AWS, et intègre les rôles IAM ; il ne fonctionne pas hors AWS et reste lié au modèle IAM. SPIRE est portable (AWS, GCP, Azure, datacenter, Kubernetes, VM), fournit X.509 et JWT, et permet une identité homogène et fédérée, au prix d'exploiter serveur, agents, base et CA. Choisissez IRSA seul si tout est dans AWS et que les besoins sont couverts ; SPIRE si vous avez du multi-cloud/hybride, des charges hors cloud, ou un besoin d'identité uniforme et de fédération. Souvent, les deux coexistent : SPIRE pour l'identité de charge et l'échange vers des rôles IAM via des mécanismes fédérés.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
**Durée** : 4 h avec TP · **Objectif** : donner à chaque charge une identité cryptographique vérifiable, émise à partir de l'attestation de la plateforme, renouvelée automatiquement, et utilisable en mTLS ou en JWT sans secret statique.
**Prérequis** : modules 1 à 3, notions de TLS/mTLS, Linux, conteneurs ou Kubernetes, lecture de HCL.

## 4.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> **Ce qu'il faut maîtriser avant de commencer** : certificats X.509 et mTLS (module 2), politiques et TTL (module 3), principe de moindre privilège. Comprenez qu'un service a besoin d'une identité propre, distincte de l'IP et du nom d'hôte, et que cette identité doit pouvoir être prouvée à un pair sans mot de passe partagé.
>
> | Terme | Définition précise | Piège ou confusion fréquente |
> |---|---|---|
> | **SPIFFE** | Standard ouvert (Secure Production Identity Framework For Everyone) définissant identifiants, documents d'identité et API de distribution pour les charges | SPIFFE n'est pas un produit ni un annuaire ; c'est un modèle et des spécifications |
> | **SPIRE** | Implémentation de référence de SPIFFE : serveur, agents, attestation de nœuds et de charges, émission de SVID, fédération | SPIRE n'est pas un gestionnaire de secrets applicatifs comme Vault ; il délivre des identités, pas des mots de passe métier |
> | **Trust domain** | Domaine de confiance racine, par exemple `hedgefund.prod` ; les identités d'un domaine ne sont pas acceptées par un autre sans fédération | Un trust domain par environnement et par tenant est souvent nécessaire ; le partager entre production et staging annule la séparation |
> | **SPIFFE ID** | URI de la forme `spiffe://trust-domain/path`, par exemple `spiffe://hedgefund.prod/payments/api` | Le chemin n'est pas un nom DNS ; il ne doit pas contenir d'information secrète et doit être stable, unique et lisible |
> | **SVID** | Preuve d'identité SPIFFE : X.509-SVID (certificat court) ou JWT-SVID (jeton signé court) | Un SVID prouve une identité de charge, pas une autorisation ; l'autorisation reste une politique (mTLS + ACL, OPA, etc.) |
> | **X.509-SVID** | Certificat X.509 dont le SAN URI contient le SPIFFE ID, signé par la CA du trust domain, avec une durée courte | Le CN et les SAN DNS ne sont pas l'identité SPIFFE ; ne faites pas d'autorisation sur le CN |
> | **JWT-SVID** | JWT signé contenant `sub` = SPIFFE ID, `aud`, `exp`, `iat`, destiné aux appels HTTP/gRPC sans mTLS | Un JWT-SVID est un jeton porteur : s'il fuit, il est rejouable jusqu'à expiration ; durée très courte et audience stricte |
> | **Bundle** | Ensemble des clés publiques de confiance d'un trust domain (racines/intermédiaires X.509 et clés JWT) | Un bundle qui n'est pas à jour provoque des échecs de vérification ; sa distribution est critique |
> | **Workload API** | API locale (socket Unix) par laquelle l'agent SPIRE fournit SVID et bundles aux processus attestés | Ce n'est pas une API réseau exposée ; l'agent doit être local et protégé, car il est la racine de confiance du nœud |
> | **Attestation de nœud** | Preuve qu'un agent tourne sur une machine légitime : join token, certificat X.509, identité cloud (AWS, GCP, Azure), TPM, Kubernetes PSAT | Un join token est un secret d'amorçage à usage unique ; en production, utilisez une attestation matérielle ou cloud |
> | **Attestation de charge** | Preuve de l'identité d'un processus : UID/GID, chemin, label de conteneur, namespace et ServiceAccount Kubernetes, systemd | Les sélecteurs sont déclaratifs et locaux au nœud : un processus malveillant avec le même UID peut usurper l'identité |
> | **Entrée d'enregistrement (registration entry)** | Règle serveur qui associe des sélecteurs de charge à un SPIFFE ID, un parent, des TTL et éventuellement une fédération | Une entrée avec un sélecteur trop large (`unix:uid:0`, `k8s:ns:*`) donne l'identité à trop de processus |
> | **Rotation** | Renouvellement automatique des SVID et des CA avant expiration | La rotation est automatique côté agent pour les charges qui utilisent la Workload API ; une application qui a copié le certificat sur disque sans renouveler échoue à l'expiration |
> | **Fédération** | Relation entre deux trust domains permettant de vérifier mutuellement leurs SVID via les bundles | Fédérer avec un domaine de lab ou un domaine trop large élargit la surface de confiance |
>
> **Analogie de départ** : SPIRE est un service d'état civil et de badges pour machines. Le serveur de SPIRE tient le registre (qui a droit à quelle identité), les agents sont les antennes locales qui vérifient que le demandeur est bien le processus qu'il prétend être (badge d'immatriculation du processus, pas seulement son adresse), et la Workload API est le guichet local qui remet un badge à durée courte. Le trust domain est le pays dont les badges sont reconnus ; la fédération est un accord de reconnaissance entre deux pays. Un badge valide ne donne pas accès à toutes les salles : chaque service vérifie le nom sur le badge et applique sa politique.
>
> **Pourquoi c'est critique pour un hedge fund** : dans un environnement où les services de marché, de risque et d'exécution sont attaqués par des acteurs sophistiqués, les identités statiques (mots de passe de base, clés d'API) sont des cibles de choix. SPIRE permet d'uniformiser l'identité entre Kubernetes, machines virtuelles et multi-cloud, de réduire la durée de vie des preuves à une heure ou moins, et de fédérer des partenaires ou des environnements sans partager de secrets. C'est un pilier de la segmentation zéro confiance attendue par DORA et les revues de sécurité des contreparties.

La promesse de SPIFFE est simple : **chaque charge reçoit une identité cryptographique courte, dérivée de ce qu'elle est et de la plateforme où elle tourne, et cette identité est présentée par un canal standard (mTLS ou JWT)**. La difficulté n'est pas la cryptographie, mais l'attestation : comment le système prouve-t-il que le processus qui demande l'identité `payments/api` est bien l'application de paiement, et non un binaire lancé par un attaquant avec le même UID ? Toute la conception SPIRE tourne autour de cette question.

## 4.1 Pourquoi une identité de charge plutôt qu'une IP ou un compte partagé

Les approches classiques échouent en production :

- **Identité par IP ou nom d'hôte** : une IP change avec les Pods, les autoscalers et les migrations ; un service compromis sur le même réseau peut usurper une IP ou se faire passer pour un pair. Le pare-feu par IP décrit une topologie, pas une identité.
- **Compte de service partagé** : tous les services utilisent le même mot de passe de base ou la même clé d'API. Impossible de savoir qui a fait quoi, la rotation devient un grand projet, et une fuite expose tout.
- **Certificats émis manuellement** : valables un an, copiés dans des images ou des volumes, oubliés lors d'une rotation, sans lien avec le processus qui les utilise.
- **Secret statique par service** : mieux, mais le secret est souvent stocké dans un fichier ou une variable d'environnement, et le vol du fichier suffit à usurper l'identité.

SPIFFE adresse ces problèmes avec trois propriétés : **identité stable et lisible** (le SPIFFE ID), **preuve courte et renouvelable** (SVID), **attestation continue** (le processus doit être sur le nœud et l'agent doit l'attester). L'utilisation de mTLS avec X.509-SVID supprime le besoin de mots de passe pour l'authentification mutuelle ; le JWT-SVID couvre les cas où mTLS de bout en bout n'est pas disponible (API HTTP, équilibreurs, appels sortants).

| Besoin | Sans SPIFFE | Avec SPIFFE/SPIRE |
|---|---|---|
| Authentification service à service | Mot de passe partagé, IP, réseau de confiance | X.509-SVID en mTLS, autorisation sur SPIFFE ID |
| Identité d'un Pod Kubernetes | ServiceAccount et jeton statique ou monté | Entrée SPIRE liée au namespace/ServiceAccount, SVID court |
| Identité d'une VM ou d'un processus | Certificat manuel, clé SSH, compte local | Agent SPIRE attesté, X.509-SVID renouvelé |
| Appel à une API externe | Clé d'API statique | JWT-SVID court avec audience, ou fédération OIDC |
| Multi-cloud / hybride | PKI et annuaires hétérogènes | Trust domain fédéré, identité portable |
| Révocation | Suppression manuelle de fichiers | Entrée supprimée, SVID court, éviction de l'agent |

> **À savoir expliquer**
> SPIFFE ne remplace ni l'autorisation ni la gestion des secrets d'application. Il répond à « qui parle ? » avec une preuve vérifiable. La question « a-t-il le droit d'accéder à la table positions pour le desk X ? » reste décidée par une politique applicative, un maillage ou un moteur d'autorisation. Un déploiement SPIFFE sans politiques d'autorisation par identité est un mTLS décoratif.

## 4.2 SPIFFE : trust domains, identifiants, SVID et bundles

**Trust domain** : un espace de noms de confiance, généralement l'inverse d'un domaine ou un nom lisible (`hedgefund.prod`, `hedgefund.staging`, `partner-a.hedgefund`). Une autorité de certification propre émet les SVID du domaine ; les bundles publics permettent aux pairs de vérifier les signatures. Par défaut, un service de `hedgefund.prod` ne fait pas confiance à `hedgefund.staging` : c'est volontaire. Pour coopérer, on fédère explicitement certains identifiants.

**SPIFFE ID** : `spiffe://<trust-domain>/<path>`. Exemples : `spiffe://hedgefund.prod/payments/api`, `spiffe://hedgefund.prod/risk/engine`, `spiffe://hedgefund.prod/agent/node-42`. Règles de conception :

- un identifiant par **service** et par **environnement** ; ne mettez pas le numéro de Pod ou l'IP dans le chemin ;
- n'utilisez pas d'information sensible (nom de client, identifiant de compte) dans le chemin ;
- le chemin doit être stable pendant la vie du service, car les politiques d'autorisation le référencent ;
- la hiérarchie de chemin peut refléter l'organisation (`/desk/equities/...`), mais l'autorisation doit rester explicite.

**X.509-SVID** : certificat X.509 émis par la CA du trust domain, avec le SPIFFE ID dans une extension SAN de type URI (`URI:spiffe://...`), une durée de vie courte (par défaut 1 h dans SPIRE ; réglable par entrée), et des usages adaptés au mTLS. Les SAN DNS peuvent être ajoutés si le service a besoin d'un nom pour TLS classique, mais l'identité SPIFFE est l'URI SAN. Le bundle contient les certificats de CA nécessaires à la vérification.

**JWT-SVID** : JWT signé par la clé JWT du trust domain. Le claim `sub` porte le SPIFFE ID, `aud` l'audience attendue, `exp` l'expiration (par défaut 5 min dans SPIRE), `iat` l'émission. Il n'est pas chiffré : ne mettez pas de données sensibles dans des claims personnalisés. Il est adapté aux appels sortants, aux proxys et aux API qui valident des JWT via JWKS/bundle, mais il ne remplace pas mTLS lorsque le canal doit être chiffré ou que le rejeu doit être impossible.

**Bundles** : un bundle X.509 contient les autorités du domaine ; un bundle JWT contient les clés publiques de signature. L'agent les récupère auprès du serveur, les met en cache et les sert aux charges via la Workload API. Les bundles peuvent être fédérés : un service de `hedgefund.prod` peut recevoir le bundle d'un partenaire et accepter ses SVID, uniquement pour les identités et entrées autorisées.

## 4.3 Architecture SPIRE : serveur, agents, attestation, entrées

```text
                 +-------------------------------------------+
                 |            SPIRE Server                    |
                 |  registre des entrées, CA du domaine       |
                 |  datastore (SQLite dev / Postgres prod)    |
                 +---------------------+---------------------+
                                       ^  (mTLS, API gRPC)
                     attestation du    |  bundles, SVID
                     noeud             |
        +------------------------------+-----------------------------+
        |                                                            |
  +-----+------+                                              +------+-----+
  | Agent n1   |  ...                                         | Agent nN   |
  | Workload   |                                              | Workload   |
  | API socket |                                              | API socket |
  +-----+------+                                              +------+-----+
        ^                                                           ^
        | socket Unix local, atteste le processus                   |
  +-----+--------+                                           +------+-------+
  | payments/api |                                           | risk/engine  |
  +--------------+                                           +--------------+
```

**Lecture pas à pas** :

- Le **serveur** détient la CA de signature (souvent via un KeyManager HSM/KMS/Vault) et le registre des entrées. Il ne contacte pas les charges : ce sont les agents qui synchronisent les entrées autorisées et demandent des SVID.
- Chaque **agent** tourne sur un nœud (VM, nœud Kubernetes, machine bare-metal). Il s'atteste une première fois auprès du serveur, puis reçoit sa propre SVID d'agent et les bundles. Il sert la Workload API sur un socket Unix local.
- Une **charge** (processus) se connecte au socket de l'agent ; l'agent applique les attestors (par exemple `unix` pour l'UID, `k8s` pour namespace/ServiceAccount) et détermine les sélecteurs du processus. Si une entrée du serveur correspond à ces sélecteurs, l'agent délivre le SVID correspondant. Sinon, il refuse.
- Le serveur ne stocke pas de secrets de charges ; il stocke des règles d'identité. La clé privée du SVID est générée côté agent (ou dans un KeyManager) et ne transite pas vers le serveur.
- **Indicateur à surveiller** : la synchronisation agent→serveur (`sync_interval` par défaut 5 s, backoff en cas d'échec), l'expiration des SVID d'agent, l'état des entrées et les erreurs d'attestation.
- **Piège** : l'agent est une racine de confiance locale. Quiconque obtient un accès root sur le nœud ou peut se connecter au socket Workload API avec les bons sélecteurs peut obtenir l'identité d'une charge. Le socket doit être protégé par les permissions du système et le nœud doit être durci.

**Types d'attestation** : côté nœud, `join_token` (développement, bootstrap), `x509pop` (certificat de machine existant), `aws_iid`, `gcp_iit`, `azure_imds`/`azure_msi`, `k8s_psat` (jeton de ServiceAccount projeté pour un agent Kubernetes), `sshpop`, `tpm_devid` (matériel). En production, choisissez une attestation liée à la plateforme ou au matériel, et réservez `join_token` au démarrage contrôlé. Côté charge, `unix` (uid/gid/user/group, chemin et hash si activé), `k8s` (namespace, ServiceAccount, labels de Pod, image), `docker`, `systemd`. Les sélecteurs d'une même entrée sont combinés par **ET** : par exemple `k8s:ns:payments` ET `k8s:sa:payments-api` ET `k8s:pod-label:app:payments` réduit le risque d'usurpation. Un sélecteur seul (`k8s:sa:default`) est trop large.

## 4.4 Cycle de vie : enregistrement, émission, rotation, révocation

1. **Enregistrer** une entrée sur le serveur : `spire-server entry create -parentID <agent spiffe id> -spiffeID <workload id> -selector ... -x509SVIDTTL 3600 -jwtSVIDTTL 300`. Le parent est l'identité de l'agent (fournie par l'attestation de nœud) ; une entrée peut aussi être rattachée à un autre parent pour des hiérarchies (agents imbriqués, downstream).
2. **Attester le nœud** : l'agent démarre, présente sa preuve (join token, IID cloud, certificat...), reçoit son identité et son bundle. Il s'atteste périodiquement pour renouveler sa SVID.
3. **Attester la charge** : au moment où un processus se connecte à la Workload API, l'agent collecte ses sélecteurs. En Kubernetes, le plugin `k8s` interroge le kubelet/API pour obtenir le Pod, le namespace et le ServiceAccount ; en Unix, il lit `/proc` pour l'UID/GID (et éventuellement le chemin binaire).
4. **Émettre** : le serveur (ou l'agent après autorisation) signe un X.509-SVID et/ou un JWT-SVID. L'agent les met en cache et les renouvelle avant expiration. Pour X.509, le renouvellement est déclenché à mi-vie par défaut ; pour les SVID d'agent et les CA, les règles de rotation sont contrôlées par SPIRE (la CA est renouvelée lorsqu'il reste environ un sixième de sa durée de vie, avec un plafond).
5. **Utiliser** : l'application récupère le SVID via la Workload API (bibliothèques `go-spiffe`, `spiffe-helper`, proxys compatibles, maillage) ou via un fichier synchronisé par un sidecar. Elle présente le certificat en mTLS ou le JWT à l'audience. Elle ne doit pas copier la clé privée dans une image, un volume partagé ou un log.
6. **Révoquer** : supprimer l'entrée (plus de nouveaux SVID), révoquer/évincer l'agent (`spire-server agent evict`), faire tourner les clés compromises, et attendre l'expiration des SVID déjà émis (d'où l'importance des TTL courts). Il n'y a pas de CRL globale par défaut : la révocation repose sur la courte durée, la suppression des entrées et, si nécessaire, le remplacement de la CA du trust domain.

**Arithmétique des TTL** : la documentation SPIRE recommande que les TTL de SVID restent inférieurs à `min(durée de vie de la CA / 6, 7 jours)` pour éviter que la rotation de la CA raccourcisse les SVID en cours. Avec une CA de 24 h (valeur par défaut), la limite est de 4 h ; un SVID de 1 h est confortable. Un JWT-SVID de 5 min réduit le rejeu mais impose que l'horloge des vérificateurs soit précise (tolérance de dérive recommandée : 60 s maximum, à documenter). Un SVID de 15 min pour des charges très sensibles est possible, mais augmente la charge sur l'agent et le serveur ; mesurez.

> **En production / hedge fund**
> Placez le serveur SPIRE en haute disponibilité (plusieurs réplicas partageant une base PostgreSQL, derrière un load balancer mTLS), sauvegardez la base et les clés de CA (ou utilisez un KMS/HSM pour le KeyManager), et testez la reprise. Un agent ne peut pas fonctionner plus longtemps que la durée de son cache si le serveur est indisponible : dimensionnez `availability_target` (SPIRE récent) ou les TTL en conséquence. Pour les charges de trading, mesurez la latence d'obtention d'un SVID et évitez les appels bloquants au démarrage : préchargez le SVID et prévoyez un mode dégradé explicite.

## 4.5 Fédération et comparaison avec les identités cloud

**Fédération** : chaque trust domain publie un bundle endpoint (HTTPS avec profil `https_spiffe` ou `https_web`). Un serveur SPIRE peut s'abonner au bundle d'un autre domaine et autoriser des entrées à utiliser des identités fédérées (`-federatesWith spiffe://partner.example`). La fédération ne donne pas un accès global : elle permet à une charge de vérifier une identité d'un autre domaine ; l'autorisation reste locale. Exemple de configuration de bundle endpoint côté serveur :

```hcl
server {
  trust_domain = "hedgefund.prod"
  federation {
    bundle_endpoint {
      address = "0.0.0.0"
      port = 8443
      refresh_hint = "10m"
      profile "https_spiffe" {}
    }
    federates_with "partner.example" {
      bundle_endpoint_url = "https://bundles.partner.example:8443"
      bundle_endpoint_profile "https_spiffe" {
        endpoint_spiffe_id = "spiffe://partner.example/spire/server"
      }
    }
  }
}
```

**Lecture pas à pas** :

- `bundle_endpoint` expose le bundle du domaine sur le port 8443 ; le profil `https_spiffe` authentifie le serveur distant par son SVID (à comparer avec `https_web`, qui utilise un certificat public classique).
- `federates_with` déclare le domaine partenaire et l'URL où récupérer son bundle ; le certificat du endpoint est vérifié avec l'identité SPIFFE indiquée.
- Une entrée de charge doit ensuite déclarer `-federatesWith spiffe://partner.example` pour que l'agent fournisse le bundle fédéré à cette charge. Sans cela, la charge ne reçoit pas le bundle et ne peut pas vérifier le partenaire.
- **Piège** : l'endpoint de bundle doit être joignable et son certificat doit être valide (ou son SVID à jour) ; en cas de panne, les agents utilisent le dernier bundle connu jusqu'à expiration. Testez la rotation du bundle avant de dépendre de la fédération pour un flux critique.
- **Version** : la syntaxe exacte des blocs `federation` et les options évoluent ; vérifiez la documentation de votre version avec `spire-server --version` et le fichier de configuration de référence du dépôt.

**Comparaison avec les identités cloud** :

| Critère | SPIFFE/SPIRE | AWS IAM (IRSA, Pod Identity, Roles Anywhere) | GCP Workload Identity | Azure Workload Identity |
|---|---|---|---|---|
| Portée | Multi-cloud, VM, Kubernetes, legacy | Principalement AWS | Principalement GCP | Principalement Azure |
| Preuve | X.509-SVID ou JWT-SVID courts | Jeton OIDC ou credentials STS courts | Jeton OIDC / metadata | Jeton OIDC / MSI |
| Autorisation | Politiques applicatives / maillage / OPA | Politiques IAM et resource policies | IAM GCP | RBAC Azure / Entra |
| Révocation | Entrées supprimées, TTL courts, éviction d'agent | Rôles/sessions, révocation de sessions | Comptes de service, IAM | Identités managées, conditions |
| Avantage | Portable, indépendant du cloud, identité par charge | Intégration native AWS, pas de composant à opérer | Native GCP | Native Azure |
| Limite | Composant à exploiter (serveur, agents, base, CA) | Verrouillage cloud, Identités souvent par compte de service | Verrouillage cloud | Verrouillage cloud |

> **À savoir expliquer**
> Pourquoi une entreprise peut combiner SPIRE et les identités cloud : SPIRE fournit une identité uniforme aux charges (y compris hors Kubernetes et sur plusieurs clouds), et des mécanismes d'échange permettent d'obtenir des credentials cloud à partir du SVID (par exemple via Vault auth JWT ou un service d'échange configuré avec le bundle JWT de SPIRE). Les identités cloud restent utiles pour les services managés qui n'accepteront qu'un rôle IAM natif. L'important est d'avoir une chaîne d'attestation claire et pas trois systèmes d'identité parallèles non inventoriés.

## 4.6 Pièges opérationnels et sécurité

- **Entrées trop larges** : `unix:uid:0` donne l'identité à root et à tous les processus root du nœud ; `k8s:sa:default` donne l'identité à tous les Pods utilisant le ServiceAccount par défaut. Utilisez au moins deux sélecteurs et vérifiez les entrées périodiquement (`spire-server entry show`).
- **Agent partagé entre tenants** : si des charges de tenants différents partagent le même agent et le même réseau, une charge compromise peut tenter d'usurper les sélecteurs d'une autre. Séparez les nœuds/agents par tenant critique, utilisez des politiques Kubernetes strictes (interdiction de `hostPID`, `hostNetwork`, montage du socket de l'agent) et des sélecteurs fins.
- **Socket Workload API exposé** : ne montez jamais le socket de l'agent dans un conteneur non fiable sans contrôle ; un conteneur qui peut s'y connecter peut obtenir une identité selon ses sélecteurs. Restreignez par UID/GID et politiques de sécurité.
- **Certificats copiés sur disque** : si une application utilise `spiffe-helper` ou un sidecar pour écrire les fichiers, elle doit recharger les fichiers lors de la rotation (surveillance d'événements, SIGHUP). Un processus qui garde le certificat en mémoire au-delà de son TTL échoue.
- **Horloge** : les SVID et JWT sont courts ; une dérive d'horloge de plusieurs minutes provoque des refus. Utilisez NTP/chrony et surveillez le décalage.
- **Audit** : activez la journalisation d'audit SPIRE si votre version la propose (`audit_log_enabled = true` dans le bloc `server`, à vérifier) et exportez les journaux vers un collecteur. Corrélez les événements d'attestation, de création d'entrée et d'éviction.
- **Sauvegarde/DR** : sauvegardez la base du serveur et les clés de CA ; sans elles, recréer un trust domain invalide tous les SVID et impose une rotation coordonnée. Testez la restauration et la reprise des agents.

## 4.7 TP 3 : SPIRE en local : entrées, X.509-SVID, JWT-SVID, refus et rotation

**Objectif** : lancer un serveur et un agent SPIRE en local, attester l'agent avec un join token, enregistrer une charge par UID, obtenir un X.509-SVID et un JWT-SVID, vérifier l'identité, prouver qu'une autre identité n'est pas délivrée, observer la rotation, et comparer avec une identité cloud.

**Prérequis** : binaires `spire-server` et `spire-agent` installés et vérifiés (release GitHub, empreinte SHA-256 contrôlée), `openssl`, `jq`, `python3`, ports locaux libres. Durée : 45 à 60 minutes. Tout se passe sous votre UID, sans root.

### Étape 1 : Préparer les binaires et les répertoires

```bash
spire-server -version
spire-agent -version
mkdir -p ~/lab-identites-pki/tp3/spire/{data/server,data/agent,config,x509,jwt,x509-rot}
cd ~/lab-identites-pki/tp3/spire
```

**Lecture pas à pas** :

- Les commandes `-version` confirment que les binaires sont exécutables ; notez la version pour vérifier les options utilisées (certaines options d'audit ou de fédération sont récentes).
- Les répertoires séparent les données du serveur, de l'agent, les configurations et les preuves (SVID, JWT).
- **Piège** : ne lancez pas deux serveurs SPIRE sur la même machine avec les mêmes sockets par défaut (`/tmp/spire-server/private/api.sock` et `/tmp/spire-agent/public/api.sock`). Vérifiez qu'aucun processus SPIRE ne tourne (`pgrep -a spire`).

### Étape 2 : Configurer et démarrer le serveur

Créez `config/server.conf` :

```hcl
server {
  bind_address = "127.0.0.1"
  bind_port = "8081"
  trust_domain = "example.org"
  data_dir = "./data/server"
  log_level = "DEBUG"
  socket_path = "/tmp/spire-server/private/api.sock"
  default_x509_svid_ttl = "1h"
  default_jwt_svid_ttl = "5m"
  audit_log_enabled = true
}

plugins {
  DataStore "sql" {
    plugin_data {
      database_type = "sqlite3"
      connection_string = "./data/server/datastore.sqlite3"
    }
  }
  NodeAttestor "join_token" {
    plugin_data {}
  }
  KeyManager "disk" {
    plugin_data {
      keys_path = "./data/server/keys.json"
    }
  }
}
```

```bash
spire-server run -config config/server.conf > server.log 2>&1 &
echo $! > server.pid
for i in $(seq 1 30); do [ -S /tmp/spire-server/private/api.sock ] && break; sleep 1; done
spire-server bundle show -format pem > bundle.crt
head -2 bundle.crt
```

**Lecture pas à pas** :

- `bind_address` reste sur loopback pour le lab ; en production, le serveur écoute sur un réseau dédié avec mTLS (le trafic agent→serveur est déjà authentifié par les SVID/attestation, mais le transport doit être protégé).
- `trust_domain = "example.org"` est le domaine de lab ; tous les SPIFFE ID auront ce préfixe.
- `DataStore "sql"` avec SQLite est adapté au lab ; en production, utilisez PostgreSQL (ou MySQL) pour la haute disponibilité et les sauvegardes.
- `NodeAttestor "join_token"` accepte les jetons d'amorçage générés par le serveur ; `KeyManager "disk"` stocke les clés de signature sur disque (lab). En production, un KMS/HSM ou Vault via KeyManager est préférable.
- `audit_log_enabled = true` active l'audit si votre version le supporte ; vérifiez avec `spire-server run -help` ou la documentation de votre version. En cas d'erreur « unknown field », retirez la ligne pour ce lab.
- `spire-server bundle show` doit afficher un certificat PEM ; c'est le bundle initial que l'agent utilisera pour vérifier le serveur.
- **Piège** : si le socket n'apparaît pas, lisez `server.log`. Les causes fréquentes sont un répertoire de données non accessible, un port occupé ou une erreur de syntaxe HCL.

### Étape 3 : Configurer, attester et démarrer l'agent

Créez `config/agent.conf` :

```hcl
agent {
  data_dir = "./data/agent"
  log_level = "DEBUG"
  server_address = "127.0.0.1"
  server_port = "8081"
  socket_path = "/tmp/spire-agent/public/api.sock"
  trust_bundle_path = "./bundle.crt"
  trust_domain = "example.org"
}

plugins {
  NodeAttestor "join_token" {
    plugin_data {}
  }
  KeyManager "disk" {
    plugin_data {
      directory = "./data/agent"
    }
  }
  WorkloadAttestor "unix" {
    plugin_data {}
  }
}
```

```bash
TOKEN=$(spire-server token generate -ttl 600 | awk '/Token:/{print $2}')
test -n "$TOKEN" || { echo "Token vide"; exit 1; }
spire-agent run -config config/agent.conf -joinToken "$TOKEN" > agent.log 2>&1 &
echo $! > agent.pid
for i in $(seq 1 30); do [ -S /tmp/spire-agent/public/api.sock ] && break; sleep 1; done
spire-server agent list
AGENT_ID=$(spire-server agent list | awk '/spiffe:\/\//{print $1; exit}')
echo "AGENT_ID=$AGENT_ID"
test -n "$AGENT_ID" || { echo "Agent non attesté"; exit 1; }
```

**Lecture pas à pas** :

- `trust_bundle_path` donne à l'agent le bundle initial pour vérifier le serveur ; sans lui, l'agent ne peut pas s'attester de manière sûre (l'option `insecure_bootstrap` est réservée au développement).
- Le join token est à usage unique et expire après 600 s ; l'agent le présente au serveur et obtient son identité d'agent (`spiffe://example.org/spire/agent/join_token/<...>`).
- `spire-server agent list` doit montrer l'agent attesté ; `AGENT_ID` récupère son SPIFFE ID réel, qui servira de `parentID` aux entrées de charge. Ne codez pas en dur l'identifiant du join token : le serveur en génère un.
- **Piège** : un token déjà utilisé ou expiré fait échouer l'attestation. Consultez `agent.log` et `server.log`. En production, un join token ne doit jamais être réutilisé et l'attestation doit reposer sur la plateforme (IID cloud, TPM, PSAT Kubernetes).

### Étape 4 : Enregistrer la charge et obtenir un X.509-SVID

```bash
spire-server entry create \
  -parentID "$AGENT_ID" \
  -spiffeID spiffe://example.org/workload/payments \
  -selector "unix:uid:$(id -u)" \
  -dns payments.lab.internal \
  -x509SVIDTTL 120 -jwtSVIDTTL 300

spire-server entry create \
  -parentID "$AGENT_ID" \
  -spiffeID spiffe://example.org/workload/other \
  -selector "unix:uid:424242" \
  -x509SVIDTTL 120

spire-server entry show
spire-agent api fetch x509 -write ./x509
ls -l x509
openssl x509 -in x509/svid.0.pem -noout -subject -issuer -dates -serial \
  -ext subjectAltName,extendedKeyUsage
openssl verify -CAfile x509/bundle.0.pem x509/svid.0.pem
```

**Lecture pas à pas** :

- La première entrée associe le SPIFFE ID `payments` à tout processus de votre UID sur ce nœud (sélecteur `unix:uid:<votre uid>`), avec TTL X.509 de 120 s pour observer la rotation et TTL JWT de 300 s. `-dns` ajoute un SAN DNS en plus de l'URI SPIFFE.
- La seconde entrée `other` utilise un UID fictif 424242 : aucun processus de votre session ne doit l'obtenir. Elle sert de test négatif et d'exemple d'isolation.
- `api fetch x509 -write ./x509` écrit `svid.0.pem`, `svid.0.key` et `bundle.0.pem` pour la ou les identités autorisées. Avec une seule entrée correspondante, seul `svid.0.*` apparaît.
- `openssl x509` doit montrer `URI:spiffe://example.org/workload/payments` dans les SAN ; c'est l'identité à utiliser pour l'autorisation. La vérification avec le bundle doit renvoyer `OK`.
- **Piège** : l'identité est dans l'URI SAN, pas dans le CN. Si votre application extrait le CN pour autoriser, elle n'utilise pas SPIFFE correctement. Vérifiez aussi que la clé privée `x509/svid.0.key` a des permissions restrictives (`chmod 600` si nécessaire ; SPIRE les crée normalement en 0600).

### Étape 5 : JWT-SVID, validation et test négatif

```bash
spire-agent api fetch jwt -audience payments.lab.internal > jwt/jwt.txt
cat jwt/jwt.txt
JWT=$(grep -oE 'eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+' jwt/jwt.txt | head -1)
test -n "$JWT" || { echo "JWT vide"; exit 1; }
python3 - "$JWT" <<'PY'
import base64, json, sys
p = sys.argv[1].split('.')[1]
p += '=' * (-len(p) % 4)
print(json.dumps(json.loads(base64.urlsafe_b64decode(p)), indent=2))
PY
spire-agent api validate jwt -audience payments.lab.internal -svid "$JWT"
spire-agent api validate jwt -audience evil.lab.internal -svid "$JWT" || true
spire-agent api fetch jwt -spiffeID spiffe://example.org/workload/other \
  -audience payments.lab.internal || true
```

**Lecture pas à pas** :

- `api fetch jwt` demande un JWT pour l'audience indiquée ; le JWT est signé par la clé JWT du trust domain et contient `sub` = SPIFFE ID, `aud`, `exp`, `iat`.
- Le script Python décode le payload sans le vérifier (lecture pédagogique) : vérifiez `sub`, `aud` et la durée. Le décodage ne remplace pas la validation cryptographique.
- `api validate jwt` valide le jeton via la Workload API de l'agent (signature, audience, expiration) : la première commande doit réussir, la seconde (mauvaise audience) doit échouer. Le refus attendu pour `evil.lab.internal` est une erreur d'audience invalide.
- La dernière commande demande un JWT pour l'identité `other` que votre processus n'est pas autorisé à obtenir : elle doit échouer (`no identity issued` ou refus équivalent). C'est la preuve que l'attestation et les entrées limitent l'émission.
- **Piège** : un JWT-SVID est un jeton porteur. Ne le loguez pas, ne le mettez pas dans une URL, et utilisez des audiences distinctes par service destinataire. En production, préférez mTLS lorsque c'est possible et gardez des TTL de quelques minutes.

### Étape 6 : Observer la rotation et tester l'éviction

```bash
SERIAL1=$(openssl x509 -in x509/svid.0.pem -noout -serial)
echo "SERIAL1=$SERIAL1"
sleep 70
spire-agent api fetch x509 -write ./x509-rot
SERIAL2=$(openssl x509 -in x509-rot/svid.0.pem -noout -serial)
echo "SERIAL2=$SERIAL2"
test "$SERIAL1" != "$SERIAL2" && echo "ROTATION OK" || echo "Attendre encore (rotation a mi-vie)"
openssl x509 -in x509-rot/svid.0.pem -noout -dates -serial
```

**Lecture pas à pas** :

- Avec un TTL de 120 s, SPIRE renouvelle le SVID à mi-vie (environ 60 s) ; après 70 s, un nouveau SVID doit avoir un numéro de série différent. Selon la version et le cache de l'agent, un délai supplémentaire peut être nécessaire ; la sortie vous indique s'il faut attendre encore.
- Les dates `notBefore`/`notAfter` montrent la nouvelle fenêtre de validité ; le numéro de série change à chaque émission.
- **Test négatif de révocation** : après avoir noté les identifiants, vous pouvez évincer l'agent avec `spire-server agent evict -spiffeID "$AGENT_ID"`. L'agent ne peut plus obtenir de nouveaux SVID ; les SVID déjà émis restent valides jusqu'à leur expiration (120 s ici), ce qui illustre pourquoi les TTL courts sont essentiels. Après éviction, un nouveau `spire-agent run` avec un nouveau join token serait nécessaire (ne le faites qu'en fin de TP, ou dans un second terminal, car l'agent existant s'arrêtera de synchroniser).
- **Piège** : la rotation n'est pas instantanée pour les applications qui ont copié le certificat ; elles doivent recharger le fichier ou utiliser la Workload API en continu.

### Étape 7 : Comparer avec une identité cloud (exercice guidé)

Sans créer de ressources cloud, rédigez un tableau comparatif pour un service `payments` déployé sur EKS, GKE et Azure Kubernetes Service :

1. Quel mécanisme atteste le Pod auprès du fournisseur (IRSA/Pod Identity, Workload Identity, Azure Workload Identity) ?
2. Quelle est la durée de vie du jeton ou des credentials, et comment sont-ils renouvelés ?
3. Comment le service obtient-il un secret applicatif (Vault, KMS, secret manager) et comment Vault vérifie-t-il l'identité cloud ?
4. Quels sont les points de panne (metadata service, IMDS, contrôleur, webhook) et comment les détecter ?
5. Pourquoi SPIRE faciliterait-il une migration multi-cloud ou un retour à un datacenter ?

**Attendu** : un tableau où chaque cloud a une preuve d'identité native courte, un point d'échange vers les secrets, et une limite de portabilité. La conclusion doit être que l'identité cloud est excellente dans son cloud, mais que SPIRE fournit un plan de contrôle d'identité homogène, avec des échanges explicites vers les IAM cloud, et que les deux doivent être inventoriés et fédérés plutôt que juxtaposés sans contrôle.

### Critères de réussite

- [ ] Le serveur SPIRE démarre avec SQLite, le bundle est affiché et l'agent est attesté par join token.
- [ ] L'agent apparaît dans `spire-server agent list` et `AGENT_ID` est récupéré dynamiquement.
- [ ] L'entrée `payments` correspond à votre UID et possède les TTL 120 s / 300 s.
- [ ] `spire-agent api fetch x509` produit un SVID avec URI SAN `spiffe://example.org/workload/payments` et un bundle valide.
- [ ] `openssl verify` renvoie `OK` pour le SVID avec le bundle.
- [ ] Le JWT-SVID est décodé, `sub` correspond au SPIFFE ID, et la validation réussit pour la bonne audience et échoue pour une mauvaise audience.
- [ ] La demande de JWT pour `other` échoue (preuve de refus).
- [ ] La rotation produit un numéro de série différent après le délai de mi-vie.
- [ ] Les fichiers de clés sont en permissions restrictives et les journaux ne contiennent pas de clé privée.
- [ ] Les processus de lab sont arrêtés et les répertoires de lab supprimés.

### Nettoyage

```bash
kill "$(cat agent.pid)" "$(cat server.pid)" 2>/dev/null || true
cd ~
rm -rf ~/lab-identites-pki/tp3
# Si aucun autre SPIRE ne tourne sur la machine :
rm -rf /tmp/spire-agent /tmp/spire-server
```

> **Erreur de débutant**
> Démarrer l'agent avec `insecure_bootstrap = true` en croyant que cela simplifie la production, ou réutiliser le même join token pour plusieurs agents. L'agent ne vérifie alors pas le serveur et un homme du milieu peut prendre le contrôle de l'identité. En production, utilisez une attestation de nœud forte et un bootstrap contrôlé ; en lab, le join token est acceptable parce que le risque est limité au poste jetable.

## 4.8 Quiz

1. Quelle est la différence entre un X.509-SVID et un JWT-SVID ? Dans quels cas utilisez-vous l'un plutôt que l'autre ?
2. Pourquoi un sélecteur `unix:uid:$(id -u)` seul peut-il être dangereux sur un serveur multi-utilisateurs ? Comment le renforcer ?
3. Que se passe-t-il pour les SVID déjà émis lorsqu'on supprime une entrée ou qu'on évince un agent ? Pourquoi les TTL courts sont-ils critiques ?
4. Pourquoi la fédération entre trust domains ne suffit-elle pas à autoriser un partenaire ? Quel mécanisme faut-il en plus ?
5. Comparez SPIRE et AWS IRSA pour l'identification d'un Pod. Quels critères vous feraient choisir SPIRE, IRSA, ou les deux ?

<details>
<summary>Réponses</summary>

1. L'X.509-SVID est un certificat court avec le SPIFFE ID dans l'URI SAN, utilisé en mTLS (authentification mutuelle, chiffrement, liaison de canal). Le JWT-SVID est un jeton signé court, porteur, adapté aux appels HTTP/gRPC sans mTLS ou aux API qui valident des JWT. On préfère X.509-SVID quand les deux extrémités peuvent faire mTLS et que l'on veut une identité liée au canal ; on utilise JWT-SVID pour traverser des proxys/L7, appeler une API qui n'accepte que des JWT, ou avec une audience explicite, en sachant qu'il est rejouable jusqu'à expiration.

2. Parce que tous les processus du même UID (par exemple root ou un compte de service partagé) obtiennent alors la même identité ; un processus compromis peut usurper le service. Renforcez avec des sélecteurs supplémentaires (groupe, chemin binaire et hash si activé, label de conteneur, namespace et ServiceAccount Kubernetes), des UID dédiés par service, un agent par nœud/tenant, et des contrôles d'accès sur le socket Workload API.

3. La suppression d'une entrée empêche l'émission de nouveaux SVID pour cette identité ; l'éviction de l'agent empêche l'agent de se resynchroniser et d'obtenir de nouveaux SVID. Les SVID déjà émis restent vérifiables jusqu'à leur expiration (et les pairs peuvent continuer à les accepter s'ils n'ont pas d'autre source de révocation). Les TTL courts limitent cette fenêtre ; c'est pourquoi on combine TTL courts, suppression d'entrée/éviction, et rotation des clés de CA en cas de compromission grave.

4. La fédération permet à un domaine de vérifier les bundles/SVID d'un autre domaine, mais elle n'accorde aucun droit automatique. Il faut en plus : une entrée de charge avec `-federatesWith` pour recevoir le bundle fédéré, et une politique d'autorisation côté service qui accepte explicitement certaines SPIFFE ID fédérées pour certaines actions. Sans politique, le service refuse (ou accepte tout, ce qui serait une erreur).

5. IRSA est natif AWS, simple à opérer dans AWS, et intègre les rôles IAM ; il ne fonctionne pas hors AWS et reste lié au modèle IAM. SPIRE est portable (AWS, GCP, Azure, datacenter, Kubernetes, VM), fournit X.509 et JWT, et permet une identité homogène et fédérée, au prix d'exploiter serveur, agents, base et CA. Choisissez IRSA seul si tout est dans AWS et que les besoins sont couverts ; SPIRE si vous avez du multi-cloud/hybride, des charges hors cloud, ou un besoin d'identité uniforme et de fédération. Souvent, les deux coexistent : SPIRE pour l'identité de charge et l'échange vers des rôles IAM via des mécanismes fédérés.

</details>
<!-- DETAIL:FIN -->
