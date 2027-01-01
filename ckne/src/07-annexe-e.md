# Annexe E : Corrigés des TP et de l'examen blanc

<!-- ESSENTIEL:DEBUT -->
## En bref

Les corrigés donnent une démarche et des commandes représentatives. Les noms d'interfaces, de contrôleurs, de CRD et les sorties exactes varient selon votre cluster : l'important est la méthode, la preuve et la vérification. 1. Les Pods sont dans `tp1` :
    - `kubectl get pods -o wide` donne l'IP et le nœud.
    - Le CNI est identifié par les DaemonSets de `kube-system` (Calico, Cilium, Flannel, etc.) et par `/etc/cni/net.d/` sur le nœud.

## Parcours du chapitre

- E.1 Corrigé du TP 1 : Rayons X d'un Pod, CNI, Multus et capture
- E.2 Corrigé du TP 2 : Publier une application, DNS et Gateway API
- E.3 Corrigé du TP 3 : Egress, BGP et multi-cluster
- E.4 Corrigé du TP 4 : Zéro confiance, TLS et identité
- E.5 Corrigé du TP 5 : Incidents et postmortem
- E.6 Corrigé de l'examen blanc
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Les corrigés donnent une démarche et des commandes représentatives. Les noms d'interfaces, de contrôleurs, de CRD et les sorties exactes varient selon votre cluster : l'important est la méthode, la preuve et la vérification.

## E.1 Corrigé du TP 1 : Rayons X d'un Pod, CNI, Multus et capture

### Partie A

1. Les Pods sont dans `tp1` :
    - `kubectl get pods -o wide` donne l'IP et le nœud.
    - Le CNI est identifié par les DaemonSets de `kube-system` (Calico, Cilium, Flannel, etc.) et par `/etc/cni/net.d/` sur le nœud.

2. Le CIDR des Pods vient de `kubectl get nodes -o custom-columns=...` et de la configuration du CNI (IPPools Calico, `cilium-config`).
    - Les plages Service et Pod ne doivent pas se chevaucher.

3. `ip -br addr` montre `eth0` et `lo` :
    - La passerelle est l'IP du bridge ou du next-hop fourni par le CNI.
    - Le DNS pointe vers le ClusterIP de `kube-dns`.
    - La MTU des veth/bridges est souvent celle du nœud ou réduite de l'encapsulation
    - On la compare avec `ip link show`.

4. Si le ping ICMP passe mais `ping -M do -s 1472` échoue : la MTU effective est inférieure à 1500 ou l'ICMP de fragmentation est filtré.
    - Testez 1432 (VXLAN) ou 1372 (WireGuard + surcharge), et vérifiez la MTU du CNI et de l'interface physique.

5. La capture côté nœud montre ICMP echo request/reply entre l'IP du client et celle du serveur.
    - Pour capturer dans le namespace, utilisez `nsenter -t <pid> -n tcpdump -ni eth0`
    - Le PID est celui du conteneur pause ou du sandbox.
    - Un paquet visible côté hôte mais pas dans le namespace indique un problème d'interface/bridge/filtrage avant le namespace.

6. En supprimant `server`, l'EndpointSlice passe à zéro backend prêt (ou supprime l'adresse) après la mise à jour de l'objet Pod/EndpointSlice.
    - Un Service survit avec zéro endpoint : les connexions échouent jusqu'au retour d'un Pod prêt.


### Partie B

7. La NAD doit être dans le namespace du Pod ou référencée explicitement.
    - `master: eth0` est un exemple : sur un nœud réel, l'interface parente doit exister et supporter macvlan
    - En kind, les interfaces virtuelles ne supportent pas toujours macvlan.
    - Adaptez ou utilisez un bridge/NAD plus simple selon le lab.

8. L'annotation `network-status` liste les interfaces et IPs.
    - `ip -br addr` montre `eth0` (réseau Kubernetes) et `net1` (macvlan).
    - La route par défaut reste sur `eth0` : pour router `172.30.0.0/24` via `net1`, ajoutez une route dans le Pod (`ip route add 172.30.0.0/24 dev net1`) ou configurez-la via le plugin CNI (routes dans la NAD)
    - Le retour depuis les autres nœuds exige une route vers l'IP du Pod sur `net1` (ou un routeur qui la connaît).

