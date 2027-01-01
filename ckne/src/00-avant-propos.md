# Avant-propos : mode d'emploi

<!-- ESSENTIEL:DEBUT -->
## En bref

Ce cours prépare à la certification **CKNE : Certified Kubernetes Network Engineer**, lancée par la CNCF et la Linux Foundation le **10 novembre 2026**. Il s'adresse aux administrateurs Kubernetes, SRE, platform engineers, ingénieurs réseau et sécurité qui savent déjà exploiter un cluster (niveau CKA) et veulent maîtriser la couche réseau : CNI, IPAM, Services, DNS, Gateway API, routage avancé, politiques, chiffrement, identité et observabilité. L'examen CKNE est **pratique** : deux heures sur un bureau Linux distant, des tâches à résoudre avec le terminal et des interfaces web, sans QCM. Ce cours suit exactement le blueprint officiel et privilégie les gestes, les commandes, les YAML, les chemins de paquets et les méthodes de diagnostic.

## Parcours du chapitre

- Ce que dit le blueprint officiel
- Parcours et travaux pratiques
- Les principes directeurs
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Ce cours prépare à la certification **CKNE : Certified Kubernetes Network Engineer**, lancée par la CNCF et la Linux Foundation le **10 novembre 2026**. Il s'adresse aux administrateurs Kubernetes, SRE, platform engineers, ingénieurs réseau et sécurité qui savent déjà exploiter un cluster (niveau CKA) et veulent maîtriser la couche réseau : CNI, IPAM, Services, DNS, Gateway API, routage avancé, politiques, chiffrement, identité et observabilité.

L'examen CKNE est **pratique** : deux heures sur un bureau Linux distant, des tâches à résoudre avec le terminal et des interfaces web, sans QCM. Ce cours suit exactement le blueprint officiel et privilégie les gestes, les commandes, les YAML, les chemins de paquets et les méthodes de diagnostic.

> **Avertissement**
> Les commandes de ce cours modifient des clusters, des interfaces, des règles nftables/iptables, des routes et des certificats. Travaillez sur un cluster de lab (kind, k3s, minikube ou cluster jetable), jamais sur un cluster partagé sans autorisation. Les noms de CRD, les versions d'API Gateway API, les fonctionnalités Cilium/Calico/Envoy Gateway et les options du noyau évoluent : vérifiez `kubectl api-resources`, les CRD installés et la documentation de votre version avant l'examen.

## Ce que dit le blueprint officiel

**Examen** : 120 minutes, performance-based, proctorisé, en anglais, bureau Linux distant. Seuil de réussite : **67 %**. Validité : **2 ans**. Un retake inclus, éligibilité de 12 mois. Simulateur Killer.sh : deux tentatives de 36 heures. Prix public : 445 USD (offres pass/PATHWAY selon la Linux Foundation). Aucun prérequis formel, mais le niveau CKA est supposé acquis. À partir du **15 février 2027**, CKNE est requis pour le statut **Kubestronaut**.

| Domaine | Poids | Contenu |
|---|---|---|
| **1 : Core Infrastructure and CNI** | **15 %** | Installer/configurer les plugins CNI, IPAM et Pod CIDR, outils Linux (iptables, ip, tcpdump), connectivité Pod, Pods multi-interfaces |
| **2 : Service Networking and DNS** | **25 %** | Services L4, kube-proxy et alternatives CNI, CoreDNS, diagnostic du trafic Service, disponibilité des endpoints, Gateway API (Gateway, HTTPRoute) |
| **3 : Advanced Traffic Management** | **20 %** | Optimisation du trafic LLM, routage pour exposer les réseaux (BGP), egress gateways, découverte inter-clusters et répartition de charge |
| **4 : Network Security and Policy** | **25 %** | NetworkPolicies, chiffrement au niveau nœud et Pod, certificats TLS pour Gateway API, authentification/autorisation au niveau Pod |
| **5 : Observability** | **15 %** | Santé réseau par métriques, performance de bout en bout par tracing, audit du trafic par logs |

**Durée du cours** : environ 29 heures de contenu structuré, TP inclus (3 à 4 jours selon le rythme), plus 2 h d'examen blanc. **Niveau** : intermédiaire à avancé. **Prérequis** : Linux réseau (namespaces, veth, bridges, routes, iptables/nftables, `ip`, `ss`, `tcpdump`, `dig`), Kubernetes niveau CKA (`kubectl`, YAML, Pods, Services, CoreDNS, NetworkPolicy, EndpointSlices, TLS/PKI).

## Parcours et travaux pratiques

| Module | Contenu | TP |
|---|---|---|
| **1 : Cœur réseau, CNI et IPAM** | Modèle réseau Kubernetes, netns/veth/bridge, spécification CNI, CNI plugins, IPAM/CIDR, Multus et Pods multi-interfaces, diagnostic paquet par paquet | TP 1 : rayons X d'un Pod, CNI, Multus et capture |
| **2 : Services, DNS et Gateway API** | Chemin d'un paquet Service, kube-proxy (iptables/IPVS/nftables) et eBPF, EndpointSlices, CoreDNS, Gateway API L4/L7, diagnostic | TP 2 : publier une application, DNS et Gateway API |
| **3 : Trafic avancé** | Trafic sensible à la latence et LLM, BGP et annonce de routes, egress gateways, multi-cluster (MCS, Cluster Mesh, Submariner) | TP 3 : egress contrôlé, BGP et multi-cluster |
| **4 : Sécurité et politiques** | NetworkPolicy et moindre privilège, AdminNetworkPolicy, chiffrement nœud/Pod, TLS Gateway API, SPIFFE/SPIRE, authn/authz Pod | TP 4 : zéro confiance, TLS et identité de charge |
| **5 : Observabilité** | Métriques réseau, PromQL, tracing OpenTelemetry, logs et audit, corrélation, méthode de diagnostic | TP 5 : incidents réseau et postmortem |

Les corrigés des TP et de l'examen sont en **annexe E**. Les annexes comprennent un glossaire (A), des checklists et modèles YAML (B), une bibliographie de sources primaires (C) et un aide-mémoire de commandes (D).

## Les principes directeurs

1. **Le paquet ne ment pas.** DNS, EndpointSlice, Service, politique, CNI, conntrack : chaque couche a des compteurs et des traces. Remontez le chemin dans l'ordre au lieu de deviner.
2. **Le réseau Kubernetes est un réseau Linux.** netns, veth, routes, iptables/nftables, conntrack et sockets restent la base ; les CRD et les contrôleurs les programment.
3. **Le YAML décrit une intention, un contrôleur la réalise.** Vérifiez les `status`, les événements et les compteurs du datapath ; un objet `Accepted` n'est pas un trafic prêt.
4. **Le moindre privilège réseau est explicite.** Deny par défaut, autoriser le DNS, les sorties et les flux nécessaires ; tester l'absence de flux indésirable.
5. **Le chiffrement ne remplace ni l'identité ni l'autorisation.** WireGuard/IPsec protègent le transport, mTLS/SPIFFE authentifient les charges, les politiques autorisent.
6. **La sécurité de l'examen passe par la maîtrise du temps.** Lisez le contexte, sauvegardez les ressources, vérifiez avec des commandes, nettoyez les états partiels, passez les tâches bloquantes.
7. **Mesurez avant d'optimiser.** Pour l'IA et le temps réel, les métriques utiles sont la latence de queue, le TTFT, le TPOT, les réutilisations de cache et le temps passé dans chaque composant.
<!-- DETAIL:FIN -->
