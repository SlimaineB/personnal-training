# Examen final : Rust

<!-- ESSENTIEL:DEBUT -->
## En bref

**Durée conseillée** : 1 h 30 · Partie 1 sans documents ; parties 2 et 3 avec la documentation standard et l'accès à une machine si possible. **Corrigés en annexe E.** **Barème indicatif** : partie 1 : 30 points ; partie 2 : 30 points ; partie 3 : 40 points. Seuil de réussite suggéré : 70/100. L'objectif est de raisonner en termes d'invariants, de propriété, de coûts et de risques, pas de réciter une syntaxe. Répondez en 3 à 6 lignes par question, en justifiant.

## Parcours du chapitre

- Partie 1 : Questions de compréhension (30 points)
- Partie 2 : Analyse et code (30 points)
- Partie 3 : Études de cas (40 points)
- Grille d'évaluation
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
**Durée conseillée** : 1 h 30 · Partie 1 sans documents ; parties 2 et 3 avec la documentation standard et l'accès à une machine si possible. **Corrigés en annexe E.** **Barème indicatif** : partie 1 : 30 points ; partie 2 : 30 points ; partie 3 : 40 points. Seuil de réussite suggéré : 70/100. L'objectif est de raisonner en termes d'invariants, de propriété, de coûts et de risques, pas de réciter une syntaxe.

## Partie 1 : Questions de compréhension (30 points)

Répondez en 3 à 6 lignes par question, en justifiant.

1. **(3 pts)** Expliquez pourquoi le code suivant ne compile pas et proposez deux corrections de styles différents :
   ```rust
   fn first_word(s: &String) -> &str { &s[..s.find(' ').unwrap_or(s.len())] }
   fn main() { let mut s = String::from("hello world"); let w = first_word(&s); s.clear(); println!("{w}"); }
   ```
2. **(3 pts)** Pourquoi `Rc<T>` n'est-il pas `Send`, et pourquoi `Arc<T>` ne suffit-il pas à rendre `T` modifiable depuis plusieurs threads ?
3. **(3 pts)** Un `Mutex<T>` protège une structure lue souvent et modifiée rarement. Quand `RwLock` aide-t-il, et quels pièges peut-il introduire (famine, coût, poison) ?
4. **(3 pts)** Pourquoi `async fn` retourne-t-il un futur paresseux ? Que se passe-t-il si l'on écrit `let f = handler();` sans `.await` ni `spawn`, et quels avertissements le compilateur émet-il ?
5. **(3 pts)** Expliquez la différence entre annulation coopérative d'un futur et `abort` d'une tâche. Pourquoi une écriture réseau partielle rend-elle l'annulation délicate ?
6. **(3 pts)** Pourquoi `Vec<T>` peut-il être déplacé sans que ses éléments le soient, et pourquoi ce n'est pas le cas d'un futur auto-référencé ? Quel rôle joue `Pin` ?
7. **(3 pts)** Pourquoi `transmute::<u8, bool>(2)` est-il un comportement indéfini même si l'on n'affiche jamais le booléen ? Donnez un autre exemple de valeur invalide produite par `transmute`.
8. **(3 pts)** Pourquoi un `build.rs` d'une dépendance est-il une surface d'attaque, et quelles mesures prenez-vous dans une CI qui construit des crates non fiables ?
9. **(3 pts)** Pourquoi `cargo audit` peut-il afficher « 0 vulnérabilité » alors qu'un service reste vulnérable ? Citez au moins trois angles morts.
10. **(3 pts)** Dans un service qui journalise les erreurs, pourquoi `Debug` sur une structure contenant un token est-il dangereux, et comment concevoir le type pour l'éviter ?

## Partie 2 : Analyse et code (30 points)

### Exercice 2.1 : Borrow checker et conception d'API (12 points)

On veut écrire un cache en mémoire qui stocke des entrées `String` et expose :

```rust
pub struct Cache { /* ... */ }
impl Cache {
    pub fn get(&mut self, key: &str) -> Option<&str> { todo!() }
    pub fn insert(&mut self, key: String, value: String) { todo!() }
}
```

1. **(4 pts)** Pourquoi une méthode `get(&self, key: &str) -> Option<&str>` qui retourne une référence vers une valeur interne est-elle difficile à écrire avec un `HashMap` et à utiliser ? Expliquez le lien entre durée de vie du retour et mutation du cache.
2. **(4 pts)** Proposez deux API alternatives : l'une retournant une référence avec une durée de vie correcte, l'autre évitant le conflit par un type possédé ou un mécanisme d'emprunt partagé (par exemple `Rc<str>`, `Arc<str>`, ou un index/génération). Donnez leurs avantages et inconvénients.
3. **(4 pts)** Un appelant écrit : `let v = cache.get(k); cache.insert(k2, v2); use(v);`. Expliquez pourquoi cela ne compile pas avec une API retournant `&str`, et comment le concevoir pour que l'appelant n'ait pas à cloner inutilement dans le cas courant.

### Exercice 2.2 : Concurrence et cohérence (10 points)

Un service multi-thread partage un compteur de métriques par clé (par exemple `HashMap<String, u64>`) derrière un `Mutex`, et un second compteur global `AtomicU64`. Chaque requête fait un `lock()`, cherche/insère la clé, incrémente, libère, puis incrémente le global. Sous forte charge, les temps de verrouillage augmentent et le débit plafonne.

