# Module 5 : OPA et Rego : politiques et tests

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

OPA (Open Policy Agent) est un moteur de politique générique : il évalue des règles écrites dans le langage déclaratif Rego sur une entrée JSON et des données. Conftest applique ces politiques à des fichiers de configuration. L'intérêt pour l'IaC est direct : on transforme des exigences en contrôles exécutables, testés et versionnés, appliqués au plan Terraform avant toute création de ressource.

## 2. L'intuition

> **À retenir** : OPA sépare la décision de l'application ; `input` est le dossier évalué, `data` le référentiel. En Rego v1, on décrit des règles et des compréhensions, avec `default allow := false` et `deny contains` pour accumuler les refus. Le plan JSON est le meilleur point de contrôle Terraform ; l'admission complète pour Kubernetes. Une politique se teste avec des cas positifs, négatifs et limites, et s'intègre dans un job CI obligatoire.

## 3. La construction mentale

![Carte du chapitre : Module 5 : OPA et Rego : politiques et tests](assets/parcours/05-opa-rego.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **5.1 OPA, Rego et le modèle d'évaluation**
- **5.2 Ce que l'on vérifie et à quel étage**
- **5.3 OPA CLI, Conftest et intégration continue**
- **5.4 Écrire et maintenir une politique lisible**
- **5.5 Pièges et gestes du TP 4**

## 4. Le mécanisme réel

<!-- CONCEPT:policy-as-code -->

### 5.1 OPA, Rego et le modèle d'évaluation

OPA sépare la décision de l'application. L'appelant fournit un document `input` (plan JSON, manifeste Kubernetes, requête), OPA charge les politiques et les données dans `data`, puis évalue une requête comme `data.main.deny` ou `data.main.allow`. `input` est en lecture seule. Les fichiers `.rego` sont regroupés en paquets : `package main` devient `data.main`. Une règle complète produit une seule valeur (`allow := true`), une règle partielle produit un ensemble (`deny contains msg if ...`), et une règle booléenne est vraie si son corps est satisfait. En Rego v1, on importe `import rego.v1` et on utilise `if` et `contains`.

La grande différence avec un langage impératif est l'absence de boucles et de `return`. On décrit des conditions et des compréhensions. Par exemple, `deny contains msg if { some r in input.resource_changes; r.type == "aws_s3_bucket"; r.change.after.acl == "public-read"; msg := sprintf("bucket public : %s", [r.address]) }` accumule un message par ressource non conforme. Une règle `default allow := false` garantit le refus par défaut : si aucune règle positive ne s'applique, la décision reste sûre. Une fonction pouvant retourner une valeur indéfinie (par exemple une tag absente) doit être maniée avec prudence, car `not` considère comme vrai aussi bien le faux que l'indéfini.

Les pièges de Rego sont spécifiques. `not tags[t]` est vrai si la clé est absente, mais aussi si elle vaut `false` ou si `tags` est absent ; pour exiger une chaîne non vide, on écrit une fonction `valid_tag` qui vérifie le type et la valeur. Si `after` vaut `null` lors d'une destruction, `after.tags` est indéfini : on filtre sur les actions `create` ou `update` et on vérifie `is_object(after)` avant de lire des attributs. Mélanger `deny := "..."` et `deny contains ...` dans le même paquet casse la règle ; pour accumuler plusieurs messages, on utilise uniquement `contains`. Enfin, les compréhensions sur de très gros plans peuvent coûter cher : on cible les types et les actions utiles.

Une analogie : OPA est un contrôleur des risques. `input` est le dossier de l'opération, `data` est le recueil des règles et des référentiels (régions autorisées, registres approuvés, liste d'exceptions), et chaque règle Rego est une clause vérifiée indépendamment. `deny` rassemble les motifs de refus, `allow` indique si le dossier est acceptable. Un dossier incomplet ne rend pas une clause fausse de façon bénigne : elle est indéfinie, ce qui peut rendre un `not` vrai. D'où l'importance de traiter explicitement les champs absents et de tester les cas négatifs. En CI, Conftest évalue le paquet `main` par défaut ; un paquet nommé autrement est ignoré silencieusement si l'on ne précise pas `--namespace` ou `--all-namespaces`.

