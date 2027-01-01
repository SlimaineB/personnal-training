# Module 3 : System Hardening

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir**
>
> Le module 3 durcit trois couches : l'hôte (surface minimale, accès root exceptionnel, socket runtime interdit aux Pods), le noyau (AppArmor par chemins, seccomp par syscalls, capabilities réduites à zéro puis ajoutées au strict nécessaire) et le manifeste (`runAsNonRoot`, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem`, seccomp `RuntimeDefault`). Les scanners statiques donnent un signal rapide, mais seuls l'admission et la vérification à l'exécution imposent réellement la politique.

## 3. La construction mentale

![Carte du chapitre : Module 3 : System Hardening](assets/parcours/03-system-hardening.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **3.1 Réduire l'empreinte du nœud**
- **3.2 AppArmor : un règlement de copropriété par chemins**
- **3.3 seccomp : filtrer les appels système**
- **3.4 Capabilities et securityContext**
- **3.5 Analyse statique : utile mais pas suffisante**

## 4. Le mécanisme réel

<!-- CONCEPT:kubernetes-pod-security -->

### 3.1 Réduire l'empreinte du nœud

Un nœud Kubernetes est une machine Linux complète : le kubelet, le runtime de conteneurs (containerd ou CRI-O), le CNI et les agents de sécurité y tournent souvent en root ou avec des capacités élevées, et parlent à l'apiserver avec des identités puissantes. Les conteneurs partagent le noyau de l'hôte : une faille kernel, un montage `hostPath`, un socket de runtime monté ou un conteneur `privileged` peut transformer une compromission applicative en compromission du nœud, puis du cluster. Réduire l'empreinte ne remplace pas l'isolation des Pods, mais elle diminue ce qu'un attaquant trouve après y être parvenu : moins de binaires à détourner, moins de services à pivoter, moins de comptes et de clés à voler.

Le raisonnement par défaut est celui du **moindre privilège** à tous les étages. Sur l'hôte, cela signifie : une image système minimale ou immuable (Talos, Bottlerocket, Flatcar, distribution durcie) ; pas de compilateur, de shell interactif ni de gestionnaire de paquets inutiles ; les services qui ne servent pas sont désactivés ; SSH restreint aux clés nominatives, avec `PermitRootLogin no` et `PasswordAuthentication no` ; `sudo` journalisé et limité. Un nœud immuable complique aussi la vie de l'administrateur : la mise à jour passe par l'image système, le débogage par des conteneurs éphémères ou un accès hors bande. Le compromis doit être explicite, pas subi.

L'inventaire doit être concret. Relevez les paquets installés et les services actifs, les comptes avec shell ou UID 0, les clés autorisées dans `authorized_keys`, les ports en écoute (`ss -lntup`), les modules noyau chargés, les binaires setuid, les permissions des fichiers sensibles. Sur un nœud de lab, une commande comme `ss -lntup` révèle vite un kubelet en 10250, un runtime sur son socket Unix, parfois un port de métriques ou un serveur de debug oublié. Les fichiers qui comptent, `/etc/kubernetes/pki`, les kubeconfigs, `/etc/kubernetes/encryption-config.yaml`, les journaux d'audit, les clés SSH, doivent être en `600` ou `700` selon le cas, avec un propriétaire dédié. Un fichier de configuration lisible par tous peut contenir une clé de chiffrement ou un jeton d'administration.

Le socket du runtime est l'équivalent d'un accès root : `/run/containerd/containerd.sock` permet de créer, d'inspecter ou de supprimer des conteneurs, et donc souvent de monter le système de fichiers de l'hôte. Ne le montez jamais dans un Pod, et vérifiez qu'aucun `hostPath` ne l'expose. De la même manière, `hostPID` permet de voir et de signaler les processus de l'hôte, `hostNetwork` partage sa pile réseau et ses ports, `hostIPC` partage la mémoire inter-processus. Ces champs sont des frontières de confiance : chacun doit être justifié par un besoin précis et listé dans une exception. Un audit utile consiste à lister tous les Pods qui utilisent un `hostPath`, `hostNetwork`, `hostPID` ou `privileged` et à expliquer pourquoi ; dans un cluster bien tenu, cette liste est courte et connue.

### 3.2 AppArmor : un règlement de copropriété par chemins

**AppArmor** est un module **LSM** (Linux Security Module) qui restreint les opérations d'un processus : accès aux fichiers, capabilities, réseau, montages. Contrairement à SELinux, qui raisonne par étiquettes et par types, AppArmor raisonne par **chemins** et par opérations : un profil autorise `/etc/** r` en lecture, `/tmp/** rw` en lecture-écriture, et refuse `deny /usr/bin/** x`. Le profil est compilé par `apparmor_parser` puis chargé dans le noyau ; le runtime de conteneurs l'attache au processus du conteneur au démarrage, et les processus enfants en héritent.

Un profil peut être en mode `enforce` (les accès non autorisés sont refusés et journalisés) ou en mode `complain` (les accès sont autorisés mais journalisés). Le mode `complain` est utile pour construire et tester un profil sur un workload réel avant de le durcir, comme un mode « observation » d'un pare-feu. Dans Kubernetes, `securityContext.appArmorProfile` accepte trois types : `RuntimeDefault` (profil par défaut du runtime, qui interdit déjà certains montages et accès), `Localhost` (profil nommé que vous avez installé sur le nœud) et `Unconfined` (confinement désactivé, à éviter). Les versions anciennes utilisaient l'annotation `container.apparmor.security.beta.kubernetes.io/<conteneur>: localhost/<profil>` ; connaissez-la pour lire les manifestes existants.

La difficulté principale est opérationnelle : un profil `Localhost` doit exister sur **chaque nœud** où un Pod peut être programmé. Sur un cluster autoscalé ou hétérogène, si le profil manque sur un nouveau nœud, le Pod échoue avec une erreur du type « profile not found » ou « apparmor denied ». Il faut donc distribuer les profils par l'image du nœud, un DaemonSet ou une configuration de machine, et prévoir leur mise à jour. Modifier un profil sur le nœud n'affecte pas forcément les conteneurs déjà démarrés : leur processus a hérité du profil au lancement, et un redémarrage du Pod est souvent nécessaire. Les refus se lisent dans `dmesg` ou `journalctl -k` (`apparmor="DENIED"`), dans les événements du Pod et parfois dans les logs du runtime.

Exemple minimal de référencement :

```yaml
securityContext:
  appArmorProfile:
    type: Localhost
    localhostProfile: cks-deny-write
```

Testez toujours avec un Pod de démonstration sur chaque type de nœud. Un profil qui refuse l'écriture dans `/tmp` doit faire échouer `touch /tmp/x`, tandis qu'un Pod sans restriction réussit. Vérifiez que l'application ne casse pas sur ses écritures légitimes (cache, sockets, fichiers temporaires) : un profil trop strict produit des erreurs peu explicites et des redémarrages en boucle. En production, commencez par `RuntimeDefault` pour toutes les charges, puis ajoutez des profils `Localhost` là où le besoin de confinement est justifié, avec un test et une revue documentés.

### 3.3 seccomp : filtrer les appels système

**seccomp** (secure computing mode) est un mécanisme du noyau qui filtre les **appels système** (syscalls). Un filtre BPF attaché au processus examine à chaque appel le numéro de l'appel, et éventuellement quelques arguments scalaires, puis renvoie une action : `ALLOW`, `ERRNO` (l'appel échoue avec une erreur), `KILL_PROCESS`, `TRAP` ou `LOG`. Le filtre s'applique au thread et est hérité par les threads et processus enfants. Il ne peut pas inspecter le contenu pointé par un argument (un chemin de fichier, un buffer) ce qui explique pourquoi seccomp ne remplace ni AppArmor ni les permissions Unix.

