# Avant-propos : IaC & Policy as Code

<!-- ESSENTIEL:DEBUT -->
## En bref

Ce cours s'adresse aux **DevOps, platform engineers, SRE et futurs DevSecOps** qui veulent exploiter l'Infrastructure as Code (IaC) et les politiques as code en production, avec le niveau d'exigence d'un hedge fund : reproductibilité, preuve d'audit, séparation des devoirs et maîtrise du risque. Il ne se limite pas à écrire du HCL : il explique comment le plan devient une preuve, comment l'état devient un secret, comment les politiques deviennent un contrôle exécutable et comment la chaîne CI/CD résiste à la compromission d'un compte, d'un runner ou d'un module. Le fil rouge tient en une phrase : **une infrastructure de production n'est fiable que si son changement est planifiable, revu, vérifié par une politique, appliqué par une identité courte et traçable, puis auditable**. Chaque module relie un mécanisme technique à une exigence opérationnelle et à un preuve que l'on peut présenter à un auditeur ou à la direction des risques.

## Parcours du chapitre

- Objectifs pédagogiques
- Public et prérequis
- Avertissement lab : cloud, état et coûts
- Parcours des 8 modules et 6 TP
- Comment lire ce cours
- Sources primaires et bibliographie
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Ce cours s'adresse aux **DevOps, platform engineers, SRE et futurs DevSecOps** qui veulent exploiter l'Infrastructure as Code (IaC) et les politiques as code en production, avec le niveau d'exigence d'un hedge fund : reproductibilité, preuve d'audit, séparation des devoirs et maîtrise du risque. Il ne se limite pas à écrire du HCL : il explique comment le plan devient une preuve, comment l'état devient un secret, comment les politiques deviennent un contrôle exécutable et comment la chaîne CI/CD résiste à la compromission d'un compte, d'un runner ou d'un module.

Le fil rouge tient en une phrase : **une infrastructure de production n'est fiable que si son changement est planifiable, revu, vérifié par une politique, appliqué par une identité courte et traçable, puis auditable**. Chaque module relie un mécanisme technique à une exigence opérationnelle et à un preuve que l'on peut présenter à un auditeur ou à la direction des risques.

## Objectifs pédagogiques

À l'issue du cours, vous saurez :

1. Expliquer et mettre en œuvre le cycle IaC complet avec OpenTofu ou Terraform : HCL, état, plan, apply, destroy, drift, modules, backends et verrouillage.
2. Concevoir des environnements isolés, des modules versionnés et des états protégés, avec un chiffrement et un versionnement adaptés au risque.
3. Sécuriser la chaîne : secrets et état, OIDC CI à durée courte, artefact de plan, séparation plan/apply, approbation, analyse de sécurité, supply chain et audit.
4. Écrire des politiques OPA/Rego testées, les exécuter avec `opa test`, `opa eval` et `conftest test` sur des plans Terraform et des manifestes Kubernetes.
5. Déployer et exploiter OPA Gatekeeper dans un cluster kind/k3s : `ConstraintTemplate`, `Constraint`, admission, audit, exemptions et `gator`.
6. Déployer et exploiter Kyverno : règles `validate`, `mutate`, `generate`, `verifyImages`, `PolicyReport`, `failurePolicy`, exceptions et comparaison avec Gatekeeper, en tenant compte de la migration vers les politiques CEL.
7. Concevoir une plateforme IaC et politiques prête pour la production, avec séparation des rôles, détection de drift, réponse à incident et preuves de conformité.
8. Réussir l'examen final (2 heures, 100 points) et les six travaux pratiques.

## Public et prérequis

**Public** : ingénieurs infrastructure, DevOps, plateforme, sécurité, SRE, responsables de changement et architectes cloud. Le cours est aussi conçu pour les équipes qui préparent une mise en conformité DORA, NIS2 ou CRA sans vouloir transformer le contrôle en usine à gaz.

**Prérequis** : ligne de commande Linux, Git (branches, commits, revue), notions de réseau (DNS, HTTP, TLS), bases de conteneurs et de Kubernetes (`kubectl`), lecture du JSON/YAML, un langage de script (bash ou Python). Aucune expérience préalable de Rego, Terraform, Gatekeeper ou Kyverno n'est nécessaire ; en revanche, les modules 5 à 8 supposent que vous savez lire un plan et un manifeste Kubernetes. Pour les TP, prévoyez environ 60 Go de disque libre, 8 Go de RAM et un accès réseau au registre de conteneurs ; les TP 5 et 6 peuvent être réalisés avec `kind`, `k3s` ou, à défaut, la CLI des politiques.

**Durée indicative** : 40 heures de contenu structuré, TP compris, plus 2 heures d'examen blanc. Le rythme conseillé est d'un module par demi-journée, avec le TP dans la même journée ; ne sautez pas les tests négatifs, c'est là que se trouve l'apprentissage.

## Avertissement lab : cloud, état et coûts

