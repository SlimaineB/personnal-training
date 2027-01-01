# Annexe E : Corrigés des TP et de l'examen

<!-- ESSENTIEL:DEBUT -->
## En bref

Corrigés indicatifs : plusieurs solutions correctes sont possibles. Les extraits supposent les versions indiquées dans les modules ; adaptez les noms, versions et options à votre environnement. Les valeurs de secrets sont factices ou générées localement. 1. `tofu init` télécharge `hashicorp/local` et `hashicorp/random`, crée `.terraform` et `.terraform.lock.hcl`. Le lock file contient les versions et checksums ; il se commit dans un vrai dépôt.
2. `tofu validate` renvoie `Success! The configuration is valid.`
3. Le plan initial avec `env=dev`, `service=risk-api`, `replicas=2` annonce `4 to add` : `random_pet.suffix`, `random_password.token`, `local_file.manifest` et `local_sensitive_file.token`. La data source `local_file.seed` est lue pendant le plan et n'est pas comptée.
4. `tofu apply tfplan` crée `generated-<release>.manifest` et `generated-<release>.token`. Le manifeste contient le service, l'environnement, les réplicas, le nom de release et `seed_sha256`. La sortie `token` est masquée par `(sensitive value)`.
5. `tofu plan -var="env=qa" ...` échoue sur la validation de `env` avec le message prévu.
6. Changer `replicas` de 2 à 3 modifie uniquement `local_file.manifest` (`~`) ; le mot de passe et le `random_pet` ne sont pas recréés.
7. Après ajout manuel de `manual_drift=true`, `tofu plan -detailed-exitcode` renvoie `2` et propose une mise à jour en place qui retire la ligne. Après apply, le code vaut `0`.
8. `tofu state rm local_sensitive_file.token` suivi d'un plan montre une création `+` du fichier de jeton : l'état ne connaît plus la ressource, le fichier existe encore. Ne pas appliquer : restaurer l'état ou réimporter.

## Parcours du chapitre

- E.1 TP 1 : Cycle local, drift et état
- E.2 TP 2 : Modules, environnements, état chiffré et tests
- E.3 TP 3 : Pipeline local sécurisé
- E.4 TP 4 : Politiques OPA/Rego
- E.5 TP 5 : Gatekeeper
- E.6 TP 6 : Kyverno 1.20
- E.7 Examen final : corrigé et barème
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Corrigés indicatifs : plusieurs solutions correctes sont possibles. Les extraits supposent les versions indiquées dans les modules ; adaptez les noms, versions et options à votre environnement. Les valeurs de secrets sont factices ou générées localement.

## E.1 TP 1 : Cycle local, drift et état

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

## E.2 TP 2 : Modules, environnements, état chiffré et tests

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

## E.3 TP 3 : Pipeline local sécurisé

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

## E.4 TP 4 : Politiques OPA/Rego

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

## E.5 TP 5 : Gatekeeper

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

## E.6 TP 6 : Kyverno 1.20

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

## E.7 Examen final : corrigé et barème

### Partie A : Connaissances (20 points)

**A1 (4 pts)** `sensitive = true` demande à l'outil de masquer la valeur dans l'affichage et de la traiter comme sensible dans certaines sorties/plans, mais la valeur reste en clair dans l'état, dans les fichiers de plan, dans les sorties JSON détaillées, les sauvegardes, les logs mal filtrés et les environnements d'exécution. Ce n'est ni un chiffrement, ni un contrôle d'accès. Contrôles complémentaires : chiffrement de l'état et des plans, stockage des secrets dans un coffre/KMS avec accès minimal et rotation, réduction des secrets dans les variables/plan (secret manager, ressources éphémères, `manage_master_user_password`), masquage des logs, permissions strictes sur états/artifacts, audit des accès. 1 point pour le masquage, 1 pour au moins trois endroits, 2 pour les contrôles et la distinction affichage/protection.

**A2 (4 pts)** SSE-KMS chiffre côté serveur : le stockage et le fournisseur voient les objets chiffrés au repos, mais un appelant autorisé à déchiffrer avec la clé KMS peut lire la valeur. Le chiffrement client OpenTofu chiffre avant d'écrire l'état ou le plan, avec une clé dérivée ou fournie localement (PBKDF2/AES-GCM, KMS externe, etc.) : même un lecteur du bucket ou une sauvegarde volée ne voit que du chiffré, ce qui protège contre une compromission du stockage, des sauvegardes ou des logs. Il ne protège pas contre une personne qui exécute `tofu` avec la clé ni contre le rejeu d'un ancien état. En cas de perte de clé/passphrase, l'état et les plans chiffrés sont irrécupérables sans `fallback`/sauvegarde de clé : prévoir sauvegarde, rotation et procédure de récupération testée. 2 points pour la comparaison, 2 pour la perte de clé/limites.

