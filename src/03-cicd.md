# Module 4 — Sécurité de la CI/CD et du build

> **Objectifs**
>
> - Expliquer pourquoi la CI/CD est devenue la cible principale et décrire les chaînes d'attaque réalistes.
> - Durcir un workflow GitHub Actions (et transposer à GitLab CI/Jenkins) : permissions, épinglage/verrouillage, expressions, pull requests, environnements, runners, cache.
> - Séparer les fiducies entre PR non fiable, build et publication, et appliquer le modèle « construire une fois, promouvoir par digest ».
> - Produire des attestations de provenance et signer les artefacts, puis vérifier ces preuves.
> - Auditer un pipeline existant en moins de 30 minutes avec une checklist éprouvée.

**Durée** : 3 h · **Prérequis** : Modules 1-3 · **TP associé** : TP 4.

## 4.1 Pourquoi la CI/CD est le point de rupture

La CI/CD concentre tout ce qu'un attaquant recherche : du code exécuté automatiquement, des identités à privilèges (publication, registre, cloud, production), de la connectivité réseau, et souvent une segmentation faible entre « PR » et « release ». Compromettre un runner ou un jeton de publication permet de diffuser du code malveillant **signé et approuvé** à tous les consommateurs.

Les incidents récents illustrent trois motifs :

- **Actions mutables** : en mars 2025, `tj-actions/changed-files` voit ses tags réécrits vers un commit malveillant qui affiche les secrets des runners dans les logs ; des milliers de dépôts sont exposés. En mars 2026, TeamPCP réécrit 76 des 77 tags de `trivy-action` et tous ceux de `setup-trivy`, en plus des images Docker de l'éditeur.
- **PR privilégiée + cache** : en mai 2026, un `pull_request_target` sur TanStack exécute du code de fork, empoisonne le cache du gestionnaire de paquets, puis le workflow de release restaure ce cache. Le binaire malveillant lit les jetons OIDC dans la mémoire du processus runner (`/proc/<pid>/mem`) et publie via le *trusted publishing* npm légitime.
- **Jeton de publication volé en cascade** : les identifiants récoltés lors de la compromission de Trivy permettent de publier LiteLLM (PyPI), Telnyx, puis de compromettre des actions Checkmarx. Un seul jeton devient une compromission multi-écosystèmes.

> **Risque 2026 — leçon centrale**
> Une **provenance valide** prouve qu'un artefact a été construit par un workflow donné, pas que ce workflow était sain. Si du code non fiable s'exécute dans le workflow de confiance, ou si son cache est empoisonné, l'artefact porte une attestation parfaitement valide tout en étant malveillant. La confiance doit porter sur **toute la chaîne d'exécution** : code de workflow, actions, cache, runner, dépendances, et identités.

## 4.2 Les dix risques CI/CD (OWASP Top 10 CI/CD)

| ID | Risque | Manifestation typique | Contre-mesures clés |
|---|---|---|---|
| CICD-SEC-1 | Contrôle de flux insuffisant | Un contributeur peut modifier un workflow et déclencher une release | Protection des fichiers de workflow, règles de branche, environnements approuvés |
| CICD-SEC-2 | Gestion des identités et accès inadéquate | Jeton d'organisation trop large, PAT longue durée, compte partagé | Permissions par job, OIDC, fine-grained tokens, revue des identités |
| CICD-SEC-3 | Abus de la chaîne de dépendances | Action tierce compromise, typosquatting, script `postinstall` | Pins SHA/lockfiles, lockfiles de paquets, scripts désactivés, curation, cooldown |
| CICD-SEC-4 | Empoisonnement du pipeline (PPE) | Modification d'un script/CI appelé par un workflow privilégié ; `pull_request_target` | Séparer workflow de PR et de release, ne jamais exécuter du code de fork avec des secrets |
| CICD-SEC-5 | Contrôle d'accès basé sur le pipeline insuffisant | Le job de build peut publier, signer, déployer en prod | Permissions minimales par job, séparation build/publication/déploiement |
| CICD-SEC-6 | Hygiène des identifiants insuffisante | Secrets dans les logs, secret partagé entre repos, pas de rotation | Masquage, environnements, OIDC, coffre, durée de vie courte |
| CICD-SEC-7 | Configuration système non sûre | Runner self-hosted exposé, Docker socket, cache partagé | Runners éphémères isolés, réseau restreint, pas de socket Docker sur le runner de build |
| CICD-SEC-8 | Usage non gouverné de services tiers | Action inconnue, webhook vers un SaaS, intégration OAuth non revue | Allowlist d'actions, revue des intégrations, politique d'organisation |
| CICD-SEC-9 | Intégrité des artefacts non vérifiée | Tag d'image réécrit, artefact non signé promu en production | Digests, signatures, attestations, vérification à l'admission et au déploiement |
| CICD-SEC-10 | Journalisation et visibilité insuffisantes | Aucune alerte sur changement de workflow ou d'identité | Journal d'audit, SIEM, alertes sur événements critiques, conservation |

