# Module 1 : Fondations eBPF pour la sécurité et l'observabilité

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir**
> eBPF installe des capteurs vérifiés dans le noyau, mais le coût dépend du hook, de la fréquence et du volume transporté. Choisissez le hook le plus stable qui répond à la question, filtrez et agrégez au plus près de l'événement, testez le chargement sur le noyau cible, surveillez les pertes et ne touchez jamais aux programmes que vous n'avez pas chargés.

## 3. La construction mentale

![Anatomie d'un programme eBPF et de ses maps](assets/diagrams/anatomie-ebpf.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **1.1 Ce que eBPF apporte, et ce qu'il ne promet pas**
- **1.2 Anatomie d'une instrumentation : agent, maps et cycle de vie**
- **1.3 BTF, CO-RE et le verifier : porter sans casser**
- **1.4 Premiers réflexes, mesure et pièges de laboratoire**

## 4. Le mécanisme réel

<!-- CONCEPT:ebpf -->

### 1.1 Ce que eBPF apporte, et ce qu'il ne promet pas

eBPF, pour *extended Berkeley Packet Filter*, désigne un modèle d'exécution du noyau Linux : de petits programmes 64 bits, écrits dans un sous-ensemble de C ou dans un langage de plus haut niveau, sont chargés à chaud, contrôlés par un analyseur statique appelé **verifier**, puis exécutés à des points d'ancrage précis. Le noyau peut aussi les traduire en code machine grâce au **JIT** (*Just-In-Time*) pour réduire le coût d'exécution. Un programme eBPF n'est ni un langage, ni un module noyau classique : c'est du code contraint, sans accès arbitraire à la mémoire, avec une pile limitée et un ensemble de fonctions autorisées appelées **helpers**.

Le point d'ancrage s'appelle un **hook**. Selon le hook, le programme voit un appel système, une fonction du noyau, une fonction d'un binaire utilisateur, une décision de sécurité, un paquet réseau ou l'activité d'un cgroup. Cette position est la vraie force du modèle : le traitement se fait au moment et à l'endroit où l'événement se produit, souvent avant que l'information ne traverse toute la pile logicielle. Un programme peut compter, filtrer, agréger, décider ou remonter seulement ce qui compte, au lieu de copier tous les appels système vers l'espace utilisateur.

L'analogie utile est celle d'une usine dont le noyau serait le bâtiment central. Les outils qui arrêtent chaque ouvrier à la porte pour l'interroger, comme `strace` ou `ptrace`, sont précis mais coûteux : chaque arrêt interrompt le flux. eBPF installe plutôt des capteurs et des automates dans les murs, près des portes, des badges et des téléphones. L'automate applique une règle localement, incrémente un compteur ou déclenche une alarme, sans suspendre la chaîne de production. Le verifier joue le rôle du contrôle qualité qui refuse l'automate dangereux avant son installation ; les maps sont les panneaux d'affichage partagés entre l'atelier et la salle de contrôle ; BTF et CO-RE sont le plan normalisé qui permet d'installer le même capteur sur des bâtiments de générations différentes.

Prenons un exemple chiffré. Une sonde sur `openat` dans un service qui réalise 50 000 ouvertures par seconde s'exécute 50 000 fois par seconde. Si le programme et son hook coûtent 1 microseconde par occurrence, cela représente 50 millisecondes de CPU par seconde, soit 5 % d'un cœur, avant même tout transport d'événement. Le même programme sur `execve`, déclenché quelques fois par minute, coûte presque rien. Le mécanisme est identique, pourtant l'impact opérationnel n'a rien de comparable : la fréquence transforme un coût unitaire faible en charge mesurable. C'est pourquoi le choix du hook et le filtrage au plus près de l'événement précèdent toute considération de langage ou de bibliothèque.

### 1.2 Anatomie d'une instrumentation : agent, maps et cycle de vie

Un programme eBPF n'est pas lancé par le shell comme un binaire ordinaire. Un **agent en espace utilisateur**, `bpftool`, `bpftrace`, BCC, une bibliothèque libbpf, Falco ou Tetragon, prépare le programme, crée les structures partagées, demande au noyau de le charger, récupère un descripteur ou un lien, l'attache au hook choisi, puis consomme les résultats. Le noyau vérifie le programme avant de l'exécuter et peut le compiler à la volée. Quand l'agent s'arrête, ses descripteurs sont fermés et les sondes sont généralement détachées ; si un programme a été épinglé dans `bpffs` ou référencé par un autre composant, il peut survivre plus longtemps, d'où l'importance de savoir ce que l'on a chargé et de nettoyer uniquement ses propres outils.

Les **maps** sont la mémoire partagée entre le noyau et l'espace utilisateur, et entre programmes eBPF. Leur type détermine le coût et le comportement. Un tableau (`ARRAY`) offre un accès direct à index fixe, pratique pour des compteurs simples, mais une entrée partagée peut devenir un point de contention sur un chemin chaud. Une table de hachage (`HASH`) accepte des clés dynamiques, avec un coût de calcul et un dimensionnement à prévoir. Les variantes **per-CPU** donnent une copie par cœur : l'écriture ne se dispute plus entre processeurs, mais l'agent doit agréger les valeurs à la lecture. Une table **LRU** évince les entrées les moins récemment utilisées, utile pour suivre des flux ou des sockets, au prix de la perte silencieuse d'anciennes entrées. Un tableau associatif de programmes (`PROG_ARRAY`) permet des tail calls pour chaîner des traitements, avec une profondeur limitée.

Le **ring buffer** (`BPF_MAP_TYPE_RINGBUF`, noyau 5.8 ou plus) est la file circulaire partagée qui transporte des événements du noyau vers l'agent. Contrairement aux anciens buffers perf par cœur, il évite une copie par processeur et ordonne la consommation, mais il reste fini. Si le producteur écrit plus vite que l'agent ne lit, les événements en trop sont abandonnés. Ce point revient dans tous les modules : une alerte absente peut signifier « rien ne s'est passé » ou « le buffer était plein ». Sans compteur de pertes et sans surveillance de la santé de l'agent, l'absence de preuve n'est pas une preuve d'absence.

Les **tracepoints** sont des points de trace déclarés par le noyau, avec un format exposé dans tracefs : ils sont stables et peu coûteux, mais ne montrent que les champs prévus par leur interface. Un **kprobe** s'attache dynamiquement à l'entrée d'une fonction noyau, un **kretprobe** à son retour : plus flexible, il dépend d'un nom de symbole et d'une signature qui peuvent changer entre versions ou architectures, et son coût est généralement supérieur. Un **uprobe** vise une fonction d'espace utilisateur dans un binaire ou une bibliothèque ; il faut le bon binaire, le bon symbole ou offset, et les runtimes à compilation juste-à-temps compliquent l'exercice. Un **LSM** (*Linux Security Module*) s'attache aux hooks de contrôle d'accès du noyau et permet de refuser une opération, à condition que le noyau et la configuration l'autorisent. **XDP** et **tc** traitent les paquets très tôt dans le datapath ; **cgroup** attache des programmes à un groupe de processus, ce qui donne une portée naturelle par conteneur ou service pour certains hooks.

Le choix du hook suit une règle simple : commencer par le point le plus déclaratif et stable qui répond à la question. Pour l'exécution d'un processus, un tracepoint de type `sched_process_exec` est souvent suffisant ; pour une ouverture de fichier sensible, un tracepoint `openat` filtré par chemin ou un hook LSM est préférable à une sonde universelle sur la lecture ; pour une connexion sortante, un tracepoint ou kprobe ciblé sur la connexion TCP, ou le datapath de Cilium, donne le contexte ; pour un refus, il faut un hook capable d'appliquer une décision, comme LSM, XDP/tc ou une action de type override. Un mauvais choix ne se voit pas toujours au chargement : il se manifeste par du bruit, des événements manquants ou une latence qui dérive.

### 1.3 BTF, CO-RE et le verifier : porter sans casser

Lire un champ dans une structure du noyau, par exemple l'identité d'une tâche ou l'adresse d'une socket, suppose de connaître l'offset de ce champ sur la machine cible. Sans mécanisme de portabilité, il faudrait compiler le programme contre les en-têtes exacts du noyau de chaque serveur, ce qui casse dès qu'une distribution, une version ou une option de compilation change. Le **BTF** (*BPF Type Format*) est une description compacte des types du noyau, exposée sous `/sys/kernel/btf/vmlinux` quand le noyau est compilé avec `CONFIG_DEBUG_INFO_BTF`. Il ne contient pas tout le débogage DWARF et ne remplace pas les symboles utilisateur, mais il fournit au chargeur la carte des types nécessaire.

**CO-RE**, pour *Compile Once, Run Everywhere*, s'appuie sur ce BTF. Le programme est compilé avec des relocations d'accès aux champs ; au chargement sur la machine cible, libbpf lit le BTF local, résout les offsets réels et adapte le programme. Un même binaire peut ainsi fonctionner sur plusieurs noyaux sans être recompilé. L'analogie est celle d'un plan de bâtiment standardisé : au lieu de livrer une cloison aux dimensions figées, on livre un plan qui indique « le mur porteur », et l'installateur local traduit cette indication en coordonnées réelles.

La portabilité a néanmoins des limites précises. CO-RE adapte les offsets de types présents dans le BTF ; il ne rend pas stable une fonction noyau privée, ne garantit pas qu'un champ existe encore, ne compense pas la disparition d'un hook et ne change pas les helpers autorisés pour un type de programme. Un programme qui se charge sur un noyau 6.1 peut échouer sur un 5.15 si un champ ou un symbole manque. Le message d'erreur est souvent explicite, par exemple un échec de relocation CO-RE, mais il arrive au chargement, pas à la compilation. D'où la règle : tester le chargement sur le noyau réel de chaque flotte ou dans une CI qui couvre les versions cibles, et préférer les tracepoints, les hooks fentry/fexit et les hooks LSM aux kprobes de fonctions internes quand la stabilité compte.

Le **verifier** est l'analyseur statique qui s'exécute au chargement. Il explore tous les chemins possibles du programme et vérifie les bornes mémoire, la provenance des pointeurs, la taille de la pile, les boucles, les appels autorisés et la complexité globale. La pile est limitée à 512 octets par programme, ce qui oblige à placer les grosses structures dans des maps ou à lire les champs un par un. Les boucles sont acceptées depuis le noyau 5.3 si le verifier peut en prouver la borne. Les flottants ne font pas partie du modèle classique, et la plupart des types de programmes ne peuvent ni dormir ni attendre de manière bloquante. Un programme trop ramifié ou trop volumineux est rejeté avec un journal détaillé qu'il faut savoir lire.

Les privilèges se répartissent aujourd'hui pour partie : `CAP_BPF` autorise le chargement et la création de maps sur les noyaux récents, `CAP_PERFMON` couvre les événements de performance et certaines sondes, `CAP_NET_ADMIN` reste nécessaire pour les hooks réseau, et `CAP_SYS_ADMIN` demeure le régime historique sur les vieux noyaux. Le réglage `/proc/sys/kernel/unprivileged_bpf_disabled` contrôle l'accès non privilégié ; une valeur `2` interdit définitivement eBPF aux utilisateurs non privilégiés jusqu'au redémarrage, ce que la plupart des distributions récentes appliquent. Les jetons BPF apparus récemment permettent une délégation contrôlée, mais ne dispensent pas d'une politique de privilèges explicite.

### 1.4 Premiers réflexes, mesure et pièges de laboratoire

Le premier réflexe d'un ingénieur qui découvre eBPF est souvent de brancher une sonde sur l'appel système le plus général possible « pour tout voir ». C'est le meilleur moyen d'obtenir un terminal saturé, un CPU qui grimpe et une conclusion erronée selon laquelle eBPF serait intrinsèquement lourd. Le coût dominant est presque toujours le volume d'événements et leur mise en forme, pas le programme noyau lui-même. Une sonde qui produit 20 000 événements par seconde vers un agent qui sérialise du JSON et écrit sur disque coûte bien plus cher dans l'espace utilisateur que dans le noyau. Le remède est méthodique : commencer par un compteur ou un histogramme, filtrer par processus ou par cgroup dans le programme, vérifier la sortie attendue, puis élargir progressivement.

Le deuxième réflexe consiste à vouloir tout mesurer en une fois. Une démarche saine sépare le coût du hook, celui du programme, celui du transport et celui de l'agent. Pour mesurer l'impact d'une sonde, on exécute une charge de référence reproductible (par exemple 200 000 ouvertures de fichier ou une boucle de requêtes locales) plusieurs fois sans instrumentation, puis avec instrumentation, en comparant la médiane et le p99, pas seulement la moyenne. On vérifie aussi le nombre d'événements produits et les compteurs de pertes. Une variation de moyenne imperceptible peut cacher une dégradation marquée de la queue de latence, et sur un moteur de trading c'est la queue qui coûte en slippage.

Le troisième réflexe concerne le nettoyage. Un laboratoire doit rester propre : on arrête ses propres outils, on supprime ses propres politiques et on vérifie que ses sondes ont disparu. Supprimer un programme inconnu vu dans `bpftool prog list` est dangereux : il peut porter une politique réseau, le load-balancer de services ou un capteur de sécurité partagé. La bonne pratique est de nommer clairement ses objets, de documenter la commande qui les crée et celle qui les retire, et de vérifier l'état après le retrait. En production, ce réflexe devient une exigence de changement : une politique ou une sonde oubliée est une dette de sécurité et une source de coût invisible.

## 5. L'application

**Objectifs du chapitre**

- vérifier que le noyau expose BTF, inventorier les programmes et maps, tracer `execve` et `openat` avec `bpftrace`, mesurer le coût d'une sonde sur un appel système fréquent, prouver un cas négatif et nettoyer.

**Mise en pratique guidée**

- **1.7 TP 1 : BTF, bpftool, bpftrace, mesure de coût et nettoyage** — vérifier que le noyau expose BTF, inventorier les programmes et maps, tracer `execve` et `openat` avec `bpftrace`, mesurer le coût d'une sonde sur un appel système fréquent, prouver un cas négatif et nettoyer.
  - Étapes : Étape 1 : Vérifier BTF et les outils · Étape 2 : Lire le BTF et inventorier · Étape 3 : Tracer `execve` avec `bpftrace` · Étape 4 : Tracer `openat` et filtrer côté noyau

## 6. La vérification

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
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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

## 1.7 TP 1 : BTF, bpftool, bpftrace, mesure de coût et nettoyage

**Objectif** : vérifier que le noyau expose BTF, inventorier les programmes et maps, tracer `execve` et `openat` avec `bpftrace`, mesurer le coût d'une sonde sur un appel système fréquent, prouver un cas négatif et nettoyer.

**Prérequis** : VM de laboratoire avec noyau ≥ 5.8, BTF, `sudo`/root, `bpftool`, `bpftrace` et `gcc`. Installez par exemple `bpftool` (`linux-tools-$(uname -r)` ou paquet `bpftool`) et `bpftrace` selon votre distribution. Vérifiez les versions : les options et la syntaxe des sondes évoluent.

### Étape 1 : Vérifier BTF et les outils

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

### Étape 2 : Lire le BTF et inventorier

```bash
sudo bpftool btf dump file /sys/kernel/btf/vmlinux format c | head -20
sudo bpftool prog list | head -20
sudo bpftool map list | head -20
```

Sortie attendue : des définitions de types C (`typedef`, `struct`) pour la première commande, puis des lignes `id`, `type`, `name`, `tag` et `load_time` pour les programmes, et `id`, `name`, `type`, `key_size`, `value_size`, `max_entries` pour les maps. Piège : les programmes affichés ne sont pas tous à vous ; ne les détachez pas. `bpftool prog list` est en lecture seule.

### Étape 3 : Tracer `execve` avec `bpftrace`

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

### Étape 4 : Tracer `openat` et filtrer côté noyau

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

### Étape 5 : Mesurer le coût d'une sonde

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

### Étape 6 : Preuve négative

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

### Étape 7 : Nettoyage et critères de réussite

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
<!-- DETAIL:FIN -->
