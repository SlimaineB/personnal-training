# Annexe C : Bibliographie et sources primaires

<!-- ESSENTIEL:DEBUT -->
## En bref

Les liens ci-dessous pointent vers les sources officielles ou les projets de référence. Les versions évoluent : vérifiez la date de consultation et la version de Kubernetes/CNI de votre cluster. - CNCF : Certified Kubernetes Network Engineer (CKNE) : https://www.cncf.io/training/certification/ckne/
- Linux Foundation : CKNE : https://training.linuxfoundation.org/certification/certified-kubernetes-network-engineer-ckne/
- Curriculum CKNE (CNCF) : https://raw.githubusercontent.com/cncf/curriculum/master/CKNE_Curriculum.pdf
- Annonce CNCF du 10 novembre 2026 : https://www.cncf.io/announcements/2026/11/10/cncf-launches-certified-kubernetes-network-engineer-certification-ckne-to-advance-production-ready-networking-skills-for-ai-era/
- Kubernetes : Training and certification : https://kubernetes.io/training/

## Parcours du chapitre

- Certification et curriculum
- Kubernetes réseau
- CNI et projets
- Gateway API et exposition
- Multi-cluster
- Sécurité et identité
- Observabilité
- Outils de lab
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Les liens ci-dessous pointent vers les sources officielles ou les projets de référence. Les versions évoluent : vérifiez la date de consultation et la version de Kubernetes/CNI de votre cluster.

## Certification et curriculum

- CNCF : Certified Kubernetes Network Engineer (CKNE) : https://www.cncf.io/training/certification/ckne/
- Linux Foundation : CKNE : https://training.linuxfoundation.org/certification/certified-kubernetes-network-engineer-ckne/
- Curriculum CKNE (CNCF) : https://raw.githubusercontent.com/cncf/curriculum/master/CKNE_Curriculum.pdf
- Annonce CNCF du 10 novembre 2026 : https://www.cncf.io/announcements/2026/11/10/cncf-launches-certified-kubernetes-network-engineer-certification-ckne-to-advance-production-ready-networking-skills-for-ai-era/
- Kubernetes : Training and certification : https://kubernetes.io/training/

## Kubernetes réseau

- Documentation Kubernetes : Services, Load Balancing, and Networking : https://kubernetes.io/docs/concepts/services-networking/
- Service : https://kubernetes.io/docs/concepts/services-networking/service/
- DNS for Services and Pods : https://kubernetes.io/docs/concepts/services-networking/dns-pod-service/
- Network Policies : https://kubernetes.io/docs/concepts/services-networking/network-policies/
- Gateway API (documentation Kubernetes) : https://kubernetes.io/docs/concepts/services-networking/gateway/
- EndpointSlices : https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/
- kube-proxy : https://kubernetes.io/docs/reference/networking/virtual-ips/
- Debug Services : https://kubernetes.io/docs/tasks/debug/debug-application/debug-service/
- Cluster Networking : https://kubernetes.io/docs/concepts/cluster-administration/networking/

## CNI et projets

- Spécification CNI : https://github.com/containernetworking/cni/blob/main/SPEC.md
- Plugins CNI : https://www.cni.dev/plugins/current/
- CNI : Network plugins (Kubernetes) : https://kubernetes.io/docs/concepts/extend-kubernetes/compute-storage-net/network-plugins/
- Calico : https://docs.tigera.io/calico/latest/about/
- Calico : BGP : https://docs.tigera.io/calico/latest/networking/configuring/bgp
- Calico : IPAM : https://docs.tigera.io/calico/latest/networking/ipam/get-started-ip-addresses
- Cilium : https://docs.cilium.io/en/stable/
- Cilium : IPAM : https://docs.cilium.io/en/stable/network/concepts/ipam/
- Cilium : BGP : https://docs.cilium.io/en/stable/network/bgp-control-plane/
- Cilium : Egress Gateway : https://docs.cilium.io/en/stable/network/egress-gateway/
- Cilium : Encryption : https://docs.cilium.io/en/stable/security/network/encryption/
- Cilium : Cluster Mesh : https://docs.cilium.io/en/stable/network/clustermesh/
- Cilium : Hubble : https://docs.cilium.io/en/stable/observability/hubble/
- Flannel : https://github.com/flannel-io/flannel
- Antrea : https://antrea.io/docs/
- Multus CNI : https://github.com/k8snetworkplumbingwg/multus-cni
- Whereabouts : https://github.com/k8snetworkplumbingwg/whereabouts

## Gateway API et exposition

- Gateway API : https://gateway-api.sigs.k8s.io/
- Gateway API : HTTPRoute : https://gateway-api.sigs.k8s.io/reference/spec/#httproute
- Gateway API : ReferenceGrant : https://gateway-api.sigs.k8s.io/api-types/referencegrant/
- Envoy Gateway : https://gateway.envoyproxy.io/docs/
- MetalLB : https://metallb.io/
- MetalLB : BGP : https://metallb.io/concepts/bgp/
- ingress-nginx : https://kubernetes.github.io/ingress-nginx/

## Multi-cluster

- Kubernetes Multicluster Services API : https://github.com/kubernetes-sigs/mcs-api
- Submariner : https://submariner.io/
- Istio : Multi-cluster : https://istio.io/latest/docs/setup/install/multicluster/
- Istio : ServiceEntry : https://istio.io/latest/docs/reference/config/networking/service-entry/
- Istio : Egress : https://istio.io/latest/docs/tasks/traffic-management/egress/

## Sécurité et identité

- SPIFFE : https://spiffe.io/docs/latest/spiffe-about/overview/
- SPIRE : https://spiffe.io/docs/latest/spire-about/spire-concepts/
- Istio : Authentication : https://istio.io/latest/docs/concepts/security/
- Istio : AuthorizationPolicy : https://istio.io/latest/docs/reference/config/security/authorization-policy/
- cert-manager : https://cert-manager.io/docs/
- Kubernetes : Service Accounts : https://kubernetes.io/docs/concepts/security/service-accounts/
- Kubernetes : RBAC : https://kubernetes.io/docs/reference/access-authn-authz/rbac/
- Kubernetes : Audit : https://kubernetes.io/docs/tasks/debug/debug-cluster/audit/
- Cilium : Network Policy : https://docs.cilium.io/en/stable/security/policy/
- Calico : Network Policy : https://docs.tigera.io/calico/latest/network-policy/

## Observabilité

- Prometheus : Querying basics : https://prometheus.io/docs/prometheus/latest/querying/basics/
- OpenTelemetry : Concepts : https://opentelemetry.io/docs/concepts/
- OpenTelemetry : Propagation : https://www.w3.org/TR/trace-context/
- Jaeger : https://www.jaegertracing.io/docs/
- Grafana Tempo : https://grafana.com/docs/tempo/latest/
- kube-state-metrics : https://github.com/kubernetes/kube-state-metrics
- node_exporter : https://github.com/prometheus/node_exporter
- Hubble : Observe : https://docs.cilium.io/en/stable/observability/hubble/hubble-cli/

## Outils de lab

- kind : https://kind.sigs.k8s.io/
- minikube : https://minikube.sigs.k8s.io/docs/
- k3s : https://docs.k3s.io/
- netshoot : https://github.com/nicolaka/netshoot
- kube-prometheus-stack : https://github.com/prometheus-community/helm-charts/tree/main/charts/kube-prometheus-stack
- FRR (BGP de lab) : https://docs.frrouting.org/
- Killer.sh (simulateur associé aux certifications Linux Foundation) : https://killer.sh/
<!-- DETAIL:FIN -->
