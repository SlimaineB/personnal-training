# Module 8 — Dimensionner, exploiter, sécuriser et auditer

> [← Module 7](08-module-7-conteneurs-kubernetes.md) · [Index](README.md) · [Examen final →](10-examen-final.md)

## 📖 Leçon du jour

Tu vas transformer tout ce que tu as appris en **décisions d'ingénieur** : construire un budget mémoire chiffré, choisir `high`/`max`/`low`/`min`, poser des alertes qui ne pleurent pas pour rien, diagnostiquer un incident sans perdre les preuves, et auditer la sécurité mémoire. À la fin, tu produiras le **TP 6** : un rapport reproductible avec un dimensionnement multi-tenant justifié.

**Durée** : 4 h · **Prérequis** : modules 1 à 7 · **TP associé** : TP 6 (audit mémoire et dimensionnement).

---

## 🏗️ L'analogie du prof : l'architecte et le gardien de l'immeuble

Tu es l'**architecte** d'un immeuble (un nœud Kubernetes) et tu dois attribuer des appartements (les pods).

- Le **working set**, c'est ce qui doit rester dans l'appartement pour qu'il soit **habitable** : les meubles, les habitants, l'eau courante. On ne peut pas les mettre à la cave sans dégrader la vie.
- Le **page cache**, ce sont les **cartons de souvenirs** que le locataire garde près de lui : utiles, parfois indispensables au confort, mais qu'on peut descendre à la cave si un voisin a besoin de place. Les compter comme des meubles, c'est surdimensionner ; les ignorer complètement, c'est accepter que le locataire perde du temps à chaque fois qu'il en a besoin.
- La **limite `memory.max`** est le **plafond de l'appartement** : au-delà, le gardien (le noyau) fait du rangement, puis expulse quelqu'un.
- **`memory.high`** est un **avertisseur** : avant le plafond, il demande de ranger et ralentit le rythme. Mal réglé, il transforme la vie en enfer sans jamais expulser personne.
- La **request**, c'est ce que tu déclares au **bureau de logement** pour qu'il te réserve une place dans l'immeuble. Si tu triches à la baisse pour caser plus de monde, l'immeuble finit en surpopulation.
- Les **alertes** sont les **capteurs de fumée** : un capteur qui hurle dès que la pièce est « à 80 % de meubles » sans distinguer les cartons des habitants est inutilisable. Il faut capter la **pression réelle**, la **vitesse de croissance** et les **expulsions**.

---

## 8.1 Construire un budget mémoire

### 8.1.1 Partir du working set, pas d'une moyenne

Un budget crédible commence par une **mesure sous charge**, pas par un RSS moyen ni par « le pic de la semaine dernière + 20 % ». Pour chaque service, remplis ce tableau :

| Poste | Source de mesure | Traitement | Marge |
|---|---|---|---|
| **Anonyme privé** (tas, piles, buffers) | `memory.stat: anon`, `smaps_rollup`, RSS/USS | non récupérable sans swap | pic soutenu + 10 à 30 % selon la variance |
| **Anonyme partagé / shmem** | `shmem`, `/dev/shm`, `emptyDir{medium: Memory}` | swappable si autorisé, sinon non récupérable | selon l'usage réel, borné par `sizeLimit` |
| **Page cache utile** | `file` moins `shmem`, taux de réutilisation | récupérable, mais utile aux performances | à inclure si le débit en dépend |
| **Page cache sale** | `file_dirty`, `file_writeback` | peut bloquer le reclaim | marge I/O + limite de writeback |
| **Noyau attribué** | `slab`, `sock`, `pagetables`, `kernel_stack` | partiellement récupérable | souvent sous-estimé : 20 à 50 Mio ou plus |
| **Huge pages** | `hugetlb`, THP, `HugetlbPages` | pré-réservé, non récupérable | pool à dimensionner à part |
| **Pic de rafale** | test de charge, replay, benchmark | ponctuel mais corrélé | marge explicite ou limite adaptée |
| **Pic de traitement** | batch, import, indexation, sauvegarde | fenêtre dédiée | limite dédiée ou streaming |
| **Fragmentation / compaction** | `compact_stall`, `compact_fail`, `thp_fault_fallback` | coût CPU/latence | stratégie THP/hugetlb |

**Trois règles d'or** :

1. Le **working set** (anon + cache actif + shmem + noyau attribué) est la base du dimensionnement.
2. Le **page cache inactif** est récupérable, mais s'il est essentiel au débit, son éviction coûte des performances : c'est une décision à documenter.
3. `memory.max` se place **au-dessus du pic soutenu**, pas au ras du pic ; `memory.high` se place **entre le régime soutenu et `max`**.

### 8.1.2 Exemple chiffré complet : du working set au budget du pod

Service web : **400 Mio** d'anonyme en régime, **pic de rafale à 700 Mio**, **200 Mio** de page cache utile à la latence, **40 Mio** de shmem, **30 Mio** de noyau attribué, plus un **sidecar** de 80 Mio. On applique 20 % de marge sur le pic et 10 % sur la request.

