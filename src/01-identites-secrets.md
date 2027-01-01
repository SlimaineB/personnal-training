# Module 2 : Identités, secrets et accès : le socle

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

En sécurité, l'attaquant n'entre souvent pas par une faille cryptographique : il se fait passer pour une identité légitime dont il a récupéré le secret. Une clé oubliée dans un script, un jeton de publication dans une variable d'environnement ou un identifiant de service jamais supprimé permettent de signer, publier ou lire des données sans déclencher le moindre scanner de vulnérabilités. Ce chapitre donne les réflexes pour réduire le nombre d'identifiants, raccourcir leur durée de vie et réagir proprement quand un secret s'échappe.

## 2. L'intuition

> **À retenir**
> - Identité, secret et autorisation sont trois choses distinctes : traitez chaque identité comme un actif avec propriétaire, droits et durée de vie.
> - Remplacez les clés statiques par OIDC, identités de charge de travail et secrets dynamiques ; gardez le coffre pour l'exception.
> - Une politique de confiance OIDC trop large annule le bénéfice de l'éphémère : dépôt exact, environnement protégé, audience vérifiée.
> - Une fuite se traite dans l'ordre : révoquer, enquêter, propager, nettoyer, prévenir.

## 3. La construction mentale

![Carte du chapitre : Module 2 : Identités, secrets et accès : le socle](assets/parcours/01-identites-secrets.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **Identité, secret et autorisation : trois notions à ne pas confondre**
- **OIDC et identités éphémères : le badge temporaire**
- **Humains et identités non humaines : gouverner tout le cycle de vie**
- **Coffres et secrets dynamiques : stocker le moins possible**
- **Fuite de secret : révoquer d'abord, nettoyer ensuite**

## 4. Le mécanisme réel

<!-- CONCEPT:oidc-jwt -->

### Identité, secret et autorisation : trois notions à ne pas confondre

Une **identité** désigne une entité qu'un système peut authentifier : un développeur, un job de CI, un Pod Kubernetes, un agent automatisé. Un **secret** est une donnée qui prouve cette identité ou ouvre l'accès à une ressource : mot de passe, clé API, jeton, certificat, clé SSH. L'**autorisation** (ou le privilège) définit ce que cette identité est en droit de faire : lire un préfixe de stockage, approuver une fusion, déployer sur un environnement. Confondre les trois conduit à des erreurs coûteuses : ajouter une MFA à un humain ne protège pas un compte de service sans propriétaire, et un jeton valide ne justifie pas un accès illimité.

L'analogie du bâtiment aide à tenir : l'identité est le badge nominatif, le secret est la clé ou le code qui prouve qu'on détient le badge, et l'autorisation est la liste des portes que ce badge peut ouvrir. Un jeton porteur ressemble à un ticket de vestiaire : quiconque le ramasse peut s'en servir jusqu'à expiration. D'où la règle de conception essentielle : **réduire le nombre de secrets et leur durée de vie avant de chercher à mieux les cacher**.

Trois mécanismes remplacent les clés statiques. L'**identité de charge de travail** (*workload identity*) fait attribuer par la plateforme d'exécution une identité vérifiable à un Pod, une VM ou un service, avec des identifiants temporaires. La **fédération OIDC** permet à un système tiers comme GitHub Actions, GitLab CI ou Argo CD de présenter un jeton signé décrivant son contexte, que le cloud ou un coffre échange contre un identifiant à courte durée. Les **secrets dynamiques** font générer à la demande un compte temporaire, par exemple un rôle SQL avec expiration, révoqué automatiquement à la fin du bail. Le coffre reste utile pour les données qu'aucune plateforme ne sait produire, mais il doit devenir l'exception et non la règle.

| Notion | Question à poser | Bonne pratique |
|---|---|---|
| Identité | Qui agit ? | Une identité distincte par humain, service et environnement, avec propriétaire |
| Secret | Quelle preuve d'identité circule ? | Durée courte, stockage centralisé, rotation et révocation testées |
| Autorisation | Sur quoi et jusqu'où ? | Moindre privilège, conditions, séparation des rôles |

Le raisonnement en chaîne de confiance évite les angles morts. Un dépôt autorise un workflow ; ce workflow obtient un jeton OIDC ; ce jeton assume un rôle cloud ; ce rôle lit un registre ou modifie une ressource. Si une dépendance compromise s'exécute dans le job, l'attaquant hérite de toute la chaîne, y compris des identifiants créés à la volée. Ce phénomène de **confused deputy** (un service de confiance exécute une action pour un client détourné) explique pourquoi la question pertinente n'est pas seulement « qui peut appeler cette API ? », mais « que peut faire celui qui contrôle le code exécuté dans ce job ? ».

### OIDC et identités éphémères : le badge temporaire

**OIDC** (*OpenID Connect*) est une couche d'identité bâtie sur OAuth 2.0 : un fournisseur émet des jetons signés qui décrivent une identité et un contexte. Le jeton utilisé par un workflow est un **JWT** (*JSON Web Token*) structuré en trois parties séparées par des points : un en-tête qui indique l'algorithme et la clé de signature, une charge utile de *claims* en JSON, et une signature produite par l'émetteur. Rien n'est chiffré : un JWT se lit avec un simple décodage base64, donc il ne faut ni le journaliser, ni l'afficher dans un `set -x`, ni le transmettre à un outil tiers.

Les claims portent le contrôle de sécurité : `iss` désigne l'émetteur, `aud` le destinataire, `sub` le sujet, `exp` et `nbf` bornent la validité. GitHub Actions ajoute le dépôt, l'identifiant numérique du dépôt, la référence Git, l'environnement et le workflow. Depuis mi-2026, les nouveaux dépôts reçoivent un `sub` immuable incluant les identifiants numériques du propriétaire et du dépôt, ce qui empêche de réutiliser une politique de confiance après un renommage ou un transfert. Pour les dépôts plus anciens, vérifiez le format accepté et privilégiez des conditions sur ces identifiants ou sur le workflow central.

Le déroulé d'une fédération vers un cloud tient en quatre étapes. Le job de déploiement, et lui seul, déclare `permissions: id-token: write` ; le runner demande un jeton signé à la plateforme. Le job appelle ensuite le service d'identité du cloud, qui vérifie la signature, l'audience et les conditions de la politique de confiance avant de délivrer des identifiants temporaires. Ces identifiants servent à l'action prévue (pousser une image, déployer une pile) puis expirent au bout de quelques dizaines de minutes. Aucune clé n'était stockée dans le dépôt ou dans les variables de la CI.

La politique de confiance est le vrai rempart. Autoriser `repo:acme/*` ou une branche `*` revient à remettre le rôle à toute l'organisation, y compris à une branche de travail ou à une fourche. Écrivez toujours la condition la plus étroite : dépôt exact, environnement protégé, audience précise, et si possible le workflow central via `job_workflow_ref`. Côté vérification, contrôlez d'abord la signature avec les clés publiques de l'émetteur, puis l'émetteur, l'audience, l'expiration et les claims métier ; un jeton valide pour un autre cloud ne doit jamais être acceptable. En cas d'échec `InvalidIdentityToken`, décodez le jeton sans le logger et comparez `iss`, `aud` et `sub` à la politique avant de modifier quoi que ce soit.

Un jeton reste **porteur** : pendant sa courte fenêtre de validité, quiconque le lit peut l'échanger, même depuis une autre machine. La limitation repose donc sur la durée, l'audience et la politique, pas sur une preuve de possession. C'est aussi pourquoi un jeton OIDC lu dans la mémoire d'un runner compromis reste dangereux pendant quelques minutes : la rotation rapide ne suffit pas si le workflow qui exécute le code hostile détient lui-même le droit de demander ce jeton.

### Humains et identités non humaines : gouverner tout le cycle de vie

Côté humain, le minimum vital en 2026 tient en quelques règles. Les administrateurs, mainteneurs de dépôts critiques et accès aux secrets de production utilisent des **passkeys**, des clés FIDO2 ou des clés matérielles : la clé privée reste dans l'authentificateur et la signature est liée au domaine, ce qui rend le phishing classique inopérant. La MFA par SMS ou notification reste un plancher, pas une cible. Ajoutez une résistance au vol de session : sessions courtes, ré-authentification pour les actions sensibles, révocation possible : et centralisez les comptes avec SSO et **SCIM**, afin qu'un départ révoque les accès partout. Aucun compte partagé pour les actions humaines ; les accès d'urgence passent par un compte *break-glass* surveillé et un mécanisme d'accès juste-à-temps avec justification et durée.

Les portes dérobées sont souvent des identifiants techniques oubliés : jetons personnels à portée illimitée, clés SSH et *deploy keys* d'écriture, applications OAuth installées sur toute l'organisation, webhooks mal signés. Préférez les **GitHub Apps** aux PAT, des jetons fins et expirants, et inventez ces accès au moins deux fois par an. Inversement, activer la MFA sur les humains sans inventaire des identités non humaines laisse la porte grande ouverte.

Les **NHI** (*Non-Human Identities*) (comptes de service, rôles cloud, ServiceAccounts, jetons de publication, clés d'API) méritent le même sérieux que les comptes humains. La taxonomie OWASP NHI 2025 en liste dix risques : départ mal géré, fuite de secret, tiers vulnérable, authentification faible, privilèges excessifs, configuration cloud dangereuse, secrets de longue durée, absence d'isolation par environnement, réutilisation d'une clé entre plusieurs services, et usage humain d'un compte de service. Chacun se corrige par la conception : propriétaire nommé, durée déterminée, moindre privilège, identité distincte par environnement, interdiction d'usage interactif.

Une NHI se gère comme un actif sur tout son cycle : demande documentée avec propriétaire, inventaire avec dernier usage et expiration, droits minimaux, rotation et révocation automatisées, puis décommissionnement complet. Le registre ne vaut que s'il est confronté régulièrement à la réalité technique : rôles IAM, clés d'accès, ServiceAccounts, applications installées côté SCM, rôles Vault. Trois catégories d'écarts deviennent des tickets : identité présente dans le système mais absente du registre, entrée du registre disparue sans clôture, et identité dont le propriétaire ne confirme plus l'utilité. Un taux d'orphelins élevé est un indicateur de maturité plus parlant que le nombre de politiques rédigées.

### Coffres et secrets dynamiques : stocker le moins possible

Quand un secret doit exister, plusieurs solutions coexistent, avec des compromis différents. Un **coffre central** comme Vault ou OpenBao apporte des moteurs de secrets, des baux, la révocation et un journal d'audit ; il devient un composant critique dont il faut gérer le scellement, la sauvegarde et la restauration. Les **gestionnaires cloud** (AWS Secrets Manager, GCP Secret Manager, Azure Key Vault) s'intègrent naturellement à IAM et à la rotation managée, au prix d'une dispersion éventuelle sur plusieurs clouds. **SOPS** avec age ou KMS chiffre des fichiers versionnés dans Git, pratique pour GitOps mais sans rotation dynamique. **Sealed Secrets** lie le chiffrement à un contrôleur de cluster, tandis qu'**External Secrets Operator** synchronise un coffre vers des objets Kubernetes. Enfin, les secrets de la plateforme CI restent simples mais peu auditables et sans rotation : réservez-les aux cas qu'aucune fédération ne couvre.

Vault montre l'intérêt du modèle dynamique. L'application s'authentifie par une méthode adaptée à son identité (JWT pour la CI, Kubernetes pour un Pod, AppRole pour une machine) puis lit un chemin autorisé et obtient un compte de base de données à durée limitée, par exemple une heure. Ce compte est lié à un bail : à l'expiration, le plugin retire le rôle SQL ; une révocation explicite le supprime immédiatement. La politique HCL doit rester minuscule : lecture seule sur le préfixe de l'application, droit de demander un rôle donné, rien d'autre. Trois pièges reviennent : les pools de connexions gardent des sessions déjà authentifiées, les applications qui mettent les identifiants en cache au-delà du bail perdent le bénéfice de la rotation, et le compte d'administration utilisé par le plugin doit être protégé et segmenté.

> **Piège : le Secret Kubernetes n'est pas un coffre**
> Un `Secret` Kubernetes est du base64 stocké dans etcd, pas un chiffrement. Activez le chiffrement au repos avec une clé KMS, restreignez fortement les droits `get`, `list` et `watch` sur les secrets, préférez un montage de fichier à une variable d'environnement et évitez d'afficher ces valeurs dans les logs. Les jetons projetés à durée et audience courtes, ainsi que les pilotes CSI de coffres, réduisent la persistance.

Une bonne architecture de secrets ressemble à une pyramide inversée : beaucoup de secrets éphémères générés à la demande, quelques secrets stockés dans un coffre pour les intégrations qui n'offrent pas d'OIDC, et un seul secret d'amorçage (le descellement du coffre) protégé par KMS ou par un quorum de parts. Testez la restauration du coffre, pas seulement sa sauvegarde, et documentez qui peut le desceller et dans quelles conditions.

### Fuite de secret : révoquer d'abord, nettoyer ensuite

La prévention combine réduction et barrières. Aucun secret dans le code, les fichiers `.env` versionnés, les images Docker ou les URL. Un hook `pre-commit` avec **gitleaks** arrête les fuites les plus évidentes sur le poste, mais il se contourne avec `--no-verify` : la protection push de la plateforme et un scan en CI restent nécessaires. Gitleaks combine motifs connus et entropie ; TruffleHog peut vérifier si un secret trouvé est encore vivant, ce qui aide au tri mais ne remplace pas une barrière. Écrivez aussi des règles pour vos formats internes et scannez l'historique Git, les images, les artefacts de build et les sorties de pipeline, car dupliquer une clé dans une couche d'image ou un cache la rend toujours exploitable.

Quand un secret a fuité, l'ordre des actions détermine l'impact. **Révoquez et faites tourner immédiatement** : désactivez la clé d'accès, supprimez la clé de service, révoquez les baux Vault ou le jeton de publication. Ensuite seulement, évaluez ce qui a été fait pendant la fenêtre d'exposition : journaux d'audit, appels API, création de nouvelles clés, modifications de dépôt, publications. Cherchez la propagation, car un jeton cloud peut créer un accès persistant et un jeton de registre peut publier une version malveillante. Le nettoyage de l'historique Git (`git filter-repo` ou `bfg`) n'arrive qu'après la révocation : il casse les clones et les références, et ne supprime ni les fourches, ni les caches, ni les clones déjà téléchargés. Terminez par une détection pour ce type de secret, une analyse de cause racine et une mise à jour du playbook.

Un playbook express des quinze premières minutes évite la panique : confirmer le secret et identifier le système concerné, révoquer ou faire tourner, ouvrir l'incident en référençant le secret sans jamais en recopier la valeur, puis lancer la recherche d'usage et décider de l'escalade. Considérez qu'un secret exposé est compromis même si le commit a été supprimé. La rotation reste la seule mesure qui referme réellement la porte.

## 5. L'application

**Objectifs du chapitre**

- Différencier identité humaine, identité de charge de travail et secret, et appliquer la bonne solution à chaque cas.
- Expliquer le fonctionnement d'OIDC, savoir écrire une politique de confiance sûre et connaître les pièges 2026 (claims immuables, `pull_request`, `sub` trop large).
- Remplacer les clés cloud statiques par de la fédération OIDC ou des identités de charge de travail.
- Concevoir une gestion de secrets qui ne stocke presque rien : Vault, secrets dynamiques, SOPS, External Secrets.
- Détecter et traiter une fuite de secret dans Git, y compris dans l'historique, en suivant un ordre d'actions correct.
- Durcir les accès au fournisseur SCM et les workflows au regard des risques 2026 (jetons OIDC, actions tierces, cache CI).

**Mise en pratique guidée**

- **2.7 TP 2 : De la clé statique à l'identité éphémère** — transformer un workflow « classique » en workflow sans secret cloud, mettre en place la détection de secrets et manipuler des secrets dynamiques. Ce TP peut être fait intégralement en local avec Vault et PostgreSQL ; les parties AWS/GCP sont optionnelles si vous avez un compte sandbox.
  - Étapes : Partie A : Détecter et bloquer un secret (30 min) · Partie B : OIDC minimal avec Vault local (45 min) · Partie C : Protéger le dépôt et le workflow (15 min) · Partie D : Playbook de fuite (15 min)

## 6. La vérification

1. Que contient un JWT OIDC et pourquoi ne faut-il jamais le journaliser ?
2. Pourquoi `StringLike` avec `repo:acme/*` est-il dangereux dans une trust policy ?
3. Expliquez le rôle des claims immuables `sub` et le risque d'une migration non coordonnée.
4. Pourquoi OIDC ne protège-t-il pas contre un paquet npm malveillant exécuté dans le job de déploiement ?
5. Qu'est-ce que le *least agency* appliqué aux identités non humaines ?
6. Quelle différence entre un `Secret` Kubernetes, un secret Vault et un secret dynamique de base de données ?
7. Un développeur a poussé une clé AWS sur une branche. Listez les cinq premières actions dans l'ordre.
8. Pourquoi une revocation de bail Vault est-elle plus rapide qu'une rotation de mot de passe dans une base de données ?

<details>
<summary>Réponses</summary>

1. Un en-tête (algorithme, clé), une charge utile de *claims* (émetteur, audience, sujet, contexte, expiration) et une signature.
    - Le contenu est lisible par quiconque détient le jeton
    - Le journaliser ou l'exposer équivaut à le donner à l'attaquant.

2. Parce que le joker autorise n'importe quel dépôt de l'organisation (y compris un dépôt de test ou recréé) à assumer le rôle.
    - Le sujet doit être limité au dépôt exact, à l'environnement protégé, et l'audience doit être exacte.

3. Le claim immuable inclut les identifiants numériques de l'organisation et du dépôt, ce qui empêche qu'un dépôt recréé avec le même nom hérite de la confiance.
    - Si les politiques de confiance ne sont pas migrées en même temps que les dépôts, les jobs échouent (ou pire, une politique trop permissive est laissée en place).

4. Parce que le code malveillant s'exécute dans le job et peut lire le jeton OIDC et les variables d'environnement, puis les exfiltrer avant l'expiration.
    - La défense est de ne pas exécuter de code non fiable dans un job qui a des privilèges, d'isoler le build, de vérifier les dépendances et de surveiller les sorties réseau.

5. Donner à chaque identité le minimum de droits, pour la durée minimale, sur les seules ressources nécessaires, avec un propriétaire et une preuve d'utilité
    - Ne jamais donner un rôle « administrateur de service » par confort.

6. Un `Secret` Kubernetes est stocké (base64) dans etcd et projeté dans le cluster :
    - Un secret Vault `kv` est stocké dans le coffre et lu via une authentification et une politique
    - Un secret dynamique est **généré à la demande** pour une durée limitée et révoqué à l'expiration du bail, il n'existe donc pas de mot de passe permanent à voler.

7. Révoquer/désactiver la clé (rotation) :
    - Ouvrir l'incident et consigner la référence
    - Examiner les journaux d'audit cloud pour détecter un usage depuis la création
    - Chercher la propagation (nouvelles clés, rôles, ressources, données)
    - Nettoyer l'historique et ajouter une détection en dernier.

8. Parce que le secret dynamique est géré par Vault : il suffit de révoquer le bail pour supprimer le rôle PostgreSQL côté base, sans coordination avec une application qui connaîtrait un mot de passe permanent ni recherche dans toutes les copies.


> **À retenir**
> - **SSO, MFA résistante au phishing, moindre privilège, JIT, revue d'accès** pour les humains ; **identités éphémères, OIDC, secrets dynamiques, inventaire** pour les machines.
> - Le principal risque résiduel est le **poste développeur** et le **runner CI** : n'y laissez jamais traîner de jeton à portée large.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Différencier identité humaine, identité de charge de travail et secret, et appliquer la bonne solution à chaque cas.
> - Expliquer le fonctionnement d'OIDC, savoir écrire une politique de confiance sûre et connaître les pièges 2026 (claims immuables, `pull_request`, `sub` trop large).
> - Remplacer les clés cloud statiques par de la fédération OIDC ou des identités de charge de travail.
> - Concevoir une gestion de secrets qui ne stocke presque rien : Vault, secrets dynamiques, SOPS, External Secrets.
> - Détecter et traiter une fuite de secret dans Git, y compris dans l'historique, en suivant un ordre d'actions correct.
> - Durcir les accès au fournisseur SCM et les workflows au regard des risques 2026 (jetons OIDC, actions tierces, cache CI).

**Durée** : 3 h 30 · **Prérequis** : Module 1 · **TP associé** : TP 2.

## 2.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> **Ce qu'il faut déjà maîtriser** : module 1, notions de chiffrement asymétrique et de signature, HTTP et TLS, OAuth/OIDC de base, Git et CI. Savoir lire un JWT décodé (`header.payload.signature`) sans le considérer comme chiffré.
>
> | Terme | Définition précise | Piège / confusion fréquente |
> |---|---|---|
> | **Identité** | Entité authentifiable : humain, job CI, Pod, agent, service | Une identité partagée rend l'audit et la révocation impossibles |
> | **Authentification / autorisation** | Prouver qui parle / décider ce qu'il peut faire | Un token valide n'implique pas tous les droits ; l'Autorisation doit être explicite |
> | **Secret** | Donnée qui prouve une identité ou donne accès : mot de passe, clé, token, certificat | Un secret statique a une longue durée de vie et fuit souvent dans les logs |
> | **Secret zéro / bootstrap** | Premier secret permettant d'en obtenir d'autres (ou de s'authentifier au coffre) | C'est le point unique de confiance : réduisez-le, protégez-le, rotationnez-le |
> | **OIDC** | Couche d'identité sur OAuth 2.0 ; le fournisseur émet des jetons signés | OIDC authentifie ; il ne donne pas à lui seul l'autorisation finale |
> | **JWT** | Jeton signé (pas chiffré) composé d'un en-tête, de claims et d'une signature | Quiconque lit un JWT porteur peut l'utiliser jusqu'à expiration |
> | **Claims (`iss`, `aud`, `sub`, `exp`, `nbf`)** | Émetteur, audience, sujet, expiration, début de validité | Un `sub` trop large ou une `aud` non vérifiée ouvre l'identité à d'autres |
> | **Jeton porteur** | Jeton utilisable par son seul détenteur, sans preuve de possession | Fuite dans logs, cache, URL, artefact ou historique Git = compromission immédiate |
> | **Fédération d'identité / OIDC CI** | Le fournisseur cloud fait confiance à un émetteur CI pour émettre des identifiants temporaires | La politique de confiance doit restreindre dépôt, branche, environnement et audience |
> | **Workload identity** | Identité cloud/Kubernetes liée à une charge (Pod, SA, service) sans clé statique | Le mapping de claims et le moindre privilège restent à votre charge |
> | **Coffre / secrets manager** | Stockage centralisé, contrôlé et journalisé des secrets (Vault, KMS, GCP/Azure/AWS) | Un coffre mal autorisé centralise le risque au lieu de le réduire |
> | **Secret dynamique** | Identifiant éphémère émis à la demande (base, cloud, certificat) | Le consommateur doit gérer renouvellement et retrait ; sinon les secrets restent vivants |
> | **Rotation / révocation** | Remplacer périodiquement / invalider immédiatement un secret compromis | Changer la valeur sans invalider l'ancienne ne révoque pas une fuite |
> | **SPIFFE / SVID** | Identité de charge standardisée et certificat/jeton associé | Un SVID prouve l'identité, pas l'autorisation ; le trust domain doit être vérifié |
> | **SCM durci** | Dépôt et fournisseur protégés : 2FA, jetons fins, actions épinglées, environnements protégés, cache maîtrisé | Un jeton de maintaineur ou une action tierce compromise contourne tout le pipeline |
>
> **Analogie de départ** : l'identité est le badge, le secret est la clé (ou le code temporaire), l'autorisation est la porte que ce badge ouvre. Le JWT est un ticket nominatif mais lisible : ne le laissez pas traîner. Le coffre est le vestiaire central ; les identités de charge sont des clés temporaires que l'on rend après usage.
>
> **Ordre de réponse à une fuite** : 1) révoquer le secret et l'accès ; 2) évaluer ce qui a été fait avec (logs d'API, accès données) ; 3) remplacer par un secret à faible privilège et courte durée ; 4) nettoyer l'historique si nécessaire ; 5) ajouter une prévention (scan, hook, règle CI) et une preuve. L'ordre compte : nettoyer Git avant de révoquer laisse une fenêtre d'exploitation.

