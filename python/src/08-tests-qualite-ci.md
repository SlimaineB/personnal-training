# Module 8 — Tests, qualité et CI/CD

> **Objectifs**
>
> - Écrire des tests utiles qui vérifient des comportements et des cas limites, avec `unittest` ou `pytest`.
> - Utiliser fixtures, paramétrage, mocks, `tmp_path` et `monkeypatch` à bon escient, sans sur-mocker.
> - Configurer ruff, mypy/pyright, la couverture, pre-commit et une CI reproductible avec uv.
> - Comprendre ce que la couverture mesure, ce qu'elle ne mesure pas, et comment lutter contre les tests fragiles.
> - Réaliser le TP 6 : suite de tests, configuration qualité et workflow CI.

**Durée** : 5 h · **Prérequis** : modules 1 à 6 · **TP associé** : TP 6.

## 8.0 Comprendre les concepts

Un **test** est une exécution contrôlée du code qui vérifie une attente. Les tests unitaires ciblent une fonction ou un objet isolé, les tests d'intégration vérifient la collaboration de plusieurs composants (fichier + validation + agrégation, par exemple), les tests de bout en bout traversent la CLI ou l'API complète. La pyramide des tests n'est pas une loi : elle rappelle que trop de tests E2E lents et fragiles coûtent cher, tandis que des tests unitaires bien ciblés donnent un retour rapide. Pour un pipeline de données, les tests d'intégration sur des échantillons réalistes sont souvent les plus précieux.

Un bon test est **déterministe**, **isolé**, **lisible** et **rapide**. Déterministe : pas d'horloge réelle, pas d'aléatoire non seedé, pas de réseau, pas de base partagée. Isolé : il ne dépend pas de l'ordre d'exécution ni des résidus d'un autre test. Lisible : le nom décrit le comportement attendu (`test_rejette_quantite_negative`), la structure suit Arrange-Act-Assert et les assertions sont explicites. Rapide : la suite complète doit pouvoir tourner à chaque modification ; les tests lents vont dans une suite séparée (marqueur `integration` ou `slow`).

Le **mock** remplace une frontière lente ou non déterministe (appel HTTP, base, horloge, système de fichiers) pour contrôler le scénario et vérifier les interactions. Il ne doit pas remplacer la logique métier que l'on veut tester : un test qui mocke tout ne teste que le mock. Préférez les fakes en mémoire (un dépôt qui stocke dans un dictionnaire) aux mocks d'interfaces internes ; utilisez `Mock`/`patch` pour vérifier un effet de bord précis (notification, appel à un client externe) avec `assert_called_once_with`. Pour les fichiers, utilisez un répertoire temporaire (`tmp_path` dans pytest, `TemporaryDirectory` dans `unittest`).

La **couverture** mesure les lignes ou branches exécutées par les tests ; 100 % de couverture ne garantit pas l'absence de bugs, et une couverture faible indique des zones non testées. Utilisez-la comme indicateur, pas comme objectif absolu : un seuil sur les modules critiques et une revue des branches non couvertes sont plus utiles qu'un pourcentage global. Les tests de **mutation** (par exemple avec `mutmut` ou `cosmic-ray`) vérifient si les tests détectent des changements volontaires du code ; ils sont lents mais révèlent les assertions faibles.

L'**outillage** libère l'attention pour la conception : `ruff` pour lint et formatage (très rapide), `mypy` ou `pyright` pour le typage, `pytest` pour les tests, `pre-commit` pour exécuter les contrôles avant commit, `uv` pour verrouiller et installer les dépendances. La **CI** rejoue les mêmes commandes que le développeur dans un environnement propre, sur plusieurs versions de Python si nécessaire. Une CI qui ne peut pas être reproduite localement devient une boîte noire ; documentez les commandes dans le README et dans `pyproject.toml`.

## 8.1 Écrire et organiser les tests

