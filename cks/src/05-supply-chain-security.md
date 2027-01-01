# Module 5 : Sécurité de la chaîne d'approvisionnement

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir**
>
> Le module 5 transforme une chaîne de confiance aveugle en chaîne vérifiable : image minimale et non root, dépendances verrouillées, build sans secrets, image identifiée par digest, SBOM et provenance rattachées à ce digest, signature keyless vérifiée par identité et émetteur, registre à tags immuables, et admission qui refuse ce qui n'est pas prouvé. Une signature ne prouve pas l'innocuité ; elle prouve l'origine, à condition de vérifier qui a signé.

## 3. La construction mentale

![Carte du chapitre : Module 5 : Sécurité de la chaîne d'approvisionnement](assets/parcours/05-supply-chain-security.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **5.1 Le modèle de menace : une confiance transitive**
- **5.2 Images minimales et build reproductible**
- **5.3 SBOM, provenance et signatures**
- **5.4 Admission, registre de confiance et analyse statique**

## 4. Le mécanisme réel

<!-- CONCEPT:supply-chain-sbom -->

### 5.1 Le modèle de menace : une confiance transitive

La **chaîne logistique logicielle** (supply chain) couvre tout ce qui entre dans le cluster : code source, dépendances, images de base, binaires, outils de build, registre et pipeline. Le problème central est la **confiance transitive** : le cluster fait confiance à l'image parce qu'elle vient du registre, le registre fait confiance au pipeline parce qu'il détient les identifiants, le pipeline fait confiance au dépôt et aux dépendances. Si un maillon est compromis, l'attaquant n'a pas besoin d'exploiter une faille dans le cluster : il fabrique un artefact qui ressemble à une mise à jour légitime et le déploiement l'accepte. Les attaques SolarWinds, xz ou les actions tierces de CI compromises ne ressemblent pas à des intrusions ; elles ressemblent à des livraisons normales.

Chaque maillon a ses menaces et ses contrôles. Le tableau suivant sert de grille de lecture :

| Maillon | Menace typique | Contrôle |
|---|---|---|
| Code et dépendances | Dépendance malveillante, typosquatting, secret committé | Revue, lockfiles, analyse SCA, signatures de paquets |
| Build | Runner compromis, cache empoisonné, action tierce non épinglée | Runner isolé et éphémère, permissions minimales, provenance |
| Image | Base vulnérable, binaire ajouté, tag mutable | Image minimale, digest, scan, signature |
| Registre | Push anonyme, écrasement de tag, image remplacée | Authentification, immutabilité des tags, scan, signature |
| Déploiement | Manifeste modifié, image non signée, `:latest` | GitOps relu, admission avec vérification, digest |
| Runtime | Charge compromise, latéralisation | PSS, NetworkPolicy, Falco, immutabilité |

Le **digest** est l'identité immuable d'une image : une empreinte SHA-256 du contenu (`sha256:...`). Un tag comme `v1.2` ou `latest` est un pointeur mutable : le registre peut le faire pointer vers une autre image entre le scan et le déploiement. Un attaquant qui obtient un droit de push, ou qui compromet un miroir, réécrit le tag et livre son image sous un nom familier. Épingler par digest ne suffit pas si le registre lui-même est compromis, mais cela ferme la porte de la substitution silencieuse et rend la vérification de signature significative. La première question d'un modèle de menace est donc : qui peut écrire dans le registre, modifier le pipeline, créer un tag ou changer une politique d'admission ?

Les menaces internes et les erreurs de configuration sont aussi fréquentes que les attaques externes. Un développeur qui pousse un Secret dans une branche, un pipeline qui utilise un jeton CI avec des droits `write-all`, un registre qui autorise l'écrasement des tags, un webhook d'admission qui échoue en mode ouvert, une image de base non mise à jour pendant six mois : chacun crée un chemin d'exploitation. La sécurité de la chaîne ne s'arrête pas à la frontière du cluster ; elle inclut les accès légitimes, la séparation des rôles, les environnements protégés et la revue des changements de pipeline. Une signature prouve qui a signé, pas que le build était sain : si le pipeline est compromis, l'artefact sera signé et malveillant. La défense consiste à rendre la chaîne **vérifiable** de bout en bout, pas à empiler des badges.

### 5.2 Images minimales et build reproductible

Une image conteneur est une pile de couches. Une couche de base vulnérable ou un outil de build compromis contamine tout ce qui en dérive. La première défense est de **réduire la surface** : image finale minimale ou **distroless**, sans shell ni gestionnaire de paquets ni compilateur, utilisateur non root, aucun Secret dans les couches, fichiers inutiles supprimés. Une image Debian complète embarque parfois des centaines de paquets et des milliers de fichiers ; une image distroless Go peut se limiter à un binaire et aux certificats, avec un écart de taille d'un facteur dix à trente (par exemple 900 Mo contre 25 Mo). Le nombre de CVE connues suit souvent la même pente : moins de composants, moins de bibliothèques à scanner et à corriger.

La réduction n'est pas une garantie d'innocuité. Une image minimale peut contenir un binaire setuid oublié, un shell conservé par erreur ou une porte dérobée ajoutée lors du build ; vérifiez le contenu réel avec `docker history`, `syft` ou `dive` plutôt que de vous fier au nom de la distribution. Un autre compromis est le débogage : sans shell, `kubectl exec -it pod -- sh` échoue. Il faut alors utiliser un conteneur éphémère (`kubectl debug`) ou une image de debug séparée qui ne doit jamais être déployée en production. Prévoyez cette procédure avant l'incident, pas pendant.

Un build sain est multi-étapes : l'image de compilation contient les outils, l'image finale ne reçoit que le binaire et les fichiers d'exécution. Les dépendances sont verrouillées (`go.sum`, `Cargo.lock`, `package-lock.json` ou équivalents) et l'installation en CI utilise le mode verrouillé. Les secrets de build ne passent jamais par `ARG`, `ENV` ou `COPY` : une couche d'image conserve l'historique et peut être extraite même si un fichier est supprimé plus tard. Utilisez les secrets BuildKit ou une injection au moment de l'exécution. Pour la **reproductibilité**, un même commit, les mêmes dépendances verrouillées et le même builder doivent produire le même digest ; une différence devient alors un signal d'altération ou de dérive. `SOURCE_DATE_EPOCH`, un ordre de couches stable et un build sans copie de secrets y contribuent.

Exemple de principe, réduit à l'essentiel :

```dockerfile
FROM golang:1.24-bookworm AS build
RUN go mod download && go mod verify
FROM gcr.io/distroless/static-debian12:nonroot
COPY --from=build /out/app /app
USER 65532:65532
ENTRYPOINT ["/app"]
```

L'image finale distroless n'a pas de shell, tourne en UID non nul et ne contient ni compilateur ni code source. La base elle-même doit être mise à jour régulièrement et rescannée après reconstruction : une image minimale construite il y a deux ans reste vulnérable même si elle a peu de paquets. Le pipeline doit pouvoir reconstruire et republier rapidement en cas de CVE critique dans la base ou une dépendance directe. Enfin, ne versionnez jamais de clés SSH, de kubeconfig, de fichier `.env` ou de certificats dans l'image ; un secret dans une couche est un secret exposé.

### 5.3 SBOM, provenance et signatures

Une **SBOM** (Software Bill of Materials) est l'inventaire des composants, versions, licences et relations d'un artefact, aux formats **SPDX** ou **CycloneDX**. Elle répond vite à la question « suis-je affecté par la CVE X ? » et permet de retrouver quelles images déployées contiennent un composant donné, dans quelle version et depuis quand. Un outil comme Syft analyse une image et produit une SBOM ; Trivy peut en générer une et scanner les vulnérabilités ; Grype consomme une SBOM pour évaluer les CVE. Deux outils peuvent produire des SBOM différentes pour la même image, car ils ne détectent pas les mêmes composants (binaires Go statiques, jars Java, wheels Python, dépendances embarquées sans métadonnées). Croisez les résultats et rattachez la SBOM au **digest**, pas au tag ; une SBOM sans correspondance avec l'image réellement exécutée ne sert à rien.

La **provenance** décrit comment l'artefact a été construit : dépôt, commit, workflow, builder, paramètres. Elle se matérialise par une attestation signée, souvent au format in-toto. **SLSA** (Supply-chain Levels for Software Artifacts) définit des niveaux de garantie croissants sur le processus de build : provenance non vérifiée, provenance signée par le build, build hébergé avec isolation, build vérifiable avec sources et paramètres contrôlés. Une attestation SLSA produite par un builder géré indique le dépôt, le commit et le workflow ; `cosign verify-attestation` vérifie la signature et permet à l'admission de contrôler que l'image vient bien du dépôt et de la branche attendus. Une attestation est aussi forte que l'identité qui la signe : un pipeline compromis peut produire une attestation valide pour une image malveillante. Le **VEX** (Vulnerability Exploitability eXchange) documente en plus les vulnérabilités jugées non exploitables dans un contexte donné, avec justification.

Une **signature** lie un artefact à une identité. L'outil de référence est **cosign** dans l'écosystème **Sigstore**, avec **Fulcio** (autorité de certification éphémère) et **Rekor** (journal de transparence). Le mode **keyless** utilise l'identité **OIDC** du runner (GitHub Actions, GitLab, Google) pour obtenir un certificat éphémère lié au workflow : aucune clé privée n'est stockée, mais le certificat porte le sujet et l'émetteur, qui doivent être vérifiés explicitement. Vérifier avec `--certificate-identity-regexp '.*'` et `--certificate-oidc-issuer-regexp '.*'` revient à accepter n'importe quelle identité signée par n'importe qui : utile pour un test, inacceptable pour une politique de production. Avec une clé, la clé privée doit vivre dans un HSM, un KMS ou un coffre, jamais dans le dépôt ou les variables CI en clair.

On signe le **digest**, jamais le tag seul. La signature est stockée à côté de l'image dans le registre (objet OCI) et porte sur le manifeste ou le digest ; la vérification récupère la signature, valide la chaîne de confiance et compare le digest. Rekor ajoute un journal des signatures qui permet de détecter une signature émise sans autorisation et de prouver l'existence d'une signature à un instant donné ; en environnement hors ligne, on peut utiliser un Rekor interne ou désactiver l'upload, mais on perd cette détectabilité a posteriori. Exemple de vérification exigeante :

```bash
cosign verify \
  --certificate-identity=https://github.com/org/repo/.github/workflows/release.yml@refs/heads/main \
  --certificate-oidc-issuer=https://token.actions.githubusercontent.com \
  registry.example/app@sha256:0123456789abcdef
```

La SBOM, la provenance et la signature ne bloquent rien en elles-mêmes : elles rendent l'artefact identifiable et vérifiable. Le blocage vient de l'admission et de la politique de déploiement, qui doivent refuser une image non signée, un digest inattendu ou une identité de signataire incorrecte.

### 5.4 Admission, registre de confiance et analyse statique

La vérification à l'**admission** est le point où la chaîne devient une barrière. Une politique Kyverno `verifyImages` vérifie la signature et l'identité du signataire ; une règle de validation impose que l'image soit référencée par digest et provienne d'un registre autorisé. OPA Gatekeeper applique des contraintes Rego via `ConstraintTemplate` et `Constraint` ; les `ValidatingAdmissionPolicy` natives de Kubernetes permettent des contrôles CEL sans webhook pour les règles simples (digest, registre, labels). Avant de passer en `Enforce`, testez en `Audit` ou `Warn`, mesurez les refus et corrigez les images ou les manifestes. Excluez les namespaces système avec parcimonie et documentez chaque exclusion : une politique qui matche seulement les `Deployment` ou qui exclut trop largement laisse passer des initContainers, des sidecars injectés ou des Pods créés par un contrôleur.

La politique ne protège que si elle s'applique à tous les chemins de création. Un webhook d'admission peut être contourné par un composant privilégié, par un Pod créé directement, ou par une image déjà en cache sur le nœud si le contrôle ne s'applique qu'au pull. Combinez la vérification à l'admission avec une politique de pull restreinte, un contrôle des images des contrôleurs et une surveillance runtime. Pensez aussi à la disponibilité : une politique qui exige une signature échoue si le webhook de vérification ou le registre est indisponible, selon `failurePolicy`. En production, rendez le contrôle hautement disponible, mettez les décisions en cache et prévoyez une procédure de secours plutôt que de désactiver la sécurité en cas d'incident.

Le **registre de confiance** est le maillon logistique. Un registre interne (Harbor, Artifact Registry, ECR, ACR, GCR) doit imposer l'authentification, le contrôle d'accès en écriture, des tags immuables, une politique de rétention, un scan et la conservation des signatures. Les clusters ne devraient tirer que depuis des registres autorisés ; les `imagePullSecrets` sont dédiés par namespace ou par tenant, à durée courte et à rotation. Un miroir interne doit préserver les digests et les signatures. Un registre « interne » qui accepte les pushes anonymes ou l'écrasement des tags n'est pas plus sûr qu'un registre public.

L'**analyse statique** complète la chaîne en amont : `trivy image` pour les vulnérabilités des images, `grype` sur SBOM, `kube-linter`, `kubesec`, `checkov` ou `conftest` pour les manifestes et l'IaC. Elle ne remplace ni une politique d'admission à l'exécution, ni une revue humaine : elle détecte des motifs connus, pas le comportement d'une application. Définissez des seuils et une procédure d'exception revue par l'équipe sécurité, archivez les rapports avec le digest, et évitez les `|| true` qui désarment les contrôles en CI. En CD, revérifiez la signature et le digest au moment du déploiement, même si l'image a déjà été scannée : entre le build et le déploiement, le registre a pu changer, le tag être déplacé ou la politique modifiée.

Un scénario d'audit utile : une image est poussée avec un tag `v2`, scannée propre, puis le tag est réécrit vers une image piégée avant le déploiement. Sans digest ni signature, le cluster tire la nouvelle image sans alerte. Avec digest épinglé dans le manifeste, identité de signataire vérifiée à l'admission et registre à tags immuables, la substitution échoue à trois endroits. C'est cette redondance qui fait la robustesse de la chaîne, pas un outil unique.

## 5. L'application

**Objectifs du chapitre**

- construire, scanner, signer, vérifier et bloquer.

**Mise en pratique guidée**

- **5.6 TP 5 : Chaîne logistique de bout en bout** — construire, scanner, signer, vérifier et bloquer.
  - Étapes : Préparation : cluster, registre local et Kyverno · Étape 1 : Analyser un mauvais manifeste · Étape 2 : Réécrire un manifeste durci · Étape 3 : SBOM et scan de vulnérabilités

## 6. La vérification

1. Pourquoi un tag `:latest` est-il dangereux dans un manifeste, et que proposez-vous à la place ?
2. À quoi sert une SBOM et pourquoi ne bloque-t-elle pas une attaque ?
3. Quelle différence entre signature et provenance ?
4. Pourquoi le mode keyless de cosign repose-t-il sur OIDC et quelles vérifications faut-il faire ?
5. Pourquoi une politique d'admission qui vérifie les signatures peut-elle bloquer le cluster en cas de panne du contrôleur ?
6. Quels contrôles empêchent une image d'un registre public non approuvé d'être exécutée ?
7. Pourquoi `kubesec` ou `kube-linter` ne suffisent-ils pas à sécuriser le cluster ?

<details>
<summary>Réponses</summary>

1. Un tag est mutable : le registre peut pointer vers une image différente à tout moment, sans changement de manifeste. Utilisez un digest `image@sha256:...` verrouillé, mis à jour par un pipeline contrôlé et signé.
2. La SBOM inventorie composants et versions pour l'inventaire, la réponse à incident et le scan de vulnérabilités. Elle ne prouve pas l'absence de code malveillant ni l'intégrité de l'image ; elle doit être signée/associée au digest et complétée par la signature et les contrôles d'admission.
3. La signature prouve que l'artefact a été signé par une identité (et que le digest n'a pas changé). La provenance décrit l'origine et le processus de build (dépôt, commit, workflow, builder) ; elle peut être signée et liée au niveau SLSA.
4. Keyless s'appuie sur une identité OIDC obturée par Sigstore (Fulcio/Rekor) pour signer à la place d'une clé statique. À la vérification, il faut exiger l'identité (`--certificate-identity`) et l'émetteur (`--certificate-oidc-issuer`) attendus, sinon n'importe quelle identité valide pourrait signer.
5. Si le webhook de vérification est indisponible et que `failurePolicy: Fail`, l'admission refuse les créations (souvent les Pods système aussi). Il faut HA, timeouts, mise en cache, et exemptions très contrôlées pour les composants système.
6. Une politique d'admission qui whitelist les registres (préfixe ou domaine), exigeant un digest et/ou une signature ; un miroir interne des images approuvées ; un pare-feu sortant des nœuds limité au registre ; la revue des manifestes.
7. Ce sont des analyses statiques de motifs : elles ne voient pas les vulnérabilités de l'image à l'exécution, les secrets dynamiques, les comportements runtime, les politiques réseau effectives, ni les erreurs d'admission. Elles doivent être combinées à l'admission, au scan d'images, à la signature, aux politiques réseau et au runtime security.
</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
**Durée** : 6 h · **Objectif** : réduire la surface des images, comprendre et sécuriser la chaîne CI/CD → registre → cluster, signer/vérifier les artefacts et bloquer les charges non conformes.
**Prérequis** : modules 1 à 4, Docker/OCI, notions CI/CD, TLS.

