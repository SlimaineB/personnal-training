# Module 5 : Supply chain : SBOM, VEX, provenance et signature

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

La **chaîne d'approvisionnement logicielle** regroupe tout ce qui produit et distribue un artefact : code source, dépendances, outils de build, images de base, CI, registre et déploiement. La question qui structure le chapitre n'est plus « avons-nous un SBOM ? » mais : « cette image déployée chez un client contient-elle le composant X, en quelle version, construite par quel pipeline, et cette vulnérabilité l'affecte-t-elle vraiment ? ». Répondre en moins d'une heure à cette question exige des preuves reliées entre elles, pas une collection de fichiers JSON.

## 2. L'intuition

> **À retenir**
> - SBOM, provenance, signature, attestation et VEX répondent à des questions différentes ; aucun ne remplace les autres.
> - Générez le SBOM depuis le digest livré, conservez-le avec l'historique des versions et reliez-le aux déploiements.
> - Un VEX est une déclaration signée, justifiée et datée, pas une suppression de CVE.
> - SLSA L2 garantit la signature de la provenance, pas un build sain ; L3 ajoute l'isolation.
> - Signez et vérifiez par digest avec une identité précise ; une signature jamais vérifiée à l'usage ne protège rien.

## 3. La construction mentale

![Carte du chapitre : Module 5 : Supply chain : SBOM, VEX, provenance et signature](assets/parcours/04-supply-chain.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **Quatre questions et une carte des preuves**
- **SBOM et CBOM : décrire ce qui est réellement livré**
- **VEX et SLSA : exploitabilité et garanties de build**
- **Signer et vérifier avec Sigstore**
- **Politique de confiance de bout en bout**

## 4. Le mécanisme réel

<!-- CONCEPT:supply-chain-sbom -->

### Quatre questions et une carte des preuves

Trois familles de compromission se distinguent et appellent des contrôles différents. La **dépendance malveillante** change de mainteneur ou de version et exécute du code à l'installation ou à l'import ; le **build compromis** détourne un workflow, une action, un cache ou un jeton ; la **distribution altérée** modifie un registre, un CDN ou un tag après publication. Le SBOM et la curation aident contre la première, l'isolation et la provenance contre la deuxième, la signature et la vérification par digest contre la troisième. Un programme qui n'achète que des scanners laisse ouvert le bâtiment compromis ; un programme qui ne fait que signer laisse passer une dépendance piégée installée avant la signature.

Quatre questions structurent toute politique de confiance. De quoi l'artefact est-il composé ? Qui l'a produit, à partir de quel code et avec quel builder ? Qui l'a signé ou approuvé ? Est-il réellement vulnérable dans notre contexte ? Chaque réponse a une preuve associée (SBOM, provenance, signature, VEX) et une limite. Un SBOM dépend de la qualité du générateur et de l'exhaustivité des couches. Une provenance ne garantit pas que le code ou le workflow était sain. Une signature valide d'une mauvaise identité ne vaut rien. Un VEX fondé sur une analyse fausse crée une fausse assurance.

Le scénario des soixante minutes sert de test de maturité. Une CVE critique tombe à 9 h ; l'astreinte interroge l'inventaire et obtient les digests concernés avec leurs environnements et propriétaires. Pour chacun, elle vérifie si l'image est encore déployée, si le composant est chargé et si la fonction vulnérable est atteignable. Selon la politique de SLA, elle corrige, atténue réseau ou configuration, ou produit un VEX signé avec justification et date de révision. À 10 h, elle doit pouvoir dire quels services sont réellement exposés, quels tickets existent et quelles décisions sont documentées. Ce résultat suppose que l'inventaire soit à jour, corrélé aux déploiements, et que les SBOM aient été générés à partir des artefacts livrés et non des dépôts.

| Artefact | Question | Exemple |
|---|---|---|
| SBOM | De quoi est fait l'artefact ? | Composants, versions et relations en CycloneDX ou SPDX |
| Provenance | Qui l'a construit, depuis quel commit, avec quel builder ? | Attestation in-toto SLSA |
| Signature | Qui a émis ou approuvé cet artefact ? | `cosign` keyless via Fulcio et Rekor |
| Attestation | Quelle propriété signée est déclarée ? | SBOM attesté, provenance, VEX, résultat de scan |
| VEX | La vulnérabilité affecte-t-elle ce produit ? | `not_affected`, `affected`, `fixed`, `under_investigation` |
| SLSA | Quel niveau de garantie sur la source et le build ? | Build L0-L3, Source L1-L4 |

### SBOM et CBOM : décrire ce qui est réellement livré

Un **SBOM** (*Software Bill of Materials*) est l'inventaire machine des composants d'un artefact, avec versions, licences et relations. Deux formats dominent. **CycloneDX**, porté par l'OWASP et normalisé ECMA-424, est stable en 1.7 depuis octobre 2025 ; la version 2.0 est en finalisation à la fin 2026, avec des profils de menace, de confidentialité et de suivi post-quantique. **SPDX**, porté par la Linux Foundation, est stable en 3.0.1 et normalisé ISO/IEC 5962:2026 ; attention, de nombreux outils écrivent encore du SPDX 2.3, non rétrocompatible. Le CRA européen n'impose pas de format nommé mais exige un format lisible par machine couvrant au moins les dépendances de premier niveau ; un contrat client peut être plus strict. Choisissez un format principal, documentez la version et testez la conversion avant de la promettre.

La source de génération compte plus que l'outil. Scanner un répertoire détecte manifestes et lockfiles mais rate les paquets de l'image de base et ceux ajoutés pendant le build. Le SBOM utile est généré dans le pipeline à partir du **digest** de l'image livrée, ou de l'archive exportée, avec une version d'outil épinglée. Syft, Trivy et Grype peuvent produire ou consommer ces inventaires ; un scan de vulnérabilités peut ensuite s'appuyer sur le SBOM sans relire l'image. Documentez l'outil, sa version, la source scannée et l'horodatage : deux SBOM du même digest peuvent sembler contradictoires alors qu'ils ne couvrent pas le même périmètre.

Les règles de qualité sont simples à énoncer et souvent négligées. Le périmètre décrit l'artefact livré, pas le dépôt ; les composants portent un identifiant stable comme le `purl`, un nom et une version exacts, et un `CPE` si pertinent ; le graphe de dépendances est présent, pas seulement une liste à plat ; les empreintes, licences et métadonnées d'outil sont renseignées ; le SBOM est signé ou attaché comme attestation au digest ; il est conservé aussi longtemps que les versions supportées ; enfin, il est généré de façon reproductible. Un SBOM stocké sans table de correspondance digest vers environnement et vers client devient un cimetière de fichiers inutilisable en incident.

L'exploitation réelle enchaîne quatre gestes : retrouver le composant par identifiant et plage de versions, prioriser selon l'exposition et l'atteignabilité, décider (corriger, atténuer ou documenter un VEX), puis prouver en conservant SBOM, VEX signé, ticket et preuve de remédiation. Conservez aussi l'historique des SBOM par digest : la question réglementaire porte souvent sur la période d'exposition et sur les versions livrées dans le passé, pas seulement sur l'état du jour. Un **CBOM** applique la même logique à la cryptographie (algorithmes, clés, certificats, protocoles) pour répondre notamment à l'ordre exécutif américain EO 14412, qui fixe une échéance en mars 2027. Commencez par les usages à fort impact : terminaisons TLS, signatures de code, autorités internes, données chiffrées au repos et échanges de machines.

### VEX et SLSA : exploitabilité et garanties de build

Un **VEX** (*Vulnerability Exploitability eXchange*) exprime le statut d'une vulnérabilité pour un produit précis : `not_affected`, `affected`, `fixed` ou `under_investigation`, avec une justification normalisée comme « code vulnérable non présent » ou « fonction non appelée ». Ce n'est pas une suppression silencieuse de CVE : c'est une déclaration de responsabilité, spécifique à un produit et à un digest, signée et traçable jusqu'à l'analyse qui la fonde. Un VEX sans digest, sans auteur ni date n'est pas exploitable par un client ou un scanner. Si l'analyse est incertaine, préférez `under_investigation` à un `not_affected` optimiste. Un VEX se révise à chaque changement de configuration, de code ou de version, et s'invalide au plus tard à la release suivante. Couplé au SBOM, il réduit le bruit des scanners et concentre les SLA sur ce qui est réellement exploitable ; encore faut-il que le VEX soit signé, sinon un attaquant peut masquer une vulnérabilité réelle.

**SLSA** (*Supply-chain Levels for Software Artifacts*) gradue les garanties sur la source et le build. Le **Build Track** va de L0, sans garantie, à L3 : L1 atteste qu'une provenance existe ; L2 exige une provenance signée par une plateforme de build hébergée, ce qui protège contre l'altération après le build ; L3 ajoute une plateforme durcie, une isolation forte entre builds et une clé de signature inaccessible aux étapes de build, ce qui protège contre l'altération pendant le build. Les attestations GitHub sans configuration supplémentaire correspondent à L2 ; un reusable workflow centralisé et isolé permet d'approcher L3. Le **Source Track** va de L1, système de contrôle de version moderne, à L4, revue par deux personnes sur les branches protégées avec contrôles appliqués en continu. Source L4 est un objectif de gouvernance, pas un interrupteur.

Une attestation de provenance relie un **sujet** : l'artefact par digest : à un **prédicat** décrivant le build : dépôt, commit, workflow, builder, entrées, identifiant d'exécution. Elle est signée dans une enveloppe DSSE, ce qui protège la représentation canonique contre les attaques de re-sérialisation. Le consommateur ne lit pas seulement le JSON : il vérifie la signature, l'identité du signataire, le sujet et les champs de politique (dépôt, branche ou tag, builder attendu) avec `gh attestation verify` ou `cosign verify-attestation`. Trois questions sont indépendantes : la signature est-elle valide et émise par la bonne clé ? Le sujet correspond-il au digest réellement déployé ? Le prédicat respecte-t-il la politique ? Une réponse positive ne dit rien de la propreté du code exécuté pendant le build. TanStack, AsyncAPI et LiteLLM l'ont rappelé : un artifact peut porter une provenance parfaitement valide tout en étant malveillant si le workflow de release a été détourné ou si une charge utile est téléchargée à l'exécution.

### Signer et vérifier avec Sigstore

Une signature relie un artefact à une identité et à un contenu. **Sigstore** et son client **cosign** permettent une signature *keyless* sans clé de longue durée. Le client génère une paire de clés éphémère, s'authentifie auprès d'un fournisseur OIDC et obtient de **Fulcio**, autorité de certification, un certificat X.509 de quelques minutes lié à son identité : par exemple l'URL du workflow GitHub, du dépôt et de la référence. Il signe ensuite le digest, enregistre la signature dans **Rekor**, journal de transparence, et la signature est publiée dans le registre OCI. Le vérificateur n'a besoin que de l'identité attendue, de l'émetteur OIDC et du trust root Sigstore. Une clé gérée dans KMS ou HSM reste possible pour un usage privé ou hors ligne.

Le **digest** est le pivot de tout le dispositif. Un tag comme `v1.4.2` est une étiquette mobile : il peut être déplacé vers un autre contenu après signature. Toute promotion, tout inventaire et toute vérification doivent référencer `image@sha256:...`. La vérification ne se contente jamais de « une signature existe » : elle contrôle l'identité exacte du certificat, l'émetteur OIDC, la chaîne de certification, l'entrée de transparence et la cohérence avec l'artefact. Utiliser `--certificate-identity-regexp '.*'` ou omettre l'identité et l'émetteur revient à accepter la signature de n'importe quel projet Sigstore public. Écrivez la politique comme un test, faites-la relire, et prévoyez le cas d'une identité qui change après un renommage de workflow ou un passage de branche à tag.

Une politique complète vérifie cinq éléments : l'identité du signataire, l'artefact par digest, la provenance (dépôt, workflow, builder autorisés), le contenu (SBOM présent, vulnérabilités critiques couvertes par un VEX valide) et l'application effective au déploiement. La vérification doit être imposée à l'admission Kubernetes, au contrôleur de politique de registre ou avant un `helm install`, pas seulement affichée dans un tableau de bord. La consommatrice qui ne télécharge que le manifeste sans inspecter les artefacts associés de signature passe à côté du contrôle. Pour les mises à jour, pensez aussi à **TUF** (*The Update Framework*) afin de résister à la substitution de clés et au rollback, et documentez la révocation : sans procédure de retrait, un artefact compromis resterait accepté.

### Politique de confiance de bout en bout

La confiance dans la chaîne se décide explicitement : quels registres sont autorisés, quelles identités peuvent signer, quels workflows sont acceptés, quelles images sont admises, comment un artefact est révoqué. Un registre interne doit être authentifié, immuable sur les tags publiés et protégé contre les miroirs non maîtrisés qui réintroduiraient un artefact piégé. Une politique qui vérifie la signature mais pas la provenance accepte une image correctement signée par un autre pipeline ; une politique qui vérifie la provenance mais accepte un tag mobile laisse une fenêtre de substitution ; une politique qui ingère un VEX non signé peut être manipulée.

La boucle complète (inventaire, détection, priorisation, décision, remédiation, preuve) est ce qui transforme des fichiers en capacité de réponse. Sans elle, le SBOM reste un fichier JSON de plus, la signature un rituel et la provenance une case cochée. La maturité consiste à savoir ce que chaque preuve garantit, ce qu'elle ne garantit pas, et à vérifier celle qui compte au moment où l'artefact est réellement exécuté.

## 5. L'application

**Objectifs du chapitre**

- Choisir un format et une stratégie SBOM adaptés (CycloneDX 1.7, SPDX 3.0.1) et produire des SBOM de qualité, reliés aux artefacts réellement livrés.
- Distinguer SBOM, VEX, provenance, signature, attestation et niveaux SLSA, et savoir ce que chacun prouve, ou ne prouve pas.
- Exploiter un SBOM en cas de nouvelle CVE : inventaire, priorisation, décision, preuve.
- Comprendre SLSA v1.2 (Build Track et Source Track) et produire des attestations vérifiables.
- Mettre en œuvre Sigstore/cosign en keyless et avec clé, avec des politiques de vérification strictes côté consommateur.
- Rédiger et signer des VEX défendables, et les intégrer à la politique d'admission.

**Mise en pratique guidée**

- **5.6 TP 5 : De l'image au consommateur qui vérifie** — produire une chaîne complète SBOM → signature → attestation → vérification → décision, et constater l'échec d'une vérification en cas de substitution.
  - Étapes : Étape 1 : Construire et pousser une image (15 min) · Étape 2 : SBOM et scan à partir du SBOM (20 min) · Étape 3 : Signer et attester par digest (20 min) · Étape 4 : Rédiger, signer et tester un VEX (20 min)

## 6. La vérification

1. Quelles sont les différences entre SBOM, provenance, signature, attestation et VEX ?
2. Pourquoi un SBOM d'image est-il plus utile qu'un SBOM de dépôt pour répondre à une alerte CVE ?
3. Que signifie `not_affected` dans un VEX, et quelles preuves faut-il pour l'utiliser ?
4. Quelle est la différence entre SLSA Build L2 et Build L3 ? Que ne garantit pas L3 ?
5. Pourquoi une attestation de provenance valide peut-elle accompagner un paquet malveillant ? Donnez deux mécanismes.
6. Pourquoi `cosign verify` sans contrainte d'identité est-il dangereux ? Quelle est la bonne pratique ?
7. Pourquoi vérifier une image par tag est-il insuffisant, et que doit-on utiliser à la place ?
8. Que demande l'EO 14412 sur le CBOM, et pourquoi un inventaire crypto partiel mais vivant vaut-il mieux qu'un projet parfait ?

<details>
<summary>Réponses</summary>

1. Le SBOM décrit la composition :
    - La provenance décrit l'origine et le processus de construction
    - La signature prouve l'émission/approbation par une identité
    - L'attestation est une déclaration signée qui peut contenir provenance, SBOM, VEX ou scan
    - Le VEX exprime le statut d'exploitabilité d'une vulnérabilité pour un produit.

2. Parce que l'image livrée contient les paquets OS, les dépendances installées, les fichiers ajoutés par les couches et l'image de base, alors qu'un SBOM de dépôt ne voit que les manifestes et peut rater des composants réellement exposés.

3. Que la vulnérabilité n'affecte pas le produit.
    - Preuves : composant absent, code vulnérable non compilé, fonction non appelée (atteignabilité), configuration non exploitable, test reproductible
    - Il faut lier le VEX au digest, documenter la méthode et le maintenir.

4. L2 : provenance signée par une plateforme hébergée, protège contre l'altération après le build.
    - L3 : plateforme durcie, isolation entre builds, clé de signature inaccessible au build.
    - L3 ne garantit pas que le code source est sain, que les dépendances sont propres, ni que le workflow n'exécute pas du code non fiable.

5. Parce que l'attestation prouve le processus, pas la propreté du code.
    - Mécanismes : exécution de code de PR dans un workflow privilégié (pwn request), cache empoisonné
    - Aussi jeton volé, dépendance malveillante, charge utile téléchargée à l'exécution (IPFS).

6. Parce que n'importe quelle identité Sigstore publique pourrait signer une image et être acceptée.
    - Il faut fixer `--certificate-identity` (ou une regex précise) et `--certificate-oidc-issuer`, ou vérifier une clé publique explicitement approuvée.

7. Parce qu'un tag est mutable : il peut pointer vers un autre digest, non signé.
    - On vérifie et déploie par digest (`image@sha256:...`), ce qui lie la vérification et l'exécution au même artefact.

8. L'EO 14412 demande une visibilité sur les algorithmes et actifs cryptographiques (CBOM) pour mars 2027.
    - Un inventaire partiel mais à jour permet déjà de prioriser la migration post-quantique et de détecter les usages non conformes
    - Attendre l'exhaustivité repousse la réduction du risque et laisse des actifs inconnus.


> **À retenir**
> - **SBOM = inventaire** ; **VEX = décision d'exploitabilité** ; **provenance = origine et processus** ; **signature = authenticité** ; **SLSA = niveau de garantie vérifiable**.
> - Signez et vérifiez **par digest**, avec une politique d'identité stricte, et **imposez la vérification** à l'admission.
> - Une provenance valide ne prouve pas un build sain : la sécurité du workflow et l'isolation du build restent la priorité.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Choisir un format et une stratégie SBOM adaptés (CycloneDX 1.7, SPDX 3.0.1) et produire des SBOM de qualité, reliés aux artefacts réellement livrés.
> - Distinguer SBOM, VEX, provenance, signature, attestation et niveaux SLSA, et savoir ce que chacun prouve, ou ne prouve pas.
> - Exploiter un SBOM en cas de nouvelle CVE : inventaire, priorisation, décision, preuve.
> - Comprendre SLSA v1.2 (Build Track et Source Track) et produire des attestations vérifiables.
> - Mettre en œuvre Sigstore/cosign en keyless et avec clé, avec des politiques de vérification strictes côté consommateur.
> - Rédiger et signer des VEX défendables, et les intégrer à la politique d'admission.

**Durée** : 4 h · **Prérequis** : Module 4 · **TP associé** : TP 5.

## 5.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> **Ce qu'il faut déjà maîtriser** : modules 1 à 4, images/registres, hachage et signatures, format JSON/JSON-LD de base, CI/CD et déploiement Kubernetes. Savoir lire un manifeste et faire un `docker inspect`.
>
> | Terme | Définition précise | Piège / confusion fréquente |
> |---|---|---|
> | **Chaîne d'approvisionnement (supply chain)** | Ensemble des étapes et composants qui produisent un artefact : source, dépendances, build, registre, déploiement | Une image signée peut contenir une dépendance compromise dès l'origine |
> | **SBOM** | Inventaire machine-lisible des composants, versions, licences et relations (SPDX, CycloneDX) | Un SBOM non corrélé à l'artefact déployé n'est pas une preuve ; il n'indique pas l'exploitabilité |
> | **SPDX / CycloneDX** | Deux formats usuels de SBOM | Formats riches mais hétérogènes : normalisez la génération et la conservation |
> | **VEX** | Document décrivant le statut d'une vulnérabilité pour un produit : `not_affected`, `affected`, `fixed`, `under_investigation` | Un VEX est une affirmation justifiée et signée, pas une suppression silencieuse de CVE |
> | **Provenance** | Description vérifiable de l'origine d'un artefact (source, builder, entrées, workflow) | Un champ de métadonnées non signé n'est pas une provenance fiable |
> | **Attestation** | Déclaration signée liant un artefact (souvent par digest) à une propriété ou un processus | Vérifiez le digest, l'identité du signataire et le contenu de l'attestation |
> | **SLSA** | Niveaux de garantie sur l'intégrité du build et la provenance | SLSA ne garantit pas que le code est sûr, seulement comment il a été produit |
> | **in-toto** | Cadre et format d'attestations de chaîne de build | Les étapes doivent être définies et vérifiées de bout en bout |
> | **Sigstore / Cosign** | Signature et vérification d'artefacts OCI, souvent keyless via Fulcio et Rekor | Une signature vérifie l'identité et l'intégrité, pas l'absence de malware |
> | **Fulcio / Rekor** | Autorité de certification éphémère liée à OIDC / journal de transparence | Certificat court : vérifiez l'identité OIDC, l'émetteur et l'époque de signature |
> | **Keyless signing** | Signature avec certificat éphémère issu d'une identité OIDC, preuve publiée dans Rekor | Ne confondez pas « signature présente » et « signée par le bon workflow » |
> | **Digest vs tag** | Le digest identifie le contenu ; le tag est une étiquette mutable | Déployer par tag laisse une fenêtre de substitution |
> | **Registre de confiance** | Registre autorisé, authentifié, avec immutabilité, scan et rétention | Un miroir interne ou un cache non maîtrisé peut réintroduire un artefact |
> | **Admission** | Politique qui vérifie signature, provenance, registre et digest avant exécution | Une vérification faite seulement en CI peut être contournée par un déploiement direct |
> | **Révocation** | Retirer la confiance à un artefact, une identité ou une signature | Sans liste de révocation/rotation, un artefact compromis reste accepté |
> | **Confusion de dépendances** | Un nom interne résolu depuis un registre public | Vérifiez registre, scope, mainteneur et lockfile |
>
> **Analogie de départ** : un colis scellé (digest) accompagné d'une liste de contenu (SBOM), d'un bordereau de fabrication signé (provenance/attestation) et d'un sceau d'identité (signature). Le VEX est la notice « ce défaut ne concerne pas ce modèle, voici pourquoi ». Le registre est le bureau de poste ; l'admission est le contrôle à la porte de l'usine.
>
> **Chaîne de vérification pas à pas** : 1) l'artefact est-il identifié par digest ? 2) le SBOM correspond-il à ce digest ? 3) la provenance cite-t-il le bon dépôt, commit, workflow et builder ? 4) l'attestation est-elle signée par l'identité attendue ? 5) le registre est-il autorisé et le tag immuable ? 6) l'admission vérifie-t-elle tout cela à chaque déploiement ? 7) comment révoque-t-on un artefact compromis ?

