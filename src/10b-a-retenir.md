# À retenir — DevSecOps en pratique

Cette fiche condense les principes DevSecOps à relire avant un entretien, une revue ou un audit. Elle ne remplace pas les TP : les contrôles se prouvent sur un pipeline réel. Dans un hedge fund, chaîne d'approvisionnement et identités sont des cibles de choix : un jeton CI volé ou une dépendance compromise peut atteindre la production et les données clients.

## Les notions expliquées simplement

### 1. Chaîne de valeur, guardrails et preuves
Le **DevSecOps** intègre la sécurité dans le flux de livraison avec des responsabilités partagées. La **CI/CD** (intégration et livraison continues) automatise build, tests et déploiement ; le **shift left** prévient tôt et le **shift right** détecte en exploitation. Les **guardrails** (garde-fous) rendent le chemin par défaut sûr plutôt qu'une porte bloquante. **Analogie** : une chaîne de fabrication avec un contrôle par poste et un carnet de preuves. **Pourquoi ça compte** : un pipeline compromis annule un code propre, et un hedge fund doit prouver ses contrôles.

### 2. Identités et secrets : humains et machines
Les **NHI** (*Non-Human Identities*) sont les identités des pipelines, services, bots et agents, à inventorier comme celles des humains, avec **MFA** (authentification multifacteur) pour les personnes. **OIDC** (*OpenID Connect*) donne à la CI des identifiants cloud temporaires via une politique de confiance, sans clé statique ; le **workload identity** fait de même pour les charges. **Analogie** : un badge temporaire plutôt qu'un passe-partout. **Pourquoi ça compte** : une clé cloud durable est la cible idéale pour atteindre les données de trading.

### 3. Code et dépendances : prioriser sans bruit
Le **SAST** (*Static Application Security Testing*) analyse le code ; le **SCA** (*Software Composition Analysis*) inventorie les dépendances et leurs **CVE** (*Common Vulnerabilities and Exposures*). On priorise selon **KEV** (*Known Exploited Vulnerabilities*), **EPSS** (*Exploit Prediction Scoring System*, probabilité à 30 jours) et l'atteignabilité, pas seulement le **CVSS** (score de gravité). Verrouillez les versions (**lockfile**), l'intégrité et un délai d'adoption (*cooldown*). **Analogie** : toutes les alertes aéroportuaires n'ont pas la même urgence. **Pourquoi ça compte** : un scanner bruyant finit ignoré, et installer un paquet exécute du code.

### 4. CI/CD : la cible principale
Un workflow CI/CD exécute du code tiers (actions, dépendances, scripts) avec jetons et parfois secrets. Les risques : code d'une *fork* via `pull_request_target`, tags mutables, empoisonnement de cache, runners partagés, permissions trop larges. Remèdes : `permissions: {}` puis minimum par job, actions épinglées au **SHA** complet ou verrouillées (`actions.lock`), runners éphémères, aucun secret dans les PR, publication par OIDC. **Analogie** : séparer la dégustation des plats apportés par autrui. **Pourquoi ça compte** : un workflow détourné publie un artefact piégé avec une provenance valide.

### 5. SBOM, VEX, SLSA et provenance
Un **SBOM** (*Software Bill of Materials*) est l'inventaire machine des composants (CycloneDX ou SPDX). Un **VEX** (*Vulnerability Exploitability eXchange*) dit si une vulnérabilité affecte réellement le produit, avec justification ; **SLSA** (*Supply-chain Levels for Software Artifacts*) gradue l'intégrité du build et de la source, et la **provenance** décrit dépôt, commit, workflow et builder. **Analogie** : étiquette d'ingrédients, mention d'allergène, certificat de cuisine. **Pourquoi ça compte** : face à une CVE critique, il faut savoir en minutes quels services sont concernés ; le CRA exige l'inventaire.

### 6. Signature et vérification à l'usage
**Sigstore** et **cosign** permettent une signature *keyless* : un certificat éphémère lié à une identité OIDC est émis par Fulcio et consigné dans Rekor, journal de transparence. On signe le **digest** (`sha256:...`), empreinte immuable, et les attestations ; on construit une fois puis on promeut par digest. À l'admission, une politique vérifie signature, identité, émetteur et provenance, d'abord en `Audit`, puis en `Enforce`. **Analogie** : un colis scellé contrôlé à chaque porte. **Pourquoi ça compte** : une signature non vérifiée ne protège rien, et une provenance valide ne prouve pas un pipeline sain.

