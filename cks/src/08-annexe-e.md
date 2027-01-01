# Annexe E : Corrigés des TP et de l'examen blanc

<!-- ESSENTIEL:DEBUT -->
## En bref

Les corrigés proposent une démarche et des commandes représentatives. Les noms de contrôleurs, de CRD, d'interfaces et les sorties varient selon le cluster : l'important est la méthode, la preuve et la vérification. - **NetworkPolicy** : créer `default-deny` (Ingress + Egress), puis une politique DNS autorisant UDP/TCP 53 vers les Pods `kube-dns` de `kube-system` (avec `namespaceSelector` sur `kubernetes.io/metadata.name: kube-system` et `podSelector` `k8s-app: kube-dns`). Autoriser l'Ingress vers le service applicatif depuis les clients voulus, port du conteneur. Preuve : `curl` depuis un Pod autorisé (succès), depuis un Pod non marqué ou un autre namespace (timeout), `getent hosts` (DNS OK).
- **TLS Ingress** : générer une clé et un certificat auto-signé avec SAN `DNS:app.example.test` (`openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj "/CN=app.example.test" -addext "subjectAltName=DNS:app.example.test"`), créer le Secret TLS dans le namespace de l'Ingress, référencer `secretName`, tester `curl -k --resolve app.example.test:443:<ip> https://app.example.test` et `openssl s_client -connect <ip>:443 -servername app.example.test` (SAN, dates). Cause fréquente d'échec : Secret dans un autre namespace, mauvais nom, TLS non activé, contrôleur Ingress absent.
- **Métadonnées** : tester `curl -sS --max-time 2 http://169.254.169.254/latest/meta-data/` depuis un Pod ; appliquer une politique egress qui refuse cette IP (autoriser le DNS par ailleurs). Vérifier que le refus est logique et que le DNS/app fonctionne. En cloud, IMDSv2 + hop limit 1 est la défense côté instance ; la NetworkPolicy est une défense en profondeur.
- **kubelet** : `readOnlyPort: 0` dans la configuration kubelet, redémarrage, puis `curl http://<node>:10255/pods` doit échouer. Pour le port 10250, l'accès anonyme doit être désactivé (`authentication.anonymous.enabled: false`) et l'autorisation en mode `Webhook`/`RBAC` ; vérifier `kubectl auth can-i --as=system:anonymous get nodes`.
- **Pod Security** : label `pod-security.kubernetes.io/enforce=restricted` sur un namespace de lab ; un Pod privilégié est refusé avec un message `violates PodSecurity`, un Pod durci (runAsNonRoot, seccomp,capabilities drop, allowPrivilegeEscalation false) passe. `warn` et `audit` permettent d'observer avant d'imposer.
- **Assets** : `kubectl api-resources` et `kubectl explain pod.spec.securityContext` donnent les champs exacts selon la version ; ne pas se fier à une ancienne syntaxe d'annotation AppArmor.

## Parcours du chapitre

- E.1 Corrigé du TP 1 : Socle sécurisé
- E.2 Corrigé du TP 2 : Identités et API
- E.3 Corrigé du TP 3 : Durcir nœuds et Pods
- E.4 Corrigé du TP 4 : Isolation des charges
- E.5 Corrigé du TP 5 : Chaîne logistique
- E.6 Corrigé du TP 6 : Détecter et répondre
- E.7 Corrigé de l'examen blanc
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Les corrigés proposent une démarche et des commandes représentatives. Les noms de contrôleurs, de CRD, d'interfaces et les sorties varient selon le cluster : l'important est la méthode, la preuve et la vérification.

## E.1 Corrigé du TP 1 : Socle sécurisé

