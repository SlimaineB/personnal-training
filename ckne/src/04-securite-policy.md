# Module 4 — Sécurité réseau et politiques

**Durée** : 7 h · **Objectif** : appliquer le moindre privilège réseau, chiffrer les communications, sécuriser Gateway API avec TLS et mettre en place l'identité des charges.
**Prérequis** : modules 1 à 3, TLS/PKI, notions de mTLS et OIDC.

## 4.1 NetworkPolicy : le modèle et ses pièges

Une `NetworkPolicy` s'applique aux Pods **sélectionnés** dans son namespace. Dès qu'une politique sélectionne un Pod pour une direction (Ingress ou Egress), ce Pod devient **isolé** pour cette direction : seul le trafic explicitement autorisé passe. Une politique qui ne sélectionne aucun Pod n'a aucun effet.

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny
  namespace: app
spec:
  podSelector: {}
  policyTypes: [Ingress, Egress]
```

Ce `default-deny` isole tous les Pods du namespace pour les deux directions. Il faut ensuite autoriser explicitement, y compris le **DNS**.

### Ingress et Egress

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: web-allow-front
  namespace: app
spec:
  podSelector:
    matchLabels: { app: web }
  policyTypes: [Ingress]
  ingress:
  - from:
    - namespaceSelector:
        matchLabels: { kubernetes.io/metadata.name: front }
      podSelector:
        matchLabels: { app: front }
    ports:
    - protocol: TCP
      port: 8080
  - from:
    - podSelector:
        matchLabels: { app: monitoring }
    ports:
    - protocol: TCP
      port: 9100
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: egress-dns-external
  namespace: app
spec:
  podSelector:
    matchLabels: { app: web }
  policyTypes: [Egress]
  egress:
  - to:
    - namespaceSelector:
        matchLabels: { kubernetes.io/metadata.name: kube-system }
      podSelector:
        matchLabels: { k8s-app: kube-dns }
    ports:
    - { protocol: UDP, port: 53 }
    - { protocol: TCP, port: 53 }
  - to:
    - ipBlock:
        cidr: 203.0.113.0/24
    ports:
    - { protocol: TCP, port: 443 }
```

Points clés :

- `from`/`to` sont des listes de pairs ; une entrée de `ingress`/`egress` est un **OU** de pairs et une liste de ports (ET/OU logique à maîtriser : chaque élément de `from`/`to` est un OU).
- Un `namespaceSelector` vide (`{}`) sélectionne **tous** les namespaces ; un `podSelector` vide sélectionne tous les Pods de ce namespace (et, avec `namespaceSelector`, de tous les namespaces sélectionnés). `podSelector: {}` sans `namespaceSelector` = tous les Pods du namespace de la politique.
- `ipBlock` s'applique aux IP source/destination **après** NAT pour le trafic externe, et ne peut pas exprimer de règles sur les IP internes des Pods de façon fiable dans certains CNI. `except` exclut des sous-réseaux.
- Une politique ne peut pas cibler un Service ; elle cible des IP de Pods. Un nom DNS ou un Service n'est pas un pair valide.
- `policyTypes` omis est déduit : `Ingress` si `ingress` est présent, `Egress` si `egress` est présent. Si `policyTypes` contient `Egress` sans section `egress`, tout le trafic sortant est refusé.

### Le DNS et les règles implicites

Le DNS cluster utilise généralement UDP et TCP 53 vers CoreDNS. Une politique d'egress qui n'autorise pas les deux peut casser la résolution. Les réponses UDP volumineuses peuvent basculer en TCP ; autorisez les deux protocoles. De même, si les nœuds ou les sondes kubelet doivent joindre les Pods, vérifiez l'effet des politiques sur les probes (`kubelet` vient de l'IP du nœud, souvent dans `ipBlock`) : selon le CNI, les probes peuvent être exemptées ou pas.

### La sémantique du refus

