# Module 1 : Fondations des identités et du contrôle d'accès

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Une identité n'est pas qu'un nom dans un annuaire : c'est l'ensemble des attributs qui décrivent un sujet dans un domaine de confiance et permettent de lui accorder ou de lui refuser des droits. Un sujet peut être un humain, un service, un conteneur, une machine ou un pipeline. Pour raisonner sur ce domaine, il faut distinguer quatre verbes trop souvent confondus : authentifier, autoriser, auditer et administrer. Cette distinction structure tout le reste du parcours, car aucun outil ne compense l'absence d'une de ces fonctions.

## 2. L'intuition

> **À retenir** : une identité n'a de valeur que si elle est vérifiable, à durée courte, révocable, journalisée et restaurable. AuthN, AuthZ, audit et administration sont quatre fonctions distinctes ; le moindre privilège se mesure par le rayon d'explosion, et les NHI sont le centre de gravité de la sécurité moderne.

## 3. La construction mentale

![Carte du chapitre : Module 1 : Fondations des identités et du contrôle d'accès](assets/parcours/01-fondations-identites.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **1.1 Les quatre fonctions de sécurité**
- **1.2 Identités humaines et non humaines**
- **1.3 Modèles d'autorisation et moindre privilège**
- **1.4 Classer les preuves et modéliser la menace**

## 4. Le mécanisme réel

### 1.1 Les quatre fonctions de sécurité

**Authentifier (AuthN)** consiste à vérifier une preuve d'identité : mot de passe, clé privée, certificat, jeton signé, clé matérielle. Les facteurs appartiennent à trois familles : ce que l'on sait, ce que l'on possède et ce que l'on est. Deux facteurs de même nature ne forment pas une authentification multifacteur (MFA) : un mot de passe et une question de sécurité restent dans la famille du savoir. Un facteur fort pour les comptes sensibles est aujourd'hui la clé FIDO2 ou WebAuthn, car elle résiste au phishing et au relais de codes à usage unique.

**Autoriser (AuthZ)** consiste à décider si un sujet authentifié peut réaliser une action sur une ressource dans un contexte donné. La décision doit être prise au plus près de la ressource, avec une preuve vérifiable. Une API qui accepte un en-tête `X-User` sans vérifier que le proxy émetteur l'a signé ou l'a nettoyé accepte n'importe quelle identité forgée. De même, une base de données interrogée via un compte unique partagé ne peut pas attribuer une écriture à un utilisateur précis.

**Auditer** consiste à enregistrer la décision et l'action de façon horodatée, attribuable et protégée en écriture : sujet, facteur utilisé, ressource, résultat, adresse source et identifiant de corrélation. Un journal sans sujet ni corrélation est du bruit ; un journal local que l'attaquant peut réécrire fabrique une fausse preuve. L'audit ne sert pas seulement à l'enquête : il permet de détecter en temps réel un usage anormal et de démontrer la conformité.

**Administrer** couvre le cycle de vie des identités et du système qui les gère : création, modification, suspension, suppression, rotation. C'est la fonction la plus critique car celui qui contrôle l'annuaire ou l'autorité d'émission peut attribuer n'importe quel droit. Les comptes d'administration doivent être séparés des comptes quotidiens, et les opérations sensibles doivent exiger une double validation ou une approbation à la demande.

Une formule utile pour la mémoire : l'authentification répond à « qui es-tu ? », l'autorisation à « que peux-tu faire ? », l'audit à « qu'as-tu fait ? » et l'administration à « qui peut changer les règles ? ». Les quatre sont nécessaires ; une passerelle qui valide un jeton sans contrôler la portée laisse passer tous les porteurs, et un système qui refuse correctement mais ne journalise rien ne permet ni enquête ni preuve.

### 1.2 Identités humaines et non humaines

Pour les humains, le risque dominant est l'usurpation de compte et le vol de session : phishing, réutilisation de mots de passe, fatigue MFA, ingénierie sociale. Quelques règles chiffrées aident à raisonner. Une session standard devrait expirer en 8 heures au maximum, une session d'administration en 1 à 2 heures. Un jeton d'accès volé et valable 1 heure ne laisse qu'une fenêtre d'action d'une heure au plus ; le même jeton valable 7 jours sans révocation laisse une porte ouverte une semaine, même après changement de mot de passe. C'est pourquoi les jetons d'accès durent 5 à 15 minutes et que les jetons de rafraîchissement sont rotatifs, liés à l'appareil et révocables.

Le **PAM** (Privileged Access Management, gestion des accès privilégiés) apporte un coffre de mots de passe, un courtier de sessions, l'enregistrement des sessions et des approbations à la demande. Le compte `root` ou administrateur ne doit jamais être partagé. Le **break-glass** désigne un compte d'urgence scellé, nominatif, activable sur double validation, journalisé et systématiquement revu après usage. En salle de marché, il doit permettre de rétablir le trading ou le reporting lorsque l'IdP (fournisseur d'identité) est indisponible, sans créer de porte dérobée permanente.

