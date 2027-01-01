# Examen final — Sécurité runtime & observabilité eBPF

> [← Module 8](09-module-8-projet-plateforme.md) · [Index](README.md) · [Annexes →](11-annexes.md)

## 🎓 Mode d'emploi

Cet examen couvre tout le cours : fondations eBPF et observabilité, Falco, Tetragon, Cilium/Hubble, détection et réponse à incident, exploitation (modules 7 et 8). Les trois parties sont obligatoires. Objectif : montrer que tu sais **justifier un compromis, produire une preuve et reconnaître une incertitude**, pas réciter un outil.

| Élément | Détail |
|---|---|
| **Durée** | 2 heures |
| **Partie 1** | **Sans documents** — 10 questions courtes, 2 points chacune, 20 points, 20 min |
| **Partie 2** | **Avec documents et cluster de lab** — 5 exercices A à E, 12 points chacun, 60 points, 70 min |
| **Partie 3** | **Avec documents** — cas d'incident, 4 questions, 20 points, 30 min |
| **Total** | 100 points, **seuil de réussite 67/100** |
| **Conditions** | Travail individuel, pas d'Internet hors documentation locale ; commandes destructives limitées au cluster `exam` et aux namespaces indiqués ; aucun secret réel, aucune donnée personnelle, aucun accès en production |
| **Corrigés** | [Annexe E — corrigés des TP et de l'examen](11-annexes.md#annexe-e--corrigés-des-tp-et-de-lexamen) |

**Matériel du lab.** Un cluster kind nommé `exam` (un nœud de contrôle, noyau Linux avec BTF), `kubectl`, `helm`, `cilium`/`hubble`, `bpftool`, `bpftrace`, `jq`, `sha256sum`, et un dépôt local avec les charts et exemples du cours. Les espaces de travail sont sous `/exam/rendu/` ; crée-le au début de l'épreuve. Les noms de métriques et les versions varient : **documente la version que tu utilises**.

```bash
kubectl config current-context
kubectl get nodes -o wide
uname -r
test -r /sys/kernel/btf/vmlinux && echo "BTF_OK"
mkdir -p /exam/rendu
```

📐 **[Schéma : aide au diagnostic eBPF](diagrams/aide-diagnostic-ebpf.svg)**

**Gestion du temps.** Commence par la partie 1, sans documents, en 20 minutes : 2 minutes par question, 3 à 5 lignes, une réponse sans justification concise n'est pas créditée. Enchaîne sur les exercices dans l'ordre qui te sécurise : chaque exercice est indépendant, crée un namespace ou préfixe par exercice, conserve tes manifests et preuves sous `/exam/rendu/exA` à `exE`, et **nettoie** sauf si une preuve doit rester. Termine par le cas d'incident, qui demande de la lecture et de la synthèse : garde 10 minutes à la fin pour relire unités, fuseaux et verbes. Un exercice sans `rapport.md` ou sans nettoyage perd des points même si les commandes ont fonctionné.

```mermaid
flowchart TD
    Q["Lire la question et le verbe"] --> S["Identifier la source<br/>Falco, Tetragon, Cilium/Hubble, audit"]
    S --> K["Choisir les clés stables<br/>pod UID, container ID, exec_id, UTC"]
    K --> P["Produire la preuve<br/>manifeste, commande, sortie"]
    P --> L["Nommer les limites<br/>pertes, drops, fuseaux, angles morts"]
    L --> R["Rédiger le rapport<br/>fait, hypothèse, incertitude"]
    style Q fill:#e8f1fb,stroke:#1d4ed8
    style S fill:#e8f7f1,stroke:#047857
    style K fill:#fff7e8,stroke:#9a5b06
    style P fill:#f3e8ff,stroke:#6b21a8
    style L fill:#fdecec,stroke:#b91c1c
    style R fill:#e8f7f1,stroke:#047857
```

---

## Partie 1 — Questions courtes (20 points)

**Consigne** : chaque question vaut **2 points**. Réponds en **3 à 5 lignes maximum**, de manière précise et justifiée. Les réponses sans justification concise ne sont pas créditées.

1. **Écriture de fichier sensible.** Un programme doit détecter l'écriture dans un fichier sensible par un processus précis. Compare un kprobe sur `vfs_write`, un tracepoint et un hook LSM, en indiquant un avantage et un risque de stabilité ou de portée pour chacun.
   > 💡 Pense au point d'observation, à la stabilité de l'interface et à la capacité de refuser.

2. **Maps et ring buffer.** Explique le rôle des maps et du ring buffer dans un programme eBPF de sécurité. Pourquoi un buffer plus grand ne garantit-il pas l'absence de pertes, et quel indicateur surveilles-tu ?
   > 💡 Distingue agrégation dans le noyau et transport d'événements ; pense au débit producteur/consommateur.

3. **Falco : driver et exception.** Quelle différence entre la sonde Falco `modern_ebpf` et `kmod` ? Pourquoi une exception Falco doit-elle préciser un périmètre étroit et une date d'expiration ?
   > 💡 Relie BTF/CO-RE aux en-têtes compilés, puis exception à angle mort permanent.

4. **Tetragon : trois actions.** Explique la différence entre les actions Tetragon `Post`, `Sigkill` et `Override`. Pourquoi `Sigkill` sur un appel `write` ne garantit-il pas que rien n'a été écrit ?
   > 💡 Demande-toi à quel moment l'action intervient par rapport à l'effet de l'appel système.

5. **Cilium et identités.** Explique comment Cilium applique une politique `CiliumNetworkPolicy` en allow-list à un endpoint, et pourquoi l'identité dérivée des labels n'est pas une adresse IP.
   > 💡 Parle du datapath eBPF, de l'isolation directionnelle et de la mobilité des pods.

6. **Hubble : périmètre.** Que voit Hubble et que ne voit-il pas ? Donne deux exemples de preuves que Hubble peut fournir et un angle mort réseau ou applicatif.
   > 💡 Pense aux verdicts et à la raison de politique, puis à ce qui n'est pas une décision du datapath.

7. **Clés de corrélation.** Quelles clés utilises-tu pour corréler un événement Falco, un événement Tetragon et un flux Hubble portant sur la même action, sans créer de faux rapprochement ? Définis la fenêtre horaire et la synchronisation.
   > 💡 Le nom de pod et l'IP se recyclent ; l'ordre causal et UTC comptent.

8. **Chaîne de preuve.** Décris la chaîne de preuve à constituer après la détection d'une lecture de jeton de ServiceAccount dans un pod. Quels éléments sont nécessaires pour qu'un artefact soit défendable devant un auditeur ?
   > 💡 Pense aux éléments volatils, au hash, à l'horodatage UTC et à la chaîne de custody.

9. **Volume et coûts.** Un flux de 4 000 événements/s de 900 octets part vers un SIEM. Donne la formule de volume journalier, estime l'ordre de grandeur et propose deux leviers de maîtrise des coûts qui ne suppriment pas la couverture des sources critiques.
   > 💡 Pose le calcul en unités décimales puis en GiB ; les leviers doivent préserver les signaux critiques.

10. **Limites du multi-tenant.** Cite trois limites d'une plateforme multi-tenant fondée sur des DaemonSets eBPF partagés et une mesure d'architecture pour chacune.
    > 💡 Pense au privilège des agents, au cloisonnement des données et à la performance.

---

## Partie 2 — Exercices pratiques sur cluster/lab (60 points)

Les cinq exercices sont indépendants sur le plan fonctionnel mais partagent le cluster `exam`. Crée un namespace ou un préfixe par exercice, conserve tes manifests et preuves sous `/exam/rendu/exA` à `/exam/rendu/exE`, et nettoie tes ressources à la fin de chaque exercice sauf si l'énoncé demande de les conserver. Pour chacun, joins un court `rapport.md` donnant **les commandes clés, les résultats observés et les limites constatées**. Les points sont attribués sur les preuves et les tests positifs/négatifs, pas sur la simple présence d'un outil.

### Exercice A — eBPF et observabilité runtime (12 points)

**Contexte.** Instrumenter l'exécution de processus et l'ouverture de fichiers dans un pod de test, mesurer le coût de la sonde et distinguer ce qui est filtré dans le noyau de ce qui est transporté.

**Travail demandé.**
1. Lance un pod de test `lab-obs` dans un namespace `exam-obs` qui exécute une boucle contrôlée (`sh -c 'while true; do /bin/true; cat /etc/hostname >/dev/null; sleep 0.2; done'` ou équivalent) et définis un filtre par PID ou cgroup pour ne voir que ce pod.
2. Avec `bpftrace` ou un outil disponible, collecte le nombre d'appels `execve` et d'ouvertures de fichiers du pod pendant **20 s**, puis arrête la collecte.
3. Relève le volume d'événements, le CPU de la sonde (ou du processus de collecte) et les éventuelles pertes ou erreurs. Compare avec une collecte sans filtre ou à filtre plus large, sur une durée identique.
4. Ajoute une mesure ou une observation sur le chemin d'un autre processus ou conteneur du nœud pour démontrer la portée réelle du hook et l'effet du filtre.

**Rendus attendus.** Manifeste du pod, commande ou script de collecte, compteurs obtenus (avec et sans filtre), estimation du coût, et un paragraphe sur les limites de ta mesure (charge synthétique, machine partagée, échantillonnage).

**Critères (12 pts).** Filtrage et portée maîtrisés (4), comptage et preuve du volume (3), mesure ou estimation du coût et des pertes (3), analyse des limites et test négatif ou comparatif (2).

> 🛠️ **Méthode** : récupère l'UID du pod et le container ID avant de lancer la collecte, retrouve le PID hôte via l'inspection CRI et le chemin cgroup v2 (driver cgroupfs ou systemd). La boucle crée des processus enfants : un filtre sur le seul PID du shell ne verrait pas leurs `execve`/`openat`. Vérifie la portée avec un processus hors filtre et note la version du noyau.

### Exercice B — Falco : règle, exception et preuve de non-blocage (12 points)

**Contexte.** Falco doit détecter la lecture d'un fichier sensible dans un conteneur, sans bloquer l'action et sans alerter sur une commande d'exploitation légitime autorisée.

**Travail demandé.**
1. Vérifie ou installe Falco dans le cluster de lab avec la sonde `modern_ebpf` (ou `auto` si nécessaire). Documente le driver effectif et l'état du DaemonSet.
2. Écris une règle personnalisée qui alerte lorsqu'un processus lit `/etc/shadow` dans un conteneur. Crée un pod de test et déclenche le cas positif avec une commande qui lit ce fichier (un échec de permission n'empêche pas l'observation si la règle cible l'ouverture).
3. Écris une exception étroite pour une commande légitime de ton choix (binaire et namespace précis, par exemple) et prouve que l'alerte disparaît pour ce cas tout en restant active pour un autre processus ou un autre chemin.
4. Montre que l'action n'est pas bloquée : la commande s'exécute et son code de retour est cohérent. Vérifie si des erreurs de chargement de règles ou des drops sont visibles dans les journaux ou métriques.

