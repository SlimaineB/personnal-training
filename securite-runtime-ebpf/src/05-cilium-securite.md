# Module 5 : Cilium : réseau, politiques et visibilité eBPF

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir**
> Cilium filtre le réseau par identité dérivée des labels, pas par adresse IP. Sélectionner un endpoint en entrée ou en sortie bascule cette direction en liste blanche ; les politiques se cumulent. L7, DNS et FQDN sont des couches distinctes, le chiffrement de lien n'est pas du mTLS, et Hubble prouve les flux et les refus mais ne voit ni fichiers ni processus.

## 3. La construction mentale

![Réseau et politiques par identité avec Cilium](assets/diagrams/reseau-cilium.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **5.1 Du CNI classique au datapath eBPF**
- **5.2 Identités et politiques L3/L4 : le modèle de liste blanche**
- **5.3 L7, DNS et sorties maîtrisées**
- **5.4 Chiffrement, Cluster Mesh et Hubble**

## 4. Le mécanisme réel

### 5.1 Du CNI classique au datapath eBPF

Cilium est un **CNI** (*Container Network Interface*) Kubernetes piloté par eBPF. Il remplace ou complète le réseau par défaut, attache des programmes au **datapath** (le chemin des paquets entre interfaces, sockets et services) et gère les identités, les politiques, le load-balancing, le chiffrement et l'observabilité réseau. Il ne se limite pas à un pare-feu de pods : avec l'option de remplacement de kube-proxy, les Services sont résolus dans le datapath et le socket load-balancer local évite un aller-retour réseau. Cette puissance a un prix : une configuration erronée du remplacement de kube-proxy ou une politique trop large peut couper le trafic légitime, y compris l'accès des pods à l'API Kubernetes si les paramètres du serveur d'API sont mal renseignés.

Le datapath reçoit les paquets sur les interfaces virtuelles des pods, applique les programmes eBPF de politique et de routage, éventuellement chiffre, puis transmet vers le nœud suivant ou la destination. Le mode de transport peut être un tunnel de type VXLAN ou Geneve, simple mais qui réduit le MTU, ou un routage natif selon l'environnement. L'agent Cilium charge les programmes, remplit les maps avec les endpoints, les identités et les Services, et applique les politiques au plus près du paquet. L'identité n'est pas l'adresse IP : c'est un entier dérivé des labels d'un endpoint. Un pod recréé avec les mêmes labels conserve la même identité, ce qui rend les politiques stables malgré le recyclage des adresses. Modifier un label change l'identité et donc l'effet des politiques.

L'analogie est celle d'un bâtiment dont chaque porte vérifie un badge, pas une adresse postale. Le badge est l'identité dérivée des labels ; les portes sont les politiques ; le videur contrôle le badge et le port en L3/L4, ou lit le formulaire pour n'accepter qu'une requête HTTP précise en L7. Hubble est la caméra des portes : il montre les passages et les refus, mais pas les fichiers ni les processus. Sur un hedge fund, une politique réseau bien conçue protège le moteur d'ordres et les services de données ; une politique trop large laisse fuiter des jetons ; une politique mal testée coupe la salle de marché. Les exigences sont donc les mêmes qu'ailleurs : identités stables, listes blanches testées, sorties contrôlées, chiffrement inter-nœuds, preuves exportées et retour arrière testé.

Les vérifications de base tiennent en quelques commandes. `cilium status` confirme l'état de l'agent, de l'opérateur et de Hubble, ainsi que le chiffrement s'il est actif. `cilium config view` montre les options effectives : remplacement de kube-proxy, tunnel, chiffrement, Hubble. La liste des endpoints Cilium indique l'adresse, l'identité et l'état de préparation ; un endpoint non prêt signale un problème d'allocation d'adresses, de route ou d'agent. Un pod `Running` ne prouve pas que le datapath est sain : il faut vérifier ces trois couches et, si possible, un test de flux positif et négatif. Enfin, un changement de CNI en production est un projet en soi ; documenter le datapath, les options et la version cible fait partie de la préparation.

### 5.2 Identités et politiques L3/L4 : le modèle de liste blanche

Une `CiliumNetworkPolicy` est un objet Kubernetes qui sélectionne des endpoints par labels et définit des règles d'entrée et de sortie. Le modèle est une **liste blanche** : sans politique sélectionnant un endpoint, tout le trafic passe ; dès qu'une politique le sélectionne en entrée, tout trafic entrant non autorisé est refusé. C'est un basculement important, souvent source de surprises. Si une politique autorise un client en entrée mais oublie le DNS en sortie, le client peut résoudre ou non selon les autres politiques ; si elle cible un endpoint sans vérifier les labels réels, elle peut ne rien sélectionner et donner l'illusion d'être active. Les règles de plusieurs politiques qui ciblent le même endpoint se cumulent : elles forment une union, et une règle de refus explicite peut compliquer le raisonnement.

Une politique typique sélectionne une application par label, autorise une entrée depuis un autre ensemble d'endpoints par label, et limite les ports et protocoles autorisés. Elle cible l'endpoint de destination, pas le Service Kubernetes : le Service répartit vers des pods, mais la politique s'applique aux endpoints qui le composent. Pour autoriser un namespace entier, on utilise les labels du namespace avec le préfixe réservé par Cilium ; confondre labels de pods et labels de namespaces est une erreur fréquente. Les sélecteurs par plage d'adresses (`CIDR`) ne suivent pas les changements d'IP et conviennent aux destinations stables ; les entités comme `world`, `cluster` ou `host` sont pratiques mais dangereuses si elles ouvrent trop largement. Un mode d'audit peut journaliser sans bloquer pendant une transition, mais il ne doit pas devenir permanent.

L'analogie du badge aide à raisonner en identités plutôt qu'en adresses. Un pod `api` du namespace `lab` qui porte le label attendu est reconnu par ce label ; un pod `client` autorisé l'est aussi, quel que soit son IP. Si l'on autorise `client` en entrée sur le port 80, les ports 443 et 8080 restent refusés, et une connexion sortante non prévue n'est pas couverte par cette règle d'entrée. Le raisonnement directionnel est essentiel : une politique qui sélectionne un endpoint en entrée ne restreint pas sa sortie, et inversement. Sur une plateforme de trading, on définit généralement des allow-lists explicites pour les flux entre services, les sorties vers les sources de marché et les accès à l'API, puis on teste chaque flux légitime avant d'activer le refus.

Les pièges sont connus. Appliquer une politique sans inspecter les labels effectifs des pods, puis conclure qu'elle ne fonctionne pas, est l'erreur la plus banale. Sélectionner un client en sortie DNS et oublier d'autoriser l'application destinataire en est une autre. Utiliser une politique cluster-wide pour un besoin local élargit la surface d'impact ; réserver les politiques globales aux règles transverses revues. Enfin, une politique refusée sans preuve n'est pas vérifiable : il faut observer le verdict `DROPPED` dans Hubble, avec le bon namespace et le bon flux, et conserver cette preuve pour l'audit. Une absence de flux n'est pas une preuve de refus si l'on n'a pas vérifié que le trafic a été tenté.

### 5.3 L7, DNS et sorties maîtrisées

Une règle L7 fait passer le trafic concerné par un proxy, souvent Envoy, qui lit la requête et applique un verdict applicatif. On peut ainsi n'autoriser que la méthode `GET` sur un préfixe de chemin, refuser une méthode `DELETE` ou limiter un appel gRPC. Ce contrôle est puissant mais coûteux : le port concerné passe par le proxy, ce qui ajoute latence et mémoire ; le TLS non terminé reste illisible, et une règle sur le chemin HTTP est inopérante sur du trafic chiffré. Cilium voit alors au mieux le SNI et les métadonnées de transport. Il faut donc distinguer visibilité L7, contrôle du clair et inspection du chiffré : ce sont trois niveaux différents, avec des coûts et des limites différents.

Le **DNS** est un canal de sortie à part entière. Un proxy DNS peut intercepter les requêtes vers les serveurs autorisés et filtrer les noms selon des motifs. Une règle DNS n'autorise jamais le trafic TCP vers l'adresse résolue : il faut ajouter une règle L3 distincte. La fonctionnalité `toFQDNs` autorise les adresses résolues pour un nom donné, avec un cache qui suit les durées de vie des enregistrements. Les pièges sont multiples : un TTL court provoque des refus transitoires ; des résolutions multiples ou changeantes élargissent la fenêtre ; une règle appliquée avant la résolution n'a pas encore de cache ; autoriser tous les noms ou tous les types DNS ouvre un canal d'exfiltration. Pour une contrepartie stable, un `CIDR` documenté ou une passerelle de sortie dédiée est souvent plus prévisible qu'une règle FQDN large.

L'analogie du formulaire est ici particulièrement claire : en L3/L4, le videur vérifie le badge et le port ; en L7, il lit la méthode et le chemin ; en DNS, il contrôle le nom demandé, mais pas l'usage qui sera fait de l'adresse obtenue. Un attaquant peut utiliser un domaine autorisé pour résoudre une adresse, puis envoyer des données par un autre canal ou profiter d'un TTL long. De même, un flux L7 contient URL, hôtes et parfois jetons d'authentification : ces journaux sont sensibles et doivent être protégés, minimisés et soumis à une rétention courte. Sur un hedge fund, activer L7 seulement sur les API à haut risque et journaliser les refus, pas tous les en-têtes, est un compromis raisonnable.

### 5.4 Chiffrement, Cluster Mesh et Hubble

Cilium peut chiffrer le trafic entre nœuds avec WireGuard ou IPsec. WireGuard est simple à activer, avec des clés gérées par Cilium et une interface dédiée ; IPsec s'appuie sur XFRM et peut répondre à des exigences de conformité ou d'offload matériel selon l'environnement. Les deux protègent les paquets pod-à-pod entre nœuds, mais pas le trafic à l'intérieur d'un même nœud, et ne remplacent ni TLS applicatif ni mTLS. Le chiffrement de transport et l'authentification mutuelle applicative sont deux couches distinctes : la première protège le lien, la seconde identifie les workloads. Le chiffrement ajoute du CPU et réduit le MTU effectif, surtout cumulé avec un tunnel ; il faut mesurer p50 et p99, vérifier le MTU et tester la charge.

Le **Cluster Mesh** fédère plusieurs clusters en partageant les identités, les Services globaux et un magasin clé/valeur. Il permet des scénarios de production et de recherche, de reprise après sinistre, de proximité des données ou de migration. Les pièges sont connus : versions différentes entre clusters, latence inter-cluster, labels identiques entre environnements, dépendance au magasin clé/valeur, politiques à écrire dans les deux sens. Une identité partagée ne signifie pas qu'une politique est partagée : chaque cluster applique ses propres règles. Tester la coupure d'un cluster, la latence et le retour arrière fait partie de la conception. Enfin, mTLS applicatif avec des identités de workload de type SPIFFE existe selon les éditions et versions ; il faut vérifier la disponibilité et ne pas le confondre avec le chiffrement de lien.

**Hubble** est la couche de visibilité réseau de Cilium. Il expose les flux observés par le datapath, avec identités, verdicts, protocole, ports, DNS et selon configuration L7. On l'interroge via un port-forward vers le relay, puis avec `hubble observe` filtré par namespace, verdict, protocole ou type. `hubble status` vérifie le relay et les pairs : un flux vide peut venir d'une déconnexion, pas d'une absence de trafic. `--verdict DROPPED` donne la preuve négative d'une politique ; `--protocol DNS` et `--type l7` n'affichent du détail que si la visibilité correspondante est active ; `-o json` permet l'export vers un SIEM. Les champs évoluent entre versions : normalisez-les à l'ingestion plutôt que de les interpréter directement dans le SIEM.

Les limites de Hubble sont structurantes : dépendance à Cilium comme CNI, absence de vision fichiers et processus, absence de payload par défaut, buffer de flux fini avec pertes possibles en rafale. Pour l'exploitation, on exporte les métriques de flux, de paquets, de DNS, de HTTP et de refus, on échantillonne les flux à fort volume, on conserve plus longtemps les refus et les flux vers les segments sensibles, et on restreint l'accès aux métadonnées L7. Sur une plateforme multi-tenant, les flux doivent être attribués au bon tenant et les accès filtrés : un flux L7 peut contenir des données client ou des en-têtes d'authentification. Hubble n'est pas une archive ; c'est un capteur dont la preuve doit être collectée et protégée si elle doit servir à un audit ou à une enquête.

Le TP du module met tout cela en pratique sur un cluster à deux nœuds : observation des flux, politique L3/L4, règle L7 et DNS, preuve d'un refus dans Hubble, puis option de chiffrement WireGuard. Le point pédagogique central n'est pas la syntaxe YAML mais la méthode de preuve : un flux légitime passe avant et après la politique, un flux interdit est refusé avec un verdict visible, et le retour arrière est testé. Une politique réseau qui n'est jamais éprouvée par un cas négatif n'est qu'une intention de sécurité.

## 5. L'application

**Objectifs du chapitre**

- Cilium et Hubble sur kind (2 nœuds), politiques L3/L4 puis L7/DNS, preuves positives/négatives Hubble, option WireGuard, nettoyage.

**Mise en pratique guidée**

- **5.7 TP 5 : Cilium sur kind : L3/L4, L7/DNS, refus prouvé, chiffrement** — Cilium et Hubble sur kind (2 nœuds), politiques L3/L4 puis L7/DNS, preuves positives/négatives Hubble, option WireGuard, nettoyage.
  - Étapes : Étape 1 : Cluster sans CNI par défaut et installation · Étape 2 : Déployer client, API et vérifier le trafic initial · Étape 3 : L3/L4 : autoriser le client, refuser l'intrus et le prouver · Étape 4 : L7 HTTP puis DNS

## 6. La vérification

1. Pourquoi une politique Cilium qui sélectionne un endpoint en ingress refuse-t-elle le trafic non listé, alors que sans politique tout passe ?
2. Un pod est recréé avec une nouvelle IP mais les mêmes labels. Que devient son identité et pourquoi est-ce utile ?
3. Que voit et que ne voit pas Hubble, et pourquoi ne remplace-t-il pas Tetragon ou Falco ?
4. Quelles conditions permettent à une règle L7 HTTP de lire méthode et chemin, et quel est le piège avec TLS ?
5. Comparez WireGuard et IPsec dans Cilium, avec deux pièges de mise en production.

<details><summary>Réponses</summary>

1. Dès qu'un endpoint est sélectionné dans une direction, Cilium y applique une allow-list : toute règle absente est refusée. Sans politique, l'endpoint n'est pas isolé. L'isolement vient du ciblage ; l'autre direction reste ouverte sauf règle d'egress.
2. L'identité dérive des labels : mêmes labels = même identité, les politiques s'appliquent sans mise à jour de CIDR. Recréations et déplacements ne cassent pas les règles ; un changement de label ou de namespace peut créer une nouvelle identité.
3. Hubble voit les flux du datapath Cilium : identités, IP, ports, protocole, verdicts, DNS et L7 si activé. Il ne voit ni fichiers, ni processus, ni appels système, ni trafic hors datapath. Falco/Tetragon couvrent la détection comportementale et l'enforcement de processus.
4. Il faut dévier le trafic vers le proxy L7 et rendre le contenu lisible (HTTP clair ou TLS terminé). Sur TLS non terminé, le proxy ne voit pas la requête (au mieux le SNI) : une règle méthode/chemin est inopérante. Une règle L7 sur 443 ne contrôle pas l'URL sans terminaison ni mTLS.
5. WireGuard : simple, géré par Cilium, interface dédiée. IPsec : XFRM, clés externes, offload, souvent attendu en conformité. Pièges : baisse du MTU ; FIPS/gestion des clés à valider ; diagnostic différent (`cilium status` vs `ip xfrm state`).

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
## 5.0 Comprendre les concepts

> **Prérequis et vocabulaire**
> Modules 1, 2 et 4 lus ; labels, Services, DNS, HTTP. TP : `kind`, `helm`, `kubectl`, CLI `cilium`, Docker/Podman, 8 Go de RAM, 2 nœuds kind.

| Terme | Définition précise | Piège ou confusion |
|---|---|---|
| **Cilium** | CNI Kubernetes piloté par eBPF : datapath (tc/XDP, sockets), agent, politiques, Hubble. | Remplace aussi kube-proxy ; pas qu'un pare-feu de pods. |
| **Datapath** | Chemin des paquets (veth, `tc`, routage/LB, interface) où Cilium attache ses programmes. | L3/L4 est filtré dans le noyau ; L7 n'est activé que sur les ports avec règles L7. |
| **Identité** | Entier dérivé des labels d'un endpoint, utilisé par les politiques. | Pas une IP ; label modifié = nouvelle identité. |
| **CiliumNetworkPolicy** | Objet namespacé `cilium.io/v1alpha2`, allow-list L3/L4/L7/DNS/FQDN ; CCNP cluster-scoped. | Sélectionner un endpoint sans règle dans une direction refuse cette direction par défaut ; CCNP trop large = panne globale. |
| **L7 / FQDN** | HTTP/DNS/Kafka via proxy ; `toFQDNs` autorise des noms via cache DNS. | TLS non terminé illisible ; cache TTL vide ou trop large. |
| **Cluster Mesh** | Fédération de clusters : identités, Services globaux, k/v store. | Identités partagées, politiques non ; latence réelle. |
| **Hubble** | Flux du datapath : verdicts, identités, DNS, L7, métriques. | Ne voit ni fichiers ni processus. |

**Analogie.** Cilium est un **bâtiment dont chaque porte vérifie un badge, pas une adresse postale**. Le badge est l'identité dérivée des labels ; les portes sont les politiques. Le videur contrôle badge et port (L3/L4), ou lit le formulaire pour n'accepter que `GET /api` (L7). Hubble est la caméra des portes : passages et refus, pas les fichiers ou processus.

**Enjeu hedge fund.** Une politique erronée coupe un moteur d'ordres ; une sortie trop large laisse fuiter jetons ou données. Exigences : identités stables, allow-lists testées positif/négatif, sorties contrôlées, chiffrement inter-nœuds, preuves Hubble exportées, rollback testé. L7 et chiffrement coûtent en latence : mesurez.

## 5.1 Du CNI classique au datapath eBPF

```text
  Pod A (identité 12345)                         Pod B (identité 67890)
   | veth                                            | veth
   v                                                 v
+---------------------------------------------------------------+  nœud N1
| tc ingress/egress eBPF -> routage / LB -> chiffrement ?       |
|   politique L3/L4/L7 -> verdict ALLOW/DROPPED                 |
|   comptage flux -> ring buffer Hubble                         |
+-----------------------------+---------------------------------+
                              v réseau / autre nœud
```

- **Agent et maps** : l'agent charge les programmes, remplit les maps (endpoints, identités, Services) et applique les politiques dans le noyau, au plus près du paquet.
- **Remplacement de kube-proxy** : avec `kubeProxyReplacement=true`, Services résolus dans eBPF et socket load-balancer local sans aller-retour. Fournissez `k8sServiceHost`/`k8sServicePort`, sinon les pods ne joignent plus l'API.
- **Identités** : les labels deviennent un entier ; un pod recréé avec les mêmes labels garde la même identité.
- **Datapath** : tunnel VXLAN/Geneve (simple, MTU réduit), routage natif, XDP optionnel ; tunnel et chiffrement cumulés réduisent le MTU.

```bash
cilium status
cilium config view | grep -Ei 'kube-proxy|tunnel|encryption|hubble'
kubectl get ciliumendpoints -A | head
```

**Lecture pas à pas** : `cilium status` doit montrer `Cilium`, `Operator` et `Hubble` à `OK`, plus l'encryption si active ; un `KO` sur `KubeProxyReplacement` vient souvent de `k8sServiceHost` ou d'un kube-proxy résiduel. `cilium config view` donne les options effectives. `kubectl get ciliumendpoints -A` vérifie IP, identité et état `ready` ; un endpoint non prêt signale IPAM, route ou agent. Piège : un pod `Running` ne prouve pas un datapath sain.

## 5.2 Identités et politiques L3/L4

Le modèle est une **allow-list** : sans politique ciblant un endpoint, tout passe ; dès qu'une politique le sélectionne en ingress, tout ingress non autorisé est refusé. Les règles de plusieurs politiques se cumulent (union) ; les règles `deny` prévalent mais compliquent le raisonnement.

```yaml
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata:
  name: api-allow-client
  namespace: lab
spec:
  endpointSelector:
    matchLabels:
      app: api
  ingress:
    - fromEndpoints:
        - matchLabels:
            app: client
      toPorts:
        - ports:
            - port: "80"
              protocol: TCP
```

**Lecture pas à pas** : `endpointSelector: app=api` cible les endpoints du namespace `lab` portant ce label, pas les autres namespaces. `ingress` bloque tout ingress de `api` sauf la règle ; l'egress reste libre sans règle `egress` explicite. `fromEndpoints: app=client` autorise par identité ; pour un namespace entier, ajoutez `"k8s:io.kubernetes.pod.namespace": lab` (labels de namespace : préfixe `k8s:io.cilium.k8s.namespace.labels.`). `toPorts` n'autorise que 80/TCP : 443 ou 8080 restent refusés. La règle cible l'endpoint destination, pas le Service.

| Sélecteur | Cible | Piège |
|---|---|---|
| `fromEndpoints` / `toEndpoints` | Pairs par labels | Confondre labels de pods et de namespaces |
| `fromCIDR` / `toCIDR` | Plages IP | Ne suit pas les changements d'IP |
| `entities` | `world`, `cluster`, `host` | `world` ouvre tout l'extérieur |
| `policyAuditMode` | Journalise sans bloquer | Transition, jamais permanent |

> **Erreur de débutant**
> Appliquer une politique sans vérifier le label (`kubectl get pods -n lab --show-labels`), puis conclure qu'elle ne marche pas. Autre piège : sélectionner le client en egress DNS et oublier d'autoriser `api`.

## 5.3 L7, DNS et sorties maîtrisées

Une règle L7 fait passer le trafic par un proxy Cilium (Envoy) qui lit la requête et rend un verdict applicatif.

```yaml
spec:
  endpointSelector:
    matchLabels:
      app: api
  ingress:
    - fromEndpoints:
        - matchLabels:
            app: client
      toPorts:
        - ports:
            - port: "80"
              protocol: TCP
          rules:
            http:
              - method: GET
                path: "/api/.*"
```

**Lecture pas à pas** : `rules.http` n'autorise que `GET` sur `/api/...` ; le reste reçoit un 403 du proxy et un verdict `DROPPED` dans Hubble. Le port passe par le proxy (surcoût latence/mémoire). Sur 443 sans terminaison, le TLS est illisible : une règle sur le chemin est inopérante ; Cilium voit au mieux le SNI. Ne confondez pas visibilité L7 et contrôle du chiffré.

**DNS et FQDN.** Le proxy DNS intercepte les requêtes vers les serveurs autorisés et filtre les noms via `rules.dns.matchPattern` ; une règle DNS n'autorise jamais TCP, il faut ajouter une règle L3. `toFQDNs` autorise les IP résolues pour un nom, avec un cache suivant les TTL. La politique DNS complète est mise en oeuvre au TP. Pièges : TTL courts ou résolutions multiples donnent des refus transitoires ou des fenêtres trop larges ; `toFQDNs` exige une résolution après application ; autoriser `*.` ou tous les types DNS ouvre un canal d'exfiltration. Pour une contrepartie stable, préférez CIDR documenté ou egress gateway.

> **En production / hedge fund**
> Activez L7 seulement sur les API utiles et journalisez les refus, pas tous les en-têtes. Un flux L7 contient URL, hôtes et parfois jetons : journal sensible. Pour les sorties courtiers, documentez l'IP de sortie (egress gateway), la politique et la preuve Hubble.

## 5.4 Chiffrement et Cluster Mesh

| Critère | WireGuard | IPsec |
|---|---|---|
| Mise en place | Simple, clés gérées par Cilium, interface `cilium_wg0` | XFRM, clés externes possibles selon mode |
| Performance | Bonne, chiffrement léger | Bonne, offload matériel possible |
| Conformité | Valider avec les exigences cryptographiques/FIPS | Souvent attendu en environnement régulé, à valider |
| Dépannage | `cilium status`, état WireGuard | `ip xfrm state`, compteurs |

Les deux chiffrent pod-à-pod entre nœuds, pas à l'intérieur d'un nœud ni à la place de TLS applicatif ; testez MTU et latence. **Cluster Mesh** fédère plusieurs clusters via un k/v store (endpoints, identités, Services globaux). Usages : production/recherche, DR, proximité des données, migration. Pièges : version skew, latence, labels identiques entre environnements, dépendance au k/v store, politiques à écrire dans les deux sens. **mTLS applicatif** : identités de workload (SPIFFE) et mTLS selon édition/version ; vérifiez la disponibilité et ne confondez pas chiffrement de lien et authentification mutuelle.

## 5.5 Hubble : voir, prouver, exporter

```bash
cilium hubble port-forward &
hubble status
hubble observe --namespace lab --last 20
hubble observe --namespace lab --verdict DROPPED --last 50
hubble observe --namespace lab --protocol DNS --last 30
hubble observe --namespace lab --type l7 --last 30
hubble observe --namespace lab -o json --last 5 | jq .
```

**Lecture pas à pas** : `port-forward` expose le relay (4245 par défaut) ; sans relay, chaque agent n'expose que son nœud. `hubble status` vérifie relay et pairs : un flux vide peut venir d'une déconnexion. `--verdict DROPPED` est la preuve négative ; `--protocol DNS` et `--type l7` n'affichent du détail que si la visibilité est active. `--follow` sert au test en direct ; `-o json` s'exporte vers un SIEM. Normalisez les champs à l'ingestion, ils évoluent entre versions.

Exportez métriques (flux, paquets TCP, DNS/HTTP, drops) et flux utiles : échantillonnez le volume, conservez plus longtemps drops et segments sensibles, restreignez l'accès aux métadonnées L7. Buffer fini : surveillez les pertes ; Hubble n'est pas une archive.

## 5.6 Limites et pièges

- **Lock-in CNI** : changer de CNI en production est un projet ; documentez datapath, options et version cible.
- **Policy sans effet** : label absent, mauvais namespace, clé `k8s:` mal écrite ou audit encore actif ; vérifiez avec `cilium endpoint get` et Hubble.
- **DNS et coût** : proxy DNS et CoreDNS sont critiques ; L7 ajoute latence/mémoire, le chiffrement CPU et réduit le MTU ; mesurez p50/p99.
- **L7 partiel et mesh** : TLS non terminé invisible, DNS ne bloque pas l'accès par IP ; testez coupure inter-cluster, version skew et rollback.

> **À savoir expliquer**
> Pourquoi une politique qui sélectionne un endpoint en ingress refuse le reste ; pourquoi l'identité est préférable à l'IP ; comment DNS proxy et cache FQDN suivent les TTL ; pourquoi Hubble ne voit ni fichiers ni processus ; et pourquoi chiffrement de transport et mTLS applicatif sont distincts.

## 5.7 TP 5 : Cilium sur kind : L3/L4, L7/DNS, refus prouvé, chiffrement

**Objectif** : Cilium et Hubble sur kind (2 nœuds), politiques L3/L4 puis L7/DNS, preuves positives/négatives Hubble, option WireGuard, nettoyage.

**Prérequis** : `kind`, `kubectl`, `helm`, CLI `cilium`, `jq`, Docker/Podman, 8 Go de RAM, images `nginx:alpine` et `nicolaka/netshoot`.

### Étape 1 : Cluster sans CNI par défaut et installation

```bash
cat > /tmp/lab-cilium-kind.yaml <<'YAML'
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
networking:
  disableDefaultCNI: true
  kubeProxyMode: "none"
  podSubnet: "10.244.0.0/16"
nodes:
  - role: control-plane
  - role: worker
YAML
kind create cluster --name lab-cilium --config /tmp/lab-cilium-kind.yaml
helm repo add cilium https://helm.cilium.io/ && helm repo update
helm install cilium cilium/cilium -n kube-system \
  --set kubeProxyReplacement=true \
  --set k8sServiceHost=lab-cilium-control-plane \
  --set k8sServicePort=6443 \
  --set ipam.mode=kubernetes \
  --set hubble.enabled=true \
  --set hubble.relay.enabled=true
cilium status --wait
```

- `disableDefaultCNI` et `kubeProxyMode: none` évitent deux datapaths concurrents ; `k8sServiceHost` permet aux pods de joindre l'API sans kube-proxy (si le nom ne résout pas, utilisez l'IP du conteneur control-plane via `docker inspect`).
- Attendu : `Cilium: OK`, `Operator: OK`, `Hubble: OK`. En `CrashLoopBackOff`, lisez `kubectl -n kube-system logs ds/cilium -c cilium-agent --tail=100`.