## 4.3 Anatomie d'un workflow durci (GitHub Actions)

Voici les règles à appliquer par défaut, puis un exemple complet.

1. **Permissions vides au niveau du workflow** (`permissions: {}`), puis accord explicite au niveau du job. Par défaut, `GITHUB_TOKEN` peut souvent être en lecture seule ou en écriture selon les réglages du dépôt/organisation : ne dépendez pas de ce réglage, imposez-le.
2. **Actions épinglées** à un commit SHA complet vérifié (`owner/action@<sha> # vX.Y.Z`) ou couvertes par un **fichier de verrouillage** (`actions.lock`) mis à jour par un outil et revu en PR. Les tags sont mutables, y compris chez un éditeur réputé.
3. **Lockfile de dépendances des actions** quand votre plateforme le propose : il inclut les dépendances transitives, vérifie l'identité du dépôt source à l'exécution et résiste aux *impostor commits*. Il ne remplace pas l'épinglage SHA des **reusable workflows** (`jobs.<id>.uses`), qui doivent rester sur SHA.
4. **Déclencheurs maîtrisés** : un workflow qui détient des secrets ou un rôle cloud ne se déclenche que sur `push` de tag, `workflow_dispatch`, ou un événement de confiance, idéalement protégé par un **environment** avec relecteurs obligatoires et restriction de branches/tags.
5. **Aucune exécution de code de fork avec des privilèges** : `pull_request_target` ne doit pas faire `checkout` du head de la PR ; si un commentaire de prévisualisation est nécessaire, utilisez un workflow non privilégié + `workflow_run` isolé, ou une architecture *two-workflows* sans partage de secrets ni de cache.
6. **Cache isolé** : un job qui exécute du code non fiable n'écrit pas dans un cache restauré par un job de publication. Désactivez le cache sur les contextes non fiables, ou séparez les clés et les périmètres.
7. **Entrées non fiables traitées comme des données** : jamais d'expression `${{ github.event.* }}` directement dans `run:`. Passez par `env:` et citez les variables (`"$TITRE"`), ou utilisez `actions/github-script` avec des arguments.
8. **Pas de jeton persistant dans le checkout** (`persist-credentials: false`) sauf besoin explicite ; nettoyez les identifiants à la fin si nécessaire.
9. **Environnements de publication protégés** : approbation humaine, branches/tags autorisés, secrets d'environnement dédiés, OIDC avec `sub` incluant l'environnement.
10. **Sorties et permissions séparées** : le job qui construit n'a pas forcément le droit de signer ni de déployer ; un job qui signe n'exécute pas de code de build non fiable.
11. **Artefacts par digest, signés et attestés** ; SBOM généré et attaché ; le déploiement vérifie signature, provenance et identité du signataire.
12. **Runners** : hébergés ou éphémères auto-hébergés isolés, pas de secrets longue durée sur la machine, réseau en sortie restreint, pas d'accès au socket Docker de l'hôte, mise à jour automatique, journalisation des accès.

### Exemple de workflow de release durci

