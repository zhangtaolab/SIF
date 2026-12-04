<!-- generated-by: gsd-doc-writer -->
<!-- mcp-name: io.github.zhangtaolab/sif -->
# SIF

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)

**SIF** = **S**earch / **I**ndex / **F**ind

SIF is a local hybrid search engine for personal knowledge bases. It indexes Markdown notes and documents, combining BM25 keyword search, semantic vector search, and hybrid ranking behind both a `sif` CLI and a Model Context Protocol (MCP) server. All data stays on your machine in local SQLite databases: a main index database plus a separate embedding cache database (enabled by default).

## Features

- **Full-Text Search**: BM25 ranking via SQLite FTS5
- **Semantic Search**: Vector similarity using sqlite-vec and configurable embeddings
- **Hybrid Search**: Combines BM25 and vector search with weighted RRF fusion
- **Metadata Filtering**: Filter results on indexed frontmatter fields with `--filter`, and inspect filterable keys and value windows with `sif collection metadata`
- **Query Expansion**: Embedding-based pseudo-relevance feedback in hybrid search
- **Anchor Expansion (experimental, opt-in)**: the `anchor:` prefix or `--anchor` flag widens BM25 recall with a few related terms; deterministic zero-model rules by default, with explicit local GGUF or OpenAI-compatible LLM generators as opt-ins
- **Reranking (opt-in)**: Qwen3-Reranker, a sentence-transformers cross-encoder, or a llama.cpp GGUF reranker via `--rerank` or `SIF_RERANK_ENABLED=1`
- **MCP Server**: Model Context Protocol support for AI assistants, built on the official Python MCP SDK v2 (stdio, HTTP, and a background daemon), with seven read-only tools: `query`, `get`, `multi_get`, `status`, `metadata`, `lex_search`, `vec_search`
- **Live Indexing**: `sif watch` keeps the index fresh as files change (foreground, detached daemon, or launchd/systemd service; BM25-only by default, with `--embed` to also write vectors)
- **Query Suggestions**: Prefix completions, did-you-mean rewrites, and local query history via `sif suggest`
- **Benchmarking**: `sif bench` evaluates search quality against a fixture and can sweep fusion settings; `sif eval --personal` measures quality on your own indexed corpus and can compare against a saved run with paired deltas
- **Python API**: Use the search strategies as a library from your own Python code
- **Local-First**: All data stays on your machine
- **Multiple Backends**: sentence-transformers, llama-cpp-python (GGUF), OpenAI-compatible API, ModelScope

## Visual Overview

Both diagrams are animated SVGs that follow the reader's colour scheme. Step-by-step walkthroughs with narration: [feature map](.archify/tree-sif-features-20261204-084856/sif-features.walkthrough.html) and [search request flow](.archify/workflow-sif-search-20261204-084856/sif-search-flow.stage.html).

### Feature map

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".archify/tree-sif-features-20261204-084856/sif-features-dark.svg">
  <img alt="SIF feature map" src=".archify/tree-sif-features-20261204-084856/sif-features-light.svg">
</picture>

SIF exposes one local engine through a CLI and an MCP server. Search combines BM25, vector retrieval, and RRF hybrid fusion; the experimental anchor arm adds opt-in LLM expansion (deterministic rules by default, local GGUF or OpenAI-compatible generators on request). Indexes, embeddings, and LLM caches are SQLite files on the machine.

### Search request flow

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".archify/workflow-sif-search-20261204-084856/sif-search-flow-dark.svg">
  <img alt="SIF search request flow" src=".archify/workflow-sif-search-20261204-084856/sif-search-flow-light.svg">
</picture>

A query is routed by prefix to BM25, vector, anchor, or hybrid. The default hybrid path fuses both legs with RRF and applies reranking only when requested; the anchor route stays a pure BM25 single leg and falls back to rule anchors when a generator is unavailable.

## Installation