### Étape 2 : Déployer client, API et vérifier le trafic initial

```bash
kubectl create namespace lab
kubectl -n lab run api --image=nginx:alpine --labels app=api --port=80
kubectl -n lab expose pod api --name=api --port=80 --target-port=80
kubectl -n lab run client --image=nicolaka/netshoot --labels app=client -- sleep 3600
kubectl -n lab wait --for=condition=Ready pod/api pod/client --timeout=120s
kubectl -n lab exec client -- curl -s -o /dev/null -w 'avant=%{http_code}\n' http://api/
```

- Attendu : `avant=200`. Si `curl` échoue, vérifiez `cilium status`, les endpoints et l'IPAM avant d'accuser la politique.

### Étape 3 : L3/L4 : autoriser le client, refuser l'intrus et le prouver

```bash
kubectl -n lab apply -f - <<'YAML'
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata:
  name: api-allow-client
spec:
  endpointSelector:
    matchLabels:
      app: api
  ingress:
    - fromEndpoints:
        - matchLabels:
            app: client
      toPorts:
        - ports:
            - port: "80"
              protocol: TCP
YAML
kubectl -n lab exec client -- curl -s -o /dev/null -w 'client=%{http_code}\n' http://api/
kubectl -n lab run intruder --image=nicolaka/netshoot --labels app=intruder -- sleep 3600
kubectl -n lab wait --for=condition=Ready pod/intruder --timeout=120s
kubectl -n lab exec intruder -- curl -s -m 5 http://api/ || echo "intrus bloque (code=$?)"
cilium hubble port-forward &
hubble observe --namespace lab --verdict DROPPED --last 20
```

