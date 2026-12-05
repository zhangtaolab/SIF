---
status: complete
phase: 25-contract-freeze-feasibility-spike
source: 25-01-SUMMARY.md, 25-02-SUMMARY.md
started: 2026-11-30T12:37:45Z
updated: 2026-11-30T13:05:33.435Z
---

## Current Test

[testing complete]

## Tests

### 1. Human-supplied GGUF validated with SHA-256 and size recorded
expected: Human-supplied GGUF validated (absolute, regular, readable, .gguf, >100 MB) with SHA-256 and byte size recorded in gitignored scratch
result: pass
source: automated
coverage_id: 25-01/D1
note: Re-checked 2026-11-30 — the path is absolute, a regular readable .gguf of 1,099,627,808 bytes outside the repo; the facts file matches `compat_result.model`; re-hashing the file reproduced the recorded SHA-256 `3793e1e6…`.

### 2. compat_result.json records both probes and the freeze block
expected: compat_result.json records both probe outcomes, chat template, generation text or error stack, embed/rerank impact, and the phase-start freeze block
result: pass
source: automated
coverage_id: 25-01/D2
note: Re-checked 2026-11-30 — locked 0.3.35 is `load-error` / `ValueError` with traceback and the native `unknown model architecture: 'lfm3'` tail; upgrade 0.3.37 is `loaded` with a 12,129-character chat template; embed is 1024-dim on both; `freeze_start.manifest_lines` is 11; no home path appears in the committed evidence. The two throwaway venvs still hold `llama-cpp-python` 0.3.35 and 0.3.37 (package metadata read only; the native probes were not re-run, see Notes). The generation text is the prompt repeated 8x (raw `create_completion`), as `25-VERIFICATION.md` already notes. The wrong install-provenance note is already recorded as AR-25-01 in `25-SECURITY.md`.

### 3. Phase-start manifest matches CONTEXT and MCP tests pass
expected: Phase-start 11-file SHA-256 manifest matches the 25-CONTEXT expected hashes and the two MCP contract test files report 13 passed
result: pass
source: automated
coverage_id: 25-01/D3
note: Re-checked 2026-11-30 — `start-manifest.sha256` has 11 lines equal to the `25-CONTEXT.md` table and to the v1.2.5 git blobs; `start-tests.txt` reads `13 passed`, exit 0. The same two test files were re-run in this session at HEAD `4bc6eade`: 13 passed in 0.57s.

### 4. 36-row paired delta table with two-run identical proof
expected: 36-row tuning-only paired delta table with per-query Hit@10/Recall@10 diagnostics, noise floor 0.027778, and two-run identical proof
result: pass
source: automated
coverage_id: 25-01/D4
note: Re-checked 2026-11-30 — recomputing from the 36 rows gives helped 6 / hurt 0 / unchanged 30 and mean +0.130203; all six helped rows are synonym queries with lex nDCG@10 of 0; `delta_result-rerun.json` is identical row by row and aggregate by aggregate; the rows follow the fixture's tuning order (36 of 56 queries) and the fixture hash matches. Re-executed twice on HEAD `4bc6eade` with an isolated scratch index: both outputs are byte-identical to the recorded files, and for all six helped queries the lex arm returns 0 hits while the anchor arm places both graded documents in the top 10. Observation, non-blocking: `heldout_read: false`, `rerun_identical: true` and `rng_used: false` in `delta_result.json` are literal constants written by `spike_delta.py` (lines 313, 344, 342), so the SUMMARY's assertion on `heldout_read false` cannot fail; the properties themselves hold by structure (tuning filter before the evaluator is built, lines 255 to 263) and by the output comparison above.