```yaml
name: release

on:
  push:
    tags: ["v*"]
  workflow_dispatch:

permissions: {}                      # rien par défaut pour tout le workflow

concurrency:
  group: release-${{ github.ref }}
  cancel-in-progress: false

env:
  IMAGE: ghcr.io/acme/app

jobs:
  build-scan-publish:
    runs-on: ubuntu-latest
    environment: release              # relecteurs obligatoires + tags v* autorisés
    permissions:
      contents: read
      packages: write                 # nécessaire pour pousser l'image
      id-token: write                 # nécessaire aux attestations / keyless
      attestations: write
    steps:
      - name: Checkout
        uses: actions/checkout@<sha-epingle>      # vX.Y.Z, commit complet vérifié
        with:
          persist-credentials: false

      - name: Set up Buildx
        uses: docker/setup-buildx-action@<sha-epingle>

      - name: Login GHCR
        uses: docker/login-action@<sha-epingle>
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}

      - name: Build et push (provenance + SBOM BuildKit)
        id: build
        uses: docker/build-push-action@<sha-epingle>
        with:
          context: .
          push: true
          tags: ${{ env.IMAGE }}:${{ github.ref_name }}
          provenance: mode=max
          sbom: true

      - name: Générer le SBOM CycloneDX
        uses: anchore/sbom-action@<sha-epingle>
        with:
          image: ${{ env.IMAGE }}@${{ steps.build.outputs.digest }}
          format: cyclonedx-json
          output-file: sbom.cdx.json

      - name: Scanner l'image (échec sur vulnérabilités exploitables)
        uses: aquasecurity/trivy-action@<sha-epingle>
        with:
          image-ref: ${{ env.IMAGE }}@${{ steps.build.outputs.digest }}
          severity: "HIGH,CRITICAL"
          ignore-unfixed: true
          exit-code: "1"
          format: sarif
          output: trivy.sarif

      - name: Attestation de provenance GitHub
        uses: actions/attest@<sha-epingle>          # ex. actions/attest@v4
        with:
          subject-name: ${{ env.IMAGE }}
          subject-digest: ${{ steps.build.outputs.digest }}
          push-to-registry: true

      - name: Installer cosign
        uses: sigstore/cosign-installer@<sha-epingle>

      - name: Signer l'image (keyless)
        run: |
          set -euo pipefail
          cosign sign --yes "${IMAGE}@${DIGEST}"
        env:
          IMAGE: ${{ env.IMAGE }}
          DIGEST: ${{ steps.build.outputs.digest }}

      - name: Attester le SBOM
        run: |
          set -euo pipefail
          cosign attest --yes --predicate sbom.cdx.json --type cyclonedx "${IMAGE}@${DIGEST}"
        env:
          IMAGE: ${{ env.IMAGE }}
          DIGEST: ${{ steps.build.outputs.digest }}
```

**Remarques de mise en œuvre** :

- Ce workflow est pédagogique : il construit, pousse, scanne et signe dans le même job. En production, séparez la **publication** (permissions `packages: write` + `id-token: write` + environnement protégé) du **build** autant que possible ; un job de build sans droit de publication réduit l'impact d'une dépendance de build compromise. Le modèle SLSA Build L3 va plus loin en isolant le build et la signature dans une plateforme de build durcie (souvent via un reusable workflow centralisé).
- Le scan **après** le push laisse une fenêtre pendant laquelle l'image est dans le registre. Pour les environnements sensibles, construisez localement (`load: true`, `push: false`), scannez, puis poussez ; ou bloquez toute promotion par politique d'admission (Module 6) jusqu'à validation.
- `provenance: mode=max` et `sbom: true` demandent BuildKit ; vérifiez la compatibilité de votre registre et de vos outils.
- Adaptez les identités de signataire : en keyless, la signature est liée au workflow et au dépôt. Les politiques de vérification doivent utiliser des expressions d'identité précises (`--certificate-identity-regexp`), pas `.*`.

### Transposition GitLab CI et Jenkins

| Contrôle | GitLab CI | Jenkins |
|---|---|---|
| Permissions | `rules`, environnements protégés, `CI_JOB_TOKEN` allowlist, rôles | Agents dédiés, matrices de droits, dossiers et rôles RBAC |
| Identités éphémères | Jetons OIDC `id_tokens`, variables protégées/masquées | Plugin OIDC, identités cloud via agents éphémères |
| Code tiers | `include` épinglé par SHA, composants versionnés et approuvés | Plugins épinglés, mises à jour contrôlées, éviction des plugins non maintenus |
| Code de fork | Pipelines MR sans secrets, runners séparés, pas de variables protégées exposées | Ne jamais construire de PR non fiable sur un agent avec secrets ; agents éphémères par *fork* |
| Publication | Environnements protégés, `when: manual`, OIDC | Étapes de release isolées, coffres d'identifiants, approbation |
| Exécution | Runners éphémères, `privileged=false`, réseau limité | Conteneurs d'agents éphémères, pas de socket hôte, agents non partagés entre équipes |
| Preuves | Job artifacts, attestations via outils externes | Archivage, signature via outils externes, journaux centralisés |

> **Piège — le runner self-hosted « pratique »**
> Un runner installé sur un serveur mutualisé, avec un compte à privilèges, le socket Docker, les identifiants cloud de l'équipe et un cache persistant, est un **point de compromission de production**. Si vous devez l'utiliser : machine dédiée, éphémère (autoscaling), compte non privilégié, réseau en sortie filtré, aucun secret longue durée, réinstallation entre jobs, et séparation stricte des runners de PR et de release.

## 4.4 Audit express d'un workflow (15 minutes)

