# Module 5 : KMS, HSM et chiffrement des clés

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Un chiffrement sans gestion de clés est une illusion : tôt ou tard, la clé finit dans une variable d'environnement, un dépôt Git, une sauvegarde non chiffrée ou un fichier lisible par tous. La vraie question n'est donc pas « AES-GCM ou ChaCha20 ? » mais où vit la clé, qui peut l'utiliser, comment elle est renouvelée, comment on prouve son usage et comment on restaure les données après incident. Les trois objets à distinguer sont le **KMS** (Key Management Service, service de gestion de clés), le **HSM** (Hardware Security Module, module matériel qui stocke et utilise les clés sans les exposer) et le **chiffrement d'enveloppe**, qui combine une clé de chiffrement de clés (KEK) et une clé de chiffrement de données (DEK).

## 2. L'intuition

> **À retenir** : la sécurité du chiffrement est celle de la gestion des clés. Séparez KEK et DEK, liez le chiffré à son contexte par l'AAD, ne réutilisez jamais un nonce, stockez KEK et DEK enveloppées séparément des données, testez la restauration complète, journalisez les usages de clés et concevez dès maintenant l'agilité d'algorithme et de fournisseur.

## 3. La construction mentale

![Carte du chapitre : Module 5 : KMS, HSM et chiffrement des clés](assets/parcours/05-kms-hsm.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **5.1 Objectifs de sécurité et séparation KEK/DEK**
- **5.2 Mécanique du chiffrement d'enveloppe avec AES-GCM**
- **5.3 Choisir et combiner KMS, HSM, Transit, PKCS#11 et KMIP**
- **5.4 Rotation, sauvegarde, audit et agilité cryptographique**

## 4. Le mécanisme réel

### 5.1 Objectifs de sécurité et séparation KEK/DEK

Le chiffrement d'enveloppe poursuit cinq objectifs complémentaires. Il minimise l'exposition de la KEK : celle-ci ne quitte jamais le KMS ou le HSM, seuls des blocs chiffrés entrent et sortent, si bien qu'une compromission d'un serveur applicatif ne donne accès qu'aux DEK enveloppées qu'il utilise. Il limite le volume chiffré sous une même clé en imposant une DEK par locataire, par objet ou par lot, ce qui permet une rotation ciblée et un crypto-shredding sélectif. Il réduit le coût et la latence : un appel KMS par DEK, puis des millions d'opérations locales avec la DEK, au lieu d'un appel réseau par objet. Il permet le **crypto-shredding** : détruire une DEK et ses sauvegardes rend les données associées irrécupérables sans toucher aux autres locataires. Enfin, il sépare les rôles : un service peut avoir le droit d'envelopper une DEK pour écrire sans avoir le droit de la dé-envelopper pour lire.

| Rôle | Détient | Peut faire | Ne doit pas pouvoir |
|---|---|---|---|
| KMS / HSM | La KEK et sa sauvegarde | Envelopper, dé-envelopper, signer, auditer | Exporter la KEK en clair |
| Service d'écriture | Une DEK en mémoire, droit d'enveloppement | Chiffrer localement, envelopper la DEK | Dé-envelopper pour lire les données |
| Service de lecture | Droit de dé-enveloppement | Dé-envelopper la DEK, déchiffrer | Modifier les politiques ou supprimer la clé |
| Administrateur de clés | Politique, rotation, attributs | Créer, faire tourner, désactiver, gérer les accès | Lire les données applicatives sans passer par les services autorisés |
| Auditeur | Journaux KMS et HSM | Lire les événements et les preuves | Utiliser les clés |

L'erreur de débutant est d'utiliser une seule clé symétrique pour chiffrer toutes les données et de la partager entre tous les services en l'appelant « clé de chiffrement ». C'est en réalité une KEK utilisée comme DEK : la rotation globale impose de tout rechiffrer, le crypto-shredding par locataire devient impossible et tout service compromis lit tout. Séparez systématiquement la KEK, qui reste dans le KMS ou le HSM, de la DEK, qui vit en mémoire le temps d'une opération et n'est stockée que sous forme enveloppée.

Le HSM/KMS est le coffre de la banque qui garde les clés maîtresses ; chaque document est chiffré avec une clé jetable (la DEK) rangée dans une enveloppe scellée par la KEK. Pour lire, on fait ouvrir l'enveloppe par le coffre, on obtient la clé jetable, puis on déchiffre le document. Faire tourner la KEK revient à changer le sceau du coffre : on re-scelle les enveloppes, on ne réécrit pas les documents. Détruire la clé jetable rend le document illisible même si une copie du document existe : c'est le crypto-shredding.

### 5.2 Mécanique du chiffrement d'enveloppe avec AES-GCM

Le schéma nominal comporte six étapes. On génère d'abord une DEK aléatoire de 32 octets avec un générateur cryptographiquement sûr. On chiffre ensuite les données localement avec **AES-GCM** (Advanced Encryption Standard en mode Galois/Counter), un chiffrement authentifié qui assure confidentialité et intégrité, avec un **nonce** (nombre utilisé une seule fois) aléatoire de 12 octets et une **AAD** (Additional Authenticated Data, données authentifiées mais non chiffrées) décrivant le contexte : locataire, objet, version. Le tag d'authentification de 16 octets est inclus dans le résultat renvoyé par la bibliothèque. On enveloppe la DEK avec le KMS, le HSM ou Transit : le service reçoit une DEK enveloppée et l'identifiant ou la version de la KEK, puis la DEK en clair est effacée de la mémoire dès que possible. On stocke ensemble la DEK enveloppée, le nonce, le texte chiffré, l'AAD et les métadonnées (identifiant de clé, version, algorithme, date). Pour déchiffrer, on demande le dé-enveloppement à un principal autorisé, on vérifie l'AAD et les métadonnées, puis on déchiffre localement ; toute altération du texte, du tag, du nonce ou de l'AAD doit échouer.

Les dimensions comptent. AES-256-GCM ajoute 12 octets de nonce et 16 octets de tag, soit 28 octets par enregistrement. Le nonce ne doit jamais être réutilisé avec la même clé : avec des nonces aléatoires de 96 bits, la limite pratique se situe autour de 2^32 chiffrements par clé, au-delà desquels le risque de collision devient significatif, ce qui justifie de faire tourner les DEK avant cette échelle. Un KMS cloud limite souvent le chiffrement direct à quelques kilo-octets par requête (par exemple 4 Ko chez AWS KMS, à vérifier selon le fournisseur) : tout fichier, message ou ligne de base plus grand impose l'enveloppe. GCP KMS et Azure Key Vault ont eux aussi des limites de taille ; le chiffrement d'enveloppe est la réponse standard.

L'AAD est souvent négligée et pourtant indispensable : elle lie le texte chiffré à son contexte. Sans elle, un attaquant qui déplace un texte chiffré valide d'un locataire à un autre, avec la même clé, ou qui modifie une métadonnée non chiffrée, peut obtenir un déchiffrement accepté. Avec une AAD comme `tenant=payments;objet=positions;version=1`, tout changement de contexte provoque un échec d'authentification. L'AAD n'est pas secrète : elle est lue par le vérificateur, et il ne faut donc jamais y mettre un secret. Le nonce, lui, n'est pas secret non plus, mais il doit être unique ; un compteur mal réinitialisé ou un générateur faible provoque des collisions catastrophiques.

> **À savoir expliquer** : pourquoi une clé unique pour tout est un mauvais choix. Parce qu'elle cumule tous les risques : rotation globale impossible sans rechiffrer l'ensemble, pas de crypto-shredding par locataire, et un seul service compromis lit toutes les données. La séparation KEK/DEK transforme un problème de rechiffrement massif en une opération de re-enveloppement ciblée et limite le rayon d'explosion.

### 5.3 Choisir et combiner KMS, HSM, Transit, PKCS#11 et KMIP

Les solutions se distinguent par l'endroit où vit la clé et par le contrôle que l'on exerce sur le matériel. Un **KMS cloud managé** (AWS KMS, GCP Cloud KMS, Azure Key Vault) conserve la clé dans des HSM multi-locataires gérés par le fournisseur ; l'intégration IAM, l'audit centralisé et la rotation sont faciles, mais la clé n'est pas exportable, la latence réseau et les quotas s'appliquent, et le contrôle sur le HSM reste limité. Un **HSM cloud dédié** (AWS CloudHSM, Azure Managed HSM, GCP Cloud HSM) donne un HSM mono-locataire, des utilisateurs et des partitions contrôlés, une interface PKCS#11 et une conformité renforcée, au prix d'un coût mensuel élevé et d'une exploitation à assurer. Un **HSM on-premise** offre la souveraineté, le contrôle physique et la latence locale, mais impose des cérémonies, des sauvegardes, une haute disponibilité et des compétences rares.

**Transit** (Vault/OpenBao) chiffre et signe via API, avec la clé protégée par le barrier de Vault ; il s'intègre aux politiques et à l'audit du coffre, propose rotation et rewrap, mais fait de Vault un composant critique et gagne à être adossé à un KMS/HSM pour le scellement. **SoftHSM2** est une implémentation logicielle de PKCS#11, gratuite et pratique pour le développement et les tests : ce n'est pas un HSM certifié et elle n'offre aucune protection matérielle. **KMIP** (Key Management Interoperability Protocol) est un protocole standard de gestion de clés utile en environnement multi-fournisseurs, avec un support variable des profils.

| Solution | Où est la clé | Force | Limite | Usage typique |
|---|---|---|---|---|
| KMS cloud managé | HSM managé multi-locataire | Intégration IAM, audit, rotation, faible effort | Dépendance fournisseur, latence, quotas | KEK d'enveloppe, signature, petits secrets |
| HSM cloud dédié | HSM mono-locataire | Contrôle des partitions, PKCS#11, conformité | Coût et exploitation | Racines de confiance, signature critique, PKI |
| HSM on-premise | Boîtier chez vous | Souveraineté, latence, contrôle physique | Capex, cérémonies, compétences | Clés racine, signature de marché, exigences strictes |
| Transit | Barrier de Vault | Politiques et audit intégrés, rewrap | Vault devient critique | Chiffrement applicatif, KEK, signature |
| SoftHSM2 | Fichier logiciel | Gratuit, API PKCS#11 | Non certifié, pas de protection matérielle | Lab et tests d'intégration |

Les ordres de grandeur aident à trancher. Un KMS cloud facture typiquement environ 1 dollar par clé et par mois et quelques centimes pour 10 000 requêtes symétriques ; avec 10 millions de chiffrements directs, on paie surtout 10 millions d'appels réseau et l'on ajoute de la latence. En enveloppe, une DEK par locataire pour 200 locataires représente quelques centaines d'appels par mois, soit quelques centimes, et les données sont chiffrées localement. Un HSM local ou en datacenter répond en 1 à 5 ms par opération, un KMS cloud régional plutôt en 5 à 20 ms, Transit en 1 à 10 ms selon la topologie. Un HSM dédié managé coûte plutôt 1 000 à 3 000 dollars par mois, souvent pour deux instances en haute disponibilité : ce coût se justifie pour des clés racine ou des exigences réglementaires, pas pour chiffrer chaque ligne d'un journal. Pour la majorité des données applicatives, la combinaison KMS cloud ou Transit comme KEK, avec DEK locales, est le bon compromis ; pour les clés racine et les signatures critiques, un HSM dédié ou on-premise s'impose. En multi-cloud, une interface interne `wrap`/`unwrap` avec identifiant de clé et métadonnées évite de lier les données à un fournisseur.

Côté **PKCS#11** (standard d'accès aux HSM et jetons cryptographiques), un HSM expose des **slots** contenant des **tokens**, avec des **objets** (clés, certificats) manipulés via des **sessions** authentifiées par un PIN utilisateur ou un PIN de Security Officer. Les attributs d'objet sont décisifs : `CKA_SENSITIVE = true` empêche la lecture de la valeur secrète ; `CKA_EXTRACTABLE = false` interdit l'export ou l'enveloppement vers l'extérieur ; `CKA_WRAP` et `CKA_UNWRAP` autorisent l'usage comme KEK ; `CKA_ENCRYPT`, `CKA_DECRYPT`, `CKA_SIGN` et `CKA_VERIFY` bornent les usages ; `CKA_TOKEN = true` rend l'objet persistant. Un HSM bien configuré a une KEK non extractible, un rôle d'administration distinct du rôle applicatif, et des PIN fournis au démarrage par un agent ou une saisie cérémonielle, jamais codés dans l'application. Les bibliothèques PKCS#11 doivent être épinglées et vérifiées : une bibliothèque malveillante peut intercepter les PIN et les opérations.

### 5.4 Rotation, sauvegarde, audit et agilité cryptographique

La rotation se raisonne à deux niveaux. Faire tourner la **KEK** est rapide et ne rechiffre pas les données : on re-enveloppe les DEK avec la nouvelle version, sans exposer leur clair, via l'opération de **rewrap**, pendant que l'ancienne version reste lisible pour les enveloppes existantes ; une fois la migration terminée, on relève la version minimale de déchiffrement. Faire tourner une **DEK** impose de rechiffrer les données, ce qui est plus lourd et se planifie par lots. Une KEK peut tourner chaque année ou chaque semestre, immédiatement en cas de suspicion de compromission ; une DEK peut tourner par locataire et par période, par exemple tous les 90 jours, ou par volume avant la limite de 2^32 chiffrements. En cas de compromission avérée, la rotation seule ne suffit pas : il faut identifier toutes les données chiffrées avec la clé compromise et les rechiffrer, puis prouver que l'ancienne clé ne fonctionne plus.

La sauvegarde et la restauration forment un tout indissociable. Une sauvegarde chiffrée sans sa clé est inutile ; une clé sans sauvegarde est un risque de perte totale. Sauvegardez séparément les données chiffrées avec leurs DEK enveloppées et métadonnées (AAD, nonce, version), les sauvegardes du KMS ou la politique de réplication du service managé, les secrets de scellement ou d'accès au KMS dans un coffre distinct avec quorum, et la documentation de restauration avec les contacts d'urgence. Testez la restauration dans un environnement isolé : restaurer les données, restaurer ou importer la KEK dans un KMS de test, dé-envelopper une DEK, déchiffrer un échantillon et vérifier l'AAD. Mesurez le RTO et le RPO et consignez la preuve. Un test qui vérifie seulement que le fichier de sauvegarde existe ne prouve rien.

L'audit et la détection reposent sur les journaux du KMS, du HSM, de CloudTrail ou de Transit, exportés hors du compte ou du serveur. Surveillez les opérations `Decrypt`, `Unwrap` et `Sign` anormales (pic, principal inhabituel, heure ou source inhabituelles), les changements de politique, de version minimale ou de planification de suppression, les tentatives d'export ou les accès refusés, les clés désactivées ou en attente de suppression, et les échecs de rotation. Le journal ne contient pas le clair, mais il contient l'identifiant de clé, le principal, l'opération et parfois le contexte de chiffrement : ne mettez jamais de secret dans l'AAD ni dans les noms de clés. Un piège classique est de planifier la suppression d'une clé sans avoir prouvé qu'aucune donnée ni sauvegarde n'en dépend ; les KMS imposent souvent un délai de 7 à 30 jours, à utiliser pour auditer les dépendances, désactiver d'abord puis seulement planifier la suppression.

L'**agilité cryptographique** anticipe la migration post-quantique et les changements d'algorithme. Le risque « récolter maintenant, déchiffrer plus tard » concerne les données à longue durée de vie : historiques de transactions, données clients, secrets durables. Les normes NIST FIPS 203 (ML-KEM pour l'encapsulation de clés), FIPS 204 (ML-DSA) et FIPS 205 (SLH-DSA) pour les signatures sont disponibles, et les orientations décrivent une dépréciation de RSA et ECC à horizon 2030 puis une interdiction vers 2035, à vérifier selon la version en vigueur et votre régulateur. Sans attendre, préparez l'agilité : stockez avec chaque donnée l'algorithme, l'identifiant de clé et la version ; abstrayez `wrap`, `unwrap`, `sign` et `verify` derrière une interface interne ; maintenez un inventaire cryptographique (par exemple un CBOM au format CycloneDX) listant algorithmes, tailles de clé, bibliothèques, certificats, dates d'expiration et fournisseurs ; activez les groupes hybrides TLS comme X25519+ML-KEM lorsqu'ils sont supportés ; testez ML-DSA en laboratoire sans casser les vérificateurs ; et prévoyez des fenêtres de rotation de KEK et de re-enveloppement, car un algorithme obsolète dans une KEK ne peut pas être changé sans rewrap.

## 5. L'application

**Objectifs du chapitre**

- chiffrer localement des données avec AES-256-GCM et une DEK, envelopper la DEK avec une KEK gérée par OpenBao Transit, appliquer des politiques d'accès distinctes (encrypt vs decrypt), faire tourner la KEK et re-envelopper, détruire la DEK en clair puis prouver le déchiffrement à partir de la seule DEK enveloppée, et manipuler un token PKCS#11 SoftHSM2 en montrant qu'une clé non extractible ne sort pas.

**Mise en pratique guidée**

- **5.7 TP 4 : Enveloppe KEK/DEK avec OpenBao Transit et SoftHSM2, rotation et restauration** — chiffrer localement des données avec AES-256-GCM et une DEK, envelopper la DEK avec une KEK gérée par OpenBao Transit, appliquer des politiques d'accès distinctes (encrypt vs decrypt), faire tourner la KEK et re-envelopper, détruire la DEK en clair puis prouver le déchiffrement à partir de la seule DEK enveloppée, et manipuler un token PKCS#11 SoftHSM2 en montrant qu'une clé non extractible ne sort pas.
  - Étapes : Étape 1 : Démarrer OpenBao en mode dev et activer Transit · Étape 2 : Politiques et jetons distincts (écriture vs lecture) · Étape 3 : Chiffrer localement avec une DEK et envelopper la DEK · Étape 4 : Contrôle d'accès : l'écriture ne peut pas lire

## 6. La vérification

1. Pourquoi ne faut-il pas utiliser une KEK pour chiffrer directement des gigaoctets de données ? Quels problèmes concrets cela pose-t-il ?
2. Que se passe-t-il si l'on réutilise le même nonce avec la même clé AES-GCM ? Quelles mesures empêchent ce cas ?
3. Expliquez la différence entre rotation de la KEK et rotation de la DEK. Laquelle nécessite de re-chiffrer les données ?
4. Vous devez rendre irrécupérables les données d'un client qui quitte le fonds tout en conservant les autres données. Comment procédez-vous, et quelles copies faut-il considérer ?
5. Un auditeur vous demande si votre KMS est « FIPS ». Quelles preuves fournissez-vous et quelles limites devez-vous expliquer ?

<details>
<summary>Réponses</summary>

1. Parce que la KEK doit rester dans le KMS/HSM et ne pas être exposée ; chiffrer de gros volumes impose soit des appels réseau par bloc (coût, latence, limites de taille), soit de sortir la KEK du HSM (interdit). Cela rend aussi la rotation globale très lourde (il faudrait ré-chiffrer toutes les données à chaque rotation de KEK) et empêche le crypto-shredding par objet/tenant. L'enveloppe garde la KEK protégée et ne fait tourner que les DEK, avec un rewrap des DEK bien moins coûteux.

2. Réutiliser un nonce avec la même clé AES-GCM casse la confidentialité et l'intégrité : un attaquant peut récupérer des informations sur les plaintexts (XOR de deux messages) et potentiellement forger des messages. Mesures : générer les nonces avec un CSPRNG, ne jamais les réutiliser par clé, limiter le nombre de chiffrements par clé (rotation des DEK avant la limite de 2^32 pour des nonces de 96 bits), et utiliser un compteur sûr si un mode déterministe est choisi. Vérifier aussi que la bibliothèque utilise un nonce de 12 octets.

3. La rotation de la KEK crée une nouvelle version de clé de chiffrement de clés ; les DEK existantes doivent être re-enveloppées (rewrap) avec la nouvelle version, mais les données elles-mêmes ne sont pas re-chiffrées (seuls les wrapped DEK changent). La rotation de la DEK crée une nouvelle clé de chiffrement de données ; les données doivent être ré-chiffrées avec la nouvelle DEK (ou ré-encryptées par lots), et l'ancienne DEK ne peut être supprimée qu'une fois toutes les données migrées.

4. Utiliser une DEK dédiée au client (par tenant), enveloppée par la KEK. Pour supprimer les données, détruire la DEK : supprimer toutes ses copies (KMS/Transit, sauvegardes, caches, wrapped DEK dans les sauvegardes de données), planifier la suppression de la version de clé, et vérifier que les données restantes sont illisibles. Il faut considérer les sauvegardes de données, les snapshots, les répliques, les caches, les exports analytiques et les copies hors production ; sans détruire toutes les copies de la DEK, les données restent récupérables. Le crypto-shredding ne dispense pas d'une suppression physique selon la politique de rétention.

5. Fournir le certificat de validation FIPS 140-3 du module (CMVP), avec le nom exact du module, la version, le niveau (1 à 4) et le périmètre validé ; montrer que la configuration utilisée (mode, algorithmes, clés) correspond au certificat ; expliquer que « FIPS compliant » ne suffit pas, que la validation porte sur le module et pas sur toute l'application, et que les données hors du module ou les clés exportées ne sont pas couvertes. Vérifier aussi la date de validité et le fournisseur/HSM utilisé, ainsi que les éventuelles limitations (algorithmes non approuvés, services désactivés).

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
**Durée** : 4 h avec TP · **Objectif** : maîtriser le chiffrement d'enveloppe, la séparation KEK/DEK, le rôle du KMS et du HSM, les contrôles d'accès aux clés, la rotation, la restauration et l'agilité post-quantique.
**Prérequis** : modules 1 à 3, cryptographie symétrique de base (AES, modes, nonces), notions de PKCS#11, Python 3 pour le TP.

## 5.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> **Ce qu'il faut maîtriser avant de commencer** : la différence entre chiffrement symétrique et asymétrique, ce qu'est une clé et pourquoi sa durée de vie compte, le modèle de menace d'un vol de sauvegarde ou d'un accès cloud, et le principe du moindre privilège. Le TP utilise Python et `cryptography`, ainsi que Docker pour OpenBao.
>
> | Terme | Définition précise | Piège ou confusion fréquente |
> |---|---|---|
> | **KMS** | Service de gestion de clés : création, protection, usage (chiffrer, déchiffrer, signer), politiques, rotation, audit. La clé ne sort pas du service | Un KMS n'est pas un coffre de secrets applicatifs : il chiffre des clés ou de petits blocs ; pour les secrets, Vault/secret manager |
> | **HSM** | Module matériel dédié, résistant aux altérations, qui stocke et utilise des clés sans les exposer ; interface PKCS#11, KMIP, API propriétaire | Un HSM ne protège pas une application qui écrit la clé en clair à côté ; il ne remplace pas la politique d'accès |
> | **KEK (Key Encryption Key)** | Clé de chiffrement de clés, généralement dans un KMS/HSM, utilisée pour envelopper/dé-envelopper les DEK | Une KEK ne doit pas chiffrer directement de gros volumes ; elle a un usage unique et une politique d'accès très restreinte |
> | **DEK (Data Encryption Key)** | Clé symétrique éphémère ou par objet/tenant qui chiffre les données ; stockée uniquement sous forme enveloppée | Réutiliser la même DEK pour tous les tenants ou la stocker en clair annule la séparation |
> | **Chiffrement d'enveloppe** | Chiffrer les données avec une DEK, puis chiffrer (envelopper) la DEK avec une KEK ; stocker les deux ensembles | Le wrapped DEK n'est pas un secret inutile : sans lui, la restauration est impossible ; sans la KEK, il est inutilisable |
> | **AES-GCM** | Chiffrement authentifié : confidentialité + intégrité, avec nonce et éventuel AAD ; tag de 128 bits recommandé | Réutiliser un nonce avec la même clé casse la sécurité ; un tag tronqué ou un AAD non lié affaiblit l'authentification |
> | **Nonce / IV** | Valeur unique par chiffrement, généralement 12 octets pour GCM | Un compteur mal réinitialisé ou un `random` faible provoque des collisions ; ne jamais dériver un nonce d'un identifiant prévisible sans compteur sûr |
> | **AAD** | Données authentifiées mais non chiffrées (contexte : tenant, objet, version) | L'AAD doit être identique au déchiffrement ; ne jamais y mettre de secret (elle est en clair) |
> | **Rotation de clé** | Remplacement d'une clé par une nouvelle version ; les données peuvent être ré-enveloppées ou ré-chiffrées | Faire tourner la KEK ne ré-chiffre pas les données : il faut re-envelopper les DEK ; faire tourner la DEK impose de ré-chiffrer les données |
> | **Rewrap** | Ré-envelopper une DEK avec la nouvelle version de KEK sans exposer la DEK en clair | Nécessite un droit spécifique ; à planifier et à vérifier (les anciens wrapped DEK doivent rester lisibles pendant la transition) |
> | **Crypto-shredding** | Rendre des données irrécupérables en détruisant la clé qui les chiffre | Supprimer le pointeur ou le fichier de clé ne suffit pas si une copie ou un snapshot existe ; la suppression doit être prouvée |
> | **FIPS 140-3** | Norme de validation des modules cryptographiques, niveaux 1 à 4 (protection physique, rôles, auto-tests, tamper) | « FIPS compliant » n'est pas une certification : vérifiez le certificat CMVP, la version du module et le niveau |
> | **PKCS#11** | API standard d'accès aux HSM/tokens cryptographiques (sessions, objets, attributs, mécanismes) | Les attributs `CKA_SENSITIVE`, `CKA_EXTRACTABLE`, `CKA_WRAP` déterminent ce qui peut sortir ; les PIN sont des secrets d'accès |
> | **KMIP** | Protocole standard de gestion de clés pour HSM/KMS (OASIS) | Utile en multi-fournisseurs ; vérifiez les profils supportés et la journalisation |
> | **BYOK / HYOK** | Bring Your Own Key (importer sa clé) / Hold Your Own Key (le fournisseur utilise votre HSM) | BYOK ne garantit pas la souveraineté si le fournisseur peut utiliser la clé ; HYOK a un coût de latence et de disponibilité |
> | **Agilité cryptographique** | Capacité à changer d'algorithme, de taille de clé et de fournisseur sans réécrire les données | Nécessite un identifiant de clé/version par objet et une procédure de migration ; à concevoir avant l'urgence |
>
> **Analogie de départ** : le HSM/KMS est le coffre de la banque qui contient les clés maîtresses (KEK) ; chaque document est chiffré avec une clé jetable (DEK) rangée dans une enveloppe scellée par la KEK. Pour lire, on fait ouvrir l'enveloppe par le coffre, on obtient la clé jetable, puis on déchiffre le document. Faire tourner la KEK revient à changer le sceau du coffre : il faut re-sceller les enveloppes, pas réécrire les documents. Détruire la clé jetable rend le document illisible même si une copie du document existe : c'est le crypto-shredding.
>
> **Pourquoi c'est critique pour un hedge fund** : les données de positions, les ordres, les modèles de risque, les données clients et les journaux sont à la fois très sensibles et soumis à des obligations de conservation. Une clé compromise peut exposer des années de données ; une clé perdue peut rendre des sauvegardes inexploitables et menacer la continuité. DORA exige la protection des données, la gestion des clés et la résilience ; les exigences des investisseurs et des contreparties incluent souvent FIPS 140-3, HSM et séparation des rôles. Le chiffrement n'est crédible que si la gestion des clés l'est.

Un chiffrement sans gestion de clés est une illusion : la clé finit dans une variable d'environnement, un dépôt, une sauvegarde non chiffrée ou un fichier lisible par tous. La question centrale n'est donc pas « AES-GCM ou ChaCha20 ? » mais **où vit la clé, qui peut l'utiliser, comment elle est renouvelée, comment on prouve son usage, et comment on restaure les données après un incident**.

## 5.1 Objectifs de sécurité et séparation KEK/DEK

Le chiffrement d'enveloppe poursuit plusieurs objectifs :

- **Minimiser l'exposition de la KEK** : elle ne quitte jamais le KMS/HSM ; seuls des blocs chiffrés entrent et sortent. Une compromission d'un serveur applicatif ne donne pas la KEK, seulement les DEK enveloppées qu'il utilise.
- **Limiter le volume sous une même clé** : une DEK par tenant, par objet ou par lot réduit le nombre de chiffrements par clé et permet une rotation ciblée.
- **Réduire le coût et la latence** : un appel KMS par DEK, puis des millions d'opérations locales avec la DEK, au lieu d'un appel réseau par objet.
- **Permettre le crypto-shredding** : supprimer une DEK (et ses sauvegardes) rend les données associées irrécupérables, tout en conservant les autres données du tenant.
- **Séparer les rôles** : un service peut avoir le droit d'envelopper une DEK pour écrire, sans avoir le droit de la dé-envelopper pour lire ; le service de lecture a un droit distinct.

| Rôle | Détient | Peut faire | Ne doit pas pouvoir |
|---|---|---|---|
| HSM / KMS | KEK (et sa sauvegarde) | Wrap/unwrap, signer, auditer | Exporter la KEK en clair |
| Service d'écriture | DEK en mémoire, droit `encrypt`/`wrap` | Chiffrer localement, envelopper la DEK | Dé-envelopper pour lire les données |
| Service de lecture | Droit `decrypt`/`unwrap` | Dé-envelopper la DEK, déchiffrer | Modifier les politiques de clé ou supprimer la clé |
| Administrateur de clés | Politique de clé, rotation, attributs | Créer/rotationner/désactiver, gérer les accès | Lire les données applicatives sans passer par les services autorisés |
| Auditeur | Journaux KMS/HSM | Lire les événements et preuves | Utiliser les clés |

> **Erreur de débutant**
> Utiliser une seule clé symétrique pour chiffrer toutes les données et la partager entre tous les services, puis l'appeler « clé de chiffrement ». C'est une KEK utilisée comme DEK : rotation globale impossible sans ré-chiffrer tout, pas de crypto-shredding par tenant, et tout service compromis lit tout. Séparez systématiquement KEK (HSM/KMS) et DEK (par tenant/objet).

## 5.2 Mécanique du chiffrement d'enveloppe avec AES-GCM

```text
   +--------------------------+
   | KMS / HSM / Transit      |
   |  KEK (non exportable)    |
   +------------+-------------+
                | wrap(DEK)                | unwrap(wrapped_DEK)
                v                          ^
   +----------------------------------------------------+
   | Enregistrement stocké                              |
   |  wrapped_DEK | nonce | ciphertext | tag | metadata |
   |  (KEK id/version, algorithme, AAD, date)           |
   +----------------------------------------------------+
                ^
                | AES-256-GCM local avec DEK (32 octets)
   +----------------------------------------------------+
   | Données en clair (positions, journaux, fichiers)   |
   +----------------------------------------------------+
```

**Lecture pas à pas** :

1. Générer une DEK aléatoire de 32 octets (AES-256) depuis un CSPRNG.
2. Chiffrer les données localement avec AES-256-GCM : nonce aléatoire de 12 octets, AAD décrivant le contexte (`tenant`, `objet`, `version`), tag d'authentification de 16 octets (compris dans le ciphertext renvoyé par la bibliothèque).
3. Envelopper la DEK avec le KMS/HSM/Transit : le service reçoit `wrapped_DEK` et l'identifiant/version de la KEK. La DEK en clair est effacée de la mémoire dès que possible.
4. Stocker ensemble `wrapped_DEK`, `nonce`, `ciphertext`, `AAD` et les métadonnées (identifiant de clé, version, algorithme, date). Le stockage ne contient jamais la DEK en clair.
5. Pour déchiffrer : demander le dé-enveloppement de `wrapped_DEK` avec le principal autorisé, vérifier l'AAD et les métadonnées, déchiffrer avec AES-GCM. Toute altération du ciphertext, du tag, du nonce ou de l'AAD doit échouer.
6. Pour faire tourner la KEK : re-envelopper les `wrapped_DEK` avec la nouvelle version (`rewrap`), sans toucher aux données ; conserver l'ancienne version lisible pendant la migration, puis relever la version minimale de déchiffrement.
7. Pour faire tourner une DEK : générer une nouvelle DEK, ré-chiffrer les données (ou les ré-encrypter progressivement), puis supprimer l'ancienne DEK enveloppée lorsque plus aucune donnée ne l'utilise.

**Dimensions et limites** : AES-256-GCM ajoute 12 octets de nonce et 16 octets de tag, soit 28 octets par enregistrement. Le nonce ne doit **jamais** être réutilisé avec la même clé ; avec des nonces aléatoires de 96 bits, la limite pratique est de l'ordre de 2^32 chiffrements par clé (au-delà, le risque de collision devient significatif) : cela justifie de faire tourner les DEK avant d'atteindre cette échelle. AWS KMS limite le chiffrement direct à 4 Ko par requête (à vérifier pour votre service) : tout fichier, message ou ligne de base plus grand impose l'enveloppe. GCP KMS et Azure Key Vault ont également des limites de taille ; le chiffrement d'enveloppe est la réponse standard.

> **À savoir expliquer**
> Pourquoi l'AAD est indispensable : elle lie le ciphertext à son contexte. Sans AAD, un attaquant qui déplace un ciphertext valide d'un tenant à un autre (même clé) ou change une métadonnée non chiffrée peut obtenir un déchiffrement accepté. Avec AAD `tenant=payments;objet=positions;version=1`, tout changement de contexte provoque un échec d'authentification. L'AAD n'est pas secrète : elle est lue par le vérificateur.

## 5.3 KMS, HSM, Transit, PKCS#11, KMIP : choisir et combiner

| Solution | Où est la clé | Force | Limite | Usage typique |
|---|---|---|---|---|
| **KMS cloud managé** (AWS KMS, GCP Cloud KMS, Azure Key Vault) | Dans des HSM managés multi-locataires, la clé n'est pas exportable | Intégration IAM, audit centralisé, rotation, multi-région, faible effort | Dépendance au fournisseur, latence réseau, quotas, coût par requête, contrôle limité sur le HSM | KEK d'enveloppe, signature, chiffrement de petits secrets |
| **Cloud HSM dédié** (AWS CloudHSM, Azure Managed HSM, GCP Cloud HSM) | Dans un HSM mono-locataire | Contrôle des utilisateurs/partitions, PKCS#11, conformité renforcée | Coût mensuel élevé, exploitation, sauvegardes/restauration à gérer | Racines de confiance, clés de signature critiques, PKI, chiffrement de clés hautement sensibles |
| **HSM on-premise** | Dans un boîtier matériel chez vous/datacenter | Souveraineté, contrôle physique, latence locale | Coût capex, cérémonies, sauvegardes, haute disponibilité, compétences | Clés racine, signature de marché, exigences réglementaires strictes |
| **Transit (Vault/OpenBao)** | Chiffrée par le barrier de Vault, utilisable via API | Intégration avec les politiques Vault, audit, rotation/rewrap, pas de matériel | Vault devient un composant critique ; la clé est protégée par le scellement (KMS/HSM recommandé) | Chiffrement applicatif, KEK, signatures, enveloppe |
| **SoftHSM2 / PKCS#11 logiciel** | Fichier token logiciel | Gratuit, pratique pour développer et tester l'API PKCS#11 | **Pas un HSM certifié**, pas de protection matérielle, sauvegarde/export à maîtriser | Lab, tests d'intégration PKCS#11 |
| **KMIP** | Serveur KMIP (souvent HSM) | Standard multi-fournisseurs, gestion centralisée | Support variable des profils, complexité | Entreprises multi-HSM, migration |

**Chiffrage des coûts et des latences (ordres de grandeur à vérifier en décembre 2026)** :

- Un KMS cloud facture environ **1 USD par clé et par mois** et **0,03 USD par 10 000 requêtes** pour un chiffrement symétrique standard (les clés asymétriques et les HSM dédiés coûtent davantage ; vérifiez la grille de votre région). Avec 10 millions de chiffrements directs : environ 30 USD de requêtes, mais surtout 10 millions d'appels réseau. En enveloppe, une DEK par tenant (par exemple 200 tenants) représente quelques centaines d'appels par mois, soit quelques centimes, et les données sont chiffrées localement.
- Latence : un HSM local ou un HSM en datacenter est de l'ordre de **1 à 5 ms** par opération ; un KMS cloud régional est plutôt de l'ordre de **5 à 20 ms** (réseau et disponibilité inclus) ; Transit est de l'ordre de **1 à 10 ms** selon la topologie. Pour des millions d'objets, un appel par objet s'accumule et devient un goulot d'étranglement ; enveloppe et cache de DEK en mémoire (avec TTL) réduisent drastiquement la charge, au prix d'une gestion de l'expiration.
- Un HSM dédié managé coûte généralement de l'ordre de **1 000 à 3 000 USD par mois** (par HSM ou partition selon l'offre), sans compter la haute disponibilité (souvent deux HSM) et l'exploitation. Ce coût se justifie pour des clés racine ou des exigences réglementaires, pas pour chiffrer chaque ligne d'un journal.

**Choisir** : pour la majorité des données applicatives, un KMS cloud managé ou Transit comme KEK + DEK locales. Pour les clés racine de PKI, les clés de signature de marché ou une exigence de souveraineté, un HSM dédié ou on-premise. Pour un déploiement multi-cloud, une couche d'abstraction (interface interne `wrap`/`unwrap`, identifiant de clé, métadonnées) évite de lier les données à un fournisseur.

## 5.4 PKCS#11, HSM et contrôle d'accès

PKCS#11 expose un HSM comme un ensemble de **slots** (emplacements de token), et chaque **token** contient des **objets** (clés, certificats) manipulés via des **sessions** authentifiées par un PIN utilisateur ou SO (Security Officer). Les attributs d'un objet sont décisifs :

- `CKA_SENSITIVE = true` : la valeur de la clé privée ou secrète ne peut pas être lue.
- `CKA_EXTRACTABLE = false` : la clé ne peut pas être exportée ou enveloppée vers l'extérieur.
- `CKA_WRAP` / `CKA_UNWRAP` : autorise l'utilisation de la clé pour envelopper/dé-envelopper d'autres clés (pour une KEK).
- `CKA_ENCRYPT` / `CKA_DECRYPT` / `CKA_SIGN` / `CKA_VERIFY` : usages autorisés.
- `CKA_TOKEN = true` : objet persistant dans le token ; sinon objet de session éphémère.

Un HSM bien configuré a une KEK non extractible, `CKA_WRAP=true` pour le wrap, et un rôle d'administration distinct du rôle applicatif. Les PIN et mots de passe HSM ne doivent pas être dans l'application : ils sont fournis au démarrage par un agent, un secret de plateforme ou une saisie manuelle (cérémonie). Les sauvegardes HSM sont chiffrées et leur restauration exige un **quorum** d'administrateurs ; une sauvegarde HSM perdue peut rendre les clés irrécupérables.

**PKCS#11 en pratique** : les applications utilisent la bibliothèque fournisseur (`libsofthsm2.so`, `libCloudHSM.so`, etc.) et une configuration de module ; les URI PKCS#11 (`pkcs11:token=...;object=...;type=secret-key`) permettent de désigner un objet sans exposer son identifiant interne. Les bibliothèques doivent être épinglées et vérifiées : une bibliothèque PKCS#11 malveillante peut intercepter les PIN et les opérations. En production, le processus qui détient le PIN est aussi critique que le HSM lui-même.

> **En production / hedge fund**
> Séparez les rôles HSM : le Security Officer qui initialise et sauvegarde, l'administrateur de clés qui crée et fait tourner, l'application qui chiffre/déchiffre. Interdisez l'export des clés, journalisez chaque opération, stockez les sauvegardes HSM dans un coffre hors ligne avec double contrôle, et testez la restauration complète (y compris le déchiffrement d'une donnée réelle) au moins une fois par an. Pour les clés de signature de marché, envisagez un HSM dédié avec quorum et une procédure de crise documentée.