**Rendus attendus.** Fichiers de règles/valeurs, extraits de logs avant/après exception, test négatif, code de sortie de la commande et méthode de vérification des drops.

**Critères (12 pts).** Driver et déploiement vérifiés (3), règle positive fonctionnelle (3), exception étroite et test négatif (3), preuve de non-blocage et vérification des pertes/erreurs (3).

> 🛠️ **Méthode** : distingue ouvrir le fichier et le lire, cible un chemin et un conteneur précis, garde la preuve du code de sortie (`$?`) et vérifie les logs du conteneur Falco. Ne suppose pas qu'un champ d'expiration natif existe sans le tester : l'expiration se suit dans le changement versionné et une revue.

### Exercice C — Tetragon : observation puis enforcement ciblé (12 points)

**Contexte.** Détecter l'exécution d'un binaire de test puis empêcher son exécution, en démontrant que les processus légitimes ne sont pas affectés.

**Travail demandé.**
1. Crée un namespace `exam-tetragon` et une politique `TracingPolicyNamespaced` (ou une politique à sélecteur de pod étroit) qui observe l'exécution de `/tmp/exam-deny` avec l'action `Post`. Vérifie l'événement avec la CLI ou les journaux d'export.
2. Écris un test positif (le binaire est exécuté et l'événement apparaît) et un test négatif (un binaire autorisé s'exécute sans événement ou avec le comportement attendu).
3. Crée une seconde politique ou modifie la première pour appliquer `Sigkill` **uniquement** au binaire de test dans ce namespace. Vérifie le code de sortie ou le signal du processus tué et l'absence d'impact sur le processus légitime.
4. Désactive ou supprime la politique d'enforcement et montre que l'exécution redevient possible. Conserve une preuve du retour arrière.

