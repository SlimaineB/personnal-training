# Parcours de révision : rust

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Comment consolider tout le cours en une lecture active, sans relire chaque page, tout en sachant retrouver la preuve ou le mécanisme précis ?

## 2. L'intuition

Relisez d'abord les dix idées, puis revenez sur les mécanismes et les mesures qui les justifient.

## 3. La construction mentale

1. **Chaque valeur a un propriétaire unique** ; le move transfère la responsabilité et `Drop` libère à la sortie de portée. `Copy` copie les types simples, `Clone` rend la copie explicite.
2. **Soit plusieurs `&T`, soit un seul `&mut T`** : le borrow checker vérifie l'aliasing à la compilation, et les lifetimes expriment des relations de durée.
3. **La propriété est un choix de conception** : `&str` pour lire, `String` pour posséder, `Cow` pour les deux, indices ou arena pour les graphes. `clone()` n'est pas une solution par défaut.
4. **Génériques pour la performance, `dyn Trait` pour l'hétérogénéité, `enum` pour les protocoles fermés** : choisissez selon le besoin réel et mesurez.
5. **`Result` et `Option` placent l'absence et l'échec dans le type** ; `?` propage et convertit, les bibliothèques exposent des erreurs typées, `panic!` signale un bug et ne traverse jamais une FFI.
6. **`Send` et `Sync` rendent les data races impossibles en code sûr**, mais les races logiques restent votre responsabilité : files bornées, verrous courts, ordre de verrouillage fixe, contention mesurée.
7. **Un `Future` ne progresse que pollé par un runtime** : jamais de blocage dans un worker, `spawn_blocking` pour le travail bloquant, annulation coopérative et opérations idempotentes.
8. **Mesurez avant d'optimiser** : layout, allocations, zéro-copie, buffers réutilisés et profils reproductibles guident des gains réels ; `unsafe` n'est pas une optimisation.
9. **`unsafe` est un contrat local** : invariants documentés par `SAFETY`, API sûre, `Pin` pour l'auto-référence, FFI avec ABI claire, propriété sans ambiguïté et callbacks sans panique, vérifiés par Miri, sanitizers et fuzzing.
10. **La sûreté mémoire ne suffit pas** : auditez et verrouillez les dépendances (`--locked`, `audit`, `deny`, revue des `build.rs`), validez toute entrée, protégez les secrets, livrez des builds reproductibles, observables et réversibles.

## 4. Le mécanisme réel

Cette section propose un plan de révision actif de 2 à 4 heures, à adapter selon vos lacunes. L'objectif n'est pas de relire passivement mais de **produire** : expliquer, coder de mémoire, diagnostiquer des erreurs, refaire les exercices clés.

| Créneau | Contenu | Production attendue |
|---|---|---|
| 20 min | Chapitres 1 et 2 : propriété, emprunts, lifetimes | expliquer move/Copy/drop et les règles d'aliasing sans notes |
| 20 min | Chapitre 3 : traits, dispatch, erreurs | choisir générique/dyn/enum pour trois cas concrets |
| 20 min | Chapitre 4 : concurrence | dessiner un pool de workers avec file bornée et arrêt |
| 20 min | Chapitre 5 : async | expliquer poll/waker, annulation, timeout et backpressure |
| 20 min | Chapitre 6 : performance | citer trois coûts cachés et la démarche de mesure |
| 20 min | Chapitres 7 et 8 : unsafe/FFI et supply chain | rédiger un `SAFETY` et une checklist d'audit |
| 30 min | Chapitre 9 : conception | esquisse d'architecture en couches et choix de limites |
| 20 min | Relecture des pièges et auto-évaluation | dix questions ci-dessous traitées à l'écrit |

**Questions d'auto-évaluation.** 1) Pourquoi `let b = a;` invalide-t-il `a` pour un `String` mais pas pour un `i32` ? 2) Pourquoi `&mut T` est-il invariant en `T` et qu'est-ce que cela empêche ? 3) Quand préférer un `enum` à `dyn Trait` ? 4) Que garantit `?` et comment préserver la cause d'une erreur ? 5) Quelle est la différence entre data race et race condition ? Que vérifient `Send` et `Sync` ? 6) Pourquoi un canal non borné n'est-il jamais une backpressure ? 7) Que se passe-t-il quand on drop un futur en attente ? Pourquoi l'idempotence est-elle nécessaire ? 8) Comment un `Vec` grandit-il, et comment éviter les réallocations quand la taille est connue ? 9) Quelles opérations `unsafe` connaissez-vous et que doit contenir un commentaire `SAFETY` ? 10) Quelles protections appliquez-vous aux dépendances et à la CI ?

**Exercices express.** Écrire un parseur de tokens zéro-copie sur une ligne ; transformer une fonction qui clone en fonction qui emprunte ; remplacer une `Vec<String>` par des `&str` dans un parseur ; corriger un `Mutex` tenu à travers un `.await` ; ajouter une limite de taille à un `read_to_string` ; écrire un `extern "C"` avec `catch_unwind` ; rédiger un `deny.toml` minimal ; ajouter un test de propriété sur un parseur. Faites-les avec le compilateur, pas seulement sur papier : les messages d'erreur sont une partie de la compétence.

**Méthode de diagnostic.** Face à une erreur de borrow checker : lire la note, identifier qui possède, qui emprunte, où l'emprunt commence et se termine ; essayer `&` puis `&mut`, envisager de séparer les champs ou de retourner une valeur. Face à une erreur d'async : vérifier `Send`, `'static`, les verrous tenus à travers `.await` et les types bloquants. Face à un plantage en production : réduire l'entrée, vérifier les bornes, regarder les logs corrélés, reproduire en test avant de corriger.

**Rituel de fin de révision.** Expliquez à voix haute les dix idées ci-dessous sans relire, puis vérifiez la liste. Rejouez un exercice de chaque module. Notez les notions que vous avez dû vérifier : ce sont vos prochaines lectures. Après cette révision, le cours complet et l'examen final permettent de valider les détails et les études de cas.

## 5. L'application

- Refaire les TP et les ateliers du cours en cachant les corrigés.
- Produire une fiche d'une page : définitions, ordres de grandeur, commandes réflexes et pièges.
- Répondre aux quiz des chapitres puis à l'examen final sans relire.

## 6. La vérification

- [ ] Je peux expliquer sans notes : **Chaque valeur a un propriétaire unique**.
- [ ] Je peux expliquer sans notes : **Soit plusieurs `&T`, soit un seul `&mut T`**.
- [ ] Je peux expliquer sans notes : **La propriété est un choix de conception**.
- [ ] Je peux expliquer sans notes : **Génériques pour la performance, `dyn Trait` pour l'hétérogénéité, `enum` pour les protocoles fermés**.
- [ ] Je peux expliquer sans notes : **`Result` et `Option` placent l'absence et l'échec dans le type**.
- [ ] Je peux expliquer sans notes : **`Send` et `Sync` rendent les data races impossibles en code sûr**.
- [ ] Je peux expliquer sans notes : **Un `Future` ne progresse que pollé par un runtime**.
- [ ] Je peux expliquer sans notes : **Mesurez avant d'optimiser**.
- [ ] Je peux expliquer sans notes : **`unsafe` est un contrat local**.
- [ ] Je peux expliquer sans notes : **La sûreté mémoire ne suffit pas**.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->

<!-- DETAIL:FIN -->
