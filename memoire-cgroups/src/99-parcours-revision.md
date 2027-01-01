# Parcours de révision : memoire-cgroups

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Comment consolider tout le cours en une lecture active, sans relire chaque page, tout en sachant retrouver la preuve ou le mécanisme précis ?

## 2. L'intuition

Relisez d'abord les dix idées, puis revenez sur les mécanismes et les mesures qui les justifient.

## 3. La construction mentale

1. **Une page a un type et un propriétaire.** Anonyme, fichier, shmem, noyau : chacune se compte et se récupère différemment. Sans cette grille, tout chiffre de RAM est ambigu.
2. **Adresse virtuelle ≠ adresse physique.** La MMU traduit via PGD/PUD/PMD/PTE, le TLB met en cache les traductions, la VMA est une règle de mappage, le page fault crée le lien à la demande.
3. **RSS surestime le partage.** PSS le répartit, USS isole le privé, `memory.current` est une autre comptabilité (cgroup, cache et noyau inclus). Ne comparez jamais deux périmètres sans le dire.
4. **`MemAvailable` et la composition priment sur `MemFree`.** Un serveur avec 90 % d'occupation saine et une PSI nulle va bien ; un serveur à 70 % avec beaucoup d'anonyme non swappable et un `full` élevé souffre déjà.
5. **Le page cache est récupérable, sauf s'il est sale ou shmem non swappable.** Une page propre s'évince sans I/O ; une page sale attend le writeback ; le shmem attend le swap ; `mlock` et hugetlb sortent du reclaim.
6. **`memory.max` plafonne, `memory.high` ralentit, `low` protège au mieux, `min` protège durement, `swap.max` borne le swap.** Aucun de ces fichiers ne réserve de la mémoire ; `swap.max=0` rapproche l'OOM.
7. **La hiérarchie et `memory.events` comptent autant que la limite locale.** Un parent saturé, un pod plus restrictif ou un nœud en pression peuvent tuer un cgroup qui n'a jamais atteint son propre plafond. Lisez les compteurs en delta.
8. **La PSI mesure la souffrance, pas l'occupation.** `some` = au moins une tâche retardée, `full` = toutes les tâches non inactives bloquées ; `avg10/60/300` lissent, `total` est un cumul en microsecondes.
9. **Un `OOMKilled` se diagnostique, il ne se corrige pas à l'aveugle.** Confirmez le niveau (`CONSTRAINT_MEMCG` ou `CONSTRAINT_NODE`), lisez la composition (`anon-rss`, `file-rss`, `shmem-rss`), la courbe et le working set, puis corrigez la cause (fuite, volume, limite, nœud) et conservez les preuves.
10. **Le dimensionnement part du working set mesuré, pas d'un pourcentage moyen.** Budget = régime + pic soutenu + cache utile + shmem + noyau + sidecars + marge ; alertes sur ratio working set/limite, PSI, deltas d'événements et dérive ; audit par scénarios et tests négatifs.

## 4. Le mécanisme réel

Ce parcours de 2 à 4 heures est conçu pour revoir l'essentiel sans relire tout le cours.

**Étape 1 : Vocabulaire et modèle mental (30 à 40 min).** Relisez les chapitres 1 et 2. Sachez redessiner la chaîne : processus → VMA → PGD/PUD/PMD/PTE → page physique → type + état + propriétaire cgroup. Sachez définir page, VMA, page fault mineur/majeur, COW, anonyme/fichier/shmem/noyau, RSS/PSS/USS, `MemAvailable`, overcommit. Faites de tête le calcul des trois processus qui partagent 100 Mio de shmem et 20 Mio privés. Vérifiez que vous savez expliquer pourquoi `free` peut afficher peu de RAM libre sans que le serveur souffre.

**Étape 2 : Pages, cache et allocateurs (30 à 40 min).** Relisez les chapitres 3 et 4. Retenez le cycle propre → sale → writeback → éviction, le rôle de `dirty_ratio` et de `fsync`, les compromis `read`/`mmap`/`O_DIRECT`/`io_uring`, l'effet exact de `MADV_DONTNEED` sur anonyme et sur fichier, et pourquoi `drop_caches` n'est pas une solution d'exploitation. Côté allocateurs, distinguez rétention, fragmentation interne/externe/physique, THP et hugetlbfs, `mlock`/`unevictable`. Sachez lire `buddyinfo`, `compact_stall` et `thp_fault_fallback`.

