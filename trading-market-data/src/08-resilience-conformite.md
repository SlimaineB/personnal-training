# Module 8 : Résilience, incident et conformité

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir** : Chaque défaillance a un détecteur, une réponse automatique bornée et une décision humaine ; le split-brain se prévient par quorum et fencing. Un timeout est un état inconnu : on interroge et on réconcilie, on ne réémet jamais à l'aveugle. La réconciliation compare journaux, venue, positions et compensation, et toute correction financière est validée et tracée. Les preuves se conservent en ajout seul avec chaîne de conservation ; l'incident se pilote avec un commandant, une chronologie, une sévérité réévaluée et un post-mortem avec actions vérifiables.

## 3. La construction mentale

![Résilience, incident et conformité](assets/diagrams/resilience-incident.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **8.1 Taxonomie des défaillances et réponses bornées**
- **8.2 Reconnexion, resynchronisation et ordre inconnu**
- **8.3 Réconciliation et preuves exploitables**
- **8.4 Commandement d'incident, sévérité et post-mortem**
- **8.5 Exemple chiffré et pièges**
- **Pièges fréquents de la résilience**

## 4. Le mécanisme réel

### 8.1 Taxonomie des défaillances et réponses bornées

Une plateforme de trading échoue rarement d'une seule façon à la fois. Une session tombe, un flux de market data saute, une position diverge, un ordre reste sans réponse, le composant de risque devient indisponible. La **résilience** consiste à détecter, contenir et récupérer sans créer de risque supplémentaire ; elle n'est pas l'absence de panne, mais l'absence d'aggravation. Un redémarrage automatique qui renvoie des ordres non réconciliés transforme une panne technique en perte financière.

Le vocabulaire de la réponse tient en quelques termes. Un **mode de défaillance** est une façon dont un composant peut échouer ; il doit avoir un détecteur, un seuil, une action automatique et une action humaine. Le **MTTD** (Mean Time To Detect) mesure le délai moyen de détection : un incident non détecté peut envoyer des ordres pendant des minutes. La **contenance** regroupe les actions immédiates qui limitent l'impact (kill switch, isolement d'une session, gel d'une stratégie). Une réponse est dite **bornée** quand elle a une limite de durée, de volume ou de périmètre et qu'elle est réversible ou escaladée : un redémarrage en boucle sur une file saturée ou une resynchronisation qui écrase le carnet sans snapshot valide ne sont pas des réponses bornées.

| Défaillance | Détecteur | Réponse automatique bornée | Décision humaine |
| --- | --- | --- | --- |
| Session venue perdue | heartbeat, erreur TCP/TLS, logout | arrêt des envois, session marquée DOWN, reconnexion avec backoff | vérifier séquence, ordres ouverts, réconcilier |
| Gap de market data | saut de séquence, compteur | carnet marqué incomplet, décisions gelées, demande de snapshot | valider le snapshot, reprendre ou réduire |
| Accusé perdu / timeout | timer par `ClOrdID` | gel du retry, interrogation de la venue | réconcilier, confirmer ou annuler |
| Exécution partielle | cumul des fills | mise à jour position et reliquat | vérifier prix, quantité, risque |
| Position incohérente | comparaison périodique | kill switch nouveaux ordres, alerte SEV1 | investiguer, corriger avec trace |
| Saturation de file | profondeur, latence d'attente | backpressure ou drop marqué | réduire le périmètre, augmenter la capacité |
| Panne d'horloge | offset/dérive PTP | mesures marquées invalides, alerte | requalifier les timestamps, vérifier les décisions |
| Risk indisponible | heartbeat, timeout | blocage des nouveaux ordres | décider reprise ou arrêt selon la politique |
| Stockage indisponible | erreur d'écriture, espace | buffer borné puis arrêt si plein | basculer, purger, rejouer, préserver les preuves |
| Configuration invalide | validation au démarrage | refus de démarrer | corriger la version, revoir, redéployer |

Le **split-brain** est un mode de défaillance spécifique aux architectures actives/actives ou aux bascules automatiques : deux instances se croient leaders et envoient des ordres pour le même compte. On s'en protège par une élection de leader avec quorum, un **jeton de fencing** (un numéro d'époque refusé par la venue ou le composant d'envoi s'il est périmé) et une vérification d'identité de session. Un basculement sans fencing doit être interdit sur le chemin des ordres. De même, un redémarrage automatique doit être conditionné à l'état de réconciliation : si l'état local est inconnu, le redémarrage passe en mode observation (lecture seule) et n'envoie rien jusqu'à validation.

La **dégradation** doit être ordonnée et documentée : quels flux continuent, quels symboles sont gelés, quelles stratégies passent en lecture seule, quelles limites sont réduites. Un mode dégradé qui laisse une stratégie trader sans carnet fiable est plus dangereux que l'arrêt. Définissez les transitions et les critères de retour à la normale, et évitez les bascules répétées (*flapping*) par hystérésis, backoff et verrou manuel après N échecs. Chaque transition produit un événement horodaté et une alerte, même si l'état revient à la normale.

### 8.2 Reconnexion, resynchronisation et ordre inconnu