| Poste | Calcul | Valeur |
|---|---|---:|
| Working set de régime du conteneur principal | 400 + 200 + 40 + 30 | 670 Mio |
| Pic du conteneur principal | 700 + 200 + 40 + 30 | 970 Mio |
| **Limite conteneur principal** | 970 × 1,20 = 1 164 → arrondi | **1 200 Mio** |
| **Request conteneur principal** | 670 × 1,10 = 737 → arrondi | **750 Mio** |
| Limite du sidecar | donnée d'entrée | 80 Mio |
| **Limite du pod** | 1 200 + 80 | **1 280 Mio** |
| **Request du pod** | 750 + 80 | **830 Mio** |
| `memory.high` du conteneur principal | entre pic soutenu et `max` | **900–1 000 Mio** |
| `memory.swap.max` | pas de swap si la latence ne le tolère pas | **0** (à assumer) |

**Lecture de chaque choix** :

- **Pourquoi 1 200 Mio et pas 970 ?** Parce que 970 est le pic *déjà observé*, nécessairement incomplet : un déploiement, un cache plus chaud ou une requête plus lourde peut ajouter 20 %. Sans marge, le premier imprévu tue.
- **Pourquoi la request inclut-elle le cache utile ?** Parce que si on l'exclut, on déclare au scheduler un besoin de 480 Mio (400 + 40 + 30 × 1,1 ≈ 517) alors que le service a besoin de ce cache pour tenir son débit. On sous-estime alors la capacité et on surcharge le nœud.
- **Pourquoi `high` autour de 900–1 000 Mio ?** Au-dessus du working set de régime (670) et du pic courant, mais sous `max` (1 200) : le service commence à être freiné et à rendre du cache avant d'atteindre le plafond dur. À 800 Mio, il serait throttlé en permanence.
- **Pourquoi séparer le sidecar ?** Parce qu'il a son propre cgroup et sa propre limite. La limite du pod n'est pas une limite de conteneur : on additionne les deux seulement pour la capacité du pod et du nœud.

> ⚠️ **Le piège du cache compté deux fois** : si le working set « anon » contient déjà une partie du cache applicatif (les buffers vivants du processus), ne la rajoute pas une seconde dans la ligne « cache utile ». Le cache applicatif (anonyme) et le page cache (fichier) sont deux choses différentes ; une ligne « cache » doit désigner uniquement le page cache non compté ailleurs.

### 8.1.3 Overcommit, `high`, `max` et marge de nœud

L'**overcommit des limites est normal** : sur un nœud de 8 Gio, des pods peuvent totaliser 12 Gio de limites si leurs pics ne sont pas simultanés. Mais l'overcommit n'est pas magique ; il devient dangereux quand :

- les pics sont **corrélés** : tous les pods traitent le même lot à la même heure, un déploiement recharge tous les caches, un DaemonSet grossit ;
- la somme des **requests** remplit déjà le nœud : le moindre dépassement ne laisse aucune marge de reclaim ;
- les **sidecars, DaemonSets, la mémoire noyau et les réservations système** ne sont pas comptés.

Vérifie donc **séparément** trois choses :

| Question | Indicateur | Unité de décision |
|---|---|---|
| Le scheduler peut-il placer le pod ? | somme des `requests` + `allocatable` | par nœud |
| Les pics tiennent-ils simultanément ? | somme des `limits`, scénario de pic corrélé, capacité réelle | par nœud |
| Le service est-il protégé et alerté ? | working set / limite, PSI, `memory.events`, `memory.peak` | par conteneur et par pod |

```mermaid
flowchart TD
    W["Working set mesuré<br/>sur un cycle complet"] --> P["Pic soutenu<br/>+ variance"]
    P --> C["Ajouter cache utile,<br/>shmem, noyau"]
    C --> M["memory.max = pic × marge<br/>(ex. 1,20)"]
    W --> R["Request = régime × 1,10<br/>(planification)"]
    M --> H["memory.high entre<br/>régime et max"]
    R --> N["Vérifier le nœud :<br/>requests + réservations<br/>+ DaemonSets"]
    M --> N
    N --> T["Tester : rafale, OOM,<br/>éviction, rollback"]
    T -->|"alertes/PSI anormaux"| W
    style W fill:#e8f1fb,stroke:#1d4ed8
    style M fill:#e8f7f1,stroke:#047857
    style R fill:#fff7e8,stroke:#9a5b06
    style H fill:#f3e8ff,stroke:#6b21a8
    style T fill:#fdecec,stroke:#b91c1c
```

📐 **[Schéma : décomposition d'un budget mémoire et seuils d'alerte](diagrams/budget-alertes.svg)**

### 8.1.4 Choisir les limites sans se tromper

| Réglage | Bon placement | Erreur classique | Conséquence |
|---|---|---|---|
| `memory.max` | pic soutenu + marge | au ras du pic, ou à la somme des pics | OOM au premier imprévu |
| `memory.high` | au-dessus du régime, sous `max` (souvent 80–90 % de `max`) | sous le working set normal | throttling permanent, latence dégradée |
| `memory.low` | charges importantes non critiques | croire que c'est une garantie absolue | protection qui cède sous forte pression |
| `memory.min` | charges critiques, somme des `min` ≤ RAM garantie | additionner des `min` > RAM réelle | pression/OOM malgré les protections |
| `memory.swap.max` | `0` si latence intolérable, sinon dimensionné | croire que `0` évite les problèmes | OOM plus précoce, aucune soupape |
| `memory.oom.group` | `1` sur les conteneurs/pods | laisser un sidecar survivre seul | pod incohérent, redémarrages partiels |
| Requests | régime réel (+ cache utile) | sous-estimer pour « caser plus de pods » | nœud en pression, évictions |
| `sizeLimit` tmpfs | besoin réel de `/dev/shm` / `emptyDir` | laisser la valeur par défaut | OOM ou `ENOSPC` surprise |

