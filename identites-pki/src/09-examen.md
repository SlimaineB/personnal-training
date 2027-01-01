# Examen final : Identités, secrets & PKI

<!-- ESSENTIEL:DEBUT -->
## En bref

Cet examen couvre l'ensemble des modules 1 à 8. Les réponses doivent être rédigées en français, de façon structurée et justifiée. Pour les QCM, une seule réponse est correcte sauf mention contraire ; aucune justification n'est demandée pour les QCM. Pour les autres parties, une réponse sans justification ne rapporte que la moitié des points. Les corrigés détaillés et le barème par question figurent en **Annexe E**. - Lisez chaque scénario jusqu'au bout : plusieurs questions portent sur des **défauts de raisonnement**, pas seulement sur des définitions.
- Quand une commande ou une configuration est demandée, précisez les options de sécurité nécessaires (durée, audience, algorithme, politique, vérification) et non seulement le nom de l'outil.
- Ne proposez jamais de désactiver la vérification TLS, de supprimer les journaux ou de partager un compte comme solution.
- Les exemples de noms, domaines et identifiants sont fictifs ; adaptez-les à votre réponse.

## Parcours du chapitre

- Consignes et pièges d'énoncé
- Partie 1 : QCM (10 questions × 2 points = 20 points)
- Partie 2 : Vrai ou faux justifié (5 affirmations × 4 points = 20 points)
- Partie 3 : Questions courtes (5 questions × 6 points = 30 points)
- Partie 4 : Cas pratiques (2 cas × 15 points = 30 points)
- Barème récapitulatif
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
**Durée** : 2 heures · **Barème** : 100 points · **Documents autorisés** : aucun (sauf l'aide-mémoire des commandes si votre formateur l'autorise explicitement) · **Matériel** : calculatrice inutile.

Cet examen couvre l'ensemble des modules 1 à 8. Les réponses doivent être rédigées en français, de façon structurée et justifiée. Pour les QCM, une seule réponse est correcte sauf mention contraire ; aucune justification n'est demandée pour les QCM. Pour les autres parties, une réponse sans justification ne rapporte que la moitié des points. Les corrigés détaillés et le barème par question figurent en **Annexe E**.

## Consignes et pièges d'énoncé

- Lisez chaque scénario jusqu'au bout : plusieurs questions portent sur des **défauts de raisonnement**, pas seulement sur des définitions.
- Quand une commande ou une configuration est demandée, précisez les options de sécurité nécessaires (durée, audience, algorithme, politique, vérification) et non seulement le nom de l'outil.
- Ne proposez jamais de désactiver la vérification TLS, de supprimer les journaux ou de partager un compte comme solution.
- Les exemples de noms, domaines et identifiants sont fictifs ; adaptez-les à votre réponse.

## Partie 1 : QCM (10 questions × 2 points = 20 points)

Pour chaque question, recopiez la lettre et l'intitulé de la réponse choisie.

1. **Quelle propriété distingue principalement une CA intermédiaire d'une CA racine ?**
   - A. L'intermédiaire ne peut signer que des certificats serveur, jamais des certificats client.
   - B. La racine est auto-signée et idéalement hors ligne ; l'intermédiaire est signée par la racine et signe les certificats d'entité.
   - C. L'intermédiaire n'a pas de contrainte `pathLen`.
   - D. La racine est toujours dans un HSM, l'intermédiaire jamais.

2. **Un certificat serveur valide pour `api.exemple.fr` est présenté par un client qui se connecte à `api.exemple.fr`. Le client reçoit une erreur de nom malgré une chaîne valide. Quelle cause est la plus probable ?**
   - A. Le certificat est expiré.
   - B. La clé privée est chiffrée.
   - C. Le SAN ne contient pas `api.exemple.fr` ou le client vérifie un autre nom (VIP, nom court, IP).
   - D. La CRL n'est pas publiée.

3. **Dans Vault/OpenBao, que permet la capacité `update` sur `transit/encrypt/positions` ?**
   - A. Appeler l'opération de chiffrement, sans donner accès à la clé ni à `rotate`.
   - B. Lire la clé en clair.
   - C. Faire tourner la clé.
   - D. Déchiffrer les valeurs.

