# Annexe A : Glossaire

<!-- ESSENTIEL:DEBUT -->
## En bref

Ce glossaire regroupe les termes employés dans le cours. Les définitions sont volontairement opérationnelles : elles visent à éviter les confusions fréquentes en environnement régulé.

## Parcours du chapitre

- A.1 Identités, accès et gouvernance
- A.2 Cryptographie et PKI
- A.3 Gestion des secrets et chiffrement
- A.4 Identités de charge et SPIRE
- A.5 OAuth 2.0, OIDC et jetons
- A.6 Exploitation, audit et incident
- A.7 Architecture et exploitation Kubernetes
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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
<!-- DETAIL:FIN -->
