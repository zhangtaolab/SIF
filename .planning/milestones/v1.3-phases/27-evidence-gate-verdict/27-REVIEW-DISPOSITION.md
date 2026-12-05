---
phase: 27
review: 27-REVIEW.md
titles: json
findings:
  - id: WR-04
    severity: warning
    disposition: fixed
    title: "`redact_paths` does not redact Windows absolute paths (privacy control fails off-POSIX)"
  - id: WR-05
    severity: warning
    disposition: fixed
    title: "The personal stage table cannot resume — `collection add` fails on a reused scratch DB"
  - id: WR-06
    severity: warning
    disposition: fixed
    title: "The overwrite guard's identity omits `saved_run_sha256` and `query_set_fingerprint`"
  - id: WR-07
    severity: warning
    disposition: fixed
    title: "`--llm-anchor-gguf` is validated only after the full personal stage budget is spent"
  - id: WR-08
    severity: warning
    disposition: fixed
    title: "Broad `except ValueError` in the replay launders internal invariant errors as `saved_run_invalid`"
  - id: WR-10
    severity: warning
    disposition: fixed
    title: "Personal-track `anchor` cost records the wrong anchor provenance"
  - id: WR-11
    severity: warning
    disposition: fixed
    title: "Every `ClickException` in the replay is recorded as `no_embedder`, including DB-open and identity-mismatch failures"
  - id: WR-12
    severity: warning
    disposition: fixed
    title: "`merge_personal`'s preconditions are enforced only after the full personal stage budget runs"
  - id: WR-13
    severity: warning
    disposition: fixed
    title: "The authoritative committed artifact is never verified by any test"
  - id: IN-01
    severity: info
    disposition: open
    title: "Stale `--track` help text says the personal track lands in a later plan"
  - id: IN-02
    severity: info
    disposition: open
    title: "Generality without instantiation — the `personal` parameter of `committed_artifact` has no caller"
  - id: IN-04
    severity: info
    disposition: open
    title: "`redact_paths` replaces the home prefix before corpus roots, so under-home roots lose their basename"
  - id: IN-05
    severity: info
    disposition: open
    title: "`build_limitation`'s `>= 101` branch is unreachable in production"
  - id: IN-07
    severity: info
    disposition: open
    title: "`--force` on the committed track also discards the recorded personal verdict block"
  - id: IN-08
    severity: info
    disposition: open
    title: "The docs' blanket provenance sentence overstates what comes from the artifact"
  - id: WR-02
    severity: warning
    disposition: fixed
    title: "Artifact/report limitation still says the personal track has not supplied N ≥ 101, but it ran with N = 114"
  - id: IN-03
    severity: info
    disposition: fixed
    title: "Docs say the personal gate has \"two held-out conditions\" while three fail"
  - id: CR-01
    severity: critical
    disposition: fixed
    title: "`insufficient` personal evidence is treated as a run track, fabricating held-out rejection reasons"
  - id: CR-02
    severity: critical
    disposition: fixed
    title: "`--dry-run --json` prints `SIF_ANCHOR_API_KEY` and credentialed API-base URLs to stdout"
  - id: WR-01
    severity: warning
    disposition: fixed
    title: "Personal latency contaminates `content_sha256`, contradicting the declared digest exclusions"
  - id: WR-03
    severity: warning
    disposition: fixed
    title: "`tracks_agree_in_direction` inspects only the committed track; the docs claim an agreement that does not hold"
  - id: WR-09
    severity: warning
    disposition: fixed
    title: "The documented committed reproduction command exits 2 on the committed evidence, not the documented exit 3"
open: 6
total: 22
recorded: 2026-12-02T01:48:01.587Z
---

# Phase 27: Code Review Disposition

| Finding | Severity | Disposition | Source |
|---------|----------|-------------|--------|
| WR-04 | warning | fixed | fixer 0808f59d (Windows drive and UNC paths redacted; regression test added; the fixer's shortened heading left the automatic reconciliation a title mismatch, corrected here) |
| WR-05 | warning | fixed | 27-REVIEW-FIX.md |
| WR-06 | warning | fixed | 27-REVIEW-FIX.md |
| WR-07 | warning | fixed | 27-REVIEW-FIX.md |
| WR-08 | warning | fixed | 27-REVIEW-FIX.md |
| WR-10 | warning | fixed | 27-REVIEW-FIX.md |
| WR-11 | warning | fixed | fixer e56a828d (index-open and identity failures get their own insufficient reasons, including the new `embedder_identity_mismatch`; the fixer's re-titled heading left the automatic reconciliation a title mismatch, corrected here) |
| WR-12 | warning | fixed | 27-REVIEW-FIX.md |
| WR-13 | warning | fixed | 27-REVIEW-FIX.md |
| IN-01 | info | open | - |
| IN-02 | info | open | - |
| IN-04 | info | open | - |
| IN-05 | info | open | - |
| IN-07 | info | open | - |
| IN-08 | info | open | - |
| WR-02 | warning | fixed | quick 261201-x11 (969f7c07: the below-floor limitation speaks for the committed track only, in the script, the regenerated artifact, the report and the docs; the modified limitation test was RED before the fix) (not in the current review) |
| IN-03 | info | fixed | quick 261201-x11 (969f7c07: the docs sentence names the three failing held-out conditions, the CI excluding zero, the 0.01 epsilon and the 1/N floor) (not in the current review) |
| CR-01 | critical | fixed | quick 261201-sf4 (3f594c9c: a personal block counts as ran only on status ran, an insufficient or unknown status records one reason; two exact-reason tests were RED before the fix) (not in the current review) |
| CR-02 | critical | fixed | quick 261201-sf4 (3f594c9: the dry run prints the pinned ranking keys only and the stage environment drops SIF_ANCHOR_API_KEY and SIF_ANCHOR_API_BASE; test_personal_dry_run_never_echoes_credentials was RED before the fix) (not in the current review) |
| WR-01 | warning | fixed | quick 261201-sf4 (3f594c9: content_digest strips the nested personal latency; test_personal_latency_never_enters_the_content_digest was RED before the fix, and two replays share one content_sha256) (not in the current review) |
| WR-03 | warning | fixed | quick 261201-sf4 (3f594c9: the condition is renamed committed_heldout_positive with unchanged behaviour, and the docs sentence states the two held-out deltas) (not in the current review) |
| WR-09 | warning | fixed | quick 261201-sf4 (3f594c9: both documented reproduction commands carry a scratch --out-dir, the exit 2 refusal sentence is added, and the documented command exits 3) (not in the current review) |

Dispositions: `open` (recorded, not yet triaged), `fixed`, `skipped`, `deferred`.
Set `deferred` by hand and put the reason in the Source cell; both are preserved. A `|` in the reason is kept as prose and escaped on the next run.
Re-running the gate keeps every row it can. A row the current review no longer reports is kept and its Source cell flagged, so a finding does not leave this record silently. ONE exception: when a finding id is REUSED by a different finding, the earlier decision cannot keep a row — the id is taken — and it is dropped. A RECORDED decision (anything but `open`) is named on the console when that happens; a row still at `open` is replaced silently, because `open` records no decision to lose.
