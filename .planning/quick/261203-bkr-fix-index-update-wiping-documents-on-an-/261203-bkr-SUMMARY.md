---
phase: quick-261203-bkr
plan: 01
subsystem: indexing
tags: [scanner, incremental-indexing, drift, cli, mcp, watch, glob, symlinks]

# Dependency graph
requires: []
provides:
  - "FileScanner.scan: one explicit traversal that reports unreadable directories in ScanResult.unreadable_dirs"
  - "IncrementalIndexer.update_collection: unreadable-directory preservation, empty-scan guard, allow_empty_scan opt-out"
  - "detect_drift: no deleted-file inference for a collection whose scan was unreadable"
  - "sif index update --allow-empty-scan and the empty-scan / unreadable notices in every host"
affects: [collection ls, search drift notices, watch hosts]

# Actuals (#2632) — pairs with the plan's `estimate`.
actuals:
  tokens: 19551
  tasks: 3
  commits: 3

plan_head_before: 8e21a51d5b2af070829b643c145c31d8cd049d8f
plan_head_after: 35d4c37c79ac4752683682c45678d5f7fea877bb

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Explicit single-pass directory walk replacing pathlib rglob (unreadable-aware, symlink-hop bounded)"
    - "ScanResult.unreadable_dirs as the single carrier of an incomplete scan"
    - "Presentation-free guard events (unreadable <dir>, empty-scan <n>) rendered per host"

key-files:
  created:
    - tests/support/scanner_rglob_parity.py
  modified:
    - src/sif/indexing/scanner.py
    - src/sif/indexing/incremental.py
    - src/sif/indexing/drift.py
    - src/sif/cli/commands/index.py
    - src/sif/cli/commands/watch.py
    - src/sif/mcp/watch_host.py
    - tests/unit/indexing/test_scanner.py
    - tests/unit/indexing/test_incremental.py
    - tests/unit/indexing/test_drift.py
    - tests/unit/cli/test_index.py
    - tests/unit/cli/test_watch_cmd.py
    - tests/unit/mcp/test_mcp_watch_host.py
    - tests/integration/test_embed_idempotency.py
    - docs/cli-reference.md
    - docs/quickstart.md

key-decisions:
  - "Pinned directory-level pre-order (the 3.11 rglob order) so scan output stays deterministic across 3.12/3.13"
  - "Documented glob rule adopted for ** (zero or more components) with an implicit leading **; the walk never leaves the root"
  - "Symlinked directories are entered only through explicit pattern components, at most one hop per such component (terminates loops)"
  - "An empty scan of a populated collection is guarded by default; --allow-empty-scan / allow_empty_scan=True is the only opt-out"
  - "The D-09 convention marker is suppressed whenever a guard left a stored document unprocessed"
  - "Docs: only the CLI-reference generator was run; docs/configuration.md is byte-identical (its generator would delete hand-added lines)"

patterns-established:
  - "Incomplete-by-permission scans are data (unreadable_dirs), never exceptions and never empty results"
  - "Guard events are the only presentation channel; each host escapes or logs them itself"

requirements-completed: [QUICK-261203-BKR]

# Metrics
duration: 20min
completed: 2026-12-03
status: complete
---

# Quick Task 261203-bkr: Guard Index Updates Against Unreadable and Empty Scans Summary

**Unreadable-aware FileScanner plus empty-scan guards stop `sif index update` and the pre-search drift walk from interpreting an incomplete scan as mass deletion**

## Performance

- **Duration:** ~20 min
- **Started:** 2026-12-03T08:55+08:00 (plan execution began after the plan was written)
- **Completed:** 2026-12-03T09:14+08:00
- **Tasks:** 3
- **Files modified:** 16 (1 created, 15 modified)
- **Commits:** 3 measured (`git rev-list --count 8e21a51d..HEAD`)

## Scan performance (Task 1, measured)

Synthetic tree: 5,000 files in 50 directories, 4,000 matching the default `**/*.md`; Python 3.13.9 (conda base), warm APFS cache, `timeit.repeat(..., number=1, repeat=7)`.

| Pipeline | min | mean |
|----------|-----|------|
| HEAD (rglob + is_file + `_should_ignore`) | 135.0 ms | 142.2 ms |
| New `FileScanner().scan` | 135.4 ms | 138.2 ms |

