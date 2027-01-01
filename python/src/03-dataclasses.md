# Module 3 : Dataclasses et modèles de domaine

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Les dataclasses sont l'outil standard pour porter des valeurs métier en Python : peu de code répétitif, une représentation lisible dans les logs et un contrôle fin de l'immutabilité. Elles ne valident pas les données par défaut et ne remplacent ni Pydantic aux frontières ni une classe de service pour l'infrastructure. Ce chapitre condense le module 3 : ce que le décorateur génère réellement, comment choisir ses options, garantir les invariants et éviter les pièges des valeurs mutables.

## 2. L'intuition

> **À retenir** : le décorateur génère constructeur, affichage et égalité dans l'ordre des champs ; `frozen` protège la réaffectation, pas les objets contenus ; `slots` économise la mémoire au prix de la flexibilité ; les invariants se vérifient dans `__post_init__` ou une fabrique ; l'argent se compte en entiers de centimes ou en `Decimal` avec un arrondi explicite ; Pydantic valide dehors, la dataclass représente le domaine dedans.

## 3. La construction mentale

![Carte du chapitre : Module 3 : Dataclasses et modèles de domaine](assets/parcours/03-dataclasses.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **4.1 Ce que le décorateur génère réellement**
- **4.2 frozen, slots, kw_only : les bons compromis**
- **4.3 Invariants, argent et construction**
- **4.4 Choisir entre dataclass, NamedTuple, attrs et Pydantic**

## 4. Le mécanisme réel

### 4.1 Ce que le décorateur génère réellement

Une **dataclass** est une classe dont le décorateur lit les annotations de champs dans l'ordre de déclaration et ajoute `__init__`, `__repr__` et `__eq__` (et éventuellement `__lt__` ou `__hash__`). Un **champ** est un attribut déclaré par une annotation dans le corps de la classe, par exemple `quantity: int`. L'ordre des champs détermine la signature du constructeur, l'ordre du `repr`, les comparaisons quand `order=True` et l'itération de `fields()`. En héritage, les champs de la classe mère précèdent ceux de la fille, ce qui explique l'erreur classique « argument non par défaut après argument par défaut » et justifie souvent `kw_only=True`.

Le décorateur ne génère pas de validation : `OrderLine(quantity=-3, unit_price_cents=0)` se construit sans broncher. Pour un objet interne, on peut ajouter un contrôle dans `__post_init__` et lever `ValueError` ; pour des données externes (JSON, CSV, formulaire), il faut d'abord un parseur ou un modèle Pydantic qui vérifie types et contraintes. Mélanger les deux responsabilités conduit soit à des objets internes incohérents, soit à des objets de domaine lourds chargés de sérialisation et de protocole. Une dataclass sert surtout les **valeurs** (`Money`, `Interval`), les **DTO** et les configurations simples ; une entité riche avec cycle de vie ou accès base mérite une classe dédiée.

Les méthodes générées ont des conséquences précises. `__eq__` compare les tuples de champs marqués `compare=True` et exige le même type de classe ; `order=True` compare ces tuples dans l'ordre de déclaration, ce qui peut produire un ordre métier absurde si `id` précède `amount` (trier des commandes par identifiant avant le montant). Avec `frozen=True`, Python remplace `__setattr__` et `__delattr__`, lève `FrozenInstanceError` sur toute réaffectation et autorise le calcul automatique du hash à partir des champs gelés : deux instances égales ont le même hash et peuvent servir de clés. Une dataclass mutable avec `eq=True` a au contraire `__hash__ = None` et n'est volontairement pas hachable, car modifier un champ après insertion casserait la table de hachage. `InitVar` participe au constructeur et à `__post_init__` sans être stocké ; `ClassVar` reste un attribut de classe et sort du protocole généré.

L'analogie du **formulaire pré-imprimé** aide à garder les rôles clairs : le décorateur imprime les cases dans l'ordre, génère le remplissage, l'affichage et la comparaison ; `__post_init__` est le contrôle qualité à la sortie du formulaire ; Pydantic est le guichet qui refuse un formulaire venu de l'extérieur avant de le convertir. Le décorateur ne vérifie pas que les cases ont un sens ; c'est votre code ou votre modèle de frontière qui s'en charge.

### 4.2 frozen, slots, kw_only : les bons compromis

Les options se combinent à la définition de la classe. **`frozen=True`** interdit la réaffectation d'attribut : `order.id = ...` lève `FrozenInstanceError`. C'est une immutabilité **superficielle** : une liste ou un dictionnaire contenu reste modifiable, et `replace` ne fait pas de copie profonde. Pour une vraie valeur gelée, stockez des collections immuables (`tuple`, `frozenset`, `MappingProxyType`) ou copiez défensivement à la construction. **`slots=True`** supprime le dictionnaire `__dict__` par instance et stocke les champs dans des emplacements fixes ; on ne peut plus ajouter d'attribut dynamique, certaines bibliothèques qui inspectent `vars(obj)` peuvent échouer, et l'héritage d'une classe sans slots recrée un `__dict__` chez l'enfant. **`kw_only=True`** impose de passer les champs par mot-clé (`RetryPolicy(attempts=4)`), ce qui évite les inversions d'arguments et les conflits d'ordre en héritage.

| Option | Effet | Quand l'utiliser | Limite |
|---|---|---|---|
| `frozen=True` | Interdit la réaffectation | Valeurs métier, clés, partage | Mutable contenu reste modifiable |
| `slots=True` | Supprime `__dict__` | Nombreuses instances | Pas d'attribut dynamique |
| `kw_only=True` | Construction par mots-clés | Héritage, paramètres nombreux | Verbeux sur petits objets |
| `order=True` | Génère les comparaisons | Tri simple de valeurs | Ordre = ordre des champs |
| `eq=False` | Désactive l'égalité générée | Identité d'objet | À documenter |

L'effet mémoire de `slots=True` est réel. Sans slots, chaque instance porte un `__dict__` qui associe les noms aux valeurs ; pour une petite valeur comme un point à deux entiers, ce dictionnaire pèse souvent plus que les champs eux-mêmes. Avec slots, l'instance stocke directement les références et son empreinte descend typiquement d'un facteur 3 à 7. Sur un million d'objets passant d'environ 300 octets à 56 octets, l'économie atteint environ 244 Mo, sans compter la pression sur le ramasse-miettes. Le gain CPU est secondaire face au choix de l'algorithme ; mesurez avec `sys.getsizeof` ou `tracemalloc` avant de généraliser, car un objet qui contient déjà une grosse liste gagne peu.

Les **valeurs par défaut mutables** sont le piège numéro un. `items: list[str] = []` lève une erreur à la définition ; la bonne forme est `field(default_factory=list)`, qui appelle la fabrique à chaque instance. Pour un objet immuable, préférez un `tuple` à une liste. `replace(obj, **changes)` crée une nouvelle instance en recopiant les champs et en remplaçant ceux indiqués ; sur un objet gelé c'est la façon normale de « modifier » une valeur, mais les champs mutables restent partagés entre l'ancienne et la nouvelle instance. Un champ `init=False` ou une `property` évite aussi de stocker des valeurs dérivées.

### 4.3 Invariants, argent et construction

Un **invariant** est une propriété qui doit rester vraie pour toute instance valide : date de fin postérieure ou égale au début, quantité positive, aucune ligne en double, remise qui ne rend pas un total négatif. Si l'objet ne peut pas garantir cette propriété, il doit refuser de se construire. Placez ces contrôles dans `__post_init__`, qui s'exécute à la fin du constructeur généré et à chaque `replace`. Exemple : un `Interval(start, end)` lève `ValueError` si `end < start`, puis expose `length` comme propriété et `overlaps(other)` comme méthode. Les méthodes dérivées naturelles (`total_cents`, `length`) enrichissent l'objet sans en faire un fourre-tout ; une méthode qui appelle une base, écrit un fichier ou fait une requête HTTP n'a pas sa place dans une dataclass de domaine.

Normaliser dans un objet gelé demande de la prudence : on ne peut pas faire `self.x = ...` dans `__post_init__`. Soit vous validez sans modifier, soit vous utilisez `object.__setattr__(self, "champ", valeur)` avec parcimonie, soit vous calculez la valeur dans une `classmethod` de construction (`Interval.from_bounds(...)`) avant l'instanciation. Préférez la fabrique : la transformation reste lisible et testable hors du constructeur. Pour les valeurs calculées, une `property` est souvent préférable à un champ stocké qui pourrait diverger des champs sources.

L'argent mérite un traitement à part. Un flottant IEEE-754 est un binaire à 53 bits de signification : `0.1` n'a pas de représentation exacte, comme `1/3` en décimal. Additionner cent fois `19.99` accumule une erreur et comparer le résultat à `1999.0` peut échouer ; en revanche, cent fois `1999` centimes vaut exactement `199900`. Choisissez une unité entière documentée (centimes, micro-unités) ou `Decimal` avec un contexte et un mode d'arrondi explicites. `Decimal("0.1")` construit exactement le décimal demandé, mais il faut définir combien de chiffres après la virgule sont conservés et comment les demi-centimes sont arrondis. Le mode par défaut `ROUND_HALF_EVEN` (arrondi bancaire) transforme `2.5` en `2` et `3.5` en `4`, tandis que le commerce utilise souvent `ROUND_HALF_UP`. Sur un million de lignes, un centime d'écart d'arrondi représente 10 000 centimes, soit 100 euros : le choix n'est pas cosmétique.

Pour une remise de `p` pour cent sur un montant positif en centimes, l'arrondi au centime le plus proche avec demi-centimes vers le haut s'écrit `(montant * (100 - p) + 50) // 100` ; pour les avoirs négatifs, cette formule n'est plus symétrique et il faut fixer une convention métier. Testez les bornes `p = 0` et `p = 100`, vérifiez qu'une remise ne crée pas de montant négatif, et documentez si l'arrondi s'applique par ligne ou sur le total : les deux donnent des résultats différents. Un type de domaine `Money` avec devise et centimes entiers évite de faire circuler des nombres nus dont l'unité change entre couches.

### 4.4 Choisir entre dataclass, NamedTuple, attrs et Pydantic

Chaque outil a sa place. Une **dataclass** est standard, lisible, dotée d'options `frozen/slots/kw_only`, mais sans parsing ni JSON Schema intégrés ; elle excelle dans le domaine, les DTO internes, la configuration et les résultats de calcul. Un **NamedTuple** est immuable, compatible avec le déballage et l'indexation d'un tuple, mais moins souple pour les méthodes et parfois ambigu dans l'égalité avec un tuple nu ; il convient aux petites valeurs de retour. **attrs** offre des validateurs, convertisseurs, slots et frozen avec une API riche, au prix d'une dépendance externe ; il est appréciable dans les bibliothèques. **Pydantic** apporte parsing, coercition contrôlée, JSON Schema, sérialisation et erreurs détaillées, mais il est plus lourd et orienté frontières.

| Outil | Points forts | Limites | Usage typique |
|---|---|---|---|
| **dataclass** | Standard, lisible, options simples | Pas de validation ni parsing | Domaine, DTO, config interne |
| **NamedTuple** | Immuable, déballage tuple | Moins flexible, égalité tuple | Petites valeurs retournées |
| **attrs** | Validateurs, converters, slots | Dépendance externe | Bibliothèques, projets riches |
| **Pydantic** | Validation, schéma, sérialisation | Plus lourd, coercition à connaître | Frontières API, fichiers, env |

La règle pratique est **Pydantic à l'extérieur, dataclasses à l'intérieur** : un événement JSON devient un modèle Pydantic validé, puis est converti en dataclass de domaine pour le traitement ; les résultats internes et valeurs métier sont des dataclasses. Attention au passage : `MaDataclass(**model.model_dump())` recopie des valeurs brutes sans validation et peut réintroduire des `str` à la place de `datetime`, des `dict` au lieu d'objets imbriqués ou des `None` interdits. Écrivez un convertisseur explicite `to_domain(event) -> Order` qui construit les types riches (`OrderId`, centimes, dates UTC) et laisse `__post_init__` vérifier les invariants. Pour sérialiser vers Pydantic, activez `from_attributes=True` et préférez un modèle de réponse dédié qui contrôle les champs exposés ; pour un log ou une API, écrivez un `to_dict()` explicite au lieu de diffuser `asdict()` partout, qui copie récursivement et expose les champs internes.

**Pièges** : liste par défaut partagée ; croire `frozen=True` profondément immuable ; hériter de champs avec valeurs par défaut dans le désordre ; stocker des montants en flottants ; appeler `replace` en croyant copier les listes internes ; mettre de l'accès réseau ou disque dans le domaine. Testez vos invariants avec des cas limites (zéro, négatif, borne égale, liste vide) et documentez la convention de conversion dans le projet.

## 5. L'application

**Objectifs du chapitre**

- Écrire des dataclasses lisibles, immuables et économes en mémoire avec `frozen`, `slots` et `kw_only`.
- Garantir les invariants du domaine dans `__post_init__` et utiliser `replace`, `field` et `default_factory` à bon escient.
- Éviter les pièges des valeurs par défaut mutables, de l'héritage et de l'ordre des champs.
- Choisir entre dataclass, `NamedTuple`, `attrs` et Pydantic selon la couche applicative.
- Réaliser le TP 3 : modéliser des commandes, lignes et remises avec des objets immuables validés.

**Mise en pratique guidée**

- **3.4 TP 3 : Domaine commande et lignes de commande** — modéliser une commande immuable avec lignes, invariants, total et remise, sans dépendance externe.

## 6. La vérification

1. Pourquoi une dataclass `frozen=True` n'est-elle pas forcément immuable en profondeur ?
2. Quelle différence entre `default=[]` et `default_factory=list` ?
3. Quand utiliser `slots=True` et quels effets secondaires peut-il avoir ?
4. Pourquoi préférer Pydantic à la dataclass pour un JSON entrant ?
5. Que génère `order=True` et quels risques cela pose-t-il ?

> **À retenir**
> La dataclass est l'outil idéal pour un **modèle de domaine léger, lisible et immuable**. Mettez les invariants dans `__post_init__`, les types riches dans des valeurs dédiées, et gardez la validation de données externes à la frontière avec Pydantic. `replace` et `frozen` rendent les transformations explicites et sûres.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Écrire des dataclasses lisibles, immuables et économes en mémoire avec `frozen`, `slots` et `kw_only`.
> - Garantir les invariants du domaine dans `__post_init__` et utiliser `replace`, `field` et `default_factory` à bon escient.
> - Éviter les pièges des valeurs par défaut mutables, de l'héritage et de l'ordre des champs.
> - Choisir entre dataclass, `NamedTuple`, `attrs` et Pydantic selon la couche applicative.
> - Réaliser le TP 3 : modéliser des commandes, lignes et remises avec des objets immuables validés.

**Durée** : 4 h · **Prérequis** : modules 1 et 2, classes Python · **TP associé** : TP 3.

## 3.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 1 et 2 ; savoir écrire une classe avec `__init__`, distinguer une classe d'une instance, lire une annotation `x: int`, et comprendre la différence entre égalité (`==`) et identité (`is`). Savoir ce qu'est une exception et pourquoi on la lève (`raise ValueError`) est nécessaire pour les invariants.

Vocabulaire à fixer avant d'écrire une dataclass :

- **Champ** : attribut déclaré par une annotation dans le corps de la classe, par exemple `quantity: int`. Le décorateur lit les champs dans l'ordre de déclaration.
- **Dataclass** : classe dont le décorateur génère `__init__`, `__repr__` et `__eq__` à partir des champs. Ce n'est ni un validateur ni un objet de base de données.
- **`frozen=True`** : interdit la réaffectation d'attribut (`order.id = ...` lève `FrozenInstanceError`). Ce n'est pas une immutabilité profonde : une liste ou un objet contenu peut encore être modifié.
- **`slots=True`** : supprime le dictionnaire `__dict__` par instance et stocke les champs dans des emplacements fixes. Gain mémoire et d'accès, au prix de l'ajout dynamique d'attributs.
- **`kw_only=True`** : impose de passer les champs par mot-clé (`RetryPolicy(attempts=4)`), ce qui évite les inversions de paramètres et les conflits d'ordre en héritage.
- **`replace(obj, **changes)`** : crée une nouvelle instance en recopiant les champs et en remplaçant ceux indiqués. Sur un objet gelé, c'est la façon normale de « modifier » une valeur.
- **`field(default_factory=...)`** : produit une nouvelle valeur par défaut à chaque instance pour les valeurs mutables ; `field(default=...)` convient aux valeurs immuables.
- **`__post_init__`** : méthode appelée par l'`__init__` généré après affectation des champs ; lieu des invariants (`quantity > 0`) et de certaines normalisations.
- **Invariant** : propriété qui doit rester vraie pour toute instance valide (`end >= start`, pas de SKU en double). Si l'objet ne peut pas la garantir, il doit refuser de se construire.
- **Valeur / DTO / entité** : une valeur (`Money`, `Interval`) est définie par ses champs et souvent immuable ; un DTO transporte des données entre couches ; une entité a une identité (`Order.id`) et souvent un cycle de vie. Une dataclass sert surtout les valeurs et DTO simples.

**Analogie** : une dataclass est un **formulaire pré-imprimé** : le décorateur imprime les cases dans l'ordre et génère la façon de les remplir, de les afficher et de comparer deux formulaires. Il ne vérifie pas que les cases ont un sens : `__post_init__` est le contrôle qualité à la sortie du formulaire, et Pydantic est le guichet qui refuse un formulaire venu de l'extérieur avant même de le convertir.

```text
@dataclass(frozen=True, slots=True, kw_only=True)
             │
             ├─ lit les annotations dans l'ordre
             ├─ génère __init__(*, champs...) / __repr__ / __eq__
             └─ renforce frozen + supprime __dict__
                          │
                          ▼
              instance construite ──▶ __post_init__ (invariants)
                          │
              modification ? ──▶ replace(instance, ...) ──▶ nouvelle instance
                          │
              sérialisation ? ──▶ fonction explicite ou modèle Pydantic dédié
```

Une **dataclass** est une classe dont le rôle principal est de porter des données : elle génère `__init__`, `__repr__`, `__eq__` (et éventuellement `__lt__`, `__hash__`) à partir des annotations de champs. Elle ne remplace pas une classe métier qui a un comportement riche, mais elle excelle pour les **valeurs**, les **DTO**, les **configurations** et les **modèles de domaine** simples. Le gain est moins de code répétitif, une meilleure lisibilité et une représentation uniforme dans les logs et le débogueur.

Le point crucial est que les dataclasses **ne valident pas** les données par défaut : `OrderLine(quantity=-3, unit_price_cents=0)` se construit sans erreur. Pour un objet interne, on peut garantir les invariants dans `__post_init__` et lever `ValueError` ; pour des données externes (JSON, CSV, formulaire, API), il faut d'abord un parseur ou un modèle Pydantic qui vérifie types et contraintes. Mélanger les deux responsabilités conduit soit à des objets internes qui contiennent des valeurs incohérentes, soit à des objets de domaine lourds chargés de la sérialisation et de la validation de protocole.

L'**immutabilité** (`frozen=True`) est un outil de conception puissant : un objet immuable est plus facile à raisonner, à partager entre threads, à utiliser comme clé de dictionnaire ou d'ensemble (si tous ses champs sont hachables) et à tester. Elle a un coût : chaque modification crée un nouvel objet via `dataclasses.replace`. Pour les valeurs métier (argent, identifiant, intervalle, ligne de commande), ce compromis est souvent excellent. Pour de grands objets mutés en boucle, une structure mutable bien encapsulée peut être plus adaptée.

`slots=True` génère des `__slots__` : les instances n'ont plus de `__dict__`, ce qui réduit la mémoire et accélère légèrement l'accès aux attributs. En contrepartie, on ne peut plus ajouter d'attributs dynamiques et certains mécanismes (pickle, héritage multiple, introspection) demandent de la vigilance. `kw_only=True` force l'utilisation de mots-clés à la construction, ce qui évite les erreurs d'ordre et facilite l'ajout de champs ; c'est particulièrement utile pour les dataclasses d'héritage ou les objets à nombreux paramètres. Ces options sont disponibles à partir de Python 3.10.

## 3.1 Syntaxe, options et pièges

```python
from __future__ import annotations

from dataclasses import dataclass, field, fields, replace


@dataclass(frozen=True, slots=True, kw_only=True)
class RetryPolicy:
    attempts: int = 3
    backoff_seconds: tuple[float, ...] = field(default_factory=lambda: (0.5, 1.0, 2.0))
    jitter: bool = True

    def __post_init__(self) -> None:
        if self.attempts < 1:
            raise ValueError("attempts doit être >= 1")
        if any(delay < 0 for delay in self.backoff_seconds):
            raise ValueError("les délais doivent être positifs")


policy = RetryPolicy(attempts=4)
slower = replace(policy, attempts=5, jitter=False)
print(repr(slower))
print([f.name for f in fields(RetryPolicy)])
```

**Lecture pas à pas du premier bloc.** Cet exemple tient en une classe et deux lignes d'exécution :

1. `@dataclass(frozen=True, slots=True, kw_only=True)` : les trois options se combinent. `kw_only` change la signature en `RetryPolicy(*, attempts=..., backoff_seconds=..., jitter=...)` ; `frozen` supprime la réaffectation ; `slots` supprime `__dict__`. Les options sont lues à la définition de la classe, pas à chaque instance.
2. `attempts: int = 3` : un champ simple avec valeur par défaut immuable. L'ordre de déclaration détermine l'ordre de `__repr__`, d'éventuelles comparaisons et l'ordre de `fields()`.
3. `backoff_seconds: tuple[float, ...] = field(default_factory=...)` : la lambda est appelée à chaque construction, donc chaque instance reçoit son propre tuple. Même si le tuple est immuable, `default_factory` est la forme correcte dès que la valeur est construite. Le type `tuple[...]` plutôt que `list[...]` renforce l'immuabilité.
4. `def __post_init__(self)` : s'exécute après que `__init__` a posé `attempts`, `backoff_seconds` et `jitter`. Comme l'objet est `frozen`, il ne faut pas réaffecter `self.attempts = ...` ici ; on valide, ou on utilise `object.__setattr__` avec parcimonie si une normalisation est vraiment nécessaire.
5. `policy = RetryPolicy(attempts=4)` : les autres champs prennent leurs valeurs par défaut ; le tuple par défaut est créé par la fabrique, et `__post_init__` vérifie `attempts >= 1` et la positivité des délais.
6. `slower = replace(policy, attempts=5, jitter=False)` : copie les champs de `policy`, remplace les deux indiqués et construit une nouvelle instance. Les deux objets sont indépendants pour leurs attributs directs, mais un champ mutable contenu resterait partagé : `replace` n'est pas une copie profonde.
7. `repr(slower)` : montre `RetryPolicy(attempts=5, backoff_seconds=(0.5, 1.0, 2.0), jitter=False)`. L'ordre des champs dans le `repr` suit la déclaration, pas l'ordre des arguments de `replace`.
8. `[f.name for f in fields(RetryPolicy)]` : `fields()` lit les métadonnées de la classe ; c'est la même source d'information que le décorateur a utilisée pour générer le protocole. Utile pour un sérialiseur générique ou un débogage, pas pour valider des données externes.

**À observer dans les pièges** : essayez `RetryPolicy(0)` : le `kw_only` doit produire un `TypeError` avant même l'appel ; essayez `RetryPolicy(attempts=0)` : l'erreur doit venir de `__post_init__` avec le message métier. Essayez ensuite `policy.attempts = 10` : l'erreur `FrozenInstanceError` prouve que `frozen` agit sur la réaffectation d'attribut. Enfin, essayez `RetryPolicy(attempts=2).backoff_seconds += (1.0,)` : le tuple étant immuable, l'opération crée un nouveau tuple puis la réaffectation est refusée par `frozen` ; avec une `list`, le `append` aurait été accepté malgré `frozen`.

Les options principales :

| Option | Effet | Quand l'utiliser |
|---|---|---|
| `frozen=True` | Interdit la réaffectation des champs | Valeurs métier, clés, objets partagés |
| `slots=True` | Supprime `__dict__` par instance | Beaucoup d'instances, mémoire maîtrisée |
| `kw_only=True` | Construction uniquement par mots-clés | Héritage, paramètres nombreux, lisibilité |
| `order=True` | Génère les comparaisons d'ordre | Tri simple de valeurs ; attention à la cohérence |
| `eq=False` | Désactive l'égalité générée | Identité d'objet ou égalité personnalisée |
| `unsafe_hash=True` | Génère un hash sans `frozen` | À éviter sauf besoin précis et maîtrisé |

Les **pièges classiques** :

- **Valeur par défaut mutable** : `items: list[str] = []` lève une erreur à la définition ; utilisez `field(default_factory=list)`. Pour un objet immuable, préférez `tuple` plutôt que `list`.
- **Champs mutables dans un objet `frozen`** : `frozen=True` empêche de réassigner l'attribut, pas de modifier une liste contenue. Pour une vraie immutabilité, utilisez des types immuables (`tuple`, `frozenset`, `MappingProxyType` ou une copie défensive).
- **Héritage et ordre des champs** : les champs sans valeur par défaut ne peuvent pas suivre un champ avec valeur par défaut dans la même classe. `kw_only=True` réduit ce problème ; sinon, déclarez les champs requis d'abord ou utilisez `field(default=...)` avec discernement.
- **`__post_init__` et `frozen`** : pour normaliser un champ dans un objet gelé, utilisez `object.__setattr__(self, "name", value)` avec parcimonie, ou préférez un `classmethod` de construction qui calcule les valeurs avant l'instanciation.
- **`asdict` profond** : `dataclasses.asdict` copie récursivement les objets ; sur de gros graphes ou des objets non-dataclass, il peut être coûteux ou surprenant. Écrivez une sérialisation explicite pour les API et les logs.

### 3.1.1 Ce que le décorateur génère à l'exécution

`@dataclass` lit les annotations de la classe dans l'ordre de déclaration, crée un objet `Field` par attribut, puis ajoute des méthodes à la classe selon les options. L'ordre des champs est celui des annotations, pas celui de l'alphabétisation ni celui de l'héritage ; cet ordre détermine la signature de `__init__`, l'ordre de comparaison quand `order=True`, et le contenu de `__repr__`. En héritage, les champs de la classe mère précèdent ceux de la fille, ce qui explique les erreurs d'argument non par défaut après argument par défaut et justifie souvent `kw_only=True`. `InitVar` participe à `__init__` et à `__post_init__` mais n'est pas stocké ; `ClassVar` reste un attribut de classe et sort complètement du protocole généré.

Les méthodes générées ont des conséquences précises. `__eq__` compare les tuples de champs marqués `compare=True` et exige le même type de classe ; `order=True` compare ces tuples dans l'ordre de déclaration, ce qui peut produire un ordre métier absurde si `id` précède `amount` (par exemple trier des commandes par identifiant avant le montant). `frozen=True` remplace `__setattr__` et `__delattr__` pour lever `FrozenInstanceError`, et comme l'égalité reste définie, Python autohash la classe à partir des champs gelés : deux instances égales ont le même hash et peuvent servir de clés. À l'inverse, une dataclass mutable avec `eq=True` a `__hash__ = None` et est volontairement non hachable, car modifier un champ après insertion casserait la table de hachage. Le script suivant vérifie ces propriétés à l'exécution : égalité et hash cohérents pour une valeur gelée, hash désactivé pour la version mutable, et unicité dans un ensemble.

```python
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Point:
    x: int
    y: int


@dataclass
class MutablePoint:
    x: int
    y: int


p1, p2 = Point(1, 2), Point(1, 2)
print(f"egal={p1 == p2} hash_egal={hash(p1) == hash(p2)}")
print(f"hash_mutable={MutablePoint.__hash__}")
print(f"taille_set={len({p1, p2})}")
print(f"slots={Point.__slots__} dict_point={hasattr(p1, '__dict__')}")
```

`slots=True` génère `__slots__` à partir des champs : l'instance n'a plus de dictionnaire par objet, seulement un emplacement par champ, ce qui économise des dizaines à une centaine d'octets par instance ; sur un million d'objets, cela pèse des dizaines de mégaoctets et améliore la localité mémoire. Le prix est qu'on ne peut plus ajouter d'attribut dynamique, que les références faibles exigent `weakref_slot=True` et que certaines bibliothèques supposent un `__dict__`. Mesurez avec `tracemalloc` avant de généraliser.

`__post_init__` s'exécute à la fin de l'`__init__` généré, après les affectations ; c'est le bon endroit pour normaliser puis valider, et il est rappelé sur chaque `replace`. Une normalisation dans un objet `frozen` exige `object.__setattr__` ; si la transformation est non triviale, calculez la valeur avant l'instanciation dans une `classmethod` dédiée. Un champ `init=False` ou une `property` évite aussi de stocker des valeurs dérivées.

### 3.1.2 Mémoire réelle d'une dataclass : ce que `slots=True` supprime

Sans `slots`, chaque instance possède un dictionnaire `__dict__` qui associe les noms d'attributs à leurs valeurs. Ce dictionnaire est un objet Python à part entière, souvent plus volumineux que les champs eux-mêmes pour une petite valeur comme `Point(x, y)`, et il ajoute un niveau d'indirection à chaque accès. Avec `slots=True`, le décodeur crée des descripteurs de type `member_descriptor` stockés dans un tableau fixe sur l'instance : plus de `__dict__`, un accès direct à un emplacement, et une empreinte réduite d'un facteur typiquement 3 à 7 pour une classe de deux à cinq champs. Le gain en mémoire est mesurable, le gain CPU est réel mais secondaire face au choix algorithme/données. Le coût est structurel : impossible d'ajouter un attribut après construction, les bibliothèques qui inspectent `vars(obj)` ou copient via `__dict__` peuvent échouer, et l'héritage d'une classe sans `__slots__` recrée un `__dict__` chez l'enfant. `weakref_slot=True` ajoute un emplacement pour `weakref` (sinon une instance à slots n'est pas référençable faiblement) ; `pickle` et copie fonctionnent avec les slots générés, mais les champs à descripteurs personnalisés demandent un test.

```python
from dataclasses import dataclass
from sys import getsizeof


@dataclass
class PointDict:
    x: int
    y: int


@dataclass(slots=True)
class PointSlots:
    x: int
    y: int


with_dict = PointDict(1, 2)
with_slots = PointSlots(1, 2)
bytes_dict = getsizeof(with_dict) + getsizeof(with_dict.__dict__)
bytes_slots = getsizeof(with_slots)
print(f"dict_octets={bytes_dict} slots_octets={bytes_slots} ratio={bytes_dict / bytes_slots:.1f}")
print(f"slots_sans_dict={not hasattr(with_slots, '__dict__')}")
with_dict.z = 3
try:
    with_slots.z = 3
except AttributeError as exc:
    print(f"attribut_dynamique_refuse={type(exc).__name__}")
```

**Lecture pas à pas du bloc mémoire.** L'objectif n'est pas de mémoriser des tailles, mais de relier une ligne de code à une structure en mémoire :

1. `class PointDict:` avec `@dataclass` sans `slots` : chaque instance contient un pointeur vers un objet `dict` (`__dict__`), qui associe `"x"` et `"y"` à deux objets `int`. `getsizeof(with_dict)` ne compte que l'enveloppe de l'instance, pas le dictionnaire séparé : c'est pourquoi le script ajoute `getsizeof(with_dict.__dict__)`.
2. `class PointSlots:` avec `slots=True` : le décorateur ajoute `__slots__ = ("x", "y")` et des descripteurs. L'instance stocke directement les deux références ; `hasattr(with_slots, "__dict__")` vaut `False`. Il n'y a plus de table de hachage par instance à parcourir pour trouver un champ.
3. `with_dict.z = 3` : accepté, car un dictionnaire peut recevoir une clé arbitraire. `with_slots.z = 3` : refusé (`AttributeError`), car l'ensemble des emplacements est fixé par la classe. C'est un changement de contrat : les bibliothèques qui ajoutent des attributs dynamiques ou utilisent `vars(obj)` peuvent échouer.
4. `ratio = bytes_dict / bytes_slots` : le rapport dépend de la version de Python, du nombre de champs et des objets contenus. Le chiffre à retenir est qualitatif : l'économie est de l'ordre de quelques dizaines à quelques centaines d'octets par petite instance. Pour un objet qui contient déjà un gros `dict` ou une grosse liste, le gain relatif devient faible.
5. `slots=True` interagit avec l'héritage : si une classe mère n'a pas de slots, l'enfant hérite malgré tout d'un `__dict__`. Testez l'héritage et les références faibles avant de généraliser. `pickle` et `copy` fonctionnent avec les slots générés, mais les champs personnalisés et les descripteurs demandent un test ciblé.

Sur un million d'instances, passer de 300 à 56 octets économise environ 244 Mo, sans compter la pression sur le ramasse-miettes et la meilleure localité lors d'un parcours. Mesurez votre cas réel avec `tracemalloc` ou `sys.getsizeof` avant de généraliser, car une classe qui contient déjà de gros objets ne doit son gain qu'aux quelques dizaines d'octets de l'enveloppe.

## 3.2 Invariants, validation et comportement

Une dataclass de domaine doit garantir ce qu'elle affirme. Si `Order` possède des lignes, elle ne doit pas pouvoir exister avec une liste vide ; si `Quantity` est un entier, elle ne doit pas accepter `-1` ; si un intervalle a un début et une fin, le début doit précéder la fin. Ces règles vont dans `__post_init__` ou dans des types dédiés (`Quantity`, `Money`, `DateRange`) qui centralisent la validation et rendent le domaine plus expressif.

```python
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Interval:
    start: int
    end: int

    def __post_init__(self) -> None:
        if self.end < self.start:
            raise ValueError("end doit être >= start")

    @property
    def length(self) -> int:
        return self.end - self.start

    def overlaps(self, other: Interval) -> bool:
        return self.start < other.end and other.start < self.end


a = Interval(1, 5)
b = Interval(4, 8)
print(f"length={a.length} overlaps={a.overlaps(b)}")
```

Les méthodes et propriétés ajoutent du comportement sans transformer l'objet en fourre-tout : `length`, `overlaps`, `total_cents` sont des dérivations naturelles des champs. En revanche, une méthode qui appelle une base de données, écrit un fichier ou fait un appel HTTP ne devrait pas vivre dans une dataclass de domaine : elle appartient à un service ou à un adaptateur. Cette séparation rend les objets testables et indépendants de l'infrastructure.

Pour la sérialisation, distinguez les besoins : un log ou un debug peut utiliser un `dict` explicite ; une API externe doit avoir un schéma stable et versionné ; un stockage interne peut préférer un format binaire ou colonnaire. `asdict` est pratique pour un debug rapide, mais pour une API, écrivez `to_dict()` avec les noms de champs publics et ne sérialisez pas les champs internes. À l'inverse, ne mettez pas de `from_dict` tolérant dans la dataclass si les données viennent de l'extérieur : faites valider par Pydantic, puis convertissez en dataclass de domaine.

`InitVar` permet de passer un paramètre d'initialisation non stocké, utile pour une validation contextuelle (par exemple un `clock` ou une liste de devises autorisées). Utilisez-le rarement : un paramètre qui n'est pas un état de l'objet est souvent le signe qu'il faut une fonction de construction ou un service. Les `ClassVar` ne sont pas des champs d'instance et ne participent pas à `__init__`, `__eq__` ou `asdict`.

### 3.2.1 Représenter l'argent et arrondir sans dérive binaire

Un `float` IEEE-754 est un binaire à 53 bits de signification : `0.1` n'a pas de représentation exacte, comme `1/3` en décimal. Additionner cent fois `19.99` accumule donc une erreur d'arrondi, et comparer `total == 1999.00` peut échouer de façon incompréhensible ; en revanche, multiplier des centimes entiers (`1999 * 100`) est exact. Pour les montants, choisissez une unité entière documentée (centimes, micro-unités) ou `Decimal` avec un contexte et un mode d'arrondi explicites ; jamais `float` pour une comptabilité. `Decimal("0.1")` construit exactement le décimal demandé, mais reste un décimal *fini* : il faut définir combien de chiffres après la virgule sont conservés et comment les demi-centimes sont arrondis. Le mode par défaut `ROUND_HALF_EVEN` (arrondi bancaire) transforme `2.5` en `2` et `3.5` en `4`, tandis que le monde commercial utilise souvent `ROUND_HALF_UP`. Le choix n'est pas cosmétique : sur un million de lignes, une différence d'arrondi d'un centime représente 10 000 centimes d'écart.

```python
from decimal import Decimal, ROUND_HALF_UP

float_total = sum([19.99] * 100)
decimal_total = sum([Decimal("19.99")] * 100)
cents_total = 1999 * 100
print(f"float={float_total!r} egal_attendu={float_total == 1999.0}")
print(f"decimal={decimal_total} cents={cents_total}")

print(f"round_python_2_5={round(2.5)} round_python_3_5={round(3.5)}")
half_up = Decimal("2.5").quantize(Decimal("1"), rounding=ROUND_HALF_UP)
half_even = Decimal("2.5").quantize(Decimal("1"))
print(f"half_up={half_up} half_even={half_even}")
```

Pour une remise, l'arrondi au centime le plus proche avec les demi-centimes vers le haut s'écrit sur des entiers positifs `(amount_cents * (100 - percent) + 50) // 100` ; pour les montants négatifs (avoirs), cette formule n'est plus symétrique et il faut décider d'une convention métier. Testez les bornes `percent = 0` et `100` (le total doit rester positif ou nul), vérifiez qu'une remise ne crée pas de montant négatif, et documentez si l'arrondi s'applique par ligne ou sur le total : les deux donnent des résultats différents. Un type de domaine `Money` avec devise et centimes entiers, ou un constructeur validant, évite de faire circuler des nombres nus dont l'unité change entre couches.

## 3.3 Dataclass, NamedTuple, attrs, Pydantic : lequel choisir ?

| Outil | Points forts | Limites | Usage typique |
|---|---|---|---|
| **dataclass** | Standard, lisible, options `frozen/slots/kw_only`, peu de magie | Pas de validation ni parsing intégrés, pas de JSON Schema | Domaine, DTO internes, configuration, résultats |
| **NamedTuple** | Immuable, tuple, compatible avec le déballage et l'indexation | Moins flexible pour les méthodes, champs moins explicites, égalité avec tuple | Petites valeurs retournées, compatibilité tuple |
| **attrs** | Très riche (validators, converters, slots, frozen), mature | Dépendance externe, API plus large | Bibliothèques, projets qui veulent des validateurs légers |
| **Pydantic** | Parsing/validation, coercition contrôlée, JSON Schema, sérialisation, erreurs détaillées | Plus lourd, coercition à connaître, orienté frontières | Entrées API, fichiers, env, événements, configuration |

La règle pratique : **Pydantic à l'extérieur, dataclasses à l'intérieur**. Un événement JSON devient un modèle Pydantic validé, puis est converti en dataclass de domaine (ou en objets métier) pour le traitement. Les résultats internes, les options de calcul et les valeurs métier sont des dataclasses. Si le projet est petit et que les frontières sont peu nombreuses, Pydantic partout peut être pragmatique ; si le domaine est riche et testé intensivement, les dataclasses immuables sont plus légères et plus explicites. Documentez la convention dans le projet pour éviter que chaque module invente la sienne.

### 3.3.1 Convertir sans perdre les types ni les invariants

Le passage de Pydantic au domaine n'est pas un simple `MyDataclass(**model.model_dump())` : cette écriture recrée les valeurs brutes sans validation et peut réintroduire des `str` à la place de `datetime`, des `dict` au lieu d'objets imbriqués ou des `None` interdits. Écrivez un convertisseur explicite, par exemple `to_domain(event: OrderEvent) -> Order`, qui construit les types riches (`OrderId`, centimes, dates UTC) et laisse `__post_init__` vérifier les invariants. Convertissez chaque enfant, une seule fois à la frontière du lot, puis travaillez avec les dataclasses.

`replace` ne fait pas de copie profonde : un champ contenant une `list` resterait partagé entre l'ancienne et la nouvelle instance ; stockez des collections immuables si l'immutabilité profonde est un invariant. Pour sérialiser vers Pydantic, activez `from_attributes=True` et préférez un modèle de réponse dédié qui contrôle les champs exposés.

> **Erreur de débutant** : déclarer `lignes: list[str] = []` dans une dataclass (la même liste est partagée par toutes les instances), ou croire que `frozen=True` rend une liste interne immuable. Utilisez `field(default_factory=list)` et, pour une valeur gelée, préférez un tuple ou une structure réellement immuable ; les invariants se vérifient dans `__post_init__`.

> **En production / DevOps** : réservez les dataclasses au domaine interne et aux valeurs simples ; validez les JSON/CSV à la frontière avec Pydantic avant de construire l'objet métier. `frozen=True` et `slots=True` simplifient le partage entre threads et réduisent la mémoire, mais un objet gelé qui contient une liste reste mutable : documentez et testez les invariants plutôt que de supposer que le type suffit.

> **À savoir expliquer** : ce que le décorateur génère (`__init__`, `__repr__`, `__eq__`), ce que `slots=True` supprime, pourquoi `frozen=True` est une immutabilité superficielle, et quand choisir `replace`, `NamedTuple`, `attrs` ou Pydantic.

## 3.4 TP 3 : Domaine commande et lignes de commande

**Objectif** : modéliser une commande immuable avec lignes, invariants, total et remise, sans dépendance externe.

```python
from __future__ import annotations

from dataclasses import dataclass, replace


@dataclass(frozen=True, slots=True)
class OrderLine:
    sku: str
    quantity: int
    unit_price_cents: int

    def __post_init__(self) -> None:
        if not self.sku:
            raise ValueError("sku requis")
        if self.quantity <= 0:
            raise ValueError("quantite doit etre positive")
        if self.unit_price_cents < 0:
            raise ValueError("prix negatif interdit")

    @property
    def total_cents(self) -> int:
        return self.quantity * self.unit_price_cents


@dataclass(frozen=True, slots=True)
class Order:
    id: str
    lines: tuple[OrderLine, ...]
    coupon: str | None = None

    def __post_init__(self) -> None:
        if not self.id:
            raise ValueError("id requis")
        if not self.lines:
            raise ValueError("une commande doit avoir au moins une ligne")
        skus = [line.sku for line in self.lines]
        if len(skus) != len(set(skus)):
            raise ValueError("sku en double")

    @property
    def total_cents(self) -> int:
        return sum(line.total_cents for line in self.lines)

    def with_discount(self, percent: int) -> Order:
        if not 0 <= percent <= 100:
            raise ValueError("remise hors bornes")
        discounted = tuple(
            replace(
                line,
                unit_price_cents=(line.unit_price_cents * (100 - percent) + 50) // 100,
            )
            for line in self.lines
        )
        return replace(self, lines=discounted, coupon=f"pct-{percent}")


order = Order(
    id="cmd-1042",
    lines=(
        OrderLine("SKU-A", 2, 1290),
        OrderLine("SKU-B", 1, 450),
        OrderLine("SKU-C", 3, 990),
    ),
)
reduced = order.with_discount(10)
print(f"total={order.total_cents} lignes={len(order.lines)}")
print(f"total_remise={reduced.total_cents} coupon={reduced.coupon}")
print(f"origine_inchangee={order.total_cents == 6000 and order.coupon is None}")
try:
    OrderLine("SKU-X", 0, 100)
except ValueError as exc:
    print(f"erreur_attendue={exc}")
```

**Lecture pas à pas du TP et ce qu'il faut observer** :

- **`OrderLine`** : trois champs simples et deux invariants de valeur (`sku` non vide, `quantity > 0`, prix positif ou nul). Le total n'est pas stocké : il est calculé par une `@property`, donc il ne peut pas devenir incohérent avec `quantity * unit_price_cents`. En `frozen`, une ligne ne peut pas être modifiée après construction ; la remise ci-dessous en crée une nouvelle.
- **`Order`** : `lines` est un `tuple[OrderLine, ...]`, pas une liste. Le tuple empêche d'ajouter une ligne après coup et rend le champ lui-même immuable. `__post_init__` vérifie que la commande a au moins une ligne et que les SKU sont uniques : c'est un invariant croisé que la dataclass ne peut pas déduire des types.
- **`with_discount(percent)`** : valide d'abord la borne `0 <= percent <= 100` sur la nouvelle valeur, puis construit un nouveau tuple de lignes via `replace(line, ...)`, puis un nouvel `Order` via `replace(self, ...)`. `self` et ses lignes restent inchangés : c'est ce que démontre `origine_inchangee`. Le calcul `(unit_price_cents * (100 - percent) + 50) // 100` arrondit au centime le plus proche par ligne ; changer l'ordre (total d'abord, remise ensuite) change le résultat. Le coupon est un champ dérivé du contexte de remise, voilà pourquoi il change.
- **Erreur attendue** : `OrderLine("SKU-X", 0, 100)` construit les arguments puis appelle `__post_init__`, qui lève `ValueError`. Le message est destiné à l'appelant; aucun objet invalide n'est retourné. **Piège** : si vous utilisez `OrderLine.__new__` ou `object.__new__`, vous contournez l'`__init__` et donc l'invariant ; ne le faites pas dans le code métier.
- **Ce que le TP demande de prolonger** : `add_line` doit construire un nouveau tuple et un nouvel `Order` ; `summary` est une méthode de lecture sans effet de bord ; remplacer le calcul de remise par un objet `Discount` déplace la validation dans `Discount.__post_init__` et rend le calcul explicite selon `kind`. La validation de `coupon` commence par `min_length=1` ; `max_length=10` n'est pas une borne exprimée par défaut dans ce script, l'observable `coupon=""` suffit à guider la modification.

**Travail demandé** :

1. Expliquez pourquoi `order` reste inchangée après `with_discount` et pourquoi `coupon` change.
2. Ajoutez une méthode `add_line(line: OrderLine) -> Order` qui refuse un SKU déjà présent et retourne une nouvelle commande.
3. Ajoutez une propriété `quantity_total` et une méthode `summary() -> str` lisible.
4. Remplacez le calcul de remise par un objet `Discount` (`kind: Literal["percent", "fixed"]`) sans casser l'immutabilité. Où placez-vous la validation ?
5. Discutez : faut-il convertir `Order` en modèle Pydantic pour l'envoyer à une API ? Proposez une fonction de sérialisation explicite et un schéma de réponse.

**Résultat attendu** : `total=6000 lignes=3`, `total_remise=5400 coupon=pct-10`, `origine_inchangee=True`, `erreur_attendue=quantite doit etre positive`. Le calcul de remise arrondit au centime le plus proche par ligne ; selon la règle métier, une remise peut s'appliquer au total ou par ligne : documentez le choix et testez les arrondis.

### Dépannage

- **`ValueError: mutable default <class 'list'> for field ...`** : remplacez `= []` par `field(default_factory=list)`, ou utilisez un `tuple` immuable.
- **`TypeError: non-default argument follows default argument`** : ordonnez les champs ou activez `kw_only=True`.
- **`FrozenInstanceError`** : vous essayez de réaffecter un champ d'un objet gelé ; créez une copie avec `replace` ou revoyez la conception.

## 3.5 Quiz

1. Pourquoi une dataclass `frozen=True` n'est-elle pas forcément immuable en profondeur ?
2. Quelle différence entre `default=[]` et `default_factory=list` ?
3. Quand utiliser `slots=True` et quels effets secondaires peut-il avoir ?
4. Pourquoi préférer Pydantic à la dataclass pour un JSON entrant ?
5. Que génère `order=True` et quels risques cela pose-t-il ?

> **À retenir**
> La dataclass est l'outil idéal pour un **modèle de domaine léger, lisible et immuable**. Mettez les invariants dans `__post_init__`, les types riches dans des valeurs dédiées, et gardez la validation de données externes à la frontière avec Pydantic. `replace` et `frozen` rendent les transformations explicites et sûres.
<!-- DETAIL:FIN -->
