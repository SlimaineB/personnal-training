# Module 3 — Dataclasses et modèles de domaine

> **Objectifs**
>
> - Écrire des dataclasses lisibles, immuables et économes en mémoire avec `frozen`, `slots` et `kw_only`.
> - Garantir les invariants du domaine dans `__post_init__` et utiliser `replace`, `field` et `default_factory` à bon escient.
> - Éviter les pièges des valeurs par défaut mutables, de l'héritage et de l'ordre des champs.
> - Choisir entre dataclass, `NamedTuple`, `attrs` et Pydantic selon la couche applicative.
> - Réaliser le TP 3 : modéliser des commandes, lignes et remises avec des objets immuables validés.

**Durée** : 4 h · **Prérequis** : modules 1 et 2, classes Python · **TP associé** : TP 3.

## 3.0 Comprendre les concepts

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

## 3.4 TP 3 — Domaine commande et lignes de commande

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
