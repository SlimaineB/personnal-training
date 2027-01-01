# Module 6 : Monitoring, logging et sécurité runtime

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir**
>
> Le module 6 complète la prévention par la preuve. L'audit de l'apiserver dit qui a fait quoi via l'API, avec un niveau choisi et des règles ordonnées ; Falco voit le comportement réel mais ne bloque pas par défaut ; l'investigation préserve d'abord les preuves et isole sans supprimer ; la réponse à incident révoque les identités, reconstruit depuis une source saine et corrige la cause. Un cluster sûr est un cluster qui sait aussi raconter et prouver ce qui lui est arrivé.

## 3. La construction mentale

![Carte du chapitre : Module 6 : Monitoring, logging et sécurité runtime](assets/parcours/06-monitoring-runtime.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **6.1 Journal d'audit de l'apiserver**
- **6.2 Falco : détecter le comportement réel**
- **6.3 Enquêter sans détruire les preuves : analyse comportementale**
- **6.4 Réponse à incident et immuabilité**

## 4. Le mécanisme réel

<!-- CONCEPT:ebpf -->

### 6.1 Journal d'audit de l'apiserver

Le journal d'audit Kubernetes enregistre les requêtes adressées à l'apiserver : qui (utilisateur, groupes, ServiceAccount), quoi (verbe, ressource, namespace, nom), quand, depuis quelle adresse (`sourceIPs`) et avec quel résultat (`responseStatus`). C'est un registre des visites au guichet, pas une caméra dans les couloirs : il ne voit ni l'intérieur des conteneurs, ni les commandes exécutées directement via le runtime, ni un accès SSH au nœud, ni une lecture directe d'etcd. Pour une vue complète, corrélez-le avec les journaux applicatifs, l'audit Linux (`auditd`), les journaux du runtime et les alertes de détection.

Le pipeline d'audit émet des événements à plusieurs étapes : `RequestReceived`, puis `ResponseStarted` et/ou `ResponseComplete` selon la politique. Chaque événement traverse les règles dans l'ordre ; la **première règle qui correspond** détermine le niveau et les champs enregistrés, puis le traitement s'arrête. L'ordre des règles est donc critique : une règle générale `level: Metadata` placée avant une règle spécifique `level: Request` pour les Secrets ou les Pods l'emportera et empêchera la règle spécifique de s'appliquer. Les niveaux se cumulent en détail : `None` ignore l'événement, `Metadata` enregistre l'identité et les métadonnées sans corps, `Request` ajoute le corps de la requête, `RequestResponse` ajoute le corps de la réponse.

`RequestResponse` est tentant pour l'investigation mais dangereux : sur les Secrets et les `serviceaccounts/token`, il écrirait les valeurs et les jetons en clair dans les journaux. Le journal d'audit est lui-même une source sensible à protéger : même en `Metadata`, les noms de Secrets et les identités qui les lisent y figurent. Pour `pods/exec`, le contenu de la session interactive passe par un flux SPDY ou websocket et peut ne pas être intégralement présent dans l'événement : ne comptez pas sur l'audit seul pour reconstituer une session. Configurez plutôt `Metadata` par défaut, `Request` pour les écritures sensibles hors Secrets, et jamais `RequestResponse` sur les objets porteurs de secrets.

Les événements sont envoyés vers un backend fichier (`--audit-log-path`) et/ou webhook (`--audit-webhook-config-file`). Le fichier doit être protégé contre la modification, tourné (rotation) et dimensionné : `--audit-log-maxage`, `--audit-log-maxbackup`, `--audit-log-maxsize`. Un disque plein peut empêcher l'apiserver de démarrer ou de fonctionner. Le tampon d'événements a une taille limitée : si le backend est lent ou indisponible, des événements peuvent être perdus ou des requêtes retardées selon la configuration (`--audit-webhook-batch-max-wait`, mode). Surveillez les erreurs de backend, la taille des fichiers et l'espace disque. Pour un cluster exposé, exportez les journaux hors du cluster vers un stockage en écriture seule, avec une horloge fiable, sinon un attaquant qui obtient un accès au nœud peut effacer ses traces.

Exemple de flags à connaître sur un manifeste statique d'apiserver :

```yaml
- --audit-policy-file=/etc/kubernetes/audit/policy.yaml
- --audit-log-path=/var/log/kubernetes/audit.log
- --audit-log-maxage=7
- --audit-log-maxsize=100
```

Vérifiez que le volume de la politique et le répertoire des journaux sont montés dans le Pod de l'apiserver ; sinon, le composant ne démarre pas ou écrit à un endroit inattendu. Après activation, testez avec une action connue (`kubectl get secrets`, `kubectl exec`, création d'un RoleBinding) et retrouvez-la dans le journal : identité, verbe, ressource, code de réponse. Un audit activé mais muet est pire qu'une absence d'audit, car il donne une fausse assurance. Enfin, définissez qui peut lire et supprimer les journaux d'audit : ce sont des données sensibles et des preuves potentielles.

### 6.2 Falco : détecter le comportement réel

Les contrôles statiques réduisent la surface, mais un conteneur légitime peut être compromis et agir avec ses droits. La **sécurité runtime** observe ce qui se passe réellement : processus lancés, appels système, connexions réseau, écritures de fichiers, montages, chargements de modules. **Falco** est l'outil de référence pour cette détection : un agent par nœud (DaemonSet) capture les événements du noyau via **eBPF** (programmes filtrés dans le noyau), un module noyau ou une sonde en espace utilisateur, puis un moteur de règles évalue chaque événement et émet une alerte avec ses champs (conteneur, Pod, namespace, commande, utilisateur).

Le pipeline comporte deux parties : le **driver** et les **règles**. Le driver est la partie la plus sensible au déploiement : `ebpf` ou `modern_ebpf` demande un noyau récent et des permissions adaptées ; `kmod` charge un module noyau ; `nodriver` n'observe rien et ne sert qu'à tester la syntaxe des règles. Vérifiez dans les logs du DaemonSet le driver réellement chargé et les erreurs de sonde : un Falco qui démarre sans driver ne détecte aucun comportement. Les règles combinent une condition sur les champs de l'événement et une sortie formatée, avec une priorité. Exemple simplifié pour un shell lancé dans un conteneur :

```yaml
- rule: Shell dans un conteneur
  condition: spawned_process and container and proc.name in (bash, sh, dash, zsh)
  output: "shell container=%container.name pod=%k8s.pod.name cmd=%proc.cmdline"
  priority: WARNING
```

Les règles par défaut couvrent de nombreux comportements suspects : shell dans un conteneur, écriture dans `/etc` ou `/bin`, connexion sortante inhabituelle, montage, élévation de privilèges, accès au socket Docker, lecture de `/etc/shadow`. Elles produisent aussi du bruit sur des workloads légitimes : un debugger, un agent de télémétrie, un conteneur qui lance un shell au démarrage, un script de sauvegarde qui écrit dans `/etc`. La méthode saine est de déployer en mode observation, mesurer le volume, créer des exceptions ciblées par namespace, image ou processus, puis élever les règles à fort signal en alertes. Une exception trop large (`k8s.ns.name=production`) annule la détection ; préférez une condition sur le binaire ou le chemin exact, avec une date de revue.

