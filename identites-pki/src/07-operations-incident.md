# Module 7 : Exploitation, rotation, audit et réponse à incident

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Une identité ou un secret n'est jamais terminé le jour de sa création : il vieillit, se périme, fuit parfois, et doit pouvoir être remplacé ou coupé sans arrêter l'activité légitime. Exploiter des identités et des secrets, c'est tenir un inventaire à jour, organiser la rotation et la révocation, journaliser ce qui compte, et savoir répondre à un incident en quelques minutes. En environnement financier, la différence entre un incident contenu et une crise systémique tient souvent à quelques heures : savoir quel jeton a fuité, quelles API il pouvait appeler, comment le révoquer et comment le prouver.

## 2. L'intuition

> **À retenir** : rotation et révocation sont deux opérations différentes ; la première remplace sans casser, la seconde coupe un accès compromis. Un journal sans centralisation ni horodatage fiable ne prouve rien, et un runbook jamais testé ne protège personne. Préservez les preuves, confineze vite, corrigez la cause, faites tourner ce qui a été exposé et vérifiez le refus de l'ancienne valeur.

## 3. La construction mentale

![Carte du chapitre : Module 7 : Exploitation, rotation, audit et réponse à incident](assets/parcours/07-operations-incident.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **7.1 Cycle de vie et inventaire**
- **7.2 Rotation sans coupure et révocation**
- **7.3 Audit, détection et réponse à incident**
- **7.4 Break-glass, tabletop et preuve de maturité**

## 4. Le mécanisme réel

### 7.1 Cycle de vie et inventaire

Un secret sans inventaire est un secret sans contrôle. Pour chaque actif, il faut documenter l'identité ou le secret (certificat, clé privée, mot de passe, jeton, clé d'API, DEK, KEK, identité SPIFFE, client OIDC), le propriétaire métier et technique, l'emplacement (coffre, HSM, KMS, Secret Kubernetes, CI/CD, poste, variable d'environnement, code), les consommateurs et leur mécanisme de rechargement, la criticité et les données protégées, la durée de vie et la politique de rotation, la procédure de révocation avec sa commande exacte et son délai de propagation, et enfin la sauvegarde et la restauration associées. Sans propriétaire, personne ne répond en cas d'incident ; sans date d'expiration, le secret devient une dette technique permanente.

Les indicateurs rendent la progression mesurable : pourcentage de secrets sous gestion centralisée, âge médian et âge maximal des clés, taux de rotation automatique réussie, nombre de secrets détectés hors coffre, temps médian de révocation, nombre de certificats expirant sous 30 jours, nombre d'accès break-glass et durée de vie des exceptions. La découverte complète l'inventaire : scanner les dépôts et les images pour les secrets commités, inspecter les fichiers de configuration et les variables d'environnement, interroger les API des coffres, des clusters et des fournisseurs cloud, examiner les certificats exposés par les points de terminaison TLS. Un secret trouvé dans Git est compromis : le retirer de l'historique ne suffit pas, il faut le révoquer et le remplacer.

Le cycle de vie complet va de l'émission à la distribution, puis à l'utilisation, à la rotation, à la révocation et à la destruction. Chaque étape a un propriétaire et une preuve. Une exception doit être datée, justifiée, associée à un ticket et à une date de revue ; une exception sans échéance devient un accès permanent déguisé. Les secrets statiques et les comptes partagés sont les principaux signes d'un cycle de vie non maîtrisé : ils survivent au départ des personnes et se retrouvent dans les sauvegardes, les journaux et les images.

### 7.2 Rotation sans coupure et révocation

La rotation remplace une valeur par une nouvelle avec une transition contrôlée des consommateurs ; elle n'est pas une suppression. Le pattern le plus sûr est la **rotation à double clé** avec période de recouvrement : émettre la nouvelle clé, la distribuer, vérifier que tous les consommateurs l'utilisent, puis révoquer l'ancienne après la fenêtre de transition. Pour des secrets symétriques comme une clé d'API, le serveur accepte temporairement les deux valeurs. Pour un certificat serveur, le service présente le nouveau certificat et sa chaîne, les clients font confiance à la nouvelle chaîne et ne doivent pas épingler une feuille ou une clé privée sans plan de sortie. Pour un chiffrement enveloppe, on fait tourner la KEK, on re-enveloppe les DEK, puis on fait tourner les DEK et on rechiffre progressivement les données si nécessaire, en conservant les anciennes versions le temps de la migration. Pour les clés de signature OIDC, on publie la nouvelle clé dans le JWKS avant de signer avec, on accepte les anciennes clés pendant la durée de vie maximale des jetons, puis on les retire. Pour les accès humains, la rotation d'un mot de passe ne révoque pas toujours les sessions existantes : il faut aussi révoquer les sessions et les refresh tokens.

Les **identités éphémères** restent la meilleure rotation : un SVID SPIRE, un jeton Vault dynamique ou un jeton de ServiceAccount projeté se renouvellent automatiquement, et la meilleure rotation est celle qui est fréquente et automatique. Pour un certificat TLS serveur, un runbook simple consiste à vérifier l'échéance et l'empreinte du certificat en service, à émettre un nouveau certificat avec la même identité (mêmes SAN et usages) et la même chaîne, à déployer sur une instance pilote, à recharger le service, à vérifier localement et à distance avec `openssl s_client` et `-verify_return_error`, puis à déployer progressivement en surveillant les erreurs TLS et les journaux clients. Après la fenêtre de recouvrement, on révoque l'ancien certificat si la politique l'exige, on met à jour CRL ou OCSP, et on vérifie que les clients qui épinglaient l'ancien certificat ont été migrés.

Pour un secret ou une clé dans un KMS ou Vault, la séquence est comparable : identifier le secret, ses versions, ses consommateurs et sa politique ; créer une nouvelle version ou une nouvelle clé nommée sans écraser sans période de recouvrement ; mettre à jour ou recharger les consommateurs et tester en lecture et en écriture ; pour une enveloppe, re-envelopper les DEK avec `rewrap` et vérifier un déchiffrement témoin ; désactiver ou révoquer l'ancienne version après la fenêtre, en alertant sur toute utilisation résiduelle ; mettre à jour l'inventaire et journaliser l'opération. L'erreur classique est de faire tourner la clé mais d'oublier les sauvegardes, les caches, les files d'attente ou les jobs planifiés qui détiennent encore l'ancienne valeur. Testez la rotation de bout en bout en recette, avec un plan de retour arrière pour la transition, mais jamais pour ressusciter une clé compromise.