Une identité non humaine, ou **NHI** (Non-Human Identity), est portée par un programme, un conteneur, un job, un pipeline, un équipement ou un agent. Elle inclut les comptes de service, les rôles cloud, les ServiceAccounts Kubernetes, les certificats de charge, les clés d'API, les jetons de clients OAuth et les clés SSH. Quatre difficultés la caractérisent : elle ne se connecte pas par un navigateur, elle est nombreuse et souvent absente de l'inventaire, elle survit au départ des personnes et elle est fréquemment sur-privilégiée par facilité. Le cycle de vie à documenter est toujours le même : création automatisée avec propriétaire identifié, émission d'une preuve courte, utilisation via un canal authentifié, rotation sans coupure, révocation et retrait de l'inventaire.

Le **secret zéro** (secret zero) est le premier secret nécessaire pour en obtenir d'autres : jeton d'amorçage d'un coffre, mot de passe initial d'une base, credential cloud. On ne l'élimine jamais complètement, car il faut toujours une racine de confiance ; on le déplace vers une identité de plateforme attestée (ServiceAccount, identité cloud, SPIRE) ou vers une racine matérielle (TPM, HSM), on limite sa durée et on le révoque après usage. Un Secret Kubernetes n'est pas un coffre : par défaut il est encodé en base64 dans etcd, donc lisible par quiconque accède à l'objet ou au stockage. Base64 est un encodage, pas un chiffrement ; sans chiffrement d'etcd au repos et sans RBAC strict, un Secret est un fichier de configuration déguisé.

### 1.3 Modèles d'autorisation et moindre privilège

Les modèles d'autorisation ne répondent pas aux mêmes besoins. Le **RBAC** (Role-Based Access Control, contrôle par rôles) regroupe des permissions dans des rôles attribués à des sujets : simple à auditer, il devient ingérable quand les rôles se multiplient ou que la décision dépend de l'heure, du réseau ou des données. L'**ABAC** (Attribute-Based Access Control, contrôle par attributs) évalue des attributs du sujet, de la ressource et du contexte : très expressif, il exige des tests et une gouvernance de règles pour éviter les contradictions. Le **ReBAC** (Relationship-Based Access Control, contrôle par relations) raisonne sur les liens de propriété, d'équipe ou de parenté : adapté aux partages, il demande un moteur plus lourd. Les politiques par objet, comme les chemins et capacités d'un coffre, offrent une granularité fine mais exposent à des erreurs de chemin. L'autorisation réseau fondée sur mTLS ajoute une couche de défense en profondeur, sans remplacer les règles métier de l'application.

Le **moindre privilège** ne se résume pas à un slogan : il se mesure par le rayon d'explosion, ou **blast radius**. Si cette identité est compromise, que peut faire l'attaquant, pendant combien de temps, et que faut-il révoquer ? Un service de paiement n'a pas besoin de lire les signaux de recherche actions ; un job de sauvegarde n'a pas besoin de déchiffrer les données, seulement de copier des blocs chiffrés ; un pipeline CI n'a pas besoin d'un jeton d'administration du cluster pour déployer dans un espace de noms. Dans un coffre, cela se traduit par des chemins précis et des capacités distinctes : lire les données, lister les métadonnées et mettre à jour une clé de chiffrement sont trois droits différents. Dans Kubernetes, par des rôles limités à un namespace et des ServiceAccounts dédiés.

Le RBAC seul ne suffit pas toujours : deux services peuvent partager un rôle tout en travaillant dans des environnements ou pour des locataires différents. La bonne réponse combine plusieurs couches : identité vérifiée, autorisation fine, segmentation réseau et audit. La séparation des tâches complète le dispositif : personne ne doit cumuler la demande, l'approbation, l'exécution et la vérification d'une opération sensible. Un compte unique qui administre tout annule ces contrôles, même si les politiques individuelles semblent bien écrites.

### 1.4 Classer les preuves et modéliser la menace

Confondre les objets de sécurité conduit à de mauvaises décisions. Un **secret** est une information dont la divulgation compromet un actif ; une **clé** est un secret cryptographique ; un **certificat X.509** est une structure publique signée qui relie une clé publique à une identité et à des usages ; un **jeton** est une preuve portable, souvent signée, qui porte des attributs ou des droits. Un certificat n'est pas un secret : seule la clé privée associée doit être protégée, et publier un certificat n'est pas une fuite. Un jeton signé n'est pas chiffré : un JWT en clair est lisible par quiconque l'intercepte, la signature protège l'intégrité mais pas la confidentialité. Il ne faut donc jamais mettre de secret dans un JWT.

| Objet | Nature | Durée typique | Point de vigilance |
|---|---|---|---|
| Mot de passe | Secret partagé | 90 jours à jamais | Hachage lent et salé, MFA préférable |
| Clé symétrique | Secret partagé | Courte pour une DEK, longue pour une KEK en HSM | Ne jamais la stocker en clair |
| Clé privée asymétrique | Secret | Indexée par le certificat | Protéger le fichier ou le HSM |
| Certificat X.509 | Public signé | 90 jours public, 1 h à 24 h interne | Vérifier chaîne, SAN, EKU, révocation |
| JWT / JWS | Public signé | 5 à 15 minutes pour un accès | Toujours vérifier la signature et les claims |
| Jeton opaque | Secret porteur | Minutes à heures | Introspection ou révocation serveur |
| Clé d'API statique | Secret | À éviter ; sinon rotation 90 jours | Restreindre par réseau et par scope |