**Étape 3 : cgroups et pression (40 à 60 min).** Relisez les chapitres 5 et 6. Vérifiez que vous savez expliquer `cgroup.controllers` vs `cgroup.subtree_control`, la règle no internal processes, `memory.current`/`stat`/`events`/`pressure`, et la différence entre `max`, `high`, `low`, `min` et `swap.max`. Refaites l'arbre `app.slice` à 1 Gio avec trois enfants à 700 Mio et expliquez pourquoi un OOM peut venir du parent. Refaites la lecture d'un `memory.stat` sans double compter `shmem` ni `kernel`. Sachez lire la PSI en delta et distinguer `CONSTRAINT_MEMCG` de `CONSTRAINT_NODE`.

**Étape 4 : Partage, Kubernetes et exploitation (40 à 60 min).** Relisez les chapitres 7 à 9. Retenez la comptabilité du shmem au créateur, les mécanismes de fuite (`/dev/shm`, fichiers supprimés ouverts, SysV), les défenses pour les secrets (swap, cores, ptrace, KSM, `memfd_secret`). Côté Kubernetes, sachez raconter le trajet manifeste → scheduler → cgroup → OOM/éviction, distinguer `OOMKilled`, `Evicted` et `Pending`, et lire le working set. Côté exploitation, sachez construire un budget chiffré (working set, pic, cache utile, shmem, noyau, sidecar, marge), choisir `high`/`max`, poser des alertes non trompeuses et mener un audit par scénarios.

**Étape 5 : Auto-évaluation (20 à 30 min).** Sans notes, répondez à ces questions : (1) Que signifie un `memory.current` à 250 Mio pour `memory.max=256M` avec `anon=120M`, `file=100M` dont `shmem=40M`, `kernel=30M` et `swap.max=0` ? (2) Pourquoi 500 pages libres ne suffisent-elles pas pour une THP de 2 Mio ? (3) Comment distinguer une fuite d'une rétention d'allocateur ? (4) Pourquoi un OOM peut-il tuer un processus dont le cgroup est sous sa propre limite ? (5) Que vérifier avant d'augmenter une limite de pod ? (6) Pourquoi une alerte sur `memory.events` brut est-elle trompeuse ? Si une réponse reste floue, relisez la section correspondante et le TP associé.

**Checklist de commandes à connaître.** `free -h`, `/proc/meminfo`, `/proc/vmstat`, `/proc/<pid>/status`, `/proc/<pid>/smaps_rollup`, `/proc/<pid>/maps`, `ps -eo pid,rss,comm`, `/proc/buddyinfo`, `/proc/pagetypeinfo`, `/proc/slabinfo`, `stat -fc %T /sys/fs/cgroup`, `cat /proc/self/cgroup`, `systemd-cgls`, `systemd-cgtop`, `cat /sys/fs/cgroup/<path>/memory.{current,stat,events,pressure,peak,swap.current}`, `kubectl describe pod`, `kubectl describe node`, `kubectl logs --previous`, `dmesg -T | grep -i oom`, `journalctl -k`.

## 5. L'application

- Refaire les TP et les ateliers du cours en cachant les corrigés.
- Produire une fiche d'une page : définitions, ordres de grandeur, commandes réflexes et pièges.
- Répondre aux quiz des chapitres puis à l'examen final sans relire.

## 6. La vérification

- [ ] Je peux expliquer sans notes : **Une page a un type et un propriétaire.**.
- [ ] Je peux expliquer sans notes : **Adresse virtuelle ≠ adresse physique.**.
- [ ] Je peux expliquer sans notes : **RSS surestime le partage.**.
- [ ] Je peux expliquer sans notes : **`MemAvailable` et la composition priment sur `MemFree`.**.
- [ ] Je peux expliquer sans notes : **Le page cache est récupérable, sauf s'il est sale ou shmem non swappable.**.
- [ ] Je peux expliquer sans notes : **`memory.max` plafonne, `memory.high` ralentit, `low` protège au mieux, `min` protège durement, `swap.max` borne le swap.**.
- [ ] Je peux expliquer sans notes : **La hiérarchie et `memory.events` comptent autant que la limite locale.**.
- [ ] Je peux expliquer sans notes : **La PSI mesure la souffrance, pas l'occupation.**.
- [ ] Je peux expliquer sans notes : **Un `OOMKilled` se diagnostique, il ne se corrige pas à l'aveugle.**.
- [ ] Je peux expliquer sans notes : **Le dimensionnement part du working set mesuré, pas d'un pourcentage moyen.**.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->

<!-- DETAIL:FIN -->
