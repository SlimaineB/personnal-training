# Chapitre 0 — Les bases indispensables de l'observabilité et de la sécurité eBPF

> [Index](README.md) · [Module 1 →](02-module-1-fondations-ebpf.md)

## 📖 Leçon du jour

Objectif : poser le vocabulaire et le modèle mental du cours **sans jargon inutile**, pour que tu puisses attaquer le module 1 sans jamais bloquer sur un mot. Tu vas comprendre où se situe un programme eBPF entre l'espace utilisateur et le noyau, comment il est vérifié puis attaché, comment il communique ses résultats, ce qu'il voit — et surtout ce qu'il **ne voit pas** — avant de le comparer à `auditd`, `strace` et `perf`. Rien de tout cela n'est difficile si on part d'une image concrète.

**Durée** : ≈ 3 h en lecture active, schémas personnels compris. **Prérequis** : ligne de commande Linux, notions de processus, PID, descripteur de fichier, signaux et appels système (`openat`, `execve`, `read`, `write`, `connect`) ; aucune expérience de `bpftrace`, Falco ou Tetragon n'est nécessaire. **TP** : aucun TP dédié à ce chapitre de fondation — les travaux pratiques commencent au module 1, avec le TP 1.

---

## 🏭 L'analogie du prof : l'usine et ses capteurs

Imagine une **usine** dont le **noyau** est le bâtiment central, et dont les **processus** sont les ouvriers qui circulent, ouvrent des portes, actionnent des machines et passent des appels téléphoniques. L'**espace utilisateur**, ce sont les bureaux vitrés à l'extérieur : c'est là que travaillent les contremaîtres (tes applications, tes agents), mais ils ne touchent jamais aux machines : ils passent par des **guichets** (les appels système) pour demander une ouverture de porte, une embauche, un appel.

- Un agent qui utilise **`ptrace` ou `strace`** arrête chaque ouvrier au guichet pour l'interroger : c'est très précis, mais cela immobilise la chaîne et coûte cher.
- **eBPF**, c'est autre chose : on installe des **capteurs et des automates programmables directement dans les murs**. À chaque ouverture de porte (`openat`), chaque embauche (`execve`), chaque appel téléphonique (`connect`), le capteur applique un filtre, compte, agrège ou déclenche une alarme, **sans arrêter la chaîne**.
- Le **verifier** est le contrôle qualité : il refuse l'automate avant son installation s'il ne peut pas prouver qu'il ne va pas casser le bâtiment.
- Les **maps** sont les panneaux d'affichage partagés entre l'atelier et la salle de contrôle ; le **ring buffer** est le tapis roulant qui remonte les événements.
- **BTF/CO-RE**, c'est le plan standardisé qui permet d'installer le même capteur sur des bâtiments de versions différentes.

Retiens le fil rouge du cours : **eBPF transforme le noyau en capteur programmable ; encore faut-il choisir le bon hook, filtrer au plus près de l'événement, prouver la détection et maîtriser le coût.**

---

## 0.1 Espace utilisateur, noyau et appels système

Tout part d'une frontière. Ton programme applicatif tourne en **espace utilisateur** : il ne peut ni lire la mémoire d'un autre processus, ni écrire sur un disque, ni ouvrir une socket sans passer par le noyau. Chaque fois qu'il veut quelque chose, il déclenche un **appel système** : `openat` pour ouvrir un fichier, `execve` pour remplacer son image par un exécutable, `connect` pour joindre un pair, `read`/`write` pour les échanges.

Le noyau, lui, voit **tout** : les processus, les fichiers, les sockets, les permissions, l'ordonnanceur, les modules de sécurité. C'est cette position privilégiée qui rend eBPF intéressant : un programme eBPF s'exécute **dans le noyau**, au moment exact où l'événement se produit, dans le contexte de l'opération. Il n'a pas besoin de deviner, ni de sonder un processus à distance.

> 💡 **Idée clé** : l'espace utilisateur **demande**, le noyau **décide et exécute**. eBPF se branche sur le moment où le noyau décide.

