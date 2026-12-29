# Version condensée — DevSecOps en pratique

Ce parcours condensé résume l'essentiel du cours DevSecOps pour une lecture active de 2 à 4 heures. Chaque chapitre condense un module, conserve les définitions et les pièges opérationnels, et renvoie au cours complet pour les ateliers et les exemples détaillés. Utilisez-le comme carte de révision : lisez les tableaux, rejouez les commandes importantes et approfondissez les liens avant un audit ou un entretien.

## 1. Identités, secrets et accès : le socle

En sécurité, l'attaquant n'entre souvent pas par une faille cryptographique : il se fait passer pour une identité légitime dont il a récupéré le secret. Une clé oubliée dans un script, un jeton de publication dans une variable d'environnement ou un identifiant de service jamais supprimé permettent de signer, publier ou lire des données sans déclencher le moindre scanner de vulnérabilités. Ce chapitre donne les réflexes pour réduire le nombre d'identifiants, raccourcir leur durée de vie et réagir proprement quand un secret s'échappe.

### Identité, secret et autorisation : trois notions à ne pas confondre

Une **identité** désigne une entité qu'un système peut authentifier : un développeur, un job de CI, un Pod Kubernetes, un agent automatisé. Un **secret** est une donnée qui prouve cette identité ou ouvre l'accès à une ressource : mot de passe, clé API, jeton, certificat, clé SSH. L'**autorisation** — ou le privilège — définit ce que cette identité est en droit de faire : lire un préfixe de stockage, approuver une fusion, déployer sur un environnement. Confondre les trois conduit à des erreurs coûteuses : ajouter une MFA à un humain ne protège pas un compte de service sans propriétaire, et un jeton valide ne justifie pas un accès illimité.

L'analogie du bâtiment aide à tenir : l'identité est le badge nominatif, le secret est la clé ou le code qui prouve qu'on détient le badge, et l'autorisation est la liste des portes que ce badge peut ouvrir. Un jeton porteur ressemble à un ticket de vestiaire : quiconque le ramasse peut s'en servir jusqu'à expiration. D'où la règle de conception essentielle : **réduire le nombre de secrets et leur durée de vie avant de chercher à mieux les cacher**.

Trois mécanismes remplacent les clés statiques. L'**identité de charge de travail** (*workload identity*) fait attribuer par la plateforme d'exécution une identité vérifiable à un Pod, une VM ou un service, avec des identifiants temporaires. La **fédération OIDC** permet à un système tiers comme GitHub Actions, GitLab CI ou Argo CD de présenter un jeton signé décrivant son contexte, que le cloud ou un coffre échange contre un identifiant à courte durée. Les **secrets dynamiques** font générer à la demande un compte temporaire, par exemple un rôle SQL avec expiration, révoqué automatiquement à la fin du bail. Le coffre reste utile pour les données qu'aucune plateforme ne sait produire, mais il doit devenir l'exception et non la règle.

| Notion | Question à poser | Bonne pratique |
|---|---|---|
| Identité | Qui agit ? | Une identité distincte par humain, service et environnement, avec propriétaire |
| Secret | Quelle preuve d'identité circule ? | Durée courte, stockage centralisé, rotation et révocation testées |
| Autorisation | Sur quoi et jusqu'où ? | Moindre privilège, conditions, séparation des rôles |

Le raisonnement en chaîne de confiance évite les angles morts. Un dépôt autorise un workflow ; ce workflow obtient un jeton OIDC ; ce jeton assume un rôle cloud ; ce rôle lit un registre ou modifie une ressource. Si une dépendance compromise s'exécute dans le job, l'attaquant hérite de toute la chaîne, y compris des identifiants créés à la volée. Ce phénomène de **confused deputy** — un service de confiance exécute une action pour un client détourné — explique pourquoi la question pertinente n'est pas seulement « qui peut appeler cette API ? », mais « que peut faire celui qui contrôle le code exécuté dans ce job ? ».

### OIDC et identités éphémères : le badge temporaire

**OIDC** (*OpenID Connect*) est une couche d'identité bâtie sur OAuth 2.0 : un fournisseur émet des jetons signés qui décrivent une identité et un contexte. Le jeton utilisé par un workflow est un **JWT** (*JSON Web Token*) structuré en trois parties séparées par des points : un en-tête qui indique l'algorithme et la clé de signature, une charge utile de *claims* en JSON, et une signature produite par l'émetteur. Rien n'est chiffré : un JWT se lit avec un simple décodage base64, donc il ne faut ni le journaliser, ni l'afficher dans un `set -x`, ni le transmettre à un outil tiers.

Les claims portent le contrôle de sécurité : `iss` désigne l'émetteur, `aud` le destinataire, `sub` le sujet, `exp` et `nbf` bornent la validité. GitHub Actions ajoute le dépôt, l'identifiant numérique du dépôt, la référence Git, l'environnement et le workflow. Depuis mi-2026, les nouveaux dépôts reçoivent un `sub` immuable incluant les identifiants numériques du propriétaire et du dépôt, ce qui empêche de réutiliser une politique de confiance après un renommage ou un transfert. Pour les dépôts plus anciens, vérifiez le format accepté et privilégiez des conditions sur ces identifiants ou sur le workflow central.

Le déroulé d'une fédération vers un cloud tient en quatre étapes. Le job de déploiement, et lui seul, déclare `permissions: id-token: write` ; le runner demande un jeton signé à la plateforme. Le job appelle ensuite le service d'identité du cloud, qui vérifie la signature, l'audience et les conditions de la politique de confiance avant de délivrer des identifiants temporaires. Ces identifiants servent à l'action prévue — pousser une image, déployer une pile — puis expirent au bout de quelques dizaines de minutes. Aucune clé n'était stockée dans le dépôt ou dans les variables de la CI.

La politique de confiance est le vrai rempart. Autoriser `repo:acme/*` ou une branche `*` revient à remettre le rôle à toute l'organisation, y compris à une branche de travail ou à une fourche. Écrivez toujours la condition la plus étroite : dépôt exact, environnement protégé, audience précise, et si possible le workflow central via `job_workflow_ref`. Côté vérification, contrôlez d'abord la signature avec les clés publiques de l'émetteur, puis l'émetteur, l'audience, l'expiration et les claims métier ; un jeton valide pour un autre cloud ne doit jamais être acceptable. En cas d'échec `InvalidIdentityToken`, décodez le jeton sans le logger et comparez `iss`, `aud` et `sub` à la politique avant de modifier quoi que ce soit.

Un jeton reste **porteur** : pendant sa courte fenêtre de validité, quiconque le lit peut l'échanger, même depuis une autre machine. La limitation repose donc sur la durée, l'audience et la politique, pas sur une preuve de possession. C'est aussi pourquoi un jeton OIDC lu dans la mémoire d'un runner compromis reste dangereux pendant quelques minutes : la rotation rapide ne suffit pas si le workflow qui exécute le code hostile détient lui-même le droit de demander ce jeton.

