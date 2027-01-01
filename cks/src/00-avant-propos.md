# Avant-propos : CKS, mode d'emploi

<!-- ESSENTIEL:DEBUT -->
## En bref

Ce cours prépare à la certification **CKS : Certified Kubernetes Security Specialist**, délivrée par la CNCF et la Linux Foundation. C'est un examen **pratique de 2 heures**, proctorisé, sur un cluster réel : il faut durcir, corriger, isoler, auditer et détecter, pas réciter. Le CKS s'adresse aux administrateurs Kubernetes, SRE, platform engineers et security engineers qui savent déjà exploiter un cluster. **Le CKA est obligatoire** : il faut avoir passé et réussi le CKA avant de tenter le CKS (le CKA n'a pas besoin d'être encore valide). Le CKS est valable **2 ans**, coûte **445 USD** avec un retake inclus, et donne accès à deux tentatives de simulateur Killer.sh de 36 heures. La certification s'appuie sur Kubernetes **v1.37** selon la page Linux Foundation consultée en décembre 2026 ; les mises à jour sont trimestrielles.

## Parcours du chapitre

- Les domaines de l'examen
- Ce que l'examen attend vraiment
- Parcours et TP
- Sources de référence
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Ce cours prépare à la certification **CKS : Certified Kubernetes Security Specialist**, délivrée par la CNCF et la Linux Foundation. C'est un examen **pratique de 2 heures**, proctorisé, sur un cluster réel : il faut durcir, corriger, isoler, auditer et détecter, pas réciter.

Le CKS s'adresse aux administrateurs Kubernetes, SRE, platform engineers et security engineers qui savent déjà exploiter un cluster. **Le CKA est obligatoire** : il faut avoir passé et réussi le CKA avant de tenter le CKS (le CKA n'a pas besoin d'être encore valide). Le CKS est valable **2 ans**, coûte **445 USD** avec un retake inclus, et donne accès à deux tentatives de simulateur Killer.sh de 36 heures. La certification s'appuie sur Kubernetes **v1.37** selon la page Linux Foundation consultée en décembre 2026 ; les mises à jour sont trimestrielles.

> **Avertissement**
> Ce cours utilise des commandes destructives : politiques réseau, RBAC, admissions, `kubeadm`, `cert-manager`, `falco`, `trivy`, `cosign`, `kube-bench`, `kube-linter`, `kubesec`, `AppArmor`, `seccomp`, chiffrement etcd. Travaillez sur un cluster de lab jetable. Sauvegardez `etcd`, les manifestes statiques et les kubeconfigs avant toute modification du plan de contrôle. Ne testez jamais les profils de sécurité sur un cluster partagé.

## Les domaines de l'examen

Les poids publiés varient légèrement entre la page CNCF (10 / 15 / 15), la page Linux Foundation et le curriculum v1.37 (15 / 15 / 10 pour Cluster Setup, Cluster Hardening, System Hardening). **Le curriculum officiel et la page LF indiquent 15 / 15 / 10** ; vérifiez la version du curriculum au moment de l'inscription. Les quatre autres domaines sont à 20 %.

| Domaine | Poids retenu | Contenu principal |
|---|---|---|
| **1 : Cluster Setup** | **15 %** | NetworkPolicy, CIS benchmark, Ingress TLS, métadonnées des nœuds, vérification des binaires, Pod Security Standards, secrets, isolation, chiffrement Pod-à-Pod |
| **2 : Cluster Hardening** | **15 %** | RBAC, ServiceAccounts, accès à l'API, mises à niveau et vulnérabilités |
| **3 : System Hardening** | **10 %** | Empreinte de l'hôte, moindre privilège, exposition réseau, AppArmor, seccomp |
| **4 : Minimize Microservice Vulnerabilities** | **20 %** | Pod Security Standards, secrets, isolation multi-tenant et sandbox, chiffrement Pod-à-Pod |
| **5 : Supply Chain Security** | **20 %** | Images minimales, SBOM, CI/CD, dépôts de confiance, Signature/cosign, analyse statique |
| **6 : Monitoring, Logging and Runtime Security** | **20 %** | Analyse comportementale, détection de menaces, investigation, immutabilité, audit Kubernetes |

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
| **1 : Cluster Setup** | NetworkPolicy, CIS, TLS Ingress, métadonnées, binaires, Pod Security, secrets, isolation, chiffrement Pod-à-Pod | TP 1 : socle sécurisé |
| **2 : Cluster Hardening** | RBAC, ServiceAccounts, accès API, mises à niveau, vulnérabilités | TP 2 : durcir les identités et l'API |
| **3 : System Hardening** | Hôte minimal, IAM, exposition réseau, AppArmor, seccomp | TP 3 : durcir les nœuds et les Pods |
| **4 : Microservice Vulnerabilities** | PSS avancé, secrets, isolation, sandbox, chiffrement | TP 4 : charges compromises et isolation |
| **5 : Supply Chain Security** | Images, SBOM, signature, registres, analyse statique, admission | TP 5 : chaîne logistique de bout en bout |
| **6 : Monitoring, Logging, Runtime** | Falco, audit, investigation, immutabilité, réponse | TP 6 : détecter et répondre |

Les corrigés sont en **annexe E**. L'examen blanc de 2 heures est en fin de parcours ; les annexes A à D fournissent glossaire, checklists, modèles YAML, sources et aide-mémoire.

## Sources de référence

- CNCF : CKS : https://www.cncf.io/training/certification/cks/
- Linux Foundation : CKS : https://training.linuxfoundation.org/certification/certified-kubernetes-security-specialist/
- Curriculum CKS : https://github.com/cncf/curriculum
- Documentation Kubernetes : Security : https://kubernetes.io/docs/concepts/security/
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
<!-- DETAIL:FIN -->
