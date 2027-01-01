# Module 1 — Fondations eBPF pour la sécurité et l'observabilité

> [← Chapitre 0](01-preliminaires.md) · [Index](README.md) · [Module 2 →](03-module-2-observabilite-runtime.md)

## 📖 Leçon du jour

Objectif : maîtriser la pratique derrière le vocabulaire du chapitre 0. Tu vas comprendre pourquoi eBPF complète utilement `auditd`, `strace` et `perf`, comment un programme est chargé et attaché, comment choisir un hook selon le compromis **stabilité / coût / visibilité**, comment maps et ring buffer remontent l'information, ce que BTF et CO-RE rendent portable, ce que le verifier exige et quels privilèges sont requis. Tu termines par le **TP 1** : BTF, `bpftool`, `bpftrace` sur `execve` et `openat`, mesure de coût, preuve négative et nettoyage.

**Durée** : ≈ 4 h avec le TP 1 (repère indicatif). **Prérequis** : appels système (`openat`, `execve`, `read`, `write`, `connect`), espace utilisateur/noyau, processus, PID, descripteur de fichier, cgroup, `bash`, lecture du C minimal. **TP associé** : TP 1, dans une **VM de laboratoire jetable** (noyau ≥ 5.8, BTF, `sudo`/root, `bpftool`, `bpftrace`, `gcc`).

---

## 🏭 L'analogie du prof : les capteurs dans les murs de l'usine

Reprends l'usine : le noyau est le bâtiment, les processus sont les ouvriers, et les **hooks** sont les endroits où poser un capteur — la porte d'entrée (`openat`), le bureau des embauches (`execve`), le standard (`connect`), ou le **comité de sécurité** qui décide si une porte s'ouvre (LSM).

Tout l'art du module tient dans une question : **où poser le capteur, et que lui demander de faire ?** Un capteur qui envoie un rapport à chaque passage (kprobe sur `vfs_read`), c'est la camionnette de rapports qui sature le pont. Un capteur sur un point stable (`tracepoint`) qui **compte sur place** (map per-CPU) est peu coûteux et prévisible. Un capteur dans le comité de sécurité (LSM) peut dire « non ». Et le **verifier** est le bureau des normes : il refuse l'automate avant installation s'il ne peut pas prouver que chaque câble est borné et que chaque boucle s'arrête.

Le **coût** est l'électricité des capteurs : un compteur agrégé coûte quelques instructions, un rapport par événement coûte une copie, un réveil et une mise en forme — sur un moteur de trading, cela se paie en **microsecondes** et en **pourcentage de CPU**.

---

## 1.1 Pourquoi eBPF pour la sécurité et l'observabilité

| Approche | Ce qu'elle voit | Coût / limite | Usage typique |
|---|---|---|---|
| `auditd` / règles d'audit | Appels système sélectionnés, authentification | Configuration rigide, volume de logs, pas d'agrégation fine dans le noyau | Conformité, audit d'accès |
| `strace` / `ptrace` | Tous les appels système d'un processus précis | Arrêt/reprise à chaque syscall, surcoût élevé, ciblage d'un PID | Débogage local |
| `perf` | Échantillonnage CPU, tracepoints, compteurs | Excellent pour le profilage, moins pour la détection comportementale et les décisions | Profilage de performance |
| Module noyau dédié | Tout, avec accès complet au noyau | Développement dangereux, compatibilité ABI, chargement de module privilégié | Instrumentation lourde, spécifique |
| **eBPF** | Processus, fichiers, réseau, ordonnanceur, sécurité | Verifier, privilèges, stabilité des hooks, coût à mesurer | Observabilité, détection, filtrage, enforcement ciblé |

eBPF apporte quatre propriétés utiles en production :

1. **Filtrage et agrégation dans le noyau** : on ne remonte que l'utile, ou un compteur/histogramme, au lieu de copier chaque appel système.
2. **Un seul mécanisme pour plusieurs signaux** : exécution, fichiers, réseau, ordonnanceur, décisions LSM.
3. **Pas d'arrêt du processus cible** : contrairement à `ptrace`, le programme s'exécute dans le contexte du hook ; il peut néanmoins ralentir ce contexte, d'où la mesure.
4. **Capacité d'action** : refuser un paquet (XDP/tc), refuser une opération LSM ou tuer un processus (Tetragon via `Sigkill`/`Signal`), pour une **réponse graduée**.

