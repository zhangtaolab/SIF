<!-- generated-by: gsd-doc-writer -->
# Development Guide

Guide for contributing to SIF development.

## Setup

### Prerequisites

- Python 3.11+ (`requires-python = ">=3.11"` in `pyproject.toml`)
- Git
- Virtual environment tool (venv, conda, or pyenv)
- `uv` (optional) — CI installs the committed `uv.lock` with `uv sync --frozen`

The distribution is published as `docsif`; the installed command is `sif`.

### Clone Repository

```bash
git clone https://github.com/zhangtaolab/sif.git
cd sif
```

### Create Virtual Environment

```bash
# Using venv
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Using conda
conda create -n sif python=3.11
conda activate sif
```

### Install Dependencies

```bash
# Install in development mode with the dev toolchain
pip install -e ".[dev]"

# Install every optional embedding backend as well
pip install -e ".[dev,all]"

# Or install specific groups
pip install -e ".[dev]"      # Development only (pytest, ruff, ty, ...)
pip install -e ".[embed]"    # sentence-transformers, ModelScope
pip install -e ".[all]"      # Every embedding backend, including llama-cpp-python and OpenAI
```

CI installs the committed `uv.lock` and runs pytest inside that frozen environment. To mirror CI locally:

```bash
uv sync --frozen --extra dev --extra embed
uv run --frozen pytest
```

