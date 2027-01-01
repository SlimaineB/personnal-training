# Module 2 : Typage statique et contrats

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Le typage statique ne remplace ni les tests ni la validation à l'exécution : il décrit des contrats que mypy ou pyright vérifient avant l'exécution, pendant que Pydantic ou un parseur vérifient les valeurs réelles aux frontières. Ce chapitre montre comment écrire des annotations utiles, utiliser les types riches sans se raconter d'histoires, et faire progresser un dépôt vers plus de rigueur sans le bloquer.

## 2. L'intuition

> **À retenir** : les annotations décrivent des contrats statiques, pas des contrôles runtime ; `Literal`, `NewType`, `Annotated` et `TypedDict` clarifient le domaine sans valider les entrées ; `Protocol` décrit une interface structurelle ; `Any` se propage et `object` oblige à vérifier ; on progresse par paliers avec des échappatoires locales, datées et justifiées.

## 3. La construction mentale

![Carte du chapitre : Module 2 : Typage statique et contrats](assets/parcours/02-typage-statique.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **3.1 Une annotation est un contrat, pas une validation**
- **3.2 Types riches : Literal, NewType, Annotated, TypedDict**
- **3.3 Génériques, protocoles et surcharges**
- **3.4 Faire progresser le typage sans le saboter**

## 4. Le mécanisme réel

### 3.1 Une annotation est un contrat, pas une validation

Une **annotation** (`x: int`, `-> bool`) est une métadonnée attachée à une variable, un paramètre ou un retour. Python ne l'utilise pas pour refuser `"3"` à l'exécution : `def double(x: int) -> int: return x * 2` accepte `"3"` et renvoie `"33"` si on l'appelle ainsi. Le **vérificateur statique** (mypy, pyright) analyse le code sans l'exécuter et signale les incompatibilités ; l'**inférence** déduit un type à partir de la valeur (`x = 3` donne `int`) ou du flux après un test. Le vérificateur peut se tromper sur du code très dynamique, d'où des échappatoires contrôlées, mais il attrape gratuitement une grande classe d'erreurs : mauvais argument, attribut inexistant, retour `None` oublié.

Un **contrat** complet couvre les types acceptés et retournés, les invariants, les erreurs possibles et les effets de bord. Les annotations n'en couvrent qu'une partie ; les tests, les validateurs et la documentation couvrent le reste. Le but n'est pas de « plaire au vérificateur » en parsemant le code de `cast`, mais de rendre explicites les hypothèses pour que l'éditeur, la CI et le relecteur puissent les contrôler. L'analogie utile est celle du colis : l'étiquette (« fragile », « liquide ») est l'annotation, le contrôleur le long du trajet est le vérificateur, et l'ouverture du colis à la réception est le test ou la validation runtime.

Depuis Python 3.9 et 3.10, on écrit directement `list[int]`, `dict[str, float]`, `tuple[int, str]` et `X | None`. `from __future__ import annotations` transforme les annotations en chaînes évaluées plus tard, ce qui facilite les références circulaires et accélère l'import ; vérifiez toutefois la compatibilité avec les bibliothèques qui introspectent les annotations à l'exécution (Pydantic, FastAPI, attrs). Pour les collections en paramètre, préférez les interfaces de lecture (`Sequence`, `Iterable`, `Mapping`) quand vous ne modifiez pas la valeur : l'appelant peut passer une liste, un tuple ou une vue, et le contrat exprime mieux l'intention qu'un `list` mutable.

Le **rétrécissement** (*narrowing*) intervient quand le vérificateur comprend un test : après `if value is None: return`, la suite sait que `value` n'est plus `None` ; après `isinstance(raw, str)`, `raw` est une chaîne dans la branche vraie. En revanche, `if raw:` ne change pas le type statique d'un `str`, seulement sa vérité à l'exécution, et `if cle in mapping:` ne supprime pas le risque de `KeyError` sur `mapping[cle]` : le type de valeur reste le même et la présence n'est pas prouvée au vérificateur. Le typage ne remplace donc pas la validation de présence et de valeur.

### 3.2 Types riches : Literal, NewType, Annotated, TypedDict

Les types riches portent une intention métier sans coût à l'exécution, mais chacun a une limite précise. **`Literal`** restreint les valeurs possibles (`Literal["pending", "paid", "cancelled"]`) ; le vérificateur refuse une autre chaîne littérale, mais une variable `raw: str` ne devient pas `Status` automatiquement : il faut la valider à l'exécution et retourner une valeur reconnue. **`NewType("OrderId", str)`** crée un type distinct pour le vérificateur sans créer de classe : à l'exécution, `OrderId(x)` renvoie `x` tel quel. Il empêche de passer un nom de client là où un identifiant est attendu, mais n'interdit ni chaîne vide ni format invalide ; mettez la validation dans une fabrique `parse_order_id(raw: str) -> OrderId`. **`Annotated[int, "montant en centimes positif"]`** attache une métadonnée que Pydantic ou un autre outil peut lire ; Python lui-même ne vérifie rien. **`TypedDict`** décrit un dictionnaire à clés fixes ; à l'exécution, c'est un `dict` ordinaire et un dictionnaire incomplet se construit sans erreur. Réservez-le aux dictionnaires internes maîtrisés, pas aux données externes. **`Final`** interdit la réassignation d'un nom, pas la mutation d'un objet contenu.

| Type | Ce qu'il garantit | Ce qu'il ne garantit pas |
|---|---|---|
| `Literal` | Valeurs autorisées à l'écriture | Validation d'une `str` dynamique |
| `NewType` | Distinction statique entre types | Format ou non-vacuité |
| `Annotated` | Métadonnées pour outils | Contrôle par Python seul |
| `TypedDict` | Forme d'un dict interne | Présence réelle des clés |
| `Final` | Pas de réaffectation | Immutabilité de l'objet |

L'erreur de débutant est de croire qu'une annotation `x: int` refuse `"3"` : elle ne le refuse pas, et un `dict[str, Any]` venant de `json.loads` contaminera tout ce qu'il touche. Le remède est toujours le même : aux frontières, annotez `object` ou un type explicite, puis validez avec Pydantic ou une fabrique avant de laisser circuler des types riches. `Any` désactive localement la vérification dans les deux sens et se propage ; `object` est sûr mais oblige à tester avant d'utiliser. Quand vous hésitez, choisissez `object`, puis rétrécissez par `isinstance` ou par un parseur.

### 3.3 Génériques, protocoles et surcharges

Un **générique** factorise du code sur des types en conservant la relation entre entrée et sortie : `def first(items: Sequence[T]) -> T` renvoie le type des éléments, pas `object`. Un **`TypeVar`** déclare ce type variable. Un **`Protocol`** définit un contrat **structurel** : tout objet qui expose les méthodes et attributs annoncés est compatible, sans héritage explicite. C'est le duck typing rendu vérifiable, idéal pour découpler la logique d'un dépôt, d'un client HTTP ou d'un lecteur de fichier, et pour fournir un faux en mémoire dans les tests. Un protocole ne s'instancie pas et ne doit pas contenir de logique métier ; il décrit une interface.

Les protocoles ont une vérification runtime limitée. Décorer un protocole avec `@runtime_checkable` autorise `isinstance`, mais celle-ci ne contrôle que la **présence** de l'attribut, pas la signature : une méthode `close(self, force: bool)` peut satisfaire un `SupportsClose` aux yeux de `isinstance`, alors que l'appel échouera. Utilisez `runtime_checkable` pour un filtrage grossier, jamais comme validation de schéma ; préférez une validation explicite ou une classe abstraite lorsque le contrôle à l'exécution compte.

La **variance** explique pourquoi `list[int]` n'est pas un `list[object]` (une liste mutable peut recevoir un objet incompatible) alors que `Sequence[int]` est compatible avec `Sequence[object]` (lecture seule). En pratique, utilisez des types immuables ou des interfaces de lecture dans les paramètres ; ne marquez `TypeVar(..., covariant=True)` que si vous maîtrisez le contrat. Un paramètre `Callable[[Animal], None]` n'accepte pas une fonction qui suppose un `Dog` précis : les vérificateurs appliquent la contravariance des paramètres pour éviter ce mélange.

**`@overload`** sert quand le type de retour dépend du type d'entrée, par exemple une fonction qui renvoie `None` pour un littéral `False` et un objet pour `True`. Utilisez-le avec parcimonie : cinq surcharges signalent souvent une API à repenser. Pour les unions, préférez un **type discriminé** (un champ `kind: Literal[...]` commun) à des unions ambiguës ; c'est plus lisible pour les humains, pour Pydantic et pour `match`/`case`. **`ParamSpec`** préserve la signature complète dans un décorateur, et **`TypeGuard[T]`** annote une fonction booléenne qui rétrécit le type dans la branche vraie ; à l'exécution, `TypeGuard` disparaît, donc la fonction doit réellement effectuer le contrôle annoncé.

### 3.4 Faire progresser le typage sans le saboter

Configurez mypy dans `[tool.mypy]` (`python_version`, `strict`, `warn_unused_ignores`, `disallow_untyped_defs`) ou pyright dans `[tool.pyright]` / `pyrightconfig.json` (`include`, `exclude`, `pythonVersion`, `typeCheckingMode` parmi `off`, `basic`, `standard`, `strict`). Commencez par `src/` et laissez `tests/` moins strict au début, puis durcissez progressivement. Sur un dépôt legacy, activer `strict = true` partout du jour au lendemain produit des milliers d'erreurs et pousse à ajouter des `# type: ignore` en masse. Procédez par paliers mesurables : un mode standard sur `src/`, un compteur d'erreurs de référence en CI, puis une réduction module par module en commençant par les frontières et le domaine. Des règles par chemin (`[[tool.mypy.overrides]]`, `executionEnvironments` de pyright) permettent de durcir un paquet sans bloquer tout le dépôt.

Une **politique d'échappatoires** claire vaut mieux qu'un silence gêné. `Any` est toléré aux frontières explicites et dans les tests de compatibilité, jamais comme solution de confort. `cast(T, value)` affirme un type au vérificateur sans contrôle runtime : réservez-le aux endroits où une validation a déjà eu lieu, avec un commentaire qui explique l'invariant. `# type: ignore[code]` doit citer le code d'erreur et une raison ; `warn_unused_ignores` supprime les exceptions devenues inutiles. `TYPE_CHECKING` permet d'importer des types uniquement pour le vérificateur et d'éviter un cycle à l'exécution ; il ne masque pas un vrai cycle de logique.

Mesurez la qualité des annotations, pas seulement le nombre d'erreurs : un dépôt dont 40 % des fonctions ne sont pas annotées donne une fausse sensation de sécurité, car les appels à ces fonctions retombent en `Any` implicite. Pour les bibliothèques, publiez le marqueur `py.typed` et évitez `Any` dans les signatures publiques. En CI, exécutez le vérificateur sur tout le dépôt et faites échouer le build sur les nouvelles erreurs ; pour une migration, publiez le compteur de dette et exigez qu'il baisse. Les tests de typage (`assert_type`, `reveal_type`, `pyright --verifytypes`, un plugin pytest) complètent les tests d'exécution, mais le plus utile reste un petit module qui appelle les fonctions avec des cas valides et invalides.

**Pièges** : croire qu'une annotation valide à l'exécution ; utiliser `Any` par confort ; abuser de `cast` pour faire taire l'outil ; laisser `# type: ignore` sans code ni raison ; exclure tout un dossier sans plan de sortie ; oublier que `TypedDict` et `NewType` ne valident rien. Le réflexe sain consiste à écrire des types précis aux frontières, à valider les données réelles avec Pydantic, puis à laisser les types riches circuler à l'intérieur.

## 5. L'application

**Objectifs du chapitre**

- Utiliser les annotations modernes sans les confondre avec une validation à l'exécution.
- Choisir entre types intégrés, `Literal`, `NewType`, `Annotated`, génériques, `Protocol` et `TypedDict`.
- Écrire des contrats lisibles aux frontières et faire progresser un projet vers un typage strict.
- Configurer mypy ou pyright, interpréter les erreurs et limiter les échappatoires (`Any`, `cast`, `# type: ignore`).
- Réaliser le TP 2 : modéliser des commandes avec des types et des protocoles, puis vérifier le contrat à l'exécution.

**Mise en pratique guidée**

- **2.4 TP 2 : Contrats typés et protocoles** — modéliser une commande, un statut et un dépôt avec des types précis, puis vérifier le comportement à l'exécution.

## 6. La vérification

1. Une annotation `x: int` empêche-t-elle de passer une chaîne à l'exécution ?
2. Quelle différence entre `NewType("OrderId", str)` et `Annotated[str, "id"]` ?
3. Pourquoi préférer `Sequence[T]` à `list[T]` dans un paramètre ?
4. À quoi sert `Protocol` et comment un objet l'implémente-t-il ?
5. Pourquoi `cast` est-il dangereux et quand est-il acceptable ?

> **À retenir**
> Les types sont un **outil de conception** autant qu'un outil de vérification. Des types précis aux frontières, des structures immuables et des protocoles réduisent les erreurs avant l'exécution ; les tests et la validation runtime restent indispensables pour les valeurs, les invariants et les données externes.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Utiliser les annotations modernes sans les confondre avec une validation à l'exécution.
> - Choisir entre types intégrés, `Literal`, `NewType`, `Annotated`, génériques, `Protocol` et `TypedDict`.
> - Écrire des contrats lisibles aux frontières et faire progresser un projet vers un typage strict.
> - Configurer mypy ou pyright, interpréter les erreurs et limiter les échappatoires (`Any`, `cast`, `# type: ignore`).
> - Réaliser le TP 2 : modéliser des commandes avec des types et des protocoles, puis vérifier le contrat à l'exécution.

**Durée** : 4 h · **Prérequis** : module 1, classes et fonctions Python · **TP associé** : TP 2.

## 2.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : module 1 complété ; savoir définir une classe, une fonction avec paramètres nommés et valeurs par défaut, importer un module, et lire une trace d'exécution (`TypeError`, `AttributeError`, `KeyError`). Vous devez aussi avoir déjà écrit un test simple ou au moins une vérification `assert` ; le module ne suppose pas que vous maîtrisez mypy ou pyright.

Le vocabulaire minimal à distinguer :

- **Annotation** : écriture `x: int` ou `-> bool` attachée à une variable, un paramètre ou un retour. C'est une métadonnée décrivant l'intention ; Python ne l'utilise pas pour refuser une valeur à l'exécution.
- **Vérificateur statique** : outil (mypy, pyright) qui analyse le code sans l'exécuter et signale les incompatibilités de types. Il peut se tromper sur du code dynamique, d'où les échappatoires contrôlées.
- **Inférence** : déduction automatique d'un type à partir de la valeur ou du flux (`x = 3` → `int`). Le vérificateur infère aussi après un test (`if x is not None`).
- **Rétrécissement** (*narrowing*) : dans une branche, un type union devient plus précis après un test compris par l'outil (`isinstance`, `is not None`, `== "paid"` avec un littéral).
- **Générique / `TypeVar`** : code paramétré par un type, qui préserve la relation entre entrée et sortie (`first(list[int]) -> int`).
- **Protocole** : contrat structurel ; un objet est compatible s'il expose les méthodes attendues, sans hériter d'une classe commune. C'est le « duck typing » rendu vérifiable.
- **Type riche / type fantôme** : type qui porte une intention métier (`OrderId`, `Status`) sans coût runtime. `NewType` est statique ; `Annotated` ajoute des métadonnées ; `Literal` limite les valeurs ; `TypedDict` décrit un dictionnaire à clés fixes.
- **`Any` / `object`** : `Any` désactive la vérification et se propage ; `object` est sûr mais oblige à tester avant d'utiliser. **`cast` / `# type: ignore`** sont des affirmations au vérificateur, pas des contrôles.

**Analogie** : l'annotation est l'étiquette sur un colis (« fragile », « liquide »), le vérificateur est le contrôleur qui compare les étiquettes le long du trajet, et le test runtime est l'ouverture du colis pour vérifier qu'il contient vraiment ce qui est annoncé. Une étiquette juste ne remplace ni un emballage correct ni un contrôle à la réception.

```text
source Python ──▶ mypy / pyright ──▶ erreurs de types avant exécution
      │
      └──▶ exécution réelle : types concrets, valeurs, invariants
JSON / env / API ──▶ données non fiables (Any ou object)
                         │ validation runtime (Pydantic ou parseur)
                         ▼
                  types riches internes (OrderId, Status, Order)
```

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

**Lecture pas à pas du premier bloc.** Lisez chaque ligne en vous demandant « quel contrat est déclaré ? » :

1. `OrderId = NewType("OrderId", str)` : crée un type distinct pour le vérificateur, mais à l'exécution `OrderId("x")` est juste `"x"`. Il empêche par exemple de passer un nom de client à la place d'un identifiant, pas de passer un identifiant vide.
2. `Cents = Annotated[int, "montant en centimes, positif"]` : le type sous-jacent reste `int`. La chaîne est une métadonnée ; elle n'est pas vérifiée par Python. Un outil comme Pydantic peut la lire, ou un commentaire/contrainte externe peut s'y appuyer.
3. `Status = Literal["pending", "paid", "cancelled"]` : seules ces trois valeurs sont permises au niveau du type. Attention : une variable `raw: str` ne devient pas `Status` automatiquement ; il faut la valider puis retourner une valeur reconnue.
4. `MAX_ITEMS: Final = 100` : `Final` exprime l'absence de réassignation, pas l'absence de mutation d'un objet. Pour une constante vraie, utilisez un type immuable et ne l'exposez pas comme état modifiable.
5. `class OrderRow(TypedDict)` : décrit la forme d'un `dict` destiné au code interne. Ce n'est pas une classe instanciable avec validation ; un dictionnaire incomplet peut exister à l'exécution.
6. `def parse_status(raw: str) -> Status:` : le retour annoncé est plus précis que le paramètre. Le `raise` couvre le cas non valide, ce qui rend le contrat total aux yeux de l'appelant. Le `# type: ignore[return-value]` n'est acceptable que si le vérificateur ne sait pas utiliser le test d'appartenance pour rétrécir ; si vous pouvez écrire une série de `if raw == "pending": return "pending"`, préférez-le, car le code n'a alors besoin d'aucune échappatoire.

### 2.1.1 Ce que le vérificateur déduit vraiment, et ce qui échappe aux annotations

Le vérificateur propage les types à partir des annotations et des opérations qu'il comprend. Le **rétrécissement** (*narrowing*) intervient après `if value is not None:`, `if isinstance(raw, str):` ou un `match` sur un littéral : dans la branche vraie le type est restreint, dans la branche fausse il sort de l'union. Un test sur le contenu (`if raw:`) ne change pas le type statique d'un `str`, seulement sa vérité à l'exécution. Un `dict[str, int]` reste typé `int` à l'accès même après `if key in mapping:` : `mapping[key]` peut toujours lever `KeyError`, et `mapping.get(key)` renvoie `int | None`. Le typage ne remplace donc jamais la validation de présence et de valeur.

Une valeur `Any` désactive localement la vérification dans les deux sens : elle est compatible avec tous les types à l'entrée comme à la sortie. Une fonction qui retourne `Any` (par exemple après `json.loads`) contamine toutes les variables qu'elle alimente ; les erreurs réapparaissent alors à l'exécution, loin de la frontière. À l'inverse, `object` est le type le plus large mais sûr : on ne peut presque rien faire dessus sans `isinstance` ou un protocole, ce qui force le rétrécissement. Quand vous hésitez entre `Any` et `object` pour une entrée inconnue, choisissez `object` puis validez explicitement ; vous transformerez une erreur silencieuse en erreur localisée. Pour inspecter ce que le vérificateur croit savoir, mypy et pyright reconnaissent `reveal_type(x)` (qui n'est pas exécutable tel quel) et `typing_extensions.assert_type` sert d'assertion statique dans les tests de typage.

Les annotations restent des métadonnées à l'exécution : sans `from __future__ import annotations`, elles sont évaluées à la définition ; avec l'import futur, elles deviennent des chaînes et `typing.get_type_hints` résout les noms à la demande. C'est ce mécanisme qui permet les références circulaires et que Pydantic utilise pour reconstruire les types lors de la validation. Le script ci-dessous montre les deux visages : des annotations résolues par `get_type_hints`, et une fonction annotée `int` qui accepte pourtant une chaîne au runtime.

```python
from __future__ import annotations

from typing import Literal, get_type_hints

Status = Literal["pending", "paid"]


def double(x: int) -> int:
    return x * 2


def parse_status(raw: str) -> Status:
    if raw in ("pending", "paid"):
        return raw  # type: ignore[return-value]
    raise ValueError(f"statut inconnu: {raw!r}")


print(f"annotations_brutes={double.__annotations__}")
print(f"annotations_resolues={get_type_hints(double)}")
print(f"sans_controle_runtime={double('3')!r}")
print(f"statut={parse_status('paid')}")
```

### 2.1.2 NewType et TypedDict : des contrats statiques sans validation runtime

Deux types riches donnent une fausse impression de sécurité s'ils sont mal compris. `NewType("OrderId", str)` ne crée pas une classe ni un validateur : à l'exécution, `OrderId(x)` renvoie `x` tel quel, et `OrderId` est une fonction d'identité avec des métadonnées. Le gain est purement statique : mypy refusera de passer un `str` quelconque là où un `OrderId` est attendu, mais le constructeur n'interdit ni chaîne vide ni format invalide. Placez donc la validation dans une vraie fabrique (`parse_order_id(raw: str) -> OrderId`) qui vérifie le format puis retourne `NewType` ; sinon la garantie s'arrête au premier `cast` ou import non typé.

`TypedDict` n'est pas une classe validante non plus : à l'exécution, une valeur annotée `OrderRow` reste un `dict` ordinaire. Un dictionnaire sans la clé obligatoire se construit sans erreur ; l'oubli se manifeste plus tard par un `KeyError`. Ses métadonnées `__required_keys__` et `__total__` servent surtout aux outils et aux générateurs de schéma. Pour des données venant d'un fichier ou d'une API, validez la présence et le type des clés explicitement, ou passez par Pydantic ; gardez `TypedDict` pour décrire un dictionnaire construit et maîtrisé à l'intérieur du programme.

```python
from typing import NewType, TypedDict

OrderId = NewType("OrderId", str)


class OrderRow(TypedDict):
    id: str
    amount_cents: int


raw = "o-1"
order_id = OrderId(raw)
incomplete: OrderRow = {"id": "o-1"}  # le vérificateur signale la clé manquante
print(f"identite_runtime={order_id is raw} type={type(order_id).__name__}")
print(f"cles_obligatoires={sorted(OrderRow.__required_keys__)}")
print(f"cle_absente_runtime={'amount_cents' in incomplete}")
```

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

### 2.2.1 Protocoles : structure statique, vérification runtime incomplète

Un `Protocol` décrit une interface par sa forme : un objet est compatible s'il possède les méthodes et attributs annoncés, avec des signatures compatibles. C'est du **typage structurel** ; l'implémentation n'a pas besoin d'hériter du protocole, ce qui permet d'adapter des classes existantes ou des objets de test sans les modifier. Le vérificateur contrôle les signatures et la variance des paramètres de méthode, mais Python ne le fait pas à l'exécution. Décorer un protocole avec `@runtime_checkable` autorise `isinstance` et `issubclass` (pour les protocoles sans membres de données), mais cette vérification ne contrôle que la **présence** de l'attribut : une méthode `close(self, force: bool)` satisfait un `SupportsClose.close(self)` aux yeux de `isinstance`, même si l'appel échouera ou se comportera mal. N'utilisez donc `runtime_checkable` que pour un filtrage grossier, jamais comme validation de schéma ; pour une vérification runtime complète, préférez une classe abstraite (`ABC`) ou une validation explicite des entrées. Un protocole ne s'instancie pas et ne doit pas contenir de logique ; les méthodes par défaut y sont possibles mais compliquent le contrat, préférez les placer dans une classe de base ou un helpers.

```python
from typing import Protocol, runtime_checkable


@runtime_checkable
class SupportsClose(Protocol):
    def close(self) -> None: ...


class Socket:
    def close(self) -> None:
        print("fermeture socket")


class Broken:
    def close(self, force: bool) -> None:
        print("fermeture forcee", force)


socket, broken = Socket(), Broken()
print(f"socket_compatible={isinstance(socket, SupportsClose)}")
print(f"broken_compatible_runtime={isinstance(broken, SupportsClose)}")
print(f"appel_broken={broken.close(True)}")
```

Le second `isinstance` renvoie `True` alors que la signature diffère : c'est au vérificateur statique de refuser l'affectation, pas à Python à l'exécution. Autre conséquence de la variance des callbacks : un paramètre `Callable[[Dog], None]` n'accepte pas une fonction `Callable[[Animal], None]` selon les règles de contravariance ; les vérificateurs appliquent ces règles pour éviter qu'une fonction supposant un animal précis reçoive un autre animal.

### 2.2.2 ParamSpec et TypeGuard : outils pour les décorateurs et le rétrécissement

Les génériques classiques préservent le type de retour mais pas la **signature** d'une fonction décorée : un décorateur naïf `(Callable[..., R] -> Callable[..., R])` efface les paramètres et empêche le vérificateur de détecter un mauvais argument. `ParamSpec` (Python 3.10+) capture la liste complète des paramètres positionnels et nommés, de sorte que le décorateur renvoyé conserve les noms et types d'origine ; `Concatenate` ajoute des paramètres fixes en tête. `TypeGuard[T]` (3.10+) annote une fonction booléenne qui rétrécit le type dans la branche vraie ; c'est le même mécanisme que `isinstance`, mais sans magie : la fonction doit réellement effectuer le contrôle annoncé, car à l'exécution `TypeGuard` n'existe plus et un `return True` mensonger ferait confiance au vérificateur pour un objet qui n'a pas le bon type. `TypeIs` (Python 3.13) est plus strict que `TypeGuard` car il rétrécit aussi la branche fausse et vérifie la cohérence des deux types.

```python
from typing import Callable, ParamSpec, TypeGuard, TypeVar

P = ParamSpec("P")
R = TypeVar("R")


def traced(fn: Callable[P, R]) -> Callable[P, R]:
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        return fn(*args, **kwargs)

    return wrapper


@traced
def add(a: int, b: int) -> int:
    return a + b


def is_str_list(items: list[object]) -> TypeGuard[list[str]]:
    return all(isinstance(item, str) for item in items)


print(f"signature_conservee={add(2, 3) is add(a=2, b=3)} resultat={add(2, 3)}")
print(f"liste_valide={is_str_list(['a', 'b'])} liste_invalide={is_str_list(['a', 1])}")
```

En pratique, les erreurs de typage les plus coûteuses se concentrent aux entrées : `Any` venant de `json.loads`, de `os.environ` ou d'un stub manquant. Annotez ces frontières avec `object` ou un type explicite, validez avec Pydantic ou une fabrique, puis laissez les types riches circuler. Les outils comme `pyright --strict` détectent aussi les génériques nus, les overrides incompatibles et les attributs covariants ; activez-les d'abord sur les modules de domaine où leur valeur est maximale.

## 2.3 Configurer et faire progresser le typage

Pour pyright, un fichier `pyrightconfig.json` ou la section `[tool.pyright]` définit `include`, `exclude`, `pythonVersion`, `typeCheckingMode` (`off`, `basic`, `standard`, `strict`), `reportMissingTypeStubs`, etc. Pour mypy, `[tool.mypy]` avec `python_version`, `strict = true`, `warn_unused_ignores`, `disallow_untyped_defs`, `plugins` éventuels. Commencez par `src/`, laissez `tests/` moins strict au début, puis augmentez progressivement. En CI, exécutez le vérificateur sur tout le dépôt et faites échouer le build sur les nouvelles erreurs ; pour une migration legacy, utilisez une liste d'exclusions temporaire et un objectif de réduction.

Politique des échappatoires : `Any` est autorisé aux frontières explicites et dans les tests de compatibilité, jamais comme solution de confort. `cast(T, value)` affirme un type au vérificateur sans vérification à l'exécution : à réserver aux endroits où une validation runtime a déjà eu lieu, avec un commentaire. `# type: ignore[...]` doit citer le code d'erreur et une raison ; `warn_unused_ignores` détecte les commentaires devenus inutiles. `TYPE_CHECKING` permet d'importer des types uniquement pour le vérificateur et d'éviter des cycles à l'exécution.

Les tests de typage existent : `pytest --mypy` (plugin), `pyright --verifytypes`, ou des fichiers `typing_extensions.assert_type` / `reveal_type`. Le plus utile reste un petit module de tests qui appelle les fonctions avec des cas valides et invalides et vérifie les erreurs attendues. Le typage statique ne remplace pas les tests d'exécution, mais il réduit fortement la classe d'erreurs « mauvais type » avant même de lancer la suite.

### 2.3.1 Faire progresser un dépôt legacy sans le bloquer

Sur un dépôt existant, activer `strict = true` partout du jour au lendemain produit des milliers d'erreurs et pousse à ajouter des `# type: ignore` en masse. Procédez par paliers mesurables : mode `basic` ou `standard` sur `src/`, nombre d'erreurs de référence publié, puis réduction module par module en commençant par les frontières et le domaine. Des règles progressives par chemin sont possibles : `[[tool.mypy.overrides]]` avec `strict = true` sur une liste de modules, ou `executionEnvironments` avec pyright. En CI, échouer sur les nouvelles erreurs ou comparer au compteur précédent empêche la régression sans grand soir.

Les exceptions doivent être traitées comme des dettes datées : un `cast(T, value)` n'est acceptable qu'après un contrôle runtime ou auprès d'une bibliothèque dont le stub est faux, avec un commentaire qui explique l'invariant ; un `# type: ignore[code]` doit nommer le code et sa raison. Activez `warn_unused_ignores` pour supprimer les exceptions devenues inutiles, et évitez les configurations globales qui excluent tout un dossier sans plan de sortie. Mesurez aussi la qualité des annotations : un dépôt dont 40 % des fonctions sont non annotées donne une fausse sensation de sécurité, car les appels à ces fonctions retombent en `Any` implicite.

> **Erreur de débutant** : croire qu'une annotation `x: int` refuse `"3"` à l'exécution, puis parsemer le code de `Any`, `cast` et `# type: ignore` pour faire taire l'outil. Une annotation est un contrat statique : les données externes (JSON, environnement, HTTP) doivent être validées par un parseur ou Pydantic, et chaque échappatoire doit être locale et justifiée par un commentaire.

> **En production / DevOps** : faites progresser le typage module par module en CI (`mypy` ou `pyright` sur les nouveaux paquets, dette legacy listée), publiez `py.typed` pour vos bibliothèques et évitez `Any` dans les signatures publiques. Les types `NewType` et `Literal` clarifient le domaine sans coût runtime, mais ne remplacent jamais la validation aux frontières.

> **À savoir expliquer** : la différence entre `Literal`, `NewType`, `Annotated`, `TypedDict` et `Protocol`, pourquoi `Any` est contagieux alors qu'`object` oblige à vérifier, et pourquoi le rétrécissement (`isinstance`, `is not None`) ne fonctionne que sur les tests compris par le vérificateur.

## 2.4 TP 2 : Contrats typés et protocoles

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

**Lecture pas à pas du TP et ce qu'il faut observer** :

- **Types et modèle** : `OrderId`, `Status` et `Order` séparent l'identité, l'énumération de statuts et l'invariant métier (`amount_cents > 0`) dans `__post_init__`. Remarquez que `Order` est gelé : une modification passe par `replace`, ce que le TP 3 approfondit.
- **Dépôt générique** : `Repository(Protocol[T])` dit seulement « il existe `save` et `get` ». `MemoryRepository(Generic[T])` ne l'hérite pas ; il est compatible par sa forme. `repo: Repository[Order] = MemoryRepository[Order]()` est donc accepté, et vous pouvez plus tard injecter un dépôt fichier ou un double de test.
- **Parsing défensif** : `parse_order(raw: dict[str, object])` traite l'entrée comme non fiable. Chaque champ est testé avant conversion ; le test `isinstance(raw_amount, bool)` évite le piège où `bool` est une sous-classe d'`int`. `parse_status` retourne un `Literal` seulement après avoir vérifié la valeur. Sans ces contrôles, `Order` pourrait recevoir un mauvais type ou un montant booléen.
- **Agrégation** : `total_by_status` initialise les trois clés pour que le résultat soit stable même si un statut n'apparaît pas. `dict[Status, int]` permet au vérificateur de contrôler les clés.
- **Exécution** : les trois commandes valides sont stockées puis relues via `get` (retour `Order | None`, d'où le filtre). La commande à `0` déclenche `ValueError` dans `Order.__post_init__`, et le message montre que le typeur ne vérifie pas que `amount_cents > 0` : seul le contrôle runtime le fait.
- **Ce que le typeur aurait refusé** : passer une `str` là où `OrderId` est attendu, oublier de traiter `None` après `get`, ou affecter `"unknown"` à une variable `Status` dans une branche non validée. Essayez volontairement ces variantes après avoir obtenu le résultat attendu, puis lisez le diagnostic.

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
<!-- DETAIL:FIN -->