### 5.2 Ce que l'on vérifie et à quel étage

Le choix de l'entrée détermine ce que la politique peut voir. Sur les fichiers **HCL statiques**, on observe la structure, les valeurs littérales et les modules, mais pas les variables résolues ni les valeurs par défaut du fournisseur : pratique pour un retour rapide en pré-commit, insuffisant pour un contrôle de sécurité complet. Sur le **plan JSON** produit par `tofu show -json`, on voit les actions, les valeurs effectives et les attributs après valeurs par défaut : c'est le point de contrôle le plus riche avant l'application, même s'il peut contenir des secrets et dépendre de la version du fournisseur. À l'**admission Kubernetes**, on voit l'objet final après mutation et valeurs par défaut, mais pas les ressources cloud sous-jacentes. En **audit ou runtime**, on observe la dérive réelle et l'usage effectif, trop tard pour bloquer mais utile pour corriger.

Pour Terraform, la politique typique vérifie quatre familles de règles : les tags obligatoires (environnement, propriétaire, centre de coût), le chiffrement des stockages, les régions ou zones autorisées et les images ou modules autorisés. Une politique complète définit les tags requis dans un ensemble, les régions permises dans un autre, une fonction `valid_tag` qui exige une chaîne non vide, une fonction `missing_required_tags` qui retourne les tags absents, et une règle `deny` qui parcourt les changements de type `create` ou `update`. On ajoute des règles ciblées : un volume non chiffré, un bucket avec un ACL public, une image qui se termine par `:latest` ou un préfixe de registre inconnu. Chaque message doit indiquer l'adresse de la ressource et ce qui manque, par exemple `aws_s3_bucket.audit : tags obligatoires manquants`.

Un exemple chiffré montre l'écart entre les étages. Un plan contient 60 changements de ressources, dont 14 créations et 3 mises à jour. Une politique sur HCL brut ne voit pas que le module `storage` reçoit par défaut `encrypted = false` dans cet appel ; une politique sur plan JSON le voit et refuse les 2 volumes concernés. À l'inverse, une politique sur HCL peut détecter un `acl = "public-read"` écrit en dur avant même que le plan soit calculé, sans credentials cloud. Les deux étages sont complémentaires : pré-commit pour le feedback immédiat, plan JSON pour la décision bloquante. Pour Kubernetes, l'admission complète en temps réel ce que le plan Terraform ne couvre pas.

Les exceptions ne doivent pas être codées comme une liste d'exemptions sans fin dans la politique. Elles vivent dans des données versionnées et revues (`data`), avec un identifiant de ticket, un propriétaire et une date d'expiration. Un test CI peut vérifier qu'aucune exception n'est expirée. Une exception liée à un namespace entier ou à un motif trop large est un trou de sécurité : elle doit cibler une ressource précise, pour une durée limitée, avec un contrôle compensatoire lorsque c'est possible. Enfin, les politiques doivent être versionnées et relues par les équipes sécurité et conformité : on doit pouvoir expliquer pourquoi un plan a été refusé et avec quelle version de politique.

### 5.3 OPA CLI, Conftest et intégration continue

Les commandes essentielles tournent autour de quatre verbes : formater, vérifier, tester, évaluer. `opa fmt -w` normalise le style. `opa check --strict` signale les imports et variables inutiles. `opa test -v policy/` exécute les règles dont le nom commence par `test_` et renvoie un code non nul en cas d'échec. `opa eval --data policy/policy.rego --input fixtures/valid_plan.json 'data.main.deny'` évalue directement une requête sur une entrée. Côté Conftest, `conftest verify --policy policy/` exécute les tests des politiques, puis `conftest test --policy policy plan.json` applique les politiques à un fichier et échoue si un `deny` est produit.

