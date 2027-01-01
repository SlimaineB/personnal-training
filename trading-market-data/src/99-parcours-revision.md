# Parcours de révision : trading-market-data

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Comment consolider tout le cours en une lecture active, sans relire chaque page, tout en sachant retrouver la preuve ou le mécanisme précis ?

## 2. L'intuition

Relisez d'abord les dix idées, puis revenez sur les mécanismes et les mesures qui les justifient.

## 3. La construction mentale

1. **Deux chemins aux propriétés opposées.** Le market data est un flux descendant, souvent multicast, récupérable par snapshot ; l'order entry est une session point à point, authentifiée et séquencée, où chaque message a une conséquence financière. On ne traite pas leurs pannes avec le même mécanisme.
2. **Un ordre est un contrat identifié.** `ClOrdID` stable généré et persisté avant l'envoi, état local explicite, timeout = état inconnu. On interroge et on réconcilie, on ne réémet jamais à l'aveugle avec un nouvel identifiant.
3. **Le carnet se reconstruit par snapshot puis incréments.** Séquences, tampon pendant la récupération, détection de gaps et marquage « incomplet » : une décision sur un carnet faux est pire qu'une absence de décision.
4. **Le risque et le kill switch sont des actifs de sécurité indépendants.** Contrôles pré-trade déterministes sur la position projetée, refus en cas de doute, kill switch hors du processus de trading, laissant passer annulations et réconciliation.
5. **Les données ont un contrat versionné.** Tick avec `event_id`, unités entières, horodatages événement/réception explicites, schéma versionné, Parquet immutable et partitionné avec mesure, Kafka configuré et dédupliqué de bout en bout.
6. **La reproductibilité est une preuve.** Un VWAP exige une définition écrite (événements, fenêtre, timestamp, corrections) ; un rejeu exige un journal brut, des versions figées, un environnement isolé et des contrôles de cohérence.
7. **La latence se mesure en distribution et sans mélanger les horloges.** Tick-to-trade, tick-to-ack, round-trip et ingestion sont distincts ; charge ouverte, correction du coordinated omission, histogrammes, `n` et protocole publiés. On ne somme pas des percentiles.
8. **SLI, SLO et budget d'erreur transforment la mesure en décision.** Un SLO de 99 % sur 30 jours laisse environ 7 h 12 de marge ; la loi de Little et les tests par paliers dimensionnent files et marge, avec au moins 30 à 50 % de headroom.
9. **Déployer, c'est changer sous contrôle.** Artefact construit une fois et promu par digest, configuration versionnée et validée, secrets dans un coffre avec rotation, ombre puis canary borné, readiness métier, fenêtres gelées et rollback testé avec RTO/RPO.
10. **En incident, contenir puis prouver.** Chaque panne a détecteur, réponse bornée et décision humaine ; le split-brain se prévient par quorum et fencing. Un timeout est inconnu, un écart se réconcilie avec trace, une correction financière se valide par un humain, les preuves se conservent en ajout seul et le post-mortem produit des actions vérifiables.

Relisez ces dix points avant les TP et les ateliers : ils constituent la grille de lecture commune du panorama, des protocoles, du market data, de l'order entry, du stockage, de la latence, du déploiement, de la résilience, de la sécurité et du projet final.

## 4. Le mécanisme réel

Ce parcours relit le condensé en quatre temps, du vocabulaire vers la preuve opérationnelle. Il ne remplace pas les TP ni les ateliers du cours complet, mais il permet de vérifier qu'aucune notion n'est laissée de côté.

1. **Jour 1 : flux et protocoles (chapitres 1 à 4).** Redessinez de mémoire le schéma market data / order entry en annotant chaque flèche (protocole, séquence, horodatage, propriétaire, mode de panne). Révisez FIX, SBE, ITCH et OUCH, séquences et gaps, reconstruction du carnet (snapshot + incréments) et cycle de vie d'un ordre avec `ClOrdID` stable. Terminez par les contrôles pré-trade : lequel refuse plutôt que de laisser passer dans le doute ?
2. **Jour 2 : données et temps (chapitres 5 et 6).** Écrivez un schéma de tick minimal avec unités et version ; expliquez pourquoi Parquet est colonnaire et immutable, comment Kafka garantit la durabilité, pourquoi un rejeu exige des versions figées. Refaites un VWAP à trois trades. Décomposez un tick-to-trade par étage, nommez les domaines d'horloge, expliquez le coordinated omission, un budget d'erreur (99 % sur 30 jours) et la loi de Little.
3. **Jour 3 : exploitation, résilience, sécurité (chapitres 7 à 9).** Récitez la chaîne de promotion (artefact signé, configuration, secrets, ombre, canary, readiness, ouverture) et les conditions d'un rollback testé. Pour cinq pannes (session perdue, gap, timeout, position divergente, risk indisponible), donnez détecteur, réponse bornée et décision humaine. Construisez un modèle de menace et associez chaque menace à un contrôle et à une détection ; rappelez fencing, coffre, moindre privilège et kill switch indépendant.
4. **Jour 4 : projet et preuves (chapitre 10) + oral.** Remplissez la matrice exigence → test → preuve → version sur un scénario de bout en bout. Expliquez comment vous prouvez latence, intégrité du carnet, reconnexion sans doublon, réconciliation et rollback. Terminez par les dix idées ci-dessous sans regarder le texte.

Le réflexe transversal à conserver : pour chaque affirmation technique, demandez « quelle preuve, quelle version, quel mode de panne et quelle conséquence financière ? ». Cette question unique relie les dix modules.

## 5. L'application

- Refaire les TP et les ateliers du cours en cachant les corrigés.
- Produire une fiche d'une page : définitions, ordres de grandeur, commandes réflexes et pièges.
- Répondre aux quiz des chapitres puis à l'examen final sans relire.

## 6. La vérification

- [ ] Je peux expliquer sans notes : **Deux chemins aux propriétés opposées.**.
- [ ] Je peux expliquer sans notes : **Un ordre est un contrat identifié.**.
- [ ] Je peux expliquer sans notes : **Le carnet se reconstruit par snapshot puis incréments.**.
- [ ] Je peux expliquer sans notes : **Le risque et le kill switch sont des actifs de sécurité indépendants.**.
- [ ] Je peux expliquer sans notes : **Les données ont un contrat versionné.**.
- [ ] Je peux expliquer sans notes : **La reproductibilité est une preuve.**.
- [ ] Je peux expliquer sans notes : **La latence se mesure en distribution et sans mélanger les horloges.**.
- [ ] Je peux expliquer sans notes : **SLI, SLO et budget d'erreur transforment la mesure en décision.**.
- [ ] Je peux expliquer sans notes : **Déployer, c'est changer sous contrôle.**.
- [ ] Je peux expliquer sans notes : **En incident, contenir puis prouver.**.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->

<!-- DETAIL:FIN -->