La **reconnexion** se déroule en phases contrôlées. D'abord **détecter** la perte et geler les nouveaux envois pour la session concernée. Ensuite **authentifier** et rétablir la session en vérifiant les séquences attendues ; en cas de trou, demander un *resend* ou décider d'une resynchronisation complète selon la politique. Puis **réconcilier les ordres** : lister les ordres ouverts et ceux dont l'accusé est inconnu à partir des journaux locaux et des identifiants client, interroger la venue (statut par `ClOrdID`, `OrderID`, exécutions), et ne jamais réémettre un ordre inconnu sous un nouvel identifiant. Enfin **reconstruire le carnet** par snapshot suivi du replay des incréments, vérifier séquence et fraîcheur, et seulement alors réautoriser les décisions.

L'**ordre inconnu** est le cas critique : son état final (accepté, rejeté, exécuté) n'est pas confirmé. Un *timeout* ne signifie pas « ordre non envoyé », il signifie « état inconnu ». La règle est absolue : ne pas réémettre à l'aveugle, mais interroger la venue et attendre la réconciliation. Un ordre renvoyé avec un nouveau `ClOrdID` peut doubler la position. L'**idempotence** repose sur des identifiants stables et un cache persistant : `ClOrdID` généré avant l'envoi et jamais régénéré lors d'un retry, mapping `ClOrdID -> OrderID`, journal d'état par ordre avec ses transitions, et réponse à un doublon comme un accusé de l'ordre existant. Un cache uniquement en mémoire disparaît au redémarrage : persistez-le ou prenez l'identifiant de la venue comme source de vérité.

Un retry doit avoir une politique explicite : nombre maximal, backoff avec *jitter*, fenêtre de validité, et arrêt sur erreur de validation, un rejet métier n'est pas un timeout. Pour les flux de market data, la **resynchronisation** gère la combinaison snapshot + incréments : demander un snapshot avec son numéro de séquence, mettre en tampon les incréments reçus pendant la récupération, appliquer ceux postérieurs au snapshot, détecter les trous et marquer le carnet invalide jusqu'à complétude. Un snapshot ancien appliqué sans tampon perd les mises à jour intermédiaires ; un snapshot récent appliqué sans contrôle de séquence peut créer un état incohérent. Si le snapshot est indisponible, choisissez explicitement entre attendre avec backoff ou arrêter la stratégie : ne continuez jamais sur un carnet marqué incomplet.

### 8.3 Réconciliation et preuves exploitables

La **réconciliation** compare au moins quatre sources : les journaux locaux d'ordres et de décisions, les accusés et exécutions de la venue, les positions et soldes du compte, et les enregistrements de compensation ou de back-office. Elle tourne au démarrage, après chaque reconnexion et à cadence régulière. Les écarts peuvent porter sur une quantité, un prix, un statut, des frais, un horodatage ou un identifiant ; chacun reçoit un statut (ouvert, expliqué, corrigé, accepté avec justification), un propriétaire, une échéance et une preuve. Une réconciliation automatique peut proposer une correction, mais une correction de position financière est validée par un humain autorisé et tracée. Un contrôle de complétude qui ne compare que les totaux peut masquer deux erreurs qui se compensent : comparez aussi les ensembles d'identifiants et les transitions d'état.

Les **preuves** d'audit doivent être complètes, horodatées avec un domaine d'horloge identifié, intègres et accessibles aux personnes autorisées. « Intègre » implique un stockage en ajout seul ou avec chaînage de hachages, un contrôle d'accès en lecture, une journalisation des accès et une rétention adaptée. Séparez les journaux d'audit des journaux de debug et protégez les clés de signature ou d'horodatage. Un log applicatif reconstruit après incident, ou stocké dans un système où un opérateur peut modifier sans trace, n'est pas une preuve fiable. Pour un audit, préparez un **dossier** structuré par incident ou période : journaux d'ordres et d'exécutions, messages bruts, journaux de session FIX, configurations versionnées avec hash, versions de code, journaux d'accès, alertes, métriques, chronologie, décisions, communications, réconciliations signées.

La **chaîne de conservation** documente qui a accédé aux preuves, quand, pour quel motif, et comment l'intégrité est vérifiée. On utilise un stockage immuable ou **WORM** (*Write Once Read Many*, support non réinscriptible), des sauvegardes chiffrées, des clés d'accès séparées et une procédure de **gel** (*legal hold*) en cas de litige ou d'enquête. Testez périodiquement la restauration des journaux et la lisibilité des archives : une rétention de sept ans sur un format illisible ou sans schéma est inutile. La **conformité** varie selon la juridiction, l'instrument et le statut de l'entité : conservation des ordres et exécutions, meilleure exécution, surveillance des abus de marché, reporting, contrôle des accès, gestion des incidents, continuité. Transformez chaque exigence en contrôle technique testable et documentez durées de rétention, règles de purge et destinataires autorisés. Un changement de rétention ou de schéma de journal se valide avec la conformité avant déploiement.

### 8.4 Commandement d'incident, sévérité et post-mortem

Un incident de trading se pilote avec des rôles explicites, même en petite équipe. Le **commandant d'incident** coordonne, décide et arbitre ; il ne fait pas le diagnostic technique en parallèle. L'**officier technique** (ou les experts par composant) investigue et propose des actions. Le **responsable communication** prépare les messages vers le trading, le risque, la direction, la conformité et éventuellement la venue. Le **scribe** tient une chronologie horodatée des faits, hypothèses, décisions, actions et preuves. En incident prolongé, prévoyez une relève et un journal de passation. L'objectif n'est pas la bureaucratie : c'est d'éviter les décisions contradictoires et les actions non tracées.

