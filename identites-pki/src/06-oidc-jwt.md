# Module 6 : OIDC, OAuth 2.0 et validation JWT

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

**OAuth 2.0** est un cadre d'autorisation déléguée : un client obtient un jeton d'accès limité pour agir sur une ressource au nom d'un utilisateur ou en son propre nom. **OpenID Connect** (OIDC) ajoute une couche d'authentification au-dessus d'OAuth 2.0, avec une découverte de configuration, un `id_token` signé, un endpoint `userinfo` et une notion de session. **PKCE** (Proof Key for Code Exchange) protège l'échange du code d'autorisation, et **JWT** (JSON Web Token) est le format de jeton signé le plus courant. La confusion la plus coûteuse consiste à traiter OAuth 2.0 comme un protocole d'authentification : un jeton d'accès ne prouve pas l'identité de l'utilisateur, et un ID token ne doit jamais être présenté à une API comme jeton d'accès.

## 2. L'intuition

> **À retenir** : OAuth autorise, OIDC authentifie, PKCE protège l'échange du code. Un ID token est destiné au client, un access token à l'API. Validez toujours signature, algorithme, JWKS, `iss`, `aud`, `exp`, `nonce` et contexte avant d'appliquer l'autorisation métier ; un JWT volé reste valable jusqu'à expiration, donc réduisez les durées et liez les jetons au client.

## 3. La construction mentale

