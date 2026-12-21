# Module 10 — Gouvernance, conformité et résilience

> **Objectifs**
>
> - Naviguer dans le paysage réglementaire européen 2026-2028 : CRA, NIS2, DORA, AI Act, RGPD.
> - Traduire les exigences en contrôles d'ingénierie et en **preuves collectées automatiquement**.
> - Construire une politique de gestion des vulnérabilités et une politique de divulgation coordonnée (CVD).
> - Organiser la due diligence des tiers et la résilience (sauvegardes, PCA, crise, exercices).
> - Utiliser les référentiels (ISO 27001, SOC 2, PCI DSS 4.0.1, NIST CSF 2.0/SSDF) sans créer un second programme parallèle.

**Durée** : 2 h 30 · **Prérequis** : Modules 1-8 · **TP associé** : TP 10.

## 10.1 La conformité comme conséquence de l'ingénierie

Une organisation conforme par accident (parce qu'un audit annuel a coûté cher) n'est pas résiliente. L'objectif est que chaque exigence réglementaire soit satisfaite par un **contrôle technique** ou un **processus documenté**, dont la **preuve** est produite en continu par la chaîne d'outils. Le même travail sert alors plusieurs cadres : une politique de vulnérabilités alimente le CRA, NIS2, ISO 27001 et les questionnaires clients.

| Cadre | Nature | Ce qu'il exige en pratique pour une équipe DevSecOps | Échéances / état fin 2026 |
|---|---|---|---|
| **CRA** (Règlement UE 2024/2847) | Produits avec éléments numériques mis sur le marché UE | Sécurité dès la conception, SBOM, gestion des vulnérabilités, mises à jour de sécurité, période de support, signalement des vulnérabilités exploitées et incidents graves, marquage CE | En vigueur depuis le 10 déc. 2024 ; **signalement applicable depuis le 11 sept. 2026** ; application complète le **11 déc. 2027** |
| **NIS2** (Directive UE 2022/2555) | Entités essentielles et importantes (secteurs critiques, taille) | Gouvernance et responsabilité de la direction, gestion des risques (dont supply chain), signalement d'incidents, continuité, audits | Transposition nationale en retard : 24 États membres sur 27 avec une loi en vigueur à la mi-décembre 2026 ; paquet de simplification proposé le 20 janv. 2026 |
| **DORA** (Règlement UE 2022/2554) | Entités financières et prestataires TIC critiques | Gestion du risque TIC, registre des tiers, signalement d'incidents majeurs, tests de résilience (TLPT), surveillance des prestataires critiques | Applicable depuis le 17 janv. 2025 ; RTS sur le signalement (Règlement délégué 2025/301) applicables depuis le 12 mars 2025 |
| **AI Act** (Règlement UE 2024/1689, modifié par 2026/1744) | Fournisseurs et déployeurs de systèmes d'IA dans l'UE | Gouvernance, documentation, transparence, gestion des risques, cybersécurité des systèmes à haut risque | GPAI depuis le 2 août 2025 ; application générale et transparence depuis le 2 août 2026 ; haut risque annexe III au 2 déc. 2027, annexe I au 2 août 2028 |
| **RGPD** | Traitements de données personnelles | Minimisation, sécurité, AIPD, notification des violations (72 h), droits | En vigueur |
| **ISO/IEC 27001:2022** | Certification de système de management | Contrôles annexe A (organisationnels, personnes, physiques, technologiques), amélioration continue | Volontaire, souvent exigé par les clients |
| **ISO/IEC 27017, 27018, 42001** | Extensions cloud / données personnelles cloud / management de l'IA | Contrôles spécifiques | Volontaire |
| **SOC 2** (AICPA) | Rapport d'attestation (sécurité, disponibilité, confidentialité, intégrité, vie privée) | Contrôles continus, preuves, audits | Souvent exigé par les clients SaaS |
| **PCI DSS 4.0.1** | Données de cartes | Toutes les exigences, y compris les exigences futures-datées applicables depuis le 31 mars 2025 | Selon le périmètre |
| **NIST CSF 2.0 / SSDF / SP 800-61r3** | Référentiels volontaires | Gouvernance, identification, protection, détection, réponse, rétablissement ; pratiques de développement sécurisé ; réponse à incident | Volontaire, souvent contractualisé |

## 10.2 CRA : ce que « produit avec éléments numériques » implique

Le CRA s'applique aux produits matériels et logiciels mis sur le marché de l'Union et connectés directement ou indirectement à un réseau, y compris les composants placés séparément. Les logiciels libres ne sont pas exclus par principe, mais le règlement distingue les projets open source hors activité commerciale et les « stewards » open source, avec des obligations allégées (notamment le signalement à partir du 11 décembre 2027). Les produits déjà mis sur le marché avant le 11 décembre 2027 ne sont concernés que s'ils subissent une modification substantielle, mais les obligations de signalement s'appliquent déjà à tout produit disponible sur le marché.

**Obligations clés des fabricants** (art. 13 et annexe I) :

1. **Évaluation des risques de cybersécurité** documentée et proportionnée, couvrant la conception, le développement, la production, la livraison et la maintenance.
2. **Sécurité dès la conception et par défaut** : surface d'attaque minimale, pas de mots de passe par défaut faibles ou uniques, protection de la confidentialité, de l'intégrité et de la disponibilité, mécanismes de limitation de l'impact, journalisation et surveillance de sécurité, minimisation des données, mise à jour sécurisée.
3. **Gestion des vulnérabilités** pendant la période de support : identification, correction, mises à jour de sécurité, divulgation coordonnée, SBOM « dans un format couramment utilisé et lisible par machine couvrant au moins les dépendances de premier niveau » (le SBOM n'a pas à être publié), politique de vulnérabilités.
4. **Période de support** déterminée et communiquée, avec date de fin claire.
5. **Signalement** : vulnérabilités activement exploitées et incidents graves ayant un impact sur la sécurité du produit, via la plateforme unique d'ENISA, au CSIRT de l'État membre d'établissement principal et à ENISA : alerte précoce sous **24 h**, notification sous **72 h**, rapport final sous **14 jours** après la mise à disposition d'un correctif ou d'une mesure d'atténuation pour une vulnérabilité exploitée, ou sous **1 mois** pour un incident grave.
6. **Évaluation de conformité et marquage CE** ; documentation technique conservée à disposition des autorités. Certains produits critiques relèvent d'une évaluation plus stricte.

> **Conformité — par où commencer pour le CRA**
> 1. Inventorier les produits et composants vendus dans l'UE, identifier le fabricant et la période de support.
> 2. Formaliser la politique de vulnérabilités (SBOM par release, CVD, SLA, mises à jour, PSIRT) et la procédure de signalement 24 h/72 h.
> 3. Vérifier la sécurité dès la conception et par défaut (revue de conception, PSS/cloud, mots de passe, mises à jour signées).
> 4. Préparer la documentation technique et les preuves : SBOM, VEX, résultats de tests, attestations, journaux de remédiation.
> 5. S'entraîner au signalement (gabarits, astreinte, contacts CSIRT/ENISA) avant qu'un incident ne survienne.

## 10.3 NIS2 et DORA : gouvernance, tiers et résilience

**NIS2** renforce quatre dimensions utiles à DevSecOps :

- **Responsabilité de la direction** : approbation et supervision des mesures de gestion des risques, formation, sanctions possibles. Traduisez cela en indicateurs de risque visibles au comité et en décisions tracées.
- **Gestion des risques** : analyse des risques, sécurité de la chaîne d'approvisionnement, gestion des incidents, continuité (sauvegardes, crisis management), sécurité des RH, MFA, communications chiffrées, gestion des vulnérabilités et des identités. Les mesures sont proportionnées et fondées sur une approche « tout danger ».
- **Signalement** : alerte précoce sous 24 h, notification sous 72 h, rapport final sous 1 mois (et rapports intermédiaires sur demande) pour les incidents significatifs ; les entités doivent aussi signaler les vulnérabilités activement exploitées dans certains cas. Les autorités nationales précisent les modalités.
- **Sanctions** : jusqu'à 10 M€ ou 2 % du chiffre d'affaires mondial pour les entités essentielles, 7 M€ ou 1,4 % pour les entités importantes, selon la transposition.

**DORA** ajoute une discipline spécifique au secteur financier :

- **Registre des informations** sur les contrats TIC (tiers), tenu à jour, avec hiérarchie des fonctions critiques ou importantes.
- **Gestion du risque tiers** : due diligence, clauses contractuelles (accès, audit, réversibilité, sortie), surveillance, concentration.
- **Signalement d'incidents majeurs** : notification initiale dans les 4 h suivant la classification et au plus tard 24 h après la connaissance ; rapport intermédiaire sous 72 h après la notification initiale ; rapport final sous 1 mois.
- **Tests de résilience** : tests annuels, TLPT pour les entités désignées, scénarios incluant la supply chain et les prestataires critiques.
- **Surveillance des prestataires TIC critiques** par les autorités européennes (désignation, recommandations, inspections).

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

**Standards CVD** : ISO/IEC 29147 (divulgation de vulnérabilités) et ISO/IEC 30111 (traitement des vulnérabilités), guide ENISA sur la divulgation coordonnée. Publiez un fichier `/.well-known/security.txt` (RFC 9116) avec un contact, une politique et une date d'expiration.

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

**OSCAL** (NIST) permet de représenter formellement contrôles, profils d'évaluation et résultats pour automatiser la conformité. Peu d'organisations l'utilisent de bout en bout, mais l'idée est essentielle : **un identifiant de contrôle, une source de preuve, une fréquence, un propriétaire**. Un tableur de mapping suffit pour commencer, à condition qu'il pointe vers des preuves réelles et datées.

> **Risque 2026 — la conformité sans sécurité**
> Un fabricant qui publie un SBOM incomplet ou un VEX `not_affected` non étayé pour respecter une échéance CRA s'expose à une double peine : l'incident de sécurité et la perte de confiance des clients et des autorités. La conformité doit être **le sous-produit** d'une ingénierie saine, pas un habillage.

## 10.6 Résilience et gestion de crise

- **Sauvegardes** : chiffrées, immuables (WORM) ou dans un compte isolé, avec une clé de récupération protégée ; **restauration testée** au moins une fois par trimestre. Une sauvegarde non testée n'existe pas.
- **Plan de continuité et de reprise** : RTO/RPO par service, dépendances critiques (registre, CI, cloud, fournisseur d'identité, DNS), procédures manuelles de secours. Le CRA exige des mécanismes de limitation de l'impact ; NIS2 et DORA exigent continuité et reprise.
- **Crise** : cellules de crise, rôles, canaux de communication hors bande (ne pas dépendre du service compromis), porte-parole, modèles de communication, critères d'escalade. Testez au moins une fois par an par un exercice de crise.
- **Rançongiciel et destruction** : segmentation, comptes d'administration séparés, sauvegardes hors ligne, procédure de reconstruction de la CI et des clusters (infrastructure as code, images de base, dépôts, secrets), délai de restauration testé.
- **Post-incident** : retour d'expérience, mise à jour des contrôles, des détections, des politiques et des exercices.

## 10.7 TP 10 — Dossier de conformité et politique de vulnérabilités

**Partie 1 — Matrice contrôle → preuve (45 min)**

Choisissez 12 exigences réparties entre CRA, NIS2 et un référentiel volontaire (ISO 27001 ou SOC 2). Pour chacune, remplissez : identifiant, énoncé reformulé, contrôle technique ou processus, outil/source, preuve produite, fréquence, propriétaire, niveau de maturité (0-3), écart et action. Visez des preuves **exactes** (nom d'un rapport, d'un export, d'un journal), pas des intentions.

Exemples : « SBOM par release » → Syft + attestation cosign → référencé par digest ; « revue de code obligatoire » → règles de branche + export d'audit ; « signalement 24 h » → playbook + gabarit + contact CSIRT + exercice.

**Partie 2 — Politique de gestion des vulnérabilités (45 min)**

Rédigez une politique d'une à deux pages pour une entreprise SaaS fictive vendant en UE. Incluez le périmètre, les rôles, les sources de détection, la priorisation (KEV/EPSS/atteignabilité), les SLA, les exceptions, la CVD, la communication et les métriques. Ajoutez une procédure de signalement CRA (qui décide, qui rédige, qui transmet, dans quel délai) et un modèle d'avis de sécurité client.

**Partie 3 — Registre des exceptions et due diligence tiers (30 min)**

Créez un modèle de registre d'exceptions (ID, vulnérabilité, actif, justification, mitigation, risque résiduel, approbateur, date d'expiration, statut) et un modèle de fiche tiers (service, criticité, données, accès, SBOM/attestations, clauses, réversibilité, contact incident, date de revue). Remplissez les deux avec un exemple réaliste.

**Critères de réussite** : chaque exigence a une preuve identifiée et un propriétaire ; les SLA sont cohérents avec les obligations de signalement ; la CVD est publiée et testable ; les modèles sont directement réutilisables ; les écarts ont une action datée.

> **À retenir**
> - CRA, NIS2, DORA et AI Act convergent vers : **inventaire, gestion des vulnérabilités, preuves, notification, résilience**.
> - La **politique de vulnérabilités** et la **CVD** sont des documents opérationnels, testés par des exercices, pas des annexes juridiques.
> - Collectez les preuves **automatiquement** dans le flux de livraison ; l'audit doit être une lecture de données existantes.