4. **Quelle affirmation sur SPIRE est correcte ?**
   - A. Le serveur SPIRE émet directement les certificats finaux aux applications sans agent.
   - B. Un SVID est valable indéfiniment.
   - C. SPIRE remplace OIDC pour l'authentification des utilisateurs.
   - D. L'agent SPIRE s'authentifie auprès du serveur et fournit aux charges les SVID selon les sélecteurs de l'entrée.

5. **Pourquoi un JWT signé ne doit-il jamais contenir de secret ou de mot de passe ?**
   - A. Parce que la signature rend le payload illisible.
   - B. Parce que le payload est seulement encodé en base64url et lisible par quiconque possède le jeton.
   - C. Parce que les JWT ne supportent pas les chaînes de caractères.
   - D. Parce que la signature chiffre le payload.

6. **Quel contrôle empêche un jeton d'accès émis pour l'application `reporting` d'être accepté par l'API `trading` ?**
   - A. La vérification de `kid`.
   - B. La vérification de `nonce`.
   - C. La vérification de l'audience (`aud`) attendue par l'API.
   - D. La taille de la clé RSA.

7. **Que se passe-t-il si l'on fait tourner une clé KEK Transit sans ré-envelopper les DEK existantes ?**
   - A. Toutes les données deviennent illisibles immédiatement.
   - B. Les DEK sont automatiquement rechiffrées en clair dans la base.
   - C. La nouvelle KEK remplace les données chiffrées.
   - D. Les anciennes enveloppes restent liées à l'ancienne version de KEK ; le déchiffrement fonctionne tant que cette version est conservée, et `rewrap` permet de passer à la nouvelle.

8. **Quel est le principal risque d'un `redirect_uri` acceptant un préfixe ou un wildcard ?**
   - A. Le détournement du code d'autorisation vers un domaine contrôlé par un attaquant.
   - B. Une fuite de la clé privée de l'IdP.
   - C. Une augmentation de la durée de vie du refresh token.
   - D. La suppression du besoin de PKCE.

9. **Un service de lecture détient un jeton Transit limité à `transit/decrypt/positions`. Que doit-il obtenir s'il tente `transit/keys/positions/rotate` ?**
   - A. 200, car il possède un jeton valide.
   - B. 403, car la politique ne couvre pas cette opération.
   - C. 404, car la clé n'existe pas.
   - D. 500, car le coffre est scellé.

10. **Quelle est la meilleure preuve qu'une rotation de certificat est maîtrisée sans coupure ?**
   - A. Une procédure signée indiquant que la rotation est automatique.
   - B. Une capture d'écran de l'interface de la CA.
   - C. Un audit de conformité sans manipulation technique.
   - D. Un test daté montrant le nouveau certificat en service, les clients légitimes toujours fonctionnels, l'ancien certificat retiré/révoqué au bon moment et les journaux associés.

## Partie 2 : Vrai ou faux justifié (5 affirmations × 4 points = 20 points)

Pour chaque affirmation, indiquez **Vrai** ou **Faux**, puis justifiez en deux à quatre phrases. Une réponse correcte non justifiée vaut 1 point ; une justification erronée vaut 0.

1. « Un certificat client valide signé par la CA interne prouve à lui seul qu'un service est autorisé à lire les positions d'un utilisateur donné. »

2. « Activer PKCE rend inutile la vérification de l'audience et de l'émetteur côté API. »

3. « Pour révoquer un accès compromis, il suffit toujours de supprimer le secret dans le coffre : les applications cesseront immédiatement de l'utiliser. »

4. « Dans une architecture à enveloppe, la rotation de la KEK impose de rechiffrer toutes les données métier avec la nouvelle KEK. »

5. « Un test de restauration daté, accompagné d'une revue des écarts et d'actions correctives suivies, constitue une preuve de maîtrise plus solide qu'une politique de rotation annuelle jamais testée. »

## Partie 3 : Questions courtes (5 questions × 6 points = 30 points)

1. **Chaîne de confiance.** Expliquez le rôle de la racine, de l'intermédiaire, des contraintes de base (`CA`, `keyUsage`, `extendedKeyUsage`, `pathLen`) et du SAN dans un certificat TLS serveur. Donnez un exemple de mauvaise configuration et son impact.

