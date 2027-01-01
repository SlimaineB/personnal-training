# Examen final : C/C++ pour le HFT

<!-- ESSENTIEL:DEBUT -->
## En bref

**Consignes** : répondez de manière concise mais justifiée. Pour le code, la lisibilité, la sécurité mémoire et le déterminisme priment sur la longueur. Pour les calculs, indiquez la formule et l'unité. Les corrigés se trouvent en **annexe E**. Pour chaque question, une seule réponse est correcte.

## Parcours du chapitre

- Partie 1 : QCM (20 questions, 1 point chacune)
- Partie 2 : Questions courtes (5 questions, 4 points chacune)
- Partie 3 : Décodage et validation (20 points)
- Partie 4 : Risque et concurrence (20 points)
- Partie 5 : DevOps, build et diagnostic (20 points)
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
**Durée** : 2 heures · **Matériel autorisé** : notes personnelles d'une page, documentation officielle en cas d'examen ouvert · **Total** : 100 points.

**Consignes** : répondez de manière concise mais justifiée. Pour le code, la lisibilité, la sécurité mémoire et le déterminisme priment sur la longueur. Pour les calculs, indiquez la formule et l'unité. Les corrigés se trouvent en **annexe E**.

## Partie 1 : QCM (20 questions, 1 point chacune)

Pour chaque question, une seule réponse est correcte.

1. Quelle est la principale raison d'utiliser `emplace_back` plutôt que `push_back` pour un objet lourd ?
   - A. `emplace_back` est toujours plus lent mais plus lisible
   - B. Il construit l'objet directement dans le stockage du vecteur, sans objet temporaire dans le cas typique
   - C. Il évite toute réallocation du vecteur
   - D. Il rend le vecteur thread-safe

2. Que garantit `std::vector::reserve(n)` ?
   - A. La taille du vecteur devient `n`
   - B. Les `n` premiers éléments sont initialisés à zéro
   - C. La capacité est au moins `n`, mais la taille reste inchangée
   - D. Le vecteur ne peut plus grandir au-delà de `n`

3. Que fait `std::move(x)` sur une variable locale `x` ?
   - A. Il déplace physiquement la mémoire de `x`
   - B. Il vide toujours `x` immédiatement
   - C. Il rend `x` constant
   - D. Il produit une rvalue/référence rvalue, permettant de sélectionner un constructeur de déplacement

4. Quelle affirmation sur `std::unique_ptr` est correcte ?
   - A. Il peut être copié librement
   - B. Il partage la propriété entre plusieurs pointeurs
   - C. Il possède exclusivement la ressource et peut être déplacé mais pas copié
   - D. Il faut toujours appeler `delete` manuellement

5. Que fait `std::atomic<T>::load(std::memory_order_acquire)` ?
   - A. Elle acquiert une sémantique de synchronisation avec une écriture `release` correspondante, sans imposer un ordre total global
   - B. Elle interdit toute lecture concurrente
   - C. Elle équivaut à `seq_cst` dans tous les cas
   - D. Elle est réservée aux types de 64 bits

6. Pourquoi `alignas(64)` est-il souvent utilisé sur une structure partagée entre cœurs ?
   - A. Pour accélérer l'allocation dynamique
   - B. Pour placer la structure sur sa propre ligne de cache et réduire le false sharing
   - C. Pour rendre les accès atomiques
   - D. Pour supprimer les migrations de thread

7. Que mesure un compteur PMU `dTLB-load-misses` ?
   - A. Les défauts de page disque
   - B. Les erreurs de cache L1 d'instructions
   - C. Les échecs de traduction d'adresse dans le TLB de données
   - D. Les interruptions réseau

8. Pourquoi `offsetof` est-il préférable à un calcul manuel pour décrire la disposition d'une structure standard-layout ?
   - A. Il est évalué à la compilation et reflète les règles d'alignement/padding du compilateur
   - B. Il force l'alignement à 1
   - C. Il supprime le padding
   - D. Il fonctionne sur les types non standard-layout

9. Dans un carnet d'ordres, pourquoi un `std::map` par niveau peut-il être problématique dans le hot path ?
   - A. Il est trop précis
   - B. Il n'accepte que des entiers
   - C. Il impose un verrou global
   - D. Il alloue un nœud par insertion et les pointeurs nuisent à la localité mémoire

10. Pourquoi un gap de séquence ne doit-il pas être ignoré silencieusement ?
    - A. Parce que l'état du carnet peut être incomplet ou faux et les décisions suivantes corrompues
    - B. Parce que UDP est fiable
    - C. Parce que le compilateur refuse les gaps
    - D. Parce que cela change le prix des ordres

11. Quel est l'effet de `TCP_NODELAY` ?
    - A. Il comprime les paquets TCP
    - B. Il rend TCP non fiable
    - C. Il augmente toujours la latence
    - D. Il désactive l'algorithme de Nagle et réduit le délai d'envoi des petits messages, au prix d'un possible surplus de paquets

12. Pourquoi un buffer de réception UDP trop petit est-il dangereux ?
    - A. Le noyau réémet le paquet automatiquement
    - B. Le socket devient bloquant
    - C. Le datagramme peut être tronqué sans erreur évidente et être mal interprété
    - D. Cela désactive multicast

13. Pourquoi un p99.9 sur 500 mesures est-il peu fiable ?
    - A. Parce qu'il correspond au maximum ou presque et dépend d'un très petit nombre d'observations
    - B. Parce que le calcul est impossible
    - C. Parce que les percentiles ne s'appliquent qu'aux débits
    - D. Parce que `std::sort` n'est pas déterministe

