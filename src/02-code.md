# Module 3 — Code sécurisé, dépendances et revue

> **Objectifs**
>
> - Utiliser l'ASVS 5.0 et l'OWASP Top 10 2025 comme outils de conception et de revue, pas comme des listes décoratives.
> - Expliquer comment fonctionnent SAST, SCA, secrets, DAST et fuzzing, et ce qu'ils ne peuvent pas voir.
> - Mettre en place une chaîne d'analyse avec un bruit maîtrisé et des gates proportionnées.
> - Durcir la consommation des dépendances (lockfiles, scripts d'installation, confusion, curation, délai d'adoption).
> - Conduire une revue de code orientée sécurité et gérer la dette et les faux positifs de façon traçable.
> - Intégrer les risques liés aux assistants de code et agents IA dans le développement quotidien.

**Durée** : 4 h · **Prérequis** : Modules 1-2 · **TP associé** : TP 3.

## 3.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> **Ce qu'il faut déjà maîtriser** : modules 1 et 2, notions de développement web/API (entrée, sortie, requête, autorisation par objet), dépendances et gestionnaires de paquets (lockfile, scripts d'installation), Git et revue de code.
>
> | Terme | Définition précise | Piège / confusion fréquente |
> |---|---|---|
> | **Source / sink / propagation** | Entrée non fiable / opération dangereuse (SQL, commande, rendu) / chemin qui relie les deux | Un scan qui suit mal les flux (taint) produit bruit ou faux négatifs |
> | **Validation aux frontières** | Vérifier type, format, taille et autorisation à l'entrée du système | Valider uniquement côté client ne protège rien |
> | **Paramétrage / requêtes préparées** | Passer les données comme paramètres liés, jamais par concaténation | Échapper à la main est fragile selon le contexte ; préférez les API sûres |
> | **Encodage par contexte** | Échapper selon HTML, attribut, JS, URL, CSS | Un même échappement ne convient pas à tous les contextes |
> | **BOLA / IDOR** | Accès à un objet d'un autre utilisateur en changeant son identifiant | La vérification doit porter sur la propriété de la ressource, pas sur le rôle seul |
> | **Fail closed** | En cas d'erreur de contrôle, refuser l'accès | Un `catch` qui laisse passer contourne l'authentification |
> | **SAST** | Analyse statique du code source | Voit mal les flux dynamiques, la configuration et les dépendances |
> | **SCA** | Analyse des dépendances et de leurs vulnérabilités | Ne détecte pas un `postinstall` malveillant ni une justification d'exception |
> | **DAST** | Test dynamique de l'application en cours d'exécution | Ne couvre que les chemins exposés et testés |
> | **Fuzzing** | Génération d'entrées aléatoires/guidées pour trouver crashs et invariants | Ne remplace pas le test de logique métier et d'autorisation |
> | **Secrets scanning** | Détection de secrets dans code, historique et artefacts | Une clé générée à l'exécution ou dans un log n'est pas vue |
> | **Dépendance directe / transitive** | Paquet utilisé / paquet tiré par un autre | Le risque vient souvent d'une transitive non verrouillée |
> | **Confusion de dépendances** | Faire résoudre un nom interne vers un registre public malveillant | Scope, registre privé et vérification du nom ne suffisent pas sans lockfile |
> | **Typosquatting / dependency confusion** | Nom proche d'un paquet légitime / usurpation d'un nom interne | Vérifiez le mainteneur, la provenance et l'âge du paquet |
> | **Lockfile / intégrité** | Fige versions et empreintes des dépendances | Sans lockfile ou sans vérification d'intégrité, le build n'est pas reproductible |
> | **`postinstall` / scripts de build** | Code exécuté pendant l'installation des dépendances | C'est une exécution de code arbitraire dans le runner ou le développeur |
> | **Revue orientée sécurité** | Lecture ciblée des flux de confiance, entrées, autorisations, secrets et erreurs | Approuver sans contexte ou sans comprendre le flux laisse passer le risque |
>
> **Analogie de départ** : une application est un bâtiment avec plusieurs portes (entrées). Valider aux frontières, c'est contrôler les badges à chaque porte ; le paramétrage, c'est remettre un courrier au guichet sans le lire à travers le mur ; BOLA, c'est ouvrir le casier d'un autre avec son propre badge. SAST regarde les plans, DAST essaie les portes, le fuzzing secoue les poignées, SCA inspecte les matériaux fournis.
>
> **Lecture pas à pas d'une fonction exposée** : 1) qui appelle et avec quelle identité ? 2) quelles données entrent et sont-elles validées ? 3) l'autorisation porte-t-elle sur cette ressource précise ? 4) où vont les données (sink) et sont-elles paramétrées/encodées ? 5) que voit-on en cas d'erreur ou de log ? 6) quelles dépendances sont exécutées ? 7) quel test prouve le refus ?

Le code sécurisé repose sur des **invariants** plus que sur une liste de scanners : valider aux frontières, autoriser par ressource et refuser par défaut, paramétrer les requêtes, encoder selon le contexte, utiliser de la cryptographie éprouvée, échouer fermé et journaliser sans données sensibles. Ces principes rendent les erreurs difficiles à écrire : par exemple, une fonction de dépôt qui exige l'identité de l'utilisateur empêche structurellement le **BOLA** (accès à l'objet d'un autre), au lieu de compter sur la discipline de chaque contrôleur.

Les outils ont des angles morts complémentaires. **SAST** analyse le code mais comprend mal les flux dynamiques et les configurations ; **SCA** trouve les dépendances vulnérables mais pas un `postinstall` malveillant ; **DAST** teste l'application en cours mais seulement les chemins exposés ; le **fuzzing** trouve des crashs et des invariants mais pas toutes les logiques métier ; le scan de secrets ne voit pas une clé générée à l'exécution. Il faut relier ces contrôles à des risques concrets et réduire le bruit pour qu'ils restent utiles.

La **chaîne de dépendances** est une surface d'exécution : lockfiles, scripts d'installation, confusion de dépendances, typosquatting, actions CI épinglées par digest, curation et délai d'adoption. Enfin, la revue de code et les assistants IA sont des outils, pas des autorités : ils peuvent suggérer du code vulnérable ou exposer des secrets. Le module apprend à conduire une revue orientée sécurité et à gérer les exceptions de façon traçable.

## 3.1 Pourquoi le code et les dépendances restent la première surface

En 2026, une application typique contient **beaucoup plus de code tiers que de code écrit par l'équipe**. Une API de quelques milliers de lignes embarque des centaines de paquets directs et transitifs, des images de base, des actions de CI et des générateurs. Le risque ne se limite donc pas aux erreurs de vos développeurs : il inclut **tout code exécuté à votre place**, y compris pendant l'installation et la construction.