Ratio: mean 0.97, min 1.00 (bound: 1.3). An earlier repeat of the same measurement gave old 130.6/133.5 ms vs new 132.8/137.1 ms (mean ratio 1.03, min 1.02), so the result is stable across runs. Both pipelines returned exactly 4,000 files.

## Accomplishments

- `FileScanner.scan` is now a single explicit walk that lists each real directory exactly once, records every unlistable directory (PermissionError or any other OSError) in `ScanResult.unreadable_dirs`, and never raises for a filesystem error. It keeps recursive-glob membership and pins directory-level pre-order, proven by a stdlib-only oracle run under Python 3.11.15, 3.12.12 and 3.13.9.
- `IncrementalIndexer.update_collection` protects stored documents under unreadable directories, emits `unreadable <dir>` events, and skips the removal sweep on an empty scan of a populated collection (`empty-scan <n>`), unless `allow_empty_scan=True`. The D-09 convention marker stays unwritten after any guarded pass.
- `detect_drift` reports no phantom deletions for an unreadable collection while still reporting new/changed files from the readable part.
- `sif index update --allow-empty-scan` is the only opt-out; the two guard events render as visible yellow notices in the CLI and watch CLI, and as warnings in the MCP watch host (stdout untouched).
- `docs/cli-reference.md` documents the flag through the generator (re-running it leaves no diff) and `docs/quickstart.md` explains the protection in prose.

## Gate Results

- `pytest` full suite: **3516 passed, 1 skipped** in 248.85 s; coverage **95.10%** (fail-under 90). Baseline at HEAD was 3496 passed / 1 skipped, so 20 tests were added.
- `ruff check src tests` and `ruff format --check src tests`: clean.
- `ty check src/sif`: clean.
- Parity oracle: `parity OK 3.11.15`, `parity OK 3.12.12`, `parity OK 3.13.9` (exit 0).
- Scoped runs: scanner 15 passed; incremental/drift/index/idempotency 95 passed; watch/watch-host/docs 82 passed.
- `python -m sif.cli.main index update --help` lists `--allow-empty-scan`.
- `python scripts/generate_cli_ref.py` followed by `git diff --exit-code docs/cli-reference.md` exits 0 at the final commit.
- No quick-id commit touches `docs/configuration.md`; `git rev-list --count HEAD --grep=quick-261203-bkr` is 3.

## Task Commits

Each task was committed atomically with body `Refs #8` (no trailer, no closing keyword):

| Task | Hash | Subject |
|------|------|---------|
| 1 | `a4353076` | fix(quick-261203-bkr): report unreadable directories from FileScanner.scan |
| 2 | `15ecb75d` | fix(quick-261203-bkr): guard index update and drift walk against unreadable or empty scans |
| 3 | `35d4c37c` | fix(quick-261203-bkr): surface scan guards in watch hosts and document them |

No commit deleted a file (`--diff-filter=D` empty for all three). The SUMMARY, PLAN and other `.planning/` artifacts are intentionally uncommitted.

## Files Created/Modified

- `src/sif/indexing/scanner.py` — explicit single-pass walk, `ScanResult.unreadable_dirs`, documented glob-rule matcher, symlink-hop bound.
- `src/sif/indexing/incremental.py` — `allow_empty_scan`, unreadable preservation, empty-scan guard, marker suppression, new events.
- `src/sif/indexing/drift.py` — unreadable-scan guard on deleted-file inference.
- `src/sif/cli/commands/index.py` — `--allow-empty-scan` option and renderer branches for the two events.
- `src/sif/cli/commands/watch.py`, `src/sif/mcp/watch_host.py` — always-visible CLI lines / warning-level MCP logs.
- `tests/support/scanner_rglob_parity.py` — stdlib-only parity oracle (31 stable + 10 rule patterns, symlinks and a loop).
- `tests/unit/indexing/test_scanner.py` — 7 new tests (unreadable subdir/root/EIO/entry-stat, one-listing, parity matrix, edge patterns).
- `tests/unit/indexing/test_incremental.py` — `TestScanGuards` (5 tests), extended empty-scan test, opt-in on the purge-order test.
- `tests/unit/indexing/test_drift.py` — 2 unreadable-scan tests.
- `tests/unit/cli/test_index.py` — 2 renderer tests and `TestEmptyScanGuardCli` (2 tests).
- `tests/unit/cli/test_watch_cmd.py`, `tests/unit/mcp/test_mcp_watch_host.py` — scan-guard rendering tests.
- `tests/integration/test_embed_idempotency.py` — intentional lone-file removal now passes `--allow-empty-scan`.
- `docs/cli-reference.md` — regenerated (one new row). `docs/quickstart.md` — guard prose + opt-in example.