**Rendus attendus.** Les deux politiques, la commande de test, les événements, les codes de sortie, la preuve de non-impact et la preuve de rollback.

**Critères (12 pts).** Politique d'observation correctement ciblée (3), test positif et négatif (3), enforcement ciblé prouvé et non destructif pour le reste du namespace (3), rollback et analyse de risque (3).

> 🛠️ **Méthode** : commence toujours par `Post`, vérifie le sélecteur avant d'ajouter `Sigkill`, documente le code 137 attendu et teste un binaire voisin. Conserve la commande et la sortie du rollback : c'est une preuve, pas une formalité.

### Exercice D — Cilium et Hubble : isolement et preuve réseau (12 points)

**Contexte.** Deux applications `app-a` et `app-b` doivent communiquer uniquement selon une règle explicite : `app-a` peut joindre `app-b` sur le port HTTP, mais `app-b` ne peut pas initier de flux vers un service tiers ou vers `app-a`.

**Travail demandé.**
1. Crée un namespace `exam-net` avec deux déploiements et Services exposant chacun une page HTTP. Vérifie que Cilium et Hubble sont opérationnels.
2. Applique une politique `CiliumNetworkPolicy` en allow-list qui autorise le flux requis et refuse le reste. Teste le flux autorisé et un flux non autorisé (par exemple de `app-b` vers `app-a` ou vers un autre namespace). Prouve le refus avec le verdict Hubble adapté.
3. Ajoute si possible une règle DNS ou L7 ciblée et montre qu'elle n'ouvre que le nécessaire. Montre un test négatif hors de la règle.
4. Supprime la politique et vérifie que le comportement revient à l'état antérieur ; documente ce que tu aurais dû vérifier avant de l'appliquer en production.

