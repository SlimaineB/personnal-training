# Annexe E : Corrigés des TP et de l'examen

<!-- ESSENTIEL:DEBUT -->
## En bref

Cette annexe fournit les résultats attendus, les points de contrôle et les corrigés détaillés. Les sorties exactes peuvent varier selon les versions de logiciels et les noms d'utilisateurs ; ce qui compte est le comportement de sécurité démontré. Les corrigés d'examen proposent une réponse complète ; toute réponse équivalente correctement justifiée doit être acceptée. - **Ordre de la chaîne** : le fichier envoyé par le serveur doit contenir feuille puis intermédiaire (racine optionnelle mais utile pour diagnostic). `openssl verify` hors ligne exige `-untrusted intermediate.crt` si l'intermédiaire n'est pas dans le fichier de confiance.
- **SAN vs CN** : un certificat avec seulement `CN=payments.lab.internal` peut être refusé par les clients modernes ; le SAN est obligatoire. Le nom testé doit correspondre exactement (DNS, IP, `localhost`).
- **Usages** : un certificat serveur sans `serverAuth` ou un certificat client sans `clientAuth` échoue selon le client ; ne mettez pas `CA:TRUE` sur une feuille.
- **CRL** : la CRL doit être signée par l'émetteur du certificat révoqué et à jour. Une CRL expirée ou un contrôle non activé ne révoque rien. Selon la version d'OpenSSL, `s_server`/`s_client` attendent `-CRL <fichier> -crl_check` ; `openssl verify` utilise `-CRLfile`. Vérifiez l'aide de votre version.
- **Erreurs fréquentes** : `openssl ca` échoue si `index.txt`, `serial` ou `crlnumber` manquent ou si le CSR a déjà été signé (`TXT_DB error number 2`). Vérifiez la section `[ca]` et `default_ca` du fichier de config.

## Parcours du chapitre

- E.1 TP 1 : CA locale, certificats, mTLS et révocation
- E.2 TP 2 : Vault en lab : KV v2, AppRole, Transit, PKI, audit, scellement
- E.3 TP 3 : SPIRE local : entrées, SVID, refus et rotation
- E.4 TP 4 : Enveloppe KEK/DEK avec OpenBao Transit et SoftHSM2
- E.5 TP 5 : OIDC Authorization Code + PKCE avec Keycloak
- E.6 TP 6 : Projet final : plateforme de données de marché
- E.7 Corrigé de l'examen final
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Cette annexe fournit les résultats attendus, les points de contrôle et les corrigés détaillés. Les sorties exactes peuvent varier selon les versions de logiciels et les noms d'utilisateurs ; ce qui compte est le comportement de sécurité démontré. Les corrigés d'examen proposent une réponse complète ; toute réponse équivalente correctement justifiée doit être acceptée.

## E.1 TP 1 : CA locale, certificats, mTLS et révocation

### Résultats attendus par étape

| Étape | Résultat attendu | Point de contrôle |
|---|---|---|
| 1. Racine | `root/root.crt` auto-signé, `CA:TRUE`, `pathlen:0` ou contrainte adaptée, `keyUsage` incluant `keyCertSign, cRLSign`. | `openssl x509 -in root/root.crt -noout -text` montre `CA:TRUE` et les usages. La clé racine reste hors ligne. |
| 2. Intermédiaire | CSR signé par la racine avec `basicConstraints=critical,CA:TRUE,pathlen:0` et `keyUsage=critical,keyCertSign,cRLSign`. | `openssl verify -CAfile root/root.crt intermediate/intermediate.crt` retourne `OK`. L'intermédiaire est envoyé par le serveur avec le certificat feuille. |
| 3. Serveur | Certificat serveur signé par l'intermédiaire, `CA:FALSE`, EKU `serverAuth`, SAN `DNS:payments.lab.internal` (et éventuellement IP). | `openssl x509 -ext subjectAltName` affiche le SAN ; `openssl verify -CAfile root/root.crt -untrusted intermediate/intermediate.crt server/server.crt` retourne `OK`. |
| 4. Client | Certificat client signé via `openssl ca` avec `clientAuth`, sujet `alice.payments.lab.internal` ; base `index.txt` mise à jour, numéro de série `1000`. | `openssl x509 -in client/client.crt -noout -subject -issuer -ext extendedKeyUsage` ; `openssl verify ... client/client.crt` OK. |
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

## E.2 TP 2 : Vault en lab : KV v2, AppRole, Transit, PKI, audit, scellement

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

## E.3 TP 3 : SPIRE local : entrées, SVID, refus et rotation

### Résultats attendus par étape