> ⚠️ **`high` n'est pas une limite dure** : il ralentit et déclenche du reclaim, mais un service qui continue de croître atteindra quand même `max` et pourra être tué. Et `high` n'est utile que si tu **mesures** son effet : `memory.events high`, PSI et latence p99.

---

## 8.2 Alertes, supervision et capacity planning

### 8.2.1 Quatre signaux, quatre questions différentes

Une alerte « mémoire > 80 % » est presque toujours mauvaise : elle mélange le cache récupérable, la pression réelle et la fuite lente. Sépare les signaux :

| Signal | Question à laquelle il répond | Où le lire | Piège |
|---|---|---|---|
| **Working set / limite** | « Le service approche-t-il de son plafond ? » | `container_memory_working_set_bytes / container_spec_memory_limit_bytes` | ne pas utiliser `memory.current` seul (cache inclus) |
| **PSI `some` / `full`** | « Les tâches perdent-elles du temps à attendre la mémoire ? » | `memory.pressure` (cgroup), `/proc/pressure/memory` (nœud) | `full` peut être nul par cgroup alors que le nœud souffre |
| **`memory.events`** | « Le noyau a-t-il déjà dû intervenir ? » | `high`, `max`, `oom`, `oom_kill`, `oom_group_kill` | compteurs **cumulatifs** : lire en delta, cgroups recréés = remise à zéro |
| **Dérive du working set** | « Le service fuit-il ou grossit-il ? » | p95/p99 sur 7/30 jours, tendance, corrélation charge | une hausse de charge explique une hausse de mémoire ; pas une fuite |
| **Marge du nœud** | « Peut-on encore évincer sans casser un service ? » | `MemAvailable`, working sets agrégés + réservations + DaemonSets vs `allocatable` | `kubectl top node` est échantillonné et incomplet |

**Exemples de lecture** :

- `usage = 85 %`, `working set = 40 %`, PSI nul → **sain** : le cache fait son travail.
- `usage = 60 %`, PSI `some` élevé, `high` et `max` qui montent → **le service souffre déjà** malgré une occupation modérée.
- `working set / limite = 0,92` stable mais `oom_kill` a augmenté il y a 5 minutes → **incident aigu** : alerter et regarder les courbes.
- `working set` en hausse de 8 % par heure à charge constante → **fuite probable** : ticket, profilage heap, pas de redémarrage reflexe.

### 8.2.2 Écrire une politique d'alerte lisible

Une bonne alerte **nomme le service, le pod, la version, le nœud et le runbook**, et combine plusieurs conditions pour éviter les allers-retours :

```text
Alerte PAGE (incident) :
  working_set / limite > 0,90 pendant 5 min
  OU PSI some > 0,20 pendant 10 min
  OU augmentation de oom_kill sur 5 min
  OU nœud : MemoryPressure = true / Evicted récent

Alerte TICKET (dérive) :
  working set en hausse > 10 %/h pendant 6 h à charge constante
  OU ratio working set / limite > 0,75 sur 7 jours
  OU croissance monotone de memory.current non expliquée par la charge
```

**Règles pratiques** :

1. Utilise des **deltas** (`increase()`/`delta()`) sur les compteurs monotones, jamais la valeur absolue.
2. Combine un **seuil** et une **durée** (`for: 5m`) pour éviter le bruit ; ajoute un second seuil de confirmation pour les cas graves.
3. Alerte sur le **working set**, le **PSI**, les **événements** et la **dérive** ; pas sur l'occupation brute.
4. Ajoute une alerte sur la **marge du nœud** et sur `MemoryPressure`/`Evicted` : un pod peut mourir sans avoir atteint sa limite.
5. **Teste chaque alerte** par injection de charge ou de pression dans un environnement de test. Une règle qui ne s'est jamais déclenchée n'est pas un garde-fou, c'est une hypothèse.
6. **Documente la formule** dans le tableau de bord : `container_memory_working_set_bytes` et `container_memory_usage_bytes` ne comptent pas la même chose ; les conteneurs `POD` (pause) et les sidecars sont parfois inclus ou exclus selon la requête. Vérifie sur un pod connu.

### 8.2.3 Capacity planning : anticiper, pas subir

Pour chaque service, suis :

- le **working set p95/p99** sur 7 et 30 jours, et le **pic maximum** ;
- la **composition** : `anon`, `file`, `shmem`, `slab`, `hugetlb` — une croissance d'`anon` n'a pas le même sens qu'une croissance de `file` ;
- la **croissance liée aux données** : cache, index, sessions, files d'attente ;
- le **ratio working set / limite** et sa **vitesse** de croissance ;
- par nœud : requests, limites, working sets agrégés, DaemonSets, réservations, évictions, PSI ;
- les **événements de cycle de vie** : déploiements, batchs, sauvegardes, montées de version.

**Règle de capacité** : ajoute de la capacité (ou réduis le working set) **avant** que le ratio working set/limite ou le PSI ne devienne critique. Un nœud dont les requests sont à 90 % n'a plus de marge pour absorber un pic ; un nœud dont les limites sont à 150 % peut tenir si les pics ne sont pas corrélés, mais c'est une hypothèse à tester, pas une certitude.

