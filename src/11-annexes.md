# Annexe A : Glossaire

<!-- ESSENTIEL:DEBUT -->
## En bref

- **CRA** : page ENISA *Cyber Resilience Act*, Commission européenne (DG CONNECT), plateforme unique de signalement, normes harmonisées et avis techniques.
- **NIS2** : loi nationale de transposition, CSIRT national, avis du groupe de coopération NIS.
- **DORA** : RTS/ITS publiés au Journal officiel (signalement, gestion du risque tiers, TLPT), listes d'entités et de prestataires critiques.
- **AI Act** : Bureau européen de l'IA, codes de pratique GPAI, AI Omnibus.
- **Technique** : avis GitHub *Actions security* (lockfiles, immutable releases, attestations), blogs OWASP, OpenSSF (SLSA, Scorecard), CycloneDX/SPDX, NIST, CISA KEV/EPSS, ENISA.
- **Menaces** : avis de sécurité des registres (npm, PyPI, crates.io, Go), bases OpenSSF *malicious packages*, publications des éditeurs de scanners, rapports d'incidents majeurs. Cochez chaque point : **Oui** (preuve disponible), **Partiel** (mesure en cours), **Non** (écart), **N/A**. Chaque « Non » doit devenir une action avec propriétaire et date.

## Parcours du chapitre

- B.1 Échéances réglementaires et normatives
- B.2 Jalons cryptographiques (post-quantique)
- B.3 Sources de veille à suivre
- Identités et secrets (1-8)
- Code et dépendances (9-16)
- CI/CD et build (17-24)
- Supply chain et artefacts (25-30)
- Conteneurs et Kubernetes (31-38)
- Cloud et IaC (39-44)
- Runtime, détection et réponse (45-50)
- IA et agents (51-54)
- Gouvernance, conformité et résilience (55-60)
- D.1 Workflow de build durci (GitHub Actions)
- D.2 Politique Kyverno : vérification d'image keyless
- D.3 Politique Conftest (Rego v1)
- D.4 Socle Terraform : backend chiffré et verrouillé
- D.5 Fichier `security.txt` (RFC 9116)
- E.1 Canvas de modèle de menace (1 page)
- E.2 Registre des exceptions
- E.3 Post-mortem sans blâme (structure)
- E.4 Politique de divulgation coordonnée (résumé publiable)
- E.5 Matrice de notification d'incident (à remplir avant incident)
- E.6 Fiche agent IA / AI-BOM
- Réglementation et institutions
- Référentiels et spécifications
- Outils cités
- G.1 Corrigés des travaux pratiques
- G.2 Corrigé de l'examen final
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
| Terme | Définition |
|---|---|
| **Admission controller** | Composant Kubernetes qui intercepte les créations/modifications de ressources et accepte, refuse ou mute selon des politiques (Kyverno, OPA Gatekeeper, ValidatingAdmissionPolicy). |
| **AI-BOM** | Inventaire d'un système d'IA : modèles, versions, hashes, jeux de données, dépendances, outils, prompts, fournisseurs. Peut être représenté en CycloneDX ML-BOM. |
| **Attestation** | Déclaration signée et vérifiable sur un artefact (provenance de build, résultats de tests, SBOM). Format courant : in-toto Statement + DSSE. |
| **CRA** | *Cyber Resilience Act* : Règlement (UE) 2024/2847 sur la cybersécurité des produits avec éléments numériques. |
| **CBOM** | *Cryptography Bill of Materials*, inventaire des algorithmes, clés, certificats et bibliothèques cryptographiques ; support CycloneDX. |
| **CVD** | *Coordinated Vulnerability Disclosure*, divulgation coordonnée des vulnérabilités (ISO/IEC 29147 et 30111). |
| **DORA** | Deux usages : *DevOps Research and Assessment* (métriques de livraison) et *Digital Operational Resilience Act* (Règlement (UE) 2022/2554). Le contexte lève l'ambiguïté. |
| **DSOMM** | *DevSecOps Maturity Model* de l'OWASP, modèle de maturité orienté pratiques. |
| **EPSS** | *Exploit Prediction Scoring System*, probabilité d'exploitation d'une CVE dans les 30 jours. |
| **Fulcio / Rekor** | Autorité de certification éphémère et journal de transparence de Sigstore pour la signature keyless. |
| **In-toto** | Cadre d'attestations de chaîne d'approvisionnement (layout, statements, liens). |
| **KEV** | *Known Exploited Vulnerabilities*, catalogue CISA des vulnérabilités activement exploitées. |
| **Kyverno / OPA** | Moteurs de politiques pour Kubernetes ; OPA utilise Rego, Kyverno des ressources Kubernetes et du CEL/JMESPath. |
| **MCP** | *Model Context Protocol*, protocole d'accès à des outils et ressources pour applications LLM. Chaque serveur MCP est une dépendance et une identité. |
| **NHI** | *Non-Human Identity*, identité de charge de travail, de service, de bot, d'agent ou de pipeline. |
| **OIDC** | *OpenID Connect*, fédération d'identité utilisée pour obtenir des identifiants cloud temporaires depuis la CI (trust policies sur `sub`, `aud`). |
| **PDP / PEP** | *Policy Decision Point* / *Policy Enforcement Point*, composants qui décident et appliquent une politique (par exemple entre un agent et ses outils). |
| **PQC** | *Post-Quantum Cryptography*, algorithmes résistants aux ordinateurs quantiques (ML-KEM, ML-DSA, SLH-DSA). |
| **Provenance** | Attestation décrivant comment un artefact a été construit (dépôt, commit, workflow, builder, paramètres). |
| **PSIRT** | *Product Security Incident Response Team*, équipe de réponse aux incidents de sécurité produit. |
| **SLSA** | *Supply-chain Levels for Software Artifacts*, niveaux de garantie pour le build (L1-L3) et la source (L1-L4) en v1.2. |
| **SBOM** | *Software Bill of Materials*, inventaire des composants d'un logiciel (CycloneDX, SPDX). |
| **Sigstore / cosign** | Ensemble d'outils de signature et vérification keyless (Fulcio, Rekor) ; `cosign` signe images, attestations, SBOM. |
| **SPIFFE / SPIRE** | Identité cryptographique de charge de travail (SVID) indépendante du réseau et du cloud. |
| **SSVC** | *Stakeholder-Specific Vulnerability Categorization* (CISA), arbre de décision Act/Attend/Track. |
| **STRIDE** | Taxonomie de menaces : Spoofing, Tampering, Repudiation, Information disclosure, Denial of service, Elevation of privilege. |
| **VEX** | *Vulnerability Exploitability eXchange*, document indiquant si un produit est affecté par une vulnérabilité (OpenVEX, CSAF VEX, CycloneDX VEX). |
| **Workload identity** | Identité cloud/Kubernetes attribuée à une charge de travail (IRSA, Azure Workload Identity, GCP Workload Identity Federation, SPIFFE) pour obtenir des jetons temporaires. |

