# Module 5 — Observabilité réseau

**Durée** : 4 h · **Objectif** : mesurer la santé réseau, tracer une requête de bout en bout, exploiter les logs et l'audit, et mener un diagnostic structuré.
**Prérequis** : modules 1 à 4, Prometheus/PromQL de base, notions de tracing distribué.

## 5.1 Les trois signaux, appliqués au réseau

| Signal | Question | Sources typiques |
|---|---|---|
| **Métriques** | Est-ce que ça va, à quelle vitesse, depuis quand ? | kube-state-metrics, cAdvisor, kubelet, CoreDNS, kube-proxy, Calico/Cilium, Envoy/Gateway, nœud (node_exporter), conntrack, eBPF |
| **Traces** | Par où passe la requête et où passe le temps ? | OpenTelemetry, Jaeger/Tempo, Envoy, Istio, Linkerd, instrumentation applicative |
| **Logs** | Que s'est-il passé exactement ? | logs conteneurs, logs CNI/CoreDNS/kube-proxy, journaux d'accès L7, Flow Logs (Cilium Hubble, Calico), audit Kubernetes |

Le réseau est **transversal** : la même panne peut apparaître comme une latence applicative, un 502 du proxy, une erreur DNS ou un timeout TCP. Corréler les signaux avec les **mêmes étiquettes** (namespace, pod, service, node, zone) est la clé.

### Ce qu'il faut mesurer en priorité

- **Santé** : disponibilité des composants CNI, CoreDNS, kube-proxy/Gateway ; redémarrages, `Ready`, erreurs de configuration.
- **Trafic** : requêtes/s, octets/s, paquets/s, connexions établies, taux d'erreur, latence p50/p95/p99.
- **Saturation** : CPU/mémoire des composants réseau, conntrack (`nf_conntrack_count`/`max`), files d'attente, drops/overruns, épuisement des IPAM, maps eBPF, limites de débit.
- **DNS** : requêtes/s, réponses NXDOMAIN/SERVFAIL, latence, cache hits, upstream.
- **Fiabilité du chemin** : retransmissions TCP, reset, timeouts, paquets droppés (`/proc/net/softnet_stat`, `ip -s link`, `nstat`).
- **Configuration** : nombre d'Endpoints prêts, Services sans endpoints, politiques en échec, certificats proches de l'expiration.

## 5.2 Prometheus et PromQL pour le réseau

### Découvrir les métriques disponibles

```bash
# Ports-forward vers Prometheus ou utilisation de l'API
kubectl -n monitoring get svc
kubectl -n monitoring port-forward svc/prometheus-kube-prometheus-prometheus 9090:9090 &
# Lister des métriques (adapter le nom du Service)
curl -s 'http://127.0.0.1:9090/api/v1/label/__name__/values' | jq -r '.data[]' | grep -Ei 'coredns|kube_proxy|cilium|calico|conntrack|container_network' | head -60
```

Requêtes utiles (les noms exacts dépendent des exporters installés) :

```promql
# Trafic réseau par Pod (cAdvisor via kubelet)
sum by (pod, namespace) (rate(container_network_receive_bytes_total{namespace="app"}[5m]))
sum by (pod, namespace) (rate(container_network_transmit_bytes_total{namespace="app"}[5m]))

# Paquets et drops réseau par interface de Pod
sum by (pod) (rate(container_network_receive_packets_dropped_total{namespace="app"}[5m]))

# Erreurs CoreDNS
sum by (instance) (rate(coredns_dns_responses_total{rcode!="NOERROR"}[5m]))
sum(rate(coredns_dns_requests_total[5m])) by (type, proto)
histogram_quantile(0.99, sum(rate(coredns_dns_request_duration_seconds_bucket[5m])) by (le))

# kube-proxy (selon les métriques exposées)
sum by (instance) (rate(kubeproxy_sync_proxy_rules_duration_seconds_count[5m]))
histogram_quantile(0.99, sum(rate(kubeproxy_sync_proxy_rules_duration_seconds_bucket[5m])) by (le))

# Saturation conntrack (node_exporter)
node_nf_conntrack_entries / node_nf_conntrack_entries_limit > 0.8

# Certificats qui expirent dans moins de 14 jours (selon exportateur)
(certmanager_certificate_expiration_timestamp_seconds - time()) / 86400 < 14

# Services dont le nombre d'endpoints prêts est nul (kube-state-metrics)
kube_endpoint_address_available{namespace!~"kube-system"} == 0

# Redémarrages des composants réseau
sum by (pod) (increase(kube_pod_container_status_restarts_total{namespace="kube-system"}[15m])) > 0
```