La **supply chain** logicielle est l'ensemble des composants et des étapes qui produisent un artefact : code source, dépendances, outils de build, images de base, CI, registre et déploiement. Une **SBOM** (*Software Bill of Materials*) est l'inventaire des composants d'un artefact, avec leurs versions et leurs relations ; elle permet de savoir si une nouvelle vulnérabilité concerne un produit, mais elle ne dit pas si cette vulnérabilité est exploitable dans votre contexte. Le **VEX** documente précisément le statut d'une vulnérabilité (affectée, non affectée, sous analyse) et les justifications.

La **provenance** (SLSA, in-toto) décrit comment un artefact a été construit : dépôt, commit, workflow, builder, entrées et sorties. Une **signature** (Sigstore/cosign) lie un artefact à une identité et à un contenu ; un journal de transparence permet de vérifier la publication. Le **digest** (hash) identifie le contenu exact, contrairement à un tag mutable. La confiance doit être une décision explicite : quels registres sont autorisés, quelles identités peuvent signer, quelles politiques d'admission vérifient signatures et provenance, et comment révoquer un artefact compromis.

Les attaques de chaîne d'approvisionnement exploitent la confiance dans les noms et les canaux : confusion de dépendances, typosquatting, mainteneurs compromis, actions réécrites, images de base piégées. La défense combine curation, épinglage, vérification, isolation des builds, moindre privilège et capacité de réponse. Le module montre comment construire une politique de confiance et l'appliquer jusqu'au déploiement.

