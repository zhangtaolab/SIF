---
phase: "27"
slug: "evidence-gate-verdict"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
created: "2026-12-01"
---

# Phase 27 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.
>
> Register authored at plan time: **yes** — all six plans (`27-01`…`27-06`) carry a parseable
> `<threat_model>` block (24 rows, 19 distinct threat IDs; `T-27-SC` is declared in every plan), so
> this run verifies existing mitigations and did not construct a retroactive register.
> `workflow.security_block_on: high`, `workflow.security_asvs_level: 1`. At ASVS L1 with zero
> open threats the workflow's short-circuit applied: no auditor subagent was spawned. Every row
> below was re-checked against the implementation in this run. Line numbers refer to
> `scripts/four_arm_eval.py` unless another file is named.
>
> **Re-audited 2026-12-01 (State A) after the review fix `3f594c9c`.** Every row was re-checked on
> the tree at `85362705`: each cited gate command was re-run, the instrument hash, the committed
> evidence and the documented reproduction commands were measured again, and every line citation
> was moved to the current file (the instrument last changed in `3f594c9c`). The short-circuit
> applied again, so no auditor subagent ran. T-27-11 is in note 6.
>
> **Re-audited 2026-12-02 (State A) after the review fix `969f7c07`.** The instrument lost one line
> in `build_limitation` (`:2078-2090`), so every citation after it moved up by one; each row below
> was re-checked at grep depth on this tree, and the affected citations (`:2761`, `:2646-2658`,
> `:2626-2635`) and the digest citations were refreshed. The short-circuit applied again (ASVS L1,
> `threats_open: 0`), so no auditor subagent ran. Local gates ran under the Python 3.13 interpreter
> (`/Users/forrest/miniconda3/bin/python`); the repository `.venv` is a stale Python 3.10
> environment without `torch` or `httpx` and cannot run the full suite.

> **Re-audited 2026-12-04 (State A) after code-review fix round 3 (`0808f59d..6120a261`) and the
> evidence regeneration.** The instrument changed (`instrument_sha256 8bf3874120…`), so every line
> citation below was moved to the current file and each row was re-checked at grep depth against the
> gate or test it names. WR-04 is fixed, so T-27-11 closes and `threats_open` stays 0. The artifacts
> were regenerated the same day (committed `content_sha256 f613c5f2…`, merged `e23c048e6863…`) and the
> docs cite the new prefixes. The zero-change gate is now measured at the phase boundary
> (`8babd7a1..51529ce6^`) because the owner's 1.3.0–1.3.4 releases changed `src/` afterwards; no
> Phase 27 commit touched `src/`, `pyproject.toml`, `uv.lock` or the frozen fixture. The short-circuit
> applied again (ASVS L1, `threats_open: 0`), so no auditor subagent ran.

