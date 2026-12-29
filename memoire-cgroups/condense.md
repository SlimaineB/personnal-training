# Version condensée — Mémoire Linux & cgroups

Lecture 5 minutes. Chaque idée renvoie à la section complète correspondante.

## L'essentiel en 7 idées

### 1. Une page a toujours un type et un propriétaire

Le noyau découpe la mémoire en pages de 4 Kio, généralement rangées en quatre familles : anonyme (tas et pile d'un programme), fichier (cache disque), partagée ou shmem/tmpfs, et noyau (slab). Chaque famille se compte et se récupère différemment. Un serveur qui lit beaucoup de fichiers accumule des pages « fichier » inoffensives, alors qu'une fuite applicative gonfle l'anonyme.

[Approfondir : types de pages →](cours-complet.html#p6-types-de-pages-anonyme-fichier-shmem-noyau-et-slab)

### 2. `free` et `MemFree` sous-estiment la mémoire disponible

`free` affiche peu de RAM libre parce que le noyau garde en cache les fichiers lus ; `MemFree` ignore ce cache récupérable. `MemAvailable` estime ce qui reste réellement utilisable sans recourir au swap. Un serveur sain peut donc afficher 90 % de mémoire occupée tout en disposant de beaucoup de marge.

[Approfondir : vue système et overcommit →](cours-complet.html#13-vue-systeme-procmeminfo-free-et-overcommit)

### 3. RSS, PSS et USS ne mesurent pas la même chose

RSS (Resident Set Size) compte toutes les pages résidentes d'un processus, pages partagées incluses ; PSS (Proportional Set Size) répartit ces pages entre leurs mappeurs ; USS (Unique Set Size) ne garde que le privé. Additionner des RSS revient à compter plusieurs fois la même bibliothèque partagée. La somme des PSS approche la consommation réelle d'un ensemble de services.

[Approfondir : lire la mémoire d'un processus →](cours-complet.html#12-lire-la-memoire-dun-processus)

### 4. Le reclaim libère d'abord les pages propres

Le noyau récupère (reclaim) en priorité les pages de fichier propres, presque gratuitement, selon l'ordre LRU (Least Recently Used, pages les moins récemment utilisées). Une page sale doit d'abord être écrite sur disque (writeback) avant de partir ; `mlock` et hugetlb épinglent définitivement certaines pages. Un cgroup proche de sa limite rempli de cache propre n'est donc pas forcément en danger.

[Approfondir : cycle de vie d'une page de fichier →](cours-complet.html#21-le-cycle-de-vie-dune-page-de-fichier)

### 5. `memory.max`, `high`, `low` et `min` ont des rôles distincts

Un cgroup regroupe des processus dont le noyau encadre l'usage mémoire. `memory.max` est le plafond dur qui déclenche reclaim puis OOM (Out Of Memory, mémoire épuisée) ; `memory.high` ralentit sans tuer ; `low` et `min` protègent seulement du reclaim des ancêtres. Poser une limite ne réserve jamais de la mémoire.

[Approfondir : sémantique exacte des limites →](cours-complet.html#52-limites-de-cgroup-semantique-exacte)

### 6. La hiérarchie cgroup et `memory.events` comptent autant que la limite locale

Les cgroups forment un arbre : un enfant peut être tué par un ancêtre saturé ou par la pression du nœud sans jamais atteindre son propre plafond. Les compteurs `memory.events` agrègent les descendants, et shmem/tmpfs est imputé au cgroup qui l'a créé. En incident, il faut donc remonter l'arbre plutôt que regarder uniquement la feuille.

[Approfondir : hiérarchie et contrôleurs →](cours-complet.html#41-hierarchie-et-controleurs)

### 7. La PSI mesure la souffrance, pas l'occupation

La PSI (Pressure Stall Information) mesure le temps où des tâches attendent la mémoire : `some` indique qu'au moins une tâche a été retardée, `full` que toutes les tâches non inactives ont été bloquées, avec des moyennes 10/60/300 secondes. Un système occupé à 90 % avec un `full` nul peut très bien fonctionner. C'est le signal le plus proche de la latence subie par les applications.

[Approfondir : pression PSI et indicateurs →](cours-complet.html#53-pression-psi-et-indicateurs)

## Les 5 pièges à éviter

- Alerter sur `MemFree` bas au lieu de surveiller `MemAvailable`, la composition des pages et la PSI.
- Additionner des RSS et conclure à une fuite sur une bibliothèque partagée ou du cache.
- Croire que `memory.max` protège d'un parent saturé, d'un volume tmpfs ou de la pression du nœud.
- Lire `total` de la PSI comme un pourcentage instantané au lieu de le calculer en delta.
- Confondre `OOMKilled` (code 137) et éviction Kubernetes, ou augmenter une limite sans lire `memory.events`, le pic et le working set.

## Si vous ne retenez que cinq choses

- Une page a toujours un type et un propriétaire : sans cela, tout chiffre de RAM est ambigu.
- Le page cache est récupérable, mais une page sale ou anonyme sans swap transforme la pression en OOM.
- Lisez périmètre, composition et pression avant toute limite : `memory.stat`, `memory.events` et PSI.
- `memory.max` plafonne sans garantir, `memory.high` ralentit sans tuer, et le parent peut tuer avant la limite locale.
- Un `OOMKilled` se diagnostique avec les événements, le pic et le working set, puis se corrige dans le code ou le dimensionnement.