- Attendu : `client=200` ; l'intrus échoue et un flux `DROPPED` `intruder -> api` apparaît dans Hubble (preuve négative). La politique cible l'identité `app=api`, pas le nom du pod.

### Étape 4 : L7 HTTP puis DNS

```bash
kubectl -n lab apply -f - <<'YAML'
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata:
  name: api-allow-get-root
spec:
  endpointSelector:
    matchLabels:
      app: api
  ingress:
    - fromEndpoints:
        - matchLabels:
            app: client
      toPorts:
        - ports:
            - port: "80"
              protocol: TCP
          rules:
            http:
              - method: GET
                path: "/"
YAML
kubectl -n lab exec client -- curl -s -o /dev/null -w 'GET_root=%{http_code}\n' http://api/
kubectl -n lab exec client -- curl -s -o /dev/null -w 'GET_admin=%{http_code}\n' http://api/admin
kubectl -n lab exec client -- curl -s -o /dev/null -w 'POST_root=%{http_code}\n' -X POST http://api/
hubble observe --namespace lab --type l7 --last 20
```

- Attendu : `GET_root=200`, `GET_admin=403`, `POST_root=403`. Un `404` sur `/admin` (réponse nginx) signifie que la règle L7 n'est pas active. Les politiques L3/L4 et L7 se cumulent.