> 🏦 **En production / hedge fund** : un socle eBPF bien conçu donne une vue homogène — qui exécute quoi, quel fichier est ouvert, quelle connexion sort, avec quel conteneur et quel pod. Il ne remplace ni la gestion des identités, ni les journaux applicatifs, ni la politique réseau : il les complète et fournit la **preuve d'exécution runtime**.

---

## 1.2 Architecture noyau / espace utilisateur

Un programme eBPF n'est pas un fichier exécutable lancé par le shell. Un **agent en espace utilisateur** (`bpftool`, `bpftrace`, BCC, libbpf, Falco, Tetragon) le charge, le noyau le **vérifie**, l'agent l'**attache** à un hook, le programme s'exécute dans le contexte du noyau, et les résultats passent par des **maps** ou un **ring buffer** vers l'agent.

```mermaid
flowchart LR
    subgraph U["Espace utilisateur"]
        AG["Agent / loader<br/>bpftrace, Falco, Tetragon, libbpf"]
        AN["Analyse<br/>metriques, logs, alertes"]
    end
    subgraph K["Noyau Linux"]
        VER["Verifier"]
        PROG["Programme eBPF<br/>attache au hook"]
        HOOK["Hook<br/>tracepoint, kprobe, LSM"]
        MAP["Maps et ring buffer"]
    end
    AG -->|"bpf(BPF_PROG_LOAD)"| VER
    VER -->|"accepte"| PROG
    PROG --> HOOK
    HOOK -->|"evenements"| MAP
    MAP -->|"lecture mmap ou dump"| AN
    AN --> AG
    VER -.->|"rejet"| AG
    style VER fill:#eef8f8,stroke:#0e7c86
```

**Exemple C minimal** (illustratif, non compilé dans le TP) :

```c
#include <linux/bpf.h>
#include <bpf/bpf_helpers.h>

struct {
    __uint(type, BPF_MAP_TYPE_ARRAY);
    __uint(max_entries, 1);
    __type(key, __u32);
    __type(value, __u64);
} exec_count SEC(".maps");

SEC("tracepoint/sched/sched_process_exec")
int count_exec(void *ctx) {
    __u32 key = 0;
    __u64 *val = bpf_map_lookup_elem(&exec_count, &key);
    if (val)
        __sync_fetch_and_add(val, 1);
    return 0;
}

char LICENSE[] SEC("license") = "GPL";
```

Lecture : `SEC(".maps")` déclare une map `ARRAY` d'une entrée, lisible via `bpftool map dump`. `SEC("tracepoint/sched/sched_process_exec")` fixe le **type de programme** et le **hook** (tracepoint déclenché après un `execve` réussi). `bpf_map_lookup_elem` est un helper autorisé, mais le pointeur peut être `NULL` : le test est obligatoire. `__sync_fetch_and_add` incrémente atomiquement ; sur un compteur chaud, préfère une map per-CPU contre la **contention entre cœurs**. La licence GPL est requise pour certains helpers.

L'agent crée la map, charge le programme avec `bpf(BPF_PROG_LOAD)`, récupère un descripteur, l'attache via `perf_event_open`, `bpf_link` ou tracefs, puis lit la map. Quand l'agent s'arrête, ses descripteurs sont fermés et le programme est **détaché** (sauf épingle) : c'est pourquoi `bpftrace` nettoie ses sondes à l'arrêt.

---

## 1.3 Hooks : où brancher, avec quel compromis

Le choix du hook est **la première décision d'ingénierie** : un même besoin peut être servi par plusieurs hooks, avec des différences de stabilité, de coût et de sémantique.