14. Qu'est-ce que le coordinated omission ?
    - A. Une technique d'ordonnancement des threads
    - B. Une erreur de cache L3
    - C. Un défaut de compilation avec `-O3`
    - D. Un biais où un générateur en boucle fermée n'émet pas pendant une pause et sous-estime la queue de latence

15. Pourquoi ne faut-il jamais comparer un build ASan à un build Release pour juger de la performance ?
    - A. ASan change l'ABI du processeur
    - B. ASan/UBSan ajoutent des contrôles, de la mémoire et des modifications de disposition/accès qui changent les temps et le cache
    - C. Release ne compile pas les tests
    - D. ASan désactive les optimisations du compilateur

16. Que doit inclure une configuration de moteur HFT validée au démarrage ?
    - A. Uniquement le nom de l'instrument
    - B. Les secrets en clair dans le dépôt
    - C. Les types, bornes, cohérence des paramètres et un hash/une version pour la traçabilité
    - D. Une liste de tous les ordres futurs

17. Pourquoi une file SPSC doit-elle être bornée ?
    - A. Pour garantir que le producteur ne s'arrête jamais
    - B. Pour éviter une consommation mémoire non bornée et rendre explicite la politique en cas de saturation
    - C. Parce que les atomics n'existent pas pour les files non bornées
    - D. Pour supprimer le besoin de memory order

18. Pourquoi un kill switch doit-il laisser passer les annulations et la réconciliation ?
    - A. Parce que les annulations ne sont pas des ordres
    - B. Parce que le risque est inutile en production
    - C. Pour accélérer le hot path
    - D. Pour réduire le risque et connaître l'état réel des ordres et positions après incident

19. Que garantit principalement un build reproductible ?
    - A. Que les mêmes sources et outils produisent un artefact vérifiable et comparable, généralement de hash identique dans un environnement contrôlé
    - B. Un temps de compilation nul
    - C. Que le binaire est immunisé contre les vulnérabilités
    - D. Qu'il n'y a plus besoin de tests

20. Pourquoi un log synchrone dans le callback de réception dégrade-t-il fortement la latence ?
    - A. Parce que les logs sont toujours plus gros que les paquets
    - B. À cause du formatage, des verrous, des accès disque et des allocations qui ajoutent une latence et une variance non bornées
    - C. Parce que le noyau interdit les logs
    - D. Parce que `std::cout` est plus lent que `printf` uniquement sur Windows

## Partie 2 : Questions courtes (5 questions, 4 points chacune)

21. Expliquez la différence entre latence moyenne et queue de latence (p99/p99.9) dans un moteur HFT, et pourquoi la queue est souvent plus importante.
22. Expliquez le rôle de `memory_order_acquire` et `memory_order_release` dans une file SPSC entre deux threads. Donnez un exemple de paire producteur/consommateur correcte.
23. Pourquoi l'utilisation de `std::map` ou d'allocations par message est-elle risquée dans un parseur de flux binaire ? Proposez une alternative et justifiez.
24. Décrivez trois mécanismes de défense contre un message réseau malformé et une dépendance compromise.
25. Expliquez pourquoi un snapshot et un rejeu sont complémentaires pour reprendre après un incident, et comment vous vérifieriez leur cohérence.

## Partie 3 : Décodage et validation (20 points)

On considère un message binaire big-endian de 20 octets :

```text
offset  taille  champ
0       1       type (1 = mise a jour de carnet)
1       1       flags
2       2       longueur de charge utile (doit valoir 12)
4       4       sequence (entier non signe)
8       4       symbole (entier non signe)
12      4       prix (entier signe, en centimes)
16      4       quantite (entier non signe)
```

26. (8 pts) Écrivez une fonction C++ `parse_update` qui prend `std::span<const std::uint8_t>`, remplit une structure `Update { seq, symbol, price, quantity }` et retourne une erreur typée (`Ok`, `TropCourt`, `LongueurInvalide`, `TypeInconnu`, `ValeurInvalide`). Elle ne doit effectuer aucune allocation et ne doit jamais lire hors des bornes.
27. (6 pts) Listez les valeurs invalides à vérifier (type, longueur, prix, quantité) et justifiez chaque règle.
28. (6 pts) Écrivez trois cas de test (un valide, un tronqué, un avec longueur incohérente) et indiquez le résultat attendu.

## Partie 4 : Risque et concurrence (20 points)

29. (10 pts) Concevez, en pseudo-code ou en C++, un portail de risque pré-trade avec position courante, limite de position, limite de notionnel, limite de quantité par ordre et kill switch. Expliquez comment le rendre idempotent et comment gérer un ordre « en vol ».
30. (10 pts) Vous devez transmettre les mises à jour du carnet au thread de stratégie dans un moteur à faible latence. Comparez trois options : verrou mutex, file SPSC lock-free et double buffering avec publication atomique. Recommandez une option et décrivez les garanties mémoire nécessaires.

## Partie 5 : DevOps, build et diagnostic (20 points)

31. (8 pts) Proposez un pipeline CI/CD pour un binaire C++ HFT : étapes, jobs, artefacts, contrôles de sécurité et critères de blocage. Justifiez la séparation entre tests fonctionnels et benchmark.
32. (6 pts) Un benchmark montre que p50 est stable mais que p99.9 se dégrade de 50 µs à 2 ms depuis une version. Proposez une démarche de diagnostic en cinq étapes, avec les outils et les métriques à examiner.
33. (6 pts) Expliquez comment rendre un build reproductible et pourquoi cela facilite la réponse à incident. Citez deux pratiques concrètes et une limite de la reproductibilité.

La qualité de la rédaction, la clarté des hypothèses et la justification des compromis sont prises en compte dans toutes les parties.
<!-- DETAIL:FIN -->
