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
| T-27-01 | Tampering | inputs of `decide_anchor_default` | high | mitigate | The decision path (`:609-737`) reads only `committed["main_pair"]["heldout"]`, `personal["main_pair"]` and `personal["tuning_ranking"]["screen"]["passed"]`; that screen is built from the main pair `lex` vs `anchor` (`:515-517`). `secondary_pair`, `diagnostics` and the arm table are never read there (0 references). Pinned by `test_committed_heldout_gate_is_structurally_unadmissible` and `test_personal_llm_diagnostic_arm_is_labelled_and_isolated` | closed |
| T-27-02 | Tampering | frozen fixture and artifact writes | high | mitigate | `_assert_fixture_unchanged` (`:401-407`) compares the fixture's SHA-256 with `FIXTURE_SHA256` before every run (`:1843`, `:2597`) and raises on a difference; the fixture is only ever read; artifacts are written only through `write_committed_artifact` and the atomic `harrier_eval.write_json`. Re-run 2026-12-01: `git diff --exit-code 7e11372e..HEAD -- tests/fixtures/bench` is empty. Pinned by `test_tampered_fixture_is_refused_before_any_write` | closed |
| T-27-03 | Tampering | report means vs gate means | medium | mitigate | `arm_summary` (`:1155-1178`) uses `math.fsum`; every gate comes from `sif.search.personal_bench.noise_gate`; floats are rounded to 9 places by `round_floats`, which refuses non-finite values (`:259-279`). Pinned by `test_recall_at_10_uses_positive_grade_denominator`, `test_display_means_use_fsum_and_agree_with_the_gate`, `test_non_finite_floats_are_refused_and_negative_zero_is_normalized` | closed |
| T-27-04 | Spoofing | cost and per-language columns | high | mitigate | Rule-anchor costs record `generator_calls: 0`, `cache_hits: 0` and `cache_hit_rate: null`; the committed block's `per_language` is fixed to `insufficient` because the fixture has no language field. The committed artifact carries exactly these values. Pinned by `test_per_language_is_insufficient_and_costs_are_zero` | closed |
| T-27-SC | Tampering | dependency installation | high | mitigate | No new dependency and no pin change: `git diff --exit-code 8babd7a1..HEAD -- pyproject.toml uv.lock` is empty (re-run 2026-12-01; `8babd7a1` is the owner-approved Python 3.10 removal, see `26-SECURITY.md`). The instrument runs no install command (its only "install" text is a remedy inside an error message, `:318`) and reaches subprocesses only through `harrier_eval.run_command`, which passes an argv list and never a shell (`scripts/harrier_eval.py:551-568`) | closed |
| T-27-05 | Spoofing | tuning adequacy and stage order | high | mitigate | `tuning_adequacy` (`:415-456`) builds one evaluator from `split_fixture(load_fixture(), "tuning")` and records `heldout_read: False`; `run_committed_track` (`:1846-1848`) returns before `build_committed_arms` when adequacy fails. Pinned by `test_tuning_preflight_never_evaluates_heldout`, `test_failed_tuning_adequacy_skips_the_four_arm_budget`, `test_failed_tuning_adequacy_preflight_exits_three` | closed |
| T-27-06 | Tampering | influence of the tuning ranking on the verdict | high | mitigate | As T-27-01: only the main-pair screen's `passed` is read. Pinned by `test_committed_track_can_never_adopt`, `test_tuning_rank_tie_rule_is_strict_at_epsilon`, `test_adopt_requires_every_condition` | closed |
| T-27-07 | Repudiation | default-arm proof and rerun determinism | medium | mitigate | A snapshot mismatch raises before any write (`:1857-1862`, exit 1); `content_digest` (`:282-291`) drops `environment`, `generated_at`, `latency` and `reproducibility`. Re-run 2026-12-01: two independent committed runs to temp directories share `content_sha256` and a byte-identical CSV. Pinned by `test_default_arm_snapshot_mismatch_fails_the_run`, `test_committed_rerun_has_identical_content_digest`, `test_constants_match_shipped_product_values` | closed |
| T-27-08 | Tampering / Denial of service | untrusted saved-run JSON and corpus | high | mitigate | Saved runs are read only through `sif.search.personal_bench.load_saved_run`; `require_matching_corpus` recomputes the fingerprint (`personal_bench.py:2196`); `resolve_saved_targets` refuses to guess (`:2204-2237`); every failure becomes an `insufficient` block with exit 3. Pinned by `test_personal_replay_refuses_a_corpus_fingerprint_mismatch`, `test_unresolved_saved_target_is_recorded_with_its_reason`, `test_invalid_saved_run_is_recorded_with_its_reason`, `test_absent_personal_corpus_is_insufficient` | closed |
| T-27-09 | Tampering | scratch-path and corpus-root arguments | high | mitigate | `--scratch-root` and `--db` pass through `harrier_eval.assert_within_scratch` before any write (`:1035-1041`); corpus roots pass through `harrier_eval.resolve_corpus_roots`; stage commands are argv lists (see T-27-SC). Pinned by `test_personal_track_refusals_exit_two` | closed |
| T-27-10 | Tampering | personal merge and artifact overwrite | medium | mitigate | `merge_personal` refuses an artifact produced by a different instrument (`:834-838`) and one with no committed block (`:841-844`); the identity guard in `write_committed_artifact` (`:2482-2489`) refuses any identity change once personal evidence is recorded. Pinned by `test_personal_merge_requires_matching_instrument`, `test_personal_merge_refuses_an_artifact_without_a_committed_track`, `test_overwrite_guard_refuses_different_track`, `test_committed_rerun_never_clobbers_personal_block` | closed |
| T-27-11 | Information disclosure | personal block, failure detail, subprocess environment | medium | mitigate | The personal block holds aggregates, a basename label and fingerprints; `redact_paths` (`:738-754`) strips the home directory, the corpus roots and absolute paths; `personal_env` (`:1368-1380`) removes `SIF_API_KEY`, `SIF_API_BASE`, `SIF_DB_PATH`, `SIF_MODEL_PATH`, the prompt overrides and the model pins. Scan of the three committed artifacts on 2026-12-01: 0 absolute paths, 0 home paths, 0 corpus-root names. Pinned by `test_personal_replay_is_aggregate_only`, `test_insufficient_detail_redacts_home_roots_and_absolute_paths`. See note 1. **Reopened 2026-12-01 after code review CR-02 (reproduced by the orchestrator):** `SIF_ANCHOR_API_KEY` and `SIF_ANCHOR_API_BASE` are not in the removed-env list, and `--dry-run` echoes every `SIF_*` stage value to stdout, the key included. Code review WR-04 adds that `redact_paths` does not match Windows drive and UNC paths | open — below high threshold (non-blocking) |
| T-27-12 | Spoofing | absent evidence and the verdict | high | mitigate | The insufficient path is script-written and exits 3; `decide_anchor_default` returns `keep-default` for a not-run, insufficient or direction-disagreeing personal block. Pinned by `test_absent_personal_corpus_is_insufficient`, `test_adopt_requires_every_condition`, `test_two_track_direction_disagreement_never_adopts`, `test_failed_personal_stage_is_recorded_as_insufficient`, `test_unavailable_embedder_is_recorded_as_insufficient` | closed |
| T-27-13 | Repudiation | committed-evidence provenance | medium | mitigate | The artifact records the fixture, instrument and content digests. Re-run 2026-12-01: `reproducibility.instrument_sha256` equals the SHA-256 of `scripts/four_arm_eval.py` (`588d73cf2979…`); two runs share one digest; the preflight reproduces the adequacy values. Pinned by `test_committed_heldout_gate_is_structurally_unadmissible` (measured values) and `test_committed_rerun_has_identical_content_digest` | closed |
| T-27-14 | Spoofing | provenance of the personal-track evidence | high | mitigate | `27-04` is `autonomous: false` and its first task is `checkpoint:human-verify` with `gate="blocking-human"`; the first executor stopped there, and the run started only after the operator's explicit answer (option A, with corpus root and interpreter). The no-input alternative is the scripted insufficient path. Pinned by `test_absent_personal_corpus_is_insufficient` | closed |
| T-27-15 | Information disclosure | egress of corpus and query text | high | mitigate | The remote-capable embedder and the data flow were disclosed to the operator before the decision (recorded in the phase `.continue-here.md`); `personal_env` removes the API key; the instrument offers no remote anchor backend (its only backend value is the local `gguf`, `:982`) and the LLM arm runs only with an existing absolute GGUF path; operator answers and corpus paths live in gitignored scratch. Artifact scan as T-27-11. Pinned by `test_llm_anchor_gguf_must_be_an_existing_absolute_path` | closed |
| T-27-16 | Tampering | recorded personal evidence | medium | mitigate | As T-27-10: an unforced committed re-run exits 2 once personal evidence is recorded. Recorded by plan `27-04` Task 2 on 2026-12-01 and not re-run in this audit, because that command targets the real artifact path; the guard is pinned by the two tests named under T-27-10. The three artifacts are only ever rewritten by the runbook | closed |
| T-27-17 | Tampering | defaults and product code | high | mitigate | Re-run 2026-12-01, all empty: `git diff --exit-code 8babd7a1..HEAD -- pyproject.toml uv.lock src`, the plan's nine-path MCP command against `v1.2.5`, and `tests/fixtures/bench` against `7e11372e`. The artifact records `defaults_changed: false`. The user docs state "Decision: keep-default - no default changed" and keep the anchor arm "experimental and off by default". MCP contract tests: 13 passed. See note 3 | closed |
| T-27-18 | Spoofing / Repudiation | what the docs say about the evidence | medium | mitigate | Re-run 2026-12-01: the artifact assert from `27-05-PLAN.md` line 169 exits 0; `docs/benchmarking.md` cites the artifact's `content_sha256` prefix `a672bc864453`; the paper-numbers and LFM-license sentences are present; both docs generators leave the generator-owned docs unchanged. `tests/test_docs.py` passes | closed |

*Status: open · closed · open — below high threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

**Notes for the owner.** These are not open threats: every planned mitigation is present. They are
places where the mitigation is narrower than the plan's wording, or where a decision is open.

1. **Failure detail (T-27-11).** After redaction, the `detail` of an `insufficient` block can still
   carry a relative document path from the personal corpus, or a failed stage's stderr tail, and it
   is stored as a stringified Python dict for stage failures. The committed evidence is unaffected
   because its personal block is `ran`. If the instrument is changed again, structuring and
   shortening this field would close the gap.
2. **Unreadable artifact (T-27-10, T-27-16).** `_existing_artifact` (`:2462-2470`) treats an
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

---

## Accepted Risks Log

No accepted risks.

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-12-01 | 19 | 19 | 0 | orchestrator (L1 grep-depth plus the phase's own tests and gates; auditor skipped by the ASVS-L1 / zero-open short-circuit) |
| 2026-12-01 | 19 | 18 | 1 | orchestrator — T-27-11 reopened after code review CR-02 (anchor API key echoed by the personal dry-run). The open threat is medium severity, below `block_on: high`, so `threats_open` stays 0. See note 5 |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log (none)
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-12-01
