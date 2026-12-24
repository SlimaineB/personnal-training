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

## 3.3 Dataclass, NamedTuple, attrs, Pydantic : lequel choisir ?

| Outil | Points forts | Limites | Usage typique |
|---|---|---|---|
| **dataclass** | Standard, lisible, options `frozen/slots/kw_only`, peu de magie | Pas de validation ni parsing intégrés, pas de JSON Schema | Domaine, DTO internes, configuration, résultats |
| **NamedTuple** | Immuable, tuple, compatible avec le déballage et l'indexation | Moins flexible pour les méthodes, champs moins explicites, égalité avec tuple | Petites valeurs retournées, compatibilité tuple |
| **attrs** | Très riche (validators, converters, slots, frozen), mature | Dépendance externe, API plus large | Bibliothèques, projets qui veulent des validateurs légers |
| **Pydantic** | Parsing/validation, coercition contrôlée, JSON Schema, sérialisation, erreurs détaillées | Plus lourd, coercition à connaître, orienté frontières | Entrées API, fichiers, env, événements, configuration |

La règle pratique : **Pydantic à l'extérieur, dataclasses à l'intérieur**. Un événement JSON devient un modèle Pydantic validé, puis est converti en dataclass de domaine (ou en objets métier) pour le traitement. Les résultats internes, les options de calcul et les valeurs métier sont des dataclasses. Si le projet est petit et que les frontières sont peu nombreuses, Pydantic partout peut être pragmatique ; si le domaine est riche et testé intensivement, les dataclasses immuables sont plus légères et plus explicites. Documentez la convention dans le projet pour éviter que chaque module invente la sienne.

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