## 5.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> **Ce qu'il faut déjà maîtriser** : modules 1 à 4, images de conteneurs et registres, notions de hachage cryptographique (SHA-256), de signature (clé publique/privée, certificat), de CI/CD et de manifestes Kubernetes. Savoir lire un `Dockerfile` et un `docker inspect`.
>
> | Terme | Définition précise | Piège / confusion fréquente |
> |---|---|---|
> | **Chaîne logistique logicielle** | Source → build → dépendances → image → registre → déploiement → exécution | Chaque maillon peut être injecté ; un build signé ne protège pas d'une dépendance malveillante |
> | **Attaque supply chain** | Compromission d'un maillon : dépendance, mainteneur, runner CI, registre, image de base | Les détections se font souvent trop tard, à l'exécution |
> | **Digest** | Empreinte fixe du contenu d'une image (`sha256:…`) | Un tag comme `v1.2` est mutable ; le digest est l'identité immuable |
> | **SBOM** | Inventaire des composants et dépendances d'un artefact (SPDX, CycloneDX) | Un SBOM incomplet ou sans correspondance avec l'image déployée n'est pas une preuve |
> | **SLSA** | Cadre de niveaux de garantie sur la provenance du build | SLSA n'est pas un antivirus ; il atteste du processus, pas de l'absence de faille |
> | **Provenance / attestation** | Métadonnées signées décrivant qui a construit quoi, comment et à partir de quelle source | Une attestation doit être vérifiée par rapport au digest et à l'identité du constructeur |
> | **Sigstore / Cosign / Fulcio / Rekor** | Outils et services de signature et de transparence des artefacts | La clé privée, l'identité OIDC et la transparence ont chacun leurs pièges |
> | **Keyless signing** | Signature éphémère liée à une identité OIDC, tracée dans Rekor | Le certificat expire : vérifiez l'identité, l'émetteur et l'époque, pas seulement la présence d'une signature |
> | **Trusted registry / tag immuable** | Registre contrôlé, tags immuables, scans et contrôle d'accès | Un registre « interne » n'est pas automatiquement sûr s'il accepte les pushes anonymes |
> | **Vérification à l'admission** | Politique qui refuse un Pod dont l'image n'est pas signée/attestée | Une admission `warn` ne bloque rien ; une politique contournable par un autre namespace ne protège pas |
> | **Image minimale / distroless** | Moins de paquets, pas de shell, moins de CVE | Une image minimal n'est pas une preuve de provenance ni de configuration sûre |
> | **Scan d'images / de dépendances** | Détection de vulnérabilités connues (CVE), secrets, mauvaises configurations | Un scan sans politique de correction ni suivi est un rapport mort |
> | **Lockfile / `--locked` / checksums** | Fixe les versions et vérifie l'intégrité des dépendances | Une CI qui installe sans lockfile peut tirer une version compromise |
>
> **Analogie de départ** : livrer un colis. Le digest est le sceau inviolable du carton ; l'attestation est le bordereau signé du transporteur ; le SBOM est la liste du contenu ; la signature keyless est un badge d'identité temporaire vérifié dans un registre public (Rekor) ; la politique d'admission est le contrôle à la porte du cluster.
>
> **Chaîne pas à pas** : 1) source contrôlée et revue ; 2) build reproductible et isolé ; 3) dépendances verrouillées ; 4) SBOM + scan ; 5) image par digest ; 6) provenance SLSA ; 7) signature ; 8) push registre immuable ; 9) vérification à l'admission ; 10) audit en runtime. Si un maillon est absent, dites précisément ce qu'un attaquant peut injecter.

