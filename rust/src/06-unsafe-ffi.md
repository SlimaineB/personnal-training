# Module 6 : Unsafe, FFI, Pin et interopérabilité

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

`unsafe` ne désactive ni le borrow checker ni le vérificateur de types : il ouvre la porte à quelques opérations que le compilateur ne sait pas prouver, et vous en devenez le garant. La FFI (interface de fonctions étrangères, ici C) est le cas d'usage principal, avec les structures auto-référentes et les optimisations mémoire. Ce module apprend à écrire une frontière `unsafe` étroite, documentée et testée, plutôt qu'à répandre du `unsafe` dans le code métier.

## 2. L'intuition

> **À retenir**
> - `unsafe` est un contrat d'invariants accompagné d'un commentaire `SAFETY` et d'une API sûre.
> - Préférez les conversions explicites (`MaybeUninit`, `ManuallyDrop`, `bytemuck`) à `transmute`.
> - `Pin` fixe les données auto-référentes ; ne l'ajoutez pas sans comprendre quel champ doit rester stable.
> - FFI : ABI claire, propriété documentée, callbacks sans panique, validation à la frontière.

## 3. La construction mentale

![Carte du chapitre : Module 6 : Unsafe, FFI, Pin et interopérabilité](assets/parcours/06-unsafe-ffi.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **Ce que signifie unsafe**
- **Pin, Unpin et auto-référence**
- **Interopérabilité C : ABI, layout et propriété**
- **Vérifier l'unsafe : outillage et méthode**

## 4. Le mécanisme réel

### Ce que signifie unsafe

**Définitions.** Le **comportement indéfini** (UB, undefined behavior) est une situation où le programme n'a plus aucune sémantique garantie : lecture non initialisée, accès hors bornes, aliasing invalide, références nulles ou désalignées, panique à travers une ABI C, `transmute` incompatible. Les symptômes peuvent apparaître très loin de la faute, ou ne jamais apparaître dans vos tests. Un **invariant de sûreté** est une condition que le code sûr attend et que le code `unsafe` doit garantir : pointeur valide, aligné, initialisé, vivant assez longtemps, unicité d'emprunt. Un **bloc `unsafe`** autorise une liste précise d'opérations (déréférencement de pointeur brut, appel d'une fonction `unsafe`, accès à un `union`, accès à un champ de `static mut`, `transmute`) qui restent sinon interdites.

**Analogie.** `unsafe` est un **passage de douane** : dans la zone sûre, le compilateur contrôle tout ; à la frontière, vous signez une déclaration (« ce pointeur est aligné et vivant », « cette allocation appartient à C », « cette callback ne panique pas »). Le commentaire `// SAFETY:` est cette déclaration. Sans lui, le relecteur ne peut pas savoir pourquoi l'opération est valide, et le prochain changement de code le cassera sans avertissement.

**Outils de base.** Un **pointeur brut** `*const T` ou `*mut T` porte une adresse et une **provenance** (l'allocation d'origine) ; il peut être nul ou invalide et ne se déréférence qu'avec un contrat. `MaybeUninit<T>` représente un emplacement non initialisé ; on ne lit `T` qu'après initialisation complète, ce qui compte pour les types à niches où toute valeur de bits n'est pas valide. `ManuallyDrop<T>` empêche le destructeur automatique ; il sert à transférer la propriété à une API externe, au risque d'une fuite ou d'une double libération. `mem::transmute` réinterprète les bits sans contrôle : évitez-le au profit de `from_le_bytes`, `as`, `bytemuck` ou conversions explicites.

**Règles d'écriture.** Isolez chaque opération `unsafe` dans une petite fonction ou un module, exposez une API **sûre** dont les invariants sont vérifiés à l'entrée, et documentez la section `# Safety` des fonctions `unsafe` publiques. Écrivez le commentaire `SAFETY` avant le code, avec les invariants concrets, puis ajoutez des tests ciblés (cas limites, pointeurs nuls, chaînes vidées, tailles extrêmes). Les preuves partielles que sont Miri, ASan/UBSan, fuzzing et revue humaine se complètent ; aucune ne garantit l'absence totale d'UB.

**Pièges.** `unsafe` n'est pas un raccourci de performance : déréférencer un pointeur brut sans bornes peut être plus lent qu'une slice vérifiée à cause des aliasing rules et empêcher des optimisations. Ne mélangez pas `unsafe` et code métier dans un même gros bloc : un bloc de 200 lignes est invérifiable. Et ne croyez pas qu'un test qui passe sous Miri prouve la sûreté : Miri vérifie un modèle, pas toutes les entrées ni toutes les cibles.

### Pin, Unpin et auto-référence

**Définitions.** `Pin<P>` est un pointeur qui garantit que la valeur pointée ne sera pas déplacée tant que le pin vit. `Unpin` est un trait automatique marquant les types qu'on peut déplacer sans casser de références internes ; la plupart des types ordinaires sont `Unpin`. Un type **auto-référent** contient un pointeur vers une partie de lui-même (par exemple un futur qui stocke un pointeur vers ses variables locales). Le **pinage structurel** désigne la décision, pour un type composite, de pinner ou non chacun de ses champs ; les macros `pin_project` aident à écrire ces projections sans `unsafe`.

**Analogie.** `Pin` est un **clou qui fixe le meuble au sol** : on peut encore lire ou modifier ce qui est dedans, mais on ne le déplace plus, car des câbles internes relient ses tiroirs. `Unpin` est une étiquette « ce meuble n'a pas de câble interne, on peut le déplacer ». Un futur async est un meuble câblé : ses `.await` peuvent créer des références vers ses locaux, d'où le pinage.

**Pourquoi c'est important.** La machine à états produite par `async fn` peut être auto-référente. Le runtime la place sur le tas (`Box::pin`) ou dans un emplacement stable avant de la poller, et ne la déplace plus. `Pin` empêche l'utilisateur de faire `mem::replace` ou `swap` sur la valeur épinglée sans `unsafe`. Pour les futurs écrits à la main, on implémente `Future` avec `Pin<&mut Self>` et on projette les champs avec précaution ; pour la majorité du code, on n'écrit jamais `Pin` soi-même.

