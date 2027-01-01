# Module 8 : Architecture de plateforme et projet final

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Une architecture d'identité n'est pas une collection d'outils : c'est un ensemble de décisions cohérentes sur qui émet quelle identité, pour qui, combien de temps, vers quelle audience, avec quelle politique, quelle preuve d'audit et quelle procédure de révocation. Le dernier module assemble PKI, coffre, identités de charge, KMS et OIDC en une plateforme de salle de marché, en explicite les frontières de confiance et les compromis, et les valide par un projet exécutable avec des tests négatifs. Un schéma sans propriétaires, sans flux de données ni modes de défaillance ne guide personne.

## 2. L'intuition

> **À retenir** : une plateforme d'identités est un système sociotechnique : identités séparées par usage, preuves courtes et vérifiables, autorisation au plus près de la ressource, frontières explicites, politique comme code, observabilité et plans de panne. Commencez petit, testez les refus et la rotation, documentez les compromis, puis élargissez.

## 3. La construction mentale

![Carte du chapitre : Module 8 : Architecture de plateforme et projet final](assets/parcours/08-architecture-projet.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **8.1 Principes d'architecture**
- **8.2 Architecture de référence et flux principaux**
- **8.3 Frontières de confiance, menaces et Kubernetes**
- **8.4 Revue d'architecture, passage en production et projet final**

## 4. Le mécanisme réel

### 8.1 Principes d'architecture

Huit principes structurent la conception. Premièrement, séparer les identités par usage : humains via SSO OIDC et MFA, charges via SVID, certificats courts ou ServiceAccount projeté, machines via TPM ou attestation, administrateurs via accès privilégié et double contrôle ; ne jamais partager un secret entre plusieurs usages. Deuxièmement, préférer les identités éphémères et vérifiables ; une durée de vie longue doit être justifiée et compensée par la révocation et la surveillance. Troisièmement, authentifier avant d'autoriser et autoriser au plus près de la ressource : la passerelle authentifie et relaie une preuve, l'API vérifie elle-même le jeton et l'identité de la charge, sans jamais faire confiance à un en-tête `X-User` non signé. Quatrièmement, établir des frontières explicites (réseau, cluster, namespace, environnement, HSM) ; chaque franchissement exige une identité, un chiffrement en transit et une politique.

Cinquièmement, minimiser les privilèges et les données : scopes étroits, audiences par API, politiques par chemin, secrets à lecture limitée, aucun root token en usage courant. Sixièmement, rendre les décisions observables : journaliser émissions, refus, rotations et accès sensibles, alerter sur les anomalies et conserver les preuves. Septièmement, concevoir pour la rotation et la panne : toute clé, tout certificat et tout jeton expirent, et l'architecture prévoit le renouvellement, la révocation, le mode dégradé et la restauration. Huitièmement, documenter les compromis dans un **ADR** (Architecture Decision Record) court : contexte, options, décision, conséquences, statut et date de revue. Un compromis non écrit se redécouvre six mois plus tard comme une surprise.

La **défense en profondeur** empile des contrôles indépendants (mTLS, jeton utilisateur, politique, chiffrement, audit) pour qu'une défaillance unique ne donne pas tout accès ; elle ne consiste pas à dupliquer des contrôles qui dépendent du même composant ou du même secret. Le **zéro confiance** signifie que chaque requête est authentifiée et autorisée selon des politiques dynamiques, sans privilège implicite lié au réseau ; mal compris, il pousse à tout complexifier, alors qu'en pratique on commence par l'inventaire, le moindre privilège et les identités fortes. La **politique comme code** versionne politiques, rôles, configurations et tests, revus et déployés par pipeline, au lieu de modifier une politique en urgence dans une interface sans traçabilité.

### 8.2 Architecture de référence et flux principaux

Dans une plateforme de marché, l'IdP (par exemple Keycloak) authentifie les humains, gère MFA, sessions, fédération, rôles applicatifs et cycle de vie. SPIRE, ou une identité de charge équivalente, délivre des SVID X.509 et JWT courts aux charges selon leurs attributs d'exécution ; le serveur est la racine d'identité de charge et l'agent est local au nœud. Vault ou OpenBao stocke et délivre les secrets dynamiques, émet des certificats internes, fournit Transit pour le chiffrement applicatif et journalise les accès. Le KMS ou HSM protège les clés racine (CA, clés de scellement du coffre, clés maîtresses) hors du logiciel applicatif, avec quorum et sauvegardes. La passerelle ou BFF termine OIDC pour les humains, garde les jetons côté serveur et appelle les API avec sa propre identité de charge, sans faire confiance aveuglément aux en-têtes entrants. L'API vérifie l'identité de la charge et le jeton utilisateur, applique les règles métier et journalise les décisions. L'observabilité et le SIEM collectent journaux d'audit, métriques et traces, détectent les anomalies et conservent les preuves.

Cinq flux structurent les échanges. Pour un humain vers la passerelle puis l'API, l'utilisateur s'authentifie via OIDC et PKCE avec MFA ; la passerelle valide l'ID token, crée une session, obtient un access token pour l'API cible, puis appelle l'API en mTLS avec son SVID ; l'API valide les deux preuves et applique les autorisations. Pour un service vers un service, le service appelant obtient un SVID SPIRE ou un secret dynamique court, et l'API vérifie l'identité de la charge et la politique (chemin, méthode, audience). Pour le chiffrement au repos, les données sensibles sont chiffrées avec une DEK AES-256-GCM, la DEK est enveloppée par une KEK dans Transit ou le KMS, seuls les services autorisés peuvent déchiffrer et chaque déchiffrement est audité ; la séparation des politiques empêche le service de lecture d'écrire ou d'administrer la clé. Pour l'administration, les accès humains privilégiés passent par un bastion, MFA, double contrôle pour les opérations critiques et enregistrement des sessions, sans root token permanent. Pour l'incident, on révoque l'identité concernée (SVID, certificat, jeton), on fait tourner les secrets exposés, on analyse les journaux, on communique et on capitalise.

L'analogie de l'aéroport reste utile : plusieurs portiques (les services), des passeports et badges (certificats, jetons), un contrôle central (IdP, SPIRE), un coffre de clés (HSM, Vault), des zones séparées (frontières de confiance) et une tour de contrôle (audit, supervision). Ajouter un portique sans badge cohérent crée une faille ; multiplier les badges sans registre crée de la confusion. L'architecture décide quels badges sont acceptés à quelle porte, qui les émet, combien de temps ils valent et comment on réagit quand un badge est perdu. Elle doit permettre de répondre en quelques minutes à trois questions : qui appelle quoi, avec quelle preuve d'identité, et comment couper l'accès sans arrêter l'activité légitime.

### 8.3 Frontières de confiance, menaces et Kubernetes

Les zones de confiance se définissent par les hypothèses de sécurité qui y règnent. Internet et les partenaires sont non fiables : terminaison TLS, WAF, limitation de débit et aucun accès direct aux coffres. La DMZ applicative contient les passerelles et API exposées, avec identités courtes, politiques strictes et journaux complets. Le réseau de trading et de back-office héberge les services critiques, avec mTLS obligatoire, segmentation et absence d'accès admin latéral. La zone d'administration regroupe bastion, CI/CD, coffres, serveur SPIRE et IdP, avec accès humain fort, double contrôle et traçabilité renforcée. La zone cryptographique (HSM, KMS, cérémonies, sauvegardes) impose un accès physique et logique restreint et un quorum. Un pare-feu ne suffit pas : une identité compromise à l'intérieur traverse les frontières logiques.

STRIDE applique ce raisonnement aux menaces. Pour l'usurpation, un Pod vole le SVID d'un autre et appelle l'API : les contrôles sont l'attestation SPIRE par sélecteurs, des SVID courts, la vérification de l'audience ou de l'URI SAN et des politiques par identité, avec pour test le refus 403 d'un SVID étranger. Pour l'altération, la signature JWT, la liste blanche d'algorithmes et des politiques versionnées et revues protègent contre la modification d'un jeton ou d'une configuration, testées par le rejet d'un jeton modifié et la détection d'une politique changée hors pipeline. Pour la répudiation, l'audit horodaté, le `sub` stable, la corrélation de requête et la centralisation immuable permettent de retrouver une action. Pour la divulgation, coffre, scan de secrets, rédaction des journaux, chiffrement au repos et moindre privilège limitent la fuite, testés avec un secret factice détecté dans Git. Pour le déni de service, la redondance, les caches bornés, les modes dégradés, les sauvegardes testées et la limitation de débit protègent l'IdP ou le coffre, testés par une panne contrôlée. Pour l'élévation de privilèges, des politiques séparées, des jetons courts et le refus par défaut bloquent un service de lecture qui tente de faire tourner une clé ou de lire des secrets d'administration, testés par un accès croisé qui doit renvoyer 403.

Sur Kubernetes, répartissez les responsabilités sans les mélanger. L'identité humaine passe par OIDC de l'IdP vers l'API server pour `kubectl` et vers les applications via un BFF ou `oauth2-proxy` ; les groupes OIDC sont mappés en RBAC, pas en liaison de rôle sauvage. L'identité de charge vient de SPIRE ou d'un équivalent cloud, avec des entrées fondées sur le ServiceAccount, le namespace, les labels et l'image vérifiée ; les SVID sont montés via la Workload API ou CSI, et les secrets applicatifs sont des secrets dynamiques Vault avec authentification Kubernetes ou JWT fédéré. La PKI interne utilise cert-manager avec une CA interne (Vault PKI, SPIFFE ou autorité d'entreprise), rotation automatique, durée courte et surveillance des échecs de renouvellement. Le chiffrement applicatif passe par Transit ou le KMS via un sidecar ou une bibliothèque, avec politiques par service et audit des déchiffrements ; ne stockez jamais de DEK en clair dans une ConfigMap. Un Secret Kubernetes n'est pas un coffre : utilisez-le comme projection éphémère d'une source de vérité (Vault Agent, External Secrets avec identité de charge forte) et chiffrez etcd au repos. Ajoutez images signées, politiques d'admission, NetworkPolicies en refus par défaut, mTLS service à service et aucun accès direct au plan de contrôle. L'audit Kubernetes, l'audit du coffre, les journaux SPIRE et ceux de l'IdP sont corrélés dans le SIEM, avec alertes sur les créations de rôles, lectures massives de secrets, échecs d'authentification et renouvellements anormaux. Séparez les clusters ou namespaces par niveau de risque : un développement compromis ne doit pas pouvoir obtenir une identité de production.

### 8.4 Revue d'architecture, passage en production et projet final

Avant de déployer une telle plateforme, organizez une revue avec sécurité, plateforme, exploitation et une partie prenante métier. Une grille simple couvre plusieurs axes avec une preuve attendue pour chacun. Sur l'identité : qui émet quoi, pour qui, combien de temps, avec un inventaire des identités et propriétaires à jour. Sur le moindre privilège : un service peut-il lire les secrets d'un autre ou administrer sa clé, avec à l'appui des politiques et des tests de refus croisés. Sur la disponibilité : que se passe-t-il si l'IdP, le coffre ou SPIRE tombe pendant 30 minutes ou 4 heures, avec scénario de panne testé et RTO/RPO validés. Sur la révocation : en combien de temps coupe-t-on un accès compromis, avec un exercice chronométré. Sur l'audit : peut-on reconstituer une action et la conserver, avec requête SIEM, rétention et intégrité. Sur le changement : comment déploie-t-on une politique ou une clé, avec pipeline, revue, retour arrière et tests. Sur les tiers : que se passe-t-il si un fournisseur change ses tarifs ou arrête un service, avec plan de sortie, formats ouverts et export des clés et données. Sur la réglementation : les obligations DORA, NIS2 et locales sont-elles couvertes, avec registre des risques, procédures de notification et tests.

Le **projet final** du cours rassemble ces briques dans une plateforme de données de marché : une PKI interne, un coffre pour les secrets et certificats, des identités de charge SPIRE, un chiffrement d'enveloppe KEK/DEK et un fournisseur OIDC pour les humains. La démarche attendue n'est pas de tout déployer d'un coup, mais de commencer par un périmètre pilote (une API, un cas d'usage), d'instrumenter avant d'élargir, de migrer les secrets statiques progressivement, de garder une période de double fonctionnement puis d'éliminer les anciens chemins. Ne mélangez pas migration et refonte fonctionnelle majeure : en cas d'incident, il faut pouvoir revenir en arrière. Les tests négatifs sont aussi importants que les tests positifs : un SVID d'un autre service doit être refusé, un jeton avec la mauvaise audience doit être refusé, un service de lecture ne doit pas pouvoir faire tourner la KEK, un secret factice doit être détecté, une révocation doit être effective avant la fin de l'exercice.

Les questions de revue à poser sans relâche sont simples : quel est l'actif le plus critique et quel est son chemin d'accès minimal ? Qui peut émettre une identité de charge et comment un attaquant pourrait-il en obtenir une ? Que se passe-t-il si l'IdP, le coffre, SPIRE ou le HSM est indisponible 30 minutes, puis 4 heures ? Peut-on révoquer en moins de cinq minutes l'accès d'un service compromis, d'un utilisateur parti ou d'un certificat fuité ? Où sont les secrets en clair pendant le transit et au repos, et qui peut les lire ? Quels journaux permettent de reconstituer une action et pendant combien de temps ? Quelles sont les dépendances fournisseurs et comment sortir d'un fournisseur ? Un schéma n'est une architecture de sécurité que lorsque chaque flux possède une identité, une politique, une preuve d'audit et une procédure de révocation.

## 5. L'application

**Objectifs du chapitre**

- assembler dans un laboratoire une plateforme minimale mais réaliste : une API de positions exige à la fois une identité de charge mTLS (certificat avec URI SAN SPIFFE émis par une PKI interne) et un jeton utilisateur OIDC valide avec la bonne audience ; les positions sont chiffrées par enveloppe avec Transit ; les accès sont audités ; des tests négatifs prouvent les refus ; un dossier d'architecture et un runbook d'incident sont livrés.

**Mise en pratique guidée**

- **8.5 TP 6 : Projet final : plateforme de données de marché** — assembler dans un laboratoire une plateforme minimale mais réaliste : une API de positions exige à la fois une identité de charge mTLS (certificat avec URI SAN SPIFFE émis par une PKI interne) et un jeton utilisateur OIDC valide avec la bonne audience ; les positions sont chiffrées par enveloppe avec Transit ; les accès sont audités ; des tests négatifs prouvent les refus ; un dossier d'architecture et un runbook d'incident sont livrés.
  - Étapes : Objectif et prérequis · Étape 1 : Démarrer OpenBao et préparer PKI, Transit et audit · Étape 2 : Chiffrer les positions avec enveloppe et jeton Transit restreint · Étape 3 : Démarrer Keycloak et obtenir un jeton utilisateur OIDC

## 6. La vérification

1. **Pourquoi une API doit-elle vérifier à la fois l'identité de la charge (mTLS/SVID) et le jeton utilisateur OIDC ?**
   - A. Parce que l'un prouve le service appelant et l'autre l'utilisateur et ses droits ; une défaillance d'un contrôle ne donne pas tout accès.
   - B. Pour ralentir les requêtes.
   - C. Parce que mTLS remplace la signature JWT.
   - D. Parce que les jetons OIDC ne sont pas signés.

2. **Quel est l'intérêt d'un URI SAN `spiffe://...` dans un certificat de charge de travail ?**
   - A. Chiffrer le certificat.
   - B. Remplacer la date d'expiration.
   - C. Porter une identité de charge vérifiable et stable, indépendante du nom DNS ou de l'IP.
   - D. Permettre à tous les services de partager le même certificat.

3. **Après rotation de la KEK Transit, pourquoi les données chiffrées restent-elles lisibles sans rechiffrement complet ?**
   - A. Parce que la KEK chiffre directement les positions.
   - B. Parce que le chiffrement AES-GCM est réversible sans clé.
   - C. Parce que la rotation supprime les anciennes clés immédiatement.
   - D. Parce que les positions sont chiffrées par la DEK et que seule l'enveloppe de la DEK est mise à jour par `rewrap`.

4. **Quel est le bon mode dégradé si l'IdP est indisponible pour une application de consultation en lecture seule ?**
   - A. Désactiver l'authentification pour tout le monde sans limite.
   - B. Utiliser une session locale courte déjà établie et limitée, avec contrôles compensatoires, journalisation renforcée et retour à la normale planifié.
   - C. Donner le root token du coffre aux utilisateurs.
   - D. Basculer toutes les écritures en accès anonyme.

5. **Quel élément est le plus utile pour prouver qu'un accès a été révoqué en moins de cinq minutes ?**
   - A. Un exercice chronométré avec journaux montrant la révocation, le refus effectif de l'ancien accès et la continuité du service légitime.
   - B. Une politique signée affirmant que la révocation est rapide.
   - C. Une capture d'écran de l'interface d'administration.
   - D. Un fichier README décrivant l'architecture.

<details><summary>Réponses</summary>

1. **A.** mTLS/SVID authentifie la charge de travail ; le jeton OIDC authentifie l'utilisateur et porte ses rôles/scopes. La combinaison est une défense en profondeur : un service compromis sans jeton utilisateur valide ou un jeton volé sans identité de charge autorisée ne suffit pas.
2. **C.** L'URI SAN SPIFFE identifie la charge de façon stable et vérifiable, indépendamment de l'adresse réseau. Il ne chiffre rien et ne remplace ni l'expiration ni la révocation ; chaque charge doit avoir sa propre identité.
3. **D.** Les positions sont chiffrées avec une DEK AES-GCM ; la KEK ne protège que l'enveloppe de la DEK. `rewrap` ré-enveloppe la DEK avec la nouvelle version de KEK, les données restent inchangées. Les anciennes versions de clés sont conservées le temps de la transition.
4. **B.** Un mode dégradé doit être explicite, limité dans le temps et compensé : sessions courtes, lecture seule, journalisation renforcée, approbation et retour à la normale. Désactiver l'authentification ou donner des privilèges admin n'est pas un mode dégradé acceptable.
5. **A.** La preuve est un test réel chronométré, avec journaux et vérification que l'ancien accès est refusé et que le service légitime continue. Une politique ou une capture d'écran ne démontre pas l'effectivité.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
## 8.0 Comprendre les concepts

> **Prérequis et vocabulaire**
> - **Sujets à maîtriser** : l'ensemble des modules 1 à 7. Ce module ne remplace pas les briques : il les assemble en une plateforme cohérente et démontre les décisions par un projet exécutable.
> - **Objectif** : concevoir une plateforme d'identités et de secrets pour une salle de marché, expliciter les frontières de confiance, les flux et les compromis, puis livrer un projet final regroupant PKI, coffre, identités de charges, KMS et OIDC avec des tests négatifs.

| Terme | Définition précise | Piège ou confusion fréquente |
|---|---|---|
| Architecture de référence | Schéma et règles réutilisables qui décrivent les composants, leurs responsabilités, leurs flux et leurs contrôles. | Un schéma décoratif sans propriétaires, sans flux de données ni modes de défaillance ne guide pas les équipes. |
| Frontière de confiance | Séparation entre zones où les hypothèses de sécurité changent (Internet, DMZ, réseau de trading, zone d'administration, HSM). | Croire qu'un firewall suffit : une identité compromise à l'intérieur traverse les frontières logiques. |
| Modèle de menaces | Analyse structurée des actifs, menaces, vulnérabilités et contrôles (STRIDE, arbres d'attaque, abus de privilèges). | Lister des technologies sans relier chaque contrôle à une menace concrète et à un test. |
| Zéro confiance | Chaque requête est authentifiée et autorisée selon des politiques dynamiques, sans privilège implicite lié au réseau. | « Zéro confiance » mal compris = tout complexifier ; en pratique, commencer par l'inventaire, le moindre privilège et les identités fortes. |
| Défense en profondeur | Plusieurs contrôles indépendants (mTLS, jeton utilisateur, politique, chiffrement, audit) pour qu'une défaillance unique ne donne pas tout accès. | Empiler des contrôles redondants qui dépendent du même composant ou du même secret. |
| Identité de charge de travail | Identité cryptographique d'un service (SVID, certificat avec URI SAN, token projeté), distincte de l'identité de l'utilisateur. | Utiliser un compte humain partagé ou un certificat serveur unique pour tous les services. |
| Identité humaine | Identité fédérée (SSO, MFA) liée à une personne, avec rôles et cycle de vie RH. | Réutiliser un jeton humain dans un job automatisé ou un token de service pour se connecter comme un humain. |
| Plan de données / plan de contrôle | Le plan de données sert les requêtes métier (API de positions) ; le plan de contrôle gère les identités et secrets (IdP, SPIRE, coffre, CA). | Un incident sur le plan de contrôle peut bloquer tout le plan de données ; il faut prévoir des modes dégradés et des caches bornés. |
| Politique comme code | Politiques d'accès, rôles, configurations et tests versionnés, revus et déployés par pipeline. | Modifier une politique en urgence dans l'interface sans revue ni traçabilité, puis ne pas savoir ce qui tourne. |
| Compromis (trade-off) | Choix explicite entre sécurité, disponibilité, latence, coût et simplicité, consigné dans un ADR. | Chercher une solution « parfaite » qui n'est jamais déployée ; ou choisir la facilité sans documenter le risque résiduel. |
| ADR | Architecture Decision Record : contexte, options, décision, conséquences, statut. | Décider dans un fil de discussion ou une réunion sans trace, puis redécouvrir le « pourquoi » six mois plus tard. |
| SLO / error budget | Objectif de niveau de service et budget d'erreur associé pour une fonction de sécurité critique. | Promettre 100 % de disponibilité pour l'IdP ou le coffre sans architecture de secours et sans coût. |
| Mode dégradé | Fonctionnement temporaire restreint quand un composant est indisponible, avec contrôles compensatoires. | Désactiver silencieusement l'authentification ou la vérification TLS « le temps que ça revienne ». |
| Réversibilité / sortie | Capacité à changer de fournisseur, d'autorité ou d'algorithme sans réécrire les applications. | Verrouillage propriétaire, formats de jetons non standard, clés non exportables sans plan de secours. |

**Analogie.** Une plateforme d'identités ressemble à un aéroport international : plusieurs portiques (services), des passeports et badges (certificats, jetons), un contrôle d'accès central (IdP/SPIRE), un coffre de clés (HSM/Vault), des zones séparées (frontières de confiance) et une tour de contrôle (audit/supervision). Ajouter un portique sans badge cohérent crée une faille ; multiplier les badges sans registre crée de la confusion. L'architecture consiste à décider quels badges sont acceptés à quelle porte, qui les émet, combien de temps ils valent, et comment on réagit quand un badge est perdu.

**Criticité hedge fund.** Les systèmes de trading et de reporting sont critiques en disponibilité et en intégrité. Une plateforme d'identités mal conçue peut soit bloquer la salle au pire moment (dépendance unique, rotation cassée, IdP indisponible), soit ouvrir un chemin latéral vers les positions et les ordres (certificat trop large, jeton sans audience, secret partagé). L'architecture doit démontrer qu'on peut répondre à trois questions en quelques minutes : qui appelle quoi, avec quelle preuve d'identité, et comment on coupe l'accès sans arrêter l'activité légitime.

## 8.1 Principes d'architecture

1. **Séparer les identités par usage** : humains (SSO OIDC + MFA), charges de travail (SVID/certificats courts/ServiceAccount projeté), machines (TPM/attestation), administrateurs (accès privilégié, double contrôle). Ne jamais partager un secret entre plusieurs usages.
2. **Préférer les identités éphémères et vérifiables** : certificats courts, tokens dynamiques, SVID renouvelés ; une durée de vie longue doit être justifiée et compensée par la révocation et la surveillance.
3. **Authentifier avant d'autoriser, autoriser au plus près de la ressource** : le gateway authentifie l'utilisateur et relaie une preuve ; l'API vérifie elle-même le jeton et l'identité de la charge (défense en profondeur). Ne jamais faire confiance à un en-tête `X-User` non signé.
4. **Établir des frontières explicites** : réseau, cluster, namespace, environnement, HSM. Chaque franchissement exige une identité, un chiffrement en transit et une politique.
5. **Minimiser les privilèges et les données** : scopes étroits, audiences par API, politiques par chemin, secrets à lecture limitée, pas de root token en usage courant.
6. **Rendre les décisions observables** : journaliser les émissions, refus, rotations et accès sensibles ; alerter sur les anomalies ; conserver les preuves.
7. **Concevoir pour la rotation et la panne** : toute clé, tout certificat, tout jeton expire ; l'architecture prévoit le renouvellement, la révocation, le mode dégradé et la restauration.
8. **Documenter les compromis** : un ADR court par décision structurante, avec options, conséquences et date de revue.

## 8.2 Architecture de référence pour une plateforme de marché

```text
                         [Utilisateur trading / reporting]
                                      │  HTTPS + OIDC (PKCE, MFA)
                                      ▼
                         ┌──────────────────────────┐
                         │  IdP / SSO (Keycloak)    │
                         │  émet ID/access tokens   │
                         └────────────┬─────────────┘
                                      │ JWKS / OIDC
                                      ▼
 [Poste admin] ──SSH/mTLS──▶ ┌──────────────────┐   mTLS + Bearer   ┌──────────────────┐
                             │  Gateway / BFF   │──────────────────▶│  API Positions   │
                             │  (SPIFFE SVID)   │                   │  (SPIFFE SVID)   │
                             └────────┬─────────┘                   └────────┬─────────┘
                                      │                                      │
                 ┌────────────────────┼───────────────────────┐              │
                 ▼                    ▼                       ▼              ▼
        ┌──────────────┐     ┌────────────────┐      ┌────────────────┐  ┌──────────────┐
        │ SPIRE Server │     │ Vault/OpenBao  │      │ KMS/HSM        │  │ Plateforme   │
        │ + agents     │     │ KV, PKI, Transit│     │ clés racine    │  │ observabilité│
        └──────────────┘     └────────────────┘      └────────────────┘  └──────────────┘
                 │                    │                       │                 │
                 └────────────────────┴───────────────────────┴─────────────────┘
                                      │ journaux, métriques, traces
                                      ▼
                         ┌──────────────────────────┐
                         │ SIEM / audit immuable    │
                         │ alertes & forensics      │
                         └──────────────────────────┘
```

**Rôles et responsabilités** :

- **IdP** : authentifie les humains, gère MFA, sessions, fédération, rôles applicatifs et cycle de vie (départ, suspension).
- **SPIRE** (ou identité de charge équivalente) : délivre des SVID X.509/JWT courts aux charges selon leurs attributs d'exécution ; le serveur est la racine d'identité de charge, l'agent est local au nœud.
- **Vault/OpenBao** : stocke et délivre des secrets dynamiques, émet des certificats internes, fournit Transit pour le chiffrement applicatif et l'audit des accès.
- **KMS/HSM** : protège les clés racine (CA, clés de scellement du coffre, clés maîtresses) hors du logiciel applicatif ; quorum et sauvegardes.
- **Gateway/BFF** : termine OIDC pour les humains, garde les jetons côté serveur, appelle les API avec sa propre identité de charge ; ne fait pas confiance aveuglément aux en-têtes entrants.
- **API** : vérifie l'identité de la charge (mTLS/SVID ou jeton de service), le jeton utilisateur (signature, `iss`, `aud`, `exp`, rôles/scopes), applique les règles métier et journalise les décisions.
- **Observabilité/SIEM** : collecte les journaux d'audit, métriques, traces ; détecte les anomalies ; conserve les preuves.

### Flux principaux

1. **Humain → gateway → API** : l'utilisateur s'authentifie via OIDC/PKCE avec MFA ; la gateway valide l'ID token, crée une session, obtient un access token pour l'API cible (ou utilise le token utilisateur si l'API l'accepte) ; l'appel gateway→API est en mTLS avec le SVID du gateway ; l'API valide les deux preuves et applique les autorisations.
2. **Service → service** : le service appelant obtient un SVID SPIRE ou un secret dynamique à courte durée ; l'API vérifie l'identité de la charge et la politique (chemin, méthode, audience).
3. **Chiffrement au repos** : les données sensibles sont chiffrées avec une DEK AES-256-GCM ; la DEK est enveloppée par une KEK dans Transit/KMS ; seuls les services autorisés peuvent déchiffrer, et chaque déchiffrement est audité. La séparation des politiques empêche le service de lecture d'écrire ou d'administrer la clé.
4. **Administration** : accès humain privilégié via bastion, MFA, double contrôle pour les opérations critiques, sessions enregistrées ; aucun root token permanent.
5. **Incident** : révocation d'identité/SVID/certificat/jeton, rotation des secrets exposés, analyse des journaux, communication et retour d'expérience.

## 8.3 Frontières de confiance et modèle de menaces

### Zones

- **Internet / partenaires** : non fiable ; terminaison TLS, WAF, limitation de débit, aucun accès direct aux coffres.
- **DMZ applicative** : gateways et APIs exposées ; identités courtes, politiques strictes, journaux complets.
- **Réseau de trading / back-office** : services critiques, latence maîtrisée ; mTLS obligatoire, segmentation, pas d'accès admin latéral.
- **Zone d'administration** : bastion, CI/CD, coffres, SPIRE server, IdP ; accès humain fort, double contrôle, traçabilité renforcée.
- **Zone cryptographique** : HSM/KMS, cérémonies de clés, sauvegardes ; accès physique/logique restreint, quorum.

### Menaces et contrôles (STRIDE appliqué)

| Menace | Exemple | Contrôles | Test de vérification |
|---|---|---|---|
| Usurpation | Un pod vole le SVID d'un autre et appelle l'API. | Attestation SPIRE par sélecteurs, SVID courts, audience/URI SAN vérifiés, politiques par identité. | Test avec un SVID d'un autre service : refus 403. |
| Altération | Un attaquant modifie un jeton ou une configuration de politique. | Signature JWT, liste blanche d'algorithmes, politiques versionnées et revues, intégrité de l'audit. | Jeton modifié rejeté ; politique modifiée hors pipeline détectée. |
| Répudiation | Un utilisateur conteste avoir lancé une opération. | Journaux d'audit horodatés, `sub` stable, corrélation requête, centralisation immuable. | Retrouver une action par `sub` et identifiant de requête. |
| Divulgation | Un secret fuit dans un dépôt ou un journal. | Coffre, scan de secrets, rédaction des journaux, chiffrement au repos, moindre privilège. | Secret factice dans Git détecté et révoqué. |
| Déni de service | L'IdP ou le coffre tombe pendant la séance. | Architecture redondante, caches bornés, mode dégradé, sauvegardes testées, limites de débit. | Test de panne contrôlée : le service reste disponible ou se dégrade proprement. |
| Élévation de privilèges | Un service de lecture tente de faire tourner la clé ou de lire les secrets d'admin. | Politiques séparées, tokens courts, refus par défaut, revue des rôles. | Test d'accès croisé : 403. |

### Questions à poser en revue d'architecture

- Quel est l'actif le plus critique et quel est son chemin d'accès minimal ?
- Qui peut émettre une identité de charge, et comment un attaquant pourrait-il en obtenir une ?
- Que se passe-t-il si l'IdP, le coffre, SPIRE ou le HSM est indisponible 30 minutes ? 4 heures ?
- Peut-on révoquer en moins de 5 minutes l'accès d'un service compromis, d'un utilisateur parti, d'un certificat fuité ?
- Où sont les secrets en clair pendant le transit et au repos ? Qui peut les lire ?
- Quels journaux permettent de reconstituer une action et pendant combien de temps ?
- Quelles sont les dépendances fournisseurs et comment sortir d'un fournisseur ?

## 8.4 Blueprint Kubernetes en production

Pour une plateforme Kubernetes, répartissez les responsabilités ainsi :

- **Identité humaine** : OIDC de l'IdP vers l'API server (authentification `kubectl`) et vers les applications via un BFF/oauth2-proxy. Les groupes OIDC sont mappés en RBAC, pas en `ClusterRoleBinding` sauvage.
- **Identité de charge** : SPIRE (ou équivalent cloud) avec des entrées basées sur les attributs du pod (service account, namespace, labels, image vérifiée). Les SVID sont montés via l'API Workload ou CSI ; les secrets applicatifs sont des secrets dynamiques Vault/OpenBao avec auth Kubernetes ou JWT fédéré.
- **PKI interne** : cert-manager avec une CA interne (Vault PKI, SPIFFE, ou autorité d'entreprise) pour les certificats TLS de services ; rotation automatique, durée courte, surveillance des échecs de renouvellement.
- **Chiffrement applicatif** : Transit/KMS via un sidecar ou une bibliothèque ; politiques par service, audit des déchiffrements. Évitez de stocker des DEK en clair dans les ConfigMaps.
- **Secrets Kubernetes** : ne sont pas un coffre fort par défaut (base64, etcd). Utilisez-les comme projection éphémère d'une source de vérité (Vault Agent, External Secrets avec une identité de charge forte) et chiffrez etcd au repos.
- **Admission et réseau** : images signées, politiques d'admission, NetworkPolicies par défaut en refus, mTLS service à service, pas d'accès direct au plan de contrôle.
- **Audit** : audit Kubernetes + audit du coffre + journaux SPIRE + journaux IdP corrélés dans le SIEM ; alerte sur créations de rôles, secrets lus en masse, échecs d'authentification, renouvellements anormaux.

> **En production / hedge fund** : séparez les clusters ou les namespaces par niveau de risque (trading, data, corporate), avec des identités et des politiques distinctes. Un cluster de développement compromis ne doit pas pouvoir obtenir une identité de production. Prévoyez un plan de sortie et testez la restauration du coffre, de SPIRE et de l'IdP avant d'en dépendre.

> **Erreur de débutant** : dessiner une architecture avec de nombreux composants (SPIRE, Vault, Keycloak, cert-manager, SIEM) sans définir qui émet quelle identité, pour combien de temps, vers quelle audience et avec quel mode de panne. Un schéma n'est pas une architecture de sécurité tant que chaque flux n'a pas d'identité, de politique, de preuve d'audit et de procédure de révocation associées. Commencez par un périmètre pilote, testez les refus et la rotation, puis élargissez.

## 8.5 TP 6 : Projet final : plateforme de données de marché

### Objectif et prérequis

**Objectif** : assembler dans un laboratoire une plateforme minimale mais réaliste : une API de positions exige à la fois une identité de charge mTLS (certificat avec URI SAN SPIFFE émis par une PKI interne) et un jeton utilisateur OIDC valide avec la bonne audience ; les positions sont chiffrées par enveloppe avec Transit ; les accès sont audités ; des tests négatifs prouvent les refus ; un dossier d'architecture et un runbook d'incident sont livrés.

**Choix de laboratoire** : pour rester exécutable sur un poste, le certificat de charge est émis par la PKI OpenBao avec un URI SAN `spiffe://hedgefund.lab/...`. En production, remplacez cette émission par SPIRE (module 4) ou une autorité équivalente : le contrôle côté API (vérifier l'URI SAN et la chaîne) reste le même. `curl` joue le rôle de la passerelle ; dans une vraie plateforme, le gateway obtient son certificat via SPIRE/agent et relaie l'identité utilisateur.

**Prérequis** : Docker, `curl`, `jq`, `openssl`, Python 3 (`venv`), `PyJWT[crypto]` ; ports 8080, 8081, 8210, 8443 libres. Durée : 90 à 120 minutes. Données et secrets factices uniquement.

### Étape 1 : Démarrer OpenBao et préparer PKI, Transit et audit

```bash
mkdir -p ~/tp6-plateforme && cd ~/tp6-plateforme
export OPENBAO_VERSION=2.2
docker run -d --name openbao-tp6 -p 127.0.0.1:8210:8200 \
  openbao/openbao:${OPENBAO_VERSION} server -dev \
  -dev-root-token-id=root -dev-listen-address=0.0.0.0:8200
sleep 3

bao6() {
  docker exec -i -e BAO_ADDR=http://127.0.0.1:8200 -e BAO_TOKEN=root \
    openbao-tp6 bao "$@"
}
bao6_as() {
  local tok="$1"; shift
  docker exec -i -e BAO_ADDR=http://127.0.0.1:8200 -e BAO_TOKEN="$tok" \
    openbao-tp6 bao "$@"
}

bao6 version
bao6 secrets enable pki
bao6 secrets tune -max-lease-ttl=72h pki
bao6 write -field=certificate pki/root/generate/internal \
  common_name='HedgeFund Lab Root CA' ttl=72h > pki-ca.pem

for role in gateway api other; do
  case "$role" in
    gateway) cn='market-gateway.hedgefund.lab'; uri='spiffe://hedgefund.lab/ns/trading/sa/market-gateway' ;;
    api)     cn='pricing-api.hedgefund.lab';    uri='spiffe://hedgefund.lab/ns/trading/sa/pricing-api' ;;
    other)   cn='other-service.hedgefund.lab';  uri='spiffe://hedgefund.lab/ns/trading/sa/other-service' ;;
  esac
  bao6 write "pki/roles/$role" \
    allowed_domains='hedgefund.lab' allow_subdomains=true allow_any_name=false \
    allowed_uri_sans="$uri" enforce_hostnames=false allow_ip_sans=true \
    server_flag=true client_flag=true ttl=1h max_ttl=24h
done

issue_cert() {
  local role="$1" cn="$2" uri="$3" out="$4"
  shift 4
  bao6 write -format=json "pki/issue/$role" \
    common_name="$cn" uri_sans="$uri" ttl=1h "$@" > "$out.json"
  jq -r .data.private_key "$out.json" > "$out.key"
  jq -r .data.certificate "$out.json" > "$out.crt"
  cat "$out.crt" pki-ca.pem > "$out.fullchain.crt"
  chmod 600 "$out.key"
}
issue_cert gateway market-gateway.hedgefund.lab \
  spiffe://hedgefund.lab/ns/trading/sa/market-gateway gateway \
  alt_names=market-gateway.hedgefund.lab
issue_cert api pricing-api.hedgefund.lab \
  spiffe://hedgefund.lab/ns/trading/sa/pricing-api api \
  alt_names=pricing-api.hedgefund.lab ip_sans=127.0.0.1
issue_cert other other-service.hedgefund.lab \
  spiffe://hedgefund.lab/ns/trading/sa/other-service other \
  alt_names=other-service.hedgefund.lab

bao6 secrets enable transit
bao6 write -f transit/keys/positions type=aes256-gcm96
bao6 audit enable file file_path=/tmp/openbao-audit.log
bao6 audit list
```

**Lecture pas à pas** : la PKI interne génère une racine auto-signée et trois rôles. Chaque rôle n'autorise qu'un URI SAN précis, ce qui applique le moindre privilège à l'émission : un service compromis ne peut pas demander le certificat d'un autre. Les certificats ont une durée d'une heure, avec un SAN DNS pour joindre le service et, pour l'API, le SAN IP `127.0.0.1` utilisé par `curl` ; la chaîne complète est concaténée pour le serveur TLS. `transit/keys/positions` crée une KEK AES-256-GCM. L'audit fichier local est activé pour le laboratoire ; en production, envoyez-le vers un stockage immuable. Vérifiez les empreintes, dates et SAN : `openssl x509 -in gateway.crt -noout -dates -ext subjectAltName` et `openssl x509 -in api.crt -noout -ext subjectAltName` (l'API doit présenter `IP Address:127.0.0.1` et son URI).

### Étape 2 : Chiffrer les positions avec enveloppe et jeton Transit restreint

```bash
cat > positions-decrypt.hcl <<'HCL'
path "transit/decrypt/positions" {
  capabilities = ["update"]
}
HCL
bao6 policy write positions-decrypt - < positions-decrypt.hcl
API_TRANSIT_TOKEN=$(bao6 token create -policy=positions-decrypt -ttl=1h -field=token)
printf '%s' "$API_TRANSIT_TOKEN" > api-transit.token
chmod 600 api-transit.token

openssl rand 32 > dek.bin
DEK_WRAPPED=$(bao6 write -field=ciphertext transit/encrypt/positions \
  plaintext="$(base64 -w0 dek.bin)")
DEK_WRAPPED="$DEK_WRAPPED" python3 - <<'PY'
import base64, json, os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

dek = open("dek.bin", "rb").read()
nonce = os.urandom(12)
payload = json.dumps({
    "positions": [
        {"instrument": "AAPL", "qty": 1200, "pnl": 42000.0},
        {"instrument": "EURUSD", "qty": -500000, "pnl": -1200.5},
    ]
}).encode()
ct = AESGCM(dek).encrypt(nonce, payload, b"positions-v1")
envelope = {
    "alg": "AES-256-GCM",
    "nonce": base64.b64encode(nonce).decode(),
    "ciphertext": base64.b64encode(ct).decode(),
    "aad": "positions-v1",
    "wrapped_dek": os.environ["DEK_WRAPPED"],
}
open("positions.enc.json", "w", encoding="utf-8").write(json.dumps(envelope))
PY
shred -u dek.bin
jq '{alg, aad, wrapped_dek_prefix:(.wrapped_dek[0:20])}' positions.enc.json

bao6_as "$API_TRANSIT_TOKEN" write -field=ciphertext transit/encrypt/positions \
  plaintext="AAAA" || true
```

Attendu : `api-transit.token` ne permet que `transit/decrypt/positions` ; la tentative d'encrypt avec ce jeton échoue en 403. La DEK en clair est détruite après enveloppement ; seules la DEK enveloppée et les données chiffrées restent sur disque. Le jeton Transit est un secret de service : il est stocké dans un fichier local pour le lab, à remplacer en production par une auth de charge (AppRole/Kubernetes/SPIFFE fédéré) et une injection mémoire.

### Étape 3 : Démarrer Keycloak et obtenir un jeton utilisateur OIDC

```bash
docker run --name keycloak-tp6 -d -p 8080:8080 \
  -e KC_BOOTSTRAP_ADMIN_USERNAME=admin \
  -e KC_BOOTSTRAP_ADMIN_PASSWORD='Admin-Lab-Password-1' \
  quay.io/keycloak/keycloak:26.4 start-dev

for i in $(seq 1 90); do
  [ "$(curl -s -o /dev/null -w '%{http_code}' \
    http://localhost:8080/realms/master/.well-known/openid-configuration || true)" = "200" ] && break
  sleep 1
done

kc6() { docker exec keycloak-tp6 /opt/keycloak/bin/kcadm.sh "$@"; }
kc6 config credentials --server http://localhost:8080 --realm master \
  --user admin --password 'Admin-Lab-Password-1'
kc6 create realms -s realm=capstone -s enabled=true
kc6 create clients -r capstone \
  -s clientId=positions-spa -s enabled=true -s publicClient=true \
  -s standardFlowEnabled=true -s directAccessGrantsEnabled=false \
  -s 'redirectUris=["http://localhost:8081/callback"]' \
  -s 'attributes={"pkce.code.challenge.method":"S256"}'
kc6 create clients -r capstone \
  -s clientId=positions-api -s enabled=true -s publicClient=false \
  -s standardFlowEnabled=false -s directAccessGrantsEnabled=false
kc6 create users -r capstone \
  -s username=bob -s enabled=true -s email=bob@example.org \
  -s firstName=Bob -s lastName=Lab -s emailVerified=true
kc6 set-password -r capstone --username bob --new-password 'Bob-Lab-Password-1'

SPA_UUID=$(kc6 get clients -r capstone -q clientId=positions-spa --fields id | jq -r '.[0].id')
kc6 create "clients/$SPA_UUID/protocol-mappers/models" -r capstone \
  -s name=aud-positions-api -s protocol=openid-connect \
  -s protocolMapper=oidc-audience-mapper \
  -s 'config={"included.client.audience":"positions-api","access.token.claim":"true","id.token.claim":"false"}'
```

Obtenez le jeton utilisateur par Authorization Code + PKCE (même mécanique qu'au TP 5) :

```bash
VERIFIER=$(openssl rand 64 | base64 -w0 | tr '+/' '-_' | tr -d '=')
CHALLENGE=$(printf '%s' "$VERIFIER" | openssl dgst -sha256 -binary | openssl base64 -A | tr '+/' '-_' | tr -d '=')
STATE=$(openssl rand -hex 16); NONCE=$(openssl rand -hex 16)
echo "http://localhost:8080/realms/capstone/protocol/openid-connect/auth?client_id=positions-spa&response_type=code&scope=openid%20profile%20email&redirect_uri=http%3A%2F%2Flocalhost%3A8081%2Fcallback&state=$STATE&nonce=$NONCE&code_challenge=$CHALLENGE&code_challenge_method=S256"
```

Ouvrez l'URL, connectez-vous avec `bob` / `Bob-Lab-Password-1`, copiez le `code` reçu sur `http://localhost:8081/callback` (le navigateur peut afficher une erreur de connexion, seule l'URL compte), puis :

```bash
CODE='<coller_le_code>'
curl -sS -X POST http://localhost:8080/realms/capstone/protocol/openid-connect/token \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  --data-urlencode grant_type=authorization_code \
  --data-urlencode code="$CODE" \
  --data-urlencode redirect_uri='http://localhost:8081/callback' \
  --data-urlencode client_id=positions-spa \
  --data-urlencode code_verifier="$VERIFIER" \
  -o tokens.json
jq -r .access_token tokens.json > user.jwt
jq '{token_type, expires_in, error, error_description}' tokens.json
```

### Étape 4 : Écrire et lancer l'API de positions

```bash
python3 -m venv .venv-tp6
. .venv-tp6/bin/activate
pip install --quiet 'PyJWT[crypto]>=2.10,<3'

cat > positions_api.py <<'PY'
#!/usr/bin/env python3
import base64, json, os, ssl, urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from cryptography import x509
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import jwt
from jwt import PyJWKClient

ISSUER = os.environ.get("ISSUER", "http://localhost:8080/realms/capstone")
AUDIENCE = os.environ.get("AUDIENCE", "positions-api")
BAO_ADDR = os.environ.get("BAO_ADDR", "http://127.0.0.1:8210")
TOKEN_FILE = os.environ.get("API_TRANSIT_TOKEN_FILE", "api-transit.token")
ALLOWED_WORKLOAD = "spiffe://hedgefund.lab/ns/trading/sa/market-gateway"
PORT = int(os.environ.get("PORT", "8443"))
jwks = PyJWKClient(ISSUER + "/protocol/openid-connect/certs")

def workload_uri(cert_der):
    cert = x509.load_der_x509_certificate(cert_der)
    try:
        san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
    except x509.ExtensionNotFound:
        return None
    uris = san.get_values_for_type(x509.UniformResourceIdentifier)
    return uris[0] if uris else None

def transit_decrypt(ciphertext):
    token = open(TOKEN_FILE, encoding="utf-8").read().strip()
    req = urllib.request.Request(
        BAO_ADDR.rstrip("/") + "/v1/transit/decrypt/positions",
        data=json.dumps({"ciphertext": ciphertext}).encode(),
        headers={"X-Vault-Token": token, "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=5) as resp:
        return base64.b64decode(json.load(resp)["data"]["plaintext"])

class Handler(BaseHTTPRequestHandler):
    server_version = "positions-api/1.0"
    def log_message(self, fmt, *args):
        print("api:", fmt % args, flush=True)
    def send_json(self, status, body):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def do_GET(self):
        if self.path not in ("/v1/positions", "/healthz"):
            self.send_json(404, {"error": "not_found"}); return
        cert_der = self.connection.getpeercert(binary_form=True)
        uri = workload_uri(cert_der) if cert_der else None
        if uri != ALLOWED_WORKLOAD:
            print(f"refus workload uri={uri}", flush=True)
            self.send_json(403, {"error": "workload_identity_not_allowed"}); return
        if self.path == "/healthz":
            self.send_json(200, {"status": "ok"}); return
        auth = self.headers.get("Authorization", "")
        if not auth.startswith("Bearer "):
            self.send_json(401, {"error": "missing_bearer"}); return
        token = auth[7:].strip()
        try:
            key = jwks.get_signing_key_from_jwt(token).key
            claims = jwt.decode(
                token, key, algorithms=["RS256"], audience=AUDIENCE,
                issuer=ISSUER, leeway=30,
                options={"require": ["iss", "aud", "exp", "iat", "sub"]},
            )
        except Exception as exc:
            print(f"refus jwt {type(exc).__name__}: {exc}", flush=True)
            self.send_json(401, {"error": "invalid_token"}); return
        envelope = json.load(open("positions.enc.json", encoding="utf-8"))
        try:
            dek = transit_decrypt(envelope["wrapped_dek"])
            plaintext = AESGCM(dek).decrypt(
                base64.b64decode(envelope["nonce"]),
                base64.b64decode(envelope["ciphertext"]),
                envelope["aad"].encode(),
            )
        except Exception as exc:
            print(f"refus decrypt {type(exc).__name__}: {exc}", flush=True)
            self.send_json(403, {"error": "decrypt_failed"}); return
        positions = json.loads(plaintext)
        user = claims.get("preferred_username", claims["sub"])
        print(f"audit user={user} workload={uri} positions={len(positions['positions'])}", flush=True)
        self.send_json(200, {"user": user, "workload": uri, "positions": positions["positions"]})

ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx.minimum_version = ssl.TLSVersion.TLSv1_3
ctx.load_cert_chain("api.fullchain.crt", "api.key")
ctx.load_verify_locations("pki-ca.pem")
ctx.verify_mode = ssl.CERT_REQUIRED
server = HTTPServer(("127.0.0.1", PORT), Handler)
server.socket = ctx.wrap_socket(server.socket, server_side=True)
print(f"positions-api écoute sur https://127.0.0.1:{PORT}", flush=True)
server.serve_forever()
PY

python3 positions_api.py > api.log 2>&1 &
echo $! > api.pid
sleep 1
cat api.log
```

**Lecture pas à pas** : le serveur TLS exige un certificat client signé par la CA interne (`CERT_REQUIRED`) et TLS 1.3. Le handler extrait l'URI SAN du certificat client et n'accepte que `market-gateway`. Il valide ensuite le Bearer JWT avec le JWKS Keycloak, l'émetteur, l'audience `positions-api` et les dates. Enfin, il demande à OpenBao de déchiffrer la DEK avec le jeton Transit restreint, puis déchiffre les positions en AES-GCM avec l'AAD. Les deux preuves sont indépendantes : un jeton valide sans bon certificat échoue, et un bon certificat sans jeton valide échoue.

### Étape 5 : Appel nominal et tests négatifs

```bash
CURL_TLS=(--cacert pki-ca.pem --cert gateway.crt --key gateway.key)
API=https://127.0.0.1:8443

curl -sS "${CURL_TLS[@]}" -H "Authorization: Bearer $(cat user.jwt)" \
  "$API/v1/positions" | jq .
```

Attendu : HTTP 200, `user: "bob"`, `workload: "spiffe://hedgefund.lab/ns/trading/sa/market-gateway"`, deux positions. Testez les refus :

```bash
# 1) Aucun certificat client : échec de handshake TLS
curl -sS --cacert pki-ca.pem -H "Authorization: Bearer $(cat user.jwt)" \
  "$API/v1/positions" || true

# 2) Bon certificat mais identité de charge non autorisée : 403
curl -sS --cacert pki-ca.pem --cert other.crt --key other.key \
  -H "Authorization: Bearer $(cat user.jwt)" "$API/v1/positions" \
  -w '\nHTTP %{http_code}\n'

# 3) Bonne identité de charge mais aucun Bearer : 401
curl -sS "${CURL_TLS[@]}" "$API/v1/positions" -w '\nHTTP %{http_code}\n'

# 4) Jeton modifié : 401
python3 - <<'PY'
t = open("user.jwt").read().strip().split(".")
t[1] = t[1][:-1] + ("A" if t[1][-1] != "A" else "B")
open("user.tampered.jwt", "w").write(".".join(t))
PY
curl -sS "${CURL_TLS[@]}" -H "Authorization: Bearer $(cat user.tampered.jwt)" \
  "$API/v1/positions" -w '\nHTTP %{http_code}\n'

# 5) Jeton valide mais mauvaise audience attendue : 401
PORT=8444 AUDIENCE=other-api python3 positions_api.py > api-wrong-aud.log 2>&1 &
WRONG_PID=$!
sleep 1
curl -sS --cacert pki-ca.pem --cert gateway.crt --key gateway.key \
  -H "Authorization: Bearer $(cat user.jwt)" https://127.0.0.1:8444/v1/positions \
  -w '\nHTTP %{http_code}\n'
kill "$WRONG_PID"
```

Attendus : (1) erreur TLS de curl (handshake ou certificat requis), pas de réponse JSON ; (2) `403 workload_identity_not_allowed` ; (3) `401 missing_bearer` ; (4) `401 invalid_token` ; (5) `401 invalid_token` avec un motif d'audience dans `api-wrong-aud.log`. Les refus sont visibles dans `api.log` (motifs) et, pour l'audit OpenBao, dans le journal du conteneur.

### Étape 6 : Rotation et audit

Simulez une rotation de la KEK Transit sans coupure :

```bash
bao6 write -f transit/keys/positions/rotate
curl -sS "${CURL_TLS[@]}" -H "Authorization: Bearer $(cat user.jwt)" \
  "$API/v1/positions" | jq '.positions | length'

OLD_WRAPPED=$(jq -r .wrapped_dek positions.enc.json)
NEW_WRAPPED=$(bao6 write -field=ciphertext transit/rewrap/positions \
  ciphertext="$OLD_WRAPPED")
jq --arg w "$NEW_WRAPPED" '.wrapped_dek = $w' positions.enc.json > positions.new.json
mv positions.new.json positions.enc.json
curl -sS "${CURL_TLS[@]}" -H "Authorization: Bearer $(cat user.jwt)" \
  "$API/v1/positions" | jq '{user, count:(.positions|length)}'
```

Attendu : après rotation, l'ancienne enveloppe est encore déchiffrable (OpenBao conserve les versions précédentes selon sa politique) ; après `rewrap`, la nouvelle enveloppe utilise la dernière version de KEK et l'API répond toujours. Vérifiez :

```bash
bao6 read transit/keys/positions | jq '{name:.data.name, latest:.data.latest_version}'
bao6 audit list
docker exec openbao-tp6 tail -n 5 /tmp/openbao-audit.log | jq -c '{type, path:.request.path, status:.response.status}' 2>/dev/null || true
```

Attendu : `latest_version` vaut 2 ; le journal d'audit montre les appels `transit/decrypt/positions` et les refus d'encrypt avec le jeton API. En production, ces journaux partent vers le SIEM et l'alerte porte sur les refus répétés et les rotations non planifiées.

### Étape 7 : Livrables d'architecture et runbook

Rédigez `architecture.md` (une à deux pages) avec les rubriques suivantes :

1. **Contexte et actifs** : positions, ordres, données clients, secrets ; niveaux de criticité.
2. **Schéma** : utilisateurs, IdP, gateway, API, SPIRE/PKI, coffre, Transit/KMS, SIEM ; flux numérotés.
3. **Frontières de confiance** : Internet, DMZ, trading, administration, HSM ; ce qui traverse et comment.
4. **Identités et secrets** : inventaire, émetteur, durée de vie, mécanisme de rotation, révocation, propriétaire.
5. **Décisions (ADR)** : au moins trois décisions (par exemple certificats courts + SPIRE plutôt que secrets statiques ; OIDC + mTLS pour l'accès humain ; enveloppe Transit avec politiques séparées), avec options et conséquences.
6. **Modèle de menaces** : cinq menaces concrètes et contrôles/test associés.
7. **Exploitation** : journaux, alertes, SLO, mode dégradé, sauvegardes/restauration.
8. **Risques résiduels et plan** : ce que le lab ne couvre pas (CRL/OCSP, HSM physique, fédération multi-cloud, DLP, etc.).

Rédigez `incident-runbook.md` avec au moins le scénario « certificat de charge gateway compromis » : détection, preuves, confinement (révocation/rotation, blocage), éradication, rétablissement, notifications, et test de validation. Inspirez-vous du module 7 ; incluez les commandes adaptées à votre maquette (`bao6 pki/revoke`, émission d'un nouveau certificat, redémarrage de l'API, vérification des refus).

### Critères de réussite

- [ ] OpenBao fournit une PKI avec trois rôles à URI SAN distincts et Transit avec la clé `positions`.
- [ ] Un jeton utilisateur OIDC `bob` avec `aud` contenant `positions-api` est obtenu par Authorization Code + PKCE.
- [ ] L'API exige mTLS (CA interne), vérifie l'URI SAN `market-gateway`, valide le JWT (signature, `iss`, `aud`, `exp`) et déchiffre l'enveloppe via Transit.
- [ ] L'appel nominal retourne 200 avec `user: bob`, le workload attendu et les positions.
- [ ] Les cinq tests négatifs échouent avec les codes/motifs attendus.
- [ ] Le jeton Transit de l'API ne peut pas chiffrer (403) et la DEK en clair n'existe plus sur disque.
- [ ] La rotation Transit + `rewrap` n'interrompt pas le service ; le journal d'audit est exploitable.
- [ ] `architecture.md` et `incident-runbook.md` sont livrés et cohérents avec l'implémentation.

### Nettoyage

```bash
kill "$(cat api.pid)" 2>/dev/null || true
deactivate || true
rm -rf .venv-tp6 tokens.json user.jwt user.tampered.jwt api-transit.token \
  positions.enc.json positions.new.json api.log api-wrong-aud.log api.pid \
  pki-ca.pem gateway.* api.* other.* positions-decrypt.hcl architecture.md incident-runbook.md
docker rm -f openbao-tp6 keycloak-tp6
```

> **À savoir expliquer** : pourquoi l'API exige à la fois mTLS et un jeton OIDC, pourquoi le certificat possède un URI SAN et pas seulement un CN, pourquoi la DEK enveloppée peut survivre à la perte de la DEK en clair, et pourquoi la rotation KEK ne nécessite pas de rechiffrer toutes les positions. mTLS prouve la charge appelleuse ; le jeton OIDC prouve l'utilisateur et son audience. L'URI SAN porte l'identité de charge de façon vérifiable. La DEK enveloppée est protégée par la KEK du coffre ; `rewrap` remplace uniquement l'enveloppe. La KEK change sans toucher aux données chiffrées par la DEK.

## 8.6 Revue d'architecture et passage en production

Avant de déployer une telle plateforme, organisez une revue avec sécurité, plateforme, exploitation et une partie prenante métier. Utilisez une grille simple :

| Axe | Questions clés | Preuve attendue |
|---|---|---|
| Identité | Qui émet quoi, pour qui, combien de temps ? | Inventaire des identités et propriétaires à jour. |
| Moindre privilège | Un service peut-il lire les secrets d'un autre ou administrer sa clé ? | Politiques et tests de refus croisés. |
| Disponibilité | Que se passe-t-il si l'IdP, le coffre ou SPIRE tombe ? | Scénario de panne testé, RTO/RPO validés. |
| Révocation | En combien de temps coupe-t-on un accès compromis ? | Exercice de révocation chronométré. |
| Audit | Peut-on reconstituer une action et la conserver ? | Requête SIEM, rétention, intégrité. |
| Changement | Comment déploie-t-on une politique ou une clé ? | Pipeline, revue, rollback, tests. |
| Tiers | Que se passe-t-il si un fournisseur change ses tarifs ou arrête un service ? | Plan de sortie, formats ouverts, export des clés/données. |
| Réglementation | Les obligations DORA/NIS2 et locales sont-elles couvertes ? | Registre des risques, procédures de notification, tests. |

**Passage en production par étapes** : commencer par un périmètre pilote (une API, un cas d'usage), instrumenter avant d'élargir, migrer les secrets statiques progressivement, garder une période de double fonctionnement, puis éliminer les anciens chemins. Ne mélangez pas migration et refonte fonctionnelle majeure : en cas d'incident, il faut pouvoir revenir en arrière.

## 8.7 Quiz

1. **Pourquoi une API doit-elle vérifier à la fois l'identité de la charge (mTLS/SVID) et le jeton utilisateur OIDC ?**
   - A. Parce que l'un prouve le service appelant et l'autre l'utilisateur et ses droits ; une défaillance d'un contrôle ne donne pas tout accès.
   - B. Pour ralentir les requêtes.
   - C. Parce que mTLS remplace la signature JWT.
   - D. Parce que les jetons OIDC ne sont pas signés.

2. **Quel est l'intérêt d'un URI SAN `spiffe://...` dans un certificat de charge de travail ?**
   - A. Chiffrer le certificat.
   - B. Remplacer la date d'expiration.
   - C. Porter une identité de charge vérifiable et stable, indépendante du nom DNS ou de l'IP.
   - D. Permettre à tous les services de partager le même certificat.

3. **Après rotation de la KEK Transit, pourquoi les données chiffrées restent-elles lisibles sans rechiffrement complet ?**
   - A. Parce que la KEK chiffre directement les positions.
   - B. Parce que le chiffrement AES-GCM est réversible sans clé.
   - C. Parce que la rotation supprime les anciennes clés immédiatement.
   - D. Parce que les positions sont chiffrées par la DEK et que seule l'enveloppe de la DEK est mise à jour par `rewrap`.

4. **Quel est le bon mode dégradé si l'IdP est indisponible pour une application de consultation en lecture seule ?**
   - A. Désactiver l'authentification pour tout le monde sans limite.
   - B. Utiliser une session locale courte déjà établie et limitée, avec contrôles compensatoires, journalisation renforcée et retour à la normale planifié.
   - C. Donner le root token du coffre aux utilisateurs.
   - D. Basculer toutes les écritures en accès anonyme.

5. **Quel élément est le plus utile pour prouver qu'un accès a été révoqué en moins de cinq minutes ?**
   - A. Un exercice chronométré avec journaux montrant la révocation, le refus effectif de l'ancien accès et la continuité du service légitime.
   - B. Une politique signée affirmant que la révocation est rapide.
   - C. Une capture d'écran de l'interface d'administration.
   - D. Un fichier README décrivant l'architecture.

<details><summary>Réponses</summary>

1. **A.** mTLS/SVID authentifie la charge de travail ; le jeton OIDC authentifie l'utilisateur et porte ses rôles/scopes. La combinaison est une défense en profondeur : un service compromis sans jeton utilisateur valide ou un jeton volé sans identité de charge autorisée ne suffit pas.
2. **C.** L'URI SAN SPIFFE identifie la charge de façon stable et vérifiable, indépendamment de l'adresse réseau. Il ne chiffre rien et ne remplace ni l'expiration ni la révocation ; chaque charge doit avoir sa propre identité.
3. **D.** Les positions sont chiffrées avec une DEK AES-GCM ; la KEK ne protège que l'enveloppe de la DEK. `rewrap` ré-enveloppe la DEK avec la nouvelle version de KEK, les données restent inchangées. Les anciennes versions de clés sont conservées le temps de la transition.
4. **B.** Un mode dégradé doit être explicite, limité dans le temps et compensé : sessions courtes, lecture seule, journalisation renforcée, approbation et retour à la normale. Désactiver l'authentification ou donner des privilèges admin n'est pas un mode dégradé acceptable.
5. **A.** La preuve est un test réel chronométré, avec journaux et vérification que l'ancien accès est refusé et que le service légitime continue. Une politique ou une capture d'écran ne démontre pas l'effectivité.

</details>
<!-- DETAIL:FIN -->