**Rendus attendus.** Manifests, commandes `hubble observe` et leurs sorties, codes de retour des tests, preuve du retrait de la politique et note de risque.

**Critères (12 pts).** Connectivité initiale prouvée (2), politique allow-list fonctionnelle (4), refus prouvé et test négatif (3), retrait/rollback et analyse de risque (3).

> 🛠️ **Méthode** : prouve d'abord la connectivité **avant** politique, puis capture les verdicts `DROPPED` avec leur raison de politique. Pense aux flux indispensables (DNS, sondes) avant de durcir ; une politique en allow-list isole la direction qu'elle sélectionne.

### Exercice E — Détection, corrélation et réponse (12 points)

**Contexte.** Dans le namespace `exam-net`, crée un pod `victim` avec un ServiceAccount et un pod `attacker` qui lit le jeton du ServiceAccount, exécute un outil réseau et tente une sortie vers un service de test local. Tu dois détecter, corréler, confiner et préserver les preuves.

**Travail demandé.**
1. Déclenche une séquence contrôlée : lecture du jeton, exécution d'un binaire réseau, tentative de connexion sortante. Capture les événements avec **au moins deux sources** disponibles (Falco, Tetragon, Hubble, audit Kubernetes local selon l'environnement).
2. Construis un tableau de corrélation horodaté UTC avec source, pod UID, processus ou `exec_id`, action et clé de jointure. Indique explicitement ce qui est une confirmation du même fait et ce qui est un fait distinct.
3. Produis une alerte enrichie (sévérité, tenant, actif, résumé, preuves, propriétaire) et explique la déduplication mise en œuvre ou proposée.
4. Confine le pod **sans le supprimer** : isole le réseau et vérifie qu'il reste en cours d'exécution tout en refusant la sortie. Collecte avant ou pendant l'action les éléments de preuve disponibles, puis calcule leurs hashes. Rédige un début de chronologie et une décision de confinement horodatée UTC.