## 5.5 Rotation, sauvegarde, restauration et audit

**Rotation** : distinguez la rotation de la KEK (rapide, sans ré-chiffrement des données, via rewrap des DEK) et la rotation des DEK (ré-chiffrement des données, plus lourde). Un plan réaliste :

1. KeK : rotation annuelle ou semestrielle, immédiate en cas de suspicion de compromission ; conserver la version précédente pour déchiffrer les anciens `wrapped_DEK` pendant la migration.
2. DEK : rotation par tenant/période (par exemple 90 jours) ou par volume (avant 2^32 chiffrements), avec ré-enveloppement par lots et vérification de l'intégrité.
3. Procédure de rotation d'urgence : désactiver l'ancienne version (ou relever `min_decryption_version`), re-envelopper, vérifier que les lectures échouent avec l'ancienne version, puis planifier la suppression. En cas de compromission, la rotation seule ne suffit pas : identifiez toutes les données chiffrées avec la clé compromise et ré-chiffrez-les.

**Sauvegarde et restauration** : une sauvegarde chiffrée sans sa clé est inutile ; une clé sans sauvegarde est un risque de perte totale. Sauvegardez séparément :

- les données chiffrées et leurs `wrapped_DEK` + métadonnées (AAD, nonce, version) ;
- les sauvegardes du KMS/HSM (ou la politique de réplication/backup du service managé) ;
- les secrets de scellement/accès au KMS (dans un coffre distinct, avec quorum) ;
- la documentation de restauration et les contacts d'urgence.