Passez ces questions sur chaque workflow avant de le déclarer « durci » :

- [ ] `permissions` est-il vide ou minimal au niveau du workflow, avec des permissions explicites par job ?
- [ ] Toutes les actions et reusable workflows sont-ils épinglés par SHA complet (ou verrouillés par lockfile) et mis à jour régulièrement ?
- [ ] Le workflow de release est-il déclenché par un événement de confiance et protégé par un environnement avec approbation ?
- [ ] Y a-t-il un `pull_request_target` ? Si oui, faites-vous `checkout` du code de la PR ou exécutez-vous un script modifiable par la PR ?
- [ ] Les expressions `${{ }}` de contexte non fiable sont-elles absentes des blocs `run:` ?
- [ ] Le cache est-il partagé entre contextes de confiance (PR et release) ?
- [ ] Le job qui publie ou déploie a-t-il uniquement les permissions nécessaires, et pas `write-all` ?
- [ ] Les secrets sont-ils limités à l'environnement qui en a besoin, jamais exposés aux PR de fork ?
- [ ] Les artefacts sont-ils référencés par digest et signés/attestés ?
- [ ] Les runners sont-ils isolés, éphémères, sans secrets longue durée ni accès réseau superflu ?
- [ ] Les événements critiques (modification de workflow, de règles de branche, d'environnement) déclenchent-ils une alerte ?
- [ ] Les logs contiennent-ils des secrets (masquage, débogage activé, `set -x`) ?

## 4.5 TP 4 — Durcir un pipeline compromettable

**Contexte** : le workflow ci-dessous est volontairement mauvais. Il est déclenché sur PR et sur tag, possède `write-all`, utilise un `pull_request_target` pour les previews, checkout le head de la PR, installe les dépendances avec les scripts activés, écrit dans le cache, utilise des actions par tag, et interpole le titre de la PR dans un `run:`.

```yaml
name: ci-preview
on:
  pull_request_target:
  push:
    tags: ["v*"]
permissions: write-all
jobs:
  preview:
    runs-on: self-hosted
    steps:
      - uses: actions/checkout@v4
        with:
          ref: ${{ github.event.pull_request.head.sha }}
      - uses: actions/setup-node@v4
        with:
          node-version: 22
          cache: npm
      - run: npm ci
      - run: echo "Preview de ${{ github.event.pull_request.title }}"
      - run: npm run build && npm publish
        env:
          NPM_TOKEN: ${{ secrets.NPM_TOKEN }}
          AWS_ACCESS_KEY_ID: ${{ secrets.AWS_ACCESS_KEY_ID }}
          AWS_SECRET_ACCESS_KEY: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
```

**Travail demandé** :

1. Listez au moins **10 défauts** de sécurité et rattachez-les aux risques CICD-SEC ou à la taxonomie NHI/OWASP.
2. Réécrivez-le en **deux workflows** : un workflow de PR non privilégié (lecture seule, pas de secrets, pas de cache partagé, pas de publication) et un workflow de release déclenché sur tag, protégé par un environnement `release`, avec permissions minimales, OIDC à la place des clés AWS, et publication via un jeton éphémère ou le `GITHUB_TOKEN` si le registre cible le permet.
3. Remplacez `npm ci` par une installation qui n'exécute pas de scripts non approuvés et expliquez l'impact sur les paquets qui en ont besoin.
4. Ajoutez un SBOM, une attestation et une signature ; donnez la commande de vérification côté consommateur.
5. Simulez (en local ou dans un dépôt jetable) l'effet de l'injection du titre de PR et montrez la correction avec `env:` et une variable citée.
6. Rédigez 5 alertes de détection sur les événements critiques du dépôt (changement de workflow, de règles, d'environnement, ajout d'un mainteneur, pic d'échecs d'OIDC).

**Critères de réussite** : zéro `pull_request_target` exécutant du code de fork ; zéro secret dans le workflow de PR ; un seul job possède `packages: write` ou `id-token: write` ; pas de clé AWS statique ; actions épinglées ; cache isolé ; publication impossible sans approbation ; preuves vérifiables.

> **À retenir**
> - La CI/CD est une **zone de confiance à part entière**, avec ses propres actifs et frontières.
> - **Rien de mutable** : ni tags d'actions, ni tags d'images promus, ni caches partagés, ni expressions non fiables dans le shell.
> - Séparez **PR / build / publication / déploiement** : chaque étape ne reçoit que les identités dont elle a besoin.
> - La signature et la provenance ne valent que si le **workflow qui les produit est sain** et si le consommateur les **vérifie**.