**A3 (4 pts)** Risques : (1) blast radius commun, un rôle apply compromis ou une erreur de pipeline peut écrire dans tous les environnements ; (2) erreur de sélection de workspace (`terraform workspace select prod` oublié) ou variable/workspace mal ciblé applique le mauvais changement ; (3) états dans un même backend : permissions, verrouillage et audit communs ; séparation des approbations difficile et risque de copier un état d'un environnement à l'autre. Alternatives : un répertoire/état/backend par environnement, comptes ou projets cloud séparés, rôles OIDC distincts `plan`/`apply`/`drift` par environnement, environnements CI protégés et approbation liée au plan, promotion par version de module. 3 risques (2 pts) et alternative (2 pts).

**A4 (4 pts)** Le plan est revu avant l'apply et l'approbation doit porter sur l'artifact exact ; le hash lie l'approbation au contenu du plan. Si l'apply replanifie, l'état ou les ressources ont pu changer (drift, autre apply, expiration de credentials, variable modifiée), les valeurs peuvent différer et les politiques revues ne plus correspondre : c'est une fenêtre TOCTOU. L'apply doit donc recevoir le plan enregistré, vérifier le hash/checksum et l'identité de l'approbateur. 2 pts pour le lien approbation/plan, 2 pour le risque de replanification.

**A5 (4 pts)** `ConstraintTemplate` définit le type de contrainte (CRD), le schéma des paramètres et la logique Rego ; `Constraint` est l'instance qui fixe les paramètres, le périmètre (`match`) et l'action (`deny`/`dryrun`/`warn`). Sans contrainte, un template ne contrôle rien. Kyverno : `ValidatingPolicy` valide et refuse ; `MutatingPolicy` modifie l'objet ; `GeneratingPolicy` crée des ressources (par exemple un ConfigMap par namespace) ; `ImageValidatingPolicy` vérifie signatures/attestations d'images. L'ancien `ClusterPolicy` n'est plus exécuté par les contrôleurs ni le CLI en 1.20 : il faut migrer vers les types `policies.kyverno.io/v1` et les exceptions CEL. 2 pts Gatekeeper, 2 pts Kyverno.

### Partie B : Analyse Terraform (20 points)

**B1.1 (4 pts)** Classement attendu :

- **Critique : RDS remplacée avec `storage_encrypted` passant de `true` à `false`** : remplacement de la base de production, risque de perte de données/disponibilité de trading et non-conformité de chiffrement. S'il n'y a pas de snapshot final, la perte peut être définitive.
- **Critique, bucket S3 `public-read` créé** : exposition potentielle des journaux d'audit (ou données) à tout Internet, selon les blocages au niveau du compte ; violation de confidentialité.
- **Critique/élevé, volume EBS remplacé (`eu-west-3a` → `us-east-1a`, `encrypted: true` → `false`)** : perte des données du volume lors du remplacement, déplacement hors région autorisée, volume recréé non chiffré et indisponibilité du service.
- **Élevé, mot de passe `random_password` remplacé** : rotation non planifiée ; les consommateurs peuvent échouer, le secret de l'état change et l'ancien secret peut rester utilisable. À corréler avec le changement des entrées.
- **Moyen/élevé, `local_sensitive_file.token` remplacé** : nouveau jeton écrit, éventuelle rupture de cohérence avec le manifeste ou les consommateurs ; vérifier permissions et rotation.
- **Moyen, manifeste `local_file.manifest_v2` modifié en place de dev vers prod** : risque de configurer un composant de production avec des valeurs de dev (réplicas, environnement) ; pas de recréation mais changement de comportement.

4 points : au moins trois risques correctement classés et expliqués, dont RDS/S3/EBS ; 2 points si classement partiel ou sans conséquence.

**B1.2 (4 pts)** Conditions possibles (une par contrôle, 1 pt chacune) :

