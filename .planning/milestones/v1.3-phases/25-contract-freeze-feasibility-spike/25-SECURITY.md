---
phase: "25"
slug: "contract-freeze-feasibility-spike"
status: verified
threats_open: 0
asvs_level: 1
created: "2026-11-30"
verified: "2026-11-30"
---

# Phase 25 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.
> Verified by /gsd-secure-phase 25 on 2026-11-30 (ASVS L1, block_on high).
> Register authored at plan time: both PLANs carry STRIDE `<threat_model>` blocks.
> 12 rows: T-25-01…T-25-10 plus two rows that share the ID T-25-SC, one per plan.
> Both SUMMARYs report "Threat Flags: None"; no unregistered flags.
> `scratch/` below means `.planning/tmp/phase-25/`, the throwaway gitignored
> implementation. Its line references were read on 2026-11-30.
> 10 rows closed by mitigation and 2 by owner acceptance (AR-25-01, AR-25-02).
> One accepted risk is material: the install provenance recorded in the committed
> evidence is wrong. See AR-25-01.

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| User-supplied GGUF to native llama.cpp parser | An untrusted binary model file crosses into a native C++ parser through `llama_cpp.Llama`. | Binary model file (1.1 GB, SHA-256 recorded) |
| `--model-path` to subprocess invocation | A user-supplied path string crosses into venv creation and probe subprocess commands. | One absolute filesystem path |
| Fixture relevance data to anchor derivation | The evaluation reads relevance; the anchor derivation must never receive it. | Query string only; grades, titles, and paths stay out |
| Package index to throwaway venv | Third-party packages are installed into an isolated environment. Plan 25-01 named the Metal wheel index and PyPI; the audit found both installs arrived as sdists through the machine's mirror default index (AR-25-01). | Python sdists compiled and executed locally |
| Raw spike evidence to committed artifacts | Gitignored scratch JSON is transformed into the authoritative committed verdict. | Probe outcomes, metrics, manifests, test transcripts |
| Generated report to human reviewer | The Markdown must not claim a match, hash, or metric the JSON does not contain. | Rendered values from one verdict dictionary |
| Verdict to project state | A decision crosses into STATE.md through `gsd_run state record-session`. | One verdict string and its inputs |
| Working tree to reviewers | Untracked and modified paths are summarized for the no-half-finished-code claim. | `git status --porcelain` lines |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-25-01 | Tampering / DoS | `probe_generate.py` native GGUF load | medium | mitigate | The load runs in a child process through the venv Python: `scratch/spike_compat.py:107-122` (`subprocess.run` with an argv list, `capture_output=True`, `check=False`) and `:290-344` `_run_probe`; a negative return code is recorded as `native-crash` (`:327-332`) instead of killing the driver | closed |
| T-25-02 | Tampering | `--model-path` and venv/probe subprocess calls | medium | mitigate | `scratch/spike_compat.py:125-140` requires an absolute, regular, readable `.gguf` over 100 MB that sits outside the work dir; every subprocess call is an argv list with no `shell=True`; `--out` must resolve under the work dir (`:495-497`); `scratch/run_spike_compat.sh:19-22` passes the path as one quoted argument | closed |
| T-25-03 | Tampering (evaluation integrity) | `spike_delta.py` tuning filter and `derive_anchors` | high | mitigate | `scratch/spike_delta.py:255-265` filters `split == "tuning"` before `SearchEvaluator` is built and requires exactly 36 items; `derive_anchors(query, table)` is a pure function (`:73-113`) that receives only the query string (`:159`, via `src/sif/search/benchmark.py:563`); `heldout_read: False` is recorded (`:313`) | closed |
| T-25-04 | Information Disclosure | Scratch scripts and probe environment | medium | mitigate | The scratch scripts import only the standard library, `sif.*` and `llama_cpp`; there is no HTTP client, model API call, or secret and API-key read in `scratch/*.py` or `scratch/*.sh`; anchor derivation is a pure string function | closed |
| T-25-05 | Tampering | Scratch database and outputs | high | mitigate | `scratch/spike_delta.py:41,241-244` requires `--db` and `--out` to resolve under the scratch dir; `:116-143` points `SIF_DB_PATH` at the scratch DB for both index commands and deletes only that DB and its `.lock`; the real embedding cache was not written during the phase | closed |
| T-25-SC (plan 25-01) | Tampering | Isolated-venv `llama-cpp-python` installs | high | mitigate → accept (AR-25-01) | Isolation held: `scratch/spike_compat.py:207-213,223-287` installs only into venvs under the scratch dir, and `pyproject.toml` and `uv.lock` match the frozen hashes at all five phase-end commits; the research Package Legitimacy Audit is at `25-RESEARCH.md:156-165`. The "record the exact version and index" clause was not met and the recorded provenance is wrong; closed by owner acceptance | closed |
| T-25-06 | Tampering (evidence integrity) | END manifest, expected-hash comparison, verdict assembly | high | mitigate | `scratch/assemble_evidence.py:179-182` asserts that the START and END manifests are byte-identical and equal the expected table before anything is written; the CSV is serialized from the verdict rows (`:426-450`); hashes were recomputed at phase end and the two MCP test files reran with `13 passed` and exit code 0 at both ends. Weakness recorded below: several outcome fields are literal constants | closed |
| T-25-07 | Repudiation | `25-CONTRACT-FREEZE.md` commit count and test proof | medium | mitigate | `scratch/assemble_evidence.py:184-186` measures HEAD and `git rev-list --count v1.2.5..HEAD` at render time (20 at the freeze check, 21 at the final render); the exact pytest command and both captured summaries are pasted (`25-CONTRACT-FREEZE.md:66-97`); the stale CONTEXT count is not used | closed |
| T-25-08 | Tampering | `STATE.md` and `ROADMAP.md` | medium | mitigate | `STATE.md` was written only through `gsd_run state record-session` (commit `d86eaa26`, which touches only `STATE.md` and the two regenerated evidence files); the ROADMAP tick was the orchestrator's `d3fb7792`; the directional-signal branch makes the no-signal checkbox assert not applicable | closed |
| T-25-09 | Tampering / Repudiation | Working tree and scratch artifacts | high | mitigate | `git status --porcelain` is pasted and all 8 lines explained (`25-CONTRACT-FREEZE.md:507-533`); the frozen-path diff and status were required to be empty in Task 1 (`scratch/end-git.txt`) and `git diff v1.2.5..d3fb7792` on the frozen paths is empty; `.planning/tmp/` is gitignored (`.gitignore:49`) and nothing under it is tracked. Weakness recorded below: `frozen_paths_zero_diff` is a literal | closed |
| T-25-10 | Information Disclosure | Committed evidence | low | mitigate | The committed evidence records only the model basename, SHA-256 and size (`bench/spike-verdict.json`, `compatibility.model`); `scratch/assemble_evidence.py:76-84` rewrites absolute paths to placeholders and `:410-412`, `:421`, `:700` refuse to write any absolute home path; no absolute home path appears in `bench/*`, `25-CONTRACT-FREEZE.md` or `COVERAGE.md`, and logs are reduced to sanitized tails and a four-line stack excerpt | closed |
| T-25-SC (plan 25-02) | Tampering | Package installs in plan 25-02 | low | accept (AR-25-02) | Plan 25-02 installed nothing and changed no dependency; the frozen files were byte-identical at phase end. Plan-time `accept` | closed |

