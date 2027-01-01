# Sécurité des Pods Kubernetes

## Comprendre

Un Pod Kubernetes n'est pas une machine virtuelle : c'est un groupe de processus partageant un espace de noms et des ressources, avec des frontières définies par des mécanismes Linux (namespaces, cgroups, capabilities, seccomp, LSM). La sécurité d'un cluster repose donc sur plusieurs couches : qui peut créer quoi (RBAC), ce qu'un Pod peut faire (Pod Security), ce qu'il peut voir (réseau) et ce qu'il peut consommer (ressources).

Le principe directeur est le **moindre privilège** : un Pod devrait tourner sans root, sans capabilities inutiles, avec un système de fichiers en lecture seule, des limites de ressources et aucune montée de privilèges.

## Maîtriser

- **Pod Security Standards** : `privileged`, `baseline`, `restricted` ; appliquer via labels de namespace ou admission.
- `securityContext` : `runAsNonRoot`, `allowPrivilegeEscalation: false`, `capabilities.drop: ["ALL"]`, `readOnlyRootFilesystem`, `seccompProfile: RuntimeDefault`.
- Contrôler les volumes : éviter `hostPath`, `hostPID`, `hostNetwork`, `hostIPC` sauf justification ; restreindre les montages ServiceAccount et secrets.
- Limiter les ressources (`requests`/`limits`) pour éviter le bruit et l'épuisement ; attention au QoS et à l'OOM.
- Réseau : NetworkPolicies par défaut en refus, flux autorisés explicitement ; chiffrement et identité de charge quand nécessaire.
- Images : non-root, minimale, signée/vérifiée, sans secrets intégrés.

## Approfondir

Les politiques d'admission (Kyverno, Gatekeeper, admission webhooks) traduisent ces règles en contrôles exécutables, mais elles doivent être testées, versionnées et capables d'auditer avant de bloquer. Les Pods `privileged` contournent presque toutes les barrières ; les volumes `hostPath` exposent l'hôte. Un Pod non-root peut rester dangereux s'il écrit dans des volumes partagés ou communique largement. La détection runtime (Falco, Tetragon) complète la prévention en observant les comportements anormaux, les exécutions de binaire et les accès sensibles. Enfin, la sécurité de l'approvisionnement (images, SBOM, signatures) et la gestion des secrets sont aussi importantes que le `securityContext`.