Deux modes opératoires dominent :

1. **La faille classique dans votre code** : contrôle d'accès incomplet, injection, cryptographie faible, désérialisation, SSRF, logique métier abusive. Ces défauts sont trouvés par la revue, le SAST, le DAST et les tests. Ils restent fréquents car ils naissent de compromis de conception, pas seulement d'erreurs de syntaxe.
2. **L'exécution de code tiers** : un paquet npm exécute `postinstall` dans votre runner, une source Python exécute `setup.py`, une action GitHub fait `curl | bash`, un générateur de code lance un script. L'attaquant n'a pas besoin de trouver une faille dans votre logique : il lui suffit que vous installiez sa version.

Le « shift left » mal compris consiste à ajouter toujours plus de scanners en espérant couvrir les deux. Un scanner SAST ne voit pas un `postinstall` malveillant ; un scanner de dépendances ne voit pas une autorisation manquante ; un scanner de secrets ne voit pas une clé générée à l'exécution. Il faut donc **des contrôles différents pour des risques différents**, reliés par des invariants et des tests.

### Les invariants du code sécurisé

Le code sécurisé n'est pas une propriété binaire ni la chasse aux injections. C'est l'application systématique de quelques invariants :

| Invariant | Pratique concrète | Piège courant |
|---|---|---|
| **Valider aux frontières, faire confiance à l'intérieur** | Schémas stricts (JSON Schema, Pydantic, Zod, Bean Validation), normalisation, refus des champs inconnus | Validation dispersée dans les contrôleurs, désaccords entre services |
| **Contrôle d'accès centralisé et refus par défaut** | Autorisation par ressource (objet) dans une couche unique, politiques testées, *deny by default* | Vérifier « connecté » mais pas « propriétaire » (BOLA, n°1 de l'API Top 10) |
| **Requêtes paramétrées et encodage contextuel** | ORM/requêtes préparées, templates avec échappement par défaut, encodage selon le contexte HTML/JS/URL/CSS | Concaténation SQL, `innerHTML`, templates « auto » |
| **Cryptographie éprouvée** | TLS 1.3/1.2 bien configuré, AES-GCM, Argon2id, KMS/HSM, bibliothèques matures | Crypto maison, IV réutilisé, clés en dur, MD5/SHA-1 pour les mots de passe |
| **Échec fermé et erreurs maîtrisées** | Refus par défaut, timeouts, limite de taille, codes d'erreur génériques, journalisation sans données sensibles | Stack traces exposées, bascule en mode permissif, exception avalée |
| **Journalisation et alertes utiles** | Événements de sécurité structurés, corrélation, alertes sur les échecs d'autorisation et pics | Logs sans contexte, pas d'alerte, logs contenant jetons et PII |
| **Surface minimale** | Désactiver les fonctionnalités inutiles, supprimer les endpoints et dépendances mortes, durcissement des en-têtes | Dépendances de démo en production, endpoints de debug |

### Voir la différence sur du code réel

**Contrôle d'accès (BOLA/IDOR)**. La version vulnérable vérifie que l'utilisateur est connecté, mais pas que la facture lui appartient :

```python
# Vulnérable : l'identifiant de l'objet vient du client, aucune vérification de propriétaire
@app.get("/invoices/<int:invoice_id>")
def get_invoice(invoice_id: int, user=Depends(current_user)):
    return db.get_invoice(invoice_id)
```

```python
# Corrigé : la requête est scopée par l'identité ; l'absence de résultat renvoie 404
@app.get("/invoices/<int:invoice_id>")
def get_invoice(invoice_id: int, user=Depends(current_user)):
    invoice = db.get_invoice_for_user(invoice_id, user.id)
    if invoice is None:
        raise HTTPException(status_code=404)
    return invoice
```

Le second exemple n'est pas seulement « plus sûr » : il rend l'oubli difficile, car la fonction de dépôt ne permet pas de lire une facture sans identité. C'est l'idée d'un **invariant** : la sécurité est portée par l'API interne, pas par la discipline de chaque contrôleur.

**Injection SQL et commande**. Concaténer une entrée dans une requête ou une commande est toujours une erreur, même avec un « nettoyage » :

```python
# Vulnérable
cur.execute("SELECT * FROM users WHERE email = '" + email + "'")

# Corrigé (paramètres liés)
cur.execute("SELECT * FROM users WHERE email = %s", (email,))

# Vulnérable (shell)
os.system("convert " + filename + " out.png")

# Corrigé (pas de shell, arguments séparés, validation du chemin)
subprocess.run(["convert", safe_path, "out.png"], check=True, timeout=30)
```

**Désérialisation et crypto**. Ne désérialisez jamais de données non fiables avec `pickle`, `yaml.load` (sans `SafeLoader`), `ObjectInputStream` ou équivalent. Pour les mots de passe, utilisez Argon2id ou bcrypt avec un coût calibré ; pour le chiffrement, AES-GCM avec un nonce aléatoire unique par message et des clés gérées par un KMS/coffre, jamais dans le code.

Pourquoi ces trois exemples réapparaissent-ils dans presque tous les audits ? Parce qu'ils partagent le même modèle de menace : une donnée contrôlée par l'utilisateur traverse une frontière sans être requalifiée. Dans l'injection SQL, la chaîne `email` est concaténée dans la grammaire SQL ; peu importe qu'elle soit nettoyée par une liste noire, elle reste du texte interprété par le moteur. La requête paramétrée change ce mécanisme : le moteur reçoit séparément la requête et les valeurs, et ne confond jamais les deux, même si la valeur contient `' OR 1=1 --`. Dans l'injection de commande, `os.system` passe la chaîne à `/bin/sh`, qui réinterprète les métacaractères (`;`, `|`, `$()`). `subprocess.run([...], shell=False)` ne fait pas d'échappement magique : il transmet directement un tableau d'arguments à `execve`, sans shell intermédiaire. Il reste cependant nécessaire de valider le chemin ou l'hôte, car un argument bien transmis peut quand même être dangereux (`convert` peut lire un fichier arbitraire ou déclencher un décodeur vulnérable). Enfin, le BOLA n'est pas une injection : c'est un défaut d'autorisation. Le test à écrire est donc asymétrique : une requête valide de B sur la ressource de A doit renvoyer 404 ou 403, et non 200. Un scénario complet relie ces points : un endpoint `/fetch?url=` sans liste blanche permet à un attaquant d'atteindre le métadonnées cloud `169.254.169.254` et d'en extraire des identifiants temporaires ; chaque couche (validation du schéma d'URL, résolution DNS contrôlée, blocage des plages privées, client HTTP avec `verify=True`, timeouts et redirections bornées) ferme une partie du chemin, et aucune ne suffit seule.

## 3.2 OWASP Top 10:2025 et ASVS 5.0 : les utiliser pour de vrai

