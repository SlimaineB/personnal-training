# Parcours de révision : ckne

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Comment consolider tout le cours en une lecture active, sans relire chaque page, tout en sachant retrouver la preuve ou le mécanisme précis ?

## 2. L'intuition

Relisez d'abord les dix idées, puis revenez sur les mécanismes et les mesures qui les justifient.

## 3. La construction mentale

1. **Le réseau Kubernetes est du Linux.** Namespaces, paires veth, bridges, routes, règles, conntrack et MTU sont les preuves de base ; `nsenter` et `tcpdump` montrent le chemin réel.
2. **Trois plans d'adresses ne doivent jamais se chevaucher** : Pod CIDR, Service CIDR et réseau des nœuds, sans oublier les réseaux que les Pods doivent joindre.
3. **Le CNI est un contrat, pas un produit.** Le kubelet appelle `ADD` et `DEL` ; un Pod en `ContainerCreating` accuse souvent l'IPAM, la sandbox ou la configuration CNI.
4. **Un Service est une adresse virtuelle et des règles.** Aucun processus n'écoute sur la ClusterIP ; les EndpointSlices avec `ready` et `serving` sont la source de vérité des backends.
5. **Testez toujours dans l'ordre nom, ClusterIP, Pod backend.** Un échec au nom seul pointe le DNS ou le cache ; un échec à la ClusterIP alors que le Pod répond pointe EndpointSlice, port ou datapath.
6. **Le DNS est un suspect majeur.** `ndots:5`, les suffixes `search`, un `forward` cassé, un `kube-dns` sans endpoints ou un Egress qui oublie UDP et TCP 53 expliquent beaucoup de « Services tombés ».
7. **Gateway API sépare infrastructure et application.** Lisez `Programmed` côté Gateway, `Accepted` et `ResolvedRefs` côté route, vérifiez le `Host`, le SNI, les SAN, le certificat et le `ReferenceGrant`.
8. **En BGP et en egress, vérifiez le retour et l'IP source réelle.** Une session établie ne garantit pas qu'un préfixe est accepté ; une annonce acceptée ne garantit pas la route de retour ; un NAT ne fixe pas l'IP source sans politique appliquée.
9. **NetworkPolicy est additive et directionnelle.** Deny par défaut, OU entre éléments d'une liste, ET entre sélecteurs d'un même élément, DNS explicite, et vérification que le CNI applique réellement l'objet.
10. **Chiffrer, authentifier et autoriser sont trois contrôles distincts.** WireGuard ou IPsec protègent le transport, mTLS et SPIFFE authentifient la charge, les politiques L7 et le RBAC autorisent ; aucun ne remplace les autres. Et un bon diagnostic finit toujours par un postmortem et un test de non-régression.

## 4. Le mécanisme réel

Pour une session de **2 heures**, consacrez environ 25 minutes au cœur CNI et IPAM, 30 minutes aux Services, DNS et Gateway API, 20 minutes à la gestion avancée du trafic, 25 minutes à la sécurité et 20 minutes à l'observabilité. Lisez chaque chapitre, récitez le bloc « À retenir », puis vérifiez que vous savez expliquer sans notes : la différence entre Pod CIDR, Service CIDR et Node CIDR ; pourquoi une ClusterIP n'est pas un serveur ; comment `ndots:5` multiplie les requêtes ; la différence entre ET et OU dans une NetworkPolicy ; et pourquoi une session BGP établie ne garantit pas un service joignable.

Pour une session de **4 heures**, ajoutez des exercices sur un cluster de laboratoire. Première heure : créez un Pod, entrez dans son namespace avec `nsenter`, inspectez `ip addr`, `ip route` et `ip neigh`, puis capturez sur le veth. Deuxième heure : déployez un Service à plusieurs réplicas, cassez le selector puis le `targetPort`, lisez les EndpointSlices, testez le DNS avec `dig` et `ndots`. Troisième heure : appliquez un default-deny, ajoutez l'Egress DNS et l'Ingress applicatif, testez un flux autorisé et un flux refusé, puis vérifiez un TLS Gateway avec `openssl s_client`. Quatrième heure : testez une politique d'egress ou une annonce BGP avec un client hors cluster, puis simulez un « 503 après déploiement » et rédigez un postmortem court.

Une fiche utile tient sur une page. Commandes réflexes : `kubectl get pod -o wide`, `describe pod`, `get events --sort-by=.lastTimestamp`, `get endpointslices`, `exec ... -- ip route`, `exec ... -- cat /etc/resolv.conf`, `exec ... -- getent hosts`, `exec ... -- curl -v`, `sudo conntrack -L`, `sudo tcpdump -ni any`, `kubectl get gateway,httproute -o yaml`, `kubectl get networkpolicies -A`, `openssl s_client`, `hubble observe` et `kubectl auth can-i`. Les cinq pièges coûteux : croire qu'un `ping` sur une ClusterIP prouve quelque chose ; oublier le DNS en UDP et TCP 53 ; confondre ET et OU ; conclure depuis `Accepted` sans vérifier `Programmed`, `ResolvedRefs`, SAN et ReferenceGrant ; diagnostiquer sans lire DNS, EndpointSlices, datapath, routes et capture dans le bon namespace.

## 5. L'application

- Refaire les TP et les ateliers du cours en cachant les corrigés.
- Produire une fiche d'une page : définitions, ordres de grandeur, commandes réflexes et pièges.
- Répondre aux quiz des chapitres puis à l'examen final sans relire.

## 6. La vérification

- [ ] Je peux expliquer sans notes : **Le réseau Kubernetes est du Linux.**.
- [ ] Je peux expliquer sans notes : **Trois plans d'adresses ne doivent jamais se chevaucher**.
- [ ] Je peux expliquer sans notes : **Le CNI est un contrat, pas un produit.**.
- [ ] Je peux expliquer sans notes : **Un Service est une adresse virtuelle et des règles.**.
- [ ] Je peux expliquer sans notes : **Testez toujours dans l'ordre nom, ClusterIP, Pod backend.**.
- [ ] Je peux expliquer sans notes : **Le DNS est un suspect majeur.**.
- [ ] Je peux expliquer sans notes : **Gateway API sépare infrastructure et application.**.
- [ ] Je peux expliquer sans notes : **En BGP et en egress, vérifiez le retour et l'IP source réelle.**.
- [ ] Je peux expliquer sans notes : **NetworkPolicy est additive et directionnelle.**.
- [ ] Je peux expliquer sans notes : **Chiffrer, authentifier et autoriser sont trois contrôles distincts.**.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->

<!-- DETAIL:FIN -->
