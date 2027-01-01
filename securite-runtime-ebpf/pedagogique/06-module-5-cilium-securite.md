# Module 5 — Cilium : réseau, politiques et visibilité eBPF

> [← Module 4](05-module-4-tetragon.md) · [Index](README.md) · [Module 6 →](07-module-6-detection-reponse.md)

## 📖 Leçon du jour

Tu vas voir comment Cilium déplace le pare-feu des pods **dans le datapath eBPF** : chaque paquet est jugé au plus près du veth, sur une **identité** dérivée des labels et non sur une IP. L'objectif : écrire des politiques L3/L4 puis L7 HTTP et DNS, prouver autorisations et refus dans Hubble, chiffrer les liens, et éviter les pièges qui coupent un cluster ou laissent fuiter des données.

**Durée** : 4 h · **TP associé** : TP 5 · **Prérequis** : modules 1, 2 et 4, labels, Services, DNS, HTTP ; `kind`, `helm`, `kubectl`, CLI `cilium`, `jq`, Docker/Podman, 8 Go de RAM, 2 nœuds kind, images `nginx:alpine` et `nicolaka/netshoot`.

## 🏠 L'analogie du prof : le bâtiment à badges

Cilium est un **bâtiment dont chaque porte vérifie un badge, pas une adresse postale**. Le badge est l'identité dérivée des labels ; les portes sont les politiques. Le videur contrôle badge et port (L3/L4), ou lit le formulaire pour n'accepter que `GET /api` (L7). Hubble est la **caméra des portes** : elle montre passages et refus, pas les fichiers ni les processus.

Enjeu hedge fund : une politique erronée coupe un moteur d'ordres ; une sortie trop large laisse fuiter jetons ou données. Exigences : identités stables, allow-lists testées positif/négatif, sorties contrôlées, chiffrement inter-nœuds, preuves Hubble exportées, rollback testé. L7 et chiffrement coûtent en latence : mesure.

> ⚠️ **Piège** : Cilium n'est pas qu'un pare-feu de pods. Il remplace aussi kube-proxy et le CNI ; une erreur de datapath ou de politique peut isoler tout le cluster, pas seulement une application.

## 5.1 Du CNI classique au datapath eBPF

Dans un CNI classique, iptables/kube-proxy routent et filtrent en espace noyau via de longues chaînes ; dans Cilium, l'agent charge des programmes eBPF attachés au datapath (veth, `tc`, XDP) et remplit des maps (endpoints, identités, Services).

```mermaid
flowchart LR
    PA["Pod A identite 12345"] -->|veth| TC["tc ingress/egress eBPF"]
    TC --> POL["Politique L3/L4/L7"]
    POL -->|ALLOW| RT["Routage / LB eBPF"]
    POL -->|DROPPED| HUB["Compteur flux vers ring buffer Hubble"]
    RT --> ENC["Chiffrement WireGuard / IPsec"]
    ENC --> NET["Reseau / autre noeud"]
```

📐 **[Schéma : le datapath Cilium, du veth au chiffrement et aux verdicts Hubble](diagrams/reseau-cilium.svg)**

- **Agent et maps** : l'agent applique les politiques dans le noyau, au plus près du paquet.
- **Remplacement de kube-proxy** : avec `kubeProxyReplacement=true`, les Services sont résolus dans eBPF et le load-balancer de socket est local, sans aller-retour. Fournis `k8sServiceHost` / `k8sServicePort`, sinon les pods ne joignent plus l'API.
- **Identités** : les labels deviennent un entier ; un pod recréé avec les mêmes labels garde la même identité. Ce n'est jamais une IP.
- **Datapath** : tunnel VXLAN/Geneve (simple, MTU réduit), routage natif, XDP optionnel ; tunnel et chiffrement cumulés réduisent encore le MTU.

```bash
cilium status
cilium config view | grep -Ei 'kube-proxy|tunnel|encryption|hubble'
kubectl get ciliumendpoints -A | head
```