- **NetworkPolicy** : créer `default-deny` (Ingress + Egress), puis une politique DNS autorisant UDP/TCP 53 vers les Pods `kube-dns` de `kube-system` (avec `namespaceSelector` sur `kubernetes.io/metadata.name: kube-system` et `podSelector` `k8s-app: kube-dns`). Autoriser l'Ingress vers le service applicatif depuis les clients voulus, port du conteneur. Preuve : `curl` depuis un Pod autorisé (succès), depuis un Pod non marqué ou un autre namespace (timeout), `getent hosts` (DNS OK).
- **TLS Ingress** : générer une clé et un certificat auto-signé avec SAN `DNS:app.example.test` (`openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj "/CN=app.example.test" -addext "subjectAltName=DNS:app.example.test"`), créer le Secret TLS dans le namespace de l'Ingress, référencer `secretName`, tester `curl -k --resolve app.example.test:443:<ip> https://app.example.test` et `openssl s_client -connect <ip>:443 -servername app.example.test` (SAN, dates). Cause fréquente d'échec : Secret dans un autre namespace, mauvais nom, TLS non activé, contrôleur Ingress absent.
- **Métadonnées** : tester `curl -sS --max-time 2 http://169.254.169.254/latest/meta-data/` depuis un Pod ; appliquer une politique egress qui refuse cette IP (autoriser le DNS par ailleurs). Vérifier que le refus est logique et que le DNS/app fonctionne. En cloud, IMDSv2 + hop limit 1 est la défense côté instance ; la NetworkPolicy est une défense en profondeur.
- **kubelet** : `readOnlyPort: 0` dans la configuration kubelet, redémarrage, puis `curl http://<node>:10255/pods` doit échouer. Pour le port 10250, l'accès anonyme doit être désactivé (`authentication.anonymous.enabled: false`) et l'autorisation en mode `Webhook`/`RBAC` ; vérifier `kubectl auth can-i --as=system:anonymous get nodes`.
- **Pod Security** : label `pod-security.kubernetes.io/enforce=restricted` sur un namespace de lab ; un Pod privilégié est refusé avec un message `violates PodSecurity`, un Pod durci (runAsNonRoot, seccomp,capabilities drop, allowPrivilegeEscalation false) passe. `warn` et `audit` permettent d'observer avant d'imposer.
- **Assets** : `kubectl api-resources` et `kubectl explain pod.spec.securityContext` donnent les champs exacts selon la version ; ne pas se fier à une ancienne syntaxe d'annotation AppArmor.

## E.2 Corrigé du TP 2 : Identités et API

- **RBAC** : un Role limite les permissions à un namespace ; un RoleBinding l'attribue dans ce namespace. Un ClusterRole s'utilise avec un RoleBinding pour accorder un accès limité à un namespace (par exemple `view`) ou avec un ClusterRoleBinding pour tout le cluster. `kubectl auth can-i list pods -n secure --as=system:serviceaccount:secure:reader` doit répondre `yes` ; `... get secrets` (sans nom) `no`. Le Role avec `resourceNames` n'autorise que le Secret nommé pour `get` ; `list`/`watch` ne peuvent pas être filtrés par `resourceNames` de la même manière et doivent être refusés.
- **Token** : `kubectl create token reader -n secure --duration=1h` produit un JWT ; un Pod avec `automountServiceAccountToken: true` monte `/var/run/secrets/kubernetes.io/serviceaccount/token`. `automountServiceAccountToken: false` supprime ce montage. L'API server accepte le token via `Authorization: Bearer`.
- **Droits API** : vérifier que le SA ne peut pas créer de Pods privilégiés, lister les Secrets, modifier des Roles, créer des CRD ou des webhooks. Tester avec `kubectl auth can-i --list --as=system:serviceaccount:secure:reader`. Un utilisateur anonyme doit être refusé (`system:anonymous`).
- **Sauvegarde/restauration** : `kubectl get clusterrolebinding,rolebinding -A -o yaml > rbac-backup.yaml` avant modification ; en cas d'erreur, `kubectl apply -f rbac-backup.yaml` ne supprime pas les surnuméraires, donc supprimer d'abord les liaisons créées ou restaurer depuis Git. Après changement, retester avec `auth can-i`.
- **Upgrade/bench** : `kubeadm upgrade plan`, composants versionnés, sauvegarde etcd ; `kube-bench` signale les écarts ; les corriger dans `/var/lib/kubelet/config.yaml`, les manifestes statiques et `kubeadm-config` plutôt que par une modification éphémère en mémoire.
- **Exposition API** : filtrer l'accès à 6443 par pare-feu/VPC ; `--anonymous-auth=false` sur l'apiserver (ou contrôle strict via `--anonymous-auth` et authorization), certificats clients valides ; éviter `cluster-admin` pour les utilisateurs normaux ; journaliser les appels.

