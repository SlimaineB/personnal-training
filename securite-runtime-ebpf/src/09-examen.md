# Examen final : Sécurité runtime & observabilité eBPF

<!-- ESSENTIEL:DEBUT -->
## En bref

**Durée : 2 heures. Barème : 100 points. Seuil de réussite : 67/100.** Cet examen blanc couvre l'ensemble du cours : fondations eBPF et observabilité, Falco, Tetragon, Cilium/Hubble, détection et réponse à incident, ainsi que les notions d'exploitation vues dans les modules 7 et 8. Les trois parties sont obligatoires. Les questions courtes se traitent sans outil ; les exercices pratiques se réalisent sur le cluster de laboratoire fourni ; le cas d'incident se traite sur documents.

## Parcours du chapitre

- Partie 1 : Questions courtes (20 points)
- Partie 2 : Exercices pratiques sur cluster/lab (60 points)
- Partie 3 : Cas d'incident (20 points)
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
**Durée : 2 heures. Barème : 100 points. Seuil de réussite : 67/100.**

Cet examen blanc couvre l'ensemble du cours : fondations eBPF et observabilité, Falco, Tetragon, Cilium/Hubble, détection et réponse à incident, ainsi que les notions d'exploitation vues dans les modules 7 et 8. Les trois parties sont obligatoires. Les questions courtes se traitent sans outil ; les exercices pratiques se réalisent sur le cluster de laboratoire fourni ; le cas d'incident se traite sur documents.

**Conditions.** Documents et notes du cours autorisés. Travail individuel, sans accès Internet hors documentation locale. Les commandes destructives sont limitées au cluster `exam` et aux namespaces indiqués. Aucun secret réel, aucune donnée personnelle, aucun accès à un système de production. Le corrigé détaillé est renvoyé à l'**annexe E** ; ce sujet ne contient que les énoncés et les critères de correction.

| Partie | Contenu | Points | Temps conseillé |
|---|---|---|---|
| 1 | Questions courtes | 20 | 20 min |
| 2 | Exercices pratiques sur cluster/lab | 60 | 70 min |
| 3 | Cas d'incident | 20 | 30 min |
| **Total** | | **100** | **120 min** |

**Matériel du lab.** Un cluster kind nommé `exam` (un nœud de contrôle, noyau Linux avec BTF), `kubectl`, `helm`, `cilium`/`hubble`, `bpftool`, `bpftrace`, `jq`, `sha256sum` et un dépôt local contenant les charts et exemples du cours. Les espaces de travail sont sous `/exam/rendu/` ; créez-le au début de l'épreuve. Les noms de métriques et les versions varient : documentez la version que vous utilisez. Sauf mention contraire, chaque exercice demande un manifeste, une commande ou une preuve, pas seulement une réponse orale.

## Partie 1 : Questions courtes (20 points)

Chaque question vaut 2 points. Répondez en 3 à 5 lignes maximum, de manière précise et justifiée. Les réponses sans justification concise ne sont pas créditées.

1. Un programme doit détecter l'écriture dans un fichier sensible par un processus précis. Comparez un kprobe sur `vfs_write`, un tracepoint et un hook LSM, en indiquant un avantage et un risque de stabilité ou de portée pour chacun.
2. Expliquez le rôle des maps et du ring buffer dans un programme eBPF de sécurité. Pourquoi un buffer plus grand ne garantit-il pas l'absence de pertes, et quel indicateur surveillez-vous ?
3. Quelle différence entre la sonde Falco `modern_ebpf` et `kmod` ? Pourquoi une exception Falco doit-elle préciser un périmètre étroit et une date d'expiration ?
4. Expliquez la différence entre les actions Tetragon `Post`, `Sigkill` et `Override`. Pourquoi `Sigkill` sur un appel `write` ne garantit-il pas que rien n'a été écrit ?
5. Expliquez comment Cilium applique une politique `CiliumNetworkPolicy` en allow-list à un endpoint, et pourquoi l'identité dérivée des labels n'est pas une adresse IP.
6. Que voit Hubble et que ne voit-il pas ? Donnez deux exemples de preuves que Hubble peut fournir et un angle mort réseau ou applicatif.
7. Quelles clés utilisez-vous pour corréler un événement Falco, un événement Tetragon et un flux Hubble portant sur la même action, sans créer de faux rapprochement ? Définissez la fenêtre horaire et la synchronisation.
8. Décrivez la chaîne de preuve à constituer après la détection d'une lecture de jeton de ServiceAccount dans un pod. Quels éléments sont nécessaires pour qu'un artefact soit défendable devant un auditeur ?
9. Un flux de 4 000 événements/s de 900 octets part vers un SIEM. Donnez la formule de volume journalier, estimez l'ordre de grandeur et proposez deux leviers de maîtrise des coûts qui ne suppriment pas la couverture des sources critiques.
10. Citez trois limites d'une plateforme multi-tenant fondée sur des DaemonSets eBPF partagés et une mesure d'architecture pour chacune.

