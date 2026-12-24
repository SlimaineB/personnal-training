# Module 10 — Gouvernance, gestion des risques et conformité des systèmes d'IA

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

**Documentation** : un *system card* ou dossier de système décrit la finalité, les utilisateurs, les limites, les données, le modèle et sa version, l'architecture, les évaluations (avec résultats et limites), les contrôles de sécurité, les SLO, le plan d'incident, les fournisseurs, les changements et les décisions d'approbation. Pour un composant loué, le fournisseur fournit sa documentation ; vous devez quand même évaluer l'usage dans votre contexte. Pour un usage à haut risque, l'AI Act exige des éléments supplémentaires (gestion des risques, qualité des données, documentation technique, supervision humaine, robustesse, journalisation) ; vérifiez le texte applicable et faites valider la qualification.

**Tiers et fournisseurs** : évaluez la sécurité, la confidentialité, les conditions de rétention et d'entraînement sur vos données, la localisation, la disponibilité, les sous-traitants, les certificats et l'audit. Prévoyez une stratégie de sortie : où sont les données, les embeddings, les configurations, les prompts ? Peut-on basculer de modèle ou de fournisseur sans perdre l'historique ? Un fournisseur qui change silencieusement de modèle casse vos évaluations : épinglez les versions et testez les changements.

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

## 10.3 Registre des risques et preuves

Un registre utile tient sur une page par système mais couvre les risques réels. Pour chaque ligne : **risque**, **scénario/cause**, **impact** (sécurité, droits, financier, réputation, continuité), **probabilité**, **contrôles existants**, **efficacité du contrôle**, **risque résiduel**, **propriétaire**, **échéance** et **preuve** (lien vers un test, un rapport, une config). Exemples : fuite de données par RAG inter-tenant ; action d'agent non autorisée ; hallucination sur une procédure critique ; panne du fournisseur de modèle ; dérive de qualité ; coût incontrôlé ; dépendance à un index non sauvegardé ; biais dans une décision automatisée.

Évaluez l'efficacité des contrôles par des **tests**, pas par l'existence d'un document : un test d'accès croisé échoue-t-il si on retire l'ACL ? Le rollback a-t-il été répété ? La suppression d'un document est-elle vérifiée dans l'index et les caches ? Le juge LLM est-il calibré ? Le runbook d'incident a-t-il été joué ? Le registre doit distinguer le risque **inhérent** (avant contrôles) et le risque **résiduel** (après), et accepter explicitement le résidu avec un propriétaire. Un risque accepté sans propriétaire ni date n'est pas accepté, il est oublié.

**Audit** : préparez un dossier de preuves indexé : inventaire, classification, AIPD/DPIA si applicable, threat model, résultats d'évaluation et versions, tests de sécurité, manifeste de release, SLO et rapports d'incident, contrats et évaluations fournisseurs, journal des approbations, preuves de suppression/rétention, formation des utilisateurs. L'audit interne ou externe doit pouvoir suivre une décision de bout en bout : qui a approuvé, avec quelles preuves, quelle version, quel résultat. C'est aussi ce qui permet de répondre à une réclamation ou à un incident.

## 10.4 TP 6 — Audit d'un système IA, dossier de risque et exercice d'incident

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

**Résultat attendu** : le rapport classe `assistant-runbooks` en `ACCEPT` (avec revue périodique et déclencheur de transparence si des utilisateurs interagissent avec l'IA) et `agent-remediation` en `BLOCKED` ; il liste les contrôles manquants. Le script est une aide de tri : la conformité, la qualification AI Act, l'appréciation du risque résiduel et l'acceptation appartiennent à des humains et, le cas échéant, au juridique.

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
