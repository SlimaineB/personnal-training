# Annexe B : Checklists et modèles YAML

<!-- ESSENTIEL:DEBUT -->
## En bref

- [ ] J'ai noté l'état initial (objets, métriques, captures) et la commande de retour arrière.
- [ ] Je travaille sur le bon contexte (`kubectl config current-context`) et le bon namespace.
- [ ] Le CNI supporte les objets que je vais créer (NetworkPolicy standard, CRD L7, egress gateway).
- [ ] Je n'annonce aucun préfixe public par erreur ; les plages sont réservées.
- [ ] Mes changements DNS / Gateway / politiques sont testés depuis un Pod, pas seulement depuis mon poste.
- [ ] Je n'expose pas de Secret ni de données sensibles dans les logs, traces ou annotations.
- [ ] Les certificats ont un SAN correct et ne sont pas proches de l'expiration.
- [ ] Je sais quelle commande prouvera que le changement fonctionne. - [ ] `kubectl get pod -o wide`, `describe`, événements.
- [ ] Namespace réseau du Pod, interfaces, routes, DNS (`/etc/resolv.conf`).
- [ ] Joignabilité IP du Pod, puis nom du Service, puis nom du Pod.
- [ ] EndpointSlices prêtes et ports corrects.
- [ ] NetworkPolicy dans le namespace du client et du serveur, y compris le DNS.
- [ ] Composants CNI en bonne santé, logs sans erreur, pas d'IPAM épuisé.
- [ ] Règles kube-proxy/eBPF pour le Service, compteurs, conntrack.
- [ ] MTU et pertes de gros paquets (`ping -M do`, compteurs d'interface).
- [ ] Capture sur le client, sur le nœud, dans le namespace du serveur.
- [ ] Si le nom échoue et l'IP fonctionne : DNS ; si l'IP du Pod fonctionne et le Service non : datapath Service.

## Parcours du chapitre

- B.1 Checklist avant de modifier un cluster
- B.2 Checklist de diagnostic réseau
- B.3 Modèle : Service, Deployment et NetworkPolicy
- B.4 Modèle : Gateway API avec TLS et redirection
- B.5 Modèle : Pod multi-interface
- B.6 Modèle : Egress gateway Cilium
- B.7 Modèle : PromQL d'alerte
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
## B.1 Checklist avant de modifier un cluster

- [ ] J'ai noté l'état initial (objets, métriques, captures) et la commande de retour arrière.
- [ ] Je travaille sur le bon contexte (`kubectl config current-context`) et le bon namespace.
- [ ] Le CNI supporte les objets que je vais créer (NetworkPolicy standard, CRD L7, egress gateway).
- [ ] Je n'annonce aucun préfixe public par erreur ; les plages sont réservées.
- [ ] Mes changements DNS / Gateway / politiques sont testés depuis un Pod, pas seulement depuis mon poste.
- [ ] Je n'expose pas de Secret ni de données sensibles dans les logs, traces ou annotations.
- [ ] Les certificats ont un SAN correct et ne sont pas proches de l'expiration.
- [ ] Je sais quelle commande prouvera que le changement fonctionne.

## B.2 Checklist de diagnostic réseau

- [ ] `kubectl get pod -o wide`, `describe`, événements.
- [ ] Namespace réseau du Pod, interfaces, routes, DNS (`/etc/resolv.conf`).
- [ ] Joignabilité IP du Pod, puis nom du Service, puis nom du Pod.
- [ ] EndpointSlices prêtes et ports corrects.
- [ ] NetworkPolicy dans le namespace du client et du serveur, y compris le DNS.
- [ ] Composants CNI en bonne santé, logs sans erreur, pas d'IPAM épuisé.
- [ ] Règles kube-proxy/eBPF pour le Service, compteurs, conntrack.
- [ ] MTU et pertes de gros paquets (`ping -M do`, compteurs d'interface).
- [ ] Capture sur le client, sur le nœud, dans le namespace du serveur.
- [ ] Si le nom échoue et l'IP fonctionne : DNS ; si l'IP du Pod fonctionne et le Service non : datapath Service.

## B.3 Modèle : Service, Deployment et NetworkPolicy

```yaml
apiVersion: v1
kind: Service
metadata:
  name: web
  namespace: app
spec:
  selector:
    app: web
  ports:
  - name: http
    port: 80
    targetPort: http
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: web
  namespace: app
spec:
  podSelector:
    matchLabels:
      app: web
  policyTypes: [Ingress, Egress]
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: front
      podSelector:
        matchLabels:
          app: front
    ports:
    - protocol: TCP
      port: 8080
  egress:
  - to:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: kube-system
    ports:
    - protocol: UDP
      port: 53
    - protocol: TCP
      port: 53
```

Le `targetPort` est ici un **nom de port** du conteneur (`http`), ce qui évite de désynchroniser Service et Pod. Le port de la politique est le port du **Pod**, pas le port du Service.

## B.4 Modèle : Gateway API avec TLS et redirection

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: app-gw
  namespace: app
spec:
  gatewayClassName: envoy-gateway
  listeners:
  - name: http
    protocol: HTTP
    port: 80
    allowedRoutes:
      namespaces:
        from: Same
  - name: https
    protocol: HTTPS
    port: 443
    tls:
      mode: Terminate
      certificateRefs:
      - kind: Secret
        name: app-tls
    allowedRoutes:
      namespaces:
        from: Same
---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: app
  namespace: app
spec:
  parentRefs:
  - name: app-gw
  hostnames:
  - app.example.com
  rules:
  - matches:
    - path:
        type: PathPrefix
        value: /
    filters:
    - type: RequestRedirect
      requestRedirect:
        scheme: https
        statusCode: 301
---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: app-https
  namespace: app
spec:
  parentRefs:
  - name: app-gw
  hostnames:
  - app.example.com
  rules:
  - matches:
    - path:
        type: PathPrefix
        value: /
    backendRefs:
    - name: web
      port: 80
```

## B.5 Modèle : Pod multi-interface

```yaml
apiVersion: k8s.cni.cncf.io/v1
kind: NetworkAttachmentDefinition
metadata:
  name: data-net
  namespace: app
spec:
  config: |
    {
      "cniVersion": "1.0.0",
      "type": "macvlan",
      "master": "eth1",
      "mode": "bridge",
      "ipam": {
        "type": "whereabouts",
        "range": "192.168.200.0/24",
        "gateway": "192.168.200.1"
      }
    }
---
apiVersion: v1
kind: Pod
metadata:
  name: multi
  namespace: app
  annotations:
    k8s.v1.cni.cncf.io/networks: data-net
spec:
  containers:
  - name: app
    image: ghcr.io/nicolaka/netshoot
    command: ["sleep", "infinity"]
```

## B.6 Modèle : Egress gateway Cilium

```yaml
apiVersion: cilium.io/v2
kind: CiliumEgressGatewayPolicy
metadata:
  name: payment-egress
spec:
  selectors:
  - podSelector:
      matchLabels:
        app: payment
  destinationCIDRs:
  - 0.0.0.0/0
  egressGateway:
    nodeSelector:
      matchLabels:
        egress.cilium.io: "true"
    interface: eth0
```

Étiquetez le nœud egress (`kubectl label node <n> egress.cilium.io=true`) et vérifiez que Cilium est configuré pour l'egress gateway. Adaptez les champs à votre version.

## B.7 Modèle : PromQL d'alerte

```yaml
groups:
- name: network
  rules:
  - alert: ServiceWithoutReadyEndpoints
    expr: kube_endpoint_address_available{namespace!~"kube-system"} == 0
    for: 5m
    labels:
      severity: warning
    annotations:
      summary: "Service sans endpoint prêt"
      description: "{{ $labels.namespace }}/{{ $labels.endpoint }} n'a aucun backend prêt."
  - alert: CoreDNSServfailRate
    expr: |
      sum(rate(coredns_dns_responses_total{rcode="SERVFAIL"}[5m]))
      /
      clamp_min(sum(rate(coredns_dns_requests_total[5m])), 1) > 0.01
    for: 10m
    labels:
      severity: critical
    annotations:
      summary: "Taux de SERVFAIL DNS supérieur à 1 %"
```

Vérifiez les noms de métriques et de labels de votre installation avant de déployer ces règles.
<!-- DETAIL:FIN -->
