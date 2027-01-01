# Module 10 : Gouvernance, conformité et résilience

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

La gouvernance de la sécurité n'est pas un classeur rangé dans un placard. C'est l'ensemble des décisions traçables qui rendent un risque visible : qui possède quoi, quelle règle s'applique, qui peut déroger, comment on vérifie et comment on rend compte. Une politique sans contrôle reste un vœu ; un contrôle sans preuve reste une affirmation. L'objectif d'un ingénieur DevSecOps n'est donc pas de produire des documents pour un audit, mais de faire en sorte que le fonctionnement normal de la chaîne (revue, CI, scans, SBOM, identités, journaux) fabrique directement les preuves dont l'organisation a besoin. La conformité devient alors un sous-produit de l'ingénierie, pas un second programme parallèle.

## 2. L'intuition

> **À retenir**
> - La conformité durable est un sous-produit du fonctionnement normal : contrôles, preuves natives, mapping vers plusieurs cadres.
> - Le CRA exige sécurité dès la conception, SBOM, gestion des vulnérabilités, support annoncé et signalement 24 h/72 h ; le dossier de release doit sortir du pipeline.
> - NIS2 engage la direction et la chaîne d'approvisionnement ; DORA impose registre des tiers, résilience et notification en 4 h après classification, plafonnée à 24 h après connaissance.
> - Une politique de vulnérabilités vit par ses SLA mesurés, ses exceptions expirantes, son canal CVD testé et ses preuves conservées.
> - Une sauvegarde non testée n'est pas une capacité de restauration : mesures RPO/RTO par exercice et restauration hors production.

## 3. La construction mentale

![Carte du chapitre : Module 10 : Gouvernance, conformité et résilience](assets/parcours/09-gouvernance.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **La conformité comme conséquence de l'ingénierie**
- **CRA : ce que « produit avec éléments numériques » implique**
- **NIS2 et DORA : gouvernance, tiers et résilience**
- **Politique de vulnérabilités, divulgation coordonnée et preuves audit-ready**
- **Résilience et gestion de crise**

## 4. Le mécanisme réel

### La conformité comme conséquence de l'ingénierie

Le piège classique est le **programme conformité parallèle** : des tableurs remplis à la main, des captures d'écran, des preuves reconstituées la veille de l'audit. Ce dispositif double le travail, vieillit mal et s'écroule le jour d'un incident. La bonne démarche part de ce que vous savez déjà opérer, identifie la preuve native de chaque contrôle, l'exporte avec un identifiant, une date, un propriétaire et une durée de rétention, puis la relie à plusieurs exigences. Une même preuve (un SBOM signé, un journal de refus d'admission, une attestation de provenance) sert le CRA, NIS2, ISO 27001, SOC 2 et les questionnaires clients. Cette mutualisation est ce qui rend le dispositif soutenable.

Le **registre des risques** relie actifs, menaces, vulnérabilités, impacts et contrôles, avec un propriétaire et une échéance. Les **exceptions** sont des décisions explicites : justification, risque résiduel, contrôle compensatoire, approbateur nommé, date d'expiration et réexamen. Une dérogation sans date devient une dette invisible et un contrôle supprimé. Pour chaque contrôle, distinguez trois preuves : la preuve de **conception** (la règle, la politique, la configuration), la preuve d'**opération** (le journal d'un run, la trace d'approbation, le délai constaté) et la preuve de **remédiation** (le ticket, le correctif, la nouvelle version). Un auditeur sérieux échantillonne des opérations sur une période ; si vous ne montrez que la configuration actuelle, il demandera l'historique. Désignez un propriétaire de la matrice de correspondance et une revue périodique, sinon elle devient un document décoratif.

Quel que soit le cadre, les mêmes capacités reviennent : inventaire des produits, composants, tiers, données et systèmes d'IA ; gestion des vulnérabilités ; preuves ; notification ; résilience ; gouvernance. Les référentiels volontaires : ISO/IEC 27001, NIST CSF 2.0, SSDF, SOC 2, fournissent un vocabulaire et des attentes, mais c'est votre analyse de risque qui fixe la priorité et la profondeur des contrôles. Un tableur de correspondance suffit pour commencer, à condition qu'il pointe vers des preuves réelles, datées et accessibles.

### CRA : ce que « produit avec éléments numériques » implique

Le **CRA** (*Cyber Resilience Act*, Règlement (UE) 2024/2847) s'applique aux produits matériels et logiciels mis sur le marché européen et connectés directement ou indirectement à un réseau, y compris les composants vendus séparément. Le texte distingue le fabricant (qui met le produit sur le marché sous son nom) de l'importateur, du distributeur et du « steward » de logiciel libre ; une modification substantielle peut faire basculer un produit dans le champ ou changer les obligations. Les dates structurantes sont le 10 décembre 2024 pour l'entrée en vigueur, le **11 septembre 2026** pour les obligations de signalement, et le **11 décembre 2027** pour l'application complète.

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

### NIS2 et DORA : gouvernance, tiers et résilience

**NIS2** renforce quatre dimensions. La **responsabilité de la direction** exige approbation et supervision des mesures, formation et décisions tracées : indicateurs de risque au comité, arbitrages sur les exceptions et les tiers critiques, comptes rendus d'exercices. La **gestion des risques** couvre analyse, sécurité de la chaîne d'approvisionnement, incidents, continuité, MFA, communications chiffrées, vulnérabilités et identités, de manière proportionnée. Le **signalement** prévoit une alerte sous 24 heures, une notification sous 72 heures et un rapport final sous 1 mois pour les incidents significatifs, avec des modalités nationales à vérifier. Les **sanctions** peuvent atteindre 10 millions d'euros ou 2 % du chiffre d'affaires mondial pour les entités essentielles, et 7 millions ou 1,4 % pour les entités importantes.

**DORA** ajoute une discipline propre au secteur financier. Le **registre des informations** sur les contrats TIC doit être exact, complet et à jour, avec la hiérarchie des fonctions critiques ou importantes ; c'est un artefact de supervision, pas une formalité. La gestion du **risque tiers** repose sur une due diligence, des clauses d'accès, d'audit, de réversibilité et de sortie, une surveillance des fournisseurs critiques et l'analyse de la concentration. Les **incidents TIC majeurs** se notifient dans les 4 heures suivant la classification et au plus tard 24 heures après la connaissance, puis rapport intermédiaire à 72 heures et rapport final sous 1 mois. Les tests de résilience annuels et les TLPT pour les entités désignées complètent le dispositif.

La contribution d'un DevOps senior est très concrète : fournir au registre des tiers les faits techniques (localisation des données, sous-traitants, accès, réversibilité, preuves de sécurité), documenter les dépendances critiques (CI, registre, DNS, fournisseur d'identité, cloud) et tester la sortie d'un fournisseur : exporter les données, reconstruire les builds sans lui, restaurer les artefacts. Un questionnaire fournisseur rempli une fois par an par l'équipe sécurité ne suit pas les changements ; un flux automatisé de SBOM, d'attestations et de rapports de scans le fait beaucoup mieux.

### Politique de vulnérabilités, divulgation coordonnée et preuves audit-ready

Une politique de gestion des vulnérabilités tient en une à trois pages : périmètre et versions supportées, rôles, sources de détection (scanners, SBOM, KEV, EPSS, chercheurs, clients, fournisseurs), critères de qualification et de priorisation, remédiation et atténuation, exceptions, divulgation coordonnée, communication, métriques et revue. Les SLA doivent être réalistes et mesurés : par exemple 24 à 72 heures pour une vulnérabilité critique exploitée ou exposée sur Internet, 7 à 14 jours pour un niveau élevé, 30 jours pour un niveau moyen et 90 jours ou la prochaine version majeure pour un niveau faible. Adaptez ces seuils à vos obligations et à votre exposition réelle.

