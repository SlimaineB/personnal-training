# Module 9 — Sécurité des systèmes de trading

> [← Module 8](09-module-8-resilience-conformite.md) · [Index](README.md) · [Module 10 →](11-module-10-projet-runbook.md)

## 📖 Leçon du jour

Une plateforme de trading est une cible de choix : un ordre non autorisé coûte cher, une fuite de stratégie détruit un avantage, une indisponibilité bloque une position. Tu sauras construire un **modèle de menace** orienté actifs et frontières, protéger sessions, secrets et ordres, sécuriser la chaîne de build, détecter un abus et répondre sans perdre les preuves.

**Durée** : 4 h · **Prérequis** : modules 1 à 8, bases sécurité Linux et TLS (certificat, authentification) · **Atelier associé** : auditer une configuration.

## 🛫 L'analogie du prof : l'aéroport international

Un aéroport ne protège pas « le bâtiment » : il protège des **zones** (hall public, contrôle de sûreté, piste, tour de contrôle, salle des serveurs) et vérifie chaque **passage** entre zones. Ton badge dit où tu peux aller et pour quoi faire ; un badge de bagagiste n'ouvre pas la cabine de pilotage. Les bagages passent un scanner avant l'avion, pas après. Et il existe une **sortie de secours** qui permet d'évacuer même si le système d'accès est en panne — mais elle déclenche une alarme et se referme derrière toi.

Retiens la règle : **chaque traversée de frontière est identifiée, authentifiée, autorisée, chiffrée si nécessaire et journalisée**. Ton ordre est le passager : il ne monte dans l'avion qu'après le contrôle.

## 9.1 Chemin d'un ordre et frontières de confiance

Un modèle de menace part des **actifs** et des **chemins d'attaque**, pas d'une liste de produits. Actifs prioritaires : ordres et leur intention (stratégie, signal, quantité, prix), positions et soldes, credentials et clés de signature, limites de risque et kill switch, code et artefacts de build, données de marché, journaux d'audit, données de référence. Pour chacun : valeur pour l'attaquant, confidentialité, intégrité, disponibilité attendues et propriétaire.

Les **frontières de confiance** : Internet et accès distants, réseau bureautique, réseau de production, zone de market data, zone d'ordres, zone d'administration, zone de build/déploiement et coffre de secrets. Les acteurs : attaquant externe opportuniste ou ciblé, insider malveillant ou négligent, fournisseur compromis, chaîne d'approvisionnement logicielle, compte de service mal configuré, erreur d'exploitation.

```mermaid
flowchart LR
    subgraph ZS["Zone strategie"]
        S["Strategie - identite dediee, limites"]
    end
    subgraph ZO["Zone passerelle d'ordres"]
        V["Validation stricte des champs"]
        RC["Controle de risque"]
        J["Journal d'audit protege"]
        V --> RC --> J
    end
    subgraph ZV["Zone venue"]
        EX["Venue - session mTLS"]
    end
    S -->|"mTLS, signature"| V
    J -->|"Ordre valide, anti-rejeu"| EX
    H["Acces humain - bastion + MFA"] -.->|"moindre privilege"| ZO
    K["Kill switch independant"] -.->|"coupe les nouveaux ordres"| J
    C["Coffre de secrets"] -.->|"jetons courts"| S
```

Le chemin nominal : la **zone stratégie** émet avec son identité et ses limites, la **zone passerelle** valide les champs, applique le contrôle de risque et écrit un journal d'audit protégé, puis la **zone venue** reçoit l'ordre par mTLS ou session dédiée. L'accès humain passe par un **bastion + MFA** et le moindre privilège, les secrets viennent d'un **coffre**, et le **kill switch** emprunte un chemin séparé, actionnable sans l'application principale.