Il faut distinguer trois notions : une **identité** est une entité authentifiable (humain, job CI, Pod, agent) à qui l'on accorde des droits ; un **secret** est une donnée qui prouve cette identité ou donne accès à une ressource (mot de passe, clé, jeton, certificat) ; l'**autorisation** est ce que l'identité peut faire. La meilleure réduction du risque consiste à réduire le nombre de secrets et leur durée de vie, pas seulement à mieux les cacher. Les identités de charge de travail, la fédération **OIDC** et les secrets dynamiques remplacent les clés statiques par des identifiants éphémères et limités.

Un jeton **OIDC** est un **JWT** signé qui décrit un contexte (émetteur, audience, dépôt, branche, environnement, workflow). Le consommateur vérifie la signature, l'audience, l'émetteur et les claims métier avant d'émettre des identifiants temporaires. Un jeton est **porteur** : quiconque le lit dans sa fenêtre de validité peut l'utiliser, donc il ne faut jamais le journaliser et il faut réduire sa portée et sa durée. La politique de confiance est le vrai contrôle : un `sub` trop large (`repo:acme/*`) ou une absence de condition d'environnement donne le rôle à trop de monde.

Enfin, une fuite de secret dans Git se traite dans un ordre précis : révoquer d'abord, puis nettoyer l'historique si nécessaire, vérifier les usages et ajouter une prévention (scan, hooks, secrets manager). Un secret poussé est compromis même si le commit est supprimé : la rotation est la priorité. Le module relie identité, fédération, coffre, rotation et durcissement du fournisseur SCM.