Conftest choisit le parseur selon l'extension (`.json`, `.yaml`, `.tf`) ou avec `--parser`. Pour du HCL2, on utilise `conftest parse --parser hcl2 infra/main.tf` pour observer la forme exacte de `input` avant d'écrire une politique : la structure diffère de celle du plan JSON et les variables ne sont pas résolues. On garde donc des politiques séparées pour le HCL brut et pour le plan JSON, dans des dossiers et des paquets distincts. Pour un contrôle bloquant de Terraform, on préfère le JSON issu de `tofu show -json tfplan`.

Les tests de politiques sont la partie la plus souvent négligée. Un test Rego vérifie un cas valide et un cas invalide, avec des fixtures réalistes et anonymisées. Par exemple, une fixture `valid_plan.json` doit produire `deny` vide et `allow` vrai ; une fixture `insecure_plan.json` doit produire un ou plusieurs messages contenant l'adresse de la ressource fautive. On teste aussi les cas limites : ressource en destruction (`after` nul), tags présents mais vides, image sans tag, champ absent. Un test de non-régression peut vérifier le nombre exact de messages ou le motif du message. Sans cas négatif, une politique pourrait accepter tout et passer tous les tests.

L'intégration en CI doit rendre le contrôle obligatoire. Un job de politiques commence par `conftest verify`, puis teste les fixtures valides et le plan réel. Le job doit échouer si une règle `deny` est produite, et ce job doit être requis dans la protection de branche ou dans l'environnement d'approbation. En production, l'image de conteneur est épinglée par empreinte plutôt que `latest`, et les résultats sont publiés en artefact sans exposer le plan complet s'il contient des secrets. On évite aussi de dupliquer les politiques dans plusieurs dépôts : une bibliothèque versionnée, testée et relue, consommée par les pipelines, limite la dérive entre équipes.

Un exemple de flux : une pull request modifie un module de stockage. Le job `policy` s'exécute en 20 secondes sur le plan JSON, refuse deux volumes non chiffrés et un tag de coût manquant, et affiche les trois messages. Le développeur corrige, relance, obtient un plan conforme, puis demande la revue humaine. Les politiques ont joué leur rôle de garde-fou rapide et explicable, sans bloquer sur autre chose que ce qui est écrit dans le code.

### 5.4 Écrire et maintenir une politique lisible

Une politique maintenable a un périmètre clair et un propriétaire. On évite les paquets fourre-tout qui mélangent conformité, sécurité, nommage et coût. On nomme les règles et les fonctions explicitement, on factorise les listes de référence dans des données versionnées, et on sépare les règles qui s'appliquent aux créations, aux mises à jour et aux suppressions. Les messages doivent être actionnables : au lieu de « configuration invalide », écrire « le volume `aws_ebs_volume.data` doit être chiffré (encrypted = true) ». L'équipe qui reçoit le refus doit savoir quoi corriger sans lire le code Rego.

La performance compte sur les gros plans. On filtre d'abord par type de ressource et par action, puis on regarde les attributs. On évite de parcourir plusieurs fois tout `input` pour chaque règle. On mesure sur un plan réaliste, pas sur une fixture de trois ressources. Enfin, on teste la politique contre des plans générés par les versions réelles des fournisseurs, car les noms de champs et les structures changent. Une politique testée uniquement sur un exemple écrit à la main peut casser silencieusement après une montée de version.

Les politiques de sécurité critiques et les politiques de convention n'ont pas le même régime de dérogation. Une règle de chiffrement ou d'exposition publique doit être bloquante et son exception exceptionnelle, tracée et compensée. Une règle de nommage ou d'annotation peut rester en avertissement. Cette distinction évite de créer des procédures d'exception pour tout et de banaliser le contournement. On documente pour chaque politique : objectif, périmètre, niveau de blocage, propriétaire, date de revue et procédure d'exception.

