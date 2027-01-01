# Module 4 : Sécuriser la chaîne IaC

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

La chaîne IaC est un système distribué : dépôt, CI, runners, identités cloud, état, plans, fournisseurs et modules. La sécuriser revient à réduire la surface d'attaque à chaque maillon, à supprimer les secrets longue durée et à produire une preuve pour chaque changement. Ce module décrit les menaces, la protection des secrets, l'identité OIDC, la séparation plan/approbation/apply et la détection de dérive.

## 2. L'intuition

> **À retenir** : La sécurité de la chaîne IaC repose sur la réduction des privilèges, l'élimination des secrets longue durée et la preuve par le hash du plan. OIDC remplace les clés statiques avec des rôles et des sujets étroits. L'état et les plans sont des secrets à chiffrer, restreindre et purger. L'approbation porte sur un plan exact, pas sur une branche. La dérive se détecte en lecture seule et se réconcilie par le chemin normal.

## 3. La construction mentale

![Carte du chapitre : Module 4 : Sécuriser la chaîne IaC](assets/parcours/04-securite-iac.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **4.1 Modèle de menace et principes de conception**
- **4.2 Secrets et état : ce qui fuit, où et comment**
- **4.3 OIDC en CI : identités courtes et rôles séparés**
- **4.4 Plan, approbation, apply et dérive**
- **4.5 Pièges et gestes du TP 3**

## 4. Le mécanisme réel

<!-- CONCEPT:oidc-jwt -->

### 4.1 Modèle de menace et principes de conception

Les scénarios réalistes sont plus utiles que les catégories abstraites. Un **contributeur compromis** pousse un changement qui ouvre un groupe de sécurité ou crée un rôle administrateur : la réponse combine revue obligatoire, propriétaires de code sur les dossiers sensibles, protection de branche et politiques sur le plan. Une **pull request malveillante** modifie le workflow de CI pour exfiltrer un secret : la réponse passe par la revue des workflows, des permissions minimales par job, des environnements protégés et des actions épinglées par SHA. Un **runner compromis** exécute du code arbitraire et lit l'état : on isole les runners, on n'expose pas de secrets aux jobs de PR non approuvés et on limite l'identité à la lecture.

D'autres scénarios complètent le tableau. Une **clé statique volée** dans un dépôt ou un journal donne un accès persistant : on la remplace par OIDC, on supprime les clés longue durée et on détecte les usages anormaux. Un **état exfiltré** expose des chaînes de connexion et des secrets : chiffrement, politique de bucket stricte, accès journalisé et détection. Un **plan altéré** avant application contourne l'approbation : hash du plan, stockage restreint, signature ou attestation, application dans un environnement protégé. Une **dérive silencieuse** modifie une règle manuellement : planning de dérive, alerte et rapprochement avec les tickets. Une **supply chain compromise** via un module ou un fournisseur malveillant : épinglage, lock file, miroir interne, revue et vérification des signatures. Un **bypass de politique** consiste à appliquer sans exécuter les contrôles : politique dans un job obligatoire, échec bloquant, séparation des rôles et audit.

Les principes de conception découlent de ces scénarios. Moindre privilège : chaque job et chaque rôle ne reçoit que les droits nécessaires. Séparation des devoirs : personne ne doit pouvoir écrire, approuver et appliquer seul un changement critique. Défense en profondeur : la protection de branche, la CI, l'identité, les politiques et les garde-fous cloud sont complémentaires. Zéro confiance dans le contenu : tout artefact est vérifié, toute dépendance est épinglée. Traçabilité : chaque changement est relié à une identité, un commit, un plan, une approbation et un résultat. Réponse à incident : les accès temporaires, les workflows et les rôles peuvent être révoqués rapidement.

Une analogie de salle des marchés aide à mémoriser : le dépôt est le registre des ordres, la CI est le trader, l'état est le portefeuille, les rôles cloud sont les limites de position. Si tout le monde partage le même badge et la même clé, une erreur en recherche peut se propager jusqu'à l'exécution sans barrière. OIDC remet un badge nominatif à durée courte, la séparation plan/apply impose une double validation, et le chiffrement de l'état et des plans protège le portefeuille même si le stockage est compromis.

### 4.2 Secrets et état : ce qui fuit, où et comment

Un secret entre dans la chaîne par une variable, un fichier `.tfvars`, une data source, un coffre ou une sortie de ressource. Il peut ensuite atterrir à cinq endroits : le fichier d'état (attributs, mots de passe générés, résultats de data sources), le plan binaire et le plan JSON, les journaux de plan et d'application (surtout en mode debug ou dans les erreurs de fournisseur), les artefacts de CI (rapports, fichiers temporaires) et le dépôt Git (fichiers `.tfvars`, exemples, historique). La première bonne pratique est de ne pas faire entrer le secret dans l'état quand c'est possible : références à un coffre, ressources éphémères compatibles avec la version, identités gérées par la plateforme ou génération côté service. Quand le secret doit être géré par IaC, on chiffre l'état, on restreint les lectures et on prévoit la rotation.

Le marquage `sensitive = true` réduit l'exposition à l'affichage, mais la valeur reste dans l'état si elle est utilisée par une ressource, et dans le plan binaire. Un fichier généré avec des permissions restreintes (`0600`) est mieux qu'un fichier lisible par tous, mais il doit aussi être ignoré par Git et jamais affiché dans un job. Un exemple chiffré : une base de données a un mot de passe de 32 caractères généré par IaC. Ce mot de passe apparaît dans l'état, dans le plan, dans la sauvegarde de l'état et peut-être dans les journaux. Faire tourner le mot de passe après une fuite ne suffit pas si d'anciennes versions de l'état restent lisibles avec l'ancienne valeur : il faut aussi purger ou rechiffrer les versions, ou définir une rétention courte et un accès audité.

Avec Terraform open source, le chiffrement natif de l'état n'existe pas : on s'appuie sur le chiffrement côté backend (S3 SSE-KMS, GCS CMEK, Azure) et on traite le plan comme un secret d'artefact, avec stockage chiffré, rétention courte et accès restreint. Avec OpenTofu, on configure le chiffrement de l'état et du plan avec `enforced = true`, la clé venant d'un KMS ou d'un coffre. Dans les deux cas, la sauvegarde et les versions de l'état font partie du périmètre de protection, car un ancien état peut contenir un secret retiré depuis du code.

La détection est utile mais ne remplace pas la prévention. Scanner le dépôt et son historique avec un outil comme gitleaks ou trufflehog permet de repérer des secrets accidentels, mais un secret poussé une fois est considéré comme compromis et doit être tourné. Les erreurs fréquentes sont le fichier `.tfvars` commité « pour partager la configuration », le plan JSON publié en artefact public pour faciliter le débogage, la sortie de module non sensible qui contient un jeton, et le secret passé en variable de workflow non protégée. La règle opérationnelle est simple : aucun secret en clair dans le dépôt, aucun secret dans un artefact public, et un coffre avec journalisation et rotation pour les secrets que la plateforme doit manipuler.

### 4.3 OIDC en CI : identités courtes et rôles séparés

OIDC (OpenID Connect) permet à un job de CI de présenter un jeton signé, à courte durée, à un fournisseur cloud qui délivre en échange des identifiants temporaires pour un rôle. Sur GitHub Actions, le job demande ce jeton avec la permission `id-token: write` ; le jeton contient des revendications comme l'émetteur (`iss`), l'audience (`aud`), le sujet (`sub`), la référence Git et l'environnement. Le jeton GitHub Actions a une durée de vie très courte, de l'ordre de cinq minutes (`exp - iat` vaut 300 secondes) ; la session cloud qui en découle est configurée pour la durée minimale nécessaire, souvent 15 à 60 minutes pour un plan, plus seulement si un apply long l'exige.

La **trust policy** (politique de confiance) est le cœur de la sécurité. Elle doit restreindre l'émetteur, l'audience et le sujet. Un sujet trop large comme `repo:organisation/*` ou une condition qui accepte n'importe quelle branche ou pull request permet à un dépôt ou un job compromis d'assumer le rôle. Un bon modèle utilise deux rôles distincts : un rôle de plan en lecture seule sur l'état et les ressources, et un rôle d'application avec des droits d'écriture limités par service et par environnement. Pour le rôle d'application, le sujet cible l'environnement protégé de production et une branche ou un tag autorisé. Les dépôts récents peuvent utiliser des sujets immuables incluant des identifiants : inspectez le jeton réel ou la documentation avant d'écrire la condition, sans recopier un exemple trouvé en ligne.

Un exemple de politique de confiance commence par autoriser l'action `AssumeRoleWithWebIdentity` sur le fournisseur OIDC du compte, avec `aud` égal à l'audience du cloud et `sub` limité au dépôt et à l'environnement de plan. La politique ne doit pas contenir de joker sur les dépôts ni accepter une PR non approuvée. Côté workflow, on déclare les permissions minimales (`contents: read`, `id-token: write`) et on limite `id-token: write` au seul job qui en a besoin. Un workflow modèle sépare un job `plan` dans un environnement `iac-plan` et un job `apply` dans un environnement protégé `iac-prod`, avec des rôles différents, un artefact de plan téléchargé et une approbation éventuelle.

Les erreurs classiques sont instructives. Donner `id-token: write` à tous les jobs, y compris à un job qui exécute du code d'une pull request non fiable, transforme cette PR en porte d'entrée vers le rôle cloud. Laisser le rôle de plan lire tous les secrets de l'organisation élargit inutilement le blast radius. Utiliser encore une clé d'accès statique stockée dans les secrets du dépôt maintient un secret longue durée à protéger, à tourner et à auditer. Enfin, oublier de vérifier la condition `sub` sur l'environnement permet à une branche de développement d'assumer le rôle de production. Un scénario chiffré : un jeton compromis d'une durée de 5 minutes donne une fenêtre d'attaque très courte, comparée à une clé statique valable des mois ; la rotation et la révocation deviennent des opérations normales plutôt que des crises.

### 4.4 Plan, approbation, apply et dérive

Pour qu'un plan ait valeur de preuve, il faut le produire dans un job sans droit d'écriture, l'analyser automatiquement (politiques sur le JSON de plan), le stocker de façon protégée, lier l'approbation à son empreinte et appliquer ce plan exact dans un job séparé, sans replanifier. Le hash SHA-256 identifie exactement le contenu approuvé. Si l'artefact est remplacé ou si le plan est recalculé, l'empreinte change et l'approbation devient invalide. Le chaînage typique est : plan chiffré et hashé, revue humaine et politiques, approbation enregistrée avec le hash, apply qui vérifie le hash et assume le rôle d'écriture, puis journal d'audit contenant commit, exécution, rôle, hash, approbateur et résultat.

Un plan est une photo prise à un instant donné. Si l'état ou l'infrastructure change entre le plan et l'application, le plan peut être obsolète. On verrouille l'état, on garde une fenêtre courte entre plan et apply, et si nécessaire on relance un plan et une approbation. Appliquer un plan enregistré ne refait pas un rafraîchissement complet comme un plan frais : c'est précisément ce qui garantit que ce qui est appliqué est ce qui a été revu, mais cela exige une discipline sur la fraîcheur et le verrouillage. Un exemple concret : un plan approuvé à 10 h 00 est appliqué à 10 h 20 ; entre-temps, un autre changement a modifié une règle de pare-feu. L'application du plan ancien peut échouer ou écraser le changement ; la bonne réponse est de relancer le plan et la revue, pas de forcer.

La **détection de dérive** s'appuie sur un job planifié en lecture seule qui exécute un plan avec `-detailed-exitcode`. Le code `0` signifie aucun changement, `2` signale une dérive ou un changement, `1` une erreur. L'option `-lock=false` évite de prendre le verrou pour une planification de lecture, à condition que le backend et le rôle le permettent. Le job n'applique rien automatiquement : il alerte et crée un ticket. Une dérive peut être légitime (action d'urgence documentée) ou dangereuse (modification manuelle non autorisée) ; dans les deux cas, elle est qualifiée, contenue si nécessaire, puis réconciliée par le chemin normal (code, revue, plan, approbation) ou par restauration de l'état désiré. Un drift qui applique tout seul annule les mesures d'urgence et casse la confiance dans le code.