Avec `pytest`, les tests sont des fonctions `test_*`, les assertions sont natives (`assert x == y`), et les **fixtures** fournissent des ressources avec un cycle de vie clair (création, yield, nettoyage). Le **paramétrage** (`@pytest.mark.parametrize`) évite de dupliquer un test pour plusieurs entrées. Les builtins `tmp_path`, `monkeypatch`, `capsys` couvrent les fichiers, variables d'environnement et sorties standard sans dépendance externe.

```pytest
from pathlib import Path
import pytest
from orders.domain import OrderLine, InvalidOrderError


@pytest.mark.parametrize(
    ("quantity", "price", "expected"),
    [(1, 100, 100), (3, 250, 750), (0, 100, None)],
)
def test_total_ligne(quantity: int, price: int, expected: int | None) -> None:
    if expected is None:
        with pytest.raises(InvalidOrderError):
            OrderLine("SKU-A", quantity, price)
    else:
        assert OrderLine("SKU-A", quantity, price).total_cents == expected


def test_ecrit_le_rapport(tmp_path: Path) -> None:
    target = tmp_path / "rapport.json"
    write_report(target, {"valides": 3})
    assert target.read_text(encoding="utf-8").startswith("{")
```

Avec `unittest`, les tests sont des méthodes d'une classe héritant de `TestCase`, les assertions sont des méthodes (`assertEqual`, `assertRaises`, `assertRaisesRegex`), et `subTest` permet de regrouper des cas sans s'arrêter au premier échec. `unittest.mock.patch` remplace un attribut pendant un bloc `with`. `unittest` est dans la bibliothèque standard, ce qui est pratique pour un projet sans dépendance de test ; `pytest` est plus concis et dispose d'un écosystème riche de plugins. Choisissez une convention et évitez de mélanger les deux styles dans un même dépôt, sauf migration planifiée.

Les **cas à tester** pour un domaine ou un pipeline :

1. Cas nominal avec des valeurs représentatives.
2. Cas limites : zéro, négatif, maximum, chaîne vide, liste vide, date à minuit, changement de mois/année, fuseau horaire.
3. Erreurs attendues : bon type d'exception, bon message ou code, pas d'effet de bord partiel.
4. Invariants : un objet valide reste valide après une transformation, une remise ne rend pas un total négatif.
5. Idempotence : relancer le traitement sur le même lot donne le même résultat.
6. Données invalides : ligne rejetée, fichier vide, colonne manquante, doublon, encodage, BOM.
7. Sérialisation : aller-retour JSON/Parquet, schéma stable, champs optionnels.

**Tests fragiles (flaky)** : ils échouent aléatoirement à cause du temps, de l'ordre, du réseau, du fuseau horaire ou de l'état partagé. Injectez une horloge, un générateur aléatoire seedé, un répertoire temporaire et des clients factices. Utilisez des timeouts généreux pour les tests d'intégration et marquez-les pour ne pas les exécuter à chaque sauvegarde. Évitez les `sleep` dans les tests ; attendez un événement ou une condition avec une limite.

## 8.2 Qualité, pré-commit et CI

`pyproject.toml` centralise la configuration des outils. Exemple minimal :

```toml
[tool.ruff]
line-length = 100
target-version = "py310"

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP", "SIM", "RUF"]
ignore = ["E501"]

[tool.mypy]
python_version = "3.10"
strict = true
warn_unused_ignores = true

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-q --strict-markers"
markers = ["integration: tests lents ou dependants de l'environnement"]

[tool.coverage.run]
branch = true
source = ["orders"]

[tool.coverage.report]
show_missing = true
skip_covered = true
```

`ruff` remplace flake8, isort et black dans de nombreux projets : `ruff check .` pour le lint, `ruff format .` pour le formatage, `ruff check --fix .` pour les corrections sûres. Activez les règles par catégorie (`E`, `F`, `I`, `B`, `UP`, `SIM`, `RUF`) et ajoutez `S` (bandit) pour la sécurité si pertinent. `mypy --strict` ou `pyright` en mode strict détecte les erreurs de types ; commencez par les modules critiques et étendez progressivement, avec des exceptions explicites plutôt qu'un `# type: ignore` global.