- **Défaut** : tout est autorisé.
- **Isolation** : dès qu'une politique sélectionne le Pod pour une direction, tout le reste est refusé.
- **Ajout** : les politiques s'additionnent ; une seconde politique ne « surcharge » pas la première, elle ajoute des autorisations.
- **Ports** : un port numérique ou nommé (`port: http`, le nom du port du **conteneur**) ; pas de port `0` magique.
- **Fin de vie d'une connexion** : selon le datapath, une connexion établie avant la politique peut continuer ou être coupée ; testez avec une nouvelle connexion.

## 4.2 Au-delà de NetworkPolicy : AdminNetworkPolicy et politiques L7

NetworkPolicy standard reste L3/L4 et au namespace. Des CRD étendent :

- **AdminNetworkPolicy / BaselineAdminNetworkPolicy** (Kubernetes Network Policy API, selon version) : politiques de niveau cluster par administrateur, prioritaires sur les NetworkPolicy, utiles pour imposer des règles de base que les applications ne peuvent pas contourner. Vérifiez les CRD et le support du CNI (`kubectl get crd | grep policy.networking.k8s.io`).
- **CiliumNetworkPolicy** : L7 (HTTP, gRPC, DNS), identités de sécurité (labels), règles cluster-wide (`CiliumClusterwideNetworkPolicy`), déni DNS, règles par FQDN. Attention : les règles DNS/FQDN nécessitent le proxy DNS et une gestion de cache ; une résolution changer d'IP peut ouvrir/fermer des flux.
- **Calico NetworkPolicy** : ordre, actions allow/deny/log, règles globales, règles basées sur les services applicatifs (selon édition), étiquettes.
- **Antrea NetworkPolicy** : règles L7, priorité, `ClusterNetworkPolicy`.

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: api-allow-get
  namespace: app
spec:
  endpointSelector:
    matchLabels: { app: api }
  ingress:
  - fromEndpoints:
    - matchLabels: { app: front }
    toPorts:
    - ports: [{ port: "8080", protocol: TCP }]
      rules:
        http:
        - method: GET
          path: "/api/v1/.*"