> **Avertissement : lab uniquement**
> Les commandes de ce cours créent, modifient et suppriment des ressources. Travaillez dans un **compte ou un cluster de laboratoire**, jamais dans un environnement de production ou un compte de trading. Les exercices principaux utilisent les providers `local` et `random`, et des clusters kind/k3s : aucun cloud payant n'est requis. Les exemples AWS/Azure/GCP sont fournis comme modèles à adapter, pas comme des ordres d'exécution.

Trois risques méritent une attention particulière :

- **État** : le fichier d'état (`terraform.tfstate`, ou son équivalent OpenTofu) contient souvent des mots de passe, des clés privées, des jetons et des chaînes de connexion en clair. Ne le commitez jamais dans Git, ne le partagez jamais par chat ou ticket, ne le mettez pas dans un artefact de build public. Un plan sauvegardé contient lui aussi des valeurs sensibles : traitez-le comme un secret, avec une durée de vie courte.
- **Coûts** : même sans cloud payant, un cluster kind/k3s, un registre local et des volumes peuvent consommer CPU, RAM et disque. Avec un cloud, un plan mal cadré peut créer des instances, des volumes, des adresses IP ou des bases facturables. Posez des **budgets et alertes** avant tout TP cloud, utilisez des noms de ressources préfixés par `lab-`, et détruisez systématiquement (`tofu destroy` ou `terraform destroy`) en fin de séance. Vérifiez la console de facturation après chaque TP cloud.
- **Sécurité** : n'utilisez pas de vraies données de marché, de vrais secrets ni de vraies clés de production. Les identifiants OIDC, politiques et workflows présentés sont des modèles ; adaptez les noms, comptes, audiences et conditions à votre organisation. Ne copiez jamais un exemple de politique qui ouvre `sub` à `repo:org/*` sans avoir mesuré le risque.

Pour les TP sans cloud, prévoyez :

```bash
# Outils à vérifier avant de commencer ; installez la version adaptée à votre poste.
git --version
tofu version || terraform version
opa version || true
conftest --version || true
kubectl version --client
kind version || k3s --version || true
helm version || true
jq --version
```

Si un outil manque, les modules indiquent la commande d'installation ou une variante CLI. Vérifiez toujours les options avec `--help` ou `-h` : les flags évoluent d'une version à l'autre, et ce cours préfère une commande vérifiable à un flag supposé.

## Parcours des 8 modules et 6 TP

| Module | Contenu | Travail pratique |
|---|---|---|
| **1 : Fondations de l'Infrastructure as Code** | Déclaratif vs impératif, idempotence, état, drift, environnements, policy as code, modèle de menace, DORA/NIS2/CRA, maturité | Pas de TP : quiz de fondations |
| **2 : OpenTofu/Terraform : HCL, état et cycle de vie** | HCL, variables, locals, outputs, data sources, providers, plan/apply/destroy, import/moved, état et verrouillage | **TP 1** : projet local `local`/`random`, cycle complet, plan lu, drift simple, état et verrouillage |
| **3 : Modules, environnements et state avancé** | Modules réutilisables, environnements par répertoires vs workspaces, backend distant ou chiffré, versionnement, `moved`/`import`, `tofu test`/`terraform test` | **TP 2** : module réutilisable, deux environnements, état local chiffré ou backend verrouillé, tests |
| **4 : Sécuriser la chaîne IaC** | Secrets et état, backend chiffré, OIDC CI court, artefact de plan, séparation plan/apply, approbation, analyse sécurité, drift, supply chain, provenance SLSA, audit et incident | **TP 3** : chaîne sécurisée simulée localement, gate de politique, plan signé par empreinte, approbation, preuve d'audit |
| **5 : OPA et Rego : politiques et tests** | Architecture OPA, Rego v1, règles complètes/partielles, deny/allow, tests `opa test`, `opa eval`, Conftest, HCL2 et plans JSON, messages clairs | **TP 4** : politiques tags, chiffrement, régions et images sur plan Terraform et YAML Kubernetes |
| **6 : OPA Gatekeeper pour Kubernetes** | Admission webhook, `ConstraintTemplate`, `Constraint`, audit, `deny`/`dryrun`/`warn`, exemptions, `Config`, `gator`, limites et performance | **TP 5** : Gatekeeper dans kind/k3s, refus d'admission, audit de ressources existantes, exemptions |
| **7 : Kyverno : politiques Kubernetes natives** | `ClusterPolicy`, `validate`, `mutate`, `generate`, `verifyImages`, `PolicyReport`, `failurePolicy`, exceptions, CLI, CEL et comparaison Gatekeeper | **TP 6** : Kyverno dans kind/k3s ou CLI, validation, mutation, génération, signature d'image ou test CLI, rapports et exception |
| **8 : Projet : plateforme IaC et politiques en production** | Architecture cible, séparation des rôles, dépôts et promotion, pipeline, gestion des secrets, politique comme produit, observabilité, drift, incident, conformité, feuille de route | **Projet** : dossier d'architecture et livrables (pas de TP supplémentaire) |

**Répartition des TP** : TP 1 au module 2 (cycle local), TP 2 au module 3 (modules/environnements/état), TP 3 au module 4 (sécurisation de la chaîne), TP 4 au module 5 (OPA/Rego/Conftest), TP 5 au module 6 (Gatekeeper), TP 6 au module 7 (Kyverno). Les corrigés détaillés des six TP et de l'examen se trouvent en **annexe E**. L'annexe A est un glossaire, l'annexe B des checklists et modèles, l'annexe C la bibliographie de sources primaires et l'annexe D un aide-mémoire des commandes.

