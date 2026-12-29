# Version condensée — CKS — Kubernetes Security Specialist

Lecture 5 minutes. Chaque idée renvoie à la section complète correspondante. Un parcours rapide pour réviser avant l'examen, un audit ou une revue de sécurité.

## L'essentiel en 7 idées

### 1. Surface d'attaque et durcissement de l'hôte
Un cluster expose le **plan de contrôle** (API server, **etcd** pour le stockage clé-valeur, scheduler), les nœuds avec kubelet et le runtime, puis les charges. Le **CIS Benchmark** (Center for Internet Security) liste des réglages sûrs, vérifiés par **kube-bench**. Imaginez un immeuble avec réception, gardiens et appartements : chaque porte mal fermée ouvre un étage, et un kubelet exposé ou un Pod privilégié peut suffire à prendre le cluster.

[Approfondir : Surface d'attaque et hôte →](cours-complet.html#11-cartographier-la-surface-dattaque)

### 2. RBAC, ServiceAccounts et accès à l'API
Le **RBAC** (Role-Based Access Control) accorde des verbes sur des ressources via des Role ou ClusterRole et des RoleBinding ou ClusterRoleBinding. Un **ServiceAccount** est l'identité d'un Pod auprès de l'API ; son jeton est monté par défaut, sauf `automountServiceAccountToken: false` ou jeton projeté à durée courte. L'authentification dit qui vous êtes, l'autorisation ce que vous pouvez faire : testez avec `kubectl auth can-i --as`.

[Approfondir : RBAC, ServiceAccounts et API →](cours-complet.html#22-rbac-principes-et-pieges)

### 3. Admission et Pod Security Standards
Un **admission controller** intercepte chaque création ou modification avant son écriture dans etcd. **Pod Security Admission** (PSA) applique les **Pod Security Standards** (PSS) `baseline` et `restricted` par labels de namespace, en modes `enforce`, `audit` ou `warn` ; Kyverno ou OPA Gatekeeper ajoutent des règles. C'est le gardien qui vérifie le bail avant de remettre les clés : un namespace sans label reste implicitement en `privileged`, et un webhook en `failurePolicy: Ignore` peut laisser passer pendant une panne.

[Approfondir : Admission et Pod Security Standards →](cours-complet.html#41-pod-security-standards-en-profondeur)

### 4. Secrets et chiffrement au repos
Un **Secret** Kubernetes est stocké dans etcd : le base64 est un encodage réversible, pas un chiffrement. **EncryptionConfiguration** et un **KMS** (Key Management Service) le chiffrent au repos ; restreignez aussi le RBAC, limitez les montages et faites tourner les valeurs. Le base64 est une enveloppe transparente, le KMS un coffre-fort : un snapshot etcd ou un Pod compromis peut sinon livrer les identifiants de trading.

[Approfondir : Secrets et chiffrement →](cours-complet.html#42-secrets-protection-de-bout-en-bout)

### 5. Isolation et noyau : seccomp, AppArmor, capabilities
Un namespace cloisonne les objets, pas les noyaux : les NetworkPolicy limitent les flux, et des runtimes sandbox comme gVisor ou Kata Containers s'associent à une RuntimeClass. **seccomp** (secure computing mode) filtre les appels système, **AppArmor** (module de sécurité Linux) restreint fichiers et ressources par profil, et les **capabilities** découpent les privilèges root. Exigez `runAsNonRoot`, `allowPrivilegeEscalation: false`, `capabilities.drop: [ALL]` et `seccompProfile: RuntimeDefault` dans le securityContext.

[Approfondir : Capabilities et securityContext →](cours-complet.html#34-capabilities-et-securitycontext)

### 6. Chaîne logistique : images, SBOM et signature
Utilisez des images minimales, non-root, épinglées par **digest** (`sha256:...`) plutôt que par tag mutable, et scannez les **CVE** (Common Vulnerabilities and Exposures) avec Trivy. Produisez un **SBOM** (Software Bill of Materials, inventaire des composants) et une provenance **SLSA** (Supply-chain Levels for Software Artifacts) ; **cosign** (Sigstore) signe images et attestations, idéalement en mode keyless lié à une identité **OIDC** (OpenID Connect). À la vérification, imposez identité, émetteur et digest, pas seulement la présence d'une signature.

[Approfondir : Signer et vérifier les artefacts →](cours-complet.html#54-signer-et-verifier-les-artefacts)

### 7. Détection runtime, audit et investigation
**Falco** observe les appels système, souvent via **eBPF** (programmes filtrés dans le noyau), et alerte sur un shell, une écriture sensible ou une connexion sortante. Le journal d'audit de l'API enregistre qui fait quoi et avec quel résultat, comme un registre des visites face à la caméra des couloirs. Après une alerte, préservez logs et état du Pod, isolez sans supprimer ses preuves, révoquez ses identités, puis remédiez.

[Approfondir : Détection runtime et investigation →](cours-complet.html#62-detection-runtime-falco)

## Les 5 pièges à éviter

- Donner `cluster-admin` via un ClusterRoleBinding à un ServiceAccount : un seul Pod compromis ouvre tout le cluster.
- Activer `restricted` sans tester les charges, puis revenir à `privileged` en catastrophe.
- Croire que le base64 chiffre les Secrets ou accepter n'importe quel signataire cosign.
- Laisser un webhook critique en `failurePolicy: Ignore` ou oublier de charger profils seccomp et AppArmor.
- Supprimer un Pod compromis avant d'avoir préservé logs, audit, événements et état mémoire.

## Si vous ne retenez que cinq choses

- Le moindre privilège commence par RBAC, ServiceAccounts et jetons limités, testés.
- Un namespace sans label PSS est implicitement `privileged` : appliquez `restricted` après test.
- Un Secret n'est jamais chiffré par du base64 : KMS, RBAC étroit et rotation.
- Une image se prouve par digest, provenance et signature vérifiée par identité.
- Détecter ne suffit pas : préservez les preuves, isolez sans supprimer et corrigez la cause.