## 2.1 Pourquoi les identités sont le vrai périmètre

Ouvrez n'importe quel rapport d'incident de supply chain 2025-2026 : LiteLLM (octobre 2026), TanStack (mai 2026), tj-actions (mars 2025), Codecov (2021). Le point commun n'est presque jamais une faille cryptographique sophistiquée. C'est **un identifiant qui a servi au bon endroit à un moment où son propriétaire ne le voulait pas** : un jeton de mainteneur, un jeton de publication, un jeton OIDC lu dans la mémoire d'un runner, un PAT oublié dans un script.

Un identifiant volé permet à l'attaquant de se comporter comme un acteur légitime : signer un commit, publier une version, modifier un workflow, créer une clé. Les scanners ne voient rien, car aucune vulnérabilité n'est exploitée. D'où la règle de conception : **le facteur limitant d'un incident doit être la portée et la durée de vie de l'identité, pas la rapidité de votre équipe à réagir un dimanche soir.**

### Trois notions à ne pas confondre

| Notion | Définition | Exemple | Bonne réponse de conception |
|---|---|---|---|
| **Identité** | Une entité authentifiable à qui on peut accorder des droits | Un développeur, un job de CI, un Pod, un agent | Identité distincte, nommée, avec propriétaire et durée de vie maîtrisée |
| **Secret** | Une donnée qui prouve l'identité ou donne accès à une ressource | Mot de passe, clé API, jeton, certificat, clé SSH | Réduire le nombre de secrets, les faire tourner, les stocker dans un coffre |
| **Autorisation (privilège)** | Ce que l'identité peut faire | `s3:PutObject` sur un préfixe, merge sur `main` | Moindre privilège, conditions, séparation par environnement |

La meilleure façon de réduire le risque de fuite de secret est de **réduire le nombre de secrets** et leur **durée de vie**. Trois mécanismes le permettent :

1. **Identité de charge de travail** : la plateforme d'exécution (cloud, Kubernetes, CI) attribue au workload une identité cryptographique vérifiable (rôle IAM, service account, SVID SPIFFE) et lui délivre des identifiants éphémères.
2. **Fédération OIDC** : le système tiers (GitHub Actions, GitLab CI, Argo CD, Kubernetes) émet un jeton signé décrivant le contexte, et le cloud ou Vault l'échange contre un identifiant à courte durée de vie, **sans secret stocké**.
3. **Secrets dynamiques** : une base de données ou un service d'accès génère un compte à durée limitée à la demande, avec révocation automatique en fin de bail.

La gestion de secrets (Vault, SOPS, cloud secret manager) reste nécessaire pour les données que la plateforme ne sait pas générer : clés d'API tierces sans OIDC, certificats internes, clés de signature, mots de passe d'amorçage. Mais elle doit être **l'exception, pas la règle**.

Le modèle de menace sous-jacent est celui d'un attaquant qui ne cherche pas à casser un algorithme mais à **emprunter une identité légitime** : il n'a alors plus besoin d'exploit, seulement d'un droit déjà accordé. Raisonnez en chaîne de confiance plutôt qu'en liste de contrôles. Un dépôt autorise un workflow, le workflow obtient un jeton OIDC, ce jeton assume un rôle cloud, ce rôle lit un secret ou modifie un registre. Chaque maillon est un point d'amplification : si le workflow exécute une dépendance compromise, l'attaquant hérite de toute la chaîne, y compris des identités créées à la volée. C'est le principe du *confused deputy* : le service de confiance (GitHub, STS, Vault) exécute l'action demandée par un client qu'il croit autorisé, alors que le client a été détourné. La question à poser pour chaque automatisation n'est donc pas « qui peut appeler cette API ? » mais « qu'obtient celui qui contrôle le code exécuté dans ce job, à ce moment précis ? ».

Trois leviers réduisent le rayon d'impact : **la portée** (cette identité ne peut agir que sur ce dépôt, ce préfixe, cette action), **la durée** (le droit existe le temps d'une tâche, pas d'un trimestre) et **la séparation** (les identités des jobs de test, de build et de déploiement sont distinctes et ne partagent ni jeton ni rôle). Un exemple concret : un job de publication qui cumule `contents: write`, `packages: write` et un rôle cloud de déploiement transforme une simple injection dans un script de build en publication d'un paquet malveillant et accès à la production. Découper ce job en deux workflows, l'un qui construit sans privilège, l'autre qui promeut un artefact déjà vérifié par digest, ne change pas la fonctionnalité mais supprime le chemin direct entre une dépendance compromise et la production.

> **À retenir**
> Objectif mesurable : d'ici 12 à 18 mois, **zéro clé cloud statique** dans les dépôts, les variables CI et les images ; les seules clés de longue durée restantes sont dans un HSM/KMS ou un coffre, documentées, avec un propriétaire et une procédure de rotation. Chaque identité non humaine doit pouvoir répondre à quatre questions : *qui est propriétaire ? quels droits ? combien de temps ? comment prouve-t-on qu'elle est encore utile ?*

## 2.2 Comment fonctionne OIDC : le mécanisme expliqué

### Un JWT, trois parties, une signature

Un jeton OIDC est un **JWT** (*JSON Web Token*) : `en-tête.payload.signature`. L'en-tête indique l'algorithme et l'identifiant de clé ; la charge utile est un ensemble de *claims* (revendications) en JSON ; la signature est produite par la plateforme émettrice (GitHub, GitLab, Google, Azure) avec sa clé privée. Le consommateur (AWS, GCP, Azure, Vault) télécharge les clés publiques de l'émetteur (JWKS), vérifie la signature, puis examine les claims. Rien n'est chiffré : le jeton est lisible par quiconque le possède, **ne le loguez pas, ne le passez pas à un modèle, ne le stockez pas**.

Exemple de charge utile GitHub Actions (valeurs simplifiées) :

```json
{
  "iss": "https://token.actions.githubusercontent.com",
  "aud": "sts.amazonaws.com",
  "sub": "repo:acme/app:environment:production",
  "repository": "acme/app",
  "repository_id": "1234567",
  "repository_owner": "acme",
  "ref": "refs/tags/v2.4.0",
  "sha": "9f1c...",
  "workflow_ref": "acme/app/.github/workflows/deploy.yml@refs/tags/v2.4.0",
  "environment": "production",
  "event_name": "push",
  "actor": "octocat",
  "exp": 1799999999
}
```

