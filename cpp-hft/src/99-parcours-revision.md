# Parcours de révision : cpp-hft

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Comment consolider tout le cours en une lecture active, sans relire chaque page, tout en sachant retrouver la preuve ou le mécanisme précis ?

## 2. L'intuition

Relisez d'abord les dix idées, puis revenez sur les mécanismes et les mesures qui les justifient.

## 3. La construction mentale

1. **Correction d'abord** : un débordement signé, une lecture hors bornes, une fuite ou une data race rendent toute mesure de performance vide de sens. Warnings stricts, sanitizers et tests passent avant l'optimisation.
2. **Le build est un produit** : compilateur et dépendances épinglés, options par cible, configurations Release et diagnostic séparées, artefact hashé, reproductible et signé. Un incident se rejoue avec le même binaire.
3. **Le layout est une décision** : types de largeur fixe, unités explicites, champs triés par alignement, `static_assert` sur taille et offsets, AoS ou SoA selon la boucle chaude. Le format filaire se documente et se valide octet par octet.
4. **Zéro allocation dans le hot path** : arènes et pools pré-alloués au démarrage, pré-touch des pages, vues `std::span` et `string_view` non propriétaires, aucun conteneur qui alloue par message.
5. **La mémoire physique gouverne** : caches, TLB et NUMA coûtent plus que les instructions. Alignez les objets contentieux, éliminez le false sharing, placez les buffers sur le nœud du thread qui les utilise.
6. **Single-writer et SPSC** : un état mutable, un propriétaire ; des files bornées à indices monotones, alignées, avec écriture des données puis `release` de l'indice et lecture `acquire` avant les données. `relaxed` pour les statistiques, jamais pour publier des données ; `volatile` n'est pas une synchronisation.
7. **Un parseur ne fait jamais confiance à l'entrée** : vérifier taille, longueur, bornes et valeurs avant toute lecture, gérer doublons, gaps et hors ordre, exposer un état incomplet du carnet plutôt que de corrompre l'état.
8. **Le risque est local, borné et testé** : limites de quantité, position, notionnel et débit, kill switch qui bloque les nouveaux ordres mais autorise les annulations, décisions idempotentes et traçables, réconciliation et rejeu.
9. **La latence est une distribution** : warm-up, échantillons suffisants, p50/p99/p99.9/max, boucle ouverte pour éviter le coordinated omission, conditions de mesure documentées, `perf` et les PMU pour expliquer, baseline en CI pour protéger.
10. **L'exploitabilité fait partie du système** : états explicites et modes dégradés avec cause et retour, logs et métriques hors hot path, configuration validée et hashée, runbook et tests de défaillance. Un moteur qui ne s'arrête ni ne se réconcilie proprement n'est pas plus sûr parce qu'il est rapide.

## 4. Le mécanisme réel

Ce parcours tient en 2 à 4 heures et suppose une première lecture du condensé. Il alterne relecture active, questions et exercices courts. Écrivez vos réponses avant de relire le chapitre : la récupération en mémoire est ce qui fixe les connaissances.

### Séance 1 : socle et outillage (60 à 75 minutes)

Relisez les chapitres 1 à 4 en vous posant les questions suivantes. Pour le C : quelles sont les quatre étapes de la compilation, et quel outil observe chacune ? Quelle est la différence entre un débordement non signé et un débordement signé ? Comment l'ordre des champs change-t-il `sizeof` ? Quels sont les trois bugs mémoire classiques et comment les sanitizers les détectent-ils ? Pour le C++ : qu'est-ce que le RAII, la règle de zéro, une référence pendante, le déplacement et l'élision de copie ? Pour la lecture de code : déroulez les sept étapes sur un petit extrait de parseur ou de calcul de notionnel. Pour le build : pourquoi ASan et TSan ne se combinent-ils pas, que fait `-DNDEBUG` à un `assert`, et pourquoi `-march=native` interdit-il la portabilité ?

Exercice court : écrire un `struct` de 5 champs dont la taille passe de 24 à 16 octets par simple réordonnancement, avec `static_assert` sur `sizeof` et `offsetof`. Puis écrire un `CMakeLists.txt` minimal avec deux cibles et une option de sanitizer liée correctement en compilation et en liaison. Vérifiez de mémoire les commandes `cmake -S . -B build`, `cmake --build`, `ctest`.

### Séance 2 : layout, microarchitecture et mémoire (60 à 75 minutes)

Relisez les chapitres 5 à 7. Questions : pourquoi `std::span` ne prolonge-t-il pas la durée de vie d'un buffer ? Quand choisir AoS plutôt que SoA ? Quels sont les coûts approximatifs de L1, L2, L3 et DRAM ? Qu'est-ce que le false sharing et comment le confirmer avec `perf c2c` ? Pourquoi le pré-touch doit-il être fait par le thread et sur le nœud qui utiliseront la mémoire ? Qu'explique un taux élevé de `branch-misses` ? Quelle différence entre `-O3`, LTO et PGO ?

