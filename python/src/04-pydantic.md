# Module 4 — Pydantic v2 aux frontières

> **Objectifs**
>
> - Valider, normaliser et sérialiser des données externes avec Pydantic v2.
> - Utiliser `Field`, `ConfigDict`, `field_validator`, `model_validator`, `Annotated` et les types contraints.
> - Modéliser des unions discriminées, des objets imbriqués et des erreurs de validation exploitables.
> - Configurer les applications avec `pydantic-settings` et protéger les secrets.
> - Réaliser le TP 4 : valider des événements JSON de commande et rapporter précisément les erreurs.

**Durée** : 4 h 30 · **Prérequis** : modules 2 et 3 · **TP associé** : TP 4.

## 4.0 Comprendre les concepts

Une frontière est un endroit où des données **non fiables** entrent dans le programme : requête HTTP, message de file, ligne CSV, fichier JSON, variable d'environnement, réponse d'un service tiers. Ces données ont des types incertains (`dict[str, Any]` après `json.loads`), des champs manquants, des valeurs hors plage, des noms inattendus et parfois des types incohérents (un nombre envoyé comme chaîne). Pydantic transforme ces données en **modèles typés et validés** : il convertit si la coercition est autorisée, rejette sinon, fournit des erreurs structurées et produit un schéma JSON.

Pydantic v2 est une réécriture profonde : le cœur de validation est en Rust, les performances sont nettement meilleures, et les API ont changé. Les habitudes v1 (`parse_obj`, `.dict()`, `@validator`, `class Config`) ne doivent plus être utilisées dans du code neuf. En v2, on utilise `model_validate`, `model_validate_json`, `model_dump`, `model_dump_json`, `@field_validator`, `@model_validator`, `model_config = ConfigDict(...)`, `TypeAdapter`, `Annotated` et les types `pydantic` dédiés. Vérifiez la documentation de votre version : les détails de coercition et les options de sérialisation évoluent.

Pydantic ne remplace pas les dataclasses ni le typage statique : il **complète** le typage à l'exécution pour les données externes. Un modèle Pydantic est mutable par défaut (sauf `frozen=True`) et orienté parsing/sérialisation ; une dataclass gelée est légère et orientée domaine. Le flux recommandé est : `JSON -> Pydantic (valider/normaliser) -> dataclass/objet domaine (traiter) -> Pydantic (schéma de réponse) ou sérialisation explicite`. Dans les petits projets, on peut garder Pydantic jusqu'au bout, mais documentez la convention.

## 4.1 Modèles, champs et configuration

```python
from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Sku = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=32)]


class LineItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sku: Sku
    quantity: int = Field(gt=0, le=100)
    unit_price_cents: int = Field(ge=0)

    @property
    def total_cents(self) -> int:
        return self.quantity * self.unit_price_cents


class Order(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    event_id: str = Field(min_length=1)
    order_id: str = Field(min_length=1)
    currency: Literal["EUR", "USD"]
    items: list[LineItem] = Field(min_length=1)
    status: Literal["created", "paid", "cancelled"] = "created"
    total_cents: int = Field(ge=0)
```

