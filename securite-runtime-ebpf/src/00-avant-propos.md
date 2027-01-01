# Avant-propos : Sécurité runtime & observabilité eBPF

<!-- ESSENTIEL:DEBUT -->
## En bref

Ce cours s'adresse aux **DevOps, DevSecOps, SRE, platform engineers et équipes de sécurité** qui doivent comprendre et exploiter eBPF en production, avec le niveau d'exigence d'un hedge fund : latence maîtrisée, preuve d'audit, détection fiable, réponse graduée et aucun angle mort sur les charges de trading. Il ne se limite pas à lancer quelques one-liners `bpftrace` : il montre comment lire le noyau, choisir un hook, écrire une règle, mesurer son coût, réduire les faux positifs et décider ce qui doit alerter, ce qui doit bloquer et ce qui doit être corrélé plus tard. Le fil rouge tient en une phrase : **eBPF transforme le noyau en capteur programmable ; encore faut-il choisir le bon hook, filtrer au plus près de l'événement, prouver la détection et maîtriser le coût**. Chaque module relie un mécanisme du noyau à une décision d'exploitation et à une preuve que l'on peut présenter en revue de risque ou en incident.

## Parcours du chapitre

- Objectifs pédagogiques
- Public et prérequis
- Avertissement lab : noyau, privilèges et données
- Parcours des 8 modules et 6 TP
- Comment lire ce cours
- Sources de référence
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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

> **Avertissement : laboratoire uniquement**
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
| **1 : Fondations eBPF pour la sécurité et l'observabilité** | Modèle kernel/user, hooks, maps, BTF/CO-RE, vérificateur, privilèges et limites | **TP 1** : BTF, `bpftool`, `bpftrace` sur `execve`/`openat`, mesure de coût, nettoyage |
| **2 : Observabilité runtime sans agent lourd** | Événements noyau, métriques/logs/traces, `bpftrace`/BCC, Hubble/Cilium, overhead, choix des hooks, corrélation | **TP 2** : latence, appels système et flux réseau, preuve par comptage et comparaison de coût |
| **3 : Détection comportementale avec Falco** | Architecture, driver eBPF moderne et ring buffer, règles/macros/listes, priorités, exceptions, tuning, alertes | **TP 3** : Falco sur kind/local, shell dans un conteneur, règle personnalisée, exception légitime, preuve de non-blocage |
| **4 : Tetragon : traçage, politiques et enforcement** | Architecture, `TracingPolicy`, kprobes/LSM, événements, actions, conscience Kubernetes, limites et coût | **TP 4** : politiques exec/fichier/réseau, observation, enforcement sur un processus de test, nettoyage |
| **5 : Cilium, Hubble et sécurité réseau runtime** | Datapath eBPF, politiques L3-L7, visibilité Hubble, DNS, flux, refus et preuves réseau | **TP 5** : observation Hubble, politique réseau, test positif/négatif |
| **6 : Forensique et réponse à incident runtime** | Capture ciblée, chaîne de preuve, corrélation PID/cgroup/k8s, confinement, reconstruction de timeline | **TP 6** : scénario d'intrusion conteneur, collecte, corrélation et compte rendu |
| **7 : Industrialisation, performance et conformité** | Règles versionnées, CI, tests, gestion des exceptions, budget de performance, rétention, DORA/NIS2 | Atelier : revue de règles et budget de coût (pas de TP supplémentaire) |
| **8 : Projet final : plateforme runtime eBPF** | Architecture de détection et d'observabilité, séparation détection/action, exploitation, incident, feuille de route | **Projet final** : conception et preuves (pas de TP supplémentaire) |

**Répartition des TP** : TP 1 au module 1, TP 2 au module 2, TP 3 au module 3, TP 4 au module 4, TP 5 au module 5 et TP 6 au module 6. Les modules 5 à 8 étendent ce socle à Cilium/Hubble, à la détection transverse, à la performance et au projet final. Les corrigés détaillés, l'examen et les annexes se trouvent en fin de parcours.

## Comment lire ce cours

Chaque module commence par `N.0 Comprendre les concepts` avec un encadré `> **Prérequis et vocabulaire**`, un tableau Terme / Définition précise / Piège ou confusion, une analogie et l'enjeu hedge fund. Les sections suivantes détaillent les mécanismes avec des schémas, des tableaux et des blocs « Lecture pas à pas » qui expliquent chaque option d'une commande, d'un YAML ou d'un programme C, la sortie attendue et le piège associé. Les encadrés `> **En production / hedge fund**`, `> **Erreur de débutant**` et `> **À savoir expliquer**` signalent les points qui reviennent en revue et en entretien. Chaque module se termine par un quiz de cinq questions avec réponses argumentées repliées.