> **Re-audited again 2026-12-04 after the gap-closure plans `27-07` / `27-08`.** Two verification gaps added five threat rows (`T-27-19` … `T-27-23`, plus the repeated `T-27-SC`), so the register grows from 19 to 24 rows. Each new row was verified at grep/gate depth against what the plans actually changed; `T-27-21` is dispositioned `accept` and recorded in the Accepted Risks Log. No open threat at or above `block_on: high` remains; the short-circuit applied again, so no auditor subagent ran.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| Frozen bench fixture → runbook → committed artifact | Evidence input is byte-fixed; the three artifacts are written only by the runbook (`27-01`, `27-06`) | Public synthetic fixture in; aggregate metrics out |
| Diagnostic arm and secondary pair → decision input | Only the two main-pair gates enter `decide_anchor_default` (`27-01`) | Control values only |
| Search results → latency observation | Wall-clock numbers never enter the reproducible content digest (`27-01`) | Local timings; not persisted in the digest |
| Tuning split → stage order → four-arm budget | Adequacy reads the tuning split only and runs before any four-arm evaluation (`27-02`) | Query grades |
| Product gate constants → runbook constants | A drifted mirror would split the report from the published rules (`27-02`) | Configuration values |
| Held-out snapshot → default-arm proof | The proof compares against the default hybrid snapshot, not the BM25 baseline (`27-02`) | Frozen snapshot values |
| Operator corpus and saved run → scratch DB → personal block | Personal documents and query text stay in local scratch; only aggregates reach the committed artifact (`27-03`) | Personal document text and queries (sensitive) in; aggregates out |
| Committed artifact → personal merge | The merge requires the same instrument and must not clobber recorded personal evidence (`27-03`) | Evidence records |
| CLI arguments (`--db`, `--scratch-root`, `--corpus`, `--llm-anchor-gguf`) → filesystem and subprocesses | Paths stay inside the scratch root; subprocesses take argv lists (`27-03`) | Operator-supplied paths |
| Absent or inconsistent evidence → verdict | Insufficient evidence can only produce `keep-default` (`27-03`) | Control values only |
| Script-side evidence → contract-test evidence | "Default unchanged" needs both the instrument's proof and the contract tests (`27-06`) | Test results |
| Scratch and temp directories → commit | Adequacy output and determinism proofs stay in gitignored scratch or temp dirs (`27-06`) | Local paths |
| Operator decision → personal-track run | Only an explicit human choice starts indexing and embedding a personal corpus (`27-04`) | Consent |
| Personal corpus → embedder provider and scratch DB | Document text may be sent to a remote-capable embedding provider (`27-04`) | Personal document text, cross-host after disclosure |
| Operator input (paths, GGUF) → runbook and subprocesses | Inputs enter argv and gitignored scratch only, never a committed file (`27-04`) | Local paths |
| Personal result → verdict and defaults | `adopt` is evidence and advice; it cannot trigger a default change (`27-04`) | Evidence records |
| Authoritative artifact → user docs and project records | Doc numbers come from the artifact (`27-05`) | Evidence records |
| Phase changes → product code, dependencies, contracts, fixtures | The gates must prove zero change on these surfaces (`27-05`) | Source and lock files |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-27-01 | Tampering | inputs of `decide_anchor_default` | high | mitigate | The decision path (`_heldout_gate_block` and `decide_anchor_default`, `:633-766`) reads only `committed["main_pair"]["heldout"]`, `personal["main_pair"]` and `personal["tuning_ranking"]["screen"]["passed"]`; that screen is built from the main pair `lex` vs `anchor` (`:534-537`). `secondary_pair`, `diagnostics` and the arm table are never read there (0 references). Pinned by `test_committed_heldout_gate_is_structurally_unadmissible` and `test_personal_llm_diagnostic_arm_is_labelled_and_isolated`. Since the fix the ninth condition is `committed_heldout_positive`, read from the committed track only (WR-03), pinned by `test_committed_heldout_positive_is_the_recorded_condition` | closed |
| T-27-02 | Tampering | frozen fixture and artifact writes | high | mitigate | `_assert_fixture_unchanged` (`:418-423`) compares the fixture's SHA-256 with `FIXTURE_SHA256` before every run (`:1999`, `:2761`) and raises on a difference; the fixture is only ever read; artifacts are written only through `write_committed_artifact` and the atomic `harrier_eval.write_json`. Re-run 2026-12-01: `git diff --exit-code 7e11372e..HEAD -- tests/fixtures/bench` is empty. Pinned by `test_tampered_fixture_is_refused_before_any_write` | closed |
| T-27-03 | Tampering | report means vs gate means | medium | mitigate | `arm_summary` (`:1296-1321`) uses `math.fsum`; every gate comes from `sif.search.personal_bench.noise_gate`; floats are rounded to 9 places by `round_floats`, which refuses non-finite values (`:269-291`). Pinned by `test_recall_at_10_uses_positive_grade_denominator`, `test_display_means_use_fsum_and_agree_with_the_gate`, `test_non_finite_floats_are_refused_and_negative_zero_is_normalized` | closed |
| T-27-04 | Spoofing | cost and per-language columns | high | mitigate | Rule-anchor costs record `generator_calls: 0`, `cache_hits: 0` and `cache_hit_rate: null`; the committed block's `per_language` is fixed to `insufficient` because the fixture has no language field. The committed artifact carries exactly these values. Pinned by `test_per_language_is_insufficient_and_costs_are_zero` | closed |
| T-27-SC | Tampering | dependency installation | high | mitigate | No new dependency and no pin change: `git diff --exit-code 8babd7a1..HEAD -- pyproject.toml uv.lock` is empty (re-run 2026-12-01; `8babd7a1` is the owner-approved Python 3.10 removal, see `26-SECURITY.md`). The instrument runs no install command (its only "install" text is a remedy inside an error message, `:335`) and reaches subprocesses only through `harrier_eval.run_command`, which passes an argv list and never a shell (`scripts/harrier_eval.py:551-568`) | closed |
| T-27-05 | Spoofing | tuning adequacy and stage order | high | mitigate | `tuning_adequacy` (`:432-470`) builds one evaluator from `split_fixture(load_fixture(), "tuning")` and records `heldout_read: False`; `run_committed_track` (`:2002-2004`) returns before `build_committed_arms` when adequacy fails. Pinned by `test_tuning_preflight_never_evaluates_heldout`, `test_failed_tuning_adequacy_skips_the_four_arm_budget`, `test_failed_tuning_adequacy_preflight_exits_three` | closed |
| T-27-06 | Tampering | influence of the tuning ranking on the verdict | high | mitigate | As T-27-01: only the main-pair screen's `passed` is read. Pinned by `test_committed_track_can_never_adopt`, `test_tuning_rank_tie_rule_is_strict_at_epsilon`, `test_adopt_requires_every_condition` | closed |
| T-27-07 | Repudiation | default-arm proof and rerun determinism | medium | mitigate | A snapshot mismatch raises before any write (`:2014-2018`, exit 1); `content_digest` (`:292-305`) drops `environment`, `generated_at`, `latency` and `reproducibility`, and since the fix the nested personal `latency` too (WR-01). Re-run 2026-12-01 after the fix: three committed runs into scratch directories share `content_sha256` (`a98f9aa37d5f…`) and a byte-identical CSV; the generated reports differ only in the latency table and the output paths. Pinned by `test_default_arm_snapshot_mismatch_fails_the_run`, `test_committed_rerun_has_identical_content_digest`, `test_constants_match_shipped_product_values` | closed |
| T-27-08 | Tampering / Denial of service | untrusted saved-run JSON and corpus | high | mitigate | Saved runs are read only through `sif.search.personal_bench.load_saved_run`; `require_matching_corpus` recomputes the fingerprint (`personal_bench.py:2196`); `resolve_saved_targets` refuses to guess (`personal_bench.py:2204-2237`); every failure becomes an `insufficient` block with exit 3. Pinned by `test_personal_replay_refuses_a_corpus_fingerprint_mismatch`, `test_unresolved_saved_target_is_recorded_with_its_reason`, `test_invalid_saved_run_is_recorded_with_its_reason`, `test_absent_personal_corpus_is_insufficient` | closed |
| T-27-09 | Tampering | scratch-path and corpus-root arguments | high | mitigate | `--scratch-root` and `--db` pass through `harrier_eval.assert_within_scratch` before any write (`:1164-1165`); corpus roots pass through `harrier_eval.resolve_corpus_roots`; stage commands are argv lists (see T-27-SC). Pinned by `test_personal_track_refusals_exit_two` | closed |
| T-27-10 | Tampering | personal merge and artifact overwrite | medium | mitigate | `merge_personal` refuses an artifact produced by a different instrument (`:860-865`) and one with no committed block (`:866-870`); the identity guard in `write_committed_artifact` (`:2646-2658`) refuses any identity change once personal evidence is recorded. Pinned by `test_personal_merge_requires_matching_instrument`, `test_personal_merge_refuses_an_artifact_without_a_committed_track`, `test_overwrite_guard_refuses_different_track`, `test_committed_rerun_never_clobbers_personal_block` | closed |
| T-27-11 | Information disclosure | personal block, failure detail, subprocess environment | medium | mitigate | The personal block holds aggregates, a basename label and fingerprints; `redact_paths` (`:767-786`) strips the home directory, the corpus roots and POSIX absolute paths; `personal_env` (`:1509-1528`, list at `:123-131`) removes, by name, every credential-like setting the product reads: `SIF_API_KEY`, `SIF_API_BASE`, `SIF_ANCHOR_API_KEY` and `SIF_ANCHOR_API_BASE`, the four such fields of `Settings`, and also `SIF_DB_PATH`, `SIF_MODEL_PATH`, the prompt overrides and the model pins. Since the fix `3f594c9c` (CR-02) the personal dry run prints only `SAFE_DRY_RUN_ENV` (`:132`, used at `:1184-1190`): the four pinned ranking keys. Scan of the three committed artifacts on 2026-12-01, before and after the fix: 0 home or corpus-root path strings, 0 absolute paths. Pinned by `test_personal_replay_is_aggregate_only`, `test_insufficient_detail_redacts_home_roots_and_absolute_paths`, `test_personal_dry_run_never_echoes_credentials`, `test_personal_dry_run_prints_exactly_the_pinned_ranking_keys`. See notes 1, 5 and 6. **Reopened 2026-12-01 after code review CR-02; that half is fixed and verified (note 6). The WR-04 half was the last exposure named in note 6 and is fixed on 2026-12-04 by code-review fix round 3 (`0808f59d`): `redact_paths` (`:767-786`) now matches Windows drive-letter and UNC tokens before the POSIX fallback, pinned by `test_insufficient_detail_redacts_windows_absolute_and_unc_paths` (11 targeted tests pass); the regenerated artifacts were scanned again and carry 0 home, corpus-root or absolute-path strings. See note 8 | closed |
| T-27-12 | Spoofing | absent evidence and the verdict | high | mitigate | The insufficient path is script-written and exits 3; `decide_anchor_default` returns `keep-default` for a not-run, insufficient or direction-disagreeing personal block, and since the fix (CR-01) for a block with any status other than `ran`: it records one reason and never runs the gate (`:692-700`). Pinned by `test_absent_personal_corpus_is_insufficient`, `test_adopt_requires_every_condition`, `test_two_track_direction_disagreement_never_adopts`, `test_failed_personal_stage_is_recorded_as_insufficient`, `test_unavailable_embedder_is_recorded_as_insufficient` | closed |
| T-27-13 | Repudiation | committed-evidence provenance | medium | mitigate | The artifact records the fixture, instrument and content digests. Re-measured 2026-12-02 after `969f7c07`: `reproducibility.instrument_sha256` equals the SHA-256 of `scripts/four_arm_eval.py` (`8bf3874120…`); two independent `--out-dir` runs share the committed-only `content_sha256 f613c5f2…` with a byte-identical CSV, and the formal run plus the personal re-run merge to `content_sha256 e23c048e6863…`; the preflight exits 0 and reproduces the adequacy values (36 tuning queries, 6 helped, 0 hurt). Pinned by `test_committed_heldout_gate_is_structurally_unadmissible` (measured values) and `test_committed_rerun_has_identical_content_digest` | closed |
| T-27-14 | Spoofing | provenance of the personal-track evidence | high | mitigate | `27-04` is `autonomous: false` and its first task is `checkpoint:human-verify` with `gate="blocking-human"`; the first executor stopped there, and the run started only after the operator's explicit answer (option A, with corpus root and interpreter). The no-input alternative is the scripted insufficient path. Pinned by `test_absent_personal_corpus_is_insufficient` | closed |
| T-27-15 | Information disclosure | egress of corpus and query text | high | mitigate | The remote-capable embedder and the data flow were disclosed to the operator before the decision (recorded in the phase `.continue-here.md`); `personal_env` (`:1509-1528`) removes the API key and the anchor credentials by name; the instrument offers no remote anchor backend (its only backend value is the local `gguf`, `:1106`) and the LLM arm runs only with an existing absolute GGUF path; operator answers and corpus paths live in gitignored scratch. Artifact scan as T-27-11. Pinned by `test_llm_anchor_gguf_must_be_an_existing_absolute_path` | closed |
| T-27-16 | Tampering | recorded personal evidence | medium | mitigate | As T-27-10: an unforced committed re-run exits 2 once personal evidence is recorded. Recorded by plan `27-04` Task 2 on 2026-12-01 and not re-run in this audit, because that command targets the real artifact path; the guard is pinned by the two tests named under T-27-10. The three artifacts are only ever rewritten by the runbook | closed |
| T-27-17 | Tampering | defaults and product code | high | mitigate | Re-run 2026-12-04: the gate is measured at the phase boundary, `git diff --exit-code 8babd7a1..51529ce6^ -- pyproject.toml uv.lock src` empty — `51529ce6` is the v1.3.0 release version bump, and every later `src/` change belongs to the owner-approved 1.3.1–1.3.4 releases and quick tasks, none of them a Phase 27 commit; the plan's nine-path MCP command against `v1.2.5` is empty, `tests/fixtures/bench` against `7e11372e` is empty, and the MCP contract tests are 13 passed. The artifact records `defaults_changed: false`. The user docs state "Decision: keep-default - no default changed" and keep the anchor arm "experimental and off by default". MCP contract tests: 13 passed; `tests/unit/search/test_anchor_injection.py`: 14 passed (Python 3.13). See note 3 | closed |
| T-27-18 | Spoofing / Repudiation | what the docs say about the evidence | medium | mitigate | Re-run 2026-12-02 after `969f7c07`: `docs/benchmarking.md` cites the artifact's `content_sha256` prefix `e23c048e6863` and the instrument prefix `8bf3874120`; the paper-numbers and LFM-license sentences are present; both docs generators leave the generator-owned docs unchanged; the two documented reproduction commands exit 0 and 3 as the docs state (WR-09). The artifact assert from `27-05-PLAN.md` line 169 passes every clause except its two PROJECT.md checkbox literals, which the 2026-12-01 transition superseded by moving the item to the Validated section as `- ✓` (note 7). `tests/test_docs.py`: 23 passed | closed |