9. Documentez : CNI, mode (VXLAN/IPIP/eBPF), CIDR, MTU, captures, erreurs.
    - Un Pod `ContainerCreating` avec `failed to find network attachment definition` = NAD absente ou mauvais namespace
    - `failed to create sandbox` = CNI/IPAM/noyau.


## E.2 Corrigé du TP 2 : Publier une application, DNS et Gateway API

### Partie A

1. Le Service `web` a un ClusterIP, un ou plusieurs EndpointSlices avec les 3 IP de Pods et le port 80.

2. `curl` et `dig` depuis le Pod `client` fonctionnent.

3. **Panne 1** : selector `app: broken` → aucun Pod sélectionné → EndpointSlices sans adresses prêtes.
    - `curl` échoue (timeout ou connexion refusée selon le datapath).
    - Correctif : rétablir `app: web`.
    - Preuve : EndpointSlices et `curl` OK.

4. **Panne 2** : `targetPort` vers un port fermé → EndpointSlices pointent sur un port sans écouteur.
    - `curl` reçoit une connexion refusée (ou un timeout si le datapath/iptables rejette selon le cas).
    - Vérifier l'écoute avec `kubectl exec <pod> -- ss -lntp`.
    - Correctif : `targetPort: 80`.

5. **Panne 3** : la NetworkPolicy `default-deny` isole les Pods :
    - Sans règle ingress, `client` échoue aussi.
    - La règle autorisant `namespaceSelector` `tp2` + port TCP 80 rétablit le trafic local du namespace.
    - Un Pod d'un autre namespace échoue tant qu'aucune règle ne l'autorise.
    - Vérifier que le DNS n'est pas oublié (Egress 53).

6. `dnsPolicy: None` avec un `nameserver` invalide → `dig`/`getent` échouent :
    - Avec un nameserver correct dans `dnsConfig`, la résolution fonctionne.
    - Un Service headless retourne les A des Pods prêts
    - En supprimant les Pods, les réponses disparaissent ou changent.
    - Le Service headless n'a pas de ClusterIP.

7. Le Corefile montre les plugins :
    - Les logs CoreDNS peuvent montrer les requêtes et erreurs.
    - Un plugin `loop` détecte les boucles
    - Un `forward` vers un résolveur mort fait échouer les noms externes.


### Partie B

8. Le Gateway n'est effectif que si `gatewayClassName` correspond à une GatewayClass acceptée et si le contrôleur tourne.
    - Conditions attendues : `Accepted: True`, `Programmed: True`, adresse dans `status.addresses`.

9. L'HTTPRoute doit être `Accepted: True` et `ResolvedRefs: True` :
    - Le Service `web` doit exister dans le même namespace (ou être autorisé par `ReferenceGrant`), et le port doit correspondre.
    - La redirection HTTP→HTTPS se fait par un HTTPRoute sur le listener HTTP avec `RequestRedirect scheme: https`.
    - Le listener HTTPS doit avoir une route valide pour le même hostname, sinon boucle ou erreur.

10. Si la route pointe vers un Service inexistant, `ResolvedRefs: False` (`BackendNotFound`).
    - Si `allowedRoutes` ou le namespace l'interdit, `Accepted: False` (`NotAllowedByListeners`).
    - Sans certificat valide, le listener HTTPS est `InvalidCertificateRef` ou le handshake échoue.

11. `kubectl delete ns tp2` et vérification des ressources de test restantes :
    - Le contrôleur Gateway peut rester installé si vous en avez besoin pour d'autres TPs.


## E.3 Corrigé du TP 3 : Egress, BGP et multi-cluster

### Partie A

