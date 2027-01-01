# Module 5 : Mémoire, performance et programmation systèmes

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Optimiser sans mesurer est une perte de temps. Ce module donne d'abord les **ordres de grandeur** du coût des types et des allocations, puis la démarche de mesure (benchmarks reproductibles, profils, comptage d'allocations). Il se termine par les contextes systèmes (`no_std`, `mmap`, I/O tamponnée) et le cadre d'un `unsafe` justifié.

## 2. L'intuition

> **À retenir**
> - Comprenez le layout et les allocations avant de micro-optimiser ; mesurez d'abord.
> - Zéro-copie, buffers réutilisés et `with_capacity` donnent souvent les plus gros gains.
> - Un benchmark fiable contrôle l'environnement, l'échauffement et `black_box`.
> - `unsafe` est un contrat documenté et testé ; il ne remplace pas une mesure.

## 3. La construction mentale

![Carte du chapitre : Module 5 : Mémoire, performance et programmation systèmes](assets/parcours/05-performance-systemes.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **Layout, pile, tas et coût des types**
- **Itérateurs, allocation et formatage**
- **Mesurer : benchmarks, profils, allocations**
- **Systèmes : no_std, mmap, I/O et unsafe contrôlé**

## 4. Le mécanisme réel

### Layout, pile, tas et coût des types

**Définitions.** Le **layout** d'un type est sa taille, son alignement et la disposition de ses champs. `repr(Rust)` laisse le compilateur réordonner les champs pour réduire le remplissage ; `repr(C)` impose l'ordre du C, nécessaire pour la FFI. La **pile** stocke les valeurs de taille connue à la compilation (dont le triplet d'un `Vec`) ; le **tas** contient les buffers alloués dynamiquement. Un **slice** `&[T]` est un pointeur épais (adresse + longueur) ; `Box<T>` est un pointeur propriétaire vers une valeur sur le tas.

**Analogie.** Un `Vec` est une **étagère extensible** : la longueur dit combien de livres sont rangés, la capacité combien de places sont construites. Quand les livres dépassent la capacité, on déménage toute l'étagère vers une plus grande et on recopie chaque livre. Réserver la bonne capacité évite les déménagements ; réserver 1 000 places pour dix livres immobilise de la place pour rien. Une slice est une **fiche de lecture** (adresse du premier livre + nombre de livres) qui ne possède pas les livres.

**Ordres de grandeur.** `u8` = 1 octet, `u32` = 4, `u64` = 8, `usize` = 8 sur 64 bits. `String` et `Vec<T>` = 24 octets sur la pile (pointeur, longueur, capacité), plus le buffer sur le tas. `Box<T>` = 8 octets sur la pile, plus l'allocation. `Option<u64>` = 16 octets (pas de niche dans les entiers) tandis que `Option<Box<T>>` ou `Option<NonZeroU64>` = 8 octets grâce à la **valeur de niche** (un motif de bits interdit par le type). L'alignement d'un `u64` est 8 ; un `struct { a: u8, b: u64 }` occupe souvent 16 octets à cause du remplissage, tandis qu'un réordonnancement `b` puis `a` peut réduire à 12 ou 16 selon l'alignement global, mesurez avec `std::mem::size_of`.

**Coût de la croissance.** Un `Vec` double généralement sa capacité : pour 1 million d'éléments, on effectue environ 20 réallocations, chacune copiant les éléments existants ; le coût total reste amorti linéaire, mais le pic mémoire peut atteindre le double ou le triple. `Vec::with_capacity(n)` puis `extend` élimine ces copies quand `n` est connu. `shrink_to_fit` libère l'excédent, au prix d'une réallocation.

**Pièges.** Un `Box` par élément dans une collection ajoute une allocation et une indirection par élément ; préférez stocker les valeurs directement. Attention aux `enum` avec une grosse variante : la taille de l'enum est celle de la plus grosse variante plus le discriminant, donc boxer la variante rare (`Box<GrosseVariante>`) réduit la taille de tous les éléments. `mem::size_of` sur un type générique ne doit pas être deviné : imprimez-le.

### Itérateurs, allocation et formatage

Les **itérateurs** sont paresseux et composables : `map`, `filter`, `fold`, `take`, `zip` ne font rien tant qu'on ne consomme pas (`collect`, `for`, `sum`, `count`). Le compilateur monomorphise chaque chaîne et élimine souvent les abstractions ; une boucle indexée équivalente n'est pas nécessairement plus rapide. En revanche, `collect()` matérialise et alloue : collectez seulement quand vous avez besoin de la collection. `collect::<Result<Vec<_>, _>>()` s'arrête à la première erreur et évite les `unwrap` dans une boucle.

**Définitions.** `Cow<'a, T>` (clone-on-write) emprunte tant qu'aucune modification n'est nécessaire et clone en possédé via `to_mut()`. `format!` alloue une nouvelle `String` ; `write!` écrit dans un buffer existant ; `Display`/`Debug` produisent du texte sans nécessairement allouer si l'on écrit dans un buffer. Un **adaptateur** est une méthode d'itérateur qui retourne un nouvel itérateur (`map`, `filter`) sans exécuter le travail.

**Exemple chiffré.** Construire une chaîne avec `s = s + "morceau"` en boucle recopie et réalloue à chaque tour ; pour 10 000 morceaux de 10 octets, cela peut représenter des dizaines de mégaoctets copiés. Utiliser `String::with_capacity(total)` puis `push_str` ne fait aucune réallocation tant que la capacité suffit. De même, `format!("{a}{b}")` dans une boucle chaude alloue à chaque itération ; écrire dans un buffer réutilisé (`String::clear()` conserve la capacité) élimine ces allocations.

**Parsing zéro-copie.** Un parseur efficace renvoie des vues `&str` ou des indices dans le buffer d'entrée plutôt que de nouvelles `String`. Pour un CSV de 100 Mo, copier chaque champ peut doubler la mémoire résidente et déclencher des millions d'allocations ; découper des slices ne coûte qu'un couple pointeur/longueur par champ. `Cow` est utile quand une normalisation est parfois nécessaire (échappement, minuscules) : la plupart des champs restent empruntés, seuls les champs modifiés sont possédés.

**I/O tamponnée.** Lire octet par octet sur un fichier ou un socket sans tampon déclenche un appel système par octet : sur 10 Mo, c'est catastrophique. `BufReader`/`BufWriter` (par exemple 8 à 64 Kio) regroupent les appels ; pour les fichiers mappés en mémoire, `mmap` expose le contenu comme une slice sans copie, au prix de la gestion des pages et des signaux (SIGBUS si le fichier est tronqué). En Tokio, utilisez `AsyncBufReadExt` et des tampons bornés.

**Pièges.** Ne collectez pas un itérateur pour le parcourir une seule fois ; ne formatez pas des logs coûteux quand le niveau est désactivé (vérifiez le niveau avant de construire le message) ; ne mélangez pas `println!` et écriture directe dans le même flux sans raison ; et ne supposez pas qu'un `#[inline]` ou une chaîne d'itérateurs est toujours plus rapide sans mesure.

### Mesurer : benchmarks, profils, allocations

**Définitions.** Un **benchmark** reproductible utilise un échauffement, plusieurs essais, des paramètres contrôlés et `black_box` pour empêcher le compilateur de supprimer le calcul mesuré. Le **profilage** mesure où passe le temps (`perf stat`, `perf record`, flamegraph) ou les allocations (`heaptrack`, `valgrind --tool=massif`, compteur global personnalisé). Un **flamegraph** agrège des échantillons de pile d'appels en rectangles proportionnels au temps.

**Démarche.** 1) Définir l'objectif : latence p99, débit, mémoire résidente, nombre d'allocations. 2) Établir une mesure de référence reproductible et stable (même machine, même charge, mêmes options). 3) Profiler pour trouver le **point chaud** ; ne devinez pas. 4) Optimiser une seule chose à la fois et remesurer. 5) Vérifier que le gain est réel et ne dégrade pas les autres métriques. Sur un service, le temps CPU n'est qu'une partie : la latence d'attente, les allocations et les copies pèsent souvent davantage.

