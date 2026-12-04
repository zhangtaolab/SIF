---
phase: quick-261204-dpg
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - src/sif/cli/commands/search.py
  - tests/unit/cli/test_lex_route.py
  - src/sif/_version.py
  - server.json
  - .claude-plugin/plugin.json
  - .claude-plugin/marketplace.json
  - docs/installation.md
  - docs/changelog.md
  - tests/test_release_metadata.py
autonomous: true
requirements: [QUICK-261204-DPG]

estimate:
  tokens: 55000
  raw_tokens: 35000
  tasks: 2
  confidence: low

must_haves:
  truths:
    - "`sif search query \"lex:<q>\"` on a base install (core dependencies only, so no sentence-transformers/torch from the `embed` extra) returns BM25 results instead of failing: the CLI constructs no `EmbeddingManager`, calls no `load_model()`, runs no identity probe, and hands `SearchPipeline` `embedder=None` with `anchor_resolver=None`."
    - "The ANCHOR route keeps its existing behaviour exactly: still zero-construction (no model load, no reranker) AND still constructs `AnchorResolver` and passes it to the pipeline as `anchor_resolver`; the ANCHOR rerank rejection is unchanged."
    - "Every route that can touch a vector still constructs exactly as at HEAD: `vec:`, `hyde:`, `expand:` and the default hybrid route call `EmbeddingManager.from_settings(settings)` then `load_model()`, exactly once."
    - "`lex:` combined with `--rerank` (or `SIF_RERANK_ENABLED=true`) stays accepted rather than rejected, its results stay identical to HEAD, and no reranker is constructed --- the BM25 exit in `SearchPipeline.search` returns before the rerank stage, so the reranker was never called on this route even before the fix."
    - "All release surfaces report the new patch release and agree with the single literal in `src/sif/_version.py`: both `version` fields in `server.json`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, the `sif --version` sample in `docs/installation.md`, the new `## [1.3.2]` changelog section plus its `compare/v1.3.2...HEAD` and release links, and the release-metadata tests."
    - "Nothing is published: no `git tag`, no `git push`, no `uv build`, no `twine` --- the orchestrator owns publication. No stale `1.3.1` literal survives outside the changelog's historical entries."
  artifacts:
    - "src/sif/cli/commands/search.py --- `bm25_route` route detection and a zero-construction branch covering both `SearchType.BM25` and `SearchType.ANCHOR`, with the resolver constructed only for ANCHOR"
    - "tests/unit/cli/test_lex_route.py --- CLI regression tests proving the `lex:` route loads no embedder, passes no embedder/resolver/reranker, still accepts `--rerank`, and that the hybrid route still loads"
    - "src/sif/_version.py --- the single `version__` literal bumped to `1.3.2`"
    - "server.json --- both `version` fields bumped to the new release"
    - ".claude-plugin/plugin.json --- plugin manifest version bumped"
    - ".claude-plugin/marketplace.json --- marketplace plugin entry version bumped"
    - "docs/installation.md --- the `sif, version` expected-output sample bumped"
    - "docs/changelog.md --- new `## [1.3.2]` section (issue #10 fix) and updated Unreleased/release link definitions"
    - "tests/test_release_metadata.py --- changelog/version assertions pin the new release plus a cross-surface consistency test"
  key_links:
    - "src/sif/search/hybrid.py PREFIX_ROUTES (`lex:` -> SearchType.BM25) -> src/sif/cli/commands/search.py query_cmd route resolution -> zero-construction branch -> SearchPipeline(embedder=None, anchor_resolver=None)"
    - "src/sif/search/hybrid.py SearchPipeline.search `SearchType.BM25` exit (before the rerank stage) -> why the `lex:` route needs no embedder and no reranker"
    - "src/sif/cli/commands/search.py `anchor_route` -> AnchorResolver construction kept on the ANCHOR route only"
    - "tests/unit/cli/test_anchor_flag.py::_invoke patch scaffold -> tests/unit/cli/test_lex_route.py lex-route regression coverage"
    - "src/sif/_version.py -> server.json / .claude-plugin manifests / docs/installation.md sample / docs/changelog.md / tests/test_release_metadata.py (all must agree)"
