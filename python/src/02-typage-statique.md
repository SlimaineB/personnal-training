# Module 2 — Typage statique et contrats

> **Objectifs**
>
> - Utiliser les annotations modernes sans les confondre avec une validation à l'exécution.
> - Choisir entre types intégrés, `Literal`, `NewType`, `Annotated`, génériques, `Protocol` et `TypedDict`.
> - Écrire des contrats lisibles aux frontières et faire progresser un projet vers un typage strict.
> - Configurer mypy ou pyright, interpréter les erreurs et limiter les échappatoires (`Any`, `cast`, `# type: ignore`).
> - Réaliser le TP 2 : modéliser des commandes avec des types et des protocoles, puis vérifier le contrat à l'exécution.

**Durée** : 4 h · **Prérequis** : module 1, classes et fonctions Python · **TP associé** : TP 2.

## 2.0 Comprendre les concepts

Python est **typé dynamiquement** : une variable peut contenir n'importe quel objet et l'erreur de type se manifeste à l'exécution. Les **annotations de type** (`x: int`, `def f(x: str) -> bool`) n'ont aucun effet sur l'exécution par défaut : elles documentent l'intention et alimentent les vérificateurs statiques (mypy, pyright) ainsi que les IDE. Le **typage statique** détecte avant l'exécution des erreurs comme passer une chaîne à une fonction qui attend un entier, oublier de gérer `None`, ou retourner une structure différente de celle annoncée. Il ne remplace pas les tests ni la validation des données externes : un `str` annoté peut être vide, un `int` peut être négatif, et un JSON décodé reste du `Any` tant qu'il n'est pas validé.