Falco **détecte et alerte**, il ne bloque pas par défaut. Pour bloquer, il faut une réponse automatisée (webhook vers un orchestrateur, Tetragon, isolation réseau, politique d'admission) ou un runtime qui refuse l'action. Ne confondez pas détection et prévention : une alerte non traitée n'a aucun effet préventif. Les alertes doivent être routées, dédupliquées et corrélées avec l'audit Kubernetes, les journaux applicatifs et les métriques de flux ; sinon, le bruit les rend inutiles. Testez régulièrement la chaîne de bout en bout : lancer un shell ou `curl` dans un Pod de test doit produire une alerte visible dans le backend, avec le bon Pod et le bon nœud. Un test qui ne déclenche rien signale un driver, une règle ou une sortie cassés.

Falco est lui-même un composant à surveiller. Vérifiez que le DaemonSet tourne sur tous les nœuds, que les règles et la configuration n'ont pas été modifiées ou désactivées, que le driver est chargé et que la sortie n'est pas saturée, tronquée ou supprimée. Un attaquant qui désactive Falco ou bouche son canal de sortie obtient le silence. Protégez la configuration par RBAC et audit, et comparez-la à une baseline connue.

### 6.3 Enquêter sans détruire les preuves : analyse comportementale

La détection d'une anomalie n'est pas une conclusion. Un shell dans un conteneur peut être un débogage légitime ; une écriture dans `/tmp` peut venir d'une application normale. L'**analyse comportementale** consiste à établir une **baseline** par type de workload : processus attendus au démarrage, ports en écoute, chemins écrits, destinations sortantes, utilisateurs. Une déviation (shell, `curl`, écriture dans `/usr/bin`, écoute sur un port inconnu, connexion vers une IP rare) devient suspecte. Cette approche détecte des comportements inconnus sans dépendre d'une signature, mais elle a ses limites : une baseline apprise sur un environnement déjà compromis peut intégrer l'attaquant, une nouvelle version de l'application génère des faux positifs, et un attaquant patient peut imiter le comportement normal. Combinez plusieurs signaux et gardez un jugement humain.

Les événements runtime sont **volatils** : un processus terminé, une connexion fermée ou un fichier supprimé disparaît rapidement. Collectez les alertes et les journaux en continu vers un stockage centralisé, synchronisez les horloges (NTP ou chrony) pour corréler entre nœuds et avec l'audit, et horodatez les preuves dès leur collecte. Sans horloge fiable, une chronologie d'incident est difficile à reconstituer et contestable. Les sources de signaux se complètent : audit API (actions, `exec`, création de rôles, accès aux Secrets), Falco ou Tetragon (syscalls, processus, réseau), journaux applicatifs et système, métriques et flux réseau (NetFlow, Cilium Hubble), intégrité de l'hôte (binaires, unités systemd, configuration).

Le réflexe des trois premières minutes structure l'investigation : **qualifier et corréler** (Pod, nœud, identité, heure), **préserver** (journaux, audit, snapshot, événements), **contenir sans détruire** (isoler réseau ou service), puis seulement **remédier**. Un `kubectl exec` crée un processus supplémentaire dans le conteneur, peut écrire dans `/tmp` ou dans les logs, et un attaquant peut détecter la session ou effacer des fichiers. Un `kubectl delete pod` détruit l'état en mémoire et peut laisser l'attaquant persister ailleurs (DaemonSet, CronJob, webhook, ServiceAccount, image). Privilégiez les copies : `kubectl get pod -o yaml`, journaux, audit, snapshot du volume ou du conteneur, capture réseau, inspection du nœud avec `crictl`, `ps`, `ss`, `lsof`. Utilisez `kubectl debug` ou une copie de l'image plutôt que d'exécuter des binaires dans le conteneur suspect.

Quelques commandes de collecte encadrent la démarche :

```bash
kubectl -n prod get pod suspect -o yaml > /tmp/suspect.yaml
kubectl -n prod get events --sort-by=.lastTimestamp | tail
crictl ps -a
tcpdump -ni any 'host 10.244.1.37' -w /tmp/suspect.pcap -c 200
```

La première fige la définition du Pod, la deuxième conserve les événements (éphémères), la troisième identifie les conteneurs et leurs identifiants côté nœud, la quatrième capture les échanges réseau. Pour la **chaîne de custody**, notez qui a collecté quoi, quand, depuis quel nœud, et calculez une empreinte (SHA-256) des fichiers de preuve. Une capture sans hash ni journal n'est pas une preuve fiable. Analysez ensuite hors ligne ou dans un environnement de test isolé, pas sur le cluster de production.

L'isolement sans suppression est un art : appliquer une NetworkPolicy de quarantaine qui coupe tout sauf l'accès de collecte, retirer le Pod d'un Service ou de l'Ingress, cordonner le nœud pour éviter de nouveaux Pods, mais ne pas supprimer tant que les preuves ne sont pas sécurisées. Vérifiez aussi la persistance dans le cluster et hors du cluster : rôles et bindings créés récemment, webhooks ajoutés, ServiceAccounts ou Secrets modifiés, DaemonSets et CronJobs inconnus, images tirées, clés SSH ou unités systemd sur les nœuds. Un Pod compromis reconstruit sans rotation des identités ni correction de la cause sera compromis à nouveau.

### 6.4 Réponse à incident et immuabilité

La réponse à incident suit un cycle que l'on peut résumer en six étapes : **préparer** (procédures, contacts, journaux centralisés, horloges synchronisées, sauvegardes, accès de secours) ; **détecter et trier** (alerte, périmètre, gravité, faux positif) ; **confiner** (cordonner ou drainer un nœud, appliquer une NetworkPolicy de quarantaine, révoquer les ServiceAccounts et Secrets compromis, retirer un nœud du load balancer) sans détruire les preuves ; **éradiquer** (reconstruire les nœuds et Pods à partir d'images saines plutôt que nettoyer, corriger la cause, faire tourner les identifiants) ; **récupérer** (redéployer, vérifier l'intégrité, surveiller étroitement) ; **apprendre** (chronologie, postmortem sans blâme, détections ajoutées, contrôles renforcés). Chaque étape laisse une trace et évite de détruire des preuves utiles à la compréhension ou à la conformité.

La révocation est souvent oubliée. Si un jeton de ServiceAccount a fui, supprimer le Pod ne suffit pas : le jeton projeté reste valide jusqu'à expiration, et un jeton durable ou un Secret peut rester utilisable. Supprimez ou faites tourner le Secret, recréez le ServiceAccount ou révoquez ses droits, changez les identifiants de base de données et les clés d'API concernés, retirez les clés SSH et les certificats émis pour l'incident. Vérifiez que l'attaquant n'a pas créé de nouveau ServiceAccount, de ClusterRoleBinding ou de webhook pour se maintenir. Un incident de supply chain peut nécessiter de retirer une image de tous les clusters et de reconstruire depuis un commit sain.

L'**immuabilité** et l'**intégrité** réduisent la persistance et rendent les altérations détectables. Au niveau du conteneur, `readOnlyRootFilesystem: true` empêche l'écriture dans la couche éphémère, mais laisse les volumes inscriptibles : limitez les montages et fixez des `defaultMode` restrictifs pour les Secrets et ConfigMaps. Au niveau du nœud, `chattr +i` protège un binaire critique contre la modification ou la suppression, même par root, mais un root compromis peut le retirer ; les images système immuables (ostree, Bottlerocket, Talos) rendent la modification persistante plus difficile et facilitent la reconstruction. **IMA** (Integrity Measurement Architecture) et dm-verity vérifient l'intégrité des fichiers au chargement, au prix de complexité et de performance. Au niveau Kubernetes, les politiques d'admission et les ValidatingAdmissionPolicies protègent certains objets ; les webhooks eux-mêmes sont sensibles, car un webhook compromis peut modifier toutes les créations ou désactiver un contrôle. Surveillez leur configuration, leurs certificats et leur `failurePolicy`.

Les journaux doivent être centralisés, en écriture seule pour les composants du cluster, avec une rétention suffisante et un horodatage fiable. Vérifiez aussi les composants de surveillance eux-mêmes : un Falco désactivé, un DaemonSet de logs supprimé ou un webhook modifié peuvent aveugler la détection. Comparez périodiquement l'état observé à l'état désiré (GitOps), surveillez les ressources système créées ou modifiées (`kubectl get events`, audit, diff), et testez la restauration des sauvegardes. Une réponse à incident réussie ne se mesure pas au temps de suppression du Pod, mais à la capacité de prouver ce qui s'est passé, de couper la propagation et d'empêcher le retour.

## 5. L'application

**Objectifs du chapitre**

- activer l'audit, déclencher une détection runtime et mener une enquête.

**Mise en pratique guidée**

- **6.5 TP 6 : Détecter et répondre** — activer l'audit, déclencher une détection runtime et mener une enquête.
  - Étapes : Préparation · Étape 1 : Activer le journal d'audit · Étape 2 : Simuler un `exec` et identifier l'identité · Étape 3 : Installer Falco et détecter un shell et une écriture dans `/etc`

## 6. La vérification

1. Quels champs du journal d'audit permettent de savoir **qui** a fait **quoi** et avec quel résultat ?
2. Pourquoi `RequestResponse` est-il déconseillé pour les Secrets ?
3. Que se passe-t-il si la politique d'audit ou ses volumes sont mal configurés sur l'apiserver ?
4. Pourquoi Falco ne suffit-il pas à empêcher une attaque ?
5. Pourquoi `kubectl exec` peut-il compromettre une enquête forensique ?
6. Citez quatre mécanismes de persistance d'un attaquant dans un cluster.
7. Pourquoi faut-il sauvegarder l'audit, les logs et les images avant de supprimer un Pod suspect ?
8. Pourquoi un conteneur en lecture seule n'empêche-t-il pas toutes les attaques ?

<details>
<summary>Réponses</summary>

1. `user.username` (et `user.groups`, `impersonatedUser`), `verb`, `objectRef.resource`/`namespace`/`name`, `requestURI`, `sourceIPs`, `stageTimestamp`, `responseStatus.code`. Le contenu dépend du niveau (`Metadata`, `Request`, `RequestResponse`).
2. Il enregistre le corps de la réponse, c'est-à-dire la valeur du Secret en clair, ce qui contredit la protection du secret et peut le diffuser dans les journaux, sauvegardes et SIEM. Utilisez `Metadata` ou `Request` sans réponse.
3. L'apiserver peut échouer à démarrer (fichier de politique introuvable/invalide, volume manquant), rendant le cluster indisponible. Sauvegardez et testez ; vérifiez les logs et l'état du Pod apiserver.
4. Falco observe et alerte ; il ne bloque pas nécessairement l'action et ne couvre pas tout (couches absentes, règles non écrites, contournement, accès direct au nœud). Il faut des contrôles préventifs, un sandbox, des politiques et une réponse automatisée ou humaine.
5. `exec` crée des processus et fichiers, modifie l'état et peut alerter l'attaquant. Il faut privilégier des copies/snapshots, ou analyser une copie hors ligne ; l'exec reste utile pour un premier tri mais doit être documenté.
6. DaemonSet, CronJob, webhook d'admission, ServiceAccount/RoleBinding, Secret, ConfigMap systemd sur l'hôte, image de conteneur piégée, modification de l'audit/Falco, clé SSH ajoutée. Vérifiez aussi les objets créés récemment et les CRD.
7. Ils disparaissent avec le Pod ou le nœud (logs éphémères, état mémoire) et l'attaquant peut les effacer ; sans preuves, pas de chronologie, pas de périmètre, pas d'apprentissage. Le snapshot du disque et les journaux centralisés permettent l'analyse ultérieure.
8. Elle bloque les écritures dans le rootfs du conteneur, mais pas les volumes inscriptibles, les réseaux, les exploits mémoire, l'élévation de privilèges, les appels autorisés par seccomp/capabilities, ni les attaques sur l'hôte. C'est une mesure parmi d'autres.
</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
**Durée** : 4 h · **Objectif** : journaliser les actions API, détecter les comportements anormaux, investiguer un Pod compromis et préserver les preuves.
**Prérequis** : modules 1 à 5, Linux (processus, `/proc`, `strace`), notions de réponse à incident.

## 6.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> **Ce qu'il faut déjà maîtriser** : modules 1 à 5, journalisation Kubernetes, `kubectl logs/describe/events`, notions SIEM et d'investigation (timeline, preuve, chaîne de custody). Comprendre ce qu'est un appel API et un appel système.
>
> | Terme | Définition précise | Piège / confusion fréquente |
> |---|---|---|
> | **Audit Kubernetes** | Journal configuré de requêtes API : qui, quoi, quand, résultat, niveau de détail | Ne voit pas l'exécution dans les Pods ni le trafic direct à etcd |
> | **Policy d'audit** | Règles (`omitStages`, `level`: `None`/`Metadata`/`Request`/`RequestResponse`, `resources`) | `RequestResponse` journalise les corps, y compris des secrets ; volume et sensibilité |
> | **Backend d'audit** | Destination des événements (`log`, `webhook`) | Un fichier local sur le nœud peut être modifié par un attaquant ; un webhook doit être résilient |
> | **Audit level / stages** | Niveau de détail et étapes (`RequestReceived`, `ResponseStarted`, `ResponseComplete`, `Panic`) | `Metadata` ne donne pas le contenu de la requête ; ne confondez pas avec les logs applicatifs |
> | **Falco** | Détection runtime par règles sur événements syscall/eBPF | Une règle déclenchée n'est pas une preuve d'incident sans corrélation |
> | **eBPF / tracepoints / kprobes** | Sondes noyau utilisées par les outils runtime | Coût et périmètre : tout n'est pas visible selon les capacités et le noyau |
> | **Règle Falco** | Condition sur événement + champs (`proc.name`, `fd.name`, `container.id`) + priorité | Faux positifs nombreux : ajustez avec listes blanches et exceptions revues |
> | **Détection comportementale** | Détecter une action anormale (shell, écriture dans `/etc`, connexion sortante, accès secrets) | Un attaquant patient imite les comportements normaux ; corrélez les signaux |
> | **Immuabilité / intégrité** | Empêcher ou détecter les modifications (rootfs lecture seule, IMA, vérification d'intégrité) | L'immuabilité d'une image ne protège pas contre une écriture dans un volume |
> | **Investigation forensique** | Collecte horodatée de preuves : snapshots, logs, traces, mémoire, réseau | Redémarrer ou supprimer un Pod peut détruire les preuves ; isolez d'abord |
> | **Chaîne de custody** | Traçabilité des preuves (qui, quand, hash, stockage) | Une capture sans hash ni journal n'est pas une preuve fiable |
> | **Isolation / quarantaine** | Retirer un Pod du service ou du réseau sans le détruire (cordon, taint, NetworkPolicy) | `kubectl delete pod` peut effacer l'état en mémoire utile à l'enquête |
> | **Post-incident / leçons** | Correction, détection, tests de non-régression | Sans suivi, la même compromission revient par le même chemin |
>
> **Analogie de départ** : l'audit API est le registre des visites au guichet ; Falco est la caméra de surveillance dans les couloirs ; les logs applicatifs sont les journaux des occupants ; l'investigation est la scène de crime qu'il faut figer avant de nettoyer.
>
> **Réflexe des 3 premières minutes** : 1) qualifier et corréler (Pod, nœud, identité, heure) ; 2) préserver (logs, audit, snapshot, événements) ; 3) contenir sans détruire (isoler réseau/service) ; 4) seulement ensuite remédier. Chaque scénario du TP 6 applique ce réflexe.

