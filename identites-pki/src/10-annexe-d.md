# Annexe D : Aide-mémoire des commandes

<!-- ESSENTIEL:DEBUT -->
## En bref

Cet aide-mémoire regroupe les commandes utilisées dans le cours. Les chemins, noms de fichiers et options varient selon les versions et les systèmes : vérifiez avec `--help` ou `--version` avant de copier en production. Sauf mention contraire, les exemples sont destinés à un laboratoire local et ne contiennent aucun secret réel. **Note versions** : pour la vérification hors ligne, `openssl verify` utilise `-CRLfile`. Pour `s_server`/`s_client`, les options CRL peuvent s'appeler `-CRL <fichier>` et `-crl_check` selon la version (OpenSSL 3.0.2 notamment) ; vérifiez `openssl s_client -help | grep -i crl` et adaptez. Ne désactivez jamais la vérification pour « faire passer » un test.

## Parcours du chapitre

- D.1 OpenSSL : certificats, TLS, mTLS, révocation
- D.2 Vault / OpenBao : secrets, politiques, Transit, PKI
- D.3 SPIRE / SPIFFE
- D.4 Keycloak, OIDC et validation JWT
- D.5 KMS, HSM et SoftHSM
- D.6 Kubernetes, cert-manager et vérifications
- D.7 Diagnostics et nettoyage
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Cet aide-mémoire regroupe les commandes utilisées dans le cours. Les chemins, noms de fichiers et options varient selon les versions et les systèmes : vérifiez avec `--help` ou `--version` avant de copier en production. Sauf mention contraire, les exemples sont destinés à un laboratoire local et ne contiennent aucun secret réel.

## D.1 OpenSSL : certificats, TLS, mTLS, révocation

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

## D.2 Vault / OpenBao : secrets, politiques, Transit, PKI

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
  -x509SVIDTTL 120 -jwtSVIDTTL 300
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
<!-- DETAIL:FIN -->
