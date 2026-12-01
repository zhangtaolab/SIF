---
phase: 27
review: 27-REVIEW.md
titles: json
findings:
  - id: CR-01
    severity: critical
    disposition: open
    title: "`insufficient` personal evidence is treated as a run track, fabricating held-out rejection reasons"
  - id: CR-02
    severity: critical
    disposition: open
    title: "`--dry-run --json` prints `SIF_ANCHOR_API_KEY` and credentialed API-base URLs to stdout"
  - id: WR-01
    severity: warning
    disposition: open
    title: "Personal latency contaminates `content_sha256`, contradicting the declared digest exclusions"
  - id: WR-02
    severity: warning
    disposition: open
    title: "The artifact and generated report still say the personal track has not supplied N ≥ 101 after it ran with N = 114"
  - id: WR-03
    severity: warning
    disposition: open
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
    disposition: open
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
open: 14
total: 14
recorded: 2026-12-01T12:16:55.298Z
---

# Phase 27: Code Review Disposition

| Finding | Severity | Disposition | Source |
|---------|----------|-------------|--------|
| CR-01 | critical | open | - |
| CR-02 | critical | open | - |
| WR-01 | warning | open | - |
| WR-02 | warning | open | - |
| WR-03 | warning | open | - |
| WR-04 | warning | open | - |
| WR-05 | warning | open | - |
| WR-06 | warning | open | - |
| WR-07 | warning | open | - |
| WR-08 | warning | open | - |
| WR-09 | warning | open | - |
| IN-01 | info | open | - |
| IN-02 | info | open | - |
| IN-03 | info | open | - |

Dispositions: `open` (recorded, not yet triaged), `fixed`, `skipped`, `deferred`.
Set `deferred` by hand and put the reason in the Source cell; both are preserved. A `|` in the reason is kept as prose and escaped on the next run.
Re-running the gate keeps every row it can. A row the current review no longer reports is kept and its Source cell flagged, so a finding does not leave this record silently. ONE exception: when a finding id is REUSED by a different finding, the earlier decision cannot keep a row — the id is taken — and it is dropped. A RECORDED decision (anything but `open`) is named on the console when that happens; a row still at `open` is replaced silently, because `open` records no decision to lose.