The `dev` extra provides pytest, pytest-cov, pytest-asyncio, ruff, and ty. `bandit`, `build`, `check-wheel-contents`, and `twine` are not included; the [Build Commands](#build-commands) section explains when they are needed.

### Verify Installation

```bash
# Check version
sif --version

# Run tests
pytest

# Check code style
ruff check .
```

## Project Structure

```
sif/
├── src/sif/
│   ├── cli/               # Click CLI (main.py entry; commands/ holds one module per group)
│   ├── mcp/               # MCP server, handlers, and stdio/HTTP transports
│   ├── core/              # Domain entities and protocol seams
│   ├── models/            # Pydantic boundary schemas (collection, document, context, ...)
│   ├── database/          # Connection, schema, maintenance, repositories
│   ├── search/            # BM25, vector, hybrid pipeline, RRF, reranking
│   ├── indexing/          # Chunkers, incremental indexer, drift detection, watcher
│   ├── embedding/         # Embedder factory, managers, cache, providers
│   ├── config/            # Pydantic Settings and constants
│   └── utils/             # Logging, paths, daemon, progress helpers
├── tests/
│   ├── unit/              # Unit tests grouped by module area (includes scripts/)
│   ├── integration/       # Cross-component, subprocess, and watch/MCP end-to-end tests
│   ├── e2e/               # Placeholder — only __init__.py
│   ├── fixtures/bench/    # Benchmark corpus and query fixtures
│   ├── support/           # Shared bench and eval helpers
│   ├── conftest.py        # Shared fixtures and autouse hermeticity fixtures
│   ├── test_docs.py                 # Documentation code-block validation
│   ├── test_ci_workflows.py         # CI workflow and packaging regression guards
│   ├── test_hygiene.py              # Removed-layer and dead-reference guards
│   ├── test_packaging_assets.py     # Guards against shipping/committing GGUF weights
│   ├── test_release_metadata.py     # Version, changelog, and publish-workflow guards
│   ├── test_sif_complete.py         # Core-module smoke checks
│   ├── test_version_identity.py     # Single-sourced version identity guards
│   └── test_windows_smoke_script.py # Windows smoke matcher tests
├── scripts/               # Doc generators, benchmark/eval builders, publish registry, Windows smoke
├── examples/              # Runnable quickstart example
├── docs/                  # Documentation (MkDocs source)
├── pyproject.toml         # Project configuration
├── uv.lock                # Frozen dependency lock used by CI
├── Makefile               # Convenience targets for common tasks
├── mkdocs.yml             # MkDocs site configuration
└── README.md              # Project readme
```

## Development Workflow

### 1. Create Branch

```bash
git checkout -b feature/my-feature
# or
git checkout -b fix/my-bugfix
```

### 2. Make Changes

Edit code following the style guidelines.

### 3. Run Tests

```bash
# Run all tests
pytest

# Run with an HTML coverage report (coverage is enabled by default)
pytest --cov-report=html

# Run specific test file
pytest tests/unit/test_collection.py

# Run with verbose output
pytest -v
```

Every pytest run collects coverage because the flags live in `addopts`; add `--no-cov` when iterating on a narrow slice (see [Coverage Requirements](#coverage-requirements)).

### 4. Check Code Quality

```bash
# Format code
ruff format .

# Lint code
ruff check .

# Type checking
ty check src/sif
```

### 5. Commit Changes

```bash
git add .
git commit -m "feat: add new feature"
```

Follow [Conventional Commits](https://www.conventionalcommits.org/):

- `feat:` New feature
- `fix:` Bug fix
- `docs:` Documentation
- `style:` Code style (formatting)
- `refactor:` Code refactoring
- `perf:` Performance improvement
- `test:` Tests
- `chore:` Maintenance

### 6. Push and Create PR

```bash
git push origin feature/my-feature
```

Create a pull request on GitHub.

## Code Style

### Formatting

We use Ruff for formatting:

```bash
# Format all files
ruff format .

# Check formatting
ruff format --check .
```

Configuration in `pyproject.toml`:

```toml
[tool.ruff]
line-length = 100
target-version = "py310"
```

### Linting

```bash
# Lint all files
ruff check .

# Fix auto-fixable issues
ruff check --fix .
```

The lint configuration selects pycodestyle, Pyflakes, isort, pydocstyle, pyupgrade, bugbear, simplify, mccabe, and related rule families, with `max-complexity = 10` and the Google docstring convention.

### Type Hints

All code must have type hints, checked with ty:

```python
from typing import Any

from sif.core.collection import Collection


class CollectionManager:
    def create_collection(
        self,
        name: str,
        description: str | None = None,
        paths: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> Collection:
        """Create a new collection."""
        ...
```

Use `list[str] | None` union syntax (available since Python 3.10), not `Optional[...]`.

### Docstrings

Use Google-style docstrings (enforced by Ruff's pydocstyle rules):

```python
def search(
    self,
    query: str,
    options: SearchOptions | None = None,
) -> list[SearchResult]:
    """Search using hybrid approach (BM25 + Vector + RRF).

    Args:
        query: Search query
        options: Search options

    Returns:
        Ranked list of search results
    """
```

## Testing

### Test Structure

```
tests/
├── conftest.py           # Shared fixtures and autouse hermeticity fixtures
├── unit/                 # Unit tests grouped by module area
│   ├── test_collection.py
│   ├── cli/
│   ├── config/
│   ├── core/
│   ├── database/
│   ├── db/
│   ├── embedding/
│   ├── indexing/
│   ├── inference/
│   ├── mcp/
│   ├── models/
│   ├── scripts/
│   ├── search/
│   └── utils/
├── integration/          # Cross-component and subprocess tests
│   ├── test_concurrency.py
│   ├── test_embed_idempotency.py
│   ├── test_incremental_equivalence.py
│   ├── test_search_correctness.py
│   ├── test_search_pipeline.py
│   └── ...               # Maintenance, metadata-filtering, watch, MCP, service, and two-writer subprocess tests
├── e2e/                  # End-to-end tests (placeholder — only __init__.py)
├── fixtures/bench/       # Benchmark corpus and query fixtures
├── support/              # Shared bench and eval helpers
├── test_docs.py                 # Documentation code-block validation
├── test_ci_workflows.py         # CI workflow and packaging regression guards
├── test_hygiene.py              # Removed-layer and dead-reference guards
├── test_packaging_assets.py     # Guards against shipping/committing GGUF weights
├── test_release_metadata.py     # Version, changelog, and publish-workflow guards
├── test_sif_complete.py         # Core-module smoke checks
├── test_version_identity.py     # Single-sourced version identity guards
└── test_windows_smoke_script.py # Windows smoke matcher tests
```

The suite currently holds 133 `test_*.py` modules: 113 under `tests/unit/`, 12 under
`tests/integration/`, and 8 at the `tests/` root. `pytest --collect-only -q --no-cov`
reports the current collection total (3,497 tests collected in an environment with all optional
extras installed at the time of writing; a `dev`-only virtualenv collects fewer — for example,
four modules under `tests/unit/mcp/` import `fastapi.testclient.TestClient`, which needs `httpx`);
see [Testing](testing.md) for the tier-by-tier breakdown. There is no shared factories module;
build related objects with the shared `sample_*` fixtures or a fixture local to the test module.

### Writing Tests

```python
# tests/unit/test_collection.py
import pytest

from sif.core.collection import Collection, CollectionManager

# MockCollectionRepository is defined inline in the real
# tests/unit/test_collection.py as an in-memory fake.


class TestCollection:
    def test_create_collection(self):
        collection = Collection(
            id="test-id",
            name="test-collection",
        )
        assert collection.name == "test-collection"

    def test_add_path(self):
        collection = Collection(id="test-id", name="test")
        collection.add_path("/path/to/docs")
        assert "/path/to/docs" in collection.paths


class TestCollectionManager:
    @pytest.fixture
    def manager(self):
        return CollectionManager(MockCollectionRepository())

    def test_create_collection(self, manager):
        collection = manager.create_collection(name="my-collection")

        assert collection.name == "my-collection"

    def test_create_duplicate_raises(self, manager):
        manager.create_collection(name="my-collection")

        with pytest.raises(ValueError, match="already exists"):
            manager.create_collection(name="my-collection")
```

When the collaborator is a protocol, prefer a spec'd mock over a hand-written fake — for example `MagicMock(spec=CollectionRepository)` in `tests/unit/core/test_collection_entity.py`.

### Fixtures

`tests/conftest.py` provides the shared fixtures used across the suite:

- Autouse hermeticity fixtures: `_hermetic_color_env`, `_hermetic_sif_logging`, `reset_identity_state`, `reset_context_cache` — scrub color-forcing environment variables, reset `sif` logger state, and clear embedder-identity/context-cache latches around every test.
- Path and file fixtures: `temp_dir`, `sample_markdown_file`, `sample_markdown_content`
- Database fixtures: `temp_db_path`, `db_connection`, `temp_db`
- Domain fixtures: `sample_collection_id`, `sample_document_id`, `sample_chunk_id`, `sample_collection`, `sample_collections`, `sample_document_metadata`, `sample_document`, `sample_documents`, `sample_chunk`, `sample_chunks`, `sample_context`
- Mock fixtures: `mock_embedder`, `mock_repository`, `mock_search_repository`, `mock_embedding_manager`
- Async fixture: `event_loop`
- Docs fixtures: `docs_test_db`, `docs_runner` (used by `test_docs.py`)

The module also exposes two plain helper functions, `create_test_document()` and
`create_test_collection()`, for constructing entities. Search-specific fixtures such as
`sample_search_options` (in `tests/unit/search/test_hybrid.py`) and `sample_search_results`
(in `tests/unit/search/test_rrf.py`) are local to the test modules that use them,
not part of `conftest.py`. See [Testing](testing.md) for the fixture catalogue.

### Running Tests

```bash
# Run all tests
pytest

# Run with an HTML coverage report
pytest --cov-report=html

# Run specific test
pytest tests/unit/test_collection.py::TestCollectionManager::test_create_collection

# Run a subset by directory
pytest tests/unit/
pytest tests/integration/
```

Because coverage flags are in `addopts`, every invocation collects coverage and enforces the 90% gate. Add `--no-cov` when running a narrow slice:

```bash
pytest tests/unit/test_collection.py --no-cov
```

### Test Selection

No custom pytest markers (`unit`, `integration`, `slow`) are registered in `pyproject.toml`
and none are used in the test suite — select tests by directory instead:

```bash
# Unit tests only
pytest tests/unit/

# Integration tests only
pytest tests/integration/
```

Built-in pytest markers such as `skip` are still available:

```python
import pytest

@pytest.mark.skip(reason="Not implemented")
def test_future_feature():
    pass
```

## Debugging

### Logging

The CLI derives its log level from its own flags in `src/sif/cli/main.py`; `--verbose` maps to DEBUG and `--quiet` to WARNING:

```bash
# DEBUG logging
sif --verbose search search "query"

# WARNING logging
sif --quiet search search "query"
```

From Python code, call the same helper:

```python
from sif.utils.logging import setup_logging

setup_logging("DEBUG")
```

`SIF_LOG_LEVEL` is read by the CLI when neither `--verbose` nor `--quiet` is given; `SIF_DEBUG` takes precedence over it, and the CLI flags win over both.

### IDE Setup

#### VS Code

Create `.vscode/launch.json` with:

```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Python: SIF CLI",
      "type": "python",
      "request": "launch",
      "module": "sif.cli.main",
      "args": ["search", "search", "python decorators"],
      "console": "integratedTerminal"
    },
    {
      "name": "Python: Current File",
      "type": "python",
      "request": "launch",
      "program": "${file}",
      "console": "integratedTerminal"
    }
  ]
}
```

#### PyCharm

1. Go to Run → Edit Configurations
2. Add new Python configuration
3. Set script path to `src/sif/cli/main.py`
4. Set parameters to your command arguments

### Profiling

```python
import cProfile
import pstats

profiler = cProfile.Profile()
profiler.enable()

# `pipeline` is a SearchPipeline built against an initialized Database
results = pipeline.search(query)

profiler.disable()
stats = pstats.Stats(profiler)
stats.sort_stats("cumulative")
stats.print_stats(20)
```

`SearchPipeline` lives in `src/sif/search/hybrid.py` and is what both the CLI and the MCP backend use for query routing, expansion, RRF, reranking, and snippets.

## Database Development

### Schema Changes

Runtime schema creation lives in `SchemaManager.create_all()` in `src/sif/database/schema.py`, which `Database.init_schema()` calls on first use. Add tables, indexes, FTS/vector DDL, or additive columns there:

- For a new column, follow `_add_column_if_missing` (see `collections.pre_update_cmd` at `src/sif/database/schema.py`), which checks `PRAGMA table_info` before altering the table so existing databases pick the column up in place.
- For data rewrites, follow `_migrate_path_contexts()`, which moves `path_contexts` rows into `contexts` inside a SAVEPOINT.
- Update the schema tests under `tests/unit/database/` (`test_schema.py`).

`Database.reset()` drops and recreates the schema when you need a clean local index.

### Testing with Real Data

```bash
# Use test database
export SIF_DB_PATH=./test.db

# Add test data as a collection, then index and embed it
sif collection add ./test-data --name test
sif index update
sif index embed

# Run queries
sif search search "test query"
```

## Adding New Features

### New Search Strategy

1. Add a searcher module under `src/sif/search/` that takes a `sqlite3.Connection` (plus any embedder it needs) and exposes a `search` method returning `list[SearchResult]`. Use the `SearchOptions` and `SearchResult` dataclasses from `sif.core.models` — they are the types the live searchers accept and return:

```python
# src/sif/search/custom.py
import sqlite3

from sif.core.models import SearchOptions, SearchResult


class CustomSearcher:
    def __init__(self, db: sqlite3.Connection) -> None:
        self.db = db

    def search(
        self,
        query: str,
        options: SearchOptions | None = None,
    ) -> list[SearchResult]:
        """Execute the custom search and return ranked results."""
        ...
```

2. Add tests in `tests/unit/search/`.

3. Wire it into the live search path in `src/sif/search/hybrid.py`: construct it in `HybridSearcher` and fuse its results, or route a new query prefix from `SearchPipeline.search()`. The CLI (`src/sif/cli/commands/search.py`) and MCP backend (`src/sif/mcp/backend.py`) both construct `SearchPipeline`, so wiring it there covers both front ends.

### New CLI Command

1. Create the command in `src/sif/cli/commands/`:

```python
# src/sif/cli/commands/custom.py
import click


@click.command(name="custom")
@click.argument("input")
def custom_command(input: str) -> None:
    """Custom command description."""
    click.echo(f"Processing: {input}")
```

2. Add the import alongside the other deferred imports in `src/sif/cli/main.py` (the import block sits directly after the `cli` group definition to avoid circular imports) and register it:

```python
from sif.cli.commands.custom import custom_command  # noqa: E402

cli.add_command(custom_command)
```

3. Add tests under `tests/unit/cli/` and regenerate `docs/cli-reference.md` with `make docs-generate`.

### New Model

Pydantic boundary schemas live in `src/sif/models/`; domain entities and protocols live in `src/sif/core/`.

1. Create the Pydantic model in `src/sif/models/`:

```python
# src/sif/models/custom.py
from pydantic import BaseModel, Field


class CustomModel(BaseModel):
    name: str = Field(..., min_length=1)
    value: int = Field(0, ge=0)
```

2. Add a corresponding domain entity in `src/sif/core/` if the model needs behavior (see `Collection` and `CollectionManager` in `src/sif/core/collection.py`).

3. If the model is persisted, add the schema to `SchemaManager` (see [Database Development](#database-development)) and a repository in `src/sif/database/repositories.py`.

## Release Process

1. **Bump the version.** Update `__version__` in `src/sif/_version.py` to the new version. It is the single version literal: packaging, `sif.__version__`, `sif.cli.__version__`, `APP_VERSION`, and the MCP `serverInfo` version all derive from it.

2. **Update the changelog.** Add the release section and its compare/release links in `docs/changelog.md`.

3. **Run the Windows degradation smoke.** On a clean checkout of the release commit, run `make windows-smoke` against the Windows host (hc remote yoga) and record the tested HEAD that the script prints. The target prints HEAD and status (the script refuses a dirty tree), installs Python `YOGA_PYTHON` on the host, syncs the frozen `dev` environment with `uv sync --frozen --extra dev`, then runs `scripts/windows_smoke.py` over `hc exec --on yoga`; it accepts `YOGA_DIR` / `YOGA_PYTHON` overrides when the checkout path or interpreter differs. It asserts only the documented degradations (fcntl lock warning, missing-root "all documents preserved" guard, and POSIX fork/service refusals); it is not a claim of full Windows support, which remains deferred. This is an on-demand, pre-release step only — never a per-PR or scheduled job. The `hc` CLI and the `yoga` remote host are configured on the maintainer's machine and are not defined in this repository; the target defaults `YOGA_DIR` to `D:\Github\SIF`.

4. **Commit and confirm CI.** Commit the release changes and confirm the Test Matrix is green on that commit: all six py3.11–3.13 × ubuntu/macos cells plus the lint job.

5. **Tag the release.** Create and push an annotated tag (tags use the `vX.Y[.Z]` form), for example:

```bash
git tag -a v1.2.5 -m "Release version 1.2.5"
git push origin v1.2.5
```

6. **Let the Publish workflow release it.** The `Publish` workflow is triggered by the `v*` tag. It builds the distributions once, checks the metadata, uploads the built artifact, and then publishes it to TestPyPI first and PyPI second through trusted publishing (GitHub OIDC environments `testpypi` and `pypi`) with PEP 740 attestations. There is no manual upload step and no API token. The build job fails before building if the tag does not exactly equal `v` + the `src/sif/_version.py` literal.

7. **Verify the release.** Confirm the published version through the PyPI JSON API, check the attestation, and install into a scratch virtual environment:

```bash
curl -s https://pypi.org/pypi/docsif/1.2.5/json | python -c "import json, sys; print(json.load(sys.stdin)['info']['version'])"

uvx pypi-attestations verify pypi \
  --repository https://github.com/zhangtaolab/SIF \
  pypi:docsif-1.2.5-py3-none-any.whl

python -m venv /tmp/sif-release-venv
uv pip install --python /tmp/sif-release-venv/bin/python docsif==1.2.5
```

TestPyPI installs do not mirror dependencies, so add `--extra-index-url https://pypi.org/simple` when testing the TestPyPI artifact.

## Troubleshooting

### Common Issues

**Import errors:**
```bash
# Reinstall in development mode
pip install -e ".[dev]"
```

**Test failures:**
```bash
# Clear pytest cache
pytest --cache-clear

# Run with a fresh database
rm test.db
pytest
```

**Type checking errors:**
```bash
# Re-run the type checker directly
ty check src/sif

# Point ty at the project virtual environment if imports are unresolved
ty check --python .venv/bin/python src/sif
```

## Resources

- [Python Documentation](https://docs.python.org/3/)
- [Click Documentation](https://click.palletsprojects.com/)
- [Pydantic Documentation](https://docs.pydantic.dev/)
- [Pytest Documentation](https://docs.pytest.org/)
- [Ruff Documentation](https://docs.astral.sh/ruff/)

## Getting Help

- GitHub Issues: [github.com/zhangtaolab/sif/issues](https://github.com/zhangtaolab/sif/issues)
- Discussions: [github.com/zhangtaolab/sif/discussions](https://github.com/zhangtaolab/sif/discussions)

## Build Commands

The [Makefile](../Makefile) defines convenience targets for every common development task. Run `make help` to see the common targets from the command line; it does not list every target. The `.PHONY` line at the top of the Makefile enumerates every declared target.

### Installation and Setup

| Command | Description |
|---------|-------------|
| `make install` | Install the package with basic dependencies (`pip install -e .`) |
| `make install-dev` | Install with development dependencies (`pip install -e ".[dev]"`) |
| `make install-all` | Install with all optional dependencies (`pip install -e ".[dev,all]"`) |
| `make dev-setup` | Alias for `make install-dev` |
| `make update-deps` | Upgrade pip and reinstall all dependencies |

### Testing and Quality

| Command | Description |
|---------|-------------|
| `make test` | Run tests with coverage (terminal, HTML, and XML reports) |
| `make test-verbose` | Run tests verbosely (`pytest -vvs --tb=short`) with coverage |
| `make test-fast` | Run tests stopping at the first failure (`pytest -x -q`); coverage is still collected via `addopts` — the speed comes from `-x` and `-q`, not from skipping coverage |
| `make lint` | Run the ruff linter (`ruff check .`) |
| `make lint-fix` | Lint and auto-fix (`ruff check --fix .`) |
| `make format` | Format code with ruff (`ruff format .`) |
| `make format-check` | Check formatting without modifying files |
| `make typecheck` | Type check with ty (`ty check src/sif`) |
| `make coverage` | Generate an HTML coverage report at `htmlcov/index.html` |
| `make security` | Run a bandit security scan (`bandit -r src/sif -c pyproject.toml`) |
| `make windows-smoke` | Run the on-demand Windows degradation smoke on the hc yoga host (`scripts/windows_smoke.py`) |

### Build and Maintenance

| Command | Description |
|---------|-------------|
| `make build` | Build the sdist and wheel (`python -m build`); runs `check-wheel-contents` and `twine check` when installed, and skips them with a message otherwise |
| `make clean` | Remove build artifacts, caches, and coverage output |
| `make clean-all` | `make clean` plus removal of `venv/` and `.venv/` |
| `make docs` | Placeholder — prints "Documentation build not yet configured" |
| `make docs-test` | Run the documentation validation tests (`pytest tests/test_docs.py -v --no-cov`) |
| `make docs-generate` | Regenerate `docs/cli-reference.md` and `docs/configuration.md` from source |
| `make all` | Run `lint`, `typecheck`, and `test` |
| `make ci` | Run all CI checks locally: `format-check`, `lint`, `typecheck`, `security`, `test` |
| `make dev-check` | Format, lint with auto-fix, then type check |
| `make info` | Print the Python version and installed tool versions |

The `security` target requires `bandit`, and `make build` requires `build`; none of these are included in the `[dev]` extras, so install them separately when needed. `check-wheel-contents` and `twine` are optional — `make build` skips them with a message when they are missing.

`make ci` runs the same ruff, format, type, and pytest gates as CI, plus bandit; CI does not run bandit and executes the suite through `uv run --frozen pytest`.

## Continuous Integration

Three GitHub Actions workflows live in `.github/workflows/`:

| Workflow | File | Trigger | What it runs |
|----------|------|---------|--------------|
| Test Matrix | `test-matrix.yml` | Every branch push and every pull request | Six test cells (Python 3.11–3.13 × `ubuntu-latest` / `macos-latest`) run `uv sync --frozen --extra dev --extra embed` and then `env -u FORCE_COLOR NO_COLOR=1 uv run --frozen pytest` (the suite is color-environment hermetic, so CI strips color-forcing variables before running it); a separate Python 3.12 lint job runs `ruff check src tests`, `ruff format --check src tests`, and `ty check src/sif` |
| Docs Validation | `docs.yml` | Pull requests touching `docs/**`, `README.md`, `src/sif/cli/**`, `src/sif/config/**`, `scripts/generate_cli_ref.py`, `scripts/generate_config_ref.py`, or `tests/test_docs.py`; pushes to `main` | Runs `pytest tests/test_docs.py -v --no-cov`, regenerates `docs/cli-reference.md` and `docs/configuration.md`, and fails on any diff |
| Publish | `publish.yml` | Pushes of `v*` tags | Verifies the tag matches `src/sif/_version.py`, builds and checks the distributions once, uploads the `dist` artifact, then publishes to TestPyPI first and PyPI second via trusted publishing (see [Release Process](#release-process)) |

No Windows runner is in the matrix. Windows behavior is checked only by the on-demand
`make windows-smoke` step before a release; full Windows support is deferred. There is also
no scheduled workflow and no bandit job in CI.

## Branch Conventions

- The default branch is `main`: `origin/HEAD` points to `origin/main`, and pull requests are opened against it.
- A `dev` branch carries in-progress work before it lands on `main`.
- Name feature branches `feature/<short-description>` and bug fix branches `fix/<short-description>`, as shown in [Development Workflow](#development-workflow). No additional convention is formally documented.

## PR Process

- Push your branch and open the pull request against `main` on GitHub. There is no `.github/PULL_REQUEST_TEMPLATE.md`; follow the description template in [Contributing](contributing.md) (Description, Type of Change, Testing, Checklist).
- Before requesting review, the [Contributing](contributing.md) checklist expects: `pytest` passes, `ruff format src tests` applied, `ruff check src tests` clean, `ty check src/sif` passes, `make ci` passes (`bandit` is not in the `[dev]` extras, so install it separately), documentation updated, reference docs regenerated with `make docs-generate` when CLI commands or configuration settings changed, and `docs/changelog.md` updated.
- Commit messages follow Conventional Commits, as described in Commit Changes above.
- PR CI runs the full Test Matrix on every push and pull request: the six py3.11–3.13 × ubuntu/macos cells run the complete pytest suite (with the 90% coverage gate), and the lint job runs `ruff check src tests`, `ruff format --check src tests`, and `ty check src/sif`. The separate "Docs Validation" workflow runs `pytest tests/test_docs.py` and regenerates `docs/cli-reference.md` and `docs/configuration.md` whenever a PR touches `docs/**`, `README.md`, `src/sif/cli/**`, `src/sif/config/**`, `scripts/generate_cli_ref.py`, `scripts/generate_config_ref.py`, or `tests/test_docs.py` — it fails if the committed reference docs are stale. That workflow also runs on pushes to `main`. No CI job runs bandit, so run `make ci` locally before pushing.
- Review turnaround is not documented; maintainers triage pull requests on GitHub. Respond to comments and push follow-up commits to the same branch.

## Coverage Requirements

`pyproject.toml` enforces a coverage minimum on every pytest run:

- `[tool.pytest.ini_options]` sets `addopts = "--cov=src/sif --cov-report=term-missing --cov-report=html --cov-report=xml"`, so coverage is collected on every invocation.
- `[tool.coverage.report]` sets `fail_under = 90`: pytest-cov fails the run when total coverage of `src/sif` falls below 90%.

Because the coverage flags live in `addopts`, they apply to the Makefile targets too — `make test-fast` runs `pytest -x -q`, which still collects coverage. The gate measures coverage across all of `src/sif`, not just the code under test, so a subset run fails even when all of its tests pass:

```bash
# Every test in the file passes, but the run still fails the gate:
pytest tests/unit/test_collection.py -q
# FAIL Required test coverage of 90.0% not reached.
```

CI's Test Matrix runs the full suite in every cell, so the same gate applies on all six
py3.11–3.13 × ubuntu/macos combinations.

Append `--no-cov` when iterating on a narrow slice of the suite:

```bash
# Run one file without the coverage gate
pytest tests/unit/test_collection.py --no-cov

# Fast loop on a single test
pytest tests/unit/search/test_bm25.py::TestBM25Searcher::test_search_executes_fts_query --no-cov
```

Before pushing, run the full suite (`pytest` or `make test`) so the 90% gate is evaluated over real totals. See [Testing](testing.md) for the suite layout and shared fixtures.

## Generated Documentation

Some documentation files are generated from source — edit the source, then regenerate; never edit the generated files by hand.

| File | Generated by | How to refresh |
|------|--------------|----------------|
| `docs/cli-reference.md` | `scripts/generate_cli_ref.py` (Click introspection) | `make docs-generate` |
| `docs/configuration.md` | `scripts/generate_config_ref.py` (Pydantic Settings introspection) | `make docs-generate` |
| Mermaid package diagram in `docs/architecture.md` | `scripts/generate_arch_diagram.py` (source import scan) | Run `python scripts/generate_arch_diagram.py` and replace the diagram block with the printed output |

The "Docs Validation" workflow (`.github/workflows/docs.yml`) regenerates `docs/cli-reference.md` and `docs/configuration.md` on every PR that touches `docs/**`, `README.md`, `src/sif/cli/**`, `src/sif/config/**`, `scripts/generate_cli_ref.py`, `scripts/generate_config_ref.py`, or `tests/test_docs.py` (and on pushes to `main`), then fails on any diff (`git diff --exit-code`). After changing the CLI or settings, run `make docs-generate` and commit the regenerated docs together with the code change. The architecture diagram script is not wired into `make docs-generate` or CI — regenerate it manually when package-level dependencies change.

### Documentation Tests

`make docs-test` (`pytest tests/test_docs.py -v --no-cov`) validates the code blocks in `README.md`, `docs/index.md`, `docs/cli-reference.md`, `docs/configuration.md`, `docs/quickstart.md`, `docs/mcp-server.md`, `docs/search-algorithms.md`, `docs/benchmarking.md`, `docs/architecture.md`, `docs/models.md`, `docs/installation.md`, `docs/migration.md`, and `docs/machine-migration.md` (`DOCS_FILES` in `tests/test_docs.py`):

- JSON blocks must parse, and JSON output examples must contain the expected keys.
- Python blocks must be syntactically valid.
- Every `sif` command in shell blocks must exist in the live Click tree — removed or renamed commands fail the suite.
- Stale content is rejected: removed commands (for example `sif collection create`), outdated default model names, and bare `sif search <query>` (use `sif search search`, `sif search query`, or `sif search vsearch`).

This file, `testing.md`, and `contributing.md` are not in the validated set.

### Documentation Site

Docs are wired for MkDocs with the Material theme (`mkdocs.yml`, source directory `docs/`), and every page under `docs/` except `benchmarking.md` and `migration.md` is already listed in the `nav` mapping. When you add a page under `docs/`, also list it in that `nav` mapping so it appears in the site navigation. There is no configured site build yet — `make docs` prints "Documentation build not yet configured" — and the MkDocs toolchain is not part of any dependency extras in `pyproject.toml` (`mkdocs`, `mkdocs-material`, the `minify` plugin, and the `mike` version provider all have to be installed separately to build the site locally).

`mkdocs.yml` also points at two assets that are not in the repository — `docs/stylesheets/extra.css` and `docs/javascripts/tablesort.js` — so a local `mkdocs build` needs those files created before it will render cleanly. The published site at `sif.readthedocs.io` is built outside this repository; no CI workflow builds or deploys it.

## Related Documentation

- [Contributing](contributing.md) - Contribution guidelines
- [Testing](testing.md) - Test suite layout, fixtures, and coverage
- [Architecture](architecture.md) - System architecture
- [API Reference](api-reference.md) - Python API