La **modélisation de la menace** évite de sécuriser au hasard. Une démarche simple consiste à lister les actifs (secrets, clés de signature, positions, moteurs d'ordres, journaux), à cartographier les flux avec l'identité utilisée à chaque saut, puis à appliquer **STRIDE** : usurpation (S), altération (T), répudiation (R), divulgation d'information (I), déni de service (D) et élévation de privilèges (E). À chaque menace on associe un contrôle et un test de vérification, par exemple un test de refus avec le SVID d'un autre service.

Les **frontières de confiance** sont les points où la preuve change de domaine : Internet vers la DMZ, le cluster vers le cloud, un locataire vers un autre, la recherche vers la production. Chaque franchissement doit être authentifié, chiffré et journalisé. Supposer que « tout ce qui est dans le réseau interne est de confiance » revient à ignorer qu'un poste ou un conteneur compromis est déjà à l'intérieur. Une matrice identité × ressource × environnement, avec le droit et la durée dans chaque cellule, sert à la fois de document d'architecture, de support de revue trimestrielle et de point de départ pour une révocation d'urgence.

Sur le plan réglementaire, DORA et NIS2 demandent des capacités démontrables en continu : inventaire à jour, MFA, gestion des accès privilégiés, revues périodiques, délais de révocation mesurés, journaux protégés et exercices de crise. La conformité n'est pas un projet annuel pour l'auditeur : la preuve se construit pendant l'exploitation, avec des tests réels et des écarts suivis.

## 5. L'application

Reprenez les objectifs ci-dessus sur un cas réel ou un lab, notez les mesures et les pièges rencontrés, puis comparez avec le détail complet du chapitre.

## 6. La vérification

1. Quelle est la différence entre authentification, autorisation et audit ? Donnez un exemple de défaillance pour chacune dans un système de trading.
2. Pourquoi un certificat X.509 valide ne suffit-il pas à autoriser un accès ? Que faut-il vérifier en plus ?
3. Qu'est-ce que le « secret zero » et pourquoi ne peut-on jamais l'éliminer totalement ?
4. Un service utilise un jeton d'accès de 15 minutes non révocable. Quel est le risque si le jeton est volé, et quelles mesures réduisent la fenêtre d'exploitation ?
5. Pourquoi les identités non humaines sont-elles plus difficiles à gouverner que les comptes humains ? Citez trois mécanismes de maîtrise.

<details>
<summary>Réponses</summary>

1. **Authentification** : prouver l'identité (mot de passe + WebAuthn). **Autorisation** : décider de l'action (le rôle `trader` peut lire les positions de son desk, pas celles d'un autre). **Audit** : enregistrer l'action (qui a modifié une limite de risque à quelle heure). Défaillances : AuthN (un compte partagé sans MFA permet l'usurpation ; AuthZ) une API vérifie le jeton mais pas le rôle, donc tout porteur lit les positions ; Audit, les actions d'administration ne sont pas journalisées, rendant l'enquête impossible.

2. Un certificat prouve la détention d'une clé privée et son émission par une CA de confiance, ainsi que sa validité et ses usages. Il ne dit pas si le sujet est autorisé à appeler cette API, ni sur quelles données. Il faut en plus : vérifier la chaîne, la date, le SAN/hôte, l'EKU (clientAuth/serverAuth), la révocation ou la durée courte, puis appliquer une politique d'autorisation (rôle, scope, mTLS + ACL, politique applicative) et journaliser.

3. Le secret zero est le premier secret ou la première preuve nécessaire pour en obtenir d'autres (jeton d'amorçage, clé de déchiffrement d'un coffre, credential cloud). On ne l'élimine pas totalement car il faut bien une racine de confiance ; on le déplace vers une racine matérielle (TPM, HSM), une identité de plateforme (attestation cloud, ServiceAccount, SPIFFE) ou un mécanisme d'amorçage à usage unique et courte durée, puis on le révoque.

4. Le risque est l'utilisation du jeton volé pendant les 15 minutes restantes, sans possibilité de le révoquer avant expiration. Mesures : réduire la TTL (5 min), lier le jeton au client (DPoP ou mTLS), limiter son audience et ses scopes, détecter les usages anormaux (IP, heure, volume), permettre la révocation via une liste de révocation ou une session côté serveur, et exiger une réauthentification pour les opérations sensibles.

5. Elles sont nombreuses, créées automatiquement, sans interaction humaine pour le MFA, souvent sans propriétaire clair, et persistent après le départ des personnes. Mécanismes : inventaire automatisé avec propriétaire et TTL, émission de secrets courts et dynamiques (Vault, SPIRE, identité fédérée cloud), politiques de moindre privilège testées et rotation/révocation automatisées.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
**Durée** : 3 h · **Objectif** : poser un vocabulaire et des modèles solides (identité, authentification, autorisation, secrets, cycle de vie, menace) avant d'entrer dans PKI, Vault, SPIFFE et OIDC.
**Prérequis** : Linux, réseau TCP/IP, notions de TLS, cloud IAM de base, lecture de JSON/YAML.

## 1.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> **Ce qu'il faut maîtriser avant de commencer** : la différence entre un sujet (utilisateur, service, machine), un facteur d'authentification et une permission ; la notion de politique ; le modèle client/serveur et TLS ; les bases de la journalisation. Aucun outil n'est requis dans ce module, mais relisez mentalement un incident ou un audit que vous avez vécu : chaque terme ci-dessous doit s'y rattacher.
>
> | Terme | Définition précise | Piège ou confusion fréquente |
> |---|---|---|
> | **Sujet (principal)** | Entité identifiable à qui des droits sont accordés : humain, service, conteneur, nœud, appareil | Un compte générique partagé n'a pas de sujet traçable ; l'audit devient inexploitable |
> | **Identité** | Ensemble des attributs qui décrivent le sujet dans un domaine de confiance (ID, nom, appartenance, environnement) | L'identité n'est pas un secret ; confondre les deux conduit à partager des comptes et des clés |
> | **Authentification (AuthN)** | Vérification d'une preuve : mot de passe, clé privée, certificat, jeton signé, facteur matériel | « Authentifié » ne signifie pas « autorisé » ; l'authentification ne dit rien des droits |
> | **Autorisation (AuthZ)** | Décision permettant ou refusant une action sur une ressource, selon une politique | Une autorisation accordée à un rôle s'évalue au moment de l'appel, pas à la création du compte |
> | **Audit / traçabilité** | Enregistrement horodaté, attribué et infalsifiable des décisions et actions | Un journal sans identité de sujet ni corrélation est du bruit ; l'absence de journal est un angle mort |
> | **Secret** | Information dont la divulgation compromet un actif : mot de passe, clé privée, jeton, chaîne de connexion | Un secret n'est pas une identité ; un secret volé usurpe une identité sans rejouer l'authentification |
> | **Clé** | Secret cryptographique (symétrique ou asymétrique) utilisé pour chiffrer, signer ou authentifier | La clé privée n'est pas un certificat ; le certificat est public et relie une clé à une identité |
> | **Certificat X.509** | Structure signée reliant une clé publique à un sujet et à des usages, avec une durée de vie | Un certificat valide ne prouve pas que le porteur est autorisé ; il prouve seulement la détention de la clé |
> | **Jeton (token)** | Preuve portable et souvent signée, portant des claims (identité, droits, expiration) | Un jeton porteur (Bearer) volé est utilisable jusqu'à expiration ou révocation ; ce n'est pas un mot de passe |
> | **Identité non humaine (NHI)** | Identité d'une charge, d'un service, d'une machine, d'un pipeline ou d'un agent automatisé | Les NHI sont majoritaires dans un SI moderne et souvent oubliées de l'inventaire |
> | **Moindre privilège** | Accorder le minimum de droits, pour la durée minimale, sur les seules ressources nécessaires | « Temporaire » sans expiration automatique n'est pas du moindre privilège |
> | **Séparation des tâches** | Aucun acteur ne cumule les droits de demander, approuver, exécuter et vérifier une opération sensible | Un compte d'administration unique pour tout faire annule le contrôle |
> | **Surface d'identité** | Ensemble des points où une identité peut être créée, obtenue, utilisée ou révoquée | Un annuaire parfait ne sert à rien si une clé d'API oubliée contourne le SSO |
> | **Confiance (trust)** | Relation par laquelle un vérificateur accepte les preuves d'une autorité (CA, IdP, émetteur de jeton) | La confiance n'est pas transitive par accident : chaque maillon doit être explicite et limité |
>
> **Analogie de départ** : pensez à un immeuble de bureaux sécurisé. L'identité est le dossier de la personne ; l'authentification est le badge et le code au tourniquet ; l'autorisation est la liste des étages accessibles ; le secret est la clé physique ; l'audit est la caméra et le registre des passages ; le certificat est un badge scellé par la direction qui atteste que la photo et le porteur correspondent. Un badge valide n'ouvre pas tous les étages, et une caméra qui n'enregistre pas l'heure ni la porte ne vaut rien.
>
> **Pourquoi c'est critique pour un hedge fund** : en trading, une identité de service compromise peut envoyer des ordres, lire des positions, modifier des limites de risque ou exfiltrer des signaux alpha. Les obligations DORA et NIS2 imposent une gestion documentée des accès, une traçabilité et une capacité de réponse. Un fonds ne perd pas seulement de l'argent sur une faille : il perd la confiance de ses investisseurs, de ses contreparties et de son régulateur.

À la base de toute architecture d'identité, il faut éviter une confusion tenace : **l'authentification répond à « qui es-tu ? », l'autorisation à « que peux-tu faire ? », l'audit à « qu'as-tu fait ? »**. Les trois sont nécessaires et ne se remplacent pas. Une passerelle qui vérifie un jeton mais ne vérifie pas la portée du droit laisse passer n'importe quel porteur. Un système qui autorise correctement mais ne journalise pas ne permet ni enquête ni preuve. Un système qui journalise sans protéger ses journaux fabrique une fausse confiance.

Dans un hedge fund, l'identité est un **actif de risque** au même titre que les données de marché. Elle conditionne l'accès aux moteurs de risque, aux passerelles de trading, aux bases de positions, aux environnements de recherche, aux pipelines de backtest et aux systèmes de paiement. La question directrice n'est pas « avons-nous un outil d'identité ? » mais « pouvons-nous démontrer, pour chaque action sensible, qui l'a faite, avec quelle preuve, sous quelle autorisation, et comment elle est révoquée ? ».

## 1.1 Les quatre fonctions de sécurité : AuthN, AuthZ, Audit, Administration

Une architecture d'identité s'évalue selon quatre fonctions complémentaires :

1. **Authentification** : établir la preuve d'une identité. Les facteurs sont classiquement « ce que je sais » (mot de passe, PIN), « ce que je possède » (clé, carte, téléphone, clé FIDO2), « ce que je suis » (biométrie). Les facteurs doivent être de **natures différentes** : un mot de passe et une question de sécurité ne constituent pas un MFA.
2. **Autorisation** : décider si le sujet authentifié peut effectuer une action sur une ressource, dans un contexte. La décision peut être centralisée (PDP/PEP, OPA, Vault, IAM) ou distribuée.
3. **Audit** : enregistrer la décision et l'action avec suffisamment de contexte : sujet, authentification utilisée, ressource, résultat, adresse source, corrélation de requête.
4. **Administration** : gérer le cycle de vie (création, modification, suspension, suppression, rotation) et l'administration du système d'identité elle-même. C'est la fonction la plus sensible : celui qui contrôle l'annuaire contrôle tout le reste.

Un principe opérationnel : **la décision d'autorisation doit être prise au plus près de la ressource**, avec une preuve d'identité vérifiable. Une API qui fait confiance à un en-tête `X-User` fourni par un proxy sans vérifier la signature de ce proxy accepte n'importe quelle identité forgée. De même, une base de données qui autorise une application via un compte unique partagé ne peut pas distinguer les actions de deux utilisateurs derrière cette application.

> **Erreur de débutant**
> Croire qu'un VPN ou un réseau interne suffit comme contrôle d'accès. Le VPN authentifie un poste ou un utilisateur à l'entrée ; il ne dit rien de ce qui se passe entre deux services, ni des droits d'un jeton volé à l'intérieur. Le modèle « château fort » est insuffisant face à un poste compromis ou à une dépendance logicielle malveillante.

## 1.2 Identités humaines : MFA, sessions, PAM et accès d'urgence

Pour les humains, le risque principal est **le vol de session et l'usurpation de compte** : phishing, réutilisation de mots de passe, ingénierie sociale, fatigue MFA. Les bonnes pratiques 2026 sont bien établies :

- **MFA résistant au phishing** (WebAuthn/FIDO2, passkeys) pour tous les comptes à privilèges et, idéalement, pour tous les utilisateurs. Le TOTP reste acceptable mais vulnérable au relais en temps réel (phishing de code).
- **Sessions courtes et révocables** : 8 h maximum pour un utilisateur standard, 1 à 2 h pour l'administration, révocation immédiate à la sortie des effectifs ou au changement de poste. Un jeton de rafraîchissement de 30 jours sans rotation ni révocation est une porte dérobée.
- **MFA step-up** pour les opérations sensibles (accès à la production, validation d'un virement, modification d'une limite de risque), même si la session est déjà ouverte.
- **Séparation des privilèges** : les administrateurs utilisent des comptes d'administration distincts de leur compte quotidien, avec des postes ou des bastions dédiés. L'administration ne doit pas se faire depuis la session de messagerie ou de navigation web.
- **PAM (Privileged Access Management)** : coffre de mots de passe, session broker, enregistrement des sessions, approbation à la demande (JIT). Un compte `root` ou `administrator` ne doit jamais être partagé.
- **Break-glass** : comptes d'urgence scellés, à usage exceptionnel, avec alerte immédiate, double validation et revue post-incident. En hedge fund, l'accès d'urgence doit permettre de rétablir le trading ou la conformité sans attendre l'IdP, tout en étant tracé.

Chiffrons l'impact d'une session : si un attaquant vole un jeton d'accès valable 1 h et qu'il agit en 10 minutes, la fenêtre d'action est de 10 minutes ; si le jeton est valable 7 jours et non révocable, la fenêtre est de 7 jours, même après le changement de mot de passe. C'est pour cela que les jetons d'accès portent une durée de vie courte (5 à 15 min) et que les jetons de rafraîchissement sont rotatifs, liés à l'appareil et révocables.

> **En production / hedge fund**
> Le compte d'un opérateur de trading peut déplacer des positions. Exigez : MFA phishing-resistant, session plafonnée, journalisation des commandes avec identité de l'opérateur (pas seulement du compte de service), procédure de révocation en moins de 5 minutes et revue trimestrielle des accès aux systèmes de négociation. Les revues d'accès ne sont pas une formalité : elles sont demandées par les auditeurs et par les régulateurs dans le cadre de DORA.

## 1.3 Identités non humaines (NHI) : le vrai centre de gravité

Une identité non humaine est toute identité utilisée par un programme, un conteneur, un job, un pipeline, un équipement réseau ou un agent. Elle inclut les comptes de service, les rôles IAM, les ServiceAccounts Kubernetes, les certificats de charge, les clés d'API, les jetons OAuth de clients, les secrets de bases de données et les clés SSH. Les NHI posent quatre problèmes spécifiques :

1. **Elles ne se connectent pas par un navigateur** : il faut automatiser leur authentification (attestation, secret zero, identité fédérée).
2. **Elles sont nombreuses et invisibles** : un cluster peut créer des milliers de jetons par jour. Sans inventaire, on ne peut ni les révoquer ni les auditer.
3. **Elles survivent aux personnes** : le départ d'un ingénieur ne supprime pas toujours la clé qu'il avait créée dans un script.
4. **Elles sont souvent sur-privilégiées** : « ça marche avec le rôle admin, on verra plus tard » devient un chemin de compromission permanent.

Le cycle de vie d'une NHI doit être explicite : **création** (automatisée, propriétaire identifié), **émission de preuve** (certificat court, jeton signé, secret dynamique), **utilisation** (via un canal authentifié), **rotation** (sans interruption), **révocation** (en cas de compromission, de changement de rôle ou de fin de vie) et **suppression** de l'inventaire.

Le concept de **secret zero** désigne le premier secret nécessaire pour en obtenir d'autres (par exemple, un jeton d'amorçage pour Vault ou un mot de passe de base de données). Le réduire est un objectif central : identité de nœud attestée par le cloud, identité de Pod via son ServiceAccount, identité de charge via SPIRE, ou encore authentification AppRole avec contraintes réseau. Aucun système ne supprime complètement le secret zero ; il le déplace vers une racine matérielle ou une identité de plateforme mieux protégée.

Deux stratégies se complètent :

- **préférer les identités éphémères** : certificats de 1 h à 24 h, jetons de 5 à 15 min, identifiants de base de données générés à la demande ;
- **réduire la portée** : une identité par service et par environnement, permissions limitées à un namespace, un chemin ou un rôle précis.

> **Erreur de débutant**
> Mettre un secret dans une variable d'environnement Kubernetes et croire que c'est « sécurisé parce que c'est un Secret Kubernetes ». Par défaut, un Secret Kubernetes est stocké en base64 dans etcd ; sans chiffrement au repos et sans contrôle d'accès RBAC strict, il est lisible par quiconque a accès à l'objet ou à etcd. Un Secret n'est pas un coffre : c'est un contenant, souvent copié dans les sauvegardes, les logs et les environnements de debug.

## 1.4 Modèles d'autorisation et moindre privilège

Les modèles d'autorisation répondent à des besoins différents. Les connaître permet de choisir le bon outil et de repérer les limites.

| Modèle | Principe | Force | Limite |
|---|---|---|---|
| **RBAC** | Rôles regroupant des permissions, attribués à des sujets | Simple à comprendre et à auditer ; adapté aux API | Devient ingérable quand les rôles se multiplient ou que les conditions varient (heure, réseau, données) |
| **ABAC** | Décision selon des attributs du sujet, de la ressource et du contexte | Très expressif, contextuel | Complexité de politique, risque de règles contradictoires, besoin de tests |
| **ReBAC** | Autorisation fondée sur les relations (propriétaire, équipe, parenté) | Adapté aux partages et aux hiérarchies | Modèle mental et moteur plus lourds ; audit des relations |
| **Politiques par objet (ex. ACL Vault)** | Chemins et capacités explicites | Granularité fine sur les secrets | Détails de chemin (données vs métadonnées) sources d'erreurs |
| **Autorisation réseau (mTLS + policy)** | Identité vérifiée par certificat, règles par service | Défense en profondeur, indépendante de l'IP | Nécessite une PKI et une gestion d'identités solide ; ne remplace pas l'AuthZ applicative |

Le **moindre privilège** se mesure concrètement : un service de paiement n'a pas besoin de lire les signaux de recherche actions. Un job de sauvegarde n'a pas besoin de déchiffrer les données, seulement de les copier chiffrées. Un pipeline CI n'a pas besoin d'un jeton d'administration du cluster pour déployer dans un namespace. Dans Vault, cela se traduit par des chemins précis (`secret/data/payments/*`) et des capacités distinctes (`read` sur les données, `list` sur les métadonnées, `update` sur le chiffrement). Dans Kubernetes, par des `Role` limités à un namespace et des `ServiceAccount` dédiés.

Le **blast radius** (rayon d'explosion) est la métrique opérationnelle du moindre privilège : si cette identité est compromise, que peut faire l'attaquant, combien de temps, et que faut-il révoquer ? Une identité qui peut lire tous les secrets de la production a un blast radius maximal, même si elle est « seulement » en lecture.

> **À savoir expliquer**
> Pourquoi le RBAC seul ne suffit pas toujours : deux services peuvent avoir le même rôle mais ne devraient pas accéder aux mêmes données selon leur environnement ou leur tenant. L'ABAC ou l'isolation par namespace/chemin de secrets permet de différencier sans multiplier les rôles. La bonne réponse combine plusieurs couches : identité vérifiée, autorisation fine, segmentation et audit.

## 1.5 Secrets, clés, certificats, jetons : ne pas mélanger les objets

Il est utile de classer les preuves par **nature**, **durée de vie** et **mode de vérification**.

| Objet | Nature | Qui le détient | Vérification | Durée typique |
|---|---|---|---|---|
| Mot de passe | Secret partagé | Humain ou service | Comparaison (idéalement hachage lent + sel) | 90 jours à jamais, selon politique ; MFA préférable |
| Clé symétrique (AES-256) | Secret partagé | Service ou HSM | Déchiffrement / MAC | Courte pour les DEK, longue pour les KEK dans un HSM |
| Clé privée asymétrique | Secret | Client ou serveur | Signature ou déchiffrement | Indexée par le certificat (90 jours à 1 an, parfois 30 jours) |
| Certificat X.509 | Public, signé | Client, serveur, charge | Chaîne jusqu'à une CA de confiance + validité + usages | 90 jours (public TLS), 1 h à 24 h (interne/mTLS) |
| JWT / JWS | Public mais signé | Émetteur et porteur | Signature, `iss`, `aud`, `exp`, `nbf` | 5 à 15 min pour un access token ; 5 à 30 min pour un ID token |
| Jeton opaque | Secret porteur | Client | Introspection ou validation serveur | Quelques minutes à quelques heures |
| Secret dynamique de base de données | Secret généré | Service | Connexion à la base | 1 h à 24 h, révocable |
| Clé d'API statique | Secret | Intégration | Comparaison | À éviter ; si inévitable, rotation 90 jours et restriction par réseau |

Trois conséquences pratiques :

- **Un certificat n'est pas un secret** : il est public. Ce qui doit être protégé, c'est la clé privée associée. Publier un certificat n'est pas une fuite ; publier la clé privée en est une.
- **Un jeton signé n'est pas chiffré** : un JWT en clair est lisible par quiconque l'intercepte. La signature protège l'intégrité, pas la confidentialité. Il ne faut jamais mettre de secret dans un JWT.
- **Un secret statique survit à son usage** : sa durée de vie est la fenêtre d'exploitation d'un attaquant. La rotation et la révocation ne sont pas des options.

Exemple de lecture d'un jeton JWT (sans le vérifier) :

```bash
TOKEN="eyJhbGciOiJSUzI1NiIsImtpZCI6ImtleS0xIn0.eyJzdWIiOiJhbGljZSIsImF1ZCI6InBheW1lbnRzLWFwaSIsImV4cCI6MTc2NjkyMDAwMH0.signature"
echo "$TOKEN" | cut -d. -f1 | tr '_-' '/+' | base64 -d 2>/dev/null | jq .
echo "$TOKEN" | cut -d. -f2 | tr '_-' '/+' | base64 -d 2>/dev/null | jq .
```

**Lecture pas à pas** :

- `cut -d. -f1` et `-f2` isolent l'en-tête et le payload du JWT ; la signature est le troisième segment, ignoré ici.
- `tr '_-' '/+'` convertit l'encodage Base64URL en Base64 standard, puis `base64 -d` décode ; le `2>/dev/null` masque l'erreur de padding si le segment n'est pas multiple de 4.
- `jq .` affiche l'en-tête (`alg`, `kid`) et les claims (`sub`, `aud`, `exp`). Le résultat attendu montre un algorithme RSA et une audience `payments-api`.
- **Indicateur à surveiller** : `alg` doit être un algorithme fort attendu (`RS256`, `ES256`, `EdDSA`) et jamais `none` ; `exp` doit être dans le futur, avec une durée courte.
- **Piège** : décoder un JWT ne le valide pas. Il faut vérifier la signature avec la clé publique de l'émetteur, puis les claims. Un payload décodé sans vérification est un simple texte non fiable.

## 1.6 Modéliser la menace : actifs, frontières, chemins

La modélisation des menaces évite de sécuriser au hasard. Une méthode simple et robuste :

1. **Lister les actifs** : secrets, clés de signature, données de positions, moteurs d'ordres, journaux d'audit, plans de contrôle.
2. **Cartographier les flux** : qui appelle qui, avec quelle identité, par quel réseau, à travers quelles frontières de confiance.
3. **Identifier les menaces** avec STRIDE : usurpation (S), altération (T), répudiation (R), divulgation d'information (I), déni de service (D), élévation de privilèges (E).
4. **Décider des contrôles** : prévenir, détecter, contenir, restaurer. Pour chaque contrôle, définir une preuve vérifiable (test, journal, configuration).

Exemples appliqués à une plateforme de trading :

| Actif | Menace STRIDE | Scénario | Contrôle prioritaire |
|---|---|---|---|
| Clé privée de la passerelle d'ordres | S, I | Vol de la clé sur un disque de conteneur | Clé non exportable dans HSM/KMS, certificat court, mTLS, rotation |
| Jeton d'accès d'un opérateur | S | Phishing de session, jeton volé | MFA phishing-resistant, session 1 h, révocation, DPoP ou liaison au client |
| Base de positions | T, I | Modification des positions ou exfiltration | AuthN forte, chiffrement au repos, séparation des rôles, audit des écritures |
| Pipeline CI/CD | E | Jeton CI utilisé pour déployer en production | Identité fédérée OIDC courte, approbation, isolation des runners, pas de secrets statiques |
| Journal d'audit | R, T | Attaquant efface ses traces | Journalisation immuable, export hors du compte, horodatage, alertes |
| Service de secrets (Vault) | D, E | Scellé ou mal configuré pendant une crise | Haute disponibilité, auto-unseal KMS, procédure de déscellement d'urgence, sauvegardes testées |

Les **frontières de confiance** sont les endroits où une preuve change de domaine : Internet vers le DMZ, le cluster vers le cloud, un tenant vers un autre, le réseau de recherche vers le réseau de production. Chaque franchissement doit être authentifié et journalisé. Une architecture qui suppose que « tout ce qui est dans le VPC est de confiance » est déjà compromise dès qu'un service du VPC est piraté.

> **En production / hedge fund**
> Construisez une **matrice identité × ressource × environnement** : une ligne par identité (humaine ou non), une colonne par système sensible, une cellule par droit et durée. Cette matrice sert à la fois de document d'architecture, de base de revue d'accès trimestrielle et de point de départ à la réponse à incident. Sans elle, la révocation en urgence devient une chasse au trésor.

## 1.7 Gouvernance, conformité et inventaire pour un hedge fund

Un dispositif d'identité crédible s'appuie sur des processus documentés, pas seulement sur des outils. Les attendus réglementaires convergent :

- **DORA** (applicable depuis le 17 janvier 2025) : gouvernance des risques TIC, gestion des identités et des accès (IAM), contrôle des accès privilégiés, sécurité des opérations, gestion des incidents, tests de résilience, gestion des prestataires TIC. Les autorités européennes ont publié des normes techniques (RTS) précisant notamment les délais de notification des incidents majeurs.
- **NIS2** (directive (UE) 2022/2555, transposée nationalement) : obligations de gestion des risques cyber, signalement des incidents (avertissement précoce 24 h, notification 72 h, rapport final sous un mois), responsabilité des dirigeants, continuité et chaîne d'approvisionnement.
- **ISO/IEC 27001:2022** et **NIST CSF 2.0** : cadres de gouvernance utiles pour structurer les politiques, les contrôles et les preuves. Pour l'authentification, **NIST SP 800-63B** fournit les niveaux AAL et les exigences MFA.
- **RGPD** : minimisation, sécurité des traitements, journalisation des accès aux données personnelles, notification des violations.

Les pratiques minimales attendues :

1. **Inventaire des identités et des secrets** : propriétaire, usage, environnement, date de création, date de rotation, méthode de révocation.
2. **Politique de mot de passe et d'authentification** : MFA obligatoire, longueur plutôt que complexité artificielle, vérification contre les fuites, verrouillage adaptatif.
3. **Gestion des accès à privilèges** : demande, approbation, durée, revue, enregistrement des sessions.
4. **Revue périodique des accès** : trimestrielle pour les systèmes critiques, avec attestation du responsable métier.
5. **Procédure de révocation** : départs, changement de fonction, incident, avec délai cible mesuré (par exemple moins de 5 minutes pour une compromission avérée).
6. **Journalisation et conservation** : journaux centralisés, protégés en écriture, conservés selon la politique et les obligations (souvent 1 an pour les journaux de sécurité, davantage pour certaines activités régulées).
7. **Tests et exercices** : revue de configuration, test de restauration, exercice de crisis, simulation de compromission d'identité.

> **Erreur de débutant**
> Considérer la conformité comme un projet annuel « pour l'auditeur ». DORA et NIS2 demandent des capacités démontrables en continu : un inventaire à jour, des journaux exploitables, des délais de notification tenus, des tests de continuité. La preuve se construit pendant l'exploitation, pas la veille de l'audit.

## 1.8 Quiz

1. Quelle est la différence entre authentification, autorisation et audit ? Donnez un exemple de défaillance pour chacune dans un système de trading.
2. Pourquoi un certificat X.509 valide ne suffit-il pas à autoriser un accès ? Que faut-il vérifier en plus ?
3. Qu'est-ce que le « secret zero » et pourquoi ne peut-on jamais l'éliminer totalement ?
4. Un service utilise un jeton d'accès de 15 minutes non révocable. Quel est le risque si le jeton est volé, et quelles mesures réduisent la fenêtre d'exploitation ?
5. Pourquoi les identités non humaines sont-elles plus difficiles à gouverner que les comptes humains ? Citez trois mécanismes de maîtrise.

<details>
<summary>Réponses</summary>

1. **Authentification** : prouver l'identité (mot de passe + WebAuthn). **Autorisation** : décider de l'action (le rôle `trader` peut lire les positions de son desk, pas celles d'un autre). **Audit** : enregistrer l'action (qui a modifié une limite de risque à quelle heure). Défaillances : AuthN (un compte partagé sans MFA permet l'usurpation ; AuthZ) une API vérifie le jeton mais pas le rôle, donc tout porteur lit les positions ; Audit, les actions d'administration ne sont pas journalisées, rendant l'enquête impossible.

2. Un certificat prouve la détention d'une clé privée et son émission par une CA de confiance, ainsi que sa validité et ses usages. Il ne dit pas si le sujet est autorisé à appeler cette API, ni sur quelles données. Il faut en plus : vérifier la chaîne, la date, le SAN/hôte, l'EKU (clientAuth/serverAuth), la révocation ou la durée courte, puis appliquer une politique d'autorisation (rôle, scope, mTLS + ACL, politique applicative) et journaliser.

3. Le secret zero est le premier secret ou la première preuve nécessaire pour en obtenir d'autres (jeton d'amorçage, clé de déchiffrement d'un coffre, credential cloud). On ne l'élimine pas totalement car il faut bien une racine de confiance ; on le déplace vers une racine matérielle (TPM, HSM), une identité de plateforme (attestation cloud, ServiceAccount, SPIFFE) ou un mécanisme d'amorçage à usage unique et courte durée, puis on le révoque.

4. Le risque est l'utilisation du jeton volé pendant les 15 minutes restantes, sans possibilité de le révoquer avant expiration. Mesures : réduire la TTL (5 min), lier le jeton au client (DPoP ou mTLS), limiter son audience et ses scopes, détecter les usages anormaux (IP, heure, volume), permettre la révocation via une liste de révocation ou une session côté serveur, et exiger une réauthentification pour les opérations sensibles.

5. Elles sont nombreuses, créées automatiquement, sans interaction humaine pour le MFA, souvent sans propriétaire clair, et persistent après le départ des personnes. Mécanismes : inventaire automatisé avec propriétaire et TTL, émission de secrets courts et dynamiques (Vault, SPIRE, identité fédérée cloud), politiques de moindre privilège testées et rotation/révocation automatisées.

</details>
<!-- DETAIL:FIN -->