Testez la restauration dans un environnement isolé : restaurer les données, restaurer/importer la KEK dans un KMS de test (ou utiliser une clé de test), dé-envelopper une DEK, déchiffrer un échantillon et vérifier l'AAD. Mesurez le RTO/RPO et consignez la preuve. Un test qui se contente de vérifier que le fichier de sauvegarde existe ne prouve rien.

**Audit et détection** : activez les journaux du KMS/HSM (CloudTrail, journaux d'audit KMS, syslog HSM, audit Vault pour Transit) et exportez-les hors du compte/du serveur. Surveillez :

- les opérations `Decrypt`, `Unwrap`, `Sign` anormales (pic, principal inhabituel, heure inhabituelle, adresse source) ;
- les changements de politique de clé, de version minimale, de planification de suppression ;
- les tentatives d'export de clés ou d'accès refusés ;
- les clés désactivées ou en attente de suppression (risque de perte de données) ;
- les échecs de rotation ou les clés non renouvelées.

Le journal KMS ne contient pas le plaintext ; il contient l'identifiant de clé, le principal, l'opération, la région, et parfois le contexte de chiffrement (AAD). Ne mettez jamais de secret dans le contexte de chiffrement ou les noms de clés.

> **Erreur de débutant**
> Planifier la suppression d'une clé KMS sans avoir prouvé que plus aucune donnée ni sauvegarde n'en dépend. Les KMS cloud imposent souvent un délai d'attente (par exemple 7 à 30 jours) avant suppression définitive : utilisez-le pour auditer les dépendances, désactiver d'abord la clé, vérifier les erreurs, puis seulement planifier la suppression. Une clé supprimée ne se restaure pas.

## 5.6 Agilité cryptographique et préparation post-quantique

Le risque « récolter maintenant, déchiffrer plus tard » concerne les données à longue durée de vie (données clients, historiques de transactions, secrets durables). La migration post-quantique (NIST FIPS 203 ML-KEM pour l'encapsulation de clés, FIPS 204 ML-DSA et FIPS 205 SLH-DSA pour les signatures) est en cours : NIST IR 8547 décrit une dépréciation de RSA et ECC à horizon 2030 et une interdiction vers 2035 (vérifiez la version en vigueur et les orientations de votre régulateur, notamment ANSSI et le NCSC). Les HSM et KMS ajoutent progressivement ML-KEM/ML-DSA ; SPIRE, par exemple, propose déjà des types de clés de CA ML-DSA dans les versions récentes, à vérifier selon votre version.

Sans attendre la migration complète, préparez l'**agilité** :

- stockez avec chaque donnée l'algorithme, l'identifiant de clé et la version (la métadonnée fait partie du format) ;
- abstrayez les opérations `wrap`/`unwrap`/`sign`/`verify` derrière une interface interne (pas d'appels KMS dispersés dans le code) ;
- maintenez un **inventaire cryptographique** (CBOM, par exemple en CycloneDX 1.7) : algorithmes, tailles de clé, bibliothèques, certificats, dates d'expiration, fournisseurs ;
- pour TLS, activez des groupes hybrides (X25519 + ML-KEM, par exemple `X25519MLKEM768`) lorsque les clients et serveurs le supportent ;
- pour les signatures, testez ML-DSA en laboratoire avec des données de test, sans casser la compatibilité des vérificateurs ;
- prévoyez des fenêtres de rotation de KEK et de ré-enveloppement, car un algorithme obsolète dans une KEK ne peut pas être changé sans rewrap.

## 5.7 TP 4 : Enveloppe KEK/DEK avec OpenBao Transit et SoftHSM2, rotation et restauration

**Objectif** : chiffrer localement des données avec AES-256-GCM et une DEK, envelopper la DEK avec une KEK gérée par OpenBao Transit, appliquer des politiques d'accès distinctes (encrypt vs decrypt), faire tourner la KEK et re-envelopper, détruire la DEK en clair puis prouver le déchiffrement à partir de la seule DEK enveloppée, et manipuler un token PKCS#11 SoftHSM2 en montrant qu'une clé non extractible ne sort pas.

**Prérequis** : Docker, `jq`, `curl`, Python 3 avec `cryptography`, `openssl`, facultatif `softhsm2-util` et `pkcs11-tool` (paquet OpenSC). Durée : 60 à 75 minutes. Les données et clés sont factices.

### Étape 1 : Démarrer OpenBao en mode dev et activer Transit

```bash
mkdir -p ~/lab-identites-pki/tp4
cd ~/lab-identites-pki/tp4
export OPENBAO_VERSION=2.2   # remplacez par la version 2.x que vous avez vérifiée
docker run -d --name openbao-tp4 -p 127.0.0.1:8200:8200 \
  openbao/openbao:${OPENBAO_VERSION} server -dev \
  -dev-root-token-id=root -dev-listen-address=0.0.0.0:8200
sleep 3
bao_tp4() {
  docker exec -i -e BAO_ADDR=http://127.0.0.1:8200 -e BAO_TOKEN=root \
    openbao-tp4 bao "$@"
}
bao_tp4 version
bao_tp4 secrets enable transit
bao_tp4 write -f transit/keys/envelope type=aes256-gcm96
bao_tp4 read transit/keys/envelope | jq '{name:.data.name,type:.data.type,latest:.data.latest_version}'
```

**Lecture pas à pas** :

- Le mode `-dev` est éphémère et non scellé : les données disparaissent à l'arrêt du conteneur. Il est parfait pour un TP, interdit en production.
- `transit/keys/envelope` crée une clé AES-256-GCM dont la valeur reste dans le barrier OpenBao ; l'API ne renvoie que les métadonnées.
- `jq` affiche `name`, `type` et `latest_version` (attendu : `aes256-gcm96`, version 1). Vérifiez la structure exacte de la réponse de votre version (`bao read -format=json`).
- **Piège** : ne mettez jamais le root token dans un fichier partagé ; ici il est passé par variable d'environnement de `docker exec`, dans un lab local. En production, utilisez AppRole/Kubernetes/JWT avec des politiques distinctes.

### Étape 2 : Politiques et jetons distincts (écriture vs lecture)

Créez `envelope-encrypt.hcl` et `envelope-decrypt.hcl` :

```hcl
path "transit/encrypt/envelope" {
  capabilities = ["update"]
}
```

```hcl
path "transit/decrypt/envelope" {
  capabilities = ["update"]
}
```

```bash
bao_tp4 policy write envelope-encrypt - < envelope-encrypt.hcl
bao_tp4 policy write envelope-decrypt - < envelope-decrypt.hcl
ENC_TOKEN=$(bao_tp4 token create -policy=envelope-encrypt -ttl=30m -field=token)
DEC_TOKEN=$(bao_tp4 token create -policy=envelope-decrypt -ttl=30m -field=token)
printf 'ENC_TOKEN=%s\nDEC_TOKEN=%s\n' "$ENC_TOKEN" "$DEC_TOKEN" > tokens.txt
chmod 600 tokens.txt
bao_tp4_as() {
  local tok="$1"; shift
  docker exec -i -e BAO_ADDR=http://127.0.0.1:8200 -e BAO_TOKEN="$tok" \
    openbao-tp4 bao "$@"
}
echo "Jetons crees (non affiches)"
```

**Lecture pas à pas** :

- `policy write ... -` lit la politique depuis l'entrée standard ; `docker exec -i` est nécessaire pour transmettre le fichier.
- `token create -policy=... -ttl=30m -field=token` crée un jeton à durée limitée et n'affiche que sa valeur ; le fichier `tokens.txt` est un artefact de lab à supprimer.
- La politique d'écriture ne permet que `transit/encrypt/envelope` ; la politique de lecture que `transit/decrypt/envelope`. Aucun des deux ne peut faire `rotate`, `read` sur la clé ou `rewrap`.
- **Piège** : `transit/encrypt` et `transit/decrypt` exigent la capacité `update` (pas `read`). Un `403` sur un jeton fraîchement créé vient souvent d'une politique avec `read` au lieu de `update`.

### Étape 3 : Chiffrer localement avec une DEK et envelopper la DEK

```bash
python3 -c 'import cryptography; print(cryptography.__version__)' || \
  python3 -m pip install --user cryptography

cat > envelope.py <<'PY'
#!/usr/bin/env python3
import os, sys
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

mode, key_path, in_path, out_path, aad = sys.argv[1:6]
key = open(key_path, "rb").read()
if len(key) != 32:
    raise SystemExit("La DEK doit faire 32 octets")
aad_b = aad.encode()
if mode == "encrypt":
    nonce = os.urandom(12)
    data = open(in_path, "rb").read()
    ct = AESGCM(key).encrypt(nonce, data, aad_b)
    open(out_path, "wb").write(nonce + ct)
    print(f"nonce={nonce.hex()} ct_len={len(ct)} total={len(nonce)+len(ct)}")
elif mode == "decrypt":
    blob = open(in_path, "rb").read()
    nonce, ct = blob[:12], blob[12:]
    data = AESGCM(key).decrypt(nonce, ct, aad_b)
    open(out_path, "wb").write(data)
    print(f"plain_len={len(data)}")
else:
    raise SystemExit("mode: encrypt|decrypt")
PY

AAD='tenant=payments;dataset=positions;v=1'
printf 'positions: AAPL -1200, MSFT +450, EURUSD +2500000\n' > plain.txt
openssl rand 32 > dek.bin
chmod 600 dek.bin
python3 envelope.py encrypt dek.bin plain.txt payload.bin "$AAD"
DEK_B64=$(base64 -w0 dek.bin)
bao_tp4_as "$ENC_TOKEN" write -field=ciphertext \
  transit/encrypt/envelope plaintext="$DEK_B64" > dek.wrapped
cat dek.wrapped; echo
shred -u dek.bin || rm -f dek.bin
ls -l payload.bin dek.wrapped
```

**Lecture pas à pas** :

- `envelope.py encrypt` lit une DEK de 32 octets, tire un nonce aléatoire de 12 octets, chiffre avec AES-256-GCM et écrit `nonce || ciphertext || tag` (la bibliothèque inclut le tag dans `ct`).
- L'AAD `tenant=payments;dataset=positions;v=1` n'est pas stockée dans le fichier : elle doit être fournie à l'identique au déchiffrement. Stockez-la dans les métadonnées de l'enregistrement en production.
- La DEK est encodée en Base64 pour l'API Transit (`plaintext` attend du Base64), enveloppée avec le jeton d'écriture, et seule la valeur `dek.wrapped` est conservée. `shred -u` supprime la DEK en clair (sur un SSD, `shred` n'est pas une garantie physique ; c'est une démonstration logique du crypto-shredding).
- **Piège** : si vous perdez `dek.wrapped` ou la KEK, les données sont définitivement illisibles. En production, sauvegardez le wrapped DEK avec les données, pas la DEK en clair.

### Étape 4 : Contrôle d'accès : l'écriture ne peut pas lire

```bash
bao_tp4_as "$ENC_TOKEN" write -field=plaintext transit/decrypt/envelope \
  ciphertext="$(cat dek.wrapped)" || true
bao_tp4_as "$ENC_TOKEN" write -f transit/keys/envelope/rotate || true
bao_tp4_as "$DEC_TOKEN" write -field=ciphertext transit/encrypt/envelope \
  plaintext="AAAA" || true
```

Attendu : les trois commandes échouent avec un refus de permission (HTTP 403 ou équivalent `bao`). La première prouve que le service d'écriture ne peut pas déchiffrer la KEK/DEK ; la deuxième qu'il ne peut pas faire tourner la clé ; la troisième que le service de lecture ne peut pas chiffrer. Aucun jeton ne peut effectuer l'opération de l'autre ni administrer la clé.

### Étape 5 : Restauration : dé-envelopper la DEK et déchiffrer

```bash
bao_tp4_as "$DEC_TOKEN" write -field=plaintext transit/decrypt/envelope \
  ciphertext="$(cat dek.wrapped)" | base64 -d > dek.recovered
chmod 600 dek.recovered
python3 envelope.py decrypt dek.recovered payload.bin plain.recovered "$AAD"
cmp plain.txt plain.recovered && echo "RESTAURATION OK"
```

**Lecture pas à pas** :

- `transit/decrypt` renvoie le Base64 de la DEK en clair ; `base64 -d` la reconstitue dans `dek.recovered`. En production, cette DEK resterait en mémoire, jamais écrite sur disque.
- Le déchiffrement AES-GCM vérifie le tag et l'AAD ; `cmp` compare le résultat au message d'origine. Attendu : `RESTAURATION OK`.
- **Test d'intégrité** : altérez un octet du ciphertext et tentez le déchiffrement ; il doit échouer avec `InvalidTag` :

```bash
cp payload.bin payload.bad
python3 -c "p='payload.bad'; b=bytearray(open(p,'rb').read()); b[-1]^=1; open(p,'wb').write(b)"
python3 envelope.py decrypt dek.recovered payload.bad plain.bad "$AAD" || true
python3 envelope.py decrypt dek.recovered payload.bin plain.bad "tenant=payments;dataset=positions;v=2" || true
```

Attendu : les deux commandes échouent (tag invalide et AAD différente). Le second test montre que déplacer l'enregistrement vers un autre contexte (`v=2`) est détecté.

### Étape 6 : Rotation de la KEK, rewrap et preuve d'ancienne version

```bash
bao_tp4 write -f transit/keys/envelope/rotate
bao_tp4_as "$ENC_TOKEN" write -field=ciphertext transit/encrypt/envelope \
  plaintext="$(base64 -w0 dek.recovered)" > dek.wrapped.v2
cat dek.wrapped.v2; echo
bao_tp4_as "$DEC_TOKEN" write -field=plaintext transit/decrypt/envelope \
  ciphertext="$(cat dek.wrapped.v2)" | base64 -d > dek.v2.check
cmp dek.recovered dek.v2.check && echo "NOUVELLE VERSION OK"
bao_tp4_as "$DEC_TOKEN" write -field=plaintext transit/decrypt/envelope \
  ciphertext="$(cat dek.wrapped)" | base64 -d > dek.old.check
cmp dek.recovered dek.old.check && echo "ANCIENNE VERSION ENCORE LISIBLE"
bao_tp4 write -field=ciphertext transit/rewrap/envelope \
  ciphertext="$(cat dek.wrapped)" > dek.rewrapped
cat dek.rewrapped; echo
```

**Lecture pas à pas** :

- `transit/keys/envelope/rotate` crée une version 2 de la KEK (opération administrateur, root dans ce lab). Un nouveau chiffrement (wrap) produit un ciphertext portant la version 2 (le préfixe exact dépend du produit et de la version ; observez l'incrément).
- L'ancien `dek.wrapped` reste déchiffrable tant que la version minimale de déchiffrement autorise la version 1. C'est la période de transition nécessaire pour re-envelopper les données existantes.
- `transit/rewrap/envelope` ré-enveloppe le ciphertext avec la version courante sans exposer la DEK : c'est l'opération de migration à grande échelle. Vérifiez que `dek.rewrapped` se déchiffre et produit la même DEK.
- **Bonnes pratiques** : après migration de tous les wrapped DEK, relevez `min_decryption_version` pour interdire l'ancienne version, puis planifiez la suppression de l'ancienne version dans le KMS/Transit. En production, cette opération se fait par lots avec journalisation et vérification d'intégrité.
- **Piège** : faire tourner la KEK ne protège pas rétroactivement les données si l'ancienne clé a fuité. En cas de compromission, la rotation doit s'accompagner d'un re-enveloppement complet et d'une analyse d'exposition.

### Étape 7 (facultatif) : SoftHSM2 et PKCS#11 : la clé ne sort pas du token

```bash
mkdir -p tokens
export SOFTHSM2_CONF="$PWD/softhsm2.conf"
printf 'directories.tokendir = %s/tokens\nobjectstore.backend = file\nlog.level = ERROR\n' "$PWD" > "$SOFTHSM2_CONF"
softhsm2-util --init-token --slot 0 --label tp4 --pin 1234 --so-pin 123456
softhsm2-util --show-slots
PKCS11_MODULE=$(find /usr/lib /usr/lib64 -name 'libsofthsm2.so' 2>/dev/null | head -1)
echo "Module=$PKCS11_MODULE"
pkcs11-tool --module "$PKCS11_MODULE" -L
pkcs11-tool --module "$PKCS11_MODULE" -l --pin 1234 \
  --keygen --key-type AES:32 --label kek-tp4 --id 01
pkcs11-tool --module "$PKCS11_MODULE" -l --pin 1234 -O
pkcs11-tool --module "$PKCS11_MODULE" -l --pin 1234 \
  --read-object --type secrkey --id 01 --output-file kek-export.bin || true
```

**Lecture pas à pas** :

- `SOFTHSM2_CONF` isole le token dans le répertoire du lab ; `--init-token` crée un token avec un PIN utilisateur (1234) et un PIN SO (123456).
- `--keygen --key-type AES:32` génère une clé secrète AES-256 dans le token. La sortie de `-O` liste l'objet `kek-tp4` de type secret key ; la valeur n'est pas affichée.
- `--read-object` tente d'exporter la valeur : sur un token configuré avec les attributs par défaut (`CKA_SENSITIVE=true`, `CKA_EXTRACTABLE=false`), la commande doit échouer (`Unable to read object` ou équivalent). Si elle réussit, la clé est exportable : ne l'utilisez pas comme KEK et vérifiez les attributs (`CKA_EXTRACTABLE`).
- **Limite** : SoftHSM2 est un émulateur logiciel, pas un HSM certifié FIPS 140-3 ; il sert à apprendre l'API PKCS#11, pas à protéger des clés de production. En production, le même code cible un HSM certifié avec des attributs non exportables et des rôles séparés.
- **Piège** : les PIN dans la ligne de commande sont visibles dans l'historique et `ps`. Utilisez un fichier ou une saisie interactive (`-p` sans valeur) dans les environnements réels.

### Critères de réussite

- [ ] OpenBao Transit contient une clé `envelope` AES-256-GCM, version 1 initiale.
- [ ] Les politiques `envelope-encrypt` et `envelope-decrypt` sont distinctes et les jetons sont limités dans le temps.
- [ ] Le message est chiffré localement avec une DEK de 32 octets, un nonce de 12 octets et une AAD ; `payload.bin` contient nonce + ciphertext + tag.
- [ ] La DEK en clair est supprimée ; seule `dek.wrapped` subsiste.
- [ ] Le jeton d'écriture ne peut pas déchiffrer ni faire tourner la clé (403) ; le jeton de lecture déchiffre.
- [ ] La restauration dé-enveloppe la DEK et retrouve le message exact (`cmp` OK).
- [ ] Un octet modifié ou une AAD différente provoque `InvalidTag`.
- [ ] La rotation crée une version 2 ; un nouveau wrap est en v2, l'ancien reste lisible, le rewrap migre le wrapped DEK.
- [ ] (Option) SoftHSM2 génère une clé AES-256 et l'export échoue ; le module et le token sont isolés dans le lab.
- [ ] Les jetons, DEK et fichiers de clés sont supprimés au nettoyage.

### Nettoyage

```bash
docker rm -f openbao-tp4
unset SOFTHSM2_CONF
rm -rf ~/lab-identites-pki/tp4
```

> **En production / hedge fund**
> Le chiffrement d'enveloppe est la seule approche raisonnable pour les volumes de données d'un fonds. Concevez dès le départ : identifiant de clé et version dans chaque enregistrement, AAD liée au tenant et à l'objet, séparation des rôles wrap/unwrap, journalisation KMS, procédure de rotation et test de restauration. Un audit vous demandera de montrer un enregistrement réel, la politique de la clé, les journaux d'utilisation et le résultat d'un test de restauration, pas seulement un schéma.

## 5.8 Quiz

1. Pourquoi ne faut-il pas utiliser une KEK pour chiffrer directement des gigaoctets de données ? Quels problèmes concrets cela pose-t-il ?
2. Que se passe-t-il si l'on réutilise le même nonce avec la même clé AES-GCM ? Quelles mesures empêchent ce cas ?
3. Expliquez la différence entre rotation de la KEK et rotation de la DEK. Laquelle nécessite de re-chiffrer les données ?
4. Vous devez rendre irrécupérables les données d'un client qui quitte le fonds tout en conservant les autres données. Comment procédez-vous, et quelles copies faut-il considérer ?
5. Un auditeur vous demande si votre KMS est « FIPS ». Quelles preuves fournissez-vous et quelles limites devez-vous expliquer ?

<details>
<summary>Réponses</summary>

1. Parce que la KEK doit rester dans le KMS/HSM et ne pas être exposée ; chiffrer de gros volumes impose soit des appels réseau par bloc (coût, latence, limites de taille), soit de sortir la KEK du HSM (interdit). Cela rend aussi la rotation globale très lourde (il faudrait ré-chiffrer toutes les données à chaque rotation de KEK) et empêche le crypto-shredding par objet/tenant. L'enveloppe garde la KEK protégée et ne fait tourner que les DEK, avec un rewrap des DEK bien moins coûteux.

2. Réutiliser un nonce avec la même clé AES-GCM casse la confidentialité et l'intégrité : un attaquant peut récupérer des informations sur les plaintexts (XOR de deux messages) et potentiellement forger des messages. Mesures : générer les nonces avec un CSPRNG, ne jamais les réutiliser par clé, limiter le nombre de chiffrements par clé (rotation des DEK avant la limite de 2^32 pour des nonces de 96 bits), et utiliser un compteur sûr si un mode déterministe est choisi. Vérifier aussi que la bibliothèque utilise un nonce de 12 octets.

3. La rotation de la KEK crée une nouvelle version de clé de chiffrement de clés ; les DEK existantes doivent être re-enveloppées (rewrap) avec la nouvelle version, mais les données elles-mêmes ne sont pas re-chiffrées (seuls les wrapped DEK changent). La rotation de la DEK crée une nouvelle clé de chiffrement de données ; les données doivent être ré-chiffrées avec la nouvelle DEK (ou ré-encryptées par lots), et l'ancienne DEK ne peut être supprimée qu'une fois toutes les données migrées.

4. Utiliser une DEK dédiée au client (par tenant), enveloppée par la KEK. Pour supprimer les données, détruire la DEK : supprimer toutes ses copies (KMS/Transit, sauvegardes, caches, wrapped DEK dans les sauvegardes de données), planifier la suppression de la version de clé, et vérifier que les données restantes sont illisibles. Il faut considérer les sauvegardes de données, les snapshots, les répliques, les caches, les exports analytiques et les copies hors production ; sans détruire toutes les copies de la DEK, les données restent récupérables. Le crypto-shredding ne dispense pas d'une suppression physique selon la politique de rétention.

5. Fournir le certificat de validation FIPS 140-3 du module (CMVP), avec le nom exact du module, la version, le niveau (1 à 4) et le périmètre validé ; montrer que la configuration utilisée (mode, algorithmes, clés) correspond au certificat ; expliquer que « FIPS compliant » ne suffit pas, que la validation porte sur le module et pas sur toute l'application, et que les données hors du module ou les clés exportées ne sont pas couvertes. Vérifier aussi la date de validité et le fournisseur/HSM utilisé, ainsi que les éventuelles limitations (algorithmes non approuvés, services désactivés).

</details>
<!-- DETAIL:FIN -->
