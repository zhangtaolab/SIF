---
phase: quick-261130-hvy
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - .planning/phases/26-anchor-arm-deterministic-cache/26-04-SUMMARY.md
  - .planning/STATE.md
  - .planning/v1.3-ui-anchor-milestone-research.md
autonomous: true
requirements: [QUICK-261130-HVY]
estimate:
  tokens: 14000
  raw_tokens: 14000
  tasks: 3
  confidence: low

must_haves:
  truths:
    - "The 26-04 summary frontmatter is parseable YAML: `gsd-tools.cjs query summary-extract` on it exits 0 with the one_liner field, and PyYAML (via .venv/bin/python) parses it with requires[0]['provides'] equal to the exact rule-anchors string. Only the `provides:` scalar on the first `requires:` item changed, and that diff is exactly one changed line."
    - "Both standalone commits carry no Co-Authored-By line and no co-author trailer of any kind; the author is the configured git user (Tao Zhang) only."
    - "STATE.md's Current Focus reads `6/6 must-haves（含 1 条 owner 接受的 override）` (matching 26-VERIFICATION.md's `6/6 must-haves verified (1 accepted by override)`), the frontmatter milestone_name no longer has a trailing `</summary>`, the optional audit-debt bullet names all three commands (/gsd-validate-phase 25, /gsd-secure-phase 25, /gsd-validate-phase 26), the Phase 26 audit-debt blocker also names the Phase 25 debt, and a `Recent (record cleanup, 2026-11-30):` decision block records the WINDOWS #14 / #15 closure. STATE.md is edited but NOT committed by this plan."
    - "The v1.3 research brief is tracked under version control, byte for byte unchanged (its SHA-256 stays f05592801e44835423d084b95338da9a53d6e8e234eead2186d66cb849df82b4), in its own standalone commit."
  artifacts:
    - ".planning/phases/26-anchor-arm-deterministic-cache/26-04-SUMMARY.md — quoted `provides:` scalar"
    - ".planning/STATE.md — stale wording corrected (left uncommitted for the orchestrator)"
    - ".planning/v1.3-ui-anchor-milestone-research.md — now git-tracked (unchanged bytes)"
  key_links:
    - ".planning/phases/26-anchor-arm-deterministic-cache/26-04-SUMMARY.md -> gsd-tools.cjs query summary-extract / PyYAML frontmatter parser: the unquoted `: ` scalar was breaking every field, so the one-line quote is what restores parseability"
    - ".planning/REQUIREMENTS.md:9 cites .planning/v1.3-ui-anchor-milestone-research.md as the v1.3 research basis, so the brief must be a tracked file, not an untracked artifact"
    - ".planning/STATE.md Current Focus -> .planning/phases/26-anchor-arm-deterministic-cache/26-VERIFICATION.md frontmatter `score: 6/6 must-haves verified (1 accepted by override)`: the corrected count must agree with the verification report"
---

<objective>
Record the post-Phase-26-sign-off cleanup as three small, independently verified documentation edits.

This is a planning-documents-only quick task. No file under src/, tests/ or docs/ may change, and no test suite is needed. Three edits, each verified by a command:

1. Fix the unparseable YAML frontmatter of the 26-04 summary (one quoted scalar), then commit it on its own.
2. Correct stale wording in STATE.md (edit only; do NOT commit — the orchestrator commits STATE.md).
3. Put the untracked v1.3 research brief under version control byte for byte unchanged, then commit it on its own.

Purpose: GSD tooling currently reads every field of the 26-04 summary as empty, STATE.md carries a stale 5/5 count plus a stray `</summary>`, and REQUIREMENTS.md cites a research brief that is not tracked. Cleaning these up makes the Phase 26 record accurate before the orchestrator closes the WINDOWS entries and re-runs the verifier.

Output: two standalone commits (summary fix, research brief) and one uncommitted STATE.md edit.