![Carte du chapitre : Module 6 : OIDC, OAuth 2.0 et validation JWT](assets/parcours/06-oidc-jwt.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **6.1 Rôles, flux et choix**
- **6.2 Authorization Code + PKCE pas à pas**
- **6.3 Valider un JWT et un ID token correctement**
- **6.4 Journalisation, erreurs, exploitation et Kubernetes**

## 4. Le mécanisme réel

<!-- CONCEPT:oidc-jwt -->

### 6.1 Rôles, flux et choix

Les rôles sont précis. Le **resource owner** possède la ressource protégée, souvent l'utilisateur, parfois le service lui-même. Le **client** est l'application qui demande un jeton : application web, mobile, SPA (Single-Page Application), CLI, backend ou worker. L'**authorization server** ou IdP (Identity Provider) authentifie et émet les jetons. Le **resource server** ou API reçoit le jeton et vérifie signature, émetteur, audience et droits. Le **scope** décrit la délégation demandée, par exemple `openid profile email payments:read`, mais l'API doit réellement l'appliquer : un scope déclaré n'est pas une permission magique. Le **claim** est une paire clé/valeur dans le jeton : `iss` (émetteur), `sub` (sujet), `aud` (audience), `exp` (expiration), `iat` (émission), `nonce`, `azp` (party autorisée), rôles éventuels. Un JWT est lisible par base64url, donc jamais confidentiel : n'y mettez ni secret ni donnée personnelle sensible.

| Flux | Cas d'usage | Utilisateur | Secret client | Recommandation 2026 |
|---|---|---|---|---|
| Authorization Code + PKCE | Web, mobile, SPA, CLI avec navigateur | Oui | Optionnel, PKCE obligatoire | Flux par défaut pour les utilisateurs |
| Client Credentials | Service à service, jobs, agents | Non | Oui, ou assertion `private_key_jwt` / mTLS | Standard pour les charges ; préférer une identité de charge si disponible |
| Device Authorization Grant | TV, CLI sans navigateur, IoT | Oui | Selon le client | Utile, avec validation utilisateur et suivi anti-phishing |
| Refresh Token | Renouveler un jeton d'accès | Déjà authentifié | Selon le client | Rotation obligatoire pour les clients publics, durée absolue, révocation |
| Resource Owner Password Credentials | Anciens scripts, tests | Oui | Non | À éviter : le client voit le mot de passe et MFA est impossible |
| Implicit | Anciennes SPA | Oui | Non | Obsolète et interdit : jetons exposés dans l'URL et l'historique |

OAuth 2.1, dans ses versions de travail consolidées, rend PKCE obligatoire pour Authorization Code, retire implicit et ROPC, et recommande fortement les jetons liés au client (DPoP ou mTLS). Même si votre IdP accepte encore un flux hérité, le choix par défaut en 2026 est Authorization Code + PKCE pour les utilisateurs et Client Credentials avec assertion de clé privée ou identité de charge pour les services.

Trois questions guident le choix. Y a-t-il un utilisateur ? Si non, utilisez Client Credentials ou une identité de charge de travail ; si oui, Authorization Code + PKCE. Le client peut-il garder un secret ? Un backend oui ; une SPA, un mobile ou une CLI installée sur un poste non. PKCE protège le code d'autorisation, pas un secret embarqué dans une application publique. Qui vérifie quoi ? L'IdP authentifie et émet, l'API vérifie le jeton et applique ses autorisations métier, le client valide l'ID token et gère sa session. Un client confidentiel n'est pas dispensé de PKCE : la protection contre l'interception du code et les attaques de mélange de flux coûte presque rien.

### 6.2 Authorization Code + PKCE pas à pas

Le client génère d'abord un `code_verifier` de 43 à 128 caractères aléatoires, calcule `code_challenge = BASE64URL(SHA256(code_verifier))`, et choisit un `state` et un `nonce` aléatoires. Il redirige ensuite le navigateur vers l'endpoint d'autorisation avec `client_id`, `response_type=code`, `redirect_uri`, les scopes dont `openid`, `state`, `nonce`, `code_challenge` et `code_challenge_method=S256`. L'IdP authentifie l'utilisateur (mot de passe, MFA, SSO), applique ses politiques, puis redirige vers l'URI de retour avec un `code` et le `state`. Le client compare le `state` à la valeur stockée, puis échange le code au token endpoint en présentant le `code_verifier` ; s'il est confidentiel, il s'authentifie aussi. Il reçoit un `access_token`, un `id_token` et éventuellement un `refresh_token`. Il valide l'ID token (signature, `iss`, `aud`, `exp`, `nonce`, `azp`), crée sa session, puis appelle l'API avec le jeton d'accès, que l'API valide à chaque requête.

Les durées recommandées structurent la sécurité. Un code d'autorisation vit 30 à 60 secondes et ne s'utilise qu'une fois : un code rejoué doit échouer. Un jeton d'accès vit 5 à 15 minutes pour les API sensibles, 30 à 60 minutes au maximum en pratique. Un ID token est aligné sur la session ou le jeton d'accès, typiquement 5 à 15 minutes ; sa validation initiale crée la session, mais les claims peuvent vieillir. Un refresh token est rotatif à chaque usage, avec détection de réutilisation, durée absolue (par exemple 8 à 12 heures), révocation à la déconnexion et au départ d'un collaborateur. Pour PKCE, n'acceptez que `S256` : `plain` doit rester une exception documentée pour un système hérité.

Les erreurs et abus classiques méritent d'être reconnus. Un `redirect_uri` trop permissif, avec wildcard ou comparaison par préfixe, permet de détourner le code vers une URL ouverte ; l'IdP doit comparer l'URL exactement. L'absence de `state` ouvre la porte à une attaque CSRF sur le callback, où un tiers force la connexion de l'utilisateur sur un compte choisi. L'absence de `nonce` permet de rejouer un ID token dans une session existante. L'injection de jeton ou le mélange d'IdP (mix-up) consiste à envoyer un code destiné à un autre fournisseur : vérifiez `iss` et n'acceptez pas un émetteur découvert dynamiquement sans liste blanche. Une fuite par l'en-tête `Referer` peut exposer un jeton ou un code : ne mettez jamais de jeton dans l'URL d'une page applicative, imposez HTTPS, une `Referrer-Policy` restrictive et aucune ressource tierce sur la page de callback. Enfin, côté stockage navigateur, préférez un cookie `HttpOnly`, `Secure` et `SameSite=Lax` ou `Strict` pour la session ; évitez `localStorage` pour les refresh tokens. Pour une SPA, le modèle le plus robuste est le **BFF** (Backend For Frontend), qui garde les jetons côté serveur et n'expose au navigateur qu'un cookie de session.

### 6.3 Valider un JWT et un ID token correctement

Un JWT n'est pas une chaîne magique : c'est trois segments base64url, et la signature couvre l'en-tête et le payload tandis que le payload reste lisible par tous. La validation côté API suit un ordre strict. Récupérez d'abord les métadonnées de l'émetteur (`issuer`, `jwks_uri`, endpoints) via HTTPS, avec liste blanche d'émetteurs et mise en cache. Lisez ensuite l'en-tête sans faire confiance au payload : vérifiez `alg` dans une liste blanche (`RS256`, `ES256`, `EdDSA` selon votre politique), refusez `none`, l'usage de `HS256` avec une clé publique RSA (confusion d'algorithme) et les algorithmes faibles ; ne déduisez jamais l'algorithme attendu du seul jeton. Sélectionnez la clé par `kid` dans le JWKS de l'émetteur vérifié ; si le `kid` est inconnu, rafraîchissez le JWKS au plus une fois avec limitation de débit, puis rejetez s'il reste inconnu. Vérifiez la signature avec la clé publique.

Contrôlez ensuite les claims. `iss` doit correspondre exactement à l'émetteur configuré, sans correspondance de préfixe. `aud` doit contenir le `client_id` pour un ID token et l'identifiant de l'API cible pour un jeton d'accès ; si `aud` est un tableau, l'audience attendue doit y figurer. Vérifiez les temps : `exp` dans le futur, `nbf` dans le passé, `iat` cohérent, avec une tolérance d'horloge de 30 à 60 secondes au maximum ; une tolérance de 5 minutes masque des problèmes de synchronisation et prolonge le rejeu. Vérifiez les claims de contexte : `nonce` pour l'ID token, `azp` s'il est présent, `sub` non vide, rôles et scopes attendus. N'utilisez pas l'email comme clé d'autorisation s'il peut changer : préférez un `sub` stable mappé vers l'identité interne. Enfin, appliquez l'autorisation métier : un jeton valide ne signifie pas que l'utilisateur peut lire toutes les positions ; l'API combine `sub`, rôles, scopes, locataire et règles métier.

| Propriété | ID token | Access token |
|---|---|---|
| Destinataire | Client OIDC (`aud` = `client_id`) | API (`aud` = identifiant de l'API) |
| But | Prouver l'authentification de l'utilisateur au client | Autoriser des appels sur une API |
| Contenu typique | `iss`, `sub`, `aud`, `exp`, `iat`, `nonce`, `preferred_username` | `iss`, `sub`, `aud`, `exp`, scopes, rôles, `azp` |
| Utilisation | Créer la session côté client | En-tête `Authorization: Bearer ...` vers l'API |
| Piège | L'envoyer à l'API | L'accepter comme preuve d'identité utilisateur dans le client |

Avec Keycloak, les URL OIDC d'un realm `lab` suivent `/.well-known/openid-configuration`, `/protocol/openid-connect/auth`, `/token` et `/certs`. Le realm signe par défaut en RS256, et le `kid` de l'en-tête correspond à une entrée du JWKS. L'access token contient souvent `aud: "account"` par défaut : il faut ajouter un mapper d'audience pour y inclure l'API cible, par exemple `payments-api`, faute de quoi une API correctement configurée rejettera le jeton. Les rôles apparaissent dans `realm_access.roles` et `resource_access.<client>.roles`, les groupes dans `groups` si un mapper est configuré. Un client public reçoit un ID token avec `aud` et `azp` égaux à son `client_id` ; l'access token contient les rôles et, avec le mapper, l'audience de l'API. Les durées par défaut sont souvent de 5 minutes pour l'access token et 30 minutes de session inactive ; raccourcissez l'access token en production.

Un JWT volé reste utilisable jusqu'à expiration si l'API le vérifie hors ligne. Révoquer un refresh token ou déconnecter l'utilisateur côté IdP n'invalide pas instantanément les access tokens JWT déjà émis. On réduit la fenêtre par des durées courtes, la rotation des refresh tokens, la liaison au client (DPoP ou mTLS), une liste de révocation par `jti` ou une introspection pour les actions les plus sensibles, et la révocation des sessions IdP lors des départs. PKCE ne remplace pas la protection du stockage des jetons : il protège l'échange du code, pas le porteur du jeton.

### 6.4 Journalisation, erreurs, exploitation et Kubernetes

La journalisation doit inclure l'identifiant de requête, le `sub` ou l'identifiant interne, le `client_id`, le résultat de validation, le `kid` utilisé, le motif de rejet, l'endpoint et la latence. Ne journalisez jamais le jeton complet, un refresh token ni un code d'autorisation. Les alertes utiles portent sur le taux d'échecs de validation par API (signature, audience, expiration), les pics de `invalid_grant`, la réutilisation d'un refresh token, les échecs d'authentification administrateur, les rotations de clés inattendues et la désactivation de MFA. Pour diagnostiquer, un jeton refusé pour `aud` est souvent un problème de mapper ou de client ; un refus de signature vient souvent d'une rotation de clé non rafraîchie ou d'un mauvais realm ; une boucle de redirection révèle un `redirect_uri` ou un cookie `Secure` sur HTTP.

La rotation des clés de signature doit être coordonnée. L'IdP publie plusieurs clés pendant la transition ; les API doivent accepter les anciennes clés tant que des jetons signés avec elles ne sont pas expirés, puis les retirer. Supprimer une clé de signature avant l'expiration du dernier jeton qu'elle a signé provoque des coupures. Côté Kubernetes, OIDC sert à authentifier les humains de `kubectl`, pas les Pods : les charges utilisent des jetons de ServiceAccount projetés, éventuellement fédérés vers un cloud ou SPIFFE. Ne mélangez pas les deux plans. Avec la configuration structurée `AuthenticationConfiguration` (Kubernetes 1.30 et suivants, à vérifier selon la version), l'API server déclare l'émetteur, l'audience attendue, l'autorité de certification et le mapping des claims `username` et `groups` vers le RBAC. Un groupe OIDC n'a de pouvoir que si un `RoleBinding` ou `ClusterRoleBinding` le référence, et les jetons OIDC humains ne doivent pas être montés dans les Pods.

En environnement de hedge fund, séparez les realms ou les clients par niveau de risque (trading, reporting, back-office, administration infrastructure). Activez MFA pour les rôles privilégiés, limitez les sessions, journalisez les événements d'authentification et d'administration, et testez la révocation d'un compte désactivé dans l'IdP jusqu'à l'API. Un jeton valide signé par l'IdP n'est pas une autorisation métier : la couche API reste responsable de ses décisions et doit les journaliser.

## 5. L'application

**Mise en pratique guidée**

- **6.5 TP 5 : Flux OIDC Authorization Code + PKCE avec Keycloak et validation JWT**
  - Étapes : Objectif et prérequis · Étape 1 : Démarrer Keycloak · Étape 2 : Créer le realm, les clients, l'utilisateur et le mapper d'audience · Étape 3 : Préparer PKCE, le serveur de callback et le navigateur

## 6. La vérification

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
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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

## 6.5 TP 5 : Flux OIDC Authorization Code + PKCE avec Keycloak et validation JWT

### Objectif et prérequis

- **Objectif** : déployer un realm Keycloak local, créer un client public avec PKCE et un mapper d'audience, obtenir des jetons par Authorization Code + PKCE, valider signature/`iss`/`aud`/`exp`/`nonce`, puis démontrer des rejets (audience incorrecte, signature altérée, PKCE invalide, algorithme `none`).
- **Prérequis** : Docker ou Podman, `curl`, `jq`, `openssl`, Python 3 avec `venv`. Répertoire de travail dédié : `mkdir -p ~/tp5-oidc && cd ~/tp5-oidc`.
- **Durée indicative** : 45 à 60 minutes. Aucune connexion à un IdP réel n'est nécessaire ; tout est local.

### Étape 1 : Démarrer Keycloak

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

### Étape 2 : Créer le realm, les clients, l'utilisateur et le mapper d'audience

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

### Étape 3 : Préparer PKCE, le serveur de callback et le navigateur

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

### Étape 4 : Échanger le code avec le vérificateur PKCE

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

### Étape 5 : Valider les jetons en Python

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

### Étape 6 : Tests négatifs

**6a. Audience incorrecte.**

```bash
python3 verify_oidc.py access.jwt wrong-api || true
```

Attendu : `INVALID: InvalidAudienceError: Invalid audience`. C'est le contrôle qui empêche un jeton émis pour le portail de lecture d'être accepté par l'API de paiement.

**6b. Signature altérée.**

```bash
python3 - <<'PY'
import base64
parts = open("access.jwt", encoding="utf-8").read().strip().split(".")
sig = bytearray(base64.urlsafe_b64decode(parts[2] + "=" * (-len(parts[2]) % 4)))
sig[0] ^= 0x01
parts[2] = base64.urlsafe_b64encode(bytes(sig)).rstrip(b"=").decode()
open("access.tampered.jwt", "w", encoding="utf-8").write(".".join(parts))
PY
python3 verify_oidc.py access.tampered.jwt payments-api || true
```

Attendu : `INVALID: InvalidSignatureError: Signature verification failed`. Le payload n'est pas modifié et reste lisible, mais un octet de la signature a changé : la vérification RSA échoue.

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

### Étape 7 : Clé de signature, rotation et configuration Kubernetes/OIDC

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
<!-- DETAIL:FIN -->