La **chaîne d'approvisionnement** couvre tout ce qui entre dans un cluster : images de base, dépendances, binaires, configurations, artefacts de build et outils de CI. Une image est une pile de couches ; une couche de base vulnérable ou un outil de build compromis contamine tout ce qui en dérive. La première défense est de **réduire la surface** : images minimales ou distroless, pas de compilateurs ni de gestionnaires de paquets dans l'image finale, utilisateur non root, système de fichiers en lecture seule quand c'est possible, et suppression des secrets de l'image.

Les artefacts doivent être **identifiables et vérifiables** : un digest SHA-256 fixe le contenu exact, un **SBOM** (SPDX/CycloneDX) liste les composants et leurs versions, une **attestation de provenance** (SLSA, in-toto) décrit le build, et une signature (cosign/Sigstore) permet de vérifier l'origine et l'intégrité. Un **VEX** documente les vulnérabilités non exploitables dans un contexte donné. Mais une signature valide ne garantit pas que le build était sain : elle prouve seulement qui a signé quoi. Si le pipeline est compromis, l'artefact est signé et malveillant.

Les **registres** doivent être de confiance, avec authentification, scans et politiques de rétention ; l'**admission** (Kyverno, OPA Gatekeeper, politiques Sigstore) doit vérifier signatures, provenance, registres autorisés et absence de tags mutables. Enfin, la détection des vulnérabilités ne suffit pas : il faut gérer les exceptions, les mises à jour et la traçabilité jusqu'au déploiement. Le module construit une chaîne vérifiable de bout en bout, de la dépendance au Pod en passant par le build et la promotion.

## 5.1 Le modèle de menace de la chaîne logistique

Une image qui arrive dans le cluster a traversé : le dépôt de code, les dépendances, le build, le registre, le cache CI, le scanner, le pipeline de déploiement. Chaque étape peut être compromise ou mal configurée.

| Maillon | Menaces | Contrôles |
|---|---|---|
| **Code/dépendances** | Dépendance malveillante, typosquatting, secret commité | Revue, SCA, lockfiles, signatures de paquets |
| **Build** | Runner compromis, empoisonnement de cache, injection | Runner isolé et éphémère, permissions minimales, cache non partagé, provenance |
| **Image** | Image de base vulnérable, binaire ajouté, tag mutable | Image minimale, digest, scan, signature |
| **Registre** | Accès en écriture, image remplacée, tag réécrit | AuthN/AuthZ, immutabilité des tags, réplication, signature |
| **Déploiement** | Manifeste modifié, image non signée, `:latest` | GitOps revu, admission verifyImages, digests |
| **Runtime** | Charge compromise, latéralisation | PSS, NetworkPolicy, Falco, immutabilité |

La chaîne logistique est un problème de **confiance transitive** : le cluster fait confiance à l'image parce qu'elle vient du registre, le registre fait confiance au pipeline parce qu'il a les credentials, le pipeline fait confiance au dépôt et aux dépendances. Si un maillon est compromis, l'attaquant n'a pas besoin d'exploiter une faille dans le cluster : il produit un artefact légitime en apparence, signé ou publié par le bon compte, et le déploiement l'accepte. C'est ce qui rend les attaques de type SolarWinds, xz ou tj-actions si efficaces : elles ne ressemblent pas à des intrusions, elles ressemblent à des mises à jour. Une image `:latest` qui change de contenu entre le scan et le déploiement, un tag réécrit dans le registre, un runner CI qui exécute une action tierce non épinglée ou un cache empoisonné suffisent à contourner tous les contrôles runtime. La défense consiste à rendre la chaîne **vérifiable** : construire de façon reproductible, identifier les artefacts par digest, produire une SBOM et une provenance, signer, puis vérifier au déploiement que l'image vient du bon pipeline et n'a pas été modifiée. Aucun de ces contrôles n'est suffisant seul : une signature prouve l'origine, pas l'absence de vulnérabilité ; un scan détecte des CVE connues, pas une backdoor ; une SBOM permet l'inventaire, pas l'innocuité.