---

<objective>
Fix GitHub issue #10 and prepare the 1.3.2 release metadata.

Issue #10: `sif search query "lex:..."` is a BM25-only route, but the CLI still constructs an `EmbeddingManager` and loads the embedding model before dispatch, so the command fails outright on a base install that has no embedding backend. The zero-construction branch added for the ANCHOR arm (`src/sif/cli/commands/search.py:1312-1314`, gated on `anchor_route` at `:1288`) already proves the pattern; it simply never applied to `SearchType.BM25`.

Root cause (verified at HEAD `14b93cd6`, branch `main`, clean tree): `route` is resolved from `PREFIX_ROUTES` at `src/sif/cli/commands/search.py:1279-1287`, but only `anchor_route = route is SearchType.ANCHOR` (`:1288`) diverts construction. A `lex:` query therefore falls into the `else` arm at `:1329`, which calls `EmbeddingManager.from_settings(settings)` and `manager.load_model()`. On a base install --- core dependencies only; `sentence-transformers`/`torch` live in the `embed`/`all` extras (`pyproject.toml` `[project.optional-dependencies]`) --- that raises, and the CLI reports a failed model load for a query that needs no model at all.

Purpose: make the lexical route usable on a base install with zero model construction, without changing ANCHOR, without changing any other route's construction, and without changing any search result.

Then bump the release metadata to `1.3.2` across every surface the project pins (version literal, registry manifest, plugin manifests, install-docs sample, changelog, release-metadata tests). Publication is explicitly out of scope: no tag, no push, no build, no upload --- the orchestrator handles it.

Output: a fixed CLI query route with a CLI-level regression test, and a consistent `1.3.2` release metadata set.
</objective>

<execution_context>
@$HOME/.codebuddy/gsd-core/workflows/execute-plan.md
@$HOME/.codebuddy/gsd-core/templates/summary.md
</execution_context>

<context>
@CLAUDE.md
@src/sif/cli/commands/search.py
@src/sif/search/hybrid.py
@tests/unit/cli/test_anchor_flag.py
@tests/unit/cli/test_search.py
@tests/test_release_metadata.py
@docs/changelog.md

Planning-time observations (live, 2026-12-04, branch `main` at HEAD `14b93cd6`, clean working tree; HEAD is the `v1.3.1` release commit and carries that tag, so the next patch is `1.3.2`):

