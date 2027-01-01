# Module 8 — Résilience, incident et conformité

> [← Module 7](08-module-7-deploiement-exploitation.md) · [Index](README.md) · [Module 9 →](10-module-9-securite-trading.md)

## 📖 Leçon du jour

Tu sauras qualifier une défaillance de plateforme de trading, choisir une réponse **bornée** et dérouler une réponse à incident sans aggraver la position. Tu sauras aussi pourquoi un ordre inconnu ne se réémet pas à l'aveugle, comment prouver une réconciliation et constituer un dossier de preuves opposable.

**Durée** : 4 h 30 · **Prérequis** : modules 1 à 7 (cycle d'un ordre, reconnexion FIX, notion de position) · **Atelier associé** : qualifier un incident et conserver les preuves.

## 🏭 L'analogie du prof : l'aéroport après l'orage

Imagine un aéroport touché par un orage. Une **tour de contrôle** (l'incident commander) coordonne, des **techniciens** diagnostiquent, une **voix unique** parle aux compagnies, un **scribe** note chaque décision avec l'heure. Surtout, on ne décolle pas un avion dont on ignore s'il a déjà reçu son autorisation : un pilote qui a perdu la radio et qui redemande un créneau risque d'en obtenir deux.

En trading, l'ordre inconnu est cet avion : **rétablis la vérité avant de reprendre le trafic**.

## 8.1 Taxonomie des défaillances et réponses bornées

Une plateforme de trading échoue rarement d'une seule façon à la fois : une session tombe, le market data saute, une position diverge, un ordre reste sans accusé, le risk devient indisponible. Pour chaque mode de défaillance, il te faut un **détecteur**, un **seuil**, une **action automatique bornée** et une **action humaine**. « Bornée » veut dire limitée en durée, en volume ou en périmètre, réversible ou escaladée.

| Défaillance | Détecteur | Réponse automatique bornée | Décision humaine |
|---|---|---|---|
| Session venue perdue | heartbeat, erreur TCP/TLS, logout | arrêt des envois, session marquée DOWN, reconnexion avec backoff | vérifier séquence, ordres ouverts, réconcilier |
| Gap de market data | saut de séquence, compteur | carnet marqué incomplet, décisions gelées, demande de snapshot | valider le snapshot, reprendre ou réduire le périmètre |
| Accusé perdu / timeout | timer par `ClOrdID` | geler le retry, interroger la venue | réconcilier, annuler ou confirmer |
| Exécution partielle | cumul des fills | mettre à jour position et ordre résiduel | vérifier règle de reliquat, prix, risque |
| Position incohérente | comparaison périodique | kill switch des nouveaux ordres, alerte SEV1 | investiguer, corriger avec trace |
| Saturation de file | profondeur, latence d'attente | backpressure ou drop marqué | réduire le périmètre, augmenter la capacité |
| Panne d'horloge | offset/dérive PTP | mesures marquées invalides, alerte | requalifier les timestamps, vérifier les décisions |
| Risk indisponible | heartbeat/timeout | bloquer les nouveaux ordres ou mode statique borné | décider reprise ou arrêt selon politique |
| Stockage indisponible | erreur d'écriture, espace | buffer borné puis arrêt si plein | basculer, purger, rejouer, préserver les preuves |
| Configuration invalide | validation au démarrage | refus de démarrer | corriger la version, revoir, redéployer |

> ⚠️ **Piège** : un redémarrage automatique en boucle sur une file saturée, une reconnexion qui rejoue des ordres non réconciliés ou une resynchronisation qui écrase le carnet sans snapshot valide transforment une panne en perte financière.

Deux modes méritent une attention particulière. Le **split-brain** survient quand deux instances actives/actives ou une bascule automatique croient toutes deux être leader et envoient des ordres pour le même compte. La parade : élection de leader avec **quorum**, **jeton de fencing (epoch)** refusé par la venue ou le composant d'envoi, vérification d'identité de session. Un basculement sans fencing doit être interdit sur le chemin des ordres. Et si l'état local est inconnu, le redémarrage passe en **mode observation** (lecture seule) : il n'envoie rien jusqu'à validation.

La **dégradation** doit être ordonnée : quels flux continuent, quels symboles sont gelés, quelles stratégies passent en lecture seule, quelles limites sont réduites. Un mode dégradé qui laisse trader sans carnet fiable est plus dangereux que l'arrêt. Définis les critères de retour à la normale et évite le **flapping** par hystérésis, backoff et verrou manuel après N échecs. Chaque transition produit un événement horodaté.

## 8.2 Reconnexion, resynchronisation et idempotence

La reconnexion se joue en **phases contrôlées**, pas en un seul geste :

1. **Détecter** et geler les nouveaux envois de la session concernée.
2. **Authentifier** et établir la session en vérifiant les séquences attendues ; en cas de trou, demander un resend ou décider d'une resynchronisation complète selon la politique.
3. **Réconcilier les ordres** : lister les ordres ouverts et ceux dont l'accusé est inconnu à partir des journaux locaux et des identifiants client, puis interroger la venue (par `ClOrdID`, `OrderID`, statut, exécutions). **Jamais** de réémission d'un ordre inconnu avec un nouvel identifiant.
4. **Reconstruire le carnet** par snapshot puis replay des incréments, vérifier séquence et fraîcheur, et seulement alors réautoriser les décisions.

L'**idempotence** repose sur des identifiants stables et un cache **persistant** : `ClOrdID` généré avant l'envoi et jamais régénéré lors d'un retry, mapping `ClOrdID -> OrderID`, journal d'état par ordre avec transitions, réponse à un doublon traitée comme un accusé de l'ordre existant. Un cache en mémoire perdu au redémarrage ne suffit pas : persiste-le ou utilise l'identifiant côté venue comme source de vérité. Un retry a une politique explicite : nombre maximal, backoff avec **jitter**, fenêtre de validité, et arrêt sur erreur de validation — un rejet métier n'est pas un timeout. Retiens la formule : **timeout ne signifie pas « ordre non envoyé », il signifie « état inconnu »**.

```mermaid
flowchart TD
    A["Ordre sans accusé ou session coupée"] --> B{"Accusé reçu ?"}
    B -->|"Non, timeout"| C["Geler le retry, ne pas réémettre"]
    B -->|"Oui"| D["Appliquer statut et exécutions"]
    C --> E["Interroger la venue par ClOrdID / OrderID"]
    E --> F{"Ordre retrouvé ?"}
    F -->|"Oui, ouvert"| G["Garder le même ClOrdID, réconcilier"]
    F -->|"Oui, exécuté ou rejeté"| D
    F -->|"Non"| H["Attendre la réconciliation ou un snapshot"]
    H --> I{"Preuve d'absence ?"}
    I -->|"Non"| E
    I -->|"Oui, selon la politique"| J["Réémettre avec le même ClOrdID"]
    G --> K["Kill switch si position incohérente"]
    D --> K
    K --> L["Reprise contrôlée après validation"]
```

Pour le market data, la resynchronisation **snapshot + incréments** est stricte : demander un snapshot avec son numéro de séquence, **mettre en tampon** les incréments reçus pendant la récupération, appliquer ceux postérieurs au snapshot, détecter les trous et marquer le carnet invalide jusqu'à complétude. Un snapshot ancien sans tampon perd les mises à jour intermédiaires ; un snapshot récent sans vérification de séquence crée un état incohérent. Sans snapshot : attendre, retenter avec backoff ou arrêter la stratégie.

## 8.3 La boucle de réponse à incident

L'ordre est toujours le même : **détecter, qualifier, contenir, établir la vérité, reprendre de façon contrôlée, préserver les preuves**. La contention vient avant le diagnostic approfondi : on limite l'impact, puis on cherche la cause.

```mermaid
flowchart LR
    D["Détecter"] --> Q["Qualifier"]
    Q --> C["Contenir"]
    C --> V["Établir la vérité"]
    V --> R["Reprendre de façon contrôlée"]
    R --> P["Préserver les preuves"]
    P --> M["Post-mortem"]
    M -.->|"Actions et tests"| D
    V -.->|"Ordre inconnu"| N["Ne pas réémettre"]
    V -.->|"Position divergente"| X["Corriger avec trace"]
```

Le **kill switch** arrête les nouveaux ordres, pas la gestion de l'existant : s'il bloque aussi **annulations**, statuts et **réconciliation**, il transforme une exposition en position non gérable. Il doit être actionnable par une personne autorisée, indépendant de l'application de trading, et testé.

Le **commandement d'incident** attribue des rôles explicites, même en petite équipe :

| Rôle | Mission |
|---|---|
| Commandant d'incident | coordonne, décide, arbitre ; ne diagnostique pas en même temps |
| Officier technique | investigue par composant et propose des actions |
| Responsable communication | prépare les messages vers trading, risk, direction, conformité, venue |
| Scribe | tient la chronologie horodatée des faits, hypothèses, décisions et preuves |

Sur un incident prolongé, prévois la relève et un **journal de passation**. Les communications sont courtes, factuelles et datées : état actuel, impact, actions en cours, prochaine mise à jour. Ne diffuse jamais une hypothèse comme un fait. Sépare la communication interne de la communication réglementaire ou client, qui suit ses propres procédures et délais ; conserve les messages dans le dossier d'incident. Pour tout incident touchant ordres, positions ou données personnelles, vérifie l'obligation et le délai de notification auprès de conformité.

📐 **[Schéma : boucle de réponse, contention et ordre inconnu](diagrams/resilience-incident.svg)**

## 8.4 Réconciliation, preuves et conformité

La **réconciliation** compare quatre sources : journaux locaux d'ordres et de décisions, accusés et exécutions de la venue, positions et soldes du compte, back-office. Les écarts portent sur quantité, prix, statut, frais, horodatage ou identifiant. Chaque écart reçoit un statut (**ouvert, expliqué, corrigé, accepté avec justification**), un propriétaire, une échéance et une preuve. Une correction automatique peut être proposée, mais toute correction de position est validée par un humain autorisé et tracée.

La **complétude** se prouve par un rapprochement exhaustif et un **sign-off** : nombre d'ordres locaux comparés au nombre d'ordres venue, somme des quantités, positions par compte et par instrument, soldes, frais, exécutions orphelines, ordres ouverts, horodatage de clôture et responsable de validation. Un contrôle qui ne compare que les totaux peut masquer deux erreurs qui se compensent : compare aussi les **ensembles d'identifiants** et les **transitions d'état**. Conserve la version de l'algorithme de réconciliation et des règles appliquées.

Une **preuve** est complète, horodatée, intègre et accessible aux seules personnes autorisées. « Intègre » implique un stockage en ajout seul ou avec chaînage de hachages, un contrôle d'accès en lecture, une journalisation des accès et une rétention adaptée. Horodate avec un domaine d'horloge identifié et conserve la synchronisation associée. Sépare journaux d'audit et journaux de debug, et protège les clés de signature ou d'horodatage.

Le **dossier de preuves** d'un audit est structuré par incident ou par période : journaux d'ordres et d'exécutions, messages bruts, journaux de session FIX, configurations versionnées avec hash, versions de code et d'artefacts, journaux d'accès, alertes et acquittements, captures de métriques, chronologie, décisions, communications, réconciliations signées et corrections. Chaque élément indique sa source, son horodatage, son domaine d'horloge, son format, son emplacement et son contrôle d'intégrité (hash, signature, sceau).

> 🏦 **En production** : organise la **chaîne de conservation** — qui a accédé aux preuves, quand, pour quel motif, et comment l'intégrité est vérifiée. Utilise un stockage immuable ou **WORM**, des sauvegardes chiffrées, des clés d'accès séparées et une procédure de **gel (legal hold)** en cas de litige ou d'enquête. Teste périodiquement la restauration et la lisibilité des archives : une rétention de sept ans sur un format illisible ne sert à rien.

Les obligations de **conformité** dépendent de la juridiction, de l'instrument et du statut de l'entité : conservation des ordres et exécutions, meilleure exécution, surveillance des abus de marché, reporting, contrôle des accès, gestion des incidents, continuité, protection des données. Le cours ne remplace pas un avis juridique : transforme les exigences en contrôles techniques testables et documente rétention, procédures de gel et destinataires autorisés. Tout changement de rétention ou de schéma de journal est validé par conformité.

## 8.5 Sévérité, chronologie et post-mortem

La **sévérité** reflète l'impact réel et potentiel : perte financière, exposition non maîtrisée, ordres non réconciliés, données invalides exploitées, indisponibilité d'une venue, atteinte à la sécurité ou à la conformité. Un score est une **aide**, pas une politique : réévalue-le à mesure que l'impact se précise. Une panne peut passer de SEV3 à SEV1 quand tu découvres que des stratégies ont tradé sur un carnet faux. Pour chaque niveau, définis délai, autorité décisionnelle, canal, fréquence de communication, post-mortem et notification.

La **chronologie** minimale d'un incident couvre : détection (heure, source, première alerte), qualification (impact, périmètre, sévérité), confinement (kill switch, gel), diagnostic (hypothèses testées, preuves), correction (changement appliqué, validation), réconciliation (ordres, positions, soldes, sign-off), reprise (critères et heure), clôture (leçons, actions préventives). Note les temps **d'horloge** avec leur domaine et conserve les timestamps bruts des systèmes différents. Chaque décision est attribuée à un acteur et à l'information alors disponible, ce qui distingue l'erreur de jugement du défaut de procédure.

Le **post-mortem** est **sans blâme mais exigeant** sur les faits et les contrôles : que s'est-il passé, pourquoi les contrôles n'ont-ils pas détecté ou contenu plus tôt, quel impact chiffré, quelles hypothèses étaient fausses, quelles actions corrigent la cause ou réduisent l'impact ? Chaque action a un propriétaire, une échéance, un critère de vérification et un suivi. « Faire plus attention » n'est pas une action. Ajoute des tests de non-régression : chaos, reconnexion, alerte injectée, rollback. Sépare la **mitigation** de la **cause racine** : rétablir le service ne termine pas l'incident.

## 8.6 Atelier 8 — qualifier un incident

L'atelier part d'un dictionnaire d'incident et calcule un score de sévérité :

```python
score = 3 if session_down else 0          # session
score += 2 if market_data_gap else 0      # gap de marché
score += 3 if position_mismatch else 0    # position incohérente
score += 2 if orders_unknown > 0 else 0   # ordres inconnus
score += 2 if client_impact else 0        # impact client
severity = "SEV1" if score >= 8 else "SEV2" if score >= 5 else "SEV3"
```

Avec session coupée, gap, position divergente, 3 ordres inconnus et impact client, tu obtiens `score=12` et **SEV1**, puis : kill switch pour les nouveaux ordres, vérification session/séquences/ordres ouverts, snapshot et carnet marqué incomplet, réconciliation positions/ordres/exécutions, journal d'incident horodaté et commandant nommé.

**Extension — risk indisponible.** Ce mode n'est pas un booléen « continuer ». Trois politiques existent : bloquer tous les nouveaux ordres (la plus sûre), utiliser un risk de secours avec des **limites statiques plus basses**, ou continuer avec les limites statiques existantes si elles sont testées et que la politique métier l'autorise. Le choix dépend de l'autorité, de la durée prévue et de la possibilité d'annuler. Dans tous les cas, **annulations, demandes de statut et réconciliation restent possibles**.

| Pondération | Valeur |
|---|---|
| `session_down` | 3 |
| `market_data_gap` | 2 |
| `position_mismatch` | 3 |
| `orders_unknown` | 2 |
| `client_impact` | 2 |
| `risk_unavailable` | 3 |
| `security_suspicion` | 4 |

Les seuils passent à **SEV1 ≥ 10, SEV2 ≥ 6, SEV3 sinon**. Avec les six indicateurs actifs (sans suspicion de sécurité), le score vaut `3+2+3+2+2+3 = 15`, donc SEV1, et `kill_switch=requis`. Les opérations autorisées : annulation, statut d'ordre, réconciliation, lecture marché, plus « aucun nouvel ordre sauf politique de secours bornée » et « flatten contrôlé avec validation humaine ». Journalise le score **avec la version des poids** : changer une pondération change la qualification rétrospective. En cas de `security_suspicion`, isole les identités, préserve les preuves, révoque les secrets et implique l'équipe sécurité avant toute reprise.

> 💡 **Idée clé** : une position divergente ne se corrige jamais par un « ajustement » sans trace. Le score oriente, l'humain valide, la preuve reste.

## 8.7 Cas — position divergente après reconnexion

À **14:02**, une passerelle se reconnecte après une coupure réseau de **45 s**. Elle interroge la venue et retrouve **deux ordres ouverts**, mais sa position locale diffère de **200 unités** de la position venue. L'opérateur active le kill switch pour les **nouveaux ordres** tout en laissant annulations et interrogations. L'équipe gèle les stratégies concernées, compare journaux locaux et exécutions de la venue, et identifie une **exécution partielle** reçue pendant la coupure et non appliquée localement. Elle corrige la position dans le système de référence après validation du risk, annule l'ordre résiduel si la stratégie n'est plus valide, met à jour le carnet depuis un snapshot, puis **signe la réconciliation**.

Les preuves conservées : messages bruts de session, journaux locaux, captures des ordres, exécutions, positions avant/après, alertes, chronologie, décisions et hash de configuration.

Les erreurs à éviter : réémettre l'ordre inconnu avec un nouvel identifiant, reprendre avant validation du carnet, corriger la position sans journal, croire que le kill switch bloque les annulations. Un écart d'**une seule action** peut révéler un bug d'exécutions partielles, un doublon, un problème de fraîcheur de carnet ou un mapping d'instrument erroné : documente-le, corrige-le et ajoute un contrôle de non-régression.

## 8.8 Lecture pas à pas et dépannage

| Étape | Ce qu'elle fait | Indicateur attendu | Piège |
|---|---|---|---|
| Qualification | Évalue impact, actifs touchés, propagation | `score=12 severite=SEV1` | La sévérité est une aide : un humain la confirme |
| Contention | Kill switch, suspension des nouveaux ordres | Nouveaux ordres bloqués, existant protégé | Laisser passer amendements ou annulations non prévus |
| Vérification de session | Séquences, état de connexion, messages en attente | Session qualifiée, gap ou rejeu identifié | Se reconnecter sans gérer séquences et ordres ouverts |
| Snapshot et réconciliation | Compare ordres/positions/exécutions avec la venue | Écarts listés et expliqués | Corriger une position sans preuve ni journal |
| Journal d'incident | Horodate détections, décisions, commandes, communications | Chronologie unique et lisible | Fuseaux ou horloges non synchronisées |
| Risk indisponible | Vérifie si le risque peut autoriser ou bloquer | Fail-closed, limites réduites ou arrêt | Continuer en contournant le risk |
| Position divergente | Compare position attendue et position venue | Écart identifié, ordre inconnu traité sans réémission aveugle | Réémettre l'ordre ou « corriger » sans preuve |
| Clôture | Retour dans le SLO et réconciliation complète | Décision de reprise tracée | Déclarer la fin dès que le prix revient |

**Dépannage**

- **Reconnexion qui crée des doublons** : identifiants non stables, cache d'idempotence absent ou réconciliation incomplète.
- **Gap non récupéré** : snapshot indisponible, séquence initiale incorrecte ou file saturée.
- **Preuves incomplètes** : logs asynchrones perdus, horodatage incohérent, rétention trop courte.

## 🧠 Vérifie ta compréhension

1. Que signifie une réponse « bornée » à une défaillance ?

<details><summary>Voir la réponse</summary>

Une action automatique bornée a une limite de durée, de volume ou de périmètre, et elle est réversible ou escaladée : reconnexion avec backoff, arrêt des envois limité à une session. Elle évite qu'un automatisme transforme une panne en perte financière.

</details>

2. Pourquoi un ordre inconnu ne doit-il jamais être réémis avec un nouveau `ClOrdID` ?

<details><summary>Voir la réponse</summary>

Parce que son état final (accepté, rejeté, exécuté) n'est pas confirmé : le réémettre avec un nouvel identifiant peut créer un doublon et doubler la position. Il faut interroger la venue par `ClOrdID` ou `OrderID`, attendre la réconciliation, et ne réémettre qu'avec le même identifiant si la politique l'autorise.

</details>

3. Que compare une réconciliation et comment prouves-tu sa complétude ?

<details><summary>Voir la réponse</summary>

Elle compare quatre sources : journaux locaux, accusés et exécutions de la venue, positions et soldes, back-office. La complétude se prouve par un rapprochement exhaustif et un sign-off : nombres d'ordres, quantités, positions par compte et instrument, soldes, frais, exécutions orphelines, ordres ouverts, horodatage et responsable. Compare aussi les ensembles d'identifiants et les transitions d'état, car des totaux égaux peuvent masquer deux erreurs qui se compensent.

</details>

4. Quelles preuves conserver pour un audit et comment garantir leur intégrité ?

<details><summary>Voir la réponse</summary>

Journaux d'ordres et d'exécutions, messages bruts, journaux de session FIX, configurations versionnées avec hash, versions de code et d'artefacts, journaux d'accès, alertes, métriques, chronologie, décisions, communications, réconciliations signées et corrections. Chaque élément indique source, horodatage, domaine d'horloge, format, emplacement et contrôle d'intégrité. L'intégrité repose sur l'ajout seul ou WORM, un chaînage de hachages, un contrôle d'accès et une chaîne de conservation documentée.

</details>

5. Pourquoi le kill switch ne doit-il pas bloquer les annulations ?

<details><summary>Voir la réponse</summary>

Parce qu'un kill switch qui bloque aussi annulations, statuts et réconciliation laisse l'exposition sans moyen de la réduire. Il arrête les nouveaux ordres tout en laissant gérer l'existant.

</details>

6. Pourquoi séparer la mitigation de la cause racine ?

<details><summary>Voir la réponse</summary>

La mitigation rétablit le service et limite l'impact immédiat, par exemple un kill switch ou un snapshot. La cause racine explique pourquoi le contrôle a échoué et exige un diagnostic, des preuves et des actions correctives. Confondre les deux pousse à clôturer l'incident dès que le prix revient, sans réconciliation ni correction durable.

</details>

## ✅ Synthèse

- Chaque défaillance a un détecteur, un seuil, une réponse automatique **bornée** et une décision humaine ; le **split-brain** se prévient par quorum et jeton de fencing (epoch).
- Un timeout signifie « état inconnu » : on interroge, on ne réémet pas à l'aveugle ; l'idempotence tient au `ClOrdID` stable et à un cache persistant.
- Le market data se resynchronise par snapshot et tampon des incréments ; un carnet incomplet gèle les décisions.
- La boucle d'incident : détecter, qualifier, contenir, établir la vérité, reprendre, préserver les preuves.
- Le kill switch arrête les nouveaux ordres mais laisse passer annulations, statuts et réconciliation.
- Quatre sources à réconcilier, un statut par écart, un sign-off humain et des preuves WORM à chaîne de conservation documentée.
- À l'atelier, `score=12` donne SEV1 ; l'extension risk indisponible donne `score=15` ; le cas de 14:02 révèle une exécution partielle non appliquée.

> [← Module 7](08-module-7-deploiement-exploitation.md) · [Index](README.md) · [Module 9 →](10-module-9-securite-trading.md)