**Rendus attendus.** Manifests du scénario, événements bruts, tableau de corrélation, alerte enrichie, manifeste de quarantaine, verdict Hubble, preuve de pod toujours actif, hashes et journal de décision.

**Critères (12 pts).** Scénario reproductible (2), corrélation UTC sans double comptage (3), alerte priorisée et dédupliquée (2), confinement sans destruction et preuve réseau (3), collecte hashée et chronologie (2).

> 🛠️ **Méthode** : un pod ne lit pas le système de fichiers d'un autre pod sans accès supplémentaire ; pour un scénario reproductible, fais porter le **même ServiceAccount** au pod `attacker` et lis le jeton projeté dans son propre conteneur, en l'expliquant dans le rapport. N'écris jamais un jeton réel : utilise un canari ou un préfixe tronqué. Vérifie le confinement sur une **nouvelle** connexion (conntrack peut maintenir l'ancienne) et exporte `SHA256SUMS` avec `sha256sum -c`.

---

## Partie 3 — Cas d'incident (20 points)

**Contexte.** La société fictive **Meridian Quant** exploite un cluster `prod-eu` avec les tenants `trading-a` et `research-b`. Le lundi 15 juin 2026, pendant l'ouverture des marchés, le SOC reçoit plusieurs signaux. Le pod `risk-worker-7c9` du namespace `trading-a` traite des calculs de risque ; il utilise le ServiceAccount `risk-worker`. Un ingénieur a déployé la veille une mise à jour de cette application sans revue de sécurité. Le SOC dispose de Falco, Tetragon, Hubble, de l'audit Kubernetes et d'un SIEM corrélé. Les horloges des nœuds sont synchronisées par NTP, mais un contrôle a montré un écart de **+3 secondes** sur le nœud `prod-node-2` qui héberge le pod ; les événements de ce nœud sont horodatés localement en **UTC+02** dans une partie des exports, selon une anomalie de collecte connue mais non corrigée.

**Éléments recueillis (extraits non exhaustifs).**