La **révocation en urgence** suit cinq temps. Confirmez d'abord le périmètre : quel secret, quelle version, quelles permissions, quelle date d'émission, quels journaux d'utilisation. Révoquez ensuite d'abord et préservez les preuves : désactivez le secret dans le coffre, révoquez sessions et refresh tokens, retirez la clé de confiance, publiez une CRL ou invalidez les identités compromises ; si une investigation forensique est nécessaire, copiez journaux et instantanés avant qu'ils ne soient écrasés. Faites tourner ce qui a été exposé, y compris les secrets dérivés qu'un jeton volé a pu permettre de créer. Cherchez ensuite l'usage malveillant : appels inhabituels, nouvelles clés, nouveaux clients OIDC, modifications de politiques, accès aux sauvegardes. Durcissez et vérifiez enfin : la nouvelle valeur fonctionne, l'ancienne est refusée, la révocation est effective sur tous les consommateurs et l'incident est documenté. Pour les clés racine et les accès administrateur de coffre, appliquez le double contrôle, des fenêtres d'accès courtes, des approbations hors bande et une journalisation infalsifiable ; testez la révocation d'urgence au moins une fois par an.

### 7.3 Audit, détection et réponse à incident

Un journal exploitable a des propriétés précises : horodatage fiable via NTP et en UTC, attribution (utilisateur, service, adresse IP, identifiant de requête, version du secret), centralisation en quasi-temps réel vers un stockage que l'attaquant ne peut pas modifier avec ses propres droits, idéalement immuable et chiffré, rétention alignée sur les obligations légales et la politique interne, contrôle d'accès empêchant les administrateurs de supprimer leurs propres traces sans laisser de preuve. Il faut journaliser l'émission et le cycle de vie (création, rotation, révocation, expiration imminente, modification de politique), l'authentification et l'autorisation (succès, échec, facteur MFA, `sub`, `client_id`, source, ressource, décision, motif de refus), les opérations sensibles (déchiffrement, signature, lecture de secrets, scellement, utilisation de break-glass, création de jetons admin) et les événements système (redémarrages, sauvegardes, échecs de réplication, dérive d'horloge). Ne journalisez jamais les mots de passe, clés privées, jetons complets, codes d'autorisation ou données clients sensibles : un identifiant tronqué ou un `jti` suffit à la corrélation.

La **détection** transforme les journaux en signal. Alertes recommandées : pic de refus 403 sur des secrets ou des rôles, échecs de validation JWT par audience ou émetteur, utilisation d'un secret depuis une source réseau ou un compte de service inattendu, création de nouveaux jetons admin, clés de signature, clients OIDC ou entrées SPIRE, accès aux sauvegardes du coffre, lecture massive de secrets, volume de déchiffrement anormal, break-glass hors fenêtre annoncée, révocation oubliée après incident, certificats expirant sous 30 jours sans rotation planifiée, erreurs TLS en hausse et rotations en échec répétées. Chaque alerte doit être enrichie du propriétaire de l'actif et d'un lien vers le runbook ; une alerte sans action ni propriétaire est du bruit.

La réponse à incident suit les phases classiques de préparation, détection, confinement, éradication, rétablissement et leçons. La préparation comprend l'inventaire, les runbooks, les contacts, les canaux de crise hors bande, les accès de secours testés, les sauvegardes restaurables et les obligations de notification. La détection qualifie l'événement et déclenche la cellule de crise selon des seuils prédéfinis. Le confinement révoque les identités compromises, isole les systèmes, bloque les sources, désactive les clients OIDC ou entrées SPIRE, retire les clés de confiance et préserve les preuves avant toute opération destructive. L'éradication corrige la cause (secret codé en dur, politique trop large, image vulnérable, poste compromis), fait tourner tous les secrets exposés ou dérivés et nettoie les persistances. Le rétablissement restaure avec des identités neuves et vérifie que les anciennes valeurs sont refusées. Les leçons produisent une chronologie, des preuves, des actions correctives avec responsable et échéance, et une mise à jour des runbooks et des détections.