`cilium status` doit montrer `Cilium`, `Operator` et `Hubble` à `OK`, plus l'encryption si active ; un `KO` sur `KubeProxyReplacement` vient souvent de `k8sServiceHost` ou d'un kube-proxy résiduel. `cilium config view` donne les options effectives. `kubectl get ciliumendpoints -A` vérifie IP, identité et état `ready` : un endpoint non prêt signale un problème d'IPAM, de route ou d'agent.

> ⚠️ **Piège** : un pod `Running` ne prouve pas un datapath sain. Vérifie `cilium status` et les endpoints.

## 5.2 Identités et politiques L3/L4

Le modèle est une **allow-list** : sans politique ciblant un endpoint, tout passe ; dès qu'une politique le sélectionne en ingress, tout ingress non autorisé est refusé (default deny implicite sur cette direction). Les règles de plusieurs politiques se cumulent (union) ; les règles `deny` prévalent mais compliquent le raisonnement.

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

**Lecture pas à pas** : `endpointSelector: app=api` cible les endpoints du namespace `lab` portant ce label, pas les autres namespaces. La règle `ingress` autorise uniquement `app=client` ; tout le reste de l'ingress de `api` est refusé, mais l'egress reste libre sans règle `egress` explicite. Pour autoriser un namespace entier, ajoute le label `"k8s:io.kubernetes.pod.namespace": lab` (labels de namespace : préfixe `k8s:io.cilium.k8s.namespace.labels.`). `toPorts` n'ouvre que 80/TCP : 443 ou 8080 restent refusés. La règle cible l'endpoint destination, pas le Service.

```mermaid
flowchart TD
    REQ["Requete vers api:80"] --> SEL{"api selectionne en ingress ?"}
    SEL -->|"Non"| PASS["Tout passe"]
    SEL -->|"Oui"| L34{"app=client autorise sur 80/TCP ?"}
    L34 -->|"Non"| DROP["DROPPED (preuve Hubble)"]
    L34 -->|"Oui"| L7{"Regle L7 presente ?"}
    L7 -->|"Non"| OK["200"]
    L7 -->|"Oui"| M{"GET et chemin autorises ?"}
    M -->|"Oui"| OK
    M -->|"Non"| P403["403 du proxy + DROPPED"]
```

| Sélecteur | Cible | Piège |
|---|---|---|
| `fromEndpoints` / `toEndpoints` | Pairs par labels | Confondre labels de pods et de namespaces |
| `fromCIDR` / `toCIDR` | Plages IP | Ne suit pas les changements d'IP |
| `entities` | `world`, `cluster`, `host` | `world` ouvre tout l'extérieur |
| `policyAuditMode` | Journalise sans bloquer | Transition, jamais permanent |

`CiliumNetworkPolicy` (CNP) est namespaced ; `CiliumClusterwideNetworkPolicy` (CCNP) est cluster-scoped et une CCNP trop large provoque une panne globale.

> ⚠️ **Erreur de débutant** : appliquer une politique sans vérifier le label (`kubectl get pods -n lab --show-labels`), puis conclure qu'elle ne marche pas. Autre piège : sélectionner le client en egress DNS et oublier d'autoriser `api`.

## 5.3 L7, DNS et sorties maîtrisées

Une règle L7 fait passer le trafic par un **proxy Cilium (Envoy)** qui lit la requête et rend un verdict applicatif.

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

`rules.http` n'autorise que `GET` sur `/api/...` ; le reste reçoit un `403` du proxy et un verdict `DROPPED` dans Hubble. Le port passe par le proxy, avec un surcoût latence/mémoire. **Piège TLS** : sur 443 sans terminaison, le contenu est illisible ; une règle sur le chemin est inopérante, Cilium voit au mieux le SNI. Ne confonds pas visibilité L7 et contrôle du chiffré.

**DNS et FQDN.** Le proxy DNS intercepte les requêtes vers les serveurs autorisés et filtre les noms via `rules.dns.matchPattern`. Une règle DNS **n'autorise jamais TCP** : il faut ajouter une règle L3. `toFQDNs` autorise les IP résolues pour un nom, avec un cache qui suit les TTL. Pièges : TTL courts ou résolutions multiples donnent des refus transitoires ou des fenêtres trop larges ; `toFQDNs` exige une résolution après application ; autoriser `*.` ou tous les types DNS ouvre un canal d'exfiltration. Pour une contrepartie stable, préfère un CIDR documenté ou une egress gateway.

