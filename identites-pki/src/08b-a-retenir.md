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