Les communications sont courtes, factuelles et datées : état actuel, impact connu ou estimé, actions en cours, prochaine mise à jour, demande éventuelle. Ne présentez jamais une hypothèse non vérifiée comme un fait, et distinguez la communication interne de la communication réglementaire ou client, qui suit ses propres procédures et délais. Conservez les messages dans le dossier d'incident, car ils font partie des preuves. Pour tout incident touchant ordres, positions ou données personnelles, vérifiez auprès de la conformité l'obligation de notification et le délai applicable.

La **sévérité** reflète l'impact réel et potentiel : perte financière, exposition non maîtrisée, ordres non réconciliés, données de marché invalides exploitées, indisponibilité d'une venue, atteinte à la sécurité ou à la conformité. Un score automatique comme celui de l'atelier est une aide, pas un jugement : une même panne peut passer de SEV3 à SEV1 quand on découvre que des stratégies ont tradé sur un carnet faux. Pour chaque niveau, définissez délai de prise en charge, autorité décisionnelle, canal, fréquence de communication, obligation de post-mortem et de notification.

La **chronologie** d'incident inclut au minimum : détection (heure, source, première alerte), qualification (impact, périmètre, sévérité), confinement (kill switch, gel), diagnostic (hypothèses, preuves), correction (changement, validation), réconciliation (ordres, positions, soldes, sign-off), reprise (critères, heure) et clôture (leçons, actions). Notez les temps d'horloge et leur domaine, conservez les timestamps bruts, et attribuez chaque décision à un acteur avec l'information dont il disposait : cela distingue une erreur de jugement d'un défaut de procédure ou de donnée. Le **post-mortem** est sans blâme mais exigeant sur les faits : que s'est-il passé, pourquoi les contrôles n'ont-ils pas détecté ou contenu plus tôt, quel a été l'impact chiffré, quelles hypothèses étaient fausses, quelles actions corrigent la cause et lesquelles améliorent détection ou impact. Chaque action a un propriétaire, une échéance, un critère de vérification et un suivi ; « faire plus attention » n'est pas une action. Ajoutez des tests de non-régression : scénario de chaos, test de reconnexion, alerte injectée, exercice de rollback.

### 8.5 Exemple chiffré et pièges

Prenons un incident concret. À 09:31:12, la séquence du flux d'un symbole passe de 4 812 à 4 815 : trois messages manquent. Le détecteur marque le carnet incomplet et gèle les décisions pour ce symbole en 40 ms (MTTD local). Un snapshot est demandé ; il arrive à 09:31:12,480 avec la séquence 4 820. Les incréments reçus pendant l'attente (4 815 à 4 820) sont tamponnés puis appliqués après le snapshot. À 09:31:12,512 le carnet est cohérent et frais, la reprise est autorisée. Impact : aucune décision sur 0,5 s pour un symbole, zéro ordre émis sur un état incomplet. Contre-exemple : si le système avait continué à trader pendant 500 ms à 10 ordres/s sur un carnet faux, il aurait pu envoyer 5 ordres sur des prix erronés, chacun ensuite à réconcilier et potentiellement à corriger.

Autre exemple, un **écart de position** : journal local +200 actions, venue +100. On gèle les nouveaux ordres, on compare les ensembles d'identifiants d'exécution, on trouve un doublon local sur un `exec_id` et on le déduplique. La position corrigée est validée par un humain autorisé, l'écart documenté (statut « corrigé », cause, preuve), puis la reprise se fait avec des limites réduites ; sans explication, elle attendrait l'analyse complète.

### Pièges fréquents de la résilience

- **Redémarrer automatiquement et renvoyer les ordres en attente** sans réconciliation : doublons et positions fantômes.
- **Réémettre un ordre inconnu avec un nouveau `ClOrdID`**, ou considérer un timeout comme un échec définitif.
- **Continuer à trader sur un carnet marqué incomplet** ou appliquer un snapshot sans tamponner les incréments.
- **Écraser des journaux pour « repartir propre »**, ou stocker les preuves dans un système modifiable sans trace.
- **Basculer automatiquement sans fencing** : split-brain et double envoi sur le même compte.
- **Déclarer l'incident terminé dès que le prix revient**, sans réconciliation ni sign-off.

## 5. L'application

**Objectifs du chapitre**

- Identifier les modes de défaillance d'une plateforme de trading et les réponses associées.
- Organiser la détection, la décision, la communication et la réconciliation d'un incident.
- Produire des preuves exploitables pour l'audit et la conformité.
- Réaliser l'atelier : qualifier un incident et choisir les actions immédiates.

**Mise en pratique guidée**

- **8.2 Atelier : Qualifier un incident** — calculer une sévérité, choisir les actions immédiates et lister les preuves à conserver.
  - Étapes : Extension de l'atelier : risk indisponible et actions autorisées · Cas d'incident : position divergente après reconnexion

## 6. La vérification

1. Quels modes de défaillance devez-vous détecter en priorité ?
2. Pourquoi un redémarrage automatique peut-il aggraver un incident ?
3. Que compare une réconciliation ?
4. Quelles preuves conserver pour un audit ?
5. Pourquoi séparer mitigation et cause racine ?