> 🏦 **En production** : active L7 seulement sur les API utiles et journalise les refus, pas tous les en-têtes. Un flux L7 contient URL, hôtes et parfois jetons : journal sensible. Pour les sorties courtiers, documente l'IP de sortie (egress gateway), la politique et la preuve Hubble.

## 5.4 Chiffrement et Cluster Mesh

| Critère | WireGuard | IPsec |
|---|---|---|
| Mise en place | Simple, clés gérées par Cilium, interface `cilium_wg0` | XFRM, clés externes possibles selon mode |
| Performance | Bonne, chiffrement léger | Bonne, offload matériel possible |
| Conformité | Valider avec les exigences cryptographiques/FIPS | Souvent attendu en environnement régulé, à valider |
| Dépannage | `cilium status`, état WireGuard | `ip xfrm state`, compteurs |

Les deux chiffrent **pod-à-pod entre nœuds**, pas à l'intérieur d'un nœud ni à la place de TLS applicatif ; teste MTU et latence. Le **Cluster Mesh** fédère plusieurs clusters via un k/v store (endpoints, identités, Services globaux) : production/recherche, DR, proximité des données, migration. Pièges : version skew, latence, labels identiques entre environnements, dépendance au k/v store, politiques à écrire dans les deux sens.

Le **mTLS applicatif** repose sur des identités de workload (SPIFFE) et se configure selon l'édition et la version : vérifie la disponibilité et ne confonds pas **chiffrement de lien** et **authentification mutuelle**. WireGuard/IPsec protègent le transport entre nœuds ; mTLS authentifie les deux applications.

## 5.5 Hubble : voir, prouver, exporter

Hubble observe les flux du datapath Cilium : verdicts, identités, IP, ports, protocole, DNS et L7. Il se compose du serveur de flux dans l'agent, du **relay** (4245 par défaut) qui agrège les nœuds, de la **CLI** `hubble` et de l'**UI**.

```bash
cilium hubble port-forward &
hubble status
hubble observe --namespace lab --last 20
hubble observe --namespace lab --verdict DROPPED --last 50
hubble observe --namespace lab --protocol DNS --last 30
hubble observe --namespace lab --type l7 --last 30
hubble observe --namespace lab -o json --last 5 | jq .
```

