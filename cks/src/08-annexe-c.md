# Annexe C : Bibliographie et sources primaires

<!-- ESSENTIEL:DEBUT -->
## En bref

- CNCF : Certified Kubernetes Security Specialist (CKS) : https://www.cncf.io/training/certification/cks/
- Linux Foundation : CKS : https://training.linuxfoundation.org/certification/certified-kubernetes-security-specialist/
- Curriculum officiel CNCF : https://github.com/cncf/curriculum
- FAQ et règles d'examen : vérifiez la page de l'examen et votre e-mail de convocation avant le jour J. - Vue d'ensemble Sécurité : https://kubernetes.io/docs/concepts/security/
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

## Parcours du chapitre

- Certification et curriculum
- Kubernetes : sécurité
- Durcissement système
- Chaîne d'approvisionnement logicielle
- Détection et runtime
- Outils de lab
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
## Certification et curriculum

- CNCF : Certified Kubernetes Security Specialist (CKS) : https://www.cncf.io/training/certification/cks/
- Linux Foundation : CKS : https://training.linuxfoundation.org/certification/certified-kubernetes-security-specialist/
- Curriculum officiel CNCF : https://github.com/cncf/curriculum
- FAQ et règles d'examen : vérifiez la page de l'examen et votre e-mail de convocation avant le jour J.

> Les poids des domaines ont varié entre les pages CNCF/LF et le curriculum v1.37 (15/15/10 ou 10/15/15 pour les trois premiers domaines). Consultez la version en vigueur au moment de votre inscription.

## Kubernetes : sécurité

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
- MITRE ATT&CK, conteneurs : https://attack.mitre.org/matrices/enterprise/containers/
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
<!-- DETAIL:FIN -->
