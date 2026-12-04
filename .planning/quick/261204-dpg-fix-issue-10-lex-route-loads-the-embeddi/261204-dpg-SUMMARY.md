---
phase: quick-261204-dpg
plan: 01
subsystem: search
tags: [cli, bm25, lex-route, release-metadata, issue-10]
requires:
  - src/sif/search/hybrid.py PREFIX_ROUTES (lex: -> SearchType.BM25)
  - src/sif/search/hybrid.py SearchPipeline.search BM25 early exit
provides:
  - zero-construction lex:/BM25 CLI query route
  - consistent 1.3.2 release metadata set
affects:
  - src/sif/cli/commands/search.py query_cmd
  - release surfaces (version literal, registry manifest, plugin manifests, docs)
tech-stack:
  added: []
  patterns:
    - enum-identity route predicate (route is SearchType.BM25)
    - shared zero-construction branch for the two BM25 single-leg routes
key-files:
  created:
    - tests/unit/cli/test_lex_route.py
  modified:
    - src/sif/cli/commands/search.py
    - src/sif/_version.py
    - server.json
    - .claude-plugin/plugin.json
    - .claude-plugin/marketplace.json
    - docs/installation.md
    - docs/changelog.md
    - tests/test_release_metadata.py
decisions:
  - "Route detection is enum identity (`route is SearchType.BM25`), never a substring or truthiness test, so an unparsed route can never satisfy it."
  - "`lex:` + `--rerank`/`SIF_RERANK_ENABLED` stays accepted, not rejected: the BM25 exit in `SearchPipeline.search` returns before the rerank stage, so the flag was always inert and no reranker is constructed."
  - "The `AnchorResolver` import moved under `if anchor_route`, so a `lex:` query never even imports the anchor module."
  - "Release version stays single-sourced at `src/sif/_version.py` = 1.3.2, with a new cross-surface consistency test guarding against a half-bump."
status: complete
commits: 2
plan_head_before: 521f06fa48869afbb47f20bb2a259bcf7fb800f7
plan_head_after: 4143da96e88186150a99c1c7221cf418fe603368
actuals:
  tokens: 3335
  tasks: 2
  commits: 2
metrics:
  duration: 5m40s
  completed: 2026-12-04
---

# Quick 261204-dpg Summary: `lex:` route zero construction + 1.3.2 release metadata

`sif search query "lex:..."` now runs BM25 with zero embedding-model construction, and every release surface reports `1.3.2`.

## What Was Built

### Task 1 — `lex:` shares the ANCHOR zero-construction path (adfd3866)

Issue #10: `lex:` resolves to `SearchType.BM25` via `PREFIX_ROUTES`, but only `anchor_route` diverted construction, so a lexical query fell into the vector arm, called `EmbeddingManager.from_settings(settings)` and `load_model()`, and failed outright on a base install without the `embed` extra.

- Added `bm25_route = route is SearchType.BM25` beside `anchor_route`, and widened the branch to `if anchor_route or bm25_route:`.
- Inside the branch everything stays `None` (`manager`, `embedder`, `query_expander`, `reranker`, `identity_check`), and `AnchorResolver(db.connection, settings)` is built only under a nested `if anchor_route:` — with its import kept inside that guard, so a `lex:` query does not import the anchor module at all.
- Comment rewritten to state the shared reason (both are pure BM25 single-leg routes that exit before the vector and rerank stages) and to record why `lex:` + `--rerank` must stay accepted rather than becoming a `UsageError`.
- Left byte-identical: the ANCHOR rerank rejection, the constructing `else:` arm, the `if anchor_route:` run-level metadata read, `pipeline_query`, `PREFIX_ROUTES`, `SearchPipeline`, and the MCP backend.
- New `tests/unit/cli/test_lex_route.py` (6 tests) reuses `_invoke`/`_settings` from `test_anchor_flag` instead of copying the scaffold, and booby-traps the constructors with `forbid_model_load=True` / `forbid_reranker=True`:
  - `lex:q` exits 0, `from_settings` never called, pipeline receives the verbatim `lex:q`.
  - pipeline constructed with `embedder is None`, `anchor_resolver is None`, `reranker is None`.
  - `lex:q --rerank` and `settings=_settings(rerank_enabled=True)` both exit 0 with no model load and no reranker.
  - Control: default hybrid `q` still calls `from_settings` exactly once.
  - Control: `q --anchor` still receives a real `AnchorResolver` and loads no model.

