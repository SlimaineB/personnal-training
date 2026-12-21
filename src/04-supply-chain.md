# Module 5 — Supply chain : SBOM, VEX, provenance et signature

> **Objectifs**
>
> - Choisir un format et une stratégie SBOM adaptés (CycloneDX, SPDX), et distinguer SBOM, VEX, provenance, signature et attestation.
> - Générer, stocker, signer et interroger des SBOM à l'échelle ; les rendre utiles en cas de nouvelle CVE.
> - Comprendre SLSA v1.2 (Build Track et Source Track) et savoir ce qu'un niveau garantit — et ne garantit pas.
> - Mettre en œuvre Sigstore/cosign en mode keyless, avec des politiques de vérification strictes côté consommateur.
> - Produire et exploiter des VEX sans fabriquer de fausse assurance.

**Durée** : 3 h · **Prérequis** : Module 4 · **TP associé** : TP 5.

## 5.1 Carte mentale des artefacts de confiance

| Artefact | Question à laquelle il répond | Exemple | Qui le produit |
|---|---|---|---|
| **SBOM** | De quoi est composé l'artefact ? | Liste de composants + relations, CycloneDX/SPDX | Générateur dans le build ou sur l'image |
| **AI-BOM / CBOM / HBOM** | Quels modèles/données, algorithmes crypto, composants matériels ? | CycloneDX ML-BOM, CBOM (1.7), HBOM | Build, inventaire crypto, fournisseur |
| **Provenance** | Qui a construit cet artefact, à partir de quel commit, avec quel workflow/builder ? | Attestation in-toto SLSA | Plateforme de build ou workflow |
| **Signature** | Qui a approuvé/émis cet artefact ou cette attestation ? | Signature cosign, certificat Fulcio, signature de paquet | Humain, job de release, plateforme |
| **Attestation** | Une déclaration signée et vérifiable | Provenance, SBOM attesté, VEX, résultat de scan | Build, sécurité, mainteneur |
| **VEX** | Cette vulnérabilité affecte-t-elle réellement ce produit ? | `not_affected`, `affected`, `fixed`, `under_investigation` | Éditeur / équipe produit |
| **SLSA** | Quel niveau de garantie sur la source et le build ? | Build L2-L3, Source L2-L4 | Évalué par la plateforme et vérifiable |

> **À retenir**
> SBOM ≠ sécurité. Un SBOM sans gestion continue des vulnérabilités, sans signature/vérification et sans décision de risque n'est qu'un fichier JSON de plus. La valeur vient de la boucle : **inventaire → détection → priorisation → décision (VEX) → remédiation → preuve**.

## 5.2 SBOM : formats, génération, qualité

### Formats en 2026

- **CycloneDX** : OWASP, normalisé **ECMA-424** (2ᵉ édition, décembre 2025 pour la version 1.7). La version stable **1.7** (octobre 2025) ajoute notamment la transparence cryptographique (CBOM), les citations, les brevets, les contraintes de distribution (TLP) et les composants externes. La version **2.0** a été annoncée le 5 août 2026 pour une sortie à l'automne 2026 avec ratification Ecma attendue en décembre : elle doit apporter des modèles de menace, des profils de confidentialité, le suivi de migration post-quantique par actif crypto, le comportement déclaré des agents de code et une échelle d'exploitabilité VEX à 8 niveaux. **À la date d'écriture (décembre 2026), 2.0 est encore en cours de finalisation** : construisez sur 1.7 et préparez la migration.
- **SPDX** : Linux Foundation, **3.0.1** (décembre 2024) comme version stable ; **3.1 RC1** publiée en janvier 2026 ; SPDX 3.0 est normalisée ISO/IEC 5962:2026. De nombreux outils (Syft, Trivy, BuildKit) écrivent encore du SPDX 2.3, ce qui est un piège d'interopérabilité. SPDX 3.0 n'est pas rétrocompatible avec 2.3 ; les profils (logiciel, sécurité, build, IA, données) sont plus riches.
- **Recommandation pratique** : choisissez un format principal selon votre écosystème et vos clients. Si vous vendez dans l'UE, le CRA n'impose pas de format nommé : un « format couramment utilisé et lisible par machine, couvrant au moins les dépendances de premier niveau ». Le BSI allemand (TR-03183-2 v2.1.0) accepte CycloneDX ≥ 1.6 ou SPDX ≥ 3.0.1 en JSON/XML. Un contrat client peut être plus strict : vérifiez la version demandée, car les convertisseurs perdent parfois des relations ou des champs.

### Génération

