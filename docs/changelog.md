# Changelog

All notable changes to SIF will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Initial project structure and core modules
- Collection management (create, read, update, delete)
- Document indexing with chunking support
- BM25 full-text search via SQLite FTS5
- Vector semantic search using embeddings
- Hybrid search with RRF fusion
- Query expansion for improved recall
- Result reranking support
- MCP server with stdio and HTTP transports
- CLI with rich formatting
- Comprehensive documentation

### Changed
- N/A

### Deprecated
- N/A

### Removed
- N/A

### Fixed
- N/A

### Security
- N/A

## [1.3.6] - 2026-12-28

### Fixed
- Bulk vector deletions (`IncrementalIndexer` content updates and removals, batch embedding in `sif index`, and `sif collection remove`) now use a cached `document_id -> embedding_id` lookup inside `VectorSearcher.bulk_delete_scope()` and delete from `vec0` by primary key. Previously every per-document vector delete scanned the entire unindexed `document_id` metadata column, which could take hours on corpora with tens of thousands of documents. Deletion semantics, per-file rollback isolation and the `embedded_documents` shadow rows are unchanged.

## [1.3.5] - 2026-12-05

### Changed
- Phase 27 anchor evidence regenerated with the post-fix-round-3 instrument. The personal-corpus track was re-run on the approved corpus after its content changed: held-out N=105, mean delta -0.003665, fingerprint `3a54adb528b4d8bc`. The verdict is unchanged: `keep-default` with `evidence_status: sufficient` and `defaults_changed: false`.
- `docs/benchmarking.md`, `docs/anchor-models-and-evaluation.md` and the project records quote the regenerated numbers, and the zero-change proof is measured over the closed range `8babd7a1..51529ce6^`.
- The v1.3 milestone is archived; its requirements moved to `.planning/milestones/v1.3-REQUIREMENTS.md`.

### Fixed
- The Phase 26 record over-stated the effect of the `route` field added by issue #9: only `--json` gains it, while CSV, Markdown and XML keep their fixed columns.

## [1.3.4] - 2026-12-04

### Added
- QMD query-expansion 1.7B is mirrored at ModelScope `forrestzhang/qmd-query-expansion-1.7B-gguf`; the anchor downloader uses that mirror and falls back to the Hugging Face upstream.
- `.env.example` is now the authoritative configuration template, covering the anchor and accelerator settings.
- New accelerator guide covering CUDA, Apple Metal/MPS, Intel XPU, and NPU limits; QMD is documented as the recommended anchor model.

### Changed
- `example_config.yaml` is now a redirect stub because SIF has never read YAML configuration; use `.env.example` or `SIF_*` environment variables.
- Anchor documentation now recommends QMD for the frozen prompt and records that LFM3 loads but does not produce usable anchor terms.

## [1.3.3] - 2026-12-04

### Added
- `SIF_ANCHOR_GPU_LAYERS` (default `0`) lets the GGUF anchor generator offload model layers to a CUDA-enabled `llama-cpp-python` build; `-1` offloads every layer.

### Changed
- Removed the unused `query_expansion` model registry entry; `sif models pull` now accepts only `embedding`, `reranker`, or an explicit `owner/name` id.
- README and the documentation set now record the real GGUF anchor-generator validation and the current test-suite counts.

### Fixed
- Local GGUF anchor generation no longer returns empty text when the model's chat template produces an empty stop sequence, and tag-only tokens such as `<think>` are no longer kept as anchor terms.

## [1.3.2] - 2026-12-04

### Changed
- The release version is now `1.3.2`, still single-sourced in `src/sif/_version.py`.