**Outils.** `cargo bench` avec Criterion pour des micro-benchmarks statistiques ; `perf stat -d` pour les compteurs matériels (cycles, branches manquées, cache) ; `perf record`/`perf report` ou `cargo flamegraph` pour le temps par fonction ; `heaptrack` ou un allocateur instrumenté pour les allocations ; `cargo llvm-cov` pour la couverture ; `miri` pour détecter l'UB. Attention aux biais : fréquences turbo, cache froid, nucléation, ordonnancement.

**Exemple de lecture.** Un service qui passe 30 % du temps à parser, 50 % à attendre une base et 20 % à sérialiser : optimiser le parseur de 10 % améliore le temps CPU total de 3 %, mais la latence de bout en bout dépend surtout de la base et des timeouts. À l'inverse, une allocation par requête de 10 000 requêtes/s fait 10 000 allocations/s ; remplacer un `Vec` recréé par un buffer réutilisé peut supprimer l'essentiel de la pression sur l'allocateur.

**Pièges.** Mesurer sans `black_box` peut faire disparaître le code ; mesurer en debug au lieu de release fausse tout ; micro-optimiser une fonction qui ne représente que 2 % du temps ; comparer des machines ou des charges différentes ; oublier que le coût d'une optimisation (complexité, maintenance) doit être justifié. `unsafe` n'est pas une optimisation en soi : il déplace la preuve vers vous.

### Systèmes : no_std, mmap, I/O et unsafe contrôlé

**`no_std`** désigne un contexte sans la bibliothèque standard (embarqué, noyau, chargeur de démarrage) : on dispose de `core` pour les types de base, de `alloc` si un allocateur est fourni, mais pas de `std::fs`, de threads ni d'allocations implicites. Il faut choisir consciemment ce qu'on alloue et gérer les erreurs sans panique imprévue. Une cible `no_std` typique impose aussi une taille de binaire et une RAM très contraintes : chaque `Box`, `Vec` ou formatage se paie.

**I/O bas niveau.** `Read`/`Write` sont les traits de base ; `BufReader`/`BufWriter` ajoutent la tamponisation. Sur Unix, `mmap` projette un fichier dans l'espace d'adressage et permet de le lire comme une slice ; l'écriture nécessite de gérer la synchronisation (`msync`) et les accès concurrents. `O_DIRECT` contourne le cache page mais impose des contraintes d'alignement. Les appels système renvoient souvent un code d'erreur dans `errno` ; `std::io::Error` le convertit, et `ErrorKind` permet de distinguer « interrompu » (`Interrupted`, à réessayer) de « plus de fichiers ouverts » ou « permission refusée ».