Une politique Cilium `CiliumEgressGatewayPolicy` sélectionne les Pods `app: payment` et un nœud étiqueté `egress.cilium.io=true`.
- Vérifications : `kubectl get ciliumegressgatewaypolicies`, `cilium status | grep -i egress`, capture/observation de l'IP source depuis un service externe (l'IP doit être celle du nœud egress), et vérification que `batch` sort avec une autre IP.
- En cas d'échec : politique non supportée par le mode Cilium, nœud non étiqueté/inapte, CIDR destination mal ciblé, routage de retour absent.


### Partie B

MetalLB BGP : pool + `BGPAdvertisement` + `BGPPeer` (versions à vérifier).
- Le Service `LoadBalancer` reçoit une IP du pool
- Le routeur doit apprendre le préfixe via la session BGP et le next-hop doit être joignable pour le retour.
- Vérifier `kubectl -n metallb-system logs ds/speaker`, les sessions sur le routeur (`show ip bgp summary`), et la route chez le client.
- Sans route de retour, le Service est injoignable de l'extérieur même si la session est `Established`.


### Partie C

Avec Cilium Cluster Mesh : clusters aux CIDR disjoints, certificats partagés (ou CA commune), `cluster.name`/`cluster.id` uniques, connectivité entre nœuds.
- `cilium clustermesh status` doit montrer les clusters connectés.
- Un Service annoté `service.cilium.io/global: "true"` est résolu/joint depuis l'autre cluster
- L'affinité (`service.cilium.io/affinity: local`) privilégie le cluster local.
- En cas de panne, vérifier les tunnels, l'état des agents et les EndpointSlices distants.
- Avec MCS/Submariner : `ServiceExport`/`ServiceImport`, DNS `clusterset.local`, pods `submariner-gateway`/`route-agent`/`lighthouse` en bonne santé.


## E.4 Corrigé du TP 4 : Zéro confiance, TLS et identité

### Partie A

Un `default-deny` Ingress/Egress dans `app` isole tous les Pods.
- Le DNS casse jusqu'à l'ajout d'une règle Egress vers `kube-system` (UDP et TCP 53).
- L'Ingress vers `web` est autorisé depuis `front` sur le port du conteneur
- `data` échoue.
- L'Egress de `db` est limité vers `web` et le DNS
- Le reste échoue.
- Les politiques s'additionnent : retirer une règle ou ajouter une nouvelle politique ne « remplace » pas les précédentes.
- `ipBlock` autorise une plage d'IP externes, pas des labels Kubernetes
- Le trafic des Pods vers un nœud peut être traduit par NAT selon le CNI, ce qui complique l'usage d'`ipBlock` pour du Pod-à-Pod inter-nœuds.


### Partie B

Le certificat auto-signé doit contenir `subjectAltName=DNS:web.example.com` et être placé dans un Secret TLS du namespace du Gateway.
- `curl --resolve web.example.com:443:<ip> https://web.example.com` avec `-k` (ou `--cacert`) vérifie le handshake.
- `openssl s_client` montre la chaîne, les dates et les SAN.
- Sans le SAN ou avec un certificat expiré, le client échoue.
- La redirection HTTP→HTTPS : le listener HTTP a une route avec filtre `RequestRedirect` et le listener HTTPS a une route vers le backend
- S'il n'y a qu'une route de redirection ou si elle matche aussi le listener HTTPS, boucle ou échec.
- Vérifiez les conditions et les logs du contrôleur.


### Partie C

Avec un maillage : `PeerAuthentication` en `STRICT` impose mTLS
- `AuthorizationPolicy` en `ALLOW` limite aux principaux `cluster.local/ns/front/sa/front` et aux méthodes/chemins.
- Un appel avec un autre ServiceAccount reçoit un refus (403 ou connexion fermée selon le cas) et les logs du proxy montrent l'identité refusée.
- Vérifiez que le sidecar/ztunnel est injecté et que le port est capturé.
- Sans maillage, SPIRE : les sélecteurs `k8s:ns`, `k8s:sa`, labels attestent le Pod
- L'application lit la Workload API montée.
- Un certificat d'un autre trust domain échoue à la vérification.


## E.5 Corrigé du TP 5 : Incidents et postmortem

