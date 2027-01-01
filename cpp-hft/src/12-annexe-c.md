# Annexe C : Bibliographie et sources primaires

<!-- ESSENTIEL:DEBUT -->
## En bref

Les sources ci-dessous sont les documentations officielles et ouvrages de référence à privilégier. Les versions, API et bonnes pratiques évoluent : vérifiez toujours la documentation de la version utilisée par votre projet. - ISO/IEC 9899, *Programming languages : C* : norme de référence du C (versions C11/C17/C23 selon le compilateur).
- ISO/IEC 14882, *Programming languages : C++* : norme de référence (C++17, C++20, C++23).
- cppreference.com : référence en ligne des bibliothèques et du langage C/C++ ; pratique pour vérifier les signatures, les complexités et les règles de mémoire.
- isocpp.org : FAQ, Core Guidelines et ressources du comité C++.
- Bjarne Stroustrup, *The C++ Programming Language* et *A Tour of C++* : ouvrages de référence pour le langage et les idioms.
- Scott Meyers, *Effective Modern C++* : mouvement, smart pointers, lambdas, `auto`, concurrence ; à compléter par les règles modernes.
- Nicolai Josuttis, *C++17 : The Complete Guide* : référence détaillée sur les fonctionnalités C++17.
- Anthony Williams, *C++ Concurrency in Action* : threads, atomics, memory model et structures lock-free.
- Herb Sutter, *Effective Concurrency* et articles sur le modèle mémoire : bonnes pratiques de synchronisation.
- Documentation GCC et Clang : `-fsanitize=address,undefined,thread`, optimisations, warnings, attributs de cible.
- Intel et AMD : manuels d'optimisation et guides de microarchitecture pour les détails de cache, pipeline, SIMD et TLB.

## Parcours du chapitre

- C.1 Langage C et C++
- C.2 Outils de build et DevOps
- C.3 Performance, CPU et mémoire
- C.4 Réseau, horodatage et HFT
- C.5 Sécurité et sûreté
- C.6 Méthode de lecture
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Les sources ci-dessous sont les documentations officielles et ouvrages de référence à privilégier. Les versions, API et bonnes pratiques évoluent : vérifiez toujours la documentation de la version utilisée par votre projet.

## C.1 Langage C et C++

- ISO/IEC 9899, *Programming languages : C* : norme de référence du C (versions C11/C17/C23 selon le compilateur).
- ISO/IEC 14882, *Programming languages : C++* : norme de référence (C++17, C++20, C++23).
- cppreference.com : référence en ligne des bibliothèques et du langage C/C++ ; pratique pour vérifier les signatures, les complexités et les règles de mémoire.
- isocpp.org : FAQ, Core Guidelines et ressources du comité C++.
- Bjarne Stroustrup, *The C++ Programming Language* et *A Tour of C++* : ouvrages de référence pour le langage et les idioms.
- Scott Meyers, *Effective Modern C++* : mouvement, smart pointers, lambdas, `auto`, concurrence ; à compléter par les règles modernes.
- Nicolai Josuttis, *C++17 : The Complete Guide* : référence détaillée sur les fonctionnalités C++17.
- Anthony Williams, *C++ Concurrency in Action* : threads, atomics, memory model et structures lock-free.
- Herb Sutter, *Effective Concurrency* et articles sur le modèle mémoire : bonnes pratiques de synchronisation.
- Documentation GCC et Clang : `-fsanitize=address,undefined,thread`, optimisations, warnings, attributs de cible.
- Intel et AMD : manuels d'optimisation et guides de microarchitecture pour les détails de cache, pipeline, SIMD et TLB.

## C.2 Outils de build et DevOps

- Documentation officielle CMake : `cmake-buildsystem`, presets, dépendances et cibles.
- Documentation Ninja : générateur de build rapide et fichiers `build.ninja`.
- Google Benchmark : documentation et dépôt officiel pour les microbenchmarks C++.
- LLVM/Clang Tools : `clang-tidy`, `clang-format`, sanitizers, `libFuzzer`.
- GitHub Actions / GitLab CI : documentation sur les runners, la matrice de builds, les artefacts et les environnements protégés.
- SLSA (Supply-chain Levels for Software Artifacts) : cadre de sécurité de la chaîne d'approvisionnement.
- NIST SP 800-218, *Secure Software Development Framework* : pratiques de développement sécurisé.
- OpenSSF : guides et bonnes pratiques de sécurité open source.
- Documentation SPDX et CycloneDX : formats de SBOM.
- *Accelerate* (Forsgren, Humble, Kim) et *Continuous Delivery* (Humble, Farley) : principes de livraison et de mesure du flux.
- *Site Reliability Engineering* (Google) : SLO, gestion d'incident, post-mortem et runbooks.

## C.3 Performance, CPU et mémoire

- Documentation `perf` et du noyau Linux : événements PMU, échantillonnage, `perf stat`/`record`/`report`.
- perfwiki.org et tutoriels `perf` : prise en main et interprétation des compteurs.
- Brendan Gregg, *Systems Performance* et *BPF Performance Tools* : méthodologie de mesure, flamegraphs, latence et outils Linux.
- Ulrich Drepper, *What Every Programmer Should Know About Memory* : caches, TLB, NUMA et hiérarchie mémoire (à compléter par les spécificités des CPU récents).
- Documentation Linux : NUMA, huge pages, cgroups, affinité CPU, `sched_setaffinity`, `numactl`, `mbind`.
- Documentation des processeurs cibles : Intel Optimization Reference Manual, AMD Software Optimization Guide.

## C.4 Réseau, horodatage et HFT

- Documentation Linux networking : sockets, `epoll`, `io_uring`, `SO_BUSY_POLL`, `SO_TIMESTAMPING`, multicast et XDP/AF_XDP.
- Documentation DPDK : guide de démarrage, pilotes, `l3fwd`, gestion des buffers et des files.
- Documentation AF_XDP du noyau Linux et guides des fabricants de NIC : UMEM, anneaux et filtres XDP.
- Documentation PTP (IEEE 1588) et des NIC : horodatage matériel, synchronisation et limites de précision.
- Documentation des venues et fournisseurs de market data : spécifications de protocoles, séquences, snapshots et politique de retransmission.
- *Flash Boys* (Michael Lewis) : lecture de contexte, pas une référence technique.
- *Algorithmic and High-Frequency Trading* (Cartea, Jaimungal, Penalva) : contexte académique sur les marchés et les stratégies ; ne remplace pas la documentation des protocoles.

## C.5 Sécurité et sûreté

- OWASP : guides de sécurité applicative et de chaîne d'approvisionnement.
- Documentation MITRE CWE : catalogue de faiblesses logicielles ; utile pour les revues et le fuzzing.
- Documentation des sanitizers et de `libFuzzer` : détection des erreurs mémoire, UB, data races et entrées malformées.
- NIST sur la gestion des secrets et la sécurité de la chaîne logicielle.
- Guides de l'ANSSI sur la sécurité des systèmes industriels et la chaîne d'approvisionnement (contexte réglementaire francophone).

## C.6 Méthode de lecture

Pour chaque sujet, privilégiez dans cet ordre :

1. la norme ou la documentation officielle de l'outil et de la version utilisées ;
2. un ouvrage de référence reconnu pour le modèle mental ;
3. un retour d'expérience mesuré et reproductible ;
4. les articles de blog et vidéos, uniquement comme point d'entrée, à vérifier par la mesure.

Ne copiez jamais un extrait de code trouvé en ligne sans vérifier sa licence, sa portabilité, ses hypothèses et son comportement face aux erreurs.
<!-- DETAIL:FIN -->