### 7. Conteneurs, Kubernetes, IaC et politiques
Les images doivent être minimales, non-root et épinglées par digest ; les **PSS** (*Pod Security Standards*) et PSA limitent les Pods, les **NetworkPolicy** les flux, et **Kyverno** ou **OPA** (*Open Policy Agent*) appliquent les politiques d'admission. L'**IaC** (*Infrastructure as Code*) exige un état Terraform chiffré, verrouillé et sans secret, analysé par **Checkov**, **Conftest** ou Trivy ; un **CBOM** (*Cryptography Bill of Materials*) prépare la migration **PQC** (post-quantique). **Analogie** : plans contrôlés avant chantier et inspecteurs aux portes. **Pourquoi ça compte** : une dérive IaC ouvre un bucket public ou un rôle trop large.

### 8. Détection, réponse, conformité et IA
**Falco** ou **Tetragon** observent le runtime via **eBPF** (programmes filtrés dans le noyau) et alertent sur un shell ou une exfiltration ; journaux corrélés et playbooks testés. **CRA** (*Cyber Resilience Act*), **NIS2**, **DORA** (*Digital Operational Resilience Act*) et RGPD imposent des délais de notification (24 h / 72 h / 14 jours pour le CRA). Côté **LLM** (grand modèle de langage) et agents, craignez l'injection de prompt (instruction hostile dans une donnée), les serveurs **MCP** (*Model Context Protocol*) et l'excès de pouvoir : moindre agence, bac à sable, pas de secrets, **AI-BOM**. **Analogie** : caméras, exercices incendie, stagiaires au badge borné. **Pourquoi ça compte** : un incident mal contenu devient juridique, et un agent agit vite.

## L'essentiel en 10 idées

1. **La sécurité est une propriété de la chaîne.** Un scanner ne compense ni un jeton trop puissant ni un workflow exécutant du code de fork.

2. **Moindre privilège et durée courte.** OIDC, workload identity et jetons éphémères remplacent les clés statiques ; le piège est un secret cloud dans la CI.

3. **Tout code exécuté en CI est hostile par défaut.** Actions, dépendances, scripts et cache peuvent être détournés ; épinglez les SHA et isolez les runners.

4. **Séparer les fiducies.** PR non fiable, build, release et production ne partagent ni secrets, ni jetons, ni caches.

5. **Prioriser par risque réel.** KEV, EPSS et atteignabilité valent mieux que le CVSS ; le piège est de bloquer sur du bruit.

6. **Une dépendance s'installe avec méfiance.** Lockfile, intégrité, cooldown et curation réduisent le risque de paquet malveillant ou de mainteneur détourné.

7. **Prouver la composition et l'origine.** SBOM, VEX, SLSA et provenance répondent à « quoi » et « comment » ; le piège est un SBOM jamais exploité.

8. **Construire une fois, vérifier à l'usage.** Promotion par digest, contrôle de signature, identité et provenance à l'admission ; signer sans vérifier est une illusion.

9. **Appliquer les politiques par défaut.** PSS, NetworkPolicy, admission et IaC scannée rendent le chemin sûr plus simple que le contournement.

10. **Détecter et répondre comme on déploie.** Logs corrélés, Falco/Tetragon, playbooks testés et notifications légales ; le piège est une alerte sans propriétaire.

## Le modèle mental en une page

```text
Source protégée ──► CI isolée (OIDC, permissions minimales, actions épinglées)
                         │ build unique, hermétique si possible
                         ▼
              SBOM + scan + provenance SLSA + signature cosign
                         │ artefact par digest
                         ▼
              Registre immuable ──► Admission (vérifie identité/digest)
                         │
                         ▼
              Runtime Kubernetes (PSS, NetworkPolicy, Falco)
                         │
                         ▼
              Détection → confinement → preuves → notification → postmortem
```

Chaque maillon a ses identités, preuves et frontières de confiance ; la sécurité repose sur des contrôles indépendants de la source à la réponse.

## Gestes et commandes réflexes