| Étape | Résultat attendu | Point de contrôle |
|---|---|---|
| 1. Binaires | `spire-server -version` et `spire-agent -version` répondent ; répertoires de config et sockets propres. | Aucun autre processus SPIRE (`pgrep -a spire`) ; ports/sockets libres. |
| 2. Serveur | Socket serveur créé, `spire-server bundle show -format pem > bundle.crt` produit un certificat PEM. | `bundle.crt` est un certificat valide de trust domain `example.org` (ou celui de votre config). |
| 3. Agent | Join token généré, agent attesté, socket agent créé, `spire-server agent list` montre l'agent. | `AGENT_ID` récupéré dynamiquement depuis `agent list` ; ne pas coder en dur l'identifiant du join token. |
| 4. Entrée | Entrée créée avec `-parentID "$AGENT_ID"`, `-spiffeID spiffe://example.org/workload/payments`, sélecteur UID, TTL X.509 120 s, JWT 300 s. | `spire-server entry show` affiche l'entrée et les sélecteurs. |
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

## E.4 TP 4 : Enveloppe KEK/DEK avec OpenBao Transit et SoftHSM2

### Résultats attendus par étape

| Étape | Résultat attendu | Point de contrôle |
|---|---|---|
| 1. OpenBao | Conteneur `openbao-tp4` en mode dev, `bao version` répond, Transit activé, clé `envelope` AES-256-GCM version 1. | `bao read transit/keys/envelope` affiche `type: aes256-gcm96`, `latest_version: 1`. |
| 2. Politiques | `envelope-encrypt` autorise uniquement `transit/encrypt/envelope` ; `envelope-decrypt` uniquement `transit/decrypt/envelope` ; jetons distincts TTL 30 min. | `bao policy read` ; jetons non affichés et `tokens.txt` en `chmod 600`. |
| 3. Enveloppe | DEK AES 256 bits générée localement, données chiffrées en AES-256-GCM avec AAD dans `payload.bin` (nonce + ciphertext + tag), DEK enveloppée par Transit (`vault:v1:...`/`bao:v1:...`) dans `dek.wrapped`, `dek.bin` détruit (`shred -u`) ; l'AAD n'est pas stockée dans les fichiers. | Le déchiffrement local avec la DEK fonctionne ; la DEK en clair n'existe plus sur disque. |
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

## E.5 TP 5 : OIDC Authorization Code + PKCE avec Keycloak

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

## E.6 TP 6 : Projet final : plateforme de données de marché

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

### Partie 1 : QCM (20 points)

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

### Partie 2 : Vrai/faux justifié (20 points)

1. **Faux.** Un certificat client valide prouve l'identité de la charge et éventuellement son droit d'appeler l'API, mais pas le droit de lire les positions d'un utilisateur donné. Il faut aussi un jeton utilisateur valide avec la bonne audience et des autorisations métier (rôles/scopes, tenant, contrôle d'accès). Un certificat partagé ou trop large ne doit pas donner accès aux données de tous les utilisateurs.
2. **Faux.** PKCE protège l'échange du code d'autorisation ; il ne remplace ni la vérification de l'audience, ni de l'émetteur, ni de la signature. Un jeton émis par un autre émetteur ou destiné à une autre API doit être refusé par l'API.
3. **Faux.** Supprimer un secret dans le coffre n'invalide pas automatiquement les copies en cache, les sessions, les access tokens JWT déjà émis, les en-têtes de processus, les sauvegardes ou les consommateurs oubliés. Il faut révoquer/désactiver, faire tourner, propager (CRL, JWKS, sessions), vérifier les usages et nettoyer les persistances.
4. **Faux.** La KEK ne chiffre que la DEK (enveloppe) ; la rotation de KEK nécessite un `rewrap` des DEK, pas un rechiffrement de toutes les données métier. On conserve les anciennes versions de KEK le temps de la migration.
5. **Vrai.** Une preuve de maîtrise repose sur un test réel, daté, avec des journaux et des actions correctives suivies ; une politique annuelle non testée ne démontre pas que la rotation fonctionne ni que le service reste disponible. La fréquence doit être justifiée par le risque et l'automatisation.

Barème : 4 points par item (1 point pour le Vrai/Faux correct, 3 points pour une justification complète et exacte ; justification partielle : 1 à 2 points).

### Partie 3 : Questions courtes (30 points)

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

### Partie 4 : Cas pratiques (30 points)

#### Cas 1 : Certificat expiré pendant la séance (15 points)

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

#### Cas 2 : Fuite de configuration OIDC (15 points)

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
<!-- DETAIL:FIN -->