**Cas FFI et données stables.** Certaines bibliothèques C conservent un pointeur vers une structure Rust après l'appel (callbacks, handles opaques). Si la structure bouge, le pointeur devient pendouillant : allouez-la en `Box` (adresse stable) ou épinglez-la, et documentez que l'adresse reste valide jusqu'à la destruction. Inversement, ne renvoyez jamais à C un pointeur vers une variable de pile locale.

**Pièges.** `Pin<Box<T>>` ne rend pas un `T` magiquement immobile si vous accédez à `&mut T` sans précaution : c'est le contrat d'API qui garantit qu'aucun `mem::swap` n'a lieu. Ne dérivez pas `Unpin` sur un type qui contient un champ auto-référent : vous autorisez le déplacement qui casse l'invariant. Enfin, `Pin` n'est pas une solution de synchronisation ; il ne protège pas les accès concurrents.

### Interopérabilité C : ABI, layout et propriété

**Définitions.** L'**ABI** (Application Binary Interface) est la convention d'appel, de nommage et de disposition des types à la frontière avec un autre langage. `#[repr(C)]` impose l'ordre et l'alignement des champs compatibles C ; `#[no_mangle]` expose un symbole sans nom mangé ; `extern "C" fn` déclare une fonction appelable depuis C. Les types Rust comme `String`, `Vec` ou `&str` ne sont **pas** compatibles avec C : il faut utiliser des pointeurs, des longueurs, `CString`/`CStr` pour les chaînes terminées par un octet nul, et des types à taille fixe (`u32`, `i64`, `c_int`) pour les entiers.

**Propriété à la frontière.** Chaque transfert de mémoire doit avoir un propriétaire unique et documenté. Un motif classique : Rust alloue un `Box<T>`, le passe à C via `Box::into_raw`, C l'utilise et le renvoie, puis Rust le récupère avec `Box::from_raw` pour le détruire. Si C doit libérer, fournissez une fonction `extern "C"` de destruction et documentez l'allocateur ; ne laissez jamais deux côtés libérer le même bloc. Pour une chaîne, `CString::into_raw` et `CString::from_raw` suivent le même principe ; côté C, un pointeur reçu n'est valable que pendant la durée convenue.

**Callbacks et `user_data`.** Une bibliothèque C appelle souvent une fonction de rappel avec un pointeur opaque. Le motif sûr consiste à passer un `Box<T>` converti en `*mut c_void` (`user_data`), et la callback `extern "C"` le reconvertit pour accéder à l'état Rust. Toute **panique ne doit jamais traverser la frontière** : `extern "C"` qui panique est un UB (ou un abort selon les versions et options). Enveloppez le corps dans `std::panic::catch_unwind` si la callback peut échouer, ou déclarez que la panique est impossible et testez-le. Ne stockez pas de référence Rust dans `user_data` sans garantie de durée de vie ; préférez un pointeur possédé jusqu'à l'appel de destruction.

**Exemple de flux.** Un analyseur C fournit des tokens via une callback. Côté Rust, on construit un `Contexte { compteur, erreurs }` en `Box`, on passe `user_data = &mut *contexte as *mut _ as *mut c_void`, la callback reçoit le pointeur, vérifie le cas nul, reconvertit en `&mut Contexte` pour la durée de l'appel et traite le token. Après l'appel, on récupère le `Box` avec `Box::from_raw` et on inspecte le résultat. Chaque ligne `unsafe` correspond à une phrase du contrat : pointeur non nul, aligné, vivant pendant l'appel, accès exclusif.

**Validations.** Un wrapper sûr doit vérifier à l'entrée : pointeurs non nuls, tailles crédibles, encodage UTF-8 (`CStr::to_str` ou `from_utf8`), entier dans les bornes, version d'ABI. Refusez plutôt que de déborder. Si la bibliothèque C attend une chaîne terminée par `\0`, ne passez pas un `&str` directement : `CString::new` échoue si la chaîne contient un octet nul, ce qui est préférable à une troncature silencieuse.

**Pièges.** Utiliser `CString` mais garder un pointeur après le drop de la `CString` ; oublier `#[repr(C)]` sur une structure partagée ; supposer que `bool` C et `bool` Rust ont la même représentation pour toutes les ABI ; passer une longueur en `usize` à une API qui attend `u32` ; ne pas vérifier qu'un callback C n'est pas appelé après la destruction de l'état. Chaque piège de ce type est un bug mémoire, pas un simple décalage fonctionnel.

### Vérifier l'unsafe : outillage et méthode

**Outils.** **Miri** interprète le code et détecte une partie des UB (accès hors bornes, aliasing, use-after-free, données non initialisées) sur des tests et des petites entrées. **ASan** (AddressSanitizer) détecte les erreurs mémoire à l'exécution, **UBSan** les comportements indéfinis du C/C++, **TSan** les data races dans du code mixte. Le **fuzzing** (`cargo-fuzz`, `libFuzzer`, `AFL`) génère des entrées malformées pour les parseurs et les frontières. Ces outils ont chacun un coût, une couverture et des angles morts ; combinez-les selon le risque.

**Méthode de revue.** Pour chaque `unsafe` : quel invariant ? qui le garantit ? que se passe-t-il si l'appelant viole le contrat (documenté comme UB ou panique contrôlée) ? la durée de vie est-elle prouvée par le type ou seulement par un commentaire ? existe-t-il un test qui exerce le cas limite ? Peut-on réduire la surface en encapsulant l'opération dans une fonction sûre plus petite ? Un `unsafe` de 3 lignes relisible est préférable à un bloc de 50 lignes.

**Frontière de panique.** Documentez et testez le comportement en cas d'erreur C : codes de retour, `errno`, pointeurs nuls. Côté Rust, `catch_unwind` exige `UnwindSafe` ; ne l'utilisez pas comme contrôle de flux. En compilation `panic = "abort"`, une panique tue le processus : c'est acceptable pour un binaire qui préfère redémarrer, pas pour une bibliothèque insérée dans un processus hôte.