Le fichier `.pre-commit-config.yaml` exécute les contrôles rapides avant chaque commit : `ruff`, `ruff-format`, `mypy` sur les fichiers modifiés, détection de secrets, vérification des fins de ligne. Ne mettez pas de tests lents dans pre-commit ; réservez-les à la CI ou à un hook manuel. Les hooks doivent être installés (`pre-commit install`) et la CI doit exécuter les mêmes contrôles pour éviter les contournements locaux.

Un workflow GitHub Actions typique :

```yaml
name: ci
on: [push, pull_request]

jobs:
  quality:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python: ["3.10", "3.12", "3.13"]
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
        with:
          enable-cache: true
      - run: uv python install ${{ matrix.python }}
      - run: uv sync --frozen --all-groups
      - run: uv run ruff check .
      - run: uv run ruff format --check .
      - run: uv run mypy src tests
      - run: uv run pytest --cov=orders --cov-report=term-missing
```

`uv sync --frozen` installe exactement les versions du lockfile et échoue si le lockfile n'est pas à jour ; c'est ce que l'on veut en CI. En local, `uv lock` met à jour le lockfile après un changement de dépendances, et `uv run` synchronise l'environnement avant d'exécuter la commande. Pour la **publication**, `uv build` produit wheel et sdist, `uv publish` envoie sur PyPI avec un token stocké dans les secrets CI ; ne publiez jamais depuis un poste avec des identifiants en clair.

La **sécurité de la chaîne CI** compte : épinglez les actions par SHA pour les workflows sensibles, limitez les permissions (`permissions: contents: read`), n'exécutez pas de code de PR non fiable avec des secrets, et auditez les dépendances (`pip-audit`, `uv x pip-audit` ou l'outil équivalent). Le module 9 approfondit ces aspects.

## 8.3 TP 6 — Suite de tests, qualité et CI

**Objectif** : écrire une suite `unittest` exécutable sans dépendance externe, couvrir les cas nominaux et limites, utiliser un mock pour une frontière, et fournir la configuration qualité/CI.

```python
from __future__ import annotations

import io
import unittest
from dataclasses import dataclass
from typing import Callable
from unittest.mock import Mock


class InvalidOrderError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class OrderLine:
    sku: str
    quantity: int
    unit_price_cents: int

    def __post_init__(self) -> None:
        if not self.sku:
            raise InvalidOrderError("sku obligatoire")
        if self.quantity <= 0:
            raise InvalidOrderError("quantite doit etre positive")
        if self.unit_price_cents < 0:
            raise InvalidOrderError("prix unitaire negatif")

    @property
    def total_cents(self) -> int:
        return self.quantity * self.unit_price_cents


def apply_discount(total_cents: int, percent: int) -> int:
    if total_cents < 0:
        raise InvalidOrderError("total negatif")
    if not 0 <= percent <= 100:
        raise InvalidOrderError("remise hors bornes")
    return total_cents * (100 - percent) // 100


def finalize_order(order_id: str, total_cents: int, notifier: Callable[[str, int], None]) -> dict[str, object]:
    if total_cents <= 0:
        raise InvalidOrderError("total nul ou negatif")
    notifier(order_id, total_cents)
    return {"order_id": order_id, "total_cents": total_cents}


class TestOrderLine(unittest.TestCase):
    def test_total_nominal(self) -> None:
        line = OrderLine("SKU-A", 3, 250)
        self.assertEqual(line.total_cents, 750)

    def test_quantite_negative_refusee(self) -> None:
        with self.assertRaisesRegex(InvalidOrderError, "quantite"):
            OrderLine("SKU-A", 0, 100)
        with self.assertRaisesRegex(InvalidOrderError, "quantite"):
            OrderLine("SKU-A", -1, 100)

    def test_sku_vide_refuse(self) -> None:
        with self.assertRaisesRegex(InvalidOrderError, "sku"):
            OrderLine("", 1, 100)

    def test_remise_nominale_et_bornes(self) -> None:
        self.assertEqual(apply_discount(6000, 10), 5400)
        self.assertEqual(apply_discount(6000, 0), 6000)
        self.assertEqual(apply_discount(6000, 100), 0)
        for percent in (-1, 101):
            with self.subTest(percent=percent):
                with self.assertRaisesRegex(InvalidOrderError, "remise"):
                    apply_discount(6000, percent)


class TestFinalizeOrder(unittest.TestCase):
    def test_notifie_une_fois(self) -> None:
        notifier = Mock()
        result = finalize_order("cmd-1", 5400, notifier)
        notifier.assert_called_once_with("cmd-1", 5400)
        self.assertEqual(result["total_cents"], 5400)

    def test_ne_notifie_pas_en_erreur(self) -> None:
        notifier = Mock()
        with self.assertRaises(InvalidOrderError):
            finalize_order("cmd-1", 0, notifier)
        notifier.assert_not_called()


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestOrderLine)
    suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(TestFinalizeOrder))
    buffer = io.StringIO()
    result = unittest.TextTestRunner(stream=buffer, verbosity=0).run(suite)
    print(f"ok={result.wasSuccessful()} tests={result.testsRun} echecs={len(result.failures) + len(result.errors)}")
```