### Lire l'OWASP Top 10 2025

| # | Catégorie 2025 | Ce que cela recouvre | Questions à poser en revue |
|---|---|---|---|
| A01 | Broken Access Control | Absence de contrôle par objet, élévation horizontale/verticale, CORS trop large | « Qui a le droit d'accéder à **cet** objet ? Comment le test le prouve-t-il ? » |
| A02 | Security Misconfiguration | Valeurs par défaut, debug, comptes anonymes, en-têtes manquants, stockage public | « Que voit un attaquant qui connaît le framework ? » |
| A03 | **Software Supply Chain Failures** | Dépendances directes et transitives, builds, outils, IDE, pipelines, registres | « D'où vient ce composant, qui l'a construit, et l'avons-nous vérifié ? » |
| A04 | Cryptographic Failures | Données en clair, algorithmes faibles, clés mal gérées, TLS mal configuré | « Où sont les clés, qui y accède, et comment les fait-on tourner ? » |
| A05 | Injection | SQL, commande, template, LDAP, NoSQL, en-têtes | « Cette entrée est-elle interprétée ou seulement transportée ? » |
| A06 | Insecure Design | Abus de logique métier, limites de confiance, quotas absents | « Quel scénario d'abus n'a pas de contre-mesure ? » |
| A07 | Authentication Failures | MFA absente, bourrage d'identifiants, sessions faibles, réinitialisation | « Que se passe-t-il après le vol d'un cookie de session ? » |
| A08 | Software or Data Integrity Failures | Mises à jour non signées, désérialisation, artefacts non vérifiés | « Comment sait-on que ce binaire/cet artefact est celui attendu ? » |
| A09 | Security Logging & Alerting Failures | Pas de journalisation, pas d'alerte, conservation insuffisante | « Si ce contrôle échoue, qui le sait et en combien de temps ? » |
| A10 | Mishandling of Exceptional Conditions | Erreurs non gérées, états incohérents, épuisement de ressources | « Que se passe-t-il si l'étape 2 échoue après l'étape 1, ou si le service appelé ne répond jamais ? » |

Chaque catégorie est une **source de tests**. Pour A01, un test d'autorisation négatif (utilisateur B qui demande la facture de A) ; pour A05, un test qui injecte une apostrophe ou une commande ; pour A10, un test qui coupe la dépendance pendant la transaction. L'OWASP Top 10 sert à prioriser les conversations ; il ne remplace pas une checklist exhaustive.

Le piège d'une utilisation naïve est de transformer une catégorie en case à cocher (« avons-nous un WAF ? ») au lieu de la relier à un scénario d'abus et à une preuve. Prenez A03 (Software Supply Chain Failures) : la catégorie ne dit pas « installer Dependabot », elle interroge toute la chaîne, du choix du paquet à l'exécution du build. Un exercice utile consiste à dérouler un scénario d'attaque en trois lignes : un mainteneur npm compromis publie une version avec un `postinstall` qui lit `process.env`, le job de release l'installe avec un jeton de publication disponible, et la version signée part sur le registre. À partir de ce récit, vous identifiez les controles qui cassent le scénario (scripts désactivés, délai d'adoption, job de build isolé sans jeton, vérification de l'artefact avant publication) et vous savez lesquels tester. Pour A06 (Insecure Design), le test ne peut pas être un scanner : il faut un abus de logique documenté et une contre-mesure testée (quota par utilisateur, limite de taille, machine à états). C'est pour cela que les référentiels sont complémentaires : Top 10 pour la sensibilisation et la priorisation, ASVS pour les exigences vérifiables, API Top 10 pour les API, et vos propres tests de non-régression pour prouver que les contrôles retenus restent actifs.

### ASVS 5.0 en pratique