> **À retenir**
> La résilience est une **chaîne de détection, contention, récupération et preuve**. Le kill switch, la réconciliation et la traçabilité sont des contrôles de sécurité ; un incident sans preuves est un incident non maîtrisé.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Identifier les modes de défaillance d'une plateforme de trading et les réponses associées.
> - Organiser la détection, la décision, la communication et la réconciliation d'un incident.
> - Produire des preuves exploitables pour l'audit et la conformité.
> - Réaliser l'atelier : qualifier un incident et choisir les actions immédiates.

**Durée** : 4 h 30 · **Prérequis** : modules 1 à 7 · **Atelier associé** : incident et preuves.

## 8.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 7, connaître le cycle d'un ordre, la reconnexion FIX et la notion de position ; les modes de défaillance et preuves d'audit sont définis ci-dessous.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Mode de défaillance | Façon dont un composant peut échouer (session, gap, timeout, stockage, horloge) | Chaque mode doit avoir un détecteur, une réponse bornée et un responsable |
| Détection / MTTD | Alerte ou contrôle qui révèle l'anomalie / temps moyen pour la voir | Un incident non détecté peut envoyer des ordres pendant des minutes |
| Contention / confinement | Actions immédiates qui limitent l'impact (kill switch, isolement) | Empêche qu'un incident local devienne une perte de capital |
| Reconnexion | Rétablissement d'une session en récupérant séquences, ordres et exécutions | Renvoyer un ordre inconnu pendant la reconnexion crée un doublon |
| Ordre inconnu | Ordre dont l'état final (accepté, rejeté, exécuté) n'est pas confirmé | Décision critique : ne jamais réémettre sans preuve |
| Réconciliation | Comparaison ordres/positions/exécutions internes avec la venue | Restaure une vérité partagée avant de reprendre le trading |
| Preuve / audit trail | Trace horodatée et intacte des décisions, messages et états | Exigée par les régulateurs et nécessaire à l'enquête |
| Chaîne de conservation | Suite documentée des détenteurs et traitements d'une preuve | Prouve qu'un enregistrement n'a pas été modifié après l'incident |
| WORM / rétention | Support non réinscriptible / durée de conservation obligatoire | Protège les journaux contre l'altération et la suppression prématurée |
| Sévérité (SEV1...) | Niveau d'impact et d'urgence d'un incident | Déclenche les bons moyens, l'escalade et le rythme de communication |
| Incident commander | Personne qui coordonne la réponse et les décisions | Évite les actions contradictoires entre trading, tech et conformité |
| RTO / RPO | Temps de reprise cible / perte de données acceptable | Cadre les choix de redondance et la reprise après sinistre |
| Post-mortem | Analyse sans blâme des causes et actions correctives | Transforme l'incident en amélioration mesurable |

### Schéma : boucle de réponse et ordre inconnu

```text
détection (Alerte/SLI, écart de position, coupure)
   -> qualifier : impact, sévérité, actifs concernés
   -> contenir : kill switch, nouveaux ordres suspendus, session isolée
   -> établir la vérité : interrogent venue, snapshot, réconciliation
         |
         +-- ordre inconnu : NE PAS réémettre
         |      -> requête d'état / reconnexion / attendre la réconciliation
         +-- position divergente : investiguer, corriger avec preuve
   -> reprendre de façon contrôlée (limites réduites, surveillance rapprochée)
   -> preuves conservées -> post-mortem -> actions
```

> **En production / hedge fund** : Le kill switch est actionnable par une personne autorisée, indépendamment de l'application de trading, et testé. Les incidents sont horodatés dans une chronologie commune avec les décisions et les communications au desk, au risque et à la conformité. Les journaux d'audit sont chiffrés, à accès restreint et à rétention conforme ; une position divergente ne se corrige pas par un « ajustement » sans trace.
>
> **Erreur de débutant** : Redémarrer automatiquement et renvoyer les ordres en attente, écraser des logs pour « repartir propre », ou déclarer l'incident terminé dès que le prix revient sans réconcilier les exécutions. Un ordre inconnu renvoyé avec un nouveau `ClOrdID` peut doubler la position.
>
> **À savoir expliquer** : Comment qualifier un mode de défaillance et choisir une réponse bornée, pourquoi un ordre inconnu ne doit jamais être réémis à l'aveugle, ce que contient une réconciliation et comment on préserve une chaîne de preuves. Expliquez aussi le rôle de l'incident commander, de la sévérité et du post-mortem.

Les défaillances d'une plateforme de trading sont rarement isolées : une session tombe, un flux de market data saute, une position diverge, un ordre reste inconnu, un composant de risque devient indisponible. La **résilience** consiste à détecter, contenir et récupérer sans créer de risque supplémentaire. Un redémarrage automatique qui renvoie des ordres non réconciliés peut aggraver l'incident.

Les **modes de défaillance** fréquents : perte de connexion venue, gap de market data, ordre en timeout, accusé perdu, exécution partielle, position incohérente, saturation de file, panne d'horloge, indisponibilité du risk, erreur de configuration, défaillance du stockage. Chaque mode doit avoir un détecteur, un seuil, une action automatique bornée et une action humaine.

La **reconnexion** doit gérer les séquences, les messages manqués, les ordres ouverts et les exécutions. Ne renvoyez pas aveuglément un ordre dont l'accusé est inconnu : utilisez l'identifiant client, interrogez la venue ou attendez la réconciliation. Un **kill switch** peut être nécessaire pour arrêter les nouveaux ordres pendant l'investigation.