| Hook | Type de programme | Stabilité | Coût relatif | Usage typique | Piège |
|---|---|---|---|---|---|
| Tracepoint | `BPF_PROG_TYPE_TRACEPOINT` | Élevée (ABI tracefs) | Faible | `sched_process_exec`, `sys_enter_openat`, `sock:inet_sock_set_state` | Moins de champs que le contexte complet |
| Raw tracepoint | `BPF_PROG_TYPE_RAW_TRACEPOINT` | Moyenne-élevée | Faible | Accès brut aux arguments | Format lié à la version du noyau |
| Kprobe / kretprobe | `BPF_PROG_TYPE_KPROBE` | Faible (symboles privés) | Moyen à élevé | Fonctions sans tracepoint, ex. `security_file_permission`, `tcp_connect` | Fonction inlinée ou renommée, `kallsyms` restreint, coût |
| Fentry / fexit | `BPF_PROG_TYPE_TRACING` | Moyenne-élevée (BTF) | Faible | Remplacement moderne des kprobes (noyaux 5.5+) | Nécessite BTF et `CONFIG_BPF_EVENTS` |
| Uprobe / uretprobe | `BPF_PROG_TYPE_KPROBE` | Faible (binaire) | Moyen | Fonctions applicatives, bibliothèques, JVM, Python | Symboles absents, binaires statiques, ASLR/offsets |
| LSM | `BPF_PROG_TYPE_LSM` | Moyenne (noyau/config) | Faible à moyen | Contrôle d'accès, refus d'ouverture/exécution | `CONFIG_BPF_LSM`, `lsm=bpf`, hooks compatibles |
| XDP | `BPF_PROG_TYPE_XDP` | Élevée (API) | Très faible (avant `skb`) | Filtrage DDoS, délestage, redirection précoce | Mode générique plus lent que native ; peu adapté à l'audit applicatif |
| TC / TCX | `BPF_PROG_TYPE_SCHED_CLS` | Élevée | Faible | Politique réseau, comptage, mirroring par interface | Nécessite `CAP_NET_ADMIN` ; périmètre par interface |
| Cgroup | Types `CGROUP_*` | Élevée | Faible | Connexions/sockets, portée conteneur, `socket_create`, `connect` | cgroup v2 surtout ; portée par hiérarchie |
| Perf event | `BPF_PROG_TYPE_PERF_EVENT` | Élevée | Moyen | Échantillonnage CPU, profils | Fréquence à régler, biais d'échantillonnage |

**Règle de choix** : commence par le hook le plus **déclaratif et stable**. Exécution : `sched_process_exec` ou `sched_process_exit` (tracepoints). Fichier : `sys_enter_openat` / `sys_exit_openat` sont stables, mais un LSM `file_open` voit aussi la **décision de sécurité** et `struct file`. Réseau : `tcp_connect` / `tcp_close` (kprobes) ou tracepoints `sock` donnent les adresses, XDP/tc voient les **paquets**. Blocage : seul un hook qui autorise le contrôle (LSM, XDP/tc, override de kprobe) le permet.

📐 **[Schéma : cartographie des hooks eBPF et de leurs compromis](diagrams/hooks-ebpf.svg)**

```mermaid
flowchart TD
    Q["Besoin : observer ou agir ?"] --> ACT{"Dois-je bloquer<br/>ou modifier ?"}
    ACT -- "non, observer" --> FREQ{"Evenement tres frequent ?"}
    ACT -- "oui, agir" --> KIND{"Sur quoi ?"}
    KIND -- "paquet reseau" --> XDP["XDP ou tc<br/>CAP_NET_ADMIN"]
    KIND -- "fichier ou processus" --> LSM["LSM<br/>CONFIG_BPF_LSM et lsm=bpf"]
    FREQ -- "oui (openat, read...)" --> AGG["Tracepoint ou fentry<br/>filtre noyau et map per-CPU"]
    FREQ -- "non (execve, connexion)" --> EVT["Tracepoint stable<br/>sinon kprobe cible"]
    AGG --> MEAS["Mesurer le delta<br/>et surveiller les pertes"]
    EVT --> MEAS
    XDP --> MEAS
    LSM --> MEAS
    style AGG fill:#eef8f8,stroke:#0e7c86
    style MEAS fill:#eef8f8,stroke:#0e7c86
```

> ⚠️ **Erreur de débutant** : « Je mets un kprobe sur `vfs_read` pour tout surveiller. » Sur un serveur qui lit des centaines de milliers de fichiers par seconde, il s'exécute pour **chaque** lecture, bibliothèques et caches compris : surcoût et volume explosent. Préfère un tracepoint ciblé, un filtre cgroup/PID ou un LSM sur les ouvertures sensibles.

---

## 1.4 Maps et communication noyau → utilisateur

Les maps sont le **seul état persistant** d'un programme eBPF.