La sécurité runtime part d'une distinction : **prévenir** (empêcher une action dangereuse) et **détecter** (savoir qu'elle a eu lieu ou est en cours). Les contrôles statiques (RBAC, PSS, NetworkPolicy, admission) réduisent la surface, mais un conteneur légitime peut être compromis et agir avec ses droits. Il faut donc observer le comportement : processus lancés, appels système, connexions réseau, écritures de fichiers, chargements de modules, accès aux secrets et à l'API.

Les sources de télémétrie sont complémentaires : les **journaux d'audit Kubernetes** racontent qui a fait quelle action sur l'API ; les événements de kubelet et du runtime montrent les créations, suppressions et échecs ; **Falco** ou les agents eBPF observent les syscalls et les comportements avec des règles ; les métriques et traces applicatives donnent le contexte métier. Une **baseline** comportementale permet de distinguer l'activité normale (un processus qui lit ses fichiers de config) d'une anomalie (un shell lancé dans un conteneur, une connexion vers une IP inconnue, un montage de `/proc`).

La détection doit s'intégrer à une **réponse à incident** : triage, qualification, confinement (isoler le Pod, révoquer un jeton, bloquer un flux), collecte de preuves, éradication et postmortem. Les journaux doivent être protégés contre la modification (append-only, export hors du cluster, horodatage fiable). L'immutabilité des conteneurs et des nœuds facilite la détection et la récupération. Enfin, les alertes doivent être utiles : trop de faux positifs tuent la détection aussi sûrement qu'une absence de règles. Le module entraîne à écrire des règles, à les tester et à mener une investigation complète.

## 6.1 Journal d'audit Kubernetes

Le journal d'audit de l'apiserver enregistre les requêtes : qui (`user`, `groups`, `serviceAccount`), quoi (`verb`, `resource`, `namespace`, `name`), quand, depuis où (`sourceIPs`), et le résultat (`responseStatus`). Il ne journalise pas l'intérieur des conteneurs ; c'est le rôle des journaux applicatifs, de l'audit Linux et des sondes runtime.

Le pipeline d'audit comporte plusieurs étages : l'apiserver reçoit la requête et émet un événement à `RequestReceived`, puis selon la politique, il émet un événement à `ResponseStarted` et/ou `ResponseComplete`. Chaque événement traverse les règles de la politique dans l'ordre ; la **première règle qui correspond** détermine le niveau et les champs enregistrés, puis le traitement s'arrête (sauf si la règle a un `level: None` qui ignore l'événement). C'est pour cela que l'ordre des règles est important : une règle générale `level: Metadata` placée avant une règle spécifique `level: Request` pour les Secrets ou les Pods l'emportera et empêchera la règle spécifique de s'appliquer. Les événements sont ensuite mis en tampon et envoyés vers un backend : fichier local (`--audit-log-path`), webhook (`--audit-webhook-config-file`), ou les deux. Le tampon a une taille limitée ; si le backend est lent ou indisponible, l'apiserver peut perdre des événements ou, selon la configuration, bloquer les requêtes (`--audit-webhook-batch-max-wait`, `--audit-webhook-mode`). Un audit bien configuré doit donc surveiller les erreurs de backend, la taille des fichiers et l'espace disque : les journaux d'audit peuvent être volumineux, surtout avec `RequestResponse`, et un disque plein peut empêcher l'apiserver de démarrer ou de fonctionner.

Le niveau `Metadata` enregistre l'identité, le verbe, la ressource, le namespace, le nom, le code de réponse et les métadonnées de la requête, mais pas le corps. `Request` ajoute le corps de la requête (utile pour voir quel Role ou quel Pod a été créé), `RequestResponse` ajoute le corps de la réponse (utile pour l'investigation, mais dangereux pour les Secrets, les ConfigMaps et les objets volumineux). Même en `Metadata`, les noms de Secrets et les identités qui les lisent sont journalisés : c'est utile pour détecter un accès anormal, mais cela signifie que le journal d'audit lui-même est une source sensible à protéger. Ne mettez jamais `RequestResponse` sur `secrets` ou `serviceaccounts/token` : vous stockeriez le contenu des Secrets et des jetons en clair dans les journaux. Pour `pods/exec`, `Request` ou `RequestResponse` peut capturer la commande et la sortie selon le niveau, mais attention : le `exec` est un flux SPDY/websocket, et le contenu réel peut ne pas être intégralement présent dans l'événement d'audit ; ne comptez pas sur l'audit seul pour reconstituer une session interactive. Enfin, l'audit de l'apiserver ne voit pas les actions qui ne passent pas par l'API : accès SSH aux nœuds, accès direct à etcd, commandes dans un conteneur via le runtime, accès au stockage des journaux. Il doit être corrélé avec l'audit Linux (`auditd`), les journaux du runtime, les journaux applicatifs et les alertes runtime pour donner une vue complète.

### Activer l'audit

Dans le manifeste statique de l'apiserver (`/etc/kubernetes/manifests/kube-apiserver.yaml` sur kubeadm) ou les flags du composant :