La **réconciliation** compare positions, ordres, exécutions, soldes et journaux. Les écarts doivent être expliqués et corrigés avec une trace. Un écart non résolu est un risque financier et réglementaire. Conservez les messages bruts, les décisions de contrôle, les horodatages et les versions de configuration.

La **conformité** varie selon la juridiction et l'activité : journal des ordres, meilleure exécution, rétention, reporting, contrôle des accès, séparation des duties, gestion des incidents, horodatage. Les preuves doivent être **complètes, horodatées, intégres et accessibles** aux personnes autorisées. Un log qui peut être modifié sans trace n'est pas une preuve fiable.

### Taxonomie des défaillances et réponses bornées

Une réponse résiliente associe à chaque défaillance un détecteur, un seuil, une action automatique **bornée**, une action humaine et une preuve. « Bornée » signifie que l'action a une limite de durée, de volume ou de périmètre, et qu'elle est réversible ou escaladée. Un redémarrage automatique en boucle sur une file saturée, une reconnexion qui rejoue des ordres non réconciliés ou une resynchronisation qui écrase le carnet sans snapshot valide transforment une panne en perte financière.

| Défaillance | Détecteur | Réponse automatique bornée | Décision humaine |
|---|---|---|---|
| Session venue perdue | heartbeat, erreur TCP/TLS, logout | arrêt des envois, marquage session DOWN, reconnexion avec backoff | vérifier séquence, ordres ouverts, réconcilier |
| Gap de market data | saut de séquence, compteur | marquer carnet incomplet, geler décisions, demander snapshot | valider snapshot, reprendre ou réduire périmètre |
| Accusé perdu / timeout | timer par `ClOrdID` | geler le retry, interroger la venue | réconcilier, annuler ou confirmer |
| Exécution partielle | cumul des fills | mettre à jour position et ordre résiduel | vérifier règle de reliquat, prix, risque |
| Position incohérente | comparaison périodique | kill switch nouveaux ordres, alerte SEV1 | investiguer, corriger avec trace |
| Saturation de file | profondeur, latence d'attente | backpressure ou drop marqué | réduire périmètre, augmenter capacité |
| Panne d'horloge | offset/dérive PTP | marquer mesures invalides, alerte | requalifier les timestamps, vérifier les décisions |
| Risk indisponible | heartbeat/timeout | bloquer les nouveaux ordres ou mode statique borné | décider reprise ou arrêt selon politique |
| Stockage indisponible | erreur d'écriture, espace | buffer borné puis arrêt si plein | basculer, purger, rejouer, préserver les preuves |
| Configuration invalide | validation au démarrage | refus de démarrer | corriger version, revoir, redéployer |

Le **split-brain** est un mode de défaillance spécifique aux systèmes actifs/actifs ou aux bascules automatiques : deux instances croient être leaders et envoient des ordres pour le même compte. Protégez-vous par un mécanisme de leader élection avec quorum, un jeton de fencing (epoch) refusé par la venue ou par le composant d'envoi, et une vérification d'identité de session. Un basculement sans fencing doit être interdit sur le chemin des ordres. De même, un redémarrage automatique doit être conditionné à l'état de réconciliation : si l'état local est inconnu, le redémarrage passe en mode observation (lecture seule) et n'envoie rien jusqu'à validation.

La **dégradation** doit être ordonnée et documentée : quels flux continuent, quels symboles sont gelés, quelles stratégies passent en lecture seule, quelles limites sont réduites. Un mode dégradé qui laisse une stratégie trader sans carnet fiable est plus dangereux que l'arrêt. Définissez les transitions et les critères de retour à la normale ; évitez les bascules automatiques répétées (flapping) avec hystérésis, backoff et verrou manuel après N échecs. Chaque transition produit un événement horodaté et une alerte, même si l'état revient à la normale.

### Reconnexion, resynchronisation et idempotence

La reconnexion se déroule en phases contrôlées. D'abord **détecter** et geler les nouveaux envois pour la session concernée. Ensuite **authentifier** et établir la session en vérifiant les séquences attendues ; en cas de trou, demander un resend ou décider d'une resynchronisation complète selon la politique. Puis **réconcilier les ordres** : lister les ordres ouverts et les ordres dont l'accusé est inconnu à partir des journaux locaux et des identifiants client ; interroger la venue (ordre par `ClOrdID`, `OrderID`, statut, exécutions) ; ne jamais réémettre un ordre inconnu avec un nouvel identifiant. Enfin **reconstruire le carnet** par snapshot puis replay des incréments, vérifier la séquence et la fraîcheur, et seulement alors réautoriser les décisions.