**Pièges.** Croire que Miri valide les performances ; il est très lent. Croire que le fuzzing prouve la sûreté : il trouve ce qu'il trouve dans le temps imparti. Oublier de tester la version release, où les débordements enveloppent et où l'optimiseur exploite les UB. Et surtout, ajouter `unsafe` pour « gagner 5 % » sans mesure ni revue : le coût de maintenance dépasse largement le gain.

## 5. L'application

**Objectifs du chapitre**

- Comprendre les invariants que Rust garantit en code sûr et les responsabilités que `unsafe` transfère au programmeur.
- Écrire et auditer des blocs `unsafe` corrects : pointeurs bruts, `MaybeUninit`, `from_raw_parts`, `ManuallyDrop`, `transmute` (à éviter).
- Comprendre `Pin`, `Unpin` et l'auto-référence, et pourquoi les futurs et certains objets FFI les utilisent.
- Interopérer avec C : ABI, types, chaînes, callbacks, erreurs, mémoire, build (cc, bindgen), `extern "C"`, `#[no_mangle]`.
- Tester et sécuriser : Miri, ASan/UBSan, fuzzing, revue des invariants et frontières de confiance.

Reprenez les objectifs ci-dessus sur un cas réel ou un lab, notez les mesures et les pièges rencontrés, puis comparez avec le détail complet du chapitre.

## 6. La vérification

1. Pourquoi `transmute` est-il particulièrement dangereux, même sans utiliser la valeur obtenue ?
2. Quelle est la différence entre `ManuallyDrop` et `mem::forget` ?
3. Pourquoi `Pin` existe-t-il, et pourquoi la plupart des types sont-ils `Unpin` ?
4. Qui doit libérer un pointeur alloué par une bibliothèque C ? Et un `CString::into_raw` ?
5. Pourquoi une panique traversant une frontière `extern "C"` est-elle un problème ?

<details>
<summary>Réponses</summary>

1. Parce que `transmute` peut produire une valeur invalide pour le type cible (booléen hors 0/1, référence nulle, enum hors variante, niches) ce qui est immédiatement un comportement indéfini, indépendamment de son utilisation ultérieure
    - Il ignore aussi les tailles et l'alignement.

2. `mem::forget` consomme la valeur et empêche son drop (fuite volontaire ou transfert vers FFI) :
    - `ManuallyDrop` enveloppe la valeur et empêche le drop automatique, mais vous pouvez toujours utiliser/dropper explicitement via `ManuallyDrop::drop` ou `into_inner`.
    - Les deux peuvent fuir si mal utilisés
    - `ManuallyDrop` est plus contrôlable dans les structures.

3. Parce qu'un futur ou une structure auto-référencée peut contenir des pointeurs vers ses propres champs :
    - Déplacer la valeur invaliderait ces pointeurs.
    - `Pin` empêche le déplacement (via les API pertinentes) pour les types non-`Unpin`.
    - La plupart des types ne contiennent pas d'auto-références, donc implémentent automatiquement `Unpin`.

4. Un pointeur alloué par une bibliothèque C doit être libéré par la fonction de libération fournie par cette bibliothèque (ou selon sa documentation), pas par l'allocateur Rust.
    - Un `CString::into_raw` doit être repris par `CString::from_raw` (ou libéré par le mécanisme prévu) car la mémoire vient de l'allocateur Rust.

5. Parce que l'ABI C ne prévoit pas le déroulement (unwinding) des paniques Rust :
    - Traverser la frontière peut provoquer un comportement indéfini ou un abort.
    - Il faut rattraper (`catch_unwind`) ou garantir l'absence de panique dans le code appelé depuis C.


> **À retenir**
> - **`unsafe` = contrat d'invariants** : commentaire `SAFETY`, API `unsafe` documentée, tests ciblés.
> - **Évitez `transmute` ; utilisez `MaybeUninit`, `ManuallyDrop`, `bytemuck`, conversions explicites.**
> - **`Pin` pour les données auto-référencées** (futurs, FFI avec adresse stable) ; laissez les macros/crates gérer la projection.
> - **FFI : ABI claire, propriété de la mémoire sans ambiguïté, callbacks sans panique, frontière validée et testée.**

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Comprendre les invariants que Rust garantit en code sûr et les responsabilités que `unsafe` transfère au programmeur.
> - Écrire et auditer des blocs `unsafe` corrects : pointeurs bruts, `MaybeUninit`, `from_raw_parts`, `ManuallyDrop`, `transmute` (à éviter).
> - Comprendre `Pin`, `Unpin` et l'auto-référence, et pourquoi les futurs et certains objets FFI les utilisent.
> - Interopérer avec C : ABI, types, chaînes, callbacks, erreurs, mémoire, build (cc, bindgen), `extern "C"`, `#[no_mangle]`.
> - Tester et sécuriser : Miri, ASan/UBSan, fuzzing, revue des invariants et frontières de confiance.

**Durée** : 5 h · **Prérequis** : Modules 1-5.

## 6.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : maîtriser ownership, emprunts, `Result`, `Box` et les bases de la compilation Rust (modules 1 à 5). Savoir lire une signature C et comprendre ce qu'est une ABI aide, mais les conventions essentielles sont rappelées.

Avant d'écrire `unsafe`, fixez ces mots :

