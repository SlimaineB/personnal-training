# Parcours de révision : identites-pki

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Comment consolider tout le cours en une lecture active, sans relire chaque page, tout en sachant retrouver la preuve ou le mécanisme précis ?

## 2. L'intuition

Relisez d'abord les dix idées, puis revenez sur les mécanismes et les mesures qui les justifient.

## 3. La construction mentale

1. Une identité ne vaut que si elle est vérifiable, à durée courte, révocable, journalisée et restaurable ; authentification, autorisation, audit et administration sont quatre fonctions distinctes.
2. Les identités non humaines sont majoritaires : inventoriez-les, donnez-leur un propriétaire, réduisez les comptes partagés et déplacez le secret zéro vers une identité de plateforme attestée.
3. Une PKI est une chaîne de processus : racine hors ligne, intermédiaires par usage, feuilles courtes avec SAN et EKU corrects, révocation testée et rotation automatisée.
4. mTLS authentifie l'appelant, pas ce qu'il peut faire : l'autorisation reste une politique séparée, fondée sur l'identité de la charge ou de l'utilisateur.
5. Un coffre protège les secrets s'il est bien administré : politiques par chemin et par environnement, secrets dynamiques, baux courts, audit fail-closed, root token banni de l'exploitation.
6. SPIFFE/SPIRE donne à chaque charge une identité courte issue de l'attestation ; supprimer une entrée n'invalide pas un SVID déjà émis, donc combinez TTL courts, révocation et rotation de CA.
7. Séparez KEK et DEK, liez le chiffré à son contexte par l'AAD, ne réutilisez jamais un nonce, testez la restauration complète et préparez l'agilité post-quantique.
8. OAuth autorise, OIDC authentifie, PKCE protège le code ; validez toujours algorithme, signature, `iss`, `aud`, `exp` et `nonce`, et n'envoyez jamais un ID token à une API.
9. Un JWT volé reste valable jusqu'à expiration et un secret fuité reste exploitable jusqu'à sa révocation : réduisez les durées, liez les jetons au client, testez la rotation et la révocation en conditions réelles.
10. En incident comme en architecture : préservez les preuves, confineze vite, corrigez la cause, faites tourner ce qui a été exposé, prouvez le refus des anciennes valeurs et testez les refus autant que les succès.

## 4. Le mécanisme réel

Pour réviser en deux à quatre heures, suivez cet ordre sans sauter les définitions. Commencez par les fondations (chapitre 1) : sachez distinguer sans hésiter authentification, autorisation, audit et administration, expliquer le secret zéro, le blast radius et la différence entre un secret, une clé, un certificat et un jeton. Passez ensuite à la PKI et au mTLS (chapitre 2) : tracez une chaîne racine, intermédiaire et feuille, citez les champs SAN, EKU, basicConstraints et la démarche de diagnostic d'une panne TLS. Enchaînez avec Vault (chapitre 3) : décrivez le barrier, le scellement, les politiques par chemin, les secrets dynamiques et les pièges du root token. Puis venez à SPIFFE/SPIRE (chapitre 4) : expliquez trust domain, SPIFFE ID, X.509-SVID, JWT-SVID, bundle, attestation et la limite de la révocation par suppression d'entrée.

Poursuivez avec KMS et HSM (chapitre 5) : dessinez le chiffrement d'enveloppe, nommez le rôle de la KEK, de la DEK, du nonce et de l'AAD, et expliquez la rotation avec rewrap et le crypto-shredding. Attaquez OIDC et JWT (chapitre 6) : choisissez un flux selon le client, décrivez Authorization Code + PKCE, distinguez ID token et access token et listez les vérifications d'un JWT dans l'ordre. Terminez par l'exploitation et l'architecture (chapitres 7 et 8) : expliquez la rotation à double clé, la révocation d'urgence, les propriétés d'un journal exploitable, les phases de réponse à incident, le break-glass et les questions d'une revue d'architecture.

Trois exercices de rappel actif consolident la révision. Premier exercice : pour chaque module, rédigez en cinq lignes ce que l'outil prouve, ce qu'il ne prouve pas, son mode de panne principal et son test de refus. Deuxième exercice : prenez un scénario de fuite de clé d'API et déroulez les cinq questions de triage, puis les actions des quinze premières minutes, sans regarder le chapitre. Troisième exercice : dessinez de mémoire l'architecture de référence avec l'IdP, la passerelle, l'API, SPIRE, Vault, le KMS et le SIEM, et annotez chaque flèche avec l'identité, le protocole et la politique associés. Si une flèche n'a pas d'identité ou de test de refus, c'est le point à revoir.

## 5. L'application

- Refaire les TP et les ateliers du cours en cachant les corrigés.
- Produire une fiche d'une page : définitions, ordres de grandeur, commandes réflexes et pièges.
- Répondre aux quiz des chapitres puis à l'examen final sans relire.

## 6. La vérification

- [ ] Je peux expliquer sans notes : **Une identité ne vaut que si elle est vérifiable, à durée courte, révocable, journalisée et**.
- [ ] Je peux expliquer sans notes : **Les identités non humaines sont majoritaires : inventoriez-les, donnez-leur un propriétair**.
- [ ] Je peux expliquer sans notes : **Une PKI est une chaîne de processus : racine hors ligne, intermédiaires par usage, feuille**.
- [ ] Je peux expliquer sans notes : **mTLS authentifie l'appelant, pas ce qu'il peut faire : l'autorisation reste une politique **.
- [ ] Je peux expliquer sans notes : **Un coffre protège les secrets s'il est bien administré : politiques par chemin et par envi**.
- [ ] Je peux expliquer sans notes : **SPIFFE/SPIRE donne à chaque charge une identité courte issue de l'attestation ; supprimer **.
- [ ] Je peux expliquer sans notes : **Séparez KEK et DEK, liez le chiffré à son contexte par l'AAD, ne réutilisez jamais un nonc**.
- [ ] Je peux expliquer sans notes : **OAuth autorise, OIDC authentifie, PKCE protège le code ; validez toujours algorithme, sign**.
- [ ] Je peux expliquer sans notes : **Un JWT volé reste valable jusqu'à expiration et un secret fuité reste exploitable jusqu'à **.
- [ ] Je peux expliquer sans notes : **En incident comme en architecture : préservez les preuves, confineze vite, corrigez la cau**.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->

<!-- DETAIL:FIN -->