**Unsafe contrôlé.** `unsafe` autorise des opérations que le compilateur ne peut pas vérifier (déréférencement de pointeur brut, appel de fonction unsafe, accès à un union, `transmute`, FFI) sans désactiver le borrow checker ni le vérificateur de types. Chaque bloc doit porter un commentaire `// SAFETY:` qui énonce les invariants respectés ; l'API exposée doit rester sûre pour ses appelants. Préférez `MaybeUninit`, `ManuallyDrop`, `bytemuck` et les conversions explicites à `transmute`. Les tests complémentaires (Miri, ASan/UBSan, fuzzing) détectent une partie des erreurs, sans prouver l'absence de bug.

**Exemple.** Un parseur qui lit des entiers dans un buffer réseau peut utiliser `from_ne_bytes` sur des tranches de 4 octets avec vérification de bornes, plutôt qu'un cast de pointeur. Le cast serait plus court mais dépendrait de l'alignement et de l'endianness ; la conversion explicite est sûre et souvent compilée en une seule instruction.

**Pièges.** Convertir un `&[u8]` en `&str` sans vérifier l'UTF-8 est un UB via `from_utf8_unchecked` si les octets sont invalides ; `std::str::from_utf8` est le choix par défaut. Un `Vec` créé depuis un pointeur C avec une capacité erronée provoque une libération invalide. Enfin, en `no_std`, une panique peut être fatale : définissez un comportement de panique cohérent et testez-le.

## 5. L'application

**Objectifs du chapitre**

- Comprendre le layout des types Rust, `Vec`/`String`/`Box`/`Cow`, les allocations et les coûts cachés (clones, collect, formatage).
- Choisir les bonnes structures : slices, itérateurs, small strings, buffers réutilisés, zéro-copie, `BufWriter`.
- Mesurer : benchmarks reproductibles (Criterion), allocations, profiling (`perf`, flamegraph, `heaptrack`), micro-optimisations.
- Utiliser `#[no_std]`, `#[repr]`, `inline`, `unsafe` contrôlé et `mmap`/I/O bas niveau avec discernement.
- Réaliser le TP 5 : réduire les allocations et les temps d'un microbenchmark de parsing/traitement.

**Mise en pratique guidée**

- **5.4 TP 5 : Benchmark et réduction des allocations** — partir d'une implémentation naïve d'un parseur/traitement (par exemple parser des lignes CSV en `Vec<String>`), la mesurer, puis réduire les allocations et le temps.

## 6. La vérification

1. Pourquoi `Vec::with_capacity` peut-il améliorer les performances, et quand est-ce inutile ?
2. Pourquoi `Cow` est-il utile dans un parseur, et quels pièges de durée de vie/échappement ?
3. Pourquoi `Box<dyn Trait>` dans une boucle chaude peut-il coûter cher ?
4. À quoi sert `black_box` dans un benchmark ?
5. Pourquoi `unsafe` doit-il être accompagné de tests Miri/sanitizers, et que ne détectent-ils pas ?

<details>
<summary>Réponses</summary>

1. Parce qu'il évite les réallocations multiples pendant la croissance de la collection :
    - Inutile si la capacité par défaut suffit pour peu d'éléments ou si la collection est petite/rare, et une capacité surestimée gaspille la mémoire.

2. Parce qu'il permet d'emprunter l'entrée sans copie et de posséder seulement quand une transformation est nécessaire :
    - Pièges : durée de vie liée au buffer d'entrée, échappements (JSON, CSV) qui nécessitent une copie, types qui ne peuvent pas emprunter (données générées), et complexité accrue.

3. Parce que chaque appel passe par une vtable (indirection) et empêche souvent l'inlining et les optimisations inter-types :
    - De plus, allouer un `Box` par élément ajoute une allocation et une indirection mémoire.

4. Pour empêcher le compilateur de supprimer ou de plier le calcul mesuré (participe à la mesure sans que le résultat soit optimisé) :
    - Il force une barrière d'optimisation.

5. Parce que Miri détecte une partie des comportements indéfinis (aliasing, OOB, données non initialisées, UB dans le code exécuté) et ASan/UBSan détectent des erreurs en FFI/C sur les chemins testés
    - Ils ne prouvent pas l'absence de bugs, ne couvrent pas tous les chemins et ne détectent pas les courses logiques ou les erreurs de spécification.


> **À retenir**
> - **Layout, `Vec`/`String`, `Cow`, slices** : comprenez les coûts avant de micro-optimiser.
> - **Mesurez les allocations et le temps** avec des harnais reproductibles et des profils ; optimisez ce qui domine.
> - **Zéro-copie et buffers réutilisés** sont souvent les plus gros gains dans les parseurs et services.
> - **`unsafe` = invariants + commentaires + tests (Miri, sanitizers, fuzzing)** ; ne l'utilisez que quand c'est justifié.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Comprendre le layout des types Rust, `Vec`/`String`/`Box`/`Cow`, les allocations et les coûts cachés (clones, collect, formatage).
> - Choisir les bonnes structures : slices, itérateurs, small strings, buffers réutilisés, zéro-copie, `BufWriter`.
> - Mesurer : benchmarks reproductibles (Criterion), allocations, profiling (`perf`, flamegraph, `heaptrack`), micro-optimisations.
> - Utiliser `#[no_std]`, `#[repr]`, `inline`, `unsafe` contrôlé et `mmap`/I/O bas niveau avec discernement.
> - Réaliser le TP 5 : réduire les allocations et les temps d'un microbenchmark de parsing/traitement.