- **Comportement indéfini (UB)** : situation où le programme n'a plus de sémantique garantie (accès hors bornes, lecture non initialisée, aliasing invalide, panique à travers une ABI C). Les symptômes peuvent apparaître très loin de la faute.
- **Invariant de sûreté** : condition que le code sûr attend et que le code `unsafe` doit garantir (pointeur valide, aligné, initialisé, durée de vie suffisante, unicité d'emprunt).
- **Bloc `unsafe`** : autorise une opération que le compilateur ne peut pas vérifier, sans désactiver le borrow checker ni le vérificateur de types.
- **Pointeur brut / provenance** : `*const T` ou `*mut T` porte une adresse et l'allocation d'origine ; il peut être nul ou invalide et ne se déréférence que sous contrat.
- **`MaybeUninit<T>`** : emplacement mémoire non initialisé ; on ne peut lire `T` qu'après l'avoir entièrement initialisé, surtout pour les types à niches.
- **`ManuallyDrop<T>` / `mem::forget`** : empêchent le destructeur automatique ; utiles pour transférer la propriété à une API externe, dangereux si l'on oublie de libérer ou si l'on libère deux fois.
- **`Pin` / `Unpin`** : `Pin` garantit qu'une valeur auto-référencée ne bouge plus ; `Unpin` indique qu'un type peut être déplacé sans casser ses références internes.
- **ABI / `#[repr(C)]`** : convention d'appel et disposition des types à la frontière avec C. Les types Rust comme `String` ou `Vec` ne sont pas compatibles tels quels.
- **`CString` / `CStr`** : chaîne C terminée par un octet nul ; `CString` possède, `CStr` emprunte une vue.
- **Callback / `user_data`** : fonction `extern "C"` appelée par C, qui reçoit un pointeur opaque vers l'état Rust ; une panique ne doit jamais traverser la frontière.
- **Miri / ASan / UBSan / fuzzing** : outils complémentaires pour détecter l'UB, les erreurs mémoire et les entrées malformées, sans garantir l'absence de tout bug.

**Analogie** : `unsafe` est un **passage de douane**. Le compilateur contrôle tout ce qui circule dans la zone sûre, mais à la frontière vous signez une déclaration : « ce pointeur est aligné et vivant », « cette allocation appartient à C », « cette callback ne panique pas ». Le commentaire `// SAFETY:` est la déclaration douanière ; sans lui, le contrôleur ne peut pas savoir pourquoi l'opération est valide. La FFI ajoute une seconde frontière : les deux pays n'ont pas les mêmes règles de mémoire et de panique, donc chaque transfert de propriété doit être documenté.

```text
code sûr ──▶ API sûre (wrapper) ──▶ bloc unsafe + SAFETY ──▶ ABI C / données brutes
                                     │
                                     ├─ pointeur valide, aligné, vivant
                                     ├─ initialisation et unicité prouvées
                                     └─ panique rattrapée avant la frontière

propriété à la frontière :
Rust alloue  ──into_raw──▶ C utilise ──from_raw──▶ Rust libère
C alloue     ──foo_new───▶ C utilise ──foo_free──▶ C libère
```

`unsafe` ne désactive pas les règles du langage : il autorise un bloc à réaliser des opérations que le compilateur ne peut pas vérifier, à condition que le programmeur garantisse un ensemble d'**invariants de sûreté**. Un bloc `unsafe` est donc un contrat local : quelles hypothèses doivent être vraies (pointeur non nul et aligné, donnée initialisée, absence d'aliasing, durée de vie valide, thread-safety) et qui en est responsable. Le commentaire de sécurité qui accompagne le bloc n'est pas une formalité : il documente le raisonnement que les outils automatiques ne peuvent pas faire.

Les **pointeurs bruts** (`*const T`, `*mut T`) ne portent ni durée de vie ni garantie d'aliasing ; les convertir en références exige de prouver que l'objet est vivant, aligné, initialisé et qu'aucune référence incompatible n'existe. **`Pin`** répond à un problème précis : garantir qu'une valeur ne sera plus déplacée en mémoire, ce qui est nécessaire pour les futures auto-référents et certaines structures liées à des adresses stables. `ManuallyDrop` et `mem::forget` contrôlent la destruction mais peuvent fuir des ressources ; ils servent surtout à transférer une propriété à une API externe.

La **FFI** ajoute une frontière de langage et d'ABI : types `#[repr(C)]`, conventions d'appel, propriété des allocations, codes d'erreur, callbacks qui doivent respecter `UnwindSafe`/pas de panique à travers la frontière, et gestion des threads. Le module recommande de réduire la surface `unsafe` au minimum, d'encapsuler chaque contrat dans une API sûre, et de vérifier avec Miri, sanitizers, tests et fuzzing. Un `unsafe` non testé n'est pas une optimisation, c'est une dette de sécurité.

## 6.1 Ce que signifie `unsafe`

En Rust, le code sûr garantit l'absence de comportement indéfini (UB : data races, accès hors bornes, lectures non initialisées, aliasing invalide, etc.). `unsafe` permet d'effectuer certaines opérations que le compilateur ne peut pas vérifier, sans désactiver le vérificateur de manière globale. Un bloc `unsafe` peut appeler des fonctions `unsafe`, déréférencer des pointeurs bruts, accéder à des champs `union`, utiliser `transmute`, `from_raw_parts`, `get_unchecked`, implémenter des traits `unsafe` (`Send`, `Sync`), etc.

**Un bloc `unsafe` n'est pas un checked-out magique** : le compilateur continue de vérifier le borrow checker, les types et les lifetimes. Vous devez garantir les **invariants de sûreté** (safety invariants) que le code sûr attend. Chaque bloc doit avoir un commentaire `// SAFETY:` expliquant pourquoi les conditions sont remplies ; une API `unsafe fn` doit documenter ses préconditions dans une section `# Safety` (et Clippy `missing_safety_doc` le rappelle).

La bonne façon de raisonner est de distinguer **ce que le compilateur prouve** et **ce que vous devez prouver**. Le compilateur garantit qu'une référence valide ne pointe pas vers un objet détruit, que deux `&mut` ne s'aliassent pas en code sûr, que les accès indexés sont dans les bornes, que les types sont correctement alignés et que les threads ne partagent pas de données non `Sync`. Un pointeur brut (`*const T`, `*mut T`) peut être nul, non aligné, pendant ou pointer vers de la mémoire non initialisée : le compilateur ne sait rien de sa validité, et le déréférencement est `unsafe`. Un bloc `unsafe` est donc une promesse que **vous** faites au compilateur : « les conditions que tu ne peux pas vérifier sont vraies ici ». Si la promesse est fausse, le comportement indéfini peut se manifester bien plus tard, dans du code sûr qui consomme la valeur, ou être « optimisé » de façon surprenante par LLVM. Une bonne API Rust ne demande pas à l'appelant de faire confiance à un pointeur sans contrat : elle encapsule l'`unsafe` dans une petite fonction qui valide ou documente ses préconditions, et expose une interface sûre (`&[T]`, `Result`, itérateur) au reste du programme.

