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