## 5.1 Pourquoi la confiance dans la chaîne d'approvisionnement est devenue un sujet de direction

En 2026, la question n'est plus « avons-nous un SBOM ? » mais « pouvons-nous répondre en moins d'une heure à : cette image déployée chez un client contient-elle le composant X, en quelle version, construite par quel pipeline, et cette vulnérabilité l'affecte-t-elle vraiment ? ». Trois évolutions convergent.

D'abord, **les attaques par la chaîne d'approvisionnement sont industrialisées** : SolarWinds (2020), xz-utils (2024), TeamPCP sur Trivy (mars 2026), Mini Shai-Hulud sur TanStack et AntV (mai 2026), AsyncAPI avec une provenance valide et une charge utile IPFS (juillet 2026), LiteLLM 1.107.0 (octobre 2026). Les attaquants ne cherchent plus seulement une faille dans votre code : ils visent le maillon qui produit et distribue ce code.

Ensuite, **le cadre réglementaire impose la traçabilité et la réaction** : le CRA, en vigueur depuis le 10 décembre 2024, avec l'obligation de signalement à partir du 11 septembre 2026 (24 h pour l'alerte précoce, 72 h pour la notification, 14 jours ou 1 mois pour le rapport final) et l'application complète au 11 décembre 2027 ; NIS2 et DORA pour les entités concernées ; et l'**EO 14412** américain qui demande un **CBOM** (inventaire des algorithmes et actifs cryptographiques) au plus tard le **19 mars 2027**. Un inventaire logiciel fiable n'est plus une option.

