# Avant-propos — Identités, secrets & PKI en pratique

Les incidents de sécurité récents ne commencent presque jamais par une faille cryptographique. Ils commencent par un secret copié dans un dépôt, un jeton de service trop durable, un certificat dont personne ne connaît l'expiration, un rôle d'administration partagé ou une clé d'API qui survit à son propriétaire. Dans un hedge fund, ces faiblesses deviennent rapidement systémiques : une vingtaine d'équipes, des centaines de services, des flux de marché et d'exécution soumis à des latences de quelques microsecondes, des prestataires et des risques réglementaires (DORA, NIS2, instructions de l'ACPR et de l'AMF). Une identité compromise peut toucher la valorisation, les ordres, la conformité et la réputation en quelques minutes.

Ce cours ne présente pas la cryptographie comme une fin en soi. Il traite les **identités, les secrets et la PKI comme une chaîne d'approvisionnement de confiance** : qui est autorisé à parler à quoi, avec quelle preuve, pendant combien de temps, comment cette preuve est renouvelée, révoquée, auditée et restaurée. L'objectif est que vous puissiez concevoir, exploiter et défendre ces mécanismes en production, pas seulement réciter la différence entre TLS et mTLS.

> **Objectifs de la formation**
>
> - Distinguer clairement authentification, autorisation, identité humaine, identité de charge et secret ; modéliser les menaces qui pèsent sur chacune.
> - Construire une PKI interne réaliste (racine hors ligne, intermédiaires, SAN, EKU, révocation, certificats courts) et exploiter mTLS avec OpenSSL, cert-manager et un maillage de services.
> - Déployer Vault ou OpenBao en lab, écrire des politiques de moindre privilège, automatiser l'authentification des charges, activer les secrets dynamiques et l'audit, et maîtriser scellement/déscellement.
> - Émettre et vérifier des identités de charge avec SPIFFE/SPIRE : X.509-SVID, JWT-SVID, attestation des nœuds et des charges, rotation, fédération, comparaison avec les identités cloud.
> - Chiffrer en enveloppe avec une KEK dans un KMS/HSM, séparer KEK et DEK, organiser la rotation, la sauvegarde et le déchiffrement de secours, et contrôler les accès au HSM (PKCS#11).
> - Mettre en œuvre OIDC et OAuth 2.0 de façon sûre : Authorization Code + PKCE, client credentials, JWT, JWKS, rotation de clés, validation stricte des claims, intégration Kubernetes et proxys.
> - Exploiter la plateforme : rotation sans coupure, audit exploitable, gestion des identifiants de secours, réponse à incident, tabletop, preuves pour l'audit DORA/NIS2.
> - Architecturer une plateforme multi-tenant complète pour un hedge fund, avec segmentation, haute disponibilité, reprise d'activité et scénarios de compromission.

**Durée** : environ 32 heures de contenu structuré, TP compris (4 jours en présentiel ou 45 à 55 heures en autonomie), plus 2 heures d'examen final. **Niveau** : senior, public DevOps et futur DevSecOps. **Dernière mise à jour éditoriale** : décembre 2026.

## Public et prérequis

Le cours s'adresse aux ingénieur·es DevOps, SRE, plateforme et sécurité qui exploitent déjà Linux, conteneurs, Kubernetes, réseau et CI/CD, et qui veulent devenir une référence opérationnelle sur les sujets d'identité. Il ne remplace pas une formation cryptographique théorique : on attend une aisance avec RSA, ECDSA, AES, les encodages Base64/hexadécimal, les codes HTTP, TLS et les notions de base de la ligne de commande.

Prérequis techniques minimaux :

- savoir lire et écrire du shell, du YAML et du JSON ; savoir utiliser `jq` et `curl` ;
- connaître TLS côté client/serveur, les notions de CA, certificat, clé privée ;
- savoir lancer des conteneurs et un cluster Kubernetes local (`kind`, `k3d` ou `minikube`) ;
- comprendre le modèle de responsabilité d'un cloud et les bases IAM (rôles, politiques) ;
- avoir déjà exploité un système en production et participé à un incident ou à un audit.

> **Avertissement — lab uniquement**
> Tous les TP créent des autorités de certification, des clés, des jetons d'administration et des serveurs de secrets. Exécutez-les dans une machine virtuelle jetable ou un répertoire de travail dédié (`~/lab-identites-pki`), jamais sur un poste partagé, un cluster de production ou avec des identifiants réels de la salle de marché. Les clés privées générées ici ne doivent jamais quitter le lab. Les exemples de prix, de latences et de tailles de clé sont illustratifs et datés de décembre 2026 : vérifiez les sources primaires et les grilles tarifaires avant tout chiffrage.

## Parcours des 8 modules et 6 TP

Chaque module commence par un cadrage conceptuel (`N.0 Comprendre les concepts`), poursuit par des mécanismes expliqués progressivement avec des exemples chiffrés, et se termine par un quiz. Les TP sont intégrés aux modules concernés ; leurs corrigés détaillés sont en annexe E.

| Module | Contenu principal | TP | Durée indicative |
|---|---|---|---|
| **1 — Fondations** | Authentification, autorisation, identités humaines et non humaines, moindre privilège, cycle de vie, menaces | — | 3 h |
| **2 — PKI, TLS et mTLS** | Chaîne de confiance, X.509, SAN/EKU, TLS 1.3, mTLS, révocation, certificats courts | **TP 1** : CA locale, certificats serveur/client, vérification, révocation | 4 h 30 |
| **3 — Gestion des secrets avec Vault** | Architecture, ACL, auth, KV v2, secrets dynamiques, Transit/PKI, audit, seal/unseal | **TP 2** : Vault en lab, politique minimale, AppRole, Transit/PKI, preuve de refus | 4 h |
| **4 — Identité de charge avec SPIFFE/SPIRE** | Trust domain, SVID, attestation, rotation, fédération, comparaison identités cloud | **TP 3** : SPIRE local, entrées, X.509-SVID/JWT-SVID, refus, rotation | 4 h |
| **5 — KMS, HSM et chiffrement des clés** | Enveloppe KEK/DEK, AES-GCM, HSM/PKCS#11, FIPS, rotation, post-quantique | **TP 4** : enveloppe avec Transit/OpenBao et SoftHSM2, rotation, restauration | 4 h |
| **6 — OIDC, OAuth 2.0 et JWT** | Flux OAuth 2.0/2.1, PKCE, OIDC, JWT/JWKS, validation, Kubernetes, proxys | **TP 5** : Keycloak, Code+PKCE, validation JWT, rotation JWKS | 4 h |
| **7 — Opérations et incident** | Rotation, audit, détection, runbooks, réponse à incident, DORA/NIS2, tabletop | — (runbooks et tabletop) | 3 h |
| **8 — Architecture et projet** | Plateforme multi-tenant, threat model, HA/DR, break-glass, conformité hedge fund | **TP 6** : architecture et preuves | 4 h |
| **Examen** | 2 h, 100 points : questions, exercices pratiques, cas d'incident | — | 2 h |

## Compétences visées

À la fin, vous devez être capable de produire et de défendre les livrables suivants, souvent demandés en revue d'architecture ou en audit.

| Compétence | Preuve attendue | Niveau attendu |
|---|---|---|
| Modéliser les identités | Inventaire humains/machines/services, matrice de confiance, analyse de menaces | Concevoir et challenger |
| Émettre des certificats | Hiérarchie CA, profils, SAN/EKU, durée, révocation/rotation, automatisation | Exploiter et durcir |
| Sécuriser TLS/mTLS | Validation chaîne, hôte, usage, date, révocation ; handshake observé ; erreurs courantes | Diagnostiquer en production |
| Gérer des secrets | Politiques Vault/OpenBao, auth de charges, secrets dynamiques, audit, sauvegarde | Déployer et auditer |
| Émettre une identité de charge | Entrées SPIRE, sélecteurs, SVID X.509/JWT, rotation, fédération | Déployer et dépanner |
| Chiffrer avec un KMS/HSM | Enveloppe, séparation KEK/DEK, rotation, rewrap, restauration, contrôle d'accès | Concevoir et prouver |
| Maîtriser OIDC/OAuth | Flux, PKCE, clients, claims, JWKS, révocation, sessions, intégration K8s | Configurer et valider |
| Opérer et répondre | Runbooks, rotation d'urgence, révocation, analyse de logs, exercices de crise | Piloter un incident |
| Architecturer | Multi-tenant, segmentation, HA/DR, break-glass, conformité, coûts | Rédiger et argumenter |

## Comment lire les encadrés

- `> **Prérequis et vocabulaire**` : ouvre chaque module ; à lire avant le reste, table des confusions fréquentes incluse.
- `> **En production / hedge fund**` : conséquence opérationnelle, réglementaire ou de risque de marché.
- `> **Erreur de débutant**` : le piège classique, à comparer avec vos pratiques.
- `> **À savoir expliquer**` : le point qu'un architecte ou un auditeur vous demandera de justifier à l'oral.
- `> **Lecture pas à pas**` : décomposition ligne par ligne d'une commande, d'un fichier ou d'une sortie.

Les commandes sont données pour un shell Bash sur Linux. Les versions citées correspondent à l'écosystème de décembre 2026 (Vault 1.20+, OpenBao 2.x, SPIRE 1.12+, Keycloak 26.x, OpenSSL 3.x, Kubernetes 1.33+) ; quand un comportement dépend de la version, la commande de vérification est indiquée. Ne copiez jamais un drapeau sans vérifier `--help` ou la documentation de votre version.

## Sources de référence

Les sources primaires sont regroupées en annexe C. Les principales familles utilisées dans ce cours :

- **Gestion des secrets et chiffrement** : documentation HashiCorp Vault (developer.hashicorp.com/vault/docs), OpenBao (openbao.org/docs), AWS KMS, Google Cloud KMS, Azure Key Vault, spécifications OASIS PKCS#11 et KMIP, NIST SP 800-57 Part 1 Rev. 5 (gestion des clés), NIST SP 800-38D (AES-GCM), FIPS 140-3, FIPS 203/204/205 (post-quantique).
- **Identité de charge** : spécifications SPIFFE et documentation SPIRE (spiffe.io), SPIFFE ID, X.509-SVID, JWT-SVID, Workload API, fédération de trusts.
- **Identité fédérée et jetons** : OpenID Connect Core 1.0 et Discovery, RFC 6749 (OAuth 2.0), RFC 7636 (PKCE), RFC 7519 (JWT), RFC 7515 (JWS), RFC 7662 (introspection), RFC 7009 (révocation), RFC 8693 (token exchange), RFC 9449 (DPoP), RFC 8705 (mTLS), OAuth 2.1 (draft), FAPI 2.0.
- **PKI et TLS** : RFC 5280 (profils X.509), RFC 8446 (TLS 1.3), RFC 6960 (OCSP), RFC 8555 (ACME), RFC 3161 (horodatage), documentation cert-manager et OpenSSL 3.
- **Conformité et résilience** : règlement DORA (UE) 2022/2554 et normes techniques RTS sur la gestion des incidents, directive NIS2 (UE) 2022/2555, guides ANSSI/CNIL sur l'authentification et le chiffrement, ISO/IEC 27001:2022, cadres NIST CSF 2.0 et SP 800-63B (authentification).
- **Authentification des personnes** : NIST SP 800-63B, WebAuthn/FIDO2, recommandations du Conseil européen des paiements (EPC) et pratiques MFA des établissements financiers.

> **À savoir expliquer**
> Le fil rouge du cours : **une identité n'est utile que si elle est vérifiable, limitée dans le temps, révocable, journalisée et restaurable**. Toute réponse qui omet la révocation, l'audit ou la restauration est incomplète, même si le chiffrement est parfait.

# Module 1 — Fondations des identités et du contrôle d'accès

**Durée** : 3 h · **Objectif** : poser un vocabulaire et des modèles solides — identité, authentification, autorisation, secrets, cycle de vie, menace — avant d'entrer dans PKI, Vault, SPIFFE et OIDC.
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

1. **Authentification** : prouver l'identité (mot de passe + WebAuthn). **Autorisation** : décider de l'action (le rôle `trader` peut lire les positions de son desk, pas celles d'un autre). **Audit** : enregistrer l'action (qui a modifié une limite de risque à quelle heure). Défaillances : AuthN — un compte partagé sans MFA permet l'usurpation ; AuthZ — une API vérifie le jeton mais pas le rôle, donc tout porteur lit les positions ; Audit — les actions d'administration ne sont pas journalisées, rendant l'enquête impossible.

2. Un certificat prouve la détention d'une clé privée et son émission par une CA de confiance, ainsi que sa validité et ses usages. Il ne dit pas si le sujet est autorisé à appeler cette API, ni sur quelles données. Il faut en plus : vérifier la chaîne, la date, le SAN/hôte, l'EKU (clientAuth/serverAuth), la révocation ou la durée courte, puis appliquer une politique d'autorisation (rôle, scope, mTLS + ACL, politique applicative) et journaliser.

3. Le secret zero est le premier secret ou la première preuve nécessaire pour en obtenir d'autres (jeton d'amorçage, clé de déchiffrement d'un coffre, credential cloud). On ne l'élimine pas totalement car il faut bien une racine de confiance ; on le déplace vers une racine matérielle (TPM, HSM), une identité de plateforme (attestation cloud, ServiceAccount, SPIFFE) ou un mécanisme d'amorçage à usage unique et courte durée, puis on le révoque.

4. Le risque est l'utilisation du jeton volé pendant les 15 minutes restantes, sans possibilité de le révoquer avant expiration. Mesures : réduire la TTL (5 min), lier le jeton au client (DPoP ou mTLS), limiter son audience et ses scopes, détecter les usages anormaux (IP, heure, volume), permettre la révocation via une liste de révocation ou une session côté serveur, et exiger une réauthentification pour les opérations sensibles.

5. Elles sont nombreuses, créées automatiquement, sans interaction humaine pour le MFA, souvent sans propriétaire clair, et persistent après le départ des personnes. Mécanismes : inventaire automatisé avec propriétaire et TTL, émission de secrets courts et dynamiques (Vault, SPIRE, identité fédérée cloud), politiques de moindre privilège testées et rotation/révocation automatisées.

</details>

# Module 2 — PKI, X.509 et mTLS

**Durée** : 4 h 30 avec TP · **Objectif** : maîtriser la chaîne de confiance, lire et vérifier un certificat sans magie, exploiter TLS 1.3 et mTLS, comprendre révocation et rotation, et construire une PKI de lab reproductible.
**Prérequis** : module 1, ligne de commande Unix, notions de cryptographie asymétrique, OpenSSL 3.x installé.

## 2.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> **Ce qu'il faut maîtriser avant de commencer** : un certificat relie une clé publique à un sujet et est signé par une autorité ; une clé privée ne se partage pas ; TLS négocie une session chiffrée et authentifie le serveur (et optionnellement le client) ; le nom d'hôte est vérifié par le client. Sachez lire un JSON et un fichier PEM (blocs `BEGIN CERTIFICATE`).
>
> | Terme | Définition précise | Piège ou confusion fréquente |
> |---|---|---|
> | **PKI** | Infrastructure qui émet, gère, révoque et publie des certificats et des clés (CA, politiques, annuaires, CRL/OCSP) | Une PKI n'est pas seulement un script `openssl` : c'est un ensemble de processus et de protections de clés |
> | **CA racine** | Autorité auto-signée, ancre de confiance, clé privée idéalement hors ligne ou dans un HSM | La distribuer sur tous les postes ne dispense pas de protéger sa clé ; une racine compromise invalide tout le domaine |
> | **CA intermédiaire** | CA signée par la racine, émet les certificats finaux, révocable sans remplacer la racine | Beaucoup d'équipes signent directement avec la racine : rotation et confinement deviennent impossibles |
> | **Certificat feuille (leaf)** | Certificat d'un serveur, d'un client ou d'une charge, signé par une CA | Un certificat serveur ne doit pas servir de certificat client (EKU) ; un certificat interne ne doit pas être accepté n'importe où |
> | **SAN (Subject Alternative Name)** | Extension listant les noms DNS, IP, URI ou adresses e-mail auxquels le certificat s'applique | Le CN n'est plus utilisé pour vérifier l'hôte par les navigateurs modernes ; un certificat sans SAN est invalide pour TLS |
> | **CN (Common Name)** | Champ du sujet historique, encore utile pour l'affichage ou certains annuaires | Croire que le CN suffit à identifier un serveur ou un client : faux en TLS moderne |
> | **EKU (Extended Key Usage)** | Usage autorisé de la clé : `serverAuth`, `clientAuth`, `codeSigning`, `emailProtection` | Un certificat sans EKU ou avec trop d'EKU élargit inutilement les usages ; les clients stricts vérifient l'EKU |
> | **Key Usage** | Contraintes cryptographiques : signature, chiffrement de clé, signature de certificat, etc. | Mettre `keyCertSign` sur un certificat feuille (ou `CA:TRUE`) peut permettre une usurpation de CA |
> | **Chaîne de confiance** | Chemin feuille → intermédiaire(s) → racine de confiance | Envoyer la racine ou l'intermédiaire dans le mauvais ordre, ou oublier l'intermédiaire, casse la vérification |
> | **TLS 1.3** | Version du protocole : échange de clés éphémère, chiffrement authentifié, certificats chiffrés, 1-RTT | TLS 1.3 ne signifie pas que le client est authentifié : sans certificat client ou jeton, le serveur ne sait pas qui appelle |
> | **mTLS** | TLS dans lequel le client présente aussi un certificat et le serveur le vérifie | mTLS authentifie un certificat, pas un droit : il faut encore mapper l'identité à une autorisation |
> | **Révocation** | Invalidation d'un certificat avant son expiration (CRL, OCSP, courte durée) | Une CRL que personne ne télécharge ou un OCSP en échec silencieux ne révoque rien en pratique |
> | **ACME** | Protocole d'émission automatisée de certificats (RFC 8555), utilisé par Let's Encrypt et les CA internes | ACME ne dispense pas de protéger la clé privée ni de surveiller les expirations |
> | **SNI** | Extension TLS indiquant le nom d'hôte demandé, permettant le choix du certificat | Le SNI est visible en clair (sauf ECH) et n'est pas une authentification ; il peut être falsifié par un client |
> | **Pinning** | Épinglage d'une clé ou d'un certificat dans un client | Un pin sur un certificat court sans plan de rotation provoque une panne massive ; préférez un pin sur une CA ou un SPKI avec rotation |
>
> **Analogie de départ** : la CA racine est le sceau de l'État ; l'intermédiaire est le service qui délivre les passeports ; le certificat est le passeport ; le SAN est la liste des pays où il est valable ; l'EKU est la mention « voyage d'affaires » ou « résident » ; la CRL est le registre des passeports perdus, que les douaniers doivent consulter. Le passeport prouve l'identité, pas le droit d'entrer dans un bâtiment précis.
>
> **Pourquoi c'est critique pour un hedge fund** : les flux entre moteurs d'ordres, passerelles de marché, services de risque et bases de positions sont chiffrés et authentifiés par certificats. Une CA compromise permet un homme du milieu parfait ; un certificat expiré peut bloquer l'envoi d'ordres ou l'accès aux données ; un mTLS mal configuré peut accepter n'importe quel client du cluster. DORA exige la sécurité des communications et la maîtrise des accès, avec des preuves de configuration et de revue.

Une PKI n'est pas un objet unique mais une **chaîne de production** : racine protégée, intermédiaires segmentés, profils de certificats, processus d'émission, distribution des chaînes, révocation, rotation, journalisation. Chaque maillon a un propriétaire et une politique. Une PKI interne mal cloisonnée peut être plus dangereuse qu'un certificat public, car elle est implicitement acceptée par des dizaines de services internes.

## 2.1 Concevoir une hiérarchie de CA et le cycle de vie

Une conception robuste sépare les rôles :

```text
       [ CA racine hors ligne ]  (HSM, 10-20 ans, pathlen:1)
                 |
        signe une fois par an / par environnement
                 v
   [ CA intermédiaire prod ]   [ CA intermédiaire staging ]  [ CA intermédiaire clients ]
        (HSM, 2-5 ans, pathlen:0)     (chacune limitée à son usage)
                 |
        emet des certificats feuilles (1 h a 90 jours)
        v
  serveurs / charges / clients / équipements
```

**Lecture pas à pas** :

- La racine ne signe jamais de certificat feuille : sa clé est rarement utilisée, souvent dans un HSM hors ligne, avec cérémonie de sauvegarde et double contrôle.
- Les intermédiaires correspondent à des **domaines d'usage** (production, staging, services internes, clients B2B) et à des environnements : une compromission de l'intermédiaire staging ne doit pas permettre d'usurper la production.
- Les certificats feuilles ont une durée courte : 90 jours maximum pour l'Internet public, 24 h ou moins pour les charges internes modernes (SPIRE, cert-manager, Vault PKI). Plus court signifie moins de temps pour un attaquant, mais plus de dépendance à l'automatisation.
- **Indicateur à surveiller** : le `pathlen` (`pathlen:1` sur la racine, `pathlen:0` sur l'intermédiaire) empêche une sous-CA non prévue de signer d'autres CA.
- **Piège** : une racine de 20 ans ne signifie pas qu'un certificat feuille peut durer 20 ans. La durée de vie doit être proportionnelle à la capacité de rotation et au risque de compromission.

À chaque niveau, documentez : qui détient la clé privée, dans quel HSM ou coffre, qui peut demander un certificat, quels noms sont autorisés, quelle durée, quels EKU, comment révoquer, et comment le renouvellement est automatisé. Une PKI sans procédure de révocation testée n'est pas une PKI complète.

## 2.2 Anatomie d'un certificat X.509 v3

Un certificat X.509 v3 contient un sujet, une clé publique, un émetteur, un numéro de série, des dates, des extensions et une signature de la CA. Les champs à contrôler en priorité :

| Champ / extension | Rôle | Bonne pratique |
|---|---|---|
| `issuer` / `subject` | Autorité émettrice et identité | Sujet lisible ; ne pas dépendre du CN pour TLS |
| `serialNumber` | Identifiant unique du certificat | Unique et aléatoire ; sert à la révocation |
| `notBefore` / `notAfter` | Fenêtre de validité | Courte ; prévoir la dérive d'horloge et l'alerte avant expiration |
| `basicConstraints` | `CA:TRUE/FALSE`, `pathlen` | `CA:FALSE` critique sur les feuilles ; `critical` sur CA |
| `keyUsage` | Opérations autorisées | Feuille ECDSA : `digitalSignature` ; RSA TLS : `digitalSignature` (et `keyEncipherment` seulement pour anciens échanges) ; CA : `keyCertSign, cRLSign` |
| `extendedKeyUsage` | Usage applicatif | `serverAuth` pour serveur, `clientAuth` pour client ; ne pas mélanger sans raison |
| `subjectAltName` | Noms DNS/IP/URI/email | Obligatoire ; lister exactement les noms servis ; wildcard limité à un niveau (`*.payments.example`) |
| `subjectKeyIdentifier` | Empreinte de la clé publique | Utile pour construire les chaînes et identifier une clé |
| `authorityKeyIdentifier` | Référence à la clé de l'émetteur | Aide les clients à choisir le bon intermédiaire |
| `CRL Distribution Points` / `AIA` | Où trouver CRL et OCSP | Utile pour les clients qui les supportent ; ne remplace pas la courte durée |
| `Name Constraints` | Restreindre les noms qu'une CA peut signer | Recommandé pour une CA interne : limite les dégâts en cas de compromission |

**Wildcards et SAN** : un certificat `*.lab.internal` couvre `payments.lab.internal` mais pas `a.b.lab.internal` ni `lab.internal`. Pour des API par tenant, préférez des certificats explicites ou une émission dynamique par charge. Un SAN IP (`IP:127.0.0.1`) n'est vérifié que si le client se connecte à l'IP et vérifie cette IP ; un SAN DNS ne couvre pas une IP.

**Taille et algorithme (repères 2026)** : RSA 2048 bits reste accepté pour la compatibilité, RSA 3072/4096 pour les racines et signatures longues ; ECDSA P-256 (environ 128 bits de sécurité), P-384 (environ 192 bits) ; Ed25519 pour les signatures modernes lorsque la chaîne d'outils le supporte. NIST SP 800-57 et les orientations de migration post-quantique déprécient RSA et ECC à horizon 2030-2035 pour les systèmes critiques : concevez l'agilité (inventaire des algorithmes, capacité à changer de CA et d'algorithme) dès maintenant.

> **Erreur de débutant**
> Générer un certificat avec `-x509` pour chaque service, sans CA intermédiaire, et le distribuer comme « certificat de confiance » à tous les clients. Vous créez des dizaines de racines impossibles à révoquer et à faire tourner. De plus, un certificat auto-signé avec `CN=localhost` et sans SAN sera rejeté par `curl`, Go, Java et les navigateurs modernes.

## 2.3 TLS 1.2 et TLS 1.3 : ce que le handshake prouve

TLS assure **confidentialité**, **intégrité** et **authentification du serveur** (optionnellement du client). En TLS 1.3 (RFC 8446) :

1. Le client envoie `ClientHello` avec versions supportées, suites cryptographiques, SNI, key shares (X25519 ou ECDHE).
2. Le serveur répond `ServerHello` avec la suite retenue et sa part d'échange de clés ; il chiffre ensuite le reste du handshake.
3. Le serveur envoie son certificat et `CertificateVerify` (signature de la transcription du handshake avec sa clé privée), puis `Finished`.
4. Le client vérifie le certificat et la signature, envoie son `Finished` ; s'il y a mTLS, il envoie son propre certificat et `CertificateVerify` (chiffrés).
5. Le trafic applicatif commence (ou en 0-RTT avec des précautions anti-rejeu).

En TLS 1.3, les suites sont uniquement AEAD (`TLS_AES_128_GCM_SHA256`, `TLS_AES_256_GCM_SHA384`, `TLS_CHACHA20_POLY1305_SHA256`), l'échange de clés est éphémère (forward secrecy), la compression et la renégociation ont disparu, et le certificat serveur n'est plus visible en clair sur le réseau. En TLS 1.2, il faut désactiver les suites faibles (RC4, 3DES, CBC non authentifié, RSA key exchange, SHA-1) et exiger ECDHE + AES-GCM ou ChaCha20-Poly1305. TLS 1.0/1.1 sont à proscrire.

Pour vérifier ce qu'un serveur expose réellement :

```bash
openssl s_client -connect payments.lab.internal:443 -servername payments.lab.internal \
  -CAfile root/root.crt -verify_hostname payments.lab.internal -tls1_3 </dev/null
```

**Lecture pas à pas** :

- `-connect` cible le service ; `-servername` envoie le SNI, indispensable derrière un load balancer TLS multi-domaines.
- `-CAfile` fournit l'ancre de confiance ; `-verify_hostname` impose la vérification du nom, ce que `curl` et les navigateurs font par défaut.
- `-tls1_3` force TLS 1.3 pour vérifier la prise en charge ; retirer l'option ou utiliser `-tls1_2` pour tester la compatibilité.
- Dans la sortie, contrôlez `Protocol : TLSv1.3`, `Cipher is TLS_AES_256_GCM_SHA384`, `Verification: OK`, `Verified peername` et `Verify return code: 0 (ok)`.
- **Piège** : `Verify return code: 0` peut apparaître alors que le serveur a refusé le client en mTLS (l'alerte arrive après). Vérifiez aussi `grep -E "alert|error"` et le journal du serveur ; avec `-verify_return_error`, le client s'arrête en cas d'échec de vérification du serveur mais cela ne remplace pas le contrôle de l'alerte d'authentification client.

> **En production / hedge fund**
> Désactivez TLS 1.0/1.1 partout, exigez TLS 1.2 minimum et TLS 1.3 en priorité. Placez les terminateurs TLS dans des zones dédiées et vérifiez que le trafic vers l'intérieur reste chiffré (mTLS ou réseau segmenté). Pour les passerelles de marché et les API de courtiers, documentez la version TLS, les suites, la durée de vie des certificats et le mécanisme de rotation : c'est une question d'audit fréquente.

## 2.4 mTLS : authentifier le client sans se tromper

En mTLS, le serveur demande un certificat client pendant le handshake, vérifie la chaîne jusqu'à une CA de confiance, vérifie la date, l'EKU `clientAuth`, la révocation, puis applique une politique d'autorisation. Une configuration « accepter n'importe quel certificat signé par la CA » n'est pas une autorisation : tous les certificats de la CA ont les mêmes droits.

```text
Client (cert alice, cle privee)                Serveur (cert payments, cle privee)
   |---- ClientHello, SNI, key share ----------->|
   |<--- ServerHello, cert serveur, CertVerify --|
   |     [verifie chaine, SAN, date, EKU]        |
   |---- cert client, CertVerify, Finished ----->|
   |     [verifie chaine, SAN, date,           |
   |      EKU clientAuth, CRL/OCSP]             |
   |<--- autorisation applicative (role, scope) -|
```

**Lecture pas à pas** du schéma :

- Le certificat serveur est vérifié côté client (chaîne, nom, date, usages) ; si le client ne vérifie pas le serveur, un homme du milieu peut collecter le certificat client.
- Le serveur vérifie le certificat client **avant** de traiter la requête ; en TLS 1.3, l'échec se matérialise par une alerte et une fermeture.
- L'identité extraite du SAN (par exemple `alice.payments.lab.internal`) sert de clé d'autorisation : l'application décide si `alice` peut lire `payments` ou seulement `reports`.
- Ne transmettez pas l'identité via un en-tête non signé (`X-Client-Cert`) sans vous assurer que le proxy supprime l'en-tête entrant et le reconstruit après validation.
- **Piège** : si le serveur fait confiance à une CA qui émet aussi des certificats serveur pour d'autres usages, un serveur compromis peut se présenter comme client. Séparez les CA par usage (serveurs, clients, charges) ou imposez des EKU et des sélecteurs.

**Cas du proxy ou du maillage** : un load balancer peut terminer mTLS et transmettre l'identité au backend, mais le backend doit faire confiance au proxy (réseau isolé, mTLS proxy→backend, en-tête nettoyé). Dans Kubernetes, SPIFFE/SPIRE et les maillages fournissent des identités de charge à la place des certificats gérés manuellement (module 4).

## 2.5 Révocation, expiration et rotation

Un certificat expiré n'est plus valide, mais un certificat volé reste valide jusqu'à son expiration si personne ne le révoque. Les mécanismes de révocation :

| Mécanisme | Fonctionnement | Avantages | Limites |
|---|---|---|---|
| **CRL** | Liste signée des numéros de série révoqués, publiée par la CA | Simple, vérifiable hors ligne | Taille croissante ; fraîcheur ; échec si le client ne télécharge pas ou ignore le fichier |
| **OCSP** | Requête en temps réel sur un numéro de série | Fraîcheur | Latence, disponibilité, privacy (le client révèle son usage), échec silencieux fréquent |
| **OCSP stapling** | Le serveur joint une réponse OCSP signée | Évite la requête client | Le serveur doit gérer et renouveler le staple ; pas universel |
| **Certificats courts** | Durée de vie de quelques heures à quelques jours | Réduit fortement la fenêtre d'exploitation ; pas de dépendance à la révocation | Nécessite une automatisation fiable et une horloge correcte ; ne remplace pas la révocation en cas de compromission immédiate |
| **ACME** | Émission et renouvellement automatisés (HTTP-01, DNS-01, TLS-ALPN-01), révocation | Supprime l'expiration manuelle | Sécuriser le compte ACME et les clés ; attention aux limites de taux |

En pratique, combinez : **courte durée + rotation automatisée + révocation d'urgence testée**. Pour une compromission de clé, la révocation doit être immédiate (CRL/OCSP ou suppression de l'identité dans SPIRE/Vault/PKI) et l'ancien certificat doit être refusé même s'il n'a pas expiré.

Avec cert-manager (Kubernetes), un objet `Certificate` typique :

```yaml
apiVersion: cert-manager.io/v1
kind: Certificate
metadata:
  name: payments-server
  namespace: payments
spec:
  secretName: payments-server-tls
  duration: 2160h          # 90 jours
  renewBefore: 360h        # renouvelle 15 jours avant expiration
  issuerRef:
    name: lab-intermediate
    kind: ClusterIssuer
  usages:
    - server auth
  dnsNames:
    - payments.payments.svc
    - payments.payments.svc.cluster.local
```

**Lecture pas à pas** :

- `secretName` est le Secret Kubernetes où cert-manager stocke le certificat, la clé et la chaîne (`tls.crt`, `tls.key`, `ca.crt`).
- `duration` et `renewBefore` définissent la fenêtre d'émission et la marge de renouvellement ; périmètre recommandé : `renewBefore` au moins 1/3 de la durée, et alerte si le renouvellement échoue.
- `issuerRef` pointe vers un émetteur qui détient la clé de la CA intermédiaire (idéalement via un HSM ou un service interne, pas un Secret lisible par tous).
- `usages` et `dnsNames` doivent correspondre exactement à ce que le service expose ; un certificat sans le nom du Service échoue côté client.
- **Indicateur à surveiller** : `cmctl status certificate payments-server -n payments` (ou `kubectl describe certificate`) doit montrer `Ready=True` et une date de renouvellement cohérente. Un `Ready=False` avec `renewal` en échec est une panne annoncée.
- **Piège** : un `Certificate` avec `duration: 24h` sans surveillance peut expirer pendant un week-end si le contrôleur est indisponible. Testez la rotation et alertez sur `certificate_expiration_timestamp_seconds` ou l'événement `Renewal` en échec.

## 2.6 Diagnostiquer une panne PKI/TLS

Ordre de diagnostic recommandé, du plus simple au plus profond :

1. **Heure** : `date -u` sur client et serveur. Un décalage de plus que la tolérance fait échouer `notBefore`/`notAfter` et les signatures de jetons.
2. **Nom** : le client appelle-t-il le nom présent dans le SAN ? `curl -v` affiche `subjectAltName` et l'erreur de correspondance.
3. **Chaîne** : le serveur envoie-t-il l'intermédiaire ? `openssl s_client -showcerts` ; un client qui ne connaît que la racine échoue avec `unable to get local issuer certificate`.
4. **Usages** : EKU `serverAuth` côté serveur, `clientAuth` côté client ; un certificat `clientAuth` seul ne peut pas servir de serveur.
5. **Clé** : la clé privée correspond-elle au certificat ? Comparez les empreintes de clé publique.
6. **Révocation** : le client vérifie-t-il la CRL/OCSP ? Attention aux échecs silencieux et aux CRL expirées.
7. **Protocole** : version et suites négociées ; un serveur qui n'accepte que TLS 1.3 et un client forcé en TLS 1.1 échouent.

Commandes de contrôle :

```bash
openssl x509 -in server/server.crt -noout -subject -issuer -dates -serial
openssl x509 -in server/server.crt -noout -ext subjectAltName,extendedKeyUsage,keyUsage,basicConstraints
openssl verify -CAfile root/root.crt -untrusted intermediate/intermediate.crt server/server.crt
openssl verify -CAfile root/root.crt -untrusted intermediate/intermediate.crt \
  -verify_hostname payments.lab.internal server/server.crt
openssl x509 -in server/server.crt -noout -pubkey | sha256sum
openssl pkey -in server/server.key -pubout | sha256sum
```

**Lecture pas à pas** :

- `-ext` cible les extensions critiques : vérifiez SAN, EKU, Key Usage et `CA:FALSE`.
- `-untrusted` fournit l'intermédiaire sans le déclarer ancre de confiance ; `-CAfile` reste la seule racine acceptée. Inverser les rôles revient à faire confiance à l'intermédiaire comme racine.
- `-verify_hostname` test un nom précis ; pour une IP, utilisez `-verify_ip`.
- Les deux empreintes `sha256sum` doivent être identiques : une clé ne correspondant pas au certificat est une erreur fréquente après un copier-coller de fichiers.
- **Piège** : ne testez pas avec `-CAfile intermediate.crt` en production pour « faire passer » une chaîne cassée. Le client doit valider jusqu'à la racine ; l'erreur de chaîne est un défaut à corriger côté serveur.

## 2.7 TP 1 — CA locale, certificats, mTLS et révocation

**Objectif** : construire une racine et une intermédiaire, émettre un certificat serveur et un certificat client avec SAN, vérifier chaîne/date/SAN, établir une session mTLS, refuser un client sans certificat ou révoqué, puis révoquer et vérifier.

**Prérequis** : OpenSSL 3.x (`openssl version`), Bash, répertoire de lab dédié. Durée : 45 à 60 minutes. Aucun privilège root nécessaire.

### Étape 1 — Préparer l'arborescence et la racine

```bash
mkdir -p ~/lab-identites-pki/tp1/{root,intermediate/newcerts,server,client}
cd ~/lab-identites-pki/tp1
openssl version
```

Créez `root/root.cnf` :

```ini
[ req ]
distinguished_name = dn
prompt = no
x509_extensions = v3_ca

[ dn ]
O = HedgeFund Lab
CN = Lab Root CA

[ v3_ca ]
basicConstraints = critical, CA:TRUE, pathlen:1
keyUsage = critical, keyCertSign, cRLSign
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid:always
```

```bash
openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-384 -out root/root.key
chmod 600 root/root.key
openssl req -x509 -new -key root/root.key -sha384 -days 3650 -config root/root.cnf -out root/root.crt
openssl x509 -in root/root.crt -noout -subject -dates -ext basicConstraints,keyUsage
```

**Lecture pas à pas** :

- `genpkey` génère une clé EC P-384 (adaptée à une racine) ; `chmod 600` limite sa lecture au propriétaire.
- `req -x509` auto-signe le certificat avec les extensions `v3_ca` ; `pathlen:1` autorise une seule sous-CA.
- La vérification attend `CA:TRUE, pathlen:1` et `Certificate Sign, CRL Sign`.
- **Piège** : ne réutilisez jamais cette clé de lab en production ; une racine réelle doit être générée dans un HSM ou hors ligne avec cérémonie et sauvegardes chiffrées.

### Étape 2 — Créer et signer l'intermédiaire

`intermediate/intermediate.cnf` :

```ini
[ req ]
distinguished_name = dn
prompt = no

[ dn ]
O = HedgeFund Lab
CN = Lab Issuing CA

[ v3_intermediate ]
basicConstraints = critical, CA:TRUE, pathlen:0
keyUsage = critical, keyCertSign, cRLSign
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid:always
```

```bash
openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-384 -out intermediate/intermediate.key
chmod 600 intermediate/intermediate.key
openssl req -new -key intermediate/intermediate.key -config intermediate/intermediate.cnf -out intermediate/intermediate.csr
openssl x509 -req -in intermediate/intermediate.csr -CA root/root.crt -CAkey root/root.key \
  -CAcreateserial -days 1825 -sha384 -extfile intermediate/intermediate.cnf \
  -extensions v3_intermediate -out intermediate/intermediate.crt
openssl verify -CAfile root/root.crt intermediate/intermediate.crt
```

Le résultat attendu est `intermediate/intermediate.crt: OK`. L'intermédiaire a `pathlen:0` : il ne peut pas créer de sous-CA.

### Étape 3 — Émettre le certificat serveur avec SAN

`server/server.ext` :

```ini
[ v3_server ]
basicConstraints = critical, CA:FALSE
keyUsage = critical, digitalSignature
extendedKeyUsage = serverAuth
subjectAltName = DNS:localhost, DNS:payments.lab.internal, IP:127.0.0.1
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid,issuer
```

```bash
openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256 -out server/server.key
chmod 600 server/server.key
openssl req -new -key server/server.key -subj "/O=HedgeFund Lab/CN=payments.lab.internal" -out server/server.csr
openssl x509 -req -in server/server.csr -CA intermediate/intermediate.crt -CAkey intermediate/intermediate.key \
  -CAserial intermediate/intermediate.srl -CAcreateserial -days 90 -sha256 \
  -extfile server/server.ext -extensions v3_server -out server/server.crt
openssl verify -CAfile root/root.crt -untrusted intermediate/intermediate.crt server/server.crt
```

**Lecture pas à pas** :

- `server.ext` déclare `CA:FALSE`, l'EKU `serverAuth` et les SAN attendus (nom local, nom métier, IP de boucle locale).
- `-CAserial` et `-CAcreateserial` gèrent le fichier de numéros de série de l'intermédiaire ; chaque certificat émis reçoit un numéro unique.
- La vérification attend `server/server.crt: OK` ; la chaîne est feuille → intermédiaire → racine.
- **Piège** : le CN `payments.lab.internal` ne dispense pas du SAN. Sans `subjectAltName`, la vérification de nom échoue.

### Étape 4 — Émettre le certificat client via la base de la CA

Pour pouvoir révoquer proprement, émettez le client avec `openssl ca` :

```bash
: > intermediate/index.txt
echo 1000 > intermediate/serial
echo 1000 > intermediate/crlnumber
```

`intermediate/ca.cnf` :

```ini
[ ca ]
default_ca = CA_default

[ CA_default ]
dir = ./intermediate
database = $dir/index.txt
new_certs_dir = $dir/newcerts
certificate = $dir/intermediate.crt
private_key = $dir/intermediate.key
serial = $dir/serial
crlnumber = $dir/crlnumber
default_md = sha256
default_days = 30
default_crl_days = 7
policy = policy_loose
unique_subject = no
copy_extensions = none

[ policy_loose ]
organizationName = supplied
commonName = supplied

[ v3_client ]
basicConstraints = critical, CA:FALSE
keyUsage = critical, digitalSignature
extendedKeyUsage = clientAuth
subjectAltName = DNS:alice.payments.lab.internal
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid,issuer

[ crl_ext ]
authorityKeyIdentifier = keyid:always
```

`client/client.cnf` :

```ini
[ req ]
distinguished_name = dn
prompt = no

[ dn ]
O = HedgeFund Lab
CN = alice.payments.lab.internal
```

```bash
openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256 -out client/client.key
chmod 600 client/client.key
openssl req -new -key client/client.key -config client/client.cnf -out client/client.csr
openssl ca -config intermediate/ca.cnf -in client/client.csr -extensions v3_client \
  -days 30 -batch -notext -out client/client.crt
openssl verify -CAfile root/root.crt -untrusted intermediate/intermediate.crt client/client.crt
```

**Lecture pas à pas** :

- `index.txt`, `serial` et `crlnumber` constituent la base de données de l'intermédiaire ; sans eux, `openssl ca` refuse de fonctionner.
- `openssl ca` signe le CSR avec l'intermédiaire et applique l'extension `v3_client` : `clientAuth` et SAN `alice.payments.lab.internal`.
- `-notext` produit un fichier PEM propre, sans texte explicatif, utilisable directement.
- **Piège** : la base de données et la clé de l'intermédiaire sont sensibles ; en production, elles vivent dans un HSM ou un service d'émission, pas dans le répertoire d'un développeur.

### Étape 5 — Vérifier chaîne, date, nom et usages (cas positifs et négatifs)

```bash
openssl verify -CAfile root/root.crt -untrusted intermediate/intermediate.crt \
  -verify_hostname payments.lab.internal server/server.crt
openssl verify -CAfile root/root.crt -untrusted intermediate/intermediate.crt \
  -verify_ip 127.0.0.1 server/server.crt
openssl verify -CAfile root/root.crt -untrusted intermediate/intermediate.crt \
  -verify_hostname evil.lab.internal server/server.crt || true
END=$(date -d "$(openssl x509 -in server/server.crt -noout -enddate | cut -d= -f2)" +%s)
openssl verify -attime $((END + 1)) -CAfile root/root.crt \
  -untrusted intermediate/intermediate.crt server/server.crt || true
```

Résultats attendus : `OK` pour les deux premiers, `Hostname mismatch` pour le nom erroné, `certificate has expired` pour la date simulée. `-attime` accepte un horodatage UNIX et permet de tester l'expiration sans changer l'horloge système.

### Étape 6 — Session mTLS avec `s_server` et `s_client`

Terminal A :

```bash
cd ~/lab-identites-pki/tp1
openssl s_server -accept 8443 -cert server/server.crt -key server/server.key \
  -cert_chain intermediate/intermediate.crt -CAfile root/root.crt \
  -Verify 2 -verify_return_error -www
```

Terminal B :

```bash
cd ~/lab-identites-pki/tp1
echo | openssl s_client -connect 127.0.0.1:8443 -CAfile root/root.crt \
  -verify_hostname payments.lab.internal -verify_return_error \
  -cert client/client.crt -key client/client.key -cert_chain intermediate/intermediate.crt -tls1_3
```

**Lecture pas à pas** :

- `-cert_chain` fournit l'intermédiaire à envoyer avec le certificat ; le client doit l'inclure pour que le serveur qui ne connaît que la racine puisse construire la chaîne.
- `-Verify 2` exige un certificat client et autorise une profondeur de 2 ; `-verify_return_error` fait échouer le handshake si la vérification échoue.
- Dans le terminal B, cherchez `Verification: OK`, `Verified peername: payments.lab.internal`, `Verify return code: 0 (ok)` et vérifiez que le serveur a bien reçu le sujet `alice.payments.lab.internal` (visible dans `s_server` ou dans la page `-www`).
- **Test négatif 1** : relancez `s_client` sans `-cert`/`-key`. Le handshake doit échouer côté serveur (`peer did not return a certificate` ou alerte).
- **Test négatif 2** : générez un certificat client auto-signé par une autre CA (« rogue ») et présentez-le : le serveur doit refuser avec `certificate verify failed`.

### Étape 7 — Révoquer le client et prouver le refus

```bash
openssl ca -config intermediate/ca.cnf -revoke client/client.crt -batch
openssl ca -config intermediate/ca.cnf -gencrl -out intermediate/intermediate.crl
openssl crl -in intermediate/intermediate.crl -noout -text | head -20
openssl verify -crl_check -CRLfile intermediate/intermediate.crl \
  -CAfile root/root.crt -untrusted intermediate/intermediate.crt client/client.crt || true
```

Attendu : `Revoking Certificate 1000.`, puis `error 23 at 0 depth lookup: certificate revoked` et `verification failed`. Pour le test mTLS avec CRL, arrêtez `s_server` et relancez-le avec `-CRL intermediate/intermediate.crl -crl_check` avant de relancer `s_client` : le serveur doit journaliser `verify error:num=23:certificate revoked` et fermer la connexion. Selon votre version d'OpenSSL, l'option de `s_server`/`s_client` peut s'appeler `-CRL` ; vérifiez avec `openssl s_server -help | grep -i crl`.

### Critères de réussite

- [ ] La racine a `CA:TRUE`, `pathlen:1`, `keyCertSign` et `cRLSign`.
- [ ] L'intermédiaire a `pathlen:0` et est vérifiée par la racine.
- [ ] Le serveur a `CA:FALSE`, `serverAuth`, SAN corrects, et la chaîne est valide.
- [ ] Le client a `clientAuth` et un SAN d'identité.
- [ ] La vérification de nom échoue pour un mauvais hôte et la vérification de date échoue après expiration.
- [ ] mTLS réussit avec le client valide, échoue sans certificat et avec un certificat d'une autre CA.
- [ ] La révocation produit une CRL et la vérification CRL échoue pour le certificat révoqué.
- [ ] Les clés privées sont en `chmod 600` et aucune n'est publiée.

### Nettoyage

```bash
cd ~
rm -rf ~/lab-identites-pki/tp1
```

> **En production / hedge fund**
> En production, les clés de CA (racine et intermédiaires) ne doivent jamais être présentes sur un poste développeur ni dans un dépôt Git. Utilisez un HSM ou un service d'émission, séparez les CA par environnement et par usage, automatisez le renouvellement, testez la révocation au moins une fois par an, et surveillez l'expiration avec des alertes à J-30, J-14 et J-3. Un certificat interne expiré peut arrêter une passerelle d'ordres : traitez les certificats comme des composants de production supervisés.

> **À savoir expliquer** : pourquoi il faut vérifier toute la chaîne (racine, intermédiaire, feuille) et pas seulement la signature de la feuille ; pourquoi un certificat valide mais sans SAN, avec un mauvais EKU ou expiré est refusé ; pourquoi mTLS ne remplace pas une autorisation applicative ; et pourquoi une CRL n'est utile que si le client la télécharge, la vérifie et la considère fraîche. La réponse attendue relie chaque contrôle à un échec concret : chaîne incomplète, erreur de nom, usage détourné, usurpation de service, révocation ignorée.

## 2.8 Quiz

1. Pourquoi une racine de CA ne doit-elle jamais signer directement des certificats feuilles ?
2. Un client reçoit `unable to get local issuer certificate`. Quelles sont les causes probables et comment diagnostiquer ?
3. À quoi servent le SAN et l'EKU ? Donnez un exemple de certificat mal configuré pour chaque champ.
4. En TLS 1.3, le certificat client est-il visible sur le réseau ? Pourquoi ?
5. Pourquoi la révocation par CRL est-elle souvent insuffisante en pratique, et comment la combiner avec les certificats courts ?

<details>
<summary>Réponses</summary>

1. Parce que la clé de la racine doit être protégée au maximum et rarement utilisée. Signer directement avec elle rend sa compromission catastrophique (toute la PKI est à refaire), empêche la rotation par environnement et mélange les usages. L'intermédiaire isole l'émission, peut être révoqué et limité par EKU/name constraints. La racine ne signe que les intermédiaires, idéalement hors ligne.

2. Causes : le serveur n'envoie pas l'intermédiaire ; le client ne possède pas la racine ou possède l'ancienne ; la chaîne est dans le mauvais ordre ; le client ne fait pas confiance au magasin système ; un proxy intercepte. Diagnostic : `openssl s_client -showcerts` pour voir les certificats envoyés, `openssl verify -CAfile root -untrusted intermediate chain` hors ligne, vérification de l'émetteur du certificat avec `openssl x509 -noout -issuer`, et contrôle du truststore du client (Go, Java, curl utilisent des magasins différents).

3. Le SAN liste les noms/IP couverts par le certificat ; l'EKU restreint l'usage (serveur, client, signature). Mal configuré : un certificat serveur avec seulement le CN et sans SAN est rejeté par les clients modernes ; un certificat client avec `serverAuth` uniquement ne sera pas accepté pour mTLS ; un certificat feuille avec `CA:TRUE` peut être utilisé pour signer.

4. Non, en TLS 1.3 le certificat client est envoyé après le `ServerHello`, dans une partie chiffrée du handshake. Seule la demande de certificat (`CertificateRequest`) et les métadonnées de handshake non chiffrées sont visibles ; le certificat et la signature `CertificateVerify` sont protégés. En TLS 1.2, le certificat client était envoyé avant `ChangeCipherSpec` et restait souvent visible.

5. La CRL peut être volumineuse, peu fraîche, non téléchargée ou ignorée par les clients ; l'OCSP ajoute latence et points de défaillance et révèle l'usage. Les certificats courts réduisent la fenêtre d'exploitation à la durée de vie sans dépendre d'un service de révocation, mais il faut une automatisation fiable et une révocation immédiate en cas de compromission (suppression de l'entrée dans Vault/SPIRE, CRL/OCSP, blocage applicatif). Combinez les deux et testez le chemin de révocation.

</details>

# Module 3 — Gestion des secrets avec Vault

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

## 3.7 TP 2 — Vault en lab : KV v2, AppRole, moindre privilège, Transit, audit, scellement

**Objectif** : déployer un Vault non-dev en conteneur, l'initialiser, le désceller avec Shamir, activer KV v2, créer une politique minimale, authentifier une charge par AppRole, émettre un secret via Transit et un certificat PKI, prouver un accès refusé, lire l'audit, sceller et désceller.

**Prérequis** : Docker en fonctionnement, `jq`, `curl`, ports 8200 libres. Durée : 60 à 75 minutes. Les secrets créés sont factices. Adaptez `VAULT_VERSION` à la version que vous avez vérifiée (`docker run --rm hashicorp/vault:${VAULT_VERSION} version`).

### Étape 1 — Démarrer Vault en mode serveur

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

### Étape 2 — Initialiser et sceller/désceller (Shamir 2/3)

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

### Étape 3 — KV v2, secrets, politique minimale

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

### Étape 4 — AppRole et preuve d'accès refusé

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

### Étape 5 — Transit et PKI : secret éphémère et certificat court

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

### Étape 6 — Audit et preuve de refus

```bash
vault_tp2 audit enable file file_path=/vault/logs/audit.log || true
vault_tp2 audit list -detailed
VAULT_TOKEN="$APP_TOKEN" vault_tp2 kv get kv/treasury/fx || true
jq -c 'select(.request.path=="kv/data/treasury/fx") |
  {type, op:.request.operation, err:.error, policies:.auth.policies}' \
  logs/audit.log | tail -6
```

Attendu : au moins une entrée de type `response` avec `"err":"permission denied"` et `policies` contenant `payments-read`/`payments-transit`. Les jetons dans les champs `client_token` sont des HMAC, pas les jetons en clair. Vérifiez aussi qu'une lecture autorisée apparaît avec `kv/data/payments/db` et `err` vide.

### Étape 7 — Sceller, vérifier le refus, désceller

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

# Module 4 — Identité de charge avec SPIFFE/SPIRE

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

## 4.7 TP 3 — SPIRE en local : entrées, X.509-SVID, JWT-SVID, refus et rotation

**Objectif** : lancer un serveur et un agent SPIRE en local, attester l'agent avec un join token, enregistrer une charge par UID, obtenir un X.509-SVID et un JWT-SVID, vérifier l'identité, prouver qu'une autre identité n'est pas délivrée, observer la rotation, et comparer avec une identité cloud.

**Prérequis** : binaires `spire-server` et `spire-agent` installés et vérifiés (release GitHub, empreinte SHA-256 contrôlée), `openssl`, `jq`, `python3`, ports locaux libres. Durée : 45 à 60 minutes. Tout se passe sous votre UID, sans root.

### Étape 1 — Préparer les binaires et les répertoires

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

### Étape 2 — Configurer et démarrer le serveur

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

### Étape 3 — Configurer, attester et démarrer l'agent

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

### Étape 4 — Enregistrer la charge et obtenir un X.509-SVID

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

### Étape 5 — JWT-SVID, validation et test négatif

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

### Étape 6 — Observer la rotation et tester l'éviction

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

### Étape 7 — Comparer avec une identité cloud (exercice guidé)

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

# Module 5 — KMS, HSM et chiffrement des clés

**Durée** : 4 h avec TP · **Objectif** : maîtriser le chiffrement d'enveloppe, la séparation KEK/DEK, le rôle du KMS et du HSM, les contrôles d'accès aux clés, la rotation, la restauration et l'agilité post-quantique.
**Prérequis** : modules 1 à 3, cryptographie symétrique de base (AES, modes, nonces), notions de PKCS#11, Python 3 pour le TP.

## 5.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> **Ce qu'il faut maîtriser avant de commencer** : la différence entre chiffrement symétrique et asymétrique, ce qu'est une clé et pourquoi sa durée de vie compte, le modèle de menace d'un vol de sauvegarde ou d'un accès cloud, et le principe du moindre privilège. Le TP utilise Python et `cryptography`, ainsi que Docker pour OpenBao.
>
> | Terme | Définition précise | Piège ou confusion fréquente |
> |---|---|---|
> | **KMS** | Service de gestion de clés : création, protection, usage (chiffrer, déchiffrer, signer), politiques, rotation, audit. La clé ne sort pas du service | Un KMS n'est pas un coffre de secrets applicatifs : il chiffre des clés ou de petits blocs ; pour les secrets, Vault/secret manager |
> | **HSM** | Module matériel dédié, résistant aux altérations, qui stocke et utilise des clés sans les exposer ; interface PKCS#11, KMIP, API propriétaire | Un HSM ne protège pas une application qui écrit la clé en clair à côté ; il ne remplace pas la politique d'accès |
> | **KEK (Key Encryption Key)** | Clé de chiffrement de clés, généralement dans un KMS/HSM, utilisée pour envelopper/dé-envelopper les DEK | Une KEK ne doit pas chiffrer directement de gros volumes ; elle a un usage unique et une politique d'accès très restreinte |
> | **DEK (Data Encryption Key)** | Clé symétrique éphémère ou par objet/tenant qui chiffre les données ; stockée uniquement sous forme enveloppée | Réutiliser la même DEK pour tous les tenants ou la stocker en clair annule la séparation |
> | **Chiffrement d'enveloppe** | Chiffrer les données avec une DEK, puis chiffrer (envelopper) la DEK avec une KEK ; stocker les deux ensembles | Le wrapped DEK n'est pas un secret inutile : sans lui, la restauration est impossible ; sans la KEK, il est inutilisable |
> | **AES-GCM** | Chiffrement authentifié : confidentialité + intégrité, avec nonce et éventuel AAD ; tag de 128 bits recommandé | Réutiliser un nonce avec la même clé casse la sécurité ; un tag tronqué ou un AAD non lié affaiblit l'authentification |
> | **Nonce / IV** | Valeur unique par chiffrement, généralement 12 octets pour GCM | Un compteur mal réinitialisé ou un `random` faible provoque des collisions ; ne jamais dériver un nonce d'un identifiant prévisible sans compteur sûr |
> | **AAD** | Données authentifiées mais non chiffrées (contexte : tenant, objet, version) | L'AAD doit être identique au déchiffrement ; ne jamais y mettre de secret (elle est en clair) |
> | **Rotation de clé** | Remplacement d'une clé par une nouvelle version ; les données peuvent être ré-enveloppées ou ré-chiffrées | Faire tourner la KEK ne ré-chiffre pas les données : il faut re-envelopper les DEK ; faire tourner la DEK impose de ré-chiffrer les données |
> | **Rewrap** | Ré-envelopper une DEK avec la nouvelle version de KEK sans exposer la DEK en clair | Nécessite un droit spécifique ; à planifier et à vérifier (les anciens wrapped DEK doivent rester lisibles pendant la transition) |
> | **Crypto-shredding** | Rendre des données irrécupérables en détruisant la clé qui les chiffre | Supprimer le pointeur ou le fichier de clé ne suffit pas si une copie ou un snapshot existe ; la suppression doit être prouvée |
> | **FIPS 140-3** | Norme de validation des modules cryptographiques, niveaux 1 à 4 (protection physique, rôles, auto-tests, tamper) | « FIPS compliant » n'est pas une certification : vérifiez le certificat CMVP, la version du module et le niveau |
> | **PKCS#11** | API standard d'accès aux HSM/tokens cryptographiques (sessions, objets, attributs, mécanismes) | Les attributs `CKA_SENSITIVE`, `CKA_EXTRACTABLE`, `CKA_WRAP` déterminent ce qui peut sortir ; les PIN sont des secrets d'accès |
> | **KMIP** | Protocole standard de gestion de clés pour HSM/KMS (OASIS) | Utile en multi-fournisseurs ; vérifiez les profils supportés et la journalisation |
> | **BYOK / HYOK** | Bring Your Own Key (importer sa clé) / Hold Your Own Key (le fournisseur utilise votre HSM) | BYOK ne garantit pas la souveraineté si le fournisseur peut utiliser la clé ; HYOK a un coût de latence et de disponibilité |
> | **Agilité cryptographique** | Capacité à changer d'algorithme, de taille de clé et de fournisseur sans réécrire les données | Nécessite un identifiant de clé/version par objet et une procédure de migration ; à concevoir avant l'urgence |
>
> **Analogie de départ** : le HSM/KMS est le coffre de la banque qui contient les clés maîtresses (KEK) ; chaque document est chiffré avec une clé jetable (DEK) rangée dans une enveloppe scellée par la KEK. Pour lire, on fait ouvrir l'enveloppe par le coffre, on obtient la clé jetable, puis on déchiffre le document. Faire tourner la KEK revient à changer le sceau du coffre : il faut re-sceller les enveloppes, pas réécrire les documents. Détruire la clé jetable rend le document illisible même si une copie du document existe : c'est le crypto-shredding.
>
> **Pourquoi c'est critique pour un hedge fund** : les données de positions, les ordres, les modèles de risque, les données clients et les journaux sont à la fois très sensibles et soumis à des obligations de conservation. Une clé compromise peut exposer des années de données ; une clé perdue peut rendre des sauvegardes inexploitables et menacer la continuité. DORA exige la protection des données, la gestion des clés et la résilience ; les exigences des investisseurs et des contreparties incluent souvent FIPS 140-3, HSM et séparation des rôles. Le chiffrement n'est crédible que si la gestion des clés l'est.

Un chiffrement sans gestion de clés est une illusion : la clé finit dans une variable d'environnement, un dépôt, une sauvegarde non chiffrée ou un fichier lisible par tous. La question centrale n'est donc pas « AES-GCM ou ChaCha20 ? » mais **où vit la clé, qui peut l'utiliser, comment elle est renouvelée, comment on prouve son usage, et comment on restaure les données après un incident**.

## 5.1 Objectifs de sécurité et séparation KEK/DEK

Le chiffrement d'enveloppe poursuit plusieurs objectifs :

- **Minimiser l'exposition de la KEK** : elle ne quitte jamais le KMS/HSM ; seuls des blocs chiffrés entrent et sortent. Une compromission d'un serveur applicatif ne donne pas la KEK, seulement les DEK enveloppées qu'il utilise.
- **Limiter le volume sous une même clé** : une DEK par tenant, par objet ou par lot réduit le nombre de chiffrements par clé et permet une rotation ciblée.
- **Réduire le coût et la latence** : un appel KMS par DEK, puis des millions d'opérations locales avec la DEK, au lieu d'un appel réseau par objet.
- **Permettre le crypto-shredding** : supprimer une DEK (et ses sauvegardes) rend les données associées irrécupérables, tout en conservant les autres données du tenant.
- **Séparer les rôles** : un service peut avoir le droit d'envelopper une DEK pour écrire, sans avoir le droit de la dé-envelopper pour lire ; le service de lecture a un droit distinct.

| Rôle | Détient | Peut faire | Ne doit pas pouvoir |
|---|---|---|---|
| HSM / KMS | KEK (et sa sauvegarde) | Wrap/unwrap, signer, auditer | Exporter la KEK en clair |
| Service d'écriture | DEK en mémoire, droit `encrypt`/`wrap` | Chiffrer localement, envelopper la DEK | Dé-envelopper pour lire les données |
| Service de lecture | Droit `decrypt`/`unwrap` | Dé-envelopper la DEK, déchiffrer | Modifier les politiques de clé ou supprimer la clé |
| Administrateur de clés | Politique de clé, rotation, attributs | Créer/rotationner/désactiver, gérer les accès | Lire les données applicatives sans passer par les services autorisés |
| Auditeur | Journaux KMS/HSM | Lire les événements et preuves | Utiliser les clés |

> **Erreur de débutant**
> Utiliser une seule clé symétrique pour chiffrer toutes les données et la partager entre tous les services, puis l'appeler « clé de chiffrement ». C'est une KEK utilisée comme DEK : rotation globale impossible sans ré-chiffrer tout, pas de crypto-shredding par tenant, et tout service compromis lit tout. Séparez systématiquement KEK (HSM/KMS) et DEK (par tenant/objet).

## 5.2 Mécanique du chiffrement d'enveloppe avec AES-GCM

```text
   +--------------------------+
   | KMS / HSM / Transit      |
   |  KEK (non exportable)    |
   +------------+-------------+
                | wrap(DEK)                | unwrap(wrapped_DEK)
                v                          ^
   +----------------------------------------------------+
   | Enregistrement stocké                              |
   |  wrapped_DEK | nonce | ciphertext | tag | metadata |
   |  (KEK id/version, algorithme, AAD, date)           |
   +----------------------------------------------------+
                ^
                | AES-256-GCM local avec DEK (32 octets)
   +----------------------------------------------------+
   | Données en clair (positions, journaux, fichiers)   |
   +----------------------------------------------------+
```

**Lecture pas à pas** :

1. Générer une DEK aléatoire de 32 octets (AES-256) depuis un CSPRNG.
2. Chiffrer les données localement avec AES-256-GCM : nonce aléatoire de 12 octets, AAD décrivant le contexte (`tenant`, `objet`, `version`), tag d'authentification de 16 octets (compris dans le ciphertext renvoyé par la bibliothèque).
3. Envelopper la DEK avec le KMS/HSM/Transit : le service reçoit `wrapped_DEK` et l'identifiant/version de la KEK. La DEK en clair est effacée de la mémoire dès que possible.
4. Stocker ensemble `wrapped_DEK`, `nonce`, `ciphertext`, `AAD` et les métadonnées (identifiant de clé, version, algorithme, date). Le stockage ne contient jamais la DEK en clair.
5. Pour déchiffrer : demander le dé-enveloppement de `wrapped_DEK` avec le principal autorisé, vérifier l'AAD et les métadonnées, déchiffrer avec AES-GCM. Toute altération du ciphertext, du tag, du nonce ou de l'AAD doit échouer.
6. Pour faire tourner la KEK : re-envelopper les `wrapped_DEK` avec la nouvelle version (`rewrap`), sans toucher aux données ; conserver l'ancienne version lisible pendant la migration, puis relever la version minimale de déchiffrement.
7. Pour faire tourner une DEK : générer une nouvelle DEK, ré-chiffrer les données (ou les ré-encrypter progressivement), puis supprimer l'ancienne DEK enveloppée lorsque plus aucune donnée ne l'utilise.

**Dimensions et limites** : AES-256-GCM ajoute 12 octets de nonce et 16 octets de tag, soit 28 octets par enregistrement. Le nonce ne doit **jamais** être réutilisé avec la même clé ; avec des nonces aléatoires de 96 bits, la limite pratique est de l'ordre de 2^32 chiffrements par clé (au-delà, le risque de collision devient significatif) : cela justifie de faire tourner les DEK avant d'atteindre cette échelle. AWS KMS limite le chiffrement direct à 4 Ko par requête (à vérifier pour votre service) : tout fichier, message ou ligne de base plus grand impose l'enveloppe. GCP KMS et Azure Key Vault ont également des limites de taille ; le chiffrement d'enveloppe est la réponse standard.

> **À savoir expliquer**
> Pourquoi l'AAD est indispensable : elle lie le ciphertext à son contexte. Sans AAD, un attaquant qui déplace un ciphertext valide d'un tenant à un autre (même clé) ou change une métadonnée non chiffrée peut obtenir un déchiffrement accepté. Avec AAD `tenant=payments;objet=positions;version=1`, tout changement de contexte provoque un échec d'authentification. L'AAD n'est pas secrète : elle est lue par le vérificateur.

## 5.3 KMS, HSM, Transit, PKCS#11, KMIP : choisir et combiner

| Solution | Où est la clé | Force | Limite | Usage typique |
|---|---|---|---|---|
| **KMS cloud managé** (AWS KMS, GCP Cloud KMS, Azure Key Vault) | Dans des HSM managés multi-locataires, la clé n'est pas exportable | Intégration IAM, audit centralisé, rotation, multi-région, faible effort | Dépendance au fournisseur, latence réseau, quotas, coût par requête, contrôle limité sur le HSM | KEK d'enveloppe, signature, chiffrement de petits secrets |
| **Cloud HSM dédié** (AWS CloudHSM, Azure Managed HSM, GCP Cloud HSM) | Dans un HSM mono-locataire | Contrôle des utilisateurs/partitions, PKCS#11, conformité renforcée | Coût mensuel élevé, exploitation, sauvegardes/restauration à gérer | Racines de confiance, clés de signature critiques, PKI, chiffrement de clés hautement sensibles |
| **HSM on-premise** | Dans un boîtier matériel chez vous/datacenter | Souveraineté, contrôle physique, latence locale | Coût capex, cérémonies, sauvegardes, haute disponibilité, compétences | Clés racine, signature de marché, exigences réglementaires strictes |
| **Transit (Vault/OpenBao)** | Chiffrée par le barrier de Vault, utilisable via API | Intégration avec les politiques Vault, audit, rotation/rewrap, pas de matériel | Vault devient un composant critique ; la clé est protégée par le scellement (KMS/HSM recommandé) | Chiffrement applicatif, KEK, signatures, enveloppe |
| **SoftHSM2 / PKCS#11 logiciel** | Fichier token logiciel | Gratuit, pratique pour développer et tester l'API PKCS#11 | **Pas un HSM certifié**, pas de protection matérielle, sauvegarde/export à maîtriser | Lab, tests d'intégration PKCS#11 |
| **KMIP** | Serveur KMIP (souvent HSM) | Standard multi-fournisseurs, gestion centralisée | Support variable des profils, complexité | Entreprises multi-HSM, migration |

**Chiffrage des coûts et des latences (ordres de grandeur à vérifier en décembre 2026)** :

- Un KMS cloud facture environ **1 USD par clé et par mois** et **0,03 USD par 10 000 requêtes** pour un chiffrement symétrique standard (les clés asymétriques et les HSM dédiés coûtent davantage ; vérifiez la grille de votre région). Avec 10 millions de chiffrements directs : environ 30 USD de requêtes, mais surtout 10 millions d'appels réseau. En enveloppe, une DEK par tenant (par exemple 200 tenants) représente quelques centaines d'appels par mois, soit quelques centimes, et les données sont chiffrées localement.
- Latence : un HSM local ou un HSM en datacenter est de l'ordre de **1 à 5 ms** par opération ; un KMS cloud régional est plutôt de l'ordre de **5 à 20 ms** (réseau et disponibilité inclus) ; Transit est de l'ordre de **1 à 10 ms** selon la topologie. Pour des millions d'objets, un appel par objet s'accumule et devient un goulot d'étranglement ; enveloppe et cache de DEK en mémoire (avec TTL) réduisent drastiquement la charge, au prix d'une gestion de l'expiration.
- Un HSM dédié managé coûte généralement de l'ordre de **1 000 à 3 000 USD par mois** (par HSM ou partition selon l'offre), sans compter la haute disponibilité (souvent deux HSM) et l'exploitation. Ce coût se justifie pour des clés racine ou des exigences réglementaires, pas pour chiffrer chaque ligne d'un journal.

**Choisir** : pour la majorité des données applicatives, un KMS cloud managé ou Transit comme KEK + DEK locales. Pour les clés racine de PKI, les clés de signature de marché ou une exigence de souveraineté, un HSM dédié ou on-premise. Pour un déploiement multi-cloud, une couche d'abstraction (interface interne `wrap`/`unwrap`, identifiant de clé, métadonnées) évite de lier les données à un fournisseur.

## 5.4 PKCS#11, HSM et contrôle d'accès

PKCS#11 expose un HSM comme un ensemble de **slots** (emplacements de token), et chaque **token** contient des **objets** (clés, certificats) manipulés via des **sessions** authentifiées par un PIN utilisateur ou SO (Security Officer). Les attributs d'un objet sont décisifs :

- `CKA_SENSITIVE = true` : la valeur de la clé privée ou secrète ne peut pas être lue.
- `CKA_EXTRACTABLE = false` : la clé ne peut pas être exportée ou enveloppée vers l'extérieur.
- `CKA_WRAP` / `CKA_UNWRAP` : autorise l'utilisation de la clé pour envelopper/dé-envelopper d'autres clés (pour une KEK).
- `CKA_ENCRYPT` / `CKA_DECRYPT` / `CKA_SIGN` / `CKA_VERIFY` : usages autorisés.
- `CKA_TOKEN = true` : objet persistant dans le token ; sinon objet de session éphémère.

Un HSM bien configuré a une KEK non extractible, `CKA_WRAP=true` pour le wrap, et un rôle d'administration distinct du rôle applicatif. Les PIN et mots de passe HSM ne doivent pas être dans l'application : ils sont fournis au démarrage par un agent, un secret de plateforme ou une saisie manuelle (cérémonie). Les sauvegardes HSM sont chiffrées et leur restauration exige un **quorum** d'administrateurs ; une sauvegarde HSM perdue peut rendre les clés irrécupérables.

**PKCS#11 en pratique** : les applications utilisent la bibliothèque fournisseur (`libsofthsm2.so`, `libCloudHSM.so`, etc.) et une configuration de module ; les URI PKCS#11 (`pkcs11:token=...;object=...;type=secret-key`) permettent de désigner un objet sans exposer son identifiant interne. Les bibliothèques doivent être épinglées et vérifiées : une bibliothèque PKCS#11 malveillante peut intercepter les PIN et les opérations. En production, le processus qui détient le PIN est aussi critique que le HSM lui-même.

> **En production / hedge fund**
> Séparez les rôles HSM : le Security Officer qui initialise et sauvegarde, l'administrateur de clés qui crée et fait tourner, l'application qui chiffre/déchiffre. Interdisez l'export des clés, journalisez chaque opération, stockez les sauvegardes HSM dans un coffre hors ligne avec double contrôle, et testez la restauration complète (y compris le déchiffrement d'une donnée réelle) au moins une fois par an. Pour les clés de signature de marché, envisagez un HSM dédié avec quorum et une procédure de crise documentée.

## 5.5 Rotation, sauvegarde, restauration et audit

**Rotation** : distinguez la rotation de la KEK (rapide, sans ré-chiffrement des données, via rewrap des DEK) et la rotation des DEK (ré-chiffrement des données, plus lourde). Un plan réaliste :

1. KeK : rotation annuelle ou semestrielle, immédiate en cas de suspicion de compromission ; conserver la version précédente pour déchiffrer les anciens `wrapped_DEK` pendant la migration.
2. DEK : rotation par tenant/période (par exemple 90 jours) ou par volume (avant 2^32 chiffrements), avec ré-enveloppement par lots et vérification de l'intégrité.
3. Procédure de rotation d'urgence : désactiver l'ancienne version (ou relever `min_decryption_version`), re-envelopper, vérifier que les lectures échouent avec l'ancienne version, puis planifier la suppression. En cas de compromission, la rotation seule ne suffit pas : identifiez toutes les données chiffrées avec la clé compromise et ré-chiffrez-les.

**Sauvegarde et restauration** : une sauvegarde chiffrée sans sa clé est inutile ; une clé sans sauvegarde est un risque de perte totale. Sauvegardez séparément :

- les données chiffrées et leurs `wrapped_DEK` + métadonnées (AAD, nonce, version) ;
- les sauvegardes du KMS/HSM (ou la politique de réplication/backup du service managé) ;
- les secrets de scellement/accès au KMS (dans un coffre distinct, avec quorum) ;
- la documentation de restauration et les contacts d'urgence.

Testez la restauration dans un environnement isolé : restaurer les données, restaurer/importer la KEK dans un KMS de test (ou utiliser une clé de test), dé-envelopper une DEK, déchiffrer un échantillon et vérifier l'AAD. Mesurez le RTO/RPO et consignez la preuve. Un test qui se contente de vérifier que le fichier de sauvegarde existe ne prouve rien.

**Audit et détection** : activez les journaux du KMS/HSM (CloudTrail, journaux d'audit KMS, syslog HSM, audit Vault pour Transit) et exportez-les hors du compte/du serveur. Surveillez :

- les opérations `Decrypt`, `Unwrap`, `Sign` anormales (pic, principal inhabituel, heure inhabituelle, adresse source) ;
- les changements de politique de clé, de version minimale, de planification de suppression ;
- les tentatives d'export de clés ou d'accès refusés ;
- les clés désactivées ou en attente de suppression (risque de perte de données) ;
- les échecs de rotation ou les clés non renouvelées.

Le journal KMS ne contient pas le plaintext ; il contient l'identifiant de clé, le principal, l'opération, la région, et parfois le contexte de chiffrement (AAD). Ne mettez jamais de secret dans le contexte de chiffrement ou les noms de clés.

> **Erreur de débutant**
> Planifier la suppression d'une clé KMS sans avoir prouvé que plus aucune donnée ni sauvegarde n'en dépend. Les KMS cloud imposent souvent un délai d'attente (par exemple 7 à 30 jours) avant suppression définitive : utilisez-le pour auditer les dépendances, désactiver d'abord la clé, vérifier les erreurs, puis seulement planifier la suppression. Une clé supprimée ne se restaure pas.

## 5.6 Agilité cryptographique et préparation post-quantique

Le risque « récolter maintenant, déchiffrer plus tard » concerne les données à longue durée de vie (données clients, historiques de transactions, secrets durables). La migration post-quantique (NIST FIPS 203 ML-KEM pour l'encapsulation de clés, FIPS 204 ML-DSA et FIPS 205 SLH-DSA pour les signatures) est en cours : NIST IR 8547 décrit une dépréciation de RSA et ECC à horizon 2030 et une interdiction vers 2035 (vérifiez la version en vigueur et les orientations de votre régulateur, notamment ANSSI et le NCSC). Les HSM et KMS ajoutent progressivement ML-KEM/ML-DSA ; SPIRE, par exemple, propose déjà des types de clés de CA ML-DSA dans les versions récentes, à vérifier selon votre version.

Sans attendre la migration complète, préparez l'**agilité** :

- stockez avec chaque donnée l'algorithme, l'identifiant de clé et la version (la métadonnée fait partie du format) ;
- abstrayez les opérations `wrap`/`unwrap`/`sign`/`verify` derrière une interface interne (pas d'appels KMS dispersés dans le code) ;
- maintenez un **inventaire cryptographique** (CBOM, par exemple en CycloneDX 1.7) : algorithmes, tailles de clé, bibliothèques, certificats, dates d'expiration, fournisseurs ;
- pour TLS, activez des groupes hybrides (X25519 + ML-KEM, par exemple `X25519MLKEM768`) lorsque les clients et serveurs le supportent ;
- pour les signatures, testez ML-DSA en laboratoire avec des données de test, sans casser la compatibilité des vérificateurs ;
- prévoyez des fenêtres de rotation de KEK et de ré-enveloppement, car un algorithme obsolète dans une KEK ne peut pas être changé sans rewrap.

## 5.7 TP 4 — Enveloppe KEK/DEK avec OpenBao Transit et SoftHSM2, rotation et restauration

**Objectif** : chiffrer localement des données avec AES-256-GCM et une DEK, envelopper la DEK avec une KEK gérée par OpenBao Transit, appliquer des politiques d'accès distinctes (encrypt vs decrypt), faire tourner la KEK et re-envelopper, détruire la DEK en clair puis prouver le déchiffrement à partir de la seule DEK enveloppée, et manipuler un token PKCS#11 SoftHSM2 en montrant qu'une clé non extractible ne sort pas.

**Prérequis** : Docker, `jq`, `curl`, Python 3 avec `cryptography`, `openssl`, facultatif `softhsm2-util` et `pkcs11-tool` (paquet OpenSC). Durée : 60 à 75 minutes. Les données et clés sont factices.

### Étape 1 — Démarrer OpenBao en mode dev et activer Transit

```bash
mkdir -p ~/lab-identites-pki/tp4
cd ~/lab-identites-pki/tp4
export OPENBAO_VERSION=2.2   # remplacez par la version 2.x que vous avez vérifiée
docker run -d --name openbao-tp4 -p 127.0.0.1:8200:8200 \
  openbao/openbao:${OPENBAO_VERSION} server -dev \
  -dev-root-token-id=root -dev-listen-address=0.0.0.0:8200
sleep 3
bao_tp4() {
  docker exec -i -e BAO_ADDR=http://127.0.0.1:8200 -e BAO_TOKEN=root \
    openbao-tp4 bao "$@"
}
bao_tp4 version
bao_tp4 secrets enable transit
bao_tp4 write -f transit/keys/envelope type=aes256-gcm96
bao_tp4 read transit/keys/envelope | jq '{name:.data.name,type:.data.type,latest:.data.latest_version}'
```

**Lecture pas à pas** :

- Le mode `-dev` est éphémère et non scellé : les données disparaissent à l'arrêt du conteneur. Il est parfait pour un TP, interdit en production.
- `transit/keys/envelope` crée une clé AES-256-GCM dont la valeur reste dans le barrier OpenBao ; l'API ne renvoie que les métadonnées.
- `jq` affiche `name`, `type` et `latest_version` (attendu : `aes256-gcm96`, version 1). Vérifiez la structure exacte de la réponse de votre version (`bao read -format=json`).
- **Piège** : ne mettez jamais le root token dans un fichier partagé ; ici il est passé par variable d'environnement de `docker exec`, dans un lab local. En production, utilisez AppRole/Kubernetes/JWT avec des politiques distinctes.

### Étape 2 — Politiques et jetons distincts (écriture vs lecture)

Créez `envelope-encrypt.hcl` et `envelope-decrypt.hcl` :

```hcl
path "transit/encrypt/envelope" {
  capabilities = ["update"]
}
```

```hcl
path "transit/decrypt/envelope" {
  capabilities = ["update"]
}
```

```bash
bao_tp4 policy write envelope-encrypt - < envelope-encrypt.hcl
bao_tp4 policy write envelope-decrypt - < envelope-decrypt.hcl
ENC_TOKEN=$(bao_tp4 token create -policy=envelope-encrypt -ttl=30m -field=token)
DEC_TOKEN=$(bao_tp4 token create -policy=envelope-decrypt -ttl=30m -field=token)
printf 'ENC_TOKEN=%s\nDEC_TOKEN=%s\n' "$ENC_TOKEN" "$DEC_TOKEN" > tokens.txt
chmod 600 tokens.txt
bao_tp4_as() {
  local tok="$1"; shift
  docker exec -i -e BAO_ADDR=http://127.0.0.1:8200 -e BAO_TOKEN="$tok" \
    openbao-tp4 bao "$@"
}
echo "Jetons crees (non affiches)"
```

**Lecture pas à pas** :

- `policy write ... -` lit la politique depuis l'entrée standard ; `docker exec -i` est nécessaire pour transmettre le fichier.
- `token create -policy=... -ttl=30m -field=token` crée un jeton à durée limitée et n'affiche que sa valeur ; le fichier `tokens.txt` est un artefact de lab à supprimer.
- La politique d'écriture ne permet que `transit/encrypt/envelope` ; la politique de lecture que `transit/decrypt/envelope`. Aucun des deux ne peut faire `rotate`, `read` sur la clé ou `rewrap`.
- **Piège** : `transit/encrypt` et `transit/decrypt` exigent la capacité `update` (pas `read`). Un `403` sur un jeton fraîchement créé vient souvent d'une politique avec `read` au lieu de `update`.

### Étape 3 — Chiffrer localement avec une DEK et envelopper la DEK

```bash
python3 -c 'import cryptography; print(cryptography.__version__)' || \
  python3 -m pip install --user cryptography

cat > envelope.py <<'PY'
#!/usr/bin/env python3
import os, sys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

mode, key_path, in_path, out_path, aad = sys.argv[1:6]
key = open(key_path, "rb").read()
if len(key) != 32:
    raise SystemExit("La DEK doit faire 32 octets")
aad_b = aad.encode()
if mode == "encrypt":
    nonce = os.urandom(12)
    data = open(in_path, "rb").read()
    ct = AESGCM(key).encrypt(nonce, data, aad_b)
    open(out_path, "wb").write(nonce + ct)
    print(f"nonce={nonce.hex()} ct_len={len(ct)} total={len(nonce)+len(ct)}")
elif mode == "decrypt":
    blob = open(in_path, "rb").read()
    nonce, ct = blob[:12], blob[12:]
    data = AESGCM(key).decrypt(nonce, ct, aad_b)
    open(out_path, "wb").write(data)
    print(f"plain_len={len(data)}")
else:
    raise SystemExit("mode: encrypt|decrypt")
PY

AAD='tenant=payments;dataset=positions;v=1'
printf 'positions: AAPL -1200, MSFT +450, EURUSD +2500000\n' > plain.txt
openssl rand 32 > dek.bin
chmod 600 dek.bin
python3 envelope.py encrypt dek.bin plain.txt payload.bin "$AAD"
DEK_B64=$(base64 -w0 dek.bin)
bao_tp4_as "$ENC_TOKEN" write -field=ciphertext \
  transit/encrypt/envelope plaintext="$DEK_B64" > dek.wrapped
cat dek.wrapped; echo
shred -u dek.bin || rm -f dek.bin
ls -l payload.bin dek.wrapped
```

**Lecture pas à pas** :

- `envelope.py encrypt` lit une DEK de 32 octets, tire un nonce aléatoire de 12 octets, chiffre avec AES-256-GCM et écrit `nonce || ciphertext || tag` (la bibliothèque inclut le tag dans `ct`).
- L'AAD `tenant=payments;dataset=positions;v=1` n'est pas stockée dans le fichier : elle doit être fournie à l'identique au déchiffrement. Stockez-la dans les métadonnées de l'enregistrement en production.
- La DEK est encodée en Base64 pour l'API Transit (`plaintext` attend du Base64), enveloppée avec le jeton d'écriture, et seule la valeur `dek.wrapped` est conservée. `shred -u` supprime la DEK en clair (sur un SSD, `shred` n'est pas une garantie physique ; c'est une démonstration logique du crypto-shredding).
- **Piège** : si vous perdez `dek.wrapped` ou la KEK, les données sont définitivement illisibles. En production, sauvegardez le wrapped DEK avec les données, pas la DEK en clair.

### Étape 4 — Contrôle d'accès : l'écriture ne peut pas lire

```bash
bao_tp4_as "$ENC_TOKEN" write -field=plaintext transit/decrypt/envelope \
  ciphertext="$(cat dek.wrapped)" || true
bao_tp4_as "$ENC_TOKEN" write -f transit/keys/envelope/rotate || true
bao_tp4_as "$DEC_TOKEN" write -field=ciphertext transit/encrypt/envelope \
  plaintext="AAAA" || true
```

Attendu : les trois commandes échouent avec un refus de permission (HTTP 403 ou équivalent `bao`). La première prouve que le service d'écriture ne peut pas déchiffrer la KEK/DEK ; la deuxième qu'il ne peut pas faire tourner la clé ; la troisième que le service de lecture ne peut pas chiffrer. Aucun jeton ne peut effectuer l'opération de l'autre ni administrer la clé.

### Étape 5 — Restauration : dé-envelopper la DEK et déchiffrer

```bash
bao_tp4_as "$DEC_TOKEN" write -field=plaintext transit/decrypt/envelope \
  ciphertext="$(cat dek.wrapped)" | base64 -d > dek.recovered
chmod 600 dek.recovered
python3 envelope.py decrypt dek.recovered payload.bin plain.recovered "$AAD"
cmp plain.txt plain.recovered && echo "RESTAURATION OK"
```

**Lecture pas à pas** :

- `transit/decrypt` renvoie le Base64 de la DEK en clair ; `base64 -d` la reconstitue dans `dek.recovered`. En production, cette DEK resterait en mémoire, jamais écrite sur disque.
- Le déchiffrement AES-GCM vérifie le tag et l'AAD ; `cmp` compare le résultat au message d'origine. Attendu : `RESTAURATION OK`.
- **Test d'intégrité** : altérez un octet du ciphertext et tentez le déchiffrement ; il doit échouer avec `InvalidTag` :

```bash
cp payload.bin payload.bad
python3 -c "p='payload.bad'; b=bytearray(open(p,'rb').read()); b[-1]^=1; open(p,'wb').write(b)"
python3 envelope.py decrypt dek.recovered payload.bad plain.bad "$AAD" || true
python3 envelope.py decrypt dek.recovered payload.bin plain.bad "tenant=payments;dataset=positions;v=2" || true
```

Attendu : les deux commandes échouent (tag invalide et AAD différente). Le second test montre que déplacer l'enregistrement vers un autre contexte (`v=2`) est détecté.

### Étape 6 — Rotation de la KEK, rewrap et preuve d'ancienne version

```bash
bao_tp4 write -f transit/keys/envelope/rotate
bao_tp4_as "$ENC_TOKEN" write -field=ciphertext transit/encrypt/envelope \
  plaintext="$(base64 -w0 dek.recovered)" > dek.wrapped.v2
cat dek.wrapped.v2; echo
bao_tp4_as "$DEC_TOKEN" write -field=plaintext transit/decrypt/envelope \
  ciphertext="$(cat dek.wrapped.v2)" | base64 -d > dek.v2.check
cmp dek.recovered dek.v2.check && echo "NOUVELLE VERSION OK"
bao_tp4_as "$DEC_TOKEN" write -field=plaintext transit/decrypt/envelope \
  ciphertext="$(cat dek.wrapped)" | base64 -d > dek.old.check
cmp dek.recovered dek.old.check && echo "ANCIENNE VERSION ENCORE LISIBLE"
bao_tp4 write -field=ciphertext transit/rewrap/envelope \
  ciphertext="$(cat dek.wrapped)" > dek.rewrapped
cat dek.rewrapped; echo
```

**Lecture pas à pas** :

- `transit/keys/envelope/rotate` crée une version 2 de la KEK (opération administrateur, root dans ce lab). Un nouveau chiffrement (wrap) produit un ciphertext portant la version 2 (le préfixe exact dépend du produit et de la version ; observez l'incrément).
- L'ancien `dek.wrapped` reste déchiffrable tant que la version minimale de déchiffrement autorise la version 1. C'est la période de transition nécessaire pour re-envelopper les données existantes.
- `transit/rewrap/envelope` ré-enveloppe le ciphertext avec la version courante sans exposer la DEK : c'est l'opération de migration à grande échelle. Vérifiez que `dek.rewrapped` se déchiffre et produit la même DEK.
- **Bonnes pratiques** : après migration de tous les wrapped DEK, relevez `min_decryption_version` pour interdire l'ancienne version, puis planifiez la suppression de l'ancienne version dans le KMS/Transit. En production, cette opération se fait par lots avec journalisation et vérification d'intégrité.
- **Piège** : faire tourner la KEK ne protège pas rétroactivement les données si l'ancienne clé a fuité. En cas de compromission, la rotation doit s'accompagner d'un re-enveloppement complet et d'une analyse d'exposition.

### Étape 7 (facultatif) — SoftHSM2 et PKCS#11 : la clé ne sort pas du token

```bash
mkdir -p tokens
export SOFTHSM2_CONF="$PWD/softhsm2.conf"
printf 'directories.tokendir = %s/tokens\nobjectstore.backend = file\nlog.level = ERROR\n' "$PWD" > "$SOFTHSM2_CONF"
softhsm2-util --init-token --slot 0 --label tp4 --pin 1234 --so-pin 123456
softhsm2-util --show-slots
PKCS11_MODULE=$(find /usr/lib /usr/lib64 -name 'libsofthsm2.so' 2>/dev/null | head -1)
echo "Module=$PKCS11_MODULE"
pkcs11-tool --module "$PKCS11_MODULE" -L
pkcs11-tool --module "$PKCS11_MODULE" -l --pin 1234 \
  --keygen --key-type AES:32 --label kek-tp4 --id 01
pkcs11-tool --module "$PKCS11_MODULE" -l --pin 1234 -O
pkcs11-tool --module "$PKCS11_MODULE" -l --pin 1234 \
  --read-object --type secrkey --id 01 --output-file kek-export.bin || true
```

**Lecture pas à pas** :

- `SOFTHSM2_CONF` isole le token dans le répertoire du lab ; `--init-token` crée un token avec un PIN utilisateur (1234) et un PIN SO (123456).
- `--keygen --key-type AES:32` génère une clé secrète AES-256 dans le token. La sortie de `-O` liste l'objet `kek-tp4` de type secret key ; la valeur n'est pas affichée.
- `--read-object` tente d'exporter la valeur : sur un token configuré avec les attributs par défaut (`CKA_SENSITIVE=true`, `CKA_EXTRACTABLE=false`), la commande doit échouer (`Unable to read object` ou équivalent). Si elle réussit, la clé est exportable : ne l'utilisez pas comme KEK et vérifiez les attributs (`CKA_EXTRACTABLE`).
- **Limite** : SoftHSM2 est un émulateur logiciel, pas un HSM certifié FIPS 140-3 ; il sert à apprendre l'API PKCS#11, pas à protéger des clés de production. En production, le même code cible un HSM certifié avec des attributs non exportables et des rôles séparés.
- **Piège** : les PIN dans la ligne de commande sont visibles dans l'historique et `ps`. Utilisez un fichier ou une saisie interactive (`-p` sans valeur) dans les environnements réels.

### Critères de réussite

- [ ] OpenBao Transit contient une clé `envelope` AES-256-GCM, version 1 initiale.
- [ ] Les politiques `envelope-encrypt` et `envelope-decrypt` sont distinctes et les jetons sont limités dans le temps.
- [ ] Le message est chiffré localement avec une DEK de 32 octets, un nonce de 12 octets et une AAD ; `payload.bin` contient nonce + ciphertext + tag.
- [ ] La DEK en clair est supprimée ; seule `dek.wrapped` subsiste.
- [ ] Le jeton d'écriture ne peut pas déchiffrer ni faire tourner la clé (403) ; le jeton de lecture déchiffre.
- [ ] La restauration dé-enveloppe la DEK et retrouve le message exact (`cmp` OK).
- [ ] Un octet modifié ou une AAD différente provoque `InvalidTag`.
- [ ] La rotation crée une version 2 ; un nouveau wrap est en v2, l'ancien reste lisible, le rewrap migre le wrapped DEK.
- [ ] (Option) SoftHSM2 génère une clé AES-256 et l'export échoue ; le module et le token sont isolés dans le lab.
- [ ] Les jetons, DEK et fichiers de clés sont supprimés au nettoyage.

### Nettoyage

```bash
docker rm -f openbao-tp4
unset SOFTHSM2_CONF
rm -rf ~/lab-identites-pki/tp4
```

> **En production / hedge fund**
> Le chiffrement d'enveloppe est la seule approche raisonnable pour les volumes de données d'un fonds. Concevez dès le départ : identifiant de clé et version dans chaque enregistrement, AAD liée au tenant et à l'objet, séparation des rôles wrap/unwrap, journalisation KMS, procédure de rotation et test de restauration. Un audit vous demandera de montrer un enregistrement réel, la politique de la clé, les journaux d'utilisation et le résultat d'un test de restauration, pas seulement un schéma.

## 5.8 Quiz

1. Pourquoi ne faut-il pas utiliser une KEK pour chiffrer directement des gigaoctets de données ? Quels problèmes concrets cela pose-t-il ?
2. Que se passe-t-il si l'on réutilise le même nonce avec la même clé AES-GCM ? Quelles mesures empêchent ce cas ?
3. Expliquez la différence entre rotation de la KEK et rotation de la DEK. Laquelle nécessite de re-chiffrer les données ?
4. Vous devez rendre irrécupérables les données d'un client qui quitte le fonds tout en conservant les autres données. Comment procédez-vous, et quelles copies faut-il considérer ?
5. Un auditeur vous demande si votre KMS est « FIPS ». Quelles preuves fournissez-vous et quelles limites devez-vous expliquer ?

<details>
<summary>Réponses</summary>

1. Parce que la KEK doit rester dans le KMS/HSM et ne pas être exposée ; chiffrer de gros volumes impose soit des appels réseau par bloc (coût, latence, limites de taille), soit de sortir la KEK du HSM (interdit). Cela rend aussi la rotation globale très lourde (il faudrait ré-chiffrer toutes les données à chaque rotation de KEK) et empêche le crypto-shredding par objet/tenant. L'enveloppe garde la KEK protégée et ne fait tourner que les DEK, avec un rewrap des DEK bien moins coûteux.

2. Réutiliser un nonce avec la même clé AES-GCM casse la confidentialité et l'intégrité : un attaquant peut récupérer des informations sur les plaintexts (XOR de deux messages) et potentiellement forger des messages. Mesures : générer les nonces avec un CSPRNG, ne jamais les réutiliser par clé, limiter le nombre de chiffrements par clé (rotation des DEK avant la limite de 2^32 pour des nonces de 96 bits), et utiliser un compteur sûr si un mode déterministe est choisi. Vérifier aussi que la bibliothèque utilise un nonce de 12 octets.

3. La rotation de la KEK crée une nouvelle version de clé de chiffrement de clés ; les DEK existantes doivent être re-enveloppées (rewrap) avec la nouvelle version, mais les données elles-mêmes ne sont pas re-chiffrées (seuls les wrapped DEK changent). La rotation de la DEK crée une nouvelle clé de chiffrement de données ; les données doivent être ré-chiffrées avec la nouvelle DEK (ou ré-encryptées par lots), et l'ancienne DEK ne peut être supprimée qu'une fois toutes les données migrées.

4. Utiliser une DEK dédiée au client (par tenant), enveloppée par la KEK. Pour supprimer les données, détruire la DEK : supprimer toutes ses copies (KMS/Transit, sauvegardes, caches, wrapped DEK dans les sauvegardes de données), planifier la suppression de la version de clé, et vérifier que les données restantes sont illisibles. Il faut considérer les sauvegardes de données, les snapshots, les répliques, les caches, les exports analytiques et les copies hors production ; sans détruire toutes les copies de la DEK, les données restent récupérables. Le crypto-shredding ne dispense pas d'une suppression physique selon la politique de rétention.

5. Fournir le certificat de validation FIPS 140-3 du module (CMVP), avec le nom exact du module, la version, le niveau (1 à 4) et le périmètre validé ; montrer que la configuration utilisée (mode, algorithmes, clés) correspond au certificat ; expliquer que « FIPS compliant » ne suffit pas, que la validation porte sur le module et pas sur toute l'application, et que les données hors du module ou les clés exportées ne sont pas couvertes. Vérifier aussi la date de validité et le fournisseur/HSM utilisé, ainsi que les éventuelles limitations (algorithmes non approuvés, services désactivés).

</details>

# Module 6 — OIDC, OAuth 2.0 et validation JWT

## 6.0 Comprendre les concepts

> **Prérequis et vocabulaire**
> - **Sujets à maîtriser** : cryptographie asymétrique (module 1), TLS et PKI (module 2), notions de secret et de politique (module 3), identité de charge de travail et audience (module 4).
> - **Objectif** : distinguer authentification et autorisation déléguée, choisir le bon flux OAuth 2.0, configurer PKCE, valider un jeton JWT sans se contenter de « lire son payload », et repérer les pièges d'intégration Kubernetes et hedge fund.

| Terme | Définition précise | Piège ou confusion fréquente |
|---|---|---|
| OAuth 2.0 | Cadre d'autorisation déléguée : un client obtient un jeton d'accès limité pour agir sur une ressource au nom d'un utilisateur ou de lui-même. | Ce n'est pas un protocole d'authentification. Un access token ne prouve pas l'identité de l'utilisateur. |
| OpenID Connect (OIDC) | Couche d'authentification au-dessus d'OAuth 2.0 : découverte `/.well-known/openid-configuration`, `id_token` signé, `userinfo`, session. | OIDC n'est pas « OAuth avec un champ email ». L'`id_token` a un contrat de validation propre. |
| Resource owner | Entité qui possède la ressource protégée : souvent l'utilisateur, parfois le service. | En client credentials, le resource owner est le client lui-même ; il n'y a pas d'utilisateur. |
| Client | Application qui demande un jeton : SPA, CLI, backend, worker. | Un client public ne peut pas garder un secret ; un backend confidentiel ne doit pas être traité comme une SPA. |
| Authorization server / IdP | Serveur qui authentifie et émet les jetons : Keycloak, Entra ID, Okta, Dex, Auth0. | L'IdP n'est pas le resource server : il ne décide pas seul des autorisations métier fines. |
| Resource server / API | Service qui reçoit le jeton et vérifie sa signature, son émetteur, son audience et ses droits. | Vérifier seulement la signature laisse passer un jeton destiné à une autre API si l'`aud` n'est pas contrôlée. |
| Access token | Jeton présenté à l'API pour accéder à une ressource ; opaque ou JWT, avec durée courte. | Un access token est un porteur : quiconque le vole peut l'utiliser jusqu'à expiration, sauf liaison cryptographique (DPoP, mTLS-bound). |
| ID token | JWT destiné au client OIDC, qui atteste l'authentification de l'utilisateur. | Un ID token ne doit jamais être envoyé à une API comme access token. |
| Refresh token | Jeton permettant d'obtenir de nouveaux access tokens sans redemander le mot de passe. | À durée longue, il doit être stocké comme un secret, rotaté, lié au client et révocable ; jamais dans le `localStorage` d'une SPA. |
| Scope | Chaîne demandée décrivant une délégation, ex. `openid profile email payments:read`. | Un scope n'est pas une permission vérifiée par magie : l'API doit l'appliquer et l'IdP doit le limiter. |
| Audience (`aud`) | Destinataire prévu du jeton : une ou plusieurs API, ou un client pour l'ID token. | Keycloak met souvent `account` dans l'access token par défaut ; il faut un mapper d'audience explicite pour l'API cible. |
| Claim | Paire clé/valeur dans un jeton : `iss`, `sub`, `aud`, `exp`, `iat`, `nonce`, `azp`, rôles. | Ne jamais mettre de secret ni de donnée personnelle sensible dans un JWT : il est lisible par base64url, pas chiffré. |
| JWT / JWS / JWE | JWT = enveloppe JSON ; JWS = signature ; JWE = chiffrement. Un JWT signé est un JWS compact `header.payload.signature`. | « JWT » ne signifie pas « chiffré ». Un JWT signé est lisible par tous ; JWE est rare en OIDC. |
| JWKS | Ensemble de clés publiques exposé par l'IdP à `.../certs` ou `jwks_uri`. | Faire confiance à n'importe quelle clé de l'URL JWKS sans vérifier l'émetteur TLS et `iss` ouvre la porte à la substitution. |
| `kid` | Identifiant de clé dans l'en-tête JWT, utilisé pour choisir la clé JWKS. | Un `kid` inconnu doit déclencher un rafraîchissement borné du JWKS, pas une boucle infinie ni un fallback « première clé ». |
| PKCE | Proof Key for Code Exchange : le client prouve au token endpoint qu'il est celui qui a initié le flux, sans secret partagé. | PKCE n'est pas réservé aux SPA ni aux clients publics ; recommandé pour tous les flux Authorization Code. |
| `state` | Valeur aléatoire liée à la session du client, renvoyée dans la redirection. | Sans `state`, un attaquant peut monter une attaque de type CSRF sur le callback. |
| `nonce` | Valeur aléatoire envoyée dans la requête d'authentification et recopiée dans l'ID token. | Vérifier `nonce` seulement à l'affichage ou après avoir déjà créé une session est trop tard. |
| `redirect_uri` | URL de retour déclarée et comparée exactement par l'IdP. | Wildcards, open redirect et comparaison partielle de préfixe sont des vulnérabilités classiques de contournement. |
| Introspection / révocation | Endpoints qui permettent à un resource server de vérifier un jeton opaque ou de révoquer un jeton. | Un JWT est autoporteur : révoquer un refresh token n'invalide pas instantanément tous les access tokens déjà émis. |
| DPoP / liaison au client | Extension qui lie un access token à une preuve de possession de clé (DPoP) ou au certificat mTLS. | Sans cela, le porteur reste vulnérable au vol ; DPoP exige un support client, IdP et API. |

**Analogie.** OAuth 2.0 est le vestiaire d'un aéroport : vous (resource owner) montrez votre passeport à l'agent (IdP), qui vous remet un badge visiteur (access token) limité à certaines zones (scopes) et à une durée (expiration). OIDC est la carte d'embarquement signée qui dit qui vous êtes au client ; elle ne permet pas d'entrer dans la zone technique. PKCE est le guichet qui vérifie que la personne qui récupère le bagage est bien celle qui a déposé le ticket. Le resource server est le portique qui scanne le badge et vérifie la zone, pas seulement la photo.

**Criticité hedge fund.** Dans une société de gestion, l'IdP est une porte d'entrée vers les données de positions, les ordres, les référentiels clients et les environnements cloud. Une validation JWT incomplète (audience non vérifiée, algorithme accepté trop large, `redirect_uri` permissif, jeton stocké dans un navigateur partagé) peut transformer une simple application de reporting en accès latéral vers des API de trading. Les régulateurs et la DORA attendent une gestion des accès privilégiés, une journalisation exploitable et une révocation rapide : l'OIDC doit être configuré comme un contrôle de sécurité, pas comme une commodité d'authentification.

## 6.1 OAuth 2.0 : rôles, flux et choix

OAuth 2.0 définit des flux (`grant_type`) selon la nature du client et la présence d'un utilisateur :

| Flux | Cas d'usage | Utilisateur | Secret client | Recommandation 2026 |
|---|---|---|---|---|
| Authorization Code + PKCE | Applications web, mobile, SPA, CLI avec navigateur | Oui | Optionnel ; PKCE obligatoire | Flux par défaut pour les utilisateurs. |
| Client Credentials | Service vers service, jobs, agents sans utilisateur | Non | Oui, ou assertion `private_key_jwt` / mTLS | Standard pour les charges de travail ; préférer une identité de charge de travail (SPIFFE, Workload Identity) quand disponible. |
| Device Authorization Grant | TV, CLI sans navigateur local, IoT | Oui | Non ou oui selon client | Utile, mais impose une page de validation utilisateur et un suivi anti-phishing. |
| Refresh Token | Renouveler un access token | Déjà authentifié | Selon client | Rotation obligatoire pour les clients publics ; durée absolue et révocation. |
| Resource Owner Password Credentials (ROPC) | Anciens scripts, tests | Oui | Non | À éviter : le client voit le mot de passe, pas de MFA moderne. |
| Implicit | Anciens SPA | Oui | Non | Interdit / obsolète ; les jetons fuient par l'URL et l'historique. |

OAuth 2.1 (draft consolidé) rend PKCE obligatoire pour Authorization Code, retire implicit et ROPC, et recommande fortement les jetons liés au client (DPoP ou mTLS). Même si votre IdP accepte encore un flux legacy, le choix par défaut en 2026 est Authorization Code + PKCE, ou client credentials avec assertion de clé privée pour les services.

Trois questions à poser avant de choisir :

1. **Y a-t-il un utilisateur ?** Si non, client credentials ou identité de charge de travail ; si oui, Authorization Code + PKCE.
2. **Le client peut-il garder un secret ?** Un backend oui ; une SPA, un mobile ou une CLI installée sur le poste non. PKCE protège le code, pas le secret intégré dans l'application.
3. **Qui vérifie quoi ?** L'IdP authentifie et émet ; l'API vérifie le jeton et applique ses autorisations métier ; le client vérifie l'ID token et gère sa session.

> **Erreur de débutant** : croire que « le client est confidentiel donc PKCE est inutile ». PKCE protège contre l'interception du code d'autorisation et les attaques par mélange de flux ; il ne coûte presque rien et doit être activé partout où Authorization Code est utilisé.

## 6.2 Authorization Code + PKCE pas à pas

### Séquence nominale

1. Le client génère `code_verifier` (43 à 128 caractères aléatoires de l'alphabet non réservé), calcule `code_challenge = BASE64URL(SHA256(code_verifier))` et choisit `state` et `nonce` aléatoires.
2. Il redirige le navigateur vers l'endpoint d'autorisation avec `client_id`, `response_type=code`, `redirect_uri`, `scope=openid ...`, `state`, `nonce`, `code_challenge`, `code_challenge_method=S256`.
3. L'IdP authentifie l'utilisateur (mot de passe, MFA, SSO), applique ses politiques, puis redirige vers `redirect_uri` avec `code` et `state`.
4. Le client compare `state` à la valeur stockée, échange le code au token endpoint en présentant `code_verifier`, le client s'authentifie s'il est confidentiel, et reçoit `access_token`, `id_token`, éventuellement `refresh_token`.
5. Le client valide l'ID token (signature, `iss`, `aud`, `exp`, `nonce`, `azp`), crée sa session, puis appelle l'API avec l'access token.
6. L'API valide l'access token (signature, `iss`, `aud`, `exp`, `nbf`, rôles/scopes) avant chaque opération.

### Durées et propriétés de sécurité

- Code d'autorisation : 30 à 60 secondes, usage unique. Un code rejoué doit échouer.
- Access token : 5 à 15 minutes pour les API sensibles ; 30 à 60 minutes maximum en pratique.
- ID token : aligné sur la session ou l'access token, typiquement 5 à 15 minutes ; sa validation initiale suffit à créer la session, mais les claims peuvent vieillir.
- Refresh token : rotation à chaque usage, détection de réutilisation, durée absolue (par exemple 8 heures ou 12 heures), révocation à la déconnexion et au départ d'un collaborateur.
- `code_challenge_method=S256` uniquement ; refuser `plain` sauf contrainte legacy documentée.

### Erreurs et abus à connaître

- **`redirect_uri` trop permissive** : un attaquant enregistre une URL ouverte et détourne le code. L'IdP doit comparer exactement l'URL déclarée, sans wildcard ni préfixe.
- **Absence de `state`** : un tiers peut provoquer une connexion de l'utilisateur sur un compte choisi par l'attaquant (login CSRF).
- **Absence de `nonce`** : rejeu d'un ID token dans une session existante.
- **Injection de jeton / mix-up** : le client envoie un code destiné à un autre IdP. Vérifier l'`iss` et ne pas accepter un émetteur découvert dynamiquement sans liste blanche.
- **Fuite par le Referer** : ne jamais mettre de jeton dans une URL de page applicative ; le code d'autorisation reste dans l'URL de callback, ce qui impose HTTPS, `Referrer-Policy` restrictive et pas de ressource tierce sur la page de callback.
- **Stockage navigateur** : privilégier un cookie `HttpOnly`, `Secure`, `SameSite=Lax` ou `Strict` pour la session ; éviter `localStorage` pour les refresh tokens. Pour les SPA, un BFF (backend for frontend) qui garde les jetons côté serveur est le modèle le plus robuste.

## 6.3 Valider un JWT et un ID token correctement

Un JWT n'est pas une chaîne magique : c'est trois segments base64url. La signature couvre `header.payload` ; le payload est lisible par tous. La validation côté API suit un ordre strict :

1. **Récupérer les métadonnées** de l'émetteur : `issuer`, `jwks_uri`, endpoints. En production, les mettre en cache et les découvrir via HTTPS avec épinglage ou liste blanche d'émetteurs.
2. **Lire l'en-tête sans faire confiance au payload** : vérifier `alg` dans une liste blanche (`RS256`, `ES256`, `EdDSA` selon votre politique), refuser `none`, `HS256` avec une clé publique RSA (confusion d'algorithme), et les algorithmes faibles. Ne déduisez jamais l'algorithme attendu du jeton seul.
3. **Sélectionner la clé par `kid`** dans le JWKS de l'émetteur vérifié. Si `kid` est inconnu, rafraîchir le JWKS au plus une fois avec limitation de débit ; si toujours inconnu, rejeter.
4. **Vérifier la signature** avec la clé publique.
5. **Vérifier `iss`** exactement contre l'émetteur configuré (pas de correspondance de préfixe).
6. **Vérifier `aud`** : l'ID token doit contenir le `client_id` comme audience (et non pas toute autre application) ; l'access token doit contenir l'identifiant de l'API cible. Si `aud` est un tableau, l'audience attendue doit y figurer.
7. **Vérifier les temps** : `exp` dans le futur, `nbf` dans le passé, `iat` cohérent, avec une tolérance d'horloge de 30 à 60 secondes maximum. Une tolérance de 5 minutes masque des problèmes de synchronisation et prolonge la fenêtre de rejeu.
8. **Vérifier les claims de contexte** : `nonce` pour l'ID token, `azp` si présent, `sub` non vide, rôles/scopes attendus. Ne pas utiliser `email` comme clé d'autorisation si l'email peut être modifié ; préférer `sub` stable et mapper vers l'identité interne.
9. **Appliquer l'autorisation métier** : le fait que le jeton soit valide ne signifie pas que l'utilisateur peut lire toutes les positions. L'API combine `sub`, rôles, scopes, tenant et règles métier.

### ID token ou access token ?

| Propriété | ID token | Access token |
|---|---|---|
| Destinataire | Client OIDC (`aud` = `client_id`) | API / resource server (`aud` = API) |
| But | Prouver l'authentification de l'utilisateur au client | Autoriser des appels sur une API |
| Contenu typique | `iss`, `sub`, `aud`, `exp`, `iat`, `nonce`, `preferred_username` | `iss`, `sub`, `aud`, `exp`, scopes, rôles, `azp` |
| Utilisation | Créer la session côté client | En-tête `Authorization: Bearer ...` vers l'API |
| Piège | L'envoyer à l'API | L'accepter comme preuve d'identité utilisateur dans le client |

### Spécificités Keycloak utiles

- Les URL OIDC d'un realm `lab` sont `http://localhost:8080/realms/lab/.well-known/openid-configuration`, `.../protocol/openid-connect/auth`, `.../token`, `.../certs`.
- Keycloak signe par défaut avec une clé RSA du realm (`RS256`). Le `kid` de l'en-tête correspond à une entrée du JWKS.
- L'access token contient souvent `aud: "account"` par défaut. Il faut ajouter un mapper d'audience (`oidc-audience-mapper`) pour y inclure l'API cible, par exemple `payments-api`.
- Les rôles apparaissent dans `realm_access.roles` et `resource_access.<client>.roles`. Les groupes dans `groups` si un mapper de groupes est configuré.
- Un client public `payments-cli` reçoit un ID token avec `aud` = `payments-cli` et `azp` = `payments-cli`. L'access token contient les rôles et, avec le mapper, `payments-api` dans `aud`.
- Les durées par défaut sont souvent 5 minutes pour l'access token et 30 minutes de session inactive ; en production, raccourcissez l'access token et ajustez la session selon le risk appetite.

### Kubernetes, API server et OIDC humain

Kubernetes peut utiliser OIDC pour authentifier les utilisateurs de `kubectl`. Ce n'est pas le mécanisme d'identité des pods : les charges de travail utilisent des ServiceAccount tokens projetés, éventuellement fédérés vers un cloud ou une solution SPIFFE. Ne mélangez pas les deux plans.

Sur Kubernetes 1.30+, la configuration structurée `AuthenticationConfiguration` remplace progressivement les flags `--oidc-*` (vérifiez la stabilité dans votre version) :

```yaml
apiVersion: apiserver.config.k8s.io/v1
kind: AuthenticationConfiguration
jwt:
- issuer:
    url: https://keycloak.example.org/realms/lab
    audiences:
    - kubernetes
    certificateAuthority:
      configMapRef:
        name: keycloak-ca
        key: ca.crt
  claimMappings:
    username:
      claim: preferred_username
      prefix: "oidc:"
    groups:
      claim: groups
      prefix: "oidc:"
```

Points de vigilance :

- Le client OIDC `kubernetes` doit exister dans Keycloak et produire un access token contenant `aud: kubernetes`.
- L'API server doit faire confiance au certificat TLS de Keycloak, ou au certificat de l'autorité qui l'a émis.
- Les claims `username` et `groups` doivent être mappés vers des objets RBAC Kubernetes ; un groupe OIDC n'a de pouvoir que si un `ClusterRoleBinding` ou `RoleBinding` le référence.
- Les jetons OIDC humains ne doivent pas être montés dans les pods ; les pods utilisent les tokens de ServiceAccount et, pour les accès cloud, l'échange de jetons fédéré.

> **En production / hedge fund** : séparez les realm ou les clients par niveau de risque (trading, reporting, back-office, admin infra). Activez MFA pour les rôles privilégiés, limitez les sessions, journalisez les événements d'authentification et d'administration, et testez la révocation d'un compte désactivé dans l'IdP jusqu'à l'API. Un jeton valide signé par l'IdP n'est pas une autorisation métier : la couche API reste responsable.

## 6.4 Journalisation, erreurs et exploitation

- **Journaliser** : identifiant de requête, `sub` (ou identifiant interne), `client_id`, résultat de validation, `kid` utilisé, motif de rejet, endpoint et latence. Ne journalisez jamais le jeton complet, un refresh token ou un code d'autorisation.
- **Alertes** : taux d'échecs de validation par API (signature, audience, expiration), pics de `invalid_grant`, réutilisation de refresh token, échecs d'authentification admin, rotation de clés inattendue, désactivation de MFA.
- **Diagnostic** : un jeton refusé pour `aud` est souvent un problème de mapper ou de client ; un jeton refusé pour signature est souvent une rotation de clé non rafraîchie ou un mauvais realm ; une boucle de redirection est souvent un `redirect_uri` ou un cookie `Secure` sur HTTP.
- **Rotation des clés de signature** : l'IdP publie plusieurs clés pendant la transition. Les API doivent accepter les anciennes clés tant que les jetons émis avec elles ne sont pas expirés, puis retirer les anciennes clés. Ne supprimez pas une clé de signature avant l'expiration du dernier jeton qu'elle a signé, sinon vous provoquez des coupures.
- **Révocation** : la déconnexion côté IdP et la révocation des refresh tokens ne suffisent pas à invalider immédiatement les access tokens JWT déjà émis. Utilisez des durées courtes, une liste de révocation ou une vérification d'introspection pour les actions les plus sensibles, et une révocation des sessions IdP pour les départs.

> **À savoir expliquer** : pourquoi un access token JWT volé reste utilisable jusqu'à son expiration, et pourquoi PKCE ne remplace pas la protection du stockage des jetons. La réponse attendue : le JWT est autoporteur et vérifié hors ligne par l'API ; PKCE protège l'échange du code, pas le porteur du jeton. On réduit la fenêtre avec des durées courtes, la rotation des refresh tokens, la liaison au client (DPoP/mTLS) et une révocation adaptée.

## 6.5 TP 5 — Flux OIDC Authorization Code + PKCE avec Keycloak et validation JWT

### Objectif et prérequis

- **Objectif** : déployer un realm Keycloak local, créer un client public avec PKCE et un mapper d'audience, obtenir des jetons par Authorization Code + PKCE, valider signature/`iss`/`aud`/`exp`/`nonce`, puis démontrer des rejets (audience incorrecte, signature altérée, PKCE invalide, algorithme `none`).
- **Prérequis** : Docker ou Podman, `curl`, `jq`, `openssl`, Python 3 avec `venv`. Répertoire de travail dédié : `mkdir -p ~/tp5-oidc && cd ~/tp5-oidc`.
- **Durée indicative** : 45 à 60 minutes. Aucune connexion à un IdP réel n'est nécessaire ; tout est local.

### Étape 1 — Démarrer Keycloak

```bash
docker run --name keycloak-tp5 -d \
  -p 8080:8080 \
  -e KC_BOOTSTRAP_ADMIN_USERNAME=admin \
  -e KC_BOOTSTRAP_ADMIN_PASSWORD='Admin-Lab-Password-1' \
  quay.io/keycloak/keycloak:26.4 start-dev

for i in $(seq 1 90); do
  code=$(curl -s -o /dev/null -w '%{http_code}' \
    http://localhost:8080/realms/master/.well-known/openid-configuration || true)
  [ "$code" = "200" ] && { echo "Keycloak prêt"; break; }
  sleep 1
done
```

Lecture pas à pas : `start-dev` lance un serveur HTTP de développement sur le port 8080 ; il ne faut pas l'utiliser en production. Les variables `KC_BOOTSTRAP_ADMIN_*` créent l'administrateur initial au premier démarrage. La boucle attend que l'endpoint de découverte du realm `master` réponde 200. Si le conteneur s'arrête, inspectez `docker logs keycloak-tp5`.

### Étape 2 — Créer le realm, les clients, l'utilisateur et le mapper d'audience

```bash
kc() {
  docker exec keycloak-tp5 /opt/keycloak/bin/kcadm.sh "$@"
}

kc config credentials --server http://localhost:8080 --realm master \
  --user admin --password 'Admin-Lab-Password-1'

kc create realms -s realm=lab -s enabled=true

kc create clients -r lab \
  -s clientId=payments-cli -s enabled=true -s publicClient=true \
  -s standardFlowEnabled=true -s directAccessGrantsEnabled=false \
  -s 'redirectUris=["http://localhost:8081/callback"]' \
  -s 'attributes={"pkce.code.challenge.method":"S256"}'

kc create clients -r lab \
  -s clientId=payments-api -s enabled=true -s publicClient=false \
  -s standardFlowEnabled=false -s directAccessGrantsEnabled=false \
  -s serviceAccountsEnabled=true

kc create users -r lab \
  -s username=alice -s enabled=true -s email=alice@example.org \
  -s firstName=Alice -s lastName=Lab -s emailVerified=true
kc set-password -r lab --username alice --new-password 'Alice-Lab-Password-1'

CLIENT_UUID=$(kc get clients -r lab -q clientId=payments-cli --fields id \
  | jq -r '.[0].id')
echo "CLIENT_UUID=$CLIENT_UUID"

kc create "clients/$CLIENT_UUID/protocol-mappers/models" -r lab \
  -s name=aud-payments-api \
  -s protocol=openid-connect \
  -s protocolMapper=oidc-audience-mapper \
  -s 'config={"included.client.audience":"payments-api","access.token.claim":"true","id.token.claim":"false"}'
```

Lecture pas à pas : `payments-cli` est public, sans secret, avec PKCE `S256` obligatoire et une seule URL de redirection exacte. `payments-api` représente l'API cible ; il est créé pour que le mapper d'audience puisse référencer son `clientId` et pour d'éventuels appels service à service. `alice` est l'utilisateur de test. Le mapper ajoute `payments-api` dans `aud` de l'access token uniquement ; l'ID token garde `aud` = `payments-cli`. Vérifiez que `CLIENT_UUID` n'est pas vide ; sinon, inspectez la sortie de `kc get clients ...`.

### Étape 3 — Préparer PKCE, le serveur de callback et le navigateur

```bash
VERIFIER=$(openssl rand 64 | base64 -w0 | tr '+/' '-_' | tr -d '=')
CHALLENGE=$(printf '%s' "$VERIFIER" \
  | openssl dgst -sha256 -binary | openssl base64 -A | tr '+/' '-_' | tr -d '=')
STATE=$(openssl rand -hex 16)
NONCE=$(openssl rand -hex 16)

echo "VERIFIER=$VERIFIER"
echo "CHALLENGE=$CHALLENGE"

python3 -m http.server 8081 --bind 127.0.0.1
```

Gardez le serveur Python dans un terminal séparé : il affichera la requête `/callback?code=...&state=...` ; il répondra 404, ce qui est normal, mais le code sera visible dans le terminal. Dans un autre terminal, ouvrez l'URL :

```bash
AUTH_URL="http://localhost:8080/realms/lab/protocol/openid-connect/auth?client_id=payments-cli&response_type=code&scope=openid%20profile%20email&redirect_uri=http%3A%2F%2Flocalhost%3A8081%2Fcallback&state=$STATE&nonce=$NONCE&code_challenge=$CHALLENGE&code_challenge_method=S256"
echo "$AUTH_URL"
```

Ouvrez cette URL dans un navigateur, connectez-vous avec `alice` / `Alice-Lab-Password-1`. Après redirection, copiez le paramètre `code` de l'URL dans le terminal (ou du journal du serveur Python) et vérifiez que `state` correspond à `$STATE`. Le code est à usage unique et expire rapidement : enchaînez immédiatement l'étape suivante. Si vous voyez une page Keycloak d'erreur « Invalid parameter: redirect_uri », l'URI enregistrée et l'URI demandée diffèrent (schéma, port, `localhost` vs `127.0.0.1`).

### Étape 4 — Échanger le code avec le vérificateur PKCE

```bash
CODE='<coller_le_code>'

curl -sS -X POST \
  http://localhost:8080/realms/lab/protocol/openid-connect/token \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  --data-urlencode grant_type=authorization_code \
  --data-urlencode code="$CODE" \
  --data-urlencode redirect_uri='http://localhost:8081/callback' \
  --data-urlencode client_id=payments-cli \
  --data-urlencode code_verifier="$VERIFIER" \
  -o tokens.json

jq '{token_type, expires_in, refresh_expires_in, scope,
     has_access:(.access_token!=null), has_id:(.id_token!=null),
     has_refresh:(.refresh_token!=null), error, error_description}' tokens.json

jq -r .access_token tokens.json > access.jwt
jq -r .id_token tokens.json > id.jwt
```

Attendu : `token_type: "Bearer"`, `expires_in` autour de 300 secondes, `has_access`, `has_id`, `has_refresh` à `true`, pas de champ `error`. Le token endpoint vérifie que `SHA256(code_verifier)` correspond au `code_challenge` présenté à l'étape d'autorisation. Sans `code_verifier` correct, il répond `400 invalid_grant`.

### Étape 5 — Valider les jetons en Python

```bash
python3 -m venv .venv-tp5
. .venv-tp5/bin/activate
pip install --quiet 'PyJWT[crypto]>=2.10,<3'

cat > verify_oidc.py <<'PY'
#!/usr/bin/env python3
import json
import sys
import jwt
from jwt import PyJWKClient, exceptions

issuer = "http://localhost:8080/realms/lab"
jwks_url = f"{issuer}/protocol/openid-connect/certs"
token_file = sys.argv[1]
audience = sys.argv[2]
expected_nonce = sys.argv[3] if len(sys.argv) > 3 else None

token = open(token_file, encoding="utf-8").read().strip()
jwks = PyJWKClient(jwks_url)

try:
    signing_key = jwks.get_signing_key_from_jwt(token)
    claims = jwt.decode(
        token,
        signing_key.key,
        algorithms=["RS256"],
        audience=audience,
        issuer=issuer,
        leeway=30,
        options={"require": ["iss", "aud", "exp", "iat", "sub"]},
    )
    if expected_nonce is not None and claims.get("nonce") != expected_nonce:
        raise exceptions.InvalidTokenError("nonce mismatch")
except exceptions.PyJWTError as exc:
    print(f"INVALID: {type(exc).__name__}: {exc}")
    sys.exit(1)

print("VALID")
print(json.dumps(
    {k: claims[k] for k in ("iss", "aud", "sub", "azp", "exp", "iat", "nonce") if k in claims},
    indent=2,
))
PY

python3 verify_oidc.py access.jwt payments-api
python3 verify_oidc.py id.jwt payments-cli "$NONCE"
```

Lecture pas à pas : `PyJWKClient` télécharge le JWKS et choisit la clé dont le `kid` correspond à l'en-tête. `jwt.decode` impose `RS256` (liste blanche), vérifie la signature, `iss`, `aud`, `exp`, `nbf` et `iat`, avec 30 secondes de tolérance. L'access token est validé pour l'audience `payments-api` ; l'ID token pour `payments-cli`, avec le `nonce` initial. Affichez l'en-tête pour voir `alg` et `kid` :

```bash
python3 -c 'import base64,json,sys; t=open(sys.argv[1]).read().strip().split(".")[0]; print(json.dumps(json.loads(base64.urlsafe_b64decode(t + "=" * (-len(t) % 4))), indent=2))' access.jwt
```

### Étape 6 — Tests négatifs

**6a. Audience incorrecte.**

```bash
python3 verify_oidc.py access.jwt wrong-api || true
```

Attendu : `INVALID: InvalidAudienceError: Invalid audience`. C'est le contrôle qui empêche un jeton émis pour le portail de lecture d'être accepté par l'API de paiement.

**6b. Signature altérée.**

```bash
python3 - <<'PY'
parts = open("access.jwt", encoding="utf-8").read().strip().split(".")
parts[1] = parts[1][:-1] + ("A" if parts[1][-1] != "A" else "B")
open("access.tampered.jwt", "w", encoding="utf-8").write(".".join(parts))
PY
python3 verify_oidc.py access.tampered.jwt payments-api || true
```

Attendu : `INVALID: InvalidSignatureError: Signature verification failed`. Même si le payload reste lisible et semble inchangé, la signature ne couvre plus les mêmes octets.

**6c. Algorithme `none`.**

```bash
python3 - <<'PY'
import base64, json
from pathlib import Path

def b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()

parts = Path("access.jwt").read_text(encoding="utf-8").strip().split(".")
header = json.loads(base64.urlsafe_b64decode(parts[0] + "=" * (-len(parts[0]) % 4)))
header["alg"] = "none"
Path("none.jwt").write_text(b64(json.dumps(header).encode()) + "." + parts[1] + ".")
PY
python3 verify_oidc.py none.jwt payments-api || true
```

Attendu : `INVALID: InvalidAlgorithmError` (ou erreur de clé/signature selon la version de PyJWT, mais jamais `VALID`). Le décodeur n'accepte que `RS256` ; il ne déduit pas l'algorithme du jeton.

**6d. Mauvais `code_verifier` PKCE.** Relancez une autorisation pour obtenir un second code (l'utilisateur est déjà connecté, la redirection est immédiate) :

```bash
STATE2=$(openssl rand -hex 16)
NONCE2=$(openssl rand -hex 16)
echo "http://localhost:8080/realms/lab/protocol/openid-connect/auth?client_id=payments-cli&response_type=code&scope=openid%20profile%20email&redirect_uri=http%3A%2F%2Flocalhost%3A8081%2Fcallback&state=$STATE2&nonce=$NONCE2&code_challenge=$CHALLENGE&code_challenge_method=S256"
```

Copiez le nouveau code, puis tentez l'échange avec un vérificateur erroné :

```bash
CODE2='<coller_le_nouveau_code>'
curl -sS -o pkce_fail.json -w 'HTTP %{http_code}\n' -X POST \
  http://localhost:8080/realms/lab/protocol/openid-connect/token \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  --data-urlencode grant_type=authorization_code \
  --data-urlencode code="$CODE2" \
  --data-urlencode redirect_uri='http://localhost:8081/callback' \
  --data-urlencode client_id=payments-cli \
  --data-urlencode code_verifier="$(openssl rand -hex 32)"
jq '{error, error_description}' pkce_fail.json
```

Attendu : HTTP 400, `error: "invalid_grant"` et une description mentionnant la vérification PKCE. Le code n'a pas été échangé correctement ; il ne peut pas être rejoué avec le bon vérificateur après cet échec (usage unique).

**6e. `nonce` incorrect.** Sur l'ID token déjà validé, le script avec un mauvais nonce doit échouer :

```bash
python3 verify_oidc.py id.jwt payments-cli '0000' || true
```

Attendu : `INVALID: InvalidTokenError: nonce mismatch`.

### Étape 7 — Clé de signature, rotation et configuration Kubernetes/OIDC

Inspectez le JWKS :

```bash
curl -sS http://localhost:8080/realms/lab/protocol/openid-connect/certs \
  | jq -r '.keys[] | [.kid, .alg, .use, .kty] | @tsv'
```

Notez le `kid` de la clé utilisée par votre access token. Dans la console d'administration Keycloak (`http://localhost:8080/admin`, realm `lab`), allez dans **Realm settings > Keys > Providers > rsa-generated > Edit > Generate new keys** (le libellé peut varier selon la version 26.x). Demandez de nouveaux jetons : l'en-tête `kid` change, l'ancien jeton reste vérifiable tant que l'ancienne clé publique figure dans le JWKS. Une API doit donc gérer un `kid` inconnu en rafraîchissant le JWKS, et ne jamais supprimer une clé de signature avant l'expiration des jetons émis avec elle.

Créez le livrable de configuration Kubernetes pour l'authentification humaine (adaptez l'URL, le nom du ConfigMap et la version de votre cluster) :

```bash
cat > k8s-oidc.yaml <<'YAML'
apiVersion: apiserver.config.k8s.io/v1
kind: AuthenticationConfiguration
jwt:
- issuer:
    url: https://keycloak.example.org/realms/lab
    audiences:
    - kubernetes
    certificateAuthority:
      configMapRef:
        name: keycloak-ca
        key: ca.crt
  claimMappings:
    username:
      claim: preferred_username
      prefix: "oidc:"
    groups:
      claim: groups
      prefix: "oidc:"
YAML

python3 -c 'import yaml; d=yaml.safe_load(open("k8s-oidc.yaml")); assert d["kind"]=="AuthenticationConfiguration"; print("YAML lisible:", d["kind"])'
```

Si PyYAML n'est pas installé, `pip install pyyaml` dans le venv ou vérifiez le fichier visuellement ; l'essentiel est de ne pas appliquer une configuration non testée à un cluster de production. Le client `kubernetes` doit exister dans Keycloak avec un mapper d'audience `kubernetes`, et l'API server doit faire confiance au certificat TLS de Keycloak. Testez ensuite avec un `kubeconfig` utilisant un jeton OIDC et `kubectl auth whoami` / `kubectl auth can-i` sur un cluster de laboratoire.

### Critères de réussite

- [ ] Keycloak démarre et l'endpoint de découverte du realm `lab` répond 200.
- [ ] Le client public `payments-cli` impose PKCE `S256` et une URL de redirection exacte.
- [ ] Un code d'autorisation est échangé avec le bon `code_verifier` ; `tokens.json` contient access token, ID token et refresh token.
- [ ] L'access token est validé avec `aud` contenant `payments-api`, `iss` correct et signature valide.
- [ ] L'ID token est validé pour `payments-cli` et le `nonce` initial.
- [ ] Les tests négatifs échouent : mauvaise audience, signature altérée, `alg=none`, mauvais `nonce`, mauvais `code_verifier`.
- [ ] Le JWKS affiche `kid`, `alg` et `use`, et vous savez expliquer le comportement lors d'une rotation de clé.
- [ ] Le fichier `k8s-oidc.yaml` est créé et cohérent avec la documentation de votre version de Kubernetes.

### Nettoyage

```bash
deactivate || true
rm -rf .venv-tp5 tokens.json access.jwt id.jwt access.tampered.jwt none.jwt pkce_fail.json verify_oidc.py k8s-oidc.yaml
docker rm -f keycloak-tp5
```

> **À savoir expliquer** : pourquoi un ID token ne doit pas être accepté par une API, pourquoi `aud` et `nonce` sont des contrôles distincts, et pourquoi la rotation de clé impose de conserver temporairement les anciennes clés publiques. Un ID token prouve l'utilisateur au client ; une API attend un access token destiné à elle-même. `aud` empêche la confusion de destinataire ; `nonce` lie l'ID token à la requête d'authentification du client. Les anciens jetons restent valides jusqu'à leur `exp`, donc retirer trop tôt une clé casse les sessions en cours.

## 6.6 Quiz

1. **Un access token JWT signé avec `aud: "account"` arrive sur l'API `payments-api`. Que doit faire l'API ?**
   - A. Accepter : la signature est valide.
   - B. Refuser : l'audience attendue n'est pas présente.
   - C. Accepter si `scope` contient `payments:read`.
   - D. Re-signer le jeton avec la bonne audience.

2. **Quel est le rôle principal de PKCE ?**
   - A. Chiffrer l'access token.
   - B. Remplacer TLS.
   - C. Prouver au token endpoint que le client qui échange le code est celui qui a initié le flux, sans secret partagé.
   - D. Vérifier l'audience du JWT.

3. **Pourquoi ne faut-il pas accepter `alg: "none"` ou `HS256` avec une clé publique RSA ?**
   - A. Parce que ces algorithmes sont plus lents.
   - B. Parce que base64url n'est pas standard.
   - C. Parce que Keycloak ne les produit jamais.
   - D. Parce que l'attaquant peut forger un jeton non signé ou utiliser la clé publique comme secret HMAC.

4. **Quel est le bon couple de validations ?**
   - A. ID token : `aud` = client OIDC et `nonce` ; access token : `aud` = API cible.
   - B. ID token : `aud` = API cible ; access token : `nonce`.
   - C. ID token et access token : uniquement la signature.
   - D. Access token : `aud` = client OIDC ; ID token : rôles métier.

5. **Après rotation de la clé de signature Keycloak, une API refuse les nouveaux jetons (`kid` inconnu). Quelle est la réaction correcte ?**
   - A. Désactiver la vérification de signature.
   - B. Utiliser la première clé du JWKS par défaut.
   - C. Rafraîchir le JWKS avec une limitation de débit, puis rejeter si `kid` reste inconnu.
   - D. Redémarrer Keycloak.

<details><summary>Réponses</summary>

1. **B.** L'API doit vérifier que son audience est présente dans `aud`. Un jeton valide mais destiné à un autre service ne doit pas être accepté, même avec un scope tentant. La signature ne prouve pas le destinataire.
2. **C.** PKCE lie le code d'autorisation au client qui l'a initié via le hash du `code_verifier`. Il ne chiffre rien et ne remplace ni TLS ni la validation des jetons.
3. **D.** `none` supprime la signature ; avec `HS256`, un attaquant peut prendre la clé publique RSA exposée dans le JWKS comme secret HMAC et forger un jeton. La liste blanche d'algorithmes et la sélection de clé par `kid` sont indispensables.
4. **A.** L'ID token est destiné au client (`aud` = `client_id`, `nonce` vérifié) ; l'access token est destiné à l'API (`aud` = API cible). Les rôles/scopes restent une couche d'autorisation distincte.
5. **C.** Un `kid` inconnu peut signaler une rotation légitime : il faut rafraîchir le JWKS, mais de façon bornée pour éviter un déni de service. Si la clé reste absente, le jeton doit être rejeté ; jamais de contournement de signature.

</details>

# Module 7 — Exploitation, rotation, audit et réponse à incident

## 7.0 Comprendre les concepts

> **Prérequis et vocabulaire**
> - **Sujets à maîtriser** : modules 2 (PKI/TLS), 3 (Vault), 4 (SPIFFE/SPIRE), 5 (KMS/HSM), 6 (OIDC/JWT).
> - **Objectif** : exploiter dans la durée les identités et les secrets : inventaire, rotation sans coupure, journalisation exploitable, réponse à incident, exercices de crise et preuves d'audit pour un environnement financier.

| Terme | Définition précise | Piège ou confusion fréquente |
|---|---|---|
| Cycle de vie | Émission → distribution → utilisation → rotation → révocation → destruction, avec propriétaire et durée de vie documentés. | Croire qu'un secret créé et déployé est terminé ; sans propriétaire ni date d'expiration, il devient dette technique et risque. |
| Rotation | Remplacement d'un secret ou d'une clé par une nouvelle valeur, avec transition contrôlée des consommateurs. | « Rotation » n'est pas « suppression » : si tous les clients ne rechargent pas, la rotation coupe le service. |
| Rekey / rewrap | Rechiffrer des données ou des clés encapsulées avec une nouvelle clé sans changer les données en clair. | Rechiffrer la KEK ne change pas les DEK ; il faut `rewrap` les enveloppes ou faire tourner la KEK cible. |
| Révocation | Invalidation explicite d'un secret, d'un certificat ou d'un jeton avant sa date d'expiration. | Révoquer dans Vault ne met pas à jour la CRL d'une CA, et révoquer un refresh token n'annule pas les access tokens JWT déjà émis. |
| Crypto-shredding | Destruction de la clé de déchiffrement pour rendre les données chiffrées inexploitables. | Ne détruit pas les sauvegardes ou répliques qui contiennent encore la clé ; la preuve de destruction doit couvrir tous les supports. |
| Break-glass | Procédure d'accès d'urgence, exceptionnelle, tracée et révocable après usage. | Compte partagé permanent, mot de passe dans un wiki ou root token Vault sans double contrôle : ce n'est pas du break-glass. |
| Double contrôle / séparation des duties | Deux personnes ou deux rôles doivent coopérer pour une opération critique ; personne ne cumule demande et validation. | « Deux regards » sans trace ni impossibilité technique de contournement n'est qu'une convention sociale. |
| Cérémonie de clés | Procédure formalisée de génération, sauvegarde et activation de clés critiques (CA racine, HSM, root token) en présence de témoins. | Improviser la cérémonie en visio sans script, sans quorum et sans journal des opérations rend la preuve d'audit inutilisable. |
| Journal d'audit | Trace horodatée, attribuable et idéalement infalsifiable des événements de sécurité. | Un journal local modifiable par l'attaquant, sans NTP ni centralisation, ne vaut presque rien en incident. |
| SIEM / détection | Collecte, corrélation et alerte sur les événements ; règles et seuils testés. | Tout journaliser sans alerter n'est pas de la détection ; alerter sans procédure de tri n'est pas une réponse. |
| MTTD / MTTR | Temps moyen de détection / de remédiation. | Optimiser le MTTR en supprimant les preuves ou en rotatant à l'aveugle sans comprendre l'accès initial. |
| Blast radius | Ensemble des systèmes, données et identités impactés par la compromission d'un secret. | Un jeton très privilégié avec durée longue transforme une fuite mineure en compromission complète. |
| Agilité cryptographique | Capacité à changer d'algorithme, de taille de clé, de fournisseur sans réécrire les applications. | Attendre la dépréciation d'un algorithme pour découvrir que la clé est codée en dur dans dix services. |
| RPO / RTO | Perte de données maximale acceptable / temps de restauration cible. | Sauvegarder un Vault scellé ou un HSM sans avoir testé la restauration ne garantit ni RPO ni RTO. |
| DORA / NIS2 / ISO 27001 | Cadres européens/réglementaires et normatifs de gestion des risques TIC, incidents, continuité, tiers. | La conformité documentaire n'est pas la sécurité opérationnelle : un runbook jamais testé ne protège personne. |
| Tabletop | Exercice de simulation sur table d'un scénario de crise, sans impact sur la production. | Exercice qui se limite à « on appelle le RSSI » sans chronologie, décisions, preuves ni actions correctives. |

**Analogie.** Exploiter des identités et des clés, c'est entretenir le réseau électrique d'une salle de marché : les câbles (certificats, jetons, clés) ont une durée de vie, des disjoncteurs (rotations, révocations), des compteurs (audit) et des procédures de coupure d'urgence (break-glass). On ne change pas un transformateur en pleine séance sans plan de bascule ; on ne découvre pas le plan de secours le jour de la panne. Le journal d'audit est la boîte noire : il doit survivre à l'accident et permettre de comprendre ce qui s'est passé.

**Criticité hedge fund.** Une compromission d'identité peut mener à des ordres non autorisés, une exfiltration de positions ou de données clients, un mouvement de fonds, ou une altération de référentiels de risque. Les régulateurs attendent une gouvernance des risques TIC, une classification et une notification des incidents majeurs, une continuité testée et une gestion des tiers. La différence entre un incident contenu et une crise systémique tient souvent à quelques heures : savoir quel jeton a fuité, quelles API il pouvait appeler, comment le révoquer et comment le prouver.

## 7.1 Cycle de vie et inventaire

Un secret sans inventaire est un secret sans contrôle. Pour chaque actif, documentez :

- **Identité/secret** : certificat, clé privée, mot de passe, token, clé API, DEK/KEK, identité SPIFFE, client OIDC.
- **Propriétaire métier et technique** : qui répond en cas de compromission, qui valide la rotation.
- **Emplacement** : coffre, HSM, KMS, Kubernetes Secret, CI/CD, poste de travail, variable d'environnement, code.
- **Consommateurs** : quels services, quels environnements, quelles machines ; nombre d'instances et mécanisme de rechargement.
- **Criticité et données protégées** : trading, règlement, reporting réglementaire, RH, lab.
- **Durée de vie et politique de rotation** : 24 h pour un secret dynamique, 90 jours pour un certificat interne, 1 an pour un certificat public, etc.
- **Procédure de révocation** : commande exacte, délai de propagation, dépendances (CRL, JWKS, cache, sessions).
- **Sauvegarde/restauration** : où sont les clés de sauvegarde, qui peut les restaurer, dernier test de restauration.

**Indicateurs utiles** : pourcentage de secrets sous gestion centralisée, âge médian et âge maximal des clés, taux de rotation automatique réussie, nombre de secrets détectés hors coffre, temps médian de révocation, nombre de certificats expirant sous 30 jours, nombre d'accès break-glass et durée de vie des exceptions.

**Découverte** : scannez les dépôts et images pour les secrets accidentellement commités, les fichiers de configuration et les variables d'environnement ; inventoriez les certificats via les points de terminaison TLS et les journaux de transparence lorsque c'est pertinent ; interrogez les API des coffres, des clusters et des fournisseurs cloud. Un secret trouvé dans Git est compromis : le retirer de l'historique ne suffit pas, il faut le révoquer et le remplacer.

## 7.2 Rotation sans coupure et révocation

### Patterns de rotation

1. **Rotation à double clé / période de recouvrement** : émettre la nouvelle clé, la distribuer, vérifier que tous les consommateurs l'utilisent, puis révoquer l'ancienne après la fenêtre de transition. Pour les secrets symétriques (clés API), accepter temporairement les deux valeurs côté serveur.
2. **Identités éphémères** : préférer des identités courtes (SVID SPIRE, tokens Vault dynamiques, ServiceAccount tokens projetés, clés de courte durée) plutôt qu'une rotation manuelle. La meilleure rotation est celle qui est automatique et fréquente.
3. **Rotation côté client et côté serveur** : pour un certificat, le serveur présente le nouveau certificat et la chaîne ; les clients doivent faire confiance à la nouvelle chaîne et ne pas épingler une feuille ou une clé privée.
4. **Rotation KEK/DEK** : faire tourner la KEK, ré-envelopper les DEK (`rewrap`), puis faire tourner les DEK et rechiffrer progressivement les données si nécessaire. Conservez les anciennes versions le temps de la migration.
5. **Rotation des secrets de signature OIDC/JWT** : publier la nouvelle clé dans le JWKS avant de signer avec, accepter les anciennes clés pendant la durée de vie maximale des jetons, puis retirer les anciennes clés.
6. **Rotation des accès humains** : mot de passe + MFA, clés SSH, tokens d'API personnels, sessions IdP. La rotation d'un mot de passe ne révoque pas toujours les sessions existantes : prévoir la révocation des sessions et des refresh tokens.

### Runbook A — Rotation d'un certificat TLS serveur

```text
1. Vérifier l'échéance et l'empreinte du certificat en service :
   openssl s_client -connect api.interne:443 -servername api.interne </dev/null 2>/dev/null \
     | openssl x509 -noout -subject -issuer -dates -fingerprint -sha256
2. Émettre le nouveau certificat avec la même identité (SAN, usages) et la même chaîne de confiance.
3. Déployer sur une instance pilote, recharger le service (ex. nginx -s reload, systemctl reload).
4. Vérifier localement et à distance :
   openssl s_client -connect api.interne:443 -servername api.interne -verify_return_error </dev/null
   echo | openssl s_client -connect api.interne:443 -servername api.interne 2>/dev/null \
     | openssl x509 -noout -dates -fingerprint -sha256
5. Déployer progressivement sur le reste du parc ; surveiller les erreurs TLS et les logs clients.
6. Après la fenêtre de recouvrement, révoquer l'ancien certificat si la politique l'exige, mettre à jour la CRL/OCSP.
7. Vérifier que les clients qui épinglaient l'ancien certificat ont été migrés ; sinon, décider d'un plan de sortie.
```

`-verify_return_error` transforme une alerte de vérification en échec explicite : c'est le bon réflexe pour un test de reconnaissance. Ne testez pas seulement le numéro de série ou la date : vérifiez SAN, chaîne, usage et révocation.

### Runbook B — Rotation d'un secret ou d'une clé dans un KMS/Vault

```text
1. Identifier le secret, ses versions, ses consommateurs et la politique d'accès.
2. Créer une nouvelle version ou une nouvelle clé nommée (ne pas écraser sans période de recouvrement).
3. Mettre à jour les consommateurs ou recharger leurs identités ; tester en lecture et en écriture.
4. Pour un chiffrement enveloppe : re-envelopper les DEK avec transit/rewrap, puis vérifier un déchiffrement témoin.
5. Révoquer ou désactiver l'ancienne version après la fenêtre de recouvrement ; alerter sur toute utilisation résiduelle.
6. Mettre à jour l'inventaire (date, version, propriétaire) et journaliser l'opération.
```

Commandes utiles (adaptions selon votre moteur, Vault ou OpenBao) :

```bash
# Inspection des versions et métadonnées d'une clé Transit
vault read transit/keys/envelope

# Ré-enveloppement d'une DEK existante avec la KEK courante
vault write -field=ciphertext transit/rewrap/envelope ciphertext="$OLD_WRAPPED"

# Révocation d'un lease dynamique (identifiant fourni par la lecture du rôle)
vault lease revoke "$LEASE_ID"

# Vérification de la configuration d'audit
vault audit list
```

**Erreur classique** : faire tourner la clé mais oublier les sauvegardes, les caches, les files d'attente ou les jobs planifiés qui détiennent encore l'ancienne valeur. La rotation doit être testée de bout en bout sur un environnement de recette, avec un plan de retour arrière pour la période de transition (pas pour ressusciter une clé compromise).

### Révocation en urgence

En cas de fuite avérée ou fortement suspectée :

1. **Confirmer le périmètre** : quel secret, quelle version, quelles permissions, quelle date d'émission, quels journaux d'utilisation.
2. **Révoquer d'abord, préserver les preuves ensuite** : désactiver le secret dans le coffre, révoquer les sessions/refresh tokens, retirer la clé de confiance, publier une CRL, invalider les identités compromises. Si une investigation forensique est nécessaire, copiez les journaux et snapshots avant qu'ils ne soient écrasés.
3. **Faire tourner ce qui a été exposé**, y compris les secrets dérivés (un jeton d'accès volé peut avoir permis de créer d'autres secrets).
4. **Chercher l'usage malveillant** : appels inhabituels, nouvelles clés, nouveaux clients OIDC, modifications de politiques, accès aux sauvegardes.
5. **Durcir et vérifier** : la nouvelle valeur fonctionne, l'ancienne est refusée, la révocation est effective sur tous les consommateurs, l'incident est documenté.

> **En production / hedge fund** : pour les clés racine, les clés HSM et les accès administrateur de coffre, appliquez le principe des deux personnes, des fenêtres d'accès courtes, des approbations hors bande et une journalisation infalsifiable. Testez la révocation d'urgence au moins une fois par an ; une procédure non testée sera découverte trop tard.

## 7.3 Audit, journalisation et détection

### Ce qu'il faut journaliser

- **Émission et cycle de vie** : création, activation, rotation, révocation, désactivation, expiration imminente, modification de politique ou de rôle.
- **Authentification et autorisation** : succès/échec, facteur MFA utilisé, `sub`/`client_id`, source réseau, resource et action, décision d'autorisation, motif de refus.
- **Opérations sensibles** : déchiffrement, signature, lecture de secrets, modification de clés, changement de politique, scellement/déscellement, utilisation de break-glass, création de jetons admin.
- **Système** : redémarrages, sauvegardes, échecs de réplication, dérive d'horloge, health checks, saturation.

**Ne journalisez jamais** : mots de passe en clair, clés privées, tokens complets, codes d'autorisation, numéros de carte ou données clients sensibles. Un identifiant de jeton tronqué ou un `jti` peut suffire pour la corrélation.

### Propriétés d'un journal exploitable

- **Horodatage fiable** via NTP et fuseau UTC.
- **Attribution** : utilisateur, service, IP, identifiant de requête, version du secret.
- **Centralisation** en écriture quasi temps réel vers un stockage que l'attaquant ne peut pas modifier avec les mêmes droits ; idéalement WORM/immutable et chiffré.
- **Rétention** alignée sur les obligations légales et la politique interne : souvent plusieurs mois en ligne pour la détection, plusieurs années en archive pour les enquêtes ; vérifiez DORA, NIS2, les règles locales et les exigences de conservation.
- **Contrôle d'accès** : les administrateurs de la plateforme ne doivent pas pouvoir supprimer leurs propres traces sans laisser de trace ni nécessiter une approbation.
- **Qualité** : pas de secrets, pas de doublons massifs, format stable, corrélation par identifiant de requête.

### Détections recommandées

- Pic de refus d'accès (403) sur des secrets ou des rôles, ou échecs de validation JWT par audience/émetteur.
- Utilisation d'un secret depuis une source réseau ou un compte de service inattendu.
- Création de nouveaux tokens admin, de nouvelles clés de signature, de nouveaux clients OIDC ou de nouvelles entrées SPIRE.
- Accès à des sauvegardes de coffre, lecture d'un grand nombre de secrets, volume de déchiffrement anormal.
- Break-glass hors fenêtre annoncée, absence d'approbation secondaire, révocation oubliée après incident.
- Certificats expirant sous 30 jours sans rotation planifiée, erreurs TLS en hausse, rotation en échec répétée.
- Enrichissez les alertes avec le propriétaire de l'actif et un lien vers le runbook ; une alerte sans actionnable ni propriétaire est du bruit.

### Exemple d'événement d'audit Vault/OpenBao

```json
{
  "type": "response",
  "timestamp": "2026-12-28T09:15:02Z",
  "auth": {"client_token": "hmac:...", "accessor": "hmac:...", "display_name": "app-payments", "policies": ["payments-enc"]},
  "request": {"method": "POST", "path": "transit/encrypt/envelope", "remote_address": "10.20.0.15"},
  "response": {"status": 403, "error": "permission denied"}
}
```

Lecture pas à pas : le jeton est remplacé par un HMAC, pas exposé ; le chemin, la méthode, l'adresse et le statut permettent de détecter une tentative d'accès hors politique. Un 403 isolé est peut-être une erreur de configuration ; une série depuis une source inconnue est un signal d'alerte.

## 7.4 Réponse à incident identité et secrets

### Phases opérationnelles

1. **Préparation** : inventaire, runbooks, contacts, canaux de crise hors bande, accès de secours testés, sauvegardes restaurables, définitions de sévérité et obligations de notification.
2. **Détection et qualification** : que s'est-il passé, quel actif, quelle preuve, est-ce confirmé ou suspecté, quelles données/opérations sont à risque, faut-il notifier ? Déclenchez la cellule de crise selon les seuils et les obligations réglementaires (par exemple DORA) sans improviser les délais : ils doivent être dans le runbook et validés avec la conformité.
3. **Confinement** : révoquer les identités compromises, isoler les systèmes, bloquer les sources, désactiver les clients OIDC/entrées SPIRE, retirer les clés de confiance, couper les accès de secours si nécessaire. Préservez les preuves (logs, snapshots, images) avant les opérations destructrices.
4. **Éradication** : corriger la cause (secret codé en dur, politique trop large, image vulnérable, poste compromis), faire tourner tous les secrets exposés ou dérivés, patcher, nettoyer les persistances (clés ajoutées, comptes créés, webhooks, tokens).
5. **Rétablissement** : restaurer les services avec des identités neuves, vérifier l'intégrité, surveiller une période renforcée, confirmer que les anciennes valeurs sont refusées.
6. **Leçons** : chronologie, décisions, preuves, coûts, actions correctives avec responsable et échéance ; mise à jour des runbooks, des détections et des tests. Un post-mortem sans action suivie n'améliore rien.

### Triage rapide : les cinq questions

1. **Quel secret/identité ?** Type, version, propriétaire, date de création et d'expiration.
2. **Quel pouvoir ?** Scopes, rôles, politiques, données accessibles, capacité à créer d'autres secrets ou à élever ses privilèges.
3. **Où a-t-il fuité et pendant combien de temps ?** Dépôt public, logs, poste, image, ticket, email, tiers.
4. **Quel usage depuis l'émission ?** Journaux du coffre, de l'IdP, de l'API, du cloud, du SIEM ; recherchez aussi les créations de ressources.
5. **Quelles dépendances et quels délais ?** Qui doit être prévenu, quelles obligations réglementaires, quel plan de bascule, quel risque de coupure.

### Mini-cas

- **Clé privée de certificat serveur exposée** : révoquer le certificat, publier la CRL, émettre un nouveau couple, redéployer, vérifier que les clients ne font pas de pinning de l'ancienne clé, rechercher des connexions avec l'ancien certificat.
- **Access token volé** : réduire la durée de vie ne suffit pas pour le jeton déjà émis ; révoquer la session/refresh token, ajouter le `jti` à une liste de révocation si l'architecture le permet, faire tourner le secret d'origine s'il a été obtenu par ce biais, analyser les appels API.
- **Root token Vault exposé** : considérer tout le coffre comme compromis ; révoquer le root token, examiner l'audit, faire tourner les clés critiques et les secrets qui auraient pu être lus, vérifier les politiques et les devices d'audit, restaurer depuis une sauvegarde saine si la malveillance est avérée. Le root token ne doit pas exister en usage courant.
- **Dépôt Git public contenant des secrets** : révoquer immédiatement tous les secrets concernés (même supprimés de l'historique), identifier les usages, nettoyer l'historique si nécessaire, ajouter un scan pré-commit/CI, sensibiliser.
- **Compromission de l'IdP** : révoquer les sessions, faire tourner les clés de signature, examiner les clients et mapper ajoutés, réinitialiser les admins, activer des contrôles renforcés, vérifier les fédérations et webhooks.

> **Erreur de débutant** : supprimer les journaux ou redémarrer les services avant d'avoir copié les preuves, ou faire tourner les clés sans chercher les persistances créées par l'attaquant. Le confinement doit précéder la remédiation, mais la préservation des preuves doit précéder l'écrasement.

## 7.5 Break-glass, double contrôle et continuité

- **Accès d'urgence** : comptes nominatifs, activation sur approbation (idéalement deux personnes), durée courte, journalisation renforcée, revue systématique après usage. Les mots de passe et clés de secours sont conservés dans un coffre hors bande ou un HSM, avec procédure de scellement et de descellement.
- **Cérémonies de clés** : scriptées, avec rôles définis, témoins, enregistrement des numéros de série et des empreintes, quorum pour la restauration. Pour les clés HSM, testez la restauration sur un HSM de secours ou un environnement isolé ; ne stockez pas les parts de quorum au même endroit.
- **Root token / comptes de secours** : ne pas conserver de root token actif. Utilisez des tokens admin à durée courte, des politiques minimales et un mécanisme de récupération documenté (par exemple parts de descellement). Vérifiez que la perte de deux administrateurs ne bloque pas la production.
- **Sauvegardes** : chiffrées, isolées, immuables, testées par restauration. Pour Vault, sauvegardez le stockage et les clés de descellement/recovery keys séparément ; sauvegarder un seul fichier ne suffit pas à restaurer un cluster.
- **Continuité** : identifiez les dépendances critiques (IdP, Vault, CA interne, DNS, SIEM, NTP). Définissez RTO/RPO, modes dégradés et procédures de bascule. Un mode dégradé sans MFA doit être exceptionnel, limité dans le temps et compensé par une surveillance humaine.

## 7.6 Tabletop : exercices sans impact production

Les exercices suivants se font sur table, avec les équipes sécurité, plateforme, trading/back-office et conformité. Désignez un animateur, un garde-temps et un scribe ; notez les décisions et les écarts.

### Scénario 1 — Fuite d'une clé API de paiement dans un dépôt public

**Contexte** : à 09:10, un scanner externe alerte qu'un fichier `.env` a été poussé sur un dépôt public il y a 40 minutes. Il contient une clé API de l'API de paiement, un jeton OIDC de service et l'URL interne du coffre.

**Questions** : quelles hypothèses de compromission posez-vous ? Quelles preuves demandez-vous en premier ? Quelles actions dans les 15 premières minutes ? Comment vérifier si la clé a été utilisée ? Qui prévenir (interne, tiers, régulateur) et sur quelle base ? Quel est le risque de coupure si vous révoquez immédiatement la clé ? Quelles mesures empêchent la récidive ?

**Points attendus** : révocation/rotation immédiate des deux secrets, recherche d'usage dans les logs API et du fournisseur, vérification des créations de bénéficiaires ou d'ordres, préservation des preuves, communication via canal hors bande, évaluation des obligations de notification, scan de secrets en CI, politique de propriété des dépôts. Erreur fréquente à discuter : se contenter de supprimer le commit.

### Scénario 2 — Certificat serveur expiré pendant une séance de marché

**Contexte** : le certificat d'un portail de reporting réglementaire expire à 08:30 ; le renouvellement automatique a échoué la veille à cause d'un quota ACME, mais personne n'a lu l'alerte.

**Questions** : quel est l'impact immédiat ? Quelle est la procédure de secours pour émettre un certificat en urgence (CA interne, certificat de secours, bascule vers une autre région) ? Comment vérifier la chaîne et la révocation ? Comment communiquer aux utilisateurs et au régulateur si le reporting est retardé ? Comment rendre les alertes exploitables et tester le renouvellement ? Quelles métriques auraient détecté le problème 24 h avant ?

**Points attendus** : bascule vers un certificat de secours pré-provisionné ou une CA de secours, validation TLS complète, surveillance des échéances à J-30/J-7/J-1, test synthétique de renouvellement, alerte avec propriétaire et runbook, post-mortem sans blâme individuel, correction du quota et de la capacité de secours. À discuter : l'urgence ne justifie pas de désactiver la vérification TLS ni de déployer une clé privée dans un canal non sécurisé.

### Scénario 3 — Compromission suspectée du coffre de secrets

**Contexte** : à 02:20, une alerte SIEM montre un volume anormal de lectures de secrets par le compte de service `ci-runner`, et une création de token admin. Le compte de service utilise normalement un jeton courte durée depuis un pod ; le pod a été recréé avec une image non signée.

**Questions** : comment qualifier la compromission ? Quelles preuves collecter avant rotation ? Quels secrets considérer comme exposés ? Comment contenir sans casser la CI ni les déploiements en cours ? Faut-il révoquer le root token et les clés du coffre ? Comment restaurer la confiance ? Quelles notifications et quels délais ?

**Points attendus** : isoler le pod et le compte de service, préserver logs/audit/snapshots, révoquer les tokens et leases émis, examiner toutes les lectures et écritures de politiques, faire tourner les secrets lus, vérifier les devices d'audit et les sauvegardes, renforcer l'admission Kubernetes (images signées, politiques réseau), révoquer les accès de secours si nécessaire. Discuter du risque de rotation en aveugle : on peut casser la production sans avoir compris la persistance.

**Débrief commun** : pour chaque scénario, listez ce qui a bien fonctionné, les informations manquantes, les décisions prises trop tard, les runbooks à mettre à jour et les actions avec propriétaire et date. Un tabletop réussi produit au moins une amélioration concrète et testée.

## 7.7 Maturité, contrôle et preuve

Un programme identités/secrets mature se mesure moins au nombre d'outils qu'à la capacité à répondre à ces questions :

- **Sait-on où sont tous les secrets et qui les possède ?** Si non, prioriser la découverte et l'inventaire.
- **Peut-on révoquer ou faire tourner un secret en moins d'une heure, sans coupure, un dimanche ?** Si non, automatiser et tester.
- **Peut-on prouver qui a accédé à quoi et quand ?** Si non, améliorer l'audit, l'horodatage et la centralisation.
- **A-t-on testé la restauration et la crise récemment ?** Si non, planifier un exercice et corriger les écarts.
- **Les exceptions ont-elles une date d'expiration et un propriétaire ?** Si non, les secrets statiques et les accès permanents prolifèrent.
- **Sait-on détecter une utilisation anormale en moins de 24 h ?** Si non, définir des cas d'usage, des seuils et une astreinte.

> **À savoir expliquer** : la différence entre rotation et révocation, entre journalisation et détection, entre conformité documentaire et capacité réelle de réponse. Un auditeur ou un régulateur ne demande pas seulement une politique signée : il veut voir la preuve d'application, les journaux, les tests de restauration, les exercices et les actions correctives suivies.

## 7.8 Quiz

1. **Pourquoi la révocation d'un refresh token ne suffit-elle pas à invalider immédiatement un access token JWT déjà émis ?**
   - A. Parce qu'un access token JWT est autoporteur et vérifié hors ligne jusqu'à son expiration, sauf mécanisme de révocation/introspection.
   - B. Parce que les JWT ne sont jamais signés.
   - C. Parce que le refresh token est plus récent.
   - D. Parce que Keycloak ne gère pas la révocation.

2. **Quelle est la bonne séquence pour une fuite confirmée de secret ?**
   - A. Supprimer les logs, faire tourner le secret, communiquer.
   - B. Attendre la fin du trimestre pour changer le secret.
   - C. Confirmer le périmètre, préserver les preuves utiles, révoquer/faire tourner, chercher les usages malveillants et persistances, vérifier puis documenter.
   - D. Révoquer le secret uniquement, car la fuite est déjà publique.

3. **Pourquoi une rotation KEK nécessite-t-elle souvent un `rewrap` des DEK ?**
   - A. Parce que les données chiffrées ne peuvent plus être lues.
   - B. Parce que `rewrap` change les données en clair.
   - C. Parce que la nouvelle KEK doit être stockée dans Git.
   - D. Parce que les DEK sont enveloppées avec la KEK : changer la KEK sans ré-envelopper laisse les enveloppes liées à l'ancienne KEK.

4. **Quel contrôle est le plus pertinent pour un accès break-glass ?**
   - A. Un compte administrateur partagé avec mot de passe dans un wiki.
   - B. Une activation temporaire, approuvée par deux personnes, nominative, journalisée et revue après usage.
   - C. Un root token permanent stocké dans un fichier `.env`.
   - D. Un token sans expiration mais avec un nom explicite.

5. **Un journal d'audit local est modifiable par l'administrateur de la plateforme. Quel est le problème principal ?**
   - A. Il consomme trop de disque.
   - B. Il n'est pas lisible par les applications.
   - C. En cas de compromission du compte admin, l'attaquant peut effacer ou altérer ses traces, ce qui détruit la valeur d'enquête et de preuve.
   - D. Il ne contient pas les secrets en clair.

<details><summary>Réponses</summary>

1. **A.** Le JWT d'accès est validé localement par l'API jusqu'à son `exp`. Pour une invalidation immédiate, il faut une liste de révocation, une introspection, des durées très courtes ou une liaison au client ; la révocation du refresh token empêche seulement d'obtenir de nouveaux jetons.
2. **C.** On qualifie et on préserve les preuves avant qu'elles ne disparaissent, puis on révoque/rotat, on chasse les usages malveillants et persistances, et on rétablit avec des identités neuves. Supprimer les logs ou attendre aggrave l'incident.
3. **D.** Une enveloppe chiffrée contient une DEK protégée par la KEK. Si la KEK change, il faut ré-envelopper les DEK avec la nouvelle KEK (`rewrap`), sinon les anciennes enveloppes restent dépendantes de l'ancienne KEK. Les données en clair ne sont pas modifiées par le rewrap.
4. **B.** Le break-glass doit être exceptionnel, nominatif, temporaire, à double contrôle, tracé et révocable/revu. Un compte partagé permanent ou un root token stocké en clair contredit le principe.
5. **C.** Une journalisation sans intégrité ni séparation des rôles peut être altérée ou effacée par l'attaquant, en particulier s'il obtient les droits d'administration. La centralisation immuable et l'horodatage fiable sont des exigences de preuve, pas un luxe.

</details>

# Module 8 — Architecture de plateforme et projet final

## 8.0 Comprendre les concepts

> **Prérequis et vocabulaire**
> - **Sujets à maîtriser** : l'ensemble des modules 1 à 7. Ce module ne remplace pas les briques : il les assemble en une plateforme cohérente et démontre les décisions par un projet exécutable.
> - **Objectif** : concevoir une plateforme d'identités et de secrets pour une salle de marché, expliciter les frontières de confiance, les flux et les compromis, puis livrer un projet final regroupant PKI, coffre, identités de charges, KMS et OIDC avec des tests négatifs.

| Terme | Définition précise | Piège ou confusion fréquente |
|---|---|---|
| Architecture de référence | Schéma et règles réutilisables qui décrivent les composants, leurs responsabilités, leurs flux et leurs contrôles. | Un schéma décoratif sans propriétaires, sans flux de données ni modes de défaillance ne guide pas les équipes. |
| Frontière de confiance | Séparation entre zones où les hypothèses de sécurité changent (Internet, DMZ, réseau de trading, zone d'administration, HSM). | Croire qu'un firewall suffit : une identité compromise à l'intérieur traverse les frontières logiques. |
| Modèle de menaces | Analyse structurée des actifs, menaces, vulnérabilités et contrôles (STRIDE, arbres d'attaque, abus de privilèges). | Lister des technologies sans relier chaque contrôle à une menace concrète et à un test. |
| Zéro confiance | Chaque requête est authentifiée et autorisée selon des politiques dynamiques, sans privilège implicite lié au réseau. | « Zéro confiance » mal compris = tout complexifier ; en pratique, commencer par l'inventaire, le moindre privilège et les identités fortes. |
| Défense en profondeur | Plusieurs contrôles indépendants (mTLS, jeton utilisateur, politique, chiffrement, audit) pour qu'une défaillance unique ne donne pas tout accès. | Empiler des contrôles redondants qui dépendent du même composant ou du même secret. |
| Identité de charge de travail | Identité cryptographique d'un service (SVID, certificat avec URI SAN, token projeté), distincte de l'identité de l'utilisateur. | Utiliser un compte humain partagé ou un certificat serveur unique pour tous les services. |
| Identité humaine | Identité fédérée (SSO, MFA) liée à une personne, avec rôles et cycle de vie RH. | Réutiliser un jeton humain dans un job automatisé ou un token de service pour se connecter comme un humain. |
| Plan de données / plan de contrôle | Le plan de données sert les requêtes métier (API de positions) ; le plan de contrôle gère les identités et secrets (IdP, SPIRE, coffre, CA). | Un incident sur le plan de contrôle peut bloquer tout le plan de données ; il faut prévoir des modes dégradés et des caches bornés. |
| Politique comme code | Politiques d'accès, rôles, configurations et tests versionnés, revus et déployés par pipeline. | Modifier une politique en urgence dans l'interface sans revue ni traçabilité, puis ne pas savoir ce qui tourne. |
| Compromis (trade-off) | Choix explicite entre sécurité, disponibilité, latence, coût et simplicité, consigné dans un ADR. | Chercher une solution « parfaite » qui n'est jamais déployée ; ou choisir la facilité sans documenter le risque résiduel. |
| ADR | Architecture Decision Record : contexte, options, décision, conséquences, statut. | Décider dans un fil de discussion ou une réunion sans trace, puis redécouvrir le « pourquoi » six mois plus tard. |
| SLO / error budget | Objectif de niveau de service et budget d'erreur associé pour une fonction de sécurité critique. | Promettre 100 % de disponibilité pour l'IdP ou le coffre sans architecture de secours et sans coût. |
| Mode dégradé | Fonctionnement temporaire restreint quand un composant est indisponible, avec contrôles compensatoires. | Désactiver silencieusement l'authentification ou la vérification TLS « le temps que ça revienne ». |
| Réversibilité / sortie | Capacité à changer de fournisseur, d'autorité ou d'algorithme sans réécrire les applications. | Verrouillage propriétaire, formats de jetons non standard, clés non exportables sans plan de secours. |

**Analogie.** Une plateforme d'identités ressemble à un aéroport international : plusieurs portiques (services), des passeports et badges (certificats, jetons), un contrôle d'accès central (IdP/SPIRE), un coffre de clés (HSM/Vault), des zones séparées (frontières de confiance) et une tour de contrôle (audit/supervision). Ajouter un portique sans badge cohérent crée une faille ; multiplier les badges sans registre crée de la confusion. L'architecture consiste à décider quels badges sont acceptés à quelle porte, qui les émet, combien de temps ils valent, et comment on réagit quand un badge est perdu.

**Criticité hedge fund.** Les systèmes de trading et de reporting sont critiques en disponibilité et en intégrité. Une plateforme d'identités mal conçue peut soit bloquer la salle au pire moment (dépendance unique, rotation cassée, IdP indisponible), soit ouvrir un chemin latéral vers les positions et les ordres (certificat trop large, jeton sans audience, secret partagé). L'architecture doit démontrer qu'on peut répondre à trois questions en quelques minutes : qui appelle quoi, avec quelle preuve d'identité, et comment on coupe l'accès sans arrêter l'activité légitime.

## 8.1 Principes d'architecture

1. **Séparer les identités par usage** : humains (SSO OIDC + MFA), charges de travail (SVID/certificats courts/ServiceAccount projeté), machines (TPM/attestation), administrateurs (accès privilégié, double contrôle). Ne jamais partager un secret entre plusieurs usages.
2. **Préférer les identités éphémères et vérifiables** : certificats courts, tokens dynamiques, SVID renouvelés ; une durée de vie longue doit être justifiée et compensée par la révocation et la surveillance.
3. **Authentifier avant d'autoriser, autoriser au plus près de la ressource** : le gateway authentifie l'utilisateur et relaie une preuve ; l'API vérifie elle-même le jeton et l'identité de la charge (défense en profondeur). Ne jamais faire confiance à un en-tête `X-User` non signé.
4. **Établir des frontières explicites** : réseau, cluster, namespace, environnement, HSM. Chaque franchissement exige une identité, un chiffrement en transit et une politique.
5. **Minimiser les privilèges et les données** : scopes étroits, audiences par API, politiques par chemin, secrets à lecture limitée, pas de root token en usage courant.
6. **Rendre les décisions observables** : journaliser les émissions, refus, rotations et accès sensibles ; alerter sur les anomalies ; conserver les preuves.
7. **Concevoir pour la rotation et la panne** : toute clé, tout certificat, tout jeton expire ; l'architecture prévoit le renouvellement, la révocation, le mode dégradé et la restauration.
8. **Documenter les compromis** : un ADR court par décision structurante, avec options, conséquences et date de revue.

## 8.2 Architecture de référence pour une plateforme de marché

```text
                         [Utilisateur trading / reporting]
                                      │  HTTPS + OIDC (PKCE, MFA)
                                      ▼
                         ┌──────────────────────────┐
                         │  IdP / SSO (Keycloak)    │
                         │  émet ID/access tokens   │
                         └────────────┬─────────────┘
                                      │ JWKS / OIDC
                                      ▼
 [Poste admin] ──SSH/mTLS──▶ ┌──────────────────┐   mTLS + Bearer   ┌──────────────────┐
                             │  Gateway / BFF   │──────────────────▶│  API Positions   │
                             │  (SPIFFE SVID)   │                   │  (SPIFFE SVID)   │
                             └────────┬─────────┘                   └────────┬─────────┘
                                      │                                      │
                 ┌────────────────────┼───────────────────────┐              │
                 ▼                    ▼                       ▼              ▼
        ┌──────────────┐     ┌────────────────┐      ┌────────────────┐  ┌──────────────┐
        │ SPIRE Server │     │ Vault/OpenBao  │      │ KMS/HSM        │  │ Plateforme   │
        │ + agents     │     │ KV, PKI, Transit│     │ clés racine    │  │ observabilité│
        └──────────────┘     └────────────────┘      └────────────────┘  └──────────────┘
                 │                    │                       │                 │
                 └────────────────────┴───────────────────────┴─────────────────┘
                                      │ journaux, métriques, traces
                                      ▼
                         ┌──────────────────────────┐
                         │ SIEM / audit immuable    │
                         │ alertes & forensics      │
                         └──────────────────────────┘
```

**Rôles et responsabilités** :

- **IdP** : authentifie les humains, gère MFA, sessions, fédération, rôles applicatifs et cycle de vie (départ, suspension).
- **SPIRE** (ou identité de charge équivalente) : délivre des SVID X.509/JWT courts aux charges selon leurs attributs d'exécution ; le serveur est la racine d'identité de charge, l'agent est local au nœud.
- **Vault/OpenBao** : stocke et délivre des secrets dynamiques, émet des certificats internes, fournit Transit pour le chiffrement applicatif et l'audit des accès.
- **KMS/HSM** : protège les clés racine (CA, clés de scellement du coffre, clés maîtresses) hors du logiciel applicatif ; quorum et sauvegardes.
- **Gateway/BFF** : termine OIDC pour les humains, garde les jetons côté serveur, appelle les API avec sa propre identité de charge ; ne fait pas confiance aveuglément aux en-têtes entrants.
- **API** : vérifie l'identité de la charge (mTLS/SVID ou jeton de service), le jeton utilisateur (signature, `iss`, `aud`, `exp`, rôles/scopes), applique les règles métier et journalise les décisions.
- **Observabilité/SIEM** : collecte les journaux d'audit, métriques, traces ; détecte les anomalies ; conserve les preuves.

### Flux principaux

1. **Humain → gateway → API** : l'utilisateur s'authentifie via OIDC/PKCE avec MFA ; la gateway valide l'ID token, crée une session, obtient un access token pour l'API cible (ou utilise le token utilisateur si l'API l'accepte) ; l'appel gateway→API est en mTLS avec le SVID du gateway ; l'API valide les deux preuves et applique les autorisations.
2. **Service → service** : le service appelant obtient un SVID SPIRE ou un secret dynamique à courte durée ; l'API vérifie l'identité de la charge et la politique (chemin, méthode, audience).
3. **Chiffrement au repos** : les données sensibles sont chiffrées avec une DEK AES-256-GCM ; la DEK est enveloppée par une KEK dans Transit/KMS ; seuls les services autorisés peuvent déchiffrer, et chaque déchiffrement est audité. La séparation des politiques empêche le service de lecture d'écrire ou d'administrer la clé.
4. **Administration** : accès humain privilégié via bastion, MFA, double contrôle pour les opérations critiques, sessions enregistrées ; aucun root token permanent.
5. **Incident** : révocation d'identité/SVID/certificat/jeton, rotation des secrets exposés, analyse des journaux, communication et retour d'expérience.

## 8.3 Frontières de confiance et modèle de menaces

### Zones

- **Internet / partenaires** : non fiable ; terminaison TLS, WAF, limitation de débit, aucun accès direct aux coffres.
- **DMZ applicative** : gateways et APIs exposées ; identités courtes, politiques strictes, journaux complets.
- **Réseau de trading / back-office** : services critiques, latence maîtrisée ; mTLS obligatoire, segmentation, pas d'accès admin latéral.
- **Zone d'administration** : bastion, CI/CD, coffres, SPIRE server, IdP ; accès humain fort, double contrôle, traçabilité renforcée.
- **Zone cryptographique** : HSM/KMS, cérémonies de clés, sauvegardes ; accès physique/logique restreint, quorum.

### Menaces et contrôles (STRIDE appliqué)

| Menace | Exemple | Contrôles | Test de vérification |
|---|---|---|---|
| Usurpation | Un pod vole le SVID d'un autre et appelle l'API. | Attestation SPIRE par sélecteurs, SVID courts, audience/URI SAN vérifiés, politiques par identité. | Test avec un SVID d'un autre service : refus 403. |
| Altération | Un attaquant modifie un jeton ou une configuration de politique. | Signature JWT, liste blanche d'algorithmes, politiques versionnées et revues, intégrité de l'audit. | Jeton modifié rejeté ; politique modifiée hors pipeline détectée. |
| Répudiation | Un utilisateur conteste avoir lancé une opération. | Journaux d'audit horodatés, `sub` stable, corrélation requête, centralisation immuable. | Retrouver une action par `sub` et identifiant de requête. |
| Divulgation | Un secret fuit dans un dépôt ou un journal. | Coffre, scan de secrets, rédaction des journaux, chiffrement au repos, moindre privilège. | Secret factice dans Git détecté et révoqué. |
| Déni de service | L'IdP ou le coffre tombe pendant la séance. | Architecture redondante, caches bornés, mode dégradé, sauvegardes testées, limites de débit. | Test de panne contrôlée : le service reste disponible ou se dégrade proprement. |
| Élévation de privilèges | Un service de lecture tente de faire tourner la clé ou de lire les secrets d'admin. | Politiques séparées, tokens courts, refus par défaut, revue des rôles. | Test d'accès croisé : 403. |

### Questions à poser en revue d'architecture

- Quel est l'actif le plus critique et quel est son chemin d'accès minimal ?
- Qui peut émettre une identité de charge, et comment un attaquant pourrait-il en obtenir une ?
- Que se passe-t-il si l'IdP, le coffre, SPIRE ou le HSM est indisponible 30 minutes ? 4 heures ?
- Peut-on révoquer en moins de 5 minutes l'accès d'un service compromis, d'un utilisateur parti, d'un certificat fuité ?
- Où sont les secrets en clair pendant le transit et au repos ? Qui peut les lire ?
- Quels journaux permettent de reconstituer une action et pendant combien de temps ?
- Quelles sont les dépendances fournisseurs et comment sortir d'un fournisseur ?

## 8.4 Blueprint Kubernetes en production

Pour une plateforme Kubernetes, répartissez les responsabilités ainsi :

- **Identité humaine** : OIDC de l'IdP vers l'API server (authentification `kubectl`) et vers les applications via un BFF/oauth2-proxy. Les groupes OIDC sont mappés en RBAC, pas en `ClusterRoleBinding` sauvage.
- **Identité de charge** : SPIRE (ou équivalent cloud) avec des entrées basées sur les attributs du pod (service account, namespace, labels, image vérifiée). Les SVID sont montés via l'API Workload ou CSI ; les secrets applicatifs sont des secrets dynamiques Vault/OpenBao avec auth Kubernetes ou JWT fédéré.
- **PKI interne** : cert-manager avec une CA interne (Vault PKI, SPIFFE, ou autorité d'entreprise) pour les certificats TLS de services ; rotation automatique, durée courte, surveillance des échecs de renouvellement.
- **Chiffrement applicatif** : Transit/KMS via un sidecar ou une bibliothèque ; politiques par service, audit des déchiffrements. Évitez de stocker des DEK en clair dans les ConfigMaps.
- **Secrets Kubernetes** : ne sont pas un coffre fort par défaut (base64, etcd). Utilisez-les comme projection éphémère d'une source de vérité (Vault Agent, External Secrets avec une identité de charge forte) et chiffrez etcd au repos.
- **Admission et réseau** : images signées, politiques d'admission, NetworkPolicies par défaut en refus, mTLS service à service, pas d'accès direct au plan de contrôle.
- **Audit** : audit Kubernetes + audit du coffre + journaux SPIRE + journaux IdP corrélés dans le SIEM ; alerte sur créations de rôles, secrets lus en masse, échecs d'authentification, renouvellements anormaux.

> **En production / hedge fund** : séparez les clusters ou les namespaces par niveau de risque (trading, data, corporate), avec des identités et des politiques distinctes. Un cluster de développement compromis ne doit pas pouvoir obtenir une identité de production. Prévoyez un plan de sortie et testez la restauration du coffre, de SPIRE et de l'IdP avant d'en dépendre.

> **Erreur de débutant** : dessiner une architecture avec de nombreux composants (SPIRE, Vault, Keycloak, cert-manager, SIEM) sans définir qui émet quelle identité, pour combien de temps, vers quelle audience et avec quel mode de panne. Un schéma n'est pas une architecture de sécurité tant que chaque flux n'a pas d'identité, de politique, de preuve d'audit et de procédure de révocation associées. Commencez par un périmètre pilote, testez les refus et la rotation, puis élargissez.

## 8.5 TP 6 — Projet final : plateforme de données de marché

### Objectif et prérequis

**Objectif** : assembler dans un laboratoire une plateforme minimale mais réaliste : une API de positions exige à la fois une identité de charge mTLS (certificat avec URI SAN SPIFFE émis par une PKI interne) et un jeton utilisateur OIDC valide avec la bonne audience ; les positions sont chiffrées par enveloppe avec Transit ; les accès sont audités ; des tests négatifs prouvent les refus ; un dossier d'architecture et un runbook d'incident sont livrés.

**Choix de laboratoire** : pour rester exécutable sur un poste, le certificat de charge est émis par la PKI OpenBao avec un URI SAN `spiffe://hedgefund.lab/...`. En production, remplacez cette émission par SPIRE (module 4) ou une autorité équivalente : le contrôle côté API — vérifier l'URI SAN et la chaîne — reste le même. `curl` joue le rôle de la passerelle ; dans une vraie plateforme, le gateway obtient son certificat via SPIRE/agent et relaie l'identité utilisateur.

**Prérequis** : Docker, `curl`, `jq`, `openssl`, Python 3 (`venv`), `PyJWT[crypto]` ; ports 8080, 8081, 8210, 8443 libres. Durée : 90 à 120 minutes. Données et secrets factices uniquement.

### Étape 1 — Démarrer OpenBao et préparer PKI, Transit et audit

```bash
mkdir -p ~/tp6-plateforme && cd ~/tp6-plateforme
export OPENBAO_VERSION=2.2
docker run -d --name openbao-tp6 -p 127.0.0.1:8210:8200 \
  openbao/openbao:${OPENBAO_VERSION} server -dev \
  -dev-root-token-id=root -dev-listen-address=0.0.0.0:8200
sleep 3

bao6() {
  docker exec -i -e BAO_ADDR=http://127.0.0.1:8200 -e BAO_TOKEN=root \
    openbao-tp6 bao "$@"
}
bao6_as() {
  local tok="$1"; shift
  docker exec -i -e BAO_ADDR=http://127.0.0.1:8200 -e BAO_TOKEN="$tok" \
    openbao-tp6 bao "$@"
}

bao6 version
bao6 secrets enable pki
bao6 secrets tune -max-lease-ttl=72h pki
bao6 write -field=certificate pki/root/generate/internal \
  common_name='HedgeFund Lab Root CA' ttl=72h > pki-ca.pem

for role in gateway api other; do
  case "$role" in
    gateway) cn='market-gateway.hedgefund.lab'; uri='spiffe://hedgefund.lab/ns/trading/sa/market-gateway' ;;
    api)     cn='pricing-api.hedgefund.lab';    uri='spiffe://hedgefund.lab/ns/trading/sa/pricing-api' ;;
    other)   cn='other-service.hedgefund.lab';  uri='spiffe://hedgefund.lab/ns/trading/sa/other-service' ;;
  esac
  bao6 write "pki/roles/$role" \
    allowed_domains='hedgefund.lab' allow_subdomains=true allow_any_name=false \
    allowed_uri_sans="$uri" enforce_hostnames=false allow_ip_sans=true \
    server_flag=true client_flag=true ttl=1h max_ttl=24h
done

issue_cert() {
  local role="$1" cn="$2" uri="$3" out="$4"
  shift 4
  bao6 write -format=json "pki/issue/$role" \
    common_name="$cn" uri_sans="$uri" ttl=1h "$@" > "$out.json"
  jq -r .data.private_key "$out.json" > "$out.key"
  jq -r .data.certificate "$out.json" > "$out.crt"
  cat "$out.crt" pki-ca.pem > "$out.fullchain.crt"
  chmod 600 "$out.key"
}
issue_cert gateway market-gateway.hedgefund.lab \
  spiffe://hedgefund.lab/ns/trading/sa/market-gateway gateway \
  alt_names=market-gateway.hedgefund.lab
issue_cert api pricing-api.hedgefund.lab \
  spiffe://hedgefund.lab/ns/trading/sa/pricing-api api \
  alt_names=pricing-api.hedgefund.lab ip_sans=127.0.0.1
issue_cert other other-service.hedgefund.lab \
  spiffe://hedgefund.lab/ns/trading/sa/other-service other \
  alt_names=other-service.hedgefund.lab

bao6 secrets enable transit
bao6 write -f transit/keys/positions type=aes256-gcm96
bao6 audit enable file file_path=/tmp/openbao-audit.log
bao6 audit list
```

**Lecture pas à pas** : la PKI interne génère une racine auto-signée et trois rôles. Chaque rôle n'autorise qu'un URI SAN précis, ce qui applique le moindre privilège à l'émission : un service compromis ne peut pas demander le certificat d'un autre. Les certificats ont une durée d'une heure, avec un SAN DNS pour joindre le service et, pour l'API, le SAN IP `127.0.0.1` utilisé par `curl` ; la chaîne complète est concaténée pour le serveur TLS. `transit/keys/positions` crée une KEK AES-256-GCM. L'audit fichier local est activé pour le laboratoire ; en production, envoyez-le vers un stockage immuable. Vérifiez les empreintes, dates et SAN : `openssl x509 -in gateway.crt -noout -dates -ext subjectAltName` et `openssl x509 -in api.crt -noout -ext subjectAltName` (l'API doit présenter `IP Address:127.0.0.1` et son URI).

### Étape 2 — Chiffrer les positions avec enveloppe et jeton Transit restreint

```bash
cat > positions-decrypt.hcl <<'HCL'
path "transit/decrypt/positions" {
  capabilities = ["update"]
}
HCL
bao6 policy write positions-decrypt - < positions-decrypt.hcl
API_TRANSIT_TOKEN=$(bao6 token create -policy=positions-decrypt -ttl=1h -field=token)
printf '%s' "$API_TRANSIT_TOKEN" > api-transit.token
chmod 600 api-transit.token

openssl rand 32 > dek.bin
DEK_WRAPPED=$(bao6 write -field=ciphertext transit/encrypt/positions \
  plaintext="$(base64 -w0 dek.bin)")
DEK_WRAPPED="$DEK_WRAPPED" python3 - <<'PY'
import base64, json, os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

dek = open("dek.bin", "rb").read()
nonce = os.urandom(12)
payload = json.dumps({
    "positions": [
        {"instrument": "AAPL", "qty": 1200, "pnl": 42000.0},
        {"instrument": "EURUSD", "qty": -500000, "pnl": -1200.5},
    ]
}).encode()
ct = AESGCM(dek).encrypt(nonce, payload, b"positions-v1")
envelope = {
    "alg": "AES-256-GCM",
    "nonce": base64.b64encode(nonce).decode(),
    "ciphertext": base64.b64encode(ct).decode(),
    "aad": "positions-v1",
    "wrapped_dek": os.environ["DEK_WRAPPED"],
}
open("positions.enc.json", "w", encoding="utf-8").write(json.dumps(envelope))
PY
shred -u dek.bin
jq '{alg, aad, wrapped_dek_prefix:(.wrapped_dek[0:20])}' positions.enc.json

bao6_as "$API_TRANSIT_TOKEN" write -field=ciphertext transit/encrypt/positions \
  plaintext="AAAA" || true
```

Attendu : `api-transit.token` ne permet que `transit/decrypt/positions` ; la tentative d'encrypt avec ce jeton échoue en 403. La DEK en clair est détruite après enveloppement ; seules la DEK enveloppée et les données chiffrées restent sur disque. Le jeton Transit est un secret de service : il est stocké dans un fichier local pour le lab, à remplacer en production par une auth de charge (AppRole/Kubernetes/SPIFFE fédéré) et une injection mémoire.

### Étape 3 — Démarrer Keycloak et obtenir un jeton utilisateur OIDC

```bash
docker run --name keycloak-tp6 -d -p 8080:8080 \
  -e KC_BOOTSTRAP_ADMIN_USERNAME=admin \
  -e KC_BOOTSTRAP_ADMIN_PASSWORD='Admin-Lab-Password-1' \
  quay.io/keycloak/keycloak:26.4 start-dev

for i in $(seq 1 90); do
  [ "$(curl -s -o /dev/null -w '%{http_code}' \
    http://localhost:8080/realms/master/.well-known/openid-configuration || true)" = "200" ] && break
  sleep 1
done

kc6() { docker exec keycloak-tp6 /opt/keycloak/bin/kcadm.sh "$@"; }
kc6 config credentials --server http://localhost:8080 --realm master \
  --user admin --password 'Admin-Lab-Password-1'
kc6 create realms -s realm=capstone -s enabled=true
kc6 create clients -r capstone \
  -s clientId=positions-spa -s enabled=true -s publicClient=true \
  -s standardFlowEnabled=true -s directAccessGrantsEnabled=false \
  -s 'redirectUris=["http://localhost:8081/callback"]' \
  -s 'attributes={"pkce.code.challenge.method":"S256"}'
kc6 create clients -r capstone \
  -s clientId=positions-api -s enabled=true -s publicClient=false \
  -s standardFlowEnabled=false -s directAccessGrantsEnabled=false
kc6 create users -r capstone \
  -s username=bob -s enabled=true -s email=bob@example.org \
  -s firstName=Bob -s lastName=Lab -s emailVerified=true
kc6 set-password -r capstone --username bob --new-password 'Bob-Lab-Password-1'

SPA_UUID=$(kc6 get clients -r capstone -q clientId=positions-spa --fields id | jq -r '.[0].id')
kc6 create "clients/$SPA_UUID/protocol-mappers/models" -r capstone \
  -s name=aud-positions-api -s protocol=openid-connect \
  -s protocolMapper=oidc-audience-mapper \
  -s 'config={"included.client.audience":"positions-api","access.token.claim":"true","id.token.claim":"false"}'
```

Obtenez le jeton utilisateur par Authorization Code + PKCE (même mécanique qu'au TP 5) :

```bash
VERIFIER=$(openssl rand 64 | base64 -w0 | tr '+/' '-_' | tr -d '=')
CHALLENGE=$(printf '%s' "$VERIFIER" | openssl dgst -sha256 -binary | openssl base64 -A | tr '+/' '-_' | tr -d '=')
STATE=$(openssl rand -hex 16); NONCE=$(openssl rand -hex 16)
echo "http://localhost:8080/realms/capstone/protocol/openid-connect/auth?client_id=positions-spa&response_type=code&scope=openid%20profile%20email&redirect_uri=http%3A%2F%2Flocalhost%3A8081%2Fcallback&state=$STATE&nonce=$NONCE&code_challenge=$CHALLENGE&code_challenge_method=S256"
```

Ouvrez l'URL, connectez-vous avec `bob` / `Bob-Lab-Password-1`, copiez le `code` reçu sur `http://localhost:8081/callback` (le navigateur peut afficher une erreur de connexion, seule l'URL compte), puis :

```bash
CODE='<coller_le_code>'
curl -sS -X POST http://localhost:8080/realms/capstone/protocol/openid-connect/token \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  --data-urlencode grant_type=authorization_code \
  --data-urlencode code="$CODE" \
  --data-urlencode redirect_uri='http://localhost:8081/callback' \
  --data-urlencode client_id=positions-spa \
  --data-urlencode code_verifier="$VERIFIER" \
  -o tokens.json
jq -r .access_token tokens.json > user.jwt
jq '{token_type, expires_in, error, error_description}' tokens.json
```

### Étape 4 — Écrire et lancer l'API de positions

```bash
python3 -m venv .venv-tp6
. .venv-tp6/bin/activate
pip install --quiet 'PyJWT[crypto]>=2.10,<3'

cat > positions_api.py <<'PY'
#!/usr/bin/env python3
import base64, json, os, ssl, urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from cryptography import x509
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import jwt
from jwt import PyJWKClient

ISSUER = os.environ.get("ISSUER", "http://localhost:8080/realms/capstone")
AUDIENCE = os.environ.get("AUDIENCE", "positions-api")
BAO_ADDR = os.environ.get("BAO_ADDR", "http://127.0.0.1:8210")
TOKEN_FILE = os.environ.get("API_TRANSIT_TOKEN_FILE", "api-transit.token")
ALLOWED_WORKLOAD = "spiffe://hedgefund.lab/ns/trading/sa/market-gateway"
PORT = int(os.environ.get("PORT", "8443"))
jwks = PyJWKClient(ISSUER + "/protocol/openid-connect/certs")

def workload_uri(cert_der):
    cert = x509.load_der_x509_certificate(cert_der)
    try:
        san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    except x509.ExtensionNotFound:
        return None
    uris = san.get_values_for_type(x509.UniformResourceIdentifier)
    return uris[0] if uris else None

def transit_decrypt(ciphertext):
    token = open(TOKEN_FILE, encoding="utf-8").read().strip()
    req = urllib.request.Request(
        BAO_ADDR.rstrip("/") + "/v1/transit/decrypt/positions",
        data=json.dumps({"ciphertext": ciphertext}).encode(),
        headers={"X-Vault-Token": token, "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=5) as resp:
        return base64.b64decode(json.load(resp)["data"]["plaintext"])

class Handler(BaseHTTPRequestHandler):
    server_version = "positions-api/1.0"
    def log_message(self, fmt, *args):
        print("api:", fmt % args, flush=True)
    def send_json(self, status, body):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def do_GET(self):
        if self.path not in ("/v1/positions", "/healthz"):
            self.send_json(404, {"error": "not_found"}); return
        cert_der = self.connection.getpeercert(binary_form=True)
        uri = workload_uri(cert_der) if cert_der else None
        if uri != ALLOWED_WORKLOAD:
            print(f"refus workload uri={uri}", flush=True)
            self.send_json(403, {"error": "workload_identity_not_allowed"}); return
        if self.path == "/healthz":
            self.send_json(200, {"status": "ok"}); return
        auth = self.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            self.send_json(401, {"error": "missing_bearer"}); return
        token = auth[7:].strip()
        try:
            key = jwks.get_signing_key_from_jwt(token).key
            claims = jwt.decode(
                token, key, algorithms=["RS256"], audience=AUDIENCE,
                issuer=ISSUER, leeway=30,
                options={"require": ["iss", "aud", "exp", "iat", "sub"]},
            )
        except Exception as exc:
            print(f"refus jwt {type(exc).__name__}: {exc}", flush=True)
            self.send_json(401, {"error": "invalid_token"}); return
        envelope = json.load(open("positions.enc.json", encoding="utf-8"))
        try:
            dek = transit_decrypt(envelope["wrapped_dek"])
            plaintext = AESGCM(dek).decrypt(
                base64.b64decode(envelope["nonce"]),
                base64.b64decode(envelope["ciphertext"]),
                envelope["aad"].encode(),
            )
        except Exception as exc:
            print(f"refus decrypt {type(exc).__name__}: {exc}", flush=True)
            self.send_json(403, {"error": "decrypt_failed"}); return
        positions = json.loads(plaintext)
        user = claims.get("preferred_username", claims["sub"])
        print(f"audit user={user} workload={uri} positions={len(positions['positions'])}", flush=True)
        self.send_json(200, {"user": user, "workload": uri, "positions": positions["positions"]})

ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx.minimum_version = ssl.TLSVersion.TLSv1_3
ctx.load_cert_chain("api.fullchain.crt", "api.key")
ctx.load_verify_locations("pki-ca.pem")
ctx.verify_mode = ssl.CERT_REQUIRED
server = HTTPServer(("127.0.0.1", PORT), Handler)
server.socket = ctx.wrap_socket(server.socket, server_side=True)
print(f"positions-api écoute sur https://127.0.0.1:{PORT}", flush=True)
server.serve_forever()
PY

python3 positions_api.py > api.log 2>&1 &
echo $! > api.pid
sleep 1
cat api.log
```

**Lecture pas à pas** : le serveur TLS exige un certificat client signé par la CA interne (`CERT_REQUIRED`) et TLS 1.3. Le handler extrait l'URI SAN du certificat client et n'accepte que `market-gateway`. Il valide ensuite le Bearer JWT avec le JWKS Keycloak, l'émetteur, l'audience `positions-api` et les dates. Enfin, il demande à OpenBao de déchiffrer la DEK avec le jeton Transit restreint, puis déchiffre les positions en AES-GCM avec l'AAD. Les deux preuves sont indépendantes : un jeton valide sans bon certificat échoue, et un bon certificat sans jeton valide échoue.

### Étape 5 — Appel nominal et tests négatifs

```bash
CURL_TLS=(--cacert pki-ca.pem --cert gateway.crt --key gateway.key)
API=https://127.0.0.1:8443

curl -sS "${CURL_TLS[@]}" -H "Authorization: Bearer $(cat user.jwt)" \
  "$API/v1/positions" | jq .
```

Attendu : HTTP 200, `user: "bob"`, `workload: "spiffe://hedgefund.lab/ns/trading/sa/market-gateway"`, deux positions. Testez les refus :

```bash
# 1) Aucun certificat client : échec de handshake TLS
curl -sS --cacert pki-ca.pem -H "Authorization: Bearer $(cat user.jwt)" \
  "$API/v1/positions" || true

# 2) Bon certificat mais identité de charge non autorisée : 403
curl -sS --cacert pki-ca.pem --cert other.crt --key other.key \
  -H "Authorization: Bearer $(cat user.jwt)" "$API/v1/positions" \
  -w '\nHTTP %{http_code}\n'

# 3) Bonne identité de charge mais aucun Bearer : 401
curl -sS "${CURL_TLS[@]}" "$API/v1/positions" -w '\nHTTP %{http_code}\n'

# 4) Jeton modifié : 401
python3 - <<'PY'
t = open("user.jwt").read().strip().split(".")
t[1] = t[1][:-1] + ("A" if t[1][-1] != "A" else "B")
open("user.tampered.jwt", "w").write(".".join(t))
PY
curl -sS "${CURL_TLS[@]}" -H "Authorization: Bearer $(cat user.tampered.jwt)" \
  "$API/v1/positions" -w '\nHTTP %{http_code}\n'

# 5) Jeton valide mais mauvaise audience attendue : 401
PORT=8444 AUDIENCE=other-api python3 positions_api.py > api-wrong-aud.log 2>&1 &
WRONG_PID=$!
sleep 1
curl -sS --cacert pki-ca.pem --cert gateway.crt --key gateway.key \
  -H "Authorization: Bearer $(cat user.jwt)" https://127.0.0.1:8444/v1/positions \
  -w '\nHTTP %{http_code}\n'
kill "$WRONG_PID"
```

Attendus : (1) erreur TLS de curl (handshake ou certificat requis), pas de réponse JSON ; (2) `403 workload_identity_not_allowed` ; (3) `401 missing_bearer` ; (4) `401 invalid_token` ; (5) `401 invalid_token` avec un motif d'audience dans `api-wrong-aud.log`. Les refus sont visibles dans `api.log` (motifs) et, pour l'audit OpenBao, dans le journal du conteneur.

### Étape 6 — Rotation et audit

Simulez une rotation de la KEK Transit sans coupure :

```bash
bao6 write -f transit/keys/positions/rotate
curl -sS "${CURL_TLS[@]}" -H "Authorization: Bearer $(cat user.jwt)" \
  "$API/v1/positions" | jq '.positions | length'

OLD_WRAPPED=$(jq -r .wrapped_dek positions.enc.json)
NEW_WRAPPED=$(bao6 write -field=ciphertext transit/rewrap/positions \
  ciphertext="$OLD_WRAPPED")
jq --arg w "$NEW_WRAPPED" '.wrapped_dek = $w' positions.enc.json > positions.new.json
mv positions.new.json positions.enc.json
curl -sS "${CURL_TLS[@]}" -H "Authorization: Bearer $(cat user.jwt)" \
  "$API/v1/positions" | jq '{user, count:(.positions|length)}'
```

Attendu : après rotation, l'ancienne enveloppe est encore déchiffrable (OpenBao conserve les versions précédentes selon sa politique) ; après `rewrap`, la nouvelle enveloppe utilise la dernière version de KEK et l'API répond toujours. Vérifiez :

```bash
bao6 read transit/keys/positions | jq '{name:.data.name, latest:.data.latest_version}'
bao6 audit list
docker exec openbao-tp6 tail -n 5 /tmp/openbao-audit.log | jq -c '{type, path:.request.path, status:.response.status}' 2>/dev/null || true
```

Attendu : `latest_version` vaut 2 ; le journal d'audit montre les appels `transit/decrypt/positions` et les refus d'encrypt avec le jeton API. En production, ces journaux partent vers le SIEM et l'alerte porte sur les refus répétés et les rotations non planifiées.

### Étape 7 — Livrables d'architecture et runbook

Rédigez `architecture.md` (une à deux pages) avec les rubriques suivantes :

1. **Contexte et actifs** : positions, ordres, données clients, secrets ; niveaux de criticité.
2. **Schéma** : utilisateurs, IdP, gateway, API, SPIRE/PKI, coffre, Transit/KMS, SIEM ; flux numérotés.
3. **Frontières de confiance** : Internet, DMZ, trading, administration, HSM ; ce qui traverse et comment.
4. **Identités et secrets** : inventaire, émetteur, durée de vie, mécanisme de rotation, révocation, propriétaire.
5. **Décisions (ADR)** : au moins trois décisions (par exemple certificats courts + SPIRE plutôt que secrets statiques ; OIDC + mTLS pour l'accès humain ; enveloppe Transit avec politiques séparées), avec options et conséquences.
6. **Modèle de menaces** : cinq menaces concrètes et contrôles/test associés.
7. **Exploitation** : journaux, alertes, SLO, mode dégradé, sauvegardes/restauration.
8. **Risques résiduels et plan** : ce que le lab ne couvre pas (CRL/OCSP, HSM physique, fédération multi-cloud, DLP, etc.).

Rédigez `incident-runbook.md` avec au moins le scénario « certificat de charge gateway compromis » : détection, preuves, confinement (révocation/rotation, blocage), éradication, rétablissement, notifications, et test de validation. Inspirez-vous du module 7 ; incluez les commandes adaptées à votre maquette (`bao6 pki/revoke`, émission d'un nouveau certificat, redémarrage de l'API, vérification des refus).

### Critères de réussite

- [ ] OpenBao fournit une PKI avec trois rôles à URI SAN distincts et Transit avec la clé `positions`.
- [ ] Un jeton utilisateur OIDC `bob` avec `aud` contenant `positions-api` est obtenu par Authorization Code + PKCE.
- [ ] L'API exige mTLS (CA interne), vérifie l'URI SAN `market-gateway`, valide le JWT (signature, `iss`, `aud`, `exp`) et déchiffre l'enveloppe via Transit.
- [ ] L'appel nominal retourne 200 avec `user: bob`, le workload attendu et les positions.
- [ ] Les cinq tests négatifs échouent avec les codes/motifs attendus.
- [ ] Le jeton Transit de l'API ne peut pas chiffrer (403) et la DEK en clair n'existe plus sur disque.
- [ ] La rotation Transit + `rewrap` n'interrompt pas le service ; le journal d'audit est exploitable.
- [ ] `architecture.md` et `incident-runbook.md` sont livrés et cohérents avec l'implémentation.

### Nettoyage

```bash
kill "$(cat api.pid)" 2>/dev/null || true
deactivate || true
rm -rf .venv-tp6 tokens.json user.jwt user.tampered.jwt api-transit.token \
  positions.enc.json positions.new.json api.log api-wrong-aud.log api.pid \
  pki-ca.pem gateway.* api.* other.* positions-decrypt.hcl architecture.md incident-runbook.md
docker rm -f openbao-tp6 keycloak-tp6
```

> **À savoir expliquer** : pourquoi l'API exige à la fois mTLS et un jeton OIDC, pourquoi le certificat possède un URI SAN et pas seulement un CN, pourquoi la DEK enveloppée peut survivre à la perte de la DEK en clair, et pourquoi la rotation KEK ne nécessite pas de rechiffrer toutes les positions. mTLS prouve la charge appelleuse ; le jeton OIDC prouve l'utilisateur et son audience. L'URI SAN porte l'identité de charge de façon vérifiable. La DEK enveloppée est protégée par la KEK du coffre ; `rewrap` remplace uniquement l'enveloppe. La KEK change sans toucher aux données chiffrées par la DEK.

## 8.6 Revue d'architecture et passage en production

Avant de déployer une telle plateforme, organisez une revue avec sécurité, plateforme, exploitation et une partie prenante métier. Utilisez une grille simple :

| Axe | Questions clés | Preuve attendue |
|---|---|---|
| Identité | Qui émet quoi, pour qui, combien de temps ? | Inventaire des identités et propriétaires à jour. |
| Moindre privilège | Un service peut-il lire les secrets d'un autre ou administrer sa clé ? | Politiques et tests de refus croisés. |
| Disponibilité | Que se passe-t-il si l'IdP, le coffre ou SPIRE tombe ? | Scénario de panne testé, RTO/RPO validés. |
| Révocation | En combien de temps coupe-t-on un accès compromis ? | Exercice de révocation chronométré. |
| Audit | Peut-on reconstituer une action et la conserver ? | Requête SIEM, rétention, intégrité. |
| Changement | Comment déploie-t-on une politique ou une clé ? | Pipeline, revue, rollback, tests. |
| Tiers | Que se passe-t-il si un fournisseur change ses tarifs ou arrête un service ? | Plan de sortie, formats ouverts, export des clés/données. |
| Réglementation | Les obligations DORA/NIS2 et locales sont-elles couvertes ? | Registre des risques, procédures de notification, tests. |

**Passage en production par étapes** : commencer par un périmètre pilote (une API, un cas d'usage), instrumenter avant d'élargir, migrer les secrets statiques progressivement, garder une période de double fonctionnement, puis éliminer les anciens chemins. Ne mélangez pas migration et refonte fonctionnelle majeure : en cas d'incident, il faut pouvoir revenir en arrière.

## 8.7 Quiz

1. **Pourquoi une API doit-elle vérifier à la fois l'identité de la charge (mTLS/SVID) et le jeton utilisateur OIDC ?**
   - A. Parce que l'un prouve le service appelant et l'autre l'utilisateur et ses droits ; une défaillance d'un contrôle ne donne pas tout accès.
   - B. Pour ralentir les requêtes.
   - C. Parce que mTLS remplace la signature JWT.
   - D. Parce que les jetons OIDC ne sont pas signés.

2. **Quel est l'intérêt d'un URI SAN `spiffe://...` dans un certificat de charge de travail ?**
   - A. Chiffrer le certificat.
   - B. Remplacer la date d'expiration.
   - C. Porter une identité de charge vérifiable et stable, indépendante du nom DNS ou de l'IP.
   - D. Permettre à tous les services de partager le même certificat.

3. **Après rotation de la KEK Transit, pourquoi les données chiffrées restent-elles lisibles sans rechiffrement complet ?**
   - A. Parce que la KEK chiffre directement les positions.
   - B. Parce que le chiffrement AES-GCM est réversible sans clé.
   - C. Parce que la rotation supprime les anciennes clés immédiatement.
   - D. Parce que les positions sont chiffrées par la DEK et que seule l'enveloppe de la DEK est mise à jour par `rewrap`.

4. **Quel est le bon mode dégradé si l'IdP est indisponible pour une application de consultation en lecture seule ?**
   - A. Désactiver l'authentification pour tout le monde sans limite.
   - B. Utiliser une session locale courte déjà établie et limitée, avec contrôles compensatoires, journalisation renforcée et retour à la normale planifié.
   - C. Donner le root token du coffre aux utilisateurs.
   - D. Basculer toutes les écritures en accès anonyme.

5. **Quel élément est le plus utile pour prouver qu'un accès a été révoqué en moins de cinq minutes ?**
   - A. Un exercice chronométré avec journaux montrant la révocation, le refus effectif de l'ancien accès et la continuité du service légitime.
   - B. Une politique signée affirmant que la révocation est rapide.
   - C. Une capture d'écran de l'interface d'administration.
   - D. Un fichier README décrivant l'architecture.

<details><summary>Réponses</summary>

1. **A.** mTLS/SVID authentifie la charge de travail ; le jeton OIDC authentifie l'utilisateur et porte ses rôles/scopes. La combinaison est une défense en profondeur : un service compromis sans jeton utilisateur valide ou un jeton volé sans identité de charge autorisée ne suffit pas.
2. **C.** L'URI SAN SPIFFE identifie la charge de façon stable et vérifiable, indépendamment de l'adresse réseau. Il ne chiffre rien et ne remplace ni l'expiration ni la révocation ; chaque charge doit avoir sa propre identité.
3. **D.** Les positions sont chiffrées avec une DEK AES-GCM ; la KEK ne protège que l'enveloppe de la DEK. `rewrap` ré-enveloppe la DEK avec la nouvelle version de KEK, les données restent inchangées. Les anciennes versions de clés sont conservées le temps de la transition.
4. **B.** Un mode dégradé doit être explicite, limité dans le temps et compensé : sessions courtes, lecture seule, journalisation renforcée, approbation et retour à la normale. Désactiver l'authentification ou donner des privilèges admin n'est pas un mode dégradé acceptable.
5. **A.** La preuve est un test réel chronométré, avec journaux et vérification que l'ancien accès est refusé et que le service légitime continue. Une politique ou une capture d'écran ne démontre pas l'effectivité.

</details>

# À retenir — Identités, secrets & PKI

Cette fiche condense le fil rouge du cours pour réviser avant un entretien, une revue d'architecture, un audit ou un incident. Elle ne remplace pas les TP : seuls les certificats manipulés, les politiques testées et les refus observés installent les réflexes.

## Les notions expliquées simplement

### 1. Identité, authentification, autorisation et audit
Une identité est la représentation vérifiable d'un humain, d'un service ou d'une machine ; l'authentification prouve cette identité, l'autorisation décide de ce qu'elle peut faire, et l'audit trace qui a fait quoi. Pensez au badge d'entrée d'un immeuble : le badge prouve qui vous êtes, mais chaque porte a sa propre liste d'accès et un registre des passages. **Pourquoi ça compte en production/hedge fund :** confondre un jeton valide avec un droit sur une table de positions expose directement les données de trading.

### 2. Identité non humaine
Une identité non humaine (ou workload identity) est celle portée par un service, un pod ou une machine plutôt que par une personne. Un moteur de stratégie qui se connecte à la base de prix est comme un livreur avec sa propre clé, pas la clé universelle de l'immeuble. **Pourquoi ça compte en production/hedge fund :** ces identités ont souvent plus de droits et vivent plus longtemps que les comptes humains, donc comptes partagés, jetons permanents et clés en dur sont les premiers risques à réduire.

### 3. PKI, racine, intermédiaire, SAN et EKU
La PKI (Public Key Infrastructure, infrastructure à clés publiques) est le système qui émet et révoque des certificats ; une autorité de certification (CA) racine signe des CA intermédiaires qui délivrent les certificats feuilles. Le SAN (Subject Alternative Name) liste les noms DNS ou IP pour lesquels un certificat est valide, tandis que l'EKU (Extended Key Usage) précise son usage (serveur, client) et le KeyUsage ses opérations cryptographiques autorisées. C'est une chaîne de délégation : la racine reste hors ligne comme le sceau de l'entreprise, les intermédiaires signent au quotidien, et un certificat sans SAN est refusé par les navigateurs, curl, Go et Java. **Pourquoi ça compte en production/hedge fund :** une PKI courte et automatisée évite les dizaines de certificats auto-signés impossibles à révoquer.

### 4. mTLS
mTLS (mutual TLS, TLS mutuel) est une poignée de main TLS où le client et le serveur présentent chacun un certificat et vérifient la chaîne, le nom, l'usage, la date et la révocation de l'autre. C'est un contrôle d'accès à double badge : les deux parties prouvent qui elles sont avant d'échanger. **Pourquoi ça compte en production/hedge fund :** mTLS prouve seulement l'appelant, pas ce qu'il a le droit de lire ; l'autorisation métier doit rester une décision séparée, idéalement basée sur un URI SAN ou un SPIFFE ID.

### 5. Coffre, politique et bail
Un coffre de secrets comme Vault ou OpenBao chiffre et audite les secrets, et n'est censé être administré qu'avec des jetons nominatifs et des politiques par chemin. Le root token ne sert qu'à l'initialisation, puis on lui préfère des jetons courts limités à l'application et à l'environnement, comme des clés de chambre nominatives plutôt qu'un passe-partout. Chaque lecture de secret crée un bail (lease) avec un TTL (Time To Live, durée de vie) révocable. **Pourquoi ça compte en production/hedge fund :** tester le refus (`403`) et surveiller scellement, audit et sauvegardes compte autant que l'accès accordé.

### 6. Secrets dynamiques et secret zéro
Un secret dynamique est un identifiant généré à la demande par le coffre (par exemple un compte de base de données) et lié à un bail révocable, au lieu d'un mot de passe statique partagé. C'est une clé d'hôtel jetable qui expire à la fin du séjour, plutôt qu'une clé gravée pour toujours. Le secret zéro (bootstrap) qui permet d'obtenir le premier secret doit venir d'une identité de charge ou d'une attestation, jamais d'un mot de passe codé en dur. **Pourquoi ça compte en production/hedge fund :** cela réduit fortement la valeur d'une fuite et permet une révocation ciblée sans casser toutes les applications.

### 7. SPIFFE/SPIRE et SVID
SPIFFE (Secure Production Identity Framework for Everyone) définit un espace de noms d'identités de charges appelé trust domain, et SPIRE est son implémentation qui émet un SPIFFE ID et un SVID (X.509 ou JWT) via une API locale. Un agent SPIRE attesté remet ce certificat à chaque charge, comme un hôtel qui vérifie votre réservation avant de vous remettre une carte de chambre temporaire. Attention : supprimer une entrée SPIRE n'invalide pas un SVID déjà émis, donc on combine TTL courts et révocation. **Pourquoi ça compte en production/hedge fund :** cela fournit une identité cryptographique aux charges sans secret pré-partagé, utilisable pour le mTLS et les décisions d'autorisation.

### 8. Chiffrement d'enveloppe, KEK, DEK et AAD
Le chiffrement d'enveloppe sépare une KEK (Key Encryption Key, clé maîtresse) stockée dans un KMS (Key Management Service) ou HSM (Hardware Security Module) d'une DEK (Data Encryption Key) qui chiffre réellement les données. La KEK emballe la DEK comme le coffre-fort protège la clé de votre tiroir ; le `rewrap` fait tourner la KEK sans rechiffrer les données, et supprimer la KEK réalise un crypto-shredding. En AES-GCM, il faut un nonce (nombre à usage unique) par chiffrement et une AAD (Additional Authenticated Data) liée au contexte (tenant, objet) pour empêcher de déplacer un chiffré d'un contexte à l'autre. **Pourquoi ça compte en production/hedge fund :** on peut effacer les données d'un client ou d'un mandat en détruisant sa clé, et faire tourner la KEK sans immobiliser les données.

### 9. OAuth, OIDC, PKCE et JWT
OAuth 2.0 est un protocole d'autorisation (déléguer l'accès à une API), OIDC (OpenID Connect) ajoute l'authentification en renvoyant un ID token, et PKCE (Proof Key for Code Exchange) protège l'échange du code d'autorisation contre l'interception. Avec un client public, le navigateur reçoit un code temporaire puis l'échange contre un jeton, comme un ticket de vestiaire à usage unique. Un JWT (JSON Web Token) est un jeton signé que l'API valide via JWKS (JSON Web Key Set) sur la signature, l'émetteur (`iss`), l'audience (`aud`), l'expiration (`exp`) et l'algorithme (`alg`). **Pourquoi ça compte en production/hedge fund :** un JWT volé reste utilisable jusqu'à son expiration et un ID token accepté comme access token ouvre une brèche majeure, donc on utilise Authorization Code + PKCE et on garde l'ID token côté client.

### 10. Rotation, révocation et break-glass
La rotation remplace un secret ou une clé de façon planifiée et sans coupure (chevauchement), tandis que la révocation l'invalide immédiatement après un incident. Le break-glass est un accès d'urgence exceptionnel, à double contrôle et journalisé, comme la hache dans une vitrine de secours. **Pourquoi ça compte en production/hedge fund :** on prouve par des tests que l'ancien jeton et le certificat révoqué sont bien refusés, et on conserve les preuves pour DORA et NIS2.

## L'essentiel en 10 idées

1. **Une identité est une chaîne de preuves.** Authentification, autorisation, audit et administration sont distincts. Une identité n'est utile que vérifiable, limitée dans le temps, révocable, journalisée et restaurable ; une réponse sans révocation ni restauration est incomplète.

2. **Les identités non humaines sont le centre de gravité.** Services et machines portent souvent des droits plus larges et plus durables que les humains. Réduisez comptes partagés, jetons permanents et clés en dur au profit d'identités de charge courtes et renouvelées.

3. **La PKI repose sur une hiérarchie et des usages explicites.** Racine hors ligne, intermédiaires pour émettre, SAN (les navigateurs ignorent le CN), EKU et KeyUsage adaptés. Préférez des certificats courts et automatisés plutôt que des dizaines de racines auto-signées impossibles à révoquer.

4. **mTLS prouve qui appelle, pas ce qu'il peut faire.** Le client et le serveur vérifient chaîne, nom, usage, date et révocation. L'autorisation métier reste séparée, idéalement décidée à partir d'un URI SAN ou d'un SPIFFE ID ; tout certificat valide n'ouvre pas toutes les données.

5. **Un coffre s'exploite avec des politiques, pas avec le root token.** Vault/OpenBao auditent et chiffrent, mais le root ne sert qu'à l'initialisation ; ensuite viennent les jetons nominatifs courts et les chemins isolés par application et environnement. Testez le refus autant que l'accès et surveillez scellement, audit et sauvegardes.

6. **Les secrets dynamiques réduisent la valeur d'une fuite.** Les identifiants sont générés à la demande et liés à un bail révocable ; le statique reste l'exception et doit tourner. L'amorçage (« secret zéro ») vient d'une authentification de charge ou d'une attestation, jamais d'un secret codé en dur.

7. **SPIFFE/SPIRE donne une identité cryptographique aux charges.** Un trust domain borne l'émission ; chaque charge obtient un SPIFFE ID et un SVID X.509 ou JWT via la Workload API locale, sans secret pré-partagé. Sélecteurs et attestation décident, et supprimer une entrée n'invalide pas un SVID déjà émis : TTL courts et révocation.

8. **Le chiffrement d'enveloppe sépare KEK et DEK.** La KEK vit dans un KMS/HSM et protège des DEK par tenant ou objet ; AES-GCM impose un nonce unique et une AAD liée au contexte. Le `rewrap` fait tourner la KEK sans rechiffrer les données, et supprimer la clé permet le crypto-shredding.

9. **OAuth autorise, OIDC authentifie, PKCE protège l'échange.** Utilisez Authorization Code + PKCE même pour un client confidentiel, réservez `client_credentials` aux services et gardez l'ID token côté client. L'API valide signature JWKS, émetteur, audience, expiration et algorithme ; un JWT volé reste utilisable jusqu'à son expiration.

10. **Opérer, c'est prouver.** Rotation sans coupure par chevauchement, révocation d'urgence, break-glass à double contrôle, tabletop et tests de restauration comptent autant que l'émission initiale. DORA et NIS2 exigent journaux, détection et preuves ; ne confondez pas rotation et révocation et ne détruisez pas les preuves.

## Le modèle mental en une page

```text
Humain                      Charge / pod                    Données
  │ MFA + OIDC               │ attestation SPIRE              │
  ▼                          ▼                                │
[IdP / Keycloak]         [Agent SPIRE] -- SVID/mTLS          │
  │ access token / ID token  │ SPIFFE ID                     │
  └──────────────►  [API / service] ── autorisation      [DEK chiffre]
                          │  (mTLS + rôles/claims)           │
                          ▼                                   ▼
                    [Vault / OpenBao] ── secret / bail   [KEK dans KMS/HSM]
```

L'identité humaine ouvre l'accès à l'API ; la charge s'authentifie séparément en mTLS ou JWT ; le service emprunte ensuite des secrets ou déchiffre des données. Chaque flèche doit avoir un émetteur, une durée de vie, une politique de refus et une trace d'audit.

## Gestes et commandes réflexes

| Situation | Commande / action | Ce qu'on regarde | Piège |
|---|---|---|---|
| Certificat serveur suspect | `openssl s_client -connect hote:443 -servername hote -showcerts` | chaîne, dates, SAN, émetteur | oublier `-servername` avec SNI |
| Vérifier un certificat local | `openssl verify -CAfile root.crt -untrusted interm.crt leaf.crt` | chaîne, EKU, date | désactiver la vérification pour passer |
| Tester mTLS client | `openssl s_client -cert client.crt -key client.key -CAfile root.crt` | certificat demandé, poignée de main | mauvais EKU `clientAuth` |
| Révoquer un certificat | `openssl ca -revoke leaf.crt` puis `openssl ca -gencrl` | série, CRL publiée et fraîche | supposer que le client vérifie la CRL |
| Vault scellé | `vault status` puis déschiffrement avec les parts | Sealed/Unsealed, HA, stockage | parts réunies au même endroit |
| Tester une politique | jeton de test sur un chemin autorisé puis interdit | `200` attendu, `403` sur l'interdit | tester avec le root token |
| Obtenir un secret dynamique | `vault read database/creds/app` puis `lease revoke` | bail, TTL, identifiants créés | oublier de révoquer le bail |
| Vérifier un SVID | `spire-agent api fetch x509 -write ./x509` | SVID, bundle, expiration | join token partagé ou `insecure_bootstrap` |
| Faire tourner une KEK | `vault write -f transit/keys/positions/rotate` puis `rewrap` | version de clé, nouvelles enveloppes | rechiffrer toutes les données |
| Diagnostiquer un JWT | décoder sans vérifier puis valider via JWKS | `iss`, `aud`, `exp`, `alg`, `kid` | confondre décodage et validation |

## Erreurs fréquentes et corrections

| Erreur | Conséquence | Correction |
|---|---|---|
| Croire qu'un Secret Kubernetes est un coffre | base64 dans etcd, lisible avec `get secrets` | chiffrement etcd, RBAC strict, External Secrets |
| Certificat avec CN seul, sans SAN | refus par curl, Go, Java et navigateurs | SAN DNS/IP, EKU et KeyUsage explicites |
| Auto-signer un certificat par service | racines multiples, révocation ingérable | racine hors ligne, intermédiaire, émission automatisée |
| Utiliser le root token au quotidien | audit non attribuable, moindre privilège violé | jetons nominatifs courts, root scellé après init |
| Politique `read` sur `kv/data/*` | une application compromise lit tous les secrets | chemins par application et environnement, refus testé |
| Réutiliser un join token SPIRE | usurpation d'agent, homme du milieu | attestation de nœud forte, jetons uniques |
| Confondre mTLS et autorisation | tout certificat valide obtient tous les droits | autorisation par SPIFFE ID, audience et politique |
| Une seule clé pour toutes les données | pas de crypto-shredding par tenant | KEK/DEK par tenant et objet, AAD liée au contexte |

## Ce qu'il faut savoir expliquer à l'oral

**Authentification et autorisation, quelle différence ?** L'authentification vérifie une identité avec un ou plusieurs facteurs ; l'autorisation décide d'une action sur une ressource. Les confondre mène à croire qu'un jeton valide donne tous les droits.

**Pourquoi vérifier toute la chaîne d'un certificat ?** Une feuille valide ne prouve rien si son intermédiaire ou sa racine ne sont pas de confiance, ou si nom, usage ou date sont faux. Chaque contrôle répond à un échec : chaîne incomplète, erreur de nom, usage détourné, expiration.

**mTLS suffit-il à sécuriser un service ?** Non : il authentifie le client mais ne dit pas s'il peut lire telle table. Il faut une autorisation par identité de charge, une segmentation et un audit des décisions.

**Pourquoi ne jamais utiliser le root token Vault ?** Il viole le moindre privilège, rend les actions indistinguables dans l'audit et ne peut être révoqué sans perdre l'administration. On l'utilise à l'initialisation, puis on crée des administrateurs nominatifs courts.

**Quel est l'intérêt des secrets dynamiques ?** Un identifiant généré à la demande et lié à un bail limite la durée d'une fuite et permet une révocation ciblée. Le statique reste l'exception, réduit et faire tourner.

**Que résout SPIFFE/SPIRE ?** Il fournit aux charges une identité cryptographique vérifiable, sans secret pré-partagé, via une API locale et une attestation. Il ne remplace pas l'autorisation ; il donne un URI stable pour les décisions et le mTLS.

**Comment fonctionne le chiffrement d'enveloppe ?** La DEK chiffre les données et la KEK, conservée dans un KMS ou HSM, chiffre la DEK. Faire tourner la KEK n'exige qu'un `rewrap`, et l'AAD lie le chiffré à son contexte.

**Que valide-t-on dans un JWT ?** La signature avec la bonne clé du JWKS, l'algorithme, l'émetteur, l'audience, l'expiration et les claims requis. Un jeton décodé n'est pas validé, et un ID token ne doit pas être accepté comme access token.

## Mini-scénario

02 h 10, une alerte révèle qu'un jeton de service de trading lit des secrets hors de son namespace ; une clé de charge a peut-être fuité dans un journal de CI.

1. **Préserver et qualifier.** Copiez journaux Vault, IdP, Kubernetes et API en UTC, notez le `sub`, l'audience, la série du certificat et le pod. On ne redémarre ni ne supprime rien avant la copie.
2. **Délimiter identité et périmètre.** Reliez le jeton à une charge via SPIFFE ID, cgroup et pod UID, puis listez secrets et baux lus. On cherche la fenêtre réelle de compromission, pas seulement la première alerte.
3. **Confiner sans détruire.** Révoquez jetons et baux Vault, coupez le flux réseau et désactivez compte ou session. On garde le pod en quarantaine plutôt que de le supprimer, pour conserver la preuve.
4. **Révoquer les secrets exposés.** Faites tourner le secret statique et la clé, révoquez les certificats et vérifiez que les clients appliquent la révocation. Supprimer l'entrée SPIRE n'invalide pas le SVID en cours : le TTL court prend le relais.
5. **Chercher la persistance.** Inspectez entrées et politiques modifiées, jetons créés, cronjobs et secrets copiés ailleurs. L'attaquant a pu créer une seconde identité pendant la fenêtre.
6. **Restaurer, durcir et prouver.** Remettez une charge saine, testez le refus du vieux jeton et du certificat révoqué, réduisez les TTL et ajoutez la détection. Conservez preuves et chronologie, mettez à jour le runbook et rejouez le scénario.

## Si vous ne retenez que cinq choses

- Une identité ne vaut que si elle est vérifiable, courte, révocable, journalisée et restaurable.
- mTLS prouve l'appelant ; l'autorisation métier reste séparée.
- Root token et secrets statiques restent l'exception, pas le mode de fonctionnement.
- KEK et DEK séparées et AAD liée : la KEK tourne sans rechiffrer les données.
- En incident, on préserve, on confine, on révoque, puis on corrige et on prouve.

# Examen final — Identités, secrets & PKI

**Durée** : 2 heures · **Barème** : 100 points · **Documents autorisés** : aucun (sauf l'aide-mémoire des commandes si votre formateur l'autorise explicitement) · **Matériel** : calculatrice inutile.

Cet examen couvre l'ensemble des modules 1 à 8. Les réponses doivent être rédigées en français, de façon structurée et justifiée. Pour les QCM, une seule réponse est correcte sauf mention contraire ; aucune justification n'est demandée pour les QCM. Pour les autres parties, une réponse sans justification ne rapporte que la moitié des points. Les corrigés détaillés et le barème par question figurent en **Annexe E**.

## Consignes et pièges d'énoncé

- Lisez chaque scénario jusqu'au bout : plusieurs questions portent sur des **défauts de raisonnement**, pas seulement sur des définitions.
- Quand une commande ou une configuration est demandée, précisez les options de sécurité nécessaires (durée, audience, algorithme, politique, vérification) et non seulement le nom de l'outil.
- Ne proposez jamais de désactiver la vérification TLS, de supprimer les journaux ou de partager un compte comme solution.
- Les exemples de noms, domaines et identifiants sont fictifs ; adaptez-les à votre réponse.

## Partie 1 — QCM (10 questions × 2 points = 20 points)

Pour chaque question, recopiez la lettre et l'intitulé de la réponse choisie.

1. **Quelle propriété distingue principalement une CA intermédiaire d'une CA racine ?**
   - A. L'intermédiaire ne peut signer que des certificats serveur, jamais des certificats client.
   - B. La racine est auto-signée et idéalement hors ligne ; l'intermédiaire est signée par la racine et signe les certificats d'entité.
   - C. L'intermédiaire n'a pas de contrainte `pathLen`.
   - D. La racine est toujours dans un HSM, l'intermédiaire jamais.

2. **Un certificat serveur valide pour `api.exemple.fr` est présenté par un client qui se connecte à `api.exemple.fr`. Le client reçoit une erreur de nom malgré une chaîne valide. Quelle cause est la plus probable ?**
   - A. Le certificat est expiré.
   - B. La clé privée est chiffrée.
   - C. Le SAN ne contient pas `api.exemple.fr` ou le client vérifie un autre nom (VIP, nom court, IP).
   - D. La CRL n'est pas publiée.

3. **Dans Vault/OpenBao, que permet la capacité `update` sur `transit/encrypt/positions` ?**
   - A. Appeler l'opération de chiffrement, sans donner accès à la clé ni à `rotate`.
   - B. Lire la clé en clair.
   - C. Faire tourner la clé.
   - D. Déchiffrer les valeurs.

4. **Quelle affirmation sur SPIRE est correcte ?**
   - A. Le serveur SPIRE émet directement les certificats finaux aux applications sans agent.
   - B. Un SVID est valable indéfiniment.
   - C. SPIRE remplace OIDC pour l'authentification des utilisateurs.
   - D. L'agent SPIRE s'authentifie auprès du serveur et fournit aux charges les SVID selon les sélecteurs de l'entrée.

5. **Pourquoi un JWT signé ne doit-il jamais contenir de secret ou de mot de passe ?**
   - A. Parce que la signature rend le payload illisible.
   - B. Parce que le payload est seulement encodé en base64url et lisible par quiconque possède le jeton.
   - C. Parce que les JWT ne supportent pas les chaînes de caractères.
   - D. Parce que la signature chiffre le payload.

6. **Quel contrôle empêche un jeton d'accès émis pour l'application `reporting` d'être accepté par l'API `trading` ?**
   - A. La vérification de `kid`.
   - B. La vérification de `nonce`.
   - C. La vérification de l'audience (`aud`) attendue par l'API.
   - D. La taille de la clé RSA.

7. **Que se passe-t-il si l'on fait tourner une clé KEK Transit sans ré-envelopper les DEK existantes ?**
   - A. Toutes les données deviennent illisibles immédiatement.
   - B. Les DEK sont automatiquement rechiffrées en clair dans la base.
   - C. La nouvelle KEK remplace les données chiffrées.
   - D. Les anciennes enveloppes restent liées à l'ancienne version de KEK ; le déchiffrement fonctionne tant que cette version est conservée, et `rewrap` permet de passer à la nouvelle.

8. **Quel est le principal risque d'un `redirect_uri` acceptant un préfixe ou un wildcard ?**
   - A. Le détournement du code d'autorisation vers un domaine contrôlé par un attaquant.
   - B. Une fuite de la clé privée de l'IdP.
   - C. Une augmentation de la durée de vie du refresh token.
   - D. La suppression du besoin de PKCE.

9. **Un service de lecture détient un jeton Transit limité à `transit/decrypt/positions`. Que doit-il obtenir s'il tente `transit/keys/positions/rotate` ?**
   - A. 200, car il possède un jeton valide.
   - B. 403, car la politique ne couvre pas cette opération.
   - C. 404, car la clé n'existe pas.
   - D. 500, car le coffre est scellé.

10. **Quelle est la meilleure preuve qu'une rotation de certificat est maîtrisée sans coupure ?**
   - A. Une procédure signée indiquant que la rotation est automatique.
   - B. Une capture d'écran de l'interface de la CA.
   - C. Un audit de conformité sans manipulation technique.
   - D. Un test daté montrant le nouveau certificat en service, les clients légitimes toujours fonctionnels, l'ancien certificat retiré/révoqué au bon moment et les journaux associés.

## Partie 2 — Vrai ou faux justifié (5 affirmations × 4 points = 20 points)

Pour chaque affirmation, indiquez **Vrai** ou **Faux**, puis justifiez en deux à quatre phrases. Une réponse correcte non justifiée vaut 1 point ; une justification erronée vaut 0.

1. « Un certificat client valide signé par la CA interne prouve à lui seul qu'un service est autorisé à lire les positions d'un utilisateur donné. »

2. « Activer PKCE rend inutile la vérification de l'audience et de l'émetteur côté API. »

3. « Pour révoquer un accès compromis, il suffit toujours de supprimer le secret dans le coffre : les applications cesseront immédiatement de l'utiliser. »

4. « Dans une architecture à enveloppe, la rotation de la KEK impose de rechiffrer toutes les données métier avec la nouvelle KEK. »

5. « Un test de restauration daté, accompagné d'une revue des écarts et d'actions correctives suivies, constitue une preuve de maîtrise plus solide qu'une politique de rotation annuelle jamais testée. »

## Partie 3 — Questions courtes (5 questions × 6 points = 30 points)

1. **Chaîne de confiance.** Expliquez le rôle de la racine, de l'intermédiaire, des contraintes de base (`CA`, `keyUsage`, `extendedKeyUsage`, `pathLen`) et du SAN dans un certificat TLS serveur. Donnez un exemple de mauvaise configuration et son impact.

2. **Politique Vault/OpenBao.** Écrivez une politique HCL minimale permettant à un service uniquement de chiffrer et de déchiffrer avec la clé Transit `positions`, puis expliquez pourquoi cette politique ne doit pas inclure `transit/keys/positions/rotate`, `transit/keys/positions` en lecture, ni `transit/rewrap/positions`. Précisez les capacités requises.

3. **Identité de charge.** Comparez certificat X.509 classique, SVID SPIRE et jeton de ServiceAccount Kubernetes pour authentifier un service. Pour chaque solution, donnez un avantage, une limite et un cas où elle est préférable. Pourquoi faut-il éviter un unique certificat partagé par tous les services ?

4. **OIDC et JWT.** Décrivez le flux Authorization Code + PKCE, le rôle de `state`, de `nonce` et de `code_verifier`. Expliquez ensuite comment une API valide un access token JWT, y compris l'algorithme, le `kid`, l'audience, l'émetteur et l'expiration. Que faire si le `kid` est inconnu ?

5. **Réponse à incident.** À 03:10, une alerte indique qu'un jeton d'accès d'un service de paiement a été utilisé depuis une adresse IP inconnue pour lire un grand nombre de positions. Décrivez vos cinq premières actions, dans l'ordre, en distinguant préservation des preuves, confinement, recherche d'usage malveillant et remédiation. Précisez ce qu'il ne faut pas faire.

## Partie 4 — Cas pratiques (2 cas × 15 points = 30 points)

### Cas 1 — Le certificat qui expire pendant la séance (15 points)

**Contexte** : La passerelle `market-gateway` appelle l'API `pricing-api` en mTLS. Les certificats sont émis par une PKI interne et renouvelés par un job quotidien. Un lundi à 08:55, la passerelle reçoit des erreurs TLS de l'API. Les journaux montrent :

```text
gateway: x509: certificate has expired or is not yet valid
pricing-api: tls: failed to verify client certificate: certificate expired
```

Le job de renouvellement a échoué le vendredi précédent avec `403 permission denied` sur `pki/issue/gateway`. Le certificat serveur de l'API expire dans 20 jours. Personne n'a traité l'alerte.

**Questions** :

a. Quels sont les trois défauts de conception ou d'exploitation révélés par l'incident ? (6 points)
b. Décrivez la procédure de rétablissement immédiat sans désactiver la vérification TLS, y compris les commandes ou opérations essentielles et les vérifications après déploiement. (5 points)
c. Proposez trois améliorations durables avec un indicateur de succès pour chacune. (4 points)

### Cas 2 — Fuite de configuration OIDC dans un dépôt (15 points)

**Contexte** : Un développeur pousse par erreur sur un dépôt public un fichier `application.yaml` contenant : l'URL de l'IdP interne, un `client_id` public `trading-web`, un `client_secret` pour un client confidentiel `trading-api`, une clé privée de signature JWT de test et l'URL du coffre. Le dépôt a été public pendant 6 heures. Vous êtes appelé à 14:00.

**Questions** :

a. Classez les éléments exposés par niveau de risque et expliquez quelles actions chaque élément déclenche. (5 points)
b. Rédigez un plan d'action ordonné dans les 30 premières minutes, puis dans les 24 heures. Incluez la recherche d'usage malveillant et les questions de notification. (6 points)
c. Quelles mesures techniques et humaines empêchent la récidive ? (4 points)

## Barème récapitulatif

| Partie | Nombre | Points | Total |
|---|---:|---:|---:|
| QCM | 10 | 2 | 20 |
| Vrai/faux justifié | 5 | 4 | 20 |
| Questions courtes | 5 | 6 | 30 |
| Cas pratiques | 2 | 15 | 30 |
| **Total** | | | **100** |

**Critères d'évaluation transverses** : exactitude technique, justification des choix, prise en compte du moindre privilège, de la rotation/révocation, de l'audit et de la disponibilité, absence de proposition contraire aux bonnes pratiques (désactivation TLS, partage de secret, suppression des journaux). Les corrigés complets, les réponses attendues et le barème détaillé sont en **Annexe E**.

# Annexe A — Glossaire

Ce glossaire regroupe les termes employés dans le cours. Les définitions sont volontairement opérationnelles : elles visent à éviter les confusions fréquentes en environnement régulé.

## A.1 Identités, accès et gouvernance

| Terme | Définition opérationnelle |
|---|---|
| AAA | Authentification (qui êtes-vous ?), autorisation (que pouvez-vous faire ?), audit (qu'avez-vous fait ?). |
| Accès à privilèges (PAM) | Gestion des comptes et sessions administratives : coffre de mots de passe, bastion, double contrôle, enregistrement de session. |
| Authentification | Vérification d'une identité revendiquée à l'aide d'un ou plusieurs facteurs. |
| Autorisation | Décision d'accorder ou refuser une action sur une ressource à une identité authentifiée. |
| Break-glass | Procédure exceptionnelle d'accès d'urgence, nominative, temporaire, approuvée, tracée et révocable. |
| Charge de travail (workload) | Processus, pod, conteneur, VM ou fonction qui appelle un service ; possède sa propre identité. |
| Confiance zéro | Modèle où aucune localisation réseau n'accorde de privilège implicite ; chaque accès est authentifié et autorisé selon une politique. |
| Défense en profondeur | Multiplication de contrôles indépendants de sorte qu'une défaillance unique ne compromette pas tout. |
| Fédération d'identité | Délégation de l'authentification entre organisations ou domaines via un protocole comme OIDC ou SAML. |
| Identité | Ensemble d'attributs et de preuves associés à une entité (personne, service, machine, appareil). |
| Identité de charge | Identité attribuée à un service ou processus, distincte de l'identité humaine ; ex. SVID, certificat mTLS, ServiceAccount. |
| IAM | Gestion des identités et des accès : cycle de vie, rôles, politiques, revues, déprovisionnement. |
| JIT (Just-in-Time) | Attribution d'un accès pour une durée limitée au moment du besoin, avec approbation et expiration automatique. |
| MFA | Authentification multifacteur : combinaison de facteurs de nature différente (connaissance, possession, inhérence). |
| Moindre privilège | Accorder uniquement les droits nécessaires, pour la durée nécessaire, à l'identité concernée. |
| RBAC | Contrôle d'accès basé sur des rôles attribués à des sujets ; simple mais peut devenir grossier ou exploser en nombre de rôles. |
| ABAC | Contrôle d'accès basé sur des attributs (sujet, ressource, action, contexte) ; plus fin, plus complexe à gouverner. |
| Revue d'accès | Vérification périodique par les propriétaires que les droits existants restent justifiés. |
| Séparation des tâches | Aucune personne ne cumule demande, validation et exécution d'une opération sensible. |
| Sujet | Entité authentifiée dans un jeton ou un certificat (`sub`, DN, URI SAN). |
| Tenant | Cloison logique de données et d'identités entre clients, entités ou équipes. |
| Zero Standing Privilege | Absence de privilège permanent : les droits sont élevés à la demande puis retirés automatiquement. |

## A.2 Cryptographie et PKI

| Terme | Définition opérationnelle |
|---|---|
| AES | Chiffrement symétrique par blocs ; AES-256-GCM est le choix courant pour le chiffrement authentifié. |
| AES-GCM | Mode de chiffrement authentifié (confidentialité + intégrité) ; exige un nonce unique par clé. |
| AEAD | Chiffrement authentifié avec données associées : chiffre le message et authentifie aussi des métadonnées non chiffrées (AAD). |
| AAD | Associated Authenticated Data : données non chiffrées mais couvertes par l'authentification (ex. version, identifiant d'enregistrement). |
| Algorithme asymétrique | Chiffrement ou signature utilisant une paire de clés publique/privée (RSA, ECDSA, EdDSA). |
| Autorité de certification (CA) | Entité qui émet, signe, renouvelle et révoque des certificats selon une politique. |
| CA intermédiaire | CA signée par une racine, qui émet les certificats d'entité ; isole la racine et facilite la révocation. |
| CA racine | Ancre de confiance auto-signée, idéalement hors ligne et protégée par HSM. |
| Certificat X.509 | Structure signée liant une clé publique à un sujet, un émetteur, une validité, des usages et des extensions. |
| Chaîne de confiance | Chemin de certificats d'une entité jusqu'à une racine approuvée, avec validation des signatures, usages, noms et dates. |
| CRL | Certificate Revocation List : liste signée des certificats révoqués, publiée par la CA. |
| CRL Distribution Points | Extension indiquant où télécharger la CRL ; utile seulement si le client la vérifie réellement. |
| CSR | Certificate Signing Request : demande de certificat contenant clé publique, sujet et extensions à signer par la CA. |
| EKU | Extended Key Usage : usages autorisés d'un certificat (`serverAuth`, `clientAuth`, `codeSigning`, etc.). |
| Empreinte (fingerprint) | Hachage d'un certificat ou d'une clé pour l'identifier ; ne remplace pas la validation de chaîne. |
| HSM | Module matériel sécurisé protégeant les clés et opérations cryptographiques ; non-extractibilité, audit, FIPS. |
| KeyUsage | Extension X.509 indiquant les usages cryptographiques de la clé (signature, chiffrement, signature de certificats/CRL). |
| OCSP | Online Certificate Status Protocol : interrogation en ligne du statut d'un certificat ; ajoute latence et dépendance réseau. |
| OCSP stapling | Le serveur joint une réponse OCSP signée à la poignée de main TLS ; réduit les fuites et la latence côté client. |
| OID | Object Identifier : identifiant unique d'un algorithme, d'une extension ou d'une politique. |
| PathLen | Contrainte d'une CA limitant le nombre de CA intermédiaires autorisées en dessous. |
| PKCS#11 | API standard d'accès aux HSM et tokens cryptographiques (SoftHSM, modules matériels). |
| PKI | Infrastructure de gestion des clés et certificats : émission, politique, annuaire, révocation, audit. |
| Racine de confiance | Certificat ou clé publique faisant autorité pour valider une chaîne ou un jeton. |
| Révocation | Invalidation d'un certificat avant expiration, via CRL, OCSP ou refus applicatif ; ne supprime pas la clé privée. |
| SAN | Subject Alternative Name : noms DNS, IP, URI, emails auxquels le certificat est valide ; les navigateurs modernes ignorent le CN. |
| Signature numérique | Preuve d'intégrité et d'origine calculée avec une clé privée et vérifiable avec la clé publique. |
| TLS | Protocole de sécurisation des transports ; TLS 1.3 est la version recommandée. |
| mTLS | TLS mutuel : le client et le serveur présentent chacun un certificat et se vérifient mutuellement. |
| X.509 | Norme de structure des certificats à clé publique utilisée par TLS, S/MIME, etc. |
| Chaîne complète | Envoi du certificat d'entité et des intermédiaires nécessaires (hors racine en général) par le serveur. |

## A.3 Gestion des secrets et chiffrement

| Terme | Définition opérationnelle |
|---|---|
| Chiffrement enveloppe | Chiffrer les données avec une DEK, puis chiffrer la DEK avec une KEK conservée dans un KMS/HSM. |
| Crypto-shredding | Destruction contrôlée de toutes les copies d'une clé pour rendre les données chiffrées irrécupérables. |
| DEK | Data Encryption Key : clé symétrique qui chiffre les données ; peut être enveloppée par une KEK. |
| KEK | Key Encryption Key : clé qui protège les DEK ou d'autres clés. |
| KMS | Service de gestion de clés : création, politique, rotation, chiffrement/déchiffrement, audit. |
| Enveloppe chiffrée | Forme stockée d'une DEK : clé chiffrée par une KEK, accompagnée éventuellement de métadonnées de version. |
| Nonce | Nombre utilisé une seule fois avec une clé ; en AES-GCM, sa réutilisation casse la confidentialité et l'intégrité. |
| Rewrap | Ré-enveloppement d'une clé chiffrée avec une version plus récente de la KEK, sans toucher aux données. |
| Rotation de clé | Remplacement d'une clé par une nouvelle version, avec période de transition et conservation contrôlée des anciennes versions. |
| Secret dynamique | Secret généré à la demande, à durée courte, souvent lié à un lease (identifiants de base de données, certificats, tokens). |
| Secret statique | Secret de longue durée stocké dans un coffre ou une configuration ; à réduire au minimum et à faire tourner. |
| Secret zero | Problème d'amorçage : comment obtenir le premier secret permettant d'accéder au coffre sans le coder en dur. |
| SoftHSM | Implémentation logicielle de PKCS#11 pour les tests et le développement ; non certifiée comme un HSM matériel. |
| Transparence / audit | Journalisation infalsifiable des opérations de clés et de secrets, avec rétention et contrôle d'accès. |
| Enclave / TEE | Environnement d'exécution isolé matériellement ; utile mais à ne pas confondre avec un HSM. |
| FIPS 140-3 | Norme de validation de modules cryptographiques ; vérifier le niveau et la portée exacts. |
| Crypto-agilité | Capacité à changer d'algorithme, de taille de clé ou de fournisseur sans refonte majeure. |
| Enveloppe / chiffrement applicatif | Chiffrement réalisé par l'application via un KMS/HSM, distinct du chiffrement de disque ou de base. |

## A.4 Identités de charge et SPIRE

| Terme | Définition opérationnelle |
|---|---|
| Agent SPIRE | Composant local qui atteste les charges et expose l'API Workload pour obtenir des SVID. |
| Serveur SPIRE | Autorité qui gère les entrées, les politiques d'attestation et émet les SVID via les agents. |
| Entrée SPIRE | Règles associant des sélecteurs (attributs d'attestation) à un SPIFFE ID parent et à un ensemble de SPIFFE ID. |
| Fédération de confiance | Échange de bundles entre domaines de confiance SPIRE pour accepter les SVID d'un autre domaine. |
| JWT-SVID | Jeton signé portant un SPIFFE ID et une audience, adapté au transport HTTP ou à l'échange de jetons. |
| Selector | Attribut d'attestation (UID, chemin, service account, labels, image) utilisé pour identifier une charge. |
| SPIFFE | Standard d'identité de charge : identifiants `spiffe://...`, documents SVID et API Workload. |
| SPIFFE ID | URI `spiffe://trust-domain/path` identifiant une charge ou un ensemble de charges. |
| SVID | SPIFFE Verifiable Identity Document ; peut être X.509 (certificat + clé) ou JWT. |
| Trust domain | Domaine de confiance SPIRE (premier segment du SPIFFE ID) ; frontière d'émission et de fédération. |
| Workload API | API locale exposée par l'agent SPIRE, accessible via socket Unix, fournissant SVID et bundles sans secret pré-partagé. |
| Rotation SVID | Renouvellement automatique des SVID avant expiration ; les charges doivent recharger leur identité sans redémarrage. |

## A.5 OAuth 2.0, OIDC et jetons

| Terme | Définition opérationnelle |
|---|---|
| Access token | Jeton présenté à une API pour autoriser une action ; souvent JWT ou opaque, à durée courte. |
| Authorization Code | Code d'autorisation à usage unique, échangé au token endpoint contre des jetons. |
| Authorization Server / IdP | Serveur qui authentifie et émet les jetons ; dans OIDC, il expose la découverte et le JWKS. |
| audience (`aud`) | Destinataire prévu d'un jeton (API ou client) ; doit être vérifié par le receveur. |
| Client confidentiel | Application capable de garder un secret (backend) ; peut s'authentifier au token endpoint. |
| Client public | Application sans secret sûr (SPA, mobile, CLI) ; PKCE est indispensable. |
| Code challenge / verifier | Valeur PKCE dérivée : le client envoie le challenge à l'autorisation et le verifier à l'échange. |
| DPoP | Demonstration of Possession : jeton lié à une preuve de possession de clé, réduit l'usage d'un jeton volé. |
| Grant type | Méthode d'obtention d'un jeton (`authorization_code`, `client_credentials`, `refresh_token`, etc.). |
| ID token | JWT OIDC destiné au client, attestant l'authentification de l'utilisateur ; ne s'utilise pas comme access token. |
| Introspection | Endpoint qui indique à un resource server si un jeton est actif et ses attributs ; utile pour les jetons opaques. |
| Issuer (`iss`) | Émetteur du jeton ; doit correspondre exactement à l'IdP attendu. |
| JWKS | JSON Web Key Set : ensemble de clés publiques publiées par l'IdP pour vérifier les signatures. |
| JWS / JWE | JSON Web Signature (signé) / JSON Web Encryption (chiffré) ; un JWT est généralement un JWS. |
| JWT | JSON Web Token : en-tête, payload et signature encodés en base64url, séparés par des points. |
| `kid` | Key ID dans l'en-tête JWT, utilisé pour sélectionner la clé dans le JWKS. |
| `nonce` | Valeur aléatoire envoyée à l'autorisation et recopiée dans l'ID token pour lier la réponse à la requête. |
| OIDC | OpenID Connect : couche d'authentification au-dessus d'OAuth 2.0 (découverte, ID token, userinfo, session). |
| OAuth 2.0 | Cadre d'autorisation déléguée ; ne définit pas à lui seul l'authentification de l'utilisateur. |
| OAuth 2.1 | Révision en cours consolidant les bonnes pratiques : PKCE obligatoire, suppression d'implicit/ROPC. |
| PKCE | Proof Key for Code Exchange ; protège l'échange du code d'autorisation. |
| Refresh token | Jeton de renouvellement à durée plus longue ; à protéger, rotaté et révocable. |
| Resource server | API qui reçoit et valide les access tokens et applique les autorisations. |
| Scope | Portée de délégation demandée ; ne remplace pas une vérification d'autorisation métier. |
| `state` | Valeur anti-CSRF liée à la session du client et vérifiée au callback. |
| Token endpoint | Endpoint où le client échange un code ou un refresh token contre des jetons. |
| `azp` | Authorized party : client pour lequel le jeton a été émis ; utile pour les jetons multi-audiences. |
| Claims | Attributs transportés dans un jeton (`sub`, `iss`, `aud`, `exp`, `iat`, rôles, etc.). |

## A.6 Exploitation, audit et incident

| Terme | Définition opérationnelle |
|---|---|
| Audit trail | Ensemble ordonné de traces permettant de reconstituer les actions et décisions. |
| DORA | Règlement européen sur la résilience opérationnelle numérique du secteur financier ; gestion des risques TIC, incidents, continuité, tiers. |
| NIS2 | Directive européenne sur la cybersécurité des entités essentielles/importantes ; obligations de gestion des risques et de notification. |
| ISO/IEC 27001 | Norme de système de management de la sécurité de l'information ; annexes de contrôles et certification. |
| SIEM | Security Information and Event Management : collecte, corrélation, alertes et rétention des journaux. |
| SOAR | Orchestration et automatisation de la réponse (playbooks) ; à encadrer pour éviter les actions destructrices automatiques. |
| MTTD / MTTR | Temps moyen de détection / de remédiation ; indicateurs de performance de la réponse. |
| Post-mortem | Analyse sans blâme d'un incident : chronologie, causes, impact, actions correctives suivies. |
| Tabletop | Exercice de simulation sur table d'un scénario de crise, avec décisions et débrief. |
| Runbook | Procédure opérationnelle étape par étape, testée, avec commandes, critères de succès et plan de retour arrière. |
| RPO / RTO | Perte de données maximale acceptable / délai maximal de restauration. |
| WORM | Write Once Read Many : stockage immuable pour journaux et sauvegardes. |
| Chaîne de custody | Traçabilité des preuves (qui, quand, quoi) lors d'une investigation. |
| Blast radius | Périmètre d'impact d'une compromission ou d'une panne. |
| Secret sprawl | Multiplication incontrôlée de secrets dans les dépôts, configurations, tickets et postes. |
| Rotation | Remplacement planifié ou d'urgence d'un secret/clé, avec gestion de la transition. |
| Shredding | Destruction sécurisée d'un support ou d'une clé, avec preuve et couverture des sauvegardes. |

## A.7 Architecture et exploitation Kubernetes

| Terme | Définition opérationnelle |
|---|---|
| Admission controller | Composant Kubernetes qui valide ou mute les objets avant persistance (signatures d'images, politiques). |
| cert-manager | Contrôleur Kubernetes de gestion et renouvellement de certificats via des émetteurs (CA interne, ACME, Vault). |
| ConfigMap / Secret | Objets Kubernetes de configuration ; un Secret est seulement encodé en base64 et doit être protégé (chiffrement etcd, accès). |
| External Secrets | Opérateur qui synchronise des secrets externes (Vault, cloud) vers Kubernetes avec une identité de charge. |
| NetworkPolicy | Règle de filtrage réseau entre pods ; ne remplace pas l'authentification. |
| Projected ServiceAccount token | Jeton de service à durée courte, audience et chemin de montage contrôlés, utilisable pour la fédération. |
| SPIFFE/SPIRE | Solution d'identité de charge ; voir A.4. |
| Vault Agent | Agent qui authentifie une charge et injecte/renouvelle des secrets ou certificats. |
| Workload Identity | Fédération d'identité de charge Kubernetes vers un cloud/KMS sans clé statique (par exemple via OIDC fédéré). |
| OPA / Gatekeeper / Kyverno | Moteurs de politique d'admission Kubernetes ; politiques comme code. |
| GitOps | Gestion déclarative des configurations et politiques dans Git, appliquées par un contrôleur avec revue et traçabilité. |
| Blue/green / canary | Stratégies de déploiement progressif pour tester une rotation ou une version sans impact global. |
| SLO / error budget | Objectif de niveau de service et marge d'erreur tolérée pour guider les décisions d'exploitation. |

# Annexe B — Checklists et modèles

Ces modèles sont conçus pour être copiés dans un dépôt de documentation, adaptés à votre organisation et utilisés en revue. Une case cochée doit pouvoir être prouvée par un test, un journal, un fichier ou une capture datée. Les exemples sont génériques et ne remplacent pas une analyse de risque validée.

## B.1 Baseline PKI et certificats

### Gouvernance

- [ ] Une politique de certification approuvée définit les usages, durées, identités, autorités et responsabilités.
- [ ] Chaque autorité (racine, intermédiaire) a un propriétaire, une procédure de cérémonie et un plan de continuité.
- [ ] La racine est protégée (HSM ou air-gapped), hors ligne quand c'est possible, avec sauvegardes chiffrées et quorum.
- [ ] Une CA intermédiaire par usage/environnement ; durée de vie de l'intermédiaire supérieure à celle des entités mais limitée.
- [ ] Les certificats d'entité ont une durée courte alignée sur l'automatisation (jours/semaines pour l'interne, 90 jours ou moins pour l'externe si possible).
- [ ] Les extensions sont explicites : `CA:TRUE` et contraintes pour les CA, `CA:FALSE` pour les entités, `keyUsage` et `extendedKeyUsage` adaptés, `SAN` complet.
- [ ] Aucun certificat n'utilise le CN seul comme identité moderne ; le SAN contient tous les noms nécessaires.
- [ ] Les certificats serveur ne portent pas `clientAuth` sans besoin justifié, et inversement.
- [ ] Les clés privées sont générées localement ou dans un module cryptographique, jamais transmises par email/chat.
- [ ] La révocation est testée (CRL/OCSP ou suppression d'identité) et les clients appliquent réellement le contrôle.
- [ ] Une procédure d'urgence permet d'émettre et déployer un certificat en moins d'une heure.
- [ ] La supervision alerte sur les expirations (30/14/7 jours) et les échecs de renouvellement.
- [ ] Les certificats sont inventoriés (empreinte, sujet, SAN, émetteur, expiration, propriétaire, consommateurs).

### Diagnostics courants

| Symptôme | Vérifications |
|---|---|
| `unable to get local issuer certificate` | Chaîne incomplète, intermédiaire non envoyé, mauvaise racine côté client. |
| `certificate has expired` | Date système, vrai expiration, chaîne contenant un intermédiaire expiré. |
| Erreur de nom | SAN absent, mauvais nom, IP/VIP, `localhost` vs FQDN. |
| `unable to verify the first certificate` | Intermédiaire non fourni ou truststore incomplet. |
| `certificate revoked` | CRL/OCSP à jour, mauvais numéro de série, CRL signée par le bon émetteur. |
| Handshake mTLS échoue | Certificat client absent, CA cliente non chargée, EKU `clientAuth` manquant. |

## B.2 Gestion des secrets et des clés

- [ ] Inventaire des secrets : propriétaire, usage, emplacement, consommateurs, criticité, rotation, révocation.
- [ ] Aucun secret en clair dans Git, image conteneur, ticket, wiki, configuration non protégée ou log.
- [ ] Un coffre central (Vault/OpenBao/KMS cloud) est la source de vérité ; les configurations locales ne contiennent que des références ou des secrets éphémères.
- [ ] Authentification des charges au coffre par identité forte (AppRole avec secret zero protégé, Kubernetes/JWT fédéré, SVID), pas par token statique partagé.
- [ ] Politiques par chemin et par action ; pas de root token en usage courant ; tokens admin à durée courte.
- [ ] Secrets dynamiques privilégiés lorsqu'ils existent (bases de données, PKI, cloud) plutôt que mots de passe statiques.
- [ ] Chiffrement au repos des sauvegardes du coffre et test de restauration documenté.
- [ ] Rotation automatisée avec période de recouvrement, test de rechargement et indicateur de succès.
- [ ] Révocation d'urgence testée et documentée (commande, délai, dépendances).
- [ ] Séparation des rôles : celui qui chiffre n'est pas forcément celui qui déchiffre ; l'administrateur de clé n'est pas l'utilisateur des données.
- [ ] Journal d'audit activé, centralisé, protégé en intégrité, sans secrets en clair.
- [ ] Clés HSM : sauvegardes chiffrées, quorum, inventaire des clés, algorithmes et dates d'expiration.

### Modèle de politique Transit minimale (exemple)

```hcl
# Service de chiffrement : uniquement encrypt
path "transit/encrypt/positions" {
  capabilities = ["update"]
}
```

```hcl
# Service de lecture : uniquement decrypt
path "transit/decrypt/positions" {
  capabilities = ["update"]
}
```

```hcl
# Administrateur de clé : rotation et métadonnées, pas d'usage métier implicite
path "transit/keys/positions" {
  capabilities = ["read"]
}
path "transit/keys/positions/rotate" {
  capabilities = ["update"]
}
```

Adaptez les noms et séparez les jetons. Un service ne doit pas cumuler `encrypt`, `decrypt`, `rotate` et `read` sur la clé sauf besoin explicitement justifié.

## B.3 Revue de configuration OIDC / OAuth 2.0

- [ ] Flux : Authorization Code + PKCE pour les utilisateurs ; client credentials ou assertion de clé pour les services ; pas d'implicit ni de ROPC.
- [ ] `redirect_uri` : liste exacte par client, HTTPS hors localhost de développement, pas de wildcard ni de préfixe laxiste.
- [ ] PKCE `S256` obligatoire ; pas de `plain` sauf exception documentée.
- [ ] `state` et `nonce` aléatoires, stockés côté client, vérifiés avant création de session.
- [ ] Clients publics sans secret ; clients confidentiels avec secret long et rotaté ou authentification par clé privée/mTLS.
- [ ] `aud` de l'access token contient l'API cible (mapper d'audience explicite) ; l'API vérifie son audience.
- [ ] ID token validé pour `aud` = `client_id`, `iss`, `exp`, `nonce`, `azp` ; jamais accepté comme access token par une API.
- [ ] Algorithmes de signature en liste blanche (`RS256`/`ES256`/`EdDSA` selon politique) ; `none`, `HS256` avec clé publique rejetés.
- [ ] JWKS accessible en HTTPS, clé sélectionnée par `kid`, rotation testée, rafraîchissement borné en cas de `kid` inconnu.
- [ ] Durées : access token court, refresh token rotaté avec détection de réutilisation, session IdP bornée, révocation au départ.
- [ ] Jetons non stockés dans `localStorage` pour les refresh tokens ; cookie de session `HttpOnly`, `Secure`, `SameSite`.
- [ ] Journalisation : succès/échecs, `sub`, `client_id`, IP, motif de refus ; aucun jeton complet dans les logs.
- [ ] Keycloak : mapper d'audience vérifié, rôles dans `realm_access`/`resource_access` mappés aux autorisations, MFA pour les rôles sensibles, comptes de service limités, realm keys rotation suivie.
- [ ] Tests négatifs effectués : mauvaise audience, jeton altéré, expiration, mauvais nonce, mauvais `state`, PKCE invalide, `redirect_uri` non enregistrée.

## B.4 Kubernetes et identités de charge

- [ ] OIDC humain configuré pour l'API server avec `issuer`, `aud`, CA ; groupes mappés en RBAC avec revue.
- [ ] Aucun jeton OIDC humain monté dans les pods ; les pods utilisent ServiceAccount et fédération.
- [ ] ServiceAccount dédiés par charge, `automountServiceAccountToken` désactivé si inutile, audiences et durées projetées contrôlées.
- [ ] SPIRE (ou équivalent) : entrées par sélecteurs stricts (namespace, service account, labels, image), pas de wildcard inutile ; bundles et agents à jour.
- [ ] Secrets Kubernetes chiffrés au repos (etcd), accès RBAC limité, préférer Vault Agent/External Secrets.
- [ ] Politiques réseau par défaut en refus ; mTLS pour les flux sensibles ; pas d'accès direct au coffre depuis Internet.
- [ ] Images signées/vérifiées, registre fiable, pas de conteneur privilégié sans justification.
- [ ] Journal d'audit Kubernetes centralisé ; alertes sur création de rôles, lecture de secrets, exec dans les pods.
- [ ] Sauvegarde/restauration de l'état du cluster et des composants d'identité testée.

## B.5 Checklist de rotation

**Préparation**

- [ ] Inventaire des consommateurs et propriétaires ; fenêtre et plan de communication.
- [ ] Nouvelle clé/certificat créé(e) et testé(e) en recette ; période de recouvrement définie.
- [ ] Plan de retour arrière pour la transition (pas pour une clé compromise) et critères d'arrêt.
- [ ] Supervision prête : erreurs TLS, taux d'échec d'authentification, latence, logs.

**Exécution**

- [ ] Déployer la nouvelle identité/clé sans supprimer l'ancienne.
- [ ] Vérifier que les consommateurs l'utilisent (logs, métriques, `kid`, empreinte).
- [ ] Attendre la fin de la fenêtre de recouvrement et l'expiration des sessions/jetons concernés.
- [ ] Révoquer/désactiver l'ancienne identité/clé ; mettre à jour CRL/OCSP/JWKS si applicable.
- [ ] Vérifier que l'ancienne valeur est refusée et que le service légitime fonctionne.
- [ ] Mettre à jour l'inventaire, consigner la date, les versions et les preuves.

**Post-rotation**

- [ ] Aucun retour d'alerte ; aucun consommateur oublié.
- [ ] Mettre à jour le runbook avec les écarts rencontrés.
- [ ] Pour une compromission : recherche d'usage malveillant avant et après la rotation.

## B.6 Modèle de runbook d'incident identité/secrets

```text
Titre :
Sévérité :
Propriétaire du runbook :
Dernier test : (date, résultat)

1. Déclencheur et signaux
   - Alerte / source :
   - Événements journaux :
   - Faux positifs connus :

2. Qualification
   - Actif concerné (secret/clé/certificat/identité) :
   - Version, émetteur, propriétaire, date d'émission/expiration :
   - Permissions et données accessibles :
   - Fenêtre d'exposition :
   - Systèmes et tiers dépendants :

3. Préservation des preuves
   - Journaux à copier (coffre, IdP, API, cloud, SIEM) :
   - Snapshots / images / hashes :
   - Chaîne de custody :

4. Confinement
   - Révocation / désactivation (commande exacte) :
   - Révocation des sessions et refresh tokens :
   - Blocage réseau / isolement :
   - Accès de secours nécessaires :

5. Éradication et rotation
   - Secrets/clés dérivés à faire tourner :
   - Correctif de la cause racine :
   - Nettoyage des persistances (clés, comptes, webhooks, clients OIDC) :

6. Rétablissement
   - Vérifications fonctionnelles :
   - Vérification du refus de l'ancien accès :
   - Surveillance renforcée (durée) :

7. Communication et obligations
   - Interne (RSSI, direction, métier) :
   - Tiers / clients :
   - Régulateur / conformité (DORA, NIS2, politique interne) :

8. Clôture
   - Chronologie, impact, décisions :
   - Actions correctives (propriétaire, échéance) :
   - Mise à jour des runbooks et tests :
```

## B.7 Break-glass et cérémonie de clés

### Break-glass

- [ ] Le besoin et les conditions de déclenchement sont définis (panne de l'IdP, perte d'accès admin, incident majeur).
- [ ] Comptes nominatifs, pas de compte partagé ; MFA ou facteur matériel conservé hors bande.
- [ ] Activation sur double validation ; fenêtre courte ; expiration automatique.
- [ ] Journalisation renforcée et alerte immédiate à la sécurité.
- [ ] Vérification après usage et révocation/rotation des secrets utilisés.
- [ ] Test annuel de la procédure (sans impact production).

### Cérémonie de clés (racine, HSM, recovery)

- [ ] Script de cérémonie détaillé (étapes, commandes, rôles, quorum).
- [ ] Participants nommés et indépendants ; témoins ; salle et accès contrôlés.
- [ ] Matériel vérifié, numéros de série, empreintes, versions logicielles, horloge.
- [ ] Sauvegardes chiffrées et parts de quorum stockées dans des lieux distincts.
- [ ] Test de restauration/déscellement réalisé dans l'environnement prévu.
- [ ] Journal signé, enregistrement autorisé, conservation des preuves ; destruction des secrets temporaires.
- [ ] Revue post-cérémonie et mise à jour de l'inventaire.

## B.8 Audit et détection

- [ ] Les sources critiques sont collectées : IdP, coffre, PKI, SPIRE, API, Kubernetes, cloud, HSM.
- [ ] Horloge synchronisée (NTP) et fuseau unique (UTC).
- [ ] Aucun secret ni donnée sensible inutile dans les journaux ; rédaction testée.
- [ ] Journalisation centralisée, accès restreint, intégrité/WORM, rétention conforme.
- [ ] Alertes définies avec propriétaire, seuil, runbook et test périodique.
- [ ] Cas d'usage prioritaires : refus répétés, usage hors source, création de clés/admin/clients, volume de déchiffrement, break-glass, expiration imminente, échec de rotation.
- [ ] Requêtes de chasse et tableaux de bord disponibles pour l'équipe sécurité.
- [ ] Revue périodique des accès et des exceptions.

### Exemple de règle de détection (pseudo-SIEM)

```text
Nom : acces_refuse_secret_anormal
Condition : events où action in ("read_secret", "decrypt", "encrypt", "pki_issue")
            et status == 403
            et count par (identity, source_ip, path) sur 5 min > 10
Alerte : niveau moyen ; enrichir avec propriétaire du secret et lien runbook
Réponse : vérifier changement récent de politique, token compromis ou erreur de config
```

## B.9 Modèle de menace simplifié

```text
Système / flux :
Actifs protégés :
Frontières de confiance :
Hypothèses de confiance :
Menaces (STRIDE ou abus) :
  - Scénario :
    Impact :
    Probabilité :
    Contrôles préventifs :
    Contrôles détectifs :
    Test de validation :
Risque résiduel :
Propriétaire :
Date de revue :
```

## B.10 Revue d'architecture — grille de passage

| Critère | Preuve demandée | Statut |
|---|---|---|
| Inventaire des identités et secrets | Fichier à jour, propriétaires, échéances | ☐ |
| Moindre privilège | Politiques et tests de refus croisés | ☐ |
| Révocation | Exercice chronométré réussi | ☐ |
| Rotation | Test de rotation sans coupure sur un service pilote | ☐ |
| Panne | Scénario IdP/coffre/SPIRE indisponible 30 min et 4 h | ☐ |
| Audit | Requête SIEM et rétention démontrées | ☐ |
| Sauvegarde/restauration | Test de restauration daté | ☐ |
| Changement | Pipeline, revue, rollback documentés | ☐ |
| Tiers | Plan de sortie et dépendances identifiées | ☐ |
| Réglementation | Registre des risques, notification, preuves | ☐ |

## B.11 Grille de débrief de tabletop

- **Faits** : chronologie reconstituée, ce qui était connu et quand.
- **Décisions** : décisions prises, alternatives envisagées, délais.
- **Écarts** : informations manquantes, runbooks obsolètes, accès indisponibles, responsabilités floues.
- **Ce qui a fonctionné** : contrôles, canaux, personnes.
- **Actions** : une action par ligne, avec propriétaire, échéance et test de validation.
- **Prochain exercice** : date et scénario, suivi des actions du précédent.

# Annexe C — Bibliographie et sources primaires

Cette bibliographie privilégie les sources primaires (spécifications, normes, régulations, documentations officielles) et les références reconnues. Les versions logicielles évoluent : vérifiez toujours la documentation de la version déployée et notez la date de consultation. Les liens ont été sélectionnés pour leur stabilité ; les titres exacts et versions peuvent évoluer.

## C.1 Normes et spécifications Internet (IETF)

- **RFC 5280** — Internet X.509 Public Key Infrastructure Certificate and Certificate Revocation List (CRL) Profile. https://www.rfc-editor.org/rfc/rfc5280
- **RFC 8446** — The Transport Layer Security (TLS) Protocol Version 1.3. https://www.rfc-editor.org/rfc/rfc8446
- **RFC 9325** — Recommendations for Secure Use of Transport Layer Security (TLS) and Datagram Transport Layer Security (DTLS). https://www.rfc-editor.org/rfc/rfc9325
- **RFC 6960** — X.509 Internet Public Key Infrastructure Online Certificate Status Protocol (OCSP). https://www.rfc-editor.org/rfc/rfc6960
- **RFC 8555** — Automatic Certificate Management Environment (ACME). https://www.rfc-editor.org/rfc/rfc8555
- **RFC 6749** — The OAuth 2.0 Authorization Framework. https://www.rfc-editor.org/rfc/rfc6749
- **RFC 6750** — The OAuth 2.0 Authorization Framework: Bearer Token Usage. https://www.rfc-editor.org/rfc/rfc6750
- **RFC 7636** — Proof Key for Code Exchange by OAuth Public Clients (PKCE). https://www.rfc-editor.org/rfc/rfc7636
- **RFC 7519** — JSON Web Token (JWT). https://www.rfc-editor.org/rfc/rfc7519
- **RFC 7515 / 7516 / 7517** — JSON Web Signature (JWS), JSON Web Encryption (JWE), JSON Web Key (JWK). https://www.rfc-editor.org/rfc/rfc7515 · https://www.rfc-editor.org/rfc/rfc7516 · https://www.rfc-editor.org/rfc/rfc7517
- **RFC 9068** — JSON Web Token (JWT) Profile for OAuth 2.0 Access Tokens. https://www.rfc-editor.org/rfc/rfc9068
- **RFC 9449** — OAuth 2.0 Demonstrating Proof of Possession (DPoP). https://www.rfc-editor.org/rfc/rfc9449
- **RFC 8705** — OAuth 2.0 Mutual-TLS Client Authentication and Certificate-Bound Access Tokens. https://www.rfc-editor.org/rfc/rfc8705
- **RFC 8693** — OAuth 2.0 Token Exchange. https://www.rfc-editor.org/rfc/rfc8693
- **RFC 8414** — OAuth 2.0 Authorization Server Metadata. https://www.rfc-editor.org/rfc/rfc8414
- **OAuth 2.1** (draft en cours) — https://datatracker.ietf.org/doc/draft-ietf-oauth-v2-1/
- **OpenID Connect Core 1.0** — https://openid.net/specs/openid-connect-core-1_0.html
- **OpenID Connect Discovery 1.0** — https://openid.net/specs/openid-connect-discovery-1_0.html
- **OpenID Connect Federation 1.0** — https://openid.net/specs/openid-connect-federation-1_0.html
- **FAPI 2.0 Security Profile** — https://openid.net/specs/fapi-2_0-security-profile.html

## C.2 NIST et référentiels cryptographiques

- **NIST SP 800-57 Part 1 Rev. 5** — Recommendation for Key Management: General. https://csrc.nist.gov/pubs/sp/800/57/pt1/r5/final
- **NIST SP 800-63-4** — Digital Identity Guidelines (et volumes 63A, 63B, 63C). https://pages.nist.gov/800-63-4/
- **NIST SP 800-61 Rev. 3** — Incident Response Recommendations and Considerations for Cybersecurity Risk Management. https://csrc.nist.gov/pubs/sp/800/61/r3/final
- **NIST SP 800-207** — Zero Trust Architecture. https://csrc.nist.gov/pubs/sp/800/207/final
- **NIST SP 800-190** — Application Container Security Guide. https://csrc.nist.gov/pubs/sp/800/190/final
- **FIPS 140-3** — Security Requirements for Cryptographic Modules. https://csrc.nist.gov/pubs/fips/140-3/final
- **FIPS 203 / 204 / 205** — ML-KEM, ML-DSA, SLH-DSA (cryptographie post-quantique). https://csrc.nist.gov/pubs/fips/203/final · https://csrc.nist.gov/pubs/fips/204/final · https://csrc.nist.gov/pubs/fips/205/final
- **NIST NCCoE** — guides sur SP 1800 (PKI, identité, zero trust) : https://www.nccoe.nist.gov/
- **CA/Browser Forum** — Baseline Requirements for the Issuance and Management of Publicly-Trusted TLS Server Certificates. https://cabforum.org/working-groups/server/baseline-requirements/
- **OWASP Cryptographic Storage Cheat Sheet** — https://cheatsheetseries.owasp.org/cheatsheets/Cryptographic_Storage_Cheat_Sheet.html
- **OWASP Secrets Management Cheat Sheet** — https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html

## C.3 Identité de charge, SPIFFE et SPIRE

- **SPIFFE** — https://spiffe.io/
- **SPIRE Documentation** — https://spiffe.io/docs/latest/spire-about/
- **SPIFFE Workload API** — https://github.com/spiffe/spiffe/blob/main/standards/SPIFFE_Workload_API.md
- **SPIFFE ID / SVID specifications** — https://github.com/spiffe/spiffe/tree/main/standards
- **Kubernetes — Authenticating** (OIDC, ServiceAccount tokens, structured authentication) — https://kubernetes.io/docs/reference/access-authn-authz/authentication/
- **Kubernetes — Managing Service Accounts** — https://kubernetes.io/docs/reference/access-authn-authz/service-accounts-admin/
- **Kubernetes — Projected Volumes / ServiceAccount tokens** — https://kubernetes.io/docs/tasks/configure-pod-container/configure-service-account/
- **cert-manager Documentation** — https://cert-manager.io/docs/
- **Vault Agent / Kubernetes auth** — https://developer.hashicorp.com/vault/docs/auth/kubernetes
- **OpenBao Documentation** — https://openbao.org/docs/

## C.4 Outils et documentations officielles

- **OpenSSL Documentation** (ver, x509, ca, s_client, s_server, req, crl) — https://docs.openssl.org/
- **HashiCorp Vault Documentation** — https://developer.hashicorp.com/vault/docs
- **OpenBao Documentation** — https://openbao.org/docs/
- **Keycloak Documentation** — https://www.keycloak.org/documentation
- **Keycloak Admin REST API** — https://www.keycloak.org/docs-api/latest/rest-api/index.html
- **Keycloak — Securing Applications and Services** — https://www.keycloak.org/guides#securing-apps
- **SPIRE Documentation** — https://spiffe.io/docs/latest/
- **SoftHSM2** — https://github.com/opendnssec/SoftHSMv2
- **OpenSC / pkcs11-tool** — https://github.com/OpenSC/OpenSC
- **PyJWT Documentation** — https://pyjwt.readthedocs.io/
- **cryptography (Python) Documentation** — https://cryptography.io/en/latest/
- **Open Policy Agent / Kyverno** — https://www.openpolicyagent.org/docs/latest/ · https://kyverno.io/docs/
- **Trivy / Gitleaks / detect-secrets** — exemples d'outils de scan de secrets et vulnérabilités : https://github.com/aquasecurity/trivy · https://github.com/gitleaks/gitleaks · https://github.com/Yelp/detect-secrets

## C.5 Réglementation, normes de management et résilience

- **Règlement (UE) 2022/2554 (DORA)** — Digital Operational Resilience Act. https://eur-lex.europa.eu/eli/reg/2022/2554/oj
- **Directive (UE) 2022/2555 (NIS2)** — https://eur-lex.europa.eu/eli/dir/2022/2555/oj
- **ISO/IEC 27001:2022** — Information security management systems — Requirements. https://www.iso.org/standard/27001
- **ISO/IEC 27002:2022** — Information security controls. https://www.iso.org/standard/27001 (portail ISO ; version 27002 : https://www.iso.org/standard/75652.html)
- **ISO/IEC 27035** — Information security incident management (séries 27035-1 et suivantes). https://www.iso.org/committee/45306.html
- **ISO 22301** — Business continuity management systems. https://www.iso.org/committee/5243642.html
- **PCI DSS v4.x** — si des données de cartes sont dans le périmètre. https://www.pcisecuritystandards.org/
- **ANSSI** — guides d'hygiène numérique, TLS, nomadisme, administration sécurisée. https://cyber.gouv.fr/
- **ENISA** — Threat Landscape, incident reporting, cloud security. https://www.enisa.europa.eu/
- **FFIEC / SEC / régulateurs financiers locaux** — vérifier les exigences de cybersécurité et de notification applicables à votre entité et juridiction.

## C.6 Ouvrages et lectures recommandées

- Ivan Ristić, *Bulletproof TLS and PKI* (Feisty Duck, éditions successives) — TLS, PKI et exploitation en pratique.
- Niels Ferguson, Bruce Schneier, Tadayoshi Kohno, *Cryptography Engineering* — fondations cryptographiques et pièges d'implémentation.
- Justin Richer, Antonio Sanso, *OAuth 2 in Action* (Manning) — flux OAuth et OIDC, à compléter par les spécifications récentes.
- Yvonne Wilson, Abhishek Hingnikar, *Solving Identity Management in Modern Applications* (Apress) — OAuth, OIDC, SAML, cycle de vie.
- Evan Gilman, Doug Barth, *Zero Trust Networks* (O'Reilly) — principes d'architecture zero trust.
- Ross Anderson, *Security Engineering* (Wiley, 3e édition) — vision systémique, menaces et compromis.

## C.7 Comment utiliser ces sources

1. Pour une décision de configuration, consultez d'abord la documentation officielle de la version déployée et testez la commande (`--help`, `version`) : les options évoluent.
2. Pour une décision de sécurité, remontez à la spécification ou à la norme, puis vérifiez comment votre outil l'implémente et quels sont ses écarts documentés.
3. Pour une obligation réglementaire, lisez le texte et les standards techniques associés (RTS/ITS pour DORA), puis validez avec la conformité et le juridique : ce cours donne des principes d'ingénierie, pas un avis juridique.
4. Datez vos références et notez les versions dans vos ADR et politiques ; une documentation non datée devient rapidement trompeuse.

# Annexe D — Aide-mémoire des commandes

Cet aide-mémoire regroupe les commandes utilisées dans le cours. Les chemins, noms de fichiers et options varient selon les versions et les systèmes : vérifiez avec `--help` ou `--version` avant de copier en production. Sauf mention contraire, les exemples sont destinés à un laboratoire local et ne contiennent aucun secret réel.

## D.1 OpenSSL — certificats, TLS, mTLS, révocation

```bash
# Versions et aide
openssl version -a
openssl verify -help | head
openssl s_client -help 2>&1 | grep -i crl
openssl ca -help 2>&1 | head

# Clé privée et CSR
openssl genrsa -out server.key 2048
openssl req -new -key server.key -out server.csr \
  -subj "/CN=api.lab.internal/O=HedgeFund Lab"
openssl req -in server.csr -noout -text

# Signature par une CA (avec extensions)
openssl x509 -req -in server.csr -CA intermediate.crt -CAkey intermediate.key \
  -CAcreateserial -out server.crt -days 30 -sha256 \
  -extfile server.ext
# server.ext contient par exemple :
# basicConstraints=CA:FALSE
# keyUsage=digitalSignature,keyEncipherment
# extendedKeyUsage=serverAuth
# subjectAltName=DNS:api.lab.internal,IP:127.0.0.1

# Inspection
openssl x509 -in server.crt -noout -subject -issuer -dates -serial -fingerprint -sha256
openssl x509 -in server.crt -noout -text | grep -A3 -E 'Subject Alternative|Extended Key|Basic Constraints'
openssl x509 -in server.crt -noout -checkend 2592000   # expire-t-il dans moins de 30 jours ?
openssl x509 -in server.crt -noout -pubkey | openssl pkey -pubin -noout -text | head

# Vérification de chaîne
openssl verify -CAfile root.crt -untrusted intermediate.crt server.crt
openssl verify -CAfile root.crt -untrusted intermediate.crt -crl_check \
  -CRLfile intermediate.crl server.crt

# Test TLS serveur
openssl s_client -connect api.lab.internal:443 -servername api.lab.internal \
  -CAfile root.crt -verify_return_error </dev/null
openssl s_client -connect api.lab.internal:443 -servername api.lab.internal \
  -showcerts </dev/null 2>/dev/null | openssl x509 -noout -subject -issuer -dates -fingerprint -sha256

# Serveur et client mTLS de test
openssl s_server -accept 8443 -cert server.crt -key server.key \
  -CAfile root.crt -Verify 3 -www
openssl s_client -connect 127.0.0.1:8443 -CAfile root.crt \
  -cert client.crt -key client.key -verify_return_error </dev/null

# Révocation par CRL (CA avec base de données index.txt)
openssl ca -config intermediate/ca.cnf -revoke client.crt
openssl ca -config intermediate/ca.cnf -gencrl -out intermediate/intermediate.crl
openssl crl -in intermediate/intermediate.crl -noout -text | head -20
openssl verify -CAfile root.crt -untrusted intermediate.crt \
  -crl_check -CRLfile intermediate/intermediate.crl client.crt
```

**Note versions** : pour la vérification hors ligne, `openssl verify` utilise `-CRLfile`. Pour `s_server`/`s_client`, les options CRL peuvent s'appeler `-CRL <fichier>` et `-crl_check` selon la version (OpenSSL 3.0.2 notamment) ; vérifiez `openssl s_client -help | grep -i crl` et adaptez. Ne désactivez jamais la vérification pour « faire passer » un test.

## D.2 Vault / OpenBao — secrets, politiques, Transit, PKI

```bash
export VAULT_ADDR=http://127.0.0.1:8200
export BAO_ADDR=http://127.0.0.1:8200
# Exportez VAULT_TOKEN ou BAO_TOKEN uniquement dans un shell de lab.

vault version            # ou : bao version
vault status             # scellé/non scellé, mode, stockage
vault operator init      # production : génère clés de descellement et root token
vault operator unseal    # saisir une part de clé de descellement
vault login              # ou export VAULT_TOKEN=...

# Moteurs et audit
vault secrets list
vault auth list
vault audit list
vault audit enable file file_path=/var/log/vault/audit.log

# KV v2
vault kv put secret/app/config password='...' user='app'
vault kv get secret/app/config
vault kv metadata get secret/app/config
vault kv get -version=1 secret/app/config
vault kv delete secret/app/config
vault kv undelete -versions=1 secret/app/config
vault kv destroy -versions=1 secret/app/config

# Politique et jetons
vault policy list
vault policy write app-read - < app-read.hcl
vault policy read app-read
vault token create -policy=app-read -ttl=30m -field=token
vault token lookup
vault token revoke "$TOKEN"
vault token renew -increment=30m "$TOKEN"

# AppRole
vault auth enable approle
vault write auth/approle/role/app ReadOnlySecretID=false secret_id_ttl=10m token_ttl=30m token_max_ttl=1h
ROLE_ID=$(vault read -field=role_id auth/approle/role/app/role-id)
SECRET_ID=$(vault write -f -field=secret_id auth/approle/role/app/secret-id)
vault write auth/approle/login role_id="$ROLE_ID" secret_id="$SECRET_ID"

# Secrets dynamiques et leases
vault secrets enable database
vault read database/creds/app-read
vault lease renew "$LEASE_ID"
vault lease revoke "$LEASE_ID"

# Transit
vault secrets enable transit
vault write -f transit/keys/positions type=aes256-gcm96
vault read transit/keys/positions
CT=$(vault write -field=ciphertext transit/encrypt/positions plaintext="$(printf 'secret' | base64)")
vault write -field=plaintext transit/decrypt/positions ciphertext="$CT" | base64 -d
vault write -f transit/keys/positions/rotate
vault write -field=ciphertext transit/rewrap/positions ciphertext="$CT"

# PKI
vault secrets enable pki
vault secrets tune -max-lease-ttl=72h pki
vault write -field=certificate pki/root/generate/internal \
  common_name='Lab Root CA' ttl=72h > pki-ca.pem
vault write pki/roles/workload \
  allowed_domains='lab.internal' allow_any_name=false \
  allowed_uri_sans='spiffe://lab.internal/ns/trading/sa/payments' \
  enforce_hostnames=false server_flag=true client_flag=true ttl=1h max_ttl=24h
vault write -format=json pki/issue/workload \
  common_name='payments.lab.internal' \
  uri_sans='spiffe://lab.internal/ns/trading/sa/payments' ttl=1h > issued.json
jq -r '.data.certificate' issued.json > client.crt
jq -r '.data.private_key' issued.json > client.key
jq -r '.data.issuing_ca' issued.json > ca.pem
vault list pki/certs
vault write pki/revoke serial_number='<serial>'
```

**Notes** : `vault` et `bao` sont largement compatibles mais certaines commandes, champs et modules diffèrent ; vérifiez la version. Les sorties JSON de PKI/Transit contiennent des champs variables (`issuing_ca`, `ca_chain`, `serial_number`, versions de clé). Pour un jeton racine, ne l'utilisez qu'en lab ou pour une opération de secours encadrée.

## D.3 SPIRE / SPIFFE

```bash
spire-server -version
spire-agent -version

# Démarrage local (fichiers de config fournis dans le TP 3)
spire-server run -config config/server.conf > server.log 2>&1 &
spire-agent run -config config/agent.conf -joinToken "$TOKEN" > agent.log 2>&1 &

# Bundle et agents
spire-server bundle show -format pem > bundle.crt
spire-server agent list
spire-server agent evict -spiffeID "$AGENT_ID"
TOKEN=$(spire-server token generate -ttl 600 | awk '/Token:/{print $2}')

# Entrées de charge
spire-server entry create \
  -parentID "$AGENT_ID" \
  -spiffeID "spiffe://example.org/workload/payments" \
  -selector "unix:uid:$(id -u)" \
  -x509SVIDTTL 3600 -jwtSVIDTTL 300
spire-server entry show
spire-server entry update -entryID "$ENTRY_ID" ...
spire-server entry delete -entryID "$ENTRY_ID"

# Côté charge : récupérer les SVID
spire-agent api fetch x509 -write ./x509
# produit x509/svid.0.pem, x509/svid.0.key, x509/bundle.0.pem
spire-agent api fetch jwt -audience payments.lab.internal > jwt.txt
spire-agent api validate jwt -audience payments.lab.internal -svid "$(cat jwt.txt)"
spire-agent api fetch jwt -audience evil.lab.internal -spiffeID spiffe://example.org/workload/other
```

**Notes** : `spire-agent api fetch jwt` n'a pas d'option `-write` dans les versions courantes ; redirigez la sortie. `spire-agent api fetch x509 -write DIR` écrit `svid.0.pem`, `svid.0.key` et `bundle.0.pem` (vérifiez le nom exact dans votre version). Un SVID déjà émis reste valide jusqu'à son expiration même après suppression de l'entrée : utilisez des TTL courts et testez la révocation.

## D.4 Keycloak, OIDC et validation JWT

```bash
# Keycloak en conteneur (développement uniquement)
docker run --name keycloak-lab -d -p 8080:8080 \
  -e KC_BOOTSTRAP_ADMIN_USERNAME=admin \
  -e KC_BOOTSTRAP_ADMIN_PASSWORD='Admin-Lab-Password-1' \
  quay.io/keycloak/keycloak:26.4 start-dev

# Découverte OIDC
curl -sS http://localhost:8080/realms/lab/.well-known/openid-configuration | jq
curl -sS http://localhost:8080/realms/lab/protocol/openid-connect/certs | jq '.keys[] | {kid, alg, use, kty}'
```

```bash
# kcadm dans le conteneur
kc() { docker exec keycloak-lab /opt/keycloak/bin/kcadm.sh "$@"; }
kc config credentials --server http://localhost:8080 --realm master \
  --user admin --password 'Admin-Lab-Password-1'
kc create realms -s realm=lab -s enabled=true
kc create clients -r lab -s clientId=app -s enabled=true -s publicClient=true \
  -s standardFlowEnabled=true -s directAccessGrantsEnabled=false \
  -s 'redirectUris=["http://localhost:8081/callback"]' \
  -s 'attributes={"pkce.code.challenge.method":"S256"}'
kc create users -r lab -s username=alice -s enabled=true -s email=alice@example.org
kc set-password -r lab --username alice --new-password 'Alice-Lab-Password-1'
CLIENT_UUID=$(kc get clients -r lab -q clientId=app --fields id | jq -r '.[0].id')
kc create "clients/$CLIENT_UUID/protocol-mappers/models" -r lab \
  -s name=aud-api -s protocol=openid-connect -s protocolMapper=oidc-audience-mapper \
  -s 'config={"included.client.audience":"api","access.token.claim":"true","id.token.claim":"false"}'
kc get clients -r lab -q clientId=app
```

```bash
# PKCE et échange de code (shell)
VERIFIER=$(openssl rand 64 | base64 -w0 | tr '+/' '-_' | tr -d '=')
CHALLENGE=$(printf '%s' "$VERIFIER" | openssl dgst -sha256 -binary | openssl base64 -A | tr '+/' '-_' | tr -d '=')
STATE=$(openssl rand -hex 16); NONCE=$(openssl rand -hex 16)
# Ouvrir l'URL d'autorisation avec client_id, redirect_uri, scope, state, nonce,
# code_challenge=$CHALLENGE, code_challenge_method=S256 ; récupérer le code.
curl -sS -X POST http://localhost:8080/realms/lab/protocol/openid-connect/token \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  --data-urlencode grant_type=authorization_code \
  --data-urlencode code="$CODE" \
  --data-urlencode redirect_uri='http://localhost:8081/callback' \
  --data-urlencode client_id=app \
  --data-urlencode code_verifier="$VERIFIER" -o tokens.json
jq -r .access_token tokens.json > access.jwt
jq -r .id_token tokens.json > id.jwt
```

```python
# Validation minimale avec PyJWT (adapter issuer/audience)
import jwt
from jwt import PyJWKClient
issuer = "http://localhost:8080/realms/lab"
token = open("access.jwt").read().strip()
jwks = PyJWKClient(issuer + "/protocol/openid-connect/certs")
key = jwks.get_signing_key_from_jwt(token).key
claims = jwt.decode(
    token, key, algorithms=["RS256"], audience="api", issuer=issuer,
    leeway=30, options={"require": ["iss", "aud", "exp", "iat", "sub"]},
)
print(claims)
```

```bash
# Décoder un JWT SANS vérifier (diagnostic uniquement ; jamais pour autoriser)
python3 - <<'PY'
import base64, json, sys
for part in open("access.jwt").read().strip().split(".")[:2]:
    pad = "=" * (-len(part) % 4)
    print(json.dumps(json.loads(base64.urlsafe_b64decode(part + pad)), indent=2))
PY
```

**Notes** : les URL de realm, les noms de clients et les durées varient selon votre configuration. Vérifiez toujours `aud`, `iss`, `exp` et l'algorithme. Un jeton décodé sans vérification n'est pas un jeton validé. Pour un mauvais `kid`, rafraîchissez le JWKS avec parcimonie ; ne désactivez jamais la vérification de signature.

## D.5 KMS, HSM et SoftHSM

```bash
# SoftHSM2 (chemins variables : localiser le module)
softhsm2-util --version
find /usr -name 'libsofthsm2.so' 2>/dev/null
softhsm2-util --init-token --slot 0 --label tp6 --pin 1234 --so-pin 5678
softhsm2-util --show-slots

MODULE=/usr/lib/x86_64-linux-gnu/softhsm/libsofthsm2.so
pkcs11-tool --module "$MODULE" --list-slots
pkcs11-tool --module "$MODULE" --login --pin 1234 \
  --keygen --key-type AES:32 --label kek-lab --id 01
pkcs11-tool --module "$MODULE" --login --pin 1234 --list-objects
pkcs11-tool --module "$MODULE" --login --pin 1234 \
  --encrypt --mechanism AES-GCM --id 01 --input-file plain.bin --output-file cipher.bin
```

```bash
# Enveloppe KEK/DEK côté application (principe, à adapter)
openssl rand 32 > dek.bin
BASE64_DEK=$(base64 -w0 dek.bin)
CT=$(vault write -field=ciphertext transit/encrypt/positions plaintext="$BASE64_DEK")
vault write -field=plaintext transit/decrypt/positions ciphertext="$CT" | base64 -d > dek.out
cmp dek.bin dek.out && echo "DEK identique"
shred -u dek.bin dek.out
```

**Notes** : SoftHSM simule PKCS#11 mais n'offre pas la protection physique d'un HSM. Les clés non extractibles ne peuvent pas être exportées en clair ; les sauvegardes/restaurations doivent être testées avec le quorum et la procédure prévus.

## D.6 Kubernetes, cert-manager et vérifications

```bash
# Identité humaine OIDC (kubeconfig configuré avec un jeton OIDC)
kubectl auth whoami
kubectl auth can-i list pods --namespace trading

# Certificat TLS et Secrets
kubectl create secret tls api-tls --cert=api.crt --key=api.key
kubectl get secret api-tls -o jsonpath='{.data.tls\.crt}' | base64 -d \
  | openssl x509 -noout -subject -issuer -dates
kubectl get pods --show-labels
kubectl rollout restart deployment/pricing-api
kubectl rollout status deployment/pricing-api

# Cert-manager (vérifier les émetteurs et certificats)
kubectl get clusterissuers,issuers,certificates,certificaterequests -A
kubectl describe certificate pricing-api -n trading
kubectl get certificate pricing-api -n trading -o jsonpath='{.status.conditions}'
```

Exemple de `Certificate` cert-manager :

```yaml
apiVersion: cert-manager.io/v1
kind: Certificate
metadata:
  name: pricing-api
  namespace: trading
spec:
  secretName: pricing-api-tls
  duration: 24h
  renewBefore: 6h
  dnsNames:
  - pricing-api.trading.svc
  - pricing-api.hedgefund.internal
  issuerRef:
    name: internal-ca
    kind: ClusterIssuer
```

**Notes** : les noms de ressources et la syntaxe varient selon les versions. Un `Secret` Kubernetes n'est pas chiffré par défaut dans etcd : activez le chiffrement au repos et limitez les droits `get/list/watch` sur les secrets. Les ServiceAccount tokens projetés servent l'identité de charge ; ne montez pas de jetons OIDC humains dans les pods.

## D.7 Diagnostics et nettoyage

```bash
# Processus et ports de lab
pgrep -a spire
ss -ltnp | grep -E ':(8200|8210|8080|8443|8444|8443)\b'

# Logs conteneurs
docker logs --tail 50 keycloak-lab
docker logs --tail 50 openbao-tp6

# Vérifier un certificat et son expiration
openssl s_client -connect 127.0.0.1:8443 -servername pricing-api.hedgefund.lab \
  -CAfile pki-ca.pem -cert gateway.crt -key gateway.key -verify_return_error </dev/null

# Nettoyage des conteneurs et fichiers de lab
docker rm -f keycloak-lab keycloak-tp5 keycloak-tp6 openbao-tp4 openbao-tp6
rm -rf .venv-tp5 .venv-tp6 tokens.json access.jwt id.jwt api.log
```

> **Règle d'or** : une commande de diagnostic ne doit jamais afficher un secret en clair dans un terminal partagé, un journal CI ou un ticket. Utilisez des fichiers à permissions restreintes (`chmod 600`), des variables locales et des sorties expurgées (`jq` sur des champs choisis).

# Annexe E — Corrigés des TP et de l'examen

Cette annexe fournit les résultats attendus, les points de contrôle et les corrigés détaillés. Les sorties exactes peuvent varier selon les versions de logiciels et les noms d'utilisateurs ; ce qui compte est le comportement de sécurité démontré. Les corrigés d'examen proposent une réponse complète ; toute réponse équivalente correctement justifiée doit être acceptée.

## E.1 TP 1 — CA locale, certificats, mTLS et révocation

### Résultats attendus par étape

| Étape | Résultat attendu | Point de contrôle |
|---|---|---|
| 1. Racine | `root/root.crt` auto-signé, `CA:TRUE`, `pathlen:0` ou contrainte adaptée, `keyUsage` incluant `keyCertSign, cRLSign`. | `openssl x509 -in root/root.crt -noout -text` montre `CA:TRUE` et les usages. La clé racine reste hors ligne. |
| 2. Intermédiaire | CSR signé par la racine avec `basicConstraints=critical,CA:TRUE,pathlen:0` et `keyUsage=critical,keyCertSign,cRLSign`. | `openssl verify -CAfile root/root.crt intermediate/intermediate.crt` retourne `OK`. L'intermédiaire est envoyé par le serveur avec le certificat feuille. |
| 3. Serveur | Certificat serveur signé par l'intermédiaire, `CA:FALSE`, EKU `serverAuth`, SAN `DNS:payments.lab.internal` (et éventuellement IP). | `openssl x509 -ext subjectAltName` affiche le SAN ; `openssl verify -CAfile root/root.crt -untrusted intermediate/intermediate.crt server/server.crt` retourne `OK`. |
| 4. Client | Certificat client signé via `openssl ca` avec `clientAuth`, sujet `alice.payments.lab.internal` ; base `index.txt` mise à jour, numéro de série `1000`. | `openssl x509 -in client/alice.crt -noout -subject -issuer -ext extendedKeyUsage` ; `openssl verify ... client/alice.crt` OK. |
| 5. Vérifications | Chaîne OK avec racine + intermédiaire ; échec si l'intermédiaire est omis (`unable to get local issuer certificate`), si le nom vérifié diffère (`Hostname mismatch`), si le certificat est expiré ou si le SAN manque. | Les tests positifs et négatifs produisent les codes attendus. |
| 6. mTLS | `s_server` avec `-Verify` et `s_client` avec `-cert/-key` : `Verify return code: 0 (ok)`, sujet client visible côté serveur. Sans certificat client, le handshake échoue (`peer did not return a certificate` ou alerte). | Le serveur ne doit pas accepter un client anonyme. |
| 7. Révocation | `openssl ca -revoke` incremente la CRL et passe le certificat en `R`. `openssl verify -crl_check -CRLfile intermediate/intermediate.crl` retourne `error 23 ... certificate revoked`. | Après relance de `s_server` avec `-CRL ... -crl_check`, le client révoqué est refusé. |

### Points de vigilance du corrigé

- **Ordre de la chaîne** : le fichier envoyé par le serveur doit contenir feuille puis intermédiaire (racine optionnelle mais utile pour diagnostic). `openssl verify` hors ligne exige `-untrusted intermediate.crt` si l'intermédiaire n'est pas dans le fichier de confiance.
- **SAN vs CN** : un certificat avec seulement `CN=payments.lab.internal` peut être refusé par les clients modernes ; le SAN est obligatoire. Le nom testé doit correspondre exactement (DNS, IP, `localhost`).
- **Usages** : un certificat serveur sans `serverAuth` ou un certificat client sans `clientAuth` échoue selon le client ; ne mettez pas `CA:TRUE` sur une feuille.
- **CRL** : la CRL doit être signée par l'émetteur du certificat révoqué et à jour. Une CRL expirée ou un contrôle non activé ne révoque rien. Selon la version d'OpenSSL, `s_server`/`s_client` attendent `-CRL <fichier> -crl_check` ; `openssl verify` utilise `-CRLfile`. Vérifiez l'aide de votre version.
- **Erreurs fréquentes** : `openssl ca` échoue si `index.txt`, `serial` ou `crlnumber` manquent ou si le CSR a déjà été signé (`TXT_DB error number 2`). Vérifiez la section `[ca]` et `default_ca` du fichier de config.

### Nettoyage et preuve

`docker` n'est pas requis pour ce TP ; supprimez le répertoire de travail (`rm -rf ~/lab-identites-pki/tp1`) à la fin. Conservez éventuellement les sorties expurgées des tests négatifs pour votre portfolio, jamais les clés privées.

## E.2 TP 2 — Vault en lab : KV v2, AppRole, Transit, PKI, audit, scellement

### Résultats attendus par étape

| Étape | Résultat attendu | Point de contrôle |
|---|---|---|
| 1. Démarrage | Conteneur `vault-tp2` en cours d'exécution, `Initialized false`, `Sealed true`. | `docker ps`, `vault_tp2 status` (code de sortie 2 possible quand scellé). |
| 2. Initialisation | `operator init` produit 3 parts de descellement (seuil 2), `init.json` en `chmod 600`. Après 2 parts : `Sealed false`. | `status` affiche `Seal Type shamir`, `Threshold 2`, `Shares 3`. Le root token n'est utilisé que pour l'administration. |
| 3. KV et politiques | `kv/payments/db` et `kv/treasury/fx` créés ; `payments-read` donne `read` sur `kv/data/payments/*` et les métadonnées associées ; `payments-transit` donne `update` sur `transit/encrypt/payments` et `transit/decrypt/payments`. | `kv get` du root OK ; `policy list` montre `default`, `payments-read`, `payments-transit`. |
| 4. AppRole | Rôle `payments-role` avec politiques `payments-read,payments-transit`, TTL 15 min, `secret_id` à usage unique. Login sans root token. | `token lookup` du jeton applicatif montre les politiques et un TTL cohérent. Un second login avec le même `secret_id` échoue (`invalid secret id`). |
| 5. Accès et refus | Avec le jeton applicatif : lecture `kv/payments/db` OK ; lecture `kv/treasury/fx` → 403 ; écriture sur `kv/payments/db` → 403. | Les erreurs sont `Code: 403` / `permission denied`. |
| 5 bis. Transit | Chiffrement avec jeton applicatif → `vault:v1:...` ; déchiffrement restitue `card=4111111111111111`. `transit/keys/payments/rotate` avec jeton applicatif → 403. Rotation root → nouveau chiffrement en `vault:v2:` ; l'ancien ciphertext reste déchiffrable. | Vérifier les préfixes de version ; ne jamais utiliser le root token pour les tests applicatifs. |
| 5 ter. PKI | Certificat `api.payments.lab.internal` émis pour 15 min, SAN présent, signé par `Lab Vault Root CA`, vérifié par `openssl verify`. | `openssl x509 -dates -ext subjectAltName` ; `pki-issue.json` supprimé après usage car il contient la clé privée. |
| 6. Audit | `audit list` montre le device fichier ; le journal contient la requête refusée sur `kv/data/treasury/fx` avec `permission denied` et les politiques. Les jetons sont des HMAC. | `jq` filtre sur le chemin API exact (`kv/data/...`, pas `kv/...`). |
| 7. Scellement | `operator seal` → `Sealed true` ; toute lecture avec jeton applicatif échoue (503). Deux parts de descellement → `Sealed false` ; lecture OK. | Le jeton applicatif peut expirer après 15 min : refaire un login AppRole si nécessaire. |

### Points de vigilance du corrigé

- Les politiques Vault visent les chemins **API** (`kv/data/...`, `kv/metadata/...`), pas les chemins CLI `kv/...`.
- `transit/encrypt` et `transit/decrypt` exigent `update`, pas `read` ; `transit/keys/.../rotate` exige `update` sur le chemin de rotation.
- Le root token ne doit pas rester exporté dans le shell pendant les tests applicatifs : `VAULT_TOKEN="$APP_TOKEN"` ou `VAULT_TOKEN= vault_tp2 ...`.
- `init.json` contient les parts de descellement et le root token : en production, ne jamais les stocker ensemble. Ici, c'est un artefact de lab à supprimer.
- Le device d'audit doit être activé avant les opérations à prouver ; un audit activé après coup ne contient pas le passé.
- Erreurs fréquentes : `VAULT_TOKEN` root encore défini, `secret_id` rejoué, volume `data` réutilisé d'un ancien TP, ou attente d'un `404` au lieu d'un `403` pour un refus de politique.

## E.3 TP 3 — SPIRE local : entrées, SVID, refus et rotation

### Résultats attendus par étape

| Étape | Résultat attendu | Point de contrôle |
|---|---|---|
| 1. Binaires | `spire-server -version` et `spire-agent -version` répondent ; répertoires de config et sockets propres. | Aucun autre processus SPIRE (`pgrep -a spire`) ; ports/sockets libres. |
| 2. Serveur | Socket serveur créé, `spire-server bundle show -format pem > bundle.crt` produit un certificat PEM. | `bundle.crt` est un certificat valide de trust domain `example.org` (ou celui de votre config). |
| 3. Agent | Join token généré, agent attesté, socket agent créé, `spire-server agent list` montre l'agent. | `AGENT_ID` récupéré dynamiquement depuis `agent list` ; ne pas coder en dur l'identifiant du join token. |
| 4. Entrée | Entrée créée avec `-parentID "$AGENT_ID"`, `-spiffeID spiffe://example.org/workload/payments`, sélecteur UID, TTL X.509 3600 s, JWT 300 s. | `spire-server entry show` affiche l'entrée et les sélecteurs. |
| 4 bis. SVID X.509 | `spire-agent api fetch x509 -write ./x509` crée `svid.0.pem`, `svid.0.key`, `bundle.0.pem` ; le SAN URI du certificat est le SPIFFE ID attendu. | `openssl x509 -in x509/svid.0.pem -noout -ext subjectAltName` ; vérification avec `bundle.0.pem`. |
| 5. JWT-SVID | `spire-agent api fetch jwt -audience payments.lab.internal` retourne un JWT ; `spire-agent api validate jwt` avec la bonne audience réussit. | Test négatif : audience `evil.lab.internal` échoue ; demande pour une autre identité (`-spiffeID .../other`) refusée. |
| 6. Rotation | Un second `fetch x509` après le TTL ou attente montre un nouveau certificat (empreinte/numéro de série différent). Éviction de l'agent : plus de nouveaux SVID, mais les SVID déjà émis restent valides jusqu'à leur expiration. | Comparer les empreintes avant/après ; l'éviction ne révoque pas instantanément les SVID émis, d'où l'importance des TTL courts. |
| 7. Cloud | Exercice guidé : comparer avec un token ServiceAccount projeté / Workload Identity (audience, durée, fédération). | Réponse structurée, pas de commande cloud obligatoire. |

### Points de vigilance du corrigé

- Un sélecteur trop large (`unix:uid:0`) donne l'identité à tous les processus root ; utilisez au moins deux sélecteurs discriminants et vérifiez les entrées.
- `api fetch jwt` n'a pas d'option `-write` dans les versions courantes : redirigez vers un fichier. Les noms de fichiers X.509 générés sont `svid.0.pem`, `svid.0.key`, `bundle.0.pem`.
- Un JWT-SVID sans audience ou avec une mauvaise audience doit être refusé ; l'audience est le contrôle central.
- La révocation SPIRE repose sur la suppression d'entrée, l'éviction d'agent, la rotation de CA et les TTL courts ; il n'y a pas de CRL globale par défaut. Ne promettez pas une révocation instantanée des SVID déjà émis.
- Erreurs fréquentes : agent non attesté (join token expiré, config serveur/agent incohérente), socket déjà utilisé, `parentID` incorrect, sélecteur UID ne correspondant pas à l'utilisateur qui lance `spire-agent api fetch`.

### Nettoyage

Arrêter les processus SPIRE (`kill` des PID lancés en arrière-plan), supprimer `/tmp/spire-server` et `/tmp/spire-agent` ainsi que les répertoires de lab. Vérifier qu'aucun processus ne subsiste.

## E.4 TP 4 — Enveloppe KEK/DEK avec OpenBao Transit et SoftHSM2

### Résultats attendus par étape

| Étape | Résultat attendu | Point de contrôle |
|---|---|---|
| 1. OpenBao | Conteneur `openbao-tp4` en mode dev, `bao version` répond, Transit activé, clé `envelope` AES-256-GCM version 1. | `bao read transit/keys/envelope` affiche `type: aes256-gcm96`, `latest_version: 1`. |
| 2. Politiques | `envelope-encrypt` autorise uniquement `transit/encrypt/envelope` ; `envelope-decrypt` uniquement `transit/decrypt/envelope` ; jetons distincts TTL 30 min. | `bao policy read` ; jetons non affichés et `tokens.txt` en `chmod 600`. |
| 3. Enveloppe | DEK AES 256 bits générée localement, données chiffrées en AES-256-GCM avec AAD, DEK enveloppée par Transit (`vault:v1:...`/`bao:v1:...`), `dek.bin` détruit (`shred -u`), données + DEK enveloppée + nonce + AAD stockées dans `positions.enc.json`. | Le déchiffrement local avec la DEK fonctionne ; la DEK en clair n'existe plus sur disque. |
| 4. Refus | Jeton encrypt : déchiffrement → 403 ; rotation → 403. Jeton decrypt : chiffrement → 403. | Les trois commandes échouent avec refus de permission. |
| 5. Restauration | Dé-envelopper la DEK avec le jeton decrypt, puis déchiffrer les données ; le ciphertext altéré et une AAD différente échouent (tag invalide). | `InvalidTag`/erreur d'authentification attendue ; ne pas confondre avec une erreur de clé. |
| 6. Rotation | Rotation admin de la KEK (`latest_version: 2`), nouveau chiffrement en version 2, ancien ciphertext toujours déchiffrable ; `rewrap` d'une DEK enveloppée la passe en version 2 ; le déchiffrement reste possible. | Comparer les préfixes de version et le champ `latest_version`. |
| 7. SoftHSM | Token initialisé, clé AES 32 octets générée dans SoftHSM via PKCS#11, `--list-objects` montre la clé ; une tentative d'export de clé privée non extractible échoue ou la clé n'est pas lisible en clair. | La clé reste dans le module ; les sauvegardes/restauration doivent être prévues. |

### Points de vigilance du corrigé

- Une DEK ne doit jamais être réutilisée avec le même nonce pour AES-GCM ; un nouveau nonce aléatoire de 12 octets par chiffrement est indispensable.
- L'AAD lie le ciphertext à un contexte ; la modifier ou déplacer le ciphertext vers un autre contexte doit échouer.
- `rewrap` change l'enveloppe de la DEK, pas les données métier ; la rotation de la KEK ne nécessite pas de rechiffrer toutes les données, mais les anciennes versions de KEK doivent rester disponibles le temps de la transition.
- `shred` n'est pas une garantie absolue sur tous les supports (SSD, COW, snapshots) ; c'est une démonstration de bonne pratique. En production, la destruction doit couvrir les sauvegardes et répliques.
- SoftHSM est un HSM logiciel de test ; il ne remplace pas un HSM matériel certifié pour les clés critiques.

## E.5 TP 5 — OIDC Authorization Code + PKCE avec Keycloak

### Résultats attendus par étape

| Étape | Résultat attendu | Point de contrôle |
|---|---|---|
| 1. Keycloak | Endpoint de découverte du realm `master` répond 200. | `docker logs keycloak-tp5` sans erreur fatale ; port 8080 accessible. |
| 2. Realm et clients | Realm `lab` créé ; `payments-cli` public, PKCE `S256`, redirection `http://localhost:8081/callback` ; `payments-api` confidentiel ; utilisateur `alice` ; mapper d'audience `payments-api` sur l'access token. | `kcadm get clients` ; mapper visible avec `included.client.audience=payments-api`. |
| 3. PKCE | `VERIFIER` long (43–128 caractères), `CHALLENGE` base64url SHA-256, `state` et `nonce` aléatoires. | Les valeurs ne sont pas prévisibles ; le `code_challenge_method` est `S256`. |
| 4. Échange | Token endpoint retourne `token_type: Bearer`, `expires_in` (souvent 300), access token, ID token, refresh token. | `jq` sur `tokens.json` ; absence de champ `error`. |
| 5. Validation | Access token VALID pour `payments-api` ; ID token VALID pour `payments-cli` et le `nonce` ; signature RS256 via JWKS. | `aud` de l'access token contient `payments-api` (et éventuellement `account`) ; `kid` présent dans le JWKS. |
| 6. Tests négatifs | Mauvaise audience → `InvalidAudienceError` ; jeton altéré → `InvalidSignatureError` ; `alg:none` → `InvalidAlgorithmError` (jamais VALID) ; mauvais `nonce` → `InvalidTokenError` ; mauvais `code_verifier` → HTTP 400 `invalid_grant` ; code rejoué → échec. | Chaque test est exécuté avec un jeton/code distinct et le résultat est consigné. |
| 7. Rotation/K8s | JWKS liste `kid`, `alg`, `use`, `kty` ; après rotation, nouveau `kid` ; `k8s-oidc.yaml` est un `AuthenticationConfiguration` cohérent. | Ne pas supprimer l'ancienne clé avant expiration des jetons ; le fichier YAML est relu/validé. |

### Points de vigilance du corrigé

- L'ID token se valide avec `aud` = `client_id` et le `nonce` ; l'access token avec `aud` = API cible. Ne pas échanger les deux.
- Le `state` est vérifié avant l'échange ; le code est à usage unique et courte durée.
- La mauvaise audience de l'access token est le piège le plus fréquent avec Keycloak : l'audience par défaut est souvent `account`, d'où le mapper explicite.
- Une erreur `invalid_grant` sur l'échange peut venir d'un `redirect_uri` différent de celui enregistré, d'un code expiré/rejoué ou d'un mauvais `code_verifier`.
- Un jeton décodé sans vérification n'est pas validé ; `algorithms=["RS256"]` et la liste blanche d'algorithmes sont indispensables.
- `PyJWT` peut lever des exceptions différentes selon la version pour `alg:none` ; l'important est que le résultat ne soit jamais `VALID`.

## E.6 TP 6 — Projet final : plateforme de données de marché

### Résultats attendus par étape

| Étape | Résultat attendu | Point de contrôle |
|---|---|---|
| 1. PKI et Transit | Racine et rôles `gateway`, `api`, `other` avec URI SAN distincts ; certificats émis (1 h) et chaînes complètes ; clé Transit `positions` ; audit fichier activé. | `openssl x509 -ext subjectAltName` pour chaque certificat ; `bao audit list`. |
| 2. Enveloppe | Jeton Transit limité à `transit/decrypt/positions` ; `positions.enc.json` contient ciphertext AES-GCM, nonce, AAD, DEK enveloppée ; `dek.bin` supprimé. | Tentative d'encrypt avec le jeton API → 403 ; aucun fichier `dek.bin` résiduel. |
| 3. Keycloak | Realm `capstone`, client public `positions-spa` avec PKCE, client `positions-api`, utilisateur `bob`, mapper d'audience `positions-api` ; `user.jwt` obtenu par Authorization Code + PKCE. | `jq` sur `tokens.json` ; l'access token contient `aud` avec `positions-api`. |
| 4. API | `positions_api.py` écoute en TLS 1.3 sur 8443, exige un certificat client signé par la CA interne, vérifie l'URI SAN `market-gateway`, valide le JWT (RS256, `iss`, `aud`, `exp`), déchiffre l'enveloppe via OpenBao. | `api.log` affiche l'écoute ; l'appel nominal retourne 200. |
| 5. Nominal | HTTP 200 avec `user: bob`, `workload: spiffe://hedgefund.lab/ns/trading/sa/market-gateway`, deux positions. | Réponse JSON conforme ; aucune donnée en clair sur disque hors réponse. |
| 5 bis. Refus | Sans certificat : échec TLS. Certificat `other` : 403 `workload_identity_not_allowed`. Sans Bearer : 401 `missing_bearer`. Jeton altéré : 401 `invalid_token`. Mauvaise audience attendue : 401 `invalid_token`. | Chaque refus laisse une trace dans `api.log` et/ou l'audit OpenBao. |
| 6. Rotation | Rotation de la clé `positions` (version 2) ; l'ancienne enveloppe reste déchiffrable ; `rewrap` passe l'enveloppe en version 2 ; l'API répond toujours. | `bao read transit/keys/positions` montre `latest_version: 2` ; audit contient décryptages et refus. |
| 7. Livrables | `architecture.md` et `incident-runbook.md` présents, cohérents avec les choix techniques et les tests. | Revue croisée : un lecteur comprend flux, frontières, identités, menaces, réponse à incident. |

### Points de vigilance du corrigé

- Le certificat de charge doit être émis par la CA que l'API charge dans son truststore ; une chaîne incomplète ou un fichier `fullchain` mal ordonné provoque un échec TLS.
- Le serveur Python exige `ctx.verify_mode = ssl.CERT_REQUIRED` et `load_verify_locations(pki-ca.pem)` ; sans cela, un client anonyme serait accepté ou la vérification échouerait.
- L'extraction de l'URI SAN se fait depuis le certificat DER du pair ; ne faites pas confiance au CN ni à un en-tête HTTP.
- Le jeton Transit de l'API ne doit permettre que `decrypt` ; en production, ne le stockez pas dans un fichier durable mais injectez-le via une auth de charge.
- L'audit de l'API et l'audit OpenBao sont complémentaires : l'un prouve la décision applicative (utilisateur, workload), l'autre l'opération cryptographique.
- Le lab ne teste pas la révocation X.509 en ligne ni la rotation d'identité de charge ; le dossier d'architecture doit l'identifier comme risque résiduel et décrire le contrôle cible (SPIRE, CRL/OCSP, courte durée, révocation d'entrée).

## E.7 Corrigé de l'examen final

### Partie 1 — QCM (20 points)

| Question | Réponse | Explication |
|---:|---|---|
| 1 | **B** | La racine est auto-signée et idéalement hors ligne ; l'intermédiaire est signé par la racine et signe les entités. |
| 2 | **C** | Le nom est vérifié dans le SAN ; une chaîne valide ne compense pas un SAN absent ou un nom testé différent. |
| 3 | **A** | `update` sur `transit/encrypt/positions` permet l'opération de chiffrement, pas la lecture de clé ni la rotation. |
| 4 | **D** | L'agent s'authentifie auprès du serveur et sert les SVID aux charges selon les sélecteurs ; les SVID ont un TTL. |
| 5 | **B** | Le payload JWT est lisible en base64url ; la signature n'est pas du chiffrement. |
| 6 | **C** | L'API doit vérifier que son audience est présente dans `aud` ; c'est la protection contre la confusion de destinataire. |
| 7 | **D** | Les enveloppes restent liées à l'ancienne KEK ; `rewrap` migre vers la nouvelle version sans rechiffrer les données. |
| 8 | **A** | Un `redirect_uri` trop permissif permet de détourner le code d'autorisation vers un domaine attaquant. |
| 9 | **B** | Le jeton valide mais sans capacité `update` sur `transit/keys/positions/rotate` reçoit 403. |
| 10 | **D** | La preuve est un test daté montrant le nouveau certificat en service, la continuité légitime et le retrait de l'ancien. |

Barème : 2 points par réponse correcte, 0 sinon. Pas de point négatif.

### Partie 2 — Vrai/faux justifié (20 points)

1. **Faux.** Un certificat client valide prouve l'identité de la charge et éventuellement son droit d'appeler l'API, mais pas le droit de lire les positions d'un utilisateur donné. Il faut aussi un jeton utilisateur valide avec la bonne audience et des autorisations métier (rôles/scopes, tenant, contrôle d'accès). Un certificat partagé ou trop large ne doit pas donner accès aux données de tous les utilisateurs.
2. **Faux.** PKCE protège l'échange du code d'autorisation ; il ne remplace ni la vérification de l'audience, ni de l'émetteur, ni de la signature. Un jeton émis par un autre émetteur ou destiné à une autre API doit être refusé par l'API.
3. **Faux.** Supprimer un secret dans le coffre n'invalide pas automatiquement les copies en cache, les sessions, les access tokens JWT déjà émis, les en-têtes de processus, les sauvegardes ou les consommateurs oubliés. Il faut révoquer/désactiver, faire tourner, propager (CRL, JWKS, sessions), vérifier les usages et nettoyer les persistances.
4. **Faux.** La KEK ne chiffre que la DEK (enveloppe) ; la rotation de KEK nécessite un `rewrap` des DEK, pas un rechiffrement de toutes les données métier. On conserve les anciennes versions de KEK le temps de la migration.
5. **Vrai.** Une preuve de maîtrise repose sur un test réel, daté, avec des journaux et des actions correctives suivies ; une politique annuelle non testée ne démontre pas que la rotation fonctionne ni que le service reste disponible. La fréquence doit être justifiée par le risque et l'automatisation.

Barème : 4 points par item (1 point pour le Vrai/Faux correct, 3 points pour une justification complète et exacte ; justification partielle : 1 à 2 points).

### Partie 3 — Questions courtes (30 points)

**1. Chaîne de confiance et certificat TLS (6 points).**
La racine est l'ancre de confiance auto-signée, protégée hors ligne/HSM, avec `basicConstraints: CA:TRUE` et `keyUsage: keyCertSign, cRLSign`. L'intermédiaire est signé par la racine, avec `CA:TRUE`, `pathlen` adapté (souvent 0) et les mêmes usages de signature ; il signe les certificats d'entité. Le certificat serveur a `CA:FALSE`, `keyUsage` (digitalSignature/keyEncipherment selon l'algorithme), `extendedKeyUsage=serverAuth` et un SAN contenant les noms DNS/IP réellement utilisés. Le client vérifie la chaîne jusqu'à une racine approuvée, les dates, les usages, le nom (SAN) et éventuellement la révocation. Mauvaise configuration : feuille avec `CA:TRUE` ou SAN absent ; impact : émission de certificats frauduleux ou refus de connexion/erreur de nom ; ou absence de contrôle CRL : un certificat volé reste accepté. (Barème : 4 points pour les rôles/contraintes, 2 pour l'exemple et l'impact.)

**2. Politique Vault/OpenBao minimale (6 points).**

```hcl
path "transit/encrypt/positions" {
  capabilities = ["update"]
}
path "transit/decrypt/positions" {
  capabilities = ["update"]
}
```

`update` est requis pour les opérations d'encrypt/decrypt Transit. La politique n'inclut pas `transit/keys/positions` en lecture (métadonnées et versions de clé non nécessaires au service), ni `transit/keys/positions/rotate` (la rotation est une opération d'administration qui doit être séparée et auditée), ni `transit/rewrap/positions` (le service n'a pas à ré-envelopper des DEK ; cela élargit inutilement ses capacités et peut permettre de manipuler des enveloppes). En pratique, on peut séparer les services d'écriture et de lecture en deux politiques et deux jetons, et réserver rotation/rewrap à un rôle admin avec double contrôle. (Barème : 2 pour HCL correct, 4 pour les justifications.)

**3. Identité de charge (6 points).**
- **Certificat X.509 classique** : mature, compatible mTLS partout ; limite : gestion du cycle de vie, risque de longue durée, révocation à organiser ; préférable pour des flux mTLS stables entre systèmes ou avec des partenaires, avec automatisation.
- **SVID SPIRE** : émis dynamiquement après attestation, TTL courts, pas de secret statique, identité par attributs et API Workload ; limite : nécessite SPIRE/agents, sélecteurs bien configurés, apprentissage et exploitation ; préférable pour les charges dynamiques (Kubernetes, VMs, conteneurs) et le zéro confiance.
- **Jeton ServiceAccount Kubernetes** : natif, projeté, courte durée, audience contrôlée, adapté à l'API Kubernetes et à la fédération cloud ; limite : lié au cluster et à Kubernetes, pas idéal pour du mTLS généraliste hors cluster (usage de JWT-SVID ou certificats préférable) ; préférable pour l'authentification auprès de l'API server/cloud via Workload Identity.
Un certificat unique partagé par tous les services détruit l'attribution et le moindre privilège : un service compromis peut usurper tous les autres, la révocation impacte tout le monde, les journaux ne distinguent pas les appelants et une politique par service devient impossible. (Barème : 4 points pour la comparaison, 2 pour le certificat partagé.)

**4. OIDC Authorization Code + PKCE et validation JWT (6 points).**
Le client génère un `code_verifier` aléatoire, calcule `code_challenge = BASE64URL(SHA256(verifier))`, choisit `state` et `nonce`, puis redirige l'utilisateur vers l'endpoint d'autorisation avec `client_id`, `response_type=code`, `redirect_uri`, `scope`, `state`, `nonce`, `code_challenge`, `code_challenge_method=S256`. L'IdP authentifie l'utilisateur (MFA), applique ses politiques et redirige vers l'URI exacte avec `code` et `state`. Le client vérifie `state`, échange le code au token endpoint avec `code_verifier` (et son secret s'il est confidentiel), reçoit les jetons. `state` protège contre le CSRF de callback ; `nonce` lie l'ID token à la requête et empêche le rejeu ; PKCE empêche l'utilisation d'un code intercepté par un autre client. Côté API : récupérer le JWKS via l'émetteur de confiance, lire l'en-tête, imposer une liste blanche d'algorithmes (ex. RS256/ES256), refuser `none`/HS256 avec clé publique, sélectionner la clé par `kid`, vérifier la signature, `iss` exact, `aud` contenant l'API, `exp`/`nbf`/`iat` avec une tolérance faible, puis les rôles/scopes. Si `kid` est inconnu, rafraîchir le JWKS au plus une fois avec limitation de débit ; si toujours inconnu, rejeter. (Barème : 3 pour le flux/state/nonce/PKCE, 3 pour la validation JWT et le cas `kid`.)

**5. Incident jeton d'accès utilisé depuis une IP inconnue (6 points).**
1. Qualifier et préserver : identifier le jeton (service, `jti`, émission, permissions), copier les journaux API/IdP/coffre/SIEM et snapshots avant écrasement, ouvrir un canal de crise hors bande.
2. Confiner : révoquer le jeton/la session/le refresh token et les leases associés, désactiver le compte de service ou l'identité compromise, bloquer l'IP si pertinent sans bloquer les utilisateurs légitimes, isoler le système source si compromis.
3. Rechercher l'usage malveillant : requêtes API avec l'IP inconnue, données lues, actions d'écriture, création d'autres secrets/tokens/clés, modifications de politiques, accès aux sauvegardes ; considérer tous les secrets dérivés comme exposés.
4. Faire tourner et remédier : nouveau secret/jeton, corriger la cause (secret codé en dur, poste compromis, jeton exfiltré), patcher, nettoyer les persistances, vérifier les refus de l'ancien jeton.
5. Notifier et documenter : sécurité, métier, conformité (DORA/NIS2 selon le cas), chronologie, actions correctives et surveillance renforcée.
À ne pas faire : supprimer les journaux, révoquer avant d'avoir copié les preuves quand c'est possible, attendre l'expiration naturelle, se contenter de bloquer l'IP, ou communiquer sur le canal potentiellement compromis. (Barème : 1,2 point par action correctement ordonnée et justifiée, jusqu'à 6.)

### Partie 4 — Cas pratiques (30 points)

#### Cas 1 — Certificat expiré pendant la séance (15 points)

**a. Trois défauts (6 points).**
1. **Supervision/alerte défaillante** : l'échec du renouvellement vendredi n'a pas été escaladé ni traité avant l'expiration ; pas de contrôle synthétique ni d'alerte avec propriétaire.
2. **Automatisation fragile** : le job de renouvellement a échoué avec `403 permission denied` sur `pki/issue/gateway` (politique/rôle ou jeton expiré/mal configuré), sans retry ni alerte ni mécanisme de secours ; la PKI n'accorde pas au job le droit minimal nécessaire ou le job utilise une identité inadéquate.
3. **Absence de plan de secours et de test** : pas de certificat de secours pré-provisionné ni de procédure d'émission d'urgence testée, pas de marge de renouvellement suffisante ; dépendance unique à un job et à un rôle. On peut aussi citer l'absence de prévention de coupure (déploiement blue/green, canary renouvellement) et le manque de culture d'exploitation des alertes.

**b. Rétablissement immédiat (5 points).**
Ne pas désactiver TLS. 1) Qualifier l'échec 403 : corriger le rôle/politique ou l'identité du job (token court, AppRole avec droit `pki/issue/gateway` uniquement, ou intervention admin approuvée). 2) Émettre un nouveau certificat avec le bon CN/SAN/EKU et TTL court via OpenBao PKI ; vérifier la chaîne (`openssl verify -CAfile root -untrusted intermediate new.crt`), les dates, le SAN et l'usage. 3) Déployer la clé privée avec permissions `600` sur la passerelle, recharger/redémarrer le service (`systemctl reload`, `kubectl rollout restart`). 4) Vérifier en mTLS réel avec la nouvelle identité, tester un appel métier et surveiller les logs TLS/authentification ; vérifier que l'ancien certificat expiré est refusé et que l'API n'est pas contournée. 5) Si la CA est aussi indisponible, activer la procédure de secours (CA de secours/certificat pré-provisionné), jamais `curl -k` ni `InsecureSkipVerify`. 6) Confirmer l'élimination de l'incident et mettre à jour le runbook.

**c. Améliorations durables et indicateurs (4 points).**
- Surveillance des expirations à J-30/J-14/J-7/J-1 et sonde synthétique de renouvellement ; indicateur : nombre de certificats dans la fenêtre critique avec alerte acquittée, délai d'alerte.
- Job de renouvellement avec identité courte et privilège minimal, retry/backoff, fallback et test en CI ; indicateur : taux de succès des renouvellements, MTTD d'un échec de job.
- Certificat de secours/plan B et test de rotation sans coupure (game day) ; indicateur : MTTR de rétablissement, test trimestriel réussi.
- Marge de renouvellement (par exemple 1/3 de la durée de vie) et rotation progressive/blue-green ; indicateur : temps restant minimal avant expiration.
- Alerte sur les 403 de la PKI et revue post-incident ; indicateur : actions correctives soldées à échéance.

#### Cas 2 — Fuite de configuration OIDC (15 points)

**a. Classement des éléments (5 points).**
- **Client secret `trading-api`** : risque critique. Secret confidentiel exposé 6 h → révoquer/faire tourner immédiatement, examiner les tokens et appels émis avec ce client, vérifier les logs d'audience et créations éventuelles.
- **Clé privée de signature JWT de test** : risque élevé à critique selon son usage réel. Même « de test », elle doit être considérée compromise : la retirer, arrêter tout usage, générer une nouvelle clé, vérifier si elle a servi en production ou pour signer des jetons acceptés. Si elle signait des jetons en prod, révoquer les jetons/clés de confiance et investiguer.
- **`client_id` public `trading-web`** : risque faible à moyen. Le `client_id` n'est pas un secret, mais il facilite le phishing/attaques sur le flux ; vérifier les `redirect_uri` enregistrées, l'absence de wildcard, la présence de PKCE, et surveiller les tentatives d'autorisation.
- **URL de l'IdP et URL du coffre** : risque faible à moyen (divulgation d'information, cartographie de l'infrastructure, ciblage). Vérifier qu'elles ne sont pas accessibles publiquement sans contrôle, revoir les règles WAF/rate limiting, surveiller les connexions externes. Si le coffre ou l'IdP est exposé sans protection adaptée, traiter comme un risque élevé.

**b. Plan 30 minutes / 24 heures (6 points).**
*0–30 minutes* : ouvrir un canal de crise et nommer un incident commander ; préserver les preuves (clone du dépôt avant suppression, historique Git, logs d'accès du dépôt, horodatage) ; rendre le dépôt privé ou restreindre l'accès sans effacer les preuves ; révoquer/faire tourner le secret `trading-api` et la clé JWT ; invalider sessions/tokens liés au client ; vérifier les logs IdP (création de clients, mappers, redirect URIs, rôles, tokens) et les logs du coffre pour toute source inhabituelle ; bloquer les sources malveillantes si identifiées ; alerter sécurité, conformité et propriétaires d'applications ; ne pas utiliser le dépôt ou les secrets exposés pour communiquer.
*Jusqu'à 24 heures* : rechercher tout usage des secrets exposés (appels API, émissions de jetons, accès au coffre, créations de ressources), faire tourner les secrets dérivés et les clés éventuellement accessibles depuis le coffre, vérifier l'intégrité des configurations OIDC (clients, redirects, clés, mappers), scanner l'organisation et l'historique Git pour d'autres secrets, décider des obligations de notification (données personnelles, incident majeur DORA/NIS2, clients/tiers) avec le juridique/conformité, documenter la chronologie et préparer un post-mortem. Vérifier que l'incident est clos (ancien secret refusé, service légitime opérationnel, pas de persistance).

**c. Prévention (4 points).**
- Scan de secrets pré-commit et en CI (push protection, détection d'historique) avec blocage du pipeline ; sensibilisation des développeurs.
- Ne jamais stocker de secret dans `application.yaml`/Git : utiliser le coffre avec identité de charge (AppRole, Kubernetes auth, Workload Identity), secrets courts et injection à l'exécution ; pour le développement, secrets factices uniquement.
- Séparer strictement les clés/secrets de test et de production ; ne jamais committer de clé privée, même de test, dans un format réutilisable.
- Repos privés par défaut, revue de code, politiques de branche, détection de sortie (DLP/egress), rotation planifiée et procédure de réponse à fuite testée.
- Journalisation et alertes sur les dépôts publics/scan externe, revue périodique des clients OIDC et des redirects.

### Barème de l'examen et seuil

Le barème détaillé par partie est indiqué dans l'énoncé et rappelé ci-dessus. Les réponses aux cas pratiques sont évaluées sur la justesse technique, l'ordre des actions, la préservation des preuves, le moindre privilège, la prise en compte de la continuité et l'absence de pratiques dangereuses. Une note globale supérieure ou égale à 70/100 avec au moins 40 % dans chaque partie peut valoir validation ; les critères exacts de certification doivent être fixés par le formateur ou l'organisation.