### Fixed
- `sif search query "lex:..."` no longer constructs an embedding model or loads an embedding backend, so the BM25-only route works on a base install without the `embed` extra (issue #10); search results and ranking are unchanged.
- The `lex:` route still accepts `--rerank` (and `SIF_RERANK_ENABLED=true`) — as before, the BM25 leg returns before the rerank stage, so the flag never affected results and no reranker is constructed for it.

## [1.3.1] - 2026-12-04

### Added
- README now documents the experimental LLM anchor arm: the `anchor:` prefix and `--anchor` flag, the rules/GGUF/OpenAI-compatible backends, cache and budget controls, fail-open behavior, and the Phase 27 `keep-default` evidence
- README visual overview with animated feature-map and search-request-flow diagrams (dual-theme SVGs, plus a narrated stage player)

### Changed
- The release version is now `1.3.1`, still single-sourced in `src/sif/_version.py`.

## [1.3.0] - 2026-12-03

### Added
- Experimental anchor search arm (`anchor:` prefix and `sif search query --anchor`, off by default): zero-model rule anchors, optional local GGUF or remote generators, deterministic `llm_cache` reuse, and an independent `SIF_ANCHOR_VOCAB_GUARD` A/B
- Four-arm anchor evidence runbook (`scripts/four_arm_eval.py`, committed-track `lex` / `anchor` / `hybrid` / `hybrid+anchor` plus the `vec:`+anchor diagnostic) and the Phase 27 verdict (`keep-default`; no default changed)
- `sif search query --json` results now carry a `route` field (`hybrid`, `bm25_only`, or `vector_only`) naming the score scale each result follows; a page produced by a single leg also fills `scores` with that leg's breakdown (`bm25_score` or `vector_score`, equal to `score`), so an attributed row never has an empty `scores`. The fused `score`, ranking, and non-JSON output are unchanged.

### Changed
- The release version is now `1.3.0`, still single-sourced in `src/sif/_version.py`.

### Deprecated
- N/A

### Removed
- Python 3.10 support. Python 3.10 reached end of life in October 2026, so `requires-python` is now `>=3.11`, the `3.10` trove classifier is gone, and installers refuse the package on Python 3.10. The CI matrix is six cells (Python 3.11–3.13 on `ubuntu-latest` and `macos-latest`) instead of eight; Phase 26 of v1.3 was verified on the eight-cell matrix before this change (GitHub Actions run 46144675032).

### Fixed
- `sif index update`, the drift check `sif search` runs before searching, and the watch hosts no longer treat files they cannot read as deleted. `FileScanner.scan` reports directories it cannot list in `ScanResult.unreadable_dirs` and the documents under them are kept; when a scan finds no files at all while documents are still stored, SIF removes nothing and prints a notice instead of asking for confirmation. A genuinely emptied collection can still be propagated explicitly with `sif index update --allow-empty-scan`.

### Security
- N/A

## [1.2.5] - 2026-11-27

### Changed
- The release version is now `1.2.5`, still single-sourced in `src/sif/_version.py`.
- `sif search query --min-score` keeps its per-leg filtering semantics — each leg keeps the matches whose own score reaches the value (the BM25 score for lexical matches, the vector similarity for semantic ones), and the fused hybrid score of a result is never compared with it — and this release only says so in the help text; the exact-equality fix described under Fixed reaches the command's BM25 leg as well. The help text of `sif search vsearch --min-score` names the vector similarity it filters on, and `docs/mcp-server.md` says which score `min_score` filters on each MCP tool. Correction to the 1.2.4 entry below: the advice there to convert a threshold written against the old scores by subtracting it from 1 applies to `sif search search` and to routes that run the BM25 leg alone — a `lex:`-prefixed `sif search query` (or a `bm25` default search type) behaves the same way. On a hybrid `sif search query` do not convert a value that also thresholds the vector leg, because the vector similarity scale did not change.

### Fixed
- `sif search search --min-score` now keeps a row whose displayed score equals the threshold exactly. This changes the behaviour of 1.2.4, in which the threshold was converted back into a bound on the raw bm25 value; because that conversion rounds, about half of the rows tried at their own displayed score were dropped: a row whose `--json` score was `0.8942969341194331` disappeared under `--min-score 0.8942969341194331`. The same fix reaches MCP `lex_search` and the BM25 leg of `sif search query --min-score` and of MCP `query`. Scores, ranking and the rows kept at any other threshold are unchanged. The table, CSV, Markdown and XML output still print four decimals, so a score copied from those formats can round above a row's exact score; copy it from `--json`.

## [1.2.4] - 2026-11-26

### Added
- New machine-to-machine migration guide (`docs/machine-migration.md`) covering index export via `sif index backup`, restore placement, embedder-identity preservation, embedding and model caches, the three source-path relocation routes (same layout, moved root, same-OS prefix rewrite), configuration/MCP/watch recreation, a verification checklist, and troubleshooting; registered in the mkdocs nav and the docs code-block test suite.

### Changed
- `sif search query --per-chunk` now carries the chunk identity in `--csv`, `--md` and `--xml` output: a chunk-level row shows the `path#sequence` address in `path` and adds a `sequence` field (a new last CSV column), and `--files` and the quiet path-only output of `query` and `vsearch` list each path once per page instead of once per chunk row; output without `--per-chunk` is unchanged, and the per-chunk tables keep `#sequence` visible on an 80-column terminal.
- `sif search search --min-score` now keeps the strongest BM25 matches instead of removing them first: the displayed BM25 score is the magnitude of the bm25 value over one plus that magnitude (between 0 and 1, rising with relevance), `|bm25|/(1+|bm25|)`, instead of the earlier reciprocal form `1/(1+|bm25|)`, which fell as relevance rose; every BM25 score in table, JSON, CSV, Markdown and XML output, in MCP `lex_search` results and in the hybrid `bm25_score` breakdown changes with it; `sif search query --min-score` and the `min_score` of MCP `query` change in their BM25 leg for the same reason, so a thresholded hybrid page keeps its stronger BM25 matches instead of silently losing them (before, at a threshold such as 0.3, the page fell back to the vector leg alone); `sif search vsearch --min-score` is unchanged; ranking without a threshold is unchanged, and for `sif search search` a threshold of 1 or more returns nothing; to convert a threshold written against the old scores, subtract it from 1.

## [1.2.2] - 2026-11-19

### Added
- Embedding device detection now auto-selects Intel XPU with CUDA > Intel XPU > Apple MPS > CPU precedence; the typed `_auto_device` helper serves both the sentence-transformers and ModelScope backends, covered by model-free tests and documented in `docs/configuration.md` and `docs/installation.md`.

### Changed
- The release version is now `1.2.2`, still single-sourced in `src/sif/_version.py`.
- The `embed` and `all` extras now declare `torch>=2.11` (minimum supported; 2.14 or newer recommended); `uv.lock` was regenerated with the same resolved torch builds.

### Fixed
- `sif ls` and `sif collection ls` subpath filters now normalize separators on both sides, so POSIX-style subpaths match on Windows and the `collection ls` tree renders POSIX separators on every platform.
- The test suite collects on Windows: the index-locking test guards its `fcntl` import, POSIX-only service, daemon, and signal tests skip on Windows with a stated reason, symlink-dependent tests skip only when the host forbids symlink creation, and permission-bit and Rich-width assertions are platform-honest.

## [1.2.1] - 2026-11-18

### Changed
- The release version is now `1.2.1`, still single-sourced in `src/sif/_version.py`.
- The `embed` and `all` extras now declare `torch>=2.14`; `uv.lock` was regenerated against the unchanged explicit Linux CPU index.

### Fixed
- Sentence-transformers and ModelScope embedder output is renormalized to unit L2 length, so off-unit model output (Qwen3-Embedding norms 0.9985-1.0036) no longer trips the embedding writer's L2-norm gate (#4).
- Embedding-cache rows written by earlier versions are renormalized on read, so upgrading with a populated embeddings cache no longer aborts `sif index embed` (#4).
- Embedders, rerankers, downloads, and `sif models status` now share `<cache>/models/<owner>/<name>`, and the pre-fix v1.2.0 `<cache>/<owner>/<name>` layout migrates automatically (#5).

## [1.2.0] - 2026-11-18

### Changed
- The release version is now `1.2.0`, still single-sourced in `src/sif/_version.py`.
- New runtime dependencies: `mcp>=2.3.0,<3` (official MCP SDK) and `rapidfuzz>=3.14.5,<4` (did-you-mean suggestions).
- Install documentation is now uv-first, with the explicit Linux CPU-torch recipe (`uv tool install --torch-backend=cpu docsif[embed]`).
- Evidence-gated defaults recorded: chunking defaults are unchanged after a tuning sweep on a real corpus, and the optional embed-text breadcrumb overlay ships default-off (`SIF_EMBED_BREADCRUMB=1` to enable).

### Added
- `sif eval` personal search-quality benchmark: held-out splits, replay-stability check, bootstrap noise gate, saved-run `--compare` A/B mode with per-language evidence, and rapidfuzz-backed did-you-mean suggestions.
- Metadata filtering: `--filter` on `search`, `vsearch`, and `query` with the qmd-compatible operator grammar, applied before fusion with a page-escalation notice, plus metadata discovery so agents never guess keys.
- Search correctness: metadata-content checksums with fast metadata-only re-indexing, deterministic pagination (offset) across BM25/vector/hybrid, document-level hybrid dedup with chunk-match annotations, a title-weighted FTS column, and path-context and vector-staleness enrichment on results.
- Index maintenance and safety: `sif index vacuum|backup|cleanup`, embedder identity records that guard against dimension/prompt drift, and a streaming embed writer.
- MCP server rebuilt on the official SDK v2: stdio + HTTP transports with transport-security validation and allowed-host controls, a seven-tool surface with structured output, a detachable `sif mcp` daemon, a Claude Code plugin + marketplace at the repo root, and an MCP Registry manifest.
- Model management: verified model-cache manifests, `sif models pull`, and `sif models status`.

### Fixed
- The canonical metadata serializer persists YAML date values as ISO text instead of raising a latent `TypeError` during checksum hashing.

## [1.1.2] - 2026-11-14

### Changed
- The release version is now `1.1.2`, still single-sourced in `src/sif/_version.py`.
- Dead layers removed: `MigrationManager`, `src/sif/models/search.py`, and `src/sif/search/strategy.py` are gone; their tests and fixtures were deleted with them.
- The phantom `make pre-commit` target and its documentation were removed (no `.pre-commit-config.yaml` exists; `make ci` covers format, lint, type, and tests).
- `black` was dropped from the development dependencies; `ruff format` remains the formatter.
- `torch` is declared directly in the `embed` and `all` extras with a Linux CPU index, so Linux CI resolves CPU torch instead of the multi-GB CUDA stack.
- Added a tag-triggered release workflow that builds once and publishes to TestPyPI then PyPI via trusted publishing (PEP 740 attestations, no API tokens), and added the `<!-- mcp-name: io.github.zhangtaolab/sif -->` marker to the README for MCP Registry ownership.
- The Python 3.13 classifier is now declared after the CI matrix proved green on 3.13.

### Fixed
- `sif watch --detach` and `sif watch --install-service` now refuse on Windows with a clear cause and remedy instead of a raw traceback.
- The index progress spinner stays encodable on legacy Windows consoles (GBK), so `sif index update` no longer crashes on the missing-root warning path.
- `LlamaCppReranker.load()` validates a missing model path before importing `llama_cpp`, raising the documented `ValueError` in environments without the optional dependency.

## [1.1.1] - 2026-11-12

### Changed
- The release version is now single-sourced in `src/sif/_version.py`; packaging, `sif.__version__`, `sif.cli.__version__`, `APP_VERSION`, and the MCP `serverInfo` version all derive from it.

### Fixed
- Install, upgrade, and uninstall instructions and in-app remedy hints now name the published `docsif` distribution.

## [1.0.1] - 2026-11-07

### Fixed
- Install-command typo fix: corrected the extras install command package name (docdocsif to docsif) in README.md and docs (quick task 261107-cdh, commit 2429c09)
- Parser checksum fix: `sif index update` now compares body-hash checksums so unchanged documents are correctly detected and skipped instead of being re-indexed (commit f1f4b30)

## [0.1.0] - 2026-04-15

### Added
- Initial release of SIF
- Core domain entities (Collection, Document, Context)
- Pydantic models for validation
- SQLite repository pattern implementation
- Search strategy pattern with BM25, Vector, and Hybrid implementations
- Reciprocal Rank Fusion (RRF) for result combination
- Embedding model factory supporting Sentence Transformers and GGUF
- CLI with Click framework
- Collection management commands
- Context management commands
- Search commands with multiple output formats
- Index management commands
- MCP server implementation
- Stdio and HTTP transports for MCP
- Configuration via environment variables and .env files
- Comprehensive test suite
- Documentation with MkDocs

### Core Features

#### Collections
- Create, list, show, rename, delete collections
- Add and remove paths from collections
- Track document and chunk counts
- Metadata support

#### Documents
- Index markdown documents
- Automatic chunking with configurable size and overlap
- Checksum-based change detection
- Metadata extraction

#### Search
- BM25 full-text search
- Vector semantic search
- Hybrid search with RRF fusion
- Query expansion
- Result reranking
- Multiple output formats (table, json, csv, md, xml, files)

#### MCP Server
- Stdio transport for local AI assistants
- HTTP transport for remote access
- Search tool
- Document retrieval tool
- Multi-document retrieval tool
- Status tool

#### Configuration
- Environment variable support
- .env file support
- Configurable chunking parameters
- Configurable search parameters
- Configurable logging

### Technical Details

#### Architecture
- Layered architecture (Presentation, Application, Domain, Infrastructure)
- Repository pattern for data access
- Strategy pattern for search algorithms
- Factory pattern for embedding models
- Dependency injection throughout

#### Database Schema
- Collections table
- Documents table
- Chunks table
- Contexts table
- FTS5 virtual table for full-text search
- sqlite-vec for vector storage

#### Dependencies
- click >= 8.0.0
- rich >= 13.0.0
- pydantic >= 2.0.0
- sentence-transformers >= 2.2.0 (optional)
- numpy >= 1.24.0

### Documentation
- README with quick start
- Architecture documentation
- Installation guide
- Configuration reference
- CLI reference
- API reference
- MCP server documentation
- Data models documentation
- Search algorithms documentation
- Development guide
- Contributing guidelines

---

## Release Notes Template

```markdown
## [X.Y.Z] - YYYY-MM-DD

### Added
- New features

### Changed
- Changes to existing functionality

### Deprecated
- Soon-to-be removed features

### Removed
- Removed features

### Fixed
- Bug fixes

### Security
- Security improvements
```

## Version Numbering

SIF follows [Semantic Versioning](https://semver.org/):

- **MAJOR**: Incompatible API changes
- **MINOR**: Backward-compatible functionality additions
- **PATCH**: Backward-compatible bug fixes

### Pre-release Versions

- `0.1.0-alpha.1` - Alpha release
- `0.1.0-beta.1` - Beta release
- `0.1.0-rc.1` - Release candidate

## Upgrading

### From 0.1.0 to 0.2.0

No upgrade steps required for patch releases.

For minor releases:

1. Check CHANGELOG for breaking changes
2. Update configuration if needed
3. Reindex if database schema changed

```bash
# Backup database
cp ~/.local/share/sif/sif.db ~/.local/share/sif/sif.db.backup

# Upgrade package
pip install --upgrade docsif

# Reindex if needed
sif index update
```

## Future Roadmap

### Future
- [ ] Web UI
- [ ] Plugin system
- [ ] Multi-language support
- [ ] REST API
- [ ] Distributed search

## Contributors

Thanks to all contributors who have helped shape SIF!

- SIF Team

---

[Unreleased]: https://github.com/zhangtaolab/sif/compare/v1.3.6...HEAD
[1.3.6]: https://github.com/zhangtaolab/sif/compare/v1.3.5...v1.3.6
[1.3.5]: https://github.com/zhangtaolab/sif/compare/v1.3.4...v1.3.5
[1.3.4]: https://github.com/zhangtaolab/sif/releases/tag/v1.3.4
[1.3.3]: https://github.com/zhangtaolab/sif/releases/tag/v1.3.3
[1.3.2]: https://github.com/zhangtaolab/sif/releases/tag/v1.3.2
[1.3.1]: https://github.com/zhangtaolab/sif/releases/tag/v1.3.1
[1.3.0]: https://github.com/zhangtaolab/sif/releases/tag/v1.3.0
[1.2.5]: https://github.com/zhangtaolab/sif/releases/tag/v1.2.5
[1.2.4]: https://github.com/zhangtaolab/sif/releases/tag/v1.2.4
[0.1.0]: https://github.com/zhangtaolab/sif/releases
[1.2.2]: https://github.com/zhangtaolab/sif/releases/tag/v1.2.2
[1.2.1]: https://github.com/zhangtaolab/sif/releases/tag/v1.2.1
[1.2.0]: https://github.com/zhangtaolab/sif/releases/tag/v1.2.0
[1.1.2]: https://github.com/zhangtaolab/sif/releases/tag/v1.1.2
[1.1.1]: https://github.com/zhangtaolab/sif/compare/v1.0.1...v1.1.2
[1.0.1]: https://github.com/zhangtaolab/sif/releases/tag/v1.0.1