Le détail opérationnel qui fait la différence est le **déclencheur de l'horloge**. Le délai court-il de la publication de la CVE, de la détection par le scanner, de la confirmation d'exploitabilité ou de la création du ticket ? Écrivez-le. Le choix le plus défendable est de mesurer à partir de la confirmation du risque par le propriétaire, tout en suivant séparément le délai de triage : une vulnérabilité critique dans KEV ne doit pas dormir trois semaines dans une file. Précisez les jours ouvrés ou calendaires et le cas des correctifs amont indisponibles : l'échéance porte alors sur une mitigation ou une décision documentée, pas sur une attente passive. Les exceptions ne remplacent pas les SLA : ce sont des décisions de risque tracées, avec approbateur nommé, justification, mitigation, expiration et réexamen. Un **VEX** documente une décision d'exploitabilité ; il ne dispense pas d'une exception organisationnelle si le risque résiduel dépasse le seuil.

La **divulgation coordonnée** (CVD) repose sur un canal crédible : fichier `/.well-known/security.txt` conforme à la RFC 9116, adresse réellement surveillée, politique publiée, clé PGP et canal de repli, accusé de réception sous deux jours ouvrés, numéro de suivi, délai de correction négocié et transparent, coordination de la publication, crédit au chercheur, avis structuré avec versions affectées, corrigées et mitigation. Annoncez une fenêtre réaliste (souvent 90 jours pour une vulnérabilité courante, plus courte si elle est exploitée), précisez ce que vous ne voulez pas recevoir (tests destructifs, accès aux données de tiers, ingénierie sociale) et, si votre organisation le permet, offrez une clause de non-poursuite pour les recherches de bonne foi. Testez le canal une fois par an et renouvelez la date `Expires` avant échéance : un fichier expiré signale une politique abandonnée.

Les **preuves** doivent être produites au moment du contrôle et conservées dans un système à accès restreint, avec horodatage, journal des accès et, si possible, objet immuable ou hash ancré. Une matrice contrôle → preuve relie chaque exigence à un contrôle, une source, une fréquence, un propriétaire et un niveau de maturité. L'auditeur échantillonne : « montrez-moi une release du mois dernier et toutes ses preuves », « montrez-moi un accès accordé puis révoqué », « montrez-moi une vulnérabilité critique traitée dans le délai ». Préparez un entrepôt indexé par contrôle, release, vulnérabilité et date, avec une chaîne lisible du ticket au commit, au pipeline, au scan, à la décision, à la release et au déploiement. Un correctif publié mais non déployé n'est pas une remédiation fermée pour un client exposé, et un ticket clôturé sans vérification terrain sera relevé. Les standards comme OSCAL formalisent cette automatisation, mais l'essentiel reste : un identifiant, une source, une fréquence, un propriétaire.

### Résilience et gestion de crise

