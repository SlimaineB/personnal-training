# Module 9 — Sécurité des systèmes de trading

> **Objectifs**
>
> - Construire un modèle de menace pour une plateforme de trading.
> - Protéger les sessions, les identités, les secrets et les ordres contre l'injection et l'usurpation.
> - Sécuriser la chaîne de build, les accès et le kill switch sans dégrader la capacité de réponse.
> - Réaliser l'atelier : auditer une configuration et prioriser les remédiations.

**Durée** : 4 h · **Prérequis** : modules 1 à 8, bases sécurité · **Atelier associé** : audit sécurité.

## 9.0 Comprendre les concepts

Une plateforme de trading est une cible de choix : un ordre non autorisé peut coûter cher, une fuite de stratégie peut détruire un avantage, une indisponibilité peut bloquer une position. Le modèle de menace inclut l'attaquant externe, l'insider, le fournisseur compromis, la dépendance logicielle, l'erreur de configuration, le vol de credentials et le déni de service. Chaque actif (ordres, positions, market data, secrets, code) a une valeur et chaque accès doit être justifié.

Les **sessions** doivent être authentifiées, autorisées et, si le réseau n'est pas physiquement dédié, chiffrées. Utilisez des identités par session, des secrets dans un coffre, une rotation, et une séparation des rôles. Ne partagez pas un compte entre stratégies ou environnements. Un message d'ordre doit être validé et signé si le protocole le permet ; l'**injection** d'un ordre ou d'un champ malformé doit être rejetée avant d'atteindre la venue.

Le **moindre privilège** s'applique aux humains et aux services : un service de market data n'a pas besoin d'envoyer des ordres ; un opérateur de supervision n'a pas besoin de modifier les limites de risque. Les accès d'urgence doivent être tracés et révoqués après usage. Les **secrets** ne doivent pas apparaître dans les logs, les images, les variables d'environnement lisibles ou le code.

La **chaîne de build** est une cible : dépendances, images, binaires, schémas, scripts de déploiement. Épinglez les versions, vérifiez les signatures, scannez les vulnérabilités, construisez de façon reproductible et testez les mises à jour. Un composant non patché sur le chemin des ordres est un risque majeur.

Le **kill switch** et les contrôles de risque sont des actifs de sécurité : ils doivent être indépendants du chemin de décision, testés, protégés contre l'usage non autorisé et capables de fonctionner en mode dégradé. Un attaquant qui peut désactiver le risk avant d'envoyer des ordres contourne toute la sécurité.

## 9.1 Détection, réponse et preuves

La **détection** doit couvrir les connexions anormales, les changements de configuration, les pics d'ordres, les rejets, les erreurs d'authentification, les accès aux secrets et les exports de données. Les logs doivent être protégés en intégrité et conservés selon les obligations.

## 9.2 Atelier — Auditer une configuration

**Objectif** : identifier les écarts et proposer un plan de remédiation priorisé.

```python
from __future__ import annotations


config = {
    "mfa_for_operators": False,
    "session_encrypted": True,
    "secrets_in_vault": False,
    "least_privilege": True,
    "kill_switch_tested": True,
    "audit_log_protected": True,
    "code_signed": False,
    "vendor_review_done": True,
    "market_data_can_send_orders": True,
}
findings: list[tuple[str, str]] = []
if not config["mfa_for_operators"]:
    findings.append(("haute", "MFA absente pour les operateurs"))
if not config["session_encrypted"]:
    findings.append(("haute", "session non chiffree"))
if not config["secrets_in_vault"]:
    findings.append(("haute", "secrets hors coffre"))
if not config["least_privilege"]:
    findings.append(("haute", "moindre privilege non applique"))
if not config["kill_switch_tested"]:
    findings.append(("haute", "kill switch non teste"))
if not config["audit_log_protected"]:
    findings.append(("moyenne", "journal d'audit non protege"))
if not config["code_signed"]:
    findings.append(("moyenne", "artefacts non signes"))
if not config["vendor_review_done"]:
    findings.append(("moyenne", "revue fournisseur absente"))
if config["market_data_can_send_orders"]:
    findings.append(("haute", "service market data autorise a envoyer des ordres"))
for severity, message in sorted(findings):
    print(f"[{severity}] {message}")
print(f"total={len(findings)}")
```

**Travail demandé** :

1. Pourquoi un service de market data ne doit-il jamais pouvoir envoyer d'ordres ? Quelles frontières réseau et identités appliquez-vous ?
2. Proposez une rotation de secrets sans interrompre les sessions. Quels mécanismes de double secret ou de grâce ?
3. Un opérateur a besoin d'un accès d'urgence pour annuler des ordres. Comment le concevoir, le tracer et le révoquer ?
4. Quelles alertes de sécurité sont pertinentes pour une passerelle d'ordres ? Classez-les par gravité.
5. Comment vérifier qu'un binaire déployé est bien celui qui a été construit et revu ?

**Résultat attendu** : quatre constats, dont MFA, secrets et séparation market data/ordres en haute, et signature en moyenne. Le tri `sorted` affiche les sévérités par ordre alphabétique ; en production, triez par risque métier et effort.

### Dépannage

- **Service qui ne démarre plus après restriction** : identités, capabilities, chemins autorisés ou secrets.
- **Rotation qui casse les sessions** : absence de double secret, cache trop long ou redémarrage non coordonné.
- **Audit incomplet** : logs non protégés, horodatage incohérent ou rétention trop courte.

## 9.3 Quiz

1. Quels actifs protéger en priorité dans une plateforme de trading ?
2. Pourquoi la séparation market data / ordres est-elle critique ?
3. Comment protéger les secrets et les sessions ?
4. Pourquoi le kill switch doit-il être indépendant du chemin de décision ?
5. Quelles preuves de sécurité conserver pour un audit ?

> **À retenir**
> La sécurité d'une plateforme de trading est une **séparation des privilèges et des chemins** : identités fortes, secrets protégés, sessions chiffrées, build signé, kill switch testé et détection des abus. Un ordre autorisé à tort est déjà un incident.
