# À retenir — Sécurité runtime & observabilité eBPF

Cette fiche condense les mécanismes du cours pour réviser avant un entretien, une revue de risque ou un incident runtime. Elle relie chaque outil à ce qu'il voit, à son coût et à sa preuve. Elle ne remplace pas les TP : charger une sonde, mesurer un coût et rater un test négatif installent la méthode.

## Les notions expliquées simplement

### 1. eBPF
eBPF (extended Berkeley Packet Filter) est un mécanisme du noyau Linux qui permet d'exécuter des programmes vérifiés, puis JIT-compilés (compilés à la volée en code natif), à des points précis du noyau. Au lieu de fouiller les journaux après coup, on installe un capteur programmable sur un événement comme l'exécution d'un processus ou l'ouverture d'un fichier. **Pourquoi ça compte en production/hedge fund :** un seul agent noyau peut observer processus, fichiers, réseau et appels système, mais le coût réel dépend du hook choisi et de sa fréquence, pas d'une magie « gratuite ».

### 2. Hooks eBPF
Un hook est le point d'ancrage où le programme eBPF s'exécute : tracepoint (événement stable), kprobe (appel noyau précis mais fragile), fentry/fexit (via BTF), uprobe (fonction utilisateur), LSM (Linux Security Module, pour refuser une action) ou cgroup/XDP/tc (réseau et conteneurs). C'est choisir entre une caméra fixe bien placée et une caméra collée sur un fil qui peut bouger à chaque mise à jour du noyau. **Pourquoi ça compte en production/hedge fund :** un hook chaud s'exécute à chaque occurrence même quand le filtre rejette, donc le mauvais choix crée du CPU, du jitter et des pertes d'événements invisibles.

### 3. BTF, CO-RE et verifier
BTF (BPF Type Format) décrit les types du noyau, CO-RE (Compile Once, Run Everywhere) réécrit les offsets pour que le même programme s'adapte à plusieurs noyaux, et le verifier est le contrôleur du noyau qui garantit la sûreté mémoire avant chargement. CO-RE est un adaptateur universel de prise, pas une garantie que la prise existe encore ni que la règle est juste. **Pourquoi ça compte en production/hedge fund :** le verifier n'empêche ni les faux positifs ni un coût excessif, et il faut tester le chargement sur le noyau réel de chaque serveur.

### 4. Maps, ring buffer et pertes silencieuses
Les maps sont des tables en mémoire partagées entre le noyau et l'espace utilisateur ; le ring buffer est un tampon circulaire qui transporte les événements vers l'agent, et les maps per-CPU ou LRU réduisent les conflits mais peuvent évincer des entrées. Imaginez un entonnoir : si l'agent exporte plus lentement que le noyau ne produit, le trop-plein disparaît sans crier. **Pourquoi ça compte en production/hedge fund :** une alerte absente ne prouve pas une activité absente ; surveiller les compteurs de drops et privilégier les compteurs agrégés au `printf` par événement est vital.

### 5. Identifiants stables et cardinalité
Un PID (Process Identifier) dépend du namespace et peut être recyclé, `comm` est tronqué et modifiable, tandis que le cgroup, le pod UID et la fenêtre temporelle sont des identifiants plus fiables. C'est la différence entre reconnaître quelqu'un par son prénom (ambigu) et par son matricule (unique). **Pourquoi ça compte en production/hedge fund :** corréler par PID seul pointe le mauvais processus ou le mauvais pod ; mesurer les percentiles (dont le p99) et agréger par service évite aussi une explosion de cardinalité.

### 6. Falco
Falco est un agent de détection runtime qui évalue des règles YAML sur des événements noyau (fichiers, syscalls, processus) et alerte sans bloquer ; le module `modern_ebpf` exige BTF et un noyau récent. Une règle, une macro, une liste et une exception s'apprennent comme des règles d'incendie : une exception est un trou de détection documenté, à garder étroite, nommée et testée avec un cas voisin. **Pourquoi ça compte en production/hedge fund :** désactiver une règle au premier faux positif crée un angle mort permanent, et Falco ne remplace pas un mécanisme de blocage.

### 7. Tetragon
Tetragon observe puis peut agir dans le noyau via une `TracingPolicy`, qui associe des hooks, des sélecteurs et une action `Post` (observer), `Sigkill`, `Signal` ou `Override`. Plusieurs sélecteurs se combinent en OR et les filtres d'un même sélecteur en AND, comme une liste d'invités où chaque ligne est un groupe et chaque condition un critère. **Pourquoi ça compte en production/hedge fund :** `Post` n'arrête rien et `Sigkill` n'annule pas une opération déjà commencée ; on commence donc en observation avec un ciblage étroit avant de bloquer.