Le triage rapide tient en cinq questions : quel secret ou identité (type, version, propriétaire, dates), quel pouvoir (scopes, rôles, policies, capacité à créer d'autres secrets), où et pendant combien de temps il a fuité, quel usage depuis son émission, et quelles dépendances et quels délais de notification. Quelques mini-cas éclairent la démarche. Pour une clé privée de serveur exposée : révoquer le certificat, publier la CRL, émettre un nouveau couple, redéployer, vérifier l'absence d'épinglage et rechercher les connexions avec l'ancien certificat. Pour un access token volé : révoquer session et refresh token, ajouter le `jti` à une liste si l'architecture le permet, faire tourner le secret d'origine et analyser les appels API. Pour un root token Vault exposé : considérer tout le coffre comme compromis, révoquer le jeton, examiner l'audit, faire tourner les clés et secrets critiques, vérifier politiques et devices d'audit, restaurer une sauvegarde saine si la malveillance est avérée. Pour un dépôt public contenant des secrets : révoquer immédiatement tous les secrets concernés, même supprimés de l'historique, identifier les usages et ajouter un scan pré-commit. Pour une compromission de l'IdP : révoquer les sessions, faire tourner les clés de signature, examiner les clients et mappers ajoutés, réinitialiser les administrateurs et vérifier fédérations et webhooks. L'erreur de débutant est de supprimer les journaux ou redémarrer avant d'avoir copié les preuves : le confinement précède la remédiation, mais la préservation précède l'écrasement.

### 7.4 Break-glass, tabletop et preuve de maturité

Le **break-glass** est un accès d'urgence nominatif, activable sur approbation (idéalement deux personnes), à durée courte, journalisé de façon renforcée et systématiquement revu après usage. Les mots de passe et clés de secours sont conservés dans un coffre hors bande ou un HSM, avec une procédure de scellement et de descellement. Un compte partagé permanent, un mot de passe dans un wiki ou un root token Vault sans double contrôle ne sont pas du break-glass. Les **cérémonies de clés** doivent être scriptées, avec rôles définis, témoins, enregistrement des numéros de série et des empreintes, et quorum pour la restauration. Pour les clés HSM, testez la restauration sur un HSM de secours ou un environnement isolé et ne stockez pas les parts de quorum au même endroit. Ne conservez pas de root token actif : utilisez des jetons admin courts, des politiques minimales et un mécanisme de récupération documenté, par exemple les parts de descellement.

La **continuité** identifie les dépendances critiques (IdP, coffre, CA interne, DNS, SIEM, NTP), définit les objectifs de reprise et les modes dégradés. Un mode dégradé sans MFA doit rester exceptionnel, limité dans le temps et compensé par une surveillance humaine. Les sauvegardes doivent être chiffrées, isolées, immuables et testées par restauration ; pour Vault, sauvegardez le stockage et les clés de descellement ou de récupération séparément, car un seul fichier ne suffit pas à restaurer un cluster. Un exercice **tabletop** consiste à simuler sur table un scénario de crise sans impact sur la production, avec animateur, garde-temps et scribe. Trois scénarios représentatifs : une clé d'API de paiement fuitée dans un dépôt public (révoquer, chercher l'usage, évaluer les notifications, ajouter un scan de secrets), un certificat serveur expiré pendant une séance de marché (bascule vers un certificat de secours, vérification TLS complète, alertes à J-30, J-7 et J-1, test synthétique de renouvellement), et une compromission suspectée du coffre (isoler le Pod et le compte de service, préserver journaux et instantanés, révoquer jetons et baux, faire tourner les secrets lus, renforcer l'admission Kubernetes). Un bon débrief produit au moins une amélioration concrète et testée.

La **maturité** se mesure moins au nombre d'outils qu'à la capacité à répondre à quelques questions. Sait-on où sont tous les secrets et qui les possède ? Peut-on révoquer ou faire tourner un secret en moins d'une heure, sans coupure, un dimanche ? Peut-on prouver qui a accédé à quoi et quand ? A-t-on testé la restauration et la crise récemment ? Les exceptions ont-elles une date d'expiration et un propriétaire ? Sait-on détecter un usage anormal en moins de 24 heures ? Si la réponse à l'une de ces questions est non, c'est la priorité suivante. Un auditeur ou un régulateur ne demande pas seulement une politique signée : il veut voir la preuve d'application, les journaux, les tests de restauration, les exercices et les actions correctives suivies.

## 5. L'application

Reprenez les objectifs ci-dessus sur un cas réel ou un lab, notez les mesures et les pièges rencontrés, puis comparez avec le détail complet du chapitre.

## 6. La vérification

1. **Pourquoi la révocation d'un refresh token ne suffit-elle pas à invalider immédiatement un access token JWT déjà émis ?**
   - A. Parce qu'un access token JWT est autoporteur et vérifié hors ligne jusqu'à son expiration, sauf mécanisme de révocation/introspection.
   - B. Parce que les JWT ne sont jamais signés.
   - C. Parce que le refresh token est plus récent.
   - D. Parce que Keycloak ne gère pas la révocation.

2. **Quelle est la bonne séquence pour une fuite confirmée de secret ?**
   - A. Supprimer les logs, faire tourner le secret, communiquer.
   - B. Attendre la fin du trimestre pour changer le secret.
   - C. Confirmer le périmètre, préserver les preuves utiles, révoquer/faire tourner, chercher les usages malveillants et persistances, vérifier puis documenter.
   - D. Révoquer le secret uniquement, car la fuite est déjà publique.

3. **Pourquoi une rotation KEK nécessite-t-elle souvent un `rewrap` des DEK ?**
   - A. Parce que les données chiffrées ne peuvent plus être lues.
   - B. Parce que `rewrap` change les données en clair.
   - C. Parce que la nouvelle KEK doit être stockée dans Git.
   - D. Parce que les DEK sont enveloppées avec la KEK : changer la KEK sans ré-envelopper laisse les enveloppes liées à l'ancienne KEK.

4. **Quel contrôle est le plus pertinent pour un accès break-glass ?**
   - A. Un compte administrateur partagé avec mot de passe dans un wiki.
   - B. Une activation temporaire, approuvée par deux personnes, nominative, journalisée et revue après usage.
   - C. Un root token permanent stocké dans un fichier `.env`.
   - D. Un token sans expiration mais avec un nom explicite.

5. **Un journal d'audit local est modifiable par l'administrateur de la plateforme. Quel est le problème principal ?**
   - A. Il consomme trop de disque.
   - B. Il n'est pas lisible par les applications.
   - C. En cas de compromission du compte admin, l'attaquant peut effacer ou altérer ses traces, ce qui détruit la valeur d'enquête et de preuve.
   - D. Il ne contient pas les secrets en clair.

<details><summary>Réponses</summary>

1. **A.** Le JWT d'accès est validé localement par l'API jusqu'à son `exp`. Pour une invalidation immédiate, il faut une liste de révocation, une introspection, des durées très courtes ou une liaison au client ; la révocation du refresh token empêche seulement d'obtenir de nouveaux jetons.
2. **C.** On qualifie et on préserve les preuves avant qu'elles ne disparaissent, puis on révoque/rotat, on chasse les usages malveillants et persistances, et on rétablit avec des identités neuves. Supprimer les logs ou attendre aggrave l'incident.
3. **D.** Une enveloppe chiffrée contient une DEK protégée par la KEK. Si la KEK change, il faut ré-envelopper les DEK avec la nouvelle KEK (`rewrap`), sinon les anciennes enveloppes restent dépendantes de l'ancienne KEK. Les données en clair ne sont pas modifiées par le rewrap.
4. **B.** Le break-glass doit être exceptionnel, nominatif, temporaire, à double contrôle, tracé et révocable/revu. Un compte partagé permanent ou un root token stocké en clair contredit le principe.
5. **C.** Une journalisation sans intégrité ni séparation des rôles peut être altérée ou effacée par l'attaquant, en particulier s'il obtient les droits d'administration. La centralisation immuable et l'horodatage fiable sont des exigences de preuve, pas un luxe.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
## 7.0 Comprendre les concepts

> **Prérequis et vocabulaire**
> - **Sujets à maîtriser** : modules 2 (PKI/TLS), 3 (Vault), 4 (SPIFFE/SPIRE), 5 (KMS/HSM), 6 (OIDC/JWT).
> - **Objectif** : exploiter dans la durée les identités et les secrets : inventaire, rotation sans coupure, journalisation exploitable, réponse à incident, exercices de crise et preuves d'audit pour un environnement financier.

| Terme | Définition précise | Piège ou confusion fréquente |
|---|---|---|
| Cycle de vie | Émission → distribution → utilisation → rotation → révocation → destruction, avec propriétaire et durée de vie documentés. | Croire qu'un secret créé et déployé est terminé ; sans propriétaire ni date d'expiration, il devient dette technique et risque. |
| Rotation | Remplacement d'un secret ou d'une clé par une nouvelle valeur, avec transition contrôlée des consommateurs. | « Rotation » n'est pas « suppression » : si tous les clients ne rechargent pas, la rotation coupe le service. |
| Rekey / rewrap | Rechiffrer des données ou des clés encapsulées avec une nouvelle clé sans changer les données en clair. | Rechiffrer la KEK ne change pas les DEK ; il faut `rewrap` les enveloppes ou faire tourner la KEK cible. |
| Révocation | Invalidation explicite d'un secret, d'un certificat ou d'un jeton avant sa date d'expiration. | Révoquer dans Vault ne met pas à jour la CRL d'une CA, et révoquer un refresh token n'annule pas les access tokens JWT déjà émis. |
| Crypto-shredding | Destruction de la clé de déchiffrement pour rendre les données chiffrées inexploitables. | Ne détruit pas les sauvegardes ou répliques qui contiennent encore la clé ; la preuve de destruction doit couvrir tous les supports. |
| Break-glass | Procédure d'accès d'urgence, exceptionnelle, tracée et révocable après usage. | Compte partagé permanent, mot de passe dans un wiki ou root token Vault sans double contrôle : ce n'est pas du break-glass. |
| Double contrôle / séparation des duties | Deux personnes ou deux rôles doivent coopérer pour une opération critique ; personne ne cumule demande et validation. | « Deux regards » sans trace ni impossibilité technique de contournement n'est qu'une convention sociale. |
| Cérémonie de clés | Procédure formalisée de génération, sauvegarde et activation de clés critiques (CA racine, HSM, root token) en présence de témoins. | Improviser la cérémonie en visio sans script, sans quorum et sans journal des opérations rend la preuve d'audit inutilisable. |
| Journal d'audit | Trace horodatée, attribuable et idéalement infalsifiable des événements de sécurité. | Un journal local modifiable par l'attaquant, sans NTP ni centralisation, ne vaut presque rien en incident. |
| SIEM / détection | Collecte, corrélation et alerte sur les événements ; règles et seuils testés. | Tout journaliser sans alerter n'est pas de la détection ; alerter sans procédure de tri n'est pas une réponse. |
| MTTD / MTTR | Temps moyen de détection / de remédiation. | Optimiser le MTTR en supprimant les preuves ou en rotatant à l'aveugle sans comprendre l'accès initial. |
| Blast radius | Ensemble des systèmes, données et identités impactés par la compromission d'un secret. | Un jeton très privilégié avec durée longue transforme une fuite mineure en compromission complète. |
| Agilité cryptographique | Capacité à changer d'algorithme, de taille de clé, de fournisseur sans réécrire les applications. | Attendre la dépréciation d'un algorithme pour découvrir que la clé est codée en dur dans dix services. |
| RPO / RTO | Perte de données maximale acceptable / temps de restauration cible. | Sauvegarder un Vault scellé ou un HSM sans avoir testé la restauration ne garantit ni RPO ni RTO. |
| DORA / NIS2 / ISO 27001 | Cadres européens/réglementaires et normatifs de gestion des risques TIC, incidents, continuité, tiers. | La conformité documentaire n'est pas la sécurité opérationnelle : un runbook jamais testé ne protège personne. |
| Tabletop | Exercice de simulation sur table d'un scénario de crise, sans impact sur la production. | Exercice qui se limite à « on appelle le RSSI » sans chronologie, décisions, preuves ni actions correctives. |

**Analogie.** Exploiter des identités et des clés, c'est entretenir le réseau électrique d'une salle de marché : les câbles (certificats, jetons, clés) ont une durée de vie, des disjoncteurs (rotations, révocations), des compteurs (audit) et des procédures de coupure d'urgence (break-glass). On ne change pas un transformateur en pleine séance sans plan de bascule ; on ne découvre pas le plan de secours le jour de la panne. Le journal d'audit est la boîte noire : il doit survivre à l'accident et permettre de comprendre ce qui s'est passé.

**Criticité hedge fund.** Une compromission d'identité peut mener à des ordres non autorisés, une exfiltration de positions ou de données clients, un mouvement de fonds, ou une altération de référentiels de risque. Les régulateurs attendent une gouvernance des risques TIC, une classification et une notification des incidents majeurs, une continuité testée et une gestion des tiers. La différence entre un incident contenu et une crise systémique tient souvent à quelques heures : savoir quel jeton a fuité, quelles API il pouvait appeler, comment le révoquer et comment le prouver.

## 7.1 Cycle de vie et inventaire

Un secret sans inventaire est un secret sans contrôle. Pour chaque actif, documentez :

- **Identité/secret** : certificat, clé privée, mot de passe, token, clé API, DEK/KEK, identité SPIFFE, client OIDC.
- **Propriétaire métier et technique** : qui répond en cas de compromission, qui valide la rotation.
- **Emplacement** : coffre, HSM, KMS, Kubernetes Secret, CI/CD, poste de travail, variable d'environnement, code.
- **Consommateurs** : quels services, quels environnements, quelles machines ; nombre d'instances et mécanisme de rechargement.
- **Criticité et données protégées** : trading, règlement, reporting réglementaire, RH, lab.
- **Durée de vie et politique de rotation** : 24 h pour un secret dynamique, 90 jours pour un certificat interne, 1 an pour un certificat public, etc.
- **Procédure de révocation** : commande exacte, délai de propagation, dépendances (CRL, JWKS, cache, sessions).
- **Sauvegarde/restauration** : où sont les clés de sauvegarde, qui peut les restaurer, dernier test de restauration.

**Indicateurs utiles** : pourcentage de secrets sous gestion centralisée, âge médian et âge maximal des clés, taux de rotation automatique réussie, nombre de secrets détectés hors coffre, temps médian de révocation, nombre de certificats expirant sous 30 jours, nombre d'accès break-glass et durée de vie des exceptions.

**Découverte** : scannez les dépôts et images pour les secrets accidentellement commités, les fichiers de configuration et les variables d'environnement ; inventoriez les certificats via les points de terminaison TLS et les journaux de transparence lorsque c'est pertinent ; interrogez les API des coffres, des clusters et des fournisseurs cloud. Un secret trouvé dans Git est compromis : le retirer de l'historique ne suffit pas, il faut le révoquer et le remplacer.

## 7.2 Rotation sans coupure et révocation

### Patterns de rotation

1. **Rotation à double clé / période de recouvrement** : émettre la nouvelle clé, la distribuer, vérifier que tous les consommateurs l'utilisent, puis révoquer l'ancienne après la fenêtre de transition. Pour les secrets symétriques (clés API), accepter temporairement les deux valeurs côté serveur.
2. **Identités éphémères** : préférer des identités courtes (SVID SPIRE, tokens Vault dynamiques, ServiceAccount tokens projetés, clés de courte durée) plutôt qu'une rotation manuelle. La meilleure rotation est celle qui est automatique et fréquente.
3. **Rotation côté client et côté serveur** : pour un certificat, le serveur présente le nouveau certificat et la chaîne ; les clients doivent faire confiance à la nouvelle chaîne et ne pas épingler une feuille ou une clé privée.
4. **Rotation KEK/DEK** : faire tourner la KEK, ré-envelopper les DEK (`rewrap`), puis faire tourner les DEK et rechiffrer progressivement les données si nécessaire. Conservez les anciennes versions le temps de la migration.
5. **Rotation des secrets de signature OIDC/JWT** : publier la nouvelle clé dans le JWKS avant de signer avec, accepter les anciennes clés pendant la durée de vie maximale des jetons, puis retirer les anciennes clés.
6. **Rotation des accès humains** : mot de passe + MFA, clés SSH, tokens d'API personnels, sessions IdP. La rotation d'un mot de passe ne révoque pas toujours les sessions existantes : prévoir la révocation des sessions et des refresh tokens.

### Runbook A : Rotation d'un certificat TLS serveur

```text
1. Vérifier l'échéance et l'empreinte du certificat en service :
   openssl s_client -connect api.interne:443 -servername api.interne </dev/null 2>/dev/null \
     | openssl x509 -noout -subject -issuer -dates -fingerprint -sha256
2. Émettre le nouveau certificat avec la même identité (SAN, usages) et la même chaîne de confiance.
3. Déployer sur une instance pilote, recharger le service (ex. nginx -s reload, systemctl reload).
4. Vérifier localement et à distance :
   openssl s_client -connect api.interne:443 -servername api.interne -verify_return_error </dev/null
   echo | openssl s_client -connect api.interne:443 -servername api.interne 2>/dev/null \
     | openssl x509 -noout -dates -fingerprint -sha256
5. Déployer progressivement sur le reste du parc ; surveiller les erreurs TLS et les logs clients.
6. Après la fenêtre de recouvrement, révoquer l'ancien certificat si la politique l'exige, mettre à jour la CRL/OCSP.
7. Vérifier que les clients qui épinglaient l'ancien certificat ont été migrés ; sinon, décider d'un plan de sortie.
```

`-verify_return_error` transforme une alerte de vérification en échec explicite : c'est le bon réflexe pour un test de reconnaissance. Ne testez pas seulement le numéro de série ou la date : vérifiez SAN, chaîne, usage et révocation.

### Runbook B : Rotation d'un secret ou d'une clé dans un KMS/Vault

```text
1. Identifier le secret, ses versions, ses consommateurs et la politique d'accès.
2. Créer une nouvelle version ou une nouvelle clé nommée (ne pas écraser sans période de recouvrement).
3. Mettre à jour les consommateurs ou recharger leurs identités ; tester en lecture et en écriture.
4. Pour un chiffrement enveloppe : re-envelopper les DEK avec transit/rewrap, puis vérifier un déchiffrement témoin.
5. Révoquer ou désactiver l'ancienne version après la fenêtre de recouvrement ; alerter sur toute utilisation résiduelle.
6. Mettre à jour l'inventaire (date, version, propriétaire) et journaliser l'opération.
```

Commandes utiles (adaptions selon votre moteur, Vault ou OpenBao) :

```bash
# Inspection des versions et métadonnées d'une clé Transit
vault read transit/keys/envelope

# Ré-enveloppement d'une DEK existante avec la KEK courante
vault write -field=ciphertext transit/rewrap/envelope ciphertext="$OLD_WRAPPED"

# Révocation d'un lease dynamique (identifiant fourni par la lecture du rôle)
vault lease revoke "$LEASE_ID"

# Vérification de la configuration d'audit
vault audit list
```

**Erreur classique** : faire tourner la clé mais oublier les sauvegardes, les caches, les files d'attente ou les jobs planifiés qui détiennent encore l'ancienne valeur. La rotation doit être testée de bout en bout sur un environnement de recette, avec un plan de retour arrière pour la période de transition (pas pour ressusciter une clé compromise).

### Révocation en urgence

En cas de fuite avérée ou fortement suspectée :

1. **Confirmer le périmètre** : quel secret, quelle version, quelles permissions, quelle date d'émission, quels journaux d'utilisation.
2. **Révoquer d'abord, préserver les preuves ensuite** : désactiver le secret dans le coffre, révoquer les sessions/refresh tokens, retirer la clé de confiance, publier une CRL, invalider les identités compromises. Si une investigation forensique est nécessaire, copiez les journaux et snapshots avant qu'ils ne soient écrasés.
3. **Faire tourner ce qui a été exposé**, y compris les secrets dérivés (un jeton d'accès volé peut avoir permis de créer d'autres secrets).
4. **Chercher l'usage malveillant** : appels inhabituels, nouvelles clés, nouveaux clients OIDC, modifications de politiques, accès aux sauvegardes.
5. **Durcir et vérifier** : la nouvelle valeur fonctionne, l'ancienne est refusée, la révocation est effective sur tous les consommateurs, l'incident est documenté.

> **En production / hedge fund** : pour les clés racine, les clés HSM et les accès administrateur de coffre, appliquez le principe des deux personnes, des fenêtres d'accès courtes, des approbations hors bande et une journalisation infalsifiable. Testez la révocation d'urgence au moins une fois par an ; une procédure non testée sera découverte trop tard.

## 7.3 Audit, journalisation et détection

### Ce qu'il faut journaliser

- **Émission et cycle de vie** : création, activation, rotation, révocation, désactivation, expiration imminente, modification de politique ou de rôle.
- **Authentification et autorisation** : succès/échec, facteur MFA utilisé, `sub`/`client_id`, source réseau, resource et action, décision d'autorisation, motif de refus.
- **Opérations sensibles** : déchiffrement, signature, lecture de secrets, modification de clés, changement de politique, scellement/déscellement, utilisation de break-glass, création de jetons admin.
- **Système** : redémarrages, sauvegardes, échecs de réplication, dérive d'horloge, health checks, saturation.

**Ne journalisez jamais** : mots de passe en clair, clés privées, tokens complets, codes d'autorisation, numéros de carte ou données clients sensibles. Un identifiant de jeton tronqué ou un `jti` peut suffire pour la corrélation.

### Propriétés d'un journal exploitable

- **Horodatage fiable** via NTP et fuseau UTC.
- **Attribution** : utilisateur, service, IP, identifiant de requête, version du secret.
- **Centralisation** en écriture quasi temps réel vers un stockage que l'attaquant ne peut pas modifier avec les mêmes droits ; idéalement WORM/immutable et chiffré.
- **Rétention** alignée sur les obligations légales et la politique interne : souvent plusieurs mois en ligne pour la détection, plusieurs années en archive pour les enquêtes ; vérifiez DORA, NIS2, les règles locales et les exigences de conservation.
- **Contrôle d'accès** : les administrateurs de la plateforme ne doivent pas pouvoir supprimer leurs propres traces sans laisser de trace ni nécessiter une approbation.
- **Qualité** : pas de secrets, pas de doublons massifs, format stable, corrélation par identifiant de requête.

### Détections recommandées

- Pic de refus d'accès (403) sur des secrets ou des rôles, ou échecs de validation JWT par audience/émetteur.
- Utilisation d'un secret depuis une source réseau ou un compte de service inattendu.
- Création de nouveaux tokens admin, de nouvelles clés de signature, de nouveaux clients OIDC ou de nouvelles entrées SPIRE.
- Accès à des sauvegardes de coffre, lecture d'un grand nombre de secrets, volume de déchiffrement anormal.
- Break-glass hors fenêtre annoncée, absence d'approbation secondaire, révocation oubliée après incident.
- Certificats expirant sous 30 jours sans rotation planifiée, erreurs TLS en hausse, rotation en échec répétée.
- Enrichissez les alertes avec le propriétaire de l'actif et un lien vers le runbook ; une alerte sans actionnable ni propriétaire est du bruit.

### Exemple d'événement d'audit Vault/OpenBao

```json
{
  "type": "response",
  "timestamp": "2026-12-28T09:15:02Z",
  "auth": {"client_token": "hmac:...", "accessor": "hmac:...", "display_name": "app-payments", "policies": ["payments-enc"]},
  "request": {"method": "POST", "path": "transit/encrypt/envelope", "remote_address": "10.20.0.15"},
  "response": {"status": 403, "error": "permission denied"}
}
```

Lecture pas à pas : le jeton est remplacé par un HMAC, pas exposé ; le chemin, la méthode, l'adresse et le statut permettent de détecter une tentative d'accès hors politique. Un 403 isolé est peut-être une erreur de configuration ; une série depuis une source inconnue est un signal d'alerte.

## 7.4 Réponse à incident identité et secrets

### Phases opérationnelles

1. **Préparation** : inventaire, runbooks, contacts, canaux de crise hors bande, accès de secours testés, sauvegardes restaurables, définitions de sévérité et obligations de notification.
2. **Détection et qualification** : que s'est-il passé, quel actif, quelle preuve, est-ce confirmé ou suspecté, quelles données/opérations sont à risque, faut-il notifier ? Déclenchez la cellule de crise selon les seuils et les obligations réglementaires (par exemple DORA) sans improviser les délais : ils doivent être dans le runbook et validés avec la conformité.
3. **Confinement** : révoquer les identités compromises, isoler les systèmes, bloquer les sources, désactiver les clients OIDC/entrées SPIRE, retirer les clés de confiance, couper les accès de secours si nécessaire. Préservez les preuves (logs, snapshots, images) avant les opérations destructrices.
4. **Éradication** : corriger la cause (secret codé en dur, politique trop large, image vulnérable, poste compromis), faire tourner tous les secrets exposés ou dérivés, patcher, nettoyer les persistances (clés ajoutées, comptes créés, webhooks, tokens).
5. **Rétablissement** : restaurer les services avec des identités neuves, vérifier l'intégrité, surveiller une période renforcée, confirmer que les anciennes valeurs sont refusées.
6. **Leçons** : chronologie, décisions, preuves, coûts, actions correctives avec responsable et échéance ; mise à jour des runbooks, des détections et des tests. Un post-mortem sans action suivie n'améliore rien.

### Triage rapide : les cinq questions

1. **Quel secret/identité ?** Type, version, propriétaire, date de création et d'expiration.
2. **Quel pouvoir ?** Scopes, rôles, politiques, données accessibles, capacité à créer d'autres secrets ou à élever ses privilèges.
3. **Où a-t-il fuité et pendant combien de temps ?** Dépôt public, logs, poste, image, ticket, email, tiers.
4. **Quel usage depuis l'émission ?** Journaux du coffre, de l'IdP, de l'API, du cloud, du SIEM ; recherchez aussi les créations de ressources.
5. **Quelles dépendances et quels délais ?** Qui doit être prévenu, quelles obligations réglementaires, quel plan de bascule, quel risque de coupure.

### Mini-cas

- **Clé privée de certificat serveur exposée** : révoquer le certificat, publier la CRL, émettre un nouveau couple, redéployer, vérifier que les clients ne font pas de pinning de l'ancienne clé, rechercher des connexions avec l'ancien certificat.
- **Access token volé** : réduire la durée de vie ne suffit pas pour le jeton déjà émis ; révoquer la session/refresh token, ajouter le `jti` à une liste de révocation si l'architecture le permet, faire tourner le secret d'origine s'il a été obtenu par ce biais, analyser les appels API.
- **Root token Vault exposé** : considérer tout le coffre comme compromis ; révoquer le root token, examiner l'audit, faire tourner les clés critiques et les secrets qui auraient pu être lus, vérifier les politiques et les devices d'audit, restaurer depuis une sauvegarde saine si la malveillance est avérée. Le root token ne doit pas exister en usage courant.
- **Dépôt Git public contenant des secrets** : révoquer immédiatement tous les secrets concernés (même supprimés de l'historique), identifier les usages, nettoyer l'historique si nécessaire, ajouter un scan pré-commit/CI, sensibiliser.
- **Compromission de l'IdP** : révoquer les sessions, faire tourner les clés de signature, examiner les clients et mapper ajoutés, réinitialiser les admins, activer des contrôles renforcés, vérifier les fédérations et webhooks.

> **Erreur de débutant** : supprimer les journaux ou redémarrer les services avant d'avoir copié les preuves, ou faire tourner les clés sans chercher les persistances créées par l'attaquant. Le confinement doit précéder la remédiation, mais la préservation des preuves doit précéder l'écrasement.

## 7.5 Break-glass, double contrôle et continuité

- **Accès d'urgence** : comptes nominatifs, activation sur approbation (idéalement deux personnes), durée courte, journalisation renforcée, revue systématique après usage. Les mots de passe et clés de secours sont conservés dans un coffre hors bande ou un HSM, avec procédure de scellement et de descellement.
- **Cérémonies de clés** : scriptées, avec rôles définis, témoins, enregistrement des numéros de série et des empreintes, quorum pour la restauration. Pour les clés HSM, testez la restauration sur un HSM de secours ou un environnement isolé ; ne stockez pas les parts de quorum au même endroit.
- **Root token / comptes de secours** : ne pas conserver de root token actif. Utilisez des tokens admin à durée courte, des politiques minimales et un mécanisme de récupération documenté (par exemple parts de descellement). Vérifiez que la perte de deux administrateurs ne bloque pas la production.
- **Sauvegardes** : chiffrées, isolées, immuables, testées par restauration. Pour Vault, sauvegardez le stockage et les clés de descellement/recovery keys séparément ; sauvegarder un seul fichier ne suffit pas à restaurer un cluster.
- **Continuité** : identifiez les dépendances critiques (IdP, Vault, CA interne, DNS, SIEM, NTP). Définissez RTO/RPO, modes dégradés et procédures de bascule. Un mode dégradé sans MFA doit être exceptionnel, limité dans le temps et compensé par une surveillance humaine.

## 7.6 Tabletop : exercices sans impact production

Les exercices suivants se font sur table, avec les équipes sécurité, plateforme, trading/back-office et conformité. Désignez un animateur, un garde-temps et un scribe ; notez les décisions et les écarts.

### Scénario 1 : Fuite d'une clé API de paiement dans un dépôt public

**Contexte** : à 09:10, un scanner externe alerte qu'un fichier `.env` a été poussé sur un dépôt public il y a 40 minutes. Il contient une clé API de l'API de paiement, un jeton OIDC de service et l'URL interne du coffre.

**Questions** : quelles hypothèses de compromission posez-vous ? Quelles preuves demandez-vous en premier ? Quelles actions dans les 15 premières minutes ? Comment vérifier si la clé a été utilisée ? Qui prévenir (interne, tiers, régulateur) et sur quelle base ? Quel est le risque de coupure si vous révoquez immédiatement la clé ? Quelles mesures empêchent la récidive ?

**Points attendus** : révocation/rotation immédiate des deux secrets, recherche d'usage dans les logs API et du fournisseur, vérification des créations de bénéficiaires ou d'ordres, préservation des preuves, communication via canal hors bande, évaluation des obligations de notification, scan de secrets en CI, politique de propriété des dépôts. Erreur fréquente à discuter : se contenter de supprimer le commit.

### Scénario 2 : Certificat serveur expiré pendant une séance de marché

**Contexte** : le certificat d'un portail de reporting réglementaire expire à 08:30 ; le renouvellement automatique a échoué la veille à cause d'un quota ACME, mais personne n'a lu l'alerte.

**Questions** : quel est l'impact immédiat ? Quelle est la procédure de secours pour émettre un certificat en urgence (CA interne, certificat de secours, bascule vers une autre région) ? Comment vérifier la chaîne et la révocation ? Comment communiquer aux utilisateurs et au régulateur si le reporting est retardé ? Comment rendre les alertes exploitables et tester le renouvellement ? Quelles métriques auraient détecté le problème 24 h avant ?

**Points attendus** : bascule vers un certificat de secours pré-provisionné ou une CA de secours, validation TLS complète, surveillance des échéances à J-30/J-7/J-1, test synthétique de renouvellement, alerte avec propriétaire et runbook, post-mortem sans blâme individuel, correction du quota et de la capacité de secours. À discuter : l'urgence ne justifie pas de désactiver la vérification TLS ni de déployer une clé privée dans un canal non sécurisé.

### Scénario 3 : Compromission suspectée du coffre de secrets

**Contexte** : à 02:20, une alerte SIEM montre un volume anormal de lectures de secrets par le compte de service `ci-runner`, et une création de token admin. Le compte de service utilise normalement un jeton courte durée depuis un pod ; le pod a été recréé avec une image non signée.

**Questions** : comment qualifier la compromission ? Quelles preuves collecter avant rotation ? Quels secrets considérer comme exposés ? Comment contenir sans casser la CI ni les déploiements en cours ? Faut-il révoquer le root token et les clés du coffre ? Comment restaurer la confiance ? Quelles notifications et quels délais ?

**Points attendus** : isoler le pod et le compte de service, préserver logs/audit/snapshots, révoquer les tokens et leases émis, examiner toutes les lectures et écritures de politiques, faire tourner les secrets lus, vérifier les devices d'audit et les sauvegardes, renforcer l'admission Kubernetes (images signées, politiques réseau), révoquer les accès de secours si nécessaire. Discuter du risque de rotation en aveugle : on peut casser la production sans avoir compris la persistance.

**Débrief commun** : pour chaque scénario, listez ce qui a bien fonctionné, les informations manquantes, les décisions prises trop tard, les runbooks à mettre à jour et les actions avec propriétaire et date. Un tabletop réussi produit au moins une amélioration concrète et testée.

## 7.7 Maturité, contrôle et preuve

Un programme identités/secrets mature se mesure moins au nombre d'outils qu'à la capacité à répondre à ces questions :

- **Sait-on où sont tous les secrets et qui les possède ?** Si non, prioriser la découverte et l'inventaire.
- **Peut-on révoquer ou faire tourner un secret en moins d'une heure, sans coupure, un dimanche ?** Si non, automatiser et tester.
- **Peut-on prouver qui a accédé à quoi et quand ?** Si non, améliorer l'audit, l'horodatage et la centralisation.
- **A-t-on testé la restauration et la crise récemment ?** Si non, planifier un exercice et corriger les écarts.
- **Les exceptions ont-elles une date d'expiration et un propriétaire ?** Si non, les secrets statiques et les accès permanents prolifèrent.
- **Sait-on détecter une utilisation anormale en moins de 24 h ?** Si non, définir des cas d'usage, des seuils et une astreinte.

> **À savoir expliquer** : la différence entre rotation et révocation, entre journalisation et détection, entre conformité documentaire et capacité réelle de réponse. Un auditeur ou un régulateur ne demande pas seulement une politique signée : il veut voir la preuve d'application, les journaux, les tests de restauration, les exercices et les actions correctives suivies.

## 7.8 Quiz

1. **Pourquoi la révocation d'un refresh token ne suffit-elle pas à invalider immédiatement un access token JWT déjà émis ?**
   - A. Parce qu'un access token JWT est autoporteur et vérifié hors ligne jusqu'à son expiration, sauf mécanisme de révocation/introspection.
   - B. Parce que les JWT ne sont jamais signés.
   - C. Parce que le refresh token est plus récent.
   - D. Parce que Keycloak ne gère pas la révocation.

2. **Quelle est la bonne séquence pour une fuite confirmée de secret ?**
   - A. Supprimer les logs, faire tourner le secret, communiquer.
   - B. Attendre la fin du trimestre pour changer le secret.
   - C. Confirmer le périmètre, préserver les preuves utiles, révoquer/faire tourner, chercher les usages malveillants et persistances, vérifier puis documenter.
   - D. Révoquer le secret uniquement, car la fuite est déjà publique.

3. **Pourquoi une rotation KEK nécessite-t-elle souvent un `rewrap` des DEK ?**
   - A. Parce que les données chiffrées ne peuvent plus être lues.
   - B. Parce que `rewrap` change les données en clair.
   - C. Parce que la nouvelle KEK doit être stockée dans Git.
   - D. Parce que les DEK sont enveloppées avec la KEK : changer la KEK sans ré-envelopper laisse les enveloppes liées à l'ancienne KEK.

4. **Quel contrôle est le plus pertinent pour un accès break-glass ?**
   - A. Un compte administrateur partagé avec mot de passe dans un wiki.
   - B. Une activation temporaire, approuvée par deux personnes, nominative, journalisée et revue après usage.
   - C. Un root token permanent stocké dans un fichier `.env`.
   - D. Un token sans expiration mais avec un nom explicite.

5. **Un journal d'audit local est modifiable par l'administrateur de la plateforme. Quel est le problème principal ?**
   - A. Il consomme trop de disque.
   - B. Il n'est pas lisible par les applications.
   - C. En cas de compromission du compte admin, l'attaquant peut effacer ou altérer ses traces, ce qui détruit la valeur d'enquête et de preuve.
   - D. Il ne contient pas les secrets en clair.

<details><summary>Réponses</summary>

1. **A.** Le JWT d'accès est validé localement par l'API jusqu'à son `exp`. Pour une invalidation immédiate, il faut une liste de révocation, une introspection, des durées très courtes ou une liaison au client ; la révocation du refresh token empêche seulement d'obtenir de nouveaux jetons.
2. **C.** On qualifie et on préserve les preuves avant qu'elles ne disparaissent, puis on révoque/rotat, on chasse les usages malveillants et persistances, et on rétablit avec des identités neuves. Supprimer les logs ou attendre aggrave l'incident.
3. **D.** Une enveloppe chiffrée contient une DEK protégée par la KEK. Si la KEK change, il faut ré-envelopper les DEK avec la nouvelle KEK (`rewrap`), sinon les anciennes enveloppes restent dépendantes de l'ancienne KEK. Les données en clair ne sont pas modifiées par le rewrap.
4. **B.** Le break-glass doit être exceptionnel, nominatif, temporaire, à double contrôle, tracé et révocable/revu. Un compte partagé permanent ou un root token stocké en clair contredit le principe.
5. **C.** Une journalisation sans intégrité ni séparation des rôles peut être altérée ou effacée par l'attaquant, en particulier s'il obtient les droits d'administration. La centralisation immuable et l'horodatage fiable sont des exigences de preuve, pas un luxe.

</details>
<!-- DETAIL:FIN -->
