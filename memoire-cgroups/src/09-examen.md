# Examen final : Mémoire Linux & cgroups

<!-- ESSENTIEL:DEBUT -->
## En bref

**Durée conseillée** : 1 h 30 · Parties 1 sans documents, parties 2 et 3 avec documents et accès à une machine de test si possible. Corrigés en **annexe E**. **Barème indicatif** : partie 1 : 30 pts ; partie 2 : 30 pts ; partie 3 : 40 pts. Seuil suggéré : 70/100. Répondez en 3 à 6 lignes, en justifiant.

## Parcours du chapitre

- Partie 1 : Questions de compréhension (30 points)
- Partie 2 : Analyse et calcul (30 points)
- Partie 3 : Études de cas (40 points)
- Grille d'évaluation
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
**Durée conseillée** : 1 h 30 · Parties 1 sans documents, parties 2 et 3 avec documents et accès à une machine de test si possible. Corrigés en **annexe E**. **Barème indicatif** : partie 1 : 30 pts ; partie 2 : 30 pts ; partie 3 : 40 pts. Seuil suggéré : 70/100.

## Partie 1 : Questions de compréhension (30 points)

Répondez en 3 à 6 lignes, en justifiant.

1. **(3 pts)** Pourquoi la somme des RSS de tous les processus d'un serveur peut-elle dépasser la mémoire physique ? Quels indicateurs donnent une vue plus juste ?
2. **(3 pts)** Distinguez anon privé, anon partagé (shmem), page cache fichier et slab noyau : pour chacun, dites où il est compté et s'il est récupérable.
3. **(3 pts)** Pourquoi `free` peut-il afficher une mémoire « utilisée » élevée alors que `MemAvailable` est confortable ? Quel comportement de l'application peut rendre cette apparence trompeuse ?
4. **(3 pts)** Expliquez le rôle de `memory.high` et de `memory.max`. Pourquoi `high` peut-il dégrader la latence sans provoquer d'OOM ?
5. **(3 pts)** Pourquoi un cgroup avec `memory.max` peut-il tuer un processus alors qu'il reste du page cache ? Quelles pages sont récupérables et lesquelles ne le sont pas ?
6. **(3 pts)** Expliquez la règle « no internal processes » et pourquoi elle existe.
7. **(3 pts)** Pourquoi un fichier `/dev/shm` peut-il finir sur le disque de swap, et qu'est-ce que cela implique pour un secret ?
8. **(3 pts)** Pourquoi `memory.current` d'un conteneur peut-il augmenter après une simple lecture de fichiers, sans allocation anonyme ?
9. **(3 pts)** Pourquoi les requests Kubernetes ne protègent-elles pas toujours de l'éviction ou de l'OOM ?
10. **(3 pts)** Pourquoi la fragmentation physique peut-elle empêcher l'allocation d'une huge page alors que `MemAvailable` est élevé ?

## Partie 2 : Analyse et calcul (30 points)

### Exercice 2.1 : Lecture de compteurs (12 points)

Un conteneur a `memory.max=512M`, `memory.swap.max=0`. `memory.current=510M`. `memory.stat` (extrait, en octets) : `anon=260M`, `file=220M`, `file_dirty=40M`, `file_writeback=20M`, `shmem=30M`, `slab=12M`, `kernel_stack=2M`, `pagetables=4M`, `unevictable=8M`. `memory.events` : `high=0`, `max=120`, `oom=0`, `oom_kill=0`. Le service traite des fichiers volumineux et alloue des buffers en mémoire.

1. **(4 pts)** Commentez la valeur de `memory.current` et la composition de la mémoire. Le conteneur est-il en danger immédiat ? Que signifie `max=120` ?
2. **(4 pts)** Quelles pages le noyau peut-il récupérer en priorité ? Quelles pages la récupération peut-elle bloquer ou ne pas libérer ? Que se passe-t-il si le service lit en continu des fichiers tout en allouant de l'anonyme ?
3. **(4 pts)** Proposez deux actions pour réduire le risque d'OOM sans changer la limite, et une action de dimensionnement si la charge doit augmenter.

### Exercice 2.2 : Hiérarchie de cgroups (10 points)

Un nœud Kubernetes a un pod `P` avec deux conteneurs `A` (limite 300M) et `B` (limite 200M), un cgroup de pod `P` avec une limite calculée de 500M, et des parents (Burstable/QoS) avec des limites. `A` utilise 280M d'anonyme non swappable ; `B` utilise 60M. Soudain, `A` et `B` sont tués, avec `oom_kill` dans `memory.events` du pod.

