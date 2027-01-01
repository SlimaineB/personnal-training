# Module 2 : PKI, X.509 et mTLS

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Une **PKI** (Public Key Infrastructure, infrastructure à clés publiques) n'est pas un simple script d'émission : c'est une chaîne de production complète avec des autorités de certification (CA), des profils de certificats, des processus d'émission, de distribution, de révocation et de rotation, ainsi que des propriétaires et des journaux. Le certificat X.509 relie une clé publique à un sujet et à des usages ; il permet de vérifier une signature ou de terminer une poignée de main TLS (Transport Layer Security, sécurité de la couche transport). Une PKI interne mal cloisonnée peut être plus dangereuse qu'un certificat public, car des dizaines de services internes l'acceptent implicitement.

## 2. L'intuition

> **À retenir** : la PKI est une chaîne de processus, pas un fichier. Racine hors ligne, intermédiaires par usage, feuilles courtes avec SAN et EKU corrects, mTLS qui authentifie le client avant d'appliquer une autorisation séparée, et révocation testée : c'est cet ensemble qui protège les flux, pas le certificat isolé.

## 3. La construction mentale

![Carte du chapitre : Module 2 : PKI, X.509 et mTLS](assets/parcours/02-pki-tls-mtls.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **2.1 Concevoir la hiérarchie et le cycle de vie**
- **2.2 Anatomie et vérification d'un certificat X.509**
- **2.3 TLS et mTLS : ce que la poignée de main prouve**
- **2.4 Révocation, rotation et diagnostic**

## 4. Le mécanisme réel

<!-- CONCEPT:pki-mtls -->

### 2.1 Concevoir la hiérarchie et le cycle de vie

Une conception robuste sépare les rôles. La **CA racine** est auto-signée et constitue l'ancre de confiance : sa clé est idéalement conservée hors ligne dans un HSM (Hardware Security Module, module matériel de sécurité) et n'est utilisée que Rarement, avec une cérémonie et une sauvegarde sous double contrôle. Les **CA intermédiaires** sont signées par la racine et émettent les certificats finaux ; on en crée une par domaine d'usage et par environnement (production, staging, clients, partenaires), de sorte qu'une compromission en staging ne puisse pas usurper la production. Les **certificats feuilles** ont une durée courte : 90 jours au maximum pour l'Internet public, souvent une heure à 24 heures pour des charges internes. Plus la durée est courte, plus la fenêtre d'exploitation d'un attaquant se réduit, mais plus l'automatisation de l'émission et du renouvellement devient critique.

Deux garde-fous structurent la hiérarchie. Le champ `pathlen` limite la profondeur des sous-CA : `pathlen:1` sur la racine et `pathlen:0` sur l'intermédiaire empêchent une CA non prévue de signer d'autres CA. Les **Name Constraints** restreignent les noms qu'une CA peut signer, ce qui limite les dégâts si sa clé fuit. À chaque niveau, il faut documenter qui détient la clé privée, dans quel HSM ou coffre, qui peut demander un certificat, quels noms sont autorisés, quelle durée et quels usages s'appliquent, comment révoquer et comment le renouvellement est automatisé. Une PKI sans révocation testée n'est pas une PKI complète.

Analogiquement, la racine est le sceau d'un État, l'intermédiaire le guichet qui délivre les passeports, le certificat le passeport lui-même, le **SAN** (Subject Alternative Name) la liste des pays où il est valable et l'**EKU** (Extended Key Usage) la mention du type de voyage. Le passeport prouve l'identité, pas le droit d'entrer dans un bâtiment précis ; l'autorisation reste une décision séparée.

### 2.2 Anatomie et vérification d'un certificat X.509

Un certificat X.509 v3 contient un émetteur, un sujet, une clé publique, un numéro de série, une fenêtre de validité, des extensions et une signature. Tous les champs ne se valent pas. Le **CN** (Common Name, nom commun) reste utile pour l'affichage ou certains annuaires, mais les navigateurs et clients modernes vérifient l'hôte à partir du SAN ; un certificat sans SAN ou avec un CN seul sera refusé par `curl`, Go, Java ou un navigateur. Le SAN peut contenir des noms DNS, des adresses IP, des URI ou des adresses électroniques. Un certificat `*.lab.internal` couvre `payments.lab.internal` mais pas `a.b.lab.internal` ni `lab.internal` ; un SAN DNS ne couvre pas une adresse IP et inversement.

L'**EKU** précise l'usage applicatif : `serverAuth` pour un serveur, `clientAuth` pour un client, `codeSigning` pour du code, `emailProtection` pour la messagerie. Un certificat serveur ne doit pas servir de certificat client, et un certificat sans EKU ou avec trop d'usages élargit inutilement la surface. Le **Key Usage** contraint les opérations cryptographiques : une feuille porte typiquement `digitalSignature`, éventuellement `keyEncipherment` pour d'anciens échanges RSA, tandis qu'une CA porte `keyCertSign` et `cRLSign`. Mettre `CA:TRUE` ou `keyCertSign` sur une feuille crée un risque d'usurpation d'autorité. `basicConstraints` doit être `CA:FALSE` sur les feuilles.

Pour les tailles et algorithmes, retenez les repères 2026 : RSA 2048 bits reste accepté pour la compatibilité, RSA 3072 ou 4096 pour les racines et les signatures de longue durée ; ECDSA P-256 offre environ 128 bits de sécurité et P-384 environ 192 bits ; Ed25519 convient aux signatures modernes si la chaîne d'outils le supporte. Les orientations de migration post-quantique tendent à déprécier RSA et ECC pour les systèmes critiques à horizon 2030-2035 : l'agilité cryptographique et l'inventaire des algorithmes doivent être conçus dès maintenant.

La vérification d'un certificat suit toujours le même ordre : chaîne de confiance jusqu'à la racine, période de validité, correspondance du nom (SAN), usages, révocation et correspondance de la clé privée. Une commande d'inspection utile consiste à afficher sujet, émetteur, dates, numéro de série et extensions, puis à vérifier la chaîne avec `openssl verify` en passant la racine dans `-CAfile` et l'intermédiaire dans `-untrusted`, et en testant explicitement le nom avec `-verify_hostname`. Comparer les empreintes SHA-256 de la clé publique du certificat et de la clé privée détecte immédiatement un mauvais appariement après une copie de fichiers. Le piège classique est de tester avec `-CAfile intermediate.crt` pour faire passer une chaîne cassée : dans ce cas l'intermédiaire est traité comme racine, ce qui masque le défaut au lieu de le corriger.

### 2.3 TLS et mTLS : ce que la poignée de main prouve

TLS apporte confidentialité, intégrité et authentification du serveur ; l'authentification du client est optionnelle et c'est précisément l'objet de **mTLS** (mutual TLS, TLS mutuel). En TLS 1.3, le client envoie un `ClientHello` avec les versions, les suites et une part d'échange de clés ; le serveur répond, chiffre la suite du handshake, présente son certificat et signe une preuve de possession de sa clé privée. Le client vérifie le certificat et la signature, puis les deux terminent avec `Finished`. En mTLS, le client présente aussi son certificat dans la suite chiffrée, et le serveur le vérifie avant de traiter la requête.

TLS 1.3 n'utilise que des suites **AEAD** (Authenticated Encryption with Associated Data, chiffrement authentifié) comme `TLS_AES_128_GCM_SHA256`, `TLS_AES_256_GCM_SHA384` ou `TLS_CHACHA20_POLY1305_SHA256` ; l'échange de clés est éphémère, ce qui assure la confidentialité persistante, et le certificat serveur n'est plus visible en clair sur le réseau. En TLS 1.2, il faut désactiver les suites faibles (RC4, 3DES, CBC non authentifié, échange RSA, SHA-1) et privilégier ECDHE avec AES-GCM ou ChaCha20-Poly1305. TLS 1.0 et 1.1 sont à proscrire. Attention : TLS 1.3 protège le canal mais n'indique pas qui est le client ; sans certificat client ou jeton, le serveur ignore l'identité de l'appelant.

En mTLS, le serveur vérifie la chaîne jusqu'à une CA de confiance, la date, l'EKU `clientAuth`, le SAN et la révocation, puis mappe l'identité à une autorisation. Accepter « n'importe quel certificat signé par la CA » n'est pas une autorisation : tous les certificats émis par cette CA auraient les mêmes droits. L'identité extraite du SAN, par exemple `alice.payments.lab.internal`, sert de clé de décision applicative ; l'application décide si ce sujet peut lire `payments` ou seulement `reports`. Si un proxy termine mTLS et transmet l'identité au backend, celui-ci doit faire confiance au proxy ( réseau isolé, mTLS proxy vers backend) et supprimer tout en-tête entrant non vérifié, sinon n'importe qui peut injecter `X-Client-Cert`. Enfin, séparez les CA par usage : si la même autorité émet des certificats serveur et client, un serveur compromis peut se présenter comme client.

### 2.4 Révocation, rotation et diagnostic

Un certificat expiré n'est plus valide, mais un certificat volé reste valide jusqu'à son expiration si personne ne le révoque. Les mécanismes de révocation ont des compromis différents. La **CRL** (Certificate Revocation List) est une liste signée par la CA, vérifiable hors ligne mais qui grandit et dont la fraîcheur dépend du client. L'**OCSP** (Online Certificate Status Protocol) interroge la CA en temps réel : plus frais, mais sensible à la latence, à la disponibilité et à la vie privée, avec des échecs silencieux fréquents. L'**OCSP stapling** fait joindre une réponse signée par le serveur, ce qui évite la requête client mais impose de gérer le renouvellement du staple. Les **certificats courts** réduisent la fenêtre d'exploitation sans dépendre d'une vérification de révocation, à condition que l'automatisation et l'horloge soient fiables. **ACME** (Automatic Certificate Management Environment) automatise l'émission et le renouvellement, mais ne dispense ni de protéger la clé privée ni de surveiller les échecs.

La bonne stratégie combine courte durée, rotation automatisée et révocation d'urgence testée. Avec cert-manager, un objet `Certificate` définit le Secret cible, la durée, la marge de renouvellement, l'émetteur, les usages et les noms DNS. Une marge de renouvellement d'au moins un tiers de la durée et une alerte sur l'état `Ready=False` évitent qu'un certificat de 24 heures expire pendant un week-end si le contrôleur est indisponible. Le piège est de croire qu'une rotation de la CA ou du certificat serveur suffit : les clients qui épinglent une feuille ou une empreinte de clé sans plan de rotation provoqueront une panne massive ; préférez un épinglage de CA ou de SPKI avec une période de recouvrement.

Le diagnostic d'une panne PKI/TLS suit un ordre simple, du plus probable au plus profond. Vérifiez d'abord l'heure sur le client et le serveur : un décalage supérieur à la tolérance fait échouer `notBefore`, `notAfter` et les signatures de jetons. Vérifiez ensuite le nom appelé face au SAN, puis la chaîne : le serveur envoie-t-il l'intermédiaire ? Une erreur `unable to get local issuer certificate` signale souvent un intermédiaire manquant. Contrôlez les usages (EKU serveur ou client), la correspondance entre clé privée et certificat, la révocation et enfin la version et les suites négociées. Avec `openssl s_client`, l'option `-servername` envoie le SNI (Server Name Indication, nom du serveur demandé) et `-verify_hostname` impose la vérification du nom. Un `Verify return code: 0` peut apparaître alors que le serveur a refusé le client en mTLS : l'alerte arrive après, il faut lire aussi les alertes et les journaux du serveur.

| Symptôme | Cause fréquente | Réflexe |
|---|---|---|
| `certificate has expired` | Horloge décalée ou renouvellement en échec | Vérifier `date -u`, l'alerte et le contrôleur |
| `unable to get local issuer` | Intermédiaire absent de la chaîne | Envoyer le certificat intermédiaire |
| `hostname mismatch` | Nom absent du SAN | Émettre avec le bon SAN |
| Refus mTLS côté serveur | EKU `clientAuth` absent ou CA non fiable | Contrôler le certificat client et la CA |
| `unknown CA` | Racine non distribuée ou mauvaise | Vérifier le bundle de confiance |

## 5. L'application

**Objectifs du chapitre**

- construire une racine et une intermédiaire, émettre un certificat serveur et un certificat client avec SAN, vérifier chaîne/date/SAN, établir une session mTLS, refuser un client sans certificat ou révoqué, puis révoquer et vérifier.

**Mise en pratique guidée**

- **2.7 TP 1 : CA locale, certificats, mTLS et révocation** — construire une racine et une intermédiaire, émettre un certificat serveur et un certificat client avec SAN, vérifier chaîne/date/SAN, établir une session mTLS, refuser un client sans certificat ou révoqué, puis révoquer et vérifier.
  - Étapes : Étape 1 : Préparer l'arborescence et la racine · Étape 2 : Créer et signer l'intermédiaire · Étape 3 : Émettre le certificat serveur avec SAN · Étape 4 : Émettre le certificat client via la base de la CA

## 6. La vérification

1. Pourquoi une racine de CA ne doit-elle jamais signer directement des certificats feuilles ?
2. Un client reçoit `unable to get local issuer certificate`. Quelles sont les causes probables et comment diagnostiquer ?
3. À quoi servent le SAN et l'EKU ? Donnez un exemple de certificat mal configuré pour chaque champ.
4. En TLS 1.3, le certificat client est-il visible sur le réseau ? Pourquoi ?
5. Pourquoi la révocation par CRL est-elle souvent insuffisante en pratique, et comment la combiner avec les certificats courts ?

<details>
<summary>Réponses</summary>

1. Parce que la clé de la racine doit être protégée au maximum et rarement utilisée. Signer directement avec elle rend sa compromission catastrophique (toute la PKI est à refaire), empêche la rotation par environnement et mélange les usages. L'intermédiaire isole l'émission, peut être révoqué et limité par EKU/name constraints. La racine ne signe que les intermédiaires, idéalement hors ligne.

2. Causes : le serveur n'envoie pas l'intermédiaire ; le client ne possède pas la racine ou possède l'ancienne ; la chaîne est dans le mauvais ordre ; le client ne fait pas confiance au magasin système ; un proxy intercepte. Diagnostic : `openssl s_client -showcerts` pour voir les certificats envoyés, `openssl verify -CAfile root -untrusted intermediate chain` hors ligne, vérification de l'émetteur du certificat avec `openssl x509 -noout -issuer`, et contrôle du truststore du client (Go, Java, curl utilisent des magasins différents).

3. Le SAN liste les noms/IP couverts par le certificat ; l'EKU restreint l'usage (serveur, client, signature). Mal configuré : un certificat serveur avec seulement le CN et sans SAN est rejeté par les clients modernes ; un certificat client avec `serverAuth` uniquement ne sera pas accepté pour mTLS ; un certificat feuille avec `CA:TRUE` peut être utilisé pour signer.

4. Non, en TLS 1.3 le certificat client est envoyé après le `ServerHello`, dans une partie chiffrée du handshake. Seule la demande de certificat (`CertificateRequest`) et les métadonnées de handshake non chiffrées sont visibles ; le certificat et la signature `CertificateVerify` sont protégés. En TLS 1.2, le certificat client était envoyé avant `ChangeCipherSpec` et restait souvent visible.

5. La CRL peut être volumineuse, peu fraîche, non téléchargée ou ignorée par les clients ; l'OCSP ajoute latence et points de défaillance et révèle l'usage. Les certificats courts réduisent la fenêtre d'exploitation à la durée de vie sans dépendre d'un service de révocation, mais il faut une automatisation fiable et une révocation immédiate en cas de compromission (suppression de l'entrée dans Vault/SPIRE, CRL/OCSP, blocage applicatif). Combinez les deux et testez le chemin de révocation.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
**Durée** : 4 h 30 avec TP · **Objectif** : maîtriser la chaîne de confiance, lire et vérifier un certificat sans magie, exploiter TLS 1.3 et mTLS, comprendre révocation et rotation, et construire une PKI de lab reproductible.
**Prérequis** : module 1, ligne de commande Unix, notions de cryptographie asymétrique, OpenSSL 3.x installé.

## 2.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> **Ce qu'il faut maîtriser avant de commencer** : un certificat relie une clé publique à un sujet et est signé par une autorité ; une clé privée ne se partage pas ; TLS négocie une session chiffrée et authentifie le serveur (et optionnellement le client) ; le nom d'hôte est vérifié par le client. Sachez lire un JSON et un fichier PEM (blocs `BEGIN CERTIFICATE`).
>
> | Terme | Définition précise | Piège ou confusion fréquente |
> |---|---|---|
> | **PKI** | Infrastructure qui émet, gère, révoque et publie des certificats et des clés (CA, politiques, annuaires, CRL/OCSP) | Une PKI n'est pas seulement un script `openssl` : c'est un ensemble de processus et de protections de clés |
> | **CA racine** | Autorité auto-signée, ancre de confiance, clé privée idéalement hors ligne ou dans un HSM | La distribuer sur tous les postes ne dispense pas de protéger sa clé ; une racine compromise invalide tout le domaine |
> | **CA intermédiaire** | CA signée par la racine, émet les certificats finaux, révocable sans remplacer la racine | Beaucoup d'équipes signent directement avec la racine : rotation et confinement deviennent impossibles |
> | **Certificat feuille (leaf)** | Certificat d'un serveur, d'un client ou d'une charge, signé par une CA | Un certificat serveur ne doit pas servir de certificat client (EKU) ; un certificat interne ne doit pas être accepté n'importe où |
> | **SAN (Subject Alternative Name)** | Extension listant les noms DNS, IP, URI ou adresses e-mail auxquels le certificat s'applique | Le CN n'est plus utilisé pour vérifier l'hôte par les navigateurs modernes ; un certificat sans SAN est invalide pour TLS |
> | **CN (Common Name)** | Champ du sujet historique, encore utile pour l'affichage ou certains annuaires | Croire que le CN suffit à identifier un serveur ou un client : faux en TLS moderne |
> | **EKU (Extended Key Usage)** | Usage autorisé de la clé : `serverAuth`, `clientAuth`, `codeSigning`, `emailProtection` | Un certificat sans EKU ou avec trop d'EKU élargit inutilement les usages ; les clients stricts vérifient l'EKU |
> | **Key Usage** | Contraintes cryptographiques : signature, chiffrement de clé, signature de certificat, etc. | Mettre `keyCertSign` sur un certificat feuille (ou `CA:TRUE`) peut permettre une usurpation de CA |
> | **Chaîne de confiance** | Chemin feuille → intermédiaire(s) → racine de confiance | Envoyer la racine ou l'intermédiaire dans le mauvais ordre, ou oublier l'intermédiaire, casse la vérification |
> | **TLS 1.3** | Version du protocole : échange de clés éphémère, chiffrement authentifié, certificats chiffrés, 1-RTT | TLS 1.3 ne signifie pas que le client est authentifié : sans certificat client ou jeton, le serveur ne sait pas qui appelle |
> | **mTLS** | TLS dans lequel le client présente aussi un certificat et le serveur le vérifie | mTLS authentifie un certificat, pas un droit : il faut encore mapper l'identité à une autorisation |
> | **Révocation** | Invalidation d'un certificat avant son expiration (CRL, OCSP, courte durée) | Une CRL que personne ne télécharge ou un OCSP en échec silencieux ne révoque rien en pratique |
> | **ACME** | Protocole d'émission automatisée de certificats (RFC 8555), utilisé par Let's Encrypt et les CA internes | ACME ne dispense pas de protéger la clé privée ni de surveiller les expirations |
> | **SNI** | Extension TLS indiquant le nom d'hôte demandé, permettant le choix du certificat | Le SNI est visible en clair (sauf ECH) et n'est pas une authentification ; il peut être falsifié par un client |
> | **Pinning** | Épinglage d'une clé ou d'un certificat dans un client | Un pin sur un certificat court sans plan de rotation provoque une panne massive ; préférez un pin sur une CA ou un SPKI avec rotation |
>
> **Analogie de départ** : la CA racine est le sceau de l'État ; l'intermédiaire est le service qui délivre les passeports ; le certificat est le passeport ; le SAN est la liste des pays où il est valable ; l'EKU est la mention « voyage d'affaires » ou « résident » ; la CRL est le registre des passeports perdus, que les douaniers doivent consulter. Le passeport prouve l'identité, pas le droit d'entrer dans un bâtiment précis.
>
> **Pourquoi c'est critique pour un hedge fund** : les flux entre moteurs d'ordres, passerelles de marché, services de risque et bases de positions sont chiffrés et authentifiés par certificats. Une CA compromise permet un homme du milieu parfait ; un certificat expiré peut bloquer l'envoi d'ordres ou l'accès aux données ; un mTLS mal configuré peut accepter n'importe quel client du cluster. DORA exige la sécurité des communications et la maîtrise des accès, avec des preuves de configuration et de revue.

Une PKI n'est pas un objet unique mais une **chaîne de production** : racine protégée, intermédiaires segmentés, profils de certificats, processus d'émission, distribution des chaînes, révocation, rotation, journalisation. Chaque maillon a un propriétaire et une politique. Une PKI interne mal cloisonnée peut être plus dangereuse qu'un certificat public, car elle est implicitement acceptée par des dizaines de services internes.

## 2.1 Concevoir une hiérarchie de CA et le cycle de vie

Une conception robuste sépare les rôles :

```text
       [ CA racine hors ligne ]  (HSM, 10-20 ans, pathlen:1)
                 |
        signe une fois par an / par environnement
                 v
   [ CA intermédiaire prod ]   [ CA intermédiaire staging ]  [ CA intermédiaire clients ]
        (HSM, 2-5 ans, pathlen:0)     (chacune limitée à son usage)
                 |
        emet des certificats feuilles (1 h a 90 jours)
        v
  serveurs / charges / clients / équipements
```

**Lecture pas à pas** :

- La racine ne signe jamais de certificat feuille : sa clé est rarement utilisée, souvent dans un HSM hors ligne, avec cérémonie de sauvegarde et double contrôle.
- Les intermédiaires correspondent à des **domaines d'usage** (production, staging, services internes, clients B2B) et à des environnements : une compromission de l'intermédiaire staging ne doit pas permettre d'usurper la production.
- Les certificats feuilles ont une durée courte : 90 jours maximum pour l'Internet public, 24 h ou moins pour les charges internes modernes (SPIRE, cert-manager, Vault PKI). Plus court signifie moins de temps pour un attaquant, mais plus de dépendance à l'automatisation.
- **Indicateur à surveiller** : le `pathlen` (`pathlen:1` sur la racine, `pathlen:0` sur l'intermédiaire) empêche une sous-CA non prévue de signer d'autres CA.
- **Piège** : une racine de 20 ans ne signifie pas qu'un certificat feuille peut durer 20 ans. La durée de vie doit être proportionnelle à la capacité de rotation et au risque de compromission.

À chaque niveau, documentez : qui détient la clé privée, dans quel HSM ou coffre, qui peut demander un certificat, quels noms sont autorisés, quelle durée, quels EKU, comment révoquer, et comment le renouvellement est automatisé. Une PKI sans procédure de révocation testée n'est pas une PKI complète.

## 2.2 Anatomie d'un certificat X.509 v3

Un certificat X.509 v3 contient un sujet, une clé publique, un émetteur, un numéro de série, des dates, des extensions et une signature de la CA. Les champs à contrôler en priorité :

| Champ / extension | Rôle | Bonne pratique |
|---|---|---|
| `issuer` / `subject` | Autorité émettrice et identité | Sujet lisible ; ne pas dépendre du CN pour TLS |
| `serialNumber` | Identifiant unique du certificat | Unique et aléatoire ; sert à la révocation |
| `notBefore` / `notAfter` | Fenêtre de validité | Courte ; prévoir la dérive d'horloge et l'alerte avant expiration |
| `basicConstraints` | `CA:TRUE/FALSE`, `pathlen` | `CA:FALSE` critique sur les feuilles ; `critical` sur CA |
| `keyUsage` | Opérations autorisées | Feuille ECDSA : `digitalSignature` ; RSA TLS : `digitalSignature` (et `keyEncipherment` seulement pour anciens échanges) ; CA : `keyCertSign, cRLSign` |
| `extendedKeyUsage` | Usage applicatif | `serverAuth` pour serveur, `clientAuth` pour client ; ne pas mélanger sans raison |
| `subjectAltName` | Noms DNS/IP/URI/email | Obligatoire ; lister exactement les noms servis ; wildcard limité à un niveau (`*.payments.example`) |
| `subjectKeyIdentifier` | Empreinte de la clé publique | Utile pour construire les chaînes et identifier une clé |
| `authorityKeyIdentifier` | Référence à la clé de l'émetteur | Aide les clients à choisir le bon intermédiaire |
| `CRL Distribution Points` / `AIA` | Où trouver CRL et OCSP | Utile pour les clients qui les supportent ; ne remplace pas la courte durée |
| `Name Constraints` | Restreindre les noms qu'une CA peut signer | Recommandé pour une CA interne : limite les dégâts en cas de compromission |

**Wildcards et SAN** : un certificat `*.lab.internal` couvre `payments.lab.internal` mais pas `a.b.lab.internal` ni `lab.internal`. Pour des API par tenant, préférez des certificats explicites ou une émission dynamique par charge. Un SAN IP (`IP:127.0.0.1`) n'est vérifié que si le client se connecte à l'IP et vérifie cette IP ; un SAN DNS ne couvre pas une IP.

**Taille et algorithme (repères 2026)** : RSA 2048 bits reste accepté pour la compatibilité, RSA 3072/4096 pour les racines et signatures longues ; ECDSA P-256 (environ 128 bits de sécurité), P-384 (environ 192 bits) ; Ed25519 pour les signatures modernes lorsque la chaîne d'outils le supporte. NIST SP 800-57 et les orientations de migration post-quantique déprécient RSA et ECC à horizon 2030-2035 pour les systèmes critiques : concevez l'agilité (inventaire des algorithmes, capacité à changer de CA et d'algorithme) dès maintenant.

> **Erreur de débutant**
> Générer un certificat avec `-x509` pour chaque service, sans CA intermédiaire, et le distribuer comme « certificat de confiance » à tous les clients. Vous créez des dizaines de racines impossibles à révoquer et à faire tourner. Un certificat auto-signé avec `CN=localhost` et sans SAN sera rejeté par `curl`, Go, Java et les navigateurs modernes.

## 2.3 TLS 1.2 et TLS 1.3 : ce que le handshake prouve

TLS assure **confidentialité**, **intégrité** et **authentification du serveur** (optionnellement du client). En TLS 1.3 (RFC 8446) :

1. Le client envoie `ClientHello` avec versions supportées, suites cryptographiques, SNI, key shares (X25519 ou ECDHE).
2. Le serveur répond `ServerHello` avec la suite retenue et sa part d'échange de clés ; il chiffre ensuite le reste du handshake.
3. Le serveur envoie son certificat et `CertificateVerify` (signature de la transcription du handshake avec sa clé privée), puis `Finished`.
4. Le client vérifie le certificat et la signature, envoie son `Finished` ; s'il y a mTLS, il envoie son propre certificat et `CertificateVerify` (chiffrés).
5. Le trafic applicatif commence (ou en 0-RTT avec des précautions anti-rejeu).

En TLS 1.3, les suites sont uniquement AEAD (`TLS_AES_128_GCM_SHA256`, `TLS_AES_256_GCM_SHA384`, `TLS_CHACHA20_POLY1305_SHA256`), l'échange de clés est éphémère (forward secrecy), la compression et la renégociation ont disparu, et le certificat serveur n'est plus visible en clair sur le réseau. En TLS 1.2, il faut désactiver les suites faibles (RC4, 3DES, CBC non authentifié, RSA key exchange, SHA-1) et exiger ECDHE + AES-GCM ou ChaCha20-Poly1305. TLS 1.0/1.1 sont à proscrire.

Pour vérifier ce qu'un serveur expose réellement :

```bash
openssl s_client -connect payments.lab.internal:443 -servername payments.lab.internal \
  -CAfile root/root.crt -verify_hostname payments.lab.internal -tls1_3 </dev/null
```

**Lecture pas à pas** :

- `-connect` cible le service ; `-servername` envoie le SNI, indispensable derrière un load balancer TLS multi-domaines.
- `-CAfile` fournit l'ancre de confiance ; `-verify_hostname` impose la vérification du nom, ce que `curl` et les navigateurs font par défaut.
- `-tls1_3` force TLS 1.3 pour vérifier la prise en charge ; retirer l'option ou utiliser `-tls1_2` pour tester la compatibilité.
- Dans la sortie, contrôlez `Protocol : TLSv1.3`, `Cipher is TLS_AES_256_GCM_SHA384`, `Verification: OK`, `Verified peername` et `Verify return code: 0 (ok)`.
- **Piège** : `Verify return code: 0` peut apparaître alors que le serveur a refusé le client en mTLS (l'alerte arrive après). Vérifiez aussi `grep -E "alert|error"` et le journal du serveur ; avec `-verify_return_error`, le client s'arrête en cas d'échec de vérification du serveur mais cela ne remplace pas le contrôle de l'alerte d'authentification client.

> **En production / hedge fund**
> Désactivez TLS 1.0/1.1 partout, exigez TLS 1.2 minimum et TLS 1.3 en priorité. Placez les terminateurs TLS dans des zones dédiées et vérifiez que le trafic vers l'intérieur reste chiffré (mTLS ou réseau segmenté). Pour les passerelles de marché et les API de courtiers, documentez la version TLS, les suites, la durée de vie des certificats et le mécanisme de rotation : c'est une question d'audit fréquente.

## 2.4 mTLS : authentifier le client sans se tromper

En mTLS, le serveur demande un certificat client pendant le handshake, vérifie la chaîne jusqu'à une CA de confiance, vérifie la date, l'EKU `clientAuth`, la révocation, puis applique une politique d'autorisation. Une configuration « accepter n'importe quel certificat signé par la CA » n'est pas une autorisation : tous les certificats de la CA ont les mêmes droits.

```text
Client (cert alice, cle privee)                Serveur (cert payments, cle privee)
   |---- ClientHello, SNI, key share ----------->|
   |<--- ServerHello, cert serveur, CertVerify --|
   |     [verifie chaine, SAN, date, EKU]        |
   |---- cert client, CertVerify, Finished ----->|
   |     [verifie chaine, SAN, date,           |
   |      EKU clientAuth, CRL/OCSP]             |
   |<--- autorisation applicative (role, scope) -|
```

**Lecture pas à pas** du schéma :

- Le certificat serveur est vérifié côté client (chaîne, nom, date, usages) ; si le client ne vérifie pas le serveur, un homme du milieu peut collecter le certificat client.
- Le serveur vérifie le certificat client **avant** de traiter la requête ; en TLS 1.3, l'échec se matérialise par une alerte et une fermeture.
- L'identité extraite du SAN (par exemple `alice.payments.lab.internal`) sert de clé d'autorisation : l'application décide si `alice` peut lire `payments` ou seulement `reports`.
- Ne transmettez pas l'identité via un en-tête non signé (`X-Client-Cert`) sans vous assurer que le proxy supprime l'en-tête entrant et le reconstruit après validation.
- **Piège** : si le serveur fait confiance à une CA qui émet aussi des certificats serveur pour d'autres usages, un serveur compromis peut se présenter comme client. Séparez les CA par usage (serveurs, clients, charges) ou imposez des EKU et des sélecteurs.

**Cas du proxy ou du maillage** : un load balancer peut terminer mTLS et transmettre l'identité au backend, mais le backend doit faire confiance au proxy (réseau isolé, mTLS proxy→backend, en-tête nettoyé). Dans Kubernetes, SPIFFE/SPIRE et les maillages fournissent des identités de charge à la place des certificats gérés manuellement (module 4).

## 2.5 Révocation, expiration et rotation

Un certificat expiré n'est plus valide, mais un certificat volé reste valide jusqu'à son expiration si personne ne le révoque. Les mécanismes de révocation :

| Mécanisme | Fonctionnement | Avantages | Limites |
|---|---|---|---|
| **CRL** | Liste signée des numéros de série révoqués, publiée par la CA | Simple, vérifiable hors ligne | Taille croissante ; fraîcheur ; échec si le client ne télécharge pas ou ignore le fichier |
| **OCSP** | Requête en temps réel sur un numéro de série | Fraîcheur | Latence, disponibilité, privacy (le client révèle son usage), échec silencieux fréquent |
| **OCSP stapling** | Le serveur joint une réponse OCSP signée | Évite la requête client | Le serveur doit gérer et renouveler le staple ; pas universel |
| **Certificats courts** | Durée de vie de quelques heures à quelques jours | Réduit fortement la fenêtre d'exploitation ; pas de dépendance à la révocation | Nécessite une automatisation fiable et une horloge correcte ; ne remplace pas la révocation en cas de compromission immédiate |
| **ACME** | Émission et renouvellement automatisés (HTTP-01, DNS-01, TLS-ALPN-01), révocation | Supprime l'expiration manuelle | Sécuriser le compte ACME et les clés ; attention aux limites de taux |

En pratique, combinez : **courte durée + rotation automatisée + révocation d'urgence testée**. Pour une compromission de clé, la révocation doit être immédiate (CRL/OCSP ou suppression de l'identité dans SPIRE/Vault/PKI) et l'ancien certificat doit être refusé même s'il n'a pas expiré.

Avec cert-manager (Kubernetes), un objet `Certificate` typique :

```yaml
apiVersion: cert-manager.io/v1
kind: Certificate
metadata:
  name: payments-server
  namespace: payments
spec:
  secretName: payments-server-tls
  duration: 2160h          # 90 jours
  renewBefore: 360h        # renouvelle 15 jours avant expiration
  issuerRef:
    name: lab-intermediate
    kind: ClusterIssuer
  usages:
    - server auth
  dnsNames:
    - payments.payments.svc
    - payments.payments.svc.cluster.local
```

**Lecture pas à pas** :

- `secretName` est le Secret Kubernetes où cert-manager stocke le certificat, la clé et la chaîne (`tls.crt`, `tls.key`, `ca.crt`).
- `duration` et `renewBefore` définissent la fenêtre d'émission et la marge de renouvellement ; périmètre recommandé : `renewBefore` au moins 1/3 de la durée, et alerte si le renouvellement échoue.
- `issuerRef` pointe vers un émetteur qui détient la clé de la CA intermédiaire (idéalement via un HSM ou un service interne, pas un Secret lisible par tous).
- `usages` et `dnsNames` doivent correspondre exactement à ce que le service expose ; un certificat sans le nom du Service échoue côté client.
- **Indicateur à surveiller** : `cmctl status certificate payments-server -n payments` (ou `kubectl describe certificate`) doit montrer `Ready=True` et une date de renouvellement cohérente. Un `Ready=False` avec `renewal` en échec est une panne annoncée.
- **Piège** : un `Certificate` avec `duration: 24h` sans surveillance peut expirer pendant un week-end si le contrôleur est indisponible. Testez la rotation et alertez sur `certificate_expiration_timestamp_seconds` ou l'événement `Renewal` en échec.

## 2.6 Diagnostiquer une panne PKI/TLS

Ordre de diagnostic recommandé, du plus simple au plus profond :

1. **Heure** : `date -u` sur client et serveur. Un décalage de plus que la tolérance fait échouer `notBefore`/`notAfter` et les signatures de jetons.
2. **Nom** : le client appelle-t-il le nom présent dans le SAN ? `curl -v` affiche `subjectAltName` et l'erreur de correspondance.
3. **Chaîne** : le serveur envoie-t-il l'intermédiaire ? `openssl s_client -showcerts` ; un client qui ne connaît que la racine échoue avec `unable to get local issuer certificate`.
4. **Usages** : EKU `serverAuth` côté serveur, `clientAuth` côté client ; un certificat `clientAuth` seul ne peut pas servir de serveur.
5. **Clé** : la clé privée correspond-elle au certificat ? Comparez les empreintes de clé publique.
6. **Révocation** : le client vérifie-t-il la CRL/OCSP ? Attention aux échecs silencieux et aux CRL expirées.
7. **Protocole** : version et suites négociées ; un serveur qui n'accepte que TLS 1.3 et un client forcé en TLS 1.1 échouent.

Commandes de contrôle :

```bash
openssl x509 -in server/server.crt -noout -subject -issuer -dates -serial
openssl x509 -in server/server.crt -noout -ext subjectAltName,extendedKeyUsage,keyUsage,basicConstraints
openssl verify -CAfile root/root.crt -untrusted intermediate/intermediate.crt server/server.crt
openssl verify -CAfile root/root.crt -untrusted intermediate/intermediate.crt \
  -verify_hostname payments.lab.internal server/server.crt
openssl x509 -in server/server.crt -noout -pubkey | sha256sum
openssl pkey -in server/server.key -pubout | sha256sum
```

**Lecture pas à pas** :

- `-ext` cible les extensions critiques : vérifiez SAN, EKU, Key Usage et `CA:FALSE`.
- `-untrusted` fournit l'intermédiaire sans le déclarer ancre de confiance ; `-CAfile` reste la seule racine acceptée. Inverser les rôles revient à faire confiance à l'intermédiaire comme racine.
- `-verify_hostname` test un nom précis ; pour une IP, utilisez `-verify_ip`.
- Les deux empreintes `sha256sum` doivent être identiques : une clé ne correspondant pas au certificat est une erreur fréquente après un copier-coller de fichiers.
- **Piège** : ne testez pas avec `-CAfile intermediate.crt` en production pour « faire passer » une chaîne cassée. Le client doit valider jusqu'à la racine ; l'erreur de chaîne est un défaut à corriger côté serveur.

## 2.7 TP 1 : CA locale, certificats, mTLS et révocation

**Objectif** : construire une racine et une intermédiaire, émettre un certificat serveur et un certificat client avec SAN, vérifier chaîne/date/SAN, établir une session mTLS, refuser un client sans certificat ou révoqué, puis révoquer et vérifier.

**Prérequis** : OpenSSL 3.x (`openssl version`), Bash, répertoire de lab dédié. Durée : 45 à 60 minutes. Aucun privilège root nécessaire.

### Étape 1 : Préparer l'arborescence et la racine

```bash
mkdir -p ~/lab-identites-pki/tp1/{root,intermediate/newcerts,server,client}
cd ~/lab-identites-pki/tp1
openssl version
```

Créez `root/root.cnf` :

```ini
[ req ]
distinguished_name = dn
prompt = no
x509_extensions = v3_ca

[ dn ]
O = HedgeFund Lab
CN = Lab Root CA

[ v3_ca ]
basicConstraints = critical, CA:TRUE, pathlen:1
keyUsage = critical, keyCertSign, cRLSign
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid:always
```

```bash
openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-384 -out root/root.key
chmod 600 root/root.key
openssl req -x509 -new -key root/root.key -sha384 -days 3650 -config root/root.cnf -out root/root.crt
openssl x509 -in root/root.crt -noout -subject -dates -ext basicConstraints,keyUsage
```

**Lecture pas à pas** :

- `genpkey` génère une clé EC P-384 (adaptée à une racine) ; `chmod 600` limite sa lecture au propriétaire.
- `req -x509` auto-signe le certificat avec les extensions `v3_ca` ; `pathlen:1` autorise une seule sous-CA.
- La vérification attend `CA:TRUE, pathlen:1` et `Certificate Sign, CRL Sign`.
- **Piège** : ne réutilisez jamais cette clé de lab en production ; une racine réelle doit être générée dans un HSM ou hors ligne avec cérémonie et sauvegardes chiffrées.

### Étape 2 : Créer et signer l'intermédiaire

`intermediate/intermediate.cnf` :

```ini
[ req ]
distinguished_name = dn
prompt = no

[ dn ]
O = HedgeFund Lab
CN = Lab Issuing CA

[ v3_intermediate ]
basicConstraints = critical, CA:TRUE, pathlen:0
keyUsage = critical, keyCertSign, cRLSign
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid:always
```

```bash
openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-384 -out intermediate/intermediate.key
chmod 600 intermediate/intermediate.key
openssl req -new -key intermediate/intermediate.key -config intermediate/intermediate.cnf -out intermediate/intermediate.csr
openssl x509 -req -in intermediate/intermediate.csr -CA root/root.crt -CAkey root/root.key \
  -CAcreateserial -days 1825 -sha384 -extfile intermediate/intermediate.cnf \
  -extensions v3_intermediate -out intermediate/intermediate.crt
openssl verify -CAfile root/root.crt intermediate/intermediate.crt
```

Le résultat attendu est `intermediate/intermediate.crt: OK`. L'intermédiaire a `pathlen:0` : il ne peut pas créer de sous-CA.

### Étape 3 : Émettre le certificat serveur avec SAN

`server/server.ext` :

```ini
[ v3_server ]
basicConstraints = critical, CA:FALSE
keyUsage = critical, digitalSignature
extendedKeyUsage = serverAuth
subjectAltName = DNS:localhost, DNS:payments.lab.internal, IP:127.0.0.1
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid,issuer
```

```bash
openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256 -out server/server.key
chmod 600 server/server.key
openssl req -new -key server/server.key -subj "/O=HedgeFund Lab/CN=payments.lab.internal" -out server/server.csr
openssl x509 -req -in server/server.csr -CA intermediate/intermediate.crt -CAkey intermediate/intermediate.key \
  -CAserial intermediate/intermediate.srl -CAcreateserial -days 90 -sha256 \
  -extfile server/server.ext -extensions v3_server -out server/server.crt
openssl verify -CAfile root/root.crt -untrusted intermediate/intermediate.crt server/server.crt
```

**Lecture pas à pas** :

- `server.ext` déclare `CA:FALSE`, l'EKU `serverAuth` et les SAN attendus (nom local, nom métier, IP de boucle locale).
- `-CAserial` et `-CAcreateserial` gèrent le fichier de numéros de série de l'intermédiaire ; chaque certificat émis reçoit un numéro unique.
- La vérification attend `server/server.crt: OK` ; la chaîne est feuille → intermédiaire → racine.
- **Piège** : le CN `payments.lab.internal` ne dispense pas du SAN. Sans `subjectAltName`, la vérification de nom échoue.

### Étape 4 : Émettre le certificat client via la base de la CA

Pour pouvoir révoquer proprement, émettez le client avec `openssl ca` :

```bash
: > intermediate/index.txt
echo 1000 > intermediate/serial
echo 1000 > intermediate/crlnumber
```

`intermediate/ca.cnf` :

```ini
[ ca ]
default_ca = CA_default

[ CA_default ]
dir = ./intermediate
database = $dir/index.txt
new_certs_dir = $dir/newcerts
certificate = $dir/intermediate.crt
private_key = $dir/intermediate.key
serial = $dir/serial
crlnumber = $dir/crlnumber
default_md = sha256
default_days = 30
default_crl_days = 7
policy = policy_loose
unique_subject = no
copy_extensions = none

[ policy_loose ]
organizationName = supplied
commonName = supplied

[ v3_client ]
basicConstraints = critical, CA:FALSE
keyUsage = critical, digitalSignature
extendedKeyUsage = clientAuth
subjectAltName = DNS:alice.payments.lab.internal
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid,issuer

[ crl_ext ]
authorityKeyIdentifier = keyid:always
```

`client/client.cnf` :

```ini
[ req ]
distinguished_name = dn
prompt = no

[ dn ]
O = HedgeFund Lab
CN = alice.payments.lab.internal
```

```bash
openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256 -out client/client.key
chmod 600 client/client.key
openssl req -new -key client/client.key -config client/client.cnf -out client/client.csr
openssl ca -config intermediate/ca.cnf -in client/client.csr -extensions v3_client \
  -days 30 -batch -notext -out client/client.crt
openssl verify -CAfile root/root.crt -untrusted intermediate/intermediate.crt client/client.crt
```

**Lecture pas à pas** :

- `index.txt`, `serial` et `crlnumber` constituent la base de données de l'intermédiaire ; sans eux, `openssl ca` refuse de fonctionner.
- `openssl ca` signe le CSR avec l'intermédiaire et applique l'extension `v3_client` : `clientAuth` et SAN `alice.payments.lab.internal`.
- `-notext` produit un fichier PEM propre, sans texte explicatif, utilisable directement.
- **Piège** : la base de données et la clé de l'intermédiaire sont sensibles ; en production, elles vivent dans un HSM ou un service d'émission, pas dans le répertoire d'un développeur.

### Étape 5 : Vérifier chaîne, date, nom et usages (cas positifs et négatifs)

```bash
openssl verify -CAfile root/root.crt -untrusted intermediate/intermediate.crt \
  -verify_hostname payments.lab.internal server/server.crt
openssl verify -CAfile root/root.crt -untrusted intermediate/intermediate.crt \
  -verify_ip 127.0.0.1 server/server.crt
openssl verify -CAfile root/root.crt -untrusted intermediate/intermediate.crt \
  -verify_hostname evil.lab.internal server/server.crt || true
END=$(date -d "$(openssl x509 -in server/server.crt -noout -enddate | cut -d= -f2)" +%s)
openssl verify -attime $((END + 1)) -CAfile root/root.crt \
  -untrusted intermediate/intermediate.crt server/server.crt || true
```

Résultats attendus : `OK` pour les deux premiers, `Hostname mismatch` pour le nom erroné, `certificate has expired` pour la date simulée. `-attime` accepte un horodatage UNIX et permet de tester l'expiration sans changer l'horloge système.

### Étape 6 : Session mTLS avec `s_server` et `s_client`

Terminal A :

```bash
cd ~/lab-identites-pki/tp1
openssl s_server -accept 8443 -cert server/server.crt -key server/server.key \
  -cert_chain intermediate/intermediate.crt -CAfile root/root.crt \
  -Verify 2 -verify_return_error -www
```

Terminal B :

```bash
cd ~/lab-identites-pki/tp1
echo | openssl s_client -connect 127.0.0.1:8443 -CAfile root/root.crt \
  -verify_hostname payments.lab.internal -verify_return_error \
  -cert client/client.crt -key client/client.key -cert_chain intermediate/intermediate.crt -tls1_3
```

**Lecture pas à pas** :

- `-cert_chain` fournit l'intermédiaire à envoyer avec le certificat ; le client doit l'inclure pour que le serveur qui ne connaît que la racine puisse construire la chaîne.
- `-Verify 2` exige un certificat client et autorise une profondeur de 2 ; `-verify_return_error` fait échouer le handshake si la vérification échoue.
- Dans le terminal B, cherchez `Verification: OK`, `Verified peername: payments.lab.internal`, `Verify return code: 0 (ok)` et vérifiez que le serveur a bien reçu le sujet `alice.payments.lab.internal` (visible dans `s_server` ou dans la page `-www`).
- **Test négatif 1** : relancez `s_client` sans `-cert`/`-key`. Le handshake doit échouer côté serveur (`peer did not return a certificate` ou alerte).
- **Test négatif 2** : générez un certificat client auto-signé par une autre CA (« rogue ») et présentez-le : le serveur doit refuser avec `certificate verify failed`.

### Étape 7 : Révoquer le client et prouver le refus

```bash
openssl ca -config intermediate/ca.cnf -revoke client/client.crt -batch
openssl ca -config intermediate/ca.cnf -gencrl -out intermediate/intermediate.crl
openssl crl -in intermediate/intermediate.crl -noout -text | head -20
openssl verify -crl_check -CRLfile intermediate/intermediate.crl \
  -CAfile root/root.crt -untrusted intermediate/intermediate.crt client/client.crt || true
```

Attendu : `Revoking Certificate 1000.`, puis `error 23 at 0 depth lookup: certificate revoked` et `verification failed`. Pour le test mTLS avec CRL, arrêtez `s_server` et relancez-le avec `-CRL intermediate/intermediate.crl -crl_check` avant de relancer `s_client` : le serveur doit journaliser `verify error:num=23:certificate revoked` et fermer la connexion. Selon votre version d'OpenSSL, l'option de `s_server`/`s_client` peut s'appeler `-CRL` ; vérifiez avec `openssl s_server -help | grep -i crl`.

### Critères de réussite

- [ ] La racine a `CA:TRUE`, `pathlen:1`, `keyCertSign` et `cRLSign`.
- [ ] L'intermédiaire a `pathlen:0` et est vérifiée par la racine.
- [ ] Le serveur a `CA:FALSE`, `serverAuth`, SAN corrects, et la chaîne est valide.
- [ ] Le client a `clientAuth` et un SAN d'identité.
- [ ] La vérification de nom échoue pour un mauvais hôte et la vérification de date échoue après expiration.
- [ ] mTLS réussit avec le client valide, échoue sans certificat et avec un certificat d'une autre CA.
- [ ] La révocation produit une CRL et la vérification CRL échoue pour le certificat révoqué.
- [ ] Les clés privées sont en `chmod 600` et aucune n'est publiée.

### Nettoyage

```bash
cd ~
rm -rf ~/lab-identites-pki/tp1
```

> **En production / hedge fund**
> En production, les clés de CA (racine et intermédiaires) ne doivent jamais être présentes sur un poste développeur ni dans un dépôt Git. Utilisez un HSM ou un service d'émission, séparez les CA par environnement et par usage, automatisez le renouvellement, testez la révocation au moins une fois par an, et surveillez l'expiration avec des alertes à J-30, J-14 et J-3. Un certificat interne expiré peut arrêter une passerelle d'ordres : traitez les certificats comme des composants de production supervisés.

> **À savoir expliquer** : pourquoi il faut vérifier toute la chaîne (racine, intermédiaire, feuille) et pas seulement la signature de la feuille ; pourquoi un certificat valide mais sans SAN, avec un mauvais EKU ou expiré est refusé ; pourquoi mTLS ne remplace pas une autorisation applicative ; et pourquoi une CRL n'est utile que si le client la télécharge, la vérifie et la considère fraîche. La réponse attendue relie chaque contrôle à un échec concret : chaîne incomplète, erreur de nom, usage détourné, usurpation de service, révocation ignorée.

## 2.8 Quiz

1. Pourquoi une racine de CA ne doit-elle jamais signer directement des certificats feuilles ?
2. Un client reçoit `unable to get local issuer certificate`. Quelles sont les causes probables et comment diagnostiquer ?
3. À quoi servent le SAN et l'EKU ? Donnez un exemple de certificat mal configuré pour chaque champ.
4. En TLS 1.3, le certificat client est-il visible sur le réseau ? Pourquoi ?
5. Pourquoi la révocation par CRL est-elle souvent insuffisante en pratique, et comment la combiner avec les certificats courts ?

<details>
<summary>Réponses</summary>

1. Parce que la clé de la racine doit être protégée au maximum et rarement utilisée. Signer directement avec elle rend sa compromission catastrophique (toute la PKI est à refaire), empêche la rotation par environnement et mélange les usages. L'intermédiaire isole l'émission, peut être révoqué et limité par EKU/name constraints. La racine ne signe que les intermédiaires, idéalement hors ligne.

2. Causes : le serveur n'envoie pas l'intermédiaire ; le client ne possède pas la racine ou possède l'ancienne ; la chaîne est dans le mauvais ordre ; le client ne fait pas confiance au magasin système ; un proxy intercepte. Diagnostic : `openssl s_client -showcerts` pour voir les certificats envoyés, `openssl verify -CAfile root -untrusted intermediate chain` hors ligne, vérification de l'émetteur du certificat avec `openssl x509 -noout -issuer`, et contrôle du truststore du client (Go, Java, curl utilisent des magasins différents).

3. Le SAN liste les noms/IP couverts par le certificat ; l'EKU restreint l'usage (serveur, client, signature). Mal configuré : un certificat serveur avec seulement le CN et sans SAN est rejeté par les clients modernes ; un certificat client avec `serverAuth` uniquement ne sera pas accepté pour mTLS ; un certificat feuille avec `CA:TRUE` peut être utilisé pour signer.

4. Non, en TLS 1.3 le certificat client est envoyé après le `ServerHello`, dans une partie chiffrée du handshake. Seule la demande de certificat (`CertificateRequest`) et les métadonnées de handshake non chiffrées sont visibles ; le certificat et la signature `CertificateVerify` sont protégés. En TLS 1.2, le certificat client était envoyé avant `ChangeCipherSpec` et restait souvent visible.

5. La CRL peut être volumineuse, peu fraîche, non téléchargée ou ignorée par les clients ; l'OCSP ajoute latence et points de défaillance et révèle l'usage. Les certificats courts réduisent la fenêtre d'exploitation à la durée de vie sans dépendre d'un service de révocation, mais il faut une automatisation fiable et une révocation immédiate en cas de compromission (suppression de l'entrée dans Vault/SPIRE, CRL/OCSP, blocage applicatif). Combinez les deux et testez le chemin de révocation.

</details>
<!-- DETAIL:FIN -->
