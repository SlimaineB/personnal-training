# Module 1 : Fondations de l'Infrastructure as Code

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