---

## 0.2 Programme eBPF, hook, verifier et JIT

Un programme eBPF n'est **pas un fichier exécutable lancé par le shell**, et ce n'est pas non plus un module noyau. C'est un **modèle d'exécution contraint** : des programmes 64 bits chargés dans le noyau, vérifiés avant exécution, éventuellement compilés à la volée, attachés à un point d'insertion et limités à des helpers et des types de programmes précis.

Quatre mots suffisent pour le modèle mental :

| Mot | Ce qu'il désigne | Ce qu'il n'est pas |
|---|---|---|
| **Hook** | Le point d'insertion où le programme s'exécute : tracepoint, kprobe, uprobe, LSM, cgroup, XDP, tc… | Un « syscall officiel » : un kprobe s'accroche à un symbole qui peut changer |
| **Programme eBPF** | Le code chargé, attaché, exécuté dans le contexte du hook | Un module noyau ou un binaire utilisateur |
| **Verifier** | Analyse statique du noyau qui rejette tout programme non sûr (bornes mémoire, boucles non bornées, pointeurs invalides) | Un garant de la justesse de ta règle ou de l'absence de coût |
| **JIT** | Compilation du bytecode eBPF en code machine natif exécuté dans le noyau | Un accélérateur magique : il ne réduit ni la fréquence du hook ni les copies vers l'espace utilisateur |

Le trajet complet est toujours le même : un **agent en espace utilisateur** (bpftrace, BCC, libbpf, Falco, Tetragon, `bpftool`) appelle `bpf(BPF_PROG_LOAD)`, le noyau **vérifie** le programme, le **JIT** le traduit en code natif, l'agent l'**attache** au hook choisi, les événements sont déposés dans les **maps** ou le **ring buffer**, et l'agent les **lit** puis les transforme en métriques, logs ou alertes. Quand l'agent s'arrête, ses descripteurs sont fermés et le programme est détaché — c'est pourquoi `bpftrace` nettoie automatiquement ses sondes à l'arrêt.

📐 **[Schéma : anatomie d'un programme eBPF, du chargement à l'événement](diagrams/anatomie-ebpf.svg)**

```mermaid
flowchart LR
    AG["Agent espace utilisateur<br/>bpftrace, Falco, libbpf"] -->|"bpf(BPF_PROG_LOAD)"| VER["Verifier<br/>bornes, boucles, helpers"]
    VER -- "rejet" --> ERR["Chargement refuse<br/>journal detaille"]
    VER -- "accepte" --> JIT["JIT<br/>bytecode vers code natif"]
    JIT --> HOOK["Attachement au hook<br/>tracepoint, kprobe, LSM"]
    HOOK --> EVT["Evenements et metriques<br/>dans le contexte du noyau"]
    EVT --> MAPS["Maps et ring buffer"]
    MAPS -->|"lecture et agregation"| AG
    AG -->|"detachement a l'arret"| HOOK
    style VER fill:#eef8f8,stroke:#0e7c86
    style HOOK fill:#eef8f8,stroke:#0e7c86
```

> ⚠️ **Piège** : « le verifier a accepté, donc mon programme est bon ». Non : le verifier garantit la **sûreté mémoire** du programme, pas que ta règle détecte la bonne chose, ni que le coût soit acceptable. Ces deux preuves se font par des tests positifs, des tests négatifs et une mesure de charge.

---

## 0.3 Maps et ring buffer : comment le noyau te parle

Les **maps** sont le seul état persistant d'un programme eBPF, et le canal de communication entre le noyau et l'espace utilisateur (ou entre programmes eBPF). Tu en croiseras cinq familles dans ce cours :