### 8. Cilium, identités et politiques réseau
Cilium fait du réseau Kubernetes un contrôle par identité issue des labels plutôt que de l'IP, et une politique qui sélectionne un endpoint en ingress ou egress bascule cette direction en allow-list. Un contrôleur de politique réseau (CNP, CiliumNetworkPolicy) fonctionne comme un portier qui ne laisse passer que les personnes et les destinations listées, et les politiques se cumulent en union. DNS, L7 (couche applicative), chiffrement WireGuard/IPsec et mTLS applicatif restent des couches distinctes. **Pourquoi ça compte en production/hedge fund :** une règle DNS n'autorise pas l'IP résolue, des labels absents peuvent rendre une politique inopérante, et un flux vide ne prouve pas l'absence de trafic.

### 9. Corrélation et preuve
Aucun capteur ne voit tout : Falco voit fichiers et syscalls, Tetragon processus et actions, Hubble réseau, et l'audit Kubernetes l'API. La détection utile vient de la corrélation de ces sources autour d'une identité stable, normalisée en UTC, sans effacer les sources originales, et d'artefacts hachés. **Pourquoi ça compte en production/hedge fund :** collecter avant de supprimer un pod et conserver la chronologie permet de reconstruire une attaque sur une stratégie ou un portefeuille, et de fournir des preuves exploitables.

### 10. Coût, SLO et multi-tenant
Le coût eBPF se démontre avec des chiffres : nombre de hooks, fréquence, filtres, buffers et volume d'export, mesurés avant/après sur une charge représentative avec un SLO (Service Level Objective, objectif de niveau de service) dédié aux pertes. Un namespace Kubernetes seul n'est pas une frontière de sécurité multi-tenant, et un capteur installé sur un hôte compromis ne peut pas être l'unique preuve. **Pourquoi ça compte en production/hedge fund :** sur des charges de marché sensibles au jitter, versionner les politiques, déployer en canari et prouver la rétention sont aussi importants que la détection elle-même.

## L'essentiel en 10 idées

1. **eBPF transforme le noyau en capteur programmable.** Un programme vérifié, JIT-compilé et attaché à un hook lit le contexte, filtre et agrège avant l'espace utilisateur. Ce n'est ni un module noyau ni une sécurité gratuite : le coût dépend du hook, de la fréquence et du volume remonté.

2. **Le choix du hook est la première décision de coût et de stabilité.** Tracepoint stable, kprobe précis mais fragile, fentry/fexit via BTF, uprobe utilisateur, LSM pour refuser, cgroup/XDP/tc pour le réseau. Un hook chaud s'exécute à chaque occurrence même si le filtre rejette.

3. **BTF et CO-RE améliorent la portabilité, pas la vérité.** CO-RE adapte les offsets des types, pas l'existence d'un symbole, les helpers ni la sémantique d'un hook. Le verifier garantit la sûreté mémoire, pas la justesse de la règle ; testez le chargement sur le noyau cible.

4. **Maps et buffers sont finis ; les pertes sont silencieuses.** Ring buffer, maps per-CPU, LRU qui évince sans prévenir : un producteur plus rapide que l'agent perd des événements. Une alerte absente ne prouve pas une activité absente ; surveillez les drops et préférez les compteurs agrégés au `printf` par événement.

5. **Corrélez par identifiants stables, pas par nom.** Le PID dépend du namespace et est recyclé, `comm` est tronqué et modifiable ; utilisez cgroup, pod UID et fenêtre temporelle. Mesurez les percentiles et agrégez par service pour éviter la cardinalité.

6. **Falco détecte et alerte, il ne bloque pas.** `modern_ebpf` exige BTF et un noyau récent ; règles, macros, listes et exceptions doivent être testées. Une exception est un trou de détection documenté : étroite, nommée, testée avec un cas voisin ; désactiver une règle crée un angle mort.

7. **Tetragon observe puis applique des actions dans le noyau.** Une `TracingPolicy` associe hooks, sélecteurs et action `Post`, `Sigkill`, `Signal` ou `Override`. Plusieurs sélecteurs sont des OR, les filtres d'un sélecteur sont des AND ; `Post` n'arrête rien et `Sigkill` n'annule pas une opération commencée. Commencez en observation, avec un ciblage étroit.