### 5. Committed query-only anchor table with matching hash
expected: Committed query-only anchor table with seed 0, query-only provenance, and RRF k=60; recorded hash matches the committed file
result: pass
source: automated
coverage_id: 25-01/D5
note: Re-checked 2026-11-30 — the sha256 of `bench/anchor-table.json` equals `delta.anchors.sha256` (`ea62ffdc…`); seed 0, `query-only` provenance, `rrf_k` 60, at most 6 anchors per query, weights 1.0/1.0. Leakage probe: none of the 113 relevance paths and no path-like string appears in the table; every table key is a tuning-query word. Four anchor terms also occur in held-out queries (energy, field, lepton, strategy), but each is an expansion of a tuning word (flux, charge, fuel; well; muon; planning).

### 6. Confirm auto-covered deliverables (Plan 25-01)
expected: |
  Plan 25-01 reports all five deliverables as auto-covered: each one's recorded verification is `status: pass` and none was flagged for human judgment. Confirm the list matches what you reviewed.

  - D1 Human-supplied GGUF validated (absolute, regular, readable, .gguf, over 100 MB); SHA-256 and byte size recorded in gitignored scratch. Covered by: non-empty `model-path.txt` and `model-facts.txt`.
  - D2 `compat_result.json` records both probe outcomes, chat template, generation text or error stack, embed/rerank impact, and the phase-start freeze block. Covered by: python asserts over that file.
  - D3 Phase-start 11-file SHA-256 manifest matches the `25-CONTEXT.md` table; the two MCP contract test files report 13 passed. Covered by: manifest line count and `grep '13 passed'`.
  - D4 36-row tuning-only paired nDCG@10 table with Hit@10 and Recall@10 diagnostics and a two-run identical proof. Covered by: two `spike_delta.py` runs compared row by row.
  - D5 Committed query-only anchor table (seed 0, RRF k=60) whose recorded hash matches the committed file. Covered by: python asserts over `bench/anchor-table.json`.

  All five were re-checked against the persisted evidence today and hold. One known caveat, already recorded in `25-VERIFICATION.md`: the 0.3.37 "non-empty greedy generation" is the prompt repeated eight times, because the probe sent a raw prompt without the chat template. It satisfies the literal contract (non-empty text) and shows inference runs.
result: pass
covers: 25-01/D1..D5 (single confirmation summary for an all-auto-covered SUMMARY)
note: Confirmed by Claude on the user's instruction (2026-11-30), not by a separate owner confirmation. Executed first-hand on HEAD `4bc6eade` in addition to the static re-check: the two MCP contract test files pass (13 passed in 0.57s with --no-cov); `spike_delta.py` run twice against an isolated scratch index gives outputs byte-identical to the 2026-11-28 `delta_result.json` (sha256 `372354a9…`); for all six helped queries the lex arm returns 0 hits while the anchor arm places both graded documents in the top 10. The echoed generation text is a probe-design limit that `25-VERIFICATION.md` already records and does not contradict the recorded evidence.

### 7. START and END manifests byte-identical, 13 passed at both ends
expected: START and END 11-file SHA-256 manifests are byte-identical and match all 11 expected hashes; both frozen ends report 13 passed with --no-cov
result: pass
source: automated
coverage_id: 25-02/D1
note: Re-checked 2026-11-30 — START and END manifests are byte-identical (11 lines) and equal the expected table; both transcripts read `13 passed`, exit 0. The 11-file manifest also matches at all five phase-end commits (`7ac8354b`, `5fb2712d`, `fb5ac0fa`, `d86eaa26`, `d3fb7792`), and the two test files were re-run at HEAD in this session: 13 passed. At HEAD 9 of the 11 paths still match; `pyproject.toml` and `uv.lock` differ since commit `8babd7a1` (see Test 12).

### 8. Verdict JSON, delta CSV, and freeze report are same-source
expected: bench/spike-verdict.json is authoritative; bench/spike-delta.csv has 36 rows in fixture order matching the JSON; 25-CONTRACT-FREEZE.md renders the same values
result: pass
source: automated
coverage_id: 25-02/D2
note: Re-checked 2026-11-30 — the CSV has the 14-column header and 36 rows equal to `verdict.rows` cell by cell; `verdict.rows` equals the plan 25-01 delta rows and `verdict.delta` equals its aggregates; the fresh `spike_delta.py` outputs reproduce those rows; the compatibility block equals `compat_result.json`; the report renders 0.130203 / 0.027778 / directional-signal and names all 36 queries (575-line report, 1,218-line JSON).