| Type | Rôle | Point d'attention |
|---|---|---|
| `ARRAY` | Tableau à index fixe | Taille fixe ; contention si partagé sur un chemin chaud |
| `HASH` / `LRU_HASH` | Table clé/valeur dynamique | Coût du hachage, dimensionnement ; le LRU peut perdre des entrées anciennes |
| `PERCPU_ARRAY` / `PERCPU_HASH` | Une copie par CPU | Élimine la contention en écriture ; l'agent doit agréger les CPU |
| `RINGBUF` | File d'événements partagée multi-producteurs (noyau 5.8+) | Taille en puissance de 2 ; perte d'événements si le consommateur est trop lent |
| `PERF_EVENT_ARRAY` | Buffer perf par CPU | Plus ancien, copies par CPU, réveils plus nombreux ; à remplacer par `RINGBUF` quand c'est possible |

La règle mentale est simple : **pour compter, une map ; pour raconter, un ring buffer**. Un compteur agrégé dans le noyau ne remonte qu'un résumé — c'est peu coûteux, mais tu perds l'événement individuel. Un événement par occurrence dans le ring buffer te donne le détail — mais chaque copie, chaque réveil et chaque traitement en espace utilisateur coûtent, et le buffer n'est pas infini.

Les maps disparaissent avec le dernier descripteur qui les référence, **sauf** si elles sont épinglées dans `bpffs` (`/sys/fs/bpf`). C'est ce qui permet à un programme de survivre à un redémarrage d'agent… et ce qui explique aussi les sondes orphelines à nettoyer.

---

## 0.4 BTF et CO-RE : le même capteur, plusieurs bâtiments

Un programme eBPF qui lit un champ d'une structure noyau (`task_struct->cred`, `sock->__sk_common.skc_daddr`) doit connaître l'**offset** de ce champ sur la machine cible. Sans BTF, il faut compiler contre les en-têtes exacts du noyau : cela casse à chaque version ou distribution.

- **BTF** (*BPF Type Format*) est une description compacte des types du noyau, exposée sous `/sys/kernel/btf/vmlinux` quand le noyau est compilé avec `CONFIG_DEBUG_INFO_BTF`. Ce n'est pas du debug DWARF complet.
- **CO-RE** (*Compile Once, Run Everywhere*) compile le programme avec des **relocations d'accès aux champs** ; au chargement, libbpf lit le BTF de la cible, résout les offsets réels et adapte le programme. Si un champ a disparu, le chargement échoue proprement avec un message du type « CO-RE relocation failed ».

> ⚠️ **Piège** : CO-RE adapte des **offsets de types**, pas la sémantique des hooks. Un kprobe sur une fonction supprimée ou inlinée échouera même avec CO-RE ; un programme qui compile sur 6.1 peut refuser de se charger sur 5.15.

Une installation de lab saine se vérifie en deux commandes : `uname -r` pour la version du noyau, et `test -r /sys/kernel/btf/vmlinux && echo "BTF OK" || echo "BTF absent"`. Pour ce cours, vise **idéalement un noyau 5.15 ou plus**, avec BTF activé ; les modules Falco et Tetragon supposent BTF pour leurs probes eBPF modernes.

---

## 0.5 Privilèges et capacités : qui a le droit de toucher au noyau

Charger un programme eBPF est une opération **privilégiée**, et le noyau a progressivement découpé ce privilège en capacités distinctes :

| Capacité / réglage | Portée |
|---|---|
| `CAP_BPF` | Chargement de programmes et création de maps (noyau 5.8+) |
| `CAP_PERFMON` | Accès aux événements perf et à certaines sondes ; souvent requis avec `CAP_BPF` |
| `CAP_NET_ADMIN` | Attachement tc, XDP et certaines opérations réseau |
| `CAP_SYS_ADMIN` | L'ancien régime fourre-tout, encore requis sur les vieux noyaux ou dans des cas résiduels |
| `unprivileged_bpf_disabled` | `0` = eBPF non privilégié autorisé, `1` = interdit, `2` = interdit jusqu'au reboot. La plupart des distributions récentes le mettent à `2` |
| `BPF token` (noyau 6.9+) | Délégation contrôlée du chargement dans un conteneur, via un démon privilégié |