| Situation | Commande / action | Ce qu'on regarde | Piège |
|---|---|---|---|
| Audit d'un workflow | Lire `permissions`, `on`, actions `@SHA`, `pull_request_target` | Secrets, écriture, fork | Se fier au tag |
| Fuite de secret | Révoquer et faire tourner, puis `gitleaks` | Usage dans les logs, portée | Nettoyer avant rotation |
| Dépendances et CVE | `trivy`/`grype`, `osv-scanner`, KEV/EPSS, atteignabilité | Exploitabilité, version corrigée | Trier par CVSS seul |
| Signer et vérifier | `cosign sign`, `cosign verify` avec identité et émetteur, attestations | Digest, identité OIDC, transparence | Vérifier sans contrainte d'identité |
| Vérifier à l'admission | Politique Kyverno `verifyImages`, `apply --dry-run=server` | Mode, échec webhook, digest | `Enforce` sans tests |
| Identité CI vers cloud | Politique de confiance OIDC (`sub`, `aud`) | `StringEquals` sur dépôt/branche | `StringLike` sur `repo:*` |
| IaC et état Terraform | `checkov`, `conftest`, `trivy config`, backend chiffré | Bucket public, règle ouverte, état lisible | Committer l'état |
| Incident runtime | Logs Falco, audit, `crictl inspect`, sauvegardes | Chronologie, processus, gravité | Supprimer avant preuves |

## Erreurs fréquentes et corrections

| Erreur | Conséquence | Correction |
|---|---|---|
| Ajouter un scanner bloquant sans contexte | Contournements, exceptions permanentes | Prioriser KEV/EPSS, seuils ciblés, registre d'exceptions daté |
| Clé cloud statique dans la CI | Vol et usage durable | Fédération OIDC, rôles courts et étroits |
| Action épinglée par un tag mobile | Exécution de code malveillant | Épingler le SHA complet ou utiliser un lockfile |
| Confondre provenance valide et code sûr | Fausse confiance après compromission du workflow | Vérifier aussi le workflow et les contrôles de source |
| Accepter n'importe quelle signature | Image non autorisée admise | Contraindre identité, émetteur et digest à l'admission |
| Lancer un agent IA avec trop de droits | Action destructive ou exfiltration | Moindre agence, bac à sable, approbations humaines |

## Ce qu'il faut savoir expliquer à l'oral

**DevSecOps, une équipe ou des outils ?** Une manière de livrer : sécurité intégrée, responsabilités partagées, contrôles automatisés. L'équipe sécurité fournit guardrails, champions et preuves, pas une police finale.

**Pourquoi OIDC plutôt qu'une clé statique ?** OIDC délivre des identifiants temporaires liés à une politique de confiance (dépôt, branche, environnement), sans secret durable ; une clé statique se copie et survit aux rotations.

**SBOM, SLSA et signature : quelle différence ?** Le SBOM liste les composants ; SLSA garantit le niveau du build et de la source ; la signature atteste l'auteur. Les trois se complètent.

**Comment sécuriser une dépendance ?** Verrouiller version et intégrité, imposer un délai d'adoption, suivre les mainteneurs et analyser vulnérabilités et comportements à l'installation.

**Comment un pipeline est-il compromis ?** Code de fork privilégié, action au tag réécrit, cache empoisonné, runner persistant ou jeton permissif ; séparez les fiducies et réduisez droits et durées.

**Que faire si un secret fuite ?** Révoquer et faire tourner, chercher les usages dans les journaux, puis nettoyer l'historique ; le nettoyage seul ne neutralise pas le secret.

**Comment traiter les agents IA ?** Chaque serveur MCP et outil est une dépendance et une identité : injection de prompt, sorties non fiables, moindre agence, approbations, bac à sable sans secrets.

## Mini-scénario

1. **Alerte** : un runner CI contacte une IP inattendue et un paquet npm vient d'être publié avec une version inhabituelle.
2. **Contenir** : geler publications et déploiements, révoquer les jetons OIDC et accès cloud du runner, l'isoler et mettre en quarantaine images et versions.
3. **Mesurer** : le SBOM et les digests identifient services et clients exposés ; audit, workflow et registre montrent l'action initiale.
4. **Préserver et qualifier** : sauvegarder journaux et artefacts, nommer un incident commander, évaluer l'impact et les obligations CRA/NIS2/DORA/RGPD.
5. **Éradiquer** : épingler la version saine par digest, faire tourner les secrets, reconstruire depuis une source propre avec provenance et signature.
6. **Vérifier et apprendre** : contrôler signature et provenance à l'admission, déployer en canari, surveiller le trafic, puis corriger le playbook et la CI.

## Si vous ne retenez que cinq choses

La sécurité est une propriété de toute la chaîne logicielle, pas d'un scanner ajouté à la fin.

Les identités éphémères et le moindre privilège remplacent les clés statiques et les jetons trop larges.

Tout code exécuté en CI est hostile par défaut : séparez les fiducies, épinglez et isolez.

Construisez une fois, promouvez par digest et vérifiez signature, identité et provenance à l'usage.

Détecter et répondre est un produit : preuves, playbooks testés, notifications réglementaires et amélioration continue.
