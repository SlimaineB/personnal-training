# Annexe D : Aide-mémoire des commandes

<!-- ESSENTIEL:DEBUT -->
## En bref

- `kubectl create` / `kubectl apply` : vérifiez le namespace courant (`kubectl config set-context --current --namespace=<ns>`).
- Avant de modifier un objet : `kubectl get <res> <nom> -o yaml > /tmp/<nom>.yaml`.
- Après modification : `kubectl diff -f <fichier>` puis `kubectl apply -f <fichier>`.
- Ne supprimez pas les ressources système ; lisez les conditions et les événements.
- Gérez le temps : une tâche bloquée = notez l'hypothèse, passez, revenez ensuite.
- Vérifiez chaque tâche par une commande observable.

## Parcours du chapitre

- Contexte et inspection
- Namespace réseau et nœud
- CNI, IPAM et BGP
- Services, DNS et règles
- Multus
- Gateway API et TLS
- Politiques
- Capture et réseau
- Observabilité
- PromQL à adapter
- Sécurité et contexte d'examen
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
## Contexte et inspection

```bash
kubectl config current-context
kubectl get pods -A -o wide
kubectl -n <ns> get svc,ep,endpointslice,pods -o wide
kubectl -n <ns> describe pod <pod>
kubectl -n <ns> get events --sort-by=.lastTimestamp | tail -30
kubectl -n <ns> get pod <pod> -o yaml
kubectl api-resources | grep -Ei 'network|gateway|cilium|calico'
kubectl explain <resource>.spec --recursive
```

## Namespace réseau et nœud

```bash
sudo ls -l /etc/cni/net.d/
ls -l /opt/cni/bin/
sudo crictl pods
sudo nsenter -t <pid> -n ip -br addr
sudo nsenter -t <pid> -n ip route
sudo nsenter -t <pid> -n ss -lntup
sudo nsenter -t <pid> -n cat /etc/resolv.conf
sudo ip -br link
sudo ip -d link show <veth>
cat /sys/class/net/<veth>/iflink
ip -4 route show
ip rule show
sysctl net.ipv4.ip_forward
ip link show | grep -E 'mtu|vxlan|wg'
sudo wg show
sudo ip xfrm state | head
```

## CNI, IPAM et BGP

```bash
kubectl -n kube-system get pods -o wide | grep -Ei 'calico|cilium|flannel|antrea|multus'
kubectl -n kube-system get ds
kubectl -n kube-system logs ds/calico-node -c calico-node --tail=100
kubectl -n kube-system logs ds/cilium --tail=100
kubectl -n kube-system exec ds/cilium -- cilium status --verbose
kubectl -n kube-system exec ds/cilium -- cilium ipam status
kubectl -n kube-system exec ds/cilium -- cilium service list
kubectl -n kube-system exec ds/cilium -- cilium bgp peers
kubectl -n kube-system exec ds/cilium -- cilium clustermesh status
kubectl get nodes -o custom-columns=NODE:.metadata.name,PODCIDR:.spec.podCIDR
kubectl get ippools.crd.projectcalico.org -o wide
kubectl get ipamblocks.crd.projectcalico.org | head
kubectl get bgpconfiguration default -o yaml
kubectl get bgppeers.crd.projectcalico.org -o wide
kubectl get network-attachment-definitions.k8s.cni.cncf.io -A
kubectl get crd | grep -E 'gateway.networking|cilium.io|metallb.io|multicluster'
```

## Services, DNS et règles

```bash
kubectl get pod -l <selector> --show-labels
kubectl get endpointslice -l kubernetes.io/service-name=<svc> -o yaml
kubectl -n kube-system get cm kube-proxy -o yaml | grep 'mode:'
kubectl -n kube-system get cm coredns -o yaml
kubectl -n kube-system logs deploy/coredns --tail=100
sudo iptables-save -t nat | grep <clusterip>
sudo iptables -t nat -L KUBE-SVC-xxxx -n -v
sudo ipvsadm -Ln
sudo nft list tables
sudo conntrack -L | head
sudo conntrack -S
kubectl run t --rm -it --image=ghcr.io/nicolaka/netshoot -- dig +short <nom>
kubectl run t --rm -it --image=ghcr.io/nicolaka/netshoot -- dig @<dns-ip> <nom>
kubectl run t --rm -it --image=ghcr.io/nicolaka/netshoot -- curl -v --max-time 3 http://<svc>
```