| Type de map | Rôle | Points d'attention |
|---|---|---|
| `BPF_MAP_TYPE_ARRAY` | Tableau à index fixe | Taille fixe ; contention si partagée sur hot path |
| `BPF_MAP_TYPE_HASH` | Table clé/valeur dynamique | Coût des hachages, dimensionnement, pas d'ordre |
| `PERCPU_ARRAY` / `PERCPU_HASH` | Une copie par CPU | Élimine la contention en écriture ; l'agent doit agréger les CPU |
| `BPF_MAP_TYPE_LRU_HASH` | Hash à éviction LRU | Suivi de flux/sockets ; peut perdre des entrées anciennes |
| `BPF_MAP_TYPE_RINGBUF` | File partagée multi-producteurs | Taille en puissance de 2, consommateur `mmap`, perte si trop lent |
| `BPF_MAP_TYPE_PERF_EVENT_ARRAY` | Buffer perf par CPU | Plus ancien, copies par CPU, réveils nombreux ; remplacé par ringbuf |
| `BPF_MAP_TYPE_PROG_ARRAY` | Programmes pour tail calls | Chaînage, limite de profondeur |
| `ARRAY_OF_MAPS` / `HASH_OF_MAPS` | Maps imbriquées | Configuration par conteneur/cgroup |

Trois arbitrages : **haut débit** → `RINGBUF`, buffer partagé, moins de copies, consommation ordonnée ; **métriques** → maps per-CPU + agrégation utilisateur, souvent plus économiques qu'un événement par occurrence ; **traces** → ring buffer, mais l'agent doit **suivre le rythme**, sinon des événements sont perdus (surveille le **compteur de pertes**). Agrégé = peu de volume, moins de détail ; événement par occurrence = détail, mais copie, réveil et traitement à chaque fois.

---

## 1.5 BTF et CO-RE : portabilité des programmes

Pour lire un champ d'une structure noyau (`task_struct->cred`, `sock->__sk_common.skc_daddr`), le programme doit connaître son **offset** sur la machine cible. Sans BTF, il faut compiler contre les en-têtes exacts du noyau : cela casse à chaque version ou distribution. Avec BTF et CO-RE :

1. `bpftool btf dump file /sys/kernel/btf/vmlinux format c` génère un `vmlinux.h` portable.
2. Le programme est compilé avec `preserve_access_index` (option CO-RE de libbpf) : les accès aux champs deviennent des **relocations**.
3. Au chargement, libbpf lit le BTF de la cible (`/sys/kernel/btf/vmlinux`), résout les **offsets réels** et adapte le programme.
4. Si un champ a disparu ou changé de type, le chargement échoue proprement (« **CO-RE relocation failed** ») et il faut adapter le programme.

```bash
sudo bpftool btf dump file /sys/kernel/btf/vmlinux format c | head -20
sudo bpftool btf dump file /sys/kernel/btf/vmlinux format raw | grep -m1 "STRUCT 'task_struct'"
```

`format c` produit le `vmlinux.h` : ne l'ajoute **pas à Git**, régénère-le pour ton noyau de build. `format raw` vérifie qu'un type existe et permet d'inspecter sa définition.

> ⚠️ **Piège** : BTF ne remplace pas la stabilité des hooks. Un kprobe sur une fonction supprimée entre versions échouera même avec CO-RE ; tracepoints, fentry/fexit et LSM sont préférables pour la portabilité.

> **À savoir expliquer** : « Pourquoi CO-RE ne me dispense-t-il pas de tester sur le noyau cible ? » CO-RE adapte les **offsets de types** du BTF, pas la sémantique des hooks, la disponibilité des fonctions, les helpers autorisés selon le type de programme, ni les champs supprimés. Un programme qui compile sur 6.1 peut échouer à se charger sur 5.15 : prévois un test de chargement en CI ou au déploiement.

---

## 1.6 Verifier, privilèges et limites

Le **verifier** est un analyseur statique exécuté au chargement ; il parcourt **tous les chemins** et vérifie :

- **Bornes mémoire** : accès à une map, à la pile ou à une structure noyau prouvé dans les limites, ou via `bpf_probe_read_kernel` qui gère la faute.
- **Pile limitée à 512 octets** par programme : les grosses structures vivent dans des maps ou sont lues champ par champ.
- **Boucles bornées** : depuis le noyau **5.3**, autorisées si le verifier prouve une borne ; avant, il fallait dérouler le code.
- **Appels autorisés** : pas d'appel arbitraire à une fonction noyau ; seulement helpers et fonctions BPF-à-BPF dans les limites permises.
- **Complexité** : limite de l'ordre du **million d'instructions** vérifiées ; un programme trop gros ou trop ramifié est rejeté avec un journal détaillé.
- **Pointeurs** : le verifier suit leur provenance et interdit conversions douteuses ou fuites de pointeur noyau.
- **Contraintes** : pas de flottants dans les programmes classiques, pas de sommeil ni d'attente bloquante dans la plupart des types.

