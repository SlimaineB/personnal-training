# Annexe C : Bibliographie et sources primaires

<!-- ESSENTIEL:DEBUT -->
## En bref

Cette annexe regroupe les sources officielles à privilégier pour approfondir le cours et vérifier les comportements avant un TP ou un déploiement. Les URL pointent vers des domaines et des chemins stables connus à la rédaction ; les versions, les noms d'options et les formats d'événements évoluent : consultez la documentation de la version installée et notez-la dans vos rapports.

## Parcours du chapitre

- C.1 eBPF, noyau Linux et outils bas niveau
- C.2 Cilium, Tetragon et Hubble
- C.3 Falco et réponse
- C.4 Kubernetes, conteneurs et sécurité de la plateforme
- C.5 Menaces, conformité et référentiels
- C.6 Sources complémentaires utiles
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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
| `bpftrace`, documentation | https://bpftrace.org/docs/ | Langage de sondes, variables intégrées, fonctions d'agrégation, exemples. |
| `bpftrace`, dépôt | https://github.com/bpftrace/bpftrace | Notes de version, compatibilité des sondes, exemples et tests. |
| BCC, dépôt | https://github.com/iovisor/bcc | Outils, tutoriels, bibliothèque et dépendances selon les distributions. |
| BCC, liste des outils | https://github.com/iovisor/bcc/blob/master/docs/tools.md | Description des outils `execsnoop`, `opensnoop`, `runqlat`, `tcpconnect`, etc. |

## C.2 Cilium, Tetragon et Hubble

| Sujet | Source primaire | Usage dans le cours |
|---|---|---|
| Cilium, documentation | https://docs.cilium.io/ | Installation, datapath, politiques, identités, chiffrement, observabilité. |
| Cilium, guide BPF | https://docs.cilium.io/en/stable/reference-guides/bpf/ | Cartographie des programmes eBPF utilisés par Cilium et référence technique. |
| Cilium : Hubble | https://docs.cilium.io/en/stable/observability/hubble/ | Activation, CLI, API, export des flux et métriques. |
| Cilium, dépôt | https://github.com/cilium/cilium | Code source, notes de version, compatibilités Kubernetes et noyau. |
| Hubble, dépôt | https://github.com/cilium/hubble | CLI Hubble, API et évolutions du format des flux. |
| Tetragon, documentation | https://tetragon.io/docs/ | Installation, architecture, événements, politiques et exploitation. |
| Tetragon : `TracingPolicy` | https://tetragon.io/docs/concepts/tracing-policy/ | Structure des politiques, hooks, arguments et sémantique. |
| Tetragon, sélecteurs | https://tetragon.io/docs/concepts/tracing-policy/selectors/ | `matchArgs`, `matchBinaries`, `matchPIDs`, `matchWorkloads`, etc. |
| Tetragon, enforcement | https://tetragon.io/docs/concepts/enforcement/ | Actions `Sigkill`, `Signal`, `Override`, limites et prérequis noyau. |
| Tetragon, dépôt | https://github.com/cilium/tetragon | Code source, versions, changelog et exemples. |
| Tetragon, exemples de politiques | https://github.com/cilium/tetragon/tree/main/examples/tracingpolicy | Modèles officiels, y compris observation, fichier, réseau et enforcement. |

## C.3 Falco et réponse

| Sujet | Source primaire | Usage dans le cours |
|---|---|---|
| Falco, documentation | https://falco.org/docs/ | Installation, configuration, règles, sorties et métriques. |
| Falco, sources d'événements noyau | https://falco.org/docs/concepts/event-sources/kernel/ | Drivers `modern_ebpf`, `kmod`, `auto`, prérequis BTF et noyau. |
| Falco, règles | https://falco.org/docs/concepts/rules/ | Syntaxe des règles, conditions, sorties, priorités et chargement. |
| Falco, exceptions | https://falco.org/docs/concepts/rules/exceptions/ | Blocs `exceptions`, `fields`, `comps`, `values`, surcharges et bonnes pratiques. |
| Falco, dépôt | https://github.com/falcosecurity/falco | Code source, notes de version, ruleset par défaut et changelog. |
| Charts Falco | https://github.com/falcosecurity/charts/tree/master/charts/falco | Valeurs Helm, `customRules`, `driver.kind`, `tty`, ressources et métriques. |
| Falcosidekick | https://github.com/falcosecurity/falcosidekick | Routage des alertes vers les systèmes externes et intégrations. |
| Falco Talon | https://github.com/falcosecurity/falco-talon | Réponse automatisée à partir des alertes ; périmètre et limites. |