Deux règles pratiques limitent les dégâts. Premièrement, concentrez l'`unsafe` dans un module ou une crate dédiée, avec des tests Miri/sanitizers et une revue explicite ; ne dispersez pas des blocs `unsafe` dans le code métier. Deuxièmement, écrivez les invariants sous forme de commentaires `// SAFETY:` et de tests : par exemple, « `len` est la taille réelle de l'allocation et les `len` éléments sont initialisés », « `ptr` provient de `Box::into_raw` et n'est utilisé qu'une fois », « la callback ne peut pas paniquer et ne rappelle pas le même module ». Si vous ne pouvez pas formuler l'invariant précisément, c'est souvent que l'abstraction est trop basse et qu'il faut utiliser une bibliothèque ou une API sûre à la place. Pour les conversions de types, préférez `from_le_bytes`, `bytemuck`, `TryFrom` ; pour les buffers non initialisés, `MaybeUninit` exige de suivre l'initialisation élément par élément et de ne jamais créer de référence vers des octets non initialisés, même en lecture.

**Exemples typiques** :

```rust
// SAFETY: ptr est non nul, aligné et pointe vers un u32 valide passé par FFI.
let value = unsafe { *ptr };

// SAFETY: slice est issue d'une allocation valide de len éléments initialisés.
let slice = unsafe { std::slice::from_raw_parts(ptr, len) };
```

**`transmute`** : change le type sans conversion ; à éviter presque toujours (tailles, niches, validité des énumérations, ordre des bits). Pour convertir des octets en type, utilisez `from_ne_bytes`/`from_le_bytes`, `bytemuck` (avec ses traits `Pod`/`Zeroable` vérifiés), ou des constructeurs explicites. `transmute` peut créer des valeurs invalides (par exemple un `bool` à 2, une référence nulle, un `enum` hors variante) → UB immédiat, même sans utilisation.

> **Erreur de débutant** : utiliser `transmute` pour convertir `&[u8]` en structure, `usize` en pointeur ou `Vec<T>` en `Vec<U>` « pour éviter une copie ». Les tailles, l'alignement, la validité des bits et les niches ne sont pas vérifiés ; le compilateur peut déjà considérer la valeur comme invalide avant votre première lecture. Préférez `from_le_bytes`, `TryFrom`, `bytemuck` avec ses traits vérifiés, ou un constructeur explicite. De même, ne créez pas une référence `&T` vers une donnée non alignée ou non initialisée : utilisez un pointeur brut ou une slice d'octets.

**`MaybeUninit<T>`** : pour les données non initialisées (FFI, buffers, `Vec::set_len` après écriture). Ne lisez jamais une `MaybeUninit` non initialisée (sauf en `&[u8]` de bytes via `assume_init_ref` de `[MaybeUninit<u8>]`), et assurez-vous que le type n'a pas de niche qui rendrait une valeur non initialisée invalide. `Vec::from_raw_parts`/`set_len` exigent que les éléments soient initialisés et que la capacité/allocateur correspondent exactement.

**`ManuallyDrop`** : empêche le drop automatique quand vous transférez la propriété à une API ou que vous gérez la destruction vous-même ; un oubli de drop explicite fuit la ressource, un double drop est UB.

**Pointeurs bruts** : `*const T`, `*mut T` ; peuvent être nuls, non alignés, pendants (déréférencement UB). Créez les références seulement quand les conditions de validité/aliasing/durée de vie sont assurées ; ne créez pas deux `&mut` aliasés, même temporairement. `NonNull<T>` pour un pointeur non nul ; `ptr::addr_of!`/`addr_of_mut!` pour prendre l'adresse d'un champ sans créer de référence (utile pour les unions/structs non initialisées).

### 6.1.1 Provenance, `MaybeUninit` et transfert de propriété

Un pointeur brut porte une **provenance** : il n'est valide que pour l'allocation dont il est issu et pour les accès autorisés par l'opération qui l'a créé. Miri modélise ces règles avec Stacked Borrows/Tree Borrows et signale des accès qui « marchent » sur l'architecture mais violent le modèle mémoire de Rust : utiliser un pointeur après avoir créé une référence `&mut` sur la même allocation, ou calculer un pointeur par `offset` hors de son allocation. La conséquence pratique est que les pointeurs bruts ne se manipulent pas comme des entiers : conservez-les associés à une seule allocation, ne mélangez pas plusieurs pointeurs dérivés du même `Box` pour écrire concurremment, et repassez par les API standard dès que possible.

Le motif le plus courant en code bas niveau est de construire une valeur non initialisée puis de la remplir avant de l'exposer. `MaybeUninit<T>` indique au compilateur que les octets peuvent être arbitraires ; écrire dans `MaybeUninit` ne crée pas de référence, et `assume_init()` n'est autorisé qu'après initialisation complète du type. Pour un type avec niches (référence, booléen, enum), lire des octets non initialisés comme `T` est immédiatement UB, même si la valeur n'est jamais utilisée. Voici deux opérations correctes et leurs contrats :

```rust
use std::mem::MaybeUninit;

fn main() {
    // SAFETY: on écrit une valeur entière avant de l'assumer.
    let mut brut = MaybeUninit::<u32>::uninit();
    brut.write(0xdead_beef);
    let valeur = unsafe { brut.assume_init() };
    assert_eq!(valeur, 0xdead_beef);

    // Transfert de propriété à travers un pointeur brut, sans fuite.
    let boite = Box::new([1u8, 2, 3]);
    let brut_ptr = Box::into_raw(boite);
    // SAFETY: le pointeur vient de Box::into_raw, n'a pas été libéré,
    // et aucune autre référence n'existe pendant la reprise.
    let boite = unsafe { Box::from_raw(brut_ptr) };
    assert_eq!(*boite, [1, 2, 3]);
}
```

**Lecture pas à pas du bloc.** Pour `MaybeUninit`, `MaybeUninit::<u32>::uninit()` réserve un emplacement sans valeur valide ; `brut.write(0xdead_beef)` initialise l'emplacement sans créer de référence. `assume_init()` est `unsafe` car il promet que les quatre octets sont désormais initialisés et valides pour `u32` ; l'assertion vérifie la valeur avant toute utilisation. Pour le `Box`, `Box::into_raw(boite)` transfère la propriété au pointeur brut sans libérer l'allocation. Entre `into_raw` et `from_raw`, personne d'autre ne doit créer de référence ni libérer le pointeur. `Box::from_raw(brut_ptr)` reprend exactement la même allocation et la même disposition, puis le `Box` la libère à la fin de `main`. Ne remplacez jamais `from_raw` par un `drop` manuel ou par `free` : ce serait une double libération ou un mauvais allocateur.