8. **Cilium fait du réseau un contrôle par identité.** L'identité vient des labels, pas de l'IP ; une politique qui sélectionne un endpoint en ingress ou egress bascule cette direction en allow-list. DNS, L7, chiffrement WireGuard/IPsec et mTLS applicatif sont des couches distinctes ; les politiques se cumulent en union.

9. **La détection utile vient de la corrélation et de la preuve.** Falco voit fichiers et syscalls, Tetragon processus et actions, Hubble réseau, l'audit Kubernetes l'API : aucun ne voit tout. Normalisez en UTC, dédupliquez sans effacer les sources, collectez avant de supprimer un pod et hachez les artefacts ; le kill switch reste gradué, testé et réversible.

10. **Le coût et la conformité se démontrent avec des chiffres.** Additionnez hooks, filtres, buffers et export ; mesurez avant/après sur une charge représentative et surveillez les pertes avec un SLO dédié. Un namespace ne suffit pas au multi-tenant, et un capteur sur hôte compromis ne peut être la seule preuve ; versionnez politiques, canari et rétention.

## Le modèle mental en une page

```text
Processus / syscalls / réseau / API Kubernetes
        │
        ▼
Hook eBPF (tracepoint, kprobe, fentry, LSM, cgroup, tc/XDP)
        │  filtre + agrégation dans le noyau
        ▼
Maps + ring buffer ──► agent (Falco, Tetragon, Cilium/Hubble, OTel)
                             │
              ┌──────────────┴──────────────┐
              ▼                             ▼
        détection / SIEM            enforcement (Tetragon, LSM, CNP)
```

Le schéma sépare le chemin d'observation du chemin d'action : une alerte n'arrête rien sans mécanisme d'enforcement. Les pertes se produisent entre le hook, le buffer et l'export ; la corrélation relie plusieurs capteurs autour d'une identité stable.

## Gestes et commandes réflexes

| Situation | Commande / action | Ce qu'on regarde | Piège |
|---|---|---|---|
| Vérifier les prérequis | `uname -r` ; `test -r /sys/kernel/btf/vmlinux` ; `cat /proc/sys/kernel/unprivileged_bpf_disabled` | BTF, capacités, cgroup v2 | croire que root suffit |
| Explorer un hook | `bpftrace -l 'tracepoint:syscalls:*exec*'` | disponibilité, format des champs | choisir un kprobe fragile |
| Mesurer une fréquence | `bpftrace -e 'tracepoint:... { @ = count(); }'` | compteur agrégé | `printf` par événement chaud |
| Voir les programmes chargés | `bpftool prog list` ; `bpftool link list` | agents, hooks, maps | supprimer un programme inconnu |
| Diagnostiquer un rejet | `dmesg` ou `journalctl -k` puis filtrer `bpf` | verifier, helper, symbole | accuser la règle plutôt que le chargement |
| Santé Falco | `kubectl -n falco logs ds/falco -c falco --tail=120` | driver, règles chargées, drops | baisser `priority` sans mesurer |
| Tester une règle Falco | déclenchement contrôlé, puis cas voisin | alerte attendue, non-blocage | désactiver la règle au premier faux positif |
| Observer avec Tetragon | `tetra getevents -o compact --pods <pod>` | `process_exec`, arguments, action | passer directement en `Sigkill` |
| Appliquer avec Tetragon | `TracingPolicyNamespaced`, `podSelector`, chemin unique | processus tué (`137`/`143`), portée | sélecteur sans filtre ou cluster-scoped |
| Prouver un refus réseau | `hubble observe --verdict DROPPED` ; `cilium policy get` | identité, union, verdict | labels absents ; flux vide ≠ absence |
| Collecter les preuves | `date -u` ; `kubectl get pod -o yaml` ; logs ; `sha256sum` | source, heure UTC, hash | supprimer le pod avant collecte |
| Résoudre un PID | `/proc/<pid>/cgroup` ; `crictl inspect` | cgroup, container ID, pod UID | PID namespace, nom recyclé |

## Erreurs fréquentes et corrections

| Erreur | Conséquence | Correction |
|---|---|---|
| Kprobe global sur `vfs_read` | CPU et volume d'événements explosent | tracepoint ciblé, filtre cgroup/PID ou LSM |
| Croire eBPF gratuit | jitter et pertes invisibles | mesurer hook, fréquence, p99 et drops |
| Confondre Falco et blocage | action malveillante déjà exécutée | Tetragon, LSM, politique réseau ou Talon |
| Désactiver une règle ou exception large | angle mort permanent | exception étroite testée avec un voisin |
| `Sigkill` cluster-wide sans ciblage | processus critiques tués | `Post` d'abord, namespaced, chemin unique |
| Corréler par PID seul | mauvaise cible, pod recyclé | cgroup, container ID, pod UID, UTC |
| Supprimer le pod avant les preuves | preuve détruite | quarantaine, collecte et hash préalables |
| Namespace seul comme isolation | fuite entre tenants | RBAC, admission, filtrage pipeline et SIEM |