Les bugs historiques du verifier (CVE-2020-8835, CVE-2021-3490) ont permis des élévations de privilèges locales **quand eBPF non privilégié était actif**. D'où la règle : désactive eBPF non privilégié, et traite tout conteneur capable de charger des programmes comme un **composant de confiance de l'hôte**.

> 🏦 **En production** : un conteneur privilégié qui charge des programmes eBPF peut observer ou modifier le comportement du noyau hôte. Ne l'expose jamais à un utilisateur non fiable.

---

## 0.6 eBPF face à auditd, strace et perf

Aucun outil historique n'est mauvais : ils répondent à d'autres questions. Le tableau ci-dessous t'aide à choisir.

| Approche | Ce qu'elle voit | Coût / limite | Usage typique |
|---|---|---|---|
| `auditd` | Appels système sélectionnés, authentification | Configuration rigide, volume de logs, pas d'agrégation fine dans le noyau | Conformité, audit d'accès |
| `strace` / `ptrace` | Tous les appels système d'un processus précis | Arrêt/reprise à chaque syscall, surcoût élevé, ciblage d'un PID | Débogage local |
| `perf` | Échantillonnage CPU, tracepoints, compteurs | Excellent pour le profilage, moins pour la détection comportementale et la décision | Profilage de performance |
| Module noyau dédié | Tout, avec accès complet | Développement dangereux, compatibilité ABI, chargement privilégié | Instrumentation lourde, spécifique |
| **eBPF** | Processus, fichiers, réseau, ordonnanceur, sécurité | Verifier, privilèges, stabilité des hooks, coût à mesurer | Observabilité, détection, filtrage, enforcement ciblé |

eBPF apporte quatre propriétés qui expliquent sa place dans une plateforme : le **filtrage et l'agrégation dans le noyau** (on ne remonte que l'utile), **un seul mécanisme pour plusieurs signaux** (exécution, fichiers, réseau, ordonnanceur, LSM), **l'absence d'arrêt du processus cible** (mais il peut ralentir son contexte, d'où la mesure), et la **capacité d'action** (refuser un paquet en XDP/tc, refuser une opération LSM, tuer un processus).

> 💡 **Idée clé** : eBPF ne remplace ni la gestion des identités, ni les journaux applicatifs, ni la politique réseau. Il les complète et fournit la **preuve d'exécution runtime**.

---

## 0.7 Ce qu'eBPF voit… et ce qu'il ne voit pas

C'est la section à relire avant chaque incident. **Ce qu'il voit** : les appels système, les chemins de fichiers, les lignes de commande, les adresses et ports des connexions, les changements d'état des sockets, les décisions de contrôle d'accès (LSM), la latence d'ordonnancement, le contenu des paquets au niveau XDP/tc. Avec le bon identifiant, il relie tout cela à un **PID, un cgroup, un conteneur, un pod**.

**Ce qu'il ne voit pas** : le **sens métier** d'une requête. Une connexion TLS chiffrée reste du trafic vers un port ; eBPF n'ouvre pas le contenu sans instrumentation adaptée. Un processus qui écrit un fichier ne dit pas *pourquoi*. Une valeur calculée en mémoire applicative ne laisse aucune trace tant qu'elle ne franchit pas un appel système. Enfin, eBPF n'est pas **limité au conteneur par magie** : hors filtrage cgroup/PID explicite, un kprobe voit **tout l'hôte**, y compris d'autres conteneurs et le plan de contrôle.

📐 **[Schéma : aide au diagnostic — quel signal pour quelle question](diagrams/aide-diagnostic-ebpf.svg)**

> ⚠️ **Piège** : « je n'ai pas vu d'événement, donc l'action n'a pas eu lieu ». Un programme peut utiliser `openat2` ou `open` selon sa libc, un hook peut être vide parce que la fonction est inlinée, un filtre peut porter sur le mauvais `comm`. Un test négatif ne vaut que si le test **positif** équivalent a été observé.

---

## 0.8 Limites à connaître et sécurité du lab

Avant de promettre monts et merveilles, garde ces six limites en tête : **pas de stabilité garantie des kprobes** (symbole renommé, `kallsyms` restreint, fonction inlinée) ; **perte d'événements** possible (ring buffer plein, CPU saturé, agent bloqué) ; **coût non nul** sur les chemins chauds ; **pas de persistance automatique** (un crash d'agent peut laisser des sondes orphelines) ; **périmètre global** par défaut ; **observabilité ≠ vérité applicative**.