Dans Kubernetes, `securityContext.seccompProfile` propose `RuntimeDefault` (profil raisonnable fourni par le runtime, recommandé et exigé par PSS `restricted`), `Unconfined` (aucun filtre, à éviter) et `Localhost` (profil JSON placé sur le nœud). Le mode `RuntimeDefault` ne demande aucun fichier et bloque déjà plusieurs appels dangereux comme `ptrace`, `mount`, `kexec_load` ou `bpf` selon les versions. Un profil `Localhost` doit être déposé dans le répertoire de seccomp du kubelet (souvent `/var/lib/kubelet/seccomp/`) sur chaque nœud et référencé par un chemin relatif à ce répertoire ; le Pod échoue au démarrage si le fichier manque ou si le JSON est invalide.

Un profil personnalisé se construit à partir d'une trace réelle, pas d'une liste théorique. L'approche saine : exécuter l'application sous `strace` ou un outil équivalent, relever les appels réellement utilisés, autoriser ceux-là et renvoyer `ERRNO` pour le reste, puis élargir progressivement en écoutant les erreurs. Un profil minimal qui n'autorise que `read`, `write`, `exit`, `futex` ou `mmap` cassera vite une application qui utilise `epoll_wait`, `socket`, `clone`, `openat` ou `getrandom`. Le mode `SCMP_ACT_LOG` permet d'observer les appels qui seraient bloqués avant de passer à un refus effectif, ce qui réduit les mauvaises surprises. Testez les images qui embarquent leur propre runtime (Java, Go avec cgo, navigateurs headless) : elles peuvent appeler des syscalls bloqués et échouer avec un `Operation not permitted` peu explicite.

