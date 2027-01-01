# Annexe C : Bibliographie et sources primaires

<!-- ESSENTIEL:DEBUT -->
## En bref

Sources consultées pour rédiger le cours (dernière vérification : décembre 2026). Les documentations évoluent : vérifiez toujours la version de votre outil avant de copier une configuration, en particulier pour OpenTofu, Gatekeeper et Kyverno. Les références réglementaires sont citées pour le cadrage ; elles ne constituent pas un avis juridique. - Commencer par les tutoriels officiels OPA/Rego et Gatekeeper ou Kyverno, puis refaire les TP du cours sans copier-coller.
- Lire une politique réelle de bout en bout : exigence → règle → tests positifs/négatifs → mode d'application → exception → métrique.
- Comparer les documentations OpenTofu et Terraform sur l'état, le verrouillage et le chiffrement : les différences sont instructives et évitent les copier-coller dangereux.
- Vérifier les versions de Gatekeeper/Kyverno dans les notes de version avant de passer en production, en particulier pour Rego v1, les champs CEL et les types de politiques supprimés.

## Parcours du chapitre

- C.1 IaC : OpenTofu et Terraform
- C.2 Politiques : OPA, Rego et Conftest
- C.3 Admission Kubernetes : Gatekeeper et Kyverno
- C.4 Chaîne d'approvisionnement, identités et secrets
- C.5 Référentiels et réglementations
- C.6 Lecture recommandée
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Sources consultées pour rédiger le cours (dernière vérification : décembre 2026). Les documentations évoluent : vérifiez toujours la version de votre outil avant de copier une configuration, en particulier pour OpenTofu, Gatekeeper et Kyverno. Les références réglementaires sont citées pour le cadrage ; elles ne constituent pas un avis juridique.

## C.1 IaC : OpenTofu et Terraform

| Source | Ce qu'elle couvre | Pourquoi la consulter |
|---|---|---|
| OpenTofu : Documentation | Langage HCL, CLI, modules, état, tests, backend | Référence de l'outil et des options spécifiques à OpenTofu |
| OpenTofu : State and plan encryption (`https://opentofu.org/docs/language/state/encryption/`) | Chiffrement client de l'état et du plan, fournisseurs de clés, migration | Comprendre `key_provider`, `method`, `fallback` et la récupération de clé |
| Terraform : Documentation (`https://developer.hashicorp.com/terraform/docs`) | Langage, CLI, modules, backend, état | Référence de Terraform et des différences avec OpenTofu |
| Terraform : Sensitive data (`https://developer.hashicorp.com/terraform/language/state/sensitive-data`) | Valeurs sensibles, état, sorties | Montrer que `sensitive` masque l'affichage mais ne chiffre pas l'état |
| Terraform : Remote state (`https://developer.hashicorp.com/terraform/language/state/remote`) | Backends, verrouillage, partage d'état | Concevoir une séparation d'états et un verrouillage fiable |
| HCL native syntax specification (`https://github.com/hashicorp/hcl/blob/main/hclsyntax/spec.md`) | Syntaxe HCL | Comprendre les expressions, blocs et types |
| OpenTofu : Testing (`https://opentofu.org/docs/cli/commands/test/`) | Tests natifs de modules et d'exemples | Écrire des tests `tofu test` et des cas négatifs |

## C.2 Politiques : OPA, Rego et Conftest

| Source | Ce qu'elle couvre | Pourquoi la consulter |
|---|---|---|
| Open Policy Agent : Documentation (`https://openpolicyagent.org/docs/latest/`) | Concepts, intégrations, `data`/`input`, décisions | Point d'entrée officiel d'OPA |
| OPA : Policy language (`https://openpolicyagent.org/docs/latest/policy-language/`) | Rego v1, règles, itération, fonctions, `if`/`contains` | Syntaxe et sémantique de Rego (définitude, `not`, ensembles) |
| OPA : Policy testing (`https://openpolicyagent.org/docs/latest/policy-testing/`) | Tests `package main_test`, `with input as`, `with data` | Écrire et exécuter des tests de politiques |
| OPA : CLI (`https://openpolicyagent.org/docs/latest/cli/`) | `opa eval`, `opa test`, `opa check`, `opa fmt` | Commandes de développement et d'intégration CI |
| Conftest : Documentation (`https://www.conftest.dev/`) | Politiques sur fichiers structurés, `test`, `verify`, parsing | Intégrer Rego aux plans Terraform et manifestes Kubernetes |
| Conftest : Options de parsing (`https://www.conftest.dev/options/`) | Parsers YAML, JSON, TOML, HCL2, etc. | Éviter la confusion entre HCL brut et plan JSON |
| OPA : Rego v1 (`https://openpolicyagent.org/docs/latest/policy-language/#rego-v1`) | Changements de syntaxe et compatibilité | Migrer des politiques v0 et activer `import rego.v1` |

## C.3 Admission Kubernetes : Gatekeeper et Kyverno