**Travail demandé** :

1. Pourquoi les tests `test_quantite_negative_refusee` et `test_remise_nominale_et_bornes` regroupent-ils plusieurs assertions ? Quel est l'intérêt de `subTest` ?
2. Ajoutez un test pour `apply_discount` avec un total négatif et un test pour un entier très grand. Que se passe-t-il si le pourcentage est un flottant ?
3. Transformez la suite `unittest` en tests `pytest` avec `@pytest.mark.parametrize`. Quels gains de lisibilité et quelles différences de comportement ?
4. Ajoutez un test d'intégration qui écrit un fichier JSONL temporaire, exécute la CLI du module 6 et vérifie le code de sortie et le résumé.
5. Proposez un seuil de couverture et une stratégie de CI pour un projet de 5 personnes. Quels tests devez-vous garder hors de pre-commit ?

**Résultat attendu** : `ok=True tests=6 echecs=0`. Le test du notifier vérifie l'appel exact et l'absence d'appel en cas d'erreur ; les tests de remise couvrent les bornes 0 et 100 et les valeurs invalides.

### Dépannage

- **`unittest` ne trouve pas les tests** : le fichier doit correspondre à `test*.py`, la classe hériter de `TestCase`, et les méthodes commencer par `test`.
- **Un test passe seul mais échoue en suite** : état partagé, variable globale, fichier non nettoyé ou ordre de dépendance ; isolez avec des fixtures et des temporaires.
- **`pytest` ne trouve pas le paquet** : avec un layout `src`, installez le projet en mode éditable (`uv sync`) ou configurez `pythonpath` ; ne bricolez pas `sys.path` dans chaque test.
- **Un test de temps est instable** : remplacez `sleep` et l'horloge réelle par une horloge injectée ou un événement ; marquez les tests réellement lents.

## 8.4 Quiz

1. Quelle différence entre test unitaire, d'intégration et de bout en bout ?
2. Pourquoi un mock ne doit-il pas remplacer la logique métier testée ?
3. Que mesure la couverture de code, et que ne mesure-t-elle pas ?
4. Pourquoi `uv sync --frozen` est-il préférable en CI ?
5. Comment rendre déterministes les tests dépendant du temps, du hasard ou de fichiers ?

> **À retenir**
> Des tests **déterministes et ciblés** protègent les comportements et les cas limites ; ruff, mypy/pyright, pre-commit et la CI automatisent la qualité sans remplacer la revue. La couverture est un indicateur, pas une preuve, et un lockfile figé rend la CI reproductible.