`Box::into_raw` et `Box::from_raw` doivent toujours être appariés ; entre les deux, le pointeur est la seule propriété et l'allocation reste vivante même si la fonction retourne tôt. Pour `Vec`, `from_raw_parts(ptr, len, cap)` exige que `ptr` vienne de l'allocateur de `Vec`, que `len <= cap`, que les `len` premiers éléments soient initialisés et que `cap` corresponde à la capacité réelle ; `set_len` exige les mêmes conditions pour les nouveaux éléments. Une erreur sur ces invariants provoque UB, souvent bien après l'appel (au drop ou à la réallocation suivante). `ManuallyDrop` est l'outil symétrique quand on veut empêcher le destructeur de libérer ce qu'une API externe vient de prendre en charge.

## 6.2 `Pin`, `Unpin` et auto-référence

`Pin<P>` garantit que la cible d'un pointeur ne bouge pas (adresse stable) tant que le pin existe. Pourquoi ? Certains futurs (`async`) peuvent contenir des références vers leur propre contenu (générateurs auto-référencés) ; déplacer un tel futur invaliderait ces références. `Pin` empêche de déplacer la valeur (via les API immobilières) pour les types qui ne sont pas `Unpin`.

- **`Unpin`** : la plupart des types ordinaires (sans auto-référence) l'implémentent automatiquement ; pour ceux-là, `Pin<&mut T>` ne restreint pas réellement les opérations (`T: Unpin` permet `Pin::into_inner`). Les futurs `async` générés peuvent ne pas être `Unpin` ; `Box::pin(future)` ou `tokio::spawn` gèrent cela.
- **API** : `Pin::new(&mut x)` exige `P: DerefMut, P::Target: Unpin` ; pour un conteneur `Pin<Box<T>>`, vous pouvez `Box::pin(x)` sans exiger `Unpin`. Utilisez `pin!` (macro) ou `Box::pin`, et `Pin::as_mut()` pour réemprunter un pin existant sans en changer la garantie.
- **`Future::poll`** prend `Pin<&mut Self>` ; une implémentation manuelle doit faire attention à ne pas déplacer les champs auto-référencés. Avec `async`/`await`, le compilateur gère la majeure partie ; vous rencontrez `Pin` en écrivant des futurs/combinators/streams bas niveau ou des structures auto-référencées. Les `unsafe` liés à `Pin` (projection) sont délicats : utilisez des crates (`pin-project`, `pin-project-lite`) plutôt que de réimplémenter la projection.

**Contrat de `Pin` et projection.** `Pin<P>` ne protège pas magiquement n'importe quel type : il interdit le déplacement à travers un `Pin` seulement parce que les API qui créent un `Pin` exigent `T: Unpin` (cas sûr, où le déplacement est sans conséquence) ou sont `unsafe` (`Pin::new_unchecked`, avec pour contrat que la valeur ne bougera plus). `Pin::into_inner` exige `T: Unpin` ; `Pin::get_mut` aussi ; pour accéder à un champ d'un type épinglé non `Unpin`, il faut une **projection** qui préserve l'épinglage. La faire à la main avec `Pin::new_unchecked` est délicat car il faut garantir que les champs épinglés ne sont jamais déplacés, même lors d'un `Drop` ou d'un remplacement partiel du parent ; les crates `pin-project`/`pin-project-lite` génèrent cette projection et vérifient les conditions à la compilation. En pratique, on n'écrit de code `Pin` manuel que pour des primitives de runtime ou des wrappers FFI qui exposent une adresse stable à du code C ; dans tout autre cas, `Box::pin` et les macros de projection suffisent. Le prix de cette garantie est une contrainte d'API : `tokio::spawn` demande `Send + 'static`, et un futur qui emprunte des données locales ne peut pas être envoyé sur une tâche ainsi ; `thread::scope` n'a pas d'équivalent async, il faut soit posséder les données (`Arc`), soit rester dans la tâche parente avec `join!`.

**FFI et `Pin`** : les objets C peuvent contenir des pointeurs vers eux-mêmes ou être enregistrés après leur création ; si un callback ou un handle conserve l'adresse, la valeur ne doit pas être déplacée (ou doit être allouée sur le tas). Documentez la durée de vie et la stabilité de l'adresse.

## 6.3 Interopérabilité C

**ABI et types** : `extern "C"` pour les fonctions appelées depuis C ou exportées vers C ; `#[no_mangle] pub extern "C" fn ...` pour exporter. Les types FFI doivent être `#[repr(C)]` (ou `#[repr(transparent)]`) et ne pas contenir de types Rust non FFI (String, Vec, références avec lifetimes, enums sans repr). Utilisez les types C exacts (`c_int`, `c_char`, `size_t` via `std::ffi`/`core::ffi`, `libc`/`nix`), et vérifiez tailles/alignements sur les plateformes cibles.

**Chaînes** : `CString`/`CStr` pour les chaînes C (NUL-terminées) ; attention à l'UTF-8 et aux octets invalides ; `String` n'est pas NUL-terminé ; `&str` n'est pas compatible tel quel avec `char*` sans conversion et sans garantir la durée de vie. `CString::new` peut échouer si le contenu contient un octet nul ; ne perdez pas le propriétaire avant l'appel.

**Mémoire et propriété** : définissez clairement qui alloue et qui libère. Un pointeur retourné par une bibliothèque C doit être libéré par la fonction de libération correspondante, jamais par `drop` de Rust, sauf API explicite (par exemple `foo_free`). Si Rust alloue pour C (`Box::into_raw`, `CString::into_raw`), la libération doit correspondre (reprendre le `Box`/`CString` via `from_raw` et drop). Ne mélangez pas les allocateurs (`malloc`/`free` vs allocateur Rust) sans garanties. Fournissez des fonctions de destruction pour les ressources opaques.