| Source | Ce qu'elle couvre | Pourquoi la consulter |
|---|---|---|
| Gatekeeper : Documentation (`https://open-policy-agent.github.io/gatekeeper/website/docs/`) | Installation, `ConstraintTemplate`, `Constraint`, webhook | Référence principale de Gatekeeper |
| Gatekeeper : Audit (`https://open-policy-agent.github.io/gatekeeper/website/docs/audit/`) | Audit périodique, statut des contraintes, limites de violations | Concevoir la détection de non-conformité existante |
| Gatekeeper : Exemptions (`https://open-policy-agent.github.io/gatekeeper/website/docs/exempt-namespaces`) | Exemptions par namespace, labels, `Config` | Limiter les contournements et les tracer |
| Gatekeeper : `gator` (`https://open-policy-agent.github.io/gatekeeper/website/docs/gator/`) | Test et audit CLI hors cluster | Tester les contraintes en CI |
| Kyverno : Documentation (`https://kyverno.io/docs/`) | Politiques, installation, CLI, rapports | Point d'entrée officiel de Kyverno |
| Kyverno : Migration vers CEL (`https://kyverno.io/docs/guides/migration-to-cel`) | Nouveaux types `policies.kyverno.io`, exceptions CEL, suppression des types legacy | Comprendre les changements de la version 1.20 |
| Kyverno : Types de politiques (`https://kyverno.io/docs/policy-types/validating-policy/`) | `ValidatingPolicy`, `MutatingPolicy`, `GeneratingPolicy`, `ImageValidatingPolicy` | Choisir le bon type et le bon schéma CEL |
| Kyverno : Policy Exceptions (`https://kyverno.io/docs/guides/exceptions/`) | `PolicyException` CEL, `policyRefs`, `matchConditions`, `validations`, `expiresAt` | Encadrer les exceptions et les contrôles compensatoires |
| Kyverno : CLI (`https://kyverno.io/docs/kyverno-cli/`) | Test de politiques et d'exceptions hors cluster | Valider politiques et manifestes en CI |
| Kyverno 1.20 : Annonce (`https://kyverno.io/blog/2026/11/12/announcing-kyverno-release-1.20`) | Changements majeurs, moteur CEL uniquement, compatibilité | Vérifier les versions et les ruptures de compatibilité |
| Kubernetes : Admission webhooks (`https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/`) | Admission, webhooks, `failurePolicy` | Comprendre les modes d'échec et la disponibilité |

## C.4 Chaîne d'approvisionnement, identités et secrets

| Source | Ce qu'elle couvre | Pourquoi la consulter |
|---|---|---|
| SLSA : Spécification v1.0 (`https://slsa.dev/spec/v1.0/`) | Niveaux de provenance, menaces de build | Cadrer la provenance des artifacts et plans |
| Sigstore : Documentation (`https://docs.sigstore.dev/`) | Signature sans clé, attestations, vérification | Renforcer l'intégrité des artifacts au-delà du hash |
| GitHub : OIDC (`https://docs.github.com/en/actions/deployment/security-hardening-your-deployments/about-security-hardening-with-openid-connect`) | Jetons OIDC, claims, environnements protégés | Configurer la fédération sans clés statiques |
| AWS : OIDC identity providers (`https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_providers_create_oidc.html`) | Trust policies, conditions de rôle | Modèle de rôles plan/apply à adapter |
| OWASP : Secrets Management Cheat Sheet (`https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html`) | Stockage, rotation, réduction d'exposition | Compléter la stratégie secrets au-delà de l'état IaC |

## C.5 Référentiels et réglementations

| Source | Ce qu'elle couvre | Pourquoi la consulter |
|---|---|---|
| NIST SP 800-218 : Secure Software Development Framework (`https://csrc.nist.gov/pubs/sp/800/218/final`) | Pratiques de développement logiciel sécurisé | Relier IaC, revue, tests et chaîne d'approvisionnement |
| NIST SP 800-207 : Zero Trust Architecture (`https://csrc.nist.gov/pubs/sp/800/207/final`) | Zero trust, PDP/PEP, moindre privilège | Cadrer identités et décisions d'accès |
| CIS Benchmarks (`https://www.cisecurity.org/cis-benchmarks`) | Configurations durcies (Kubernetes, OS, cloud) | Source de règles d'admission et de contrôles |
| DORA : Digital Operational Resilience Act (`https://www.eiopa.europa.eu/digital-operational-resilience-act-dora_en`) | Résilience opérationnelle du secteur financier | Cadrer résilience, incidents, tiers et preuves |
| NIS2 (`https://digital-strategy.ec.europa.eu/en/policies/nis2-directive`) | Sécurité des réseaux et systèmes d'information | Exigences de gouvernance, gestion des risques, incident |
| Cyber Resilience Act (`https://digital-strategy.ec.europa.eu/en/policies/cyber-resilience-act`) | Cybersécurité des produits et logiciels | Contexte de sécurité de la chaîne d'approvisionnement |

## C.6 Lecture recommandée

- Commencer par les tutoriels officiels OPA/Rego et Gatekeeper ou Kyverno, puis refaire les TP du cours sans copier-coller.
- Lire une politique réelle de bout en bout : exigence → règle → tests positifs/négatifs → mode d'application → exception → métrique.
- Comparer les documentations OpenTofu et Terraform sur l'état, le verrouillage et le chiffrement : les différences sont instructives et évitent les copier-coller dangereux.
- Vérifier les versions de Gatekeeper/Kyverno dans les notes de version avant de passer en production, en particulier pour Rego v1, les champs CEL et les types de politiques supprimés.
<!-- DETAIL:FIN -->