Ajoutez l'egress DNS filtré puis testez :

```bash
kubectl -n lab apply -f - <<'YAML'
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata:
  name: client-egress-dns
spec:
  endpointSelector:
    matchLabels:
      app: client
  egress:
    - toEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": kube-system
            "k8s-app": kube-dns
      toPorts:
        - ports:
            - port: "53"
              protocol: UDP
          rules:
            dns:
              - matchPattern: "*.lab.svc.cluster.local."
    - toEndpoints:
        - matchLabels:
            app: api
      toPorts:
        - ports:
            - port: "80"
              protocol: TCP
YAML
kubectl -n lab exec client -- nslookup api.lab.svc.cluster.local
kubectl -n lab exec client -- nslookup example.com || echo "DNS externe refuse (code=$?)"
kubectl -n lab exec client -- curl -s -o /dev/null -w 'apres_dns=%{http_code}\n' http://api/
hubble observe --namespace lab --protocol DNS --last 20
hubble observe --namespace lab --verdict DROPPED --last 30
```

- Attendu : `api.lab.svc.cluster.local` résout ; `example.com` est refusé ; `apres_dns=200` car la seconde règle autorise l'egress vers `api`. Hubble montre la requête autorisée et le refus. Testez avec un nom jamais résolu avant la politique : un cache masquerait le refus.