**Callbacks** : `extern "C" fn` (pas de closure capturante) ; passer un pointeur `void*`/`user_data` et convertir en pointeur typé dans le callback avec les bonnes précautions. Les paniques à travers une frontière `extern "C"` sont UB (ou abort selon Rust) : ne laissez jamais une panique traverser ; enveloppez dans `catch_unwind`, ou utilisez `extern "C-unwind"` seulement si l'ABI C le supporte et que vous comprenez les conséquences. Les locks (`Mutex`) et le runtime async ne doivent pas être traversés par des callbacks C sans précaution (réentrance, threads).

### 6.3.1 Callbacks : `user_data` et frontière de panique

Un callback C typique reçoit un pointeur `void*` fourni à l'enregistrement (`user_data`) et des arguments scalaires. Côté Rust, le callback doit être un `extern "C" fn` (une fermeture capturante ne peut pas être convertie en pointeur de fonction C) ; l'état est passé via `user_data`, alloué et libéré par l'appelant, avec un contrat clair sur sa durée de vie et son alignement. Le pointeur doit rester valide jusqu'au désenregistrement, ce qui interdit de le créer depuis une variable locale qui sort de portée avant que C n'ait fini d'appeler. Une panique dans le callback ne doit jamais remonter à travers l'ABI C : rattrapez-la à l'intérieur avec `catch_unwind` et renvoyez un code d'erreur ou journalisez-la. Le code suivant illustre les deux points :

```rust
use std::ffi::c_void;
use std::panic::{catch_unwind, AssertUnwindSafe};

extern "C" fn traiter(user_data: *mut c_void, valeur: i32) {
    let resultat = catch_unwind(AssertUnwindSafe(|| {
        // SAFETY: l'appelant C garantit que user_data pointe vers un i32
        // vivant pour toute la durée de l'appel.
        let accumulateur = unsafe { &mut *(user_data as *mut i32) };
        if valeur == 0 {
            panic!("valeur interdite");
        }
        *accumulateur += valeur;
    }));
    if resultat.is_err() {
        eprintln!("callback: panique rattrapée, valeur ignorée");
    }
}

fn main() {
    let mut accumulateur = 0i32;
    let pointeur = (&mut accumulateur as *mut i32) as *mut c_void;
    traiter(pointeur, 5);
    traiter(pointeur, 0);
    assert_eq!(accumulateur, 5);
}
```

**Lecture pas à pas du callback.** `extern "C" fn traiter` utilise l'ABI C et ne capture aucun environnement : C ne saurait pas quoi mettre dans une closure capturante. `user_data: *mut c_void` est le seul canal pour retrouver l'état Rust ; le commentaire `SAFETY` énonce que l'appelant garantit un `i32` vivant et non aliasé pendant l'appel. `catch_unwind(AssertUnwindSafe(...))` rattrape la panique provoquée par `valeur == 0` avant qu'elle ne traverse la frontière C. Les deux appels de `main` montrent le cas normal (`5`) et le cas d'erreur (`0`) : `accumulateur` reste à `5`, et aucune panique n'atteint l'appelant. Si `traiter` était appelé depuis plusieurs threads, `user_data` ne suffirait plus : il faudrait protéger l'état par un `Mutex` ou garantir l'appel sur un seul thread.