1. **(4 pts)** Quelles hypothèses de niveau expliquent la mort des deux conteneurs ? Comment vérifier ?
2. **(3 pts)** Si `memory.oom.group=1` est activé sur le pod, quel est le comportement attendu ? Et sans cette option ?
3. **(3 pts)** Comment le dimensionnement des requests/limits et `memory.min/low` pourrait-il éviter que `B` soit tué à cause de `A` ?

### Exercice 2.3 : PSI et alertes (8 points)

Deux services sur un même nœud : `S1` a un working set de 2 Go, une limite de 2,2 Go, un page cache de 3 Go ; `S2` a un working set de 1 Go, une limite de 1,1 Go, un page cache de 0,5 Go. Le nœud affiche `MemAvailable` à 5 %, `memory.pressure` global `some=40`, `full=10`. `S1` et `S2` ont `memory.pressure` `full=0` (cgroup).

1. **(4 pts)** Interprétez ces chiffres : où est la pression ? Pourquoi les cgroups peuvent-ils afficher `full=0` ?
2. **(4 pts)** Quelles alertes et quelles actions recommandez-vous ? Pourquoi une alerte `usage > 80 %` serait-elle insuffisante ici ?

## Partie 3 : Études de cas (40 points)

### Cas 1 : Le conteneur tué chaque nuit (20 points)

Un service de traitement par lots lit chaque nuit des fichiers CSV de 5 Go, construit un index en mémoire (working set 600 Mo en fin de traitement, jusqu'à 1,8 Go les jours de forte volumétrie) et écrit des résultats. Il tourne dans un pod avec une limite conteneur de 1,5 Go, aucune request, un sidecar de logs de 50 Mo, et un volume `emptyDir` mémoire de 256 Mo. Le pod est en QoS Burstable. Chaque nuit, autour de 3 h, le conteneur est `OOMKilled` avec le code 137 ; le sidecar survit parfois. Le nœud héberge d'autres pods et affiche de la pression mémoire.

**Questions** :

1. **(5 pts)** Identifiez au moins quatre causes plausibles et distinguez ce qui relève de la limite, du pod, du nœud et du code.
2. **(6 pts)** Proposez un plan de diagnostic avec les métriques, commandes et événements à collecter, sans perturber la production.
3. **(5 pts)** Proposez des correctifs à court terme (sans refonte) et une refonte ciblée pour le traitement (index, streaming, batch).
4. **(4 pts)** Comment vérifier après correction que le problème est réglé, et quels tests de non-régression mettre en place ?

### Cas 2 : « La mémoire n'est pas utilisée mais le service s'arrête » (20 points)

Un service Python en conteneur a une limite de 1 Go et un working set RSS de 700 Mo. Le page cache du conteneur est à 250 Mo (fichiers de configuration et de données lus régulièrement). Le service est lent à répondre, parfois tué, alors que `kubectl top pod` affiche environ 700-800 Mo. Le nœud a un `MemoryPressure` intermittent, plusieurs pods et un DaemonSet de logs. `memory.events` du conteneur montre `high=...`, `max=...`, `oom_kill=2`. Le service utilise un cache applicatif en mémoire non borné et un `multiprocessing` avec plusieurs workers.

**Questions** :

1. **(5 pts)** Expliquez pourquoi le service peut être tué alors que la mémoire « ne semble pas pleine ». Identifiez les niveaux possibles.
2. **(5 pts)** Quel est l'effet du page cache et du cache applicatif non borné ? Comment les distinguer dans les compteurs ?
3. **(5 pts)** Proposez une stratégie de dimensionnement et de limitation (requests, limits, cache, workers, `memory.high`, alertes).
4. **(5 pts)** Quelles vérifications de sécurité mémoire feriez-vous dans ce conteneur (secrets, core dumps, KSM, tmpfs, privilèges) ?

## Grille d'évaluation

| Critère | Insuffisant | Correct | Solide |
|---|---|---|---|
| Diagnostic | Confond les niveaux, pas de compteurs | Distingue conteneur/pod/nœud, lit `memory.stat` | Relie compteurs, courbes, PSI et comportement applicatif |
| Mesure | Aucune commande ou métrique | Commandes pertinentes | Protocole, définition des métriques, vérification des biais |
| Dimensionnement | Valeur arbitraire | Valeurs justifiées avec marge | Scénarios de rafale, tests, rollback, alertes |
| Sécurité | Ignorée | Mentionnée | Risques concrets (secret, shmem, KSM, privilèges) et parades |
| Communication | Confus | Structuré | Priorisé, actionnable, reproductible |

> **Consigne** : toute réponse qui propose de supprimer le swap ou les limites sans mesure, ou qui considère que « supprimer le cache » règle la pression, ne peut pas obtenir la note maximale.
<!-- DETAIL:FIN -->