Vérifier le profil effectif demande de regarder à la fois le manifeste et le processus :

```bash
kubectl get pod app -o jsonpath='{.spec.securityContext.seccompProfile}{"\n"}'
kubectl exec app -- grep -E 'Seccomp|Cap' /proc/self/status
```

`Seccomp: 2` indique qu'un filtre est actif ; `Seccomp: 0` indique aucun filtre. Les champs `CapEff`, `CapPrm` et `CapBnd` montrent les capabilities effectives. En cas d'échec au démarrage avec un message mentionnant seccomp, lisez `kubectl describe pod` et les événements : le profil `Localhost` est probablement absent ou invalide. La remédiation consiste soit à fournir le profil sur le nœud, soit à revenir à `RuntimeDefault` si la tâche le permet. Ne désactivez pas seccomp pour faire taire une erreur sans comprendre quel appel est bloqué : un conteneur sans filtre conserve une surface d'exploitation noyau bien plus large.

### 3.4 Capabilities et securityContext

Les **capabilities** Linux découpent les pouvoirs de root en privilèges nommés : `CAP_NET_ADMIN` pour administrer le réseau, `CAP_SYS_PTRACE` pour tracer des processus, `CAP_DAC_READ_SEARCH` pour contourner certaines lectures de fichiers, `CAP_CHOWN` pour changer de propriétaire, `CAP_NET_BIND_SERVICE` pour écouter sur un port inférieur à 1024. Un processus root possède typiquement un ensemble de capabilities effectives, permises et héritables ; un processus non-root peut en recevoir via un binaire setuid, un fichier marqué par `setcap` ou l'héritage. Un runtime de conteneurs accorde par défaut un ensemble limité (souvent `CHOWN`, `DAC_OVERRIDE`, `FOWNER`, `FSETID`, `KILL`, `SETGID`, `SETUID`, `SETFCAP`, `NET_BIND_SERVICE`, `NET_RAW`, `SYS_CHROOT`, `MKNOD`, `AUDIT_WRITE`). `capabilities.drop: ["ALL"]` retire tout, puis `add` réintroduit uniquement le nécessaire. L'ordre compte : ajouter `NET_BIND_SERVICE` sans supprimer `ALL` conserve aussi les capabilities par défaut.

Un `securityContext` durci combine plusieurs verrous complémentaires. `runAsNonRoot: true` est vérifié par le kubelet au démarrage : si l'image a `USER 0` ou si `runAsUser: 0` est explicite, le conteneur est refusé. `runAsUser`, `runAsGroup` et `fsGroup` fixent des UID/GID non nuls et les droits des volumes. `allowPrivilegeEscalation: false` positionne `no_new_privs` : un binaire setuid ou un fichier avec capabilities ne peut plus élever ses privilèges, même si le bit setuid est présent dans l'image. `readOnlyRootFilesystem: true` monte la racine du conteneur en lecture seule : l'application doit écrire dans des volumes montés (`emptyDir`, PVC) ou des chemins déclarés ; cela bloque une partie des techniques de persistance dans `/tmp` ou `/usr/local/bin`, mais pas l'écriture dans un volume inscriptible. `seccompProfile` et `appArmorProfile` ajoutent respectivement le filtrage des syscalls et le confinement par chemins.

Exemple de Pod durci, à adapter à l'application :

```yaml
securityContext:
  runAsNonRoot: true
  seccompProfile: {type: RuntimeDefault}
containers:
- name: app
  securityContext:
    allowPrivilegeEscalation: false
    readOnlyRootFilesystem: true
    capabilities: {drop: ["ALL"]}
```

