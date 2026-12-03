---
phase: quick-261203-bkr
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - src/sif/indexing/scanner.py
  - src/sif/indexing/incremental.py
  - src/sif/indexing/drift.py
  - src/sif/cli/commands/index.py
  - src/sif/cli/commands/watch.py
  - src/sif/mcp/watch_host.py
  - tests/support/scanner_rglob_parity.py
  - tests/unit/indexing/test_scanner.py
  - tests/unit/indexing/test_incremental.py
  - tests/unit/indexing/test_drift.py
  - tests/unit/cli/test_index.py
  - tests/unit/cli/test_watch_cmd.py
  - tests/unit/mcp/test_mcp_watch_host.py
  - tests/integration/test_embed_idempotency.py
  - docs/cli-reference.md
  - docs/quickstart.md
autonomous: true
requirements: [QUICK-261203-BKR]

estimate:
  tokens: 64000
  raw_tokens: 32000
  tasks: 3
  confidence: low

must_haves:
  truths:
    - "FileScanner.scan never hides a directory it cannot list: an OSError raised while listing a directory (PermissionError included) is recorded in ScanResult.unreadable_dirs and the readable part of the tree is still returned; a fully readable tree yields an empty unreadable_dirs. Proven by tests/unit/indexing/test_scanner.py with a fake directory listing, never chmod."
    - "Healthy-tree behavior is unchanged in membership for every tested pattern on Python 3.11, 3.12 and 3.13: python3.11, python3.12 and python3.13 each run tests/support/scanner_rglob_parity.py to exit status 0 (oracle: Path.rglob plus is_file), and the output order is directory-level pre-order (a directory's own entries in listing order, then its subdirectories in listing order)."
    - "One traversal per scan: the scanner lists each real directory exactly once (asserted by counting patched scandir calls) and the full scan pipeline costs no more than 1.3 times the HEAD implementation on a 5,000-file synthetic tree (numbers reported in the SUMMARY)."
    - "An unreadable collection root with stored documents removes nothing: every stored document, chunk and vector survives IncrementalIndexer.update_collection, a warning is logged, an `unreadable .` progress event is emitted, and the D-09 convention marker stays unwritten."
    - "An unreadable subdirectory preserves exactly the stored documents beneath it while documents in readable, genuinely deleted locations are still swept."
    - "An empty scan of a collection with stored documents skips the removal sweep and warns (logger warning plus an `empty-scan <n>` progress event) unless the caller passes allow_empty_scan=True; an empty scan with no stored documents warns about nothing."
    - "`sif index update` accepts `--allow-empty-scan` and passes it through as allow_empty_scan; both new guard events render as visible yellow notices in the CLI and the watch CLI, and as warnings in the MCP watch host log."
    - "detect_drift performs no deleted-file inference for a collection whose scan was unreadable (no phantom deletions) and warns once per such collection; new or changed files in the readable part are still reported."
    - "docs/cli-reference.md lists the new option through the generator (re-running the generator leaves no diff) and docs/quickstart.md describes the guard in prose; docs/configuration.md is untouched by this task's commits."
    - "ruff check, ruff format --check, ty check and the full pytest suite pass (baseline at HEAD: 3496 passed, 1 skipped)."
    - "Exactly three task commits exist with subjects of the form fix(quick-261203-bkr): ..., each with body `Refs #8`, no trailer and no issue-closing keyword."
  artifacts:
    - "src/sif/indexing/scanner.py — explicit single-pass traversal, ScanResult.unreadable_dirs"
    - "src/sif/indexing/incremental.py — allow_empty_scan keyword, unreadable-directory preservation, empty-scan guard, marker suppression"
    - "src/sif/indexing/drift.py — unreadable-scan guard on the deleted-file inference"
    - "src/sif/cli/commands/index.py — --allow-empty-scan flag and renderer branches for the two new events"
    - "src/sif/cli/commands/watch.py, src/sif/mcp/watch_host.py — new events rendered like the missing-root event"
    - "tests/support/scanner_rglob_parity.py — stdlib-only parity oracle runnable under bare interpreters"
    - "docs/cli-reference.md — regenerated; docs/quickstart.md — guard described"
  key_links:
    - "src/sif/indexing/scanner.py -> src/sif/indexing/incremental.py: ScanResult.unreadable_dirs feeds the preserved-path set, the incomplete-pass warnings and the convention-marker rule"
    - "src/sif/indexing/scanner.py -> src/sif/indexing/drift.py: a non-empty unreadable_dirs disables the stored-but-unseen branch of detect_drift"
    - "src/sif/cli/commands/index.py -> src/sif/indexing/incremental.py: --allow-empty-scan is passed as allow_empty_scan (the watcher reconcile passes nothing and stays protected)"
    - "src/sif/indexing/incremental.py -> src/sif/cli/commands/index.py, src/sif/cli/commands/watch.py, src/sif/mcp/watch_host.py: the `unreadable <dir>` and `empty-scan <n>` events are the only presentation channel"
---