### Interpréter correctement

- **`rate()` sur un compteur** : toujours sur une fenêtre assez longue (5m, 10m) pour lisser les scrapes ; un compteur qui redémarre crée des artefacts, utilisez `increase()` avec prudence et les métriques de redémarrage.
- **Latence** : p50/p95/p99 via `histogram_quantile` ; une moyenne cache les queues. Regardez la distribution et l'évolution.
- **Erreurs DNS** : `NXDOMAIN` peut être normal (recherches avec search paths) ; `SERVFAIL` et timeouts sont anormaux. Comparez avec les changements de configuration.
- **Drops** : un taux non nul et croissant est un signal ; corrélez avec CPU, conntrack, tailles de paquets et MTU.
- **Saturation** : les seuils fixes sont trompeurs ; une latence qui monte avant la saturation est plus utile qu'un pourcentage unique.

### Golden signals pour un Service

Pour chaque Service critique, surveillez :

1. **Latence** côté client (et côté serveur si possible) en p50/p95/p99.
2. **Trafic** (requêtes/s, octets/s) et sa répartition entre backends.
3. **Erreurs** (5xx, timeouts, resets, DNS, connexions refusées).
4. **Saturation** (CPU, mémoire, connexions, files, GPU pour l'inférence).

Ajoutez la dimension **SLI/SLO** : par exemple « 99 % des requêtes HTTP réussissent en moins de 500 ms sur 28 jours ». Les fenêtres de budget d'erreur guident la priorisation des incidents.

## 5.3 Tracing de bout en bout

Une trace est un arbre de **spans** partageant un `trace_id` : client → DNS → Gateway/Proxy → Service → backend. Chaque span porte une durée, un parent, des attributs (méthode, route, code, peer, pod, nœud). Le tracing distribué permet de répondre à « où passe le temps ? » sans deviner.

### OpenTelemetry en bref

- **Instrumentation** : SDK dans l'application (auto ou manuelle) ou collecteur/sidecar pour les protocoles non instrumentés.
- **Propagation** : en-têtes W3C `traceparent`/`tracestate` (ou B3 selon l'écosystème). Un proxy doit propager les en-têtes, pas les effacer.
- **Collecte** : OTel Collector (récepteurs, processeurs, exporteurs) ou agent du maillage ; échantillonnage (head-based, tail-based).
- **Stockage** : Jaeger, Tempo, backend propriétaire ; corrélation avec les logs via `trace_id`.

### Points d'attention réseau

- **Spans manquants** : un saut non instrumenté (DNS, proxy sans tracing, base de données) n'apparaît pas ; la propagation s'arrête si un intermédiaire supprime les en-têtes.
- **Horloges** : les spans de nœuds différents nécessitent des horloges synchronisées (NTP) ; sinon les durées relatives et l'ordre sont faux.
- **Échantillonnage** : 100 % coûte cher ; un échantillonnage par tête peut manquer les erreurs, un échantillonnage par queue (dans le collecteur) garde les traces lentes/erronées. Expliquez le compromis.
- **Attributs utiles** : namespace, pod, node, service.name, peer.service, adresse IP, port, `net.peer.name`, code HTTP/gRPC, `error`, taille des messages. Évitez les données personnelles ou secrets dans les attributs.
- **Latence réseau vs applicative** : un span client long et un span serveur court suggèrent réseau/file d'attente/proxy ; inversement, un span serveur long pointe l'application.

```bash
# Exemple : envoyer une requête avec un traceparent et la retrouver dans Jaeger/Tempo
TRACE=$(openssl rand -hex 16); SPAN=$(openssl rand -hex 8)
kubectl -n app exec deploy/client -- curl -s -o /dev/null \
  -H "traceparent: 00-${TRACE}-${SPAN}-01" http://web.app.svc.cluster.local/
echo "$TRACE"
```

Interrogez ensuite le backend de traces (UI ou API) avec ce `trace_id` et vérifiez chaque span, ses attributs et les écarts de durée. En examen, on peut vous demander de lire une trace ou d'identifier un saut manquant.

## 5.4 Logs et audit du trafic

### Logs à connaître

| Source | Ce qu'elle révèle | Commande |
|---|---|---|
| Application | Erreurs, codes de retour, latence interne | `kubectl logs` |
| Proxy/Gateway/Ingress | Accès L7, upstream, temps de réponse, retries | logs du contrôleur, pod Envoy/NGINX |
| CNI (Calico/Cilium) | Politiques, gouttes, drops, erreurs BGP/IPAM, flux | `kubectl -n kube-system logs ds/...` |
| CoreDNS | Requêtes, erreurs, upstream | logs CoreDNS |
| kube-proxy | Synchronisation des règles, erreurs | logs kube-proxy |
| kubelet/containerd | Sandbox, CNI, probes | `journalctl -u kubelet -u containerd` |
| Nœud | OOM, soft lockups, drops, conntrack | `journalctl -k`, `dmesg` |
| Audit Kubernetes | Qui a créé/modifié un Service, une politique, un Secret | fichier/journal d'audit de l'apiserver |

### Flow logs et audit réseau

Cilium Hubble expose les flux (source, destination, verdict, politique, L7) et permet des requêtes très précises. Calico propose des logs de politique et, selon l'édition, des flow logs. Vérifiez l'activation, la rétention et le coût.

```bash
# Cilium Hubble (si activé)
kubectl -n kube-system exec ds/cilium -- hubble observe --namespace app --last 50
kubectl -n kube-system exec ds/cilium -- hubble observe --verdict DROPPED --last 50
kubectl -n kube-system exec ds/cilium -- hubble observe --to-pod app/web --protocol http --last 20
# Politiques et verdicts
kubectl get networkpolicies -n app
```

Sans Hubble, activez les logs de politique du CNI (par exemple `policyAuditMode`/logs Felix selon configuration) avec prudence : le volume peut être énorme. Un log de refus doit indiquer la politique et le flux ; corrélez avec le test client.

### Audit Kubernetes

L'audit de l'apiserver enregistre les requêtes (`RequestResponse`, `Metadata`, `Request`) avec utilisateur, verbe, ressource, statut. Pour le réseau, il est utile pour : création/modification de Services, NetworkPolicies, Gateways, secrets TLS, annotations Multus, RBAC. Il ne voit **pas** le trafic des Pods (sauf à travers l'API). Configurez une politique d'audit ciblée pour éviter le bruit.

### Rétention et coût

Logs et traces peuvent coûter plus cher que l'infrastructure. Définissez : ce qui est conservé, combien de temps, à quel niveau, avec quel échantillonnage ; masquez les secrets et données personnelles ; utilisez des index par labels utiles (namespace, service) et non par contenu arbitraire.

## 5.5 Méthode de diagnostic d'incident

### Les six questions

1. **Quoi** : symptôme exact, depuis quand, pour qui (namespace, service, utilisateur) ?
2. **Où** : quel saut du chemin ? (DNS, Service, Gateway, politique, CNI, nœud, application)
3. **Quand** : corréler avec un déploiement, un changement de politique, un certificat, une charge, une panne d'infrastructure.
4. **Quelle ampleur** : un Pod, un nœud, un namespace, un cluster, tous les clusters ?
5. **Quelle couche** : L3/L4/L7, DNS, TLS, identité ?
6. **Quelle preuve** : métrique, trace, log, capture, compteur.

### Arbre de décision simplifié

```text
Le nom DNS se résout ?
├─ non → /etc/resolv.conf, CoreDNS, Service kube-dns, politique 53, upstream
└─ oui → L'IP du Pod répond ?
   ├─ non → CNI, route, politique, MTU, nœud, charge
   └─ oui → Le Service répond ?
      ├─ non → EndpointSlice, port, kube-proxy/eBPF, politique
      └─ oui → Le nom du Service répond ?
         ├─ non → DNS du Service, EndpointSlice, cache
         └─ oui → Gateway/HTTP : status, certificat, route, backend, timeouts
```

### Pendant l'incident

- **Stabiliser** d'abord si nécessaire (rollback, scale, retrait d'une politique), puis comprendre ; conservez les preuves (logs, captures, métriques).
- **Une modification à la fois**, avec une vérification immédiate et un retour arrière possible.
- **Notez la chronologie** : heure de début, changements, actions, observations.
- **Communiquez** avec les équipes concernées ; en examen, gérez le temps et ne restez pas bloqué sur une tâche.

### Après l'incident

Rédigez un postmortem sans blâme : impact, chronologie, cause racine, facteurs contributifs, ce qui a bien fonctionné, actions correctives avec responsables et échéances. Ajoutez des tests de non-régression (politique, alerte, test synthétique). Un incident réseau qui se reproduit est souvent un contrôle manquant : métrique absente, alerte trop tardive, documentation incomplète, ou règle appliquée sans test.

## 5.6 TP 5 — Incidents réseau et postmortem

**Objectif** : diagnostiquer avec métriques, traces et logs, puis documenter.
**Durée** : 1 h 15. **Lab** : cluster de TP avec Prometheus/Grafana (kube-prometheus-stack) et, si possible, Hubble ou Istio/Jaeger.

### Partie A — Observer

1. Déployez une application `web` (nginx) et un client. Générez du trafic (boucle `curl`, éventuellement avec des noms DNS valides et invalides).
2. Interrogez Prometheus : trafic par Pod, erreurs DNS, endpoints prêts, redémarrages. Trouvez au moins trois métriques pertinentes et écrivez une requête PromQL pour chacune.
3. Activez ou utilisez le tracing disponible. Envoyez une requête avec un `traceparent`, retrouvez la trace et listez les spans. Si le tracing n'est pas disponible, décrivez les spans attendus et les attributs utiles.

### Partie B — Trois pannes

4. **Panne DNS** : appliquez une NetworkPolicy qui bloque UDP/TCP 53 pour le client. Constatez avec `dig`, logs CoreDNS et métriques. Corrigez.
5. **Panne Service** : modifiez le selector pour qu'il ne corresponde à aucun Pod. Observez les EndpointSlices, les métriques `kube_endpoint_address_available`, les logs éventuels. Corrigez.
6. **Panne TLS/Gateway** : rendez le Secret TLS invalide ou expirez le certificat. Observez les conditions, les logs du contrôleur et l'erreur client (`curl -v`, `openssl s_client`). Corrigez.
7. Pour chaque panne, notez : heure, symptôme, signal utilisé, hypothèse, test, cause, correctif, temps de résolution.

### Partie C — Postmortem et alerte

8. Rédigez un postmortem d'une page pour la panne Service : impact, chronologie, cause racine, actions.
9. Écrivez deux règles d'alerte Prometheus pertinentes (par exemple endpoints nuls sur un Service critique, taux de SERVFAIL DNS anormal) avec un seuil justifié et une durée. Expliquez pourquoi un seuil trop sensible ou trop lent est problématique.
10. Proposez un test synthétique (blackbox exporter ou CronJob) qui aurait détecté la panne avant les utilisateurs.

### Critères de réussite

- [ ] Vous avez corrélé au moins deux signaux (métriques + logs ou trace) pour une panne.
- [ ] Vous avez identifié la couche fautive sans modifier au hasard.
- [ ] Vous avez rédigé un postmortem clair et des actions concrètes.
- [ ] Vous avez écrit une requête PromQL et une alerte justifiée.
- [ ] Vous avez expliqué ce que l'observabilité réseau ne peut pas voir (par exemple du chiffrement de bout en bout sans terminaison).

## 5.7 Quiz

1. Pourquoi une moyenne de latence est-elle insuffisante pour un Service réseau ? Quelles métriques préférez-vous ?
2. Que signifie un taux élevé de `NXDOMAIN` vs `SERVFAIL` dans CoreDNS ?
3. Un span client dure 2 s, le span serveur 200 ms, aucun span intermédiaire. Que suspectez-vous et comment confirmer ?
4. Pourquoi l'audit Kubernetes ne suffit-il pas à observer le trafic des Pods ?
5. Quelles métriques et commandes utilisez-vous pour détecter la saturation du suivi de connexions ?
6. Qu'est-ce qu'un échantillonnage de traces par queue et quel avantage apporte-t-il ?
7. Citez trois actions de prévention après un incident réseau.

<details>
<summary>Réponses</summary>

1. Une moyenne masque les queues et les minorités lentes ; utilisez p50/p95/p99, la distribution (histogramme), le taux d'erreur et la saturation, corrélés par Service/Pod/zone.
2. `NXDOMAIN` = nom inexistant (peut être normal avec les search paths ou une faute de nom), `SERVFAIL`/timeouts = échec de résolution (CoreDNS, upstream, politique, surcharge), à investiguer.
3. Le temps est passé entre le client et le serveur ou dans un intermédiaire non instrumenté (proxy, DNS, LB, réseau, file). Confirmez avec des métriques proxy/LB, des captures réseau et le tracing du saut manquant.
4. L'audit enregistre les appels à l'apiserver (création/modification d'objets), pas les paquets entre Pods ; il faut les flow logs, métriques, traces et logs d'accès.
5. `node_nf_conntrack_entries`/`limit`, `conntrack -S` (insert_failed, drop), `dmesg` (table full), `sysctl net.netfilter.nf_conntrack_max`, et les métriques de drops/erreurs.
6. L'échantillonnage décide de conserver ou non une trace après l'avoir vue en entier (par exemple dans le collecteur), ce qui permet de garder toutes les traces lentes ou en erreur tout en échantillonnant les traces normales.
7. Par exemple : alerte/test synthétique sur le Service, revue de changement des politiques/certificats, documentation et runbook, formation, postmortem sans blâme, contrôle automatisé (CI) des manifestes réseau.
</details>
