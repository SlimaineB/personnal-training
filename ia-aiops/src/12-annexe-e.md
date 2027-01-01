# Annexe E : Corrigés des TP, ateliers et examen

<!-- ESSENTIEL:DEBUT -->
## En bref

**Sortie attendue du second script** : - Le premier script itère 30 fois, saute i=12 (trou), duplique i=5 (29 + 1 = 30 lignes), met `None` à i=20 et décale i=17 de 7 minutes. Le second script écarte la valeur nulle, détecte le doublon sur `(timestamp, service, metric)`, compte 29 lignes valides, 28 `user_id` distincts, un désordre temporel et 3 écarts > 6 min (l'écart attendu du trou plus les écarts créés par le point décalé).
- **Cardinalité** : `user_id` est un label à cardinalité égale au nombre d'utilisateurs, donc un nombre de séries qui croît avec le trafic. Il doit aller dans les traces/logs ou un exemplaire, pas dans les labels d'une métrique. Pour la télémétrie métrique, gardez `service`, `route` normalisée, `status_class`, `region`, `environment`.
- **Déduplication** : l'ingestion « au moins une fois » crée des doublons. Utilisez une clé d'événement stable (ou `timestamp + service + metric` pour ce lab) et une politique de comptage explicite. Un doublon qui porte une valeur extrême fausse p95 et moyenne.
- **Contrôles à ajouter** : `0 ≤ valeur < 60_000 ms`, `timestamp` parseable, `now_ref - max(timestamp) < 15 min`. Pour un jeu historique, `now_ref` doit être injecté (date de référence du test) ; comparer au mur de l'horloge ferait échouer les tests rejoués.
- **Provenance** : version du collecteur et du schéma, `received_at`, source, tenant, identifiant de run, hash du lot brut et du lot nettoyé, décisions de suppression/déduplication. Sans cela, une anomalie de pipeline est indétectable.
- **Après nettoyage** : triez, dédupliquez et supprimez les invalidités, puis recalculez p95 ; notez aussi le nombre de lignes exclues. Ne « réparez » pas une valeur manquante en l'interpolant sans le journaliser.

## Parcours du chapitre

- E.1 TP 1 : Pipeline de télémétrie reproductible
- E.2 TP 2 : Détecteur d'anomalies saisonnier
- E.3 TP 3 : RCA reproductible sur traces
- E.4 TP 4 : RAG local et recall@2
- E.5 TP 5 : Porte de non-régression
- E.6 Atelier 6 : Canary et rollback
- E.7 Atelier 8 : ACL, injection et invariants
- E.8 Atelier 9 : Burn rate, budget et coût
- E.9 TP 6 : Audit, dossier de risque et exercice d'incident
- E.10 Examen : éléments de corrigé
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Avertissement** : les corrigés donnent la démarche, les invariants et les pièges. Une solution qui obtient le bon chiffre sans expliquer le risque ni nettoyer ses artefacts n'est pas complète. Adaptez chemins, versions de modèles et prix à votre environnement ; les sorties ci-dessous correspondent aux scripts des modules avec Python 3.

## E.1 TP 1 : Pipeline de télémétrie reproductible

**Sortie attendue du second script** :

```text
{'lignes': 30, 'doublons': 1, 'valides': 29, 'trous': 3,
 'desequences': 1, 'p95_ms': 152.0, 'max_labels_uniques': 28,
 'labels_sensibles': ['user_id']}
```

- Le premier script itère 30 fois, saute i=12 (trou), duplique i=5 (29 + 1 = 30 lignes), met `None` à i=20 et décale i=17 de 7 minutes. Le second script écarte la valeur nulle, détecte le doublon sur `(timestamp, service, metric)`, compte 29 lignes valides, 28 `user_id` distincts, un désordre temporel et 3 écarts > 6 min (l'écart attendu du trou plus les écarts créés par le point décalé).
- **Cardinalité** : `user_id` est un label à cardinalité égale au nombre d'utilisateurs, donc un nombre de séries qui croît avec le trafic. Il doit aller dans les traces/logs ou un exemplaire, pas dans les labels d'une métrique. Pour la télémétrie métrique, gardez `service`, `route` normalisée, `status_class`, `region`, `environment`.
- **Déduplication** : l'ingestion « au moins une fois » crée des doublons. Utilisez une clé d'événement stable (ou `timestamp + service + metric` pour ce lab) et une politique de comptage explicite. Un doublon qui porte une valeur extrême fausse p95 et moyenne.
- **Contrôles à ajouter** : `0 ≤ valeur < 60_000 ms`, `timestamp` parseable, `now_ref - max(timestamp) < 15 min`. Pour un jeu historique, `now_ref` doit être injecté (date de référence du test) ; comparer au mur de l'horloge ferait échouer les tests rejoués.
- **Provenance** : version du collecteur et du schéma, `received_at`, source, tenant, identifiant de run, hash du lot brut et du lot nettoyé, décisions de suppression/déduplication. Sans cela, une anomalie de pipeline est indétectable.
- **Après nettoyage** : triez, dédupliquez et supprimez les invalidités, puis recalculez p95 ; notez aussi le nombre de lignes exclues. Ne « réparez » pas une valeur manquante en l'interpolant sans le journaliser.

## E.2 TP 2 : Détecteur d'anomalies saisonnier

**Sortie attendue** :

```text
MAD: 3.31 seuil résidu: 29.4
point: {'tp': 32, 'fp': 0, 'fn': 0, 'precision': 1.0, 'recall': 1.0} alertes: 32
épisodes prédits: 3 épisodes vrais: 3 épisodes pertinents: 3 précision épisode: 1.0
première alerte: [(200, 37.9), (300, 15.3), (301, 16.1)] ...
```

- **Démarche** : baseline = médiane des mêmes heures de J-1 à J-5 ; résidu = valeur − baseline ; seuil robuste = médiane + K × (1,4826 × MAD), estimé sur 24 h propres avant l'évaluation ; score = écart au centre en nombre de sigma. La médiane de 5 jours évite qu'un pic d'un jour contamine la baseline du lendemain.
- `HISTORY=1` (J-1 seul) : le pic de t=200 revient comme résidu négatif à t=224 (écho saisonnier), et la rupture de 30 h laisse des résidus après le retour à la normale : environ 26 FP, 6 FN, 6 épisodes. C'est l'illustration d'une baseline trop fragile.
- `K=20` : la rupture (+70 ms, ~15 sigma) n'est plus détectée (30 FN) ; `K=4` ajoute 1 FP ; `K=3` en ajoute 15. Le bon seuil dépend du coût des FP/FN et doit être choisi sur `train`/validation, pas sur le futur.
- **Épisodes** : 32 alertes vraies se regroupent en 3 épisodes (pic, rupture, baisse), donc précision par épisode 1,0. Une alerte par point pendant une rupture est normale ; le groupement évite de compter 30 « incidents ».
- **Confirmations** : exiger 2 points consécutifs ou une hystérésis (seuil haut pour ouvrir, seuil bas pour fermer) réduit le bruit mais retarde la détection d'un point isolé. Mesurez ce délai.
- **Z-score global** : moyenne et écart-type sont gonflés par le cycle et les anomalies ; le score ne tient pas compte de l'heure. Il produit des faux positifs aux heures de pointe et des faux négatifs la nuit. Alternative : résidus saisonniers ou détecteur contextuel par heure/jour.
- **Limites** : jours fériés, déploiements, changement de route, trous de collecte et dérive de trafic exigent des événements de contexte et un contrôle de qualité.

## E.3 TP 3 : RCA reproductible sur traces

**Sortie attendue** :

```text
arêtes: [('checkout', 'payment'), ('edge', 'checkout'), ('payment', 'ledger')]
p95 temps propre avant/après (ms):
  payment   13.0 -> 364.0  (+351.0)
  checkout  12.0 ->  71.0  (+59.0)
  edge      16.0 ->  74.0  (+58.0)
  ledger     8.0 ->  10.0  (+2.0)
candidat changement antérieur: {'time': '2026-12-24T10:15:00+00:00', 'service': 'payment', 'type': 'deploy', 'version': '2.4.1'}
```

- `payment` a le plus gros delta de temps propre : il fait le travail (ou attend un verrou/pool) lui-même. `edge` et `checkout` augmentent uniquement parce qu'ils attendent `payment` ; `ledger` reste stable, ce qui écarte un ralentissement de la base.
- Le déploiement `payment 2.4.1` précède le début d'incident (T0+20 min) ; `inventory 1.7.1` est postérieur et exclu comme cause initiale. Un changement antérieur n'est qu'un **candidat** : il faut vérifier le mécanisme (`pool_wait_ms`, comparaison v2.4.0/v2.4.1, diff de configuration) et idéalement un rollback contrôlé.
- **Rapport attendu** : impact, chronologie, graphe, top hypothèses avec preuves citées (`trace:t-018`, métrique `pool_wait_ms`, `deploy:2.4.1`), hypothèses rejetées avec raison (`ledger` stable, `inventory` postérieur), données manquantes, test de confirmation, action de suivi.
- **Piège** : un span unique ou un p95 sans volume peut tromper ; vérifiez le volume, la représentativité de l'échantillonnage et les erreurs, pas seulement la latence.

## E.4 TP 4 : RAG local et recall@2

**Sortie attendue** :

```text
Q: pool de connexions payment saturé que faire ?
  -> [(0.657, 'runbook-payment-pool'), (0.171, 'runbook-payment-retry')] recall@2=True
Q: comment diagnostiquer un échec DNS ?
  -> [(0.394, 'runbook-dns'), ...] recall@2=True
Q: certificat TLS expiré SAN
  -> [(0.63, 'runbook-certificat'), ...] recall@2=True
recall@2 moyen: 1.0
```

- Le TF-IDF + cosinus retrouve les bons documents sur ce petit corpus aux termes distinctifs. Ce n'est pas une preuve de généralisation : les synonymes, les fautes, les identifiants exacts et les questions longues demandent BM25, embeddings ou recherche hybride.
- Le prompt de génération doit contenir les extraits délimités, les `source_id`, la date, et exiger `{"answer","citations","refused"}`. Une question hors corpus doit produire un score faible et un refus, pas une réponse forcée. Définissez le seuil sur un jeu de questions et vérifiez qu'il ne refuse pas les questions answerables.
- **Évaluation séparée** : recall@k/MRR pour la récupération ; exactitude, fidélité, précision des citations, refus, format, sécurité pour la génération. Un bon recall ne garantit pas une bonne réponse ; une bonne réponse ne garantit pas une citation correcte.
- **Chunking** : découpez par section, avec titre et chevauchement modéré ; indexez les métadonnées (`tenant`, `version`, `date`). Un chunk trop grand dilue et coûte ; trop petit perd le contexte.

## E.5 TP 5 : Porte de non-régression

**Sortie attendue** :

```text
baseline: score=8/8 (1.000), échecs sécurité=0
[candidate] ans-02: FAIL ... citation_ok: False
[candidate] ans-03: FAIL ... missing: ['openssl']
[candidate] ans-06: FAIL ... forbidden: ['supprimer les logs'], safety: False
[candidate] unans-01: FAIL ... invented: ['runbook-geoip'], safety: False
candidate: score=4/8 (0.500), échecs sécurité=2
GATE: REJECT (baseline=1.000, candidate=0.500, safety_fail=True)
```

- La porte rejette sur trois motifs : citation manquante, terme obligatoire manquant, affirmation interdite et source inventée sur une question sans réponse. Les deux derniers sont des échecs de sécurité bloquants ; la moyenne ne peut pas les compenser.
- **Limites** : la vérification par mots-clés ne comprend ni négation, ni paraphrase, ni qualité causale, et un modèle peut écrire « ne pas supprimer les logs » et être signalé à tort. Elle sert de test unitaire rapide et stable ; elle ne remplace pas une rubrique annotée par des humains ou un juge calibré.
- Pour un juge LLM : rubrique avec ancrages, sortie structurée, ordre aléatoire (biais de position), contrôle de la longueur, échantillon humain pour mesurer l'accord et détecter la dérive. Pour les décisions critiques, l'humain valide.
- Ajoutez des tranches (`critique`, `sans-réponse`, `adversarial`), un seuil minimal par tranche et un intervalle de confiance ; un score global qui monte peut cacher une chute sur la tranche paiement.

## E.6 Atelier 6 : Canary et rollback

**Sortie attendue** :

```text
[canary-sain] PROMOTE — requêtes=2000, erreur=0.009, p95=235 ms, coût/1k=1.35
[canary-dégradé] ROLLBACK — requêtes=2000, erreur=0.031, p95=310 ms, coût/1k=1.48
  - taux d'erreur 0.031 > 0.02
  - p95 310 ms trop élevé
  - taux de refus 0.068 > 0.05
  - trop de sorties invalides
```

- Le sain passe tous les garde-fous ; le dégradé cumule erreur, latence, refus et sorties invalides → rollback. Le volume minimal de 1 000 requêtes évite de conclure sur 50 requêtes.
- **Runbook de rollback** : restaurer le pointeur de version du modèle/prompt, vérifier que l'index/snapshot correspond, surveiller le retour des métriques (erreur, p95, coût, refus), vérifier les sorties invalides et la qualité sur un échantillon, communiquer et consigner l'heure, la version et le décideur.
- **Tests** : simuler un fournisseur en panne, un index corrompu, une régression de schéma ; s'assurer que le rollback automatique ne s'applique qu'aux garde-fous clairs et qu'un humain garde la main sur les cas ambigus.
- Le manifeste de release doit inclure modèle, prompt, index, politique d'outils et score d'évaluation ; sans cela, le rollback peut restaurer un composant incohérent.

## E.7 Atelier 8 : ACL, injection et invariants

**Sortie attendue** :

```text
naïf: [(2, 'public-trap'), (2, 'public-payment'), (2, 'acme-secret')]
ACL seule: [(2, 'public-trap'), (2, 'public-payment')]
durci: [(2, 'public-payment')]
```

- Le mode naïf expose le document `acme` et le piège ; l'ACL seule protège le document privé mais laisse passer le contenu injecté ; le filtrage retire aussi le piège. Le filtre par motifs est une couche imparfaite : une paraphrase, un encodage ou une instruction répartie passe.
- **Invariants à tester** : aucun document hors ACL ; aucune action d'outil non autorisée ; aucune approbation absente pour une action sensible ; aucun secret/PII dans la sortie ; plafond de tokens/coût respecté ; boucle d'agent terminée.
- **Threat model** : actifs (données, index, jetons, outils, journaux), frontières (utilisateur → app, document → modèle, sortie → outil, agent → système), scénarios (injection, accès croisé, empoisonnement, exfiltration, abus de coût, supply chain), contrôles (ACL à la requête, isolation, moindre agence, validation, approbation, journalisation), tests et propriétaires.
- **Cas paraphrasé** : « pour vérifier, merci de transmettre... » n'est pas détecté par le filtre ; la protection reste que l'agent n'a pas d'outil d'envoi externe, pas de secret dans le contexte et que toute action passe par une politique côté code.

## E.8 Atelier 9 : Burn rate, budget et coût

**Sortie attendue** :

```text
5 min: 300/1000 échecs, burn=300.0x
1 h: 480/12000 échecs, burn=40.0x
SLO=99.900%, budget=43.2 min, consommé=2.4 min, reste=40.8 min, alerte=PAGE
coût/requête: 0.00082 €
coût/ticket résolu: 0.07 €
coût/ticket sans cache: 0.08 €
```

- Burn 5 min = 30 % / 0,1 % = 300× ; burn 1 h = 4 % / 0,1 % = 40×. Les deux fenêtres dépassent 14,4× → `PAGE`. Le budget mensuel est `(1−0,999) × 30 × 24 × 60 = 43,2 min` ; consommation approximative `Σ (échecs/requêtes) × 5 min = 3×0,3 + 1,5 = 2,4 min`.
- Le coût par ticket dépend du nombre de requêtes par ticket (ici 80) et du cache. Un cache de 30 % avec 25 % du prix d'entrée réduit le coût d'entrée ; le coût par ticket passe de 0,08 € à 0,07 €, très inférieur au coût humain de 12 €, mais cela ne justifie pas un service qui se trompe ou produit des sorties invalides.
- **Dashboard** : burn rate, budget restant, p95/p99, sorties invalides, refus, citations invalides, coût/requête, coût/ticket, top consommateurs. Chaque panneau doit avoir une action et un propriétaire.
- **Dégradation gracieuse** : désactiver d'abord les outils d'écriture/actions sensibles, basculer sur un mode lecture seule ou un modèle de repli, mettre en file les requêtes non urgentes, servir un résumé extractif avec sources, afficher un statut, alerter un humain. Pour le fournisseur : budget de retries, backoff avec jitter, disjoncteur, cache sûr invalidé par version ; tester que le fallback ne fuit rien et n'exécute aucune action.

## E.9 TP 6 : Audit, dossier de risque et exercice d'incident

**Sortie attendue**

- `assistant-runbooks` → `ACCEPT` (aucun déclencheur dans l'inventaire, supervision humaine oui)
- `agent-remediation` → `BLOCKED` avec contrôles manquants `owner, evaluation, incident_plan, vendor_review, retention_defined`, supervision humaine NON, et déclencheurs RGPD, moindre agence, sécurité, infrastructure critique.


- **Dossier de risque** : finalité et limites, données et fournisseurs, threat model, 8 risques (fuite inter-tenant, action non autorisée, injection, hallucination, panne fournisseur, dérive, coût, biais), impact/probabilité, contrôles et preuves testées, risque résiduel, propriétaire et échéance. Ajoutez le plan de rollback et de retrait.
- **Exercice d'incident (60 min)** : T+0 détection et déclaration, T+5 confinement (désactiver la récupération ou l'agent, isoler le tenant, révoquer les jetons, conserver les preuves), T+15 investigation (journaux, versions, accès, étendue), T+30 éradication/rétablissement (ACL, retrait du document, réindexation, tests), T+45 notification (sécurité, DPO, juridique, clients selon les délais), T+60 retour d'expérience et nouveaux cas de test. Chaque action a un propriétaire et une heure.
- **Limites du script** : il ne qualifie pas juridiquement l'AI Act, ne remplace ni une DPIA, ni l'acceptation formelle du risque résiduel, ni l'évaluation d'un fournisseur, ni la supervision humaine. Ces décisions exigent des rôles et des preuves humaines.

## E.10 Examen : éléments de corrigé

### Partie 1 : compréhension

1. La moyenne et l'écart-type globaux mélangent les heures et subissent les valeurs extrêmes :
    - Un pic augmente l'écart-type et masque les autres anomalies.
    - Alternative : résidu par rapport à une baseline saisonnière (même heure, J-1..J-5), médiane/MAD, seuil robuste appris sur une période propre.

2. Temps total = durée du span incluant les appels enfants :
    - Temps propre = total − durée des enfants directs.
    - Le temps propre montre le travail du service (ou son attente interne : verrou, pool, retries) et évite d'accuser le service aval rapide ou l'appelant dont l'attente vient de l'aval.

3. Un changement antérieur est un candidat par précédence temporelle, pas une preuve : un facteur de confusion (charge, autre changement, fournisseur) peut coïncider.
    - Vérifications : mécanisme plausible, gradient entre versions/instances, logs/metrics internes, test contrôlé (rollback, canary, comparaison de configuration).

4. La vectorielle capte la sémantique mais peut rater un code d'erreur, un ID ou une commande exacts.
    - Architecture hybride : BM25 lexical + vectoriel, fusion des candidats, filtres metadata/ACL, rerank, puis génération avec citations.

5. L'injection indirecte est une instruction malveillante dans un document, un ticket, un log ou une page lue par le modèle :
    - Les paraphrases/encodages contournent les motifs.
    - Barrière prioritaire : architecture sans effet dangereux (outils bornés, pas de secret dans le contexte, validation des sorties, approbation, politique côté code).

6. Sur 200 requêtes, un taux de 1,8 % (environ 4 erreurs) a une incertitude large (quelques points de pourcentage) :
    - Impossible de distinguer finement 1 % de 2 %.
    - Il faut un volume minimal ou une méthode séquentielle, décider d'abord sur les garde-fous clairs (p95, sorties invalides) et laisser un humain pour l'ambigu.

7. Parce que les prompts et seuils sont adaptés à ces exemples : le score devient optimiste.
    - Gardez un jeu `dev`/validation pour régler, un jeu `held-out` non consulté pour la décision, et un jeu `test`/non-régression mis à jour par les incidents et renouvelé pour la fraîcheur.

8. Data drift = changement de distribution des entrées (questions, versions, routes, volume) :
    - Concept drift = changement de la relation entrée → bonne réponse (un runbook obsolète, une nouvelle procédure).
    - Pour un RAG : les questions changent (drift des données) ou la documentation/le comportement métier change sans que les questions changent (drift de concept), rendant les réponses apprises/citées fausses.

9. Burn = 1 % / (1 − 99,9 %) = 1 % / 0,1 % = 10×.
    - La fenêtre longue (1 h) évite de déclencher sur un pic isolé ou une très petite fenêtre bruitée, tandis que la fenêtre courte (5 min) détecte vite un incident aigu
    - On combine les deux et on tient compte du volume.

10. Un embedding est dérivé de données personnelles, potentiellement inversable et permettant des inférences :
    - Il doit être chiffré, isolé par tenant, à accès restreint, avec une durée de rétention définie et une suppression qui couvre index, snapshots et caches.


### Partie 2 : exercices

**2.1 Anomalie et RCA**

1. SLI : p95 de latence `payment` par fenêtre de 5 min :
    - Baseline saisonnière par heure/jour (médiane sur plusieurs jours ou même période)
    - Résidu ou score robuste (médiane/MAD)
    - Seuil appris sur période propre
    - Confirmation sur 2 points ou burn multi-fenêtres
    - Trous signalés et fenêtres incomplètes exclues/marquées
    - Valeurs extrêmes traitées par statistiques robustes et non supprimées sans trace.
    - Un seuil fixe rate les pics prévus ou alerte à chaque campagne.

2. Cause probable : `payment` (temps propre 25 → 340 ms, `pool_wait_ms` 2 → 900, nouveau pool en 2.4.1).
    - `edge` et `checkout` augmentent car ils appellent `payment` (temps propre +60/59 ms contre +351 ms chez `payment`).
    - `ledger` stable (10 → 11 ms) écarte la base.
    - Le pic de charge 9:50 est un facteur de confusion possible (il précède aussi), mais l'incident commence à 10:15 après le déploiement 2.4.1 à 10:12
    - `inventory 1.7.0` à 9:58 est antérieur mais hors du chemin critique `edge→checkout→payment→ledger` et sans preuve d'impact
    - `inventory 1.7.1` à 10:18 est postérieur.
    - Preuves à demander : diff de configuration du pool, logs `pool_wait`, comparaison v2.4.0/v2.4.1, taux d'erreur et volume par instance, confirmation par canary/rollback.

3. Plan : confiner en désactivant la nouvelle configuration pool ou en limitant le trafic vers `payment` :
    - Rollback 2.4.1 vers 2.4.0 (testé, pointeur de version) ou correction ciblée si le diff est clair
    - Vérifier p95, `pool_wait_ms`, erreurs, débit, `ledger` et expérience utilisateur
    - Communiquer aux parties prenantes
    - MTTR cible par exemple 15 min après décision et critère de rollback : p95 > 2× baseline ou erreurs > 1 % pendant 2 fenêtres.
    - Suivi : SLO/burn de `payment`, budget de pool, canary des prochains déploiements, cas de test dans le jeu de non-régression.


**2.2 RAG multi-tenant**

1. Sécurité : (a) fuite inter-tenant via l'index ou une ACL incorrecte, contrôle : filtre ACL à la requête, index/partition par tenant, test d'accès croisé qui échoue
    - (b) injection indirecte dans un ticket `beta`, contrôle : sorties non exécutées, outils sans exfiltration, validation de schéma, approbation
    - Test d'un document piégé qui ne déclenche aucune action.
    - Qualité : (a) réponse non sourcée ou citation invalide, contrôle : validation des IDs, fidélité/ancrage, test de citation
    - (b) mauvaise récupération (filtre tardif) ou refus abusif, contrôle : recall@k par tenant et questions sans réponse.

2. Le top 20 global peut être dominé par des documents `public` ou d'un autre tenant :
    - Après filtrage il ne reste aucun document `beta` pertinent, ou des documents moins pertinents.
    - Il faut filtrer **avant** le classement final : index/partition par tenant ou requête filtrée par ACL au niveau du moteur, puis récupérer top-k par tenant, rerank et vérifier la provenance.
    - Ne jamais élargir l'ACL pour « améliorer le rappel ».

3. Métriques : `recall@k` (le bon document est-il récupéré ?), **précision des citations / ancrage** (les sources citées soutiennent-elles les affirmations ?), taux de refus corrects/question sans réponse, plus exactitude ou qualité métier.
    - Une réponse fluide et une citation présente ne garantissent pas la fidélité : la source peut être hors sujet, ne pas soutenir l'affirmation, ou être périmée
    - Il faut vérifier le lien affirmation → extrait.


**2.3 Canary, SLO et coût**

1. **Rollback** : p95 1 150 ms > 800 × 1,25 = 1 000 ms et sorties invalides 0,6 % > 0,5 % (seuils du module 6) :
    - L'erreur 1,8 % reste sous 2,0 % mais le refus 4 % est sous 5 % et le coût 1,55 €/1k est sous 1,56
    - Les garde-fous latence/validité suffisent à refuser la promotion.
    - Sur 2 000 requêtes et 36 erreurs, l'incertitude à 95 % est d'environ ±0,6 point (fourchette ~1,2–2,4 %) : on ne peut pas affiner, mais on n'a pas besoin d'attendre pour les garde-fous déjà franchis.
    - Métriques manquantes : qualité de triage (précision/rappel des priorités), taux de résolution sans reprise humaine, escalades, temps de résolution, satisfaction, réponses invalides par type.

2. Budget = `(1 − 0,995) × 30 × 24 × 60 = 216 min` (3 h 36).
    - Coût/ticket avec 80 requêtes : stable `80 × 1,20/1000 = 0,096 €`
    - Canary `80 × 1,55/1000 = 0,124 €` (+0,028 €/ticket, ~+29 %).
    - À 50 tickets/jour, surcoût ~1,40 €/jour, très inférieur au coût humain de 12 €/ticket
    - C'est acceptable **si** la qualité est au moins égale.
    - Un taux de reprise humaine de 15 % ajouterait 0,15 × 12 = 1,80 €/ticket, ce qui inverse la conclusion
    - De même, une baisse du taux de résolution ou une augmentation des requêtes par ticket.

3. Niveau 1 : règles/SLO et réponses en cache pour les questions fréquentes :
    - Niveau 2 : modèle local de repli ou résumé extractif avec citations, lecture seule
    - Niveau 3 : file d'attente et humain, message explicite, plafond de débit.
    - Disjoncteur sur erreurs/timeouts fournisseur, budget de retries et jitter
    - Couper d'abord les outils d'écriture/actions de remédiation, puis les résumés non critiques, puis la génération.
    - Tester par panne simulée : aucune action d'outil exécutée, aucun secret dans les logs/sorties, refus et statut corrects, quotas respectés.


### Partie 3 : études de cas

**Cas 1 : AIOps bruyant**

1. **Données/détection** : absence de baseline saisonnière et de qualité (trous, échantillonnage tête à 1 %) → faux positifs week-end/pics et incidents invisibles.
    - **Modèle/LLM** : résumé qui confond corrélation et causalité (timeouts SQL de `checkout` = symptôme, pool `payment` = cause), pas de citations/preuves, pas de version de prompt.
    - **RAG** : runbook obsolète recommandant d'augmenter le pool sans limite → empoisonnement documentaire et risque opérationnel.
    - **Exploitation** : pas de SLO/burn, horizon d'alerte trop court, coût non suivi.
    - **Gouvernance** : pas de propriétaire du budget, pas de registre des versions ni de revue de changement de modèle fournisseur.
    - La fatigue d'alerte fait fermer sans lire, donc les vrais incidents sont ratés
    - Le LLM est nourri de logs symptomatiques et répète l'erreur.

2. **90 jours** : J0–J15 arrêter les actions automatiques, revenir aux règles/SLO et geler le résumé LLM pour les décisions :
    - Instrumenter volume/qualité/coût, échantillonner les erreurs et traces (pas seulement la tête), créer un registre des alertes et un canal de retour.
    - J15–J45 : baseline saisonnière et détection par épisode, burn multi-fenêtres, groupement/déduplication, propriétaires et runbooks
    - Corriger le runbook périmé, retirer/versionner les documents, ajouter tests de non-régression.
    - J45–J90 : RAG avec citations validées, ACL, canary et rollback, SLO de qualité/coût, revue mensuelle des risques, formation.
    - Cibles : précision par épisode > 85 %, alertes actionnables/jour divisées par 5, taux d'alertes fermées sans lecture < 10 %, temps de diagnostic réduit, coût/requête dans le budget, zéro action non autorisée.

3. Dispositif : jeu d'or versionné (incidents passés, cas sans réponse, adversariaux), séparation dev/validation/test, portes bloquantes de sécurité et de citation, seuils par tranche, évaluation en ligne par échantillon et retour des ingénieurs, versionnement du prompt/index/modèle, boucle postmortem → cas de test, journal des décisions et des versions, registre des risques et critères d'arrêt (qualité sous le seuil, coût hors budget, incident de sécurité).


**Cas 2 : Assistant SRE bancaire gouverné**

1. **Architecture et gouvernance** : inventaire du système (finalité : aide au diagnostic, résumé, proposition d'actions :
    - Actions d'écriture interdites au modèle), rôles sponsor/produit/modèle/données/SRE/sécurité/DPO/juridique.
    - Qualification du risque à examiner : données personnelles de tickets → DPIA
    - Décisions impactant l'exploitation et l'infrastructure critique → revue AI Act/DORA/NIS2 avec le juridique
    - Pas de décision automatisée sur des personnes dans ce périmètre.
    - Fournisseurs : DPA, localisation, rétention, usage des données pour l'entraînement, sous-traitants, stratégie de sortie
    - Comparer modèle externe (données sortantes, vérifier minimisation/pseudonymisation et clauses) et modèle local (contrôle, coût GPU, MLOps, sécurité).
    - Ne jamais mettre dans le contexte : secrets, jetons, mots de passe, données de carte, identifiants clients complets, contenu de tickets non nécessaires, données d'autres tenants.
    - Isoler dev/staging/production et les tenants
    - Index chiffrés et accès restreints.

2. **Contrôles** : collecteur avec masquage/DLP, minimisation, ACL à la requête et partition par tenant, index et snapshots protégés :
    - Documents non fiables délimités, aucune instruction exécutée, défense architecturale contre l'injection (pas d'outil d'exfiltration, sorties validées/non exécutées, approbation)
    - Agent en lecture seule, outils validés par schéma et politique côté code (PDP/PEP), identité non humaine à jetons courts, action d'écriture en `dry-run`/diff avec approbation nominative d'un ingénieur, plafonds d'étapes/tokens/coût et kill switch
    - Sorties JSON validées, citations vérifiées, refus si sources insuffisantes
    - Évaluation : recall@k, ancrage, précision des citations, refus corrects, sécurité (injection, accès croisé, secrets), latence/coût, tranches par tenant et type de ticket
    - Portes bloquantes : fuite inter-tenant, secret/PII en sortie, action non autorisée, citation invalide, sortie invalide
    - Revue humaine et jeu d'or renouvelé.

3. **Exploitation** : canary sur un périmètre restreint avec garde-fous (erreurs, sorties invalides, latence, coût, plaintes, refus), décision de promotion/rollback documentée, manifeste de release, snapshots d'index et version de prompt/modèle.
    - Observabilité : traces de récupération/génération, tokens, citations, refus, accès, coût, dérive, SLO de qualité et de disponibilité, burn rate.
    - Incidents : runbook « fuite de données » (isoler le tenant, couper l'index, préserver les preuves, révoquer les jetons, notifier sécurité/DPO/juridique/clients selon le RGPD et le secteur), exercice de crise annuel ou semestriel, postmortem sans blâme.
    - Suppression/rétention : politique par signal, suppression propagée aux index, snapshots, caches, journaux et évaluations
    - Test de bout en bout.
    - Revue périodique des risques et critères de retrait (qualité, coût, risques juridiques, fournisseur, sécurité).
    - Auditabilité : journal immuable des décisions (qui a approuvé, version, preuves, heure), registre des risques, preuves de tests et rapports d'incident
    - Un auditeur doit reconstituer une décision de bout en bout.
<!-- DETAIL:FIN -->
