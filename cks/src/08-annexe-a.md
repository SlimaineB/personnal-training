# Annexe A : Glossaire

<!-- ESSENTIEL:DEBUT -->
## En bref

Ce chapitre (Annexe A : Glossaire) complète le cours : il précise le cadre, les règles ou les ressources utiles.

## Parcours du chapitre

- Lisez le détail ci-dessous pour les exemples, les tableaux et les références.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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
<!-- DETAIL:FIN -->