L'**idempotence** repose sur des identifiants stables et un cache persistant : `ClOrdID` généré avant l'envoi, jamais régénéré lors d'un retry ; mapping `ClOrdID -> OrderID` ; journal d'état par ordre avec transitions ; réponse à un doublon comme un accusé de l'ordre existant. Un cache en mémoire perdu au redémarrage ne suffit pas : persistez-le ou utilisez l'identifiant côté venue comme source de vérité. Un retry doit avoir une politique explicite : nombre maximal, backoff avec jitter, fenêtre de validité, et arrêt sur erreur de validation (un rejet métier n'est pas un timeout). Les timeouts ne signifient pas « ordre non envoyé » ; ils signifient « état inconnu » et déclenchent une interrogation, pas une réémission aveugle.

Pour les flux de market data, la resynchronisation par snapshot doit gérer le **snapshot + incréments** : demander un snapshot avec numéro de séquence, mettre en tampon les incréments reçus pendant la récupération, appliquer les incréments postérieurs au snapshot, détecter les trous et marquer le carnet invalide jusqu'à complétude. Un snapshot ancien appliqué sans tampon perd les mises à jour intermédiaires. Un snapshot nouveau appliqué sans vérifier la séquence peut créer un état incohérent avec les messages déjà appliqués. Documentez le comportement en cas de snapshot indisponible : attendre, retenter avec backoff, ou arrêter la stratégie ; ne jamais continuer sur un carnet marqué incomplet.

### Réconciliation, preuves et conformité

La réconciliation compare au moins quatre sources : les journaux locaux d'ordres et de décisions, les accusés et exécutions de la venue, les positions et soldes du compte, et les enregistrements de compensation ou de back-office. Les écarts peuvent être de quantité, de prix, de statut, de frais, d'horodatage ou d'identifiant. Chaque écart doit avoir un statut (ouvert, expliqué, corrigé, accepté avec justification), un propriétaire, une échéance et une preuve. Une réconciliation automatique peut proposer une correction, mais une correction de position financière doit être validée par un humain autorisé et tracée.

Les **preuves** doivent être complètes, horodatées, intègres et accessibles aux personnes autorisées. « Intègres » implique un stockage en ajout seul ou avec chaînage de hachages, un contrôle d'accès en lecture, une journalisation des accès et une rétention adaptée. Horodatez avec un domaine d'horloge identifié et conservez la synchronisation associée. Un log applicatif reconstruit après incident ou stocké dans un système où un opérateur peut modifier sans trace n'est pas une preuve fiable. Séparez les journaux d'audit des journaux de debug, et protégez les clés de signature ou d'horodatage.

Les obligations de **conformité** dépendent de la juridiction, de l'instrument et du statut de l'entité : conservation des ordres et exécutions, meilleure exécution, surveillance des abus de marché, reporting transactionnel, contrôle des accès, gestion des incidents, continuité, protection des données. Le cours ne remplace pas un avis juridique : identifiez les exigences applicables avec conformité, transformez-les en contrôles techniques et en preuves testables, et documentez les durées de rétention, les procédures de gel (legal hold) et les destinataires autorisés. Un changement de rétention ou de schéma de journal doit être validé par conformité avant déploiement.

## 8.1 Réconciliation, preuves et incident

L'**incident** doit avoir un commandant, un canal, une chronologie, des décisions et une communication. Séparez la mitigation de la cause racine. Après l'incident, produisez un post-mortem sans blâme, avec actions, propriétaires et échéances.

### Commandement d'incident et communication

Un incident de trading se pilote avec des rôles explicites, même en petite équipe. Le **commandant d'incident** coordonne, décide et arbitre ; il ne fait pas le diagnostic technique en même temps. L'**officier technique** (ou les experts par composant) investigue et propose des actions. Le **responsable communication** prépare les messages vers le trading, le risk, la direction, la conformité et la venue. Le **scribe** tient une chronologie horodatée des faits, hypothèses, décisions, actions et preuves. En cas d'incident prolongé, prévoyez la relève et un journal de passation. L'objectif n'est pas la bureaucratie : c'est d'éviter les décisions contradictoires et les actions non tracées qui aggravent la position.

Les communications doivent être courtes, factuelles et datées : état actuel, impact connu ou estimé, actions en cours, prochaine mise à jour, demande éventuelle. Ne diffusez pas d'hypothèse non vérifiée comme un fait. Distinguez la communication interne de la communication réglementaire ou client, qui suit des procédures et des délais propres. Conservez les messages envoyés dans le dossier d'incident, car ils font partie des preuves. Pour les incidents touchant des ordres, des positions ou des données personnelles, vérifiez l'obligation de notification et le délai applicable auprès de conformité.

### Sévérité, chronologie et post-mortem

La sévérité doit refléter l'impact réel et potentiel : perte financière, exposition non maîtrisée, ordres non réconciliés, données de marché invalides exploitées, indisponibilité d'une venue, atteinte à la sécurité ou à la conformité. Un score automatique comme celui de l'atelier est une aide ; il ne remplace pas un jugement humain, et il doit être réévalué à mesure que l'impact se précise. Une même panne peut passer de SEV3 à SEV1 quand on découvre que des stratégies ont tradé sur un carnet faux. Définissez pour chaque niveau : délai de prise en charge, autorité décisionnelle, canal, fréquence de communication, obligation de post-mortem et de notification.

La chronologie d'incident doit inclure au minimum : détection (heure, source, première alerte), qualification (impact, périmètre, sévérité), confinement (actions immédiates, kill switch, gel), diagnostic (hypothèses testées, preuves), correction (changement appliqué, validation), réconciliation (ordres, positions, soldes, sign-off), reprise (critères et heure), clôture (leçons, actions préventives). Notez les temps **d'horloge** et précisez le domaine ; pour les événements venus de systèmes différents, conservez les timestamps bruts. Les décisions doivent être explicitement attribuées à un acteur, avec l'information disponible à ce moment-là : cela permet de distinguer une erreur de jugement d'un défaut de procédure ou de donnée.

Le **post-mortem** est sans blâme mais exigeant sur les faits et les contrôles. Il répond à : que s'est-il passé, pourquoi les contrôles existants n'ont pas détecté ou contenu plus tôt, quel a été l'impact chiffré, quelles hypothèses se sont révélées fausses, quelles actions préventives corrigent la cause et lesquelles réduisent la détection ou l'impact. Chaque action a un propriétaire, une échéance, un critère de vérification et un suivi. Une action « faire plus attention » n'est pas une action. Ajoutez des tests de non-régression : scénario de chaos, test de reconnexion, alerte injectée, exercice de rollback.

### Preuves d'audit et chaîne de conservation

Pour un audit, préparez un **dossier de preuves** structuré par incident ou par période : journaux d'ordres et d'exécutions, messages bruts, journaux de session FIX, configurations versionnées avec hash, versions de code et d'artefacts, journaux d'accès, alertes et acquittements, captures de métriques, chronologie, décisions, communications, réconciliations signées et corrections. Chaque élément doit indiquer sa source, son horodatage, son domaine d'horloge, son format, son emplacement et son contrôl d'intégrité (hash, signature, sceau). Une copie extraite d'un système doit être accompagnée de la preuve de son origine et de sa non-altération.

Organisez la **chaîne de conservation** : qui a accédé aux preuves, quand, pour quel motif, et comment l'intégrité est vérifiée. Utilisez un stockage immuable ou WORM, des sauvegardes chiffrées, des clés d'accès séparées et une procédure de gel en cas de litige ou d'enquête. Testez périodiquement la restauration des journaux et la lisibilité des archives : une rétention de sept ans sur un format illisible ou sans schéma est inutile. Documentez les durées de rétention par type de donnée, les règles de purge et les exceptions.

Pour la réconciliation, la complétude se prouve par un rapprochement exhaustif et un sign-off : nombre d'ordres locaux comparés au nombre d'ordres venus, somme des quantités, positions par compte et par instrument, soldes, frais, exécutions orphelines, ordres ouverts, horodatage de la clôture et responsable de la validation. Un contrôle de complétude qui ne compare que les totaux peut masquer deux erreurs qui se compensent ; comparez aussi les ensembles d'identifiants et les transitions d'état. Conservez la trace de la version de l'algorithme de réconciliation et des règles appliquées.

## 8.2 Atelier : Qualifier un incident

**Objectif** : calculer une sévérité, choisir les actions immédiates et lister les preuves à conserver.

```python
from __future__ import annotations


incident = {
    "session_down": True,
    "market_data_gap": True,
    "position_mismatch": True,
    "orders_unknown": 3,
    "client_impact": True,
    "kill_switch_available": True,
}
score = 0
score += 3 if incident["session_down"] else 0
score += 2 if incident["market_data_gap"] else 0
score += 3 if incident["position_mismatch"] else 0
score += 2 if incident["orders_unknown"] > 0 else 0
score += 2 if incident["client_impact"] else 0
severity = "SEV1" if score >= 8 else "SEV2" if score >= 5 else "SEV3"
actions = []
if incident["kill_switch_available"] and (incident["position_mismatch"] or incident["orders_unknown"]):
    actions.append("activer le kill switch pour les nouveaux ordres")
if incident["session_down"]:
    actions.append("verifier la session, les sequences et les ordres ouverts")
if incident["market_data_gap"]:
    actions.append("demander un snapshot et marquer le carnet incomplet")
if incident["position_mismatch"]:
    actions.append("lancer la reconciliation positions/ordres/executions")
actions.append("ouvrir un journal d'incident horodate et nommer un commandant")
print(f"score={score} severite={severity}")
for action in actions:
    print(f"- {action}")
```

**Travail demandé** :

1. Pourquoi le kill switch est-il prioritaire en cas de position incohérente ? Quelles opérations doivent rester possibles ?
2. Ajoutez un mode `risk_indisponible`. Faut-il bloquer les ordres, utiliser un risk de secours ou continuer avec des limites statiques ? Justifiez.
3. Quelles preuves conservez-vous pour un ordre inconnu : messages, IDs, timestamps, logs, configuration, captures ?
4. Comment prouver que la réconciliation est complète ? Quels contrôles et quels sign-offs ?
5. Rédigez une chronologie d'incident en cinq étapes, de la détection à la clôture.

**Résultat attendu** : `score=12 severite=SEV1`, puis les actions : kill switch, vérification de session, snapshot, réconciliation et journal d'incident. La sévérité doit être revue par un humain ; le score est une aide à la décision, pas une politique.

### Extension de l'atelier : risk indisponible et actions autorisées

Le mode `risk_indisponible` ne doit pas être traité comme un simple booléen « continuer ». Trois politiques sont possibles : bloquer tous les nouveaux ordres (la plus sûre), utiliser un risk de secours avec des limites statiques plus basses, ou continuer avec les limites statiques existantes si elles ont été testées et si la politique métier l'autorise. Le choix dépend de l'autorité, de la durée prévue et de la possibilité de annuler. Dans tous les cas, les **annulations**, les demandes de statut et la **réconciliation** doivent rester possibles : un kill switch qui bloque aussi les annulations transforme une exposition en position non gérable. Le bloc suivant calcule une sévérité paramétrée et applique la politique d'action.

```python
from __future__ import annotations


weights = {
    "session_down": 3,
    "market_data_gap": 2,
    "position_mismatch": 3,
    "orders_unknown": 2,
    "client_impact": 2,
    "risk_unavailable": 3,
    "security_suspicion": 4,
}
incident = {
    "session_down": True,
    "market_data_gap": True,
    "position_mismatch": True,
    "orders_unknown": 3,
    "client_impact": True,
    "risk_unavailable": True,
    "security_suspicion": False,
}
score = sum(weight for key, weight in weights.items() if incident.get(key))
severity = "SEV1" if score >= 10 else "SEV2" if score >= 6 else "SEV3"
allowed_ops = ["annulation", "statut_ordre", "reconciliation", "lecture_marche"]
if incident.get("risk_unavailable"):
    allowed_ops.append("aucun_nouvel_ordre_sauf_politique_secours_bornee")
if incident.get("position_mismatch"):
    allowed_ops.append("flatten_controle_avec_validation_humaine")
print(f"score={score} severity={severity}")
print(f"ops_autorisees={sorted(allowed_ops)}")
print(f"kill_switch={'requis' if severity == 'SEV1' else 'a_evaluer'}")
```

Le score doit être journalisé avec la version des poids utilisée, car un changement de pondération change la qualification rétrospective. Pour un incident sécurité (suspicion de compromission), ne vous limitez pas au trading : isolez les identités, préservez les preuves, révoquez les secrets et impliquez l'équipe sécurité avant toute reprise.

### Cas d'incident : position divergente après reconnexion

À 14:02, une passerelle se reconnecte après une coupure réseau de 45 s. Elle interroge la venue et retrouve deux ordres ouverts, mais sa position locale diffère de 200 unités de la position venue. L'opérateur active le kill switch pour les nouveaux ordres tout en laissant les annulations et les interrogations. L'équipe gèle les stratégies concernées, compare les journaux locaux et les exécutions de la venue, identifie une exécution partielle reçue pendant la coupure et non appliquée localement. Elle corrige la position dans le système de référence après validation par le risk, annule l'ordre résiduel si la stratégie n'est plus valide, met à jour le carnet à partir d'un snapshot, puis signe la réconciliation. Les preuves conservées incluent : messages bruts de session, journaux locaux, captures des ordres, exécutions, positions avant/après, alertes, chronologie, décisions et hash de configuration.

Les erreurs à éviter : réémettre l'ordre inconnu avec un nouvel identifiant, reprendre les décisions avant validation du carnet, corriger manuellement la position sans journal, ou considérer le kill switch comme un « bouton d'arrêt total » qui empêche les annulations. Un écart de 1 action n'est pas anodin du point de vue de la réconciliation : il peut révéler un bug de traitement des exécutions partielles, un doublon, une fraîcheur de carnet ou une erreur de mapping d'instrument. Documentez-le, corrigez-le et ajoutez un contrôle de non-régression.

### Lecture pas à pas de l'atelier 8 et de la réponse à incident

| Étape / calcul | Ce qu'elle fait | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| Qualification | Évalue l'impact, les actifs touchés et la propagation possible | `score=12 severite=SEV1` | La sévérité est une aide : un humain doit la confirmer selon le risque réel |
| Contention | Actions immédiates : kill switch, suspension des nouveaux ordres | Nouveaux ordres bloqués, positions existantes protégées | Un kill switch qui laisse passer les amendements ou annulations non prévus |
| Vérification de session | Contrôle séquences, état de connexion et messages en attente | Session qualifiée, gap ou rejeu identifié | Se reconnecter sans gérer les séquences et les ordres ouverts |
| Snapshot et réconciliation | Compare ordres/positions/exécutions internes avec la venue | Écarts listés et expliqués | Corriger une position sans preuve ni journal de la correction |
| Journal d'incident | Horodate détections, décisions, commandes et communications | Chronologie unique et lisible | Plusieurs fuseaux ou horloges non synchronisées dans la même chronologie |
| Risk indisponible | Vérifie si le risque peut autoriser ou bloquer les ordres | Mode fail-closed, limites réduites ou arrêt | Continuer à envoyer en contournant le risk |
| Position divergente | Compare la position attendue et la position venue après reconnexion | Écart identifié, ordre inconnu traité sans réémission aveugle | Réémettre l'ordre ou « corriger » la position locale sans preuve |
| Clôture | Vérifie le retour dans le SLO et la réconciliation complète | Décision de reprise tracée | Déclarer la fin dès que le prix revient, avant d'avoir réconcilié |

La réponse à incident suit toujours le même ordre : **détecter, qualifier, contenir, établir la vérité, reprendre de façon contrôlée, préserver les preuves**. Le score de sévérité n'est pas une politique automatique : un incident peut être financièrement limité mais toucher la conformité ou l'intégrité des données, ce qui change la réponse.

### Dépannage

- **Reconnexion qui crée des doublons** : identifiants non stables, cache d'idempotence absent ou réconciliation incomplète.
- **Gap non récupéré** : snapshot indisponible, séquence initiale incorrecte ou file saturée.
- **Preuves incomplètes** : logs asynchrones perdus, horodatage incohérent ou rétention trop courte.

## 8.3 Quiz

1. Quels modes de défaillance devez-vous détecter en priorité ?
2. Pourquoi un redémarrage automatique peut-il aggraver un incident ?
3. Que compare une réconciliation ?
4. Quelles preuves conserver pour un audit ?
5. Pourquoi séparer mitigation et cause racine ?

> **À retenir**
> La résilience est une **chaîne de détection, contention, récupération et preuve**. Le kill switch, la réconciliation et la traçabilité sont des contrôles de sécurité ; un incident sans preuves est un incident non maîtrisé.
<!-- DETAIL:FIN -->