| Capacité / réglage | Portée | Remarque |
|---|---|---|
| `CAP_BPF` | Chargement de programmes, création de maps (noyau 5.8+) | Souvent avec `CAP_PERFMON` (probes) et `CAP_NET_ADMIN` (XDP/tc) |
| `CAP_PERFMON` | Événements perf et certaines sondes | Sépare l'observabilité de `CAP_SYS_ADMIN` |
| `CAP_NET_ADMIN` | tc, XDP, certaines opérations réseau | Requis même avec `CAP_BPF` pour les hooks réseau |
| `CAP_SYS_ADMIN` | Ancien régime, cas résiduels | Capacité fourre-tout des vieux noyaux |
| `/proc/sys/kernel/unprivileged_bpf_disabled` | eBPF pour utilisateurs non privilégiés | `0` = autorisé, `1` = interdit, `2` = interdit jusqu'au reboot ; la plupart des distributions récentes mettent `2` |
| `BPF token` (noyau 6.9+) | Délégation contrôlée dans un conteneur | Via un démon privilégié, pas un substitut à une politique de privilèges |

Des bugs du verifier ont permis des **élévations de privilèges locales** (CVE-2020-8835, CVE-2021-3490) quand eBPF non privilégié était actif : désactive-le et traite tout conteneur capable de charger des programmes comme un composant de confiance de l'hôte.

**Limites** : kprobes non stables (symbole, `kallsyms` restreint, inlining) ; **perte d'événements** (ring buffer plein, CPU saturé, agent bloqué) ; **coût non nul** sur le chemin chaud ; **pas de persistance automatique** (sondes orphelines après crash d'agent) ; **périmètre global** hors filtrage cgroup/PID ; **observabilité ≠ vérité applicative** (eBPF ne voit pas le sens métier).

> ⚠️ **Erreur de débutant** : supprimer un programme inconnu vu dans `bpftool prog list`. Il peut appartenir à Cilium, kube-proxy, Falco ou Tetragon. Liste seulement ; arrête uniquement tes propres outils.

---

## 1.7 TP 1 — BTF, bpftool, bpftrace, mesure de coût et nettoyage

> 🧪 **Manipulation de laboratoire uniquement** — VM jetable, noyau ≥ 5.8, BTF, `sudo`/root. Jamais sur un poste partagé, un serveur de production ou une machine de trading. **Rollback** : `Ctrl-C` ou `kill -INT` à chaque étape, suppression de tes fichiers temporaires à l'étape 7. Ne touche jamais à un programme eBPF que tu n'as pas chargé.

**Objectif** : vérifier BTF, inventorier programmes et maps, tracer `execve` et `openat`, mesurer le coût d'une sonde sur un appel fréquent, prouver un cas négatif et nettoyer. Installe `bpftool` (`linux-tools-$(uname -r)` ou paquet `bpftool`) et `bpftrace` selon ta distribution, puis vérifie les versions : options et syntaxe évoluent.

### Étape 1 — Vérifier BTF et les outils

```bash
uname -r
ls -lh /sys/kernel/btf/vmlinux
sudo bpftool version
bpftrace --version
sudo cat /proc/sys/kernel/unprivileged_bpf_disabled
```