```text
09:31:02Z  Falco      Read sensitive file untrusted
           pod=risk-worker-7c9 ns=trading-a container=app
           proc=cat file=/var/run/secrets/kubernetes.io/serviceaccount/token
           source=node=prod-node-2 clock=node-local+02 (a convertir)

09:31:03Z  Tetragon   execve /usr/bin/curl
           pod=risk-worker-7c9 ns=trading-a parent=/bin/sh
           exec_id=exec-7f3a node=prod-node-2 clock=node-local+02

09:31:05Z  Hubble     ALLOWED risk-worker-7c9 -> 10.244.4.17:443
           ns=trading-a dns=telemetry-sync.example.net
           node=prod-node-2

09:32:10Z  Audit K8s  get secrets ns=trading-a user=system:serviceaccount:trading-a:risk-worker
           sourceIP=10.244.3.21

09:33:00Z  SIEM       deux alertes high ouvertes : une Falco, une Tetragon,
           même pod, même minute, aucune correlation_id commune

09:36:00Z  Plateforme le Deployment risk-worker est en cours de rollback
           manuel par l'ingenieur ; un nouveau pod risk-worker-8d2 est cree
           et l'ancien pod risk-worker-7c9 est supprime a 09:36:20Z

09:37:00Z  Metriques  OTel Collector prod-node-2 : file locale 312 Mo,
           export_failed_log_records en hausse depuis 09:20Z,
           Falco drops=0, Tetragon ringbuf drops=14 (cumul depuis 09:00)
```

**Question 1 — Triage et chronologie (6 points).** Reconstruis une chronologie en UTC des événements pertinents, en corrigeant l'écart horaire et en signalant les incertitudes. Classe les événements selon une matrice ou des tactiques ATT&CK pertinentes. Identifie les confirmations, les doublons probables, les faits manquants et l'impact potentiel sur le trading ou les secrets. Précise les hypothèses que tu ne peux pas confirmer avec ces seuls extraits.

**Question 2 — Collecte, confinement et décision (6 points).** L'ingénieur t'appelle à 09:36 pour savoir s'il faut supprimer immédiatement le pod. Rédige la conduite à tenir : ordre des actions, éléments à collecter avant toute suppression, mesures de confinement graduées, traitement du jeton du ServiceAccount et des flux sortants, conditions pour tuer un processus ou préserver le pod, et journal de décision attendu. Justifie ce que tu ne fais pas et pourquoi.

**Question 3 — Détection, corrélation et limites (4 points).** Propose une règle ou une logique de corrélation qui regroupe ces signaux en une alerte de haute confiance sans compter deux fois la même action. Explique comment tu détecterais le même comportement si le binaire réseau était renommé ou si le chiffrement empêchait l'inspection L7. Identifie au moins trois angles morts ou limites révélés par l'épisode (horloges, pipeline, buffer, rétention, etc.) et une mitigation pour chacun.

**Question 4 — Audit, communication et amélioration (4 points).** Liste le dossier de preuves minimal à conserver pour un audit DORA/NIS2 et pour la direction des risques, avec source, horodatage UTC et intégrité. Rédige le plan de communication (qui, quand, quoi) et deux actions correctives prioritaires avec indicateur de succès. Indique ce que tu dirais de la fiabilité de la détection et des pertes d'événements, sans surinterpréter les métriques.

**Rendus attendus.** Un rapport structuré de **3 à 5 pages maximum** sous `/exam/rendu/incident/rapport.md`, avec chronologie, décisions, preuves et limites. Les réponses purement descriptives, sans priorisation ni preuve, sont peu créditées.

> 🧭 **Conseils de méthode (sans corrigé).** Isole d'abord la question des horloges : l'annotation `clock=node-local+02` contredit le suffixe `Z`, et l'anomalie ne touche qu'**une partie** des exports ; expose la lecture retenue, l'alternative et l'incertitude au lieu de trancher arbitrairement. Compte les **faits uniques** (lecture, exécution, flux, requête API) et non les lignes d'alerte. Pour la question 2, demande-toi ce que chaque action détruit ou préserve, et ce qui reste vrai même si le pod est supprimé. Pour la question 3, distingue ce que voit chaque capteur et ce que le chiffrement laisse visible (DNS, SNI, IP/ASN, volume, durée). Pour la question 4, sépare ce qui est **observé**, **probable** et **non établi**, et rappelle-toi qu'un zéro local (`Falco drops=0`) ne prouve rien pour les autres maillons. Le corrigé détaillé, les attendus par question et les pièges de notation sont dans l'[annexe E](11-annexes.md#annexe-e--corrigés-des-tp-et-de-lexamen).