```mermaid
flowchart LR
    A["Signal observé"] --> B{"PSI some/full<br/>élevé ?"}
    B -- "non" --> C{"working set /<br/>limite > 0,9 ?"}
    B -- "oui" --> D{"Cgroup ou nœud ?"}
    C -- "non" --> E["Surveiller<br/>la dérive"]
    C -- "oui" --> F["Alerte PAGE :<br/>pic ou fuite ?"]
    D -- "cgroup" --> G["Limite, swap,<br/>shmem, compaction"]
    D -- "nœud" --> H["DaemonSets, noyau,<br/>réservations, voisins"]
    F --> I["Collecter avant<br/>redémarrage"]
    G --> I
    H --> I
    style B fill:#e8f1fb,stroke:#1d4ed8
    style F fill:#fdecec,stroke:#b91c1c
    style G fill:#fff7e8,stroke:#9a5b06
    style H fill:#fff7e8,stroke:#9a5b06
    style E fill:#e8f7f1,stroke:#047857
```

---

## 8.3 Exploitation, incidents et sécurité mémoire

### 8.3.1 Gérer les changements : mesurer, documenter, pouvoir revenir

Toute modification de limite, de configuration noyau, de swap, de THP, de KSM ou de `/dev/shm` doit être **testée, mesurée et réversible**. Versionne les manifestes et les paramètres (GitOps, Helm, Ansible), note la valeur initiale et la raison du changement.

| Paramètre | Test (machine de test uniquement) | Rollback |
|---|---|---|
| `vm.swappiness` | `sysctl -w vm.swappiness=10` | réécrire la valeur initiale : `sysctl -w vm.swappiness=60` (ou celle relevée) |
| THP `enabled` | `echo madvise > /sys/kernel/mm/transparent_hugepage/enabled` | réécrire le mode initial (`always`, `madvise` ou `never`) |
| `vm.nr_hugepages` | `sysctl -w vm.nr_hugepages=128` | `sysctl -w vm.nr_hugepages=0` après libération des mappings |
| KSM | `echo 0 > /sys/kernel/mm/ksm/run` | réécrire la valeur initiale de `run` |
| `memory.high` d'un cgroup | `echo 900M > memory.high` | `echo max > memory.high` (ou valeur précédente) |
| Limite Kubernetes | appliquer le manifeste modifié sur un namespace de test | `kubectl rollout undo deployment/<nom>` ou réappliquer l'ancien manifeste |

**Interdits en production sans procédure exceptionnelle** : `echo 3 > /proc/sys/vm/drop_caches`, `echo 1 > /proc/sys/vm/overcommit_memory` « pour que ça passe », suppression de `memory.max`, désactivation du swap pour « gagner de la place », `echo 0 > /sys/kernel/mm/ksm/run` sur un nœud dont dépend la densité, redimensionnement massif d'un pool hugetlb à chaud.

### 8.3.2 Runbook d'incident mémoire

Un incident se joue en **quatre temps** : détecter, collecter, comprendre, corriger. Le plus fréquent est de sauter l'étape « collecter » en redémarrant, et de perdre à jamais la preuve.

**1. Détecter et qualifier**

- `kubectl get pod -w`, `kubectl describe pod`, événements : `OOMKilled` ? `Evicted` ? `Pending` ? exit 137 ?
- `kubectl describe node` : `MemoryPressure`, `Allocatable`, `Allocated resources`.
- tableau de bord : working set/limite, PSI nœud et cgroup, `oom_kill`, `Evicted`, redémarrages.

**2. Collecter AVANT de redémarrer**

```bash
kubectl describe pod <pod> > /tmp/incident-pod.txt
kubectl get pod <pod> -o yaml > /tmp/incident-pod.yaml
kubectl logs <pod> --previous > /tmp/incident-logs.txt 2>&1 || true
kubectl get events -A --sort-by=.lastTimestamp | tail -50 > /tmp/incident-events.txt
journalctl -u kubelet --since '30 min ago' > /tmp/incident-kubelet.txt
dmesg -T | tail -100 > /tmp/incident-dmesg.txt
```

- Si le pod tourne encore : `kubectl top pod <pod> --containers`, et si le cgroup est accessible, `memory.current`, `memory.stat`, `memory.events`, `memory.pressure`.
- Capture les **courbes** : `working_set`, `usage`, `cache`, `rss`, `shmem`, `swap`, `limit` sur la fenêtre de l'incident.
- Note l'heure exacte, le nœud, la version, le déploiement récent, la charge.

**3. Comprendre : niveau, cause, preuve**

Relie les signaux : la courbe de working set monte-t-elle progressivement (fuite, cache non borné) ou brutalement (pic de trafic, batch, requête lourde) ? Le pic est-il sur le conteneur, le pod, le nœud ? Y a-t-il du shmem, de la compaction, du cache sale, un sidecar ? La condition `MemoryPressure` est-elle apparue avant ou après l'OOM ? Le code 137 est-il vraiment un OOM (`reason: OOMKilled`, `CONSTRAINT_MEMCG`) ou un `SIGKILL` externe ?

**4. Corriger et prévenir**

