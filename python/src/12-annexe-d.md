# Annexe D : Aide-mémoire commandes, code et configuration

<!-- ESSENTIEL:DEBUT -->
## En bref

`uv run` synchronise l'environnement avant d'exécuter ; en CI, préférez `uv sync --locked` (qui vérifie la cohérence du lock) puis `uv run --no-sync` si vous voulez garantir qu'aucune résolution n'a lieu ; `--frozen` installe le lock tel quel sans le vérifier. Ne versionnez jamais `.venv/` ; versionnez `pyproject.toml` et `uv.lock`. [project.scripts]
orders = "orders.cli:main"

## Parcours du chapitre

- D.1 uv au quotidien
- D.2 Configuration des outils
- D.3 Typage, domaine et Pydantic
- D.4 pandas et Parquet
- D.5 asyncio, threads, processus
- D.6 Tests et mocks
- D.7 CI et pre-commit
- D.8 Sécurité, audit et profilage
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
## D.1 uv au quotidien

```bash
# Créer un paquet exécutable ou une bibliothèque
uv init --package --python 3.12 orders
uv init --lib --python 3.12 orders-lib

# Gérer les dépendances et le lockfile
uv add "pydantic>=2.7,<3" pandas pyarrow pydantic-settings
uv add --dev pytest pytest-cov ruff mypy pre-commit
uv remove pandas
uv lock
uv lock --check
uv sync
uv sync --locked --all-groups
uv tree

# Exécuter et construire
uv run orders ingest data/orders.jsonl
uv run pytest -q
uv run ruff check .
uv run ruff format .
uv run mypy src tests
uv build
uv pip install dist/orders-0.1.0-py3-none-any.whl

# Environnement et outils ponctuels
uv venv --python 3.12
uv python install 3.12
uvx ruff check .
uvx pip-audit
```

`uv run` synchronise l'environnement avant d'exécuter ; en CI, préférez `uv sync --locked` (qui vérifie la cohérence du lock) puis `uv run --no-sync` si vous voulez garantir qu'aucune résolution n'a lieu ; `--frozen` installe le lock tel quel sans le vérifier. Ne versionnez jamais `.venv/` ; versionnez `pyproject.toml` et `uv.lock`.

## D.2 Configuration des outils

```toml
[project]
name = "orders"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = ["pydantic>=2.7,<3", "pydantic-settings>=2", "pandas>=2.2,<3", "pyarrow>=15"]

[project.scripts]
orders = "orders.cli:main"

[dependency-groups]
dev = ["pytest>=8", "pytest-cov>=5", "ruff>=0.6", "mypy>=1.10", "pre-commit>=3"]

[tool.ruff]
line-length = 100
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP", "SIM", "RUF", "S"]

[tool.mypy]
python_version = "3.11"
strict = true
warn_unused_ignores = true
warn_redundant_casts = true

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-q --strict-markers"
markers = ["integration: tests lents ou dependants de l'environnement"]
```

## D.3 Typage, domaine et Pydantic

```python
from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Protocol


@dataclass(frozen=True, slots=True, kw_only=True)
class OrderLine:
    sku: str
    quantity: int = field(default=1)
    unit_price_cents: int = 0

    def __post_init__(self) -> None:
        if not self.sku:
            raise ValueError("sku obligatoire")
        if self.quantity <= 0:
            raise ValueError("quantite doit etre positive")
        if self.unit_price_cents < 0:
            raise ValueError("prix negatif")

    @property
    def total_cents(self) -> int:
        return self.quantity * self.unit_price_cents

    def with_quantity(self, quantity: int) -> OrderLine:
        return replace(self, quantity=quantity)


class OrderRepository(Protocol):
    def save(self, line: OrderLine) -> None: ...
    def get(self, sku: str) -> OrderLine | None: ...
```

