# Version condensée — IaC & Policy as Code

Lecture 5 minutes. Chaque idée renvoie à la section complète correspondante.

## L'essentiel en 7 idées

### 1. IaC, idempotence et dérive
L'IaC (Infrastructure as Code) décrit l'état désiré dans des fichiers versionnés plutôt qu'une suite de scripts manuels. L'idempotence garantit que réappliquer le code produit le même état final, comme une recette identique ; la dérive (drift) est l'écart entre code, état et réalité. Corriger à la main sans ticket recrée l'écart et rend le prochain `apply` (application) surprenant en production.

[Approfondir : État, plan et drift →](cours-complet.html#12-etat-plan-et-drift-la-source-de-verite-nest-pas-le-code-seul)

### 2. État, plan et lockfile
L'état (`tfstate`) associe les ressources réelles aux objets du code, le plan est la photo des changements calculés et le lockfile fige les versions des providers (fournisseurs). L'état et le plan contiennent identifiants, clés et chaînes de connexion, et `sensitive = true` ne masque que l'affichage, pas le contenu stocké. Un état ou plan committé fuit des secrets : utilisez un backend distant (stockage de l'état) chiffré, verrouillé et sauvegardé, et appliquez un plan hashé (empreinte), revu puis tel quel.

[Approfondir : Secrets et état →](cours-complet.html#42-secrets-et-etat-ce-qui-fuit-ou-et-comment)

### 3. Modules, environnements et workspaces
Un module regroupe du code réutilisable et versionné, mais un environnement comme le développement (dev) ou la production (prod) doit être isolé par compte, backend, rôle et approbation. Un workspace partage le même backend et n'est donc pas une frontière de sécurité, comme deux tiroirs dans le même coffre. Séparer les environnements évite qu'un plan mal ciblé modifie les ressources de trading.

[Approfondir : Workspaces →](cours-complet.html#32-environnements-repertoires-workspaces-ou-stacks)

### 4. Identité CI courte avec OIDC
OIDC (OpenID Connect) permet à un job de CI (intégration continue) d'échanger un jeton éphémère contre un rôle cloud temporaire, sans clé longue durée dans le dépôt. La trust policy (politique de confiance) doit restreindre l'émetteur, l'audience (`aud`) et le sujet (`sub`, lié au dépôt ou au job). Séparez rôles plan et apply, limitez `id-token: write` au job concerné et n'exécutez jamais une PR (pull request) non fiable avec ce droit.

[Approfondir : OIDC en CI →](cours-complet.html#43-oidc-en-ci-identites-courtes-et-roles-separes)

### 5. OPA, Rego et Conftest
OPA (Open Policy Agent) est un moteur de politique qui sépare la décision, écrite en Rego (langage de politique), de son intégration en CI, à l'admission Kubernetes (contrôle à l'entrée) ou via une API (interface applicative). Conftest applique ces politiques à des fichiers YAML (format structuré), HCL (HashiCorp Configuration Language, langage Terraform) ou des plans JSON (format de données), au plus tôt sur le plan. En Rego, `default allow := false` impose le refus par défaut, `deny contains msg if` accumule les refus, et `not` est vrai sur un champ absent : vérifiez `is_object(after)` et testez avec `opa test`.

[Approfondir : OPA, Rego et style →](cours-complet.html#51-opa-et-rego-mecanismes-et-style)

### 6. Gatekeeper
Gatekeeper est un webhook (point de contrôle appelé par l'API Kubernetes) qui utilise OPA : le ConstraintTemplate porte la logique Rego, la Constraint fixe match et enforcementAction (`deny`, `warn` ou `dryrun`, simulation). Sans contrainte, aucun contrôle n'est actif ; l'audit est périodique et `status.violations` est tronqué à 20 éléments, donc lisez `totalViolations`. Un `dryrun` permanent donne une fausse conformité, un `failurePolicy` (politique d'échec) mal réglé peut bloquer ou laisser passer, et Gatekeeper ne modifie ni ne génère.

[Approfondir : Audit et enforcement Gatekeeper →](cours-complet.html#62-audit-enforcement-et-exploitation)

### 7. Kyverno et exceptions
Kyverno est un moteur de politique Kubernetes CEL-first (CEL, Common Expression Language) qui valide, mute (modifie), génère et vérifie les images de conteneurs. En version 1.20, les anciens ClusterPolicy et Policy ne s'exécutent plus : utilisez ValidatingPolicy, MutatingPolicy, GeneratingPolicy et ImageValidatingPolicy, avec validationActions pour distinguer Deny, Audit et Warn. Une PolicyException doit être activée, rangée dans un namespace (espace de noms) dédié, datée et compensée ; trop large, elle contourne le contrôle.

[Approfondir : Kyverno, architecture et types →](cours-complet.html#71-architecture-et-types-de-politiques)

## Les 5 pièges à éviter

- Committer état ou plan, ou croire que `sensitive = true` protège : le secret reste lisible ; chiffrez le backend et faites tourner.
- Workspace ne sépare pas dev de prod : il partage le backend ; séparez comptes, backends et rôles.
- `id-token: write` pour tous les jobs ou `sub` trop large : limitez le droit au job concerné et resserrez la trust policy.
- Gatekeeper en `dryrun` ou ancien `ClusterPolicy` Kyverno : fausse conformité ou politique inerte ; passez en `deny` et migrez vers CEL.
- Écrire une exception sans expiration ni contrôle compensatoire, ou une règle Rego non testée : datez, compensez et testez cas valides et invalides.

## Si vous ne retenez que cinq choses

- Code, état et plan sont la vérité ; une dérive se corrige dans Git, pas en console.
- L'état et le plan sont des secrets : chiffrement, verrouillage, accès minimal et rotation.
- La CI utilise une identité OIDC courte, des rôles plan/apply séparés et un plan hashé appliqué tel quel.
- Une politique utile est testée sur le plan JSON, à l'admission puis en audit, avec refus par défaut.
- Une exception est nominative, temporaire, motivée, compensée et revue ; rapports et tests de restauration font la preuve.
