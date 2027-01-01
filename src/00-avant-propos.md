# Avant-propos : mode d'emploi

<!-- ESSENTIEL:DEBUT -->
## En bref

Cette formation s'adresse à des **ingénieures et ingénieurs DevOps, SRE, platform et sécurité de niveau senior** qui connaissent déjà Git, la CI/CD, les conteneurs, Linux et le cloud, et qui veulent passer de « on lance des scanners dans la pipeline » à une **chaîne de valeur logicielle démontrablement sécurisée** : identités éphémères, builds isolés, artefacts signés et vérifiés, politiques exécutées à l'admission, détection à l'exécution, preuves pour l'audit et capacité de réponse à incident. Le fil rouge est volontairement **la chaîne d'approvisionnement logicielle** (*software supply chain*) : c'est la surface d'attaque qui a dominé les incidents 2025-2026, et c'est aussi le point de convergence des réglementations européennes, des référentiels techniques et des attentes des clients.

## Parcours du chapitre

- Comment utiliser ce support
- Le paysage a bougé : ce qui est nouveau et ce que cela change
- Parcours proposé sur six jours
- Les dix principes directeurs
- Préparer son environnement de TP
- 1.0 Comprendre les concepts
- 1.1 Ce qui se joue vraiment : quatre attaques, quatre leçons
- 1.2 Pourquoi DevSecOps échoue souvent
- 1.3 Anatomie d'une chaîne de valeur logicielle
- 1.4 Atelier de threat modeling : STRIDE
- 1.5 Référentiels : choisir, pas empiler
- 1.6 Prioriser les vulnérabilités : au-delà du CVSS
- 1.7 Le modèle opératoire : plateforme, champions, preuves
- 1.8 TP 1 : Modèle de menace d'une plateforme CI/CD
- 1.9 Vérifiez votre compréhension
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Cette formation s'adresse à des **ingénieures et ingénieurs DevOps, SRE, platform et sécurité de niveau senior** qui connaissent déjà Git, la CI/CD, les conteneurs, Linux et le cloud, et qui veulent passer de « on lance des scanners dans la pipeline » à une **chaîne de valeur logicielle démontrablement sécurisée** : identités éphémères, builds isolés, artefacts signés et vérifiés, politiques exécutées à l'admission, détection à l'exécution, preuves pour l'audit et capacité de réponse à incident.

Le fil rouge est volontairement **la chaîne d'approvisionnement logicielle** (*software supply chain*) : c'est la surface d'attaque qui a dominé les incidents 2025-2026, et c'est aussi le point de convergence des réglementations européennes, des référentiels techniques et des attentes des clients.

> **Objectifs de la formation**
>
> - Concevoir une architecture DevSecOps de bout en bout, avec des *guardrails* plutôt que des portes bloquantes.
> - Durcir une plateforme CI/CD réelle (GitHub Actions, GitLab CI, Jenkins) contre le *poisoned pipeline execution*, le vol de jetons, l'empoisonnement de cache et la compromission d'actions tierces.
> - Émettre, signer, vérifier et exploiter SBOM, attestations de provenance et VEX ; raisonner en niveaux SLSA.
> - Sécuriser conteneurs, Kubernetes, cloud et IaC avec des politiques exécutables (Pod Security, Kyverno/OPA, NetworkPolicy, Checkov/Conftest).
> - Supprimer les secrets statiques au profit d'identités de charge de travail à durée de vie courte (OIDC, SPIFFE, Vault).
> - Détecter et répondre aux incidents de supply chain et de runtime, y compris vis-à-vis des obligations de notification.
> - Sécuriser l'usage de l'IA (assistants de code, LLM, agents, MCP) et poser des garde-fous alignés sur les Top 10 OWASP LLM et Agentic.
> - Piloter la conformité (CRA, NIS2, DORA, AI Act, RGPD) et la maturité avec des métriques et une feuille de route réalistes.

**Durée** : environ 46 heures de contenu structuré, TP inclus (6 jours intensifs en présentiel), plus 1 h 30 d'examen final. **Niveau** : avancé. **Dernière mise à jour éditoriale** : décembre 2026.

## Comment utiliser ce support

Chaque module suit la même structure : objectifs, mise en situation, mécanismes expliqués en profondeur, exemples de configuration, pièges, points clés, travail pratique guidé (TP) et questions de compréhension. Les encadrés sont repérables à leur étiquette en tête :

- **Objectifs** : ce que vous devez savoir faire à la fin.
- **Pourquoi ça marche / comment ça marche** : le mécanisme technique expliqué, quand les encadrés sont utilisés.
- **À retenir** : les messages à conserver pour un entretien ou une revue d'architecture.
- **Piège** : l'erreur classique, souvent vécue en audit ou en incident réel.
- **Conformité** : le lien avec les textes, normes et échéances.
- **Risque 2026** : un cas réel récent et ce qu'il change dans la pratique.

Les TP sont conçus pour un **cluster local éphémère** (`kind`, `k3d` ou `minikube`, Docker/Podman) et une machine de 16 Go de RAM. Utilisez un compte GitHub ou GitLab de test, jamais un compte de production. Les commandes d'installation ne sont pas fournies : supposez que vous savez installer et épingler un binaire, et **vérifiez toujours la version et la signature** de l'outil que vous téléchargez. Pour les exemples de workflows, les versions d'actions sont représentées par `<sha-epingle>` : remplacez-les par un commit complet vérifié, ou utilisez un fichier de verrouillage de dépendances (`actions.lock`) lorsqu'il est disponible sur votre plateforme.

Chaque TP comporte des **commandes et des sorties attendues**. Les sorties sont indicatives : les versions d'outils évoluent et les noms de règles ou de chemins peuvent différer. Ce qui compte n'est pas de reproduire exactement l'affichage, mais de comprendre ce que vous vérifiez et pourquoi. Les corrigés et éléments de réponse commencent en annexe G.

## Le paysage a bougé : ce qui est nouveau et ce que cela change

Ce support est daté de décembre 2026. Voici les évolutions qui ont le plus d'impact sur les pratiques, et qui sont intégrées dans les chapitres.

