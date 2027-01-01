# Module 3 : Modules, environnements et state avancé

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Passer d'un projet unique à une plateforme demande trois choses : des modules réutilisables, des environnements réellement isolés et un état protégé. Ce module traite ces trois sujets ensemble, car ils se renforcent : un bon module réduit la duplication, une bonne séparation limite le blast radius, et un état bien protégé rend la réutilisation sûre.

## 2. L'intuition

> **À retenir** : Un module réutilisable a une interface étroite, ne configure pas les fournisseurs et possède des tests. Un répertoire par environnement critique, avec compte, backend, rôle et approbation distincts, vaut mieux qu'un workspace partagé. L'état doit être chiffré, versionné, verrouillé, cloisonné et accessible au moindre privilège. Les migrations passent par `moved` ou `import`, et toute version est épinglée.

## 3. La construction mentale

![Carte du chapitre : Module 3 : Modules, environnements et state avancé](assets/parcours/03-modules-environnements.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **3.1 Concevoir des modules réutilisables**
- **3.2 Environnements : répertoires, workspaces ou stacks**
- **3.3 État avancé : backend distant, verrouillage et chiffrement**
- **3.4 Versions, migration d'adresses et tests de modules**

## 4. Le mécanisme réel

### 3.1 Concevoir des modules réutilisables

Un **module** est un paquet de configuration HCL réutilisable, avec une interface : des variables d'entrée, des sorties et des versions de fournisseurs requises. Un module de racine est le répertoire depuis lequel on exécute l'outil ; un module enfant est appelé par `module "nom" { source = ... }`. L'interface doit être étroite : quelques variables nécessaires, des valeurs par défaut sûres, des validations, des sorties utiles. Exposer toutes les variables internes transforme le module en boîte à surprises et rend les évolutions impossibles sans casser les appelants.

Un bon module respecte plusieurs règles de composition. Il a une responsabilité claire : réseau, identité, stockage ou application, jamais « tout-en-un ». Il déclare les fournisseurs dont il a besoin dans `required_providers` avec des contraintes de version, mais ne contient pas de bloc `provider` : c'est le module de racine qui choisit la région, le compte ou l'alias. Il ne stocke pas de secrets en clair et ne renvoie pas de mot de passe en sortie non sensible. Il documente ses variables et garantit qu'une option `create = false` ne crée réellement rien. Enfin, il est versionné par un tag ou un commit immuable, avec un changelog : ajouter une variable avec une valeur par défaut compatible est un changement mineur, renommer ou supprimer une variable est un changement majeur.

L'analogie de la fonction bien typée est utile. Une fonction de bibliothèque ne devrait pas dépendre d'une variable globale cachée ni écrire dans un fichier par effet de bord imprévu. Un module doit pouvoir être appelé deux fois dans le même projet, avec deux jeux de paramètres, sans collision de noms ni conflit de fournisseur. C'est pourquoi on évite les noms codés en dur et les providers configurés à l'intérieur. Les sorties doivent exposer ce dont l'appelant a besoin, pas toute la structure interne.

La testabilité fait partie de la conception. Un module sans test est un module dont la régression sera découverte en production. Les tests déclaratifs (`*.tftest.hcl` avec `tofu test` ou `terraform test`) permettent de fournir des entrées, d'exécuter un plan ou un apply et de vérifier des assertions : nom généré, nombre de ressources, contenu d'une sortie, comportement d'une validation. On couvre au moins un cas nominal et un cas d'erreur. Pour un module `release_bundle`, par exemple, on vérifie que `env = "prod"` produit le préfixe attendu, que `replicas = 11` est refusé et que `create = false` ne produit aucune ressource. Les fixtures de test ne doivent contenir aucun secret réel ; les données sont anonymisées.

Les sources de modules méritent aussi une politique. Un module local n'accepte pas de numéro de version : sa version est celle du dépôt. Un module de registre accepte une contrainte comme `~> 2.3`. Un module Git doit être épinglé par un tag immuable (`?ref=v2.3.1`) ou un commit, jamais par `ref=main` en production, car le contenu peut changer sans modification chez l'appelant. Un module communautaire doit être relu puis épinglé : il peut contenir des ressources inattendues ou transmettre des données à un fournisseur. Pour un fonds, préférez des modules internes revus, avec un propriétaire identifié et une revue par les équipes sécurité pour les modules réseau, identité et stockage.

### 3.2 Environnements : répertoires, workspaces ou stacks

Le choix du motif d'environnement détermine l'isolation, la lisibilité et le risque d'erreur. Les **répertoires par environnement** utilisent un module de racine par dossier (`envs/dev`, `envs/prod`), chacun avec son backend et sa clé d'état, tout en partageant les modules. L'isolation de l'état est forte, le risque de cibler le mauvais environnement est faible car le chemin est visible, et la duplication reste limitée à quelques fichiers de racine. C'est le choix recommandé pour séparer développement, pré-production et production d'un fonds.

Les **workspaces** sont des instances nommées d'un même module de racine, avec un état séparé mais le même code et le même backend physique. Ils sont pratiques pour des copies éphémères, des prévisualisations de branche ou des tenants identiques. Ils ne constituent pas une frontière de sécurité : tous les états vivent dans le même stockage et sont accessibles avec le même rôle si les identités ne sont pas séparées. La variable `terraform.workspace` introduit un comportement caché : le même code se comporte différemment selon le workspace courant, ce qui complique la revue et les tests. Un `workspace select` oublié peut faire planifier la production dans le mauvais contexte.

Les **stacks ou dépôts séparés** offrent une isolation maximale, avec des backends, des cycles de vie et parfois des équipes distinctes. Le coût est une coordination plus lourde et une duplication de gouvernance. Ce modèle convient à de très grandes organisations ou à des domaines réglementés séparés. Quelle que soit l'option, le principe reste le même : la frontière de sécurité doit être visible dans le dépôt, le backend, les identités et le pipeline, pas seulement dans un préfixe de nom de ressource.

Un tableau de décision résume les compromis : répertoires pour une isolation forte avec peu de duplication ; workspaces pour des environnements jetables sans exigence de cloisonnement ; stacks pour une autonomie à grande échelle. Pour un fonds, la production de trading doit avoir son propre compte ou projet cloud, son propre état, son propre rôle d'application et sa propre approbation. La promotion se fait par version de module et par artefact, jamais par copie manuelle de fichiers entre dossiers. Les fichiers de racine restent minces : ils déclarent les modules, les paramètres, les sorties et le backend, rien de plus.

### 3.3 État avancé : backend distant, verrouillage et chiffrement

L'état est un actif critique et doit satisfaire cinq propriétés. Il doit être **chiffré au repos** : chiffrement côté stockage (SSE-KMS par exemple) et, si la menace inclut la lecture du bucket ou du fichier, chiffrement côté client avec OpenTofu. Il doit être **versionné** : versionnement d'objet avec rétention ou sauvegardes régulières, et restauration testée. Il doit être **verrouillé** : un seul écrivain à la fois. Il doit être **cloisonné** : une clé d'état par environnement et par domaine de blast radius. Enfin, il doit être **accessible au moindre privilège** : lecture seule pour les jobs de plan et de dérive, écriture uniquement pour le job d'application, journalisation des accès.

Un backend distant typique combine un bucket, une clé, une région, le chiffrement et un mécanisme de verrouillage. Sur S3, on utilise historiquement une table DynamoDB pour le verrou, et les versions récentes de Terraform peuvent utiliser un verrou natif basé sur un objet (`use_lockfile`). OpenTofu propose ses propres évolutions : vérifiez la version avant de supprimer un composant. Les bonnes pratiques du bucket sont classiques mais indispensables : bloquer l'accès public, activer le versionnement, journaliser les accès (journal de bucket ou événements de données), restreindre la politique aux rôles de plan et d'application, isoler la clé KMS par environnement, activer la suppression MFA si disponible et alerter sur toute lecture inhabituelle. Un job de dérive en lecture seule ne reçoit que les droits de lecture, sans écriture.

Le chiffrement client d'OpenTofu ajoute une serrure sur le coffre. Le principe est de dériver une clé (par exemple avec PBKDF2 et une phrase secrète, ou via un KMS ou un coffre), de chiffrer l'état et le plan avec AES-GCM, et d'imposer le chiffrement (`enforced = true`) pour refuser d'écrire en clair si la configuration manque. La phrase ou la clé doit venir d'un coffre ou d'une variable d'environnement, jamais d'un `.tfvars` commité. Après application, on vérifie qu'une valeur connue n'apparaît plus en clair dans le fichier. Deux précautions : perdre la clé ou la phrase rend l'état irrécupérable, donc il faut documenter et tester la procédure de récupération ; et le chiffrement client ne protège pas contre une personne qui exécute l'outil avec la clé ni contre le rejeu d'un ancien état. La rotation de clé, la rétention des versions et la séparation des identités restent nécessaires.

Pour migrer un état existant non chiffré vers OpenTofu, on sauvegarde d'abord l'état et on teste la restauration. On configure ensuite une méthode transitoire non chiffrée en repli (`fallback`), on applique pour réécrire l'état dans le nouveau format, puis on retire le repli et on passe en mode imposé. Un exemple chiffré : un état de 4 Mo contient 18 attributs sensibles répartis sur 40 ressources. Une lecture non autorisée du bucket exposerait ces 18 valeurs ; avec SSE-KMS et chiffrement client, un lecteur du bucket sans clé ne voit que du chiffré, et chaque lecture autorisée reste journalisée. La protection n'est complète que si les rôles, la clé et les journaux sont eux-mêmes bien configurés.

### 3.4 Versions, migration d'adresses et tests de modules

Épingler les versions est une mesure de reproductibilité autant qu'une mesure de sécurité. Les fournisseurs sont contraints par des plages compatibles (`~> 5.0` accepte les versions 5.x mais pas 6.0), le fichier `.terraform.lock.hcl` est commité et les empreintes des plateformes utilisées sont vérifiées. Un changement de version de fournisseur est une modification de code : il passe par une pull request dédiée, avec lecture du changelog et plan d'essai. Pour les modules, on utilise des tags immuables ou des commits. Les images et actions de CI sont épinglées par empreinte ou par SHA, pas par un tag mobile.

Les migrations d'adresses sont une source classique d'accidents. Renommer un bloc ou déplacer un module change son adresse dans l'état. Pour l'éviter, on déclare la correspondance dans le même changement que le renommage, avec un bloc `moved` qui indique l'ancienne et la nouvelle adresse. Le plan doit alors montrer zéro destruction et zéro création pour cette ressource. Un `moved` mal ciblé laisse l'ancienne ressource dans l'état et crée un doublon. Pour rattacher une ressource déjà existante, on utilise un bloc `import` ou la commande `import` avec l'adresse cible et l'identifiant réel ; après import, on relit le plan, car des attributs non représentables dans le code peuvent proposer des modifications.

Les tests de modules offrent un filet de sécurité avant la promotion. Un test déclaratif peut exécuter un plan avec deux jeux de variables et vérifier des sorties, ou simuler une création locale avec les fournisseurs `local` et `random`. On teste les invariants : nom préfixé par l'environnement, nombre de fichiers générés, validation qui rejette une région interdite, sortie absente quand `create = false`. On teste aussi les cas négatifs : un test qui ne vérifie que le chemin heureux ne prouve pas qu'une validation fonctionne. Les tests doivent rester rapides et sans accès réseau ni secret réel ; les tests d'intégration cloud, s'ils existent, tournent dans un compte de test dédié avec des ressources jetables.

Le TP 2 rassemble ces briques : un module réutilisable, deux environnements `dev` et `prod` avec des états séparés, un état chiffré avec OpenTofu, des tests de module et une preuve de migration d'adresse. Le livrable attendu n'est pas seulement un code qui fonctionne, mais une démonstration que le plan ne détruit rien d'inattendu, que l'état ne contient plus de secret en clair et que les tests échouent quand on introduit une régression volontaire.

## 5. L'application

**Objectifs du chapitre**

- Concevoir des modules réutilisables, composables et testables, sans piéger les appelants.
- Choisir entre environnements par répertoires, workspaces ou stacks, et justifier la frontière de blast radius.
- Configurer un état distant ou local chiffré, avec versionnement, contrôle d'accès et verrouillage.
- Épingler providers et modules, migrer des adresses avec `moved`/`import` et écrire des tests `tofu test`/`terraform test`.
- Réaliser le TP 2 : module réutilisable, environnements dev/prod, état chiffré, tests et preuve de migration.

**Mise en pratique guidée**

- **3.4 TP 2 : Modules, environnements, état chiffré et tests** — construire un module `release_bundle`, deux environnements `dev` et `prod` avec états séparés, chiffrer l'état OpenTofu en local (ou configurer un backend distant verrouillé en variante), tester le module et démontrer une migration `moved`.
  - Étapes : Étape 1 : Créer l'arborescence et le module · Étape 2 : Créer les environnements et chiffrer l'état · Étape 3 : Migration `moved` et lecture du plan · Étape 4 : Versions et preuve

## 6. La vérification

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
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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

Les **workspaces** sont pratiques pour des environnements jetables ou des copies d'un même ensemble (prévisualisation de branche, tenant identique), pas pour séparer la production d'un fonds. Un workspace ne change ni le backend physique ni les droits IAM : tous les états sont dans le même bucket et accessibles avec le même rôle si vous ne séparez pas les identités. La variable `terraform.workspace` crée des comportements cachés : le même code se comporte différemment selon le workspace courant, ce qui complique la revue et les tests.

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

## 3.4 TP 2 : Modules, environnements, état chiffré et tests

**Objectif** : construire un module `release_bundle`, deux environnements `dev` et `prod` avec états séparés, chiffrer l'état OpenTofu en local (ou configurer un backend distant verrouillé en variante), tester le module et démontrer une migration `moved`.

**Prérequis** : `tofu` 1.7+ pour le chiffrement d'état, `jq`. Avec Terraform, le chiffrement natif n'existe pas : réalisez le TP avec un backend local et ajoutez la configuration S3 commentée comme modèle pour un compte de lab ; ne stockez aucun secret réel dans un état local non chiffré.

### Étape 1 : Créer l'arborescence et le module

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

### Étape 2 : Créer les environnements et chiffrer l'état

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

### Étape 3 : Migration `moved` et lecture du plan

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

### Étape 4 : Versions et preuve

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
<!-- DETAIL:FIN -->