## Partie 2 : Exercices pratiques sur cluster/lab (60 points)

Les cinq exercices sont indépendants sur le plan fonctionnel mais partagent le cluster `exam`. Créez un namespace ou un préfixe par exercice, conservez vos manifests et preuves sous `/exam/rendu/exA` à `/exam/rendu/exE`, et nettoyez vos ressources à la fin de chaque exercice sauf si l'énoncé demande de les conserver pour une preuve. Pour chacun, joignez un court fichier `rapport.md` donnant les commandes clés, les résultats observés et les limites constatées. Les points sont attribués selon les critères indiqués ; le détail de correction figure en annexe E.

**Préparation.** Vérifiez le contexte, la version du noyau, BTF et l'accès au cluster. Documentez la version de chaque composant installé ou utilisé.

```bash
kubectl config current-context
kubectl get nodes -o wide
uname -r
test -r /sys/kernel/btf/vmlinux && echo "BTF_OK"
mkdir -p /exam/rendu
```

### Exercice A : eBPF et observabilité runtime (12 points)

**Contexte.** Vous devez instrumenter l'exécution de processus et l'ouverture de fichiers dans un pod de test, mesurer le coût de la sonde et distinguer ce qui est filtré dans le noyau de ce qui est transporté.

**Travail demandé.**

1. Lancez un pod de test `lab-obs` dans un namespace `exam-obs` qui exécute une boucle contrôlée de commandes (`sh -c 'while true; do /bin/true; cat /etc/hostname >/dev/null; sleep 0.2; done'` ou équivalent). Définissez un filtre par PID ou cgroup pour ne voir que ce pod.
2. Avec `bpftrace` ou un outil disponible, collectez le nombre d'appels `execve` et d'ouvertures de fichiers du pod pendant 20 secondes, puis arrêtez la collecte.
3. Relevez le volume d'événements, le CPU de votre sonde (ou du processus de collecte) et les éventuelles pertes ou erreurs. Comparez avec une collecte sans filtre ou avec un filtre plus large, sur une durée identique.
4. Ajoutez une mesure ou une observation sur le chemin d'un autre processus ou d'un autre conteneur du nœud pour démontrer la portée réelle du hook et l'effet du filtre.

**Rendus attendus.** Le manifeste du pod, la commande ou le script de collecte, les compteurs obtenus (avec et sans filtre), une estimation du coût, et un paragraphe sur la limite de votre mesure (charge synthétique, machine partagée, échantillonnage). **Critères (12 pts).** Filtrage et portée maîtrisés (4), comptage et preuve du volume (3), mesure ou estimation de coût et de pertes (3), analyse des limites et test négatif ou comparatif (2).

### Exercice B : Falco : règle, exception et preuve de non-blocage (12 points)

**Contexte.** Falco doit détecter la lecture d'un fichier sensible dans un conteneur, sans bloquer l'action et sans alerter sur une commande d'exploitation légitime autorisée.

**Travail demandé.**

1. Vérifiez ou installez Falco dans le cluster de lab avec la sonde `modern_ebpf` (ou `auto` si nécessaire). Documentez le driver effectif et l'état du DaemonSet.
2. Écrivez une règle personnalisée qui alerte lorsqu'un processus lit `/etc/shadow` dans un conteneur. Créez un pod de test et déclenchez le cas positif avec une commande qui lit ce fichier (l'échec de permission éventuel ne doit pas empêcher l'observation de la tentative si la règle cible l'ouverture).
3. Écrivez une exception étroite pour une commande légitime de votre choix (par exemple un binaire et un namespace précis) et prouvez que l'alerte disparaît pour ce cas tout en restant active pour un autre processus ou un autre chemin.
4. Montrez que l'action n'est pas bloquée : la commande s'exécute et son code de retour est cohérent. Vérifiez si des erreurs de chargement de règles ou des drops sont visibles dans les journaux ou métriques.

**Rendus attendus.** Les fichiers de règles/valeurs, extraits de logs avant/après exception, test négatif, code de sortie de la commande et méthode de vérification des drops. **Critères (12 pts).** Driver et déploiement vérifiés (3), règle positive fonctionnelle (3), exception étroite et test négatif (3), preuve de non-blocage et vérification des pertes/erreurs (3).