- **Panne DNS** : `dig` vers le Service DNS et vers l'IP du Service DNS, `/etc/resolv.conf`, logs CoreDNS, capture UDP/TCP 53. La politique bloquant 53 est visible dans les logs de refus (CNI) et le correctif est d'autoriser UDP et TCP 53 vers `kube-system`.
- **Panne Service** : EndpointSlices vides, `kube_endpoint_address_available == 0`, selector incorrect. Preuve : `kubectl get pod -l app=web` ne retourne rien ; correctif : restaurer le selector.
- **Panne TLS/Gateway** : conditions `InvalidCertificateRef`, logs du contrôleur, `openssl s_client` (certificat expiré/mauvais SAN). Correctif : renouveler/corriger le Secret et vérifier `Programmed`/`Accepted`.
- **Alerte** : endpoints nuls depuis 5 min ; taux de SERVFAIL > 1 % pendant 10 min. Un seuil trop bas alerte sur des incidents transitoires ; trop haut ou trop long-rate les pannes réelles.
- **Test synthétique** : CronJob ou blackbox exporter qui résout le nom, se connecte en HTTPS, vérifie le code et le contenu, et expose une métrique. Il détecte une panne avant les utilisateurs et ne dépend pas du trafic réel.

## E.6 Corrigé de l'examen blanc

### Partie 1 : Questions

1. Le ClusterIP est une adresse virtuelle sans interface :
    - Les paquets sont interceptés sur le nœud (iptables/nftables/eBPF) et DNATés vers une IP:port de Pod prête sélectionnée par EndpointSlice, puis routés par le CNI.
    - Le retour passe par conntrack.

2. Le Pod est isolé en Ingress : tout trafic entrant est refusé.
    - Les sondes kubelet peuvent parfois être exemptées ou non selon le CNI
    - Vérifiez aussi qu'aucune autre politique n'ajoute d'autorisation.

3. Les Pods StatefulSet ont des noms stables et nécessitent une découverte individuelle :
    - Un Service headless publie les A/AAAA par Pod.
    - DNS : `db-0.db.data.svc.cluster.local`.

4. Egress gateway (Cilium/Calico) ou passerelle L7 avec NAT/SNAT via un nœud/IP fixe, ou NAT infra dédié.
    - Vérifier la politique sélective, le nœud egress healthy, l'IP source observée par le partenaire, la route de retour et les logs/refus.

5. WireGuard de nœud chiffre les paquets entre nœuds et ne fournit pas d'identité applicative ni de chiffrement intra-nœud.
    - MTLS authentifie et chiffre de bout en bout entre charges, mais ne remplace pas l'autorisation ni le chiffrement de tous les flux non instrumentés.
    - Ensemble, ils couvrent mieux : chiffrement + identité + politique.

6. Secret absent/mauvais namespace ou mauvaise clé, certificat expiré, SAN ne correspondant pas au nom, CA non reconnue.
    - Vérifier `kubectl describe gateway`, logs du contrôleur, `openssl s_client`.

7. Avec moins de 5 points, le résolveur essaie chaque suffixe de recherche avant le nom absolu, générant des requêtes NXDOMAIN et de la latence.
    - Le constater avec `dig` (montrer les tentatives), `tcpdump port 53`, ou les logs CoreDNS.

8. `ResolvedRefs: False` : la référence backend/TLS/Service est introuvable ou invalide :
    - `Accepted: False` : la route n'est pas acceptée par le listener/parent (namespace non autorisé, hostname incompatible, parent absent).

9. EndpointSlice : bons ports, adresses prêtes :
    - Politique réseau (client et backend)
    - Règles kube-proxy/eBPF et conntrack
    - Routage/CNI et MTU
    - Le Pod écoute-t-il réellement (`ss -lntp`).

10. Causes : interface/veth non connectée au bon bridge, netns incorrect, bridge down, filtrage local, mauvais pair veth, ou le trafic observé n'est pas celui du Pod (IP source/destination).
    - Confirmer avec `ip -d link`, `iflink`, `bridge link`, compteurs de l'interface, capture dans le namespace par `nsenter`.