```

> **À l'examen**
> Ne confondez pas « la politique est appliquée par le CNI » et « la politique est créée ». Vérifiez que le CNI supporte l'objet (certains ignorent les CRD, d'autres exigent un mode eBPF) et lisez les événements/status. Une NetworkPolicy standard non supportée est acceptée par l'API mais n'a aucun effet : c'est un piège classique.

### Méthode de test d'une politique

1. Identifiez les labels exacts du client et du serveur (`--show-labels`), le namespace et le port réel.
2. Testez avec et sans politique, puis retirez/ajoutez une règle.
3. Utilisez `kubectl exec` depuis un Pod représentatif, pas depuis votre poste (l'IP source n'est pas la même).
4. Vérifiez le DNS séparément : une panne DNS après application d'un default-deny est souvent un oubli de port 53.
5. Contrôlez aussi le retour (Egress du serveur pour les réponses d'une connexion établie) : dans le modèle stateful L3/L4, le retour d'une connexion autorisée est permis par le suivi de connexion ; les politiques L7 et certains datapaths peuvent être plus stricts.

## 4.3 Chiffrement au niveau nœud et Pod

### Pourquoi

Les politiques autorisent, mais le transport peut être écouté sur le réseau sous-jacent (cloud, datacenter, lien inter-sites). Le chiffrement protège la confidentialité et l'intégrité en transit ; il ne remplace ni l'authentification des charges ni l'autorisation.

### Couches de chiffrement

| Couche | Exemple | Ce qui est protégé | Ce qui ne l'est pas |
|---|---|---|---|
| **Lien/nœud** | WireGuard, IPsec (Calico, Cilium, Antrea), MACsec | Tous les paquets entre nœuds, y compris Pod-to-Pod | Trafic à l'intérieur du nœud, identité applicative, autorisation |
| **Transport applicatif** | TLS, mTLS entre charges | Contenu applicatif de bout en bout | Métadonnées réseau, disponibilité, autorisation |
| **Maillage** | Istio/Linkerd mTLS automatique | Identité de charge via certificats, chiffrement | Configuration, autorisation à définir, hors maillage |
| **Chiffrement de volume** | CSI/LUKS | Données au repos | Trafic |

### WireGuard/IPsec dans les CNI

Cilium propose `encryption.enabled` avec `encryption.type: wireguard` ou `ipsec` (selon version/plateforme). Calico propose WireGuard (`felixconfiguration`: `wireguardEnabled`, `wireguardEnabledV6`) ou IPsec. Vérifiez l'état et les interfaces :

```bash
# WireGuard côté nœud
sudo wg show
ip -br link show type wireguard
sudo ip xfrm state | head
# Cilium
kubectl -n kube-system exec ds/cilium -- cilium status | grep -i encryption
kubectl -n kube-system get cm cilium-config -o yaml | grep -iE 'encrypt|wireguard|ipsec'
# Calico
kubectl get felixconfiguration default -o yaml | grep -iE 'wireguard|ipsec|encryption'
kubectl -n kube-system get ds calico-node -o yaml | grep -i wireguard
```

Points d'attention : MTU réduite (module 1), compatibilité noyau, performances CPU, clés et rotation, trafic entre Pods du même nœud (souvent non chiffré par WireGuard de nœud), trafic vers l'extérieur du cluster (à chiffrer au niveau applicatif/TLS), et journaux/observabilité qui peuvent voir le trafic avant chiffrement.

### Se souvenir du modèle de menace

Le chiffrement de nœud empêche l'écoute passive sur le réseau physique. Il ne stoppe pas un nœud compromis (qui détient les clés), ni une erreur d'autorisation entre deux charges légitimes, ni une fuite de données applicatives. mTLS/SPIFFE y répondent en liant le certificat à l'identité de la charge.

## 4.4 TLS pour Gateway API

Gateway API sépare le certificat (Secret TLS) de la route. Un listener HTTPS référence un Secret contenant `tls.crt` et `tls.key` ; le contrôleur le charge dans son dataplane. En production, cert-manager émet et renouvelle les certificats ; sans lui, le Secret doit être créé et renouvelé manuellement.

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: secure-gw
  namespace: demo
spec:
  gatewayClassName: envoy-gateway
  listeners:
  - name: https
    protocol: HTTPS
    port: 443
    tls:
      mode: Terminate
      certificateRefs:
      - kind: Secret
        name: web-tls
    allowedRoutes:
      namespaces:
        from: Same
```

Pour le **TLS passthrough**, le listener est `protocol: TLS` et `tls.mode: Passthrough` ; le contrôleur ne déchiffre pas et ne peut pas router sur le SNI/path. Utilisez `TLSRoute` (selon CRD) pour router par SNI. Pour mTLS vers le backend, utilisez `BackendTLSPolicy` (selon version/contrôleur) qui indique le nom de serveur et la CA et vérifie le certificat du backend. Vérifiez la disponibilité de ces ressources :

```bash
kubectl get crd | grep -E 'backendtlspolicies|tlsroutes|grpcroutes'
kubectl -n demo get gateway secure-gw -o yaml | grep -A20 status
kubectl -n demo describe gateway secure-gw
# Vérifier le certificat servi
openssl s_client -connect <adresse-gw>:443 -servername web.example.com -showcerts </dev/null 2>/dev/null | openssl x509 -noout -subject -issuer -dates -ext subjectAltName
```

### Pièges TLS

- Le Secret doit être dans le **namespace du Gateway** (ou autorisé par un `ReferenceGrant` selon le contrôleur) et contenir les clés `tls.crt`/`tls.key` ; un Secret de mauvaise forme donne un listener `InvalidCertificateRef`.
- Le nom DNS demandé doit figurer dans les SAN du certificat ; sinon le client échoue même si le routage est bon.
- Les certificats expirés sont une panne de « réseau » classique en examen : vérifiez `notAfter`.
- Le listener doit être `Programmed` et la route attachée (`Accepted`), et le protocole backend correct (`appProtocol`, `BackendTLSPolicy`).
- Rediriger HTTP vers HTTPS sans certificat valide peut masquer le problème ; testez les deux schémas.