### Exercice C : Tetragon : observation puis enforcement ciblé (12 points)

**Contexte.** Vous devez détecter l'exécution d'un binaire de test puis empêcher son exécution, en démontrant que les processus légitimes ne sont pas affectés.

**Travail demandé.**

1. Créez un namespace `exam-tetragon` et une politique `TracingPolicyNamespaced` ou une politique avec un sélecteur de pod étroit qui observe l'exécution de `/tmp/exam-deny` avec l'action `Post`. Vérifiez l'événement avec la CLI ou les journaux d'export.
2. Écrivez un test positif (le binaire est exécuté et l'événement apparaît) et un test négatif (un binaire autorisé s'exécute sans événement ou avec le comportement attendu).
3. Créez une seconde politique ou modifiez la première pour appliquer `Sigkill` uniquement au binaire de test dans ce namespace. Vérifiez le code de sortie ou le signal du processus tué et l'absence d'impact sur le processus légitime.
4. Désactivez ou supprimez la politique d'enforcement et montrez que l'exécution redevient possible. Conservez une preuve du retour arrière.

**Rendus attendus.** Les deux politiques, la commande de test, les événements, les codes de sortie, la preuve de non-impact et la preuve de rollback. **Critères (12 pts).** Politique d'observation correctement ciblée (3), test positif et négatif (3), enforcement ciblé prouvé et non destructif pour le reste du namespace (3), rollback et analyse de risque (3).

### Exercice D : Cilium et Hubble : isolement et preuve réseau (12 points)

**Contexte.** Deux applications `app-a` et `app-b` doivent communiquer uniquement selon une règle explicite : `app-a` peut joindre `app-b` sur le port HTTP, mais `app-b` ne peut pas initier de flux vers un service tiers ou vers `app-a`.

**Travail demandé.**

1. Créez un namespace `exam-net` avec deux déploiements et Services exposant chacun une page HTTP. Vérifiez que Cilium et Hubble sont opérationnels.
2. Appliquez une politique `CiliumNetworkPolicy` en allow-list qui autorise le flux requis et refuse le reste. Testez le flux autorisé et un flux non autorisé (par exemple de `app-b` vers `app-a`, ou vers un autre namespace). Prouvez le refus avec le verdict Hubble adapté.
3. Ajoutez si possible une règle DNS ou L7 ciblée et montrez qu'elle n'ouvre que ce qui est nécessaire. Montrez un test négatif hors de la règle.
4. Supprimez la politique et vérifiez que le comportement revient à l'état antérieur ; documentez ce que vous auriez dû vérifier avant de l'appliquer en production.

**Rendus attendus.** Les manifests, les commandes `hubble observe` et leurs sorties, les codes de retour des tests, la preuve du retrait de la politique et une note de risque. **Critères (12 pts).** Connectivité initiale prouvée (2), politique allow-list fonctionnelle (4), refus prouvé et test négatif (3), retrait/rollback et analyse de risque (3).

### Exercice E : Détection, corrélation et réponse (12 points)

**Contexte.** Dans le namespace `exam-net`, créez un pod `victim` avec un ServiceAccount et un pod `attacker` qui lit le jeton du ServiceAccount, exécute un outil réseau et tente une sortie vers un service de test local. Vous devez détecter, corréler, confiner et préserver les preuves.

**Travail demandé.**

1. Déclenchez une séquence contrôlée : lecture du jeton, exécution d'un binaire réseau, tentative de connexion sortante. Captez les événements avec au moins deux sources disponibles (Falco, Tetragon, Hubble, audit Kubernetes local selon l'environnement).
2. Construisez un tableau de corrélation horodaté UTC avec source, pod UID, processus ou `exec_id`, action et clé de jointure. Indiquez explicitement ce qui est une confirmation du même fait et ce qui est un fait distinct.
3. Produisez une alerte enrichie (sévérité, tenant, actif, résumé, preuves et propriétaire) et expliquez la déduplication mise en œuvre ou proposée.
4. Confinez le pod sans le supprimer : isolez le réseau et vérifiez qu'il reste en cours d'exécution tout en refusant la sortie. Collectez avant ou pendant l'action les éléments de preuve disponibles, puis calculez leurs hashes. Rédigez un début de chronologie et une décision de confinement horodatée UTC.

**Rendus attendus.** Les manifests du scénario, les événements bruts, le tableau de corrélation, l'alerte enrichie, le manifeste de quarantaine, le verdict Hubble, la preuve de pod toujours actif, les hashes et le journal de décision. **Critères (12 pts).** Scénario reproductible (2), corrélation UTC sans double comptage (3), alerte priorisée et dédupliquée (2), confinement sans destruction et preuve réseau (3), collecte hashée et chronologie (2).