```python
from __future__ import annotations

from typing import Annotated, Literal, Union

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    TypeAdapter,
    ValidationError,
    computed_field,
    field_validator,
    model_validator,
)


class LineItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sku: str = Field(min_length=1)
    quantity: int = Field(gt=0, le=100)
    unit_price_cents: int = Field(ge=0)

    @computed_field
    @property
    def total_cents(self) -> int:
        return self.quantity * self.unit_price_cents


class OrderCreated(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, populate_by_name=True)

    event_id: str = Field(alias="eventId", min_length=1)
    order_id: str = Field(alias="orderId", min_length=1)
    currency: Literal["EUR", "USD"]
    items: list[LineItem] = Field(min_length=1)

    @field_validator("currency", mode="before")
    @classmethod
    def normalize_currency(cls, value: object) -> object:
        return value.strip().upper() if isinstance(value, str) else value

    @model_validator(mode="after")
    def check_total(self) -> "OrderCreated":
        total = sum(item.total_cents for item in self.items)
        if total > 10_000_000:
            raise ValueError("montant trop eleve")
        return self


class Payment(BaseModel):
    kind: Literal["payment"]
    amount_cents: int = Field(gt=0)


class Refund(BaseModel):
    kind: Literal["refund"]
    amount_cents: int = Field(gt=0)


Event = Annotated[Union[Payment, Refund], Field(discriminator="kind")]
adapter = TypeAdapter(Event)
```

```python
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="APP_", env_file=".env", extra="ignore")

    database_url: str
    api_token: SecretStr
    log_level: str = "INFO"
    max_batch_size: int = 500
```

```python
from pydantic import BaseModel, Field, ValidationError


class OrderCreated(BaseModel):
    order_id: str = Field(min_length=1)
    amount_cents: int = Field(gt=0)


raw_json = '{"order_id": "", "amount_cents": -5}'
try:
    model = OrderCreated.model_validate_json(raw_json)
except ValidationError as exc:
    for error in exc.errors():
        print(error["loc"], error["type"], error["msg"])
```

## D.4 pandas et Parquet

```python
from io import StringIO
from pathlib import Path
import tempfile

import pandas as pd

raw_csv = """order_id,customer_id,region,quantity,unit_price_cents,ordered_at
o1,c1,eu,2,1290,2026-12-01
o2,c2,us,1,9900,2026-12-02
"""
customers = pd.DataFrame({"customer_id": ["c1", "c2"], "segment": ["fidele", "nouveau"]})

df = pd.read_csv(
    StringIO(raw_csv),
    dtype={"order_id": "string", "quantity": "Int64"},
    parse_dates=["ordered_at"],
    encoding="utf-8",
)
df = df.assign(
    revenue_cents=df["quantity"] * df["unit_price_cents"],
    region=df["region"].str.upper(),
)
summary = (
    df.groupby("region", as_index=False)
    .agg(orders=("order_id", "nunique"), revenue_cents=("revenue_cents", "sum"))
    .sort_values("revenue_cents", ascending=False)
)
enriched = df.merge(
    customers[["customer_id", "segment"]],
    on="customer_id",
    how="left",
    validate="many_to_one",
)

with tempfile.TemporaryDirectory() as tmp_dir:
    out = Path(tmp_dir)
    target = out / "orders.parquet"
    df.to_parquet(target, index=False, engine="pyarrow", compression="zstd")
    reloaded = pd.read_parquet(target, engine="pyarrow", columns=["order_id", "region"])

    # Écriture atomique simple
    tmp = out / "orders.tmp.parquet"
    df.to_parquet(tmp, index=False, engine="pyarrow")
    tmp.replace(target)

print(f"lignes={len(summary)} enrichies={len(enriched)} relues={len(reloaded)}")
```

Pour les gros volumes : `usecols`, `chunksize`, filtrage précoce, `scan_parquet` avec Polars, SQL avec DuckDB. Vérifiez les types avant écriture (`df.dtypes`) et n'utilisez pas `iterrows()` dans un chemin chaud.

## D.5 asyncio, threads, processus