La chaîne d'approvisionnement complète cette défense. On épingle les fournisseurs par contrainte et lock file, les modules par tag ou commit, les images et actions de CI par empreinte ou SHA. On utilise un miroir interne pour les fournisseurs et modules si la politique l'exige, on vérifie les signatures quand le registre les fournit et on relit les changements de version. Un module communautaire peut contenir des ressources inattendues ou exfiltrer des données via un fournisseur malveillant : préférez des modules internes revus ou des modules publics épinglés après audit. Pour un fonds, la question à poser avant d'accepter une dépendance est simple : que se passe-t-il si elle est compromise demain, et comment le détecte-t-on ?

### 4.5 Pièges et gestes du TP 3

Le TP 3 construit un pipeline local sécurisé : plan chiffré, approbation liée au hash, application du plan exact, détection de dérive et journal d'audit. L'intérêt est de manipuler les mécanismes sans compte cloud payant : on simule les rôles, on hache l'artefact, on vérifie l'approbation et on provoque une dérive contrôlée. Les gestes à acquérir sont la sauvegarde avant manipulation, la vérification du hash, la lecture des codes de sortie et la conservation des journaux sans secrets.

Les pièges sont nombreux. Committer un fichier `.tfvars` ou un plan JSON. Croire que `sensitive = true` chiffre. Donner `id-token: write` à tous les jobs ou utiliser un sujet OIDC trop large. Replanifier pendant l'apply et croire que l'approbation couvre le nouveau plan. Approuver une branche plutôt qu'un hash de plan. Laisser un rôle unique lire et écrire tous les environnements. Stocker le plan dans un artefact public ou avec une rétention de 90 jours. Détecter la dérive puis lancer un apply correctif sans revue. Enfin, oublier de scanner l'historique Git après une fuite, ou considérer qu'un secret supprimé du dernier commit est sûr.