| Cause | Correctif immédiat | Correctif durable |
|---|---|---|
| Limite trop basse au vu du pic | augmenter `limits` si le nœud a de la marge | redimensionner avec marge, ajuster les requests |
| Fuite applicative | redémarrage planifié si nécessaire | corriger la fuite, borner les caches, ajouter un test de non-régression |
| Pic batch | décaler / throttler le batch | streaming, index externe, limite dédiée, `memory.high` |
| `/dev/shm` ou volume mémoire | réduire/nettoyer le volume | `sizeLimit` adapté, streaming, pas de `hostPath` |
| Nœud en pression | évincer ou déplacer la charge | réservations, DaemonSets bornés, capacité N+1, anti-affinité |
| `high` trop bas | remonter `high` | runbook et test de charge |
| Cache sale / stockage lent | ralentir les écritures, `fsync` groupé | capacity planning I/O, writeback, `fdatasync` |

> ⚠️ **Après recréation du pod, l'UID et les compteurs de cgroup repartent à zéro.** Sans preuve collectée avant, l'incident devient impossible à reconstituer. Un `kubectl logs` vide ne prouve rien : `SIGKILL` ne vide pas les buffers.

### 8.3.3 Fuites ou rétention : la bonne méthode

Une **fuite** se reconnaît à une **croissance monotone** de la mémoire anonyme (ou d'un type d'objet) **non expliquée par la charge**. Un RSS élevé stable après un pic n'est pas une fuite : c'est peut-être de la rétention d'allocateur (module 3) ou du cache (module 2).

| Indice | Rétention / cache | Fuite probable |
|---|---|---|
| Évolution | monte puis plateau après le pic | croissance monotone qui ne redescend pas |
| Charge | corrélée aux périodes d'activité | continue même à charge constante |
| `MADV` / `malloc_trim(0)` | le RSS baisse | le RSS ne baisse pas ou peu |
| Profil heap | objets vivants stables | objets vivants qui s'accumulent |
| Contenu | `file` / `inactive_file` (récupérable) | `anon` / `shmem` / `slab_unreclaimable` |

**Outils** : `pprof` (Go), `valgrind massif`, `heaptrack`, `jemalloc` profiling, profilage Python (`tracemalloc`, `memray`), `smaps_rollup` comparé avant/après, comptage des threads, des connexions, des segments shmem et des sockets. Un redémarrage planifié est une **mitigation temporaire**, jamais une solution.

### 8.3.4 Sécurité mémoire : trois scénarios d'audit

Un audit utile part de **scénarios d'attaque concrets**, pas d'une liste de cases à cocher.

```mermaid
flowchart TD
    S["Scénario d'attaque"] --> A["Pod compromis<br/>lit la mémoire d'un voisin"]
    S --> B["Secret exposé<br/>swap, core, tmpfs, logs"]
    S --> C["Locataire hostile<br/>dégrade ou observe"]
    A --> A1["non-root, drop ALL,<br/>readOnlyRootFS, seccomp,<br/>AppArmor/SELinux, pas de hostPID/IPC,<br/>hostPath interdit, cgroupns privé"]
    B --> B1["swap chiffré, RLIMIT_CORE=0,<br/>PR_SET_DUMPABLE=0,<br/>MADV_DONTDUMP, KSM limité,<br/>secrets courts, volumes read-only"]
    C --> C1["limites par tenant, PSI,<br/>priorityClass, nœuds dédiés,<br/>politique d'éviction testée"]
    style S fill:#e8f1fb,stroke:#1d4ed8
    style A fill:#fdecec,stroke:#b91c1c
    style B fill:#fdecec,stroke:#b91c1c
    style C fill:#fff7e8,stroke:#9a5b06
    style A1 fill:#e8f7f1,stroke:#047857
    style B1 fill:#e8f7f1,stroke:#047857
    style C1 fill:#e8f7f1,stroke:#047857
```

**Scénario 1 — un pod compromis lit la mémoire d'un voisin.** Il tente `/proc/<pid>/mem`, `ptrace`, de monter `/sys/fs/cgroup` ou `/dev/shm` de l'hôte, ou d'exploiter un conteneur privilégié.