## Comment lire ce cours

Chaque module commence par `N.0 Comprendre les concepts` avec le vocabulaire, une analogie et l'enjeu hedge fund. Les sections suivantes détaillent les mécanismes, avec des schémas, des tableaux et des blocs « Lecture pas à pas » qui expliquent chaque ligne ou option d'une commande, d'un HCL, d'un Rego ou d'un YAML. Les encadrés `En production / hedge fund`, `Erreur de débutant` et `À savoir expliquer` signalent les points qui reviennent en revue de production et en entretien. Chaque module se termine par un quiz de cinq questions avec réponses argumentées repliées.

> **À savoir expliquer**
> « Pourquoi un plan n'est-il pas une preuve suffisante à lui seul ? » Parce qu'un plan décrit une intention à un instant donné, à partir d'un état et de données externes ; la preuve complète associe le code versionné, la version des providers, l'état utilisé, l'artefact de plan, l'identité qui a planifié, l'approbation, l'identité qui a appliqué et le journal d'audit. Le module 4 construit cette chaîne de preuve.

## Sources primaires et bibliographie

Les sources ci-dessous sont les références à privilégier ; les versions évoluent, consultez la documentation de la version installée dans votre organisation.

- OpenTofu, documentation officielle : https://opentofu.org/docs/ (langage HCL, état, chiffrement d'état et de plan, backends, tests, CLI).
- Terraform, documentation officielle : https://developer.hashicorp.com/terraform/docs (langage, état, backends, tests, CLI) ; licence BUSL 1.1 à partir de Terraform 1.6 : https://www.hashicorp.com/license-faq.
- Open Policy Agent (OPA), politique et Rego : https://www.openpolicyagent.org/docs/policy-language ; tests : https://www.openpolicyagent.org/docs/policy-testing ; CLI : https://www.openpolicyagent.org/docs/cli.
- Rego v1 et compatibilité : https://www.openpolicyagent.org/docs/v0-compatibility ; guide de style Regal : https://www.openpolicyagent.org/projects/regal.
- Conftest, tests de configuration et HCL2 : https://www.conftest.dev/ et https://www.conftest.dev/options/.
- OPA Gatekeeper, documentation : https://open-policy-agent.github.io/gatekeeper/website/docs/ ; bibliothèque de politiques : https://open-policy-agent.github.io/gatekeeper-library/ ; CLI `gator` : https://open-policy-agent.github.io/gatekeeper/website/docs/gator/.
- Kyverno, documentation : https://kyverno.io/docs/ ; politiques `ClusterPolicy` : https://kyverno.io/docs/policy-types/cluster-policy/ ; rapports : https://kyverno.io/docs/guides/reports/ ; exceptions : https://kyverno.io/docs/guides/exceptions/ ; CLI : https://kyverno.io/docs/kyverno-cli/.
- SLSA, spécification et niveaux : https://slsa.dev/spec/ ; provenance et in-toto : https://in-toto.io/ ; Sigstore/Cosign : https://docs.sigstore.dev/.
- OIDC CI : GitHub Actions : https://docs.github.com/en/actions/deployment/security-hardening-your-deployments/about-security-hardening-with-openid-connect ; GitLab : https://docs.gitlab.com/ee/ci/cloud_services/ ; AWS IAM OIDC : https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_create_for-idp_oidc.html.
- CIS Benchmarks : Kubernetes, Linux, cloud : https://www.cisecurity.org/cis-benchmarks ; CIS Controls : https://www.cisecurity.org/controls.
- NIST : SSDF (SP 800-218) : https://csrc.nist.gov/pubs/sp/800/218/final ; SP 800-53 : https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final ; NIST Cybersecurity Framework 2.0 : https://www.nist.gov/cyberframework.
- DORA, règlement (UE) 2022/2554 et normes techniques : https://www.eiopa.europa.eu/digital-operational-resilience-act-dora_en ; NIS2, directive (UE) 2022/2555 : https://digital-strategy.ec.europa.eu/en/policies/nis2-directive ; CRA, règlement (UE) 2024/2847 : https://digital-strategy.ec.europa.eu/en/policies/cyber-resilience-act.
- Kubernetes : Pod Security Standards : https://kubernetes.io/docs/concepts/security/pod-security-standards/ ; Validating Admission Policy : https://kubernetes.io/docs/reference/access-authn-authz/validating-admission-policy/.

> **En production / hedge fund**
> Un hedge fund ne protège pas seulement son infrastructure : il protège sa capacité à prouver qui a changé quoi, quand, pourquoi et avec quelle autorisation. Les régulateurs et les équipes de risque ne demandent pas « avez-vous Terraform ? » mais « montrez-moi le changement, l'approbation, l'identité, le test et la trace ». Ce cours vous entraîne à répondre à cette question avec des mécanismes vérifiables, pas avec des captures d'écran.
<!-- DETAIL:FIN -->
