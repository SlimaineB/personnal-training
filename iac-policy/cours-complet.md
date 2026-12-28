# Avant-propos — IaC & Policy as Code en pratique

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

> **Avertissement — lab uniquement**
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
| **1 — Fondations de l'Infrastructure as Code** | Déclaratif vs impératif, idempotence, état, drift, environnements, policy as code, modèle de menace, DORA/NIS2/CRA, maturité | Pas de TP : quiz de fondations |
| **2 — OpenTofu/Terraform : HCL, état et cycle de vie** | HCL, variables, locals, outputs, data sources, providers, plan/apply/destroy, import/moved, état et verrouillage | **TP 1** : projet local `local`/`random`, cycle complet, plan lu, drift simple, état et verrouillage |
| **3 — Modules, environnements et state avancé** | Modules réutilisables, environnements par répertoires vs workspaces, backend distant ou chiffré, versionnement, `moved`/`import`, `tofu test`/`terraform test` | **TP 2** : module réutilisable, deux environnements, état local chiffré ou backend verrouillé, tests |
| **4 — Sécuriser la chaîne IaC** | Secrets et état, backend chiffré, OIDC CI court, artefact de plan, séparation plan/apply, approbation, analyse sécurité, drift, supply chain, provenance SLSA, audit et incident | **TP 3** : chaîne sécurisée simulée localement, gate de politique, plan signé par empreinte, approbation, preuve d'audit |
| **5 — OPA et Rego : politiques et tests** | Architecture OPA, Rego v1, règles complètes/partielles, deny/allow, tests `opa test`, `opa eval`, Conftest, HCL2 et plans JSON, messages clairs | **TP 4** : politiques tags, chiffrement, régions et images sur plan Terraform et YAML Kubernetes |
| **6 — OPA Gatekeeper pour Kubernetes** | Admission webhook, `ConstraintTemplate`, `Constraint`, audit, `deny`/`dryrun`/`warn`, exemptions, `Config`, `gator`, limites et performance | **TP 5** : Gatekeeper dans kind/k3s, refus d'admission, audit de ressources existantes, exemptions |
| **7 — Kyverno : politiques Kubernetes natives** | `ClusterPolicy`, `validate`, `mutate`, `generate`, `verifyImages`, `PolicyReport`, `failurePolicy`, exceptions, CLI, CEL et comparaison Gatekeeper | **TP 6** : Kyverno dans kind/k3s ou CLI, validation, mutation, génération, signature d'image ou test CLI, rapports et exception |
| **8 — Projet : plateforme IaC et politiques en production** | Architecture cible, séparation des rôles, dépôts et promotion, pipeline, gestion des secrets, politique comme produit, observabilité, drift, incident, conformité, feuille de route | **Projet** : dossier d'architecture et livrables (pas de TP supplémentaire) |

**Répartition des TP** : TP 1 au module 2 (cycle local), TP 2 au module 3 (modules/environnements/état), TP 3 au module 4 (sécurisation de la chaîne), TP 4 au module 5 (OPA/Rego/Conftest), TP 5 au module 6 (Gatekeeper), TP 6 au module 7 (Kyverno). Les corrigés détaillés des six TP et de l'examen se trouvent en **annexe E**. L'annexe A est un glossaire, l'annexe B des checklists et modèles, l'annexe C la bibliographie de sources primaires et l'annexe D un aide-mémoire des commandes.

## Comment lire ce cours

Chaque module commence par `N.0 Comprendre les concepts` avec le vocabulaire, une analogie et l'enjeu hedge fund. Les sections suivantes détaillent les mécanismes, avec des schémas, des tableaux et des blocs « Lecture pas à pas » qui expliquent chaque ligne ou option d'une commande, d'un HCL, d'un Rego ou d'un YAML. Les encadrés `En production / hedge fund`, `Erreur de débutant` et `À savoir expliquer` signalent les points qui reviennent en revue de production et en entretien. Chaque module se termine par un quiz de cinq questions avec réponses argumentées repliées.

> **À savoir expliquer**
> « Pourquoi un plan n'est-il pas une preuve suffisante à lui seul ? » Parce qu'un plan décrit une intention à un instant donné, à partir d'un état et de données externes ; la preuve complète associe le code versionné, la version des providers, l'état utilisé, l'artefact de plan, l'identité qui a planifié, l'approbation, l'identité qui a appliqué et le journal d'audit. Le module 4 construit cette chaîne de preuve.

## Sources primaires et bibliographie

Les sources ci-dessous sont les références à privilégier ; les versions évoluent, consultez la documentation de la version installée dans votre organisation.

- OpenTofu — documentation officielle : https://opentofu.org/docs/ (langage HCL, état, chiffrement d'état et de plan, backends, tests, CLI).
- Terraform — documentation officielle : https://developer.hashicorp.com/terraform/docs (langage, état, backends, tests, CLI) ; licence BUSL 1.1 à partir de Terraform 1.6 : https://www.hashicorp.com/license-faq.
- Open Policy Agent (OPA) — politique et Rego : https://www.openpolicyagent.org/docs/policy-language ; tests : https://www.openpolicyagent.org/docs/policy-testing ; CLI : https://www.openpolicyagent.org/docs/cli.
- Rego v1 et compatibilité : https://www.openpolicyagent.org/docs/v0-compatibility ; guide de style Regal : https://www.openpolicyagent.org/projects/regal.
- Conftest — tests de configuration et HCL2 : https://www.conftest.dev/ et https://www.conftest.dev/options/.
- OPA Gatekeeper — documentation : https://open-policy-agent.github.io/gatekeeper/website/docs/ ; bibliothèque de politiques : https://open-policy-agent.github.io/gatekeeper-library/ ; CLI `gator` : https://open-policy-agent.github.io/gatekeeper/website/docs/gator/.
- Kyverno — documentation : https://kyverno.io/docs/ ; politiques `ClusterPolicy` : https://kyverno.io/docs/policy-types/cluster-policy/ ; rapports : https://kyverno.io/docs/guides/reports/ ; exceptions : https://kyverno.io/docs/guides/exceptions/ ; CLI : https://kyverno.io/docs/kyverno-cli/.
- SLSA — spécification et niveaux : https://slsa.dev/spec/ ; provenance et in-toto : https://in-toto.io/ ; Sigstore/Cosign : https://docs.sigstore.dev/.
- OIDC CI — GitHub Actions : https://docs.github.com/en/actions/deployment/security-hardening-your-deployments/about-security-hardening-with-openid-connect ; GitLab : https://docs.gitlab.com/ee/ci/cloud_services/ ; AWS IAM OIDC : https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_create_for-idp_oidc.html.
- CIS Benchmarks — Kubernetes, Linux, cloud : https://www.cisecurity.org/cis-benchmarks ; CIS Controls : https://www.cisecurity.org/controls.
- NIST — SSDF (SP 800-218) : https://csrc.nist.gov/pubs/sp/800/218/final ; SP 800-53 : https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final ; NIST Cybersecurity Framework 2.0 : https://www.nist.gov/cyberframework.
- DORA — règlement (UE) 2022/2554 et normes techniques : https://www.eiopa.europa.eu/digital-operational-resilience-act-dora_en ; NIS2 — directive (UE) 2022/2555 : https://digital-strategy.ec.europa.eu/en/policies/nis2-directive ; CRA — règlement (UE) 2024/2847 : https://digital-strategy.ec.europa.eu/en/policies/cyber-resilience-act.
- Kubernetes — Pod Security Standards : https://kubernetes.io/docs/concepts/security/pod-security-standards/ ; Validating Admission Policy : https://kubernetes.io/docs/reference/access-authn-authz/validating-admission-policy/.

> **En production / hedge fund**
> Un hedge fund ne protège pas seulement son infrastructure : il protège sa capacité à prouver qui a changé quoi, quand, pourquoi et avec quelle autorisation. Les régulateurs et les équipes de risque ne demandent pas « avez-vous Terraform ? » mais « montrez-moi le changement, l'approbation, l'identité, le test et la trace ». Ce cours vous entraîne à répondre à cette question avec des mécanismes vérifiables, pas avec des captures d'écran.

# Module 1 — Fondations de l'Infrastructure as Code

> **Objectifs**
>
> - Distinguer déclaratif et impératif, idempotence et convergence, et expliquer ce qu'apporte réellement l'IaC.
> - Comprendre l'état, le plan, le drift, l'import et le verrouillage comme des mécanismes de confiance.
> - Situer la Politique as Code dans la chaîne : shift-left, admission, audit, exceptions et preuve.
> - Construire un modèle de menace de la chaîne IaC et le relier aux exigences DORA, NIS2, CRA, CIS et NIST.
> - Évaluer la maturité d'une plateforme IaC et identifier les anti-patterns qui coûtent le plus cher en production.

**Durée** : 4 h · **Prérequis** : Linux, Git, notions de réseau et de Kubernetes · **TP associé** : aucun (quiz de fondations).

## 1.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> Vous devez savoir ce qu'est un dépôt Git, une branche, une revue de code, un environnement (dev, staging, prod) et une ressource cloud (réseau, disque, base, rôle). Les notions de Kubernetes utiles aux modules 6 et 7 sont rappelées ici : un manifeste YAML décrit un objet, l'API server l'admet ou le rejette, un contrôleur le réconcilie. Aucune connaissance de HCL, Rego ou d'un outil de politique n'est supposée.

| Terme | Définition précise | Piège ou confusion fréquente |
|---|---|---|
| **Infrastructure as Code (IaC)** | Gestion de ressources réelles par des fichiers versionnés et exécutables, avec un outil qui calcule et applique les changements | Croire que l'IaC est « du script qui appelle l'API » ; un script impératif n'est pas idempotent ni planifiable |
| **Déclaratif** | On décrit l'état souhaité ; l'outil calcule le chemin et les opérations | « Déclaratif » ne veut pas dire « magique » : le résultat dépend de l'état connu et des providers |
| **Impératif** | On décrit les étapes à exécuter dans l'ordre | Un script peut être rejoué deux fois et créer deux fois la ressource, ou échouer à mi-chemin |
| **Idempotence** | Rejouer une opération converge vers le même état sans effet supplémentaire | L'idempotence d'un module ne garantit pas celle d'un script de provisionnement ou d'une API externe |
| **Convergence** | L'outil compare l'état réel ou mémorisé à l'état désiré et réduit l'écart | Confondre convergence et immutabilité : une VM peut être mise à jour en place ou remplacée |
| **État (state)** | Fichier de correspondance entre les adresses logiques du code et les objets réels, avec attributs et dépendances | Le mettre dans Git « pour partager » ; il contient des secrets et des identifiants |
| **Plan** | Proposition de changements calculée par l'outil avant application (créer, modifier, remplacer, détruire) | Lire seulement le résumé « 3 to add » sans lire les attributs qui changent ou forcent un remplacement |
| **Drift** | Écart entre l'état désiré (code) et l'état réel (infrastructure) | Croire qu'un `apply` réussi interdit tout drift ; une action manuelle en console suffit à en créer |
| **Provider** | Plugin qui traduit les ressources HCL en appels API et gère le cycle de vie | Croire qu'un provider est toujours officiel, audité ou figé ; la chaîne d'approvisionnement compte |
| **Ressource** | Objet géré par le provider, identifié par une adresse (`type.nom`) et un identifiant réel | Renommer ou déplacer une ressource sans `moved`/`state mv` provoque destruction et recréation |
| **Data source** | Lecture d'une information existante ou calculée, sans création | Confondre data source et ressource ; une data source peut échouer si l'objet n'existe pas encore |
| **Module** | Paquet réutilisable de ressources, variables et sorties | Mettre la configuration du provider dans un module enfant, ce qui rend la composition imprévisible |
| **Policy as Code** | Règles exécutables, versionnées et testées qui autorisent, refusent, avertissent ou auditent une configuration | Écrire des règles non testées, sans message clair ni procédure d'exception |
| **Shift-left** | Déplacer la détection d'un défaut le plus tôt possible (éditeur, pré-commit, CI, plan) | Attendre l'admission en production pour découvrir un tag manquant ou un chiffrement absent |
| **Admission control** | Contrôle synchrone exercé par l'API server avant persistance d'un objet Kubernetes | Le confondre avec l'audit, qui évalue des objets déjà créés |
| **Provenance** | Preuve vérifiable de l'origine d'un artefact (code, build, plan, image) et de son chemin | Confondre signature et provenance : une image signée ne dit pas qui a construit quoi depuis quel commit |
| **Séparation des devoirs** | Aucune personne ne peut à la fois écrire, approuver et appliquer un changement critique | Croire que la revue Git suffit si le même jeton CI planifie et applique en production |
| **Blast radius** | Périmètre maximal affecté par une erreur, un compte compromis ou un état corrompu | Un seul état géant pour tout le groupe : une erreur de plan peut toucher tous les environnements |
| **GitOps** | L'état désiré vit dans Git et un contrôleur réconcilie le cluster ou l'infrastructure | Le GitOps n'est pas automatiquement sécurisé : une PR mergée sans revue est un déploiement |
| **Immutabilité** | Remplacer plutôt que modifier en place lorsque c'est possible et économique | L'immutabilité totale est un idéal ; les bases, disques et identités ont des contraintes de migration |

L'IaC est souvent présenté comme « mettre l'infrastructure dans Git ». La définition opérationnelle est plus exigeante : **un système qui sait ce qui existe, ce qui devrait exister, ce qui va changer et comment revenir en arrière**. Le code est la source d'intention ; l'état est la mémoire ; le plan est la projection ; le provider est l'interface vers le réel ; la politique est le garde-fou ; le journal est la preuve.

**Analogie** : imaginez un architecte et un notaire. Le code est le plan de l'architecte, l'état est le registre du notaire qui relie chaque pièce dessinée à une parcelle réelle, le plan d'exécution est le permis de construire, et la politique est le règlement d'urbanisme. Sans registre, l'architecte ne sait plus quelle parcelle est déjà construite ; sans permis, on casse avant d'avoir vérifié ; sans règlement, chaque chantier invente ses propres règles. Un chantier de hedge fund ajoute une exigence : chaque modification doit laisser une trace permettant de répondre à un régulateur ou à une revue de risque.

**Enjeu hedge fund** : un fonds gère des environnements de trading où une erreur de configuration peut couper un flux de marché, exposer des identifiants ou produire une position non reconciliée. La reproductibilité permet de reconstruire un environnement de recherche ou de reprise ; la preuve d'audit permet de démontrer que le changement a été autorisé ; la séparation des devoirs empêche qu'un développeur ou un runner compromis modifie seul la production ; la conformité DORA, NIS2 et CRA impose de connaître ses dépendances, de tester ses changements et de tracer les incidents ; enfin, les environnements de trading doivent rester isolés entre production, pré-production et recherche, avec des identités et des états distincts.

## 1.1 Du script à la plateforme déclarative

Un script de provisionnement suit une séquence : créer un réseau, créer un sous-réseau, lancer une VM. La troisième fois qu'on l'exécute, il faut écrire « si la VM existe déjà, ne pas la recréer », puis gérer les changements d'attributs, les dépendances, les échecs partiels et les ressources orphelines. Un outil IaC déclaratif déplace cette complexité dans un moteur qui construit un graphe de dépendances et calcule un plan.

```text
  Code versionné (HCL/YAML)          État (state)
          │                               │
          └──────────┬────────────────────┘
                     ▼
            Plan (diff + dépendances + valeurs connues/inconnues)
                     │
          ┌──────────┼───────────┐
          ▼          ▼           ▼
     Validation   Politiques   Revue humaine
          └──────────┼───────────┘
                     ▼
                 Apply (identité courte, verrou, journal)
                     ▼
              Infrastructure réelle
                     │
                     ▼
        Audit, métriques, drift, réconciliation
```

Le cycle vertueux est : **écrire → formater → valider → planifier → vérifier par politique → relire → approuver → appliquer → observer → auditer**. Chaque étape produit un artefact ou un journal qui alimente la suivante. Les organisations matures n'appliquent pas un plan parce qu'il « a l'air bon » ; elles appliquent un plan dont elles peuvent vérifier l'origine, la version, le contenu et l'approbation.

Trois propriétés distinguent un bon socle IaC :

1. **Reproductibilité** : le même code, le même état de départ, les mêmes versions de providers et les mêmes entrées produisent le même plan. Cela suppose des versions figées, des variables explicites et un état accessible.
2. **Réversibilité** : un changement peut être annulé par un revert de code et un nouveau plan, ou par un plan inverse, sans improvisation en console. La sauvegarde et l'historique de l'état sont donc des exigences, pas des options.
3. **Traçabilité** : chaque apply est relié à un commit, un auteur, une revue, une identité d'exécution, un plan et un résultat. Sans cette chaîne, un incident devient une enquête sans preuve.

> **Erreur de débutant**
> Commencer par un fichier unique de 2 000 lignes, un état local sur le poste d'un seul ingénieur et un provider non figé. Cela fonctionne la première semaine, puis devient impossible à relire, à tester et à reprendre en cas d'absence. Les modules 2 et 3 découpent progressivement ce monolithe.

## 1.2 État, plan et drift : la source de vérité n'est pas le code seul

L'état occupe une place contre-intuitive : le code décrit l'intention, mais c'est l'état qui permet de savoir **quelle ressource réelle correspond à quelle adresse logique**. Si vous renommez un bloc `resource "local_file" "config"` en `resource "local_file" "app_config"` sans migration, l'outil croit qu'il faut détruire l'ancienne ressource et créer une nouvelle. En cloud, cette méprise peut supprimer une base de données ou recréer une adresse IP. Le bloc `moved`, la commande `state mv` et la lecture attentive du plan existent précisément pour éviter ces accidents.

Le **drift** est l'écart entre l'état désiré et la réalité. Il apparaît quand quelqu'un modifie une ressource en console, quand un autre outil ou un autoscaler change un attribut, quand un apply échoue à mi-parcours, ou quand une ressource est supprimée manuellement. Le plan compare l'état (et, avec `-refresh`, les données réelles) au code : un attribut modifié en console réapparaît comme un `~ update in-place` ou un remplacement. Un bon rythme de drift detection est quotidien ou horaire selon l'actif, avec un rôle en lecture seule et une alerte sur les changements inattendus.

> **En production / hedge fund**
> Le drift n'est pas toujours un incident : un système de sécurité peut ajouter une règle de protection sur un bucket, ou un incident peut nécessiter une action manuelle temporaire. La question n'est pas « comment interdire tout drift ? » mais « comment le détecter, l'expliquer et le réconcilier avant qu'il ne masque un changement malveillant ? ». Un drift non expliqué sur un rôle IAM ou un groupe de sécurité est un signal d'incident de sécurité, pas un simple ticket de ménage.

Le plan a ses propres limites. Il peut afficher `(known after apply)` pour des valeurs calculées par le provider, masquer des différences dans des blocs trop gros, ou dépendre de data sources externes qui changent entre le plan et l'apply. Un plan n'est donc pas une preuve d'exécution : c'est une **promesse conditionnée par un état et des versions**. Le module 4 montrera comment sceller ce plan (empreinte, stockage court, approbation, identité séparée) et comment détecter qu'il n'est plus applicable.

## 1.3 Environnements, Git et promotion

L'organisation des environnements est une décision d'architecture, pas une commodité. Trois patterns coexistent : un répertoire par environnement avec un état et un backend distincts (isolation forte, duplication de configuration limitée par les modules) ; des workspaces qui partagent le code mais séparent l'état (pratique pour des copies éphémères, dangereuse comme frontière de sécurité) ; des stacks ou des dépôts séparés (isolation maximale, coût de coordination plus élevé). Le module 3 compare ces options en détail. Retenez ici le principe : **la frontière de sécurité et la frontière de blast radius doivent être visibles dans le dépôt, le backend, les identités et les pipelines**.

Git structure la collaboration : tronc protégé, branches courtes, revue obligatoire, propriétaires de code (`CODEOWNERS`) pour les dossiers sensibles (réseau, IAM, politiques, production), commits signés si votre politique l'exige, protection contre le force-push, tags immuables pour les versions. La promotion entre environnements doit transporter un artefact ou une version de module, pas un copier-coller manuel de fichiers. Une revue de code efficace sur l'IaC lit le plan, pas seulement le diff HCL : un diff de trois lignes peut ajouter une règle `0.0.0.0/0` ou changer un chiffrement.

```text
  PR (code + tests + plan) ──► revue + politiques ──► merge sur main
                                                       │
                              ┌────────────────────────┼────────────────────────┐
                              ▼                        ▼                        ▼
                       plan dev (auto)          plan staging (auto)      plan prod (auto)
                              │                        │                        │
                          apply dev                aprobation               approbation
                                                     │                        │
                                                  apply staging             apply prod
```

> **Erreur de débutant**
> Utiliser le même compte cloud, le même backend et le même rôle IAM pour `dev` et `prod`, puis compter sur les noms de ressources pour séparer. En cas d'erreur de variable ou de workspace, le plan peut cibler le mauvais environnement. Séparez les comptes ou les projets, les backends, les rôles et les approbations.

## 1.4 Policy as Code : du règlement au contrôle exécutable

Une politique as code est une règle sur des données structurées (plan JSON, manifeste Kubernetes, configuration YAML, requête d'admission, état de ressource) qui produit une décision : autoriser, refuser, avertir, auditer, ou produire une preuve. Elle est versionnée, relue, testée et déployée comme du code. Elle ne remplace ni la revue humaine ni le contrôle d'accès, mais elle rend certains contrôles **déterministes et reproductibles**.

On distingue plusieurs points d'application :

| Point d'application | Question | Exemple d'outil | Force | Limite |
|---|---|---|---|---|
| Éditeur / pré-commit | Le fichier respecte-t-il le format et les règles simples ? | `tofu fmt`, `opa fmt`, hooks | Feedback immédiat | Contournable localement |
| CI sur le plan | Le changement projeté viole-t-il une règle ? | Conftest, OPA, Trivy | Bloque avant le cloud, rapide, testable | Le plan peut différer de la réalité |
| Admission Kubernetes | L'objet peut-il être créé ou modifié ? | Gatekeeper, Kyverno, VAP native | Applique à chaud, peu importe l'outil (kubectl, GitOps) | Latence et disponibilité du webhook ; faux positifs |
| Audit / conformité | Quelles ressources existantes violent la règle ? | Audit Gatekeeper, PolicyReport Kyverno, scanners | Rattrape l'existant | Non bloquant, retard de détection |
| Cloud / organisation | Quelles API et régions sont autorisées ? | SCP AWS, Azure Policy, Org Policy GCP | Garde-fou de dernier recours | Moins contextuel, messages parfois opaques |
| CI/CD et identité | Qui peut appliquer quoi ? | OIDC, rôles, approbations | Réduit le blast radius | Ne juge pas la conformité du contenu |

Une politique utile est **testable** (cas positif, cas négatif, cas limite), **lisible** (message qui dit quoi corriger, où et pourquoi), **observable** (combien de refus, combien de dérogations, quelle latence) et **gouvernée** (propriétaire, revue, cycle de vie, procédure d'exception). Une politique qui bloque sans message clair pousse les équipes à contourner l'outil ; une politique qui n'a jamais été testée en mode audit produit une avalanche de faux positifs le jour de l'activation en mode refus.

> **À savoir expliquer**
> Pourquoi séparer les politiques de conformité (tags, chiffrement, régions) des politiques de sécurité runtime (conteneurs privilégiés, images signées) ? Parce que les premières s'appliquent souvent dans le plan Terraform et les secondes à l'admission Kubernetes ; elles n'ont ni le même propriétaire, ni le même cycle de test, ni le même mode de dérogation. Les mélanger dans un seul fichier rend les exceptions et les preuves illisibles.

## 1.5 Modèle de menace de la chaîne IaC

La chaîne IaC est une surface d'attaque complète : code, dépendances, runners, identités, état, artefacts et politiques. Un modèle de menace simple permet de prioriser.

| Actif ou étape | Menace | Impact | Contre-mesure |
|---|---|---|---|
| Code / revue | PR malveillante ou erreur non revue | Création d'admin, ouverture réseau | Protection de branche, CODEOWNERS, revue, politiques sur plan |
| Dépendances | Module ou provider compromis, typosquat | Exécution de code dans le runner, exfiltration | Versions figées, lockfile, sources privées, vérification des checksums, revue des mises à jour |
| Runner CI | Compromission d'un job, dépendance non épinglée | Vol de jetons, modification du plan | Actions épinglées par SHA, runner éphémère, moindre privilège, OIDC court |
| Identité cloud | Clé statique volée dans un secret ou un log | Accès persistant au compte | OIDC, sessions courtes, rôles par environnement, rotation, détection d'usage anormal |
| État / plan | Fuite de secrets contenus dans l'état ou le plan | Compromission de bases, clés, mots de passe | Backend chiffré, accès restreint, plan éphémère, chiffrement OpenTofu, journalisation |
| Application | Plan approuvé remplacé par un autre, ou apply depuis un poste | Changement non autorisé | Artefact de plan lié à l'approbation, apply par identité dédiée, interdiction des applies locaux en prod |
| Politique | Politique désactivée, exception trop large, webhook en panne | Contournement silencieux | Revue des politiques, tests, alertes sur désactivation, exceptions nominatives et datées |
| Admission | Webhook indisponible | Blocage de toutes les créations (Fail) ou passage sans contrôle (Ignore) | HA, budget de latence, choix explicite du failurePolicy, tests de chaos |

> **En production / hedge fund**
> Classez les menaces selon deux axes : probabilité et impact sur les actifs de trading ou les données clients. Une clé cloud statique dans un dépôt public est un incident immédiat ; un tag manquant est un défaut de conformité à corriger sans arrêter le marché. Le modèle de menace doit guider le niveau de contrôle, pas produire une checklist uniforme.

Le cadre réglementaire et les référentiels donnent un langage commun, pas une recette miracle :

- **DORA** (règlement (UE) 2022/2554, applicable depuis le 17 janvier 2025) pour les entités financières : gestion du risque TIC, tests, gestion des changements, incidents, résilience et dépendances critiques. L'IaC fournit des preuves de changement et de test ; il ne dispense pas d'une gouvernance des prestataires et des plans de continuité.
- **NIS2** (directive (UE) 2022/2555) pour les entités concernées : gouvernance, gestion des risques, notification d'incidents, sécurité de la chaîne d'approvisionnement. Vérifiez si votre structure et vos entités sont dans le périmètre selon la transposition nationale.
- **CRA** (règlement (UE) 2024/2847) pour les produits comportant des éléments numériques : gestion des vulnérabilités, SBOM, mises à jour de sécurité, signalement. Les obligations de signalement ont commencé en septembre 2026 et l'application complète est prévue en décembre 2027 ; vérifiez le calendrier et le périmètre avec votre conformité.
- **CIS Benchmarks et CIS Controls** : configuration durcie (Kubernetes, Linux, cloud) et contrôles de base. Les politiques Gatekeeper/Kyverno peuvent encoder une partie des recommandations, mais le benchmark reste une référence à versionner.
- **NIST SSDF (SP 800-218), SP 800-53 et CSF 2.0** : développement sécurisé, contrôle d'accès, audit, gestion de la chaîne d'approvisionnement. Utile pour structurer les preuves et les contrôles.

> **Erreur de débutant**
> Croire qu'un outil de politique rend conforme. Un scanner qui détecte 30 violations sans propriétaire ni plan de remédiation ne prouve rien ; un rapport PolicyReport sans rétention ni revue ne survit pas à un audit. La conformité est un processus de preuve, l'outil n'en est qu'un composant.

## 1.6 Anti-patterns et échelle de maturité

Les anti-patterns les plus coûteux en production :

1. **ClickOps parallèle** : des changements manuels en console sans passer par le code. Le drift devient permanent et le plan ne représente plus la réalité.
2. **État monolithique** : un seul état pour tout le groupe. Chaque plan prend des minutes, chaque apply est risqué, et une erreur de verrouillage bloque tout le monde.
3. **Secrets dans le code ou l'état non protégé** : `.tfvars` commité, état dans un bucket public, plan stocké sans contrôle d'accès.
4. **Versions flottantes** : `latest`, providers non verrouillés, modules Git sur une branche mobile. Un apply six mois plus tard installe une version inconnue.
5. **Politiques non testées** : une règle Rego ou un template copié sans cas de test, activé directement en `deny` sur un cluster de production.
6. **Pipelines ambiants** : un seul rôle qui planifie et applique tous les environnements, avec des secrets statiques à longue durée.
7. **Absence de propriétaire** : personne ne sait qui maintient le module réseau, qui approuve les exceptions, qui répond à un drift IAM.
8. **Automatisation sans frein** : auto-apply en production sur chaque merge, sans approbation ni fenêtre de changement, même pour une modification de rôle ou de pare-feu.

Une échelle simple pour se situer :

| Niveau | Pratiques caractéristiques | Preuve disponible |
|---|---|---|
| 0 — Manuelle | Console, scripts ad hoc, pas de versionnement | Aucune ou captures d'écran |
| 1 — Versionnée | Code dans Git, état local, apply manuel | Historique Git incomplet |
| 2 — Revue et plan | PR, revue, plan lu, backend distant basique | PR + plan, mais identités et secrets fragiles |
| 3 — Industrialisée | Modules, environnements isolés, OIDC, CI, politiques sur plan, drift | Pipeline, journaux, politiques testées |
| 4 — Prouvée | Séparation plan/apply, artefacts scellés, admission, audit continu, réponse à incident, provenance | Chaîne de preuve complète, métriques, exercices |

Le module 8 propose une architecture cible de niveau 3 à 4, avec des livrables et une feuille de route réaliste. Inutile de vouloir tout construire en une semaine : commencez par un état protégé, des versions figées et un plan relu ; ajoutez ensuite les politiques, l'OIDC et la séparation plan/apply.

> **En production / hedge fund**
> La maturité se mesure au temps nécessaire pour répondre à ces questions : qui a changé ce groupe de sécurité hier à 23 h ? sur quel plan ? avec quelle approbation ? quel test a échoué avant ? combien de temps pour revenir ? Si la réponse demande d'ouvrir trois consoles et de demander à un ingénieur, votre niveau réel est inférieur à celui affiché sur la diapositive.

## 1.7 Quiz

1. Pourquoi un script impératif n'est-il pas automatiquement idempotent, et qu'apporte un plan déclaratif ?
2. Que contient l'état, pourquoi ne faut-il pas le commiter dans Git, et pourquoi un renommage d'adresse est-il dangereux ?
3. Quelle est la différence entre `failurePolicy: Ignore` et un mode `Audit` pour une politique d'admission ?
4. Citez trois menaces distinctes de la chaîne IaC et une contre-mesure pour chacune.
5. Pourquoi la conformité DORA/NIS2 ne peut-elle pas se réduire à « nous avons activé Gatekeeper » ?

<details><summary>Réponses</summary>

1. Un script impératif exécute des étapes dans l'ordre ; rejoué, il refait les créations ou échoue à mi-parcours. Un plan déclaratif compare l'état désiré à l'état mémorisé et ne propose que les changements nécessaires ; il rend le changement visible, relisible et réversible. L'idempotence réelle dépend aussi du provider et des APIs externes.
2. L'état associe les adresses logiques (`resource.type.nom`, modules, instances) aux identifiants réels et mémorise attributs, dépendances et parfois secrets. Il peut contenir des mots de passe, clés et jetons en clair, d'où l'interdiction de le commiter et l'obligation d'un backend chiffré et restreint. Renommer une adresse sans `moved` ou `state mv` fait croire à une destruction et une création, avec perte de données possible.
3. `failurePolicy` est le comportement du webhook d'admission lorsque le contrôleur de politique est indisponible ou dépasse le timeout : `Ignore` laisse passer la requête, `Fail` la rejette. Le mode `Audit` (ou `dryrun`) est un choix d'évaluation quand le contrôleur fonctionne : la ressource est admise mais enregistrée comme violation. Les deux ne couvrent pas le même risque : disponibilité du contrôle et intention de bloquer.
4. Par exemple : (a) PR malveillante → protection de branche, CODEOWNERS et revue ; (b) clé cloud statique volée → OIDC à durée courte, moindre privilège et rotation ; (c) module/provider compromis → versions figées, lockfile, registre privé et vérification des checksums ; (d) fuite d'état → chiffrement, accès restreint et plan éphémère. Toute combinaison cohérente de trois menaces et contre-mesures est acceptable.
5. Parce que la conformité exige une gouvernance, une preuve de changement, des tests, une gestion des incidents, des dépendances et des exceptions. Un outil d'admission ne montre pas qui a approuvé un plan, ne remplace pas la séparation des devoirs, ne garantit pas la disponibilité du webhook et ne produit pas de SBOM ni de preuve de provenance. L'outil est un contrôle parmi d'autres dans un système de preuve.

</details>

# Module 2 — OpenTofu/Terraform : HCL, état et cycle de vie

> **Objectifs**
>
> - Distinguer OpenTofu et Terraform : licence, gouvernance, compatibilité, fonctionnalités et précautions de migration.
> - Maîtriser HCL : variables, validation, locals, outputs, data sources, ressources, dépendances et méta-arguments.
> - Lire un plan sans se tromper : symboles, remplacement, valeurs connues après apply, effets de bord.
> - Comprendre l'état, le fichier de verrouillage des providers et le verrouillage d'état.
> - Réaliser le TP 1 : projet local avec providers `local` et `random`, cycle complet, drift simple, lecture d'état.

**Durée** : 5 h · **Prérequis** : module 1, Git, ligne de commande · **TP associé** : TP 1.

## 2.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> Vous devez savoir ce qu'est un répertoire de travail, une variable d'environnement, un fichier texte versionné et un JSON. Les notions de provider et d'état sont rappelées ci-dessous. Vérifiez la présence des binaires avec `tofu version` ou `terraform version` avant de commencer.

| Terme | Définition précise | Piège ou confusion fréquente |
|---|---|---|
| **HCL** | Langage déclaratif structuré en blocs et expressions, utilisé par OpenTofu et Terraform | Ce n'est pas du JSON, même s'il existe une syntaxe JSON ; les expressions et types ont leurs règles |
| **Bloc `terraform`** | Configure la version requise, les providers et le backend | Y mettre des secrets en clair ; le bloc est lu à chaque commande, y compris `init` |
| **Provider** | Plugin qui expose des types de ressources et de data sources et implémente le CRUD via API | Le confondre avec un module ; un provider est un binaire téléchargé et vérifié par checksum |
| **Ressource** | Objet géré, déclaré par `resource "type" "nom"` et identifié par une adresse | Changer le nom du bloc = changer l'adresse ; sans `moved`, c'est destruction + création |
| **Data source** | Lecture d'un objet existant ou calculé (`data "type" "nom"`) | Croire qu'elle crée ou modifie quelque chose ; elle est lue pendant le plan ou l'apply |
| **Variable** | Entrée typée du module, avec valeur par défaut, validation et sensibilité | Mettre un secret dans un défaut ou un `.tfvars` commité |
| **Local** | Valeur calculée interne au module, non surchargeable de l'extérieur | Confondre `local` (valeur) et `locals` (bloc qui les déclare) |
| **Output** | Valeur exposée par un module ou un root module | Croire que `sensitive = true` chiffre la valeur : il masque seulement l'affichage |
| **Adresse** | Chemin logique d'une instance : `resource.type.nom`, `module.x.resource.type.nom[0]` | Adresser une instance inexistante ou déplacer un module sans migration |
| **État** | Document JSON (ou chiffré) qui mappe adresses, identifiants réels, attributs et dépendances | Le considérer comme une sauvegarde complète ou comme un fichier jetable |
| **Lock file** | `.terraform.lock.hcl` : versions de providers retenues et checksums | Le confondre avec le verrouillage d'état ; il ne protège pas contre deux apply simultanés |
| **Verrouillage d'état** | Mécanisme du backend qui empêche deux opérations d'écrire l'état en même temps | Croire que le backend local offre le même verrouillage distribué qu'un backend distant |
| **Plan** | Fichier binaire (`tfplan`) ou sortie texte/JSON décrivant les changements | Le stocker sans protection : il peut contenir des valeurs sensibles |
| **Remplacement** | Destruction puis recréation d'une ressource (`-/+`), souvent due à un attribut immuable | Lire seulement « must be replaced » sans vérifier l'ordre et la disponibilité |
| **Cycle de vie** | `create_before_destroy`, `prevent_destroy`, `ignore_changes`, `replace_triggered_by` | Utiliser `ignore_changes` pour masquer un drift au lieu de le comprendre |

**Analogie** : HCL est la partition, le provider est l'orchestre qui sait jouer chaque instrument, l'état est le carnet de répétition qui note qui joue quoi, et le plan est la répétition générale avant le concert. Modifier la partition sans mettre à jour le carnet peut faire jouer deux fois le même instrument ou en supprimer un. Le chef d'orchestre ne découvre pas la partition pendant le concert : il l'a relue, et le plan est la dernière répétition.

**Enjeu hedge fund** : le cycle de vie IaC est le moment où une intention devient un changement réel sur un réseau, une base ou une identité. Un plan relu attrape une ouverture de port ou une suppression de disque avant l'incident ; un état protégé évite qu'un attaquant récupère des secrets ; un verrouillage d'état empêche deux pipelines de se marcher dessus pendant une fenêtre de marché. La reproductibilité des versions de providers est aussi une exigence de stabilité : une mise à jour non contrôlée peut changer un comportement au moment où on redéploie.

## 2.1 OpenTofu et Terraform : deux implémentations, un héritage commun

Terraform, créé par HashiCorp, a changé de licence en août 2023 : les versions à partir de 1.6 sont distribuées sous **Business Source License (BUSL) 1.1**, tandis que les versions antérieures restent sous MPL 2.0. OpenTofu est un fork communautaire de Terraform 1.5.x, sous **MPL 2.0**, hébergé par la Linux Foundation. Les deux outils partagent la syntaxe HCL, le protocole de providers et une grande partie du comportement, mais ce ne sont pas des binaires interchangeables.

| Aspect | Terraform | OpenTofu |
|---|---|---|
| Licence | BUSL 1.1 depuis 1.6 (usage commercial soumis à conditions), MPL pour les anciennes | MPL 2.0 |
| Gouvernance | HashiCorp / IBM | Linux Foundation, développement communautaire |
| Providers | Registry HashiCorp ; providers tiers | Registry OpenTofu et compatibilité avec les providers Terraform |
| Chiffrement état/plan | Pas de chiffrement client natif dans l'édition open source ; s'appuie sur le backend et HCP Terraform/Enterprise | Chiffrement natif de l'état et du plan (AES-GCM, clés PBKDF2/KMS/OpenBao, etc.), apparu en 1.7 |
| Tests | `terraform test` (depuis 1.6, stabilisé ensuite) | `tofu test`, compatible avec le format `.tftest.hcl` |
| Extensions | `moved`, `import`, `removed`, `terraform_data`, stacks et offres HCP selon versions | `moved`, `import`, chiffrement d'état, fichiers `.tofu` selon versions, évolutions propres |
| Migration | Ne jamais pointer les deux binaires sur le même état sans sauvegarde et test | Même précaution ; compatibilité d'état généralement assurée, mais vérifier les providers et fonctionnalités |

**Ce que « compatible » veut dire** : HCL, états et plans sont conçus pour rester largement lisibles entre les deux, et de nombreux modules fonctionnent sans changement. En pratique, vérifiez toujours :

```bash
# Identifier l'outil et sa version
tofu version
terraform version

# Lister les providers requis et leurs contraintes
tofu providers
terraform providers
```

Différences opérationnelles à ne pas ignorer :

- OpenTofu utilise par défaut son registry pour les providers publics ; les checksums du `.terraform.lock.hcl` peuvent différer de ceux de Terraform. Si vous basculez d'un outil à l'autre, sauvegardez l'état, testez dans une copie et utilisez `tofu providers lock` ou `terraform providers lock` pour régénérer les hashes des plateformes cibles.
- Le chiffrement d'état OpenTofu modifie le format des fichiers d'état et de plan ; Terraform ne saura pas lire un état chiffré OpenTofu sans déchiffrement préalable. Ne mélangez pas les deux dans un même pipeline de production.
- Certaines fonctionnalités récentes n'existent que d'un côté (chiffrement natif, `removed` selon version, stacks, etc.). Vérifiez la matrice de compatibilité de la version installée plutôt que de supposer.
- Les commandes de ce cours s'écrivent `tofu` ; remplacez par `terraform` si vous utilisez Terraform, en vérifiant les options avec `tofu <commande> -help` ou `terraform <commande> -help`.

> **Erreur de débutant**
> Copier un tutoriel Terraform dans un dépôt OpenTofu sans vérifier les flags, ou l'inverse. Par exemple, `terraform plan -out=tfplan` et `tofu plan -out=tfplan` se ressemblent, mais les options de chiffrement, de test ou de lock peuvent différer. En cas de doute : `--help`, documentation de la version, test dans un répertoire jetable.

## 2.2 HCL : variables, locals, outputs et data sources

Un module racine minimal se répartit en fichiers lisibles : `versions.tf`, `variables.tf`, `main.tf`, `outputs.tf`. HCL n'impose pas cette séparation, mais elle facilite la revue, les tests et les responsabilités.

### 2.2.1 Variables typées et validées

```hcl
variable "env" {
  description = "Environnement cible"
  type        = string
  validation {
    condition     = contains(["dev", "staging", "prod"], var.env)
    error_message = "env doit valoir dev, staging ou prod."
  }
}

variable "replicas" {
  description = "Nombre de réplicas applicatifs"
  type        = number
  default     = 1
  validation {
    condition     = var.replicas >= 1 && var.replicas <= 10
    error_message = "replicas doit être compris entre 1 et 10."
  }
}

variable "token_length" {
  description = "Longueur du jeton généré"
  type        = number
  default     = 24
  validation {
    condition     = var.token_length >= 16 && var.token_length <= 64
    error_message = "token_length doit être compris entre 16 et 64."
  }
}
```

**Lecture pas à pas** : `type = string` force la conversion et rejette les types incompatibles ; `validation` s'exécute pendant le plan et bloque avant tout appel API ; `condition` doit renvoyer un booléen, sinon l'échec est silencieux ou peu explicite ; `error_message` doit dire quoi corriger (`env doit valoir dev, staging ou prod`), pas seulement « invalide ». Évitez les `default` qui contiennent des secrets ou des valeurs de production. Pour un secret, préférez une source externe (variable d'environnement, coffre, OIDC) et marquez la variable `sensitive = true` pour l'affichage.

### 2.2.2 Locals, expressions et dépendances

```hcl
locals {
  name_prefix = "${var.env}-${var.service}"
  common_tags = {
    owner       = "platform"
    environment = var.env
    managed_by  = "opentofu"
  }
}
```

Les `locals` évitent la répétition et donnent un point unique de vérité pour un calcul. Attention aux dépendances implicites : une expression qui référence `random_pet.suffix.id` crée une arête dans le graphe ; un `local` qui référence une ressource crée aussi une dépendance. HCL n'a pas de variables mutables : une valeur est calculée à partir de ses entrées. `count` et `for_each` créent plusieurs instances ; `for_each` sur une map ou un set est préférable quand les instances ont une identité stable, car `count` décale les adresses quand la liste change.

### 2.2.3 Data sources et ressources

```hcl
data "local_file" "seed" {
  filename = "${path.module}/seed.txt"
}

resource "local_file" "manifest" {
  filename = "${path.module}/generated-${var.env}.manifest"
  content  = <<-EOT
    environment=${var.env}
    seed=${sha256(data.local_file.seed.content)}
  EOT
}
```

**Lecture pas à pas** : `data "local_file" "seed"` lit un fichier existant ; si `seed.txt` manque, le plan échoue avec une erreur de lecture, ce qui est préférable à une valeur vide silencieuse. `resource "local_file" "manifest"` crée réellement un fichier ; `filename` contient `path.module`, le répertoire du module courant, pas le répertoire d'exécution courant. Le `<<-EOT` est une chaîne heredoc indentée : les espaces communs d'indentation sont retirés, ce qui rend le contenu lisible. Si vous modifiez `seed.txt`, le hash change et le plan propose une mise à jour du contenu.

### 2.2.4 Outputs et sensibilité

```hcl
output "manifest_path" {
  value = local_file.manifest.filename
}

output "token" {
  value     = local_sensitive_file.token.content
  sensitive = true
}
```

`output` sert à deux choses : exposer une information à un appelant de module, ou rendre disponible une valeur pour un pipeline. `sensitive = true` masque l'affichage dans le plan et la sortie, mais la valeur reste présente dans l'état et dans le fichier de plan. C'est une propriété d'affichage, pas de chiffrement. Sur OpenTofu, le chiffrement de l'état et du plan (module 3) complète cette protection.

## 2.3 Cycle de vie : init, validate, plan, apply, destroy

Le cycle de base tient en six commandes. Ne les exécutez jamais dans le désordre sans comprendre l'état :

```bash
tofu init
tofu fmt -recursive
tofu validate
tofu plan -out=tfplan
tofu apply tfplan
tofu destroy
```

**Lecture pas à pas** :

- `tofu init` initialise le répertoire `.terraform`, télécharge les providers selon `.terraform.lock.hcl` (ou crée le lock s'il n'existe pas), et initialise le backend. `-upgrade` met à jour les versions autorisées par les contraintes : à utiliser dans une PR dédiée, jamais pendant un incident.
- `tofu fmt -recursive` reformate le HCL ; en CI, `tofu fmt -check -recursive` échoue si un fichier n'est pas formaté (code de sortie non nul).
- `tofu validate` vérifie la syntaxe et la cohérence du schéma (variables, types, attributs) sans appeler l'API cloud. Il ne détecte pas les erreurs d'autorisation ni les règles de politique.
- `tofu plan -out=tfplan` calcule les changements, les rafraîchit éventuellement (`-refresh=true` par défaut) et sauvegarde le plan. `-detailed-exitcode` renvoie `0` si aucun changement, `2` s'il y a des changements, `1` en cas d'erreur : pratique pour le drift detection.
- `tofu apply tfplan` applique exactement le plan sauvegardé. Si l'état a changé entre-temps, l'apply peut refuser ou échouer : c'est une protection, pas un bug. `tofu apply` sans fichier recalcule un plan et demande confirmation ; en CI, `-auto-approve` doit être réservé à des plans maîtrisés.
- `tofu destroy` calcule et applique la destruction de toutes les ressources de l'état. `-target` existe mais peut laisser des ressources orphelines et masquer des dépendances : à réserver à un dépannage encadré.

**Lire un plan** : les symboles sont `+` création, `~` modification en place, `-` destruction, `-/+` remplacement (destruction puis création), `+/-` remplacement avec création d'abord (`create_before_destroy`). Un attribut `(known after apply)` signifie que sa valeur dépendra du provider. Un `(sensitive value)` masque une valeur. Un plan qui affiche `0 to add, 0 to change, 0 to destroy` n'est pas forcément un no-op : vérifiez aussi les data sources et les outputs.

```text
Terraform will perform the following actions:

  # local_file.manifest will be updated in-place
  ~ resource "local_file" "manifest" {
      ~ content = <<~EOT
          - environment=dev
          + environment=prod
        EOT
        id      = "..."
    }

Plan: 0 to add, 1 to change, 0 to destroy.
```

**Lecture de l'exemple** : `~` indique une modification en place ; le diff de `content` montre précisément la ligne modifiée ; l'identifiant reste le même ; aucune ressource n'est détruite. Si le `filename` change, le provider peut proposer un remplacement (`-/+`) selon que l'attribut est immuable : lisez toujours la raison (`forces replacement`) avant d'appliquer.

### 2.3.1 Méta-arguments et cycle de vie

- `depends_on` force une dépendance explicite quand HCL ne peut pas la déduire. À utiliser avec parcimonie : il rend le graphe moins lisible.
- `count` crée N instances adressées par index ; `for_each` crée des instances adressées par clé stable. `for_each` est recommandé pour les ressources nommées (sous-réseaux, rôles, buckets).
- `lifecycle` contrôle `create_before_destroy`, `prevent_destroy`, `ignore_changes` et `replace_triggered_by`. `prevent_destroy` protège une base ou un coffre de destruction accidentelle ; `ignore_changes` doit être justifié (par exemple un champ géré par un autoscaler), sinon il cache un drift.
- `provider` et `alias` permettent plusieurs régions ou comptes. Dans un module enfant, ne déclarez pas la configuration du provider : le root module la passe. Un module réutilisable reste ainsi testable et composable.

### 2.3.2 État, lock file et verrouillage

Deux fichiers différents sont souvent confondus :

| Fichier | Rôle | Contient-il des secrets ? | À versionner ? |
|---|---|---|---|
| `.terraform.lock.hcl` | Verrou des versions et checksums des providers | Non (hashes, versions) | Oui, pour reproduire les versions |
| `terraform.tfstate` | Correspondance ressources réelles, attributs, dépendances | Souvent oui (mots de passe, clés, jetons) | Non, jamais |
| `terraform.tfstate.backup` | Sauvegarde de l'état précédent | Oui | Non, jamais |
| `tfplan` | Plan binaire sauvegardé | Peut contenir des valeurs sensibles | Non, stockage court et protégé |

Le **verrouillage d'état** empêche deux opérations concurrentes d'écrire l'état. Le backend local n'offre pas la coordination distribuée attendue en équipe : deux ingénieurs sur le même répertoire peuvent se marcher dessus. Un backend distant (S3 + verrou, GCS, Azure Blob, Terraform Cloud, etc.) gère un verrou consultable ; `tofu force-unlock <LOCK_ID>` ne s'utilise qu'après avoir vérifié qu'aucun apply n'est en cours, avec l'identifiant affiché par l'erreur. Ne supprimez jamais un fichier de lock à la main pour « débloquer » un pipeline.

> **En production / hedge fund**
> Un état local sur un poste de travail est un point de défaillance et une fuite potentielle. En production, l'état vit dans un backend chiffré, versionné, à accès restreint, avec journalisation des lectures. Les apply passent par une identité dédiée et un pipeline ; aucun ingénieur ne télécharge l'état de production sur son laptop. Le module 4 détaille la chaîne de preuve.

## 2.4 TP 1 — Projet local : cycle complet, drift et état

**Objectif** : créer un projet OpenTofu/Terraform sans cloud payant avec les providers `local` et `random`, manipuler variables, locals, outputs et data source, lire un plan, provoquer un drift simple, puis inspecter l'état et le lock file.

**Prérequis** : `tofu` ou `terraform`, `jq`, un répertoire de travail vide. Durée : 45 à 60 minutes.

### Étape 1 — Créer les fichiers

```bash
mkdir -p tp1-cycle && cd tp1-cycle
printf 'seed-v1\n' > seed.txt
```

Créez `versions.tf` :

```hcl
terraform {
  required_version = ">= 1.6.0"
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}
```

Créez `variables.tf` :

```hcl
variable "env" {
  type = string
  validation {
    condition     = contains(["dev", "staging", "prod"], var.env)
    error_message = "env doit être dev, staging ou prod."
  }
}

variable "service" {
  type = string
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{2,20}$", var.service))
    error_message = "service doit être en minuscules, de 3 à 21 caractères, commençant par une lettre."
  }
}

variable "replicas" {
  type    = number
  default = 1
  validation {
    condition     = var.replicas >= 1 && var.replicas <= 10
    error_message = "replicas doit être compris entre 1 et 10."
  }
}

variable "token_length" {
  type    = number
  default = 24
  validation {
    condition     = var.token_length >= 16 && var.token_length <= 64
    error_message = "token_length doit être compris entre 16 et 64."
  }
}
```

Créez `main.tf` :

```hcl
data "local_file" "seed" {
  filename = "${path.module}/seed.txt"
}

resource "random_pet" "suffix" {
  prefix    = var.env
  length    = 2
  separator = "-"
}

resource "random_password" "token" {
  length  = var.token_length
  special = false
}

locals {
  release_name = "${var.service}-${random_pet.suffix.id}"
  manifest     = <<-EOT
    service=${var.service}
    environment=${var.env}
    replicas=${var.replicas}
    release=${local.release_name}
    seed_sha256=${sha256(data.local_file.seed.content)}
  EOT
}

resource "local_file" "manifest" {
  filename = "${path.module}/generated-${local.release_name}.manifest"
  content  = local.manifest
}

resource "local_sensitive_file" "token" {
  filename = "${path.module}/generated-${local.release_name}.token"
  content  = random_password.token.result
}
```

Créez `outputs.tf` :

```hcl
output "release_name" {
  value = local.release_name
}

output "manifest_path" {
  value = local_file.manifest.filename
}

output "manifest_sha256" {
  value = sha256(local_file.manifest.content)
}

output "token_path" {
  value = local_sensitive_file.token.filename
}

output "token" {
  value     = random_password.token.result
  sensitive = true
}
```

### Étape 2 — Initialiser, valider et planifier

```bash
tofu init
tofu fmt -check -recursive || tofu fmt -recursive
tofu validate
tofu plan -var="env=dev" -var="service=risk-api" -var="replicas=2" -out=tfplan
```

**Résultat attendu** : `init` télécharge `local` et `random` et écrit `.terraform.lock.hcl`. `validate` affiche `Success! The configuration is valid.` Le plan annonce `4 to add, 0 to change, 0 to destroy` : les quatre ressources sont `random_pet.suffix`, `random_password.token`, `local_file.manifest` et `local_sensitive_file.token`. La data source est lue pendant le plan et n'apparaît pas dans le décompte. `token` doit être affiché comme `(sensitive value)` ; le plan doit montrer `seed_sha256` calculé.

Lisez le plan sauvegardé :

```bash
tofu show tfplan
tofu show -json tfplan | jq '{version: .format_version, changes: [.resource_changes[] | {address, actions: .change.actions}]}'
```

**Lecture pas à pas** : `tofu show tfplan` rend le plan lisible sans le recalculer ; `tofu show -json` produit un JSON exploitable par OPA/Conftest ou `jq`. La requête `jq` extrait pour chaque ressource son adresse et ses actions (`["create"]` pour une création). Si `resource_changes` est vide, vérifiez que le fichier `tfplan` correspond bien au dernier plan et qu'il n'est pas corrompu.

### Étape 3 — Appliquer et inspecter

```bash
tofu apply tfplan
ls -la generated-*
cat generated-*.manifest
tofu output
```

**Résultat attendu** : les fichiers `generated-<release>.manifest` et `.token` existent ; le manifeste contient le service, l'environnement, le nombre de réplicas, le nom de release et le hash du seed. `tofu output` affiche `release_name`, `manifest_path`, `manifest_sha256`, `token_path` et `token = <sensitive>`. N'affichez pas le jeton dans un journal partagé.

Inspectez l'état sans imprimer son contenu complet :

```bash
tofu state list
tofu state show local_file.manifest
jq 'keys' terraform.tfstate
ls -la .terraform.lock.hcl terraform.tfstate
```

**Lecture pas à pas** : `state list` montre les adresses gérées ; `state show` affiche attributs et identifiant d'une ressource (attention aux valeurs sensibles) ; `jq 'keys'` montre la structure du JSON d'état sans révéler les valeurs. Le fichier d'état contient le mot de passe généré même s'il est marqué sensible : c'est normal et c'est précisément pourquoi il ne doit jamais être commité. Le `.terraform.lock.hcl` ne contient que versions et hashes : ouvrez-le et vérifiez la présence des providers avec leurs checksums.

### Étape 4 — Modifier, valider et provoquer un drift

Testez d'abord une validation négative :

```bash
tofu plan -var="env=qa" -var="service=risk-api"
```

**Résultat attendu** : échec avec `env doit valoir dev, staging ou prod.` Aucun appel API, aucune ressource touchée.

Modifiez ensuite un paramètre sans changer le service :

```bash
tofu plan -var="env=dev" -var="service=risk-api" -var="replicas=3" -out=tfplan2
tofu apply tfplan2
grep 'replicas=' generated-*.manifest
```

**Résultat attendu** : le plan montre une mise à jour en place du seul `local_file.manifest` (`~`), pas de recréation du `random_pet` ni du mot de passe ; le fichier contient `replicas=3`. C'est l'idempotence et la stabilité des identités : les ressources non affectées ne sont pas recréées.

Provoquez un drift simple :

```bash
printf '\nmanual_drift=true\n' >> generated-*.manifest
tofu plan -var="env=dev" -var="service=risk-api" -var="replicas=3" -detailed-exitcode; echo "exit=$?"
```

**Résultat attendu** : le plan affiche une mise à jour en place (`~`) qui retire la ligne `manual_drift=true` ; `echo $?` vaut `2` (changements présents). `1` indiquerait une erreur. Revenez à l'état désiré :

```bash
tofu apply -var="env=dev" -var="service=risk-api" -var="replicas=3" -auto-approve
tofu plan -var="env=dev" -var="service=risk-api" -var="replicas=3" -detailed-exitcode; echo "exit=$?"
```

**Résultat attendu** : le fichier ne contient plus `manual_drift` ; le dernier `echo $?` vaut `0` (aucun changement). Vous pouvez aussi supprimer le fichier généré : le plan proposera une création (`+`).

### Étape 5 — État, verrouillage et preuve

```bash
tofu state pull | jq 'keys'
tofu providers
tofu plan -lock-timeout=5s -var="env=dev" -var="service=risk-api" -var="replicas=3"
```

**Lecture pas à pas** : `state pull` lit l'état courant (en local, il affiche le JSON ; sur un backend distant, il le télécharge) ; ne redirigez pas cette sortie vers un fichier partagé. `tofu providers` liste les providers et leurs versions. `-lock-timeout=5s` attend jusqu'à 5 secondes l'obtention du verrou avant d'échouer ; avec le backend local, le verrouillage distribué n'est pas équivalent à un backend distant. Pour observer un verrou en conditions réelles, le module 3 configure un backend verrouillé ou un backend local chiffré ; en TP 1, retenez la distinction entre **lock file des providers** et **verrou d'état du backend**.

Test négatif de l'état : tentez de supprimer une ressource de l'état pour voir la conséquence, mais uniquement sur ce lab et sans appliquer :

```bash
tofu state rm local_sensitive_file.token
tofu plan -var="env=dev" -var="service=risk-api" -var="replicas=3" | tail -20
```

**Résultat attendu** : le plan propose de recréer `local_sensitive_file.token` (`+`), car l'état ne le connaît plus, alors que le fichier existe encore. Ne lancez pas l'apply : vous laisseriez un fichier orphelin et un nouvel état. Pour corriger proprement, restaurez l'état depuis la sauvegarde `terraform.tfstate.backup` ou utilisez `tofu import` si la ressource est réimportable.

### Checklist de réussite

- [ ] `tofu init` a créé `.terraform.lock.hcl` et je sais expliquer son rôle.
- [ ] `tofu validate` passe ; une valeur d'environnement invalide est rejetée avec un message clair.
- [ ] Le plan initial crée quatre ressources ; je lis les actions et les valeurs sensibles masquées.
- [ ] `tofu apply tfplan` produit un manifeste dont le hash correspond au seed.
- [ ] La modification de `replicas` met à jour uniquement le fichier, sans recréer le mot de passe.
- [ ] Le drift manuel est détecté (`-detailed-exitcode` = 2) puis corrigé.
- [ ] Je distingue l'état, le plan, le lock file des providers et le verrouillage d'état.
- [ ] Je n'ai affiché ni commité le contenu du jeton ou de l'état complet.

### Nettoyage

```bash
tofu destroy -var="env=dev" -var="service=risk-api" -var="replicas=3" -auto-approve
rm -f tfplan tfplan2 terraform.tfstate terraform.tfstate.backup
rm -rf .terraform generated-* .terraform.lock.hcl
cd .. && rmdir tp1-cycle 2>/dev/null || true
```

**Lecture pas à pas** : `destroy` supprime les ressources gérées (fichiers générés) et tente de nettoyer l'état ; les fichiers `tfplan*` et l'état local sont ensuite supprimés car ils peuvent contenir des valeurs sensibles ; `.terraform` contient les binaires de providers ; `rmdir` ne réussit que si le répertoire est vide, ce qui vérifie que vous n'avez rien laissé.

> **En production / hedge fund**
> En TP, supprimer l'état local est sans conséquence. En production, un état supprimé sans sauvegarde signifie que les ressources existent encore mais ne sont plus gérées : la prochaine création peut échouer ou dupliquer. Sauvegardez, versionnez et testez la restauration de l'état avant d'en avoir besoin.

## 2.5 Quiz

1. Quelles différences majeures distinguez-vous entre OpenTofu et Terraform, et pourquoi ne faut-il pas mélanger les deux binaires sur un pipeline de production ?
2. À quoi servent respectivement `.terraform.lock.hcl` et `terraform.tfstate` ? Lesquels versionnez-vous dans Git ?
3. Un plan affiche `-/+` sur une base de données. Que devez-vous vérifier avant d'appliquer ?
4. Quelle est la différence entre `sensitive = true` et le chiffrement de l'état ? Où la valeur reste-t-elle en clair ?
5. Pourquoi `tofu plan -detailed-exitcode` est-il utile pour la détection de drift, et que signifient les codes 0, 1 et 2 ?

<details><summary>Réponses</summary>

1. Terraform est sous BUSL 1.1 depuis la version 1.6, OpenTofu est un fork MPL 2.0 gouverné par la Linux Foundation ; OpenTofu ajoute notamment le chiffrement natif d'état et de plan et suit sa propre feuille de route. Les providers et le HCL restent largement compatibles, mais les checksums, le format chiffré et certaines options diffèrent. Mélanger les binaires sur le même état ou le même pipeline expose à des états illisibles, des hashes incohérents et des comportements de verrouillage divergents.
2. `.terraform.lock.hcl` verrouille les versions et checksums des providers ; il ne contient pas de secrets et doit être versionné. `terraform.tfstate` mémorise les identifiants réels, attributs et dépendances ; il peut contenir des secrets et ne doit jamais être versionné. Il vit dans un backend chiffré, accès restreint et sauvegardé.
3. `-/+` signifie destruction puis recréation, souvent parce qu'un attribut est immuable ou que l'adresse change. Il faut vérifier l'attribut qui force le remplacement, l'ordre des opérations, l'existence de sauvegardes, l'impact sur les données et les dépendances, et si `create_before_destroy` est pertinent. Pour une base, il faut en général planifier une migration ou un basculement, pas un apply direct.
4. `sensitive = true` masque l'affichage dans le plan et les sorties, mais la valeur reste en clair dans l'état et généralement dans le fichier de plan sur disque. Le chiffrement d'état OpenTofu chiffre le fichier au repos ; il ne protège pas la valeur contre la personne qui exécute la commande avec la clé. En Terraform open source, le chiffrement repose sur le backend et l'accès au stockage.
5. Le code de sortie permet à un job de distinguer « aucun changement » (0), « erreur » (1) et « changements en attente » (2) sans analyser le texte. Un job planifié en lecture seule peut ainsi alerter sur un drift (code 2) ou échouer sur une erreur de configuration (code 1). Attention : un code 2 peut aussi venir d'un changement légitime non encore appliqué ; l'alerte doit être triée avec le contexte.

</details>

# Module 3 — Modules, environnements et state avancé

> **Objectifs**
>
> - Concevoir des modules réutilisables, composables et testables, sans piéger les appelants.
> - Choisir entre environnements par répertoires, workspaces ou stacks, et justifier la frontière de blast radius.
> - Configurer un état distant ou local chiffré, avec versionnement, contrôle d'accès et verrouillage.
> - Épingler providers et modules, migrer des adresses avec `moved`/`import` et écrire des tests `tofu test`/`terraform test`.
> - Réaliser le TP 2 : module réutilisable, environnements dev/prod, état chiffré, tests et preuve de migration.

**Durée** : 5 h · **Prérequis** : module 2, Git, notions de chiffrement et de stockage objet · **TP associé** : TP 2.

## 3.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> Vous devez savoir lire un module HCL simple, lancer `init`, `plan`, `apply` et inspecter un état. Les notions de chiffrement symétrique, de clé KMS et de versionnement d'objet sont utiles ; elles sont rappelées dans le tableau. Vérifiez votre version avec `tofu version` ou `terraform version` : le chiffrement natif d'état est une fonctionnalité OpenTofu, pas Terraform open source.

| Terme | Définition précise | Piège ou confusion fréquente |
|---|---|---|
| **Root module** | Répertoire depuis lequel on exécute `tofu`/`terraform`, avec son propre état et son backend | Croire que chaque sous-répertoire est un root module ; seul celui où l'on exécute la commande l'est |
| **Module enfant** | Répertoire réutilisable appelé par `module "nom" { source = ... }` | Mettre la configuration du provider dans l'enfant, ce qui crée des conflits et des comportements cachés |
| **Interface de module** | Variables d'entrée, sorties, versions de providers requises | Exposer toutes les variables internes au lieu d'une interface minimale et validée |
| **Source de module** | Chemin local, registre, Git (`git::...?ref=...`), archive, OCI selon l'outil | Utiliser une branche mobile (`ref=main`) en production |
| **Workspace** | Instance nommée d'un même root module, avec un état séparé | Le confondre avec un environnement isolé : code, backend et provider sont partagés |
| **Environnement** | Ensemble cohérent de ressources, d'identités, d'états et de contrôles pour un usage donné | Séparer par simple convention de nommage sans séparer comptes, états et rôles |
| **Backend** | Configuration qui stocke et verrouille l'état : local, S3, GCS, Azure, etc. | Croire que le chiffrement du backend suffit à protéger l'état contre un lecteur autorisé du bucket |
| **Chiffrement d'état** | Chiffrement côté client par OpenTofu (AES-GCM avec clé PBKDF2, KMS, OpenBao, etc.) | Perdre la clé ou la passphrase : l'état devient irrécupérable |
| **State key** | Chemin logique de l'état dans le backend (`env/prod/terraform.tfstate`) | Réutiliser la même clé pour dev et prod, ou la modifier sans migration |
| **Provider lock** | `.terraform.lock.hcl` : versions et checksums des providers | Le confondre avec une signature de module ou avec le verrouillage d'état |
| **Module version** | Version sémantique ou tag/commit immuable d'une source de module | Mettre à jour une version dans plusieurs environnements sans plan de rollback |
| **`moved`** | Bloc HCL qui déclare l'ancienne et la nouvelle adresse d'une ressource ou d'un module | Changer l'adresse sans bloc `moved` : destruction et recréation |
| **`import`** | Bloc ou commande qui rattache une ressource existante à une adresse gérée | Importer sans vérifier le schéma, l'état et les attributs réels |
| **Test IaC** | Scénario déclaratif (`*.tftest.hcl`) qui exécute `plan`/`apply` sur des entrées et vérifie des assertions | Tester seulement que « ça compile » sans cas négatif ni valeur attendue |
| **Provider alias** | Configuration secondaire d'un provider (autre région, autre compte) | Oublier de passer l'alias au module, qui utilise le provider par défaut |

**Analogie** : un module est une fonction bien typée : des entrées contrôlées, des sorties documentées, aucune dépendance cachée à l'environnement de l'appelant. Un environnement est une usine complète avec ses accès, ses alarmes et son registre ; un workspace est une armoire dans la même usine, pas une usine séparée. Le backend est le coffre où l'on range le registre, et le chiffrement d'état est la serrure supplémentaire posée sur le coffre : si vous perdez la clé, le registre devient illisible même pour vous.

**Enjeu hedge fund** : les environnements de recherche, de pré-production et de trading n'ont ni les mêmes données, ni les mêmes habilitations, ni le même risque. Un module partagé garantit que les contrôles de base (chiffrement, tags, réseau) sont identiques partout ; des états et des identités séparés garantissent qu'une erreur en recherche ne peut pas détruire la production. Un état chiffré et versionné protège les secrets qu'il contient et permet une restauration après corruption ; un historique de versions de modules permet de répondre à « quelle version du module réseau a produit cette configuration le 12 mars ? ».

## 3.1 Concevoir des modules réutilisables

Un bon module a une **interface étroite** : quelques variables nécessaires, des valeurs par défaut sûres, des validations, des sorties utiles. Il ne configure pas les providers ; il les déclare dans `required_providers` et laisse le root module choisir la région, le compte ou l'alias. Il documente chaque variable, ne stocke pas de secrets en clair et n'a pas d'effets de bord surprenants (une variable `create = false` doit vraiment ne rien créer).

```text
tp2-modules/
├── modules/
│   └── release_bundle/
│       ├── versions.tf
│       ├── variables.tf
│       ├── main.tf
│       ├── outputs.tf
│       └── tests/
│           └── release_bundle.tftest.hcl
└── envs/
    ├── dev/
    │   ├── main.tf
    │   ├── variables.tf
    │   ├── encryption.tf      # OpenTofu uniquement
    │   └── outputs.tf
    └── prod/
        └── ...
```

**Règles de composition** :

1. **Une responsabilité par module** : réseau, identité, stockage, application. Un module « tout-en-un » devient impossible à tester et à faire évoluer sans casser tous les appelants.
2. **Versionner l'interface** : ajouter une variable avec une valeur par défaut compatible est un changement mineur ; renommer ou supprimer une variable est un changement majeur. Utilisez des tags Git immuables (`v1.4.0`) et un changelog.
3. **Passer les providers par le root** : si un module a besoin d'une région spécifique, exposez une variable et utilisez un alias de provider dans le root. Vérifiez que les versions requises sont compatibles avec celles du root (`~>` plutôt qu'une plage trop large).
4. **Tester les invariants** : noms générés, nombre de ressources, contenu des sorties, comportement d'une validation. Un module sans test est un module dont la régression sera découverte en production.
5. **Éviter les secrets dans les sorties** : un module qui retourne un mot de passe en sortie non sensible fuite dans les journaux de pipeline et dans l'état de l'appelant. Marquez `sensitive = true` et préférez une référence à un coffre.

```hcl
# modules/release_bundle/versions.tf
terraform {
  required_version = ">= 1.6.0"
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.5"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}
```

**Lecture pas à pas** : le module déclare les providers qu'il utilise et leurs contraintes, mais ne contient aucun bloc `provider`. Ainsi, un appelant peut utiliser le même module avec un provider configuré vers un autre répertoire local ou une autre région ; les versions restent compatibles avec le lock file du root.

```hcl
# modules/release_bundle/variables.tf
variable "env" {
  type = string
  validation {
    condition     = contains(["dev", "staging", "prod"], var.env)
    error_message = "env doit valoir dev, staging ou prod."
  }
}

variable "service" {
  type = string
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{2,20}$", var.service))
    error_message = "service doit être en minuscules, de 3 à 21 caractères."
  }
}

variable "replicas" {
  type    = number
  default = 1
  validation {
    condition     = var.replicas >= 1 && var.replicas <= 10
    error_message = "replicas doit être compris entre 1 et 10."
  }
}
```

```hcl
# modules/release_bundle/main.tf
resource "random_pet" "suffix" {
  prefix    = var.env
  length    = 2
  separator = "-"
}

resource "random_password" "token" {
  length  = 24
  special = false
}

locals {
  release_name = "${var.service}-${random_pet.suffix.id}"
  manifest     = <<-EOT
    service=${var.service}
    environment=${var.env}
    replicas=${var.replicas}
    release=${local.release_name}
  EOT
}

resource "local_file" "release_manifest" {
  filename = "${path.module}/generated-${local.release_name}.manifest"
  content  = local.manifest
}

resource "local_sensitive_file" "token" {
  filename = "${path.module}/generated-${local.release_name}.token"
  content  = random_password.token.result
}
```

```hcl
# modules/release_bundle/outputs.tf
output "release_name" {
  value = local.release_name
}

output "manifest_path" {
  value = local_file.release_manifest.filename
}

output "manifest_content" {
  value = local_file.release_manifest.content
}

output "token_path" {
  value = local_sensitive_file.token.filename
}
```

**Lecture pas à pas** : `random_pet.suffix` crée un nom lisible et stable tant que ses entrées ne changent pas ; `random_password.token` génère un secret stocké dans l'état ; `local_file.release_manifest` écrit un fichier dont le chemin contient le nom de release ; `local_sensitive_file.token` écrit le secret avec des permissions restreintes par défaut et marque son contenu sensible. Les sorties n'exposent pas le jeton lui-même : `token_path` est un chemin, pas un secret. Le fichier manifeste contient le nombre de réplicas, ce qui permet à un test d'assurer que la variable a bien été propagée.

### 3.1.1 Appeler le module et tester

```hcl
# envs/dev/main.tf
terraform {
  required_version = ">= 1.6.0"
}

variable "service" {
  type    = string
  default = "risk-api"
}

variable "replicas" {
  type    = number
  default = 1
}

module "bundle" {
  source   = "../../modules/release_bundle"
  env      = "dev"
  service  = var.service
  replicas = var.replicas
}

output "dev_release_name" {
  value = module.bundle.release_name
}

output "dev_manifest_path" {
  value = module.bundle.manifest_path
}
```

```hcl
# envs/dev/tests/release_bundle.tftest.hcl
run "nominal" {
  command = apply

  variables {
    service  = "risk-api"
    replicas = 2
  }

  assert {
    condition     = can(regex("^risk-api-", module.bundle.release_name))
    error_message = "Le nom de release doit commencer par le service."
  }

  assert {
    condition     = can(regex("environment=dev", module.bundle.manifest_content))
    error_message = "Le manifeste doit contenir environment=dev."
  }

  assert {
    condition     = can(regex("replicas=2", module.bundle.manifest_content))
    error_message = "Le manifeste doit refléter replicas=2."
  }
}

```

Ce test de l'environnement vérifie le chemin nominal et l'assertion sur le contenu. Le cas négatif de validation (`env = "qa"`) se teste directement dans le module, comme indiqué au TP 2, ou en exposant `env` dans le root si vous voulez le couvrir depuis l'environnement. `command = apply` crée réellement les fichiers dans un état temporaire de test puis les détruit ; vérifiez `tofu test -help` pour les options de votre version.

> **Erreur de débutant**
> Tester un module uniquement avec `command = plan` en assertant sur `random_pet.suffix.id` : la valeur est inconnue pendant le plan, l'assertion échoue ou est ignorée. Utilisez `command = apply` pour les attributs générés, ou testez des propriétés connues au plan. Et nettoyez les fichiers créés par les tests : un test qui laisse des fichiers dans le dépôt pollue les runs suivants.

## 3.2 Environnements : répertoires, workspaces ou stacks

Le choix du pattern d'environnement détermine l'isolation, la lisibilité et le risque d'erreur.

| Critère | Répertoires par env | Workspaces | Stacks / dépôts séparés |
|---|---|---|---|
| Isolation de l'état | Forte : un backend et une clé par répertoire | Moyenne : un état par workspace, même backend | Forte : dépôt, backend et cycle de vie distincts |
| Code | Modules partagés, root par env | Strictement le même root | Souvent des modules versionnés consommés |
| Providers / comptes | Différents par env, explicites | Difficile à différencier sans variables | Différents par stack |
| Risque de cibler le mauvais env | Faible : chemin et répertoire visibles | Élevé : oubli de `workspace select` | Faible |
| Duplication | Quelques fichiers de root | Aucune | Plus de dépôts à coordonner |
| Adapté à | dev/staging/prod, conformité, séparation forte | copies éphémères, tenants, prévisualisations | très grande organisation, équipes autonomes |

Les **workspaces** sont pratiques pour des environnements jetables ou des copies d'un même ensemble (prévisualisation de branche, tenant identique), pas pour séparer la production d'un fonds. Un workspace ne change ni le backend physique ni les droits IAM : tous les états sont dans le même bucket et accessibles avec le même rôle si vous ne séparez pas les identités. De plus, la variable `terraform.workspace` crée des comportements cachés : le même code se comporte différemment selon le workspace courant, ce qui complique la revue et les tests.

```bash
# Commandes de manipulation des workspaces (à titre de comparaison)
tofu workspace list
tofu workspace new staging
tofu workspace select dev
tofu workspace show
```

**Lecture pas à pas** : `workspace list` affiche les workspaces avec un astérisque sur le courant ; `new` crée un état vide ; `select` change le workspace actif pour toutes les commandes suivantes du répertoire ; `show` affiche le nom courant. En backend S3, les états sont stockés sous un préfixe `env:/<workspace>/...` selon la configuration ; en local, sous `terraform.tfstate.d/<workspace>/`. Le danger est qu'un `select` oublié fasse planifier la production dans le workspace de dev.

Recommandation pour un hedge fund : **un répertoire (ou un dépôt) par environnement critique**, avec un compte/abonnement/projet distinct pour la production, un backend distinct, un rôle d'exécution distinct et une approbation distincte. Les modules sont partagés et versionnés ; les fichiers de root sont minces et explicites. La promotion se fait par version de module et artifacts, pas par copie manuelle.

## 3.3 État avancé : backend distant, verrouillage et chiffrement

L'état est un actif critique. Il doit être :

- **chiffré au repos** : SSE-KMS côté backend, plus chiffrement client OpenTofu si votre menace inclut la lecture du bucket ou du fichier ;
- **versionné** : versioning d'objet avec rétention, ou sauvegardes régulières testées ;
- **verrouillé** : un seul écrivain à la fois ;
- **cloisonné** : une clé d'état par environnement et par domaine de blast radius ;
- **accessible au moindre privilège** : lecture seule pour les jobs de plan et de drift, écriture uniquement pour le job d'apply, journalisation des accès.

### 3.3.1 Backend distant S3 avec verrouillage

```hcl
terraform {
  backend "s3" {
    bucket         = "hf-tfstate-prod-euwest3"
    key            = "platform/prod/terraform.tfstate"
    region         = "eu-west-3"
    encrypt        = true
    kms_key_id     = "arn:aws:kms:eu-west-3:111122223333:key/00000000-0000-0000-0000-000000000000"
    dynamodb_table = "hf-tfstate-locks"
  }
}
```

**Lecture pas à pas** : `bucket` et `key` désignent l'emplacement de l'état ; `region` doit correspondre à la région du bucket et de la clé KMS ; `encrypt = true` active le chiffrement côté serveur avec la clé KMS indiquée ; `dynamodb_table` désigne la table de verrouillage (clé de hachage `LockID` de type chaîne). Selon les versions, Terraform 1.10 et ultérieures peuvent utiliser `use_lockfile = true` pour un verrouillage natif S3 sans DynamoDB, et OpenTofu propose ses propres évolutions : vérifiez `terraform version`/`tofu version` et la documentation avant de supprimer DynamoDB. Ne copiez jamais cette configuration avec des noms de bucket réels dans un dépôt public ; utilisez des variables ou une configuration partielle (`-backend-config`) et des identités OIDC.

Bonnes pratiques du bucket : bloquer l'accès public, versionner les objets, activer la journalisation des accès (CloudTrail data events ou logs de bucket), restreindre la politique aux rôles de plan/apply, isoler la clé KMS par environnement, activer la suppression MFA si disponible, alerter sur toute lecture inhabituelle. Pour un plan de drift en lecture seule, accordez `s3:GetObject` et `s3:ListBucket` sans `PutObject`.

### 3.3.2 Chiffrement d'état OpenTofu

OpenTofu chiffre l'état et le plan côté client. Exemple avec une passphrase dérivée par PBKDF2 et AES-GCM :

```hcl
# envs/dev/encryption.tf (OpenTofu uniquement)
variable "state_passphrase" {
  type      = string
  sensitive = true
}

terraform {
  encryption {
    key_provider "pbkdf2" "state_key" {
      passphrase = var.state_passphrase
    }

    method "aes_gcm" "state_cipher" {
      keys = key_provider.pbkdf2.state_key
    }

    state {
      method   = method.aes_gcm.state_cipher
      enforced = true
    }

    plan {
      method   = method.aes_gcm.state_cipher
      enforced = true
    }
  }
}
```

**Lecture pas à pas** : `key_provider "pbkdf2"` dérive une clé à partir d'une phrase (minimum 16 caractères, itérations par défaut élevées ; ne mettez pas la phrase dans un `.tfvars` commité) ; `method "aes_gcm"` utilise cette clé ; `state.method` et `plan.method` l'appliquent respectivement à l'état et aux fichiers de plan ; `enforced = true` refuse d'écrire en clair si la configuration de chiffrement manque. Fournissez la phrase par argument ou variable d'environnement, jamais dans le dépôt :

```bash
export TF_VAR_state_passphrase="$(openssl rand -base64 48)"
tofu init && tofu apply -auto-approve
grep -R "risk-api" terraform.tfstate || echo "aucune valeur en clair dans l'état"
```

**Lecture pas à pas** : `openssl rand -base64 48` génère une phrase aléatoire pour le lab ; dans un vrai environnement, la phrase ou la clé vit dans un KMS/coffre et est injectée par le pipeline. Après apply, l'état ne doit plus contenir les valeurs lisibles en clair ; `grep` doit ne rien trouver. Pour un état existant non chiffré, OpenTofu refuse de le lire : configurez d'abord un `method "unencrypted" "migrate" {}` et un `fallback` vers cette méthode dans `state`, appliquez pour migrer, puis retirez le fallback et passez à `enforced = true`. Sauvegardez l'état et testez la restauration avant toute migration.

> **En production / hedge fund**
> Le chiffrement client protège contre la fuite du fichier ou du bucket, mais pas contre la personne qui exécute `tofu` avec la clé, ni contre un rejeu d'un ancien état. Utilisez une clé KMS dédiée par état (ou une clé par environnement), activez la rotation, restreignez l'usage de la clé aux rôles de pipeline, et gardez l'apply sur un runner contrôlé plutôt que sur les postes. Perdre la clé ou la passphrase rend l'état irrécupérable : documentez la procédure de récupération et testez-la.

### 3.3.3 Versions, lock et migration des adresses

Épinglez les providers avec des contraintes compatibles (`~> 5.0` accepte 5.x mais pas 6.0), commitez `.terraform.lock.hcl` et vérifiez les checksums des plateformes utilisées. Pour les modules distants, préférez un tag immuable ou un commit :

```hcl
module "network" {
  source = "git::https://git.example.com/platform/terraform-modules.git//network?ref=v2.3.1"
}
```

Un module local n'accepte pas de `version` ; sa version est celle du dépôt. Un module de registre accepte `version = "~> 2.3"`. Évitez `ref=main` en production : le contenu peut changer sans changement de code chez l'appelant.

Lorsque vous renommez une ressource ou déplacez un module, déclarez la migration **dans le même changement** que le renommage :

```hcl
moved {
  from = local_file.release_manifest
  to   = local_file.manifest_v2
}
```

**Lecture pas à pas** : le bloc `moved` ne crée rien ; il indique à l'outil que l'ancienne adresse correspond à la nouvelle. Le plan doit montrer zéro destruction/création pour cette ressource (au plus une mise à jour si d'autres attributs changent). Testez toujours le plan avant d'appliquer ; un `moved` mal adressé laisse l'ancienne ressource dans l'état et crée un doublon. Pour rattacher une ressource existante, utilisez un bloc `import` (supporté par le provider concerné) ou `tofu import <adresse> <id>` :

```hcl
# Modèle cloud, non exécuté dans le lab local
import {
  to = aws_s3_bucket.audit
  id = "hf-audit-logs-prod"
}
```

Après un import, vérifiez le plan : les attributs non représentables dans le code peuvent proposer des modifications que vous devez relire.

## 3.4 TP 2 — Modules, environnements, état chiffré et tests

**Objectif** : construire un module `release_bundle`, deux environnements `dev` et `prod` avec états séparés, chiffrer l'état OpenTofu en local (ou configurer un backend distant verrouillé en variante), tester le module et démontrer une migration `moved`.

**Prérequis** : `tofu` 1.7+ pour le chiffrement d'état, `jq`. Avec Terraform, le chiffrement natif n'existe pas : réalisez le TP avec un backend local et ajoutez la configuration S3 commentée comme modèle pour un compte de lab ; ne stockez aucun secret réel dans un état local non chiffré.

### Étape 1 — Créer l'arborescence et le module

```bash
mkdir -p tp2-modules/modules/release_bundle/tests \
         tp2-modules/envs/dev \
         tp2-modules/envs/prod
cd tp2-modules
```

Reprenez `versions.tf`, `variables.tf`, `main.tf` et `outputs.tf` du module présentés en 3.1, en veillant à ce que `main.tf` utilise `local_file "release_manifest"`. Créez un test dans le module :

```hcl
# modules/release_bundle/tests/release_bundle.tftest.hcl
run "manifest_content" {
  command = apply

  variables {
    env      = "dev"
    service  = "risk-api"
    replicas = 2
  }

  assert {
    condition     = can(regex("environment=dev", local_file.release_manifest.content))
    error_message = "Le manifeste doit contenir environment=dev."
  }

  assert {
    condition     = can(regex("replicas=2", local_file.release_manifest.content))
    error_message = "Le manifeste doit refléter replicas=2."
  }
}

run "env_invalide" {
  command = plan

  variables {
    env      = "qa"
    service  = "risk-api"
    replicas = 1
  }

  expect_failures = [var.env]
}
```

Initialisez et lancez le test du module :

```bash
cd modules/release_bundle
tofu init
tofu test -verbose
cd ../..
```

**Résultat attendu** : les deux scénarios passent ; le premier crée temporairement les fichiers puis les détruit, le second vérifie que la validation de `env` rejette `qa`. Avec Terraform, utilisez `terraform test -verbose` (vérifiez que `expect_failures` est supporté par votre version ; sinon, testez la validation manuellement). Si le test laisse des fichiers `generated-*` dans le module, supprimez-les et vérifiez pourquoi le destroy du test n'a pas eu lieu.

### Étape 2 — Créer les environnements et chiffrer l'état

Créez `envs/dev/main.tf` et `envs/prod/main.tf` sur le modèle de 3.1, en changeant `env = "dev"` / `env = "prod"`, les noms de sorties et éventuellement les valeurs par défaut. Créez `envs/dev/encryption.tf` et `envs/prod/encryption.tf` avec le bloc de chiffrement OpenTofu de 3.3.2. Pour Terraform, omettez `encryption.tf` et créez un commentaire avec le backend S3 de 3.3.1 comme modèle.

```bash
cd envs/dev
export TF_VAR_state_passphrase="$(openssl rand -base64 48)"
tofu init
tofu validate
tofu plan -out=tfplan
tofu apply tfplan
```

**Résultat attendu** : le plan crée les ressources du module (`random_pet`, `random_password`, `local_file`, `local_sensitive_file`) ; l'état et le plan sont chiffrés. Vérifiez sans afficher de secret :

```bash
grep -c "risk-api" terraform.tfstate || true
head -c 80 terraform.tfstate; echo
tofu show tfplan | head -30
```

**Lecture pas à pas** : si le chiffrement fonctionne, `grep` ne trouve pas `risk-api` dans l'état et le début du fichier montre une structure chiffrée (souvent `encrypted_data`), pas les attributs en clair. `tofu show tfplan` fonctionne parce que la passphrase est disponible dans l'environnement ; sans elle, la lecture du plan ou de l'état échoue, ce qui est le comportement attendu. Testez le cas négatif :

```bash
TF_VAR_state_passphrase="mauvaise-phrase-de-lab" tofu plan
```

**Résultat attendu** : échec de déchiffrement, aucune ressource modifiée. Ne perdez pas la passphrase du lab avant d'avoir détruit l'état ; sinon, supprimez le répertoire d'état uniquement après avoir compris que les fichiers générés restent sur disque.

Créez maintenant l'environnement `prod` dans un répertoire séparé, avec sa propre passphrase et son propre état :

```bash
cd ../prod
export TF_VAR_state_passphrase="$(openssl rand -base64 48)"
tofu init
tofu apply -auto-approve
cd ../..
```

**Résultat attendu** : deux répertoires avec deux états distincts ; les noms de release diffèrent ; aucune ressource partagée entre les deux états. Vérifiez que les sorties de `dev` ne sont pas accessibles depuis `prod` et que les fichiers `generated-*` ne se mélangent pas.

### Étape 3 — Migration `moved` et lecture du plan

Dans le module, renommez `local_file "release_manifest"` en `local_file "manifest_v2"` et mettez à jour toutes les références (`outputs.tf` et `main.tf`). Ajoutez le bloc de migration dans `modules/release_bundle/migration.tf` :

```hcl
moved {
  from = local_file.release_manifest
  to   = local_file.manifest_v2
}
```

Replanifiez `dev` :

```bash
cd envs/dev
tofu init
tofu plan -out=tfplan
tofu show -json tfplan | jq '.resource_changes'
```

**Résultat attendu** : aucune destruction ni création pour le fichier renommé ; les adresses des autres ressources sont inchangées. Si le plan montre `-/+` ou `destroy` sur le fichier, le bloc `moved` est mal placé ou mal orthographié : corrigez avant d'appliquer. Appliquez, puis vérifiez :

```bash
tofu apply tfplan
tofu state list
cd ../..
```

**Lecture pas à pas** : après migration, `tofu state list` affiche `module.bundle.local_file.manifest_v2` et ne montre plus l'ancienne adresse. Conservez le bloc `moved` dans le code tant que des états (dev, prod, autres workspaces) n'ont pas tous été migrés ; vous pourrez le supprimer ensuite après vérification.

### Étape 4 — Versions et preuve

```bash
cd envs/dev
tofu providers
cat .terraform.lock.hcl
tofu providers lock -platform=linux_amd64 -platform=darwin_arm64
```

**Lecture pas à pas** : `tofu providers` montre les providers installés et les contraintes ; `.terraform.lock.hcl` contient les versions et les hashes ; `providers lock` ajoute les checksums des plateformes demandées sans mettre à jour les versions si le lock existe déjà. En CI, commitez ce fichier et utilisez `init -lockfile=readonly` pour refuser toute modification silencieuse du lock (vérifiez le nom exact de l'option avec `tofu init -help`).

### Checklist de réussite

- [ ] Le module expose une interface minimale et ne configure pas de provider.
- [ ] Les tests `tofu test`/`terraform test` passent, y compris un cas négatif de validation.
- [ ] `dev` et `prod` ont des répertoires, des états, des passphrases et des sorties distincts.
- [ ] L'état ne contient pas la chaîne `risk-api` en clair lorsque le chiffrement est activé.
- [ ] Une mauvaise passphrase empêche la lecture de l'état et du plan.
- [ ] Le renommage de ressource est migré avec `moved` sans destruction.
- [ ] `.terraform.lock.hcl` est versionné et les providers sont épinglés.

### Nettoyage

```bash
cd envs/dev && tofu destroy -auto-approve && cd ../prod && tofu destroy -auto-approve && cd ../..
rm -rf envs/dev/.terraform envs/dev/terraform.tfstate* envs/dev/tfplan \
       envs/prod/.terraform envs/prod/terraform.tfstate* \
       modules/release_bundle/.terraform modules/release_bundle/generated-*
```

**Lecture pas à pas** : dans chaque environnement, `destroy` supprime les fichiers générés gérés par l'état ; la suppression manuelle des `.terraform` et états nettoie les résidus de lab. Si vous avez utilisé un backend distant, utilisez plutôt la suppression versionnée du bucket de lab et vérifiez qu'aucun verrou DynamoDB ne reste.

## 3.5 Quiz

1. Pourquoi un module enfant ne doit-il pas contenir de bloc `provider` ? Comment gérer deux régions pour un même module ?
2. Un collègue propose un workspace par environnement pour séparer dev et prod. Quels risques identifiez-vous et quelle alternative recommandez-vous ?
3. Quelles sont les différences entre chiffrement du backend (SSE-KMS) et chiffrement client OpenTofu ? Que se passe-t-il si la clé est perdue ?
4. Que fait exactement un bloc `moved` et pourquoi faut-il le conserver après le premier apply ?
5. Pourquoi commiter `.terraform.lock.hcl` et à quoi sert `providers lock -platform=...` ?

<details><summary>Réponses</summary>

1. Parce que la configuration d'un provider dans un module enfant impose un choix à l'appelant, complique la composition et peut créer des conflits ou des ressources dans le mauvais compte/région. Le root module déclare les providers, y compris des alias (`provider "aws" { alias = "eu" ... }`), et les passe au module via le mécanisme de providers hérité ou des variables/alias appropriés. Le module se contente de déclarer ses `required_providers`.
2. Les workspaces partagent le même code, le même backend physique et souvent les mêmes droits IAM ; un `workspace select` oublié peut cibler la production. Les variables `terraform.workspace` rendent le comportement dépendant d'un état caché, difficile à relire. Pour dev/prod, préférez des répertoires (ou dépôts) séparés avec backends, comptes, rôles et approbations distincts. Les workspaces restent utiles pour des copies éphémères ou des tenants identiques.
3. SSE-KMS chiffre le fichier dans le stockage (bucket) et protège contre la fuite du support, mais un lecteur autorisé du bucket qui a aussi accès à la clé KMS peut lire l'état ; le chiffrement client OpenTofu chiffre avant écriture, donc même le stockage voit des données chiffrées et la clé est nécessaire côté client. En cas de perte de la clé/passphrase, l'état chiffré côté client est irrécupérable ; pour SSE-KMS, la perte de la clé KMS rend aussi les objets illisibles sauf sauvegarde de clé ou récupération prévue. Dans les deux cas, sauvegardez clés et états et testez la restauration.
4. `moved` indique la correspondance entre une ancienne adresse d'état et une nouvelle adresse sans créer ni détruire de ressource. Il faut le conserver tant que tous les états concernés (environnements, workspaces, branches de travail) n'ont pas été migrés ; sinon, un état plus ancien verrait l'ancienne adresse disparaître du code et proposerait une destruction ou une recréation.
5. Le lock file fige les versions et checksums des providers pour que le même code télécharge les mêmes binaires sur tous les postes et en CI, et détecte une substitution ou une dérive de provider. `providers lock -platform=...` ajoute les hashes pour les plateformes cibles (par exemple Linux CI et macOS des développeurs) afin que le lock soit valable sur toutes les machines sans recalculer ni télécharger des providers inattendus.

</details>

# Module 4 — Sécuriser la chaîne IaC

> **Objectifs**
>
> - Modéliser les menaces d'une chaîne IaC : dépôt, CI, identités, état, plan, providers et modules.
> - Protéger l'état et les secrets, et éviter que des valeurs sensibles fuient dans Git, les logs ou les artifacts.
> - Remplacer les clés statiques par OIDC et des sessions courtes, avec des rôles distincts pour plan, apply et drift.
> - Séparer plan et apply, approuver l'artifact exact, analyser le plan et détecter la dérive.
> - Réaliser le TP 3 : pipeline local avec plan chiffré, approval lié au hash, drift et journal d'audit.

**Durée** : 5 h · **Prérequis** : modules 2 et 3, notions IAM, Git et CI · **TP associé** : TP 3.

## 4.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> Vous savez écrire un module, chiffrer un état OpenTofu et lire un plan. Les notions de rôle IAM, de fédération OIDC, de signature d'artifact et de journal d'audit sont supposées connues au niveau conceptuel ; les mécanismes sont détaillés ici. Les exemples cloud sont des modèles : le TP 3 s'exécute localement, sans compte cloud.

| Terme | Définition précise | Piège ou confusion fréquente |
|---|---|---|
| **Surface d'attaque IaC** | Ensemble des composants qui peuvent modifier l'infrastructure : dépôt, CI, runners, identités, état, providers, modules | Ne regarder que le code Terraform et ignorer le pipeline et l'état |
| **Secret** | Valeur dont la divulgation compromet un actif : clé, mot de passe, jeton, certificat privé | Croire que `sensitive = true` chiffre la valeur ; il masque seulement l'affichage |
| **État** | Snapshot des ressources gérées, souvent riche en attributs et parfois en secrets | Le stocker dans un dépôt Git ou un bucket public « pour le debug » |
| **Plan artifact** | Fichier binaire produit par `plan -out`, contenant les actions et parfois des valeurs sensibles | Le partager comme log de build ou le laisser accessible à tous les jobs |
| **OIDC** | Fédération d'identité où le CI présente un jeton signé pour obtenir des identifiants cloud temporaires | Utiliser une clé d'accès longue durée stockée dans les secrets du dépôt |
| **Trust policy** | Politique qui autorise un émetteur OIDC à assumer un rôle selon des claims (`sub`, `aud`) | Mettre un wildcard sur tous les dépôts ou toutes les branches |
| **Plan/apply séparés** | Le plan s'exécute dans un job sans droit d'écriture, l'apply consomme un plan approuvé dans un autre job | Replanifier pendant l'apply, ce qui annule la valeur de l'approbation |
| **Approval** | Décision humaine tracée qui autorise un changement précis | Approuver une branche ou un run sans lier la décision au hash du plan |
| **Drift** | Écart entre l'état/code et la réalité des ressources | Corriger le drift à la main sans mettre à jour le code ou l'état |
| **Analyse de plan** | Exécution de politiques sur le plan JSON avant apply | Analyser le code HCL seul, sans voir les valeurs effectives |
| **Supply chain** | Chaîne des providers, modules, images de CI et actions utilisées | Utiliser un provider ou une action non épinglée, ou un module communautaire sans revue |
| **Audit trail** | Ensemble des preuves : commits, approbations, plans, logs, identités, résultats de politiques | Journaliser le contenu des secrets dans les logs d'audit |

**Analogie** : la chaîne IaC est une salle des marchés. Le dépôt est le registre des ordres, la CI est le trader, l'état est le portefeuille, et les rôles cloud sont les limites de position. Si tout le monde partage le même badge et la même clé, une erreur ou une compromission peut passer de la recherche à l'exécution sans barrière. OIDC remet un badge nominatif à durée courte ; la séparation plan/apply impose une double validation ; le chiffrement de l'état et des plans protège le portefeuille même si le local est compromis.

**Enjeu hedge fund** : une fuite d'état peut exposer des chaînes de connexion, des adresses internes et des secrets de trading ; une identité CI trop large peut créer ou supprimer des ressources de production ; un plan non revu peut ouvrir un bucket ou désactiver un contrôle. Les régulateurs et référentiels (DORA pour la résilience opérationnelle, NIS2 pour la sécurité des réseaux et systèmes, CRA pour la cybersécurité des produits, CIS et NIST pour les contrôles) convergent vers des exigences traçables : moindre privilège, séparation des tâches, gestion des secrets, journalisation et capacité de reconstruction. La chaîne IaC doit fournir ces preuves par construction, pas par une capture d'écran.

## 4.1 Modèle de menace et principes de conception

Commençons par les scénarios réalistes, puis associons des contrôles concrets.

| Menace | Exemple | Contrôles prioritaires |
|---|---|---|
| **Contributeur compromis** | Un compte développeur pousse un changement qui ouvre un security group | Revue obligatoire, CODEOWNERS sur politiques et modules, protection de branche, plan commenté dans la PR |
| **PR malveillante** | Une PR modifie le workflow CI pour exfiltrer un secret | Revue des workflows, permissions minimales par job, environnements protégés, actions épinglées par SHA |
| **Runner compromis** | Un job exécute du code arbitraire depuis une PR et lit l'état | Pas de secrets sur les jobs de PR non approuvés, runners isolés, OIDC à audience et sujet restreints, lecture seule |
| **Clé statique volée** | Une clé AWS dans un secret de dépôt est exfiltrée | OIDC, suppression des clés longue durée, rotation, détection d'usage anormal |
| **État exfiltré** | Un bucket d'état mal configuré est lisible publiquement | Chiffrement client OpenTofu ou SSE-KMS, politique de bucket stricte, accès journalisé, détection |
| **Plan altéré** | Un attaquant remplace le plan stocké avant l'apply | Hash du plan, artifact restreint, signature/attestation, apply dans un environnement protégé |
| **Dérive silencieuse** | Quelqu'un modifie une règle manuellement dans la console | Plan de drift planifié, alerte, rapprochement avec les tickets de changement |
| **Supply chain** | Un module ou un provider malveillant exfiltre des données | Épinglage par version/tag/commit, lock file, miroir interne, revue et signature |
| **Bypass de politique** | Le pipeline applique sans exécuter les contrôles | Politique exécutée dans un job obligatoire, échec bloquant, séparation des rôles, audit |

Les principes de conception qui en découlent :

1. **Moindre privilège par étape** : le job de plan lit l'état et les ressources ; il n'a pas besoin de créer ou supprimer. Le job d'apply écrit, mais seulement dans le périmètre de l'environnement. Le job de drift est strictement lecture seule.
2. **Identités éphémères** : pas de clé d'accès longue durée dans les secrets du dépôt. Le CI obtient un jeton OIDC de courte durée, échangé contre des identifiants temporaires.
3. **Séparation des devoirs** : celui qui propose un changement ne devrait pas être la seule approbation d'un changement de production ; le job qui planifie n'est pas celui qui applique sans contrôle.
4. **Artefact immuable et approuvé** : ce qui est approuvé est exactement ce qui est appliqué. Le hash du plan, voire une signature, relie la revue à l'action.
5. **Défense en profondeur** : revue humaine, politique automatisée, contrôle cloud (SCP, IAM, Azure Policy, organisation), journalisation et détection. Aucun contrôle unique n'est suffisant.
6. **Traçabilité sans secret** : chaque changement est associé à un commit, un ticket, un plan, un approbateur et une identité ; aucun de ces journaux ne contient de secret.

> **Erreur de débutant**
> Mettre `sensitive = true` sur une variable ou une sortie et croire que le secret est protégé. Le marquage masque l'affichage dans la console et dans certains rendus, mais la valeur reste dans l'état, dans le plan et parfois dans le JSON de plan. Sans chiffrement de l'état et protection des artifacts, le secret fuit toujours.

## 4.2 Secrets et état : ce qui fuit, où et comment

### 4.2.1 Cycle de vie d'un secret dans IaC

Un secret entre dans la chaîne par une variable, un fichier `.tfvars`, un data source, un coffre ou une sortie de ressource. Il peut atterrir dans :

- le **fichier d'état** (attributs de ressources, valeurs de `random_password`, résultats de data sources) ;
- le **plan** binaire et le **JSON de plan** ;
- les **logs** de `plan`/`apply`, notamment en niveau debug ou dans les erreurs de provider ;
- les **artifacts de CI** (plan, rapports, couverture, fichiers temporaires) ;
- le **dépôt Git** (`.tfvars`, fichiers de test, exemples, historique).

La bonne pratique est de **ne pas faire entrer le secret dans l'état** quand c'est possible : références à un coffre, ressources éphémères quand la version les supporte (vérifiez `ephemeral` dans OpenTofu/Terraform et la compatibilité des providers), identités gérées par le cloud, ou génération côté plateforme. Quand le secret doit être géré par IaC, chiffrez l'état, restreignez les lectures et prévoyez la rotation.

```hcl
variable "db_password" {
  type      = string
  sensitive = true
}

output "db_password" {
  value     = var.db_password
  sensitive = true
}

resource "local_sensitive_file" "secret" {
  filename        = "${path.module}/generated-secret.txt"
  content         = var.db_password
  file_permission = "0600"
}
```

**Lecture pas à pas** : la variable et la sortie sont marquées sensibles, ce qui réduit l'exposition dans les sorties console ; `local_sensitive_file` restreint les permissions du fichier. En revanche, la valeur est toujours dans l'état si elle est utilisée par une ressource, et le fichier lui-même doit être protégé. Ne commitez jamais `generated-secret.txt`, ne l'affichez pas dans un job, et ajoutez-le au `.gitignore`. Pour un vrai secret de production, préférez une référence à un coffre ou une ressource éphémère : la valeur n'est alors pas persistée dans l'état.

### 4.2.2 Chiffrer l'état et les plans

Pour OpenTofu, reprenez le bloc `encryption` du module 3 et ajoutez `plan` avec `enforced = true`. La clé doit venir d'un KMS ou d'un coffre dans un environnement réel, pas d'un `.tfvars` commité. Avec Terraform, le chiffrement natif de l'état n'existe pas : utilisez un backend chiffré côté serveur (S3 SSE-KMS, GCS CMEK, Azure), des identités et politiques strictes, et traitez le plan comme un secret d'artefact (stockage chiffré, rétention courte, accès restreint). Ne comparez pas les deux outils sur ce point sans vérifier votre version : les fonctionnalités évoluent.

Protégez aussi les **sauvegardes et versions** de l'état : un ancien état peut contenir un secret qui a depuis été retiré du code. La rotation du secret ne suffit pas si l'ancien état reste lisible. Définissez une durée de rétention, un accès en lecture audité, et un processus de purge ou de re-chiffrement.

> **En production / hedge fund**
> Interdisez les secrets en clair dans les `.tfvars`, les variables de workflow non protégées et les sorties de module. Scannez le dépôt et l'historique avec un outil comme gitleaks ou trufflehog, mais considérez le scan comme une détection, pas comme une garantie : un secret poussé une fois est compromis et doit être tourné. Stockez les secrets dans un coffre avec journalisation et rotation, et donnez au runner un accès en lecture seule au secret nécessaire au job, pas à tous les secrets de la plateforme.

## 4.3 OIDC en CI : identités courtes et rôles séparés

### 4.3.1 Mécanisme OIDC de bout en bout

```text
GitHub Actions (ou GitLab CI, Azure DevOps)
   │  jeton signé, courte durée, claims: iss, aud, sub, ref, environment
   ▼
Provider OIDC (token.actions.githubusercontent.com)
   │  STS AssumeRoleWithWebIdentity (AWS) / Workload Identity (GCP) / Federated Credential (Azure)
   ▼
Rôle plan (lecture) ou rôle apply (écriture limitée à l'environnement)
   │  identifiants temporaires, session courte, journalisés
   ▼
tofu plan / tofu apply / drift
```

**Lecture pas à pas** : le job demande un jeton OIDC au fournisseur de CI (`id-token: write` dans GitHub Actions). Le cloud vérifie la signature, l'émetteur, l'audience et le sujet (`sub`) contre la trust policy, puis délivre des identifiants temporaires pour le rôle. Le jeton GitHub Actions a une durée de vie très courte (de l'ordre de cinq minutes : `exp - iat` vaut 300 secondes) ; la session STS qui en découle doit être configurée pour la durée minimale nécessaire (souvent 15 à 60 minutes pour un plan, davantage seulement si un apply long l'exige, dans la limite du service). Vérifiez ces valeurs dans votre environnement : elles peuvent évoluer.

La confiance doit être **étroite** :

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Federated": "arn:aws:iam::111122223333:oidc-provider/token.actions.githubusercontent.com"
      },
      "Action": "sts:AssumeRoleWithWebIdentity",
      "Condition": {
        "StringEquals": {
          "token.actions.githubusercontent.com:aud": "sts.amazonaws.com"
        },
        "StringLike": {
          "token.actions.githubusercontent.com:sub": "repo:acme-hedge/platform-iac:environment:iac-plan"
        }
      }
    }
  ]
}
```

**Lecture pas à pas** : `Principal.Federated` désigne le provider OIDC du compte ; `Action` autorise uniquement l'échange de jeton web ; `aud` restreint l'audience à STS ; `sub` limite les dépôts et, ici, l'environnement GitHub `iac-plan`. Utilisez deux rôles distincts : `gh-iac-plan` avec des permissions de lecture (état, ressources, quelques `Describe*`) et `gh-iac-apply` avec les permissions d'écriture limitées par service et par environnement. Pour le rôle apply, le `sub` doit cibler l'environnement protégé `iac-prod` et une branche ou un tag autorisé. Évitez `repo:acme-hedge/*` et les conditions qui acceptent n'importe quelle branche ou pull request. Pour les dépôts récents, GitHub peut utilisé des claims de sujet immuables incluant des identifiants de dépôt : inspectez le jeton réel ou la documentation avant d'écrire la condition, ne recopiez pas un format trouvé en ligne.

### 4.3.2 Workflow modèle et permissions minimales

```yaml
name: iac-delivery

on:
  pull_request:
  workflow_dispatch:

permissions:
  contents: read
  id-token: write

jobs:
  plan:
    runs-on: ubuntu-latest
    environment: iac-plan
    steps:
      - uses: actions/checkout@v4
      - uses: opentofu/setup-opentofu@v1
      - uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: arn:aws:iam::111122223333:role/gh-iac-plan
          role-session-name: gh-plan-${{ github.run_id }}
          aws-region: eu-west-3
      - run: ./scripts/plan.sh
      - uses: actions/upload-artifact@v4
        with:
          name: tfplan
          path: artifacts/
          retention-days: 1

  apply:
    needs: plan
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    environment: iac-prod
    steps:
      - uses: actions/checkout@v4
      - uses: opentofu/setup-opentofu@v1
      - uses: aws-actions/configure-aws-credentials@v4
        with:
          role-to-assume: arn:aws:iam::111122223333:role/gh-iac-apply
          role-session-name: gh-apply-${{ github.run_id }}
          aws-region: eu-west-3
      - uses: actions/download-artifact@v4
        with:
          name: tfplan
          path: artifacts/
      - run: ./scripts/apply.sh
```

**Lecture pas à pas** : le workflow déclare `id-token: write` au niveau global, mais en production limitez-le au seul job qui en a besoin ; `permissions: contents: read` réduit le jeton GitHub. Le job `plan` cible l'environnement `iac-plan` et assume le rôle de lecture ; le job `apply` dépend du plan, cible l'environnement protégé `iac-prod` (qui peut exiger une revue manuelle) et assume le rôle d'écriture. L'artifact est téléchargé dans un job séparé : c'est le même fichier, sous réserve que personne ne l'ait remplacé ; d'où le hash et, idéalement, une attestation de provenance. Épinglez les actions par SHA en production (`actions/checkout@<sha>`) et vérifiez les mises à jour, car un tag peut être déplacé. Dans le TP local, le workflow est fourni comme modèle : il suppose un backend distant et ne s'exécute pas sur le runner GitHub avec un état local.

> **Erreur de débutant**
> Donner `id-token: write` à tous les jobs, y compris à un job qui exécute du code d'une PR non fiable, puis laisser le rôle plan lire tous les secrets. Un jeton OIDC est une identité : un job compromis peut l'utiliser pour obtenir le rôle. Limitez-le au job nécessaire, séparez les rôles, exigez une revue pour les environnements de production et n'exécutez pas de code de PR non approuvée avec des identités privilégiées.

## 4.4 Plan, approbation, apply et dérive

### 4.4.1 L'artifact de plan

Le plan est la revue technique du changement : il montre ce qui sera créé, modifié ou détruit. Pour qu'il ait valeur de preuve, il faut :

- **le produire dans un job sans droit d'écriture** ;
- **l'analyser automatiquement** (politiques sur le JSON de plan, module 5) avant l'approbation ;
- **le stocker de façon protégée** : il peut contenir des valeurs sensibles, donc chiffrement au repos, rétention courte, accès par job ;
- **lier l'approbation à son hash** : le hash SHA-256 identifie exactement le contenu approuvé ;
- **appliquer ce plan exact** dans un job séparé, sans replanifier.

```text
PR mergée sur main
   │
   ▼
[plan]  init verrouillé → validate → plan -out=tfplan → show -json → politiques
   │  artifact: tfplan chiffré + tfplan.json + hash
   ▼
[revue]  humain + politiques ; approbation enregistrée avec le hash
   │
   ▼
[apply]  vérifie le hash, assume le rôle apply, applique tfplan
   │
   ▼
[audit]  commit, run, rôle, hash, approbateur, résultat
```

Un plan est une **photo** prise à un instant donné. Si l'état ou l'infrastructure change entre le plan et l'apply, le plan peut être obsolète : verrouillez l'état, gardez une fenêtre courte entre plan et apply, et, si nécessaire, relancez un plan et une approbation. L'apply d'un plan enregistré ne refait pas un refresh complet comme un plan frais ; c'est précisément ce qui garantit que ce qui est appliqué est ce qui a été revu, mais cela exige une discipline sur la fraîcheur et le verrouillage.

### 4.4.2 Détecter la dérive

La dérive est un écart entre l'état géré et la réalité. Elle vient d'une modification manuelle en console, d'un autre outil, d'une ressource supprimée ou d'un provider qui change de comportement. Un job planifié en lecture seule exécute un plan et échoue ou alerte si le code de sortie indique des changements :

```bash
tofu plan -input=false -lock=false -detailed-exitcode -out=drift.tfplan
case $? in
  0) echo "aucun changement" ;;
  2) echo "dérive ou changement détecté" ;;
  *) echo "erreur de plan" ;;
esac
```

**Lecture pas à pas** : `-detailed-exitcode` renvoie 0 si aucun changement, 2 s'il y a des changements à appliquer, 1 en cas d'erreur. `-lock=false` évite de prendre le verrou pour une planification de lecture ; vérifiez que votre backend et votre rôle le permettent. Le résultat n'est pas seulement « appliquer automatiquement » : une dérive peut être légitime (un incident a nécessité une action manuelle) et doit être réconciliée dans le code ou l'état, avec un ticket et une revue. Un job de drift qui applique tout seul casse la confiance dans le code et peut annuler une mesure d'urgence.

### 4.4.3 Épinglage et chaîne d'approvisionnement

Épinglez les providers par contrainte et lock file, les modules par tag ou commit, les images et actions de CI par digest ou SHA. Utilisez un miroir interne pour les providers et modules si votre politique l'exige, vérifiez les signatures quand le registre les fournit, et relisez les changements de version. Un module communautaire peut contenir des ressources inattendues ou exfiltrer des données via un provider malveillant ; préférez des modules internes revus ou des modules publics épinglés après audit.

## 4.5 TP 3 — Pipeline local sécurisé : plan, approbation, apply, drift, audit

**Objectif** : simuler localement une chaîne où le plan est chiffré, analysé et approuvé par hash, où l'apply refuse un plan non approuvé, où le drift est détecté et où chaque étape produit une trace d'audit. Le TP n'utilise aucun compte cloud ; les workflows et politiques IAM fournis sont des modèles à adapter.

**Prérequis** : `tofu` avec chiffrement d'état/plan, `jq`, `sha256sum`, Git. Terraform peut suivre le TP pour la séparation plan/apply et le hash, mais le chiffrement natif du plan est OpenTofu : avec Terraform, stockez les artifacts dans un répertoire chiffré ou simulez la protection par permissions et documentez la différence.

### Étape 1 — Initialiser le lab

```bash
mkdir -p tp3-secure-pipeline/{infra,scripts,artifacts,.github/workflows,iam}
cd tp3-secure-pipeline
cp ../tp2-modules/envs/dev/encryption.tf infra/encryption.tf 2>/dev/null || true
```

Si vous n'avez pas le TP 2, recréez `infra/encryption.tf` avec le bloc `variable "state_passphrase"` et `terraform { encryption { ... } }` du module 3, en incluant `state` et `plan` avec `enforced = true`. Créez `infra/versions.tf` avec `required_version >= 1.6.0` et les providers `local` et `random` épinglés, puis `infra/main.tf` :

```hcl
variable "change_id" {
  type = string
  validation {
    condition     = can(regex("^CHG-[0-9]{4,}$", var.change_id))
    error_message = "change_id doit respecter CHG-1234."
  }
}

resource "random_password" "deploy_token" {
  length  = 32
  special = false
}

resource "local_file" "release_record" {
  filename = "${path.module}/generated-release.txt"
  content  = "change=${var.change_id}\nservice=risk-api\n"
}

resource "local_sensitive_file" "deploy_token" {
  filename        = "${path.module}/generated-deploy.token"
  content         = random_password.deploy_token.result
  file_permission = "0600"
}

output "change_id" {
  value = var.change_id
}
```

Ajoutez `infra/terraform.tfvars` avec `change_id = "CHG-1042"` (pas de secret dans ce fichier), un `.gitignore` pour `artifacts/`, `*.tfstate*`, `.terraform/`, `terraform.tfvars` si vous ne voulez pas le versionner, et initialisez :

```bash
cd infra
tofu init
tofu validate
cd ..
git init -q && git add . && git commit -qm "lab tp3" || true
```

**Lecture pas à pas** : `change_id` relie le changement à un ticket ; la validation refuse un identifiant mal formé. Le fichier de release contient le ticket pour l'audit, le jeton est un secret stocké dans l'état et dans un fichier sensible. `tofu init` génère `.terraform.lock.hcl` ; dans un vrai dépôt, commitez-le et utilisez `-lockfile=readonly` en CI.

### Étape 2 — Écrire les scripts de plan, d'apply et de drift

```bash
cat > scripts/plan.sh <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
: "${TF_VAR_state_passphrase:?Exportez TF_VAR_state_passphrase}"

cd "$(dirname "$0")/../infra"
tofu init -input=false -lockfile=readonly
tofu validate -no-color
tofu plan -input=false -lock-timeout=60s -out=../artifacts/tfplan
tofu show -json ../artifacts/tfplan > ../artifacts/tfplan.json
(cd ../artifacts && sha256sum tfplan tfplan.json > SHA256SUMS)
echo "Plan prêt : artifacts/tfplan"
EOF
chmod +x scripts/plan.sh

cat > scripts/apply.sh <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
: "${TF_VAR_state_passphrase:?Exportez TF_VAR_state_passphrase}"
: "${APPROVED_BY:?Definissez APPROVED_BY=CHG-xxxx}"
: "${APPROVED_PLAN_SHA256:?Definissez APPROVED_PLAN_SHA256 avec le hash du plan}"

cd "$(dirname "$0")/.."
actual="$(sha256sum artifacts/tfplan | awk '{print $1}')"
[ "$actual" = "$APPROVED_PLAN_SHA256" ] || {
  echo "Refus : le hash du plan ne correspond pas à l'approbation." >&2
  exit 1
}
(cd artifacts && sha256sum -c SHA256SUMS)

cd infra
tofu apply -input=false -lock-timeout=60s ../artifacts/tfplan
EOF
chmod +x scripts/apply.sh

cat > scripts/drift.sh <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
: "${TF_VAR_state_passphrase:?Exportez TF_VAR_state_passphrase}"

cd "$(dirname "$0")/../infra"
set +e
tofu plan -input=false -lock=false -detailed-exitcode -out=../artifacts/drift.tfplan
rc=$?
set -e
case "$rc" in
  0) echo "Aucune dérive." ;;
  2) echo "Dérive ou changement détecté : revue requise." ;;
  *) echo "Erreur de plan." ;;
esac
exit "$rc"
EOF
chmod +x scripts/drift.sh
```

**Lecture pas à pas** : `plan.sh` initialise sans modifier le lock, valide, produit un plan et son JSON, puis calcule les hashes. `apply.sh` exige une approbation et compare le hash réel du plan à celui fourni : si un octet du plan change, l'apply refuse. `sha256sum -c` vérifie aussi le JSON. `drift.sh` ne prend pas le verrou et renvoie le code de `plan` pour que le job planifié puisse alerter. Les scripts échouent si la passphrase manque.

### Étape 3 — Exécuter le chemin nominal et les cas négatifs

```bash
export TF_VAR_state_passphrase="$(openssl rand -base64 48)"
./scripts/plan.sh
ls -l artifacts
plan_hash=$(sha256sum artifacts/tfplan | awk '{print $1}')
APPROVED_BY="CHG-1042" APPROVED_PLAN_SHA256="$plan_hash" ./scripts/apply.sh
```

**Résultat attendu** : le plan et le JSON sont créés ; le hash du plan est calculé ; l'apply accepte et crée les fichiers `generated-release.txt` et `generated-deploy.token`. Le plan est chiffré par OpenTofu : `grep` sur `artifacts/tfplan` ne doit pas révéler de valeur lisible ; `artifacts/tfplan.json` peut contenir des métadonnées et doit être protégé comme un artifact sensible.

Cas négatifs :

```bash
# 1) Mauvais hash : doit refuser
APPROVED_BY="CHG-1042" APPROVED_PLAN_SHA256="0000000000000000000000000000000000000000000000000000000000000000" ./scripts/apply.sh
echo "code=$?"

# 2) Absence d'approbation : doit refuser
env -u APPROVED_BY ./scripts/apply.sh
echo "code=$?"

# 3) Plan obsolète : modifier le ticket dans terraform.tfvars sans refaire de plan.
#    Le plan approuvé contient encore l'ancien ticket : comparez avant de réappliquer.
sed -i 's/CHG-1042/CHG-9999/' infra/terraform.tfvars
grep -n 'change_id' infra/terraform.tfvars
grep 'change=' infra/generated-release.txt
# Pour appliquer CHG-9999 : refaites plan.sh, faites réapprouver le nouveau hash, puis apply.sh.
```

**Lecture pas à pas** : le premier cas échoue avant tout appel à `apply` ; le second aussi. Le troisième montre que `terraform.tfvars` contient désormais `CHG-9999` alors que le plan approuvé et le fichier de release contiennent `CHG-1042` : le plan est une photo. Ne rejouez pas l'ancien plan pour un nouveau ticket ; refaites `plan.sh`, faites réapprouver le nouveau hash, puis appliquez. Remettez ensuite `CHG-1042` ou gardez `CHG-9999` de façon cohérente pour la suite du TP. Vérifiez que les fichiers de sortie ne contiennent pas de secret dans les logs : le jeton est dans un fichier séparé en `0600`.

### Étape 4 — Drift et audit

```bash
./scripts/drift.sh; echo "code=$?"

cat > scripts/audit.sh <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p artifacts
{
  echo "timestamp=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "commit=$(git rev-parse --short HEAD 2>/dev/null || echo local)"
  echo "operator=${APPROVED_BY:-unknown}"
  echo "tool=$(tofu version | head -1)"
  echo "lock_sha256=$(sha256sum infra/.terraform.lock.hcl | awk '{print $1}')"
  echo "plan_sha256=$(sha256sum artifacts/tfplan 2>/dev/null | awk '{print $1}')"
} >> artifacts/audit.log
EOF
chmod +x scripts/audit.sh
APPROVED_BY="CHG-1042" ./scripts/audit.sh
cat artifacts/audit.log
```

**Résultat attendu** : le drift retourne 0 si aucune dérive. Modifiez manuellement `infra/generated-release.txt` (ou l'état) puis relancez `drift.sh` : le plan détecte l'écart et retourne 2. Le journal d'audit ne contient ni passphrase ni jeton. Dans un vrai pipeline, le journal est exporté vers un stockage immuable (journal d'audit cloud, SIEM) et horodaté par une source fiable.

**Attention** : ne mettez jamais la passphrase ou le contenu du jeton dans `audit.log` ; les hashes et identifiants de ticket suffisent. Si vous devez prouver le contenu exact du plan, conservez l'artifact chiffré et son hash, pas une copie en clair.

### Étape 5 — Modèles OIDC et politique de rôles

Ajoutez le workflow de 4.3.2 dans `.github/workflows/iac.yml` et la trust policy de 4.3.1 dans `iam/trust-plan.json` en remplaçant le compte et le dépôt par les vôtres. Pour un rôle apply, créez `iam/trust-apply.json` avec `sub` limité à `repo:acme-hedge/platform-iac:environment:iac-prod` et une politique d'autorisations limitée aux services nécessaires. Vérifiez que l'audience, le claim `sub` et la durée de session correspondent à votre fournisseur ; ne donnez pas `Action: "*"` ni `Resource: "*"`.

### Checklist de réussite

- [ ] Le plan et le JSON sont créés, hashés et protégés ; la passphrase n'est jamais commitée.
- [ ] L'apply refuse un hash erroné, une approbation absente ou un checksum modifié.
- [ ] Un plan obsolète n'est pas rejoué par surprise : le processus impose un nouveau plan et une nouvelle approbation.
- [ ] Le script de drift retourne 0 sans écart et 2 après une modification manuelle.
- [ ] Le journal d'audit relie commit, ticket, outil, lock et hash du plan sans secret.
- [ ] Le workflow OIDC utilise des rôles distincts plan/apply et des conditions `sub`/`aud` étroites.
- [ ] Providers et actions sont épinglés ; `.terraform.lock.hcl` est commité.

### Nettoyage

```bash
cd infra && tofu destroy -auto-approve && cd ..
rm -rf infra/.terraform infra/terraform.tfstate* infra/generated-* artifacts \
       infra/.terraform.lock.hcl .git
```

**Lecture pas à pas** : le destroy supprime les fichiers gérés ; la suppression manuelle enlève les résidus du lab. Si vous avez initialisé un dépôt Git, supprimez-le seulement dans ce répertoire de lab. Avec un backend distant, révoquez les rôles de lab et supprimez la clé KMS et le bucket uniquement après avoir vérifié qu'ils ne servent à rien d'autre.

## 4.6 Quiz

1. Pourquoi `sensitive = true` ne protège-t-il pas un secret à lui seul ? Citez trois endroits où la valeur peut subsister.
2. Un workflow GitHub Actions utilise une clé d'accès AWS stockée dans les secrets du dépôt. Quels risques cela crée-t-il et comment migrer vers OIDC avec deux rôles ?
3. Pourquoi l'apply doit-il consommer un plan enregistré plutôt que replanifier, et quelles précautions rendent cette approche fiable ?
4. Que signifie le code de sortie 2 de `tofu plan -detailed-exitcode` ? Un job de drift doit-il appliquer automatiquement ? Justifiez.
5. Comment un attaquant pourrait-il modifier un plan entre le job de plan et le job d'apply, et quels contrôles réduisent ce risque ?

<details><summary>Réponses</summary>

1. `sensitive = true` masque l'affichage mais ne chiffre ni ne supprime la valeur : elle reste dans le fichier d'état (souvent en clair si l'état n'est pas chiffré), dans le plan binaire et le JSON de plan, et potentiellement dans les logs, les artifacts de CI ou les fichiers générés. Elle peut aussi subsister dans d'anciennes versions de l'état ou dans l'historique Git si elle a été commitée. Il faut chiffrer l'état et le plan, éviter de faire entrer le secret dans l'état, restreindre les artefacts et les logs, et tourner le secret s'il a fuité.
2. Une clé statique longue durée peut être volée depuis le dépôt, les logs, un job compromis ou un poste, et reste valide jusqu'à révocation ; elle n'est pas liée à un dépôt, une branche ou un environnement. On migre en supprimant la clé, en créant un provider OIDC et deux rôles (plan en lecture, apply en écriture limitée) dont la trust policy restreint `aud` et `sub` au dépôt et à l'environnement protégé, puis en donnant `id-token: write` uniquement aux jobs concernés et en supprimant les secrets AWS statiques.
3. Le plan enregistré représente exactement les actions revues et approuvées ; replanifier dans le job d'apply pourrait inclure des changements non revus survenus entre-temps. Pour que ce soit fiable, il faut verrouiller l'état, garder une fenêtre courte, lier l'approbation au hash du plan, protéger l'artifact contre la substitution, vérifier la fraîcheur et relancer un plan et une approbation si l'état ou le code a changé. Le plan ne doit pas être considéré comme une garantie si l'infrastructure a dérivé ; d'où la détection de drift et la surveillance.
4. Le code 2 signifie que le plan a trouvé des changements à appliquer (ou une dérive) ; 0 signifie aucun changement, 1 une erreur. Non, un job de drift ne doit pas appliquer automatiquement : une dérive peut être légitime ou provenir d'une action d'urgence, et l'appliquer sans revue peut annuler une mesure ou créer un incident. Il doit alerter, créer un ticket, rapprocher l'écart du code et de l'état, puis suivre le processus normal de plan/approbation/apply.
5. L'attaquant peut remplacer l'artifact dans le stockage CI, modifier le job d'apply, injecter un plan différent via un artefact homonyme ou exploiter un job non isolé. Les contrôles sont le hash vérifié dans l'apply (et idéalement une signature/attestation de provenance), un stockage d'artefacts restreint et chiffré, des permissions minimales, des environnements protégés avec approbation, des workflows revus et épinglés par SHA, et l'audit des accès et des téléchargements d'artifacts.

</details>

# Module 5 — OPA et Rego : politiques et tests

> **Objectifs**
>
> - Comprendre le modèle OPA : documents `input`/`data`, paquets, règles complètes, règles partielles et décisions `deny`/`allow`.
> - Écrire du Rego v1 lisible et sûr : `if`, `contains`, `in`, compréhensions, fonctions, gestion de l'undefined.
> - Tester les politiques avec `opa test` et `conftest verify`, puis les exécuter sur un plan Terraform et des manifestes Kubernetes avec `conftest test`.
> - Concevoir des politiques maintenables : périmètre, messages actionnables, exceptions datées, versionnement et intégration CI.
> - Réaliser le TP 4 : politiques de tags, chiffrement, régions et images, avec tests positifs et négatifs.

**Durée** : 5 h · **Prérequis** : modules 2 à 4, JSON, YAML, notions de logique · **TP associé** : TP 4.

## 5.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> Vous savez lire un plan JSON Terraform (`tofu show -json`) et un manifeste Kubernetes. Aucune expérience de Rego n'est nécessaire. Installez OPA et Conftest pour le TP (`opa version`, `conftest --version`) ; utilisez des versions récentes compatibles Rego v1. Les exemples utilisent `import rego.v1`, valable avec OPA 0.59+ et OPA 1.x ; en OPA 1.x, la syntaxe v1 est aussi le défaut.

| Terme | Définition précise | Piège ou confusion fréquente |
|---|---|---|
| **OPA** | Moteur de politiques généraliste qui évalue des règles Rego sur une entrée JSON et des données | Le confondre avec un langage de script impératif : Rego décrit des conditions, pas une procédure |
| **Rego** | Langage déclaratif de OPA, à base de règles et de requêtes | Chercher des boucles et des `return` ; on écrit des règles et des compréhensions |
| **`input`** | Document évalué pour une décision (plan JSON, manifeste K8s, requête) | Modifier `input` : il est en lecture seule |
| **`data`** | Données et politiques chargées dans OPA (autres paquets, référentiels, exceptions) | Mettre des secrets dans `data` sans contrôle d'accès |
| **Paquet** | Espace de noms d'un fichier Rego (`package main` devient `data.main`) | Croire que Conftest évalue tous les paquets par défaut : il cible `main` |
| **Règle complète** | Une seule valeur par règle (`allow := true`) | Conflit si plusieurs définitions produisent des valeurs différentes |
| **Règle partielle** | Ensemble ou objet accumulé (`deny contains msg if ...`) | Utiliser `:=` au lieu de `contains` pour accumuler plusieurs messages |
| **Règle booléenne** | `allow if { ... }` : vraie si le corps s'évalue | `not` sur une règle non définie vaut vrai : attention aux valeurs manquantes |
| **Undefined** | Absence de valeur quand une condition ne peut pas être satisfaite | Confondre `false` et `undefined` ; `not p` est vrai si `p` est faux **ou** indéfini |
| **`with`** | Remplace `input` ou `data` pendant l'évaluation d'une expression, surtout dans les tests | Oublier `with` et tester contre l'entrée ambiante |
| **Conftest** | Outil qui applique des politiques Rego à des fichiers de configuration (JSON, YAML, HCL, etc.) | Confondre son mode de test (`deny`) avec une API qui renvoie `allow` |
| **`conftest verify`** | Exécute les tests Rego du dossier de politiques | Lancer `conftest test` sans avoir testé les politiques elles-mêmes |
| **Exception** | Dérogation explicite, motivée, limitée dans le temps et tracée | Exception globale « tout le namespace est exempté » sans expiration ni revue |
| **Décision log** | Journal des décisions OPA (entrée, résultat, politiques) | Journaliser des secrets présents dans `input` |

**Analogie** : OPA est un contrôleur des risques. `input` est le dossier de l'opération (le plan ou le manifeste), `data` est le recueil de règles et de référentiels, et chaque règle Rego est une clause vérifiée indépendamment. `deny` rassemble les motifs de refus ; `allow` dit si le dossier est acceptable. Un dossier incomplet ne rend pas une clause « fausse » de façon bénigne : elle est **indéfinie**, ce qui peut rendre un `not` vrai. D'où l'importance de traiter explicitement les champs absents et de tester les cas négatifs.

**Enjeu hedge fund** : les politiques transforment des exigences de conformité en contrôles exécutables avant le déploiement. Elles doivent être **testées** comme du code, **versionnées**, **relues** par les équipes contrôle et sécurité, et **auditables** : on doit pouvoir expliquer pourquoi un plan a été refusé et avec quelle version de politique. Une politique trop permissive laisse passer un bucket public ; une politique trop stricte bloque la production sans justification et pousse les équipes à contourner. Les exceptions doivent être nominatives, datées et revues, pas codées dans une liste d'exemptions sans fin.

## 5.1 OPA et Rego : mécanismes et style

### 5.1.1 Architecture d'évaluation

```text
[Plan Terraform JSON]  [Manifeste K8s YAML]  [Requête API]
          \                    |                  /
           +----------> input (JSON) <----------+
                          |
                    OPA / Conftest
                          |
        politiques Rego (data.main.*) + données (data.inventory, exceptions)
                          |
              deny / warn / allow / décision JSON
                          |
              [CI bloquante] [admission K8s] [audit]
```

**Lecture pas à pas** : l'appelant fournit un document JSON comme `input` (Conftest convertit YAML ou HCL en structure JSON). OPA charge les fichiers `.rego` et les données JSON/YAML en `data`. Une requête comme `data.main.deny` évalue la règle partielle et renvoie l'ensemble des messages ; une requête `data.main.allow` renvoie un booléen. OPA ne connaît ni Terraform ni Kubernetes : c'est la forme de `input` et les politiques qui donnent le sens. En production, OPA peut tourner comme serveur de décision (API, admission Kubernetes) ou en mode bibliothèque ; en CI, Conftest suffit pour évaluer des fichiers.

### 5.1.2 Syntaxe Rego v1 utile

```rego
package exemple

import rego.v1

# Règle complète avec valeur par défaut
default allow := false

# Règle booléenne : vraie si le corps est satisfait
allow if {
  input.user == "alice"
  input.action == "read"
}

# Règle partielle : ensemble de messages
deny contains msg if {
  some resource in input.resources
  resource.public == true
  msg := sprintf("ressource %s publique", [resource.name])
}

# Compréhension et fonction
missing_tags(tags, required) := {t |
  some t in required
  not tags[t]
}

# Itération sur un objet
count_by_env := {env: count(ids) |
  some env, ids in input.by_env
}
```

**Lecture pas à pas** : `default allow := false` garantit une décision sûre quand aucune règle positive ne s'applique. `allow if { ... }` est vraie si toutes les expressions du corps sont satisfaites. `deny contains msg if { ... }` ajoute `msg` à l'ensemble `deny` pour chaque combinaison de variables qui satisfait le corps ; plusieurs messages sont ainsi accumulés. `some resource in input.resources` itère sur un tableau ; `some t in required` sur un ensemble ou tableau. `missing_tags(tags, required)` retourne une compréhension d'ensemble des tags absents. `not tags[t]` est vrai si `tags[t]` est faux **ou indéfini** : c'est pratique pour « clé absente », mais dangereux si vous vouliez distinguer « absent » de « présent mais vide ».

### 5.1.3 Règles de sûreté et pièges

- **Variables non liées** : dans `some x in collection`, `x` doit être lié avant utilisation ; une expression qui référence un champ absent peut rendre toute la règle indéfinie plutôt que fausse.
- **`not` et undefined** : `not input.tags.owner` est vrai si `tags` est absent, si `owner` est absent ou si `owner` vaut `false`. Pour exiger une chaîne non vide, écrivez une fonction `valid_tag` et utilisez `not valid_tag(tags, "owner")`.
- **Indexation de `null`** : si `after` vaut `null` (destruction), `after.tags` est indéfini ; filtrez sur `actions` et vérifiez `is_object(after)` avant de lire des attributs.
- **Règles complètes vs partielles** : ne mélangez pas `deny := "..."` et `deny contains ...` ; pour plusieurs messages, `contains` uniquement.
- **Performance** : évitez les parcours inutiles de tout `input` ; ciblez les types et actions. Les compréhensions sur des plans volumineux peuvent coûter cher ; mesurez avec des plans réalistes.
- **Données externes** : les listes de régions, registres autorisés, exceptions et propriétaires peuvent vivre dans `data` (fichiers JSON/YAML chargés avec `-d` ou `--data`), mais doivent être versionnées et revues comme les politiques.

## 5.2 Politiques pour IaC : ce qu'on vérifie et à quel étage

### 5.2.1 Choisir le point d'application

| Étage | Entrée | Ce que l'on voit | Limites |
|---|---|---|---|
| **HCL statique** | Fichiers `.tf` / `.tfvars` | Structure, valeurs littérales, modules | Variables non résolues, valeurs par défaut du provider inconnues, conditions dynamiques |
| **Plan JSON** | `tofu show -json tfplan` | Actions, valeurs effectives, attributs après defaults | Peut contenir des secrets ; dépend de la version du provider |
| **Admission Kubernetes** | Objets admission | Objet final après mutation/défauts | Ne voit pas les ressources cloud sous-jacentes ; dépend d'un contrôleur |
| **Runtime / audit** | État cloud, logs, alertes | Dérive réelle, usage effectif | Trop tard pour bloquer ; utile pour détecter et corriger |

Le plan JSON est le point de contrôle le plus riche pour Terraform : il montre les valeurs qui seront réellement appliquées, y compris les valeurs par défaut du provider, et permet de bloquer avant l'apply. Les politiques HCL statiques sont utiles en pré-commit pour un feedback rapide sans credentials, mais doivent accepter les variables et les valeurs inconnues. Les politiques d'admission Kubernetes (modules 6 et 7) complètent au moment du déploiement.

### 5.2.2 Politique complète pour le TP

```rego
package main

import rego.v1

required_tags := {"env", "owner", "cost_center"}
allowed_regions := {"eu-west-3", "eu-west-1"}
allowed_registries := {"registry.hf.internal/", "ghcr.io/acme-hedge/"}

default allow := false

allow if {
  count(deny) == 0
}

valid_tag(tags, tag) if {
  value := tags[tag]
  is_string(value)
  trim_space(value) != ""
}

missing_required_tags(tags) := {tag |
  some tag in required_tags
  not valid_tag(tags, tag)
}

az_allowed(az) if {
  some region in allowed_regions
  startswith(az, region)
}

s3_encrypted(after) if {
  cfg := after.server_side_encryption_configuration
  is_array(cfg)
  count(cfg) > 0
}

valid_image(image) if {
  some prefix in allowed_registries
  startswith(image, prefix)
  not endswith(image, ":latest")
  regex.match("(:[A-Za-z0-9._-]+|@sha256:[a-f0-9]{64})$", image)
}

deny contains msg if {
  some rc in input.resource_changes
  rc.mode == "managed"
  startswith(rc.type, "aws_")
  some action in rc.change.actions
  action in {"create", "update"}
  after := rc.change.after
  is_object(after)
  count(missing_required_tags(object.get(after, "tags", {}))) > 0
  msg := sprintf("%s : tags obligatoires manquants", [rc.address])
}

deny contains msg if {
  some rc in input.resource_changes
  rc.mode == "managed"
  rc.type == "aws_ebs_volume"
  some action in rc.change.actions
  action in {"create", "update"}
  after := rc.change.after
  is_object(after)
  object.get(after, "encrypted", false) != true
  msg := sprintf("%s : chiffrement requis", [rc.address])
}

deny contains msg if {
  some rc in input.resource_changes
  rc.mode == "managed"
  rc.type == "aws_db_instance"
  some action in rc.change.actions
  action in {"create", "update"}
  after := rc.change.after
  is_object(after)
  object.get(after, "storage_encrypted", false) != true
  msg := sprintf("%s : chiffrement requis", [rc.address])
}

deny contains msg if {
  some rc in input.resource_changes
  rc.mode == "managed"
  rc.type == "aws_s3_bucket"
  some action in rc.change.actions
  action in {"create", "update"}
  after := rc.change.after
  is_object(after)
  not s3_encrypted(after)
  msg := sprintf("%s : chiffrement requis", [rc.address])
}

deny contains msg if {
  some rc in input.resource_changes
  rc.mode == "managed"
  rc.type == "aws_ebs_volume"
  some action in rc.change.actions
  action in {"create", "update"}
  after := rc.change.after
  is_object(after)
  az := after.availability_zone
  is_string(az)
  not az_allowed(az)
  msg := sprintf("%s : zone %s hors régions autorisées", [rc.address, az])
}

deny contains msg if {
  input.kind == "Deployment"
  name := object.get(input.metadata, "name", "sans-nom")
  containers := object.get(input.spec.template.spec, "containers", [])
  some container in containers
  image := container.image
  is_string(image)
  not valid_image(image)
  msg := sprintf("Deployment %s : image %s non autorisée", [name, image])
}
```

**Lecture pas à pas** : les tags sont exigés sur toute ressource `aws_*` en création ou mise à jour ; `missing_required_tags` ne considère valide qu'une chaîne non vide. Le chiffrement est vérifié ressource par ressource : booléen `encrypted` pour les volumes EBS, `storage_encrypted` pour les bases, bloc non vide `server_side_encryption_configuration` pour S3 dans ce modèle (vérifiez le schéma de votre provider : les versions récentes peuvent déplacer ce réglage vers une ressource dédiée). La région est contrôlée via `availability_zone` d'un volume EBS, ce qui évite de supposer un attribut `region` absent du schéma. Les images Kubernetes doivent venir d'un registre autorisé, être taguées ou digestées, et ne pas utiliser `:latest`. `allow` n'est vrai que si `deny` est vide ; Conftest échoue sur `deny`, et `opa eval` permet d'interroger `allow`.

### 5.2.3 Tester les politiques

Les tests Rego remplacent `input` par des documents contrôlés avec `with input as ...`. Placez-les dans un paquet `main_test` qui importe `data.main` pour ne pas polluer les règles de décision.

```rego
package main_test

import data.main
import rego.v1

missing_tags_plan := {"resource_changes": [{
  "address": "aws_ebs_volume.data",
  "mode": "managed",
  "type": "aws_ebs_volume",
  "change": {
    "actions": ["create"],
    "after": {
      "availability_zone": "eu-west-3a",
      "encrypted": true,
      "tags": {"env": "prod", "owner": "platform"}
    }
  }
}]}

unencrypted_ebs_plan := {"resource_changes": [{
  "address": "aws_ebs_volume.data",
  "mode": "managed",
  "type": "aws_ebs_volume",
  "change": {
    "actions": ["create"],
    "after": {
      "availability_zone": "eu-west-3a",
      "encrypted": false,
      "tags": {"env": "prod", "owner": "platform", "cost_center": "cc-42"}
    }
  }
}]}

bad_region_plan := {"resource_changes": [{
  "address": "aws_ebs_volume.data",
  "mode": "managed",
  "type": "aws_ebs_volume",
  "change": {
    "actions": ["create"],
    "after": {
      "availability_zone": "us-east-1a",
      "encrypted": true,
      "tags": {"env": "prod", "owner": "platform", "cost_center": "cc-42"}
    }
  }
}]}

bad_image := {
  "kind": "Deployment",
  "metadata": {"name": "risk-api"},
  "spec": {"template": {"spec": {
    "containers": [{"name": "api", "image": "docker.io/nginx:1.29"}]
  }}}
}

valid_image_doc := {
  "kind": "Deployment",
  "metadata": {"name": "risk-api"},
  "spec": {"template": {"spec": {
    "containers": [{"name": "api", "image": "registry.hf.internal/risk-api:1.4.2"}]
  }}}
}

test_tags_denied if {
  main.deny == {"aws_ebs_volume.data : tags obligatoires manquants"} with input as missing_tags_plan
}

test_encryption_denied if {
  main.deny == {"aws_ebs_volume.data : chiffrement requis"} with input as unencrypted_ebs_plan
}

test_region_denied if {
  main.deny == {"aws_ebs_volume.data : zone us-east-1a hors régions autorisées"} with input as bad_region_plan
}

test_image_denied if {
  main.deny == {"Deployment risk-api : image docker.io/nginx:1.29 non autorisée"} with input as bad_image
}

test_valid_image_allowed if {
  main.deny == set() with input as valid_image_doc
}

test_deny_blocks_allow if {
  main.allow == false with input as unencrypted_ebs_plan
}
```

**Lecture pas à pas** : chaque test isole une règle et vérifie l'ensemble exact des messages, ce qui détecte aussi les faux positifs. `main.deny` sans `with` serait évalué sur l'entrée courante ; le modifier `with input as ...` remplace l'entrée pour l'expression. Ajoutez un test avec un plan valide complet (fixture du TP) pour vérifier `deny == set()` et `allow == true`, et un test pour `:latest` et pour `storage_encrypted`/S3. Un test qui ne vérifie que « il y a un deny » ne protège pas contre une politique qui refuse tout ; un test qui ne vérifie que le cas nominal ne protège pas contre une politique qui n'interdit jamais rien.

### 5.2.4 Exceptions et cycle de vie

Une exception doit être une donnée, pas une modification silencieuse de la politique :

```json
{
  "exceptions": [
    {
      "rule": "tags",
      "resource": "aws_ebs_volume.legacy_ledger",
      "reason": "migration ledger Q1, ticket CHG-2210",
      "owner": "trading-platform",
      "expires": "2026-03-31"
    }
  ]
}
```

La politique charge ces données (`data.exceptions` ou un fichier `--data`) et ignore un refus uniquement si l'exception correspond à la règle, à la ressource, n'est pas expirée et est demandée explicitement. En CI, un test échoue si une exception est expirée ou sans ticket. Une exception permanente est une dette de conformité : elle doit apparaître dans un rapport et être revue. Évitez les exemptions par namespace ou par wildcard qui couvrent des ressources futures non prévues.

> **En production / hedge fund**
> Séparez les politiques « bloquantes » (chiffrement, réseau, exposition publique, identité) des avertissements de style. Versionnez les politiques dans un dépôt revu par sécurité et conformité, déployez-les par bundle signé ou par image épinglée, et journalisez la version évaluée à chaque décision. Testez les politiques sur des plans réels anonymisés avant de les activer en mode bloquant ; un déploiement de politique qui casse tous les plans est un incident de disponibilité.

## 5.3 OPA CLI, Conftest et intégration CI

### 5.3.1 Commandes essentielles

```bash
# Formater, vérifier et tester
opa fmt -w policy/policy.rego
opa check --strict policy/
opa test -v policy/

# Évaluer directement une règle sur une entrée
opa eval --format pretty --data policy/policy.rego \
  --input fixtures/valid_plan.json 'data.main.deny'
opa eval --format pretty --data policy/policy.rego \
  --input fixtures/valid_plan.json 'data.main.allow'

# Conftest : tester les politiques puis les appliquer
conftest verify --policy policy/
conftest test --policy policy fixtures/valid_plan.json
conftest test --policy policy fixtures/insecure_plan.json
```

**Lecture pas à pas** : `opa fmt` normalise le style ; `opa check --strict` signale les imports et variables inutiles ; `opa test` exécute les règles `test_*` et renvoie un code non nul en cas d'échec. `opa eval` charge la politique et l'entrée, puis évalue la requête ; `--format pretty` rend la sortie lisible, `--fail`/`--fail-defined` permettent des tests de présence. `conftest verify` exécute les tests Rego du dossier de politiques ; `conftest test` évalue les fichiers cibles et échoue si un `deny` est produit. Par défaut, Conftest n'évalue que le paquet `main` : un paquet nommé autrement doit être ciblé avec `--namespace` ou `--all-namespaces`, sinon il est ignoré silencieusement.

### 5.3.2 HCL2, YAML, JSON et périmètre des paquets

Conftest choisit le parseur selon l'extension (`.json`, `.yaml`, `.tf`) ou force avec `--parser` :

```bash
conftest parse --parser hcl2 infra/main.tf
conftest test --parser hcl2 --policy policy_hcl infra/main.tf
```

**Lecture pas à pas** : les fichiers `.tf` sont de l'HCL2, pas du JSON Terraform ; la structure de `input` est différente (les blocs `resource` contiennent les types, noms et instances) et les variables ne sont pas résolues. Utilisez `conftest parse` pour observer la forme exacte avant d'écrire une politique HCL, et gardez des politiques séparées (par exemple `package main` dans un dossier `policy_hcl`) car les règles écrites pour le plan JSON ne s'appliqueront pas à l'HCL brut. Pour le contrôle de plan, préférez le JSON issu de `tofu show -json`.

### 5.3.3 Intégration pipeline

```yaml
policy:
  stage: validate
  image: openpolicyagent/conftest:latest
  script:
    - conftest verify --policy policy/
    - conftest test --policy policy fixtures/valid_plan.json
    - conftest test --policy policy plan.json
```

**Lecture pas à pas** : l'image `latest` est un modèle à remplacer par un digest épinglé ; le job commence par tester les politiques (`verify`), puis vérifie que les fixtures valides passent et que le plan réel passe. En production, ajoutez un test de non-régression sur une fixture invalide (`insecure_plan.json`) avec un code de sortie attendu non nul, ou testez-la via `verify`, et publiez le résultat en artifact. Le job de politique doit être obligatoire dans la protection de branche ou l'environnement d'approbation. Ne mettez pas le plan JSON complet dans un artifact public : il peut contenir des valeurs sensibles.

## 5.4 TP 4 — Politiques OPA/Rego pour Terraform et Kubernetes

**Objectif** : écrire les politiques de tags, chiffrement, région et images, les tester avec `opa test` et `conftest verify`, puis les exécuter avec `conftest test` sur un plan Terraform simulé et des manifestes Kubernetes.

**Prérequis** : OPA et Conftest récents ; `jq` pour lire les JSON. Aucun compte cloud n'est nécessaire.

### Étape 1 — Créer l'arborescence et les politiques

```bash
mkdir -p tp4-policy/{policy,fixtures,results}
cd tp4-policy
```

Recopiez la politique complète de 5.2.2 dans `policy/policy.rego` et les tests de 5.2.3 dans `policy/policy_test.rego`. Ajoutez les tests manquants pour S3 et `:latest` en suivant le modèle :

```rego
unencrypted_s3_plan := {"resource_changes": [{
  "address": "aws_s3_bucket.audit",
  "mode": "managed",
  "type": "aws_s3_bucket",
  "change": {
    "actions": ["create"],
    "after": {"tags": {"env": "prod", "owner": "compliance", "cost_center": "cc-7"}}
  }
}]}

test_s3_encryption_denied if {
  main.deny == {"aws_s3_bucket.audit : chiffrement requis"} with input as unencrypted_s3_plan
}
```

Formatez et testez :

```bash
opa fmt -w policy/
opa check --strict policy/
opa test -v policy/
conftest verify --policy policy/
```

**Résultat attendu** : tous les tests passent. Si `opa check --strict` signale un import inutile ou une variable non utilisée, corrigez. Si `conftest verify` ne trouve aucun test, vérifiez que le paquet de test est bien chargé et que le dossier est passé avec `--policy`.

### Étape 2 — Créer les fixtures

Créez `fixtures/valid_plan.json` avec un volume EBS, un bucket S3 et une base, tous conformes :

```json
{
  "format_version": "1.2",
  "resource_changes": [
    {
      "address": "aws_ebs_volume.ledger",
      "mode": "managed",
      "type": "aws_ebs_volume",
      "change": {
        "actions": ["create"],
        "after": {
          "availability_zone": "eu-west-3a",
          "encrypted": true,
          "tags": {"env": "prod", "owner": "trading-platform", "cost_center": "cc-42"}
        }
      }
    },
    {
      "address": "aws_s3_bucket.audit",
      "mode": "managed",
      "type": "aws_s3_bucket",
      "change": {
        "actions": ["create"],
        "after": {
          "server_side_encryption_configuration": [{"rule": [{"apply_server_side_encryption_by_default": [{"sse_algorithm": "aws:kms"}]}]}],
          "tags": {"env": "prod", "owner": "compliance", "cost_center": "cc-7"}
        }
      }
    },
    {
      "address": "aws_db_instance.positions",
      "mode": "managed",
      "type": "aws_db_instance",
      "change": {
        "actions": ["create"],
        "after": {
          "engine": "postgres",
          "storage_encrypted": true,
          "tags": {"env": "prod", "owner": "trading-platform", "cost_center": "cc-42"}
        }
      }
    }
  ]
}
```

Créez `fixtures/insecure_plan.json` en copiant le précédent et en introduisant les violations : `encrypted: false`, `storage_encrypted: false`, suppression de `cost_center`, `availability_zone: "us-east-1a"`, suppression de `server_side_encryption_configuration`. Créez `fixtures/deploy-good.yaml` et `fixtures/deploy-bad.yaml` :

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: risk-api
spec:
  replicas: 2
  selector:
    matchLabels:
      app: risk-api
  template:
    metadata:
      labels:
        app: risk-api
    spec:
      containers:
        - name: api
          image: registry.hf.internal/risk-api:1.4.2
```

Pour le mauvais manifeste, remplacez l'image par `docker.io/nginx:1.29` ou `registry.hf.internal/risk-api:latest`. Ajoutez un test `test_bad_plan` dans `policy_test.rego` qui vérifie que le plan insecure produit exactement les cinq messages attendus ; adaptez-le si vos fixtures diffèrent.

**Lecture pas à pas** : les fixtures de plan sont simplifiées pour isoler la logique Rego ; un vrai plan Terraform contient beaucoup plus de champs (`before`, `after_unknown`, `module_address`, `provider_name`, etc.). Avant d'utiliser une politique sur un vrai plan, vérifiez la forme avec `tofu show -json plan | jq '.resource_changes[0]'` et adaptez les chemins et les types. Le manifeste Kubernetes, lui, est directement évalué par Conftest YAML.

### Étape 3 — Exécuter OPA et Conftest

```bash
conftest test --policy policy fixtures/valid_plan.json
conftest test --policy policy fixtures/deploy-good.yaml

set +e
conftest test --policy policy fixtures/insecure_plan.json > results/insecure.txt 2>&1
rc_plan=$?
conftest test --policy policy fixtures/deploy-bad.yaml > results/bad-image.txt 2>&1
rc_image=$?
set -e

echo "plan_rc=$rc_plan image_rc=$rc_image"
cat results/insecure.txt
cat results/bad-image.txt
opa eval --format pretty --data policy/policy.rego \
  --input fixtures/insecure_plan.json 'data.main.deny'
```

**Résultat attendu** : les deux bons fichiers passent avec un code 0. `insecure_plan.json` échoue avec un code non nul et affiche les messages de tags, chiffrement et région ; `deploy-bad.yaml` échoue sur l'image. `opa eval` affiche l'ensemble des messages et permet de vérifier le détail. Vérifiez aussi le cas `allow` sur le plan valide (`data.main.allow` doit valoir `true`) et sur le plan invalide (`false`).

### Étape 4 — Test négatif de la politique elle-même

Modifiez temporairement une règle (par exemple, supprimez la condition de chiffrement dans une copie de la politique), relancez `opa test -v policy/` : les tests doivent échouer. Restaurez ensuite la règle. Ce test de mutation montre que vos tests détectent une politique affaiblie ; intégrez une variante en CI si votre outillage le permet.

```bash
cp policy/policy.rego /tmp/policy.rego.bak
# Exemple avec sed : commentez une ligne de la règle, puis testez
# sed -i 's/not s3_encrypted(after)/false/' policy/policy.rego
opa test -v policy/ || true
cp /tmp/policy.rego.bak policy/policy.rego
opa test -v policy/
```

**Lecture pas à pas** : ne modifiez jamais une politique de production pour tester ; faites-le dans une copie ou une branche. Le but est de vérifier que les tests échouent quand on retire un contrôle, pas seulement qu'ils passent quand tout est vert. Si vous utilisez `sed` sur le fichier, relisez le diff avant de restaurer ; la restauration doit être vérifiée par `opa test`.

### Étape 5 — Intégration et nettoyage

Ajoutez un script `check-policy.sh` qui exécute `opa fmt --fail` (vérifiez l'option de votre version), `opa check --strict`, `opa test`, `conftest verify` et les tests sur fixtures valides, avec un test explicite que les fixtures invalides échouent. Ajoutez ce script au job CI avant l'apply du TP 3.

```bash
rm -rf /tmp/policy.rego.bak
# Nettoyage du lab (facultatif si vous conservez le TP)
cd .. && rm -rf tp4-policy
```

**Checklist de réussite**

- [ ] `opa check --strict policy/` et `opa test -v policy/` passent.
- [ ] `conftest verify --policy policy/` passe.
- [ ] Le plan valide et le déploiement valide passent avec Conftest.
- [ ] Le plan invalide échoue sur tags, chiffrement EBS/S3/DB et région.
- [ ] Le déploiement invalide échoue sur l'image non autorisée et sur `:latest`.
- [ ] Les tests couvrent au moins un cas positif et un cas négatif par règle.
- [ ] Aucun message de refus ne contient de secret ou de valeur sensible.

## 5.5 Quiz

1. Quelle est la différence entre une règle complète, une règle partielle et une règle booléenne en Rego ? Donnez un exemple de chaque.
2. Pourquoi `not input.tags.owner` est-il dangereux pour vérifier qu'un tag est présent et non vide ? Comment corriger ?
3. Pourquoi `conftest test` peut-il ignorer une politique sans message d'erreur ? Comment s'en assurer ?
4. Pourquoi faut-il tester les politiques avec des cas positifs et négatifs, et que révèle un test de mutation ?
5. Pourquoi le plan JSON est-il souvent un meilleur point de contrôle que le HCL brut pour les politiques IaC ? Quelles précautions prendre avec le plan JSON ?

<details><summary>Réponses</summary>

1. Une règle complète produit une seule valeur (par exemple `default allow := false; allow if { ... }`) ; plusieurs définitions doivent être cohérentes. Une règle partielle accumule des éléments dans un ensemble ou un objet, par exemple `deny contains msg if { ... }` ou `warn[msg]` ; chaque combinaison satisfaite ajoute un élément. Une règle booléenne est vraie si son corps est satisfait (`is_prod if { input.env == "prod" }`) et indéfinie sinon ; avec `default`, elle a une valeur par défaut. En Rego v1, `contains` est requis pour les ensembles, `if` pour les corps de règle.
2. Parce que `not` est vrai quand l'expression est fausse **ou indéfinie** : si `tags` ou `owner` est absent, `not input.tags.owner` est vrai, ce qui peut laisser croire que le tag est « mauvais » ou au contraire faire passer une condition mal écrite. Pour exiger une chaîne non vide, définissez `valid_tag(tags, tag) if { value := tags[tag]; is_string(value); trim_space(value) != "" }` et testez `not valid_tag(tags, "owner")`. La fonction rend explicitement la notion de tag valide et évite les erreurs de type.
3. Parce que Conftest n'évalue par défaut que le paquet `main` (ou le namespace demandé) : une politique placée dans `package kubernetes` sans `--namespace kubernetes` ou `--all-namespaces` est ignorée. Vérifiez le paquet, utilisez `--namespace`/`--all-namespaces` si nécessaire, et gardez `package main` pour les règles attendues par défaut. Ajoutez un test CI qui vérifie qu'une entrée invalide échoue, pour détecter une politique silencieusement ignorée.
4. Les cas positifs vérifient qu'une configuration conforme passe ; les cas négatifs vérifient qu'une violation est bien refusée. Sans cas négatif, une politique vide ou trop permissive passe tous les tests ; sans cas positif, une politique qui refuse tout passe aussi. Le test de mutation consiste à affaiblir volontairement une règle dans une copie : si les tests restent verts, ils ne couvrent pas ce contrôle ; ils doivent échouer, puis repasser après restauration.
5. Le HCL brut contient des variables non résolues, des modules et des valeurs par défaut du provider inconnues ; le plan JSON expose les actions et les valeurs effectives après calcul, ce qui permet de contrôler ce qui sera réellement appliqué. Mais le plan dépend de la version du provider et peut contenir des secrets ; il faut vérifier le schéma réel, protéger l'artifact, ne pas journaliser son contenu sensible et tester la politique sur des plans réalistes avant de la rendre bloquante.

</details>

# Module 6 — OPA Gatekeeper pour Kubernetes

> **Objectifs**
>
> - Comprendre le modèle Gatekeeper : webhook d'admission, `ConstraintTemplate`, `Constraint`, audit et statut.
> - Écrire des templates Rego v1 modernes (Gatekeeper ≥ 3.19) et les instancier avec des paramètres et un périmètre.
> - Choisir `deny`, `warn` ou `dryrun`, lire les violations d'audit et gérer les exemptions sans créer de trou durable.
> - Connaître les limites de Gatekeeper et le comparer à Kyverno.
> - Réaliser le TP 5 : cluster kind, politiques de labels et d'images, refus, audit de l'existant, exemption et nettoyage.

**Durée** : 4 h · **Prérequis** : modules 4 et 5 (OPA/Rego, Kubernetes de base), `kubectl`, `kind`, `helm` · **TP associé** : TP 5.

## 6.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> Vous devez savoir créer un Deployment et un Namespace, lire un événement Kubernetes et écrire une règle Rego avec `violation contains`. Le TP utilise Gatekeeper v3.24 ou plus récent et un cluster kind jetable ; vérifiez `kubectl version` et `helm version`. Les politiques de ce module ne remplacent pas celles du plan Terraform : elles contrôlent les objets admis dans l'API Kubernetes.

| Terme | Définition précise | Piège ou confusion fréquente |
|---|---|---|
| **Gatekeeper** | Contrôleur Kubernetes qui évalue des politiques OPA lors de l'admission et en audit | Le confondre avec OPA seul : Gatekeeper ajoute les CRD, le webhook, l'audit et le reporting |
| **Admission webhook** | Appel synchrone de l'API server à Gatekeeper avant persistance d'un objet | Croire qu'il voit les objets déjà présents ou les modifications faites hors API |
| **ConstraintTemplate** | CRD qui définit un type de contrainte, son schéma de paramètres et le code Rego | Modifier le template sans mettre à jour les contraintes ou sans tester le schéma |
| **Constraint** | Instance paramétrée d'un template, avec périmètre `match` et `enforcementAction` | Oublier que le template seul n'applique rien : sans contrainte, aucune évaluation |
| **`match`** | Sélection des objets par `kinds`, `namespaces`, `excludedNamespaces`, labels, opérations | Utiliser un wildcard d'exclusion trop large ou oublier les ressources cluster-scoped |
| **Rego v1 dans Gatekeeper** | Code placé sous `targets[].code[]` avec `engine: Rego` et `source.version: "v1"` | Écrire `if`/`contains` dans le champ legacy `rego` : erreur de syntaxe, le champ legacy attend Rego v0 |
| **`violation`** | Règle partielle qui produit `{"msg": ..., "details": ...}` ; chaque violation est remontée | Dupliquer des messages identiques : Rego déduplique et l'audit peut en afficher moins |
| **`enforcementAction`** | Action d'admission : `deny` (défaut), `warn`, `dryrun`, `scoped` | Croire que `dryrun` empêche l'audit : il enregistre les violations mais laisse passer |
| **Audit** | Boucle périodique qui évalue les objets existants et remplit `status.violations` | Attendre un audit instantané : l'intervalle par défaut est de 60 s |
| **Statut de contrainte** | `status.violations`, `status.totalViolations`, `status.auditTimestamp`, `status.byPod` | Interpréter une liste tronquée (20 violations par défaut) comme le total réel |
| **Exemption** | Dérogation par `excludedNamespaces`, par namespace labellisé ou par configuration globale | Laisser les tenants poser le label d'ignorance ou multiplier les exceptions sans date |
| **`failurePolicy`** | Comportement du webhook si Gatekeeper est indisponible : `Ignore` ou `Fail` | Laisser `Ignore` sur un contrôle critique sans alerte de disponibilité |
| **`gator`** | CLI de Gatekeeper pour tester templates, contraintes et ressources hors cluster | Oublier de tester avant de déployer ; vérifiez les sous-commandes de votre version |

**Analogie** : Gatekeeper est le contrôle d'accès d'une salle de marché. `ConstraintTemplate` est le règlement type (« tout véhicule doit avoir une immatriculation »), `Constraint` est l'application de ce règlement à une porte donnée avec ses paramètres (« immatriculation = owner et cost-center, sauf ces salles »), le webhook est l'agent à la porte qui refuse l'entrée, et l'audit est la ronde qui vérifie les personnes déjà présentes. Le règlement seul ne contrôle rien tant que personne ne l'applique ; et si l'agent est absent, la `failurePolicy` décide si la porte reste ouverte ou fermée.

**Enjeu hedge fund** : les clusters Kubernetes hébergent des services de recherche, des moteurs de risque et parfois des composants de trading. Les politiques d'admission empêchent qu'un manifeste oublié contourne les standards : labels d'équipe et de coût absents, image non épinglée ou tirée d'un registre public, conteneur privilégié. L'audit fournit une preuve continue sur les ressources déjà déployées, utile pour les contrôles internes et les exigences DORA/NIS2. Mais un webhook qui bloque tout le cluster en cas de panne est un risque de disponibilité : la conception doit équilibrer sécurité, résilience et procédure d'urgence.

## 6.1 Architecture et cycle de vie d'une politique

```text
kubectl apply / API server
        │  AdmissionReview (objet proposé)
        ▼
[Gatekeeper webhook] ──► évalue les Constraint applicables
        │                        │
        │ autorisé               │ violation
        ▼                        ▼
  persistance            deny → refus  /  warn → avertissement
        │                        │
        │                        ▼
        │                 status de la Constraint
        │
[Gatekeeper audit] ── périodique, évalue les objets existants
        │
        └──► status.violations, totalViolations, auditTimestamp
```

**Lecture pas à pas** : à chaque création ou mise à jour, l'API server envoie une `AdmissionReview` au webhook de Gatekeeper (si les règles de matching du webhook l'invoquent). Gatekeeper charge les `Constraint` dont le `match` correspond à l'objet, évalue le Rego du `ConstraintTemplate` avec `input.review.object`, `input.review.kind`, `input.parameters` et éventuellement `input.namespace`. Une violation avec `enforcementAction: deny` fait échouer la requête ; `warn` l'autorise en renvoyant un avertissement ; `dryrun` l'autorise et l'enregistre pour l'audit. En parallèle, le contrôleur d'audit parcourt périodiquement les ressources du cluster et remplit le statut des contraintes. L'audit ne bloque personne : il révèle l'écart.

### 6.1.1 Écrire un ConstraintTemplate en Rego v1

Depuis Gatekeeper 3.19, Rego v1 est disponible de façon optionnelle via `code[].source.version: "v1"`. Le champ legacy `rego:` reste en Rego v0 ; ne mélangez pas les deux syntaxes.

```yaml
apiVersion: templates.gatekeeper.sh/v1
kind: ConstraintTemplate
metadata:
  name: k8srequiredlabels
spec:
  crd:
    spec:
      names:
        kind: K8sRequiredLabels
      validation:
        openAPIV3Schema:
          type: object
          properties:
            labels:
              type: array
              items:
                type: string
  targets:
    - target: admission.k8s.gatekeeper.sh
      code:
        - engine: Rego
          source:
            version: "v1"
            rego: |
              package k8srequiredlabels

              violation contains {"msg": msg} if {
                some label in input.parameters.labels
                not input.review.object.metadata.labels[label]
                msg := sprintf("Le label %v est obligatoire", [label])
              }
```

**Lecture pas à pas** : `spec.crd.spec.names.kind` fixe le futur kind de contrainte (`K8sRequiredLabels`, en CamelCase). Le schéma OpenAPI structure `spec.parameters` et permet à l'API server de rejeter une contrainte mal formée ; `labels` est un tableau de chaînes. `targets[].target` vaut `admission.k8s.gatekeeper.sh` ; `code` sélectionne le moteur `Rego` et la source en version `v1`, sans `import rego.v1` (inutile dans ce bloc selon la documentation Gatekeeper). La règle `violation contains {"msg": msg} if` produit un objet par label manquant. `not input.review.object.metadata.labels[label]` est vrai si le label est absent ou indéfini ; pour exiger une valeur non vide, ajoutez une validation de chaîne comme dans le module 5.

### 6.1.2 Instancier une contrainte

```yaml
apiVersion: constraints.gatekeeper.sh/v1beta1
kind: K8sRequiredLabels
metadata:
  name: require-deployment-labels
spec:
  enforcementAction: deny
  match:
    kinds:
      - apiGroups: ["apps"]
        kinds: ["Deployment"]
    excludedNamespaces: ["kube-system", "gatekeeper-system", "dev-sandbox"]
  parameters:
    labels: ["owner", "cost-center"]
```

**Lecture pas à pas** : le kind de la contrainte est celui déclaré par le template ; le nom doit être un nom DNS valide. `enforcementAction: deny` refuse les objets non conformes. `match.kinds` cible les Deployments du groupe `apps` ; `excludedNamespaces` exempte explicitement les namespaces système et un namespace de test. `parameters.labels` alimente `input.parameters.labels` dans Rego. La contrainte ne couvre que les objets en création ou mise à jour interceptés par le webhook ; les Deployments déjà présents ne sont pas supprimés, mais l'audit les signalera.

### 6.1.3 Un second template : registres d'images autorisés

```yaml
apiVersion: templates.gatekeeper.sh/v1
kind: ConstraintTemplate
metadata:
  name: k8sallowedrepos
spec:
  crd:
    spec:
      names:
        kind: K8sAllowedRepos
      validation:
        openAPIV3Schema:
          type: object
          properties:
            repos:
              type: array
              items:
                type: string
  targets:
    - target: admission.k8s.gatekeeper.sh
      code:
        - engine: Rego
          source:
            version: "v1"
            rego: |
              package k8sallowedrepos

              violation contains {"msg": msg} if {
                some container in input.review.object.spec.template.spec.containers
                image := container.image
                is_string(image)
                not allowed_image(image)
                msg := sprintf("Image non autorisée : %v", [image])
              }

              allowed_image(image) if {
                some repo in input.parameters.repos
                startswith(image, repo)
                not endswith(image, ":latest")
              }
```

**Lecture pas à pas** : le template parcourt les conteneurs du pod template d'un Deployment ; `is_string(image)` évite une règle indéfinie si l'image manque. `allowed_image` vérifie qu'au moins un préfixe autorisé correspond et que l'image n'utilise pas `:latest` ; une image sans tag échappe à cette règle mais peut être refusée par une autre condition si vous l'exigez explicitement (`contains(image, ":")` ou regex de digest). La contrainte associée utilise `parameters.repos: ["registry.hf.internal/", "ghcr.io/acme-hedge/"]`, le même `excludedNamespaces` et `enforcementAction: deny`. Notez que les images des `initContainers` et `ephemeralContainers` ne sont pas couvertes ici : ajoutez-les explicitement pour une politique de production.

## 6.2 Audit, enforcement et exploitation

### 6.2.1 Lire les résultats d'audit

```bash
kubectl get k8srequiredlabels require-deployment-labels -o yaml
kubectl get k8sallowedrepos require-allowed-repos -o jsonpath='{.status.totalViolations}'; echo
kubectl get k8sallowedrepos require-allowed-repos -o jsonpath='{.status.auditTimestamp}'; echo
```

**Lecture pas à pas** : `status.violations` contient les violations de la dernière passe d'audit (`enforcementAction`, `kind`, `name`, `namespace`, `message`). La liste est bornée par `--constraint-violations-limit` (20 par défaut) ; `status.totalViolations` donne le total de la passe. `status.auditTimestamp` indique la dernière exécution, même sans violation. L'intervalle d'audit est `--audit-interval`, 60 secondes par défaut, réglable à l'installation ; un audit plus fréquent coûte du CPU et des appels API. `status.byPod` montre l'état de chaque pod Gatekeeper ; un pod en erreur ou une contrainte non `enforced` doit alerter.

L'audit est une photo périodique, pas une garantie temps réel : une ressource peut être créée sans webhook (par exemple si le webhook est en `Ignore` ou si le namespace est exempté) et n'apparaître qu'à la passe suivante, voire jamais si l'audit est désactivé. Pour les preuves, exportez périodiquement les statuts vers un stockage immuable ou un SIEM, et surveillez les métriques de Gatekeeper (violations, latence du webhook, erreurs d'audit).

### 6.2.2 Déployer sans casser : `dryrun`, `warn`, puis `deny`

Une politique qui passe directement en `deny` en production peut bloquer les déploiements légitimes et pousser les équipes à demander des exemptions larges. Déployez en trois temps :

1. **`dryrun`** : la contrainte existe, l'audit remplit le statut, mais l'admission n'est pas bloquée. Analysez les violations, corrigez les manifestes et les templates, ajustez les paramètres.
2. **`warn`** : l'admission renvoie un avertissement visible dans `kubectl` et les outils CI, sans bloquer. C'est la phase de communication.
3. **`deny`** : le refus devient bloquant pour les objets concernés. Gardez une procédure d'urgence documentée et testée pour les incidents.

`enforcementAction: scoped` permet de choisir des actions différentes par point d'application (admission, audit, gator, VAP) dans les versions récentes ; vérifiez la documentation de votre version avant de l'utiliser. Les contraintes de type `warn` ne doivent pas être comptées comme des contrôles bloquants dans un rapport de conformité.

### 6.2.3 Exemptions et limites

- **`match.excludedNamespaces`** : exempte des namespaces nommés pour une contrainte. Utilisez des noms explicites plutôt que des wildcards larges ; toute exception doit avoir un propriétaire et une date de revue.
- **Label `admission.gatekeeper.sh/ignore`** : un namespace portant ce label peut être ignoré par le webhook, selon la configuration `--exempt-namespace` de votre installation. Limitez fortement qui peut poser ce label (RBAC sur les namespaces) et auditez les changements ; un tenant qui peut s'auto-exempter contourne toute la politique.
- **Config globale** : Gatekeeper permet des exemptions globales via une ressource `Config` (`config.gatekeeper.sh`) pour des namespaces ou processus ; réservez-la aux namespaces système et revoyez-la à chaque montée de version. Vérifiez le schéma exact dans la documentation de votre version.
- **`failurePolicy`** : si Gatekeeper est indisponible, un webhook en `Fail` bloque les créations/mises à jour concernées, ce qui protège le contrôle mais peut bloquer la production ; en `Ignore`, les requêtes passent sans contrôle. Choisissez par criticité, surveillez la disponibilité, prévoyez plusieurs réplicas et des PodDisruptionBudget.
- **Pas de mutation** : Gatekeeper valide et audite ; il ne modifie pas les objets pour ajouter un label ou une image. Pour muter, utilisez Kyverno (module 7) ou un autre contrôleur.
- **Pas de couverture hors API** : les ressources créées directement dans etcd, les static pods ou les objets cloud ne sont pas contrôlés. Complétez avec l'IaC, les politiques cloud et les contrôles d'accès.

> **En production / hedge fund**
> Séparez les politiques de sécurité critiques (exposition, privilèges, images) des politiques de convention (labels, annotations). Testez chaque changement de template avec `gator` et dans un cluster de test avant la production ; versionnez les templates et contraintes dans Git, avec revue par l'équipe sécurité. Surveillez le webhook : latence, taux d'erreur, pods disponibles, et `failurePolicy`. Un cluster dont le webhook d'admission est en panne peut devenir indisponible ou, pire, ouvert selon le réglage.

## 6.3 TP 5 — Gatekeeper : labels, images, audit et exemption

**Objectif** : installer Gatekeeper dans un cluster kind, appliquer deux politiques, vérifier le refus d'admission, auditer un Deployment préexistant non conforme, tester une exemption et nettoyer.

**Prérequis** : `kind`, `kubectl`, `helm` ; Docker ou podman fonctionnel ; accès à Internet pour les images. Adaptez la version du chart à celle que vous avez vérifiée avec `helm search repo gatekeeper/gatekeeper --versions`. Gatekeeper ≥ 3.19 est requis pour `source.version: "v1"` ; le TP utilise v3.24+.

### Étape 1 — Cluster et installation

```bash
kind create cluster --name tp5
helm repo add gatekeeper https://open-policy-agent.github.io/gatekeeper/charts
helm repo update
helm search repo gatekeeper/gatekeeper --versions | head -5
helm install gatekeeper gatekeeper/gatekeeper \
  -n gatekeeper-system --create-namespace \
  --version <VERSION_VERIFIEE> --wait
kubectl -n gatekeeper-system get pods
```

**Lecture pas à pas** : `helm search` affiche les versions disponibles ; remplacez `<VERSION_VERIFIEE>` par une version compatible Gatekeeper ≥ 3.19 (par exemple une 3.24.x si elle est proposée). `--wait` attend que les déploiements soient prêts. Vérifiez que les CRD sont présents (`kubectl get crd | grep gatekeeper.sh`) et que le webhook pointe vers le service (`kubectl get validatingwebhookconfiguration`).

Créez le namespace de test et un Deployment **non conforme** avant d'activer les contraintes, pour tester l'audit de l'existant :

```bash
kubectl create namespace dev-sandbox
kubectl create deployment legacy-bad --image=docker.io/nginx:latest
kubectl -n default get deployment legacy-bad -o jsonpath='{.metadata.labels}'; echo
```

### Étape 2 — Appliquer templates et contraintes

Créez `policies/templates.yaml` avec les deux `ConstraintTemplate` de 6.1.1 et 6.1.3, et `policies/constraints.yaml` avec les deux contraintes :

```yaml
apiVersion: constraints.gatekeeper.sh/v1beta1
kind: K8sRequiredLabels
metadata:
  name: require-deployment-labels
spec:
  enforcementAction: deny
  match:
    kinds:
      - apiGroups: ["apps"]
        kinds: ["Deployment"]
    excludedNamespaces: ["kube-system", "gatekeeper-system", "dev-sandbox"]
  parameters:
    labels: ["owner", "cost-center"]
---
apiVersion: constraints.gatekeeper.sh/v1beta1
kind: K8sAllowedRepos
metadata:
  name: require-allowed-repos
spec:
  enforcementAction: deny
  match:
    kinds:
      - apiGroups: ["apps"]
        kinds: ["Deployment"]
    excludedNamespaces: ["kube-system", "gatekeeper-system", "dev-sandbox"]
  parameters:
    repos: ["registry.hf.internal/", "ghcr.io/acme-hedge/"]
```

```bash
kubectl apply -f policies/templates.yaml
kubectl get constrainttemplates
kubectl apply -f policies/constraints.yaml
kubectl get k8srequiredlabels k8sallowedrepos
```

**Lecture pas à pas** : appliquez d'abord les templates : leurs CRD doivent être établies avant de créer les contraintes. Si `kubectl get constrainttemplates` montre un template en erreur, lisez `status` ou les événements : erreur de schéma, de syntaxe Rego ou de version de moteur. Les contraintes ne s'appliquent pas aux ressources déjà créées, mais l'audit va les évaluer.

### Étape 3 — Audit de l'existant

Attendez au moins une passe d'audit (environ 60 secondes, parfois plus au démarrage), puis :

```bash
sleep 75
kubectl get k8srequiredlabels require-deployment-labels -o yaml
kubectl get k8sallowedrepos require-allowed-repos -o jsonpath='{.status.totalViolations}{"\n"}'
kubectl get k8sallowedrepos require-allowed-repos -o jsonpath='{.status.violations}{"\n"}'
```

**Résultat attendu** : `legacy-bad` apparaît dans les violations des deux contraintes (labels manquants et image `docker.io/nginx:latest`). Si `status.violations` est vide, vérifiez le namespace du Deployment (`default`), l'intervalle d'audit, les logs de Gatekeeper (`kubectl -n gatekeeper-system logs deploy/gatekeeper-audit`) et que les contraintes sont bien installées.

### Étape 4 — Admission, refus, exemption

```bash
# 1) Nouveau Deployment sans labels, image autorisée : doit être refusé (labels)
kubectl apply -f - <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: bad-labels
  namespace: default
spec:
  replicas: 1
  selector:
    matchLabels: {app: bad-labels}
  template:
    metadata:
      labels: {app: bad-labels}
    spec:
      containers:
        - name: app
          image: registry.hf.internal/risk-api:1.4.2
EOF

# 2) Labels présents mais image non autorisée : doit être refusé (repos)
kubectl apply -f - <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: bad-image
  namespace: default
  labels:
    owner: trading-platform
    cost-center: cc-42
spec:
  replicas: 1
  selector:
    matchLabels: {app: bad-image}
  template:
    metadata:
      labels: {app: bad-image}
    spec:
      containers:
        - name: app
          image: docker.io/nginx:latest
EOF

# 3) Deployment conforme : doit être accepté
kubectl apply -f - <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: good-app
  namespace: default
  labels:
    owner: trading-platform
    cost-center: cc-42
spec:
  replicas: 1
  selector:
    matchLabels: {app: good-app}
  template:
    metadata:
      labels: {app: good-app}
    spec:
      containers:
        - name: app
          image: registry.hf.internal/risk-api:1.4.2
EOF

# 4) Même mauvais Deployment dans le namespace exempté : doit être accepté
kubectl apply -f - <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: exempt-bad
  namespace: dev-sandbox
spec:
  replicas: 1
  selector:
    matchLabels: {app: exempt-bad}
  template:
    metadata:
      labels: {app: exempt-bad}
    spec:
      containers:
        - name: app
          image: docker.io/nginx:latest
EOF
```

**Résultat attendu** : les deux premiers `kubectl apply` échouent avec un message d'admission Gatekeeper mentionnant le label manquant ou l'image non autorisée ; le troisième réussit ; le quatrième réussit dans `dev-sandbox` parce que le namespace est listé dans `excludedNamespaces`. Vérifiez que `legacy-bad` n'a pas été supprimé par l'audit : l'audit est en lecture seule. Testez aussi le cas `enforcementAction: warn` en modifiant une contrainte (patch ou ré-apply) : l'objet est créé mais un avertissement apparaît.

### Étape 5 — Tests négatifs de politique et nettoyage

Modifiez temporairement `policies/templates.yaml` pour retirer la condition de registre ou rendre `allowed_image` toujours vrai, réappliquez le template et vérifiez que l'image non autorisée passe : cela montre qu'un template peut être affaibli par erreur. Remettez la version correcte et vérifiez que le refus revient. Conservez les manifestes dans Git et exécutez `kubectl apply --dry-run=server` en CI contre un cluster de test pour détecter les régressions.

```bash
kubectl delete -f policies/constraints.yaml
kubectl delete -f policies/templates.yaml
kubectl delete namespace dev-sandbox
helm uninstall gatekeeper -n gatekeeper-system
kubectl delete namespace gatekeeper-system
kind delete cluster --name tp5
```

**Checklist de réussite**

- [ ] Les templates utilisent `code[].source.version: "v1"` (ou la syntaxe legacy assumée et testée).
- [ ] Les contraintes refusent un Deployment sans labels et un Deployment avec une image non autorisée.
- [ ] Un Deployment conforme est accepté.
- [ ] `legacy-bad` apparaît dans `status.violations` et `status.totalViolations`.
- [ ] Le namespace `dev-sandbox` est exempté et le test le prouve.
- [ ] Les limites sont documentées : audit périodique, pas de mutation, `failurePolicy`, exemptions à contrôler.

## 6.4 Quiz

1. Quelle est la différence entre un `ConstraintTemplate` et une `Constraint` ? Que se passe-t-il si l'on crée une contrainte sans template ?
2. Pourquoi le champ legacy `rego:` ne comprend-il pas `violation contains ... if` ? Comment activer Rego v1 dans un template ?
3. Un auditeur demande la liste complète des violations. Pourquoi `status.violations` peut-il être incomplet et quels champs utiliser ?
4. Quels sont les risques de `failurePolicy: Ignore` et de `enforcementAction: warn` pour un contrôle de sécurité ?
5. Comment un tenant pourrait-il contourner toutes les politiques Gatekeeper via un namespace, et comment réduisez-vous ce risque ?

<details><summary>Réponses</summary>

1. Le `ConstraintTemplate` définit le type de contrainte, le schéma de paramètres et le code Rego ; il crée un CRD. La `Constraint` est une instance de ce type, avec un nom, un périmètre `match` et des paramètres ; c'est elle qui déclenche l'évaluation pour les objets correspondants. Sans template installé, le kind de contrainte n'existe pas et l'API server rejette la création ; un template seul, sans contrainte, n'applique rien.
2. Parce que le champ `rego:` historique charge du Rego v0, où la syntaxe est `violation[{"msg": msg}] { ... }` sans `if` ni `contains`. Pour utiliser Rego v1, placez le code sous `targets[].code[]` avec `engine: Rego` et `source.version: "v1"` (Gatekeeper 3.19+), puis utilisez `violation contains {"msg": msg} if { ... }` sans `import rego.v1`.
3. Parce que la liste `status.violations` est tronquée par `--constraint-violations-limit` (20 par défaut) et ne représente que la dernière passe d'audit. Utilisez `status.totalViolations` pour le total de la passe, `status.auditTimestamp` pour la fraîcheur, et exportez les statuts périodiquement vers un stockage d'audit ; pour une vision temps réel, combinez avec les décisions d'admission et les métriques. Ne prenez pas une liste tronquée pour un inventaire exhaustif.
4. `failurePolicy: Ignore` laisse passer les requêtes si Gatekeeper est indisponible : un incident sur le contrôleur peut ouvrir temporairement l'admission. `enforcementAction: warn` autorise les objets non conformes en émettant seulement un avertissement : les violations ne sont pas bloquées et peuvent s'accumuler. Pour un contrôle critique, utilisez `deny` avec un webhook résilient (plusieurs réplicas, PDB, surveillance) et une procédure d'urgence ; pour le rollout, utilisez `dryrun`/`warn` de façon temporaire et suivie.
5. En posant le label `admission.gatekeeper.sh/ignore` sur son namespace, si celui-ci est autorisé par la configuration (`--exempt-namespace`) et si le tenant a les droits de modifier le namespace ; ou en obtenant une entrée dans `excludedNamespaces` ou dans la `Config` globale. Réduisez le risque par RBAC strict sur les namespaces et les contraintes, revue des exemptions, audit des changements de labels, absence de wildcard, et surveillance des contraintes désactivées ou des namespaces ignorés.

</details>

# Module 7 — Kyverno : politiques Kubernetes natives

> **Objectifs**
>
> - Comprendre le modèle Kyverno et le tournant CEL : `ValidatingPolicy`, `MutatingPolicy`, `GeneratingPolicy`, `ImageValidatingPolicy`.
> - Écrire des politiques avec les types `policies.kyverno.io/v1` et savoir ce qui a changé avec la suppression de `ClusterPolicy` en 1.20.
> - Maîtriser `PolicyException`, les contrôles compensatoires, `PolicyReport`, les actions d'échec et les limites.
> - Tester avec le CLI Kyverno et intégrer les politiques dans un pipeline.
> - Réaliser le TP 6 : validation, mutation, génération, exception, rapports et comparaison avec Gatekeeper.

**Durée** : 4 h · **Prérequis** : modules 5 et 6, Kubernetes, CEL de base ou curiosité · **TP associé** : TP 6.

## 7.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> Vous savez créer un Deployment, un Namespace et lire un `PolicyReport` ou un événement d'admission. Le module utilise Kyverno 1.20 ou plus récent : les anciens `ClusterPolicy` et `Policy` ne sont plus exécutés et le CLI les rejette. Vérifiez `kyverno version` et les CRD installées. Les exemples CEL supposent le moteur Kyverno, pas seulement Kubernetes ValidatingAdmissionPolicy.

| Terme | Définition précise | Piège ou confusion fréquente |
|---|---|---|
| **Kyverno** | Moteur de politiques Kubernetes natif, avec admission, mutation, génération, vérification d'images et rapports | Le réduire à un « clone de Gatekeeper » : il fait aussi de la mutation et de la génération |
| **`ValidatingPolicy`** | Type `policies.kyverno.io/v1` qui valide des ressources ou des payloads JSON avec CEL | Utiliser l'ancien `ClusterPolicy` en 1.20 : il n'est plus exécuté |
| **`MutatingPolicy`** | Type qui modifie les ressources (labels, securityContext, patches) | Croire que la mutation est visible dans Git : elle se produit à l'admission |
| **`GeneratingPolicy`** | Type qui crée des ressources dérivées (ConfigMap, Secret, NetworkPolicy) sur événement | Oublier `synchronize` ou la gestion de suppression des ressources générées |
| **`ImageValidatingPolicy`** | Type dédié à la vérification de signatures et d'attestations d'images | Le confondre avec une simple validation de préfixe d'image : il vérifie des signatures |
| **`validationActions`** | `Deny`, `Audit`, `Warn` : comportement à l'admission | Croire que `Audit` bloque : il enregistre sans refuser |
| **`matchConstraints`** | Sélection des ressources par règles d'admission (groupes, versions, opérations, ressources) | Oublier les ressources cluster-scoped ou les pods gérés par un contrôleur |
| **`autogen`** | Génération automatique de variantes pour les contrôleurs de pods (`Deployment`, `Job`, etc.) | Croire que la politique sur `Pod` couvre les `Deployment` sans `autogen` |
| **`PolicyException`** | Ressource `policies.kyverno.io` qui exempte des ressources d'une politique précise | La créer dans un namespace non autorisé ou sans activer la fonctionnalité : elle est ignorée |
| **Contrôle compensatoire** | Validation CEL dans une exception (`spec.validations`) que la ressource doit satisfaire pour être exemptée | Offrir une exception sans contrepartie : contournement permanent |
| **`PolicyReport`** | CRD `wgpolicyk8s.io/v1alpha2` qui résume les résultats par ressource | Le confondre avec un journal d'audit complet : il est limité à la dernière évaluation |
| **`failurePolicy`** | Comportement du webhook si Kyverno est indisponible (`Fail` ou `Ignore`) | Laisser `Ignore` sur une politique critique sans alerte |
| **CEL** | Common Expression Language : expressions `object`, `has`, `all`, `exists`, `matches` | Écrire du Rego ou du JMESPath dans une politique CEL |

**Analogie** : Kyverno est un portier qui peut à la fois contrôler une entrée (`ValidatingPolicy`), compléter un formulaire manquant (`MutatingPolicy`), créer un badge ou une fiche par défaut (`GeneratingPolicy`) et vérifier les scellés d'un colis (`ImageValidatingPolicy`). Le `PolicyReport` est le registre affiché à l'entrée, et la `PolicyException` est un laissez-passer nominatif qui, idéalement, exige une contrepartie (ticket, isolation réseau). Gatekeeper, lui, est un contrôleur OPA : il contrôle et audite, mais ne complète ni ne crée rien lui-même.

**Enjeu hedge fund** : Kyverno permet de standardiser sans imposer aux équipes de réécrire chaque manifeste : les labels d'équipe et de coût peuvent être ajoutés par mutation, les garde-fous critiques bloqués par validation, les ConfigMaps de référence générés dans chaque namespace. Mais mutation et génération créent des ressources et des comportements « invisibles » dans Git : il faut les tracer, les tester, et éviter que les équipes ne perdent la maîtrise de l'état désiré. Les exceptions doivent rester rares et contrôlées, car une exception trop facile annule la politique.

## 7.1 Architecture et types de politiques

```text
kubectl apply / GitOps / API server
        │
        ├── AdmissionReview ──► [Kyverno admission webhook]
        │        │                  │
        │        │                  ├─ MutatingPolicy   → patch l'objet
        │        │                  ├─ ValidatingPolicy → Deny / Warn / Audit
        │        │                  ├─ ImageValidatingPolicy → signature/attestation
        │        │                  └─ PolicyException → skip contrôlé
        │        │
        │        └── persistance
        │
        ├── [Background controller] ──► GeneratingPolicy, scans, PolicyReports
        └── [Reports controller]   ──► PolicyReport / ClusterPolicyReport
```

**Lecture pas à pas** : à l'admission, l'objet traverse les webhooks de mutation (Kyverno `MutatingPolicy`) puis les webhooks de validation (`ValidatingPolicy`, `ImageValidatingPolicy`). Les politiques en `Deny` refusent l'objet ; en `Warn`, elles l'admettent avec un avertissement ; en `Audit`, elles l'admettent et laissent le rapport signaler l'écart. Les politiques de génération créent des ressources en réaction à un événement, souvent via le contrôleur de fond, et les rapports sont remplis en admission et en arrière-plan. `PolicyException` est évaluée au même moment que la politique référencée pour décider si l'objet est sauté.

### 7.1.1 Le tournant CEL et la fin de `ClusterPolicy`

Kyverno 1.19 a officiellement déprécié les types historiques `ClusterPolicy` et `Policy` (`kyverno.io/v1`) et l'ancienne `PolicyException` (`kyverno.io`). **Kyverno 1.20 les a retirés du moteur** : ils ne s'exécutent plus, dans le contrôleur comme dans le CLI. Les types CEL stables sont :

| Type | Rôle | Variante namespacée |
|---|---|---|
| `ValidatingPolicy` | Valider des ressources Kubernetes ou des payloads JSON | `NamespacedValidatingPolicy` |
| `MutatingPolicy` | Muter des ressources existantes ou nouvelles | `NamespacedMutatingPolicy` |
| `GeneratingPolicy` | Générer/cloner des ressources en réaction à un événement | `NamespacedGeneratingPolicy` |
| `ImageValidatingPolicy` | Vérifier signatures et attestations d'images | `NamespacedImageValidatingPolicy` |
| `DeletingPolicy` | Supprimer des ressources selon un planning ou des critères | `NamespacedDeletingPolicy` |

**Lecture pas à pas** : pour migrer une ancienne politique, utilisez le guide de migration et le CLI (`kyverno migrate` selon votre version) pour convertir les règles, puis testez chaque type CEL séparément. Ne mélangez pas `ClusterPolicy` et types CEL dans un même déploiement en espérant une transition progressive : en 1.20, les anciennes règles sont silencieusement inertes, ce qui donne l'illusion d'une politique active alors qu'elle ne bloque plus rien. Vérifiez les CRD présentes et supprimez les anciens objets après migration.

### 7.1.2 `ValidatingPolicy` : labels et images

```yaml
apiVersion: policies.kyverno.io/v1
kind: ValidatingPolicy
metadata:
  name: require-team-label
spec:
  validationActions:
    - Deny
  matchConstraints:
    resourceRules:
      - apiGroups: ["apps"]
        apiVersions: ["v1"]
        operations: ["CREATE", "UPDATE"]
        resources: ["deployments"]
  validations:
    - expression: >-
        has(object.metadata.labels) &&
        'team' in object.metadata.labels &&
        object.metadata.labels['team'] != ''
      message: "Le Deployment doit porter un label team non vide."
```

```yaml
apiVersion: policies.kyverno.io/v1
kind: ValidatingPolicy
metadata:
  name: require-trusted-images
spec:
  validationActions:
    - Deny
  matchConstraints:
    resourceRules:
      - apiGroups: ["apps"]
        apiVersions: ["v1"]
        operations: ["CREATE", "UPDATE"]
        resources: ["deployments"]
  validations:
    - expression: >-
        object.spec.template.spec.containers.all(c,
          c.image.startsWith('registry.hf.internal/') &&
          !c.image.endsWith(':latest'))
      messageExpression: >-
        "Image non autorisée dans le Deployment " + object.metadata.name
```

**Lecture pas à pas** : `matchConstraints.resourceRules` sélectionne les Deployments créés ou mis à jour. `validations[].expression` doit être vraie pour que l'objet soit accepté ; `has()` évite l'erreur si les labels sont absents, `in` vérifie la présence de la clé et la comparaison refuse la chaîne vide. La seconde politique utilise la macro `all` pour parcourir les conteneurs ; `startsWith`/`endsWith` sont des méthodes CEL sur les chaînes. `messageExpression` produit un message dynamique, plus utile pour l'équipe que le message statique. Pensez à couvrir `initContainers`, `ephemeralContainers`, les `CronJob` et les pods nus : une politique limitée aux Deployments laisse des angles morts.

### 7.1.3 `MutatingPolicy` : compléter plutôt que bloquer

```yaml
apiVersion: policies.kyverno.io/v1
kind: MutatingPolicy
metadata:
  name: add-managed-label
spec:
  matchConstraints:
    resourceRules:
      - apiGroups: ["apps"]
        apiVersions: ["v1"]
        operations: ["CREATE"]
        resources: ["deployments"]
  mutations:
    - patchType: ApplyConfiguration
      applyConfiguration:
        expression: >-
          Object{
            metadata: Object.metadata{
              labels: Object.metadata.labels{
                managed: "kyverno"
              }
            }
          }
```

**Lecture pas à pas** : `ApplyConfiguration` fusionne un objet partiel dans la ressource ; le label `managed: "kyverno"` est ajouté à la création. `JSONPatch` est l'autre mode (RFC 6902), utile pour des chemins précis ou conditionnels. La mutation s'exécute avant la validation dans le webhook ; si une `ValidatingPolicy` exige ce label, elle le verra. Attention aux boucles et aux conflits avec GitOps : Argo CD ou Flux peut voir un écart entre Git et le cluster et tenter de le corriger ; configurez le diff ou ignorez uniquement les champs mutés de façon étroite. Évitez de muter des champs de sécurité critiques sans revue (par exemple ajouter `privileged: true` serait catastrophique).

### 7.1.4 `GeneratingPolicy` : ressources dérivées

```yaml
apiVersion: policies.kyverno.io/v1
kind: GeneratingPolicy
metadata:
  name: generate-default-config
spec:
  evaluation:
    synchronize:
      enabled: true
  matchConstraints:
    resourceRules:
      - apiGroups: [""]
        apiVersions: ["v1"]
        operations: ["CREATE"]
        resources: ["namespaces"]
  variables:
    - name: nsName
      expression: "object.metadata.name"
  generate:
    - template:
        interpolate: cel
        value: |
          apiVersion: v1
          kind: ConfigMap
          metadata:
            name: kyverno-defaults
            namespace: (( variables.nsName ))
          data:
            managed_by: kyverno
```

**Lecture pas à pas** : la politique se déclenche à la création d'un Namespace ; `variables.nsName` capture son nom ; le template YAML (beta) est rendu avec l'interpolation CEL `(( ... ))` ; `generator.Apply` est implicite ici, ou peut être appelé explicitement en mode expression. `synchronize.enabled: true` lie la ressource générée au déclencheur : si le Namespace est supprimé, le ConfigMap l'est aussi ; si le template change, la ressource est mise à jour. Sans synchronisation, la ressource générée vit sa vie. `generateExisting.enabled: true` permettrait de rattraper les Namespaces déjà présents ; utilisez-le avec prudence pour ne pas écraser des ressources existantes.

### 7.1.5 `ImageValidatingPolicy` : signatures et attestations

```yaml
apiVersion: policies.kyverno.io/v1
kind: ImageValidatingPolicy
metadata:
  name: verify-signed-images
spec:
  validationActions: [Deny]
  matchConstraints:
    resourceRules:
      - apiGroups: [""]
        apiVersions: ["v1"]
        operations: ["CREATE", "UPDATE"]
        resources: ["pods"]
  matchImageReferences:
    - glob: "registry.hf.internal/*"
  attestors:
    - name: cosign
      cosign:
        key:
          data: |
            -----BEGIN PUBLIC KEY-----
            ...
            -----END PUBLIC KEY-----
  validationConfigurations:
    mutateDigest: true
    required: true
    verifyDigest: true
  validations:
    - expression: >-
        images.containers.map(image,
          verifyImageSignatures(image, [attestors.cosign])).all(e, e > 0)
      message: "Image non signée par la clé de la plateforme."
```

**Lecture pas à pas** : `matchImageReferences` cible les images du registre interne ; `attestors` déclare la clé publique Cosign (ou une identité keyless et un journal de transparence) ; `validationConfigurations` demande la mutation des tags vers les digests, l'exigence de vérification et la vérification par digest ; `validations` appelle `verifyImageSignatures` sur toutes les images extraites. Pour les attestations (SBOM, provenance), ajoutez `attestations` et `verifyAttestationSignatures`/`extractPayload`. En production, remplacez la clé inline par une référence à un ConfigMap/Secret, épinglez le registre et testez avec une image réellement signée dans un cluster de test ; ne déployez pas ce type sans accès au registre et aux racines de confiance.

## 7.2 Exceptions, rapports et exploitation

### 7.2.1 `PolicyException` et contrôles compensatoires

```yaml
apiVersion: policies.kyverno.io/v1
kind: PolicyException
metadata:
  name: allow-legacy-batch
  namespace: policy-exceptions
spec:
  policyRefs:
    - name: require-team-label
      kind: ValidatingPolicy
  matchConditions:
    - name: match-legacy-batch
      expression: "object.metadata.name == 'legacy-batch' && object.metadata.namespace == 'default'"
  validations:
    - expression: "has(object.metadata.annotations) && 'security.company.com/ticket-id' in object.metadata.annotations"
      message: "L'exception exige une annotation de ticket."
```

**Lecture pas à pas** : l'exception vit dans le namespace autorisé (`policy-exceptions`) ; `policyRefs` désigne la politique CEL et son kind ; `matchConditions` sélectionne les ressources exemptées ; `validations` ajoute des contrôles compensatoires : si l'annotation de ticket manque, l'exception n'est pas accordée et la politique reprend son refus. Les exceptions et contrôles compensatoires sont **désactivés par défaut** dans le chart Helm : activez `features.policyExceptions.enabled=true` et fixez `features.policyExceptions.namespace` à un namespace dédié (ou `*`, à éviter). Le namespace des exceptions ne doit être modifiable que par l'équipe sécurité ; auditez chaque création et fixez une durée de vie. Une exception sans contrôle compensatoire doit être justifiée par un ticket et une date de revue.

### 7.2.2 `PolicyReport` et résultats

Les politiques CEL produisent des résultats dans des `PolicyReport` (namespacés) ou `ClusterPolicyReport` (cluster-scoped), au format `wgpolicyk8s.io/v1alpha2` :

```yaml
apiVersion: wgpolicyk8s.io/v1alpha2
kind: PolicyReport
metadata:
  namespace: default
  name: ...
results:
  - policy: require-team-label
    result: fail
    message: "Le Deployment doit porter un label team non vide."
    source: KyvernoValidatingPolicy
summary:
  pass: 1
  fail: 0
  skip: 1
  warn: 0
  error: 0
```

**Lecture pas à pas** : `result` vaut `pass`, `fail`, `warn`, `error` ou `skip` ; un `skip` peut venir d'une `PolicyException` et indique dans les propriétés l'exception appliquée. `source` identifie le type de politique ; les noms de champs peuvent varier selon la version et le type. Interrogez les rapports avec `kubectl get policyreport -A -o wide` et exportez-les vers votre SIEM ou tableau de bord. Un rapport n'est pas une preuve d'audit immuable : il est écrasé à chaque évaluation ; pour l'archivage, collectez les événements Kubernetes, les métriques et les exports périodiques.

### 7.2.3 `failurePolicy`, haute disponibilité et limites

- **Disponibilité** : Kyverno est un webhook d'admission ; si tous ses pods tombent, la `failurePolicy` décide si les objets critiques passent (`Ignore`) ou sont bloqués (`Fail`). Vérifiez la valeur effective dans les `ValidatingWebhookConfiguration`/`MutatingWebhookConfiguration` générées (`kubectl get validatingwebhookconfigurations | grep kyverno`). Pour les politiques critiques, préférez `Fail` avec une haute disponibilité, des sondes, un PodDisruptionBudget et une alerte ; pour les politiques de confort, `Ignore` peut être acceptable.
- **Timeout** : `webhookConfiguration.timeoutSeconds` (10 s par défaut, 1 à 30 s selon la documentation) borne l'attente d'admission ; un timeout peut déclencher la `failurePolicy`.
- **Mutation non visible dans Git** : documentez les mutations, limitez-les aux champs non critiques et configurez GitOps en conséquence.
- **Génération** : surveillez les ressources générées, les échecs de synchronisation et les suppressions ; une `GeneratingPolicy` peut créer des Secrets ou des ressources en boucle si elle est mal ciblée.
- **Couverture** : `matchConstraints` ne sélectionne que ce que vous déclarez ; les contrôleurs de pods nécessitent `autogen` ou des règles sur les ressources contrôleurs ; les objets créés hors admission (static pods, écritures etcd, sous-ressources) échappent au webhook.
- **Performance** : chaque requête traverse les webhooks ; limitez les politiques coûteuses, utilisez `autogen` pour générer des `ValidatingAdmissionPolicy` exécutées par l'API server quand c'est possible, et mesurez la latence.
- **Pas de politique pour le cloud** : Kyverno peut évaluer des payloads JSON (`evaluation.mode: JSON`), y compris des plans Terraform, mais vos politiques Terraform restent mieux placées dans OPA/Conftest ou dans le pipeline IaC, avec les mêmes tests.

> **En production / hedge fund**
> Activez les exceptions uniquement dans un namespace sécurité dédié, avec RBAC strict, contrôles compensatoires et revue datée. Testez chaque politique CEL avec le CLI Kyverno et un cluster de test avant de la passer en `Deny` ; commencez en `Audit` pour observer les impacts. Surveillez les webhooks (latence, erreurs, disponibilité), les rapports et les événements d'exception. Documentez la matrice politique / type / action / propriétaire : une politique sans propriétaire ni test devient une boîte noire que personne n'ose modifier.

## 7.3 TP 6 — Kyverno : valider, muter, générer, exempter et observer

**Objectif** : dans un cluster kind, déployer Kyverno 1.20+, appliquer une politique de validation, une mutation, une génération et une exception avec contrôle compensatoire, vérifier les refus et les `PolicyReport`, puis comparer avec Gatekeeper.

**Prérequis** : `kind`, `kubectl`, `helm`, accès Internet pour les images ; le CLI `kyverno` optionnel. Le TP utilise les types CEL ; n'utilisez pas d'anciens manifestes `ClusterPolicy`.

### Étape 1 — Cluster, namespaces et installation

```bash
kind create cluster --name tp6
kubectl create namespace policy-exceptions
helm repo add kyverno https://kyverno.github.io/kyverno/
helm repo update
helm search repo kyverno/kyverno --versions | head -5
# Vérifiez la version du chart associée à Kyverno 1.20+ ; exemple ci-dessous avec le chart 3.10.0
helm install kyverno kyverno/kyverno -n kyverno --create-namespace \
  --version 3.10.0 \
  --set features.policyExceptions.enabled=true \
  --set features.policyExceptions.namespace=policy-exceptions \
  --wait
kubectl -n kyverno get pods
kubectl get crd | grep policies.kyverno.io
```

**Lecture pas à pas** : `helm search` affiche les versions disponibles ; adaptez `--version` à la version que vous avez vérifiée (le chart 3.10.0 correspond à Kyverno 1.20.0 au moment de la rédaction). Les valeurs `features.policyExceptions.*` activent les exceptions et limitent leur création au namespace `policy-exceptions`. Vérifiez que les CRD `validatingpolicies`, `mutatingpolicies`, `generatingpolicies`, `imagevalidatingpolicies` et `policyexceptions` du groupe `policies.kyverno.io` sont présentes ; si `kubectl get validatingpolicies` échoue, l'installation ou la version n'est pas la bonne.

### Étape 2 — Appliquer validation, mutation, génération

Créez `policies/` avec les trois politiques des sections 7.1.2, 7.1.3 et 7.1.4 :

```bash
mkdir -p policies manifests
# Copiez require-team-label, require-trusted-images, add-managed-label, generate-default-config
kubectl apply -f policies/
kubectl get validatingpolicies,mutatingpolicies,generatingpolicies
```

**Résultat attendu** : les politiques sont acceptées. Si l'API server signale un schéma inconnu, lisez `kubectl explain validatingpolicy.spec` pour votre version ; les noms de champs exacts peuvent évoluer entre versions mineures, et les exemples utilisent `policies.kyverno.io/v1`.

### Étape 3 — Tester validation, mutation, génération et exception

```bash
# 1) Deployment sans label team : doit être refusé par require-team-label
kubectl apply -f - <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: bad-team
  namespace: default
spec:
  replicas: 1
  selector:
    matchLabels: {app: bad-team}
  template:
    metadata:
      labels: {app: bad-team}
    spec:
      containers:
        - name: app
          image: registry.hf.internal/risk-api:1.4.2
EOF

# 2) Deployment avec team mais image non autorisée : doit être refusé
kubectl apply -f - <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: bad-image
  namespace: default
  labels: {team: trading-platform}
spec:
  replicas: 1
  selector:
    matchLabels: {app: bad-image}
  template:
    metadata:
      labels: {app: bad-image}
    spec:
      containers:
        - name: app
          image: docker.io/nginx:latest
EOF

# 3) Deployment conforme : accepté, et label managed ajouté par mutation
kubectl apply -f - <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: good-app
  namespace: default
  labels: {team: trading-platform}
spec:
  replicas: 1
  selector:
    matchLabels: {app: good-app}
  template:
    metadata:
      labels: {app: good-app}
    spec:
      containers:
        - name: app
          image: registry.hf.internal/risk-api:1.4.2
EOF
kubectl get deployment good-app -o jsonpath='{.metadata.labels}'; echo

# 4) Génération : créer un namespace et vérifier le ConfigMap
kubectl create namespace team-alpha
sleep 5
kubectl -n team-alpha get configmap kyverno-defaults -o yaml

# 5) Exception avec contrôle compensatoire : sans team, avec ticket -> admis
kubectl apply -f - <<'EOF'
apiVersion: policies.kyverno.io/v1
kind: PolicyException
metadata:
  name: allow-legacy-batch
  namespace: policy-exceptions
spec:
  policyRefs:
    - name: require-team-label
      kind: ValidatingPolicy
  matchConditions:
    - name: match-legacy-batch
      expression: "object.metadata.name == 'legacy-batch' && object.metadata.namespace == 'default'"
  validations:
    - expression: "has(object.metadata.annotations) && 'security.company.com/ticket-id' in object.metadata.annotations"
      message: "L'exception exige une annotation de ticket."
EOF

kubectl apply -f - <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: legacy-batch
  namespace: default
  annotations:
    security.company.com/ticket-id: "SEC-1234"
spec:
  replicas: 1
  selector:
    matchLabels: {app: legacy-batch}
  template:
    metadata:
      labels: {app: legacy-batch}
    spec:
      containers:
        - name: app
          image: registry.hf.internal/risk-api:1.4.2
EOF
```

**Résultat attendu** : les deux premiers Deployments sont refusés avec un message Kyverno ; le troisième est créé et porte `managed=kyverno` en plus de `team` ; le namespace `team-alpha` contient le ConfigMap généré ; `legacy-batch` est admis grâce à l'exception et à l'annotation de ticket. Refaites le test avec un Deployment nommé `other-legacy` sans ticket ou avec `legacy-batch` sans annotation : le refus doit revenir, et le message doit mentionner le contrôle compensatoire.

### Étape 4 — PolicyReport et observabilité

```bash
sleep 10
kubectl get policyreport -A
kubectl get policyreport -n default -o yaml
kubectl get clusterpolicyreport -o yaml 2>/dev/null || true
kubectl get validatingwebhookconfigurations | grep kyverno
```

**Lecture pas à pas** : `PolicyReport` agrège les résultats des politiques pour chaque ressource ; cherchez les `fail` pour `bad-team`/`bad-image` (qui n'ont pas été admis, mais leur tentative peut apparaître selon la configuration) et les `skip` pour l'exception. Les objets refusés à l'admission ne sont pas persistés : selon les versions et les politiques, le rapport peut porter sur des ressources existantes ou sur des tentatives ; ne déduisez pas d'un rapport vide qu'aucune tentative n'a eu lieu. Inspectez les webhooks Kyverno pour relever la `failurePolicy` effective et vérifiez que le webhook de validation pointe vers le service Kyverno.

### Étape 5 — Option image, CLI et comparaison

Si vous disposez d'une image signée et de sa clé publique, ajoutez une `ImageValidatingPolicy` de 7.1.5 et testez un Pod avec l'image signée puis une image non signée ; sinon, lisez la politique, vérifiez `kubectl explain imagevalidatingpolicy.spec` et documentez le prérequis (clé, registre, racines de confiance). Avec le CLI Kyverno, testez hors cluster :

```bash
kyverno apply policies/ --resource manifests/ 2>/dev/null || true
kyverno test tests/ 2>/dev/null || true
```

**Lecture pas à pas** : `kyverno apply` évalue des manifestes contre des politiques sans cluster ; `kyverno test` exécute des cas de test déclaratifs (voir la documentation CLI pour le schéma `cli.kyverno.io/v1alpha1` de votre version). Utilisez le CLI dans la CI avant le déploiement, et le cluster pour tester l'admission réelle, les exceptions et les rapports.

### Étape 6 — Comparaison Gatekeeper et nettoyage

Rédigez un tableau comparatif à partir de vos observations : langage (Rego/OPA vs CEL), validation, mutation, génération, vérification d'images, exceptions, rapports, facilité de migration, dépendance à l'écosystème. Discutez le cas d'un fonds qui utilise déjà OPA/Conftest pour Terraform : Gatekeeper réutilise Rego et OPA, Kyverno excelle pour la mutation et la génération Kubernetes. Les deux peuvent coexister, mais imposez un ordre clair, des tests et une matrice de responsabilités pour éviter les conflits et les doubles refus.

```bash
kubectl delete -f policies/ --ignore-not-found
kubectl delete policyexception allow-legacy-batch -n policy-exceptions --ignore-not-found
kubectl delete namespace team-alpha --ignore-not-found
helm uninstall kyverno -n kyverno
kubectl delete namespace kyverno policy-exceptions --ignore-not-found
kind delete cluster --name tp6
```

**Checklist de réussite**

- [ ] Kyverno 1.20+ est installé et les CRD `policies.kyverno.io/v1` sont présentes.
- [ ] Aucune politique `ClusterPolicy` ou `Policy` legacy n'est utilisée.
- [ ] Validation : refus d'un Deployment sans `team` et d'une image non autorisée.
- [ ] Mutation : le Deployment conforme reçoit le label `managed`.
- [ ] Génération : le ConfigMap est créé dans le nouveau namespace.
- [ ] Exception : `legacy-batch` avec ticket est admis, sans ticket il est refusé.
- [ ] Les `PolicyReport` sont consultés et les webhooks inspectés.
- [ ] Les limites et la comparaison avec Gatekeeper sont documentées.

## 7.4 Quiz

1. Pourquoi une ancienne `ClusterPolicy` peut-elle donner l'impression de fonctionner après une mise à jour vers Kyverno 1.20 ? Que vérifier immédiatement ?
2. Quelle est la différence entre `validationActions: [Deny]`, `Warn` et `Audit` ? Dans quel ordre les déployer ?
3. Comment une `PolicyException` peut-elle être limitée pour ne pas devenir un contournement permanent ? Quels mécanismes d'installation faut-il activer ?
4. Pourquoi une mutation Kyverno peut-elle créer un conflit avec Argo CD ou Flux ? Comment le gérer ?
5. Citez trois différences structurantes entre Gatekeeper et Kyverno et un critère de choix pour un hedge fund.

<details><summary>Réponses</summary>

1. Parce que les CRD legacy peuvent encore être présentes et accepter des objets, mais le moteur Kyverno 1.20 ne les exécute plus et le CLI les rejette : la politique semble déployée mais ne bloque rien. Vérifiez immédiatement les types de politiques utilisés (`kubectl get clusterpolicies,validatingpolicies,mutatingpolicies,generatingpolicies -A`), les CRD installées, les logs/statuts et le résultat d'un test d'admission sur une ressource non conforme. Migrez vers les types `policies.kyverno.io/v1` et supprimez les anciens objets.
2. `Deny` refuse l'objet à l'admission ; `Warn` l'admet en renvoyant un avertissement ; `Audit` l'admet et laisse le résultat dans les rapports. Pour un déploiement progressif, commencez par `Audit` pour observer l'existant et les tentatives, passez à `Warn` pour communiquer, puis à `Deny` pour les contrôles critiques après correction des ressources et tests. Les exceptions et la `failurePolicy` doivent être alignées avec cette progressivité.
3. En activant `features.policyExceptions.enabled=true` et en limitant `features.policyExceptions.namespace` à un namespace sécurité dédié ; en exigeant des `matchConditions` étroites, des contrôles compensatoires (`spec.validations` : ticket, isolation réseau, etc.), une revue datée, un propriétaire et une expiration. Auditez les créations/modifications d'exceptions et vérifiez les résultats `skip` dans les rapports. Sans l'activation, les exceptions sont ignorées.
4. Parce que la mutation modifie l'objet à l'admission alors que Git contient l'objet non muté : GitOps voit une différence et peut tenter de la corriger à chaque réconciliation. Configurez le diff côté Argo CD/Flux (Server-Side Diff ou `ignoreDifferences` étroites), ou limitez les mutations aux champs que GitOps sait ignorer ; évitez les mutations qui changent en boucle un champ géré par Git. Documentez la mutation et testez le comportement de reconciliation.
5. (1) Langage et écosystème : Gatekeeper s'appuie sur OPA/Rego, réutilisable hors Kubernetes avec Conftest ; Kyverno s'appuie sur CEL et vise Kubernetes. (2) Capacités : Gatekeeper valide et audite (pas de mutation native), Kyverno valide, mute, génère, vérifie les images et gère la suppression. (3) Exceptions et rapports : Gatekeeper utilise `Constraint`/`status.violations`, `excludedNamespaces` et `Config` ; Kyverno utilise `PolicyException` avec contrôles compensatoires et `PolicyReport`. Critère : un fonds déjà investi dans OPA pour Terraform peut choisir Gatekeeper pour l'admission Kubernetes ; s'il a besoin de mutation, de génération ou de vérification d'images, Kyverno est plus adapté, à condition de maîtriser les effets de bord et la migration CEL.

</details>

# Module 8 — Projet : plateforme IaC et politiques en production

> **Objectifs**
>
> - Concevoir une plateforme IaC complète pour un fonds : dépôts, environnements, états, identités, pipeline et politiques.
> - Justifier les choix d'architecture (OpenTofu/Terraform, OPA/Conftest, Gatekeeper/Kyverno) et leurs compromis.
> - Définir le cycle de vie des politiques, les exceptions, la détection de dérive et la réponse à incident.
> - Produire les livrables du projet final : architecture, politiques, pipeline, runbooks, registre des risques et preuves d'audit.
> - Évaluer la maturité de la plateforme et proposer une feuille de route réaliste.

**Durée** : 6 h de projet encadré + travail personnel · **Prérequis** : modules 1 à 7 · **Livrable** : dossier d'architecture et dépôt de démonstration.

## 8.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> Vous avez réalisé les six TP ou savez les refaire sans guide. Le projet ne nécessite aucun compte cloud payant : la démonstration s'exécute localement (OpenTofu/Terraform avec backend local chiffré ou backend de lab, OPA/Conftest, kind pour Kubernetes). Les exemples AWS sont des modèles ; adaptez-les à votre fournisseur réel. Vérifiez les versions de tous les outils et épinglez-les dans le dépôt.

| Terme | Définition précise | Piège ou confusion fréquente |
|---|---|---|
| **Plateforme IaC** | Capacité socio-technique qui permet de décrire, valider, approuver et appliquer l'infrastructure de façon reproductible et auditée | La réduire à un dépôt Terraform ; elle inclut identités, pipeline, politiques, runbooks et preuves |
| **Blast radius** | Périmètre maximal d'impact d'une erreur ou compromission | Mettre tous les environnements dans un seul état ou un seul rôle apply |
| **Promotion** | Faire passer un changement validé d'un environnement à l'autre par version/artefact | Copier manuellement des fichiers ou réappliquer un plan d'un environnement à l'autre |
| **Séparation plan/apply** | Plan en lecture, revue et politiques, puis apply du plan exact dans un environnement protégé | Replanifier pendant l'apply ou approuver une branche sans lier le hash du plan |
| **Politique bloquante** | Règle dont l'échec empêche le déploiement | Déployer directement en `Deny` sans phase d'observation |
| **Exception** | Dérogation nominative, motivée, datée et revue | Liste d'exemptions sans expiration ni propriétaire |
| **Dérive** | Écart entre code/état et réalité | Corriger à la main sans ticket ni mise à jour du code |
| **Runbook** | Procédure opérationnelle testée pour un scénario donné | Document théorique jamais répété, sans commandes ni critères de sortie |
| **Break-glass** | Procédure d'urgence exceptionnelle, tracée et révoquée après usage | Compte administrateur permanent partagé |
| **Preuve d'audit** | Élément vérifiable reliant un changement à une identité, une approbation, un plan et un résultat | Capture d'écran non horodatée ou log contenant des secrets |
| **SLO de plateforme** | Objectif mesurable : délai de plan, disponibilité du webhook, délai de résolution de dérive | Mesurer seulement le nombre de commits ou de politiques |
| **Maturité** | Niveau de maîtrise : manuel, répétable, gouverné, optimisé | Sauter des étapes en achetant un outil sans processus |

**Analogie** : une plateforme IaC est une chambre de compensation. Le dépôt est le registre des ordres, le pipeline est le circuit de validation et d'exécution, les politiques sont les limites de risque, les identités OIDC sont les badges temporaires, et les preuves d'audit sont les confirmations conservées. Une limite de risque mal réglée bloque des ordres légitimes ; une limite absente laisse passer une position non autorisée. La qualité vient de la séparation des rôles et de la répétition contrôlée, pas de la vitesse d'exécution.

**Enjeu hedge fund** : la plateforme doit tenir trois promesses simultanées : **rapidité** pour les équipes de recherche et de trading, **sécurité** pour les actifs et les données, **preuve** pour la conformité et les auditeurs. Un fonds ne peut pas se permettre qu'une modification manuelle en console échappe au contrôle, ni qu'un pipeline bloqué empêche une correction de risque pendant un incident. L'architecture doit donc prévoir le chemin normal, les exceptions contrôlées, la détection de dérive et les procédures d'urgence testées.

## 8.1 Architecture cible

### 8.1.1 Dépôts et frontières

```text
platform-iac/                       (dépôt principal, revu par CODEOWNERS)
├── modules/                        modules réutilisables et testés
│   ├── network/  storage/  k8s-baseline/  observability/
├── envs/
│   ├── dev/                        root module + backend de lab + encryption.tf
│   ├── staging/                    root module, état séparé
│   └── prod/                       root module, compte et état séparés, approbation renforcée
├── policies/
│   ├── terraform/                  Rego pour plans JSON + tests + fixtures
│   └── kubernetes/                 Gatekeeper et/ou Kyverno + tests + exceptions
├── pipelines/                      workflows CI/CD épinglés par SHA/digest
├── tests/                          tests de modules, tests de politiques, tests d'intégration
└── docs/
    ├── adr/                        décisions d'architecture
    ├── runbooks/                   runbooks testés
    ├── threat-model.md             menaces et contrôles
    └── evidence/                   modèles de preuves et rapports d'audit
```

**Lecture pas à pas** : les modules sont la seule bibliothèque partagée ; les environnements sont des racines minces qui choisissent les versions et les paramètres. Un changement de module est revu par les propriétaires du module et de la sécurité ; un changement de paramètre de production est revu par l'équipe plateforme et, si critique, par le risk owner. Les politiques Terraform vivent à côté du code qu'elles contrôlent ; les politiques Kubernetes peuvent vivre dans un dépôt séparé si une équipe sécurité les administre, mais leur version déployée doit être tracée.

### 8.1.2 Environnements, états et identités

| Environnement | Usage | État | Identité apply | Approbation | Politiques |
|---|---|---|---|---|---|
| **dev** | expérimentation, tests de modules | état local chiffré ou backend dédié | rôle dev limité | automatique possible | `Audit`/`Warn` pour les nouvelles règles |
| **staging** | pré-production, tests d'intégration et de charge | backend dédié, clé KMS dédiée | rôle staging | revue équipe | `Deny` sur sécurité, `Audit` sur nouveautés |
| **prod** | trading, risque, données de production | backend prod, compte séparé, verrouillage, versioning, sauvegarde | rôle apply prod, session courte, environnement protégé | revue + approbation liée au hash du plan | `Deny` sur contrôles critiques, exceptions datées |

**Lecture pas à pas** : chaque environnement possède une clé d'état, un bucket, un rôle et un chemin de plan distincts. Les rôles sont fédérés par OIDC : `plan` lit l'état et les ressources, `apply` écrit dans le périmètre de l'environnement, `drift` lit uniquement. Aucun rôle ne doit cumuler apply prod et administration IAM globale. Les comptes cloud de production sont séparés de la CI et des environnements de développement ; les politiques d'organisation (SCP, Azure Policy, etc.) constituent une seconde barrière si le pipeline est contourné.

Le backend de production combine chiffrement côté stockage (SSE-KMS), versionnement et verrouillage (DynamoDB ou verrouillage natif selon la version), accès journalisé. Si vous utilisez OpenTofu, ajoutez le chiffrement client d'état et de plan pour que même un lecteur du bucket ne voie pas les secrets. Testez la restauration d'un état sauvegardé et la perte de clé : une sauvegarde jamais restaurée n'est pas une sauvegarde.

### 8.1.3 Pipeline de bout en bout

```text
PR
 ├─ lint / fmt / validate (HCL)
 ├─ tests modules (tofu test) et tests politiques (opa test, conftest verify)
 ├─ plan (rôle lecture, sans apply)
 ├─ politiques sur plan JSON (Conftest/OPA) → bloquant
 └─ revue humaine + commentaire du plan
        │ merge sur main
        ▼
plan de release (même code, même lock) → artifact chiffré + hash + métadonnées
        │
        ▼
approbation (identité, ticket, hash du plan) ──► apply du plan exact (rôle apply)
        │
        ├─ vérifications post-apply (santé, politiques K8s, rapports)
        └─ journal d'audit (commit, run, rôle, hash, approbateur, résultat)
        │
        ▼
drift planifié (rôle lecture) ──► alerte / ticket ──► revue ──► correction par le chemin normal
```

**Lecture pas à pas** : la CI ne doit jamais utiliser de clé statique longue durée. Le job de plan s'exécute avec une identité de lecture et sans droit d'écriture sur l'infrastructure ; le job d'apply s'exécute dans un environnement protégé, après approbation, avec une identité distincte. Les politiques s'exécutent avant l'approbation et sur l'artifact de plan qui sera appliqué ; si le plan change, le hash change et l'approbation est invalide. Le drift est un job séparé, planifié, qui n'applique rien automatiquement : il alerte et crée un ticket.

### 8.1.4 Défense en profondeur Kubernetes

Choisissez **un moteur principal** d'admission pour éviter les conflits, ou définissez une matrice claire si vous combinez Gatekeeper et Kyverno. Gatekeeper est naturel si votre organisation investit dans OPA/Rego et veut réutiliser les mêmes politiques pour Terraform et Kubernetes ; Kyverno est plus adapté si vous avez besoin de mutation, de génération, de vérification d'images ou de politiques CEL proches de Kubernetes. Dans les deux cas :

- déployez en `Audit`/`dryrun` d'abord, mesurez les violations, corrigez les manifestes, puis passez en `Deny` ;
- séparez les politiques critiques (images, privilèges, exposition) des politiques de convention (labels, annotations) ;
- limitez les exemptions et exigez des contrôles compensatoires ou des dates de revue ;
- exportez les rapports/statuts vers un stockage d'audit et alertez sur les échecs de webhook ;
- testez les politiques hors cluster (CLI, `gator`, `opa test`) et dans un cluster de test avant la production.

## 8.2 Cycle de vie des politiques et des exceptions

1. **Proposition** : une exigence (interne, réglementaire, incident) est traduite en politique avec un propriétaire, un objectif, un périmètre et un mode d'échec souhaité.
2. **Implémentation** : politique Rego ou CEL + tests positifs et négatifs + fixtures réalistes anonymisées. Revue par sécurité et par l'équipe qui devra l'appliquer.
3. **Observation** : déploiement en mode non bloquant (`dryrun`, `Audit`, `Warn`). Mesure des faux positifs, des impacts et du temps de réponse.
4. **Application** : passage en bloquant avec une date, une communication et une procédure d'exception. Les contrôles critiques sont bloquants ; les contrôles de style restent en avertissement.
5. **Exploitation** : revue trimestrielle des violations, des exceptions et des politiques devenues obsolètes. Toute exception a un ticket, un propriétaire, une justification et une date d'expiration.
6. **Retrait** : une politique qui ne correspond plus à une exigence est retirée avec son historique, pas laissée en place « au cas où ».

Les exceptions doivent être **rares, visibles et temporaires**. Une exception permanente sans date est une politique supprimée par un autre moyen. Prévoyez un rapport mensuel des exceptions actives et expirées, et un test CI qui échoue si une exception n'a pas de ticket ou a dépassé sa date.

## 8.3 Projet final — « Helios » : plateforme IaC et politiques pour un fonds

### 8.3.1 Contexte et contraintes

Un fonds de taille moyenne gère deux environnements cloud (recherche et production de trading), un cluster Kubernetes de production et des clusters de développement. Les équipes déploient aujourd'hui avec des scripts et des modifications manuelles en console ; les auditeurs demandent une piste d'audit par changement, les risk owners veulent empêcher les ressources non chiffrées et les images non maîtrisées, et la direction veut réduire le temps de mise en production sans augmenter le risque. Le budget cloud du projet est nul : la démonstration doit tourner localement.

**Hypothèses** : vous pouvez choisir OpenTofu ou Terraform (justifiez), OPA/Conftest pour les plans, et Gatekeeper ou Kyverno pour Kubernetes (justifiez et indiquez les limites). Le rapport final est un dossier Markdown et un dépôt de démonstration ; aucune donnée réelle, aucun secret réel.

### 8.3.2 Livrables attendus

| Livrable | Contenu attendu | Critères d'évaluation |
|---|---|---|
| **D1 — Menaces et risques** | Cartographie des actifs, flux, acteurs, menaces (état, CI, identités, politiques, K8s), registre des risques avec probabilité/impact/mitigation | Couverture complète, scénarios réalistes, contrôles reliés aux menaces |
| **D2 — Dépôt IaC** | Modules réutilisables, deux environnements (dev/prod), état séparé, backend modèle chiffré/verrouillé, versionnement des providers/modules | Reproductibilité, absence de secrets, séparation des environnements, tests de modules |
| **D3 — Politiques Terraform** | Politiques Rego pour tags, chiffrement, régions, et au moins une politique d'approbation/exposition ; tests `opa test`/`conftest verify` ; fixtures | Couverture positif/négatif, messages actionnables, intégration au plan |
| **D4 — Politiques Kubernetes** | Validation (labels, images), mutation ou génération, `PolicyReport`/audit, exception justifiée et contrôlée | Choix du moteur justifié, refus effectif, audit de l'existant, limites documentées |
| **D5 — Pipeline sécurisé** | Workflow OIDC plan/apply/drift, rôles séparés, artifact hashé, approbation liée au hash, journal d'audit | Moindre privilège, séparation des devoirs, preuve du hash, absence de clé statique |
| **D6 — État, secrets et résilience** | Stratégie de chiffrement, rotation, sauvegarde/restauration, accès et journalisation, procédure de perte de clé | Procédures testables, chiffrement de bout en bout, restauration documentée |
| **D7 — Runbooks et RACI** | Runbooks : dérive, plan bloqué, secret exposé, pipeline compromis, Incident K8s, rollback, break-glass ; matrice RACI | Commandes exactes, critères de sortie, rôles clairs, procédure d'urgence testée |
| **D8 — Preuves et métriques** | Modèle de dossier d'audit, journaux, KPI/SLO, tableau de bord, feuille de route de maturité 90 jours | Traçabilité, métriques pertinentes, plan réaliste et priorisé |
| **D9 — Soutenance et démo** | 20 min de présentation + démo locale du pipeline et des politiques, réponses aux questions | Clarté, cohérence, capacité à défendre les compromis |

### 8.3.3 Déroulé conseillé (4 semaines)

- **Semaine 1** : cadrage, D1, squelette du dépôt, choix d'outils et ADR, modules et environnements (D2).
- **Semaine 2** : politiques Terraform et tests (D3), pipeline plan/apply/drift et preuves (D5), stratégie état/secrets (D6).
- **Semaine 3** : politiques Kubernetes et rapports (D4), runbooks et RACI (D7), tests de scénarios d'incident.
- **Semaine 4** : dossier d'audit et métriques (D8), répétition de la démo, soutenance (D9), corrections.

### 8.3.4 Grille d'évaluation (100 points)

| Critère | Points |
|---|---:|
| Architecture, séparation des environnements et justification des choix (D2, ADR) | 20 |
| Sécurité de la chaîne : OIDC, état, secrets, plan/apply, preuves (D5, D6) | 20 |
| Qualité des politiques Terraform et K8s, tests et couverture (D3, D4) | 20 |
| Détection de dérive, runbooks, réponse à incident et RACI (D7) | 15 |
| Risques, conformité et preuves d'audit (D1, D8) | 15 |
| Soutenance, démo et clarté des compromis (D9) | 10 |

**Seuil de réussite** : 70/100, avec au moins 60 % dans chacun des trois premiers critères. Un pipeline qui applique sans approbation liée au plan, ou une politique qui n'est jamais testée négativement, plafonne la note de sécurité à 10/20.

## 8.4 Opérations : dérive, incidents et amélioration continue

### 8.4.1 Répondre à une dérive

1. **Détecter** : le job de drift renvoie `2` ; l'alerte contient l'environnement, le hash du plan et le résumé des changements (sans secrets).
2. **Qualifier** : changement d'urgence légitime, action manuelle non autorisée, bug de provider ou changement externe ? Créer un ticket et identifier l'auteur ou la source via les logs d'audit cloud.
3. **Contenir** : si la dérive est malveillante ou dangereuse, révoquer les identités concernées, isoler la ressource et appliquer la procédure d'incident.
4. **Réconcilier** : soit reporter le changement dans le code (PR, plan, approbation, apply), soit restaurer l'état désiré par le chemin normal. Ne jamais lancer un apply de correction sans revue, sauf procédure d'urgence documentée.
5. **Apprendre** : mettre à jour les contrôles (politique, IAM, alerte), documenter dans le registre des incidents et vérifier que la dérive ne réapparaît pas.

### 8.4.2 Scénarios d'incident à préparer

| Scénario | Premiers gestes | Preuve / sortie |
|---|---|---|
| **Secret dans l'état ou un artifact** | Révoquer et tourner le secret, restreindre l'accès au stockage, identifier la fuite via logs, nettoyer les versions si possible | Rapport d'incident, secret tourné, accès corrigés |
| **Pipeline compromis** | Désactiver les workflows, révoquer les rôles OIDC/sessions, examiner les runs et artifacts, faire tourner les secrets | Chronologie, portée, corrections de permissions |
| **État corrompu ou perdu** | Stopper les applies, restaurer depuis une version/sauvegarde, vérifier la cohérence avec les ressources réelles, réconcilier | Restauration testée, écart documenté |
| **Webhook d'admission indisponible** | Vérifier pods, `failurePolicy`, métriques, basculer en procédure d'urgence si nécessaire, rétablir la haute disponibilité | Post-mortem, SLO, plan de capacité |
| **Politique qui bloque la production à tort** | Exception temporaire contrôlée ou retrait de la règle, ticket, correction de la politique, test de non-régression | Exception tracée, politique corrigée et testée |
| **Dérive détectée** | Qualifier, contenir, réconcilier par le code, mettre à jour les détections | Ticket, plan/apply approuvé, drift revenu à 0 |

**Lecture pas à pas** : chaque runbook doit contenir le déclencheur, les rôles, les commandes exactes (avec les noms de rôles/espaces réservés), les critères de sortie, les communications et la révocation des accès temporaires. Testez au moins le runbook de dérive et celui de perte d'état dans un environnement de lab ; un runbook non testé est une hypothèse.

### 8.4.3 Métriques et SLO

- **Délai de plan** et taux d'échec de plan ; **délai entre plan et apply**.
- **Taux de dérive** : nombre d'environnements avec drift > 0, ancienneté de la dérive.
- **Violations de politiques** par règle et par environnement ; **exceptions actives** et **exceptions expirées**.
- **Disponibilité et latence** des webhooks Gatekeeper/Kyverno ; **pods prêts**, taux d'erreur.
- **Accès à l'état** : lectures inhabituelles, échecs d'autorisation, accès hors pipeline.
- **Temps de résolution** des incidents et des tickets de politique ; **couverture des tests** des modules et politiques.

> **En production / hedge fund**
> Publiez un tableau de bord unique plateforme/sécurité avec les SLO et les alertes. Revoyez chaque mois les exceptions et chaque trimestre les politiques et les rôles. Liez chaque changement à un ticket et chaque incident à un post-mortem sans blâme. La conformité DORA/NIS2/CRA n'est pas un document séparé : elle se démontre par les journaux, les revues, les tests de restauration et les procédures d'urgence que la plateforme produit en fonctionnement normal.

## 8.5 Maturité et feuille de route

| Niveau | Caractéristiques | Risque typique |
|---|---|---|
| **1 — Manuel** | Console, scripts locaux, pas d'état partagé fiable | Dérive permanente, secrets exposés |
| **2 — Répétable** | IaC versionné, état distant, plan/apply de base | Identités larges, politiques absentes ou non testées |
| **3 — Gouverné** | OIDC, plan/apply séparés, politiques testées, audit, drift | Exceptions non maîtrisées, résilience limitée |
| **4 — Optimisé** | SLO, automatisation contrôlée, tests de chaos/restauration, amélioration continue | Complexité à documenter et à maintenir |

**Feuille de route 90 jours type** : jours 1–30, état distant chiffré, lock, modules, OIDC et pipeline plan/apply ; jours 31–60, politiques Terraform et Kubernetes en mode observation, tests, journal d'audit ; jours 61–90, passage en bloquant sur les contrôles critiques, drift planifié, runbooks testés, tableau de bord et revue des exceptions.

## 8.6 Quiz

1. Pourquoi un seul rôle apply pour dev et prod est-il un anti-pattern ? Quelles alternatives proposez-vous ?
2. Un auditeur demande la preuve qu'un changement prod a été revu. Quels éléments devez-vous pouvoir fournir et comment sont-ils reliés ?
3. Une nouvelle politique de chiffrement génère 40 % de faux positifs en production. Quelle démarche suivez-vous avant de la rendre bloquante ?
4. Comment répondez-vous à une dérive détectée en production sans casser l'activité de trading ?
5. Quelle différence faites-vous entre sauvegarde de l'état et capacité de restauration ? Comment testez-vous cette dernière ?

<details><summary>Réponses</summary>

1. Parce qu'une erreur, un bug de pipeline ou une compromission du rôle donne un accès en écriture aux deux environnements, et qu'aucune séparation de comptes, d'états ou d'approbations n'arrête le blast radius. Il faut des identités distinctes par environnement, idéalement des comptes cloud séparés, des rôles OIDC `plan`/`apply`/`drift` par environnement, des environnements CI protégés et des approbations liées au hash du plan pour la production.
2. Le commit et le diff revus, le ticket de changement, le plan exact (ou son hash et l'artifact chiffré), l'identité du job et le rôle utilisé (session OIDC), l'identité de l'approbateur et l'horodatage, le résultat de l'apply et les journaux cloud, ainsi que les résultats des politiques. Ces éléments sont reliés par le hash du plan, l'identifiant du run et le numéro de ticket ; ils sont conservés dans un stockage d'audit inaccessible en écriture aux équipes et sans secrets.
3. On la déploie en `dryrun`/`Audit`, on analyse les violations et les faux positifs avec les équipes concernées, on corrige les politiques, les templates, les fixtures ou les ressources légitimes, on ajoute des exceptions temporaires et contrôlées si nécessaire, puis on passe en `Warn`/observation, et enfin en `Deny` après communication et tests de non-régression. On garde une trace des décisions et on mesure l'impact avant et après.
4. On qualifie la dérive (légitime, erreur ou malveillante), on crée un ticket, on vérifie les journaux d'audit, on contenant si nécessaire (révocation d'identités, isolement de la ressource), puis on réconcilie par le code avec un plan revu et approuvé, ou par la procédure d'urgence documentée si l'activité est menacée. On ne corrige pas à la main en boucle et on ne lance pas un apply automatique non revu ; on met à jour détection et politique pour éviter la récidive, et on documente l'incident.
5. La sauvegarde est la copie de l'état (versionnée, chiffrée, hors site) ; la restauration est la capacité prouvée à retrouver un état cohérent, avec la bonne clé, dans un délai acceptable, et à réconcilier les ressources réelles. On la teste en lab ou en exercice : simuler une perte d'état, restaurer une version antérieure, vérifier le déchiffrement et exécuter un plan de contrôle sans apply. Le test doit être répété et documenté ; une sauvegarde jamais restaurée peut être inutilisable.

</details>

# À retenir — IaC & Policy as Code

Cette fiche condense le cours pour réviser avant un entretien, un audit ou un incident d'infrastructure. Elle relie code, état, plan, identité et politique à la preuve attendue. Elle ne remplace pas les TP : lire un vrai plan, provoquer une dérive et faire échouer une politique ancrent la méthode.

## Les notions expliquées simplement

### 1. IaC, idempotence et dérive
L'IaC (Infrastructure as Code) décrit l'état désiré de l'infrastructure dans du code versionné plutôt que par une suite de scripts manuels. L'idempotence garantit que réappliquer le code produit le même état final, comme une recette qui redonne toujours le même plat, et la dérive (drift) est l'écart entre le code, l'état et la réalité. **Pourquoi ça compte en production/hedge fund :** corriger une ressource à la main sans ticket recrée l'écart et rend le prochain `apply` surprenant, voire dangereux sur des environnements de trading.

### 2. État, plan et lockfile
L'état (`tfstate`) est le fichier qui associe les ressources réelles aux objets du code, le plan est la photo des changements calculés, et le lockfile fige les versions des providers. L'état et le plan contiennent souvent identifiants, clés et chaînes de connexion, et `sensitive = true` ne masque que l'affichage, pas le contenu stocké. **Pourquoi ça compte en production/hedge fund :** un état ou un plan committé fuit des secrets ; il faut un backend distant chiffré, verrouillé, versionné, sauvegardé et un plan hashé, revu puis appliqué tel quel.

### 3. Modules, environnements et workspaces
Un module regroupe du code réutilisable et versionné, tandis qu'un environnement (dev, prod) doit être isolé par compte, backend, rôle et approbation. Un workspace partage le même backend et n'est donc pas une frontière de sécurité, comme deux tiroirs dans le même coffre. **Pourquoi ça compte en production/hedge fund :** séparer réellement dev et prod évite qu'un plan calculateur ou mal ciblé modifie les ressources de production, et les modules versionnés limitent les régressions.

### 4. Identité CI courte avec OIDC
OIDC (OpenID Connect) permet à un job de CI d'échanger un jeton éphémère contre un rôle cloud temporaire, sans clé longue durée stockée dans le dépôt. La trust policy doit restreindre l'émetteur, l'audience (`aud`) et le sujet (`sub`, souvent lié au dépôt, à la branche ou au job), comme un videur qui vérifie le nom du club, la date et le bracelet exact. **Pourquoi ça compte en production/hedge fund :** séparer les rôles plan et apply, limiter `id-token: write` au job concerné et ne jamais exécuter une PR non fiable avec ce droit empêche une usurpation de rôle.

### 5. OPA, Rego et Conftest
OPA (Open Policy Agent) est un moteur de politique qui sépare la décision (écrite en Rego) de son intégration dans la CI, l'admission ou l'API ; Conftest applique ces politiques à des YAML, du HCL ou des plans JSON. C'est un contrôle qualité qui vérifie les mêmes règles partout, comme une check-list unique pour toutes les portes. **Pourquoi ça compte en production/hedge fund :** contrôler au plus tôt sur le plan JSON bloque les erreurs avant l'apply, puis l'admission et l'audit couvrent ce qui entre et ce qui existe déjà.

### 6. Pièges de Rego
En Rego, `default allow := false` impose le refus par défaut et `deny contains msg if` accumule les messages de refus au lieu de s'arrêter au premier. `not` est vrai sur un champ absent ou indéfini, et `after` peut être `null` après une destruction, donc on vérifie `is_object(after)` avant de raisonner. Les tests `opa test` sur fixtures valides et invalides servent de garde-fous, comme des cas de test unitaires pour une règle métier. **Pourquoi ça compte en production/hedge fund :** une politique non testée produit des faux positifs ou des angles morts, et une règle implicite peut laisser passer exactement le changement qu'elle devait bloquer.

### 7. Gatekeeper
Gatekeeper est un webhook Kubernetes qui utilise OPA : le `ConstraintTemplate` contient la logique Rego v1 et la `Constraint` fixe paramètres, `match` et `enforcementAction` (`deny`, `warn` ou `dryrun`). Sans contrainte, aucun contrôle n'est actif ; l'audit est périodique et `status.violations` est tronqué à 20 éléments, il faut donc lire `totalViolations`. **Pourquoi ça compte en production/hedge fund :** un `dryrun` permanent donne une fausse conformité, `failurePolicy` mal réglé peut bloquer ou laisser passer le cluster, et Gatekeeper ne mute ni ne génère de ressources.

### 8. Kyverno et PolicyException
Kyverno est un moteur de politique Kubernetes CEL-first (CEL, Common Expression Language) qui valide, mute, génère et vérifie aussi les images. En version 1.20, les anciens `ClusterPolicy` et `Policy` ne s'exécutent plus : on utilise `ValidatingPolicy`, `MutatingPolicy`, `GeneratingPolicy` et `ImageValidatingPolicy`, avec `validationActions` pour distinguer Deny, Audit et Warn. Une `PolicyException` doit être activée, rangée dans un namespace dédié, datée et compensée. **Pourquoi ça compte en production/hedge fund :** mutation et génération créent un état invisible dans Git, et une exception trop large ou sans expiration contourne durablement le contrôle.

### 9. GitOps et dérive
GitOps fait de Git la source de vérité : un contrôleur réconcilie en continu le cluster avec le dépôt, et `selfHeal` corrige automatiquement les écarts. Un `apply` urgent reste possible mais doit être journalisé puis régularisé dans Git, car la réconciliation peut sinon masquer la modification. **Pourquoi ça compte en production/hedge fund :** une dérive se corrige par une PR et un plan revu, pas dans une console, ce qui garde une trace attribuable et réversible.

### 10. Exceptions et preuve d'exploitation
Une exception est une dérogation nominative, motivée, datée, compensée et revue, le plus souvent limitée dans le temps. La preuve d'exploitation combine politiques versionnées, rapports d'audit, SLO (Service Level Objective, objectif de niveau de service) du webhook, dérogations et tests de restauration de l'état et des sauvegardes. **Pourquoi ça compte en production/hedge fund :** DORA, NIS2 et CRA exigent des journaux, une détection et des preuves ; sans cette chaîne, un audit ou un post-mortem ne peut pas distinguer une erreur d'une intrusion.

## L'essentiel en 10 idées

1. **IaC décrit un état désiré, pas une suite de scripts.** Code versionné, état et plan forment la vérité ; l'idempotence exige que réappliquer produise le même état. Le drift vient d'une modification hors code ou d'un état mal protégé ; corriger à la main sans ticket recrée l'écart.

2. **Le cycle est une chaîne de preuve.** `init`, `validate`, `plan`, `apply` et `destroy` s'appuient sur un lockfile et des providers épinglés. Un plan est une photo : il peut être obsolète et doit être stocké, hashé, revu puis appliqué tel quel.

3. **L'état est un secret critique.** Le `tfstate` contient identifiants, clés et chaînes de connexion, et un plan sauvegardé aussi. Backend distant chiffré, verrouillage, versioning, sauvegardes testées et accès minimal s'imposent ; `sensitive = true` masque l'affichage, pas le contenu.

4. **Modules et environnements ont besoin de frontières.** Versionnez et testez les modules ; séparez dev et prod par comptes, backends, rôles et approbations. Un workspace partage le backend et n'est pas une frontière de sécurité. En test, `command = plan` ignore les valeurs générées : utilisez `apply`.

5. **La CI doit utiliser des identités courtes et séparées.** OIDC échange un jeton de job contre un rôle temporaire, sans clé longue durée, avec des conditions `sub`, `aud` et émetteur étroites. Séparez rôles plan et apply, approuvez la production et n'exécutez pas de PR non fiable avec `id-token: write`. Le plan est hashé ou signé puis appliqué sans altération.

6. **La politique as code rend une règle testable.** OPA/Rego sépare la décision de son intégration (CI, admission, API) ; Conftest évalue YAML, HCL et plans JSON. Contrôlez au plus tôt puis à l'admission et en audit. Une politique sans propriétaire, test ni dérogation devient une boîte noire.

7. **Rego récompense les tests et punit l'implicite.** `import rego.v1`, `default allow := false`, `deny contains msg if` pour accumuler les messages. Attention à `not` sur un champ absent (vrai si indéfini) et aux `null` après destruction : vérifiez `is_object(after)`. Testez avec `opa test` sur fixtures valides et invalides.

8. **Gatekeeper est un webhook OPA avec audit.** Le `ConstraintTemplate` porte la logique Rego v1, la `Constraint` porte paramètres, `match` et `enforcementAction` (`deny`, `warn`, `dryrun`). Sans contrainte, aucun contrôle ; l'audit est périodique et `status.violations` est tronqué à 20, lisez `totalViolations`. Surveillez `failurePolicy` ; Gatekeeper ne mute ni ne génère.

9. **Kyverno est CEL-first et fait plus que valider.** En 1.20, les anciens `ClusterPolicy` et `Policy` ne s'exécutent plus : utilisez `ValidatingPolicy`, `MutatingPolicy`, `GeneratingPolicy` et `ImageValidatingPolicy`. `validationActions` distingue Deny, Audit et Warn ; mutation et génération créent un état invisible dans Git. Les `PolicyException` exigent activation, namespace dédié, expiration et contrôle compensatoire.

10. **Exploiter, c'est piloter dérive et exceptions.** GitOps fait de Git la source de vérité, mais un `apply` urgent doit être journalisé puis régularisé ; `selfHeal` peut masquer une modification. Chaque exception est nominative, motivée, datée, compensée et revue. SLO, alertes, rétention, test de restauration et post-mortem nourrissent DORA, NIS2 et CRA.

## Le modèle mental en une page

```text
Code (Git) ──► CI : fmt, validate, tests, politique sur plan JSON
   │                         │
   │                         ▼
   │                  plan hashé + approbation
   │                         │
   ▼                         ▼
Revue ◄──────────── apply avec identité OIDC courte ──► Cloud / cluster
                                                         │
Cluster : API server ──► webhooks Gatekeeper / Kyverno ─┤ admission
                                                         ▼
                          PolicyReport / audit ◄── boucle de drift
```

Le chemin du haut produit un changement planifié, revu et appliqué par une identité courte. Le chemin du bas contrôle ce qui entre dans le cluster puis audite l'existant ; une dérive revient dans Git sous forme de correctif, pas dans une console.

## Gestes et commandes réflexes

| Situation | Commande / action | Ce qu'on regarde | Piège |
|---|---|---|---|
| Lire un plan | `tofu plan -out=tfplan` puis `tofu show tfplan` | actions, remplacements, diff | `apply -auto-approve` sans lecture |
| Détecter une dérive | `tofu plan -detailed-exitcode` : `0` rien, `2` changement, `1` erreur | écart code, état, réel | corriger à la main sans ticket |
| Vérifier format et lock | `tofu fmt -check -recursive` ; `tofu validate` ; `tofu init -lockfile=readonly` | providers figés, syntaxe | `init -upgrade` sans revue |
| Protéger l'état | backend distant chiffré, versioning, lock, accès minimal | chiffrement, verrou, sauvegarde testée | état local ou committé |
| Identité CI | `id-token: write` limité au job ; trust `sub`/`aud` étroit | rôle temporaire, portée | `repo:*` ou job de PR privilégié |
| Politique sur plan | `tofu show -json tfplan > plan.json` ; `conftest test --policy policy plan.json` | deny/allow attendus | tester du HCL brut |
| Tester Rego | `opa fmt -w` ; `opa check --strict policy/` ; `opa test -v policy/` | couverture, fixtures | `not` sur un champ absent |
| Admission Gatekeeper | `kubectl apply --dry-run=server -f manifest.yaml` ; lire la contrainte | action, violations | confondre `violations` tronqué et total |
| Audit Gatekeeper | `gator test --filename=...` ; logs `gatekeeper-audit` | violations existantes | croire l'audit bloquant |
| Tester Kyverno | `kyverno apply policies/ --resource manifests/` ; `kyverno test tests/` | Deny/Warn/Audit, skip | ancien `ClusterPolicy` inerte |
| Exception | `PolicyException` datée avec contrôle compensatoire | périmètre, expiration, approbation | exception permanente sans propriétaire |

## Erreurs fréquentes et corrections

| Erreur | Conséquence | Correction |
|---|---|---|
| Committer état ou plan | fuite de secrets | backend chiffré, `.gitignore`, rotation |
| Même compte et backend en dev et prod | plan appliqué au mauvais environnement | comptes, backends, rôles séparés |
| Croire que `sensitive = true` protège | secret dans l'état et le plan JSON | chiffrer l'état, restreindre les artefacts |
| `id-token: write` pour tous les jobs | usurpation par un job compromis | job dédié, conditions `sub`/`aud` étroites |
| Plan non hashé ou modifié avant apply | changement non revu appliqué | plan hashé, approbation, apply exact |
| Politique non testée | faux positifs et angles morts | `default deny`, fixtures, `opa test` |
| `dryrun` Gatekeeper permanent | fausse conformité, aucun blocage | plan de passage en `deny`, suivi des totaux |
| Ancien `ClusterPolicy` ou exception large | politique inerte ou contournement | migrer vers CEL, tester, encadrer l'exception |

## Ce qu'il faut savoir expliquer à l'oral

**Qu'est-ce que l'idempotence en IaC ?** Une opération répétée produit le même état final. Un mot de passe aléatoire régénéré ou un timestamp sans garde provoque un changement à chaque apply.

**Pourquoi un plan n'est-il pas une preuve suffisante ?** Il décrit une intention à un instant donné, à partir d'un état et de données externes. La preuve associe code, versions de providers, état, plan hashé, identités, approbation et audit.

**Pourquoi l'état est-il un secret ?** Il contient les attributs réels des ressources, souvent mots de passe, clés et chaînes de connexion. Le committer publie ces secrets ; il faut backend chiffré, verrou, sauvegarde et accès restreint.

**Comment sécuriser OIDC en CI ?** On limite `id-token: write` au job concerné, on sépare rôles plan et apply, et on restreint la trust policy sur émetteur, audience et `sub` précis. Un jeton court n'exempte pas de contrôler le workflow et la branche.

**Où appliquer les politiques ?** Les politiques HCL donnent un retour rapide en pré-commit mais voient mal les variables ; le plan JSON montre les valeurs effectives et bloque avant l'apply. L'admission contrôle l'objet final, l'audit couvre l'existant et la dérive.

**Quels sont les pièges classiques de Rego ?** `not` est vrai sur un champ absent ou indéfini, et `after` peut être `null` après destruction. On écrit `default allow := false`, on accumule les refus avec `deny contains` et on teste fixtures valides et invalides.

**Gatekeeper ou Kyverno ?** Gatekeeper est un contrôleur OPA qui valide et audite via templates et contraintes Rego ; il ne mute ni ne génère. Kyverno est CEL-first et couvre validation, mutation, génération, images et rapports, après migration hors anciens types.

**Comment gérer les exceptions et prouver l'exploitation ?** Une exception est nominative, motivée, limitée dans le temps, compensée et revue. La preuve associe politiques versionnées, rapports, SLO de webhook, dérogations et tests de restauration.

## Mini-scénario

09 h 15, une alerte montre une ressource cloud créée hors dépôt et un `tofu plan` en production annonce des changements inattendus.

1. **Qualifier la dérive.** Lancez `tofu plan -detailed-exitcode`, identifiez adresse, type, action et comparez au dernier commit. On cherche aussi l'origine : apply manuel, autre pipeline ou compte compromis.
2. **Préserver et attribuer.** Exportez journaux cloud et CI, plan, hash, état courant, identité OIDC et `sub` du job, en UTC. Sans cette chaîne, impossible de distinguer erreur et intrusion.
3. **Confiner l'identité.** Révoquez les sessions du rôle CI concerné, restreignez l'accès au backend d'état et faites tourner les secrets exposés dans l'état ou le plan. On ne détruit rien avant d'avoir collecté les preuves.
4. **Réconcilier par le code.** Ouvrez une PR avec le correctif ou l'import explicite, faites relire et approuver le plan, puis appliquez le plan hashé avec le rôle dédié. Toute ressource non légitime est supprimée selon cette procédure.
5. **Corriger la cause.** Resserrez la trust policy OIDC, séparez les rôles, ajoutez une vérification de lockfile et une politique testée qui aurait bloqué le changement. Vérifiez que webhooks et alertes ont signalé l'écart.
6. **Prouver et améliorer.** Consignez la chronologie, testez la restauration de l'état et des sauvegardes, mettez à jour exceptions et runbook, puis ajoutez un cas aux tests. Le post-mortem produit des actions suivies.

## Si vous ne retenez que cinq choses

- Le code n'est qu'une partie de la vérité : l'état et le plan conditionnent le changement réel.
- L'état et le plan contiennent des secrets : chiffrement, verrouillage, accès minimal et rotation.
- Une CI utilise identité courte, rôles séparés et plan hashé, approuvé puis appliqué tel quel.
- Une politique utile est testée sur le plan JSON, à l'admission, puis en audit.
- Une exception est temporaire, compensée et revue ; une dérive se corrige dans Git avec preuve.

# Examen final — IaC & Policy as Code

**Durée** : 2 h · **Barème** : 100 points · **Documents autorisés** : notes personnelles et documentation officielle hors ligne ; pas de compte cloud, pas d'assistant de code en ligne. Les réponses détaillées et le barème commenté se trouvent dans l'**Annexe E**.

Consignes : répondez de manière concise mais précise ; pour les exercices, écrivez le code demandé et justifiez brièvement les choix. Indiquez les versions d'outils lorsque le comportement en dépend. Ne recopiez pas de secrets dans vos réponses.

## Partie A — Connaissances (20 points)

**A1 (4 pts).** Expliquez pourquoi `sensitive = true` sur une variable Terraform ne protège pas un secret à lui seul. Citez trois endroits où la valeur peut subsister et deux contrôles complémentaires.

**A2 (4 pts).** Comparez le chiffrement d'état SSE-KMS côté backend et le chiffrement client OpenTofu. Dans quel scénario le second apporte-t-il une protection supplémentaire ? Que se passe-t-il en cas de perte de clé ?

**A3 (4 pts).** Un collègue propose un workspace par environnement (`dev`, `staging`, `prod`) dans un seul backend et avec un seul rôle apply. Donnez trois risques et une architecture alternative.

**A4 (4 pts).** Pourquoi la séparation plan/apply est-elle utile, et pourquoi faut-il lier l'approbation au hash du plan ? Que se passe-t-il si l'on replanifie dans le job d'apply ?

**A5 (4 pts).** Expliquez la différence entre `ConstraintTemplate` et `Constraint` dans Gatekeeper, et entre `ValidatingPolicy`, `MutatingPolicy`, `GeneratingPolicy` et `ImageValidatingPolicy` dans Kyverno 1.20. Pourquoi l'ancien `ClusterPolicy` ne doit-il plus être utilisé ?

## Partie B — Analyse Terraform (20 points)

### B1 — Lecture de plan (12 points)

On vous présente le résumé de plan suivant (les valeurs sensibles sont remplacées par `***`) :

```text
Plan: 4 to add, 1 to change, 1 to destroy.

# module.bundle.local_file.manifest_v2 will be updated in-place
~ resource "local_file" "manifest_v2" {
    ~ content = "environment=dev\nreplicas=1" -> "environment=prod\nreplicas=3"
  }

# aws_ebs_volume.ledger must be replaced
-/+ resource "aws_ebs_volume" "ledger" {
    ~ availability_zone = "eu-west-3a" -> "us-east-1a"
    ~ encrypted         = true -> false
    ~ tags              = { "env" = "prod", "owner" = "trading" } -> { "env" = "prod", "owner" = "trading" }
  }

# aws_s3_bucket.audit will be created
+ resource "aws_s3_bucket" "audit" {
    + bucket = "hf-audit-logs-prod"
    + acl    = "public-read"
    + tags   = { "env" = "prod", "owner" = "compliance" }
  }

# aws_db_instance.positions must be replaced
-/+ resource "aws_db_instance" "positions" {
    ~ storage_encrypted = true -> false
  }

# random_password.deploy_token must be replaced
-/+ resource "random_password" "deploy_token" { }

# module.bundle.local_sensitive_file.token must be replaced
-/+ resource "local_sensitive_file" "token" { content = (sensitive value) }
```

**B1.1 (4 pts)** Identifiez les changements à risque de sécurité et de disponibilité. Classez-les par gravité et expliquez la conséquence concrète de chacun.

**B1.2 (4 pts)** Quels contrôles de politique (tags, chiffrement, région, exposition) auraient dû bloquer ce plan ? Rédigez pour chacun une condition Rego ou CEL en une ligne, sans écrire la politique complète.

**B1.3 (4 pts)** Le plan remplace `random_password` et le fichier de jeton, alors qu'aucune clé n'a été modifiée dans le code. Proposez deux causes possibles dans les entrées du module et expliquez comment les détecter avant le plan.

### B2 — Correction de configuration (8 points)

```hcl
provider "aws" {
  region = "eu-west-3"
}

variable "db_password" {
  default = "MotDePasseTrading123!"
}

resource "aws_db_instance" "positions" {
  engine              = "postgres"
  instance_class      = "db.t3.medium"
  username            = "positions"
  password            = var.db_password
  allocated_storage   = 100
  skip_final_snapshot = true
}

terraform {
  backend "local" {}
}
```

**B2.1 (4 pts)** Relevez quatre problèmes de sécurité ou de fiabilité et leur correction.

**B2.2 (4 pts)** Réécrivez les extraits nécessaires : version du provider, gestion du mot de passe (sans secret en dur), configuration de backend distant avec verrouillage et chiffrement, marquage sensible de la sortie éventuelle. Précisez les versions ou options qui dépendent de l'outil (OpenTofu/Terraform).

## Partie C — Politique Rego et tests (20 points)

Écrivez une politique Rego v1 `package main` pour un plan Terraform JSON (`input.resource_changes`) et des manifestes Kubernetes (`Deployment`), avec les règles suivantes :

1. Tout volume `aws_ebs_volume` en création ou mise à jour doit avoir `encrypted == true`.
2. Tout volume `aws_ebs_volume` en création ou mise à jour doit avoir des tags `env` et `owner` non vides.
3. La zone de disponibilité d'un volume `aws_ebs_volume` doit commencer par `eu-west-3` ou `eu-west-1`.
4. Tout conteneur d'un `Deployment` doit utiliser une image préfixée par `registry.hf.internal/` et ne doit pas se terminer par `:latest`.
5. Définir `allow` vrai si et seulement si `deny` est vide.

**C1 (12 pts)** Écrivez la politique complète, avec des helpers pour les tags et les images. Justifiez le traitement des champs absents et des actions `delete`.

**C2 (8 pts)** Écrivez au moins quatre tests `package main_test` avec `with input as ...` : un cas valide sans violation, un volume non chiffré, un volume sans tag, une image interdite et un cas `:latest`. Utilisez des messages déterministes pour pouvoir asserter sur les ensembles exacts.

## Partie D — Politiques Kubernetes (20 points)

### D1 — Gatekeeper (10 points)

On vous donne ce template :

```yaml
apiVersion: templates.gatekeeper.sh/v1
kind: ConstraintTemplate
metadata:
  name: k8srequiredlabels
spec:
  crd:
    spec:
      names:
        kind: K8sRequiredLabels
  targets:
    - target: admission.k8s.gatekeeper.sh
      rego: |
        package k8srequiredlabels
        violation[{"msg": msg}] {
          some label in input.parameters.labels
          not input.review.object.metadata.labels[label]
          msg := sprintf("missing label %v", [label])
        }
```

**D1.1 (4 pts)** Ce template utilise-t-il Rego v1 ? Expliquez et réécrivez-le pour utiliser Rego v1 avec un schéma de paramètres `labels` (tableau de chaînes).

**D1.2 (3 pts)** Écrivez une `Constraint` qui applique `K8sRequiredLabels` aux Deployments, exige `owner` et `cost-center`, exclut `kube-system`, `gatekeeper-system` et `dev-sandbox`, et refuse l'admission.

**D1.3 (3 pts)** Comment vérifier que l'audit a détecté un Deployment non conforme préexistant ? Quelles sont les limites de `status.violations` et que signifie `failurePolicy: Ignore` ?

### D2 — Kyverno 1.20 (10 points)

**D2.1 (5 pts)** Réécrivez l'ancienne règle `ClusterPolicy` suivante en `ValidatingPolicy` CEL pour Kyverno 1.20 : tous les Deployments doivent avoir un label `team` non vide et toutes leurs images doivent provenir de `registry.hf.internal/` sans tag `:latest`.

```yaml
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: check-team
spec:
  validationFailureAction: Enforce
  rules:
    - name: check-team
      match:
        resources:
          kinds: ["Deployment"]
      validate:
        message: "label team requis"
        pattern:
          metadata:
            labels:
              team: "?*"
```

**D2.2 (5 pts)** Rédigez une `PolicyException` `policies.kyverno.io/v1` qui exempte le Deployment `legacy-batch` du namespace `default` de la politique `require-team-label`, à condition qu'il porte l'annotation `security.company.com/ticket-id`. Quelles valeurs Helm faut-il pour activer les exceptions et pourquoi limiter leur namespace ?

## Partie E — Cas d'incident (20 points)

**Contexte** : lundi 08:15, le job de drift de production signale `2`. Le plan montre qu'un security group de base de données accepte désormais `0.0.0.0/0` sur le port 5432, alors que le code IaC n'a pas changé. Les journaux cloud montrent un appel console effectué dimanche à 23:40 avec un rôle humain `platform-admin`, dont les identifiants étaient stockés dans le gestionnaire de secrets d'une équipe. Par ailleurs, un artifact de plan du vendredi, contenant une valeur de mot de passe en clair, a été téléchargé depuis le stockage CI par un compte de service qui n'est pas celui du pipeline habituel. La production de trading tourne ; le risk owner demande un point de situation à 09:00.

**E1 (5 pts)** Qualifiez l'incident : quels sont les deux problèmes distincts, quels actifs sont concernés et quelles hypothèses de compromission devez-vous vérifier en priorité ?

**E2 (5 pts)** Quelles actions de confinement et de remédiation immédiates proposez-vous, dans quel ordre, en tenant compte de la continuité de l'activité de trading et de la traçabilité ?

**E3 (5 pts)** Comment corrigez-vous la dérive et rétablissez-vous la confiance dans l'état et les secrets ? Quelles vérifications faites-vous avant de déclarer l'incident clos ?

**E4 (5 pts)** Proposez trois améliorations durables (identités, pipeline/artifacts, politiques/détection) et les preuves d'audit à conserver pour le post-mortem et les auditeurs.

# Annexe A — Glossaire

Glossaire des termes employés dans le cours. Les définitions sont orientées pratique ; les nuances importantes sont signalées dans la colonne « Piège ».

| Terme | Définition | Piège |
|---|---|---|
| **Admission (Kubernetes)** | Étape où l'API server appelle des webhooks avant de persister un objet ; un webhook peut autoriser, refuser ou modifier | Un webhook peut être indisponible : la `failurePolicy` décide alors du comportement |
| **Allow** | Règle Rego qui autorise un input lorsque le dossier de refus est vide | Ne pas l'utiliser seul sans définir `deny` ; un `allow` vrai n'annule pas un `deny` explicite |
| **Artifact** | Fichier produit par la CI puis consommé plus tard (plan, archive, rapport, SBOM) | Un artifact non signé/non hashé peut être remplacé entre deux jobs |
| **Attestation** | Déclaration signée indiquant comment un artifact a été construit (provenance, matériaux, builder) | Une signature lie une clé à un contenu ; elle ne prouve pas que le contenu est sûr |
| **Audit (Gatekeeper)** | Analyse périodique des ressources existantes par rapport aux contraintes | L'audit ne bloque pas ; il écrit un statut pouvant être tronqué |
| **Backend** | Configuration qui détermine où et comment l'état est stocké (local, S3, etc.) | Un backend local ne protège ni la concurrence ni les secrets |
| **Blast radius** | Étendue maximale des dégâts d'une erreur ou d'une compromission | Un rôle apply partagé entre environnements l'élargit à toute la plateforme |
| **Break-glass** | Procédure d'urgence exceptionnelle pour reprendre le contrôle en cas d'incident | Un compte break-glass permanent devient une porte dérobée ; il doit être tracé et révoqué |
| **CEL (Common Expression Language)** | Langage d'expressions utilisé par Kubernetes et Kyverno 1.20 pour les politiques | Les champs absents doivent être traités avec `has()` ou les options ; une erreur d'expression peut être interprétée comme un refus |
| **Checksum/hash** | Empreinte cryptographique d'un contenu (ex. SHA-256) | Un hash détecte une altération, pas une origine : pour l'origine, il faut signature/attestation et clé protégée |
| **CI/CD** | Intégration continue / livraison ou déploiement continu : automatisation des tests, constructions et déploiements | La CI n'est pas de confiance par défaut ; elle doit avoir des identités à privilèges minimaux |
| **Conftest** | Outil CLI qui applique des politiques OPA/Rego à des fichiers de configuration (JSON, YAML, HCL2, etc.) | Parser HCL brut ou plan JSON donne des structures différentes : testez le format réellement fourni |
| **Constraint (Gatekeeper)** | Instance d'un `ConstraintTemplate` avec des paramètres, un périmètre et une action d'application | Une contrainte sans `match` peut viser plus large que prévu |
| **ConstraintTemplate (Gatekeeper)** | Ressource qui définit un type de contrainte et sa logique Rego | Le format Rego v1 exige `targets[].code[].engine: Rego` et `source.version: v1` |
| **Contrôle compensatoire** | Mesure alternative qui réduit le risque lorsqu'une exception est accordée | Sans contrôle compensatoire, l'exception est un contournement pur |
| **Dérive (drift)** | Écart entre l'état désiré/code et l'infrastructure réelle | Corriger à la main sans ticket ni code recrée la dérive |
| **Dryrun** | Mode d'observation de Gatekeeper où les violations sont enregistrées sans bloquer | Ce n'est pas un mode de production permanent pour les contrôles critiques sans plan de passage en `deny` |
| **Éphémère (secret/ressource)** | Valeur ou ressource utilisée brièvement sans être conservée durablement | Vérifiez dans votre version du fournisseur ce qui est réellement exclu de l'état |
| **Exception** | Dérogation nominative, motivée et limitée dans le temps à une politique | Une exception sans ticket, sans date ou sans propriétaire n'est pas maîtrisée |
| **Gatekeeper** | Contrôleur d'admission Kubernetes basé sur OPA/Rego et les `ConstraintTemplate` | Ne mute ni ne génère de ressources ; la haute disponibilité du webhook est critique |
| **GitOps** | Modèle où Git est la source de vérité et un contrôleur réconcilie l'état désiré | GitOps ne remplace ni la revue, ni la signature, ni les politiques d'admission |
| **HCL** | Langage de configuration de Terraform/OpenTofu | HCL n'est pas JSON : pour les politiques, passez par le plan JSON (`tofu show -json`) |
| **IaC (Infrastructure as Code)** | Gestion déclarative de l'infrastructure via des fichiers versionnés et un cycle plan/apply | IaC n'est pas automatiquement sécurisé ni idempotent si l'état et les identités sont mal gérés |
| **Idempotence** | Propriété d'une opération dont la répétition produit le même état final | Une ressource qui change à chaque apply (mot de passe aléatoire sans `keepers`, timestamp) n'est pas idempotente |
| **Image (admission)** | Artefact de conteneur déployé dans Kubernetes | Un tag mutable comme `:latest` ne garantit pas le contenu ; préférez digest ou politique stricte |
| **Immutable (stockage/journaux)** | Stockage qui interdit modification/suppression pendant une durée définie | Utile pour les preuves d'audit ; vérifiez la rétention et les exceptions de destruction |
| **Kyverno** | Moteur de politiques Kubernetes CEL-first (validation, mutation, génération, images) depuis la version 1.20 | Les types legacy `ClusterPolicy`/`Policy` ne s'exécutent plus en 1.20 |
| **Lock file** | Fichier `.terraform.lock.hcl` qui fige les versions/checksums des providers | Ne pas commiter le lock expose à des versions inattendues ; en CI, utilisez `-lockfile=readonly` |
| **Module** | Groupe réutilisable et paramétrable de ressources HCL | Un module doit être versionné et testé ; un module trop large crée un couplage caché |
| **Mutation** | Modification d'un objet par un webhook ou une politique avant persistance | Une mutation peut masquer un défaut de manifeste ou créer une dérive si elle n'est pas reproductible |
| **OIDC (fédération)** | Échange d'un jeton d'identité à court terme contre des identifiants cloud temporaires | Les conditions `sub`/`aud`/émetteur doivent être étroites ; ne jamais accepter tous les dépôts ou toutes les branches |
| **OPA (Open Policy Agent)** | Moteur de décision de politiques généraliste ; évalue Rego sur des données JSON | OPA ne bloque rien par lui-même : l'intégration (admission, CI, API) décide de l'action |
| **Plan** | Résultat d'une comparaison entre code, état et réalité, décrivant les actions à effectuer | Un plan est une photo : il peut être obsolète et doit être stocké, hashé, revu et appliqué tel quel |
| **Politique (policy)** | Règle exécutable qui encode une exigence de sécurité, de conformité ou d'exploitation | Une politique non testée ou sans propriétaire devient une boîte noire |
| **PolicyException (Kyverno)** | Ressource `policies.kyverno.io/v1` qui exempte des ressources correspondant à des `matchConditions` | Doit être dans un namespace sécurité restrictif, avec expiration et contrôles compensatoires |
| **PolicyReport** | Rapport Kubernetes agrégé des résultats de politiques par ressource/namespace | Un rapport n'empêche pas un déploiement ; c'est une source d'audit et d'alerte |
| **Privilege escalation** | Élévation des droits d'un processus/conteneur (ex. `allowPrivilegeEscalation`) | Un conteneur non-root peut tout de même s'élever s'il conserve des capacités ou des binaires setuid |
| **Provider** | Plugin qui gère un cycle de vie de ressources auprès d'une API | Un provider non épinglé/malveillé peut lire ou modifier des données inattendues |
| **Rego** | Langage déclaratif d'OPA ; Rego v1 est la syntaxe moderne (`import rego.v1`) | Une règle peut être indéfinie et non « fausse » ; attention aux `not` sur des champs absents |
| **Remote state** | État stocké dans un backend distant partagé et verrouillé | Protégez l'accès, activez chiffrement/versioning/sauvegarde et journalisez les lectures |
| **Ressource** | Objet géré par un provider (bucket, réseau, base, etc.) | Importez les ressources existantes avec soin et documentez l'état après import |
| **Rotation** | Remplacement périodique ou après incident d'un secret/clé | La rotation doit être testée de bout en bout ; un secret tourné sans redéploiement peut ne pas être utilisé |
| **SBOM** | Inventaire des composants d'un artefact (bibliothèques, versions, licences) | Une SBOM sans processus de suivi des vulnérabilités est un fichier mort |
| **Secret** | Valeur sensible (mot de passe, jeton, clé) | Un secret dans l'état, un plan, un log ou une variable sensible non chiffrée reste exposé |
| **SLSA** | Cadre de niveaux de provenance/sécurité de la chaîne d'approvisionnement logicielle | Le niveau SLSA décrit des propriétés précises de build ; ne pas surestimer la protection offerte |
| **State (état)** | Fichier qui mappe les ressources du code à leurs identifiants réels et attributs | Il contient souvent des secrets et constitue une base de vérité critique à sauvegarder et verrouiller |
| **Supply chain (chaîne d'approvisionnement)** | Ensemble des composants, builders, dépendances et identités qui produisent un artefact | Une CI compromise peut produire un artefact signé malveillant : la signature seule ne suffit pas |
| **Tofu** | CLI d'OpenTofu, fork ouvert de Terraform | Les options de chiffrement d'état/plan diffèrent de Terraform ; vérifiez les versions |
| **Trust policy** | Document qui définit quelles identités fédérées peuvent assumer un rôle cloud et à quelles conditions | Accepter `repo:*` ou des claims trop larges permet à d'autres dépôts d'assumer le rôle |
| **Validation** | Vérification qu'un input respecte des règles, sans le modifier | Une validation peut avoir des faux positifs ; testez les cas négatifs et l'absence de champs |
| **Workspace (Terraform)** | Mécanisme de séparation logique d'états dans un même backend | Un workspace n'est pas une frontière de sécurité : même backend, mêmes droits souvent, risque d'erreur de sélection |
| **Zero trust** | Modèle selon lequel aucune identité ou ressource n'est implicitement fiable | Utile pour cadrer l'authentification continue, le moindre privilège et la journalisation |

# Annexe B — Checklists et modèles

Modèles pratiques à adapter à votre organisation. Ils ne remplacent pas les procédures internes ni les obligations réglementaires applicables ; ils servent de point de départ pour les revues et les exercices du cours.

## B.1 Checklist de revue d'une pull request IaC

- [ ] Le changement est motivé (ticket, incident, exigence) et limité à un périmètre relisible.
- [ ] Aucun secret, jeton, clé privée, donnée de marché ou information client n'apparaît dans le diff, les fixtures ou les logs.
- [ ] Les providers, modules et actions CI sont épinglés ; le lock file est à jour et commité.
- [ ] Le plan a été relu : ressources créées, modifiées, remplacées ou détruites ; tout remplacement est expliqué.
- [ ] Les ressources critiques (bases, coffres, états, réseaux) sont protégées contre la destruction accidentelle (`prevent_destroy`, sauvegardes, suppression différée).
- [ ] Les politiques Terraform passent en positif et en négatif ; les exceptions éventuelles sont motivées et datées.
- [ ] Les ressources Kubernetes exposées sont conformes : labels, images, ressources, sécurité des conteneurs, réseau.
- [ ] Le changement est promu par version/artifact, pas par copie manuelle entre environnements.
- [ ] La matrice RACI et les approbations requises sont respectées ; une revue sécurité est demandée si le risque l'exige.
- [ ] Le rollback est possible et décrit (revert + plan/apply, restauration, désactivation de politique) ; le plan de vérification post-déploiement est fourni.
- [ ] La documentation et les runbooks sont mis à jour si le comportement opérationnel change.

## B.2 Checklist de mise en production d'une plateforme IaC

- [ ] Backends distants séparés par environnement, chiffrés, versionnés, verrouillés, sauvegardés et journalisés.
- [ ] Identités OIDC par environnement et par rôle (`plan`, `apply`, `drift`) ; pas de clé statique longue durée.
- [ ] Approbation de production liée au hash du plan ; l'apply utilise le plan exact approuvé.
- [ ] Politiques critiques en `Deny` et testées ; politiques de convention en `Warn`/observation avec propriétaire et date de bascule.
- [ ] Webhook d'admission résilient : plusieurs réplicas, PDB, anti-affinité, ressources, métriques, alertes.
- [ ] Accès à l'état, aux artifacts et aux journaux restreints et audités ; durée de rétention définie.
- [ ] Job de drift planifié avec rôle lecture seule, alertes et procédure de qualification ; seuil de dérive et ancienneté suivis.
- [ ] Sauvegarde et restauration d'état testées ; clé de chiffrement sauvegardée selon une procédure testée.
- [ ] Runbooks testés : dérive, perte d'état, secret exposé, pipeline compromis, webhook indisponible, urgence.
- [ ] Tableau de bord et SLO en place ; revue mensuelle des exceptions et trimestrielle des politiques/rôles.
- [ ] Plan de sortie/cession documenté (export des états, politiques, journaux, dépendances).

## B.3 Checklist de revue d'une politique

- [ ] Exigence source identifiée (réglementation, norme interne, incident, bon pratique) et propriétaire nommé.
- [ ] Périmètre précis : types de ressources, actions, environnements, exclusions explicites.
- [ ] Le mode d'échec est choisi (`Audit`/`dryrun`/`Warn`/`Deny`) et justifié ; date de bascule prévue.
- [ ] Tests positifs et négatifs présents, fixtures réalistes et anonymisées ; tests des champs absents et des actions `delete`.
- [ ] Messages de refus actionnables : ressource, champ, valeur attendue, ticket ou documentation.
- [ ] Aucun contournement implicite : listes d'exceptions revues, expirées, compensées.
- [ ] Impact sur la disponibilité et la latence du webhook évalué ; capacité et surveillance prévues.
- [ ] Versionnement, revue par sécurité/équipe concernée et déploiement en environnement de test avant production.

## B.4 Formulaire de demande d'exception

```markdown
# Demande d'exception de politique

- **ID / ticket** : SEC-____
- **Demandeur / équipe** : ____
- **Politique et version** : ____
- **Ressource ou périmètre concerné** : ____ (namespace, compte, nom, labels)
- **Justification métier ou technique** : ____
- **Risque accepté et contrôles compensatoires** : ____
- **Durée demandée / date d'expiration** : ____
- **Approbateur sécurité / risk owner** : ____
- **Plan de remédiation et échéance** : ____
- **Preuve de suivi** : lien vers le ticket, rapport PolicyReport, revue datée
```

Règles : une exception nominative, limitée à une politique et à un périmètre, avec expiration et contrôle compensatoire. Les exceptions sans ticket ou expirées doivent être détectées automatiquement et revues.

## B.5 Modèle d'ADR (Architecture Decision Record)

```markdown
# ADR-____ : [décision en une phrase]

- **Statut** : proposé | accepté | remplacé par ADR-____ | déprécié
- **Date** : AAAA-MM-JJ
- **Décideurs** : ____
- **Contexte** : problème, contraintes, exigences de sécurité/conformité, options envisagées
- **Décision** : ce qui est choisi, versions, périmètre
- **Conséquences** : positives, négatives, coûts, dette, risques résiduels
- **Alternatives rejetées** : pourquoi
- **Preuves / références** : tests, benchmarks, documentation, liens internes
```

Exemples d'ADR attendus dans le projet : choix OpenTofu/Terraform ; séparation des états/environnements ; moteur Kubernetes principal ; stratégie d'exceptions ; conservation des preuves.

## B.6 Modèle de menace simplifié

```markdown
| Actif | Flux / points d'entrée | Menace / acteur | Impact | Contrôles préventifs | Contrôles détectifs | Risque résiduel |
|---|---|---|---|---|---|---|
| État IaC prod | Bucket, rôles CI, humains | Lecture/écriture non autorisée, fuite de secrets | Élevé | Chiffrement, IAM, lock, rotation | Logs d'accès, alertes, comparaison de hash | ____ |
| Pipeline CI | Workflows, OIDC, artifacts | Compromission d'un job, substitution d'artifact | Élevé | Permissions minimales, épinglage, environnements protégés | Journal des runs, signature/attestation, alertes | ____ |
| Admission K8s | Webhooks, politiques, exceptions | Contournement, indisponibilité, faux positif | Moyen/élevé | Politiques testées, haute disponibilité, RBAC | PolicyReports, métriques, audit | ____ |
```

## B.7 Modèle de runbook

```markdown
# Runbook — [scénario]

- **Déclencheur / alerte** : ____
- **Impact et sévérité** : ____
- **Rôles** : incident commander, opérateur, sécurité, communication
- **Prérequis / accès** : ____ (rôle temporaire, coffre, procédure break-glass)
- **Étapes** :
  1. Constater et qualifier (commandes exactes, sorties attendues)
  2. Contenir sans aggraver (révocation, isolement, gel des applies)
  3. Remédier (procédure, hash/plan, sauvegarde à restaurer)
  4. Vérifier (critères de sortie mesurables)
  5. Communiquer et tracer
- **Critères de sortie** : ____
- **Révocation des accès temporaires** : ____
- **Post-mortem / leçons** : lien vers le ticket
```

## B.8 Modèle de post-mortem sans blâme

```markdown
# Post-mortem — [incident]

- **Résumé exécutif** : ____
- **Chronologie UTC** : découverte, confinement, remédiation, clôture
- **Impact** : actifs, durée, données, clients, trading
- **Cause racine** : facteur technique ET facteur organisationnel
- **Ce qui a bien fonctionné / ce qui a manqué** : ____
- **Actions correctives** : propriétaire, échéance, preuve de réalisation
- **Détection** : comment l'incident a été vu, délai ; améliorer métriques/alertes
- **Prévention** : politiques, identités, tests, runbooks à mettre à jour
```

## B.9 Matrice RACI type

| Activité | Plateforme | Sécurité | Équipe applicative | Risk/Conformité | Direction |
|---|---|---|---|---|---|
| Modifier un module IaC | R/A | C | C | I | I |
| Approuver un plan de production | R | C | C | I | A (selon seuil) |
| Créer/maintenir une politique | C | R/A | C | C | I |
| Accorder une exception | C | R | C | A | I |
| Répondre à un drift | R/A | C | C | I | I |
| Incident de sécurité | C | R/A | C | C | I |

R = réalise, A = approuve/rend compte, C = consulté, I = informé. Adaptez : une seule personne A par activité, et les seuils d'escalade doivent être écrits.

# Annexe C — Bibliographie et sources primaires

Sources consultées pour rédiger le cours (dernière vérification : décembre 2026). Les documentations évoluent : vérifiez toujours la version de votre outil avant de copier une configuration, en particulier pour OpenTofu, Gatekeeper et Kyverno. Les références réglementaires sont citées pour le cadrage ; elles ne constituent pas un avis juridique.

## C.1 IaC : OpenTofu et Terraform

| Source | Ce qu'elle couvre | Pourquoi la consulter |
|---|---|---|
| OpenTofu — Documentation | Langage HCL, CLI, modules, état, tests, backend | Référence de l'outil et des options spécifiques à OpenTofu |
| OpenTofu — State and plan encryption (`https://opentofu.org/docs/language/state/encryption/`) | Chiffrement client de l'état et du plan, fournisseurs de clés, migration | Comprendre `key_provider`, `method`, `fallback` et la récupération de clé |
| Terraform — Documentation (`https://developer.hashicorp.com/terraform/docs`) | Langage, CLI, modules, backend, état | Référence de Terraform et des différences avec OpenTofu |
| Terraform — Sensitive data (`https://developer.hashicorp.com/terraform/language/state/sensitive-data`) | Valeurs sensibles, état, sorties | Montrer que `sensitive` masque l'affichage mais ne chiffre pas l'état |
| Terraform — Remote state (`https://developer.hashicorp.com/terraform/language/state/remote`) | Backends, verrouillage, partage d'état | Concevoir une séparation d'états et un verrouillage fiable |
| HCL native syntax specification (`https://github.com/hashicorp/hcl/blob/main/hclsyntax/spec.md`) | Syntaxe HCL | Comprendre les expressions, blocs et types |
| OpenTofu — Testing (`https://opentofu.org/docs/cli/commands/test/`) | Tests natifs de modules et d'exemples | Écrire des tests `tofu test` et des cas négatifs |

## C.2 Politiques : OPA, Rego et Conftest

| Source | Ce qu'elle couvre | Pourquoi la consulter |
|---|---|---|
| Open Policy Agent — Documentation (`https://openpolicyagent.org/docs/latest/`) | Concepts, intégrations, `data`/`input`, décisions | Point d'entrée officiel d'OPA |
| OPA — Policy language (`https://openpolicyagent.org/docs/latest/policy-language/`) | Rego v1, règles, itération, fonctions, `if`/`contains` | Syntaxe et sémantique de Rego (définitude, `not`, ensembles) |
| OPA — Policy testing (`https://openpolicyagent.org/docs/latest/policy-testing/`) | Tests `package main_test`, `with input as`, `with data` | Écrire et exécuter des tests de politiques |
| OPA — CLI (`https://openpolicyagent.org/docs/latest/cli/`) | `opa eval`, `opa test`, `opa check`, `opa fmt` | Commandes de développement et d'intégration CI |
| Conftest — Documentation (`https://www.conftest.dev/`) | Politiques sur fichiers structurés, `test`, `verify`, parsing | Intégrer Rego aux plans Terraform et manifestes Kubernetes |
| Conftest — Options de parsing (`https://www.conftest.dev/options/`) | Parsers YAML, JSON, TOML, HCL2, etc. | Éviter la confusion entre HCL brut et plan JSON |
| OPA — Rego v1 (`https://openpolicyagent.org/docs/latest/policy-language/#rego-v1`) | Changements de syntaxe et compatibilité | Migrer des politiques v0 et activer `import rego.v1` |

## C.3 Admission Kubernetes : Gatekeeper et Kyverno

| Source | Ce qu'elle couvre | Pourquoi la consulter |
|---|---|---|
| Gatekeeper — Documentation (`https://open-policy-agent.github.io/gatekeeper/website/docs/`) | Installation, `ConstraintTemplate`, `Constraint`, webhook | Référence principale de Gatekeeper |
| Gatekeeper — Audit (`https://open-policy-agent.github.io/gatekeeper/website/docs/audit/`) | Audit périodique, statut des contraintes, limites de violations | Concevoir la détection de non-conformité existante |
| Gatekeeper — Exemptions (`https://open-policy-agent.github.io/gatekeeper/website/docs/exempt-namespaces`) | Exemptions par namespace, labels, `Config` | Limiter les contournements et les tracer |
| Gatekeeper — `gator` (`https://open-policy-agent.github.io/gatekeeper/website/docs/gator/`) | Test et audit CLI hors cluster | Tester les contraintes en CI |
| Kyverno — Documentation (`https://kyverno.io/docs/`) | Politiques, installation, CLI, rapports | Point d'entrée officiel de Kyverno |
| Kyverno — Migration vers CEL (`https://kyverno.io/docs/guides/migration-to-cel`) | Nouveaux types `policies.kyverno.io`, exceptions CEL, suppression des types legacy | Comprendre les changements de la version 1.20 |
| Kyverno — Types de politiques (`https://kyverno.io/docs/policy-types/validating-policy/`) | `ValidatingPolicy`, `MutatingPolicy`, `GeneratingPolicy`, `ImageValidatingPolicy` | Choisir le bon type et le bon schéma CEL |
| Kyverno — Policy Exceptions (`https://kyverno.io/docs/guides/exceptions/`) | `PolicyException` CEL, `policyRefs`, `matchConditions`, `validations`, `expiresAt` | Encadrer les exceptions et les contrôles compensatoires |
| Kyverno — CLI (`https://kyverno.io/docs/kyverno-cli/`) | Test de politiques et d'exceptions hors cluster | Valider politiques et manifestes en CI |
| Kyverno 1.20 — Annonce (`https://kyverno.io/blog/2026/11/12/announcing-kyverno-release-1.20`) | Changements majeurs, moteur CEL uniquement, compatibilité | Vérifier les versions et les ruptures de compatibilité |
| Kubernetes — Admission webhooks (`https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/`) | Admission, webhooks, `failurePolicy` | Comprendre les modes d'échec et la disponibilité |

## C.4 Chaîne d'approvisionnement, identités et secrets

| Source | Ce qu'elle couvre | Pourquoi la consulter |
|---|---|---|
| SLSA — Spécification v1.0 (`https://slsa.dev/spec/v1.0/`) | Niveaux de provenance, menaces de build | Cadrer la provenance des artifacts et plans |
| Sigstore — Documentation (`https://docs.sigstore.dev/`) | Signature sans clé, attestations, vérification | Renforcer l'intégrité des artifacts au-delà du hash |
| GitHub — OIDC (`https://docs.github.com/en/actions/deployment/security-hardening-your-deployments/about-security-hardening-with-openid-connect`) | Jetons OIDC, claims, environnements protégés | Configurer la fédération sans clés statiques |
| AWS — OIDC identity providers (`https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_providers_create_oidc.html`) | Trust policies, conditions de rôle | Modèle de rôles plan/apply à adapter |
| OWASP — Secrets Management Cheat Sheet (`https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html`) | Stockage, rotation, réduction d'exposition | Compléter la stratégie secrets au-delà de l'état IaC |

## C.5 Référentiels et réglementations

| Source | Ce qu'elle couvre | Pourquoi la consulter |
|---|---|---|
| NIST SP 800-218 — Secure Software Development Framework (`https://csrc.nist.gov/pubs/sp/800/218/final`) | Pratiques de développement logiciel sécurisé | Relier IaC, revue, tests et chaîne d'approvisionnement |
| NIST SP 800-207 — Zero Trust Architecture (`https://csrc.nist.gov/pubs/sp/800/207/final`) | Zero trust, PDP/PEP, moindre privilège | Cadrer identités et décisions d'accès |
| CIS Benchmarks (`https://www.cisecurity.org/cis-benchmarks`) | Configurations durcies (Kubernetes, OS, cloud) | Source de règles d'admission et de contrôles |
| DORA — Digital Operational Resilience Act (`https://www.eiopa.europa.eu/digital-operational-resilience-act-dora_en`) | Résilience opérationnelle du secteur financier | Cadrer résilience, incidents, tiers et preuves |
| NIS2 (`https://digital-strategy.ec.europa.eu/en/policies/nis2-directive`) | Sécurité des réseaux et systèmes d'information | Exigences de gouvernance, gestion des risques, incident |
| Cyber Resilience Act (`https://digital-strategy.ec.europa.eu/en/policies/cyber-resilience-act`) | Cybersécurité des produits et logiciels | Contexte de sécurité de la chaîne d'approvisionnement |

## C.6 Lecture recommandée

- Commencer par les tutoriels officiels OPA/Rego et Gatekeeper ou Kyverno, puis refaire les TP du cours sans copier-coller.
- Lire une politique réelle de bout en bout : exigence → règle → tests positifs/négatifs → mode d'application → exception → métrique.
- Comparer les documentations OpenTofu et Terraform sur l'état, le verrouillage et le chiffrement : les différences sont instructives et évitent les copier-coller dangereux.
- Vérifier les versions de Gatekeeper/Kyverno dans les notes de version avant de passer en production, en particulier pour Rego v1, les champs CEL et les types de politiques supprimés.

# Annexe D — Aide-mémoire des commandes

Commandes utiles pour les TP et le projet. Remplacez les espaces réservés (`<...>`) par vos valeurs ; vérifiez les options dans `--help` et la documentation de votre version. Les commandes qui détruisent des ressources ou modifient un cluster sont signalées.

## D.1 OpenTofu / Terraform

```bash
# Versions et format
tofu version
tofu fmt -recursive
tofu fmt -check -recursive

# Initialisation et validation
tofu init
tofu init -upgrade
tofu init -lockfile=readonly
tofu validate

# Plan et application
tofu plan -out=tfplan
tofu show tfplan
tofu show -json tfplan > plan.json
tofu apply tfplan
tofu apply -auto-approve
tofu destroy                 # détruit les ressources de l'état courant

# État et inspection
tofu state list
tofu state show <adresse>
tofu state mv <ancienne> <nouvelle>
tofu state rm <adresse>
tofu providers
tofu providers lock -platform=linux_amd64 -platform=darwin_arm64
tofu output -json

# Dérive et rafraîchissement
tofu plan -detailed-exitcode  # 0 = aucun changement, 2 = changements, 1 = erreur
tofu apply -refresh-only

# Tests et import
tofu test -verbose
tofu import <adresse> <id>
```

**Chiffrement OpenTofu** : la configuration `terraform { encryption { ... } }` et la variable `TF_VAR_state_passphrase` sont démontrées dans les modules 3, 4 et leur TP. Ne jamais commiter la phrase ou la clé. En cas de perte de clé, l'état chiffré est irrécupérable : testez la restauration de la clé avant toute migration.

**Backend distant** : le bloc `backend "s3"` se configure dans un `.tf` ou via `-backend-config=...`. `encrypt = true` chiffre côté serveur ; `dynamodb_table` fournit le verrouillage (ou `use_lockfile` selon la version). Après un changement de backend : `tofu init -migrate-state` (déplacement) ou `tofu init -reconfigure` (reconfiguration volontaire).

## D.2 OPA, Rego et Conftest

```bash
# Format, vérification statique, tests
opa fmt -w policy/
opa fmt --fail policy/
opa check --strict policy/
opa test -v policy/
opa test -v -c policy/         # couverture si supportée par la version

# Évaluation et inspection
opa eval --format pretty --data policy/policy.rego \
  --input fixtures/plan.json 'data.main.deny'
opa eval --format pretty --data policy/policy.rego \
  --input fixtures/plan.json 'data.main.allow'
opa eval --format pretty --data policy/policy.rego --input plan.json \
  'data.main.deny'
opa eval --format json --data policy/ --input manifest.yaml \
  'data.main.deny'
opa inspect policy/policy.rego

# Conftest
conftest test --policy policy fixtures/plan.json
conftest test --policy policy fixtures/manifest.yaml
conftest test --policy policy --namespace main fixtures/manifest.yaml
conftest verify --policy policy
conftest parse --parser hcl2 infra/main.tf
```

- Pour HCL, Conftest doit parser avec `--parser hcl2` ; un plan JSON Terraform se lit directement en JSON. La structure de `input` diffère : testez vos chemins sur une fixture réelle.
- `opa test` attend les fichiers `*_test.rego` et le paquet `<paquet>_test` (ex. `package main_test`).
- En CI, un code de sortie non nul signifie échec. Pour un test de fixture invalide attendu, encapsulez la commande et vérifiez explicitement le code de sortie.

## D.3 Gatekeeper

```bash
# Installation (adapter la version)
helm repo add gatekeeper https://open-policy-agent.github.io/gatekeeper/charts
helm repo update
helm search repo gatekeeper/gatekeeper --versions
helm install gatekeeper gatekeeper/gatekeeper \
  -n gatekeeper-system --create-namespace \
  --version <VERSION_VERIFIEE> --wait

# Statut et webhooks
kubectl -n gatekeeper-system get pods
kubectl get crd | grep gatekeeper.sh
kubectl get validatingwebhookconfigurations
kubectl -n gatekeeper-system logs deploy/gatekeeper-audit

# Templates, contraintes et audit
kubectl apply -f policies/templates.yaml
kubectl apply -f policies/constraints.yaml
kubectl get constrainttemplates
kubectl get k8srequiredlabels k8sallowedrepos
kubectl get k8srequiredlabels require-deployment-labels -o yaml
kubectl get k8sallowedrepos require-allowed-repos \
  -o jsonpath='{.status.totalViolations}{"\n"}'
kubectl get k8sallowedrepos require-allowed-repos \
  -o jsonpath='{.status.violations}{"\n"}'

# Test serveur sans création
kubectl apply --dry-run=server -f manifest.yaml

# Gator (selon version) : vérifier les options disponibles
gator --help
gator test --filename=manifest.yaml
gator verify --help

# Nettoyage
kubectl delete -f policies/constraints.yaml
kubectl delete -f policies/templates.yaml
helm uninstall gatekeeper -n gatekeeper-system
kubectl delete namespace gatekeeper-system
```

**Rappels** : Gatekeeper v3.24+ pour `targets[].code[].engine: Rego` avec `source.version: v1`. L'audit est périodique et en lecture seule. `status.violations` est tronqué par la limite de violations (20 par défaut) ; `status.totalViolations` donne le total. `enforcementAction: dryrun` observe, `warn` avertit, `deny` refuse.

## D.4 Kyverno 1.20+

```bash
# Installation (adapter la version du chart)
helm repo add kyverno https://kyverno.github.io/kyverno/
helm repo update
helm search repo kyverno/kyverno --versions
helm install kyverno kyverno/kyverno -n kyverno --create-namespace \
  --version <VERSION_CHART> \
  --set features.policyExceptions.enabled=true \
  --set features.policyExceptions.namespace=policy-exceptions \
  --wait

# Vérifier les CRD et les politiques
kubectl get crd | grep -E 'policies\.kyverno\.io|kyverno\.io'
kubectl get validatingpolicies,mutatingpolicies,generatingpolicies,imagevalidatingpolicies -A
kubectl get policyexceptions -A
kubectl get policyreports -A
kubectl get clusterpolicyreports 2>/dev/null || true
kubectl get validatingwebhookconfigurations | grep kyverno
kubectl -n kyverno get pods

# Appliquer et tester
kubectl apply -f policies/
kubectl apply -f manifests/
kubectl apply --dry-run=server -f manifest.yaml
kubectl explain validatingpolicy.spec
kubectl describe validatingpolicy <nom>

# CLI Kyverno
kyverno apply policies/ --resource manifests/
kyverno apply policies/ --resource manifests/ --exception exception.yaml
kyverno test tests/
```

**Rappels** : en 1.20, les types legacy `ClusterPolicy`/`Policy` ne s'exécutent plus. Les exceptions CEL sont `policies.kyverno.io/v1` et nécessitent l'activation Helm et un namespace dédié. Les résultats d'exception apparaissent comme `skip` dans les rapports.

## D.5 Kubernetes, Git et audit

```bash
# Contexte et inspection
kubectl config current-context
kubectl get ns
kubectl get all -n <namespace>
kubectl describe <ressource> <nom> -n <namespace>
kubectl logs deploy/<nom> -n <namespace>
kubectl auth can-i <verbe> <ressource> -n <namespace>

# kind (nettoyage destructif du cluster de lab)
kind get clusters
kind delete cluster --name <nom>

# Git
git status
git diff
git diff --check
git log --oneline -10
git show --stat HEAD
git rev-parse --short HEAD

# Intégrité et préparation des preuves
sha256sum artifacts/tfplan
(cd artifacts && sha256sum -c SHA256SUMS)
jq '.' plan.json
jq '.resource_changes[] | {address, type, actions: .change.actions}' plan.json
```

**Bonnes pratiques** : ne publiez jamais un plan JSON ou un état sans vérifier qu'il ne contient pas de secrets ; en cas de doute, chiffrez l'artifact et limitez l'accès au stockage. Les commandes de suppression (`destroy`, `delete cluster`, `helm uninstall`, `state rm`) sont destructives : vérifiez le contexte avant exécution.

# Annexe E — Corrigés des TP et de l'examen

Corrigés indicatifs : plusieurs solutions correctes sont possibles. Les extraits supposent les versions indiquées dans les modules ; adaptez les noms, versions et options à votre environnement. Les valeurs de secrets sont factices ou générées localement.

## E.1 TP 1 — Cycle local, drift et état

### Résultats attendus

1. `tofu init` télécharge `hashicorp/local` et `hashicorp/random`, crée `.terraform` et `.terraform.lock.hcl`. Le lock file contient les versions et checksums ; il se commit dans un vrai dépôt.
2. `tofu validate` renvoie `Success! The configuration is valid.`
3. Le plan initial avec `env=dev`, `service=risk-api`, `replicas=2` annonce `4 to add` : `random_pet.suffix`, `random_password.token`, `local_file.manifest` et `local_sensitive_file.token`. La data source `local_file.seed` est lue pendant le plan et n'est pas comptée.
4. `tofu apply tfplan` crée `generated-<release>.manifest` et `generated-<release>.token`. Le manifeste contient le service, l'environnement, les réplicas, le nom de release et `seed_sha256`. La sortie `token` est masquée par `(sensitive value)`.
5. `tofu plan -var="env=qa" ...` échoue sur la validation de `env` avec le message prévu.
6. Changer `replicas` de 2 à 3 modifie uniquement `local_file.manifest` (`~`) ; le mot de passe et le `random_pet` ne sont pas recréés.
7. Après ajout manuel de `manual_drift=true`, `tofu plan -detailed-exitcode` renvoie `2` et propose une mise à jour en place qui retire la ligne. Après apply, le code vaut `0`.
8. `tofu state rm local_sensitive_file.token` suivi d'un plan montre une création `+` du fichier de jeton : l'état ne connaît plus la ressource, le fichier existe encore. Ne pas appliquer : restaurer l'état ou réimporter.

### Points de vigilance et erreurs fréquentes

- `random_pet` n'est pas recréé au changement de `replicas` : si c'est le cas, vérifiez qu'une entrée du `random_pet` ou un `locals` ne dépend pas par erreur de `replicas`.
- `seed.txt` doit exister avant le plan (data source locale) et être référencé via `${path.module}`.
- Le jeton est présent en clair dans `terraform.tfstate` malgré `sensitive = true` : ne pas commiter l'état, ne pas afficher `state show` en public, préférer un état chiffré (module 3).
- `tofu plan` sans `-var` échoue car `env` et `service` n'ont pas de valeur par défaut ; fournissez-les ou créez un fichier `terraform.tfvars` non secret.
- Distinguer le lock file des providers (`.terraform.lock.hcl`) du verrou d'état (backend). En local, le verrouillage distribué n'est pas équivalent à un backend distant.

### Nettoyage

Destroy des ressources avec les mêmes variables, suppression des fichiers générés, du plan, de l'état et du dossier `.terraform` (voir module 2).

## E.2 TP 2 — Modules, environnements, état chiffré et tests

### Résultats attendus

- Le module `release_bundle` expose des variables validées (`env` limité à `dev`, `staging`, `prod`, `replicas` entre 1 et 10), crée `random_pet`, `random_password`, `local_file "release_manifest"` et `local_sensitive_file`, et expose les sorties utiles.
- `tofu test -verbose` dans le module exécute deux scénarios : `manifest_content` (run `apply`, assertions sur `environment=dev` et `replicas=2`) et `env_invalide` (run `plan`, `expect_failures = [var.env]`). Les deux passent.
- Dans `envs/dev` et `envs/prod`, les états sont séparés (répertoires et backends distincts). Chaque environnement a sa propre passphrase. Un `grep "risk-api" terraform.tfstate` ne trouve rien en clair ; le début de l'état montre une enveloppe chiffrée (par exemple `encrypted_data`).
- Une mauvaise passphrase fait échouer `tofu plan` sans modifier les ressources. Sans la passphrase, l'état et le plan ne sont pas lisibles : c'est le comportement attendu.
- `envs/prod` et `envs/dev` n'accèdent pas aux mêmes sorties et ne partagent pas les mêmes fichiers générés.
- Après renommage de `local_file "release_manifest"` en `local_file "manifest_v2"` et ajout du bloc `moved` dans le module :

```hcl
moved {
  from = local_file.release_manifest
  to   = local_file.manifest_v2
}
```

le plan ne montre aucune destruction/création du fichier ; `tofu state list` affiche `module.bundle.local_file.manifest_v2` (ou l'adresse correspondant à votre nom de module) et plus l'ancienne adresse.

### Erreurs fréquentes

- `expect_failures` sur un run `apply` alors que la validation échoue au plan : utiliser `command = plan`.
- Bloc `moved` placé à la racine avec les adresses sans `module.bundle` : les adresses doivent correspondre au niveau où le bloc est déclaré. À l'intérieur du module, utilisez les adresses locales ; à la racine, préfixez par `module.bundle`.
- Oublier de mettre à jour toutes les références après le renommage (`outputs.tf`, dépendances) : le plan peut recréer une ressource ou échouer.
- `enforced = true` sans fournir la passphrase : l'opération échoue volontairement. Conservez la passphrase du lab ou détruisez l'état avant de la perdre.
- Un test qui laisse des fichiers `generated-*` : vérifiez que le test utilise bien un `run` avec apply/destroy ou nettoyez ces fichiers après le test.
- Providers non verrouillés : commitez `.terraform.lock.hcl` et vérifiez les plateformes ciblées avec `tofu providers lock`.

### Nettoyage

Détruire les ressources des deux environnements avec leurs passphrases, puis supprimer les répertoires d'état et de travail. Avec un backend distant, nettoyer les buckets/tables uniquement après vérification qu'ils ne servent plus.

## E.3 TP 3 — Pipeline local sécurisé

### Résultats attendus

- Le plan est créé avec `TF_VAR_state_passphrase`, `tofu plan -out=../artifacts/tfplan`, puis converti avec `tofu show -json`. Le dossier `artifacts/` contient `tfplan`, `tfplan.json`, `SHA256SUMS`.
- Le fichier de plan est chiffré par OpenTofu (`enforced = true`) et ne laisse pas lire les valeurs en clair avec `grep`. Le JSON de plan est considéré comme un artifact sensible (métadonnées et valeurs éventuelles) : permissions restreintes, stockage protégé, pas de publication publique.
- `apply.sh` exige `TF_VAR_state_passphrase`, `APPROVED_BY` et `APPROVED_PLAN_SHA256`. Il compare le hash réel de `artifacts/tfplan` au hash approuvé et vérifie `SHA256SUMS` avant d'appliquer le plan exact.
- Le chemin nominal crée `infra/generated-release.txt` avec `change=CHG-1042` et `service=risk-api` ; le jeton est dans un fichier séparé en `0600`.
- Cas négatifs :
  1. mauvais hash → refus avant tout appel à `apply` ;
  2. `APPROVED_BY` absent → refus ;
  3. après modification de `terraform.tfvars` (`CHG-9999`) sans nouveau plan, le plan approuvé et le fichier généré contiennent encore `CHG-1042` : le plan est une photo. Pour appliquer le nouveau ticket, refaire `plan.sh`, réapprouver le nouveau hash, puis `apply.sh`.
- `drift.sh` renvoie `0` sans dérive. Après modification manuelle de `generated-release.txt` ou de l'état, il renvoie `2` et le plan propose de corriger l'écart. Après réconciliation par le code, il revient à `0`.
- `audit.sh` écrit un journal lisible contenant timestamp, commit, opérateur, version de l'outil, hash du lock et hash du plan ; il ne contient ni passphrase ni jeton.

### Erreurs fréquentes

- `tofu init -lockfile=readonly` échoue si le lock file n'existe pas ou n'est pas à jour : commiter le lock ou lancer `tofu init` sans readonly lors de la mise à jour contrôlée.
- Le hash change si le plan est régénéré : c'est normal ; l'approbation doit porter sur le nouveau plan. Ne jamais contourner la vérification du hash.
- `sha256sum -c` échoue si un fichier a été modifié ou si les chemins dans `SHA256SUMS` ne correspondent pas au répertoire courant ; exécutez-le depuis `artifacts/`.
- `TF_VAR_state_passphrase` non exportée : le plan ou l'état chiffré ne peuvent pas être lus. Utilisez une variable d'environnement, jamais un `.tfvars` commité.
- Oublier de refaire `plan.sh` après changement de variable : le fichier de release ne change pas. C'est le comportement attendu du plan enregistré.
- `tofu destroy` avec le chiffrement actif exige aussi la passphrase ; ne supprimez pas la clé avant d'avoir détruit ou sauvegardé l'état.
- Dans le workflow OIDC modèle, le job `apply` doit utiliser un rôle différent du `plan`, un environnement protégé et une condition `sub` étroite ; ne pas donner `id-token: write` à tous les jobs.

### Nettoyage

Détruire les ressources locales avec `tofu destroy -auto-approve` et la passphrase, puis supprimer `artifacts`, les fichiers générés, `.terraform`, l'état et le lock de lab si nécessaire. Vérifier qu'aucun secret ne reste dans les fichiers temporaires.

## E.4 TP 4 — Politiques OPA/Rego

### Politique attendue

La politique complète de référence est celle de 5.2.2. Les points de correction essentiels :

```rego
package main

import rego.v1

required_tags := {"env", "owner", "cost_center"}
allowed_regions := {"eu-west-3", "eu-west-1"}
allowed_registries := {"registry.hf.internal/", "ghcr.io/acme-hedge/"}
```

- `valid_tag(tags, tag)` vérifie que la valeur existe, est une chaîne et n'est pas vide après `trim_space` ; ne pas se contenter de `tags[tag]` sans garde.
- `deny` sur les tags itère sur toutes les ressources `aws_*` en `create` ou `update` et utilise `object.get(after, "tags", {})` pour gérer l'absence de tags.
- Le chiffrement EBS lit `after.encrypted`, RDS lit `after.storage_encrypted`, S3 vérifie la présence d'une configuration `server_side_encryption_configuration` non vide selon le schéma utilisé. En production, vérifiez si la version du provider déplace le chiffrement S3 vers une ressource dédiée.
- La région est contrôlée avec `startswith(after.availability_zone, region)` pour l'une des régions autorisées.
- `valid_image` exige un préfixe autorisé, interdit `:latest` et vérifie un tag ou un digest ; les images Kubernetes testent chaque conteneur.
- `default allow := false` et `allow if count(deny) == 0` : un refus non vide bloque l'allow.
- Les actions `delete` ne déclenchent pas les contrôles de création/mise à jour ; les champs absents ne doivent pas provoquer d'erreur d'évaluation (gardes `is_string`, `is_object`, `object.get`).

### Tests attendus

Les tests de 5.2.3 couvrent tags manquants, EBS non chiffré, mauvaise région, image non autorisée, image valide et `allow`. Ajoutez au minimum :

- un test S3 non chiffré avec le message exact ;
- un test base `aws_db_instance` avec `storage_encrypted = false` ;
- un test image `:latest` ;
- un test plan valide complet qui vérifie `main.deny == set()` et `main.allow == true` ;
- un test d'action `delete` ou de champ absent qui vérifie qu'il n'y a pas de faux positif inattendu.

Exemple de test S3 conforme au style de la politique :

```rego
test_s3_unencrypted_denied if {
  main.deny == {"aws_s3_bucket.audit : chiffrement requis"} with input as {
    "resource_changes": [{
      "address": "aws_s3_bucket.audit",
      "mode": "managed",
      "type": "aws_s3_bucket",
      "change": {
        "actions": ["create"],
        "after": {"tags": {"env": "prod", "owner": "compliance", "cost_center": "cc-7"}}
      }
    }]
  }
}
```

### Résultats des commandes

- `opa fmt -w policy/`, `opa check --strict policy/`, `opa test -v policy/` et `conftest verify --policy policy/` passent.
- `conftest test --policy policy fixtures/valid_plan.json` et `fixtures/deploy-good.yaml` renvoient `0`.
- `insecure_plan.json` et `deploy-bad.yaml` renvoient un code non nul avec les messages de tags, chiffrement, région ou image attendus.
- `opa eval` sur `data.main.deny` retourne l'ensemble complet ; `data.main.allow` vaut `true` sur le plan valide et `false` sur l'invalide.
- Le test de mutation (retirer une condition de chiffrement dans une copie) fait échouer `opa test`, puis la restauration fait repasser les tests.

### Erreurs fréquentes

- Paquet nommé autre que `main` sans `--namespace`/`--all-namespaces` : Conftest ignore silencieusement les règles. Gardez `package main` ou ciblez le paquet.
- Politique testée sur HCL brut au lieu du plan JSON : la structure de `input` est différente ; utilisez `tofu show -json` pour le plan.
- Utiliser `tags[tag]` sans vérifier que `tags` est un objet ou que la valeur est une chaîne : un `not` peut devenir vrai de façon inattendue sur un champ absent.
- Vérifier seulement « il existe un deny » : un test doit vérifier l'ensemble exact des messages pour détecter les faux positifs et les règles manquantes.
- Oublier que `sensitive` ne supprime pas les valeurs sensibles du plan JSON : ne publiez pas l'artifact.

## E.5 TP 5 — Gatekeeper

### Résultats attendus

- Le cluster kind `tp5` est créé, Gatekeeper est installé dans `gatekeeper-system` avec la version de chart vérifiée, et les CRD Gatekeeper sont présents.
- `legacy-bad` est créé dans `default` avant les contraintes, sans labels requis et avec `docker.io/nginx:latest`. Après la passe d'audit (environ 60 s, attendez plus au démarrage), il apparaît dans `status.violations` des deux contraintes (`K8sRequiredLabels` et `K8sAllowedRepos`) ; `status.totalViolations` est renseigné.
- Les templates utilisent `targets[].code[]` avec `engine: Rego` et `source.version: "v1"`, et la syntaxe `violation contains {"msg": msg} if { ... }` ; les contraintes sont en `constraints.gatekeeper.sh/v1beta1` et `enforcementAction: deny`.
- Résultats d'admission :
  - `bad-labels` : refusé (labels `owner` et `cost-center` manquants) ;
  - `bad-image` : refusé (dépôt `docker.io/` non autorisé) ;
  - `good-app` : admis ;
  - `exempt-bad` dans `dev-sandbox` : admis car le namespace est dans `excludedNamespaces`.
- `legacy-bad` n'est pas supprimé : l'audit est en lecture seule.
- Le test avec `enforcementAction: warn` montre que l'objet est créé avec un avertissement ; remettre ensuite `deny`.
- Le test négatif d'affaiblissement du template (condition de dépôt retirée) laisse passer l'image non autorisée ; la restauration rétablit le refus. En conditions réelles, tester avec `gator` et/ou `--dry-run=server` en CI.

### Erreurs fréquentes

- Appliquer les contraintes avant que les CRD des templates soient établies : appliquez `templates.yaml`, attendez les CRD, puis `constraints.yaml`.
- Schéma OpenAPI absent ou incomplet : la contrainte peut être rejetée ou les paramètres non validés. Déclarez `type: object` et `labels` de type tableau de chaînes.
- Syntaxe Rego v1 dans le champ legacy `rego:` : erreur de syntaxe ; utilisez `code[].source.version: "v1"` sans `import rego.v1` dans le template Gatekeeper.
- `status.violations` vide : vérifiez le namespace des objets, l'intervalle d'audit, les logs `gatekeeper-audit`, et que le match de la contrainte inclut bien `apiGroups: ["apps"]`, `kinds: ["Deployment"]`.
- `status.violations` tronqué : la limite par défaut est de 20 violations par contrainte ; `status.totalViolations` donne le total. Pour l'inventaire complet, utilisez les logs d'audit/métriques ou ajustez la limite en connaissance de cause.
- `failurePolicy: Ignore` : si Gatekeeper est indisponible, les admissions ne sont pas bloquées ; c'est un choix de disponibilité qui réduit la protection. Pour les contrôles critiques, préférez une haute disponibilité et une procédure d'urgence testée.
- Nettoyage : supprimer les contraintes avant les templates, puis désinstaller le chart et supprimer le cluster kind.

## E.6 TP 6 — Kyverno 1.20

### Résultats attendus

- Kyverno est installé avec le chart compatible avec la version 1.20+ (exemple : chart 3.10.0 pour Kyverno 1.20.0) et les valeurs `features.policyExceptions.enabled=true` et `features.policyExceptions.namespace=policy-exceptions`. Les CRD `policies.kyverno.io` sont présents.
- Les politiques CEL (`ValidatingPolicy`, `MutatingPolicy`, `GeneratingPolicy`, éventuellement `ImageValidatingPolicy`) sont acceptées. Aucun ancien `ClusterPolicy` n'est utilisé : en 1.20, les types legacy ne s'exécutent plus.
- `bad-team` (sans label `team`) est refusé par `require-team-label` ; `bad-image` (image `docker.io/nginx:latest`) est refusé par la politique d'images ; `good-app` est admis et reçoit le label `managed=kyverno` grâce à la mutation.
- La création du namespace `team-alpha` déclenche la génération du ConfigMap `kyverno-defaults` dans ce namespace (attendre quelques secondes).
- `legacy-batch` dans `default`, sans label `team` mais avec l'annotation `security.company.com/ticket-id`, est admis par l'exception `policies.kyverno.io/v1` ; sans l'annotation, ou pour un autre nom, le refus revient. L'exception contient `policyRefs`, `matchConditions` et un contrôle compensatoire `validations`.
- Les `PolicyReport`/`ClusterPolicyReport` montrent les résultats des politiques sur les ressources existantes, avec des `fail` pour les non-conformes et des `skip` pour l'exception. Les objets refusés à l'admission ne sont pas persistés : leur tentative peut ne pas apparaître comme ressource en échec dans un rapport.

### Erreurs fréquentes

- Utiliser `kyverno.io/v1` `ClusterPolicy` : aucune exécution en 1.20. Migrer vers `policies.kyverno.io/v1` (`ValidatingPolicy`, etc.).
- Oublier `validationActions: [Deny]` ou utiliser un mauvais `matchConstraints` (apiGroups `apps`, ressources `deployments`, opérations `CREATE`/`UPDATE`).
- Expression CEL qui échoue sur un champ absent : utilisez `has(...)`, `object.get`/options CEL et testez avec le CLI et un cluster de test. Vérifiez la syntaxe avec `kubectl explain validatingpolicy.spec` pour votre version.
- Exception dans un namespace autre que `policy-exceptions` ou fonctionnalité non activée : l'exception est ignorée. Le namespace de l'exception doit être en lecture seule pour les équipes et les exceptions doivent expirer.
- Exception trop large (nom seul sans namespace, ou sans contrôle compensatoire) : créez des `matchConditions` étroites et des `validations` (ticket, réplicas limités, etc.), avec `expiresAt` et un ticket.
- Rapports vides ou en retard : les rapports sont produits par les contrôleurs en arrière-plan ; attendez, vérifiez les pods Kyverno et les webhooks. Distinguez l'admission (refus) de l'audit des ressources existantes.
- `ImageValidatingPolicy` : nécessite des clés/racines de confiance et des images signées ; documentez le prérequis plutôt que de simuler une validation d'image non testée.
- Nettoyage : supprimer politiques et exceptions, désinstaller Kyverno, supprimer namespaces et cluster kind.

## E.7 Examen final — corrigé et barème

### Partie A — Connaissances (20 points)

**A1 (4 pts)** `sensitive = true` demande à l'outil de masquer la valeur dans l'affichage et de la traiter comme sensible dans certaines sorties/plans, mais la valeur reste en clair dans l'état, dans les fichiers de plan, dans les sorties JSON détaillées, les sauvegardes, les logs mal filtrés et les environnements d'exécution. Ce n'est ni un chiffrement, ni un contrôle d'accès. Contrôles complémentaires : chiffrement de l'état et des plans, stockage des secrets dans un coffre/KMS avec accès minimal et rotation, réduction des secrets dans les variables/plan (secret manager, ressources éphémères, `manage_master_user_password`), masquage des logs, permissions strictes sur états/artifacts, audit des accès. 1 point pour le masquage, 1 pour au moins trois endroits, 2 pour les contrôles et la distinction affichage/protection.

**A2 (4 pts)** SSE-KMS chiffre côté serveur : le stockage et le fournisseur voient les objets chiffrés au repos, mais un appelant autorisé à déchiffrer avec la clé KMS peut lire la valeur. Le chiffrement client OpenTofu chiffre avant d'écrire l'état ou le plan, avec une clé dérivée ou fournie localement (PBKDF2/AES-GCM, KMS externe, etc.) : même un lecteur du bucket ou une sauvegarde volée ne voit que du chiffré, ce qui protège contre une compromission du stockage, des sauvegardes ou des logs. Il ne protège pas contre une personne qui exécute `tofu` avec la clé ni contre le rejeu d'un ancien état. En cas de perte de clé/passphrase, l'état et les plans chiffrés sont irrécupérables sans `fallback`/sauvegarde de clé : prévoir sauvegarde, rotation et procédure de récupération testée. 2 points pour la comparaison, 2 pour la perte de clé/limites.

**A3 (4 pts)** Risques : (1) blast radius commun — un rôle apply compromis ou une erreur de pipeline peut écrire dans tous les environnements ; (2) erreur de sélection de workspace (`terraform workspace select prod` oublié) ou variable/workspace mal ciblé applique le mauvais changement ; (3) états dans un même backend : permissions, verrouillage et audit communs ; séparation des approbations difficile et risque de copier un état d'un environnement à l'autre. Alternatives : un répertoire/état/backend par environnement, comptes ou projets cloud séparés, rôles OIDC distincts `plan`/`apply`/`drift` par environnement, environnements CI protégés et approbation liée au plan, promotion par version de module. 3 risques (2 pts) et alternative (2 pts).

**A4 (4 pts)** Le plan est revu avant l'apply et l'approbation doit porter sur l'artifact exact ; le hash lie l'approbation au contenu du plan. Si l'apply replanifie, l'état ou les ressources ont pu changer (drift, autre apply, expiration de credentials, variable modifiée), les valeurs peuvent différer et les politiques revues ne plus correspondre : c'est une fenêtre TOCTOU. L'apply doit donc recevoir le plan enregistré, vérifier le hash/checksum et l'identité de l'approbateur. 2 pts pour le lien approbation/plan, 2 pour le risque de replanification.

**A5 (4 pts)** `ConstraintTemplate` définit le type de contrainte (CRD), le schéma des paramètres et la logique Rego ; `Constraint` est l'instance qui fixe les paramètres, le périmètre (`match`) et l'action (`deny`/`dryrun`/`warn`). Sans contrainte, un template ne contrôle rien. Kyverno : `ValidatingPolicy` valide et refuse ; `MutatingPolicy` modifie l'objet ; `GeneratingPolicy` crée des ressources (par exemple un ConfigMap par namespace) ; `ImageValidatingPolicy` vérifie signatures/attestations d'images. L'ancien `ClusterPolicy` n'est plus exécuté par les contrôleurs ni le CLI en 1.20 : il faut migrer vers les types `policies.kyverno.io/v1` et les exceptions CEL. 2 pts Gatekeeper, 2 pts Kyverno.

### Partie B — Analyse Terraform (20 points)

**B1.1 (4 pts)** Classement attendu :

- **Critique — RDS remplacée avec `storage_encrypted` passant de `true` à `false`** : remplacement de la base de production, risque de perte de données/disponibilité de trading et non-conformité de chiffrement. S'il n'y a pas de snapshot final, la perte peut être définitive.
- **Critique — bucket S3 `public-read` créé** : exposition potentielle des journaux d'audit (ou données) à tout Internet, selon les blocages au niveau du compte ; violation de confidentialité.
- **Critique/élevé — volume EBS remplacé (`eu-west-3a` → `us-east-1a`, `encrypted: true` → `false`)** : perte des données du volume lors du remplacement, déplacement hors région autorisée, volume recréé non chiffré et indisponibilité du service.
- **Élevé — mot de passe `random_password` remplacé** : rotation non planifiée ; les consommateurs peuvent échouer, le secret de l'état change et l'ancien secret peut rester utilisable. À corréler avec le changement des entrées.
- **Moyen/élevé — `local_sensitive_file.token` remplacé** : nouveau jeton écrit, éventuelle rupture de cohérence avec le manifeste ou les consommateurs ; vérifier permissions et rotation.
- **Moyen — manifeste `local_file.manifest_v2` modifié en place de dev vers prod** : risque de configurer un composant de production avec des valeurs de dev (réplicas, environnement) ; pas de recréation mais changement de comportement.

4 points : au moins trois risques correctement classés et expliqués, dont RDS/S3/EBS ; 2 points si classement partiel ou sans conséquence.

**B1.2 (4 pts)** Conditions possibles (une par contrôle, 1 pt chacune) :

```rego
# Chiffrement EBS : refuser si le champ n'est pas vrai
deny contains "EBS non chiffré" if { rc := input.resource_changes[_]; rc.type == "aws_ebs_volume"; some a in rc.change.actions; a in {"create","update"}; object.get(rc.change.after, "encrypted", false) != true }
# Tags : refuser si env ou owner absent/vide sur une ressource aws_*
deny contains "tags manquants" if { rc := input.resource_changes[_]; startswith(rc.type, "aws_"); some a in rc.change.actions; a in {"create","update"}; tags := object.get(rc.change.after, "tags", {}); some t in {"env","owner"}; not (is_string(tags[t]) && trim_space(tags[t]) != "") }
# Région : zone EBS hors eu-west-3/eu-west-1
deny contains "région interdite" if { rc := input.resource_changes[_]; rc.type == "aws_ebs_volume"; some a in rc.change.actions; a in {"create","update"}; az := rc.change.after.availability_zone; not az_autorisee(az) }
# Exposition : bucket public
deny contains "bucket public" if { rc := input.resource_changes[_]; rc.type == "aws_s3_bucket"; some a in rc.change.actions; a in {"create","update"}; object.get(rc.change.after, "acl", "") in {"public-read","public-read-write","authenticated-read"} }
# Remplacement : refuser tout remplacement d'une ressource critique sans approbation explicite
deny contains "remplacement interdit" if { rc := input.resource_changes[_]; rc.type in {"aws_db_instance","aws_ebs_volume"}; count([x | x := rc.change.actions[_]; x == "delete"]) > 0; count([x | x := rc.change.actions[_]; x == "create"]) > 0 }
```

Les points peuvent aussi être formulés en CEL ; l'essentiel est que la condition échoue sur le plan et soit testée. 4 pts : chiffrement, tags, région/exposition, remplacement correctement ciblés.

**B1.3 (4 pts)** Causes probables : (1) une entrée du module ou une variable a changé (région, chiffrement, tags, `replicas`, `env`) ou une valeur par défaut a été modifiée ; (2) les entrées de `random_password` (longueur, caractères spéciaux, `keepers`) ou un mécanisme de rotation/taint ont changé, ce qui recrée le mot de passe et le fichier sensible qui en dépend ; (3) mise à jour de provider/module ou changement de code non visible dans le résumé, ou dérive/état incohérent. Détection : `git diff` et historique ; comparer les variables/inputs du module ; lire le plan détaillé (`tofu show`/JSON) pour les `replace_paths` et causes ; vérifier `keepers`/lifecycle ; exécuter `tofu plan` avec les mêmes variables/lock ; ajouter `lifecycle { prevent_destroy = true }` sur les ressources critiques et des politiques qui refusent les remplacements non approuvés. 2 pts causes, 2 pts détection/prévention.

**B2.1 (4 pts)** Problèmes : mot de passe en dur dans le code et comme valeur par défaut (fuite dans Git, état et logs) ; provider AWS non épinglé (`version` absent) ; backend local non chiffré/non verrouillé/partagé ; `skip_final_snapshot = true` et absence de chiffrement stockage/backups/protection ; pas de tags ni de versionnement ; variable non marquée sensible. Quatre problèmes suffisent pour 4 pts.

**B2.2 (4 pts)** Extrait corrigé (adapter les noms/versions) :

```hcl
terraform {
  required_version = ">= 1.8.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.60"
    }
  }
  backend "s3" {
    bucket         = "hf-tfstate-prod-<unique>"
    key            = "positions/terraform.tfstate"
    region         = "eu-west-3"
    encrypt        = true
    dynamodb_table = "tfstate-locks" # ou use_lockfile = true selon version vérifiée
  }
  # OpenTofu : ajouter le bloc encryption (key_provider + method + state/plan)
  # avec une clé KMS/coffre, sans secret en dur.
}

provider "aws" {
  region = "eu-west-3"
}

variable "db_password" {
  type      = string
  sensitive = true
  # pas de default : fournir via coffre/OIDC/secret manager
}

resource "aws_db_instance" "positions" {
  engine                    = "postgres"
  instance_class            = "db.t3.medium"
  username                  = "positions"
  password                  = var.db_password
  allocated_storage         = 100
  storage_encrypted         = true
  skip_final_snapshot       = false
  final_snapshot_identifier = "positions-final-<unique>"
  backup_retention_period   = 7
  deletion_protection       = true
  tags = {
    env   = "prod"
    owner = "trading"
  }
}
```

Ne pas exposer le mot de passe dans un `output` ; si une sortie contient une donnée sensible, la marquer `sensitive = true`, ce qui reste un masquage d'affichage, pas un chiffrement. Pour la base, préférer un mot de passe géré par le service (`manage_master_user_password` selon provider) ou une ressource éphémère/secret manager ; `sensitive` ne suffit pas.

Points : versions/lock + backend distant chiffré/verrouillé (2 pts) ; secret sans valeur en dur + `sensitive` + source externe/rotation (1 pt) ; chiffrement, sauvegarde, `skip_final_snapshot=false`, tags (1 pt).

### Partie C — Politique Rego (20 points)

**C1 (12 pts)** Exemple de politique complète :

```rego
package main

import rego.v1

required_tags := {"env", "owner"}
allowed_regions := {"eu-west-3", "eu-west-1"}
allowed_registry := "registry.hf.internal/"

default allow := false

allow if count(deny) == 0

valid_tag(tags, tag) if {
  is_string(tags[tag])
  trim_space(tags[tag]) != ""
}

zone_allowed(az) if {
  is_string(az)
  some region in allowed_regions
  startswith(az, region)
}

valid_image(image) if {
  is_string(image)
  startswith(image, allowed_registry)
  not endswith(image, ":latest")
}

is_ebs_mutation(rc) if {
  rc.mode == "managed"
  rc.type == "aws_ebs_volume"
  some action in rc.change.actions
  action in {"create", "update"}
  is_object(rc.change.after)
}

deny contains msg if {
  rc := input.resource_changes[_]
  is_ebs_mutation(rc)
  object.get(rc.change.after, "encrypted", false) != true
  msg := sprintf("%s : chiffrement requis", [rc.address])
}

deny contains msg if {
  rc := input.resource_changes[_]
  is_ebs_mutation(rc)
  tags := object.get(rc.change.after, "tags", {})
  is_object(tags)
  some tag in required_tags
  not valid_tag(tags, tag)
  msg := sprintf("%s : tag %s manquant", [rc.address, tag])
}

deny contains msg if {
  rc := input.resource_changes[_]
  is_ebs_mutation(rc)
  not zone_allowed(rc.change.after.availability_zone)
  msg := sprintf("%s : zone interdite", [rc.address])
}

deny contains msg if {
  input.kind == "Deployment"
  some c in input.spec.template.spec.containers
  image := object.get(c, "image", "")
  not valid_image(image)
  msg := sprintf("Deployment %s : image %s non autorisée", [
    object.get(object.get(input, "metadata", {}), "name", "sans-nom"), image
  ])
}
```

Justifications : seules les actions `create`/`update` sont contrôlées ; les `delete` ne déclenchent pas ces règles. Les champs absents (`tags`, `encrypted`, image) sont traités avec `object.get`, `is_object`, `is_string` ou `valid_image` pour éviter les faux positifs et les erreurs d'évaluation ; une image absente est convertie en chaîne vide et refusée. `allow` exige l'absence totale de `deny`. 12 pts : 4 règles correctes (8 pts), gardes/actions `delete`/allow (2 pts), clarté et messages (2 pts).

**C2 (8 pts)** Tests (adapter les messages à votre politique ; chaque test vaut environ 1,5–2 pts) :

```rego
package main_test

import data.main
import rego.v1

valid_ebs := {
  "resource_changes": [{
    "address": "aws_ebs_volume.ledger",
    "mode": "managed",
    "type": "aws_ebs_volume",
    "change": {
      "actions": ["create"],
      "after": {
        "encrypted": true,
        "availability_zone": "eu-west-3a",
        "tags": {"env": "prod", "owner": "trading"}
      }
    }
  }]
}

test_valid_ebs_allowed if {
  main.deny == set() with input as valid_ebs
  main.allow == true with input as valid_ebs
}

test_ebs_unencrypted_denied if {
  main.deny == {"aws_ebs_volume.ledger : chiffrement requis"} with input as {
    "resource_changes": [{
      "address": "aws_ebs_volume.ledger",
      "mode": "managed",
      "type": "aws_ebs_volume",
      "change": {
        "actions": ["create"],
        "after": {
          "encrypted": false,
          "availability_zone": "eu-west-3a",
          "tags": {"env": "prod", "owner": "trading"}
        }
      }
    }]
  }
}

test_ebs_missing_tag_denied if {
  main.deny == {"aws_ebs_volume.ledger : tag owner manquant"} with input as {
    "resource_changes": [{
      "address": "aws_ebs_volume.ledger",
      "mode": "managed",
      "type": "aws_ebs_volume",
      "change": {
        "actions": ["create"],
        "after": {
          "encrypted": true,
          "availability_zone": "eu-west-3a",
          "tags": {"env": "prod"}
        }
      }
    }]
  }
}

test_untrusted_image_denied if {
  main.deny == {"Deployment risk-api : image docker.io/nginx:1.29 non autorisée"} with input as {
    "kind": "Deployment",
    "metadata": {"name": "risk-api"},
    "spec": {"template": {"spec": {"containers": [{"image": "docker.io/nginx:1.29"}]}}}
  }
}

test_latest_image_denied if {
  main.deny == {"Deployment risk-api : image registry.hf.internal/risk-api:latest non autorisée"} with input as {
    "kind": "Deployment",
    "metadata": {"name": "risk-api"},
    "spec": {"template": {"spec": {"containers": [{"image": "registry.hf.internal/risk-api:latest"}]}}}
  }
}
```

Ajoutez un test `delete` (aucun deny) et un test d'image valide (`deny == set()`). 8 pts : au moins quatre scénarios (positif, chiffrement, tag, image) et messages exacts ; 2 pts pour `:latest`/delete ; 1 pt pour lisibilité/assertions d'ensemble exact.

### Partie D — Politiques Kubernetes (20 points)

**D1.1 (4 pts)** Non : le template utilise le champ legacy `targets[].rego` (Rego v0), la syntaxe `violation[{"msg": msg}]` sans `if`, et ne déclare pas de version v1. Correction complète :

```yaml
apiVersion: templates.gatekeeper.sh/v1
kind: ConstraintTemplate
metadata:
  name: k8srequiredlabels
spec:
  crd:
    spec:
      names:
        kind: K8sRequiredLabels
      validation:
        openAPIV3Schema:
          type: object
          properties:
            labels:
              type: array
              items:
                type: string
  targets:
    - target: admission.k8s.gatekeeper.sh
      code:
        - engine: Rego
          source:
            version: "v1"
            rego: |
              package k8srequiredlabels

              violation contains {"msg": msg} if {
                some label in input.parameters.labels
                not input.review.object.metadata.labels[label]
                msg := sprintf("missing label %v", [label])
              }
```

Remarques : dans Gatekeeper, `source.version: "v1"` active Rego v1 ; `import rego.v1` n'est pas nécessaire (et les imports non déclarés dans `libs` peuvent être refusés). Le schéma OpenAPI déclare le paramètre `labels`. 2 pts diagnostic, 2 pts réécriture correcte.

**D1.2 (3 pts)** Contrainte :

```yaml
apiVersion: constraints.gatekeeper.sh/v1beta1
kind: K8sRequiredLabels
metadata:
  name: require-deployment-labels
spec:
  enforcementAction: deny
  match:
    kinds:
      - apiGroups: ["apps"]
        kinds: ["Deployment"]
    excludedNamespaces: ["kube-system", "gatekeeper-system", "dev-sandbox"]
  parameters:
    labels: ["owner", "cost-center"]
```

**D1.3 (3 pts)** Après une passe d'audit (intervalle par défaut 60 s), exécuter `kubectl get k8srequiredlabels require-deployment-labels -o yaml` et lire `status.violations` / `status.totalViolations` ; vérifier les logs `gatekeeper-audit` et les événements. `status.violations` est tronqué par défaut à 20 entrées par contrainte (`--constraint-violations-limit`), alors que `status.totalViolations` donne le total ; pour l'inventaire complet, utilisez l'audit/logs/métriques. `failurePolicy: Ignore` signifie que si le webhook Gatekeeper est injoignable/échoue, l'admission laisse passer l'objet (fail-open) au lieu de le refuser : disponibilité préservée mais protection diminuée, d'où l'importance de la haute disponibilité, de la supervision et des procédures d'urgence. 2 pts pour l'audit/limites, 1 pt pour `failurePolicy`.

**D2.1 (5 pts)** Réécriture CEL :

```yaml
apiVersion: policies.kyverno.io/v1
kind: ValidatingPolicy
metadata:
  name: require-team-label
spec:
  validationActions: [Deny]
  matchConstraints:
    resourceRules:
      - apiGroups: ["apps"]
        apiVersions: ["v1"]
        operations: ["CREATE", "UPDATE"]
        resources: ["deployments"]
  validations:
    - expression: >-
        has(object.metadata.labels) &&
        has(object.metadata.labels.team) &&
        object.metadata.labels.team.trim() != ''
      message: "Le label team est requis et ne doit pas être vide."
    - expression: >-
        object.spec.template.spec.containers.all(c,
          c.image.startsWith('registry.hf.internal/') &&
          !c.image.endsWith(':latest'))
      message: "Les images doivent provenir de registry.hf.internal/ sans tag :latest."
```

Points : type/version et `validationActions` (1), `matchConstraints` correct (1), label CEL avec champ absent (1,5), images CEL (1,5). Les noms exacts de certains champs peuvent varier selon la version mineure : vérifier `kubectl explain validatingpolicy.spec`.

**D2.2 (5 pts)** Exception :

```yaml
apiVersion: policies.kyverno.io/v1
kind: PolicyException
metadata:
  name: allow-legacy-batch
  namespace: policy-exceptions
spec:
  policyRefs:
    - name: require-team-label
      kind: ValidatingPolicy
  matchConditions:
    - name: match-legacy-batch
      expression: >-
        object.metadata.namespace == 'default' &&
        object.metadata.name == 'legacy-batch' &&
        has(object.metadata.annotations) &&
        'security.company.com/ticket-id' in object.metadata.annotations &&
        object.metadata.annotations['security.company.com/ticket-id'] != ''
  validations:
    - expression: "object.spec.replicas <= 1"
      message: "Exception limitée à 1 réplica."
  expiresAt: "2027-03-31T00:00:00Z"
  properties:
    reason: "Migration batch legacy"
    ticket: "SEC-1234"
    approved-by: "platform-security"
```

Valeurs Helm : `features.policyExceptions.enabled=true`, `features.policyExceptions.namespace=policy-exceptions` (vérifier les noms dans votre version du chart). Limiter le namespace évite que n'importe quelle équipe crée une exception dans son propre namespace ; avec RBAC strict, seuls les administrateurs sécurité peuvent créer/modifier les exceptions, et chaque exception est revue/expirée. 3 pts pour l'exception correcte (policyRefs, match étroit, contrôle compensatoire, expiration), 2 pts pour l'activation/limitation et la justification.

### Partie E — Cas d'incident (20 points)

**E1 (5 pts)** Deux problèmes distincts : (1) **modification non autorisée en production** — le security group de la base accepte `0.0.0.0/0:5432`, ce qui expose potentiellement la base à Internet ; l'appel vient d'un rôle humain `platform-admin` dont les identifiants étaient dans un coffre partagé, donc il faut supposer une compromission de ces identifiants ou un usage interne non tracé ; (2) **exposition de secret dans un artifact CI et accès anormal** — le plan contient un mot de passe en clair et a été téléchargé par un compte de service inattendu, ce qui suggère une compromission du stockage CI/compte de service et une fuite du secret. Actifs : base de production et données de trading, security group/réseau, rôle IAM `platform-admin`, secrets dans le plan, stockage CI/artifacts, comptes de service et pipelines, état IaC. Vérifier prioritairement : journaux CloudTrail/console de l'appel de 23:40 (identité, IP, MFA, actions, sessions), si d'autres ressources ont été modifiées, logs de connexions/base et flux réseau vers le port 5432, portée des secrets présents dans le plan et leur validité, logs de téléchargement des artifacts et identité du compte de service, modifications de workflows/identités CI. 5 pts : deux problèmes, actifs et vérifications prioritaires.

**E2 (5 pts)** Ordre proposé : préserver les preuves (exporter les logs, ne pas supprimer l'artifact ni les traces) ; déclencher la cellule incident et informer le risk owner ; **containment réseau** : retirer `0.0.0.0/0` du security group (restaurer les CIDR approuvés ou isoler la base tout en maintenant le chemin de trading nécessaire avec une règle d'urgence revue), vérifier qu'aucune exfiltration n'a eu lieu ; **révoquer** les sessions/identifiants du rôle `platform-admin` et du compte de service CI suspect, désactiver les clés/jetons concernés, tourner le mot de passe de la base et les autres secrets présents dans le plan ; restreindre l'accès au stockage d'artifacts et geler les pipelines non essentiels ; tracer chaque action (ticket, horodatage, opérateur), communiquer avec les équipes trading pour ne pas couper l'activité ; ne pas se contenter d'une correction manuelle silencieuse. 5 pts : préservation, confinement, rotation/révocation, continuité, traçabilité.

**E3 (5 pts)** Corriger la dérive par le chemin normal : modifier la configuration IaC (ou utiliser un plan d'urgence revu) pour rétablir les règles réseau attendues, faire un plan, le faire approuver et l'appliquer ; vérifier que le job de drift revient à `0`. Rétablir la confiance dans l'état/artifacts : vérifier l'intégrité de l'état (hash/version/sauvegarde, accès), le chiffrer/rotation des clés si la passphrase ou l'état a pu être exposé, examiner tous les accès état/artifacts, supprimer les versions d'artifacts contenant le secret et vérifier la rétention ; confirmer que les identifiants compromis sont révoqués, tourner les secrets, vérifier les journaux de la base et du réseau (pas d'accès non autorisé), vérifier les workflows CI et les autres téléchargements. Clôturer après une période de surveillance, un post-mortem et la mise à jour des contrôles ; conserver les preuves. 5 pts : réconciliation, vérification état/secrets, contrôles de non-réexposition, clôture/preuves.

**E4 (5 pts)** Améliorations durables : (1) **identités** : supprimer le partage du rôle `platform-admin` et les secrets de coffre d'équipe, utiliser OIDC/sessions courtes par personne, MFA, break-glass approuvé et révoqué automatiquement, moindre privilège et séparation plan/apply ; (2) **pipeline/artifacts** : ne jamais mettre de secret en clair dans un plan (secret manager/ressources éphémères, rotation), chiffrer et restreindre les artifacts, signer/attester les plans, vérifier le hash, isoler les comptes de service par job et alerter sur les téléchargements anormaux ; (3) **politiques/détection** : politique Conftest bloquant les security groups `0.0.0.0/0` sur bases et les secrets en clair, politiques Kubernetes équivalentes, drift planifié + SIEM/alertes sur modifications manuelles, revue des accès et tests de restauration. Preuves à conserver : journaux CloudTrail/console, logs d'accès aux artifacts et téléchargements, hash/approbations des plans, journaux de rotation/révocation, chronologie et post-mortem, résultats des politiques et du job de drift, preuves de surveillance post-incident. 5 pts : trois améliorations concrètes (3 pts) et preuves d'audit (2 pts).