```yaml
spec:
  containers:
  - name: kube-apiserver
    command:
    - kube-apiserver
    - --audit-policy-file=/etc/kubernetes/audit/policy.yaml
    - --audit-log-path=/var/log/kubernetes/audit.log
    - --audit-log-maxage=7
    - --audit-log-maxbackup=5
    - --audit-log-maxsize=100
    - --audit-log-format=json
    volumeMounts:
    - name: audit-policy
      mountPath: /etc/kubernetes/audit
      readOnly: true
    - name: audit-log
      mountPath: /var/log/kubernetes
  volumes:
  - name: audit-policy
    hostPath:
      path: /etc/kubernetes/audit
      type: DirectoryOrCreate
  - name: audit-log
    hostPath:
      path: /var/log/kubernetes
      type: DirectoryOrCreate
```

Sur un cluster managé, l'audit est configuré par le fournisseur (Cloud Audit Logs, AKS Audit, etc.) : vérifiez la rétention et l'accès. Sur kubeadm, pensez à sauvegarder la politique avec les manifestes et à vérifier que le volume est bien monté après redémarrage. L'apiserver redémarre automatiquement quand le manifeste change (kubelet surveille le répertoire) ; contrôlez les logs du conteneur et l'état du Pod `kube-apiserver-*`.

### Politique d'audit

Une politique définit des **niveaux** (`None`, `Metadata`, `Request`, `RequestResponse`) et des **étages** (`RequestReceived`, `ResponseStarted`, `ResponseComplete`, `Panic`). `Metadata` enregistre l'identité et la ressource sans le contenu ; `Request` ajoute le corps de la requête ; `RequestResponse` ajoute aussi la réponse (à éviter pour les Secrets et les gros objets).

```yaml
apiVersion: audit.k8s.io/v1
kind: Policy
omitStages:
- RequestReceived
rules:
# Les Secrets et tokens : ne jamais logger le contenu
- level: Metadata
  verbs: ["create", "update", "patch", "delete", "get", "list", "watch"]
  resources:
  - group: ""
    resources: ["secrets", "serviceaccounts/token", "configmaps"]
# Écritures sensibles : corps de requête
- level: Request
  verbs: ["create", "update", "patch", "delete", "deletecollection"]
  resources:
  - group: "rbac.authorization.k8s.io"
    resources: ["roles", "rolebindings", "clusterroles", "clusterrolebindings"]
  - group: ""
    resources: ["pods", "pods/exec", "pods/portforward", "services", "serviceaccounts"]
  - group: "admissionregistration.k8s.io"
    resources: ["validatingwebhookconfigurations", "mutatingwebhookconfigurations", "validatingadmissionpolicies"]
# Accès aux données sensibles : pas le contenu
- level: Metadata
  verbs: ["get", "list", "watch"]
  resources:
  - group: ""
    resources: ["secrets", "configmaps"]
# Tout le reste en métadonnées
- level: Metadata
  omitStages: ["RequestReceived"]
```

`RequestResponse` sur `pods/exec` peut capturer la commande demandée (utile en enquête) mais expose aussi ce qui passe ; adaptez selon votre politique de données. Les `ServiceAccount` sont le préfixe `system:serviceaccount:<namespace>:<nom>` ; les utilisateurs humains peuvent être des certificats ou des sujets OIDC.

```bash
sudo tail -f /var/log/kubernetes/audit.log | jq -c 'select(.verb=="create" and .objectRef.resource=="pods") | {user:.user.username,ns:.objectRef.namespace,name:.objectRef.name,code:.responseStatus.code,stage:.stageTimestamp}'
sudo jq -c 'select(.objectRef.resource=="pods/exec") | {user:.user.username,ns:.objectRef.namespace,pod:.objectRef.name}' /var/log/kubernetes/audit.log | tail
# Activités refusées
sudo jq -c 'select(.responseStatus.code>=400) | [.user.username,.verb,.objectRef.resource,.objectRef.namespace,.responseStatus.code] | @tsv' /var/log/kubernetes/audit.log | tail -20
```

> **À l'examen**
> Ajouter l'audit peut casser l'apiserver s'il manque le volume ou si la politique est invalide : l'apiserver ne démarre plus. Testez la politique dans un lab, vérifiez les logs du conteneur, sauvegardez le manifeste avant modification. Une politique trop verbeuse remplit le disque : activez la rotation (`maxage`, `maxbackup`, `maxsize`) et surveillez l'espace.

## 6.2 Détection runtime : Falco

Falco observe les appels système (via eBPF, module noyau ou sonde userspace) et évalue des règles. Il détecte par exemple : exécution d'un shell dans un conteneur, écriture dans `/etc` ou `/bin`, ouverture d'une connexion sortante suspecte, montage, élévation de privilèges, accès à `/var/run/docker.sock`, lecture de `/etc/shadow`.

Le pipeline Falco a deux parties : un **agent** par nœud (DaemonSet) qui capture les événements du noyau via un driver eBPF, un module noyau ou une sonde userspace, et un **moteur de règles** qui évalue chaque événement par rapport à des conditions (par exemple `spawned_process and container and proc.name=bash`). Quand une règle correspond, Falco émet une alerte avec les champs extraits (`container.name`, `k8s.pod.name`, `proc.cmdline`, `user.name`, etc.) vers une sortie : stdout, fichier, syslog, webhook, gRPC, Kafka, etc. Le driver est la partie la plus sensible au déploiement : `ebpf` nécessite un noyau récent et des permissions, `kmod` compile ou charge un module noyau, `modern_ebpf` est souvent le choix par défaut sur les noyaux récents, et `nodriver` n'observe rien (utile seulement pour tester les règles). Vérifiez dans les logs du DaemonSet le driver réellement chargé et les erreurs de sonde ; un Falco qui démarre mais n'a pas de driver ne détecte rien.

Les règles par défaut couvrent de nombreux comportements suspects mais génèrent aussi du bruit sur des workloads légitimes : un debugger, un agent de télémétrie, un conteneur qui lance un shell au démarrage, un script de sauvegarde qui écrit dans `/etc`. La bonne pratique est de déployer en mode observation, de mesurer le volume, de créer des exceptions ciblées par namespace, image ou processus, puis d'élever les règles à fort signal en alertes. Une exception trop large (`k8s.ns.name=production`) annule la détection ; préférez une condition sur le binaire ou le chemin exact, avec une date de revue. Falco ne bloque pas par défaut : il détecte et alerte. Pour bloquer, il faut une action de réponse (webhook vers un orchestrateur, Tetragon, politique d'admission, isolation réseau) ou un runtime qui refuse l'action ; ne confondez pas détection et prévention. Les alertes doivent être routées, dédupliquées et corrélées avec l'audit Kubernetes, les journaux applicatifs et les métriques, sinon elles ne seront pas traitées. Enfin, Falco lui-même est un composant à surveiller : vérifiez que le DaemonSet tourne sur tous les nœuds, que les règles n'ont pas été modifiées ou désactivées, et que la sortie n'est pas saturée ou supprimée par un attaquant.

### Déploiement et règles

```bash
helm repo add falcosecurity https://falcosecurity.github.io/charts
helm repo update
helm install falco falcosecurity/falco -n falco --create-namespace \
  --set driver.kind=ebpf --set tty=true
kubectl -n falco get pods
kubectl -n falco logs ds/falco | head -40
```

Exemple de règle personnalisée (syntaxe simplifiée ; adaptez à la version du chart et des CRD) :

```yaml
- rule: Shell dans un conteneur
  desc: Un shell interactif a été lancé dans un conteneur
  condition: >
    spawned_process and container and
    proc.name in (bash, sh, dash, zsh) and
    proc.pname in (runc, containerd-shim, dockerd)
  output: >
    Shell dans un conteneur (user=%user.name container=%container.name
    image=%container.image.repository cmd=%proc.cmdline pod=%k8s.pod.name ns=%k8s.ns.name)
  priority: WARNING
  tags: [container, shell, mitre_execution]
```

Les règles par défaut sont nombreuses ; commencez par un mode observation, créez des exceptions pour vos workloads légitimes (binaires de debug, télémétrie) et alertez sur les événements à fort signal. Un déploiement Falco doit être testé sur chaque type de nœud (kernel, architecture, runtime) ; les erreurs de sonde sont visibles dans les logs du DaemonSet.

```bash
# Test : lancer un shell dans un Pod doit déclencher une alerte
kubectl exec -it <pod> -- sh -c 'id; cat /etc/hostname'
kubectl -n falco logs ds/falco --tail=50 | grep -i shell
```

> **Piège**
> Falco alerte, il ne bloque pas par défaut (selon l'intégration). Pour bloquer, il faut une action (réponse automatique, policies d'admission, runtime sandbox) ou une intégration SOAR. Ne confondez pas détection et prévention. Les alertes doivent être routées, dédupliquées et corrélées avec l'audit et les journaux applicatifs.

## 6.3 Analyse comportementale et investigation

La sécurité runtime s'intéresse à ce que fait réellement une charge, au-delà de ce que dit son manifeste.

L'analyse comportementale repose sur une **baseline** : pour chaque type de workload, on observe d'abord les processus, ports, fichiers écrits, connexions sortantes et utilisateurs normaux, puis on alerte sur les déviations. Cette approche est plus robuste qu'une liste d'indicateurs statiques, car elle détecte des comportements inconnus (un binaire jamais vu, une connexion vers une destination rare) sans dépendre d'une signature. Elle a aussi ses limites : une baseline apprise sur un environnement bruité ou compromis peut intégrer l'attaquant ; un workload légitime qui change de version peut déclencher de fausses alertes ; un attaquant patient peut imiter le comportement normal. Il faut donc combiner plusieurs signaux et conserver un jugement humain. Les événements runtime sont volatils : un processus terminé, une connexion fermée ou un fichier supprimé disparaît rapidement. Collectez les alertes et les journaux en continu vers un stockage centralisé, synchronisez les horloges (NTP/chrony) pour pouvoir corréler les événements entre nœuds et avec l'audit Kubernetes, et horodatez les preuves dès leur collecte. Sans horloge fiable, une chronologie d'incident est difficile à reconstituer et peut être contestée.