### Partie 2 : Exercices

#### Exercice 1

```yaml
apiVersion: v1
kind: Service
metadata:
  name: api
  namespace: ex1
spec:
  selector:
    app: api
  ports:
  - name: http
    port: 80
    targetPort: 80
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny
  namespace: ex1
spec:
  podSelector: {}
  policyTypes: [Ingress, Egress]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: api
  namespace: ex1
spec:
  podSelector:
    matchLabels:
      app: api
  policyTypes: [Ingress, Egress]
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: front
      podSelector:
        matchLabels:
          role: client
    ports:
    - protocol: TCP
      port: 80
  egress:
  - to:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: kube-system
    ports:
    - { protocol: UDP, port: 53 }
    - { protocol: TCP, port: 53 }
```

Preuves : `kubectl -n front exec <client> -- curl http://api.ex1.svc.cluster.local` OK
- Un Pod `role=other` dans `front` échoue
- Un Pod `ex1` non marqué échoue
- `dig` depuis `api` vers `kubernetes.default` ou un nom externe fonctionne (UDP).
- La politique `api` s'ajoute au `default-deny`, elle ne le remplace pas.
- Attention : si le client DNS de `api` est CoreDNS, l'Egress vers `kube-system` doit être autorisé
- Vérifiez aussi que les Pods `api` n'ont pas besoin d'autres sorties.


#### Exercice 2

Diagnostic DNS :

```bash
kubectl -n ex2 exec <client> -- cat /etc/resolv.conf
kubectl -n ex2 exec <client> -- dig +search web.ex2.svc.cluster.local
kubectl -n ex2 exec <client> -- dig @<clusterip-kube-dns> web.ex2.svc.cluster.local
kubectl -n ex2 get svc,endpointslice web
kubectl -n kube-system get pods -l k8s-app=kube-dns
kubectl -n kube-system logs deploy/coredns --tail=50
kubectl -n kube-system get cm coredns -o yaml | grep -A25 Corefile
```

On vérifie dans l'ordre :
- DNS configuré côté client
- Nom résolu avec le search path
- EndpointSlices prêtes
- CoreDNS prêt et répondant
- Logs et Corefile
- Politique réseau autorisant le port 53 et les flux vers CoreDNS

À ne pas confondre :
- Un nom de Service inexistant donne NXDOMAIN.
- Un Service sans endpoints peut donner NXDOMAIN ou une IP sans réponse selon la configuration (`publishNotReadyAddresses`).


TLS HTTPS :
- Générer une clé et un certificat avec `openssl req -x509 -newkey rsa:2048 -nodes -days 30 -keyout tls.key -out tls.crt -subj '/CN=app.ex2.example' -addext 'subjectAltName=DNS:app.ex2.example'`.
- Créer le Secret avec `kubectl -n ex2 create secret tls app-tls --cert=tls.crt --key=tls.key`.
- Créer le `Gateway` HTTPS avec le certificat `app-tls` et un `HTTPRoute` pour `app.ex2.example` vers le Service `web:80`.
- Tester avec `curl -vk --resolve app.ex2.example:443:<ip> https://app.ex2.example/` et `openssl s_client`.
- Ajouter un listener HTTP ou un `HTTPRoute` de redirection avec `RequestRedirect`.
- Vérifier que le listener HTTPS a une route correspondante et que les `allowedRoutes` et hostnames correspondent, sinon boucle ou 404.


#### Exercice 3

1. Politique Cilium egress (voir TP3) ou politique du CNI installé.
    - Preuves : IP source observée via un echo externe = IP du nœud egress
    - `cilium bpf egress list`/logs montrent l'entrée
    - Un Pod non sélectionné sort par une autre IP.
    - Vérifier la route de retour et le nœud éligible.