| T-27-19 | Repudiation | the zero-change statement in `docs/benchmarking.md`, `.planning/PROJECT.md`, `27-05-SUMMARY.md`, `27-06-SUMMARY.md` | medium | mitigate | All four now cite the phase-boundary command `git diff --exit-code 8babd7a1..51529ce6^ -- pyproject.toml uv.lock src` and name `51529ce6` as the v1.3.0 version bump whose later `src/` changes are owner-approved 1.3.x releases, none of them a Phase 27 commit (T-27-17). Re-checked 2026-12-04: boundary citations present (benchmarking 1, PROJECT 2, 27-05 3, 27-06 4) | closed |
| T-27-20 | Tampering | the proof interval itself (an empty or wrong range would pass the gate vacuously) | high | mitigate | The plans' gates assert the interval is non-empty and the anchor is the release bump: `git rev-list --count 8babd7a1..51529ce6^` = 112, `51529ce6` = "chore: bump release version to 1.3.0", and the boundary diff exits 0. Re-measured 2026-12-04: 112 / v1.3.0 / empty | closed |
| T-27-21 | Spoofing | phase-boundary wording that could imply `src/` never changed | low | accept | The text names the 1.3.x releases as real `src/` changes; deleting the proof would remove the SC3 evidence. Residual risk is misreading, bounded by the T-27-17 audit record. Accepted 2026-12-04 — see the Accepted Risks Log | closed (accepted) |
| T-27-22 | Repudiation | the personal numbers in `27-04-SUMMARY.md` / `27-05-SUMMARY.md` | medium | mitigate | Each file carries a `**Superseded (2026-12-04):**` pointer plus a `## Regeneration Note (2026-12-04, evidence regeneration)`; the gates read fingerprint, N, delta, `content_sha256` and instrument prefix from `bench/anchor-verdict.json` and assert they appear in the note. Re-checked 2026-12-04: 2 note headings per file, both gates green | closed |
| T-27-23 | Tampering | the phase record's history (rewriting or deleting the old numbers) | high | mitigate | The notes are append-only; the gates assert `ac774aa32bb394d2`, `N=114` and `a672bc864453` still appear verbatim, and the artifact and `27-VERDICT.md` are outside both plans' `files_modified`. Re-checked 2026-12-04: 3 and 2 occurrences of the old fingerprint, `git diff --numstat` 17/0 and 15/0 with no deletions | closed |
*Status: open · closed · open — below high threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