`ConfigDict` remplace la classe `Config` de v1. Options utiles : `extra="forbid"` pour refuser les champs inconnus (souvent souhaitable pour un contrat d'API), `extra="ignore"` pour tolérer des champs supplémentaires (utile pour un flux évolutif), `str_strip_whitespace=True`, `strict=True` pour désactiver la coercition implicite, `frozen=True` pour rendre l'instance immuable, `from_attributes=True` pour construire depuis un objet (ORM, dataclass), `populate_by_name=True` pour accepter noms de champs et alias, `validate_assignment=True` pour valider aussi les mutations.

`Field` porte les contraintes et les métadonnées : `gt`, `ge`, `lt`, `le`, `min_length`, `max_length`, `pattern`, `description`, `examples`, `alias`, `validation_alias`, `serialization_alias`, `exclude=True`. Les contraintes peuvent aussi s'exprimer avec `Annotated` et des types comme `StringConstraints`, `conint`, `condecimal` ou `Field` dans un alias de type ; `Annotated` est souvent plus réutilisable et plus lisible pour un type métier partagé. Pour les types spéciaux, Pydantic fournit `EmailStr`, `AnyUrl`, `IPvAnyAddress`, `SecretStr`, `HttpUrl`, `PaymentCardNumber`, etc. ; certains exigent des dépendances optionnelles (`EmailStr` nécessite `email-validator`), donc vérifiez vos dépendances et vos besoins de réseau.

La **coercition** est le point à connaître : par défaut, Pydantic convertit certaines valeurs (`"12"` vers `12`, `"2026-12-24"` vers `datetime`, `"true"` vers `True` selon le mode). C'est pratique pour les formulaires et les CSV, mais dangereux pour un contrat strict où `1` et `"1"` ont des sens différents. Utilisez `strict=True` sur les modèles critiques ou des validateurs explicites pour refuser les conversions non voulues. En mode JSON, les dates ISO sont acceptées ; en mode Python strict, elles peuvent être refusées. Testez les deux chemins (`model_validate` et `model_validate_json`).

### 4.1.1 Coercition : ce que le mode laxiste accepte silencieusement

Le tableau ci-dessous résume les conversions les plus fréquentes entre `model_validate` laxiste et strict ; vérifiez-les sur votre version de Pydantic. Un formulaire ou un import CSV peut vouloir la coercition ; un contrat d'API ou un événement financier gagne à être strict pour éviter qu'un booléen devienne un entier ou qu'une chaîne numérique masque un bug de schéma.

| Type déclaré | Valeur entrante | Mode Python laxiste | Mode Python strict |
|---|---|---|---|
| `int` | `"2"` | `2` | erreur `int_type` |
| `int` | `2.0` / `2.5` | `2` / erreur `int_from_float` | erreur `int_type` |
| `int` | `True` | `1` | erreur `int_type` |
| `bool` | `"true"` | `True` | erreur `bool_type` |
| `str` | `2` | erreur `string_type` | erreur `string_type` |
| `date` | `"2026-12-24"` | `date(2026, 12, 24)` | erreur `date_type` |

Deux subtilités expliquent l'essentiel. `bool` étant une sous-classe de `int`, `True` alimente un champ `int` en mode laxiste (`1`), alors que le mode strict refuse. Et comme JSON n'a pas de type date natif, une chaîne ISO est parsée en `date` même avec `strict=True` dans `model_validate_json`, alors que `model_validate` strict la refuse : testez les deux chemins. Le script suivant illustre la conversion laxiste et l'erreur structurée du mode strict.

```python
from pydantic import BaseModel, ConfigDict, Field, ValidationError


class Lax(BaseModel):
    quantity: int = Field(gt=0)
    flag: bool = False


class Strict(BaseModel):
    model_config = ConfigDict(strict=True)
    quantity: int = Field(gt=0)


lax = Lax.model_validate({"quantity": "2", "flag": "true"})
print(f"lax={lax.model_dump()}")
try:
    Strict.model_validate({"quantity": "2"})
except ValidationError as exc:
    error = exc.errors()[0]
    print(f"strict_type={error['type']} loc={error['loc']} input={error['input']!r}")
```

## 4.2 Validateurs, unions discriminées et typage avancé

Les **validateurs de champ** s'exécutent sur un champ ; `mode="before"` reçoit la valeur brute, `mode="after"` la valeur déjà validée. Les **validateurs de modèle** s'exécutent après validation de tous les champs et peuvent vérifier des invariants croisés (`mode="after"`) ou prétraiter l'ensemble (`mode="before"`). Les validateurs doivent être des `classmethod` (sauf cas particuliers) et lever `ValueError` ou `PydanticCustomError` ; Pydantic transforme l'erreur en `ValidationError` avec un emplacement (`loc`) et un message.

```python
from __future__ import annotations

from typing import Annotated, Literal, Union
from pydantic import BaseModel, Field, TypeAdapter, field_validator, model_validator


class Payment(BaseModel):
    kind: Literal["payment"]
    amount_cents: int = Field(gt=0)
    currency: str

    @field_validator("currency", mode="before")
    @classmethod
    def normalize_currency(cls, value: object) -> object:
        return value.upper() if isinstance(value, str) else value

    @field_validator("currency")
    @classmethod
    def known_currency(cls, value: str) -> str:
        if value not in {"EUR", "USD"}:
            raise ValueError("devise non supportee")
        return value


class Refund(BaseModel):
    kind: Literal["refund"]
    payment_id: str
    amount_cents: int = Field(gt=0)
    reason: str | None = None


class OrderEnvelope(BaseModel):
    order_id: str
    events: list[Annotated[Union[Payment, Refund], Field(discriminator="kind")]]

    @model_validator(mode="after")
    def check_refunds(self) -> OrderEnvelope:
        paid = sum(e.amount_cents for e in self.events if isinstance(e, Payment))
        refunded = sum(e.amount_cents for e in self.events if isinstance(e, Refund))
        if refunded > paid:
            raise ValueError("remboursement superieur aux paiements")
        return self


adapter = TypeAdapter(Annotated[Union[Payment, Refund], Field(discriminator="kind")])
event = adapter.validate_python({"kind": "payment", "amount_cents": 1290, "currency": "eur"})
assert isinstance(event, Payment)
print(f"event={type(event).__name__} currency={event.currency} amount={event.amount_cents}")
```

Les **unions discriminées** sont indispensables dès qu'un champ `kind`/`type` existe : elles évitent des messages d'erreur confus et accélèrent la validation. Déclarez le champ discriminant comme `Literal` dans chaque variante. Pour les données hétérogènes sans discriminant naturel, utilisez `TypeAdapter` et testez les cas ambigus ; Pydantic essaie les variantes dans l'ordre et signale les erreurs. `RootModel` sert quand le modèle est une liste ou un scalaire à la racine (`RootModel[list[Item]]`) ; `TypeAdapter` est plus léger pour valider un type sans créer de classe.

Les validateurs ne doivent pas contenir d'appels réseau, d'accès base ou d'effets de bord lents : ils font partie de la validation, doivent être déterministes et rapides. Pour une contrainte qui dépend d'une ressource externe (devise autorisée dans une base, stock disponible), validez la forme dans Pydantic puis faites la vérification métier dans un service, avec une erreur adaptée. Cela garde les modèles testables et réutilisables.

### 4.2.1 Ordre d'exécution des validateurs et lecture des erreurs composées

Pour un champ, Pydantic applique les validateurs `mode="before"` dans l'ordre de déclaration (valeur brute, normalisation), puis le type et les contraintes, puis les validateurs `mode="after"` (valeur convertie). Un `model_validator(mode="before")` reçoit le dictionnaire brut et peut ajouter ou renommer des clés ; un `mode="after"` ne s'exécute que si tous les champs ont réussi. En cas d'échec d'un champ, les validateurs `after` sont sautés : ne placez pas de normalisation indispensable dans un `after` si un champ peut être invalide. Un validateur ne doit pas modifier l'objet reçu en place, car l'appelant peut le partager et l'ordre des appels devient significatif.

Les erreurs de `ValidationError` forment une liste d'entrées `type`, `loc`, `msg`, `input` et parfois `ctx`. Pour une liste imbriquée, `loc` vaut par exemple `("items", 0, "quantity")` ; pour une union discriminée, il pointe la variante et le champ fautif. Pilotez la logique avec `type` et `loc`, jamais avec `msg` qui change selon la version. Le script suivant trace l'ordre des validateurs et montre que l'échec d'un champ saute le validateur de modèle.

```python
from pydantic import BaseModel, Field, ValidationError, field_validator, model_validator

trace: list[str] = []


class Line(BaseModel):
    sku: str
    quantity: int = Field(gt=0)

    @field_validator("sku", mode="before")
    @classmethod
    def strip_sku(cls, value: object) -> object:
        trace.append("before:sku")
        return value.strip() if isinstance(value, str) else value

    @field_validator("sku", mode="after")
    @classmethod
    def check_sku(cls, value: str) -> str:
        trace.append("after:sku")
        if not value:
            raise ValueError("sku vide")
        return value

    @model_validator(mode="after")
    def check_quantity(self) -> "Line":
        trace.append("model:after")
        return self


line = Line.model_validate({"sku": " SKU-A ", "quantity": 2})
print(f"sku={line.sku!r} ordre={trace}")
try:
    Line.model_validate({"sku": "  ", "quantity": 2})
except ValidationError as exc:
    first = exc.errors()[0]
    print(f"erreur_loc={first['loc']} type={first['type']}")
```

Un validateur doit lever `ValueError` ou `PydanticCustomError` : une `TypeError` ou exception inattendue peut remonter et masquer l'erreur de champ. Pour un invariant croisé (total, cohérence de dates), vérifiez qu'il intervient après toutes les normalisations, sinon le résultat dépend de l'ordre des validateurs.

## 4.3 Erreurs, sérialisation, schéma et configuration

`ValidationError` expose `errors()` : une liste de dictionnaires avec `type`, `loc`, `msg`, `input`, `ctx` (selon le cas). Pour une API, convertissez ces erreurs en réponse structurée (code, champ, message) sans exposer de détails internes ou de valeurs sensibles. Ne loguez pas l'entrée complète en cas d'erreur si elle peut contenir des données personnelles ; loggez le type d'erreur, l'emplacement et un identifiant de corrélation. Pour un fichier de données, produisez un rapport par ligne avec les numéros de ligne et poursuivez le traitement si le métier l'exige.

```python
from pydantic import BaseModel, Field, ValidationError


class RefundRequest(BaseModel):
    payment_id: str
    amount_cents: int = Field(gt=0)


try:
    RefundRequest.model_validate({"payment_id": "p-1", "amount_cents": -5, "extra": "x"})
except ValidationError as exc:
    for error in exc.errors():
        print(error["loc"], error["type"], error["msg"])
```

La sérialisation : `model_dump()` renvoie un `dict` Python, `model_dump_json()` une chaîne JSON. Les options `exclude`, `exclude_none`, `exclude_unset`, `by_alias`, `mode="json"` contrôlent le résultat ; `model_dump(mode="json")` convertit les dates, `Decimal` et autres types en valeurs JSON. Pour une API, définissez un modèle de réponse distinct du modèle d'entrée : ne renvoyez pas les champs internes, les secrets ou les champs non demandés. Les alias permettent de mapper un contrat externe (`orderId`) vers un nom Python (`order_id`) sans polluer le domaine ; utilisez `Field(alias="orderId")` et `populate_by_name=True` si vous voulez accepter les deux.

`model_json_schema()` génère un JSON Schema, utile pour documenter une API, générer un client ou valider un contrat dans une autre langue. Vérifiez que les contraintes et descriptions sont présentes, et versionnez le schéma si des consommateurs en dépendent. Pour les champs calculés, `@computed_field` les inclut dans la sérialisation et le schéma ; ils ne sont pas acceptés en entrée : ne les utilisez pas pour recevoir une valeur du client.

Pour la **configuration**, `pydantic-settings` étend Pydantic avec `BaseSettings` et `SettingsConfigDict` : variables d'environnement, fichier `.env`, préfixe, secrets (`SecretStr`), validation au démarrage. Une configuration invalide doit faire échouer le démarrage avec un message clair, pas provoquer une erreur obscure au milieu d'une requête. Ne loggez jamais les valeurs de `SecretStr` directement ; affichez `**********` et contrôlez les traces.

```python
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="APP_", env_file=".env", extra="ignore")

    database_url: str
    api_token: SecretStr
    max_batch_size: int = 500
```

### 4.3.1 Copies, mutations et champs fournis : les portes dérobées de la validation

Pydantic valide lors de la construction (`model_validate`, `model_validate_json`) et lors de l'affectation d'attribut seulement si `validate_assignment=True`. Deux méthodes échappent volontairement à cette règle : `model_copy(update={...})` fait une copie superficielle et remplace les champs sans revalider les valeurs, et `model_construct(...)` construit une instance sans validation ni coercition. Elles sont utiles pour cloner un objet avec un champ déjà validé ou reconstruire un modèle depuis une base de confiance, mais elles ne doivent jamais traiter une entrée externe. Utilisez plutôt `Model.model_validate({**model.model_dump(), "champ": nouvelle_valeur})` lorsque la mise à jour vient de l'extérieur, ou un modèle `frozen=True` pour rendre l'état immuable. Autre piège : `model_copy` ne copie pas profondément les listes et dictionnaires imbriqués ; modifier `copie.items.append(...)` peut changer l'original. Pour un objet partagé entre tâches ou threads, copiez explicitement avec `copy.deepcopy` ou rendez les collections immuables.

`model_fields_set` indique quels champs ont été réellement fournis à la validation, par opposition aux valeurs prises par défaut. C'est la base de `model_dump(exclude_unset=True)` pour un PATCH : envoyer `{"note": null}` doit distinguer « remettre à null » de « ne pas toucher au champ », ce que `model_dump(exclude_none=True)` ne fait pas. Attention : un champ avec une valeur par défaut et `validate_default=True` est validé même s'il n'est pas fourni, et un `default_factory` produit une nouvelle valeur par instance (Pydantic copie aussi les valeurs par défaut mutables, contrairement au piège dataclass).

```python
from pydantic import BaseModel, ConfigDict, Field, ValidationError


class Account(BaseModel):
    owner: str
    balance: int = Field(default=0, ge=0)


account = Account.model_validate({"owner": "alice"})
print(f"fournis={sorted(account.model_fields_set)}")
print(f"partiel={account.model_dump(exclude_unset=True)}")

copied = account.model_copy(update={"balance": -5})
print(f"copie_sans_validation={copied.balance}")

class Guarded(BaseModel):
    model_config = ConfigDict(validate_assignment=True)
    balance: int = Field(ge=0)


guarded = Guarded(balance=10)
try:
    guarded.balance = -1
except ValidationError as exc:
    print(f"affectation_refusee={exc.errors()[0]['type']}")
print(f"construct_sans_validation={Account.model_construct(owner='bob', balance=-99).balance}")
```

### 4.3.2 Secrets, erreurs et sérialisation : ce qui fuit dans les logs

`SecretStr` masque la valeur dans `repr`, `str` et la sérialisation JSON par défaut, mais ce n'est pas un coffre-fort : l'objet contient le secret en clair et `get_secret_value()` le rend à qui l'appelle. Ne le mettez pas dans un `model_dump()` destiné à un log sans contrôle, ne l'interpolez pas dans une f-string, et ne l'ajoutez pas à une réponse d'API. Deux fuites moins évidentes existent : `ValidationError.errors()` inclut dans `input` la valeur reçue, potentiellement un mot de passe ou un jeton en cas d'échec de validation ; et `model_dump(mode="json")` masque les champs `SecretStr`, mais un sérialiseur personnalisé ou un `dict()` récursif peut l'exposer. Avant de journaliser ou de renvoyer une erreur, extrayez uniquement `type`, `loc` et un message générique, sans `input` ni `ctx` brut.

Séparez les modèles d'entrée et de sortie : un modèle d'entrée peut contenir un `password` ou un jeton, un modèle de réponse ne déclare que les champs publics (`id`, `status`, `created_at`). N'utilisez pas `exclude={"password"}` comme unique défense dispersée dans chaque route : un champ ajouté plus tard risque d'être exposé par défaut. `Field(exclude=True)` et `ConfigDict(extra="forbid")` limitent la surface, mais le contrat de réponse reste la garantie principale. Pour les erreurs d'API, `exc.error_count()` et la liste `loc`/`type` suffisent à guider le client sans révéler le contenu.

```python
from pydantic import BaseModel, Field, SecretStr, ValidationError


class Credentials(BaseModel):
    username: str
    password: SecretStr = Field(min_length=8)


creds = Credentials(username="alice", password="s3cr3t-value")
print(f"str={creds.password} json={creds.model_dump_json()}")
print(f"valeur_reelle={creds.password.get_secret_value() == 's3cr3t-value'}")
print(f"schema_password={Credentials.model_json_schema()['properties']['password']['type']}")

try:
    Credentials.model_validate({"username": "alice", "password": "court"})
except ValidationError as exc:
    first = exc.errors()[0]
    print(f"type={first['type']} loc={first['loc']} input_expose={'court' in repr(first)}")
```

Le dernier `print` montre que `input` contient la valeur refusée : c'est acceptable dans un log interne contrôlé avec un identifiant de corrélation, pas dans une réponse HTTP ni dans un système où les logs sont largement accessibles. Pour un message utilisateur, écrivez « mot de passe trop court (minimum 8) » sans recopier la saisie.

## 4.4 TP 4 — Valider des événements JSON

**Objectif** : définir un contrat de commande, normaliser une devise, refuser les champs inconnus, produire des erreurs exploitables et valider une union discriminée.

```python
from __future__ import annotations

from typing import Annotated, Literal, Union

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    TypeAdapter,
    ValidationError,
    field_validator,
    model_validator,
)


class LineItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sku: str = Field(min_length=1, max_length=32)
    quantity: int = Field(gt=0, le=100)
    unit_price_cents: int = Field(ge=0)


class OrderCreated(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    event_id: str = Field(min_length=1)
    order_id: str = Field(min_length=1)
    currency: Literal["EUR", "USD"]
    items: list[LineItem] = Field(min_length=1)

    @field_validator("currency", mode="before")
    @classmethod
    def normalize_currency(cls, value: object) -> object:
        return value.strip().upper() if isinstance(value, str) else value

    @model_validator(mode="after")
    def check_total(self) -> OrderCreated:
        if self.total_cents > 10_000_000:
            raise ValueError("montant de commande trop eleve")
        return self

    @property
    def total_cents(self) -> int:
        return sum(item.quantity * item.unit_price_cents for item in self.items)


class PaymentEvent(BaseModel):
    kind: Literal["payment"]
    order_id: str
    amount_cents: int = Field(gt=0)


class RefundEvent(BaseModel):
    kind: Literal["refund"]
    order_id: str
    amount_cents: int = Field(gt=0)
    reason: str | None = None


Event = Annotated[Union[PaymentEvent, RefundEvent], Field(discriminator="kind")]
adapter = TypeAdapter(Event)

payload = """
{
  "event_id": "evt-1",
  "order_id": "cmd-1042",
  "currency": " eur ",
  "items": [
    {"sku": "SKU-A", "quantity": 2, "unit_price_cents": 1290},
    {"sku": "SKU-B", "quantity": 1, "unit_price_cents": 450}
  ]
}
"""
order = OrderCreated.model_validate_json(payload)
print(f"commande={order.order_id} devise={order.currency} total={order.total_cents}")

bad_payload = """
{
  "event_id": "evt-2",
  "order_id": "cmd-1043",
  "currency": "GBP",
  "items": [{"sku": "SKU-A", "quantity": 0, "unit_price_cents": 100, "extra": true}]
}
"""
try:
    OrderCreated.model_validate_json(bad_payload)
except ValidationError as exc:
    locs = sorted(".".join(str(part) for part in err["loc"]) for err in exc.errors())
    print(f"erreurs={len(locs)} locs={locs}")

payment = adapter.validate_python({"kind": "payment", "order_id": "cmd-1042", "amount_cents": 3030})
refund = adapter.validate_python({"kind": "refund", "order_id": "cmd-1042", "amount_cents": 500})
print(f"evenements={type(payment).__name__},{type(refund).__name__}")
print(f"json_schema_champs={len(OrderCreated.model_json_schema()['properties'])}")
```

**Travail demandé** :

1. Pourquoi `currency: " eur "` devient-il `"EUR"` ? À quel moment le validateur intervient-il par rapport à la validation `Literal` ?
2. Ajoutez une contrainte `pattern` sur `sku` et un champ optionnel `coupon` avec une longueur maximale. Vérifiez le JSON Schema généré.
3. Modifiez `OrderCreated` pour accepter un alias externe `orderId` et produire `order_id` en sortie. Quelles options de `ConfigDict` sont nécessaires ?
4. Ajoutez une variante `CancelledEvent` à l'union discriminée avec un champ `reason` obligatoire. Testez un événement de `kind` inconnu : que contient l'erreur ?
5. Écrivez une fonction `parse_orders(lines: Iterable[str]) -> tuple[list[OrderCreated], list[dict[str, object]]]` qui valide chaque ligne JSON, retourne les modèles valides et un rapport d'erreurs sans s'arrêter à la première ligne invalide.

**Résultat attendu** : `commande=cmd-1042 devise=EUR total=3030`, puis `erreurs=3 locs=...` (les trois erreurs sont la devise `GBP`, la quantité `0` et le champ `extra` interdit), `evenements=PaymentEvent,RefundEvent`, et un nombre de champs du schéma cohérent avec votre modèle. Les emplacements exacts dépendent de l'ordre de validation et de la version de Pydantic ; l'important est de vérifier que chaque erreur pointe le bon champ et que les données valides sont normalisées.

### Dépannage

- **`ValidationError` avec `extra_forbidden`** : un champ inconnu est présent ; soit le contrat doit l'accepter (`extra="ignore"` ou champ explicite), soit le client est fautif.
- **Une date ou un entier est refusé en mode `strict=True`** : Pydantic ne fait plus de coercition ; adaptez le mode de validation (`model_validate_json` vs Python) ou convertissez explicitement.
- **Un validateur `after` ne voit pas les champs modifiés par un autre validateur** : l'ordre d'exécution suit l'ordre de déclaration des champs et des validateurs ; préférez un `model_validator(mode="after")` pour les invariants croisés.
- **`EmailStr` échoue à l'import** : installez `email-validator` ou utilisez une validation `str` avec un validateur explicite.

## 4.5 Quiz

1. Quelles sont les quatre responsabilités d'un modèle Pydantic à la frontière ?
2. Quelle différence entre `field_validator(mode="before")` et `mode="after"` ?
3. Pourquoi une union discriminée est-elle préférable à une union simple ?
4. Pourquoi ne pas mettre un appel HTTP dans un validateur Pydantic ?
5. Quels risques y a-t-il à sérialiser directement le modèle d'entrée dans la réponse d'une API ?

> **À retenir**
> Pydantic v2 est la **porte d'entrée validante** du programme : il transforme des données incertaines en modèles fiables, avec des erreurs localisées et un schéma. Gardez les validateurs purs et rapides, utilisez les unions discriminées, séparez les modèles d'entrée et de sortie, et laissez le domaine aux dataclasses et aux objets métier.