Les menaces internes et les erreurs de configuration sont aussi fréquentes que les attaques externes. Un développeur qui pousse un secret dans une branche, un pipeline qui utilise un jeton `GITHUB_TOKEN` avec `write-all`, un registre qui autorise l'écrasement des tags, un webhook d'admission qui échoue en mode ouvert ou une image de base non mise à jour pendant des mois créent des chemins d'exploitation. Le modèle de menace doit donc inclure les accès légitimes : qui peut écrire dans le registre ? qui peut modifier le pipeline ? qui peut créer un tag ou une release ? qui peut modifier une politique d'admission ? Les réponses déterminent les contrôles : séparation des rôles, environnements protégés, jetons à courte durée, immutabilité des tags, revue des changements de pipeline, et journalisation des accès au registre. La sécurité de la chaîne ne s'arrête pas à la frontière du cluster.

## 5.2 Images minimales

Objectif : moins de paquets, moins de CVE, moins de binaires utiles à l'attaquant, moins de surface.

Une image minimale réduit la surface mais ne garantit pas l'innocuité. Le nombre de CVE d'une image dépend de sa base et de son contenu : une image Debian complète embarque des centaines de paquets, bibliothèques et outils dont l'application n'a pas besoin ; chaque paquet est une dépendance à scanner, patcher et surveiller. Une image distroless ou `scratch` supprime le shell et le gestionnaire de paquets, ce qui complique la vie de l'attaquant après une compromission (pas de `sh`, `curl`, `apt`), mais aussi celle de l'équipe qui doit déboguer : sans shell, `kubectl exec -it pod -- sh` échoue, et il faut utiliser un conteneur éphémère (`kubectl debug`) ou une image de debug séparée qui ne doit pas être déployée en production. Attention aux images « minimales » qui conservent un binaire setuid, un shell ou des certificats inutiles ; vérifiez le contenu (`docker history`, `syft`, `dive`) et ne vous fiez pas au nom de la distribution.

La reproductibilité renforce la vérification : si le même commit, les mêmes dépendances verrouillées et le même builder produisent un digest identique, une différence de digest devient un signal d'altération ou de dérive. `SOURCE_DATE_EPOCH`, un ordre de couches stable, un `go.sum`/`Cargo.lock`/`package-lock.json` versionné et un build multi-stage sans copie de secrets y contribuent. Les secrets de build doivent être injectés via BuildKit secrets ou un montage éphémère, jamais via `ARG`/`ENV` ou `COPY` : une couche d'image conserve l'historique et peut être extraite même si elle est supprimée dans une couche ultérieure. Enfin, la base doit être mise à jour régulièrement et scannée après reconstruction ; une image minimale construite il y a deux ans reste vulnérable même si elle a moins de paquets. Le pipeline doit pouvoir reconstruire et republier rapidement en cas de CVE critique dans la base ou une dépendance directe.

```dockerfile
# syntax=docker/dockerfile:1
FROM golang:1.24-bookworm AS build
WORKDIR /src
COPY go.mod go.sum ./
RUN go mod download && go mod verify
COPY . .
RUN CGO_ENABLED=0 go build -trimpath -ldflags="-s -w -buildid=" -o /out/app ./cmd/app

FROM gcr.io/distroless/static-debian12:nonroot
COPY --from=build /out/app /app
USER 65532:65532
EXPOSE 8080
ENTRYPOINT ["/app"]
```

- **Multi-stage** : ne conservez dans l'image finale que le binaire et les fichiers nécessaires.
- **Distroless/scratch** : pas de shell, pas de gestionnaire de paquets. Attention : le débogage devient difficile ; prévoyez un conteneur éphémère (`kubectl debug`) ou une image de debug séparée.
- **Utilisateur non-root** : `USER` non nul, `runAsNonRoot: true` et UID explicite dans le Pod.
- **Versions épinglées** : base par digest, dépendances verrouillées, pas de `latest`.
- **Pas de secrets dans les couches** : les secrets de build ne doivent jamais être copiés dans l'image ; utilisez BuildKit secrets ou l'injection au runtime.
- **Métadonnées** : labels OCI, `SOURCE_DATE_EPOCH` pour la reproductibilité si nécessaire.
- **Fichiers sensibles** : pas de clés SSH, kubeconfig, `.env`, certificats dans l'image.

```bash
# Taille et couches
docker image inspect registry.example/app:1.0.0 --format '{{.Size}}'
docker history registry.example/app:1.0.0
# Vérifier l'utilisateur et l'absence de shell
docker run --rm --entrypoint id registry.example/app:1.0.0
docker run --rm --entrypoint sh registry.example/app:1.0.0 -c 'echo shell-present' || echo "pas de shell"
```

## 5.3 Comprendre et produire la chaîne : SBOM et provenance

Une **SBOM** (Software Bill of Materials) liste les composants, versions, licences et relations d'un artefact. Formats courants : SPDX, CycloneDX. Elle permet de répondre vite à « suis-je affecté par la CVE X ? ».

Une SBOM est un **inventaire**, pas une preuve de sécurité. Sa qualité dépend de l'outil qui la produit et de ce qu'il sait détecter : Syft analyse les couches, les paquets système et les manifestes de dépendances ; Trivy peut produire une SBOM et l'utiliser pour scanner des vulnérabilités ; Grype consomme une SBOM pour évaluer les CVE. Deux outils peuvent produire des SBOM différentes pour la même image, car ils ne détectent pas les mêmes composants (binaires Go statiques, jars Java, wheels Python, dépendances embarquées sans métadonnées). Croisez donc les résultats et rattachez la SBOM au **digest** de l'image, pas au tag. Stockez-la dans un dépôt ou un registre d'artefacts avec une durée de rétention suffisante, et versionnez-la : lors d'une CVE comme Log4Shell, la question n'est pas « avons-nous scanné l'image ? » mais « quelles images déployées contiennent ce composant, dans quelle version, et depuis quand ? ». Une SBOM sans correspondance avec les images réellement exécutées ne sert à rien.

La **provenance** répond à une autre question : qui a construit cet artefact, à partir de quel commit, avec quel builder et quels paramètres ? Elle se matérialise par une attestation signée (souvent au format in-toto) attachée à l'image ou stockée dans le registre. SLSA définit des niveaux de garantie croissants : provenance non vérifiée, provenance signée par le build, build hébergé avec isolation, et build vérifiable avec des sources et des paramètres contrôlés. En pratique, une attestation SLSA produite par GitHub Actions ou un builder géré indique le dépôt, le commit, le workflow et le digest ; `cosign verify-attestation` vérifie la signature et extrait le prédicat pour que l'admission puisse vérifier que l'image a été construite depuis le dépôt et la branche attendus. Une attestation est aussi forte que la clé ou l'identité qui la signe : si le pipeline est compromis au moment du build, il peut produire une attestation valide pour une image malveillante. La provenance réduit l'incertitude et facilite l'audit, elle ne remplace pas l'isolation du pipeline ni la revue des changements. Enfin, conservez les attestations et les SBOM avec la même politique d'accès que les images : un attaquant qui peut les supprimer ou les modifier peut masquer son passage.

```bash
# Syft : SBOM d'une image
syft registry.example/app:1.0.0 -o cyclonedx-json > sbom.cdx.json
syft registry.example/app:1.0.0 -o spdx-json > sbom.spdx.json
# Trivy : SBOM et vulnérabilités
trivy image --format cyclonedx --output sbom.cdx.json registry.example/app:1.0.0
trivy sbom sbom.cdx.json
# Grype sur une SBOM
grype sbom:sbom.cdx.json
```

La **provenance** décrit comment l'artefact a été construit : dépôt, commit, workflow, builder, paramètres. SLSA définit des niveaux de provenance ; en pratique, on génère une attestation de provenance (par exemple avec GitHub Actions et `slsa-github-generator` ou `cosign attest`), on la signe et on la vérifie au déploiement.

```bash
# Exemple d'attestation de provenance avec cosign
cosign attest --predicate provenance.json --type slsaprovenance registry.example/app@sha256:...
cosign verify-attestation --type slsaprovenance registry.example/app@sha256:...
```

La SBOM et la provenance ne bloquent pas une attaque en elles-mêmes ; elles permettent l'inventaire, la réponse à incident et la vérification de l'origine. Elles doivent être stockées, versionnées et associées au digest de l'image.

## 5.4 Signer et vérifier les artefacts

Le principe : le build signe l'image (ou l'artefact) avec une identité vérifiable ; l'admission ou le déploiement vérifie la signature et le digest avant d'autoriser l'exécution.