### Barème de la partie 3

| Question | Détail des points | Total |
|---|---|---|
| Q1 | Conversion UTC et incertitudes (2), chronologie et rattachement ATT&CK (2), confirmations/doublons/manques et impact (2) | 6 |
| Q2 | Préservation des preuves et ordre des actions (2), confinement gradué et révocation du jeton (2), refus justifiés, décisions et journal UTC (2) | 6 |
| Q3 | Logique de corrélation et clés stables (2), limites et mitigations (2) | 4 |
| Q4 | Dossier de preuves et communication (2), actions correctives, indicateurs et prudence sur les métriques (2) | 4 |

---

## Grille d'auto-évaluation

| Critère | Insuffisant | Correct | Solide |
|---|---|---|---|
| **Justification** | réponse nue, outil cité sans compromis | avantage et risque par option | compromis relié au contexte et à un test |
| **Preuves** | aucune commande ni sortie | manifeste, commande et sortie | tests positif/négatif, hash, horodatage UTC |
| **Clés et corrélation** | nom de pod ou IP seule | pod UID ou `exec_id` | clés stables croisées, faits distincts, déduplication expliquée |
| **Horloges** | heures locales mélangées | conversion UTC signalée | incertitude, dérive NTP et lecture alternative explicitées |
| **Sécurité des données** | jeton ou secret exposé | pas de secret réel, collecte avant destruction | redaction, accès restreint, chaîne de custody |
| **Limites** | « l'outil voit tout » | une limite nommée | limites par capteur avec mitigation et risque résiduel |
| **Rollback** | aucune procédure | commande de retour arrière | rollback testé, chronométré, preuve après retour |
| **Rapport** | confus, incomplet | structuré, reproductible | priorisé, actionnable, versions et nettoyage documentés |

**Barème synthétique.** Partie 1 : 10 × 2 = 20 pts. Partie 2 : 5 × 12 = 60 pts (A : filtrage 4, comptage 3, coût/pertes 3, limites 2 ; B : driver 3, règle 3, exception 3, non-blocage 3 ; C : observation 3, tests 3, enforcement 3, rollback 3 ; D : connectivité 2, politique 4, refus 3, rollback 3 ; E : scénario 2, corrélation 3, alerte 2, confinement 3, preuves 2). Partie 3 : 20 pts. **Total 100, seuil 67.** Toute action destructive non autorisée ou tout secret réel exposé peut être signalé et pénalisé.

---

## ✅ Synthèse — ce que l'examen évalue

- **Le compromis, pas la récitation** : chaque outil a un point d'observation, un coût et une limite ; tu dois dire lequel choisir et pourquoi.
- **La preuve avant l'outil** : manifeste, commande, sortie, test positif et négatif, hash et horodatage UTC valent plus que l'installation d'un composant.
- **Les clés stables** : pod UID, container ID, `exec_id`, identité du ServiceAccount et fenêtre UTC, jamais le seul nom de pod ou l'IP.
- **La lucidité temporelle** : les fuseaux, la dérive NTP et les anomalies de collecte doivent être signalés et documentés, pas lissés.
- **La conservation des preuves** : on confine sans détruire, on collecte avant de supprimer, on révoque l'identité compromise et on journalise chaque décision.
- **La prudence sur les métriques** : un zéro local ne prouve pas l'absence de perte sur les autres maillons ; distingue observé, probable et non établi.
- **Les limites du multi-tenant et du chiffrement** : un DaemonSet eBPF partagé n'est pas une frontière noyau, et TLS sans terminaison masque le contenu.
- **Le retour arrière** : tout enforcement ou changement de politique doit avoir une preuve de rollback testée et chronométrée.

> [← Module 8](09-module-8-projet-plateforme.md) · [Index](README.md) · [Annexes →](11-annexes.md)
