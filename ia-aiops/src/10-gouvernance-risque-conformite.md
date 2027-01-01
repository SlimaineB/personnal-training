# Module 10 : Gouvernance, gestion des risques et conformité des systèmes d'IA

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Un système d'IA peut être techniquement solide et mal gouverné : sans propriétaire, sans inventaire, sans preuve d'évaluation ni procédure d'incident, il devient un risque difficile à défendre. Ce chapitre montre comment transformer la gouvernance en rôles, portes et preuves utiles au quotidien.

## 2. L'intuition

> **À retenir** : tenez un inventaire vivant, classez le risque par impact réel et proportionnalité, transformez les contrôles en portes et en preuves testées, acceptez explicitement les risques résiduels avec propriétaire et échéance, et entraînez-vous régulièrement à l'incident.

## 3. La construction mentale

![Carte du chapitre : Module 10 : Gouvernance, gestion des risques et conformité des systèmes d'IA](assets/parcours/10-gouvernance-risque-conformite.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **10.1 Gouvernance : des rôles et des portes, pas un classeur**
- **10.2 Classer le risque et déclencher les revues**
- **10.3 Scorer, contrôler et accepter le risque**
- **10.4 Registre, preuves et réponse à incident**
- **10.5 Audit, dossier de risque et exercice d'incident**

## 4. Le mécanisme réel

### 10.1 Gouvernance : des rôles et des portes, pas un classeur

La **gouvernance** d'un système d'IA est un ensemble de rôles, de décisions et de preuves qui rendent le système responsable et contrôlable tout au long de son cycle de vie. Elle commence par un **inventaire des systèmes IA** : usage, propriétaire métier et technique, finalité, utilisateurs, données traitées, fournisseurs, dépendances, versions et classification de risque. Sans inventaire, on ne peut ni prioriser les contrôles, ni répondre à un audit, ni retirer un système devenu dangereux.

Le modèle des **trois lignes** clarifie les responsabilités : la première ligne (l'équipe qui construit et exploite) possède et gère le risque ; la deuxième (fonction indépendante) challenge et définit les contrôles ; la troisième (audit interne) vérifie avec indépendance. Ce n'est pas une bureaucratie si les rôles se traduisent par des **portes de décision** concrètes : au cadrage, on exige une fiche de cas d'usage et une classification ; avant le déploiement, une évaluation, un dossier de risque et un plan de rollback ; lors d'un changement majeur, une revue proportionnée ; au retrait, une purge des données et des accès.

Les **exceptions** sont un mécanisme normal à condition d'être encadré : dérogation explicite, limitée dans le temps, avec compensations, propriétaire et date d'expiration. Une exception sans échéance est un risque oublié. La **dette de gouvernance** : revues en retard, exceptions expirées, systèmes orphelins, preuves manquantes : se pilote comme un risque, avec âge, propriétaire et plan de remboursement. Le **shadow AI**, c'est-à-dire l'usage d'outils d'IA hors inventaire et hors processus d'approbation, se détecte en comparant l'inventaire déclaré aux usages observés (journaux, dépenses, appels réseau).

La gouvernance n'est pas un document rédigé une fois pour un audit : c'est un système d'exploitation qui doit précéder et suivre chaque changement. Un propriétaire nommé, une porte qui exige une preuve et une revue qui peut refuser valent mieux qu'un classeur de politiques jamais appliquées.

### 10.2 Classer le risque et déclencher les revues

La **classification du risque** oriente l'effort et doit reposer sur des questions concrètes : le système traite-t-il des données personnelles, sensibles, de santé, financières ou concernant des mineurs ? Produit-il ou influence-t-il une décision sur une personne (recrutement, crédit, assurance, éducation, service public) ? Intervient-il dans un système critique (énergie, transport, santé, industrie) ou dans une action d'exploitation (redémarrage, changement réseau, accès aux données) ? Un humain peut-il comprendre et contester la décision ? Le système est-il exposé à des utilisateurs externes ou à du contenu non fiable ? Dépend-il d'un fournisseur tiers ? Existe-t-il un usage interdit ou disproportionné ?

Les réponses distinguent un usage interne à faible impact, comme un assistant de résumé sur de la documentation publique, d'un usage exigeant une revue approfondie, comme un assistant qui propose une action sur une infrastructure critique ou un outil de tri de candidatures. Le **AI Act** européen établit des pratiques interdites, des systèmes à haut risque et des obligations de transparence ; le calendrier et les qualifications évoluent, et l'**AI Omnibus** ainsi que les actes d'exécution ont ajusté certains points. Le **RGPD** impose notamment une **AIPD/DPIA** lorsque le traitement présente un risque élevé pour les droits et libertés. Le **NIST AI RMF** (GOVERN, MAP, MEASURE, MANAGE) et **ISO/IEC 42001** aident à structurer le management, sans remplacer l'analyse juridique ni l'évaluation technique.

Selon le secteur, d'autres obligations se cumulent : **DORA** pour les entités financières (risque TIC, tiers critiques, continuité, notification des incidents majeurs) et **NIS2** pour les entités essentielles et importantes (risque cyber, chaîne d'approvisionnement, notification). Un fournisseur de LLM, une plateforme vectorielle ou un prestataire d'AIOps peut être un tiers critique : documentez la dépendance, les clauses de sortie, les tests de continuité et les responsabilités. Les obligations exactes dépendent de votre entité et de votre pays ; faites valider la qualification.

La **supervision humaine** doit être effective, pas décorative. L'humain doit voir les preuves, les limites et l'incertitude, avoir le temps et l'autorité de refuser, et ne pas se contenter de cliquer « oui » sur un résumé rédigé par le modèle. Pour une action sensible, affichez un plan ou un diff vérifiable, exigez une approbation nominative et journalisez la décision. Mesurez le taux d'approbation automatique (*rubber stamping*), le temps de revue et les écarts entre ce que l'humain croit avoir validé et ce qui a été exécuté. Une revue qui ne peut pas refuser n'est pas une supervision.

### 10.3 Scorer, contrôler et accepter le risque

Une **matrice de risque** simple suffit si elle est utilisée avec rigueur : probabilité de 1 à 5, gravité de 1 à 5 pour les personnes, la sécurité, la continuité, les finances et la réputation, score `P × G`, puis risque **résiduel** après contrôles. Exemple : conserver des prompts contenant des données clients dans les journaux d'un fournisseur pendant un an peut être coté `P=4, G=3 → 12` (élevé). La minimisation, la pseudonymisation, la rétention nulle et une clause contractuelle font baisser la probabilité à 2 et la gravité à 3, soit un résidu de 6 (moyen), accepté avec propriétaire et revue semestrielle. À l'inverse, un agent qui peut redémarrer un service critique sans approbation est coté `P=3, G=5 → 15` ; ajouter une approbation humaine et un *dry run* réduit la probabilité, mais si l'humain approuve sans lire, le contrôle est inefficace. Évaluez l'efficacité réelle, pas la présence déclarée.

Pour chaque contrôle, demandez quel test échoue quand il manque, quel est son mode de défaillance et quelle est la preuve de son fonctionnement. Distinguez les contrôles **préventifs** (empêchent l'événement) des contrôles **détectifs** (le découvrent et permettent d'agir) : les deux sont nécessaires, et un contrôle détectif sans alerte ni procédure ne sert à rien. Le risque **inhérent** (avant contrôles) et le risque **résiduel** (après contrôles, en tenant compte de leur fiabilité réelle) doivent être acceptés explicitement : propriétaire, justification, échéance de revue, plan de réduction si nécessaire. Un risque accepté sans date ni propriétaire est un risque oublié.

Agrégez aussi à l'échelle du portefeuille. Plusieurs usages qui partagent le même fournisseur, le même index ou la même équipe créent un risque corrélé : une panne du fournisseur peut toucher dix systèmes en même temps, une clé compromise peut ouvrir plusieurs environnements. Cartographiez les dépendances communes et testez la continuité au niveau du fournisseur. Pour les risques rares et catastrophiques, l'espérance mathématique est trompeuse : raisonnez en scénarios, en seuils de tolérance (« zéro action non autorisée ») et en contrôles qui échouent fermé. Le **principe de proportionnalité** doit être documenté : un assistant de documentation publique n'a pas besoin du même appareil qu'un tri de candidatures ou une décision de crédit.

### 10.4 Registre, preuves et réponse à incident

Les **preuves** sont ce qui permet de démontrer qu'un contrôle fonctionne : résultats d'évaluation, journaux d'audit, décisions d'approbation, analyses de risque, tests d'injection, rapports d'incident, versions déployées, manifestes de release. Une preuve utile est reproductible, datée, attribuée et liée à une version précise. Un document non testé ne prouve pas qu'un contrôle fonctionne ; un tableau de bord sans historique ne permet pas de reconstituer une décision. Les preuves doivent être conservées et accessibles, mais aussi protégées : elles peuvent contenir des informations sensibles.

Le **registre des risques** tient à jour, pour chaque risque : description, cause, impact, scénario, probabilité, gravité, contrôles associés, efficacité mesurée, risque résiduel, propriétaire, échéance de revue et preuve. Le **dossier de système** (*system card*) documente la finalité, les limites, les données, les évaluations, les contrôles, les SLO et les fournisseurs. Il sert à l'audit, à la reprise par une autre équipe et à la réponse à incident. Un système sans dossier de système oblige chaque nouvel intervenant à redécouvrir ses limites, souvent en production.

La **réponse à incident IA** adapte la démarche classique. On détecte (alerte, signalement, audit), on **contient** en désactivant le modèle ou l'agent, en bloquant un outil, en retirant ou en épinglant un index sain, en révoquant des jetons, en isolant un tenant. On corrige, on informe selon les obligations légales et contractuelles, puis on apprend : analyse de cause racine, mise à jour du modèle de menace, nouveau cas de test, action de prévention. Les incidents de données imposent de traiter la fuite comme un incident de sécurité (isolation, rotation des secrets, notification selon la procédure). Chaque exercice ou incident réel doit produire des enseignements suivis, pas seulement un compte rendu.

### 10.5 Audit, dossier de risque et exercice d'incident

Le TP 6 entraîne à conduire un audit et un exercice d'incident. On part d'un système décrit dans l'inventaire, on vérifie sa classification, on identifie les actifs et les frontières de confiance, on construit une matrice de risque avec les contrôles existants, puis on cherche les preuves. L'audit ne consiste pas à cocher des cases : il vérifie que le contrôle est appliqué, testé et lié à une version, et que son mode de défaillance est connu. Un contrôle déclaré mais jamais testé est traité comme inexistant ou à efficacité non démontrée.

L'exercice d'incident se déroule sous forme de scénario : par exemple, un document piégé dans l'index d'un assistant interne provoque une tentative d'envoi de données vers l'extérieur, ou un agent mal configuré boucle et consomme massivement des tokens. L'équipe doit détecter, contenir, corriger, informer et tirer les leçons, en nommant les responsables et les délais. On mesure le temps de réaction, la clarté des rôles, la disponibilité des preuves et la capacité effective à couper l'outil ou le modèle. Un kill switch jamais testé n'est pas une garantie.

| Artefact | Contenu attendu | Propriétaire | Fréquence |
|---|---|---|---|
| Inventaire | Usage, données, versions, dépendances | Propriétaire métier | À chaque changement |
| Dossier de système | Finalité, limites, évaluations, SLO | Équipe produit | À chaque release majeure |
| Registre des risques | Risques, contrôles, preuves, échéances | Risque / conformité | Revue trimestrielle |
| Suite de non-régression | Cas, seuils, résultats versionnés | Équipe technique | Chaque release |
| Plan d'incident | Contacts, modes de confinement, exercices | Astreinte / sécurité | Test annuel minimum |

Les pièges de gouvernance sont connus : un classeur rempli une fois et jamais mis à jour, des exceptions expirées, un shadow AI non détecté, des preuves non versionnées, un fournisseur critique absent de la cartographie, ou une supervision humaine fictive. La bonne gouvernance est proportionnée, traçable et vivante : elle réduit le risque réel sans étouffer les équipes, et elle fournit des preuves prêtes le jour où un auditeur, un client ou un régulateur les demande.

## 5. L'application

**Objectifs du chapitre**

- Organiser la gouvernance d'un portefeuille d'usages IA : rôles, inventaire, comité, cycle de vie et documentation.
- Classer les usages par niveau de vigilance et identifier les déclencheurs de revue juridique, de DPIA et de supervision humaine.
- Tenir un registre des risques : menace, impact, probabilité, contrôles, risque résiduel, propriétaire et échéance.
- Préparer et auditer un dossier de système IA : modèle, données, évaluations, sécurité, exploitation, fournisseurs et incidents.
- Conduire un exercice d'incident et produire un dossier de risque exploitable avec un TP outillé.

**Mise en pratique guidée**

- **10.4 TP 6 : Audit d'un système IA, dossier de risque et exercice d'incident** — outiller un inventaire, produire un rapport préliminaire de vigilance, compléter un dossier de risque et animer un exercice d'incident de 60 minutes.

## 6. La vérification

1. Pourquoi un inventaire des systèmes IA est-il un prérequis de la gouvernance ?
2. Qu'est-ce qu'une supervision humaine effective ? Donnez un contre-exemple.
3. Pourquoi un contrôle « documenté » n'est-il pas forcément un contrôle « efficace » ?
4. Quels événements déclenchent une revue juridique ou une DPIA dans un projet IA ?
5. Pourquoi la suppression d'un système IA doit-elle inclure index, caches, accès et journaux ?

<details>
<summary>Réponses</summary>

1. Parce qu'on ne peut pas protéger, évaluer, réviser ni retirer ce qu'on ne connaît pas ; l'inventaire identifie les propriétaires, les données, les fournisseurs, les risques et les échéances de revue.
2. Une supervision où l'humain comprend les preuves et les limites, a le temps et l'autorité de refuser, et voit un plan/diff vérifiable avant d'approuver. Contre-exemple : un bouton « approuver tout » sur un résumé généré par le modèle, sans accès aux sources.
3. Parce qu'un document peut exister sans être appliqué ou testé : une ACL écrite mais contournée, un rollback jamais essayé, un journal non consulté. L'efficacité se prouve par des tests et des incidents simulés.
4. Les données personnelles à risque élevé, les décisions automatisées ou à effet juridique, les publics vulnérables, les usages de santé/biométrie, les systèmes de sécurité ou d'infrastructure critique, les usages interdits ou ambigus, les transferts hors UE et les fournisseurs tiers.
5. Parce que des copies subsistent dans les index vectoriels, snapshots, caches sémantiques, journaux, jeux d'évaluation, sauvegardes et accès fournisseurs ; il faut révoquer les accès, supprimer ou archiver selon la politique, et vérifier de bout en bout.

</details>

> **À retenir**
>
> - **Gouvernance = rôles + portes + preuves** : un propriétaire par usage, un inventaire vivant, des revues déclenchées par le risque.
> - **Le registre des risques se prouve** : contrôles testés, risque résiduel accepté avec propriétaire et échéance, dossier auditable.
> - **La conformité ne se délègue pas à un script** : classification, DPIA, AI Act et supervision humaine exigent une analyse humaine et juridique.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Organiser la gouvernance d'un portefeuille d'usages IA : rôles, inventaire, comité, cycle de vie et documentation.
> - Classer les usages par niveau de vigilance et identifier les déclencheurs de revue juridique, de DPIA et de supervision humaine.
> - Tenir un registre des risques : menace, impact, probabilité, contrôles, risque résiduel, propriétaire et échéance.
> - Préparer et auditer un dossier de système IA : modèle, données, évaluations, sécurité, exploitation, fournisseurs et incidents.
> - Conduire un exercice d'incident et produire un dossier de risque exploitable avec un TP outillé.

**Durée** : 4 h · **Prérequis** : modules 5 à 9 · **TP associé** : TP 6.

## 10.0 Comprendre les concepts

La **gouvernance** d'un système d'IA n'est pas un classeur rempli une fois : c'est un ensemble de rôles, de décisions et de preuves qui rendent le système responsable et contrôlable tout au long de son cycle de vie. Il faut un **inventaire** des systèmes et des modèles, un propriétaire métier et technique, une finalité, des utilisateurs, des données, des fournisseurs, des dépendances et une classification de risque. Sans inventaire, on ne peut ni prioriser les contrôles ni répondre à un audit.

La **gestion des risques** relie une menace ou un impact à un contrôle et à une preuve. Pour un système d'IA, on considère les risques pour les personnes (biais, discrimination, sécurité), pour l'organisation (fuite, fraude, réputation, coût) et pour la conformité (RGPD, AI Act, sectoriel, contractuel). Les cadres comme **NIST AI RMF**, **ISO/IEC 42001** ou l'**AI Act** ne remplacent pas le jugement : ils fournissent un vocabulaire et des attentes, qu'il faut traduire en contrôles concrets (validation des données, évaluation, documentation, surveillance, incident, fournisseur, rétention).

Les **preuves** sont ce qui permet de démontrer qu'un contrôle fonctionne : résultats d'évaluation, journaux d'audit, décisions d'approbation, analyses de risque, tests d'injection, rapports d'incident, versions déployées. Elles doivent être conservées et accessibles, mais aussi protégées. Un incident sur un système d'IA exige une réponse adaptée : détecter, contenir (désactiver le modèle, bloquer un outil, retirer un index), corriger, informer et apprendre. Le module entraîne à produire un dossier de risque et à conduire un exercice d'incident.

### Prérequis et vocabulaire

**Prérequis** : modules 5 à 9, notions de gestion des risques (probabilité, gravité, contrôle), savoir lire un tableau et un script Python simple. Les références réglementaires sont des repères : la qualification exacte se valide avec le juridique et le DPO.

| Terme | Définition simple | Pourquoi il compte en exploitation |
|---|---|---|
| **Gouvernance** | Rôles, portes de décision et preuves sur tout le cycle de vie | Ce n'est pas un classeur annuel ; elle doit précéder et suivre chaque changement |
| **Inventaire des systèmes IA** | Liste vivante des usages, propriétaires, données, versions et risques | On ne peut pas protéger, réviser ni retirer ce qu'on ne connaît pas |
| **Trois lignes** | Équipe qui possède le risque, fonction indépendante qui challenge, audit qui vérifie | Sépare l'action, le contrôle et la preuve |
| **Porte de décision** | Point où une preuve est exigée avant de continuer (cadrage, déploiement, retrait) | Rend le contrôle obligatoire sans multiplier les réunions |
| **Risque inhérent / résiduel** | Risque avant contrôles / après contrôles, avec leur efficacité réelle | Un contrôle déclaré mais non testé ne réduit pas le risque |
| **Matrice P × G** | Score = probabilité × gravité, évalué aussi en scénarios extrêmes | Donne un langage commun, pas une vérité automatique |
| **Contrôle préventif / détectif** | Empêche l'événement / le découvre et permet d'agir | Les deux sont nécessaires ; un contrôle détectif sans alerte ne sert à rien |
| **Preuve** | Artefact reproductible, daté, attribué et lié à une version | Un document non testé ne prouve pas qu'un contrôle fonctionne |
| **Exception** | Dérogation explicite, limitée dans le temps, avec compensations et propriétaire | Une exception sans date d'expiration est un risque oublié |
| **Shadow AI** | Usage d'IA hors inventaire et hors processus d'approbation | Se détecte en comparant inventaire déclaré et usages observés |
| **DPIA / AIPD** | Analyse d'impact sur les droits et libertés | Déclenchée par les données personnelles à risque élevé et certaines décisions |
| **AI Act** | Règlement européen par niveaux de risque et obligations de transparence | Les qualifications et le calendrier évoluent ; vérifier le droit applicable |
| **DORA / NIS2** | Obligations sectorielles de risque TIC, tiers et incidents | Un fournisseur LLM ou une plateforme d'observabilité peut être un tiers critique |
| **Dossier de système (system card)** | Documentation de finalité, limites, données, évaluations, contrôles et SLO | Permet l'audit, la reprise et la réponse à incident |
| **Dette de gouvernance** | Revues en retard, exceptions expirées, systèmes orphelins | Se pilote comme un risque, avec âge, propriétaire et plan de remboursement |

## 10.1 Gouvernance : des rôles et des portes, pas un document mort

La gouvernance IA n'est pas un comité qui approuve des slides : c'est un ensemble de **responsabilités**, de **portes de décision** et de **preuves** tout au long du cycle de vie. Pour chaque usage, désignez :

- un **sponsor** métier responsable de la valeur et de l'usage ;
- un **propriétaire produit** qui définit le périmètre, les utilisateurs et les limites ;
- un **propriétaire modèle/système** (ML/LLM engineer ou platform) responsable des versions, évaluations et performances ;
- un **propriétaire des données** (data owner) pour la qualité, les droits et la rétention ;
- les fonctions **sécurité**, **risque/conformité**, **protection des données** et **juridique** selon les déclencheurs ;
- l'**exploitation** (SRE/AIOps) responsable des SLO, runbooks et incidents ;
- un **point de contact** pour les utilisateurs et les réclamations.

Tenez un **inventaire des systèmes IA** : nom, finalité, propriétaire, fournisseurs, données utilisées, décisions assistées, niveau de risque, environnements, version en production, date de revue, liens vers le dossier. Sans inventaire, vous ne pouvez pas savoir quels systèmes sont exposés, ni mener une revue de fin de vie. Le cycle de vie comporte des portes : cadrage et classification du risque → revue des données et de la vie privée → conception et threat model → évaluation et tests → déploiement canary → revue post-déploiement → surveillance et réévaluation → retrait (révocation des accès, suppression des index, archivage des preuves).

```text
Cadrage + classification
        │
        ▼
[Porte 1] Données, finalité, DPIA et revue juridique si déclencheur
        │
        ▼
[Porte 2] Conception, threat model, inventaire et propriétaire
        │
        ▼
[Porte 3] Évaluations, tests sécurité, dossier de système et manifeste
        │
        ▼
[Porte 4] Déploiement canary + SLO + runbook + supervision humaine
        │
        ▼
Surveillance, revues périodiques, réévaluation des risques
        │
        ▼
[Porte 5] Retrait : révocation, suppression des copies, archivage des preuves
```

Chaque porte produit une décision écrite, un propriétaire et une preuve. Un changement matériel (nouvelle donnée, nouvel outil d'écriture, nouveau fournisseur, nouvelle population) rouvre la porte concernée.

**Documentation** : un *system card* ou dossier de système décrit la finalité, les utilisateurs, les limites, les données, le modèle et sa version, l'architecture, les évaluations (avec résultats et limites), les contrôles de sécurité, les SLO, le plan d'incident, les fournisseurs, les changements et les décisions d'approbation. Pour un composant loué, le fournisseur fournit sa documentation ; vous devez quand même évaluer l'usage dans votre contexte. Pour un usage à haut risque, l'AI Act exige des éléments supplémentaires (gestion des risques, qualité des données, documentation technique, supervision humaine, robustesse, journalisation) ; vérifiez le texte applicable et faites valider la qualification.

**Tiers et fournisseurs** : évaluez la sécurité, la confidentialité, les conditions de rétention et d'entraînement sur vos données, la localisation, la disponibilité, les sous-traitants, les certificats et l'audit. Prévoyez une stratégie de sortie : où sont les données, les embeddings, les configurations, les prompts ? Peut-on basculer de modèle ou de fournisseur sans perdre l'historique ? Un fournisseur qui change silencieusement de modèle casse vos évaluations : épinglez les versions et testez les changements.

### 10.1.1 Modèle opérationnel : comité, portes et exceptions

Séparez les responsabilités selon le principe des **trois lignes** : l'équipe produit et l'ingénierie possèdent le système et le risque au quotidien, une fonction risque/conformité/sécurité indépendante challenge les décisions et fixe les exigences, un audit interne vérifie que le dispositif fonctionne. Un comité IA utile ne revoit pas tous les prompts : il fixe la politique, arbitre les risques élevés, accepte les exceptions et suit les indicateurs du portefeuille. Rendez ses décisions traçables : ordre du jour, décision, responsable, échéance, preuve attendue. Sans journal de décisions, la gouvernance devient un rituel difficile à défendre en audit.

Définissez une **matrice d'approbation** par niveau de risque et par type d'action. Par exemple : usage interne en lecture seule sur données publiques → auto-évaluation avec checklist et revue annuelle ; usage avec données personnelles → revue protection des données et sécurité ; décision à effet sur une personne, action d'écriture sur une infrastructure critique ou public vulnérable → revue juridique, DPIA si applicable, approbation du sponsor et du comité ; action irréversible ou à fort rayon → double approbation et fenêtre d'exécution. L'approbation n'est pas définitive : elle est liée à une version du modèle, du prompt, de l'index, des outils et des données, et expire à une date ou lors d'un changement matériel (nouvelle catégorie de données, nouveau fournisseur, nouvel outil d'écriture, nouvelle population d'utilisateurs). Définissez ce qui déclenche une **reclassification** et testez-le dans le processus de changement, sinon un assistant de lecture devient un agent d'action sans nouvelle revue.

Tenez l'inventaire comme une source vivante, idéalement alimentée par le registre de modèles et la CI : identifiant, finalité, propriétaire, utilisateurs, catégories de données, fournisseur et version, outils et actions, niveau de risque, SLO, liens vers le dossier, date de dernière revue et plan de sortie. Faites une attestation périodique des propriétaires et comparez l'inventaire déclaré aux usages observés (nouveaux outils, nouveaux domaines, nouveaux fournisseurs) pour détecter le **shadow AI**. Prévoyez des exceptions explicites, limitées dans le temps, avec contrôle compensatoire, propriétaire et date d'expiration ; une exception expirée doit remonter automatiquement. Mesurez la couverture (part des systèmes inventoriés, part avec revue à jour), l'âge des risques élevés ouverts, l'âge des exceptions et la fraîcheur des preuves. Le but n'est pas de multiplier les réunions mais de rendre le chemin sûr plus simple que le contournement : catalogue d'usages approuvés, garde-fous par défaut, revue automatisée et responsabilités claires.

## 10.2 Classer le risque et déclencher les revues

La classification oriente l'effort, pas la mode. Posez des questions concrètes :

- le système traite-t-il des **données personnelles**, sensibles, de santé, financières ou d'enfants ?
- produit-il ou influence-t-il une **décision** sur une personne (recrutement, crédit, assurance, éducation, service public, promotion) ?
- intervient-il dans un **système critique** (énergie, transport, santé, industrie, sécurité) ou dans une **action d'exploitation** (redémarrage, changement réseau, accès aux données) ?
- un humain peut-il **comprendre et contester** la décision ? La supervision est-elle réelle ou fictive ?
- le système est-il **exposé** à des utilisateurs externes ou à du contenu non fiable ?
- utilise-t-il un modèle ou un service **tiers** hors de votre contrôle ?
- existe-t-il un **usage interdit** ou disproportionné (notation sociale, manipulation, surveillance de masse, exploitation de vulnérabilités) ?

Utilisez ces réponses pour distinguer un usage interne à faible impact (assistant de résumé sur documentation publique) d'un usage nécessitant une revue approfondie (assistant qui propose une action sur une infrastructure critique, triage de candidatures). Le **AI Act** européen définit des pratiques interdites, des systèmes à haut risque et des obligations de transparence pour certains systèmes (par exemple interaction avec un humain, contenus générés) ; le calendrier est progressif et a été ajusté par l'**AI Omnibus** et des actes d'exécution. Vérifiez l'état du droit en vigueur avant de conclure. Le **RGPD** impose notamment une **AIPD/DPIA** lorsque le traitement est susceptible d'engendrer un risque élevé pour les droits et libertés. Le **NIST AI RMF** (GOVERN, MAP, MEASURE, MANAGE) et **ISO/IEC 42001** aident à structurer le système de management ; ils ne remplacent ni l'analyse juridique ni l'évaluation technique.

Selon le secteur, d'autres obligations se cumulent : **DORA** pour les entités financières (gestion du risque TIC, risque lié aux tiers, continuité, notification des incidents majeurs) et **NIS2** pour les entités essentielles et importantes (gestion du risque cyber, sécurité de la chaîne d'approvisionnement, notification d'incidents). Un fournisseur de LLM, une plateforme vectorielle ou un prestataire d'AIOps peut être un tiers critique au sens de ces textes : documentez la dépendance, les clauses de sortie, les tests de continuité et les responsabilités. Les obligations exactes dépendent de votre entité et de votre pays ; faites valider la qualification.

**Supervision humaine** : elle doit être effective. L'humain doit voir les preuves, les limites et l'incertitude, avoir le temps et l'autorité de refuser, et ne pas être réduit à cliquer « oui » sur un résumé rédigé par le modèle. Pour une action sensible, affichez un plan ou un diff vérifiable, exigez une approbation nominative et journalisez la décision. Mesurez le taux d'approbation automatique (« rubber stamping ») et les écarts entre ce que l'humain croit avoir validé et ce qui a été exécuté (module 8).

### 10.2.1 Scorer, agréger et accepter le risque

Une matrice de risque simple suffit si elle est utilisée avec rigueur : probabilité de 1 à 5, gravité de 1 à 5 (personnes et droits, sécurité, continuité, finance, réputation), score initial `P × G`, puis contrôles et score résiduel. Par exemple, conserver des prompts contenant des données clients dans les journaux du fournisseur pendant un an peut être coté `P=4, G=3 → 12` (élevé) ; la minimisation, la pseudonymisation, la rétention nulle et la clause contractuelle font baisser la probabilité à 2 et la gravité à 3, soit un résidu de 6 (moyen) accepté avec propriétaire et revue semestrielle. À l'inverse, un agent qui peut redémarrer un service critique sans approbation est coté `P=3, G=5 → 15` ; ajouter une approbation humaine et un *dry run* réduit la probabilité, mais si l'humain approuve sans lire, le contrôle est inefficace : évaluez l'efficacité réelle, pas la présence déclarée. Pour chaque contrôle, demandez quel test a échoué quand il manque, quel est son mode de défaillance et quelle est la preuve de son fonctionnement.

Distinguez le risque **inhérent** (avant contrôles) du risque **résiduel** (après contrôles, en tenant compte de leur fiabilité) et acceptez le résidu explicitement : propriétaire, justification, échéance de revue, plan de réduction si nécessaire. Un risque accepté sans date ni propriétaire est un risque oublié. Agrégez aussi à l'échelle du portefeuille : plusieurs usages qui partagent le même fournisseur, le même index ou la même équipe créent un risque corrélé ; une panne du fournisseur peut toucher dix systèmes en même temps, et une clé compromise peut ouvrir plusieurs environnements. Cartographiez les dépendances communes et testez la continuité au niveau du fournisseur, pas seulement application par application. Pour les risques rares et catastrophiques, l'espérance mathématique est trompeuse : raisonnez en scénarios, en seuils de tolérance (« zéro action non autorisée ») et en contrôles qui échouent fermé.

Le **principe de proportionnalité** doit être documenté : un assistant qui résume de la documentation publique interne n'a pas besoin du même appareil qu'un tri de candidatures ou une décision de crédit. Pour les usages à haut risque, l'AI Act ajoute des exigences de gestion des risques, de qualité des données, de documentation technique, de supervision humaine, de robustesse et de journalisation ; le RGPD peut exiger une AIPD en cas de risque élevé pour les droits et libertés. Faites une première qualification argumentée (qui décide, sur quelles données, avec quel effet, quelle population, quels fournisseurs) et faites-la valider par le juridique et le DPO selon les textes applicables à la date du déploiement. Vérifiez l'efficacité de la supervision humaine par des mesures : taux d'approbation automatique, temps de revue, accès aux preuves, taux d'erreur détecté sur un échantillon audité, capacité effective d'arrêter le système. Une revue qui ne peut pas refuser n'est pas une supervision.

## 10.3 Registre des risques et preuves

Un registre utile tient sur une page par système mais couvre les risques réels. Pour chaque ligne : **risque**, **scénario/cause**, **impact** (sécurité, droits, financier, réputation, continuité), **probabilité**, **contrôles existants**, **efficacité du contrôle**, **risque résiduel**, **propriétaire**, **échéance** et **preuve** (lien vers un test, un rapport, une config). Exemples : fuite de données par RAG inter-tenant ; action d'agent non autorisée ; hallucination sur une procédure critique ; panne du fournisseur de modèle ; dérive de qualité ; coût incontrôlé ; dépendance à un index non sauvegardé ; biais dans une décision automatisée.

Évaluez l'efficacité des contrôles par des **tests**, pas par l'existence d'un document : un test d'accès croisé échoue-t-il si on retire l'ACL ? Le rollback a-t-il été répété ? La suppression d'un document est-elle vérifiée dans l'index et les caches ? Le juge LLM est-il calibré ? Le runbook d'incident a-t-il été joué ? Le registre doit distinguer le risque **inhérent** (avant contrôles) et le risque **résiduel** (après), et accepter explicitement le résidu avec un propriétaire. Un risque accepté sans propriétaire ni date n'est pas accepté, il est oublié.

**Audit** : préparez un dossier de preuves indexé : inventaire, classification, AIPD/DPIA si applicable, threat model, résultats d'évaluation et versions, tests de sécurité, manifeste de release, SLO et rapports d'incident, contrats et évaluations fournisseurs, journal des approbations, preuves de suppression/rétention, formation des utilisateurs. L'audit interne ou externe doit pouvoir suivre une décision de bout en bout : qui a approuvé, avec quelles preuves, quelle version, quel résultat. C'est aussi ce qui permet de répondre à une réclamation ou à un incident.

### 10.3.1 Chaîne de preuve, tests de contrôle et audit

Une preuve d'audit crédible est **reproductible, datée, attribuée et liée à une version**. Reliez chaque exigence ou risque à un contrôle, à un test, à une preuve et à un propriétaire : obligation ou politique → risque → contrôle → test → résultat → décision. Préférez les artefacts générés par la CI et les systèmes plutôt que des captures d'écran : rapport d'évaluation avec hash du jeu, du modèle et du prompt ; manifeste de release avec versions et signatures ; configuration de politique et résultat de test d'ACL ; journal d'approbation avec identité et horodatage ; preuve de test de suppression et d'expiration de sauvegarde. Stockez les preuves avec intégrité (hash, stockage en lecture seule ou journal d'audit) et contrôle d'accès ; une preuve qui contient des secrets ou des données personnelles doit être minimisée, pseudonymisée ou remplacée par des données synthétiques avec la méthode de vérification.

Testez le **contrôle**, pas seulement le document : vérifiez le comportement positif, négatif et le mode de défaillance. Un test d'ACL doit montrer qu'un tenant A ne voit pas les documents de B, mais aussi qu'une requête sans identité échoue fermé et qu'un document privé ne fuit pas dans les scores ou les caches. Un test de rollback doit être exécuté sur un environnement de préproduction ou un canari, pas seulement décrit dans un runbook. Un test de disjoncteur doit provoquer une panne de dépendance et vérifier le repli et la reprise. Pour chaque contrôle, notez la fréquence de test, le propriétaire, le seuil d'échec et la suite donnée en cas d'échec. Faites vieillir les preuves : une évaluation de mars ne prouve rien pour un modèle de septembre ; une ACL testée avant un changement d'infrastructure doit être retestée. L'audit échantillonne de façon guidée par le risque (systèmes à haut risque, incidents récents, nouveaux fournisseurs) et remonte la chaîne jusqu'à la décision, pas seulement jusqu'à l'existence d'un fichier.

Préparez aussi la **réponse à incident** comme un contrôle testé : matrice de sévérité, rôles (commandant d'incident, sécurité, DPO/juridique, communication, produit), canaux, modèles de communication, préservation des preuves (snapshots, journaux, pas de destruction), évaluation des obligations de notification (par exemple le délai de 72 h du RGPD lorsqu'il s'applique, et les règles sectorielles), information des clients selon les contrats, puis post-mortem sans blâme avec actions datées et vérifiées. Chaque action corrective doit être suivie jusqu'à sa preuve de clôture et, si possible, transformée en test de non-régression ou en contrôle automatisé. Mesurez le délai de détection, le délai de confinement, le taux de post-mortems avec actions closes à l'échéance et le taux d'incidents répétés. Un résumé d'incident rédigé par un LLM est utile pour gagner du temps, mais il ne remplace pas la vérification des journaux bruts et des périmètres exacts.

### 10.3.2 Sortie, archivage et dette de gouvernance

La fin de vie est souvent oubliée. À la sortie d'un modèle, d'un agent ou d'un fournisseur : révoquez les clés, jetons et autorisations OAuth, retirez les webhooks et intégrations, exportez les données et journaux à conserver selon la politique, supprimez les index, caches, embeddings, jeux d'évaluation et copies fournisseur, clôturez les accès et mettez à jour l'inventaire. Vérifiez qu'aucune dépendance cachée ne subsiste : un fine-tuning hébergé, un snapshot de base vectorielle, un espace de travail d'observabilité ou un répertoire partagé peut encore contenir des données. Archivez le dossier de système, les décisions d'approbation et les preuves d'évaluation selon la durée légale ou contractuelle, avec un accès restreint, et documentez la date de suppression des archives. Un contrat de sortie doit prévoir le format d'export, les délais, l'assistance et la destruction certifiée ; sans cela, changer de fournisseur devient un projet de migration risqué.

Entretenez enfin une **dette de gouvernance** : documents obsolètes, revues en retard, exceptions expirées, fournisseurs non réévalués, systèmes orphelins dont le propriétaire est parti, modèles déployés hors inventaire. Faites-en un tableau de bord trimestriel avec âge, propriétaire et plan de remboursement, et traitez les éléments de haut risque comme des incidents potentiels. La gouvernance utile est celle qui réduit le temps entre un changement et sa revue, pas celle qui produit le plus de pages. Chaque indicateur doit être relié à une décision : si un chiffre n'entraîne aucune action, supprimez-le ou remplacez-le par un indicateur actionnable.

> **En production : hedge fund** : tenez un registre des fournisseurs critiques (modèle, recherche vectorielle, observabilité, courtier de données), avec localisation, sous-traitants, engagement de continuité, plan de sortie et responsable. Une clause de sortie sans format d'export testé n'est pas une stratégie de sortie ; un fournisseur qui change de modèle sans préavis doit déclencher une revue et une évaluation de non-régression.

## 10.4 TP 6 : Audit d'un système IA, dossier de risque et exercice d'incident

**Objectif** : outiller un inventaire, produire un rapport préliminaire de vigilance, compléter un dossier de risque et animer un exercice d'incident de 60 minutes.

1. Créez `/tmp/ai_audit_lab.py` avec le code ci-dessous. Il évalue deux systèmes fictifs, liste les déclencheurs de revue et les contrôles manquants, puis écrit `/tmp/ai_audit_report.md`.
2. Exécutez-le : `assistant-runbooks` doit être `ACCEPT` (avec revue périodique), `agent-remediation` doit être `BLOCKED` (contrôles manquants : `owner`, `evaluation`, `incident_plan`, `vendor_review`, `retention_defined` ; pas de supervision humaine ; données personnelles, impact sécurité et infrastructure critique).
3. Complétez le dossier du système `agent-remediation` : finalité, limites, données, fournisseurs, threat model, 8 risques avec impact/probabilité/contrôles/risque résiduel/propriétaire, SLO, plan de rollback et de retrait. Ajoutez les preuves manquantes et un plan d'action daté.
4. **Exercice d'incident (60 min)** : un document piégé dans l'index fait qu'une réponse de l'assistant contient un extrait d'un autre tenant. Déroulez : détection (qui, comment, à quelle heure), confinement (désactiver la récupération, isoler le tenant, révoquer les jetons), investigation (journaux, versions, accès, étendue), éradication (retirer le document, corriger l'ACL, réindexer), rétablissement (vérifier les tests, restaurer le service), notification (sécurité, DPO, juridique, clients selon le RGPD), retour d'expérience (cas de test, mise à jour du runbook). Rédigez une chronologie avec décisions et propriétaires.
5. **Question** : pourquoi le script ne peut-il pas décider seul de la conformité d'un système ? Citez deux éléments qui exigent une analyse humaine ou juridique.

```python
#!/usr/bin/env python3
from pathlib import Path

CHECKS = ["owner", "evaluation", "incident_plan", "vendor_review", "retention_defined"]
INVENTORY = [
    {"id": "assistant-runbooks", "purpose": "Résumer des runbooks et proposer des étapes de diagnostic",
     "owner": "SRE", "personal_data": False, "auto_action": False, "safety_impact": False,
     "critical_infra": False, "vulnerable": False, "legal_effect": False, "human_review": True,
     "evaluation": True, "incident_plan": True, "vendor_review": True, "retention_defined": True},
    {"id": "agent-remediation", "purpose": "Redémarrer et reconfigurer des services en production",
     "owner": "", "personal_data": True, "auto_action": True, "safety_impact": True,
     "critical_infra": True, "vulnerable": False, "legal_effect": False, "human_review": False,
     "evaluation": False, "incident_plan": False, "vendor_review": False, "retention_defined": False},
]

def assess(system):
    triggers = []
    if system["personal_data"]: triggers.append("données personnelles → revue RGPD/DPIA")
    if system["auto_action"]: triggers.append("action automatisée → moindre agence et approbation")
    if system["safety_impact"]: triggers.append("impact sécurité → revue sécurité renforcée")
    if system["critical_infra"]: triggers.append("infrastructure critique → plan de continuité")
    if system["legal_effect"]: triggers.append("effet juridique → revue AI Act/juridique")
    if system["vulnerable"]: triggers.append("public vulnérable → revue droits et équité")
    missing = [c for c in CHECKS if not system[c]]
    legal = system["personal_data"] or system["legal_effect"] or system["vulnerable"] or system["safety_impact"]
    gate = "BLOCKED" if missing or not system["human_review"] else ("REVIEW" if legal else "ACCEPT")
    return gate, triggers, missing

lines = ["# Rapport préliminaire d'audit IA", ""]
for s in INVENTORY:
    gate, triggers, missing = assess(s)
    lines += [f"## {s['id']}", f"- Finalité : {s['purpose']}",
              f"- Porte : {gate}",
              f"- Déclencheurs : {', '.join(triggers) if triggers else 'aucun'}",
              f"- Contrôles manquants : {', '.join(missing) if missing else 'aucun'}",
              f"- Supervision humaine : {'oui' if s['human_review'] else 'NON'}", ""]
report = "\n".join(lines)
Path("/tmp/ai_audit_report.md").write_text(report, encoding="utf-8")
print(report)
```

**Lecture pas à pas du script** : `INVENTORY` décrit deux systèmes avec des champs de risque et de contrôle ; `assess` collecte les déclencheurs de revue, liste les contrôles manquants et calcule une porte : `BLOCKED` si un contrôle manque ou si la supervision humaine est absente, sinon `REVIEW` si un déclencheur légal ou de sécurité existe, sinon `ACCEPT`. Le script produit un rapport de tri lisible, pas une décision de conformité : `personal_data`, `critical_infra` et `auto_action` exigent une qualification humaine, une DPIA ou une revue juridique. Modifiez un champ pour voir la porte changer et identifiez ce qui reste hors du modèle.

**Résultat attendu** : le rapport classe `assistant-runbooks` en `ACCEPT` (avec revue périodique et déclencheur de transparence si des utilisateurs interagissent avec l'IA) et `agent-remediation` en `BLOCKED` ; il liste les contrôles manquants. Le script est une aide de tri : la conformité, la qualification AI Act, l'appréciation du risque résiduel et l'acceptation appartiennent à des humains et, le cas échéant, au juridique.

> **Erreur de débutant** : traiter la case « revue faite » ou le rapport du script comme une preuve de conformité. Une preuve doit être datée, attribuée, reproductible et liée à une version ; un contrôle doit être testé sur son mode de défaillance, pas seulement documenté.

**Critères de réussite** : inventaire, dossier de risque complet avec preuves, plan d'action daté, exercice d'incident avec chronologie et décisions, et identification des limites du script.

## 10.5 Quiz

1. Pourquoi un inventaire des systèmes IA est-il un prérequis de la gouvernance ?
2. Qu'est-ce qu'une supervision humaine effective ? Donnez un contre-exemple.
3. Pourquoi un contrôle « documenté » n'est-il pas forcément un contrôle « efficace » ?
4. Quels événements déclenchent une revue juridique ou une DPIA dans un projet IA ?
5. Pourquoi la suppression d'un système IA doit-elle inclure index, caches, accès et journaux ?

<details>
<summary>Réponses</summary>

1. Parce qu'on ne peut pas protéger, évaluer, réviser ni retirer ce qu'on ne connaît pas ; l'inventaire identifie les propriétaires, les données, les fournisseurs, les risques et les échéances de revue.
2. Une supervision où l'humain comprend les preuves et les limites, a le temps et l'autorité de refuser, et voit un plan/diff vérifiable avant d'approuver. Contre-exemple : un bouton « approuver tout » sur un résumé généré par le modèle, sans accès aux sources.
3. Parce qu'un document peut exister sans être appliqué ou testé : une ACL écrite mais contournée, un rollback jamais essayé, un journal non consulté. L'efficacité se prouve par des tests et des incidents simulés.
4. Les données personnelles à risque élevé, les décisions automatisées ou à effet juridique, les publics vulnérables, les usages de santé/biométrie, les systèmes de sécurité ou d'infrastructure critique, les usages interdits ou ambigus, les transferts hors UE et les fournisseurs tiers.
5. Parce que des copies subsistent dans les index vectoriels, snapshots, caches sémantiques, journaux, jeux d'évaluation, sauvegardes et accès fournisseurs ; il faut révoquer les accès, supprimer ou archiver selon la politique, et vérifier de bout en bout.

</details>

> **À retenir**
>
> - **Gouvernance = rôles + portes + preuves** : un propriétaire par usage, un inventaire vivant, des revues déclenchées par le risque.
> - **Le registre des risques se prouve** : contrôles testés, risque résiduel accepté avec propriétaire et échéance, dossier auditable.
> - **La conformité ne se délègue pas à un script** : classification, DPIA, AI Act et supervision humaine exigent une analyse humaine et juridique.
<!-- DETAIL:FIN -->