2. **Politique Vault/OpenBao.** Écrivez une politique HCL minimale permettant à un service uniquement de chiffrer et de déchiffrer avec la clé Transit `positions`, puis expliquez pourquoi cette politique ne doit pas inclure `transit/keys/positions/rotate`, `transit/keys/positions` en lecture, ni `transit/rewrap/positions`. Précisez les capacités requises.

3. **Identité de charge.** Comparez certificat X.509 classique, SVID SPIRE et jeton de ServiceAccount Kubernetes pour authentifier un service. Pour chaque solution, donnez un avantage, une limite et un cas où elle est préférable. Pourquoi faut-il éviter un unique certificat partagé par tous les services ?

4. **OIDC et JWT.** Décrivez le flux Authorization Code + PKCE, le rôle de `state`, de `nonce` et de `code_verifier`. Expliquez ensuite comment une API valide un access token JWT, y compris l'algorithme, le `kid`, l'audience, l'émetteur et l'expiration. Que faire si le `kid` est inconnu ?

5. **Réponse à incident.** À 03:10, une alerte indique qu'un jeton d'accès d'un service de paiement a été utilisé depuis une adresse IP inconnue pour lire un grand nombre de positions. Décrivez vos cinq premières actions, dans l'ordre, en distinguant préservation des preuves, confinement, recherche d'usage malveillant et remédiation. Précisez ce qu'il ne faut pas faire.

## Partie 4 : Cas pratiques (2 cas × 15 points = 30 points)

### Cas 1 : Le certificat qui expire pendant la séance (15 points)

**Contexte** : La passerelle `market-gateway` appelle l'API `pricing-api` en mTLS. Les certificats sont émis par une PKI interne et renouvelés par un job quotidien. Un lundi à 08:55, la passerelle reçoit des erreurs TLS de l'API. Les journaux montrent :

```text
gateway: x509: certificate has expired or is not yet valid
pricing-api: tls: failed to verify client certificate: certificate expired
```

Le job de renouvellement a échoué le vendredi précédent avec `403 permission denied` sur `pki/issue/gateway`. Le certificat serveur de l'API expire dans 20 jours. Personne n'a traité l'alerte.

**Questions** :

a. Quels sont les trois défauts de conception ou d'exploitation révélés par l'incident ? (6 points)
b. Décrivez la procédure de rétablissement immédiat sans désactiver la vérification TLS, y compris les commandes ou opérations essentielles et les vérifications après déploiement. (5 points)
c. Proposez trois améliorations durables avec un indicateur de succès pour chacune. (4 points)

### Cas 2 : Fuite de configuration OIDC dans un dépôt (15 points)

**Contexte** : Un développeur pousse par erreur sur un dépôt public un fichier `application.yaml` contenant : l'URL de l'IdP interne, un `client_id` public `trading-web`, un `client_secret` pour un client confidentiel `trading-api`, une clé privée de signature JWT de test et l'URL du coffre. Le dépôt a été public pendant 6 heures. Vous êtes appelé à 14:00.

**Questions** :

a. Classez les éléments exposés par niveau de risque et expliquez quelles actions chaque élément déclenche. (5 points)
b. Rédigez un plan d'action ordonné dans les 30 premières minutes, puis dans les 24 heures. Incluez la recherche d'usage malveillant et les questions de notification. (6 points)
c. Quelles mesures techniques et humaines empêchent la récidive ? (4 points)

## Barème récapitulatif

| Partie | Nombre | Points | Total |
|---|---:|---:|---:|
| QCM | 10 | 2 | 20 |
| Vrai/faux justifié | 5 | 4 | 20 |
| Questions courtes | 5 | 6 | 30 |
| Cas pratiques | 2 | 15 | 30 |
| **Total** | | | **100** |

**Critères d'évaluation transverses** : exactitude technique, justification des choix, prise en compte du moindre privilège, de la rotation/révocation, de l'audit et de la disponibilité, absence de proposition contraire aux bonnes pratiques (désactivation TLS, partage de secret, suppression des journaux). Les corrigés complets, les réponses attendues et le barème détaillé sont en **Annexe E**.
<!-- DETAIL:FIN -->