## Decisions Made

- Directory-level pre-order is the pinned scan order (identical to Python 3.11's rglob order); 3.12/3.13 orders differ, so only the 3.11-style order is asserted exactly and only for those rglob versions.
- `**` follows the documented rule, never traversing a symlinked directory: it may consume only components before the earliest symlinked component on the current path, or the entry's own name. Each symlinked-directory hop requires its own explicit pattern component.
- The empty-scan guard is evaluated after the unreadable block, exactly as specified; an unreadable root therefore emits `unreadable .` and then `empty-scan <n>` (the latter is the same early-return shape as the missing-root guard).
- The convention marker is written only when no stored document failed and no guard preserved an unscanned stored document.

## Deviations from Plan

No behavioral deviations. Implementation notes:

1. **Lint-structure refactor (no behavior change).** The guard logic lives in module-level helpers (`_report_unreadable`, `_empty_scan_guard`, `_write_convention_marker` in `incremental.py`; `_warn_unreadable` in `drift.py`) so `update_collection`/`detect_drift` stay within the project's mccabe ≤ 10 and branch/statement limits. Same statements, same order, same messages.
2. **Unreadable-subdirectory sweep test includes a readable `keep.md`.** If the readable part of a collection were empty, the (correct) empty-scan guard would return before the sweep, so the test keeps one readable file to exercise the protected-path sweep it targets.
3. **Oracle loader registers its module in `sys.modules` before `exec_module`.** `dataclasses` resolves annotations through `sys.modules[cls.__module__]`, so the isolated load needs the registration; this is internal to the oracle.
4. **CPython 3.13 divergence outside the contract.** CPython 3.13's rglob descends into real subdirectories *inside* a symlinked directory when a trailing `**` follows an explicit symlink component. The implemented rule follows the plan's stated earliest-symlink bound (more conservative there), matches every oracle pattern and every fixture shape, and that nested-under-symlink shape is outside the plan's contract. Recorded for awareness, not a gate change.
5. **Benchmark absolute timings differ from planning-time estimates** (planning: 92–99 ms old; this machine: ~135–142 ms). The measured ratio (≤ 1.03) is what the 1.3x gate is about and is within bound.

## Issues Encountered

- Initial ruff run flagged `update_collection` (C901/PLR0912/PLR0915) and `detect_drift` (C901) after the guards were added; resolved by extracting the guard/reporting helpers rather than adding noqa suppressions.
- The first oracle run failed because `dataclasses` could not find the isolated module in `sys.modules`; fixed inside the oracle loader (see deviation 3).

## User Setup Required

None — no external service configuration, no new dependency, no schema change.

## Known Stubs

None. No skipped tests, no unrun verify commands, no TODO/FIXME markers were introduced.

## Threat Flags

None beyond the plan's accepted T-quick-bkr-08 (warning lines print the user's own local paths to their own terminal/log).

## Self-Check: PASSED

- FOUND: src/sif/indexing/scanner.py
- FOUND: src/sif/indexing/incremental.py
- FOUND: src/sif/indexing/drift.py
- FOUND: src/sif/cli/commands/index.py
- FOUND: src/sif/cli/commands/watch.py
- FOUND: src/sif/mcp/watch_host.py
- FOUND: tests/support/scanner_rglob_parity.py
- FOUND: tests/unit/indexing/test_scanner.py
- FOUND: tests/unit/indexing/test_incremental.py
- FOUND: tests/unit/indexing/test_drift.py
- FOUND: tests/unit/cli/test_index.py
- FOUND: tests/unit/cli/test_watch_cmd.py
- FOUND: tests/unit/mcp/test_mcp_watch_host.py
- FOUND: tests/integration/test_embed_idempotency.py
- FOUND: docs/cli-reference.md
- FOUND: docs/quickstart.md
- FOUND commit a4353076 (ancestor of HEAD)
- FOUND commit 15ecb75d (ancestor of HEAD)
- FOUND commit 35d4c37c (HEAD)
