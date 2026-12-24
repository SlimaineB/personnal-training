# Module 8 — Sécurité, isolation et durcissement

> **Objectifs**
>
> - Construire un modèle de menace pour un chemin de trading à faible latence.
> - Isoler les composants sans ajouter de sauts inutiles : namespaces, capabilities, seccomp, IOMMU, réseaux dédiés.
> - Protéger les sessions, les secrets, les journaux et la chaîne de build.
> - Réaliser l'atelier : auditer une configuration et produire un plan de remédiation.

**Durée** : 4 h · **Prérequis** : modules 1 à 7, bases sécurité Linux · **Atelier associé** : durcissement.

## 8.0 Comprendre les concepts

La sécurité d'un système de trading ne se résume pas à un firewall. Le modèle de menace inclut l'accès physique à la baie, le vol de credentials, l'altération du code, l'injection d'ordres, la fuite de market data, le déni de service, l'erreur de configuration et l'insider. Chaque actif a une valeur et chaque chemin a un coût. L'objectif est de réduire le risque **sans créer un chemin critique plus lent ou plus fragile**.

L'**isolation** repose sur plusieurs couches : machines ou VMs dédiées, namespaces réseau, utilisateurs non privilégiés, capabilities minimales, seccomp/AppArmor/SELinux, IOMMU pour le VFIO, réseaux et VLAN dédiés, ACL, mTLS. Le kernel bypass ne doit pas contourner ces contrôles : une application DPDK qui accède à la NIC en root et ignore le firewall est un risque majeur. Documentez les exceptions et compensez par une isolation réseau et un contrôle d'accès strict.

Les **sessions** FIX/TCP doivent être authentifiées, chiffrées si le réseau n'est pas physiquement dédié, et protégées contre le rejeu. Utilisez des identifiants par session, des secrets stockés dans un coffre (Vault, KMS, secret manager), une rotation, et des journaux d'audit. Ne mettez jamais de credentials dans un dépôt, une image ou une variable d'environnement lisible par tous. Les logs peuvent contenir des ordres et des données sensibles : chiffrez, contrôlez l'accès, fixez la rétention.

La **chaîne d'approvisionnement** est une cible : dépendances, images de conteneurs, firmwares, pilotes, binaires DPDK. Épinglez les versions, vérifiez les signatures, scannez les vulnérabilités, construisez de façon reproductible et testez les mises à jour hors production. Un bypass performant avec un pilote non patché est une dette de sécurité.

Le **déni de service** peut venir d'une rafale de market data, d'un flux malformé, d'une boucle de retransmission ou d'un composant saturé. Prévoyez des limites de débit, des tailles maximales de message, des timeouts, des files bornées et un **kill switch** applicatif. Le kill switch doit être testé et ne doit pas dépendre du composant défaillant.

## 8.1 Principes de durcissement

| Contrôle | Objectif | Piège latence |
|---|---|---|
| Utilisateur non root | Réduire l'impact d'une compromission | Capacités à accorder finement |
| `CAP_NET_RAW`/`CAP_BPF` | Limiter les privilèges | Ne pas donner `CAP_SYS_ADMIN` par confort |
| seccomp/AppArmor | Réduire la surface système | Profil trop large ou non testé |
| IOMMU/VFIO | Isoler la DMA | Coût et complexité de configuration |
| mTLS | Authentifier et chiffrer | Handshake et CPU ; sessions persistantes |
| Réseau dédié/VLAN | Segmentation | Ne remplace pas l'authentification |
| Coffre de secrets | Protéger les credentials | Dépendance disponible hors chemin critique |
| Journal d'audit | Traçabilité | Écriture synchrone sur le chemin chaud |
| Limites de ressources | Éviter l'épuisement | Files trop petites = pertes |

Le **moindre privilège** s'applique aussi aux outils d'observation : une capture réseau peut lire des données sensibles ; un accès `perf` peut exposer la mémoire. Accordez ces droits à des comptes dédiés, avec justification et expiration.

## 8.2 Atelier — Auditer une configuration

**Objectif** : détecter les écarts majeurs et proposer une remédiation priorisée.

```python
from __future__ import annotations


config = {
    "runs_as_root": True,
    "iommu_enabled": False,
    "seccomp_enabled": False,
    "network_dedicated": True,
    "mtls_enabled": False,
    "secrets_in_env": True,
    "audit_log_enabled": True,
    "audit_log_sync": True,
    "dependency_pinned": False,
    "kill_switch_tested": False,
}
findings: list[tuple[str, str]] = []
if config["runs_as_root"]:
    findings.append(("haute", "application en root"))
if not config["iommu_enabled"]:
    findings.append(("haute", "IOMMU desactive avec acces direct au peripherique"))
if not config["seccomp_enabled"]:
    findings.append(("moyenne", "seccomp absent"))
if not config["mtls_enabled"] and not config["network_dedicated"]:
    findings.append(("haute", "session non chiffree sur reseau non dedie"))
if config["secrets_in_env"]:
    findings.append(("haute", "secrets dans l'environnement"))
if config["audit_log_sync"]:
    findings.append(("moyenne", "journal d'audit synchrone sur le chemin critique"))
if not config["dependency_pinned"]:
    findings.append(("moyenne", "dependances non epinglees"))
if not config["kill_switch_tested"]:
    findings.append(("haute", "kill switch non teste"))
for severity, message in sorted(findings):
    print(f"[{severity}] {message}")
print(f"total={len(findings)}")
```

**Travail demandé** :

1. Pourquoi `runs_as_root` est-il un constat de sévérité haute même sur un réseau dédié ? Quelles capacités sont réellement nécessaires ?
2. Proposez une remédiation pour les secrets et pour le journal d'audit synchrone, sans ajouter de latence au chemin critique.
3. IOMMU est désactivé pour gagner quelques microsecondes. Quels risques et quelles alternatives ?
4. Comment tester un kill switch sans envoyer d'ordres réels ? Quelles métriques et quels garde-fous ?
5. Classez les constats par risque et effort. Quel plan en trois vagues proposez-vous ?

**Résultat attendu** : sept constats triés par sévérité, dont root, IOMMU, secrets et kill switch en haute. Le script est un point de départ : adaptez les contrôles à votre modèle de menace et à vos obligations réglementaires.

### Dépannage

- **Application qui ne démarre plus après durcissement** : vérifiez les capabilities, les chemins autorisés par seccomp/AppArmor et les accès réseau.
- **Latence dégradée par le chiffrement** : mesurez le handshake, réutilisez les sessions, vérifiez l'accélération matérielle.
- **Audit incomplet** : les logs asynchrones peuvent perdre des événements en cas de crash ; compensez par un journal local borné et une collecte fiable.

## 8.3 Quiz

1. Pourquoi un bypass kernel peut-il affaiblir la sécurité ?
2. Quels contrôles remplacent un firewall stateful sur le chemin critique ?
3. Comment protéger les secrets sans les mettre dans l'environnement ?
4. Pourquoi le kill switch doit-il être testé et indépendant ?
5. Quels risques crée une dépendance non épinglée ?

> **À retenir**
> La sécurité à faible latence est une **isolation par couches** avec un chemin de contrôle testé. Moindre privilège, sessions authentifiées, secrets protégés, journalisation asynchrone et kill switch sont des exigences, pas des options.