| Sujet | État à jour | Impact concret |
|---|---|---|
| Menace supply chain | Campagne **TeamPCP** (mars 2026) : Trivy, actions GitHub et images Docker compromis, puis Checkmarx KICS, LiteLLM, Telnyx ; **Mini Shai-Hulud** (mai 2026) : TanStack, UiPath, Mistral, paquets npm et PyPI auto-propagés ; AsyncAPI (juillet 2026) ; LiteLLM (octobre 2026) | Les tags d'actions sont mutables, le cache CI est une surface d'attaque, les jetons OIDC peuvent être lus dans la mémoire du runner, et une provenance valide ne prouve pas que le workflow était sain |
| OWASP Top 10 | Édition **2025** finalisée (décembre 2025) : *A03 Software Supply Chain Failures* entre au 3ᵉ rang | La supply chain n'est plus une sous-catégorie « composants obsolètes » ; elle couvre builds, pipelines et distribution |
| Référentiels AppSec | **ASVS 5.0.0** (mai 2025) ; API Security Top 10 2023 toujours courant ; **LLM Top 10 2025** ; **Agentic Top 10 2026** (décembre 2025) ; **NHI Top 10 2025** | Les exigences de vérification sont à remapper vers ASVS 5 ; les risques liés aux agents et aux identités non humaines disposent de taxonomies dédiées |
| Supply chain technique | **SLSA v1.2** (novembre 2025) : Build Track L0-L3 et **Source Track L1-L4** ; **CycloneDX 1.7** (ECMA-424 2ᵉ éd.) ; CycloneDX 2.0 annoncé pour fin 2026 ; SPDX 3.0.1 (3.1 en RC) | La provenance ne se limite plus au build ; les politiques de revue de code deviennent des niveaux vérifiables |
| GitHub Actions | **Fichiers de verrouillage des actions** (`actions.lock`), politique « Require lockfile », *immutable releases*, claims `sub` OIDC immuables pour les dépôts créés après le 15 juillet 2026 | Les pins SHA restent utiles, mais les lockfiles et identités immuables deviennent le socle ; les politiques de confiance OIDC doivent être mises à jour |
| Réglementation UE | **CRA** : obligations de signalement applicables depuis le **11 septembre 2026** (24 h / 72 h / 14 jours ou 1 mois), application complète le **11 décembre 2027** ; **NIS2** : 24 États membres transposés en décembre 2026, paquet de simplification proposé en janvier 2026 ; **DORA** applicable depuis janvier 2025 ; **AI Act** : applicable depuis le 2 août 2026, échéances *high-risk* repoussées par l'AI Omnibus (décembre 2027 / août 2028) | La conformité devient un flux de preuves continues : SBOM, politique de vulnérabilités, notification d'incidents, registre tiers |
| Cryptographie | Migration **post-quantique** : NIST IR 8547 (dépréciation 2030, interdiction 2035), jalons NCSC 2028/2031/2035, CNSA 2.0 pour les systèmes de sécurité nationale américains, exigences ANSSI en cours ; CBOM dans CycloneDX 1.7 | Inventaire cryptographique (CBOM), agilité crypto et signature de code font partie de la feuille de route 2027-2030 |

> **Piège**
> Un support « à jour » n'est jamais un manuel de vérité permanente. Avant de citer une version, une échéance ou une exigence en comité ou en audit, vérifiez la source primaire (texte de loi, spécification, avis de l'éditeur). Les références sont regroupées en annexe.

## Parcours proposé sur six jours

Les durées indiquées par module incluent le TP associé. Comptez 7 à 8 heures de travail effectif par jour, pauses non comprises.

| Jour | Matin | Après-midi |
|---|---|---|
| **J1 : Socle, identités et code** | Module 1 : stratégie, risque, menace 2026, threat modeling, TP 1 (3 h 30) | Module 2 : identités, secrets, NHI, OIDC, TP 2 (3 h 30) |
| **J2 : Code et pipeline** | Module 3 : code sécurisé, SAST/SCA, dépendances, TP 3 (4 h) | Module 4 : CI/CD, build security, release durcie, TP 4 (4 h) |
| **J3 : Artefacts et plateformes** | Module 5 : SBOM, VEX, SLSA, Sigstore, TP 5 (4 h) | Module 6 : conteneurs, Kubernetes, politiques d'admission, TP 6 (4 h) |
| **J4 : Cloud et réponse** | Module 7 : cloud, IaC, politiques, post-quantique, TP 7 (4 h) | Module 8 : runtime, détection, réponse à incident, TP 8 (4 h) |
| **J5 : IA, gouvernance et conformité** | Module 9 : IA, LLM, agents, MCP, TP 9 (4 h) | Module 10 : gouvernance, CRA/NIS2/DORA, résilience, TP 10 (4 h) |
| **J6 : Pilotage et examen** | Module 11 : métriques, maturité, feuille de route (3 h) | Révision et examen final (1 h 30) |

En format auto-rythmé, comptez 55 à 70 heures pour lire, faire les TP et préparer l'examen. Les corrigés et éléments de réponse commencent en annexe G.

## Les dix principes directeurs

1. **La sécurité est une propriété de la chaîne, pas d'un outil.** Un scanner ne compense jamais une identité sur-privilégiée ou un workflow exécutant du code de fork.
2. **Moindre privilège, durée de vie courte.** Jetons éphémères, identités de charge de travail, permissions au niveau du job, aucun secret statique dans le cloud.
3. **Le chemin par défaut est le chemin sûr.** *Golden paths*, modèles de dépôt, composants réutilisables, politiques par défaut : la sécurité doit être plus simple que le contournement.
4. **Exécuter, c'est faire confiance à du code.** Tout code exécuté en CI (action, script, dépendance, cache) est du code hostile potentiel jusqu'à preuve du contraire.
5. **Construire une fois, promouvoir partout.** Jamais de reconstruction par environnement ; on signe et on vérifie des digests.
6. **Vérifier à l'usage.** Une signature ou une provenance non vérifiée au déploiement n'apporte qu'une fausse assurance.
7. **Défense en profondeur et cloisonnement.** Séparer les fiducies (PR non fiables / release / production), les comptes cloud, les runners et les réseaux.
8. **Détecter et répondre comme on déploie.** Journalisation, détection comportementale, playbooks et exercices font partie du produit.
9. **La preuve avant l'opinion.** SBOM, attestations, journaux d'audit, politiques versionnées et exceptions tracées.
10. **La sécurité est un produit interne.** Équipe plateforme, *security champions*, documentation, feedback, mesure de l'adoption, pas une police.

## Préparer son environnement de TP

| Outil | Usage dans la formation | Remarques |
|---|---|---|
| Docker ou Podman + `kind` / `k3d` | Clusters Kubernetes jetables | Ne pas exposer l'API server sur Internet ; détruire le cluster après le TP |
| `git`, `gh` ou `glab` | Dépôts de test, attestations, OIDC | Compte de test dédié, MFA activée, aucun secret réel |
| `gitleaks`, `semgrep`, `trivy`, `syft`, `grype` | Secrets, SAST, vulnérabilités, SBOM | Installer depuis les releases officielles, vérifier la signature/le hash |
| `cosign`, `rekor-cli` (optionnel) | Signature et vérification keyless | Préférer une identité OIDC de test ; ne jamais utiliser une clé de production |
| `checkov`, `conftest`, `kubectl`, `kube-bench`, `kyverno`, `falco` | IaC, politiques, Kubernetes, runtime | Utiliser des versions compatibles avec votre cluster local |
| `vault` (mode dev) ou OpenBao | Secrets dynamiques | Mode dev uniquement, jamais exposé au réseau |
| Comptes cloud sandbox | OIDC, rôles à privilèges minimaux | Budget et garde-fous activés ; ne pas utiliser les identifiants racine |

> **À retenir**
> Le niveau attendu à l'issue de la formation n'est pas de connaître les options de chaque outil, mais de savoir **justifier une architecture**, **choisir les contrôles proportionnés au risque** et **prouver que ces contrôles fonctionnent** en cas d'audit ou d'incident.

# Module 1 : Stratégie, risque et fondations DevSecOps

> **Objectifs**
>
> - Relier DevSecOps aux objectifs de livraison et de résilience de l'organisation.
> - Expliquer comment les grandes attaques de chaîne d'approvisionnement ont fonctionné et ce qu'elles changent pour vous.
> - Construire un modèle de menace de chaîne CI/CD et l'utiliser pour prioriser.
> - Choisir les bons référentiels (SSDF, ASVS, SLSA, SAMM, DSOMM, OWASP Top 10) sans les empiler.
> - Définir des seuils de remédiation fondés sur l'exploitabilité réelle, pas uniquement sur le score CVSS.
> - Organiser la fonction sécurité autour de *guardrails*, de *security champions* et de preuves automatisées.