`port-forward` expose le relay ; sans lui, chaque agent n'expose que son nœud. `hubble status` vérifie relay et pairs : un flux vide peut venir d'une déconnexion. `--verdict DROPPED` est la **preuve négative** ; `--protocol DNS` et `--type l7` ne donnent du détail que si la visibilité est active. `--follow` sert au test en direct ; `-o json` s'exporte vers un SIEM, avec normalisation des champs à l'ingestion car ils évoluent entre versions. L'accès au relay et à l'UI doit être protégé (port-forward, TLS/mTLS aux points d'exposition) : les métadonnées L7 sont sensibles.

**Ce que Hubble voit** : flux, identités, ports, verdicts, requêtes DNS, requêtes HTTP si L7 activé. **Ce qu'il ne voit pas** : fichiers, processus, appels système, ni trafic hors datapath Cilium. C'est pourquoi il ne remplace ni Tetragon ni Falco.

Exporte métriques (flux, paquets TCP, DNS/HTTP, drops) et flux utiles ; échantillonne le volume, conserve plus longtemps drops et segments sensibles, restreins l'accès aux métadonnées L7. Le buffer est fini : surveille les pertes, Hubble n'est pas une archive.

## 5.6 Limites et pièges

- **Lock-in CNI** : changer de CNI en production est un projet ; documente datapath, options et version cible.
- **Politique sans effet** : label absent, mauvais namespace, clé `k8s:` mal écrite ou audit encore actif ; vérifie avec `cilium endpoint get` et Hubble.
- **DNS et coût** : proxy DNS et CoreDNS sont critiques ; L7 ajoute latence et mémoire, le chiffrement du CPU et réduit le MTU ; mesure p50/p99.
- **L7 partiel et mesh** : TLS non terminé invisible, DNS ne bloque pas l'accès par IP ; teste coupure inter-cluster, version skew et rollback.

**À savoir expliquer** : pourquoi une politique qui sélectionne un endpoint en ingress refuse le reste ; pourquoi l'identité est préférable à l'IP ; comment DNS proxy et cache FQDN suivent les TTL ; pourquoi Hubble ne voit ni fichiers ni processus ; pourquoi chiffrement de transport et mTLS applicatif sont distincts.

## 5.7 TP 5 — Cilium sur kind : L3/L4, L7/DNS, refus prouvé, chiffrement

**Objectif** : Cilium et Hubble sur kind (2 nœuds), politiques L3/L4 puis L7/DNS, preuves positives/négatives Hubble, option WireGuard, nettoyage.

### Étape 1 — Cluster sans CNI par défaut et installation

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

`disableDefaultCNI` et `kubeProxyMode: none` évitent deux datapaths concurrents ; `k8sServiceHost` permet aux pods de joindre l'API sans kube-proxy (si le nom ne résout pas, prends l'IP du conteneur control-plane via `docker inspect`). **Attendu** : `Cilium: OK`, `Operator: OK`, `Hubble: OK`. En `CrashLoopBackOff` : `kubectl -n kube-system logs ds/cilium -c cilium-agent --tail=100`.

### Étape 2 — Déployer client, API et vérifier le trafic initial

```bash
kubectl create namespace lab
kubectl -n lab run api --image=nginx:alpine --labels app=api --port=80
kubectl -n lab expose pod api --name=api --port=80 --target-port=80
kubectl -n lab run client --image=nicolaka/netshoot --labels app=client -- sleep 3600
kubectl -n lab wait --for=condition=Ready pod/api pod/client --timeout=120s
kubectl -n lab exec client -- curl -s -o /dev/null -w 'avant=%{http_code}\n' http://api/
```

**Attendu** : `avant=200`. Si `curl` échoue, vérifie `cilium status`, les endpoints et l'IPAM avant d'accuser la politique.

### Étape 3 — L3/L4 : autoriser le client, refuser l'intrus et le prouver

Applique la CNP `api-allow-client` de 5.2, puis :

```bash
kubectl -n lab exec client -- curl -s -o /dev/null -w 'client=%{http_code}\n' http://api/
kubectl -n lab run intruder --image=nicolaka/netshoot --labels app=intruder -- sleep 3600
kubectl -n lab wait --for=condition=Ready pod/intruder --timeout=120s
kubectl -n lab exec intruder -- curl -s -m 5 http://api/ || echo "intrus bloque (code=$?)"
cilium hubble port-forward &
hubble observe --namespace lab --verdict DROPPED --last 20
```

**Attendu** : `client=200` ; l'intrus échoue et un flux `DROPPED` `intruder -> api` apparaît dans Hubble (preuve négative). La politique cible l'identité `app=api`, pas le nom du pod.

### Étape 4 — L7 HTTP puis DNS

Applique la CNP `api-allow-get-root` (5.3, `GET /`), puis :

```bash
kubectl -n lab exec client -- curl -s -o /dev/null -w 'GET_root=%{http_code}\n' http://api/
kubectl -n lab exec client -- curl -s -o /dev/null -w 'GET_admin=%{http_code}\n' http://api/admin
kubectl -n lab exec client -- curl -s -o /dev/null -w 'POST_root=%{http_code}\n' -X POST http://api/
hubble observe --namespace lab --type l7 --last 20
```

**Attendu** : `GET_root=200`, `GET_admin=403`, `POST_root=403`. Un `404` sur `/admin` (réponse nginx) signifie que la règle L7 n'est pas active. Les politiques L3/L4 et L7 se cumulent.

Ajoute l'egress DNS filtré (`client-egress-dns`) :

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

