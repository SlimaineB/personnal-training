# Avant-propos : Identités, secrets & PKI

<!-- ESSENTIEL:DEBUT -->
## En bref

Les incidents de sécurité récents ne commencent presque jamais par une faille cryptographique. Ils commencent par un secret copié dans un dépôt, un jeton de service trop durable, un certificat dont personne ne connaît l'expiration, un rôle d'administration partagé ou une clé d'API qui survit à son propriétaire. Dans un hedge fund, ces faiblesses deviennent rapidement systémiques : une vingtaine d'équipes, des centaines de services, des flux de marché et d'exécution soumis à des latences de quelques microsecondes, des prestataires et des risques réglementaires (DORA, NIS2, instructions de l'ACPR et de l'AMF). Une identité compromise peut toucher la valorisation, les ordres, la conformité et la réputation en quelques minutes. Ce cours ne présente pas la cryptographie comme une fin en soi. Il traite les **identités, les secrets et la PKI comme une chaîne d'approvisionnement de confiance** : qui est autorisé à parler à quoi, avec quelle preuve, pendant combien de temps, comment cette preuve est renouvelée, révoquée, auditée et restaurée. L'objectif est que vous puissiez concevoir, exploiter et défendre ces mécanismes en production, pas seulement réciter la différence entre TLS et mTLS.

## Parcours du chapitre

- Public et prérequis
- Parcours des 8 modules et 6 TP
- Compétences visées
- Comment lire les encadrés
- Sources de référence
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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

> **Avertissement : lab uniquement**
> Tous les TP créent des autorités de certification, des clés, des jetons d'administration et des serveurs de secrets. Exécutez-les dans une machine virtuelle jetable ou un répertoire de travail dédié (`~/lab-identites-pki`), jamais sur un poste partagé, un cluster de production ou avec des identifiants réels de la salle de marché. Les clés privées générées ici ne doivent jamais quitter le lab. Les exemples de prix, de latences et de tailles de clé sont illustratifs et datés de décembre 2026 : vérifiez les sources primaires et les grilles tarifaires avant tout chiffrage.

## Parcours des 8 modules et 6 TP

Chaque module commence par un cadrage conceptuel (`N.0 Comprendre les concepts`), poursuit par des mécanismes expliqués progressivement avec des exemples chiffrés, et se termine par un quiz. Les TP sont intégrés aux modules concernés ; leurs corrigés détaillés sont en annexe E.

| Module | Contenu principal | TP | Durée indicative |
|---|---|---|---|
| **1 : Fondations** | Authentification, autorisation, identités humaines et non humaines, moindre privilège, cycle de vie, menaces | — | 3 h |
| **2 : PKI, TLS et mTLS** | Chaîne de confiance, X.509, SAN/EKU, TLS 1.3, mTLS, révocation, certificats courts | **TP 1** : CA locale, certificats serveur/client, vérification, révocation | 4 h 30 |
| **3 : Gestion des secrets avec Vault** | Architecture, ACL, auth, KV v2, secrets dynamiques, Transit/PKI, audit, seal/unseal | **TP 2** : Vault en lab, politique minimale, AppRole, Transit/PKI, preuve de refus | 4 h |
| **4 : Identité de charge avec SPIFFE/SPIRE** | Trust domain, SVID, attestation, rotation, fédération, comparaison identités cloud | **TP 3** : SPIRE local, entrées, X.509-SVID/JWT-SVID, refus, rotation | 4 h |
| **5 : KMS, HSM et chiffrement des clés** | Enveloppe KEK/DEK, AES-GCM, HSM/PKCS#11, FIPS, rotation, post-quantique | **TP 4** : enveloppe avec Transit/OpenBao et SoftHSM2, rotation, restauration | 4 h |
| **6 : OIDC, OAuth 2.0 et JWT** | Flux OAuth 2.0/2.1, PKCE, OIDC, JWT/JWKS, validation, Kubernetes, proxys | **TP 5** : Keycloak, Code+PKCE, validation JWT, rotation JWKS | 4 h |
| **7 : Opérations et incident** | Rotation, audit, détection, runbooks, réponse à incident, DORA/NIS2, tabletop | : (runbooks et tabletop) | 3 h |
| **8 : Architecture et projet** | Plateforme multi-tenant, threat model, HA/DR, break-glass, conformité hedge fund | **TP 6** : architecture et preuves | 4 h |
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
<!-- DETAIL:FIN -->