📐 **[Schéma : chemin d'un ordre, frontières et contrôles](diagrams/securite-trading.svg)**

## 9.2 Modèle de menace et scénarios d'attaque

| Menace | Exemple concret | Contrôle préventif | Détection |
|---|---|---|---|
| Usurpation de session | vol de clé FIX, fixation de session | mTLS, clé par session, IP allowlist, rotation | erreurs d'auth, nouvelle IP, double session |
| Injection d'ordre | champ malformé, prix/quantité aberrants | validation de schéma, contrôles pré-trade, rejet | rejets, ordres hors limites, `ClOrdID` inattendu |
| Rejeu de message | rejeu d'un ordre valide | séquence, nonce, horodatage, idempotence | doublons, séquence incohérente, âge du message |
| Élévation de privilèges | market data autorisé à trader | identités séparées, ACL réseau, moindre privilège | appel d'API interdit, changement de rôle |
| Compromission de build | dépendance malveillante, artefact modifié | lockfile, signature, provenance, revue | écart de hash, dépendance nouvelle, alerte scanner |
| Abus insider | modification de limite, export de stratégie | MFA, séparation des tâches, double validation | accès hors horaires, export anormal, changement de config |

Documente les **chemins d'attaque** par scénario : « un attaquant lit le dépôt ; peut-il modifier un artefact déployé ? », « un fournisseur de market data est compromis ; peut-il envoyer un ordre ? », « un opérateur de supervision peut-il désactiver le risk ? ». Distingue les contrôles qui **cassent** la chaîne de ceux qui la **ralentissent** : un contrôle ni testé ni surveillé n'est pas une garantie.

## 9.3 Sessions, identités et validation des messages

Une session de trading est **nominative pour le service** : une identité par stratégie, environnement et si possible venue, jamais un compte partagé. Authentifie mutuellement les parties quand le protocole le permet (**mTLS**), chiffre le transport si le réseau n'est pas physiquement dédié, restreins les sources par adresse ou attestation. Clés et certificats ont une durée de vie courte et sont renouvelés sans interruption.

Côté **FIX**, vérifie `SenderCompID`, `TargetCompID`, les séquences, `SendingTime` avec une tolérance de dérive, `PossDupFlag` et `OrigSendingTime`. Refuse les messages dont l'horodatage est trop ancien ou trop futur et journalise le rejet **sans divulguer de secret**.

La **validation des messages** précède tout effet de bord : schéma, types, bornes, champs obligatoires, taille maximale, cohérence croisée (symbole autorisé pour le compte, quantité multiple du lot, prix multiple du tick, devise, côté), refus des champs inconnus. Un message syntaxiquement valide mais absurde métier (prix à 0, quantité négative, notionnel énorme, instrument non autorisé) est rejeté par le **pré-trade**, pas par la venue. Injection via champ texte, identifiant, désérialisation ou parseur : pas d'évaluation dynamique, taille limitée, erreurs de parsing traitées comme événements de sécurité.

Contrôle le **débit et la répétition** : quota par session et par stratégie, limite de messages par seconde, détection de rafale, anti-rejeu par séquence et idempotence. Une session compromise peut envoyer des ordres **valides** : la détection repose sur le comportement (volume, instruments, horaires, prix, annulations) et sur la révocation rapide. La **révocation de session** : couper l'identité, invalider les clés, annuler les ordres ouverts via un canal séparé, réconcilier, préserver les preuves.

## 9.4 Secrets, chiffrement et accès d'urgence

Un secret n'existe qu'à l'endroit où il est utilisé et pour la durée nécessaire : **coffre** ou **HSM** pour les racines de confiance, secrets dynamiques courts pour sessions et bases, enveloppe de chiffrement avec rotation des clés de données. Le processus de trading reçoit une **référence ou un jeton éphémère**, pas un mot de passe permanent. En mémoire, évite copies inutiles, logs et dumps ; en cas de compromission, considère que tout secret chargé a fui et rotationne-le. Les variables d'environnement sont lisibles par le processus et parfois par des diagnostics : préfère un agent local ou une API de coffre avec attestation.

Les **logs** sont filtrés à la source : liste noire de champs sensibles (mot de passe, clé, jeton, compte), masquage structurel, pas de dump brut contenant un secret, contrôle des journaux de debug en production. Scanne dépôts, images et artefacts ; un secret trouvé dans l'historique Git reste compromis après suppression du fichier — il faut le rotationner. Sauvegardes et exports sont chiffrés et protégés comme la production.

L'**accès d'urgence** (break-glass) fonctionne quand le coffre ou l'authentification normale est indisponible, mais jamais en silence : identité dédiée, secret scellé, double validation ou code à usage unique, alerte immédiate, durée courte, révocation automatique. Son usage est justifié, revu après coup et limité aux opérations nécessaires (annuler des ordres, activer le kill switch), pas à la modification des limites ni à l'export des données. Teste la procédure et vérifie que l'alerte arrive.

> ⚠️ **Piège** : un accès d'urgence permanent ou une clé statique « au cas où » devient la voie d'accès la moins contrôlée, surtout avec une MFA désactivée puis non révoquée.

## 9.5 Segmentation, moindre privilège et sécurité du risk

Segmente réseau et identités par fonction : market data en **lecture seule**, zone d'ordres, zone de risque, administration, stockage, build. Un service de market data n'a ni identité d'envoi d'ordres, ni route vers la passerelle, ni droit de modifier les limites. Un service de décision ne peut pas modifier sa propre limite ni désactiver le kill switch. Limite les flux sortants (**egress**) aux destinations nécessaires : une exfiltration ou un appel externe est un signal fort.

Le **moindre privilège** s'applique aux humains et aux services : rôles séparés (développeur, déployeur, opérateur de supervision, risk manager, auditeur), séparation des tâches pour changements de limites, ajouts de contreparties et corrections de position, revue périodique des droits, suppression des comptes inactifs. Les accès en **lecture** aux stratégies et positions sont aussi sensibles que l'envoi d'ordres. Administre via un bastion avec enregistrement et MFA, jamais depuis un poste bureautique.

Le **risk** et le **kill switch** sont des actifs de sécurité de premier ordre : indépendants du chemin de décision, sur un composant ou canal distinct, protégés contre la modification non autorisée, capables de fonctionner en mode dégradé. Un kill switch qui partage processus, base ou identité avec la stratégie peut être désactivé par la même compromission. Prévois **au moins deux mécanismes** : un arrêt logiciel avec authentification forte et double validation, et un arrêt d'infrastructure (coupure réseau ou arrêt de session côté venue) documenté. Il laisse passer annulations, statuts et réconciliation ; il est testé périodiquement, y compris en conditions dégradées, et son état est visible et journalisé.

## 9.6 Chaîne d'approvisionnement et risque fournisseur

La **chaîne de build** transforme code et dépendances en artefact exécuté : dépôts avec revue obligatoire et branches protégées, lockfiles et versions épinglées, dépendances internes miroirées et scannées, construction reproductible en environnement isolé, artefacts **signés** avec provenance (SBOM, attestation de build), déploiement qui vérifie signature et digest. Un pipeline compromis peut modifier le code sans toucher au dépôt : limite ses droits, sépare secrets de build et de production, journalise les accès aux artefacts. Les mises à jour passent par revue et tests, jamais par un merge automatique.

Le **risque fournisseur** couvre logiciels, données, venues, hébergeurs et prestataires : évalue sécurité et continuité, exigences contractuelles (notification d'incident, audit, localisation des données, réversibilité), dépendances critiques et plans de sortie. Pour une venue ou un fournisseur de market data, vérifie authentification, intégrité et séparation des flux, procédures en cas de compromission et capacité à fournir des preuves. Ses entrées sont **non fiables** : valide-les comme toute autre source.

## 9.7 Détection comportementale, corrélation et réponse

La détection ne se limite pas aux signatures : **un ordre autorisé peut être malveillant**. Construis des détections sur les comportements et les invariants métier : instrument hors périmètre de la stratégie, quantité ou notionnel au-delà de l'historique, pic d'annulations, nouvelle adresse ou session, connexion hors horaires, changement de limite hors procédure, accès au coffre sans déploiement, export massif de ticks ou positions, lecture de secrets par un service qui ne les utilise pas, binaire non signé. Chaque détection précise source, seuil, fenêtre, faux positifs et réponse attendue.

Corrèle journaux de session, d'ordres, d'accès, de configuration, de build et d'infrastructure dans un système central, avec horodatage cohérent et identifiants communs (`ClOrdID`, identité de service, session, adresse, hash d'artefact). Une alerte isolée sur un rejet est du bruit ; la même identité qui échoue à s'authentifier, se reconnecte depuis une autre adresse puis envoie un ordre hors limite est une **chaîne d'attaque**. Utilise des **tokens canaris** (credentials factices, fichiers leurres, comptes de test). Surveille aussi les contrôles eux-mêmes : kill switch désactivé, journal arrêté, agent absent, horloge non synchronisée sont de haute gravité. Classe les alertes par gravité et conséquence, définis délai d'accusé, canal, responsable et escalade, et teste les détections (red team, tabletop, événements synthétiques).

En cas de suspicion de compromission, la priorité est de **protéger les actifs et préserver les preuves**, pas de rétablir le service au plus vite.

```mermaid
flowchart TD
    D["Detecter et correler - session, ordres, acces, build"] --> Q{"Qualifier l'incident"}
    Q -->|"Suspicion de compromission"| C["Contenir"]
    Q -->|"Faux positif"| T["Tracer et ajuster la regle"]
    C --> P["Preserver les preuves"]
    P --> E["Eradiquer et reconstruire"]
    E --> R["Recuperer et reconcilier"]
    R --> F["Cloturer et notifier"]
    C -.->|"Revocation, kill switch"| T2["Verifier l'absence d'ordres suspects"]
    T2 -.-> P
    F -.->|"Nouvelles detections"| D
```

La séquence : **détecter et qualifier** (identités, ordres, données, gravité) ; **contenir** (révoquer identités et secrets, isoler les hôtes, bloquer les flux, activer le kill switch si des ordres peuvent être émis) ; **préserver** (journaux, images mémoire, captures réseau, horodatages, configurations, hashes) ; **éradiquer** (corriger, reconstruire depuis des artefacts propres) ; **récupérer** (réconciliation complète, surveillance renforcée) ; **clôturer** (rapport, actions, notification si requise). Ne réutilise pas une machine compromise sans reconstruction vérifiée ; ne rotationne pas un secret avant d'avoir compris son usage, sauf risque immédiat, car tu perdrais une preuve.

Les **preuves** de sécurité : journaux d'authentification et de session, accès au coffre, configuration et changement, alertes et acquittements, captures réseau, hashes des artefacts déployés, résultats de scan, SBOM, chronologie et décisions. Préserve l'intégrité par hash ou signature et documente la chaîne de conservation. Pour les journaux de trading liés à l'incident, applique un **gel de rétention** et empêche toute purge automatique ; vérifie la lisibilité avec les schémas et versions d'outils.

## 9.8 Atelier 9 — auditer une configuration

L'atelier évalue neuf contrôles et produit des constats étiquetés `haute` ou `moyenne` :

```python
if not config["mfa_for_operators"]:
    findings.append(("haute", "MFA absente pour les operateurs"))
if not config["secrets_in_vault"]:
    findings.append(("haute", "secrets hors coffre"))
if config["market_data_can_send_orders"]:
    findings.append(("haute", "service market data autorise a envoyer des ordres"))
if not config["code_signed"]:
    findings.append(("moyenne", "artefacts non signes"))
```

Avec la configuration fournie (MFA absente, secrets hors coffre, market data autorisé à trader, artefacts non signés), tu obtiens **quatre constats** : trois en haute (MFA, secrets, séparation market data/ordres) et un en moyenne (signature). Attention : `sorted(findings)` trie les sévérités **par ordre alphabétique** ; ce n'est pas une priorisation de risque.

**Extension — prioriser par risque et effort.** En production, classe les remédiations par **risque** (impact × probabilité), puis par **effort** (coût et délai), puis par dépendance :

| ID | Constat | Impact | Probabilité | Risque | Effort | Délai |
|---|---|---|---|---|---|---|
| F3 | Market data peut trader | 5 | 5 | 25 | 2 | immédiat |
| F1 | MFA absente opérateurs | 4 | 4 | 16 | 2 | immédiat |
| F2 | Secrets hors coffre | 5 | 3 | 15 | 3 | immédiat |
| F4 | Artefacts non signés | 4 | 3 | 12 | 2 | planifié 30 j |

La règle du code : `delai = "immediat" if bloquant or risque >= 20 else "planifie_30j"`. Ici **3 bloquants** (F1, F2, F3) et F3 dépasse aussi 20 : tout sauf F4 est immédiat. Une faille qui permet d'envoyer des ordres prime sur une signature manquante, qui ne fait que détecter une altération après coup. Le **propriétaire du risque** revoit le classement : un impact de 5 justifie une remédiation immédiate même si l'effort est élevé. Pour chaque constat, conserve la **preuve de correction** : capture de configuration, test, journal de déploiement, validation du kill switch, test de séparation réseau.

## 9.9 Cas — clé de session exfiltrée

Un secret de session FIX apparaît dans un **journal de debug** conservé sur un serveur de supervision, à cause d'une capture de message trop verbeuse activée lors d'un incident précédent. Les actions : révoquer et **rotationner** la clé, invalider les sessions dépendantes, examiner journaux d'ordres et de session sur la période d'exposition, activer le kill switch si des ordres suspects sont détectés, préserver journaux et captures, vérifier qui a eu accès au serveur, corriger le masquage et le niveau de log, ajouter un scan de secrets et une règle de détection d'accès au coffre.

Les journaux de debug de production sont un **actif sensible** : vie courte, accès restreint, masquage par défaut.

**Pièges fréquents**

- **Croire que le chiffrement suffit** : une session chiffrée avec un secret volé reste usurpable. Combine chiffrement, authentification forte, autorisation par comportement et rotation.
- **Mettre le kill switch dans le même processus que la stratégie** : une compromission ou un crash désactive la protection.
- **Accès de secours permanent** : il devient la voie la moins contrôlée.
- **Scanner seulement les images finales** : dépendances et secrets se cachent dans les couches, caches de build et dépôts internes.

**Lecture pas à pas**

| Contrôle | Ce qu'il vérifie | Indicateur attendu | Piège |
|---|---|---|---|
| MFA et accès humains | Facteurs, comptes nominatifs, accès d'urgence | Constat haute si MFA absent | Accès d'urgence permanent non révoqué |
| Secrets | Coffre, rotation, absence dans dépôt, image, logs | Constat haute si secret exposé | Secret dans l'historique Git toujours exploitable |
| Séparation market data / ordres | Identités et droits distincts par service | Constat haute si market data peut envoyer | Même certificat partagé lecture/écriture |
| Cas clé exfiltrée | Révoque, fait tourner la clé, vérifie les logs, évalue les ordres émis | Mesures tracées, aucun ordre non autorisé | Rotation sans préserver les preuves |

**Dépannage**

- **Service qui ne démarre plus après restriction** : identités, capabilities, chemins autorisés ou secrets.
- **Rotation qui casse les sessions** : absence de double secret, cache trop long ou redémarrage non coordonné.
- **Audit incomplet** : logs non protégés, horodatage incohérent ou rétention trop courte.

## 🧠 Vérifie ta compréhension

1. Quels actifs protéger en priorité et comment un modèle de menace se traduit-il en contrôles ?

<details><summary>Voir la réponse</summary>

Ordres et intention, positions et soldes, credentials et clés de signature, limites de risque et kill switch, code et artefacts de build, données de marché, journaux d'audit, données de référence. Pour chaque frontière traversée, on définit une identification, une authentification, une autorisation, un chiffrement si nécessaire et une journalisation, puis on teste le contrôle par un scénario d'attaque : un fournisseur compromis peut-il envoyer un ordre, un opérateur peut-il désactiver le risk ?

</details>

2. Pourquoi la séparation market data / ordres est-elle critique ?

<details><summary>Voir la réponse</summary>

Parce qu'un service de market data compromis ne doit pas devenir une capacité d'envoi d'ordres. On lui retire l'identité d'envoi, la route réseau vers la passerelle d'ordres et le droit de modifier les limites ; un même certificat partagé entre lecture et écriture annule la séparation.

</details>

3. Comment protéger les secrets et les sessions, y compris en cas de fuite ?

<details><summary>Voir la réponse</summary>

Secrets dans un coffre ou HSM, dynamiques et à durée courte, jamais dans le code, les images, les logs ou les variables lisibles ; références éphémères plutôt que mots de passe permanents. Sessions nominatives par stratégie, environnement et venue, mTLS, certificats courts, IP allowlist, anti-rejeu par séquence et idempotence. En cas de fuite : rotation, invalidation des sessions dépendantes, analyse des journaux, kill switch si des ordres suspects apparaissent, préservation des preuves.

</details>

4. Comment détecter un compte authentifié qui se comporte anormalement ?

<details><summary>Voir la réponse</summary>

Par des détections comportementales et des invariants métier : instrument hors périmètre, quantité ou notionnel inhabituel, pic d'annulations, nouvelle adresse ou session, connexion hors horaires, changement de limite hors procédure, accès au coffre sans déploiement, export massif. On corrèle session, ordres, accès, configuration et build autour d'identifiants communs (`ClOrdID`, identité, session, adresse, hash d'artefact), et on ajoute des tokens canaris.

</details>

5. Quelles preuves de sécurité conserver et comment les préserver ?

<details><summary>Voir la réponse</summary>

Journaux d'authentification et de session, accès au coffre, configuration et changement, alertes et acquittements, captures réseau, hashes des artefacts déployés, résultats de scan, SBOM, rapports d'analyse, chronologie et décisions. On préserve l'intégrité par hash ou signature, on documente la chaîne de conservation, on applique un gel de rétention sur les journaux de trading liés à l'incident et on vérifie la lisibilité avec les schémas et versions d'outils.

</details>

## ✅ Synthèse

- Un modèle de menace part des actifs et des chemins d'attaque ; chaque traversée de frontière est identifiée, authentifiée, autorisée, chiffrée si besoin et journalisée.
- Identités nominatives par stratégie, environnement et venue ; mTLS, séquences FIX, `SendingTime`, `PossDupFlag`, anti-rejeu et quotas par session.
- La validation des messages précède tout effet de bord : un message absurde métier est rejeté par le pré-trade, pas par la venue.
- Secrets dans un coffre ou HSM, dynamiques et courts, jamais dans les logs, images, variables ou historique Git ; accès d'urgence break-glass alerte, court et révoqué.
- Market data en lecture seule, egress limité, risk et kill switch indépendants, au moins deux mécanismes d'arrêt, annulations toujours permises.
- Chaîne de build : lockfiles, revue, build reproductible, artefacts signés, SBOM, vérification du digest au déploiement ; entrées fournisseur non fiables.
- Détection comportementale et corrélation ; en cas de compromission : contenir, préserver avant de rotationner, reconstruire, réconcilier.
- À l'atelier, 4 constats (3 hautes, 1 moyenne) ; priorisation : F3 25, F1 16, F2 15, F4 12, 3 bloquants ; la clé exfiltrée impose rotation, analyse des journaux et masquage.

> [← Module 8](09-module-8-resilience-conformite.md) · [Index](README.md) · [Module 10 →](11-module-10-projet-runbook.md)