### Étape 5 : Option chiffrement WireGuard

```bash
helm upgrade cilium cilium/cilium -n kube-system --reuse-values \
  --set encryption.enabled=true --set encryption.type=wireguard
kubectl -n kube-system rollout status ds/cilium --timeout=180s
cilium status | grep -i -E 'encryption|wireguard|ipsec'
docker exec lab-cilium-worker ip -d link show cilium_wg0
kubectl -n lab exec client -- curl -s -o /dev/null -w 'chiffre=%{http_code}\n' http://api/
```

- Attendu : `Encryption: Wireguard`, interface `cilium_wg0` sur le worker, `chiffre=200`.
- Si WireGuard manque, l'option reste inactive ou l'agent échoue : lisez les logs. Alternative `encryption.type=ipsec` (`ip xfrm state`). Le chiffrement réduit le MTU et ajoute du CPU : testez les deux.

### Étape 6 : Nettoyage et critères de réussite

```bash
kubectl delete namespace lab --ignore-not-found
helm uninstall cilium -n kube-system
kill %1 2>/dev/null || true
kind delete cluster --name lab-cilium
rm -f /tmp/lab-cilium-kind.yaml
```

Critères : Cilium/Hubble prêts sur 2 nœuds ; client autorisé, intrus refusé avec preuve Hubble `DROPPED` ; L7 `GET /` 200, `GET /admin` et `POST /` 403 ; DNS interne autorisé, externe refusé avec preuve Hubble ; WireGuard actif et trafic fonctionnel ; cluster supprimé et port-forward arrêté.