## E.3 Corrigé du TP 3 : Durcir nœuds et Pods

- **Inventaire** : `systemctl list-units --type=service --state=running`, `ss -lntup`, `ps aux`. Services typiquement inutiles en lab : gestionnaires d'impression, avahi, cups, serveurs de démo, paquets de compilation. Conserver SSH, kubelet, runtime, CNI, kube-proxy selon le cluster. Vérifier les comptes UID 0 (`root` uniquement sauf comptes de service à justifier) et les binaires setuid.
- **Ports** : `readOnlyPort: 0` et `authentication.anonymous.enabled: false` dans `/var/lib/kubelet/config.yaml`, puis `sudo systemctl restart kubelet`. Vérifier `curl http://<node>:10255/pods` (échec) et `curl -k https://<node>:10250/pods` (non autorisé). Les arguments de kubelet peuvent aussi passer par `/var/lib/kubelet/kubeadm-flags.env` sur kubeadm : vérifier les deux fichiers.
- **Métadonnées** : la première règle egress avec `cidr: 169.254.169.254/32` et `except` identique est vide et inutile ; utiliser une seule règle qui autorise le reste en excluant les métadonnées et, si besoin, les plages privées. Pensez à autoriser le DNS. Test avant/après : le curl vers `169.254.169.254` expire ou est refusé, `getent hosts` fonctionne.
- **seccomp/capabilities** : sans `seccompProfile`, le défaut dépend du runtime (souvent `Unconfined`) ; avec `RuntimeDefault`, `grep Seccomp /proc/self/status` indique `Seccomp: 2` (filtre) et non `0`. Avec `drop: [ALL]`, il ne reste au plus que les capabilities nécessaires (`CapEff` réduit, idéalement 0). `chown`/`setuid` échouent ou sont limités.
- **AppArmor** : un profil `Localhost` doit être chargé sur chaque nœud (`aa-status`). En kind, le profil doit être chargé sur le nœud auquel le Pod est schedulé, ou il faut contourner via `RuntimeDefault`. Un refus d'écriture se vérifie par `touch /tmp/x` et `dmesg | grep -i apparmor`. Si le nœud ne supporte pas AppArmor, le runtime peut ignorer ou refuser ; le décrire dans le rapport.
- **Outils** : un manifeste avec `privileged: true`, `hostPath`, `:latest`, sans limites et `runAsUser: 0` obtient un mauvais score ; après correction (image par digest, non-root, seccomp, capabilities drop, limites, volumes explicites), KubeLinter ne signale plus de règle critique et Kubesec augmente. Les scores ne remplacent pas la vérification humaine.

## E.4 Corrigé du TP 4 : Isolation des charges