**Durée** : 4 h · **Prérequis** : Modules 1-4 · **TP associé** : TP 5.

## 5.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : savoir utiliser `Vec`, `String`, références, itérateurs et `Result`. Comprendre `size_of` et la différence pile/tas aide, mais les ordres de grandeur sont rappelés dans le module.

Avant d'optimiser, fixez ces mots :

- **Layout** : taille, alignement et disposition des champs d'un type en mémoire. `repr(Rust)` peut réordonner ; `repr(C)` impose l'ordre pour la FFI.
- **Pile / tas** : la pile stocke les valeurs de taille connue (dont le triplet d'un `Vec`) ; le tas contient les buffers alloués dynamiquement.
- **Capacité / longueur** : `Vec` et `String` ont une longueur utile et une capacité réservée ; dépasser la capacité provoque une réallocation qui copie les éléments.
- **Slice / `&str`** : vue empruntée composée d'un pointeur et d'une longueur, sans allocation ni propriété.
- **`Box<T>`** : pointeur propriétaire vers une valeur sur le tas ; utile pour les types récursifs et les gros déplacements, mais chaque `Box` est une allocation.
- **`Cow<'a, T>`** : emprunte tant qu'aucune modification n'est nécessaire, puis clone en possédé (`to_mut()`), utile dans les parseurs et normalisations conditionnelles.
- **Itérateur paresseux** : chaîne d'adaptateurs (`map`, `filter`, `fold`) qui ne s'exécute qu'à la consommation ; `collect()` matérialise et alloue.
- **Zéro-copie** : produire des vues (`&str`, `&[u8]`, indices) sur un buffer d'entrée plutôt que de nouvelles chaînes.
- **Benchmark / `black_box`** : mesure reproductible avec warm-up, plusieurs essais et une barrière qui empêche le compilateur de supprimer le calcul.
- **Profilage** : mesure du temps par fonction et des événements matériels (`perf stat`, `perf record`, flamegraph) ou des allocations (`heaptrack`, `valgrind`, compteur global).
- **`no_std` / `unsafe`** : contexte sans bibliothèque standard (embarqué, noyau) et opérations dont le compilateur ne peut pas prouver les invariants ; chaque `unsafe` exige un contrat `SAFETY` et des tests ciblés.

**Analogie** : un `Vec` est une **étagère extensible** : la longueur dit combien de livres sont rangés, la capacité combien de places sont construites. Quand les livres dépassent la capacité, on déménage toute l'étagère vers une plus grande et on recopie chaque livre. Réserver la bonne capacité évite les déménagements ; réserver 1 000 places pour dix livres immobilise de la place pour rien. Une slice est une **fiche de lecture** (adresse du premier livre + nombre de livres) qui ne possède pas les livres.

```text
pile                                      tas
┌──────────────────────────────┐          ┌──────────────────────────┐
│ String : ptr ────────────────┼─────────▶│ buffer UTF-8 (capacité)  │
│          len | cap           │          │ [h e l l o ...          ]│
└──────────────────────────────┘          └──────────────────────────┘
&str : (ptr vers buffer, len) ──vue──────▶ même buffer, aucune copie
```

Comprendre la performance en Rust commence par le **layout mémoire** : un type possède une taille, un alignement et un ordre de champs qui déterminent les octets réellement déplacés. `Vec<T>` et `String` possèdent un buffer sur le tas et une capacité ; leur croissance réalloue et copie, donc réserver une capacité connue évite des mouvements inutiles. `Cow<'a, T>` représente une valeur empruntée ou possédée et permet de ne cloner que lorsqu'une modification est nécessaire ; les slices et `&str` sont des vues sans propriété, utiles pour éviter des copies.

Les **itérateurs** sont une abstraction à coût nul dans le bon cas : le compilateur peut les transformer en boucles optimisées, mais la chaîne d'adaptateurs et les closures capturent parfois plus que prévu. `Box<dyn Trait>` entraîne une allocation et une indirection ; `enum` ou génériques peuvent l'éviter. La **zéro-copie** consiste à prêter des vues sur un buffer plutôt qu'à allouer de nouvelles chaînes, à condition de maîtriser les lifetimes et la durée de vie du buffer source.

Le profilage doit précéder l'optimisation : temps CPU vs temps d'attente, allocations, cache misses, tailles de structures, contention, latence de queue. Les benchmarks reproductibles comparent des distributions et non une seule moyenne ; les microbenchmarks doivent être isolés des optimisations trop agressives et vérifiés en assembleur ou avec `perf`. Enfin, les contraintes systèmes (alignement, `no_std`, absence d'allocateur, ABI) changent les choix : le module montre comment mesurer le coût réel plutôt que de croire qu'une abstraction Rust est gratuite par principe.

## 5.1 Layout et coût des types

- **`#[repr(Rust)]`** (par défaut) : le compilateur peut réordonner les champs pour réduire le padding ; ne vous en servez pas pour l'ABI/FFI. **`#[repr(C)]`** pour l'interopérabilité C, **`#[repr(transparent)]`** pour un newtype sans surcoût, **`#[repr(u8)]`** etc. pour les enums à discriminant contrôlé.
- **Taille** : `size_of::<T>()`, `align_of::<T>()` ; les énumérations avec données peuvent être plus grandes qu'attendu (discriminant + payload), les `Option<&T>`/`Option<NonZeroU32>` bénéficient de la niche (pas de surcoût), mais pas les `Option<u32>` ordinaires (sauf niche). `enum` avec variantes de tailles très différentes → penser à `Box` pour la grande variante si la taille importe.
- **`Vec<T>`** : pointeur + capacité + longueur ; `push` peut réallouer (croissance amortie), `with_capacity`/`reserve` évitent les réallocations dans une boucle connue. `String` est un `Vec<u8>` UTF-8 ; concaténation dans une boucle → `String::with_capacity` + `push_str` ; `format!` alloue à chaque appel.
- **Slices** : `&[T]`/`&mut [T]`/`&str` sont pointeur + longueur (fat pointers), sans propriété ; les utiliser dans les API évite les copies et les génériques inutiles. `Vec::drain`, `retain`, `split_off`, `truncate` permettent de manipuler sans réallouer quand c'est possible.
- **`Box<T>`** : allocation tas + pointeur (taille d'un pointeur), utile pour les types récursifs, les gros types déplacés, les traits objets ; chaque `Box` est une allocation, coûteuse dans un hot path. `Box<[T]>`/`Box<str>` pour une taille fixe sans capacité.
- **`Cow<'a, T>`** : emprunte ou possède ; utile pour les parseurs, les transformations conditionnelles, les API qui évitent les copies. `to_mut()` clone si nécessaire.
- **`Rc`/`Arc`** : comptage de références (atomique pour `Arc`), allocation + surcoût ; `Arc` est indispensable pour le partage entre threads, mais chaque clone fait un `fetch_add` (contention possible). Préférez les références empruntées/indices quand la durée de vie le permet.
- **Small vectors/strings** (crates : `smallvec`, `arrayvec`, `compact_str`, `smol_str`) : stockent les petites valeurs inline pour éviter les allocations ; à utiliser quand les mesures montrent un bénéfice.

**Zéro-copie** : parser des `&[u8]`/`&str` en produisant des slices ou des indices au lieu de `String` ; utiliser `memchr`, `nom`, `winnow`, `bytes::Bytes` (références comptées sur des buffers réseau), `serde` avec `#[serde(borrow)]`/`Cow` pour désérialiser sans copier quand le format le permet (attention aux échappements et validations). Les API `AsRef<[u8]>`/`BufRead` évitent de forcer une allocation.

### 5.1.1 Coût réel de la croissance et du layout

La croissance d'un `Vec` double généralement la capacité à chaque réallocation (politique `RawVec`). Partir de zéro et pousser 1 000 000 d'éléments provoque une vingtaine de réallocations (capacités 4, 8, 16, …, 1 048 576) et recopie au total environ 1,05 million d'éléments, soit à peu près le contenu final ; avec `Vec::with_capacity(1_000_000)`, il n'y a qu'une allocation et aucune recopie. Le coût est réel quand l'élément est gros (une structure de 128 octets : environ 128 Mio copiés inutilement) ou quand la collection est construite dans une boucle chaude. À l'inverse, réserver une capacité surestimée gaspille de la mémoire : un vecteur de 100 éléments réservé à 1 million occupe 8 Mio (ou plus selon la taille d'élément) jusqu'à sa libération. Estimez la taille finale, ou utilisez `size_hint` d'un itérateur (par exemple `iter.collect::<Vec<_>>()` s'en sert pour une partie de la réservation).

Le layout des éléments compte autant que le nombre d'allocations. Un `Vec<Enregistrement>` parcouru pour lire un seul champ charge en cache tous les autres ; un layout `SoA` (plusieurs `Vec` parallèles) ou un tableau d'indices améliore la localité. Une structure `u8, u64, u8` occupe 16 octets en `repr(Rust)` réordonné contre 24 en `repr(C)` : sur 10 millions d'entrées, l'écart représente 80 Mo. Mesurez les défauts de cache (`perf stat -e cache-misses,LLC-load-misses`) avant de réorganiser : un gain de 30 % sur la mémoire se traduit directement quand le traitement est limité par la bande passante.

## 5.2 Itérateurs, allocation et formatage

Les itérateurs sont paresseux et composables (`map`, `filter`, `fold`, `find`, `zip`, `chunks`, `windows`) ; bien écrits, ils se compilent souvent en boucles efficaces. Pièges : `collect()` alloue une collection (parfois nécessaire) ; `collect::<Vec<_>>()` dans une boucle chaude alloue à chaque itération ; `format!` alloue ; `to_string()`/`clone()` sur des chaînes dans un hot path. Préférez :

- écrire dans un buffer réutilisé (`String`/`Vec` avec `clear()` puis `push_str`/`extend`) ;
- utiliser `std::fmt::Write` pour formater dans un `String` sans `format!` temporaire ;
- itérer sur des références (`iter()`), éviter `.clone()` pour satisfaire le borrow checker ;
- utiliser `std::io::BufWriter`/`BufReader` pour les I/O, et des buffers de taille adaptée ; `write!` sur un `BufWriter` plutôt que `println!` dans une boucle ;
- attention à `println!` qui verrouille stdout à chaque appel et peut être lent/contention ; pour les logs, utilisez une bibliothèque (`tracing`, `log`) avec filtrage et échantillonnage.

### 5.2.1 Itérateurs et I/O tamponnée

Un itérateur bien écrit ne coûte rien à l'exécution : `v.iter().filter(|x| **x > 10).map(|x| x * 2).sum::<i32>()` se compile en une boucle sans allocation, car les adaptateurs génériques s'inlinent et se fusionnent. Chaque `collect()` matérielise en revanche une collection et alloue ; `collect::<Vec<_>>()` dans une boucle interne est un signal à vérifier. `iter()` prête des références et laisse le compilateur optimiser, tandis que `into_iter()` consomme la collection et peut réutiliser son buffer. Les bornes (`v[i]`) restent vérifiées, mais le compilateur élimine souvent la vérification dans `for x in &v` ; `get_unchecked` doit être réservé à un profil qui montre ce coût. Les chaînes avec `zip`, `rev` ou certaines fermetures peuvent empêcher la vectorisation : comparez avec une boucle indexée sur les données réelles.

L'I/O non tamponnée domine souvent une boucle apparemment légère. Chaque `println!` acquiert le verrou de `stdout` et effectue une écriture ; 100 000 lignes de 40 octets peuvent générer 100 000 appels système, alors qu'un `BufWriter` de 8 Kio n'en fait que quelques centaines. `BufReader` regroupe de même les lectures et `read_line` évite un `read` par ligne. Trop petit, le tampon multiplie les appels système ; trop grand, il gaspille la mémoire par connexion et retarde les petits messages. 8 à 64 Kio est un point de départ courant pour des lignes réseau, à ajuster selon la taille des messages et le nombre de connexions.

**Mesurer les allocations** : `valgrind --tool=massif`, `heaptrack`, `dhat`, ou un allocateur global de comptage en test (wrapper autour de `System` avec `AtomicUsize` et `#[global_allocator]`) ; `criterion` pour les benchmarks, `perf stat`/`perf record`, `flamegraph` (`cargo flamegraph`). Ne mesurez pas avec `println!` dans la boucle ; séparez le warm-up, utilisez `std::hint::black_box` pour éviter les optimisations excessives, et répétez.

Voici un compteur d'allocations minimal, prêt à copier dans un binaire de test ou un exemple Cargo :

```rust
use std::alloc::{GlobalAlloc, Layout, System};
use std::sync::atomic::{AtomicUsize, Ordering};

struct Compteur;
static ALLOCS: AtomicUsize = AtomicUsize::new(0);
static OCTETS: AtomicUsize = AtomicUsize::new(0);

unsafe impl GlobalAlloc for Compteur {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        ALLOCS.fetch_add(1, Ordering::Relaxed);
        OCTETS.fetch_add(layout.size(), Ordering::Relaxed);
        System.alloc(layout)
    }
    unsafe fn dealloc(&self, ptr: *mut u8, layout: Layout) {
        System.dealloc(ptr, layout);
    }
}

#[global_allocator]
static A: Compteur = Compteur;

fn main() {
    let avant = ALLOCS.load(Ordering::Relaxed);
    let mut sortie = String::with_capacity(8_192);
    for i in 0..1000 {
        use std::fmt::Write;
        let _ = write!(sortie, "{i},");
    }
    let apres = ALLOCS.load(Ordering::Relaxed);
    println!("allocations: {}, octets demandés: {}, sortie: {}",
        apres - avant, OCTETS.load(Ordering::Relaxed), sortie.len());
}
```

**Lecture pas à pas du compteur.** `Compteur` implémente `GlobalAlloc` en déléguant à `System` : chaque `alloc` incrémente d'abord les deux compteurs atomiques avec `Relaxed`, puis appelle l'allocateur système. `#[global_allocator]` installe cette implémentation pour tout le binaire. Dans `main`, `let avant` capture le compteur juste avant la boucle ; `String::with_capacity(64)` réserve un buffer, puis `write!(sortie, "{i},")` utilise `std::fmt::Write` pour ajouter les nombres sans créer de `String` temporaire par itération. `apres - avant` doit valoir zéro avec une capacité suffisante (`8 192` ici pour environ 4 Kio de sortie) ; si vous remplacez `write!` par `format!`, le compteur augmente à chaque tour. Le `println!` final alloue lui-même après la mesure, ce qui ne fausse pas la différence.

Ce compteur mesure les appels à l'allocateur global, pas la mémoire résidente réelle : il ignore les `mmap` directs, la fragmentation et les allocations faites par le système avant `main`, et il ajoute lui-même un coût atomique qui peut fausser un benchmark très court. Il est néanmoins excellent pour comparer deux versions d'un parseur (par exemple `Vec<String>` contre `Vec<&str>`), car il rend visible chaque `to_string()`, `format!` ou `collect()` dans une boucle. Pour un benchmark de temps, utilisez `std::hint::black_box` autour de l'entrée et du résultat, faites un warm-up, mesurez plusieurs itérations et comparez des médianes ; pour une mesure de mémoire, `heaptrack` ou `valgrind --tool=massif` donnent une vue des allocations et des pics. Rappelez-vous que le compilateur peut supprimer un calcul dont le résultat n'est pas utilisé : `black_box` empêche cette optimisation, mais ne remplace pas une charge réaliste.

> **Erreur de débutant** : conclure « zéro-copie = plus rapide » ou « `with_capacity` = plus rapide » sans mesurer. Une version zéro-copie peut ajouter des branches, compliquer le code et perdre la vectorisation ; une capacité surestimée gaspille la mémoire et peut faire échouer une allocation. De même, un benchmark sans `black_box`, sans warm-up et sur une seule exécution mesure surtout le bruit. Écrivez d'abord la version naïve correcte, mesurez allocations et temps, puis ne gardez que les optimisations qui déplacent réellement le profil.

## 5.3 Systèmes : `no_std`, `mmap`, I/O, unsafe contrôlé

- **`#![no_std]`** : pour l'embarqué, les noyaux, les bibliothèques sans allocation ; nécessite `core`/`alloc`, un panic handler, et souvent une cible personnalisée. `#[no_main]`, `#[panic_handler]`, `global_allocator` sont des points d'entrée à connaître. Rust standard reste la norme pour les services ; `no_std` est un outil pour les contextes contraints.
- **`mmap`/`io_uring`** : via crates (`memmap2`, `io-uring`, `nix`, `rustix`) ou FFI ; attention aux invariants `unsafe` (mapping valide, fichier non tronqué, alignements, durée de vie, SIGBUS), aux permissions, aux TLB/`madvise`, et à la portabilité. `rustix`/`nix` offrent des wrappers sûrs pour beaucoup d'appels système ; vérifiez la couverture et les versions.
- **`unsafe` contrôlé** : accès à des pointeurs/FFI, `transmute` (à éviter presque toujours), `from_raw_parts`, `get_unchecked` (après vérification de borne), `ManuallyDrop`. Chaque utilisation doit avoir un commentaire `// SAFETY:` expliquant pourquoi les invariants sont respectés ; testez avec Miri (détecte UB dans le code testé), ASan/UBSan en nightly pour la FFI, et fuzzing.
- **`#[inline]`** : laissez le compilateur décider ; `#[inline(always)]` peut augmenter la taille et le temps de compilation ; `#[cold]` pour les chemins d'erreur, `#[inline(never)]` pour les mesures. Vérifiez l'assembleur avant de micro-optimiser.
- **Panique et `panic = "abort"`** : en `no_std`/embarqué, ou pour réduire la taille ; en service, `panic = "unwind"` permet de rattraper (`catch_unwind`, tâches Tokio) mais ajoute du code et du coût. Ne comptez pas sur `catch_unwind` pour la logique normale ; documentez le comportement en cas de panique.
- **LTO, codegen-units, target-cpu** : `lto = "thin"/true`, `codegen-units = 1`, `-C target-cpu=native` (ou un CPU baseline pour la portabilité) peuvent améliorer les performances ; à mesurer et à documenter dans la CI (binaire non portable si `native`). Attention à la reproductibilité et à la sécurité du build.

### 5.3.1 Lire un profil avant d'optimiser

`perf stat` répond d'abord à « où part le temps ? » : `task-clock` et `context-switches` distinguent un programme CPU-bound d'un programme qui attend ; `instructions` et `cycles` donnent l'IPC, un IPC très bas signalant des blocages mémoire ou des branches imprévues ; `cache-misses`, `branch-misses` et `page-faults` orientent vers le layout, les branchements ou l'allocation. Un IPC de 0,4 avec beaucoup de `LLC-load-misses` sur un parcours de `Vec` suggère un accès irrégulier ou un layout trop gros ; un IPC élevé avec peu de misses oriente vers du calcul pur. `perf record -g` et un flamegraph montrent les fonctions chaudes, `perf annotate` vérifie si les bornes, divisions ou appels subsistent. `strace -c` complète pour les appels système : un nombre élevé de `read`/`write`/`futex` pointe vers une I/O non tamponnée ou une contention invisible dans un profil CPU.

Pour les benchmarks, distinguez temps total et latence : un harnais qui mesure la moyenne masque les queues de latence ; en production, regardez médiane, p99 et p999, et évitez la *coordinated omission* (ne pas compter l'attente des requêtes non encore émises). Fixez la charge, la taille des données, les threads, le mode `--release`, faites un warm-up et plusieurs essais pour donner une dispersion. `criterion` fournit médianes et intervalles ; un harnais maison suffit avec `Instant`, `black_box` et plusieurs milliers d'itérations, à condition de ne pas chronométrer du code éliminé par le compilateur.

> **En production / DevOps** : un service HFT se juge sur la latence de queue (p99/p999) et la stabilité de la mémoire, pas sur la moyenne d'un microbenchmark. Mesurez les allocations par requête et la RSS sous charge ; une baisse du temps CPU peut être annulée par une hausse des défauts de cache ou de la variabilité. Les options `target-cpu=native`, LTO et les allocations sur mesure augmentent le risque de build non reproductible : documentez-les dans la CI et fournissez un binaire par architecture.

## 5.4 TP 5 : Benchmark et réduction des allocations

**Objectif** : partir d'une implémentation naïve d'un parseur/traitement (par exemple parser des lignes CSV en `Vec<String>`), la mesurer, puis réduire les allocations et le temps.

**Lecture pas à pas du TP.** Gardez la sortie de la version naïve comme oracle : chaque optimisation doit produire exactement les mêmes lignes, y compris sur les lignes vides, les champs entre guillemets et les nombres invalides. Mesurez d'abord le nombre d'allocations par ligne et le temps total sur un fichier de taille réaliste ; remplacez ensuite `Vec<String>` par `Vec<&str>` ou un itérateur de champs empruntés, puis vérifiez que les allocations chutent et que la sortie reste identique. Ne passez à `unsafe` ou à un parseur manuel que si le profil montre que les bornes ou les conversions dominent, et prouvez-le par un test de propriété ou de fuzzing.

**Étape 1 : Baseline**. Écrivez la version naïve : lit un fichier ou un buffer, découpe en `Vec<String>`/`Vec<Vec<String>>`, calcule une somme/filtre, écrit un résultat. Mesurez avec `criterion` (ou un harnais simple avec `Instant` et `black_box`) sur des entrées de tailles variées, et comptez les allocations avec un allocateur de test ou `heaptrack`. Notez le temps, la mémoire et le nombre d'allocations.

**Étape 2 : Zéro-copie**. Remplacez les `String` par des slices empruntant le buffer d'entrée (ou `Bytes`/`&str`), utilisez `split`/`split_once`/`memchr`, évitez `collect` inutile, parsez les nombres directement depuis `&str` (`parse` ou parseur manuel), réutilisez les buffers de sortie. Comparez les allocations et le temps. Expliquez les différences.

**Étape 3 : Profiling**. Utilisez `perf record`/`flamegraph` pour trouver la fonction chaude, `perf annotate`/`cargo asm` pour vérifier les divisions, allocations, branches, bornes (`get_unchecked` seulement après mesure et preuve de borne). Testez `target-cpu=native` (sur une machine dédiée) et l'effet des options de compilation. Documentez ce qui a réellement amélioré les performances.

**Étape 4 : Robustesse**. Ajoutez des tests de propriété/fuzzing (`proptest`, `cargo-fuzz`) pour comparer la version optimisée à la version naïve sur des entrées aléatoires (mêmes résultats, y compris erreurs). Vérifiez qu'aucune optimisation n'a introduit de panique sur des entrées invalides.

**Critères de réussite** : vous avez une mesure avant/après reproductible, une réduction documentée des allocations, aucune régression de correction (tests/fuzzing), et vous savez expliquer chaque optimisation.

> **À savoir expliquer** : pourquoi un `Vec` réalloue et copie ses éléments, quand `Cow` évite une copie, pourquoi `black_box` est nécessaire dans un benchmark, et pourquoi Miri/sanitizers ne prouvent pas l'absence de tous les bugs.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| Benchmark trop optimisé/supprimé | Résultat inutilisé, compilation constante | `black_box`, résultat imprimé, regarder l'assembleur |
| Allocations inattendues | `format!`, `clone`, `collect`, `to_string` dans une boucle | Buffers réutilisés, `write!`, slices, `Cow` |
| Version zéro-copie plus lente | Complexité accrue, branches, manque de vectorisation | Mesurer sur charges réelles, simplifier, profiler |
| `unsafe` provoque Miri/sanitizer | Invariants violés, aliasing, bornes | Corriger ou revenir au safe, ajouter tests |
| Binaire `native` non portable | `target-cpu=native` | CI multi-cibles, baseline documenté, build par architecture |

## 5.5 Vérifiez votre compréhension

1. Pourquoi `Vec::with_capacity` peut-il améliorer les performances, et quand est-ce inutile ?
2. Pourquoi `Cow` est-il utile dans un parseur, et quels pièges de durée de vie/échappement ?
3. Pourquoi `Box<dyn Trait>` dans une boucle chaude peut-il coûter cher ?
4. À quoi sert `black_box` dans un benchmark ?
5. Pourquoi `unsafe` doit-il être accompagné de tests Miri/sanitizers, et que ne détectent-ils pas ?

**Éléments de réponse**

1. Parce qu'il évite les réallocations multiples pendant la croissance de la collection :
    - Inutile si la capacité par défaut suffit pour peu d'éléments ou si la collection est petite/rare, et une capacité surestimée gaspille la mémoire.

2. Parce qu'il permet d'emprunter l'entrée sans copie et de posséder seulement quand une transformation est nécessaire :
    - Pièges : durée de vie liée au buffer d'entrée, échappements (JSON, CSV) qui nécessitent une copie, types qui ne peuvent pas emprunter (données générées), et complexité accrue.

3. Parce que chaque appel passe par une vtable (indirection) et empêche souvent l'inlining et les optimisations inter-types :
    - De plus, allouer un `Box` par élément ajoute une allocation et une indirection mémoire.

4. Pour empêcher le compilateur de supprimer ou de plier le calcul mesuré (participe à la mesure sans que le résultat soit optimisé) :
    - Il force une barrière d'optimisation.

5. Parce que Miri détecte une partie des comportements indéfinis (aliasing, OOB, données non initialisées, UB dans le code exécuté) et ASan/UBSan détectent des erreurs en FFI/C sur les chemins testés
    - Ils ne prouvent pas l'absence de bugs, ne couvrent pas tous les chemins et ne détectent pas les courses logiques ou les erreurs de spécification.


> **À retenir**
> - **Layout, `Vec`/`String`, `Cow`, slices** : comprenez les coûts avant de micro-optimiser.
> - **Mesurez les allocations et le temps** avec des harnais reproductibles et des profils ; optimisez ce qui domine.
> - **Zéro-copie et buffers réutilisés** sont souvent les plus gros gains dans les parseurs et services.
> - **`unsafe` = invariants + commentaires + tests (Miri, sanitizers, fuzzing)** ; ne l'utilisez que quand c'est justifié.
<!-- DETAIL:FIN -->