L'investigation forensique doit préserver l'état avant de le modifier. Un `kubectl exec` crée un processus supplémentaire dans le conteneur, peut écrire dans `/tmp` ou dans les logs, et un attaquant peut détecter la session ou effacer des fichiers ; un `kubectl delete pod` détruit la preuve et peut laisser l'attaquant persister ailleurs (DaemonSet, CronJob, webhook, ServiceAccount, image). Privilégiez les copies : `kubectl get pod -o yaml`, journaux, audit, snapshot du volume ou du conteneur, capture réseau, inspection du nœud avec `crictl`, `ps`, `ss`, `lsof`. Isolez d'abord (cordonner le nœud, appliquer une NetworkPolicy de quarantaine, retirer le Pod du Service) sans supprimer, puis analysez hors ligne ou dans un environnement de test. Si vous devez exécuter une commande dans le conteneur, documentez-la et sachez qu'elle modifie l'état ; pour un conteneur sans shell ou pour éviter d'y écrire, utilisez un conteneur éphémère (`kubectl debug`) ou une copie de l'image. La réponse à incident suit un cycle : préparer, détecter/trier, confiner, éradiquer, récupérer, apprendre. Chaque étape doit laisser une trace et éviter de détruire des preuves utiles à la compréhension de l'attaque ou à la conformité. Enfin, vérifiez la persistance dans le cluster et hors du cluster : rôles et bindings créés récemment, webhooks ajoutés, ServiceAccounts ou Secrets modifiés, DaemonSets/CronJobs, images tirées, clés SSH ou unités systemd sur les nœuds. Un Pod compromis reconstruit sans rotation des identités ou sans correction de la cause initiale sera compromis à nouveau.

### Sources de signaux

- **Audit Kubernetes** : actions API, `exec`, `port-forward`, créations de rôles, accès aux Secrets.
- **Falco / Tetragon / runtime** : appels système, processus, réseau, montages.
- **Journaux applicatifs et système** : authentifications, erreurs, accès fichiers.
- **Métriques et flux réseau** : connexions inattendues, pics, destinations malveillantes (NetFlow, Cilium Hubble).
- **Intégrité de l'hôte** : modifications des binaires, unités systemd, fichiers de configuration, paquets.

### Modèle comportemental

Pour chaque workload, définissez un profil attendu : processus au démarrage (souvent un seul), ports en écoute, chemins écrits, destinations sortantes, utilisateurs. Une déviation (shell, `curl`, écriture dans `/usr/bin`, écoute sur un port inconnu, connexion vers une IP rare) est suspecte.

### Enquête sur un Pod suspect

```bash
# 1. Contexte et identité
kubectl -n prod get pod suspect -o wide
kubectl -n prod describe pod suspect
kubectl -n prod get pod suspect -o yaml > /tmp/suspect.yaml
# 2. Journal d'audit et événements
sudo jq -c 'select(.objectRef.name=="suspect") | {t:.stageTimestamp,u:.user.username,v:.verb,code:.responseStatus.code}' /var/log/kubernetes/audit.log | tail -30
kubectl -n prod get events --sort-by=.lastTimestamp | tail
# 3. Processus, réseau, fichiers dans le conteneur
kubectl -n prod exec suspect -- ps auxf
kubectl -n prod exec suspect -- ss -lntup
kubectl -n prod exec suspect -- find / -xdev -mmin -15 -type f 2>/dev/null | head
# 4. État du nœud et du runtime
crictl ps -a
crictl inspect <container-id> | jq '.info.pid, .info.runtimeSpec'
crictl logs <container-id> | tail -50
# 5. Preuves réseau
tcpdump -ni any 'host <pod-ip>' -w /tmp/suspect.pcap -c 200
```

Privilégiez les copies et les snapshots. L'`exec` modifie l'état du Pod (processus supplémentaires, fichiers temporaires) et un attaquant peut le détecter ou effacer des traces. Pour une analyse forensique, isolez le nœud ou le Pod (cordon, drain, NetworkPolicy de quarantaine, `kubectl label`), copiez les journaux et disques, puis analysez hors ligne. Un conteneur « éphémère » (`kubectl debug`) ou une copie du volume permet d'inspecter sans exécuter de binaire dans le conteneur suspect.

### Réponse à incident

1. **Préparer** : procédures, contacts, journaux centralisés, horloges synchronisées, accès de secours, sauvegardes.
2. **Détecter et trier** : alerte, périmètre, gravité, faux positif.
3. **Confiner** : isoler le Pod/nœud (`cordon`/`drain`), politique réseau deny, révoquer les ServiceAccounts/Secrets compromis, retirer un nœud du load balancer ; ne détruisez pas les preuves.
4. **Éradiquer** : reconstruire les nœuds/Pods à partir d'images saines (préférable au nettoyage), corriger la cause (image, RBAC, secret, politique), faire tourner les credentials.
5. **Récupérer** : redéployer, vérifier l'intégrité et la sécurité, surveiller étroitement.
6. **Apprendre** : chronologie, postmortem sans blâme, détections ajoutées, contrôles renforcés.

> **Piège**
> Supprimer immédiatement le Pod compromis détruit les preuves et peut laisser l'attaquant persister (DaemonSet, webhook, ServiceAccount, CronJob, secret, image). Avant de supprimer : snapshot, journaux, audit, inventaire des objets créés récemment, audit des rôles et webhooks. Puis vérifiez la persistance dans le cluster et hors du cluster.

## 6.4 Immuabilité et intégrité

- **Système de fichiers** : conteneurs en lecture seule quand c'est possible, jours de fichiers immuables (`chattr +i`) sur les binaires critiques de l'hôte, montages en lecture seule.
- **Hôte** : rootfs immuable (ostree, bottlerocket, Talos), mises à jour signées, vérification d'intégrité (AIDE, IMA), pas de SSH interactif si possible.
- **Kubernetes** : audit, admission, images signées, digests, politiques immuables (`ValidatingAdmissionPolicy`), contrôle des webhooks ; les webhooks sont des composants sensibles qui peuvent modifier toutes les créations.
- **Chaîne CI/CD** : builds reproductibles, provenance, signatures, environnements éphémères, séparation des rôles.
- **Journaux** : centralisation en écriture seule, rétention, horodatage fiable, protection contre la suppression par l'attaquant.

L'immuabilité se décline par couches. Au niveau du conteneur, `readOnlyRootFilesystem: true` empêche l'écriture dans la couche éphémère mais laisse les volumes inscriptibles ; il faut donc limiter les montages et définir des `defaultMode` restrictifs pour les Secrets et ConfigMaps. Au niveau du nœud, `chattr +i` (ou `+a` pour les journaux) empêche la modification ou la suppression de fichiers critiques même par root, mais peut être retiré par un root compromis avec les bons outils ; une image système immuable (ostree, Bottlerocket, Talos) rend la modification persistante plus difficile et facilite la reconstruction. IMA (Integrity Measurement Architecture) et dm-verity vérifient l'intégrité des fichiers au chargement ; ils ajoutent de la complexité et des contraintes de performance, mais rendent une altération détectable. Au niveau Kubernetes, les politiques d'admission et les ValidatingAdmissionPolicies peuvent protéger certains objets et refuser des modifications non autorisées ; les webhooks eux-mêmes sont sensibles, car un webhook compromis peut modifier toutes les créations ou désactiver un contrôle. Surveillez leur configuration, leurs certificats et leurs `failurePolicy`, et limitez qui peut les créer ou les modifier.