## Multus

```bash
kubectl get crd network-attachment-definitions.k8s.cni.cncf.io
kubectl -n kube-system get pods -l app=multus
kubectl get pod <pod> -o jsonpath='{.metadata.annotations.k8s\.v1\.cni\.cncf\.io/network-status}' | jq
kubectl exec <pod> -- ip -br addr
```

## Gateway API et TLS

```bash
kubectl get gatewayclasses
kubectl get gateway,httproute,grpcroute -A
kubectl get gateway <gw> -o yaml | grep -A20 status
kubectl get httproute <route> -o yaml | grep -A25 status
kubectl get secret <tls> -o jsonpath='{.data.tls\.crt}' | base64 -d | openssl x509 -noout -subject -issuer -dates -ext subjectAltName
openssl s_client -connect <addr>:443 -servername <host> -showcerts </dev/null 2>/dev/null | openssl x509 -noout -subject -dates -ext subjectAltName
curl -vk --resolve <host>:443:<addr> https://<host>/
kubectl -n <ns> get events --sort-by=.lastTimestamp | grep -i gateway
```

## Politiques

```bash
kubectl get networkpolicies -A
kubectl get networkpolicies -n <ns> -o yaml
kubectl get adminnetworkpolicies,banp -A 2>/dev/null
kubectl get ciliumnetworkpolicies,ciliumclusterwidenetworkpolicies -A 2>/dev/null
kubectl get authorizationpolicies,peerauthentications -A 2>/dev/null
kubectl auth can-i --as=system:serviceaccount:<ns>:<sa> <verb> <resource> -n <ns>
```

## Capture et réseau

```bash
sudo tcpdump -ni any -c 20 'host <ip>'
sudo tcpdump -ni any 'udp port 53 or tcp port 53' -c 20
sudo tcpdump -ni <veth> -c 20 icmp
sudo nsenter -t <pid> -n tcpdump -ni eth0 -c 20 icmp
ping -M do -s 1472 <ip>
ping -M do -s 1432 <ip>
ss -tin state established
nstat -az | grep -E 'Retrans|Drop|Overflow'
ip -s link show <iface>
```

## Observabilité

```bash
kubectl -n monitoring port-forward svc/prometheus-kube-prometheus-prometheus 9090:9090
curl -s 'http://127.0.0.1:9090/api/v1/query?query=up' | jq
kubectl -n kube-system exec ds/cilium -- hubble observe --namespace <ns> --last 50
kubectl -n kube-system exec ds/cilium -- hubble observe --verdict DROPPED --last 50
kubectl -n kube-system exec ds/cilium -- hubble observe --to-pod <ns>/<pod> --protocol http --last 20
kubectl top pods -A
kubectl top nodes
kubectl logs <pod> --tail=100
kubectl -n kube-system logs deploy/coredns --tail=100
```

## PromQL à adapter

```promql
sum by (pod, namespace) (rate(container_network_receive_bytes_total[5m]))
sum by (pod) (rate(container_network_receive_packets_dropped_total[5m]))
sum(rate(coredns_dns_responses_total{rcode!="NOERROR"}[5m]))
histogram_quantile(0.99, sum(rate(coredns_dns_request_duration_seconds_bucket[5m])) by (le))
node_nf_conntrack_entries / node_nf_conntrack_entries_limit
kube_endpoint_address_available{namespace!~"kube-system"} == 0
sum by (pod) (increase(kube_pod_container_status_restarts_total{namespace="kube-system"}[15m])) > 0
```

## Sécurité et contexte d'examen

- `kubectl create` / `kubectl apply` : vérifiez le namespace courant (`kubectl config set-context --current --namespace=<ns>`).
- Avant de modifier un objet : `kubectl get <res> <nom> -o yaml > /tmp/<nom>.yaml`.
- Après modification : `kubectl diff -f <fichier>` puis `kubectl apply -f <fichier>`.
- Ne supprimez pas les ressources système ; lisez les conditions et les événements.
- Gérez le temps : une tâche bloquée = notez l'hypothèse, passez, revenez ensuite.
- Vérifiez chaque tâche par une commande observable.
<!-- DETAIL:FIN -->