La résilience commence par des sauvegardes **chiffrées, immuables ou isolées**, avec une clé de récupération protégée et une **restauration testée** au moins une fois par trimestre. Testez aussi la restauration de l'état Terraform, des secrets, des images, des dépôts Git et des bases. Le **RPO** fixe la perte de données acceptable et le **RTO** la durée maximale d'interruption ; ces valeurs se déduisent du test, pas du discours. Si la sauvegarde a un RPO de quinze minutes mais que la restauration prend six heures alors que le RTO promis est de deux heures, le plan est faux. La restauration suit un ordre : dépendances de confiance (annuaire, DNS, PKI, secrets, dépôts d'artefacts), données, services, puis vérification d'intégrité et de sécurité avant réouverture. Placez la clé de récupération sous double contrôle et testez une restauration sans l'infrastructure de production.

Un **plan de continuité** documente les dépendances critiques et les procédures manuelles de secours. Un exercice utile : « le fournisseur SCM/CI est compromis ou indisponible pendant 48 heures ; pouvons-nous encore produire une release ? ». Où sont les dépôts miroirs, les images de base, les runners de secours, les registres miroirs, les identités de signature et de publication ? Un plan qui suppose que le fournisseur SaaS et l'équipe d'astreinte sont tous disponibles ne répond pas au scénario. La **crise** se prépare avec une cellule, des rôles, des canaux de communication hors bande (ne pas dépendre du service compromis), un porte-parole, des modèles de message et des critères d'escalade. En cas de rançongiciel ou de destruction, ne restaurez jamais depuis un snapshot potentiellement infecté : reconstruisez depuis une base saine, vérifiez l'intégrité et surveillez le retour. Après chaque incident ou exercice, un retour d'expérience met à jour les contrôles, les détections, les politiques et les exercices, avec des actions datées et suivies.

## 5. L'application

**Objectifs du chapitre**

- Naviguer dans le paysage réglementaire européen 2026-2028 : CRA, NIS2, DORA, AI Act, RGPD, et les référentiels volontaires.
- Traduire chaque exigence en contrôle d'ingénierie et en **preuve collectée automatiquement**, sans créer un second programme parallèle.
- Construire une politique de gestion des vulnérabilités et une politique de divulgation coordonnée (CVD) réellement opérationnelles.
- Organiser la due diligence des tiers, la résilience (sauvegardes, PCA, crise, exercices) et la notification réglementaire.
- Préparer un audit en relisant des données existantes plutôt qu'en reconstituant des preuves à la main.
- Produire dans le TP une matrice contrôle → preuve, une politique de vulnérabilités, un registre d'exceptions et une fiche tiers.

**Mise en pratique guidée**

- **10.7 TP 10 : Dossier de conformité et politique de vulnérabilités** — produire un dossier de conformité réutilisable, avec des preuves exactes, une politique de vulnérabilités opérationnelle et des modèles prêts à l'emploi.
  - Étapes : Partie 1 : Matrice contrôle → preuve (45 min) · Partie 2 : Politique de gestion des vulnérabilités (45 min) · Partie 3 : Registre des exceptions et due diligence tiers (30 min) · Partie 4 : Test à froid de la CVD et de la notification (20 min)

## 6. La vérification

1. Pourquoi une approche « conformité d'abord » produit-elle souvent moins de sécurité qu'une approche « ingénierie d'abord » ?
2. Quelles sont les obligations de signalement du CRA, et à partir de quand s'appliquent-elles ?
3. Quelles sont les différences de délais entre NIS2, CRA et DORA pour un incident ?
4. Qu'est-ce qu'une preuve « native » et pourquoi doit-elle être produite au moment du contrôle ?
5. Pourquoi une politique de vulnérabilités doit-elle contenir un processus d'exception avec expiration ?
6. Quels éléments doivent figurer dans un fichier `security.txt`, et à quoi sert la CVD ?
7. Pourquoi le registre des tiers DORA ne peut-il pas être rempli par la seule équipe sécurité ?
8. Pourquoi une sauvegarde non testée ne compte-t-elle pas comme une mesure de résilience ?

<details>
<summary>Réponses</summary>

1. Parce qu'elle privilégie la documentation et les preuves reconstituées au détriment des contrôles réels, crée un programme parallèle coûteux, et ne survit pas à un incident.
    - L'ingénierie d'abord produit des contrôles mesurables dont la conformité est un sous-produit démontrable.

2. Alerte précoce sous 24 h, notification sous 72 h, rapport final sous 14 jours après correctif/mitigation pour une vulnérabilité activement exploitée ou sous 1 mois pour un incident grave
    - Signalement via la plateforme d'ENISA et le CSIRT national, applicable depuis le 11 septembre 2026.

3. NIS2 : 24 h / 72 h / 1 mois (rapport final).
    - CRA : 24 h / 72 h / 14 jours (vulnérabilité exploitée corrigée) ou 1 mois (incident grave).
    - DORA : notification initiale dans les 4 h après classification et au plus tard 24 h après connaissance, rapport intermédiaire 72 h après l'initiale, rapport final 1 mois après l'intermédiaire.

4. Une preuve native est produite par le contrôle lui-même pendant son exécution (rapport de scan, attestation, journal d'audit, export d'API).
    - Elle reflète l'état réel au moment du contrôle, ne peut pas être embellie après coup et coûte beaucoup moins cher à collecter.

5. Pour rendre explicite et temporaire l'acceptation d'un risque : justification, mitigation, approbation nommée, échéance et réexamen empêchent les exceptions de devenir des angles morts permanents.

6. Contact, expiration, langues préférées, URL canonique, politique de divulgation (et éventuellement offre d'emploi).
    - La CVD organise la réception, le traitement et la coordination de la publication des vulnérabilités signalées, protège les chercheurs et les utilisateurs, et produit des avis exploitables.

7. Parce que les faits techniques (hébergement, sous-traitants, accès, données, réversibilité, preuves de sécurité, dépendances) sont détenus par les équipes qui exploitent les services.
    - Sans elles, le registre est incomplet ou faux, ce qui est pire qu'un registre partiel assumé.

8. Parce qu'une sauvegarde peut être corrompue, incomplète, chiffrée avec une clé perdue ou inutilisable dans le délai requis.
    - Seule une restauration testée prouve que le RTO/RPO est atteignable et que la procédure fonctionne.


> **À retenir**
> - CRA, NIS2, DORA et AI Act convergent vers : **inventaire, gestion des vulnérabilités, preuves, notification, résilience**.
> - La **politique de vulnérabilités** et la **CVD** sont des documents opérationnels, testés par des exercices, pas des annexes juridiques.
> - Collectez les preuves **automatiquement** dans le flux de livraison ; l'audit doit être une lecture de données existantes.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Naviguer dans le paysage réglementaire européen 2026-2028 : CRA, NIS2, DORA, AI Act, RGPD, et les référentiels volontaires.
> - Traduire chaque exigence en contrôle d'ingénierie et en **preuve collectée automatiquement**, sans créer un second programme parallèle.
> - Construire une politique de gestion des vulnérabilités et une politique de divulgation coordonnée (CVD) réellement opérationnelles.
> - Organiser la due diligence des tiers, la résilience (sauvegardes, PCA, crise, exercices) et la notification réglementaire.
> - Préparer un audit en relisant des données existantes plutôt qu'en reconstituant des preuves à la main.
> - Produire dans le TP une matrice contrôle → preuve, une politique de vulnérabilités, un registre d'exceptions et une fiche tiers.

**Durée** : 4 h · **Prérequis** : Modules 1-9 · **TP associé** : TP 10.

## 10.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> **Ce qu'il faut déjà maîtriser** : modules 1 à 9, notions de gestion des risques, de conformité et d'audit, et une vue d'ensemble des contrôles techniques du cours (identités, CI/CD, supply chain, cloud, runtime, IA).
>
> | Terme | Définition précise | Piège / confusion fréquente |
> |---|---|---|
> | **Gouvernance** | Décisions traçables : qui possède quoi, quelles règles, qui déroge, qui vérifie et rend compte | Un référentiel sans responsabilités et sans preuves reste déclaratif |
> | **Politique** | Règle intentionnelle, versionnée, approuvée et communiquée | Une politique non testée ou non appliquée est un vœu |
> | **Contrôle** | Mesure qui réduit un risque : préventive, détective ou corrective | Un contrôle sans propriétaire ni preuve n'est pas auditable |
> | **Preuve / piste d'audit** | Élément reproductible reliant une exigence à un contrôle et à son résultat | Une capture non datée ou non sourcée est une preuve faible |
> | **Risque / registre des risques** | Combinaison actif, menace, vulnérabilité et impact / inventaire priorisé et suivi | Un registre sans échéance, propriétaire ou décision ne pilote rien |
> | **Exception / acceptation du risque** | Dérogation documentée, temporaire, approuvée, compensée | Une exception sans date de revue devient une dette cachée |
> | **Contrôle compensatoire** | Mesure différente qui réduit le risque quand le contrôle nominal est absent | Un contrôle compensatoire doit être lui-même surveillé |
> | **RACI / propriétaire de contrôle** | Qui est responsable, redevable, consulté, informé | Le mot « équipe sécurité » seul n'est pas un responsable |
> | **Tiers / fournisseur critique** | Entité dont la défaillance ou compromission affecte le service | Un questionnaire rempli une fois ne suit pas les changements |
> | **Due diligence / droit d'audit** | Vérification avant contrat et capacité de contrôle continu | Sans clause d'accès aux preuves, la conformité du tiers reste déclarative |
> | **Résilience / BCP / PCA** | Capacité à absorber et se rétablir / plan de continuité | Une sauvegarde non testée n'est pas une capacité de restauration |
> | **RTO / RPO** | Temps cible de rétablissement / perte de données acceptable | Un RTO annoncé sans scénario de bascule testé est une cible théorique |
> | **CRA** | *Cyber Resilience Act* : exigences de sécurité et de transparence pour les produits avec éléments numériques | Concerne la conformité produit et la gestion des vulnérabilités, pas votre SI interne seul |
> | **NIS2 / DORA** | Directives/règlement UE sur la cybersécurité des entités critiques / résilience opérationnelle numérique du secteur financier | Périmètre, délais et obligations de notification diffèrent ; établissez votre applicabilité |
> | **Gestion des vulnérabilités / CVD** | Processus de détection, priorisation, remédiation et divulgation coordonnée | Un scanner sans SLA, sans propriétaire ou sans suivi ne réduit pas le risque |
> | **Conformité continue / audit-ready** | Preuves produites par le fonctionnement normal (pipeline, logs, revues) | Une préparation d'audit a posteriori est coûteuse et peu fiable |
>
> **Analogie de départ** : la gouvernance est le conseil d'administration d'un immeuble : il fixe le règlement, désigne les responsables, vote les budgets et lit les rapports. Les contrôles sont les équipements (portes, alarmes, extincteurs), les preuves sont les certificats et journaux de maintenance. L'audit vérifie que le règlement correspond aux équipements et aux preuves, pas seulement que le règlement est affiché.
>
> **Lecture pas à pas d'une exigence** : 1) d'où vient-elle (loi, contrat, référentiel, risque) ? 2) quel actif et quel scénario menace-t-elle ? 3) quel contrôle la satisfait et qui le possède ? 4) où est la preuve et comment est-elle testée ? 5) quelles exceptions existent, approuvées jusqu'à quand ? 6) quel indicateur montre le degré réel de conformité ?

La **gouvernance** de la sécurité transforme des intentions en décisions traçables : qui possède quoi, quelles règles s'appliquent, qui peut déroger, comment on vérifie et comment on rend compte. Elle ne se réduit pas à un référentiel : une politique sans contrôle est un vœu, un contrôle sans preuve est une affirmation. Les référentiels (ISO 27001, NIST CSF, SOC 2, réglementations sectorielles, AI Act) fournissent un vocabulaire et des attentes ; l'organisation doit les traduire en contrôles adaptés à ses risques et à ses obligations.

La **gestion des risques** relie actifs, menaces, vulnérabilités, impacts et contrôles. Tous les risques n'ont pas le même poids : on priorise selon l'impact métier, la probabilité, l'exposition et l'efficacité du contrôle. Les **exceptions** doivent être explicites, limitées dans le temps, approuvées et compensées ; sinon elles deviennent des dettes invisibles. Les tiers (fournisseurs, services cloud, composants open source) font partie du périmètre : il faut connaître leurs dépendances, leurs engagements et leurs modes de défaillance.

La **résilience** complète la prévention : sauvegardes testées, plans de continuité, exercices d'incident, capacité à revenir en arrière et à communiquer. Les métriques doivent mesurer ce qui compte (temps de détection, temps de correction, couverture des contrôles, dette) sans devenir des indicateurs de vitrine. Le module aide à construire un cadre de gouvernance qui produit des preuves utiles et s'améliore avec les incidents.

## 10.1 La conformité comme conséquence de l'ingénierie