<objective>
Make `sif index update` and the pre-search drift walk unable to treat a scan they could not complete as "every file was deleted" (issue #8).

Root cause (verified at HEAD 8e21a51d): `FileScanner.scan` uses pathlib's recursive glob, which silently stops at a directory whose listing raises PermissionError, so an unreadable root yields zero files while `Path(root).exists()` stays True. `IncrementalIndexer.update_collection` only guards a missing root, so its removal sweep then deletes every stored document, chunk and vector. `detect_drift` has the same blind spot.

Purpose: stop silent mass deletion of indexed data caused by a permissions problem or by any empty scan of a populated collection.

Output: an unreadable-aware single-pass scanner, two guards in the incremental core plus one in drift detection, a `--allow-empty-scan` opt-out on `sif index update`, visible notices in every host, tests that use fake directory listings on temp dirs, regenerated CLI docs, and three atomic commits.

Scope boundaries (locked, from the owner's description):
- OUT OF SCOPE: a deletion-fraction cap (issue suggestion 3) and any interactive confirmation. `update_paths` (stat-based per path) is untouched. `collection ls` keeps listing whatever the scan returns.
- Never run a SIF write command (`index update`, `index embed`, `collection ...`) against the real local index or real collections. Every experiment uses temp directories; any manual CLI run sets `SIF_DB_PATH` and the cache directory to temp locations.
- No new dependency, no schema change, no checkpoint, no prompt. Do not touch Phase 27 artifacts, ROADMAP.md, STATE.md or any other `.planning/` file.
- Deletion-fraction heuristics, notice rendering in `collection ls` and a changelog entry are not part of this task.
</objective>

<execution_context>
@~/.claude/gsd-core/workflows/execute-plan.md
@~/.claude/gsd-core/templates/summary.md
</execution_context>

<context>
@CLAUDE.md
@src/sif/indexing/scanner.py
@src/sif/indexing/incremental.py
@src/sif/indexing/drift.py
@src/sif/cli/commands/index.py

Planning-time observations (live, 2026-12-03, branch dev at HEAD 8e21a51d, clean tree):

- Baselines at HEAD: `ruff check src tests`, `ruff format --check src tests` and `ty check src/sif` pass; the seven affected test files pass (149 tests); the full suite reports 3496 passed, 1 skipped in about 144 seconds; `pytest tests/test_docs.py tests/test_hygiene.py` passes (38 tests). Plain `pytest` enforces coverage with `fail_under = 90`.
- Tools on PATH: `pytest`, `ruff`, `ty`, `python` are conda base Python 3.13.9 with the project installed. Never use `.venv/bin/python -m pytest` (no torch there). `python3.11` is 3.11.15, `python3.12` is 3.12.12, `python3.13` is 3.13.9; only the conda interpreter has the project dependencies, so the 3.11 and 3.12 interpreters can run stdlib-only code only.
- `src/sif/indexing/scanner.py` imports only the standard library at module level; the settings import inside `_combined_ignore_patterns` is lazy. That is why the parity oracle can load this one file in isolation under a bare interpreter (validated: stub `sif`, `sif.indexing`, `sif.config`, `sif.config.settings` in `sys.modules`, then `importlib.util.spec_from_file_location` on the file).
- Recursive-glob facts verified with probes under 3.11, 3.12 and 3.13: an unreadable root yields no entries while `is_dir()` stays True (the bug); PermissionError is swallowed on every version; other OSErrors raise on 3.11 and are swallowed on 3.12 and 3.13. The result ORDER differs per version (3.11: each directory's entries, then its subdirectories; 3.12: level order; 3.13: stack order), so no single order equals every previous order. This plan pins directory-level pre-order (the 3.11 order, the `os.walk` top-down order) and asserts exact order equality against the recursive glob only on 3.11 and only for patterns whose non-final components are all `**` (the default `**/*.md` family).
- Other version-dependent shapes, and the rule this plan adopts (validated by a prototype against all three interpreters): a pattern ending in `**` matches directories only on 3.11 and 3.12 but files too on 3.13 — adopt the documented glob rule (`**` matches zero or more components), which equals 3.13 for every shape except the pathological `**/*/**` family (3.13 emits duplicates there), which is out of the contract. A `**` inside a component (`a**b`) raises ValueError on 3.11 and 3.12 and acts like `*` on 3.13 — adopt 3.13. A trailing separator matches directories only (no files) on every version. An absolute pattern raises `NotImplementedError("Non-relative patterns are unsupported")` on every version — keep raising it. `..` components let the recursive glob leave the root on every version; the new walk never leaves the root, so such components match nothing.
- Symlinks (validated on all three versions): `**` never enters a symlinked directory, but an explicit non-final component does (for example `*/*.md` lists the files inside a symlinked directory). Parity therefore requires entering symlinked directories only through explicit components, with the hop bound defined in Task 1. The tree used for validation included a symlink loop (`cycle` pointing at an ancestor); the bound terminates it.
- Two implementation traps the prototype exposed, both caught by the parity comparison: (1) when the membership rule is evaluated as a table over (pattern component, path component), a `**` row must be filled from the highest path index downward because entry j depends on entry j+1 of the same row; (2) the path index of the first symlinked directory on the current path must keep the EARLIEST value when a later symlinked directory is entered — resetting it to the later index makes `**` cross symlinks.
- Performance of the full scan pipeline (walk plus the existing `is_file()` and ignore filters) on 5,000 synthetic files, 4,000 matching: HEAD implementation 92 to 99 ms on 3.11 and 3.13; the explicit walk with the fast path described in Task 1: 75 to 95 ms. A naive walk that builds a relative-path tuple and a `Path` for every entry is about eight times slower on 3.13, which is why the fast path is mandatory. `detect_drift` runs this scan before every CLI search.
- Existing tests that delete a collection's only file and expect the sweep, observed now: `tests/unit/indexing/test_incremental.py::TestIncrementalIndexer::test_removed_file_purges_embeddings_before_document_delete` (calls `indexer.update_collection(coll)` after `doc_file.unlink()`) and `tests/integration/test_embed_idempotency.py::TestRemovalPurgesEmbeddings::test_removed_file_leaves_no_embeddings` (calls `_invoke_update(db_path, settings, [])` after `doc_file.unlink()` and asserts `Removed: 1`). Both must opt in explicitly once the guard exists (Task 2). The other tests that delete files go through `update_paths` or keep other files, so the guards do not touch them.
- `IncrementalIndexer.update_collection` callers: `src/sif/cli/commands/index.py` (`update_cmd`, passes `force`) and `src/sif/indexing/watcher.py` (`_run_reconcile`, passes no keyword). The watcher's startup seam reuses the CLI renderer `_render_index_event`; its steady state uses `_render_watch_event` in `src/sif/cli/commands/watch.py`, and the MCP watch host uses `_render_event` in `src/sif/mcp/watch_host.py`. Both drop unknown event codes silently today and render the `missing` code always.
- The D-09 convention marker is written in `update_collection` when `migrating and failed_stored == 0`; test helpers `_marker`, `_downgrade_to_legacy`, `_seed_collection`, `_open_indexer`, `_doc_paths` already exist in `tests/unit/indexing/test_incremental.py`.
- Docs: `docs/cli-reference.md` and `docs/configuration.md` are generator-owned. `make docs-generate` runs `python scripts/generate_cli_ref.py` and then `python scripts/generate_config_ref.py`. HAZARD found now: at HEAD the committed `docs/configuration.md` carries 68 lines ("Environment variables", "Config file format") that the configuration generator does not produce (added by hand in commit be6c7ead), so running it deletes those lines. Task 3 therefore runs the CLI generator only. The docs CI gate (`git diff --exit-code docs/cli-reference.md docs/configuration.md` after both generators) is already broken at HEAD for that reason; fixing it is a separate task. Running `python scripts/generate_cli_ref.py` at HEAD leaves `docs/cli-reference.md` unchanged.
- New console strings in `src/sif/cli/commands/index.py` stay ASCII (legacy Windows consoles are GBK; the changelog records an earlier crash on this path). Escape every payload with `rich.markup.escape`, as the neighbouring branches do (IN-01).
- **COMMIT OWNERSHIP (overrides the executor's default `task_commit_protocol` for this plan):** each task ends with ONE explicit `git commit` whose subject and body are given in that task. That commit IS the task's commit: do NOT run any additional automatic per-task commit, do NOT commit with a generated `{type}({phase}-{plan})` subject, and never stage anything outside the task's `<files>` list. The evaluation scope of this quick task is found with `git log --fixed-strings --grep=quick-261203-bkr`, so the literal quick id must be the scope of every subject.
- Safety for manual checks: tests already isolate the index under temp directories. Any manual CLI experiment must point the CLI at a temp index with the `--index` option, or set `SIF_DB_PATH` and the cache directory to temp locations.
</context>

<tasks>

<task type="auto" tdd="true">
  <name>Task 1: Make FileScanner.scan a single-pass walk that reports unreadable directories and keeps recursive-glob parity</name>
  <files>src/sif/indexing/scanner.py, tests/support/scanner_rglob_parity.py, tests/unit/indexing/test_scanner.py</files>
  <precondition>`python3.11`, `python3.12` and `python3.13` resolve on PATH (3.11.15, 3.12.12 and 3.13.9 at planning time) and `src/sif/indexing/scanner.py` still imports only the standard library at module level.</precondition>
  <reversibility rating="reversible">Pure code change with a committed parity oracle; the only semantic choices (pinned order, documented `**` rule, `..` never leaving the root) are listed in the context and can be revisited by editing one file.</reversibility>
  <behavior>
    - Scan a tree where listing one subdirectory raises PermissionError (faked through the module-level `scandir` name): readable files are returned in the normal order and `unreadable_dirs` equals that one directory.
    - Fake the listing of the root itself: `files` is empty and `unreadable_dirs` equals the resolved root.
    - Fake a non-PermissionError `OSError` (for example EIO) for one subdirectory: it is counted in `unreadable_dirs`, nothing is raised, readable files are returned.
    - A fake entry whose `is_dir()` raises a non-ignored `OSError` (for example EACCES): the entry path is recorded in `unreadable_dirs` and the entry is skipped.
    - Healthy tree: for every pattern in the oracle's stable matrix the set of scanned files equals the recursive glob filtered by `is_file()`, on 3.11, 3.12 and 3.13; the order equals directory-level pre-order; on 3.11 the list is exactly the recursive glob's list for patterns whose non-final components are all `**`.
    - Healthy tree, default pattern: the number of `scandir` calls equals the number of real directories (root included, symlinked directories not entered).
    - Edge patterns: absolute raises `NotImplementedError`; trailing separator, empty and `..` patterns return no files; a pattern ending in `**` follows the documented glob rule on every interpreter version.
  </behavior>
  <action>
    Replace the pathlib recursive-glob call inside `FileScanner.scan` with one explicit traversal that cannot silently skip a directory. `matches`, `_combined_ignore_patterns`, `_should_ignore`, `get_stats` and the `scanned_dirs` contract (the resolved root only) stay as they are.

    1. `ScanResult`: append ONE field as the last one, `unreadable_dirs: list[Path] = field(default_factory=list)` — directories whose listing raised `OSError` (PermissionError included), in discovery order, each recorded once, empty on a fully readable tree. Keep `__post_init__` and the existing field order so `ScanResult()` and `ScanResult(files=[...])` keep working. Update the class docstring.

    2. Imports: add `from os import scandir` at module level and call it unqualified, so tests can patch `sif.indexing.scanner.scandir`. Module-level imports stay standard-library only (the parity oracle loads this file in isolation under interpreters that lack the project dependencies). Respect the project's ruff limits for `src` (mccabe at most 10, at most 5 arguments per function, full type annotations, docstrings on new methods, line length 100).

    3. Pattern compilation (a small private helper or dataclass built once per `scan()` call):
       - Raise `NotImplementedError("Non-relative patterns are unsupported")` when the pattern is absolute — detect it the way pathlib does: `PureWindowsPath(pattern)` on Windows, `PurePosixPath(pattern)` elsewhere, truthy `drive` or `root`.
       - Split on `/` (and on `\` on Windows); drop empty and `.` components. A trailing separator, or no component at all, means the pattern can match no file: the compiled matcher rejects every entry, but the walk still runs so unreadable directories are still reported.
       - Count the non-`**` components before the last component; call this the explicit-intermediate count.

    4. Membership rule for an entry whose path relative to the root has components x1..xd and the compiled pattern has components P1..Pn: an implicit leading `**` is prepended; `**` consumes zero or more consecutive components; every other component consumes exactly one path component compared with `fnmatch.fnmatch` (platform case folding, `*` never crosses a separator, so a `**` inside a component behaves as `*`). A `**` may consume component j only when j is the entry's own last component or when no symlinked directory sits at index at most j on the current path. Components named `..` never match because the walk never leaves the root.
       - Mandatory fast path: when every component before the last is `**` (the default `**/*.md` family and every single-component pattern), membership is `fnmatch.fnmatch(entry.name, last_component)` and symlinked directories are never entered. In this path the per-entry work is exactly one name test and one `entry.is_dir(follow_symlinks=False)` call; build a `Path` only for matching entries and build no relative-path tuple.
       - General path (explicit intermediate components present): evaluate the rule as a table over (pattern component, path component). Fill each `**` row from the highest path index downward (row entry j depends on entry j+1 of the same row). Track the path index of the EARLIEST symlinked directory on the current path (none means no constraint) and pass it down unchanged through real directories and through later symlinked directories.

    5. The walk — one traversal, directory-level pre-order: list a directory once (`with scandir(...) as it: entries = list(it)`, the iterator closed before any recursion), evaluate its entries in listing order, then descend into its subdirectories in listing order. Matching entries of any type are candidates; `scan()` keeps applying the existing `is_file()` filter and then `_should_ignore` exactly as today, and `file_count = len(files)` as today.
       - Real directories are always entered. A symlinked directory is entered only when the explicit-intermediate count is at least 1, and only while the number of symlinked-directory components on the current path is at most that count (each needs its own explicit pattern component; this is the same bound the recursive glob has and it terminates symlink loops).

    6. Unreadable handling — the walk never raises for a filesystem error:
       - `OSError` while listing a directory (PermissionError included): append that directory to `unreadable_dirs`, contribute nothing from beneath it, continue with the siblings.
       - `OSError` from `entry.is_dir()` / `entry.is_symlink()` whose errno is in pathlib's ignored set (ENOENT, ENOTDIR, EBADF, ELOOP; winerror 21, 123, 1921): treat the entry as a non-directory and let the existing `is_file()` filter decide.
       - Any other `OSError` from those two calls: append the entry path to `unreadable_dirs` and skip the entry.

    7. Create `tests/support/scanner_rglob_parity.py`, a standard-library-only oracle (no pytest import; the `tests/**` per-file ruff ignores apply). Public names, used by Task 1's tests:
       - `STABLE_PATTERNS`: patterns whose membership is identical on 3.11, 3.12 and 3.13. Use exactly this matrix: `**/*.md`, `*.md`, `*.MD`, `**/*`, `*`, `sub1/*.md`, `**/sub1/*.md`, `**/deep/*.md`, `*/*.md`, `*/*/*.md`, `**/*.md/`, `*.md/`, `sub1/`, `a.md/`, `?.md`, `**/[ab]*.md`, `.hidden.md`, `**/.hidden.md`, `**/*.m[a-d]`, `empty_dir`, `**/empty_dir`, `sub1/deep`, `**/*.txt`, `linkdir/*.md`, `**/link.md`, `**/linkdir`, `README`, `**/note[[]1].md`, `./a.md`, `**/**/a.md`, `axxb/*.md`.
       - `RULE_PATTERNS`: patterns asserted against the documented rule instead of the recursive glob: `**`, `**/**`, `sub1/**`, `sub2/**`, `**/linkdir/**`, `a**b/*.md`, `""`, `.`, `../*.md`, `sub1/../a.md`.
       - `build_tree(root)`: the fixture — `a.md`, `b.txt`, `.hidden.md`, `.md`, `x.MD`, `q.md`, `name with space.md`, `unîcode-ñ.md`, `dir.md/inside.md` (a directory whose name matches the file pattern), `sub1/{s1.md, z.txt, README, note[1].md, deep/d.md, deep/dd/deeper.md}`, `sub2/{s2.md, more.md}`, an empty `empty_dir`, `axxb/in.md`, and symlinks `linkdir` to `sub2`, `link.md` to `a.md`, `broken.md` to a missing target, `sub1/deep/cycle` to `sub1/deep` (a loop). No name may match a default ignore pattern. When `os.symlink` raises `OSError` (Windows without symlink rights) skip that symlink and continue.
       - `rglob_files(root, pattern)`: the oracle list — recursive glob filtered by `is_file()`.
       - `preorder_entries(root)`: the reference listing — every entry, a directory's own entries in listing order then its subdirectories in listing order, descending into symlinked directories too; the only loop guard is never to descend into a symlinked directory whose resolved path is already an ancestor of the current path (so `linkdir` is listed and `sub1/deep/cycle` is not).
       - `compare(scanner, root) -> list[str]`: runs every pattern of both groups on the built tree and returns human-readable failures (empty list means parity). For each stable pattern: sorted membership equals the sorted oracle; with `pinned` the reference listing filtered to the oracle's members, the scan order restricted to the paths in `pinned` equals `pinned` (paths reachable only through the looped symlink are not order-pinned); and, when `sys.version_info` is older than 3.12 and every non-final component is `**`, the scan list equals the oracle list exactly. For each rule pattern: the scan result equals the expectation derived from the documented rule — for `**` and `**/**`: every regular file found by listing real directories only; for `sub1/**` and `sub2/**`: that set restricted to paths under the directory; for `**/linkdir/**`: when symlinks exist, the regular files under `linkdir/`, else none; for `a**b/*.md`: every `.md` directly inside a directory whose name matches `a*b` under `fnmatch`; for `""`, `.`, `../*.md` and `sub1/../a.md`: no files. On 3.13 or newer, `**`, `**/**`, `sub1/**`, `sub2/**` and `**/linkdir/**` must also equal the sorted oracle. The oracle was rehearsed against a correct implementation (0 failures on 3.11, 3.12, 3.13) and against three deliberately broken ones (12, 1 and 13 failing checks), so a non-empty failure list always means a real defect.
       - `main() -> int`: locate `src/sif/indexing/scanner.py` from `__file__`, load it in isolation (stub `sif`, `sif.indexing`, `sif.config` as empty modules and `sif.config.settings` with a `get_settings` returning an object whose `watch_ignore_patterns` is an empty list, then `spec_from_file_location`), build the fixture in a `tempfile` directory, run `compare`, write the result with `sys.stdout.write` (one line per failure, or `parity OK <version>`), return 0 on parity and 1 otherwise.

    8. Tests in `tests/unit/indexing/test_scanner.py`, new class `TestUnreadableAwareScan`. Build small temp trees; fake unreadable directories by wrapping the real `os.scandir` in a function that raises for one given directory and delegates otherwise, and patch it with `monkeypatch.setattr("sif.indexing.scanner.scandir", fake)`. Never rely on chmod. Required tests:
       - `test_unreadable_subdirectory_is_counted_and_readable_files_are_still_returned` (PermissionError; `unreadable_dirs == [that directory]`, the other files present, `scanned_dirs` unchanged).
       - `test_unreadable_root_is_counted_and_yields_no_files`.
       - `test_non_permission_oserror_during_traversal_is_counted_not_raised` (EIO).
       - `test_entry_stat_oserror_is_counted_and_entry_skipped` (a fake entry object with `name`, `path`, `is_dir` raising `OSError(errno.EACCES, ...)` and `is_symlink`).
       - `test_scan_lists_each_real_directory_exactly_once` (counting wrapper around the real `scandir`; default pattern on the oracle's fixture; the count equals the number of real directories including the root, symlinked directories excluded).
       - `test_scan_matches_rglob_over_pattern_matrix` (build the oracle fixture under `tmp_path`, stub `sif.config.settings.get_settings` to return `Settings(watch_ignore_patterns=[])` as the existing watch-ignore test does, assert `compare(scanner_module, root) == []`; the failure list is printed through the assertion message).
       - `test_edge_patterns_are_pinned` (absolute pattern raises `NotImplementedError`; trailing separator, empty and `..` patterns return no files while still reporting an unreadable root).

    9. Measure once (not a gate, numbers go into the SUMMARY): on a temp tree of 5,000 files with 4,000 matching the default pattern, time the HEAD pipeline (recursive glob plus `is_file()` plus `_should_ignore`) against the new `FileScanner().scan` with `timeit`; the new scan must not be slower than 1.3 times the old one. If it is, optimize the fast path (no per-entry allocation) before committing.

    10. Run every command in `<verify>`. Then stage exactly the three files and commit once: `git add -- src/sif/indexing/scanner.py tests/support/scanner_rglob_parity.py tests/unit/indexing/test_scanner.py` followed by `git commit -m "fix(quick-261203-bkr): report unreadable directories from FileScanner.scan" -m "Refs #8"`. The body is exactly that issue reference: no issue-closing keyword, no trailer of any kind, no additional automatic commit.
  </action>
  <verify>
    <automated>
      pytest tests/unit/indexing/test_scanner.py -q --no-cov -p no:cacheprovider
      python3.11 tests/support/scanner_rglob_parity.py
      python3.12 tests/support/scanner_rglob_parity.py
      python3.13 tests/support/scanner_rglob_parity.py
      ruff check src tests
      ruff format --check src tests
      ty check src/sif
      test "$(grep -c 'unreadable_dirs' src/sif/indexing/scanner.py)" -ge 1  # [HEAD=0 EXPECT>=1 @8e21a51d]
      test "$(grep -c -F 'from os import scandir' src/sif/indexing/scanner.py)" -ge 1  # [HEAD=0 EXPECT>=1 @8e21a51d]
      test "$(grep -c 'scanner_rglob_parity' tests/unit/indexing/test_scanner.py)" -ge 1  # [HEAD=0 EXPECT>=1 @8e21a51d]
      test "$(grep -c -F '.rglob(pattern)' src/sif/indexing/scanner.py)" -eq 0  # [HEAD=1 EXPECT==0 @8e21a51d]
      T1_SUBJ=$(git log -1 --format=%s) && printf '%s\n' "$T1_SUBJ" | grep -c -x -F 'fix(quick-261203-bkr): report unreadable directories from FileScanner.scan'  # [HEAD=0 EXPECT==1 @8e21a51d]
      T1_BODY=$(git log -1 --format=%b) && printf '%s\n' "$T1_BODY" | grep -c -x -F 'Refs #8'  # [HEAD=0 EXPECT==1 @8e21a51d]
      T1_MSG=$(git log -1 --format=%B) && printf '%s\n' "$T1_MSG" | grep -c -i 'co-authored-by' | grep -x -c 0  # [HEAD=1 EXPECT==1 @8e21a51d GUARD MUTATION: a co-author trailer added to the task commit]
      T1_CLOSE=$(git log -1 --format=%B) && printf '%s\n' "$T1_CLOSE" | grep -c -i -x -E '(fixes|closes|resolves) #8' | grep -x -c 0  # [HEAD=1 EXPECT==1 @8e21a51d GUARD MUTATION: a closing-keyword line added to the commit body]
      T1_FILES=$(git show --format= --name-only HEAD) && printf '%s\n' "$T1_FILES" | grep -c -x -v -F -e src/sif/indexing/scanner.py -e tests/support/scanner_rglob_parity.py -e tests/unit/indexing/test_scanner.py | grep -x -c 0  # [HEAD=0 EXPECT==1 @8e21a51d]
    </automated>
  </verify>
  <done>
    - `pytest tests/unit/indexing/test_scanner.py -q --no-cov -p no:cacheprovider` passes with the seven new tests; the unreadable-directory tests pass through a patched `scandir` name, never through chmod.
    - `python3.11`, `python3.12` and `python3.13` each run `tests/support/scanner_rglob_parity.py` to exit status 0 and print `parity OK`; the matrix covers the 31 stable patterns and the 10 rule patterns, including symlinks and a symlink loop.
    - `unreadable_dirs`, the module-level `from os import scandir` import and the oracle reference are present (`grep -c` at least 1 each) [HEAD=0 EXPECT>=1 @8e21a51d]; the old recursive-glob call is gone from `src/sif/indexing/scanner.py` (fixed-string count of `.rglob(pattern)` is 0) [HEAD=1 EXPECT==0 @8e21a51d].
    - `ruff check src tests`, `ruff format --check src tests` and `ty check src/sif` pass.
    - HEAD is one commit with subject `fix(quick-261203-bkr): report unreadable directories from FileScanner.scan` and body `Refs #8` (each matched line count 1) [HEAD=0 EXPECT==1 @8e21a51d], zero trailer lines and zero closing-keyword lines, and no file outside the three files of this task in its file list.
    - The SUMMARY records the measured scan timings for the old and new pipelines.
  </done>
</task>

<task type="auto" tdd="true">
  <name>Task 2: Guard the incremental update and the drift walk against unreadable or empty scans, with a CLI opt-out</name>
  <files>src/sif/indexing/incremental.py, src/sif/indexing/drift.py, src/sif/cli/commands/index.py, tests/unit/indexing/test_incremental.py, tests/unit/indexing/test_drift.py, tests/unit/cli/test_index.py, tests/integration/test_embed_idempotency.py</files>
  <behavior>
    - Unreadable root, stored documents: `update_collection` returns `IncrementalResult()` with every stored document still present, logs a warning containing `unreadable` and `incomplete`, emits `unreadable .` after the `scan` event, and leaves the convention marker unwritten.
    - Unreadable subdirectory: stored documents beneath it survive, stored documents whose files were deleted in readable directories are removed, and the marker stays unwritten until the directory is readable again.
    - Empty scan with stored documents (default): nothing removed, a warning containing `skipping the removal sweep` and `--allow-empty-scan`, an `empty-scan <n>` event, collection stats untouched, marker unwritten.
    - Empty scan with stored documents and `allow_empty_scan=True`: the sweep runs and removes them.
    - Empty scan with no stored documents: no warning, no `empty-scan` event.
    - Drift: an unreadable scan reports no stored-but-unseen path and warns with `skipping deleted-file drift`; a new file in the readable part is still reported.
    - CLI: `_render_index_event` prints one yellow line for each new event with the payload escaped and advances the progress task; `update_cmd` keeps the stored document and prints the notice without the flag, and prints `Removed: 1` with `--allow-empty-scan`.
  </behavior>
  <action>
    1. `src/sif/indexing/incremental.py` — `IncrementalIndexer.update_collection`:
       - Add a keyword-only parameter `allow_empty_scan: bool = False` and document it plus the two new progress events in the docstring.
       - Right after the `"scan <n>"` event, when `scan_result.unreadable_dirs` is non-empty: log one warning per collection — `"Collection %s has %d unreadable director(y/ies); documents under them are preserved and the update pass is incomplete: %s"` with the collection path, the count, and up to ten absolute directory paths joined by `", "` followed by `"... and N more"` when truncated. Then emit one `unreadable <dir>` event per directory in traversal order, where `<dir>` is the directory relative to the resolved collection root (the root itself renders as `.`; fall back to the absolute path when it is not inside the root). Compute `protected`: the stored paths (keys of the existing `existing_docs` snapshot) that are equal to or located under one of the unreadable directories, comparing `os.path.normcase` of both sides with a separator-terminated prefix. When `protected` is non-empty log `"Collection %s: %d stored document(s) under unreadable directories were left unprocessed"`. Do this work only when the list is non-empty — the clean path must not touch it.
       - Empty-scan guard, evaluated after the unreadable block: when `scan_result.file_count == 0`, `existing_docs` is non-empty and `allow_empty_scan` is false — log `"Scan of collection %s found no files but %d document(s) are stored; skipping the removal sweep (pass allow_empty_scan=True, or --allow-empty-scan on the CLI, to remove them)"`, emit `empty-scan <n>` with the stored count, and return `IncrementalResult()` immediately: no per-file work, no sweep, no convention marker, no collection-stats update (the same early-return shape as the missing-root guard).
       - Sweep: give `_sweep_removed` a keyword `protected: set[str] | None = None` and make it skip those paths; pass the set computed above. The count of preserved stored documents is `len(protected)` among paths absent from the scan.
       - Convention marker: write it only when `migrating and failed_stored == 0` AND no stored document was left unprocessed by a guard (the empty-scan guard already returns before this point; the unreadable guard contributes its preserved-and-unscanned count). Document the rule in the comment above the marker write.

    2. `src/sif/indexing/drift.py` — `detect_drift`: after the scan, when `scan_result.unreadable_dirs` is non-empty, log `"Collection %s has %d unreadable director(y/ies); skipping deleted-file drift for it (documents preserved): %s"` (same bounded listing as above) and skip the stored-but-unseen loop for that collection only; the new-or-changed loop over the scanned files still runs. Update the module docstring and the function docstring (they describe the missing-root mirror; add the unreadable mirror). Mirror the unreadable-root case naturally: no scanned files, no deleted inference, one warning.

    3. `src/sif/cli/commands/index.py`:
       - `update_cmd`: add `@click.option("--allow-empty-scan", is_flag=True, help="Treat an empty scan as a real deletion: remove stored documents when the scan finds no files (skipped by default)")`, add the `allow_empty_scan: bool` parameter after `force`, and pass `allow_empty_scan=allow_empty_scan` to `update_collection`.
       - `_render_index_event`: add two branches that print and then fall through to the existing `progress.advance(task)`: `empty-scan` prints `  [yellow]Scan found no files but {payload} document(s) are stored; nothing was removed. Re-run with --allow-empty-scan to remove them.[/yellow]`; `unreadable` prints `  [yellow]Cannot read directory {escape(payload)}; documents under it were kept and nothing under it was removed.[/yellow]`. Both strings are ASCII only.

    4. Tests in `tests/unit/indexing/test_incremental.py`, new class `TestScanGuards`, reusing the file's helpers (`_seed_collection`, `_open_indexer`, `_doc_paths`, `_marker`, `_downgrade_to_legacy`, `BODY_ALPHA`, `BODY_BETA`) and the same patched-`scandir` technique as Task 1 (patch `sif.indexing.scanner.scandir`; never chmod). Capture warnings with `caplog.at_level(logging.WARNING, logger="sif.indexing.incremental")`.
       - `test_unreadable_root_preserves_every_stored_document_and_reports_incomplete_pass`: two stored documents, root listing raises PermissionError → both paths still in `_doc_paths`, result equals `IncrementalResult()`, events contain `unreadable .` after `scan 0`, warning text contains `unreadable` and `incomplete`.
       - `test_unreadable_subdirectory_preserves_its_documents_while_readable_deletions_sweep`: documents under `locked/` and under `gone/`; `gone/` is removed from disk, `locked/` cannot be listed → the `gone/` documents are removed, the `locked/` ones survive, an `unreadable locked` event is emitted.
       - `test_empty_scan_with_stored_documents_skips_sweep_and_warns`: one stored document, file deleted → document still stored, result equals `IncrementalResult()`, `empty-scan 1` event, warning contains `skipping the removal sweep` and `--allow-empty-scan`, and `collection.last_indexed_at` unchanged.
       - `test_empty_scan_is_swept_only_with_allow_empty_scan`: same setup, `allow_empty_scan=True` → document removed, `removed == 1`, no `empty-scan` event.
       - `test_empty_scan_without_stored_documents_does_not_warn`: extend the existing `test_empty_scan_reports_zero_counts` with assertions that no `empty-scan` event is emitted and no warning of that logger is captured.
       - `test_convention_marker_stays_unwritten_while_documents_are_preserved`: one document, `_downgrade_to_legacy`, its directory made unreadable → `_marker(...) is None` after the pass; with the listing restored the next pass writes `str(CONVENTION_VERSION)`.
       - Update `test_removed_file_purges_embeddings_before_document_delete`: pass `allow_empty_scan=True` on the second `update_collection` call (the test proves purge-before-delete ordering for an intentional deletion of the last file); change nothing else in it.

    5. Tests in `tests/unit/indexing/test_drift.py` (class `TestDetectDrift`, helpers `_seed_and_index`, `_open`, patched `scandir`):
       - `test_unreadable_root_reports_no_phantom_deletions`: stored documents, root listing raises PermissionError → `report.paths_by_collection == {}`, `report.total_count == 0`, warning contains `skipping deleted-file drift`.
       - `test_unreadable_subdirectory_skips_deleted_inference_but_keeps_new_file_drift`: stored document under `locked/`, a stored document deleted from the readable part, and a new file in the readable part → the report contains only the new file.

    6. Tests in `tests/unit/cli/test_index.py`:
       - In `TestRenderIndexEvent`: `test_empty_scan_event_renders_one_visible_line_and_advances` (one line containing `nothing was removed` and `--allow-empty-scan`, no literal `[yellow]`, `progress.advance` called once) and `test_unreadable_event_escapes_path_and_advances` (`unreadable report[v2].md` keeps the brackets literally).
       - New class `TestEmptyScanGuardCli` with its own temp index: seed the schema and one collection whose directory exists but is empty and holds one stored `Document` row (repositories, as `tests/unit/cli/test_index_locking.py` seeds), patch `sif.config.settings.get_settings`, invoke `update_cmd` through `CliRunner` with `obj={"index_path": db_path}`. `test_update_cmd_keeps_documents_on_empty_scan_and_renders_notice` (no flag: exit code 0, output contains `nothing was removed` and `--allow-empty-scan`, the document row still exists) and `test_update_cmd_allow_empty_scan_flag_sweeps_documents` (`["--allow-empty-scan"]`: output contains `Removed: 1`, the row is gone).

    7. `tests/integration/test_embed_idempotency.py`: in `TestRemovalPurgesEmbeddings::test_removed_file_leaves_no_embeddings` change the second `_invoke_update` call to pass `["--allow-empty-scan"]`; the test keeps proving that an intentional removal leaves no embeddings. Change nothing else in the file.

    8. Run every command in `<verify>`. If any OTHER existing test fails because it deletes a collection's last files and expects the default sweep, update only that test to opt in (`allow_empty_scan=True` or `--allow-empty-scan`) and list it as a deviation in the SUMMARY; do not weaken a guard to make a test pass. Then stage exactly the seven files and commit once: `git add -- src/sif/indexing/incremental.py src/sif/indexing/drift.py src/sif/cli/commands/index.py tests/unit/indexing/test_incremental.py tests/unit/indexing/test_drift.py tests/unit/cli/test_index.py tests/integration/test_embed_idempotency.py` followed by `git commit -m "fix(quick-261203-bkr): guard index update and drift walk against unreadable or empty scans" -m "Refs #8"`. The body is exactly that issue reference: no issue-closing keyword, no trailer of any kind, no additional automatic commit.
  </action>
  <verify>
    <automated>
      pytest tests/unit/indexing/test_incremental.py tests/unit/indexing/test_drift.py tests/unit/cli/test_index.py tests/integration/test_embed_idempotency.py -q --no-cov -p no:cacheprovider
      ruff check src tests
      ruff format --check src tests
      ty check src/sif
      test "$(grep -c 'allow_empty_scan' src/sif/indexing/incremental.py)" -ge 1  # [HEAD=0 EXPECT>=1 @8e21a51d]
      test "$(grep -c 'unreadable_dirs' src/sif/indexing/drift.py)" -ge 1  # [HEAD=0 EXPECT>=1 @8e21a51d]
      test "$(grep -c -F -- '--allow-empty-scan' src/sif/cli/commands/index.py)" -ge 1  # [HEAD=0 EXPECT>=1 @8e21a51d]
      test "$(grep -c 'empty-scan' src/sif/cli/commands/index.py)" -ge 1  # [HEAD=0 EXPECT>=1 @8e21a51d]
      test "$(grep -c -F -- '--allow-empty-scan' tests/integration/test_embed_idempotency.py)" -ge 1  # [HEAD=0 EXPECT>=1 @8e21a51d]
      python -m sif.cli.main index update --help | grep -c -F -- '--allow-empty-scan'  # [HEAD=0 EXPECT>=1 @8e21a51d]
      T2_SUBJ=$(git log -1 --format=%s) && printf '%s\n' "$T2_SUBJ" | grep -c -x -F 'fix(quick-261203-bkr): guard index update and drift walk against unreadable or empty scans'  # [HEAD=0 EXPECT==1 @8e21a51d]
      T2_BODY=$(git log -1 --format=%b) && printf '%s\n' "$T2_BODY" | grep -c -x -F 'Refs #8'  # [HEAD=0 EXPECT==1 @8e21a51d]
      T2_MSG=$(git log -1 --format=%B) && printf '%s\n' "$T2_MSG" | grep -c -i 'co-authored-by' | grep -x -c 0  # [HEAD=1 EXPECT==1 @8e21a51d GUARD MUTATION: a co-author trailer added to the task commit]
      T2_CLOSE=$(git log -1 --format=%B) && printf '%s\n' "$T2_CLOSE" | grep -c -i -x -E '(fixes|closes|resolves) #8' | grep -x -c 0  # [HEAD=1 EXPECT==1 @8e21a51d GUARD MUTATION: a closing-keyword line added to the commit body]
    </automated>
  </verify>
  <done>
    - The scoped pytest run passes: the five new tests in `TestScanGuards`, the extended empty-scan test, the two opt-in updates to existing tests, the two new drift tests, the four new CLI tests, and every other test in those four files.
    - An unreadable root removes nothing and reports an incomplete pass (warning plus `unreadable .` event); an unreadable subdirectory preserves its documents while readable deletions still sweep; an empty scan with stored documents skips the sweep and warns unless `allow_empty_scan=True`; an empty scan without stored documents is silent; the convention marker is never written while a guard left stored documents unprocessed.
    - `detect_drift` performs no deleted-file inference for a collection whose scan was unreadable and still reports new files from the readable part.
    - `python -m sif.cli.main index update --help` lists `--allow-empty-scan` (count at least 1) [HEAD=0 EXPECT>=1 @8e21a51d]; `allow_empty_scan` appears in the incremental core [HEAD=0 EXPECT>=1 @8e21a51d], `unreadable_dirs` in the drift module [HEAD=0 EXPECT>=1 @8e21a51d], the flag and the `empty-scan` branch in the CLI module [HEAD=0 EXPECT>=1 @8e21a51d each].
    - `ruff check src tests`, `ruff format --check src tests` and `ty check src/sif` pass.
    - HEAD is one commit with subject `fix(quick-261203-bkr): guard index update and drift walk against unreadable or empty scans` and body `Refs #8` (each matched line count 1) [HEAD=0 EXPECT==1 @8e21a51d], zero trailer lines and zero closing-keyword lines, touching only the seven files of this task.
  </done>
</task>

<task type="auto">
  <name>Task 3: Surface the guard events in the watch hosts and document the guard</name>
  <files>src/sif/cli/commands/watch.py, src/sif/mcp/watch_host.py, tests/unit/cli/test_watch_cmd.py, tests/unit/mcp/test_mcp_watch_host.py, docs/cli-reference.md, docs/quickstart.md</files>
  <action>
    1. `src/sif/cli/commands/watch.py` — `_render_watch_event`: add two branches next to the `missing` branch, inside the always-visible part (they print without `--verbose`), with the payload escaped exactly like the neighbours: `empty-scan` prints `  [yellow]Scan found no files but {safe_payload} document(s) are stored; nothing was removed[/yellow]`; `unreadable` prints `  [yellow]Cannot read directory: {safe_payload}; documents under it were kept[/yellow]`. Extend the docstring sentence about what always stays visible.

    2. `src/sif/mcp/watch_host.py` — `_render_event`: next to the `missing` branch, log at warning level (stdout stays untouched — it is the JSON-RPC channel): `empty-scan` logs `"mcp watch: empty scan with %s stored document(s); removal sweep skipped (documents preserved)"`, `unreadable` logs `"mcp watch: unreadable directory %s (documents under it preserved)"`.

    3. Tests:
       - `tests/unit/cli/test_watch_cmd.py` (the class that owns `_captured_output`): `test_scan_guard_payloads_stay_visible_and_escaped` — both events render without `--verbose`, the bracketed payload stays literal, the output contains `nothing was removed` and `documents under it were kept`.
       - `tests/unit/mcp/test_mcp_watch_host.py`: `test_scan_guard_events_log_at_warning_and_never_touch_stdout` — `caplog.at_level(logging.WARNING, logger=watch_host.logger.name)` and `capsys.readouterr().out == ""`; both payloads appear in the captured warning records.

    4. Docs:
       - Regenerate ONLY the CLI reference with `python scripts/generate_cli_ref.py` (the exact command the `docs-generate` Makefile target runs for that file). Do NOT run `make docs-generate` or `scripts/generate_config_ref.py`: at HEAD the committed `docs/configuration.md` carries 68 lines the configuration generator does not produce, so running it would delete them — an unrelated change this bug fix must not make. `docs/configuration.md` stays byte-identical. Confirm the regenerated `docs/cli-reference.md` diff is exactly the new `--allow-empty-scan` row for `index update`.
       - `docs/quickstart.md`, section "2. Index Documents": directly after the `--force` example add a short paragraph and one code block. The paragraph must state: a directory SIF cannot read (for example a permissions problem) is reported with a warning and the documents under it are kept — an unreadable directory is never treated as deleted files; when a scan finds no files at all while documents are still stored, SIF removes nothing and prints a notice; SIF never asks for confirmation; the same protection applies to the drift check `sif search` runs before searching. The code block shows the explicit opt-in: `sif index update --collection my-notes --allow-empty-scan` with a one-line comment saying it is only for a collection that was really emptied. Do not hand-edit `docs/cli-reference.md`; do not touch `docs/changelog.md` or any other page.

    5. Run the full quality suite from CLAUDE.md (the commands are in `<verify>`), then stage exactly the six files and commit once: `git add -- src/sif/cli/commands/watch.py src/sif/mcp/watch_host.py tests/unit/cli/test_watch_cmd.py tests/unit/mcp/test_mcp_watch_host.py docs/cli-reference.md docs/quickstart.md` followed by `git commit -m "fix(quick-261203-bkr): surface scan guards in watch hosts and document them" -m "Refs #8"`. The body is exactly that issue reference: no issue-closing keyword, no trailer of any kind, no additional automatic commit.
  </action>
  <verify>
    <automated>
      pytest tests/unit/cli/test_watch_cmd.py tests/unit/mcp/test_mcp_watch_host.py tests/test_docs.py -q --no-cov -p no:cacheprovider
      test "$(grep -c 'empty-scan' src/sif/cli/commands/watch.py)" -ge 1  # [HEAD=0 EXPECT>=1 @8e21a51d]
      test "$(grep -c 'empty-scan' src/sif/mcp/watch_host.py)" -ge 1  # [HEAD=0 EXPECT>=1 @8e21a51d]
      test "$(grep -c -F -- '--allow-empty-scan' docs/cli-reference.md)" -ge 1  # [HEAD=0 EXPECT>=1 @8e21a51d]
      test "$(grep -c -F -- '--allow-empty-scan' docs/quickstart.md)" -ge 1  # [HEAD=0 EXPECT>=1 @8e21a51d]
      python scripts/generate_cli_ref.py && git diff --exit-code docs/cli-reference.md  # [HEAD=0 EXPECT==0 @8e21a51d GUARD MUTATION: a hand edit to docs/cli-reference.md after regeneration]
      Q_CFG=$(git log --fixed-strings --grep=quick-261203-bkr --format=%H -- docs/configuration.md) && printf '%s\n' "$Q_CFG" | grep -c -x -E '^[0-9a-f]{40}$' | grep -x -c 0  # [HEAD=1 EXPECT==1 @8e21a51d GUARD MUTATION: running the configuration generator and committing its 68-line deletion]
      test "$(git rev-list --count HEAD --fixed-strings --grep=quick-261203-bkr)" -eq 3  # [HEAD=0 EXPECT==3 @8e21a51d]
      Q_SUBJ=$(git log --fixed-strings --grep=quick-261203-bkr --format=%s) && printf '%s\n' "$Q_SUBJ" | grep -c -v -E '^fix\(quick-261203-bkr\): ' | grep -x -c 0  # [HEAD=0 EXPECT==1 @8e21a51d]
      T3_SUBJ=$(git log -1 --format=%s) && printf '%s\n' "$T3_SUBJ" | grep -c -x -F 'fix(quick-261203-bkr): surface scan guards in watch hosts and document them'  # [HEAD=0 EXPECT==1 @8e21a51d]
      T3_BODY=$(git log -1 --format=%b) && printf '%s\n' "$T3_BODY" | grep -c -x -F 'Refs #8'  # [HEAD=0 EXPECT==1 @8e21a51d]
      T3_MSG=$(git log -1 --format=%B) && printf '%s\n' "$T3_MSG" | grep -c -i 'co-authored-by' | grep -x -c 0  # [HEAD=1 EXPECT==1 @8e21a51d GUARD MUTATION: a co-author trailer added to the task commit]
      T3_CLOSE=$(git log -1 --format=%B) && printf '%s\n' "$T3_CLOSE" | grep -c -i -x -E '(fixes|closes|resolves) #8' | grep -x -c 0  # [HEAD=1 EXPECT==1 @8e21a51d GUARD MUTATION: a closing-keyword line added to the commit body]
      ruff check src tests
      ruff format --check src tests
      ty check src/sif
      pytest
    </automated>
  </verify>
  <done>
    - The watch CLI renders both guard events without `--verbose` with the payload escaped, and the MCP watch host logs them at warning level with nothing on stdout (the two new renderer tests pass, and so does `pytest tests/test_docs.py`).
    - `--allow-empty-scan` is listed in the generated `docs/cli-reference.md` (count at least 1) [HEAD=0 EXPECT>=1 @8e21a51d], re-running the CLI generator leaves no diff [HEAD=0 EXPECT==0 @8e21a51d GUARD MUTATION: a hand edit after regeneration], the "2. Index Documents" section of `docs/quickstart.md` describes the guard and contains `--allow-empty-scan` [HEAD=0 EXPECT>=1 @8e21a51d], and no commit of this task touches `docs/configuration.md` [HEAD=1 EXPECT==1 @8e21a51d GUARD MUTATION: the configuration generator run and committed].
    - Exactly three commits carry the quick id [HEAD=0 EXPECT==3 @8e21a51d], every subject starts with `fix(quick-261203-bkr): ` [HEAD=0 EXPECT==1 @8e21a51d]; HEAD's subject is `fix(quick-261203-bkr): surface scan guards in watch hosts and document them` and its body is `Refs #8` (each matched line count 1) [HEAD=0 EXPECT==1 @8e21a51d], with zero trailer lines and zero closing-keyword lines.
    - Full quality suite green: `ruff check src tests`, `ruff format --check src tests`, `ty check src/sif`, and `pytest` reports zero failures with at least the HEAD baseline of 3496 passed and 1 skipped (the new tests are additional).
  </done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| Filesystem -> scanner | Directory listings and entry metadata come from the user's tree: permissions, I/O errors, symlinks (including loops) and names with special characters cross here. The scanner must turn every filesystem error into data (`unreadable_dirs`), never into a raised exception or a silently empty result. |
| Scanner -> incremental core / drift walk | The removal sweep and the deleted-file inference act on what the scan reports. An incomplete scan must never be read as deletions. |
| Collection config (pattern, path) -> traversal | A user-supplied glob pattern steers which directories are entered; it must not let the walk leave the collection root or recurse without bound. |
| Core -> hosts | Progress-event payloads carry user paths and names; hosts must escape them before Rich rendering and must never write to the MCP stdio channel. |

## STRIDE Threat Register

Threat IDs are unique within this quick plan; no other PLAN exists in this directory, so numbering starts at T-quick-bkr-01 and the reserved T-quick-bkr-SC is kept.

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-quick-bkr-01 | Tampering | `IncrementalIndexer._sweep_removed` fed by an unreadable or empty scan | high | mitigate | Record unreadable directories in `ScanResult.unreadable_dirs`; preserve stored documents under them; skip the sweep on an empty scan of a populated collection unless `allow_empty_scan=True`; tests in `TestScanGuards` (unreadable root, unreadable subdirectory, empty scan with and without the opt-in) assert stored paths through a fresh connection. |
| T-quick-bkr-02 | Tampering | `detect_drift` deleted-file inference | high | mitigate | Skip the stored-but-unseen loop for a collection whose scan has unreadable directories and warn once; `test_unreadable_root_reports_no_phantom_deletions` and `test_unreadable_subdirectory_skips_deleted_inference_but_keeps_new_file_drift` assert an empty or new-file-only report. |
| T-quick-bkr-03 | Repudiation | D-09 convention marker written after a guarded pass | medium | mitigate | Suppress the marker whenever a guard left stored documents unprocessed; `test_convention_marker_stays_unwritten_while_documents_are_preserved` asserts the marker is absent, then written on the first complete pass. |
| T-quick-bkr-04 | Tampering / Information disclosure | Traversal driven by a user-supplied pattern (symlinked directories, `..` components) | medium | mitigate | The walk never leaves the root; symlinked directories are entered only through explicit pattern components and only as many hops as there are such components; the parity oracle includes a symlink loop and `..` patterns. |
| T-quick-bkr-05 | Denial of service | Deep trees and symlink loops in the walk; descriptor exhaustion | medium | mitigate | Each directory is listed once with the iterator closed before recursion; hop bound as above; `test_scan_lists_each_real_directory_exactly_once` asserts one listing per real directory. |
| T-quick-bkr-06 | Denial of service | `FileScanner.scan` on the pre-search drift path (runs before every CLI search) | medium | mitigate | Single traversal, mandatory fast path for the `**`-prefixed family with no per-entry allocation; the SUMMARY records old-versus-new timings on a 5,000-file tree with a 1.3x bound. |
| T-quick-bkr-07 | Tampering (markup injection) | Progress-event payloads rendered by Rich in the CLI and watch hosts | low | mitigate | Escape every payload with `rich.markup.escape` as the neighbouring branches do; renderer tests use a bracketed payload and assert it stays literal. |
| T-quick-bkr-08 | Information disclosure | Warning lines and notices print local directory paths | low | accept | The paths are the user's own collection directories shown on the user's own terminal or log; no remote party is involved. |
| T-quick-bkr-SC | Tampering | npm/pip/cargo installs | low | accept | This plan installs nothing, adds no dependency and touches no package manifest or lockfile; all verification uses tools already on PATH. |

</threat_model>

<verification>
1. Scanner: `pytest tests/unit/indexing/test_scanner.py -q --no-cov -p no:cacheprovider` passes; `python3.11`, `python3.12` and `python3.13` each run `tests/support/scanner_rglob_parity.py` with exit status 0; `unreadable_dirs` exists and the recursive-glob call is gone from `src/sif/indexing/scanner.py`.
2. Core guards: the scoped pytest run of `test_incremental.py`, `test_drift.py`, `tests/unit/cli/test_index.py` and `test_embed_idempotency.py` passes; `allow_empty_scan` exists in the core, the unreadable guard in the drift module, the flag and the `empty-scan` renderer branch in the CLI; `python -m sif.cli.main index update --help` lists `--allow-empty-scan`.
3. Hosts and docs: the watch-host and docs tests pass; `--allow-empty-scan` appears in the generated `docs/cli-reference.md` (regeneration leaves no diff) and in `docs/quickstart.md`; no commit of this task touches `docs/configuration.md`.
4. Global: `ruff check src tests`, `ruff format --check src tests`, `ty check src/sif` and the full `pytest` run are green (baseline 3496 passed, 1 skipped, plus the new tests); exactly three commits have a `fix(quick-261203-bkr): ` subject, body `Refs #8`, no trailer and no issue-closing keyword; no file outside the three `<files>` lists changed; no write command ran against the real local index.
</verification>

<success_criteria>
- `sif index update` can no longer wipe documents because a collection root or subdirectory was unreadable, or because a scan came back empty while documents were stored: both guards are implemented, tested with fake directory listings on temp directories, and on by default for every host (CLI and watcher reconcile); `--allow-empty-scan` is the only way to let an empty scan remove documents.
- The drift walk reports no phantom deletions for an unreadable scan and says so once.
- Healthy-tree scanning keeps its membership for every tested pattern on Python 3.11, 3.12 and 3.13, keeps a deterministic directory-level pre-order, lists each directory once, and costs no more than the old pipeline within the measured bound.
- Users see the guard in every host (CLI notice, watch CLI line, MCP watch host warning), the CLI reference documents the new option through the generator, and the quickstart explains the behavior.
- Three atomic conventional commits scoped to the quick id reference issue #8 without closing it.
</success_criteria>

<output>
Create `.planning/quick/261203-bkr-fix-index-update-wiping-documents-on-an-/261203-bkr-SUMMARY.md` when done
</output>