> **À savoir expliquer**
> « Pourquoi eBPF est-il plus adapté qu'un agent qui s'attache en `ptrace` à chaque processus ? » Parce que le programme eBPF s'exécute dans le noyau, au point d'événement, sans arrêter le processus cible ; le filtrage et l'agrégation se font avant le passage vers l'espace utilisateur, et un même agent couvre processus, fichiers, réseau et appels système. Le coût n'est pas nul pour autant : il dépend du hook, de la fréquence et de ce que l'on décide de remonter.

> **En production / hedge fund**
> Un hedge fund ne peut pas accepter un agent de sécurité qui ajoute une variance incontrôlée au chemin critique d'un moteur de trading. La question n'est pas « eBPF est-il rapide ? » mais « quel est le surcoût mesuré sur notre charge, à quelle fréquence, avec quelle perte d'événements, et quelle preuve gardons-nous ? ». Ce cours vous entraîne à répondre avec des chiffres et des tests négatifs, pas avec des affirmations.

## Sources de référence

Les sources ci-dessous sont les références à privilégier ; les versions et les noms d'options évoluent, vérifiez la documentation de la version installée dans votre environnement.

- eBPF, site de référence et cartographie de l'écosystème : https://ebpf.io/ ; livre *BPF Performance Tools* (Brendan Gregg) pour les outils d'observabilité.
- Documentation du noyau Linux : BPF : https://docs.kernel.org/bpf/ ; `bpf(2)` : https://man7.org/linux/man-pages/man2/bpf.2.html ; verifier : https://docs.kernel.org/bpf/verifier.html ; BTF : https://docs.kernel.org/bpf/btf.html ; CO-RE : https://docs.kernel.org/bpf/libbpf/ ; BPF LSM : https://docs.kernel.org/bpf/prog_lsm.html.
- Guide de référence BPF et XDP (Cilium) : https://docs.cilium.io/en/stable/reference-guides/bpf/ ; `bpftool` : https://github.com/libbpf/bpftool ; libbpf : https://libbpf.readthedocs.io/.
- `bpftrace`, référence du langage et des probes : https://bpftrace.org/docs/ ; dépôt : https://github.com/bpftrace/bpftrace.
- BCC, outils et tutoriels : https://github.com/iovisor/bcc ; liste des outils : https://github.com/iovisor/bcc/blob/master/docs/tools.md.
- Falco, documentation : https://falco.org/docs/ ; drivers et probe eBPF moderne : https://falco.org/docs/concepts/event-sources/kernel/ ; règles : https://falco.org/docs/concepts/rules/ ; exceptions : https://falco.org/docs/concepts/rules/exceptions/ ; chart Helm : https://github.com/falcosecurity/charts/tree/master/charts/falco ; Falcosidekick : https://github.com/falcosecurity/falcosidekick ; Falco Talon : https://github.com/falcosecurity/falco-talon.
- Tetragon, documentation : https://tetragon.io/docs/ ; `TracingPolicy` : https://tetragon.io/docs/concepts/tracing-policy/ ; sélecteurs et actions : https://tetragon.io/docs/concepts/tracing-policy/selectors/ ; enforcement : https://tetragon.io/docs/concepts/enforcement/ ; exemples : https://github.com/cilium/tetragon/tree/main/examples/tracingpolicy.
- Cilium et Hubble, documentation : https://docs.cilium.io/ ; Hubble : https://docs.cilium.io/en/stable/observability/hubble/.
- Kubernetes, sécurité des pods et runtime : https://kubernetes.io/docs/concepts/security/ ; Pod Security Standards : https://kubernetes.io/docs/concepts/security/pod-security-standards/.
- MITRE ATT&CK, conteneurs : https://attack.mitre.org/matrices/enterprise/containers/ ; NIST SP 800-61 (réponse à incident) : https://csrc.nist.gov/pubs/sp/800/61/r3/final ; NIST SP 800-190 (sécurité des conteneurs) : https://csrc.nist.gov/pubs/sp/800/190/final.
- DORA, règlement (UE) 2022/2554 : https://www.eiopa.europa.eu/digital-operational-resilience-act-dora_en ; NIS2, directive (UE) 2022/2555 : https://digital-strategy.ec.europa.eu/en/policies/nis2-directive.
<!-- DETAIL:FIN -->