**Attendu** : `api.lab.svc.cluster.local` résout ; `example.com` est refusé ; `apres_dns=200` car la seconde règle autorise l'egress vers `api`. Hubble montre la requête autorisée et le refus. Teste avec un nom jamais résolu avant la politique : un cache masquerait le refus.

### Étape 5 — Option chiffrement WireGuard

```bash
helm upgrade cilium cilium/cilium -n kube-system --reuse-values \
  --set encryption.enabled=true --set encryption.type=wireguard
kubectl -n kube-system rollout status ds/cilium --timeout=180s
cilium status | grep -i -E 'encryption|wireguard|ipsec'
docker exec lab-cilium-worker ip -d link show cilium_wg0
kubectl -n lab exec client -- curl -s -o /dev/null -w 'chiffre=%{http_code}\n' http://api/
```

**Attendu** : `Encryption: Wireguard`, interface `cilium_wg0` sur le worker, `chiffre=200`. Si WireGuard manque, l'option reste inactive ou l'agent échoue : lis les logs. Alternative `encryption.type=ipsec` (`ip xfrm state`). Le chiffrement réduit le MTU et ajoute du CPU : teste les deux.

### Étape 6 — Nettoyage et critères de réussite

```bash
kubectl delete namespace lab --ignore-not-found
helm uninstall cilium -n kube-system
kill %1 2>/dev/null || true
kind delete cluster --name lab-cilium
rm -f /tmp/lab-cilium-kind.yaml
```

**Critères** : Cilium/Hubble prêts sur 2 nœuds ; client autorisé, intrus refusé avec preuve Hubble `DROPPED` ; L7 `GET /` 200, `GET /admin` et `POST /` 403 ; DNS interne autorisé, externe refusé avec preuve Hubble ; WireGuard actif et trafic fonctionnel ; cluster supprimé et port-forward arrêté.

**Erreurs fréquentes** : `cilium status` en `KO` sur `KubeProxyReplacement` → `k8sServiceHost`/`k8sServicePort` ; intrus qui passe → vérifie que la CNP est dans le namespace `lab` et que le label `app=api` est bien porté ; `404` au lieu de `403` → règle L7 inactive ou mauvaise méthode/chemin ; DNS externe qui résout → politique appliquée après une résolution en cache.

## 🧠 Vérifie ta compréhension

1. Pourquoi une politique Cilium qui sélectionne un endpoint en ingress refuse-t-elle le trafic non listé, alors que sans politique tout passe ?

<details><summary>Voir la réponse</summary>

Dès qu'un endpoint est sélectionné dans une direction, Cilium y applique une allow-list : toute règle absente est refusée. Sans politique, l'endpoint n'est pas isolé. L'isolement vient du ciblage ; l'autre direction reste ouverte sauf règle d'egress.

</details>

2. Un pod est recréé avec une nouvelle IP mais les mêmes labels. Que devient son identité et pourquoi est-ce utile ?

<details><summary>Voir la réponse</summary>

L'identité dérive des labels : mêmes labels = même identité, et les politiques s'appliquent sans mise à jour de CIDR. Recréations et déplacements ne cassent pas les règles ; un changement de label ou de namespace peut créer une nouvelle identité.

</details>

3. Que voit et que ne voit pas Hubble, et pourquoi ne remplace-t-il pas Tetragon ou Falco ?

<details><summary>Voir la réponse</summary>

Hubble voit les flux du datapath Cilium : identités, IP, ports, protocole, verdicts, DNS et L7 si activé. Il ne voit ni fichiers, ni processus, ni appels système, ni trafic hors datapath. Falco et Tetragon couvrent la détection comportementale et l'enforcement de processus.

</details>

4. Quelles conditions permettent à une règle L7 HTTP de lire méthode et chemin, et quel est le piège avec TLS ?

<details><summary>Voir la réponse</summary>

Il faut dévier le trafic vers le proxy L7 et rendre le contenu lisible (HTTP clair ou TLS terminé). Sur TLS non terminé, le proxy ne voit pas la requête — au mieux le SNI : une règle méthode/chemin est inopérante. Une règle L7 sur 443 ne contrôle pas l'URL sans terminaison ni mTLS.