**Durée** : 3 h 30 · **Prérequis** : expérience de la CI/CD en production · **TP associé** : TP 1.

## 1.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> **Ce qu'il faut déjà maîtriser** : le cycle de vie d'un logiciel (idée → code → build → déploiement → exploitation), Git et une CI (pipeline, job, artefact), notions de cloud et de conteneurs, et une première intuition du risque (actif, menace, vulnérabilité, impact).
>
> | Terme | Définition précise | Piège / confusion fréquente |
> |---|---|---|
> | **DevSecOps** | Intégration de la sécurité dans le flux de valeur avec responsabilités partagées et contrôles automatisés | Ce n'est ni une équipe « qui valide à la fin », ni un empilement d'outils |
> | **Shift left / shift right** | Left : prévenir tôt (conception, code, dépendances) ; right : détecter/observer en runtime | L'un ne remplace pas l'autre : le runtime voit ce que le code ne révèle pas |
> | **Chaîne de valeur logicielle** | Suite d'étapes et de confiances : source, CI, dépendances, artefacts, registre, runtime, exploitation | Chaque maillon a ses identités et son propre risque de compromission |
> | **Risque** | Combinaison d'une menace, d'une vulnérabilité, d'un actif et d'un impact | Le score CVSS brut ne mesure ni l'exposition réelle ni l'exploitabilité |
> | **Actif / menace / vulnérabilité** | Ce qu'on protège / ce qui peut nuire / la faiblesse exploitable | Une menace sans chemin d'exploitation n'est pas un scénario prioritaire |
> | **Modèle de menace** | Description structurée des actifs, frontières de confiance, acteurs, chemins et contrôles | Un modèle sans validation avec les équipes est un document décoratif |
> | **STRIDE** | Grille : Spoofing, Tampering, Repudiation, Information disclosure, DoS, Elevation of privilege | C'est une grille d'idées, pas une preuve : chaque menace doit devenir un contrôle testable |
> | **Frontière de confiance** | Endroit où l'identité ou le niveau de confiance change (internet → API, PR → runner, registre → cluster) | Les frontières les plus dangereuses sont souvent internes (CI → production) |
> | **Défense en profondeur** | Plusieurs contrôles indépendants sur un même chemin d'attaque | Empiler deux contrôles de même nature ne compense pas un angle mort commun |
> | **CVSS / EPSS / KEV** | Gravité normalisée / probabilité d'exploitation / catalogue des vulnérabilités effectivement exploitées | CVSS élevé ne veut pas dire exploité ; KEV sans contexte peut encore être non atteignable |
> | **Référentiel (ISO 27001, NIST CSF, SOC 2…)** | Cadre d'exigences ou de bonnes pratiques, à traduire en contrôles locaux | Un certificat ne prouve pas la sécurité d'un produit ; il prouve un système de management |
> | **Preuve** | Élément vérifiable et rattaché à un contrôle : log, test, politique versionnée, capture, attestation | Une capture manuelle sans date, auteur ni reproductibilité est une preuve faible |
> | **Contrôle préventif / détectif / correctif** | Empêche / révèle / rétablit | Un contrôle détectif sans procédure de réponse ne réduit pas l'impact |
> | **Exception / risque accepté** | Dérogation explicite, limitée, approuvée, avec compensation et date de revue | Une exception permanente devient une dette invisible |
> | **Modèle opératoire** | Qui possède, qui décide, qui outille, comment on mesure et prouve | Sans propriétaire, un contrôle automatisé finit désactivé ou ignoré |
>
> **Analogie de départ** : livrer un logiciel est une chaîne de fabrication. Le *shift left* inspecte les matières premières et les plans ; le *shift right* surveille les machines en fonctionnement. STRIDE est la liste des façons dont un sabotage peut se produire à chaque poste. La preuve est le carnet de contrôle signé, pas la promesse que « tout va bien ».
>
> **Lecture pas à pas d'un risque** : 1) quel actif (donnée, identité, production) ? 2) quel acteur et quel accès initial ? 3) quel chemin jusqu'à l'impact ? 4) quels contrôles l'arrêtent, et lesquels sont prouvés ? 5) quel impact résiduel accepte-t-on, qui le valide, et jusqu'à quand ?

**DevSecOps** n'est pas « ajouter un scanner à la fin » : c'est l'intégration de la sécurité dans le flux de valeur logicielle, avec des responsabilités partagées entre développement, sécurité et exploitation. Le principe du **shift left** consiste à détecter les problèmes le plus tôt possible (conception, code, dépendances), tandis que le **shift right** observe le comportement réel en production (runtime, incidents, télémétrie). Les deux sont nécessaires : un contrôle de conception ne voit pas une compromission runtime, et une détection runtime arrive trop tard pour éviter une faille de code.

La **chaîne de valeur** va de l'idée au code, aux dépendances, au build, aux artefacts, au déploiement et à l'exploitation. Chaque étape introduit des acteurs, des identités et des confiances : un dépôt, un runner, un registre, un cloud, un cluster. Le **threat modeling** (par exemple STRIDE) aide à identifier les actifs, les menaces et les chemins d'attaque avant de choisir des contrôles. Tous les risques ne se valent pas : on priorise selon l'impact, l'exposition, la facilité d'exploitation et l'efficacité du contrôle, pas seulement selon un score CVSS.

Un contrôle n'existe vraiment que s'il est **prouvé** : politique versionnée, test automatisé, journal, exception documentée, métrique de couverture et responsable. La sécurité réussit quand elle est une propriété de la plateforme et des boucles de feedback, pas quand elle dépend de la vigilance individuelle. Le module pose ce cadre : modèle de menace, référentiels, priorisation et modèle opératoire (plateforme, champions, preuves) qui sera décliné dans tout le cours.

## 1.1 Ce qui se joue vraiment : quatre attaques, quatre leçons

Avant de parler d'outils, prenons le temps de comprendre **comment** les attaquants ont réellement gagné ces dernières années. Tout le programme de la formation découle de ces modes opératoires.

### SolarWinds (2020) : quand le build lui-même est compromis

Des opérateurs liés à un service de renseignement russe ont compromis la chaîne de construction de la plateforme Orion de SolarWinds. L'attaque n'a pas commencé par une faille dans le code d'Orion : l'attaquant a d'abord pénétré le réseau de SolarWinds, puis il a utilisé les droits et les outils du **build** pour injecter une porte dérobée (SUNBURST) dans une mise à jour légitime. Environ 18 000 clients ont téléchargé et installé la mise à jour ; une poignée d'entre eux, dont des agences gouvernementales américaines, a ensuite été ciblée. La leçon tient en une phrase : **si l'attaquant contrôle le build, toutes les revues de code, tous les tests et toutes les signatures apposées après coup perdent leur valeur**. Le code source était propre ; le binaire ne l'était pas.

### xz-utils (2024) : la confiance sociale comme surface d'attaque