**ASVS 5.0 (mai 2025)** remplace la version 4.0.3 : environ 350 exigences réparties en 17 chapitres, toujours trois niveaux (L1 socle, L2 standard, L3 haute assurance). Les identifiants ont changé pour la grande majorité des exigences (mapping 4.x → 5.0 fourni par l'OWASP). Pour un senior, l'usage le plus rentable est :

1. **Choisir le niveau cible par type d'application et par fonction** : L2 pour une API exposée, L3 pour l'authentification et les fonctions d'administration. Le niveau se décide par le risque, pas par habitude.
2. **Transformer les exigences pertinentes en critères d'acceptation testables** dans les user stories. Exemple : « Les cookies de session sont `Secure`, `HttpOnly`, `SameSite=Lax` ou `Strict`, avec une durée de vie bornée et une rotation après authentification. » Le test associé vérifie les attributs du cookie et le scénario de fixation de session.
3. **Utiliser les chapitres comme grille de revue de conception** : authentification, sessions, contrôle d'accès, validation, cryptographie, gestion des erreurs, journalisation, protection des données, communications, API, fichiers, configuration, dépendances, etc.
4. **Documenter les décisions de sécurité** (*security decisions*) comme le demande ASVS 5 : c'est ce qui rend l'audit défendable. Une décision, c'est un choix + sa justification + la preuve + le propriétaire.

L'**API Security Top 10:2023** reste l'édition courante en 2026 : BOLA (API1), Broken Authentication (API2), BOPLA (API3, exposition de propriétés sensibles en masse), consommation non bornée (API4), BFLA (API5, autorisation au niveau fonction), flux métier sensibles (API6), SSRF (API7), mauvaise configuration (API8), inventaire incomplet (API9), consommation non sûre d'API tierces (API10). Les APIs sont aussi des surfaces d'IA : voyez le Module 9.

> **Piège**
> Copier les 350 exigences ASVS dans un tableur sans les relier à des tests et à des propriétaires produit un « théâtre de conformité ». Choisissez 15 à 25 exigences critiques pour votre produit, écrivez les tests qui échouent si le contrôle disparaît, et ajoutez le reste au fil de l'eau.

## 3.3 Comment fonctionnent réellement les outils d'analyse

| Contrôle | Où | Force | Limites | Outils représentatifs |
|---|---|---|---|---|
| **Secrets** | pre-commit, push, CI, historique | Bloque la fuite avant le dépôt | Faux positifs, secrets encodés/obfusqués | gitleaks, TruffleHog, protection push GitHub/GitLab, GitGuardian |
| **SAST** | IDE, pré-commit, PR, CI | Détecte les motifs dangereux dans le code et les flux simples | Beaucoup de bruit, peu de compréhension du contexte métier | Semgrep, CodeQL, SonarQube, Snyk Code |
| **SCA / dépendances** | PR, CI, registre | Identifie les CVE des dépendances directes et transitives | Ne dit pas si la fonction vulnérable est atteinte ou exposée | Trivy, Grype, OSV-Scanner, Dependabot, Renovate |
| **IaC** | PR, CI | Corrige les mauvaises configurations avant déploiement | Couverture partielle, dérive entre code et réalité | Checkov, Trivy config, KICS, Conftest/OPA |
| **DAST** | CI sur staging, pré-release | Trouve des failles d'exécution (auth, config, injections) | Lent, couverture limitée, nécessite un environnement représentatif | OWASP ZAP, Nuclei (templates ciblés), Schemathesis (API) |
| **Fuzzing / tests de propriété** | CI planifiée | Trouve les crashs et cas limites profonds | Nécessite du temps et un corpus | OSS-Fuzz/ClusterFuzzLite, Atheris, Jazzer, cargo-fuzz, `go test -fuzz` |
| **Revue humaine** | PR, conception | Contexte, logique métier, autorisations, secrets d'architecture | Ne passe pas à l'échelle sans outillage ni compétence | Code owners, checklists, pair review |

### SAST : analyse de motifs et analyse de flux

Un SAST comme **Semgrep** analyse l'AST (arbre syntaxique abstrait) et cherche des **motifs** : appels de fonction, arguments, chaînes de caractères, combinaisons. C'est rapide, explicable, et facile à étendre par des règles maison. Un SAST comme **CodeQL** construit en plus une base de données sémantique du code pour suivre les **flux de données** de sources (entrées HTTP, paramètres) vers des sinks (requêtes SQL, `eval`, `exec`) en passant par des sanitizeurs.

Cette différence explique les comportements observés :

- Un analyseur de motifs détecte `verify=False` ou `subprocess.run(..., shell=True)` avec une entrée utilisateur, mais rate une injection répartie sur trois fonctions.
- Un analyseur de flux suit la donnée à travers les fonctions et les classes, mais avec des limites : réflexion, injection de dépendances, code généré, appels dynamiques. Il produit parfois des faux positifs (le sanitizeur n'est pas reconnu) et des faux négatifs (le flux sort de son périmètre).

Pour lire un rapport SAST sans le subir, distinguez trois informations : le **point d'entrée** (source), le **point sensible** (sink) et le **chemin** qui les relie. Une alerte « SQL injection » sans chemin exploitable est une hypothèse ; une alerte avec un chemin `request.args -> concat -> execute` est un fait à corriger ou à justifier. Les moteurs de flux construisent un graphe d'appels et de données, appliquent des règles de *taint* (une donnée utilisateur est « souillée » jusqu'à ce qu'un sanitizeur reconnu la blanchisse) et coupent parfois les chemins interprocéduraux ou les callbacks. C'est pourquoi une même base de code produit des résultats différents selon l'outil et la configuration. En pratique, commencez par les règles maison à forte confiance sur des motifs que vous contrôlez (`verify=False`, `shell=True`, secrets en dur), puis ajoutez les règles de flux pour les injections et les SSRF. Pour chaque catégorie, choisissez un propriétaire et un seuil : une alerte `ERROR` sur une règle maison doit bloquer la PR, une alerte `WARNING` sur une règle générique peut créer un ticket. Un rapport SARIF contient le fichier, la ligne, la règle et souvent le chemin ; stockez-le à côté du commit pour pouvoir comparer deux exécutions et mesurer si la dette augmente ou diminue.

Écrire une règle Semgrep maison est un excellent exercice de compréhension. Exemple de règle TLS :

```yaml
rules:
  - id: python-tls-verify-disabled
    languages: [python]
    severity: ERROR
    message: "Vérification TLS désactivée : utilisez verify=True ou un bundle CA explicite."
    metadata:
      category: security
      cwe: ["CWE-295"]
    patterns:
      - pattern: requests.$METHOD(..., verify=False, ...)
```

Exemple de règle plus précise sur `eval` avec une source HTTP (motif et métavariable) :

```yaml
rules:
  - id: python-eval-request-data
    languages: [python]
    severity: ERROR
    message: "Ne passez pas de données de requête à eval()."
    patterns:
      - pattern: eval($X)
      - pattern-inside: |
          def $F(request, ...):
            ...
      - metavariable-pattern:
          metavariable: $X
          patterns:
            - pattern: request.$ATTR
```

**Règles de conception de la chaîne** :

- **Diff-aware** : l'analyse de PR cible le diff, l'analyse complète tourne sur la branche principale selon un planning. On évite de bloquer une PR sur une dette ancienne qui n'a rien à voir.
- **SARIF** : normalisez les résultats pour les injecter dans le code scanning, le SIEM ou le tableau de bord. Chaque résultat a un identifiant stable, un propriétaire, un statut (ouvert, accepté, faux positif, corrigé).
- **Bruit maîtrisé** : toute règle doit avoir un propriétaire. Un scanner avec 80 % de faux positifs est désactivé par les équipes. Utilisez les baselines, les annotations `nosemgrep` justifiées, les exclusions de répertoires de test, et revoyez ces exclusions en PR.
- **Gates graduées** : pré-commit en avertissement, PR bloquante pour les nouveaux secrets et les règles haute confiance, nightly pour le reste, SLA pour la dette. La gate bloquante est réservée à ce qui est **certain et actionnable**.

```bash
# Pipeline : SAST + secrets + dépendances (à adapter à votre plateforme)
semgrep scan --config p/ci --config ./semgrep-rules --sarif --output semgrep.sarif --error
gitleaks git --redact --report-format sarif --report-path gitleaks.sarif
trivy fs --scanners vuln,secret,misconfig --format sarif --output trivy.sarif .
```

### SCA : pourquoi les scanners ne sont pas d'accord

Un scanner SCA lit vos manifestes et surtout votre **lockfile**, résout le graphe des dépendances et compare les versions aux bases de vulnérabilités (OSV, GHSA, NVD, avis éditeurs). Trois raisons expliquent les divergences entre outils :

1. **Périmètre** : l'un scanne le système de fichiers (y compris les paquets OS de l'image), l'autre seulement le lockfile applicatif ; l'un inclut les dépendances de développement, l'autre non.
2. **Sources de vulnérabilités** : OSV agrège plusieurs bases avec des délais de synchronisation différents ; certains outils ajoutent des règles propres ou des correctifs rétroportés par la distribution.
3. **Graphe** : les versions résolues dépendent du gestionnaire, des *peer dependencies*, des résolutions forcées et des paquets optionnels.

Ne cherchez pas « le bon scanner » : choisissez une source de vérité (souvent OSV + avis éditeurs), documentez le périmètre, et **dédupliquez par identifiant de vulnérabilité et par composant réellement présent dans l'artefact** (le SBOM du Module 5).

### DAST, fuzzing et tests de propriété

Le DAST (OWASP ZAP, Nuclei avec templates ciblés) teste l'application qui tourne : authentification, sessions, contrôle d'accès, en-têtes, injections visibles. Il nécessite un environnement représentatif et des comptes de test ; un DAST non authentifié ne voit qu'une fraction de la surface. Le fuzzing (Atheris, Jazzer, `go test -fuzz`, cargo-fuzz) et les tests basés sur les propriétés (« pour toute entrée, la sortie ne doit jamais contenir… ») trouvent des crashs et des cas limites que ni le SAST ni les tests d'exemple ne voient. Réservez-les aux parseurs, protocoles et fonctions critiques, avec du temps CPU planifié.

> **Piège**
> Le `fail-on` trop agressif sur des scanners bruyants pousse les équipes à ajouter `continue-on-error: true` ou `--exit-code 0` partout. Vous perdez alors toute détection. Préférez des seuils explicites (ex. échec sur `HIGH`/`CRITICAL` exploitables et vérifiés, ou sur les règles personnalisées haute confiance), un rapport visible et un suivi de dette.

## 3.4 Dépendances : le risque est dans l'installation

Une dépendance n'est pas seulement du code lu à l'exécution : c'est **du code exécuté pendant l'installation** (scripts `postinstall`/`prepare`, `.pth` Python, hooks de build) et **du code exécuté dans votre CI** avec vos jetons. Les attaques Shai-Hulud et Mini Shai-Hulud (npm, 2025-2026) ont utilisé des scripts d'installation et des hooks de publication pour voler des identifiants et se propager.

### Comprendre les scripts d'installation

Avec npm, `npm install` exécute pour chaque paquet les scripts de cycle de vie définis dans son `package.json` : `preinstall`, `install`, `postinstall`, `prepare` (et pour certains paquets `prepublishOnly`). Un paquet malveillant n'a donc pas besoin d'être importé par votre code : il suffit qu'il soit installé. Le script s'exécute avec les droits de l'utilisateur qui installe et voit **toutes les variables d'environnement** du processus : jetons de publication, jetons OIDC, chemins de coffres, fichiers `~/.npmrc`, clés SSH.

En Python, un paquet source (`.tar.gz` sans wheel) exécute son `setup.py` ; les wheels sont préférables. Les index privés et les noms internes ajoutent le risque de **dependency confusion** : si votre paquet interne `acme-auth` n'est pas réservé sur le registre public, un attaquant peut publier `acme-auth` sur npm/PyPI avec une version supérieure, et un gestionnaire mal configuré préférera la version publique.

Le mécanisme d'exploitation tient en quelques étapes qu'il faut savoir reconnaître dans les journaux. L'attaquant publie une version légitime en apparence, puis un script `postinstall` lit `process.env` et les fichiers accessibles (`~/.npmrc`, `~/.gitconfig`, jetons de CI), exfiltre vers un domaine contrôlé et parfois se réécrit dans d'autres paquets ou modifie le `package.json` pour persister. Sur un runner CI, ce script s'exécute avec le compte du runner et voit les variables du job, y compris les jetons de publication si le job les expose. Verrouiller les versions ne suffit donc pas : un lockfile fige une version qui peut être malveillante, et une mise à jour de sécurité légitime peut être le vecteur. La défense combine plusieurs barrières : refuser les scripts par défaut, n'autoriser que les paquets qui en ont réellement besoin avec une version épinglée, inspecter l'archive avant adoption, et séparer le job d'installation du job qui détient des privilèges. Lorsque vous inspectez un paquet, lisez aussi les fichiers que le script appelle (`install.js`, `scripts/`) et pas seulement la ligne `postinstall` : un script peut être une ligne anodine qui charge un fichier obfusqué. Enfin, considérez que les paquets de développement s'exécutent aussi sur les postes des développeurs, où se trouvent souvent des jetons de session et des clés SSH.

### Mesures techniques minimales

- **Lockfile obligatoire et vérifié** : `npm ci`, `pnpm install --frozen-lockfile`, `yarn install --immutable`, `uv sync --locked`/`pip install --require-hashes`. Refusez les installations qui résolvent des versions à la volée.
- **Intégrité** : les lockfiles récents contiennent des hashes d'intégrité. Vérifiez qu'ils ne sont pas désactivés ni régénérés sans revue. Un `git diff` de lockfile dans une PR est un signal de sécurité : de nouveaux paquets, des sources inattendues (Git, tarball, registre non standard) ou un changement massif de versions doivent être revus.
- **Scripts d'installation** : désactivez-les par défaut (`npm` : `.npmrc` avec `ignore-scripts=true` ; `pnpm` 10+ : `onlyBuiltDependencies` explicite ; Bun : `trustedDependencies` ; Python : privilégier les wheels et bloquer les builds de sdists non approuvées). Réactivez uniquement les paquets qui en ont besoin, listés et revus.

```ini
# .npmrc versionné dans le dépôt
ignore-scripts=true
audit=true
fund=false
```

```yaml
# pnpm-workspace.yaml (pnpm 10+) : autoriser uniquement les scripts nécessaires
onlyBuiltDependencies:
  - esbuild
  - sharp
```

- **Inspecter avant d'adopter** : téléchargez l'archive et lisez le `package.json` (scripts) et les fichiers d'installation. Exemple :

```bash
mkdir inspect-pkg && cd inspect-pkg
npm pack some-package@1.2.3 --ignore-scripts
tar -xOf some-package-1.2.3.tgz package/package.json | jq '{name,version,scripts}'
```

- **Délai d'adoption (*cooldown*)** : n'adoptez pas une version publiée il y a quelques minutes. Renovate (`minimumReleaseAge`) et Dependabot (`cooldown`) permettent de laisser à la communauté et aux registres le temps de détecter un paquet malveillant. Les mises à jour de sécurité critiques peuvent contourner le délai.
- **Registre privé et curation** : proxy/miroir (Artifactory, Nexus, registre OCI, proxy npm), allowlist d'organisations/paquets pour les dépendances critiques, blocage des paquets récemment publiés ou sans provenance, quarantaine. Vérifiez les noms (typosquatting, *slopsquatting*) et les mainteneurs.
- **Dépendances inutiles** : supprimez-les. Le paquet le plus sûr est celui qui n'est pas installé. Préférez les bibliothèques standard pour les usages simples.
- **Trusted publishing** : pour les registres publics, le *trusted publishing* (npm, PyPI) réduit le risque de vol de jeton de publication — mais ne protège pas contre un workflow compromis qui publie lui-même le paquet malveillant (voir Module 4).

```yaml
# .github/dependabot.yml — exemple avec délai de refroidissement
version: 2
updates:
  - package-ecosystem: "npm"
    directory: "/"
    schedule:
      interval: "daily"
    cooldown:
      default-days: 3
      semver-major-days: 14
      semver-minor-days: 7
      semver-patch-days: 2
    groups:
      dev-dependencies:
        dependency-type: "development"
```

```json
// renovate.json — exemple minimal
{
  "extends": ["config:recommended"],
  "minimumReleaseAge": "3 days",
  "osvVulnerabilityAlerts": true,
  "pinDigests": true,
  "packageRules": [
    { "matchUpdateTypes": ["major"], "minimumReleaseAge": "14 days" }
  ]
}
```

### Attaques 2026 : ce que Mini Shai-Hulud a changé

En mai 2026, la vague **Mini Shai-Hulud** a compromis des dizaines de paquets npm (dont l'écosystème TanStack : 84 versions malveillantes sur 42 paquets, CVE-2026-45321) et des paquets PyPI, puis a touché UiPath, Mistral, guardrails-ai et d'autres, avant une seconde vague liée à AntV (639 versions, 323 paquets). Le vecteur combinait :

1. une exécution de code non fiable via `pull_request_target` (une PR malveillante exécutée dans le contexte privilégié) ;
2. un **empoisonnement du cache** GitHub Actions : le cache écrit par le job de PR est restauré par le workflow de release ;
3. l'extraction de **jetons OIDC depuis la mémoire du runner** (`/proc/<pid>/mem`) — le jeton est éphémère, mais l'attaquant le lit pendant qu'il est valide ;
4. une publication via le **trusted publishing légitime** du projet, ce qui rend la version malveillante « officielle » et signée.

Conséquences pratiques : isolez les workflows de PR (pas de cache partagé, pas de secrets, pas d'écriture), traitez les caches comme des **artefacts non fiables** entre contextes de confiance, ne donnez pas `id-token: write` à un job qui exécute des dépendances non vérifiées, et surveillez les publications inattendues (version, heure, mainteneur, diff) même lorsqu'elles proviennent du pipeline officiel. Une dépendance « de confiance » peut devenir malveillante **à l'intérieur même de votre chaîne de publication**.

### Dépendances transitives et SBOM

Un paquet que vous déclarez peut entraîner des dizaines de dépendances transitives que vous n'avez jamais relues. Le SBOM (Module 5) est le seul moyen fiable de savoir ce qui est réellement dans votre artefact. Combinez-le avec l'analyse de vulnérabilités (OSV, GHSA, NVD) et, quand vous le pouvez, avec l'**atteignabilité** (l'outil indique si le code vulnérable est appelé) et le **VEX**.

## 3.5 Revue de code et *definition of done* sécurisée

La revue humaine reste le meilleur endroit pour attraper les défauts de logique d'autorisation, les secrets d'architecture et les contournements de conception. Une revue efficace tient en quelques questions ciblées. **Checklist de revue (10 points)** :

1. **Autorisation** : la nouvelle route/fonction vérifie-t-elle l'accès **à l'objet** et pas seulement l'authentification ? Les tests couvrent-ils un utilisateur d'un autre tenant/rôle ?
2. **Données sensibles** : le diff ajoute-t-il des logs, des messages d'erreur ou des réponses exposant jetons, PII, chemins internes ou secrets de configuration ?
3. **Entrées** : les nouvelles entrées sont-elles validées par un schéma, bornées (taille, profondeur, temps) et refusées par défaut ?
4. **Secrets** : aucun secret, aucune clé, aucun `.env` réel ; les variables sont-elles injectées par la plateforme et jamais loguées ?
5. **Cryptographie** : s'appuie-t-elle sur une bibliothèque éprouvée et des paramètres à jour ? Pas de IV/nonce réutilisé, pas de comparaison non constante pour les secrets ?
6. **Ordre des opérations et échecs** : que se passe-t-il si une étape échoue, est rejouée ou exécutée en parallèle (idempotence, transaction, *fail closed*) ?
7. **Dépendances et scripts** : le lockfile change-t-il de façon inattendue ? un nouveau paquet ajoute-t-il des scripts d'installation ou une source non approuvée ?
8. **CI et permissions** : le workflow modifié élargit-il les permissions, utilise-t-il des expressions `${{ github.event.* }}` dans `run:` ou exécute-t-il du code de fork avec des secrets ?
9. **Configuration** : les valeurs par défaut sont-elles sûres (CORS, cookies, TLS, debug, en-têtes) ?
10. **Tests** : existe-t-il un test qui échoue si le contrôle est retiré ? (test d'autorisation négatif, test de rejet d'entrée, test de non-régression de sécurité)

**Comment lire un diff en pratique** : ouvrez d'abord les fichiers de configuration, de dépendances et de CI (ils changent rarement et ont un fort impact) ; puis les contrôleurs et les routes (autorisation, validation) ; puis la logique de service et de dépôt (requêtes, transactions) ; enfin les tests (cherchez le test négatif manquant). Un commentaire de revue utile est précis et propose une correction : « Ici, `invoice_id` est chargé sans filtre sur `user.id` : un utilisateur B peut lire la facture de A. Peux-tu passer par `get_invoice_for_user` et ajouter un test 404 croisé ? »

Cette méthode a une limite : un diff bien présenté peut sembler correct parce que le code « utilise une fonction sûre » sans que le lecteur vérifie ce qu'elle fait réellement. Scénario fréquent en revue : une route ajoute un paramètre `tenant_id` lu dans le corps de la requête, puis le transmet au dépôt en croyant que le filtre est implicite. Le diff ne contient aucune chaîne SQL, le SAST ne dit rien, et pourtant un client peut choisir un autre tenant. Le test qui manque est un test d'intégration avec deux tenants : le client A demande l'objet de B, la réponse doit être 403 ou 404, et le journal d'audit doit garder la trace de la tentative. Pour les changements de CI et de dépendances, le raisonnement est le même : cherchez ce qui gagne du pouvoir (nouvelles permissions, nouveau secret exposé, nouveau script exécuté) plutôt que ce qui « a l'air normal ». Documentez dans la PR la décision de sécurité et la preuve associée (test, rapport, schéma) : six mois plus tard, c'est cette trace qui permettra de répondre à un audit ou de comprendre pourquoi une exception avait été acceptée.

**Definition of Done sécurisée (exemple)** : tests unitaires/intégration verts ; SAST et secrets sans nouveau constat bloquant ; dépendances sans vulnérabilité critique/élevée joignable non acceptée ; revue par code owner ; données de test non réelles ; documentation de la décision de sécurité mise à jour ; télémétrie de sécurité ajoutée si le comportement change.

### Code généré par IA : le nouveau canal

Les assistants de code et agents autonomes sont désormais dans la boucle de développement. Trois risques concrets :

- **Code vulnérable plausible** : les modèles produisent du code qui compile et « marche », mais avec des défauts d'autorisation, de validation ou de crypto. La revue humaine ne doit pas être déléguée.
- **Exfiltration de contexte** : un dépôt, un fichier `AGENTS.md` ou une dépendance peut contenir des instructions injectées (*prompt injection*) ; un agent qui a accès au shell, aux secrets ou au réseau peut les exfiltrer.
- **Provenance et licence** : code généré sans traçabilité, dépendances inventées (*hallucinated packages*) qui peuvent être enregistrées par un attaquant (typosquatting assisté par IA, ou *slopsquatting*).

Contrôles : aucun secret dans l'environnement de l'agent ; sandbox et politique réseau en sortie ; approbation humaine pour les actions d'écriture (push, publication, changement d'infrastructure) ; revue de code inchangée ; journalisation des appels d'outils ; inventaire des assistants et extensions autorisés ; vérification que chaque dépendance suggérée existe réellement, est maintenue et provient du bon auteur. Le Module 9 détaille ce point.

## 3.6 TP 3 — Pipeline d'analyse avec bruit maîtrisé

**Objectif** : monter une chaîne SAST/SCA/secrets sur un dépôt d'entraînement, trier les résultats, corriger, et transformer un constat en règle ou en décision traçable.

**Prérequis** : `git`, `gitleaks`, `semgrep`, `trivy`, `grype` (ou `osv-scanner`), `jq`. Aucun secret réel : toutes les valeurs sont factices et destinées à être détectées.

### Étape 1 — Créer le dépôt vulnérable (15 min)

```bash
mkdir tp3-code && cd tp3-code
git init -b main
mkdir -p app semgrep-rules .github/workflows

cat > app/app.py <<'EOF'
from flask import Flask, request
import requests, sqlite3, subprocess

app = Flask(__name__)

@app.get("/fetch")
def fetch():
    url = request.args.get("url")
    # Vulnérable : SSRF + TLS désactivé
    return requests.get(url, verify=False, timeout=5).text

@app.get("/user")
def user():
    email = request.args.get("email", "")
    con = sqlite3.connect("app.db")
    # Vulnérable : injection SQL par concaténation
    row = con.execute("SELECT id, email FROM users WHERE email = '" + email + "'").fetchone()
    return {"user": row}

@app.get("/ping")
def ping():
    host = request.args.get("host", "localhost")
    # Vulnérable : injection de commande via shell
    return subprocess.run("ping -c 1 " + host, shell=True, capture_output=True, text=True).stdout

@app.get("/invoices/<int:invoice_id>")
def invoice(invoice_id):
    # Vulnérable : pas de vérification du propriétaire
    con = sqlite3.connect("app.db")
    row = con.execute("SELECT * FROM invoices WHERE id = ?", (invoice_id,)).fetchone()
    return {"invoice": row}
EOF

cat > requirements.txt <<'EOF'
flask==2.2.2
requests==2.19.0
EOF

cat > config/settings.py <<'EOF'
# Fichier de test : secret factice volontairement présent
AWS_ACCESS_KEY_ID = "AKIAIOSFODNN7EXAMPLE"
STRIPE_API_KEY = "9f2c7a1e4b8d6035c9e1f7a2b4d6083c"
EOF

cat > .gitleaks.toml <<'EOF'
title = "gitleaks config"
[extend]
useDefault = true
EOF

git add . && git commit -m "application initiale (vulnérabilités volontaires)"
```

### Étape 2 — Lancer les analyseurs et exporter en SARIF (20 min)

```bash
gitleaks git --redact --report-format sarif --report-path gitleaks.sarif || true
semgrep scan --config auto --config ./semgrep-rules --sarif --output semgrep.sarif app || true
trivy fs --scanners vuln,secret,misconfig --format sarif --output trivy.sarif . || true
grype dir:. -o sarif > grype.sarif || true

for f in *.sarif; do echo "== $f"; jq '[.runs[].results[]] | length' "$f" 2>/dev/null || jq '[.results[]] | length' "$f"; done
```

**Résultats attendus (indicatifs)** : gitleaks remonte la clé AWS factice (et éventuellement la valeur Stripe de test via la règle générique `generic-api-key` selon la version) ; Semgrep remonte l'injection SQL (concaténation), l'injection de commande (`shell=True`), le TLS désactivé et signale éventuellement la route Flask sans authentification ; Trivy remonte les CVE de `flask==2.2.2` et `requests==2.19.0` (des dizaines, dont des critiques/élevées), ainsi que les secrets ; Grype remonte les CVE des dépendances. Les nombres exacts dépendent des bases à jour — ce qui compte est de savoir lire et trier.

### Étape 3 — Trier chaque résultat (20 min)

Remplissez un tableau :

| Résultat | Outil | Classe | Décision | Action / justification |
|---|---|---|---|---|
| Clé AWS factice | gitleaks / Trivy | Secret | Vrai positif | Supprimer le fichier, rotation simulée, ajouter détection |
| `verify=False` | Semgrep | TLS | Vrai positif | Corriger, ajouter règle bloquante |
| `shell=True` + entrée | Semgrep | Injection de commande | Vrai positif | Remplacer par une allowlist et `subprocess.run([...])` |
| Injection SQL | Semgrep | Injection | Vrai positif | Requête paramétrée |
| `flask==2.2.2` CVE-X | Trivy | Dépendance | Vrai positif si joignable | Mettre à jour ou documenter l'atteignabilité ; VEX si non affecté |
| `requests==2.19.0` CRITICAL | Trivy | Dépendance | Vrai positif | Mettre à jour via lockfile, cooldown respecté |
| Route sans authentification | Semgrep (info) | Conception | À confirmer | Vérifier si c'est un endpoint public assumé |

Pour un faux positif, écrivez la justification (2 lignes maximum) et la façon de l'exclure (baseline, annotation ciblée, règle ajustée). N'ajoutez jamais une exclusion globale de type `--exclude app/` sans revue.

### Étape 4 — Corriger et prouver par un test (25 min)

1. Supprimez `config/settings.py` (ou remplacez les valeurs par un exemple non détectable) ; simulez la rotation en indiquant dans un fichier `SECURITY.md` « clé factice révoquée, rotation effectuée ».
2. Corrigez `app.py` : `requests.get(url, verify=True, timeout=5)` avec validation de schéma/hôte ; requêtes SQL paramétrées ; `subprocess.run(["ping", "-c", "1", host], shell=False)` avec validation de `host` par regex ; contrôle d'accès par propriétaire.
3. Mettez à jour les dépendances dans un vrai lockfile (par exemple `pip-compile` ou `uv lock`) et relancez les scans.
4. Ajoutez un test qui échoue si le contrôle d'autorisation disparaît. Exemple conceptuel : un test avec deux utilisateurs A et B qui vérifie que B reçoit 404 sur la facture de A. Même sans base réelle, écrivez le test et faites-le échouer en réintroduisant volontairement le bug.
5. Ajoutez une règle Semgrep personnalisée bloquante (TLS ou `eval`) et vérifiez qu'elle échoue sur le code vulnérable puis passe sur le code corrigé :

```yaml
# semgrep-rules/acme-rules.yml
rules:
  - id: acme-python-tls-verify-disabled
    languages: [python]
    severity: ERROR
    message: "Vérification TLS désactivée (CWE-295)."
    metadata:
      category: security
      cwe: ["CWE-295"]
    patterns:
      - pattern: requests.$METHOD(..., verify=False, ...)
```

```bash
semgrep scan --config ./semgrep-rules --error app
```

### Étape 5 — Hook pre-commit et CI minimale (20 min)

Ajoutez `.pre-commit-config.yaml` (gitleaks + Semgrep), installez-le, testez un échec. Puis créez un workflow de PR avec les permissions minimales :

```yaml
name: security-checks
on:
  pull_request:
permissions:
  contents: read
jobs:
  secrets-sast:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@<sha-epingle>
        with:
          fetch-depth: 0
          persist-credentials: false
      - name: gitleaks (historique)
        run: gitleaks git --redact --report-format sarif --report-path gitleaks.sarif
      - name: Semgrep
        run: semgrep scan --config ./semgrep-rules --error app
      - uses: actions/upload-artifact@<sha-epingle>
        if: always()
        with:
          name: security-reports
          path: "*.sarif"
```

Si vous publiez le SARIF dans GitHub Code scanning, ajoutez `security-events: write` au seul job concerné et justifiez-le. Vérifiez qu'une PR de fork n'obtient ni écriture ni secrets.

### Étape 6 — Décision de sécurité (10 min)

Rédigez un court paragraphe : niveau ASVS visé (par exemple L2 pour l'API), règles bloquantes (secrets, règles Semgrep maison haute confiance, CVE critiques exploitables), délai de correction pour le reste (aligné sur la politique du Module 1), propriétaire des règles et procédure de revue des exclusions.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| Semgrep ne remonte rien | Mauvais chemin ou configuration `auto` sans réseau | Cibler explicitement `app`, vérifier `semgrep --version`, utiliser les règles locales |
| `gitleaks` échoue avec code 1 | Secrets trouvés (comportement normal) | Lire le SARIF, corriger les secrets, adapter la CI avec `continue-on-error` seulement pour le reporting non bloquant |
| Trivy remonte des CVE sur les paquets OS | L'image de base ou le système scanné est inclus | Cibler le lockfile ou l'image finale ; dédupliquer par composant présent dans l'artefact |
| Le test d'autorisation ne compile pas | Dépendances non installées ou base absente | Utiliser une base de test ou un mock du dépôt ; l'objectif est de tester le contrôle, pas l'infrastructure |
| Le SARIF n'est pas lisible | Format multi-runs (Trivy/Grype) | Utilisez `jq '.runs[]?'` ou l'outil prévu pour fusionner les rapports |

**Critères de réussite** : les résultats exportés sont exploitables par un tiers ; aucune exclusion non justifiée ; la gate bloque sur un secret et sur une régression TLS ; le test d'autorisation échoue si on retire le contrôle ; le workflow de PR n'a pas de permission en écriture ; la décision de sécurité tient en un paragraphe avec propriétaire.

## 3.7 Vérifiez votre compréhension

1. Pourquoi un scanner SAST ne peut-il pas remplacer un contrôle sur les scripts d'installation ?
2. Quelle est la différence entre analyse de motifs et analyse de flux, et quel type de faux positif produit chacune ?
3. Pourquoi le lockfile est-il un objet de revue de sécurité ? Donnez trois signaux suspects dans son diff.
4. Expliquez la différence entre typosquatting et *slopsquatting*.
5. Pourquoi `npm ci --ignore-scripts` peut-il casser une application, et comment gérer les paquets qui ont réellement besoin d'un script ?
6. Qu'est-ce qu'une gate « graduée » et pourquoi réduit-elle les contournements ?
7. Pourquoi un test d'autorisation négatif est-il plus utile qu'un test qui vérifie seulement le cas nominal ?
8. Pourquoi une provenance valide ne protège-t-elle pas d'une version npm publiée par un pipeline détourné ?

**Éléments de réponse**

1. Parce qu'un script d'installation s'exécute à l'installation, sans flux de données à analyser dans le code de l'application :
    - Il peut être obfusqué, charger du code à distance ou lire l'environnement.
    - Les contrôles sont le lockfile, la désactivation des scripts, la curation et l'inspection de l'archive.

2. L'analyse de motifs cherche des formes syntaxiques (rapide, explicable, faux positifs sur des variantes) :
    - L'analyse de flux suit la donnée de la source au sink (plus profonde, mais dépend des sanitizeurs reconnus et des limites interprocédurales, d'où faux positifs et faux négatifs).

3. Parce qu'il fixe exactement l'arbre résolu.
    - Signaux : nouveaux paquets inattendus, sources non standard (URL Git, tarball, registre privé inconnu), changement massif de versions sans changement de manifeste, suppression de hashes d'intégrité.

4. Le typosquatting imite un nom existant (par exemple `reqeusts`) :
    - Le slopsquatting exploite des noms de paquets inventés par un modèle ou un développeur et enregistrés par un attaquant avant adoption.

5. Parce que certains paquets (compilateurs natifs, binaires précompilés) ont besoin d'un script de construction.
    - On les autorise explicitement un par un (par exemple via `onlyBuiltDependencies`), avec version épinglée, revue et reconstruction dans un environnement sans secrets.

6. Une gate où seuls les constats certains, nouveaux et actionnables bloquent :
    - Le reste est averti et suivi avec un SLA.
    - Les équipes n'ont pas besoin de contourner une alerte qu'elles peuvent traiter ou ignorer de façon tracée.

7. Parce qu'il prouve que le contrôle est **effectif** : si quelqu'un le retire ou l'oublie, le test échoue.
    - Un test nominal passe même quand l'autorisation est absente.

8. Parce que la provenance atteste du workflow qui a construit l'artefact, pas de la sûreté du workflow : si `pull_request_target`, le cache ou les dépendances ont été empoisonnés, la publication est valide et malveillante.
    - Il faut contrôler le workflow, l'isolation et le contenu publié.


> **À retenir**
> - Le code sécurisé s'obtient par des **invariants** et des tests, pas par une liste d'outils.
> - Le risque majeur des dépendances est **l'exécution de code** (scripts d'installation, publication) autant que les CVE connues.
> - Une chaîne d'analyse durable a **peu de gates bloquantes, beaucoup de contexte et un propriétaire pour chaque règle**.
> - Les assistants IA amplifient les erreurs classiques : la revue humaine et les garde-fous d'exécution restent indispensables.
