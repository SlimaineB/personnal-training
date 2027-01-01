# Module 2 : OpenTofu/Terraform : HCL, état et cycle de vie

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

## 2.4 TP 1 : Projet local : cycle complet, drift et état

**Objectif** : créer un projet OpenTofu/Terraform sans cloud payant avec les providers `local` et `random`, manipuler variables, locals, outputs et data source, lire un plan, provoquer un drift simple, puis inspecter l'état et le lock file.

**Prérequis** : `tofu` ou `terraform`, `jq`, un répertoire de travail vide. Durée : 45 à 60 minutes.

### Étape 1 : Créer les fichiers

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

### Étape 2 : Initialiser, valider et planifier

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

### Étape 3 : Appliquer et inspecter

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

### Étape 4 : Modifier, valider et provoquer un drift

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

### Étape 5 : État, verrouillage et preuve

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
