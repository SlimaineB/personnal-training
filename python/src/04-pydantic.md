# Module 4 : Pydantic v2 aux frontières

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pydantic v2 est le guichet de douane du projet : il reçoit des données non fiables (JSON, CSV, variables d'environnement), vérifie types et contraintes, normalise ce qui doit l'être, puis refuse ou remet un objet validé. Le cœur de validation est écrit en Rust et les API ont changé par rapport à la v1 (`model_validate`, `model_dump`, `field_validator`, `ConfigDict`). Ce chapitre condense le module 4 : modèles, coercition, validateurs, erreurs exploitables, secrets et configuration.

## 2. L'intuition

> **À retenir** : Pydantic valide et normalise les données non maîtrisées à la frontière ; `extra="forbid"` et le mode strict évitent les pertes silencieuses et les conversions douteuses ; les validateurs `before`/`after` et les unions discriminées produisent des erreurs localisées ; pilotez sur `type` et `loc`, jamais sur `msg` ni sur `input` ; séparez modèles d'entrée et de réponse ; `SecretStr` masque l'affichage mais ne protège pas un secret divulgué ; la configuration se charge et se valide au démarrage.

## 3. La construction mentale

![Carte du chapitre : Module 4 : Pydantic v2 aux frontières](assets/parcours/04-pydantic.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **5.1 Modèles, champs et configuration**
- **5.2 Coercition, validateurs et unions discriminées**
- **5.3 Erreurs exploitables, sérialisation et secrets**

## 4. Le mécanisme réel

### 5.1 Modèles, champs et configuration

Un **modèle** Pydantic est une classe héritant de `BaseModel` qui déclare des champs annotés et des contraintes. `model_validate(data)` construit une instance depuis un dictionnaire ou un objet, `model_validate_json(text)` depuis une chaîne JSON ; en cas d'échec, une **`ValidationError`** est levée. Une **frontière de confiance** est le point où la donnée entre (HTTP, fichier, ligne CSV, message, environnement) : le type annoncé n'est une garantie qu'après validation. Le **schéma JSON** généré par `model_json_schema()` documente le contrat pour une API ou un client, mais ne remplace pas la validation runtime.

`Field` porte les contraintes et métadonnées : `gt`, `ge`, `lt`, `le`, `min_length`, `max_length`, `pattern`, `description`, `alias`, `exclude`. Les contraintes peuvent aussi s'exprimer avec `Annotated` et des types réutilisables : `Sku = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=32)]`. Cette forme est pratique pour un type métier partagé et documente le nettoyage avant contrôle de longueur. `ConfigDict` remplace la classe `Config` de v1 : `extra="forbid"` refuse les champs inconnus, `extra="ignore"` les tolère (utile pour un flux évolutif, dangereux pour un contrat strict), `str_strip_whitespace=True` nettoie les chaînes, `strict=True` désactive la coercition, `frozen=True` rend l'instance immuable, `from_attributes=True` permet de construire depuis un objet, `validate_assignment=True` valide aussi les mutations et `populate_by_name=True` accepte noms et alias.

Un modèle imbriqué se valide en profondeur : une erreur dans `items[0].quantity` est localisée par `loc = ("items", 0, "quantity")`. Attention : `extra="forbid"` sur le parent ne rend pas les enfants stricts automatiquement ; déclarez-le aussi sur le modèle enfant. Une `@property` de calcul dérivé n'est pas sérialisée par défaut ; utilisez `@computed_field` pour l'inclure au schéma et au dump, en gardant à l'esprit qu'un champ calculé n'est pas accepté en entrée. Pour un champ qui n'est qu'une vue dérivée, la propriété simple est souvent suffisante.

Les **alias** permettent de mapper un contrat externe (`orderId`) vers un nom Python (`order_id`) sans polluer le domaine ; `validation_alias` et `serialization_alias` séparent les deux sens si nécessaire. Pour les types spéciaux, Pydantic fournit `EmailStr`, `AnyUrl`, `IPvAnyAddress`, `SecretStr`, `HttpUrl`, `PaymentCardNumber`, etc. ; certains exigent des dépendances optionnelles comme `email-validator`, donc vérifiez votre environnement et évitez les validations qui feraient des appels réseau.

### 5.2 Coercition, validateurs et unions discriminées

La **coercition** est la conversion automatique d'une valeur vers le type attendu. En mode laxiste Python, `"2"` devient `2`, `2.5` vers `int` échoue (`int_from_float`), `True` alimente un `int` avec `1` (car `bool` est une sous-classe de `int`), et `"true"` devient `True`. En mode strict, `"2"` vers `int`, `2.0` vers `int`, `True` vers `int` et `"true"` vers `bool` sont refusés. En JSON, `"2026-12-24"` est accepté pour une `date` même en strict, car JSON n'a pas de type date natif ; en mode Python strict, la même chaîne est refusée. Testez donc les deux chemins `model_validate` et `model_validate_json` avant de choisir.

| Type déclaré | Entrée | Laxiste Python | Strict Python |
|---|---|---|---|
| `int` | `"2"` | `2` | erreur `int_type` |
| `int` | `2.0` | `2` | erreur `int_type` |
| `int` | `True` | `1` | erreur `int_type` |
| `bool` | `"true"` | `True` | erreur `bool_type` |
| `str` | `2` | erreur `string_type` | erreur `string_type` |
| `date` | `"2026-12-24"` | `date(2026, 12, 24)` | erreur `date_type` |

Les **validateurs de champ** s'exécutent avant (`mode="before"`, valeur brute) ou après (`mode="after"`, valeur convertie) le type et les contraintes. Les **validateurs de modèle** s'exécutent sur l'ensemble des champs : `mode="after"` vérifie les invariants croisés (total, cohérence de dates) une fois tous les champs valides, `mode="before"` reçoit le dictionnaire brut. Pour un champ, l'ordre est : validateurs `before` dans l'ordre de déclaration, puis type et contraintes, puis validateurs `after` ; si un champ échoue, les validateurs `after` et le validateur de modèle sont sautés. Un validateur doit être déterministe, rapide, sans réseau ni base, et lever `ValueError` ou `PydanticCustomError` plutôt qu'une exception inattendue. Il ne doit pas modifier l'objet reçu en place.

Les **unions discriminées** sont indispensables dès qu'un champ `kind` ou `type` distingue des variantes. Déclarez un `Literal["payment"]` dans `Payment` et `Literal["refund"]` dans `Refund`, puis annotez l'union avec `Field(discriminator="kind")`. Pydantic choisit la variante à partir du discriminant, valide directement la bonne forme et produit des erreurs précises au lieu d'essayer toutes les combinaisons. Un **`TypeAdapter`** valide un type sans créer de classe autour (`TypeAdapter(list[Item])`, une union, un `Annotated`) ; `RootModel` sert quand le modèle est une liste ou un scalaire à la racine. Pour les données hétérogènes sans discriminant naturel, testez les cas ambigus et documentez l'ordre des variantes.

**Pièges** : laisser `extra="ignore"` sur un événement externe, accepter la coercition laxiste sans le vouloir, mettre un appel réseau dans un validateur, ou oublier que `model_validate` et `model_validate_json` ne se comportent pas toujours pareil. Choisissez `strict=True` sur les contrats financiers et les API critiques ; gardez le mode laxiste pour les formulaires ou les CSV où la conversion est explicitement souhaitée.

### 5.3 Erreurs exploitables, sérialisation et secrets

`ValidationError.errors()` renvoie une liste d'entrées avec `type` (code stable), `loc` (emplacement), `msg` (message lisible mais variable selon la version), `input` (valeur reçue) et parfois `ctx`. Pour une API, pilotez la logique sur `type` et `loc`, jamais sur le texte de `msg` qui peut changer entre versions. Transformez ces erreurs en réponse structurée (champ, code, message générique) sans recopier `input` : il peut contenir un mot de passe, un jeton ou des données personnelles. Pour un fichier de données, produisez un rapport par ligne avec le numéro de ligne et poursuivez le traitement si le métier l'exige ; pour une requête unique, renvoyez une erreur 400 ou 422 avec les champs fautifs.

La sérialisation distingue `model_dump()` (dictionnaire Python) et `model_dump_json()` (chaîne JSON). `model_dump(mode="json")` convertit les types riches (`date`, `Decimal`, `UUID`) en valeurs JSON ; `exclude`, `exclude_none`, `exclude_unset`, `by_alias` contrôlent le résultat. Définissez un **modèle de réponse** distinct du modèle d'entrée : ne renvoyez jamais directement un modèle interne qui contient des champs privés ou des secrets. `model_fields_set` indique les champs réellement fournis ; c'est la base de `model_dump(exclude_unset=True)` pour un PATCH, où `{"note": null}` (remettre à `null`) doit se distinguer de « ne pas toucher au champ », ce que `exclude_none=True` ne fait pas.

Deux méthodes contournent volontairement la validation : `model_copy(update={...})` copie superficiellement et remplace des champs sans revalider, et `model_construct(...)` construit sans validation ni coercition. Réservez-les aux clones de données déjà validées ou à une reconstruction depuis une base de confiance ; pour une mise à jour venue de l'extérieur, repassez par `model_validate({**model.model_dump(), "champ": nouvelle_valeur})` ou rendez le modèle `frozen=True`. Attention aussi : `model_copy` ne copie pas profondément les listes et dictionnaires imbriqués ; modifier `copie.items.append(...)` peut changer l'original.

Un **secret** comme un mot de passe ou un jeton ne doit apparaître ni dans le code, ni dans un log, ni dans une réponse HTTP. `SecretStr` masque la valeur dans `repr`, `str` et la sérialisation par défaut, mais ce n'est pas un coffre : l'objet contient le secret en clair et `get_secret_value()` le rend à l'appelant. Ne l'interpolez pas dans une f-string, ne le mettez pas dans un `model_dump()` journalisé, et n'appelez `get_secret_value()` qu'au point d'utilisation. Autre fuite moins évidente : `ValidationError.errors()` inclut l'entrée refusée dans `input` ; extrayez seulement `type`, `loc` et un message générique avant de journaliser ou de répondre. Séparer modèle d'entrée et modèle de réponse reste la meilleure défense : un champ ajouté plus tard ne sera pas exposé par défaut.

Pour la **configuration**, `pydantic-settings` étend Pydantic avec `BaseSettings` et `SettingsConfigDict` : variables d'environnement, fichier `.env`, préfixe (`env_prefix="APP_"`), séparateur imbriqué `__`, validation au démarrage. La précédence est déterministe : arguments d'instanciation, puis variables d'environnement, puis `.env`, puis secrets montés en fichiers, puis valeurs par défaut. Instanciez les settings dans `main()` ou au démarrage du service, pas à l'import d'un utilitaire, et faites échouer le démarrage si la configuration est invalide. En production, préférez les variables d'environnement ou un gestionnaire de secrets et gardez `.env` pour le développement local ; un fichier `.env` commité ou un secret dans un message d'erreur reste une fuite.

**Pièges** : recopier `error["input"]` dans une réponse ; utiliser `model_construct` sur une entrée externe ; croire que `SecretStr` protège un secret compromis ; oublier `validate_assignment` et muter un modèle validé ; confondre `exclude_none` et `exclude_unset` ; exposer le modèle d'entrée comme réponse. Documentez le contrat de vos modèles et versionnez le schéma si des consommateurs en dépendent.

## 5. L'application

**Objectifs du chapitre**

- Valider, normaliser et sérialiser des données externes avec Pydantic v2.
- Utiliser `Field`, `ConfigDict`, `field_validator`, `model_validator`, `Annotated` et les types contraints.
- Modéliser des unions discriminées, des objets imbriqués et des erreurs de validation exploitables.
- Configurer les applications avec `pydantic-settings` et protéger les secrets.
- Réaliser le TP 4 : valider des événements JSON de commande et rapporter précisément les erreurs.

**Mise en pratique guidée**

- **4.4 TP 4 : Valider des événements JSON** — définir un contrat de commande, normaliser une devise, refuser les champs inconnus, produire des erreurs exploitables et valider une union discriminée.

## 6. La vérification

1. Quelles sont les quatre responsabilités d'un modèle Pydantic à la frontière ?
2. Quelle différence entre `field_validator(mode="before")` et `mode="after"` ?
3. Pourquoi une union discriminée est-elle préférable à une union simple ?
4. Pourquoi ne pas mettre un appel HTTP dans un validateur Pydantic ?
5. Quels risques y a-t-il à sérialiser directement le modèle d'entrée dans la réponse d'une API ?

> **À retenir**
> Pydantic v2 est la **porte d'entrée validante** du programme : il transforme des données incertaines en modèles fiables, avec des erreurs localisées et un schéma. Gardez les validateurs purs et rapides, utilisez les unions discriminées, séparez les modèles d'entrée et de sortie, et laissez le domaine aux dataclasses et aux objets métier.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Valider, normaliser et sérialiser des données externes avec Pydantic v2.
> - Utiliser `Field`, `ConfigDict`, `field_validator`, `model_validator`, `Annotated` et les types contraints.
> - Modéliser des unions discriminées, des objets imbriqués et des erreurs de validation exploitables.
> - Configurer les applications avec `pydantic-settings` et protéger les secrets.
> - Réaliser le TP 4 : valider des événements JSON de commande et rapporter précisément les erreurs.

**Durée** : 4 h 30 · **Prérequis** : modules 2 et 3 · **TP associé** : TP 4.

## 4.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 2 et 3 ; savoir manipuler un `dict`, lire une chaîne JSON avec `json.loads`, écrire une classe avec annotations, et comprendre pourquoi une valeur `Any` ou `dict[str, Any]` ne prouve rien sur son contenu. Vous devez aussi savoir lancer une commande avec `uv run` et lire une `ValidationError` sans paniquer.

Vocabulaire minimal pour ce module :

- **Frontière de confiance** : point d'entrée où des données viennent de l'extérieur (HTTP, fichier, ligne CSV, message, variable d'environnement). Le type annoncé n'est pas une garantie tant que la donnée n'a pas été validée.
- **Modèle** : classe Pydantic qui déclare des champs et des contraintes ; `model_validate(data)` ou `model_validate_json(text)` construit une instance validée ou lève `ValidationError`.
- **Schéma / JSON Schema** : description formelle des champs, types et contraintes générée par `model_json_schema()`. Le schéma documente le contrat ; il ne remplace pas la validation runtime.
- **Coercition** : conversion automatique d'une valeur vers le type attendu (`"12"` → `12`, `"true"` → `True`). Le mode laxiste l'autorise ; `strict=True` la refuse. Les règles exactes dépendent du type et de l'entrée Python ou JSON.
- **Validateur `before` / `after`** : `before` reçoit la valeur brute avant conversion et peut la normaliser ; `after` reçoit la valeur déjà convertie et vérifie le métier. Un `model_validator(mode="after")` s'exécute quand tous les champs sont valides et vérifie les invariants croisés.
- **Union discriminée** : union (`Union[A, B]`) où chaque variante possède un champ `Literal` commun (`kind`). Pydantic choisit la variante à partir de ce discriminant et produit des erreurs précises au lieu d'essayer toutes les combinaisons au hasard.
- **`TypeAdapter`** : outil pour valider un type sans créer de classe autour (`TypeAdapter(list[Item])`, union, `Annotated`). Utile pour les types réutilisables et les schémas locaux.
- **`model_dump` / `model_dump_json`** : sérialisation d'une instance vers un `dict` Python ou une chaîne JSON. `model_dump(mode="json")` convertit les types riches (`date`, `Decimal`) en valeurs JSON. Un modèle de réponse distinct évite d'exposer les champs internes.
- **`SecretStr`** : emballage qui masque un secret dans `repr`, `str` et la sérialisation par défaut. Ce n'est pas un coffre : `get_secret_value()` rend la valeur en clair et les erreurs de validation peuvent contenir l'entrée.
- **`BaseSettings` / `pydantic-settings`** : modèle de configuration qui lit l'environnement et `.env`, valide au démarrage et expose des erreurs claires. Les erreurs de configuration doivent bloquer le démarrage, pas apparaître au milieu d'une requête.

**Analogie** : un modèle Pydantic est un **guichet de douane** à l'entrée du pays. Le passeport brut (JSON, CSV, variable d'environnement) est contrôlé, normalisé et refusé s'il ne correspond pas au formulaire ; à l'intérieur, les services circulent avec des objets de domaine plus légers (dataclasses) dont les invariants sont garantis. Le guichet ne doit ni appeler le réseau ni lire une base : il contrôle et oriente, il ne fait pas le travail métier.

```text
JSON / HTTP / CSV / env
        │  (données non fiables, object/Any)
        ▼
 BaseModel.model_validate / model_validate_json
        │ before : normalisation (strip, upper, alias)
        │ type   : conversion + contraintes Field
        │ after  : validateurs de champ et de modèle
        ▼
 modèle validé ──▶ conversion explicite ──▶ dataclass / valeur domaine
        │
        └─▶ modèle de réponse dédié ──▶ JSON (sans champs internes ni secrets)
```

`ValidationError.errors()` renvoie une liste d'entrées avec `loc` (emplacement), `type` (code stable), `msg` et `input`. Pilotez une API sur `type` et `loc`, pas sur `msg`, et ne recopiez pas `input` dans une réponse ou un journal public.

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

**Lecture pas à pas du premier bloc de modèles.** Le code construit deux niveaux de contrat :

1. `Sku = Annotated[str, StringConstraints(...)]` : le type réutilisable décrit à la fois le type de base (`str`) et les contraintes de nettoyage/longueur. `strip_whitespace=True` normalise avant la vérification de longueur ; `min_length=1` refuse alors une chaîne vide ou composée seulement d'espaces. Ce n'est pas un type runtime distinct : c'est une métadonnée lue par Pydantic.
2. `class LineItem(BaseModel)` : un modèle imbriqué. `model_config = ConfigDict(extra="forbid")` fait échouer une ligne qui contient un champ inconnu ; c'est un choix de contrat strict, à opposer à `extra="ignore"` pour un flux évolutif. `quantity` est un entier contraint (`gt=0`, `le=100`) et `unit_price_cents` un entier positif ou nul (`ge=0`).
3. `total_cents` en `@property` : calcul dérivé non stocké. Pydantic ne l'expose pas dans `model_dump()` par défaut ; pour l'inclure au schéma et à la sérialisation, il faudrait `@computed_field`. Le modèle reste cohérent parce que le total ne peut pas diverger des deux champs.
4. `class Order(BaseModel)` : `event_id` et `order_id` sont des chaînes non vides ; `currency` est un `Literal` à deux valeurs ; `items` est une liste de `LineItem` avec au moins un élément ; `status` a une valeur par défaut (`"created"`). `extra="forbid"` au niveau de la commande protège contre les champs non prévus, et `extra="forbid"` sur `LineItem` protège aussi les éléments imbriqués : un parent strict ne rend pas ses enfants stricts automatiquement.
5. **Ordre de validation** : Pydantic valide d'abord les champs simples et les éléments de la liste, puis construit `Order`. Une erreur dans `items[0].quantity` est localisée par `loc = ("items", 0, "quantity")`, pas par un simple message « commande invalide ». C'est ce qui rend les erreurs exploitables par un client ou un rapport de ligne.
6. **À essayer** : `Order.model_validate({"event_id": "e1", "order_id": "o1", "currency": "EUR", "items": [], "total_cents": 12})`. Une liste vide viole `min_length=1`, `total_cents` est un champ inconnu et doit être refusé par `extra="forbid"`. Retirez ensuite `extra="forbid"` et observez que le champ inconnu est simplement ignoré : c'est le comportement qui fait perdre des données sans bruit.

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

> **Erreur de débutant** : laisser `extra="ignore"` (valeur par défaut) sur un événement externe, accepter la coercition laxiste (`"1"` devient `1`) sans le vouloir, ou recopier `error["input"]` dans un log ou une réponse HTTP. Un champ inconnu ou une valeur mal typée doit être refusé explicitement (`extra="forbid"`, mode strict ou contraintes `Field`), et les erreurs doivent exposer `loc` et `type`, pas le contenu brut du secret.

> **En production / DevOps** : validez toutes les entrées à la frontière, appliquez des limites de taille et de profondeur avant `model_validate_json`, séparez le modèle de requête du modèle de réponse, et chargez la configuration au démarrage avec `pydantic-settings` pour échouer immédiatement si elle est invalide. `SecretStr` masque l'affichage, mais n'est pas un coffre : ne loguez jamais la valeur en clair et n'appelez `get_secret_value()` qu'au point d'utilisation.

> **À savoir expliquer** : la différence entre un validateur `before` et `after`, pourquoi une union discriminée produit de meilleures erreurs qu'une union simple, pourquoi `model_dump(mode="json")` diffère de `model_dump()`, et pourquoi `SecretStr` ne suffit pas à protéger une clé compromise.

## 4.4 TP 4 : Valider des événements JSON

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

**Lecture pas à pas du TP et ce qu'il faut observer** :

- **Étape 1 : normalisation** : le payload contient `"currency": " eur "`. Le `field_validator("currency", mode="before")` s'exécute avant la contrainte `Literal` : il fait `strip().upper()` et rend `"EUR"`, qui satisfait alors le `Literal`. Si le validateur était en `mode="after"`, le `Literal` aurait déjà échoué sur `" eur "` et le `after` ne serait jamais appelé. Le résultat attendu `devise=EUR` montre que la normalisation est bien dans la phase `before`.
- **Étape 2 : erreurs multiples** : le second payload cumule `currency="GBP"` (violation du `Literal`), `quantity=0` (violation de `Field(gt=0)`) et `extra=true` dans l'élément (violation de `extra="forbid"`). Pydantic collecte les erreurs par champ au lieu de s'arrêter à la première ; `err["loc"]` permet de reconstruire `items.0.quantity`, etc. Le nombre exact d'erreurs et l'ordre peuvent dépendre de la version, mais chaque emplacement doit pointer le bon champ et ne jamais masquer une erreur derrière un message générique.
- **Étape 3 : union discriminée** : `adapter.validate_python(...)` choisit `PaymentEvent` ou `RefundEvent` à partir de `kind`. Sans discriminant, Pydantic essaierait les deux modèles et pourrait produire une erreur confuse ou accepter la mauvaise variante. Pour un `kind` inconnu, l'erreur doit mentionner le champ `kind` et les valeurs autorisées, pas un échec obscur dans `amount_cents`.
- **Étape 4 : schéma** : `OrderCreated.model_json_schema()["properties"]` doit contenir les champs déclarés (et non les propriétés calculées comme `total_cents` sauf ajout de `@computed_field`). Comparez ce schéma au contrat attendu avant de l'exposer à un client ; un schéma qui contient `password` ou un champ interne est une fuite de conception.
- **Étape 5 : parseur par lot** : `parse_orders` doit isoler chaque ligne : `model_validate_json` dans un `try/except ValidationError`, conserver le modèle valide et le stocker avec un rapport `{"line": ..., "errors": [...]}` sans recopier `input` s'il peut contenir un secret. Une ligne invalide ne doit pas annuler les autres. Testez une ligne valide, une ligne avec un champ en trop et une ligne avec un JSON mal formé (l'erreur peut alors être une `ValidationError` ou une erreur de parsing selon l'appel) : le comportement de lot doit être décidé et documenté.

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
<!-- DETAIL:FIN -->