Scope boundaries (locked, from the owner's description — the authoritative edit scope):
- Do NOT touch any file under src/, tests/ or docs/.
- Do NOT edit ROADMAP.md, PROJECT.md, REQUIREMENTS.md, .planning/WINDOWS.md, or any other phase artifact.
- Do NOT touch .planning/HANDOFF.json or .planning/.continue-here.md (they stay untracked and unchanged).
- Do NOT commit the quick PLAN.md, the quick SUMMARY.md, or .planning/STATE.md; the orchestrator makes that docs commit.
- Do NOT edit .planning/WINDOWS.md or close the two WINDOWS entries; the orchestrator does that itself and re-runs the Phase 26 verifier after this task.
- Do NOT change anything else in 26-04-SUMMARY.md beyond the one scalar (and any other plain scalar in that frontmatter containing `: `); the body is untouched.
- Commit messages carry no Co-Authored-By line and no co-author trailer of any kind; the author is the configured git user only. Use plain `git commit -m` with no `-m` body that adds trailers, no `--trailer`, and no commit template.
</objective>

<execution_context>
@~/.claude/gsd-core/workflows/execute-plan.md
@~/.claude/gsd-core/templates/summary.md
</execution_context>

<context>
@.planning/STATE.md
@.planning/phases/26-anchor-arm-deterministic-cache/26-04-SUMMARY.md
@.planning/phases/26-anchor-arm-deterministic-cache/26-VERIFICATION.md
@.planning/REQUIREMENTS.md
@CLAUDE.md

Planning-time observations (live, 2026-11-30, branch dev at HEAD 40795889):

- Git user is "Tao Zhang <forrest_zhang@163.com>"; no commit template, no commit.gpgsign, no commit.cleanup override, and no non-sample git hooks, so a plain `git commit -m` produces no co-author trailer. Capture the message with `S_MSG=$(git log -1 --format=%B)` first, then `printf '%s\n' "$S_MSG" | git interpret-trailers --parse`; the parse returns empty for a plain message and detects any real trailer.
- Untracked noise to leave alone: .planning/.continue-here.md, .planning/HANDOFF.json, .planning/v1.3-ui-anchor-milestone-research.md. Only the research brief is in scope (task 3 adds exactly it).
- 26-04-SUMMARY.md frontmatter (lines 1-19): line 9 is `    provides: rule anchors, anchor: route, SearchOptions.anchor_terms` under `requires:` first item (`phase: 26-01`). The unquoted `: ` makes `yaml.safe_load` raise ScannerError ("mapping values are not allowed here"), so `gsd-tools.cjs query summary-extract ... --fields one_liner` currently fails with exit 1 ("frontmatter ... is not parseable YAML"). Lines 11 and 13 are the other `provides:` scalars under `requires:`; neither contains `: `, so only line 9 must be quoted. Quoting line 9 alone makes the whole block parse and requires[0]['provides'] equal the exact target string (verified now with .venv/bin/python, PyYAML 6.0.3).
- `.venv/bin/python` has PyYAML 6.0.3. The GSD tools binary is at the absolute path /Users/forrest/.claude/gsd-core/bin/gsd-tools.cjs (outside the repo — the one intentional absolute path in this plan, per path form #4767); all other paths are repo-root-relative.
- STATE.md baselines at HEAD: `5/5 must-haves` appears exactly once (line 26, the Current Focus bullet); `6/6 must-haves` already appears on lines 117, 446 (historical sign-off prose — agreement with 26-VERIFICATION.md, leave both untouched); line 4 `milestone_name:` ends with `(started 2026-11-27)</summary>` (the stray tag); `## Operator Next Steps` (line 456) has one optional bullet `- Optional: /gsd-validate-phase 26 — close the Nyquist audit debt (26-VALIDATION.md is still draft)` (line 459); `### Blockers/Concerns` first bullet (line 375) is `- ⚠️ [Phase 26, audit debt] 26-VALIDATION.md 仍为 draft —— Nyquist 审计未跑，需 /gsd-validate-phase 26；26-SECURITY.md 已有，threats_open: 0。`; the `### Decisions` heading's first block is `Full log: PROJECT.md Key Decisions. Recent (Phase 26, 2026-11-28):` (line 115), with its first bullet on line 117.
- 26-VERIFICATION.md frontmatter: `score: 6/6 must-haves verified (1 accepted by override)`. 25-VALIDATION.md and 26-VALIDATION.md are still `draft`; no 25-SECURITY.md exists.
- The research brief `.planning/v1.3-ui-anchor-milestone-research.md` is 24141 bytes, SHA-256 `f05592801e44835423d084b95338da9a53d6e8e234eead2186d66cb849df82b4`, is cited by .planning/REQUIREMENTS.md:9 as the v1.3 research basis, and `git ls-files` on it is empty (untracked). `git add` + pathspec `git commit -- <file>` stages and commits only that one file; a verified scratch-repo dry-run confirms `git commit -m ... -- <one-file>` commits exactly that path even when other files are modified or staged, and leaves everything else dirty. Use `-o` (`--only`) on the research commit too, so the uncommitted STATE.md edit and untracked HANDOFF/.continue-here.md cannot be swept in.
- This is a docs-only, no-new-dependency, no-API, no-schema phase: discovery Level 0, tdd_mode false, no checkpoints, no package installs. All three tasks are independent (distinct files, no shared file, no data dependency between them), so all sit in wave 1 with no depends_on; the two commits each use an explicit pathspec and `-o` so they never commit each other's file or STATE.md.
- **COMMIT OWNERSHIP (overrides the executor's default `task_commit_protocol` for this plan):** The quick executor normally auto-commits each task with a generated `{type}({phase}-{plan}):` message and never commits docs artifacts. Here the owner has LOCKED two exact, standalone commits with exact subjects and exact pathspecs (Task 1 and Task 3), and requires STATE.md (Task 2) to stay UNCOMMITTED for the orchestrator. Therefore: the two `git commit` calls written inside Task 1 and Task 3 ARE that task's commit — do NOT run any additional automatic per-task commit on top of them (a second `git commit` would find nothing staged and fail, or produce a stray empty commit). Do NOT stage or commit `.planning/STATE.md`, `.planning/HANDOFF.json`, `.planning/.continue-here.md`, the quick `PLAN.md`, or the quick `SUMMARY.md` at any point. The only docs artifact the orchestrator commits later is STATE.md; leave it modified in the working tree. In short: exactly two commits for the whole plan (summary fix, research brief), zero for Task 2.
- **Verify timing:** the executor runs each `<verify>` AFTER that task's `<action>` (which already includes the commit for Tasks 1/3), so the `<verify>` blocks assert the POST-COMMIT state (HEAD commit contents, working tree clean for the committed path) rather than a pre-commit working-tree diff. The owner's "one changed line" check is performed inside Task 1's action step 3 BEFORE committing, via `git diff --stat`. Git output in verifies is captured into a shell variable first (no raw `git | grep` pipeline) so a failed git command cannot be swallowed by a downstream `grep -c`.
</context>

<tasks>

<task type="auto">
  <name>Task 1: Quote the 26-04 summary frontmatter scalar and commit it on its own</name>
  <files>.planning/phases/26-anchor-arm-deterministic-cache/26-04-SUMMARY.md</files>
  <precondition>The 26-04-SUMMARY.md frontmatter currently fails to parse (the first `requires:` item's `provides:` scalar has an unquoted `: `), and .venv/bin/python has PyYAML; the GSD tools binary /Users/forrest/.claude/gsd-core/bin/gsd-tools.cjs is present.</precondition>
  <action>
    Edit ONLY the frontmatter of .planning/phases/26-anchor-arm-deterministic-cache/26-04-SUMMARY.md.

    1. On the first `requires:` item (`phase: 26-01`), change the `provides:` scalar so that the whole value is a double-quoted YAML string: the line becomes `    provides: "rule anchors, anchor: route, SearchOptions.anchor_terms"`. This is the exact replacement the owner approved; the inner `anchor:` colon-space is the reason the block was unparseable, so keep the value's text identical and only wrap it in double quotes.
    2. Scan the rest of the frontmatter (lines 1-19) for any OTHER plain (unquoted) scalar that also contains the colon-space sequence and would therefore still break parsing; if one exists, quote it the same way. At HEAD the other two `provides:` values (26-02, 26-03) contain no such sequence, so in practice line 9 is the only change. Do NOT re-quote already-quoted scalars, do NOT touch the `tags:`/`affects:` flow sequences, and do NOT alter the Markdown body after the closing `---` in any way.
    3. BEFORE committing, prove the diff is exactly one changed line: run `git diff --stat -- .planning/phases/26-anchor-arm-deterministic-cache/26-04-SUMMARY.md` and confirm it reads `1 file changed, 1 insertion(+), 1 deletion(-)` (one changed line, nothing else). Also run the two parseability checks now (summary-extract exit 0 and the PyYAML assertion) so a non-parsing file is never committed.
    4. Commit this file on its own with the exact subject `docs(phase-26): quote the 26-04 summary frontmatter scalar that broke YAML parsing`. Use `git commit -m "<subject>" -- .planning/phases/26-anchor-arm-deterministic-cache/26-04-SUMMARY.md` (the file is tracked-modified and no other file is staged, and STATE.md is not touched by this task). Do not add a body, a Co-Authored-By line, a `--trailer`, or any co-author trailer. Do NOT stage STATE.md, the research brief, HANDOFF.json, or .continue-here.md. This single commit is the whole of Task 1 — do not run a second, automatic per-task commit (see COMMIT OWNERSHIP in `<context>`).

    Change nothing else in the file. Do not run formatters or the test suite (docs-only, no suite needed).
  </action>
  <verify>
    <automated>
      node /Users/forrest/.claude/gsd-core/bin/gsd-tools.cjs query summary-extract .planning/phases/26-anchor-arm-deterministic-cache/26-04-SUMMARY.md --fields one_liner
      .venv/bin/python -c "import yaml; t=open('.planning/phases/26-anchor-arm-deterministic-cache/26-04-SUMMARY.md').read(); d=yaml.safe_load(t.split('---',2)[1]); assert d['requires'][0]['provides']=='rule anchors, anchor: route, SearchOptions.anchor_terms', d['requires'][0]['provides']; print('PyYAML OK:', d['requires'][0]['provides'])"
      S1_NUMSTAT=$(git show --format= --numstat HEAD -- .planning/phases/26-anchor-arm-deterministic-cache/26-04-SUMMARY.md) && printf '%s\n' "$S1_NUMSTAT" | grep -c '^1\t1\t' | grep -v '^#' | grep -c '^1$'
      S1_FILES=$(git show --format= --name-only HEAD) && printf '%s\n' "$S1_FILES" | grep -v '^#' | grep -c '^\.planning/phases/26-anchor-arm-deterministic-cache/26-04-SUMMARY\.md$'
      S1_SUBJ=$(git log -1 --format=%s) && printf '%s\n' "$S1_SUBJ" | grep -c '^docs(phase-26): quote the 26-04 summary frontmatter scalar that broke YAML parsing$'
      S1_MSG=$(git log -1 --format=%B) && S1_TRAILERS=$(printf '%s\n' "$S1_MSG" | git interpret-trailers --parse) && printf '%s\n' "$S1_TRAILERS" | grep -ci 'co-authored-by\|co-author' | grep -v '^#' | grep -c '^0$'
      S1_AUTHOR=$(git log -1 --format='%an %ae') && printf '%s\n' "$S1_AUTHOR" | grep -c 'Tao Zhang'
      S1_WT=$(git status --porcelain -- .planning/phases/26-anchor-arm-deterministic-cache/26-04-SUMMARY.md) && printf '%s\n' "$S1_WT" | grep -vc '.' | grep -v '^#' | grep -c '^1$'
    </automated>
  </verify>
  <done>
    - The 26-04 summary frontmatter parses: the summary-extract query exits 0 [HEAD=exit 1 EXPECT=exit 0] and the PyYAML assertion prints the exact rule-anchors string [HEAD=ScannerError EXPECT=pass].
    - The POST-COMMIT `git show --numstat HEAD` on that path reports a single `1  1` line [HEAD=0 EXPECT=1] and `git show --name-only HEAD` lists exactly the 26-04 summary [HEAD=0 EXPECT=1]; the working tree is clean for that path (it was committed, not left dirty); the file body is untouched.
    - Exactly one standalone commit exists with subject `docs(phase-26): quote the 26-04 summary frontmatter scalar that broke YAML parsing` [HEAD=0 EXPECT=1], containing only the 26-04 summary (1 insertion, 1 deletion), authored by Tao Zhang [HEAD=1 EXPECT=1], with no co-author trailer (trailer parse count 0 [HEAD=0 EXPECT=0]). No second automatic per-task commit was created.
  </done>
</task>

<task type="auto">
  <name>Task 2: Correct the stale STATE.md wording (edit only, do NOT commit)</name>
  <files>.planning/STATE.md</files>
  <precondition>STATE.md at HEAD is the version described in <context> (line 4 milestone_name with trailing `</summary>`, one `5/5 must-haves` in Current Focus, the single optional audit-debt bullet, and the Phase 26 audit-debt blocker). This plan does NOT commit STATE.md — the orchestrator does.</precondition>
  <action>
    Edit .planning/STATE.md with scoped, surgical replacements. Leave every other line byte-identical. Do NOT commit this file and do NOT stage it.

    a. Current Focus bullet (line 26): replace the substring `5/5 must-haves` with `6/6 must-haves（含 1 条 owner 接受的 override）`. This must agree with 26-VERIFICATION.md frontmatter `score: 6/6 must-haves verified (1 accepted by override)`. Do NOT touch the two historical `6/6 must-haves` mentions (lines 117 and 446) or the `12/12 must-haves` Phase 25 mention.

    b. Frontmatter line 4 `milestone_name`: drop the trailing `</summary>` so the value ends with `(started 2026-11-27)`. Change only that trailing tag; keep the rest of the line (`milestone_name: Anchor-Augmented Retrieval Evidence (Phases 25-27) — IN PROGRESS (started 2026-11-27)`) intact.

    c. Under `## Operator Next Steps`, extend the optional audit-debt bullet so it names all three commands: `/gsd-validate-phase 25`, `/gsd-secure-phase 25` and `/gsd-validate-phase 26`. Keep it one bullet; note in its prose that `25-VALIDATION.md` and `26-VALIDATION.md` are still `draft` and no `25-SECURITY.md` exists. Do not change the other next-step bullet (`/gsd-discuss-phase 27`).

    d. Under `### Blockers/Concerns`, extend the first bullet (the one tagged `[Phase 26, audit debt]`) so it also names the Phase 25 debt, appending the exact clause: `25-VALIDATION.md` 仍为 `draft`，且没有 `25-SECURITY.md`。 Keep the existing Phase 26 text (`26-VALIDATION.md` 仍为 `draft` / `26-SECURITY.md` 已有 / `threats_open: 0`) unchanged.

    e. Add ONE decision entry as the first bullet of a NEW block placed directly ABOVE the line `Full log: PROJECT.md Key Decisions. Recent (Phase 26, 2026-11-28):` (i.e. above `Recent (Phase 26, 2026-11-28):`). The new block is titled `Recent (record cleanup, 2026-11-30):` and its single bullet is exactly this text (copy verbatim, including the full-width punctuation and the Chinese characters):

    - [2026-11-30]: WINDOWS #14 / #15（Phase 19 的两项人工检查）关闭为 fixed。#14（19-13 Task 3）由 orchestrator 代 operator 在临时索引上执行并通过：索引用仓库 docs/ 的 17 个 Markdown 文件建成，查询 metadata filter 返回 10 行；取 rank 3（docs/mcp-server.md，score 3.920028645785378e-06）作阈值，--min-score 等于该行 --json 分数时该行保留、分数与排名不变；10 行逐行作阈值全部保留，且结果恰为分数不低于阈值的前缀；阈值上浮一个 ULP 时该行被丢弃。#15（19-14 Task 2）的同一判断已由 UAT test 14 于 2026-11-27 记为 pass，2026-11-30 复核两段 help 文本逐字未变。operator 于 2026-11-30 授权关闭两条。

    Keep a blank line between the new block's bullet and the existing `Full log: ...` line so the two blocks stay readable. Do not add this entry to the Quick Tasks Completed table and do not edit the WINDOWS file.

    After editing, run the verification commands in `<verify>`. Do NOT run `git add`, `git commit`, or any command that would stage or commit STATE.md. The orchestrator owns the STATE.md commit. Target a small diff (about 10 changed lines or fewer).
  </action>
  <verify>
    <automated>
      sed -n '4p' .planning/STATE.md | grep -c '</summary>' | grep -v '^#' | grep -c '^0$'
      grep -n '6/6 must-haves' .planning/STATE.md | grep -c 'Current Focus'
      grep -c '6/6 must-haves（含 1 条 owner 接受的 override）' .planning/STATE.md
      awk '/^## Operator Next Steps/,0' .planning/STATE.md | grep -c -e '/gsd-validate-phase 25' -e '/gsd-secure-phase 25' -e '/gsd-validate-phase 26'
      awk '/Phase 26, audit debt/{print}' .planning/STATE.md | grep -c '25-VALIDATION.md.*25-SECURITY.md'
      grep -c 'Recent (record cleanup, 2026-11-30):' .planning/STATE.md
      grep -c 'WINDOWS #14 / #15（Phase 19 的两项人工检查）关闭为 fixed' .planning/STATE.md
      git diff --stat -- .planning/STATE.md
      git status --porcelain -- .planning/STATE.md
    </automated>
  </verify>
  <done>
    - `sed -n '4p' | grep -c '</summary>'` prints 0 [HEAD=1 EXPECT=0] and `grep -n '6/6 must-haves'` matches the Current Focus bullet (one hit) [HEAD=0 near Current Focus EXPECT=1].
    - The exact count `6/6 must-haves（含 1 条 owner 接受的 override）` appears once [HEAD=0 EXPECT=1]; `5/5 must-haves` is gone from the Current Focus.
    - The `## Operator Next Steps` region contains all three commands in one optional audit-debt bullet [HEAD=0 EXPECT=1 line matching the three-command bullet]; the Phase 26 audit-debt blocker also names the Phase 25 debt [HEAD=0 EXPECT=1].
    - A `Recent (record cleanup, 2026-11-30):` block exists above `Recent (Phase 26, 2026-11-28):` with the exact WINDOWS #14 / #15 closure bullet [HEAD=0 EXPECT=1].
    - `git diff --stat -- .planning/STATE.md` shows a small diff (about 10 changed lines or fewer) and `git status --porcelain -- .planning/STATE.md` shows it as modified-but-uncommitted; STATE.md was NOT committed or staged by this plan.
  </done>
</task>

<task type="auto">
  <name>Task 3: Track the v1.3 research brief byte for byte and commit it on its own</name>
  <files>.planning/v1.3-ui-anchor-milestone-research.md</files>
  <precondition>.planning/v1.3-ui-anchor-milestone-research.md is untracked (`git ls-files` on it is empty), 24141 bytes, SHA-256 f05592801e44835423d084b95338da9a53d6e8e234eead2186d66cb849df82b4, and is cited by .planning/REQUIREMENTS.md:9. It must remain byte-for-byte unchanged.</precondition>
  <action>
    Put the research brief under version control WITHOUT editing its content.

    1. `git add -- .planning/v1.3-ui-anchor-milestone-research.md` (stage exactly this one file; do not use `git add -A`, `git add .`, or any glob that would also stage STATE.md, HANDOFF.json, .continue-here.md, or the quick PLAN/SUMMARY).
    2. `git commit -o -m "docs(research): track the v1.3 candidate-milestone research brief" -- .planning/v1.3-ui-anchor-milestone-research.md`. The `-o`/`--only` plus the explicit pathspec guarantee that only this path is committed even though STATE.md is modified and other files are untracked/staged; a scratch dry-run confirmed this. Do NOT add a body, a Co-Authored-By line, a `--trailer`, or any co-author trailer. This single commit is the whole of Task 3 — do not run a second, automatic per-task commit (see COMMIT OWNERSHIP in `<context>`).
    3. Verify byte-for-byte preservation: the file's SHA-256 must still be `f05592801e44835423d084b95338da9a53d6e8e234eead2186d66cb849df82b4` (record the hash BEFORE `git add` and compare after; git must store the blob with this identical content). Confirm `git ls-files` now lists the path, the commit contains exactly one file (the research brief, as a new file), and the commit message has no co-author trailer.
    4. Confirm the commit did NOT sweep in STATE.md, .planning/HANDOFF.json, .planning/.continue-here.md, or the quick PLAN/SUMMARY: `git show --format= --name-only HEAD` lists only `.planning/v1.3-ui-anchor-milestone-research.md`, and `git status --porcelain` still shows STATE.md modified and the two untracked handoff files unchanged.

    Do not modify the research brief's content, do not run the test suite, and do not commit any other file.
  </action>
  <verify>
    <automated>
      S3_HASH=$(shasum -a 256 .planning/v1.3-ui-anchor-milestone-research.md) && printf '%s\n' "$S3_HASH" | grep -c 'f05592801e44835423d084b95338da9a53d6e8e234eead2186d66cb849df82b4'
      S3_TRACKED=$(git ls-files -- .planning/v1.3-ui-anchor-milestone-research.md) && printf '%s\n' "$S3_TRACKED" | grep -c '^\.planning/v1.3-ui-anchor-milestone-research\.md$'
      S3_FILES=$(git show --format= --name-only HEAD) && printf '%s\n' "$S3_FILES" | grep -v '^#' | grep -c '^\.planning/v1.3-ui-anchor-milestone-research\.md$'
      S3_OTHERS=$(git show --format= --name-only HEAD) && printf '%s\n' "$S3_OTHERS" | grep -vc '^\.planning/v1.3-ui-anchor-milestone-research\.md$' | grep -v '^#' | grep -c '^0$'
      S3_SUBJ=$(git log -1 --format=%s) && printf '%s\n' "$S3_SUBJ" | grep -c '^docs(research): track the v1.3 candidate-milestone research brief$'
      S3_MSG=$(git log -1 --format=%B) && S3_TRAILERS=$(printf '%s\n' "$S3_MSG" | git interpret-trailers --parse) && printf '%s\n' "$S3_TRAILERS" | grep -ci 'co-authored-by\|co-author' | grep -v '^#' | grep -c '^0$'
      S3_AUTHOR=$(git log -1 --format='%an %ae') && printf '%s\n' "$S3_AUTHOR" | grep -c 'Tao Zhang'
      S3_STATUS=$(git status --porcelain) && printf '%s\n' "$S3_STATUS" | grep -c ' M .planning/STATE.md'
    </automated>
  </verify>
  <done>
    - The research brief is git-tracked (`git ls-files` returns the path) [HEAD=untracked EXPECT=tracked] and its SHA-256 is unchanged at f05592801e44835423d084b95338da9a53d6e8e234eead2186d66cb849df82b4 [HEAD=same EXPECT=same].
    - Exactly one standalone commit exists with subject `docs(research): track the v1.3 candidate-milestone research brief`, containing only the research brief as a new file (name-only HEAD lists that path once, with zero other files) [HEAD=0 EXPECT=1 path, 0 others], authored by Tao Zhang, with no co-author trailer (trailer parse count 0 [HEAD=0 EXPECT=0]).
    - The commit did not include STATE.md, .planning/HANDOFF.json, .planning/.continue-here.md, or the quick PLAN/SUMMARY; STATE.md remains modified and the two handoff files remain untracked and unchanged.
  </done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| YAML frontmatter -> GSD tooling | `summary-extract` and other GSD queries parse the 26-04 SUMMARY frontmatter as YAML; an unquoted `: ` scalar silently empties every field, so tooling reads a structured record as empty. Quoting it restores a trusted parse. |
| Documentation record -> project state | STATE.md is consumed by the orchestrator (decisions, blockers, next steps, must-have counts). Stale counts and stray markup (`</summary>`) misrepresent the Phase 26 sign-off to downstream phases. |
| Untracked artifact -> repository of record | REQUIREMENTS.md cites the v1.3 research brief as a basis; an untracked file can be lost or diverge from the cited content. Tracking it byte-for-byte makes the citation durable. |
| Commit authorship -> repository history | The two standalone commits must be attributable only to the configured git user; an injected co-author trailer would falsify authorship. No external service or package install is involved. |

## STRIDE Threat Register

Threat IDs are unique within this quick plan; no other PLAN exists in this directory, so numbering starts at T-quick-hvy-01 and the reserved T-quick-hvy-SC is kept.

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-quick-hvy-01 | Tampering | 26-04-SUMMARY.md frontmatter | low | mitigate | Quote only the one offending `provides:` scalar (and any other plain scalar containing the colon-space sequence); verify with summary-extract exit 0, PyYAML `requires[0]['provides']` equality, and a `1  1` numstat so no body or other field changes. |
| T-quick-hvy-02 | Tampering | STATE.md stale wording | low | mitigate | Five scoped replacements only; verify the `</summary>` line-4 count goes 1 -> 0, the Current Focus `6/6` count, the three-command next-steps bullet, the Phase 25 blocker clause, and the new record-cleanup block; keep the diff at about 10 changed lines or fewer and leave STATE.md uncommitted. |
| T-quick-hvy-03 | Repudiation / Tampering | git commit authorship and contents | low | mitigate | Two standalone commits with exact subjects, explicit pathspec + `-o` for the new file, no body/No Co-Authored-By/`--trailer`; verify each commit's name-only file list, the configured author, and `git interpret-trailers --parse` returning no co-author trailer. |
| T-quick-hvy-04 | Information disclosure (integrity) | v1.3 research brief bytes | low | mitigate | Record the pre-add SHA-256 and confirm it is unchanged after `git add`/commit; the blob stored in git must equal the cited file, with no edit to its content. |
| T-quick-hvy-SC | Tampering | npm/pip/cargo installs | low | accept | This plan installs nothing, adds no dependency, and touches no package manifest or lockfile. The one external binary (gsd-tools.cjs) is read-only tooling invoked for a verification query, not an install. |

</threat_model>

<verification>
1. Task 1: summary-extract on 26-04-SUMMARY.md exits 0; PyYAML parses the frontmatter with requires[0]['provides'] equal the exact rule-anchors string; the diff and the committed `git show --numstat` on that path are each a single `1  1` line; the commit holds only that file, is authored by Tao Zhang, and has no co-author trailer.
2. Task 2: STATE.md line 4 has no `</summary>`; Current Focus reads `6/6 must-haves（含 1 条 owner 接受的 override）`; the optional next-steps bullet names all three validate/secure commands; the Phase 26 audit-debt blocker also names the Phase 25 debt; a `Recent (record cleanup, 2026-11-30):` block with the exact WINDOWS #14 / #15 bullet sits above the Phase 26 block; the STATE.md diff is about 10 changed lines or fewer and STATE.md is NOT committed or staged.
3. Task 3: the research brief is tracked, its SHA-256 is unchanged, its standalone commit contains only that one new file, is authored by Tao Zhang, and has no co-author trailer; STATE.md remains modified and the two handoff files remain untracked and unchanged.
4. Global scope: no file under src/, tests/ or docs/ changed; ROADMAP.md, PROJECT.md, REQUIREMENTS.md, .planning/WINDOWS.md, .planning/HANDOFF.json, .planning/.continue-here.md, the quick PLAN.md and the quick SUMMARY.md are untouched; no test suite was run (docs-only). The orchestrator commits STATE.md, closes the two WINDOWS entries, and re-runs the Phase 26 verifier after this task.
</verification>

<success_criteria>
- The 26-04 summary frontmatter is valid YAML again and GSD tooling can read it; the edit is exactly one changed line in a standalone commit with no co-author trailer.
- STATE.md's stale 5/5 count and stray `</summary>` are corrected, the optional audit-debt bullet covers all three commands, the Phase 25/26 audit debt is recorded, and the WINDOWS #14 / #15 closure decision is logged — all in an uncommitted, small diff.
- The v1.3 research brief is version-controlled byte for byte unchanged in its own standalone commit with no co-author trailer.
- Both standalone commits contain only their intended file, are authored by the configured git user, and the orchestrator's follow-up (STATE.md docs commit, WINDOWS closure, Phase 26 verifier re-run) is left intact.
</success_criteria>

<output>
Create `.planning/quick/261130-hvy-record-cleanup-after-the-phase-26-sign-o/261130-hvy-SUMMARY.md` when done
</output>