**Notes for the owner.** Notes 1 to 4 are not open threats: every planned mitigation is present.
They are places where the mitigation is narrower than the plan's wording, or where a decision is
open. Notes 5 to 7 record the history of T-27-11, which was open below the threshold until WR-04 was
fixed on 2026-12-04 (note 8).

1. **Failure detail (T-27-11).** After redaction, the `detail` of an `insufficient` block can still
   carry a relative document path from the personal corpus, or a failed stage's stderr tail, and it
   is stored as a stringified Python dict for stage failures. The committed evidence is unaffected
   because its personal block is `ran`. If the instrument is changed again, structuring and
   shortening this field would close the gap.
2. **Unreadable artifact (T-27-10, T-27-16).** `_existing_artifact` (`:2626-2635`) treats an
   unreadable or non-mapping artifact file as absent, so the overwrite guard does not run for it.
   Whether to refuse instead is an owner decision; no test pins either behaviour.
3. **Wording of `adopt` (T-27-17).** The docs record the decision and that no default changed, and
   never present `adopt` as a default switch. They also never state that an `adopt` verdict would
   have been advisory only (decision D-12).
4. **Fixture hash (T-27-02).** The plan says the hash is compared before and after a run; the
   instrument compares it before each run only. The bytes are pinned at repository level by the
   zero-diff gate.