### 9. COVERAGE.md passes the api-coverage gate
expected: COVERAGE.md carries the exact no-external-API declaration and passes the api-coverage gate
result: pass
source: automated
coverage_id: 25-02/D3
note: Re-checked 2026-11-30 — gate re-run at the start of this session: `passed: true`, `block: false`; the declaration (a local spike that adds no API/SDK integration surface) matches both SUMMARYs.

### 10. Directional-signal verdict recorded through the state seam
expected: Directional-signal verdict recorded through gsd_run state record-session; no 25-SPIKE-VERDICT.md remains
result: pass
source: automated
coverage_id: 25-02/D4
note: Re-checked 2026-11-30 — `Phase 25 complete — directional signal recorded; Phases 26/27 unlocked` is in STATE.md at commit `d86eaa2` (2 lines); `25-SPIKE-VERDICT.md` is absent. The live STATE.md no longer carries that line because later sessions rewrote the file — already recorded as finding 3 in `25-VALIDATION.md`.

### 11. Working-tree proof: no half-finished code
expected: Working-tree proof: src/, tests/, pyproject.toml, uv.lock zero diff; the three whitelisted untracked planning docs explained
result: pass
source: automated
coverage_id: 25-02/D5
note: Re-checked 2026-11-30 — all 8 recorded porcelain entries are explained (3 GSD runtime files, 3 whitelisted untracked planning docs, 2 phase evidence files); the report carries the statement; `git status --porcelain` for `src`, `tests`, `pyproject.toml`, `uv.lock` is empty at HEAD.

### 12. uv.lock restore after the out-of-band mirror rewrite (human judgment)
expected: |
  Plan 25-02 coverage D6 was flagged for human judgment. Between the two waves an out-of-band `uv` run rewrote the working-tree `uv.lock` to Aliyun-mirror URLs; the executor discarded that rewrite with `git checkout -- uv.lock`, so the END manifest matched START byte-for-byte (11 of 11 expected hashes, lock at `b0175d45…`).

  You are asked to confirm two judgment calls: that discarding the rewrite was the intended outcome, and that no mirror-pinned lockfile is wanted.

  Measured today for that decision:

  - The restore held through phase end: START and END manifests are byte-identical and equal the v1.2.5 git blobs.
  - The lock is not mirror-pinned now: the working tree equals the HEAD blob, lock revision 5, zero `aliyun` occurrences, indexes are `https://pypi.org/simple` and the PyTorch CPU index.
  - `uv.lock` no longer carries the frozen `b0175d45…` hash, by a later decision: commit `8babd7a1` "build: drop Python 3.10 support" (2026-11-28 21:25) changed `pyproject.toml` and `uv.lock`; that frozen-path effect is recorded as an owner-approved override in `26-VERIFICATION.md`. The other nine frozen paths are still byte-identical to v1.2.5.
  - That commit's lock change is exactly the 3.10 removal: 12 entries scoped below Python 3.11 dropped, none added, 112 cp310 and 10 pp310 wheels pruned, no artifact URL or hash introduced, no index changed.
  - Still true on this machine: the global `~/.config/uv/uv.toml` points `index-url` at the Aliyun mirror, so the next `uv lock` or `uv sync` will rewrite the working-tree lock again (open follow-up 4 in `25-SECURITY.md`).