- **Isolation réseau** : `default-deny` dans `tenant-a` et `tenant-b`, DNS autorisé ; le client `tenant-a` joint le Service de `tenant-a` (Ingress autorisé depuis son namespace/label) mais pas celui de `tenant-b` (son trafic egress doit être limité au nécessaire ; sinon l'Ingress de `tenant-b` n'accepte pas `tenant-a`). Penser à autoriser les requêtes du client vers le DNS et à restreindre l'egress sinon le client pourrait tenter d'autres destinations.
- **Secrets** : un Role avec `resourceNames: [db]` et `verbs: [get]` ne donne pas `list`; le SA autorisé lit le Secret, un autre SA ou l'utilisateur `default` échoue. `immutable: true` fait échouer `kubectl patch secret`/`apply` sur les données ; la rotation exige un nouveau Secret/une nouvelle version et la mise à jour des Pods (ou un opérateur qui gère le cycle).
- **PSS restricted** : les refus citent les champs manquants (`allowPrivilegeEscalation != false`, `seccompProfile` non `RuntimeDefault`/`Localhost`, `capabilities.drop` sans ALL, `runAsNonRoot` non vrai, volume non autorisé). Le profil `baseline` interdit surtout les privilèges et hostPath ; `restricted` ajoute les exigences de contexte. Ne baissez pas le niveau du namespace pour accommoder un composant système : mettez-le dans un namespace dédié avec une revue.
- **Sandbox** : `runtimeClassName: gvisor` exige une RuntimeClass et un handler installé sur le nœud (`runsc`). Vérifier `kubectl get runtimeclasses`, `describe pod`, les événements ; un Pod privilégié ou avec des devices peut ne pas être supporté. Kata utilise une micro-VM avec un coût de démarrage/mémoire plus élevé.
- **Chiffrement** : Cilium WireGuard se vérifie avec `wg show` sur les nœuds et une capture (le trafic entre nœuds doit être chiffré) ; `cilium status` indique le mode. Istio `PeerAuthentication` `STRICT` exige des certificats pour tous les appels ; un client hors maillage échoue, les sondes/Jobs doivent être migrés ou exempter des ports (`excludeInboundPorts`) ; vérifier les logs du proxy et la présence du sidecar.
- **Socket runtime** : monter `/var/run/containerd/containerd.sock` dans un Pod permet de créer des conteneurs sur l'hôte, de monter des chemins de l'hôte et d'obtenir les privilèges effectifs du runtime : c'est une évasion. PSS `baseline`/`restricted` n'autorise pas `hostPath` de ce type ; l'admission doit le refuser.

## E.5 Corrigé du TP 5 : Chaîne logistique

- **Mauvais manifeste** : KubeLinter/Kubesec signalent `latest`, `privileged`, `hostPath`, absence de limites, `runAsUser: 0`. Trivy config signale les mauvaises configurations IaC. Correction : image par digest, non-root, `readOnlyRootFilesystem`, `allowPrivilegeEscalation: false`, capabilities drop ALL, `seccompProfile: RuntimeDefault`, limites et requests.
- **SBOM/scan** : `syft <image> -o cyclonedx-json > sbom.cdx.json` ; `trivy sbom sbom.cdx.json` ou `grype sbom:sbom.cdx.json`. Une vulnérabilité HIGH/CRITICAL dépend de la date et de l'image : citer un composant et sa version, et vérifier si un correctif est disponible ; sinon, documenter l'atténuation. Trivy/Grype peuvent signaler des CVE sans correctif (`--ignore-unfixed` les masque mais ne les résout pas).
- **Signature** : `cosign sign <image>@sha256:<digest>` puis `cosign verify --certificate-identity=<workflow> --certificate-oidc-issuer=https://token.actions.githubusercontent.com <image>@sha256:<digest>`. Modifier le digest ou présenter une image non signée fait échouer la vérification. En mode clé hors ligne, signer avec `--tlog-upload=false` puis vérifier avec `cosign verify --key cosign.pub --insecure-ignore-tlog=true` (cosign v2) ; en cosign v3, vérifiez les flags de format de bundle. Ne jamais committer la clé privée.
- **Kyverno/Gatekeeper** : appliquer en `Audit` d'abord, lire les `PolicyReport` (Kyverno) ou les événements de refus, puis passer en `Enforce` sur un namespace de lab. En Kyverno ≥ 1.13, utiliser `validate.failureAction` et `verifyImages[].failureAction` (les champs `spec.validationFailureAction*` sont dépréciés) ; pour une signature hors Rekor, déclarer `rekor.ignoreTlog: true`. Kyverno ≥ 1.19 déprécie `ClusterPolicy` au profit des politiques CEL : vérifier la version et adapter le schéma. Une image `:latest` échoue sur le motif `*@sha256:*` ou sur la liste de registres autorisés. Pour une vérification de signature, l'image doit être signée et le webhook de vérification joignable ; les namespaces système doivent être exemptés explicitement avec une revue.
- **Limites** : une image signée peut contenir du code malveillant si le build est compromis (d'où provenance/revue/SCA) ; une clé volée permet de signer des images malveillantes (d'où KMS/HSM, keyless et rotation) ; si le webhook de vérification est indisponible, `failurePolicy: Fail` bloque les créations (HA, timeouts, exemptions limitées). La défense en profondeur combine signature, provenance, SBOM, admission, politiques réseau et runtime.

