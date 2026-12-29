# Version condensée — Sécurité runtime & observabilité eBPF

Lecture 5 minutes. Chaque idée renvoie à la section complète correspondante.

## L'essentiel en 7 idées

### 1. eBPF et hooks
eBPF (extended Berkeley Packet Filter) est un capteur programmable du noyau Linux : il exécute des programmes vérifiés puis compilés à la volée en code natif (JIT, Just-In-Time). Le programme s'attache à un hook (point d'ancrage) — tracepoint (événement stable), kprobe (appel noyau), uprobe (fonction utilisateur) ou LSM (Linux Security Module, module de sécurité) — et un hook chaud s'exécute à chaque occurrence, même si le filtre rejette : le coût dépend du hook et de la fréquence.

[Approfondir : Hooks eBPF →](cours-complet.html#13-hooks-ou-brancher-avec-quel-compromis)

### 2. BTF, CO-RE et verifier
Le BTF (BPF Type Format) décrit les types du noyau, et CO-RE (Compile Once, Run Everywhere) réécrit les offsets pour qu'un même programme s'adapte à plusieurs noyaux. Le verifier contrôle la sûreté mémoire et les pointeurs avant chargement. Ni CO-RE ni le verifier ne garantissent que la règle est juste ou que le symbole existe encore : testez le chargement sur le noyau réel de chaque serveur.

[Approfondir : BTF et CO-RE →](cours-complet.html#15-btf-et-co-re-portabilite-des-programmes)

### 3. Maps, ring buffer et pertes silencieuses
Les maps sont des tables en mémoire partagées entre le noyau et l'espace utilisateur, et le ring buffer est un tampon circulaire qui transporte les événements vers l'agent. Si l'agent exporte plus lentement que le noyau ne produit — maps par cœur (per-CPU) saturées ou LRU (Least Recently Used, éviction du moins récent) —, le trop-plein disparaît sans erreur. Une alerte absente ne prouve pas une activité absente : surveillez les drops et préférez les compteurs agrégés au `printf`.

[Approfondir : Pertes d'événements →](cours-complet.html#72-ring-buffer-pertes-devenements-et-dimensionnement)

### 4. Identifiants stables et corrélation
Un PID (Process Identifier) dépend du namespace Kubernetes (espace de noms isolé) et peut être recyclé, tandis que `comm` est un nom tronqué et modifiable ; pour relier un événement à un pod, utilisez le cgroup (groupe de contrôle Linux), l'identifiant de conteneur et le pod UID (identifiant unique du pod). Corrélez en UTC (temps universel coordonné), mesurez le p99 (99e percentile) et agrégez par service pour éviter la cardinalité (trop de séries).

[Approfondir : Identifiants stables →](cours-complet.html#25-correlation-relier-noyau-conteneur-et-application)

### 5. Falco : détecter sans bloquer
Falco est un agent de détection runtime (à l'exécution) qui évalue des règles au format YAML (texte structuré) sur les événements noyau (fichiers, appels système, processus) et alerte sans bloquer ; son module `modern_ebpf` exige BTF et un noyau récent. Une exception est un trou de détection documenté, étroit, nommé et testé avec un cas voisin. Désactiver une règle au premier faux positif crée un angle mort permanent, et Falco ne remplace pas un mécanisme de blocage.

[Approfondir : Règles Falco →](cours-complet.html#32-regles-macros-listes-priorites-et-exceptions)

### 6. Tetragon : observer puis agir
Tetragon observe puis peut agir dans le noyau via une TracingPolicy, une politique qui associe hooks, sélecteurs et action : Post (observer), Sigkill (tuer), Signal (envoyer un signal) ou Override (remplacer un résultat). Plusieurs sélecteurs se combinent en OR (ou logique), et les filtres d'un même sélecteur en AND (et logique). Post n'arrête rien et Sigkill n'annule pas une opération commencée : commencez en observation, avec un ciblage étroit, avant de bloquer.

[Approfondir : Actions Tetragon →](cours-complet.html#43-actions-observer-tuer-signaler-remplacer)

### 7. Cilium : le réseau par identité
Cilium transforme le réseau Kubernetes en contrôle par identité issue des labels (étiquettes), pas par l'adresse IP (Internet Protocol) ; une politique qui sélectionne un endpoint (point de terminaison) en ingress (entrant) ou egress (sortant) bascule cette direction en allow-list (liste blanche). Une CiliumNetworkPolicy (CNP) n'autorise que les destinations listées, et les politiques s'unionnent. DNS (Domain Name System), L7 (couche applicative), chiffrement réseau (WireGuard, IPsec) et mTLS (mutual TLS, TLS mutuel) applicatif restent des couches distinctes : une règle DNS n'autorise pas l'IP résolue.

[Approfondir : Politiques Cilium →](cours-complet.html#52-identites-et-politiques-l3l4)

## Les 5 pièges à éviter

- kprobe global sur `vfs_read` : CPU (processeur) et événements explosent ; préférez un tracepoint ciblé ou un filtre cgroup.
- Croire eBPF gratuit ou ignorer les drops : mesurez hook, fréquence, p99 et pertes, avec un SLO (Service Level Objective, objectif de service).
- Confondre Falco et blocage, ou désactiver une règle au premier faux positif : Tetragon, LSM ou politique réseau appliquent ; exception étroite et testée.
- Lancer `Sigkill` sur tout le cluster : commencez par `Post`, limitez au namespace et au chemin exact.
- Corréler par PID seul ou supprimer le pod avant les preuves : utilisez cgroup, pod UID et UTC ; quarantaine, collecte, hash.

## Si vous ne retenez que cinq choses

- eBPF est un capteur noyau programmable, pas une sécurité gratuite : le coût dépend du hook et de la fréquence.
- Une alerte absente ne prouve rien sans mesure des drops et de la santé de l'agent.
- Falco détecte, Tetragon et LSM appliquent, Cilium contrôle le réseau par labels.
- Une politique ou une exception se teste par cas positif, cas négatif et cas voisin.
- Préserver avant de supprimer, confiner avant de remédier, corréler par identité stable.