```python
import asyncio


async def fetch(item_id: str, semaphore: asyncio.Semaphore) -> str:
    async with semaphore:
        try:
            await asyncio.sleep(0.01)
            return f"ok:{item_id}"
        except asyncio.CancelledError:
            raise
        finally:
            pass


async def main() -> list[str]:
    semaphore = asyncio.Semaphore(10)
    tasks = [fetch(str(i), semaphore) for i in range(20)]
    return list(await asyncio.gather(*tasks))


print(len(asyncio.run(main())))
```

```python
import asyncio
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor


def cpu_task(value: int) -> int:
    return value * value


async def run_blocking() -> int:
    return await asyncio.to_thread(cpu_task, 21)


with ThreadPoolExecutor(max_workers=4) as pool:
    thread_results = list(pool.map(cpu_task, range(8)))

with ProcessPoolExecutor(max_workers=2) as pool:
    process_results = list(pool.map(cpu_task, range(8)))

print(len(thread_results), len(process_results), asyncio.run(run_blocking()))
```

Règles : timeouts sur chaque appel, `Semaphore` pour borner la concurrence, backoff avec jitter et nombre borné de retries, pas de `time.sleep`/`requests` dans une coroutine.

## D.6 Tests et mocks

```python
from unittest.mock import Mock, patch


def test_notification() -> None:
    notifier = Mock()
    finalize_order("cmd-1", 5400, notifier)
    notifier.assert_called_once_with("cmd-1", 5400)


def test_horloge(monkeypatch) -> None:
    monkeypatch.setenv("APP_LOG_LEVEL", "DEBUG")
    settings = Settings()
    assert settings.log_level == "DEBUG"


def test_client_externe() -> None:
    with patch("orders.adapters.http.requests.post") as post:
        post.return_value.status_code = 201
        assert send_order({"order_id": "o1"}) == "ok"
        post.assert_called_once()
```

En pytest, utilisez `tmp_path` pour les fichiers, `monkeypatch` pour l'environnement, `capsys` pour stdout/stderr, `@pytest.mark.parametrize` pour les cas limites et `@pytest.mark.integration` pour les tests lents.

## D.7 CI et pre-commit

```yaml
# .github/workflows/ci.yml
name: ci
on: [push, pull_request]
permissions:
  contents: read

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
      - run: uv sync --locked --all-groups
      - run: uv run ruff check .
      - run: uv run ruff format --check .
      - run: uv run mypy src tests
      - run: uv run pytest --cov=orders --cov-report=term-missing
```

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.6.9
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format
  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.11.2
    hooks:
      - id: mypy
        additional_dependencies: [pydantic, pydantic-settings]
```

Épinglez les actions et les hooks par version ou SHA, limitez les permissions et n'exposez jamais de secrets aux PR de forks.

## D.8 Sécurité, audit et profilage

```bash
# Commandes sûres : arguments séparés, pas de shell
python -c "import subprocess, sys; subprocess.run([sys.executable, '-c', 'print(1)'], check=True)"
uv run python -c "import yaml; print(yaml.safe_load('a: 1'))"

# Audit et inventaire des dépendances
uv lock --check
uvx pip-audit
uvx cyclonedx-py environment --output sbom.json

# Profilage CPU et mémoire
uv run python -m cProfile -s cumulative -m orders ingest data/orders.jsonl
uv run python -m timeit -n 1000 -r 5 "sum(range(1000))"
uv run python -X tracemalloc=5 -m orders ingest data/orders.jsonl
uvx py-spy top -- python -m orders ingest data/orders.jsonl
uvx memray run -o orders.bin -m orders ingest data/orders.jsonl
uvx memray flamegraph orders.bin
```

```python
from pathlib import Path


def safe_join(base: Path, user_path: str) -> Path:
    root = base.resolve()
    candidate = (root / user_path).resolve()
    if candidate != root and root not in candidate.parents:
        raise ValueError("chemin hors de la racine")
    return candidate
```

```python
import subprocess
import sys

result = subprocess.run(
    [sys.executable, "-c", "print('ok')"],
    capture_output=True,
    text=True,
    timeout=5,
    check=False,
)
print(result.returncode, result.stdout.strip())
```
<!-- DETAIL:FIN -->