Le cours charge des programmes dans le noyau, attache des sondes à chaud et, pour Tetragon, peut tuer des processus. Travaille donc dans une **VM jetable ou un cluster kind dédié**, jamais sur un poste partagé, un serveur de production ou une machine de trading. Un programme défectueux ou un verifier trop permissif reste du code noyau : un crash ou un blocage est possible.

Les cinq règles du lab :

1. **Privilèges** : utilise `sudo`/root uniquement dans la VM, et ne fais jamais tourner de conteneur privilégié exposé à un utilisateur non fiable.
2. **Portée** : suppose que tes sondes de traçage voient tout l'hôte tant que tu n'as pas filtré par cgroup ou PID.
3. **Données** : chemins, lignes de commande, adresses IP, noms d'utilisateurs et extraits de contenu sont des **données sensibles** : rétention courte, accès restreint, jamais dans Git.
4. **Coût et bruit** : mesure avant de généraliser ; ne pousse jamais une règle sans test de charge. Une sonde sur `openat`, `read`, `write` ou `sys_enter` peut dominer le CPU d'un serveur.
5. **Nettoyage** : ne supprime **jamais** un programme eBPF que tu n'as pas chargé. `bpftool prog list` peut afficher ceux de Cilium, kube-proxy, Falco ou Tetragon ; contente-toi de lister, arrête tes propres outils (`Ctrl-C`, `helm uninstall`, `kind delete cluster`) et vérifie que tes sondes ont disparu.

> 🛠️ **Commande** : avant le premier TP, vérifie ton socle avec `uname -r`, `test -r /sys/kernel/btf/vmlinux`, `cat /proc/sys/kernel/unprivileged_bpf_disabled` et `command -v bpftool bpftrace kubectl kind helm jq gcc`. Si BTF est absent, change de VM (Debian/Ubuntu récent, Fedora, ou noyau avec `CONFIG_DEBUG_INFO_BTF=y`).

**Repères matériels pour les TP** : noyau récent (idéalement 5.15 ou plus, BTF activé), accès root ou capacités adaptées, **8 Go de RAM**, **20 Go de disque libre**, et `kind`/`helm` pour les modules 3 et 4. Le parcours complet représente **32 à 40 heures**, TP compris, à raison d'environ un module par demi-journée.

---

## 🧠 Vérifie ta compréhension

1. Un programme eBPF est-il un module noyau ? Explique la différence en deux phrases.
2. Que garantit exactement le verifier, et que ne garantit-il pas ?
3. Pourquoi un JIT ne dispense-t-il pas de mesurer le coût d'une sonde ?
4. Quelle différence fondamentale sépare une map `ARRAY` d'un `RINGBUF` pour remonter de l'information ?
5. Que signifient BTF et CO-RE, et pourquoi CO-RE ne suffit-il pas à rendre un kprobe portable ?
6. Que fait un conteneur non privilégié qui tente de charger un programme eBPF sur un hôte avec `unprivileged_bpf_disabled=2` ?
7. Cite deux choses qu'eBPF ne voit pas, et explique pourquoi c'est important en incident.

<details><summary>Voir la réponse</summary>