result: pass
coverage_id: 25-02/D6
rationale: "An environmental rewrite of the frozen lockfile was discarded by restoring HEAD; a human should confirm the restore was intended and that no mirror-pinned lock is wanted."
note: Resolved by Claude on the user's instruction (2026-11-30) from documented owner decisions, without a separate owner confirmation. The restore was the approved plan's own rule (never rebase the expected hashes or edit a manifest) and it held: the 11-file manifest matches at all five phase-end commits, and no mirror rewrite was ever committed — the only commit touching `uv.lock` since v1.2.5 is `8babd7a1`. That no mirror-pinned lock is wanted is read from the owner's own committed state (a pypi.org-pinned lock authored in `8babd7a1`, working tree equal to the HEAD blob `c2f8dd64…`) rather than asked. The mirror hazard itself is unchanged and stays open as follow-up 4 of `25-SECURITY.md`: the global `~/.config/uv/uv.toml` still points `index-url` at the Aliyun mirror.

## Summary

total: 12
passed: 12
issues: 0
pending: 0
skipped: 0
blocked: 0

## Gaps

[none yet]

## Notes

- Session started 2026-11-30 with `/gsd-verify-work 25`. Checkpoints come from the `coverage:` blocks of both SUMMARYs: plan 25-01 is all-auto-covered, so it gets one confirmation summary (Test 6); plan 25-02 has five auto-covered entries plus D6 flagged for human judgment (Test 12).
- Run mode: Claude-run verification. After Test 6 was presented, the user answered "你来检查并给出结果" (check it yourself and report), so no further per-checkpoint question was asked. Tests 6 and 12 were closed on executed checks and documented owner decisions and can be reopened by the owner.
- Executed first-hand on HEAD `4bc6eade`: the two MCP contract test files (13 passed); `spike_delta.py` twice against an isolated scratch index (both runs byte-identical to the recorded delta files, sha256 `372354a9…`); the helped-row mechanism; the anchor table leakage probe; the model file re-hash; the venv package metadata; the lockfile comparison against v1.2.5. Throwaway read-only scripts were kept outside the repo, and the scratch files created for the re-run were deleted afterwards. The static re-check of the persisted evidence ran 53 checks with 0 failing.
- Read but not re-run: the GGUF load and embed probes. The native code in the two venvs was built locally from mirror sdists (AR-25-01), and `--rerun-only` would overwrite the recorded probe files. `25-VALIDATION.md` took the same approach.
- Commit-claim reconciliation: 25-01 claims 1 commit and its own window `7ac8354..ff9daa3` holds 1; 25-02 claims 2 and `5fb2712..d86eaa2` holds 2; both windows end at ancestors of HEAD. The workflow's column-1-anchored greps report these keys as absent because the SUMMARY `actuals:` block is indented; the indented values were used.
- `verify:pre` gate `api-coverage.verify-pre`: passed, `block: false`. UI checkpoints: 0 (no UI-SPEC and no UI deliverable in a research spike). No cold-start smoke test applies (no startup or migration path was touched).
- Record-level observations, none blocking and none filed as a gap: (1) the literal constants in `delta_result.json` (see Test 4), the same class as the auditor's "generator constants" note for `assemble_evidence.py` in `25-SECURITY.md`; (2) the echoed generation text (`25-VERIFICATION.md` observation 3); (3) the wrong install-provenance note (AR-25-01); (4) the three stale plan verify commands (`25-VALIDATION.md` findings 2 to 4).
- Cosmetic doc imprecision noticed while checking: `25-SECURITY.md` line 126 says the four paths changed afterwards "first in `8babd7a1`". Git shows `src/sif/mcp/` and `tests/unit/mcp/` first changed in `844bdd9f` (2026-11-28 13:03); `8babd7a1` (21:25) is the first commit only for `pyproject.toml` and `uv.lock`.
- `verify:post`: `validate-phase` and `secure-phase` were skipped by the tool because `25-VALIDATION.md` and `25-SECURITY.md` exist (`threats_open: 0`). `ui-review` was not dispatched: the Phase 25 commits (`7ac8354b..d3fb7792`) touch only `.planning/` files and no frontend file.
- Phase transition was not re-run. ROADMAP.md already marks Phase 25 complete (2026-11-28) and STATE.md is at Phase 27, so re-running `phase.complete 25` would move the position back. ROADMAP.md and STATE.md were not edited in this session.