- Baseline at HEAD: `pytest tests/unit/cli/test_anchor_flag.py tests/unit/cli/test_search.py tests/test_release_metadata.py -q --no-cov -p no:cacheprovider` reports **246 passed in 2.01s**. Use the `pytest` / `ruff` / `ty` on PATH (`/Users/forrest/miniconda3/bin/*`, conda base); do not use `.venv/bin/python -m pytest`.
- `PREFIX_ROUTES` is the single prefix table at `src/sif/search/hybrid.py:43-49`: `lex:` -> `SearchType.BM25`, `vec:` -> VECTOR, `hyde:` -> HYDE, `expand:` -> EXPAND, `anchor:` -> ANCHOR. `SearchType` is already imported into the CLI module (`src/sif/cli/commands/search.py:30`).
- The edit site in `query_cmd`: `anchor_route = route is SearchType.ANCHOR` at `:1288`; `rerank_requested = rerank or settings.rerank_enabled` at `:1293`; the ANCHOR-only rerank rejection at `:1294-1306`; the `# ANC-01` zero-construction comment at `:1312-1313`; `anchor_resolver: Any = None` at `:1314`; `if anchor_route:` at `:1315`; the constructing `else:` arm starts at `:1329` (model load `:1331-1339`, identity closure `:1343-1350`, `QueryExpansion` `:1351`, reranker gate `:1355-1372`, `embedder = manager.model` `:1373`). The run-level anchor metadata read is `if anchor_route:` at `:1411`.
- `SearchPipeline.search` exits at `src/sif/search/hybrid.py:412-419` for `SearchType.BM25`: `self.hybrid.bm25.search(...)` then `return enrich_results(...)`. The rerank stage is far below, on the hybrid arm only (`:544-556`), so a reranker passed to the pipeline is never invoked on a `lex:` query. This is why extending zero-construction to BM25 removes a wasted model load without changing one byte of output.
- `SearchPipeline.__init__` (`src/sif/search/hybrid.py:278-296`) already accepts `embedder: Embedder | None = None` and `anchor_resolver: AnchorResolver | None = None`, and the ANCHOR arm proves a pipeline invocation works with both `None`. `HybridSearcher` -> `VectorSearcher` construction (the sqlite-vec guard) is unchanged by this plan, and `sqlite-vec` is a core dependency.
- Test scaffold: `tests/unit/cli/test_anchor_flag.py:43-105` defines `_invoke(tmp_path, args, *, settings=None, forbid_model_load=False, forbid_reranker=False, anchor_resolution=None, extra_patches=())`, returning `(result, pipeline, pipeline_cls, create_reranker, from_settings)` and raising `AssertionError` from the patched constructors when a forbid flag is set. `_settings(**overrides)` at `:29` wraps `tests.unit.cli.test_search._query_settings_mock` (which pins `rerank_enabled=False` and every anchor default). Reuse both by import; do not duplicate the scaffold.
- No CLI test currently mentions `lex:` (`grep -rln 'lex:' tests/unit/cli/` -> no matches), so this bug has no CLI-level coverage today. The MCP backend already routes `lex:` before any load (`tests/unit/mcp/test_lazy_embedder.py:397-421`) and must not be touched.
- Release surfaces that carry the literal at HEAD, confirmed by `grep -rn '1\.3\.1'`: `src/sif/_version.py:3`, `server.json:5` and `:10`, `.claude-plugin/plugin.json:3`, `.claude-plugin/marketplace.json:12`, `docs/installation.md:352` (the `sif, version 1.3.1` sample), `docs/changelog.md:38`, `:45`, `:335`, `:336`, and `tests/test_release_metadata.py:60-70`. `uv.lock` has no `docsif` entry, `README.md`/`pyproject.toml` carry no version literal, and `pyproject.toml` uses `dynamic = ["version"]`, so nothing else needs a bump.
- `tests/test_release_metadata.py` pins exact strings: `test_changelog_has_1_3_1` asserts `## [1.3.1]`, `[1.3.1]:` and `compare/v1.3.1...HEAD`; `test_version_literal_is_1_3_1` asserts the version literal. Both must move to the new release or the suite goes red the moment the literal moves.
- Changelog shape: the newest release section is `## [1.3.1] - 2026-12-04`, directly under the (stale, boilerplate) `## [Unreleased]` block; link definitions live in the file footer (`:335-345`). Add the new section above `## [1.3.1]`, and repoint the `[Unreleased]` compare link so it compares from the new tag.
- **PUBLICATION IS OUT OF SCOPE (hard constraint):** do not run `git tag`, `git push`, `uv build`, `twine`, or any release workflow. Do not edit `.github/workflows/publish.yml` --- its tag gate already reads `src/sif/_version.py`.
- **COMMIT OWNERSHIP (overrides the executor default task-commit protocol):** each task ends with exactly one explicit `git commit` whose subject/body are given in that task. That commit IS the task's commit --- no additional automatic per-task commit, no generated `{type}({phase}-{plan})` subject, and never stage anything outside that task's `<files>` list. Every subject carries the literal quick id `quick-261204-dpg`, and the evaluation scope is found with `git log --fixed-strings --grep=quick-261204-dpg`.
</context>
<tasks>