## 4.5 Identité des charges : SPIFFE/SPIRE et mTLS

Les certificats de charges (workload identity) donnent une identité forte, renouvelable et courte durée à chaque charge, indépendante des IP et des noms. **SPIFFE** définit le modèle : un identifiant `spiffe://<trust-domain>/<path>` et un document X.509-SVID/JWT-SVID. **SPIRE** est l'implémentation : un serveur (CA, registre) et des agents sur chaque nœud attestent les charges (par sélecteur : Kubernetes namespace/service account/Pod labels) et délivrent les SVID.

### Modèle

```text
Pod → agent SPIRE (socket Workload API) → SVID X.509/JWT
Sélecteurs : k8s:ns:app, k8s:sa:web, k8s:pod-label:app=web
Trust domain : example.org
```

Le serveur SPIRE ne signe que les identités enregistrées ; l'agent vérifie l'attestation du nœud et expose la Workload API (volume monté ou Unix socket) aux Pods autorisés. Les SVID sont renouvelés automatiquement avant expiration.

### Exemple de registration

```yaml
apiVersion: spire.spiffe.io/v1alpha1
kind: ClusterSPIFFEID
metadata:
  name: web
spec:
  spiffeIDTemplate: "spiffe://example.org/ns/{{ .PodMeta.Namespace }}/sa/{{ .PodSpec.ServiceAccountName }}"
  podSelector:
    matchLabels: { app: web }
  workloadSelectorTemplates:
  - "k8s:ns:app"
  - "k8s:sa:web"
```

Selon l'installation, ces objets sont fournis par le SPIFFE CSI driver ou par le contrôleur SPIRE. Vérifiez la présence du socket et l'identité vue par l'application :

```bash
kubectl -n spire get pods
kubectl get crd | grep -i spiffe
kubectl -n app exec deploy/web -- ls -l /run/spire/sockets 2>/dev/null
# Exemple avec spiffe-helper ou une app qui expose son SVID
openssl x509 -in /run/spiffe/certs/svid.pem -noout -subject -dates -ext subjectAltName 2>/dev/null
```

Les identités SPIFFE s'intègrent à Envoy/Istio, Linkerd, Cilium (mutual auth via mTLS), et aux applications via bibliothèques. Un maillage (Istio, Linkerd) fournit souvent son propre système de certificats et d'identités ; l'examen attend que vous sachiez **ce que fait mTLS** et comment vérifier la configuration, pas que vous déployiez SPIRE de zéro.

> **À l'examen**
> mTLS = authentification mutuelle : le client vérifie le serveur et le serveur vérifie le client. Une erreur classique est un client qui présente un certificat dont l'identité n'est pas autorisée par la politique (mauvaise ServiceAccount, mauvais trust domain, SAN absent). Lisez les logs du proxy et la politique d'autorisation.

## 4.6 Authentification et autorisation au niveau Pod

Trois couches complémentaires :

| Couche | Question | Outil |
|---|---|---|
| **Authentification** | Qui est la charge ? | mTLS, SPIFFE, JWT/OIDC, service account tokens |
| **Autorisation** | Que peut-elle faire ? | politiques d'autorisation L7 (Istio `AuthorizationPolicy`, Cilium L7, OPA/Kyverno), RBAC pour l'API Kubernetes |
| **Audit** | Qui a fait quoi ? | logs d'accès, audit Kubernetes, télémétrie L7 |

### ServiceAccounts et jetons

Un Pod s'exécute avec un ServiceAccount. Le jeton projeté (audience, expiration) permet l'authentification auprès de l'API Kubernetes et auprès de services externes (OIDC federation). Ne montez pas de jetons inutiles (`automountServiceAccountToken: false`), utilisez des audiences et des durées courtes, et n'accordez pas de RBAC excessif. Le réseau ne doit pas être le seul contrôle : un Pod autorisé par NetworkPolicy peut quand même appeler l'API avec trop de droits.