La vérification côté consommateur suit toujours le même ordre, et cet ordre compte. Le service récupère l'en-tête pour identifier l'algorithme et le `kid` (identifiant de clé), télécharge ou met en cache le jeu de clés publiques de l'émetteur (`jwks_uri` de son document de découverte), vérifie la signature, puis seulement contrôle `iss`, `aud`, `exp`, `nbf` et les claims métier. Un jeton signé par le bon émetteur mais destiné à une autre audience doit être refusé, même si sa signature est valide : sinon un jeton émis pour un autre cloud ou pour Vault pourrait être rejoué sur AWS. Les bibliothèques sérieuses vérifient aussi l'algorithme attendu (jamais `none`, jamais une clé HMAC fournie par l'appelant), la tolérance d'horloge et la révocation éventuelle des clés. En pratique, `aws sts assume-role-with-web-identity` effectue ces étapes pour vous, mais lorsque vous validez un JWT dans votre propre service, ne recopiez pas ce contrôle à la main : utilisez une bibliothèque maintenue et testez les cas négatifs (mauvais `aud`, mauvais `sub`, jeton expiré, signature altérée, algorithme changé).

Deux conséquences opérationnelles en découlent. D'abord, un jeton OIDC est **porteur** : quiconque le lit dans les quelques minutes de sa validité peut l'échanger, même depuis une autre machine, car aucune preuve de possession de clé privée n'est exigée de l'appelant. Le TTL court, l'audience précise et la restriction de la politique de confiance sont donc les seules barrières ; un jeton logué en `debug` ou affiché par un `set -x` dans un job compromis est un identifiant utilisable. Ensuite, un échec d'authentification ne dit pas « GitHub est cassé » : il faut lire le message exact. `InvalidIdentityToken` ou `Not authorized to perform sts:AssumeRoleWithWebIdentity` cachent souvent un `sub` différent de celui attendu, un environnement absent, ou un fournisseur OIDC créé avec une URL ou un thumbprint obsolète. Décodez le jeton (sans le journaliser) avec `jq -R 'split(".") | .[1] | @base64d | fromjson'` pour comparer `iss`, `aud`, `sub`, `repository` et `ref` à votre politique avant de modifier quoi que ce soit.

### Le déroulement d'une fédération vers AWS

1. Le workflow déclare `permissions: id-token: write` **pour le job de déploiement uniquement**. Le runner obtient de GitHub un jeton d'identité signé, valable quelques minutes.
2. Le job appelle `sts:AssumeRoleWithWebIdentity` sur un rôle IAM (via `configure-aws-credentials` ou directement). AWS vérifie la signature contre l'émetteur OIDC configuré dans le compte, l'audience et les conditions de la *trust policy*.
3. Si tout correspond, AWS retourne des identifiants temporaires (`AccessKeyId`, `SecretAccessKey`, `SessionToken`) valides pour la durée choisie (souvent 15 à 60 minutes, maximum configurable sur le rôle).
4. L'appelant utilise ces identifiants pour l'action nécessaire (pousser une image ECR, déployer une stack), puis ils expirent. Il n'y a **aucun secret stocké** dans le dépôt ni dans les secrets GitHub.

Le service d'identité n'émet pas un jeton pour « GitHub » en général : il émet un jeton **pour ce dépôt, cette branche, cet environnement, ce workflow, cet événement**. La politique de confiance est donc l'endroit exact où se joue la sécurité. Une politique qui autorise `repo:acme/*` ou `StringLike` sur `sub` revient à donner les clés à toute l'organisation ; une politique qui autorise `repo:acme/app:*` sans condition de branche ou d'environnement permet à une PR de demander le rôle.

### Politique de confiance AWS : exemple et contre-exemple

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Federated": "arn:aws:iam::123456789012:oidc-provider/token.actions.githubusercontent.com"
      },
      "Action": "sts:AssumeRoleWithWebIdentity",
      "Condition": {
        "StringEquals": {
          "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
          "token.actions.githubusercontent.com:sub": "repo:acme/app:environment:production"
        }
      }
    }
  ]
}
```

Ce qu'il faut regarder :

- **`aud`** : l'audience doit être exactement celle du service (`sts.amazonaws.com` pour AWS), pas une valeur générique.
- **`sub`** : utiliser `StringEquals`. `StringLike` avec des jokers (`repo:acme/*`, `*:pull_request`) est presque toujours une erreur. Pour les tags, préférez une condition sur l'environnement protégé (plus robuste qu'un motif sur `ref`).
- **`environment`** : le claim n'existe que si le job référence un environnement (`environment: production`). Sans environnement, le claim est absent et la condition ne peut pas être respectée : c'est une bonne façon de forcer l'approbation d'un relecteur et la restriction de branche/tag sur l'environnement.
- **Claims immuables (événement 2026)** : depuis le 15 juillet 2026, les dépôts GitHub créés utilisent par défaut un claim `sub` immuable incluant les identifiants d'organisation et de dépôt, par exemple `repo:acme@123456/app@456789:environment:production`. Les dépôts plus anciens peuvent activer ce format. Si vous migrez les dépôts ou les politiques, faites-le **de façon coordonnée** : une politique qui attend l'ancien format ne reconnaît plus le nouveau, et inversement. Un `sub` immuable protège contre la réutilisation du nom d'un dépôt supprimé puis recréé par un autre acteur.
- **Alignement** : le nom du rôle, l'environnement, le workflow et la branche doivent être cohérents. Un rôle `gha-app-production` assumable par un workflow de branche `main` d'un dépôt de test est un incident en attente.

Le déroulé complet mérite d'être suivi mentalement, car chaque étape laisse une trace exploitable en audit. Le job obtient d'abord sa permission `id-token: write` du workflow appelant ; GitHub génère alors un JWT signé dont le `sub` reflète l'environnement et la référence, et dont l'expiration est de quelques minutes. Le runner appelle STS en présentant ce JWT ; STS vérifie la signature auprès du fournisseur OIDC enregistré dans le compte, puis évalue la *trust policy* du rôle. Si la condition correspond, STS émet un triplet d'identifiants temporaires et journalise l'événement `AssumeRoleWithWebIdentity` dans CloudTrail avec l'identité du rôle et l'identifiant de session. La session porte le nom fourni (`gha-${{ github.run_id }}`), ce qui permet de corréler un appel cloud à un run précis, puis de retrouver les actions de ce run. Si la condition ne correspond pas, aucune session n'est créée et le message d'erreur reste volontairement vague pour ne pas révéler la politique ; c'est à vous de décoder le jeton et de comparer.

L'environnement protégé joue un rôle à part : sa protection (relecteurs requis, branches autorisées, délai d'attente éventuel) est appliquée par GitHub **avant** de fournir le jeton, ce qui empêche un workflow de branche non approuvée d'obtenir le claim `environment: production` et donc d'assumer le rôle. Attention toutefois : l'approbation d'un relecteur humain n'est pas transportée dans le jeton. Le rôle ne voit qu'un `sub` et un contexte ; il ne sait pas qui a cliqué sur « approuver ». Si vous devez tracer la responsabilité humaine, conservez les journaux d'audit GitHub (qui contiennent l'approbation, le run et le SHA) et corrélez-les avec CloudTrail par `github.run_id`. Autre conséquence : un relecteur qui approuve un workflow modifié par un attaquant autorise son exécution avec les droits du rôle. La revue humaine ne remplace donc pas la revue des changements de workflow (CODEOWNERS, règles de branche) ni l'épinglage des actions.

> **Piège : le jeton OIDC n'est pas magique**
> Un travailleur malveillant qui exécute du code dans le runner (dépendance compromise, action détournée) peut lire le jeton OIDC dans les variables d'environnement ou la mémoire du processus, comme l'a montré Mini Shai-Hulud en mai 2026 via `/proc/<pid>/mem`. OIDC supprime le secret stocké, **pas le vol de jeton à chaud**. Limitez la durée de session, l'audience, les permissions du rôle, isolez les jobs qui exécutent du code tiers et ne donnez jamais `id-token: write` à un job qui exécute du code de PR.

### Mise en place complète côté AWS

Les commandes ci-dessous supposent une CLI AWS authentifiée sur un compte sandbox et le provider OIDC déjà créé (ou à créer). Notez les valeurs retournées.

```bash
# 1. Créer le fournisseur OIDC (une seule fois par compte)
aws iam create-open-id-connect-provider \
  --url https://token.actions.githubusercontent.com \
  --client-id-list sts.amazonaws.com

# 2. Écrire la trust policy (fichier trust.json ci-dessus) puis créer le rôle
aws iam create-role \
  --role-name gha-app-production \
  --assume-role-policy-document file://trust.json \
  --max-session-duration 3600

# 3. Rattacher une politique minimale (exemple : pousser une image dans un dépôt ECR)
aws iam put-role-policy \
  --role-name gha-app-production \
  --policy-name push-app-image \
  --policy-document file://ecr-push.json

# 4. Vérifier
aws iam get-role --role-name gha-app-production --query 'Role.AssumeRolePolicyDocument'
```

Workflow correspondant :

```yaml
name: deploy
on:
  push:
    tags: ["v*"]

permissions: {}            # rien par défaut sur le workflow

jobs:
  test:
    runs-on: ubuntu-24.04
    permissions:
      contents: read       # pas de id-token : ce job ne peut pas obtenir de jeton
    steps:
      - uses: actions/checkout@<sha-epingle>
        with:
          persist-credentials: false
      - run: ./scripts/test.sh

  deploy:
    needs: test
    runs-on: ubuntu-24.04
    environment: production   # relecteur requis, tags/branches restreints dans l'environnement
    permissions:
      contents: read
      id-token: write        # uniquement ce job peut demander un JWT
    steps:
      - uses: actions/checkout@<sha-epingle>
        with:
          persist-credentials: false
      - uses: aws-actions/configure-aws-credentials@<sha-epingle>
        with:
          role-to-assume: arn:aws:iam::123456789012:role/gha-app-production
          aws-region: eu-west-1
          role-session-name: gha-${{ github.run_id }}
      - run: aws sts get-caller-identity
      - run: ./scripts/deploy.sh
```

Sortie attendue de `aws sts get-caller-identity` :

```json
{
  "UserId": "AROAXXXXXXXXXXXX:gha-1234567890",
  "Account": "123456789012",
  "Arn": "arn:aws:sts::123456789012:assumed-role/gha-app-production/gha-1234567890"
}
```

Si vous voyez `Not authorized to perform sts:AssumeRoleWithWebIdentity`, vérifiez dans l'ordre : `id-token: write` présent sur le job, `environment` déclaré quand la condition l'exige, format du `sub` (ancien ou immuable), audience, et que le fournisseur OIDC du compte correspond bien à `token.actions.githubusercontent.com`.

### Les autres plateformes en un coup d'œil

- **GCP** : Workload Identity Federation ; conditions sur `assertion.repository`, `assertion.ref`, `assertion.environment` ; pas de clé de compte de service.
- **Azure** : identité fédérée (*federated identity credential*) avec sujet `repo:acme/app:environment:production` (ou format immuable) ; pas de secret client.
- **GitLab CI** : jetons d'identité OIDC (`id_tokens:` dans le job), variables protégées/masquées, `CI_JOB_TOKEN` restreint par liste d'autorisation, environnements protégés. Exemple minimal :

```yaml
deploy:
  stage: deploy
  environment: production
  id_tokens:
    VAULT_ID_TOKEN:
      aud: vault
  script:
    - vault write auth/jwt/login role=gha-deploy jwt="$VAULT_ID_TOKEN"
```

- **Vault** : méthode d'authentification `jwt` avec `bound_issuer`, `bound_audiences`, `bound_claims` ; ou auth Kubernetes avec `bound_service_account_names` et `bound_service_account_namespaces`. Exemple de configuration et de rôle :

```bash
vault auth enable jwt
vault write auth/jwt/config \
  oidc_discovery_url="https://token.actions.githubusercontent.com" \
  bound_issuer="https://token.actions.githubusercontent.com"

vault policy write app-deploy - <<'EOF'
path "secret/data/app/production/*" {
  capabilities = ["read"]
}
EOF

vault write auth/jwt/role/gha-deploy \
  role_type="jwt" \
  user_claim="sub" \
  bound_audiences="vault" \
  bound_claims='{"repository":"acme/app","environment":"production"}' \
  token_policies="app-deploy" \
  token_ttl="15m" \
  token_max_ttl="30m"
```

Dans un job GitHub avec `id-token: write`, on peut alors obtenir le jeton et le présenter à Vault sans aucun secret préalable :

```bash
ID_TOKEN=$(curl -sS -H "Authorization: bearer ${ACTIONS_ID_TOKEN_REQUEST_TOKEN}" \
  "${ACTIONS_ID_TOKEN_REQUEST_URL}&audience=vault" | jq -r .value)

VAULT_TOKEN=$(vault write -field=token auth/jwt/login role=gha-deploy jwt="${ID_TOKEN}")
```

- **Kubernetes** : *projected service account tokens* (audience et expiration courtes), `automountServiceAccountToken: false` par défaut, fédération vers le cloud (IRSA sur EKS, Workload Identity sur GKE, Azure Workload Identity). **SPIFFE/SPIRE** fournit une identité de workload uniforme, multi-cloud, utilisée pour le mTLS et l'accès aux services, indépendante des identifiants cloud.

> **À retenir**
> OIDC remplace un secret longue durée par un **jeton signé à courte durée lié au contexte**. La sécurité réside dans la politique de confiance : audience exacte, sujet précis, environnement protégé, permissions minimales, et jamais de jeton pour du code non fiable.

## 2.3 Identités humaines : le minimum vital en 2026

Un attaquant qui prend le contrôle d'un compte de mainteneur contourne toute la sécurité de la CI. Les attestations d'identité et de revue ne servent à rien si le compte qui approuve est usurpé. Les contrôles suivants ne sont pas négociables pour les mainteneurs de dépôts critiques.

### Authentification résistante au phishing

- **Passkeys / FIDO2 / clés de sécurité matérielles** pour les administrateurs, les mainteneurs et l'accès aux secrets de production. Ces facteurs sont liés au domaine : un site de phishing `gihub.com` ne peut pas obtenir la signature. La MFA par SMS ou application push reste un minimum, pas une cible : elle est vulnérable au phishing en temps réel et au vol de session.
- **Résistance au vol de session** : durée de session courte pour les opérations sensibles, ré-authentification (« sudo mode »), jetons de session liés à l'appareil, révocation des sessions à la demande. Un cookie de session volé contourne la MFA si aucune protection n'existe côté plateforme.
- **Conditional access / politiques d'appareil** : exiger un poste géré et conforme pour les actions d'administration, bloquer les pays ou réseaux impossibles, alerter sur les nouveaux appareils.
- **SSO + SCIM** : cycle de vie centralisé ; le départ d'un employé révoque ses accès dans tous les outils. Auditez les jetons personnels et les clés SSH orphelines.

### Gouvernance des accès humains

- **Comptes nommés** : aucun compte partagé ni identité générique pour les actions humaines. Pour les accès d'urgence, un compte *break-glass* scellé, surveillé, avec double contrôle et bris de glace procéduré.
- **Accès juste-à-temps** : l'élévation de privilèges (production, cloud, coffre) est temporaire, demandée, approuvée et journalisée (PAM ou workflows d'accès). Liez l'approbation à une justification et à une durée.
- **Revues d'accès périodiques** : trimestrielles pour les accès critiques, avec attestation par le propriétaire de la ressource. Les revues qui consistent à cliquer « tout est bon » ne valent rien : échantillonnez et vérifiez les preuves.
- **Signaux de revue** : règles de branche/rulesets sur les branches de release, revue obligatoire par des propriétaires de code (`CODEOWNERS`), historique des approbations, alerte sur les modifications de workflows et de règles de protection. Exemple de `CODEOWNERS` :

```text
/.github/workflows/   @acme/platform @acme/security
/infra/               @acme/platform
/security/            @acme/security
```

- **Signature des commits** : utile pour l'attribution et l'intégrité (GPG, SSH, ou Sigstore `gitsign` sans gestion de clés), mais **pas un substitut** à une identité forte et à une revue obligatoire. Un commit signé par un compte compromis reste un commit hostile.

Le scénario d'attaque le plus courant n'est pas le vol de mot de passe mais le **détournement de session après authentification**. La victime saisit son mot de passe et valide une MFA push ou un code TOTP sur une page clonée ; l'attaquant relaie immédiatement la tentative vers le vrai site, obtient le cookie de session et le rejoue depuis son navigateur. La MFA a été « satisfaite », pourtant l'attaquant est dans le compte. Les passkeys/FIDO2 coupent ce scénario parce que la clé privée reste dans l'authentificateur et que la signature inclut l'origine (`https://github.com`), inaccessible depuis `https://gihub.com`. La résistance au vol de session complète ce contrôle : cookie lié à l'appareil, durée de vie courte, ré-authentification pour les actions d'administration, invalidation de toutes les sessions lors d'un changement de facteur. Côté opérationnel, traitez un compte de mainteneur comme une identité à privilèges : inventaire des sessions et des jetons personnels, alerte sur les nouvelles connexions, et procédure de révocation groupée en cas de doute. Un compte compromis peut, en quelques minutes, ajouter une clé SSH, créer un PAT, modifier un workflow ou publier une version ; la fenêtre de détection doit être plus courte que le temps nécessaire à ces actions.

### Inventaire des accès au SCM

Les portes d'entrée oubliées sont souvent plus nombreuses que les comptes :

- **PAT** (*personal access tokens*) : préférer les jetons *fine-grained* avec expiration courte, interdire les jetons classiques, inventorier et révoquer ceux qui ne servent plus.
- **Clés SSH et deploy keys** : une deploy key d'écriture sur un dépôt est un jeton de publication déguisé ; préférez les GitHub Apps avec permissions ciblées et jetons d'installation à durée courte.
- **GitHub Apps / OAuth Apps** : limiter l'installation aux dépôts nécessaires, restreindre les scopes, revoir les applications autorisées par l'organisation, auditer les applications tierces qui demandent « accès à tous les dépôts ».
- **Webhooks** : un webhook compromis peut injecter des événements ; signez et vérifiez les charges utiles, restreignez les URL sortantes.
- **Clés d'organisation et politiques** : activer les règles d'organisation (interdiction des PAT classiques, exigence de MFA, restriction des applications OAuth), la protection push des secrets et les politiques de workflow (« Require lockfile », permissions par défaut en lecture seule).

> **Piège**
> Activer la MFA sur les humains sans verrouiller les **identités non humaines** laisse la porte ouverte : un PAT à portée illimitée dans un script, une clé IAM créée pour un « test » en 2022, un jeton de publication npm orphelin. Inventoriez les PAT, clés SSH, deploy keys, GitHub Apps, OAuth Apps et comptes de service de votre organisation au moins deux fois par an.

## 2.4 Identités non humaines : la taxonomie OWASP NHI 2025

L'OWASP a publié en 2025 un Top 10 dédié aux **identités non humaines (NHI)**. Il est devenu la grille de lecture de référence pour les équipes plateforme, car il couvre tout le cycle de vie : création, utilisation, fuite, rotation, suppression.

| ID | Risque | Traduction opérationnelle | Détection / remède |
|---|---|---|---|
| NHI1 | Départ mal géré (*Improper Offboarding*) | Comptes de service et clés jamais supprimés après le départ d'un projet ou d'un fournisseur | Inventaire avec propriétaire ; revue de fin de projet ; désactivation automatique après inactivité |
| NHI2 | Fuite de secret | Clé dans Git, dans un log, dans une variable d'environnement lisible | Scan de secrets, protection push, rotation, suppression des logs sensibles |
| NHI3 | NHI tierce vulnérable | Extension IDE, SaaS ou action compromise capable de voler les jetons présents | Inventaire des tiers, isolation des exécutions, jetons courts, egress contrôlé |
| NHI4 | Authentification faible | Clés API sans expiration, mots de passe partagés, algorithmes obsolètes | OIDC/workload identity, MFA pour les admins, refus des clés longues |
| NHI5 | NHI sur-privilégiée | Rôle `AdministratorAccess` pour un job qui pousse une image | IAM minimal, conditions, revue d'accès des rôles de service |
| NHI6 | Configuration cloud/CI dangereuse | Identifiants statiques dans la CI ; conditions OIDC trop larges (`repo:*`, branche `*`) | Analyse de politiques IAM/OIDC, tests de confiance négatifs |
| NHI7 | Secrets de longue durée | Jeton valable 10 ans, clé sans rotation | Politique de rotation, TTL maximaux, alerte sur les clés anciennes |
| NHI8 | Absence d'isolation d'environnement | Même identité en dev, staging et prod | Une identité par environnement et par workload |
| NHI9 | Réutilisation | Une même clé partagée par 15 microservices | Clés par service, corrélation des journaux par identité |
| NHI10 | Usage humain d'une NHI | Un ingénieur se connecte avec le compte de service pour « débloquer » la prod | Interdiction d'usage interactif, accès humain via JIT/PAM |

### Cycle de vie d'une identité non humaine

Une NHI se gère comme un actif, pas comme une ligne de configuration :

1. **Demande et création** : propriétaire nommé, cas d'usage, environnement, durée de vie prévue, permissions demandées. Pour un agent IA, ajoutez la liste des outils accessibles (Module 9).
2. **Inventaire** : registre avec identifiant, type, propriétaire, système, dernier usage, date d'expiration, dépendances. Découvrez automatiquement : IAM Access Analyzer, journaux d'audit (SCM, cloud, Vault), comptes de service Kubernetes, registre des applications.
3. **Moindre privilège** : permissions par action et par ressource, conditions (`aws:SourceAccount`, `sub` OIDC, labels Kubernetes), pas d'accès console, pas de politique `*`.
4. **Durée de vie** : jetons OIDC de quelques minutes, secrets dynamiques d'une heure, certificats courts ; pas de clé « définitive ».
5. **Surveillance** : dernier usage, anomalies (nouvelle IP, nouveau pays, appel d'API jamais vu), alertes sur élévation de privilèges et sur création de nouvelles clés.
6. **Rotation et révocation** : automatisées, testées ; la révocation doit être possible en minutes, avec un runbook.
7. **Décommissionnement** : suppression des clés, des rôles et des entrées d'inventaire ; sinon vous retombez sur NHI1.

**Exemple de registre (champs)** : `id | nom | type (OIDC/role/SA/pat/clé API) | propriétaire | dépôt/service | environnement | permissions | TTL max | dernière utilisation | expiration | source d'inventaire | statut`.

Le registre n'a de valeur que s'il est **confronté régulièrement à la réalité**. La méthode qui fonctionne en pratique consiste à extraire l'inventaire technique de chaque système (rôles IAM et clés via `iam list-roles`/`list-access-keys`, service accounts Kubernetes, applications installées sur le SCM, jetons et rôles Vault, comptes de service SaaS), puis à le rapprocher du registre par identifiant. Trois catégories de résultats doivent devenir des tickets : les identités présentes dans le système mais absentes du registre (créées hors procédure, souvent par un script ou un ancien projet), celles du registre absentes du système (désactivées sans clôture documentée), et celles dont le propriétaire ne confirme pas l'utilité. Le taux d'orphelins est un bon indicateur de maturité : une organisation qui découvre 15 % d'identités non répertoriées ne peut pas prétendre maîtriser son périmètre d'accès, quel que soit le nombre de politiques écrites.

Un cas typique : une clé d'accès créée pour une migration de données en 2023 reste active parce qu'un script de sauvegarde l'utilise depuis un serveur sans propriétaire identifié. Elle n'apparaît dans aucune revue utilisateur, ne déclenche aucune alerte et dispose peut-être de droits de lecture sur plusieurs buckets. Le traitement n'est pas seulement de la supprimer : il faut identifier le consommateur réel (journaux d'accès, `last-used`), le remplacer par une identité de charge de travail ou une clé courte, puis supprimer l'ancienne. Documentez la dépendance découverte : c'est ce qui distingue un nettoyage durable d'une suppression qui sera recréée la semaine suivante.

> **Piège**
> Les NHI ne se voient pas dans les revues d'accès « utilisateurs ». C'est précisément pour cela qu'elles survivent aux départs, aux migrations et aux audits. Programmez une découverte trimestrielle et comparez-la à votre registre : tout écart est un ticket.

## 2.5 Gestion des secrets : comparer les options

| Solution | Modèle | Points forts | Limites / pièges |
|---|---|---|---|
| **Vault (HashiCorp) / OpenBao** | Coffre central, moteurs de secrets | Secrets dynamiques (BDD, PKI, cloud), baux, révocation, audit, chiffrement transit | Composant critique à exploiter ; scellement/descellement, sauvegardes ; ne pas utiliser le mode dev en production |
| **Cloud secret manager** (AWS Secrets Manager, GCP Secret Manager, Azure Key Vault) | Coffre managé | Intégration IAM native, rotation managée, journalisation | Dispersion multi-cloud ; coût par secret ; attention aux politiques IAM trop larges |
| **SOPS + age/KMS** | Chiffrement de fichiers dans Git | GitOps simple, revue des diffs chiffrés, pas de serveur | Pas de rotation dynamique ; gestion des clés ; chiffrer aussi les métadonnées si nécessaire |
| **Sealed Secrets** | Chiffrement lié au cluster | Adapté à GitOps Kubernetes sans dépendance externe | La clé de contrôleur est critique ; migration/restauration de cluster à préparer |
| **External Secrets Operator** | Synchronisation vers des `Secret` Kubernetes | Centralise Vault/cloud, rotation par resynchronisation, périmètre par `ClusterSecretStore` | Les `Secret` existent dans etcd : activer le chiffrement au repos, restreindre RBAC, préférer les volumes montés éphémères |
| **Secrets GitHub/GitLab** | Variables chiffrées de la plateforme CI | Simple, intégré, environnements protégés | Pas d'audit fin, pas de rotation : à réserver aux secrets non délégables (ex. jeton d'un service sans OIDC) |

### Comment fonctionne Vault

Vault est un coffre central avec quatre mécanismes principaux :

- **Sceau / descellement** : au démarrage, Vault est scellé ; la clé maîtresse est reconstituée à partir de parts (Shamir) ou via un KMS (auto-unseal). Sans descellement, aucun secret n'est lisible. En production : auto-unseal KMS, haute disponibilité, sauvegardes chiffrées **et test de restauration**.
- **Méthodes d'authentification** : comment une identité obtient un jeton Vault (OIDC/JWT pour la CI, Kubernetes pour les Pods, AppRole pour les machines, LDAP/SSO pour les humains).
- **Moteurs de secrets** : comment Vault produit ou stocke des secrets (`kv` pour les valeurs statiques, `database` pour des comptes BDD dynamiques, `pki` pour des certificats, `aws`/`gcp` pour des identifiants cloud fédérés).
- **Baux et politiques** : chaque secret dynamique a un bail (`lease_id`, `lease_duration`) ; chaque jeton a des politiques HCL qui limitent les chemins et les actions. Les journaux d'audit enregistrent chaque accès (sans le secret lui-même).

**Politique HCL minimale** :

```hcl
# L'application peut lire ses secrets et obtenir des identifiants BDD,
# mais ne peut ni lister tout le coffre, ni écrire, ni supprimer.
path "secret/data/app/production/*" {
  capabilities = ["read"]
}

path "database/creds/app-ro" {
  capabilities = ["read"]
}
```

**Secrets dynamiques PostgreSQL (exemple complet)** :

```bash
export VAULT_ADDR=http://127.0.0.1:8200
export VAULT_TOKEN=root   # mode dev uniquement

vault secrets enable database

vault write database/config/app-db \
  plugin_name=postgresql-database-plugin \
  allowed_roles="app-ro" \
  connection_url="postgresql://{{username}}:{{password}}@localhost:5432/app?sslmode=disable" \
  username="vault_admin" password="$VAULT_DB_ADMIN_PASSWORD"

vault write database/roles/app-ro \
  db_name=app-db \
  creation_statements="CREATE ROLE \"{{name}}\" WITH LOGIN PASSWORD '{{password}}' VALID UNTIL '{{expiration}}'; GRANT USAGE ON SCHEMA public TO \"{{name}}\"; GRANT SELECT ON ALL TABLES IN SCHEMA public TO \"{{name}}\";" \
  default_ttl="1h" max_ttl="24h"

vault read database/creds/app-ro
```

Sortie attendue (les valeurs sont générées à chaque appel) :

```text
Key                Value
---                -----
lease_id           database/creds/app-ro/AbCdEf...
lease_duration     1h
lease_renewable    true
password           A1b2C3d4E5f6...
username           v-token-app-ro-x7Yz9...
```

L'application ne connaît plus de mot de passe de base de données : elle obtient un couple utilisateur/mot de passe à durée limitée, idéalement via son identité Kubernetes (auth `kubernetes`) ou via un agent Vault injecté. En cas de compromission, la révocation est immédiate et l'impact est borné par le bail :

```bash
vault lease revoke -prefix database/creds/app-ro
vault token revoke -mode path auth/jwt
```

> **Piège**
> Kubernetes `Secret` n'est **pas** un coffre : c'est du base64 dans etcd. Activez le chiffrement au repos avec une clé KMS (`encryptionConfiguration`), verrouillez les droits `get/list/watch` sur les secrets (RBAC), évitez de les injecter en variables d'environnement quand un montage de fichier suffit, et ne les loguez jamais. Les *projected service account tokens* et les volumes CSI (Secrets Store CSI Driver) permettent de réduire la persistance.

**Exemple de configuration de chiffrement etcd** (à appliquer avec précaution, en suivant la documentation de votre distribution) :

```yaml
apiVersion: apiserver.config.k8s.io/v1
kind: EncryptionConfiguration
resources:
  - resources: ["secrets"]
    providers:
      - kms:
          apiVersion: v2
          name: kms-provider
          endpoint: unix:///var/run/kmsplugin/socket.sock
      - identity: {}
```

Le `provider` KMS garantit que la clé de chiffrement n'est pas stockée dans la configuration du cluster ; `identity` doit rester en dernier recours pour la migration. Testez toujours la rotation et la restauration avant de généraliser.

Derrière les secrets dynamiques se joue un cycle de vie précis qu'il faut connaître pour diagnostiquer les incidents. À chaque lecture de `database/creds/app-ro`, Vault appelle le plugin PostgreSQL, crée un rôle SQL avec un mot de passe aléatoire et une clause `VALID UNTIL`, ouvre un bail et renvoie les identifiants. Tant que le bail est actif, l'application peut le renouveler (si le rôle l'autorise) jusqu'à `max_ttl` ; à l'expiration, le plugin exécute la révocation et supprime ou désactive le rôle. Une révocation explicite (`vault lease revoke`) fait de même immédiatement. Trois pièges pratiques : les pools de connexions gardent des sessions SQL déjà authentifiées même après révocation, il faut donc les recycler ou les fermer lors d'une réponse à incident ; les applications qui mettent les identifiants en cache au-delà du bail ne bénéficient plus de la rotation ; et la base doit être accessible par Vault, ce qui impose de segmenter le flux réseau et de protéger le compte d'administration utilisé par le plugin. Enfin, le secret « zéro » reste le descellement de Vault : utilisez l'auto-unseal KMS ou un quorum de parts conservé sous contrôle, et vérifiez par un test de restauration que vous savez redémarrer après la perte d'un nœud.

> **Piège**
> Kubernetes `Secret` n'est **pas** un coffre : c'est du base64 dans etcd. Activez le chiffrement au repos avec une clé KMS (`encryptionConfiguration`), verrouillez les droits `get/list/watch` sur les secrets (RBAC), évitez de les injecter en variables d'environnement quand un montage de fichier suffit, et ne les loguez jamais. Les *projected service account tokens* et les volumes CSI (Secrets Store CSI Driver) permettent de réduire la persistance.

## 2.6 Fuite de secret : prévention, détection, réponse

### Prévention : réduire puis bloquer

En prévention : jamais de secret dans le code, ni dans les fichiers `.env` versionnés, ni dans les images Docker (`COPY . .` est un piège classique), ni dans les paramètres d'URL. Utilisez des crochets `pre-commit` et une protection push côté plateforme.

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/gitleaks/gitleaks
    rev: <version-epinglee>
    hooks:
      - id: gitleaks
        name: gitleaks (staged)
        entry: gitleaks git --pre-commit --staged --redact
        language: system
        pass_filenames: false
```

Le hook `pre-commit` est un confort, pas une barrière : il peut être contourné par `git commit --no-verify` ou désactivé sur le poste. La protection push de GitHub/GitLab bloque côté serveur (sur les patterns connus) ; la CI et l'analyse périodique de l'historique restent nécessaires.

**Gitleaks** combine des expressions régulières (motifs de clés AWS, jetons GitHub, clés privées, etc.) et de l'entropie (chaînes aléatoires longues). Il possède des modes utiles :

- `gitleaks git --redact` : analyse l'historique complet (pas seulement le dernier commit) ;
- `--report-format sarif --report-path gitleaks.sarif` : rapport exploitable par le SCM/SIEM ;
- `--baseline-path baseline.json` : masque les résultats déjà connus et acceptés, à condition de versionner la baseline et de la revoir ;
- `--log-opts="--since=..."` : scan incrémental.

Configuration personnalisée :

```toml
# .gitleaks.toml
title = "gitleaks config"
[extend]
useDefault = true

[[rules]]
id = "acme-internal-token"
description = "Jeton interne ACME"
regex = '''acme_(live|test)_[0-9a-zA-Z]{32}'''
entropy = 3.5
tags = ["acme", "token"]

[allowlist]
description = "Faux positifs documentés uniquement"
regexes = ['''acme_test_[0]+''']
paths = ['''^fixtures/''']
```

Les exclusions et les baselines sont des **fichiers sensibles** : un attaquant pourrait y ajouter ses propres secrets pour les masquer. Faites-les revoir par CODEOWNERS et auditez les changements.

**TruffleHog** (`trufflehog git file://. --only-verified`) tente de vérifier si le secret trouvé est vivant (il appelle le service). C'est utile pour trier, mais attention : la vérification elle-même peut déclencher des alertes côté fournisseur et ne couvre pas tous les types de secrets. Ne l'utilisez pas comme seule barrière.

Un scanner ne détecte que ce qu'il sait reconnaître. Les jetons au format propriétaire, les chaînes de connexion sans mot de passe explicite, les clés privées encodées ou les secrets concaténés dans une URL échappent souvent aux règles par défaut. Écrivez des règles à partir de vos propres formats (préfixes émis par vos services internes, longueur et alphabet des jetons, contexte `Authorization: Bearer`), puis testez chaque règle avec un exemple positif et un exemple négatif pour limiter le bruit. L'entropie seule produit des faux positifs sur les hachages, les identifiants de corrélation et les chaînes base64 ; combinez-la avec un préfixe ou un contexte. Enfin, scannez tous les endroits où un secret peut exister : historique Git, images et couches Docker, artefacts CI, fichiers de configuration d'environnement, sorties de build et brouillons de documentation. Un secret supprimé du dernier commit mais toujours présent dans un cache CI ou une image publiée reste exploitable ; le scanner doit couvrir l'artefact réellement distribué, pas seulement le dépôt.

### Réponse : l'ordre des actions compte

Quand un secret a fuité, même brièvement (dans un commit, un log, un artefact, une capture d'écran) :

1. **Révoquer et faire tourner** le secret immédiatement, seul remède efficace. Ne perdez pas de temps à nettoyer l'historique d'abord. Exemples de commandes :
   ```bash
   # AWS : désactiver puis supprimer une clé d'accès
   aws iam update-access-key --access-key-id AKIA... --status Inactive --user-name deploy
   aws iam delete-access-key --access-key-id AKIA... --user-name deploy
   # GCP : supprimer une clé de compte de service
   gcloud iam service-accounts keys delete KEY_ID --iam-account sa@projet.iam.gserviceaccount.com
   # Vault : révoquer tous les baux d'une branche
   vault lease revoke -prefix database/creds/app-ro
   ```
   Pour un jeton de publication, révoquez-le dans le registre/la plateforme et vérifiez les versions publiées depuis la fuite.
2. **Évaluer l'usage** : journaux d'audit du fournisseur, appels API, créations de ressources, accès aux secrets voisins, nouvelles clés, nouveaux rôles, nouvelles versions publiées. Définissez une fenêtre : de la création du secret (pas seulement de la fuite) à sa révocation.
3. **Chercher la propagation** : le secret donne-t-il accès à d'autres identités, coffres, registres, dépôts ? Un jeton cloud peut créer des clés persistantes ; un jeton de registre peut modifier des paquets ; un PAT GitHub peut ajouter un workflow ou un webhook.
4. **Nettoyer l'historique** (`git filter-repo`, `bfg`) si le secret était réellement sensible et que la suppression est nécessaire ; considérez que toute copie (forks, caches CI, artefacts, clones, journaux de build) peut persister. Coordonnez la réécriture avec l'équipe : elle casse les clones et les références. Exemple avec `git filter-repo` (outil à installer séparément) :
   ```bash
   # Dans une copie fraîche du dépôt, avec un fichier de remplacement
   printf 'regex:AKIA[0-9A-Z]{16}==>REDACTED\n' > replacements.txt
   git filter-repo --replace-text replacements.txt
   git push --force --all && git push --force --tags
   ```
   Prévenez les forks et demandez leur suppression ; forcez la rotation de tout ce qui a été exposé, même si le nettoyage semble avoir réussi.
5. **Ajouter une détection** pour ce type de secret, documenter la cause racine et mettre à jour le playbook (le secret est-il venu d'un poste, d'un `.env` copié, d'un template de CI ?).

### Playbook express (15 premières minutes)

| Minute | Action | Responsable |
|---|---|---|
| 0-2 | Confirmer le secret, identifier le système et le propriétaire | Astreinte sécurité |
| 2-5 | Révoquer / désactiver / faire tourner le secret | Propriétaire du système |
| 5-10 | Ouvrir l'incident, consigner l'heure, la source, le secret (référence uniquement, jamais la valeur) | Astreinte |
| 10-15 | Lancer la recherche d'usage dans les journaux d'audit ; décider de l'escalade | Sécurité + propriétaire |
| Ensuite | Préserver les preuves, chercher la propagation, tourner les secrets voisins, nettoyer, notifier si nécessaire | Équipe d'incident |

> **À retenir**
> - Un secret n'est jamais « un peu » fuité : on le révoque, puis on enquête.
> - OIDC et secrets dynamiques suppriment la majeure partie du risque ; ils ne suppriment pas le risque de **vol de jeton en mémoire** sur un runner compromis (voir Module 4).
> - Les identités non humaines ont un propriétaire, une date d'expiration et une revue ; sinon elles finissent en NHI1/NHI7.

## 2.7 TP 2 : De la clé statique à l'identité éphémère

**Objectif** : transformer un workflow « classique » en workflow sans secret cloud, mettre en place la détection de secrets et manipuler des secrets dynamiques. Ce TP peut être fait intégralement en local avec Vault et PostgreSQL ; les parties AWS/GCP sont optionnelles si vous avez un compte sandbox.

**Point de départ** : un dépôt de test contenant (fictivement) `AWS_ACCESS_KEY_ID` et `AWS_SECRET_ACCESS_KEY` dans les secrets d'organisation, utilisés par un workflow `deploy.yml` sur `push` vers `main`. Un fichier `.env.example` et un fichier `config/credentials.json` contiennent des valeurs factices.

**Prérequis** : `git`, `gitleaks`, `vault` (ou OpenBao), `docker`, `curl`, `jq`, un compte GitHub de test avec un dépôt. Vérifiez que vous n'utilisez aucun secret réel : toutes les valeurs de ce TP sont factices.

### Partie A : Détecter et bloquer un secret (30 min)

1. Créez un dépôt de test et installez le hook :

```bash
mkdir tp2-secrets && cd tp2-secrets
git init -b main
mkdir -p config scripts .github/workflows
cat > .pre-commit-config.yaml <<'EOF'
repos:
  - repo: https://github.com/gitleaks/gitleaks
    rev: <version-epinglee>
    hooks:
      - id: gitleaks
        name: gitleaks (staged)
        entry: gitleaks git --pre-commit --staged --redact
        language: system
        pass_filenames: false
EOF
pre-commit install
```

2. Ajoutez volontairement un faux secret (une clé AWS factice au format reconnu) dans `config/credentials.json`, ajoutez le fichier et tentez un commit :

```bash
printf '{"aws_access_key_id":"AKIAIOSFODNN7EXAMPLE","secret":"wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"}\n' > config/credentials.json
git add config/credentials.json
git commit -m "test secret"
```

**Résultat attendu** : le commit est refusé par gitleaks, qui affiche la règle déclenchée (`aws-access-token` ou équivalent) et la ligne masquée. Consignez le message.

3. Contournez le hook (`git commit --no-verify -m "test secret"`), puis scannez l'historique comme le ferait la CI :

```bash
gitleaks git --redact --report-format sarif --report-path gitleaks.sarif
jq '.runs[0].results | length' gitleaks.sarif
```

**Résultat attendu** : un résultat au minimum, avec la règle et l'emplacement. Ouvrez le rapport pour voir ce que la CI exporterait.

4. Supprimez le secret du fichier (remplacez par un exemple clairement factice, par exemple `AKIAEXAMPLE000000000` ou mieux, aucune clé), ajoutez une configuration `.gitleaks.toml` avec une règle personnalisée et une allowlist commentée, et vérifiez que le scan ne remonte plus rien. **Nettoyez ensuite une copie jetable de l'historique** avec `git filter-repo` (ne faites pas de `push --force` sur votre dépôt de test si vous voulez garder l'historique pour le débriefing).

5. Dans la CI GitHub Actions, ajoutez un job qui exécute gitleaks sur l'historique (`fetch-depth: 0`) et publie le SARIF ; expliquez pourquoi `fetch-depth: 0` est nécessaire (sans lui, seul le dernier commit est présent).

### Partie B : OIDC minimal avec Vault local (45 min)

1. Lancez PostgreSQL et Vault en mode développement :

```bash
docker run --name tp2-pg -d \
  -e POSTGRES_USER=vault_admin -e POSTGRES_PASSWORD=adminpass -e POSTGRES_DB=app \
  -p 5432:5432 postgres:17

vault server -dev -dev-root-token-id=root -dev-listen-address=0.0.0.0:8200 > /tmp/vault.log 2>&1 &
export VAULT_ADDR=http://127.0.0.1:8200
export VAULT_TOKEN=root
vault status
```

**Résultat attendu** : `Seal Type shamir`, `Sealed false`, `Version` récente. Le mode dev est **uniquement** pour le TP : stockage en mémoire, jeton root connu, pas de persistance.

2. Configurez le moteur `database`, le rôle et la politique :

```bash
vault secrets enable database
vault write database/config/app-db \
  plugin_name=postgresql-database-plugin \
  allowed_roles="app-ro" \
  connection_url="postgresql://{{username}}:{{password}}@localhost:5432/app?sslmode=disable" \
  username="vault_admin" password="adminpass"

vault write database/roles/app-ro \
  db_name=app-db \
  creation_statements="CREATE ROLE \"{{name}}\" WITH LOGIN PASSWORD '{{password}}' VALID UNTIL '{{expiration}}'; GRANT USAGE ON SCHEMA public TO \"{{name}}\"; GRANT SELECT ON ALL TABLES IN SCHEMA public TO \"{{name}}\";" \
  default_ttl="5m" max_ttl="1h"

vault policy write app-read - <<'EOF'
path "database/creds/app-ro" { capabilities = ["read"] }
EOF
```

3. Activez l'authentification JWT et créez un rôle lié à l'émetteur GitHub. Pour un test local sans GitHub, vous pouvez valider le principe avec un émetteur JWT de test (par exemple un jeton signé par un petit script) ; l'essentiel est de vérifier `bound_audiences`, `bound_claims` et `bound_issuer`. Avec GitHub, la configuration est :

```bash
vault auth enable jwt
vault write auth/jwt/config \
  oidc_discovery_url="https://token.actions.githubusercontent.com" \
  bound_issuer="https://token.actions.githubusercontent.com"

vault write auth/jwt/role/gha-deploy \
  role_type="jwt" \
  user_claim="sub" \
  bound_audiences="vault" \
  bound_claims='{"repository":"VOTRE_COMPTE/tp2-secrets","environment":"production"}' \
  token_policies="app-read" \
  token_ttl="10m" token_max_ttl="15m"
```

Si Vault ne parvient pas à récupérer la découverte OIDC dans votre environnement, remplacez `oidc_discovery_url` par les clés publiques (`jwt_validation_pubkeys` ou `jwks_url`) récupérées sur `https://token.actions.githubusercontent.com/.well-known/jwks`. Indiquez dans votre compte rendu la méthode utilisée.

4. Dans le dépôt GitHub de test, créez l'environnement `production` (Settings → Environments) avec un relecteur requis et des restrictions de branche/tag. Ajoutez un workflow avec deux jobs : `test` sans `id-token: write`, `deploy` avec `environment: production` et `id-token: write`, qui récupère le jeton OIDC et se connecte à Vault. Exemple de job :

```yaml
  deploy:
    runs-on: ubuntu-24.04
    environment: production
    permissions:
      contents: read
      id-token: write
    steps:
      - uses: actions/checkout@<sha-epingle>
        with:
          persist-credentials: false
      - name: Lire un secret dynamique via OIDC
        env:
          VAULT_ADDR: ${{ vars.VAULT_ADDR }}
        run: |
          ID_TOKEN=$(curl -sS -H "Authorization: bearer ${ACTIONS_ID_TOKEN_REQUEST_TOKEN}" \
            "${ACTIONS_ID_TOKEN_REQUEST_URL}&audience=vault" | jq -r .value)
          VAULT_TOKEN=$(vault write -field=token auth/jwt/login role=gha-deploy jwt="${ID_TOKEN}")
          vault read -format=json database/creds/app-ro | jq '.data | {username, lease_duration}'
```

**Résultat attendu** : le job `deploy` obtient un jeton Vault de 10 minutes et lit des identifiants PostgreSQL dynamiques ; le job `test` ne peut pas obtenir de jeton (pas de permission `id-token: write`). Testez aussi un cas négatif : retirez `environment: production` du job `deploy` et vérifiez que la connexion Vault échoue (condition `bound_claims` non satisfaite).

5. Testez les identifiants PostgreSQL :

```bash
vault read -format=json database/creds/app-ro | jq -r '.data | [.username, .password] | @tsv'
# puis, avec les valeurs affichées :
docker exec -e PGPASSWORD='<mot_de_passe>' tp2-pg psql -U '<utilisateur>' -d app -c 'select current_user, now();'
```

Révocation :

```bash
vault lease revoke -prefix database/creds/app-ro
# Relancez la connexion psql avec les anciens identifiants : l'authentification doit échouer.
```

6. (Optionnel cloud) Si vous avez un compte AWS sandbox, créez le fournisseur OIDC et le rôle avec la trust policy `repo:VOTRE_COMPTE/tp2-secrets:environment:production`, remplacez dans le workflow le job `deploy` par `aws-actions/configure-aws-credentials` épinglé, et exécutez `aws sts get-caller-identity`. Vérifiez qu'une branche non protégée ou un environnement non approuvé ne peut pas assumer le rôle.

### Partie C : Protéger le dépôt et le workflow (15 min)

1. Créez un ruleset ou une protection de branche sur `main` : PR obligatoire, une approbation minimum, revue par CODEOWNERS, historique linéaire, interdiction de force-push, suppression de branche interdite.
2. Ajoutez un fichier `CODEOWNERS` et vérifiez qu'une modification de `.github/workflows/**` requiert l'approbation de l'équipe plateforme.
3. Activez la protection push des secrets et la politique d'organisation interdisant les PAT classiques ; vérifiez que les secrets de production ne sont pas accessibles aux environnements de test.

### Partie D : Playbook de fuite (15 min)

Simulez une fuite : un jeton de test est poussé dans une branche. Rédigez un playbook d'une page avec les sections : déclencheur, rôles, actions ordonnées (révoquer, enquêter, propager, nettoyer, détecter, communiquer), journaux à consulter, critères de notification, critères de clôture. Testez-le à deux : une personne joue l'astreinte, l'autre l'incident commander, chronomètre en main.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| `pre-commit` ne bloque pas | Hook non installé, binaire absent, commit avec `--no-verify` | `pre-commit install`, vérifier `gitleaks version`, tester sans `--no-verify` |
| `gitleaks` ne trouve que le dernier commit en CI | Checkout superficiel | `fetch-depth: 0` sur `actions/checkout` |
| Vault : `permission denied` sur `database/creds/app-ro` | Politique non attachée au rôle JWT ou jeton expiré | Vérifier `token_policies` du rôle et le TTL |
| Vault : `invalid audience` / `claim not found` | `bound_audiences` ou `bound_claims` ne correspondent pas au jeton | Décoder le JWT et vérifier `aud`, `repository`, `environment` |
| GitHub : `id-token` indisponible | `id-token: write` absent du job, ou job exécuté sur un événement de fork | Ajouter la permission au bon job, ne jamais exécuter de code non fiable dans ce job |
| PostgreSQL refuse la connexion après `vault write` | Plugin database non initialisé, mot de passe admin erroné, réseau Docker | Tester `docker exec ... psql` avec le compte admin, vérifier `connection_url` |

### Débriefing et critères de réussite

- Aucun secret statique dans le workflow final ; conditions OIDC non génériques (`sub`/`claims` précis, audience exacte, environnement requis) ; `permissions` minimales ; protection de branche active.
- La CI scanne l'historique (`fetch-depth: 0`) et gitleaks bloque un secret ; une règle personnalisée et une allowlist sont testées.
- Un secret dynamique est obtenu, utilisé, puis révoqué ; la révocation est vérifiée par un échec d'authentification.
- Le playbook de fuite tient sur une page, a été testé en binôme et mentionne la rotation **avant** le nettoyage de l'historique.

**Questions de débriefing** :

1. Pourquoi la condition `environment: production` est-elle plus forte qu'une condition sur la branche `main` ?
2. Quels sont les trois endroits où le jeton OIDC était exposé pendant le job, et comment réduire cette exposition ?
3. Pourquoi `git filter-repo` ne suffit-il pas à effacer un secret ?
4. Quels événements d'audit chercheriez-vous dans Vault et dans GitHub après une fuite supposée ?
5. Pourquoi un secret statique peut-il rester légitime malgré l'objectif « zéro clé » ?

## 2.8 Vérifiez votre compréhension

1. Que contient un JWT OIDC et pourquoi ne faut-il jamais le journaliser ?
2. Pourquoi `StringLike` avec `repo:acme/*` est-il dangereux dans une trust policy ?
3. Expliquez le rôle des claims immuables `sub` et le risque d'une migration non coordonnée.
4. Pourquoi OIDC ne protège-t-il pas contre un paquet npm malveillant exécuté dans le job de déploiement ?
5. Qu'est-ce que le *least agency* appliqué aux identités non humaines ?
6. Quelle différence entre un `Secret` Kubernetes, un secret Vault et un secret dynamique de base de données ?
7. Un développeur a poussé une clé AWS sur une branche. Listez les cinq premières actions dans l'ordre.
8. Pourquoi une revocation de bail Vault est-elle plus rapide qu'une rotation de mot de passe dans une base de données ?

**Éléments de réponse**

1. Un en-tête (algorithme, clé), une charge utile de *claims* (émetteur, audience, sujet, contexte, expiration) et une signature.
    - Le contenu est lisible par quiconque détient le jeton
    - Le journaliser ou l'exposer équivaut à le donner à l'attaquant.

2. Parce que le joker autorise n'importe quel dépôt de l'organisation (y compris un dépôt de test ou recréé) à assumer le rôle.
    - Le sujet doit être limité au dépôt exact, à l'environnement protégé, et l'audience doit être exacte.

3. Le claim immuable inclut les identifiants numériques de l'organisation et du dépôt, ce qui empêche qu'un dépôt recréé avec le même nom hérite de la confiance.
    - Si les politiques de confiance ne sont pas migrées en même temps que les dépôts, les jobs échouent (ou pire, une politique trop permissive est laissée en place).

4. Parce que le code malveillant s'exécute dans le job et peut lire le jeton OIDC et les variables d'environnement, puis les exfiltrer avant l'expiration.
    - La défense est de ne pas exécuter de code non fiable dans un job qui a des privilèges, d'isoler le build, de vérifier les dépendances et de surveiller les sorties réseau.

5. Donner à chaque identité le minimum de droits, pour la durée minimale, sur les seules ressources nécessaires, avec un propriétaire et une preuve d'utilité
    - Ne jamais donner un rôle « administrateur de service » par confort.

6. Un `Secret` Kubernetes est stocké (base64) dans etcd et projeté dans le cluster :
    - Un secret Vault `kv` est stocké dans le coffre et lu via une authentification et une politique
    - Un secret dynamique est **généré à la demande** pour une durée limitée et révoqué à l'expiration du bail, il n'existe donc pas de mot de passe permanent à voler.

7. Révoquer/désactiver la clé (rotation) :
    - Ouvrir l'incident et consigner la référence
    - Examiner les journaux d'audit cloud pour détecter un usage depuis la création
    - Chercher la propagation (nouvelles clés, rôles, ressources, données)
    - Nettoyer l'historique et ajouter une détection en dernier.

8. Parce que le secret dynamique est géré par Vault : il suffit de révoquer le bail pour supprimer le rôle PostgreSQL côté base, sans coordination avec une application qui connaîtrait un mot de passe permanent ni recherche dans toutes les copies.


> **À retenir**
> - **SSO, MFA résistante au phishing, moindre privilège, JIT, revue d'accès** pour les humains ; **identités éphémères, OIDC, secrets dynamiques, inventaire** pour les machines.
> - Le principal risque résiduel est le **poste développeur** et le **runner CI** : n'y laissez jamais traîner de jeton à portée large.
<!-- DETAIL:FIN -->
