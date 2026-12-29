# Version condensée — Identités, secrets & PKI

Lecture 5 minutes. Chaque idée renvoie à la section complète correspondante.

## L'essentiel en 7 idées

### 1. Identité, authentification, autorisation et audit
Une identité est la représentation vérifiable d'un humain, d'un service ou d'une machine. L'authentification (AuthN) la prouve, l'autorisation (AuthZ) décide de ce qu'elle peut faire, l'audit journalise les actions et l'administration gère les droits. Comme un badge d'immeuble, un badge valide n'ouvre pas toutes les portes : une identité utile est vérifiable, courte, révocable, journalisée et restaurable.

[Approfondir : Quatre fonctions →](cours-complet.html#11-les-quatre-fonctions-de-securite-authn-authz-audit-administration)

### 2. Identités non humaines
Une identité non humaine (NHI, Non-Human Identity) est portée par un service, un pod Kubernetes (groupe de conteneurs) ou une machine. Un moteur de trading doit avoir sa propre clé, comme un livreur avec une clé nominative et non le passe-partout de l'immeuble. Ces identités vivent plus longtemps et ont plus de droits que les humains : réduisez comptes partagés, jetons permanents et clés en dur au profit d'identités courtes.

[Approfondir : Identités non humaines →](cours-complet.html#13-identites-non-humaines-nhi-le-vrai-centre-de-gravite)

### 3. PKI, certificats et usages
La PKI (Public Key Infrastructure, infrastructure à clés publiques) émet et révoque des certificats. Une autorité de certification (CA) racine hors ligne signe des CA intermédiaires qui délivrent les feuilles ; le SAN (Subject Alternative Name) liste les noms DNS (Domain Name System) ou IP (Internet Protocol) valides et l'EKU (Extended Key Usage) précise l'usage, serveur ou client. Sans SAN, un certificat est refusé : préférez une PKI courte et automatisée aux certificats auto-signés.

[Approfondir : PKI et CA →](cours-complet.html#21-concevoir-une-hierarchie-de-ca-et-le-cycle-de-vie)

### 4. mTLS
mTLS (mutual TLS, TLS mutuel) est une poignée de main TLS — le protocole qui chiffre la connexion — où le client et le serveur présentent chacun un certificat et vérifient chaîne, nom, usage, date et révocation de l'autre. Chacun prouve son identité avant d'échanger. Mais mTLS prouve l'appelant, pas ce qu'il peut lire : l'autorisation métier reste séparée, fondée sur l'identité de la charge.

[Approfondir : mTLS →](cours-complet.html#24-mtls-authentifier-le-client-sans-se-tromper)

### 5. Coffre, politiques et secrets dynamiques
Un coffre comme Vault ou OpenBao chiffre et journalise les secrets ; on l'administre avec des jetons nominatifs et des politiques par chemin, pas avec le root token (jeton total), réservé à l'initialisation. Chaque lecture crée un bail (lease) avec un TTL (Time To Live, durée de vie) révocable ; un secret dynamique est un identifiant généré à la demande, comme une clé d'hôtel jetable. Le secret zéro (bootstrap) vient d'une identité de charge vérifiée, jamais d'un mot de passe en dur.

[Approfondir : Secrets Vault →](cours-complet.html#35-moteurs-de-secrets-kv-v2-dynamique-transit-pki)

### 6. SPIFFE/SPIRE et SVID
SPIFFE (Secure Production Identity Framework for Everyone) définit un espace de noms d'identités de charges (trust domain), et SPIRE émet un SPIFFE ID et un SVID (SPIFFE Verifiable Identity Document), certificat X.509 (format standard) ou jeton signé JWT (JSON Web Token), via une API locale. Un agent SPIRE vérifie l'attestation (preuve d'identité) de la charge avant de lui remettre ce certificat. Supprimer une entrée SPIRE n'invalide pas un SVID déjà émis : combinez TTL courts et révocation.

[Approfondir : SPIFFE et SVID →](cours-complet.html#42-spiffe-trust-domains-identifiants-svid-et-bundles)

### 7. OAuth, OIDC, PKCE et JWT
OAuth 2.0 est un protocole d'autorisation qui délègue l'accès à une API (interface applicative), OIDC (OpenID Connect) ajoute l'authentification en renvoyant un ID token (jeton d'identité), et PKCE (Proof Key for Code Exchange) protège l'échange du code d'autorisation. Un JWT est un jeton signé validé via un JWKS (JSON Web Key Set) sur signature, émetteur (iss), audience (aud), expiration (exp) et algorithme (alg). Un JWT volé reste valable jusqu'à expiration : utilisez Authorization Code + PKCE et gardez l'ID token côté client.

[Approfondir : Valider un JWT →](cours-complet.html#63-valider-un-jwt-et-un-id-token-correctement)

## Les 5 pièges à éviter

- Croire qu'un Secret Kubernetes est un coffre : c'est du base64 (encodage) dans etcd (stockage clé-valeur du cluster) ; chiffrez etcd et restreignez le RBAC (contrôle d'accès par rôles).
- Certificat avec CN (Common Name) seul ou auto-signé par service : imposez SAN/EKU, racine hors ligne et intermédiaire.
- Root token ou politique `read` sur tout le KV (clé-valeur) : jetons courts, chemins par application et environnement, test du `403`.
- Confondre mTLS et autorisation, ou croire qu'une entrée SPIRE supprimée révoque le SVID : décision séparée, TTL courts et révocation.
- Décoder un JWT sans le valider ou accepter un ID token comme access token (jeton d'accès) : validez signature JWKS, `iss`, `aud`, `exp`, `alg`.

## Si vous ne retenez que cinq choses

- Une identité ne vaut que si elle est vérifiable, courte, révocable, journalisée et restaurable.
- mTLS prouve l'appelant ; l'autorisation métier reste séparée.
- Root token et secrets statiques restent l'exception ; privilégiez politiques, baux et secrets dynamiques.
- Séparez KEK (clé de chiffrement de clé) et DEK (clé de chiffrement de données) avec une AAD (Additional Authenticated Data) liée au contexte : rotation sans rechiffrer.
- En incident : préserver, confiner, révoquer, corriger, puis prouver par des tests de refus et de restauration.