Un exemple de conception : la politique `main` regroupe les tags, le chiffrement, les régions et les images autorisées. Les régions et les registres vivent dans des fichiers de données JSON chargés avec `-d`. Une fonction `valid_image` vérifie le préfixe de registre, refuse `:latest` et exige un tag ou un digest. Deux règles `deny` distinctes produisent des messages différents pour les tags manquants et pour les images non autorisées. Les tests couvrent un plan conforme, un plan avec tags manquants, un plan avec image publique et un plan de destruction. Cette structure reste lisible quand on ajoute des règles.

### 5.5 Pièges et gestes du TP 4

Le TP 4 demande d'écrire des politiques de tags, de chiffrement, de régions et d'images, avec des tests positifs et négatifs, puis de les exécuter sur un plan Terraform et des manifestes Kubernetes avec Conftest. C'est le moment de vérifier que l'on sait écrire des fixtures, lire la sortie de `opa eval`, corriger un paquet que Conftest ignore et intégrer le tout dans une CI.

Les pièges classiques : oublier `import rego.v1` ou mélanger syntaxe v0 et v1 ; utiliser `not` sur un champ absent sans distinguer absence et valeur vide ; oublier `is_object(after)` et faire échouer la politique sur les suppressions ; nommer le paquet autre chose que `main` et croire que Conftest l'évalue ; tester seulement le cas conforme ; laisser une image sans tag passer parce que la règle ne vérifie que le suffixe `:latest` ; oublier les `initContainers` dans une politique Kubernetes ; stocker des secrets dans les fixtures ; ou rendre le job de politique non bloquant dans la CI.

Un bon réflexe de revue : ouvrir le rapport de refus et se demander si un développeur pressé peut comprendre l'action à faire en moins d'une minute. Si ce n'est pas le cas, améliorer le message avant d'ajouter une nouvelle règle. Une politique qui produit dix messages redondants pour le même problème est aussi nuisible qu'une politique qui n'en produit aucun : elle noie le signal et pousse à ignorer les résultats.

## 5. L'application

**Objectifs du chapitre**

- Comprendre le modèle OPA : documents `input`/`data`, paquets, règles complètes, règles partielles et décisions `deny`/`allow`.
- Écrire du Rego v1 lisible et sûr : `if`, `contains`, `in`, compréhensions, fonctions, gestion de l'undefined.
- Tester les politiques avec `opa test` et `conftest verify`, puis les exécuter sur un plan Terraform et des manifestes Kubernetes avec `conftest test`.
- Concevoir des politiques maintenables : périmètre, messages actionnables, exceptions datées, versionnement et intégration CI.
- Réaliser le TP 4 : politiques de tags, chiffrement, régions et images, avec tests positifs et négatifs.

**Mise en pratique guidée**

- **5.4 TP 4 : Politiques OPA/Rego pour Terraform et Kubernetes** — écrire les politiques de tags, chiffrement, région et images, les tester avec `opa test` et `conftest verify`, puis les exécuter avec `conftest test` sur un plan Terraform simulé et des manifestes Kubernetes.
  - Étapes : Étape 1 : Créer l'arborescence et les politiques · Étape 2 : Créer les fixtures · Étape 3 : Exécuter OPA et Conftest · Étape 4 : Test négatif de la politique elle-même

## 6. La vérification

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
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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

## 5.4 TP 4 : Politiques OPA/Rego pour Terraform et Kubernetes

**Objectif** : écrire les politiques de tags, chiffrement, région et images, les tester avec `opa test` et `conftest verify`, puis les exécuter avec `conftest test` sur un plan Terraform simulé et des manifestes Kubernetes.

**Prérequis** : OPA et Conftest récents ; `jq` pour lire les JSON. Aucun compte cloud n'est nécessaire.

### Étape 1 : Créer l'arborescence et les politiques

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

### Étape 2 : Créer les fixtures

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

### Étape 3 : Exécuter OPA et Conftest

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

### Étape 4 : Test négatif de la politique elle-même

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

### Étape 5 : Intégration et nettoyage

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
<!-- DETAIL:FIN -->