Une organisation conforme par accident (parce qu'un audit annuel a coûté cher) n'est pas résiliente. L'objectif est que chaque exigence réglementaire soit satisfaite par un **contrôle technique** ou un **processus documenté**, dont la **preuve** est produite en continu par la chaîne d'outils. Le même travail sert alors plusieurs cadres : une politique de vulnérabilités alimente le CRA, NIS2, ISO 27001, SOC 2 et les questionnaires clients.

Le piège classique est de créer un **programme conformité parallèle** : des tableurs remplis à la main, des captures d'écran, des preuves reconstituées la veille de l'audit. Ce programme double le travail, vieillit mal et ne résiste pas à un incident. La bonne approche consiste à :

1. **partir des contrôles** que vous savez déjà opérer (revue, CI, scans, SBOM, IAM, journalisation) ;
2. **identifier la preuve native** de chaque contrôle (rapport SARIF, attestation, journal d'audit, registre d'exceptions) ;
3. **l'exporter et la conserver** avec un identifiant, une date, un propriétaire et une durée de rétention ;
4. **mapper** cette preuve aux exigences de plusieurs cadres (une seule source, plusieurs correspondances).

| Cadre | Nature | Ce qu'il exige en pratique pour une équipe DevSecOps | Échéances / état fin 2026 |
|---|---|---|---|
| **CRA** (Règlement UE 2024/2847) | Produits avec éléments numériques mis sur le marché UE | Sécurité dès la conception, SBOM, gestion des vulnérabilités, mises à jour de sécurité, période de support, signalement des vulnérabilités exploitées et incidents graves, marquage CE | En vigueur depuis le 10 déc. 2024 ; **signalement applicable depuis le 11 sept. 2026** ; application complète le **11 déc. 2027** ; organismes d'évaluation notifiés au 11 juin 2026 |
| **NIS2** (Directive UE 2022/2555) | Entités essentielles et importantes (secteurs critiques, taille) | Gouvernance et responsabilité de la direction, gestion des risques (dont supply chain), signalement d'incidents, continuité, audits | Transposition nationale en retard : **24 États membres sur 27** avec une loi en vigueur à la mi-décembre 2026 ; paquet de simplification proposé le 20 janv. 2026 |
| **DORA** (Règlement UE 2022/2554) | Entités financières et prestataires TIC critiques | Gestion du risque TIC, registre des tiers, signalement d'incidents majeurs, tests de résilience (TLPT), surveillance des prestataires critiques | Applicable depuis le 17 janv. 2025 ; RTS sur le signalement (**Règlement délégué (UE) 2025/301**) applicables depuis le 12 mars 2025 |
| **AI Act** (Règlement UE 2024/1689, modifié par 2026/1744) | Fournisseurs et déployeurs de systèmes d'IA dans l'UE | Gouvernance, documentation, transparence, gestion des risques, cybersécurité des systèmes à haut risque | GPAI depuis le 2 août 2025 ; application générale et transparence depuis le 2 août 2026 ; AI Omnibus en vigueur le 27 juil. 2026 ; haut risque annexe III au 2 déc. 2027, annexe I au 2 août 2028 ; marquage synthétique au 2 déc. 2026 |
| **RGPD** | Traitements de données personnelles | Minimisation, sécurité, AIPD, notification des violations (72 h), droits | En vigueur |
| **ISO/IEC 27001:2022** | Certification de système de management | Contrôles annexe A (organisationnels, personnes, physiques, technologiques), amélioration continue | Volontaire, souvent exigé par les clients |
| **ISO/IEC 27017, 27018, 42001** | Extensions cloud / données personnelles cloud / management de l'IA | Contrôles spécifiques | Volontaire |
| **SOC 2** (AICPA) | Rapport d'attestation (sécurité, disponibilité, confidentialité, intégrité, vie privée) | Contrôles continus, preuves, audits | Souvent exigé par les clients SaaS |
| **PCI DSS 4.0.1** | Données de cartes | Toutes les exigences, y compris les exigences futures-datées applicables depuis le 31 mars 2025 | Selon le périmètre |
| **NIST CSF 2.0 / SSDF SP 800-218 et 218A / SP 800-61r3** | Référentiels volontaires | Gouvernance (fonction *Govern*), identification, protection, détection, réponse, rétablissement ; pratiques de développement sécurisé ; réponse à incident | Volontaire, souvent contractualisé |

**Ce qui converge** : quel que soit le cadre, on retrouve les mêmes capacités : **inventaire** (produits, composants, tiers, données, IA), **gestion des vulnérabilités** (détection, priorisation, remédiation, exceptions), **preuves** (SBOM, provenance, journaux, tests), **notification** (incidents et vulnérabilités), **résilience** (sauvegardes, continuité, exercices) et **gouvernance** (rôles, politiques, indicateurs). C'est exactement ce que les modules précédents ont construit.

Le mapping entre cadres doit être un artefact maintenu, pas une correspondance approximative. Chaque ligne relie un identifiant de contrôle interne (par exemple `IAM-MFA-01`), une ou plusieurs exigences externes (CRA annexe I, NIS2 article 21, ISO 27001 A.5.17), la preuve native, la fréquence de collecte, le propriétaire et le mécanisme de test. Une même preuve peut couvrir plusieurs exigences, mais l'inverse n'est pas vrai : une capture de tableau de bord ne prouve pas qu'une revue d'accès a été faite, elle prouve seulement qu'un état a été affiché. Pour chaque contrôle, distinguez la **preuve de conception** (la politique, la règle de branche, la configuration du pipeline), la **preuve d'opération** (le journal d'un run, la trace d'approbation, le délai de correction constaté) et la **preuve de remédiation** (le ticket, le correctif, la nouvelle release). Un auditeur sérieux échantillonne des opérations sur une période : si vous ne pouvez montrer que la configuration actuelle, il vous demandera l'historique. C'est pourquoi la conservation et l'immuabilité des journaux font partie du dispositif de conformité, et pourquoi un changement de pipeline doit laisser une trace versionnée. Enfin, désignez un propriétaire de la matrice et une revue périodique : sans cela, elle devient un document décoratif qui ne suit plus les évolutions des cadres ni des outils.

## 10.2 CRA : ce que « produit avec éléments numériques » implique

Le CRA s'applique aux produits matériels et logiciels mis sur le marché de l'Union et connectés directement ou indirectement à un réseau, y compris les composants placés séparément. Les logiciels libres ne sont pas exclus par principe, mais le règlement distingue les projets open source hors activité commerciale et les « stewards » open source, avec des obligations allégées (notamment le signalement à partir du 11 décembre 2027). Les produits déjà mis sur le marché avant le 11 décembre 2027 ne sont concernés que s'ils subissent une modification substantielle, mais les obligations de signalement s'appliquent déjà à tout produit disponible sur le marché.

**Obligations clés des fabricants** (art. 13 et annexe I) :

1. **Évaluation des risques de cybersécurité** documentée et proportionnée, couvrant la conception, le développement, la production, la livraison et la maintenance.
2. **Sécurité dès la conception et par défaut** : surface d'attaque minimale, pas de mots de passe par défaut faibles ou uniques, protection de la confidentialité, de l'intégrité et de la disponibilité, mécanismes de limitation de l'impact, journalisation et surveillance de sécurité, minimisation des données, mise à jour sécurisée.
3. **Gestion des vulnérabilités** pendant la période de support : identification, correction, mises à jour de sécurité, divulgation coordonnée, SBOM « dans un format couramment utilisé et lisible par machine couvrant au moins les dépendances de premier niveau » (le SBOM n'a pas à être publié), politique de vulnérabilités.
4. **Période de support** déterminée et communiquée, avec date de fin claire.
5. **Signalement** : vulnérabilités activement exploitées et incidents graves ayant un impact sur la sécurité du produit, via la plateforme unique d'ENISA, au CSIRT de l'État membre d'établissement principal et à ENISA : alerte précoce sous **24 h**, notification sous **72 h**, rapport final sous **14 jours** après la mise à disposition d'un correctif ou d'une mesure d'atténuation pour une vulnérabilité exploitée, ou sous **1 mois** pour un incident grave.
6. **Évaluation de conformité et marquage CE** ; documentation technique conservée à disposition des autorités. Certains produits critiques relèvent d'une évaluation plus stricte.

> **Conformité : par où commencer pour le CRA**
> 1. Inventorier les produits et composants vendus dans l'UE, identifier le fabricant et la période de support.
> 2. Formaliser la politique de vulnérabilités (SBOM par release, CVD, SLA, mises à jour, PSIRT) et la procédure de signalement 24 h/72 h.
> 3. Vérifier la sécurité dès la conception et par défaut (revue de conception, PSS/cloud, mots de passe, mises à jour signées).
> 4. Préparer la documentation technique et les preuves : SBOM, VEX, résultats de tests, attestations, journaux de remédiation.
> 5. S'entraîner au signalement (gabarits, astreinte, contacts CSIRT/ENISA) avant qu'un incident ne survienne.

**Exemple de preuve CRA : le dossier de release**. Pour chaque version d'un produit, constituez un dossier immuable :

| Élément | Source | Exemple |
|---|---|---|
| SBOM CycloneDX 1.7 | Syft/Trivy au build | `sbom.cdx.json` signé, attaché au digest |
| Provenance du build | SLSA/in-toto, attestation GitHub/cosign | Lien vers le workflow, commit, builder |
| Résultats de tests et scans | CI | SARIF, rapports, décisions d'exception |
| VEX | PSIRT | `not_affected` justifié par atteignabilité |
| Version supportée et date de fin de support | Fiche produit | « 2.x : support jusqu'au 31/12/2029 » |
| Politique de vulnérabilités et CVD | Site public | URL stable + `security.txt` |
| Journal de la release | Gestion de changement | Approbations, changelog, correctifs |

Ce dossier n'est pas produit pour l'audit : il est produit par le pipeline. L'audit ne fait que le lire.

Deux notions du CRA méritent d'être précisées pour éviter les contresens. D'abord, le **rôle** : un fabricant met le produit sur le marché sous son nom ou sa marque ; un importateur ou distributeur qui modifie substantiellement un produit peut assumer des obligations de fabricant. Une entreprise qui utilise un logiciel libre pour un usage interne n'est pas un fabricant du seul fait de cet usage, mais si elle le distribue ou l'intègre à un produit mis sur le marché, la qualification peut changer. Un « steward » de projet open source a des obligations allégées, notamment de politique de divulgation et de signalement à partir de décembre 2027 ; les détails dépendent du texte et des actes d'exécution. Deuxième notion, la **modification substantielle** : elle peut faire basculer un produit préexistant dans le champ ou réinitialiser certaines attentes ; documentez les critères utilisés (nouvelles fonctionnalités exposées à un réseau, changement de composants critiques, nouvelles finalités) et tracez-les dans le dossier de release. Pour le signalement, la décision se joue en deux questions : s'agit-il d'une vulnérabilité activement exploitée dans le produit, ou d'un incident grave affectant sa sécurité ? Une vulnérabilité connue mais non exploitée ne déclenche pas le même circuit qu'une exploitation active ; une faille dans une dépendance affecte le produit si celui-ci l'embarque ou l'expose. Préparez un arbre de décision simple avec les heures, la personne qui qualifie, les informations minimales et le canal, et entraînez-vous sur un cas fictif : c'est plus utile qu'un document juridique de cinquante pages.

## 10.3 NIS2 et DORA : gouvernance, tiers et résilience

**NIS2** renforce quatre dimensions utiles à DevSecOps :

- **Responsabilité de la direction** : approbation et supervision des mesures de gestion des risques, formation, sanctions possibles. Traduisez cela en indicateurs de risque visibles au comité et en décisions tracées : pas seulement un comité sécurité, mais des décisions sur les risques acceptés, les exceptions, les tiers critiques et les résultats d'exercices.
- **Gestion des risques** : analyse des risques, sécurité de la chaîne d'approvisionnement, gestion des incidents, continuité (sauvegardes, gestion de crise), sécurité des RH, MFA, communications chiffrées, gestion des vulnérabilités et des identités. Les mesures sont proportionnées et fondées sur une approche « tout danger ».
- **Signalement** : alerte précoce sous 24 h, notification sous 72 h, rapport final sous 1 mois (et rapports intermédiaires sur demande) pour les incidents significatifs ; les entités doivent aussi signaler les vulnérabilités activement exploitées dans certains cas. Les autorités nationales précisent les modalités. Vérifiez la transposition de votre État membre (langue, canal, formulaire, seuils) car 3 États n'avaient pas encore transposé fin 2026.
- **Sanctions** : jusqu'à 10 M€ ou 2 % du chiffre d'affaires mondial pour les entités essentielles, 7 M€ ou 1,4 % pour les entités importantes, selon la transposition.

**DORA** ajoute une discipline spécifique au secteur financier :

- **Registre des informations** sur les contrats TIC (tiers), tenu à jour, avec hiérarchie des fonctions critiques ou importantes. Le registre est un artefact de supervision : il doit être exact, complet, tenu à jour et auditable.
- **Gestion du risque tiers** : due diligence, clauses contractuelles (accès, audit, réversibilité, sortie), surveillance, concentration. Un fournisseur critique doit pouvoir fournir SBOM, attestations, journaux pertinents, engagements de délai et plan de sortie.
- **Signalement d'incidents majeurs** : notification initiale dans les **4 h suivant la classification** et au plus tard **24 h après la connaissance** ; rapport intermédiaire sous **72 h** après la notification initiale ; rapport final sous **1 mois** après le rapport intermédiaire.
- **Tests de résilience** : tests annuels, TLPT pour les entités désignées, scénarios incluant la supply chain et les prestataires critiques.
- **Surveillance des prestataires TIC critiques** par les autorités européennes (désignation, recommandations, inspections).

**Comment un DevOps senior contribue concrètement** : fournir au registre des tiers les faits techniques (où sont hébergées les données, quels sous-traitants, quels accès, quelle réversibilité, quelles preuves de sécurité), intégrer les clauses de notification et d'audit dans les contrats, documenter les dépendances critiques (CI, registre, DNS, fournisseur d'identité, cloud) et tester la sortie d'un fournisseur (export des données, reconstruction des builds sans lui, restauration des artefacts).

> **Piège**
> Le registre des tiers et les questionnaires fournisseurs ne doivent pas être remplis par l'équipe sécurité seule. Les équipes qui exploitent les services (DevOps, plateforme) détiennent les faits : versions, SBOM, dépendances, accès, réversibilité, journalisation. Prévoyez un flux de collecte automatisé (SBOM, attestations, rapports de scans) plutôt qu'un tableur annuel.

## 10.4 Politique de gestion des vulnérabilités et CVD

**Structure d'une politique (1 à 3 pages)** :

1. **Périmètre** : produits, versions supportées, environnements, assets exposés, dépendances, images, infrastructure.
2. **Rôles** : propriétaire de la politique, PSIRT/équipe sécurité, propriétaires de produits, astreinte, communication, juridique.
3. **Détection** : sources (scanners, SBOM, veille CVE/OSV/GHSA, KEV, EPSS, chercheurs, clients, fournisseurs), fréquence, couverture.
4. **Qualification et priorisation** : critères (KEV, EPSS, atteignabilité, exposition, criticité du produit), matrice de sévérité et SLA (voir Module 1).
5. **Remédiation et atténuation** : correctifs, mises à jour, mitigations compensatoires (WAF, désactivation de fonctionnalité, segmentation), VEX.
6. **Exceptions** : formulaire, justification, risque résiduel, approbation nommée, échéance, réexamen. Registre central, visible en comité.
7. **Divulgation coordonnée (CVD)** : point de contact (`security.txt`, page dédiée), accusé de réception, délais de réponse, engagement de non-poursuite, coordination des avis, crédit aux chercheurs, publication d'avis de sécurité (CSAF/JSON ou page).
8. **Communication** : avis clients, notifications réglementaires, mises à jour de statut.
9. **Métriques** : délai de correction par sévérité, délai de divulgation, couverture, exceptions expirées, incidents.
10. **Revue** : annuelle et après chaque incident majeur.

### Exemple de SLA et de critères de priorisation

| Niveau | Critères typiques | Délai cible de remédiation | Exemple d'atténuation |
|---|---|---|---|
| **Critique** | CVE dans KEV, exploit public, composant exposé sur Internet, atteignable | 24-72 h (ou mitigation immédiate) | Désactivation de la fonctionnalité, WAF, blocage réseau, correctif vendor |
| **Élevé** | CVSS ≥ 7, EPSS significatif, chemin d'accès identifié, donnée sensible | 7-14 jours | Correctif planifié, segmentation, surveillance renforcée |
| **Moyen** | Exploitabilité limitée, authentification requise, impact partiel | 30 jours | Inclus dans la prochaine release |
| **Faible** | Impact mineur, pas de chemin d'exploitation connu | 90 jours ou prochaine release majeure | Revue de risque documentée |

Les seuils doivent être adaptés à votre organisation et à vos obligations (CRA, NIS2, DORA). Ce qui compte : **le SLA est mesuré**, les exceptions sont explicites et expirantes, et la priorisation tient compte de l'exposition réelle (atteignabilité, déploiement, données). Un tableau de bord qui ne montre que le nombre de CVE ne pilote rien.

Un SLA opérationnel demande de définir précisément le **déclencheur de l'horloge**. Le délai court-il à partir de la publication de la CVE, de la détection par le scanner, de la confirmation d'exploitabilité ou de la création du ticket ? Si la réponse n'est pas écrite, chaque équipe interprète différemment et les indicateurs deviennent incomparables. Le choix le plus défendable est de mesurer à partir de la confirmation du risque par le propriétaire, tout en suivant séparément le délai de triage (détection → qualification), car une vulnérabilité critique dans KEV ne doit pas rester trois semaines dans une file de triage. Précisez aussi les jours ouvrés ou calendaires, la prise en compte des week-ends et des jours fériés, et le traitement des correctifs amont indisponibles : dans ce cas, l'échéance porte sur une mitigation ou une décision documentée, pas sur une attente passive. La mesure doit être automatisée à partir des tickets et des horodatages, avec une revue mensuelle des dépassements. Les exceptions ne sont pas l'inverse des SLA : une exception est une décision de risque tracée, avec un approbateur nommé, une justification, une mitigation, une date d'expiration et un réexamen ; elle ne doit jamais être créée par un champ libre dans un scanner. Un VEX est un artefact technique qui documente une décision d'exploitabilité, pas un substitut à l'approbation du risque résiduel : les deux peuvent coexister, mais l'exception organisationnelle reste nécessaire si le risque accepté dépasse le seuil défini.

### Divulgation coordonnée (CVD)

**Standards CVD** : ISO/IEC 29147 (divulgation de vulnérabilités) et ISO/IEC 30111 (traitement des vulnérabilités), guide ENISA sur la divulgation coordonnée. Publiez un fichier `/.well-known/security.txt` (RFC 9116) avec un contact, une politique et une date d'expiration.

Exemple minimal :

```text
Contact: mailto:security@acme.example
Expires: 2026-06-30T00:00:00Z
Preferred-Languages: fr, en
Canonical: https://acme.example/.well-known/security.txt
Policy: https://acme.example/security/politique-de-divulgation
Hiring: https://acme.example/carrieres
```

**Processus CVD** : accusé de réception sous 2 jours ouvrés ; numéro de suivi ; évaluation et échange avec le chercheur ; délai de correction négocié et transparent ; coordination de la publication ; crédit ; avis public avec version corrigée, versions affectées, mitigation et CVE. Prévoyez un canal chiffré (clé PGP publiée) et un canal de repli si le chercheur ne peut pas utiliser l'e-mail. Testez le canal une fois par an (envoi simulé, mesure du délai de réponse).

Un processus CVD crédible fixe des attentes **avant** la crise. Le chercheur veut savoir qu'envoi il a été reçu, qu'un humain l'a lu, quel est le délai raisonnable de correction et s'il sera crédité ; l'organisation veut éviter une divulgation précipitée tout en tenant ses obligations réglementaires. Annoncez une fenêtre de remédiation réaliste (par exemple 90 jours pour une vulnérabilité courante, plus court si elle est activement exploitée), tenez informé le chercheur pendant l'investigation, et prévoyez une procédure pour les cas où il menace de publier avant le correctif : escalade, communication proactive aux clients, mitigation temporaire. Une politique de divulgation doit aussi préciser ce que vous ne voulez pas recevoir (tests destructifs, accès à des données de tiers, ingénierie sociale) et, si votre organisation le permet, offrir une clause de non-poursuite (*safe harbor*) pour les recherches de bonne foi respectant le périmètre. Vérifiez que l'adresse `security@` est relevée en continu (une boîte partagée non surveillée est un faux canal), que la clé PGP est publiée avec empreinte vérifiable, et que `Expires` dans `security.txt` est renouvelé avant échéance : un fichier expiré signale une politique abandonnée. Pour les vulnérabilités affectant plusieurs produits ou fournisseurs, coordonnez-vous avec le CERT/CSIRT national ou un coordinateur sectoriel ; pour vos clients, utilisez un avis structuré (CVE, versions affectées, versions corrigées, mitigation, date) et publiez-le aussi longtemps que le produit est supporté.

**Avis de sécurité** : structurez-les (identifiant, sévérité, produits/versions affectés, description, impact, remédiation, mitigation, crédit, dates). Publiez-les en JSON/CSAF si vous avez des clients qui automatisent, sinon en HTML lisible. Un avis sans version corrigée ni date est inutilisable pour un client.

## 10.5 Preuves : le pipeline « audit-ready »

Pensez chaque pipeline comme un producteur de preuves :

| Exigence / contrôle | Preuve automatisée | Où la conserver |
|---|---|---|
| Revue de code obligatoire | Règles de branche, historique des PR et approbations | Journal d'audit SCM exporté |
| Build isolé et traçable | Attestation de provenance SLSA/in-toto | Registre + journal de transparence |
| Composition logicielle | SBOM signé par release, indexé | Entrepôt SBOM + attestation OCI |
| Absence de vulnérabilités critiques non traitées | Rapports de scans, VEX, tickets, SLA respectés | Tableau de bord + registre VEX |
| Secrets absents du code | Résultats gitleaks, protection push activée | SIEM/entrepôt, capture de configuration |
| Identités à privilèges minimaux | Exports IAM/Kubernetes, revues d'accès, analyseurs | CIEM / revue d'accès signée |
| Configuration durcie | Rapports CIS/kube-bench, politiques d'admission en `Enforce` | Posture continue, journal des refus |
| Signalement d'incidents | Journal d'incident, horodatage des notifications | Outil de gestion d'incident avec pièces jointes |
| Sensibilisation et rôles | Registre de formation, attestations | RH/GRC |
| Gestion des tiers | Registre des contrats, SBOM fournisseurs, attestations | Outil TPRM/GRC |

**Exemple de matrice contrôle → preuve** (à compléter dans le TP) :

| ID | Cadre / exigence | Contrôle | Preuve | Source / outil | Fréquence | Propriétaire | Maturité |
|---|---|---|---|---|---|---|---|
| CRA-1 | CRA annexe I : SBOM | SBOM par release et par image | `sbom.cdx.json` signé, digest, lien registre | Syft + cosign + entrepôt | Chaque release | Plateforme | 3 |
| CRA-2 | CRA art. 13 : gestion des vulnérabilités | Politique, SLA, VEX | Tableau de bord, registre VEX, tickets | OSV/Trivy, Jira | Continu | PSIRT | 2 |
| NIS2-1 | NIS2 art. 21 : MFA | MFA pour tous les accès critiques | Export IdP, couverture MFA, exceptions | IdP/SSO | Mensuel | IAM | 3 |
| DORA-1 | DORA art. 28 : registre des tiers | Registre TIC | Export registre + preuves fournisseurs | GRC/TPRM | Trimestriel | Risques | 2 |
| AI-1 | AI Act : inventaire des systèmes | Registre des systèmes d'IA | Fiche AI-BOM, évaluation | AI registry | À chaque mise en service | Produit/IA | 1 |

**Intégrité des preuves** : un rapport PDF stocké sur un partage accessible en écriture ne vaut rien face à un auditeur. Conservez les preuves dans un système à accès restreint, avec horodatage, journal des accès, rétention conforme et, quand c'est possible, objet WORM ou hash ancré. Les preuves doivent être **produites au moment du contrôle**, pas reconstituées après coup.

**OSCAL** (NIST) permet de représenter formellement contrôles, profils d'évaluation et résultats pour automatiser la conformité. Peu d'organisations l'utilisent de bout en bout, mais l'idée est essentielle : **un identifiant de contrôle, une source de preuve, une fréquence, un propriétaire**. Un tableur de mapping suffit pour commencer, à condition qu'il pointe vers des preuves réelles et datées.

Ce que fait un auditeur, concrètement, est un **échantillonnage** : il choisit quelques contrôles, demande la preuve d'opération sur une période, sélectionne un échantillon de changements ou de vulnérabilités et vérifie que le processus a été suivi. Préparez-vous à trois questions : « montrez-moi une release du mois dernier et toutes ses preuves » ; « montrez-moi un accès accordé puis révoqué et quand » ; « montrez-moi comment vous avez traité une vulnérabilité critique dans le délai annoncé ». Si vos preuves sont éparpillées dans des captures et des boîtes mail, l'audit devient une reconstruction coûteuse et peu fiable. Organisez un entrepôt de preuves indexé par contrôle, release, identifiant de vulnérabilité et date, avec un accès en lecture seule aux auditeurs et un journal des consultations. Pour chaque échantillon, la chaîne doit être lisible de bout en bout : ticket → commit → pipeline → rapport de scan → décision → release → preuve de déploiement. Limitez les données personnelles et les secrets dans les preuves : un journal d'audit peut être nécessaire sans contenir de mots de passe ou de jetons ; masquez à l'ingestion. Enfin, gardez la même définition de « corrigé » dans les preuves et dans les déclarations : un correctif publié mais non déployé n'est pas une remédiation fermée pour un client exposé, et un ticket clôturé sans vérification terrain sera relevé. La démonstration live d'un contrôle (refus d'une image non signée, alerte sur une modification de branche) complète utilement les journaux, à condition d'avoir un environnement de test et un scénario préparés.

> **Risque 2026 : la conformité sans sécurité**
> Un fabricant qui publie un SBOM incomplet ou un VEX `not_affected` non étayé pour respecter une échéance CRA s'expose à une double peine : l'incident de sécurité et la perte de confiance des clients et des autorités. La conformité doit être **le sous-produit** d'une ingénierie saine, pas un habillage.

## 10.6 Résilience et gestion de crise

- **Sauvegardes** : chiffrées, immuables (WORM) ou dans un compte isolé, avec une clé de récupération protégée ; **restauration testée** au moins une fois par trimestre. Une sauvegarde non testée n'existe pas. Testez aussi la restauration de l'état Terraform, des secrets, des images, des dépôts Git et des bases.
- **Plan de continuité et de reprise** : RTO/RPO par service, dépendances critiques (registre, CI, cloud, fournisseur d'identité, DNS, fournisseur de certificats), procédures manuelles de secours. Le CRA exige des mécanismes de limitation de l'impact ; NIS2 et DORA exigent continuité et reprise.
- **Crise** : cellules de crise, rôles, canaux de communication hors bande (ne pas dépendre du service compromis), porte-parole, modèles de communication, critères d'escalade. Testez au moins une fois par an par un exercice de crise.
- **Rançongiciel et destruction** : segmentation, comptes d'administration séparés, sauvegardes hors ligne, procédure de reconstruction de la CI et des clusters (infrastructure as code, images de base, dépôts, secrets), délai de restauration testé. Après une compromission, ne restaurez pas depuis un snapshot potentiellement infecté.
- **Post-incident** : retour d'expérience, mise à jour des contrôles, des détections, des politiques et des exercices. Les actions sont suivies dans un registre avec propriétaire et échéance.

**Exemple de plan simple contre la perte de la chaîne CI** : si le fournisseur SCM/CI est indisponible ou compromis, pouvez-vous encore produire une release ? Où sont les dépôts miroirs, les images de base, les runners de secours, les signatures, les registres miroirs, les identités ? Documentez et testez un scénario « CI compromising ou indisponible pendant 48 h ». C'est un exercice de résilience qui parle directement aux exigences NIS2/DORA et au CRA.

Deux indicateurs structurent cet exercice : le **RPO** (perte de données acceptable, exprimée en temps) et le **RTO** (durée maximale d'interruption acceptable). Ils ne se déduisent pas du discours mais du test : si votre sauvegarde de base a un RPO de 15 minutes mais que la restauration prend 6 heures alors que le RTO promis est de 2 heures, votre plan est faux. La restauration n'est pas un événement unique : il faut d'abord restaurer les dépendances de confiance (annuaires, DNS, PKI, secrets, dépôts d'artefacts), puis les données, puis les services, puis vérifier l'intégrité et la sécurité avant de rouvrir. Une sauvegarde « immuable » peut elle-même être inutilisable si la clé de déchiffrement est dans le même compte compromis ou si la procédure ne dit pas qui peut la récupérer en l'absence du propriétaire habituel. Placez la clé de récupération sous double contrôle, documentez la procédure de bris de glace et testez une restauration **sans** l'infrastructure de production. Pour la chaîne CI, vérifiez que les images de base, les dépendances, les actions et les configurations sont reconstructibles hors ligne ou depuis un miroir, et que les identités de secours existent pour signer et publier. Un plan qui suppose que le fournisseur SaaS et l'équipe d'astreinte sont tous les deux disponibles ne répond pas à un scénario de compromission ou de panne prolongée.

## 10.7 TP 10 : Dossier de conformité et politique de vulnérabilités

**Objectif** : produire un dossier de conformité réutilisable, avec des preuves exactes, une politique de vulnérabilités opérationnelle et des modèles prêts à l'emploi.

### Partie 1 : Matrice contrôle → preuve (45 min)

Choisissez 12 exigences réparties entre CRA, NIS2 et un référentiel volontaire (ISO 27001 ou SOC 2), et au moins une exigence DORA ou AI Act. Pour chacune, remplissez : identifiant, énoncé reformulé, contrôle technique ou processus, outil/source, preuve produite, fréquence, propriétaire, niveau de maturité (0-3), écart et action.

Exemples : « SBOM par release » → Syft + attestation cosign → référencé par digest ; « revue de code obligatoire » → règles de branche + export d'audit ; « signalement 24 h » → playbook + gabarit + contact CSIRT + exercice. Visez des preuves **exactes** (nom d'un rapport, d'un export, d'un journal), pas des intentions. Pour chaque ligne, ajoutez une colonne « lien vers la preuve » (URL ou chemin dans l'entrepôt).

**Test de qualité** : un auditeur doit pouvoir, à partir de votre matrice, retrouver la preuve en moins de 5 minutes et vérifier sa date. Si ce n'est pas le cas, la ligne n'est pas terminée.

### Partie 2 : Politique de gestion des vulnérabilités (45 min)

Rédigez une politique d'une à deux pages pour une entreprise SaaS fictive vendant en UE. Incluez le périmètre, les rôles, les sources de détection, la priorisation (KEV/EPSS/atteignabilité), les SLA, les exceptions, la CVD, la communication et les métriques. Ajoutez une procédure de signalement CRA (qui décide, qui rédige, qui transmet, dans quel délai) et un modèle d'avis de sécurité client.

**Procédure de signalement CRA attendue** :

```markdown
# Procédure de signalement CRA
1. Détection : qui reçoit l'information (PSIRT, astreinte, chercheur, client) et comment elle est qualifiée.
2. Décision (dans l'heure) : vulnérabilité activement exploitée ou incident grave affectant la sécurité du produit ?
   - Si oui : ouvrir un dossier, désigner un responsable, activer le PSIRT et le juridique.
   - Si non : documenter et suivre dans le processus de vulnérabilités.
3. Alerte précoce (< 24 h) : qui rédige, qui valide, sur quelle plateforme ENISA / quel CSIRT, quels champs.
4. Notification (< 72 h) : correctifs, mitigations, produits concernés, impact transfrontalier éventuel.
5. Rapport final (14 jours après correctif/mitigation pour une vulnérabilité exploitée ; 1 mois pour un incident grave).
6. Conservation : dossier, preuves, horodatage des envois.
```

**Modèle d'avis de sécurité client** : identifiant (CVE ou avis), sévérité, produits/versions concernés, versions corrigées, description, impact, mitigation, échéance, crédit, contact.

### Partie 3 : Registre des exceptions et due diligence tiers (30 min)

Créez un modèle de registre d'exceptions avec les colonnes suivantes : `ID`, `Vulnérabilité`, `Actif`, `Justification`, `Mitigation`, `Risque résiduel`, `Approbateur`, `Date d'expiration`, `Statut`. Remplissez deux exemples réalistes : (1) CVE élevée non corrigeable avant 30 jours car le correctif amont n'existe pas, mitigation WAF et désactivation de fonctionnalité ; (2) dépendance transitive vulnérable mais fonction non appelée, VEX `not_affected` avec preuve d'atteignabilité.

Créez un modèle de fiche tiers avec les colonnes : `Service`, `Criticité`, `Données traitées`, `Accès`, `SBOM/attestations`, `Clauses`, `Réversibilité`, `Contact incident`, `Date de revue`. Remplissez une fiche pour un fournisseur critique (par exemple votre fournisseur CI ou cloud) : identifiez les données, les accès, les preuves disponibles, les clauses de notification et le plan de sortie. Décidez si des informations manquent pour le registre DORA ou pour votre due diligence NIS2.

### Partie 4 : Test à froid de la CVD et de la notification (20 min)

Simulez une divulgation : un chercheur envoie un e-mail à `security@acme.example` signalant une vulnérabilité critique dans une API. Chronométrez : accusé de réception, création du dossier, attribution d'un identifiant, première réponse technique, décision de notification CRA/NIS2. Rédigez ensuite un avis de sécurité client pour cet exemple (sans détails exploitables avant la publication du correctif).

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| La matrice contrôle → preuve reste abstraite | Preuves décrites par des intentions | Nommer le fichier, l'export, le journal, l'URL et la date ; vérifier qu'ils existent |
| Les preuves sont introuvables ou non datées | Stockage dispersé, pas de rétention | Centraliser dans un entrepôt en lecture seule avec index par contrôle et par date |
| Les SLA ne sont jamais tenus | Pas de mesure du délai ou trop de vulnérabilités non priorisées | Suivre le délai par ticket, prioriser KEV/EPSS/atteignabilité, automatiser les relances |
| Une exception reste ouverte indéfiniment | Pas de date d'expiration ni de réexamen | Rendre l'expiration obligatoire, alerter le propriétaire, revoir en comité |
| Le canal CVD ne répond pas | Boîte non surveillée ou absence d'astreinte | Alerter en continu, tester le canal chaque année, publier `security.txt` avec une expiration surveillée |
| Le registre des tiers est incomplet | Collecte manuelle, périmètre flou | Associer chaque service critique à un propriétaire, collecter SBOM/attestations automatiquement, revoir trimestriellement |
| Le signalement réglementaire arrive en retard | Rôles et horloges non préparés | Mettre en place un playbook avec horloges (Module 8), un gabarit, des contacts et un exercice à froid |

**Critères de réussite** : chaque exigence a une preuve identifiée et un propriétaire ; les SLA sont cohérents avec les obligations de signalement ; la CVD est publiée et testable ; les modèles sont directement réutilisables ; les écarts ont une action datée ; le test à froid a mesuré les délais et identifié au moins trois améliorations.

## 10.8 Vérifiez votre compréhension

1. Pourquoi une approche « conformité d'abord » produit-elle souvent moins de sécurité qu'une approche « ingénierie d'abord » ?
2. Quelles sont les obligations de signalement du CRA, et à partir de quand s'appliquent-elles ?
3. Quelles sont les différences de délais entre NIS2, CRA et DORA pour un incident ?
4. Qu'est-ce qu'une preuve « native » et pourquoi doit-elle être produite au moment du contrôle ?
5. Pourquoi une politique de vulnérabilités doit-elle contenir un processus d'exception avec expiration ?
6. Quels éléments doivent figurer dans un fichier `security.txt`, et à quoi sert la CVD ?
7. Pourquoi le registre des tiers DORA ne peut-il pas être rempli par la seule équipe sécurité ?
8. Pourquoi une sauvegarde non testée ne compte-t-elle pas comme une mesure de résilience ?

**Éléments de réponse**

1. Parce qu'elle privilégie la documentation et les preuves reconstituées au détriment des contrôles réels, crée un programme parallèle coûteux, et ne survit pas à un incident.
    - L'ingénierie d'abord produit des contrôles mesurables dont la conformité est un sous-produit démontrable.

2. Alerte précoce sous 24 h, notification sous 72 h, rapport final sous 14 jours après correctif/mitigation pour une vulnérabilité activement exploitée ou sous 1 mois pour un incident grave
    - Signalement via la plateforme d'ENISA et le CSIRT national, applicable depuis le 11 septembre 2026.

3. NIS2 : 24 h / 72 h / 1 mois (rapport final).
    - CRA : 24 h / 72 h / 14 jours (vulnérabilité exploitée corrigée) ou 1 mois (incident grave).
    - DORA : notification initiale dans les 4 h après classification et au plus tard 24 h après connaissance, rapport intermédiaire 72 h après l'initiale, rapport final 1 mois après l'intermédiaire.

4. Une preuve native est produite par le contrôle lui-même pendant son exécution (rapport de scan, attestation, journal d'audit, export d'API).
    - Elle reflète l'état réel au moment du contrôle, ne peut pas être embellie après coup et coûte beaucoup moins cher à collecter.

5. Pour rendre explicite et temporaire l'acceptation d'un risque : justification, mitigation, approbation nommée, échéance et réexamen empêchent les exceptions de devenir des angles morts permanents.

6. Contact, expiration, langues préférées, URL canonique, politique de divulgation (et éventuellement offre d'emploi).
    - La CVD organise la réception, le traitement et la coordination de la publication des vulnérabilités signalées, protège les chercheurs et les utilisateurs, et produit des avis exploitables.

7. Parce que les faits techniques (hébergement, sous-traitants, accès, données, réversibilité, preuves de sécurité, dépendances) sont détenus par les équipes qui exploitent les services.
    - Sans elles, le registre est incomplet ou faux, ce qui est pire qu'un registre partiel assumé.

8. Parce qu'une sauvegarde peut être corrompue, incomplète, chiffrée avec une clé perdue ou inutilisable dans le délai requis.
    - Seule une restauration testée prouve que le RTO/RPO est atteignable et que la procédure fonctionne.


> **À retenir**
> - CRA, NIS2, DORA et AI Act convergent vers : **inventaire, gestion des vulnérabilités, preuves, notification, résilience**.
> - La **politique de vulnérabilités** et la **CVD** sont des documents opérationnels, testés par des exercices, pas des annexes juridiques.
> - Collectez les preuves **automatiquement** dans le flux de livraison ; l'audit doit être une lecture de données existantes.
<!-- DETAIL:FIN -->