5. **T-27-11 reopened (2026-12-01, code review CR-02).** The first audit closed this threat on the
   strength of `redact_paths` and the removal of `SIF_API_KEY` / `SIF_API_BASE`. That was too
   broad. The anchor-backend credentials `SIF_ANCHOR_API_KEY` and `SIF_ANCHOR_API_BASE` are not
   removed from the stage environment, and the personal dry-run prints every `SIF_*` value of that
   environment. Reproduced with a planted key: it appeared in stdout. No committed file contains
   such a value. Medium severity, so it does not count toward `threats_open`; the fix belongs to
   code review CR-02.
6. **T-27-11 after the review fix (2026-12-01).** CR-02 is fixed in `3f594c9c` and was verified on
   the current tree in three ways. By name: the product has four credential-like settings
   (`SIF_API_KEY`, `SIF_API_BASE`, `SIF_ANCHOR_API_KEY`, `SIF_ANCHOR_API_BASE`) and all four are
   removed from the stage environment; the dry run prints only the four pinned ranking keys. By
   probe: a planted unlisted `SIF_*` variable reaches every stage environment and is not echoed.
   By mutation: three in-memory mutants of these two controls are each killed by one test. The
   threat stays open for WR-04, which is `open` in `27-REVIEW-DISPOSITION.md`. Reproduced today:
   `redact_paths` leaves `C:\Temp\scratch\doc.md` and `\\server\share\doc.md` unchanged, while the
   home path, a corpus root and a POSIX absolute path are redacted. The exposure is a home or
   scratch path inside the `detail` of an `insufficient` block produced on Windows and then
   committed. It does not reach the committed evidence, whose personal block is `ran` and has no
   detail. The threat closes when WR-04 is fixed (one regular expression and a test) or when the
   owner records it here as an accepted risk.