```rego
allowed_regions := {"eu-west-3", "eu-west-1"}

valid_tag(tags, t) if {
  is_string(tags[t])
  trim_space(tags[t]) != ""
}

zone_allowed(az) if {
  is_string(az)
  some region in allowed_regions
  startswith(az, region)
}

# Chiffrement EBS : refuser si le champ n'est pas vrai
deny contains "EBS non chiffré" if {
  rc := input.resource_changes[_]
  rc.type == "aws_ebs_volume"
  some a in rc.change.actions
  a in {"create", "update"}
  object.get(rc.change.after, "encrypted", false) != true
}

# Tags : refuser si env ou owner absent/vide sur une ressource aws_*
deny contains "tags manquants" if {
  rc := input.resource_changes[_]
  startswith(rc.type, "aws_")
  some a in rc.change.actions
  a in {"create", "update"}
  tags := object.get(rc.change.after, "tags", {})
  some t in {"env", "owner"}
  not valid_tag(tags, t)
}

# Région : zone EBS hors eu-west-3/eu-west-1
deny contains "région interdite" if {
  rc := input.resource_changes[_]
  rc.type == "aws_ebs_volume"
  some a in rc.change.actions
  a in {"create", "update"}
  az := rc.change.after.availability_zone
  not zone_allowed(az)
}

# Exposition : bucket public
deny contains "bucket public" if {
  rc := input.resource_changes[_]
  rc.type == "aws_s3_bucket"
  some a in rc.change.actions
  a in {"create", "update"}
  object.get(rc.change.after, "acl", "") in {"public-read", "public-read-write", "authenticated-read"}
}

# Remplacement : refuser tout remplacement d'une ressource critique sans approbation explicite
deny contains "remplacement interdit" if {
  rc := input.resource_changes[_]
  rc.type in {"aws_db_instance", "aws_ebs_volume"}
  count([x | x := rc.change.actions[_]; x == "delete"]) > 0
  count([x | x := rc.change.actions[_]; x == "create"]) > 0
}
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

### Partie C : Politique Rego (20 points)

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

### Partie D : Politiques Kubernetes (20 points)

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

### Partie E : Cas d'incident (20 points)

**E1 (5 pts)** Deux problèmes distincts : (1) **modification non autorisée en production**, le security group de la base accepte `0.0.0.0/0:5432`, ce qui expose potentiellement la base à Internet ; l'appel vient d'un rôle humain `platform-admin` dont les identifiants étaient dans un coffre partagé, donc il faut supposer une compromission de ces identifiants ou un usage interne non tracé ; (2) **exposition de secret dans un artifact CI et accès anormal**, le plan contient un mot de passe en clair et a été téléchargé par un compte de service inattendu, ce qui suggère une compromission du stockage CI/compte de service et une fuite du secret. Actifs : base de production et données de trading, security group/réseau, rôle IAM `platform-admin`, secrets dans le plan, stockage CI/artifacts, comptes de service et pipelines, état IaC. Vérifier prioritairement : journaux CloudTrail/console de l'appel de 23:40 (identité, IP, MFA, actions, sessions), si d'autres ressources ont été modifiées, logs de connexions/base et flux réseau vers le port 5432, portée des secrets présents dans le plan et leur validité, logs de téléchargement des artifacts et identité du compte de service, modifications de workflows/identités CI. 5 pts : deux problèmes, actifs et vérifications prioritaires.

**E2 (5 pts)** Ordre proposé : préserver les preuves (exporter les logs, ne pas supprimer l'artifact ni les traces) ; déclencher la cellule incident et informer le risk owner ; **containment réseau** : retirer `0.0.0.0/0` du security group (restaurer les CIDR approuvés ou isoler la base tout en maintenant le chemin de trading nécessaire avec une règle d'urgence revue), vérifier qu'aucune exfiltration n'a eu lieu ; **révoquer** les sessions/identifiants du rôle `platform-admin` et du compte de service CI suspect, désactiver les clés/jetons concernés, tourner le mot de passe de la base et les autres secrets présents dans le plan ; restreindre l'accès au stockage d'artifacts et geler les pipelines non essentiels ; tracer chaque action (ticket, horodatage, opérateur), communiquer avec les équipes trading pour ne pas couper l'activité ; ne pas se contenter d'une correction manuelle silencieuse. 5 pts : préservation, confinement, rotation/révocation, continuité, traçabilité.

**E3 (5 pts)** Corriger la dérive par le chemin normal : modifier la configuration IaC (ou utiliser un plan d'urgence revu) pour rétablir les règles réseau attendues, faire un plan, le faire approuver et l'appliquer ; vérifier que le job de drift revient à `0`. Rétablir la confiance dans l'état/artifacts : vérifier l'intégrité de l'état (hash/version/sauvegarde, accès), le chiffrer/rotation des clés si la passphrase ou l'état a pu être exposé, examiner tous les accès état/artifacts, supprimer les versions d'artifacts contenant le secret et vérifier la rétention ; confirmer que les identifiants compromis sont révoqués, tourner les secrets, vérifier les journaux de la base et du réseau (pas d'accès non autorisé), vérifier les workflows CI et les autres téléchargements. Clôturer après une période de surveillance, un post-mortem et la mise à jour des contrôles ; conserver les preuves. 5 pts : réconciliation, vérification état/secrets, contrôles de non-réexposition, clôture/preuves.

**E4 (5 pts)** Améliorations durables : (1) **identités** : supprimer le partage du rôle `platform-admin` et les secrets de coffre d'équipe, utiliser OIDC/sessions courtes par personne, MFA, break-glass approuvé et révoqué automatiquement, moindre privilège et séparation plan/apply ; (2) **pipeline/artifacts** : ne jamais mettre de secret en clair dans un plan (secret manager/ressources éphémères, rotation), chiffrer et restreindre les artifacts, signer/attester les plans, vérifier le hash, isoler les comptes de service par job et alerter sur les téléchargements anormaux ; (3) **politiques/détection** : politique Conftest bloquant les security groups `0.0.0.0/0` sur bases et les secrets en clair, politiques Kubernetes équivalentes, drift planifié + SIEM/alertes sur modifications manuelles, revue des accès et tests de restauration. Preuves à conserver : journaux CloudTrail/console, logs d'accès aux artifacts et téléchargements, hash/approbations des plans, journaux de rotation/révocation, chronologie et post-mortem, résultats des politiques et du job de drift, preuves de surveillance post-incident. 5 pts : trois améliorations concrètes (3 pts) et preuves d'audit (2 pts).
<!-- DETAIL:FIN -->
