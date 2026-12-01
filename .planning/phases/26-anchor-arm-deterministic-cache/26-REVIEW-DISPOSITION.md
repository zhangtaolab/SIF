---
phase: 26
review: 26-REVIEW.md
titles: json
findings:
open: 0
total: 0
recorded: 2026-12-01T23:42:06.805Z
---

# Phase 26: Code Review Disposition

| Finding | Severity | Disposition | Source |
|---------|----------|-------------|--------|
| INFO-1: Multi-word rule anchors are always dropped when `SIF_ANCHOR_VOCAB_GUARD` is on | info | skipped | Intentional, documented A/B semantics — the guard is default-off (D-16) and "drop terms not in the index vocabulary" is its stated purpose. No code change in Phase 26; Phase 27's held-out evidence gate decides whether to tokenize phrase anchors before probing or document their exclusion. Recorded in `26-REVIEW.md` so the semantics are explicit for the evidence gate. |

Dispositions: `open` (recorded, not yet triaged), `fixed`, `skipped`, `deferred`.
Set `deferred` by hand and put the reason in the Source cell; both are preserved. A `|` in the reason is kept as prose and escaped on the next run.
Re-running the gate keeps every row it can. A row the current review no longer reports is kept and its Source cell flagged, so a finding does not leave this record silently. ONE exception: when a finding id is REUSED by a different finding, the earlier decision cannot keep a row — the id is taken — and it is dropped. A RECORDED decision (anything but `open`) is named on the console when that happens; a row still at `open` is replaced silently, because `open` records no decision to lose.
