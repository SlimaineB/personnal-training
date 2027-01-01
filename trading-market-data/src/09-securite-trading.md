# Module 9 : Sécurité des systèmes de trading

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir** : Le modèle de menace part des actifs (ordres, positions, secrets, risk, kill switch, artefacts) et des traversées de frontières. Identités séparées par stratégie et environnement, mTLS, validation stricte avant tout effet de bord, anti-rejeu par séquence et idempotence. Secrets dans un coffre avec rotation et accès d'urgence tracé ; moindre privilège et segmentation jusqu'aux services ; kill switch et risk indépendants et testés. Protégez la chaîne de build et les fournisseurs, détectez par le comportement et la corrélation, et en incident : contenir, préserver les preuves avant de restaurer.

## 3. La construction mentale

![Sécurité des systèmes de trading](assets/diagrams/securite-trading.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **9.1 Modèle de menace, actifs et frontières de confiance**
- **9.2 Sessions, identités, validation des messages et anti-rejeu**
- **9.3 Secrets, accès d'urgence, segmentation et kill switch**
- **9.4 Chaîne d'approvisionnement et risque fournisseur**
- **9.5 Détection comportementale, réponse et preuves**
- **Pièges fréquents de la sécurité**

## 4. Le mécanisme réel

### 9.1 Modèle de menace, actifs et frontières de confiance

Une plateforme de trading est une cible de choix : un ordre non autorisé coûte cher, une fuite de stratégie détruit un avantage, une indisponibilité bloque une position. Un **modèle de menace** utile part des **actifs** et des chemins d'attaque, pas d'une liste de produits. Les actifs prioritaires sont les ordres et leur intention (stratégie, signal, quantité, prix), les positions et soldes, les credentials de session et clés de signature, les limites de risque et le kill switch, le code et les artefacts de build, les données de marché et leur intégrité, les journaux d'audit et les données de référence. Pour chacun, notez la valeur pour l'attaquant, la confidentialité, l'intégrité et la disponibilité attendues, ainsi que son propriétaire.

Les **acteurs** incluent l'attaquant externe opportuniste ou ciblé, l'insider malveillant ou négligent, le fournisseur ou prestataire compromis, la chaîne d'approvisionnement logicielle, le compte de service mal configuré et l'erreur d'exploitation. Les **frontières de confiance** séparent Internet et accès distants, le réseau bureautique, le réseau de production, la zone de market data, la zone d'ordres, la zone d'administration, la zone de build et le coffre de secrets. Chaque traversée de frontière doit être identifiée, authentifiée, autorisée, chiffrée si nécessaire et journalisée. Un pare-feu qui cloisonne un réseau « interne » ne dispense pas de ces contrôles.

| Menace | Exemple concret | Contrôle préventif | Détection |
| --- | --- | --- | --- |
| Usurpation de session | vol de clé FIX, fixation de session | mTLS, clé par session, allowlist IP, rotation | erreurs d'auth, nouvelle IP, double session |
| Injection d'ordre | champ malformé, prix ou quantité aberrants | validation de schéma, contrôles pré-trade, rejet | rejets, ordres hors limites, `ClOrdID` inattendu |
| Rejeu de message | rejeu d'un ordre valide capturé | séquence, nonce, horodatage, idempotence | doublons, séquence incohérente, âge du message |
| Élévation de privilèges | service market data autorisé à trader | identités séparées, ACL réseau, moindre privilège | appel d'API interdit, changement de rôle |
| Compromission de build | dépendance malveillante, artefact modifié | lockfile, signature, provenance, revue | écart de hash, dépendance nouvelle, alerte scanner |
| Abus insider | modification de limite, export de stratégie | MFA, séparation des tâches, double validation | accès hors horaires, export anormal, changement de config |
| Déni de service | saturation de la passerelle, épuisement de file | quotas, backpressure, limitation de débit | latence, drops, épuisement ressource |
| Fuite de secrets | secret dans un log ou une image | masquage, coffre, scan de secrets | alerte scanner, accès coffre anormal |

Un modèle de menace se lit par **scénarios** : « un attaquant obtient un accès en lecture au dépôt ; peut-il modifier un artefact déployé ? », « un fournisseur de market data est compromis ; peut-il envoyer un ordre ? », « un opérateur de supervision peut-il désactiver le risk ? ». Pour chaque scénario, identifiez les contrôles qui cassent la chaîne et ceux qui ne font que ralentir. Un contrôle ni testé ni surveillé n'est pas une garantie.

### 9.2 Sessions, identités, validation des messages et anti-rejeu

Une session de trading doit être **nominative pour le service** : une identité par stratégie, par environnement et si possible par venue, jamais un compte partagé. Authentifiez mutuellement les parties lorsque le protocole le permet (**mTLS**, TLS mutuel où chaque côté présente un certificat), chiffrez le transport si le réseau n'est pas physiquement dédié, et restreignez les sources par adresse ou attestation d'identité. Les clés et certificats ont une durée de vie courte et se renouvellent sans interruption. Côté FIX, vérifiez `SenderCompID`, `TargetCompID`, séquences, `SendingTime` avec une tolérance de dérive, `PossDupFlag` et `OrigSendingTime` ; refusez les messages trop anciens ou trop futurs et journalisez le rejet sans divulguer de secret.

La **validation des messages** s'effectue avant tout effet de bord : schéma, types, bornes, champs obligatoires, taille maximale, cohérence croisée (symbole autorisé pour le compte, quantité multiple du lot, prix multiple du tick, devise, côté), et refus des champs inconnus selon la politique. Un message syntaxiquement valide mais absurde métier : prix à zéro, quantité négative, notionnel énorme, instrument non autorisé : doit être rejeté par le pré-trade, pas par la venue. L'**injection** peut venir d'un champ texte, d'un identifiant, d'une désérialisation ou d'un parseur : pas d'évaluation dynamique, taille de message bornée, et les erreurs de parsing sont traitées comme des événements de sécurité.

Contrôlez le **débit et la répétition** : quota par session et par stratégie, limite de messages par seconde, détection des rafales anormales, protection contre le rejeu par séquence et idempotence. Une session compromise peut envoyer des ordres parfaitement valides : la détection repose alors sur le comportement (volume, instruments, horaires, prix, annulations) et sur la capacité à révoquer vite l'identité. Prévoyez une procédure de **révocation de session** : couper l'identité, invalider les clés, annuler les ordres ouverts via un canal séparé, réconcilier et préserver les preuves.

### 9.3 Secrets, accès d'urgence, segmentation et kill switch

Un secret ne doit exister qu'à l'endroit où il est utilisé et pour la durée nécessaire. Utilisez un coffre ou un **HSM** (module de sécurité matériel) pour les racines de confiance, des secrets dynamiques à durée courte pour les sessions et les bases, et une enveloppe de chiffrement avec rotation des clés de données. Le processus de trading reçoit une référence ou un jeton éphémère, pas un mot de passe permanent. En mémoire, évitez les copies inutiles, les logs et les dumps : en cas de compromission, considérez que tout secret chargé a pu fuir et rotationnez-le. Les variables d'environnement sont lisibles par le processus et parfois par des diagnostics ; préférez un agent local ou une API de coffre avec attestation.

Les **logs** sont filtrés à la source : liste noire des champs sensibles (mot de passe, clé, jeton, compte), masquage structurel, pas de dump de message brut contenant un secret, contrôle des journaux de debug en production. Scannez dépôts, images et artefacts à la recherche de secrets : un secret trouvé dans l'historique Git reste compromis même après suppression du fichier, il faut le rotationner. Les sauvegardes et exports sont chiffrés et soumis aux mêmes contrôles d'accès que la production.

L'**accès d'urgence** (*break-glass*) est un cas à part : il doit rester possible quand le coffre ou l'authentification normale est indisponible, mais jamais silencieux. Concevez-le avec une identité dédiée, un secret scellé, une double validation ou un code à usage unique, une alerte immédiate, une durée de validité courte et une révocation automatique. L'usage est justifié, revu après coup et limité aux opérations nécessaires (annuler des ordres, activer le kill switch), pas à la modification des limites ni à l'export des données. Testez la procédure et vérifiez que l'alerte arrive vraiment.

La **segmentation** sépare réseau et identités par fonction : zone market data en lecture seule, zone d'ordres, zone de risque, zone d'administration, zone de stockage, zone de build. Un service de market data ne doit posséder ni identité d'envoi d'ordres, ni route vers la passerelle d'ordres, ni permission de modifier les limites. Un service de décision ne doit pas pouvoir modifier sa propre limite ni désactiver le kill switch. Limitez les flux sortants (*egress*) aux destinations nécessaires : une exfiltration ou un appel de commande vers l'extérieur est un signal fort. Appliquez le **moindre privilège** aux humains comme aux services : rôles séparés entre développeur, déployeur, opérateur, risk manager et auditeur, séparation des tâches pour les limites, les contreparties et les corrections de position, revue périodique des droits, suppression des comptes inactifs. Les sessions d'administration passent par un bastion avec MFA et enregistrement, jamais par un accès direct depuis un poste bureautique.

Le **kill switch** et le **risk** sont des actifs de sécurité de premier ordre. Ils doivent être indépendants du chemin de décision (composant ou canal distinct), protégés contre la modification non autorisée et capables de fonctionner en mode dégradé. Un kill switch qui partage processus, base ou identité avec la stratégie peut être désactivé par la même compromission. Prévoyez au moins deux mécanismes : un arrêt logiciel avec authentification forte et double validation, et un arrêt d'infrastructure (coupure réseau, arrêt de session côté venue) documenté. Le kill switch laisse passer les annulations, les interrogations de statut et la réconciliation ; il est testé périodiquement, y compris en conditions dégradées, et son état est visible et journalisé.

### 9.4 Chaîne d'approvisionnement et risque fournisseur

La **chaîne de build** transforme code et dépendances en artefact exécuté ; chaque étape se protège. Dépôts avec revue obligatoire et branches protégées, *lockfiles* et versions épinglées, dépendances internes miroirées et scannées, construction reproductible dans un environnement isolé, artefacts signés et publiés avec provenance (**SBOM**, nomenclature des composants logiciels, et attestations de build), déploiement qui vérifie signature et digest. Un pipeline compromis peut modifier le code sans toucher au dépôt : limitez ses droits, séparez les secrets de build des secrets de production et journalisez les accès aux artefacts. Les mises à jour de dépendances passent par revue et tests, pas par fusion automatique sans contrôle.

Le **risque fournisseur** couvre logiciels, données de marché, venues, hébergeurs et prestataires. Évaluez sécurité et continuité, exigences contractuelles (notification d'incident, audit, localisation des données, réversibilité), dépendances critiques et plans de sortie. Pour une venue ou un fournisseur de market data, vérifiez authentification, intégrité du flux, séparation des flux, procédures en cas de compromission et capacité à fournir des preuves. Un fournisseur compromis peut injecter des données ou des messages : traitez ses entrées comme non fiables et validez-les comme toute autre source.

### 9.5 Détection comportementale, réponse et preuves

La détection d'un abus sur une plateforme de trading ne se limite pas aux signatures : un ordre autorisé peut être malveillant. Construisez des détections sur les comportements et les invariants métier : ordre sur un instrument hors du périmètre de la stratégie, quantité ou notionnel dépassant l'historique, pic d'annulations, envoi depuis une nouvelle adresse ou session, connexion hors horaires, changement de limite hors procédure, accès au coffre sans déploiement associé, export massif de ticks ou de positions, lecture de secrets par un service qui ne les utilise pas, binaire non signé, configuration modifiée sans changement approuvé. Chaque détection précise sa source, son seuil, sa fenêtre, son risque de faux positif et la réponse attendue.

**Corrélez** les journaux de session, d'ordres, d'accès, de configuration, de build et d'infrastructure dans un système central avec horodatage cohérent et identifiants communs (`ClOrdID`, identité de service, session, adresse, hash d'artefact). Une alerte isolée sur un rejet est du bruit ; la même identité qui échoue en authentification, se reconnecte depuis une autre adresse puis envoie un ordre hors limite est une chaîne d'attaque. Utilisez des **tokens canaris** (credentials factices, fichiers leurres, comptes de test) pour détecter accès non autorisés et exfiltrations. Surveillez aussi les contrôles eux-mêmes : kill switch désactivé, journal d'audit arrêté, agent de sécurité absent, horloge non synchronisée sont des alertes de haute gravité. Classez les alertes par gravité et conséquence (accès à une capacité d'envoi, modification du risk ou du kill switch, fuite de secret, altération d'artefact, exfiltration, déni de service), avec pour chaque niveau un délai d'accusé, un canal, un responsable et une escalade. Testez les détections par exercices contrôlés et mesurez faux positifs et temps de détection.

En cas de suspicion de compromission, la priorité est de protéger les actifs et de préserver les preuves, pas de rétablir le service au plus vite. La séquence est : **détecter et qualifier** (identités, ordres, données, gravité) ; **contenir** (révoquer identités et secrets concernés, isoler les hôtes, bloquer les flux, activer le kill switch si des ordres peuvent partir) ; **préserver** (copier journaux, images mémoire si nécessaire, captures réseau, horodatages, configurations, hashes) ; **éradiquer** (corriger, reconstruire à partir d'artefacts propres) ; **récupérer** (réconciliation complète, vérification des positions et ordres, surveillance renforcée) ; **clôturer** (rapport, actions, notification réglementaire si requise). Ne réutilisez pas une machine compromise sans reconstruction vérifiée ; ne rotationnez pas un secret avant d'avoir compris son usage, sauf risque immédiat, car vous perdriez une preuve.

Les **preuves** de sécurité comprennent journaux d'authentification et de session, journaux d'accès au coffre, journaux de configuration et de changement, alertes et acquittements, captures réseau, hashes des artefacts déployés, résultats de scan, SBOM, rapports d'analyse, chronologie et décisions. Préservez l'intégrité par hash ou signature et documentez la chaîne de conservation. Pour les journaux de trading liés à un incident, appliquez un gel de rétention et empêchez toute purge automatique ; vérifiez que les preuves restent lisibles avec leurs schémas et versions d'outils.

### Pièges fréquents de la sécurité

- **Compte partagé entre stratégies** ou identité de service réutilisée entre environnements : attribution impossible, usurpation facilitée.
- **Clé de session dans une variable d'environnement, un log ou une image** : fuite silencieuse et durable.
- **Croire que le réseau interne est sûr** : segmentation absente, service market data capable d'envoyer des ordres.
- **Kill switch dans le même processus que la stratégie**, ou accès d'urgence non révoqué.
- **Dépendance ou artefact non signé** déployé sans vérification de digest ni SBOM.
- **Rotationner un secret avant d'avoir collecté les preuves**, ou ne jamais tester détections et alertes.

## 5. L'application

**Objectifs du chapitre**

- Construire un modèle de menace pour une plateforme de trading.
- Protéger les sessions, les identités, les secrets et les ordres contre l'injection et l'usurpation.
- Sécuriser la chaîne de build, les accès et le kill switch sans dégrader la capacité de réponse.
- Réaliser l'atelier : auditer une configuration et prioriser les remédiations.

**Mise en pratique guidée**

- **9.2 Atelier : Auditer une configuration** — identifier les écarts et proposer un plan de remédiation priorisé.
  - Étapes : Extension de l'atelier : priorisation par risque et effort · Cas d'incident : clé de session exfiltrée · Pièges fréquents

## 6. La vérification

1. Quels actifs protéger en priorité dans une plateforme de trading ?
2. Pourquoi la séparation market data / ordres est-elle critique ?
3. Comment protéger les secrets et les sessions ?
4. Pourquoi le kill switch doit-il être indépendant du chemin de décision ?
5. Quelles preuves de sécurité conserver pour un audit ?

> **À retenir**
> La sécurité d'une plateforme de trading est une **séparation des privilèges et des chemins** : identités fortes, secrets protégés, sessions chiffrées, build signé, kill switch testé et détection des abus. Un ordre autorisé à tort est déjà un incident.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Construire un modèle de menace pour une plateforme de trading.
> - Protéger les sessions, les identités, les secrets et les ordres contre l'injection et l'usurpation.
> - Sécuriser la chaîne de build, les accès et le kill switch sans dégrader la capacité de réponse.
> - Réaliser l'atelier : auditer une configuration et prioriser les remédiations.

**Durée** : 4 h · **Prérequis** : modules 1 à 8, bases sécurité · **Atelier associé** : audit sécurité.

## 9.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 8, bases de sécurité Linux et TLS, savoir ce qu'est un certificat et une authentification ; le modèle de menace est introduit ici.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Modèle de menace | Inventaire des actifs, adversaires, accès et scénarios redoutés | Sans lui, on protège des composants secondaires et on oublie l'ordre |
| Actif / frontière de confiance | Ce qu'on protège / séparation entre zones de sécurité | Un ordre est un actif à haute valeur ; sa traversée doit être contrôlée |
| Identité de session | Credential propre à une session/stratégie/environnement | Un compte partagé empêche d'attribuer un ordre et facilite l'usurpation |
| mTLS / certificat | TLS mutuel où chaque côté présente un certificat | Authentifie la passerelle et la venue, protège les ordres en transit |
| Injection / rejeu | Message malformé ou ajouté / réémission d'un message capturé | Un champ non validé ou un ordre rejoué peut créer une exposition |
| MFA / accès d'urgence | Facteur supplémentaire / accès exceptionnel tracé | Un accès d'urgence sans expiration ni révocation est une porte dérobée |
| Moindre privilège / séparation des rôles | Chaque service/personne n'a que ses droits utiles | Le market data ne doit pas pouvoir envoyer d'ordres ; l'ops ne modifie pas les limites |
| Coffre / rotation des secrets | Stockage chiffré et renouvellement contrôlé des clés | Un secret exposé dans les logs ou l'environnement permet un ordre frauduleux |
| SBOM / provenance | Inventaire des dépendances et preuve de leur origine | Un fournisseur ou une dépendance compromise peut altérer le code |
| Kill switch indépendant | Arrêt des ordres qui ne dépend pas de l'application compromise | En cas d'intrusion, on doit pouvoir arrêter le trading même si le service est contrôlé |
| Détection comportementale | Surveillance des écarts d'ordre, de débit, de taille, de comportement | Un fraudeur authentifié est détecté par ses actions, pas par son mot de passe |
| Preuve / audit | Journal horodaté, protégé, à accès limité | Permet l'enquête et la réponse réglementaire sans exposer les secrets |

### Schéma : chemin d'un ordre et frontières

```text
zone stratégie (identité, limites) --mTLS--> zone passerelle d'ordres
                                               |- validation stricte des champs
                                               |- contrôle de risque
                                               |- journal d'audit protégé
                                               v
                                           zone venue (mTLS / session)
                                               ^
accès humain : bastion + MFA + moindre privilège, coffre de secrets, sessions tracées
kills switch : chemin séparé, actionnable sans l'application principale
```

> **En production / hedge fund** : Les secrets sont courts, stockés dans un coffre et jamais dans le code, les images ou les variables lisibles. Les identités sont séparées par stratégie, session et environnement, avec un processus de révocation immédiat. Le kill switch, la détection comportementale et les journaux d'audit sont testés comme des contrôles critiques. Une revue de code ou un test d'intrusion cherche l'ordre non autorisé, le rejeu de session et l'élévation de privilèges, pas seulement la compromission du serveur.
>
> **Erreur de débutant** : Utiliser un même compte pour toutes les stratégies, mettre une clé de session dans une variable d'environnement, journaliser des ordres en clair avec les secrets, ou croire qu'un pare-feu protège suffisamment parce que le réseau est « interne ». Une authentification MFA désactivée pour un accès d'urgence non révoqué reste une brèche.
>
> **À savoir expliquer** : Comment un modèle de menace se traduit en contrôles pour les ordres, pourquoi la validation des messages et l'anti-rejeu sont indispensables, comment mTLS et le coffre protègent les sessions, et pourquoi le kill switch doit être indépendant. Expliquez aussi comment on détecte un compte authentifié qui se comporte anormalement.

Une plateforme de trading est une cible de choix : un ordre non autorisé peut coûter cher, une fuite de stratégie peut détruire un avantage, une indisponibilité peut bloquer une position. Le modèle de menace inclut l'attaquant externe, l'insider, le fournisseur compromis, la dépendance logicielle, l'erreur de configuration, le vol de credentials et le déni de service. Chaque actif (ordres, positions, market data, secrets, code) a une valeur et chaque accès doit être justifié.

Les **sessions** doivent être authentifiées, autorisées et, si le réseau n'est pas physiquement dédié, chiffrées. Utilisez des identités par session, des secrets dans un coffre, une rotation, et une séparation des rôles. Ne partagez pas un compte entre stratégies ou environnements. Un message d'ordre doit être validé et signé si le protocole le permet ; l'**injection** d'un ordre ou d'un champ malformé doit être rejetée avant d'atteindre la venue.

Le **moindre privilège** s'applique aux humains et aux services : un service de market data n'a pas besoin d'envoyer des ordres ; un opérateur de supervision n'a pas besoin de modifier les limites de risque. Les accès d'urgence doivent être tracés et révoqués après usage. Les **secrets** ne doivent pas apparaître dans les logs, les images, les variables d'environnement lisibles ou le code.

La **chaîne de build** est une cible : dépendances, images, binaires, schémas, scripts de déploiement. Épinglez les versions, vérifiez les signatures, scannez les vulnérabilités, construisez de façon reproductible et testez les mises à jour. Un composant non patché sur le chemin des ordres est un risque majeur.

Le **kill switch** et les contrôles de risque sont des actifs de sécurité : ils doivent être indépendants du chemin de décision, testés, protégés contre l'usage non autorisé et capables de fonctionner en mode dégradé. Un attaquant qui peut désactiver le risk avant d'envoyer des ordres contourne toute la sécurité.

### Modèle de menace, actifs et frontières de confiance

Un modèle de menace utile part des actifs et des chemins d'attaque, pas d'une liste de produits. Les actifs prioritaires sont : les ordres et leur intention (stratégie, signal, quantité, prix), les positions et soldes, les credentials de session et clés de signature, les limites de risque et le kill switch, le code et les artefacts de build, les données de marché et leur intégrité, les journaux d'audit, et les données de référence. Pour chaque actif, notez la valeur pour l'attaquant, la confidentialité attendue, l'intégrité attendue, la disponibilité attendue et le propriétaire.

Les acteurs incluent l'attaquant externe opportuniste ou ciblé, l'insider malveillant ou négligent, le fournisseur ou prestataire compromis, la chaîne d'approvisionnement logicielle, le compte de service mal configuré, et l'erreur d'exploitation. Les frontières de confiance sont : Internet et accès distants, réseau bureautique, réseau de production, zone de market data, zone d'ordres, zone d'administration, zone de build et de déploiement, et coffre de secrets. Chaque traversée de frontière doit être identifiée, authentifiée, autorisée, chiffrée si nécessaire et journalisée.

| Menace | Exemple concret | Contrôle préventif | Détection |
|---|---|---|---|
| Usurpation de session | vol de clé FIX, fixation de session | mTLS, clé par session, IP allowlist, rotation | erreurs d'auth, nouvelle IP, double session |
| Injection d'ordre | champ malformé, prix/quantité aberrants | validation de schéma, contrôles pré-trade, rejet | rejets, ordres hors limites, `ClOrdID` inattendu |
| Rejeu de message | rejeu d'un ordre valide | séquence, nonce, horodatage, idempotence | doublons, séquence incohérente, âge du message |
| Élévation de privilèges | service market data autorisé à trader | identités séparées, ACL réseau, moindre privilège | appel d'API interdit, changement de rôle |
| Compromission de build | dépendance malveillante, artefact modifié | lockfile, signature, provenance, revue | écart de hash, dépendance nouvelle, alerte scanner |
| Abus insider | modification de limite, export de stratégie | MFA, séparation des tâches, double validation | accès hors horaires, export anormal, changement de config |
| Déni de service | saturation de la passerelle, épuisement de file | quotas, backpressure, limitation de débit | latence, drops, épuisement ressource |
| Fuite de secrets | secret dans un log ou une image | masquage, coffre, scan de secrets | alerte scanner, accès coffre anormal |

Les **chemins d'attaque** se documentent par scénario : « un attaquant obtient un accès en lecture au dépôt ; peut-il modifier un artefact déployé ? », « un fournisseur de market data est compromis ; peut-il envoyer un ordre ? », « un opérateur possède un accès de supervision ; peut-il désactiver le risk ? ». Pour chaque scénario, identifiez les contrôles qui cassent la chaîne et ceux qui ne font que ralentir. Un contrôle qui n'est ni testé ni surveillé n'est pas une garantie.

### Sessions, identités et validation des messages

Une session de trading doit être **nominative pour le service** : une identité par stratégie, par environnement et si possible par venue, pas un compte partagé. Authentifiez mutuellement les parties lorsque le protocole le permet (mTLS), chiffrez le transport si le réseau n'est pas physiquement dédié, et restreignez les sources par adresse ou par attestation d'identité. Les clés et certificats ont une durée de vie courte et sont renouvelés sans interruption. Côté FIX, vérifiez `SenderCompID`, `TargetCompID`, séquences, `SendingTime` avec une tolérance de dérive, `PossDupFlag` et `OrigSendingTime` ; refusez les messages dont l'horodatage est trop ancien ou trop futur, et journalisez le rejet sans divulguer de secret.

La **validation des messages** se fait avant tout effet de bord : schéma, types, bornes, champs obligatoires, taille maximale, cohérence croisée (symbole autorisé pour le compte, quantité multiple du lot, prix multiple du tick, devise, côté), et refus des champs inconnus selon la politique. Un message valide syntaxiquement mais absurde métier (prix à 0, quantité négative, notionnel énorme, instrument non autorisé) doit être rejeté par le pré-trade, pas par la venue. L'**injection** peut venir d'un champ texte, d'un identifiant, d'une désérialisation ou d'un format parseur ; n'utilisez pas d'évaluation dynamique, limitez la taille des messages et traitez les erreurs de parsing comme des événements de sécurité.

Contrôlez le **débit et la répétition** : quota par session et par stratégie, limite de messages par seconde, détection de rafale anormale, protection contre le rejeu par séquence et idempotence. Une session compromise peut envoyer des ordres valides ; la détection repose sur le comportement (volume, instruments, horaires, prix, annulations) et sur la capacité à révoquer rapidement l'identité. Prévoyez une procédure de **révocation de session** : couper l'identité, invalider les clés, annuler les ordres ouverts via un canal séparé, réconcilier et préserver les preuves.

### Secrets, chiffrement et accès d'urgence

Un secret ne doit exister qu'à l'endroit où il est utilisé et pour la durée nécessaire. Utilisez un coffre ou un HSM pour les racines de confiance, des secrets dynamiques à durée courte pour les sessions et les bases de données, et une enveloppe de chiffrement avec rotation des clés de données. Le processus de trading reçoit une référence ou un jeton éphémère, pas un mot de passe permanent. En mémoire, évitez les copies inutiles, les logs et les dumps ; en cas de compromission, considérez que tout secret chargé peut avoir fui et rotationnez-le. Les variables d'environnement sont lisibles par le processus et parfois par des diagnostics : préférez un agent local ou une API de coffre avec attestation.

Les **logs** doivent être filtrés à la source : liste noire de champs sensibles (mot de passe, clé, jeton, compte), masquage structurelle, pas de dump de message brut contenant un secret, et contrôle des journaux de debug en production. Scannez les dépôts, images et artefacts à la recherche de secrets ; un secret trouvé dans l'historique Git reste compromis même après suppression du fichier, il faut le rotationner. Les sauvegardes et exports sont chiffrés et soumis aux mêmes contrôles d'accès que la production.

L'**accès d'urgence** (break-glass) est un cas à part : il doit être possible quand le coffre ou l'authentification normale est indisponible, mais jamais silencieux. Concevez-le avec une identité dédiée, un secret scellé, une double validation ou un code à usage unique, une alerte immédiate, une durée de validité courte et une révocation automatique. L'usage doit être justifié, revu après coup et limité aux opérations nécessaires (par exemple annuler des ordres ou activer le kill switch), pas à la modification des limites ou à l'export des données. Testez la procédure et vérifiez que l'alerte arrive réellement.

### Segmentation, moindre privilège et sécurité du risk

Segmentez le réseau et les identités par fonction : zone market data en lecture seule, zone d'ordres, zone de risque, zone d'administration, zone de stockage, zone de build. Un service de market data ne doit posséder ni identité d'envoi d'ordres, ni route réseau vers la passerelle d'ordres, ni permission de modifier les limites. Un service de décision ne doit pas pouvoir modifier sa propre limite de risque ni désactiver le kill switch. Les flux sortants (egress) doivent être limités aux destinations nécessaires : une exfiltration de données ou un appel de commande vers l'extérieur est un signal fort.

Appliquez le **moindre privilège** aux humains et aux services : rôles séparés entre développeur, déployeur, opérateur de supervision, risk manager et auditeur ; séparation des tâches pour les changements de limites, les ajouts de contreparties et les corrections de position ; revue périodique des droits ; suppression des comptes inactifs. Les accès en lecture aux données de stratégie et aux positions sont aussi sensibles que l'envoi d'ordres. Utilisez des sessions d'administration avec bastion, enregistrement et MFA, et jamais un accès direct depuis un poste bureautique au réseau de production.

Le **kill switch** et le **risk** sont des actifs de sécurité de premier ordre. Ils doivent être indépendants du chemin de décision, hébergés sur un composant ou un canal distinct, protégés contre la modification non autorisée, et capables de fonctionner en mode dégradé. Un kill switch qui dépend du même processus, de la même base ou de la même identité que la stratégie peut être désactivé par la même compromission. Prévoyez au moins deux mécanismes : un arrêt logiciel avec authentification forte et double validation, et un arrêt d'infrastructure (coupure réseau ou arrêt de session côté venue) documenté. Le kill switch doit laisser passer les annulations, les interrogations de statut et la réconciliation ; il doit être testé périodiquement, y compris en conditions dégradées, et son état doit être visible et journalisé.

### Chaîne d'approvisionnement et risque fournisseur

La **chaîne de build** transforme du code et des dépendances en artefact exécuté. Protégez chaque étape : dépôts avec revue obligatoire, branches protégées, lockfiles et versions épinglées, dépendances internes miroirées et scannées, construction reproductible dans un environnement isolé, artefacts signés et publiés avec provenance (SBOM, attestation de build), déploiement qui vérifie la signature et le digest. Un pipeline compromis peut modifier le code sans toucher au dépôt ; limitez les droits du pipeline, séparez les secrets de build des secrets de production, et journalisez les accès aux artefacts. Les mises à jour de dépendances passent par une revue et des tests, pas par un merge automatique sans contrôle.

Le **risque fournisseur** couvre les logiciels, les données de marché, les venues, les hébergeurs et les prestataires. Évaluez la sécurité et la continuité, les exigences contractuelles (notification d'incident, audit, localisation des données, réversibilité), les dépendances critiques et les plans de sortie. Pour une venue ou un fournisseur de market data, vérifiez l'authentification, l'intégrité du flux, la séparation des flux, les procédures en cas de compromission et la capacité à fournir des preuves. Un fournisseur compromis peut injecter des données ou des messages : traitez ses entrées comme non fiables et validez-les comme toute autre source.

## 9.1 Détection, réponse et preuves

La **détection** doit couvrir les connexions anormales, les changements de configuration, les pics d'ordres, les rejets, les erreurs d'authentification, les accès aux secrets et les exports de données. Les logs doivent être protégés en intégrité et conservés selon les obligations.

### Détection comportementale et corrélation

La détection d'un abus sur une plateforme de trading ne se limite pas aux signatures : un ordre autorisé peut être malveillant. Construisez des détections sur les comportements et les invariants métier. Exemples : ordre sur un instrument hors du périmètre de la stratégie, quantité ou notionnel dépassant l'historique, pic d'annulations, envoi depuis une nouvelle adresse ou une nouvelle session, connexion hors horaires, changement de limite de risque hors procédure, accès au coffre sans déploiement associé, export massif de ticks ou de positions, lecture de secrets par un service qui ne les utilise pas, apparition d'un binaire non signé, modification de configuration sans changement approuvé. Chaque détection doit préciser la source, le seuil, la fenêtre, le risque de faux positif et la réponse attendue.

Corrélez les journaux de session, d'ordres, d'accès, de configuration, de build et d'infrastructure dans un système central avec horodatage cohérent et identifiants communs (`ClOrdID`, identité de service, session, adresse, hash d'artefact). Une alerte isolée sur un rejet est du bruit ; la même identité qui obtient une erreur d'authentification, puis se reconnecte depuis une autre adresse et envoie un ordre hors limite est une chaîne d'attaque. Utilisez des **tokens canaris** (credentials factices, fichiers leurres, comptes de test) pour détecter les accès non autorisés et les exfiltrations. Surveillez aussi les contrôles eux-mêmes : un kill switch désactivé, un journal d'audit arrêté, un agent de sécurité absent ou une horloge non synchronisée sont des alertes de sécurité de haute gravité.

Les alertes doivent être classées par gravité et par conséquence : accès non autorisé à une capacité d'envoi d'ordres, modification du risk ou du kill switch, fuite de secret, altération d'artefact, exfiltration de données de marché, déni de service. Pour chaque gravité, définissez un délai d'accusé, un canal, un responsable et une procédure d'escalade. Testez les détections avec des exercices contrôlés (red team, tabletop, injection d'événements synthétiques) et mesurez le taux de faux positifs et le temps de détection. Une règle qui n'a jamais été testée ne fait pas partie du dispositif.

### Réponse à incident de sécurité et preuves

En cas de suspicion de compromission, la priorité est de protéger les actifs et de préserver les preuves, pas de rétablir le service le plus vite possible. Construisez une séquence : **détecter et qualifier** (quelles identités, quels ordres, quelles données, quelle gravité) ; **contenir** (révoquer les identités et secrets concernés, isoler les hôtes, bloquer les flux, activer le kill switch si des ordres peuvent être émis) ; **préserver** (copier les journaux, images mémoire si nécessaire, captures réseau, horodatages, configurations, hashes) ; **éradiquer** (corriger la vulnérabilité, reconstruire les systèmes à partir d'artefacts propres) ; **récupérer** (réconciliation complète, vérification des positions et ordres, surveillance renforcée) ; **clôturer** (rapport, actions, notification réglementaire si requise). Ne réutilisez pas une machine compromise sans reconstruction vérifiée ; ne rotationnez pas un secret avant d'avoir compris son usage, sauf risque immédiat, car vous perdriez une preuve.

Les **preuves** de sécurité comprennent : journaux d'authentification et de session, journaux d'accès au coffre, journaux de configuration et de changement, alertes et acquittements, captures réseau, hashes des artefacts déployés, résultats de scan, SBOM, rapports d'analyse, chronologie et décisions. Préservez l'intégrité par hash ou signature et documentez la chaîne de conservation. Pour les journaux de trading liés à un incident, appliquez un gel de rétention et empêchez toute purge automatique. Vérifiez que les preuves restent lisibles avec leurs schémas et versions d'outils.

## 9.2 Atelier : Auditer une configuration

**Objectif** : identifier les écarts et proposer un plan de remédiation priorisé.

```python
from __future__ import annotations


config = {
    "mfa_for_operators": False,
    "session_encrypted": True,
    "secrets_in_vault": False,
    "least_privilege": True,
    "kill_switch_tested": True,
    "audit_log_protected": True,
    "code_signed": False,
    "vendor_review_done": True,
    "market_data_can_send_orders": True,
}
findings: list[tuple[str, str]] = []
if not config["mfa_for_operators"]:
    findings.append(("haute", "MFA absente pour les operateurs"))
if not config["session_encrypted"]:
    findings.append(("haute", "session non chiffree"))
if not config["secrets_in_vault"]:
    findings.append(("haute", "secrets hors coffre"))
if not config["least_privilege"]:
    findings.append(("haute", "moindre privilege non applique"))
if not config["kill_switch_tested"]:
    findings.append(("haute", "kill switch non teste"))
if not config["audit_log_protected"]:
    findings.append(("moyenne", "journal d'audit non protege"))
if not config["code_signed"]:
    findings.append(("moyenne", "artefacts non signes"))
if not config["vendor_review_done"]:
    findings.append(("moyenne", "revue fournisseur absente"))
if config["market_data_can_send_orders"]:
    findings.append(("haute", "service market data autorise a envoyer des ordres"))
for severity, message in sorted(findings):
    print(f"[{severity}] {message}")
print(f"total={len(findings)}")
```

**Travail demandé** :

1. Pourquoi un service de market data ne doit-il jamais pouvoir envoyer d'ordres ? Quelles frontières réseau et identités appliquez-vous ?
2. Proposez une rotation de secrets sans interrompre les sessions. Quels mécanismes de double secret ou de grâce ?
3. Un opérateur a besoin d'un accès d'urgence pour annuler des ordres. Comment le concevoir, le tracer et le révoquer ?
4. Quelles alertes de sécurité sont pertinentes pour une passerelle d'ordres ? Classez-les par gravité.
5. Comment vérifier qu'un binaire déployé est bien celui qui a été construit et revu ?

**Résultat attendu** : quatre constats, dont MFA, secrets et séparation market data/ordres en haute, et signature en moyenne. Le tri `sorted` affiche les sévérités par ordre alphabétique ; en production, triez par risque métier et effort.

### Extension de l'atelier : priorisation par risque et effort

Le tri alphabétique du code d'atelier n'est pas une priorisation. En production, classez les remédiations par **risque** (impact potentiel × probabilité) et par **effort** (coût et délai), puis par dépendance. Une faille qui permet d'envoyer des ordres est plus prioritaire qu'une signature manquante qui permet seulement de détecter une altération après coup. Le bloc suivant calcule un score et propose un ordre de traitement, en séparant les actions d'urgence, les actions planifiées et les preuves à conserver.

```python
from __future__ import annotations


findings = [
    {"id": "F1", "label": "MFA absente operateurs", "impact": 4, "probabilite": 4, "effort": 2, "bloquant": True},
    {"id": "F2", "label": "secrets hors coffre", "impact": 5, "probabilite": 3, "effort": 3, "bloquant": True},
    {"id": "F3", "label": "market data peut trader", "impact": 5, "probabilite": 5, "effort": 2, "bloquant": True},
    {"id": "F4", "label": "artefacts non signes", "impact": 4, "probabilite": 3, "effort": 2, "bloquant": False},
]


def priorite(finding: dict) -> tuple[int, int, str]:
    risque = finding["impact"] * finding["probabilite"]
    return (-risque, finding["effort"], finding["id"])


for finding in sorted(findings, key=priorite):
    risque = finding["impact"] * finding["probabilite"]
    delai = "immediat" if finding["bloquant"] or risque >= 20 else "planifie_30j"
    print(f"{finding['id']} risque={risque:02d} effort={finding['effort']} delai={delai} {finding['label']}")
print(f"bloquants={sum(1 for f in findings if f['bloquant'])}")
```

Ce classement doit être revu par le propriétaire du risque et non uniquement par l'équipe technique : un impact de 5 sur la capacité d'envoi d'ordres justifie une remédiation immédiate, même si l'effort est élevé. Pour chaque constat, conservez la preuve de correction : capture de configuration, résultat de test, journal de déploiement, validation du kill switch, test de séparation réseau. Un constat fermé sans test de non-régression peut réapparaître lors d'une reconstruction ou d'un changement d'identité.

### Cas d'incident : clé de session exfiltrée

Un secret de session FIX apparaît dans un journal de debug conservé sur un serveur de supervision. L'analyse attribue l'exposition à une capture de message trop verbeuse activée lors d'un incident précédent. Les actions sont : révoquer et rotationner la clé, invalider les sessions dépendantes, examiner les journaux d'ordres et de session pour toute activité anormale sur la période d'exposition, activer le kill switch si des ordres suspects sont détectés, préserver les journaux et captures, vérifier qui a eu accès au serveur, corriger la masquage et le niveau de log, ajouter un scan de secrets et une règle de détection d'accès au coffre. La leçon n'est pas seulement « ne pas logger de secret » : c'est que les journaux de debug de production sont un actif sensible et doivent avoir une durée de vie courte, un accès restreint et une masquage par défaut.

### Pièges fréquents

- **Croire que le chiffrement suffit** : une session chiffrée avec un secret volé reste usurpable. Combinez chiffrement, authentification forte, autorisation par comportement et rotation.
- **Mettre le kill switch dans le même processus que la stratégie** : une compromission ou un crash du processus désactive aussi la protection.
- **Accès de secours permanent** : un compte partagé ou une clé statique « au cas où » devient la voie d'accès la moins contrôlée.
- **Scanner seulement les images finales** : les dépendances et secrets peuvent être dans les couches, les caches de build ou les dépôts internes.
- **Journaliser trop** : trop de données sans protection augmente la surface de fuite et noie les alertes ; journalisez ce qui est nécessaire, protégez l'audit séparément.

### Lecture pas à pas de l'atelier 9 et de l'audit de sécurité

| Constat / contrôle | Ce qu'il vérifie | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| MFA et accès humains | Facteurs, comptes nominatifs, accès d'urgence | Constat en haute si MFA absent | Un accès d'urgence permanent non révoqué annule le contrôle |
| Secrets | Coffre, rotation, absence dans le dépôt, l'image et les logs | Constat en haute si secret exposé | Un secret présent dans un historique Git reste exploitable après suppression du fichier |
| Séparation market data / ordres | Identités et droits distincts par service | Constat en haute si le market data peut envoyer des ordres | Un même certificat partagé entre lecture et écriture |
| Signature / intégrité | Signature des messages ou des artefacts critiques | Constat en moyenne pour le jeu fourni | Une signature non vérifiée à la réception n'apporte aucune garantie |
| Priorisation | Croise sévérité, risque métier, exploitabilité et effort | Actions ordonnées par risque réel | Le tri alphabétique (`sorted`) n'est pas une priorisation de risque |
| Extension pondérée | Ajoute probabilité, impact et coût de remédiation | Classement argumenté | Un score pondéré sans justification reste une opinion |
| Cas clé exfiltrée | Révoque et fait tourner la clé, vérifie les logs, évalue les ordres émis | Mesures tracées, pas d'ordre non autorisé | Faire tourner la clé sans préserver les preuves ni vérifier l'usage abusif |
| Réponse complète | Kill switch si nécessaire, notification, correction, contrôle ultérieur | Incident clos avec preuves | Se limiter à la rotation de clé sans vérifier les sessions actives |

Un audit de sécurité produit des constats **vérifiés par des preuves**, pas des déclarations de configuration. Pour chaque constat, indiquez comment vous l'avez observé, l'impact concret sur les ordres ou les données, la correction proposée et le test qui prouvera la correction.

### Dépannage

- **Service qui ne démarre plus après restriction** : identités, capabilities, chemins autorisés ou secrets.
- **Rotation qui casse les sessions** : absence de double secret, cache trop long ou redémarrage non coordonné.
- **Audit incomplet** : logs non protégés, horodatage incohérent ou rétention trop courte.

## 9.3 Quiz

1. Quels actifs protéger en priorité dans une plateforme de trading ?
2. Pourquoi la séparation market data / ordres est-elle critique ?
3. Comment protéger les secrets et les sessions ?
4. Pourquoi le kill switch doit-il être indépendant du chemin de décision ?
5. Quelles preuves de sécurité conserver pour un audit ?

> **À retenir**
> La sécurité d'une plateforme de trading est une **séparation des privilèges et des chemins** : identités fortes, secrets protégés, sessions chiffrées, build signé, kill switch testé et détection des abus. Un ordre autorisé à tort est déjà un incident.
<!-- DETAIL:FIN -->