Le callback est déclaré `extern "C"` et ne capture rien ; l'état vit dans `accumulateur`, que `main` garde vivant pendant les appels. Si `traiter` était appelé depuis un autre thread, il faudrait garantir l'absence de course sur `accumulateur` (par exemple via un `Mutex` ou en n'appelant que depuis le thread propriétaire). Enfin, la signature doit correspondre exactement à celle attendue par C (`c_int`, `size_t`, `c_void`), et les codes de retour doivent être documentés pour que C sache distinguer succès, erreur d'entrée et panique rattrapée.

**Erreurs** : conventions C (code de retour, `errno`, pointeur d'erreur) ; ne perdez pas le contexte. `std::io::Error::last_os_error()` pour `errno` ; pour les bibliothèques, lisez la doc. Si une bibliothèque C appelle une callback qui panique, c'est votre responsabilité de rattraper.

### Exemple complet C et Rust

Plutôt qu'un fragment, voici un exemple minimal compilable qui appelle une fonction C depuis Rust. Créez un répertoire de travail avec les deux fichiers suivants :

```c
/* petit.c */
#include <stdint.h>

int32_t addition(int32_t a, int32_t b) {
    return a + b;
}
```

```rust
// src/main.rs
#[link(name = "petit")]
extern "C" {
    fn addition(a: i32, b: i32) -> i32;
}

fn main() {
    // SAFETY: addition est une fonction C pure, sans état ni pointeur,
    // et les entiers i32 ont la même ABI que int32_t sur la cible.
    let resultat = unsafe { addition(2, 3) };
    println!("2 + 3 = {resultat}");
}
```

Compilez et exécutez depuis la racine du répertoire :

```bash
gcc -O2 -fPIC -c petit.c -o petit.o
ar rcs libpetit.a petit.o
rustc --edition=2021 src/main.rs -L . -l petit -o demo_ffi
./demo_ffi
```

**Lecture pas à pas des commandes.** `gcc -O2 -fPIC -c petit.c -o petit.o` compile le C en objet position-independent sans le lier. `ar rcs libpetit.a petit.o` crée l'archive statique que l'éditeur de liens Rust pourra consommer. `rustc ... -L . -l petit` demande à Rust de chercher `libpetit.a` dans le répertoire courant et de lier la bibliothèque `petit` ; `#[link(name = "petit")]` dans le source porte la même information. `./demo_ffi` exécute le binaire et doit afficher `2 + 3 = 5`. Si le linker dit `cannot find -lpetit`, vérifiez le nom exact de l'archive et le `-L` ; si le symbole est introuvable, inspectez `nm libpetit.a` et la signature `extern "C"`.

La sortie attendue est `2 + 3 = 5`. Trois points rendent cet exemple sûr pour ce cas précis : la fonction C ne manipule que des entiers par valeur (pas de pointeurs, pas de chaînes, pas de callbacks), la signature Rust correspond exactement à l'ABI C (`i32` ↔ `int32_t`), et aucune ressource n'est allouée ou libérée à travers la frontière. Dès que vous passez des pointeurs, des chaînes ou des callbacks, le contrat devient beaucoup plus délicat : il faut définir qui possède la mémoire, jusqu'à quand un pointeur reste valide, comment une erreur C est renvoyée et comment empêcher une panique Rust de traverser `extern "C"`. En pratique, exposez toujours une petite API Rust sûre au-dessus de la frontière et gardez les appels `unsafe` dans ce module ; pour un projet Cargo, `build.rs` avec la crate `cc` compile `petit.c`, `bindgen` génère les déclarations et `cargo test` exécute les tests d'intégration. Attention à la cible : sur 32 bits ou une architecture différente, `i32`/`int32_t` restent compatibles, mais `usize`, `long` ou les enums peuvent changer de taille ; utilisez `core::ffi::c_int`, `c_char`, `c_void` et vérifiez les tailles avec `std::mem::size_of`.

**Outils** :

- `bindgen` : génère les bindings à partir des en-têtes C (build.rs), avec `allowlist_*`, `layout_tests`, `derive_*` ; vérifiez les types générés, en particulier les callbacks et les unions.
- `cc` : compile du C/C++ dans un build script ; `cxx` pour une interopérabilité C++ plus sûre (types partagés, `UniquePtr`, `CxxString`, ponts explicites).
- `cbindgen` : génère des en-têtes C pour une bibliothèque Rust exportée (`cdylib`/`staticlib`).
- `cargo-about`/`cargo-deny` pour les licences/advisories, `cargo-semver-checks` pour l'API.

**Sécurité** : la frontière FFI est une frontière de confiance. Validez les pointeurs, les tailles, les chaînes, les codes de retour ; ne faites pas confiance aux données venant de C (et inversement, C ne fait pas confiance à Rust). Utilisez des wrappers sûrs autour des fonctions `unsafe` (une API Rust qui expose des garanties) et concentrez l'`unsafe` dans un petit module testé.

**Tests** : Miri ne peut pas exécuter les appels FFI/C ; utilisez ASan/UBSan (nightly `-Z sanitizer=address`/`undefined`), Valgrind, fuzzing à la frontière (entrées C et Rust), tests d'intégration avec la bibliothèque réelle et vérification des fuites (Valgrind/ASan/LSan). Testez les cas d'erreur, les pointeurs nuls, les tailles nulles, les chaînes invalides, les callbacks réentrants.

> **En production / DevOps** : isolez l'`unsafe` dans une petite crate ou un module avec une API sûre, des commentaires `SAFETY` et une couverture Miri/sanitizers. Une mise à jour de bibliothèque C ou de bindings peut changer l'ABI, les tailles de types ou le comportement en cas d'erreur : épinglez la version, testez sur la cible réelle et gardez un test de fumée qui exerce la frontière. En CI, activez ASan/UBSan pour la FFI ; Miri ne voit pas le code C.

> **À savoir expliquer** : la différence entre `unsafe` et « code non vérifié », pourquoi `transmute` peut créer une valeur invalide sans être utilisée, comment `Box::into_raw`/`from_raw` transfèrent la propriété, pourquoi une panique ne doit pas traverser `extern "C"`, et ce que `Pin` empêche exactement.

## 6.4 Vérifiez votre compréhension

1. Pourquoi `transmute` est-il particulièrement dangereux, même sans utiliser la valeur obtenue ?
2. Quelle est la différence entre `ManuallyDrop` et `mem::forget` ?
3. Pourquoi `Pin` existe-t-il, et pourquoi la plupart des types sont-ils `Unpin` ?
4. Qui doit libérer un pointeur alloué par une bibliothèque C ? Et un `CString::into_raw` ?
5. Pourquoi une panique traversant une frontière `extern "C"` est-elle un problème ?

**Éléments de réponse**

1. Parce que `transmute` peut produire une valeur invalide pour le type cible (booléen hors 0/1, référence nulle, enum hors variante, niches) ce qui est immédiatement un comportement indéfini, indépendamment de son utilisation ultérieure
    - Il ignore aussi les tailles et l'alignement.

2. `mem::forget` consomme la valeur et empêche son drop (fuite volontaire ou transfert vers FFI) :
    - `ManuallyDrop` enveloppe la valeur et empêche le drop automatique, mais vous pouvez toujours utiliser/dropper explicitement via `ManuallyDrop::drop` ou `into_inner`.
    - Les deux peuvent fuir si mal utilisés
    - `ManuallyDrop` est plus contrôlable dans les structures.

3. Parce qu'un futur ou une structure auto-référencée peut contenir des pointeurs vers ses propres champs :
    - Déplacer la valeur invaliderait ces pointeurs.
    - `Pin` empêche le déplacement (via les API pertinentes) pour les types non-`Unpin`.
    - La plupart des types ne contiennent pas d'auto-références, donc implémentent automatiquement `Unpin`.

4. Un pointeur alloué par une bibliothèque C doit être libéré par la fonction de libération fournie par cette bibliothèque (ou selon sa documentation), pas par l'allocateur Rust.
    - Un `CString::into_raw` doit être repris par `CString::from_raw` (ou libéré par le mécanisme prévu) car la mémoire vient de l'allocateur Rust.

5. Parce que l'ABI C ne prévoit pas le déroulement (unwinding) des paniques Rust :
    - Traverser la frontière peut provoquer un comportement indéfini ou un abort.
    - Il faut rattraper (`catch_unwind`) ou garantir l'absence de panique dans le code appelé depuis C.


> **À retenir**
> - **`unsafe` = contrat d'invariants** : commentaire `SAFETY`, API `unsafe` documentée, tests ciblés.
> - **Évitez `transmute` ; utilisez `MaybeUninit`, `ManuallyDrop`, `bytemuck`, conversions explicites.**
> - **`Pin` pour les données auto-référencées** (futurs, FFI avec adresse stable) ; laissez les macros/crates gérer la projection.
> - **FFI : ABI claire, propriété de la mémoire sans ambiguïté, callbacks sans panique, frontière validée et testée.**
<!-- DETAIL:FIN -->