`privileged: true` est un cas à part : il donne tous les devices, désactive seccomp et AppArmor et monte `/sys` et `/proc` avec des permissions larges. Il doit être interdit par défaut et audité comme une exception. `hostNetwork`, `hostPID` et `hostIPC` cassent chacun une frontière d'isolation et doivent être justifiés individuellement. `procMount: Unmasked` expose des parties de `/proc` normalement masquées ; `hostPath` en écriture peut modifier le nœud. Enfin, les volumes montés doivent rester cohérents avec `runAsNonRoot` : un volume appartenant à root et inscriptible par tous peut annuler une partie du bénéfice.

L'analogie des clés spéciales aide à mémoriser : root n'est plus un trousseau universel mais une série de clés séparées, et le bon `securityContext` ne laisse sur le porte-clés que celles que l'application utilise vraiment. Une application qui écoute sur 8080 n'a pas besoin de `NET_BIND_SERVICE` ; une application qui n'écrit que dans `/tmp` n'a pas besoin d'un rootfs inscriptible ; une application qui n'appelle pas l'API n'a pas besoin de jeton de ServiceAccount. Chaque capacité retirée réduit le rayon d'action d'une compromission.

Vérifiez les capabilities effectives après démarrage :

```bash
kubectl exec app -- grep Cap /proc/self/status
kubectl exec app -- sh -c 'id; touch /tmp/x 2>&1 || true'
```

Un `CapEff` à `0000000000000000` (ou très réduit) et un `touch` refusé sur un rootfs en lecture seule confirment le durcissement. Si l'application a besoin d'écrire, montez un `emptyDir` sur le chemin concerné plutôt que de rendre toute la racine inscriptible. Si elle a besoin d'un port privilégié, préférez un port supérieur à 1024 ou ajoutez seulement `NET_BIND_SERVICE` après `drop: ["ALL"]`.

### 3.5 Analyse statique : utile mais pas suffisante

Les outils d'analyse statique lisent un manifeste ou une image avant déploiement et signalent des mauvaises configurations. **Kubesec** attribue un score numérique à un Pod ; **kube-linter** et **kube-score** appliquent des règles de bonnes pratiques (limites, sondes, `securityContext`, tag d'image) ; **Trivy** analyse images, systèmes de fichiers et configurations IaC ; **Checkov** couvre Kubernetes et Terraform ; **Conftest/OPA** permet des politiques personnalisées sur du YAML. Leur intérêt est de donner un retour rapide en CI et de rendre les règles explicites. Leur limite est double : ils lisent le texte déclaré, pas le comportement réel, et ils produisent des faux positifs, notamment sur les DaemonSets système qui ont légitimement besoin de privilèges.

Un score élevé n'est pas une mesure de sécurité. Kubesec peut attribuer un bon score à un Pod dont l'image contient une backdoor ou une CVE critique, ou à un manifeste qui sera muté par un webhook après le scan. Un scanner de configuration ne voit ni les valeurs injectées par Helm ou Kustomize, ni les mutations à l'admission, ni l'image réellement tirée. Un scanner d'image détecte des vulnérabilités connues dans les paquets et bibliothèques, pas un comportement malveillant ni une configuration dangereuse de l'application. Les sévérités dépendent de la base de vulnérabilités et du moment du scan : une CVE `CRITICAL` dans une bibliothèque non exposée n'a pas le même poids qu'une CVE `HIGH` dans un composant accessible depuis Internet.

Exemples d'usage en CI :

```bash
kube-linter lint manifests/
kubesec scan pod.yaml | jq '.[0].score, .[0].advice'
trivy config --severity HIGH,CRITICAL manifests/
```

Définissez des seuils et des exceptions explicites : échec sur les règles critiques (privileged, `hostNetwork`, `runAsUser: 0`, absence de seccomp, Secret en clair), avertissement sur les règles de qualité (limites, sondes). Versionnez le fichier d'exceptions avec un propriétaire et une date de revue. Évitez les `|| true` dans les scripts CI, qui transforment un contrôle en simple information et masquent les régressions. Archivez les rapports avec le commit ou le digest de l'image pour pouvoir répondre à la question « cette image a-t-elle été scannée dans cet état ? ».

## 5. L'application

**Objectifs du chapitre**

- appliquer et prouver les contrôles système.

**Mise en pratique guidée**

- **3.6 TP 3 : Durcir les nœuds et les Pods** — appliquer et prouver les contrôles système.
  - Étapes : Préparation · Étape 1 : Inventaire de l'hôte · Étape 2 : Kubelet : port en lecture seule et accès anonyme · Étape 3 : Bloquer les métadonnées cloud depuis un Pod