Vérifiez aussi les composants de surveillance eux-mêmes : un Falco désactivé, un DaemonSet de logs supprimé ou un webhook modifié peuvent aveugler la détection. Surveillez les modifications des ressources système (`kubectl get events`, audit, comparaison à l'état désiré).

## 6.5 TP 6 : Détecter et répondre

**Objectif** : activer l'audit, déclencher une détection runtime et mener une enquête.
**Durée** : 2 h 30. **Lab** : cluster kind avec accès `docker` aux nœuds, manifeste statique de l'apiserver accessible, `jq`, `curl`, `base64`, `helm`, Falco installable. Réutilisez le cluster des TP précédents ou créez-en un.

### Préparation

Créez le namespace d'enquête, identifiez les nœuds et vérifiez les outils :

```bash
kubectl create ns audit-lab
NODE_CP=$(kubectl get nodes -l node-role.kubernetes.io/control-plane -o jsonpath='{.items[0].metadata.name}')
NODE=$(kubectl get nodes -l '!node-role.kubernetes.io/control-plane' -o jsonpath='{.items[0].metadata.name}')
echo "NODE_CP=$NODE_CP NODE=$NODE"
kubectl get nodes -o wide
docker ps --format '{{.Names}}' | grep -E "$NODE_CP|$NODE"
jq --version
kubectl config current-context
kubectl get pods -n kube-system -o wide | grep -Ei 'calico|cilium|kindnet|flannel' || true
```

Ce TP exige un CNI qui **applique** les NetworkPolicy (la quarantaine de l'étape 4). Utilisez le cluster Calico du TP 1 ou créez un cluster kind avec `disableDefaultCNI: true` et Calico (voir TP 1, Préparation). Avec le CNI kindnet par défaut, les NetworkPolicy sont acceptées par l'API mais ne filtrent pas le trafic : le test de quarantaine échouerait. Vérifiez la présence de `calico-node` ou des pods `cilium` avant de continuer.

Le cluster kind expose l'apiserver dans le conteneur du nœud de contrôle (`$NODE_CP`) avec le manifeste statique `/etc/kubernetes/manifests/kube-apiserver.yaml`. Sur un cluster kubeadm, remplacez `docker exec "$NODE_CP"` par `sudo` sur le nœud du plan de contrôle. Sur un cluster managé, l'audit est généralement configuré par le fournisseur cloud : sautez l'édition de l'apiserver et utilisez les journaux d'audit du fournisseur.

### Étape 1 : Activer le journal d'audit

Écrivez une politique qui journalise les écritures RBAC/Pods en `Request` (avec le corps de requête) et les Secrets en `Metadata` uniquement (jamais leur contenu) :

```bash
cat > /tmp/audit-policy.yaml <<'EOF'
apiVersion: audit.k8s.io/v1
kind: Policy
omitStages:
- RequestReceived
rules:
- level: Metadata
  verbs: ["get", "list", "watch"]
  resources:
  - group: ""
    resources: ["secrets", "configmaps"]
- level: Request
  verbs: ["create", "update", "patch", "delete", "deletecollection"]
  resources:
  - group: ""
    resources: ["pods", "pods/exec", "pods/portforward", "serviceaccounts"]
  - group: "rbac.authorization.k8s.io"
    resources: ["roles", "rolebindings", "clusterroles", "clusterrolebindings"]
- level: Metadata
EOF
docker exec "$NODE_CP" mkdir -p /etc/kubernetes/audit /var/log/kubernetes
docker cp /tmp/audit-policy.yaml "$NODE_CP":/etc/kubernetes/audit/policy.yaml
docker exec "$NODE_CP" cat /etc/kubernetes/audit/policy.yaml | head -20
```

Sauvegardez le manifeste de l'apiserver **avant** de l'éditer :

```bash
docker exec "$NODE_CP" cp /etc/kubernetes/manifests/kube-apiserver.yaml \
  /root/kube-apiserver.audit.bak
docker exec "$NODE_CP" grep -nE 'command:|volumeMounts:|volumes:' \
  /etc/kubernetes/manifests/kube-apiserver.yaml
```

Éditez le manifeste statique (par exemple `docker exec -it "$NODE_CP" vi /etc/kubernetes/manifests/kube-apiserver.yaml`). Ajoutez les flags dans la section `command:` du conteneur `kube-apiserver`, les montages dans `volumeMounts:` du même conteneur et les volumes dans `volumes:` au niveau du `spec` du Pod :

```yaml
    - --audit-policy-file=/etc/kubernetes/audit/policy.yaml
    - --audit-log-path=/var/log/kubernetes/audit.log
    - --audit-log-maxage=7
    - --audit-log-maxbackup=5
    - --audit-log-maxsize=100
    - --audit-log-format=json
```

```yaml
    volumeMounts:
    - name: audit-policy
      mountPath: /etc/kubernetes/audit
      readOnly: true
    - name: audit-log
      mountPath: /var/log/kubernetes
```

```yaml
  volumes:
  - name: audit-policy
    hostPath:
      path: /etc/kubernetes/audit
      type: DirectoryOrCreate
  - name: audit-log
    hostPath:
      path: /var/log/kubernetes
      type: DirectoryOrCreate
```

Le kubelet recrée le conteneur apiserver dès que le fichier change. Attendez le retour de l'API et vérifiez les logs en cas d'échec :

```bash
kubectl wait --for=condition=Ready pod -n kube-system -l component=kube-apiserver --timeout=180s
kubectl get --raw='/readyz?verbose' | tail -10
docker exec "$NODE_CP" crictl ps | grep kube-apiserver
docker exec "$NODE_CP" sh -c 'ls -l /var/log/kubernetes/audit.log; tail -3 /var/log/kubernetes/audit.log'
```

Si l'API ne répond plus, inspectez les logs du conteneur apiserver et restaurez immédiatement la sauvegarde :

```bash
docker exec "$NODE_CP" crictl ps -a | grep kube-apiserver
# Remplacez <container-id> par l'identifiant du conteneur kube-apiserver en erreur
docker exec "$NODE_CP" crictl logs <container-id> 2>&1 | tail -80
docker exec "$NODE_CP" cp /root/kube-apiserver.audit.bak \
  /etc/kubernetes/manifests/kube-apiserver.yaml
kubectl wait --for=condition=Ready pod -n kube-system -l component=kube-apiserver --timeout=180s
```

Une fois l'audit actif, générez des événements contrôlés : création de Secret, RoleBinding et lecture de Secret :

```bash
kubectl -n audit-lab create secret generic app-secret \
  --from-literal=password='lab-only-password'
kubectl -n audit-lab create rolebinding demo-binding \
  --clusterrole=view --serviceaccount=audit-lab:default
kubectl -n audit-lab get secret app-secret -o jsonpath='{.data.password}{"\n"}' | base64 -d; echo
kubectl -n audit-lab get rolebinding demo-binding -o yaml | head -20
```

Copiez le journal sur l'hôte et extrayez les événements avec `jq` :

```bash
docker cp "$NODE_CP":/var/log/kubernetes/audit.log /tmp/audit.log
wc -l /tmp/audit.log
jq -c 'select(.verb=="create" and .objectRef.resource=="rolebindings") |
  {t:.stageTimestamp,user:.user.username,verb:.verb,ns:.objectRef.namespace,
   name:.objectRef.name,code:.responseStatus.code,hasRequest:(.requestObject!=null)}' \
  /tmp/audit.log | tail -5
jq -c 'select(.objectRef.resource=="secrets" and .objectRef.name=="app-secret") |
  {t:.stageTimestamp,user:.user.username,verb:.verb,level:.level,
   code:.responseStatus.code,hasResponse:(.responseObject!=null)}' \
  /tmp/audit.log | tail -5
jq -c 'select(.objectRef.resource=="secrets" and .verb=="create") |
  {user:.user.username,level:.level,hasRequest:(.requestObject!=null),
   hasResponse:(.responseObject!=null)}' /tmp/audit.log | tail -5
```

Attendu : les créations de RoleBinding/Pod/Secret apparaissent avec utilisateur, verbe, namespace, nom et code `201`/`200` ; les accès `get`/`list` aux Secrets sont au niveau `Metadata` sans `responseObject` (pas de contenu). Vérifiez qu'aucun mot de passe en clair n'est présent dans le journal :

```bash
grep -c 'lab-only-password' /tmp/audit.log || true
```

Le résultat doit être `0` (aucune fuite du Secret dans l'audit). Si la politique a journalisé le contenu, corrigez le niveau (`Metadata` pour les Secrets) avant de continuer.

### Étape 2 : Simuler un `exec` et identifier l'identité

Créez un Pod `agent` et exécutez une commande d'inspection compromise (lecture de `/etc/shadow`, tentative réseau) :

```bash
kubectl -n audit-lab run agent --image=busybox:1.36 --labels=app=agent \
  --command -- sleep 3600
kubectl -n audit-lab wait --for=condition=Ready pod/agent --timeout=90s
kubectl -n audit-lab exec agent -- sh -c \
  'id; cat /etc/shadow 2>/dev/null || echo shadow-denied; wget -qO- -T 2 http://example.com >/dev/null 2>&1 || true'
```

Retrouvez l'événement `pods/exec` dans le journal :

```bash
docker cp "$NODE_CP":/var/log/kubernetes/audit.log /tmp/audit.log
jq -c 'select(.objectRef.subresource=="exec") |
  {t:.stageTimestamp,user:.user.username,verb:.verb,ns:.objectRef.namespace,
   pod:.objectRef.name,code:.responseStatus.code,
   request:(.requestObject|tostring|.[0:240])}' /tmp/audit.log | tail -3
```

L'utilisateur affiché est celui qui a appelé l'API (votre compte kubeconfig ou un ServiceAccount). Pour voir un ServiceAccount dans l'audit, créez un SA `agent-sa`, donnez-lui le droit `get pods` et `create pods/exec`, puis exécutez l'`exec` avec son jeton :

```bash
kubectl -n audit-lab create sa agent-sa
kubectl apply -f - <<'EOF'
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: agent-exec
  namespace: audit-lab
rules:
- apiGroups: [""]
  resources: ["pods"]
  verbs: ["get", "list"]
- apiGroups: [""]
  resources: ["pods/exec"]
  verbs: ["create"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: agent-exec
  namespace: audit-lab
subjects:
- kind: ServiceAccount
  name: agent-sa
  namespace: audit-lab
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: Role
  name: agent-exec
EOF
TOKEN=$(kubectl -n audit-lab create token agent-sa --duration=15m)
APISERVER=$(kubectl config view --minify -o jsonpath='{.clusters[0].cluster.server}')
kubectl config view --raw --minify -o jsonpath='{.clusters[0].cluster.certificate-authority-data}' \
  | base64 -d > /tmp/kube-ca.crt
kubectl --kubeconfig=/dev/null --server="$APISERVER" \
  --certificate-authority=/tmp/kube-ca.crt --token="$TOKEN" \
  -n audit-lab exec agent -- id
docker cp "$NODE_CP":/var/log/kubernetes/audit.log /tmp/audit.log
jq -c 'select(.objectRef.subresource=="exec") |
  {user:.user.username,verb:.verb,pod:.objectRef.name,
   request:(.requestObject|tostring|.[0:200])}' /tmp/audit.log | tail -5
```

Vous devez voir `system:serviceaccount:audit-lab:agent-sa` pour le second `exec`, et le corps de requête contenant la commande (`["id"]`) grâce au niveau `Request`. Un `exec` journalisé en `Metadata` n'aurait pas la commande : c'est le compromis entre visibilité et volume/exposition de données.

### Étape 3 : Installer Falco et détecter un shell et une écriture dans `/etc`

Installez Falco avec Helm et une règle personnalisée. Créez un fichier de valeurs pour que l'installation soit reproductible :

```bash
helm repo add falcosecurity https://falcosecurity.github.io/charts
helm repo update
helm show values falcosecurity/falco | grep -n -A8 -E '^driver:|customRules' | head -40
cat > /tmp/falco-values.yaml <<'EOF'
driver:
  kind: modern_ebpf
tty: true
customRules:
  custom-rules.yaml: |-
    - rule: Ecriture dans etc par un conteneur
      desc: Un processus de conteneur ecrit dans /etc
      condition: >
        open_write and container and fd.name startswith /etc
      output: >
        Ecriture dans /etc (container=%container.name pod=%k8s.pod.name
        ns=%k8s.ns.name image=%container.image.repository cmd=%proc.cmdline
        file=%fd.name user=%user.name)
      priority: WARNING
      tags: [container, filesystem, mitre_persistence]
EOF
helm upgrade --install falco falcosecurity/falco -n falco --create-namespace \
  -f /tmp/falco-values.yaml
kubectl -n falco rollout status ds/falco --timeout=240s
kubectl -n falco get pods -o wide
```

Si le driver `modern_ebpf` échoue sur votre noyau, consultez les logs et les valeurs du chart :

```bash
kubectl -n falco get pods
FALCO_POD=$(kubectl -n falco get pods -l app.kubernetes.io/name=falco -o jsonpath='{.items[0].metadata.name}')
test -n "$FALCO_POD" || FALCO_POD=$(kubectl -n falco get pods -o jsonpath='{.items[0].metadata.name}')
echo "FALCO_POD=$FALCO_POD"
kubectl -n falco logs "$FALCO_POD" --tail=100
```

Adaptez `driver.kind` selon le message et les valeurs du chart (`ebpf`, `modern_ebpf`, `kmod`, `nodriver` pour un test sans sonde), puis relancez `helm upgrade`. Sur un cluster kind, le driver eBPF nécessite souvent des privilèges et un noyau compatible ; en cas de doute, utilisez `driver.kind=nodriver` pour valider au moins le déploiement et les règles, en notant que la détection runtime réelle n'est alors pas active.

Déclenchez les deux signaux : un shell dans `agent` et une écriture dans `/etc` (le rootfs de busybox est inscriptible) :

```bash
kubectl -n audit-lab exec agent -- sh -c 'id; touch /etc/falco-should-alert; sleep 1'
sleep 5
kubectl -n falco logs "$FALCO_POD" --since=2m | grep -iE 'shell|ecriture|/etc|warning|notice' | tail -30
```

Vous devez voir une alerte de type « Terminal shell in container » (règle par défaut, selon la version) et l'alerte « Ecriture dans etc par un conteneur » avec pod, namespace, image et commande. Si aucune alerte n'apparaît, vérifiez que le driver est actif, que le Pod `agent` est sur le même nœud que la sonde et que Falco reçoit les événements (logs du DaemonSet).

Ajoutez maintenant une exception pour un workload légitime. Créez un namespace `legit` avec un Pod qui écrit dans `/etc` au démarrage, puis modifiez la règle personnalisée pour exclure ce namespace. Le mécanisme le plus portable est de modifier la condition :

```bash
cat > /tmp/falco-values.yaml <<'EOF'
driver:
  kind: modern_ebpf
tty: true
customRules:
  custom-rules.yaml: |-
    - rule: Ecriture dans etc par un conteneur
      desc: Un processus de conteneur ecrit dans /etc hors namespace legit
      condition: >
        open_write and container and fd.name startswith /etc
        and not k8s.ns.name=legit
      output: >
        Ecriture dans /etc (container=%container.name pod=%k8s.pod.name
        ns=%k8s.ns.name image=%container.image.repository cmd=%proc.cmdline
        file=%fd.name user=%user.name)
      priority: WARNING
      tags: [container, filesystem, mitre_persistence]
EOF
helm upgrade falco falcosecurity/falco -n falco -f /tmp/falco-values.yaml
kubectl -n falco rollout status ds/falco --timeout=240s
kubectl create ns legit
kubectl -n legit run config-init --image=busybox:1.36 --labels=app=config-init \
  --command -- sh -c 'touch /etc/legit-config; sleep 3600'
kubectl -n legit wait --for=condition=Ready pod/config-init --timeout=90s
FALCO_POD=$(kubectl -n falco get pods -l app.kubernetes.io/name=falco -o jsonpath='{.items[0].metadata.name}')
test -n "$FALCO_POD" || FALCO_POD=$(kubectl -n falco get pods -o jsonpath='{.items[0].metadata.name}')
sleep 5
kubectl -n falco logs "$FALCO_POD" --since=2m | grep -iE 'legit|Ecriture dans' | tail -20 || true
kubectl -n audit-lab exec agent -- sh -c 'touch /etc/falco-should-alert-2; sleep 1'
sleep 5
kubectl -n falco logs "$FALCO_POD" --since=2m | grep -iE 'audit-lab|Ecriture dans' | tail -20
```

Attendu : l'écriture dans `legit` ne déclenche pas la règle personnalisée, l'écriture dans `audit-lab` la déclenche. Les exceptions réelles doivent être étroites (namespace + label + nom de binaire) et revues ; ne désactivez jamais la règle globalement. Les champs `k8s.ns.name`, `k8s.pod.name` et la syntaxe des exceptions varient selon la version de Falco : adaptez selon les règles par défaut (`/etc/falco/falco_rules.yaml`) et `kubectl -n falco logs`.

### Étape 4 : Collecter les preuves et mettre en quarantaine

Traitez `agent` comme un Pod suspect. Créez un répertoire d'enquête sur votre poste et collectez les preuves **sans supprimer** le Pod :

```bash
mkdir -p /tmp/ir
kubectl -n audit-lab get pod agent -o yaml > /tmp/ir/agent.yaml
kubectl -n audit-lab describe pod agent > /tmp/ir/agent.describe
kubectl -n audit-lab get events --sort-by=.lastTimestamp > /tmp/ir/events.txt
kubectl -n audit-lab logs agent --tail=300 > /tmp/ir/logs.txt 2>&1 || true
kubectl -n audit-lab exec agent -- sh -c \
  'echo "=== id"; id; echo "=== ps"; ps -ef; echo "=== sockets"; (ss -lntup || netstat -lntup) 2>/dev/null; echo "=== fichiers recents"; find / -xdev -mmin -60 -type f 2>/dev/null | head -50' \
  > /tmp/ir/runtime.txt 2>&1
docker cp "$NODE_CP":/var/log/kubernetes/audit.log /tmp/ir/audit.log
cp /tmp/ir/audit.log /tmp/ir/audit-copy.log
ls -lh /tmp/ir
head -40 /tmp/ir/runtime.txt
```

Confinez maintenant le Pod par une politique réseau de quarantaine, puis vérifiez que son trafic est bloqué :

```bash
kubectl apply -f - <<'EOF'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: quarantine-agent
  namespace: audit-lab
spec:
  podSelector:
    matchLabels:
      app: agent
  policyTypes: ["Ingress", "Egress"]
EOF
kubectl -n audit-lab get networkpolicy quarantine-agent -o yaml | head -30
kubectl -n audit-lab exec agent -- sh -c \
  'wget -qO- -T 2 http://example.com >/dev/null 2>&1 && echo reseau-ouvert || echo reseau-bloque'
kubectl -n audit-lab get pod agent -o yaml > /tmp/ir/agent-after.yaml
```

La sortie doit être `reseau-bloque`. La quarantaine empêche le Pod de communiquer, mais ne supprime pas le processus ni les preuves : ne supprimez le Pod qu'après le snapshot et la collecte. Dans un vrai incident, copiez les journaux, l'audit, l'état du runtime et, si nécessaire, le snapshot du volume et du nœud (`crictl inspect`, snapshot disque, `kubectl get pod -o yaml`, événements) sur un support protégé avant toute suppression. Faites ensuite un snapshot du nœud ou du volume, supprimez le Pod, révoquez les jetons/Secrets accessibles, mettez à jour l'image et recréez le workload depuis une source saine. Ne réutilisez pas un nœud potentiellement compromis sans le reconstruire.

Vérifiez l'audit après les opérations de quarantaine : la création de la NetworkPolicy doit être journalisée (ou, si elle n'est pas dans les ressources de votre politique, adaptez la politique d'audit pour inclure `networkpolicies`), et le `get pod`/`exec` du Pod reste visible :

```bash
jq -c 'select(.objectRef.resource=="networkpolicies") |
  {user:.user.username,verb:.verb,ns:.objectRef.namespace,name:.objectRef.name,code:.responseStatus.code}' \
  /tmp/audit.log | tail -5 || true
```

### Étape 5 : Immuabilité du système de fichiers

Créez un Pod avec `readOnlyRootFilesystem: true`, puis testez les écritures :

```bash
kubectl apply -f - <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: ro
  namespace: audit-lab
spec:
  securityContext:
    runAsNonRoot: true
    runAsUser: 10001
    runAsGroup: 10001
    seccompProfile:
      type: RuntimeDefault
  containers:
  - name: app
    image: busybox:1.36
    command: ["sh", "-c", "sleep 3600"]
    securityContext:
      allowPrivilegeEscalation: false
      readOnlyRootFilesystem: true
      capabilities:
        drop: ["ALL"]
EOF
kubectl -n audit-lab wait --for=condition=Ready pod/ro --timeout=90s
kubectl -n audit-lab exec ro -- sh -c \
  'touch /tmp/blocked 2>&1 || echo "ecriture rootfs refusee"; touch /dev/shm/ok 2>&1 || true'
kubectl -n audit-lab get pod ro -o jsonpath='{.spec.containers[0].securityContext.readOnlyRootFilesystem}{"\n"}'
```

Sous busybox non-root, l'écriture dans `/tmp` peut échouer pour permission ou pour système de fichiers en lecture seule : lisez le message (`Read-only file system` ou `Permission denied`). Testez les attributs immuables sur l'hôte si votre système de fichiers les supporte (souvent pas dans kind/overlayfs) :

```bash
docker exec "$NODE" sh -c \
  'touch /tmp/immutable-test && chattr +i /tmp/immutable-test && lsattr /tmp/immutable-test; \
   rm -f /tmp/immutable-test || echo "suppression refusee (attendu)"; \
   chattr -i /tmp/immutable-test 2>/dev/null; rm -f /tmp/immutable-test'
```

Si `chattr` échoue avec `Operation not supported` ou une erreur de permission, indiquez que le système de fichiers du lab ne le permet pas et décrivez la vérification attendue sur un ext4/xfs réel (`chattr +i`, `lsattr`, échec de `rm` même avec root). Les attributs immuables sur l'hôte protègent les binaires et configurations critiques ; ils ne remplacent pas un rootfs de conteneur en lecture seule, ni l'audit, ni les journaux centralisés.

### Étape 6 : Chronologie, persistance et rapport d'incident

Recherchez les objets récents et les mécanismes de persistance que l'attaquant aurait pu créer :

```bash
kubectl get pods,deployments,daemonsets,cronjobs,jobs -A \
  --sort-by=.metadata.creationTimestamp | tail -25
kubectl get roles,rolebindings,clusterroles,clusterrolebindings -A \
  --sort-by=.metadata.creationTimestamp | tail -25
kubectl get validatingwebhookconfigurations,mutatingwebhookconfigurations \
  -o custom-columns=NAME:.metadata.name,CREATED:.metadata.creationTimestamp
kubectl get secrets -A --sort-by=.metadata.creationTimestamp | tail -20
kubectl get crd --sort-by=.metadata.creationTimestamp | tail -20
kubectl get events -A --sort-by=.lastTimestamp | tail -40
```

Vérifiez aussi les objets système et l'hôte (clés SSH, unités systemd, binaires, sockets) :

```bash
docker exec "$NODE" sh -c \
  'echo "=== processus"; ps -eo pid,user,comm,args --sort=-pid | head -30; \
   echo "=== sockets"; ss -lntup; \
   echo "=== unités récentes"; systemctl list-units --type=service --state=running --no-pager | head -30; \
   echo "=== clés autorisées"; ls -la /root/.ssh /home/*/.ssh 2>/dev/null'
```

Rédigez un mini-rapport d'incident (même en lab) avec les rubriques suivantes :

1. **Détection** : heure UTC, alerte Falco, événement d'audit (`user.username`, `verb`, `pod`, `sourceIPs`), périmètre initial.
2. **Confinement** : quarantaine réseau, cordon éventuel du nœud, révocation des identités, décision de ne pas supprimer avant collecte.
3. **Preuves** : chemin des fichiers collectés (`/tmp/ir/...`), horodatage, intégrité (hash SHA-256 des fichiers), lacunes de journalisation.
4. **Éradication** : image reconstruite et signée, Pod supprimé, nœud reconstruit, jetons/Secrets tournés, objets persistants supprimés.
5. **Récupération** : redéploiement depuis une source saine, vérifications, surveillance renforcée.
6. **Leçons** : détection ajoutée, règle d'audit/Falco, exception, contrôle préventif manquant, responsabilités.

Commandes utiles pour horodater et hasher les preuves :

```bash
date -u +%Y-%m-%dT%H:%M:%SZ | tee /tmp/ir/collected-at.txt
sha256sum /tmp/ir/* | tee /tmp/ir/SHA256SUMS
```

Citez au moins trois mécanismes de persistance à vérifier : CronJob, DaemonSet, webhook d'admission, RoleBinding/ClusterRoleBinding, Secret/ConfigMap, CRD, unité systemd ou clé SSH sur l'hôte, modification de l'audit ou de Falco. Un Pod compromis peut avoir créé d'autres objets avant sa détection ; la suppression du Pod seul ne suffit pas.

### Nettoyage

```bash
# Retirer les ressources de lab
kubectl delete ns audit-lab legit --ignore-not-found
helm uninstall falco -n falco || true
kubectl delete ns falco --ignore-not-found
# Restaurer éventuellement le manifeste de l'apiserver sans audit (optionnel en lab)
# docker exec "$NODE_CP" cp /root/kube-apiserver.audit.bak /etc/kubernetes/manifests/kube-apiserver.yaml
# kubectl wait --for=condition=Ready pod -n kube-system -l component=kube-apiserver --timeout=180s
```

### Critères de réussite

- [ ] L'audit est actif et les événements clés sont retrouvés dans le journal.
- [ ] Une exécution de shell est détectée par une règle runtime.
- [ ] Les preuves sont collectées avant toute suppression.
- [ ] Le confinement réseau est appliqué et vérifié.
- [ ] La chronologie distingue détection, confinement, éradication et récupération.

## 6.6 Quiz

1. Quels champs du journal d'audit permettent de savoir **qui** a fait **quoi** et avec quel résultat ?
2. Pourquoi `RequestResponse` est-il déconseillé pour les Secrets ?
3. Que se passe-t-il si la politique d'audit ou ses volumes sont mal configurés sur l'apiserver ?
4. Pourquoi Falco ne suffit-il pas à empêcher une attaque ?
5. Pourquoi `kubectl exec` peut-il compromettre une enquête forensique ?
6. Citez quatre mécanismes de persistance d'un attaquant dans un cluster.
7. Pourquoi faut-il sauvegarder l'audit, les logs et les images avant de supprimer un Pod suspect ?
8. Pourquoi un conteneur en lecture seule n'empêche-t-il pas toutes les attaques ?

<details>
<summary>Réponses</summary>

1. `user.username` (et `user.groups`, `impersonatedUser`), `verb`, `objectRef.resource`/`namespace`/`name`, `requestURI`, `sourceIPs`, `stageTimestamp`, `responseStatus.code`. Le contenu dépend du niveau (`Metadata`, `Request`, `RequestResponse`).
2. Il enregistre le corps de la réponse, c'est-à-dire la valeur du Secret en clair, ce qui contredit la protection du secret et peut le diffuser dans les journaux, sauvegardes et SIEM. Utilisez `Metadata` ou `Request` sans réponse.
3. L'apiserver peut échouer à démarrer (fichier de politique introuvable/invalide, volume manquant), rendant le cluster indisponible. Sauvegardez et testez ; vérifiez les logs et l'état du Pod apiserver.
4. Falco observe et alerte ; il ne bloque pas nécessairement l'action et ne couvre pas tout (couches absentes, règles non écrites, contournement, accès direct au nœud). Il faut des contrôles préventifs, un sandbox, des politiques et une réponse automatisée ou humaine.
5. `exec` crée des processus et fichiers, modifie l'état et peut alerter l'attaquant. Il faut privilégier des copies/snapshots, ou analyser une copie hors ligne ; l'exec reste utile pour un premier tri mais doit être documenté.
6. DaemonSet, CronJob, webhook d'admission, ServiceAccount/RoleBinding, Secret, ConfigMap systemd sur l'hôte, image de conteneur piégée, modification de l'audit/Falco, clé SSH ajoutée. Vérifiez aussi les objets créés récemment et les CRD.
7. Ils disparaissent avec le Pod ou le nœud (logs éphémères, état mémoire) et l'attaquant peut les effacer ; sans preuves, pas de chronologie, pas de périmètre, pas d'apprentissage. Le snapshot du disque et les journaux centralisés permettent l'analyse ultérieure.
8. Elle bloque les écritures dans le rootfs du conteneur, mais pas les volumes inscriptibles, les réseaux, les exploits mémoire, l'élévation de privilèges, les appels autorisés par seccomp/capabilities, ni les attaques sur l'hôte. C'est une mesure parmi d'autres.
</details>
<!-- DETAIL:FIN -->