1. **(3 pts)** Identifiez au moins trois sources de coût/contention dans ce schéma.
2. **(4 pts)** Proposez une conception qui réduit la contention : sharding par thread/cœur, compteurs par cœur avec agrégation, ou métriques par tâche avec fusion. Discutez la sémantique (exactitude vs approximation) et la taille mémoire.
3. **(3 pts)** Comment garantiriez-vous qu'aucune métrique n'est perdue à l'arrêt, et comment testeriez-vous la cohérence sous charge ?

### Exercice 2.3 : Unsafe et FFI (8 points)

On expose une fonction C `int parse(const char *s, size_t n, struct result *out);` qui remplit `out` et retourne 0 ou un code d'erreur. Un développeur propose :

```rust
pub unsafe fn parse_rs(s: &str) -> Result<ResultStruct, i32> {
    let mut out: MaybeUninit<ResultStruct> = MaybeUninit::uninit();
    let rc = parse(s.as_ptr() as *const c_char, s.len(), out.as_mut_ptr());
    if rc == 0 { Ok(out.assume_init()) } else { Err(rc) }
}
```

1. **(4 pts)** Relevez au moins trois problèmes potentiels dans ce code (types C, chaîne, `MaybeUninit`, `unsafe`, code d'erreur).
2. **(4 pts)** Proposez une signature et une implémentation plus sûres, avec les invariants documentés et les tests à ajouter.

## Partie 3 : Études de cas (40 points)

### Cas 1 : Le service de parsing qui « consomme toute la mémoire » (20 points)

Un service Rust (Tokio) reçoit des messages sur TCP, délimités par `\n`, et parse des lignes JSON en `serde_json::Value`. Il stocke chaque message parsé dans un `Vec<Message>` partagé dans un `Arc<Mutex<Vec<Message>>>` pour l'historique, et expose un endpoint HTTP qui renvoie l'historique complet. Un client envoie des lignes de 10 Mo, un autre ouvre 5 000 connexions sans lire les réponses. Le service finit `OOMKilled` ; les logs montrent des `unwrap()` sur `serde_json::from_str` et des tâches Tokio dont les `JoinHandle` sont ignorés.

**Questions** :

1. **(6 pts)** Identifiez au moins cinq problèmes distincts et reliez chacun à un mécanisme (mémoire, concurrence, DoS, robustesse, observabilité).
2. **(7 pts)** Proposez une architecture et des correctifs concrets (framing/limites, parsing, stockage, concurrence/backpressure, gestion des erreurs, arrêt) en explicitant les invariants.
3. **(7 pts)** Décrivez les tests et mesures à mettre en place pour prouver que les correctifs fonctionnent (charge, mémoire, latence, fuzzing, tests d'annulation, métriques).

### Cas 2 : La bibliothèque `unsafe` qui « ne fuit pas » (20 points)

Une crate `fastbuf` expose `pub unsafe fn from_parts(ptr: *mut u8, len: usize) -> FastBuf` qui prétend prendre possession d'un buffer alloué par `malloc`, et `pub fn into_parts(self) -> (*mut u8, usize)`. Elle est utilisée depuis Rust et depuis C. Un audit trouve : (a) `from_parts` ne documente aucune précondition ; (b) `into_parts` consomme le `FastBuf` mais la destruction libère quand même via `free` ; (c) un callback C est appelé sans `catch_unwind` ; (d) des tests Miri échouent sur un `from_raw_parts` avec pointeur nul et longueur nulle ; (e) `build.rs` télécharge une archive sans vérifier son hash.

**Questions** :

1. **(6 pts)** Expliquez le risque de chaque constat (a)-(e) et les conséquences possibles en production.
2. **(7 pts)** Proposez une refonte de l'API (propriété, type de pointeur, `NonNull`, `Box::into_raw`/`from_raw`, `free` explicite, `#[repr(C)]`, marqueurs `Send`/`Sync` si pertinents, callbacks et paniques) et les commentaires `SAFETY` attendus.
3. **(7 pts)** Décrivez le plan de tests et de vérification : Miri, ASan/UBSan, Valgrind, fuzzing, tests d'intégration C, vérification du `build.rs` et de la chaîne d'approvisionnement. Que ne peuvent pas détecter ces outils ?

## Grille d'évaluation

| Critère | Insuffisant | Correct | Solide |
|---|---|---|---|
| Invariants et propriété | Confond safe/unsafe, pas de contrat | Contrats clairs, lifetimes cohérentes | Justifie les choix, identifie les limites |
| Concurrence et async | Verrous bloquants, tâches non supervisées | Bonnes primitives, limites de base | Backpressure, annulation, cohérence, mesure |
| Performance et mémoire | Optimisation sans mesure | Allocations identifiées, benchmark | Profilage, compromis documentés |
| Sécurité de la chaîne | Ignore dépendances/FFI/secrets | Mesures de base | Menaces, CI, tests, réponse aux incidents |
| Communication | Confus | Structuré | Priorisé, actionnable, vérifiable |

> **Consigne** : toute réponse qui recommande de retirer les limites, de supprimer les vérifications (Miri, tests, `catch_unwind`) ou de copier du `unsafe` sans contrat ne peut pas obtenir la note maximale.
<!-- DETAIL:FIN -->