Pendant plus de deux ans, un attaquant a cultivé une réputation de contributeur utile sur le projet open source `xz`, jusqu'à devenir le mainteneur de fait de certaines parties. Il a ensuite poussé une modification dans les scripts de construction (liblzma 5.6.0 et 5.6.1) qui, lors de la fabrication de paquets, reprogrammait `sshd` sur les distributions Linux utilisant systemd. La porte dérobée a été découverte par hasard, peu avant la sortie de Debian unstable et Fedora rawhide, grâce au comportement anormal d'indicateurs de performance. Leçons : **les mainteneurs sont des identités critiques**, les attaques de type *social engineering* de longue durée sont réalistes, et une modification anodine du code de build peut être la charge utile.

### tj-actions/changed-files (mars 2025) : l'action qui exécute du code hostile

Un jeton compromis (via un `pull_request_target` mal configuré dans un dépôt lié) a permis à l'attaquant de réécrire des tags d'une GitHub Action très populaire, `tj-actions/changed-files`, pour qu'ils pointent vers un commit malveillant. Pendant des heures, les workflows qui référençaient `@v12` ont exécuté du code qui affichait dans les logs des secrets d'environnement. Leçons : **un tag est mutable**, une action tierce est une dépendance exécutée avec vos secrets, et les workflows de PR privilégiés sont une voie d'entrée.

### TeamPCP, Mini Shai-Hulud, AsyncAPI (2026) : l'ère de la propagation automatisée

En mars 2026, la campagne **TeamPCP** a compromis un compte de service lié à l'éditeur de l'outil de scan Trivy (Aqua). Des dizaines de tags d'actions GitHub ont été réécrits, des images Docker Hub malveillantes poussées, puis les identifiants récoltés ont été réutilisés contre Checkmarx KICS, LiteLLM et le SDK Telnyx en quelques jours (CVE-2026-33634, CVSS 9.4). En mai 2026, **Mini Shai-Hulud** a touché TanStack (84 versions malveillantes sur 42 paquets), UiPath, Mistral et d'autres : les paquets volaient les jetons via le conteneur de CI (lecture de la mémoire du runner dans `/proc/<pid>/mem` pour y trouver des jetons OIDC), exploitaient l'empoisonnement de cache et se propageaient via les identités `npm` compromises, y compris avec des publications légitimes par *trusted publishing*. En juillet 2026, le paquet AsyncAPI a été publié avec une **provenance valide**, le workflow lui-même avait été détourné et chargeait sa charge utile à l'import depuis IPFS. En octobre 2026, LiteLLM a de nouveau été frappé (version 1.107.0) via un compte mainteneur détourné.

La leçon centrale de ces incidents : **une provenance valide prouve que l'artefact a été construit par le pipeline, pas que le pipeline exécutait du code sain**. La confiance doit être gagnée à chaque étape : source, build, registre, déploiement, exécution.

