# Version condensée — DevSecOps en pratique

Lecture 5 minutes. Chaque idée renvoie à la section complète correspondante. Un parcours rapide pour réviser avant un entretien, une revue ou un audit.

## L'essentiel en 7 idées

### 1. Chaîne de valeur, guardrails et preuves
Le **DevSecOps** intègre la sécurité dans tout le flux de livraison avec des responsabilités partagées. La **CI/CD** (intégration et livraison continues) automatise build, tests et déploiement ; le **shift left** prévient tôt, le **shift right** détecte en exploitation, et les **guardrails** (garde-fous) rendent le chemin par défaut sûr. Pensez à une chaîne de fabrication avec un contrôle par poste et un carnet de preuves : un pipeline compromis annule un code propre.

[Approfondir : Chaîne de valeur et preuves →](formation-devsecops.html#13-anatomie-dune-chaine-de-valeur-logicielle)

### 2. Identités humaines et non humaines
Les **NHI** (Non-Human Identities) sont les identités des pipelines, services, bots et agents, à inventorier comme celles des humains, protégées par **MFA** (authentification multifacteur). **OIDC** (OpenID Connect) donne à la CI des identifiants cloud temporaires via une politique de confiance, sans clé statique ; le workload identity fait de même pour les charges. Un badge temporaire vaut mieux qu'un passe-partout : une clé cloud durable est la cible idéale pour atteindre les données de trading.

[Approfondir : OIDC et identités éphémères →](formation-devsecops.html#22-comment-fonctionne-oidc-le-mecanisme-explique)

### 3. Code et dépendances : prioriser sans bruit
Le **SAST** (Static Application Security Testing) analyse le code et le **SCA** (Software Composition Analysis) inventorie les dépendances face aux **CVE** (Common Vulnerabilities and Exposures). Priorisez selon **KEV** (Known Exploited Vulnerabilities), **EPSS** (probabilité d'exploitation à 30 jours) et l'atteignabilité, pas seulement selon le **CVSS** (score de gravité). Verrouillez les versions avec un lockfile, contrôlez l'intégrité et imposez un délai d'adoption : comme à l'aéroport, toutes les alertes n'ont pas la même urgence.

[Approfondir : Prioriser les vulnérabilités →](formation-devsecops.html#16-prioriser-les-vulnerabilites-au-dela-du-cvss)

### 4. CI/CD : la cible principale
Un workflow CI/CD exécute du code tiers (actions, dépendances, scripts) avec des jetons et parfois des secrets. Les risques classiques sont le code d'une fork via `pull_request_target`, les tags mutables, l'empoisonnement de cache, les runners partagés et les permissions trop larges. Remèdes : `permissions: {}` puis le minimum par job, actions épinglées au **SHA** complet, runners éphémères, aucun secret dans les PR et publication par OIDC.

[Approfondir : Durcir un workflow CI/CD →](formation-devsecops.html#44-anatomie-dun-workflow-durci)

### 5. SBOM, VEX, SLSA et provenance
Un **SBOM** (Software Bill of Materials) est l'inventaire machine des composants, souvent en CycloneDX ou SPDX. Un **VEX** (Vulnerability Exploitability eXchange) précise si une vulnérabilité affecte réellement le produit, avec justification ; **SLSA** (Supply-chain Levels for Software Artifacts) gradue l'intégrité du build et la provenance décrit dépôt, commit, workflow et builder. C'est l'étiquette d'ingrédients et le certificat de cuisine : face à une CVE critique, on identifie les services concernés en minutes.

[Approfondir : SBOM, VEX et SLSA →](formation-devsecops.html#52-sbom-formats-generation-qualite-exploitation)

### 6. Signature et vérification à l'usage
**Sigstore** et **cosign** permettent une signature keyless : un certificat éphémère lié à une identité OIDC est émis par Fulcio et consigné dans Rekor, journal de transparence. On signe le **digest** (`sha256:...`), empreinte immuable, puis on promeut l'artefact par digest sans reconstruire. À l'admission, une politique vérifie signature, identité, émetteur et provenance, d'abord en `Audit`, puis en `Enforce` : une signature jamais vérifiée ne protège rien.

[Approfondir : Sigstore et vérification →](formation-devsecops.html#55-signer-et-verifier-avec-sigstore)

### 7. Politiques par défaut, IaC et détection runtime
Les images doivent être minimales, non-root et épinglées par digest ; **PSS** (Pod Security Standards), NetworkPolicy et politiques d'admission comme Kyverno ou **OPA** (Open Policy Agent) appliquent les règles par défaut. L'**IaC** (Infrastructure as Code) exige un état Terraform chiffré, verrouillé et analysé par Checkov, Conftest ou Trivy. Enfin, **Falco** ou **Tetragon** observent le runtime via **eBPF** (programmes filtrés dans le noyau), avec playbooks testés et notifications réglementaires (CRA, NIS2, DORA, RGPD) ; côté IA, le moindre agence et un bac à sable sans secrets sont indispensables.

[Approfondir : Détection à l'exécution →](formation-devsecops.html#67-detection-a-lexecution-falco-tetragon-ebpf)

## Les 5 pièges à éviter

- Ajouter un scanner bloquant sans contexte : contournements, exceptions permanentes et bruit ignoré.
- Laisser une clé cloud statique dans la CI ou épingler une action par un tag mobile.
- Confondre provenance valide et code sûr, ou accepter n'importe quelle signature à l'admission.
- Nettoyer l'historique d'un secret fuité avant de l'avoir révoqué et fait tourner.
- Lancer un agent IA avec trop de droits, sans approbation humaine ni bac à sable.

## Si vous ne retenez que cinq choses

- La sécurité est une propriété de toute la chaîne, pas un scanner ajouté à la fin.
- Les identités éphémères et le moindre privilège remplacent les clés statiques.
- Tout code exécuté en CI est hostile par défaut : séparez les fiducies, épinglez et isolez.
- Construisez une fois, promouvez par digest et vérifiez signature, identité et provenance.
- Détecter et répondre est un produit : preuves, playbooks testés, notifications légales.