Enfin, **la provenance est devenue facile à produire, donc facile à surestimer**. GitHub Actions, npm, PyPI, Sigstore et les registres OCI fournissent des attestations en quelques lignes de YAML. Mais une provenance valide atteste seulement qu'un artefact a été construit par un workflow donné avec certaines entrées. Si le workflow exécute du code non fiable, si le cache est empoisonné ou si un jeton de publication est volé, l'attestation est valide et l'artefact malveillant. La maturité consiste à savoir **ce que chaque preuve garantit** et à **vérifier** ce qui compte.

Le modèle de menace comporte trois familles de compromission qu'il faut distinguer quand on conçoit les contrôles. La première est **la dépendance malveillante** : un paquet légitime change de mainteneur ou de version et exécute du code pendant l'installation ou l'import. La deuxième est **la plateforme de build** : un workflow, une action, un cache ou un jeton de publication est détourné, et l'artefact sort du pipeline avec une apparence parfaite. La troisième est **la distribution** : le registre, le CDN ou le tag d'image est altéré après publication. Les contrôles ne se recouvrent pas : le SBOM et la curation aident contre la première, l'isolation et la provenance contre la deuxième, la signature et la vérification par digest contre la troisième. Un programme qui n'achète que des scanners de dépendances laisse ouvert le chemin « build compromis », et un programme qui ne fait que signer laisse ouvert le chemin « dépendance malveillante installée avant signature ».

Le scénario des 60 minutes permet de tester la boucle complète. Une CVE tombe à 9 h ; le responsable d'astreinte ouvre l'inventaire, cherche le composant et obtient la liste des digests concernés avec leurs environnements et propriétaires. Pour chaque digest, il vérifie si l'image est encore déployée, si le composant est chargé à l'exécution et si la fonction vulnérable est atteignable. Il applique alors la politique de SLA : correctif si le service est exposé, atténuation réseau ou configuration sinon, VEX signé avec justification et date de révision si le composant n'est pas dans le chemin d'exécution. À 10 h, il doit pouvoir dire non seulement « voici les 12 images », mais aussi « voici les 3 qui sont réellement exposées, voici le ticket de correctif et voici les 9 décisions documentées ». Ce résultat n'est possible que si l'inventaire est à jour, corrélé aux déploiements et si les SBOM ont été produits à partir des artefacts livrés, pas des dépôts.

### Les quatre questions de la confiance

| Question | Preuve ou outil | Limites |
|---|---|---|
| **De quoi est composé l'artefact ?** | SBOM (CycloneDX, SPDX), AI-BOM, CBOM | Dépend de la qualité du générateur et de l'exhaustivité des couches |
| **Qui l'a produit, à partir de quoi, comment ?** | Provenance SLSA / in-toto, attestations GitHub, `cosign attest` | Ne garantit pas que le code ou le workflow est sain |
| **Qui l'a approuvé ou signé ?** | Signature cosign, certificat Fulcio, clé KMS/HSM | Une signature valide d'une mauvaise identité ne vaut rien |
| **Est-il réellement vulnérable ?** | VEX, analyse d'atteignabilité, priorisation | Une décision fausse crée une fausse assurance |

> **À retenir**
> SBOM ≠ sécurité. Un SBOM sans gestion continue des vulnérabilités, sans signature/vérification et sans décision de risque n'est qu'un fichier JSON de plus. La valeur vient de la boucle : **inventaire → détection → priorisation → décision (VEX) → remédiation → preuve**.

### Carte des artefacts de confiance

| Artefact | Question à laquelle il répond | Exemple | Qui le produit |
|---|---|---|---|
| **SBOM** | De quoi est composé l'artefact ? | Composants + relations, CycloneDX/SPDX | Générateur dans le build ou sur l'image |
| **AI-BOM / CBOM / HBOM** | Quels modèles, algorithmes crypto, composants matériels ? | CycloneDX ML-BOM, CBOM 1.7, HBOM | Build, inventaire crypto, fournisseur |
| **Provenance** | Qui a construit l'artefact, depuis quel commit, avec quel builder ? | Attestation in-toto SLSA | Plateforme de build ou workflow |
| **Signature** | Qui a approuvé ou émis cet artefact ou cette attestation ? | cosign keyless (Fulcio/Rekor), clé KMS | Humain, job de release, plateforme |
| **Attestation** | Une déclaration signée et vérifiable | Provenance, SBOM attesté, VEX, résultat de scan | Build, sécurité, mainteneur |
| **VEX** | Cette vulnérabilité affecte-t-elle réellement ce produit ? | `not_affected`, `affected`, `fixed`, `under_investigation` | Éditeur / équipe produit |
| **SLSA** | Quel niveau de garantie sur la source et le build ? | Build L0-L3, Source L1-L4 | Évalué par la plateforme, vérifiable via attestations |

## 5.2 SBOM : formats, génération, qualité, exploitation

### Formats en 2026

**CycloneDX** (OWASP) est normalisé **ECMA-424**. La version stable **1.7** (octobre 2025) ajoute notamment la transparence cryptographique (CBOM), les citations, les brevets, les contraintes de distribution (TLP) et les composants externes. Une version **2.0** a été annoncée le 5 août 2026 pour une sortie à l'automne 2026, avec ratification Ecma attendue en décembre (modèles de menace, profils de confidentialité, suivi de migration post-quantique par actif crypto, comportement déclaré des agents de code, échelle d'exploitabilité VEX à 8 niveaux). **À la date d'écriture (décembre 2026), 2.0 est encore en cours de finalisation** : construisez sur 1.7 et préparez la migration.

**SPDX** (Linux Foundation) a pour version stable **3.0.1** (décembre 2024) ; une **3.1 RC1** a été publiée en janvier 2026 ; SPDX 3.0 est normalisée ISO/IEC 5962:2026. De nombreux outils (Syft, Trivy, BuildKit) écrivent encore du SPDX 2.3, ce qui est un piège d'interopérabilité. SPDX 3.0 n'est pas rétrocompatible avec 2.3 ; ses profils (logiciel, sécurité, build, IA, données) sont plus riches.

**Recommandation pratique** : choisissez un format principal selon votre écosystème et vos clients. Dans l'UE, le CRA n'impose pas de format nommé : il demande un « format couramment utilisé et lisible par machine, couvrant au moins les dépendances de premier niveau ». Le BSI allemand (TR-03183-2 v2.1.0) accepte CycloneDX ≥ 1.6 ou SPDX ≥ 3.0.1 en JSON/XML. Un contrat client peut être plus strict : vérifiez la version exacte demandée, car les convertisseurs perdent parfois des relations ou des champs.

### Générer un SBOM qui décrit ce qui est livré

```bash
# SBOM d'un système de fichiers / dépôt (CycloneDX JSON)
syft scan dir:. -o cyclonedx-json=sbom.cdx.json

# SBOM d'une image référencée par digest (ce qui est réellement publié)
syft scan "registry:ghcr.io/acme/app@${DIGEST}" -o cyclonedx-json=sbom.cdx.json

# Variante hors ligne : image exportée depuis le démon Docker
docker save ghcr.io/acme/app@${DIGEST} -o image.tar
syft scan docker-archive:image.tar -o cyclonedx-json=sbom.cdx.json

# Scan de vulnérabilités à partir du SBOM (sans re-scanner l'image)
grype "sbom:sbom.cdx.json" -o table

# Trivy peut aussi produire un SBOM et scanner une image
trivy image --format cyclonedx --output sbom.cdx.json "ghcr.io/acme/app@${DIGEST}"
```

Le choix de la source n'est pas anodin. Scanner un répertoire (`dir:.`) permet de détecter rapidement les manifestes, lockfiles et fichiers de configuration, mais rate les paquets installés par l'image de base ou ajoutés par des scripts de build. Scanner l'image par digest (ou l'archive exportée) inspecte les couches et les bases de paquets réellement présentes : c'est la seule vue qui correspond à ce qui sera exécuté chez le client. Les générateurs diffèrent aussi dans leur méthode : Syft interroge les bases de paquets (dpkg, apk, rpm), lit les lockfiles et analyse les binaires avec des catalogues ; Trivy combine des analyses similaires avec sa propre base de vulnérabilités. Un SBOM n'est donc pas une vérité absolue mais une photographie prise avec un outil et une version donnés. Documentez l'outil, sa version et la source scannée dans les métadonnées ; sans cela, deux SBOM du même digest peuvent sembler contradictoires alors qu'ils couvrent des périmètres différents. Vérifiez aussi que le SBOM contient bien l'image de base et les paquets OS, pas seulement votre fichier `requirements.txt`.

Un extrait typique de CycloneDX 1.7 :