- Contrôles : utilisateur non root, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem`, `capabilities.drop: ["ALL"]`, `hostPID`/`hostIPC: false`, aucun `hostPath` vers `/proc`, `/sys` ou `/dev/shm`, seccomp et AppArmor/SELinux actifs, `cgroupns` privé, aucun accès en écriture aux cgroups de l'hôte.
- Test négatif : un pod non privilégié **doit échouer** à monter `/dev/shm` ou `/sys/fs/cgroup` de l'hôte.

**Scénario 2 — un secret fuit par un fichier ou un canal mémoire.** Core dump, log de crash, volume `emptyDir` mémoire, `/dev/shm`, swap, snapshot de VM, image de conteneur.

- Contrôles : politique de core dump (`core_pattern`, `RLIMIT_CORE`, `systemd-coredump`), swap chiffré ou désactivé, droits de `/dev/shm` (pas de `0777`), durée de vie des volumes mémoire, secrets montés en fichier plutôt qu'en variable d'environnement, rotation courte, aucun secret dans les logs ou images.
- Souviens-toi : un secret dans une variable d'environnement est lisible dans `/proc/<pid>/environ` par un processus du même espace de noms ; un secret dans un fichier tmpfs reste en mémoire et peut finir dans un core.

**Scénario 3 — un locataire dégrade ou observe les autres.** KSM, THP, zswap, compression et partage de pages sont des mécanismes **globaux** qui peuvent créer des canaux auxiliaires ou des effets de bord ; un locataire peut aussi déclencher de la pression pour évincer les pods d'un autre.

- Contrôles : nœuds dédiés pour les charges sensibles, quotas et limites par locataire, `priorityClass` et protections `Guaranteed`, surveillance du PSI par pod et par nœud, politiques d'éviction testées. Vérifie l'état réel de KSM (`/sys/kernel/mm/ksm/run`, `pages_shared`) et limite-le ou désactive-le sur les nœuds multi-tenant hostiles.

**Preuves à conserver** : manifestes YAML (pods, sidecars, volumes), configuration du runtime, paramètres noyau et cgroup, droits des volumes, résultats des tests négatifs. Horodate, calcule un hash ou conserve les fichiers ; **ne copie jamais de secrets ni de contenu de `/proc`** dans le rapport. Classe les écarts par risque et propose une remédiation **réversible** : supprimer le privilège, restreindre le volume, activer seccomp, déplacer la charge sur un nœud dédié. Un audit qui coche « non-root : oui » sans tester les montages et les capacités manque l'essentiel.

---

## 8.4 TP 6 — Audit mémoire et dimensionnement multi-tenant

**Objectif** : produire un **rapport d'audit reproductible** d'un serveur ou d'un cluster de test, et un dimensionnement argumenté pour 2 à 3 services.

### Étape 1 — Inventaire

Relève : version du noyau et de Kubernetes/Docker/containerd, type de cgroup (`stat -fc %T /sys/fs/cgroup`), `swappiness`, `overcommit_memory`, THP (mode, defrag), KSM, zram/zswap, HugePages (total/libre/par nœud), `vm.dirty_*`, `vm.min_free_kbytes`, `vm.vfs_cache_pressure`, limites de nœud (`kube-reserved`, `system-reserved`, `evictionHard`), QoS des pods, DaemonSets, volumes mémoire, `/dev/shm`.

### Étape 2 — Mesurer sur une fenêtre représentative

- **Par service** : working set (p50/p95/p99), pic, `memory.stat` (`anon`/`file`/`shmem`/`slab`), `memory.events`, `memory.pressure`, limites, OOM/redémarrages.
- **Par nœud** : `MemAvailable`, PSI, `Slab`, `SUnreclaim`, `PageTables`, `Dirty`/`Writeback`, swap, compaction, évictions.
- **Applicatif** : latence, erreurs, débit, GC, logs d'OOM.

### Étape 3 — Analyser

Identifie : services à risque (working set proche de la limite, croissance monotone, OOM, pression), gaspillages (limites surdimensionnées sans usage, caches inutiles), risques de sécurité (secrets, KSM, `/dev/shm` partagé, privilèges), nœuds surchargés ou sous-utilisés.

### Étape 4 — Dimensionner

Pour chaque service, propose `requests`, `limits` (et `high`/`low`/`min` si pertinent), `swap.max`, `/dev/shm` et volumes, avec **justification chiffrée et marge**. Reprends l'exemple du service à 400/700 Mio (request 750, limite 1 200 pour le conteneur principal, sidecar 80 Mio) et vérifie la capacité du nœud.

### Étape 5 — Tester et rédiger le rapport

Teste **au moins un scénario de saturation** sur un environnement de test : montée jusqu'à l'OOM ou la pression, vérification des alertes, du comportement de redémarrage et du runbook. Rédige un rapport de 3 à 5 pages : résumé, inventaire, mesures, analyse, dimensionnement, risques, plan d'action priorisé, limites de l'audit.

**Critères de réussite** : un tiers peut **reproduire les mesures** et comprend chaque chiffre ; aucune limite n'est proposée sans justification ni marge ; les risques de sécurité et les pièges (cache, shmem, noyau, sidecars) sont traités.

### Outil 1 — Script d'audit en lecture seule

Ce script ne modifie rien ; il collecte l'inventaire et les compteurs dans un fichier horodaté, à relancer avant/après un test de charge.

```bash
cat > /tmp/audit-memoire.sh <<'EOF'
#!/usr/bin/env bash
set -u
out="${1:-/tmp/audit-memoire-$(date +%F-%H%M%S).txt}"
{
  echo "== Date =="; date -Is
  echo "== Noyau =="; uname -a
  echo "== Cgroup =="; stat -fc %T /sys/fs/cgroup; cat /proc/self/cgroup
  echo "== Meminfo =="
  grep -E 'MemTotal|MemFree|MemAvailable|Buffers|Cached|Shmem|Swap|Dirty|Writeback|Slab|SReclaimable|SUnreclaim|PageTables|AnonHugePages|Huge' /proc/meminfo
  echo "== Swap et overcommit =="
  swapon --show || true
  sysctl vm.swappiness vm.overcommit_memory vm.overcommit_ratio vm.min_free_kbytes \
          vm.dirty_ratio vm.dirty_background_ratio vm.vfs_cache_pressure 2>/dev/null || true
  echo "== THP, KSM =="
  cat /sys/kernel/mm/transparent_hugepage/enabled 2>/dev/null || true
  cat /sys/kernel/mm/transparent_hugepage/defrag 2>/dev/null || true
  test -r /sys/kernel/mm/ksm/run && cat /sys/kernel/mm/ksm/run || true
  echo "== Pression memoire =="; cat /proc/pressure/memory 2>/dev/null || true
  echo "== Reclaim / compaction =="
  grep -E 'pgscan|pgsteal|allocstall|compact_stall|compact_fail|workingset|oom_kill|thp_fault' /proc/vmstat 2>/dev/null || true
  echo "== Top RSS (indicatif : somme des RSS != RAM) =="
  ps -eo pid,user,rss,vsz,comm --sort=-rss | head -15
  echo "== Cgroups systemd =="
  for d in /sys/fs/cgroup/system.slice/*.service /sys/fs/cgroup/system.slice/*.scope; do
    test -d "$d" || continue
    echo "-- $d"
    for f in memory.current memory.max memory.high memory.swap.max memory.peak memory.events memory.pressure; do
      test -r "$d/$f" && { echo "[$f]"; cat "$d/$f"; }
    done
  done
} >"$out"
echo "Rapport écrit dans $out"
EOF
chmod +x /tmp/audit-memoire.sh
/tmp/audit-memoire.sh
```

Pour lire un service précis :

```bash
CG=$(systemctl show -p ControlGroup --value <unite>.service | sed 's#^/##')
for f in memory.current memory.max memory.high memory.peak memory.swap.max memory.events memory.pressure; do
  test -r "/sys/fs/cgroup/$CG/$f" && { echo "== $f =="; cat "/sys/fs/cgroup/$CG/$f"; }
done
grep -E '^(anon|file|shmem|slab|inactive_file|active_file|workingset|file_dirty|file_writeback) ' \
  "/sys/fs/cgroup/$CG/memory.stat"
```

> ℹ️ Le script lit des fichiers d'information et des compteurs ; il n'écrit aucune limite. **Rollback** : aucun nécessaire, il suffit de supprimer le fichier de sortie `/tmp/audit-memoire-*.txt` s'il contient des noms de services sensibles.

### Outil 2 — Calculateur de budget

Adapte les entrées : le script applique les marges, calcule requests et limites du conteneur principal, ajoute le sidecar et vérifie la cohérence avec la capacité du nœud.

```python
#!/usr/bin/env python3
working_set_mb = 400       # régime anonyme
burst_mb = 700             # pic de rafale anonyme
cache_utile_mb = 200       # page cache utile à la latence
shmem_mb = 40
kernel_mb = 30
sidecar_mb = 80
marge = 0.20               # sur le pic
capacite_noeud_mb = 8192

def arrondi_dizaine(x):
    return int((x + 9) // 10 * 10)

regime = working_set_mb + cache_utile_mb + shmem_mb + kernel_mb
pic = max(working_set_mb, burst_mb) + cache_utile_mb + shmem_mb + kernel_mb
limite_app = arrondi_dizaine(pic * (1 + marge))
request_app = arrondi_dizaine(regime * 1.10)
limite_app = max(limite_app, request_app + 10)

limite_pod = limite_app + sidecar_mb
request_pod = request_app + sidecar_mb

print(f"régime conteneur          : {regime} Mo")
print(f"pic + cache/shmem/noyau   : {pic} Mo")
print(f"request conteneur         : {request_app} Mo")
print(f"limit conteneur           : {limite_app} Mo")
print(f"request pod (sidecar 80)  : {request_pod} Mo")
print(f"limit pod (sidecar 80)    : {limite_pod} Mo")
print(f"requests pod / nœud       : {request_pod / capacite_noeud_mb:.1%}")
print(f"limits pod / nœud         : {limite_pod / capacite_noeud_mb:.1%}")

assert limite_app >= pic
assert request_app >= regime
assert request_pod <= limite_pod <= capacite_noeud_mb
```

Résultat attendu : `régime 670`, `pic 970`, `request 750`, `limit 1 200`, `request pod 830`, `limit pod 1 280`, soit environ **10,1 %** et **15,6 %** d'un nœud de 8 Gio pour un seul pod. Le script ne remplace pas la vérification du **nombre de pods** et des réservations du nœud.

### Outil 3 — Trame de rapport prête à remplir

```markdown
# Audit mémoire — <date / périmètre>

## 1. Résumé exécutif
- 3 constats, 3 décisions, 1 risque majeur.

## 2. Inventaire
- Noyau / cgroup v2 / runtime / Kubernetes :
- CPU / RAM / nœuds / NUMA / swap :
- THP, KSM, huge pages, overcommit, dirty_ratio :
- Réservations nœud, DaemonSets, QoS :

## 3. Mesures (fenêtre : <début> → <fin>)
| Service | Working set p50/p95/p99 | Pic | Limite | Working set/limite | high/max/oom (Δ) | PSI some/full | Redémarrages |
|---|---:|---:|---:|---:|---|---:|---:|

| Nœud | MemAvailable min | PSI some/full max | SUnreclaim | Dirty max | Évictions | Requests / allocatable |
|---|---:|---:|---:|---:|---:|---:|

## 4. Analyse
- Services à risque / gaspillages / risques sécurité / nœuds surchargés :

## 5. Dimensionnement
| Service | Requests | Limits | high | swap.max | /dev/shm | Justification et marge |
|---|---:|---:|---:|---:|---:|---|

## 6. Test de saturation
- Scénario, résultat observé, alertes déclenchées, récupération, rollback :

## 7. Plan d'action priorisé
| Priorité | Action | Responsable | Échéance | Preuve de réussite |
|---|---|---|---|---|

## 8. Limites de l'audit
- Fenêtre, données manquantes, hypothèses, ce qui n'a pas été testé.
```

### Dépannage du TP 6

| Symptôme | Cause probable | Correction |
|---|---|---|
| Alertes « mémoire > 80 % » trop bruyantes | page cache inclus, pas de distinction working set | alerter sur working set, PSI, `events`, dérive |
| OOM malgré une limite augmentée | fuite, pic au-delà, pod/nœud, sidecar | analyser la courbe et le niveau, corriger la cause |
| Dimensionnement instable d'un jour à l'autre | charge non représentative, cache froid/chaud | mesurer sur plusieurs cycles, scénarios de rafale |
| Impossible de reproduire un OOM | événement rare, hétérogénéité des nœuds | rejouer la charge en test, instrumenter, vérifier les nœuds |
| Volume `emptyDir` plein | `sizeLimit` atteinte, disque du nœud | augmenter ou déplacer vers un volume persistant, surveiller `ephemeral-storage` |
| Secrets présents dans les logs/core | mauvaise configuration | désactiver les core dumps, filtrer les logs, rotation, audit |

---

## 🧠 Vérifiez votre compréhension

1. Pourquoi une limite `memory.max` égale au pic mesuré est-elle risquée ?
2. Pourquoi le working set est-il un meilleur indicateur que `memory.current` pour un SLO ?
3. Pourquoi les requests ne doivent-elles pas être sous-estimées pour « caser plus de pods » ?
4. Pourquoi un audit mémoire doit-il inclure la sécurité ?
5. Quels tests de pression faut-il prévoir avant de mettre un service en production ?

<details><summary>Réponses</summary>

1. Parce que le pic observé est incomplet : rafales, cache plus chaud, déploiement, fuite lente ou traitement batch peuvent le dépasser. Sans marge, le premier imprévu déclenche reclaim puis OOM. On place `max` au-dessus du pic soutenu avec une marge documentée.
2. Parce que `memory.current` inclut le page cache récupérable et la mémoire noyau attribuée : il peut être proche de la limite alors que le service se porte bien. Le working set retire le cache inactif et mesure la mémoire réellement engagée pour le fonctionnement et la performance.
3. Parce que les requests servent à la **planification** et à certaines protections (`memory.min/low`). Les sous-estimer fait accepter trop de pods sur un nœud ; les working sets réels dépassent alors la capacité, déclenchant pression, évictions et OOM.
4. Parce que la mémoire contient des secrets et des données d'autres locataires, et que les mécanismes partagés (shmem, KSM, swap, core dumps, cgroups, tmpfs) peuvent exposer des données ou créer des canaux auxiliaires. Un réglage « performant » peut être une brèche.
5. Une montée progressive jusqu'à la saturation/OOM dans un cgroup, des rafales, un traitement de gros fichier en streaming, une saturation de `/dev/shm`/volumes mémoire, une pression multi-tenant sur le nœud, et la vérification des alertes, du redémarrage, de la récupération et du rollback.
</details>

---

## ⚠️ Les pièges du module 8

| Piège | Réalité |
|---|---|
| « `max` = pic observé » | le pic futur peut dépasser ; prévoir une marge et tester |
| « Le cache est toujours gaspillé » | le cache utile peut être indispensable au débit ; décision explicite |
| « Les limites totales doivent tenir dans le nœud » | l'overcommit des limites est normal ; ce sont les pics **corrélés** et les requests qui comptent |
| « `usage > 80 %` = alerte » | le cache rend ce seuil trompeur ; alerter sur working set, PSI, events, dérive |
| « `memory.events` absolu = alerte » | compteurs cumulatifs ; utiliser des deltas et se méfier des cgroups recréés |
| « Redémarrer, on regardera après » | redémarrer efface le cgroup, les compteurs et les preuves |
| « `kubectl top` suffit » | échantillonné, arrondi, agrégé, sans limite ni composition |
| « L'audit sécurité = non-root » | il faut tester les montages, capabilities, seccomp, core dumps, swap, KSM, tmpfs |
| « Une limite plus haute règle tout » | si la cause est une fuite, elle repousse l'échéance et déplace le risque vers le nœud |
| « `drop_caches` pour mesurer proprement » | vide le cache chaud, fausse les mesures et dégrade la production |

---

## ✅ Ce que tu sais faire à la fin du module 8

- [x] Construire un budget mémoire à partir du working set, du pic, du cache, du shmem, du noyau et des sidecars.
- [x] Placer `memory.max`, `memory.high`, `low/min`, `swap.max` et les requests avec une justification chiffrée.
- [x] Vérifier l'overcommit et la marge d'un nœud (requests, limites, DaemonSets, réservations, pics corrélés).
- [x] Concevoir des alertes sur working set, PSI, `memory.events` en delta et dérive ; les tester.
- [x] Mener un incident mémoire sans perdre les preuves et distinguer fuite et rétention.
- [x] Auditer la sécurité mémoire par scénarios et rédiger un rapport reproductible.
- [x] Réaliser le TP 6 avec les outils d'audit, de calcul et de rapport.

> **À retenir** : **dimensionner avec le working set et les pics, pas avec une moyenne** ; garder des marges et tester la rafale. **Alerter sur PSI, `events`, working set et tendance**, pas sur le seul pourcentage d'occupation. **L'audit mémoire inclut la sécurité** et un **rapport reproductible** vaut mieux qu'une capture d'écran.

---

> [← Module 7](08-module-7-conteneurs-kubernetes.md) · [Index](README.md) · [Examen final →](10-examen-final.md)