Il faut signer le **digest**, pas le tag. Un tag comme `registry.example/app:1.0.0` est un pointeur mutable : le registre peut le faire pointer vers une autre image, et une signature sur le tag ne garantit pas que l'image tirée au moment du déploiement est celle qui a été signée. La signature cosign est stockée à côté de l'image dans le registre (sous forme d'objet OCI) et porte sur le manifeste ou le digest ; lors de la vérification, cosign récupère la signature, vérifie la chaîne de confiance et compare le digest. Avec une signature **keyless**, cosign utilise l'OIDC du runner (GitHub Actions, GitLab, Google) pour obtenir un certificat éphémère lié à l'identité du workflow ; la clé privée n'est pas stockée, mais le certificat porte l'identité (`subject`) et l'émetteur (`issuer`) qui doivent être vérifiés explicitement. Vérifier avec `--certificate-identity-regexp '.*'` ou `--certificate-oidc-issuer-regexp '.*'` revient à accepter n'importe quelle identité signée par n'importe quel émetteur : c'est utile pour un test, pas pour une politique de production. Avec une clé, la clé privée doit être dans un HSM/KMS ou un coffre, jamais dans le dépôt ou les variables CI en clair ; la clé publique est distribuée aux vérificateurs. Rotation et révocation doivent être prévues : une clé compromise permet de signer des images malveillantes jusqu'à ce que la clé publique soit retirée de la politique.

La transparence (Rekor) ajoute un journal public ou privé des signatures, ce qui permet de détecter une signature émise sans autorisation et de prouver qu'une signature existait à un instant donné. En environnement hors ligne ou avec un registre interne, on peut utiliser un Rekor interne ou désactiver l'upload (`--tlog-upload=false`) et vérifier avec l'option correspondante, mais il faut comprendre ce que l'on perd : sans journal de transparence, une signature volée ou émise par un compte compromis n'est pas détectable a posteriori. Côté admission, la vérification doit s'appliquer avant que le Pod ne soit créé, et la politique doit refuser à la fois les images non signées et les images qui ne correspondent pas à l'identité attendue. Le contrôle doit aussi couvrir les images utilisées par les contrôleurs, les initContainers, les sidecars injectés par un webhook et les Pods système : une politique qui ne matche que les `Deployment` ou qui exclut trop largement les namespaces système laisse passer des chemins d'exécution. Enfin, la vérification au déploiement ne protège pas une image déjà en cache sur le nœud si l'admission est contournée ou si un Pod est créé par un composant privilégié ; elle doit être combinée à une politique de pull et à une surveillance runtime.

```bash
# Signature keyless avec Sigstore/cosign (identité OIDC)
cosign sign registry.example/app@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef
# Vérification avec identité et émetteur attendus
cosign verify \
  --certificate-identity=https://github.com/org/repo/.github/workflows/release.yml@refs/heads/main \
  --certificate-oidc-issuer=https://token.actions.githubusercontent.com \
  registry.example/app@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef
# Vérifier une signature de manifeste multi-arch
cosign verify --certificate-identity=... --certificate-oidc-issuer=... registry.example/app:1.0.0
```

Avec une clé, protégez la clé privée (KMS, HSM, coffre), ne la mettez jamais dans le pipeline en clair, et publiez la clé publique pour la vérification.

### Admission : refuser les images non fiables

**Kyverno** :

```yaml
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: verify-and-digest
spec:
  validationFailureAction: Enforce
  background: false
  rules:
  - name: verify-signature
    match:
      any:
      - resources:
          kinds: [Pod]
    verifyImages:
    - imageReferences: ["registry.example/*"]
      attestors:
      - entries:
        - keyless:
            subject: "https://github.com/org/repo/.github/workflows/release.yml@refs/heads/main"
            issuer: "https://token.actions.githubusercontent.com"
  - name: require-digest
    match:
      any:
      - resources:
          kinds: [Pod]
    validate:
      message: "L'image doit être référencée par digest."
      pattern:
        spec:
          containers:
          - image: "*@sha256:*"
```

**OPA Gatekeeper** : `ConstraintTemplate` + `Constraint` Rego ; utilisez `cosign` ou un `imagePolicyWebhook`. **ValidatingAdmissionPolicy** (Kubernetes) permet des règles CEL sans webhook pour les contrôles simples (digest, registre, labels). Avant `Enforce`, testez en `Audit`/`Warn` et excluez les namespaces système avec parcimonie.

```bash
kubectl get clusterpolicies
kubectl get validatingadmissionpolicies,validatingadmissionpolicybindings 2>/dev/null
kubectl apply --dry-run=server -f pod.yaml
kubectl get events -A --sort-by=.lastTimestamp | tail -20
```

> **Piège**
> Une politique qui exige une signature échoue si le webhook de vérification ou le registre est indisponible (selon `failurePolicy`). En production, rendez le contrôle hautement disponible, mettez en cache les décisions, et prévoyez une procédure de secours. Ne cassez pas le déploiement des composants système : excluez explicitement les namespaces de contrôle avec une revue.

### Registre de confiance

- Un registre interne (Harbor, Artifact Registry, ECR, ACR, GCR) avec contrôle d'accès, rétention, scan et immutabilité des tags.
- Les clusters ne tirent que depuis des registres autorisés ; les politiques d'admission refusent les autres.
- `imagePullSecrets` dédiés par namespace/tenant, rotation, jamais en clair dans Git.
- Ne faites pas confiance aux images publiques sans miroir/scannage/signature ; un miroir interne doit préserver les digests et les signatures.

## 5.5 Analyse statique des charges et des manifestes

| Outil | Cible | Exemple |
|---|---|---|
| **Kubesec** | Score de sécurité d'un Pod | `kubesec scan pod.yaml` |
| **KubeLinter** | Bonnes pratiques et sécurité | `kube-linter lint manifests/` |
| **Trivy** | Vulnérabilités images, IaC, config | `trivy image --severity HIGH,CRITICAL image` |
| **Grype** | Vulnérabilités via SBOM | `grype sbom:sbom.cdx.json` |
| **Checkov** | IaC (Kubernetes, Terraform) | `checkov -d manifests/` |
| **Conftest/OPA** | Politiques personnalisées sur YAML | `conftest test pod.yaml` |
| **kube-score** | Bonnes pratiques Kubernetes | `kube-score score pod.yaml` |

```bash
kube-linter lint manifests/ || true
kubesec scan pod.yaml | jq '.[0].score, .[0].advice'
trivy image --severity HIGH,CRITICAL --ignore-unfixed registry.example/app:1.0.0
trivy config --severity HIGH,CRITICAL manifests/
```

Ils ne remplacent pas une politique d'admission à l'exécution, ni une revue humaine : ils détectent des motifs connus. Un scanner de configuration analyse le YAML tel qu'il est écrit ; il ne voit ni les valeurs injectées par Helm/Kustomize, ni les mutations des webhooks, ni les images réellement tirées. Un scanner d'image analyse les couches et les paquets, mais pas le comportement de l'application ; une image sans CVE connue peut contenir une backdoor ou une configuration dangereuse. Les scores et les sévérités sont des heuristiques qui dépendent de la base de vulnérabilités, de la date du scan et du contexte d'exploitation : une CVE `CRITICAL` dans une bibliothèque non exposée n'a pas le même poids qu'une CVE `HIGH` dans un composant exposé à Internet. Définissez donc une politique de seuils et d'exceptions revue par l'équipe sécurité, et ne laissez pas les scanners bloquer indéfiniment sans procédure de dérogation documentée.

Intégrez-les en CI avec des seuils explicites (par exemple échec sur `HIGH`/`CRITICAL` exploitables, secrets, privilèges), produisez un rapport archivé et liez-le à la SBOM et au digest de l'image. Faites attention aux `|| true` dans les scripts de CI : ils transforment un contrôle en simple information et masquent souvent une régression. Préférez un code de sortie contrôlé, un rapport SARIF/JSON exploité par la plateforme, et une revue des nouvelles findings par rapport à la baseline. En CD, revérifiez la signature et le digest au moment du déploiement, même si l'image a déjà été scannée en CI : entre le build et le déploiement, le registre a pu être modifié, une politique changée ou le tag déplacé. Le contrôle statique est une porte de qualité ; l'admission et la vérification de signature sont les portes de sécurité à l'exécution. Enfin, scannez aussi les manifestes de sécurité eux-mêmes (politiques Kyverno, ClusterRoles, webhooks) : une politique trop permissive ou un webhook en `failurePolicy: Ignore` annule une partie des contrôles précédents.

## 5.6 TP 5 : Chaîne logistique de bout en bout

**Objectif** : construire, scanner, signer, vérifier et bloquer.
**Durée** : 2 h 30. **Lab** : cluster kind, registre local, Kyverno, outils `kubectl`, `docker`, `cosign`, `trivy`, `syft` ou `grype`, `kube-linter`, `kubesec`, `helm` et `jq`.

### Préparation : cluster, registre local et Kyverno

Le TP utilise un registre local pour pouvoir pousser puis signer une image sans compte cloud. Créez un cluster kind dédié avec un miroir containerd pour `kind-registry:5000` :

```bash
kind create cluster --name cks-supply --config - <<'EOF'
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
containerdConfigPatches:
- |-
  [plugins."io.containerd.grpc.v1.cri".registry.mirrors."kind-registry:5000"]
    endpoint = ["http://kind-registry:5000"]
nodes:
- role: control-plane
EOF
kubectl cluster-info
kubectl get nodes
```

Démarrez le registre sur le réseau Docker `kind`, récupérez son IP et ajoutez son nom dans le DNS de l'hôte et des Pods. Le port `5001` côté hôte évite de modifier la configuration Docker pour un registre HTTP :

```bash
docker run -d --name kind-registry --network kind --restart=always \
  -p 127.0.0.1:5001:5000 registry:2
REG_IP=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' kind-registry)
echo "REG_IP=$REG_IP"
echo "$REG_IP kind-registry" | sudo tee -a /etc/hosts
curl -sS http://127.0.0.1:5001/v2/_catalog; echo
```

Autorisez `kind-registry` dans CoreDNS pour que les Pods (Kyverno) résolvent le registre. Sauvegardez la ConfigMap, ajoutez le bloc `hosts` puis redémarrez CoreDNS :

```bash
kubectl -n kube-system get cm coredns -o yaml > /tmp/coredns-orig.yaml
kubectl -n kube-system get cm coredns -o json | jq --arg ip "$REG_IP" '
  .data.Corefile |= sub("    forward \\. /etc/resolv.conf";
    "    hosts {\n      " + $ip + " kind-registry\n      fallthrough\n    }\n    forward . /etc/resolv.conf")' \
  | kubectl apply -f -
kubectl -n kube-system get cm coredns -o yaml | grep -A4 'hosts {'
kubectl -n kube-system rollout restart deployment/coredns
kubectl -n kube-system rollout status deployment/coredns --timeout=120s
```

Si le bloc `hosts` n'apparaît pas, éditez `kubectl -n kube-system edit cm coredns` et ajoutez manuellement :

```text
    hosts {
      172.18.0.x kind-registry
      fallthrough
    }
```

(remplacez l'IP par `$REG_IP`). Créez le namespace et vérifiez la résolution depuis un Pod :

```bash
kubectl create ns supply-lab
kubectl -n supply-lab run nettest --image=busybox:1.36 --restart=Never --rm \
  --command -- nslookup kind-registry
```

Installez Kyverno (Helm) et vérifiez les Pods du contrôleur :

```bash
helm repo add kyverno https://kyverno.github.io/kyverno/
helm repo update
helm install kyverno kyverno/kyverno -n kyverno --create-namespace --wait
kubectl -n kyverno get pods
kubectl get crd | grep kyverno | head
```

Préparez une image non-root dans le registre local (adaptez la version si besoin) :

```bash
docker pull nginxinc/nginx-unprivileged:1.27-alpine
docker tag nginxinc/nginx-unprivileged:1.27-alpine localhost:5001/app:1.0.0
docker push localhost:5001/app:1.0.0
DIGEST=$(docker inspect --format='{{index .RepoDigests 0}}' localhost:5001/app:1.0.0 | sed 's/.*@//')
echo "DIGEST=$DIGEST"
curl -sS http://127.0.0.1:5001/v2/app/tags/list; echo
```

Vérifiez les outils : `cosign version`, `trivy --version`, `kube-linter version`, `kubesec version` (ou installez-les avant le TP).

### Étape 1 : Analyser un mauvais manifeste

Créez un Pod volontairement dangereux et passez-le aux analyseurs :

```bash
cat > /tmp/bad-pod.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: bad
  namespace: supply-lab
spec:
  hostNetwork: true
  hostPID: true
  containers:
  - name: app
    image: nginx:latest
    securityContext:
      privileged: true
      runAsUser: 0
      allowPrivilegeEscalation: true
    volumeMounts:
    - name: host
      mountPath: /host
  volumes:
  - name: host
    hostPath:
      path: /
      type: Directory
EOF
kube-linter lint /tmp/bad-pod.yaml || true
kubesec scan /tmp/bad-pod.yaml || true
trivy config /tmp/bad-pod.yaml || true
kubectl -n supply-lab apply --dry-run=server -f /tmp/bad-pod.yaml || true
```

Notez les problèmes : tag mutable `:latest`, `privileged`, `hostNetwork`, `hostPID`, `hostPath`, UID 0, `allowPrivilegeEscalation: true`, absence de limites et de seccomp. Conservez les sorties dans `/tmp/rapport-avant.txt` si vous rédigez un rapport :

```bash
(kube-linter lint /tmp/bad-pod.yaml; kubesec scan /tmp/bad-pod.yaml; trivy config /tmp/bad-pod.yaml) > /tmp/rapport-avant.txt 2>&1 || true
```

### Étape 2 : Réécrire un manifeste durci

Créez un Pod conforme avec l'image du registre local, un digest (récupérez le digest réel, ne recopiez pas un exemple), des limites et un `securityContext` restrictif. Écrivez le manifeste dans `/tmp/good-pod.yaml` pour pouvoir le passer aux analyseurs :

```bash
cat > /tmp/good-pod.yaml <<EOF
apiVersion: v1
kind: Pod
metadata:
  name: good
  namespace: supply-lab
spec:
  automountServiceAccountToken: false
  securityContext:
    runAsNonRoot: true
    runAsUser: 101
    runAsGroup: 101
    fsGroup: 101
    seccompProfile:
      type: RuntimeDefault
  containers:
  - name: app
    image: kind-registry:5000/app@${DIGEST}
    ports:
    - containerPort: 8080
    securityContext:
      allowPrivilegeEscalation: false
      readOnlyRootFilesystem: true
      capabilities:
        drop: ["ALL"]
    resources:
      requests: { cpu: "50m", memory: "64Mi" }
      limits: { cpu: "250m", memory: "128Mi" }
    volumeMounts:
    - name: tmp
      mountPath: /tmp
    - name: cache
      mountPath: /var/cache/nginx
    - name: run
      mountPath: /var/run
  volumes:
  - name: tmp
    emptyDir: {}
  - name: cache
    emptyDir: {}
  - name: run
    emptyDir: {}
EOF
kubectl apply -f /tmp/good-pod.yaml
kubectl -n supply-lab get pod good -o wide
kubectl -n supply-lab describe pod good | tail -30
```

Si le Pod ne démarre pas, vérifiez que l'image se tire bien depuis le cluster :

```bash
kubectl -n supply-lab describe pod good | grep -A5 -E 'Events|Failed|ErrImage'
kubectl -n supply-lab get events --sort-by=.lastTimestamp | tail -20
```

Relancez les scanners sur le manifeste corrigé et comparez au mauvais manifeste :

```bash
kube-linter lint /tmp/good-pod.yaml || true
kubesec scan /tmp/good-pod.yaml || true
trivy config /tmp/good-pod.yaml || true
(kube-linter lint /tmp/good-pod.yaml; kubesec scan /tmp/good-pod.yaml; trivy config /tmp/good-pod.yaml) \
  > /tmp/rapport-apres.txt 2>&1 || true
diff -u /tmp/rapport-avant.txt /tmp/rapport-apres.txt | head -80 || true
```

Pour comparer avec un tag mutable, testez plus tard, une fois la politique Kyverno en place, un Pod avec `image: kind-registry:5000/app:1.0.0` : il doit être refusé par la règle de digest. Ne modifiez pas `/tmp/good-pod.yaml` pour cela, gardez-le comme référence durcie.

### Étape 3 : SBOM et scan de vulnérabilités

Générez une SBOM de l'image locale avec Trivy (ou Syft), puis analysez-la :

```bash
trivy image --insecure --format cyclonedx --output /tmp/sbom.cdx.json localhost:5001/app:1.0.0
python3 -m json.tool /tmp/sbom.cdx.json >/dev/null && echo "SBOM JSON valide"
trivy sbom /tmp/sbom.cdx.json --severity HIGH,CRITICAL | tee /tmp/trivy-sbom.txt
# Alternative Syft si installé :
# syft localhost:5001/app:1.0.0 -o spdx-json > /tmp/sbom.spdx.json
# grype sbom:/tmp/sbom.cdx.json | tee /tmp/grype.txt
```

Relevez au moins un composant et sa version dans la SBOM (`jq '.components[] | {name, version}' /tmp/sbom.cdx.json | head -40`) et explain either a HIGH/CRITICAL finding or why none is present. Utilisez `trivy image --insecure --severity HIGH,CRITICAL --ignore-unfixed localhost:5001/app:1.0.0` pour comparer. Une vulnérabilité sans correctif ne disparaît pas avec `--ignore-unfixed` : elle doit être documentée et atténuée.

### Étape 4 : Signer et vérifier avec cosign

Générez une paire de clés de lab hors du dépôt Git (mot de passe non interactif via `COSIGN_PASSWORD`) et signez l'image par digest :

```bash
mkdir -p /tmp/cosign-lab
export COSIGN_PASSWORD='lab-only-password'
(cd /tmp/cosign-lab && cosign generate-key-pair)
ls -l /tmp/cosign-lab/cosign.key /tmp/cosign-lab/cosign.pub
cosign sign --yes --key /tmp/cosign-lab/cosign.key --allow-insecure-registry --tlog-upload=false \
  "localhost:5001/app@${DIGEST}"
cosign verify --key /tmp/cosign-lab/cosign.pub --allow-insecure-registry --insecure-ignore-tlog=true \
  "localhost:5001/app@${DIGEST}"
```

Depuis cosign v2, `--tlog-upload=false` évite d'écrire dans Rekor, ce qui impose `--insecure-ignore-tlog=true` à la vérification (la signature elle-même reste pleinement vérifiée). Avec cosign v3, vérifiez `cosign sign --help` / `cosign verify --help` : selon la version, ajoutez `--use-signing-config=false --new-bundle-format=false` pour conserver ce format de signature hors ligne, et adaptez les noms de flags.

La vérification doit afficher les claims et le digest. Vérifiez qu'une image non signée ou un mauvais digest échoue :

```bash
# Exemple d'un autre digest (invalide pour le registre) : la vérification doit échouer
FAKE_DIGEST=sha256:0000000000000000000000000000000000000000000000000000000000000000
cosign verify --key /tmp/cosign-lab/cosign.pub --allow-insecure-registry --insecure-ignore-tlog=true \
  "localhost:5001/app@${FAKE_DIGEST}" || echo "vérification échouée (attendu)"
# Vérifier que la signature est stockée dans le registre
curl -sS http://127.0.0.1:5001/v2/app/tags/list; echo
```

Pour tester une identité différente, générez une seconde paire, signez une autre image dans le registre local, puis vérifiez-la avec la première clé publique : la vérification doit échouer.

```bash
mkdir -p /tmp/cosign-lab2
(cd /tmp/cosign-lab2 && cosign generate-key-pair)
docker tag nginxinc/nginx-unprivileged:1.27-alpine localhost:5001/other:1.0.0
docker push localhost:5001/other:1.0.0
OTHER=$(docker inspect --format='{{index .RepoDigests 0}}' localhost:5001/other:1.0.0 | sed 's/.*@//')
echo "OTHER=$OTHER"
cosign sign --yes --key /tmp/cosign-lab2/cosign.key --allow-insecure-registry --tlog-upload=false \
  "localhost:5001/other@${OTHER}"
cosign verify --key /tmp/cosign-lab/cosign.pub --allow-insecure-registry --insecure-ignore-tlog=true \
  "localhost:5001/other@${OTHER}" || echo "identité différente rejetée (attendu)"
```

En production, ne stockez jamais la clé privée dans Git ; utilisez KMS/HSM ou keyless avec une identité OIDC et des contraintes strictes (`--certificate-identity`, `--certificate-oidc-issuer`).

### Étape 5 : Politique Kyverno : digest, registre et signature

Créez une politique limitée au namespace `supply-lab` (ne l'appliquez pas à `kube-system`). Le mode initial est `Audit`, pour observer avant de bloquer :

```bash
kubectl apply -f - <<EOF
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: supply-chain-baseline
spec:
  background: false
  rules:
  - name: allowed-registry-and-digest
    match:
      any:
      - resources:
          kinds: ["Pod"]
          namespaces: ["supply-lab"]
    validate:
      failureAction: Audit
      message: "Image depuis kind-registry:5000, référencée par digest sha256."
      pattern:
        spec:
          containers:
          - image: "kind-registry:5000/*@sha256:*"
  - name: verify-signature
    match:
      any:
      - resources:
          kinds: ["Pod"]
          namespaces: ["supply-lab"]
    verifyImages:
    - imageReferences: ["kind-registry:5000/*"]
      failureAction: Audit
      imageRegistryCredentials:
        allowInsecureRegistry: true
      attestors:
      - entries:
        - keys:
            publicKeys: |-
$(sed 's/^/              /' /tmp/cosign-lab/cosign.pub)
            rekor:
              ignoreTlog: true
EOF
kubectl get clusterpolicy supply-chain-baseline -o yaml | head -80
```

Cette syntaxe `failureAction` par règle est la forme actuelle (Kyverno ≥ 1.13) ; sur une version plus ancienne, remplacez-la par `spec.validationFailureAction: Audit`. Si l'API refuse la politique, lisez le message (le schéma `verifyImages` et `imageRegistryCredentials` varie selon la version de Kyverno) et adaptez les champs selon le CRD installé. `rekor.ignoreTlog: true` est nécessaire ici car la signature a été produite avec `--tlog-upload=false`. À partir de Kyverno 1.19, `ClusterPolicy` (`kyverno.io/v1`) est déprécié au profit des politiques CEL (`ValidatingPolicy`, `ImageValidatingPolicy`) : vérifiez la version du chart et adaptez le schéma si `ClusterPolicy` n'est plus accepté. Vérifiez que la politique est `Ready` :

```bash
kubectl get clusterpolicy
kubectl -n kyverno logs deploy/kyverno-admission-controller --tail=40 2>/dev/null || kubectl -n kyverno logs deploy/kyverno-admission-controller -c kyverno --tail=40
```

Testez un Pod avec une image non signée **par digest** : en `Audit`, il doit être créé et un rapport doit signaler l'échec de vérification. Récupérez le digest non signé avant signature (ou créez une seconde image non signée dans un autre dépôt) :

```bash
docker tag nginxinc/nginx-unprivileged:1.27-alpine localhost:5001/unsigned:1.0.0
docker push localhost:5001/unsigned:1.0.0
UNSIGNED=$(docker inspect --format='{{index .RepoDigests 0}}' localhost:5001/unsigned:1.0.0 | sed 's/.*@//')
kubectl -n supply-lab run unsigned --image="kind-registry:5000/unsigned@${UNSIGNED}" --restart=Never || true
kubectl -n supply-lab get policyreport,clusterpolicyreport -A 2>/dev/null | head -20
kubectl -n supply-lab describe policyreport 2>/dev/null | head -60
```

Passez la politique en `Enforce` et testez les trois cas : image non signée, image par tag, registre non autorisé :

```bash
kubectl patch clusterpolicy supply-chain-baseline --type=json -p='[
  {"op":"replace","path":"/spec/rules/0/validate/failureAction","value":"Enforce"},
  {"op":"replace","path":"/spec/rules/1/verifyImages/0/failureAction","value":"Enforce"}
]'
kubectl get clusterpolicy supply-chain-baseline \
  -o jsonpath='{.spec.rules[0].validate.failureAction}{" / "}{.spec.rules[1].verifyImages[0].failureAction}{"\n"}'
kubectl -n supply-lab delete pod unsigned --ignore-not-found
kubectl -n supply-lab run unsigned --image="kind-registry:5000/unsigned@${UNSIGNED}" --restart=Never || echo "refusé (attendu : non signé)"
kubectl -n supply-lab run latest-tag --image=kind-registry:5000/app:1.0.0 --restart=Never || echo "refusé (attendu : pas de digest)"
kubectl -n supply-lab run wrong-registry --image=docker.io/library/nginx:latest --restart=Never || echo "refusé (attendu : registre non autorisé)"
```

Enfin, testez l'image signée par digest avec le manifeste durci. Remplacez `good` par un nom neuf pour qu'il soit admis par la politique :

```bash
kubectl apply -f - <<EOF
apiVersion: v1
kind: Pod
metadata:
  name: signed-good
  namespace: supply-lab
spec:
  automountServiceAccountToken: false
  securityContext:
    runAsNonRoot: true
    runAsUser: 101
    runAsGroup: 101
    fsGroup: 101
    seccompProfile:
      type: RuntimeDefault
  containers:
  - name: app
    image: kind-registry:5000/app@${DIGEST}
    securityContext:
      allowPrivilegeEscalation: false
      readOnlyRootFilesystem: true
      capabilities:
        drop: ["ALL"]
    resources:
      requests: { cpu: "50m", memory: "64Mi" }
      limits: { cpu: "250m", memory: "128Mi" }
    volumeMounts:
    - name: tmp
      mountPath: /tmp
    - name: cache
      mountPath: /var/cache/nginx
    - name: run
      mountPath: /var/run
  volumes:
  - name: tmp
    emptyDir: {}
  - name: cache
    emptyDir: {}
  - name: run
    emptyDir: {}
EOF
kubectl -n supply-lab get pod signed-good
kubectl -n supply-lab describe pod signed-good | tail -20
```

Si l'image signée est refusée, vérifiez que Kyverno résout `kind-registry:5000` (CoreDNS), que le registre est joignable depuis le Pod Kyverno et que `allowInsecureRegistry` est accepté par votre version. Testez la résolution depuis un Pod :

```bash
kubectl -n supply-lab run nettest2 --rm --restart=Never --image=busybox:1.36 \
  --command -- sh -c 'nslookup kind-registry; wget -qO- http://kind-registry:5000/v2/ || true'
```

### Étape 6 : Refuser les registres non autorisés

La règle `allowed-registry-and-digest` couvre déjà le registre autorisé. Pour isoler le contrôle de registre, créez un namespace `registry-lab` (hors de la première politique) et une politique séparée en `Audit` puis en `Enforce` :

```bash
kubectl create ns registry-lab
kubectl apply -f - <<'EOF'
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: allowed-registries
spec:
  background: false
  rules:
  - name: only-kind-registry
    match:
      any:
      - resources:
          kinds: ["Pod"]
          namespaces: ["registry-lab"]
    validate:
      failureAction: Audit
      message: "Seul kind-registry:5000 est autorisé."
      pattern:
        spec:
          containers:
          - image: "kind-registry:5000/*"
EOF
kubectl -n registry-lab run wrong-registry-2 --image=docker.io/library/nginx:latest --restart=Never || true
kubectl patch clusterpolicy allowed-registries --type=json \
  -p='[{"op":"replace","path":"/spec/rules/0/validate/failureAction","value":"Enforce"}]'
kubectl -n registry-lab run wrong-registry-3 --image=docker.io/library/nginx:latest --restart=Never || echo "refusé (attendu)"
kubectl -n registry-lab run allowed-registry --image="kind-registry:5000/app@${DIGEST}" --restart=Never || true
```

Le Pod `allowed-registry` peut échouer au pull ou au scheduling pour d'autres raisons (image non signée, ressources, etc.) : l'important est que l'admission ne le refuse pas pour cause de registre. Pour éviter toute ambiguïté, supprimez la première politique le temps de ce test si elle s'applique encore à ce namespace, ou utilisez un namespace distinct comme ci-dessus. Nettoyez le Pod de test s'il a été créé : `kubectl -n registry-lab delete pod allowed-registry --ignore-not-found`.

### Étape 7 : Rapport et limites

Rédigez un rapport court (une page) avec :

- ce que chaque contrôle prouve : SBOM (inventaire, pas intégrité), signature (intégrité et identité du signataire), provenance (origine du build), admission (application de la politique) ;
- ce qu'il ne prouve pas : une image signée peut contenir du code malveillant si le build est compromis ; une SBOM non signée peut être falsifiée ; une clé volée permet de signer ; un webhook indisponible peut bloquer les créations ;
- les mesures : provenance SLSA, isolation du runner, KMS/HSM ou keyless, politique en `Audit` avant `Enforce`, exemptions limitées, HA du webhook, journalisation des décisions ;
- ce qui reste à faire en CI : scanner avant push, refuser les secrets, générer et signer la SBOM, signer l'image par digest, épingler les digests dans GitOps.

### Nettoyage

```bash
# Si vous conservez le cluster, restaurer CoreDNS après avoir retiré le bloc hosts :
# kubectl -n kube-system get cm coredns -o yaml > /tmp/coredns-with-hosts.yaml
# (éditez le fichier pour retirer le bloc hosts, puis)
# kubectl -n kube-system replace -f /tmp/coredns-with-hosts.yaml
# kubectl -n kube-system rollout restart deployment/coredns
kubectl -n kube-system get cm coredns -o yaml | grep -A4 'hosts {' || true
# Supprimer les politiques et le namespace
kubectl delete clusterpolicy supply-chain-baseline allowed-registries --ignore-not-found
kubectl delete ns supply-lab registry-lab --ignore-not-found
# Registre local et cluster
docker rm -f kind-registry || true
kind delete cluster --name cks-supply || true
# Pensez à retirer la ligne kind-registry ajoutée à /etc/hosts
```

### Critères de réussite

- [ ] Une image minimale non-root est produite ou identifiée, avec digest.
- [ ] Une SBOM est générée et exploitée pour rechercher des vulnérabilités.
- [ ] La signature est vérifiée avec une identité attendue, et une image modifiée est rejetée.
- [ ] Une politique d'admission bloque une image non signée ou non conforme.
- [ ] Vous savez expliquer les limites de ces contrôles.

## 5.7 Quiz

1. Pourquoi un tag `:latest` est-il dangereux dans un manifeste, et que proposez-vous à la place ?
2. À quoi sert une SBOM et pourquoi ne bloque-t-elle pas une attaque ?
3. Quelle différence entre signature et provenance ?
4. Pourquoi le mode keyless de cosign repose-t-il sur OIDC et quelles vérifications faut-il faire ?
5. Pourquoi une politique d'admission qui vérifie les signatures peut-elle bloquer le cluster en cas de panne du contrôleur ?
6. Quels contrôles empêchent une image d'un registre public non approuvé d'être exécutée ?
7. Pourquoi `kubesec` ou `kube-linter` ne suffisent-ils pas à sécuriser le cluster ?

<details>
<summary>Réponses</summary>

1. Un tag est mutable : le registre peut pointer vers une image différente à tout moment, sans changement de manifeste. Utilisez un digest `image@sha256:...` verrouillé, mis à jour par un pipeline contrôlé et signé.
2. La SBOM inventorie composants et versions pour l'inventaire, la réponse à incident et le scan de vulnérabilités. Elle ne prouve pas l'absence de code malveillant ni l'intégrité de l'image ; elle doit être signée/associée au digest et complétée par la signature et les contrôles d'admission.
3. La signature prouve que l'artefact a été signé par une identité (et que le digest n'a pas changé). La provenance décrit l'origine et le processus de build (dépôt, commit, workflow, builder) ; elle peut être signée et liée au niveau SLSA.
4. Keyless s'appuie sur une identité OIDC obturée par Sigstore (Fulcio/Rekor) pour signer à la place d'une clé statique. À la vérification, il faut exiger l'identité (`--certificate-identity`) et l'émetteur (`--certificate-oidc-issuer`) attendus, sinon n'importe quelle identité valide pourrait signer.
5. Si le webhook de vérification est indisponible et que `failurePolicy: Fail`, l'admission refuse les créations (souvent les Pods système aussi). Il faut HA, timeouts, mise en cache, et exemptions très contrôlées pour les composants système.
6. Une politique d'admission qui whitelist les registres (préfixe ou domaine), exigeant un digest et/ou une signature ; un miroir interne des images approuvées ; un pare-feu sortant des nœuds limité au registre ; la revue des manifestes.
7. Ce sont des analyses statiques de motifs : elles ne voient pas les vulnérabilités de l'image à l'exécution, les secrets dynamiques, les comportements runtime, les politiques réseau effectives, ni les erreurs d'admission. Elles doivent être combinées à l'admission, au scan d'images, à la signature, aux politiques réseau et au runtime security.
</details>
<!-- DETAIL:FIN -->