# Annexe B : Échéances 2026-2028 et veille

## B.1 Échéances réglementaires et normatives

| Date | Échéance | Cadre |
|---|---|---|
| 17 janv. 2025 | Application de DORA | DORA |
| 12 mars 2025 | Application des RTS de signalement d'incidents (Règlement délégué (UE) 2025/301) | DORA |
| 2 août 2025 | Obligations pour les modèles d'IA à usage général | AI Act |
| 30 mai 2025 | Publication d'OWASP ASVS 5.0.0 | Référentiel |
| 31 mars 2025 | Toutes les exigences futures-datées applicables | PCI DSS 4.0.1 |
| 24 nov. 2025 | SLSA v1.2 (Source Track L1-L4, Build Track) | Référentiel |
| 10 déc. 2025 | OWASP Top 10 for Agentic Applications 2026 | Référentiel |
| 10 déc. 2024 | Entrée en vigueur du CRA | CRA |
| 11 juin 2026 | Applicabilité des dispositions sur les organismes d'évaluation de la conformité | CRA |
| 11 sept. 2026 | Obligations de signalement des vulnérabilités exploitées et incidents graves (24 h / 72 h / 14 jours ou 1 mois) | CRA |
| 2 août 2026 | Application générale, transparence (art. 50) et pouvoirs d'exécution ; obligations GPAI déjà en vigueur | AI Act |
| 27 juil. 2026 | Entrée en vigueur de l'AI Omnibus (Règlement (UE) 2026/1744) | AI Act |
| 2 déc. 2026 | Nouvelles interdictions ; marquage des contenus synthétiques pour les systèmes déjà sur le marché | AI Act |
| 11 déc. 2027 | Application complète du CRA ; obligations de signalement des stewards open source | CRA |
| 2 déc. 2027 | Systèmes d'IA à haut risque de l'annexe III | AI Act |
| 2 août 2028 | Systèmes d'IA à haut risque intégrés à des produits réglementés (annexe I) | AI Act |
| 2 août 2030 | Certains systèmes d'IA à haut risque utilisés par des autorités publiques | AI Act |

> **Conformité : NIS2**
> La transposition nationale varie selon les États membres (24 sur 27 avaient une loi en vigueur à la mi-décembre 2026 selon les décomptes publics). Vérifiez la loi nationale applicable, l'autorité compétente et le CSIRT de l'État membre concerné. Le paquet de simplification proposé en janvier 2026 peut modifier certaines obligations et délais : suivez les textes adoptés.

## B.2 Jalons cryptographiques (post-quantique)

| Date / horizon | Jalon | Source |
|---|---|---|
| Août 2024 | FIPS 203 (ML-KEM), FIPS 204 (ML-DSA), FIPS 205 (SLH-DSA) | NIST |
| 2026 | Inventaire cryptographique (CBOM) et agilité ; pilotes hybrides (X25519 + ML-KEM-768) | Bonne pratique |
| 1ᵉʳ janv. 2027 | Nouvelles acquisitions de systèmes de sécurité nationale américains devant prendre en charge la PQC (CNSA 2.0) | NSA |
| 19 mars 2027 | Éléments minimaux de CBOM attendus (EO 14412) | CISA/NIST |
| 2027 | ANSSI : exigences PQC attendues pour l'entrée en qualification des produits | ANSSI |
| 2028 / 2031 / 2035 | Jalons NCSC (migration prioritaire / nouvelles exigences / fin de transition) | NCSC |
| 2030 | Dépréciation NIST des algorithmes classiques (RSA, ECDSA, ECDH…) ; ANSSI : achats sans PQC raisonnable déconseillés | NIST IR 8547 / ANSSI |
| 2030 / 2033 | CNSA 2.0 : exclusivité PQC / transition complète | NSA |
| 2035 | Interdiction NIST des algorithmes classiques | NIST IR 8547 |

## B.3 Sources de veille à suivre

- **CRA** : page ENISA *Cyber Resilience Act*, Commission européenne (DG CONNECT), plateforme unique de signalement, normes harmonisées et avis techniques.
- **NIS2** : loi nationale de transposition, CSIRT national, avis du groupe de coopération NIS.
- **DORA** : RTS/ITS publiés au Journal officiel (signalement, gestion du risque tiers, TLPT), listes d'entités et de prestataires critiques.
- **AI Act** : Bureau européen de l'IA, codes de pratique GPAI, AI Omnibus.
- **Technique** : avis GitHub *Actions security* (lockfiles, immutable releases, attestations), blogs OWASP, OpenSSF (SLSA, Scorecard), CycloneDX/SPDX, NIST, CISA KEV/EPSS, ENISA.
- **Menaces** : avis de sécurité des registres (npm, PyPI, crates.io, Go), bases OpenSSF *malicious packages*, publications des éditeurs de scanners, rapports d'incidents majeurs.

# Annexe C : Checklist d'audit en 60 points

Cochez chaque point : **Oui** (preuve disponible), **Partiel** (mesure en cours), **Non** (écart), **N/A**. Chaque « Non » doit devenir une action avec propriétaire et date.

## Identités et secrets (1-8)