### Politiques d'autorisation L7

Avec Istio, `AuthorizationPolicy` s'applique après l'authentification mTLS :

```yaml
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: api-only-front
  namespace: app
spec:
  selector:
    matchLabels: { app: api }
  action: ALLOW
  rules:
  - from:
    - source:
        principals: ["cluster.local/ns/front/sa/front"]
    to:
    - operation:
        methods: ["GET"]
        paths: ["/api/v1/*"]
```

`principals` correspond à l'identité SPIFFE du maillage (`cluster.local/ns/<ns>/sa/<sa>`), pas à une IP. C'est un contrôle L7 plus fin que NetworkPolicy : méthode HTTP, chemin, en-tête, audience JWT. Vérifiez le mode du maillage (`STRICT` mTLS), la politique à l'échelle du namespace/mesh, et les logs du proxy.

Avec Cilium, les règles L7 dans `CiliumNetworkPolicy` (comme vu plus haut) s'appuient sur l'identité des endpoints (labels) et le proxy Envoy intégré. Avec OPA/Kyverno, on étend l'admission et parfois l'autorisation applicative ; ne confondez pas admission (création d'objets) et autorisation réseau.

```bash
kubectl get peerauthentications,authorizationpolicies -A 2>/dev/null
kubectl get pods -A | grep -E 'istiod|ztunnel|linkerd'
kubectl -n app exec deploy/web -- ls /var/run/secrets/tokens 2>/dev/null
kubectl auth can-i --as=system:serviceaccount:app:web get pods -n app
```

## 4.7 TP 4 — Zéro confiance, TLS et identité de charge

**Objectif** : mettre en place un modèle deny-by-default, exposer en HTTPS, chiffrer les communications et vérifier l'identité.
**Durée** : 2 h. **Lab** : kind/k3s avec CNI supportant NetworkPolicy (Calico/Cilium), cert-manager facultatif, un contrôleur Gateway API et, si possible, Istio ou Cilium pour mTLS/L7.

### Partie A — NetworkPolicy

1. Créez trois namespaces `front`, `app`, `data` et déployez un Pod `client` dans `front`, un Service `web` dans `app`, un Pod `db` dans `data`. Testez les flux initiaux.
2. Appliquez un `default-deny` Ingress/Egress dans `app`. Vérifiez que le DNS est cassé, puis ajoutez l'autorisation DNS vers `kube-system` (UDP/TCP 53). Vérifiez que le DNS fonctionne à nouveau mais que le Service web est injoignable.
3. Autorisez l'Ingress vers `web` depuis `front` uniquement sur le port du conteneur. Testez depuis `front` et depuis `data` (doit échouer). Ajoutez l'Egress du Pod `db` uniquement vers le Pod `web` et le DNS ; testez.
4. Écrivez une politique qui autorise par `ipBlock` une source externe (un Pod sur le réseau du lab), vérifiez la différence entre `ipBlock` et `namespaceSelector`. Documentez la sémantique d'addition des politiques.

### Partie B — TLS et Gateway

5. Créez un certificat auto-signé pour `web.example.com` (ou cert-manager avec un ClusterIssuer de lab) et un Secret TLS dans le namespace du Gateway. Créez un listener HTTPS et une HTTPRoute. Testez avec `curl --resolve` et vérifiez la chaîne avec `openssl s_client`.
6. Supprimez le certificat ou rendez-le invalide (mauvais nom) ; observez les conditions du Gateway et les erreurs du contrôleur. Réparez.
7. Ajoutez une redirection HTTP→HTTPS et vérifiez qu'elle ne crée pas de boucle. Testez le mode `TLS` passthrough si le contrôleur le supporte, et comparez les possibilités de routage.

### Partie C — mTLS et identité

8. Si le lab dispose d'un maillage : activez `STRICT` mTLS, créez une `AuthorizationPolicy` qui n'autorise que le ServiceAccount `front` sur `GET /`, vérifiez qu'un autre appel est refusé (403) et lisez les logs. Sinon, déployez SPIRE si possible, ou décrivez précisément les sélecteurs et le socket Workload API attendus pour `app:web`.
9. Vérifiez le certificateur et l'identité présentés (SAN/SPIFFE), la durée de vie, et testez l'échec avec un certificat d'un autre trust domain.
10. Rédigez une conclusion : quel contrôle protège contre l'écoute réseau, quel contrôle contre l'usurpation, quel contrôle contre une erreur d'autorisation applicative.

### Critères de réussite

- [ ] Le default-deny isole réellement les Pods et le DNS est autorisé explicitement.
- [ ] Vous avez démontré qu'une politique additionnelle n'écrase pas les autres.
- [ ] Le Gateway sert un certificat valide, les conditions sont lues, et la redirection fonctionne sans boucle.
- [ ] Vous avez distingué chiffrement de nœud, mTLS et autorisation L7.
- [ ] Vous avez identifié les identités (ServiceAccount, SPIFFE) et vérifié un refus.

## 4.8 Quiz

1. Que se passe-t-il dès qu'une NetworkPolicy sélectionne un Pod en Ingress sans règle `ingress` ?
2. Pourquoi un `namespaceSelector: {}` combiné à un `podSelector: {}` n'a-t-il pas la même portée qu'un `podSelector: {}` seul ?
3. Une politique d'egress autorise `port: 53` en UDP seulement. Quel scénario casse et comment le corriger ?
4. Pourquoi WireGuard entre nœuds ne protège-t-il pas le trafic entre deux Pods du même nœud ? Comment couvrir ce cas ?
5. Que vérifiez-vous quand un listener Gateway HTTPS est en `InvalidCertificateRef` ?
6. Quelle est la différence entre une `AuthorizationPolicy` Istio et une NetworkPolicy Kubernetes ?
7. Comment un ServiceAccount de Pod peut-il être utilisé pour s'authentifier auprès d'un service externe sans partager de secret statique ?

<details>
<summary>Réponses</summary>

1. Le Pod devient isolé pour l'Ingress : tout trafic entrant est refusé, y compris depuis son namespace, sauf si une autre politique l'autorise.
2. `namespaceSelector: {}` sélectionne tous les namespaces ; combiné à `podSelector: {}`, il autorise tous les Pods de tous les namespaces. `podSelector: {}` seul limite aux Pods du namespace de la politique.
3. Les réponses DNS dépassant la taille UDP peuvent basculer en TCP, et certains résolveurs ou clients essaient TCP ; la résolution échoue ou est lente. Autorisez UDP et TCP sur 53, et vérifiez les serveurs/search.
4. WireGuard de nœud chiffre les paquets qui traversent l'interface WireGuard entre nœuds ; le trafic local entre Pods d'un même nœud passe par le bridge/veth et n'emprunte pas ce tunnel. Pour le couvrir : chiffrement de Pod à Pod (mTLS applicatif, maillage, IPsec en mode transport si supporté, ou chiffrement de la charge applicative).
5. L'existence du Secret dans le bon namespace, les clés `tls.crt`/`tls.key`, la validité et le SAN du certificat, les droits du contrôleur, et si le contrôleur accepte ce Secret (référence autorisée).
6. NetworkPolicy opère en L3/L4 sur des IP/ports/labels de Pods et ne voit pas HTTP. `AuthorizationPolicy` opère en L7 sur l'identité mTLS et les attributs de requête (méthode, chemin, en-têtes, JWT), après authentification par le maillage.
7. Par jetons projetés à audience et durée de vie courtes (OIDC federation) : le service externe fait confiance à l'émetteur Kubernetes pour l'audience donnée, le Pod présente le jeton, sans secret statique partagé.
</details>