> **Risque 2026 : ce que TeamPCP a changé**
> Les outils de sécurité eux-mêmes (scanners, actions, images d'analyse, SDK) sont devenus des vecteurs d'entrée. Un outil de sécurité « connu » n'a pas le droit à moins de rigueur qu'une dépendance métier : version épinglée, provenance vérifiée, identité bornée, exécution isolée. Et un runner qui exécute du code tiers ne doit jamais accéder, même temporairement, à des identifiants qui permettent de publier ou de déployer.

## 1.2 Pourquoi DevSecOps échoue souvent

La plupart des programmes DevSecOps échouent pour trois raisons qui n'ont rien à voir avec la technique.

### Raison 1 : La sécurité arrive comme une porte, pas comme un service

Les scanners bloquent la pipeline sans contexte. Les équipes apprennent à contourner : exceptions permanentes, désactivation, `continue-on-error: true`, jobs « non bloquants » que personne ne lit, ou pire, saut de la CI pour livrer plus vite. Le problème n'est pas que les équipes ne veulent pas de sécurité : c'est que le contrôle arrive **trop tard, sans priorisation et sans voie de sortie**. Un scanner qui remonte 400 résultats bloquants la veille d'une démo ne produit pas de la sécurité ; il produit du mépris pour la sécurité.

Comparez les deux approches. Dans un programme « gates », la sécurité dit *non* au moment où l'équipe a le plus d'investissement dans sa livraison. Dans un programme « guardrails », la sécurité rend le chemin par défaut **sûr**, fournit un moyen simple de corriger, et n'utilise le blocage que pour un petit ensemble de risques maîtrisés (secret détecté, vulnérabilité critique exploitable, image non signée en production).

### Raison 2 : On mesure l'activité, pas le risque

Le nombre de vulnérabilités trouvées, de scans exécutés ou de formations suivies ne dit rien sur la réduction du risque. Un scanner peut produire 10 000 alertes que personne ne traite : le chiffre est impressionnant et le risque inchangé. Les métriques utiles mesurent le **temps jusqu'à la remédiation des risques exploitables**, la **couverture de la provenance et de la vérification**, le **temps de détection et de confinement**, et la **réduction de la surface d'identités sur-privilégiées**. Nous détaillons ces métriques au Module 11.

### Raison 3 : On sécurise le code, pas la chaîne qui le transforme en production

Une application sans faille construite par un pipeline compromis reste compromise. Les attaques de 2024-2026 (xz, tj-actions, Shai-Hulud, TeamPCP, TanStack, AsyncAPI) ont toutes exploité le build, les mainteneurs, les actions, les caches ou les registres, pas une ligne de logique métier.

Le DevSecOps mature ne supprime pas les contrôles : il les **déplace au bon endroit**. La bonne question n'est pas « où mettre le scanner ? » mais : **quelle propriété de sécurité doit être garantie, à quel endroit, avec quelle preuve, pour quel coût de faux positif ?**

| Endroit | Propriété visée | Feedback attendu | Exemple de contrôle |
|---|---|---|---|
| IDE et poste | Prévenir avant le commit | Immédiat (secondes) | Extension SAST, secrets absents du poste, lockfiles, `pre-commit` |
| Revue de code (PR) | Conception et logique | Minutes à heures | Modèle de menace, checklist, revue par CODEOWNERS, analyse de diff |
| Build | Intégrité et composition | Minutes | Runner isolé, dépendances verrouillées, SBOM, provenance, scan bloquant ciblé |
| Artefact | Non-répudiation et identité | Secondes | Signature, attestation, digest, registre immuable |
| Déploiement | Politique et conformité | Secondes à minutes | Admission, vérification d'identité et de provenance, approbations |
| Exécution | Détection et réponse | Secondes à minutes | Falco/Tetragon, journaux corrélés, playbooks, rotation d'identités |

> **À retenir**
> DevSecOps = **sécurité systémique** (identités, intégrité, isolation, provenance) + **automatisation avec contexte** + **feedback rapide** + **preuves exploitables**. La sécurité n'est pas une étape dans le pipeline ; c'est une propriété de la chaîne entière.

## 1.3 Anatomie d'une chaîne de valeur logicielle

La chaîne de valeur logicielle moderne comporte au moins six zones de confiance distinctes. Une erreur de conception courante consiste à les traiter comme un seul domaine.

```text
  [1] Poste / IDE
        │  git push, PR
        ▼
  [2] SCM (GitHub/GitLab) ──── webhooks / événements ────┐
        │  déclenche workflow                             │
        ▼                                                ▼
  [3] CI/CD (runners, caches, artefacts) ◄────────► [4] Registres (images, paquets, SBOM)
        │  build, scan, sign, publie par digest          │
        └──────────────────────┬──────────────────────────┘
                               ▼
  [5] Déploiement & runtime (K8s, cloud, secrets, admission)
                               │
                               ▼
  [6] Tiers & open source (dépendances, actions, modèles, SaaS)
```

Chaque flèche est une **frontière de confiance**. La question de sécurité la plus utile est : **quel code ou quelle identité traverse cette flèche, et avec quels privilèges ?**

| Zone | Actifs sensibles | Menaces typiques | Contrôles structurants |
|---|---|---|---|
| **1. Poste développeur / IDE** | Code, jetons de dépôt, secrets locaux, extensions | Extension malveillante, dépôt piégé, `npm install` d'un paquet compromis, assistant IA qui exfiltre | Poste durci, moindre privilège, secrets absents du poste, scan des extensions, sandbox d'exécution |
| **2. Dépôt source et SCM** | Historique, branches protégées, identités, workflows | Compromission de compte mainteneur, PR malveillante, `pull_request_target`, prise de contrôle de CI | MFA/passkeys, règles de branche, revues par CODEOWNERS, protection des workflows, politiques d'organisation |
| **3. CI/CD et runners** | Jetons de publication, secrets, cache, artefacts | Empoisonnement de pipeline, empoisonnement de cache, vol de jetons OIDC, action tierce compromise | Permissions minimales, épinglage/verrouillage, runners éphémères isolés, séparation build/release |
| **4. Registres et artefacts** | Images, paquets, SBOM, signatures | Typosquatting, confusion de dépendances, substitution d'artefact, réécriture de tag | Registres privés, immutabilité, digests, signatures et vérification, quarantaine |
| **5. Déploiement et runtime** | Clés cloud, secrets applicatifs, données | Élévation de privilèges, mouvement latéral, admission laxiste, images non durcies | Identités de charge de travail, admission, politiques réseau, moindre privilège, eBPF/Falco |
| **6. Tiers et open source** | Dépendances, modèles, actions, fournisseurs SaaS | Compromission de mainteneur, compte abandonné, dépendance transitive | Inventaire (SBOM/AI-BOM), curation, délai d'adoption, provenance, due diligence |

### Les acteurs à considérer

Le modèle de menace moderne ne se limite pas à « l'attaquant externe ». Il faut considérer :

- **l'attaquant externe** qui cherche une faille exploitable ou un identifiant volé ;
- **l'insider malveillant ou négligent** qui a déjà des accès légitimes (le poste développeur, un mainteneur) ;
- **le mainteneur open source compromis** (xz, tj-actions, LiteLLM) ;
- **le fournisseur SaaS compromis** ou un sous-traitant ;
- **le bot ou l'automatisation qui dépasse son mandat** (un workflow qui dispose de plus de droits que nécessaire) ;
- **l'agent IA** qui exécute des outils avec les privilèges de son identité, et dont les instructions peuvent être détournées par du contenu (Module 9).

### Pourquoi les privilèges traversent les frontières

La quasi-totalité des incidents majeurs suit le même schéma : **un code non fiable s'exécute dans un contexte qui possède des privilèges**. Exemples concrets :

1. Une PR de fork exécute `npm test` dans un job `pull_request_target` qui a accès à un jeton d'écriture et aux secrets du dépôt.
2. Une action tierce référencée par tag est réécrite par son mainteneur compromis ; elle s'exécute avec le `GITHUB_TOKEN` du job et l'OIDC du job.
3. Un paquet npm malveillant exécute son installateur dans un runner avec des jetons cloud éphémères et des secrets de publication.
4. Une image non vérifiée arrive au cluster et utilise le compte de service monté par défaut.
5. Un outil de scan compromis (TeamPCP) lit les identifiants présents dans l'environnement du runner et les relaie.

Chaque fois, la contre-mesure est la même : **réduire les privilèges au niveau du job, isoler l'exécution, vérifier ce qui entre et ce qui sort, et détecter ce qui se passe**. Les modules suivants déclinent ce principe dans chaque zone.

## 1.4 Atelier de threat modeling : STRIDE

### Pourquoi un modèle de menace ?

Un modèle de menace n'a de valeur que s'il **aide à décider** : quels contrôles mettre en place, dans quel ordre, avec quel propriétaire, et comment vérifier qu'ils fonctionnent. Un document de 40 pages que personne ne relit n'est pas un modèle de menace. Un diagramme, dix risques et trois décisions datées en sont un.

### STRIDE appliqué à une pipeline

| Catégorie | Question | Exemple CI/CD | Contre-mesure |
|---|---|---|---|
| **S**poofing | Peut-on usurper une identité ? | Vol d'un jeton de publication ; PR signée par un compte compromis | OIDC, signatures, MFA, revue à deux personnes |
| **T**ampering | Peut-on altérer une donnée ou un artefact ? | Réécriture d'un tag d'action ; empoisonnement du cache ; image modifiée après build | Pins SHA/lockfiles, cache isolé, digests, signatures, registre immuable |
| **R**epudiation | Peut-on agir sans trace ? | Modification des règles de branche hors revue ; secrets exfiltrés sans journal | Journal d'audit SCM, journalisation centralisée, alertes sur changements de configuration |
| **I**nformation disclosure | Quelles données fuient ? | Jeton dans les logs, secrets dans un artefact, variables d'environnement lisibles par un job voisin | Masquage, permissions par job, isolation des runners, secrets à durée courte |
| **D**enial of service | Peut-on bloquer la chaîne ? | Suppression de paquets, saturation de runners, révocation massive de jetons | Miroirs/registres privés, quotas, plan de continuité |
| **E**levation of privilege | Peut-on gagner plus de droits ? | `GITHUB_TOKEN` en écriture sur un job de PR ; `pull_request_target` avec checkout du fork ; rôle cloud trop large | Permissions par défaut vides, séparation des workflows, conditions OIDC strictes |

### Les cinq questions du threat modeling utile

1. **Qu'est-ce qu'on construit et qu'est-ce qui compte ?** (actifs : code source, identités, jetons de publication, images, données clients)
2. **Par où un attaquant peut-il entrer ?** (PR, dépendance, action, cache, runner, registre, fournisseur)
3. **Quelle frontière de confiance est franchie ?** (code non fiable exécuté avec des secrets ? artefact non vérifié promu en production ?)
4. **Quel est le pire cas réaliste et son coût ?** (exfiltration de secrets cloud, publication d'une version malveillante, rançongiciel)
5. **Quel contrôle, quel propriétaire, quelle preuve ?** (une ligne de contrôle = une preuve vérifiable + une date de revue)

### Exemple travaillé

Reprenons le contexte du TP 1 : SaaS sur GitHub + Actions + GHCR + Argo CD + Kubernetes, trois workflows `pull_request_target` avec checkout du fork, actions référencées par tag, clés cloud statiques dans les secrets GitHub, pas de SBOM ni de signature. Voici ce que pourrait produire un atelier de 90 minutes.

```text
   Développeur ─PR─► Dépôt GitHub ─workflow PR─► Runner (pull_request_target)
                         │                              │
                         │                              ├─ checkout du fork (code non fiable)
                         │                              └─ accès secrets + GITHUB_TOKEN (écriture)
                         │
                         └─ tag v* ─► workflow release ─► Runner (secrets cloud statiques)
                                                          │
                                                          ▼
                                                  GHCR (tag mutable)
                                                          │
                                                          ▼
                                            Argo CD ─► Cluster K8s ─► Cloud (clés statiques)
```

| # | Risque | Frontière | Vraisemblance | Impact | Contrôle cible | Décision |
|---|---|---|---|---|---|---|
| R1 | PR de fork exécutée dans `pull_request_target` avec checkout → vol de secrets/jeton | PR → Runner privilégié | Élevée | Critique | Supprimer le checkout du fork dans le contexte privilégié ; runner sans secrets pour la PR ; `permissions: {}` | **Agir (30 j)** |
| R2 | Réécriture d'un tag d'action → exécution de code arbitraire dans la release | Tiers → Runner release | Moyenne | Critique | Épingler au SHA complet, verrouiller les dépendances de workflow, vérifier les mainteneurs | **Agir (30 j)** |
| R3 | Clés cloud statiques dans les secrets GitHub → exfiltration et persistance | Runner → Cloud | Moyenne | Critique | OIDC avec politique de confiance stricte, rôle minimal, suppression des clés | **Agir (30 j)** |
| R4 | Image promue par tag mutable, non signée | Registre → Cluster | Moyenne | Élevé | Digest, signature, provenance, vérification à l'admission | **Planifier (90 j)** |
| R5 | Agent IA de revue exposé à une prompt injection via un dépôt piégé | Dépôt → Agent → Outils | Moyenne | Élevé | Moindre agence, pas de secrets, approbation avant fusion (Module 9) | **Planifier (90 j)** |
| R6 | Cache CI empoisonné par une PR | PR → Cache partagé → Branche principale | Faible/Moyenne | Élevé | Cloisonner les caches, pas d'écriture depuis les PR non fiables | **Planifier (90 j)** |

Un bon atelier dure 90 minutes, réunit 4 à 6 personnes (dev, plateforme, sécurité, produit), produit un diagramme de flux et une liste de **10 risques maximum** avec propriétaire et échéance. Les modèles lourds (EBIOS RM, PASTA) sont utiles pour les systèmes critiques ou régulés ; pour une pipeline, un STRIDE ciblé + une revue de configuration suffisent souvent. Consignez le résultat dans le dépôt (`docs/threat-model.md`) et mettez-le à jour à chaque changement d'architecture (nouveau workflow, nouveau registre, nouvel agent).

> **Piège**
> Un modèle de menace qui ne mentionne ni les identités, ni les privilèges, ni les preuves se transforme en liste de souhaits. Pour chaque risque, demandez : **qui peut déclencher ce scénario aujourd'hui, avec quel droit, et quel journal permettrait de le constater ?** Si vous ne pouvez pas répondre, le risque n'est pas encore compris.

## 1.5 Référentiels : choisir, pas empiler

### Comment lire un référentiel sans se noyer

Un référentiel est une **grille de lecture**, pas une destination. Il répond à trois questions différentes : *que faire ?* (pratiques), *comment le prouver ?* (exigences vérifiables), *où en sommes-nous ?* (maturité). Classez chaque référentiel dans l'une de ces catégories avant de l'utiliser.

| Référentiel | Ce qu'il apporte | Ce qu'il ne fait pas | Usage recommandé |
|---|---|---|---|
| **NIST SSDF (SP 800-218)** | Pratiques de développement sécurisé organisées par tâches (PO, PS, PW, RV) | Pas de niveaux de maturité ni de preuve toute faite | Colonne vertébrale du programme ; langage commun avec l'audit ; profil IA (SP 800-218A) |
| **OWASP ASVS 5.0** | Exigences de vérification applicative (~350 exigences, 17 chapitres, 3 niveaux) | Ne couvre pas la chaîne CI/CD ni l'infrastructure | Cahier des charges de sécurité applicative et tests de recette |
| **OWASP Top 10 2025** | Sensibilisation aux risques applicatifs majeurs | N'est pas une liste de contrôle exhaustive | Priorisation, formation, revue de conception ; A03 pour la supply chain |
| **SLSA v1.2** | Niveaux de garantie sur le build (L1-L3) et la source (L1-L4) | Ne garantit pas que le code est sûr ; ne couvre pas le runtime | Feuille de route d'intégrité et de provenance |
| **OWASP SAMM 2** | Modèle de maturité organisationnel (5 fonctions, 15 pratiques) | N'est pas prescriptif sur les outils | Diagnostic de programme, plan de gouvernance |
| **OWASP DSOMM** | Maturité orientée pratiques DevSecOps (dimensions, niveaux) | Référentiel communautaire, pas une certification | Auto-évaluation d'équipe et suivi de progression |
| **OpenSSF Scorecard** | Signaux automatisables sur un dépôt open source | Ne remplace pas un audit du code | Curation des dépendances et suivi des projets critiques |
| **CIS Benchmarks** | Configuration durcie de systèmes, Kubernetes, conteneurs, clouds | Pas d'adaptation au contexte applicatif | Socle d'infrastructure, scanné avec `kube-bench`, `trivy config`, etc. |

### Exemple : une seule mesure, quatre référentiels

Prenons une mesure concrète : « les actions tierces sont épinglées à un commit et verrouillées ». Elle satisfait simultanément :

- **SSDF** : PW.4 (réutilisation de logiciels tiers de confiance), PS.3 (intégrité des composants) ;
- **SLSA** : exigence de base de la piste Build (dépendances de build entièrement déclarées et verrouillées) ;
- **OpenSSF Scorecard** : *Pinned-Dependencies* ;
- **CRA** : gestion des risques et des composants dans la documentation technique et le SBOM.

C'est le signe d'un bon contrôle : **il sert plusieurs cadres sans effort supplémentaire**. Si un contrôle ne satisfait qu'une case d'un tableur, demandez-vous quel risque réel il réduit.

### Comment choisir

- **Colonne vertébrale** : SSDF (organisation) ou ASVS (produit applicatif).
- **Maturité** : SAMM ou DSOMM, un seul, avec un rythme de réévaluation (trimestriel ou semestriel).
- **Preuve technique** : SLSA + SBOM + attestations, mesurés par des données de pipeline.
- **Sensibilisation** : OWASP Top 10 2025, Top 10 LLM, Top 10 Agentic, NHI Top 10 selon les surfaces.
- **Infrastructure** : CIS Benchmarks comme socle, adaptés par des politiques d'admission.

> **Piège**
> Vouloir « être conforme à tout » produit un inventaire de contrôles sans priorités. Un programme mature sait dire : *voici les cinq contrôles qui réduisent le plus notre risque cette année, voici les référentiels qu'ils satisfont, voici les preuves collectées, voici le prochain palier.*

## 1.6 Prioriser les vulnérabilités : au-delà du CVSS

### Ce que mesure (et ne mesure pas) chaque indicateur

Le score **CVSS** mesure la gravité intrinsèque d'une vulnérabilité, pas le risque qu'elle soit exploitée **dans votre contexte**. Un CVSS 9.8 dans une bibliothèque jamais appelée et non exposée peut attendre ; un CVSS 6.5 exploité activement sur votre ingress public est une urgence.

- **CVSS 4.0** : vecteur de base (exploitabilité, impact), vecteur de menace (état d'exploitation, niveau de maturité de l'exploit), vecteur environnemental (exigences de sécurité, facteurs atténuants). Utile pour la communication et la comparaison, insuffisant pour décider seul.
- **EPSS** : probabilité d'exploitation dans les 30 jours (score 0-1, avec percentile). Utile pour hiérarchiser, à croiser avec l'exposition réelle.
- **CISA KEV** (ou équivalents locaux) : exploitation active connue. Une vulnérabilité KEV est traitée comme une urgence, surtout si elle est joignable.
- **SSVC** (Stakeholder-Specific Vulnerability Categorization, CISA) : arbre de décision en quatre points (exploitation, automatisable, impact technique, impact sur la mission) qui produit *Act / Attend / Track / Track\**.
- **Atteignabilité et exposition** : la fonction vulnérable est-elle appelée ? le service est-il exposé ? l'exécution de code à distance est-elle réellement possible ? Les analyseurs d'atteignabilité et le contexte de déploiement répondent à ces questions.
- **VEX** : statut *not affected*, *affected*, *fixed*, *under investigation*, pour éviter de courir après des CVE non exploitables et documenter la décision.

### Mettre en œuvre SSVC en dix minutes

SSVC n'exige pas d'outil. Pour chaque vulnérabilité, répondez dans l'ordre :

1. **Exploitation** : *active* (KEV, exploitation observée), *PoC* (preuve de concept publique), *none* (aucune preuve publique).
2. **Technique automatisable** : *yes* (exploit automatisable/versatile, verrouillage), *no*.
3. **Impact technique** : *high* (contrôle total, données sensibles), *medium* (dégradation partielle), *low*.
4. **Mission et bien-être** : *high* (arrêt de service, sécurité des personnes), *medium*, *low*.

La combinaison donne une décision : **Act** (traiter immédiatement), **Attend** (traiter si un autre événement survient), **Track** (surveiller), **Track\*** (surveiller avec attention). L'important n'est pas la théorie exacte de l'arbre, mais la **discipline** : des critères explicites, appliqués de la même manière par toute l'équipe, avec une trace de la décision.

### Exemple de triage

| CVE | Contexte | CVSS | EPSS | KEV | Atteignable ? | Décision | Délai |
|---|---|---|---|---|---|---|---|
| CVE-A | Bibliothèque de parsing d'images sur l'API publique | 9.8 | 0,72 | Oui | Oui | Act, urgence | 24-72 h |
| CVE-B | Bibliothèque de test unitaire, non déployée | 9.8 | 0,10 | Non | Non | Track, mettre à jour au prochain cycle | 30 jours |
| CVE-C | Composant de rendu PDF, exploit PoC public, fonction non appelée | 8.1 | 0,35 | Non | Non (VEX documenté) | Track\*, surveillance, réévaluation si exposition change | 90 jours / revue |
| CVE-D | Composant interne, KEV, mais service non exposé et accès authentifié | 7.5 | 0,60 | Oui | Difficilement | Act, mitigation compensatoire + correctif | 72 h |
| CVE-E | Bibliothèque utilitaire, CVSS 5.3, non exploitable (fallback) | 5.3 | 0,02 | Non | Non | Prochaine fenêtre de maintenance | 180 jours |

### Politique de SLA et exceptions

| Exemple de politique SLA (à calibrer par l'organisation) | Délai cible de remédiation |
|---|---|
| Critique, KEV ou EPSS ≥ 0,5, joignable | 24 à 72 h (ou mitigation compensatoire immédiate) |
| Critique non KEV | 7 jours |
| Élevée | 15 à 30 jours |
| Moyenne | 90 jours |
| Faible | 180 jours ou prochaine fenêtre de maintenance |
| CVE non affectée (VEX documenté) | Pas de remédiation ; revue à chaque changement majeur |

Les exceptions doivent être **explicites, datées, limitées dans le temps, justifiées par un risque résiduel et approuvées par un propriétaire nommé**. Une exception qui n'expire jamais est une dette de sécurité déguisée. Le registre des exceptions est un objet de pilotage : on y regarde le nombre, l'âge, les motifs récurrents (qui indiquent un problème de conception ou de priorisation) et les exceptions expirées.

> **À retenir**
> Prioriser, c'est **décider et tracer**. Un triage sans contexte, c'est du bruit sophistiqué ; un triage fondé sur KEV, EPSS, l'exposition et l'atteignabilité, c'est du risque maîtrisé.

## 1.7 Le modèle opératoire : plateforme, champions, preuves

Le DevSecOps à l'échelle est un problème de **produit interne**. Le modèle qui fonctionne le mieux combine :

- **Une équipe plateforme** propriétaire du chemin par défaut : modèles de dépôts, workflows réutilisables, politique d'organisation, registre, identités, portail développeur. Elle fournit des **golden paths** : si sécuriser un dépôt correctement est un `git clone` d'un modèle et un fichier de configuration de dix lignes, les équipes le font. Si c'est un ticket vers la sécurité et trois semaines d'attente, elles contournent.
- **Des politiques versionnées (*policy as code*)** : règles de branche, politiques d'admission, règles OPA/Kyverno, contrôles SCM, configurables via PR et testées. Une politique non testée est une panne en puissance ; une politique modifiable sans revue est une faille.
- **Des security champions** dans les équipes produit : relais de pratique, revue de conception, détection des faux positifs, remontée des frictions. Comptez 1 champion pour 8 à 12 développeurs, avec du temps budgété et une reconnaissance formelle. Le champion n'est pas « le responsable sécurité de l'équipe » ; c'est un développeur qui a une compétence et un mandat.
- **Un flux de preuves continu** : SBOM par release, attestations de provenance, journaux d'audit, résultats de scans exportés en SARIF/OSCAL ou dans un entrepôt, VEX, registre des exceptions. L'audit ne doit pas être un projet à part : il consomme ce que la pipeline produit déjà.
- **Une boucle de feedback** : mesures exposées aux équipes (pas seulement au comité), rétrospectives sans blâme après incident, ajustement des seuils et des politiques.

### Répartition des responsabilités (exemple)

| Activité | Plateforme | Équipe produit | Sécurité | Direction |
|---|---|---|---|---|
| Golden path CI/CD | Responsable | Consommatrice | Revue | Finance |
| Politique de vulnérabilités | Outillage | Remédiation | Propriétaire | Approuve les SLA |
| Modèle de menace | Outillage | Animateur | Facilitation | Valide les risques acceptés |
| Réponse à incident | Soutien technique | Première ligne selon astreinte | Coordination, notification | Communication de crise |
| Preuves de conformité | Collecte | Fournit les preuves produit | Mise en correspondance | Signe les déclarations |
| Formation et champions | Programme | Participation | Contenu | Budget |

### Comment démarrer : 30 / 60 / 90 jours

- **30 jours** : inventaire des dépôts, workflows, identités et secrets critiques ; corriger les risques immédiats (MFA, permissions, `pull_request_target`, secrets exposés, actions non épinglées) ; choisir deux ou trois équipes pilotes ; mesurer l'état initial (provenance, vulnérabilités KEV, couverture des contrôles).
- **60 jours** : golden path disponible avec CI sécurisée, SBOM et provenance ; premier tableau de bord par équipe ; premier exercice de réponse à incident sur table ; registre d'exceptions en place.
- **90 jours** : généralisation aux dépôts critiques ; vérification à l'admission en production ; revue de menace de la plateforme ; rapport à la direction avec trois indicateurs et une décision demandée.

> **Piège : la sécurité sans budget de temps**
> Un programme qui exige des équipes un nouvel outil chaque mois sans réduire leur charge produit du contournement. Chaque nouveau contrôle doit être livré avec : un golden path, une explication de ce qu'il détecte, une procédure de faux positifs, et si possible une automatisation qui **réduit** le travail manuel.

## 1.8 TP 1 : Modèle de menace d'une plateforme CI/CD

**Objectif** : produire un modèle de menace exploitable en 60 à 90 minutes.

**Contexte** : une application SaaS (API + front + base PostgreSQL) hébergée sur un cloud majeur, 40 développeurs, GitHub Enterprise, GitHub Actions, images poussées vers GHCR, déploiement Kubernetes via Argo CD. Trois environnements (dev, staging, prod). Les releases sont déclenchées par des tags `v*`. Une équipe sécurité de 3 personnes. Un scanner SAST et un scanner d'images sont déjà dans la CI. Aucune signature d'image, aucun SBOM, secrets cloud stockés en secrets GitHub, workflows de PR avec `pull_request_target` pour les commentaires de preview.

### Étape 1 : Dessiner le flux et les frontières (15 min)

Sur un tableau blanc ou un fichier texte, placez : développeur → dépôt → PR → workflow → runner → registre → Argo CD → cluster → cloud. Pour chaque flèche, notez :

- ce qui traverse (code, jeton, image, événement) ;
- qui contrôle le contenu ;
- quels privilèges sont disponibles côté destinataire ;
- quel journal garde la trace.

Livrable attendu : un diagramme comme celui de la section 1.4, avec au moins quatre frontières identifiées : *fork → runner privilégié*, *action tierce → runner*, *registre → cluster*, *cluster → cloud*.

### Étape 2 : Identifier actifs et acteurs (10 min)

Listez les actifs dans un tableau : code source, jetons de publication, secrets cloud, images, SBOM, credentials de base de données, comptes Argo CD. Ajoutez les acteurs du contexte : développeurs, plateforme, sécurité, fournisseur cloud, mainteneur d'action, mainteneur npm, agent IA de revue de code.

### Étape 3 : Appliquer STRIDE et prioriser (30 min)

Pour chaque frontière, posez les six questions STRIDE. Limitez-vous à **10 risques maximum** en fusionnant les doublons. Pour chaque risque, remplissez :

| Colonne | Contenu attendu |
|---|---|
| ID | R1, R2… |
| Scénario | « Une PR de fork … permet à l'attaquant de … » |
| Frontière | La flèche traversée |
| Vraisemblance | Faible / Moyenne / Élevée |
| Impact | Faible / Moyen / Élevé / Critique |
| Contrôle existant | Ce qui existe déjà et son efficacité réelle |
| Contrôle cible | Ce qu'il faut ajouter, avec propriétaire |
| Preuve | Comment on vérifie que le contrôle fonctionne |
| Effort | S / M / L |
| Décision | Agir (30 j) / Planifier (90 j) / Surveiller |

### Étape 4 : Choisir les trois actions à 30 jours (10 min)

Votre rendu est recevable si :

- au moins un risque lie une **PR non fiable** à un **secret ou un jeton d'écriture** ;
- une action cible concerne le **pinning/verrouillage des actions** ;
- une action cible concerne la **suppression des jetons cloud statiques** au profit d'OIDC ;
- une action cible concerne la **provenance et la signature des images** avec vérification à l'admission ;
- chaque action a un propriétaire, un effort, une preuve et une date.

### Étape 5 : Débriefing (10 min)

Répondez à l'oral :

1. Quel risque a le meilleur rapport réduction/effort ? Lequel est le plus souvent oublié par les équipes ?
2. Si vous ne pouviez financer qu'une seule action, laquelle choisiriez-vous et pourquoi ?
3. Quel indicateur suivrez-vous pour savoir si l'action a fonctionné ?
4. Qui doit être alerté si le contrôle échoue et comment le saura-t-on ?

> **Piège**
> Un modèle de menace qui tient sur 12 pages ne sera pas relu. Tenez-le sur une page (diagramme + tableau + trois décisions) et archivez-le dans le dépôt, avec une date de revue à six mois.

## 1.9 Vérifiez votre compréhension

1. Pourquoi la compromission du système de build de SolarWinds rend-elle inutiles les revues de code effectuées après l'incident ?
2. Qu'est-ce qui distingue une attaque de type xz d'une simple vulnérabilité dans un paquet npm ?
3. Pourquoi un tag d'action GitHub est-il une frontière de confiance dangereuse ?
4. Quelle propriété de sécurité SLSA ne garantit-elle pas, même à Build L3 ?
5. Expliquez la différence entre CVSS, EPSS et KEV, avec un exemple où les trois donnent des réponses différentes.
6. Pourquoi une exception de vulnérabilité doit-elle avoir une date d'expiration et un approbateur nommé ?
7. Quels sont les avantages et les limites d'un security champion par rapport à une équipe sécurité centrale ?
8. Dans le contexte du TP 1, pourquoi la vérification à l'admission est-elle indispensable même si l'image est signée à la publication ?

**Éléments de réponse**

1. Parce que la mise à jour distribuée aux clients a été produite par un build compromis : le binaire ne correspondait pas au code source revu.
    - La revue vérifie le code, pas l'intégrité de la transformation code → artefact.

2. Il s'agit d'une attaque de longue haleine par ingénierie sociale visant la chaîne de confiance du mainteneur, avec une charge utile dans les scripts de build, et non d'une faiblesse accidentelle exploitable à distance.
    - Les contrôles sont différents : revue des changements de build, séparation des responsabilités, reproductibilité.

3. Parce qu'un tag est mutable : son propriétaire (ou un attaquant qui contrôle son compte) peut le faire pointer vers un autre commit à tout moment, sans que les consommateurs voient de changement de version.
    - Le SHA complet est immuable.

4. SLSA garantit des propriétés sur le processus de build et la provenance :
    - Il ne garantit ni que le code source est sûr, ni que le pipeline n'a pas été détourné pour produire une charge malveillante (cf. AsyncAPI 2026), ni que l'artefact est sûr à l'exécution.

5. CVSS mesure la gravité théorique :
    - EPSS la probabilité d'exploitation à 30 jours
    - KEV l'exploitation active observée.
    - Exemple : CVE critique dans un composant non appelé (CVSS 9.8, EPSS 0,05, pas KEV) → mise à jour planifiée
    - CVE moyenne sur un ingress public exploitée (CVSS 6.5, KEV) → urgence.

6. Pour empêcher qu'un risque accepté temporairement devienne une suppression définitive d'un contrôle, pour obliger à réévaluer lorsque le contexte change, et pour que la responsabilité de l'acceptation soit traçable en audit.

7. Avantages : connaissance du contexte, rapidité de traitement, adoption par les pairs.
    - Limites : temps disponible, risque de conflit d'intérêts, dépendance à une personne, besoin d'un cadre et d'une animation.

8. Parce que signer à la publication ne prouve pas que l'image déployée est celle qui a été signée : un tag peut être réécrit, une image peut être substituée dans le registre ou poussée directement dans le cluster.
    - La vérification à l'admission contrôle l'identité (digest) et la signature de ce qui s'exécute réellement.


> **À retenir**
> - La surface d'attaque prioritaire est la **chaîne** : SCM, CI, registre, déploiement.
> - Un modèle de menace sert à **décider** et à **tracer** des arbitrages, pas à produire un document décoratif.
> - Priorisez avec **KEV, EPSS, exposition et atteignabilité**, pas avec le seul CVSS.
> - La sécurité à l'échelle est un **produit interne** : chemin par défaut, champions, politiques et preuves.
<!-- DETAIL:FIN -->