## 5.8 Quiz

1. Pourquoi une politique Cilium qui sélectionne un endpoint en ingress refuse-t-elle le trafic non listé, alors que sans politique tout passe ?
2. Un pod est recréé avec une nouvelle IP mais les mêmes labels. Que devient son identité et pourquoi est-ce utile ?
3. Que voit et que ne voit pas Hubble, et pourquoi ne remplace-t-il pas Tetragon ou Falco ?
4. Quelles conditions permettent à une règle L7 HTTP de lire méthode et chemin, et quel est le piège avec TLS ?
5. Comparez WireGuard et IPsec dans Cilium, avec deux pièges de mise en production.

<details><summary>Réponses</summary>

1. Dès qu'un endpoint est sélectionné dans une direction, Cilium y applique une allow-list : toute règle absente est refusée. Sans politique, l'endpoint n'est pas isolé. L'isolement vient du ciblage ; l'autre direction reste ouverte sauf règle d'egress.
2. L'identité dérive des labels : mêmes labels = même identité, les politiques s'appliquent sans mise à jour de CIDR. Recréations et déplacements ne cassent pas les règles ; un changement de label ou de namespace peut créer une nouvelle identité.
3. Hubble voit les flux du datapath Cilium : identités, IP, ports, protocole, verdicts, DNS et L7 si activé. Il ne voit ni fichiers, ni processus, ni appels système, ni trafic hors datapath. Falco/Tetragon couvrent la détection comportementale et l'enforcement de processus.
4. Il faut dévier le trafic vers le proxy L7 et rendre le contenu lisible (HTTP clair ou TLS terminé). Sur TLS non terminé, le proxy ne voit pas la requête (au mieux le SNI) : une règle méthode/chemin est inopérante. Une règle L7 sur 443 ne contrôle pas l'URL sans terminaison ni mTLS.
5. WireGuard : simple, géré par Cilium, interface dédiée. IPsec : XFRM, clés externes, offload, souvent attendu en conformité. Pièges : baisse du MTU ; FIPS/gestion des clés à valider ; diagnostic différent (`cilium status` vs `ip xfrm state`).

</details>
<!-- DETAIL:FIN -->
