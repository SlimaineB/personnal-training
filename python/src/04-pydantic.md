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