7. **Artifact assert (T-27-18, 2026-12-02).** The `27-05` plan's artifact assert still passes for
   the artifact, docs and `Phase 27 verdict` clauses. Its two PROJECT.md checkbox literals
   (`- [x] 四臂评测产出配对 delta` present, `- [ ] …` absent) no longer match: the 2026-12-01 phase
   transition moved that item into the `Validated（v1.3 …）` section as a `- ✓` bullet, so neither
   literal exists. The substantive record is present and checked; the plan gate's literal form is
   superseded by the transition.

8. **Re-audit after fix round 3 (2026-12-04).** Three things moved together: the instrument
   (`0808f59d..6120a261`, 9 warning findings), the evidence (regenerated with that instrument), and
   the corpus behind the personal track (content changed since 2026-12-01: fingerprint
   `ac774aa32bb394d2` → `3a54adb528b4d8bc`, still 5341 documents), which moved the personal block to
   held-out N=105 / mean delta -0.003665 while the verdict stayed `keep-default` / `sufficient` with
   the same four reasons. For this register the effect is: WR-04 closes T-27-11; the digest citations
   in T-27-13 and T-27-18 are refreshed; and T-27-17 is measured at the phase boundary, because the
   post-phase releases legitimately changed `src/`. Re-run here: the unforced committed re-run exits 2
   and leaves the artifact byte-identical (T-27-10 / T-27-16), 11 targeted instrument tests and the 13
   MCP contract tests pass, and the three artifacts carry no absolute-path strings.

