# Avant-propos — CKS, mode d'emploi

Ce cours prépare à la certification **CKS — Certified Kubernetes Security Specialist**, délivrée par la CNCF et la Linux Foundation. C'est un examen **pratique de 2 heures**, proctorisé, sur un cluster réel : il faut durcir, corriger, isoler, auditer et détecter, pas réciter.

Le CKS s'adresse aux administrateurs Kubernetes, SRE, platform engineers et security engineers qui savent déjà exploiter un cluster. **Le CKA est obligatoire** : il faut avoir passé et réussi le CKA avant de tenter le CKS (le CKA n'a pas besoin d'être encore valide). Le CKS est valable **2 ans**, coûte **445 USD** avec un retake inclus, et donne accès à deux tentatives de simulateur Killer.sh de 36 heures. La certification s'appuie sur Kubernetes **v1.37** selon la page Linux Foundation consultée en décembre 2026 ; les mises à jour sont trimestrielles.

> **Avertissement**
> Ce cours utilise des commandes destructives : politiques réseau, RBAC, admissions, `kubeadm`, `cert-manager`, `falco`, `trivy`, `cosign`, `kube-bench`, `kube-linter`, `kubesec`, `AppArmor`, `seccomp`, chiffrement etcd. Travaillez sur un cluster de lab jetable. Sauvegardez `etcd`, les manifestes statiques et les kubeconfigs avant toute modification du plan de contrôle. Ne testez jamais les profils de sécurité sur un cluster partagé.

## Les domaines de l'examen

Les poids publiés varient légèrement entre la page CNCF (10 / 15 / 15), la page Linux Foundation et le curriculum v1.37 (15 / 15 / 10 pour Cluster Setup, Cluster Hardening, System Hardening). **Le curriculum officiel et la page LF indiquent 15 / 15 / 10** ; vérifiez la version du curriculum au moment de l'inscription. Les quatre autres domaines sont à 20 %.

| Domaine | Poids retenu | Contenu principal |
|---|---|---|
| **1 — Cluster Setup** | **15 %** | NetworkPolicy, CIS benchmark, Ingress TLS, métadonnées des nœuds, vérification des binaires, Pod Security Standards, secrets, isolation, chiffrement Pod-à-Pod |
| **2 — Cluster Hardening** | **15 %** | RBAC, ServiceAccounts, accès à l'API, mises à niveau et vulnérabilités |
| **3 — System Hardening** | **10 %** | Empreinte de l'hôte, moindre privilège, exposition réseau, AppArmor, seccomp |
| **4 — Minimize Microservice Vulnerabilities** | **20 %** | Pod Security Standards, secrets, isolation multi-tenant et sandbox, chiffrement Pod-à-Pod |
| **5 — Supply Chain Security** | **20 %** | Images minimales, SBOM, CI/CD, dépôts de confiance, Signature/cosign, analyse statique |
| **6 — Monitoring, Logging and Runtime Security** | **20 %** | Analyse comportementale, détection de menaces, investigation, immutabilité, audit Kubernetes |

## Ce que l'examen attend vraiment

1. **Diagnostiquer avant de casser.** Lisez l'état (`kubectl get`, `describe`, événements, journaux), sauvegardez, modifiez, vérifiez.
2. **Appliquer le moindre privilège.** RBAC, ServiceAccounts, Pod Security, capabilities, seccomp/AppArmor, NetworkPolicy : chaque contrôle doit être testé par une tentative autorisée et une tentative refusée.
3. **Connaître les emplacements.** Manifeste statique de l'apiserver, de kubelet, de etcd ; kubeconfigs ; fichiers de politiques ; journaux d'audit ; socket CRI ; unités systemd.
4. **Lire les résultats des outils.** `kube-bench`, `kube-linter`, `kubesec`, `trivy`, `cosign verify`, `falco`, `kubectl auth can-i`, `openssl` : savoir interpréter et corriger, pas seulement lancer.
5. **Gérer le temps.** 2 heures, plusieurs tâches indépendantes. Une tâche bloquée se met de côté ; les vérifications finales se font avec des commandes reproductibles.
6. **Respecter les versions.** Les CRD, les flags, les admission controllers et les outils évoluent ; lisez `kubectl explain`, les versions de CRD installées et la documentation du cluster plutôt que de recopier un exemple d'une autre version.

## Parcours et TP

| Module | Contenu | TP |
|---|---|---|
| **1 — Cluster Setup** | NetworkPolicy, CIS, TLS Ingress, métadonnées, binaires, Pod Security, secrets, isolation, chiffrement Pod-à-Pod | TP 1 : socle sécurisé |
| **2 — Cluster Hardening** | RBAC, ServiceAccounts, accès API, mises à niveau, vulnérabilités | TP 2 : durcir les identités et l'API |
| **3 — System Hardening** | Hôte minimal, IAM, exposition réseau, AppArmor, seccomp | TP 3 : durcir les nœuds et les Pods |
| **4 — Microservice Vulnerabilities** | PSS avancé, secrets, isolation, sandbox, chiffrement | TP 4 : charges compromises et isolation |
| **5 — Supply Chain Security** | Images, SBOM, signature, registres, analyse statique, admission | TP 5 : chaîne logistique de bout en bout |
| **6 — Monitoring, Logging, Runtime** | Falco, audit, investigation, immutabilité, réponse | TP 6 : détecter et répondre |

Les corrigés sont en **annexe E**. L'examen blanc de 2 heures est en fin de parcours ; les annexes A à D fournissent glossaire, checklists, modèles YAML, sources et aide-mémoire.

## Sources de référence

- CNCF — CKS : https://www.cncf.io/training/certification/cks/
- Linux Foundation — CKS : https://training.linuxfoundation.org/certification/certified-kubernetes-security-specialist/
- Curriculum CKS : https://github.com/cncf/curriculum
- Documentation Kubernetes — Security : https://kubernetes.io/docs/concepts/security/
- Pod Security Standards : https://kubernetes.io/docs/concepts/security/pod-security-standards/
- RBAC : https://kubernetes.io/docs/reference/access-authn-authz/rbac/
- Audit : https://kubernetes.io/docs/tasks/debug/debug-cluster/audit/
- CIS Kubernetes Benchmark : https://www.cisecurity.org/benchmark/kubernetes
- kube-bench : https://github.com/aquasecurity/kube-bench
- Falco : https://falco.org/docs/
- Trivy : https://trivy.dev/
- Sigstore/cosign : https://docs.sigstore.dev/
- Kyverno : https://kyverno.io/docs/
- OPA Gatekeeper : https://open-policy-agent.github.io/gatekeeper/website/docs/
- AppArmor : https://kubernetes.io/docs/tutorials/security/apparmor/
- seccomp : https://kubernetes.io/docs/tutorials/security/seccomp/
- gVisor : https://gvisor.dev/docs/
- Kata Containers : https://katacontainers.io/

# Module 1 — Cluster Setup

**Durée** : 6 h · **Objectif** : poser un socle sécurisé : politiques réseau, référentiel CIS, exposition TLS, protection des métadonnées, vérification des binaires, Pod Security, secrets, isolation et chiffrement Pod-à-Pod.
**Prérequis** : CKA, Linux, réseau Kubernetes, TLS/PKI.

## 1.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> **Ce qu'il faut déjà maîtriser** : anatomie d'un cluster (apiserver, etcd, scheduler, controller-manager, kubelet, kube-proxy/CNI), Pods, Namespaces, Services, Ingress, `kubectl` et notions de TLS. Avoir déjà lu l'avant-propos CKS pour situer les domaines de l'examen.
>
> | Terme | Définition précise | Piège / confusion fréquente |
> |---|---|---|
> | **Surface d'attaque du cluster** | Ensemble des points d'entrée et des composants capables d'agir : API, kubelet, nœuds, CNI, admission, workloads, registres, secrets | Une base durcie mais un kubelet exposé ou un Pod privilégié annule l'effort |
> | **Control plane / data plane** | Control plane : API, etcd, scheduler, contrôleurs ; data plane : nœuds, Pods, CNI, stockage | Compromettre un nœud donne souvent accès à ses secrets et aux identités des Pods |
> | **CIS Kubernetes Benchmark** | Référentiel de contrôles de configuration pour composants et nœuds | Un score kube-bench élevé ne prouve pas la segmentation réseau ni la supply chain |
> | **kube-bench** | Outil qui compare la configuration (fichiers, drapeaux, permissions) au benchmark CIS | Le résultat dépend de la version du benchmark et de l'environnement managé |
> | **NetworkPolicy** | Filtrage L3/L4 déclaratif entre Pods et vers l'extérieur | Sans CNI compatible ou sans politique par défaut, l'objet peut être accepté sans effet |
> | **Ingress / Gateway API** | Exposition L7 et terminaison TLS | Un Ingress sans `tls` ni `BackendTLSPolicy` peut exposer du HTTP en clair côté client ou backend |
> | **Pod Security Standards (PSS)** | Profils `Privileged`, `Baseline`, `Restricted` appliqués via l'admission | PSS ne couvre ni les images, ni le réseau, ni les secrets montés par des CSI |
> | **Admission controller** | Webhook ou contrôle intégré qui accepte, rejette ou modifie une ressource au moment de l'écriture | Un webhook en échec peut bloquer les déploiements ; l'ordre des webhooks compte |
> | **Chiffrement des secrets au repos** | Chiffrement des objets Secret dans etcd via `EncryptionConfiguration` | La clé doit être protégée elle-même (KMS) et les écritures anciennes migrées |
> | **RBAC / ServiceAccount** | Autorisation sur l'API pour des humains et des identités de Pods | Un ServiceAccount avec le secret de son token monté par défaut est une cible |
> | **Image / digest / signature** | Une image est identifiée par un digest ; une signature atteste de son origine | `latest` est mutable ; vérifier avant admission, pas seulement en CI |
> | **Isolation Pod-à-Pod** | Segmentation réseau, mTLS, politiques d'autorisation | Le chiffrement de nœud ne donne pas d'identité applicative ; mTLS sans AuthZ reste insuffisant |
> | **etcd** | Base clé-valeur du cluster, exposant des secrets et l'état complet | Un accès direct à etcd contourne l'apiserver, le RBAC et l'audit |
>
> **Analogie de départ** : le cluster est un bâtiment. Le control plane est le poste de garde (apiserver, badges RBAC, caméras d'audit) ; etcd est le coffre des registres ; les nœuds sont les bureaux ; le CNI est la plomberie entre bureaux ; PSS et admission sont les règles d'ameublement ; la supply chain est le contrôle des colis livrés.
>
> **Lecture pas à pas** : pour chaque composant, demandez *qui peut l'atteindre*, *quelle identité l'authentifie*, *quelle règle l'autorise* et *quelle trace il laisse*. Les sections 1.1 à 1.7 reprennent cette grille et le TP 1 la met en pratique.

Durcir un cluster commence par une **carte de la surface d'attaque** : qui peut parler à quoi, avec quelle identité, par quel chemin, et quelles données ou actions sont accessibles si un composant est compromis. Le plan de contrôle décide, les nœuds exécutent et détiennent souvent des identifiants cloud, les charges exécutent du code applicatif et la chaîne logistique alimente tout le reste. Une compromission combine généralement un accès initial, un mouvement latéral et une persistance : la surface est le produit de ces chemins, pas la simple somme des ports ouverts.

Les **NetworkPolicy** sont une intention L3/L4 appliquée par le CNI : dès qu'une politique sélectionne un Pod dans une direction, le reste est refusé dans cette direction, et plusieurs politiques s'unionnent. Elles ne remplacent ni l'authentification, ni le chiffrement, ni l'autorisation applicative. Les **Pod Security Standards** (Privileged, Baseline, Restricted) imposent un profil de sécurité aux Pods via l'admission ; les secrets doivent être chiffrés au repos, limités en accès et protégés contre les montages excessifs ; le service de métadonnées cloud doit être restreint pour éviter qu'un Pod récupère les identifiants du nœud.

Les **binaires et images** doivent venir de sources vérifiées et être épinglés par digest plutôt que par tag. La vérification d'intégrité, les signatures et l'admission empêchent qu'un artefact modifié soit exécuté. Enfin, le chiffrement Pod-à-Pod (IPsec, WireGuard, mTLS) protège le transport mais ne dit rien de l'identité ni des droits : sécurité réseau, identité et autorisation sont des couches complémentaires. Le module entraîne à raisonner par **défense en profondeur** et à tester chaque contrôle par un cas autorisé et un cas refusé.

## 1.1 Cartographier la surface d'attaque

Durcir un cluster ne consiste pas à cocher une liste de flags : il faut d'abord comprendre **qui peut parler à quoi, avec quelle identité, et par quel chemin**. Un composant qui n'est pas joignable n'a pas besoin d'être parfaitement configuré ; à l'inverse, un port ouvert avec une authentification faible devient une porte d'entrée même si tout le reste du cluster est verrouillé. La cartographie sert donc à prioriser : on protège d'abord ce qui est exposé au réseau ou qui détient une identité puissante, puis on réduit la surface du reste.

Pensez en **zones de confiance** plutôt qu'en liste de composants. Le plan de contrôle est la zone qui décide ; les nœuds sont la zone qui exécute et qui détient souvent des credentials cloud ; les charges sont la zone la moins fiable, car elles exécutent du code applicatif et peuvent être compromises ; la chaîne logistique est la zone qui alimente toutes les autres. Une compromission se propage rarement par un seul saut : elle combine un accès initial (une image piégée, un Pod exposé), un mouvement latéral (réseau plat, jeton de ServiceAccount trop large) et une persistance (webhook, DaemonSet, Secret modifié). La surface d'attaque est donc le produit de ces chemins, pas seulement la somme des ports ouverts.

La table ci-dessous donne une lecture initiale. Pour chaque ligne, demandez-vous : « si cet élément est compromis, quelles données puis-je lire, quelles actions puis-je faire, et comment puis-je rebondir vers un autre nœud ou vers le cloud ? ». C'est cette question qui guide le choix des contrôles et l'ordre du TP.

| Surface | Composants | Risque principal |
|---|---|---|
| **Plan de contrôle** | kube-apiserver (6443), etcd (2379/2380), kubelet (10250), scheduler/controller-manager | Accès non authentifié, certificats faibles, API trop permissive |
| **Nœuds** | SSH, kubelet, runtime, ports hostNetwork, métadonnées cloud | Rebond depuis un Pod, fuite de credentials cloud |
| **Charges** | Pods, Services, Ingress/Gateway, volumes | Conteneur privilégié, évasion, latéralisation |
| **Identités** | utilisateurs, groupes, ServiceAccounts, webhooks | RBAC trop large, jetons volés |
| **Chaîne logistique** | images, registres, CI, artefacts | Image piégée, tag mutable, dépendance compromise |
| **Données** | secrets, ConfigMaps, volumes, etcd | Secrets en clair, accès RBAC excessif, sauvegardes non chiffrées |

Trois commandes de départ :

```bash
kubectl get nodes -o wide
kubectl get pods,svc -A -o wide
kubectl get clusterrolebindings,rolebindings -A
kubectl api-resources | grep -Ei 'networkpolicy|podsecurity|gateway|admission'
```

Ces commandes ne sont pas une checklist à copier : elles répondent à trois questions concrètes. `get pods,svc -A -o wide` révèle les Services `NodePort`, `LoadBalancer` et `externalIPs`, les Pods `hostNetwork` et les images réellement déployées. `get clusterrolebindings,rolebindings -A` permet de repérer les identités qui ont reçu des droits de cluster au lieu d'un rôle limité à un namespace. `api-resources` indique quelles API de sécurité sont installées : une NetworkPolicy n'a aucun effet si le CNI ne l'implémente pas, et une `ClusterPolicy` Kyverno n'existe pas si le contrôleur n'est pas déployé. Une ressource acceptée par l'apiserver n'est donc pas une preuve que le contrôle est actif.

## 1.2 NetworkPolicy : restreindre l'accès au niveau cluster

Les NetworkPolicy opèrent en L3/L4 sur des Pods sélectionnés. Dès qu'une politique sélectionne un Pod pour une direction, tout le reste est refusé dans cette direction. Une politique sans règle `ingress` ou `egress` est donc un **deny** pour cette direction.

Pour comprendre ce comportement, il faut savoir **où** la politique est appliquée. La NetworkPolicy n'est qu'un objet d'API : ce n'est ni le kubelet ni kube-proxy qui filtrent les paquets. L'apiserver stocke l'objet, puis le contrôleur du CNI (Felix pour Calico, l'agent Cilium, Antrea, etc.) le traduit en règles dans le datapath du nœud : eBPF, iptables/nftables, ou les deux selon le mode. Au passage d'un paquet, la règle est évaluée à l'entrée ou à la sortie du Pod, selon que le trafic est en ingress ou en egress. C'est pour cela qu'un CNI qui ignore les NetworkPolicy peut afficher `kubectl get networkpolicy` avec succès alors qu'aucun paquet n'est filtré : l'objet existe, le contrôle n'existe pas. Vérifiez toujours le comportement par un test, et regardez les logs du DaemonSet CNI si le résultat contredit la politique.

Le modèle est **additif et par défaut ouvert tant qu'aucune politique ne sélectionne le Pod dans cette direction**. Dès qu'une politique possède `policyTypes: [Ingress]` et sélectionne `app=web`, tout ingress vers `web` est refusé sauf ce que les règles `ingress` autorisent, et ce pour tous les Pods sélectionnés par cette politique. Une autre politique qui sélectionne aussi `web` n'écrase pas la première : les règles de toutes les politiques applicables s'unionnent. Pour fermer complètement un namespace, il faut donc une politique `podSelector: {}` avec `Ingress` et `Egress` sans règles, puis des politiques séparées qui rouvrent uniquement les flux légitimes. L'ordre de création n'a aucune importance ; seule l'union des règles compte.

Le mot `from`/`to` accepte plusieurs formes : `podSelector`, `namespaceSelector`, `ipBlock` et, depuis les versions récentes, `namespaceSelector` et `podSelector` dans le même élément. Attention à la sémantique booléenne, source d'erreurs classiques : plusieurs éléments dans une liste `from:` sont reliés par **OU**, tandis que `namespaceSelector` et `podSelector` dans un **même** élément sont reliés par **ET**. Ainsi, autoriser le namespace `monitoring` à joindre le port 9090 et autoriser tous les Pods `app=web` à joindre le port 8080 nécessite deux blocs distincts ; mettre les deux sélecteurs dans le même bloc signifierait « un Pod qui est à la fois dans `monitoring` et étiqueté `app=web` ». De même, un `podSelector` vide `{}` dans un élément contenant un `namespaceSelector` sélectionne tous les Pods de ce namespace ; seul, il reste limité au namespace de la politique.

### Modèle de base

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny
  namespace: app
spec:
  podSelector: {}
  policyTypes: [Ingress, Egress]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-dns
  namespace: app
spec:
  podSelector: {}
  policyTypes: [Egress]
  egress:
  - to:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: kube-system
      podSelector:
        matchLabels:
          k8s-app: kube-dns
    ports:
    - { protocol: UDP, port: 53 }
    - { protocol: TCP, port: 53 }
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-app-web
  namespace: app
spec:
  podSelector:
    matchLabels:
      app: web
  policyTypes: [Ingress]
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: app
      podSelector:
        matchLabels:
          app: client
    ports:
    - { protocol: TCP, port: 8080 }
```

Points d'examen :

- `namespaceSelector: {}` sélectionne **tous** les namespaces ; combiné à un `podSelector`, il s'applique à tous les Pods de tous les namespaces. `podSelector: {}` seul reste dans le namespace de la politique.
- Les règles s'**additionnent** ; une seconde politique n'écrase pas la première.
- Les politiques ne ciblent pas des noms DNS ou des Services, mais des IP de Pods ou des `ipBlock`. Le trafic sortant vers Internet passe par NAT : l'`ipBlock` vu par le CNI peut être l'IP après traduction selon le cas.
- Autorisez UDP **et** TCP 53 pour le DNS (réponses tronquées, bascule TCP).
- `hostNetwork: true` contourne le réseau des Pods : une politique ne protège pas un Pod qui utilise directement la pile de l'hôte.
- Une politique peut ne pas être supportée par le CNI : vérifiez les logs et le comportement, pas seulement la création de l'objet.

Prenons le YAML ci-dessus pour suivre un paquet concret. Un Pod `client` du namespace `app` appelle `http://web:8080`. Le paquet sort du namespace réseau du client, arrive dans le datapath du CNI, traverse le bridge ou le tunnel vers le nœud du Pod `web`, puis entre dans le namespace réseau de `web`. La politique `allow-app-web` est évaluée à l'ingress de `web` : l'IP source appartient au namespace `app` (grâce au label automatique `kubernetes.io/metadata.name`) et le Pod source porte `app=client`, donc la destination et le port correspondent ; le paquet est accepté. Si le client appelle un autre port, même depuis le bon Pod, il est refusé. Si un Pod `app=client` du namespace `front` appelle `web`, le `namespaceSelector` ne correspond pas et le paquet est refusé, même si les étiquettes du Pod sont identiques. C'est cette double dimension — appartenance au namespace et labels du Pod — qui fait la différence entre une isolation par équipe et une isolation par application.

Attention aussi au retour du trafic. Une connexion TCP acceptée en ingress doit pouvoir renvoyer ses paquets vers le client sans qu'une politique egress trop stricte ne coupe la réponse. La plupart des CNI suivent l'état de la connexion et autorisent les paquets de retour d'une connexion établie ; néanmoins, si vous ajoutez un deny egress global, testez le trafic applicatif dans les deux sens, pas seulement le handshake. Les politiques ne remplacent pas un pare-feu L7 : elles ne lisent ni le nom d'hôte, ni le chemin HTTP, ni le contenu TLS. Pour autoriser `api.example.com` mais pas `evil.example.com` derrière la même IP, il faut un composant de niveau supérieur (Cilium FQDN policy, maillage de service, proxy sortant) et non une NetworkPolicy standard.

### Restreindre le plan de contrôle et les métadonnées

Par défaut, un Pod peut souvent joindre le réseau des nœuds, les ports du kubelet et le service de métadonnées cloud **169.254.169.254**. Bloquez les sorties non nécessaires et les plages sensibles :

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: block-metadata
  namespace: app
spec:
  podSelector: {}
  policyTypes: [Egress]
  egress:
  - to:
    - ipBlock:
        cidr: 0.0.0.0/0
        except:
        - 169.254.169.254/32
        - 10.0.0.0/8
        - 172.16.0.0/12
        - 192.168.0.0/16
```

En pratique, adaptez les plages à votre cluster : les CIDR des Pods et des Services doivent être autorisés quand ils sont nécessaires. Une politique qui bloque tout le trafic privé peut casser CoreDNS, l'apiserver ou les webhooks. Testez toujours le DNS et les appels à l'API après un deny.

> **À l'examen**
> On peut vous demander d'isoler un namespace, d'autoriser un seul Service ou de bloquer l'accès aux métadonnées. Vérifiez avec un Pod client dans un namespace autorisé et un autre dans un namespace interdit ; `kubectl exec` depuis votre poste ne reproduit pas l'IP source du Pod.

Bloquer `169.254.169.254` protège contre un Pod qui appellerait directement le service de métadonnées du fournisseur cloud pour récupérer les credentials du nœud. Cette défense est nécessaire mais pas suffisante : si le Pod tourne avec `hostNetwork: true`, il utilise directement la pile réseau de l'hôte et **contourne la NetworkPolicy** ; il peut aussi joindre le kubelet en `127.0.0.1:10250` ou le socket du runtime. De même, un Pod qui peut créer un autre Pod (par exemple via un ServiceAccount autorisé à créer des Pods) peut lancer ce second Pod avec `hostNetwork` ou dans un namespace non couvert par votre deny. La politique réseau est donc une couche de latéralisation, pas une barrière d'évasion : elle doit être complétée par RBAC, Pod Security et une politique d'admission sur `hostNetwork`/`hostPID`.

Sur les clusters cloud récents, le service de métadonnées peut exiger IMDSv2 (session token) et refuser IMDSv1 ; cela réduit le risque de SSRF simple côté application, mais n'empêche pas un Pod de demander un token s'il peut joindre l'endpoint. En parallèle du blocage réseau, imposez donc IMDSv2, réduisez les permissions de l'instance IAM et, si possible, utilisez un mécanisme d'identité de charge (IRSA, Workload Identity, SPIFFE) qui ne donne pas accès à l'API de métadonnées du nœud. Enfin, n'oubliez pas les autres plages sensibles : le réseau des nœuds, les Services `kubernetes.default.svc`, les ports du kubelet, les dashboards et les interfaces d'administration internes. La bonne pratique est de partir d'un deny egress, puis d'ajouter une règle par destination réellement nécessaire.

## 1.3 CIS Benchmark et kube-bench

Le **CIS Kubernetes Benchmark** est un référentiel de contrôles de configuration pour l'apiserver, etcd, kubelet, kube-scheduler, le contrôleur et les politiques. **kube-bench** automatise une partie des contrôles et produit un rapport `PASS`/`FAIL`/`WARN`.

```bash
# Exemple : kube-bench en Job ou en binaire sur le nœud
kubectl apply -f https://raw.githubusercontent.com/aquasecurity/kube-bench/main/job.yaml
kubectl logs job/kube-bench
# Sur un nœud
sudo kube-bench --config-dir /etc/kube-bench/cfg --config /etc/kube-bench/cfg/config.yaml
# Cibler les contrôles du plan de contrôle ou des nœuds selon la version de kube-bench
sudo kube-bench run --targets master
sudo kube-bench run --targets node
```

Selon la version, les options et les chemins de configuration changent. Lisez le rapport et **corrigez la configuration réelle** : drapeaux des manifestes statiques (`/etc/kubernetes/manifests/*.yaml`), fichiers de configuration kubelet (`/var/lib/kubelet/config.yaml`), unités systemd, permissions de fichiers, certificats.

### Contrôles fréquents et correctifs

| Contrôle | Vérification | Correctif typique |
|---|---|---|
| Accès anonyme à l'API | `--anonymous-auth=false` sur kube-apiserver | Ajouter le flag dans le manifeste statique ; l'API redémarre |
| Autorisation API | `--authorization-mode=Node,RBAC` | Pas de `AlwaysAllow` ; redémarrer l'apiserver |
| TLS API | `--tls-cert-file`, `--tls-private-key-file`, TLS ≥ 1.2 | Fournir les fichiers et la version minimale |
| Admissions | `--enable-admission-plugins` (NodeRestriction, etc.) | Activer les plugins requis, redémarrer |
| etcd | `--client-cert-auth=true`, fichiers cert/key/CA, peer TLS | Configurer dans le manifeste etcd |
| Kubelet | `authentication.x509.clientCAFile`, `authorization.mode=Webhook`, `readOnlyPort: 0`, `anonymous.enabled: false` | Modifier `config.yaml`, redémarrer kubelet |
| Certificats | Dates et permissions des fichiers dans `/etc/kubernetes/pki` | Renouveler, corriger les droits (600/700 selon le cas) |
| Permissions | Fichiers de configuration et kubeconfig non lisibles par tous | `chmod`, propriétaires dédiés |
| Audit | Politique d'audit et journal configurés | `--audit-policy-file`, `--audit-log-path`, etc. |

```bash
# Lire les manifestes statiques et les flags
sudo grep -R "anonymous-auth\|authorization-mode\|insecure-port\|audit" /etc/kubernetes/manifests/
sudo grep -n "readOnlyPort\|authentication\|authorization" /var/lib/kubelet/config.yaml
# Vérifier l'état de l'API sans authentification (doit échouer)
curl -k https://127.0.0.1:6443/healthz
curl -k https://127.0.0.1:6443/api
# Kubelet
curl -k https://<node>:10250/pods
curl -k http://<node>:10255/pods
```

Le dernier `http://<node>:10255` doit être refusé si le port read-only est désactivé ; s'il répond, corrigez `readOnlyPort: 0`. Attention : modifier un manifeste statique provoque le redémarrage du composant par le kubelet ; sur un cluster de lab, vérifiez que les autres composants restent disponibles.

> **Piège**
> `kube-bench` donne parfois `FAIL` pour un contrôle non applicable à votre distribution ou à votre version de Kubernetes. Lisez la justification du contrôle et adaptez le remédiation ; ne modifiez pas une configuration critique sans comprendre l'impact (notamment les flags de l'apiserver et d'etcd).

## 1.4 Ingress et TLS

Le curriculum cite Ingress avec TLS ; Gateway API est le successeur fonctionnel et reste exigé dans de nombreux clusters. Dans les deux cas, le certificat doit être valide, au bon nom, dans le bon namespace, et le trafic HTTP redirigé.

### Ingress TLS

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: web
  namespace: app
  annotations:
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
spec:
  ingressClassName: nginx
  tls:
  - hosts: [app.example.com]
    secretName: app-tls
  rules:
  - host: app.example.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: web
            port:
              number: 80
```

Le Secret TLS doit contenir `tls.crt` et `tls.key` dans le namespace de l'Ingress (ou être référencé selon le contrôleur), avec un SAN `app.example.com`. Utilisez cert-manager ou un certificat d'entreprise ; contrôlez l'expiration.

```bash
kubectl -n app get secret app-tls -o jsonpath='{.data.tls\.crt}' | base64 -d | openssl x509 -noout -subject -issuer -dates -ext subjectAltName
kubectl -n app describe ingress web
kubectl get pods -A | grep -Ei 'ingress|gateway|envoy|nginx'
curl -vk --resolve app.example.com:443:<ip> https://app.example.com/
# Vérifier la redirection HTTP -> HTTPS
curl -sI --resolve app.example.com:80:<ip> http://app.example.com/ | head
```

Avec Gateway API, référez-vous à `Gateway` (listener HTTPS + `certificateRefs`) et `HTTPRoute` ; le certificat est chargé par le contrôleur. Vérifiez les conditions `Programmed`, `Accepted`, `ResolvedRefs` et le SAN via `openssl s_client`.

### TLS : au-delà du cadenas

- **Versions et suites** : TLS 1.2 minimum, TLS 1.3 si le contrôleur le permet ; désactivez les protocoles obsolètes.
- **Redirection** : HTTP→HTTPS ; attention aux boucles si la route de redirection matche aussi le listener HTTPS.
- **En-têtes** : HSTS, `X-Content-Type-Options`, `X-Frame-Options` selon le besoin ; ne masquez pas les erreurs de certificat par un `curl -k` en production.
- **mTLS** : pour un accès client authentifié, le contrôleur doit vérifier le certificat client ; le Ingress standard ne le fait pas toujours, Gateway API/Envoy le permet.
- **Certificats automatiques** : cert-manager + `Certificate` + `Issuer`/`ClusterIssuer` ; surveillez l'expiration (`certmanager_certificate_expiration_timestamp_seconds`).

## 1.5 Vérifier les binaires et les images avant déploiement

Un binaire ou une image peut être remplacé (supply chain, miroir compromis). Vérifiez l'intégrité et la provenance :

```bash
# Somme de contrôle d'un binaire téléchargé
sha256sum kubectl
sha256sum -c kubectl.sha256
# Signature Sigstore/cosign d'une image ou d'un binaire
cosign verify --certificate-identity-regexp '.*' --certificate-oidc-issuer-regexp '.*' registry.example/app:1.2.3
cosign verify-blob --certificate kubectl.crt --signature kubectl.sig kubectl
# Provenance SLSA / attestation
cosign verify-attestation --type slsaprovenance registry.example/app:1.2.3
# Vérifier les images utilisées par les manifestes statiques
sudo crictl images
```

Pour les binaires Kubernetes, téléchargez depuis les URL officielles, vérifiez les sommes SHA et les signatures, et n'utilisez pas de miroir non vérifié. Pour les images, préférez un **digest** (`image@sha256:...`) à un tag mutable et signez les images en CI. En admission, une politique (Kyverno `verifyImages`, Gatekeeper, `imagePolicyWebhook`) peut refuser les images non signées ou non digestées. Le module 5 approfondit la chaîne logistique.

## 1.6 Pod Security Standards et secrets

Les **Pod Security Standards** définissent trois profils : `privileged` (aucune restriction), `baseline` (interdit les privilèges dangereux), `restricted` (durcissement fort, non-root, seccomp, capabilities minimales). Pod Security Admission (PSA) s'applique par namespace via des labels :

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: app
  labels:
    pod-security.kubernetes.io/enforce: restricted
    pod-security.kubernetes.io/enforce-version: latest
    pod-security.kubernetes.io/audit: restricted
    pod-security.kubernetes.io/warn: restricted
```

- `enforce` refuse ; `audit` journalise ; `warn` renvoie un avertissement.
- Utilisez `audit`/`warn` d'abord pour mesurer l'impact, puis `enforce`.
- Les Pods système (`kube-system`) ont souvent besoin d'exemptions ; ne cassez pas le plan de contrôle en imposant `restricted` partout sans vérifier.
- Un Pod `privileged` ou avec `hostPID`/`hostNetwork` doit être une exception documentée.

### Gérer les secrets

```bash
# Vérifier le chiffrement au repos dans etcd
sudo grep -n "encryption-provider-config\|encryption-config" /etc/kubernetes/manifests/kube-apiserver.yaml
# Voir la configuration de chiffrement (elle ne doit pas être lisible par tous)
sudo cat /etc/kubernetes/encryption-config.yaml 2>/dev/null
# Tester qu'un Secret n'est pas stocké en clair dans etcd (lab)
sudo ETCDCTL_API=3 etcdctl --cacert=/etc/kubernetes/pki/etcd/ca.crt \
  --cert=/etc/kubernetes/pki/etcd/server.crt --key=/etc/kubernetes/pki/etcd/server.key \
  get /registry/secrets/default/mon-secret | strings | head
```

Bonnes pratiques : chiffrement d'etcd au repos (provider `aescbc`/`aesgcm`/KMS selon version), RBAC minimal sur `get/list/watch` des Secrets, éviter les secrets dans les variables d'environnement et les logs, monter les secrets en volumes avec permissions restrictives, rotation régulière, Secrets immutables (`immutable: true`) quand la valeur ne change pas, externalisation (Vault, External Secrets Operator, CSI Secrets Store) et jamais de Secret dans Git en clair. Un Secret Kubernetes est encodé en base64, **pas chiffré** par défaut.

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: app-secret
  namespace: app
type: Opaque
immutable: true
stringData:
  token: "valeur-de-lab"
```

> **À l'examen**
> Si une tâche demande de corriger un Pod refusé par PSA, lisez le message d'erreur : il indique précisément le champ interdit (`allowPrivilegeEscalation`, `runAsNonRoot`, `seccompProfile`, `capabilities`). Corrigez le `securityContext` au niveau Pod/conteneur ou, si c'est légitime, ajustez le label du namespace. Ne désactivez pas `restricted` pour un Pod applicatif sans justification.

## 1.7 Isolation et chiffrement Pod-à-Pod

### Isolation multi-tenant

- **Namespaces + RBAC** : un tenant ne doit pas pouvoir lire les objets d'un autre ; attention aux ressources cluster-scoped (Nodes, StorageClasses, CRD) non isolées par namespace.
- **NetworkPolicy** : deny inter-tenants par défaut, autoriser explicitement les flux nécessaires.
- **Quotas et limites** : `ResourceQuota`, `LimitRange`, `PodDisruptionBudget` pour éviter la famine et la noisy neighbor.
- **Placement** : taints/tolerations, node affinity, namespaces dédiés pour isoler les charges sensibles.
- **Runtime** : `RuntimeClass` avec gVisor ou Kata Containers pour les charges non fiables ; attention aux performances (appels système, réseau) et à la compatibilité.
- **Secrets** : un Secret par namespace, pas de Secret partagé globalement ; chiffrement au repos et RBAC strict.

### Chiffrement Pod-à-Pod

Deux familles :

1. **Chiffrement de nœud** (Cilium WireGuard/IPsec, Calico WireGuard/IPsec, Antrea IPsec) : protège le trafic traversant le réseau entre nœuds. Il ne couvre pas le trafic intra-nœud et ne fournit pas d'identité applicative.
2. **mTLS de maillage** (Istio, Linkerd, Cilium avec mTLS) : chiffre et authentifie de bout en bout entre charges, avec identité SPIFFE. Il nécessite que les charges soient dans le maillage et que les ports soient correctement configurés.

```bash
# Cilium : vérifier le chiffrement
kubectl -n kube-system exec ds/cilium -- cilium status | grep -iE 'encryption|wireguard|ipsec'
kubectl -n kube-system get cm cilium-config -o yaml | grep -iE 'encrypt|wireguard|ipsec'
sudo wg show
# Calico : vérifier Felix
kubectl get felixconfiguration default -o yaml | grep -iE 'wireguard|ipsec'
# Vérifier le chiffrement effectif : capture sur le nœud
sudo tcpdump -ni eth0 -c 5 port 53
```

Une capture sur l'interface physique doit montrer du trafic chiffré (WireGuard/IPsec) et non les paquets applicatifs lisibles. Testez aussi la connectivité après activation : MTU réduite, noyau compatible, clés/certificats valides.

## 1.8 TP 1 — Socle sécurisé

**Objectif** : appliquer les contrôles de base et prouver leur effet.
**Durée** : 2 h. **Lab** : cluster kind avec Calico (NetworkPolicy), `kubectl`, `docker`, `curl`, `openssl`, accès Internet pour les images. Pour l'étape 7, un cluster Cilium avec WireGuard (optionnel).

### Préparation du cluster

Créez un cluster kind sans CNI par défaut, puis installez Calico (versions à adapter à votre environnement) :

```bash
kind create cluster --name cks --config - <<'EOF'
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
networking:
  disableDefaultCNI: true
  podSubnet: 192.168.0.0/16
nodes:
- role: control-plane
- role: worker
- role: worker
EOF
kubectl cluster-info
kubectl get nodes -o wide
```

Installez Calico, puis attendez que les nœuds soient `Ready` :

```bash
CALICO_VERSION=v3.30.0
kubectl apply -f "https://raw.githubusercontent.com/projectcalico/calico/${CALICO_VERSION}/manifests/calico.yaml"
kubectl -n kube-system rollout status ds/calico-node --timeout=240s
kubectl wait --for=condition=Ready nodes --all --timeout=240s
kubectl get nodes -o wide
kubectl get pods -n kube-system
```

Si les nœuds restent `NotReady`, vérifiez `kubectl -n kube-system logs ds/calico-node --tail=100` et le CIDR Pod (il doit correspondre à `podSubnet`). Vérifiez que les commandes kind fonctionnent : `docker ps --format '{{.Names}}' | grep cks`.

### Étape 1 — Namespaces, charges et flux initiaux

Créez les trois namespaces et les charges de test :

```bash
kubectl create ns front
kubectl create ns app
kubectl create ns sensitive
```

Déployez `web` dans `app`, avec 2 réplicas et un Service :

```bash
kubectl -n app create deployment web --image=nginx:1.27 --replicas=2
kubectl -n app expose deployment web --name=web --port=80 --target-port=80
kubectl -n app rollout status deployment/web --timeout=120s
kubectl -n app get pods,svc -o wide
```

Créez les clients `client` dans `front` et `secret-app` dans `sensitive` (ils dorment, utilisez `exec` pour lancer les tests) :

```bash
kubectl -n front run client --image=curlimages/curl:8.10.1 \
  --labels=app=client --command -- sleep 3600
kubectl -n sensitive run secret-app --image=curlimages/curl:8.10.1 \
  --labels=app=secret-app --command -- sleep 3600
kubectl -n front wait --for=condition=Ready pod/client --timeout=90s
kubectl -n sensitive wait --for=condition=Ready pod/secret-app --timeout=90s
```

Testez les flux avant toute politique :

```bash
WEB="http://web.app.svc.cluster.local/"
kubectl -n front exec client -- curl -sS --max-time 3 "$WEB" | head -5
kubectl -n sensitive exec secret-app -- curl -sS --max-time 3 "$WEB" | head -5
kubectl -n front exec client -- getent hosts web.app.svc.cluster.local
```

Les deux `curl` doivent renvoyer du HTML nginx et le DNS doit résoudre l'adresse. Si le DNS échoue avant les politiques, corrigez CoreDNS (`kubectl -n kube-system logs deploy/coredns --tail=80`) avant de continuer.

### Étape 2 — Default-deny, DNS et autorisation ciblée

Dans `app`, appliquez un deny par défaut entrant et sortant :

```bash
kubectl -n app apply -f - <<'EOF'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny
  namespace: app
spec:
  podSelector: {}
  policyTypes: ["Ingress", "Egress"]
EOF
```

Tant que le DNS n'est pas autorisé, testez l'effet :

```bash
kubectl -n front exec client -- curl -sS --max-time 3 -o /dev/null -w '%{http_code}\n' "$WEB" || true
kubectl -n app exec deploy/web -- getent hosts web 2>&1 || true
```

Attendez-vous à un timeout/échec de connexion et à un échec DNS dans `app`. Ajoutez maintenant l'autorisation DNS puis l'Ingress de `front` vers `web` :

```bash
kubectl apply -f - <<'EOF'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-dns
  namespace: app
spec:
  podSelector: {}
  policyTypes: ["Egress"]
  egress:
  - to:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: kube-system
      podSelector:
        matchLabels:
          k8s-app: kube-dns
    ports:
    - protocol: UDP
      port: 53
    - protocol: TCP
      port: 53
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-front-to-web
  namespace: app
spec:
  podSelector:
    matchLabels:
      app: web
  policyTypes: ["Ingress"]
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: front
    ports:
    - protocol: TCP
      port: 80
EOF
```

Vérifiez que les labels de namespace existent (Kubernetes les ajoute automatiquement) et testez les quatre cas :

```bash
kubectl get ns front app kube-system --show-labels
kubectl -n front exec client -- curl -sS --max-time 3 -o /dev/null -w 'front->web %{http_code}\n' "$WEB"
kubectl -n sensitive exec secret-app -- curl -sS --max-time 3 -o /dev/null -w 'sensitive->web %{http_code}\n' "$WEB" || echo "sensitive->web bloqué (attendu)"
kubectl -n app exec deploy/web -- getent hosts web.app.svc.cluster.local
kubectl -n front exec client -- getent hosts web.app.svc.cluster.local
```

`front` doit recevoir `200`, `sensitive` doit expirer, et le DNS doit fonctionner depuis `app` et `front`. Testez aussi un Pod de `app` non prévu par une règle : par exemple `kubectl -n app run probe --rm --restart=Never --image=curlimages/curl:8.10.1 --command -- curl -sS --max-time 3 http://web || echo "probe bloqué (attendu)"` : il échoue car l'Ingress n'autorise que le namespace `front`.

### Étape 3 — Bloquer les métadonnées cloud

Expliquez le risque avant de l'appliquer : un Pod qui atteint `169.254.169.254` peut obtenir l'identité de l'instance (surtout avec IMDSv1 ou un hop limit trop élevé) et donc des credentials cloud.

Créez dans `sensitive` une politique qui interdit les métadonnées tout en autorisant le reste (DNS compris), afin que le test soit lisible :

```bash
kubectl apply -f - <<'EOF'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-all-except-imds
  namespace: sensitive
spec:
  podSelector: {}
  policyTypes: ["Egress"]
  egress:
  - to:
    - ipBlock:
        cidr: 0.0.0.0/0
        except:
        - 169.254.169.254/32
EOF
```

Testez la destination métadonnées et le DNS :

```bash
kubectl -n sensitive exec secret-app -- curl -sS --max-time 2 http://169.254.169.254/latest/meta-data/ || echo "IMDS bloqué ou absent (attendu)"
kubectl -n sensitive exec secret-app -- getent hosts web.app.svc.cluster.local
```

> **Preuve en lab**
> Sur kind, aucun service IMDS n'écoute sur `169.254.169.254` : le timeout ne distingue donc pas « bloqué » de « rien ne répond ». Dans un cluster cloud, le test avant/après politique est probant. En lab, remplacez temporairement l'IP par celle d'un serveur HTTP de test accessible depuis le Pod, vérifiez le timeout après politique, puis remettez `169.254.169.254/32`. Documentez le protocole de test retenu.

### Étape 4 — kube-bench et correction d'un FAIL

Déployez le Job officiel kube-bench, lisez le rapport et choisissez un écart réel de votre cluster :

```bash
kubectl delete job kube-bench -n default --ignore-not-found
kubectl apply -f https://raw.githubusercontent.com/aquasecurity/kube-bench/main/job.yaml
kubectl -n default wait --for=condition=complete job/kube-bench --timeout=240s || true
kubectl -n default get pods -l job-name=kube-bench
POD=$(kubectl -n default get pods -l job-name=kube-bench -o jsonpath='{.items[0].metadata.name}')
kubectl -n default logs "$POD" | tee /tmp/kube-bench.txt | grep -E '^\[(FAIL|WARN)\]' | head -30
kubectl -n default logs "$POD" | grep -B2 -A4 '\[FAIL\]' | head -80
```

Exemple de correction sûr sur kind : désactiver le profiling de l'apiserver s'il est activé. Sauvegardez toujours le manifeste avant de le modifier :

```bash
NODE_CP=cks-control-plane
docker exec "$NODE_CP" cp /etc/kubernetes/manifests/kube-apiserver.yaml /root/kube-apiserver.yaml.bak
docker exec "$NODE_CP" grep -nE 'profiling|anonymous-auth|authorization-mode' /etc/kubernetes/manifests/kube-apiserver.yaml
docker exec "$NODE_CP" sh -c "sed -i '/--profiling=/d' /etc/kubernetes/manifests/kube-apiserver.yaml; \
  sed -i '/- kube-apiserver/a\    - --profiling=false' /etc/kubernetes/manifests/kube-apiserver.yaml"
docker exec "$NODE_CP" grep -nE 'profiling' /etc/kubernetes/manifests/kube-apiserver.yaml
```

Kubelet recrée le conteneur statique après modification du manifeste. Attendez le retour de l'API et vérifiez le flag :

```bash
kubectl wait --for=condition=Ready pod -n kube-system -l component=kube-apiserver --timeout=180s
docker exec "$NODE_CP" grep -nE 'profiling|anonymous-auth' /etc/kubernetes/manifests/kube-apiserver.yaml
kubectl get --raw='/readyz?verbose' | tail -5
```

En cas d'échec (API indisponible), restaurez immédiatement :

```bash
docker exec "$NODE_CP" cp /root/kube-apiserver.yaml.bak /etc/kubernetes/manifests/kube-apiserver.yaml
kubectl wait --for=condition=Ready pod -n kube-system -l component=kube-apiserver --timeout=180s
```

Relancez le Job pour vérifier l'écart corrigé :

```bash
kubectl delete job kube-bench -n default --ignore-not-found
kubectl apply -f https://raw.githubusercontent.com/aquasecurity/kube-bench/main/job.yaml
kubectl -n default wait --for=condition=complete job/kube-bench --timeout=240s || true
POD=$(kubectl -n default get pods -l job-name=kube-bench -o jsonpath='{.items[0].metadata.name}')
kubectl -n default logs "$POD" | grep -iE 'profiling|FAIL|SUMMARY' | head -30
```

Notez dans votre compte rendu le contrôle, la valeur avant/après, la commande de vérification et le risque. Ne « corrigez » pas un contrôle critique sans comprendre son impact (audit, certificats, etc.).

### Étape 5 — Ingress, TLS et redirection

Installez un contrôleur Ingress (ingress-nginx) dans le cluster de lab :

```bash
kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/main/deploy/static/provider/kind/deploy.yaml
kubectl -n ingress-nginx rollout status deployment/ingress-nginx-controller --timeout=240s
kubectl -n ingress-nginx get pods,svc
```

Générez un certificat auto-signé contenant le SAN attendu et créez le Secret TLS dans `app` :

```bash
openssl req -x509 -newkey rsa:2048 -nodes -days 2 \
  -keyout /tmp/app.key -out /tmp/app.crt \
  -subj "/CN=app.example.com" \
  -addext "subjectAltName=DNS:app.example.com"
kubectl -n app create secret tls web-tls --cert=/tmp/app.crt --key=/tmp/app.key
```

Créez l'Ingress avec TLS et redirection HTTP→HTTPS :

```bash
kubectl apply -f - <<'EOF'
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: web
  namespace: app
  annotations:
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
spec:
  ingressClassName: nginx
  tls:
  - hosts:
    - app.example.com
    secretName: web-tls
  rules:
  - host: app.example.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: web
            port:
              number: 80
EOF
kubectl -n app describe ingress web
```

Ouvrez un tunnel local vers le contrôleur Ingress, puis testez HTTPS (avec le certificat comme CA) et la redirection :

```bash
kubectl -n ingress-nginx port-forward svc/ingress-nginx-controller 8080:80 8443:443 >/tmp/ingress-pf.log 2>&1 &
PF_PID=$!
sleep 2
curl -sS --cacert /tmp/app.crt --resolve app.example.com:8443:127.0.0.1 \
  https://app.example.com:8443/ | head -5
curl -sS -I --resolve app.example.com:8080:127.0.0.1 \
  http://app.example.com:8080/ | head -10
openssl s_client -connect 127.0.0.1:8443 -servername app.example.com \
  -CAfile /tmp/app.crt </dev/null 2>/dev/null | \
  openssl x509 -noout -subject -ext subjectAltName -dates
kill "$PF_PID"
```

Attendu : `200` en HTTPS, `301`/`308` avec `Location: https://...` en HTTP, et un certificat avec `DNS:app.example.com`. Si `curl` échoue, lisez `kubectl -n ingress-nginx logs deploy/ingress-nginx-controller --tail=100` et vérifiez que le Secret est dans le même namespace que l'Ingress.

### Étape 6 — Pod Security Standards en `restricted`

Créez le namespace et appliquez les trois modes `enforce`, `audit` et `warn` :

```bash
kubectl create ns restricted-app
kubectl label ns restricted-app \
  pod-security.kubernetes.io/enforce=restricted \
  pod-security.kubernetes.io/audit=restricted \
  pod-security.kubernetes.io/warn=restricted
kubectl label ns restricted-app pod-security.kubernetes.io/enforce-version=latest --overwrite
kubectl get ns restricted-app --show-labels
```

Tentez un Pod privilégié ; il doit être refusé avec un message PSA :

```bash
kubectl -n restricted-app run bad --image=nginx:1.27 --privileged --port=80
```

Créez ensuite un Pod conforme (`runAsNonRoot`, seccomp, capabilities drop, racine read-only) :

```bash
kubectl apply -f - <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: good
  namespace: restricted-app
spec:
  securityContext:
    runAsNonRoot: true
    runAsUser: 10001
    runAsGroup: 10001
    fsGroup: 10001
    seccompProfile:
      type: RuntimeDefault
  containers:
  - name: app
    image: nginxinc/nginx-unprivileged:1.27-alpine
    ports:
    - containerPort: 8080
    securityContext:
      allowPrivilegeEscalation: false
      readOnlyRootFilesystem: true
      capabilities:
        drop: ["ALL"]
    resources:
      requests: { cpu: "50m", memory: "64Mi" }
      limits: { cpu: "250m", memory: "128Mi" }
    volumeMounts:
    - name: tmp
      mountPath: /tmp
    - name: cache
      mountPath: /var/cache/nginx
    - name: run
      mountPath: /var/run
  volumes:
  - name: tmp
    emptyDir: {}
  - name: cache
    emptyDir: {}
  - name: run
    emptyDir: {}
EOF
kubectl -n restricted-app wait --for=condition=Ready pod/good --timeout=120s
kubectl -n restricted-app get pod good -o jsonpath='{.spec.securityContext.seccompProfile.type}{"\n"}'
kubectl -n restricted-app exec good -- sh -c 'id; grep -E "Seccomp|Cap" /proc/self/status'
```

Si le Pod ne démarre pas, lisez `kubectl -n restricted-app describe pod good` (souvent un chemin non monté en read-only). Notez les champs qui ont fait échouer `bad` dans le message PSA.

### Étape 7 — Chiffrement de nœud (optionnel, Cilium WireGuard)

Si votre lab utilise Cilium avec WireGuard, vérifiez la configuration et le chiffrement actif :

```bash
kubectl -n kube-system get ds cilium
CILIUM_POD=$(kubectl -n kube-system get pods -l k8s-app=cilium -o jsonpath='{.items[0].metadata.name}')
kubectl -n kube-system exec "$CILIUM_POD" -- cilium status | grep -iE 'encryption|wireguard'
kubectl -n kube-system exec "$CILIUM_POD" -- cilium config view | grep -iE 'encryption|wireguard'
docker exec cks-worker wg show
kubectl -n kube-system exec "$CILIUM_POD" -- hubble observe --last 5 2>/dev/null || true
```

`wg show` doit afficher des pairs et des transferts de données. Pour comparer, créez un second cluster Cilium sans chiffrement (ou désactivez WireGuard dans un cluster jetable) et capturez le trafic entre deux nœuds avec `tcpdump` : avec WireGuard, le paquet externe est UDP/51820 et le contenu ne montre pas l'IP du Pod. Sans Cilium/WireGuard, rédigez dans votre rapport la commande attendue, la configuration Helm (`encryption.enabled=true`, `encryption.type=wireguard`, `kubeProxyReplacement=true`) et la preuve à fournir.

### Nettoyage

```bash
kubectl delete ns front app sensitive restricted-app --ignore-not-found
kubectl delete job kube-bench -n default --ignore-not-found
# Contrôleur Ingress (optionnel)
kubectl delete -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/main/deploy/static/provider/kind/deploy.yaml --ignore-not-found
# Cluster complet (supprime tout)
# kind delete cluster --name cks
```

### Critères de réussite

- [ ] Une politique default-deny et ses autorisations sont prouvées par des tests Pod-à-Pod.
- [ ] Vous savez lire et corriger un contrôle CIS sans casser l'apiserver.
- [ ] Le certificat TLS est valide, au bon SAN, et la redirection ne boucle pas.
- [ ] Un Pod privilégié est refusé en `restricted` et un Pod conforme est accepté.
- [ ] Vous distinguez chiffrement de nœud et mTLS, et savez vérifier chacun.

## 1.9 Quiz

1. Pourquoi une NetworkPolicy avec `policyTypes: [Ingress]` et sans section `ingress` bloque-t-elle tout le trafic entrant ?
2. Que se passe-t-il si le trafic sortant d'un Pod est autorisé vers `10.0.0.0/8` mais que le DNS pointe vers `10.96.0.10` et que la politique n'autorise pas le port 53 ?
3. Pourquoi le `readOnlyPort` du kubelet doit-il être désactivé ? Quelle commande permet de détecter qu'il est encore ouvert ?
4. Un Secret Kubernetes est-il chiffré par défaut ? Que faut-il configurer pour qu'il le soit au repos ?
5. Quelle différence entre `pod-security.kubernetes.io/enforce` et `audit` ?
6. Pourquoi `hostNetwork: true` réduit-il l'efficacité des NetworkPolicy ?
7. Comment vérifier qu'un trafic entre deux Pods est bien chiffré par WireGuard au niveau des nœuds ?

<details>
<summary>Réponses</summary>

1. La politique sélectionne les Pods pour l'Ingress ; l'absence de règle `ingress` signifie qu'aucun pair n'est autorisé, donc tout est refusé. Les autres politiques peuvent ajouter des autorisations.
2. Si le port 53 n'est pas autorisé, les requêtes DNS échouent : le Pod ne résout plus les noms, même si l'IP du Service est dans la plage autorisée. Le DNS utilise UDP/TCP 53 et les search paths génèrent des requêtes.
3. Le port read-only 10255 expose des informations sur les Pods et l'état du nœud sans authentification. On le détecte avec `curl -k http://<node>:10255/pods` ; une réponse impose `readOnlyPort: 0` et le redémarrage de kubelet.
4. Non : le Secret est encodé en base64 dans etcd. Il faut activer un `EncryptionConfiguration` côté apiserver, avec un provider local (`aescbc`, `aesgcm`) ou KMS.
5. `enforce` refuse la création des Pods non conformes ; `audit` les autorise mais journalise l'événement et le champ en cause. `warn` ajoute un avertissement côté client.
6. Le Pod utilise directement la pile réseau de l'hôte et son IP est celle du nœud ; les politiques qui ciblent les Pods et les interfaces CNI ne contrôlent pas ce trafic. Il faut restreindre les ports de l'hôte et éviter `hostNetwork` sauf nécessité.
7. Vérifier `wg show` (handshakes, pairs) et capturer sur l'interface physique : les paquets doivent être WireGuard/UDP et non applicatifs lisibles. Comparer avec une capture sans chiffrement et vérifier la MTU.
</details>

# Module 2 — Cluster Hardening

**Durée** : 5 h · **Objectif** : maîtriser RBAC, les ServiceAccounts, les accès à l'API et le cycle de mise à niveau.
**Prérequis** : module 1, notions d'authentification et d'autorisation, TLS.

## 2.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> **Ce qu'il faut déjà maîtriser** : module 1, API Kubernetes (`kubectl get/describe`, verbes HTTP, ressources et sous-ressources) et notions de TLS. Savoir lire un `Role`, un `RoleBinding` et un manifeste YAML avec `apiVersion`, `kind`, `metadata`, `spec`.
>
> | Terme | Définition précise | Piège / confusion fréquente |
> |---|---|---|
> | **Authentification (AuthN)** | Vérifier l'identité : certificat client, token de ServiceAccount, OIDC, jeton de bootstrap | Une identité valide n'a aucun droit tant qu'aucun RBAC ne l'autorise |
> | **Autorisation (AuthZ)** | Décider si l'identité peut faire un verbe sur une ressource dans un scope | `kubectl auth can-i --as` teste l'identité, mais pas l'admission ni le webhook |
> | **SubjectAccessReview / SelfSubjectAccessReview** | Requêtes API pour tester une autorisation effective | `--as` nécessite vous-même le droit d'emprunter l'identité |
> | **Role / ClusterRole** | Ensemble de règles (`apiGroups`, `resources`, `verbs`) limité à un namespace ou global | `ClusterRole` + `RoleBinding` limite le rôle à un namespace ; `ClusterRoleBinding` l'étend au cluster |
> | **RoleBinding / ClusterRoleBinding** | Association sujets (`User`, `Group`, `ServiceAccount`) → rôle | Un ServiceAccount doit être référencé avec son namespace ; un nom nu prête à confusion |
> | **Agrégation RBAC** | Un ClusterRole peut agréger d'autres rôles via `aggregationRule` | Les droits ajoutés par agrégation sont difficiles à voir sans inspecter les rôles sources |
> | **Escalade de privilèges RBAC** | Toute permission `create`/`update`/`patch` sur `rolebindings`, `roles`, `pods/exec`, `serviceaccounts/token`, etc. peut mener à plus de droits | `escalate`, `bind` et `impersonate` sont des verbes sensibles à traiter comme des droits d'administration |
> | **ServiceAccount** | Identité d'un Pod pour appeler l'API, associée à des tokens projetés | Ce n'est pas un utilisateur humain ; par défaut, un Pod peut souvent monter un token |
> | **Token projeté / TokenRequest** | Jeton à durée limitée, audience et chemin configurable, émis par l'API | Un token monté reste volable si le Pod ou le nœud est compromis |
> | **`automountServiceAccountToken`** | Permet de désactiver le montage automatique du token | Le désactiver sur un Pod qui utilise un client Kubernetes casse l'application |
> | **Kubelet / API d'accès nœud** | Le kubelet expose des ressources et l'exécution de Pods ; il s'authentifie et doit être autorisé | `anonymous-auth` et `authorization-mode` mal réglés ouvrent l'accès aux Pods et aux logs |
> | **Dépréciation / CVE** | Une version ancienne accumule des failles ; les API dépréciées cassent aux mises à niveau | Planifier version N→N+1, tester les dépréciations et vérifier les images |
>
> **Analogie de départ** : l'apiserver est un guichet. L'AuthN vérifie votre pièce d'identité, l'AuthZ consulte la liste des guichets que vous pouvez utiliser, l'admission est le contrôle qualité qui refuse un dossier mal rempli même si vous avez le bon badge. Le ServiceAccount est le badge du robot, pas celui de l'employé.
>
> **Lecture pas à pas d'un RBAC** : 1) qui est le sujet (utilisateur, groupe, ServiceAccount + namespace) ? 2) le binding est-il dans le namespace ou global ? 3) quels verbes, ressources et sous-ressources ? 4) quelles ressources sensibles (secrets, exec, token, escalate) ? 5) tester avec `kubectl auth can-i` depuis l'identité réelle, puis auditer les logs API.

Toute requête vers l'API Kubernetes traverse trois questions distinctes : **authentification** (qui parle ?), **autorisation** (cette identité a-t-elle le droit ?) et **admission** (la requête est-elle valide et conforme aux politiques ?). Un `401` signifie que l'identité n'a pas été acceptée ; un `403` qu'elle est valide mais n'a pas le droit ; un refus d'admission intervient après, alors que l'identité était autorisée. Comprendre cette séparation évite de corriger un problème au mauvais endroit.

**RBAC** est exclusivement additif : il n'existe pas de règle `deny`, seulement l'union des droits accordés par les bindings. Un `RoleBinding` limite les règles à un namespace, même s'il référence un `ClusterRole` ; un `ClusterRoleBinding` accorde les droits dans tout le cluster. Les **ServiceAccounts** sont des identités namespacées, avec des noms comme `system:serviceaccount:<ns>:<nom>` ; les jetons montés dans les Pods doivent être désactivés ou limités quand ils ne servent pas. Les chemins d'escalade sont souvent indirects : `create pods` peut permettre de monter un secret ou un volume, `pods/exec`, `serviceaccounts/token`, `impersonate`, `escalate` et `bind` sont des droits sensibles. `resourceNames` ne restreint pas `list`, `watch` ou `create`.

Enfin, la mise à niveau fait partie du durcissement : versions, CVE, composants retirés, certificats et journaux d'audit. Un cluster sûr n'est pas seulement bien configuré le jour de l'installation, il est maintenu, observé et capable de prouver qui a fait quoi. Le module montre comment auditer les droits effectifs plutôt que les intentions.

## 2.1 Le modèle d'accès à l'API

Toute requête vers le kube-apiserver suit trois étapes :

1. **Authentification** : qui est l'appelant ? Certificat client X.509, jeton de ServiceAccount, OIDC, jeton static, webhook.
2. **Autorisation** : a-t-il le droit ? Les modes courants sont `Node`, `RBAC` et `Webhook` ; `AlwaysAllow` ne doit pas être utilisé.
3. **Admission** : la requête est-elle valide et conforme aux politiques ? Mutating puis validating admission controllers (y compris les webhooks et les ValidatingAdmissionPolicies).

Il faut distinguer ces trois étapes, car chacune répond à une question différente et échoue avec un code différent. L'**authentification** répond à « qui parle ? » : un échec renvoie `401 Unauthorized` et signifie que le certificat, le jeton ou la signature OIDC n'a pas été accepté. L'**autorisation** répond à « cette identité a-t-elle le droit de faire cette action sur cette ressource ? » : un échec renvoie `403 Forbidden`, même si l'identité est valide. L'**admission** intervient ensuite, quand l'utilisateur est déjà authentifié et autorisé : elle peut rejeter une requête pourtant permise par RBAC parce que le Pod ne respecte pas Pod Security, parce qu'une politique Kyverno refuse l'image, ou parce qu'un webhook refuse la création. Cette séparation explique pourquoi un `Forbidden` ne se corrige pas en touchant au certificat, et pourquoi un Pod refusé par PSA échoue avec un message de validation alors que le compte a bien le droit `create pods`.

Concrètement, une requête HTTPS arrive sur le port 6443 avec un en-tête `Authorization` (jalon de ServiceAccount, jeton OIDC) ou un certificat client. L'apiserver construit un `user.Info` (`username`, `uid`, `groups`, éventuellement `extra`) puis appelle la chaîne d'autorisation configurée par `--authorization-mode` : chaque module peut approuver, refuser ou s'abstenir ; un seul refus suffit. Avec `Node,RBAC`, le module `Node` traite les identités des kubelets (préfixe `system:node:`) et `RBAC` traite les autres. Les admission controllers s'exécutent après l'autorisation : les mutating peuvent modifier l'objet (injection de sidecar, valeurs par défaut), puis les validating le contrôlent. Un webhook d'admission mal configuré peut donc bloquer toutes les créations de Pods, même pour `cluster-admin` : c'est un point de défaillance à surveiller au même titre que l'apiserver.

L'identité d'un utilisateur humain est un ensemble `username`, `uid`, `groups`. Un utilisateur n'est **pas** un objet Kubernetes : il vit dans les certificats ou l'IdP, et ses groupes sont portés par le certificat (`O=...`) ou les claims OIDC. RBAC ne connaît que ces chaînes et les sujets des bindings ; il n'y a pas de table d'utilisateurs dans etcd à mettre à jour quand quelqu'un quitte l'organisation. Un ServiceAccount est en revanche un objet dans un namespace, et son jeton est monté dans le Pod (sauf si désactivé). Le nom d'utilisateur d'un ServiceAccount est toujours `system:serviceaccount:<namespace>:<nom>` et ses groupes incluent `system:serviceaccounts` et `system:serviceaccounts:<namespace>` : les bindings peuvent donc cibler un SA précis ou tous les SA d'un namespace, ce qui est rarement souhaitable.

La commande `kubectl auth can-i` est un outil d'auto-évaluation : elle interroge l'API `SelfSubjectAccessReview` (ou `SubjectAccessReview` avec `--as`), donc elle teste l'autorisation RBAC, pas l'authentification réelle d'un tiers, pas l'admission, et pas ce que le kubelet ou un webhook fera de la requête. Avec `--as`, vous devez vous-même avoir le droit `impersonate` sur l'utilisateur ou le groupe simulé ; un administrateur l'a souvent via `cluster-admin`, un compte limité non. Enfin, `kubectl auth can-i --list` montre les règles effectives pour la ressource et le namespace courants, ce qui est plus fiable qu'une lecture rapide des bindings, mais ne détecte pas les accès indirects : créer un Pod qui monte un Secret, créer un RoleBinding vers un rôle plus puissant, ou utiliser `pods/exec` pour entrer dans un Pod qui détient un jeton.

```bash
kubectl config view --minify
kubectl auth whoami
kubectl auth can-i --list
kubectl auth can-i --list --as=system:serviceaccount:app:default -n app
kubectl get clusterroles,roles -A | head
```

## 2.2 RBAC : principes et pièges

RBAC associe des **règles** (`apiGroups`, `resources`, `verbs`, `resourceNames`) à des **rôles** (`Role` limité au namespace, `ClusterRole` global/pour ressources cluster) via des **bindings** (`RoleBinding`, `ClusterRoleBinding`).

RBAC est un système **exclusivement additif** : il n'existe pas de règle `deny` qui retirerait un droit accordé par un autre binding. Si un utilisateur obtient `get secrets` par un ClusterRoleBinding et que vous voulez le lui retirer, il faut trouver et modifier ou supprimer le binding qui l'accorde (ou changer le rôle référencé, ce qui affecte tous ses utilisateurs). Les bindings ne s'additionnent pas en « dernier écrit gagne » : l'union de toutes les règles applicables forme l'ensemble des droits. C'est une source fréquente d'erreur lors d'un audit : on supprime un RoleBinding et on croit avoir révoqué l'accès, alors qu'un ClusterRoleBinding ou une agrégation continue de l'accorder. Cherchez donc toujours les droits par sujet et par ressource, puis remontez tous les bindings qui y contribuent.

La portée d'un binding est déterminée par son **type**, pas par le type du rôle référencé. Un `RoleBinding` placé dans le namespace `app` peut référencer un `ClusterRole` : les règles du ClusterRole sont alors projetées dans `app` uniquement. C'est le mécanisme recommandé pour réutiliser un rôle commun (par exemple `view` ou un rôle applicatif) dans plusieurs namespaces sans dupliquer les règles. À l'inverse, un `ClusterRoleBinding` référence toujours un ClusterRole et accorde les droits dans tout le cluster, y compris sur les ressources namespacées de tous les namespaces. Le sujet `ServiceAccount` d'un RoleBinding doit spécifier son namespace, car un même nom de SA existe dans chaque namespace ; un binding qui omet ce namespace vise le namespace du binding, ce qui peut créer une identité inattendue. Pour les ressources cluster-scoped (`nodes`, `persistentvolumes`, `customresourcedefinitions`, `clusterroles`), seuls les ClusterRoleBindings peuvent accorder des droits : un RoleBinding dans un namespace ne les rend pas accessibles.

La colonne `resourceNames` mérite une attention particulière : elle restreint une règle à des objets nommés, mais elle ne s'applique pas de la même façon à tous les verbes. Elle fonctionne pour `get`, `update`, `patch`, `delete` sur des ressources nommées, mais **ne peut pas restreindre** `list`, `watch` ou `create`, car ces opérations ne portent pas sur un nom précis (pour `list`, le nom est vide ; pour `create`, l'objet n'existe pas encore). Une règle `verbs: ["get","list"]`, `resourceNames: ["mon-secret"]` autorise donc `list` sur tous les Secrets du namespace si le verbe n'est pas retiré. De même, `create pods` n'est pas limité par `resourceNames` : le droit de créer un Pod permet de choisir n'importe quelle image, n'importe quel volume et n'importe quel ServiceAccount du namespace. C'est pour cette raison que `create pods` est souvent équivalent à un accès beaucoup plus large qu'il n'y paraît : un Pod peut monter un Secret, un volume `hostPath` (si le profil de sécurité le permet), ou utiliser un ServiceAccount plus privilégié. Le chemin d'escalade passe aussi par les sous-ressources : `create pods/exec` permet d'exécuter des commandes dans les Pods, `create pods/portforward` d'accéder à leurs ports, `create serviceaccounts/token` de fabriquer un jeton pour un autre SA, `impersonate` d'agir comme un autre utilisateur, `escalate` de modifier un rôle au-delà de ses propres droits, et `bind` de créer un binding vers un rôle qu'on ne possède pas. Un audit RBAC doit donc rechercher ces droits autant que `secrets` et `*`.

### Moindre privilège

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: pod-reader
  namespace: app
rules:
- apiGroups: [""]
  resources: ["pods", "pods/log"]
  verbs: ["get", "list", "watch"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: app-pod-reader
  namespace: app
subjects:
- kind: ServiceAccount
  name: app
  namespace: app
roleRef:
  kind: Role
  name: pod-reader
  apiGroup: rbac.authorization.k8s.io
```

Points d'examen :

- Les noms de ressources sont **plural** (`pods`, `secrets`, `networkpolicies`) et les sous-ressources s'écrivent `pods/log`, `pods/exec`, `deployments/scale`.
- `*` dans `verbs`, `resources` ou `apiGroups` élargit beaucoup trop ; évitez-le.
- `get secrets` permet de lire **tous** les secrets du namespace ; `list secrets` aussi, et permet de découvrir les noms. Un accès à `secrets` doit être très restreint.
- `create pods` peut permettre de monter n'importe quel volume ou ServiceAccount, voire d'obtenir des privilèges : ce n'est pas un droit anodin. De même `create pods/exec`, `create pods/portforward`, `create serviceaccounts/token`, `impersonate`, `escalate`, `bind`.
- `RoleBinding` peut référencer un `ClusterRole` : les règles sont alors limitées au namespace du binding. `ClusterRoleBinding` est global.
- Les sujets peuvent être `User`, `Group` ou `ServiceAccount`. Un compte système `system:serviceaccount:<ns>:<name>` apparaît comme utilisateur pour l'audit.
- Les rôles agrégés (`aggregationRule`) combinent des rules ; vérifiez les contrôleurs qui modifient les rôles.
- Les groupes `system:authenticated`, `system:unauthenticated`, `system:serviceaccounts`, `system:masters` sont sensibles. Ne donnez jamais `system:masters` à une charge ou à un utilisateur applicatif.
- `kubectl auth can-i` sans `--as` teste l'identité courante ; avec `--as` et `--as-group`, il simule un utilisateur. Pour un ServiceAccount, utilisez `--as=system:serviceaccount:<ns>:<sa>`.

### Tester et auditer RBAC

```bash
# Tester des droits précis
kubectl auth can-i get secrets -n app --as=system:serviceaccount:app:app
kubectl auth can-i create pods/exec -n app --as=system:serviceaccount:app:app
# Lister les sujets d'un binding
kubectl get clusterrolebinding cluster-admin -o yaml
# Chercher des rights dangereux dans les ClusterRoleBindings
kubectl get clusterrolebindings -o json | jq -r '.items[] | select(.roleRef.name=="cluster-admin") | .subjects[]? | [.kind,.namespace,.name] | @tsv'
# Voir les règles d'un rôle
kubectl get clusterrole system:node-proxier -o yaml
kubectl explain role.rules
```

Pour un audit rapide, recherchez : `cluster-admin` lié à des utilisateurs ou à des ServiceAccounts applicatifs, `verbs: ["*"]` ou `resources: ["*"]`, accès `secrets`, `pods/exec`, `serviceaccounts/token`, `escalate`, `bind`, `impersonate`, `nodes/proxy`, `nodes` en écriture, `namespaces` en suppression. Réduisez ces droits ou justifiez-les.

> **À l'examen**
> Une tâche type : « le ServiceAccount X peut lire les secrets du namespace Y ; retirez-lui ce droit tout en lui laissant lire les Pods ». Modifiez le Role/RoleBinding, ne supprimez pas le ServiceAccount. Vérifiez avec `kubectl auth can-i --as=system:serviceaccount:...` et lisez les erreurs.

## 2.3 ServiceAccounts

Un ServiceAccount (SA) donne une identité aux Pods. Par défaut, le SA `default` existe dans chaque namespace et le jeton est monté automatiquement dans les Pods qui ne spécifient pas `serviceAccountName`.

Il faut comprendre la différence entre l'objet ServiceAccount et le **jeton** qui prouve cette identité. L'objet est un enregistrement dans un namespace ; le jeton est un JWT signé par l'apiserver, dont les claims indiquent le namespace, le nom du SA, l'audience et la date d'expiration. Dans les versions modernes, kubelet projette un jeton à durée limitée via le volume `serviceAccountToken` (API `TokenRequest`) et le renouvelle périodiquement ; l'ancien jeton stocké dans un Secret `type: kubernetes.io/service-account-token` n'est plus monté par défaut et ne doit pas être recréé pour contourner le mécanisme. Le jeton projeté est lié à une audience (`audience`) et à une durée (`expirationSeconds`), ce qui limite sa fenêtre d'utilisation s'il est volé, mais il reste un bearer token : quiconque lit `/var/run/secrets/kubernetes.io/serviceaccount/token` dans le Pod peut appeler l'API avec l'identité du SA jusqu'à expiration. Un attaquant qui obtient `exec` dans le Pod, qui lit un volume partagé ou qui exploite une application qui logue ses variables d'environnement peut donc récupérer ce jeton. C'est pourquoi le RBAC du SA doit être minimal et pourquoi `automountServiceAccountToken: false` est la bonne valeur par défaut pour une application qui n'a pas besoin de l'API.

La règle de précédence de l'automount est simple mais souvent mal retenue : le champ `automountServiceAccountToken` peut être défini sur le ServiceAccount et sur le Pod. Si le Pod le définit explicitement, sa valeur l'emporte dans les deux sens ; sinon, la valeur du ServiceAccount s'applique ; si aucun des deux n'est défini, le comportement par défaut du contrôleur d'admission monte le jeton. Attention aux contrôleurs qui créent des Pods (Deployment, Job, CronJob, ReplicaSet) : le champ doit être présent dans le `podTemplate`, pas seulement sur le Deployment, et un webhook mutating peut le réintroduire après coup. Vérifiez toujours le Pod effectivement créé (`kubectl get pod -o jsonpath=...`) et non le template. Dans les namespaces où des workloads non fiables tournent, un profil d'admission qui exige `automountServiceAccountToken: false` ou un SA dédié est plus fiable qu'une convention documentée. Enfin, ne partagez jamais un SA entre applications de privilèges différents : le jeton d'une application compromise donnerait immédiatement les droits de l'autre, et la rotation d'un jeton pour l'une casserait l'autre.

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: app
  namespace: app
automountServiceAccountToken: false
---
apiVersion: v1
kind: Pod
metadata:
  name: web
  namespace: app
spec:
  serviceAccountName: app
  automountServiceAccountToken: false
  containers:
  - name: web
    image: registry.example/web:1.0.0
```

Bonnes pratiques :

- Créez un ServiceAccount dédié par charge et désactivez l'automount si l'application n'a pas besoin de l'API.
- Ne donnez aucun rôle au SA `default` ; utilisez-le uniquement comme identité sans droits si nécessaire.
- Utilisez des jetons projetés à audience et durée de vie courtes (`serviceAccountToken` volume, `audience`, `expirationSeconds`) ou l'authentification OIDC de charge pour les services externes.
- Ne partagez pas le même SA entre plusieurs applications de privilèges différents ; ne stockez pas de jeton de SA dans un Secret durable ou dans Git.
- `imagePullSecrets` est un Secret d'un autre type ; ne le confondez pas avec le jeton du SA.
- Auditez les SA avec `kubectl get serviceaccounts -A` et les rôles qui les lient.

```bash
kubectl -n app get sa
kubectl -n app get pod web -o jsonpath='{.spec.serviceAccountName} {.spec.automountServiceAccountToken}{"\n"}'
kubectl -n app exec web -- ls -l /var/run/secrets/kubernetes.io/serviceaccount 2>/dev/null
kubectl -n app get rolebindings,clusterrolebindings -o json | jq -r '.items[] | select(.subjects[]? | .kind=="ServiceAccount") | .metadata.name'
```

> **Piège**
> `automountServiceAccountToken: true` au niveau du Pod écrase `false` au niveau du SA. `automountServiceAccountToken: false` au niveau du Pod l'emporte sur le SA. Vérifiez les deux. Le jeton monté peut être utilisé pour appeler l'API si le RBAC ou le réseau le permet.

## 2.4 Restreindre l'accès à l'API

### Flags de l'apiserver

Dans `/etc/kubernetes/manifests/kube-apiserver.yaml` (kubeadm) ou le manifeste de votre distribution :

```text
--authorization-mode=Node,RBAC
--anonymous-auth=false
--tls-cert-file=...
--tls-private-key-file=...
--tls-min-version=VersionTLS12
--client-ca-file=...
--service-account-issuer=...
--service-account-signing-key-file=...
--service-account-key-file=...
--audit-policy-file=...
--audit-log-path=...
--enable-admission-plugins=NodeRestriction,...
```

Selon la version, certains flags changent. Vérifiez la commande réelle et les logs du composant. `--insecure-port` n'a plus lieu d'être dans les versions récentes : assurez-vous qu'aucun port HTTP en clair n'écoute.

Ces flags ne sont pas une liste à recopier : chacun ferme une porte précise. `--anonymous-auth=false` empêche la création d'une identité `system:anonymous` pour les requêtes sans credentials ; sans ce flag, une requête anonyme peut atteindre l'apiserver et, si un binding lui accorde des droits (par exemple `system:public-info-viewer` ou une erreur de configuration), lire des informations ou déclencher une action non journalisée comme authentifiée. `--authorization-mode=Node,RBAC` active le module `Node`, qui limite chaque kubelet à ses propres Pods (et à certains objets nécessaires), puis RBAC pour tout le reste ; `Node` n'est pas un substitut à RBAC, et `Webhook` s'ajoute quand un service d'autorisation externe est utilisé. `--tls-min-version=VersionTLS12` interdit TLS 1.0/1.1, mais vérifiez aussi les suites et les certificats des clients : un client ancien peut échouer après le changement. `--client-ca-file` définit l'autorité qui valide les certificats clients ; il doit contenir la CA de vos utilisateurs et non une liste de certificats feuilles. Enfin, `--service-account-issuer` et les clés associées conditionnent la validation des jetons de ServiceAccount par les composants ; changer l'issuer casse les jetons existants et les projections OIDC.

Le kubelet a sa propre chaîne d'authentification et d'autorisation, indépendante de celle de l'apiserver. Son serveur HTTPS sur 10250 accepte les certificats clients signés par `authentication.x509.clientCAFile`, les jetons de ServiceAccount (validés via `authentication.webhook` ou `tokenFile` selon configuration), et éventuellement l'anonyme si `anonymous.enabled` est vrai. Côté autorisation, `mode: Webhook` délègue à l'apiserver les décisions `SubjectAccessReview` pour les identités qui appellent le kubelet ; `AlwaysAllow` transforme le kubelet en API ouverte à toute identité authentifiée, ce qui est inacceptable. Le port `readOnlyPort: 0` supprime l'ancien port HTTP 10255 qui exposait les Pods, les logs et les métriques sans authentification ; s'il reste non nul, un Pod qui atteint l'IP du nœud peut lire les métadonnées des autres Pods et parfois les journaux. Comme le kubelet écoute sur l'interface du nœud, protégez aussi le port 10250 par un pare-feu ou un groupe de sécurité : une NetworkPolicy ne filtre pas les ports de l'hôte et ne protège pas un Pod en `hostNetwork`.

Enfin, les kubeconfigs sont des portes d'entrée souvent négligées. Un fichier `admin.conf` contient un certificat client avec le groupe `system:masters`, qui contourne RBAC ; le copier sur un poste de développeur, dans une image ou dans un dépôt Git revient à donner les clés du cluster. Utilisez des identités nominatives via OIDC ou des certificats par personne, des contextes séparés pour chaque cluster, et `--kubeconfig` explicite dans les scripts pour éviter de dépendre du contexte courant. Les webhooks d'authentification et d'admission doivent être supervisés : un webhook en panne avec `failurePolicy: Fail` peut empêcher toutes les connexions ou toutes les créations de Pods, tandis qu'un `failurePolicy: Ignore` peut laisser passer une requête non vérifiée si le webhook tombe. Ce compromis disponibilité/sécurité doit être explicite et testé, pas subi.

```bash
sudo grep -n -- '--' /etc/kubernetes/manifests/kube-apiserver.yaml | head -40
sudo ss -lntp | grep -E '6443|8080|10250|2379|2380'
curl -sk https://127.0.0.1:6443/api
curl -sk https://127.0.0.1:6443/api -H "Authorization: Bearer <token>"
```

### Kubelet et contrôle de réseau

Le kubelet expose l'API sur 10250 (HTTPS) et éventuellement 10255 (HTTP read-only obsolète). Assurez :

- `authentication.x509.clientCAFile` configuré et `anonymous.enabled: false` ;
- `authorization.mode: Webhook` (et non `AlwaysAllow`) ;
- `readOnlyPort: 0` ;
- accès réseau limité au plan de contrôle et aux nœuds : filtrage pare-feu, NetworkPolicy ne s'applique pas aux ports de l'hôte.

```yaml
# /var/lib/kubelet/config.yaml (extrait)
authentication:
  anonymous:
    enabled: false
  x509:
    clientCAFile: /etc/kubernetes/pki/ca.crt
authorization:
  mode: Webhook
readOnlyPort: 0
```

Vérifiez aussi que l'apiserver n'est pas exposé à Internet : load balancer ou IP publique uniquement avec pare-feu, listes d'autorisation et authentification forte. Un accès direct au port 6443 depuis l'extérieur est un risque majeur.

### Kubeconfigs et identités humaines

- Ne partagez pas `admin.conf` ; utilisez des utilisateurs nominatifs via OIDC ou des certificats par personne.
- Les groupes dans les certificats (`O=...`) déterminent les droits : ne mettez pas un utilisateur dans `system:masters` par facilité.
- Utilisez `--kubeconfig` explicite ou des contextes séparés ; vérifiez `kubectl config current-context`.
- Les webhooks d'authentification et d'admission doivent être hautement disponibles ; un webhook en panne peut bloquer l'API ou les créations de Pods (selon `failurePolicy`). Sécurisez-les avec TLS et des timeouts adaptés.

## 2.5 Mises à niveau et vulnérabilités

Le CKS attend que vous sachiez planifier et exécuter une mise à niveau sans casser le cluster.

Une mise à niveau Kubernetes est une opération distribuée, pas un simple `apt upgrade`. Chaque nœud exécute plusieurs binaires (kube-apiserver, kube-controller-manager, kube-scheduler, etcd, kubelet, kube-proxy, runtime) et le cluster doit rester cohérent pendant que les versions diffèrent temporairement. La règle de **skew** encadre cette fenêtre : kubelet ne doit jamais être plus récent que kube-apiserver, et l'écart maximal entre composants est documenté par version (par exemple apiserver en `1.37` peut parler à des kubelets en `1.36`/`1.35` selon la politique du moment). En pratique, on monte d'abord le plan de contrôle (apiserver, contrôleurs, scheduler, etcd selon la procédure), puis les nœuds de travail un par un, puis les workloads et les composants additionnels (CNI, CoreDNS, ingress, opérateurs) qui ont leurs propres matrices de compatibilité. Sauter un minor (passer de `1.35` à `1.37`) n'est pas supporté par kubeadm et peut laisser des objets ou des API dans un état intermédiaire non testé.

Avant toute montée, sauvegardez etcd avec `etcdctl snapshot save` sur un support hors du nœud, notez les versions et les flags actuels, lisez les notes de version et les dépréciations (`kubectl api-resources`, `pluto`/`kubent`), et vérifiez que les manifestes statiques ne contiennent pas de flag supprimé. Le drain d'un nœud de travail évince les Pods (sauf DaemonSets) ; il faut donc un `PodDisruptionBudget` ou une réplication suffisante pour que les charges survivent, et `--delete-emptydir-data` doit être utilisé en connaissance de cause car il supprime les données éphémères. Après la montée, contrôlez non seulement `kubectl get nodes`, mais aussi les Pods système, les certificats, les webhooks, le CNI, le DNS, les journaux d'audit et les charges critiques. Un plan de retour arrière n'est jamais une simple remise à la version précédente : etcd et les API peuvent avoir été migrés, et redescendre un minor n'est généralement pas supporté. La vraie protection est de tester la montée sur un cluster de préproduction représentatif et de conserver la sauvegarde etcd.

### Règles de version

- kubelet ne doit pas être plus récent que kube-apiserver ; les composants suivent une fenêtre de version (skew) documentée.
- Mettez à jour **un minor à la fois** : apiserver/contrôleurs d'abord, puis kubelet et kube-proxy sur les nœuds, puis les charges.
- Lisez les notes de version et les changements d'API dépréciées avant la montée ; sauvegardez etcd.
- Après mise à jour, vérifiez les composants, les Pods système, les certificats et les charges critiques.

```bash
# Versions
kubectl version --output=yaml
kubeadm version
kubelet --version
kubectl get nodes -o wide
# Plan de montée kubeadm (à vérifier avant d'exécuter)
sudo kubeadm upgrade plan
sudo kubeadm upgrade apply v1.37.x
# Sur chaque nœud de travail : drain, upgrade kubelet/kube-proxy, uncordon
kubectl drain node1 --ignore-daemonsets --delete-emptydir-data
sudo apt-get update && sudo apt-get install -y kubelet=1.37.x-1.1 kubeadm=1.37.x-1.1 kubectl=1.37.x-1.1
sudo kubeadm upgrade node
sudo systemctl daemon-reload && sudo systemctl restart kubelet
kubectl uncordon node1
```

Les commandes de paquets varient selon la distribution ; ne recopiez pas une version sans vérifier la disponibilité. Sauvegardez etcd avant toute montée (`etcdctl snapshot save`), testez la restauration sur un lab.

### Vulnérabilités et réponse

- Surveillez les avis de sécurité Kubernetes/CNCF et les CVE des composants (CNI, ingress, runtime, images).
- Utilisez des versions supportées, appliquez les correctifs, retirez les fonctionnalités dépréciées.
- Scannez les images et les configurations (`trivy`, `kube-bench`, `kubectl auth can-i`), priorisez les vulnérabilités exploitables et les privilèges.
- Désactivez les fonctionnalités dangereuses inutiles : API dépréciées, `hostPath`, `hostNetwork`, `hostPID`, `privileged`, admission controllers non nécessaires, anonymous auth.
- En cas de compromission : isolez le nœud/Pod (cordon, drain, NetworkPolicy, quarantine), révoquez les identités (jetons, certificats, secrets), conservez les preuves (logs, audit, images, processus), puis remédiez et reconstruisez.

## 2.6 TP 2 — Durcir les identités et l'API

**Objectif** : réduire les droits et vérifier les accès.
**Durée** : 2 h. **Lab** : cluster kind/k3s avec accès admin, `kubectl`, `jq`, `curl`, `openssl`, `docker` (pour les nœuds kind). Réutilisez le cluster du TP 1 ou créez-en un nouveau avec Calico.

### Préparation

Vérifiez le contexte et créez le namespace de travail :

```bash
kubectl config current-context
kubectl get nodes -o wide
kubectl create ns rbac-lab
```

Créez le ServiceAccount `reader` et le Role initial. Le Role sépare les droits sur les Pods et sur leurs logs :

```bash
kubectl -n rbac-lab create sa reader
kubectl apply -f - <<'EOF'
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: pod-reader
  namespace: rbac-lab
rules:
- apiGroups: [""]
  resources: ["pods"]
  verbs: ["get", "list", "watch"]
- apiGroups: [""]
  resources: ["pods/log"]
  verbs: ["get"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: reader-pod-reader
  namespace: rbac-lab
subjects:
- kind: ServiceAccount
  name: reader
  namespace: rbac-lab
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: Role
  name: pod-reader
EOF
kubectl -n rbac-lab get sa,role,rolebinding
```

### Étape 1 — Vérifier les droits avec `auth can-i`

Testez les permissions autorisées, les permissions refusées et l'absence de portée hors namespace :

```bash
AS=system:serviceaccount:rbac-lab:reader
for verb_res in \
  "list pods" \
  "get pods" \
  "get pods/log" \
  "create pods" \
  "delete pods" \
  "get secrets" \
  "list secrets" \
  "get configmaps"; do
  printf '%-18s -> ' "$verb_res"
  kubectl auth can-i $verb_res -n rbac-lab --as="$AS"
done
kubectl auth can-i list pods -n default --as="$AS"
kubectl auth can-i list pods --all-namespaces --as="$AS"
```

Attendu : `yes` pour `list/get pods` et `get pods/log`, `no` pour les autres, et `no` hors de `rbac-lab` (sauf réponse spécifique liée aux droits cluster-scoped). Vérifiez aussi que le SA n'a aucun droit par défaut hors du namespace :

```bash
kubectl auth can-i --list -n rbac-lab --as="$AS"
```

### Étape 2 — Prouver l'accès réel à un Secret, puis le retirer

Créez un Secret et un Pod client qui utilise `serviceAccountName: reader` et son jeton monté :

```bash
kubectl -n rbac-lab create secret generic db --from-literal=password='lab-only-password'
kubectl apply -f - <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: api-client
  namespace: rbac-lab
spec:
  serviceAccountName: reader
  containers:
  - name: curl
    image: curlimages/curl:8.10.1
    command: ["sh", "-c", "sleep 3600"]
EOF
kubectl -n rbac-lab wait --for=condition=Ready pod/api-client --timeout=90s
```

Définissez une commande de test réutilisable qui appelle l'API avec le jeton du Pod :

```bash
API_TEST='TOKEN=$(cat /var/run/secrets/kubernetes.io/serviceaccount/token); \
CA=/var/run/secrets/kubernetes.io/serviceaccount/ca.crt; \
curl -sS --cacert "$CA" -o /tmp/out -w "HTTP %{http_code}\n" \
  -H "Authorization: Bearer $TOKEN" \
  https://kubernetes.default.svc/api/v1/namespaces/rbac-lab/secrets/db; \
head -c 300 /tmp/out; echo'
```

Avant d'ajouter le droit, la lecture doit être refusée :

```bash
kubectl -n rbac-lab exec api-client -- sh -c "$API_TEST"
```

Attendu : `HTTP 403`. Ajoutez un Role et un RoleBinding limités au Secret `db` :

```bash
kubectl -n rbac-lab create role secret-reader --verb=get --resource=secrets --resource-name=db
kubectl -n rbac-lab create rolebinding reader-secret-reader \
  --role=secret-reader --serviceaccount=rbac-lab:reader
kubectl auth can-i get secret/db -n rbac-lab --as="$AS"
kubectl auth can-i list secrets -n rbac-lab --as="$AS"
kubectl -n rbac-lab exec api-client -- sh -c "$API_TEST"
```

Attendu : `yes` pour `get secret/db`, `no` pour `list secrets`, et `HTTP 200` avec le JSON du Secret (`data.password` en base64). Retirez maintenant la liaison et le rôle :

```bash
kubectl -n rbac-lab delete rolebinding reader-secret-reader
kubectl -n rbac-lab delete role secret-reader
kubectl auth can-i get secret/db -n rbac-lab --as="$AS"
kubectl -n rbac-lab exec api-client -- sh -c "$API_TEST"
```

Attendu : `no` et `HTTP 403` immédiatement, sans recréer le jeton : RBAC est évalué à chaque requête. Expliquez pourquoi `list secrets` est plus dangereux que `get` sur un nom précis : lister renvoie tous les Secrets du namespace (donc tous leurs contenus), et `resourceNames` ne restreint pas `list`/`watch` de la même manière.

### Étape 3 — Automount des jetons et précédence

Créez un Pod avec `automountServiceAccountToken: false` :

```bash
cat > /tmp/no-token.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: no-token
  namespace: rbac-lab
spec:
  serviceAccountName: reader
  automountServiceAccountToken: false
  containers:
  - name: app
    image: curlimages/curl:8.10.1
    command: ["sh", "-c", "sleep 3600"]
EOF
kubectl apply -f /tmp/no-token.yaml
kubectl -n rbac-lab wait --for=condition=Ready pod/no-token --timeout=90s
kubectl -n rbac-lab exec no-token -- sh -c \
  'test -f /var/run/secrets/kubernetes.io/serviceaccount/token && echo TOKEN_PRESENT || echo NO_TOKEN'
```

Attendu : `NO_TOKEN`. Désactivez maintenant l'automount au niveau du ServiceAccount, puis créez deux Pods pour démontrer la précédence :

```bash
kubectl -n rbac-lab patch sa reader -p '{"automountServiceAccountToken": false}'
kubectl apply -f - <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: auto-from-sa
  namespace: rbac-lab
spec:
  serviceAccountName: reader
  containers:
  - name: app
    image: curlimages/curl:8.10.1
    command: ["sh", "-c", "sleep 3600"]
---
apiVersion: v1
kind: Pod
metadata:
  name: override-pod
  namespace: rbac-lab
spec:
  serviceAccountName: reader
  automountServiceAccountToken: true
  containers:
  - name: app
    image: curlimages/curl:8.10.1
    command: ["sh", "-c", "sleep 3600"]
EOF
kubectl -n rbac-lab wait --for=condition=Ready pod/auto-from-sa pod/override-pod --timeout=90s
for p in auto-from-sa override-pod; do
  printf '%s: ' "$p"
  kubectl -n rbac-lab exec "$p" -- sh -c \
    'test -f /var/run/secrets/kubernetes.io/serviceaccount/token && echo TOKEN_PRESENT || echo NO_TOKEN'
done
```

Attendu : `NO_TOKEN` pour `auto-from-sa` (le SA désactive), `TOKEN_PRESENT` pour `override-pod` (le Pod active explicitement, sa valeur est prioritaire). Rétablissez le SA à la fin de l'étape :

```bash
kubectl -n rbac-lab patch sa reader --type=json -p='[{"op":"remove","path":"/automountServiceAccountToken"}]'
```

### Étape 4 — Inventorier les `cluster-admin`

Recherchez toutes les liaisons `cluster-admin`, puis isolez celles qui ne concernent pas les composants système :

```bash
kubectl get clusterrolebindings -o json | jq -r '
  .items[] | select(.roleRef.name=="cluster-admin") |
  [.metadata.name,
   ((.subjects // []) | map(.kind + ":" + (.namespace // "-") + ":" + .name) | join(","))]
  | @tsv' | tee /tmp/cluster-admin-bindings.tsv
```

Inspectez les liaisons non système et leurs sujets :

```bash
kubectl get clusterrolebindings -o yaml | grep -B3 -A8 'name: cluster-admin' | head -80
kubectl describe clusterrolebinding <nom-de-liaison>
```

Notez trois sujets non indispensables (utilisateurs, groupes ou ServiceAccounts) et proposez pour chacun un rôle plus étroit. Exemple de Role de déploiement limité à un namespace, à créer uniquement si un tel besoin existe :

```bash
kubectl apply -f - <<'EOF'
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: ci-deployer
  namespace: rbac-lab
rules:
- apiGroups: ["apps"]
  resources: ["deployments"]
  verbs: ["get", "list", "watch", "create", "update", "patch"]
- apiGroups: [""]
  resources: ["pods"]
  verbs: ["get", "list", "watch"]
EOF
```

Ne supprimez pas les liaisons système tant que vous n'avez pas identifié leur rôle (elles peuvent maintenir le cluster opérationnel). Ne modifiez jamais la liaison `cluster-admin` du compte avec lequel vous travaillez sans avoir un compte de secours.

### Étape 5 — Flags de l'apiserver, kubelet et accès anonyme

Inspectez les flags de l'apiserver (cluster kind ; sur kubeadm, remplacez `docker exec` par `sudo` sur le nœud) :

```bash
NODE_CP=cks-control-plane
docker exec "$NODE_CP" grep -nE 'anonymous-auth|authorization-mode|profiling|secure-port' \
  /etc/kubernetes/manifests/kube-apiserver.yaml
kubectl -n kube-system get pod -l component=kube-apiserver -o wide
```

Inspectez la configuration du kubelet sur un nœud :

```bash
NODE=cks-worker
NODE_IP=$(kubectl get node "$NODE" -o jsonpath='{.status.addresses[?(@.type=="InternalIP")].address}')
echo "NODE_IP=$NODE_IP"
docker exec "$NODE" sh -c "grep -nE 'readOnlyPort|anonymous|authorization|mode:' /var/lib/kubelet/config.yaml; \
  grep -nE 'read-only-port|anonymous-auth|authorization-mode' /var/lib/kubelet/kubeadm-flags.env 2>/dev/null || true"
kubectl -n kube-system get cm kubelet-config -o yaml | grep -nE 'readOnlyPort|anonymous|mode:' | head -30
```

Testez l'accès non authentifié à l'API et les ports du kubelet :

```bash
API_SERVER=$(kubectl config view --minify -o jsonpath='{.clusters[0].cluster.server}')
echo "API_SERVER=$API_SERVER"
curl -sk -o /dev/null -w 'API sans jeton: HTTP %{http_code}\n' "$API_SERVER/api"
curl -sk -o /dev/null -w 'API /version sans jeton: HTTP %{http_code}\n' "$API_SERVER/version"
curl -sS --max-time 3 -o /tmp/k10255.out -w '10255: HTTP %{http_code}\n' "http://$NODE_IP:10255/pods" \
  || echo "10255 fermé (attendu)"
curl -sk --max-time 3 -o /tmp/k10250.out -w '10250: HTTP %{http_code}\n' "https://$NODE_IP:10250/pods" \
  || echo "10250 injoignable"
head -c 200 /tmp/k10250.out; echo
```

Attendu : `401`/`403` sur `/api` sans jeton, port `10255` fermé ou refusé, port `10250` en `401`/`403` sans jeton. Selon la version et la configuration, `/version` peut rester public : vérifiez surtout qu'aucune ressource n'est lisible anonymement (`kubectl auth can-i list pods --as=system:anonymous -n default` → `no`). Un `200` sur `/api` ou sur `10255` est une anomalie.

Si une anomalie est confirmée, corrigez-la avec sauvegarde. Pour l'apiserver, éditez le manifeste statique après copie :

```bash
docker exec "$NODE_CP" cp /etc/kubernetes/manifests/kube-apiserver.yaml /root/kube-apiserver.yaml.bak
# Vérifiez la présence de --anonymous-auth=false et d'un mode d'autorisation incluant RBAC/Node
docker exec "$NODE_CP" grep -nE 'anonymous-auth|authorization-mode' /etc/kubernetes/manifests/kube-apiserver.yaml
# Si nécessaire, éditez le manifeste (vi/nano dans le conteneur, ou docker cp vers l'hôte puis retour)
```

Pour le kubelet, copiez la configuration sur l'hôte, éditez-la, renvoyez-la et redémarrez :

```bash
docker cp "$NODE":/var/lib/kubelet/config.yaml /tmp/kubelet-config.yaml
# Éditez /tmp/kubelet-config.yaml : readOnlyPort: 0, authentication.anonymous.enabled: false, authorization.mode: Webhook
docker cp /tmp/kubelet-config.yaml "$NODE":/var/lib/kubelet/config.yaml
docker exec "$NODE" systemctl restart kubelet
docker exec "$NODE" systemctl is-active kubelet
kubectl wait --for=condition=Ready node/"$NODE" --timeout=120s
kubectl get nodes
```

Extrait attendu dans la configuration kubelet :

```yaml
readOnlyPort: 0
authentication:
  anonymous:
    enabled: false
  webhook:
    enabled: true
authorization:
  mode: Webhook
```

Après redémarrage, refaites les tests `curl` ci-dessus. Si l'apiserver ne revient pas, restaurez le manifeste depuis `/root/kube-apiserver.yaml.bak` ; si le nœud ne revient pas `Ready`, inspectez `docker exec "$NODE" journalctl -u kubelet --no-pager | tail -80`.

### Étape 6 — Simulation de montée de version et sauvegarde etcd

Sauvegardez etcd avant toute manipulation. Localisez le Pod etcd, puis exécutez le snapshot dans le conteneur etcd :

```bash
ETCD_POD=$(kubectl -n kube-system get pods -l component=etcd -o jsonpath='{.items[0].metadata.name}')
echo "$ETCD_POD"
kubectl -n kube-system exec "$ETCD_POD" -- sh -c 'export ETCDCTL_API=3; \
  etcdctl --endpoints=https://127.0.0.1:2379 \
    --cacert=/etc/kubernetes/pki/etcd/ca.crt \
    --cert=/etc/kubernetes/pki/etcd/server.crt \
    --key=/etc/kubernetes/pki/etcd/server.key \
    snapshot save /var/lib/etcd/cks-snapshot.db && \
  etcdctl --endpoints=https://127.0.0.1:2379 \
    --cacert=/etc/kubernetes/pki/etcd/ca.crt \
    --cert=/etc/kubernetes/pki/etcd/server.crt \
    --key=/etc/kubernetes/pki/etcd/server.key \
    snapshot status /var/lib/etcd/cks-snapshot.db --write-out=table'
kubectl -n kube-system exec "$ETCD_POD" -- ls -lh /var/lib/etcd/cks-snapshot.db
docker exec "$NODE_CP" df -h /var/lib/etcd
```

Attendu : snapshot sauvegardé et statut `db size`, `keys`, `revision` affiché. Copiez-le hors du nœud pour un vrai laboratoire : `docker cp "$NODE_CP":/var/lib/etcd/cks-snapshot.db /tmp/cks-snapshot.db` (ou `kubectl cp` si le chemin est accessible).

Lisez le plan de montée de version (ne l'appliquez pas sur kind) :

```bash
docker exec "$NODE_CP" kubeadm upgrade plan 2>&1 | tee /tmp/upgrade-plan.txt | head -80
```

Simulez l'évacuation d'un nœud worker (vérifiez d'abord qu'il ne porte pas de charge critique) :

```bash
kubectl get pods -A -o wide --field-selector spec.nodeName="$NODE"
kubectl drain "$NODE" --ignore-daemonsets --delete-emptydir-data --force
kubectl get nodes
kubectl get pods -A -o wide --field-selector spec.nodeName="$NODE"
kubectl uncordon "$NODE"
kubectl get nodes
```

Sur un cluster kubeadm réel, l'ordre est : sauvegarde etcd et manifestes, `kubeadm upgrade plan`, mise à jour du plan de contrôle (`kubeadm upgrade apply v1.37.x`), mise à jour des paquets `kubelet`/`kubectl` et redémarrage du kubelet sur le plan de contrôle, puis pour chaque worker : `drain`, `kubeadm upgrade node`, mise à jour des paquets kubelet, redémarrage du kubelet, `uncordon`. Vérifiez les versions avec `kubectl version --short` (ou `kubectl version`) et `kubeadm version` à chaque étape. N'exécutez pas ces commandes de mise à niveau sur kind ou sur un cluster managé.

### Nettoyage

```bash
kubectl delete ns rbac-lab --ignore-not-found
kubectl delete job kube-bench -n default --ignore-not-found
```

### Critères de réussite

- [ ] Les droits sont testés avec `kubectl auth can-i --as=...`.
- [ ] Un Secret n'est plus lisible après retrait du droit.
- [ ] Le jeton de SA est absent quand l'automount est désactivé et la précédence est expliquée.
- [ ] Les flags dangereux de l'API/kubelet sont identifiés et testés.
- [ ] Vous savez ordonner une montée de version et sauvegarder etcd.

## 2.7 Quiz

1. Pourquoi `create pods` est-il un droit dangereux, même sans accès aux Secrets ?
2. Quelle différence entre `RoleBinding` vers un `ClusterRole` et `ClusterRoleBinding` ?
3. Comment simuler les droits d'un ServiceAccount avec `kubectl` ?
4. Pourquoi le SA `default` ne doit-il pas avoir de rôles ?
5. Quels flags de l'apiserver empêchent l'accès anonyme et l'autorisation trop permissive ?
6. Pourquoi le kubelet en mode `AlwaysAllow` est-il critique ?
7. Que faut-il vérifier avant et après une montée de version Kubernetes ?

<details>
<summary>Réponses</summary>

1. Un Pod peut monter des volumes, utiliser un ServiceAccount, `hostPath`, `hostNetwork`, ou exécuter une image qui appelle l'API avec le jeton monté ; selon les admissions, cela peut mener à l'évasion ou à l'élévation de privilèges. Un droit `create pods` doit être traité comme sensible.
2. Un `RoleBinding` vers un `ClusterRole` accorde les rules du ClusterRole **dans le namespace** du binding. Un `ClusterRoleBinding` accorde les règles au niveau du cluster à tous les namespaces et aux ressources cluster-scoped.
3. `kubectl auth can-i <verbe> <ressource> -n <ns> --as=system:serviceaccount:<ns>:<sa>` ; `--list` pour la liste.
4. Le SA `default` est monté par défaut dans de nombreux Pods ; lui donner des droits élargit la surface à toutes les charges qui ne spécifient pas de SA. Utilisez des SA dédiés et sans droits par défaut.
5. `--anonymous-auth=false` et `--authorization-mode=Node,RBAC` (ou mieux, sans `AlwaysAllow`) ; `--insecure-port` doit être absent/désactivé.
6. Le kubelet peut exécuter des Pods, lire des Secrets montés, exposer des logs ; `AlwaysAllow` permet à quiconque atteint le port 10250 (ou 10255) d'agir sans authentification. Utilisez `Webhook` + TLS, et `readOnlyPort: 0`.
7. Avant : sauvegarde etcd, compatibilité des versions, notes de version, état des composants et charges. Après : versions des composants, Pods système, certificats, santé des nœuds et des charges critiques, et absence de régression d'API.
</details>

# Module 3 — System Hardening

**Durée** : 4 h · **Objectif** : réduire la surface d'attaque des nœuds et des Pods : hôte minimal, identités, réseau, AppArmor, seccomp et capabilities.
**Prérequis** : modules 1 et 2, Linux (systemd, permissions, noyau).

## 3.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> **Ce qu'il faut déjà maîtriser** : module 2, Linux (processus, utilisateurs, permissions, syscalls, namespaces, cgroups), images conteneur, `Dockerfile`/`Containerfile`, `kubectl` et `securityContext`. Savoir lire les sorties de `ps`, `ss` et `ls -l`.
>
> | Terme | Définition précise | Piège / confusion fréquente |
> |---|---|---|
> | **Surface d'attaque système** | Paquets, services, comptes, permissions, noyau, runtime, montages exposés | Un conteneur « minimal » sur un hôte non patché reste attaquable |
> | **CIS / kube-bench / lynis** | Benchmarks et outils d'audit de l'hôte, du kubelet, du runtime | Un contrôle CIS n'est pas une garantie d'absence de vulnérabilité applicative |
> | **Moindre privilège** | Chaque processus, utilisateur et conteneur ne reçoit que le nécessaire | `root` dans un conteneur n'est pas `root` sur l'hôte si namespaces et capabilities sont limités — mais reste dangereux |
> | **Capabilities** | Découpage des pouvoirs de root (`NET_ADMIN`, `SYS_PTRACE`, `CHOWN`…) | `privileged: true` donne quasiment tout ; `capabilities.drop: ["ALL"]` est la base |
> | **`allowPrivilegeEscalation`** | Empêche `no_new_privs`/setuid d'élever les privilèges | Le mettre à `false` ne suffit pas si `runAsNonRoot` est absent |
> | **`runAsNonRoot` / UID-GID** | Interdit l'exécution en UID 0 ; fixe utilisateur/groupe et `fsGroup` | Les volumes montés peuvent rester inscriptibles ou appartenir à root |
> | **`readOnlyRootFilesystem`** | Monte la racine du conteneur en lecture seule | L'application a souvent besoin d'un volume `emptyDir` pour `/tmp` ou le cache |
> | **seccomp** | Filtre de syscalls appliqué au processus ; profil `RuntimeDefault` ou personnalisé | Un profil `Unconfined` ou absent laisse une surface noyau large |
> | **AppArmor / SELinux** | MAC : confinement des processus par profil (AppArmor) ou contexte (SELinux) | Support dépend de la distribution et du runtime ; un profil chargé mais non appliqué ne protège rien |
> | **Pod Security Standards** | Profils d'admission `Privileged`, `Baseline`, `Restricted` | PSS ne remplace ni AppArmor/seccomp, ni les politiques réseau, ni le scan d'images |
> | **HostPath / hostNetwork / hostPID** | Montages et namespaces de l'hôte exposés au Pod | Ce sont des frontières de confiance : `hostPath` en écriture peut modifier le nœud |
> | **Runtime (containerd/CRI-O)** | Exécute les conteneurs, gère images, snapshots, namespaces | Un socket runtime exposé équivaut souvent à un accès root sur le nœud |
> | **Image minimale / distroless** | Image sans shell, gestionnaire de paquets ni outils inutiles | Moins de surface, mais le débogage nécessite des éphémères (`kubectl debug`) |
> | **Analyse statique (Trivy, Grype, kubesec, Checkov)** | Détecte vulnérabilités, secrets, mauvaises configurations dans images et manifestes | Beaucoup de faux positifs : priorisez par exploitabilité et contexte |
>
> **Analogie de départ** : le nœud est un immeuble, le noyau est la plomberie centrale, le runtime est le concierge qui ouvre les portes des appartements (conteneurs). Capabilities = clés spéciales ; seccomp = liste des gestes autorisés ; AppArmor/SELinux = règlement de copropriété ; PSS = règles d'admission des locataires ; une image minimale = un appartement sans pièces inutiles à cambrioler.
>
> **Lecture pas à pas d'un `securityContext`** : 1) l'image tourne-t-elle en non-root ? 2) `allowPrivilegeEscalation: false` ? 3) capabilities supprimées puis ajoutées au strict minimum ? 4) `readOnlyRootFilesystem: true` et volumes explicites ? 5) seccomp `RuntimeDefault` ? 6) profil AppArmor/SELinux ? 7) montages hostPath/hostnamespaces absents ? 8) compatible PSS `Restricted` ?

Un nœud Kubernetes est une machine Linux complète : kubelet, runtime, CNI et agents s'y exécutent souvent avec des privilèges élevés. Réduire l'empreinte de l'hôte (image minimale, services inutiles, SSH restreint, mises à jour, fichiers sensibles protégés, socket du runtime inaccessible aux Pods) réduit ce qu'un attaquant trouve après une évasion. Un nœud immuable facilite la reproductibilité mais complique le débogage : le compromis doit être explicite et outillé.

Les **capabilities** découpent les pouvoirs de root en privilèges nommés ; un conteneur n'a pas besoin de `CAP_SYS_ADMIN`, `CAP_NET_ADMIN` ou `CAP_SYS_PTRACE` dans la plupart des cas. Les **LSM** ajoutent une politique obligatoire : **AppArmor** raisonne par chemins et opérations, **SELinux** par étiquettes et types. Un profil AppArmor `RuntimeDefault` ou local restreint les fichiers, montages et capacités ; un profil `Unconfined` désactive le confinement. **seccomp** filtre les appels système : un profil qui n'autorise que les syscalls nécessaires réduit drastiquement la surface d'exploitation du noyau, même s'il faut tester finement pour ne pas casser l'application.

Les **Pod Security Standards** combinent plusieurs de ces contrôles au niveau de l'admission : Restricted impose notamment l'absence de privilèges, un seccomp profilé et des capacités limitées. Enfin, les runtimes sandbox (gVisor, Kata) ajoutent une couche d'isolation lorsque le risque multi-tenant ou l'exécution de code non fiable le justifie. Le module montre que ces couches se complètent : aucune ne remplace les autres.

## 3.1 Réduire l'empreinte de l'hôte

Un nœud Kubernetes est une machine Linux complète : tout service, paquet setuid, port ouvert ou compte privilégié est une surface d'attaque si le conteneur s'échappe ou si un attaquant obtient un accès SSH.

Le raisonnement de départ est différent de celui d'une VM applicative. Sur un nœud, le kubelet, le runtime de conteneurs, le CNI et les agents de sécurité tournent en root ou avec des capacités élevées, et ils parlent à l'apiserver avec des identités puissantes. Les conteneurs partagent le noyau de l'hôte : une faille du noyau, un montage `hostPath`, un socket de runtime monté ou un conteneur `privileged` peut transformer une compromission applicative en compromission du nœud, puis du cluster. Réduire l'empreinte de l'hôte ne remplace pas l'isolation des Pods, mais elle réduit ce qu'un attaquant trouve une fois le nœud atteint : moins de binaires à détourner, moins de services à pivoter, moins de comptes et de clés à voler. C'est le principe de défense en profondeur : chaque couche doit supposer que la précédente peut échouer.

Un nœud minimal (Talos, Bottlerocket, Flatcar, ou distribution durcie) n'a ni shell interactif ni gestionnaire de paquets ni outils de compilation, ce qui complique la vie de l'attaquant — et parfois celle de l'administrateur. Le compromis doit être explicite : sur un nœud immuable, la mise à jour passe par l'image système, le débogage par des outils hors bande ou des conteneurs éphémères, et l'accès SSH est remplacé par une API de configuration ou un accès de secours. Sur une distribution classique, l'administrateur doit compenser par une politique de paquets, un pare-feu, une gestion des comptes et une surveillance d'intégrité. Dans les deux cas, l'inventaire sert à prouver ce qui tourne réellement, pas à cocher une liste : un service désactivé au démarrage peut être réactivé par un paquet ou un script de configuration, et un port ouvert peut être créé par un composant du cluster plutôt que par un daemon système. Relisez donc l'inventaire après chaque changement majeur et comparez-le à une baseline.

L'accès root sur le nœud doit être traité comme un accès de secours, pas comme une méthode d'administration quotidienne. Les clés SSH doivent être nominatives, protégées par phrase de passe, restreintes par groupe et par adresse source ; `PermitRootLogin no` et `PasswordAuthentication no` suppriment les attaques par force brute. `sudo` doit être journalisé et limité aux commandes nécessaires. Les fichiers sensibles — `/etc/kubernetes/pki`, les kubeconfigs, `/etc/kubernetes/encryption-config.yaml`, les journaux d'audit, les clés SSH — doivent avoir des permissions restrictives (`600`/`700` selon le cas) et un propriétaire dédié. Le socket du runtime (`/run/containerd/containerd.sock`) est équivalent à root : ne le montez jamais dans un Pod, et vérifiez qu'aucun volume `hostPath` ne l'expose. Un contrôle utile est de lister les Pods qui montent un `hostPath` et de justifier chacun : dans un cluster bien tenu, la liste doit être courte et connue.

### Inventaire

```bash
# Système et noyau
uname -a
cat /etc/os-release
systemctl list-units --type=service --state=running
ss -lntup
# Paquets et services inutiles (exemples ; ne désinstallez pas sans vérifier)
apt-mark showmanual | head
systemctl list-unit-files --state=enabled
# Comptes et privilèges
getent passwd | awk -F: '$3==0 {print}'
sudo -l -U <user>
find / -perm -4000 -type f 2>/dev/null
# Modules noyau et sécurité
lsmod | head
sysctl kernel.kptr_restrict kernel.dmesg_restrict kernel.unprivileged_userns_clone 2>/dev/null
aa-status 2>/dev/null || true
```

Actions : image de nœud minimale (Talos, Flatcar, Bottlerocket ou distribution durcie), désactivation des services non nécessaires, désinstallation des outils de compilation/débogage sur les nœuds de production, mises à jour de sécurité, pare-feu hôte, SSH par clé uniquement avec accès restreint et audit, désactivation de l'authentification par mot de passe, bannissement des comptes inutiles.

### Identité et moindre privilège sur l'hôte

- Un compte par administrateur, pas de compte partagé ; `sudo` nominatif et journalisé.
- Clés SSH avec phrase de passe et rotation ; `AllowUsers`/`AllowGroups`, `PermitRootLogin no`.
- Protégez les fichiers sensibles : `/etc/kubernetes/pki`, kubeconfigs, clés SSH, configurations de chiffrement, journaux d'audit.
- Restreignez l'accès au socket du runtime (`/run/containerd/containerd.sock`) : il équivaut à un accès root sur le nœud. Ne le montez jamais dans un Pod sauf cas exceptionnel.
- Ne montez pas `/var/run/docker.sock` ou le socket CRI dans un conteneur : c'est une évasion triviale.

### Réseau de l'hôte

- Fermez les ports non nécessaires (SSH restreint, kubelet 10250 réservé au plan de contrôle, etcd 2379/2380 uniquement entre membres).
- Utilisez nftables/iptables avec une politique par défaut `DROP`, puis autorisez explicitement.
- Désactivez les interfaces et services d'administration inutilisés ; segmentez le réseau de management.
- Protégez le service de métadonnées cloud : IMDSv2 obligatoire, hop limit 1, ou blocage depuis les Pods (NetworkPolicy + configuration réseau). Un Pod qui atteint `169.254.169.254` peut obtenir des credentials du nœud.
- Attention à `hostNetwork`, `hostPort`, `NodePort` et aux LoadBalancer : ils exposent le nœud ou les Pods au-delà du cluster.

## 3.2 AppArmor

AppArmor est un module LSM qui restreint les opérations d'un processus (fichiers, capabilities, réseau, montages). Dans Kubernetes, on charge un profil sur le nœud et on le référence dans le `securityContext` du conteneur via `appArmorProfile` (API stable selon version) ou l'ancienne annotation `container.apparmor.security.beta.kubernetes.io/<container>: localhost/<profil>`.

Un profil AppArmor est une politique **par chemin** attachée à un processus : contrairement à SELinux, qui étiquette les fichiers et raisonne par types, AppArmor autorise ou refuse des chemins (`/etc/** r`, `/tmp/** rw`, `deny /usr/bin/** x`) et des opérations. Le profil est chargé dans le noyau au format compilé par `apparmor_parser`, puis le runtime (containerd/CRI-O) l'applique au processus conteneurisé au moment de l'exécution ; l'héritage suit les processus enfants. Un profil peut être en mode `enforce` (les accès non autorisés sont refusés et journalisés) ou `complain` (les accès sont autorisés mais journalisés), ce qui est utile pour construire un profil avant de le durcir. Pour un conteneur, `RuntimeDefault` utilise le profil par défaut du runtime (souvent `docker-default` ou `cri-containerd.apparmor.d`) qui interdit déjà certains montages et accès ; `Localhost` charge un profil nommé que vous avez installé sur le nœud ; `Unconfined` désactive le confinement et ne doit être utilisé que pour un cas exceptionnel compris.

La difficulté opérationnelle vient du fait que le profil `Localhost` doit être présent sur **chaque nœud** où le Pod peut être schedulé. Un DaemonSet qui installe le profil et un contrôleur chargé de le maintenir sont donc nécessaires si le cluster est hétérogène ou autoscalé ; sinon, un nœud fraîchement ajouté fera échouer les Pods avec une erreur du type « profile not found » ou « apparmor denied ». De même, mettre à jour un profil sur le nœud n'affecte pas forcément les conteneurs déjà en cours : leur processus a hérité du profil au démarrage, et il faut souvent redémarrer le Pod pour prendre en compte la nouvelle version. Les refus sont visibles dans `dmesg`/`journalctl -k` (`apparmor="DENIED"`), dans les événements du Pod et parfois dans les logs du runtime ; un fichier `audit.log` peut aussi les contenir. En production, testez le profil avec un Pod de test sur chaque type de nœud, vérifiez qu'il ne casse pas les écritures légitimes (cache, `/tmp`, sockets) et documentez les chemins autorisés. Enfin, AppArmor ne remplace ni seccomp ni les capabilities : il contrôle des accès nommés, pas la sémantique des appels système ; les trois couches se complètent.

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: app
spec:
  securityContext:
    appArmorProfile:
      type: Localhost
      localhostProfile: k8s-apparmor-example-deny-write
  containers:
  - name: app
    image: registry.example/app:1.0.0
```

Profils : `RuntimeDefault` (profil par défaut du runtime), `Localhost` (profil chargé sur le nœud), `Unconfined` (à éviter). Un profil `Localhost` doit exister sur **chaque** nœud où le Pod peut être schedulé ; sinon le Pod échoue ou est refusé par l'admission. Vérifiez :

```bash
sudo aa-status
sudo cat /etc/apparmor.d/<profil> | head -40
kubectl get pod app -o yaml | grep -A4 appArmor
```

Test de démonstration : un profil qui refuse l'écriture dans `/tmp` fait échouer `touch /tmp/x` dans le conteneur, tandis qu'un pod sans restriction réussit. Lisez les logs du noyau (`dmesg | grep -i apparmor`) pour les refus. En production, chargez les profils via l'image du nœud ou un DaemonSet, et maintenez-les à jour.

## 3.3 seccomp

seccomp filtre les appels système. Kubernetes propose `RuntimeDefault` (profil par défaut du runtime, recommandé), `Unconfined`, ou un profil `Localhost` défini par un fichier JSON sur le nœud (depuis `securityContext.seccompProfile`).

Le mécanisme est un filtre BPF attaché au processus par le noyau : à chaque appel système, le filtre compare le numéro d'appel (et éventuellement certains arguments scalaires) aux règles du profil et renvoie une action — `ALLOW`, `ERRNO` (l'appel échoue avec une erreur), `KILL_PROCESS`, `TRAP`, `LOG`. Le filtre s'applique au thread et est hérité par les threads et processus enfants ; il ne peut pas inspecter le contenu pointé par un argument (un chemin de fichier, un buffer), ce qui explique pourquoi seccomp ne remplace pas AppArmor ou les permissions Unix. Un profil minimal qui n'autorise que `read`, `write`, `exit`, `futex`, `mmap`, etc. bloquera rapidement une application réelle qui utilise `epoll_wait`, `socket`, `clone`, `openat` ou `getrandom` ; il faut donc construire le profil à partir d'une trace réelle (`strace`, `seccomp-tools`, `oci-seccomp-bpf-hook`), puis élargir progressivement. Le mode `SCMP_ACT_LOG` (ou `SCMP_ACT_ERRNO` avec journalisation) permet d'observer les appels qui seraient bloqués avant de passer en production ; en `RuntimeDefault`, le runtime fournit déjà un profil raisonnable qui bloque les appels dangereux (par exemple `ptrace`, `mount`, `kexec_load`, `bpf` selon version) sans exiger un JSON maison.

Avec Kubernetes, `RuntimeDefault` est le choix par défaut des Pods `restricted` et ne demande aucun fichier sur le nœud. Un profil `Localhost` doit être déposé dans le répertoire de seccomp de kubelet (souvent `/var/lib/kubelet/seccomp/`) sur chaque nœud, et référencé par un chemin relatif à ce répertoire (`profiles/deny.json`) ou absolu selon la configuration ; le Pod échoue au démarrage si le fichier est absent ou si le JSON est invalide. Le champ se pose au niveau du Pod ou du conteneur, et le conteneur écrase le Pod s'il est défini aux deux endroits. Pour vérifier le profil effectif, lisez le champ dans le manifeste, puis dans le processus (`grep Seccomp /proc/self/status` renvoie `mode 2` pour un filtre actif) et examinez les événements en cas d'échec. Attention aux images qui embarquent leur propre runtime (Java, Go avec cgo, navigateurs headless) : elles peuvent appeler des syscalls bloqués par un profil trop strict, et le symptôme est souvent un crash ou une erreur `Operation not permitted` peu explicite. Testez toujours avec les journaux de l'application et les événements d'audit avant d'imposer un profil `Localhost` à grande échelle.

```yaml
securityContext:
  seccompProfile:
    type: RuntimeDefault
```

Un profil personnalisé peut autoriser une liste d'appels système et renvoyer `SCMP_ACT_ERRNO` pour les autres. Exemple minimal :

```json
{
  "defaultAction": "SCMP_ACT_ERRNO",
  "architectures": ["SCMP_ARCH_X86_64"],
  "syscalls": [
    { "names": ["read", "write", "exit", "exit_group", "futex", "brk", "mmap", "munmap", "openat", "close", "clock_gettime", "nanosleep"], "action": "SCMP_ACT_ALLOW" }
  ]
}
```

Un profil trop strict casse l'application : testez avec les journaux et les événements d'audit (`SCMP_ACT_LOG` en lab). Le profil par défaut du runtime bloque déjà de nombreux appels dangereux ; c'est le minimum attendu pour les Pods `restricted`. Vérifiez le profil effectif dans le Pod :

```bash
kubectl get pod app -o jsonpath='{.spec.securityContext.seccompProfile}{"\n"}'
kubectl exec app -- grep Seccomp /proc/self/status
kubectl exec app -- grep Cap /proc/self/status
```

> **À l'examen**
> Si un Pod échoue avec `failed to create task for container: ... seccomp`, le profil `Localhost` est absent ou invalide. Soit vous fournissez le profil sur le nœud, soit vous passez à `RuntimeDefault` si la tâche le permet. Lisez `describe pod` et les événements.

## 3.4 Capabilities et securityContext

Les conteneurs Linux ont par défaut un ensemble de capabilities (CHOWN, NET_RAW, etc.). Le moindre privilège consiste à :

- `runAsNonRoot: true` et `runAsUser` non nul ;
- `allowPrivilegeEscalation: false` ;
- `capabilities.drop: ["ALL"]`, puis `add` uniquement celles nécessaires (exemple : `NET_BIND_SERVICE` pour écouter sur un port < 1024, ou utiliser un port > 1024 pour l'éviter) ;
- `readOnlyRootFilesystem: true` avec des volumes `emptyDir` pour les chemins d'écriture nécessaires ;
- `hostNetwork`, `hostPID`, `hostIPC`, `privileged: true` interdits sauf exception ;
- `procMount: Default` (pas `Unmasked`), pas de volumes `hostPath` arbitraires ;
- `runAsGroup`, `fsGroup`, `supplementalGroups` adaptés.

Les capabilities Linux découpent les privilèges de root en unités indépendantes (`CAP_NET_ADMIN`, `CAP_SYS_PTRACE`, `CAP_DAC_READ_SEARCH`, etc.). Un processus root a typiquement un ensemble de capabilities effectives, permises et héritables ; un processus non-root peut en recevoir via un binaire setuid, un fichier avec des capabilities étendues (`setcap`), ou l'héritage. Le runtime de conteneurs accorde par défaut un ensemble limité (souvent `CHOWN`, `DAC_OVERRIDE`, `FOWNER`, `FSETID`, `KILL`, `SETGID`, `SETUID`, `SETFCAP`, `NET_BIND_SERVICE`, `NET_RAW`, `SYS_CHROOT`, `MKNOD`, `AUDIT_WRITE`) ; `capabilities.drop: ["ALL"]` retire tout, puis `add` ajoute uniquement le nécessaire. L'ordre compte : si vous ajoutez `NET_BIND_SERVICE` sans dropper `ALL`, vous conservez aussi les capabilities par défaut, ce qui n'est pas un moindre privilège. `allowPrivilegeEscalation: false` positionne `no_new_privs` sur le processus : un binaire setuid ou un fichier avec capabilities ne pourra plus élever ses privilèges, même si le bit setuid est présent dans l'image. C'est une défense essentielle contre les binaires comme `su`, `sudo`, `ping` ou `mount` qui pourraient sinon être détournés.

`runAsNonRoot: true` est vérifié par kubelet au démarrage : si l'image a `USER 0` ou si `runAsUser: 0` est explicite, le conteneur est refusé. Cela ne garantit pas que l'application ne peut pas devenir root par un binaire setuid si `allowPrivilegeEscalation` reste vrai, ni qu'elle n'a pas de capabilities dangereuses ; les contrôles sont complémentaires. `readOnlyRootFilesystem: true` empêche l'écriture dans la couche du conteneur : l'application doit écrire dans des volumes montés (`emptyDir`, PVC) ou dans des chemins explicitement déclarés ; cela bloque aussi une partie des techniques de persistance qui déposent un binaire ou un script dans `/tmp` ou `/usr/local/bin`, mais pas l'écriture dans un volume inscriptible ni dans la mémoire. Enfin, `privileged: true` est un cas à part : il donne tous les devices, désactive seccomp/AppArmor et monte `/sys` et `/proc` avec des permissions larges ; il doit être interdit par défaut et audité comme une exception. `hostPID` permet de voir les processus de l'hôte et de les signaler (`kill`, `ptrace` selon capabilities), `hostNetwork` partage la pile réseau et donc les ports, `hostIPC` partage la mémoire IPC ; chacun casse une frontière d'isolation et doit être justifié individuellement.

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: hardened
spec:
  securityContext:
    runAsNonRoot: true
    runAsUser: 10001
    runAsGroup: 10001
    fsGroup: 10001
    seccompProfile:
      type: RuntimeDefault
    appArmorProfile:
      type: RuntimeDefault
  containers:
  - name: app
    image: registry.example/app@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef
    securityContext:
      allowPrivilegeEscalation: false
      readOnlyRootFilesystem: true
      capabilities:
        drop: ["ALL"]
    volumeMounts:
    - name: tmp
      mountPath: /tmp
  volumes:
  - name: tmp
    emptyDir: {}
```

Un conteneur `privileged: true` désactive la plupart des isolations (capabilities, seccomp, AppArmor, devices) : il doit être traité comme une compromission potentielle de l'hôte. Les Pods `hostPID` peuvent voir et signaler des processus de l'hôte ; `hostIPC` partage la mémoire inter-processus ; `hostNetwork` expose les sockets de l'hôte.

## 3.5 Outils d'analyse statique

Ils détectent les mauvaises configurations avant déploiement, mais ils lisent le manifeste, pas le comportement réel du Pod : ils ne savent pas si l'image contient un shell, si l'application tourne réellement en root, ni si une NetworkPolicy bloque le flux. Leur intérêt est de donner un retour rapide en CI et de rendre les règles explicites ; leur limite est le bruit et les faux positifs. Kubesec attribue un score numérique qu'il ne faut pas prendre pour une mesure de sécurité : un score élevé peut coexister avec une image vulnérable ou un champ que l'outil ne comprend pas. KubeLinter et kube-score appliquent des règles de bonnes pratiques (limites, probes, sécurité du `securityContext`, tag d'image) et échouent souvent sur des manifestes de démonstration ou des DaemonSets système qui nécessitent légitimement des privilèges. Trivy config analyse le YAML et peut détecter des mauvaises configurations, mais il ne remplace pas une politique d'admission : un manifeste peut passer le scan en CI et être modifié après, ou être créé par un contrôleur qui ne passe pas par le pipeline.

En pratique, intégrez ces outils avec des seuils et des exclusions revus : par exemple échec sur les règles de sécurité critiques (privileged, hostNetwork, runAsUser 0, absence de seccomp, secret en clair), avertissement sur les règles de qualité (limites, probes). Conservez les rapports avec le commit ou le digest de l'image, et traitez les exceptions comme du code (fichier de configuration versionné, propriétaire, date de revue). Surtout, ne vous arrêtez pas au scan : le contrôle qui empêche réellement un Pod non conforme d'être créé est l'admission (Pod Security, Kyverno, ValidatingAdmissionPolicy), et le contrôle qui vérifie l'image est la signature/vérification au déploiement. Les outils statiques sont une première barrière, pas la dernière.

```bash
# Kubesec : score de sécurité d'un manifeste
kubesec scan pod.yaml
# KubeLinter : règles de bonnes pratiques
kube-linter lint manifests/
# kubectl-plugin ou kube-score ; trivy config
trivy config --severity HIGH,CRITICAL manifests/
# Vérifier les API dépréciées (pluto, kubent selon disponibilité)
```

Un manifeste doit être refusé s'il cumule : image `:latest` non digestée, `privileged`, `runAsUser: 0`, `allowPrivilegeEscalation` non false, absence de seccomp, capabilities non droppées, `hostPath`, limites manquantes, secrets en clair. Ces contrôles se complètent par Pod Security Standards et des politiques d'admission (module 4).

## 3.6 TP 3 — Durcir les nœuds et les Pods

**Objectif** : appliquer et prouver les contrôles système.
**Durée** : 2 h. **Lab** : cluster kind (nœuds accessibles via `docker`), `kubectl`, `curl`, `openssl`, `kubesec` et `kube-linter` installés, accès root dans les nœuds kind. Utilisez le cluster du TP 1 ou créez-en un.

### Préparation

Créez le namespace du TP et vérifiez le nœud de travail :

```bash
kubectl create ns system-lab
NODE=cks-worker
NODE_CP=cks-control-plane
docker ps --format '{{.Names}}' | grep cks
kubectl get node "$NODE" -o wide
docker exec "$NODE" uname -a
docker exec "$NODE" sh -c 'command -v apparmor_parser || true; command -v aa-status || true; grep -i apparmor /proc/filesystems || true; grep -i seccomp /proc/self/status || true'
```

Le nœud kind est un conteneur : les commandes `docker exec "$NODE" ...` simulent un accès root sur le nœud. Sur un cluster réel, remplacez-les par `sudo` sur le nœud.

### Étape 1 — Inventaire de l'hôte

Exécutez un inventaire complet des services, ports, comptes privilégiés et binaires setuid :

```bash
docker exec -i "$NODE" sh <<'EOF'
cat /etc/os-release
uname -r
systemctl list-units --type=service --state=running --no-pager
echo "--- ports en écoute"
ss -lntup
echo "--- comptes UID 0"
getent passwd | awk -F: '$3==0 {print $1 ":" $6 ":" $7}'
echo "--- fichiers setuid"
find / -xdev -perm -4000 -type f 2>/dev/null
echo "--- unités activées"
systemctl list-unit-files --state=enabled --no-pager | head -60
EOF
```

Notez au moins trois services ou paquets non nécessaires au lab (par exemple cups, avahi, bluetooth, serveurs de démo) **sans toucher** à kubelet, containerd, Calico/Cilium, kube-proxy, SSH, systemd-journald ni aux services de sécurité. Pour un candidat sûr, vérifiez son état avant de le désactiver :

```bash
docker exec "$NODE" systemctl is-active <service> || true
# Exemple de désactivation réversible, uniquement si le service est inutile :
# docker exec "$NODE" systemctl disable --now <service>
# Réactivation :
# docker exec "$NODE" systemctl enable --now <service>
```

Consignez le service, son état, sa justification et le retour arrière. Ne désactivez pas un service dont vous n'êtes pas sûr.

### Étape 2 — Kubelet : port en lecture seule et accès anonyme

Lisez la configuration effective du kubelet et les flags éventuels :

```bash
docker exec "$NODE" sh -c "cat /var/lib/kubelet/config.yaml"
docker exec "$NODE" sh -c "cat /var/lib/kubelet/kubeadm-flags.env 2>/dev/null || true"
docker exec "$NODE" ps -ef | grep '[k]ubelet'
NODE_IP=$(kubectl get node "$NODE" -o jsonpath='{.status.addresses[?(@.type=="InternalIP")].address}')
echo "NODE_IP=$NODE_IP"
```

Testez les ports 10250 (HTTPS, authentifié) et 10255 (HTTP, lecture seule, ne doit plus être exposé) :

```bash
curl -sk --max-time 3 -o /tmp/k10250.out -w '10250 sans jeton: HTTP %{http_code}\n' \
  "https://$NODE_IP:10250/pods" || echo "10250 injoignable"
head -c 250 /tmp/k10250.out; echo
curl -sS --max-time 3 -o /tmp/k10255.out -w '10255: HTTP %{http_code}\n' \
  "http://$NODE_IP:10255/pods" || echo "10255 fermé (attendu)"
head -c 250 /tmp/k10255.out 2>/dev/null; echo
```

Attendu : `401` ou `403` sur 10250 sans jeton, et échec de connexion sur 10255. Si 10255 répond `200`, ou si 10250 répond `200` sans authentification, corrigez la configuration. Cherchez les clés concernées :

```bash
docker exec "$NODE" sh -c "grep -nE 'readOnlyPort|anonymous|authorization' /var/lib/kubelet/config.yaml"
```

Sauvegardez, modifiez sur l'hôte puis renvoyez la configuration, et redémarrez le kubelet :

```bash
docker exec "$NODE" cp /var/lib/kubelet/config.yaml /root/kubelet-config.yaml.bak
docker cp "$NODE":/var/lib/kubelet/config.yaml /tmp/kubelet-config.yaml
# Éditez /tmp/kubelet-config.yaml pour obtenir au minimum :
# readOnlyPort: 0
# authentication:
#   anonymous:
#     enabled: false
#   webhook:
#     enabled: true
# authorization:
#   mode: Webhook
# Puis renvoyez et redémarrez :
docker cp /tmp/kubelet-config.yaml "$NODE":/var/lib/kubelet/config.yaml
docker exec "$NODE" systemctl restart kubelet
docker exec "$NODE" systemctl is-active kubelet
kubectl wait --for=condition=Ready node/"$NODE" --timeout=120s
kubectl get nodes
```

Après le redémarrage, refaites les deux `curl`. Si le nœud reste `NotReady`, lisez `docker exec "$NODE" journalctl -u kubelet --no-pager | tail -80` et restaurez la sauvegarde en cas de besoin :

```bash
docker exec "$NODE" cp /root/kubelet-config.yaml.bak /var/lib/kubelet/config.yaml
docker exec "$NODE" systemctl restart kubelet
```

### Étape 3 — Bloquer les métadonnées cloud depuis un Pod

Déployez un Pod de test avec `curl`, puis vérifiez le DNS et la destination IMDS avant la politique :

```bash
kubectl -n system-lab run probe --image=curlimages/curl:8.10.1 \
  --labels=app=probe --command -- sleep 3600
kubectl -n system-lab wait --for=condition=Ready pod/probe --timeout=90s
kubectl -n system-lab exec probe -- curl -sS --max-time 2 \
  http://169.254.169.254/latest/meta-data/ || echo "IMDS injoignable avant politique"
kubectl -n system-lab exec probe -- curl -skS --max-time 3 -o /dev/null \
  -w 'kubernetes API DNS: HTTP %{http_code}\n' https://kubernetes.default.svc
```

Appliquez une politique egress qui autorise tout sauf l'IP des métadonnées :

```bash
kubectl apply -f - <<'EOF'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-all-except-imds
  namespace: system-lab
spec:
  podSelector: {}
  policyTypes: ["Egress"]
  egress:
  - to:
    - ipBlock:
        cidr: 0.0.0.0/0
        except:
        - 169.254.169.254/32
EOF
kubectl -n system-lab describe networkpolicy allow-all-except-imds
```

Refaites les tests après politique :

```bash
kubectl -n system-lab exec probe -- curl -sS --max-time 2 \
  http://169.254.169.254/latest/meta-data/ || echo "IMDS bloqué ou absent (attendu)"
kubectl -n system-lab exec probe -- curl -skS --max-time 3 -o /dev/null \
  -w 'kubernetes API DNS: HTTP %{http_code}\n' https://kubernetes.default.svc
```

> **Preuve**
> En lab sans service IMDS, le timeout avant/après ne prouve pas que la politique bloque : il indique seulement que rien ne répond. Pour une preuve réelle, faites le test dans un cluster cloud ou remplacez l'IP exclue par celle d'un serveur HTTP de test joignable depuis le Pod, vérifiez le timeout, puis remettez `169.254.169.254/32`. Expliquez la différence entre « pas de route/service » et « bloqué par politique ».

### Étape 4 — seccomp : comparer sans profil et `RuntimeDefault`

Déployez deux Pods identiques, l'un sans `seccompProfile`, l'autre avec `RuntimeDefault` :

```bash
kubectl apply -f - <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: no-seccomp
  namespace: system-lab
spec:
  containers:
  - name: app
    image: busybox:1.36
    command: ["sh", "-c", "sleep 3600"]
---
apiVersion: v1
kind: Pod
metadata:
  name: seccomp-default
  namespace: system-lab
spec:
  securityContext:
    seccompProfile:
      type: RuntimeDefault
  containers:
  - name: app
    image: busybox:1.36
    command: ["sh", "-c", "sleep 3600"]
EOF
kubectl -n system-lab wait --for=condition=Ready pod/no-seccomp pod/seccomp-default --timeout=90s
for p in no-seccomp seccomp-default; do
  echo "--- $p"
  kubectl -n system-lab exec "$p" -- sh -c 'grep -E "Seccomp|Cap(Eff|Prm|Bnd)" /proc/self/status'
  kubectl -n system-lab get pod "$p" -o jsonpath='{.spec.securityContext.seccompProfile.type}{"\n"}'
done
```

Attendu : `Seccomp: 2` (filtre) pour `seccomp-default`. Pour `no-seccomp`, la valeur dépend du runtime : `0` si `Unconfined`, parfois `2` si le runtime applique son profil par défaut. Expliquez la différence entre le default du runtime et une exigence explicite du manifeste. `CapEff` donne l'ensemble effectif des capabilities (comparaison à l'étape 5).

### Étape 5 — Capabilities et racine en lecture seule

Déployez un Pod sans restriction de capabilities et un Pod avec `drop: [ALL]`. Utilisez volontairement root pour le second afin d'isoler l'effet des capabilities (le test `runAsNonRoot` est traité séparément) :

```bash
kubectl apply -f - <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: caps-default
  namespace: system-lab
spec:
  containers:
  - name: app
    image: busybox:1.36
    command: ["sh", "-c", "sleep 3600"]
---
apiVersion: v1
kind: Pod
metadata:
  name: caps-drop
  namespace: system-lab
spec:
  containers:
  - name: app
    image: busybox:1.36
    command: ["sh", "-c", "sleep 3600"]
    securityContext:
      allowPrivilegeEscalation: false
      capabilities:
        drop: ["ALL"]
EOF
kubectl -n system-lab wait --for=condition=Ready pod/caps-default pod/caps-drop --timeout=90s
TEST_CAPS='grep CapEff /proc/self/status; mkdir -p /tmp/t; touch /tmp/t/f; chown 1000:1000 /tmp/t/f && echo chown-ok || echo chown-denied'
for p in caps-default caps-drop; do
  echo "--- $p"
  kubectl -n system-lab exec "$p" -- sh -c "$TEST_CAPS"
done
```

Attendu : `CapEff` non nul et `chown-ok` pour `caps-default` ; `CapEff: 0000000000000000` (ou capabilities minimales) et `chown-denied` pour `caps-drop`. Un `chown` sur un fichier possédé par root échoue sans `CAP_CHOWN`. Ajoutez maintenant un Pod durci avec `runAsNonRoot`, seccomp, capabilities drop et racine en lecture seule, avec un `emptyDir` pour `/tmp` :

```bash
kubectl apply -f - <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: ro-root
  namespace: system-lab
spec:
  securityContext:
    runAsNonRoot: true
    runAsUser: 10001
    runAsGroup: 10001
    fsGroup: 10001
    seccompProfile:
      type: RuntimeDefault
  containers:
  - name: app
    image: busybox:1.36
    command: ["sh", "-c", "sleep 3600"]
    securityContext:
      allowPrivilegeEscalation: false
      readOnlyRootFilesystem: true
      capabilities:
        drop: ["ALL"]
    volumeMounts:
    - name: tmp
      mountPath: /tmp
  volumes:
  - name: tmp
    emptyDir: {}
EOF
kubectl -n system-lab wait --for=condition=Ready pod/ro-root --timeout=90s
kubectl -n system-lab exec ro-root -- sh -c 'id; touch /tmp/ok && echo tmp-writable; touch /x && echo root-writable || echo root-readonly'
```

Attendu : `uid=10001`, `tmp-writable`, `root-readonly`. Si `/tmp` échoue, vérifiez que le volume est bien monté et que `fsGroup` correspond à l'UID. Testez ensuite un Pod sans le volume `emptyDir` pour constater l'échec d'écriture dans `/tmp`.

### Étape 6 — AppArmor avec profil `Localhost`

Vérifiez d'abord les capacités du nœud (AppArmor peut être indisponible ou non outillé dans kind) :

```bash
docker exec "$NODE" sh -c 'test -f /sys/module/apparmor/parameters/enabled && cat /sys/module/apparmor/parameters/enabled || echo NO_APPARMOR; command -v apparmor_parser; command -v aa-status'
```

Si AppArmor est disponible, créez le profil sur le nœud. Il autorise les accès fichiers généraux mais refuse les écritures dans `/tmp` :

```bash
cat > /tmp/cks-deny-write <<'EOF'
#include <tunables/global>

profile cks-deny-write flags=(attach_disconnected,mediate_deleted) {
  #include <abstractions/base>
  file,
  deny /tmp/** w,
  deny /tmp/** rwk,
}
EOF
docker exec -i "$NODE" tee /etc/apparmor.d/cks-deny-write >/dev/null < /tmp/cks-deny-write
docker exec "$NODE" apparmor_parser -r /etc/apparmor.d/cks-deny-write
docker exec "$NODE" aa-status | grep -E 'cks-deny-write|profiles are loaded' || true
```

Si `apparmor_parser` ou `aa-status` manque, installez les outils (lab jetable) :

```bash
docker exec "$NODE" apt-get update && docker exec "$NODE" apt-get install -y apparmor-utils
docker exec "$NODE" apparmor_parser -r /etc/apparmor.d/cks-deny-write
```

Créez un Pod avec le profil `Localhost` (API stable sur les versions récentes ; sur Kubernetes plus ancien, utilisez l'annotation `container.apparmor.security.beta.kubernetes.io/app: localhost/cks-deny-write`) :

```bash
kubectl apply -f - <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: apparmor-pod
  namespace: system-lab
spec:
  securityContext:
    appArmorProfile:
      type: Localhost
      localhostProfile: cks-deny-write
  containers:
  - name: app
    image: busybox:1.36
    command: ["sh", "-c", "sleep 3600"]
EOF
kubectl -n system-lab wait --for=condition=Ready pod/apparmor-pod --timeout=90s
kubectl -n system-lab get pod apparmor-pod -o jsonpath='{.spec.securityContext.appArmorProfile}{"\n"}'
kubectl -n system-lab exec apparmor-pod -- sh -c 'touch /tmp/blocked && echo tmp-writable || echo tmp-denied; touch /dev/shm/ok && echo shm-writable'
docker exec "$NODE" dmesg | grep -i apparmor | tail -10
```

Attendu : `tmp-denied` et `shm-writable`. Un Pod qui ne démarre pas avec `AppArmor` indique souvent un profil absent sur le nœud : vérifiez `aa-status` et le nom du profil. Si AppArmor n'est pas disponible dans kind, rendez le profil, la commande `apparmor_parser`, l'attente `aa-status`, la référence dans le Pod et la vérification `dmesg` dans votre compte rendu, sans inventer de résultat d'exécution.

### Étape 7 — Analyse statique avec kubesec et kube-linter

Installez les outils si nécessaire (Go requis pour `go install` ; sinon utilisez les binaires de release dans votre `PATH`) :

```bash
kubesec version 2>/dev/null || go install github.com/controlplaneio/kubesec/v2/cmd/kubesec@latest
kube-linter version 2>/dev/null || go install golang.stackrox.io/kube-linter/cmd/kube-linter@latest
export PATH="$PATH:$(go env GOPATH 2>/dev/null)/bin"
```

Écrivez un manifeste volontairement mauvais :

```bash
cat > /tmp/bad-pod.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: bad
  namespace: system-lab
spec:
  hostNetwork: true
  hostPID: true
  containers:
  - name: app
    image: nginx:latest
    securityContext:
      privileged: true
      runAsUser: 0
      allowPrivilegeEscalation: true
    volumeMounts:
    - name: host
      mountPath: /host
  volumes:
  - name: host
    hostPath:
      path: /
      type: Directory
EOF
kube-linter lint /tmp/bad-pod.yaml || true
kubesec scan /tmp/bad-pod.yaml || true
kubectl -n system-lab apply --dry-run=server -f /tmp/bad-pod.yaml || true
```

Relevez les problèmes : `:latest`, `privileged`, `hostNetwork`, `hostPID`, `hostPath`, UID 0, absence de limites, `allowPrivilegeEscalation: true`. Réécrivez un manifeste corrigé et relancez les outils :

```bash
cat > /tmp/good-pod.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: good
  namespace: system-lab
  labels:
    app: good
spec:
  automountServiceAccountToken: false
  securityContext:
    runAsNonRoot: true
    runAsUser: 10001
    runAsGroup: 10001
    fsGroup: 10001
    seccompProfile:
      type: RuntimeDefault
  containers:
  - name: app
    image: nginxinc/nginx-unprivileged@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef
    ports:
    - containerPort: 8080
    securityContext:
      allowPrivilegeEscalation: false
      readOnlyRootFilesystem: true
      capabilities:
        drop: ["ALL"]
    resources:
      requests: { cpu: "50m", memory: "64Mi" }
      limits: { cpu: "250m", memory: "128Mi" }
    volumeMounts:
    - name: tmp
      mountPath: /tmp
    - name: cache
      mountPath: /var/cache/nginx
    - name: run
      mountPath: /var/run
  volumes:
  - name: tmp
    emptyDir: {}
  - name: cache
    emptyDir: {}
  - name: run
    emptyDir: {}
EOF
kube-linter lint /tmp/good-pod.yaml || true
kubesec scan /tmp/good-pod.yaml || true
```

> **Digest**
> Le digest du manifeste corrigé est un exemple : remplacez-le par le digest réel de l'image (`docker buildx imagetools inspect nginxinc/nginx-unprivileged:1.27-alpine` ou `skopeo inspect docker://...`). Un manifeste avec un digest factice ne se déploiera pas ; pour un test de lint uniquement, vous pouvez conserver un tag, mais la version finale doit être épinglée par digest.

Le score `kubesec` doit augmenter et `kube-linter` ne doit plus signaler de règle critique. Un outil statique ne remplace ni PSS, ni l'admission, ni la vérification à l'exécution.

### Nettoyage

```bash
kubectl delete ns system-lab --ignore-not-found
# Supprimer le profil AppArmor du nœud si vous l'avez chargé :
# docker exec "$NODE" rm -f /etc/apparmor.d/cks-deny-write
# docker exec "$NODE" apparmor_parser -R /etc/apparmor.d/cks-deny-write
```

### Critères de réussite

- [ ] Les ports sensibles du nœud et du kubelet sont identifiés ou fermés.
- [ ] Un Pod ne peut pas joindre les métadonnées cloud et le DNS fonctionne toujours.
- [ ] Un Pod durci a `runAsNonRoot`, seccomp, capabilities drop et racine read-only.
- [ ] Vous savez expliquer l'effet de `privileged`, `hostPID`, `hostNetwork` et `hostPath`.
- [ ] Un manifeste mauvais est détecté par un outil statique et corrigé.

## 3.7 Quiz

1. Pourquoi monter `containerd.sock` ou `docker.sock` dans un Pod est-il dangereux ?
2. Quels ports du nœud doivent être particulièrement protégés sur un cluster Kubernetes ?
3. Quelle différence entre `seccompProfile: RuntimeDefault` et `Localhost` ?
4. Pourquoi `readOnlyRootFilesystem: true` casse-t-il parfois une application, et comment y remédier ?
5. Pourquoi `privileged: true` annule-t-il une grande partie du durcissement ?
6. Comment un Pod peut-il obtenir des credentials cloud via les métadonnées, et comment l'empêcher ?
7. Pourquoi un profil AppArmor `Localhost` peut-il échouer seulement sur certains nœuds ?

<details>
<summary>Réponses</summary>

1. Le socket du runtime permet de créer des conteneurs, monter des volumes de l'hôte, lancer des conteneurs privilégiés : c'est un accès équivalent à root sur le nœud, donc une évasion triviale.
2. kubelet 10250 (et 10255 s'il est encore ouvert), kube-apiserver 6443, etcd 2379/2380, SSH 22, ports des composants CNI et des LoadBalancer/NodePort, ainsi que tout port `hostNetwork`.
3. `RuntimeDefault` utilise le profil par défaut fourni par le runtime (le plus portable et recommandé). `Localhost` référence un profil JSON/AppArmor chargé sur le nœud, qui doit exister sur chaque nœud susceptible d'accueillir le Pod.
4. L'application tente d'écrire dans ses couches (fichiers temporaires, logs, cache). Il faut monter des volumes `emptyDir` inscriptibles sur les chemins nécessaires et adapter la configuration de l'application.
5. Il désactive les capabilities, le filtrage seccomp/AppArmor et les isolations de devices ; le conteneur peut accéder aux périphériques et aux ressources de l'hôte. À interdire sauf exception documentée.
6. En appelant `http://169.254.169.254` depuis le Pod, il obtient l'identité du nœud (si IMDSv1 ou hop limit non restreint). Contre-mesures : IMDSv2 avec hop limit 1, blocage réseau des métadonnées, NetworkPolicy, ne pas donner ce besoin aux Pods, utiliser IRSA/Workload Identity.
7. Le profil `Localhost` doit être chargé sur le nœud où le Pod est schedulé ; s'il n'existe que sur certains nœuds, le Pod échoue ailleurs. Déployez-le sur tous les nœuds ou utilisez `RuntimeDefault`.
</details>

# Module 4 — Minimiser les vulnérabilités des microservices

**Durée** : 7 h · **Objectif** : sécuriser les charges elles-mêmes : Pod Security Standards, secrets, isolation multi-tenant, runtimes sandboxés et chiffrement Pod-à-Pod.
**Prérequis** : modules 1 à 3.

## 4.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> **Ce qu'il faut déjà maîtriser** : modules 1 à 3, Pod/Deployment/Service, NetworkPolicy, PSS, `securityContext`, notions de TLS/mTLS et de stockage Kubernetes (Secret, volume, CSI). Savoir lire un manifeste et un événement `kubectl describe`.
>
> | Terme | Définition précise | Piège / confusion fréquente |
> |---|---|---|
> | **PSS / PSA** | Pod Security Standards (règles) et Admission (mode `enforce`/`audit`/`warn` par namespace) | Un namespace sans labels PSA reste en `Privileged` implicite |
> | **Admission policy (Kyverno, OPA/Gatekeeper, VAP)** | Règles qui valident ou modifient les ressources à l'écriture | Un webhook `failurePolicy: Ignore` peut laisser passer si le contrôleur est indisponible |
> | **Secret Kubernetes** | Objet base64, non chiffré par défaut côté etcd | Base64 n'est pas du chiffrement ; tout lecteur de Secret ou d'etcd le voit |
> | **Chiffrement au repos / KMS** | Chiffrement des Secrets dans etcd, idéalement avec clé externe KMS | Rotation et ré-encryptage des objets existants sont souvent oubliés |
> | **External Secrets / CSI Secret Store** | Synchronisation ou montage de secrets depuis un coffre externe (Vault, cloud KMS) | Un secret synchronisé dans un Secret Kubernetes reste lisible dans etcd |
> | **Isolation des charges** | Cloisonnement par namespace, nœuds, sandbox runtime (gVisor, Kata), politiques réseau | Namespace seul = isolation logique, pas une frontière de sécurité forte |
> | **mTLS / service mesh** | Chiffrement et authentification mutuelle entre services, souvent via sidecar ou ambient | Le mesh ne protège que le trafic qui passe par lui ; le trafic hors mesh contourne |
> | **AuthZ L7 (AuthorizationPolicy)** | Règles d'accès par identité de charge, méthode, chemin, en-tête | mTLS seul chiffre et authentifie, mais n'interdit pas un service A d'appeler B |
> | **Chiffrement Pod-à-Pod** | WireGuard/IPsec au niveau nœud ou maillage applicatif | Le chiffrement de nœud ne couvre pas l'identité de charge ; vérifiez intra-nœud vs inter-nœuds |
> | **Workload durci** | `runAsNonRoot`, rootfs lecture seule, capabilities minimales, seccomp/AppArmor, image signée | Un Deployment durci peut monter un Secret exposant toute l'application |
> | **Compromission de charge** | Attaquant dans un Pod : accès aux secrets, token SA, réseau, volumes, socket runtime | La rotation des identités et l'isolement réseau réduisent la propagation |
> | **Événements / audit** | `kubectl get events`, journal d'audit API, logs runtime | Les événements sont éphémères ; ne comptez pas sur eux seuls pour l'investigation |
>
> **Analogie de départ** : un Pod est un locataire avec un badge (ServiceAccount) et des clés (secrets). PSS fixe le règlement du bâtiment ; l'admission est le gardien qui vérifie le bail ; NetworkPolicy et mTLS contrôlent les portes entre appartements ; le KMS est le coffre central ; le sandbox runtime est un sas de sécurité.
>
> **Méthode** : partir d'un Pod compromis et énumérer ce qu'il peut lire (secrets, volumes, token), ce qu'il peut joindre (réseau, API, métadonnées cloud), ce qu'il peut exécuter (capabilities, rootfs, runtime). Chaque réponse indique un contrôle à vérifier dans les sections 4.1 à 4.5.

Sécuriser les microservices, c'est d'abord borner le **rayon d'impact** d'une compromission. Un Pod compromis peut tenter de lire des secrets, d'atteindre l'API Kubernetes, de parler à d'autres services ou de fuir vers Internet. Les **Pod Security Standards** et l'admission réduisent les privilèges et les montages dangereux ; les NetworkPolicy limitent les flux ; les ServiceAccounts et RBAC limitent ce que le Pod peut faire sur l'API ; et l'isolation multi-tenant (namespaces, politiques, runtimes sandbox) empêche un voisin de lire ou d'écraser les données d'un autre.

Les **secrets** sont un point particulier : un secret Kubernetes est stocké dans etcd, monté dans le Pod et souvent visible de tout processus du conteneur. Il faut limiter les droits `get secrets`, chiffrer etcd, utiliser des gestionnaires externes (Vault, secrets cloud) avec des identités de charge de travail, faire tourner les identifiants et éviter de les mettre dans des variables d'environnement ou des images. Les volumes `emptyDir` en mémoire et les secrets montés doivent être nettoyés à la fin de vie du Pod.

Le **chiffrement Pod-à-Pod** et le **service mesh** (mTLS, politiques L7, identité SPIFFE) protègent le transport et permettent des autorisations par identité, mais ils ne remplacent pas une application correctement authentifiée et autorisée. Le module montre comment combiner ces contrôles, comment les tester par des scénarios d'attaque (vol de jeton, accès inter-namespace, montage de secret, évasion) et comment mesurer le blast radius réel plutôt que de cocher une liste de fonctionnalités.

## 4.1 Pod Security Standards en profondeur

Les PSS définissent ce qu'un Pod peut faire. Ils sont appliqués par **Pod Security Admission** (PSA), un admission controller intégré, via des labels de namespace. `privileged` n'impose rien ; `baseline` interdit les privilèges dangereux ; `restricted` exige les meilleures pratiques de durcissement.

PSA est un contrôleur d'admission **validating** intégré à l'apiserver : il évalue le Pod au moment de sa création ou de sa mise à jour, avant son écriture dans etcd, et ne modifie rien. C'est une différence importante avec Kyverno ou les webhooks mutating : PSA ne peut pas corriger un `securityContext` manquant, il refuse ou signale le Pod tel qu'il a été soumis. Il évalue le Pod final, après mutation par les autres admission controllers, mais avant que kubelet ne le voie ; un contrôleur comme un Deployment crée un ReplicaSet qui crée un Pod, et c'est ce Pod-là qui est évalué. Un objet `Deployment` ou `DaemonSet` peut donc être accepté alors que les Pods qu'il engendre sont refusés : le contrôleur réessaiera en boucle et les événements du ReplicaSet ou du DaemonSet montreront les erreurs PSA. Les labels de namespace sont lus au moment de l'admission ; changer un label `enforce` ne réécrit pas les Pods existants, il faut les recréer pour qu'ils soient évalués avec le nouveau profil. De même, `*-version: latest` suit la version de l'apiserver et peut changer de comportement lors d'une mise à jour ; pour un cluster stable, épinglez la version du profil et testez la montée.

PSA couvre un ensemble précis de champs (privilèges, hôtes, volumes, utilisateurs, seccomp, AppArmor/SELinux, capabilities) mais ne vérifie pas les limites de ressources, la provenance des images, la signature, les NetworkPolicies ou les secrets. Un Pod `restricted` peut parfaitement utiliser une image `:latest` vulnérable ou monter un Secret trop permissif. C'est pourquoi PSA se combine avec d'autres contrôles : quotas et LimitRange pour les ressources, politiques d'admission pour les images et les registres, NetworkPolicy pour le réseau, RBAC pour les secrets. Les exemptions PSA se configurent dans `AdmissionConfiguration` passé à l'apiserver (`--admission-control-config-file`) et peuvent cibler des namespaces, des utilisateurs ou des groupes ; elles sont utiles pour les composants système, mais elles doivent être revues et documentées, car une exemption trop large recrée un trou. Enfin, les messages PSA indiquent le champ fautif et le nom du conteneur ; lisez-les avant de modifier le label du namespace. Si un DaemonSet système échoue, créez un namespace dédié avec un profil adapté plutôt que de passer tout le namespace applicatif en `privileged`.

### Ce que `baseline` interdit

- `privileged: true`, `hostNetwork`, `hostPID`, `hostIPC`, `hostPort` (selon profil), `hostPath` (types autorisés limités), `procMount: Unmasked` ;
- `allowPrivilegeEscalation: true` (non exigé en baseline mais interdit en restricted) ;
- ajout de capabilities au-delà de la liste autorisée (`AUDIT_WRITE`, `CHOWN`, `DAC_OVERRIDE`, `FOWNER`, `FSETID`, `KILL`, `MKNOD`, `NET_BIND_SERVICE`, `SETFCAP`, `SETGID`, `SETUID`, `SYS_CHROOT`) ;
- `seccompProfile` `Unconfined` ; profils AppArmor/SELinux trop permissifs ;
- volumes non autorisés (`hostPath`, `nfs`, `iscsi`, `flexVolume`, etc. ; `configMap`, `secret`, `emptyDir`, `downwardAPI`, `projected`, `persistentVolumeClaim`, `ephemeral` sont autorisés selon le profil) ;
- `runAsUser: 0` n'est pas interdit par baseline mais l'est par restricted.

### Ce que `restricted` exige

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: restricted-app
spec:
  securityContext:
    runAsNonRoot: true
    seccompProfile:
      type: RuntimeDefault
  containers:
  - name: app
    image: registry.example/app@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef
    securityContext:
      allowPrivilegeEscalation: false
      capabilities:
        drop: ["ALL"]
      runAsNonRoot: true
      seccompProfile:
        type: RuntimeDefault
    resources:
      requests: { cpu: "100m", memory: "128Mi" }
      limits: { cpu: "500m", memory: "256Mi" }
```

En restricted, il faut notamment : `runAsNonRoot` au niveau Pod ou conteneur, `allowPrivilegeEscalation: false`, `capabilities.drop` incluant `ALL`, `seccompProfile` `RuntimeDefault` ou `Localhost`, `runAsUser` non nul (ou image non-root), volumes autorisés uniquement, `hostNetwork/PID/IPC/Ports` interdits. Les `resources` ne sont pas imposées par PSS mais par les bonnes pratiques et les politiques d'admission.

### Appliquer par namespace

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: tenant-a
  labels:
    pod-security.kubernetes.io/enforce: restricted
    pod-security.kubernetes.io/enforce-version: latest
    pod-security.kubernetes.io/audit: restricted
    pod-security.kubernetes.io/audit-version: latest
    pod-security.kubernetes.io/warn: restricted
    pod-security.kubernetes.io/warn-version: latest
```

- `enforce` : refuse les Pods non conformes ; `audit` : autorise mais enregistre ; `warn` : renvoie un avertissement.
- `*-version: latest` suit la version de Kubernetes ; pour une stabilité, épinglez la version (par ex. `v1.37`) et mettez à jour consciemment.
- Les exemptions se configurent dans les flags de l'apiserver (`--admission-control-config-file`), pour des namespaces ou des utilisateurs précis ; ne les ouvrez pas largement.
- Les politiques s'appliquent à la création/mise à jour des Pods ; les contrôleurs qui créent des Pods (DaemonSets, Jobs) doivent être conformes eux aussi.

```bash
kubectl label ns app pod-security.kubernetes.io/enforce=restricted --overwrite
kubectl get ns app --show-labels
# Simuler avec dry-run (selon support)
kubectl apply --dry-run=server -f pod.yaml
# Lire les événements et les messages
kubectl -n app get events --sort-by=.lastTimestamp | tail
```

> **À l'examen**
> Les messages PSA sont précis : `violates PodSecurity "restricted:latest": allowPrivilegeEscalation != false (container "x" must set securityContext.allowPrivilegeEscalation=false)`. Corrigez le champ visé. Si un Pod système doit être privilégié, ne dégradez pas tout le namespace : isolez-le dans un namespace dédié et justifiez l'exemption.

## 4.2 Secrets : protection de bout en bout

Un Secret Kubernetes est un objet base64 ; sans chiffrement etcd, il est en clair dans le stockage. Protégez :

Le base64 n'est pas du chiffrement : c'est un encodage réversible, et quiconque peut lire l'objet dans etcd, le manifeste YAML ou la sortie de `kubectl get secret -o yaml` obtient la valeur. Le risque principal n'est donc pas le transport TLS, mais **qui peut lire l'objet** et **où il est stocké**. Un accès RBAC à `get secrets` dans un namespace, un snapshot etcd non chiffré, un manifeste committé par erreur, une variable d'environnement affichée par une page de diagnostic ou un processus qui fuit son environnement sont autant de chemins d'exposition. Le chiffrement au repos d'etcd protège les fichiers de stockage et les sauvegardes volées, mais pas un utilisateur autorisé à lire un Secret via l'API, ni kubelet lorsque le Secret est monté dans le Pod. Il faut donc penser la protection en couches : chiffrement de etcd avec une clé gérée par KMS ou un fournisseur externe, clé de chiffrement elle-même protégée et rotée, RBAC restrictif avec `resourceNames` quand le verbe le permet, et réduction du nombre de Secrets et de leur durée de vie.

Le mécanisme d'enveloppe mérite d'être connu. L'`EncryptionConfiguration` de l'apiserver déclare un `provider` (par exemple `aescbc`, `aesgcm`, `kms`) et une liste de clés ordonnées : la première sert à chiffrer les nouvelles écritures, les suivantes restent capables de déchiffrer les anciennes. Une rotation consiste à ajouter une nouvelle clé en tête, à relire et réécrire les Secrets (ou à laisser l'apiserver les réécrire lors des mises à jour), puis à retirer l'ancienne clé après vérification. Avec KMS, l'apiserver ne détient pas la clé de chiffrement en clair : il l'enveloppe auprès d'un service externe, ce qui ajoute une dépendance de disponibilité au démarrage et à la rotation. Testez toujours que l'apiserver redémarre avec la configuration d'encryption et que les Secrets existants restent lisibles ; une erreur de clé peut rendre les Secrets illisibles, ce qui est pire qu'une fuite.

Côté Pod, un volume Secret est monté en lecture seule sous forme de fichiers ; les variables d'environnement exposent la valeur à tous les processus du conteneur, aux outils de diagnostic et parfois aux logs de crash, alors que les fichiers ont des permissions que vous pouvez restreindre (`defaultMode`) et ne sont pas visibles dans l'environnement du processus. Le volume est mis à jour par kubelet quand le Secret change, mais un `subPath` fige le fichier au démarrage ; l'application doit relire le fichier pour bénéficier de la rotation. Un Secret `immutable: true` ne peut plus être modifié : c'est une protection contre les altérations silencieuses et une réduction de charge pour kubelet, mais la rotation impose de créer un nouveau Secret et de redéployer les Pods. Pour les identités de charge, préférez les jetons projetés à durée courte ou l'identité de workload cloud à un Secret durable ; pour les mots de passe de base de données, envisagez des secrets dynamiques (Vault) plutôt qu'un mot de passe statique partagé. Ne stockez jamais un Secret dans Git, même dans un dépôt privé, et si cela arrive, considérez-le comme compromis immédiatement : le retirer du dernier commit ne l'efface ni de l'historique, ni des caches, ni des clones.

1. **Au repos** : `EncryptionConfiguration` de l'apiserver (AES-CBC/GCM ou KMS), clé protégée, sauvegardes etcd chiffrées, rotation des clés.
2. **En transit** : TLS vers l'apiserver, kubelet ; ne désactivez pas la vérification.
3. **Accès** : RBAC minimal (`get` sur un Secret nommé, éviter `list`/`watch`), `resourceNames` quand c'est possible, namespaces séparés.
4. **Utilisation** : volumes montés plutôt que variables d'environnement ; `defaultMode` restrictif (0440), `runAsNonRoot`, éviter les logs ; ne pas exposer les secrets dans les arguments de commande, les annotations, les ConfigMaps ou les images.
5. **Cycle de vie** : rotation, révocation, Secrets immutables pour éviter les modifications silencieuses, externalisation (Vault, External Secrets Operator, CSI Secrets Store), éviter les secrets statiques de longue durée.
6. **Sauvegardes** : les snapshots etcd contiennent les Secrets ; stockez-les chiffrés et avec accès restreint.

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: db
  namespace: app
type: Opaque
immutable: true
stringData:
  password: "lab-only-password"
---
apiVersion: v1
kind: Pod
metadata:
  name: db-client
spec:
  automountServiceAccountToken: false
  securityContext:
    runAsNonRoot: true
    fsGroup: 10001
  containers:
  - name: client
    image: registry.example/client@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef
    securityContext:
      allowPrivilegeEscalation: false
      readOnlyRootFilesystem: true
      capabilities: { drop: ["ALL"] }
    volumeMounts:
    - name: secret
      mountPath: /run/secrets/db
      readOnly: true
  volumes:
  - name: secret
    secret:
      secretName: db
      defaultMode: 0440
```

Vérifications utiles :

```bash
kubectl -n app get secret db -o jsonpath='{.immutable}{"\n"}'
kubectl -n app get pod db-client -o yaml | grep -A8 volumeMounts
kubectl auth can-i get secrets -n app --as=system:serviceaccount:app:default
# Vérifier qu'un secret n'apparaît pas dans les logs/args
kubectl -n app describe pod db-client | grep -iE 'password|token' && echo "à vérifier"
```

> **Piège**
> `stringData` est fusionné dans `data` ; une fois créé, le Secret ne montre plus `stringData`. `immutable: true` empêche toute mise à jour : pour changer un Secret, il faut le supprimer et le recréer (ou créer un nouveau nom et basculer les Pods). Pensez au déploiement et à la rotation.

## 4.3 Isolation des charges

### Multi-tenant

- **Namespaces** : frontière logique, pas de sécurité physique. RBAC par namespace, quotas, NetworkPolicy, Pod Security, secrets séparés.
- **Ressources cluster-scoped** : Nodes, CRD, StorageClasses, PersistentVolumes, ClusterRoles, webhooks ne sont pas isolés par namespace. Un tenant ne doit pas pouvoir créer de CRD ou de ClusterRole.
- **Admission** : politiques qui imposent namespace, registre, sécurité, labels, et interdisent les ressources cluster-scoped aux tenants.
- **Nœuds** : dédier des pools de nœuds aux tenants sensibles (taints/tolerations, node affinity) ; les charges de tenants non fiables ne partagent pas le noyau avec des charges sensibles.
- **Réseau** : deny par défaut entre namespaces, DNS limité, blocage des métadonnées, contrôle des sorties.

L'isolation multi-tenant n'est jamais garantie par une seule fonctionnalité. Un namespace Kubernetes est une frontière logique pour les noms d'objets et RBAC, pas une frontière de sécurité du noyau : deux Pods de deux tenants sur le même nœud partagent le noyau, les capabilities du runtime, les interfaces réseau de l'hôte et souvent le stockage local. Si l'un des tenants peut créer un Pod privilégié, monter un `hostPath`, utiliser le socket du runtime ou exploiter une faille du noyau, il peut atteindre l'hôte et donc les Pods de l'autre tenant. Les contrôles doivent donc être combinés : RBAC et admission pour empêcher les objets dangereux, Pod Security pour le `securityContext`, NetworkPolicy pour le réseau, quotas pour les ressources, et éventuellement un pool de nœuds dédié ou un runtime sandboxé pour les charges les plus exposées. Une ressource cluster-scoped comme une `StorageClass`, un `CRD`, un `ValidatingWebhookConfiguration` ou un `ClusterRole` échappe au namespace : un tenant qui peut en créer ou en modifier une peut affecter tous les autres. Vérifiez donc que les tenants n'ont pas ces droits, et que les contrôleurs qui créent ces objets sont réservés à l'équipe plateforme.

Les `ResourceQuota` limitent la consommation agrégée d'un namespace, `LimitRange` fournit des valeurs par défaut et des bornes par conteneur, et `PodDisruptionBudget` protège la disponibilité lors des drains. Ils ne sont pas des contrôles de sécurité au sens strict, mais un tenant qui peut créer des milliers de Pods ou consommer toute la mémoire d'un nœud peut provoquer un déni de service sur les autres. Les taints et tolérances, l'affinité de nœud et les pools dédiés permettent de séparer physiquement les charges sensibles des charges non fiables ; ils ajoutent de la complexité et des coûts, à réserver aux cas où l'isolation logique ne suffit pas.

### Runtimes sandboxés

Un conteneur standard partage le noyau de l'hôte ; une évasion du noyau ou un mauvais usage des privilèges peut atteindre l'hôte. Les runtimes sandboxés (gVisor, Kata Containers) ajoutent une frontière :

- **gVisor** : implémentation en espace utilisateur de l'interface système (Sentry), compatible avec de nombreuses applications mais pas toutes (appels système particuliers, performances, périphériques).
- **Kata Containers** : chaque Pod (ou conteneur) dans une micro-VM ; isolation forte, coût mémoire/démarrage, support des devices et du réseau spécifique.

On les expose via `RuntimeClass` :

```yaml
apiVersion: node.k8s.io/v1
kind: RuntimeClass
metadata:
  name: gvisor
handler: runsc
---
apiVersion: v1
kind: Pod
metadata:
  name: untrusted
spec:
  runtimeClassName: gvisor
  containers:
  - name: app
    image: registry.example/app@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef
```

```bash
kubectl get runtimeclasses
kubectl get pod untrusted -o jsonpath='{.spec.runtimeClassName}{"\n"}'
kubectl describe pod untrusted | grep -i runtime
```

Si le RuntimeClass n'existe pas ou si le handler n'est pas installé sur le nœud, le Pod reste en échec. Vérifiez `describe`, les événements et les logs du runtime. Un Pod `privileged` ou avec des devices spéciaux peut ne pas fonctionner sous gVisor : c'est souvent voulu du point de vue sécurité.

## 4.4 Chiffrement Pod-à-Pod

Le curriculum cite Cilium et Istio. Deux niveaux :

| Niveau | Exemple | Protège | Ne protège pas |
|---|---|---|---|
| **Nœud** | Cilium `encryption.type: wireguard`/`ipsec`, Calico WireGuard/IPsec, Antrea IPsec | Paquets entre nœuds | Intra-nœud, identité applicative, autorisation |
| **Charge** | Istio mTLS, Linkerd mTLS, Cilium mTLS | Contenu de bout en bout + identité | Autorisation si mal configurée, trafic hors maillage |

Ces deux niveaux répondent à des menaces différentes. Le chiffrement de nœud crée un tunnel entre les nœuds (WireGuard, IPsec) : un attaquant qui capture le trafic sur le réseau physique voit des paquets chiffrés et ne peut pas lire les données applicatives ni les en-têtes L4/L7. En revanche, sur le même nœud, les Pods communiquent souvent via le bridge ou le datapath local sans traverser le tunnel ; un Pod compromis peut donc lire le trafic d'un autre Pod du même nœud s'il arrive à capturer des paquets (par exemple avec `NET_RAW` ou une faille du noyau), et le chiffrement de nœud n'apporte aucune identité applicative : il ne sait pas que le client est `front` et le serveur `api`. Le mTLS de maillage chiffre le trafic entre les charges, authentifie chaque côté avec un certificat portant une identité (souvent SPIFFE) et permet des politiques d'autorisation par service ; il couvre aussi le trafic intra-nœud, mais seulement pour les charges qui participent au maillage et pour les ports/protocoles pris en charge. Un Pod hors maillage, un client qui ne présente pas de certificat, une sonde ou un accès direct à une IP de Pod peuvent contourner le mTLS. Enfin, le chiffrement protège la confidentialité et l'authentification, pas la disponibilité : il ne remplace ni NetworkPolicy, ni RBAC, ni une politique d'admission.

Pour Cilium, le mode de chiffrement se configure dans `cilium-config` ou les valeurs Helm (`encryption.enabled`, `encryption.type`), et l'agent crée des interfaces WireGuard ou des états IPsec (`ip xfrm state`) sur les nœuds. Vérifiez le mode réellement actif, pas seulement le flag : une activation partielle, un nœud qui n'a pas rejoint le maillage ou une version de noyau sans support peuvent laisser du trafic en clair. Testez la connectivité après activation (la MTU diminue, les performances CPU changent) et capturez sur l'interface physique pour vérifier que le trafic entre nœuds est bien chiffré. Pour Istio, `PeerAuthentication` en mode `STRICT` impose mTLS aux récepteurs du namespace ; commencez par `PERMISSIVE` pendant la migration pour accepter le trafic en clair et le trafic mTLS, puis durcissez quand tous les clients sont dans le maillage. Les ports `excludeInboundPorts` permettent d'exempter les sondes ou les ports de métriques ; chaque exemption est une exception à documenter. Vérifiez les certificats et l'identité avec `istioctl` ou les logs Envoy, et n'oubliez pas que le plan de contrôle Istio (istiod) et les proxies sont eux-mêmes des composants sensibles à sécuriser et à mettre à jour.

### Cilium

```bash
kubectl -n kube-system exec ds/cilium -- cilium status | grep -i encryption
kubectl -n kube-system get cm cilium-config -o yaml | grep -iE 'encrypt|wireguard|ipsec|auth'
sudo wg show
sudo ip xfrm state | head
```

Vérifiez la connectivité Pod-à-Pod après activation, la MTU (réduite), les performances CPU, et que les captures sur le réseau physique sont bien chiffrées. Cluster Mesh peut nécessiter une configuration de chiffrement dédiée entre clusters.

### Istio

Istio fournit mTLS automatique via sidecar ou ambient (ztunnel, selon version). Activez le mode `STRICT` avec `PeerAuthentication` dans le namespace, puis vérifiez le certificat/identité avec `istioctl` ou les logs Envoy.

```yaml
apiVersion: security.istio.io/v1
kind: PeerAuthentication
metadata:
  name: default
  namespace: app
spec:
  mtls:
    mode: STRICT
```

```bash
kubectl get peerauthentications -A
kubectl -n app get pods -o yaml | grep -iE 'sidecar|proxy'
# Selon installation
istioctl proxy-config secret deploy/web.app 2>/dev/null | head
kubectl -n app exec deploy/web -c istio-proxy -- ls /etc/certs 2>/dev/null
```

> **Piège**
> mTLS `STRICT` casse les clients qui ne sont pas dans le maillage ou qui ne présentent pas de certificat (sondes, Jobs hors maillage, Ingress). Utilisez `PERMISSIVE` pendant la migration, ajoutez les ports `excludeInboundPorts` nécessaires, et vérifiez les logs du proxy avant de généraliser `STRICT`.

## 4.5 Durcir les workloads

Un workload durci n'est pas seulement un Pod avec `runAsNonRoot` : c'est un ensemble de décisions cohérentes sur l'identité, les fichiers, les ressources, le réseau et le cycle de vie. L'objectif est de limiter ce qu'une application compromise peut faire et ce qu'elle peut révéler. Une application qui n'a pas besoin d'API Kubernetes ne doit pas porter de jeton ; une application qui écrit uniquement dans `/tmp` ne doit pas avoir un rootfs inscriptible ; une application qui expose un port interne ne doit pas être joignable depuis tous les namespaces ; une application qui consomme de la mémoire ne doit pas pouvoir évincer ses voisines. Les contrôles se renforcent mutuellement : un rootfs en lecture seule n'empêche pas une évasion, mais il complique la persistance par dépôt de binaire ; un `seccompProfile` `RuntimeDefault` réduit les appels dangereux, mais ne filtre pas les accès fichiers ; une NetworkPolicy limite la latéralisation, mais ne protège pas un Pod qui utilise `hostNetwork`.

Les limites de ressources (`requests` et `limits`) et les quotas sont aussi des contrôles de sécurité : sans eux, un Pod peut consommer toute la mémoire ou le CPU d'un nœud, provoquer des évictions en cascade, ou masquer une compromission par un déni de service. `LimitRange` donne des valeurs par défaut aux conteneurs qui n'en déclarent pas, `ResourceQuota` borne le total d'un namespace, et les sondes (`liveness`, `readiness`, `startup`) permettent à kubelet de redémarrer un conteneur bloqué ou de l'écarter du Service. Attention : une sonde qui exécute `curl` ou `sh` dans le conteneur ajoute des processus et parfois des binaires nécessaires dans l'image minimale ; préférez une sonde applicative ou un endpoint dédié. Enfin, les images distantes doivent être épinglées par digest, non-root, sans shell si possible, et vérifiées par signature ; le module 5 traite cette chaîne. Le durcissement des workloads doit être appliqué par défaut dans les manifestes, contrôlé en CI par les scanners statiques, et imposé à l'exécution par Pod Security et les politiques d'admission. Un contrôle qui n'existe que dans une checklist n'est pas un contrôle.

- `securityContext` restrictive (voir ci-dessus), `readOnlyRootFilesystem`, pas de `hostPath`, pas de `privileged`.
- Images distantes épinglées par digest, non-root, sans shell si possible.
- `resources.requests/limits` pour éviter l'épuisement et les effets de bord ; `LimitRange` et `ResourceQuota` par namespace.
- `serviceAccountName` dédié et `automountServiceAccountToken: false`.
- `terminationGracePeriodSeconds`, `PodDisruptionBudget`, sondes adaptées.
- Réseau : NetworkPolicy deny par défaut, egress limité, chiffrement.
- Admission : refuser les `:latest` non signés, les privilèges, les registres non approuvés, les namespaces système non conformes.

## 4.6 TP 4 — Charges compromises et isolation

**Objectif** : appliquer PSS, étanchéifier un namespace et chiffrer les échanges.
**Durée** : 2 h 30. **Lab** : cluster kind avec Calico (NetworkPolicy), `kubectl`, `curl`, `base64`, `docker`. Cilium/WireGuard et Istio sont optionnels ; gVisor/Kata sont optionnels.

### Préparation

Créez les deux tenants et vérifiez le contexte :

```bash
kubectl config current-context
kubectl create ns tenant-a
kubectl create ns tenant-b
kubectl get ns tenant-a tenant-b --show-labels
```

Déployez dans chaque namespace un serveur `server` et un client utilisant `curl` :

```bash
for ns in tenant-a tenant-b; do
  kubectl -n "$ns" create deployment server --image=nginx:1.27 --replicas=1
  kubectl -n "$ns" expose deployment server --name=server --port=80 --target-port=80
  kubectl -n "$ns" rollout status deployment/server --timeout=120s
done
kubectl -n tenant-a run client-a --image=curlimages/curl:8.10.1 \
  --labels=app=client-a --command -- sleep 3600
kubectl -n tenant-b run client-b --image=curlimages/curl:8.10.1 \
  --labels=app=client-b --command -- sleep 3600
kubectl -n tenant-a wait --for=condition=Ready pod/client-a --timeout=90s
kubectl -n tenant-b wait --for=condition=Ready pod/client-b --timeout=90s
```

### Étape 1 — Prouver la communication initiale entre tenants

Avant toute politique, vérifiez que les clients peuvent joindre les deux Services (le DNS et le trafic sont ouverts) :

```bash
kubectl -n tenant-a exec client-a -- curl -sS --max-time 3 -o /dev/null \
  -w 'A->server-a HTTP %{http_code}\n' http://server.tenant-a.svc.cluster.local/
kubectl -n tenant-a exec client-a -- curl -sS --max-time 3 -o /dev/null \
  -w 'A->server-b HTTP %{http_code}\n' http://server.tenant-b.svc.cluster.local/
kubectl -n tenant-b exec client-b -- curl -sS --max-time 3 -o /dev/null \
  -w 'B->server-a HTTP %{http_code}\n' http://server.tenant-a.svc.cluster.local/
kubectl -n tenant-b exec client-b -- curl -sS --max-time 3 -o /dev/null \
  -w 'B->server-b HTTP %{http_code}\n' http://server.tenant-b.svc.cluster.local/
```

Les quatre requêtes doivent renvoyer `200`. C'est le point de départ non isolé : chaque tenant peut lire le site de l'autre et résoudre ses noms.

### Étape 2 — Deny par défaut, DNS et isolation croisée

Appliquez un denied entrant et sortant dans chaque namespace, puis autorisez le DNS vers `kube-system` :

```bash
for ns in tenant-a tenant-b; do
  kubectl apply -f - <<EOF
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny
  namespace: ${ns}
spec:
  podSelector: {}
  policyTypes: ["Ingress", "Egress"]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-dns
  namespace: ${ns}
spec:
  podSelector: {}
  policyTypes: ["Egress"]
  egress:
  - to:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: kube-system
      podSelector:
        matchLabels:
          k8s-app: kube-dns
    ports:
    - protocol: UDP
      port: 53
    - protocol: TCP
      port: 53
EOF
done
```

Testez : le DNS doit marcher, mais les flux HTTP doivent échouer dans les quatre directions (y compris `A->server-a` et `B->server-b`, car aucun Ingress n'est encore autorisé) :

```bash
kubectl -n tenant-a exec client-a -- getent hosts server.tenant-a.svc.cluster.local
kubectl -n tenant-a exec client-a -- curl -sS --max-time 3 -o /dev/null \
  -w 'A->server-a HTTP %{http_code}\n' http://server.tenant-a.svc.cluster.local/ \
  || echo "A->server-a bloqué (attendu avant règle)"
kubectl -n tenant-b exec client-b -- curl -sS --max-time 3 -o /dev/null \
  -w 'B->server-a HTTP %{http_code}\n' http://server.tenant-a.svc.cluster.local/ \
  || echo "B->server-a bloqué (attendu)"
```

Autorisez uniquement le client de `tenant-a` vers le serveur de `tenant-a`. Comme le namespace a un deny egress par défaut, il faut deux règles : l'egress du client et l'Ingress du serveur :

```bash
kubectl apply -f - <<'EOF'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-client-a-to-server
  namespace: tenant-a
spec:
  podSelector:
    matchLabels:
      app: server
  policyTypes: ["Ingress"]
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app: client-a
    ports:
    - protocol: TCP
      port: 80
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-client-a-egress-server
  namespace: tenant-a
spec:
  podSelector:
    matchLabels:
      app: client-a
  policyTypes: ["Egress"]
  egress:
  - to:
    - podSelector:
        matchLabels:
          app: server
    ports:
    - protocol: TCP
      port: 80
EOF
```

Refaites les tests et vérifiez le sens inverse. Attendu : `A->server-a` en `200` (egress du client et Ingress du serveur autorisés), `client-b` échoue vers `server.tenant-a` (son egress est deny et l'Ingress de `tenant-a` n'accepte que `client-a`), et `client-a` vers `server.tenant-b` échoue aussi :

```bash
kubectl -n tenant-a exec client-a -- curl -sS --max-time 3 -o /dev/null \
  -w 'A->server-a HTTP %{http_code}\n' http://server.tenant-a.svc.cluster.local/
kubectl -n tenant-a exec client-a -- curl -sS --max-time 3 -o /dev/null \
  -w 'A->server-b HTTP %{http_code}\n' http://server.tenant-b.svc.cluster.local/ \
  || echo "A->server-b bloqué (attendu)"
kubectl -n tenant-b exec client-b -- curl -sS --max-time 3 -o /dev/null \
  -w 'B->server-a HTTP %{http_code}\n' http://server.tenant-a.svc.cluster.local/ \
  || echo "B->server-a bloqué (attendu)"
kubectl -n tenant-a get networkpolicy -o wide
kubectl -n tenant-b get networkpolicy -o wide
```

Pour prouver un refus d'Ingress indépendamment de l'egress, créez temporairement un client dans `tenant-b` autorisé à sortir, ou ajoutez une règle egress dans `tenant-b` vers `tenant-a` sur le port 80 : l'Ingress de `tenant-a` doit toujours refuser. N'oubliez pas le DNS : toute politique egress sans règle 53 casse la résolution.

### Étape 3 — Secret, RBAC minimal et immutabilité

Créez un Secret et un ServiceAccount avec un Role limité au Secret nommé :

```bash
kubectl -n tenant-a create secret generic db --from-literal=password='lab-only'
kubectl -n tenant-a create sa app-reader
kubectl -n tenant-a create role secret-reader --verb=get --resource=secrets --resource-name=db
kubectl -n tenant-a create rolebinding app-reader-secret \
  --role=secret-reader --serviceaccount=tenant-a:app-reader
AS=system:serviceaccount:tenant-a:app-reader
kubectl auth can-i get secret/db -n tenant-a --as="$AS"
kubectl auth can-i list secrets -n tenant-a --as="$AS"
```

Testez l'appel réel avec un jeton de courte durée depuis votre poste (le namespace `tenant-a` a un egress deny, donc le test depuis un Pod demanderait d'autoriser aussi l'accès à l'API) :

```bash
TOKEN=$(kubectl -n tenant-a create token app-reader --duration=15m)
APISERVER=$(kubectl config view --minify -o jsonpath='{.clusters[0].cluster.server}')
kubectl config view --raw --minify -o jsonpath='{.clusters[0].cluster.certificate-authority-data}' \
  | base64 -d > /tmp/kube-ca.crt
curl -sS --cacert /tmp/kube-ca.crt -o /tmp/secret.json -w 'HTTP %{http_code}\n' \
  -H "Authorization: Bearer $TOKEN" \
  "$APISERVER/api/v1/namespaces/tenant-a/secrets/db"
head -c 250 /tmp/secret.json; echo
kubectl -n tenant-a delete rolebinding app-reader-secret
curl -sS --cacert /tmp/kube-ca.crt -o /tmp/secret.json -w 'HTTP après retrait %{http_code}\n' \
  -H "Authorization: Bearer $TOKEN" \
  "$APISERVER/api/v1/namespaces/tenant-a/secrets/db"
```

Attendu : `200` avec le JSON du Secret, puis `403` après suppression du RoleBinding, avec le même jeton. Créez maintenant un Secret immuable et tentez une rotation :

```bash
kubectl apply -f - <<'EOF'
apiVersion: v1
kind: Secret
metadata:
  name: immutable-db
  namespace: tenant-a
immutable: true
stringData:
  password: initial
EOF
NEW=$(printf 'new' | base64)
kubectl -n tenant-a patch secret immutable-db --type=merge \
  -p "{\"data\":{\"password\":\"${NEW}\"}}" || echo "mise à jour refusée (attendu)"
kubectl -n tenant-a get secret immutable-db -o jsonpath='{.immutable}{"\n"}'
```

Pour faire tourner un Secret immutable, créez une nouvelle version (`immutable-db-v2`), mettez à jour les consommateurs (référence dans les Pods, volumes ou variables), vérifiez, puis supprimez l'ancien. En production, prévoyez une période de coexistence et un redéploiement contrôlé :

```bash
kubectl -n tenant-a create secret generic immutable-db-v2 \
  --from-literal=password='rotated' -o yaml --dry-run=client | kubectl apply -f -
kubectl -n tenant-a get secrets
```

Le Role initial limité à `resourceNames: [db]` ne donne pas accès à `immutable-db-v2` : c'est volontaire, toute nouvelle version exige une décision explicite.

### Étape 4 — PSS `restricted` sur `tenant-a`

Appliquez les labels PSA sur `tenant-a`. Les Pods existants continuent de tourner (PSA ne tue pas les Pods déjà admis), mais toute nouvelle création non conforme sera refusée :

```bash
kubectl label ns tenant-a \
  pod-security.kubernetes.io/enforce=restricted \
  pod-security.kubernetes.io/audit=restricted \
  pod-security.kubernetes.io/warn=restricted --overwrite
kubectl get ns tenant-a --show-labels
kubectl -n tenant-a get pods
```

Tentez un Pod privilégié, puis un Pod conforme :

```bash
kubectl -n tenant-a run bad --image=nginx:1.27 --privileged --port=80
```

Attendu : `Error from server (Forbidden): ... violates PodSecurity "restricted:latest" ...`. Créez maintenant un Pod durci avec racine read-only et volumes temporaires :

```bash
kubectl apply -f - <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: good
  namespace: tenant-a
spec:
  automountServiceAccountToken: false
  securityContext:
    runAsNonRoot: true
    runAsUser: 10001
    runAsGroup: 10001
    fsGroup: 10001
    seccompProfile:
      type: RuntimeDefault
  containers:
  - name: app
    image: nginxinc/nginx-unprivileged:1.27-alpine
    ports:
    - containerPort: 8080
    securityContext:
      allowPrivilegeEscalation: false
      readOnlyRootFilesystem: true
      capabilities:
        drop: ["ALL"]
    resources:
      requests: { cpu: "50m", memory: "64Mi" }
      limits: { cpu: "250m", memory: "128Mi" }
    volumeMounts:
    - name: tmp
      mountPath: /tmp
    - name: cache
      mountPath: /var/cache/nginx
    - name: run
      mountPath: /var/run
  volumes:
  - name: tmp
    emptyDir: {}
  - name: cache
    emptyDir: {}
  - name: run
    emptyDir: {}
EOF
kubectl -n tenant-a wait --for=condition=Ready pod/good --timeout=120s
kubectl -n tenant-a describe pod good | grep -A5 -E 'Security Context|Limits'
kubectl -n tenant-a exec good -- sh -c 'id; grep -E "Seccomp|Cap" /proc/self/status'
```

Notez les champs qui ont fait refuser `bad`. Pour remettre les anciens workloads en conformité, mettez à jour leurs manifests (image non-root, seccomp, drop ALL, limites) avant de les recréer ; sinon les redéploiements échoueront sous `enforce`. Testez aussi `kubectl -n tenant-a delete pod <pod-non-conforme>` avec un contrôleur qui tente de le recréer : la recréation est refusée.

### Étape 5 — Runtime sandboxé (gVisor/Kata), si disponible

Vérifiez les RuntimeClass disponibles et les handlers installés sur les nœuds :

```bash
kubectl get runtimeclasses.node.k8s.io
kubectl get nodes -o custom-columns=NODE:.metadata.name,RUNTIMES:.status.nodeInfo.containerRuntimeVersion
kubectl get pods -n kube-system -o wide | grep -Ei 'gvisor|kata|sandbox' || true
```

Si `gvisor` existe, déployez un Pod avec `runtimeClassName` :

```bash
kubectl apply -f - <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: sandboxed
  namespace: tenant-a
spec:
  runtimeClassName: gvisor
  securityContext:
    runAsNonRoot: true
    runAsUser: 10001
    runAsGroup: 10001
    seccompProfile:
      type: RuntimeDefault
  containers:
  - name: app
    image: busybox:1.36
    command: ["sh", "-c", "sleep 3600"]
    securityContext:
      allowPrivilegeEscalation: false
      capabilities:
        drop: ["ALL"]
EOF
kubectl -n tenant-a get pod sandboxed -o jsonpath='{.spec.runtimeClassName}{"\n"}'
kubectl -n tenant-a describe pod sandboxed | grep -iE 'runtime|sandbox|warning|event' | tail -20
kubectl -n tenant-a wait --for=condition=Ready pod/sandboxed --timeout=120s
```

Si la RuntimeClass n'existe pas, créez-la seulement après avoir installé le handler sur les nœuds (`runsc` pour gVisor, `kata-runtime` pour Kata). Exemple de manifest :

```yaml
apiVersion: node.k8s.io/v1
kind: RuntimeClass
metadata:
  name: gvisor
handler: runsc
```

Sur un lab kind/kubeadm, l'installation de gVisor exige d'installer `runsc` et `containerd-shim-runsc-v1` sur les nœuds, d'ajouter le runtime `runsc` à la configuration containerd, de redémarrer containerd, puis de créer la RuntimeClass et de vérifier `kubectl get runtimeclasses`. Si votre environnement ne le permet pas, documentez ces étapes, les handlers, et les vérifications attendues (`runtimeClassName` dans le Pod, événements, impossibilité de créer un Pod privilégié sous sandbox). Un Pod `privileged` ou avec des devices peut échouer sous sandbox : c'est le comportement attendu.

### Étape 6 — Chiffrement Pod-à-Pod (Cilium ou Istio), si disponible

**Cilium/WireGuard.** Ceci s'exécute dans un cluster dont le CNI est Cilium, pas sur le cluster Calico du TP. Vérifiez d'abord l'état :

```bash
kubectl -n kube-system get ds cilium --ignore-not-found
CILIUM_POD=$(kubectl -n kube-system get pods -l k8s-app=cilium -o jsonpath='{.items[0].metadata.name}')
kubectl -n kube-system exec "$CILIUM_POD" -- cilium status | grep -iE 'encryption|wireguard' || true
kubectl -n kube-system exec "$CILIUM_POD" -- cilium config view | grep -iE 'encryption|wireguard' || true
docker exec cks-worker wg show 2>/dev/null || true
```

Si WireGuard n'est pas actif et que Cilium a été installé par Helm, activez-le dans un cluster jetable :

```bash
helm upgrade cilium cilium/cilium -n kube-system --reuse-values \
  --set encryption.enabled=true --set encryption.type=wireguard
kubectl -n kube-system rollout status ds/cilium --timeout=240s
CILIUM_POD=$(kubectl -n kube-system get pods -l k8s-app=cilium -o jsonpath='{.items[0].metadata.name}')
kubectl -n kube-system exec "$CILIUM_POD" -- cilium status | grep -i encryption
docker exec cks-worker wg show
```

Testez la connectivité Pod-à-Pod après activation, puis capturez sur les nœuds (`tcpdump -ni any udp port 51820`) : le trafic WireGuard doit apparaître en UDP/51820. Comparez avec un cluster sans chiffrement : le paquet interne laisse voir les IP de Pods ou au moins le protocole applicatif en clair. Notez que le chiffrement de nœud ne fournit ni identité de charge ni autorisation L7 ; mTLS applicatif reste nécessaire pour la confiance de bout en bout.

**Istio mTLS.** Si `istioctl` et Istio sont installés et que vous pouvez injecter des sidecars, créez un namespace de lab :

```bash
kubectl create ns mesh-lab
kubectl label ns mesh-lab istio-injection=enabled --overwrite
kubectl -n mesh-lab create deployment web --image=nginx:1.27
kubectl -n mesh-lab expose deployment web --name=web --port=80 --target-port=80
kubectl -n mesh-lab run client --image=curlimages/curl:8.10.1 \
  --labels=app=client --command -- sleep 3600
kubectl -n mesh-lab rollout status deployment/web --timeout=120s
kubectl -n mesh-lab wait --for=condition=Ready pod/client --timeout=120s
kubectl -n mesh-lab get pods --show-labels
```

Vérifiez que les Pods ont le sidecar `istio-proxy` et testez avant `STRICT` :

```bash
kubectl -n mesh-lab get pods -o custom-columns=NAME:.metadata.name,CONTAINERS:.spec.containers[*].name
WEB_POD=$(kubectl -n mesh-lab get pods -l app=web -o jsonpath='{.items[0].metadata.name}')
kubectl -n mesh-lab exec "$WEB_POD" -c istio-proxy -- ls /etc/certs
kubectl -n mesh-lab exec client -- curl -sS --max-time 3 -o /dev/null \
  -w 'mesh client->web HTTP %{http_code}\n' http://web.mesh-lab.svc.cluster.local/
```

Activez `STRICT` dans `mesh-lab` :

```bash
kubectl apply -f - <<'EOF'
apiVersion: security.istio.io/v1
kind: PeerAuthentication
metadata:
  name: default
  namespace: mesh-lab
spec:
  mtls:
    mode: STRICT
EOF
kubectl -n mesh-lab get peerauthentications
```

Testez depuis un namespace **hors maillage** (plaintext refusé) et depuis le client du maillage (succès) :

```bash
kubectl create ns outside
kubectl -n outside run outside-client --image=curlimages/curl:8.10.1 \
  --labels=app=outside --command -- sleep 3600
kubectl -n outside wait --for=condition=Ready pod/outside-client --timeout=90s
kubectl -n outside exec outside-client -- curl -sS --max-time 3 -o /dev/null \
  -w 'outside->web HTTP %{http_code}\n' http://web.mesh-lab.svc.cluster.local/ \
  || echo "refusé hors maillage (attendu en STRICT)"
kubectl -n mesh-lab exec client -- curl -sS --max-time 3 -o /dev/null \
  -w 'mesh client->web HTTP %{http_code}\n' http://web.mesh-lab.svc.cluster.local/
kubectl -n mesh-lab logs "$WEB_POD" -c istio-proxy --tail=30
```

Attendu : succès dans le maillage, échec hors maillage. En cas d'échec dans le maillage, vérifiez que les deux Pods ont un sidecar, que le port 80/15006 est bien capturé et que les certificats sont présents. Les sondes kubelet ou Jobs hors maillage nécessitent un traitement particulier (port exclu ou `PERMISSIVE` temporaire). Si Istio n'est pas disponible, rédigez le manifeste `PeerAuthentication`, les vérifications (`get pods`, `/etc/certs`, logs Envoy) et le résultat attendu.

### Étape 7 — Démontrer le risque du socket de runtime

Dans `tenant-b` (non restreint par PSS), créez un Pod qui monte le socket containerd :

```bash
kubectl apply -f - <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: sock
  namespace: tenant-b
spec:
  containers:
  - name: app
    image: curlimages/curl:8.10.1
    command: ["sh", "-c", "sleep 3600"]
    volumeMounts:
    - name: containerd
      mountPath: /run/containerd
      readOnly: true
  volumes:
  - name: containerd
    hostPath:
      path: /var/run/containerd/containerd.sock
      type: Socket
EOF
kubectl -n tenant-b get pod sock -o wide
kubectl -n tenant-b describe pod sock | tail -20
kubectl -n tenant-b exec sock -- ls -l /run/containerd/containerd.sock 2>&1 || true
```

Si le socket n'existe pas à ce chemin sur votre nœud, trouvez-le (`docker exec cks-worker ls -l /run/containerd/containerd.sock /var/run/containerd/containerd.sock`) et adaptez `hostPath`. Un Pod qui monte ce socket peut créer des conteneurs sur l'hôte ; s'il est en plus privilégié ou peut monter des chemins arbitraires, il peut lancer un conteneur privilégié avec montage de `/` et obtenir un accès root à l'hôte. **N'exécutez pas cette évasion vous-même sur un cluster partagé.**

Montrez ensuite que PSS `restricted` refuse ce même Pod dans `tenant-a` :

```bash
kubectl -n tenant-a apply --dry-run=server -f - <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: sock-restricted
  namespace: tenant-a
spec:
  containers:
  - name: app
    image: curlimages/curl:8.10.1
    command: ["sh", "-c", "sleep 3600"]
    volumeMounts:
    - name: containerd
      mountPath: /run/containerd
  volumes:
  - name: containerd
    hostPath:
      path: /var/run/containerd/containerd.sock
      type: Socket
EOF
```

Attendu : refus PSA (`hostPath` non autorisé). Même sans PSS, l'admission ou une politique Kyverno/Gatekeeper doit interdire ce type de volume ; un socket de runtime monté dans un Pod est équivalent à un accès root sur le nœud.

### Nettoyage

```bash
kubectl delete ns tenant-a tenant-b mesh-lab outside --ignore-not-found
```

### Critères de réussite

- [ ] Les namespaces sont isolés en réseau et les tests le prouvent dans les deux sens.
- [ ] Un secret n'est lisible que par l'identité autorisée.
- [ ] Un Pod non conforme est refusé par PSS et un Pod durci est accepté.
- [ ] Vous savez vérifier le runtime sandbox et le chiffrement actif.
- [ ] Vous pouvez expliquer pourquoi un socket de runtime monté dans un Pod est critique.

## 4.7 Quiz

1. Pourquoi `runAsNonRoot: true` ne suffit-il pas si l'image spécifie `USER 0` dans son Dockerfile ?
2. Quels volumes sont autorisés en `restricted` ?
3. Pourquoi un Secret `immutable: true` peut-il compliquer une rotation ?
4. Quelle différence entre gVisor et Kata Containers, et pourquoi un Pod privilégié peut-il ne pas fonctionner ?
5. Pourquoi `mTLS STRICT` peut-il casser des sondes ou des Jobs ?
6. Quels contrôles empêchent un Pod d'exploiter les métadonnées cloud même si l'image le souhaite ?
7. Pourquoi `get secrets` est-il plus dangereux que `get pods` ?

<details>
<summary>Réponses</summary>

1. Si l'image configure `USER 0`, Kubernetes peut refuser le Pod (`runAsNonRoot` échoue si l'UID de l'image est 0) ou l'application peut changer d'identité. Il faut une image non-root ou fixer `runAsUser` non nul et vérifier l'UID effectif (`id` dans le Pod).
2. Selon le profil : `configMap`, `csi`, `downwardAPI`, `emptyDir`, `ephemeral`, `persistentVolumeClaim`, `projected`, `secret`. Les volumes `hostPath` et la plupart des volumes réseau/stockage natifs ne sont pas autorisés.
3. Un Secret immutable ne peut pas être modifié ; il faut le supprimer/recréer ou changer de nom et faire pointer les Pods vers le nouveau, avec un redéploiement et une période de coexistence. La rotation doit être planifiée.
4. gVisor intercepte les appels système dans une Sentry en espace utilisateur ; Kata exécute chaque Pod dans une micro-VM. Les deux réduisent la surface noyau partagée. Un Pod privilégié a besoin d'accès directs au noyau/périphériques que le sandbox bloque ou ne supporte pas.
5. Si un client n'est pas dans le maillage ou ne présente pas de certificat valide, ou si le port est exclu, la connexion est refusée. Les sondes kubelet, Jobs, Ingress ou Services hors maillage doivent être migrés ou configurés (port d'exemption, `PERMISSIVE` temporaire).
6. IMDSv2 avec hop limit 1 côté cloud, NetworkPolicy bloquant `169.254.169.254`, absence de `hostNetwork`, pas de credentials statiques dans l'image, usage d'identités de charge dédiées. Le contrôle doit être testé depuis un Pod.
7. Lire un Secret donne directement un secret (mot de passe, jeton) permettant d'usurper une identité ou d'accéder à un service. Les Pods exposent moins de secrets directs, même s'ils peuvent contenir des informations sensibles.
</details>

# Module 5 — Sécurité de la chaîne d'approvisionnement

**Durée** : 6 h · **Objectif** : réduire la surface des images, comprendre et sécuriser la chaîne CI/CD → registre → cluster, signer/vérifier les artefacts et bloquer les charges non conformes.
**Prérequis** : modules 1 à 4, Docker/OCI, notions CI/CD, TLS.

## 5.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> **Ce qu'il faut déjà maîtriser** : modules 1 à 4, images de conteneurs et registres, notions de hachage cryptographique (SHA-256), de signature (clé publique/privée, certificat), de CI/CD et de manifestes Kubernetes. Savoir lire un `Dockerfile` et un `docker inspect`.
>
> | Terme | Définition précise | Piège / confusion fréquente |
> |---|---|---|
> | **Chaîne logistique logicielle** | Source → build → dépendances → image → registre → déploiement → exécution | Chaque maillon peut être injecté ; un build signé ne protège pas d'une dépendance malveillante |
> | **Attaque supply chain** | Compromission d'un maillon : dépendance, mainteneur, runner CI, registre, image de base | Les détections se font souvent trop tard, à l'exécution |
> | **Digest** | Empreinte fixe du contenu d'une image (`sha256:…`) | Un tag comme `v1.2` est mutable ; le digest est l'identité immuable |
> | **SBOM** | Inventaire des composants et dépendances d'un artefact (SPDX, CycloneDX) | Un SBOM incomplet ou sans correspondance avec l'image déployée n'est pas une preuve |
> | **SLSA** | Cadre de niveaux de garantie sur la provenance du build | SLSA n'est pas un antivirus ; il atteste du processus, pas de l'absence de faille |
> | **Provenance / attestation** | Métadonnées signées décrivant qui a construit quoi, comment et à partir de quelle source | Une attestation doit être vérifiée par rapport au digest et à l'identité du constructeur |
> | **Sigstore / Cosign / Fulcio / Rekor** | Outils et services de signature et de transparence des artefacts | La clé privée, l'identité OIDC et la transparence ont chacun leurs pièges |
> | **Keyless signing** | Signature éphémère liée à une identité OIDC, tracée dans Rekor | Le certificat expire : vérifiez l'identité, l'émetteur et l'époque, pas seulement la présence d'une signature |
> | **Trusted registry / tag immuable** | Registre contrôlé, tags immuables, scans et contrôle d'accès | Un registre « interne » n'est pas automatiquement sûr s'il accepte les pushes anonymes |
> | **Vérification à l'admission** | Politique qui refuse un Pod dont l'image n'est pas signée/attestée | Une admission `warn` ne bloque rien ; une politique contournable par un autre namespace ne protège pas |
> | **Image minimale / distroless** | Moins de paquets, pas de shell, moins de CVE | Une image minimal n'est pas une preuve de provenance ni de configuration sûre |
> | **Scan d'images / de dépendances** | Détection de vulnérabilités connues (CVE), secrets, mauvaises configurations | Un scan sans politique de correction ni suivi est un rapport mort |
> | **Lockfile / `--locked` / checksums** | Fixe les versions et vérifie l'intégrité des dépendances | Une CI qui installe sans lockfile peut tirer une version compromise |
>
> **Analogie de départ** : livrer un colis. Le digest est le sceau inviolable du carton ; l'attestation est le bordereau signé du transporteur ; le SBOM est la liste du contenu ; la signature keyless est un badge d'identité temporaire vérifié dans un registre public (Rekor) ; la politique d'admission est le contrôle à la porte du cluster.
>
> **Chaîne pas à pas** : 1) source contrôlée et revue ; 2) build reproductible et isolé ; 3) dépendances verrouillées ; 4) SBOM + scan ; 5) image par digest ; 6) provenance SLSA ; 7) signature ; 8) push registre immuable ; 9) vérification à l'admission ; 10) audit en runtime. Si un maillon est absent, dites précisément ce qu'un attaquant peut injecter.

La **chaîne d'approvisionnement** couvre tout ce qui entre dans un cluster : images de base, dépendances, binaires, configurations, artefacts de build et outils de CI. Une image est une pile de couches ; une couche de base vulnérable ou un outil de build compromis contamine tout ce qui en dérive. La première défense est de **réduire la surface** : images minimales ou distroless, pas de compilateurs ni de gestionnaires de paquets dans l'image finale, utilisateur non root, système de fichiers en lecture seule quand c'est possible, et suppression des secrets de l'image.

Les artefacts doivent être **identifiables et vérifiables** : un digest SHA-256 fixe le contenu exact, un **SBOM** (SPDX/CycloneDX) liste les composants et leurs versions, une **attestation de provenance** (SLSA, in-toto) décrit le build, et une signature (cosign/Sigstore) permet de vérifier l'origine et l'intégrité. Un **VEX** documente les vulnérabilités non exploitables dans un contexte donné. Mais une signature valide ne garantit pas que le build était sain : elle prouve seulement qui a signé quoi. Si le pipeline est compromis, l'artefact est signé et malveillant.

Les **registres** doivent être de confiance, avec authentification, scans et politiques de rétention ; l'**admission** (Kyverno, OPA Gatekeeper, politiques Sigstore) doit vérifier signatures, provenance, registres autorisés et absence de tags mutables. Enfin, la détection des vulnérabilités ne suffit pas : il faut gérer les exceptions, les mises à jour et la traçabilité jusqu'au déploiement. Le module construit une chaîne vérifiable de bout en bout, de la dépendance au Pod en passant par le build et la promotion.

## 5.1 Le modèle de menace de la chaîne logistique

Une image qui arrive dans le cluster a traversé : le dépôt de code, les dépendances, le build, le registre, le cache CI, le scanner, le pipeline de déploiement. Chaque étape peut être compromise ou mal configurée.

| Maillon | Menaces | Contrôles |
|---|---|---|
| **Code/dépendances** | Dépendance malveillante, typosquatting, secret commité | Revue, SCA, lockfiles, signatures de paquets |
| **Build** | Runner compromis, empoisonnement de cache, injection | Runner isolé et éphémère, permissions minimales, cache non partagé, provenance |
| **Image** | Image de base vulnérable, binaire ajouté, tag mutable | Image minimale, digest, scan, signature |
| **Registre** | Accès en écriture, image remplacée, tag réécrit | AuthN/AuthZ, immutabilité des tags, réplication, signature |
| **Déploiement** | Manifeste modifié, image non signée, `:latest` | GitOps revu, admission verifyImages, digests |
| **Runtime** | Charge compromise, latéralisation | PSS, NetworkPolicy, Falco, immutabilité |

La chaîne logistique est un problème de **confiance transitive** : le cluster fait confiance à l'image parce qu'elle vient du registre, le registre fait confiance au pipeline parce qu'il a les credentials, le pipeline fait confiance au dépôt et aux dépendances. Si un maillon est compromis, l'attaquant n'a pas besoin d'exploiter une faille dans le cluster : il produit un artefact légitime en apparence, signé ou publié par le bon compte, et le déploiement l'accepte. C'est ce qui rend les attaques de type SolarWinds, xz ou tj-actions si efficaces : elles ne ressemblent pas à des intrusions, elles ressemblent à des mises à jour. Une image `:latest` qui change de contenu entre le scan et le déploiement, un tag réécrit dans le registre, un runner CI qui exécute une action tierce non épinglée ou un cache empoisonné suffisent à contourner tous les contrôles runtime. La défense consiste à rendre la chaîne **vérifiable** : construire de façon reproductible, identifier les artefacts par digest, produire une SBOM et une provenance, signer, puis vérifier au déploiement que l'image vient du bon pipeline et n'a pas été modifiée. Aucun de ces contrôles n'est suffisant seul : une signature prouve l'origine, pas l'absence de vulnérabilité ; un scan détecte des CVE connues, pas une backdoor ; une SBOM permet l'inventaire, pas l'innocuité.

Les menaces internes et les erreurs de configuration sont aussi fréquentes que les attaques externes. Un développeur qui pousse un secret dans une branche, un pipeline qui utilise un jeton `GITHUB_TOKEN` avec `write-all`, un registre qui autorise l'écrasement des tags, un webhook d'admission qui échoue en mode ouvert ou une image de base non mise à jour pendant des mois créent des chemins d'exploitation. Le modèle de menace doit donc inclure les accès légitimes : qui peut écrire dans le registre ? qui peut modifier le pipeline ? qui peut créer un tag ou une release ? qui peut modifier une politique d'admission ? Les réponses déterminent les contrôles : séparation des rôles, environnements protégés, jetons à courte durée, immutabilité des tags, revue des changements de pipeline, et journalisation des accès au registre. La sécurité de la chaîne ne s'arrête pas à la frontière du cluster.

## 5.2 Images minimales

Objectif : moins de paquets, moins de CVE, moins de binaires utiles à l'attaquant, moins de surface.

Une image minimale réduit la surface mais ne garantit pas l'innocuité. Le nombre de CVE d'une image dépend de sa base et de son contenu : une image Debian complète embarque des centaines de paquets, bibliothèques et outils dont l'application n'a pas besoin ; chaque paquet est une dépendance à scanner, patcher et surveiller. Une image distroless ou `scratch` supprime le shell et le gestionnaire de paquets, ce qui complique la vie de l'attaquant après une compromission (pas de `sh`, `curl`, `apt`), mais aussi celle de l'équipe qui doit déboguer : sans shell, `kubectl exec -it pod -- sh` échoue, et il faut utiliser un conteneur éphémère (`kubectl debug`) ou une image de debug séparée qui ne doit pas être déployée en production. Attention aux images « minimales » qui conservent un binaire setuid, un shell ou des certificats inutiles ; vérifiez le contenu (`docker history`, `syft`, `dive`) et ne vous fiez pas au nom de la distribution.

La reproductibilité renforce la vérification : si le même commit, les mêmes dépendances verrouillées et le même builder produisent un digest identique, une différence de digest devient un signal d'altération ou de dérive. `SOURCE_DATE_EPOCH`, un ordre de couches stable, un `go.sum`/`Cargo.lock`/`package-lock.json` versionné et un build multi-stage sans copie de secrets y contribuent. Les secrets de build doivent être injectés via BuildKit secrets ou un montage éphémère, jamais via `ARG`/`ENV` ou `COPY` : une couche d'image conserve l'historique et peut être extraite même si elle est supprimée dans une couche ultérieure. Enfin, la base doit être mise à jour régulièrement et scannée après reconstruction ; une image minimale construite il y a deux ans reste vulnérable même si elle a moins de paquets. Le pipeline doit pouvoir reconstruire et republier rapidement en cas de CVE critique dans la base ou une dépendance directe.

```dockerfile
# syntax=docker/dockerfile:1
FROM golang:1.24-bookworm AS build
WORKDIR /src
COPY go.mod go.sum ./
RUN go mod download && go mod verify
COPY . .
RUN CGO_ENABLED=0 go build -trimpath -ldflags="-s -w -buildid=" -o /out/app ./cmd/app

FROM gcr.io/distroless/static-debian12:nonroot
COPY --from=build /out/app /app
USER 65532:65532
EXPOSE 8080
ENTRYPOINT ["/app"]
```

- **Multi-stage** : ne conservez dans l'image finale que le binaire et les fichiers nécessaires.
- **Distroless/scratch** : pas de shell, pas de gestionnaire de paquets. Attention : le débogage devient difficile ; prévoyez un conteneur éphémère (`kubectl debug`) ou une image de debug séparée.
- **Utilisateur non-root** : `USER` non nul, `runAsNonRoot: true` et UID explicite dans le Pod.
- **Versions épinglées** : base par digest, dépendances verrouillées, pas de `latest`.
- **Pas de secrets dans les couches** : les secrets de build ne doivent jamais être copiés dans l'image ; utilisez BuildKit secrets ou l'injection au runtime.
- **Métadonnées** : labels OCI, `SOURCE_DATE_EPOCH` pour la reproductibilité si nécessaire.
- **Fichiers sensibles** : pas de clés SSH, kubeconfig, `.env`, certificats dans l'image.

```bash
# Taille et couches
docker image inspect registry.example/app:1.0.0 --format '{{.Size}}'
docker history registry.example/app:1.0.0
# Vérifier l'utilisateur et l'absence de shell
docker run --rm --entrypoint id registry.example/app:1.0.0
docker run --rm --entrypoint sh registry.example/app:1.0.0 -c 'echo shell-present' || echo "pas de shell"
```

## 5.3 Comprendre et produire la chaîne : SBOM et provenance

Une **SBOM** (Software Bill of Materials) liste les composants, versions, licences et relations d'un artefact. Formats courants : SPDX, CycloneDX. Elle permet de répondre vite à « suis-je affecté par la CVE X ? ».

Une SBOM est un **inventaire**, pas une preuve de sécurité. Sa qualité dépend de l'outil qui la produit et de ce qu'il sait détecter : Syft analyse les couches, les paquets système et les manifestes de dépendances ; Trivy peut produire une SBOM et l'utiliser pour scanner des vulnérabilités ; Grype consomme une SBOM pour évaluer les CVE. Deux outils peuvent produire des SBOM différentes pour la même image, car ils ne détectent pas les mêmes composants (binaires Go statiques, jars Java, wheels Python, dépendances embarquées sans métadonnées). Croisez donc les résultats et rattachez la SBOM au **digest** de l'image, pas au tag. Stockez-la dans un dépôt ou un registre d'artefacts avec une durée de rétention suffisante, et versionnez-la : lors d'une CVE comme Log4Shell, la question n'est pas « avons-nous scanné l'image ? » mais « quelles images déployées contiennent ce composant, dans quelle version, et depuis quand ? ». Une SBOM sans correspondance avec les images réellement exécutées ne sert à rien.

La **provenance** répond à une autre question : qui a construit cet artefact, à partir de quel commit, avec quel builder et quels paramètres ? Elle se matérialise par une attestation signée (souvent au format in-toto) attachée à l'image ou stockée dans le registre. SLSA définit des niveaux de garantie croissants : provenance non vérifiée, provenance signée par le build, build hébergé avec isolation, et build vérifiable avec des sources et des paramètres contrôlés. En pratique, une attestation SLSA produite par GitHub Actions ou un builder géré indique le dépôt, le commit, le workflow et le digest ; `cosign verify-attestation` vérifie la signature et extrait le prédicat pour que l'admission puisse vérifier que l'image a été construite depuis le dépôt et la branche attendus. Une attestation est aussi forte que la clé ou l'identité qui la signe : si le pipeline est compromis au moment du build, il peut produire une attestation valide pour une image malveillante. La provenance réduit l'incertitude et facilite l'audit, elle ne remplace pas l'isolation du pipeline ni la revue des changements. Enfin, conservez les attestations et les SBOM avec la même politique d'accès que les images : un attaquant qui peut les supprimer ou les modifier peut masquer son passage.

```bash
# Syft : SBOM d'une image
syft registry.example/app:1.0.0 -o cyclonedx-json > sbom.cdx.json
syft registry.example/app:1.0.0 -o spdx-json > sbom.spdx.json
# Trivy : SBOM et vulnérabilités
trivy image --format cyclonedx --output sbom.cdx.json registry.example/app:1.0.0
trivy sbom sbom.cdx.json
# Grype sur une SBOM
grype sbom:sbom.cdx.json
```

La **provenance** décrit comment l'artefact a été construit : dépôt, commit, workflow, builder, paramètres. SLSA définit des niveaux de provenance ; en pratique, on génère une attestation de provenance (par exemple avec GitHub Actions et `slsa-github-generator` ou `cosign attest`), on la signe et on la vérifie au déploiement.

```bash
# Exemple d'attestation de provenance avec cosign
cosign attest --predicate provenance.json --type slsaprovenance registry.example/app@sha256:...
cosign verify-attestation --type slsaprovenance registry.example/app@sha256:...
```

La SBOM et la provenance ne bloquent pas une attaque en elles-mêmes ; elles permettent l'inventaire, la réponse à incident et la vérification de l'origine. Elles doivent être stockées, versionnées et associées au digest de l'image.

## 5.4 Signer et vérifier les artefacts

Le principe : le build signe l'image (ou l'artefact) avec une identité vérifiable ; l'admission ou le déploiement vérifie la signature et le digest avant d'autoriser l'exécution.

Il faut signer le **digest**, pas le tag. Un tag comme `registry.example/app:1.0.0` est un pointeur mutable : le registre peut le faire pointer vers une autre image, et une signature sur le tag ne garantit pas que l'image tirée au moment du déploiement est celle qui a été signée. La signature cosign est stockée à côté de l'image dans le registre (sous forme d'objet OCI) et porte sur le manifeste ou le digest ; lors de la vérification, cosign récupère la signature, vérifie la chaîne de confiance et compare le digest. Avec une signature **keyless**, cosign utilise l'OIDC du runner (GitHub Actions, GitLab, Google) pour obtenir un certificat éphémère lié à l'identité du workflow ; la clé privée n'est pas stockée, mais le certificat porte l'identité (`subject`) et l'émetteur (`issuer`) qui doivent être vérifiés explicitement. Vérifier avec `--certificate-identity-regexp '.*'` ou `--certificate-oidc-issuer-regexp '.*'` revient à accepter n'importe quelle identité signée par n'importe quel émetteur : c'est utile pour un test, pas pour une politique de production. Avec une clé, la clé privée doit être dans un HSM/KMS ou un coffre, jamais dans le dépôt ou les variables CI en clair ; la clé publique est distribuée aux vérificateurs. Rotation et révocation doivent être prévues : une clé compromise permet de signer des images malveillantes jusqu'à ce que la clé publique soit retirée de la politique.

La transparence (Rekor) ajoute un journal public ou privé des signatures, ce qui permet de détecter une signature émise sans autorisation et de prouver qu'une signature existait à un instant donné. En environnement hors ligne ou avec un registre interne, on peut utiliser un Rekor interne ou désactiver l'upload (`--tlog-upload=false`) et vérifier avec l'option correspondante, mais il faut comprendre ce que l'on perd : sans journal de transparence, une signature volée ou émise par un compte compromis n'est pas détectable a posteriori. Côté admission, la vérification doit s'appliquer avant que le Pod ne soit créé, et la politique doit refuser à la fois les images non signées et les images qui ne correspondent pas à l'identité attendue. Le contrôle doit aussi couvrir les images utilisées par les contrôleurs, les initContainers, les sidecars injectés par un webhook et les Pods système : une politique qui ne matche que les `Deployment` ou qui exclut trop largement les namespaces système laisse passer des chemins d'exécution. Enfin, la vérification au déploiement ne protège pas une image déjà en cache sur le nœud si l'admission est contournée ou si un Pod est créé par un composant privilégié ; elle doit être combinée à une politique de pull et à une surveillance runtime.

```bash
# Signature keyless avec Sigstore/cosign (identité OIDC)
cosign sign registry.example/app@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef
# Vérification avec identité et émetteur attendus
cosign verify \
  --certificate-identity=https://github.com/org/repo/.github/workflows/release.yml@refs/heads/main \
  --certificate-oidc-issuer=https://token.actions.githubusercontent.com \
  registry.example/app@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef
# Vérifier une signature de manifeste multi-arch
cosign verify --certificate-identity=... --certificate-oidc-issuer=... registry.example/app:1.0.0
```

Avec une clé, protégez la clé privée (KMS, HSM, coffre), ne la mettez jamais dans le pipeline en clair, et publiez la clé publique pour la vérification.

### Admission : refuser les images non fiables

**Kyverno** :

```yaml
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: verify-and-digest
spec:
  validationFailureAction: Enforce
  background: false
  rules:
  - name: verify-signature
    match:
      any:
      - resources:
          kinds: [Pod]
    verifyImages:
    - imageReferences: ["registry.example/*"]
      attestors:
      - entries:
        - keyless:
            subject: "https://github.com/org/repo/.github/workflows/release.yml@refs/heads/main"
            issuer: "https://token.actions.githubusercontent.com"
  - name: require-digest
    match:
      any:
      - resources:
          kinds: [Pod]
    validate:
      message: "L'image doit être référencée par digest."
      pattern:
        spec:
          containers:
          - image: "*@sha256:*"
```

**OPA Gatekeeper** : `ConstraintTemplate` + `Constraint` Rego ; utilisez `cosign` ou un `imagePolicyWebhook`. **ValidatingAdmissionPolicy** (Kubernetes) permet des règles CEL sans webhook pour les contrôles simples (digest, registre, labels). Avant `Enforce`, testez en `Audit`/`Warn` et excluez les namespaces système avec parcimonie.

```bash
kubectl get clusterpolicies
kubectl get validatingadmissionpolicies,validatingadmissionpolicybindings 2>/dev/null
kubectl apply --dry-run=server -f pod.yaml
kubectl get events -A --sort-by=.lastTimestamp | tail -20
```

> **Piège**
> Une politique qui exige une signature échoue si le webhook de vérification ou le registre est indisponible (selon `failurePolicy`). En production, rendez le contrôle hautement disponible, mettez en cache les décisions, et prévoyez une procédure de secours. Ne cassez pas le déploiement des composants système : excluez explicitement les namespaces de contrôle avec une revue.

### Registre de confiance

- Un registre interne (Harbor, Artifact Registry, ECR, ACR, GCR) avec contrôle d'accès, rétention, scan et immutabilité des tags.
- Les clusters ne tirent que depuis des registres autorisés ; les politiques d'admission refusent les autres.
- `imagePullSecrets` dédiés par namespace/tenant, rotation, jamais en clair dans Git.
- Ne faites pas confiance aux images publiques sans miroir/scannage/signature ; un miroir interne doit préserver les digests et les signatures.

## 5.5 Analyse statique des charges et des manifestes

| Outil | Cible | Exemple |
|---|---|---|
| **Kubesec** | Score de sécurité d'un Pod | `kubesec scan pod.yaml` |
| **KubeLinter** | Bonnes pratiques et sécurité | `kube-linter lint manifests/` |
| **Trivy** | Vulnérabilités images, IaC, config | `trivy image --severity HIGH,CRITICAL image` |
| **Grype** | Vulnérabilités via SBOM | `grype sbom:sbom.cdx.json` |
| **Checkov** | IaC (Kubernetes, Terraform) | `checkov -d manifests/` |
| **Conftest/OPA** | Politiques personnalisées sur YAML | `conftest test pod.yaml` |
| **kube-score** | Bonnes pratiques Kubernetes | `kube-score score pod.yaml` |

```bash
kube-linter lint manifests/ || true
kubesec scan pod.yaml | jq '.[0].score, .[0].advice'
trivy image --severity HIGH,CRITICAL --ignore-unfixed registry.example/app:1.0.0
trivy config --severity HIGH,CRITICAL manifests/
```

Ils ne remplacent pas une politique d'admission à l'exécution, ni une revue humaine : ils détectent des motifs connus. Un scanner de configuration analyse le YAML tel qu'il est écrit ; il ne voit ni les valeurs injectées par Helm/Kustomize, ni les mutations des webhooks, ni les images réellement tirées. Un scanner d'image analyse les couches et les paquets, mais pas le comportement de l'application ; une image sans CVE connue peut contenir une backdoor ou une configuration dangereuse. Les scores et les sévérités sont des heuristiques qui dépendent de la base de vulnérabilités, de la date du scan et du contexte d'exploitation : une CVE `CRITICAL` dans une bibliothèque non exposée n'a pas le même poids qu'une CVE `HIGH` dans un composant exposé à Internet. Définissez donc une politique de seuils et d'exceptions revue par l'équipe sécurité, et ne laissez pas les scanners bloquer indéfiniment sans procédure de dérogation documentée.

Intégrez-les en CI avec des seuils explicites (par exemple échec sur `HIGH`/`CRITICAL` exploitables, secrets, privilèges), produisez un rapport archivé et liez-le à la SBOM et au digest de l'image. Faites attention aux `|| true` dans les scripts de CI : ils transforment un contrôle en simple information et masquent souvent une régression. Préférez un code de sortie contrôlé, un rapport SARIF/JSON exploité par la plateforme, et une revue des nouvelles findings par rapport à la baseline. En CD, revérifiez la signature et le digest au moment du déploiement, même si l'image a déjà été scannée en CI : entre le build et le déploiement, le registre a pu être modifié, une politique changée ou le tag déplacé. Le contrôle statique est une porte de qualité ; l'admission et la vérification de signature sont les portes de sécurité à l'exécution. Enfin, scannez aussi les manifestes de sécurité eux-mêmes (politiques Kyverno, ClusterRoles, webhooks) : une politique trop permissive ou un webhook en `failurePolicy: Ignore` annule une partie des contrôles précédents.

## 5.6 TP 5 — Chaîne logistique de bout en bout

**Objectif** : construire, scanner, signer, vérifier et bloquer.
**Durée** : 2 h 30. **Lab** : cluster kind, registre local, Kyverno, outils `kubectl`, `docker`, `cosign`, `trivy`, `syft` ou `grype`, `kube-linter`, `kubesec`, `helm` et `jq`.

### Préparation — cluster, registre local et Kyverno

Le TP utilise un registre local pour pouvoir pousser puis signer une image sans compte cloud. Créez un cluster kind dédié avec un miroir containerd pour `kind-registry:5000` :

```bash
kind create cluster --name cks-supply --config - <<'EOF'
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
containerdConfigPatches:
- |-
  [plugins."io.containerd.grpc.v1.cri".registry.mirrors."kind-registry:5000"]
    endpoint = ["http://kind-registry:5000"]
nodes:
- role: control-plane
EOF
kubectl cluster-info
kubectl get nodes
```

Démarrez le registre sur le réseau Docker `kind`, récupérez son IP et ajoutez son nom dans le DNS de l'hôte et des Pods. Le port `5001` côté hôte évite de modifier la configuration Docker pour un registre HTTP :

```bash
docker run -d --name kind-registry --network kind --restart=always \
  -p 127.0.0.1:5001:5000 registry:2
REG_IP=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' kind-registry)
echo "REG_IP=$REG_IP"
echo "$REG_IP kind-registry" | sudo tee -a /etc/hosts
curl -sS http://127.0.0.1:5001/v2/_catalog; echo
```

Autorisez `kind-registry` dans CoreDNS pour que les Pods (Kyverno) résolvent le registre. Sauvegardez la ConfigMap, ajoutez le bloc `hosts` puis redémarrez CoreDNS :

```bash
kubectl -n kube-system get cm coredns -o yaml > /tmp/coredns-orig.yaml
kubectl -n kube-system get cm coredns -o json | jq --arg ip "$REG_IP" '
  .data.Corefile |= sub("    forward \\. /etc/resolv.conf";
    "    hosts {\n      " + $ip + " kind-registry\n      fallthrough\n    }\n    forward . /etc/resolv.conf")' \
  | kubectl apply -f -
kubectl -n kube-system get cm coredns -o yaml | grep -A4 'hosts {'
kubectl -n kube-system rollout restart deployment/coredns
kubectl -n kube-system rollout status deployment/coredns --timeout=120s
```

Si le bloc `hosts` n'apparaît pas, éditez `kubectl -n kube-system edit cm coredns` et ajoutez manuellement :

```text
    hosts {
      172.18.0.x kind-registry
      fallthrough
    }
```

(remplacez l'IP par `$REG_IP`). Créez le namespace et vérifiez la résolution depuis un Pod :

```bash
kubectl create ns supply-lab
kubectl -n supply-lab run nettest --image=busybox:1.36 --restart=Never --rm \
  --command -- nslookup kind-registry
```

Installez Kyverno (Helm) et vérifiez les Pods du contrôleur :

```bash
helm repo add kyverno https://kyverno.github.io/kyverno/
helm repo update
helm install kyverno kyverno/kyverno -n kyverno --create-namespace --wait
kubectl -n kyverno get pods
kubectl get crd | grep kyverno | head
```

Préparez une image non-root dans le registre local (adaptez la version si besoin) :

```bash
docker pull nginxinc/nginx-unprivileged:1.27-alpine
docker tag nginxinc/nginx-unprivileged:1.27-alpine localhost:5001/app:1.0.0
docker push localhost:5001/app:1.0.0
DIGEST=$(docker inspect --format='{{index .RepoDigests 0}}' localhost:5001/app:1.0.0 | sed 's/.*@//')
echo "DIGEST=$DIGEST"
curl -sS http://127.0.0.1:5001/v2/app/tags/list; echo
```

Vérifiez les outils : `cosign version`, `trivy --version`, `kube-linter version`, `kubesec version` (ou installez-les avant le TP).

### Étape 1 — Analyser un mauvais manifeste

Créez un Pod volontairement dangereux et passez-le aux analyseurs :

```bash
cat > /tmp/bad-pod.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: bad
  namespace: supply-lab
spec:
  hostNetwork: true
  hostPID: true
  containers:
  - name: app
    image: nginx:latest
    securityContext:
      privileged: true
      runAsUser: 0
      allowPrivilegeEscalation: true
    volumeMounts:
    - name: host
      mountPath: /host
  volumes:
  - name: host
    hostPath:
      path: /
      type: Directory
EOF
kube-linter lint /tmp/bad-pod.yaml || true
kubesec scan /tmp/bad-pod.yaml || true
trivy config /tmp/bad-pod.yaml || true
kubectl -n supply-lab apply --dry-run=server -f /tmp/bad-pod.yaml || true
```

Notez les problèmes : tag mutable `:latest`, `privileged`, `hostNetwork`, `hostPID`, `hostPath`, UID 0, `allowPrivilegeEscalation: true`, absence de limites et de seccomp. Conservez les sorties dans `/tmp/rapport-avant.txt` si vous rédigez un rapport :

```bash
(kube-linter lint /tmp/bad-pod.yaml; kubesec scan /tmp/bad-pod.yaml; trivy config /tmp/bad-pod.yaml) > /tmp/rapport-avant.txt 2>&1 || true
```

### Étape 2 — Réécrire un manifeste durci

Créez un Pod conforme avec l'image du registre local, un digest (récupérez le digest réel, ne recopiez pas un exemple), des limites et un `securityContext` restrictif. Écrivez le manifeste dans `/tmp/good-pod.yaml` pour pouvoir le passer aux analyseurs :

```bash
cat > /tmp/good-pod.yaml <<EOF
apiVersion: v1
kind: Pod
metadata:
  name: good
  namespace: supply-lab
spec:
  automountServiceAccountToken: false
  securityContext:
    runAsNonRoot: true
    runAsUser: 101
    runAsGroup: 101
    fsGroup: 101
    seccompProfile:
      type: RuntimeDefault
  containers:
  - name: app
    image: kind-registry:5000/app@${DIGEST}
    ports:
    - containerPort: 8080
    securityContext:
      allowPrivilegeEscalation: false
      readOnlyRootFilesystem: true
      capabilities:
        drop: ["ALL"]
    resources:
      requests: { cpu: "50m", memory: "64Mi" }
      limits: { cpu: "250m", memory: "128Mi" }
    volumeMounts:
    - name: tmp
      mountPath: /tmp
    - name: cache
      mountPath: /var/cache/nginx
    - name: run
      mountPath: /var/run
  volumes:
  - name: tmp
    emptyDir: {}
  - name: cache
    emptyDir: {}
  - name: run
    emptyDir: {}
EOF
kubectl apply -f /tmp/good-pod.yaml
kubectl -n supply-lab get pod good -o wide
kubectl -n supply-lab describe pod good | tail -30
```

Si le Pod ne démarre pas, vérifiez que l'image se tire bien depuis le cluster :

```bash
kubectl -n supply-lab describe pod good | grep -A5 -E 'Events|Failed|ErrImage'
kubectl -n supply-lab get events --sort-by=.lastTimestamp | tail -20
```

Relancez les scanners sur le manifeste corrigé et comparez au mauvais manifeste :

```bash
kube-linter lint /tmp/good-pod.yaml || true
kubesec scan /tmp/good-pod.yaml || true
trivy config /tmp/good-pod.yaml || true
(kube-linter lint /tmp/good-pod.yaml; kubesec scan /tmp/good-pod.yaml; trivy config /tmp/good-pod.yaml) \
  > /tmp/rapport-apres.txt 2>&1 || true
diff -u /tmp/rapport-avant.txt /tmp/rapport-apres.txt | head -80 || true
```

Pour comparer avec un tag mutable, testez plus tard, une fois la politique Kyverno en place, un Pod avec `image: kind-registry:5000/app:1.0.0` : il doit être refusé par la règle de digest. Ne modifiez pas `/tmp/good-pod.yaml` pour cela, gardez-le comme référence durcie.

### Étape 3 — SBOM et scan de vulnérabilités

Générez une SBOM de l'image locale avec Trivy (ou Syft), puis analysez-la :

```bash
trivy image --insecure --format cyclonedx --output /tmp/sbom.cdx.json localhost:5001/app:1.0.0
python3 -m json.tool /tmp/sbom.cdx.json >/dev/null && echo "SBOM JSON valide"
trivy sbom /tmp/sbom.cdx.json --severity HIGH,CRITICAL | tee /tmp/trivy-sbom.txt
# Alternative Syft si installé :
# syft localhost:5001/app:1.0.0 -o spdx-json > /tmp/sbom.spdx.json
# grype sbom:/tmp/sbom.cdx.json | tee /tmp/grype.txt
```

Relevez au moins un composant et sa version dans la SBOM (`jq '.components[] | {name, version}' /tmp/sbom.cdx.json | head -40`) et explain either a HIGH/CRITICAL finding or why none is present. Utilisez `trivy image --insecure --severity HIGH,CRITICAL --ignore-unfixed localhost:5001/app:1.0.0` pour comparer. Une vulnérabilité sans correctif ne disparaît pas avec `--ignore-unfixed` : elle doit être documentée et atténuée.

### Étape 4 — Signer et vérifier avec cosign

Générez une paire de clés de lab hors du dépôt Git (mot de passe non interactif via `COSIGN_PASSWORD`) et signez l'image par digest :

```bash
mkdir -p /tmp/cosign-lab
export COSIGN_PASSWORD='lab-only-password'
(cd /tmp/cosign-lab && cosign generate-key-pair)
ls -l /tmp/cosign-lab/cosign.key /tmp/cosign-lab/cosign.pub
cosign sign --yes --key /tmp/cosign-lab/cosign.key --allow-insecure-registry --tlog-upload=false \
  "localhost:5001/app@${DIGEST}"
cosign verify --key /tmp/cosign-lab/cosign.pub --allow-insecure-registry --insecure-ignore-tlog=true \
  "localhost:5001/app@${DIGEST}"
```

Depuis cosign v2, `--tlog-upload=false` évite d'écrire dans Rekor, ce qui impose `--insecure-ignore-tlog=true` à la vérification (la signature elle-même reste pleinement vérifiée). Avec cosign v3, vérifiez `cosign sign --help` / `cosign verify --help` : selon la version, ajoutez `--use-signing-config=false --new-bundle-format=false` pour conserver ce format de signature hors ligne, et adaptez les noms de flags.

La vérification doit afficher les claims et le digest. Vérifiez qu'une image non signée ou un mauvais digest échoue :

```bash
# Exemple d'un autre digest (invalide pour le registre) : la vérification doit échouer
FAKE_DIGEST=sha256:0000000000000000000000000000000000000000000000000000000000000000
cosign verify --key /tmp/cosign-lab/cosign.pub --allow-insecure-registry --insecure-ignore-tlog=true \
  "localhost:5001/app@${FAKE_DIGEST}" || echo "vérification échouée (attendu)"
# Vérifier que la signature est stockée dans le registre
curl -sS http://127.0.0.1:5001/v2/app/tags/list; echo
```

Pour tester une identité différente, générez une seconde paire, signez une autre image dans le registre local, puis vérifiez-la avec la première clé publique : la vérification doit échouer.

```bash
mkdir -p /tmp/cosign-lab2
(cd /tmp/cosign-lab2 && cosign generate-key-pair)
docker tag nginxinc/nginx-unprivileged:1.27-alpine localhost:5001/other:1.0.0
docker push localhost:5001/other:1.0.0
OTHER=$(docker inspect --format='{{index .RepoDigests 0}}' localhost:5001/other:1.0.0 | sed 's/.*@//')
echo "OTHER=$OTHER"
cosign sign --yes --key /tmp/cosign-lab2/cosign.key --allow-insecure-registry --tlog-upload=false \
  "localhost:5001/other@${OTHER}"
cosign verify --key /tmp/cosign-lab/cosign.pub --allow-insecure-registry --insecure-ignore-tlog=true \
  "localhost:5001/other@${OTHER}" || echo "identité différente rejetée (attendu)"
```

En production, ne stockez jamais la clé privée dans Git ; utilisez KMS/HSM ou keyless avec une identité OIDC et des contraintes strictes (`--certificate-identity`, `--certificate-oidc-issuer`).

### Étape 5 — Politique Kyverno : digest, registre et signature

Créez une politique limitée au namespace `supply-lab` (ne l'appliquez pas à `kube-system`). Le mode initial est `Audit`, pour observer avant de bloquer :

```bash
kubectl apply -f - <<EOF
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: supply-chain-baseline
spec:
  background: false
  rules:
  - name: allowed-registry-and-digest
    match:
      any:
      - resources:
          kinds: ["Pod"]
          namespaces: ["supply-lab"]
    validate:
      failureAction: Audit
      message: "Image depuis kind-registry:5000, référencée par digest sha256."
      pattern:
        spec:
          containers:
          - image: "kind-registry:5000/*@sha256:*"
  - name: verify-signature
    match:
      any:
      - resources:
          kinds: ["Pod"]
          namespaces: ["supply-lab"]
    verifyImages:
    - imageReferences: ["kind-registry:5000/*"]
      failureAction: Audit
      imageRegistryCredentials:
        allowInsecureRegistry: true
      attestors:
      - entries:
        - keys:
            publicKeys: |-
$(sed 's/^/              /' /tmp/cosign-lab/cosign.pub)
            rekor:
              ignoreTlog: true
EOF
kubectl get clusterpolicy supply-chain-baseline -o yaml | head -80
```

Cette syntaxe `failureAction` par règle est la forme actuelle (Kyverno ≥ 1.13) ; sur une version plus ancienne, remplacez-la par `spec.validationFailureAction: Audit`. Si l'API refuse la politique, lisez le message (le schéma `verifyImages` et `imageRegistryCredentials` varie selon la version de Kyverno) et adaptez les champs selon le CRD installé. `rekor.ignoreTlog: true` est nécessaire ici car la signature a été produite avec `--tlog-upload=false`. À partir de Kyverno 1.19, `ClusterPolicy` (`kyverno.io/v1`) est déprécié au profit des politiques CEL (`ValidatingPolicy`, `ImageValidatingPolicy`) : vérifiez la version du chart et adaptez le schéma si `ClusterPolicy` n'est plus accepté. Vérifiez que la politique est `Ready` :

```bash
kubectl get clusterpolicy
kubectl -n kyverno logs deploy/kyverno-admission-controller --tail=40 2>/dev/null || kubectl -n kyverno logs deploy/kyverno-admission-controller -c kyverno --tail=40
```

Testez un Pod avec une image non signée **par digest** : en `Audit`, il doit être créé et un rapport doit signaler l'échec de vérification. Récupérez le digest non signé avant signature (ou créez une seconde image non signée dans un autre dépôt) :

```bash
docker tag nginxinc/nginx-unprivileged:1.27-alpine localhost:5001/unsigned:1.0.0
docker push localhost:5001/unsigned:1.0.0
UNSIGNED=$(docker inspect --format='{{index .RepoDigests 0}}' localhost:5001/unsigned:1.0.0 | sed 's/.*@//')
kubectl -n supply-lab run unsigned --image="kind-registry:5000/unsigned@${UNSIGNED}" --restart=Never || true
kubectl -n supply-lab get policyreport,clusterpolicyreport -A 2>/dev/null | head -20
kubectl -n supply-lab describe policyreport 2>/dev/null | head -60
```

Passez la politique en `Enforce` et testez les trois cas : image non signée, image par tag, registre non autorisé :

```bash
kubectl patch clusterpolicy supply-chain-baseline --type=json -p='[
  {"op":"replace","path":"/spec/rules/0/validate/failureAction","value":"Enforce"},
  {"op":"replace","path":"/spec/rules/1/verifyImages/0/failureAction","value":"Enforce"}
]'
kubectl get clusterpolicy supply-chain-baseline \
  -o jsonpath='{.spec.rules[0].validate.failureAction}{" / "}{.spec.rules[1].verifyImages[0].failureAction}{"\n"}'
kubectl -n supply-lab delete pod unsigned --ignore-not-found
kubectl -n supply-lab run unsigned --image="kind-registry:5000/unsigned@${UNSIGNED}" --restart=Never || echo "refusé (attendu : non signé)"
kubectl -n supply-lab run latest-tag --image=kind-registry:5000/app:1.0.0 --restart=Never || echo "refusé (attendu : pas de digest)"
kubectl -n supply-lab run wrong-registry --image=docker.io/library/nginx:latest --restart=Never || echo "refusé (attendu : registre non autorisé)"
```

Enfin, testez l'image signée par digest avec le manifeste durci. Remplacez `good` par un nom neuf pour qu'il soit admis par la politique :

```bash
kubectl apply -f - <<EOF
apiVersion: v1
kind: Pod
metadata:
  name: signed-good
  namespace: supply-lab
spec:
  automountServiceAccountToken: false
  securityContext:
    runAsNonRoot: true
    runAsUser: 101
    runAsGroup: 101
    fsGroup: 101
    seccompProfile:
      type: RuntimeDefault
  containers:
  - name: app
    image: kind-registry:5000/app@${DIGEST}
    securityContext:
      allowPrivilegeEscalation: false
      readOnlyRootFilesystem: true
      capabilities:
        drop: ["ALL"]
    resources:
      requests: { cpu: "50m", memory: "64Mi" }
      limits: { cpu: "250m", memory: "128Mi" }
    volumeMounts:
    - name: tmp
      mountPath: /tmp
    - name: cache
      mountPath: /var/cache/nginx
    - name: run
      mountPath: /var/run
  volumes:
  - name: tmp
    emptyDir: {}
  - name: cache
    emptyDir: {}
  - name: run
    emptyDir: {}
EOF
kubectl -n supply-lab get pod signed-good
kubectl -n supply-lab describe pod signed-good | tail -20
```

Si l'image signée est refusée, vérifiez que Kyverno résout `kind-registry:5000` (CoreDNS), que le registre est joignable depuis le Pod Kyverno et que `allowInsecureRegistry` est accepté par votre version. Testez la résolution depuis un Pod :

```bash
kubectl -n supply-lab run nettest2 --rm --restart=Never --image=busybox:1.36 \
  --command -- sh -c 'nslookup kind-registry; wget -qO- http://kind-registry:5000/v2/ || true'
```

### Étape 6 — Refuser les registres non autorisés

La règle `allowed-registry-and-digest` couvre déjà le registre autorisé. Pour isoler le contrôle de registre, créez un namespace `registry-lab` (hors de la première politique) et une politique séparée en `Audit` puis en `Enforce` :

```bash
kubectl create ns registry-lab
kubectl apply -f - <<'EOF'
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: allowed-registries
spec:
  background: false
  rules:
  - name: only-kind-registry
    match:
      any:
      - resources:
          kinds: ["Pod"]
          namespaces: ["registry-lab"]
    validate:
      failureAction: Audit
      message: "Seul kind-registry:5000 est autorisé."
      pattern:
        spec:
          containers:
          - image: "kind-registry:5000/*"
EOF
kubectl -n registry-lab run wrong-registry-2 --image=docker.io/library/nginx:latest --restart=Never || true
kubectl patch clusterpolicy allowed-registries --type=json \
  -p='[{"op":"replace","path":"/spec/rules/0/validate/failureAction","value":"Enforce"}]'
kubectl -n registry-lab run wrong-registry-3 --image=docker.io/library/nginx:latest --restart=Never || echo "refusé (attendu)"
kubectl -n registry-lab run allowed-registry --image="kind-registry:5000/app@${DIGEST}" --restart=Never || true
```

Le Pod `allowed-registry` peut échouer au pull ou au scheduling pour d'autres raisons (image non signée, ressources, etc.) : l'important est que l'admission ne le refuse pas pour cause de registre. Pour éviter toute ambiguïté, supprimez la première politique le temps de ce test si elle s'applique encore à ce namespace, ou utilisez un namespace distinct comme ci-dessus. Nettoyez le Pod de test s'il a été créé : `kubectl -n registry-lab delete pod allowed-registry --ignore-not-found`.

### Étape 7 — Rapport et limites

Rédigez un rapport court (une page) avec :

- ce que chaque contrôle prouve : SBOM (inventaire, pas intégrité), signature (intégrité et identité du signataire), provenance (origine du build), admission (application de la politique) ;
- ce qu'il ne prouve pas : une image signée peut contenir du code malveillant si le build est compromis ; une SBOM non signée peut être falsifiée ; une clé volée permet de signer ; un webhook indisponible peut bloquer les créations ;
- les mesures : provenance SLSA, isolation du runner, KMS/HSM ou keyless, politique en `Audit` avant `Enforce`, exemptions limitées, HA du webhook, journalisation des décisions ;
- ce qui reste à faire en CI : scanner avant push, refuser les secrets, générer et signer la SBOM, signer l'image par digest, épingler les digests dans GitOps.

### Nettoyage

```bash
# Si vous conservez le cluster, restaurer CoreDNS après avoir retiré le bloc hosts :
# kubectl -n kube-system get cm coredns -o yaml > /tmp/coredns-with-hosts.yaml
# (éditez le fichier pour retirer le bloc hosts, puis)
# kubectl -n kube-system replace -f /tmp/coredns-with-hosts.yaml
# kubectl -n kube-system rollout restart deployment/coredns
kubectl -n kube-system get cm coredns -o yaml | grep -A4 'hosts {' || true
# Supprimer les politiques et le namespace
kubectl delete clusterpolicy supply-chain-baseline allowed-registries --ignore-not-found
kubectl delete ns supply-lab registry-lab --ignore-not-found
# Registre local et cluster
docker rm -f kind-registry || true
kind delete cluster --name cks-supply || true
# Pensez à retirer la ligne kind-registry ajoutée à /etc/hosts
```

### Critères de réussite

- [ ] Une image minimale non-root est produite ou identifiée, avec digest.
- [ ] Une SBOM est générée et exploitée pour rechercher des vulnérabilités.
- [ ] La signature est vérifiée avec une identité attendue, et une image modifiée est rejetée.
- [ ] Une politique d'admission bloque une image non signée ou non conforme.
- [ ] Vous savez expliquer les limites de ces contrôles.

## 5.7 Quiz

1. Pourquoi un tag `:latest` est-il dangereux dans un manifeste, et que proposez-vous à la place ?
2. À quoi sert une SBOM et pourquoi ne bloque-t-elle pas une attaque ?
3. Quelle différence entre signature et provenance ?
4. Pourquoi le mode keyless de cosign repose-t-il sur OIDC et quelles vérifications faut-il faire ?
5. Pourquoi une politique d'admission qui vérifie les signatures peut-elle bloquer le cluster en cas de panne du contrôleur ?
6. Quels contrôles empêchent une image d'un registre public non approuvé d'être exécutée ?
7. Pourquoi `kubesec` ou `kube-linter` ne suffisent-ils pas à sécuriser le cluster ?

<details>
<summary>Réponses</summary>

1. Un tag est mutable : le registre peut pointer vers une image différente à tout moment, sans changement de manifeste. Utilisez un digest `image@sha256:...` verrouillé, mis à jour par un pipeline contrôlé et signé.
2. La SBOM inventorie composants et versions pour l'inventaire, la réponse à incident et le scan de vulnérabilités. Elle ne prouve pas l'absence de code malveillant ni l'intégrité de l'image ; elle doit être signée/associée au digest et complétée par la signature et les contrôles d'admission.
3. La signature prouve que l'artefact a été signé par une identité (et que le digest n'a pas changé). La provenance décrit l'origine et le processus de build (dépôt, commit, workflow, builder) ; elle peut être signée et liée au niveau SLSA.
4. Keyless s'appuie sur une identité OIDC obturée par Sigstore (Fulcio/Rekor) pour signer à la place d'une clé statique. À la vérification, il faut exiger l'identité (`--certificate-identity`) et l'émetteur (`--certificate-oidc-issuer`) attendus, sinon n'importe quelle identité valide pourrait signer.
5. Si le webhook de vérification est indisponible et que `failurePolicy: Fail`, l'admission refuse les créations (souvent les Pods système aussi). Il faut HA, timeouts, mise en cache, et exemptions très contrôlées pour les composants système.
6. Une politique d'admission qui whitelist les registres (préfixe ou domaine), exigeant un digest et/ou une signature ; un miroir interne des images approuvées ; un pare-feu sortant des nœuds limité au registre ; la revue des manifestes.
7. Ce sont des analyses statiques de motifs : elles ne voient pas les vulnérabilités de l'image à l'exécution, les secrets dynamiques, les comportements runtime, les politiques réseau effectives, ni les erreurs d'admission. Elles doivent être combinées à l'admission, au scan d'images, à la signature, aux politiques réseau et au runtime security.
</details>

# Module 6 — Monitoring, logging et sécurité runtime

**Durée** : 4 h · **Objectif** : journaliser les actions API, détecter les comportements anormaux, investiguer un Pod compromis et préserver les preuves.
**Prérequis** : modules 1 à 5, Linux (processus, `/proc`, `strace`), notions de réponse à incident.

## 6.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> **Ce qu'il faut déjà maîtriser** : modules 1 à 5, journalisation Kubernetes, `kubectl logs/describe/events`, notions SIEM et d'investigation (timeline, preuve, chaîne de custody). Comprendre ce qu'est un appel API et un appel système.
>
> | Terme | Définition précise | Piège / confusion fréquente |
> |---|---|---|
> | **Audit Kubernetes** | Journal configuré de requêtes API : qui, quoi, quand, résultat, niveau de détail | Ne voit pas l'exécution dans les Pods ni le trafic direct à etcd |
> | **Policy d'audit** | Règles (`omitStages`, `level`: `None`/`Metadata`/`Request`/`RequestResponse`, `resources`) | `RequestResponse` journalise les corps, y compris des secrets ; volume et sensibilité |
> | **Backend d'audit** | Destination des événements (`log`, `webhook`) | Un fichier local sur le nœud peut être modifié par un attaquant ; un webhook doit être résilient |
> | **Audit level / stages** | Niveau de détail et étapes (`RequestReceived`, `ResponseStarted`, `ResponseComplete`, `Panic`) | `Metadata` ne donne pas le contenu de la requête ; ne confondez pas avec les logs applicatifs |
> | **Falco** | Détection runtime par règles sur événements syscall/eBPF | Une règle déclenchée n'est pas une preuve d'incident sans corrélation |
> | **eBPF / tracepoints / kprobes** | Sondes noyau utilisées par les outils runtime | Coût et périmètre : tout n'est pas visible selon les capacités et le noyau |
> | **Règle Falco** | Condition sur événement + champs (`proc.name`, `fd.name`, `container.id`) + priorité | Faux positifs nombreux : ajustez avec listes blanches et exceptions revues |
> | **Détection comportementale** | Détecter une action anormale (shell, écriture dans `/etc`, connexion sortante, accès secrets) | Un attaquant patient imite les comportements normaux ; corrélez les signaux |
> | **Immuabilité / intégrité** | Empêcher ou détecter les modifications (rootfs lecture seule, IMA, vérification d'intégrité) | L'immuabilité d'une image ne protège pas contre une écriture dans un volume |
> | **Investigation forensique** | Collecte horodatée de preuves : snapshots, logs, traces, mémoire, réseau | Redémarrer ou supprimer un Pod peut détruire les preuves ; isolez d'abord |
> | **Chaîne de custody** | Traçabilité des preuves (qui, quand, hash, stockage) | Une capture sans hash ni journal n'est pas une preuve fiable |
> | **Isolation / quarantaine** | Retirer un Pod du service ou du réseau sans le détruire (cordon, taint, NetworkPolicy) | `kubectl delete pod` peut effacer l'état en mémoire utile à l'enquête |
> | **Post-incident / leçons** | Correction, détection, tests de non-régression | Sans suivi, la même compromission revient par le même chemin |
>
> **Analogie de départ** : l'audit API est le registre des visites au guichet ; Falco est la caméra de surveillance dans les couloirs ; les logs applicatifs sont les journaux des occupants ; l'investigation est la scène de crime qu'il faut figer avant de nettoyer.
>
> **Réflexe des 3 premières minutes** : 1) qualifier et corréler (Pod, nœud, identité, heure) ; 2) préserver (logs, audit, snapshot, événements) ; 3) contenir sans détruire (isoler réseau/service) ; 4) seulement ensuite remédier. Chaque scénario du TP 6 applique ce réflexe.

La sécurité runtime part d'une distinction : **prévenir** (empêcher une action dangereuse) et **détecter** (savoir qu'elle a eu lieu ou est en cours). Les contrôles statiques (RBAC, PSS, NetworkPolicy, admission) réduisent la surface, mais un conteneur légitime peut être compromis et agir avec ses droits. Il faut donc observer le comportement : processus lancés, appels système, connexions réseau, écritures de fichiers, chargements de modules, accès aux secrets et à l'API.

Les sources de télémétrie sont complémentaires : les **journaux d'audit Kubernetes** racontent qui a fait quelle action sur l'API ; les événements de kubelet et du runtime montrent les créations, suppressions et échecs ; **Falco** ou les agents eBPF observent les syscalls et les comportements avec des règles ; les métriques et traces applicatives donnent le contexte métier. Une **baseline** comportementale permet de distinguer l'activité normale (un processus qui lit ses fichiers de config) d'une anomalie (un shell lancé dans un conteneur, une connexion vers une IP inconnue, un montage de `/proc`).

La détection doit s'intégrer à une **réponse à incident** : triage, qualification, confinement (isoler le Pod, révoquer un jeton, bloquer un flux), collecte de preuves, éradication et postmortem. Les journaux doivent être protégés contre la modification (append-only, export hors du cluster, horodatage fiable). L'immutabilité des conteneurs et des nœuds facilite la détection et la récupération. Enfin, les alertes doivent être utiles : trop de faux positifs tuent la détection aussi sûrement qu'une absence de règles. Le module entraîne à écrire des règles, à les tester et à mener une investigation complète.

## 6.1 Journal d'audit Kubernetes

Le journal d'audit de l'apiserver enregistre les requêtes : qui (`user`, `groups`, `serviceAccount`), quoi (`verb`, `resource`, `namespace`, `name`), quand, depuis où (`sourceIPs`), et le résultat (`responseStatus`). Il ne journalise pas l'intérieur des conteneurs ; c'est le rôle des journaux applicatifs, de l'audit Linux et des sondes runtime.

Le pipeline d'audit comporte plusieurs étages : l'apiserver reçoit la requête et émet un événement à `RequestReceived`, puis selon la politique, il émet un événement à `ResponseStarted` et/ou `ResponseComplete`. Chaque événement traverse les règles de la politique dans l'ordre ; la **première règle qui correspond** détermine le niveau et les champs enregistrés, puis le traitement s'arrête (sauf si la règle a un `level: None` qui ignore l'événement). C'est pour cela que l'ordre des règles est important : une règle générale `level: Metadata` placée avant une règle spécifique `level: Request` pour les Secrets ou les Pods l'emportera et empêchera la règle spécifique de s'appliquer. Les événements sont ensuite mis en tampon et envoyés vers un backend : fichier local (`--audit-log-path`), webhook (`--audit-webhook-config-file`), ou les deux. Le tampon a une taille limitée ; si le backend est lent ou indisponible, l'apiserver peut perdre des événements ou, selon la configuration, bloquer les requêtes (`--audit-webhook-batch-max-wait`, `--audit-webhook-mode`). Un audit bien configuré doit donc surveiller les erreurs de backend, la taille des fichiers et l'espace disque : les journaux d'audit peuvent être volumineux, surtout avec `RequestResponse`, et un disque plein peut empêcher l'apiserver de démarrer ou de fonctionner.

Le niveau `Metadata` enregistre l'identité, le verbe, la ressource, le namespace, le nom, le code de réponse et les métadonnées de la requête, mais pas le corps. `Request` ajoute le corps de la requête (utile pour voir quel Role ou quel Pod a été créé), `RequestResponse` ajoute le corps de la réponse (utile pour l'investigation, mais dangereux pour les Secrets, les ConfigMaps et les objets volumineux). Même en `Metadata`, les noms de Secrets et les identités qui les lisent sont journalisés : c'est utile pour détecter un accès anormal, mais cela signifie que le journal d'audit lui-même est une source sensible à protéger. Ne mettez jamais `RequestResponse` sur `secrets` ou `serviceaccounts/token` : vous stockeriez le contenu des Secrets et des jetons en clair dans les journaux. Pour `pods/exec`, `Request` ou `RequestResponse` peut capturer la commande et la sortie selon le niveau, mais attention : le `exec` est un flux SPDY/websocket, et le contenu réel peut ne pas être intégralement présent dans l'événement d'audit ; ne comptez pas sur l'audit seul pour reconstituer une session interactive. Enfin, l'audit de l'apiserver ne voit pas les actions qui ne passent pas par l'API : accès SSH aux nœuds, accès direct à etcd, commandes dans un conteneur via le runtime, accès au stockage des journaux. Il doit être corrélé avec l'audit Linux (`auditd`), les journaux du runtime, les journaux applicatifs et les alertes runtime pour donner une vue complète.

### Activer l'audit

Dans le manifeste statique de l'apiserver (`/etc/kubernetes/manifests/kube-apiserver.yaml` sur kubeadm) ou les flags du composant :

```yaml
spec:
  containers:
  - name: kube-apiserver
    command:
    - kube-apiserver
    - --audit-policy-file=/etc/kubernetes/audit/policy.yaml
    - --audit-log-path=/var/log/kubernetes/audit.log
    - --audit-log-maxage=7
    - --audit-log-maxbackup=5
    - --audit-log-maxsize=100
    - --audit-log-format=json
    volumeMounts:
    - name: audit-policy
      mountPath: /etc/kubernetes/audit
      readOnly: true
    - name: audit-log
      mountPath: /var/log/kubernetes
  volumes:
  - name: audit-policy
    hostPath:
      path: /etc/kubernetes/audit
      type: DirectoryOrCreate
  - name: audit-log
    hostPath:
      path: /var/log/kubernetes
      type: DirectoryOrCreate
```

Sur un cluster managé, l'audit est configuré par le fournisseur (Cloud Audit Logs, AKS Audit, etc.) : vérifiez la rétention et l'accès. Sur kubeadm, pensez à sauvegarder la politique avec les manifestes et à vérifier que le volume est bien monté après redémarrage. L'apiserver redémarre automatiquement quand le manifeste change (kubelet surveille le répertoire) ; contrôlez les logs du conteneur et l'état du Pod `kube-apiserver-*`.

### Politique d'audit

Une politique définit des **niveaux** (`None`, `Metadata`, `Request`, `RequestResponse`) et des **étages** (`RequestReceived`, `ResponseStarted`, `ResponseComplete`, `Panic`). `Metadata` enregistre l'identité et la ressource sans le contenu ; `Request` ajoute le corps de la requête ; `RequestResponse` ajoute aussi la réponse (à éviter pour les Secrets et les gros objets).

```yaml
apiVersion: audit.k8s.io/v1
kind: Policy
omitStages:
- RequestReceived
rules:
# Les Secrets et tokens : ne jamais logger le contenu
- level: Metadata
  verbs: ["create", "update", "patch", "delete", "get", "list", "watch"]
  resources:
  - group: ""
    resources: ["secrets", "serviceaccounts/token", "configmaps"]
# Écritures sensibles : corps de requête
- level: Request
  verbs: ["create", "update", "patch", "delete", "deletecollection"]
  resources:
  - group: "rbac.authorization.k8s.io"
    resources: ["roles", "rolebindings", "clusterroles", "clusterrolebindings"]
  - group: ""
    resources: ["pods", "pods/exec", "pods/portforward", "services", "serviceaccounts"]
  - group: "admissionregistration.k8s.io"
    resources: ["validatingwebhookconfigurations", "mutatingwebhookconfigurations", "validatingadmissionpolicies"]
# Accès aux données sensibles : pas le contenu
- level: Metadata
  verbs: ["get", "list", "watch"]
  resources:
  - group: ""
    resources: ["secrets", "configmaps"]
# Tout le reste en métadonnées
- level: Metadata
  omitStages: ["RequestReceived"]
```

`RequestResponse` sur `pods/exec` peut capturer la commande demandée (utile en enquête) mais expose aussi ce qui passe ; adaptez selon votre politique de données. Les `ServiceAccount` sont le préfixe `system:serviceaccount:<namespace>:<nom>` ; les utilisateurs humains peuvent être des certificats ou des sujets OIDC.

```bash
sudo tail -f /var/log/kubernetes/audit.log | jq -c 'select(.verb=="create" and .objectRef.resource=="pods") | {user:.user.username,ns:.objectRef.namespace,name:.objectRef.name,code:.responseStatus.code,stage:.stageTimestamp}'
sudo jq -c 'select(.objectRef.resource=="pods/exec") | {user:.user.username,ns:.objectRef.namespace,pod:.objectRef.name}' /var/log/kubernetes/audit.log | tail
# Activités refusées
sudo jq -c 'select(.responseStatus.code>=400) | [.user.username,.verb,.objectRef.resource,.objectRef.namespace,.responseStatus.code] | @tsv' /var/log/kubernetes/audit.log | tail -20
```

> **À l'examen**
> Ajouter l'audit peut casser l'apiserver s'il manque le volume ou si la politique est invalide : l'apiserver ne démarre plus. Testez la politique dans un lab, vérifiez les logs du conteneur, sauvegardez le manifeste avant modification. Une politique trop verbeuse remplit le disque : activez la rotation (`maxage`, `maxbackup`, `maxsize`) et surveillez l'espace.

## 6.2 Détection runtime : Falco

Falco observe les appels système (via eBPF, module noyau ou sonde userspace) et évalue des règles. Il détecte par exemple : exécution d'un shell dans un conteneur, écriture dans `/etc` ou `/bin`, ouverture d'une connexion sortante suspecte, montage, élévation de privilèges, accès à `/var/run/docker.sock`, lecture de `/etc/shadow`.

Le pipeline Falco a deux parties : un **agent** par nœud (DaemonSet) qui capture les événements du noyau via un driver eBPF, un module noyau ou une sonde userspace, et un **moteur de règles** qui évalue chaque événement par rapport à des conditions (par exemple `spawned_process and container and proc.name=bash`). Quand une règle correspond, Falco émet une alerte avec les champs extraits (`container.name`, `k8s.pod.name`, `proc.cmdline`, `user.name`, etc.) vers une sortie : stdout, fichier, syslog, webhook, gRPC, Kafka, etc. Le driver est la partie la plus sensible au déploiement : `ebpf` nécessite un noyau récent et des permissions, `kmod` compile ou charge un module noyau, `modern_ebpf` est souvent le choix par défaut sur les noyaux récents, et `nodriver` n'observe rien (utile seulement pour tester les règles). Vérifiez dans les logs du DaemonSet le driver réellement chargé et les erreurs de sonde ; un Falco qui démarre mais n'a pas de driver ne détecte rien.

Les règles par défaut couvrent de nombreux comportements suspects mais génèrent aussi du bruit sur des workloads légitimes : un debugger, un agent de télémétrie, un conteneur qui lance un shell au démarrage, un script de sauvegarde qui écrit dans `/etc`. La bonne pratique est de déployer en mode observation, de mesurer le volume, de créer des exceptions ciblées par namespace, image ou processus, puis d'élever les règles à fort signal en alertes. Une exception trop large (`k8s.ns.name=production`) annule la détection ; préférez une condition sur le binaire ou le chemin exact, avec une date de revue. Falco ne bloque pas par défaut : il détecte et alerte. Pour bloquer, il faut une action de réponse (webhook vers un orchestrateur, Tetragon, politique d'admission, isolation réseau) ou un runtime qui refuse l'action ; ne confondez pas détection et prévention. Les alertes doivent être routées, dédupliquées et corrélées avec l'audit Kubernetes, les journaux applicatifs et les métriques, sinon elles ne seront pas traitées. Enfin, Falco lui-même est un composant à surveiller : vérifiez que le DaemonSet tourne sur tous les nœuds, que les règles n'ont pas été modifiées ou désactivées, et que la sortie n'est pas saturée ou supprimée par un attaquant.

### Déploiement et règles

```bash
helm repo add falcosecurity https://falcosecurity.github.io/charts
helm repo update
helm install falco falcosecurity/falco -n falco --create-namespace \
  --set driver.kind=ebpf --set tty=true
kubectl -n falco get pods
kubectl -n falco logs ds/falco | head -40
```

Exemple de règle personnalisée (syntaxe simplifiée ; adaptez à la version du chart et des CRD) :

```yaml
- rule: Shell dans un conteneur
  desc: Un shell interactif a été lancé dans un conteneur
  condition: >
    spawned_process and container and
    proc.name in (bash, sh, dash, zsh) and
    proc.pname in (runc, containerd-shim, dockerd)
  output: >
    Shell dans un conteneur (user=%user.name container=%container.name
    image=%container.image.repository cmd=%proc.cmdline pod=%k8s.pod.name ns=%k8s.ns.name)
  priority: WARNING
  tags: [container, shell, mitre_execution]
```

Les règles par défaut sont nombreuses ; commencez par un mode observation, créez des exceptions pour vos workloads légitimes (binaires de debug, télémétrie) et alertez sur les événements à fort signal. Un déploiement Falco doit être testé sur chaque type de nœud (kernel, architecture, runtime) ; les erreurs de sonde sont visibles dans les logs du DaemonSet.

```bash
# Test : lancer un shell dans un Pod doit déclencher une alerte
kubectl exec -it <pod> -- sh -c 'id; cat /etc/hostname'
kubectl -n falco logs ds/falco --tail=50 | grep -i shell
```

> **Piège**
> Falco alerte, il ne bloque pas par défaut (selon l'intégration). Pour bloquer, il faut une action (réponse automatique, policies d'admission, runtime sandbox) ou une intégration SOAR. Ne confondez pas détection et prévention. Les alertes doivent être routées, dédupliquées et corrélées avec l'audit et les journaux applicatifs.

## 6.3 Analyse comportementale et investigation

La sécurité runtime s'intéresse à ce que fait réellement une charge, au-delà de ce que dit son manifeste.

L'analyse comportementale repose sur une **baseline** : pour chaque type de workload, on observe d'abord les processus, ports, fichiers écrits, connexions sortantes et utilisateurs normaux, puis on alerte sur les déviations. Cette approche est plus robuste qu'une liste d'indicateurs statiques, car elle détecte des comportements inconnus (un binaire jamais vu, une connexion vers une destination rare) sans dépendre d'une signature. Elle a aussi ses limites : une baseline apprise sur un environnement bruité ou compromis peut intégrer l'attaquant ; un workload légitime qui change de version peut déclencher de fausses alertes ; un attaquant patient peut imiter le comportement normal. Il faut donc combiner plusieurs signaux et conserver un jugement humain. Les événements runtime sont volatils : un processus terminé, une connexion fermée ou un fichier supprimé disparaît rapidement. Collectez les alertes et les journaux en continu vers un stockage centralisé, synchronisez les horloges (NTP/chrony) pour pouvoir corréler les événements entre nœuds et avec l'audit Kubernetes, et horodatez les preuves dès leur collecte. Sans horloge fiable, une chronologie d'incident est difficile à reconstituer et peut être contestée.

L'investigation forensique doit préserver l'état avant de le modifier. Un `kubectl exec` crée un processus supplémentaire dans le conteneur, peut écrire dans `/tmp` ou dans les logs, et un attaquant peut détecter la session ou effacer des fichiers ; un `kubectl delete pod` détruit la preuve et peut laisser l'attaquant persister ailleurs (DaemonSet, CronJob, webhook, ServiceAccount, image). Privilégiez les copies : `kubectl get pod -o yaml`, journaux, audit, snapshot du volume ou du conteneur, capture réseau, inspection du nœud avec `crictl`, `ps`, `ss`, `lsof`. Isolez d'abord (cordonner le nœud, appliquer une NetworkPolicy de quarantaine, retirer le Pod du Service) sans supprimer, puis analysez hors ligne ou dans un environnement de test. Si vous devez exécuter une commande dans le conteneur, documentez-la et sachez qu'elle modifie l'état ; pour un conteneur sans shell ou pour éviter d'y écrire, utilisez un conteneur éphémère (`kubectl debug`) ou une copie de l'image. La réponse à incident suit un cycle : préparer, détecter/trier, confiner, éradiquer, récupérer, apprendre. Chaque étape doit laisser une trace et éviter de détruire des preuves utiles à la compréhension de l'attaque ou à la conformité. Enfin, vérifiez la persistance dans le cluster et hors du cluster : rôles et bindings créés récemment, webhooks ajoutés, ServiceAccounts ou Secrets modifiés, DaemonSets/CronJobs, images tirées, clés SSH ou unités systemd sur les nœuds. Un Pod compromis reconstruit sans rotation des identités ou sans correction de la cause initiale sera compromis à nouveau.

### Sources de signaux

- **Audit Kubernetes** : actions API, `exec`, `port-forward`, créations de rôles, accès aux Secrets.
- **Falco / Tetragon / runtime** : appels système, processus, réseau, montages.
- **Journaux applicatifs et système** : authentifications, erreurs, accès fichiers.
- **Métriques et flux réseau** : connexions inattendues, pics, destinations malveillantes (NetFlow, Cilium Hubble).
- **Intégrité de l'hôte** : modifications des binaires, unités systemd, fichiers de configuration, paquets.

### Modèle comportemental

Pour chaque workload, définissez un profil attendu : processus au démarrage (souvent un seul), ports en écoute, chemins écrits, destinations sortantes, utilisateurs. Une déviation (shell, `curl`, écriture dans `/usr/bin`, écoute sur un port inconnu, connexion vers une IP rare) est suspecte.

### Enquête sur un Pod suspect

```bash
# 1. Contexte et identité
kubectl -n prod get pod suspect -o wide
kubectl -n prod describe pod suspect
kubectl -n prod get pod suspect -o yaml > /tmp/suspect.yaml
# 2. Journal d'audit et événements
sudo jq -c 'select(.objectRef.name=="suspect") | {t:.stageTimestamp,u:.user.username,v:.verb,code:.responseStatus.code}' /var/log/kubernetes/audit.log | tail -30
kubectl -n prod get events --sort-by=.lastTimestamp | tail
# 3. Processus, réseau, fichiers dans le conteneur
kubectl -n prod exec suspect -- ps auxf
kubectl -n prod exec suspect -- ss -lntup
kubectl -n prod exec suspect -- find / -xdev -mmin -15 -type f 2>/dev/null | head
# 4. État du nœud et du runtime
crictl ps -a
crictl inspect <container-id> | jq '.info.pid, .info.runtimeSpec'
crictl logs <container-id> | tail -50
# 5. Preuves réseau
tcpdump -ni any 'host <pod-ip>' -w /tmp/suspect.pcap -c 200
```

Privilégiez les copies et les snapshots. L'`exec` modifie l'état du Pod (processus supplémentaires, fichiers temporaires) et un attaquant peut le détecter ou effacer des traces. Pour une analyse forensique, isolez le nœud ou le Pod (cordon, drain, NetworkPolicy de quarantaine, `kubectl label`), copiez les journaux et disques, puis analysez hors ligne. Un conteneur « éphémère » (`kubectl debug`) ou une copie du volume permet d'inspecter sans exécuter de binaire dans le conteneur suspect.

### Réponse à incident

1. **Préparer** : procédures, contacts, journaux centralisés, horloges synchronisées, accès de secours, sauvegardes.
2. **Détecter et trier** : alerte, périmètre, gravité, faux positif.
3. **Confiner** : isoler le Pod/nœud (`cordon`/`drain`), politique réseau deny, révoquer les ServiceAccounts/Secrets compromis, retirer un nœud du load balancer ; ne détruisez pas les preuves.
4. **Éradiquer** : reconstruire les nœuds/Pods à partir d'images saines (préférable au nettoyage), corriger la cause (image, RBAC, secret, politique), faire tourner les credentials.
5. **Récupérer** : redéployer, vérifier l'intégrité et la sécurité, surveiller étroitement.
6. **Apprendre** : chronologie, postmortem sans blâme, détections ajoutées, contrôles renforcés.

> **Piège**
> Supprimer immédiatement le Pod compromis détruit les preuves et peut laisser l'attaquant persister (DaemonSet, webhook, ServiceAccount, CronJob, secret, image). Avant de supprimer : snapshot, journaux, audit, inventaire des objets créés récemment, audit des rôles et webhooks. Puis vérifiez la persistance dans le cluster et hors du cluster.

## 6.4 Immuabilité et intégrité

- **Système de fichiers** : conteneurs en lecture seule quand c'est possible, jours de fichiers immuables (`chattr +i`) sur les binaires critiques de l'hôte, montages en lecture seule.
- **Hôte** : rootfs immuable (ostree, bottlerocket, Talos), mises à jour signées, vérification d'intégrité (AIDE, IMA), pas de SSH interactif si possible.
- **Kubernetes** : audit, admission, images signées, digests, politiques immuables (`ValidatingAdmissionPolicy`), contrôle des webhooks ; les webhooks sont des composants sensibles qui peuvent modifier toutes les créations.
- **Chaîne CI/CD** : builds reproductibles, provenance, signatures, environnements éphémères, séparation des rôles.
- **Journaux** : centralisation en écriture seule, rétention, horodatage fiable, protection contre la suppression par l'attaquant.

L'immuabilité se décline par couches. Au niveau du conteneur, `readOnlyRootFilesystem: true` empêche l'écriture dans la couche éphémère mais laisse les volumes inscriptibles ; il faut donc limiter les montages et définir des `defaultMode` restrictifs pour les Secrets et ConfigMaps. Au niveau du nœud, `chattr +i` (ou `+a` pour les journaux) empêche la modification ou la suppression de fichiers critiques même par root, mais peut être retiré par un root compromis avec les bons outils ; une image système immuable (ostree, Bottlerocket, Talos) rend la modification persistante plus difficile et facilite la reconstruction. IMA (Integrity Measurement Architecture) et dm-verity vérifient l'intégrité des fichiers au chargement ; ils ajoutent de la complexité et des contraintes de performance, mais rendent une altération détectable. Au niveau Kubernetes, les politiques d'admission et les ValidatingAdmissionPolicies peuvent protéger certains objets et refuser des modifications non autorisées ; les webhooks eux-mêmes sont sensibles, car un webhook compromis peut modifier toutes les créations ou désactiver un contrôle. Surveillez leur configuration, leurs certificats et leurs `failurePolicy`, et limitez qui peut les créer ou les modifier.

Vérifiez aussi les composants de surveillance eux-mêmes : un Falco désactivé, un DaemonSet de logs supprimé ou un webhook modifié peuvent aveugler la détection. Surveillez les modifications des ressources système (`kubectl get events`, audit, comparaison à l'état désiré).

## 6.5 TP 6 — Détecter et répondre

**Objectif** : activer l'audit, déclencher une détection runtime et mener une enquête.
**Durée** : 2 h 30. **Lab** : cluster kind avec accès `docker` aux nœuds, manifeste statique de l'apiserver accessible, `jq`, `curl`, `base64`, `helm`, Falco installable. Réutilisez le cluster des TP précédents ou créez-en un.

### Préparation

Créez le namespace d'enquête, identifiez les nœuds et vérifiez les outils :

```bash
kubectl create ns audit-lab
NODE_CP=$(kubectl get nodes -l node-role.kubernetes.io/control-plane -o jsonpath='{.items[0].metadata.name}')
NODE=$(kubectl get nodes -l '!node-role.kubernetes.io/control-plane' -o jsonpath='{.items[0].metadata.name}')
echo "NODE_CP=$NODE_CP NODE=$NODE"
kubectl get nodes -o wide
docker ps --format '{{.Names}}' | grep -E "$NODE_CP|$NODE"
jq --version
kubectl config current-context
kubectl get pods -n kube-system -o wide | grep -Ei 'calico|cilium|kindnet|flannel' || true
```

Ce TP exige un CNI qui **applique** les NetworkPolicy (la quarantaine de l'étape 4). Utilisez le cluster Calico du TP 1 ou créez un cluster kind avec `disableDefaultCNI: true` et Calico (voir TP 1, Préparation). Avec le CNI kindnet par défaut, les NetworkPolicy sont acceptées par l'API mais ne filtrent pas le trafic : le test de quarantaine échouerait. Vérifiez la présence de `calico-node` ou des pods `cilium` avant de continuer.

Le cluster kind expose l'apiserver dans le conteneur du nœud de contrôle (`$NODE_CP`) avec le manifeste statique `/etc/kubernetes/manifests/kube-apiserver.yaml`. Sur un cluster kubeadm, remplacez `docker exec "$NODE_CP"` par `sudo` sur le nœud du plan de contrôle. Sur un cluster managé, l'audit est généralement configuré par le fournisseur cloud : sautez l'édition de l'apiserver et utilisez les journaux d'audit du fournisseur.

### Étape 1 — Activer le journal d'audit

Écrivez une politique qui journalise les écritures RBAC/Pods en `Request` (avec le corps de requête) et les Secrets en `Metadata` uniquement (jamais leur contenu) :

```bash
cat > /tmp/audit-policy.yaml <<'EOF'
apiVersion: audit.k8s.io/v1
kind: Policy
omitStages:
- RequestReceived
rules:
- level: Metadata
  verbs: ["get", "list", "watch"]
  resources:
  - group: ""
    resources: ["secrets", "configmaps"]
- level: Request
  verbs: ["create", "update", "patch", "delete", "deletecollection"]
  resources:
  - group: ""
    resources: ["pods", "pods/exec", "pods/portforward", "serviceaccounts"]
  - group: "rbac.authorization.k8s.io"
    resources: ["roles", "rolebindings", "clusterroles", "clusterrolebindings"]
- level: Metadata
EOF
docker exec "$NODE_CP" mkdir -p /etc/kubernetes/audit /var/log/kubernetes
docker cp /tmp/audit-policy.yaml "$NODE_CP":/etc/kubernetes/audit/policy.yaml
docker exec "$NODE_CP" cat /etc/kubernetes/audit/policy.yaml | head -20
```

Sauvegardez le manifeste de l'apiserver **avant** de l'éditer :

```bash
docker exec "$NODE_CP" cp /etc/kubernetes/manifests/kube-apiserver.yaml \
  /root/kube-apiserver.audit.bak
docker exec "$NODE_CP" grep -nE 'command:|volumeMounts:|volumes:' \
  /etc/kubernetes/manifests/kube-apiserver.yaml
```

Éditez le manifeste statique (par exemple `docker exec -it "$NODE_CP" vi /etc/kubernetes/manifests/kube-apiserver.yaml`). Ajoutez les flags dans la section `command:` du conteneur `kube-apiserver`, les montages dans `volumeMounts:` du même conteneur et les volumes dans `volumes:` au niveau du `spec` du Pod :

```yaml
    - --audit-policy-file=/etc/kubernetes/audit/policy.yaml
    - --audit-log-path=/var/log/kubernetes/audit.log
    - --audit-log-maxage=7
    - --audit-log-maxbackup=5
    - --audit-log-maxsize=100
    - --audit-log-format=json
```

```yaml
    volumeMounts:
    - name: audit-policy
      mountPath: /etc/kubernetes/audit
      readOnly: true
    - name: audit-log
      mountPath: /var/log/kubernetes
```

```yaml
  volumes:
  - name: audit-policy
    hostPath:
      path: /etc/kubernetes/audit
      type: DirectoryOrCreate
  - name: audit-log
    hostPath:
      path: /var/log/kubernetes
      type: DirectoryOrCreate
```

Le kubelet recrée le conteneur apiserver dès que le fichier change. Attendez le retour de l'API et vérifiez les logs en cas d'échec :

```bash
kubectl wait --for=condition=Ready pod -n kube-system -l component=kube-apiserver --timeout=180s
kubectl get --raw='/readyz?verbose' | tail -10
docker exec "$NODE_CP" crictl ps | grep kube-apiserver
docker exec "$NODE_CP" sh -c 'ls -l /var/log/kubernetes/audit.log; tail -3 /var/log/kubernetes/audit.log'
```

Si l'API ne répond plus, inspectez les logs du conteneur apiserver et restaurez immédiatement la sauvegarde :

```bash
docker exec "$NODE_CP" crictl ps -a | grep kube-apiserver
# Remplacez <container-id> par l'identifiant du conteneur kube-apiserver en erreur
docker exec "$NODE_CP" crictl logs <container-id> 2>&1 | tail -80
docker exec "$NODE_CP" cp /root/kube-apiserver.audit.bak \
  /etc/kubernetes/manifests/kube-apiserver.yaml
kubectl wait --for=condition=Ready pod -n kube-system -l component=kube-apiserver --timeout=180s
```

Une fois l'audit actif, générez des événements contrôlés : création de Secret, RoleBinding et lecture de Secret :

```bash
kubectl -n audit-lab create secret generic app-secret \
  --from-literal=password='lab-only-password'
kubectl -n audit-lab create rolebinding demo-binding \
  --clusterrole=view --serviceaccount=audit-lab:default
kubectl -n audit-lab get secret app-secret -o jsonpath='{.data.password}{"\n"}' | base64 -d; echo
kubectl -n audit-lab get rolebinding demo-binding -o yaml | head -20
```

Copiez le journal sur l'hôte et extrayez les événements avec `jq` :

```bash
docker cp "$NODE_CP":/var/log/kubernetes/audit.log /tmp/audit.log
wc -l /tmp/audit.log
jq -c 'select(.verb=="create" and .objectRef.resource=="rolebindings") |
  {t:.stageTimestamp,user:.user.username,verb:.verb,ns:.objectRef.namespace,
   name:.objectRef.name,code:.responseStatus.code,hasRequest:(.requestObject!=null)}' \
  /tmp/audit.log | tail -5
jq -c 'select(.objectRef.resource=="secrets" and .objectRef.name=="app-secret") |
  {t:.stageTimestamp,user:.user.username,verb:.verb,level:.level,
   code:.responseStatus.code,hasResponse:(.responseObject!=null)}' \
  /tmp/audit.log | tail -5
jq -c 'select(.objectRef.resource=="secrets" and .verb=="create") |
  {user:.user.username,level:.level,hasRequest:(.requestObject!=null),
   hasResponse:(.responseObject!=null)}' /tmp/audit.log | tail -5
```

Attendu : les créations de RoleBinding/Pod/Secret apparaissent avec utilisateur, verbe, namespace, nom et code `201`/`200` ; les accès `get`/`list` aux Secrets sont au niveau `Metadata` sans `responseObject` (pas de contenu). Vérifiez qu'aucun mot de passe en clair n'est présent dans le journal :

```bash
grep -c 'lab-only-password' /tmp/audit.log || true
```

Le résultat doit être `0` (aucune fuite du Secret dans l'audit). Si la politique a journalisé le contenu, corrigez le niveau (`Metadata` pour les Secrets) avant de continuer.

### Étape 2 — Simuler un `exec` et identifier l'identité

Créez un Pod `agent` et exécutez une commande d'inspection compromise (lecture de `/etc/shadow`, tentative réseau) :

```bash
kubectl -n audit-lab run agent --image=busybox:1.36 --labels=app=agent \
  --command -- sleep 3600
kubectl -n audit-lab wait --for=condition=Ready pod/agent --timeout=90s
kubectl -n audit-lab exec agent -- sh -c \
  'id; cat /etc/shadow 2>/dev/null || echo shadow-denied; wget -qO- -T 2 http://example.com >/dev/null 2>&1 || true'
```

Retrouvez l'événement `pods/exec` dans le journal :

```bash
docker cp "$NODE_CP":/var/log/kubernetes/audit.log /tmp/audit.log
jq -c 'select(.objectRef.subresource=="exec") |
  {t:.stageTimestamp,user:.user.username,verb:.verb,ns:.objectRef.namespace,
   pod:.objectRef.name,code:.responseStatus.code,
   request:(.requestObject|tostring|.[0:240])}' /tmp/audit.log | tail -3
```

L'utilisateur affiché est celui qui a appelé l'API (votre compte kubeconfig ou un ServiceAccount). Pour voir un ServiceAccount dans l'audit, créez un SA `agent-sa`, donnez-lui le droit `get pods` et `create pods/exec`, puis exécutez l'`exec` avec son jeton :

```bash
kubectl -n audit-lab create sa agent-sa
kubectl apply -f - <<'EOF'
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: agent-exec
  namespace: audit-lab
rules:
- apiGroups: [""]
  resources: ["pods"]
  verbs: ["get", "list"]
- apiGroups: [""]
  resources: ["pods/exec"]
  verbs: ["create"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: agent-exec
  namespace: audit-lab
subjects:
- kind: ServiceAccount
  name: agent-sa
  namespace: audit-lab
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: Role
  name: agent-exec
EOF
TOKEN=$(kubectl -n audit-lab create token agent-sa --duration=15m)
APISERVER=$(kubectl config view --minify -o jsonpath='{.clusters[0].cluster.server}')
kubectl config view --raw --minify -o jsonpath='{.clusters[0].cluster.certificate-authority-data}' \
  | base64 -d > /tmp/kube-ca.crt
kubectl --kubeconfig=/dev/null --server="$APISERVER" \
  --certificate-authority=/tmp/kube-ca.crt --token="$TOKEN" \
  -n audit-lab exec agent -- id
docker cp "$NODE_CP":/var/log/kubernetes/audit.log /tmp/audit.log
jq -c 'select(.objectRef.subresource=="exec") |
  {user:.user.username,verb:.verb,pod:.objectRef.name,
   request:(.requestObject|tostring|.[0:200])}' /tmp/audit.log | tail -5
```

Vous devez voir `system:serviceaccount:audit-lab:agent-sa` pour le second `exec`, et le corps de requête contenant la commande (`["id"]`) grâce au niveau `Request`. Un `exec` journalisé en `Metadata` n'aurait pas la commande : c'est le compromis entre visibilité et volume/exposition de données.

### Étape 3 — Installer Falco et détecter un shell et une écriture dans `/etc`

Installez Falco avec Helm et une règle personnalisée. Créez un fichier de valeurs pour que l'installation soit reproductible :

```bash
helm repo add falcosecurity https://falcosecurity.github.io/charts
helm repo update
helm show values falcosecurity/falco | grep -n -A8 -E '^driver:|customRules' | head -40
cat > /tmp/falco-values.yaml <<'EOF'
driver:
  kind: modern_ebpf
tty: true
customRules:
  custom-rules.yaml: |-
    - rule: Ecriture dans etc par un conteneur
      desc: Un processus de conteneur ecrit dans /etc
      condition: >
        open_write and container and fd.name startswith /etc
      output: >
        Ecriture dans /etc (container=%container.name pod=%k8s.pod.name
        ns=%k8s.ns.name image=%container.image.repository cmd=%proc.cmdline
        file=%fd.name user=%user.name)
      priority: WARNING
      tags: [container, filesystem, mitre_persistence]
EOF
helm upgrade --install falco falcosecurity/falco -n falco --create-namespace \
  -f /tmp/falco-values.yaml
kubectl -n falco rollout status ds/falco --timeout=240s
kubectl -n falco get pods -o wide
```

Si le driver `modern_ebpf` échoue sur votre noyau, consultez les logs et les valeurs du chart :

```bash
kubectl -n falco get pods
FALCO_POD=$(kubectl -n falco get pods -l app.kubernetes.io/name=falco -o jsonpath='{.items[0].metadata.name}')
test -n "$FALCO_POD" || FALCO_POD=$(kubectl -n falco get pods -o jsonpath='{.items[0].metadata.name}')
echo "FALCO_POD=$FALCO_POD"
kubectl -n falco logs "$FALCO_POD" --tail=100
```

Adaptez `driver.kind` selon le message et les valeurs du chart (`ebpf`, `modern_ebpf`, `kmod`, `nodriver` pour un test sans sonde), puis relancez `helm upgrade`. Sur un cluster kind, le driver eBPF nécessite souvent des privilèges et un noyau compatible ; en cas de doute, utilisez `driver.kind=nodriver` pour valider au moins le déploiement et les règles, en notant que la détection runtime réelle n'est alors pas active.

Déclenchez les deux signaux : un shell dans `agent` et une écriture dans `/etc` (le rootfs de busybox est inscriptible) :

```bash
kubectl -n audit-lab exec agent -- sh -c 'id; touch /etc/falco-should-alert; sleep 1'
sleep 5
kubectl -n falco logs "$FALCO_POD" --since=2m | grep -iE 'shell|ecriture|/etc|warning|notice' | tail -30
```

Vous devez voir une alerte de type « Terminal shell in container » (règle par défaut, selon la version) et l'alerte « Ecriture dans etc par un conteneur » avec pod, namespace, image et commande. Si aucune alerte n'apparaît, vérifiez que le driver est actif, que le Pod `agent` est sur le même nœud que la sonde et que Falco reçoit les événements (logs du DaemonSet).

Ajoutez maintenant une exception pour un workload légitime. Créez un namespace `legit` avec un Pod qui écrit dans `/etc` au démarrage, puis modifiez la règle personnalisée pour exclure ce namespace. Le mécanisme le plus portable est de modifier la condition :

```bash
cat > /tmp/falco-values.yaml <<'EOF'
driver:
  kind: modern_ebpf
tty: true
customRules:
  custom-rules.yaml: |-
    - rule: Ecriture dans etc par un conteneur
      desc: Un processus de conteneur ecrit dans /etc hors namespace legit
      condition: >
        open_write and container and fd.name startswith /etc
        and not k8s.ns.name=legit
      output: >
        Ecriture dans /etc (container=%container.name pod=%k8s.pod.name
        ns=%k8s.ns.name image=%container.image.repository cmd=%proc.cmdline
        file=%fd.name user=%user.name)
      priority: WARNING
      tags: [container, filesystem, mitre_persistence]
EOF
helm upgrade falco falcosecurity/falco -n falco -f /tmp/falco-values.yaml
kubectl -n falco rollout status ds/falco --timeout=240s
kubectl create ns legit
kubectl -n legit run config-init --image=busybox:1.36 --labels=app=config-init \
  --command -- sh -c 'touch /etc/legit-config; sleep 3600'
kubectl -n legit wait --for=condition=Ready pod/config-init --timeout=90s
FALCO_POD=$(kubectl -n falco get pods -l app.kubernetes.io/name=falco -o jsonpath='{.items[0].metadata.name}')
test -n "$FALCO_POD" || FALCO_POD=$(kubectl -n falco get pods -o jsonpath='{.items[0].metadata.name}')
sleep 5
kubectl -n falco logs "$FALCO_POD" --since=2m | grep -iE 'legit|Ecriture dans' | tail -20 || true
kubectl -n audit-lab exec agent -- sh -c 'touch /etc/falco-should-alert-2; sleep 1'
sleep 5
kubectl -n falco logs "$FALCO_POD" --since=2m | grep -iE 'audit-lab|Ecriture dans' | tail -20
```

Attendu : l'écriture dans `legit` ne déclenche pas la règle personnalisée, l'écriture dans `audit-lab` la déclenche. Les exceptions réelles doivent être étroites (namespace + label + nom de binaire) et revues ; ne désactivez jamais la règle globalement. Les champs `k8s.ns.name`, `k8s.pod.name` et la syntaxe des exceptions varient selon la version de Falco : adaptez selon les règles par défaut (`/etc/falco/falco_rules.yaml`) et `kubectl -n falco logs`.

### Étape 4 — Collecter les preuves et mettre en quarantaine

Traitez `agent` comme un Pod suspect. Créez un répertoire d'enquête sur votre poste et collectez les preuves **sans supprimer** le Pod :

```bash
mkdir -p /tmp/ir
kubectl -n audit-lab get pod agent -o yaml > /tmp/ir/agent.yaml
kubectl -n audit-lab describe pod agent > /tmp/ir/agent.describe
kubectl -n audit-lab get events --sort-by=.lastTimestamp > /tmp/ir/events.txt
kubectl -n audit-lab logs agent --tail=300 > /tmp/ir/logs.txt 2>&1 || true
kubectl -n audit-lab exec agent -- sh -c \
  'echo "=== id"; id; echo "=== ps"; ps -ef; echo "=== sockets"; (ss -lntup || netstat -lntup) 2>/dev/null; echo "=== fichiers recents"; find / -xdev -mmin -60 -type f 2>/dev/null | head -50' \
  > /tmp/ir/runtime.txt 2>&1
docker cp "$NODE_CP":/var/log/kubernetes/audit.log /tmp/ir/audit.log
cp /tmp/ir/audit.log /tmp/ir/audit-copy.log
ls -lh /tmp/ir
head -40 /tmp/ir/runtime.txt
```

Confinez maintenant le Pod par une politique réseau de quarantaine, puis vérifiez que son trafic est bloqué :

```bash
kubectl apply -f - <<'EOF'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: quarantine-agent
  namespace: audit-lab
spec:
  podSelector:
    matchLabels:
      app: agent
  policyTypes: ["Ingress", "Egress"]
EOF
kubectl -n audit-lab get networkpolicy quarantine-agent -o yaml | head -30
kubectl -n audit-lab exec agent -- sh -c \
  'wget -qO- -T 2 http://example.com >/dev/null 2>&1 && echo reseau-ouvert || echo reseau-bloque'
kubectl -n audit-lab get pod agent -o yaml > /tmp/ir/agent-after.yaml
```

La sortie doit être `reseau-bloque`. La quarantaine empêche le Pod de communiquer, mais ne supprime pas le processus ni les preuves : ne supprimez le Pod qu'après le snapshot et la collecte. Dans un vrai incident, copiez les journaux, l'audit, l'état du runtime et, si nécessaire, le snapshot du volume et du nœud (`crictl inspect`, snapshot disque, `kubectl get pod -o yaml`, événements) sur un support protégé avant toute suppression. Faites ensuite un snapshot du nœud ou du volume, supprimez le Pod, révoquez les jetons/Secrets accessibles, mettez à jour l'image et recréez le workload depuis une source saine. Ne réutilisez pas un nœud potentiellement compromis sans le reconstruire.

Vérifiez l'audit après les opérations de quarantaine : la création de la NetworkPolicy doit être journalisée (ou, si elle n'est pas dans les ressources de votre politique, adaptez la politique d'audit pour inclure `networkpolicies`), et le `get pod`/`exec` du Pod reste visible :

```bash
jq -c 'select(.objectRef.resource=="networkpolicies") |
  {user:.user.username,verb:.verb,ns:.objectRef.namespace,name:.objectRef.name,code:.responseStatus.code}' \
  /tmp/audit.log | tail -5 || true
```

### Étape 5 — Immuabilité du système de fichiers

Créez un Pod avec `readOnlyRootFilesystem: true`, puis testez les écritures :

```bash
kubectl apply -f - <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: ro
  namespace: audit-lab
spec:
  securityContext:
    runAsNonRoot: true
    runAsUser: 10001
    runAsGroup: 10001
    seccompProfile:
      type: RuntimeDefault
  containers:
  - name: app
    image: busybox:1.36
    command: ["sh", "-c", "sleep 3600"]
    securityContext:
      allowPrivilegeEscalation: false
      readOnlyRootFilesystem: true
      capabilities:
        drop: ["ALL"]
EOF
kubectl -n audit-lab wait --for=condition=Ready pod/ro --timeout=90s
kubectl -n audit-lab exec ro -- sh -c \
  'touch /tmp/blocked 2>&1 || echo "ecriture rootfs refusee"; touch /dev/shm/ok 2>&1 || true'
kubectl -n audit-lab get pod ro -o jsonpath='{.spec.containers[0].securityContext.readOnlyRootFilesystem}{"\n"}'
```

Sous busybox non-root, l'écriture dans `/tmp` peut échouer pour permission ou pour système de fichiers en lecture seule : lisez le message (`Read-only file system` ou `Permission denied`). Testez les attributs immuables sur l'hôte si votre système de fichiers les supporte (souvent pas dans kind/overlayfs) :

```bash
docker exec "$NODE" sh -c \
  'touch /tmp/immutable-test && chattr +i /tmp/immutable-test && lsattr /tmp/immutable-test; \
   rm -f /tmp/immutable-test || echo "suppression refusee (attendu)"; \
   chattr -i /tmp/immutable-test 2>/dev/null; rm -f /tmp/immutable-test'
```

Si `chattr` échoue avec `Operation not supported` ou une erreur de permission, indiquez que le système de fichiers du lab ne le permet pas et décrivez la vérification attendue sur un ext4/xfs réel (`chattr +i`, `lsattr`, échec de `rm` même avec root). Les attributs immuables sur l'hôte protègent les binaires et configurations critiques ; ils ne remplacent pas un rootfs de conteneur en lecture seule, ni l'audit, ni les journaux centralisés.

### Étape 6 — Chronologie, persistance et rapport d'incident

Recherchez les objets récents et les mécanismes de persistance que l'attaquant aurait pu créer :

```bash
kubectl get pods,deployments,daemonsets,cronjobs,jobs -A \
  --sort-by=.metadata.creationTimestamp | tail -25
kubectl get roles,rolebindings,clusterroles,clusterrolebindings -A \
  --sort-by=.metadata.creationTimestamp | tail -25
kubectl get validatingwebhookconfigurations,mutatingwebhookconfigurations \
  -o custom-columns=NAME:.metadata.name,CREATED:.metadata.creationTimestamp
kubectl get secrets -A --sort-by=.metadata.creationTimestamp | tail -20
kubectl get crd --sort-by=.metadata.creationTimestamp | tail -20
kubectl get events -A --sort-by=.lastTimestamp | tail -40
```

Vérifiez aussi les objets système et l'hôte (clés SSH, unités systemd, binaires, sockets) :

```bash
docker exec "$NODE" sh -c \
  'echo "=== processus"; ps -eo pid,user,comm,args --sort=-pid | head -30; \
   echo "=== sockets"; ss -lntup; \
   echo "=== unités récentes"; systemctl list-units --type=service --state=running --no-pager | head -30; \
   echo "=== clés autorisées"; ls -la /root/.ssh /home/*/.ssh 2>/dev/null'
```

Rédigez un mini-rapport d'incident (même en lab) avec les rubriques suivantes :

1. **Détection** : heure UTC, alerte Falco, événement d'audit (`user.username`, `verb`, `pod`, `sourceIPs`), périmètre initial.
2. **Confinement** : quarantaine réseau, cordon éventuel du nœud, révocation des identités, décision de ne pas supprimer avant collecte.
3. **Preuves** : chemin des fichiers collectés (`/tmp/ir/...`), horodatage, intégrité (hash SHA-256 des fichiers), lacunes de journalisation.
4. **Éradication** : image reconstruite et signée, Pod supprimé, nœud reconstruit, jetons/Secrets tournés, objets persistants supprimés.
5. **Récupération** : redéploiement depuis une source saine, vérifications, surveillance renforcée.
6. **Leçons** : détection ajoutée, règle d'audit/Falco, exception, contrôle préventif manquant, responsabilités.

Commandes utiles pour horodater et hasher les preuves :

```bash
date -u +%Y-%m-%dT%H:%M:%SZ | tee /tmp/ir/collected-at.txt
sha256sum /tmp/ir/* | tee /tmp/ir/SHA256SUMS
```

Citez au moins trois mécanismes de persistance à vérifier : CronJob, DaemonSet, webhook d'admission, RoleBinding/ClusterRoleBinding, Secret/ConfigMap, CRD, unité systemd ou clé SSH sur l'hôte, modification de l'audit ou de Falco. Un Pod compromis peut avoir créé d'autres objets avant sa détection ; la suppression du Pod seul ne suffit pas.

### Nettoyage

```bash
# Retirer les ressources de lab
kubectl delete ns audit-lab legit --ignore-not-found
helm uninstall falco -n falco || true
kubectl delete ns falco --ignore-not-found
# Restaurer éventuellement le manifeste de l'apiserver sans audit (optionnel en lab)
# docker exec "$NODE_CP" cp /root/kube-apiserver.audit.bak /etc/kubernetes/manifests/kube-apiserver.yaml
# kubectl wait --for=condition=Ready pod -n kube-system -l component=kube-apiserver --timeout=180s
```

### Critères de réussite

- [ ] L'audit est actif et les événements clés sont retrouvés dans le journal.
- [ ] Une exécution de shell est détectée par une règle runtime.
- [ ] Les preuves sont collectées avant toute suppression.
- [ ] Le confinement réseau est appliqué et vérifié.
- [ ] La chronologie distingue détection, confinement, éradication et récupération.

## 6.6 Quiz

1. Quels champs du journal d'audit permettent de savoir **qui** a fait **quoi** et avec quel résultat ?
2. Pourquoi `RequestResponse` est-il déconseillé pour les Secrets ?
3. Que se passe-t-il si la politique d'audit ou ses volumes sont mal configurés sur l'apiserver ?
4. Pourquoi Falco ne suffit-il pas à empêcher une attaque ?
5. Pourquoi `kubectl exec` peut-il compromettre une enquête forensique ?
6. Citez quatre mécanismes de persistance d'un attaquant dans un cluster.
7. Pourquoi faut-il sauvegarder l'audit, les logs et les images avant de supprimer un Pod suspect ?
8. Pourquoi un conteneur en lecture seule n'empêche-t-il pas toutes les attaques ?

<details>
<summary>Réponses</summary>

1. `user.username` (et `user.groups`, `impersonatedUser`), `verb`, `objectRef.resource`/`namespace`/`name`, `requestURI`, `sourceIPs`, `stageTimestamp`, `responseStatus.code`. Le contenu dépend du niveau (`Metadata`, `Request`, `RequestResponse`).
2. Il enregistre le corps de la réponse, c'est-à-dire la valeur du Secret en clair, ce qui contredit la protection du secret et peut le diffuser dans les journaux, sauvegardes et SIEM. Utilisez `Metadata` ou `Request` sans réponse.
3. L'apiserver peut échouer à démarrer (fichier de politique introuvable/invalide, volume manquant), rendant le cluster indisponible. Sauvegardez et testez ; vérifiez les logs et l'état du Pod apiserver.
4. Falco observe et alerte ; il ne bloque pas nécessairement l'action et ne couvre pas tout (couches absentes, règles non écrites, contournement, accès direct au nœud). Il faut des contrôles préventifs, un sandbox, des politiques et une réponse automatisée ou humaine.
5. `exec` crée des processus et fichiers, modifie l'état et peut alerter l'attaquant. Il faut privilégier des copies/snapshots, ou analyser une copie hors ligne ; l'exec reste utile pour un premier tri mais doit être documenté.
6. DaemonSet, CronJob, webhook d'admission, ServiceAccount/RoleBinding, Secret, ConfigMap systemd sur l'hôte, image de conteneur piégée, modification de l'audit/Falco, clé SSH ajoutée. Vérifiez aussi les objets créés récemment et les CRD.
7. Ils disparaissent avec le Pod ou le nœud (logs éphémères, état mémoire) et l'attaquant peut les effacer ; sans preuves, pas de chronologie, pas de périmètre, pas d'apprentissage. Le snapshot du disque et les journaux centralisés permettent l'analyse ultérieure.
8. Elle bloque les écritures dans le rootfs du conteneur, mais pas les volumes inscriptibles, les réseaux, les exploits mémoire, l'élévation de privilèges, les appels autorisés par seccomp/capabilities, ni les attaques sur l'hôte. C'est une mesure parmi d'autres.
</details>

# À retenir — CKS — Kubernetes Security Specialist

Cette fiche résume les réflexes attendus avant l'examen CKS (*Certified Kubernetes Security Specialist*) ou un audit. Elle ne remplace pas les TP : on durcit, on teste autorisé et refusé, puis on prouve le résultat. Dans un hedge fund, un cluster compromis expose stratégies et clés d'API.

## Les notions expliquées simplement

### 1. Surface d'attaque et durcissement de l'hôte
Un cluster expose le **plan de contrôle** (*API server*, **etcd** le stockage clé-valeur, le scheduler), les **nœuds** (kubelet, runtime) et les **charges** (Pods). Le **CIS Benchmark** (*Center for Internet Security*) liste des réglages sûrs, vérifiés par **kube-bench**. **Analogie** : un immeuble avec réception, gardiens et appartements ; chaque porte mal fermée ouvre l'étage. **Pourquoi ça compte** : un kubelet exposé ou un Pod privilégié suffit à prendre le cluster.

### 2. RBAC, ServiceAccounts et accès à l'API
Le **RBAC** (*Role-Based Access Control*) accorde des verbes sur des ressources via des **Role**/**ClusterRole** et des **RoleBinding**/**ClusterRoleBinding**. Un **ServiceAccount** est l'identité d'un Pod auprès de l'API ; son jeton est monté par défaut, sauf `automountServiceAccountToken: false` ou jeton projeté à durée courte. **Analogie** : un badge nominatif et une liste de portes ; l'authentification dit qui vous êtes, l'autorisation ce que vous pouvez faire. **Pourquoi ça compte** : un jeton volé avec `get secrets` ou `cluster-admin` donne le cluster ; testez avec `kubectl auth can-i --as`.

### 3. Admission et Pod Security Standards
Un **admission controller** intercepte chaque création ou modification avant son écriture dans etcd. **Pod Security Admission** (PSA) applique les **Pod Security Standards** (PSS) `baseline` et `restricted` par labels de namespace, en modes `enforce`, `audit` ou `warn` ; Kyverno, OPA Gatekeeper et ValidatingAdmissionPolicy ajoutent des règles. **Analogie** : le gardien vérifie le bail avant de remettre les clés ; un namespace sans label reste en `privileged` implicite. **Pourquoi ça compte** : bien réglé, il bloque `privileged`, `hostPath` et `hostNetwork` ; un webhook en `failurePolicy: Ignore` peut laisser passer en cas de panne.

### 4. Secrets et chiffrement au repos
Un **Secret** Kubernetes est stocké dans etcd ; le base64 est un encodage réversible, pas un chiffrement. **EncryptionConfiguration** et un **KMS** (*Key Management Service*) le chiffrent au repos ; restreignez aussi le RBAC, limitez les montages, faites tourner les secrets et préférez un coffre externe. **Analogie** : base64 est une enveloppe transparente ; le KMS est un coffre-fort, mais qui a la clé ou le droit de lire voit le contenu. **Pourquoi ça compte** : un snapshot etcd ou un Pod compromis peut livrer les identifiants de trading.

### 5. Isolation des charges et runtimes sandboxés
Un **namespace** cloisonne logiquement les objets, pas les noyaux ; les **NetworkPolicy** limitent les flux L3/L4, et les runtimes **sandbox** (**gVisor**, qui intercepte les appels système, ou **Kata Containers**, micro-VM par Pod) s'associent à une **RuntimeClass**. **Analogie** : appartements, portes coupe-feu, sas blindés. **Pourquoi ça compte** : une charge compromise ne doit pas atteindre ses voisines ni une autre stratégie.

### 6. AppArmor, seccomp et capabilities
**seccomp** (*secure computing mode*) filtre les appels système ; **AppArmor**, module de sécurité Linux (**LSM**), restreint fichiers, capacités et réseau selon un profil ; les **capabilities** découpent les privilèges root. Dans le `securityContext`, exigez `runAsNonRoot`, `allowPrivilegeEscalation: false`, `capabilities.drop: [ALL]` et `seccompProfile: RuntimeDefault`. **Analogie** : seccomp est la liste des verbes permis, AppArmor les pièces accessibles, les capabilities les clés précises. **Pourquoi ça compte** : une évasion exploite justement des appels système et privilèges superflus.

### 7. Chaîne logistique : images, SBOM et signature
Utilisez des images minimales, non-root, épinglées par **digest** (`sha256:...`) plutôt que par tag mutable ; scannez les **CVE** (*Common Vulnerabilities and Exposures*) avec Trivy et produisez un **SBOM** (*Software Bill of Materials*, inventaire des composants). Une attestation de provenance **SLSA** (*Supply-chain Levels for Software Artifacts*) décrit le build ; **cosign** (Sigstore) signe images et attestations, idéalement en mode *keyless* lié à une identité OIDC. **Analogie** : liste d'ingrédients, cachet du laboratoire, contrôle à la livraison. **Pourquoi ça compte** : un tag réécrit ou une image non vérifiée contourne tout le reste ; avec `cosign verify`, contrôlez identité et émetteur, pas seulement la signature.

### 8. Détection runtime, audit et investigation
**Falco** observe les appels système (souvent via **eBPF**, programmes filtrés dans le noyau) et alerte sur un shell, une écriture sensible ou une connexion sortante ; le **journal d'audit** de l'API enregistre qui fait quoi et avec quel résultat. **Analogie** : Falco est la caméra des couloirs, l'audit le registre des visites. **Pourquoi ça compte** : un contrôle préventif ne voit pas une charge compromise ; préservez logs et événements, isolez sans supprimer, puis remédiez.

## L'essentiel en 10 idées

1. **Le moindre privilège commence par l'identité.** RBAC et ServiceAccounts doivent être limités et testés ; le piège est un jeton monté par défaut ou un ClusterRoleBinding trop large.

2. **Tout objet accepté n'est pas sûr.** PSA, Kyverno ou Gatekeeper imposent le règlement avant etcd ; le piège est un namespace sans label ou un webhook en `Ignore`.

3. **Le base64 ne protège rien.** Chiffrez etcd avec un KMS, restreignez `get secrets`, faites tourner les valeurs ; le piège est de confondre encodage et chiffrement.

4. **L'isolation est en couches.** Namespaces, NetworkPolicy, sandbox et mTLS se complètent ; le piège est de croire qu'un namespace suffit.

5. **Le noyau est la dernière frontière.** seccomp, AppArmor et capabilities réduisent la surface ; le piège est un conteneur root avec toutes les capabilities.

6. **Une image se prouve par son digest et sa provenance.** Tags mutables, images énormes et CVE non suivies sont des portes ouvertes ; le piège est de scanner sans corriger ni épingler.

7. **Une signature sans identité ne vaut rien.** `cosign verify` doit imposer identité et émetteur, et l'admission l'exiger en `Enforce`.

8. **Le réseau se contrôle explicitement.** Deny par défaut, Egress DNS, tests positifs et négatifs ; le piège est un CNI qui n'applique pas la politique.

9. **Détecter suppose de savoir quoi chercher.** Falco et l'audit ont des angles morts ; le piège est d'ignorer les faux positifs ou de ne pas router les alertes.

10. **L'investigation précède la suppression.** Préservez les preuves, isolez le Pod, révoquez les identités, puis remédiez ; le piège est de supprimer le Pod compromis et d'effacer la piste.

## Le modèle mental en une page

```text
Utilisateur / Pod ── demande API ──► Authentification (qui ?)
                                         │
                                         ▼
                               Autorisation RBAC (quoi ?)
                                         │
                                         ▼
                     Admission : PSA + politiques (conforme ?)
                                         │
                                         ▼
                                etcd (Secrets chiffrés)
                                         │
                    kubelet → runtime → Pod (seccomp/AppArmor)
                                         │
                    Falco / audit / logs ──► détection et réponse
```

Chaque requête traverse des contrôles distincts : identité, permission, conformité, stockage, exécution, observation. Une couche ne compense pas l'autre : un Pod `restricted` avec un jeton trop puissant reste dangereux, et l'admission ne remplace pas la détection.

## Gestes et commandes réflexes

| Situation | Commande / action | Ce qu'on regarde | Piège |
|---|---|---|---|
| RBAC trop large | `auth can-i --list`, `--as=system:serviceaccount:...`, `get clusterrolebindings` | Verbes `*`, secrets, `cluster-admin` | Tester son propre compte |
| Pod refusé par PSS | `kubectl label ns ...`, `apply --dry-run=server`, événements | Champ fautif, profil, version | Dégrader tout le namespace en `privileged` |
| Secret lisible | `get secrets`, `etcdctl get /registry/secrets/...`, config | Droits RBAC, KMS, rotation | Croire que base64 chiffre |
| Hôte à durcir | `kube-bench`, `ss -lntup`, `aa-status`, `crictl info` | Écarts CIS, ports, profils | Lire le score sans corriger |
| Image vulnérable | `trivy image`, `crictl inspect`, `jsonpath=...imageID` | CVE, digest, base | Se fier à un tag mutable |
| Signature à vérifier | `cosign verify` avec identité et émetteur, `verify-attestation` | Identité, émetteur, digest | Accepter tout signataire |
| NetworkPolicy à tester | `curl` d'un autre namespace, `hubble observe`, logs CNI | Flux autorisé et flux refusé, DNS | Oublier l'Egress du client |
| Alerte ou compromission | Falco, audit `jq`, `crictl inspect`, YAML/événements | Chronologie, processus, identité | Supprimer avant de préserver |

## Erreurs fréquentes et corrections

| Erreur | Conséquence | Correction |
|---|---|---|
| ClusterRoleBinding `cluster-admin` à un ServiceAccount | Compromission d'un Pod = cluster entier | Role et RoleBinding limités, `can-i` comme test |
| Activer `restricted` sans tester les charges | Pannes en boucle, retour à `privileged` | Tester en `audit`/`warn`, corriger les Pods, puis `enforce` |
| Croire que le base64 chiffre les Secrets | Fuite via etcd, snapshot ou RBAC | KMS, RBAC restrictif, rotation, coffre externe |
| Signature cosign sans contrainte d'identité | N'importe quelle image signée est acceptée | Vérifier identité, émetteur et digest à l'admission |
| Webhook d'admission en `failurePolicy: Ignore` | Contournement pendant une panne | Surveiller le webhook, exiger `Fail` sur les contrôles critiques |
| Pod compromis supprimé trop tôt | Preuves et état mémoire perdus | Isoler, sauvegarder logs/manifestes, investiguer puis remédier |
| seccomp ou AppArmor non appliqué | Évasion facilitée | Profils chargés sur les nœuds, référencés dans le Pod |

## Ce qu'il faut savoir expliquer à l'oral

**RBAC, admission et PSS : quelle différence ?** RBAC autorise des verbes API à une identité ; l'admission valide ou mute l'objet à l'écriture ; PSS regroupe les règles appliquées par PSA ou un autre moteur d'admission.

**Comment protéger un Secret ?** Chiffrer etcd avec un KMS, restreindre `get secrets`, éviter les variables d'environnement, utiliser un coffre externe et faire tourner les valeurs.

**Comment prouver qu'une image est fiable ?** Épingler par digest, scanner les CVE, générer SBOM et provenance, signer avec une identité, vérifier identité et émetteur, puis refuser en admission.

**Comment fonctionne une NetworkPolicy ?** Elle sélectionne des Pods et isole une direction couverte ; les règles s'additionnent. Autorisez le DNS et testez autorisé et refusé.

**seccomp, AppArmor et capabilities ?** seccomp filtre les appels système, AppArmor restreint fichiers et ressources par profil, les capabilities découpent les privilèges root ; les trois se combinent.

**Après une alerte Falco ?** Qualifier, préserver logs, audit et état du Pod, isoler sans supprimer, révoquer ses identités, puis enquêter.

**Que voit le journal d'audit ?** Les requêtes API et leur résultat, pas l'exécution dans les conteneurs, les accès SSH ni etcd en direct ; corrélez-le avec les logs runtime.

## Mini-scénario

1. **Alerte** : Falco signale un shell dans un Pod et une connexion sortante vers une IP inconnue.
2. **Qualifier** : identifier le Pod, son namespace, son image, son ServiceAccount et le nœud ; noter l'heure pour corréler audit et logs.
3. **Préserver** : sauvegarder `describe`, YAML, événements, logs et audit, et inspecter le conteneur avec `crictl` sans le supprimer.
4. **Contenir** : appliquer une NetworkPolicy de quarantaine, retirer le Pod du Service, révoquer son jeton et cordonner le nœud si nécessaire.
5. **Éradiquer** : identifier le vecteur (image vulnérable, secret exposé, RBAC trop large), déployer un digest corrigé et faire tourner les secrets.
6. **Apprendre** : compléter la règle Falco, ajouter un test d'admission et un postmortem avec actions datées.

## Si vous ne retenez que cinq choses

Le moindre privilège commence par RBAC, ServiceAccounts et jetons limités, testés.

Un namespace sans label PSS est implicitement `privileged` : appliquez `restricted` après test.

Un Secret n'est jamais chiffré par du base64 : KMS, RBAC étroit et rotation.

Une image se prouve par digest, provenance et signature vérifiée par identité.

Détecter ne suffit pas : préservez les preuves, isolez sans supprimer et corrigez la cause.

# Examen final — Simulation CKS

**Durée** : 2 h · **Barème** : 100 points · **Seuil de réussite** : 67/100 · **Type** : pratique sur cluster.
**Consignes** : travaillez dans un cluster de lab jetable. Pour chaque tâche, indiquez les commandes exécutées, les preuves (sorties) et les risques. Sauvegardez les manifestes avant de modifier un composant du plan de contrôle. Ne désactivez pas `kube-system` sans nécessité.

> Cet examen blanc est un entraînement : il ne reproduit pas les questions officielles et ne garantit pas la réussite. Adaptez les noms d'API, de CRD et de runtime à votre cluster.

## Partie 1 — Questions courtes (20 points, 2 points chacune)

1. Pourquoi `hostNetwork: true` doit-il être justifié dans un namespace `restricted` et quelles sont les conséquences réseau ?
2. Quelle différence entre `ClusterRole` et `Role`, et pourquoi un `RoleBinding` peut-il quand même accorder un accès cluster-scoped ?
3. Pourquoi `automountServiceAccountToken: false` est-il recommandé pour un Pod qui n'appelle pas l'API ?
4. Que protège `EncryptionConfiguration` et que ne protège-t-il pas ?
5. Pourquoi un Secret `immutable: true` peut-il être un contrôle de sécurité et une contrainte opérationnelle ?
6. Pourquoi une NetworkPolicy `default-deny` casse-t-elle le DNS et comment le corriger ?
7. Pourquoi `seccompProfile: RuntimeDefault` est-il préférable à `Unconfined` ?
8. Quelles vérifications faites-vous avant de faire confiance à une image de registre public ?
9. Pourquoi le journal d'audit ne remplace-t-il pas Falco ?
10. Pourquoi faut-il vérifier les objets créés récemment (webhooks, rôles, DaemonSets) après une compromission ?

## Partie 2 — Exercices pratiques (60 points)

### Exercice 1 — Durcir le cluster et les identités (20 points)

Dans un cluster kubeadm ou kind :

1. (5 pts) Créez le namespace `secure`, appliquez-lui les labels PSS `audit`, `warn` puis `enforce: restricted` (version épinglée). Prouvez qu'un Pod privilégié y est refusé et qu'un Pod durci y est accepté.
2. (5 pts) Créez un ServiceAccount `reader` dans `secure` avec un Role qui permet uniquement `get`/`list` sur les Pods et `get` sur un Secret nommé `app-secret`. Vérifiez avec `kubectl auth can-i` les droits autorisés et refusez `get secrets` en général. Créez `app-secret` et testez l'accès avec un Pod ou un token.
3. (5 pts) Créez un Pod `secure/api` avec `secure/reader`, `automountServiceAccountToken: true`, `runAsNonRoot`, seccomp `RuntimeDefault`, capabilities drop ALL, racine read-only, limites de ressources. Vérifiez l'identité (`id`) et les capabilities (`grep Cap /proc/self/status`).
4. (5 pts) Créez une NetworkPolicy deny par défaut dans `secure`, autorisez le DNS et l'Ingress vers `api` uniquement depuis `secure` sur le port de l'application. Prouvez qu'un client d'un autre namespace échoue et que le DNS fonctionne toujours.

### Exercice 2 — Journal d'audit et runtime (20 points)

1. (8 pts) Configurez le journal d'audit de l'apiserver avec une politique qui journalise en `Metadata` les Secrets et en `Request` les écritures RBAC/Pods. Vérifiez que l'apiserver reste prêt. Créez un RoleBinding et lisez un Secret ; retrouvez les deux événements dans le journal (`jq`), avec utilisateur, verbe et code.
2. (4 pts) Provoquez un `kubectl exec` dans un Pod et retrouvez l'événement d'audit correspondant. Expliquez pourquoi le niveau `Metadata` ne montre pas la commande.
3. (8 pts) Installez ou utilisez Falco. Provoquez un shell dans un conteneur et montrez l'alerte. Ajoutez une règle qui détecte l'écriture dans `/etc` d'un conteneur ; testez-la, puis ajoutez une exception pour un workload légitime. Expliquez pourquoi Falco seul ne bloque pas.

### Exercice 3 — Chaîne logistique et admission (20 points)

1. (5 pts) Générez une SBOM d'une image avec Syft ou Trivy, puis recherchez les vulnérabilités HIGH/CRITICAL avec Trivy ou Grype. Présentez au moins un composant et sa version.
2. (5 pts) Signez une image avec cosign (keyless ou clé de lab) et vérifiez la signature en exigeant l'identité et l'émetteur attendus. Montrez qu'une image modifiée ou une signature d'une autre identité est refusée.
3. (5 pts) Installez Kyverno (ou Gatekeeper) et créez une politique qui exige un digest et refuse les registres non autorisés. Testez en `Audit` puis en `Enforce` sur un namespace de lab. Prouvez le refus d'une image `:latest`.
4. (5 pts) Expliquez trois limites de ces contrôles (compromission du build, clé volée, indisponibilité du webhook) et la mesure d'atténuation correspondante.

## Partie 3 — Cas d'incident (20 points, 10 points chacun)

### Cas A — « Le Pod crypto-mine et le nœud sature »

Contexte : une alerte Falco signale `curl` et un binaire inconnu dans un Pod `front`. Le CPU du nœud est à 100 %, les journaux applicatifs ne montrent rien d'anormal, le Pod est en `Running`, son image est `front:latest` tirée de Docker Hub. L'audit montre un `exec` par le ServiceAccount `default` deux heures plus tôt.

1. (4 pts) Proposez le périmètre de compromission et quatre objets/ressources à vérifier avant toute suppression.
2. (3 pts) Rédigez les commandes de collecte de preuves et de confinement (sans supprimer le Pod).
3. (3 pts) Proposez les actions d'éradication, de rotation et de prévention.

### Cas B — « L'apiserver ne redémarre plus après l'audit »

Contexte : vous avez ajouté les flags et volumes d'audit au manifeste statique `kube-apiserver.yaml`. Depuis, `kubectl` ne répond plus. Le fichier de politique existe, mais le montage hostPath pointe vers `/etc/kubernetes/audit` alors que la politique est dans `/etc/kubernetes/pki/audit/`. Le disque a de l'espace.

1. (3 pts) Expliquez les symptômes probables et comment accéder aux logs.
2. (4 pts) Décrivez la correction et la vérification (sans réinitialiser le cluster).
3. (3 pts) Quelles mesures évitent de reproduire l'incident et comment vérifier que l'audit fonctionne une fois rétabli ?

<details>
<summary>Voir le corrigé (à ne consulter qu'après avoir rédigé vos réponses)</summary>

Le corrigé détaillé se trouve en **annexe E**, section « Examen blanc ».
</details>

# Annexe A — Glossaire

| Terme | Définition |
|---|---|
| **Admission controller** | Composant qui intercepte les requêtes API avant persistance pour les valider ou les modifier (Pod Security Admission, webhooks, ValidatingAdmissionPolicy). |
| **AppArmor** | Module LSM qui restreint les opérations d'un processus (fichiers, capacités, réseau, montages) selon un profil chargé sur le nœud. |
| **Audit (Kubernetes)** | Journal des requêtes reçues par l'apiserver : identité, action, ressource, source, résultat. |
| **Baseline (PSS)** | Profil Pod Security Standards qui interdit les configurations manifestement dangereuses sans imposer tout le durcissement. |
| **Capability** | Privilège Linux granulaire (par ex. `NET_BIND_SERVICE`, `CHOWN`) qu'un processus peut détenir ; `drop: [ALL]` les retire. |
| **Cilium** | CNI et moteur de politiques eBPF, avec chiffrement de nœud (WireGuard/IPsec), observabilité Hubble, mTLS et politiques L7. |
| **CIS Benchmark** | Référentiel de configuration sécurisée (Kubernetes, Linux, etc.), vérifiable avec `kube-bench` et des outils d'audit. |
| **ClusterRole** | Ensemble de permissions RBAC valable dans tout le cluster ou via un RoleBinding. |
| **cosign** | Outil Sigstore de signature et vérification d'images, SBOM et attestations (keyless ou clé). |
| **CVE** | Identifiant public d'une vulnérabilité ; base des scanners d'images et de dépendances. |
| **Digest** | Empreinte cryptographique immuable d'un artefact OCI (`sha256:...`), préférable à un tag mutable. |
| **eBPF** | Exécution de programmes vérifiés dans le noyau, utilisée pour le réseau, l'observabilité et la détection runtime. |
| **EncryptionConfiguration** | Configuration de l'apiserver définissant le chiffrement au repos des ressources (dont les Secrets) dans etcd. |
| **Enforce / Audit / Warn** | Modes d'application de Pod Security Admission : refus, journalisation, avertissement. |
| **Falco** | Sonde runtime qui détecte des comportements anormaux (shell, écritures, réseau) à partir de règles sur les appels système. |
| **gVisor** | Runtime sandboxé qui intercepte les appels système dans une Sentry en espace utilisateur pour réduire la surface du noyau partagé. |
| **IMDS** | Service de métadonnées cloud (`169.254.169.254`) pouvant fournir des credentials au nœud ou aux Pods mal isolés ; IMDSv2 avec hop limit 1 est recommandé. |
| **Immutable** | Propriété d'un objet (par ex. Secret) qui interdit sa modification après création. |
| **Kata Containers** | Runtime sandboxé exécutant chaque Pod dans une micro-VM pour une isolation forte. |
| **Kube-bench** | Outil qui vérifie la conformité d'un cluster Kubernetes au CIS Benchmark. |
| **Kube-linter / Kubesec** | Outils d'analyse statique de manifestes Kubernetes signalant les mauvaises pratiques de sécurité. |
| **Kyverno** | Moteur de politiques Kubernetes natif (validation, mutation, génération, `verifyImages`). |
| **mTLS** | TLS mutuel : client et serveur vérifient mutuellement leurs certificats. |
| **OPA Gatekeeper** | Moteur de politiques basé sur Rego, intégré via `ConstraintTemplate` et `Constraint`. |
| **Pod Security Standards (PSS)** | Définitions `privileged`, `baseline` et `restricted` des réglages de sécurité des Pods, appliquées par PSA ou un moteur tiers. |
| **Provenance** | Attestation décrivant l'origine et le processus de construction d'un artefact (dépôt, commit, workflow, builder). |
| **RBAC** | Contrôle d'accès par rôles : `Role`/`ClusterRole` définissent les droits, `RoleBinding`/`ClusterRoleBinding` les attribuent. |
| **RuntimeClass** | Ressource Kubernetes sélectionnant le runtime d'un Pod (par ex. `gvisor` ou `kata`). |
| **SBOM** | Inventaire des composants d'un artefact (SPDX, CycloneDX), utilisé pour la gestion des vulnérabilités. |
| **seccomp** | Filtrage des appels système d'un processus ; `RuntimeDefault` applique le profil par défaut du runtime. |
| **ServiceAccount** | Identité des processus dans un namespace, utilisée par les Pods pour appeler l'API ; son jeton ne doit être monté que si nécessaire. |
| **SLSA** | Cadre de niveaux de provenance et d'intégrité de la chaîne d'approvisionnement logicielle. |
| **Trivy / Grype** | Scanners de vulnérabilités d'images, de systèmes de fichiers, de configurations et de SBOM. |
| **ValidatingAdmissionPolicy** | Politique d'admission CEL intégrée à Kubernetes, sans webhook externe. |
| **Verification (cosign)** | Contrôle de signature d'image lié à une identité et un émetteur attendus, exploitable par une politique d'admission. |

# Annexe B — Checklists et modèles YAML

## B.1 Checklist avant de modifier un cluster

- [ ] Contexte kubeconfig correct (`kubectl config current-context`) et droits vérifiés.
- [ ] Sauvegarde des manifestes statiques (`/etc/kubernetes/manifests`), de la politique d'audit et des kubeconfigs.
- [ ] Snapshot etcd récent et testé (ou sauvegarde du cluster de lab).
- [ ] Modification testée dans un lab ou avec `--dry-run=server`.
- [ ] Plan de retour arrière : fichiers restaurés, Pods système surveillés.
- [ ] Fenêtre de maintenance et impact sur `kube-system` évalués.

## B.2 Checklist de durcissement

**Cluster**

- [ ] Accès API restreint (pare-feu, réseaux autorisés), certificats valides, pas de `--insecure-port`.
- [ ] Chiffrement etcd au repos activé et testé ; sauvegardes etcd protégées.
- [ ] Audit activé, politique relue, rétention et rotation configurées.
- [ ] RBAC : `cluster-admin` limité, rôles nommés, pas d'utilisateur `system:anonymous` utile.
- [ ] Admission : PSS, politiques d'images/digests/registres ; webhooks HA.
- [ ] NetworkPolicy deny par défaut, DNS autorisé, egress contrôlé.
- [ ] Runtime sandbox pour charges non fiables ; chiffrement Pod-à-Pod selon le besoin.

**Nœuds**

- [ ] Image de nœud minimale, mises à jour de sécurité, services inutiles désactivés.
- [ ] SSH par clé, comptes restreints, `sudo` journalisé, accès management segmenté.
- [ ] Ports kubelet/etcd/API protégés ; `readOnlyPort: 0` ; accès anonyme désactivé.
- [ ] kube-bench exécuté et écarts justifiés.
- [ ] Socket de runtime non exposé aux Pods ; `hostPath` interdit.
- [ ] Métadonnées cloud : IMDSv2 + hop limit 1 et/ou blocage réseau.

**Charges**

- [ ] `runAsNonRoot`, `allowPrivilegeEscalation: false`, capabilities drop ALL, seccomp `RuntimeDefault`.
- [ ] Racine en lecture seule ou volumes explicites ; pas de `privileged`, `hostNetwork/PID/IPC`.
- [ ] Image par digest, minimale, non-root, signée ; SBOM archivée.
- [ ] Ressources requests/limits, ServiceAccount dédié, token non monté si inutile.
- [ ] Secrets montés en fichiers, mode restreint, rotation et accès RBAC minimal.

## B.3 Modèle — Namespace et Pod durcis

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: secure
  labels:
    pod-security.kubernetes.io/enforce: restricted
    pod-security.kubernetes.io/enforce-version: latest
    pod-security.kubernetes.io/audit: restricted
    pod-security.kubernetes.io/audit-version: latest
    pod-security.kubernetes.io/warn: restricted
    pod-security.kubernetes.io/warn-version: latest
---
apiVersion: v1
kind: ServiceAccount
metadata:
  name: api
  namespace: secure
automountServiceAccountToken: false
---
apiVersion: v1
kind: Pod
metadata:
  name: api
  namespace: secure
spec:
  serviceAccountName: api
  automountServiceAccountToken: false
  securityContext:
    runAsNonRoot: true
    runAsUser: 10001
    runAsGroup: 10001
    fsGroup: 10001
    seccompProfile:
      type: RuntimeDefault
  containers:
  - name: app
    image: registry.example/api@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef
    securityContext:
      allowPrivilegeEscalation: false
      readOnlyRootFilesystem: true
      capabilities:
        drop: ["ALL"]
    resources:
      requests: { cpu: "50m", memory: "64Mi" }
      limits: { cpu: "500m", memory: "256Mi" }
    volumeMounts:
    - name: tmp
      mountPath: /tmp
  volumes:
  - name: tmp
    emptyDir: {}
```

## B.4 Modèle — RBAC minimal

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: reader
  namespace: secure
---
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: pod-reader
  namespace: secure
rules:
- apiGroups: [""]
  resources: ["pods"]
  verbs: ["get", "list"]
- apiGroups: [""]
  resources: ["secrets"]
  resourceNames: ["app-secret"]
  verbs: ["get"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: reader-binding
  namespace: secure
subjects:
- kind: ServiceAccount
  name: reader
  namespace: secure
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: Role
  name: pod-reader
```

## B.5 Modèle — NetworkPolicy deny par défaut et DNS

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny
  namespace: secure
spec:
  podSelector: {}
  policyTypes: ["Ingress", "Egress"]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-dns
  namespace: secure
spec:
  podSelector: {}
  policyTypes: ["Egress"]
  egress:
  - to:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: kube-system
      podSelector:
        matchLabels:
          k8s-app: kube-dns
    ports:
    - protocol: UDP
      port: 53
    - protocol: TCP
      port: 53
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: api-from-secure
  namespace: secure
spec:
  podSelector:
    matchLabels:
      app: api
  policyTypes: ["Ingress"]
  ingress:
  - from:
    - podSelector: {}
    ports:
    - protocol: TCP
      port: 8080
```

## B.6 Modèle — Politique d'audit

```yaml
apiVersion: audit.k8s.io/v1
kind: Policy
omitStages: ["RequestReceived"]
rules:
- level: Metadata
  verbs: ["get", "list", "watch"]
  resources:
  - group: ""
    resources: ["secrets", "configmaps"]
- level: Request
  verbs: ["create", "update", "patch", "delete", "deletecollection"]
  resources:
  - group: ""
    resources: ["pods", "pods/exec", "pods/portforward", "serviceaccounts"]
  - group: "rbac.authorization.k8s.io"
    resources: ["roles", "rolebindings", "clusterroles", "clusterrolebindings"]
- level: Metadata
```

## B.7 Modèle — Kyverno : digest, registre, signature

```yaml
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: supply-chain-baseline
spec:
  validationFailureAction: Audit
  background: false
  rules:
  - name: digest-and-registry
    match:
      any:
      - resources:
          kinds: ["Pod"]
    validate:
      message: "Image depuis registry.example, référencée par digest sha256."
      pattern:
        spec:
          containers:
          - image: "registry.example/*@sha256:*"
  - name: verify-signature
    match:
      any:
      - resources:
          kinds: ["Pod"]
    verifyImages:
    - imageReferences: ["registry.example/*"]
      attestors:
      - entries:
        - keyless:
            subject: "https://github.com/org/repo/.github/workflows/release.yml@refs/heads/main"
            issuer: "https://token.actions.githubusercontent.com"
```

## B.8 Modèle — Falco : règle personnalisée

```yaml
- rule: Ecriture dans etc par un conteneur
  desc: Un processus de conteneur ecrit dans /etc
  condition: >
    open_write and container and fd.name startswith /etc
  output: >
    Ecriture dans /etc (container=%container.name image=%container.image.repository
    file=%fd.name cmd=%proc.cmdline pod=%k8s.pod.name ns=%k8s.ns.name)
  priority: WARNING
  tags: [container, filesystem, mitre_persistence]
```

# Annexe C — Bibliographie et sources primaires

## Certification et curriculum

- CNCF — Certified Kubernetes Security Specialist (CKS) : https://www.cncf.io/training/certification/cks/
- Linux Foundation — CKS : https://training.linuxfoundation.org/certification/certified-kubernetes-security-specialist/
- Curriculum officiel CNCF : https://github.com/cncf/curriculum
- FAQ et règles d'examen : vérifiez la page de l'examen et votre e-mail de convocation avant le jour J.

> Les poids des domaines ont varié entre les pages CNCF/LF et le curriculum v1.37 (15/15/10 ou 10/15/15 pour les trois premiers domaines). Consultez la version en vigueur au moment de votre inscription.

## Kubernetes — sécurité

- Vue d'ensemble Sécurité : https://kubernetes.io/docs/concepts/security/
- Pod Security Standards : https://kubernetes.io/docs/concepts/security/pod-security-standards/
- Pod Security Admission : https://kubernetes.io/docs/concepts/security/pod-security-admission/
- RBAC : https://kubernetes.io/docs/reference/access-authn-authz/rbac/
- ServiceAccounts et gestion des tokens : https://kubernetes.io/docs/concepts/security/service-accounts/
- NetworkPolicy : https://kubernetes.io/docs/concepts/services-networking/network-policies/
- Secrets : https://kubernetes.io/docs/concepts/configuration/secret/
- Chiffrement au repos : https://kubernetes.io/docs/tasks/administer-cluster/encrypt-data/
- Journal d'audit : https://kubernetes.io/docs/tasks/debug/debug-cluster/audit/
- Admission controllers et webhooks : https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/
- ValidatingAdmissionPolicy : https://kubernetes.io/docs/reference/access-authn-authz/validating-admission-policy/
- kubelet : https://kubernetes.io/docs/reference/node/kubelet/
- Sécuriser un cluster : https://kubernetes.io/docs/tasks/administer-cluster/securing-a-cluster/

## Durcissement système

- CIS Kubernetes Benchmark : https://www.cisecurity.org/benchmark/kubernetes
- kube-bench : https://github.com/aquasecurity/kube-bench
- AppArmor : https://kubernetes.io/docs/tutorials/security/apparmor/
- seccomp : https://kubernetes.io/docs/tutorials/security/seccomp/
- Tutoriel AppArmor/seccomp : https://kubernetes.io/docs/tutorials/security/
- gVisor : https://gvisor.dev/docs/
- Kata Containers : https://katacontainers.io/
- RuntimeClass : https://kubernetes.io/docs/concepts/containers/runtime-class/
- Linux capabilities : `man 7 capabilities`
- noNewPrivs et seccomp : `man 2 prctl`, `man 2 seccomp`

## Chaîne d'approvisionnement logicielle

- Sigstore : https://docs.sigstore.dev/
- cosign : https://docs.sigstore.dev/cosign/overview/
- SLSA : https://slsa.dev/
- SBOM (SPDX) : https://spdx.dev/
- CycloneDX : https://cyclonedx.org/
- Syft : https://github.com/anchore/syft
- Grype : https://github.com/anchore/grype
- Trivy : https://trivy.dev/
- Kubesec : https://github.com/controlplaneio/kubesec
- KubeLinter : https://github.com/stackrox/kube-linter
- Kyverno : https://kyverno.io/docs/
- OPA Gatekeeper : https://open-policy-agent.github.io/gatekeeper/website/docs/

## Détection et runtime

- Falco : https://falco.org/docs/
- Tetragon : https://tetragon.io/docs/
- Sysdig : https://github.com/draios/sysdig
- Auditd : https://github.com/linux-audit/audit-documentation
- MITRE ATT&CK — conteneurs : https://attack.mitre.org/matrices/enterprise/containers/
- Kubernetes SIG Security : https://github.com/kubernetes/community/tree/master/sig-security
- CNCF Security TAG : https://github.com/cncf/tag-security

## Outils de lab

- kind : https://kind.sigs.k8s.io/
- k3s : https://docs.k3s.io/
- minikube : https://minikube.sigs.k8s.io/docs/
- kubeadm : https://kubernetes.io/docs/reference/setup-tools/kubeadm/
- crictl : https://github.com/kubernetes-sigs/cri-tools
- Cilium : https://docs.cilium.io/
- Istio : https://istio.io/latest/docs/
- OpenSSL : https://www.openssl.org/docs/

# Annexe D — Aide-mémoire des commandes

## Contexte et diagnostic

```bash
kubectl config current-context
kubectl auth can-i --list
kubectl auth can-i get secrets -n secure --as=system:serviceaccount:secure:reader
kubectl api-resources | grep -Ei 'policy|admission|kyverno|gatekeeper|runtimeclass'
kubectl -n <ns> get pods,svc,sa,role,rolebinding,netpol -o wide
kubectl -n <ns> describe pod <pod>
kubectl -n <ns> get events --sort-by=.lastTimestamp | tail -30
kubectl -n <ns> get pod <pod> -o yaml
kubectl -n <ns> logs <pod> --tail=100
kubectl get --raw='/readyz?verbose'
```

## RBAC et ServiceAccounts

```bash
kubectl create sa reader -n secure
kubectl create role pod-reader -n secure --verb=get,list --resource=pods
kubectl create rolebinding rb -n secure --role=pod-reader --serviceaccount=secure:reader
kubectl create token reader -n secure --duration=1h
kubectl auth reconcile -f rbac.yaml --dry-run=server
kubectl get role,rolebinding -n secure -o wide
kubectl get clusterrolebindings -o custom-columns=NAME:.metadata.name,ROLE:.roleRef.name,SUBJECTS:.subjects[*].name
kubectl get secrets -A --field-selector type=kubernetes.io/service-account-token
```

## Pod Security et admission

```bash
kubectl label ns secure pod-security.kubernetes.io/enforce=restricted --overwrite
kubectl label ns secure pod-security.kubernetes.io/enforce-version=v1.37 --overwrite
kubectl label ns secure pod-security.kubernetes.io/audit=restricted --overwrite
kubectl label ns secure pod-security.kubernetes.io/warn=restricted --overwrite
kubectl get ns secure --show-labels
kubectl apply --dry-run=server -f pod.yaml
kubectl get validatingwebhookconfigurations,mutatingwebhookconfigurations
kubectl get validatingadmissionpolicies,validatingadmissionpolicybindings 2>/dev/null
kubectl get clusterpolicies,clusterpolicyreports 2>/dev/null
kubectl get constrainttemplates,constraints 2>/dev/null
```

## Réseau et politiques

```bash
kubectl -n secure get networkpolicy -o yaml
kubectl -n secure describe networkpolicy default-deny
kubectl get ns --show-labels | grep kubernetes.io/metadata.name
kubectl -n kube-system get pods -l k8s-app=kube-dns -o wide
kubectl -n secure exec <pod> -- cat /etc/resolv.conf
kubectl -n secure exec <pod> -- getent hosts <svc>
kubectl -n secure exec <pod> -- curl -sS --max-time 3 http://<svc>:<port>/
# Depuis un pod dans un autre namespace pour tester le refus
kubectl -n other exec <client> -- curl -sS --max-time 3 http://<svc>.secure.svc.cluster.local:<port>/
# Trace des refus selon CNI (Cilium)
kubectl -n kube-system exec ds/cilium -- hubble observe --namespace secure --last 50
```

## Audit de l'apiserver

```bash
sudo cat /etc/kubernetes/manifests/kube-apiserver.yaml | grep -A2 audit
sudo ls -l /etc/kubernetes/audit /var/log/kubernetes
sudo tail -f /var/log/kubernetes/audit.log | jq -c '{t:.stageTimestamp,u:.user.username,v:.verb,r:.objectRef.resource,ns:.objectRef.namespace,n:.objectRef.name,code:.responseStatus.code}'
sudo jq -c 'select(.objectRef.resource=="pods/exec") | {u:.user.username,ns:.objectRef.namespace,pod:.objectRef.name,verb:.verb}' /var/log/kubernetes/audit.log | tail
sudo jq -c 'select(.responseStatus.code>=400) | [.user.username,.verb,.objectRef.resource,.responseStatus.code] | @tsv' /var/log/kubernetes/audit.log | tail -30
sudo crictl ps -a | grep kube-apiserver
sudo crictl logs <container-id> 2>&1 | tail -80
kubectl -n kube-system logs kube-apiserver-<node> --tail=80
```

## Chiffrement secrets et etcd

```bash
sudo grep -A8 encryption-config /etc/kubernetes/manifests/kube-apiserver.yaml
sudo cat /etc/kubernetes/encryption-config.yaml 2>/dev/null | sed -E 's/(secret: ).*/\1<redacted>/'
# Vérifier qu'un secret n'est pas en clair dans etcd (outil etcdctl avec les certificats)
sudo ETCDCTL_API=3 etcdctl get /registry/secrets/secure/app-secret \
  --cacert=/etc/kubernetes/pki/etcd/ca.crt \
  --cert=/etc/kubernetes/pki/etcd/server.crt \
  --key=/etc/kubernetes/pki/etcd/server.key | strings | head
sudo ETCDCTL_API=3 etcdctl snapshot save /tmp/etcd-snapshot.db \
  --cacert=/etc/kubernetes/pki/etcd/ca.crt \
  --cert=/etc/kubernetes/pki/etcd/server.crt \
  --key=/etc/kubernetes/pki/etcd/server.key
```

## Hôte, noyau, runtime

```bash
uname -a; cat /etc/os-release
systemctl list-units --type=service --state=running
ss -lntup
getent passwd | awk -F: '$3==0 {print}'
sudo find / -perm -4000 -type f 2>/dev/null
sudo aa-status 2>/dev/null | head -30
sudo dmesg | grep -iE 'apparmor|seccomp|denied' | tail
sudo kube-bench run --targets master,node 2>/dev/null | head -60
sudo cat /var/lib/kubelet/config.yaml | grep -E 'readOnlyPort|anonymous|authorization|authentication'
sudo crictl info | jq '.config.seccompProfile, .config.defaultRuntime'
sudo crictl ps -a
sudo crictl inspect <id> | jq '.info.pid, .status'
sudo crictl logs <id> | tail -50
sudo crictl exec <id> sh -c 'id; grep -E "Seccomp|Cap" /proc/self/status'
```

## Supply chain

```bash
syft <image> -o cyclonedx-json > sbom.cdx.json
trivy image --format cyclonedx --output sbom.cdx.json <image>
trivy sbom sbom.cdx.json
trivy image --severity HIGH,CRITICAL --ignore-unfixed <image>
trivy config --severity HIGH,CRITICAL manifests/
grype sbom:sbom.cdx.json
kubesec scan pod.yaml
kube-linter lint manifests/
kubectl create secret docker-registry regcred -n secure \
  --docker-server=registry.example --docker-username=<user> --docker-password=<pass>
cosign sign <image>@sha256:<digest>
cosign verify --certificate-identity=<identity> --certificate-oidc-issuer=<issuer> <image>@sha256:<digest>
cosign verify-attestation --type slsaprovenance <image>@sha256:<digest>
cosign sign --key cosign.key <image>@sha256:<digest>
cosign verify --key cosign.pub <image>@sha256:<digest>
```

## Runtime et investigation

```bash
kubectl -n falco get pods; kubectl -n falco logs ds/falco --tail=80
kubectl -n falco logs ds/falco --tail=200 | grep -iE 'shell|write|etc|alert'
kubectl -n secure exec suspect -- ps auxf
kubectl -n secure exec suspect -- ss -lntup
kubectl -n secure exec suspect -- find / -xdev -mmin -30 -type f 2>/dev/null | head
kubectl -n secure get pod suspect -o yaml > /tmp/suspect.yaml
kubectl -n secure describe pod suspect > /tmp/suspect.describe
kubectl -n secure get events --sort-by=.lastTimestamp > /tmp/suspect.events
sudo tcpdump -ni any 'host <pod-ip>' -w /tmp/suspect.pcap -c 200
sudo cp /var/log/kubernetes/audit.log /tmp/audit-copy.log
# Quarantaine
kubectl cordon <node>
kubectl -n secure label pod suspect quarantine=true --overwrite
kubectl -n secure apply -f quarantine-netpol.yaml
```

# Annexe E — Corrigés des TP et de l'examen blanc

Les corrigés proposent une démarche et des commandes représentatives. Les noms de contrôleurs, de CRD, d'interfaces et les sorties varient selon le cluster : l'important est la méthode, la preuve et la vérification.

## E.1 Corrigé du TP 1 — Socle sécurisé

- **NetworkPolicy** : créer `default-deny` (Ingress + Egress), puis une politique DNS autorisant UDP/TCP 53 vers les Pods `kube-dns` de `kube-system` (avec `namespaceSelector` sur `kubernetes.io/metadata.name: kube-system` et `podSelector` `k8s-app: kube-dns`). Autoriser l'Ingress vers le service applicatif depuis les clients voulus, port du conteneur. Preuve : `curl` depuis un Pod autorisé (succès), depuis un Pod non marqué ou un autre namespace (timeout), `getent hosts` (DNS OK).
- **TLS Ingress** : générer une clé et un certificat auto-signé avec SAN `DNS:app.example.test` (`openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj "/CN=app.example.test" -addext "subjectAltName=DNS:app.example.test"`), créer le Secret TLS dans le namespace de l'Ingress, référencer `secretName`, tester `curl -k --resolve app.example.test:443:<ip> https://app.example.test` et `openssl s_client -connect <ip>:443 -servername app.example.test` (SAN, dates). Cause fréquente d'échec : Secret dans un autre namespace, mauvais nom, TLS non activé, contrôleur Ingress absent.
- **Métadonnées** : tester `curl -sS --max-time 2 http://169.254.169.254/latest/meta-data/` depuis un Pod ; appliquer une politique egress qui refuse cette IP (autoriser le DNS par ailleurs). Vérifier que le refus est logique et que le DNS/app fonctionne. En cloud, IMDSv2 + hop limit 1 est la défense côté instance ; la NetworkPolicy est une défense en profondeur.
- **kubelet** : `readOnlyPort: 0` dans la configuration kubelet, redémarrage, puis `curl http://<node>:10255/pods` doit échouer. Pour le port 10250, l'accès anonyme doit être désactivé (`authentication.anonymous.enabled: false`) et l'autorisation en mode `Webhook`/`RBAC` ; vérifier `kubectl auth can-i --as=system:anonymous get nodes`.
- **Pod Security** : label `pod-security.kubernetes.io/enforce=restricted` sur un namespace de lab ; un Pod privilégié est refusé avec un message `violates PodSecurity`, un Pod durci (runAsNonRoot, seccomp,capabilities drop, allowPrivilegeEscalation false) passe. `warn` et `audit` permettent d'observer avant d'imposer.
- **Assets** : `kubectl api-resources` et `kubectl explain pod.spec.securityContext` donnent les champs exacts selon la version ; ne pas se fier à une ancienne syntaxe d'annotation AppArmor.

## E.2 Corrigé du TP 2 — Identités et API

- **RBAC** : un Role limite les permissions à un namespace ; un RoleBinding l'attribue dans ce namespace. Un ClusterRole s'utilise avec un RoleBinding pour accorder un accès limité à un namespace (par exemple `view`) ou avec un ClusterRoleBinding pour tout le cluster. `kubectl auth can-i list pods -n secure --as=system:serviceaccount:secure:reader` doit répondre `yes` ; `... get secrets` (sans nom) `no`. Le Role avec `resourceNames` n'autorise que le Secret nommé pour `get` ; `list`/`watch` ne peuvent pas être filtrés par `resourceNames` de la même manière et doivent être refusés.
- **Token** : `kubectl create token reader -n secure --duration=1h` produit un JWT ; un Pod avec `automountServiceAccountToken: true` monte `/var/run/secrets/kubernetes.io/serviceaccount/token`. `automountServiceAccountToken: false` supprime ce montage. L'API server accepte le token via `Authorization: Bearer`.
- **Droits API** : vérifier que le SA ne peut pas créer de Pods privilégiés, lister les Secrets, modifier des Roles, créer des CRD ou des webhooks. Tester avec `kubectl auth can-i --list --as=system:serviceaccount:secure:reader`. Un utilisateur anonyme doit être refusé (`system:anonymous`).
- **Sauvegarde/restauration** : `kubectl get clusterrolebinding,rolebinding -A -o yaml > rbac-backup.yaml` avant modification ; en cas d'erreur, `kubectl apply -f rbac-backup.yaml` ne supprime pas les surnuméraires, donc supprimer d'abord les liaisons créées ou restaurer depuis Git. Après changement, retester avec `auth can-i`.
- **Upgrade/bench** : `kubeadm upgrade plan`, composants versionnés, sauvegarde etcd ; `kube-bench` signale les écarts ; les corriger dans `/var/lib/kubelet/config.yaml`, les manifestes statiques et `kubeadm-config` plutôt que par une modification éphémère en mémoire.
- **Exposition API** : filtrer l'accès à 6443 par pare-feu/VPC ; `--anonymous-auth=false` sur l'apiserver (ou contrôle strict via `--anonymous-auth` et authorization), certificats clients valides ; éviter `cluster-admin` pour les utilisateurs normaux ; journaliser les appels.

## E.3 Corrigé du TP 3 — Durcir nœuds et Pods

- **Inventaire** : `systemctl list-units --type=service --state=running`, `ss -lntup`, `ps aux`. Services typiquement inutiles en lab : gestionnaires d'impression, avahi, cups, serveurs de démo, paquets de compilation. Conserver SSH, kubelet, runtime, CNI, kube-proxy selon le cluster. Vérifier les comptes UID 0 (`root` uniquement sauf comptes de service à justifier) et les binaires setuid.
- **Ports** : `readOnlyPort: 0` et `authentication.anonymous.enabled: false` dans `/var/lib/kubelet/config.yaml`, puis `sudo systemctl restart kubelet`. Vérifier `curl http://<node>:10255/pods` (échec) et `curl -k https://<node>:10250/pods` (non autorisé). Les arguments de kubelet peuvent aussi passer par `/var/lib/kubelet/kubeadm-flags.env` sur kubeadm : vérifier les deux fichiers.
- **Métadonnées** : la première règle egress avec `cidr: 169.254.169.254/32` et `except` identique est vide et inutile ; utiliser une seule règle qui autorise le reste en excluant les métadonnées et, si besoin, les plages privées. Pensez à autoriser le DNS. Test avant/après : le curl vers `169.254.169.254` expire ou est refusé, `getent hosts` fonctionne.
- **seccomp/capabilities** : sans `seccompProfile`, le défaut dépend du runtime (souvent `Unconfined`) ; avec `RuntimeDefault`, `grep Seccomp /proc/self/status` indique `Seccomp: 2` (filtre) et non `0`. Avec `drop: [ALL]`, il ne reste au plus que les capabilities nécessaires (`CapEff` réduit, idéalement 0). `chown`/`setuid` échouent ou sont limités.
- **AppArmor** : un profil `Localhost` doit être chargé sur chaque nœud (`aa-status`). En kind, le profil doit être chargé sur le nœud auquel le Pod est schedulé, ou il faut contourner via `RuntimeDefault`. Un refus d'écriture se vérifie par `touch /tmp/x` et `dmesg | grep -i apparmor`. Si le nœud ne supporte pas AppArmor, le runtime peut ignorer ou refuser ; le décrire dans le rapport.
- **Outils** : un manifeste avec `privileged: true`, `hostPath`, `:latest`, sans limites et `runAsUser: 0` obtient un mauvais score ; après correction (image par digest, non-root, seccomp, capabilities drop, limites, volumes explicites), KubeLinter ne signale plus de règle critique et Kubesec augmente. Les scores ne remplacent pas la vérification humaine.

## E.4 Corrigé du TP 4 — Isolation des charges

- **Isolation réseau** : `default-deny` dans `tenant-a` et `tenant-b`, DNS autorisé ; le client `tenant-a` joint le Service de `tenant-a` (Ingress autorisé depuis son namespace/label) mais pas celui de `tenant-b` (son trafic egress doit être limité au nécessaire ; sinon l'Ingress de `tenant-b` n'accepte pas `tenant-a`). Penser à autoriser les requêtes du client vers le DNS et à restreindre l'egress sinon le client pourrait tenter d'autres destinations.
- **Secrets** : un Role avec `resourceNames: [db]` et `verbs: [get]` ne donne pas `list`; le SA autorisé lit le Secret, un autre SA ou l'utilisateur `default` échoue. `immutable: true` fait échouer `kubectl patch secret`/`apply` sur les données ; la rotation exige un nouveau Secret/une nouvelle version et la mise à jour des Pods (ou un opérateur qui gère le cycle).
- **PSS restricted** : les refus citent les champs manquants (`allowPrivilegeEscalation != false`, `seccompProfile` non `RuntimeDefault`/`Localhost`, `capabilities.drop` sans ALL, `runAsNonRoot` non vrai, volume non autorisé). Le profil `baseline` interdit surtout les privilèges et hostPath ; `restricted` ajoute les exigences de contexte. Ne baissez pas le niveau du namespace pour accommoder un composant système : mettez-le dans un namespace dédié avec une revue.
- **Sandbox** : `runtimeClassName: gvisor` exige une RuntimeClass et un handler installé sur le nœud (`runsc`). Vérifier `kubectl get runtimeclasses`, `describe pod`, les événements ; un Pod privilégié ou avec des devices peut ne pas être supporté. Kata utilise une micro-VM avec un coût de démarrage/mémoire plus élevé.
- **Chiffrement** : Cilium WireGuard se vérifie avec `wg show` sur les nœuds et une capture (le trafic entre nœuds doit être chiffré) ; `cilium status` indique le mode. Istio `PeerAuthentication` `STRICT` exige des certificats pour tous les appels ; un client hors maillage échoue, les sondes/Jobs doivent être migrés ou exempter des ports (`excludeInboundPorts`) ; vérifier les logs du proxy et la présence du sidecar.
- **Socket runtime** : monter `/var/run/containerd/containerd.sock` dans un Pod permet de créer des conteneurs sur l'hôte, de monter des chemins de l'hôte et d'obtenir les privilèges effectifs du runtime : c'est une évasion. PSS `baseline`/`restricted` n'autorise pas `hostPath` de ce type ; l'admission doit le refuser.

## E.5 Corrigé du TP 5 — Chaîne logistique

- **Mauvais manifeste** : KubeLinter/Kubesec signalent `latest`, `privileged`, `hostPath`, absence de limites, `runAsUser: 0`. Trivy config signale les mauvaises configurations IaC. Correction : image par digest, non-root, `readOnlyRootFilesystem`, `allowPrivilegeEscalation: false`, capabilities drop ALL, `seccompProfile: RuntimeDefault`, limites et requests.
- **SBOM/scan** : `syft <image> -o cyclonedx-json > sbom.cdx.json` ; `trivy sbom sbom.cdx.json` ou `grype sbom:sbom.cdx.json`. Une vulnérabilité HIGH/CRITICAL dépend de la date et de l'image : citer un composant et sa version, et vérifier si un correctif est disponible ; sinon, documenter l'atténuation. Trivy/Grype peuvent signaler des CVE sans correctif (`--ignore-unfixed` les masque mais ne les résout pas).
- **Signature** : `cosign sign <image>@sha256:<digest>` puis `cosign verify --certificate-identity=<workflow> --certificate-oidc-issuer=https://token.actions.githubusercontent.com <image>@sha256:<digest>`. Modifier le digest ou présenter une image non signée fait échouer la vérification. En mode clé hors ligne, signer avec `--tlog-upload=false` puis vérifier avec `cosign verify --key cosign.pub --insecure-ignore-tlog=true` (cosign v2) ; en cosign v3, vérifiez les flags de format de bundle. Ne jamais committer la clé privée.
- **Kyverno/Gatekeeper** : appliquer en `Audit` d'abord, lire les `PolicyReport` (Kyverno) ou les événements de refus, puis passer en `Enforce` sur un namespace de lab. En Kyverno ≥ 1.13, utiliser `validate.failureAction` et `verifyImages[].failureAction` (les champs `spec.validationFailureAction*` sont dépréciés) ; pour une signature hors Rekor, déclarer `rekor.ignoreTlog: true`. Kyverno ≥ 1.19 déprécie `ClusterPolicy` au profit des politiques CEL : vérifier la version et adapter le schéma. Une image `:latest` échoue sur le motif `*@sha256:*` ou sur la liste de registres autorisés. Pour une vérification de signature, l'image doit être signée et le webhook de vérification joignable ; les namespaces système doivent être exemptés explicitement avec une revue.
- **Limites** : une image signée peut contenir du code malveillant si le build est compromis (d'où provenance/revue/SCA) ; une clé volée permet de signer des images malveillantes (d'où KMS/HSM, keyless et rotation) ; si le webhook de vérification est indisponible, `failurePolicy: Fail` bloque les créations (HA, timeouts, exemptions limitées). La défense en profondeur combine signature, provenance, SBOM, admission, politiques réseau et runtime.

## E.6 Corrigé du TP 6 — Détecter et répondre

- **Audit** : politique montée dans `/etc/kubernetes/audit` avec un volume hostPath correspondant et `--audit-policy-file`, `--audit-log-path` sur un volume accessible ; vérifier que l'apiserver redémarre (`crictl ps`, logs). Les événements contiennent `user.username`, `verb`, `objectRef.resource`, `objectRef.namespace`, `responseStatus.code`. `Metadata` ne contient pas le corps de la requête (donc pas la commande `exec`), `Request` contient le corps, `RequestResponse` aussi la réponse.
- **Simulation** : le `exec` apparaît avec l'utilisateur (souvent `kubernetes-admin` ou `system:serviceaccount:...`), le verbe `create` sur la sous-ressource `pods/exec` ; la commande n'apparaît pas en `Metadata`. Un `cat /etc/shadow` échoue si le conteneur est non-root ; l'important est de retrouver l'action et d'identifier l'identité utilisée.
- **Falco** : un shell lancé dans un conteneur déclenche une règle de type `Terminal shell in container` (ou la règle personnalisée) avec pod, namespace, image et commande. Une règle d'écriture dans `/etc` se déclenche sur `open_write and fd.name startswith /etc` ; ajouter une exception pour un workload légitime (par exemple un initContainer qui écrit un fichier de config) avec un macroscope/condition sur le namespace et le label. Falco alerte ; il ne bloque pas sans intégration de réponse.
- **Investigation** : collecter le YAML, `describe`, événements, journaux, processus (`ps auxf`), sockets (`ss -lntup`), fichiers récents, et copier l'audit (avec `NODE_CP`/`NODE` détectés dynamiquement si le nom du cluster change). L'`exec` de collecte ajoute des processus : le documenter et privilégier les copies/snapshots. Quarantaine : politique deny vers/depuis le Pod, vérifiée par un test réseau effectif ; elle exige un CNI qui applique les NetworkPolicy (Calico/Cilium, pas kindnet seul). Faire un `cordon` du nœud si nécessaire, puis snapshot, suppression et rotation des credentials.
- **Immuabilité** : avec `readOnlyRootFilesystem: true`, toute écriture hors volumes montés échoue (`touch /x` → `Read-only file system`) ; `/tmp` doit être un `emptyDir` si besoin. Les attributs `chattr +i` sur l'hôte empêchent la modification/suppression même par root (selon capabilities/FS) ; vérifier avec `lsattr`.
- **Réponse** : chronologie UTC ; détection (alerte, audit), confinement (NetworkPolicy, cordon), éradication (reconstruire les nœuds/Pods, corriger l'image/le RBAC/le secret, révoquer les tokens), récupération (redéploiement, surveillance). Persistance à vérifier : DaemonSets, CronJobs, webhooks, ClusterRoles/RoleBindings, Secrets, CRD, unités systemd ou clés SSH sur l'hôte, modifications de l'audit/Falco.

## E.7 Corrigé de l'examen blanc

### Partie 1 — Questions

1. `hostNetwork` partage la pile réseau et les ports du nœud : le Pod peut écouter sur des ports de l'hôte, joindre les métadonnées et les services locaux, contourner certaines NetworkPolicy (selon CNI), et entre en conflit de ports.
    - En `restricted`, il est interdit
    - Une exception doit être justifiée et isolée.

2. `Role` est limité à un namespace :
    - `ClusterRole` définit des permissions valables au niveau cluster ou réutilisables.
    - Un `RoleBinding` peut référencer un `ClusterRole` et n'accorder ses permissions que dans le namespace du RoleBinding
    - Un `ClusterRoleBinding` accorde partout.
    - Les ressources cluster-scoped (Nodes, CRD, PV) ne sont pas limitées par un RoleBinding.

3. Sans jeton monté, un attaquant qui obtient un accès au conteneur ne récupère pas directement un jeton de ServiceAccount pour appeler l'API :
    - Le Pod n'en a pas besoin s'il n'appelle pas l'API.
    - Si le Pod doit appeler l'API, montez un jeton de durée courte et un SA aux droits minimaux.

4. `EncryptionConfiguration` chiffre les ressources au repos dans etcd (dont les Secrets) selon les clés configurées.
    - Il ne protège pas les accès autorisés via l'API, les Secrets montés dans les Pods, les journaux qui les divulgueraient, les sauvegardes non chiffrées, ni les accès directs à etcd avec les certificats/clés.

5. Un Secret immutable ne peut pas être modifié par erreur ou par un attaquant ayant un accès limité :
    - Mais il faut le supprimer/recréer ou changer de nom pour le mettre à jour, et organiser la rotation et le redéploiement des consommateurs.

6. Le deny par défaut bloque tout egress, y compris les requêtes DNS des Pods vers CoreDNS (port 53 UDP/TCP), donc les noms ne se résolvent plus.
    - Ajouter une politique egress autorisant 53 vers les Pods `kube-dns` de `kube-system`, puis vérifier `getent`/`dig` et les autres flux nécessaires.

7. `RuntimeDefault` applique le profil seccomp par défaut du runtime, qui filtre les appels système dangereux et est portable.
    - `Unconfined` n'applique aucun filtre seccomp, augmentant la surface d'attaque du noyau.

8. Vérifier la source et la réputation de l'image, l'utilisateur (non-root), les paquets et la taille, la présence d'un digest, la signature et l'identité du signataire, la SBOM et les vulnérabilités, le registre et le pull policy.
    - La scanner avec Trivy/Grype et l'analyser avec KubeLinter/Kubesec avant de l'admettre.

9. L'audit de l'apiserver journalise les appels API (qui, quoi, quand, résultat), pas les appels système à l'intérieur des conteneurs, les processus, les fichiers ou les connexions réseau internes.
    - Falco observe le runtime et détecte des comportements (shell, écriture, réseau) que l'audit ne voit pas
    - Inversement, l'audit voit les actions API que Falco ne couvre pas.

10. Un attaquant peut créer des objets persistants (DaemonSet, CronJob, webhook, rôles, secrets) ou modifier l'audit/Falco pour rester et effacer ses traces.
    - Vérifier les objets récemment créés et les webhooks empêche de supprimer le Pod tout en laissant la porte d'entrée ouverte.


### Partie 2 — Exercices

**Exercice 1**

- Namespace `secure` avec labels `enforce/audit/warn: restricted` (version `latest` ou `v1.37`), puis Pod privilégié refusé (`violates PodSecurity`), Pod durci accepté. Vérifier les événements et `describe`.
- SA `reader`, Role avec `pods: get,list`, `secrets: get` et `resourceNames: [app-secret]`, RoleBinding. `kubectl auth can-i get pods -n secure --as=system:serviceaccount:secure:reader` → yes ; `get secrets` sans nom → no ; `get secret app-secret` → yes. Créer le Secret `app-secret`.
- Pod `secure/api` : `serviceAccountName: reader`, `automountServiceAccountToken: true`, `runAsNonRoot: true`, `runAsUser` non nul, `seccompProfile: RuntimeDefault`, `allowPrivilegeEscalation: false`, `capabilities.drop: [ALL]`, `readOnlyRootFilesystem: true`, requests/limits, `emptyDir` pour les écritures. Vérifier `id`, `grep Cap /proc/self/status` et `grep Seccomp /proc/self/status` via `exec`.
- NetworkPolicy deny par défaut ; DNS vers `kube-system`/`kube-dns` ; Ingress vers les Pods `app: api` depuis `secure` sur le port du conteneur. Un Pod dans un autre namespace échoue, un Pod `secure` autorisé (label) réussit, le DNS fonctionne. Preuves par `curl` et `getent`.

**Exercice 2**

- Manifeste apiserver : `--audit-policy-file`, `--audit-log-path`, volumes `audit-policy` et `audit-log` correctement montés ; politique avec Secrets en `Metadata` et RBAC/Pods en `Request` (ou `Metadata` selon l'énoncé), `omitStages: [RequestReceived]`. Vérifier le Pod apiserver et `kubectl get --raw=/readyz`. Créer un RoleBinding et lire un Secret, puis `jq` sur le journal pour retrouver utilisateur, verbe, ressource, code.
- `exec` : événement `verb: create`, `objectRef.subresource: exec`, `objectRef.resource: pods`, utilisateur et Pod. En `Metadata`, le corps de la requête (la commande) n'est pas inclus ; il faudrait `Request`.
- Falco : installer/déployer, provoquer `kubectl exec ... -- sh`, retrouver l'alerte `shell` dans les logs du DaemonSet. Règle `open_write and fd.name startswith /etc` testée par `touch /etc/test` dans un conteneur ; exception pour un workload légitime (namespace/label). Falco détecte et alerte ; sans réponse automatisée ou contrôle préventif, il n'empêche pas l'action.

**Exercice 3**

- SBOM : `syft`/`trivy image --format cyclonedx`, puis `trivy sbom`/`grype`. Citer un composant et sa version et une CVE ou expliquer l'absence de vulnérabilité connue.
- cosign : signer, vérifier avec identité/émetteur (keyless) ou clé publique. Un digest modifié/non signé ou une identité différente échoue à `cosign verify`. En production, protéger la clé privée (KMS/HSM) ou utiliser keyless avec des identités OIDC strictes.
- Kyverno : politique `validate` sur `*@sha256:*` et registre `registry.example/*`, test en `Audit` puis `Enforce` ; `:latest` refusé. Gatekeeper équivalent avec `ConstraintTemplate` Rego et `Constraint`. Vérifier les événements et les rapports.
- Limites : build compromis (signature valide mais code malveillant → provenance, revue, SCA, isolation du runner) ; clé volée (rotation, KMS, keyless) ; webhook indisponible (HA, timeouts, exemptions strictes, `failurePolicy` réfléchi) ; registre compromis (contrôle d'accès, immutabilité, miroir, vérification de signature).

### Partie 3 — Cas d'incident

**Cas A**

1. Périmètre : Pod `front`, ServiceAccount `default` (jeton monté), nœud (CPU saturé, possible évasion/conteneur privilégié), image `front:latest` (Docker Hub), autres charges sur le nœud, secrets accessibles.
    - À vérifier avant suppression : DaemonSets/CronJobs/webhooks/CRD créés récemment, Roles/RoleBindings/ClusterRoleBindings, Secrets/ConfigMaps, journaux d'audit et Falco, accès au socket/runtime, état du nœud (processus, unités systemd, clés SSH, binaires modifiés), NetworkPolicy et images.

2. Collecte/confinement : `kubectl get pod -o yaml`, `describe`, événements, logs :
    - `exec` pour `ps auxf`, `ss -lntup`, fichiers récents, `id`, `cat /proc/self/status`
    - Copier l'audit et les logs Falco
    - `tcpdump` sur l'IP du Pod
    - `crictl inspect/logs`
    - Snapshot du volume/disque si possible.
    - Confiner par NetworkPolicy deny (garder DNS si nécessaire pour l'enquête), `cordon` le nœud et retirer-le du load balancer
    - Ne pas supprimer le Pod tout de suite.

3. Éradication : reconstruire le nœud ou le recréer (ne pas faire confiance à un nœud potentiellement compromis) :
    - Supprimer les charges et objets persistants identifiés
    - Révoquer/rotationner les tokens du SA `default`, les Secrets et clés accessibles
    - Reconstruire l'image depuis une source saine, la scanner, la signer, épingler par digest
    - Supprimer `default` token mount
    - Appliquer PSS, admission, deny réseau, Falco, audit et alertes
    - Examiner comment l'accès a été obtenu.


**Cas B**

1. L'apiserver ne démarre pas : `hostPath` pointe vers un répertoire qui ne contient pas la politique ou le volume n'est pas monté au bon endroit
    - Les flags peuvent aussi être invalides.
    - `kubectl` échoue car l'API est indisponible.
    - Accéder aux logs par `crictl ps -a`/`crictl logs <id>` sur le nœud du plan de contrôle, `journalctl -u kubelet`, logs du conteneur apiserver si visible, et examiner le manifeste statique.
    - Vérifier aussi l'espace disque et les permissions du fichier.

2. Corriger le `hostPath` (ou déplacer la politique dans le répertoire monté), vérifier que le fichier est lisible par le conteneur, que le volume est monté sur `/etc/kubernetes/audit` et que les flags pointent vers ce chemin.
    - Kubelet recrée le conteneur après modification
    - Vérifier `crictl ps`, `kubectl get --raw=/readyz` et les logs.
    - Ne pas réinitialiser le cluster.

3. Mesures : tester les modifications en lab, valider la politique avec un outil ou un apiserver de test, sauvegarder le manifeste avant édition, vérifier les chemins/volumes et la syntaxe, surveiller l'espace disque et la rotation.
    - Après rétablissement, générer une action (créer un ConfigMap) et vérifier sa présence dans `/var/log/kubernetes/audit.log` avec `jq`
    - Vérifier que les Secrets ne sont pas journalisés en clair et que la rotation fonctionne.