2. Requêtes :
    - Latence DNS p99 : `histogram_quantile(0.99, sum(rate(coredns_dns_request_duration_seconds_bucket[5m])) by (le))`
    - Taux non NOERROR : `sum(rate(coredns_dns_responses_total{rcode!="NOERROR"}[5m])) / clamp_min(sum(rate(coredns_dns_requests_total[5m])),1)`
    - Endpoints nuls : `kube_endpoint_address_available{namespace!~"kube-system"} == 0`
    - Fenêtres de 5 à 10 min pour lisser le scrape
    - Seuils à ajuster sur la baseline, alerte sur une durée (`for`) pour éviter les faux positifs.


### Partie 3 : Cas d'incident

#### Cas A : « Le Service répond une fois sur deux »

Hypothèses probables :

1. **Politique réseau** sélective sur certains Pods ou certains nœuds (politique appliquée à un sous-ensemble, ou flux de retour bloqué).
    - Vérifier les politiques dans le namespace serveur et client, les labels des Pods, et tester depuis un Pod client vers chaque IP de Pod.
    - Correctif : corriger la politique ou les labels
    - Preuve : EndpointSlices et `curl` vers toutes les IP.

2. **Problème de datapath / règle kube-proxy** sur un nœud (règle absente, conntrack, table pleine, MTU, asymétrie) alors que la synchronisation « réussit ».
    - Vérifier les règles pour le ClusterIP, `conntrack -S`, `dmesg`, `nstat`, captures sur les nœuds
    - Comparer les nœuds.
    - Correctif : réparer le nœud/la règle, redémarrer kube-proxy/CNI si nécessaire
    - Preuve : tests répétés par nœud.

3. **Backend défaillant** (un ou plusieurs Pods ne répondent pas, port/application, probe) ou **répartition inégale** (certains Pods lents/timeouts).
    - Vérifier `curl` vers chaque IP de Pod, `ss -lntp`, logs applicatifs, `kubectl describe pod` et événements, probes.
    - Correctif : corriger le Pod/Deployment, rollout, preuve : chaque IP répond.


Commandes utiles :
- `kubectl get endpointslice -l ... -o yaml`
- `kubectl get pods -o wide --show-labels`
- `kubectl get networkpolicies -n ... -o yaml`
- `kubectl exec client -- sh -c 'for ip in ...; do curl ...; done'`
- `kubectl -n kube-system logs ds/kube-proxy`
- `sudo iptables-save -t nat | grep <clusterip>`
- `sudo conntrack -S`
- `kubectl top pods`, `kubectl logs`
- `sudo tcpdump` sur les nœuds

Un test par IP de backend et par nœud localise rapidement la couche.


#### Cas B : « LLM lent à démarrer, rapide ensuite »

Causes côté proxy/équilibrage :
- Buffering de réponse : le proxy attend des données avant de renvoyer.
- Mauvais algorithme d'équilibrage : round-robin vers un backend saturé.
- File d'attente ou limite de concurrence.
- Timeouts et retries qui retardent le premier octet.
- Keepalive, connexions froides ou DNS lent.
- Routage vers un backend distant ou froid (cache vide).

Côté backend :
- Chargement du modèle et warmup.
- Cache de préfixe/KV non réutilisé.
- GPU saturé ou file d'attente interne.
- Taille du prompt.


Observations décisives :
- Comparer le TTFB avec et sans proxy, en appelant directement le Service ou le Pod.
- Regarder si les chunks arrivent immédiatement (stream) ou seulement à la fin (buffering).
- Consulter les métriques de latence de queue et de concurrence par backend.
- Comparer les traces : span Gateway contre span backend.
- Lire les logs du proxy : temps d'attente et taille de buffer.
- Utiliser `curl -N` et `time_starttransfer`.
- Un TTFB élevé avec span backend court = proxy/file/réseau
- TTFB élevé avec span backend long = backend/file.


Changements : désactiver le buffering et augmenter les timeouts de lecture/écriture
- Adopter un équilibrage sensible à la charge/least-request et une affinité ou un routage conscient du cache
- Augmenter les réplicas/limites selon le goulot.
- Test A/B : même prompt, même backend, 20 à 50 requêtes, mesurer TTFB p50/p95 et débit de tokens avant/après, en contrôlant la charge.
<!-- DETAIL:FIN -->
