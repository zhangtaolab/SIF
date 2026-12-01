---
phase: 27
review: 27-REVIEW.md
titles: json
findings:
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
  - id: WR-02
    severity: warning
    disposition: open
    title: "The artifact and generated report still say the personal track has not supplied N ≥ 101 after it ran with N = 114"
  - id: WR-03
    severity: warning
    disposition: fixed
    title: "`tracks_agree_in_direction` inspects only the committed track; the docs claim an agreement that does not hold"
  - id: WR-04
    severity: warning
    disposition: open
    title: "`redact_paths` does not redact Windows absolute paths, so the T-27-11 redaction control fails on a supported platform"
  - id: WR-05
    severity: warning
    disposition: open
    title: "The personal stage table cannot resume — `collection add` fails on a reused scratch DB, contradicting the resume docstring"
  - id: WR-06
    severity: warning
    disposition: open
    title: "The overwrite guard's identity omits `saved_run_sha256` and `query_set_fingerprint`, so different personal evidence on the same corpus is overwritten without `--force`"
  - id: WR-07
    severity: warning
    disposition: open
    title: "`--llm-anchor-gguf` is validated only after the full personal stage budget has been spent"
  - id: WR-08
    severity: warning
    disposition: open
    title: "The broad `except ValueError` in the replay maps internal invariant errors to `saved_run_invalid`"
  - id: WR-09
    severity: warning
    disposition: fixed
    title: "The documented committed reproduction command exits 2 on the committed evidence, not the documented exit 3"
  - id: IN-01
    severity: info
    disposition: open
    title: "Stale `--track` help text says the personal track lands in a later plan"
  - id: IN-02
    severity: info
    disposition: open
    title: "Generality without instantiation — the `personal` parameter of `committed_artifact` has no caller"
  - id: IN-03
    severity: info
    disposition: open
    title: "Docs say the personal gate has \"two held-out conditions\" but the artifact records three failing"
open: 9
total: 14
recorded: 2026-12-01T12:16:55.298Z
---

# Phase 27: Code Review Disposition

| Finding | Severity | Disposition | Source |
|---------|----------|-------------|--------|
| CR-01 | critical | fixed | quick 261201-sf4 (3f594c9c: a personal block counts as ran only on status ran, an insufficient or unknown status records one reason; two exact-reason tests were RED before the fix) |
| CR-02 | critical | fixed | quick 261201-sf4 (3f594c9: the dry run prints the pinned ranking keys only and the stage environment drops SIF_ANCHOR_API_KEY and SIF_ANCHOR_API_BASE; test_personal_dry_run_never_echoes_credentials was RED before the fix) |
| WR-01 | warning | fixed | quick 261201-sf4 (3f594c9: content_digest strips the nested personal latency; test_personal_latency_never_enters_the_content_digest was RED before the fix, and two replays share one content_sha256) |
| WR-02 | warning | open | - |
| WR-03 | warning | fixed | quick 261201-sf4 (3f594c9: the condition is renamed committed_heldout_positive with unchanged behaviour, and the docs sentence states the two held-out deltas) |
| WR-04 | warning | open | - |
| WR-05 | warning | open | - |
| WR-06 | warning | open | - |
| WR-07 | warning | open | - |
| WR-08 | warning | open | - |
| WR-09 | warning | fixed | quick 261201-sf4 (3f594c9: both documented reproduction commands carry a scratch --out-dir, the exit 2 refusal sentence is added, and the documented command exits 3) |
| IN-01 | info | open | - |
| IN-02 | info | open | - |
| IN-03 | info | open | - |

Dispositions: `open` (recorded, not yet triaged), `fixed`, `skipped`, `deferred`.
Set `deferred` by hand and put the reason in the Source cell; both are preserved. A `|` in the reason is kept as prose and escaped on the next run.
Re-running the gate keeps every row it can. A row the current review no longer reports is kept and its Source cell flagged, so a finding does not leave this record silently. ONE exception: when a finding id is REUSED by a different finding, the earlier decision cannot keep a row — the id is taken — and it is dropped. A RECORDED decision (anything but `open`) is named on the console when that happens; a row still at `open` is replaced silently, because `open` records no decision to lose.
