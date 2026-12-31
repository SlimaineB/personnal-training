# Module 3 — Détection comportementale avec Falco

> [← Module 2](03-module-2-observabilite-runtime.md) · [Index](README.md) · [Module 4 →](05-module-4-tetragon.md)

## 📖 Leçon du jour

Déployer Falco sur Kubernetes avec la sonde eBPF moderne, écrire des règles, prouver qu'une alerte **détecte sans bloquer**, maîtriser les faux positifs par des exceptions étroites et tuner le routage des alertes vers le SIEM.

**Durée estimée** : 4 h · **TP associé** : TP 3 · **Prérequis** : module 1, `kind`, `kubectl`, `helm`, hôte Linux noyau ≥ 5.8 avec BTF (`/sys/kernel/btf/vmlinux`), `docker` ou `podman`, 4 Go de RAM libres.

---

## 🏠 L'analogie du prof : le poste de garde et le classeur

Falco est un **poste de garde avec un classeur de règles**. La sonde eBPF est la ronde qui observe les portes et les appels ; le moteur de règles est le gardien qui compare ce qu'il voit aux règles (« un shell interactif dans un conteneur », « lecture de `/etc/shadow` ») ; les sorties sont les alertes envoyées au PC sécurité. Le gardien décrit l'infraction et appelle du renfort, mais **il ne bloque pas physiquement la porte** : c'est le rôle d'un serrurier (politique d'admission, Tetragon, Talon). Les **exceptions** sont des laissez-passer nominatifs : plus ils sont larges, plus ils laissent passer d'intrus.

---

## 3.1 Pourquoi Falco

Falco est souvent le premier capteur runtime déployé sur Kubernetes : **dizaines de règles prêtes à l'emploi** et intégration SIEM rapide. Pour un hedge fund, trois exigences s'y ajoutent :

- **Prouver** que l'événement détecté est réel, par des tests positif et négatif.
- **Maîtriser** les faux positifs qui épuisent les équipes.
- **Savoir** que l'alerte n'a pas arrêté l'attaquant.

Un shell en production ou une lecture de secret doit déclencher une alerte fiable, sans bloquer un processus de marché légitime, avec une trace exploitable par l'équipe d'incident.

---

## 3.2 Architecture de Falco

Falco sépare **collecte et décision** : la sonde noyau remonte des événements enrichis ; Falco les confronte aux règles en espace utilisateur. Une règle lourde (macros, expressions complexes) consomme du CPU côté Falco, pas dans le noyau ; à l'inverse, une sonde qui capture trop de syscalls remplit le buffer.

📐 **[Schéma : pipeline Falco, de la sonde eBPF aux sorties d'alerte](diagrams/pipeline-falco.svg)**

```mermaid
flowchart LR
    P["Processus, conteneurs, hôte"] --> D["Sonde noyau<br/>modern_ebpf (CO-RE) ou kmod"]
    D -->|"ring buffer"| S["libscap / libsinsp<br/>table processus, enrichissement conteneurs"]
    S --> M["Moteur de règles YAML<br/>condition, macros, listes, exceptions"]
    M --> O["Sorties<br/>stdout, syslog, fichier, HTTP, gRPC"]
    O --> K["Falcosidekick<br/>routage"]
    K --> SI["SIEM / Loki"]
    K --> AL["PagerDuty / Slack"]
    K --> TA["Talon<br/>réponse optionnelle"]
    style M fill:#eef8f8,stroke:#0e7c86
```

| Driver | Nature | Quand le choisir |
|---|---|---|
| `modern_ebpf` | Sonde eBPF **CO-RE** intégrée au binaire Falco, tracepoints syscall + ring buffer | **Défaut depuis Falco 0.38** ; noyau récent avec BTF (généralement ≥ 5.8), pas de compilation ni d'en-têtes |
| `kmod` | Module noyau | Repli de compatibilité ; demande des en-têtes et une compilation |
| `auto` | Sélection au démarrage | Proposé par la chart Helm récente |

- **Sonde moderne** : compilée CO-RE et embarquée dans le binaire, sans en-têtes noyau ni compilation ; l'ancienne sonde `ebpf` compilée sur l'hôte a été retirée des versions récentes. Un mauvais driver donne des événements manquants ou un pod qui ne démarre pas, pas un faux positif.
- **Ring buffer** : la sonde moderne écrit dans un buffer noyau partagé, consommé en continu par Falco ; le module noyau historique utilise un autre buffer partagé. Les deux exposent des compteurs de pertes : un buffer n'est pas une archive.
- **Enrichissement** : `libsinsp` maintient une table des processus (PID, parent, ligne de commande, conteneur) et s'appuie sur les collecteurs de conteneurs (containerd, CRI-O, Docker, Podman). Le collecteur Kubernetes optionnel (`k8s-metacollector` + plugin `k8smeta`) fournit pods, labels et namespaces ; sans lui, ces champs peuvent être absents ou `N/A`.
- **Sorties** : stdout, syslog, fichier, HTTP, gRPC. Falcosidekick se charge du routage vers Slack, PagerDuty, Elastic, Loki, etc., mais n'est **ni un détecteur ni un bloqueur**. Falco expose aussi des métriques internes (webserver sur `:8765` selon configuration).

> 🏦 **En production** : le choix du driver est un prérequis de plateforme, pas une découverte en incident. Teste le chargement sur chaque version de noyau, documente le driver actif et surveille les drops. Sur kind, la sonde voit le noyau de l'hôte : le TP reproduit le mécanisme, pas les performances d'un nœud de production.

---

## 3.3 Règles, macros, listes et priorités

Une règle Falco est une condition sur un événement enrichi :

```yaml
- rule: Read Sensitive File in Container Lab
  desc: Détecte la lecture de /etc/shadow par un processus conteneurisé
  condition: >
    evt.type in (open, openat, openat2)
    and evt.is_open_read=true
    and fd.name=/etc/shadow
    and container
  output: >
    Sensitive file read (user=%user.name process=%proc.name
    cmdline=%proc.cmdline file=%fd.name container=%container.name
    image=%container.image.repository)
  priority: WARNING
  tags: [filesystem, mitre_credential_access]
  exceptions:
    - name: trusted_reader
      fields: [proc.name, container.name]
      comps: [=, =]
      values:
        - [legit-cat, lab-falco]
```

- `rule` : identifiant unique, visible dans l'alerte et les filtres ; évite les doublons avec les règles par défaut.
- `condition` : `evt.type in (open, openat, openat2)` couvre les trois variantes ; `evt.is_open_read=true` ne garde que les lectures ; `fd.name=/etc/shadow` cible le chemin résolu ; `container` est une macro qui restreint aux processus conteneurisés (sans elle, l'alerte se déclencherait aussi sur l'hôte).
- `output` : champs `%...` (`%user.name`, `%proc.name`, `%proc.cmdline`, `%container.name`, `%container.image.repository`). N'y mets jamais de secrets : les lignes de commande peuvent en contenir.
- `priority` : sévérité pour le routage et seuil de chargement, pas un ordre d'exécution ; `tags` : routage et cartographie MITRE, sans filtrage.
- `exceptions` : le bloc `trusted_reader` ajoute implicitement `and not ((proc.name=legit-cat and container.name=lab-falco))`. `fields`, `comps` et chaque tuple de `values` sont associés positionnellement. Sans `values`, une autre règle locale peut les fournir via un `override` : c'est la mécanique de surcharge des règles par défaut.

**Macros et listes** : une macro factorise une condition (`spawned_process`, `container`, `open_read`), une liste nomme des valeurs (`shell_binaries`, `sensitive_files`). Exemple autonome :

```yaml
- list: lab_shell_binaries
  items: [bash, sh, dash, zsh, ksh]

- macro: lab_container_shell
  condition: container and spawned_process and proc.name in (lab_shell_binaries) and proc.tty != 0
```

`proc.tty != 0` distingue un shell attaché à un terminal (`kubectl exec -it`) d'un shell lancé sans TTY par un processus applicatif. Le ruleset par défaut contient déjà une règle proche (« Terminal shell in container ») : ne duplique pas son nom.

| Priorité | Sévérité | Usage typique |
|---|---|---|
| `EMERGENCY` | Maximale | Compromission active, action destructrice critique |
| `ALERT` | Très haute | Intrusion ou exfiltration en cours |
| `CRITICAL` | Haute | Élévation de privilèges, évasion confirmée |
| `ERROR` | Moyenne-haute | Comportement interdit, impact limité |
| `WARNING` | Moyenne | Lecture de fichier sensible, changement suspect |
| `NOTICE` | Faible-moyenne | Shell interactif, événement anormal non critique |
| `INFORMATIONAL` | Faible | Information de contexte |
| `DEBUG` | Très faible | Diagnostic, à ne pas router vers l'astreinte |

`falco.priority` dans `falco.yaml` fixe le **niveau minimum de règle chargée** : avec `notice`, les règles `informational` et `debug` ne sont pas chargées. Vérifie ce que tu perds avant de baisser le seuil : mieux vaut garder les règles et filtrer en aval.

---

## 3.4 Exceptions, faux positifs, tuning et alertes

**Bonnes pratiques d'exception** :

- Nomme l'exception par sa **raison** (`backup_legit_read`, `rotation_vault`), pas par un processus isolé (`not_noisy`).
- Combine au moins deux champs stables (`proc.name`, `proc.pname`, `proc.cmdline`, `container.image.repository`, `fd.name`) ; évite `container.id` et les PID volatils.
- Préfère `comps: [=, =]` ou `[startswith, =]` à un `not proc.name in (...)` global dans la condition.
- Date et attribue chaque exception ; ajoute un test négatif qui vérifie qu'elle ne masque pas un autre processus.
- Après un changement, exécute les tests avant déploiement ; `falco --validate <fichier>` vérifie la syntaxe selon la version.

> ⚠️ **Piège** : désactiver une règle (`enabled: false`) ou ajouter `proc.name != cat` dès le premier faux positif crée un **angle mort permanent**. Analyse le contexte (image, chemin, parent, namespace), ajoute une exception étroite, puis teste qu'un processus voisin déclenche toujours. Le bruit se traite par la donnée, pas par la suppression de la détection.

**Boucle de tuning** :

1. **Collecter** : active les règles sur un périmètre représentatif (lab, préproduction, namespace peu critique) pendant plusieurs jours, sans astreinte.
2. **Mesurer** : compte les alertes par règle, image et processus ; identifie les règles qui produisent 90 % du bruit et les processus légitimes derrière.
3. **Comprendre** : observe `proc.pname`, `proc.cmdline`, `fd.name`, le conteneur et le moment ; un `cat` lancé par une sauvegarde n'a pas le sens d'un `cat` lancé par un shell interactif.
4. **Réduire** : affine la condition (chemin, utilisateur, image) ou ajoute une exception étroite et nommée ; si la règle est générique et inévitable, déplace le tri vers le routage.
5. **Prouver** : test positif (le comportement interdit alerte encore), test négatif (le cas légitime n'alerte plus), test voisin (un processus similaire non excepté alerte toujours).
6. **Réviser** : images, chemins et processus changent ; une exception sans revue devient un trou.

```mermaid
flowchart TD
    R["Règle YAML<br/>condition, output, priority"] --> E["Événement enrichi<br/>proc, fd, container, k8s"]
    E --> C{"Condition vraie<br/>hors exception ?"}
    C -->|"non"| N["Aucune alerte"]
    C -->|"oui"| A["Alerte Falco<br/>détection, pas blocage"]
    A --> B["L'action a réussi<br/>exit_code=0"]
    A --> T["Tri et routage<br/>priorité, SIEM, astreinte"]
    T --> X["Exception étroite<br/>name, fields, comps, values"]
    X --> P["Test positif<br/>le cas excepté n'alerte plus"]
    X --> G["Test voisin<br/>un processus proche alerte"]
    P --> V["Revue datée<br/>propriétaire et périmètre"]
    G --> V
    V --> R
    style A fill:#fdf1e3,stroke:#9a5b06
```

**Coût et pertes** : la sonde remonte les appels système utilisés par les règles chargées ; activer toutes les règles ou `base_syscalls.all` augmente les syscalls tracés et le CPU. Surveille `syscall_event_drops` (configuration, journaux, métriques) ; si des drops apparaissent, réduis le périmètre (règles, namespaces) et vérifie le CPU et la sortie stdout.

**Intégration** : active `json_output: true` et route via Falcosidekick vers le SIEM et l'astreinte. Notifie immédiatement les alertes critiques (shell interactif en production hors maintenance, `/etc/shadow`, binaire lancé depuis `/tmp`), envoie le contexte au tableau de bord et stocke la conformité avec une rétention contrôlée. Lignes de commande et chemins peuvent contenir des jetons ou des données client : minimise les champs, rétention courte, accès restreint ; Falcosidekick et le webhook doivent être authentifiés.

**Ce que Falco ne fait pas** : il n'empêche pas la lecture de `/etc/shadow`, ne supprime pas un pod, ne bloque pas une connexion. Une alerte est une **preuve d'observation** ; la réponse est humaine (SOC) ou automatisée via Talon, Tetragon ou une politique réseau (module 4).

| Piège | Réalité |
|---|---|
| « Falco bloque l'action » | Il détecte et alerte ; le TP prouve que `cat /etc/shadow` réussit (`exit_code=0`) |
| Désactiver une règle bruyante | Angle mort permanent ; préfère une exception étroite, datée et testée |
| Absence d'alerte = activité propre | Peut être un drop (`syscall_event_drops`), un mauvais driver ou une règle non chargée |

---

## 3.5 TP 3 — Falco sur kind, shell dans un conteneur, règle et exception

**Objectif** : déployer Falco avec la sonde eBPF moderne sur un cluster kind, détecter un shell interactif, écrire une règle de lecture de fichier sensible, ajouter une exception légitime étroite, prouver que Falco n'a pas bloqué l'action et nettoyer. Vérifie `kind --version`, `helm version`, `kubectl version --client`, `test -r /sys/kernel/btf/vmlinux && echo BTF_OK` et les valeurs de la chart (par exemple 9.x pour Falco 0.45) avec `helm show values falcosecurity/falco | head -50`.

### Étape 1 — Créer le cluster et installer Falco avec une règle custom

```bash
kind create cluster --name lab-falco
kubectl cluster-info --context kind-lab-falco

cat > /tmp/lab-falco-values.yaml <<'YAML'
driver:
  kind: modern_ebpf
tty: true
falco:
  json_output: false
  priority: debug
customRules:
  lab-rules.yaml: |-
    - rule: Read Sensitive File in Container Lab
      desc: Détecte la lecture de /etc/shadow par un processus conteneurisé
      condition: >
        evt.type in (open, openat, openat2)
        and evt.is_open_read=true
        and fd.name=/etc/shadow
        and container
      output: >
        Sensitive file read (user=%user.name process=%proc.name
        cmdline=%proc.cmdline file=%fd.name container=%container.name
        image=%container.image.repository)
      priority: WARNING
      tags: [filesystem, mitre_credential_access]
      exceptions:
        - name: trusted_reader
          fields: [proc.name, container.name]
          comps: [=, =]
          values:
            - [legit-cat, lab-falco]
YAML

helm repo add falcosecurity https://falcosecurity.github.io/charts
helm repo update
helm install falco falcosecurity/falco -n falco --create-namespace -f /tmp/lab-falco-values.yaml
kubectl -n falco rollout status ds/falco --timeout=180s
```

- `driver.kind: modern_ebpf` force la sonde moderne ; en cas d'échec de driver, vérifie noyau/BTF et version de Falco, puis en dernier recours `auto` ou `kmod` avec en-têtes.
- `tty: true` force des journaux non bufferisés pour le TP (pas nécessaire à la détection) ; `json_output: false` garde des lignes lisibles, à passer à `true` en production.
- `falco.priority: debug` charge toutes les règles en lab ; choisis ce seuil consciemment en production.
- `customRules` crée un ConfigMap monté dans `/etc/falco/rules.d/`, chargé en plus du ruleset par défaut :

```bash
kubectl -n falco get pods -o wide
kubectl -n falco logs ds/falco -c falco --tail=80 | grep -iE 'modern|driver|loading rules|lab-rules' || true
```

Attendu : pod `Running`, mention de la sonde moderne et chargement de `lab-rules.yaml`.

### Étape 2 — Lancer le flux d'alertes dans un terminal

```bash
kubectl -n falco logs -f -l app.kubernetes.io/name=falco -c falco
```

Laisse ce terminal ouvert ; si le sélecteur de labels diffère selon la chart, utilise `kubectl -n falco logs -f <pod> -c falco`.

### Étape 3 — Shell interactif dans un conteneur

```bash
kubectl run lab-falco --image=debian:12-slim --restart=Never --command -- sleep 3600
kubectl wait --for=condition=Ready pod/lab-falco --timeout=120s
kubectl exec -it lab-falco -- /bin/sh
# dans le shell : id; cat /etc/hostname; exit
```

`kubectl exec -it` alloue un TTY : la règle par défaut « Terminal shell in container » attend un shell avec `proc.tty != 0`. Tu dois voir une alerte `Notice` mentionnant `container=lab-falco` et `sh` ; le nom ou la condition peut varier selon la version du ruleset. **Test négatif** : `kubectl exec lab-falco -- /bin/sh -c 'id'` (sans `-t`) ne doit pas déclencher cette règle, faute de terminal attaché.

### Étape 4 — Règle personnalisée et preuve de non-blocage

```bash
kubectl exec lab-falco -- cat /etc/shadow
echo "exit_code=$?"
```

Attendu : alerte `Read Sensitive File in Container Lab`, priorité `WARNING`, avec `process=cat`, `file=/etc/shadow`, `container=lab-falco`. Le contenu de `/etc/shadow` s'affiche et `exit_code=0` : **Falco a détecté mais n'a pas bloqué**. L'action a réussi, l'alerte est une preuve d'observation. **Test négatif** : `kubectl exec lab-falco -- cat /etc/hostname` ne doit pas déclencher la règle custom.

### Étape 5 — Exception légitime étroite

```bash
kubectl exec lab-falco -- cp /bin/cat /tmp/legit-cat
kubectl exec lab-falco -- /tmp/legit-cat /etc/shadow >/dev/null
echo "legit_exit=$?"
kubectl exec lab-falco -- cat /etc/shadow >/dev/null
```

Le binaire copié s'appelle `legit-cat` : `proc.name=legit-cat` et `container.name=lab-falco` correspondent à l'exception `trusted_reader`, qui empêche l'alerte custom. Le `cat` standard dans le même conteneur doit **toujours** déclencher l'alerte : c'est le test voisin qui prouve que l'exception n'est pas trop large. Piège : les règles par défaut peuvent aussi alerter sur `/etc/shadow` (par exemple « Read sensitive file untrusted ») ; filtre le terminal sur `Read Sensitive File in Container Lab`.

### Étape 6 — Nettoyage et critères de réussite

```bash
kubectl delete pod lab-falco --ignore-not-found
helm uninstall falco -n falco
kubectl delete namespace falco --ignore-not-found
kind delete cluster --name lab-falco
rm -f /tmp/lab-falco-values.yaml
```

**Critères de réussite** : sonde eBPF moderne active ; alerte de shell interactif observée et test sans TTY négatif ; alerte custom sur `/etc/shadow` ; commande réussie malgré l'alerte (`exit_code=0`) ; exception `legit-cat` sans supprimer l'alerte pour `cat` standard ; test négatif sur `/etc/hostname` ; cluster et release supprimés. Si la sonde moderne ne démarre pas, documente l'erreur exacte et ne valide pas le TP avec un autre driver sans le préciser.

| Erreur | Cause probable | Correction |
|---|---|---|
| Pod Falco en échec, erreur de driver | Noyau trop ancien ou BTF absent | Vérifier `test -r /sys/kernel/btf/vmlinux` ; en dernier recours `driver.kind=auto` ou `kmod` |
| Alerte custom absente | Règle non chargée, priorité filtrée, mauvais flux de logs | Vérifier `lab-rules.yaml` dans les logs et le bon pod/conteneur |
| Exception `legit-cat` sans effet | `proc.name` ou `container.name` différents | Afficher `process=` et `container=` dans l'alerte et ajuster les valeurs |
| Le `cat` standard n'alerte plus | Exception trop large ou règle désactivée | Restreindre `fields`/`values` et rejouer le test voisin |

---

## 🧠 Vérifie ta compréhension

1. Quelle est la différence entre la sonde eBPF moderne et le module noyau, et laquelle choisir sur un noyau récent ?
2. Pourquoi une alerte Falco ne constitue-t-elle pas un blocage, et comment le prouver dans le TP ?
3. À quoi servent `evt.is_open_read=true` et `container` dans la règle de lecture de `/etc/shadow` ?
4. Comment écrire une exception sans créer un angle mort trop large ?
5. Que faire si aucune alerte n'apparaît alors que l'action a été exécutée ?
6. Quel est le rôle respectif de Falcosidekick et de Talon ?
7. Comment `falco.priority` et `base_syscalls.all` influencent-ils le bruit et le coût ?

<details><summary>Voir la réponse</summary>

La sonde `modern_ebpf` est compilée CO-RE et intégrée au binaire Falco ; elle utilise BTF et un ring buffer, sans en-têtes noyau ni compilation de module. Le `kmod` est un module noyau, plus compatible avec les vieux noyaux mais demande en-têtes et installation. Sur un noyau récent avec BTF, `modern_ebpf` (ou `auto`) est le choix par défaut.

</details>

<details><summary>Voir la réponse</summary>

Falco évalue des règles en espace utilisateur et émet des alertes ; il n'annule pas la décision noyau. Dans le TP, `cat /etc/shadow` renvoie le contenu et `exit_code=0` tout en déclenchant l'alerte. Le blocage demande un hook d'action (LSM, XDP/tc, Tetragon `Sigkill`/`Override`) ou une réponse automatisée testée comme Talon.

</details>

<details><summary>Voir la réponse</summary>

`evt.is_open_read=true` restreint aux ouvertures en lecture (pas les écritures) et `container` restreint aux processus dans un conteneur, évitant de déclencher sur les lectures légitimes de l'hôte. Le type d'événement (`open`, `openat`, `openat2`) et `fd.name=/etc/shadow` complètent le ciblage.

</details>

<details><summary>Voir la réponse</summary>

Nom explicite, champs stables et combinés (`proc.name` + `container.name`, idéalement l'image ou le parent), opérateurs précis (`=`, `startswith`), valeurs minimales, propriétaire et date de revue. Teste un cas positif (le cas excepté n'alerte plus) et un cas voisin (un processus similaire alerte toujours).

</details>

<details><summary>Voir la réponse</summary>

Vérifie dans l'ordre : action conforme à la condition (bon syscall, chemin résolu, TTY), règle chargée et active, Falco qui tourne et voit les événements (driver, BTF, privilèges), `falco.priority` qui ne filtre pas, absence de drops ou de buffer bloqué, journaux du bon pod. Un test négatif et la vérification du chargement éliminent la plupart des causes.

</details>

<details><summary>Voir la réponse</summary>

Falcosidekick est un **routeur d'alertes** : il reçoit les événements Falco et les envoie vers Slack, PagerDuty, Elastic, Loki ou un webhook, sans détecter ni bloquer. Talon est un **moteur de réponse** qui applique des actions (labels, cordon, suppression de pod) à partir des alertes selon des règles dédiées ; il n'est pas activé par défaut et n'est pas couvert par le TP.

</details>

<details><summary>Voir la réponse</summary>

`falco.priority` fixe le niveau minimum de règle chargée : avec `notice`, les règles `informational` et `debug` ne sont pas chargées, ce qui réduit le bruit mais crée des angles morts. `base_syscalls.all` élargit les appels système tracés et augmente le CPU et le risque de drops ; surveille `syscall_event_drops` et réduis le périmètre (règles, namespaces) plutôt que subir les pertes.

</details>

---

## ✅ Synthèse

- **Falco** : détection comportementale runtime, règles YAML prêtes à l'emploi, enrichissement processus/conteneurs/Kubernetes, sorties stdout, syslog, fichier, HTTP ou gRPC.
- **Architecture** : sonde `modern_ebpf` (CO-RE, défaut depuis Falco 0.38, BTF, noyau généralement ≥ 5.8) ou `kmod` ; ring buffer → `libscap`/`libsinsp` ; règles en espace utilisateur ; Falcosidekick route, Talon répond.
- **Règle** : `rule`, `condition`, `output`, `priority`, `tags`, `exceptions` ; macro = condition nommée, liste = valeurs nommées ; `proc.tty != 0` distingue un shell interactif.
- **Priorités** : huit niveaux, de `EMERGENCY` à `DEBUG` ; `falco.priority` est un seuil de chargement, pas un ordre d'exécution.
- **Exception** : ajoute implicitement `and not (...)` ; champs stables et combinés, opérateurs précis, nom explicite, propriétaire, date de revue, test positif, test négatif et test voisin.
- **Tuning** : collecter, mesurer (90 % du bruit), comprendre (`proc.pname`, `cmdline`, `fd.name`), réduire, prouver, réviser ; `json_output: true`, routage SIEM, données minimisées.
- **Coût** : toutes les règles ou `base_syscalls.all` augmentent syscalls tracés et CPU ; surveiller `syscall_event_drops`, le CPU et la sortie stdout.
- **Non-blocage** : une alerte Falco n'empêche aucune action ; le TP le prouve avec `exit_code=0`. L'enforcement relève de Tetragon, d'un LSM, de XDP/tc, de Talon ou d'une politique réseau.
- **TP 3** : cluster kind, Helm avec `driver.kind: modern_ebpf`, règle custom sur `/etc/shadow`, shell interactif (`Notice`) et test sans TTY négatif, exception `legit-cat` + test voisin, nettoyage.

> **À retenir** : une alerte Falco est une **preuve d'observation**, pas une barrière : détecte large, excepte étroit, prouve par un test voisin.

---

> [← Module 2](03-module-2-observabilite-runtime.md) · [Index](README.md) · [Module 4 →](05-module-4-tetragon.md)