`uname -r` donne la version du noyau (elle conditionne helpers et hooks). `/sys/kernel/btf/vmlinux` doit exister et faire **quelques mégaoctets** ; son absence bloque CO-RE et les probes modernes. `unprivileged_bpf_disabled` doit valoir `1` ou `2` sur un système durci (`0` n'est pas recommandé en production).

### Étape 2 — Lire le BTF et inventorier (lecture seule)

```bash
sudo bpftool btf dump file /sys/kernel/btf/vmlinux format c | head -20
sudo bpftool prog list | head -20
sudo bpftool map list | head -20
```

Sortie attendue : des types C (`typedef`, `struct`) ; puis des lignes `id`, `type`, `name`, `tag`, `load_time` pour les programmes, et `id`, `name`, `type`, `key_size`, `value_size`, `max_entries` pour les maps. **Piège** : les programmes affichés ne sont pas tous à toi ; ne les détache pas (`bpftool prog list` est en lecture seule).

### Étape 3 — Tracer `execve` avec `bpftrace`

```bash
sudo bpftrace -e 'tracepoint:syscalls:sys_enter_execve
{
  printf("%-6d %-16s %s\n", pid, comm, str(args->filename));
}'
```

Dans un second terminal, exécute `ls -l /etc/hostname`, puis reviens au premier et fais `Ctrl-C`. Le tracepoint `syscalls:sys_enter_execve` est stable (le préfixe `tracepoint:` est obligatoire). `comm` est le nom court du processus **avant** l'exécution, pas le binaire cible, qui se lit dans `args->filename`. `str()` convertit le pointeur utilisateur en chaîne lisible (sinon tu n'affiches qu'une adresse). Sortie attendue : une ligne par `execve` de l'hôte, dont ton `ls` (`comm` souvent `bash`, `filename` `/usr/bin/ls`). **Piège** : si rien ne s'affiche, tu as peut-être filtré sur `comm == "ls"` (au moment du tracepoint, `comm` est encore le shell) ou oublié root.

### Étape 4 — Tracer `openat` et filtrer côté noyau

```bash
sudo bpftrace -e 'tracepoint:syscalls:sys_enter_openat /comm == "cat"/
{
  printf("%d %s %s flags=%d\n", pid, comm, str(args->filename), args->flags);
}'
```

Puis, dans un autre terminal : `cat /etc/hostname >/dev/null`. Le filtre `/comm == "cat"/` est évalué **dans le noyau** : seuls les événements de `cat` remontent — premier réflexe de performance. `args->flags` est un entier (par exemple `0` pour `O_RDONLY`). **Piège** : selon sa libc, un programme utilise `openat2` ou `open` ; liste les hooks avec `sudo bpftrace -l 'tracepoint:syscalls:*open*'`. Ne conclus pas qu'un fichier n'a pas été ouvert parce qu'un seul hook est vide.

### Étape 5 — Mesurer le coût d'une sonde

Crée `/tmp/lab-openbench.c` :

```c
#include <fcntl.h>
#include <unistd.h>

int main(void) {
    for (int i = 0; i < 200000; i++) {
        int fd = openat(AT_FDCWD, "/dev/null", O_RDONLY);
        if (fd >= 0)
            close(fd);
    }
    return 0;
}
```

Compile et mesure la **référence** sur 3 runs :

```bash
gcc -O2 -o /tmp/lab-openbench /tmp/lab-openbench.c
for run in 1 2 3; do
  start=$(date +%s%N)
  /tmp/lab-openbench
  end=$(date +%s%N)
  echo "baseline $(( (end - start) / 1000000 )) ms"
done
```

Puis mesure avec **agrégation dans le noyau** (aucun événement par occurrence) :

```bash
sudo bpftrace -e 'tracepoint:syscalls:sys_enter_openat /comm == "lab-openbench"/
{
  @opens = count();
}' > /tmp/lab-bpftrace.out 2>&1 &
BPF_PID=$!
sleep 1
start=$(date +%s%N)
/tmp/lab-openbench
end=$(date +%s%N)
echo "avec eBPF $(( (end - start) / 1000000 )) ms"
sudo kill -INT "$BPF_PID"
wait "$BPF_PID" 2>/dev/null || true
cat /tmp/lab-bpftrace.out
```

`@opens = count()` est une **map d'agrégation** incrémentée dans le noyau, sans `printf` par événement. `sleep 1` laisse la sonde s'attacher (sinon les premiers appels sont manqués). `kill -INT` arrête proprement `bpftrace` et affiche ses maps ; `wait` récupère la sortie — **rollback** de la sonde avant de continuer. Résultat attendu : compteur final **200000** (ou très proche si un `openat` échoue) et durée en hausse par rapport à la référence. Sur une VM moderne, l'agrégation noyau sur cet appel trivial ajoute souvent de **quelques dizaines de millisecondes à quelques dixièmes de seconde**, selon CPU et version de `bpftrace` : le chiffre exact n'importe pas, **la démarche de mesure** oui. **Piège** : un `printf` par événement ferait dominer le ring buffer et la mise en forme vers l'espace utilisateur. Compare aussi avec le filtre `str(args->filename) == "/dev/null"` : il réduit le travail, mais **pas le coût du hook lui-même**.

### Étape 6 — Preuve négative

```bash
sudo bpftrace -e 'tracepoint:syscalls:sys_enter_openat /comm == "jamais-ce-processus"/
{
  printf("ne doit jamais s afficher\n");
}'
# Dans un autre terminal : ls /etc/hostname
```

Aucune sortie ne doit apparaître : le filtre noyau fonctionne. Fais `Ctrl-C`, puis teste **sans privilèges** :

```bash
sudo -u nobody bpftrace -e 'BEGIN { printf("test\n"); }'
```

Attends-toi à un **échec** (`EPERM`, `BPF requires CAP_BPF` ou équivalent selon la version) : le chargement eBPF n'est pas non privilégié sur un système durci. Si le test réussit, vérifie `unprivileged_bpf_disabled` et ne considère pas ce système comme durci.

### Étape 7 — Nettoyage et critères de réussite

Fais `Ctrl-C` sur les `bpftrace` encore ouverts, puis :

```bash
pgrep -a bpftrace || echo "aucun bpftrace restant"
rm -f /tmp/lab-openbench /tmp/lab-openbench.c /tmp/lab-bpftrace.out
```

Ne supprime **aucun autre** programme eBPF (pas de `bpftool prog delete` sur un identifiant inconnu). **Critères de réussite** : BTF vérifié, versions notées, événements `execve` et `openat` observés avec leurs champs, compteur proche de **200 000**, delta de durée mesuré et interprété, test négatif du filtre et des privilèges observé, aucun processus `bpftrace` résiduel.

### Erreurs fréquentes du TP 1

| Symptôme | Cause probable | Correctif |
|---|---|---|
| Aucun `execve` de `ls` | Filtre sur `comm == "ls"` | Retire le filtre : `comm` est encore le shell |
| Aucun événement `openat` | Le binaire utilise `openat2` ou `open` | Liste les hooks avec `bpftrace -l` |
| Compteur à 0 | Sonde pas encore attachée | Ajoute `sleep 1` avant le workload |
| Delta énorme | `printf` par événement | Utilise `count()` et agrège dans le noyau |
| `sudo -u nobody` réussit | `unprivileged_bpf_disabled=0` | Système non durci : à corriger |
| Sondes qui persistent | `bpftrace` encore vivant | `Ctrl-C`, `pgrep -a bpftrace`, `kill -INT` |

---

## 🧠 Vérifie ta compréhension

1. Pourquoi le verifier rejette-t-il une boucle non bornée, et depuis quelle version les boucles bornées sont-elles autorisées ?
2. Quelles différences de stabilité, de coût et de visibilité entre un tracepoint, un kprobe et un hook LSM ?
3. Explique BTF et CO-RE, et pourquoi CO-RE ne garantit pas qu'un kprobe fonctionne sur tous les noyaux.
4. Pourquoi préférer une map per-CPU ou un compteur agrégé à un événement par appel système sur un chemin chaud ?
5. Que se passe-t-il si un conteneur non privilégié tente de charger un programme eBPF avec `unprivileged_bpf_disabled=2` ?
6. Dans le TP 1, pourquoi le compteur `@opens` doit-il être proche de 200 000, et pourquoi le delta exact importe-t-il moins que la démarche ?
7. Pourquoi le test `sudo -u nobody bpftrace ...` est-il un test négatif utile, et que conclure s'il réussit ?

<details><summary>Voir la réponse</summary>

1. Parce qu'un programme noyau doit garantir sa **terminaison** et des bornes mémoire : sans borne, le verifier ne peut pas prouver que chaque chemin se termine. Les boucles bornées sont autorisées depuis **Linux 5.3** ; avant, il fallait les dérouler.
2. Le **tracepoint** est stable et peu coûteux, mais n'expose que les champs prévus. Le **kprobe** s'accroche à un symbole arbitraire, peut casser entre versions (inlining, renommage, `kallsyms` restreint) et coûte davantage. Le **hook LSM** est un point de **décision** qui permet de refuser, mais exige `CONFIG_BPF_LSM`, `lsm=bpf` et un noyau adapté.
3. BTF décrit les types du noyau cible ; CO-RE compile le programme avec des relocations d'accès aux champs résolues au chargement par libbpf. CO-RE adapte les **offsets**, pas l'existence du hook, sa signature, les helpers ou la sémantique : un kprobe sur une fonction supprimée ou inlinée échouera.
4. Un événement par occurrence implique copie vers le ring buffer, réveil et traitement en espace utilisateur, avec risque de saturer le CPU ou de perdre des événements. Une map per-CPU ou un compteur agrégé supprime la contention et ne remonte qu'un résumé ; la contrepartie est une résolution plus grossière, sans événement individuel.
5. Le chargement échoue avec `EPERM` et le programme ne s'attache pas. La valeur `2` verrouille le réglage pour la durée de vie du noyau ; seul un processus disposant des capacités requises (`CAP_BPF`, etc.) peut charger. C'est le comportement attendu d'un hôte durci.
6. La boucle exécute **200 000** `openat` : un compteur proche confirme que la sonde a vu tous les événements (aux échecs près). Le delta exact dépend du CPU et de la version de `bpftrace` ; ce qui compte, c'est d'avoir une **référence**, un **delta mesuré** et une interprétation (coût du hook vs coût de remontée).
7. Il vérifie qu'un compte **non privilégié** ne peut pas charger de programme : c'est la preuve que le durcissement est actif. S'il réussit, `unprivileged_bpf_disabled` vaut probablement `0` : tout processus local pourrait charger du code eBPF, ce qui a historiquement permis des élévations de privilèges.

</details>

---

## ✅ Synthèse

- eBPF complète `auditd`, `strace`, `perf` et les modules noyau par le **filtrage noyau**, la **couverture multi-signaux**, l'**absence d'arrêt du processus cible** et la **capacité d'action** — au prix d'un coût à mesurer.
- Cycle de vie : **agent → `bpf(BPF_PROG_LOAD)` → verifier → JIT → attachement → événements → maps/ring buffer → agent** ; le détachement suit la fermeture des descripteurs.
- Choix du hook : commence par le plus **déclaratif et stable** (`tracepoint`, `fentry`, LSM) ; kprobes/uprobes en dernier recours, XDP/tc pour le réseau.
- **Compromis** : tracepoint = stable, faible coût ; kprobe = souple mais fragile et coûteux ; LSM = décision de sécurité mais configuration exigeante ; XDP = très faible coût avant `skb`.
- **Maps** : `ARRAY`, `HASH`, `PERCPU_*`, `LRU_HASH`, `RINGBUF` (noyau 5.8+), `PERF_EVENT_ARRAY`. Compteur agrégé pour les métriques, ring buffer pour les traces, **surveiller les pertes**.
- **BTF** (`/sys/kernel/btf/vmlinux`, `CONFIG_DEBUG_INFO_BTF`) + **CO-RE** résolvent les offsets au chargement ; ils ne garantissent ni les hooks, ni la sémantique, ni les helpers.
- **Verifier** : bornes mémoire, pile **512 octets**, boucles bornées depuis **5.3**, complexité de l'ordre du **million d'instructions**, pas de flottants, pas de sommeil. Sûreté mémoire ≠ justesse de la règle.
- **Privilèges** : `CAP_BPF` (5.8+), `CAP_PERFMON`, `CAP_NET_ADMIN` pour XDP/tc, `CAP_SYS_ADMIN` en héritage ; `unprivileged_bpf_disabled=2` sur un hôte durci ; CVE-2020-8835 et CVE-2021-3490 rappellent pourquoi.
- **TP 1** : BTF et versions vérifiés, inventaire en lecture seule, `execve` et `openat` filtrés dans le noyau, benchmark **200 000** `openat` avec compteur agrégé, preuve négative, nettoyage contrôlé.
- La bonne question n'est jamais « eBPF est-il rapide ? » mais « **quel surcoût mesuré, à quelle fréquence, avec quelle perte d'événements, et quelle preuve gardons-nous ?** ».

> **À retenir** : un bon programme eBPF n'est pas celui qui voit tout, c'est celui qui **voit la bonne chose, au bon endroit, et dont on peut prouver le coût**.

---

> [← Chapitre 0](01-preliminaires.md) · [Index](README.md) · [Module 2 →](03-module-2-observabilite-runtime.md)