```json
{
  "bomFormat": "CycloneDX",
  "specVersion": "1.7",
  "version": 1,
  "metadata": {
    "timestamp": "2026-12-01T10:00:00Z",
    "tools": [{ "name": "syft", "version": "1.x" }],
    "component": {
      "type": "container",
      "name": "ghcr.io/acme/app",
      "version": "sha256:0123456789abcdef"
    }
  },
  "components": [
    {
      "type": "library",
      "bom-ref": "pkg:npm/express@4.21.2",
      "name": "express",
      "version": "4.21.2",
      "purl": "pkg:npm/express@4.21.2",
      "licenses": [{ "license": { "id": "MIT" } }]
    }
  ],
  "dependencies": [
    { "ref": "pkg:npm/express@4.21.2", "dependsOn": ["pkg:npm/body-parser@1.20.3"] }
  ]
}
```

**Règles de qualité** (inspirées des minimums CISA 2026 / NTIA et du guide ENISA d'octobre 2026) :

- **Périmètre** : le SBOM décrit l'artefact **livré** (image, binaire, paquet), pas seulement le dépôt Git. Il inclut les dépendances transitives et les composants ajoutés par l'image de base.
- **Identifiants** : `purl` au minimum, `CPE` quand c'est pertinent, noms et versions exacts, fournisseur.
- **Relations** : graphe de dépendances (qui dépend de qui), pas une liste à plat.
- **Intégrité** : hashes des composants lorsque disponibles, horodatage, outil et version du générateur.
- **Licences** : déclarées et, quand c'est possible, conclues.
- **Signature** : le SBOM est lui-même un artefact à signer ou attester (attestation cosign, attestation GitHub, référent OCI).
- **Stockage et rétention** : conserver les SBOM au moins aussi longtemps que les versions supportées (CRA : période de support définie par le fabricant) ; les stocker dans un dépôt interrogeable avec l'identité de l'artefact.
- **Reproductibilité** : générer le SBOM dans le pipeline, à partir du digest, avec une version d'outil épinglée. Un SBOM généré à la main n'a pas de valeur d'audit.

### Exploiter un SBOM dans la vraie vie

**Scénario** : à 9 h 12, une nouvelle CVE critique est publiée dans une bibliothèque de compression. À 9 h 20, l'équipe sécurité doit savoir quels services sont exposés.

1. **Retrouver** : l'inventaire (Dependency-Track, GUAC, entrepôt interne, SIEM) indexe les SBOM par digest d'image, par environnement et par client. Requête : « toutes les images déployées contenant `pkg:generic/zlib@<version affectée>` ». En ligne de commande, sur un SBOM isolé :

```bash
jq -r '.components[] | select(.name == "zlib") | "\(.name) \(.version) \(.purl // "")"' sbom.cdx.json
# zlib 1.3.1 pkg:apk/alpine/zlib@1.3.1?arch=x86_64&distro=alpine-3.20
```

2. **Prioriser** avec l'exposition réelle : l'artefact est-il déployé ? le composant est-il joignable ? la fonction vulnérable est-elle appelée ? (Module 1 : CVSS + EPSS + KEV + SSVC).
3. **Décider** : corriger, atténuer, ou documenter un VEX `not_affected` avec justification (composant absent du runtime, fonction non appelée, mitigation).
4. **Prouver** : conserver le SBOM, le VEX signé, le ticket et la preuve de remédiation. C'est ce qu'un client ou un régulateur demandera dans le cadre du CRA, de NIS2 ou de DORA.

La requête sur le nom seul ne suffit pas en pratique : le même nom peut désigner des paquets de langages ou de fournisseurs différents, et une vulnérabilité peut concerner une version précise ou une variante compilée. Interrogez par identifiant (`purl` ou `CPE`) et par plage de versions, puis remontez le graphe `dependencies` pour identifier le chemin qui amène le composant dans l'image. Un SBOM à plat sans relations empêche cette analyse et donne l'illusion de l'exhaustivité. Autre limite : un composant peut être statiquement lié, généré ou copié dans l'image sans apparaître comme paquet ; les analyses de binaires et les inventaires fournis par l'éditeur complètent alors le SBOM. Enfin, conservez l'historique des SBOM par digest : lorsqu'une nouvelle CVE sort, vous devez pouvoir dire non seulement si l'image actuelle est affectée, mais aussi quelles versions ont été livrées dans le passé et à quels clients, car la question réglementaire porte souvent sur la période d'exposition, pas seulement sur l'état du jour.

Pour cela, il faut **relier le SBOM au déploiement**. Un SBOM stocké dans un bucket sans table de correspondance digest → environnement est inutilisable en incident. Les solutions matures ingèrent les SBOM au moment de la publication et les recoupent avec l'inventaire d'exécution (images réellement tirées, clusters, VM, dépôts de paquets).

> **Piège**
> Stocker des SBOM sans les relier aux artefacts déployés crée un cimetière de fichiers. Le minimum viable est : identifiant de l'image par digest, SBOM signé attaché dans le registre, indexation dans un outil qui surveille les nouvelles vulnérabilités et alerte les propriétaires.

### CBOM : le SBOM de la cryptographie

L'EO 14412 demande, au plus tard le **19 mars 2027**, une visibilité sur les algorithmes et actifs cryptographiques (CBOM). CycloneDX 1.7 supporte un modèle de composants cryptographiques (algorithmes, clés, certificats, protocoles, bibliothèques). En pratique :

- Inventoriez d'abord les usages **à fort impact** : terminaisons TLS, signatures de code, autorités de certification internes, gestion de clés, données chiffrées au repos, protocoles de machine.
- Reliez chaque actif à un propriétaire, une version, un algorithme et une **date de fin de support** (RSA/ECC vs post-quantique : NIST IR 8547 prévoit la dépréciation des algorithmes vulnérables au quantique en 2030 et l'interdiction en 2035 ; CNSA 2.0 et les calendriers ANSSI/NCSC sont plus agressifs).
- Automatisez la collecte quand c'est possible (scan TLS, inventaire de certificats, analyse de dépendances crypto) et **ne bloquez pas** sur un inventaire parfait : un CBOM partiel mais à jour vaut mieux qu'un projet reporté.

## 5.3 VEX : parler le langage de l'exploitabilité

VEX (*Vulnerability Exploitability eXchange*) documente le statut d'une vulnérabilité pour un produit donné. Les statuts usuels (OpenVEX, CycloneDX VEX, CSAF VEX) sont `not_affected`, `affected`, `fixed`, `under_investigation`. Les justifications `not_affected` normalisées incluent : composant absent, code vulnérable non présent, configuration non exploitable, fonction vulnérable non appelée, etc. (selon le profil choisi).

```json
{
  "@context": "https://openvex.dev/ns/v0.2.0",
  "@id": "https://acme.example/vex/2026/001",
  "author": "Acme PSIRT",
  "timestamp": "2026-12-01T10:00:00Z",
  "version": 1,
  "statements": [
    {
      "vulnerability": { "name": "CVE-2026-00000" },
      "products": [
        { "@id": "pkg:oci/app@sha256:0123456789abcdef?repository_url=ghcr.io/acme/app" }
      ],
      "status": "not_affected",
      "justification": "vulnerable_code_not_in_execute_path",
      "impact_statement": "La fonction vulnérable (parser legacy) n'est pas compilée dans l'image distroless ; vérifié par analyse d'atteignabilité le 2026-11-28."
    }
  ]
}
```

Un VEX utile est **spécifique à un produit et à une version**. « Notre logiciel n'est pas affecté » sans identifiant de produit, sans digest et sans date n'est pas exploitable par un client ni par un scanner. La décision doit être prise par une personne ou une équipe qui connaît le produit, à partir d'une analyse reproductible : l'outil d'atteignabilité indique que le symbole vulnérable n'est pas référencé dans le binaire, ou l'image distroless démontre que le parseur concerné n'est pas présent. Si l'analyse est incertaine, choisissez `under_investigation` plutôt qu'un `not_affected` optimiste : un statut d'enquête est honnête et temporaire, une fausse négation crée une dette de sécurité et de conformité. Le VEX doit aussi indiquer ce qui invaliderait la décision (nouvelle version, changement de configuration, nouvelle preuve d'exploitation) et être réexaminé à chaque release. Dans un flux outillé, le VEX signé est attaché au digest comme une attestation, ce qui permet au consommateur de vérifier à la fois la décision et l'identité de celui qui l'a prise. Un scanner qui ingère un VEX non signé ou trouvé à côté du SBOM dans un répertoire partagé peut être manipulé pour masquer une vulnérabilité réelle.

**Bonnes pratiques VEX** :

- Un VEX est une **déclaration de responsabilité** : il doit être signé (attestation cosign, signature OpenVEX) et traçable jusqu'à l'analyse qui le fonde.
- Ne déclarez `not_affected` que sur la base d'une preuve : analyse d'atteignabilité, configuration, absence du composant, test reproductible. Les scanners peuvent générer des VEX automatiques pour les faux positifs, mais leur sortie doit être revue avant diffusion.
- Liez le VEX au **digest** de l'artefact et à la version du produit ; un correctif ou un changement de configuration invalide l'analyse.
- En interne, le VEX sert surtout à **réduire le bruit** et à concentrer les SLA sur ce qui est réellement exploitable. Certains scanners l'ingèrent pour filtrer les résultats (par exemple `trivy image --vex vex.json ...`), ce qui n'est acceptable que si le VEX est signé et produit par une source de confiance.
- En externe (clients, CRA, DORA), le VEX démontre une gestion mature des vulnérabilités. Attention : un VEX `not_affected` ne protège pas juridiquement si l'analyse est fausse. Documentez la méthode, la date, l'auteur et la portée.

**Cycle de vie d'un VEX** : créer à la publication d'une CVE ou lors du scan ; réviser quand la configuration, le code ou la version change ; invalider au plus tard à la prochaine release ; archiver avec le SBOM. Un VEX qui n'est jamais révisé est un risque, pas une preuve.

## 5.4 SLSA v1.2 : ce que garantissent les niveaux

SLSA (*Supply-chain Levels for Software Artifacts*) est un référentiel de garanties sur la **source** et le **build**. La version **v1.2** (novembre 2025) est courante ; elle est rétrocompatible avec v1.1 et introduit le **Source Track** aux côtés du **Build Track**. Les travaux continuent sur un *Build Environment Track* et un *Dependency Track*, non encore intégrés à la spécification.

### Build Track (L0-L3)

| Niveau | Exigence | Ce que cela protège | Ce que cela ne protège pas |
|---|---|---|---|
| **Build L0** | Aucune garantie | — | Tout |
| **L1** | La provenance existe et décrit le build | Documentation, traçabilité | Falsification de la provenance, code malveillant |
| **L2** | Provenance **signée** par une plateforme de build hébergée | Altération de la provenance **après** le build | Compromission du build lui-même, code de fork exécuté dans le workflow |
| **L3** | Plateforme de build **durcie**, isolation forte entre builds, clé de signature inaccessible aux étapes de build | Altération **pendant** le build, insider, autres tenants, vol de la clé de provenance | Code source malveillant, dépendance compromise exécutée pendant le build, workflow autorisant du code de fork |

### Source Track (L1-L4)

| Niveau | Exigence | Effet |
|---|---|---|
| **Source L1** | Système de contrôle de version moderne | Révisions discrètes et identifiables |
| **Source L2** | Historique préservé, immuable, attestations de provenance de source | Traçabilité de qui a changé quoi, contrôles d'accès de base |
| **Source L3** | Contrôles techniques de l'organisation **appliqués en continu** sur les références protégées | Preuve vérifiable des contrôles (revue, tests, protection de branches) sur chaque révision |
| **Source L4** | **Revue à deux personnes** sur les branches protégées | Résistance accrue aux changements unilatéraux (insider, compte compromis) |

**Lecture pratique** :

- GitHub artifact attestations, sans configuration supplémentaire, correspondent à **SLSA Build L2** (provenance signée par la plateforme). Un reusable workflow centralisé et isolé permet d'atteindre **Build L3** selon GitHub.
- Atteindre Source L4 exige une vraie gouvernance : branches protégées, revue par deux personnes distinctes, continuité des contrôles, historique non réécrit, tags protégés. C'est un objectif de maturité, pas un interrupteur.
- SLSA n'est pas une certification de sécurité du code : il répond à « puis-je faire confiance à l'origine et à l'intégrité de cet artefact ? ».

### Anatomie d'une attestation in-toto

Une attestation de provenance est un document signé qui relie un **sujet** (l'artefact, par digest) à un **prédicat** (les faits du build) dans une enveloppe DSSE (signature détachée). Forme simplifiée :

```json
{
  "_type": "https://in-toto.io/Statement/v1",
  "subject": [{ "name": "ghcr.io/acme/app", "digest": { "sha256": "0123...cdef" } }],
  "predicateType": "https://slsa.dev/provenance/v1",
  "predicate": {
    "buildDefinition": {
      "buildType": "https://slsa-framework.github.io/github-actions-buildtypes/workflow/v1",
      "externalParameters": { "workflow": { "ref": "refs/tags/v1.4.2", "repository": "https://github.com/acme/app" } }
    },
    "runDetails": {
      "builder": { "id": "https://github.com/actions/runner/github-hosted" },
      "metadata": { "invocationId": "https://github.com/acme/app/actions/runs/123456" }
    }
  }
}
```

Le consommateur ne se contente pas de lire ce JSON : il vérifie la signature, l'identité du signataire, le sujet (digest) et les champs de politique (`buildType`, dépôt, branche/tag, builder). `gh attestation verify` et `cosign verify-attestation` font ce travail ; une vérification maison doit contrôler au minimum la signature, le sujet et les paramètres du build.

Le format DSSE (Dead Simple Signing Envelope) explique pourquoi l'attestation n'est pas simplement un JSON signé : le payload est encodé et la signature porte sur le type de payload et sa représentation canonique, ce qui évite les attaques de re-sérialisation. Pour un vérificateur, trois questions sont indépendantes. La signature est-elle valide et émise par une clé attendue ? Le sujet correspond-il au digest réellement déployé ? Les faits du prédicat correspondent-ils à la politique (dépôt, branche, builder) ? Une réponse positive aux trois ne dit rien de la propreté du code exécuté pendant le build ; elle dit que ce builder a produit cet artefact à partir de ces entrées déclarées. C'est pourquoi SLSA L2, que GitHub fournit souvent par défaut, protège contre la modification de la provenance après le build mais pas contre un workflow compromise ni contre une dépendance malveillante. L3 ajoute l'isolation et la protection de la clé de signature pendant le build ; il reste nécessaire de contrôler le contenu (SBOM, scan, revue, tests) et les entrées autorisées (code de PR, cache, images de base). En pratique, exigez dans la politique du consommateur le dépôt et le workflow exacts, et non le simple fait qu'une attestation existe.

> **Piège : provenance et build sain**
> TanStack (mai 2026), AsyncAPI (juillet 2026) et LiteLLM (octobre 2026) ont montré que des paquets publiés avec une provenance **valide** peuvent contenir du code malveillant : le workflow de release lui-même a été détourné (PR privilégiée, cache empoisonné, jeton d'un mainteneur, dépôt factice), ou la charge utile est téléchargée à l'exécution (IPFS). SLSA L2 prouve la signature de la provenance, pas la propreté du build. Pour s'en rapprocher, il faut l'isolation L3, des workflows verrouillés, l'absence de code non fiable dans le contexte de release, et la vérification par le consommateur.

## 5.5 Signer et vérifier avec Sigstore

**Sigstore** fournit une infrastructure de signature sans gestion de clés de longue durée. Le client génère une paire de clés éphémère, s'authentifie auprès d'un fournisseur OIDC, obtient un certificat X.509 de courte durée lié à son identité via **Fulcio**, signe l'artefact, enregistre la signature dans un journal de transparence (**Rekor**) et peut horodater via une autorité de timestamp. Le *trust root* est distribué via TUF. Pour un usage privé, une instance Sigstore privée ou une signature avec clé gérée dans KMS/HSM reste possible.

**Déroulé keyless dans un workflow** : le job demande `id-token: write` ; GitHub émet un jeton OIDC ; cosign échange ce jeton contre un certificat Fulcio dont l'identité est `https://github.com/<owner>/<repo>/.github/workflows/<fichier>@<ref>` ; cosign signe le digest de l'image ; la signature et le certificat sont publiés dans le registre et dans Rekor. Le vérificateur n'a besoin que de l'identité attendue, de l'émetteur et du trust root Sigstore public.

Deux mécanismes rendent cette confiance possible sans clé longue durée. Fulcio délivre un certificat de quelques minutes lié à l'identité OIDC, et Rekor enregistre une entrée d'horodatage dans un journal de transparence. Sans Rekor, une signature keyless ne pourrait pas être vérifiée après l'expiration du certificat, car la clé publique et la preuve de validité au moment de la signature auraient disparu. Le vérificateur vérifie donc la signature, la chaîne de certification jusqu'au trust root Sigstore, l'identité dans le certificat et l'enchaînement avec une entrée de transparence. En pratique, les erreurs les plus fréquentes sont : une identité qui ne correspond pas au workflow (renommage du fichier, branche différente, tag au lieu de commit), un émetteur OIDC choisi trop largement, ou une vérification qui accepte n'importe quel certificat émis par le Sigstore public. En entreprise, si vous utilisez une instance Sigstore privée ou une clé KMS, la distribution du trust root et la rotation de la clé deviennent vos responsabilités : documentez qui peut signer et où la clé est conservée. Notez enfin que la signature d'une image dans un registre OCI est stockée comme un artefact associé (tag de signature ou référent selon la version de l'outil) ; un consommateur qui ne récupère que le manifeste de l'image sans vérifier ces artefacts associés passe à côté du contrôle.

```bash
# Signature keyless d'une image par digest (dans un job avec id-token: write)
cosign sign --yes "ghcr.io/acme/app@${DIGEST}"

# Signature avec clé gérée (KMS/HSM) ou clé locale pour un TP hors ligne
cosign sign --yes --key awskms:///arn:aws:kms:eu-west-1:123456789012:key/... "ghcr.io/acme/app@${DIGEST}"

# Vérification stricte : identité du workflow + émetteur OIDC, pas de ".*"
cosign verify "ghcr.io/acme/app@${DIGEST}" \
  --certificate-oidc-issuer "https://token.actions.githubusercontent.com" \
  --certificate-identity-regexp '^https://github\.com/acme/app/\.github/workflows/release\.ya?ml@refs/tags/v.+$'

# Attacher un SBOM comme attestation in-toto
cosign attest --yes --predicate sbom.cdx.json --type cyclonedx "ghcr.io/acme/app@${DIGEST}"

# Vérifier l'attestation (et récupérer le SBOM)
cosign verify-attestation "ghcr.io/acme/app@${DIGEST}" \
  --type cyclonedx \
  --certificate-oidc-issuer "https://token.actions.githubusercontent.com" \
  --certificate-identity-regexp '^https://github\.com/acme/app/\.github/workflows/release\.ya?ml@refs/tags/v.+$'

# Attestation GitHub : vérification côté consommateur
gh attestation verify oci://ghcr.io/acme/app@${DIGEST} --repo acme/app
```

**Politique de vérification : les cinq contrôles** :

1. **Identité** : le certificat ou la clé correspond à une identité attendue (workflow, dépôt, branche/tag, environnement), via une expression précise et l'émetteur OIDC correct.
2. **Artefact** : la vérification porte sur le **digest**, pas sur un tag mobile.
3. **Provenance** : le builder, le dépôt source et la référence correspondent à ce qui est autorisé ; pas seulement « une signature existe ».
4. **Contenu** : le SBOM est présent, la politique de vulnérabilités est respectée, le VEX éventuel est valide.
5. **Application** : la vérification est **imposée** au déploiement (admission Kubernetes, politique de registre, contrôle avant `docker pull`/`helm install`), pas seulement affichée dans un tableau de bord.

> **Piège**
> Vérifier uniquement `cosign verify` sans `--certificate-identity` ni `--certificate-oidc-issuer` revient à accepter la signature de n'importe quelle identité Sigstore publique. De même, `--certificate-identity-regexp '.*'` annule la garantie d'identité. Écrivez la politique comme un test et faites-la relire.

**Vérification à l'admission** : dans Kubernetes, un contrôleur d'admission (Kyverno, Sigstore policy-controller, Gatekeeper) doit vérifier, pour chaque image, que le digest est signé par l'identité attendue, que l'attestation de provenance référence le bon dépôt et le bon workflow, et que le SBOM/scan ne contient pas de vulnérabilité critique non couverte par un VEX signé. Le Module 6 donne un exemple de politique Kyverno.

**Intégrité des mises à jour** : au-delà des artefacts, pensez **TUF** (The Update Framework) pour la distribution des mises à jour (résistance à la substitution de clés et au rollback), et aux mécanismes de mise à jour sécurisée de vos agents, opérateurs Kubernetes et images système.

## 5.6 TP 5 : De l'image au consommateur qui vérifie

**Objectif** : produire une chaîne complète SBOM → signature → attestation → vérification → décision, et constater l'échec d'une vérification en cas de substitution.

**Prérequis** : Docker, un registre local (`registry:2` sur `localhost:5000`), `syft`, `grype`, `cosign`, `jq`, `crane` (optionnel). Aucune connexion à un registre public n'est nécessaire ; le keyless est traité en variante.

### Étape 1 : Construire et pousser une image (15 min)

```bash
mkdir -p tp5 && cd tp5
cat > Dockerfile <<'EOF'
FROM alpine:3.20
RUN apk add --no-cache curl
EOF

docker run -d -p 5000:5000 --name registry registry:2
docker build -t localhost:5000/app:v1 .
DIGEST=$(docker push localhost:5000/app:v1 | awk '/digest:/ {print $3}')
echo "$DIGEST" | tee digest.txt
# sha256:... (64 caractères hexadécimaux)
```

### Étape 2 : SBOM et scan à partir du SBOM (20 min)

```bash
docker save localhost:5000/app:v1 -o image.tar
syft scan docker-archive:image.tar -o cyclonedx-json=sbom.cdx.json

jq -r '.specVersion, (.components | length)' sbom.cdx.json
# 1.7
# 12   (le nombre dépend de l'image et de la date)

jq -r '.components[] | select(.name == "musl" or .name == "curl") | "\(.name) \(.version) \(.purl)"' sbom.cdx.json
# musl 1.2.5 pkg:apk/alpine/musl@1.2.5?arch=x86_64&distro=alpine-3.20
# curl 8.12.1 pkg:apk/alpine/curl@8.12.1?arch=x86_64&distro=alpine-3.20

grype "sbom:sbom.cdx.json" -o table
```

**Résultat attendu** : Grype affiche le tableau des vulnérabilités (colonnes NAME, INSTALLED, FIXED-IN, TYPE, VULNERABILITY, SEVERITY). Les nombres varient avec la date de la base ; l'important est de vérifier que le SBOM contient bien les paquets OS de l'image, pas seulement le `Dockerfile`. Si Grype ne remonte rien, vérifiez que la base a bien été téléchargée et que le SBOM n'est pas vide.

### Étape 3 : Signer et attester par digest (20 min)

Pour un TP hors ligne, générez une paire de clés de test. En production, utilisez une clé KMS/HSM ou le keyless.

```bash
# Clé de test (mot de passe vide pour le TP ; jamais en production)
COSIGN_PASSWORD="" cosign generate-key-pair

cosign sign --yes --key cosign.key --tlog-upload=false \
  --allow-insecure-registry "localhost:5000/app@${DIGEST}"

cosign verify --key cosign.pub --allow-insecure-registry \
  "localhost:5000/app@${DIGEST}" | jq .

cosign attest --yes --key cosign.key --tlog-upload=false \
  --allow-insecure-registry \
  --predicate sbom.cdx.json --type cyclonedx "localhost:5000/app@${DIGEST}"

cosign verify-attestation --key cosign.pub --allow-insecure-registry \
  --type cyclonedx "localhost:5000/app@${DIGEST}" | jq .
```

**Résultat attendu** : `verify` retourne un JSON avec `critical.identity.docker-reference` et `optional` (signature, digest) ; `verify-attestation` retourne un payload encodé en base64 contenant le SBOM. Décodez-le pour vérifier le contenu :

```bash
cosign verify-attestation --key cosign.pub --allow-insecure-registry \
  --type cyclonedx "localhost:5000/app@${DIGEST}" \
  | jq -r '.payload' | base64 -d | jq '.predicate.components | length'
```

**Variante keyless (sur GHCR avec un dépôt de test)** : poussez l'image, exécutez `cosign sign --yes "ghcr.io/<owner>/<repo>@${DIGEST}"` depuis un workflow avec `id-token: write`, puis vérifiez avec `--certificate-identity-regexp` et `--certificate-oidc-issuer`. C'est ce contrôle d'identité qui n'existe pas avec une clé locale : avec une clé, la confiance vient de la distribution de la clé publique.

### Étape 4 : Rédiger, signer et tester un VEX (20 min)

Choisissez une vulnérabilité remontée par Grype qui n'affecte pas réellement l'exécution (par exemple un binaire absent de l'image ou une fonction jamais appelée), ou simulez une CVE fictive pour l'exercice. Rédigez `vex.json` :

```json
{
  "@context": "https://openvex.dev/ns/v0.2.0",
  "@id": "https://acme.example/vex/tp5/001",
  "author": "TP5",
  "timestamp": "2026-12-01T10:00:00Z",
  "version": 1,
  "statements": [
    {
      "vulnerability": { "name": "CVE-2026-00000" },
      "products": [
        { "@id": "pkg:oci/app@sha256:0123456789abcdef?repository_url=localhost:5000/app" }
      ],
      "status": "not_affected",
      "justification": "vulnerable_code_not_in_execute_path",
      "impact_statement": "Composant présent uniquement dans une couche de build non livrée ; vérifié par inspection de l'image."
    }
  ]
}
```

Remplacez le digest par le vôtre, signez le VEX et vérifiez l'attestation :

```bash
cosign attest --yes --key cosign.key --tlog-upload=false \
  --allow-insecure-registry \
  --predicate vex.json --type openvex "localhost:5000/app@${DIGEST}"

cosign verify-attestation --key cosign.pub --allow-insecure-registry \
  --type openvex "localhost:5000/app@${DIGEST}" | jq .
```

Si votre version de cosign ne reconnaît pas `--type openvex`, utilisez le type personnalisé `--type https://openvex.dev/ns/v0.2.0` à l'attestation et à la vérification. Vérifiez aussi que le VEX est **lié au digest** : modifiez le digest dans le VEX et constatez que la politique ne doit plus l'appliquer.

### Étape 5 : Test négatif : tag mobile contre digest (20 min)

```bash
# Reconstruire une image différente et écraser le tag v1
cat > Dockerfile <<'EOF'
FROM alpine:3.20
RUN apk add --no-cache curl bash
EOF
docker build -t localhost:5000/app:v1 .
NEW_DIGEST=$(docker push localhost:5000/app:v1 | awk '/digest:/ {print $3}')
echo "ancien=$DIGEST nouveau=$NEW_DIGEST"

# Vérification par tag : le tag pointe maintenant vers un digest non signé
cosign verify --key cosign.pub --allow-insecure-registry localhost:5000/app:v1; echo "exit=$?"

# Vérification par digest : l'ancien artefact reste vérifiable
cosign verify --key cosign.pub --allow-insecure-registry "localhost:5000/app@${DIGEST}" >/dev/null && echo "ancien digest OK"
```

**Résultat attendu** : `cosign verify` sur le tag échoue (code de sortie non nul, « no matching signatures ») car le nouveau digest n'a pas de signature ; la vérification de l'ancien digest réussit. C'est la démonstration que **le tag est mobile et que le digest est l'identité**. Un déploiement qui référence `app:v1` aurait accepté l'image substituée.

### Étape 6 : Politique de vérification et conclusion (20 min)

Rédigez une politique testable, par exemple sous forme de tableau puis de YAML Kyverno (le Module 6 la met en œuvre) :

| Contrôle | Règle | Résultat attendu |
|---|---|---|
| Signature | Image signée par `cosign.pub` (ou identité keyless du workflow de release) | Refus si non signée |
| Sujet | Vérification sur le digest | Refus si tag mobile |
| Provenance | Attestation de type `https://slsa.dev/provenance/v1` avec dépôt et workflow attendus | Refus si mauvais dépôt/workflow |
| SBOM | Attestation CycloneDX présente | Avertissement ou refus selon criticité |
| Vulnérabilités | Aucune CVE critique KEV non couverte par un VEX signé | Refus ou alerte selon politique |

Puis répondez : « Une nouvelle CVE critique est publiée. En combien de temps pouvez-vous lister les images concernées ? Quelles commandes utilisez-vous ? Qui décide du VEX ? Où est-il stocké ? » Documentez la boucle complète dans un fichier `SUPPLY-CHAIN.md`.

### Étape 7 : Aller plus loin : admission Kubernetes (optionnel, 20 min)

Avec un cluster `kind`, installez Kyverno et une politique qui vérifie la signature de l'image par clé publique. Le cluster doit pouvoir tirer l'image depuis le registre local (attention à la résolution réseau `localhost:5000` depuis les nœuds). Une politique typique :

```yaml
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: verify-image-signature
spec:
  validationFailureAction: Enforce
  rules:
    - name: verify-cosign
      match:
        any:
          - resources:
              kinds: ["Pod"]
      verifyImages:
        - imageReferences: ["localhost:5000/app:*"]
          attestors:
            - entries:
                - keys:
                    publicKeys: |-
                      -----BEGIN PUBLIC KEY-----
                      <cosign.pub>
                      -----END PUBLIC KEY-----
```

Testez : un pod avec l'image signée passe, un pod avec l'image non signée est refusé. En production, préférez l'identité keyless et la vérification d'attestations plutôt qu'une clé publique statique.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| `cosign sign` échoue sur `localhost:5000` | Registre HTTP non TLS | Ajouter `--allow-insecure-registry` (uniquement en TP) |
| `cosign verify` ne trouve aucune signature | Vérification par tag après substitution, ou mauvais digest | Utiliser le digest exact et vérifier que la signature a été poussée |
| `verify-attestation` ne retourne rien | Type de prédicat incorrect ou attestation non poussée | Vérifier `--type cyclonedx`/`openvex`, consulter le registre (`crane config`/`cosign tree`) |
| Syft ne voit pas les paquets OS | Image exportée ou source mal ciblée | Utiliser `docker-archive:image.tar` ou `registry:<digest>` et vérifier `jq '.components | length'` |
| Grype échoue avec `--fail-on high` | Vulnérabilités trouvées | C'est le comportement attendu ; corriger, accepter ou documenter un VEX |
| La politique Kyverno refuse tout | Clé publique mal collée ou digest non résolu | Vérifier les indentations YAML, la clé PEM et les logs du contrôleur |

**Critères de réussite** : signature sur digest uniquement ; vérification avec identité et émetteur explicites (ou clé publique pour le TP local) ; SBOM et VEX attachés et signés ; test négatif concluant ; politique écrite et testable ; procédure de recherche d'impact en cas de CVE.

## 5.7 Vérifiez votre compréhension

1. Quelles sont les différences entre SBOM, provenance, signature, attestation et VEX ?
2. Pourquoi un SBOM d'image est-il plus utile qu'un SBOM de dépôt pour répondre à une alerte CVE ?
3. Que signifie `not_affected` dans un VEX, et quelles preuves faut-il pour l'utiliser ?
4. Quelle est la différence entre SLSA Build L2 et Build L3 ? Que ne garantit pas L3 ?
5. Pourquoi une attestation de provenance valide peut-elle accompagner un paquet malveillant ? Donnez deux mécanismes.
6. Pourquoi `cosign verify` sans contrainte d'identité est-il dangereux ? Quelle est la bonne pratique ?
7. Pourquoi vérifier une image par tag est-il insuffisant, et que doit-on utiliser à la place ?
8. Que demande l'EO 14412 sur le CBOM, et pourquoi un inventaire crypto partiel mais vivant vaut-il mieux qu'un projet parfait ?

**Éléments de réponse**

1. Le SBOM décrit la composition :
    - La provenance décrit l'origine et le processus de construction
    - La signature prouve l'émission/approbation par une identité
    - L'attestation est une déclaration signée qui peut contenir provenance, SBOM, VEX ou scan
    - Le VEX exprime le statut d'exploitabilité d'une vulnérabilité pour un produit.

2. Parce que l'image livrée contient les paquets OS, les dépendances installées, les fichiers ajoutés par les couches et l'image de base, alors qu'un SBOM de dépôt ne voit que les manifestes et peut rater des composants réellement exposés.

3. Que la vulnérabilité n'affecte pas le produit.
    - Preuves : composant absent, code vulnérable non compilé, fonction non appelée (atteignabilité), configuration non exploitable, test reproductible
    - Il faut lier le VEX au digest, documenter la méthode et le maintenir.

4. L2 : provenance signée par une plateforme hébergée, protège contre l'altération après le build.
    - L3 : plateforme durcie, isolation entre builds, clé de signature inaccessible au build.
    - L3 ne garantit pas que le code source est sain, que les dépendances sont propres, ni que le workflow n'exécute pas du code non fiable.

5. Parce que l'attestation prouve le processus, pas la propreté du code.
    - Mécanismes : exécution de code de PR dans un workflow privilégié (pwn request), cache empoisonné
    - Aussi jeton volé, dépendance malveillante, charge utile téléchargée à l'exécution (IPFS).

6. Parce que n'importe quelle identité Sigstore publique pourrait signer une image et être acceptée.
    - Il faut fixer `--certificate-identity` (ou une regex précise) et `--certificate-oidc-issuer`, ou vérifier une clé publique explicitement approuvée.

7. Parce qu'un tag est mutable : il peut pointer vers un autre digest, non signé.
    - On vérifie et déploie par digest (`image@sha256:...`), ce qui lie la vérification et l'exécution au même artefact.

8. L'EO 14412 demande une visibilité sur les algorithmes et actifs cryptographiques (CBOM) pour mars 2027.
    - Un inventaire partiel mais à jour permet déjà de prioriser la migration post-quantique et de détecter les usages non conformes
    - Attendre l'exhaustivité repousse la réduction du risque et laisse des actifs inconnus.


> **À retenir**
> - **SBOM = inventaire** ; **VEX = décision d'exploitabilité** ; **provenance = origine et processus** ; **signature = authenticité** ; **SLSA = niveau de garantie vérifiable**.
> - Signez et vérifiez **par digest**, avec une politique d'identité stricte, et **imposez la vérification** à l'admission.
> - Une provenance valide ne prouve pas un build sain : la sécurité du workflow et l'isolation du build restent la priorité.
<!-- DETAIL:FIN -->