<task type="tracer">
  <name>Task 1: Route `lex:` through the same zero-construction path as ANCHOR</name>
  <files>src/sif/cli/commands/search.py, tests/unit/cli/test_lex_route.py</files>
  <reversibility rating="reversible">One enum-identity predicate plus one branch condition; reverting restores the eager model load with no data or contract migration.</reversibility>
  <action>
    Thin vertical slice: one predicate, one branch condition, and one CLI regression test that exercises the real `query_cmd` path with the model constructors booby-trapped.

    1. `src/sif/cli/commands/search.py`, immediately after `anchor_route = route is SearchType.ANCHOR` (`:1288`), add `bm25_route = route is SearchType.BM25`. Compare enum members by identity so an unparsed route or a differently-cased query can never satisfy it; do not substring-test the query text and do not add a truthiness check on `route`.

    2. Rewrite the `# ANC-01` comment block at `:1312-1314` and the branch at `:1315` so the zero-construction path covers both routes. Keep `anchor_resolver: Any = None` above the branch, change `if anchor_route:` to `if anchor_route or bm25_route:`, and inside the branch construct `AnchorResolver(db.connection, settings)` only when `anchor_route` is true --- a `lex:` query must leave `anchor_resolver` as `None`. Keep the local `from sif.search.anchor import AnchorResolver` inside the `anchor_route` guard so a `lex:` query does not even import the anchor module. Reword the comment so it states the shared reason: BM25 and ANCHOR are both pure BM25 single-leg routes that return before the vector and rerank stages, so neither needs an embedder, an identity probe, an expander or a reranker.

    3. Leave everything else byte-identical: do not touch the ANCHOR-only rerank rejection at `:1294-1306`, the `else:` constructing arm at `:1329-1373`, the `if anchor_route:` metadata read at `:1411`, `pipeline_query`, `PREFIX_ROUTES`, `SearchPipeline`, or the MCP backend (`src/sif/mcp/backend.py`). A `lex:` query with `--rerank` or `SIF_RERANK_ENABLED=true` stays accepted: the BM25 exit in `SearchPipeline.search` returns before the rerank stage, so rejecting it now would turn a working invocation into a `UsageError` for no benefit. Record that reasoning in the comment so a future reader does not "fix" it into a rejection.

    4. Create `tests/unit/cli/test_lex_route.py`. Import the scaffold rather than copying it: `from tests.unit.cli.test_anchor_flag import _invoke, _settings`, plus `from pathlib import Path`. Add a module docstring stating that issue #10's `lex:` route must construct zero embedding models. Pass `forbid_model_load=True` on every `lex:` case so a regression fails loudly instead of silently loading a model, and cover exactly these behaviours:
       - `lex:q` exits 0, `from_settings` was never called, and `pipeline.search` received the verbatim `lex:q` text.
       - `lex:q` hands the pipeline `embedder is None`, `anchor_resolver is None` and `reranker is None` (read `pipeline_cls.call_args.kwargs`), proving the route is zero-construction end to end rather than merely late-loading.
       - `lex:q --rerank`, and one case with `settings=_settings(rerank_enabled=True)`, exits 0 with no model load and no reranker construction, pinning the accepted-not-rejected decision from step 3.
       - A control case: `q` (default hybrid) still calls `from_settings` exactly once --- the guard against an over-broad predicate that would silently break every vector route.
       - A control case: `q --anchor` still receives a real `AnchorResolver` instance as `anchor_resolver` and still loads no model, proving ANCHOR survived the refactor.
       Do not add real-database or real-model tests: the mocked pipeline is the contract boundary here, and the pipeline's own BM25 exit is already covered by `tests/unit/search/test_hybrid.py`.

    5. Run the commands in `<verify>`, then stage exactly the two files and commit once: `git add -- src/sif/cli/commands/search.py tests/unit/cli/test_lex_route.py` followed by `git commit -m "fix(quick-261204-dpg): stop constructing an embedder on the lex: query route" -m "Refs #10"`. No closing keyword, no trailer, no additional automatic commit.
  </action>
  <verify>
    <automated>
      pytest tests/unit/cli/test_lex_route.py tests/unit/cli/test_anchor_flag.py tests/unit/cli/test_anchor_cli.py tests/unit/cli/test_search.py -q --no-cov -p no:cacheprovider
      test "$(grep -c -F 'bm25_route = route is SearchType.BM25' src/sif/cli/commands/search.py)" -eq 1  # [HEAD=0 EXPECT==1 @14b93cd6]
      test "$(grep -c -F 'if anchor_route or bm25_route:' src/sif/cli/commands/search.py)" -eq 1  # [HEAD=0 EXPECT==1 @14b93cd6]
      test "$(grep -c -F 'if anchor_route and rerank_requested:' src/sif/cli/commands/search.py)" -eq 1  # [HEAD=1 EXPECT==1 @14b93cd6]
      test "$(grep -c -F 'def test_' tests/unit/cli/test_lex_route.py)" -ge 4  # [HEAD=0 EXPECT>=4 @14b93cd6]
      test "$(grep -c -F 'forbid_model_load=True' tests/unit/cli/test_lex_route.py)" -ge 4  # [HEAD=0 EXPECT>=4 @14b93cd6]
      ruff check src/sif/cli/commands/search.py tests/unit/cli/test_lex_route.py
      ruff format --check src/sif/cli/commands/search.py tests/unit/cli/test_lex_route.py
      T1_SUBJ=$(git log -1 --format=%s) && test "$T1_SUBJ" = "fix(quick-261204-dpg): stop constructing an embedder on the lex: query route"  # [HEAD=0 EXPECT==1 @14b93cd6]
      T1_BODY=$(git log -1 --format=%b) && test "$T1_BODY" = "Refs #10"  # [HEAD=0 EXPECT==1 @14b93cd6]
      T1_MSG=$(git log -1 --format=%B) && test -z "$(printf '%s\n' "$T1_MSG" | grep -iE '^(fixes|closes|resolves) #10')"  # [HEAD=0 EXPECT==1 @14b93cd6 GUARD MUTATION: a closing-keyword line added to the commit body]
      T1_FILES=$(git show --format= --name-only HEAD) && test "$(printf '%s\n' "$T1_FILES" | sort | tr '\n' ' ')" = "src/sif/cli/commands/search.py tests/unit/cli/test_lex_route.py "  # [HEAD=0 EXPECT==1 @14b93cd6]
    </automated>
  </verify>
  <done>
    - `sif search query "lex:anything"` never calls `EmbeddingManager.from_settings`, never calls `load_model()`, and never builds an identity closure; the pipeline receives `embedder=None` and `anchor_resolver=None`.
    - The ANCHOR route still constructs an `AnchorResolver` and passes it to the pipeline, and `--anchor` with `--rerank` is still rejected with the existing message.
    - A default hybrid query, plus `vec:`, `hyde:` and `expand:`, still construct and load the embedder exactly once, unchanged from HEAD.
    - `lex:` with `--rerank` (flag or setting) exits 0 with no reranker constructed and no model load.
    - The scoped pytest run is green, ruff check/format pass on both files, and the task commit is HEAD with the exact subject/body above and only the two listed files.
  </done>