Un exemple de bonne pratique : un job de plan s'exécute avec le rôle en lecture, produit `tfplan` et `plan.json`, calcule le SHA-256 et publie l'empreinte dans le commentaire de la pull request. Les politiques Rego évaluent `plan.json` avant l'approbation. Un humain approuve l'empreinte. Le job d'application télécharge l'artefact, recalcule le hash, vérifie qu'il correspond à l'approbation, assume le rôle d'écriture et applique `tfplan`. Le journal conserve le commit, l'exécution, le hash, l'identité de l'approbateur et le résultat. En cas d'écart, l'application s'arrête et aucune ressource n'est modifiée.

## 5. L'application

**Objectifs du chapitre**

- Modéliser les menaces d'une chaîne IaC : dépôt, CI, identités, état, plan, providers et modules.
- Protéger l'état et les secrets, et éviter que des valeurs sensibles fuient dans Git, les logs ou les artifacts.
- Remplacer les clés statiques par OIDC et des sessions courtes, avec des rôles distincts pour plan, apply et drift.
- Séparer plan et apply, approuver l'artifact exact, analyser le plan et détecter la dérive.
- Réaliser le TP 3 : pipeline local avec plan chiffré, approval lié au hash, drift et journal d'audit.

**Mise en pratique guidée**

