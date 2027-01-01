# Parcours de révision : devsecops

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Comment consolider tout le cours en une lecture active, sans relire chaque page, tout en sachant retrouver la preuve ou le mécanisme précis ?

## 2. L'intuition

Relisez d'abord les dix idées, puis revenez sur les mécanismes et les mesures qui les justifient.

## 3. La construction mentale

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

## 4. Le mécanisme réel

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

## 5. L'application

- Refaire les TP et les ateliers du cours en cachant les corrigés.
- Produire une fiche d'une page : définitions, ordres de grandeur, commandes réflexes et pièges.
- Répondre aux quiz des chapitres puis à l'examen final sans relire.

## 6. La vérification

- [ ] Je peux expliquer sans notes : **Identité avant tout**.
- [ ] Je peux expliquer sans notes : **Une fuite se traite par la révocation**.
- [ ] Je peux expliquer sans notes : **Le code et les dépendances sont une surface d'exécution**.
- [ ] Je peux expliquer sans notes : **La CI/CD est une cible**.
- [ ] Je peux expliquer sans notes : **La confiance se prouve**.
- [ ] Je peux expliquer sans notes : **Ne confondez pas déclaré et appliqué**.
- [ ] Je peux expliquer sans notes : **L'IaC déplace le risque vers l'état, le plan et la dérive**.
- [ ] Je peux expliquer sans notes : **La détection se corrèle et se prépare**.
- [ ] Je peux expliquer sans notes : **L'agent est un utilisateur privilégié**.
- [ ] Je peux expliquer sans notes : **La conformité et la maturité se prouvent par le fonctionnement**.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->

<!-- DETAIL:FIN -->
