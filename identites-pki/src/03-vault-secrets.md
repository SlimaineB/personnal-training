# Module 3 : Gestion des secrets avec Vault

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Un gestionnaire de secrets comme **Vault** (HashiCorp Vault) ou **OpenBao**, son fork open source, résout trois problèmes à la fois : le stockage chiffré, le contrôle d'accès centralisé et l'émission de secrets à durée de vie limitée. Il ne rend pas une architecture sûre à lui seul : une application qui journalise ses secrets ou un compte humain partagé restent des failles, même avec le meilleur coffre du monde. Un Vault mal administré, avec un root token partagé, des politiques trop larges et l'audit désactivé, donne surtout l'illusion de la sécurité et concentre tous les secrets au même endroit, ce qui augmente le rayon d'explosion.

## 2. L'intuition

> **À retenir** : Vault stocke, contrôle et émet des secrets courts, mais il ne sécurise pas une application mal écrite. Séparez les usages, privilégiez les secrets dynamiques, écrivez des politiques par chemin et par environnement, authentifiez les charges par leur plateforme, testez les refus et restaurez les sauvegardes avec les clés de scellement.

## 3. La construction mentale

![Carte du chapitre : Module 3 : Gestion des secrets avec Vault](assets/parcours/03-vault-secrets.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **3.1 Ce que le coffre doit porter, et ce qu'il ne doit pas porter**
- **3.2 Architecture, scellement et haute disponibilité**
- **3.3 Authentifier les humains et les charges**
- **3.4 Politiques, moteurs et exploitation**

## 4. Le mécanisme réel

### 3.1 Ce que le coffre doit porter, et ce qu'il ne doit pas porter

Tous les secrets ne se valent pas, et tous ne doivent pas finir dans le même outil. La première étape est un inventaire qui associe à chaque secret un propriétaire, un usage, un consommateur, une durée de vie et une méthode de révocation. Une clé d'API de courtier ou de marché peut vivre dans un moteur clé-valeur avec un propriétaire identifié et une rotation de 30 à 90 jours. Un mot de passe de base de données mérite mieux : le moteur de base de données génère des comptes éphémères d'une heure à 24 heures, à condition que la base sache créer et révoquer ces comptes. Un certificat TLS interne peut être émis par le moteur PKI, cert-manager ou SPIRE. Une clé de chiffrement de données (DEK) ne doit jamais être stockée en clair : elle est enveloppée par une clé de chiffrement de clés (KEK) dans un KMS ou un HSM.

| Type de secret | Bonne cible | Remarque |
|---|---|---|
| Mot de passe humain | Annuaire ou SSO avec MFA | Pas Vault : il sert aux secrets applicatifs et machine |
| Mot de passe de base | Moteur Database, secret dynamique | Éviter les comptes partagés |
| Certificat TLS interne | Moteur PKI, cert-manager ou SPIRE | Durée courte, renouvellement automatique |
| Clé de chiffrement de données | KMS, HSM ou Transit en enveloppe | Jamais en clair dans une base de secrets |
| Secret d'amorçage d'une charge | Identité de plateforme (ServiceAccount, IAM, SPIRE, AppRole contraint) | C'est le secret zéro, à protéger par la plateforme |
| Clé privée de CA racine | HSM hors ligne | Vault PKI peut gérer les intermédiaires |

Avant de mettre un secret dans Vault, posez trois questions opérationnelles : qui doit le lire, qui doit le faire tourner et comment prouver qu'il a été révoqué ? Si vous ne pouvez pas répondre, le problème n'est pas l'outil mais la gouvernance. Le **root token** (jeton total) ne doit jamais servir à l'exploitation courante : il viole le moindre privilège, rend l'audit inattribuable et ne peut pas être révoqué sans perdre l'administration. Créez des administrateurs nominatifs à durée courte, puis révoquez le root token ou conservez-le scellé pour les seuls cas de récupération.

### 3.2 Architecture, scellement et haute disponibilité

Vault chiffre les données avant de les écrire dans son backend de stockage (fichier, Raft ou Consul). La **clé de chiffrement de la barrière** (barrier key) protège les données, elle-même est chiffrée par une **clé maîtresse** (master key), protégée par les parts **Shamir** ou par une clé KMS d'**auto-unseal**. Le principe du **barrier** est que le backend ne voit que des octets chiffrés : voler le stockage ne suffit pas sans les clés de scellement. Lorsque Vault est **scellé** (sealed), la clé maîtresse n'est pas disponible et toutes les opérations sont refusées ; le déscellement fournit les parts Shamir (par exemple deux parts sur trois) ou la clé KMS.

Chaque requête traverse le listener TLS, l'authentification, l'évaluation de la politique sur le chemin et l'opération, le moteur de secrets, puis la journalisation d'audit. Un Vault de production est un système de niveau zéro : le superviser comme une passerelle de trading signifie surveiller l'état `sealed`, la latence, les erreurs 5xx, l'espace disque d'audit, l'âge des sauvegardes, l'expiration des baux et les refus. Sans auto-unseal, un simple redémarrage de nœud peut devenir une panne prolongée si la procédure de déscellement n'est pas documentée et testée.

En mode Raft haute disponibilité, un nœud est actif et les autres sont en veille ; un répartiteur sonde `/v1/sys/health` pour diriger le trafic. Trois nœuds dans trois zones de disponibilité, avec disques persistants chiffrés, constituent un minimum raisonnable. Il faut documenter les objectifs de reprise : par exemple une perte de données maximale de 15 minutes (RPO) et un temps de reprise de 30 minutes (RTO). Les sauvegardes Raft sont des instantanés chiffrés qu'il faut stocker hors du compte, avec un contrôle d'accès distinct, et tester par une restauration réelle dans un cluster isolé. Un instantané restauré avec les clés de scellement peut aussi réintroduire des secrets révoqués entre-temps : la procédure doit prévoir cette vérification.

Le **scellement en incident** coupe immédiatement l'accès aux secrets, y compris pour les applications, et peut donc arrêter le trading. C'est une décision de crise à prendre avec les responsables métier et sécurité. Le scellement n'est pas une remédiation : il achète du temps. La bonne réaction combine révocation sélective des jetons et baux concernés, suppression des rôles d'authentification compromis, rotation des secrets exposés et révocation des certificats émis.

### 3.3 Authentifier les humains et les charges

Vault n'accorde aucun droit sans authentification. Chaque méthode a son cas d'usage et ses pièges. Le jeton Vault est réservé à l'administration ou à des cas particuliers, avec une durée courte et une révocation possible. **AppRole** convient aux charges hors Kubernetes, machines virtuelles et CI : le client présente un `role_id`, qui n'est pas secret, et un `secret_id`, qui l'est. Le `secret_id` doit être livré par un canal sûr, à usage unique, avec une durée de 60 à 600 secondes, éventuellement enveloppé dans un **response wrapping token** à courte durée. Ne mettez jamais ces valeurs dans une image Docker ou un dépôt Git.

La méthode **Kubernetes** permet à un Pod de présenter le jeton de son ServiceAccount ; Vault interroge ensuite l'API Kubernetes via `TokenReview`. Le rôle doit lier précisément le namespace et le nom du ServiceAccount, avec un émetteur (`issuer`) correct. Un rôle avec `bound_service_account_names="*"` et `bound_service_account_namespaces="*"` transforme n'importe quel Pod du cluster en client Vault. La méthode **JWT/OIDC** valide un jeton par JWKS et par claims, ce qui convient aux charges cloud, aux pipelines et aux humains via un flux navigateur. Les méthodes cloud (AWS, GCP, Azure) vérifient l'identité de la plateforme ; la confiance dans les métadonnées doit être limitée (IMDSv2, Workload Identity). Les certificats TLS conviennent aux machines, et LDAP ou OIDC aux humains, avec MFA gérée par l'IdP.

Les jetons portent des politiques, un TTL, éventuellement un `max_ttl`, et un accessor. `vault token lookup` affiche `ttl`, `policies` et `renewable`. Un jeton orphelin, sans parent, survit à la révocation de son parent : à éviter sauf besoin précis. `vault token renew` prolonge dans la limite du `max_ttl` ; `vault token revoke` ou `vault lease revoke` coupe l'accès. En incident, on peut révoquer par accessor sans exposer le jeton : `vault token revoke -accessor <accessor>`. Le **bail** (lease) est la durée de vie attachée à un secret dynamique ou à un jeton ; à expiration, le secret devient invalide, et le client doit renouveler ou redemander plutôt que mettre indéfiniment en cache.

### 3.4 Politiques, moteurs et exploitation

Une politique Vault est un ensemble de règles HCL sur des chemins et des capacités : `create`, `read`, `update`, `patch`, `delete`, `list`, `sudo`, `deny`. Par défaut, tout est refusé. En KV v2, les chemins API contiennent `/data/` pour les valeurs et `/metadata/` pour les versions et métadonnées : écrire `path "kv/payments/*"` ne correspond à rien d'utile. Une application de paiement lit `kv/data/payments/*` avec `read`, liste `kv/metadata/payments` avec `list`, et utilise Transit via `update` sur `transit/encrypt/payments` et `transit/decrypt/payments` sans jamais pouvoir lire ni faire tourner la clé. Pour vérifier une politique, n'utilisez jamais le root token : `vault token capabilities -self <chemin>` avec un jeton de test montre `read` ou `deny` attendu. Toute règle avec un préfixe large, `sudo`, ou toutes les capacités sur un même chemin doit être justifiée.

Les moteurs de secrets couvrent des besoins distincts. **KV v2** conserve plusieurs versions avec suppression logique et destruction réelle : `delete` marque une version supprimée mais récupérable, `destroy` l'efface, `undelete` la restaure. Le versionnement permet aussi l'écriture conditionnelle avec `cas` pour éviter les écrasements concurrents. **Database** génère des utilisateurs éphémères via des instructions de création et de révocation ; la chaîne de connexion doit utiliser `sslmode=verify-full` pour vérifier le certificat du serveur, et non `require` qui chiffre sans authentifier. **Transit** chiffre et déchiffre côté serveur sans exposer la clé : le texte chiffré porte un préfixe de version, par exemple `vault:v1:`, et la rotation crée une nouvelle version de clé que l'on peut appliquer aux anciens chiffrés avec `rewrap`. **PKI** émet des certificats courts à condition que le rôle restreigne les domaines autorisés, les types de clés, les usages et les durées ; un rôle avec `allow_any_name` et `allow_bare_domains` peut signer n'importe quel nom.

L'audit device enregistre les requêtes et réponses avec un identifiant de corrélation ; les champs sensibles sont hachés en HMAC, tandis que le chemin, l'opération, l'identité et l'horodatage restent lisibles. Activez au moins deux destinations et surveillez l'espace disque : si un device d'audit échoue, Vault peut refuser les requêtes en mode fail-closed. `log_raw = true` désactive le hachage et ne doit servir qu'à un diagnostic temporaire. Les sauvegardes Raft ne remplacent pas la sauvegarde des clés de scellement ou de la politique KMS : sans elles, l'instantané est inutilisable. Testez la restauration, mesurez le RTO réel et conservez les clés de scellement séparément, avec double possession.

Parmi les pièges fréquents : donner `read` sur `kv/data/*` à toutes les applications, tester une politique avec le root token, laisser un rôle Kubernetes trop large, oublier que les jetons et les baux expirent, ou croire qu'une rotation de clé Transit rechiffre automatiquement les données. Un coffre bien tenu est un coffre dont on peut prouver les refus autant que les accès.

## 5. L'application

**Objectifs du chapitre**

- déployer un Vault non-dev en conteneur, l'initialiser, le désceller avec Shamir, activer KV v2, créer une politique minimale, authentifier une charge par AppRole, émettre un secret via Transit et un certificat PKI, prouver un accès refusé, lire l'audit, sceller et désceller.

**Mise en pratique guidée**

- **3.7 TP 2 : Vault en lab : KV v2, AppRole, moindre privilège, Transit, audit, scellement** — déployer un Vault non-dev en conteneur, l'initialiser, le désceller avec Shamir, activer KV v2, créer une politique minimale, authentifier une charge par AppRole, émettre un secret via Transit et un certificat PKI, prouver un accès refusé, lire l'audit, sceller et désceller.
  - Étapes : Étape 1 : Démarrer Vault en mode serveur · Étape 2 : Initialiser et sceller/désceller (Shamir 2/3) · Étape 3 : KV v2, secrets, politique minimale · Étape 4 : AppRole et preuve d'accès refusé

## 6. La vérification

1. Pourquoi un backend de stockage chiffré ne dispense-t-il pas de protéger les parts Shamir ou la clé d'auto-unseal ?
2. Un service doit lire `kv/data/payments/db` mais la politique accorde `path "kv/payments/*" { capabilities = ["read"] }`. Que se passe-t-il et pourquoi ?
3. Quelle est la différence entre `vault kv delete` et `vault kv destroy` ? Quel droit faut-il pour chacun ?
4. Pourquoi un `secret_id` AppRole à usage unique et TTL court est-il préférable à un mot de passe statique dans une variable d'environnement ? Quelles limites subsistent ?
5. Que se passe-t-il si tous les audit devices échouent ? Quelles mesures de surveillance et d'exploitation prenez-vous ?

<details>
<summary>Réponses</summary>

1. Le backend ne contient que des données chiffrées par le barrier, dont la clé est protégée par la clé maîtresse. Sans les parts Shamir (ou la clé KMS d'auto-unseal), le backend volé est inutilisable ; inversement, si un attaquant obtient le backend et les parts de déscellement, il peut déchiffrer. Les deux doivent donc être protégés séparément, avec des contrôles d'accès distincts et des sauvegardes testées.

2. La requête échoue avec `403 permission denied`. En KV v2, les données sont à l'API `kv/data/payments/db` ; la règle `kv/payments/*` ne correspond pas à ce chemin. Il faut `path "kv/data/payments/*" { capabilities = ["read"] }` (et éventuellement `kv/metadata/...` pour lister). Le test doit se faire avec un jeton non-root via `vault token capabilities -self kv/data/payments/db`.

3. `delete` effectue une suppression logique : la version est marquée supprimée, mais récupérable par `undelete` et toujours présente dans les métadonnées jusqu'à destruction/purge. `destroy` efface définitivement les données de la version. Les droits correspondants sont sur `kv/delete/...` et `kv/destroy/...` (et `kv/undelete/...` pour restaurer) ; une application ne devrait généralement pas avoir `destroy`.

4. Parce que le `secret_id` est éphémère, à usage unique et limité par TTL : sa fuite a une fenêtre d'exploitation courte, et chaque livraison est traçable. Un mot de passe statique en variable d'environnement peut fuiter dans les logs, les dumps de processus, les images ou les sauvegardes et rester valide indéfiniment. Limites : il faut un canal de livraison sûr pour le `secret_id` (orchestrateur, wrapping), l'identité de la charge reste dépendante de la sécurité de l'orchestrateur et du secret zero, et un jeton Vault volé reste utilisable jusqu'à son TTL sauf révocation.

5. Si tous les audit devices échouent, Vault refuse les requêtes (fail-closed) pour ne pas laisser des actions non journalisées : c'est une panne de service. Mesures : au moins deux devices sur des supports/serveurs distincts, surveillance de l'espace disque et de la santé, rotation testée, collecte externe (syslog/socket) avec buffer, alertes sur échec d'écriture, procédure de dégradation documentée et testée. On ne désactive pas l'audit pour « rétablir le service » sans décision explicite et tracée.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
**Durée** : 4 h avec TP · **Objectif** : comprendre l'architecture de Vault/OpenBao, modéliser ses usages (KV, dynamique, Transit, PKI), écrire des politiques de moindre privilège, authentifier des charges, auditer et exploiter le scellement/déscellement.
**Prérequis** : modules 1 et 2, Docker ou binaire Vault/OpenBao, `jq`, notions de base de données et de TLS.

## 3.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> **Ce qu'il faut maîtriser avant de commencer** : la différence entre identité et secret, la lecture d'un fichier HCL ou JSON, le principe du moindre privilège, les notions de TTL et de rotation, et le cycle de vie d'une clé (module 1). Aucune connaissance préalable de Vault n'est requise, mais sachez ce qu'est une API HTTP et un jeton.
>
> | Terme | Définition précise | Piège ou confusion fréquente |
> |---|---|---|
> | **Vault / OpenBao** | Système de gestion de secrets et d'identités par API, avec stockage chiffré, politiques, authentification et audit. OpenBao est le fork open source (MPL 2.0) de Vault (licence BUSL 1.1) | Les deux sont très proches mais les versions, modules et fonctionnalités entreprise diffèrent : testez et épinglez une version |
> | **Barrier** | Couche de chiffrement qui protège les données au repos dans le backend de stockage | Le backend (fichier, Raft, Consul) ne voit que des données chiffrées ; le protéger ne remplace pas le contrôle d'accès |
> | **Scellé / déscellé (sealed/unsealed)** | État où la clé maîtresse n'est pas disponible : Vault refuse les opérations. Le déscellement fournit les parts de clé ou la clé KMS | Un Vault scellé est indisponible ; un Vault non scellé mais root token fuité est tout aussi dangereux |
> | **Shamir** | Partage de la clé de déchiffrement en N parts avec un seuil K : il faut K parts pour désceller | Les parts ne doivent pas être stockées ensemble sur le même serveur ; en production, préférez l'auto-unseal KMS/HSM |
> | **Auto-unseal** | Délégation du déscellement à un KMS/HSM (clé de scellement externe) | Facilite la disponibilité mais déplace le secret critique vers le KMS : protégez ses politiques et son accès |
> | **Méthode d'authentification (auth method)** | Mécanisme qui authentifie un humain ou une charge et émet un jeton Vault avec des politiques | Une auth method activée n'accorde rien tant qu'un rôle/politique ne le permet pas ; un rôle trop large annule le bénéfice |
> | **Politique (policy)** | Ensemble de règles HCL sur des chemins et des capacités (read, update, delete, list, sudo, deny) | Par défaut tout est refusé, mais une règle `kv/*` ne donne pas accès à `kv/data/...` : le chemin réel compte |
> | **Jeton (token)** | Preuve d'accès Vault, avec politiques, TTL, accès à des parents éventuels | Un jeton est porteur : s'il fuit, il agit jusqu'à expiration/révocation ; le root token ne doit jamais être utilisé au quotidien |
> | **TTL / lease** | Durée de vie d'un jeton, d'un secret dynamique ou d'un bail, renouvelable ou non | Un bail expiré invalide le secret ; les clients doivent renouveler ou redemander, pas mettre en cache indéfiniment |
> | **KV v2** | Moteur clé-valeur versionné : données, métadonnées, suppression logique et destruction | Les chemins API sont `kv/data/...` et `kv/metadata/...` ; confondre les deux est l'erreur de politique la plus fréquente |
> | **Secret dynamique** | Identifiant généré à la demande pour une ressource (base de données, certificat, cloud) avec TTL et révocation | Un secret dynamique n'est pas magique : la base doit être configurée, et la révocation doit être testée |
> | **Transit** | Moteur de chiffrement/signature « encryption as a service » : la clé reste dans Vault | Utilisez-le pour des données modestes ou comme KEK (enveloppe) ; ne faites pas transiter de grands volumes sans dimensionner |
> | **PKI (moteur)** | Moteur qui émet des certificats à la demande depuis une CA gérée par Vault | Le moteur PKI ne remplace pas une CA racine hors ligne si vous avez besoin d'une séparation forte ; il peut être une intermédiaire |
> | **Audit device** | Destination des journaux d'audit (fichier, syslog, socket) ; les champs sensibles sont hachés (HMAC) | Si un audit device échoue, Vault peut refuser les requêtes ; surveillez l'espace disque et la rotation |
> | **Response wrapping** | Emballage d'une réponse sensible dans un jeton à usage unique et courte durée | Le wrapping token est aussi un secret ; ne le livrez pas par un canal non authentifié |
> | **Raft / HA** | Stockage intégré répliqué et mode actif/passif pour la haute disponibilité | Trois nœuds minimum pour survivre à une panne ; sauvegardes par snapshot à tester |
>
> **Analogie de départ** : Vault est un coffre-fort dans une banque. Le barrier est la paroi blindée qui rend le contenu illisible pour le gardien des locaux (le backend de stockage). Le déscellement est la combinaison à plusieurs mains : il faut deux employés sur trois pour ouvrir le coffre. Les politiques sont les autorisations de retrait par coffret ; les identités (auth methods) sont les badges ; les secrets dynamiques sont des clés de chambre d'hôtel qui expirent et que la réception peut désactiver ; l'audit est le registre des ouvertures. Le root token est la clé du directeur : elle ouvre tout, ne doit pas dormir dans un tiroir, et son usage est exceptionnel.
>
> **Pourquoi c'est critique pour un hedge fund** : les secrets de trading (clés API de courtiers, identifiants de bases de positions, clés de signature de paiements, certificats de passerelles) ont une valeur directe. Un dépôt Git qui fuit une clé de courtier permet des opérations non autorisées ; une base de secrets sans audit empêche de démontrer l'absence d'accès illégitime ; une indisponibilité de Vault peut bloquer le démarrage des services ou le renouvellement de certificats. DORA exige la maîtrise des accès, la résilience et la traçabilité ; Un gestionnaire de secrets centralisé est un composant critique à traiter comme tel.

Vault résout trois problèmes à la fois : **stockage chiffré**, **contrôle d'accès centralisé** et **émission de secrets à durée de vie limitée**. Il ne résout pas tout : il ne sécurise pas une application qui écrit ses secrets dans ses logs, il ne remplace pas une gestion saine des identités humaines, et il ne rend pas automatiquement une architecture conforme. Un Vault mal administré (root token partagé, politiques `*`, audit désactivé) peut donner l'illusion de la sécurité tout en augmentant le rayon d'explosion : un attaquant qui y accède obtient tous les secrets d'un coup.

## 3.1 Décider ce que Vault doit porter (et ce qu'il ne doit pas porter)

Tous les secrets ne se valent pas. La première étape est un inventaire et un choix d'architecture :

| Type de secret | Bonne cible | Remarques |
|---|---|---|
| Clé API de courtier, de marché | Vault KV v2 ou secret dynamique si le fournisseur le permet ; rotation 30-90 jours | Associer un propriétaire, une alerte d'expiration, une restriction IP si possible |
| Mot de passe de base de données | Vault Database engine (secret dynamique, TTL 1 h à 24 h) | La base doit créer/révoquer les utilisateurs ; éviter les comptes partagés |
| Certificat TLS interne | Vault PKI, cert-manager, SPIRE | Certificats courts, automatisation, révocation |
| Clé de chiffrement de données | KMS/HSM ou Transit ; enveloppe | Jamais en clair dans une base de secrets ou un dépôt |
| Secret d'amorçage d'une charge | Identité de plateforme (ServiceAccount, IAM, SPIRE, AppRole contraint) | C'est le secret zero : à protéger par la plateforme, pas par un fichier |
| Jeton d'API d'un SaaS | Vault KV avec rotation, ou OIDC/Workload Identity si disponible | Vérifier les scopes et la révocation côté SaaS |
| Mot de passe humain | Annuaire/SSO avec MFA, pas Vault | Vault sert aux secrets applicatifs et machine ; les humains passent par l'IdP |
| Clé privée de CA racine | HSM hors ligne, pas Vault en production | Vault PKI peut gérer des intermédiaires |

Trois questions avant de mettre un secret dans Vault : **qui doit le lire ?**, **qui doit le faire tourner ?**, **comment prouve-t-on qu'il a été révoqué ?**. Si vous ne pouvez pas répondre, le problème n'est pas l'outil.

## 3.2 Architecture, scellement et haute disponibilité

Vault chiffre ses données avant de les écrire dans le backend de stockage. La **clé de chiffrement de la barrière** (barrier key) est elle-même chiffrée par une **clé maîtresse** (master key), elle-même protégée par les parts Shamir ou par une clé KMS d'auto-unseal. Sans la clé maîtresse, le backend est un tas d'octets inutiles : c'est le principe du chiffrement au repos.

```text
           Humain / CI / Charge
                   |  HTTPS + auth (AppRole, K8s, OIDC, ...)
                   v
        +-----------------------+
        |       Vault           |
        |  auth -> policy ->    |
        |  secrets engines      |
        |  audit (HMAC)         |
        +----------+------------+
                   | chiffre via barrier
                   v
     +-----------------------------+
     | Stockage (Raft/Consul/file) |
     +-----------------------------+
            ^
            | unseal: 2 parts Shamir sur 3
            | ou clé KMS/HSM (auto-unseal)
```

**Lecture pas à pas** :

- Toute requête passe par le listener TLS, puis l'authentification, puis l'évaluation de la politique sur le chemin et l'opération, puis le moteur de secrets, puis l'audit.
- Le backend de stockage ne contient que des données chiffrées ; le voler ne suffit pas sans les clés de scellement.
- Les parts Shamir protègent la clé maîtresse : un seuil de 2 sur 3 ou 3 sur 5 est courant. En production, l'auto-unseal via KMS/HSM est préféré pour la reprise automatique, avec une politique KMS strictement limitée au chiffrement/déchiffrement de la clé de scellement.
- **Indicateur à surveiller** : `vault status` doit montrer `Initialized true`, `Sealed false`, et la version attendue ; une alerte doit se déclencher si `Sealed true` ou si le nombre de nœuds actifs est inférieur au quorum.
- **Piège** : redémarrer un nœud Vault ne le déscelle pas automatiquement sans auto-unseal. Sans procédure documentée, un redémarrage planifié devient une panne prolongée.

Configuration minimale d'un serveur de lab avec Raft (fichier `vault.hcl`) :

```hcl
ui = true
disable_mlock = true
api_addr = "http://127.0.0.1:8200"
cluster_addr = "http://127.0.0.1:8201"

storage "raft" {
  path = "/vault/data"
  node_id = "tp2-node-1"
}

listener "tcp" {
  address = "0.0.0.0:8200"
  tls_disable = true
}
```

**Lecture pas à pas** :

- `ui = true` active l'interface web ; en production, placez-la derrière un proxy authentifié et n'exposez pas l'API publiquement.
- `disable_mlock = true` est nécessaire dans un conteneur sans privilèges ou pour un lab ; en production, laissez `mlock` actif pour éviter que les clés soient paginées sur disque.
- `api_addr` est l'adresse que Vault annonce aux clients et aux nœuds ; `cluster_addr` sert à la réplication Raft. Derrière un load balancer, `api_addr` doit être l'URL publique du service.
- `storage "raft"` crée un stockage intégré répliqué ; pour un cluster de production, ajoutez `retry_join` avec les autres nœuds et utilisez un nombre impair de nœuds (3 ou 5).
- `listener` avec `tls_disable = true` est réservé au lab : en production, fournissez `tls_cert_file`, `tls_key_file` et un réseau restrictif.
- **Piège** : un seul nœud Raft n'est pas haut disponible ; une sauvegarde `raft snapshot` n'est pas testée tant que vous n'avez pas restauré sur un cluster isolé.

**Haute disponibilité et reprise** : en mode Raft HA, un nœud est actif et les autres sont en veille ; un load balancer sonde `/v1/sys/health` (avec les paramètres `standbyok=true&perfstandbyok=true` selon votre topologie) et redirige vers l'actif. Prévoyez :

- 3 nœuds répartis sur 3 zones de disponibilité, disques persistants chiffrés, sauvegardes Raft fréquentes et test de restauration trimestriel ;
- un objectif de temps de reprise (RTO) et de perte de données (RPO) documentés : par exemple RPO 15 minutes pour les secrets, RTO 30 minutes ;
- une procédure de **déscellement d'urgence** avec les parts Shamir dans des coffres distincts ou, mieux, l'auto-unseal KMS avec un mécanisme de break-glass ;
- la séparation des environnements (Vault de production distinct du staging, aucune clé partagée) ;
- une limitation des accès au backend de stockage et aux snapshots, qui contiennent certes des données chiffrées mais dont la restauration peut réintroduire des secrets révoqués.

> **En production / hedge fund**
> Un Vault de production est un système de niveau 0 : il doit être supervisé comme une passerelle de trading. Surveillez le scellement, la latence des requêtes, les erreurs 5xx, l'espace disque d'audit, l'âge des snapshots, l'expiration des baux et les tentatives refusées. Testez le scellement/déscellement et la restauration dans un environnement de crise, pas pour la première fois pendant un incident.

## 3.3 Authentifier les humains et les charges

Vault n'accorde aucun droit sans authentification. Chaque méthode a son cas d'usage et ses pièges :

| Méthode | Cible | Fonctionnement | Pièges / limites |
|---|---|---|---|
| **Token** | Administration, cas particuliers | Jeton émis par Vault, porteur de politiques | Ne jamais distribuer le root token ; TTL court ; révocable |
| **AppRole** | Charges hors Kubernetes, CI, VM | `role_id` (identifiant) + `secret_id` (secret) → jeton | Le `secret_id` doit être livré de façon sûre, à usage unique, TTL court ; pas adapté à des milliers de charges sans orchestration |
| **Kubernetes** | Pods | Le Pod présente son ServiceAccount JWT ; Vault appelle la `TokenReview` de l'API Kubernetes | Configurer l'URL de l'API, le CA, l'audience ; un role lié à un namespace/SA ; attention aux SA par défaut |
| **JWT/OIDC** | Charges cloud, humains, CI | Vault valide un JWT (issuer, audience, claims) via JWKS | Vérifier strictement `iss`, `aud`, `bound_claims` ; les jetons OIDC humains nécessitent un flux navigateur et une callback |
| **AWS / GCP / Azure** | Charges cloud | Vault vérifie l'identité de la plateforme (STS, metadata) | La confiance dans la metadata cloud doit être limitée (IMDSv2, Workload Identity) |
| **TLS cert** | Machines, services | Certificat client signé par une CA de confiance | Mapping certificat → politique ; révocation difficile si certificats longs |
| **LDAP / OIDC** | Humains | Annuaire ou IdP fédéré | MFA et groupes gérés par l'IdP ; ne pas dupliquer les comptes |

Exemple de configuration Kubernetes (à adapter à votre version et à votre cluster) :

```bash
vault auth enable kubernetes
vault write auth/kubernetes/config \
  kubernetes_host="https://kubernetes.default.svc:443" \
  kubernetes_ca_cert=@/var/run/secrets/kubernetes.io/serviceaccount/ca.crt \
  issuer="https://kubernetes.default.svc.cluster.local"
vault write auth/kubernetes/role/payments \
  bound_service_account_names="payments-api" \
  bound_service_account_namespaces="payments" \
  token_policies="payments-app" \
  token_ttl=15m token_max_ttl=1h
```

**Lecture pas à pas** :

- `auth enable kubernetes` active la méthode ; `config` indique à Vault comment vérifier les jetons de ServiceAccount auprès de l'API.
- `issuer` doit correspondre à l'émetteur des jetons projetés du cluster ; un mauvais issuer fait échouer toutes les `TokenReview` ou, pire, peut accepter un jeton d'un autre cluster.
- `bound_service_account_names` et `bound_service_account_namespaces` restreignent l'identité : seuls les Pods du namespace `payments` avec le ServiceAccount `payments-api` obtiennent le rôle.
- Le jeton Vault obtenu a un TTL de 15 minutes et ne peut dépasser 1 heure : la charge doit renouveler ou redemander.
- **Piège** : un rôle avec `bound_service_account_names="*"` et `namespaces="*"` transforme tout Pod du cluster en client Vault. Un Pod compromis dans un namespace non lié pourrait alors lire les secrets de paiement.

**AppRole et livraison du secret** : le `role_id` n'est pas secret (c'est un identifiant), le `secret_id` l'est. En production, un orchestrateur limité (politique `update` sur `auth/approle/role/<role>/secret-id`) génère un `secret_id` à usage unique, TTL 60 à 600 secondes, éventuellement enveloppé dans un **response wrapping token** de courte durée. Le secret d'amorçage reste ainsi à usage unique et traçable. Ne mettez jamais de `role_id`/`secret_id` dans une image Docker ou un dépôt Git.

**Jetons et renouvellement** : un jeton Vault a un TTL, un éventuel `max_ttl`, des politiques et un accessor. `vault token lookup` affiche `ttl`, `policies`, `renewable`. Un jeton orphelin (sans parent) survit à la révocation de son parent : évitez-le sauf besoin. `vault token renew` prolonge dans la limite du `max_ttl` ; `vault token revoke` ou `vault lease revoke` coupe l'accès. En cas d'incident, révoquez par **accessor** si vous ne voulez pas exposer le jeton : `vault token revoke -accessor <accessor>`.

## 3.4 Écrire des politiques de moindre privilège

Une politique Vault est un ensemble de blocs HCL. Par défaut, tout est refusé. Les capacités principales sont `create`, `read`, `update`, `patch`, `delete`, `list`, `sudo`, `deny`. `update` couvre souvent la création et la modification ; `patch` permet une mise à jour partielle de KV v2 ; `sudo` donne accès à des endpoints privilégiés (`sys/...`) et doit être exceptionnel.

Exemple de politique pour une application de paiement :

```hcl
# Lire les secrets applicatifs uniquement
path "kv/data/payments/*" {
  capabilities = ["read"]
}

# Lister les versions et les clés (pas les valeurs)
path "kv/metadata/payments/*" {
  capabilities = ["read", "list"]
}
path "kv/metadata/payments" {
  capabilities = ["list"]
}

# Utiliser la clé Transit sans jamais la lire ni la faire tourner
path "transit/encrypt/payments" {
  capabilities = ["update"]
}
path "transit/decrypt/payments" {
  capabilities = ["update"]
}
```

**Lecture pas à pas** :

- `kv/data/payments/*` correspond aux opérations de lecture/écriture des valeurs dans KV v2. Sans cette règle, `vault kv get kv/payments/db` renvoie `403 permission denied`, même si `kv/*` est accordé.
- `kv/metadata/...` ne donne pas accès aux valeurs mais aux métadonnées (versions, dates, nombre de versions). Le `list` sur `kv/metadata/payments` est nécessaire pour `vault kv list kv/payments` ; le motif `payments/*` couvre les sous-chemins profonds.
- Pour Transit, `update` sur `transit/encrypt/payments` et `transit/decrypt/payments` suffit à chiffrer/déchiffrer ; il n'y a pas de capacité `encrypt`. La clé n'est jamais exposée, et l'absence de règle sur `transit/keys/payments/rotate` empêche la rotation par l'application.
- **Piège** : écrire `path "kv/payments/*"` ne correspond à rien en KV v2 (le chemin API contient `/data/`). Utilisez `vault token capabilities -self <chemin API>` pour vérifier une politique avant de la livrer.
- **Indicateur à surveiller** : toute règle avec `*` en préfixe large (`kv/*`, `sys/*`), `sudo`, ou `capabilities = ["read", "list", "create", "update", "delete"]` sur un même chemin doit être justifiée par un cas d'usage et revue.

Pour tester une politique sans utiliser l'application, créez un jeton enfant limité ou utilisez l'AppRole de lab :

```bash
vault token capabilities -self kv/data/payments/db
vault token capabilities -self kv/data/treasury/fx
vault policy fmt payments-read.hcl
```

**Lecture pas à pas** :

- `-self` évalue les capacités du jeton courant (pas d'un autre jeton) ; la sortie attendue est `read` pour le premier chemin et `deny` pour le second.
- `vault policy fmt` reformate le fichier HCL ; il ne valide pas la sémantique des chemins. La seule preuve fiable reste un appel réel avec un jeton de test et un test négatif.
- **Piège** : tester avec le root token donne toujours `root` ou `sudo` ; ne validez jamais une politique avec un jeton d'administration. Créez un jeton de test ou passez par l'AppRole.

Autres règles utiles : les **politiques templatées** (Vault Enterprise) permettent d'utiliser l'identité (`{{identity.entity.name}}`) pour isoler des locataires ; les **namespaces** (Enterprise) isolent des espaces de noms complets ; en open source, l'isolation se fait par chemins, montages et politiques. Les **exceptions** doivent être datées, justifiées et accompagnées d'un ticket, pas ajoutées silencieusement à une politique partagée.

> **Erreur de débutant**
> Donner `capabilities = ["read"]` sur `kv/data/*` à toutes les applications « parce qu'elles ont besoin de secrets ». Une seule application compromise exfiltre alors tous les secrets du montage. Isolez par application et par environnement (`kv/data/payments/prod/*`, `kv/data/payments/staging/*`), et utilisez des montages distincts si les frontières de risque sont fortes.

## 3.5 Moteurs de secrets : KV v2, dynamique, Transit, PKI

### KV v2 : versionnement et cycle de vie

KV v2 conserve plusieurs versions d'une clé, avec des métadonnées. Les opérations courantes :

```bash
vault kv put kv/payments/db username=payments_app password='Lab-Only-Password-1'
vault kv get kv/payments/db
vault kv get -version=1 kv/payments/db
vault kv metadata get kv/payments/db
vault kv put -cas=1 kv/payments/db username=payments_app password='Lab-Only-Password-2'
vault kv delete kv/payments/db
vault kv undelete -versions=2 kv/payments/db
vault kv destroy -versions=1 kv/payments/db
```

**Lecture pas à pas** :

- Chaque `put` crée une version ; `-cas=1` impose que la version courante soit 1 avant d'écrire, ce qui évite les écrasements concurrents.
- `delete` fait une suppression logique (la version est marquée supprimée mais récupérable) ; `destroy` efface réellement les données de la version. `undelete` restaure une version supprimée logiquement.
- `metadata` montre le nombre de versions, la version courante, les dates et la durée de conservation configurable (`delete_version_after`).
- **Piège** : les politiques doivent couvrir `kv/delete/...`, `kv/destroy/...` et `kv/undelete/...` séparément si vous voulez autoriser ces opérations. Une application ne doit généralement pas pouvoir détruire l'historique.
- **Limite** : KV n'est pas un coffre transactionnel ; ne stockez pas de gros binaires (utilisez un stockage objet chiffré ou Transit/enveloppe). Pour les secrets très sensibles, envisagez des secrets dynamiques plutôt que des valeurs statiques.

### Secrets dynamiques : le cas de la base de données

Le moteur `database` génère des utilisateurs à durée de vie limitée. Exemple PostgreSQL (schéma simplifié) :

```bash
vault secrets enable database
vault write database/config/payments-db \
  plugin_name=postgresql-database-plugin \
  allowed_roles="payments-rw" \
  connection_url="postgresql://{{username}}:{{password}}@db.payments:5432/payments?sslmode=verify-full" \
  username="vault_admin" password="$VAULT_ADMIN_PASSWORD"
vault write database/roles/payments-rw \
  db_name=payments-db \
  creation_statements="CREATE ROLE \"{{name}}\" WITH LOGIN PASSWORD '{{password}}' VALID UNTIL '{{expiration}}'; GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO \"{{name}}\";" \
  default_ttl="1h" max_ttl="24h"
vault read database/creds/payments-rw
```

**Lecture pas à pas** :

- `connection_url` utilise les placeholders `{{username}}`/`{{password}}` pour que Vault puisse créer des utilisateurs ; `sslmode=verify-full` impose TLS et la vérification du serveur.
- `creation_statements` définit les droits du compte éphémère ; limitez les tables et les verbes, et prévoyez une `revocation_statements` pour supprimer le rôle à l'expiration.
- `vault read database/creds/payments-rw` renvoie `username`, `password` et `lease_id` avec `lease_duration` (ici 1 h). Le client doit renouveler ou redemander avant expiration ; la révocation libère immédiatement le compte.
- **Piège** : un `connection_url` avec `sslmode=require` ne vérifie pas le certificat du serveur ; un attaquant sur le réseau peut intercepter les identifiants générés. Utilisez `verify-full` avec un CA bundle.
- **Indicateur à surveiller** : les échecs de révocation (base indisponible), les baux expirés non nettoyés et les rôles créés dans la base. Testez la révocation en coupant l'accès ou en révoquant le bail.

### Transit : chiffrement sans exposition de clé

```bash
vault secrets enable transit
vault write -f transit/keys/payments type=aes256-gcm96
PLAINTEXT_B64=$(printf 'card=4111111111111111' | base64 -w0)
vault write -field=ciphertext transit/encrypt/payments plaintext="$PLAINTEXT_B64" > cipher.txt
vault write -field=plaintext transit/decrypt/payments ciphertext="$(cat cipher.txt)" | base64 -d
```

**Lecture pas à pas** :

- `aes256-gcm96` est un chiffrement authentifié (AES-256-GCM) ; la clé est créée et conservée dans le barrier de Vault.
- Le plaintext doit être encodé en Base64 ; le ciphertext renvoyé commence par `vault:v1:` (version de la clé). Ne décodez pas ce préfixe : il indique la version à utiliser pour le déchiffrement.
- `decrypt` exige la capacité `update` sur `transit/decrypt/payments` et renvoie le Base64 du plaintext ; `base64 -d` restitue les octets.
- **Piège** : les arguments `plaintext=...` sont visibles dans l'historique du shell et la table des processus. En production, utilisez l'API HTTP avec un corps JSON lu depuis un fichier ou un flux, et ne mettez jamais de secret dans une ligne de commande.
- **Limite** : Transit n'est pas un KMS généraliste pour de gros volumes ; pour des données volumineuses, chiffrez localement avec une DEK AES-GCM et utilisez Transit pour envelopper la DEK (module 5). La rotation `vault write -f transit/keys/payments/rotate` crée une nouvelle version ; les anciens ciphertexts restent déchiffrables tant que `min_decryption_version` le permet, et `rewrap` permet de les migrer sans exposer le plaintext.

### PKI : émission de certificats courts

```bash
vault secrets enable pki
vault secrets tune -max-lease-ttl=8760h pki
vault write -field=certificate pki/root/generate/internal \
  common_name="Lab Vault Root CA" ttl=8760h key_bits=2048 > pki-root.crt
vault write pki/roles/payments-web \
  allowed_domains=payments.lab.internal allow_subdomains=true \
  allow_ip_sans=false key_type=ec key_bits=256 \
  server_flag=true client_flag=false max_ttl=1h ttl=15m
vault write -format=json pki/issue/payments-web \
  common_name=api.payments.lab.internal alt_names=api.payments.lab.internal ttl=15m > pki-issue.json
jq -r '.data.certificate' pki-issue.json > issued.crt
jq -r '.data.issuing_ca' pki-issue.json > pki-root.crt
openssl x509 -in issued.crt -noout -subject -issuer -dates -ext subjectAltName
```

**Lecture pas à pas** :

- `root/generate/internal` crée une CA et renvoie le certificat ; la clé privée reste dans Vault. En production, préférez une racine hors ligne et une intermédiaire gérée par Vault.
- Le rôle restreint les noms (`allowed_domains`), les types de clés, les usages (`server_flag`, `client_flag`) et les durées (`ttl=15m`, `max_ttl=1h`). Un rôle trop permissif (`allow_any_name=true`, `allow_bare_domains=true`) peut émettre des certificats pour n'importe quel domaine.
- `issue` génère une clé privée et un certificat à la demande ; l'appelant reçoit la clé privée dans la réponse (à traiter comme un secret) et le certificat. Le bail correspond à la durée de vie du certificat.
- **Piège** : un certificat de 15 minutes impose une horloge synchronisée (NTP) et un renouvellement automatique fiable. Testez l'échec de renouvellement : une application qui garde l'ancien certificat en mémoire ne se renouvelle pas toute seule.

## 3.6 Audit, scellement, sauvegarde et réponse à incident

**Audit** : activez au moins deux destinations (par exemple fichier local + syslog ou socket vers un collecteur) pour ne pas dépendre d'un seul point. Vault hache les valeurs sensibles dans les journaux (jetons, mots de passe) avec un HMAC ; les métadonnées (chemin, opération, identité, horodatage) restent lisibles. `log_raw = true` désactive ce hachage : à n'utiliser que pour un diagnostic temporaire, jamais en production.

```bash
vault audit enable file file_path=/vault/logs/audit.log
vault audit list -detailed
jq -c 'select(.request.path=="kv/data/treasury/fx") |
  {type, op:.request.operation, err:.error, policies:.auth.policies}' /vault/logs/audit.log
```

**Lecture pas à pas** :

- `audit enable file` ajoute un device ; le chemin doit être accessible en écriture par le processus Vault et protégé en permissions (0600).
- Chaque requête produit deux entrées corrélées (`request` puis `response`) avec le même identifiant ; la requête refusée a `type: "response"` et un champ `error` non vide (`permission denied`).
- `auth.policies` montre les politiques du jeton utilisé ; `request.path` montre le chemin API exact (`kv/data/...`, pas `kv/...`).
- **Piège** : si le disque de l'audit device est plein ou si le device est indisponible, Vault peut refuser les requêtes (fail-closed) : une panne d'audit devient une panne de service. Surveillez l'espace disque, la rotation et la santé des devices ; testez la rotation (`SIGHUP` ou collecteur externe) sans perdre d'entrées.

**Sauvegarde et restauration** : le backend Raft se sauvegarde par snapshot. Un snapshot contient les données chiffrées et les métadonnées ; sa restauration sans les clés de scellement ne restitue rien, mais avec les clés elle réintroduit aussi des secrets potentiellement révoqués. La procédure doit être documentée : qui déclenche, où est stocké le snapshot (chiffré, hors du compte), qui détient les clés, comment on vérifie après restauration que les versions sont les bonnes, et comment on révoque ce qui a été compromis entre-temps.

```bash
vault operator raft snapshot save /vault/data/tp2-$(date +%Y%m%d-%H%M).snap
vault operator raft snapshot restore /vault/data/tp2-YYYYMMDD-HHMM.snap
```

**Lecture pas à pas** :

- `snapshot save` crée une archive cohérente du Raft ; stockez-la dans un stockage objet chiffré avec une rétention et un contrôle d'accès distinct de Vault.
- `snapshot restore` remplace l'état du cluster ; ne le faites jamais à chaud sur le seul cluster de production sans procédure testée. Vérifiez les options avec `vault operator raft snapshot restore -help` (certaines versions exigent `-force` sur un nœud non leader ou un cluster non vide).
- **Piège** : une sauvegarde non restaurée n'est pas une sauvegarde. Planifiez un test de restauration dans un cluster isolé et mesurez le RTO réel.
- **Astuce** : le snapshot ne remplace pas la sauvegarde des **clés de scellement** (ou de la politique KMS d'auto-unseal). Sans elles, le snapshot est inutilisable ; conservez-les séparément, avec un contrôle de double possession.

**Scellement en incident** : si vous suspectez un accès non autorisé à Vault, `vault operator seal` coupe immédiatement l'accès aux secrets (y compris pour les applications), ce qui peut arrêter le trading. C'est une décision de crise qui doit être prise avec les responsables métier et la sécurité, en pesant l'impact opérationnel. Prévoyez aussi la révocation sélective : révoquer les jetons/baux concernés, supprimer les rôles AppRole compromis, faire tourner les secrets exposés, révoquer les certificats émis, puis rouvrir. Le scellement n'est pas une remédiation : il achète du temps.

> **À savoir expliquer**
> Pourquoi le root token ne doit jamais être utilisé pour l'exploitation courante : il viole le moindre privilège, rend l'audit inattribuable (toutes les actions se ressemblent) et ne peut pas être révoqué sans perdre l'administration. Créez des jetons d'administration nominatifs à durée courte, une politique d'administration distincte, et conservez le root token scellé ou mieux, générez-le uniquement pour l'initialisation et révoquez-le immédiatement après création des admins.

## 3.7 TP 2 : Vault en lab : KV v2, AppRole, moindre privilège, Transit, audit, scellement

**Objectif** : déployer un Vault non-dev en conteneur, l'initialiser, le désceller avec Shamir, activer KV v2, créer une politique minimale, authentifier une charge par AppRole, émettre un secret via Transit et un certificat PKI, prouver un accès refusé, lire l'audit, sceller et désceller.

**Prérequis** : Docker en fonctionnement, `jq`, `curl`, ports 8200 libres. Durée : 60 à 75 minutes. Les secrets créés sont factices. Adaptez `VAULT_VERSION` à la version que vous avez vérifiée (`docker run --rm hashicorp/vault:${VAULT_VERSION} version`).

### Étape 1 : Démarrer Vault en mode serveur

```bash
mkdir -p ~/lab-identites-pki/tp2/{config,data,logs}
cd ~/lab-identites-pki/tp2
cat > config/vault.hcl <<'EOF'
ui = true
disable_mlock = true
api_addr = "http://127.0.0.1:8200"
cluster_addr = "http://127.0.0.1:8201"

storage "raft" {
  path = "/vault/data"
  node_id = "tp2-node-1"
}

listener "tcp" {
  address = "0.0.0.0:8200"
  tls_disable = true
}
EOF

export VAULT_VERSION=1.20
docker run -d --name vault-tp2 \
  --user "$(id -u):$(id -g)" \
  -p 127.0.0.1:8200:8200 \
  -v "$PWD/config:/vault/config:ro" \
  -v "$PWD/data:/vault/data" \
  -v "$PWD/logs:/vault/logs" \
  hashicorp/vault:${VAULT_VERSION} server -config=/vault/config/vault.hcl

vault_tp2() {
  local args=(-i -e VAULT_ADDR=http://127.0.0.1:8200)
  [ -n "${VAULT_TOKEN:-}" ] && args+=(-e "VAULT_TOKEN=$VAULT_TOKEN")
  docker exec "${args[@]}" vault-tp2 vault "$@"
}
sleep 5
docker ps --filter name=vault-tp2 --format '{{.Status}}'
vault_tp2 status
```

**Lecture pas à pas** :

- Le conteneur tourne avec votre UID/GID pour que les volumes `data` et `logs` soient accessibles sans root ; `disable_mlock` est nécessaire dans ce mode.
- Le port n'est publié que sur `127.0.0.1` : aucun accès externe. En production, le listener serait en TLS avec un nom et un certificat.
- `vault_tp2` encapsule `docker exec` pour utiliser le CLI Vault présent dans l'image ; si vous avez un CLI local, remplacez `vault_tp2` par `vault` et exportez `VAULT_ADDR=http://127.0.0.1:8200`.
- `vault_tp2 status` doit afficher `Initialized false` et `Sealed true` (le code de sortie peut être 2, ce n'est pas une erreur). Si la sortie est une erreur de connexion, inspectez `docker logs vault-tp2`.
- **Piège** : ne réutilisez pas un volume `data` d'un TP précédent ; supprimez-le ou changez de répertoire.

### Étape 2 : Initialiser et sceller/désceller (Shamir 2/3)

```bash
vault_tp2 operator init -format=json -key-shares=3 -key-threshold=2 > init.json
chmod 600 init.json
export VAULT_TOKEN=$(jq -r '.root_token' init.json)
vault_tp2 operator unseal "$(jq -r '.unseal_keys_b64[0]' init.json)"
vault_tp2 operator unseal "$(jq -r '.unseal_keys_b64[1]' init.json)"
vault_tp2 status
vault_tp2 token lookup
```

**Lecture pas à pas** :

- `operator init` génère la clé maîtresse, 3 parts de déscellement et le root token ; `init.json` les contient tous les trois. En production, ces éléments ne seraient jamais sur le même disque.
- Le premier `unseal` affiche `Unseal Progress 1/2` ; le second achève le déscellement (`Sealed false`). Le seuil est ici 2 sur 3.
- `token lookup` avec le root token confirme `policies: [root]` et un TTL. Ce jeton est à usage strictement administratif dans le lab.
- **Piège** : si vous perdez les parts de déscellement, les données sont irrécupérables ; si vous les stockez ensemble, le seuil ne protège plus rien. Testez la perte d'une part (il reste 2 parts) et la perte de deux parts (irrécupérable) sur un lab jetable.

### Étape 3 : KV v2, secrets, politique minimale

```bash
vault_tp2 secrets enable -path=kv kv-v2
vault_tp2 kv put kv/payments/db username=payments_app password='Lab-Only-Password-1'
vault_tp2 kv put kv/treasury/fx rate=1.0872
vault_tp2 kv get kv/payments/db
vault_tp2 kv metadata get kv/payments/db
```

Créez `payments-read.hcl`, `payments-transit.hcl`, puis appliquez-les :

```hcl
path "kv/data/payments/*" {
  capabilities = ["read"]
}
path "kv/metadata/payments/*" {
  capabilities = ["read", "list"]
}
path "kv/metadata/payments" {
  capabilities = ["list"]
}
```

```hcl
path "transit/encrypt/payments" {
  capabilities = ["update"]
}
path "transit/decrypt/payments" {
  capabilities = ["update"]
}
```

```bash
vault_tp2 policy write payments-read payments-read.hcl
vault_tp2 policy write payments-transit payments-transit.hcl
vault_tp2 policy list
```

**Lecture pas à pas** :

- `secrets enable -path=kv kv-v2` monte un KV versionné à un chemin dédié ; évitez le chemin par défaut pour ne pas dépendre de l'état initial.
- `kv put`/`kv get` utilisent le chemin CLI `kv/payments/db`, qui correspond à l'API `kv/data/payments/db` ; les politiques doivent viser le chemin API.
- Les politiques sont séparées : la lecture KV et les opérations Transit, toutes deux sans droit d'administration. `policy list` doit afficher `default` et vos deux politiques.
- **Piège** : un `kv get` avec `-field=password` renvoie le secret dans le terminal et potentiellement dans l'historique ; pour le TP, c'est acceptable, en production utilisez un canal contrôlé.

### Étape 4 : AppRole et preuve d'accès refusé

```bash
vault_tp2 auth enable approle
vault_tp2 write auth/approle/role/payments-role \
  token_policies="payments-read,payments-transit" \
  token_ttl=15m token_max_ttl=1h \
  secret_id_ttl=10m secret_id_num_uses=1 bind_secret_id=true
ROLE_ID=$(vault_tp2 read -field=role_id auth/approle/role/payments-role/role-id)
SECRET_ID=$(vault_tp2 write -f -field=secret_id auth/approle/role/payments-role/secret-id)
VAULT_TOKEN= vault_tp2 write -field=token auth/approle/login \
  role_id="$ROLE_ID" secret_id="$SECRET_ID" > app.token
chmod 600 app.token
APP_TOKEN=$(cat app.token)
VAULT_TOKEN="$APP_TOKEN" vault_tp2 token lookup
```

**Lecture pas à pas** :

- `secret_id_ttl=10m` et `secret_id_num_uses=1` limitent la livraison ; le `secret_id` est consommé au premier login.
- `VAULT_TOKEN=` vide la variable pour l'appel de login : le point d'entrée AppRole n'a pas besoin du root token, et on évite de mélanger les contextes.
- Le jeton obtenu doit avoir `policies: [default payments-read payments-transit]` et un TTL d'environ 15 minutes.
- **Test négatif 1** : `VAULT_TOKEN="$APP_TOKEN" vault_tp2 kv get kv/payments/db` doit réussir ; `VAULT_TOKEN="$APP_TOKEN" vault_tp2 kv get kv/treasury/fx` doit échouer avec `Code: 403` et `permission denied`. Vérifiez aussi que le jeton ne peut pas écrire : `vault_tp2 kv put kv/payments/db username=x` renvoie 403.
- **Test négatif 2** : rejouez le login avec le même `SECRET_ID` : il doit échouer (`invalid secret id`), prouvant l'usage unique.
- **Piège** : si `ROLE_ID` ou `SECRET_ID` sont vides, la commande précédente a échoué ; inspectez la sortie avant de continuer. Le `role_id` n'est pas un secret, mais le `secret_id` en est un.

### Étape 5 : Transit et PKI : secret éphémère et certificat court

```bash
vault_tp2 secrets enable transit
vault_tp2 write -f transit/keys/payments type=aes256-gcm96
PLAINTEXT_B64=$(printf 'card=4111111111111111' | base64 -w0)
VAULT_TOKEN="$APP_TOKEN" vault_tp2 write -field=ciphertext \
  transit/encrypt/payments plaintext="$PLAINTEXT_B64" > cipher.txt
cat cipher.txt
VAULT_TOKEN="$APP_TOKEN" vault_tp2 write -field=plaintext \
  transit/decrypt/payments ciphertext="$(cat cipher.txt)" | base64 -d; echo
VAULT_TOKEN="$APP_TOKEN" vault_tp2 write -f transit/keys/payments/rotate || true
```

Attendu : le ciphertext commence par `vault:v1:`, le déchiffrement restitue `card=4111111111111111`, et la tentative de rotation par le jeton applicatif renvoie `403` (seul un administrateur peut faire tourner la clé). La rotation administrative se vérifie avec le root token : `vault_tp2 write -f transit/keys/payments/rotate`, puis un nouveau chiffrement commence par `vault:v2:` et l'ancien ciphertext reste déchiffrable.

Puis le certificat court :

```bash
vault_tp2 secrets enable pki
vault_tp2 secrets tune -max-lease-ttl=8760h pki
vault_tp2 write -field=certificate pki/root/generate/internal \
  common_name="Lab Vault Root CA" ttl=8760h key_bits=2048 > pki-root.crt
vault_tp2 write pki/roles/payments-web \
  allowed_domains=payments.lab.internal allow_subdomains=true \
  allow_ip_sans=false key_type=ec key_bits=256 \
  server_flag=true client_flag=false max_ttl=1h ttl=15m
vault_tp2 write -format=json pki/issue/payments-web \
  common_name=api.payments.lab.internal alt_names=api.payments.lab.internal ttl=15m > pki-issue.json
jq -r '.data.certificate' pki-issue.json > issued.crt
jq -r '.data.private_key' pki-issue.json > issued.key
jq -r '.data.issuing_ca' pki-issue.json > pki-root.crt
chmod 600 issued.key pki-issue.json
openssl x509 -in issued.crt -noout -subject -issuer -dates -ext subjectAltName
openssl verify -CAfile pki-root.crt issued.crt
```

**Lecture pas à pas** :

- Le certificat a une durée de 15 minutes et un SAN `api.payments.lab.internal` ; la clé privée est dans `pki-issue.json` et doit être protégée ou supprimée après usage.
- La vérification par `openssl verify` doit retourner `issued.crt: OK` ; l'émetteur est `Lab Vault Root CA`.
- **Piège** : `pki-issue.json` contient la clé privée en clair. Après le TP, supprimez-le ; en production, ne stockez jamais la réponse d'émission dans un fichier partagé ou un log.

### Étape 6 : Audit et preuve de refus

```bash
vault_tp2 audit enable file file_path=/vault/logs/audit.log || true
vault_tp2 audit list -detailed
VAULT_TOKEN="$APP_TOKEN" vault_tp2 kv get kv/treasury/fx || true
jq -c 'select(.request.path=="kv/data/treasury/fx") |
  {type, op:.request.operation, err:.error, policies:.auth.policies}' \
  logs/audit.log | tail -6
```

Attendu : au moins une entrée de type `response` avec `"err":"permission denied"` et `policies` contenant `payments-read`/`payments-transit`. Les jetons dans les champs `client_token` sont des HMAC, pas les jetons en clair. Vérifiez aussi qu'une lecture autorisée apparaît avec `kv/data/payments/db` et `err` vide.

### Étape 7 : Sceller, vérifier le refus, désceller

```bash
vault_tp2 operator seal
vault_tp2 status || true
VAULT_TOKEN="$APP_TOKEN" vault_tp2 kv get kv/payments/db || true
```

Attendu : `Sealed true` et une erreur indiquant que Vault est scellé (HTTP 503). Un Vault scellé refuse même les jetons valides. Puis :

```bash
unset VAULT_TOKEN
vault_tp2 operator unseal "$(jq -r '.unseal_keys_b64[0]' init.json)"
vault_tp2 operator unseal "$(jq -r '.unseal_keys_b64[1]' init.json)"
export VAULT_TOKEN=$(jq -r '.root_token' init.json)
vault_tp2 status
VAULT_TOKEN="$APP_TOKEN" vault_tp2 kv get kv/payments/db
```

Attendu : `Sealed false` après la deuxième part, puis lecture de `kv/payments/db` avec le jeton applicatif. Si le jeton applicatif a expiré (TTL 15 min), refaites un login AppRole avec de nouveaux `ROLE_ID`/`SECRET_ID`.

### Critères de réussite

- [ ] Vault est initialisé, déscellé avec 2 parts sur 3, et le root token n'est utilisé que pour l'administration.
- [ ] KV v2 contient `payments/db` et `treasury/fx`, avec au moins deux versions possibles.
- [ ] La politique `payments-read` autorise uniquement `kv/data/payments/*` en lecture et les métadonnées associées.
- [ ] L'AppRole émet un jeton de 15 min avec les politiques attendues ; le `secret_id` est à usage unique.
- [ ] La lecture de `kv/treasury/fx` et l'écriture sur `kv/payments/db` sont refusées avec 403.
- [ ] Transit chiffre/déchiffre et la rotation est refusée au jeton applicatif ; la rotation admin crée `vault:v2:`.
- [ ] PKI émet un certificat valide 15 min avec SAN, vérifié par `openssl verify`.
- [ ] L'audit contient la requête refusée avec le chemin API exact et des jetons hachés.
- [ ] Le scellement bloque l'accès, le déscellement le rétablit.
- [ ] `init.json`, `app.token`, `issued.key` et `pki-issue.json` sont supprimés en fin de TP.

### Nettoyage

```bash
docker rm -f vault-tp2
rm -rf ~/lab-identites-pki/tp2
```

> **Erreur de débutant**
> Tester la politique avec le root token, ou laisser `VAULT_TOKEN` exporté au root pendant les tests applicatifs. Vous validez alors un accès que l'application n'a pas et vous ne détectez pas le 403. Utilisez systématiquement un jeton de test distinct et vérifiez les deux chemins : autorisé et refusé.

## 3.8 Quiz

1. Pourquoi un backend de stockage chiffré ne dispense-t-il pas de protéger les parts Shamir ou la clé d'auto-unseal ?
2. Un service doit lire `kv/data/payments/db` mais la politique accorde `path "kv/payments/*" { capabilities = ["read"] }`. Que se passe-t-il et pourquoi ?
3. Quelle est la différence entre `vault kv delete` et `vault kv destroy` ? Quel droit faut-il pour chacun ?
4. Pourquoi un `secret_id` AppRole à usage unique et TTL court est-il préférable à un mot de passe statique dans une variable d'environnement ? Quelles limites subsistent ?
5. Que se passe-t-il si tous les audit devices échouent ? Quelles mesures de surveillance et d'exploitation prenez-vous ?

<details>
<summary>Réponses</summary>

1. Le backend ne contient que des données chiffrées par le barrier, dont la clé est protégée par la clé maîtresse. Sans les parts Shamir (ou la clé KMS d'auto-unseal), le backend volé est inutilisable ; inversement, si un attaquant obtient le backend et les parts de déscellement, il peut déchiffrer. Les deux doivent donc être protégés séparément, avec des contrôles d'accès distincts et des sauvegardes testées.

2. La requête échoue avec `403 permission denied`. En KV v2, les données sont à l'API `kv/data/payments/db` ; la règle `kv/payments/*` ne correspond pas à ce chemin. Il faut `path "kv/data/payments/*" { capabilities = ["read"] }` (et éventuellement `kv/metadata/...` pour lister). Le test doit se faire avec un jeton non-root via `vault token capabilities -self kv/data/payments/db`.

3. `delete` effectue une suppression logique : la version est marquée supprimée, mais récupérable par `undelete` et toujours présente dans les métadonnées jusqu'à destruction/purge. `destroy` efface définitivement les données de la version. Les droits correspondants sont sur `kv/delete/...` et `kv/destroy/...` (et `kv/undelete/...` pour restaurer) ; une application ne devrait généralement pas avoir `destroy`.

4. Parce que le `secret_id` est éphémère, à usage unique et limité par TTL : sa fuite a une fenêtre d'exploitation courte, et chaque livraison est traçable. Un mot de passe statique en variable d'environnement peut fuiter dans les logs, les dumps de processus, les images ou les sauvegardes et rester valide indéfiniment. Limites : il faut un canal de livraison sûr pour le `secret_id` (orchestrateur, wrapping), l'identité de la charge reste dépendante de la sécurité de l'orchestrateur et du secret zero, et un jeton Vault volé reste utilisable jusqu'à son TTL sauf révocation.

5. Si tous les audit devices échouent, Vault refuse les requêtes (fail-closed) pour ne pas laisser des actions non journalisées : c'est une panne de service. Mesures : au moins deux devices sur des supports/serveurs distincts, surveillance de l'espace disque et de la santé, rotation testée, collecte externe (syslog/socket) avec buffer, alertes sur échec d'écriture, procédure de dégradation documentée et testée. On ne désactive pas l'audit pour « rétablir le service » sans décision explicite et tracée.

</details>
<!-- DETAIL:FIN -->