```bash
# SBOM d'un système de fichiers / dépôt (CycloneDX JSON)
syft scan dir:. -o cyclonedx-json=sbom.cdx.json

# SBOM d'une image référencée par digest (ce qui est réellement publié)
syft scan "registry:ghcr.io/acme/app@${DIGEST}" -o cyclonedx-json=sbom.cdx.json

# Scan de vulnérabilités à partir du SBOM (sans re-scanner l'image)
grype "sbom:sbom.cdx.json" --fail-on high

# Trivy peut aussi produire un SBOM et scanner une image
trivy image --format cyclonedx --output sbom.cdx.json "ghcr.io/acme/app@${DIGEST}"
```

**Règles de qualité** (inspirées des minimums CISA 2026 / NTIA et du guide ENISA d'octobre 2026) :

- **Périmètre** : le SBOM décrit l'artefact **livré** (image, binaire, paquet), pas seulement le dépôt Git. Il inclut les dépendances transitives et les composants ajoutés par l'image de base.
- **Identifiants** : `purl` au minimum, `CPE` quand c'est pertinent, noms et versions exacts, fournisseur.
- **Relations** : graphe de dépendances (qui dépend de qui), pas une simple liste à plat.
- **Intégrité** : hashes des composants lorsque disponibles, horodatage, outil et version du générateur.
- **Licences** : déclarées et, quand c'est possible, conclues.
- **Signature** : le SBOM est lui-même un artefact à signer/attester (attestation cosign, attestation GitHub, referrer OCI).
- **Stockage et rétention** : conserver les SBOM au moins aussi longtemps que les versions supportées (CRA : période de support définie par le fabricant) ; les stocker dans un dépôt interrogeable avec l'identité de l'artefact.

### Exploiter un SBOM dans la vraie vie

1. **Une nouvelle CVE tombe.** Vous interrogez votre inventaire (Dependency-Track, GUAC, entrepôt interne, SIEM) : quels produits, versions, environnements et clients sont concernés ? Vous obtenez la liste en minutes, pas en jours.
2. **Prioriser** avec l'exposition réelle : l'artefact est-il déployé ? le composant est-il joignable ? la fonction vulnérable est-elle appelée ? (voir Module 1)
3. **Décider** : corriger, atténuer, ou documenter un VEX `not_affected` avec justification (composant absent du runtime, fonction non appelée, mitigation).
4. **Prouver** : conserver le SBOM, le VEX signé, le ticket et la preuve de remédiation. C'est ce qu'un client ou un régulateur demandera dans le cadre du CRA, de NIS2 ou de DORA.

> **Piège**
> Stocker des SBOM sans les relier aux artefacts déployés crée un cimetière de fichiers. Le minimum viable est : identifiant de l'image par digest, SBOM signé attaché dans le registre, indexation dans un outil qui surveille les nouvelles vulnérabilités et alerte les propriétaires.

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

**Bonnes pratiques VEX** :

- Un VEX est une **déclaration de responsabilité** : il doit être signé (cosign attestation, signature OpenVEX) et traçable jusqu'à l'analyse qui le fonde.
- Ne déclarez `not_affected` que sur la base d'une preuve : analyse d'atteignabilité, configuration, absence du composant, test reproductible. Les scanners peuvent générer des VEX automatiques pour les faux positifs, mais leur sortie doit être revue avant diffusion.
- Liez le VEX au **digest** de l'artefact et à la version du produit ; un correctif ou un changement de configuration invalide l'analyse.
- En interne, le VEX sert surtout à **réduire le bruit** et à concentrer les SLA sur ce qui est réellement exploitable. En externe (clients, CRA), il démontre une gestion mature des vulnérabilités.
- Attention : un VEX `not_affected` ne protège pas juridiquement si l'analyse est fausse. Documentez la méthode, la date, l'auteur et la portée.

## 5.4 SLSA v1.2 : ce que garantissent les niveaux

SLSA (*Supply-chain Levels for Software Artifacts*) est un référentiel de garanties sur la **source** et le **build**. La version **v1.2** (novembre 2025) est courante ; elle est rétrocompatible avec v1.1 et introduit le **Source Track** aux côtés du **Build Track**. Les travaux continuent sur un *Build Environment Track* et un *Dependency Track*, non encore intégrés à la spécification.

### Build Track (L0-L3)

| Niveau | Exigence | Ce que cela protège | Ce que cela ne protège pas |
|---|---|---|---|
| **Build L0** | Aucune garantie | — | Tout |
| **L1** | La provenance existe et décrit le build | Erreurs de documentation, traçabilité | Falsification de la provenance, code malveillant |
| **L2** | Provenance **signée** par une plateforme de build hébergée | Altération de la provenance **après** le build | Compromission du build lui-même, fork malveillant exécuté dans le workflow |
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

> **Piège — provenance et build sain**
> TanStack (mai 2026), AsyncAPI (juillet 2026) et LiteLLM (octobre 2026) ont montré que des paquets publiés avec une provenance **valide** peuvent contenir du code malveillant : le workflow de release lui-même a été détourné (PR privilégiée, cache empoisonné, jeton d'un mainteneur, dépôt factice). SLSA L2 prouve la signature de la provenance, pas la propreté du build. Pour s'en rapprocher, il faut l'isolation L3, des workflows verrouillés, l'absence de code non fiable dans le contexte de release, et la vérification par le consommateur.

## 5.5 Signer et vérifier avec Sigstore

**Sigstore** fournit une infrastructure de signature sans gestion de clés de longue durée : le client obtient un certificat éphémère lié à une identité OIDC via **Fulcio**, enregistre la signature dans un journal de transparence (**Rekor**), et peut horodater via une autorité de timestamp. Le *trust root* est distribué via TUF. Pour un usage privé, une instance Sigstore privée ou une signature avec clé gérée dans KMS/HSM reste possible.

```bash
# Signature keyless d'une image par digest (dans un job avec id-token: write)
cosign sign --yes "ghcr.io/acme/app@${DIGEST}"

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
gh attestation verify oci://ghcr.io/acme/app:${VERSION} --repo acme/app
```

**Politique de vérification : les cinq contrôles** :

1. **Identité** : le certificat ou la clé correspond à une identité attendue (workflow, dépôt, branche/tag, environnement), via une expression précise et l'émetteur OIDC correct.
2. **Artefact** : la vérification porte sur le **digest**, pas sur un tag mobile.
3. **Provenance** : le builder, le dépôt source et la référence correspondent à ce qui est autorisé ; pas seulement « une signature existe ».
4. **Contenu** : le SBOM est présent, la politique de vulnérabilités est respectée, le VEX éventuel est valide.
5. **Application** : la vérification est **imposée** au déploiement (admission Kubernetes, politique de registre, contrôle avant `docker pull`/`helm install`), pas seulement affichée dans un tableau de bord.

> **Piège**
> Vérifier uniquement `cosign verify` sans `--certificate-identity` ni `--certificate-oidc-issuer` revient à accepter la signature de n'importe quelle identité Sigstore publique. De même, `--certificate-identity-regexp '.*'` annule la garantie d'identité. Écrivez la politique comme un test et faites-la relire.

**Intégrité des mises à jour** : au-delà des artefacts, pensez **TUF** (The Update Framework) pour la distribution des mises à jour logicielles (résistance à la substitution de clés et au rollback), et aux mécanismes de mise à jour sécurisée de vos agents, opérateurs Kubernetes et images système.

## 5.6 TP 5 — De l'image au consommateur qui vérifie

**Objectif** : produire une chaîne complète SBOM → signature → attestation → vérification → décision, et constater l'échec d'une vérification en cas de substitution.

**Prérequis** : un registre local (par exemple `registry:2` sur `localhost:5000`) ou GHCR avec un dépôt de test, `syft`, `grype`, `cosign`, `crane` (optionnel), `kind`/`k3d` pour l'étape d'admission.

**Étapes** :

1. Construisez une petite image applicative. Générez son SBOM avec Syft au format CycloneDX 1.7 JSON et scannez-le avec Grype.
2. Poussez l'image, puis signez et attestez par **digest** (en local, `cosign sign --yes --key cosign.key` ou keyless sur un dépôt de test GitHub). Vérifiez avec les contraintes d'identité adaptées.
3. Choisissez une vulnérabilité non exploitable dans votre image (ou simulez-en une avec une dépendance de test). Rédigez un VEX OpenVEX `not_affected` justifié, signez-le (`cosign attest --predicate vex.json --type openvex`), et vérifiez l'attestation.
4. **Test négatif** : modifiez un octet de l'image ou reconstruisez une image avec le même tag et un contenu différent. Montrez que la vérification par digest/signature échoue, alors qu'un déploiement par tag mobile aurait accepté le contenu modifié.
5. Rédigez une politique de vérification (en français ou en Rego/YAML) : identité autorisée, builder, dépôt, présence du SBOM, aucune vulnérabilité critique KEV non couverte par un VEX. Vous la mettrez en œuvre dans Kyverno au Module 6.
6. Documentez la boucle de gestion : quand une nouvelle CVE est publiée, comment retrouvez-vous les images affectées et en combien de temps ?

**Critères de réussite** : signature sur digest uniquement ; vérification avec identité et émetteur explicites ; SBOM et VEX attachés et signés ; test négatif concluant ; politique écrite et testable ; procédure de recherche d'impact en cas de CVE.

> **À retenir**
> - **SBOM = inventaire** ; **VEX = décision d'exploitabilité** ; **provenance = origine et processus** ; **signature = authenticité** ; **SLSA = niveau de garantie vérifiable**.
> - Signez et vérifiez **par digest**, avec une politique d'identité stricte, et **imposez la vérification** à l'admission.
> - Une provenance valide ne prouve pas un build sain : la sécurité du workflow et l'isolation du build restent la priorité.