### Task 2 — 1.3.2 release metadata (4143da96)

- `src/sif/_version.py` -> `1.3.2` (the literal the publish workflow's tag gate reads); both `server.json` version fields, both plugin manifests, and the `sif --version` sample in `docs/installation.md` aligned to it.
- `docs/changelog.md`: new `## [1.3.2] - 2026-12-04` section with a `### Fixed` entry naming issue #10 (results and ranking unchanged) plus the `--rerank` note, a `### Changed` version entry, and footer links repointed (`[Unreleased]` now compares from `v1.3.2`; new `[1.3.2]` tag definition above the intact `[1.3.1]` one).
- `tests/test_release_metadata.py`: the two pinned tests renamed and repointed (`test_changelog_has_1_3_2`, `test_version_literal_is_1_3_2`), plus a new `test_release_surfaces_agree_with_the_version_literal` that parses `server.json` (both fields), `plugin.json`, `marketplace.json` and the install-docs sample against `runpy.run_path('_version.py')`.

## Verification

| Gate | Result |
|------|--------|
| `pytest tests/unit/cli/test_lex_route.py test_anchor_flag.py test_anchor_cli.py test_search.py -q` | 242 passed |
| `pytest tests/test_release_metadata.py tests/unit/cli/test_lex_route.py -q` | 20 passed |
| Full `pytest` (project coverage gate) | 3533 passed, 1 skipped, coverage 95.11% (gate 90%) |
| `ruff check src tests` / `ruff format --check src tests` | pass (253 files formatted) |
| `ty check src/sif` | pass |
| Cross-surface `python -c` assertion | pass (all surfaces == 1.3.2) |
| No collateral change | `git diff 14b93cd6 -- src/sif/search/ src/sif/mcp/ src/sif/embedding/` empty; only `search.py` and `_version.py` changed under `src/` |
| Stale literal | `1.3.1` survives only in changelog history (`## [1.3.1]` section, its version line, its tag link) |
| Publication hygiene | `git tag --points-at HEAD` empty; no push/build/upload; tree clean after commit 2 |

The single skip is pre-existing, not introduced here.

## Deviations from Plan

**1. [Rule 3 - Blocking] `gsd_run` is not on PATH**
- **Found during:** project-state load
- **Issue:** the GSD SDK entry point (`gsd_run query ...`) does not exist in this environment, so the ROADMAP/STATE/requirements query steps and the `gsd_run windows append` ledger could not run.
- **Fix:** executed the plan's own verify gates verbatim with plain `git`, `pytest`, `ruff` and `ty`; STATE.md was not touched (quick tasks do not advance phase state), and the windows ledger was recorded as best-effort only.
- **Files modified:** none
- **Commit:** n/a

**2. [Rule 1 - Bug] Ambiguous edit target in `server.json`**
- **Found during:** Task 2
- **Issue:** the top-level `"version": "1.3.1",` string also occurs as a substring of the 6-space-indented `packages[0]` entry, so the first replacement matched twice and was rejected.
- **Fix:** re-ran the top-level replacement anchored on the preceding `description` line; verified both fields are `1.3.2` and no `1.3.1` remains.
- **Files modified:** server.json
- **Commit:** 4143da96

No other deviation: the plan executed as written, including its commit-ownership override (one explicit commit per task, no extra automatic per-task commits, nothing staged outside each task's `<files>`).

## Known Stubs

None. No stub, placeholder, TODO or unwired data source was introduced; both changed code paths are fully wired.

## Threat Flags

None. `T-quick-dpg-01`..`05` mitigations landed as planned: enum-identity predicate with hybrid/ANCHOR control tests (01, 02), the cross-surface version consistency test plus stale-literal grep gates (03), and no tag/push/build/upload (04). `T-quick-dpg-05` (identity probe bypass) was accepted and matches the pre-existing ANCHOR behaviour. No new network endpoint, auth path or trust boundary was added.

## Self-Check: PASSED

- `tests/unit/cli/test_lex_route.py` — FOUND
- commit `adfd3866` is an ancestor of HEAD — FOUND
- commit `4143da96` is an ancestor of HEAD — FOUND