## E.6 Corrigé du TP 6 : Détecter et répondre

- **Audit** : politique montée dans `/etc/kubernetes/audit` avec un volume hostPath correspondant et `--audit-policy-file`, `--audit-log-path` sur un volume accessible ; vérifier que l'apiserver redémarre (`crictl ps`, logs). Les événements contiennent `user.username`, `verb`, `objectRef.resource`, `objectRef.namespace`, `responseStatus.code`. `Metadata` ne contient pas le corps de la requête (donc pas la commande `exec`), `Request` contient le corps, `RequestResponse` aussi la réponse.
- **Simulation** : le `exec` apparaît avec l'utilisateur (souvent `kubernetes-admin` ou `system:serviceaccount:...`), le verbe `create` sur la sous-ressource `pods/exec` ; la commande n'apparaît pas en `Metadata`. Un `cat /etc/shadow` échoue si le conteneur est non-root ; l'important est de retrouver l'action et d'identifier l'identité utilisée.
- **Falco** : un shell lancé dans un conteneur déclenche une règle de type `Terminal shell in container` (ou la règle personnalisée) avec pod, namespace, image et commande. Une règle d'écriture dans `/etc` se déclenche sur `open_write and fd.name startswith /etc` ; ajouter une exception pour un workload légitime (par exemple un initContainer qui écrit un fichier de config) avec un macroscope/condition sur le namespace et le label. Falco alerte ; il ne bloque pas sans intégration de réponse.
- **Investigation** : collecter le YAML, `describe`, événements, journaux, processus (`ps auxf`), sockets (`ss -lntup`), fichiers récents, et copier l'audit (avec `NODE_CP`/`NODE` détectés dynamiquement si le nom du cluster change). L'`exec` de collecte ajoute des processus : le documenter et privilégier les copies/snapshots. Quarantaine : politique deny vers/depuis le Pod, vérifiée par un test réseau effectif ; elle exige un CNI qui applique les NetworkPolicy (Calico/Cilium, pas kindnet seul). Faire un `cordon` du nœud si nécessaire, puis snapshot, suppression et rotation des credentials.
- **Immuabilité** : avec `readOnlyRootFilesystem: true`, toute écriture hors volumes montés échoue (`touch /x` → `Read-only file system`) ; `/tmp` doit être un `emptyDir` si besoin. Les attributs `chattr +i` sur l'hôte empêchent la modification/suppression même par root (selon capabilities/FS) ; vérifier avec `lsattr`.
- **Réponse** : chronologie UTC ; détection (alerte, audit), confinement (NetworkPolicy, cordon), éradication (reconstruire les nœuds/Pods, corriger l'image/le RBAC/le secret, révoquer les tokens), récupération (redéploiement, surveillance). Persistance à vérifier : DaemonSets, CronJobs, webhooks, ClusterRoles/RoleBindings, Secrets, CRD, unités systemd ou clés SSH sur l'hôte, modifications de l'audit/Falco.

## E.7 Corrigé de l'examen blanc

### Partie 1 : Questions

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


### Partie 2 : Exercices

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

### Partie 3 : Cas d'incident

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
<!-- DETAIL:FIN -->
