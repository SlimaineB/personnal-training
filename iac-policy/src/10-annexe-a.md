# Annexe A : Glossaire

<!-- ESSENTIEL:DEBUT -->
## En bref

Glossaire des termes employés dans le cours. Les définitions sont orientées pratique ; les nuances importantes sont signalées dans la colonne « Piège ».

## Parcours du chapitre

- Lisez le détail ci-dessous pour les exemples, les tableaux et les références.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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
<!-- DETAIL:FIN -->
