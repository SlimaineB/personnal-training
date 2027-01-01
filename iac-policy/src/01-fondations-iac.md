# Module 1 : Fondations de l'Infrastructure as Code

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

L'Infrastructure as Code (IaC) consiste à décrire et gérer des ressources réelles avec des fichiers versionnés et exécutables, plutôt qu'avec une suite d'actions manuelles ou de scripts ponctuels. Un outil d'IaC sait ce qui existe, ce qui devrait exister, ce qui va changer et comment revenir en arrière. Cette promesse repose sur quatre piliers : le code comme intention, l'état comme mémoire, le plan comme projection et le journal comme preuve.

## 2. L'intuition

> **À retenir** : L'IaC combine intention versionnée, état mémoire, plan relu et journal de preuve. L'état et le plan sont des actifs sensibles ; les environnements se séparent par comptes, backends, rôles et approbations ; une politique utile est testée, observée et gouvernée ; la maturité se prouve par la traçabilité des changements, pas par le nombre d'outils installés.

## 3. La construction mentale

![Carte du chapitre : Module 1 : Fondations de l'Infrastructure as Code](assets/parcours/01-fondations-iac.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **1.1 Déclaratif, idempotence et convergence**
- **1.2 État, plan et dérive : la mémoire de l'infrastructure**
- **1.3 Environnements, Git et promotion**
- **1.4 Policy as Code : du texte au contrôle exécutable**
- **1.5 Menaces, maturité et pièges**

## 4. Le mécanisme réel

### 1.1 Déclaratif, idempotence et convergence

Un script impératif décrit une suite d'étapes : créer un réseau, créer un sous-réseau, lancer une machine. Le deuxième passage du script crée un doublon ou échoue à mi-chemin, car rien ne lui indique que le réseau existe déjà. Le programmeur finit par ajouter des tests « si la ressource existe », puis des cas particuliers pour les attributs modifiés, les dépendances et les ressources orphelines. Cette complexité est réelle : un outil déclaratif la déplace dans un moteur qui construit un graphe de dépendances et compare l'état désiré à l'état connu.

Dans le modèle déclaratif, vous dites « je veux un réseau avec deux sous-réseaux et un groupe de sécurité fermé » ; l'outil calcule qu'il doit créer trois objets et lier leurs identifiants. Il en résulte trois propriétés utiles. L'**idempotence** signifie que rejouer la même définition ne crée pas de doublon et converge vers le même résultat. La **convergence** signifie que l'outil réduit l'écart entre le réel et le souhaité, y compris après une modification partielle. L'**immutabilité**, enfin, est une stratégie qui consiste à remplacer une ressource plutôt qu'à la modifier en place quand c'est possible et raisonnable : c'est fréquent pour une machine ou un conteneur, plus délicat pour une base de données ou une identité.

Une analogie utile est celle de l'architecte et du notaire. Le code est le plan de l'architecte, l'état est le registre du notaire qui relie chaque pièce dessinée à une parcelle réelle, le plan d'exécution est le permis de construire, et les politiques sont le règlement d'urbanisme. Sans registre, l'architecte ignore quelles parcelles sont déjà bâties et risque de reconstruire sur une fondation existante. Sans permis relu, on démolit avant d'avoir vérifié. Sans règlement, chaque chantier invente ses propres normes. Dans un fonds de trading, ce registre et ce règlement doivent être assez solides pour qu'un auditeur puisse reconstituer qui a modifié un groupe de sécurité à 23 h, sur quel plan et avec quelle approbation.

Un exemple chiffré aide à voir l'enjeu. Une équipe gère 120 ressources cloud, dont 4 bases de données et 12 groupes de sécurité. Un changement manuel en console sur un groupe de sécurité ajoute une règle d'ouverture sur le port 3389 ; il n'apparaît ni dans Git ni dans la revue. Au prochain `plan`, l'outil propose de supprimer cette règle, mais personne ne sait si elle était temporaire ou malveillante. Si le groupe de sécurité est partagé par 30 applications, le **blast radius** (périmètre maximal touché par une erreur ou une compromission) couvre tout un environnement. Isoler les ressources en petits ensembles et surveiller les écarts coûte moins cher que d'expliquer un incident.

La documentation des exigences aide à prioriser. DORA (règlement européen sur la résilience opérationnelle numérique) demande de maîtriser les changements et les dépendances critiques ; NIS2 (directive sur la sécurité des réseaux et systèmes d'information) insiste sur la gouvernance et la chaîne d'approvisionnement ; le CRA (Cyber Resilience Act) vise la sécurité des produits numériques ; CIS et NIST fournissent des contrôles de référence. Aucun outil ne rend conforme à lui seul : l'IaC fournit des preuves reproductibles, mais la conformité reste un processus de gouvernance, de tests et de revue.

### 1.2 État, plan et dérive : la mémoire de l'infrastructure

L'**état** (state) est un document, souvent du JSON, qui associe chaque adresse logique du code à un identifiant réel et à ses attributs. Il contient aussi les dépendances entre ressources. C'est une mémoire indispensable : sans lui, l'outil ne sait pas que la ressource déclarée correspond au serveur déjà en production. Le piège classique consiste à renommer un bloc `resource "local_file" "config"` en `resource "local_file" "app_config"` sans migration. L'outil voit une adresse disparue et une adresse nouvelle : il détruit l'ancienne puis crée la nouvelle. En cloud, cette méprise peut supprimer une base ou recréer une adresse IP. Les mécanismes `moved`, `state mv` et `import` servent précisément à déclarer qu'une ressource existante change d'adresse ou entre dans le périmètre géré.

Le **plan** est la projection calculée avant application. Il montre les créations (`+`), modifications en place (`~`), destructions (`-`) et remplacements (`-/+` ou `+/-`). Un plan n'est pas une garantie absolue : il peut afficher `(known after apply)` pour des valeurs calculées par le fournisseur, masquer des détails dans de gros blocs, ou dépendre de données lues au moment du plan. C'est une promesse conditionnée par un état, des versions de fournisseurs et un instant donné. Un plan de trois lignes peut ouvrir `0.0.0.0/0` ou désactiver un chiffrement : la bonne pratique est de lire les attributs qui changent, pas seulement le résumé « 3 to add ».

La **dérive** (drift) est l'écart entre l'état ou le code et la réalité. Elle apparaît quand quelqu'un modifie une ressource en console, quand un autre outil ou un autoscaler change un attribut, quand un `apply` échoue à mi-parcours ou quand une ressource est supprimée manuellement. La détection se fait par un plan périodique en lecture seule, idéalement quotidien ou horaire selon la criticité. Un code de sortie détaillé permet de distinguer trois cas : `0` aucun changement, `2` des changements sont proposés, `1` une erreur est survenue. La dérive n'est pas toujours un incident : une règle de protection ajoutée par une équipe sécurité ou une action d'urgence peut être légitime. La question n'est pas d'interdire tout écart, mais de le détecter, de l'expliquer et de le réconcilier avant qu'il ne masque une modification malveillante. Une dérive inexpliquée sur un rôle IAM ou un groupe de sécurité est un signal de sécurité, pas un simple ticket de ménage.

Le plan et l'état contiennent souvent des secrets : mots de passe générés, chaînes de connexion, jetons, adresses internes. Marquer une valeur `sensitive = true` ne chiffre rien ; cela masque seulement l'affichage dans la console. La valeur reste présente dans l'état, dans le fichier de plan et parfois dans les journaux. Il faut donc traiter l'état comme un actif critique : stockage distant chiffré, accès au moindre privilège, versionnement, sauvegarde testée et journalisation des lectures. Un état committé dans Git est une fuite, même dans un dépôt privé, car l'historique conserve la valeur longtemps après sa suppression.

### 1.3 Environnements, Git et promotion

Un environnement n'est pas un simple nom de dossier : c'est un ensemble cohérent de ressources, d'identités, d'états et de contrôles. Trois organisations coexistent. Un répertoire par environnement avec un état et un backend distincts offre une isolation forte et un risque faible de cibler le mauvais environnement ; la duplication du code de racine est limitée par des modules partagés. Les **workspaces** séparent les états mais partagent le code, le backend physique et souvent les identités : ils conviennent aux copies éphémères ou aux prévisualisations, pas à la frontière entre développement et production. Les stacks ou dépôts séparés offrent l'isolation maximale au prix d'une coordination plus lourde, utile aux très grandes organisations.

La règle d'or est que la frontière de sécurité et la frontière de blast radius doivent être visibles dans quatre endroits : le dépôt, le backend, les identités et le pipeline. Utiliser le même compte cloud, le même rôle et le même état pour `dev` et `prod` en comptant sur les noms de ressources pour séparer est une erreur classique. Un oubli de variable, un workspace mal sélectionné ou un `-target` mal ciblé peut alors toucher la production. Pour un fonds, la production de trading mérite un compte distinct, un backend distinct, un rôle d'application distinct et une approbation distincte.

Git structure la collaboration et la preuve. Un tronc protégé, des branches courtes, une revue obligatoire, des propriétaires de code (`CODEOWNERS`) sur les dossiers sensibles comme le réseau, l'IAM, les politiques et la production, des tags immuables et une protection contre le force-push constituent le socle. Une revue efficace lit le plan, pas seulement le diff HCL : elle vérifie ce qui sera réellement créé, modifié ou détruit. La promotion entre environnements transporte un artefact ou une version de module, jamais un copier-coller manuel. On peut ainsi suivre la même version `v2.3.1` du module réseau de `dev` à `prod`, avec un plan et une approbation propres à chaque étage.

Un scénario concret : le module réseau passe de `v2.3.0` à `v2.3.1`, qui ajoute une journalisation DNS. En `dev`, le plan montre deux ressources modifiées et zéro destruction ; après validation, la version est promue en `staging`, puis en `prod` avec un plan spécifique et une approbation liée à l'environnement. Si le plan de production propose de remplacer un sous-réseau parce qu'un attribut est immuable, la revue s'arrête : on ne transporte pas un changement de version sans lire ses effets sur chaque environnement. La promotion est un processus de décision, pas une simple copie de branche.

### 1.4 Policy as Code : du texte au contrôle exécutable

Une **politique as code** est une règle sur des données structurées (plan JSON, manifeste Kubernetes, configuration YAML, requête d'admission) qui produit une décision : autoriser, refuser, avertir, auditer ou fournir une preuve. Elle est versionnée, relue, testée et déployée comme du code. Elle ne remplace ni la revue humaine ni le contrôle d'accès : elle rend certains contrôles déterministes et reproductibles, et libère ainsi l'attention humaine pour les changements à fort enjeu.

Les points d'application se complètent selon le moment où l'on veut détecter un défaut. Le **shift-left** consiste à détecter le plus tôt possible : formatage et règles simples dans l'éditeur ou en pré-commit, politiques sur le plan en intégration continue, contrôle à l'admission dans Kubernetes, audit des objets existants, garde-fous d'organisation dans le cloud. Chaque étage a ses forces et ses limites. Une politique sur le plan voit les valeurs effectives avant le cloud et bloque vite, mais le plan peut différer de la réalité. L'admission Kubernetes bloque à chaud quel que soit l'outil utilisé, y compris `kubectl` ou GitOps, mais dépend d'un webhook disponible et ne voit pas les ressources cloud. L'audit rattrape l'existant mais arrive trop tard pour empêcher.

Prenons des chiffres simples : une organisation a 40 règles, dont 12 critiques (chiffrement, exposition publique, régions autorisées, images signées) et 28 de convention (tags, propriétaires, annotations). Mettre les 40 règles en refus brutal dès le premier jour provoque en moyenne des dizaines de blocages légitimes et pousse les équipes à demander des exemptions larges. Une approche progressive, observation en `dryrun` ou `Audit` sur 2 à 4 semaines, correction des gabarits, puis passage en `Deny` sur les 12 règles critiques, produit moins de friction et plus de confiance. Les règles de convention peuvent rester en avertissement plus longtemps.

Une politique utile est testable (cas valide, cas invalide, cas limite et champ absent), lisible (le message dit quoi corriger, où et pourquoi), observable (nombre de refus, de dérogations, latence) et gouvernée (propriétaire, revue, cycle de vie et procédure d'exception). Sans ces qualités, elle devient une boîte noire que les équipes contournent. Il faut aussi séparer les politiques de conformité, souvent appliquées au plan Terraform, des politiques de sécurité d'exécution, souvent appliquées à l'admission Kubernetes : elles n'ont ni le même propriétaire, ni le même cycle de test, ni le même mode de dérogation.

### 1.5 Menaces, maturité et pièges

La chaîne IaC est une surface d'attaque complète : code, dépendances, runners, identités, état, plans, politiques et admission. Un modèle de menace simple associe chaque actif à une attaque et à des contrôles. Une pull request malveillante peut ouvrir un groupe de sécurité ou modifier un workflow pour exfiltrer un jeton ; un module ou un fournisseur compromis peut exécuter du code dans le runner ; une clé cloud statique volée donne un accès persistant ; un état lisible expose des secrets ; un plan remplacé avant application contourne l'approbation ; un webhook en panne laisse passer ou bloque tout selon sa politique d'échec.

Classer les menaces selon la probabilité et l'impact évite la checklist uniforme. Une clé cloud statique présente dans un dépôt public est un incident immédiat ; un tag manquant est un défaut de conformité à corriger sans arrêter le marché. Pour chaque scénario, on choisit un contrôle proportionné : revue et protection de branche, épinglage par commit ou par empreinte, runners éphémères, OIDC à courte durée, séparation des rôles, chiffrement de l'état, hash du plan, politiques testées et exceptions nominatives.

Les anti-patterns les plus coûteux sont connus. Le **ClickOps parallèle** : modifications manuelles en console : rend la dérive permanente. L'**état monolithique** ralentit chaque plan et transforme une erreur locale en risque global. Les **secrets dans le code ou l'état non protégé** exposent des accès. Les **versions flottantes** (`latest`, branche `main` d'un module) rendent un apply ultérieur imprévisible. Les **politiques non testées** activées directement en refus bloquent la production. Les **pipelines ambiants** utilisent un rôle unique pour tous les environnements. L'**absence de propriétaire** laisse personne responsable des modules, des exceptions ou des alertes. L'**automatisation sans frein** applique chaque merge en production sans approbation.

L'échelle de maturité aide à situer une équipe sans se raconter d'histoires. Au niveau 0, tout est manuel et la preuve se limite à des captures d'écran. Au niveau 1, le code est dans Git mais l'état est local et l'application manuelle. Au niveau 2, les pull requests, la revue et un backend distant basique existent, mais les identités et les secrets restent fragiles. Au niveau 3, modules, environnements isolés, OIDC, CI, politiques sur plan et détection de dérive sont en place. Au niveau 4, la séparation plan/apply, les artefacts scellés, l'admission, l'audit continu, la provenance et les exercices d'incident fournissent une chaîne de preuve complète. Le bon test est opérationnel : combien de temps faut-il pour répondre à « qui a modifié ce groupe de sécurité hier à 23 h, sur quel plan et avec quelle approbation ? ». Si la réponse exige d'ouvrir trois consoles, le niveau réel est plus bas que celui affiché sur une présentation.

## 5. L'application

**Objectifs du chapitre**

- Distinguer déclaratif et impératif, idempotence et convergence, et expliquer ce qu'apporte réellement l'IaC.
- Comprendre l'état, le plan, le drift, l'import et le verrouillage comme des mécanismes de confiance.
- Situer la Politique as Code dans la chaîne : shift-left, admission, audit, exceptions et preuve.
- Construire un modèle de menace de la chaîne IaC et le relier aux exigences DORA, NIS2, CRA, CIS et NIST.
- Évaluer la maturité d'une plateforme IaC et identifier les anti-patterns qui coûtent le plus cher en production.

Reprenez les objectifs ci-dessus sur un cas réel ou un lab, notez les mesures et les pièges rencontrés, puis comparez avec le détail complet du chapitre.

## 6. La vérification

1. Pourquoi un script impératif n'est-il pas automatiquement idempotent, et qu'apporte un plan déclaratif ?
2. Que contient l'état, pourquoi ne faut-il pas le commiter dans Git, et pourquoi un renommage d'adresse est-il dangereux ?
3. Quelle est la différence entre `failurePolicy: Ignore` et un mode `Audit` pour une politique d'admission ?
4. Citez trois menaces distinctes de la chaîne IaC et une contre-mesure pour chacune.
5. Pourquoi la conformité DORA/NIS2 ne peut-elle pas se réduire à « nous avons activé Gatekeeper » ?

<details><summary>Réponses</summary>

1. Un script impératif exécute des étapes dans l'ordre ; rejoué, il refait les créations ou échoue à mi-parcours. Un plan déclaratif compare l'état désiré à l'état mémorisé et ne propose que les changements nécessaires ; il rend le changement visible, relisible et réversible. L'idempotence réelle dépend aussi du provider et des APIs externes.
2. L'état associe les adresses logiques (`resource.type.nom`, modules, instances) aux identifiants réels et mémorise attributs, dépendances et parfois secrets. Il peut contenir des mots de passe, clés et jetons en clair, d'où l'interdiction de le commiter et l'obligation d'un backend chiffré et restreint. Renommer une adresse sans `moved` ou `state mv` fait croire à une destruction et une création, avec perte de données possible.
3. `failurePolicy` est le comportement du webhook d'admission lorsque le contrôleur de politique est indisponible ou dépasse le timeout : `Ignore` laisse passer la requête, `Fail` la rejette. Le mode `Audit` (ou `dryrun`) est un choix d'évaluation quand le contrôleur fonctionne : la ressource est admise mais enregistrée comme violation. Les deux ne couvrent pas le même risque : disponibilité du contrôle et intention de bloquer.
4. Par exemple : (a) PR malveillante → protection de branche, CODEOWNERS et revue ; (b) clé cloud statique volée → OIDC à durée courte, moindre privilège et rotation ; (c) module/provider compromis → versions figées, lockfile, registre privé et vérification des checksums ; (d) fuite d'état → chiffrement, accès restreint et plan éphémère. Toute combinaison cohérente de trois menaces et contre-mesures est acceptable.
5. Parce que la conformité exige une gouvernance, une preuve de changement, des tests, une gestion des incidents, des dépendances et des exceptions. Un outil d'admission ne montre pas qui a approuvé un plan, ne remplace pas la séparation des devoirs, ne garantit pas la disponibilité du webhook et ne produit pas de SBOM ni de preuve de provenance. L'outil est un contrôle parmi d'autres dans un système de preuve.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Distinguer déclaratif et impératif, idempotence et convergence, et expliquer ce qu'apporte réellement l'IaC.
> - Comprendre l'état, le plan, le drift, l'import et le verrouillage comme des mécanismes de confiance.
> - Situer la Politique as Code dans la chaîne : shift-left, admission, audit, exceptions et preuve.
> - Construire un modèle de menace de la chaîne IaC et le relier aux exigences DORA, NIS2, CRA, CIS et NIST.
> - Évaluer la maturité d'une plateforme IaC et identifier les anti-patterns qui coûtent le plus cher en production.

**Durée** : 4 h · **Prérequis** : Linux, Git, notions de réseau et de Kubernetes · **TP associé** : aucun (quiz de fondations).

## 1.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> Vous devez savoir ce qu'est un dépôt Git, une branche, une revue de code, un environnement (dev, staging, prod) et une ressource cloud (réseau, disque, base, rôle). Les notions de Kubernetes utiles aux modules 6 et 7 sont rappelées ici : un manifeste YAML décrit un objet, l'API server l'admet ou le rejette, un contrôleur le réconcilie. Aucune connaissance de HCL, Rego ou d'un outil de politique n'est supposée.

| Terme | Définition précise | Piège ou confusion fréquente |
|---|---|---|
| **Infrastructure as Code (IaC)** | Gestion de ressources réelles par des fichiers versionnés et exécutables, avec un outil qui calcule et applique les changements | Croire que l'IaC est « du script qui appelle l'API » ; un script impératif n'est pas idempotent ni planifiable |
| **Déclaratif** | On décrit l'état souhaité ; l'outil calcule le chemin et les opérations | « Déclaratif » ne veut pas dire « magique » : le résultat dépend de l'état connu et des providers |
| **Impératif** | On décrit les étapes à exécuter dans l'ordre | Un script peut être rejoué deux fois et créer deux fois la ressource, ou échouer à mi-chemin |
| **Idempotence** | Rejouer une opération converge vers le même état sans effet supplémentaire | L'idempotence d'un module ne garantit pas celle d'un script de provisionnement ou d'une API externe |
| **Convergence** | L'outil compare l'état réel ou mémorisé à l'état désiré et réduit l'écart | Confondre convergence et immutabilité : une VM peut être mise à jour en place ou remplacée |
| **État (state)** | Fichier de correspondance entre les adresses logiques du code et les objets réels, avec attributs et dépendances | Le mettre dans Git « pour partager » ; il contient des secrets et des identifiants |
| **Plan** | Proposition de changements calculée par l'outil avant application (créer, modifier, remplacer, détruire) | Lire seulement le résumé « 3 to add » sans lire les attributs qui changent ou forcent un remplacement |
| **Drift** | Écart entre l'état désiré (code) et l'état réel (infrastructure) | Croire qu'un `apply` réussi interdit tout drift ; une action manuelle en console suffit à en créer |
| **Provider** | Plugin qui traduit les ressources HCL en appels API et gère le cycle de vie | Croire qu'un provider est toujours officiel, audité ou figé ; la chaîne d'approvisionnement compte |
| **Ressource** | Objet géré par le provider, identifié par une adresse (`type.nom`) et un identifiant réel | Renommer ou déplacer une ressource sans `moved`/`state mv` provoque destruction et recréation |
| **Data source** | Lecture d'une information existante ou calculée, sans création | Confondre data source et ressource ; une data source peut échouer si l'objet n'existe pas encore |
| **Module** | Paquet réutilisable de ressources, variables et sorties | Mettre la configuration du provider dans un module enfant, ce qui rend la composition imprévisible |
| **Policy as Code** | Règles exécutables, versionnées et testées qui autorisent, refusent, avertissent ou auditent une configuration | Écrire des règles non testées, sans message clair ni procédure d'exception |
| **Shift-left** | Déplacer la détection d'un défaut le plus tôt possible (éditeur, pré-commit, CI, plan) | Attendre l'admission en production pour découvrir un tag manquant ou un chiffrement absent |
| **Admission control** | Contrôle synchrone exercé par l'API server avant persistance d'un objet Kubernetes | Le confondre avec l'audit, qui évalue des objets déjà créés |
| **Provenance** | Preuve vérifiable de l'origine d'un artefact (code, build, plan, image) et de son chemin | Confondre signature et provenance : une image signée ne dit pas qui a construit quoi depuis quel commit |
| **Séparation des devoirs** | Aucune personne ne peut à la fois écrire, approuver et appliquer un changement critique | Croire que la revue Git suffit si le même jeton CI planifie et applique en production |
| **Blast radius** | Périmètre maximal affecté par une erreur, un compte compromis ou un état corrompu | Un seul état géant pour tout le groupe : une erreur de plan peut toucher tous les environnements |
| **GitOps** | L'état désiré vit dans Git et un contrôleur réconcilie le cluster ou l'infrastructure | Le GitOps n'est pas automatiquement sécurisé : une PR mergée sans revue est un déploiement |
| **Immutabilité** | Remplacer plutôt que modifier en place lorsque c'est possible et économique | L'immutabilité totale est un idéal ; les bases, disques et identités ont des contraintes de migration |

L'IaC est souvent présenté comme « mettre l'infrastructure dans Git ». La définition opérationnelle est plus exigeante : **un système qui sait ce qui existe, ce qui devrait exister, ce qui va changer et comment revenir en arrière**. Le code est la source d'intention ; l'état est la mémoire ; le plan est la projection ; le provider est l'interface vers le réel ; la politique est le garde-fou ; le journal est la preuve.

**Analogie** : imaginez un architecte et un notaire. Le code est le plan de l'architecte, l'état est le registre du notaire qui relie chaque pièce dessinée à une parcelle réelle, le plan d'exécution est le permis de construire, et la politique est le règlement d'urbanisme. Sans registre, l'architecte ne sait plus quelle parcelle est déjà construite ; sans permis, on casse avant d'avoir vérifié ; sans règlement, chaque chantier invente ses propres règles. Un chantier de hedge fund ajoute une exigence : chaque modification doit laisser une trace permettant de répondre à un régulateur ou à une revue de risque.

**Enjeu hedge fund** : un fonds gère des environnements de trading où une erreur de configuration peut couper un flux de marché, exposer des identifiants ou produire une position non reconciliée. La reproductibilité permet de reconstruire un environnement de recherche ou de reprise ; la preuve d'audit permet de démontrer que le changement a été autorisé ; la séparation des devoirs empêche qu'un développeur ou un runner compromis modifie seul la production ; la conformité DORA, NIS2 et CRA impose de connaître ses dépendances, de tester ses changements et de tracer les incidents ; enfin, les environnements de trading doivent rester isolés entre production, pré-production et recherche, avec des identités et des états distincts.

## 1.1 Du script à la plateforme déclarative

Un script de provisionnement suit une séquence : créer un réseau, créer un sous-réseau, lancer une VM. La troisième fois qu'on l'exécute, il faut écrire « si la VM existe déjà, ne pas la recréer », puis gérer les changements d'attributs, les dépendances, les échecs partiels et les ressources orphelines. Un outil IaC déclaratif déplace cette complexité dans un moteur qui construit un graphe de dépendances et calcule un plan.

```text
  Code versionné (HCL/YAML)          État (state)
          │                               │
          └──────────┬────────────────────┘
                     ▼
            Plan (diff + dépendances + valeurs connues/inconnues)
                     │
          ┌──────────┼───────────┐
          ▼          ▼           ▼
     Validation   Politiques   Revue humaine
          └──────────┼───────────┘
                     ▼
                 Apply (identité courte, verrou, journal)
                     ▼
              Infrastructure réelle
                     │
                     ▼
        Audit, métriques, drift, réconciliation
```

Le cycle vertueux est : **écrire → formater → valider → planifier → vérifier par politique → relire → approuver → appliquer → observer → auditer**. Chaque étape produit un artefact ou un journal qui alimente la suivante. Les organisations matures n'appliquent pas un plan parce qu'il « a l'air bon » ; elles appliquent un plan dont elles peuvent vérifier l'origine, la version, le contenu et l'approbation.

Trois propriétés distinguent un bon socle IaC :

1. **Reproductibilité** : le même code, le même état de départ, les mêmes versions de providers et les mêmes entrées produisent le même plan. Cela suppose des versions figées, des variables explicites et un état accessible.
2. **Réversibilité** : un changement peut être annulé par un revert de code et un nouveau plan, ou par un plan inverse, sans improvisation en console. La sauvegarde et l'historique de l'état sont donc des exigences, pas des options.
3. **Traçabilité** : chaque apply est relié à un commit, un auteur, une revue, une identité d'exécution, un plan et un résultat. Sans cette chaîne, un incident devient une enquête sans preuve.

> **Erreur de débutant**
> Commencer par un fichier unique de 2 000 lignes, un état local sur le poste d'un seul ingénieur et un provider non figé. Cela fonctionne la première semaine, puis devient impossible à relire, à tester et à reprendre en cas d'absence. Les modules 2 et 3 découpent progressivement ce monolithe.

## 1.2 État, plan et drift : la source de vérité n'est pas le code seul

L'état occupe une place contre-intuitive : le code décrit l'intention, mais c'est l'état qui permet de savoir **quelle ressource réelle correspond à quelle adresse logique**. Si vous renommez un bloc `resource "local_file" "config"` en `resource "local_file" "app_config"` sans migration, l'outil croit qu'il faut détruire l'ancienne ressource et créer une nouvelle. En cloud, cette méprise peut supprimer une base de données ou recréer une adresse IP. Le bloc `moved`, la commande `state mv` et la lecture attentive du plan existent précisément pour éviter ces accidents.

Le **drift** est l'écart entre l'état désiré et la réalité. Il apparaît quand quelqu'un modifie une ressource en console, quand un autre outil ou un autoscaler change un attribut, quand un apply échoue à mi-parcours, ou quand une ressource est supprimée manuellement. Le plan compare l'état (et, avec `-refresh`, les données réelles) au code : un attribut modifié en console réapparaît comme un `~ update in-place` ou un remplacement. Un bon rythme de drift detection est quotidien ou horaire selon l'actif, avec un rôle en lecture seule et une alerte sur les changements inattendus.

> **En production / hedge fund**
> Le drift n'est pas toujours un incident : un système de sécurité peut ajouter une règle de protection sur un bucket, ou un incident peut nécessiter une action manuelle temporaire. La question n'est pas « comment interdire tout drift ? » mais « comment le détecter, l'expliquer et le réconcilier avant qu'il ne masque un changement malveillant ? ». Un drift non expliqué sur un rôle IAM ou un groupe de sécurité est un signal d'incident de sécurité, pas un simple ticket de ménage.

Le plan a ses propres limites. Il peut afficher `(known after apply)` pour des valeurs calculées par le provider, masquer des différences dans des blocs trop gros, ou dépendre de data sources externes qui changent entre le plan et l'apply. Un plan n'est donc pas une preuve d'exécution : c'est une **promesse conditionnée par un état et des versions**. Le module 4 montrera comment sceller ce plan (empreinte, stockage court, approbation, identité séparée) et comment détecter qu'il n'est plus applicable.

## 1.3 Environnements, Git et promotion

L'organisation des environnements est une décision d'architecture, pas une commodité. Trois patterns coexistent : un répertoire par environnement avec un état et un backend distincts (isolation forte, duplication de configuration limitée par les modules) ; des workspaces qui partagent le code mais séparent l'état (pratique pour des copies éphémères, dangereuse comme frontière de sécurité) ; des stacks ou des dépôts séparés (isolation maximale, coût de coordination plus élevé). Le module 3 compare ces options en détail. Retenez ici le principe : **la frontière de sécurité et la frontière de blast radius doivent être visibles dans le dépôt, le backend, les identités et les pipelines**.

Git structure la collaboration : tronc protégé, branches courtes, revue obligatoire, propriétaires de code (`CODEOWNERS`) pour les dossiers sensibles (réseau, IAM, politiques, production), commits signés si votre politique l'exige, protection contre le force-push, tags immuables pour les versions. La promotion entre environnements doit transporter un artefact ou une version de module, pas un copier-coller manuel de fichiers. Une revue de code efficace sur l'IaC lit le plan, pas seulement le diff HCL : un diff de trois lignes peut ajouter une règle `0.0.0.0/0` ou changer un chiffrement.

```text
  PR (code + tests + plan) ──► revue + politiques ──► merge sur main
                                                       │
                              ┌────────────────────────┼────────────────────────┐
                              ▼                        ▼                        ▼
                       plan dev (auto)          plan staging (auto)      plan prod (auto)
                              │                        │                        │
                          apply dev                aprobation               approbation
                                                     │                        │
                                                  apply staging             apply prod
```

> **Erreur de débutant**
> Utiliser le même compte cloud, le même backend et le même rôle IAM pour `dev` et `prod`, puis compter sur les noms de ressources pour séparer. En cas d'erreur de variable ou de workspace, le plan peut cibler le mauvais environnement. Séparez les comptes ou les projets, les backends, les rôles et les approbations.

## 1.4 Policy as Code : du règlement au contrôle exécutable

Une politique as code est une règle sur des données structurées (plan JSON, manifeste Kubernetes, configuration YAML, requête d'admission, état de ressource) qui produit une décision : autoriser, refuser, avertir, auditer, ou produire une preuve. Elle est versionnée, relue, testée et déployée comme du code. Elle ne remplace ni la revue humaine ni le contrôle d'accès, mais elle rend certains contrôles **déterministes et reproductibles**.

On distingue plusieurs points d'application :

| Point d'application | Question | Exemple d'outil | Force | Limite |
|---|---|---|---|---|
| Éditeur / pré-commit | Le fichier respecte-t-il le format et les règles simples ? | `tofu fmt`, `opa fmt`, hooks | Feedback immédiat | Contournable localement |
| CI sur le plan | Le changement projeté viole-t-il une règle ? | Conftest, OPA, Trivy | Bloque avant le cloud, rapide, testable | Le plan peut différer de la réalité |
| Admission Kubernetes | L'objet peut-il être créé ou modifié ? | Gatekeeper, Kyverno, VAP native | Applique à chaud, peu importe l'outil (kubectl, GitOps) | Latence et disponibilité du webhook ; faux positifs |
| Audit / conformité | Quelles ressources existantes violent la règle ? | Audit Gatekeeper, PolicyReport Kyverno, scanners | Rattrape l'existant | Non bloquant, retard de détection |
| Cloud / organisation | Quelles API et régions sont autorisées ? | SCP AWS, Azure Policy, Org Policy GCP | Garde-fou de dernier recours | Moins contextuel, messages parfois opaques |
| CI/CD et identité | Qui peut appliquer quoi ? | OIDC, rôles, approbations | Réduit le blast radius | Ne juge pas la conformité du contenu |

Une politique utile est **testable** (cas positif, cas négatif, cas limite), **lisible** (message qui dit quoi corriger, où et pourquoi), **observable** (combien de refus, combien de dérogations, quelle latence) et **gouvernée** (propriétaire, revue, cycle de vie, procédure d'exception). Une politique qui bloque sans message clair pousse les équipes à contourner l'outil ; une politique qui n'a jamais été testée en mode audit produit une avalanche de faux positifs le jour de l'activation en mode refus.

> **À savoir expliquer**
> Pourquoi séparer les politiques de conformité (tags, chiffrement, régions) des politiques de sécurité runtime (conteneurs privilégiés, images signées) ? Parce que les premières s'appliquent souvent dans le plan Terraform et les secondes à l'admission Kubernetes ; elles n'ont ni le même propriétaire, ni le même cycle de test, ni le même mode de dérogation. Les mélanger dans un seul fichier rend les exceptions et les preuves illisibles.

## 1.5 Modèle de menace de la chaîne IaC

La chaîne IaC est une surface d'attaque complète : code, dépendances, runners, identités, état, artefacts et politiques. Un modèle de menace simple permet de prioriser.

| Actif ou étape | Menace | Impact | Contre-mesure |
|---|---|---|---|
| Code / revue | PR malveillante ou erreur non revue | Création d'admin, ouverture réseau | Protection de branche, CODEOWNERS, revue, politiques sur plan |
| Dépendances | Module ou provider compromis, typosquat | Exécution de code dans le runner, exfiltration | Versions figées, lockfile, sources privées, vérification des checksums, revue des mises à jour |
| Runner CI | Compromission d'un job, dépendance non épinglée | Vol de jetons, modification du plan | Actions épinglées par SHA, runner éphémère, moindre privilège, OIDC court |
| Identité cloud | Clé statique volée dans un secret ou un log | Accès persistant au compte | OIDC, sessions courtes, rôles par environnement, rotation, détection d'usage anormal |
| État / plan | Fuite de secrets contenus dans l'état ou le plan | Compromission de bases, clés, mots de passe | Backend chiffré, accès restreint, plan éphémère, chiffrement OpenTofu, journalisation |
| Application | Plan approuvé remplacé par un autre, ou apply depuis un poste | Changement non autorisé | Artefact de plan lié à l'approbation, apply par identité dédiée, interdiction des applies locaux en prod |
| Politique | Politique désactivée, exception trop large, webhook en panne | Contournement silencieux | Revue des politiques, tests, alertes sur désactivation, exceptions nominatives et datées |
| Admission | Webhook indisponible | Blocage de toutes les créations (Fail) ou passage sans contrôle (Ignore) | HA, budget de latence, choix explicite du failurePolicy, tests de chaos |

> **En production / hedge fund**
> Classez les menaces selon deux axes : probabilité et impact sur les actifs de trading ou les données clients. Une clé cloud statique dans un dépôt public est un incident immédiat ; un tag manquant est un défaut de conformité à corriger sans arrêter le marché. Le modèle de menace doit guider le niveau de contrôle, pas produire une checklist uniforme.

Le cadre réglementaire et les référentiels donnent un langage commun, pas une recette miracle :

- **DORA** (règlement (UE) 2022/2554, applicable depuis le 17 janvier 2025) pour les entités financières : gestion du risque TIC, tests, gestion des changements, incidents, résilience et dépendances critiques. L'IaC fournit des preuves de changement et de test ; il ne dispense pas d'une gouvernance des prestataires et des plans de continuité.
- **NIS2** (directive (UE) 2022/2555) pour les entités concernées : gouvernance, gestion des risques, notification d'incidents, sécurité de la chaîne d'approvisionnement. Vérifiez si votre structure et vos entités sont dans le périmètre selon la transposition nationale.
- **CRA** (règlement (UE) 2024/2847) pour les produits comportant des éléments numériques : gestion des vulnérabilités, SBOM, mises à jour de sécurité, signalement. Les obligations de signalement ont commencé en septembre 2026 et l'application complète est prévue en décembre 2027 ; vérifiez le calendrier et le périmètre avec votre conformité.
- **CIS Benchmarks et CIS Controls** : configuration durcie (Kubernetes, Linux, cloud) et contrôles de base. Les politiques Gatekeeper/Kyverno peuvent encoder une partie des recommandations, mais le benchmark reste une référence à versionner.
- **NIST SSDF (SP 800-218), SP 800-53 et CSF 2.0** : développement sécurisé, contrôle d'accès, audit, gestion de la chaîne d'approvisionnement. Utile pour structurer les preuves et les contrôles.

> **Erreur de débutant**
> Croire qu'un outil de politique rend conforme. Un scanner qui détecte 30 violations sans propriétaire ni plan de remédiation ne prouve rien ; un rapport PolicyReport sans rétention ni revue ne survit pas à un audit. La conformité est un processus de preuve, l'outil n'en est qu'un composant.

## 1.6 Anti-patterns et échelle de maturité

Les anti-patterns les plus coûteux en production :

1. **ClickOps parallèle** : des changements manuels en console sans passer par le code. Le drift devient permanent et le plan ne représente plus la réalité.
2. **État monolithique** : un seul état pour tout le groupe. Chaque plan prend des minutes, chaque apply est risqué, et une erreur de verrouillage bloque tout le monde.
3. **Secrets dans le code ou l'état non protégé** : `.tfvars` commité, état dans un bucket public, plan stocké sans contrôle d'accès.
4. **Versions flottantes** : `latest`, providers non verrouillés, modules Git sur une branche mobile. Un apply six mois plus tard installe une version inconnue.
5. **Politiques non testées** : une règle Rego ou un template copié sans cas de test, activé directement en `deny` sur un cluster de production.
6. **Pipelines ambiants** : un seul rôle qui planifie et applique tous les environnements, avec des secrets statiques à longue durée.
7. **Absence de propriétaire** : personne ne sait qui maintient le module réseau, qui approuve les exceptions, qui répond à un drift IAM.
8. **Automatisation sans frein** : auto-apply en production sur chaque merge, sans approbation ni fenêtre de changement, même pour une modification de rôle ou de pare-feu.

Une échelle simple pour se situer :

| Niveau | Pratiques caractéristiques | Preuve disponible |
|---|---|---|
| 0 : Manuelle | Console, scripts ad hoc, pas de versionnement | Aucune ou captures d'écran |
| 1 : Versionnée | Code dans Git, état local, apply manuel | Historique Git incomplet |
| 2 : Revue et plan | PR, revue, plan lu, backend distant basique | PR + plan, mais identités et secrets fragiles |
| 3 : Industrialisée | Modules, environnements isolés, OIDC, CI, politiques sur plan, drift | Pipeline, journaux, politiques testées |
| 4 : Prouvée | Séparation plan/apply, artefacts scellés, admission, audit continu, réponse à incident, provenance | Chaîne de preuve complète, métriques, exercices |

Le module 8 propose une architecture cible de niveau 3 à 4, avec des livrables et une feuille de route réaliste. Inutile de vouloir tout construire en une semaine : commencez par un état protégé, des versions figées et un plan relu ; ajoutez ensuite les politiques, l'OIDC et la séparation plan/apply.

> **En production / hedge fund**
> La maturité se mesure au temps nécessaire pour répondre à ces questions : qui a changé ce groupe de sécurité hier à 23 h ? sur quel plan ? avec quelle approbation ? quel test a échoué avant ? combien de temps pour revenir ? Si la réponse demande d'ouvrir trois consoles et de demander à un ingénieur, votre niveau réel est inférieur à celui affiché sur la diapositive.

## 1.7 Quiz

1. Pourquoi un script impératif n'est-il pas automatiquement idempotent, et qu'apporte un plan déclaratif ?
2. Que contient l'état, pourquoi ne faut-il pas le commiter dans Git, et pourquoi un renommage d'adresse est-il dangereux ?
3. Quelle est la différence entre `failurePolicy: Ignore` et un mode `Audit` pour une politique d'admission ?
4. Citez trois menaces distinctes de la chaîne IaC et une contre-mesure pour chacune.
5. Pourquoi la conformité DORA/NIS2 ne peut-elle pas se réduire à « nous avons activé Gatekeeper » ?

<details><summary>Réponses</summary>

1. Un script impératif exécute des étapes dans l'ordre ; rejoué, il refait les créations ou échoue à mi-parcours. Un plan déclaratif compare l'état désiré à l'état mémorisé et ne propose que les changements nécessaires ; il rend le changement visible, relisible et réversible. L'idempotence réelle dépend aussi du provider et des APIs externes.
2. L'état associe les adresses logiques (`resource.type.nom`, modules, instances) aux identifiants réels et mémorise attributs, dépendances et parfois secrets. Il peut contenir des mots de passe, clés et jetons en clair, d'où l'interdiction de le commiter et l'obligation d'un backend chiffré et restreint. Renommer une adresse sans `moved` ou `state mv` fait croire à une destruction et une création, avec perte de données possible.
3. `failurePolicy` est le comportement du webhook d'admission lorsque le contrôleur de politique est indisponible ou dépasse le timeout : `Ignore` laisse passer la requête, `Fail` la rejette. Le mode `Audit` (ou `dryrun`) est un choix d'évaluation quand le contrôleur fonctionne : la ressource est admise mais enregistrée comme violation. Les deux ne couvrent pas le même risque : disponibilité du contrôle et intention de bloquer.
4. Par exemple : (a) PR malveillante → protection de branche, CODEOWNERS et revue ; (b) clé cloud statique volée → OIDC à durée courte, moindre privilège et rotation ; (c) module/provider compromis → versions figées, lockfile, registre privé et vérification des checksums ; (d) fuite d'état → chiffrement, accès restreint et plan éphémère. Toute combinaison cohérente de trois menaces et contre-mesures est acceptable.
5. Parce que la conformité exige une gouvernance, une preuve de changement, des tests, une gestion des incidents, des dépendances et des exceptions. Un outil d'admission ne montre pas qui a approuvé un plan, ne remplace pas la séparation des devoirs, ne garantit pas la disponibilité du webhook et ne produit pas de SBOM ni de preuve de provenance. L'outil est un contrôle parmi d'autres dans un système de preuve.

</details>
<!-- DETAIL:FIN -->