1. ☐ MFA/passkeys obligatoires sur SCM, cloud, registre et fournisseur d'identité, avec révocation des sessions.
2. ☐ Aucun secret statique cloud longue durée : fédération OIDC/workload identity depuis la CI et le runtime.
3. ☐ Permissions des workflows définies par défaut à vide et élargies explicitement par job (`permissions: {}`).
4. ☐ `GITHUB_TOKEN`/jetons CI à durée courte, aucune permission d'écriture sur les jobs exposés à du code non fiable.
5. ☐ Secrets stockés dans un coffre (Vault/OpenBao, Secrets Manager) avec rotation et journal d'accès.
6. ☐ Revues trimestrielles des accès privilégiés (humains et non humains) et inventaire des NHI.
7. ☐ Aucun jeton de publication de paquet ou d'accès au registre dans les variables d'environnement des PR.
8. ☐ Secrets absents des images, logs, artefacts et historiques ; procédure de réponse à fuite testée.

## Code et dépendances (9-16)

9. ☐ Règles de branche : revue obligatoire, approbations distinctes, historique linéaire, force-push interdit.
10. ☐ Protection des workflows et des fichiers de configuration CI (CODEOWNERS, environnements protégés).
11. ☐ SAST intégré à la PR avec seuils fondés sur le risque (pas uniquement le score CVSS).
12. ☐ SCA sur toutes les dépendances directes et transitives, avec lockfiles versionnés et vérification d'intégrité.
13. ☐ Délai d'adoption (*cooldown*) et politique de curation des paquets configurés dans le gestionnaire de dépendances.
14. ☐ Détection de secrets en pré-commit, push et CI, avec rapport et procédure de rotation.
15. ☐ Revue de code de sécurité (autorisation par objet, injections, secrets, crypto, désérialisation, IA).
16. ☐ Politique d'usage des assistants et agents de code (données autorisées, revue humaine, pas de secrets).

## CI/CD et build (17-24)

17. ☐ Actions et images tierces épinglées au SHA complet/digest ; dépendances de workflow verrouillées (`actions.lock`).
18. ☐ Politique « Require lockfile » ou équivalent activée sur les dépôts critiques.
19. ☐ Aucun `pull_request_target` avec checkout du code du fork ; workflows PR sans secrets ni écriture.
20. ☐ Runners éphémères et isolés ; pas de runner auto-hébergé persistant exposé aux PR publiques.
21. ☐ Cache CI cloisonné : pas d'écriture partagée entre PR non fiables et branches protégées.
22. ☐ Build reproductible et isolé, sans accès réseau inutile ; séparation build / release / publication.
23. ☐ Attestation de provenance générée et signée à chaque build ; métadonnées liées au commit et au workflow.
24. ☐ Aucune reconstruction par environnement : promotion par digest ; signatures et provenance vérifiées au déploiement.

## Supply chain et artefacts (25-30)

25. ☐ SBOM généré à chaque release (CycloneDX ou SPDX), signé et archivé par digest.
26. ☐ Politique de vulnérabilités documentée : sources, priorisation (KEV, EPSS, atteignabilité), SLA, exceptions.
27. ☐ VEX produit pour les vulnérabilités non affectées ou mitigées, avec justification et date de révision.
28. ☐ Registre privé immuable ; suppression/remplacement de tags restreint et journalisé ; quarantaine.
29. ☐ Vérification de signature et de provenance à l'admission (Kubernetes, registre, runtime), en `Enforce`.
30. ☐ Inventaire des fournisseurs et des paquets critiques ; OpenSSF Scorecard ou évaluation équivalente suivie.

## Conteneurs et Kubernetes (31-38)

31. ☐ Images minimales, multi-étapes, non-root, sans gestionnaire de paquets ni shell inutile, épinglées par digest.
32. ☐ Analyse de vulnérabilités et de secrets des images à chaque build ; base d'images maintenue et rafraîchie.
33. ☐ Pod Security Admission `restricted` (ou équivalent) actif ; `allowPrivilegeEscalation: false`, `seccompProfile: RuntimeDefault`, capacités supprimées.
34. ☐ Politiques d'admission en `Enforce` : registres autorisés, vérification d'image, labels, limites de ressources.
35. ☐ RBAC à privilèges minimaux ; aucun ClusterRole `cluster-admin` pour les workloads ; secrets chiffrés au repos.
36. ☐ NetworkPolicy par défaut en refus, avec CNI compatible ; flux nécessaires explicitement autorisés.
37. ☐ Comptes de service sans montage automatique de jeton (`automountServiceAccountToken: false` sauf besoin).
38. ☐ Détection runtime déployée (Falco/Tetragon) avec règles adaptées et alertes routées vers un runbook.

## Cloud et IaC (39-44)

39. ☐ Aucun utilisateur/clé d'accès statique pour les pipelines et workloads ; rôles assumables par OIDC avec conditions strictes.
40. ☐ Analyse IaC (Checkov/Trivy config/Conftest) dans la PR avec politiques de refus sur les ressources critiques.
41. ☐ État Terraform chiffré, verrouillé, sauvegardé ; accès au backend restreint.
42. ☐ Journalisation cloud et SCM exportée vers un compte/système de journaux isolé et immuable.
43. ☐ Politiques de garde (SCP/Organization Policies) bloquant les configurations les plus dangereuses.
44. ☐ Inventaire cryptographique (CBOM) et plan de migration post-quantique pour les flux exposés.

## Runtime, détection et réponse (45-50)

45. ☐ Les journaux critiques (SCM, CI, registre, cloud, Kubernetes) sont corrélables avec un temps commun.
46. ☐ Détections comportementales revues, versionnées et testées ; alertes critiques avec propriétaire et runbook.
47. ☐ Playbooks pour secret fuité, jeton CI volé, paquet malveillant, image compromise ; exercice sur table annuel réalisé.
48. ☐ Rôles de crise définis, canaux hors bande disponibles, contact CSIRT/ENISA et autorité compétente identifiés.
49. ☐ Procédure de notification alignée sur NIS2/CRA/DORA/RGPD (délais, contenus, approbateurs), testée à blanc.
50. ☐ Sauvegardes chiffrées et immuables, restauration testée ; reconstruction de la CI et des clusters documentée.

## IA et agents (51-54)