Exercices courts : calculer le nombre de pages de 4 Ko et de lignes de cache de 64 octets dans un buffer de 2 Mo, puis le nombre de défauts de page évités par le pré-touch. Comparer mentalement une boucle qui lit 8 octets par élément en AoS et en SoA sur 1 000 000 d'éléments : quels octets sont chargés ? Réécrire une condition imprévisible en version sans branche et expliquer dans quels cas elle est plus lente. Imaginer un compteur par cœur non aligné et décrire le symptôme observé quand on passe de 1 à 4 threads.

### Séance 3 : concurrence, réseau et décodage (60 à 75 minutes)

Relisez les chapitres 8 à 10. Questions : définir data race, atomicité, relation synchronizes-with et les cinq ordres mémoire. Pourquoi les indices d'une file SPSC sont-ils monotones ? Quelles opérations entourent l'écriture du slot et sa lecture ? Pourquoi un spinlock peut-il être pire qu'un mutex ? Quels sont les niveaux de la pile réseau et leurs coûts respectifs ? Pourquoi `recvfrom` peut-il tronquer un datagramme sans erreur ? Quelles vérifications fait un parseur avant de lire chaque champ ? Comment traiter un doublon, un gap, un message hors ordre et un saut de session ? Que doit faire un kill switch aux ordres en vol ?

Exercices courts : écrire de mémoire le protocole `push`/`pop` d'un SPSC avec `release`/`acquire`, puis le comparer au cours. À partir d'un en-tête de 12 octets et d'une charge de 28, calculer les offsets de `seq`, `symbol`, `bid`, `bid_qty`, `ask`, `ask_qty`. Calculer le notionnel d'un ordre de 300 unités à 12 345 centimes et dire s'il passe un plafond de 3 000 000 centimes. Décrire les états d'une machine à états et les transitions interdites.

### Séance 4 : mesure, architecture et projet (45 à 60 minutes)

Relisez les chapitres 11 à 13. Questions : pourquoi la moyenne est-elle insuffisante et combien d'échantillons pour un p99.9 stable ? Qu'est-ce que le coordinated omission et comment le détecter ? Quels compteurs `perf` regarder pour un problème de cache, de TLB, de branche ou de planification ? Quelles sont les règles d'un microbenchmark reproductible ? Qu'est-ce qu'un test de performance en CI sain ? Pourquoi une file non bornée est-elle dangereuse ? Quels signaux d'observabilité sont minimaux ? Que contient un runbook ? Quelles preuves exigées pour le projet final ?

Exercice synthèse : concevoir sur papier la topologie d'un mini moteur (générateur, gateway, market data, stratégie, risque, exécution, journal), nommer le propriétaire de chaque état, la capacité et la politique de chaque file, le budget de latence par étage et les trois tests de défaillance prioritaires. Si le temps le permet, coder le parseur et un test de fuzz court plutôt que de relire une troisième fois.

### Astuces de révision

- Expliquez chaque notion à voix haute en une phrase, puis en trois phrases avec un exemple chiffré ; si vous bloquez, c'est le chapitre à relire.
- Écrivez les commandes reflexes sans aide : `cmake`, `ctest`, `perf stat`, `numactl -H`, `nm -C`, `taskset -c`, lecture d'un `gdb` minimal.
- Pour les chiffres, retenez les ordres de grandeur et sachez les justifier, pas les décimales.
- Refaites les calculs de layout, de notionnel, de pages et de pourcentages à la main : ce sont les questions les plus faciles à poser à l'oral.
- Les liens « Approfondir » du condensé pointent vers la section exacte du cours complet : utilisez-les pour combler un point précis, pas pour relire tout le module.

## 5. L'application

- Refaire les TP et les ateliers du cours en cachant les corrigés.
- Produire une fiche d'une page : définitions, ordres de grandeur, commandes réflexes et pièges.
- Répondre aux quiz des chapitres puis à l'examen final sans relire.

## 6. La vérification

- [ ] Je peux expliquer sans notes : **Correction d'abord**.
- [ ] Je peux expliquer sans notes : **Le build est un produit**.
- [ ] Je peux expliquer sans notes : **Le layout est une décision**.
- [ ] Je peux expliquer sans notes : **Zéro allocation dans le hot path**.
- [ ] Je peux expliquer sans notes : **La mémoire physique gouverne**.
- [ ] Je peux expliquer sans notes : **Single-writer et SPSC**.
- [ ] Je peux expliquer sans notes : **Un parseur ne fait jamais confiance à l'entrée**.
- [ ] Je peux expliquer sans notes : **Le risque est local, borné et testé**.
- [ ] Je peux expliquer sans notes : **La latence est une distribution**.
- [ ] Je peux expliquer sans notes : **L'exploitabilité fait partie du système**.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->

<!-- DETAIL:FIN -->