*Status: open · closed · open — below high threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| AR-25-01 | T-25-SC (plan 25-01) | The plan's "record the exact version and index" clause was not met, and the provenance note in the committed evidence is wrong. Reconstructed from the uv cache: `llama-cpp-python` 0.3.35 and 0.3.37 were both sdists resolved through the machine's default index (the Aliyun PyPI mirror) and compiled locally on 2026-11-28; the Metal index was queried but nothing was installed from it. The mirror's bytes were never checked against upstream and cannot be checked offline. Accepted because the installs stayed inside throwaway venvs under gitignored scratch, the project dependencies, lock and venv were untouched at phase end, and the mirror is the owner's own configured default index | Project owner (acceptance chosen at the /gsd-secure-phase 25 gate) | 2026-11-30 |
| AR-25-02 | T-25-SC (plan 25-02) | Plan 25-02 installed nothing and changed no dependency; all install activity was plan 25-01's (AR-25-01). Any future `llama-cpp-python` pin change remains a blocking human checkpoint (`25-RESEARCH.md:165`) | Project owner (acceptance chosen at the /gsd-secure-phase 25 gate) | 2026-11-30 |

*Accepted risks do not resurface in future audit runs.*

**Provenance detail for AR-25-01**, established locally on 2026-11-30:

- **No install record survives.** `compat_result.json` holds `install: {index: "none", outcome: "already-installed", argv: []}` for both probes, and its 9 recorded commands contain no `uv` call; `bench/spike-verdict.json` carries `install_outcome: "already-installed"` twice. The driver was re-run after the `--verbose` fix, which overwrote the first-run transcript.
- **Both wheels were built on this machine.** The uv cache holds built wheels only under the Aliyun-mirror sdist namespace: 0.3.35 at 08:35:30 and 0.3.37 at 08:36:10 on 2026-11-28, both tagged `py3-none-macosx_27_0_arm64`. No prebuilt `llama-cpp-python` wheel is in the cache. The Metal index has a cache entry stamped 08:34:47.
- **The default index is the mirror.** The owner's global `uv.toml` sets `index-url` to `https://mirrors.aliyun.com/pypi/simple/`, and the driver's un-flagged install attempt is labelled `pypi-sdist` (`scratch/spike_compat.py:250-259`).
- **Dependencies came from the same mirror.** Both venvs hold diskcache 5.6.3, jinja2 3.1.6, markupsafe 3.0.4, numpy 2.5.5 and typing_extensions 4.16.0. The last three are newer than the versions in the committed lock at phase end (3.0.3, 2.2.6 or 2.4.4, 4.15.0).
- **Not established: whether the mirror's bytes equal upstream.** The mirror's cached index carries no digest entry and the tarballs were not retained. For 0.3.35 the mirror advertised the same package path as the committed lock, which was resolved against pypi.org; that is metadata agreement only. For 0.3.37 there is no reference.

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-11-30 | 12 | 12 | 0 | /gsd-secure-phase 25 (gsd-security-auditor, ASVS L1) |

**Auditor verdict and resolution:** the auditor returned `OPEN_THREATS` with 10 of 12 rows closed
and `threats_open: 1`. T-25-SC (plan 25-01) was open and blocking; T-25-SC (plan 25-02) was open
and non-blocking because its `accept` disposition had no log entry yet. The owner accepted both
in the same run (AR-25-01, AR-25-02). No mitigation code changed.

**Auditor notes (non-blocking):**

- **Generator constants (T-25-06, T-25-09).** `scratch/assemble_evidence.py` writes `match`,
  `expected_hashes_match`, the `wire_tests` block (passed, exit code, both summaries),
  `contract_diff_empty` and `frozen_paths_zero_diff` as literal constants (`:335-347`, `:361`).
  Only the two manifest checks are enforced by asserts (`:181-182`), and the Markdown renderer
  reads both manifests and both test transcripts from scratch files (`:481-484`) rather than from
  the verdict dictionary. The fail-hard checks for the test run, the committed-history diff and
  the working-tree status exist only as executor-run Task 1 steps (`25-02-PLAN.md:133-136`).
  Every constant was re-verified true for this execution: all 11 blob hashes match at
  `7ac8354b`, `5fb2712d`, `fb5ac0fa`, `d86eaa26` and `d3fb7792`; both transcripts show `13 passed`
  with exit code 0; the frozen-path diff is empty. The rows are closed at ASVS L1 because the
  detection controls are present and the values are true. Under an L2 or literal single-source
  reading they would be open.
- **Committed install note is wrong (AR-25-01).** `bench/spike-verdict.json` `notes[1]`,
  `25-CONTRACT-FREEZE.md:570` and `25-01-SUMMARY.md:132,156` say 0.3.37 came from the Metal wheel
  index and 0.3.35 from the PyPI sdist. Both were mirror sdists built locally. This audit records
  the corrected provenance but did not edit those files.
- **Duplicate threat ID.** Both plans use `T-25-SC` for different rows: plan 25-01 has it as
  high / mitigate and plan 25-02 as low / accept. They are registered here as two rows.
- **`uv.lock` rewrite during the phase.** Between the two waves a uv invocation using the
  machine's mirror config rewrote the working-tree `uv.lock` to mirror registry URLs. Task 1's
  freeze check caught it and `git checkout -- uv.lock` restored the committed content before any
  commit (`25-02-SUMMARY.md:152-163`). The committed lock was never affected. Any `uv lock` or
  `uv sync` on this machine will do the same again.
- **T-25-08 evidence is indirect.** That the `STATE.md` edits went through
  `gsd_run state record-session` rests on commit messages (the `d86eaa26` body) and the SUMMARY;
  git blobs alone cannot prove it.
- **T-25-10 scope.** Repo-absolute home paths appear in the pre-plan docs `25-CONTEXT.md`,
  `25-PATTERNS.md` and `25-RESEARCH.md`. That is outside the committed-evidence set the threat
  names and is not a finding.
- **Later drift is not Phase 25.** `pyproject.toml`, `uv.lock`, `src/sif/mcp/` and
  `tests/unit/mcp/` changed afterwards in Phase 26 (first in `8babd7a1`). Freeze checks must be
  read at the phase-end commits, not at the current tree.

**Open follow-ups (outside this gate):**

1. Correct the install-provenance claims listed above so the committed evidence matches AR-25-01.
2. Decide whether to keep the two throwaway venvs under `scratch/`. They still hold the locally
   built, upstream-unverified packages.
3. Optional: byte-level verification. Download both upstream sdists from pypi.org and diff them
   against the cached source trees. This needs network access and was not run.
4. The global mirror default index will rewrite `uv.lock` on the next `uv lock` or `uv sync`.

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-11-30 — 10/12 threats closed at L1 by mitigation; 2/12 closed by owner acceptance (AR-25-01, AR-25-02); 0 open at or above `high`.