## 6. La vérification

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
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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
> | **Moindre privilège** | Chaque processus, utilisateur et conteneur ne reçoit que le nécessaire | `root` dans un conteneur n'est pas `root` sur l'hôte si namespaces et capabilities sont limités, mais reste dangereux |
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

Un nœud minimal (Talos, Bottlerocket, Flatcar, ou distribution durcie) n'a ni shell interactif ni gestionnaire de paquets ni outils de compilation, ce qui complique la vie de l'attaquant, et parfois celle de l'administrateur. Le compromis doit être explicite : sur un nœud immuable, la mise à jour passe par l'image système, le débogage par des outils hors bande ou des conteneurs éphémères, et l'accès SSH est remplacé par une API de configuration ou un accès de secours. Sur une distribution classique, l'administrateur doit compenser par une politique de paquets, un pare-feu, une gestion des comptes et une surveillance d'intégrité. Dans les deux cas, l'inventaire sert à prouver ce qui tourne réellement, pas à cocher une liste : un service désactivé au démarrage peut être réactivé par un paquet ou un script de configuration, et un port ouvert peut être créé par un composant du cluster plutôt que par un daemon système. Relisez donc l'inventaire après chaque changement majeur et comparez-le à une baseline.

L'accès root sur le nœud doit être traité comme un accès de secours, pas comme une méthode d'administration quotidienne. Les clés SSH doivent être nominatives, protégées par phrase de passe, restreintes par groupe et par adresse source ; `PermitRootLogin no` et `PasswordAuthentication no` suppriment les attaques par force brute. `sudo` doit être journalisé et limité aux commandes nécessaires. Les fichiers sensibles, `/etc/kubernetes/pki`, les kubeconfigs, `/etc/kubernetes/encryption-config.yaml`, les journaux d'audit, les clés SSH, doivent avoir des permissions restrictives (`600`/`700` selon le cas) et un propriétaire dédié. Le socket du runtime (`/run/containerd/containerd.sock`) est équivalent à root : ne le montez jamais dans un Pod, et vérifiez qu'aucun volume `hostPath` ne l'expose. Un contrôle utile est de lister les Pods qui montent un `hostPath` et de justifier chacun : dans un cluster bien tenu, la liste doit être courte et connue.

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

Le mécanisme est un filtre BPF attaché au processus par le noyau : à chaque appel système, le filtre compare le numéro d'appel (et éventuellement certains arguments scalaires) aux règles du profil et renvoie une action, `ALLOW`, `ERRNO` (l'appel échoue avec une erreur), `KILL_PROCESS`, `TRAP`, `LOG`. Le filtre s'applique au thread et est hérité par les threads et processus enfants ; il ne peut pas inspecter le contenu pointé par un argument (un chemin de fichier, un buffer), ce qui explique pourquoi seccomp ne remplace pas AppArmor ou les permissions Unix. Un profil minimal qui n'autorise que `read`, `write`, `exit`, `futex`, `mmap`, etc. bloquera rapidement une application réelle qui utilise `epoll_wait`, `socket`, `clone`, `openat` ou `getrandom` ; il faut donc construire le profil à partir d'une trace réelle (`strace`, `seccomp-tools`, `oci-seccomp-bpf-hook`), puis élargir progressivement. Le mode `SCMP_ACT_LOG` (ou `SCMP_ACT_ERRNO` avec journalisation) permet d'observer les appels qui seraient bloqués avant de passer en production ; en `RuntimeDefault`, le runtime fournit déjà un profil raisonnable qui bloque les appels dangereux (par exemple `ptrace`, `mount`, `kexec_load`, `bpf` selon version) sans exiger un JSON maison.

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

## 3.6 TP 3 : Durcir les nœuds et les Pods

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

### Étape 1 : Inventaire de l'hôte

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

### Étape 2 : Kubelet : port en lecture seule et accès anonyme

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

### Étape 3 : Bloquer les métadonnées cloud depuis un Pod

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

### Étape 4 : seccomp : comparer sans profil et `RuntimeDefault`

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

### Étape 5 : Capabilities et racine en lecture seule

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

### Étape 6 : AppArmor avec profil `Localhost`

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

### Étape 7 : Analyse statique avec kubesec et kube-linter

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
<!-- DETAIL:FIN -->