Le typage est **graduel** : on peut annoter les modules critiques sans rendre tout le dépôt strict immédiatement. La difficulté vient des frontières : une fonction qui renvoie `Any` (JSON, bibliothèque non typée, variable d'environnement) contamine tout ce qu'elle touche. La bonne pratique est de convertir les données non fiables en types précis le plus tôt possible, puis de faire circuler des types riches à l'intérieur. Pydantic (module 4) fait cette conversion à l'exécution pour les entrées externes ; les annotations statiques décrivent le reste du programme.

Un **contrat** est l'ensemble des promesses d'une fonction ou d'un objet : types acceptés, types retournés, invariants, erreurs possibles et effets de bord. Les annotations couvrent une partie du contrat ; les tests, les validateurs et la documentation couvrent le reste. Le but n'est pas de « plaire au vérificateur » avec des `cast` partout, mais de rendre explicites les hypothèses pour que le compilateur, l'IDE et le relecteur puissent les vérifier.

## 2.1 Annotations essentielles et types riches

Depuis Python 3.9/3.10, on écrit `list[int]`, `dict[str, float]`, `tuple[int, str]` et `X | None` (union) directement. Ajoutez `from __future__ import annotations` pour que les annotations soient évaluées plus tardivement (références circulaires, performances d'import) ; c'est courant dans les projets 3.10+, mais vérifiez la compatibilité avec les bibliothèques qui introspectent les annotations à l'exécution (Pydantic, FastAPI, attrs, etc.).

```python
from __future__ import annotations

from typing import Annotated, Final, Literal, NewType, TypedDict

OrderId = NewType("OrderId", str)
Cents = Annotated[int, "montant en centimes, positif"]
Status = Literal["pending", "paid", "cancelled"]
MAX_ITEMS: Final = 100


class OrderRow(TypedDict):
    id: OrderId
    amount_cents: Cents
    status: Status


def parse_status(raw: str) -> Status:
    if raw in ("pending", "paid", "cancelled"):
        return raw  # type: ignore[return-value] si le vérificateur ne rétrécit pas
    raise ValueError(f"statut inconnu: {raw!r}")
```

- **`Literal`** restreint les valeurs possibles ; très utile pour les statuts, modes, noms de colonnes. Le vérificateur contrôle les affectations, mais `str` ne devient pas `Literal` automatiquement : il faut valider à l'exécution.
- **`NewType`** crée un type distinct au niveau statique (`OrderId` n'est pas n'importe quel `str`) sans coût à l'exécution. Parfait pour éviter d'échanger un identifiant et un nom de client.
- **`Annotated`** attache une métadonnée (unité, contrainte, documentation) ; Pydantic et d'autres outils l'exploitent pour la validation.
- **`TypedDict`** décrit un dictionnaire à clés fixes et types connus, utile pour les lignes JSON/CSV ou les dictionnaires de configuration.
- **`Final`** indique qu'une variable ou un attribut ne doit pas être réassigné ; le vérificateur le contrôle.

Pour les structures de données, distinguez `tuple[int, str]` (hétérogène, longueur fixe), `tuple[int, ...]` (homogène), `list[int]` (mutable) et `Sequence[int]` (interface de lecture). Préférez `Sequence`, `Iterable`, `Mapping` dans les paramètres quand vous ne modifiez pas la collection : l'appelant peut passer une liste, un tuple ou une vue, et le contrat exprime mieux l'intention.

## 2.2 Génériques, protocoles et fonctions surchargées

Un **générique** factorise un code sur des types tout en conservant l'information : `def first(items: Sequence[T]) -> T`. Un **`TypeVar`** déclare le type variable ; avec `from __future__ import annotations`, il peut être utilisé dans les annotations. Un **`Protocol`** définit un type structurel : tout objet qui possède les méthodes/attributs requis est compatible, sans héritage explicite. C'est idéal pour découpler la logique d'une implémentation concrète (lecteur de fichier, client HTTP, dépôt de données) et pour les tests.

```python
from __future__ import annotations

from typing import Generic, Iterable, Protocol, TypeVar

T = TypeVar("T")


class SupportsClose(Protocol):
    def close(self) -> None: ...


class Repository(Protocol[T]):
    def get(self, key: str) -> T | None: ...
    def save(self, key: str, value: T) -> None: ...


class InMemoryRepository(Generic[T]):
    def __init__(self) -> None:
        self._items: dict[str, T] = {}

    def get(self, key: str) -> T | None:
        return self._items.get(key)

    def save(self, key: str, value: T) -> None:
        self._items[key] = value


def load_all(repo: Repository[T], keys: Iterable[str]) -> list[T]:
    result: list[T] = []
    for key in keys:
        value = repo.get(key)
        if value is not None:
            result.append(value)
    return result
```

`@overload` sert quand le type de retour dépend du type d'entrée (par exemple `parse(x: str) -> int` et `parse(x: bytes) -> int` ou un retour `None` selon un littéral booléen). Utilisez-le avec parcimonie : une fonction qui nécessite cinq surcharges est souvent le signe d'une API à repenser. Pour les unions, préférez un **type discriminé** (`{"kind": "card", ...}` avec `Literal`) à des unions ambiguës ; Pydantic et les `match`/`case` Python 3.10+ rendent ce style très lisible.

La **variance** explique pourquoi `list[int]` n'est pas un `list[object]` (une liste mutable peut être modifiée), alors que `Sequence[int]` est compatible avec `Sequence[object]` (lecture seule). En pratique, utilisez des types immuables ou des interfaces de lecture dans les paramètres pour éviter les erreurs subtiles ; ne marquez `TypeVar(..., covariant=True)` que lorsque vous maîtrisez le contrat.

## 2.3 Configurer et faire progresser le typage

Pour pyright, un fichier `pyrightconfig.json` ou la section `[tool.pyright]` définit `include`, `exclude`, `pythonVersion`, `typeCheckingMode` (`off`, `basic`, `standard`, `strict`), `reportMissingTypeStubs`, etc. Pour mypy, `[tool.mypy]` avec `python_version`, `strict = true`, `warn_unused_ignores`, `disallow_untyped_defs`, `plugins` éventuels. Commencez par `src/`, laissez `tests/` moins strict au début, puis augmentez progressivement. En CI, exécutez le vérificateur sur tout le dépôt et faites échouer le build sur les nouvelles erreurs ; pour une migration legacy, utilisez une liste d'exclusions temporaire et un objectif de réduction.

Politique des échappatoires : `Any` est autorisé aux frontières explicites et dans les tests de compatibilité, jamais comme solution de confort. `cast(T, value)` affirme un type au vérificateur sans vérification à l'exécution : à réserver aux endroits où une validation runtime a déjà eu lieu, avec un commentaire. `# type: ignore[...]` doit citer le code d'erreur et une raison ; `warn_unused_ignores` détecte les commentaires devenus inutiles. `TYPE_CHECKING` permet d'importer des types uniquement pour le vérificateur et d'éviter des cycles à l'exécution.

Les tests de typage existent : `pytest --mypy` (plugin), `pyright --verifytypes`, ou des fichiers `typing_extensions.assert_type` / `reveal_type`. Le plus utile reste un petit module de tests qui appelle les fonctions avec des cas valides et invalides et vérifie les erreurs attendues. Le typage statique ne remplace pas les tests d'exécution, mais il réduit fortement la classe d'erreurs « mauvais type » avant même de lancer la suite.

## 2.4 TP 2 — Contrats typés et protocoles

**Objectif** : modéliser une commande, un statut et un dépôt avec des types précis, puis vérifier le comportement à l'exécution.

```python
from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, Iterable, Literal, NewType, Protocol, TypeVar

OrderId = NewType("OrderId", str)
Status = Literal["pending", "paid", "cancelled"]
T = TypeVar("T")


@dataclass(frozen=True, slots=True)
class Order:
    id: OrderId
    amount_cents: int
    status: Status

    def __post_init__(self) -> None:
        if self.amount_cents <= 0:
            raise ValueError("amount_cents doit être positif")


class Repository(Protocol[T]):
    def save(self, key: str, value: T) -> None: ...
    def get(self, key: str) -> T | None: ...


class MemoryRepository(Generic[T]):
    def __init__(self) -> None:
        self._data: dict[str, T] = {}

    def save(self, key: str, value: T) -> None:
        self._data[key] = value

    def get(self, key: str) -> T | None:
        return self._data.get(key)


def parse_status(raw: object) -> Status:
    if raw == "pending":
        return "pending"
    if raw == "paid":
        return "paid"
    if raw == "cancelled":
        return "cancelled"
    raise ValueError("status invalide")


def parse_order(raw: dict[str, object]) -> Order:
    raw_id = raw.get("id")
    raw_amount = raw.get("amount_cents")
    if not isinstance(raw_id, str) or not raw_id:
        raise ValueError("id invalide")
    if not isinstance(raw_amount, int) or isinstance(raw_amount, bool):
        raise ValueError("amount_cents invalide")
    return Order(OrderId(raw_id), raw_amount, parse_status(raw.get("status")))


def total_by_status(
    orders: Iterable[Order],
) -> dict[Status, int]:
    totals: dict[Status, int] = {"pending": 0, "paid": 0, "cancelled": 0}
    for order in orders:
        totals[order.status] += order.amount_cents
    return totals


repo: Repository[Order] = MemoryRepository[Order]()
parsed = [
    parse_order({"id": "o-1", "amount_cents": 1290, "status": "paid"}),
    parse_order({"id": "o-2", "amount_cents": 450, "status": "pending"}),
    parse_order({"id": "o-3", "amount_cents": 990, "status": "paid"}),
]
for order in parsed:
    repo.save(order.id, order)

stored = [o for o in (repo.get(o.id) for o in parsed) if o is not None]
print(f"total={sum(o.amount_cents for o in stored)}")
print("par_statut=" + str(total_by_status(stored)))
try:
    parse_order({"id": "o-4", "amount_cents": 0, "status": "paid"})
except ValueError as exc:
    print(f"erreur_attendue={exc}")
```

**Travail demandé** :

1. Lancez `uv run pyright` (ou mypy) : corrigez les erreurs sans utiliser `cast` ni `Any`.
2. Ajoutez une fonction `apply_discount(order: Order, percent: int) -> Order` qui retourne une nouvelle commande immuable et valide `0 <= percent <= 100`.
3. Ajoutez un second dépôt (`FileRepository`) qui respecte le `Protocol` sans hériter de `MemoryRepository` ; vérifiez que `Repository[Order]` l'accepte.
4. Modifiez `parse_order` pour retourner un `TypedDict` ou une dataclass `ParseError` au lieu de lever une exception, puis discutez du compromis pour l'appelant.
5. Écrivez trois cas de test : un cas valide, un montant négatif, un statut inconnu. Que vérifie le typeur, que vérifie le test ?

**Résultat attendu** : `total=2730`, `par_statut={'pending': 450, 'paid': 2280, 'cancelled': 0}`, `erreur_attendue=amount_cents doit être positif`. Le typeur vérifie la cohérence des annotations ; le test vérifie que l'invariant et le parsing refusent bien les données invalides.

### Dépannage

- Si pyright signale que `raw_status` est `object`, c'est normal : le `in` ne rétrécit pas toujours le type ; ajoutez une variable annotée `status: Status` après la validation ou utilisez `typing.cast` **après** le contrôle runtime, avec un commentaire.
- `isinstance(True, int)` vaut `True` en Python : pour un entier métier, excluez explicitement `bool` si nécessaire.
- Un `# type: ignore` sans code masque aussi les futures erreurs ; utilisez `# type: ignore[code]` et activez `warn_unused_ignores`.

## 2.5 Quiz

1. Une annotation `x: int` empêche-t-elle de passer une chaîne à l'exécution ?
2. Quelle différence entre `NewType("OrderId", str)` et `Annotated[str, "id"]` ?
3. Pourquoi préférer `Sequence[T]` à `list[T]` dans un paramètre ?
4. À quoi sert `Protocol` et comment un objet l'implémente-t-il ?
5. Pourquoi `cast` est-il dangereux et quand est-il acceptable ?

> **À retenir**
> Les types sont un **outil de conception** autant qu'un outil de vérification. Des types précis aux frontières, des structures immuables et des protocoles réduisent les erreurs avant l'exécution ; les tests et la validation runtime restent indispensables pour les valeurs, les invariants et les données externes.