## C.4 Kubernetes, conteneurs et sécurité de la plateforme

| Sujet | Source primaire | Usage dans le cours |
|---|---|---|
| Kubernetes, sécurité | https://kubernetes.io/docs/concepts/security/ | Vue d'ensemble de la sécurité des pods, du cluster et des menaces. |
| Kubernetes : Pod Security Standards | https://kubernetes.io/docs/concepts/security/pod-security-standards/ | Profils `privileged`, `baseline`, `restricted` et labels de namespace. |
| Kubernetes : NetworkPolicy | https://kubernetes.io/docs/concepts/services-networking/network-policies/ | Modèle L3/L4 standard, sélecteurs de pods et namespaces, limites. |
| Kubernetes : Security Context | https://kubernetes.io/docs/tasks/configure-pod-container/security-context/ | Capacités, utilisateur, seccomp et options de sécurité des conteneurs. |
| Kubernetes : RBAC | https://kubernetes.io/docs/reference/access-authn-authz/rbac/ | Roles, ClusterRoles, bindings et bonnes pratiques de moindre privilège. |
| Kubernetes, documentation | https://kubernetes.io/docs/ | Point d'entrée pour l'audit, l'admission, les Services et les workloads. |
| kind | https://kind.sigs.k8s.io/ | Clusters Kubernetes de laboratoire, configuration réseau et nœuds. |
| Helm, documentation | https://helm.sh/docs/ | Installation, valeurs, historique et rollback des charts. |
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
| SPIFFE, spécification et dépôt | https://github.com/spiffe/spiffe | Standards, spécifications et exemples. |
| SPIRE | https://github.com/spiffe/spire | Implémentation de référence pour la délivrance de SVID. |
| OpenTelemetry, documentation | https://opentelemetry.io/docs/ | Collecte, transformation et export des métriques, traces et logs. |
| OpenTelemetry Collector | https://opentelemetry.io/docs/collector/ | Pipelines, processeurs, files et export. |
| OpenTelemetry Collector, dépôt | https://github.com/open-telemetry/opentelemetry-collector | Code source, versions et composants. |
| Prometheus, documentation | https://prometheus.io/docs/ | Métriques, requêtes PromQL, alerting et rétention. |

## C.5 Menaces, conformité et référentiels

| Sujet | Source primaire | Usage dans le cours |
|---|---|---|
| MITRE ATT&CK | https://attack.mitre.org/ | Base de tactiques et techniques, matrice Entreprise et conteneurs. |
| MITRE ATT&CK, conteneurs | https://attack.mitre.org/matrices/enterprise/containers/ | Cartographie des techniques spécifiques aux conteneurs. |
| NIST SP 800-61 Rev. 3 | https://csrc.nist.gov/pubs/sp/800/61/r3/final | Gestion des incidents, préparation, détection, réponse et amélioration. |
| NIST SP 800-190 | https://csrc.nist.gov/pubs/sp/800/190/final | Sécurité des systèmes de conteneurs et recommandations. |
| CNCF | https://www.cncf.io/ | Fondation hébergeant Cilium, Falco, Tetragon et de nombreux projets cloud native. |
| CNCF, projets | https://www.cncf.io/projects/ | Statut, maturité et périmètre des projets. |
| CNCF Landscape | https://landscape.cncf.io/ | Cartographie de l'écosystème ; utile pour situer les outils. |
| DORA : EIOPA | https://www.eiopa.europa.eu/digital-operational-resilience-act-dora_en | Présentation du règlement sur la résilience opérationnelle numérique. |
| DORA, texte officiel | https://eur-lex.europa.eu/eli/reg/2022/2554/oj | Règlement (UE) 2022/2554, à lire avec les actes délégués et normes techniques applicables. |
| NIS2 : Commission européenne | https://digital-strategy.ec.europa.eu/en/policies/nis2-directive | Présentation de la directive NIS2 et de sa mise en oeuvre. |
| NIS2, texte officiel | https://eur-lex.europa.eu/eli/dir/2022/2555/oj | Directive (UE) 2022/2555. |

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
<!-- DETAIL:FIN -->