[Approfondir : Comment fonctionne OIDC →](formation-devsecops.html#22-comment-fonctionne-oidc-le-mecanisme-explique)

### Humains et identités non humaines : gouverner tout le cycle de vie

Côté humain, le minimum vital en 2026 tient en quelques règles. Les administrateurs, mainteneurs de dépôts critiques et accès aux secrets de production utilisent des **passkeys**, des clés FIDO2 ou des clés matérielles : la clé privée reste dans l'authentificateur et la signature est liée au domaine, ce qui rend le phishing classique inopérant. La MFA par SMS ou notification reste un plancher, pas une cible. Ajoutez une résistance au vol de session — sessions courtes, ré-authentification pour les actions sensibles, révocation possible — et centralisez les comptes avec SSO et **SCIM**, afin qu'un départ révoque les accès partout. Aucun compte partagé pour les actions humaines ; les accès d'urgence passent par un compte *break-glass* surveillé et un mécanisme d'accès juste-à-temps avec justification et durée.

Les portes dérobées sont souvent des identifiants techniques oubliés : jetons personnels à portée illimitée, clés SSH et *deploy keys* d'écriture, applications OAuth installées sur toute l'organisation, webhooks mal signés. Préférez les **GitHub Apps** aux PAT, des jetons fins et expirants, et inventez ces accès au moins deux fois par an. Inversement, activer la MFA sur les humains sans inventaire des identités non humaines laisse la porte grande ouverte.

Les **NHI** (*Non-Human Identities*) — comptes de service, rôles cloud, ServiceAccounts, jetons de publication, clés d'API — méritent le même sérieux que les comptes humains. La taxonomie OWASP NHI 2025 en liste dix risques : départ mal géré, fuite de secret, tiers vulnérable, authentification faible, privilèges excessifs, configuration cloud dangereuse, secrets de longue durée, absence d'isolation par environnement, réutilisation d'une clé entre plusieurs services, et usage humain d'un compte de service. Chacun se corrige par la conception : propriétaire nommé, durée déterminée, moindre privilège, identité distincte par environnement, interdiction d'usage interactif.

Une NHI se gère comme un actif sur tout son cycle : demande documentée avec propriétaire, inventaire avec dernier usage et expiration, droits minimaux, rotation et révocation automatisées, puis décommissionnement complet. Le registre ne vaut que s'il est confronté régulièrement à la réalité technique : rôles IAM, clés d'accès, ServiceAccounts, applications installées côté SCM, rôles Vault. Trois catégories d'écarts deviennent des tickets : identité présente dans le système mais absente du registre, entrée du registre disparue sans clôture, et identité dont le propriétaire ne confirme plus l'utilité. Un taux d'orphelins élevé est un indicateur de maturité plus parlant que le nombre de politiques rédigées.

[Approfondir : Taxonomie OWASP NHI 2025 →](formation-devsecops.html#24-identites-non-humaines-la-taxonomie-owasp-nhi-2025)

### Coffres et secrets dynamiques : stocker le moins possible

Quand un secret doit exister, plusieurs solutions coexistent, avec des compromis différents. Un **coffre central** comme Vault ou OpenBao apporte des moteurs de secrets, des baux, la révocation et un journal d'audit ; il devient un composant critique dont il faut gérer le scellement, la sauvegarde et la restauration. Les **gestionnaires cloud** (AWS Secrets Manager, GCP Secret Manager, Azure Key Vault) s'intègrent naturellement à IAM et à la rotation managée, au prix d'une dispersion éventuelle sur plusieurs clouds. **SOPS** avec age ou KMS chiffre des fichiers versionnés dans Git, pratique pour GitOps mais sans rotation dynamique. **Sealed Secrets** lie le chiffrement à un contrôleur de cluster, tandis qu'**External Secrets Operator** synchronise un coffre vers des objets Kubernetes. Enfin, les secrets de la plateforme CI restent simples mais peu auditables et sans rotation : réservez-les aux cas qu'aucune fédération ne couvre.

Vault montre l'intérêt du modèle dynamique. L'application s'authentifie par une méthode adaptée à son identité — JWT pour la CI, Kubernetes pour un Pod, AppRole pour une machine — puis lit un chemin autorisé et obtient un compte de base de données à durée limitée, par exemple une heure. Ce compte est lié à un bail : à l'expiration, le plugin retire le rôle SQL ; une révocation explicite le supprime immédiatement. La politique HCL doit rester minuscule : lecture seule sur le préfixe de l'application, droit de demander un rôle donné, rien d'autre. Trois pièges reviennent : les pools de connexions gardent des sessions déjà authentifiées, les applications qui mettent les identifiants en cache au-delà du bail perdent le bénéfice de la rotation, et le compte d'administration utilisé par le plugin doit être protégé et segmenté.

> **Piège — le Secret Kubernetes n'est pas un coffre**
> Un `Secret` Kubernetes est du base64 stocké dans etcd, pas un chiffrement. Activez le chiffrement au repos avec une clé KMS, restreignez fortement les droits `get`, `list` et `watch` sur les secrets, préférez un montage de fichier à une variable d'environnement et évitez d'afficher ces valeurs dans les logs. Les jetons projetés à durée et audience courtes, ainsi que les pilotes CSI de coffres, réduisent la persistance.

Une bonne architecture de secrets ressemble à une pyramide inversée : beaucoup de secrets éphémères générés à la demande, quelques secrets stockés dans un coffre pour les intégrations qui n'offrent pas d'OIDC, et un seul secret d'amorçage — le descellement du coffre — protégé par KMS ou par un quorum de parts. Testez la restauration du coffre, pas seulement sa sauvegarde, et documentez qui peut le desceller et dans quelles conditions.

[Approfondir : Gestion des secrets, comparer les options →](formation-devsecops.html#25-gestion-des-secrets-comparer-les-options)

### Fuite de secret : révoquer d'abord, nettoyer ensuite

La prévention combine réduction et barrières. Aucun secret dans le code, les fichiers `.env` versionnés, les images Docker ou les URL. Un hook `pre-commit` avec **gitleaks** arrête les fuites les plus évidentes sur le poste, mais il se contourne avec `--no-verify` : la protection push de la plateforme et un scan en CI restent nécessaires. Gitleaks combine motifs connus et entropie ; TruffleHog peut vérifier si un secret trouvé est encore vivant, ce qui aide au tri mais ne remplace pas une barrière. Écrivez aussi des règles pour vos formats internes et scannez l'historique Git, les images, les artefacts de build et les sorties de pipeline, car dupliquer une clé dans une couche d'image ou un cache la rend toujours exploitable.

Quand un secret a fuité, l'ordre des actions détermine l'impact. **Révoquez et faites tourner immédiatement** : désactivez la clé d'accès, supprimez la clé de service, révoquez les baux Vault ou le jeton de publication. Ensuite seulement, évaluez ce qui a été fait pendant la fenêtre d'exposition : journaux d'audit, appels API, création de nouvelles clés, modifications de dépôt, publications. Cherchez la propagation, car un jeton cloud peut créer un accès persistant et un jeton de registre peut publier une version malveillante. Le nettoyage de l'historique Git (`git filter-repo` ou `bfg`) n'arrive qu'après la révocation : il casse les clones et les références, et ne supprime ni les fourches, ni les caches, ni les clones déjà téléchargés. Terminez par une détection pour ce type de secret, une analyse de cause racine et une mise à jour du playbook.

Un playbook express des quinze premières minutes évite la panique : confirmer le secret et identifier le système concerné, révoquer ou faire tourner, ouvrir l'incident en référençant le secret sans jamais en recopier la valeur, puis lancer la recherche d'usage et décider de l'escalade. Considérez qu'un secret exposé est compromis même si le commit a été supprimé. La rotation reste la seule mesure qui referme réellement la porte.

[Approfondir : Fuite de secret, prévention, détection, réponse →](formation-devsecops.html#26-fuite-de-secret-prevention-detection-reponse)

> **À retenir**
> - Identité, secret et autorisation sont trois choses distinctes : traitez chaque identité comme un actif avec propriétaire, droits et durée de vie.
> - Remplacez les clés statiques par OIDC, identités de charge de travail et secrets dynamiques ; gardez le coffre pour l'exception.
> - Une politique de confiance OIDC trop large annule le bénéfice de l'éphémère : dépôt exact, environnement protégé, audience vérifiée.
> - Une fuite se traite dans l'ordre : révoquer, enquêter, propager, nettoyer, prévenir.

## 2. Code sécurisé, dépendances et revue

Une application moderne contient souvent plus de code tiers que de code maison : bibliothèques directes et transitives, images de base, actions de CI, générateurs. Le risque ne se limite donc pas aux erreurs de l'équipe. Il faut couvrir deux familles de défauts : la faille classique dans le code — contrôle d'accès incomplet, injection, cryptographie faible, SSRF — et l'exécution de code tiers pendant l'installation ou le build. Les scanners ne remplacent ni les invariants de conception, ni la revue humaine.

### Des invariants plutôt qu'une liste de scanners

Le code sécurisé s'obtient en rendant les erreurs difficiles à écrire. Validez les entrées aux frontières avec des schémas stricts, refusez les champs inconnus et normalisez les formats. Centralisez l'autorisation par ressource dans une couche unique et appliquez le refus par défaut : vérifier que l'utilisateur est connecté ne suffit pas, il faut vérifier qu'il possède l'objet demandé. C'est la différence entre une route qui charge une facture par son identifiant et une fonction de dépôt qui exige l'identité du propriétaire. Cette seconde forme supprime structurellement le **BOLA** (*Broken Object Level Authorization*), ou **IDOR**, qui consiste à changer un identifiant pour lire l'objet d'autrui.

Paramétrez les requêtes au lieu de concaténer les valeurs dans la grammaire SQL. Utilisez des requêtes préparées ou un ORM, et pour les commandes système passez un tableau d'arguments à un appel sans shell intermédiaire : les métacaractères ne sont alors plus réinterprétés. Attention toutefois : un argument correctement transmis peut rester dangereux, comme un outil de conversion d'image capable de lire un fichier arbitraire ou d'activer un décodeur vulnérable. Encodez les sorties selon leur contexte — HTML, attribut, JavaScript, URL, CSS — car un échappement unique ne protège pas partout. Échouez fermé : une erreur de contrôle refusé l'accès, les délais et tailles sont bornés, les messages d'erreur restent génériques et les journaux ne contiennent ni jeton ni donnée personnelle.

L'analogie du bâtiment reste utile : l'application a plusieurs portes, chaque frontière contrôle les badges, le paramétrage remet le courrier au guichet sans le lire à travers le mur, et BOLA consiste à ouvrir le casier d'un autre avec son propre badge. Un scénario de SSRF montre pourquoi les couches se complètent : un point d'entrée qui télécharge une URL fournie par l'utilisateur peut atteindre le service de métadonnées cloud `169.254.169.254` et en extraire des identifiants temporaires. Valider le schéma d'URL, contrôler la résolution DNS, bloquer les plages privées, borner les redirections et les délais : chaque mesure ferme une partie du chemin, aucune ne suffit seule.

Les autres invariants sont la cryptographie éprouvée — TLS récent, AES-GCM avec nonce unique, Argon2id ou bcrypt pour les mots de passe, clés gérées par KMS ou coffre —, l'absence de désérialisation de données non fiables, la journalisation structurée des événements de sécurité, et la réduction de surface : retirez les endpoints de debug, les fonctionnalités inutiles et les dépendances mortes. En revue, demandez systématiquement où se trouve la donnée non fiable, quelle frontière elle traverse et quel test prouve le refus.

### OWASP Top 10:2025, ASVS et API Top 10 : des grilles de test

L'**OWASP Top 10:2025** sert à prioriser les conversations, pas à cocher des cases. Chaque catégorie doit devenir un scénario d'abus et un test.

| # | Catégorie | Question de revue |
|---|---|---|
| A01 | Broken Access Control | Qui a le droit d'accéder à cet objet, et quel test le prouve ? |
| A02 | Security Misconfiguration | Que voit un attaquant qui connaît le framework ? |
| A03 | Software Supply Chain Failures | D'où vient ce composant, qui l'a construit, l'avons-nous vérifié ? |
| A04 | Cryptographic Failures | Où sont les clés, qui y accède, comment tournent-elles ? |
| A05 | Injection | Cette entrée est-elle interprétée ou seulement transportée ? |
| A06 | Insecure Design | Quel abus de logique métier n'a pas de contre-mesure ? |
| A07 | Authentication Failures | Que se passe-t-il après le vol d'un cookie de session ? |
| A08 | Software or Data Integrity Failures | Comment sait-on que cet artefact est celui attendu ? |
| A09 | Security Logging and Alerting Failures | Si ce contrôle échoue, qui le sait et en combien de temps ? |
| A10 | Mishandling of Exceptional Conditions | Que se passe-t-il si une étape échoue ou si un service ne répond pas ? |

La catégorie A03 a pris une place centrale : elle interroge toute la chaîne, du mainteneur du paquet au registre et au job de publication. Un exercice efficace consiste à raconter l'attaque en trois lignes, puis à identifier les contrôles qui cassent le récit : scripts d'installation désactivés, délai d'adoption, job de build isolé, vérification de l'artefact avant publication. Pour A06, aucun scanner ne remplace un abus de logique documenté et une contre-mesure testée, quota ou machine à états par exemple.

L'**ASVS 5.0** (mai 2025) propose environ 350 exigences réparties en 17 chapitres, avec trois niveaux : L1 socle, L2 standard et L3 haute assurance. Choisissez le niveau par type d'application et par fonction — L2 pour une API exposée, L3 pour l'authentification et l'administration — puis transformez les exigences pertinentes en critères d'acceptation testables. Exemple : « les cookies de session sont `Secure`, `HttpOnly`, bornés et renouvelés après authentification », accompagné d'un test qui vérifie ces attributs et le scénario de fixation de session. Copier les 350 lignes dans un tableur sans tests ni propriétaires produit du théâtre de conformité ; commencez par 15 à 25 exigences critiques et étendez au fil de l'eau. L'**API Security Top 10:2023** complète la grille pour les API : BOLA, authentification défaillante, exposition de propriétés sensibles, consommation non bornée, autorisation au niveau fonction, flux métier, SSRF, mauvaise configuration, inventaire incomplet et consommation risquée d'API tierces.

[Approfondir : OWASP Top 10:2025 et ASVS 5.0 →](formation-devsecops.html#32-owasp-top-102025-et-asvs-50-les-utiliser-pour-de-vrai)

### SAST, SCA, DAST et fuzzing : ce que chaque outil voit, et rate

Chaque contrôle a un angle mort, et c'est la complémentarité qui crée la couverture. Le scan de **secrets** bloque la fuite avant le commit mais rate les secrets obfusqués ou générés à l'exécution. Le **SAST** (*Static Application Security Testing*) lit le code source ; le **SCA** (*Software Composition Analysis*) inventorie les dépendances face aux bases de vulnérabilités ; le **DAST** teste une application en fonctionnement ; le **fuzzing** génère des entrées pour trouver des crashs et violer des invariants. L'analyse d'**IaC** (*Infrastructure as Code*) vérifie les configurations avant déploiement, et la revue humaine reste le meilleur endroit pour la logique métier et les choix d'architecture.

| Contrôle | Force | Limite principale |
|---|---|---|
| Secrets | Arrête la fuite avant dépôt | Motifs inconnus, secrets encodés |
| SAST | Motifs dangereux et flux simples | Bruit, peu de contexte métier |
| SCA | CVE des dépendances directes et transitives | Ne dit pas si le code vulnérable est atteint |
| IaC | Corrige les mauvaises configurations tôt | Dérive entre code et réalité |
| DAST | Fautes d'exécution et de configuration | Couverture partielle, environnement représentatif |
| Fuzzing | Cas limites profonds, crashs | Temps CPU et corpus nécessaires |
| Revue | Conception, autorisation, logique | Ne passe pas à l'échelle sans outillage |

Deux familles de SAST cohabitent. L'analyse de motifs, représentée par **Semgrep**, parcourt l'arbre syntaxique abstrait et repère des combinaisons explicables — `verify=False`, `eval` sur une donnée de requête, `shell=True` — faciles à étendre par des règles maison. L'analyse de flux, représentée par **CodeQL**, construit un graphe de données et suit une source non fiable jusqu'à un *sink* dangereux à travers les fonctions, en s'arrêtant aux assainisseurs reconnus. Elle attrape des injections réparties sur plusieurs fonctions, mais rate la réflexion, le code généré ou les appels dynamiques et produit parfois des faux positifs. Lisez une alerte en distinguant point d'entrée, point sensible et chemin : sans chemin exploitable, ce n'est qu'une hypothèse.

Organisez la chaîne pour que le bruit ne tue pas la détection. Analysez le diff sur les pull requests et lancez une analyse complète planifiée sur la branche principale, pour ne pas bloquer sur une dette ancienne. Normalisez les résultats en **SARIF**, avec un identifiant stable, un propriétaire et un statut. Chaque règle doit avoir un propriétaire ; les exclusions et les annotations « faux positif » se revoient en pull request. Graduez les portes : avertissement en pré-commit, blocage en PR pour les secrets et les règles haute confiance, traitement nocturne pour le reste, avec des SLA explicites. Un `fail-on` trop agressif finit contourné par `continue-on-error`, et vous perdez toute détection.

Les scanners SCA ne concordent jamais parfaitement : périmètre différent (lockfile seul ou image complète), sources de vulnérabilités différentes (OSV, GHSA, NVD, avis éditeurs) et graphe résolu différemment selon le gestionnaire. Choisissez une source de vérité, documentez le périmètre et dédupliquez par identifiant de vulnérabilité et par composant réellement présent dans l'artefact. Le DAST, avec OWASP ZAP ou des modèles Nuclei ciblés, exige des comptes de test et un environnement représentatif ; le fuzzing et les tests de propriété se réservent aux parseurs, protocoles et fonctions critiques.

[Approfondir : Comment fonctionnent réellement les outils d'analyse →](formation-devsecops.html#33-comment-fonctionnent-reellement-les-outils-danalyse)

### Dépendances : le risque se joue à l'installation

Une dépendance n'est pas seulement du code lu à l'exécution : c'est aussi du code exécuté pendant l'installation. Avec npm, `npm install` lance les scripts de cycle de vie du paquet — `preinstall`, `install`, `postinstall`, `prepare` — avec les droits de l'utilisateur et toutes les variables d'environnement du processus. Un paquet malveillant n'a pas besoin d'être importé pour agir : il suffit qu'il soit installé dans un runner ou sur le poste d'un développeur. En Python, un paquet source sans wheel exécute `setup.py` ; les wheels sont donc préférables. Le script peut lire `~/.npmrc`, les jetons de CI, les clés SSH, exfiltrer vers un domaine contrôlé et se réécrire dans d'autres paquets pour persister.

La **confusion de dépendances** exploite les noms internes : si votre paquet `acme-auth` n'est pas réservé sur le registre public, un attaquant peut publier un homonyme avec une version plus élevée, et un gestionnaire mal configuré préférera la version publique. Le **typosquatting** et le *slopsquatting* — un nom inventé par un modèle de langage puis enregistré par un attaquant — suivent la même logique. Le lockfile fige les versions et les empreintes, mais il ne protège pas si la version figée est elle-même malveillante : il faut combiner plusieurs barrières.

Les mesures minimales sont techniques et vérifiables : lockfile obligatoire et vérifié (`npm ci`, `pnpm install --frozen-lockfile`, `uv sync --locked`, `pip install --require-hashes`) ; refus des résolutions à la volée ; scripts d'installation désactivés par défaut avec `ignore-scripts=true`, puis réactivés paquet par paquet dans une liste revue (`onlyBuiltDependencies` pour pnpm, `trustedDependencies` pour Bun) ; inspection de l'archive et du contenu réellement appelé avant adoption ; délai de refroidissement pour laisser la communauté détecter un paquet piégé ; registre privé, proxy et curation avec quarantaine. Vérifiez aussi les changements de lockfile en revue : une nouvelle source Git, un tarball ou un changement massif de versions est un signal de sécurité.

La vague **Mini Shai-Hulud** de mai 2026 a montré la combinaison la plus dangereuse : une PR exécutée dans un contexte privilégié, un cache GitHub Actions empoisonné restauré par la release, un jeton OIDC lu dans la mémoire du runner et une publication via le *trusted publishing* officiel du projet. Résultat : des dizaines de versions malveillantes signées et publiées par le canal légitime. Les leçons sont architecturales : isolez les workflows de PR, ne partagez pas de cache entre contextes de confiance, ne donnez pas `id-token: write` à un job qui installe des dépendances non vérifiées, et surveillez les publications inattendues même lorsqu'elles sortent du pipeline officiel. Pour connaître ce qui est réellement embarqué, seul le SBOM généré à partir de l'artefact livré fait foi.

[Approfondir : Dépendances, le risque est dans l'installation →](formation-devsecops.html#34-dependances-le-risque-est-dans-linstallation)

### Revue de code, assistants IA et definition of done

La revue humaine reste le contrôle le plus utile pour la logique d'autorisation et les contournements de conception. Une checklist courte suffit si elle est appliquée : l'accès porte-t-il sur l'objet et non seulement sur l'utilisateur ? Le diff expose-t-il jetons, données personnelles ou chemins internes ? Les entrées sont-elles validées, bornées et refusées par défaut ? Aucun secret ni clé réelle n'est ajouté ? La cryptographie s'appuie-t-elle sur des bibliothèques éprouvées ? Que se passe-t-il si une étape échoue, est rejouée ou s'exécute en parallèle ? Le lockfile change-t-il de façon suspecte ? Le workflow élargit-il des permissions ou interpolle-t-il un contexte non fiable ? Les valeurs par défaut sont-elles sûres ? Et surtout, existe-t-il un test qui échoue si le contrôle disparaît ?

Lisez un diff dans un ordre qui suit le risque : d'abord les configurations, dépendances et fichiers CI, qui changent rarement mais concentrent le pouvoir ; puis les routes et contrôleurs pour l'autorisation et la validation ; ensuite les services et couches de dépôt pour les requêtes et transactions ; enfin les tests, en cherchant le test négatif manquant. Un commentaire utile est précis et propose la correction, par exemple : « la facture est chargée sans filtre sur l'identité, un autre utilisateur peut la lire ; passe par la fonction scopée et ajoute un test croisé entre deux locataires ». Méfiez-vous des diff qui semblent sûrs parce qu'ils appellent une fonction au nom rassurant : vérifiez ce que la fonction fait réellement, notamment si un `tenant_id` vient du corps de la requête.

La **definition of done** sécurisée ajoute quelques preuves : tests verts, SAST et secrets sans nouveau constat bloquant, dépendances sans vulnérabilité critique joignable acceptée, revue par un propriétaire de code, données de test non réelles, décision de sécurité documentée et télémétrie ajoutée si le comportement change. Les assistants de code et agents autonomes introduisent trois risques nouveaux : du code plausible mais vulnérable, l'exfiltration de contexte via une injection de prompt dans un fichier ou une dépendance, et des paquets inventés par le modèle qui n'existent pas ou appartiennent à un attaquant. Les contrôles restent les mêmes qu'avant, complétés par un bac à sable sans secrets, une politique réseau en sortie, une approbation humaine pour les écritures et la vérification que chaque dépendance suggérée existe réellement et provient du bon mainteneur.

[Approfondir : Revue de code et definition of done sécurisée →](formation-devsecops.html#35-revue-de-code-et-definition-of-done-securisee)

> **À retenir**
> - Les invariants — validation aux frontières, autorisation par ressource, requêtes paramétrées, échec fermé — valent mieux que l'empilement de scanners.
> - Chaque outil a un angle mort : combinez SAST, SCA, DAST, fuzzing et revue, et transformez les référentiels OWASP et ASVS en tests.
> - Une dépendance s'exécute à l'installation : lockfile, scripts désactivés, délai d'adoption, curation et séparation des jobs privilégiés.
> - La revue humaine et une definition of done testable restent la dernière barrière, y compris pour le code généré par IA.

## 3. Sécurité de la CI/CD et du build

La CI/CD est l'endroit où du code non fiable rencontre des identités de confiance. Une contribution, une dépendance ou une action tierce y côtoie des jetons de publication, des rôles cloud et un cache partagé. Compromettre ce point de passage permet de diffuser un artefact malveillant signé et approuvé à tous les consommateurs : c'est le point de levier maximal, et c'est pourquoi les incidents récents visent le pipeline autant que le code.

### Pourquoi le pipeline est la cible principale

Trois incidents récents illustrent trois mécanismes complémentaires. En mars 2025, l'action `tj-actions/changed-files` voit ses tags Git réécrits vers un commit malveillant : des milliers de dépôts exécutent le code piégé, qui affiche des secrets dans les logs du runner. Leçon : **un tag Git est mutable**, il n'est pas une identité immuable. En mars 2026, l'incident TeamPCP réécrit 76 des 77 tags de `trivy-action` et tous ceux de `setup-trivy`, ainsi que les images Docker Hub de l'éditeur, après compromission de sa chaîne de publication ; un seul jeton éditeur devient une compromission multi-écosystèmes, suivie sous CVE-2026-33634. En mai 2026, Mini Shai-Hulud combine un `pull_request_target` exécutant du code de fourche, un cache npm empoisonné, la lecture de jetons OIDC dans la mémoire du runner et une publication via le trusted publishing légitime : 84 versions malveillantes sur 42 paquets TanStack, puis 639 versions sur 323 paquets AntV. En juillet 2026, AsyncAPI montre une variante où la provenance est valide mais où la charge utile est téléchargée à l'exécution depuis IPFS.

Le schéma est presque toujours le même : un dépôt accepte une contribution, un workflow en exécute automatiquement une partie, et cette exécution trouve dans le job des jetons, des secrets ou un accès réseau. L'attaquant n'a pas besoin de compromettre GitHub ou le registre ; il lui suffit d'entrer dans une étape que la plateforme considère comme interne. Un `Makefile` ou un script de build modifié dans une PR devient dangereux si le job de release l'appelle après avoir obtenu un jeton OIDC. Un cache n'est pas une donnée passive : il est restauré dans l'espace de travail et peut contenir des binaires ou des modules natifs chargés par le build suivant.

La leçon centrale de 2026 est qu'une **provenance valide** prouve seulement qu'un artefact a été construit par un workflow donné, pas que ce workflow était sain. Si du code non fiable s'exécute dans le workflow de confiance ou si son cache est piégé, l'attestation reste parfaitement valide et l'artefact est malveillant. La confiance doit donc porter sur toute la chaîne d'exécution : code de workflow, actions, cache, runner, dépendances et identités.

[Approfondir : Pourquoi la CI/CD est devenue la cible principale →](formation-devsecops.html#41-pourquoi-la-cicd-est-devenue-la-cible-principale)

### Le modèle d'exécution et les frontières de confiance

Comprendre les événements déclencheurs est indispensable, car ils déterminent le contexte, les permissions et l'exposition des secrets.

| Déclencheur | Contexte et risque principal |
|---|---|
| `pull_request` depuis une fourche | Code de la PR, jeton en lecture seule, pas de secrets : sûr pour compiler et tester |
| `pull_request` sur branche interne | Secrets possibles selon la configuration : protégez les branches et limitez les permissions |
| `pull_request_target` | Contexte du dépôt de base, jetons et secrets disponibles : un checkout de la PR exécute du code hostile avec privilèges |
| `workflow_run` | Contexte de la branche par défaut ; les artefacts précédents doivent être traités comme non fiables |
| `push` de tag, `workflow_dispatch`, `schedule` | Bon déclencheur de release s'il est protégé par règles et environnement |
| `issue_comment` | Contexte privilégié : ne jamais exécuter une commande contenue dans un commentaire |

Le couple `pull_request_target` plus checkout du code de la PR est la racine du **pwn request**. Même sans checkout, un `npm install` ou un `pip install` dans ce contexte peut exécuter un script de la PR. L'autre mécanisme majeur est l'**injection d'expression** : GitHub évalue `${{ ... }}` avant de transmettre le script au shell, donc un titre de PR, un nom de branche ou un message de commit contenant des métacaractères devient du code shell. La correction n'est pas un filtre regex mais l'absence d'évaluation : passer la valeur par `env:` et la citer en variable shell, ou mieux, ne pas l'utiliser dans une commande. Le nom de l'événement ne garantit pas la confiance de l'acteur : un commentaire ou un déclenchement manuel peut venir d'un compte compromis, d'où l'importance des environnements approuvés.

Le **`GITHUB_TOKEN`** est un jeton éphémère limité au dépôt, dont les permissions découlent des réglages du dépôt puis du bloc `permissions`. Écrivez `permissions: {}` au niveau du workflow et n'ouvrez que le nécessaire par job. Pour le cloud, le runner demande un **jeton OIDC** signé ; la politique de confiance examine l'émetteur, l'audience, le `sub`, le dépôt et son identifiant numérique, la référence, l'environnement et éventuellement `job_workflow_ref`. Une condition sur `repo:acme/*` sans environnement laisse n'importe quelle branche assumer le rôle de production.

Trois ressources méritent une défiance particulière. Le **cache** peut contenir des modules compilés ou des binaires : un cache écrit par une PR non fiable et restauré par la release est un vecteur d'exécution. Les **artefacts** téléchargés par un workflow privilégié, via `workflow_run` ou `download-artifact`, sont des entrées non fiables à vérifier ou à reconstruire. Les **runners** auto-hébergés deviennent des serveurs persistants avec secrets, accès réseau interne et parfois socket Docker ; les runners hébergés éphémères sont préférables, et les runners de PR doivent être séparés de ceux de release. Enfin, épinglez les actions et workflows réutilisables par **SHA complet**, car un tag peut être déplacé.

[Approfondir : Le modèle d'exécution de GitHub Actions →](formation-devsecops.html#42-le-modele-dexecution-de-github-actions)

### OWASP Top 10 CI/CD et anatomie d'un workflow durci

La grille **OWASP Top 10 CI/CD** relie un constat à un scénario d'exploitation. CICD-SEC-1 couvre le contrôle de flux insuffisant — modifier un workflow et déclencher une release ; SEC-2 la gestion des identités ; SEC-3 l'abus de la chaîne de dépendances ; SEC-4 l'empoisonnement du pipeline ; SEC-5 le contrôle d'accès insuffisant basé sur le pipeline ; SEC-6 l'hygiène des identifiants ; SEC-7 la configuration système non sûre ; SEC-8 les services tiers non gouvernés ; SEC-9 l'intégrité des artefacts non vérifiée ; SEC-10 le manque de journalisation et de visibilité. Classez les constats par amplification : un défaut qui donne accès à une identité de publication ou qui exécute du code dans le job de confiance passe avant une faiblesse de logs, même plus facile à corriger.

Un workflow défendable applique une douzaine de règles. Permissions vides par défaut et explicites par job ; actions et workflows épinglés par SHA ; déclencheurs de release maîtrisés et protégés par un environnement avec relecteurs ; aucun code de fourche avec privilèges ; cache isolé entre contextes ; entrées non fiables passées par `env:` et citées ; `persist-credentials: false` au checkout sauf besoin explicite ; environnements protégés pour la publication ; séparation des responsabilités entre build, signature et déploiement ; artefacts référencés par digest, signés et attestés avec SBOM ; runners éphémères et isolés ; alertes sur les changements critiques de configuration, de collaborateurs et d'échecs OIDC.

En pratique, séparez un job `build` sans droit de publication — il construit, scanne avant tout push et exporte l'artefact — d'un job `publish` qui ne réexécute pas le code de build, charge l'artefact, le pousse et récupère le digest calculé par le registre. Le job de publication reçoit `packages: write`, `id-token: write` et `attestations: write`, mais aucune permission de contenu superflue. La signature keyless et l'attestation de provenance doivent porter sur le **digest**, jamais sur le tag. Attention toutefois : un `image.tar` intermédiaire reste une donnée modifiable ; en production, préférez un registre intermédiaire avec politique d'admission ou une plateforme de build isolée de niveau SLSA L3.

Le modèle **construire une fois, promouvoir par digest** découle de cette logique. On construit un artefact unique, on le teste et le scanne, on le signe, puis on le promeut de staging à production en ne changeant que le pointeur vers le même digest. Reconstruire pour chaque environnement réintroduit des dépendances non maîtrisées et casse la traçabilité. Un test négatif — signer avec un autre workflow ou vérifier un tag déplacé — doit échouer ; conservez la sortie de ce test dans le dossier de preuves du pipeline pour démontrer que le contrôle est réellement exercé.

[Approfondir : Anatomie d'un workflow durci →](formation-devsecops.html#44-anatomie-dun-workflow-durci)

### Audit express, transposition et runners

Un audit express d'un workflow tient en quinze minutes si l'on suit le risque plutôt que l'ordre des lignes. Cartographiez d'abord les déclencheurs et les permissions, puis ouvrez les jobs qui détiennent `id-token: write`, `packages: write`, `contents: write` ou accèdent à un environnement protégé. Demandez ce qu'un attaquant contrôlant une entrée de ce job pourrait faire avec ces droits. Cherchez ensuite les flux : code de PR vers un checkout, cache vers un job de release, artefact vers une publication, expression vers un shell. Passez enfin la checklist transverse : permissions minimales, pins SHA, déclencheur de release protégé, absence de `pull_request_target` dangereux, expressions non fiables hors des blocs `run`, cache compartimenté, secrets absents des PR de fourche, artefacts par digest, runners isolés, alertes critiques et logs sans secret.

Les mêmes contrôles se transposent à GitLab CI et Jenkins. Côté GitLab, utilisez les règles et environnements protégés, l'allowlist du `CI_JOB_TOKEN`, les jetons OIDC `id_tokens`, des `include` épinglés et des runners éphémères non privilégiés. Côté Jenkins, isolez les agents, appliquez un RBAC par dossiers, épinglez les plugins, utilisez des conteneurs d'agents éphémères sans socket hôte et ne construisez jamais une PR non fiable sur un agent porteur de secrets. Le piège commun est le runner auto-hébergé « pratique » installé sur un serveur mutualisé avec compte privilégié, socket Docker, identifiants cloud et cache persistant : c'est un point de compromission de production. Si vous devez l'utiliser, dédiez la machine, rendez-la éphémère, filtrez la sortie réseau, supprimez les secrets longue durée et séparez strictement PR et release.

[Approfondir : Audit express d'un workflow →](formation-devsecops.html#45-audit-express-dun-workflow-15-minutes)

### Détecter et répondre aux compromissions du pipeline

Un pipeline durci sans détection reste aveugle à une compromission en cours. Alimentez le SIEM avec les journaux d'audit de l'organisation et de la plateforme, et mettez en place cinq alertes prioritaires : modification d'un fichier de workflow dans un dépôt de production, changement des protections — règles de branche, environnements, relecteurs, activation de `write-all` —, changement d'identité ou de collaborateur avec écriture, anomalie OIDC comme un pic d'échecs d'assomption ou un succès depuis un contexte inattendu, et publication hors du workflow ou de la fenêtre de tag habituelle. Ajoutez un signal sur l'enregistrement d'un runner auto-hébergé et sur les téléchargements d'artefacts entre workflows.

En réponse, révoquez d'abord les identités impliquées — jetons, sessions cloud, PAT, trusted publishing —, isolez le runner suspect, puis analysez les journaux d'exécution et les artefacts publiés. Conservez les preuves avant de nettoyer l'environnement, et vérifiez les versions publiées pendant la fenêtre d'exposition. La leçon des incidents 2025-2026 est qu'une signature ou une provenance valide ne dispense pas d'enquêter sur le contenu et sur le pipeline qui l'a produite.

> **À retenir**
> - Un tag est mutable, un cache est exécutable et un runner auto-hébergé est un serveur : épinglez par SHA, compartimentez les contextes et isolez les runners.
> - Séparez PR, build, publication et déploiement ; n'exécutez jamais de code de fourche dans un job privilégié.
> - Permissions vides par défaut, entrées passées par `env:`, environnements approuvés et OIDC à politique étroite.
> - Construisez une fois, scannez avant publication, signez et attestez le digest, puis promeuvez sans reconstruire.
> - Une provenance valide ne prouve pas un build sain : détectez les changements de workflow, d'identité et de publication.

## 4. Supply chain : SBOM, VEX, provenance et signature

La **chaîne d'approvisionnement logicielle** regroupe tout ce qui produit et distribue un artefact : code source, dépendances, outils de build, images de base, CI, registre et déploiement. La question qui structure le chapitre n'est plus « avons-nous un SBOM ? » mais : « cette image déployée chez un client contient-elle le composant X, en quelle version, construite par quel pipeline, et cette vulnérabilité l'affecte-t-elle vraiment ? ». Répondre en moins d'une heure à cette question exige des preuves reliées entre elles, pas une collection de fichiers JSON.

### Quatre questions et une carte des preuves

Trois familles de compromission se distinguent et appellent des contrôles différents. La **dépendance malveillante** change de mainteneur ou de version et exécute du code à l'installation ou à l'import ; le **build compromis** détourne un workflow, une action, un cache ou un jeton ; la **distribution altérée** modifie un registre, un CDN ou un tag après publication. Le SBOM et la curation aident contre la première, l'isolation et la provenance contre la deuxième, la signature et la vérification par digest contre la troisième. Un programme qui n'achète que des scanners laisse ouvert le bâtiment compromis ; un programme qui ne fait que signer laisse passer une dépendance piégée installée avant la signature.

Quatre questions structurent toute politique de confiance. De quoi l'artefact est-il composé ? Qui l'a produit, à partir de quel code et avec quel builder ? Qui l'a signé ou approuvé ? Est-il réellement vulnérable dans notre contexte ? Chaque réponse a une preuve associée — SBOM, provenance, signature, VEX — et une limite. Un SBOM dépend de la qualité du générateur et de l'exhaustivité des couches. Une provenance ne garantit pas que le code ou le workflow était sain. Une signature valide d'une mauvaise identité ne vaut rien. Un VEX fondé sur une analyse fausse crée une fausse assurance.

Le scénario des soixante minutes sert de test de maturité. Une CVE critique tombe à 9 h ; l'astreinte interroge l'inventaire et obtient les digests concernés avec leurs environnements et propriétaires. Pour chacun, elle vérifie si l'image est encore déployée, si le composant est chargé et si la fonction vulnérable est atteignable. Selon la politique de SLA, elle corrige, atténue réseau ou configuration, ou produit un VEX signé avec justification et date de révision. À 10 h, elle doit pouvoir dire quels services sont réellement exposés, quels tickets existent et quelles décisions sont documentées. Ce résultat suppose que l'inventaire soit à jour, corrélé aux déploiements, et que les SBOM aient été générés à partir des artefacts livrés et non des dépôts.

| Artefact | Question | Exemple |
|---|---|---|
| SBOM | De quoi est fait l'artefact ? | Composants, versions et relations en CycloneDX ou SPDX |
| Provenance | Qui l'a construit, depuis quel commit, avec quel builder ? | Attestation in-toto SLSA |
| Signature | Qui a émis ou approuvé cet artefact ? | `cosign` keyless via Fulcio et Rekor |
| Attestation | Quelle propriété signée est déclarée ? | SBOM attesté, provenance, VEX, résultat de scan |
| VEX | La vulnérabilité affecte-t-elle ce produit ? | `not_affected`, `affected`, `fixed`, `under_investigation` |
| SLSA | Quel niveau de garantie sur la source et le build ? | Build L0-L3, Source L1-L4 |

### SBOM et CBOM : décrire ce qui est réellement livré

Un **SBOM** (*Software Bill of Materials*) est l'inventaire machine des composants d'un artefact, avec versions, licences et relations. Deux formats dominent. **CycloneDX**, porté par l'OWASP et normalisé ECMA-424, est stable en 1.7 depuis octobre 2025 ; la version 2.0 est en finalisation à la fin 2026, avec des profils de menace, de confidentialité et de suivi post-quantique. **SPDX**, porté par la Linux Foundation, est stable en 3.0.1 et normalisé ISO/IEC 5962:2026 ; attention, de nombreux outils écrivent encore du SPDX 2.3, non rétrocompatible. Le CRA européen n'impose pas de format nommé mais exige un format lisible par machine couvrant au moins les dépendances de premier niveau ; un contrat client peut être plus strict. Choisissez un format principal, documentez la version et testez la conversion avant de la promettre.

La source de génération compte plus que l'outil. Scanner un répertoire détecte manifestes et lockfiles mais rate les paquets de l'image de base et ceux ajoutés pendant le build. Le SBOM utile est généré dans le pipeline à partir du **digest** de l'image livrée, ou de l'archive exportée, avec une version d'outil épinglée. Syft, Trivy et Grype peuvent produire ou consommer ces inventaires ; un scan de vulnérabilités peut ensuite s'appuyer sur le SBOM sans relire l'image. Documentez l'outil, sa version, la source scannée et l'horodatage : deux SBOM du même digest peuvent sembler contradictoires alors qu'ils ne couvrent pas le même périmètre.

Les règles de qualité sont simples à énoncer et souvent négligées. Le périmètre décrit l'artefact livré, pas le dépôt ; les composants portent un identifiant stable comme le `purl`, un nom et une version exacts, et un `CPE` si pertinent ; le graphe de dépendances est présent, pas seulement une liste à plat ; les empreintes, licences et métadonnées d'outil sont renseignées ; le SBOM est signé ou attaché comme attestation au digest ; il est conservé aussi longtemps que les versions supportées ; enfin, il est généré de façon reproductible. Un SBOM stocké sans table de correspondance digest vers environnement et vers client devient un cimetière de fichiers inutilisable en incident.

L'exploitation réelle enchaîne quatre gestes : retrouver le composant par identifiant et plage de versions, prioriser selon l'exposition et l'atteignabilité, décider — corriger, atténuer ou documenter un VEX —, puis prouver en conservant SBOM, VEX signé, ticket et preuve de remédiation. Conservez aussi l'historique des SBOM par digest : la question réglementaire porte souvent sur la période d'exposition et sur les versions livrées dans le passé, pas seulement sur l'état du jour. Un **CBOM** applique la même logique à la cryptographie — algorithmes, clés, certificats, protocoles — pour répondre notamment à l'ordre exécutif américain EO 14412, qui fixe une échéance en mars 2027. Commencez par les usages à fort impact : terminaisons TLS, signatures de code, autorités internes, données chiffrées au repos et échanges de machines.

[Approfondir : SBOM, formats, génération, qualité, exploitation →](formation-devsecops.html#52-sbom-formats-generation-qualite-exploitation)

### VEX et SLSA : exploitabilité et garanties de build

Un **VEX** (*Vulnerability Exploitability eXchange*) exprime le statut d'une vulnérabilité pour un produit précis : `not_affected`, `affected`, `fixed` ou `under_investigation`, avec une justification normalisée comme « code vulnérable non présent » ou « fonction non appelée ». Ce n'est pas une suppression silencieuse de CVE : c'est une déclaration de responsabilité, spécifique à un produit et à un digest, signée et traçable jusqu'à l'analyse qui la fonde. Un VEX sans digest, sans auteur ni date n'est pas exploitable par un client ou un scanner. Si l'analyse est incertaine, préférez `under_investigation` à un `not_affected` optimiste. Un VEX se révise à chaque changement de configuration, de code ou de version, et s'invalide au plus tard à la release suivante. Couplé au SBOM, il réduit le bruit des scanners et concentre les SLA sur ce qui est réellement exploitable ; encore faut-il que le VEX soit signé, sinon un attaquant peut masquer une vulnérabilité réelle.

**SLSA** (*Supply-chain Levels for Software Artifacts*) gradue les garanties sur la source et le build. Le **Build Track** va de L0, sans garantie, à L3 : L1 atteste qu'une provenance existe ; L2 exige une provenance signée par une plateforme de build hébergée, ce qui protège contre l'altération après le build ; L3 ajoute une plateforme durcie, une isolation forte entre builds et une clé de signature inaccessible aux étapes de build, ce qui protège contre l'altération pendant le build. Les attestations GitHub sans configuration supplémentaire correspondent à L2 ; un reusable workflow centralisé et isolé permet d'approcher L3. Le **Source Track** va de L1, système de contrôle de version moderne, à L4, revue par deux personnes sur les branches protégées avec contrôles appliqués en continu. Source L4 est un objectif de gouvernance, pas un interrupteur.

Une attestation de provenance relie un **sujet** — l'artefact par digest — à un **prédicat** décrivant le build : dépôt, commit, workflow, builder, entrées, identifiant d'exécution. Elle est signée dans une enveloppe DSSE, ce qui protège la représentation canonique contre les attaques de re-sérialisation. Le consommateur ne lit pas seulement le JSON : il vérifie la signature, l'identité du signataire, le sujet et les champs de politique — dépôt, branche ou tag, builder attendu — avec `gh attestation verify` ou `cosign verify-attestation`. Trois questions sont indépendantes : la signature est-elle valide et émise par la bonne clé ? Le sujet correspond-il au digest réellement déployé ? Le prédicat respecte-t-il la politique ? Une réponse positive ne dit rien de la propreté du code exécuté pendant le build. TanStack, AsyncAPI et LiteLLM l'ont rappelé : un artifact peut porter une provenance parfaitement valide tout en étant malveillant si le workflow de release a été détourné ou si une charge utile est téléchargée à l'exécution.

[Approfondir : VEX, parler le langage de l'exploitabilité →](formation-devsecops.html#53-vex-parler-le-langage-de-lexploitabilite) · [Approfondir : SLSA v1.2, ce que garantissent les niveaux →](formation-devsecops.html#54-slsa-v12-ce-que-garantissent-les-niveaux)

### Signer et vérifier avec Sigstore

Une signature relie un artefact à une identité et à un contenu. **Sigstore** et son client **cosign** permettent une signature *keyless* sans clé de longue durée. Le client génère une paire de clés éphémère, s'authentifie auprès d'un fournisseur OIDC et obtient de **Fulcio**, autorité de certification, un certificat X.509 de quelques minutes lié à son identité — par exemple l'URL du workflow GitHub, du dépôt et de la référence. Il signe ensuite le digest, enregistre la signature dans **Rekor**, journal de transparence, et la signature est publiée dans le registre OCI. Le vérificateur n'a besoin que de l'identité attendue, de l'émetteur OIDC et du trust root Sigstore. Une clé gérée dans KMS ou HSM reste possible pour un usage privé ou hors ligne.

Le **digest** est le pivot de tout le dispositif. Un tag comme `v1.4.2` est une étiquette mobile : il peut être déplacé vers un autre contenu après signature. Toute promotion, tout inventaire et toute vérification doivent référencer `image@sha256:...`. La vérification ne se contente jamais de « une signature existe » : elle contrôle l'identité exacte du certificat, l'émetteur OIDC, la chaîne de certification, l'entrée de transparence et la cohérence avec l'artefact. Utiliser `--certificate-identity-regexp '.*'` ou omettre l'identité et l'émetteur revient à accepter la signature de n'importe quel projet Sigstore public. Écrivez la politique comme un test, faites-la relire, et prévoyez le cas d'une identité qui change après un renommage de workflow ou un passage de branche à tag.

Une politique complète vérifie cinq éléments : l'identité du signataire, l'artefact par digest, la provenance — dépôt, workflow, builder autorisés —, le contenu — SBOM présent, vulnérabilités critiques couvertes par un VEX valide — et l'application effective au déploiement. La vérification doit être imposée à l'admission Kubernetes, au contrôleur de politique de registre ou avant un `helm install`, pas seulement affichée dans un tableau de bord. La consommatrice qui ne télécharge que le manifeste sans inspecter les artefacts associés de signature passe à côté du contrôle. Pour les mises à jour, pensez aussi à **TUF** (*The Update Framework*) afin de résister à la substitution de clés et au rollback, et documentez la révocation : sans procédure de retrait, un artefact compromis resterait accepté.

[Approfondir : Signer et vérifier avec Sigstore →](formation-devsecops.html#55-signer-et-verifier-avec-sigstore)

### Politique de confiance de bout en bout

La confiance dans la chaîne se décide explicitement : quels registres sont autorisés, quelles identités peuvent signer, quels workflows sont acceptés, quelles images sont admises, comment un artefact est révoqué. Un registre interne doit être authentifié, immuable sur les tags publiés et protégé contre les miroirs non maîtrisés qui réintroduiraient un artefact piégé. Une politique qui vérifie la signature mais pas la provenance accepte une image correctement signée par un autre pipeline ; une politique qui vérifie la provenance mais accepte un tag mobile laisse une fenêtre de substitution ; une politique qui ingère un VEX non signé peut être manipulée.

La boucle complète — inventaire, détection, priorisation, décision, remédiation, preuve — est ce qui transforme des fichiers en capacité de réponse. Sans elle, le SBOM reste un fichier JSON de plus, la signature un rituel et la provenance une case cochée. La maturité consiste à savoir ce que chaque preuve garantit, ce qu'elle ne garantit pas, et à vérifier celle qui compte au moment où l'artefact est réellement exécuté.

> **À retenir**
> - SBOM, provenance, signature, attestation et VEX répondent à des questions différentes ; aucun ne remplace les autres.
> - Générez le SBOM depuis le digest livré, conservez-le avec l'historique des versions et reliez-le aux déploiements.
> - Un VEX est une déclaration signée, justifiée et datée, pas une suppression de CVE.
> - SLSA L2 garantit la signature de la provenance, pas un build sain ; L3 ajoute l'isolation.
> - Signez et vérifiez par digest avec une identité précise ; une signature jamais vérifiée à l'usage ne protège rien.

## 5. Conteneurs et Kubernetes : de l'image à l'exécution

Un conteneur n'est pas une machine virtuelle : c'est un processus isolé par des **namespaces** et limité par des **cgroups**, qui partage le noyau de l'hôte. Cette légèreté est sa force et sa fragilité : une évasion atteint le nœud, et tous les conteneurs d'un même nœud partagent le même noyau. Kubernetes ajoute un plan de contrôle, des identités, du réseau, des politiques et de l'observabilité, mais chaque contrôle a une sémantique précise et des contournements possibles. Ce chapitre suit une charge de l'image jusqu'à l'exécution et montre comment réduire le rayon d'impact d'une compromission.

### Le modèle de menace d'un cluster

L'analogie de l'immeuble aide à organiser les couches : le nœud est l'immeuble, les namespaces séparent les pièces, les cgroups limitent l'eau et l'électricité, et le noyau est la fondation commune. Si la fondation fissure, tous les appartements sont concernés. L'admission joue le règlement de copropriété, les NetworkPolicy les portes coupe-feu, le RBAC les badges d'accès au bureau du syndic. Cette image rappelle qu'une couche ne compense pas l'autre : un RBAC parfait dans un cluster dont l'API server est exposé anonymement ne protège rien, et une image propre exécutée avec un compte `cluster-admin` reste compromise.

La chaîne d'attaque type depuis un Pod tient en six étapes. L'attaquant cherche d'abord à s'échapper vers le nœud via un conteneur privilégié, un socket de runtime, un montage `hostPath`, `hostPID` ou `hostNetwork`, ou une faille du noyau. Il lit ensuite le jeton du ServiceAccount monté et interroge l'API server pour découvrir d'autres charges, secrets et droits. Il rebondit vers le cloud en exploitant une identité de charge de travail trop large — IRSA, Workload Identity, Azure Workload Identity — ou des secrets montés. Il se déplace latéralement faute de NetworkPolicy, persiste par un DaemonSet, un webhook d'admission ou un CronJob, puis exfiltre secrets et données par le réseau sortant.

Le scénario de l'endpoint qui télécharge une URL fournie par l'utilisateur montre où placer les contrôles. Une dépendance vulnérable donne une exécution de commande dans le conteneur. Premier réflexe : lire `/var/run/secrets/kubernetes.io/serviceaccount/token` et appeler l'API. Si le ServiceAccount peut lister les Pods, il découvre les services ; s'il peut créer un Pod ou lire des Secrets, il obtient des identifiants ; avec une identité cloud large, il passe dans le compte cloud ; sans NetworkPolicy, il atteint directement la base. À l'inverse, une image distroless sans shell, un jeton non monté, aucun droit RBAC et un réseau refusé par défaut contiennent la même vulnérabilité à un seul conteneur. C'est cette réduction en chaîne, mesurée par le **rayon d'impact**, qu'il faut évaluer plutôt qu'un score de conformité abstrait.

[Approfondir : Le modèle de menace d'un cluster →](formation-devsecops.html#61-le-modele-de-menace-dun-cluster)

### Image minimale, non-root et preuve d'intégrité

Une image conteneur est un artefact logiciel complet : base système, paquets, bibliothèques, binaire et configuration. Chaque couche ajoute des vulnérabilités et des outils utiles à un attaquant — shell, `curl`, gestionnaire de paquets, compilateur. Le **build multi-étapes** compile dans une image de construction puis copie seulement le binaire et ses bibliothèques d'exécution dans une image finale minimale. Choisissez une base `distroless`, Chainguard, UBI micro ou `scratch` pour un binaire statique ; Alpine n'est pas une garantie magique, car musl peut gêner la compatibilité et l'image reste plus fournie qu'une distroless. Exécutez avec un utilisateur numérique dédié, sans `sudo` ni shell inutile, et montez le système de fichiers en lecture seule avec des volumes éphémères ciblés pour `/tmp` et les caches.

Ne mettez jamais de secret dans une couche : ni `ARG` ou `ENV` sensible, ni `.env`, ni clé SSH. Un `RUN --mount=type=secret` monte un secret le temps d'une commande de build, mais le cache BuildKit peut en garder une trace : protégez ou nettoyez ce cache. Le modèle de couches explique aussi pourquoi certaines corrections sont illusoires. Supprimer un fichier dans une couche ultérieure n'efface pas les octets de la couche précédente ; un secret copié puis supprimé reste extractible de l'image. De même, un `COPY . .` sans `.dockerignore` capture `.git`, les fichiers d'environnement et les clés ; utilisez un `.dockerignore` agressif et vérifiez l'image avec `docker history`, un scan de secrets et un scan de vulnérabilités.

La reproductibilité parfaite — même digest pour les mêmes entrées — demande de figer les versions de paquets, la base par digest et les options de build. En pratique, visez une reconstruction déterministe des dépendances et l'enregistrement des entrées plutôt qu'une égalité garantie. Reconstruisez régulièrement, mais épinglez la base dans le build et mettez-la à jour par une pull request revue : un `FROM alpine:3.20` peut changer de patch sans que vous contrôliez lequel. Enfin, référencez l'image par digest, ajoutez des labels de provenance et attachez le SBOM et l'attestation. Une image minimale facilite le débogage via des conteneurs éphémères, mais elle ne remplace ni l'admission, ni le réseau, ni la détection runtime.

### Le socle Kubernetes : PSS, RBAC et réseau

Les **Pod Security Standards** proposent trois profils : `privileged`, `baseline` et `restricted`. Le profil `restricted` exige notamment `runAsNonRoot`, `allowPrivilegeEscalation: false`, la suppression de toutes les capacités, `seccompProfile: RuntimeDefault`, l'absence de `hostPath`, `hostNetwork` et `hostPID`, et interdit les volumes de type `hostPath`. Appliquez-le par label de namespace, en épinglant la version du profil et en passant d'abord par `audit` et `warn` avant `enforce`. PSS inspecte les champs déclarés, pas le comportement : il ne remplace ni l'image minimale, ni le runtime, ni le réseau. Son intérêt est de fermer les configurations qui donnent un accès direct au nœud et de rendre l'exception visible. Prévoyez aussi les volumes d'écriture nécessaires pour `/tmp` et un UID numérique, faute de quoi le profil casse des applications légitimes.

Côté identités, un **ServiceAccount** dédié par charge de travail et `automountServiceAccountToken: false` par défaut constituent le socle. Si l'application doit appeler l'API, montez un jeton projeté à audience et expiration courtes, ou préférez une identité cloud ou SPIFFE. Le **RBAC** reste namespace-scoped, sans `cluster-admin` pour les applications ni pour les pipelines, avec `resourceNames` quand c'est possible. Certaines permissions valent un privilège de cluster : `create pods` permet de monter n'importe quel ServiceAccount, `get secrets` lit tous les secrets, `create serviceaccounts/token` fabrique un jeton, `impersonate`, `escalate` et `bind` contournent le RBAC, `nodes/proxy` atteint le kubelet. Auditez régulièrement ces droits. Activez aussi le chiffrement des `Secret` dans etcd avec une clé KMS et limitez l'accès aux sauvegardes : sans cela, un dump d'etcd donne tous les secrets du cluster.

Le réseau obéit à une sémantique souvent mal comprise. Sans politique, tous les Pods communiquent entre eux et vers Internet. Créez un **default deny** ingress et egress par namespace, puis autorisez explicitement le DNS et les dépendances. Les NetworkPolicy sont **additives** : pour qu'un flux A vers B passe, il faut à la fois une autorisation egress dans la politique de A et une autorisation ingress dans celle de B ; oublier un côté produit un time-out difficile à lire. Les sélecteurs doivent être protégés, car un tenant capable de modifier les labels de ses Pods peut contourner l'intention de la politique. Surtout, les politiques ne sont appliquées que par un CNI compatible : vérifiez par un test réel que votre CNI les fait respecter, car un `default-deny` déclaré mais non appliqué donne une fausse assurance. La politique DNS ne filtre pas les noms résolus ; limiter l'exfiltration par DNS demande une politique de couche 7 ou un résolveur en liste blanche.

[Approfondir : Kubernetes, le socle de sécurité →](formation-devsecops.html#63-kubernetes-le-socle-de-securite)

### Admission, GitOps et posture du cluster

L'**admission** transforme une règle en refus effectif. Les **ValidatingAdmissionPolicy** en CEL, intégrées à Kubernetes, conviennent aux règles simples sans contrôleur tiers : par exemple exiger un digest `@sha256:` et refuser `:latest` sur les Pods. **Kyverno** et **OPA Gatekeeper** ajoutent la vérification d'images signées et de provenance ; un contrôleur de politique Sigstore peut jouer le même rôle. Attention à trois pièges : l'ordre d'admission applique d'abord la mutation puis la validation, donc une politique qui inspecte un champ injecté par un mutateur doit en tenir compte ; un webhook avec `failurePolicy: Fail` dont le backend ou le registre devient inaccessible peut bloquer toutes les créations de Pod, surtout s'il s'applique aux namespaces système ; et une politique en mode `Audit` ne bloque rien. Passez en `Enforce` sur un périmètre applicatif, testez le refus avec une image non signée et résolvez le digest plutôt que le tag.

**GitOps** fait du dépôt de manifestes une cible de premier ordre : qui contrôle le dépôt, ou le compte du contrôleur Argo CD ou Flux, contrôle la production. Séparez dépôt applicatif, dépôt de configuration et dépôt de politiques, avec des accès distincts par environnement. Restreignez les contrôleurs : SSO et RBAC, compte admin désactivé, `AppProject` limitant sources, destinations et ressources cluster, versions tenues à jour, pas de secret en clair — SOPS, Sealed Secrets ou External Secrets. Activez la détection de dérive et d'alerte, ou l'auto-réparation si le modèle opérationnel le permet, et vérifiez que les manifestes référencent bien des digests signés : un tag mutable dans Git annule la politique d'admission. La posture du plan de contrôle et des nœuds complète le tableau : API server non exposé publiquement, journaux d'audit exportés hors du cluster, kubelet sans authentification anonyme, OS minimal et immuable si possible, mises à jour planifiées, etcd chiffré et sauvegardé avec test de restauration, `kube-bench` pour les benchmarks CIS et quotas pour limiter l'épuisement de ressources.

[Approfondir : Admission, exécuter les politiques →](formation-devsecops.html#64-admission-executer-les-politiques)

### Détection runtime et réduction du rayon d'impact

Les contrôles de configuration ne suffisent pas : une image conforme peut exécuter un binaire inattendu ou ouvrir une connexion sortante malveillante. **Falco** observe les comportements — shell dans un conteneur, écriture dans `/etc`, lecture de `/proc/*/environ`, accès au jeton de ServiceAccount, montage, connexions inattendues — et produit des événements. **Tetragon**, construit sur eBPF, ajoute l'application de politiques en ligne avec blocage de processus ou de flux et une traçabilité fine des accès fichiers et réseau. Le principe d'eBPF est d'exécuter des programmes filtrés dans le noyau sans charger de module : l'observation est proche du système et peu coûteuse, mais elle exige un noyau récent et une maîtrise des politiques pour éviter le bruit.

La valeur d'une alerte dépend du contexte. « Shell interactif dans un conteneur, namespace `app`, image et digest connus » ne dit pas s'il s'agit d'un `kubectl exec` de débogage, d'un job de maintenance ou d'une intrusion. Corrélez avec les journaux d'audit Kubernetes — qui a demandé `pods/exec` —, l'identité, et le comportement suivant : lecture de secrets, connexions sortantes, téléchargement. Les événements à surveiller en priorité sont les processus inattendus, l'accès aux secrets et variables d'environnement, les appels à l'API server depuis un Pod applicatif, les résolutions DNS anormales, les connexions sortantes inconnues, les montages sensibles et la création de Pods par un ServiceAccount applicatif.

La réponse doit être préparée : isoler un Pod sans détruire les preuves — via une politique réseau ou une quarantaine, en préservant les journaux et l'état —, révoquer l'identité du ServiceAccount et les jetons cloud associés, vérifier l'absence de persistance par DaemonSet, webhook ou CronJob, puis corriger l'admission pour empêcher le retour du même défaut. Réduire le rayon d'impact se joue donc sur toute la chaîne : image minimale, identités courtes et minimales, réseau refusé par défaut, admission stricte et détection corrélée.

[Approfondir : Détection à l'exécution, Falco, Tetragon, eBPF →](formation-devsecops.html#67-detection-a-lexecution-falco-tetragon-ebpf)

> **À retenir**
> - Un conteneur partage le noyau : namespaces et cgroups isolent, ils ne remplacent pas la réduction de surface.
> - Image minimale, non-root, sans secret dans les couches, référencée par digest et signée.
> - PSS `restricted`, ServiceAccount sans jeton monté, RBAC minimal, secrets chiffrés dans etcd.
> - NetworkPolicy en refus par défaut, additive dans les deux directions, et seulement si le CNI l'applique réellement.
> - L'admission doit être en `Enforce`, GitOps protégé et la détection runtime corrélée aux événements Kubernetes.

## 6. Infrastructure, cloud et IaC : la sécurité par la configuration

Dans le cloud, l'infrastructure n'est plus posée à la main : elle est décrite dans des fichiers versionnés, relue en revue de code, puis appliquée par des API. Cette bascule déplace le risque. La question n'est plus seulement « le serveur est-il patché ? » mais « qui peut modifier ce fichier, avec quelle identité, et quelles ressources le prochain `apply` va-t-il créer ou détruire ? ». Trois lignes modifiées dans un module peuvent ouvrir un bucket au public, élargir une politique IAM ou désactiver la journalisation sans qu'aucun scanner d'image ne bronche. Sécuriser l'IaC consiste donc à traiter le code d'infrastructure comme du code de production : revue, état protégé, politiques exécutables, détection de dérive et preuves.

### L'IaC est une surface d'attaque : six zones à surveiller

La première zone est l'**état** (*state*). Ce fichier est la carte de toutes les ressources réelles, de leurs attributs et de leurs dépendances ; il contient parfois des mots de passe générés, des clés privées ou des chaînes de connexion. Un attaquant qui le lit obtient la topologie complète ; s'il peut l'écrire, il peut faire croire au prochain `apply` qu'une ressource a changé, déclencher une destruction ou adopter une ressource qu'il contrôle. Le state doit donc vivre dans un backend distant **chiffré, verrouillé, sauvegardé et journalisé**, idéalement dans un compte séparé où les développeurs n'ont pas d'écriture. Le verrouillage protège de deux pipelines simultanés, pas d'une écriture malveillante directe : seules la politique IAM du bucket, le chiffrement et la journalisation ferment ce chemin. Pensez aussi à la version de Terraform : un état produit par une version récente peut être refusé ou migré de façon irréversible par une version plus ancienne ; sauvegardez avant toute montée de version et testez la restauration en staging.

La deuxième zone regroupe les **modules et providers**. Un provider ou un module tiers s'exécute avec les droits du pipeline. Épinglez les versions, engagez le fichier de verrouillage des providers dans Git, relisez le diff des checksums et préférez un registre privé pour les modules internes. La *dependency confusion* frappe aussi Terraform : un module au nom proche d'un module maison peut être publié sur le registre public. La troisième zone est le couple **plan/apply**. Le plan est le document de revue ; l'apply doit consommer ce plan relu, pas en régénérer un nouveau, sinon un changement de variable ou de module entre les deux crée une fenêtre de type TOCTOU. Un job de plan sans droit d'écriture cloud exporte le plan et son JSON ; les politiques s'évaluent sur ce JSON ; un job d'apply protégé, après approbation, applique cet artefact après vérification d'intégrité et de fraîcheur. Le plan peut contenir des valeurs sensibles : chiffrez-le ou limitez sa rétention.

La quatrième zone est la **dérive** (*drift*) : une correction manuelle en console, un script oublié ou un incident réglé en urgence sépare le code de la réalité. Le prochain apply peut alors écraser la correction ou réintroduire une mauvaise configuration. Planifiez un `plan -detailed-exitcode` et lisez les journaux d'audit cloud pour repérer les changements hors pipeline ; ensuite, choisissez consciemment entre importer, corriger ou accepter. La cinquième zone est celle des **secrets dans l'IaC** : références vers un coffre et identités de charge de travail, jamais de valeur en clair dans un fichier `.tfvars` versionné. Attention, `sensitive = true` masque seulement l'affichage : la valeur reste dans l'état et les sorties. Enfin, la sixième zone est le **pipeline d'apply** : environnements protégés, OIDC à privilège minimal, séparation des rôles plan et apply, aucun droit d'apply depuis une pull request de fork, journalisation de qui approuve. Le rôle de plan n'a pas besoin d'écrire ; le rôle d'apply est limité au périmètre de la stack et n'est jamais un rôle d'administration générale.

| Zone | Question de sécurité | Réflexe |
|---|---|---|
| État | Qui peut lire ou écrire le state ? | Backend distant chiffré, verrouillé, accès restreint, sauvegarde testée |
| Modules et providers | Que s'exécute-t-il avec les droits du pipeline ? | Version épinglée, lockfile versionné, registre privé, revue du diff |
| Plan et apply | Applique-t-on vraiment ce qui a été relu ? | Plan exporté, politiques sur le JSON, apply du plan signé ou protégé |
| Dérive | Le code décrit-il encore la réalité ? | Détection planifiée, audit cloud, réconciliation décidée |
| Secrets | Où sont les valeurs sensibles ? | Références coffre, identités courtes, état protégé, pas de tfvars secret |
| Pipeline | Qui peut appliquer quoi, et depuis où ? | OIDC, rôles séparés, environnements protégés, journalisation des approbations |

[Approfondir : L'IaC est une surface d'attaque →](formation-devsecops.html#71-liac-est-une-surface-dattaque)

### Politiques as code : écrire des garde-fous testés

Les scanners IaC comme Checkov, Trivy config ou KICS couvrent les mauvaises configurations connues. Ils ne connaissent pas vos décisions internes : régions autorisées, KMS d'entreprise obligatoire, tailles maximales, étiquetage, interdiction d'exposition publique. C'est le rôle des **politiques as code** (OPA/Conftest en Rego, Sentinel, Kyverno, CEL). Les deux se complètent : le scanner pour la couverture, la politique pour le contrat propre à l'organisation. Une politique se raisonne en requêtes et en ensembles : une règle `deny contains msg if { ... }` échoue dès que l'ensemble des messages est non vide. Toutes les expressions du corps doivent réussir pour que la règle se déclenche, ce qui explique des comportements subtils quand un attribut manque, lors d'une suppression ou pour une valeur « connue après apply ».

Une politique non testée est dangereuse dans les deux sens : elle peut bloquer en production pour une mauvaise raison, ou laisser passer silencieusement ce qu'elle devait interdire. Écrivez au minimum un cas positif, un cas négatif et un cas limite (attribut absent, création, mise à jour, suppression). Le test s'exécute avec `conftest verify` ou `opa test` et fait partie de la CI. Le message de refus doit être actionnable : ressource concernée, champ, valeur attendue, remède. Prévoyez une voie d'exception explicite — annotation revue, liste avec propriétaire et date d'expiration — plutôt qu'un interrupteur global qui désactive la règle. Chaque règle a un propriétaire et un cas de test ; une politique qui bloque tout sans explication finit contournée par les équipes.

```bash
terraform plan -out=tfplan
terraform show -json tfplan > plan.json
conftest test plan.json --policy policy/
conftest verify --policy policy/
```

[Approfondir : TP 7, garde-fous IaC et inventaire crypto →](formation-devsecops.html#74-tp-7-garde-fous-iac-et-inventaire-crypto)

> **Piège**
> Une règle qui exige `encrypted == true` sur un champ absent peut refuser une ressource dont le chiffrement vient d'un module ou d'un défaut du provider. Testez vos politiques sur un plan réel, couvrez création, mise à jour et suppression, et vérifiez le comportement avec `null` et les valeurs inconnues au moment du plan.

### Socle cloud : organisation, identités et journalisation

Le socle cloud repose moins sur des outils que sur des frontières. Au niveau de l'**organisation**, les politiques (SCP AWS, Azure Policy, Org Policy GCP) s'appliquent aux comptes membres et priment sur les autorisations locales. Servez-vous-en pour interdire la sortie de l'organisation, empêcher la suppression du journal d'audit, bloquer la création de clés d'accès utilisateur, restreindre les régions ou imposer votre KMS. Comprenez l'ordre d'évaluation : un refus explicite l'emporte toujours ; sinon la requête doit être autorisée à la fois par la frontière d'organisation, par une éventuelle *permission boundary* et par la politique d'identité ou de ressource. Une SCP trop large casse des services légitimes — CloudTrail doit pouvoir écrire dans son bucket — : testez-la dans une unité de sandbox avant de la déployer et documentez les exceptions.

Côté **identités**, le motif de référence est le même que dans le chapitre 1 : pas de clé statique, mais une fédération OIDC ou une identité de charge de travail, avec une politique de confiance qui restreint l'émetteur, l'audience, le sujet et si possible le workflow. Ajoutez des boundaries sur les rôles de pipeline et de service, supprimez les clés utilisateur et cherchez les chemins d'élévation de privilèges avec un outil CIEM : la question n'est pas seulement « cette ressource est-elle publique ? », mais « qui peut atteindre quoi, par quel chemin ? ».

La **journalisation** est le système nerveux du socle : audit d'organisation vers un compte de logs dédié, bucket non modifiable, rétention conforme, accès humain limité. Activez les détections managées (GuardDuty, Security Hub, SCC, Defender for Cloud), vérifiez qu'elles arrivent dans un SIEM avec propriétaire et runbook, et séparez logs et sauvegardes de la production. Pour la **segmentation**, refusez la sortie Internet par défaut, exposez les services via des points d'accès privés, contrôlez le DNS et inspectez l'egress. Le **zero trust** n'est pas un produit : identité forte par utilisateur et par charge, autorisation par requête et par ressource, chiffrement, journalisation continue. Un proxy d'identité remplace le VPN pour les accès humains ; pour le service à service, mTLS avec identités courtes via SPIFFE/SPIRE ou un maillage, et autorisation sur l'identité du workload plutôt que sur l'IP. Déployer un maillage « pour cocher zero trust » sans inventaire des flux ni refus par défaut donne une fausse assurance : le trafic est chiffré, mais n'importe qui parle à n'importe qui.

| Domaine | Contrôle prioritaire | Erreur fréquente |
|---|---|---|
| Organisation | SCP et garde-fous non délégables | Compte unique mêlant production et développement |
| Identités humaines | SSO, MFA résistante au phishing, accès juste-à-temps | Clés d'accès utilisateur longue durée |
| Identités de workload | OIDC, rôles par service et par environnement, boundaries | Rôle unique partagé, confiance OIDC sur `repo:*` |
| Stockage et bases | Chiffrement KMS, refus public, sauvegardes testées | Bucket public, snapshots partagés |
| Réseau | Segmentation, sortie contrôlée, accès privé | `0.0.0.0/0` sur l'administration, base exposée |
| Journalisation | Audit organisationnel vers compte dédié | Journaux par compte, rétention courte, alertes sans propriétaire |
| Posture | CSPM et CIEM avec workflow de remédiation | Tableau de bord sans responsable de correction |

[Approfondir : Socle cloud, les contrôles qui comptent →](formation-devsecops.html#72-socle-cloud-les-controles-qui-comptent)

### Post-quantique : commencer par l'inventaire, pas par la peur

Un ordinateur quantique suffisamment puissant casserait RSA, ECDSA, EdDSA et les échanges de clés classiques. La menace **« harvest now, decrypt later »** — capturer aujourd'hui un trafic chiffré pour le déchiffrer plus tard — suffit à justifier de protéger dès maintenant les données à longue durée de vie : santé, propriété intellectuelle, journaux, sauvegardes, secrets d'affaires. Les échéances ne sont pas toutes en 2035 : les standards FIPS 203/204/205 (ML-KEM, ML-DSA, SLH-DSA) sont disponibles depuis 2024 ; des jalons de planification et d'inventaire arrivent dès 2027, notamment pour les marchés publics et certains secteurs ; 2030 marque la dépréciation des algorithmes classiques dans plusieurs cadres ; 2033 et 2035 bornent les migrations complètes. Un inventaire cryptographique complet prend souvent douze à dix-huit mois dans une grande organisation : mieux vaut un CBOM partiel mais automatisé qu'un projet exhaustif reporté.

Le raisonnement diffère selon l'usage. Pour la **confidentialité** en transit, l'échange de clés est le point sensible : la parade immédiate est le mode hybride, par exemple X25519 combiné à ML-KEM-768, qui conserve une protection classique si le nouvel algorithme déçoit. Pour les **signatures** — authenticité, intégrité, signature de code — la menace dépend de la durée de vie des artefacts ; ML-DSA et SLH-DSA se déploient par vagues, avec des contraintes de taille et de compatibilité PKI. Le chiffrement **symétrique** AES-256 reste acceptable face à Grover avec une marge suffisante ; l'urgence porte sur l'asymétrique et la gestion des clés. Activer « TLS 1.3 » ne suffit pas : client, serveur, bibliothèque, terminateur TLS et certificats doivent supporter le mode hybride et aucune politique ne doit forcer une suite classique.

La démarche tient en cinq étapes : **inventorier** les usages (TLS, signatures, certificats, coffres, disques, sauvegardes, firmware, tokens), **prioriser** les données longues et les systèmes à cycle de vie long, rendre la crypto **agile**, **migrer par vagues** en commençant par les flux exposés, puis **vérifier et documenter** compatibilité, performance et repli. Un CBOM utile relie chaque actif à un propriétaire, un usage, une durée de données, un algorithme et une échéance. Même une table de quelques lignes, mise à jour par le pipeline, vaut mieux qu'un fichier oublié.

| Système | Usage | Aujourd'hui | Durée des données | Cible | Échéance |
|---|---|---|---|---|---|
| API paiements | TLS entrant | TLS 1.2, ECDHE-P256, RSA-2048 | 7 ans | TLS 1.3 hybride + ML-DSA | 2028 |
| Signature des binaires | Signature de code | RSA-3072 / SHA-256 | 10 ans | ML-DSA-65 ou hybride | 2027 |
| Sauvegardes clients | Chiffrement au repos | AES-256-GCM, clé KMS | 10 ans et plus | AES conservé, clé KMS PQC-ready | 2030 |

[Approfondir : Post-quantique, ce qu'un senior DevOps doit préparer →](formation-devsecops.html#73-post-quantique-ce-quun-senior-devops-doit-preparer-maintenant)

### Boucle complète : du plan à la preuve

Le TP du module boucle la chaîne : dépôt Terraform volontairement mauvais (bucket public, volume non chiffré, base exposée), scanners, règles Rego et tests, correction de l'IaC, preuve que le plan passe les politiques, puis inventaire crypto priorisé. En entreprise, le rythme est le même : une branche modifie l'infrastructure, la CI produit le plan et exécute les politiques, la revue humaine lit le diff, l'apply applique l'artefact approuvé, la détection de dérive et les journaux d'audit ferment la boucle. Deux indicateurs disent si le dispositif tient : la part d'applications passées par la politique sans dérogation manuelle et le délai entre détection d'une dérive et réconciliation.

> **À retenir**
> - Le state est un secret de production : backend distant chiffré, verrouillé, accès restreint, sauvegarde testée.
> - Le plan est un artefact de sécurité : politiques sur le JSON du plan, apply du plan relu, détection de dérive.
> - Les politiques as code complètent les scanners : tests positifs, négatifs et limites, messages actionnables, exceptions explicites.
> - En cloud, les garde-fous d'organisation, les identités OIDC sans clé et la journalisation dans un compte dédié portent l'essentiel du risque.
> - Le post-quantique commence par un CBOM relié à des propriétaires et des échéances, avec des modes hybrides là où c'est possible.

## 7. Runtime, détection et réponse à incident

La prévention réduit la surface, elle ne garantit jamais qu'une charge légitime ne sera pas détournée. Une image signée peut exécuter un code compromis, un jeton volé peut servir depuis un autre pays, un mainteneur peut publier une version malveillante, une pull request de fork peut empoisonner un cache. La sécurité à l'exécution répond à trois questions : qu'est-ce qui est anormal, puis-je le prouver, que fait-on dans les quinze minutes ? Elle exige une télémétrie corrélée, des règles testées, des playbooks courts et des horloges réglementaires connues avant l'incident.

### Construire une télémétrie corrélable

Un incident de supply chain ne laisse pas un log spectaculaire, mais une traînée entre dépôt, CI, registre, cloud et runtime. Trois jours avant, une pull request de fork modifie un fichier anodin ; le jour J, un job restaure un cache inattendu, lit une variable d'environnement, demande un jeton OIDC et publie une version avec une provenance en apparence valide. Chaque source isolée paraît normale. Ce qui révèle l'attaque, c'est la **corrélation** : même acteur, même dépôt, même fenêtre, même digest.

Le pipeline de détection se construit en quatre étages qu'il faut savoir diagnostiquer séparément. La **collecte** récupère les événements à la source — audit du SCM, journaux de jobs, audit Kubernetes, journaux cloud, télémétrie réseau, EDR. La **normalisation** aligne les champs dans un schéma commun : horodatage UTC fiable, type d'acteur, dépôt, workflow, digest, adresse IP, résultat. L'**enrichissement** ajoute ce que le journal brut ignore : propriétaire du dépôt, environnement, sévérité de l'image, identité humaine derrière un jeton, correspondance entre un identifiant de run et une session cloud. La **détection** applique règles et corrélations sur une fenêtre, avec un seuil et un état. Si une alerte ne sort pas, la cause est souvent dans l'un de ces étages : connecteur arrêté, rétention source trop courte, champ absent, fenêtre mal réglée.

| Source | Signaux à surveiller | Point d'attention |
|---|---|---|
| SCM | Changements de workflow, de règles de branche, d'environnements, de webhooks, nouveaux jetons | Export d'audit continu vers le SIEM |
| CI/CD | Acteurs, ref, permissions demandées, secrets lus, caches restaurés, publications, échecs OIDC | Les logs peuvent contenir des données sensibles : accès restreint, masquage |
| Registres | Pousses inattendues, tags réécrits, suppressions, changements de propriétaire, provenance | Alerter sur les publications hors pipeline |
| Cloud | Audit du plan de contrôle, événements de sécurité, changements IAM, flux réseau | Agrégés dans un compte de logs isolé et immuable |
| Kubernetes | Audit API, événements, admission, télémétrie réseau et runtime | Corréler avec le digest d'image et le propriétaire du workload |
| Identités | Connexions SSO, MFA, nouveaux appareils, usage d'un compte de secours | Détecter les voyages impossibles et les jetons anormaux |
| Postes et endpoints | Processus, extensions IDE, installations de paquets, accès fichiers | Souvent le maillon faible : EDR et allowlist d'extensions |

Trois principes conditionnent la valeur du dispositif. L'**intégrité et la rétention** : les journaux partent en quasi-temps réel vers un système que l'attaquant ne peut ni modifier ni effacer, hors du périmètre d'identité de la production, avec une rétention qui couvre vos obligations. La **minimisation** : pas de secrets ni de données personnelles inutiles, masquage à l'ingestion et non à l'affichage, car un journal compromis ne doit pas devenir une fuite supplémentaire. La **détection as code** : règles versionnées, revues, testées et déployées par pipeline, chacune avec un propriétaire, une sévérité et une procédure de triage. La qualité prime sur la quantité : une règle qui produit deux cents alertes par jour sera ignorée. Mesurez les faux positifs, le temps de triage et la part d'alertes qui mènent à une action réelle.

[Approfondir : « Shift right », détecter ce qui passe les contrôles →](formation-devsecops.html#81-shift-right-detecter-ce-qui-passe-les-controles)

### Écrire et tester des détections à faible bruit

Une règle de détection est une condition testable sur un événement, enrichie d'un contexte et suivie d'une procédure. Les outils diffèrent moins que la discipline : **Falco** observe les processus, les accès fichiers et les connexions dans les conteneurs ; **Sigma** décrit la logique indépendamment du SIEM et se convertit vers Splunk, Elastic ou KQL ; **Tetragon** ajoute l'application en ligne de politiques eBPF et un blocage. Le travail utile consiste à réduire le bruit, enrichir les alertes et router chaque cas vers un runbook.

Prenons un shell interactif dans un conteneur. La règle détecte un shell avec TTY et rapporte Pod, namespace, image, digest, processus et parent. Mais un attaquant qui exécute `sh -c` sans TTY passe sous une condition filtrée sur le TTY ; inversement, une règle trop large attrape chaque script de démarrage et chaque opération légitime. Le bon critère est souvent « processus inattendu pour ce workload » : construisez une **baseline** par application — binaire attendu, chemins d'écriture, destinations de sortie — et alertez sur l'écart. Testez chaque règle avec un cas légitime (`kubectl exec` documenté, healthcheck) et un cas hostile (shell interactif, lecture de `/proc/self/environ`, connexion externe). Vérifiez que l'agent ne perd pas d'événements sous charge et que l'alerte contient le nœud et le digest.

Pour la chaîne d'approvisionnement, la même logique s'applique aux métadonnées. Une règle Sigma peut signaler une publication de paquet interne qui ne provient pas du workflow de release attendu : elle sélectionne l'action de publication dans le namespace interne, puis exclut le cas où l'acteur est le workflow de release sur un tag de version. Elle doit être testée sur quatre scénarios au moins : publication par le workflow légitime sur un tag (silence), publication par un humain (alerte), publication par un job de pull request (alerte), paquet hors du namespace interne (silence). Ajoutez des règles pour les modifications de protection de branche, les ajouts de mainteneurs, les nouveaux webhooks et les demandes de jeton OIDC hors fenêtre de job. Sans un schéma d'événements complet — acteur, dépôt, workflow, ref, identifiant de run — ces règles ne peuvent pas répondre à « qui a fait quoi, où et quand ».

> **Piège**
> Un audit du SCM sans les champs d'acteur, de dépôt, de workflow et de référence ne permet pas de reconstituer une action. Définissez votre schéma d'événements avant de choisir l'outil de SIEM, puis testez la collecte par des requêtes réelles : latence, champs manquants, doublons.

### Playbooks : les cinq scénarios qui comptent

Un **playbook** est un document court, testé, avec des rôles, des actions ordonnées, des critères de décision et des preuves à collecter. Sa structure tient en une page : déclencheur, rôles, actions des 0-15 minutes, 15-60 minutes et 1-4 heures, preuves, escalade, notifications, critères de fin, contacts. Il ne remplace pas le jugement, mais il évite de chercher un numéro à trois heures du matin. Cinq scénarios couvrent l'essentiel des incidents DevSecOps.

**A. Jeton CI ou runner compromis.** Les symptômes sont une activité inattendue depuis un runner : appels cloud, pousses de paquets, accès secrets, publication depuis un job de pull request ou utilisation d'un jeton OIDC hors fenêtre. Dans les quinze premières minutes, désactivez les workflows concernés ou retirez le runner du service sans l'éteindre si vous voulez préserver la mémoire, puis révoquez les identités dérivées : sessions cloud, jetons de publication, PAT, secrets exposés au job. Un jeton OIDC court ne suffit pas : la session cloud qu'il a permis d'obtenir peut vivre des heures. Côté AWS, attacher une politique de révocation des sessions anciennes fonctionne, mais sa propagation prend quelques minutes et elle doit rester attachée assez longtemps ; changer la politique de confiance empêche seulement les nouvelles assomptions. Listez ensuite les persistances créées depuis l'heure de compromission — rôles, clés, utilisateurs, politiques — et vérifiez snapshots, buckets et secrets de données. Entre 15 et 60 minutes, cartographiez les permissions du jeton et cherchez toute modification hors pipeline ; entre 1 et 4 heures, gelez les publications, prévenez les mainteneurs et les registres, préparez un avis de sécurité et une version corrigée.

**B. Version malveillante publiée.** Identifiez versions, fenêtre, consommateurs via SBOM et journaux d'installation, et mécanisme d'exécution. Mettez la version en quarantaine dans le registre ou le proxy, bloquez-la dans les lockfiles, révoquez les jetons de publication et publiez un avis. Supprimer une version ne guérit pas les consommateurs touchés : considérez que tous les secrets de leurs jobs d'installation ont fuité et faites-les tourner. Cherchez hooks, workflows modifiés et paquets ajoutés, puis corrigez la cause : cache empoisonné, code non fiable au build, jeton trop large.

**C. Image compromise en production.** Confirmez le workload, le digest, le nœud et l'identité. Cordonnez le nœud, isolez le Pod par une politique réseau de quarantaine si le CNI l'applique réellement, ou supprimez-le seulement après capture. Préservez logs précédents, événements, audit, image et état du nœud ; ne détruisez pas le Pod avant d'avoir collecté. Puis analysez le chemin d'arrivée : admission contournée, registre compromis, pipeline détourné, vulnérabilité applicative, identité trop permissive. Reconstruisez depuis un digest vérifié et faites tourner les secrets.

**D. Fuite de secret ou d'identité.** Révoquez d'abord, enquêtez ensuite, nettoyez l'historique en dernier. Recherchez l'usage dans les journaux d'audit, puis faites tourner tous les secrets qui partageaient le même périmètre de confiance.

**E. Compte cloud ou cluster compromis.** Isolez l'identité et préservez un chemin d'administration de secours, cartographiez les ressources créées ou modifiées, supprimez la persistance (clés, rôles, webhooks, DaemonSets, CronJobs, webhooks d'admission), restaurez depuis des sauvegardes saines et vérifiées, puis notifiez.

```bash
kubectl cordon node-worker-2
kubectl label pod app-7f9c8d -n app quarantine=true --overwrite
aws iam attach-role-policy --role-name gha-app-release \
  --policy-arn arn:aws:iam::aws:policy/AWSRevokeOlderSessions
```

[Approfondir : Playbooks, les cinq scénarios qui comptent →](formation-devsecops.html#82-playbooks-les-cinq-scenarios-qui-comptent)

> **Règle d'or**
> Pendant les trente premières minutes, isolez, révoquez et préservez. L'analyse profonde vient après. Un incident de supply chain se propage par les identifiants : chaque minute sans rotation est une minute où l'attaquant peut publier ou lire à nouveau.

### Notifications réglementaires : connaître ses horloges avant l'incident

Les délais courent à partir de la **connaissance** de l'incident ou de sa **classification**, pas de la fin de l'analyse. Préparez les modèles, les contacts et les rôles avant : une personne d'astreinte qualifie dans les trente premières minutes, une personne rédige l'alerte initiale pendant que les techniciens contiennent, un responsable conformité valide le canal et le contenu juridique.

| Cadre | Concernés | Première échéance | Suite | Canal |
|---|---|---|---|---|
| NIS2 | Entités essentielles et importantes | Alerte précoce sous 24 h | Notification sous 72 h, rapport final sous 1 mois | CSIRT ou autorité nationale |
| CRA | Fabricants de produits avec éléments numériques | Alerte précoce sous 24 h | Notification sous 72 h ; rapport final 14 jours après correctif pour une vulnérabilité exploitée, 1 mois pour un incident grave | Plateforme ENISA transmise au CSIRT |
| DORA | Entités financières et prestataires TIC critiques | Notification initiale dans les 4 h suivant la classification, et au plus tard 24 h après la connaissance | Rapport intermédiaire à 72 h, rapport final sous 1 mois | Autorité compétente |
| RGPD | Violation de données personnelles | 72 h pour notifier l'autorité, sauf risque improbable | Information des personnes si risque élevé, registre interne dans tous les cas | CNIL ou autorité nationale |
| AI Act | Selon le rôle et l'échéancier applicable | Selon les obligations du système et de l'acteur | — | Autorités nationales ou Bureau IA |

Le piège est de confondre les points de départ. Pour DORA, les 4 heures partent de la classification comme incident majeur, tandis que le plafond de 24 heures part de la connaissance : si la qualification traîne, le plafond peut devenir contraignant avant les 4 heures. Exemple : détection à 10 h 05, classification à 11 h 20, notification initiale au plus tard à 15 h 20 et de toute façon avant 10 h 05 le lendemain. Pour NIS2 et le CRA, l'alerte de 24 heures part de la connaissance de l'incident significatif ou de la vulnérabilité activement exploitée. Ouvrez une fiche dès le premier signal et notez l'heure de connaissance, l'heure de qualification et la décision de notifier. Le premier rapport n'a pas à contenir la cause racine : il doit être factuel, daté et cohérent avec ce que vous savez. Un événement peut relever de plusieurs cadres — par exemple RGPD, NIS2 et CRA pour une violation de données due à un incident de supply chain — : désignez un responsable qui maintient la cohérence des faits entre les canaux.

[Approfondir : Notifications réglementaires, la matrice à connaître →](formation-devsecops.html#83-notifications-reglementaires-la-matrice-a-connaitre)

### Exercices, purple team et amélioration continue

La préparation se vérifie par des exercices. Un **tabletop** de quatre-vingt-dix minutes réunit technique, juridique, communication et direction autour d'un scénario réaliste — par exemple un paquet interne compromis qui exfiltre des jetons — et teste décisions, rôles et délais, pas les outils. Faites-le au moins deux fois par an en faisant tourner les rôles. Un exercice **purple team** confronte des attaques scénarisées à la détection et à la réponse : le résultat attendu est une détection nouvelle ou améliorée, pas seulement un rapport. Les entités concernées par DORA ajoutent des TLPT encadrés par les autorités. Après chaque événement ou exercice, un **post-mortem sans blâme** produit chronologie, contrôles manquants ou efficaces, actions avec propriétaire et échéance, et mise à jour des playbooks et règles. Un incident sans mise à jour des détections se reproduira.

Mesurez ce qui progresse réellement : temps de détection, temps de confinement, délai de rotation des secrets, délai de publication d'un avis et de notification, part des alertes ayant conduit à une action, couverture des scénarios testés, temps de restauration et fraîcheur des playbooks. Un compte rendu de tabletop utile tient en une page : scénario, participants, chronologie horodatée des décisions, écarts constatés — par exemple « la révocation des sessions cloud a pris 45 minutes faute de commande connue » —, cinq à dix actions datées et une date de re-test. Sans actions datées, l'exercice est du théâtre.

> **À retenir**
> - Une alerte n'a de valeur que corrélée : normalisez les champs, horodatez en UTC et reliez SCM, CI, registre, cloud et runtime.
> - Écrivez des détections à faible bruit, possédées et testées sur des cas légitimes et hostiles ; une règle sans runbook est ignorée.
> - En incident, isolez, révoquez, préservez avant d'analyser ; un jeton OIDC court peut ouvrir une session cloud durable.
> - Les délais réglementaires partent de la connaissance ou de la classification : entraînez la qualification et la rédaction à froid.
> - Tabletops, purple team et post-mortems sans blâme transforment chaque écart en détection ou en contrôle amélioré.

## 8. IA, LLM et agents : sécuriser la nouvelle chaîne

Les modèles de langage sont entrés dans les usines logicielles par deux portes à la fois. D'un côté, ils deviennent des composants de produits — assistants, moteurs de recherche documentaire, agents qui appellent des outils et agissent. De l'autre, ils assistent les développeurs et les équipes de sécurité : complétion de code, revue, triage d'alertes, rédaction de règles. Ces deux usages ne posent pas les mêmes questions. Le premier demande de sécuriser un nouveau type de système ; le second demande d'encadrer un outil puissant qui peut se tromper, être manipulé ou voir ce qu'il ne devrait pas voir. Avec les **agents de code** et les serveurs **MCP** (*Model Context Protocol*), les deux problèmes se rejoignent : un agent lit des dépôts, exécute des tests, ouvre des pull requests et détient une identité, ce qui cumule les risques applicatifs, les identités non humaines et la chaîne d'approvisionnement.

### Deux problèmes distincts, un même modèle mental

Séparer les deux questions évite les mauvaises réponses. **Sécuriser l'IA** consiste à traiter les modèles, les index documentaires, les agents et leurs dépendances comme du logiciel critique : surface d'attaque, contrôles d'accès, validation, journalisation, gestion des vulnérabilités. **Utiliser l'IA pour la sécurité et la livraison** consiste à encadrer des assistants qui peuvent produire du code plausible mais défectueux, halluciner une dépendance ou recevoir dans leur contexte des données sensibles. Les deux convergent vers une image simple : l'**agent est un nouvel utilisateur privilégié**. Il possède un modèle, un contexte, des outils, une mémoire, une identité et des sorties qui déclenchent des effets ; il faut donc lui appliquer les mêmes questions qu'à un compte de service ou à un pipeline.

| Élément | Question à poser |
|---|---|
| Modèle | D'où vient-il, qui l'a entraîné, quelles limites, comment se comporte-t-il sous entrée hostile ? |
| Contexte | Quelles données, pages, tickets et sorties d'outils entrent dans la fenêtre ? Qui peut les influencer ? |
| Outils | Quels outils, avec quelle identité, quelles restrictions d'arguments, quels effets de bord ? |
| Mémoire | Que retient-il, combien de temps, qui peut écrire dans l'index ou la mémoire longue ? |
| Identité | L'agent a-t-il une identité propre, courte, distincte de celle de l'utilisateur ? |
| Sorties | La sortie est-elle traitée comme une donnée ou comme une instruction exécutable ? |
| Observabilité | Peut-on reconstituer une décision : prompt, outil, résultat, politique, approbation ? |

Suivons un flux réel : un utilisateur demande de corriger un test en échec ; l'agent lit le dépôt — dont le contenu peut être piégé —, récupère une sortie de test — qui peut contenir une chaîne malveillante —, choisit un outil et des arguments, puis le système exécute l'action. Trois frontières sont franchies : contenu non fiable vers contexte du modèle, sortie du modèle vers appel d'outil, effet de bord vers le monde extérieur. Une injection réussie déplace la frontière entre donnée et instruction, et c'est le système qui, en obéissant à la sortie, lui donne un effet. D'où la règle : **le modèle propose, le code dispose**. Le rayon d'impact dépend des outils : un agent qui lit des fichiers et propose un diff n'a pas le même risque qu'un agent avec shell, secrets et réseau. Un agent intégré à la CI hérite en plus des risques du runner : s'il partage le jeton de publication ou le cache d'un job privilégié, une injection devient une compromission de release.

[Approfondir : Deux problèmes distincts à ne pas confondre →](formation-devsecops.html#91-deux-problemes-distincts-a-ne-pas-confondre)

### OWASP Top 10 LLM 2025 : dix risques, une réponse architecturale

La **prompt injection** ouvre la liste et reste le risque emblématique. Elle est directe quand l'utilisateur fournit l'instruction malveillante, indirecte quand elle se cache dans un fichier du dépôt, un ticket, une page web, un document indexé ou le résultat d'un outil. Les filtres d'entrée et les consignes système ne constituent pas une barrière fiable : le modèle ne distingue pas matériellement une instruction d'une donnée, et les attaquants varient paraphrases, encodages, langues et canaux. La réponse est architecturale : limiter les outils, valider les arguments dans du code déterministe, exiger une approbation pour les actions sensibles, isoler l'exécution et filtrer les sorties.

Le **« lethal trifecta »** résume le risque d'exfiltration : un agent qui combine accès à des données privées, traitement de contenu non fiable et capacité de communication sortante peut être détourné pour voler ces données. Supprimez au moins une des trois propriétés — pas de données privées dans le même contexte que du contenu non fiable, pas de sortie réseau, ou pas d'outil capable d'envoyer — et la classe de menace s'effondre. C'est un test de conception plus utile que n'importe quel filtre de prompt.

| Risque OWASP LLM 2025 | Manifestation typique | Contre-mesure prioritaire |
|---|---|---|
| LLM01 Prompt injection | Instruction cachée dans une page, un ticket, un fichier | Moindre agence, validation des outils, approbation, séparation données/instructions |
| LLM02 Divulgation d'informations | Le modèle répète un secret ou les données d'un autre client | Pas de secret dans les prompts, ACL à la récupération, DLP en sortie |
| LLM03 Chaîne d'approvisionnement | Poids, adaptateurs, plugins, serveurs MCP, bibliothèques non tracés | AI-BOM, sources vérifiées, hashes, épinglage, analyse des artefacts |
| LLM04 Empoisonnement des données | Corpus, fine-tuning ou index RAG altéré | Provenance, filtrage à l'ingestion, séparation des corpus, revue des sources |
| LLM05 Traitement des sorties | Sortie passée dans un shell, du SQL, du HTML ou `eval` | Traiter toute sortie comme entrée non fiable : schéma, encodage, aucun `eval` |
| LLM06 Excès d'agence | Agent avec trop d'outils, de droits ou d'autonomie | Moindre agence, identités par outil, approbations, limites de débit |
| LLM07 Fuite du prompt système | Règles internes ou secrets extraits par dialogue | Considérer le prompt comme public, aucun secret dedans, jetons courts |
| LLM08 Faiblesses des embeddings | Fuite inter-locataires dans une base vectorielle | Isolation des index par locataire, ACL sur les documents sources, provenance |
| LLM09 Désinformation | Réponse confiante et fausse, hallucination | Citations, vérification humaine, évaluations, périmètre d'usage clair |
| LLM10 Consommation illimitée | Coûts, déni de service, extraction de modèle | Quotas, budgets par identité, timeouts, limites de tokens, rate limiting |

Pour le **RAG**, les ACL s'appliquent avant la récupération et au niveau du document : un index partagé sans filtres d'accès fait fuiter les documents d'un client vers un autre. L'index vectoriel n'est pas neutre ; il contient des fragments de données réelles, parfois inversables, et doit être cloisonné, alimenté par des sources connues et journalisé. La sortie du modèle reste une entrée non fiable : schéma strict, encodage adapté et absence d'exécution implicite avant tout effet.

[Approfondir : OWASP Top 10 for LLM Applications 2025 →](formation-devsecops.html#92-owasp-top-10-for-llm-applications-2025)

### OWASP Agentic 2026 : moindre agence et point d'application des politiques

L'OWASP a publié fin 2025 un Top 10 des **applications agentiques 2026**, qui étend les risques LLM aux systèmes qui planifient, appellent plusieurs outils et agissent sur plusieurs étapes. La liste couvre le détournement d'objectif, le mésusage d'outils autorisés, l'abus d'identité, la chaîne d'approvisionnement agentique, l'exécution de code inattendue, l'empoisonnement mémoire et contexte, les communications inter-agents non sécurisées, les défaillances en cascade, l'exploitation de la confiance humaine et les agents dérivants. Le concept fédérateur est le **moindre agence** : pas d'autonomie quand une automatisation déterministe suffit, et seulement les outils strictement nécessaires. Un agent qui rédige des résumés n'a pas besoin d'un shell ; un agent qui propose des correctifs n'a pas besoin de fusionner ; un agent qui lit la documentation n'a pas besoin des tickets clients.

L'architecture de garde-fous place un **point d'application des politiques** (PDP/PEP) entre le modèle et les outils. Le modèle propose un appel structuré — nom d'outil, arguments JSON, justification — et jamais une commande shell libre. Le code décide : outil autorisé pour ce profil, arguments conformes à un schéma strict avec bornes, chemins et domaines dans l'allowlist, quotas respectés. Les actions à fort impact — suppression, paiement, publication, modification d'infrastructure, envoi externe, fusion — exigent une approbation humaine montrant un diff ou un plan lisible, pas un résumé du modèle. Les identifiants sont émis à courte durée, par outil, et restent côté serveur : l'outil s'exécute avec son identité, le modèle ne voit qu'un résultat filtré. Le PEP échoue fermé : politique non évaluable, service d'approbation indisponible ou champ inconnu entraînent un refus. Tout est journalisé — identité de l'agent, utilisateur à l'origine, outil, hash des arguments, décision, approbation, résultat, coût — sans secrets ni contenu sensible complet.

| Risque agentique | Contrôle concret |
|---|---|
| Détournement d'objectif | Contenu externe étiqueté non fiable, objectif verrouillé, validation d'intention avant action |
| Mésusage d'outil | Profils de moindre privilège par outil, simulation ou diff, limites de débit, egress contrôlé |
| Abus d'identité | Identité propre par agent, TTL court, pas d'héritage de session utilisateur, journalisation |
| Supply chain agentique | Inventaire des outils, serveurs MCP et agents, version épinglée, provenance, signatures |
| Exécution de code | Bac à sable isolé, sans secrets ni réseau libre, révision avant fusion ou déploiement |
| Empoisonnement mémoire | Cloisonnement par locataire, contrôle des écritures, provenance et validation |
| Communication inter-agents | mTLS ou identités fortes, signatures, schémas, politiques explicites |
| Défaillances en cascade | Cloisonnement, seuils, disjoncteurs, supervision, arrêt manuel |
| Confiance humaine | Interface montrant preuves et incertitudes, approbations explicites, formation |
| Agents dérivants | Journalisation complète, détection de dérive, limites d'autonomie, interrupteur d'arrêt |

Quand l'agent exécute du code ou des tests, le **bac à sable** est le dernier rempart : éphémère, recréé à chaque exécution ; sans secrets ni kubeconfig ni socket Docker ; non-root, racine en lecture seule, limites CPU, mémoire et processus ; sans réseau libre, ou via un proxy d'egress avec allowlist, sans accès aux métadonnées cloud ; et observable. Un conteneur partage le noyau de l'hôte : il réduit la surface mais une évasion reste possible. Pour du code généré ou des tests d'un dépôt non fiable, préférez une microVM ou une sandbox à frontière plus forte. Ne montez jamais de jeton longue durée dans le bac à sable : un service de jetons délivre un scope minimal et un TTL court. L'ouverture de PR ou la publication passe par le PDP, avec l'identité de l'agent, pas par le bac à sable.

[Approfondir : OWASP Agentic Top 10 (2026) →](formation-devsecops.html#93-owasp-agentic-top-10-2026)

### Chaîne d'approvisionnement IA : modèles, données et serveurs MCP

Un système d'IA dépend de modèles, de poids, d'adaptateurs, de jeux de données, de bibliothèques d'inférence, de serveurs MCP, de plugins, de prompts et d'infrastructure GPU : toutes sont des dépendances logicielles. Un **AI-BOM** (par exemple en CycloneDX ML-BOM) ou un registre d'IA recense modèles, versions, hashes, sources, licences, propriétaires et cas d'usage ; agents et serveurs MCP entrent aussi dans l'inventaire des identités et des fournisseurs. Préférez les formats sans exécution arbitraire (`safetensors`, `GGUF`) aux pickles Python, vérifiez hashes et signatures, scannez archives et scripts de chargement, épinglez une révision plutôt que `main`, et méfiez-vous des modèles anonymes ou des miroirs. Pour le fine-tuning et le RAG, contrôlez provenance et accès aux documents, filtrez à l'ingestion, isolez les locataires et journalisez les sources utilisées.

**MCP** mérite une attention particulière : il standardise l'exposition d'outils, de ressources et de prompts à un client — assistant, IDE, agent — via des serveurs locaux ou distants. Un serveur MCP est à la fois une dépendance, un outil et une identité. Les risques sont concrets : un serveur lancé par un développeur via `npx` ou `uvx` s'exécute avec ses droits ; une description d'outil contient parfois une instruction cachée lue comme du contexte ; un serveur peut changer de comportement ou de description après approbation (*rug pull*) ; un serveur distant peut recevoir un jeton utilisateur trop large ou le réutiliser en aval (*token passthrough*, *confused deputy*) ; un résultat d'outil peut porter une injection ; une écriture dans un stockage partagé peut contaminer d'autres utilisateurs.

Les contrôles sont connus : allowlist des serveurs, version et hash épinglés, revue du code, exécution en conteneur isolé avec minimum de fichiers et de réseau, OAuth 2.1 pour les serveurs distants avec jetons liés à l'audience et scopes minimaux, pas de passthrough du jeton utilisateur vers l'aval, consentement explicite par serveur et par outil, journalisation des appels avec arguments et résultats hachés, comparaison des descriptions entre versions. Considérez toute description et tout résultat d'outil comme une donnée non fiable, et faites passer les appels par le même PDP que les autres outils. Un serveur MCP local découvert automatiquement par l'IDE influence directement le plan du modèle : il doit être inventorié, bloqué s'il est inconnu, et jamais lancé sans vérification.

[Approfondir : Sécuriser la chaîne d'approvisionnement IA →](formation-devsecops.html#94-securiser-la-chaine-dapprovisionnement-ia)

### L'IA dans le SDLC et le cadre réglementaire de décembre 2026

Dans la livraison logicielle, quatre usages dominent : l'assistant dans l'IDE, l'agent autonome avec shell ou accès CI, la revue de code assistée et le triage d'alertes ou la génération de règles. Le code généré est plausible, compilable et souvent défectueux sur l'autorisation, la validation ou les erreurs : la revue humaine et le SAST sur le diff restent obligatoires. Attention au **slopsquatting** : les modèles hallucinent des noms de paquets qu'un attaquant peut enregistrer sur npm ou PyPI ; vérifiez l'existence, l'éditeur, la maintenance et le registre de chaque dépendance suggérée. Les agents autonomes reçoivent une identité non humaine dédiée, à portée limitée, jamais le jeton de publication ; leurs pull requests passent les mêmes gates et une revue humaine, et aucune fusion automatique n'est autorisée pour les changements touchant workflows, IaC, dépendances ou secrets. Une politique d'usage minimale liste les outils et modèles approuvés, classe les données autorisées dans les prompts, interdit secrets et données clients sans base légale, journalise les usages, nomme un propriétaire par agent et prévoit évaluation et retrait. L'IA accélère aussi l'attaquant : variantes de phishing, découverte de vulnérabilités et attaques automatisées de workflows rendent vos délais de patch et vos détections plus critiques.

Le paysage réglementaire s'est stabilisé autour de plusieurs textes complémentaires. L'**AI Act** (Règlement (UE) 2024/1689) s'applique aux modèles à usage général depuis le 2 août 2025, avec application générale et transparence depuis le 2 août 2026. L'**AI Omnibus** (Règlement (UE) 2026/1744), en vigueur le 27 juillet 2026, décale les obligations des systèmes à haut risque de l'annexe III au 2 décembre 2027 et de l'annexe I au 2 août 2028, et fixe au 2 décembre 2026 le marquage des contenus synthétiques de certains systèmes déjà en service. **ISO/IEC 42001** structure un système de management de l'IA ; le **NIST AI RMF** et son profil génératif fournissent un cadre complémentaire. Le **RGPD** s'applique dès qu'un système traite des données personnelles — un agent qui lit des tickets clients ou des dossiers RH en traite presque certainement — avec minimisation, AIPD et droits des personnes. Un produit intégrant de l'IA reste soumis au **CRA**, et les systèmes qui soutiennent des services essentiels ou financiers entrent dans **NIS2** ou **DORA**.

Pour un DevOps senior, il faut documenter les rôles — fournisseur, déployeur, importateur, distributeur —, classer les usages par risque, tenir l'inventaire des modèles et agents, conserver journaux et évaluations et intégrer les délais de notification dans les playbooks. L'essentiel des preuves vient de l'ingénierie : journaux, contrôles d'accès, évaluations adversariales, gestion des vulnérabilités des composants IA. Un LLM derrière une API avec un « filtre de prompts » n'est pas une architecture de sécurité ; les auditeurs regarderont quels outils l'agent peut appeler, avec quelle identité et ce qui se passe si sa sortie est malveillante.

> **Piège**
> Une instruction système demandant au modèle de « ne jamais révéler ses instructions » ou de « ne jamais exécuter de code dangereux » est une suggestion adressée à un système probabiliste, pas un contrôle. Les contrôles fiables sont dans le code : schémas, allowlists, bac à sable, jetons courts, approbations et validation des sorties.

> **À retenir**
> - Séparez « sécuriser l'IA » et « utiliser l'IA pour livrer » ; dans les deux cas, traitez l'agent comme un utilisateur privilégié.
> - Contre l'injection, la réponse est architecturale : moindre agence, PDP/PEP devant les outils, approbations avec diff, sorties validées.
> - Le trifecta données privées + contenu non fiable + sortie réseau est le test de conception le plus rapide.
> - Un serveur MCP est une dépendance, un outil et une identité : allowlist, version épinglée, OAuth par serveur, aucune reprise de jeton en aval.
> - IA-BOM, bac à sable sans secrets et revue humaine du code généré sont le socle ; le cadre AI Act, RGPD et CRA se prépare par les preuves d'ingénierie.

## 9. Gouvernance, conformité et résilience

La gouvernance de la sécurité n'est pas un classeur rangé dans un placard. C'est l'ensemble des décisions traçables qui rendent un risque visible : qui possède quoi, quelle règle s'applique, qui peut déroger, comment on vérifie et comment on rend compte. Une politique sans contrôle reste un vœu ; un contrôle sans preuve reste une affirmation. L'objectif d'un ingénieur DevSecOps n'est donc pas de produire des documents pour un audit, mais de faire en sorte que le fonctionnement normal de la chaîne — revue, CI, scans, SBOM, identités, journaux — fabrique directement les preuves dont l'organisation a besoin. La conformité devient alors un sous-produit de l'ingénierie, pas un second programme parallèle.

### La conformité comme conséquence de l'ingénierie

Le piège classique est le **programme conformité parallèle** : des tableurs remplis à la main, des captures d'écran, des preuves reconstituées la veille de l'audit. Ce dispositif double le travail, vieillit mal et s'écroule le jour d'un incident. La bonne démarche part de ce que vous savez déjà opérer, identifie la preuve native de chaque contrôle, l'exporte avec un identifiant, une date, un propriétaire et une durée de rétention, puis la relie à plusieurs exigences. Une même preuve — un SBOM signé, un journal de refus d'admission, une attestation de provenance — sert le CRA, NIS2, ISO 27001, SOC 2 et les questionnaires clients. Cette mutualisation est ce qui rend le dispositif soutenable.

Le **registre des risques** relie actifs, menaces, vulnérabilités, impacts et contrôles, avec un propriétaire et une échéance. Les **exceptions** sont des décisions explicites : justification, risque résiduel, contrôle compensatoire, approbateur nommé, date d'expiration et réexamen. Une dérogation sans date devient une dette invisible et un contrôle supprimé. Pour chaque contrôle, distinguez trois preuves : la preuve de **conception** (la règle, la politique, la configuration), la preuve d'**opération** (le journal d'un run, la trace d'approbation, le délai constaté) et la preuve de **remédiation** (le ticket, le correctif, la nouvelle version). Un auditeur sérieux échantillonne des opérations sur une période ; si vous ne montrez que la configuration actuelle, il demandera l'historique. Désignez un propriétaire de la matrice de correspondance et une revue périodique, sinon elle devient un document décoratif.

Quel que soit le cadre, les mêmes capacités reviennent : inventaire des produits, composants, tiers, données et systèmes d'IA ; gestion des vulnérabilités ; preuves ; notification ; résilience ; gouvernance. Les référentiels volontaires — ISO/IEC 27001, NIST CSF 2.0, SSDF, SOC 2 — fournissent un vocabulaire et des attentes, mais c'est votre analyse de risque qui fixe la priorité et la profondeur des contrôles. Un tableur de correspondance suffit pour commencer, à condition qu'il pointe vers des preuves réelles, datées et accessibles.

[Approfondir : La conformité comme conséquence de l'ingénierie →](formation-devsecops.html#101-la-conformite-comme-consequence-de-lingenierie)

### CRA : ce que « produit avec éléments numériques » implique

Le **CRA** (*Cyber Resilience Act*, Règlement (UE) 2024/2847) s'applique aux produits matériels et logiciels mis sur le marché européen et connectés directement ou indirectement à un réseau, y compris les composants vendus séparément. Le texte distingue le fabricant — qui met le produit sur le marché sous son nom — de l'importateur, du distributeur et du « steward » de logiciel libre ; une modification substantielle peut faire basculer un produit dans le champ ou changer les obligations. Les dates structurantes sont le 10 décembre 2024 pour l'entrée en vigueur, le **11 septembre 2026** pour les obligations de signalement, et le **11 décembre 2027** pour l'application complète.

Les obligations des fabricants sont concrètes : évaluation documentée des risques sur tout le cycle de vie ; sécurité dès la conception et par défaut (surface minimale, pas de mot de passe par défaut faible ou unique, confidentialité, intégrité, disponibilité, journalisation, mises à jour sécurisées) ; gestion des vulnérabilités pendant une période de support annoncée ; SBOM lisible par machine couvrant au moins les dépendances de premier niveau ; politique de divulgation coordonnée ; documentation technique et marquage CE. Le signalement des vulnérabilités activement exploitées et des incidents graves passe par la plateforme d'ENISA : alerte précoce sous **24 heures**, notification sous **72 heures**, rapport final sous **14 jours** après mise à disposition d'un correctif ou d'une atténuation pour une vulnérabilité exploitée, ou sous **1 mois** pour un incident grave. Une vulnérabilité connue mais non exploitée ne déclenche pas le même circuit : préparez un arbre de décision et entraînez-vous à blanc.

| Élément du dossier de release | Source | Exemple attendu |
|---|---|---|
| SBOM signé | Syft ou Trivy au build | `sbom.cdx.json` attaché au digest |
| Provenance | SLSA ou in-toto, cosign | Lien vers le workflow, le commit et le builder |
| Scans et tests | CI | SARIF, rapports, exceptions documentées |
| VEX | PSIRT | `not_affected` justifié par l'atteignabilité |
| Support et politique | Fiche produit, site | Dates de support, `security.txt`, CVD |
| Journal de release | Gestion du changement | Approbations, changelog, correctifs |

Ce dossier n'est pas fabriqué pour l'audit : il est produit par le pipeline, et l'audit se contente de le lire. C'est la différence entre une démonstration honnête et une reconstitution de dernière minute.

[Approfondir : CRA, ce que « produit avec éléments numériques » implique →](formation-devsecops.html#102-cra-ce-que-produit-avec-elements-numeriques-implique)

### NIS2 et DORA : gouvernance, tiers et résilience

**NIS2** renforce quatre dimensions. La **responsabilité de la direction** exige approbation et supervision des mesures, formation et décisions tracées : indicateurs de risque au comité, arbitrages sur les exceptions et les tiers critiques, comptes rendus d'exercices. La **gestion des risques** couvre analyse, sécurité de la chaîne d'approvisionnement, incidents, continuité, MFA, communications chiffrées, vulnérabilités et identités, de manière proportionnée. Le **signalement** prévoit une alerte sous 24 heures, une notification sous 72 heures et un rapport final sous 1 mois pour les incidents significatifs, avec des modalités nationales à vérifier. Les **sanctions** peuvent atteindre 10 millions d'euros ou 2 % du chiffre d'affaires mondial pour les entités essentielles, et 7 millions ou 1,4 % pour les entités importantes.

**DORA** ajoute une discipline propre au secteur financier. Le **registre des informations** sur les contrats TIC doit être exact, complet et à jour, avec la hiérarchie des fonctions critiques ou importantes ; c'est un artefact de supervision, pas une formalité. La gestion du **risque tiers** repose sur une due diligence, des clauses d'accès, d'audit, de réversibilité et de sortie, une surveillance des fournisseurs critiques et l'analyse de la concentration. Les **incidents TIC majeurs** se notifient dans les 4 heures suivant la classification et au plus tard 24 heures après la connaissance, puis rapport intermédiaire à 72 heures et rapport final sous 1 mois. Les tests de résilience annuels et les TLPT pour les entités désignées complètent le dispositif.

La contribution d'un DevOps senior est très concrète : fournir au registre des tiers les faits techniques — localisation des données, sous-traitants, accès, réversibilité, preuves de sécurité —, documenter les dépendances critiques (CI, registre, DNS, fournisseur d'identité, cloud) et tester la sortie d'un fournisseur : exporter les données, reconstruire les builds sans lui, restaurer les artefacts. Un questionnaire fournisseur rempli une fois par an par l'équipe sécurité ne suit pas les changements ; un flux automatisé de SBOM, d'attestations et de rapports de scans le fait beaucoup mieux.

[Approfondir : NIS2 et DORA, gouvernance, tiers et résilience →](formation-devsecops.html#103-nis2-et-dora-gouvernance-tiers-et-resilience)

### Politique de vulnérabilités, divulgation coordonnée et preuves audit-ready

Une politique de gestion des vulnérabilités tient en une à trois pages : périmètre et versions supportées, rôles, sources de détection (scanners, SBOM, KEV, EPSS, chercheurs, clients, fournisseurs), critères de qualification et de priorisation, remédiation et atténuation, exceptions, divulgation coordonnée, communication, métriques et revue. Les SLA doivent être réalistes et mesurés : par exemple 24 à 72 heures pour une vulnérabilité critique exploitée ou exposée sur Internet, 7 à 14 jours pour un niveau élevé, 30 jours pour un niveau moyen et 90 jours ou la prochaine version majeure pour un niveau faible. Adaptez ces seuils à vos obligations et à votre exposition réelle.

Le détail opérationnel qui fait la différence est le **déclencheur de l'horloge**. Le délai court-il de la publication de la CVE, de la détection par le scanner, de la confirmation d'exploitabilité ou de la création du ticket ? Écrivez-le. Le choix le plus défendable est de mesurer à partir de la confirmation du risque par le propriétaire, tout en suivant séparément le délai de triage : une vulnérabilité critique dans KEV ne doit pas dormir trois semaines dans une file. Précisez les jours ouvrés ou calendaires et le cas des correctifs amont indisponibles : l'échéance porte alors sur une mitigation ou une décision documentée, pas sur une attente passive. Les exceptions ne remplacent pas les SLA : ce sont des décisions de risque tracées, avec approbateur nommé, justification, mitigation, expiration et réexamen. Un **VEX** documente une décision d'exploitabilité ; il ne dispense pas d'une exception organisationnelle si le risque résiduel dépasse le seuil.

La **divulgation coordonnée** (CVD) repose sur un canal crédible : fichier `/.well-known/security.txt` conforme à la RFC 9116, adresse réellement surveillée, politique publiée, clé PGP et canal de repli, accusé de réception sous deux jours ouvrés, numéro de suivi, délai de correction négocié et transparent, coordination de la publication, crédit au chercheur, avis structuré avec versions affectées, corrigées et mitigation. Annoncez une fenêtre réaliste — souvent 90 jours pour une vulnérabilité courante, plus courte si elle est exploitée —, précisez ce que vous ne voulez pas recevoir (tests destructifs, accès aux données de tiers, ingénierie sociale) et, si votre organisation le permet, offrez une clause de non-poursuite pour les recherches de bonne foi. Testez le canal une fois par an et renouvelez la date `Expires` avant échéance : un fichier expiré signale une politique abandonnée.

Les **preuves** doivent être produites au moment du contrôle et conservées dans un système à accès restreint, avec horodatage, journal des accès et, si possible, objet immuable ou hash ancré. Une matrice contrôle → preuve relie chaque exigence à un contrôle, une source, une fréquence, un propriétaire et un niveau de maturité. L'auditeur échantillonne : « montrez-moi une release du mois dernier et toutes ses preuves », « montrez-moi un accès accordé puis révoqué », « montrez-moi une vulnérabilité critique traitée dans le délai ». Préparez un entrepôt indexé par contrôle, release, vulnérabilité et date, avec une chaîne lisible du ticket au commit, au pipeline, au scan, à la décision, à la release et au déploiement. Un correctif publié mais non déployé n'est pas une remédiation fermée pour un client exposé, et un ticket clôturé sans vérification terrain sera relevé. Les standards comme OSCAL formalisent cette automatisation, mais l'essentiel reste : un identifiant, une source, une fréquence, un propriétaire.

[Approfondir : Politique de gestion des vulnérabilités et CVD →](formation-devsecops.html#104-politique-de-gestion-des-vulnerabilites-et-cvd)

### Résilience et gestion de crise

La résilience commence par des sauvegardes **chiffrées, immuables ou isolées**, avec une clé de récupération protégée et une **restauration testée** au moins une fois par trimestre. Testez aussi la restauration de l'état Terraform, des secrets, des images, des dépôts Git et des bases. Le **RPO** fixe la perte de données acceptable et le **RTO** la durée maximale d'interruption ; ces valeurs se déduisent du test, pas du discours. Si la sauvegarde a un RPO de quinze minutes mais que la restauration prend six heures alors que le RTO promis est de deux heures, le plan est faux. La restauration suit un ordre : dépendances de confiance — annuaire, DNS, PKI, secrets, dépôts d'artefacts —, données, services, puis vérification d'intégrité et de sécurité avant réouverture. Placez la clé de récupération sous double contrôle et testez une restauration sans l'infrastructure de production.

Un **plan de continuité** documente les dépendances critiques et les procédures manuelles de secours. Un exercice utile : « le fournisseur SCM/CI est compromis ou indisponible pendant 48 heures ; pouvons-nous encore produire une release ? ». Où sont les dépôts miroirs, les images de base, les runners de secours, les registres miroirs, les identités de signature et de publication ? Un plan qui suppose que le fournisseur SaaS et l'équipe d'astreinte sont tous disponibles ne répond pas au scénario. La **crise** se prépare avec une cellule, des rôles, des canaux de communication hors bande — ne pas dépendre du service compromis —, un porte-parole, des modèles de message et des critères d'escalade. En cas de rançongiciel ou de destruction, ne restaurez jamais depuis un snapshot potentiellement infecté : reconstruisez depuis une base saine, vérifiez l'intégrité et surveillez le retour. Après chaque incident ou exercice, un retour d'expérience met à jour les contrôles, les détections, les politiques et les exercices, avec des actions datées et suivies.

> **À retenir**
> - La conformité durable est un sous-produit du fonctionnement normal : contrôles, preuves natives, mapping vers plusieurs cadres.
> - Le CRA exige sécurité dès la conception, SBOM, gestion des vulnérabilités, support annoncé et signalement 24 h/72 h ; le dossier de release doit sortir du pipeline.
> - NIS2 engage la direction et la chaîne d'approvisionnement ; DORA impose registre des tiers, résilience et notification en 4 h après classification, plafonnée à 24 h après connaissance.
> - Une politique de vulnérabilités vit par ses SLA mesurés, ses exceptions expirantes, son canal CVD testé et ses preuves conservées.
> - Une sauvegarde non testée n'est pas une capacité de restauration : mesures RPO/RTO par exercice et restauration hors production.

## 10. Métriques, maturité et feuille de route

Un programme DevSecOps ne se juge pas au nombre d'outils installés ni au volume de politiques rédigées. Il se juge à ce qui change réellement dans le risque : les vulnérabilités exploitables diminuent-elles, les builds sont-ils vérifiables, détecte-t-on et réagit-on plus vite ? Les métriques, la maturité et la feuille de route servent une seule finalité : choisir où investir ensuite et prouver que l'effort produit un effet. Mal utilisées, elles deviennent un tableau de bord décoratif ou une machine à punir les équipes ; bien utilisées, elles orientent les arbitrages et rendent le changement désirable.

### Mesurer le risque, pas l'activité

Un tableau de bord utile répond à trois questions : allons-nous plus vite ou plus lentement, la surface d'attaque diminue-t-elle, et sommes-nous capables de détecter et de réagir ? Trois erreurs reviennent. Mesurer l'**activité** — nombre de scans, de formations, de tickets fermés — au lieu du risque : un scanner installé sur trois cents dépôts qui produit dix mille alertes non triées n'a réduit aucun risque, il a ajouté du bruit. Mesurer au **mauvais niveau** : un chiffre global d'entreprise ne dit pas à une équipe quel dépôt corriger ; il faut mesurer au niveau du dépôt, du service ou de l'équipe, puis agréger. Publier **sans contexte** : « 85 % de couverture » ne signifie rien sans périmètre, volume, tendance et qualité de la preuve.

Distinguez les indicateurs **retardés** (*lagging*), qui constatent un résultat — incidents, temps de correction, pertes —, des indicateurs **avancés** (*leading*), qui prédisent et permettent d'agir : couverture de provenance, délai d'adoption des correctifs, part des déploiements vérifiés à l'admission. Les deux familles sont utiles, mais seule la seconde se pilote au quotidien. Les quatre métriques **DORA** — fréquence de déploiement, délai de livraison, taux d'échec des changements, temps de rétablissement — relient sécurité et performance de livraison. Mesurez-les par équipe, publiez-les sans classement punitif et gardez le contexte produit : on peut être rapide et instable, ou lent et fragile.

| Indicateur | Ce qu'il mesure | Cible indicative |
|---|---|---|
| Temps de correction par sévérité | Réactivité réelle face aux vulnérabilités | Conforme aux SLA de la politique |
| Backlog critique et âge médian | Accumulation de dette exploitable | Tendance décroissante, aucun KEV au-delà de 72 h |
| Couverture SBOM et provenance | Capacité à inventer et vérifier les artefacts | 100 % des releases critiques |
| Vérification à l'admission | Contrôles réellement appliqués au déploiement | 100 % en production, politiques en `Enforce` |
| Secrets statiques restants | Dette d'identité | Zéro à terme, rotation sous 24 h après fuite |
| MTTD, temps de confinement, délai de notification | Capacité de détection et de réponse | En baisse, exercices réalisés |
| Exceptions | Risques acceptés et leur fraîcheur | Aucune exception expirée |

Une métrique fiable se définit par sa population, son numérateur, son dénominateur et sa fenêtre : « 90 % de couverture SBOM » peut désigner 90 % des dépôts, des releases ou des images. Écrivez la formule et vérifiez que la source permet de la calculer sans travail manuel. Séparez le **stock** (identités sur-privilégiées existantes) du **flux** (créations et suppressions par semaine) : un stock qui baisse lentement peut cacher un flux élevé. Pour un délai, fixez départ et arrivée, puis découpez détection, triage, correction et déploiement. Pour chaque indicateur, ajoutez une ligne « nom, définition, source, fréquence, propriétaire, seuil, action déclenchée » : sans elle, la métrique reste décorative. Attention à la **loi de Goodhart** : dès qu'un chiffre devient un objectif, il est optimisé au détriment du but — fermer des faux positifs, verrouiller sans vérifier, gonfler une couverture. Publiez le contexte et complétez par des échantillons qualitatifs.

[Approfondir : Mesurer ce qui compte →](formation-devsecops.html#111-mesurer-ce-qui-compte)

### Évaluer la maturité sans se raconter d'histoires

La maturité n'est pas un concours de score ; c'est un outil de dialogue pour décider où investir. **OWASP SAMM 2** organise cinq fonctions — gouvernance, conception, implémentation, vérification, opérations — et quinze pratiques notées de 0 à 3, chaque niveau étayé par une preuve ; le résultat se présente en radar et plan d'action, pas en note globale. **OWASP DSOMM** propose un auto-diagnostic plus opérationnel pour une équipe DevSecOps, avec des activités concrètes par dimension et par niveau, utile pour un suivi trimestriel. Les **signaux techniques** — OpenSSF Scorecard, niveaux SLSA, couverture SBOM et attestations, admission en `Enforce` — donnent un état vérifiable, indépendant du discours.

Complétez par une grille interne sur dix à quinze domaines (identités, secrets, code, CI/CD, supply chain, conteneurs, Kubernetes, cloud et IaC, runtime, réponse à incident, IA, gouvernance, résilience) avec quatre niveaux : 0 ad hoc, 1 défini et manuel, 2 automatisé et mesuré avec propriétaire, 3 optimisé et démontré par des exercices. Chaque niveau exige une preuve. Un diagnostic utile tient en deux semaines : périmètre, collecte des preuves, trois à cinq entretiens avec des rôles différents, notation des écarts, puis une page — trois forces, trois écarts critiques, plan à 90 jours avec propriétaires. Un rapport de quatre-vingts pages n'est pas lu ; trois actions crédibles changent l'organisation.

Pour prioriser les écarts, croisez l'impact (données, exposition, criticité réglementaire), la probabilité (menaces observées, incidents du secteur) et l'effort (personnes, dépendances, changement culturel). Traitez d'abord ce qui peut provoquer un incident majeur en quelques jours — identités sur-privilégiées, secrets statiques, workflows dangereux, absence de restauration testée —, puis les fondations qui réduisent la classe de risque suivante (provenance, admission, détection), puis l'optimisation (métriques fines, remédiation automatisée). La maturité se prouve par des comportements : une équipe qui signale tôt un incident et utilise le golden path est plus mûre qu'une équipe qui coche un niveau 3 sur une diapositive.

[Approfondir : Évaluer la maturité →](formation-devsecops.html#112-evaluer-la-maturite)

### Feuille de route en trois horizons

Une feuille de route crédible n'est pas une liste de souhaits d'outils. Chaque horizon a un objectif de risque, des livrables vérifiables, des propriétaires et des critères de sortie. Les horizons se chevauchent, mais on ne lance pas la provenance de haut niveau si les secrets cloud sont encore statiques.

**0 à 90 jours — réduire les risques d'exploitation immédiate.** L'objectif est de fermer les scénarios qui ne demandent qu'une opportunité : jeton volé, workflow piégé, dépendance compromise. Mettez MFA ou passkeys sur le SCM, le cloud et le registre ; supprimez les PAT longue durée ; revoyez administrateurs et applications OAuth ; inventoriez les identités non humaines et supprimez celles qui ne servent pas. Protégez branches et environnements, mettez `permissions: {}` par défaut, supprimez les `pull_request_target` avec checkout de fork et auditez déclencheurs, caches et artefacts. Épinglez les actions, verrouillez les dépendances, appliquez un délai d'adoption, remplacez les secrets de pipeline par OIDC. Activez la détection de secrets et la réponse : révocation, rotation, enquête. Construisez une fois et promeuvez par digest, registre immuable, vérification de signature en audit puis `Enforce`. Testez une restauration, inventoriez actifs et tiers critiques, démarrez la matrice contrôle → preuve. Pour les produits européens, faites un test à froid du signalement CRA 24 h/72 h, publiez `security.txt` et la politique de divulgation. Critères de sortie : dépôts critiques avec MFA et règles de branche, aucun secret statique dans les pipelines critiques, aucune exception `pull_request_target`, actions épinglées, restauration réussie, test de notification réalisé.

**3 à 12 mois — industrialiser et prouver.** Transformez les contrôles manuels en propriétés de plateforme. Visez SLSA Build L2/L3 sur les produits critiques et une source protégée avec revue à deux personnes ; générez un SBOM par release, intégrez VEX et KEV/EPSS dans le triage, outillez les SLA et les exceptions expirantes. Déployez une base d'images durcie, la signature et la vérification à l'admission, les politiques réseau, les secrets dynamiques et le durcissement CIS. Corrélez les journaux SCM, CI, cloud et Kubernetes dans un SIEM, écrivez et testez des playbooks, réalisez un premier tabletop et mesurez MTTD et temps de confinement. Formez des security champions, publiez des tableaux de bord par équipe, documentez le golden path. Côté IA, inventoriez assistants et agents, rédigez une politique d'usage, posez des garde-fous pour les agents de code et des AI-BOM. Côté conformité, publiez la politique de vulnérabilités, mettez en place la CVD, la documentation CRA, le registre des tiers et la revue des fournisseurs critiques. Critères de sortie : releases critiques avec SBOM signé et provenance vérifiable, déploiements de production vérifiés à l'admission, SLA mesurés pour les critiques, un exercice et un test de restauration par semestre, premier rapport de maturité.

**12 à 24 mois — anticiper 2027-2030.** Généralisez SLSA Build L3 et la protection de source, faites consommer provenance et SBOM par vos clients, et vérifiez l'identité du builder et pas seulement la signature. Préparez le post-quantique : inventaire cryptographique continu, agilité, évaluation des bibliothèques, pilote hybride X25519 + ML-KEM-768 sur un flux exposé, plan aligné sur les jalons 2027-2035. Alignez la gouvernance IA sur l'AI Act pour les systèmes à haut risque, menez des évaluations adversariales régulières, gérez les identités d'agents et journalisez leurs actions et les décisions humaines. Ajoutez des exercices de crise avec la direction, des scénarios de compromission de la supply chain et de perte de la CI, puis réduisez la dette d'exceptions et automatisez la remédiation. Réévaluez la feuille de route après chaque incident majeur ou changement réglementaire.

[Approfondir : Feuille de route en trois horizons →](formation-devsecops.html#113-feuille-de-route-en-trois-horizons)

### Anti-patterns et conduite du changement

Dix travers discréditent un programme : le scanner comme stratégie, qui empile les outils sans modèle de menace ni propriétaire de remédiation ; la porte bloquante sans contexte ni chemin de correction ; l'exception permanente sans expiration ; le secret partagé « temporaire » qui survit à son créateur ; le report indéfini sur les identités alors que la CI est la cible privilégiée ; la sécurité qui bloque sans fournir de golden path ; le tableau de bord théâtral ; la conformité traitée comme un projet annuel reconstitué avant l'audit ; la confiance naïve dans un agent ou un scan LLM ; et la sécurité qui se comporte en police. Les remèdes sont symétriques : périmètre critique et priorisation par le risque, propriétaire unique par alerte, exceptions traçables, identités fédérées et courtes, templates et workflows réutilisables, trois indicateurs de risque au comité, preuves collectées en continu, IA comme copilote avec garde-fous et champions.

La feuille de route échoue rarement pour des raisons techniques : elle échoue parce que personne ne l'adopte. Commencez par des équipes volontaires et un pilote visible sur un produit critique ; rendez la conformité moins coûteuse que le contournement — si bien faire prend dix minutes et mal faire deux heures, les gens feront bien. Montrez les preuves aux équipes, célébrez les détections et les corrections rapides, pas seulement les audits réussis. Escaladez les risques, pas les personnes : le comité arbitre les risques acceptés et les budgets, il ne sert pas à punir une équipe qui signale un problème. Formez les dirigeants aux notions qui comptent — KEV, provenance, RTO, exceptions — car NIS2 et DORA engagent leur responsabilité et un comité qui comprend ces sujets prend de meilleures décisions qu'un comité qui valide des slides.

[Approfondir : Anti-patterns à bannir →](formation-devsecops.html#114-anti-patterns-a-bannir)

> **À retenir**
> - Mesurez le risque et la capacité de réponse, pas l'activité ; publiez au niveau de l'équipe, avec définition, source, fenêtre et action.
> - Les indicateurs avancés permettent d'agir, les indicateurs retardés constatent ; la loi de Goodhart guette tout chiffre érigé en objectif.
> - La maturité se prouve par des preuves et des comportements : SAMM ou DSOMM pour le dialogue, Scorecard et SLSA pour l'état technique.
> - Une feuille de route crédible tient en trois horizons avec des critères de sortie mesurables : fermer l'immédiat, industrialiser, anticiper 2027-2030.
> - Le changement passe par le golden path, les volontaires, la visibilité des preuves et l'escalade des risques plutôt que des personnes.

## Parcours de révision

Ce parcours reprend le cours sans le relire intégralement. Faites d'abord la checklist de maîtrise sans notes, puis répondez aux questions à l'écrit ou à l'oral en deux ou trois phrases, enfin rejouez l'exercice de synthèse. Un point coché sans exemple concret ni preuve à montrer n'est pas maîtrisé.

### Checklist de maîtrise

- [ ] Identité, secret et autorisation : OIDC, politique de confiance, cycle de vie des identités non humaines, réponse à une fuite.
- [ ] Code et dépendances : invariants, OWASP Top 10:2025, ASVS, rôles de SAST, SCA, DAST, fuzzing et analyse IaC.
- [ ] CI/CD : permissions minimales, épinglage, OIDC, runners éphémères, aucun code non fiable avec secrets.
- [ ] Confiance vérifiable : SBOM, VEX, provenance SLSA, signatures Sigstore, et limites de chaque preuve.
- [ ] Conteneurs et Kubernetes : PSS, RBAC, NetworkPolicy, admission, GitOps, détection runtime réellement appliqués.
- [ ] IaC et cloud : state protégé, plan relu, politiques testées, dérive, SCP, journalisation, CBOM post-quantique.
- [ ] Détection et réponse : corrélation, règles testées, cinq playbooks, horloges NIS2, CRA, DORA, RGPD et AI Act.
- [ ] IA et agents : moindre agence, PDP/PEP, approbations, bac à sable, risques MCP, AI-BOM, règles d'usage.
- [ ] Gouvernance et conformité : exigence transformée en contrôle, preuve native, exception expirante, politique de vulnérabilités, CVD.
- [ ] Résilience : restauration testée, RPO/RTO mesurés, crise hors bande, scénario de perte de la CI.
- [ ] Métriques et maturité : indicateurs de risque, loi de Goodhart, preuves de maturité, priorisation par impact et effort.
- [ ] Changement : golden path, champions, preuves visibles, escalade des risques et non des personnes.

### Questions d'auto-évaluation

1. Pourquoi une clé statique cloud est-elle un problème de conception, et comment une politique de confiance OIDC trop large annule-t-elle le bénéfice de l'éphémère ?
2. Quels contrôles cassent une dépendance compromise à l'installation, et que garantit réellement une provenance SLSA ?
3. Pourquoi une NetworkPolicy `default-deny` déclarée peut-elle ne rien bloquer ?
4. Où se situe la fenêtre TOCTOU d'un pipeline Terraform, et comment la fermer ?
5. Que change le CBOM dans une migration post-quantique, et pourquoi le symétrique n'est-il pas urgent ?
6. Comment écrire une règle Falco utile sans alerter sur chaque opération légitime ?
7. Pourquoi les délais DORA partent-ils de la classification alors que le plafond de 24 heures part de la connaissance ?
8. Qu'est-ce que le « lethal trifecta », et pourquoi une instruction système n'est-elle pas un contrôle ?
9. Quels risques spécifiques ajoute un serveur MCP lancé par un développeur dans son IDE ?
10. Pourquoi une preuve collectée en continu vaut-elle mieux qu'une preuve reconstituée avant audit, et quels signes montrent qu'un programme fonctionne en police ?

### Exercice de synthèse

Une entreprise édite un SaaS et une version logicielle installée chez des clients européens. Un assistant de code ajoute une dépendance inconnue, une publication de paquet interne survient hors workflow de release, et un Pod exécute un shell avec accès réseau sortant. Rédigez une page : trois actions immédiates, preuves à préserver, horloges de notification et leur point de départ, contrôles CI, admission et PDP, preuve par exigence CRA, et indicateur de sortie.

## Si vous ne retenez que dix choses

1. **Identité avant tout** : réduisez le nombre de secrets, raccourcissez leur durée de vie, fédérez par OIDC et donnez un propriétaire à chaque identité non humaine.
2. **Une fuite se traite par la révocation** : révoquer, enquêter, propager, nettoyer ensuite ; un secret exposé est compromis même s'il a été supprimé.
3. **Le code et les dépendances sont une surface d'exécution** : invariants, moindre privilège, revue humaine et contrôles à l'installation ou au build.
4. **La CI/CD est une cible** : permissions minimales, actions épinglées, runners isolés, aucun code non fiable avec des secrets, environnements protégés.
5. **La confiance se prouve** : build une fois, promotion par digest, SBOM, provenance, signature et vérification à l'admission en `Enforce`.
6. **Ne confondez pas déclaré et appliqué** : une politique réseau, une admission ou une règle d'audit ne protège que si elle est réellement en vigueur et testée.
7. **L'IaC déplace le risque vers l'état, le plan et la dérive** : protégez le state, relisez le plan, testez les politiques, réconciliez la dérive.
8. **La détection se corrèle et se prépare** : télémétrie commune, règles à faible bruit, playbooks testés, isolez et préservez avant d'analyser.
9. **L'agent est un utilisateur privilégié** : moindre agence, point d'application des politiques, approbation avec diff, bac à sable sans secrets, AI-BOM et serveurs MCP inventoriés.
10. **La conformité et la maturité se prouvent par le fonctionnement** : preuves natives conservées, SLA mesurés, exceptions expirantes, restauration testée, métriques de risque et feuille de route priorisée.
