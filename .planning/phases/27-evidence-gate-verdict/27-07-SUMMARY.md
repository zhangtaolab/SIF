---
phase: 27-evidence-gate-verdict
plan: "07"
subsystem: documentation
tags: [evidence-gate, contract-freeze, phase-boundary, audit-record, zero-change-proof]

# Dependency graph
requires:
  - phase: 27-evidence-gate-verdict
    provides: "27-05 docs+verdict record and 27-06 contract-layer evidence, whose zero-change claims were written as absolute statements against HEAD"
  - phase: 27-evidence-gate-verdict
    provides: "27-SECURITY.md T-27-17, the audit row that already scoped the same proof to the phase boundary"
provides:
  - "Four zero-change claims re-scoped to the phase's own commit boundary 8babd7a1..51529ce6^ in docs/benchmarking.md, PROJECT.md and the 27-05/27-06 records"
  - "Every claim names 51529ce6 as the v1.3.0 release version bump and the owner-approved 1.3.1-1.3.4 releases as the only later src/ changes, and points at T-27-17"
affects: [27-08-supersession-notes, 27-VERIFICATION, milestone-close]

# Actuals (#2632) — same scale as the plan estimate (chars/4 over the realized diff)
actuals:
  tokens: 4000
  tasks: 3
  commits: 3
  plan_head_before: "cb9b020f"
  plan_head_after: "2c407903"

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "A zero-change proof is stated over a CLOSED commit range (8babd7a1..51529ce6^), never over open HEAD, so later owner-approved releases cannot falsify it"

key-files:
  created: []
  modified:
    - docs/benchmarking.md
    - .planning/PROJECT.md
    - .planning/phases/27-evidence-gate-verdict/27-05-SUMMARY.md
    - .planning/phases/27-evidence-gate-verdict/27-06-SUMMARY.md

key-decisions:
  - "The proof boundary is 51529ce6^ (not 51529ce6) because the v1.3.0 version bump itself touches src/sif/_version.py; the range 8babd7a1..51529ce6^ holds 112 commits, so the assertion cannot pass on an empty set"
  - "Historical PLAN text, the whole 27-UAT.md file and the two dated 2026-12-01 STATE.md session-log entries stay untouched: rewriting them would falsify what the earlier sessions actually recorded"
  - "The docs keep the three still-true contract facts verbatim (9 MCP frozen paths zero-diff vs v1.2.5, MCP contract tests 13 passed, pyproject.toml/uv.lock differ only by the owner-approved Python 3.10 removal)"

patterns-established:
  - "Repudiation fix: restate an absolute claim at a closed boundary and name the audit row (T-27-17) that scopes it"

requirements-completed: [EVL-05]

coverage:
  - id: D1
    description: "docs/benchmarking.md contract-layer sentence states the zero-change proof over the phase boundary, with the release-bump anchor, the owner-approved-release qualifier and the T-27-17 pointer"
    requirement: EVL-05
    verification:
      - kind: other
        ref: "embedded python -c gate: git diff --exit-code 8babd7a1..51529ce6^ -- pyproject.toml uv.lock src == 0 plus six text assertions on docs/benchmarking.md"
        status: pass
      - kind: unit
        ref: "tests/test_docs.py (23 passed)"
        status: pass
    human_judgment: false
  - id: D2
    description: "PROJECT.md Validated bullet (SC3/SC4) and the 2026-12-01 ty-baseline Key Decisions row both cite the same phase boundary and T-27-17"
    requirement: EVL-05
    verification:
      - kind: other
        ref: "embedded python -c gate: >= 2 boundary citations, both stale absolute clauses absent, >= 2 T-27-17 pointers, 51529ce6 + v1.3.0 present"
        status: pass
    human_judgment: false
  - id: D3
    description: "27-05-SUMMARY.md (D7 ref, Gate Results row, ty-baseline paragraph) and 27-06-SUMMARY.md (provides, D3 description, D3 ref, Accomplishments) measure the same proof at the phase boundary and keep the v1.2.5 MCP clauses"
    requirement: EVL-05
    verification:
      - kind: other
        ref: "embedded python -c gate over both SUMMARYs: no 8babd7a1..HEAD claim, no vs/from 8babd7a1 paraphrase, no owner-approved paraphrase, boundary present in both, T-27-17 present, v1.2.5..HEAD retained"
        status: pass
      - kind: other
        ref: "yaml.safe_load of both SUMMARY frontmatters (17 keys each) — the edited double-quoted scalars still parse"
        status: pass
    human_judgment: false