SIF is distributed on PyPI as `docsif`; the installed command is `sif`. Python 3.11 or newer is required, and the recommended installer is [uv](https://docs.astral.sh/uv/) 0.9.19 or newer. See the [Installation Guide](docs/installation.md) for llama-cpp backend wheels, the full degradation matrix, and client configuration.

<!-- VERIFY: docsif is published on PyPI and the embed, openai, and all extras resolve there -->

Linux and macOS are fully supported. Windows is degradation-only: foreground `sif watch`, MCP stdio and HTTP, and CLI search and indexing work; detached watch and service installs are refused with a clear message, while POSIX index locking degrades to a warning and indexing runs unlocked (WAL + busy_timeout still protect database integrity). See the [Installation Guide](docs/installation.md#windows) for details.

### Recommended: uv tool install

```bash
# Embedding stack: hybrid and vector search (primary install)

# Linux with an NVIDIA GPU (recommended): uv selects the CUDA build for the driver
uv tool install --torch-backend=auto 'docsif[embed]'

# Linux CPU-only: CPU wheels, no CUDA stack
uv tool install --torch-backend=cpu 'docsif[embed]'

# macOS: no backend flag; the macOS wheel includes MPS
uv tool install 'docsif[embed]'
```

`uv tool install` keeps SIF in an isolated environment and puts the `sif`
command on PATH. `--torch-backend` is supported by `uv tool` and `uvx` from uv
0.9.19 onward, and `UV_TORCH_BACKEND` is the equivalent environment variable.
Without a flag, Linux resolves PyPI's CUDA-enabled `torch` wheel and pulls the
full CUDA stack; `auto` matches the wheel to the driver, and `cpu` installs
CPU-only wheels.

<!-- VERIFY: the --torch-backend auto/cpu/macOS matrix was manually verified on Linux (uv 0.13.8, torch 2.15.0) and by uv target resolution for macOS arm64; it is not CI-proven -->

To upgrade or reinstall an existing tool install:

```bash
uv tool upgrade docsif
uv tool install --force 'docsif[embed]'
```

The base install is BM25-only (keyword search, retrieval, status, metadata,
and the MCP server); it skips the torch/embedding stack:

```bash
uv tool install docsif
```

The `all` extra adds GGUF (llama-cpp-python) and OpenAI-compatible backends:

```bash
uv tool install --python 3.12 'docsif[all]'
```

### One-off runs: uvx

```bash
uvx --from 'docsif[embed]' sif --help
```

### With pip

pip cannot auto-detect your GPU, so pick the torch index URL that matches your
driver before installing SIF:

```bash
# Linux CPU-only
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install "docsif[embed]"

# Linux with an NVIDIA GPU (CUDA 13.2 wheels; match the tag to your driver)
pip install torch --index-url https://download.pytorch.org/whl/cu132
pip install "docsif[embed]"

# macOS: no torch pre-install; the macOS wheel includes MPS
pip install "docsif[embed]"

# BM25-only base install
pip install docsif

# Every backend, including llama-cpp-python (GGUF) and OpenAI-compatible APIs
pip install "docsif[all]"
```

### From Source

```bash
git clone https://github.com/zhangtaolab/sif.git
cd sif
pip install -e ".[dev]"
```

### Using pipx

```bash
pipx install docsif
```

## Quick Start

1. Install SIF with an embedding backend:

   ```bash
   uv tool install 'docsif[embed]'
   ```

2. Add a collection pointing at your notes (replace `~/Documents/notes` with a directory that exists):

   ```bash
   sif collection add ~/Documents/notes --name my-notes
   ```

3. Index the collection and generate chunk embeddings for semantic search:

   ```bash
   sif index update --collection my-notes
   sif index embed --collection my-notes
   ```

4. Search:

   ```bash
   sif search query "python decorators"
   ```

BM25-only search works on the base install without an embedding backend:

```bash
sif search search "python decorators"
```

## Usage

### Collection Management

```bash
# List all collections
sif collection list

# Add a new collection
sif collection add ~/Work/docs --name work-docs --description "Work documentation"

# Show collection details
sif collection show my-notes

# Rename a collection
sif collection rename my-notes personal-notes

# Set a pre-index shell command that runs before each update, or clear it
sif collection update-cmd my-notes --cmd "git pull"
sif collection update-cmd my-notes --clear

# Delete a collection
sif collection remove old-collection --yes
```

Collections added with `--no-default` are excluded from default searches; use `sif collection enable`/`sif collection disable` (or the equivalent `include`/`exclude`) to toggle that behavior later.

### Context Management

Add descriptive context to improve search relevance. The supported context types are `path`, `collection`, and `global`:

```bash
# Add context to a collection
sif context add collection my-notes "These are my personal notes about programming and technology."

# Add global context
sif context add global global "I am a software engineer interested in Python and machine learning."

# List all context
sif context list

# Remove orphaned path contexts whose files are no longer indexed
sif context prune
```

### Indexing

```bash
# Update the index
sif index update --collection my-notes

# Force full reindex
sif index update --collection my-notes --force

# Show indexing status (documents, chunks, watch state, vector lag)
sif status

# `sif index status` is an alias for `sif status`
sif index status
```

Vector search also needs chunk embeddings, generated separately with `sif index embed` (see [More CLI Commands](#more-cli-commands)).

### Search

```bash
# Hybrid search: BM25 + vector + optional reranking
sif search query "python decorators"

# Search in a specific collection
sif search query "python decorators" -c my-notes

# BM25 keyword search (works without embeddings)
sif search search "python decorators"

# Vector similarity search (run sif index embed first)
sif search vsearch "functions that wrap other functions" -c my-notes

# Limit results
sif search query "python decorators" --limit 20

# Paginate, or return one row per matched chunk
sif search query "python decorators" --offset 10
sif search query "python decorators" --per-chunk

# Filter on indexed frontmatter metadata
sif search query "release checklist" --filter '{"operator": "eq", "field": "status", "value": "done"}'

# Enable reranking for this query (requires the embed or all extra)
sif search query "python decorators" --rerank

# Show score breakdowns across pipeline stages
sif search query "AI" --explain

# Experimental: widen BM25 recall with anchors (off by default)
sif search query "anchor:python decorators"
sif search query "python decorators" --anchor
```

The `anchor:` prefix and `--anchor` flag are equivalent; without either, queries behave exactly as before. See [Anchor Expansion](#anchor-expansion-experimental-opt-in) for the backends and the opt-in LLM generators.

`--json` is available on all three search subcommands. The CSV, Markdown, XML, and file-list output flags are available on the `search` and `query` subcommands, but not on `vsearch`.

### Live Indexing

`sif watch` updates the index as files change. It is BM25-only by default; pass `--embed` to also write vectors for changed documents (set `SIF_WATCH_UPDATE_DEPTH=embed` to change the default, and `--no-embed` to override it for one run).

```bash
# Watch all default collections in the foreground
sif watch

# Watch specific collections and update vectors too
sif watch -c my-notes --embed

# Run as a detached background daemon, then stop it
sif watch --detach
sif watch --stop

# Install as a launchd LaunchAgent (macOS) or systemd user unit (Linux)
sif watch --install-service

# Stop and remove the installed service
sif watch --uninstall-service
```

### Query Suggestions

```bash
# Prefix completions, did-you-mean rewrites, and query history
sif suggest "python dec"

# Machine-readable output
sif suggest "python dec" --json

# Cap entries per section (default 5)
sif suggest "python dec" --limit 3

# Delete the locally recorded query history
sif suggest --clear-history
```

### MCP Server

SIF ships a Claude Code plugin at the repository root; its `.mcp.json` starts
the installed `sif` command (`sif mcp stdio`). Install SIF first (see
[Installation](#installation)), then install the plugin in Claude Code:

```text
/plugin install sif --marketplace zhangtaolab/SIF
```

The server provides seven read-only tools: `query`, `get`, `multi_get`,
`status`, `metadata`, `lex_search`, and `vec_search`, with citation-grade
`structuredContent` (`doc_id`, path, line range, content hash, snippet, and
staleness). Three skills ship with the plugin: `sif-search` (hybrid, BM25, or
vector queries), `sif-get` (retrieval by path, document ID, or glob), and
`sif-cite`, which encodes the search → `get` → cite workflow: never cite a
snippet alone.

Set `SIF_MCP_WATCH=1` to run an embedded index watcher inside the server so
assistant queries hit a fresh index. It is BM25-only by design and applies to
both transports.

A pre-existing manual `sif` MCP entry duplicates the plugin-provided server
until it is removed — keep one registration.

Run the server directly when not using the plugin:

```bash
# Start with stdio transport (used by the plugin)
sif mcp stdio

# Start with HTTP transport
sif mcp http --host 127.0.0.1 --port 8080

# Run the HTTP server as a background daemon
sif mcp daemon

# Stop the background daemon
sif mcp daemon --stop
```

The HTTP transport serves the Streamable HTTP endpoint at `/mcp` (POST and SSE
GET) and a health check at `/health`.

Zero-install fallback (BM25-only; the plugin cache supplies the package):

```bash
uvx --from ${CLAUDE_PLUGIN_ROOT} sif mcp stdio
```

Configure in Claude Desktop or another host without plugin support:

```json
{
  "mcpServers": {
    "sif": {
      "command": "sif",
      "args": ["mcp", "stdio"]
    }
  }
}
```

### MCP Registry

SIF is listed in the official MCP Registry as `io.github.zhangtaolab/sif`. The
listing resolves to the [PyPI package `docsif`](https://pypi.org/project/docsif/)
over **stdio** transport (`sif mcp stdio`), so a Registry-aware host installs
the published package and starts the same server the plugin uses.

<!-- VERIFY: the MCP Registry lists io.github.zhangtaolab/sif at the current release version -->

The listing is scripted and re-runnable. `scripts/publish_registry.py --check`
is the read-only preflight: it verifies the README `mcp-name` marker, that PyPI
serves the version declared in `src/sif/_version.py`, that `server.json` agrees
on name, package, and version, and that the Registry is reachable. The
maintainer publishes with:

```bash
# One-time device-flow authorization; credentials never touch the repo
mcp-publisher login github
python scripts/publish_registry.py --publish
```

`--publish` runs the same preflight first. If the Registry already lists this
name+version it prints `already listed` and exits 0 without invoking
`mcp-publisher` — the Registry rejects duplicate name+version, so the script
owns idempotency. After a future release bumps `src/sif/_version.py`, update
`server.json` and re-run `--check` then `--publish` to advance the listed
version.

## Configuration

SIF can be configured via environment variables or a `.env` file. All variables use the `SIF_` prefix; a copyable template is at [`.env.example`](.env.example).

```bash
# Database location (default: platform data dir, e.g. ~/.local/share/sif/sif.db
# on Linux or ~/Library/Application Support/sif/sif.db on macOS)
SIF_DB_PATH=~/.local/share/sif/sif.db

# Embedding model and backend
SIF_MODEL_NAME=Qwen/Qwen3-Embedding-0.6B
SIF_MODEL_TYPE=modelscope
SIF_MODEL_PATH=~/models/embedding.gguf
SIF_EMBEDDING_DIM=1024

# Chunking settings
SIF_CHUNK_SIZE=512
SIF_CHUNK_OVERLAP=128

# Search tuning
SIF_RRF_K=60
SIF_BM25_WEIGHT=1.0
SIF_VECTOR_WEIGHT=1.0
SIF_RERANK_ENABLED=0

# Experimental anchor arm (off by default; rules needs no model)
SIF_ANCHOR_BACKEND=rules          # rules | gguf | openai
# SIF_ANCHOR_MODEL_PATH=/abs/path/anchor.gguf   # gguf backend
# SIF_ANCHOR_API_BASE=https://your-endpoint/v1  # openai backend; query text leaves the machine
# SIF_ANCHOR_API_MODEL=your-model               # openai backend
# SIF_ANCHOR_API_KEY=your-key                   # optional

# Logging
SIF_LOG_LEVEL=INFO

# MCP server
SIF_MCP_HOST=127.0.0.1
SIF_MCP_PORT=8080
SIF_MCP_WATCH=0
```

See [Configuration](docs/configuration.md) for the full settings reference, including watch, reranker, and pre-search refresh options.

## Architecture

SIF follows a layered architecture with clean separation of concerns:

```
┌─────────────────────────────────────────────────────────────┐
│                      Presentation Layer                      │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │     CLI      │  │  MCP Server  │  │  API (Future)    │  │
│  └──────────────┘  └──────────────┘  └──────────────────┘  │
├─────────────────────────────────────────────────────────────┤
│                      Application Layer                       │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │   Collection │  │    Index     │  │     Search       │  │
│  │   Manager    │  │   Service    │  │    Service       │  │
│  └──────────────┘  └──────────────┘  └──────────────────┘  │
├─────────────────────────────────────────────────────────────┤
│                      Domain Layer                            │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │  Collection  │  │   Document   │  │     Context      │  │
│  │   Entity     │  │   Entity     │  │     Entity       │  │
│  └──────────────┘  └──────────────┘  └──────────────────┘  │
├─────────────────────────────────────────────────────────────┤
│                      Infrastructure Layer                    │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │  Repository  │  │   Embedding  │  │    Database      │  │
│  │  (SQLite)    │  │    Model     │  │   Connection     │  │
│  └──────────────┘  └──────────────┘  └──────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

See [docs/architecture.md](docs/architecture.md) for detailed architecture documentation.

> **Note:** SIF can also be read as **Semantic Intelligence Framework** — reflecting its use of semantic embeddings and AI-assisted retrieval.

## Documentation

- [Installation Guide](docs/installation.md) - Detailed installation instructions
- [Configuration](docs/configuration.md) - Configuration options
- [Quick Start](docs/quickstart.md) - Get started quickly
- [CLI Reference](docs/cli-reference.md) - Complete CLI documentation
- [API Reference](docs/api-reference.md) - Python API documentation
- [Architecture](docs/architecture.md) - System architecture
- [MCP Server](docs/mcp-server.md) - MCP server documentation
- [Search Algorithms](docs/search-algorithms.md) - Search algorithm details
- [Accelerators](docs/accelerators.md) - CUDA, Metal/MPS, and NPU/XPU support
- [Anchor Models and Evaluation](docs/anchor-models-and-evaluation.md) - Rule-vs-anchor evidence and generator selection
- [Anchor Generator Validation](docs/anchor-generator-validation.md) - Real GGUF anchor-generator run and limitations
- [Benchmarking](docs/benchmarking.md) - Search quality evaluation and fusion sweeps
- [Data Models](docs/models.md) - Domain model reference
- [Development Guide](docs/development.md) - Development setup
- [Testing](docs/testing.md) - Test suite layout and conventions
- [Contributing](docs/contributing.md) - Contribution guidelines
- [Migration Guide](docs/migration.md) - Breaking changes from DocSift to SIF
- [Machine Migration](docs/machine-migration.md) - Move an index and caches to another machine
- [Changelog](docs/changelog.md) - Release history

## Search Algorithms

### BM25 (Full-Text Search)

BM25 is a probabilistic ranking function that scores documents based on term frequency and inverse document frequency.

**Parameters:** BM25 tuning uses SQLite FTS5's built-in defaults (`k1` = 1.2, `b` = 0.75); SIF does not expose them as configuration. See [Search Algorithms](docs/search-algorithms.md) for details.

### Vector Search

Vector search uses embeddings to find semantically similar documents, even if they don't share exact keywords. Document chunks are embedded by `sif index embed` and stored in a sqlite-vec virtual table.

**Supported Models:**
- Sentence Transformers
- GGUF models via llama-cpp-python
- OpenAI-compatible API
- ModelScope Hub

### Hybrid Search

Hybrid search combines BM25 and vector results using weighted Reciprocal Rank Fusion (RRF):

```
RRF_score(d) = Σ  w_i / (k + rank_i(d))
```

Where `k` is a constant (default: 60), `w_i` is the per-source weight (default: 1.0 for both), and `rank_i(d)` is the rank of document `d` in result set `i`. Tune these with `SIF_RRF_K`, `SIF_BM25_WEIGHT`, and `SIF_VECTOR_WEIGHT`, or per query with `--rrf-k`, `--bm25-weight`, and `--vector-weight` on the hybrid `query` subcommand.

### Anchor Expansion (Experimental, Opt-In)

The anchor arm adds a small set of related terms ("anchors") as OR alternatives to the BM25 leg: `(<query AND chain>) OR "<anchor1>"* OR "<anchor2>"*`. It is experimental and off by default: without the prefix or flag, queries behave exactly as before, and the dedicated `search` (BM25) and `vsearch` (vector) subcommands stay pure baselines. Anchors only widen the BM25 `MATCH`; snippets and highlights still come from the original query.

```bash
sif search query "anchor:python decorators"   # prefix route
sif search query "python decorators" --anchor  # equivalent flag
```

The MCP `query` tool accepts the same `anchor:` prefix in the query string; no MCP request field was added. `anchor:lex:foo` is literal text, not a nested route. `--anchor` cannot be combined with `--rerank` (or `SIF_RERANK_ENABLED=1`), because the ANCHOR route is a pure BM25 single leg.

**Backends:**

- **`rules` (default)**: deterministic anchors derived from the query with a checked-in rule table. It loads and downloads no model, so the anchor arm works on a base install with zero latency.
- **`gguf`**: `SIF_ANCHOR_BACKEND=gguf` plus `SIF_ANCHOR_MODEL_PATH`, an absolute path to a local `.gguf` file. Requires `llama-cpp-python` (the `all` extra); the generator applies the model's own chat template explicitly. No model is downloaded automatically. QMD query-expansion 1.7B is the recommended model. A real local run is documented in [Anchor Generator Validation](docs/anchor-generator-validation.md); LFM3 GGUFs need `llama-cpp-python >= 0.3.37`. With a CUDA or Metal build, set `SIF_ANCHOR_GPU_LAYERS=-1` to offload every layer; see [Accelerators](docs/accelerators.md) for the NPU/XPU limits. The repository ships `scripts/download_anchor_models.sh` to fetch and checksum the [QMD ModelScope mirror](https://modelscope.cn/models/forrestzhang/qmd-query-expansion-1.7B-gguf) (Hugging Face fallback) and LFM3 (ModelScope) GGUFs into per-model subdirectories.
- **`openai`**: `SIF_ANCHOR_BACKEND=openai` plus `SIF_ANCHOR_API_BASE` and `SIF_ANCHOR_API_MODEL`, optionally `SIF_ANCHOR_API_KEY`. This is an explicit opt-in: query text is sent to that endpoint and a one-time disclosure is printed on stderr.

**Recommended anchor setup (opt-in):**

```bash
scripts/download_anchor_models.sh qmd ~/Models
export SIF_ANCHOR_BACKEND=gguf
export SIF_ANCHOR_MODEL_PATH="$HOME/Models/qmd-query-expansion-1.7B/qmd-query-expansion-1.7B-q4_k_m.gguf"
```



**Cost, cache, and failure:** generated anchors are cached in the main database's `llm_cache` table under `anchor::<backend>::<model_id>`, so a repeated query makes zero generator calls. `SIF_ANCHOR_CACHE_TTL` defaults to 30 days (`0` keeps rows indefinitely) and `sif cleanup` removes expired rows; rule anchors are never cached. `SIF_ANCHOR_MAX_CALLS` (default 100; `0` disables) caps generator calls per resolver, `SIF_ANCHOR_TIMEOUT_MS` (default 5000) bounds one attempt, and `SIF_ANCHOR_MAX_TOKENS` (default 64) caps output. A timeout or generator failure fails open: an unavailable backend falls back to rule anchors, while a failed generation attempt yields no anchor terms; the resolver warns once on stderr, does not retry, and records the reason in `--explain` (`fallback=...`). `SIF_ANCHOR_VOCAB_GUARD` (off by default) drops anchor terms absent from the FTS vocabulary; it is an independent A/B switch.

**Evidence and status:** the Phase 27 four-arm gate returned `keep-default` — defaults, dependencies and fixtures are unchanged. On the committed track's held-out main pair (n=20) the mean paired gain was +0.0417, below the 0.05 noise floor; on the personal track (n=114) the main pair moved by 0.000000. The GGUF generator path has a real local smoke test (rules remain the default); the OpenAI-compatible path is still mock-tested. See [Benchmarking](docs/benchmarking.md#anchor-four-arm-evidence-gate-phase-27) for the full numbers, [Anchor Generator Validation](docs/anchor-generator-validation.md) for the local run, and [Search Algorithms](docs/search-algorithms.md#anchor-expansion-experimental-opt-in) for details.

### Search Pipeline

The hybrid `query` subcommand runs the full pipeline: query parsing and routing, optional embedding-based query expansion, BM25 and vector retrieval, weighted RRF fusion, optional reranking, and snippet extraction. Reranking is off by default; enable it with `--rerank` or `SIF_RERANK_ENABLED=1`. When enabled, `SIF_RERANK_CANDIDATE_LIMIT` (default 20, clamped to 5-50) bounds the candidate pool and `SIF_RERANK_RELATIVE_THRESHOLD` (default 0.5) drops candidates scoring below `top_score * alpha`.

## Development

### Setup

```bash
# Clone the repository
git clone https://github.com/zhangtaolab/sif.git
cd sif

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install in development mode
pip install -e ".[dev]"
```

### Quality Suite

Run the same checks CI runs before submitting a change:

```bash
ruff check src tests
ruff format --check src tests
ty check src/sif
pytest
```

### Running Tests

```bash
# Run all tests (coverage is configured in pyproject.toml; fail_under = 90)
pytest

# Run a specific test file
pytest tests/unit/search/test_bm25.py

# Run a specific test
pytest tests/unit/search/test_bm25.py::TestBM25Searcher::test_search_executes_fts_query

# Run a specific test tier
pytest tests/unit/
pytest tests/integration/
```

### Documentation

Regenerate the CLI and configuration reference docs from source:

```bash
make docs-generate
```

This rewrites `docs/cli-reference.md` and `docs/configuration.md`; do not edit those two files by hand. CI verifies they are in sync, and `make docs-test` validates the code blocks in the docs.

## Roadmap

- [ ] Web UI (browser-based search interface)
- [ ] Plugin system for custom parsers
- [ ] Multi-language support
- [ ] REST API

## Contributing

Contributions are welcome! Please see [docs/contributing.md](docs/contributing.md) for guidelines.

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'feat: add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

MIT License - see [LICENSE](LICENSE) for details.

## Acknowledgments

SIF is a Python reimplementation of the original TypeScript QMD (Query Markup Documents) project.

## Support

- GitHub Issues: [github.com/zhangtaolab/sif/issues](https://github.com/zhangtaolab/sif/issues)
- GitHub Discussions: [github.com/zhangtaolab/sif/discussions](https://github.com/zhangtaolab/sif/discussions)

<!-- VERIFY: GitHub Discussions is enabled for zhangtaolab/sif -->

## More CLI Commands

Beyond the commands shown above, the `sif` CLI also provides:

```bash
# Vector similarity search
sif search vsearch "similar documents" -c my-notes

# Generate embeddings for vector search (needed before vsearch works)
sif index embed --collection my-notes
sif index embed --collection my-notes --model-type sentence_transformers --model Qwen/Qwen3-Embedding-0.6B

# Fetch a document by path or document ID, with an optional line range
sif get get notes/python_guide.md --lines 50 --line-numbers

# Fetch multiple documents via a glob pattern or comma-separated IDs/paths
sif get multi-get "docs/*.md"
sif get multi-get "doc-id-1,notes/python_guide.md"

# Browse indexed documents as a virtual file tree
sif ls
sif ls my-notes subfolder

# Inspect filterable metadata keys, types, numeric ranges, and value windows
sif collection metadata my-notes
sif collection metadata my-notes --json

# Download a model through the verified canonical cache (embeddings, reranker,
# query expansion, or a ModelScope owner/name id); see docs/models.md
sif models pull
sif models pull reranker

# Inspect configured, cached, and persisted model identity
sif models status --json

# Benchmark search quality against a JSON fixture of queries and relevant doc IDs
sif bench fixture.json --all --json
sif bench fixture.json --sweep

# Measure quality on your own indexed corpus; --min-heldout raises the
# held-out floor (101 makes the 0.01 mean-delta gate admissible)
sif eval --personal --json
sif eval --personal --min-heldout 101

# Compare against a saved run (paired deltas with a 95% bootstrap CI)
sif eval --personal --compare ~/sif-eval-run.json

# Require per-language held-out coverage when widening a fresh run
sif eval --personal --require-language en --require-language zh

# Query suggestions
sif suggest "python dec"

# Watch collections and keep the index current
sif watch -c my-notes

# Reclaim unused space or create a verified backup copy of the index database
sif index vacuum
sif index backup --output ~/sif-backup.db

# Remove orphaned chunks/embeddings and expired cache entries (asks for confirmation)
sif cleanup
```

## Python API

SIF can also be used as a Python library. The top-level package exports the core data models
(`Collection`, `Document`, `DocumentChunk`, `PathContext`, `SearchOptions`, `SearchResult`), and
search strategies live in `sif.search` (`BM25Searcher`, `VectorSearcher`, `HybridSearcher`,
`SearchPipeline`, `RRFFusion`):

```python
from sif import SearchResult
from sif.config.settings import get_settings
from sif.database.database import Database
from sif.search import BM25Searcher

# Open the database configured by SIF_DB_PATH (or the platform default),
# initialized by a previous CLI run such as `sif index update`.
db = Database(get_settings().get_db_path())
db.init_schema()

with db.connection:
    searcher = BM25Searcher(db.connection)
    results: list[SearchResult] = searcher.search("python decorators")

for result in results:
    print(f"{result.score:.3f}  {result.path}")
```

For a runnable end-to-end demo, `examples/quickstart.py` indexes a throwaway
directory (temporary `SIF_DB_PATH`, so your real index is untouched) and runs the
CLI walkthrough, printing the equivalent Python API calls without executing them:

```bash
python examples/quickstart.py
```

See the [API Reference](docs/api-reference.md) for the full library API.

---

**Happy searching!**