</task>

<task type="auto">
  <name>Task 2: Bump every release surface to 1.3.2 and pin it in the metadata tests</name>
  <files>src/sif/_version.py, server.json, .claude-plugin/plugin.json, .claude-plugin/marketplace.json, docs/installation.md, docs/changelog.md, tests/test_release_metadata.py</files>
  <action>
    Release metadata only --- no source behaviour changes, and no publication.

    1. `src/sif/_version.py` --- set the single literal to `1.3.2`. Every other surface must agree with this file; it is what the publish workflow's tag gate reads.

    2. `server.json` --- bump both version fields (the top-level one and the `packages[0]` PyPI entry). They are independent literals, so a half-bump desynchronises the registry record from the package.

    3. `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json` --- bump the plugin manifest version and the marketplace plugin entry version. Preserve the existing JSON formatting (two-space indent, key order unchanged) and change no other field.

    4. `docs/installation.md` --- update the `sif --version` expected-output sample so it shows `sif, version 1.3.2`. Change only that one line inside the sample block; leave the surrounding help text untouched.

    5. `docs/changelog.md` --- insert a new release section above `## [1.3.1] - 2026-12-04`. Keep the existing boilerplate `## [Unreleased]` block where it is; this plan does not renumber it. Use today's date, 2026-12-04, and follow the Keep-a-Changelog heading shape of the neighbouring sections:
       - `### Fixed`: that `sif search query "lex:..."` no longer constructs an embedding model or loads an embedding backend, so the BM25-only route works on a base install without the `embed` extra (issue #10). State that results and ranking are unchanged.
       - `### Changed`: that the release version is now single-sourced at `1.3.2` in `src/sif/_version.py`, matching the wording of the previous release entry.
       - One sentence recording that the `lex:` route still accepts `--rerank` but, as before, the BM25 leg returns before the rerank stage, so the flag never had an effect there and no reranker is now constructed. This keeps the behaviour change auditable for a reader who relied on the old no-op flag.
       - Footer link definitions: repoint the `[Unreleased]` compare link to compare from the new tag, and add the `[1.3.2]` definition pointing at the new release tag above the `[1.3.1]` one. Do not delete or reorder the historical definitions.

    6. `tests/test_release_metadata.py` --- move the two version-pinned tests to the new release, keeping their current shape and docstring intent: the changelog test asserts the new section heading, its link definition and the new `compare/vX...HEAD` line; the version test asserts the new literal loaded via `runpy.run_path`. Rename each function so its name states the release it pins instead of leaving a stale name. Then add one consistency test that loads the literal from `src/sif/_version.py` and asserts `server.json`, `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json` all carry the same value --- parse with `json.loads` and check the exact key each surface uses, including both `server.json` fields. This is the guard that turns a forgotten half-bump into a red test instead of a bad publish.

    7. Confirm nothing else needs the bump before committing: `pyproject.toml` is `dynamic = ["version"]`, `uv.lock` has no `docsif` entry, and `README.md` carries no literal. Do not edit `.github/workflows/publish.yml`, `pyproject.toml` or `uv.lock`.

    8. Run the commands in `<verify>`, then stage exactly the seven files and commit once: `git add -- src/sif/_version.py server.json .claude-plugin/plugin.json .claude-plugin/marketplace.json docs/installation.md docs/changelog.md tests/test_release_metadata.py` followed by `git commit -m "chore(quick-261204-dpg): bump release metadata to the next patch" -m "Refs #10"`. No tag, no push, no build, no upload, no closing keyword, no trailer.
  </action>
  <verify>
    <automated>
      pytest tests/test_release_metadata.py tests/unit/cli/test_lex_route.py -q --no-cov -p no:cacheprovider
      python -c "import json, pathlib, runpy; v = runpy.run_path('src/sif/_version.py')['__version__']; s = json.loads(pathlib.Path('server.json').read_text()); p = json.loads(pathlib.Path('.claude-plugin/plugin.json').read_text()); m = json.loads(pathlib.Path('.claude-plugin/marketplace.json').read_text()); assert v == '1.3.2', v; assert s['version'] == v and s['packages'][0]['version'] == v; assert p['version'] == v; assert m['plugins'][0]['version'] == v"
      test "$(grep -c -F '"version": "1.3.2"' server.json)" -eq 2  # [HEAD=0 EXPECT==2 @14b93cd6]
      test "$(grep -c -F '"version": "1.3.2"' .claude-plugin/plugin.json)" -eq 1  # [HEAD=0 EXPECT==1 @14b93cd6]
      test "$(grep -c -F '"version": "1.3.2"' .claude-plugin/marketplace.json)" -eq 1  # [HEAD=0 EXPECT==1 @14b93cd6]
      test "$(grep -c -F '__version__ = "1.3.2"' src/sif/_version.py)" -eq 1  # [HEAD=0 EXPECT==1 @14b93cd6]
      test "$(grep -c -F 'sif, version 1.3.2' docs/installation.md)" -eq 1  # [HEAD=0 EXPECT==1 @14b93cd6]
      test "$(grep -c -F '## [1.3.2]' docs/changelog.md)" -eq 1  # [HEAD=0 EXPECT==1 @14b93cd6]
      test "$(grep -c -F 'compare/v1.3.2...HEAD' docs/changelog.md)" -eq 1  # [HEAD=0 EXPECT==1 @14b93cd6]
      test "$(grep -c -F 'compare/v1.3.1...HEAD' docs/changelog.md || true)" -eq 0  # [HEAD=1 EXPECT==0 @14b93cd6]
      test "$(grep -c -F '1.3.1' .claude-plugin/plugin.json || true)" -eq 0  # [HEAD=1 EXPECT==0 @14b93cd6]
      test "$(grep -c -F '1.3.1' server.json || true)" -eq 0  # [HEAD=2 EXPECT==0 @14b93cd6]
      test "$(grep -c -F '1.3.1' docs/installation.md || true)" -eq 0  # [HEAD=1 EXPECT==0 @14b93cd6]
      ruff check tests/test_release_metadata.py
      ruff format --check tests/test_release_metadata.py
      test "$(git tag --points-at HEAD | wc -l | tr -d ' ')" -eq 0  # [HEAD=1 EXPECT==0 @14b93cd6 -- the single v1.3.1 tag sits on the pre-plan release commit, so it must not reach the new HEAD] no tag on the release-metadata commit
      T2_SUBJ=$(git log -1 --format=%s) && test "$T2_SUBJ" = "chore(quick-261204-dpg): bump release metadata to the next patch"  # [HEAD=0 EXPECT==1 @14b93cd6]
      T2_BODY=$(git log -1 --format=%b) && test "$T2_BODY" = "Refs #10"  # [HEAD=0 EXPECT==1 @14b93cd6]
    </automated>
  </verify>
  <done>
    - `src/sif/_version.py`, both `server.json` fields, both plugin manifest versions, the `docs/installation.md` sample and the new changelog section all report `1.3.2`, and the new consistency test proves it.
    - `docs/changelog.md` carries a `## [1.3.2]` section dated 2026-12-04 with a Fixed entry naming issue #10, a Changed entry naming the new version, the `--rerank` note, and updated Unreleased/`1.3.2` link definitions; the historical `1.3.1` entry stays intact as history.
    - No file outside the seven listed files changed; `pyproject.toml`, `uv.lock`, `README.md` and the publish workflow are untouched.
    - Nothing was published: no tag on HEAD, no push, no build, no upload.
    - The scoped pytest run is green, ruff check/format pass, and the task commit is HEAD with the exact subject/body above.
  </done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| Query text -> route dispatch | A user string decides which construction path runs; a mis-detected route either loads a model a base install cannot load, or silently skips one a vector route requires. |
| Local process -> embedding backend | Model construction may run third-party code (sentence-transformers/torch, llama-cpp, remote OpenAI-compatible endpoints); skipping it on a lexical route also shrinks the code a query can reach. |
| Version literal -> registry and plugin consumers | The single literal in `src/sif/_version.py` must agree with `server.json`, the plugin manifests and the docs sample, or a tag publishes a version that registry clients resolve inconsistently. |

## STRIDE Threat Register

Threat IDs are unique within this quick plan; no other PLAN exists in this directory, so numbering starts at T-quick-dpg-01 and the reserved T-quick-dpg-SC is kept.

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-quick-dpg-01 | Elevation of privilege / DoS | `src/sif/cli/commands/search.py` zero-construction predicate | high | mitigate | The predicate is an enum identity comparison (`route is SearchType.BM25`), never a substring or truthiness test, and it is OR-ed onto the existing `anchor_route`. Control tests assert the default hybrid route still calls `from_settings` exactly once, and the unchanged `tests/unit/cli/test_search.py` vector-route tests keep `vec:`/`hyde:`/`expand:` construction honest, so an over-broad condition fails the suite instead of silently degrading vector search. |
| T-quick-dpg-02 | Tampering | `AnchorResolver` construction moved under a nested guard | medium | mitigate | The resolver is built only inside `if anchor_route`, and a control test asserts `q --anchor` still receives an `AnchorResolver` instance; the unchanged `tests/unit/cli/test_anchor_flag.py` and `test_anchor_cli.py` suites run in the same verify command. |
| T-quick-dpg-03 | Tampering / Integrity | Release surface drift (a half-bumped version) | medium | mitigate | One literal is bumped first and every other surface is aligned to it; a new consistency test in `tests/test_release_metadata.py` parses `server.json`, `plugin.json` and `marketplace.json` and compares them to `runpy.run_path('_version.py')`, backed by zero-count gates for the stale literal on the machine-readable surfaces. |
| T-quick-dpg-04 | Repudiation | Publication performed by the wrong actor | medium | mitigate | Publication is excluded from both tasks: no `git tag`, `git push`, `uv build` or `twine`, and the verify block asserts HEAD carries no tag. The orchestrator owns tagging and publishing. |
| T-quick-dpg-05 | Information disclosure | `lex:` route bypasses the identity probe | low | accept | The identity check only compares stored against loaded embedding dimensions; the BM25 route never reads vectors, so there is nothing for it to disclose or protect, and this is the behaviour the ANCHOR arm already shipped. |
| T-quick-dpg-SC | Tampering | npm/pip/cargo installs | low | accept | This plan installs no package, adds no dependency and touches no lockfile or package manifest; every tool (`pytest`, `ruff`, `ty`, `git`) is already on PATH. No package-legitimacy gate applies. |

</threat_model>

<verification>
1. Route behaviour: `pytest tests/unit/cli/test_lex_route.py tests/unit/cli/test_anchor_flag.py tests/unit/cli/test_anchor_cli.py tests/unit/cli/test_search.py -q --no-cov -p no:cacheprovider` passes, proving zero construction on `lex:`, unchanged ANCHOR resolver injection, accepted-but-inert `--rerank` on `lex:`, and unconditional construction on the hybrid control.
2. No collateral change: `git diff 14b93cd6 -- src/sif/search/ src/sif/mcp/ src/sif/embedding/` is empty; under `src/` only `src/sif/cli/commands/search.py` and `src/sif/_version.py` changed.
3. Release consistency: the `python -c` cross-surface assertion in Task 2 passes, `pytest tests/test_release_metadata.py` is green, and no stale literal survives on `server.json`, `.claude-plugin/*` or `docs/installation.md`.
4. Global quality: `ruff check src tests`, `ruff format --check src tests`, `ty check src/sif` and the full `pytest` run with the project coverage gate are green.
5. Publication hygiene: `git tag --points-at HEAD` is empty, `git status --porcelain` is clean after the second commit, no remote was written to, and exactly two commits carry the literal `quick-261204-dpg`, each with body `Refs #10` and no issue-closing keyword.
</verification>

<success_criteria>
- `sif search query "lex:<q>"` succeeds on a base install: zero `EmbeddingManager` construction, zero model load, zero identity probe, and `embedder=None` with `anchor_resolver=None` on the pipeline.
- ANCHOR is untouched --- still zero-construction, still gets an `AnchorResolver`, still rejects rerank --- and every vector-touching route still loads the model exactly as before.
- `lex:` with rerank stays accepted with unchanged results, and no reranker is constructed for it.
- A CLI regression test pins all of the above, and no existing test needed editing to make it pass.
- All release surfaces report the same `1.3.2` literal as `src/sif/_version.py`, the changelog documents the issue #10 fix, and the metadata tests pin the new release plus a cross-surface consistency check.
- Nothing is tagged, pushed or published; two atomic conventional commits carry the quick id and reference issue #10 without closing it.
</success_criteria>

<output>
Create `.planning/quick/261204-dpg-fix-issue-10-lex-route-loads-the-embeddi/261204-dpg-SUMMARY.md` when done
</output>
