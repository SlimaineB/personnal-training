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