---

## Accepted Risks Log

| T-27-21 | 2026-12-04 | Low | `docs/benchmarking.md`, `.planning/PROJECT.md`, `27-05-SUMMARY.md`, `27-06-SUMMARY.md` | Phase-boundary wording could be misread as "`src/` never changed". The text explicitly names the owner-approved 1.3.x releases as real `src/` changes, and deleting the proof would remove the SC3 evidence. Residual risk is a readability one, bounded by the T-27-17 audit record |

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-12-01 | 19 | 19 | 0 | orchestrator (L1 grep-depth plus the phase's own tests and gates; auditor skipped by the ASVS-L1 / zero-open short-circuit) |
| 2026-12-01 | 19 | 18 | 1 | orchestrator — T-27-11 reopened after code review CR-02 (anchor API key echoed by the personal dry-run). The open threat is medium severity, below `block_on: high`, so `threats_open` stays 0. See note 5 |
| 2026-12-01 | 19 | 18 | 1 | orchestrator — State A re-audit after the review fix `3f594c9c`: every row re-checked on the current tree and every cited gate re-run. CR-02 is fixed and verified, so T-27-11 now stays open for WR-04 only (Windows paths not redacted, reproduced). Medium severity, below `block_on: high`, so `threats_open` stays 0. See note 6 |
| 2026-12-04 | 19 | 19 | 0 | orchestrator — State A re-audit after fix round 3 (`0808f59d..6120a261`) and the evidence regeneration: every row re-checked at grep depth, WR-04 closes T-27-11, T-27-13/T-27-18 digests refreshed, T-27-17 re-scoped to the phase boundary. Short-circuit applied (ASVS L1, `threats_open: 0`). See note 8 |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log (none)
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-12-01; re-audited 2026-12-01 after the review fix `3f594c9c` (State A);
re-audited 2026-12-02 after the review fix `969f7c07` (State A); re-audited 2026-12-04 after fix
round 3 `0808f59d..6120a261` and the evidence regeneration (State A); re-audited again 2026-12-04
after the gap-closure plans `27-07` / `27-08` (State A, 24 rows)

## Security Audit 2026-12-01

| Metric | Count |
|---|---|
| Threats found | 19 |
| Closed | 18 |
| Open | 1 |

## Security Audit 2026-12-04

| Metric | Count |
|---|---|
| Threats found | 19 |
| Closed | 19 |
| Open | 0 |

## Security Audit 2026-12-04

| Metric | Count |
|---|---|
| Threats found | 24 |
| Closed | 24 |
| Open | 0 |