## Partie 3 : Cas d'incident (20 points)

**Contexte.** La société fictive **Meridian Quant** exploite un cluster `prod-eu` avec les tenants `trading-a` et `research-b`. Le lundi 15 juin 2026, pendant l'ouverture des marchés, le SOC reçoit plusieurs signaux. Le pod `risk-worker-7c9` du namespace `trading-a` traite des calculs de risque ; il utilise le ServiceAccount `risk-worker`. Un ingénieur a déployé la veille une mise à jour de cette application sans revue de sécurité. Le SOC dispose de Falco, Tetragon, Hubble, de l'audit Kubernetes et d'un SIEM corrélé. Les horloges des nœuds sont synchronisées par NTP, mais un contrôle a montré un écart de +3 secondes sur le nœud `prod-node-2` qui héberge le pod ; les événements de ce nœud sont horodatés localement en UTC+02 dans une partie des exports, selon une anomalie de collecte connue mais non corrigée.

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

**Question 1 : Triage et chronologie (6 points).** Reconstruisez une chronologie en UTC des événements pertinents, en corrigeant l'écart horaire et en signalant les incertitudes. Classez les événements selon une matrice ou des tactiques ATT&CK pertinentes. Identifiez les confirmations, les doublons probables, les faits manquants et l'impact potentiel sur le trading ou les secrets. Précisez les hypothèses que vous ne pouvez pas confirmer avec ces seuls extraits.

**Question 2 : Collecte, confinement et décision (6 points).** L'ingénieur vous appelle à 09:36 pour savoir s'il faut supprimer immédiatement le pod. Rédigez la conduite à tenir : ordre des actions, éléments à collecter avant toute suppression, mesures de confinement graduées, traitement du jeton du ServiceAccount et des flux sortants, conditions pour tuer un processus ou préserver le pod, et journal de décision attendu. Justifiez ce que vous ne faites pas et pourquoi.

**Question 3 : Détection, corrélation et limites (4 points).** Proposez une règle ou une logique de corrélation qui regroupe ces signaux en une alerte de haute confiance sans compter deux fois la même action. Expliquez comment vous détecteriez le même comportement si le binaire réseau était renommé ou si le chiffrement empêchait l'inspection L7. Identifiez au moins trois angles morts ou limites révélés par l'épisode (horloges, pipeline, buffer, rétention, etc.) et une mitigation pour chacun.

**Question 4 : Audit, communication et amélioration (4 points).** Listez le dossier de preuves minimal à conserver pour un audit DORA/NIS2 et pour la direction des risques, avec source, horodatage UTC et intégrité. Rédigez le plan de communication (qui, quand, quoi) et deux actions correctives prioritaires avec indicateur de succès. Indiquez ce que vous diriez de la fiabilité de la détection et des pertes d'événements, sans surinterpréter les métriques.

**Rendus attendus.** Un rapport structuré de 3 à 5 pages maximum sous `/exam/rendu/incident/rapport.md`, avec chronologie, décisions, preuves et limites. Les réponses purement descriptives sans priorisation ni preuve sont peu créditées. Le corrigé détaillé, les attendus par question et les pièges de notation sont dans l'**annexe E**.

<details><summary>Grille de notation et renvoi au corrigé</summary>

Le corrigé complet se trouve en **annexe E** (hors de ce sujet). Cette grille rappelle uniquement la répartition des points et les critères généraux.

- **Question 1 (6 pts)** : conversion UTC et incertitudes (2), chronologie et rattachement ATT&CK (2), distinction confirmations/doublons/manques et impact (2).
- **Question 2 (6 pts)** : préservation des preuves et ordre des actions (2), confinement gradué et révocation du jeton (2), justification des refus, décisions et journal UTC (2).
- **Question 3 (4 pts)** : logique de corrélation et clés stables (2), limites et mitigations (2).
- **Question 4 (4 pts)** : dossier de preuves et communication (2), actions correctives, indicateurs et prudence sur les métriques (2).
- **Partie 1** : 10 questions × 2 points ; **Partie 2** : 5 exercices × 12 points ; **Partie 3** : 20 points. Total 100, seuil 67.

Les réponses aux exercices pratiques sont évaluées sur les preuves et les tests positifs/négatifs, pas sur la seule présence d'un outil. Toute action destructive non autorisée ou tout secret réel exposé peut être signalé et pénalisé selon les règles de l'épreuve.

</details>
<!-- DETAIL:FIN -->