## Ce qu'il faut savoir expliquer à l'oral

**Pourquoi eBPF plutôt qu'un agent `ptrace` ?** Le programme s'exécute dans le noyau, au point d'événement, sans arrêter le processus cible. Le filtrage et l'agrégation précèdent l'espace utilisateur, avec un agent unique pour processus, fichiers, réseau et syscalls.

**CO-RE suffit-il pour être portable ?** Non : il adapte les offsets des types du BTF, pas l'existence d'un symbole, les helpers autorisés ou la sémantique d'un hook. Testez le chargement sur chaque noyau cible.

**Que garantit exactement le verifier ?** La sûreté mémoire, les bornes de boucles, la validité des pointeurs et l'usage des helpers. Il ne garantit ni la justesse de la règle, ni l'absence de faux positifs, ni un coût acceptable.

**Quelle différence entre Falco et Tetragon ?** Falco évalue des règles YAML et alerte sans bloquer ; Tetragon déclare des hooks et peut agir dans le noyau. On détecte avec l'un, on applique avec l'autre après observation.

**Pourquoi des événements disparaissent-ils sans erreur ?** Parce que le ring buffer ou l'agent est plein, ou que l'export ralentit. Sans compteur de drops et SLO dédié, une alerte absente est interprétée à tort comme une absence d'activité.

**Comment fonctionne une allow-list Cilium ?** Dès qu'une politique sélectionne un endpoint dans une direction, seuls les flux autorisés passent dans cette direction ; les politiques s'unionnent. Une règle DNS n'autorise pas l'IP résolue, et une ancienne politique peut autoriser ce que l'on croit bloquer.

**Comment relier un événement noyau à un pod ?** On combine PID hôte, cgroup v2, identifiant de conteneur et pod UID via l'API Kubernetes. Le PID seul ne suffit pas : il change de namespace et peut être recyclé.

**Comment prouver le coût et l'isolation ?** On mesure avant/après sur une charge représentative, la distribution et les drops, puis on démontre le multi-tenant par RBAC, admission, filtrage et SIEM séparés. Un namespace seul n'est pas une frontière.

## Mini-scénario

03 h 05, Falco alerte sur un shell lancé dans un conteneur de pricing ; Hubble montre en parallèle des requêtes DNS inhabituelles.

1. **Qualifier l'alerte.** Vérifiez pod UID, cgroup, image et processus parent, puis les compteurs de drops et un test voisin. On distingue un shell interactif d'un faux positif légitime avant d'agir.
2. **Préserver les preuves.** Copiez événements Falco, Tetragon, Hubble, audit Kubernetes, YAML du pod et journaux en UTC, puis hashez. Ne supprimez pas le pod : sa couche inscriptible est une preuve.
3. **Confiner progressivement.** Appliquez une politique Cilium d'egress limitée, révoquez le jeton du ServiceAccount et isolez le workload. Le confinement précède la remédiation et reste réversible.
4. **Reconstruire la chronologie.** Corrélez `execve`, lectures sensibles, connexions sortantes et appels API par pod UID. Cherchez processus enfants, persistances et autres pods portant la même image.
5. **Éradiquer et restaurer.** Remplacez l'image compromise, déployez un pod sain, faites tourner les identifiants et vérifiez le refus de l'ancien jeton. Prouvez détection et blocage par tests positif et négatif.
6. **Améliorer et documenter.** Mettez à jour règles et exceptions, ajoutez un SLO de perte d'événements et un canari. Consignez chronologie, preuves et actions correctives pour DORA/NIS2.

## Si vous ne retenez que cinq choses

- eBPF est un capteur noyau programmable, pas une sécurité gratuite : le coût dépend du hook et de la fréquence.
- Une alerte absente ne prouve rien sans mesure des drops et de la santé de l'agent.
- Falco détecte, Tetragon et LSM appliquent, Cilium contrôle le réseau.
- Une politique ou exception se teste par cas positif, cas négatif et cas voisin.
- On préserve avant de supprimer, on confine avant de remédier et on corrèle par identité stable.