- **4.5 TP 3 : Pipeline local sécurisé : plan, approbation, apply, drift, audit** — simuler localement une chaîne où le plan est chiffré, analysé et approuvé par hash, où l'apply refuse un plan non approuvé, où le drift est détecté et où chaque étape produit une trace d'audit. Le TP n'utilise aucun compte cloud ; les workflows et politiques IAM fournis sont des modèles à adapter.
  - Étapes : Étape 1 : Initialiser le lab · Étape 2 : Écrire les scripts de plan, d'apply et de drift · Étape 3 : Exécuter le chemin nominal et les cas négatifs · Étape 4 : Drift et audit

## 6. La vérification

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
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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

## 4.5 TP 3 : Pipeline local sécurisé : plan, approbation, apply, drift, audit

**Objectif** : simuler localement une chaîne où le plan est chiffré, analysé et approuvé par hash, où l'apply refuse un plan non approuvé, où le drift est détecté et où chaque étape produit une trace d'audit. Le TP n'utilise aucun compte cloud ; les workflows et politiques IAM fournis sont des modèles à adapter.

**Prérequis** : `tofu` avec chiffrement d'état/plan, `jq`, `sha256sum`, Git. Terraform peut suivre le TP pour la séparation plan/apply et le hash, mais le chiffrement natif du plan est OpenTofu : avec Terraform, stockez les artifacts dans un répertoire chiffré ou simulez la protection par permissions et documentez la différence.

### Étape 1 : Initialiser le lab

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

### Étape 2 : Écrire les scripts de plan, d'apply et de drift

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

### Étape 3 : Exécuter le chemin nominal et les cas négatifs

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

**Lecture pas à pas** : le premier cas échoue avant tout appel à `apply` ; le second aussi. Le troisième montre que `terraform.tfvars` contient désormais `CHG-9999` alors que le plan approuvé et le fichier de release contiennent `CHG-1042` : le plan est une photo. Ne rejouez pas l'ancien plan pour un nouveau ticket ; refaites `plan.sh`, faites réapprouver le nouveau hash, puis appliquez. Remettez `CHG-1042` dans `infra/terraform.tfvars` avant l'étape 4 ; si vous gardez `CHG-9999`, refaites d'abord plan + approbation + apply pour que l'état et le fichier de release soient cohérents. Vérifiez que les fichiers de sortie ne contiennent pas de secret dans les logs : le jeton est dans un fichier séparé en `0600`.

### Étape 4 : Drift et audit

```bash
# Restaure le ticket nominal après le cas négatif 3
sed -i 's/CHG-9999/CHG-1042/' infra/terraform.tfvars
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

### Étape 5 : Modèles OIDC et politique de rôles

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
<!-- DETAIL:FIN -->