duration: 14min
completed: 2026-12-04
status: complete
---

# Phase 27 Plan 07: Gap-Closure Scoping of the Zero-Change Proof Summary

**The Phase 27 zero-change proof now reads as a closed-range statement over `8babd7a1..51529ce6^` (112 commits, `51529ce6` = the v1.3.0 release version bump) instead of an absolute `8babd7a1..HEAD` claim that the owner-approved 1.3.1–1.3.4 releases had already falsified — in docs/benchmarking.md, both PROJECT.md clauses and all seven evidence sites of the 27-05/27-06 records.**

## Performance

- **Duration:** 14 min
- **Started:** 2026-12-04T14:01:00Z (approximate; the first task commit is 14:13:56Z)
- **Completed:** 2026-12-04T14:15:14Z
- **Tasks:** 3
- **Files modified:** 4

## Accomplishments

- Closed `27-VERIFICATION.md` gap 1 (must-have 12, `✗ FAILED`) by restating the proof at the phase's own commit boundary in four places, without touching a single source file, dependency, artifact or generated doc.
- `docs/benchmarking.md` keeps its three still-true contract facts verbatim — 9 MCP frozen paths zero-diff vs `v1.2.5`, MCP contract tests `13 passed`, `pyproject.toml`/`uv.lock` differing from `v1.2.5` only by the owner-approved Python 3.10 removal (`8babd7a1`) — and replaces only the trailing absolute clause.
- `.planning/PROJECT.md` carries the boundary in the Validated bullet (SC3/SC4) and in the 2026-12-01 ty-baseline Key Decisions row; the personal-track numbers on the neighbouring lines were left alone (that is 27-08's supersession scope).
- `27-05-SUMMARY.md` and `27-06-SUMMARY.md` now state the same boundary at every evidence site, each with the "owner-approved 1.3.1–1.3.4 releases, none of them a Phase 27 commit" qualifier and a `T-27-17` pointer.

## Task Commits

Each task was committed atomically:

1. **Task 1: restate the docs claim at the phase boundary** - `f404cb50` (docs)
2. **Task 2: scope the two PROJECT.md clauses** - `aaeaceaf` (docs)
3. **Task 3: scope the 27-05/27-06 contract evidence** - `2c407903` (docs)

**Plan metadata:** the docs commit that carries this SUMMARY follows it.

_Note: TDD tasks may have multiple commits (test → feat or fix → refactor). This plan had no TDD task._

## Files Created/Modified

- `docs/benchmarking.md` - contract-layer sentence: absolute zero-diff clause replaced by the boundary command, release-bump anchor, owner-approved-release qualifier and the T-27-17 pointer
- `.planning/PROJECT.md` - Validated bullet for SC3/SC4 and the 2026-12-01 ty-baseline Key Decisions row now cite `8babd7a1..51529ce6^`
- `.planning/phases/27-evidence-gate-verdict/27-05-SUMMARY.md` - D7 `ref`, the Gate Results row and the ty-baseline paragraph
- `.planning/phases/27-evidence-gate-verdict/27-06-SUMMARY.md` - `provides` entry, D3 `description`, D3 `verification.ref` and the Accomplishments bullet

## Before / After at Each Evidence Site

Seven sites across four files. Old forms are quoted only as far as needed to identify them; the exact `8babd7a1..HEAD` build-file + `src` command string is deliberately not reproduced in this record, so the reinterpretation leaves no restatement of the falsified absolute claim behind.

### 1. `docs/benchmarking.md` (line 457, contract-layer sentence)

- **Before:** the sentence ended with “… removal (`8babd7a1`), with `src/` zero-diff since that commit.”
- **After:** it now ends with “… removal (`8babd7a1`). The zero-change proof is measured at this phase's own commit boundary: `git diff --exit-code 8babd7a1..51529ce6^ -- pyproject.toml uv.lock src` is empty, where `51529ce6` is the v1.3.0 release version bump (it touches only release metadata and `src/sif/_version.py`). Every later `src/` change belongs to the owner-approved 1.3.1-1.3.4 releases and quick tasks, and none of them is a Phase 27 commit, so the statement stays true and verifiable at any `HEAD`. The audit record for this scoping is T-27-17 in `.planning/phases/27-evidence-gate-verdict/27-SECURITY.md`.”

### 2. `.planning/PROJECT.md` (line 145, Validated bullet, ROADMAP SC3/SC4)

- **Before:** “… 并记录 `LFM Open License v1.0` 约束；`src/`、`pyproject.toml`、`uv.lock`、bench fixture 与 9 个 MCP 冻结路径零改动 — Validated in Phase 27 (ROADMAP SC3/SC4)”
- **After:** “… 并记录 `LFM Open License v1.0` 约束；本阶段零产品改动 —— 在阶段边界 `8babd7a1..51529ce6^`（`51529ce6` 为 v1.3.0 版本号提交，只改发布元数据与 `src/sif/_version.py`）上 `pyproject.toml`、`uv.lock` 与 `src/` 的 `git diff --exit-code` 为空，9 个 MCP 冻结路径对 `v1.2.5` 零 diff、bench fixture 对 `7e11372e` 零 diff；其后的 1.3.1–1.3.4 发布与 quick task 由 owner 批准并确实改动了 `src/`，其中没有一个是 Phase 27 提交（审计记录见 `27-SECURITY.md` T-27-17） — Validated in Phase 27 (ROADMAP SC3/SC4)”

### 3. `.planning/PROJECT.md` (line 234, 2026-12-01 ty-baseline Key Decisions row)

- **Before:** “… `src/` 自 `8babd7a1` 起零改动，27-05 禁止为过门禁改 `src/sif`；…”
- **After:** “… Phase 27 的阶段边界（`8babd7a1..51529ce6^`）内 `src/` 零改动（其后 1.3.1–1.3.4 的 `src/` 改动均为 owner 批准的发布工作，见 `27-SECURITY.md` T-27-17），27-05 禁止为过门禁改 `src/sif`；…”
- The row keeps its 4 pipes (3 columns); no row was added or removed.

### 4. `27-05-SUMMARY.md` (line 104, D7 `ref`)

- **Before:** the build-file + `src` diff sub-clause was written over an open-ended `8babd7a1..HEAD` range and recorded as passing `(0)`.
- **After:** that sub-clause is `8babd7a1..51529ce6^ -- pyproject.toml uv.lock src`, still recorded as passing (0), with an inline note that `51529ce6` is the v1.3.0 release version bump and that every later `src/` change belongs to the owner-approved 1.3.1-1.3.4 releases, none of them a Phase 27 commit.
- The `v1.2.5..HEAD -- <9 MCP paths>` and `7e11372e..HEAD -- tests/fixtures/bench` sub-clauses of the same line are unchanged.

### 5. `27-05-SUMMARY.md` (line 164, Gate Results row)

- **Before:** label `Build files and src`, command column over the open-ended range, result `exit 0`.
- **After:** label `Build files and src (phase boundary)`, command column `git diff --exit-code 8babd7a1..51529ce6^ -- pyproject.toml uv.lock src`, result `exit 0 — 2026-12-04: 51529ce6 is the v1.3.0 release version bump; the 1.3.1-1.3.4 releases changed src/ and none of them is a Phase 27 commit, so the range is measured at the phase boundary rather than at HEAD. The 2026-12-01 form of this command is recorded at 27-05-PLAN.md:220` — the traceability pointer sits in the result column so the command column holds only the boundary form.
- Column count unchanged (3 columns).

### 6. `27-05-SUMMARY.md` (line 170, ty-baseline paragraph)

- **Before:** “`src/` has zero diff since `8babd7a1`, so they predate Phase 27; … nothing under `src/` was edited for them.”
- **After:** “`src/` has zero diff over the phase boundary `8babd7a1..51529ce6^` (the later owner-approved 1.3.1-1.3.4 releases do change `src/`, and none of them is a Phase 27 commit), so they predate Phase 27; … nothing under `src/` was edited for them. The scoping is audited as T-27-17 in `27-SECURITY.md`.”
- The paragraph's other conclusions (14 ty diagnostics predate the phase, `src/` was never edited for them) are untouched.

### 7. `27-06-SUMMARY.md` (lines 16, 69, 76, 111)

| Line | Site | Before | After |
|------|------|--------|-------|
| 16 | frontmatter `provides` | `pyproject.toml/uv.lock/src zero-diff vs 8babd7a1` | `pyproject.toml/uv.lock/src zero-diff over the phase boundary 8babd7a1..51529ce6^` + release-bump / 1.3.1-1.3.4 / `audit T-27-17` note (single-line double-quoted scalar, no embedded quotes) |
| 69 | D3 `description` | `build files and src zero-diff from 8babd7a1` | the same boundary form + the same note |
| 76 | D3 `verification.ref` | boundary written over the open-ended range, after the `v1.2.5..HEAD -- <9 MCP paths>` clause | `git diff --exit-code 8babd7a1..51529ce6^ -- pyproject.toml uv.lock src` + the same note; the `v1.2.5..HEAD` clause is unchanged |
| 111 | Accomplishments (D-13) | `src / pyproject.toml / uv.lock zero-diff vs owner-approved 8babd7a1 (Python 3.10 removal override, unchanged)` | `zero-diff over the phase boundary 8babd7a1..51529ce6^` — `51529ce6` is the v1.3.0 release version bump, the Python 3.10 removal is the owner-approved override at `8babd7a1`, and the later 1.3.1-1.3.4 `src/` changes are owner-approved releases, none of them a Phase 27 commit (audit: `27-SECURITY.md` T-27-17) |

Both SUMMARY frontmatters still parse (`yaml.safe_load`: 17 keys each), so the edited scalars did not break the records.

## Verification (all nine plan commands, run in the repository root)

| # | Command | Observed |
|---|---------|----------|
| 1 | `git diff --exit-code 8babd7a1..51529ce6^ -- pyproject.toml uv.lock src; echo "boundary=$?"` | `boundary=0` |
| 2 | `git rev-list --count 8babd7a1..51529ce6^` | `112` (the range is non-empty, so the proof cannot pass on an empty set) |
| 3 | `git log --oneline -1 51529ce6` | `51529ce6 chore: bump release version to 1.3.0` |
| 4 | `git diff --shortstat 51529ce6..HEAD -- src` | `17 files changed, 613 insertions(+), 76 deletions(-)` |
| 5 | `git log --oneline --grep=27 8babd7a1..HEAD -- src \| wc -l` | `0` (no Phase 27 commit touched `src/`) |
| 6 | `git diff --exit-code 8babd7a1..HEAD -- pyproject.toml uv.lock; echo "buildfiles=$?"` | `buildfiles=0` (the build files were never falsified, so they need no re-scoping) |
| 7 | `.venv/bin/python -m pytest tests/test_docs.py -q --no-cov` | `23 passed in 0.60s` |
| 8 | `git status --porcelain src scripts tests pyproject.toml uv.lock docs/configuration.md docs/cli-reference.md` | empty (`0` lines) |
| 9 | the eight count gates | `zero-diff since that commit` in benchmarking.md → `0` (expected 0); boundary citations → benchmarking.md `1` (expected 1), PROJECT.md `2` (2), 27-05 `3` (3), 27-06 `4` (4); `zero-diff vs 8babd7a1` → `0`, `zero-diff from 8babd7a1` → `0`, `zero-diff vs owner-approved` → `0` (all expected 0). Every one matches the plan's expected value. |

Task gates: Task 1's embedded `python -c` printed `benchmarking claim restated at the phase boundary` (exit 0); Task 2's printed `PROJECT.md clauses restated at the phase boundary` (exit 0); Task 3's printed `both SUMMARYs measure the proof at the phase boundary` (exit 0).

Final diff footprint: 4 files, +10/−10 lines.

## Excluded Items — Re-checked and Left Intact

The three exclusion classes in the plan's verification were re-confirmed rather than assumed:

1. **Historical PLAN text** — `27-05-PLAN.md:197/:220/:261` and `27-06-PLAN.md:101/:132` still carry the older command form. They are the plan as it was written and executed, and `27-05-SUMMARY.md` already records what that command returned; rewriting them would fabricate history. Untouched (confirmed by `git diff --name-only cb9b020f..HEAD`, which lists only the four files above).
2. **`27-UAT.md` (whole file)** — 6 occurrences of `8babd7a1`, including `:263`, `:279`/`:280`, `:291` and `:299`, all part of the 2026-12-01 per-item UAT answers; `:13` already declares that the values below the `## Evidence regeneration note (2026-12-04)` are superseded. Untouched.
3. **`STATE.md:427` and `:433`** — the two dated 2026-12-01 session-log entries (`[Phase 27]: 27-06: contract-layer evidence re-checked …` and `[Phase 27]: 2026-12-01, before 27-05 was dispatched: …`). They are append-only conclusions of an earlier session, and `STATE.md` is not in this plan's `files_modified`; the orchestrator owns that file. Both still read as written, unchanged.
4. `27-SECURITY.md:82` (T-27-SC) cites the build-file subset only (no `src`), still exits 0 on `HEAD` — no change needed, and T-27-17 on `:95` already carries the correct boundary wording this plan copied.

## Decisions Made

- Boundary is `51529ce6^`, not `51529ce6`: the v1.3.0 version bump itself edits `src/sif/_version.py`, so including it would make the proof non-empty by construction.
- The docs sentence keeps the three still-true facts verbatim and drops only the trailing absolute clause — nothing else in the paragraph (values, tables, fences) was touched.
- No date qualifier ("as of 2026-12-04") was added anywhere: the boundary command is time-independent, and a date would expire again. The dated wording lives only in the phase records (`27-05-SUMMARY.md` Gate Results row, this SUMMARY).
- No `git log --grep=27` style command was written into the user-facing docs; that check stays in the dated phase record only.
- Personal-track numbers (`N=114`, `ac774aa32bb394d2`, `a672bc864453`, `f613c5f2…`) were deliberately not touched — 27-08 owns their supersession notes.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- **Harness quoting, not a plan deviation.** Tasks 2 and 3's `<automated>` payloads contain backticked literals (for example the stale-clause assertion on the string 自 `8babd7a1` 起零改动). Passed inline through a POSIX shell, the backticks triggered command substitution and the shell mangled the assertions (it printed spurious `command not found: 8babd7a1` lines while the payload still exited 0 — a false green). Both gates were therefore run by writing the payload byte-for-byte to a temporary file outside the repo and executing `.venv/bin/python <file>`; the assertion logic is unchanged and both then passed with real coverage of the backticked literals. No assertion was weakened; the temporary files live in `/tmp` and are not part of the repository.

## Stub Tracking

No stubs, placeholders or TODOs were introduced: this plan only rewrote four documentation/record files, and no code path, data source or rendering surface was added. No skipped tests, no unrun `<verify>` (all three task gates and all nine verification commands were executed).

## Threat Flags

None — no new network endpoint, auth path, file-access pattern or schema change. The plan's own register is addressed: T-27-19 (repudiation of the four claims) is mitigated by the boundary command plus the owner-approved-release qualifier in every site; T-27-20 (tampering with the range itself) is mitigated by the non-empty 112-commit range, the `51529ce6` release-bump identity and the exact `17 files / +613 / −76` shortstat check; T-27-21 (the boundary wording hinting `src/` never changed) is accepted and mitigated by naming the 1.3.1–1.3.4 releases explicitly; T-27-SC held — zero package installs, zero `pyproject.toml`/`uv.lock` changes.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- `27-VERIFICATION.md` gap 1 can be re-verified: the four current statements now agree with the tree at any `HEAD`, and the excluded three classes are named so a re-audit does not read them as misses.
- 27-08 (supersession notes for the personal-track numbers) is untouched by this plan and can proceed independently — its scope and this one do not overlap (`N=114` / fingerprints vs the build-file+`src` boundary).
- No source, dependency, evidence artifact or generated doc moved, so `27-SECURITY.md`'s `threats_open: 0` and the phase's `keep-default` verdict stand unchanged.

## Self-Check: PASSED

- `docs/benchmarking.md` — FOUND, boundary clause present
- `.planning/PROJECT.md` — FOUND, two boundary citations
- `.planning/phases/27-evidence-gate-verdict/27-05-SUMMARY.md` — FOUND, three boundary citations
- `.planning/phases/27-evidence-gate-verdict/27-06-SUMMARY.md` — FOUND, four boundary citations
- Commits `f404cb50`, `aaeaceaf`, `2c407903` — FOUND (ancestors of HEAD)

---
*Phase: 27-evidence-gate-verdict*
*Completed: 2026-12-04*