1. Non : un module noyau est du code chargé avec des privilèges étendus et une ABI à maintenir, écrit dans le même espace d'exécution que le noyau. Un programme eBPF est un **modèle d'exécution contraint** : il est vérifié statiquement avant exécution, limité à des helpers et à des types de programmes, puis attaché à un hook.
2. Il garantit la **sûreté mémoire** et la terminaison du programme : bornes d'accès, boucles bornées, pointeurs valides, helpers autorisés, pas de fuite de pointeur noyau. Il ne garantit ni la justesse de ta règle de détection, ni l'absence de faux positifs, ni un coût acceptable sur un chemin chaud.
3. Parce que le JIT ne fait que traduire le bytecode en code natif : le hook s'exécute toujours à chaque occurrence, et chaque événement remonté implique une copie vers le ring buffer, un réveil et un traitement en espace utilisateur. Le coût dépend du hook, de sa fréquence et de ce que tu décides de remonter.
4. Une map `ARRAY` stocke un état consultable (compteurs, configuration) : l'agent lit un résumé, sans événement individuel. Le `RINGBUF` est une file d'événements partagée multi-producteurs où chaque événement est copié puis consommé via `mmap` ; il donne le détail, mais peut perdre des événements si le consommateur est trop lent.
5. BTF décrit les types du noyau cible sous `/sys/kernel/btf/vmlinux` ; CO-RE compile le programme avec des relocations d'accès aux champs que libbpf résout au chargement. CO-RE adapte les **offsets**, pas l'existence du hook, sa signature, les helpers disponibles ou la sémantique de la fonction : un kprobe sur une fonction supprimée ou inlinée échouera.
6. Le chargement échoue avec `EPERM` (ou une erreur de permission selon le chemin) et le programme ne s'attache pas. La valeur `2` signifie que le réglage est verrouillé jusqu'au reboot : seuls les processus disposant des capacités requises (`CAP_BPF`, etc.) peuvent charger. C'est le comportement attendu d'un hôte durci.
7. Par exemple le **sens métier** d'une requête et le **contenu chiffré** d'un flux TLS, ou une valeur calculée en mémoire applicative qui ne franchit aucun appel système. En incident, cela signifie qu'un événement eBPF est une trace d'**action technique**, pas une preuve d'intention : il faut corréler avec les journaux applicatifs, l'identité et le contexte Kubernetes.

</details>

---

## ✅ Synthèse

- eBPF = programmes 64 bits **chargés dans le noyau**, vérifiés, JIT-compilés, attachés à un hook ; ce n'est ni un langage ni un module noyau.
- Le trajet est toujours : **agent → chargement → verifier → JIT → hook → événements → maps/ring buffer → agent** ; le détachement suit l'arrêt de l'agent.
- Le **verifier** garantit la sûreté mémoire (pile limitée à **512 octets**, boucles bornées depuis Linux **5.3**, complexité de l'ordre du million d'instructions) mais ni la justesse ni le coût.
- **Map = état/compteur**, **ring buffer = événements** ; les maps per-CPU suppriment la contention, le ring buffer peut perdre des événements.
- **BTF** (`/sys/kernel/btf/vmlinux`) + **CO-RE** adaptent les offsets de types au chargement ; ils ne garantissent pas la stabilité des hooks.
- Privilèges : `CAP_BPF` et souvent `CAP_PERFMON` ; `CAP_NET_ADMIN` pour XDP/tc ; `unprivileged_bpf_disabled` vaut souvent **2** sur les distributions récentes, et eBPF non privilégié a déjà permis des élévations de privilèges (CVE-2020-8835, CVE-2021-3490).
- Face à `auditd`/`strace`/`perf`, eBPF apporte le **filtrage noyau**, la **couverture multi-signaux** et l'**absence d'arrêt du processus cible** — au prix d'un coût à mesurer.
- eBPF voit les appels système, fichiers, réseau et décisions noyau ; il ne voit **ni le sens métier, ni le chiffré, ni l'état interne** d'un processus. Il n'est pas cloisonné au conteneur par défaut.
- Lab uniquement : VM jetable ou cluster kind dédié, **8 Go de RAM**, **20 Go de disque**, noyau idéalement **5.15+** avec BTF. Ne supprime jamais un programme que tu n'as pas chargé.

> **À retenir** : avant de demander « quelle règle écrire ? », demande « **quel hook, à quelle fréquence, et quelle preuve de coût ?** ». C'est la question qui structure tout le reste du cours.

---

> [Index](README.md) · [Module 1 →](02-module-1-fondations-ebpf.md)
