# Annexe B : Checklists et modèles

<!-- ESSENTIEL:DEBUT -->
## En bref

Ces modèles sont conçus pour être copiés dans un dépôt de documentation, adaptés à votre organisation et utilisés en revue. Une case cochée doit pouvoir être prouvée par un test, un journal, un fichier ou une capture datée. Les exemples sont génériques et ne remplacent pas une analyse de risque validée. - [ ] Une politique de certification approuvée définit les usages, durées, identités, autorités et responsabilités.
- [ ] Chaque autorité (racine, intermédiaire) a un propriétaire, une procédure de cérémonie et un plan de continuité.
- [ ] La racine est protégée (HSM ou air-gapped), hors ligne quand c'est possible, avec sauvegardes chiffrées et quorum.
- [ ] Une CA intermédiaire par usage/environnement ; durée de vie de l'intermédiaire supérieure à celle des entités mais limitée.
- [ ] Les certificats d'entité ont une durée courte alignée sur l'automatisation (jours/semaines pour l'interne, 90 jours ou moins pour l'externe si possible).
- [ ] Les extensions sont explicites : `CA:TRUE` et contraintes pour les CA, `CA:FALSE` pour les entités, `keyUsage` et `extendedKeyUsage` adaptés, `SAN` complet.
- [ ] Aucun certificat n'utilise le CN seul comme identité moderne ; le SAN contient tous les noms nécessaires.
- [ ] Les certificats serveur ne portent pas `clientAuth` sans besoin justifié, et inversement.
- [ ] Les clés privées sont générées localement ou dans un module cryptographique, jamais transmises par email/chat.
- [ ] La révocation est testée (CRL/OCSP ou suppression d'identité) et les clients appliquent réellement le contrôle.
- [ ] Une procédure d'urgence permet d'émettre et déployer un certificat en moins d'une heure.
- [ ] La supervision alerte sur les expirations (30/14/7 jours) et les échecs de renouvellement.
- [ ] Les certificats sont inventoriés (empreinte, sujet, SAN, émetteur, expiration, propriétaire, consommateurs).

## Parcours du chapitre

- B.1 Baseline PKI et certificats
- B.2 Gestion des secrets et des clés
- B.3 Revue de configuration OIDC / OAuth 2.0
- B.4 Kubernetes et identités de charge
- B.5 Checklist de rotation
- B.6 Modèle de runbook d'incident identité/secrets
- B.7 Break-glass et cérémonie de clés
- B.8 Audit et détection
- B.9 Modèle de menace simplifié
- B.10 Revue d'architecture : grille de passage
- B.11 Grille de débrief de tabletop
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Ces modèles sont conçus pour être copiés dans un dépôt de documentation, adaptés à votre organisation et utilisés en revue. Une case cochée doit pouvoir être prouvée par un test, un journal, un fichier ou une capture datée. Les exemples sont génériques et ne remplacent pas une analyse de risque validée.

## B.1 Baseline PKI et certificats

### Gouvernance

- [ ] Une politique de certification approuvée définit les usages, durées, identités, autorités et responsabilités.
- [ ] Chaque autorité (racine, intermédiaire) a un propriétaire, une procédure de cérémonie et un plan de continuité.
- [ ] La racine est protégée (HSM ou air-gapped), hors ligne quand c'est possible, avec sauvegardes chiffrées et quorum.
- [ ] Une CA intermédiaire par usage/environnement ; durée de vie de l'intermédiaire supérieure à celle des entités mais limitée.
- [ ] Les certificats d'entité ont une durée courte alignée sur l'automatisation (jours/semaines pour l'interne, 90 jours ou moins pour l'externe si possible).
- [ ] Les extensions sont explicites : `CA:TRUE` et contraintes pour les CA, `CA:FALSE` pour les entités, `keyUsage` et `extendedKeyUsage` adaptés, `SAN` complet.
- [ ] Aucun certificat n'utilise le CN seul comme identité moderne ; le SAN contient tous les noms nécessaires.
- [ ] Les certificats serveur ne portent pas `clientAuth` sans besoin justifié, et inversement.
- [ ] Les clés privées sont générées localement ou dans un module cryptographique, jamais transmises par email/chat.
- [ ] La révocation est testée (CRL/OCSP ou suppression d'identité) et les clients appliquent réellement le contrôle.
- [ ] Une procédure d'urgence permet d'émettre et déployer un certificat en moins d'une heure.
- [ ] La supervision alerte sur les expirations (30/14/7 jours) et les échecs de renouvellement.
- [ ] Les certificats sont inventoriés (empreinte, sujet, SAN, émetteur, expiration, propriétaire, consommateurs).

### Diagnostics courants

| Symptôme | Vérifications |
|---|---|
| `unable to get local issuer certificate` | Chaîne incomplète, intermédiaire non envoyé, mauvaise racine côté client. |
| `certificate has expired` | Date système, vrai expiration, chaîne contenant un intermédiaire expiré. |
| Erreur de nom | SAN absent, mauvais nom, IP/VIP, `localhost` vs FQDN. |
| `unable to verify the first certificate` | Intermédiaire non fourni ou truststore incomplet. |
| `certificate revoked` | CRL/OCSP à jour, mauvais numéro de série, CRL signée par le bon émetteur. |
| Handshake mTLS échoue | Certificat client absent, CA cliente non chargée, EKU `clientAuth` manquant. |

## B.2 Gestion des secrets et des clés

- [ ] Inventaire des secrets : propriétaire, usage, emplacement, consommateurs, criticité, rotation, révocation.
- [ ] Aucun secret en clair dans Git, image conteneur, ticket, wiki, configuration non protégée ou log.
- [ ] Un coffre central (Vault/OpenBao/KMS cloud) est la source de vérité ; les configurations locales ne contiennent que des références ou des secrets éphémères.
- [ ] Authentification des charges au coffre par identité forte (AppRole avec secret zero protégé, Kubernetes/JWT fédéré, SVID), pas par token statique partagé.
- [ ] Politiques par chemin et par action ; pas de root token en usage courant ; tokens admin à durée courte.
- [ ] Secrets dynamiques privilégiés lorsqu'ils existent (bases de données, PKI, cloud) plutôt que mots de passe statiques.
- [ ] Chiffrement au repos des sauvegardes du coffre et test de restauration documenté.
- [ ] Rotation automatisée avec période de recouvrement, test de rechargement et indicateur de succès.
- [ ] Révocation d'urgence testée et documentée (commande, délai, dépendances).
- [ ] Séparation des rôles : celui qui chiffre n'est pas forcément celui qui déchiffre ; l'administrateur de clé n'est pas l'utilisateur des données.
- [ ] Journal d'audit activé, centralisé, protégé en intégrité, sans secrets en clair.
- [ ] Clés HSM : sauvegardes chiffrées, quorum, inventaire des clés, algorithmes et dates d'expiration.

### Modèle de politique Transit minimale (exemple)

```hcl
# Service de chiffrement : uniquement encrypt
path "transit/encrypt/positions" {
  capabilities = ["update"]
}
```

```hcl
# Service de lecture : uniquement decrypt
path "transit/decrypt/positions" {
  capabilities = ["update"]
}
```

```hcl
# Administrateur de clé : rotation et métadonnées, pas d'usage métier implicite
path "transit/keys/positions" {
  capabilities = ["read"]
}
path "transit/keys/positions/rotate" {
  capabilities = ["update"]
}
```

Adaptez les noms et séparez les jetons. Un service ne doit pas cumuler `encrypt`, `decrypt`, `rotate` et `read` sur la clé sauf besoin explicitement justifié.

## B.3 Revue de configuration OIDC / OAuth 2.0

- [ ] Flux : Authorization Code + PKCE pour les utilisateurs ; client credentials ou assertion de clé pour les services ; pas d'implicit ni de ROPC.
- [ ] `redirect_uri` : liste exacte par client, HTTPS hors localhost de développement, pas de wildcard ni de préfixe laxiste.
- [ ] PKCE `S256` obligatoire ; pas de `plain` sauf exception documentée.
- [ ] `state` et `nonce` aléatoires, stockés côté client, vérifiés avant création de session.
- [ ] Clients publics sans secret ; clients confidentiels avec secret long et rotaté ou authentification par clé privée/mTLS.
- [ ] `aud` de l'access token contient l'API cible (mapper d'audience explicite) ; l'API vérifie son audience.
- [ ] ID token validé pour `aud` = `client_id`, `iss`, `exp`, `nonce`, `azp` ; jamais accepté comme access token par une API.
- [ ] Algorithmes de signature en liste blanche (`RS256`/`ES256`/`EdDSA` selon politique) ; `none`, `HS256` avec clé publique rejetés.
- [ ] JWKS accessible en HTTPS, clé sélectionnée par `kid`, rotation testée, rafraîchissement borné en cas de `kid` inconnu.
- [ ] Durées : access token court, refresh token rotaté avec détection de réutilisation, session IdP bornée, révocation au départ.
- [ ] Jetons non stockés dans `localStorage` pour les refresh tokens ; cookie de session `HttpOnly`, `Secure`, `SameSite`.
- [ ] Journalisation : succès/échecs, `sub`, `client_id`, IP, motif de refus ; aucun jeton complet dans les logs.
- [ ] Keycloak : mapper d'audience vérifié, rôles dans `realm_access`/`resource_access` mappés aux autorisations, MFA pour les rôles sensibles, comptes de service limités, realm keys rotation suivie.
- [ ] Tests négatifs effectués : mauvaise audience, jeton altéré, expiration, mauvais nonce, mauvais `state`, PKCE invalide, `redirect_uri` non enregistrée.

## B.4 Kubernetes et identités de charge

- [ ] OIDC humain configuré pour l'API server avec `issuer`, `aud`, CA ; groupes mappés en RBAC avec revue.
- [ ] Aucun jeton OIDC humain monté dans les pods ; les pods utilisent ServiceAccount et fédération.
- [ ] ServiceAccount dédiés par charge, `automountServiceAccountToken` désactivé si inutile, audiences et durées projetées contrôlées.
- [ ] SPIRE (ou équivalent) : entrées par sélecteurs stricts (namespace, service account, labels, image), pas de wildcard inutile ; bundles et agents à jour.
- [ ] Secrets Kubernetes chiffrés au repos (etcd), accès RBAC limité, préférer Vault Agent/External Secrets.
- [ ] Politiques réseau par défaut en refus ; mTLS pour les flux sensibles ; pas d'accès direct au coffre depuis Internet.
- [ ] Images signées/vérifiées, registre fiable, pas de conteneur privilégié sans justification.
- [ ] Journal d'audit Kubernetes centralisé ; alertes sur création de rôles, lecture de secrets, exec dans les pods.
- [ ] Sauvegarde/restauration de l'état du cluster et des composants d'identité testée.

## B.5 Checklist de rotation

**Préparation**

- [ ] Inventaire des consommateurs et propriétaires ; fenêtre et plan de communication.
- [ ] Nouvelle clé/certificat créé(e) et testé(e) en recette ; période de recouvrement définie.
- [ ] Plan de retour arrière pour la transition (pas pour une clé compromise) et critères d'arrêt.
- [ ] Supervision prête : erreurs TLS, taux d'échec d'authentification, latence, logs.

**Exécution**

- [ ] Déployer la nouvelle identité/clé sans supprimer l'ancienne.
- [ ] Vérifier que les consommateurs l'utilisent (logs, métriques, `kid`, empreinte).
- [ ] Attendre la fin de la fenêtre de recouvrement et l'expiration des sessions/jetons concernés.
- [ ] Révoquer/désactiver l'ancienne identité/clé ; mettre à jour CRL/OCSP/JWKS si applicable.
- [ ] Vérifier que l'ancienne valeur est refusée et que le service légitime fonctionne.
- [ ] Mettre à jour l'inventaire, consigner la date, les versions et les preuves.

**Post-rotation**

- [ ] Aucun retour d'alerte ; aucun consommateur oublié.
- [ ] Mettre à jour le runbook avec les écarts rencontrés.
- [ ] Pour une compromission : recherche d'usage malveillant avant et après la rotation.

## B.6 Modèle de runbook d'incident identité/secrets

```text
Titre :
Sévérité :
Propriétaire du runbook :
Dernier test : (date, résultat)

1. Déclencheur et signaux
   - Alerte / source :
   - Événements journaux :
   - Faux positifs connus :

2. Qualification
   - Actif concerné (secret/clé/certificat/identité) :
   - Version, émetteur, propriétaire, date d'émission/expiration :
   - Permissions et données accessibles :
   - Fenêtre d'exposition :
   - Systèmes et tiers dépendants :

3. Préservation des preuves
   - Journaux à copier (coffre, IdP, API, cloud, SIEM) :
   - Snapshots / images / hashes :
   - Chaîne de custody :

4. Confinement
   - Révocation / désactivation (commande exacte) :
   - Révocation des sessions et refresh tokens :
   - Blocage réseau / isolement :
   - Accès de secours nécessaires :

5. Éradication et rotation
   - Secrets/clés dérivés à faire tourner :
   - Correctif de la cause racine :
   - Nettoyage des persistances (clés, comptes, webhooks, clients OIDC) :

6. Rétablissement
   - Vérifications fonctionnelles :
   - Vérification du refus de l'ancien accès :
   - Surveillance renforcée (durée) :

7. Communication et obligations
   - Interne (RSSI, direction, métier) :
   - Tiers / clients :
   - Régulateur / conformité (DORA, NIS2, politique interne) :

8. Clôture
   - Chronologie, impact, décisions :
   - Actions correctives (propriétaire, échéance) :
   - Mise à jour des runbooks et tests :
```

## B.7 Break-glass et cérémonie de clés

### Break-glass

- [ ] Le besoin et les conditions de déclenchement sont définis (panne de l'IdP, perte d'accès admin, incident majeur).
- [ ] Comptes nominatifs, pas de compte partagé ; MFA ou facteur matériel conservé hors bande.
- [ ] Activation sur double validation ; fenêtre courte ; expiration automatique.
- [ ] Journalisation renforcée et alerte immédiate à la sécurité.
- [ ] Vérification après usage et révocation/rotation des secrets utilisés.
- [ ] Test annuel de la procédure (sans impact production).

### Cérémonie de clés (racine, HSM, recovery)

- [ ] Script de cérémonie détaillé (étapes, commandes, rôles, quorum).
- [ ] Participants nommés et indépendants ; témoins ; salle et accès contrôlés.
- [ ] Matériel vérifié, numéros de série, empreintes, versions logicielles, horloge.
- [ ] Sauvegardes chiffrées et parts de quorum stockées dans des lieux distincts.
- [ ] Test de restauration/déscellement réalisé dans l'environnement prévu.
- [ ] Journal signé, enregistrement autorisé, conservation des preuves ; destruction des secrets temporaires.
- [ ] Revue post-cérémonie et mise à jour de l'inventaire.

## B.8 Audit et détection

- [ ] Les sources critiques sont collectées : IdP, coffre, PKI, SPIRE, API, Kubernetes, cloud, HSM.
- [ ] Horloge synchronisée (NTP) et fuseau unique (UTC).
- [ ] Aucun secret ni donnée sensible inutile dans les journaux ; rédaction testée.
- [ ] Journalisation centralisée, accès restreint, intégrité/WORM, rétention conforme.
- [ ] Alertes définies avec propriétaire, seuil, runbook et test périodique.
- [ ] Cas d'usage prioritaires : refus répétés, usage hors source, création de clés/admin/clients, volume de déchiffrement, break-glass, expiration imminente, échec de rotation.
- [ ] Requêtes de chasse et tableaux de bord disponibles pour l'équipe sécurité.
- [ ] Revue périodique des accès et des exceptions.

### Exemple de règle de détection (pseudo-SIEM)

```text
Nom : acces_refuse_secret_anormal
Condition : events où action in ("read_secret", "decrypt", "encrypt", "pki_issue")
            et status == 403
            et count par (identity, source_ip, path) sur 5 min > 10
Alerte : niveau moyen ; enrichir avec propriétaire du secret et lien runbook
Réponse : vérifier changement récent de politique, token compromis ou erreur de config
```

## B.9 Modèle de menace simplifié

```text
Système / flux :
Actifs protégés :
Frontières de confiance :
Hypothèses de confiance :
Menaces (STRIDE ou abus) :
  - Scénario :
    Impact :
    Probabilité :
    Contrôles préventifs :
    Contrôles détectifs :
    Test de validation :
Risque résiduel :
Propriétaire :
Date de revue :
```

## B.10 Revue d'architecture : grille de passage

| Critère | Preuve demandée | Statut |
|---|---|---|
| Inventaire des identités et secrets | Fichier à jour, propriétaires, échéances | ☐ |
| Moindre privilège | Politiques et tests de refus croisés | ☐ |
| Révocation | Exercice chronométré réussi | ☐ |
| Rotation | Test de rotation sans coupure sur un service pilote | ☐ |
| Panne | Scénario IdP/coffre/SPIRE indisponible 30 min et 4 h | ☐ |
| Audit | Requête SIEM et rétention démontrées | ☐ |
| Sauvegarde/restauration | Test de restauration daté | ☐ |
| Changement | Pipeline, revue, rollback documentés | ☐ |
| Tiers | Plan de sortie et dépendances identifiées | ☐ |
| Réglementation | Registre des risques, notification, preuves | ☐ |

## B.11 Grille de débrief de tabletop

- **Faits** : chronologie reconstituée, ce qui était connu et quand.
- **Décisions** : décisions prises, alternatives envisagées, délais.
- **Écarts** : informations manquantes, runbooks obsolètes, accès indisponibles, responsabilités floues.
- **Ce qui a fonctionné** : contrôles, canaux, personnes.
- **Actions** : une action par ligne, avec propriétaire, échéance et test de validation.
- **Prochain exercice** : date et scénario, suivi des actions du précédent.
<!-- DETAIL:FIN -->
