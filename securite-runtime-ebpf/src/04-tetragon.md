# Module 4 : Tetragon : traçage, politiques et enforcement

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir**
> Tetragon déclare des politiques dans Kubernetes mais les exécute dans le noyau. `Post` observe, `Sigkill` et `Signal` tuent ou signalent sans annuler ce qui a commencé, `Override` remplace un retour seulement sur les hooks compatibles. Commencez toujours par observer, ciblez étroitement, testez les cas positif, négatif et voisin, et préparez la désactivation avant d'activer.

## 3. La construction mentale

![Cycle Tetragon : observer, filtrer, agir](assets/diagrams/cycle-tetragon.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **4.1 Architecture : des politiques Kubernetes exécutées près du hook**
- **4.2 Écrire une TracingPolicy : hooks, arguments, sélecteurs**
- **4.3 Actions : observer, tuer, signaler, remplacer**
- **4.4 Kubernetes, coût, limites et complémentarité avec Falco**

## 4. Le mécanisme réel

### 4.1 Architecture : des politiques Kubernetes exécutées près du hook

Tetragon est un agent eBPF de l'écosystème Cilium dédié à l'observabilité et à l'enforcement runtime. Contrairement à Falco, dont la logique de règles s'évalue surtout en espace utilisateur, Tetragon déclare ses contrôles dans des objets Kubernetes appelés `TracingPolicy`, et une partie de la décision s'exécute dans le noyau au moment du hook. L'agent tourne en DaemonSet privilégié, charge les programmes correspondant aux politiques, collecte les événements enrichis et les expose via gRPC, journaux et métriques. Il peut aussi appliquer des actions comme tuer un processus, envoyer un signal ou remplacer une valeur de retour. Cette capacité d'action est sa différence majeure avec un détecteur passif, et son principal risque opérationnel.

Les politiques sont des objets `cilium.io/v1alpha1`. Une `TracingPolicy` est généralement cluster-scoped ; une `TracingPolicyNamespaced` limite son application aux workloads d'un namespace donné, sans descente automatique jusqu'à un pod précis sans sélecteur adapté. L'agent surveille ces objets, réconcilie leur état, compile ou charge les programmes et les détache quand la politique disparaît. Comme la politique est un objet Kubernetes, elle est versionnable, soumise au RBAC et intégrable dans un dépôt GitOps. Mais la portée réelle dépend du sélecteur et du hook : une politique globale peut voir tous les processus de l'hôte, y compris ceux de `kube-system` ou hors Kubernetes. La bonne pratique consiste à traiter chaque politique comme un changement à haut risque, revu et déployé par étapes.

Les hooks disponibles couvrent les kprobes et kretprobes sur des fonctions noyau, les tracepoints, les hooks LSM, les uprobes sur des fonctions utilisateur et d'autres points selon les versions. Les hooks LSM sont particulièrement intéressants pour l'enforcement : ils se situent au point de décision de sécurité et peuvent refuser une opération, à condition que le noyau soit compilé avec le support BPF LSM et que le paramètre de démarrage active `bpf` dans la liste des modules de sécurité. Tous les hooks ne se prêtent pas au remplacement de retour, et la sémantique de retour varie selon le hook. Un kprobe sur une fonction chaude coûte plus cher qu'un hook ciblé, et un nom de symbole peut changer entre versions ou architectures.

L'analogie est celle d'un poste de contrôle avec des serrures installées à l'intérieur des portes. Chaque politique affiche une consigne : prévenir si un binaire précis est exécuté, tuer le processus si un fichier sensible est lu, renvoyer une erreur si un shell tente de créer un dossier. Le gardien n'est plus seulement témoin : il peut fermer la porte au moment de l'ouverture. Mais la consigne s'exécute dans le noyau de chaque nœud, et une erreur de ciblage ne produit pas seulement un faux positif : elle peut tuer un processus de production, interrompre un job de règlement ou perturber un moteur de marché. La discipline attendue est donc celle du changement en production : observation d'abord, ciblage étroit, test sur noyau et runtime identiques, plan de retour arrière.

Les événements sont structurés et enrichis. On distingue les événements de cycle de vie comme `process_exec` et `process_exit`, et les événements de politique comme `process_kprobe`, `process_lsm` ou `process_tracepoint`. Un événement de politique n'est pas une alerte : il faut lire la fonction visée, les arguments, l'action et le contexte pour l'interpréter. L'enrichissement associe le PID, le binaire, les arguments, le parent, un identifiant d'exécution, le conteneur, et si disponibles le pod, le namespace et les labels. Le conteneur `export-stdout` écrit les événements en JSON pour la collecte ; la CLI `tetra` lit le flux du démon local mais n'est pas une base de données historique. Pour investiguer, il faut donc un pipeline de collecte et de stockage, pas seulement une commande interactive.

### 4.2 Écrire une TracingPolicy : hooks, arguments, sélecteurs

Une politique déclare un ou plusieurs hooks, les arguments à extraire, puis des sélecteurs qui filtrent et des actions à appliquer. Pour un kprobe, on indique le nom de la fonction et, si l'appel système est visé, une option qui laisse Tetragon gérer la convention d'appel de l'architecture. On déclare ensuite les arguments par index et par type : chaîne, entier, descripteur de fichier, socket, structure de chemin ou autre type supporté. Un mauvais index ou un mauvais type peut donner un filtre qui ne correspond jamais ou un échec de chargement. Il faut donc vérifier la signature réelle sur le noyau cible et commencer par observer sans filtre trop astucieux.

Les **sélecteurs** combinent plusieurs filtres. La règle logique est importante : plusieurs sélecteurs attachés à un même hook sont évalués comme un OR court-circuité, tandis que les filtres à l'intérieur d'un même sélecteur sont des AND. Un sélecteur sans aucun filtre correspond à tout. Les filtres disponibles couvrent les arguments (`matchArgs`), le binaire appelant (`matchBinaries`), le parent (`matchParentBinaries`), les PID (`matchPIDs`), les namespaces Linux (`matchNamespaces`), les capacités (`matchCapabilities`) et les workloads Kubernetes (`matchWorkloads`). Des sélecteurs de plus haut niveau, comme `podSelector`, `hostSelector` ou `containerSelector`, limitent toute la politique à un ensemble de cibles. Les opérateurs d'argument incluent l'égalité, la différence, le préfixe, le suffixe, le masque et le type de fichier.

Un exemple de politique d'observation cible l'exécution d'un binaire de test par un chemin précis. On attache un kprobe à l'appel système d'exécution, on extrait l'argument chaîne, on filtre les arguments égaux à ce chemin, et on applique l'action `Post` pour émettre un événement sans modifier l'opération. Sans sélecteur, le hook correspondrait à toutes les exécutions de processus, ce qui produirait un volume considérable et un coût inutile. Le filtre s'applique dans le noyau, donc il réduit le transport et le bruit, mais il ne supprime pas le coût du hook lui-même : le programme s'exécute à chaque appel avant de décider. C'est une distinction essentielle pour dimensionner et pour mesurer.

Pour un contrôle de fichier ou de réseau, on adapte le hook et les arguments. Un hook LSM sur la vérification d'exécution peut recevoir une structure de binaire et permettre de refuser l'exécution selon un suffixe de chemin. Un kprobe sur une fonction de connexion peut observer une socket et une adresse de destination. Un filtre sur les capacités permet de repérer un processus qui acquiert un privilège élevé. Un filtre sur les namespaces repère un accès depuis le namespace hôte. Le choix du hook détermine ce qui est visible et ce qui est modifiable : observer une fonction ne donne pas forcément le droit de refuser l'opération, et un hook LSM ne remplace pas un kprobe pour inspecter un argument interne.

Les pièges de rédaction sont proches de ceux de Falco, avec une conséquence plus grave. Un sélecteur trop large sur une politique d'enforcement peut correspondre à des processus de plateforme ou à d'autres namespaces. Un filtre qui repose sur un nom de processus peut être contourné en renommant le binaire ; un filtre sur un chemin ou un préfixe est plus robuste, mais reste sensible aux liens durs et aux montages. Un test avec un pod jetable et un chemin unique, comme un binaire temporaire dédié, permet de vérifier le comportement sans risque. Une politique doit être relue comme du code : nom explicite, commentaire ou documentation de l'intention, propriétaire, portée, tests associés et procédure de suppression.

### 4.3 Actions : observer, tuer, signaler, remplacer

Les actions déterminent l'effet d'une politique. `Post` émet un événement au collecteur sans modifier l'opération : c'est le mode d'observation, celui par lequel toute politique devrait commencer. `NoPost` n'émet pas d'événement, ce qui peut servir à un filtre d'exclusion ou à une combinaison d'actions, mais ne bloque rien. `Sigkill` envoie un signal fatal au processus courant de manière synchrone ; `Signal` envoie un signal choisi, par exemple 15 pour une terminaison polie ou 9 pour un arrêt forcé. `Override` remplace la valeur de retour de la fonction ou du hook, avec un paramètre d'erreur, et permet de refuser une opération lorsque le hook et le noyau le supportent.

Ces actions n'ont pas les mêmes garanties. `Post` n'arrête rien et coûte le transport des événements. `Sigkill` termine le processus, mais n'annule pas nécessairement ce qui a déjà commencé : une écriture peut avoir écrit une partie des octets, un appel réseau peut avoir envoyé le paquet, une opération peut avoir modifié un état avant que le processus ne soit tué. Pour empêcher une opération, il faut viser un hook qui décide avant l'effet, comme un hook LSM ou un hook compatible avec le remplacement d'erreur. `Signal` avec 15 laisse une chance d'arrêt propre, mais peut être intercepté ou ignoré ; avec 9, il devient radical. `Override` est chirurgical mais dépend de la fonction et de la configuration du noyau ; sur un hook de sécurité, la valeur de retour doit respecter la sémantique du hook, sinon le refus peut ne pas se produire ou produire un effet de bord.

Le triptyque de validation est le même que pour Falco, avec une exigence supplémentaire sur l'effet. On vérifie d'abord en `Post` que la politique voit le bon événement, avec les bons arguments et le bon pod. On vérifie ensuite le cas positif d'enforcement sur un processus de test : le processus est bien tué ou l'opération bien refusée. On vérifie le cas négatif : un processus voisin légitime n'est pas affecté. On vérifie enfin un test de non-régression sur une charge ou un processus représentatif de la production, et l'on mesure le coût et les pertes. Un enforcement activé sans preuve de désactivation est une bombe à retardement : la procédure de retour en arrière doit être connue, testée et chronométrée.

L'ordre recommandé est donc progressif. On commence par une politique d'observation limitée à un namespace ou à un pod canari, on collecte le volume et les faux positifs, on ajuste les sélecteurs, puis on active une action sur un périmètre étroit. On garde une trace de l'action, soit par un événement exporté, soit par une politique d'observation complémentaire. On documente la portée : cluster ou namespace, binaires concernés, chemins, parents, exclusions. On prévoit un plan de désactivation immédiat et un retour en mode observation. Cette lenteur apparente est en réalité le prix de la vitesse : un contrôle qui tue le mauvais processus au mauvais moment coûte plus cher en incident qu'un contrôle qui a attendu une heure de validation.

### 4.4 Kubernetes, coût, limites et complémentarité avec Falco

La conscience Kubernetes de Tetragon repose sur le cgroup et le runtime conteneur. Elle permet de rattacher un événement à un pod, un namespace, un conteneur et des labels, et de limiter une politique par sélecteur de pod ou de workload. C'est ce qui transforme « PID 4821 a lu un fichier » en « le processus `curl` du pod `payments-api` dans le namespace `prod` a tenté de lire un fichier sensible ». Les limites doivent être connues : un processus de l'hôte n'a pas de pod, un pod recréé change d'identité, les labels reflètent l'état au moment de l'événement, et une politique globale voit aussi les processus système. Les métadonnées dépendent du runtime et de la visibilité cgroup ; un événement sans pod n'est pas nécessairement un bug, c'est parfois un processus hors Kubernetes.

Le coût suit la même logique que partout : chaque hook s'exécute à chaque occurrence, même si le sélecteur rejette ensuite. Le filtrage noyau réduit le transport, pas le coût du hook. À titre d'ordre de grandeur, une politique sur une fonction exécutée 20 000 fois par seconde et coûtant 1 microseconde ajoute 20 millisecondes de CPU par seconde, soit 2 % d'un cœur. Les événements de cycle de vie de processus sont nombreux sur un cluster actif ; il faut les exporter et les filtrer sans les conserver indéfiniment. Les politiques multiples sur le même hook multiplient programmes et événements. Le ring buffer est fini, et `Sigkill`/`Signal` s'exécutent dans le noyau mais l'agent doit rester disponible pour charger les politiques et exporter les événements : une action activée ne garantit pas la piste d'audit si les journaux sont perdus. Il faut donc surveiller le volume, les pertes, le CPU de l'agent et le nombre de programmes chargés.

Falco et Tetragon ne sont pas concurrents mais complémentaires. Falco apporte un ruleset large prêt à l'emploi, des macros et des exceptions lisibles, et une intégration SIEM mature ; il excelle comme filet de détection comportementale. Tetragon apporte des politiques déclaratives, des hooks précis, une conscience Kubernetes native et des actions dans le noyau ; il excelle pour les contrôles ciblés à forte valeur et l'enforcement gradué. Utiliser les deux sur le même hook sans coordination cumule les coûts et les événements ; il faut arbitrer les sources, éviter les doublons et mesurer. Pour chaque contrôle, exiger un test positif, un test négatif, un test de non-régression et une procédure de désactivation testée.

Le TP du module résume la démarche : installer Tetragon sur un cluster de laboratoire, observer des exécutions, des accès fichiers et des connexions avec des politiques en `Post`, puis appliquer un `Sigkill` ou un `Override` sur un processus de test, prouver le cas positif et le cas négatif, vérifier le nettoyage. L'intérêt du TP n'est pas d'accumuler des politiques, mais de vivre le cycle complet : écrire, observer, mesurer, cibler, agir, prouver, revenir en arrière. C'est ce cycle qui distingue un contrôle de sécurité maîtrisé d'une collection de règles dangereuses.

## 5. L'application

**Objectifs du chapitre**

- installer Tetragon sur kind, observer des événements `exec`, fichier et réseau via des `TracingPolicy`, appliquer un enforcement `Sigkill` sur un processus de test, prouver les cas positifs/négatifs et nettoyer.

**Mise en pratique guidée**

- **4.5 TP 4 : Politiques exec, fichier, réseau et enforcement sur un processus de test** — installer Tetragon sur kind, observer des événements `exec`, fichier et réseau via des `TracingPolicy`, appliquer un enforcement `Sigkill` sur un processus de test, prouver les cas positifs/négatifs et nettoyer.
  - Étapes : Étape 1 : Cluster et installation de Tetragon · Étape 2 : Observer les exécutions de processus · Étape 3 : Observer les accès fichier · Étape 4 : Observer les connexions réseau

## 6. La vérification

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
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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

| Action | Effet | Champ / paramètre | Ce qu'elle garantit, et ce qu'elle ne garantit pas |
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

## 4.5 TP 4 : Politiques exec, fichier, réseau et enforcement sur un processus de test

**Objectif** : installer Tetragon sur kind, observer des événements `exec`, fichier et réseau via des `TracingPolicy`, appliquer un enforcement `Sigkill` sur un processus de test, prouver les cas positifs/négatifs et nettoyer.

**Prérequis** : `kind`, `kubectl`, `helm`, Docker/Podman, hôte Linux avec BTF et noyau ≥ 5.3 (idéalement ≥ 5.15), 4 Go de RAM. Le pod de test utilise `debian:12-slim` (bash, `cat`, `sleep`). Si `bash` manque dans votre image, remplacez l'étape réseau par `wget`/`curl` ou testez depuis l'hôte en le notant.

### Étape 1 : Cluster et installation de Tetragon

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

### Étape 2 : Observer les exécutions de processus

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

### Étape 3 : Observer les accès fichier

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

### Étape 4 : Observer les connexions réseau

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

### Étape 5 : Enforcement sur le processus de test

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

### Étape 6 : Nettoyage et critères de réussite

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
<!-- DETAIL:FIN -->