</details>

5. Compare WireGuard et IPsec dans Cilium, avec deux pièges de mise en production.

<details><summary>Voir la réponse</summary>

WireGuard est simple, géré par Cilium, avec une interface dédiée ; IPsec passe par XFRM, accepte des clés externes et l'offload, et est souvent attendu en environnement régulé. Pièges : baisse du MTU et FIPS/gestion des clés à valider ; diagnostic différent (`cilium status` contre `ip xfrm state`). Les deux chiffrent entre nœuds, pas à l'intérieur d'un nœud ni à la place de TLS ou de mTLS.

</details>

6. Pourquoi une règle DNS autorise-t-elle un nom sans forcément autoriser la connexion TCP vers ce nom ?

<details><summary>Voir la réponse</summary>

Parce que le proxy DNS ne filtre que les requêtes DNS : une règle `rules.dns.matchPattern` n'autorise jamais TCP. Il faut ajouter une règle L3 vers la destination, ou utiliser `toFQDNs` qui autorise les IP résolues pour ce nom. Le cache FQDN suit les TTL : un nom déjà résolu peut masquer un refus.

</details>

7. Pourquoi un `DROPPED` dans Hubble est-il une preuve, et pourquoi un pod `Running` ne suffit-il pas à prouver un datapath sain ?

<details><summary>Voir la réponse</summary>

Parce que Hubble journalise le verdict rendu par le datapath pour un flux précis, avec les identités source et destination : le refus est observé côté noyau, pas déduit d'un échec applicatif. Un pod `Running` indique seulement que le conteneur tourne : il faut vérifier `cilium status`, les `ciliumendpoints` prêts et les flux Hubble pour conclure que le datapath fonctionne.

</details>

## ✅ Synthèse

- Cilium attache des programmes eBPF au datapath (veth, `tc`, XDP), remplit des maps et peut remplacer kube-proxy (`kubeProxyReplacement=true`, avec `k8sServiceHost` / `k8sServicePort`).
- Identité = entier dérivé des labels, pas une IP : un pod recréé garde la même identité ; un changement de label ou de namespace peut en créer une autre.
- Une `CiliumNetworkPolicy` est namespaced, une CCNP est cluster-scoped. Dès qu'un endpoint est sélectionné dans une direction, tout le reste de cette direction est refusé ; les règles se cumulent en union.
- L7 (HTTP méthode/chemin) passe par un proxy Envoy et exige un trafic lisible ; sur TLS non terminé, Cilium voit au mieux le SNI.
- DNS : `rules.dns.matchPattern` filtre les noms mais n'autorise jamais TCP ; `toFQDNs` s'appuie sur un cache suivant les TTL et exige une résolution après application.
- WireGuard (`cilium_wg0`) et IPsec chiffrent pod-à-pod entre nœuds, pas à l'intérieur d'un nœud ni à la place du TLS/mTLS applicatif ; Cluster Mesh fédère via un k/v store avec ses pièges de version et de labels.
- Hubble (agent, relay 4245, CLI, UI) prouve les verdicts `DROPPED`, le DNS et le L7 ; il ne voit ni fichiers ni processus et n'est pas une archive.
- TP 5 : kind sans CNI ni kube-proxy, `client=200` / intrus `DROPPED`, L7 `GET_root=200` / `GET_admin=403` / `POST_root=403`, DNS interne autorisé et externe refusé, WireGuard actif, nettoyage.

> **À retenir :** Cilium déplace le pare-feu dans le datapath et le raisonnement dans les identités. Une politique se teste toujours par ses deux preuves : le trafic autorisé passe, le trafic interdit est `DROPPED` dans Hubble. Et L7, DNS, chiffrement ne se cumulent pas gratuitement : chacun ajoute latence, MTU ou surface d'erreur.

[← Module 4](05-module-4-tetragon.md) · [Index](README.md) · [Module 6 →](07-module-6-detection-reponse.md)