51. ☐ Inventaire des systèmes d'IA, agents, serveurs MCP, outils et identités associées (AI-BOM/agent registry).
52. ☐ Point d'application des politiques entre modèle et outils ; moindre agence, approbations humaines, sorties validées.
53. ☐ Agents en bac à sable sans secrets, egress filtré, identité propre et jetons courts par outil.
54. ☐ Politique d'usage de l'IA (données, outils approuvés, rétention), évaluations adversariales et revue réglementaire AI Act.

## Gouvernance, conformité et résilience (55-60)

55. ☐ Inventaire des produits avec éléments numériques, période de support et propriétaire ; documentation technique CRA.
56. ☐ Politique de divulgation coordonnée publiée (`security.txt`), contact testé, avis de sécurité émis.
57. ☐ Matrice contrôle → preuve → propriétaire → fréquence, avec preuves collectées automatiquement.
58. ☐ Registre des exceptions à jour, aucune exception expirée, réexamen mensuel en comité.
59. ☐ Registre des tiers critiques et due diligence (SBOM, attestations, clauses d'incident, réversibilité).
60. ☐ Indicateurs de risque et de capacité de réponse présentés à la direction, décisions et ressources tracées.

# Annexe D : Snippets réutilisables

## D.1 Workflow de build durci (GitHub Actions)

```yaml
name: build-and-attest
on:
  push:
    branches: [main]
  workflow_dispatch:

permissions: {}

concurrency:
  group: build-${{ github.ref }}
  cancel-in-progress: true

jobs:
  build:
    runs-on: ubuntu-24.04
    permissions:
      contents: read
      id-token: write        # OIDC pour cosign et l'attestation
      attestations: write
      packages: write
    env:
      IMAGE: ghcr.io/${{ github.repository }}
    steps:
      - uses: actions/checkout@<sha-epingle>
        with:
          persist-credentials: false

      - name: Installer Syft
        uses: anchore/sbom-action/download-syft@<sha-epingle>

      - name: Installer Trivy
        uses: aquasecurity/setup-trivy@<sha-epingle>

      - name: Installer cosign
        uses: sigstore/cosign-installer@<sha-epingle>

      - name: Build local
        run: docker build -t "$IMAGE:local" .

      - name: SBOM et scan
        run: |
          syft "$IMAGE:local" -o cyclonedx-json=sbom.cdx.json
          trivy image --exit-code 1 --severity CRITICAL,HIGH "$IMAGE:local"

      - name: Connexion à GHCR
        uses: docker/login-action@<sha-epingle>
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}

      - name: Push et capture du digest
        id: push
        run: |
          docker tag "$IMAGE:local" "$IMAGE:${GITHUB_SHA}"
          docker push "$IMAGE:${GITHUB_SHA}"
          digest=$(docker inspect --format='{{index .RepoDigests 0}}' "$IMAGE:${GITHUB_SHA}" | cut -d@ -f2)
          echo "digest=$digest" >> "$GITHUB_OUTPUT"

      - name: Attestation de provenance
        uses: actions/attest-build-provenance@<sha-epingle>
        with:
          subject-name: ${{ env.IMAGE }}
          subject-digest: ${{ steps.push.outputs.digest }}

      - name: Signature keyless
        run: cosign sign --yes "$IMAGE@${{ steps.push.outputs.digest }}"

      - name: Vérification (exemple)
        run: |
          cosign verify "$IMAGE@${{ steps.push.outputs.digest }}" \
            --certificate-identity-regexp="^https://github.com/${{ github.repository }}/.github/workflows/.+@refs/heads/main$" \
            --certificate-oidc-issuer="https://token.actions.githubusercontent.com"
          gh attestation verify "oci://$IMAGE@${{ steps.push.outputs.digest }}" --repo "$GITHUB_REPOSITORY"
```

Remarques : remplacez chaque `<sha-epingle>` par un commit complet, y compris pour les actions d'installation et de connexion. Le digest est capturé après le push puis utilisé pour l'attestation, la signature et la vérification ; n'exécutez jamais ce workflow sur du code de fork avec des secrets.

## D.2 Politique Kyverno : vérification d'image keyless

```yaml
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: verify-images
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
        - imageReferences:
            - "ghcr.io/acme/*"
          attestors:
            - entries:
                - keyless:
                    subject: "https://github.com/acme/*/.github/workflows/release.yml@refs/tags/*"
                    issuer: "https://token.actions.githubusercontent.com"
                    rekor:
                      url: https://rekor.sigstore.dev
```

## D.3 Politique Conftest (Rego v1)

```rego
package terraform.authz

deny contains msg if {
	some rc in input.resource_changes
	rc.type == "aws_s3_bucket"
	not rc.change.after.versioning[0].enabled
	msg := sprintf("Le versioning S3 doit être activé sur %s", [rc.address])
}

deny contains msg if {
	some rc in input.resource_changes
	rc.type == "aws_security_group_rule"
	rc.change.after.type == "ingress"
	some cidr in rc.change.after.cidr_blocks
	cidr == "0.0.0.0/0"
	rc.change.after.from_port <= 22
	rc.change.after.to_port >= 22
	msg := sprintf("SSH ouvert sur Internet : %s", [rc.address])
}
```

## D.4 Socle Terraform : backend chiffré et verrouillé

```hcl
terraform {
  required_version = ">= 1.10"
  backend "s3" {
    bucket       = "acme-tfstate-prod"
    key          = "platform/network/terraform.tfstate"
    region       = "eu-west-3"
    encrypt      = true
    kms_key_id   = "arn:aws:kms:eu-west-3:111122223333:key/<id>"
    use_lockfile = true
    # Alternative pour Terraform < 1.10 : remplacez use_lockfile par
    # dynamodb_table = "acme-tfstate-lock" (ne configurez pas les deux).
  }
}
```

## D.5 Fichier `security.txt` (RFC 9116)

```text
Contact: mailto:security@acme.example
Contact: https://acme.example/security/report
Expires: 2027-06-30T23:59:59Z
Encryption: https://acme.example/security/pgp-key.txt
Preferred-Languages: fr, en
Canonical: https://acme.example/.well-known/security.txt
Policy: https://acme.example/security/policy
Acknowledgments: https://acme.example/security/thanks
```

# Annexe E : Modèles prêts à l'emploi

## E.1 Canvas de modèle de menace (1 page)

| Rubrique | Contenu |
|---|---|
| Système / périmètre | Nom, environnements, propriétaire, date, participants |
| Actifs critiques | Code, identités, jetons de publication, images, SBOM, données, secrets |
| Acteurs | Développeurs, plateforme, sécurité, fournisseurs, mainteneurs OSS, agents IA, insider |
| Flux et frontières | Diagramme en 6 zones (poste, SCM, CI, registre, déploiement/runtime, tiers) |
| Menaces (STRIDE) | 10 risques maximum, avec zone et frontière |
| Contrôles existants | Préventifs, détectifs, correctifs ; efficacité observée |
| Contrôles cibles | Description, propriétaire, effort, échéance |
| Preuves | Où et comment vérifier que le contrôle fonctionne |
| Décisions | 3 actions à 30 jours, risques acceptés, date de revue |

## E.2 Registre des exceptions

| Champ | Exemple |
|---|---|
| ID | EXC-2026-014 |
| Vulnérabilité / contrôle | CVE-2026-XXXXX (composant `foo` 2.3.1) |
| Actif et exposition | API interne, non joignable depuis Internet |
| Justification | Fonction vulnérable non appelée ; preuves : analyse d'atteignabilité |
| Mitigation compensatoire | WAF, désactivation de la route, réseau restreint |
| Risque résiduel | Faible, réévaluation au prochain changement majeur |
| Approbateur | CISO (nommée, délégation tracée) |
| Date d'expiration | 2026-12-31 |
| Réexamen | Mensuel en comité sécurité |
| Statut | Ouverte / Fermée / Expirée |

## E.3 Post-mortem sans blâme (structure)

1. **Résumé exécutif** : ce qui s'est passé, impact client et interne, durée, statut actuel.
2. **Chronologie horodatée** : détection, escalade, décisions, actions (source : journaux, chat, tickets).
3. **Cause racine et facteurs contributifs** : technique, organisationnel, processus (pas de noms de personnes).
4. **Efficacité des contrôles** : ce qui a détecté, ce qui a manqué, ce qui a ralenti.
5. **Impact réglementaire** : données personnelles, NIS2/CRA/DORA, notifications envoyées et horaires.
6. **Actions correctives** : contrôle, propriétaire, priorité, échéance, preuve de complétion.
7. **Apprentissages** : détections à ajouter, playbooks à mettre à jour, exercices à mener.

## E.4 Politique de divulgation coordonnée (résumé publiable)

- **Portée** : produits et services listés sur la page sécurité ; pas de tests sur les données d'autres clients ni de déni de service.
- **Contact** : `security@acme.example` et formulaire `security.txt` ; chiffrement disponible.
- **Engagement** : accusé de réception sous 2 jours ouvrés, première évaluation sous 10 jours ouvrés, point d'avancement régulier.
- **Délais** : correctif et avis coordonnés, généralement sous 90 jours ; publication conjointe possible plus tôt si exploitation active.
- **Reconnaissance** : crédit aux chercheurs (sauf demande contraire), pas de poursuites pour recherche de bonne foi.
- **Publication** : avis de sécurité (CSAF JSON et page HTML), VEX, SBOM par version.

## E.5 Matrice de notification d'incident (à remplir avant incident)

| Question | NIS2 | CRA | DORA | RGPD |
|---|---|---|---|---|
| Qui qualifie ? | Comité sécurité + DPO | PSIRT + direction | Comité des risques TIC | DPO + métier |
| Délais | 24 h / 72 h / 1 mois | 24 h / 72 h / 14 j ou 1 mois | 4 h après classification, ≤ 24 h ; +72 h ; +1 mois | 72 h |
| Canal | CSIRT/autorité nationale | Plateforme unique ENISA + CSIRT | Autorité compétente | CNIL/autorité |
| Modèle prêt | Gabarit dans l'outil d'incident | Gabarit dans l'outil d'incident | Gabarit dans l'outil d'incident | Registre des violations |
| Preuves à joindre | Chronologie, impact, mesures | Produit, versions, vulnérabilité, correctif | Classification, impact, services | Nature, données, mesures |

## E.6 Fiche agent IA / AI-BOM

| Rubrique | Contenu attendu |
|---|---|
| Identité | Nom, propriétaire, cas d'usage, périmètre, date de mise en service |
| Modèle | Fournisseur, nom, version/révision, hébergement, rétention des données, option d'entraînement |
| Prompts et politiques | Version, dépôt, revue, gestion des secrets (aucun) |
| Outils / MCP | Serveurs, versions, hashes, mainteneur, identité, portée, approbation requise |
| Données | Sources RAG, classification, isolation locataire, journalisation |
| Garde-fous | PDP/PEP, allowlist d'actions, limites, bac à sable, egress |
| Évaluations | Jeux de tests d'injection, résultats, date, seuils d'acceptation |
| Journalisation | Où sont conservés prompts, appels d'outils, décisions, coûts, durée |
| Conformité | Rôle AI Act, base légale RGPD, AIPD, inventaire des risques |
| Retrait | Procédure de désactivation, révocation des identifiants, conservation des journaux |

# Annexe F : Bibliographie et liens

## Réglementation et institutions

- CRA : Règlement (UE) 2024/2847 : https://eur-lex.europa.eu/eli/reg/2024/2847/oj
- NIS2 : Directive (UE) 2022/2555 : https://eur-lex.europa.eu/eli/dir/2022/2555/oj
- DORA : Règlement (UE) 2022/2554 : https://eur-lex.europa.eu/eli/reg/2022/2554/oj ; Règlement délégué (UE) 2025/301 : https://eur-lex.europa.eu/eli/reg_del/2025/301/oj
- AI Act : Règlement (UE) 2024/1689 : https://eur-lex.europa.eu/eli/reg/2024/1689/oj ; AI Omnibus : Règlement (UE) 2026/1744 : https://eur-lex.europa.eu/eli/reg/2026/1744/oj
- ENISA : Cyber Resilience Act : https://www.enisa.europa.eu/topics/cyber-resilience-act
- Commission européenne : CRA et politique de cybersécurité : https://digital-strategy.ec.europa.eu/en/policies/cyber-resilience-act
- CNIL : RGPD, sécurité et violations : https://www.cnil.fr/
- CISA : Known Exploited Vulnerabilities : https://www.cisa.gov/known-exploited-vulnerabilities-catalog
- FIRST : EPSS : https://www.first.org/epss/
- PCI Security Standards Council : https://www.pcisecuritystandards.org/

## Référentiels et spécifications

- OWASP Top 10 (2025) : https://owasp.org/Top10/
- OWASP ASVS : https://owasp.org/www-project-application-security-verification-standard/
- OWASP Top 10 for LLM Applications : https://genai.owasp.org/
- OWASP SAMM : https://owasp.org/www-project-samm/
- OWASP DSOMM : https://owasp.org/www-project-devsecops-maturity-model/
- SLSA v1.2 : https://slsa.dev/spec/v1.2/
- CycloneDX : https://cyclonedx.org/
- SPDX : https://spdx.dev/
- OpenVEX : https://www.openvex.org/ ; CSAF : https://csaf.io/
- Sigstore / cosign : https://docs.sigstore.dev/ ; in-toto : https://in-toto.io/
- NIST SP 800-218 (SSDF) : https://csrc.nist.gov/pubs/sp/800/218/final ; SP 800-218A : https://csrc.nist.gov/pubs/sp/800/218/a/final
- NIST Cybersecurity Framework 2.0 : https://www.nist.gov/cyberframework
- NIST SP 800-61r3 : https://csrc.nist.gov/pubs/sp/800/61/r3/final
- NIST AI Risk Management Framework : https://www.nist.gov/itl/ai-risk-management-framework ; profil génératif : https://www.nist.gov/publications/artificial-intelligence-risk-management-framework-generative-artificial-intelligence
- NIST IR 8547 (transition post-quantique) : https://csrc.nist.gov/pubs/ir/8547/final
- FIPS 203 : https://csrc.nist.gov/pubs/fips/203/final ; FIPS 204 : https://csrc.nist.gov/pubs/fips/204/final ; FIPS 205 : https://csrc.nist.gov/pubs/fips/205/final
- MITRE ATLAS : https://atlas.mitre.org/
- OpenSSF Scorecard : https://github.com/ossf/scorecard
- CIS Benchmarks : https://www.cisecurity.org/cis-benchmarks
- RFC 9116 (`security.txt`) : https://www.rfc-editor.org/rfc/rfc9116.html
- Model Context Protocol : https://modelcontextprotocol.io/
- ISO/IEC 27001:2022, ISO/IEC 27017, ISO/IEC 27018, ISO/IEC 42001, ISO/IEC 29147, ISO/IEC 30111 : https://www.iso.org/

## Outils cités

- Trivy : https://trivy.dev/ ; Syft : https://github.com/anchore/syft ; Grype : https://github.com/anchore/grype
- Semgrep : https://semgrep.dev/ ; Gitleaks : https://gitleaks.io/
- Kyverno : https://kyverno.io/ ; OPA : https://www.openpolicyagent.org/
- Falco : https://falco.org/ ; Tetragon : https://tetragon.io/
- Kubernetes Pod Security Admission : https://kubernetes.io/docs/concepts/security/pod-security-admission/
- GitHub Actions, durcissement : https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions
- GitHub, attestations d'artefacts : https://docs.github.com/en/actions/concepts/security/artifact-attestations
- HashiCorp Vault : https://developer.hashicorp.com/vault ; OpenBao : https://openbao.org/
- SPIFFE/SPIRE : https://spiffe.io/

> **Piège**
> Les URL et versions évoluent. Avant de citer une référence en audit ou dans un document contractuel, vérifiez la source primaire (Journal officiel de l'UE, site officiel de l'organisme, avis de l'éditeur) et notez la date de consultation.

# Annexe G : Corrigés

## G.1 Corrigés des travaux pratiques

### TP 1 : Modèle de menace CI/CD

Éléments attendus : diagramme identifiant la frontière entre PR/fork (non fiable), runner CI (jetons, secrets), registre et production ; risque majeur « `pull_request_target` + checkout du fork → exécution de code non fiable avec accès au jeton/aux secrets » ; risque « secrets cloud statiques dans les secrets GitHub lisibles par les jobs » ; risque « actions référencées par tag → réécriture et exécution de code arbitraire dans le job de release » ; risque « image non signée, promue par tag mutable » ; risque « agent IA de revue exposé à une injection via le dépôt ». Actions à 30 jours : épingler/verrouiller les actions, supprimer `pull_request_target` ou le vider de secrets, remplacer les clés statiques par OIDC, générer SBOM + provenance et vérifier à l'admission. Toute copie conforme avec 10 risques, propriétaires, efforts et preuves est acceptable.

### TP 2 : Identités et secrets

Éléments attendus : politique de confiance OIDC limitée au dépôt et à la branche/environnement (`StringEquals` sur `repo:org/org:*` ou mieux `repo:org/repo:environment:prod`, `aud`), pas de `StringLike` sur `repo:*` ; rôle IAM minimal (action de push ciblée, pas d'admin) ; aucun jeton longue durée ; Vault : base de données ou rôle cloud dynamique, TTL court, renouvellement, révocation ; gitleaks configuré en pre-commit et en CI sur l'historique complet ; procédure de fuite : révoquer/rotation d'abord, recherche d'usage dans les journaux, nettoyage de l'historique en dernier ; `.gitleaks.toml` revu en PR.

### TP 3 : Code sécurisé et dépendances

Éléments attendus : SAST sur la PR avec rapport SARIF et seuils sur les règles critiques/élevées ; SCA sur les lockfiles avec échec sur les vulnérabilités critiques exploitables ; délai d'adoption configuré (Renovate `minimumReleaseAge`/Dependabot cooldown) pour les mises à jour automatiques ; scripts d'installation désactivés en CI (`npm ci --ignore-scripts`, `pnpm install --frozen-lockfile --ignore-scripts`) ou exécutés dans un job sans secrets ; secrets absents du code et des journaux ; revue couvrant l'autorisation par objet, les injections, la désérialisation, la cryptographie et les prompts IA ; exceptions datées et approuvées.

### TP 4 : Pipeline durci

Éléments attendus : `permissions: {}` au niveau du workflow et permissions minimales par job ; `concurrency`, `timeout-minutes`, `persist-credentials: false` ; actions épinglées au SHA ; pas de checkout de fork dans un contexte privilégié ; build et publication séparés, publication uniquement sur tag protégé avec approbation d'environnement ; génération de SBOM, scan, attestation de provenance et signature ; vérification de l'image avant promotion ; aucun secret exposé aux PR. L'audit express doit identifier : tags mutables, permissions trop larges, `pull_request_target` risqué, secrets dans les variables globales, cache partagé, absence de vérification.

### TP 5 : SBOM, VEX, SLSA, Sigstore

Éléments attendus : SBOM CycloneDX/SPDX par release, signé et attaché au digest ; VEX `not_affected` justifié (composant absent, code non atteignable, mitigation) ; correspondance avec SLSA : build hébergé et isolé, provenance non falsifiable, source protégée ; signature keyless avec identité éphémère et journal de transparence ; vérification `cosign verify` avec `--certificate-identity-regexp` et `--certificate-oidc-issuer` (ou `gh attestation verify --repo`), jamais sans contrainte d'identité ; promotion par digest uniquement.

### TP 6 : Conteneurs et Kubernetes

Éléments attendus : Dockerfile multi-étapes, image distroless/non-root, épinglée par digest, sans secrets ; PSS `restricted` appliqué aux namespaces ; RBAC minimal, pas de ClusterRole large, jeton de compte de service non monté ; NetworkPolicy par défaut en refus (nécessite un CNI compatible) ; Kyverno `verifyImages` avec identité keyless et action `Enforce` (test en `Audit` d'abord) ; Falco déployé et alerte de test (shell, écriture dans `/etc`, lecture de `/proc/*/environ`) ; kube-bench sans écart critique non traité.

### TP 7 : Cloud, IaC et post-quantique

Éléments attendus : backend S3 chiffré (SSE-KMS), versionné, accès restreint, verrouillage ; politiques Checkov/Conftest bloquant : buckets publics, SG ouvert sur SSH, rôles trop larges, absence de chiffrement, journaux désactivés ; OIDC de CI vers rôle cloud sans clé statique ; politiques d'organisation/SCP bloquant la désactivation des journaux ou la création de clés ; CBOM identifiant TLS, certificats, bibliothèques, KMS ; plan PQC : inventaire, agilité, pilote hybride X25519MLKEM768, migration des signatures, jalons 2030/2035.

### TP 8 : Playbook et exercice sur table

Éléments attendus : playbook d'une page : déclencheur, rôles (incident commander, technique, communication, juridique), actions dans l'ordre (geler les publications, révoquer le jeton, mettre en quarantaine les versions, préserver journaux/artefacts, identifier les versions et consommateurs via SBOM, faire tourner les secrets, publier un avis, nettoyer, revoir), preuves, critères d'escalade, notifications (interne, clients, registre, autorité selon CRA/NIS2/RGPD), critères de fin. Exercice : décisions tracées, délais tenus, débriefing avec au moins 5 actions datées. Détections : publication hors workflow, nouveau mainteneur, modification de règle de branche, utilisation de jeton hors job.

### TP 9 : Garde-fous d'un agent de code

Éléments attendus : cartographie et trois scénarios d'injection indirecte (dépôt, RAG, sortie MCP) ; matrice outils/risques ; politique d'exécution par code (pas par prompt) : lecture dépôt et PR autorisées, merge interdit, secrets inaccessibles, réseau restreint, écriture ticket avec approbation ; identité propre de l'agent, jetons courts et par outil, aucun PAT d'écriture organisationnelle ni clé d'incidents dans l'agent ; bac à sable éphémère non-root, lecture seule, sans secrets, egress allowlist ; inventaire AI-BOM et contrôles de provenance des modèles/MCP ; 8 tests d'attaque avec critères d'échec. Les réponses qui reposent uniquement sur un « meilleur prompt » ou un filtre de mots-clés sont insuffisantes.

### TP 10 : Conformité et politique de vulnérabilités

Éléments attendus : matrice de 12 exigences avec preuve précise, source, fréquence, propriétaire et écart ; politique de vulnérabilités avec priorisation KEV/EPSS/atteignabilité, SLA cohérents, exceptions datées et approuvées, CVD avec contact et délais, procédure de signalement CRA (qui décide, qui transmet, 24 h/72 h) ; modèles de registre d'exceptions et de fiche tiers ; avis de sécurité client ; test à froid de la CVD avec chronométrage (accusé de réception, dossier, réponse technique, décision de notification) et améliorations datées. Vérifier la cohérence : une vulnérabilité KEV ne peut pas avoir un SLA de 90 jours ; la procédure 24 h doit être testable un week-end.

## G.2 Corrigé de l'examen final

### QCM

| Question | Réponse | Explication courte |
|---|---|---|
| 1 | **b** | A03 2025 = Software Supply Chain Failures, qui couvre builds, pipelines et distribution. |
| 2 | **c** | `pull_request_target` s'exécute dans le contexte du dépôt de base ; avec checkout du fork, du code non fiable accède aux secrets et au jeton. |
| 3 | **a** | Épingler au SHA complet empêche la réécriture de tag ; le lockfile verrouille l'ensemble de l'arbre des actions. |
| 4 | **d** | SLSA Build L3 : build hébergé, isolé, éphémère, provenance non falsifiable. La sûreté du code et la signature par le mainteneur sont d'autres propriétés. |
| 5 | **d** | SLSA Source L4 exige la revue à deux personnes sur les branches protégées ; L3 = contrôles techniques continus. |
| 6 | **a** | OIDC fournit des identifiants temporaires bornés par la politique de confiance, sans secret statique. |
| 7 | **c** | Keyless : certificat éphémère lié à l'identité OIDC (Fulcio) et entrée dans le journal de transparence (Rekor). |
| 8 | **d** | Un tag est mutable ; le digest identifie précisément le contenu et empêche la substitution. |
| 9 | **c** | Le CRA exige un SBOM machine, lisible, couvrant au moins les dépendances de premier niveau. |
| 10 | **a** | `not_affected` documente que le produit n'est pas affecté, avec justification ; ce n'est ni un correctif ni un « faux positif ». |
| 11 | **b** | KEV = catalogue CISA des vulnérabilités exploitées activement. |
| 12 | **d** | EPSS = probabilité d'exploitation dans les 30 prochains jours. |
| 13 | **a** | Isoler les caches, bloquer les écritures depuis les PR non fiables, verrouiller les dépendances. |
| 14 | **c** | Principe du moindre privilège : rien par défaut, élargissement explicite par job. |
| 15 | **d** | Pod Security Admission `restricted` + politiques d'admission pour les exigences fines. |
| 16 | **b** | Sans CNI compatible, les NetworkPolicy ne sont pas appliquées. |
| 17 | **c** | Révoquer et faire tourner d'abord, puis enquêter et nettoyer ; le masquage ne répare pas la fuite. |
| 18 | **a** | CRA : 24 h alerte précoce, 72 h notification, rapport final sous 14 jours après correctif/mitigation pour une vulnérabilité exploitée (1 mois pour un incident grave). |
| 19 | **d** | DORA : notification initiale dans les 4 h après la classification et au plus tard 24 h après la connaissance. |
| 20 | **b** | NIS2 : alerte précoce 24 h, notification 72 h, rapport final 1 mois. |
| 21 | **a** | ASI01 = Agent Goal Hijack. |
| 22 | **c** | Moindre agence, outils bornés, approbation humaine : contrôles architecturaux. |
| 23 | **b** | Contrôles architecturaux et validation des sorties ; le filtrage de chaînes est trivialement contournable. |
| 24 | **d** | Les suites hybrides X25519 + ML-KEM (X25519MLKEM768) assurent une transition sans régression classique. |
| 25 | **c** | NIST CSF 2.0 ajoute la fonction Govern aux cinq fonctions existantes. |

### Étude de cas 1 : barème indicatif (25 points)

- **Architecture (8 pts)** : séparation des fiducies (PR sans secrets, release sur tag protégé avec approbation, runners éphémères isolés) ; build unique à partir d'un commit épinglé ; SBOM + scan + provenance SLSA Build L3 + signature keyless ; publication par digest dans un registre immuable ; promotion et vérification à l'admission ; OIDC cloud à la place des clés statiques ; suppression de `pull_request_target` risqué ou exécution dans un workflow non privilégié.
- **Urgences 30 jours (5 pts)** : révoquer les clés cloud statiques au profit d'OIDC ; corriger les workflows `pull_request_target` ; épingler/verrouiller les actions ; geler la publication manuelle ; activer la détection de secrets ; réduire les permissions ; exception temporaire pour le SAST bloquant avec priorisation KEV/EPSS et registre d'exceptions.
- **Preuves CRA/clients (5 pts)** : SBOM par release et par digest, attestation de provenance, politique de vulnérabilités, VEX, journal de remédiation, documentation technique, procédure de support, rapports de tests, `security.txt`/CVD, procédure de signalement 24 h/72 h testée. Collecte automatique dans le pipeline et entrepôt de preuves.
- **Gestion des vulnérabilités (4 pts)** : sources (scanners, OSV/GHSA, KEV, chercheurs), priorisation (KEV/EPSS/atteignabilité/exposition), SLA par sévérité, exceptions datées, VEX, CVD, coordination correctif/avis, signalement réglementaire.
- **Indicateurs (3 pts)** : exemples : % de builds avec provenance vérifiée (décision : généraliser L3), délai de correction des KEV (décision : renforcer l'astreinte ou les seuils), % d'exceptions expirées (décision : revue de gouvernance).

### Étude de cas 2 : barème indicatif (25 points)

- **Analyse (6 pts)** : LLM01 prompt injection indirecte (document RAG piégé, dépôt piégé) ; LLM02/LLM06/LLM08 (données d'incidents et documentation exposées, excès d'agence, RAG manipulé) ; ASI01 Agent Goal Hijack, ASI02 Tool Misuse, ASI03 Identity & Privilege Abuse (PAT d'écriture + clé d'API), ASI04/ASI05 supply chain et exécution de code, ASI06 Memory & Context Poisoning, ASI09 trust exploitation, ASI10 rogue agent. Mentionner le risque de propagation si les incidents contiennent des instructions ou des données sensibles.
- **Garde-fous (8 pts)** : point d'application des politiques entre modèle et outils ; identité propre de l'agent, aucun PAT d'écriture organisationnelle ; jetons par outil, courte durée, émis après décision d'un service de politique ; outils en lecture seule ou ouverts en PR uniquement, merge interdit ; approbation humaine pour commentaires, écriture d'incident, exécution réseau ; bac à sable éphémère sans secrets ni réseau libre, egress allowlist ; RAG : index isolé par tenant/classification, sources signées ou vérifiées, contenu étiqueté non fiable, filtrage à l'ingestion, journalisation des sources ; validation de schéma des appels d'outils et des sorties ; tests d'évaluation d'injection en CI.
- **Réponse 24 h (6 pts)** : désactiver l'agent et révoquer ses identifiants (PAT, clé d'API, jetons OIDC, sessions) ; retirer les workflows qu'il a ajoutés et bloquer les PR ouvertes par l'agent ; faire tourner les secrets accessibles depuis ses environnements ; préserver les journaux (prompts, appels d'outils, journaux d'audit GitHub, accès au serveur RAG/MCP) ; rechercher les actions exécutées et exfiltrations ; nettoyer/restaurer l'index RAG ; examiner les dépôts piégés ; informer les propriétaires de données ; qualifier l'incident réglementaire (RGPD 72 h, NIS2/CRA selon impact, AI Act selon système) ; corriger le document piégé et la source ; renforcer la surveillance.
- **Inventaire et gouvernance (5 pts)** : AI-BOM/fiche agent (modèle, version, prompts, MCP, outils, données, propriétaire) ; inventaire des identités non humaines ; politique d'usage (données autorisées, outils approuvés, rétention, interdiction de secrets) ; évaluations adversariales et critères d'acceptation ; rôle AI Act (fournisseur/déployeur, système à haut risque ou non, transparence) ; base légale et AIPD RGPD ; journalisation et procédure de retrait d'urgence ; exigences de sécurité et gestion des vulnérabilités pour le serveur MCP.
<!-- DETAIL:FIN -->
