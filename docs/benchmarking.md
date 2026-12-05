# Benchmarking

How SIF measures search quality: a committed synthetic fixture pack, a deterministic evaluator with graded metrics, a fixed parameter sweep with an explicit noise rule, and a held-out evidence bar that shipped defaults must clear before they can change.

```
┌──────────────────────────────────────────────────────────────────────┐
│                        Benchmark Pipeline                            │
│                                                                      │
│  ┌─────────────┐    ┌───────────────┐    ┌────────────┐             │
│  │   Fixture   │───►│    Search     │───►│  Graded    │             │
│  │  Pack (JSON │    │  Evaluator    │    │  Metrics   │             │
│  │  + corpus)  │    │ (per query)   │    │ (nDCG/Hit) │             │
│  └─────────────┘    └───────┬───────┘    └──────┬─────┘             │
│                            │                   │                    │
│                            ▼                   ▼                    │
│                    ┌───────────────┐    ┌──────────────────┐       │
│                    │ SearchPipeline│    │  BenchReport /   │       │
│                    │ (BM25+Vector  │    │  SweepRanking    │       │
│                    │  + RRF fusion)│    │  + verdict       │       │
│                    └───────────────┘    └──────────────────┘       │
└──────────────────────────────────────────────────────────────────────┘
```

## The Committed Fixture Pack

The pack lives at `tests/fixtures/bench/`:

| Path | Contents |
|------|----------|
| `corpus/` | 150 generated Markdown documents in four category directories |
| `queries.json` | 56 graded queries — 36 `tuning`, 20 `heldout` (9 + 5 per category) |
| `heldout_defaults.json` | The committed held-out evidence snapshot for the shipped defaults |
| `README.md` | The synthetic-only rule and the regeneration workflow |

The four categories each stress a different failure mode:

| Category | Docs | What it measures |
|----------|------|------------------|
| `keyword` | 40 | Exact-term rivalry — unique codenames with successor mentions |
| `synonym` | 38 | Paraphrase pressure on the vector leg (queries share only the topic headword) |
| `multilingual` | 36 | Exact contiguous CJK runs under the porter tokenizer |
| `rival` | 36 | Near-duplicate discrimination (authoritative vs draft, graded 0 neighbors) |

The pack is **synthetic-only**: it contains no real knowledge-base content. It is generator-owned — never hand-edited. Regenerate and drift-check with:

```bash
python scripts/generate_bench_fixture.py --check
```

The `--check` gate exits non-zero on any drift (unexpected files included), and regeneration is byte-identical across runs, so snapshot drift can only come from code, never the pack.

## Fixture Format

A fixture is a JSON file with a `version`, a `corpus_root` (relative roots resolve against the fixture file's directory), `relevance_key: "path"` (relevance keys are corpus-relative POSIX paths, never document ids), and a `queries` list. Every query carries a `category`, a `split` (`tuning` or `heldout`), and a `relevance` map from corpus-relative path to a graded judgment.

Grades are integers `0-3` (3 = authoritative answer, 2 = supporting, 0 = a rival that must rank below). A query with no relevant document in the top-10 scores 0 on Hit@10 and low nDCG.

```json
{
  "category": "keyword",
  "query": "kelpri protocol",
  "relevance": {
    "keyword/kw-002.md": 2,
    "keyword/kw-003.md": 3
  },
  "split": "tuning"
}
```

A query item mixing `relevant_docids` (legacy) and `relevance`, an unknown category or split, or an out-of-range grade is rejected at load time.

## Metrics

### nDCG@10 (exponential gain)

```
DCG@k(retrieved) = Σ_i (2^grade_i - 1) / log2(i + 1)     i starts at 1
nDCG@k           = DCG@k(retrieved) / DCG@k(ideal)
```

The ideal DCG is computed from the **full** judgment set for the query (grades sorted descending), not the retrieved subset — so recall failures reduce the score even when the retrieved documents are perfectly ordered.

Worked example (judgment set: one grade-3 and one grade-2 document):

```python
from sif.search.benchmark import dcg_at_k, ndcg_at_k

ideal = [3, 2]
# Ideal ranking: 7/log2(2) + 3/log2(3) = 8.8928 (the denominator)
dcg_at_k(sorted(ideal, reverse=True), 10)   # 8.892789260714373
# Retrieved [3, 0, 2]: 7/1 + 0 + 3/2 = 8.5
ndcg_at_k([3, 0, 2], ideal, 10)             # 0.95583058934618
# Retrieved [2, 3, 0]: 3/1 + 7/log2(3) = 7.4165 (right docs, worse order)
ndcg_at_k([2, 3, 0], ideal, 10)             # 0.8339912323981488
```

### Hit@10

`1.0` iff any of the top-10 retrieved grades is positive, else `0.0`. Averaged over queries it reads as "share of queries with at least one relevant result on the first page".

### Warmed p50/p95 latency

Percentiles use linear interpolation between closest ranks: for sorted samples, position `(n-1) * p/100`, interpolating between the two adjacent samples. Worked: samples `[10, 20, 30, 40]` ms give p50 = 25.0 ms (position 1.5) and p95 = 38.5 ms (position 2.85).

Latency is **warmed per-query time** (searcher call to results, embedding model preloaded). One full warm-up pass is discarded before timing; the very first warm-up call's duration is reported separately as `cold_start_ms` and never enters the percentile samples. CLI startup is excluded.

## Parameter Sweep and the Tie Rule

`sif bench --sweep` measures a fixed declared grid of 45 configurations — `rrf_k` in {20, 40, 60, 80, 100} × `bm25_weight` in {0.5, 1.0, 2.0} × `vector_weight` in {0.5, 1.0, 2.0} — on the **tuning split only**. Held-out queries are filtered out of the fixture before any search call, so the sweep can never consult them while ranking.

Ranking key: mean nDCG@10 on tuning, descending, with declared grid order as the deterministic tie-break. The noise rule is strict: a configuration is in the tie group iff

```
round(best_ndcg - config_ndcg, 6) < 0.01
```

- **Exactly 0.01 is signal, not a tie.** A nominal 0.01 difference whose raw float subtraction yields 0.009999… still counts as 0.01 (the round-to-6-decimals happens before the comparison).
- **0.0099 and below is noise** — those configurations join the tie group.

A tie group larger than one configuration declares **no single winner** (`winner_declared: false` in the JSON). Query embeddings are computed once per sweep invocation and reused across all 45 configurations.

The current `SIF_` settings run is measured first and printed as the baseline row with per-metric deltas (exactly zero for its own grid slot); a no-sweep `sif bench` run *is* the current-settings baseline.

## Held-Out Evidence and the Defaults Rule

Tuning-set results alone never change shipped defaults. The sweep's best tuning configuration (declared-order first within any tie group) is re-evaluated on the **held-out** split, and only a held-out improvement clears the bar:

```
warrants_default_change(baseline_ndcg, candidate_ndcg)
    = round(candidate_ndcg - baseline_ndcg, 6) >= 0.01
```

Inclusive at exactly 0.01 (same rounded-delta arithmetic as the tie rule); 0.0099 never warrants. The verdict is one of:

| Verdict | Meaning |
|---------|---------|
| `unchanged` | Held-out evidence exists but the delta is below 0.01 — defaults stay |
| `unchanged-no-evidence` | No held-out measurement exists — defaults stay, and the report says so explicitly |
| `change-warranted` | Held-out delta >= 0.01 — a defaults change is justified |

A `change-warranted` verdict is recorded (snapshot + this document) and names its follow-up route: update the defaults in `src/sif/config/settings.py`, update the tests pinning them, and regenerate the snapshot and generated docs. The bench itself never mutates settings.

The committed snapshot `tests/fixtures/bench/heldout_defaults.json` locks the shipped defaults to measured evidence: `tests/unit/search/test_bench_snapshot.py` recomputes the held-out metrics from the deterministic index using the `Settings`-derived configuration, asserts they match the committed values within `abs=1e-9`, and asserts the snapshot's `defaults` object equals the live `Settings` defaults **in the same test** — so changing a default without regenerating the metrics, or editing the snapshot to mask a regression, fails CI.

## Personal Bench (`sif eval --personal`)

The committed fixture pack remains the defaults gate. The personal bench is a third instrument for measuring search quality on your own indexed corpus with no manual relevance labels.

### The three query legs

| Leg | Source | Semantics |
|-----|--------|-----------|
| `title` | each sampled document's title/H1 | Exact-term known-item: the query IS the title, so this leg is exempt from the paraphrase budget |
| `body` | one later prose sentence from the document | Paraphrased known-item: rejected when token Jaccard against the target's title plus first 200 characters exceeds `0.60` |
| `replay` | normalized `query_log` history | Stability, not quality: no labels, no splits, never gates defaults; only CLI searches are logged, so it is a CLI-biased sample |

Known-item labels are binary: the target document is grade 1 and every other document grade 0, using the same legacy fixture schema as `sif bench`. NDCG@10 is therefore a rank-sensitive known-item metric, not a graded-relevance score. Empty, duplicate, and overlap rejections are counted per leg so a query set never shrinks silently.

### Deterministic sampling and the tuning/held-out split

A personal run requires at least 50 indexed documents in scope and at least 50 accepted queries; below either floor it exits non-zero with the counts and the `sif index update` remedy. Documents are ordered by `sha256(path + NUL + checksum)`, then path, then id, so the same index yields the same query set on every machine; mtime is not part of the identity. Queries split 50/50 by `sha256(normalized query)[0] < 128` (NFC + casefold + whitespace collapse first). The held-out floor is 25, so the sampler widens from the initial 50 documents toward `min(corpus, 250)` until both the accepted-query and held-out floors hold; a widened sample is a superset of the previous prefix.

### Saved runs: location, schema, privacy

Every run auto-saves one JSON file under the SIF cache directory unless `--no-save`:

```
<cache_dir>/eval/eval-<corpus-fingerprint[:12]>-<UTC timestamp>.json
```

`<cache_dir>` is the platform cache directory (for example `~/Library/Caches/sif/eval/` on macOS or `~/.cache/sif/eval/` on Linux; `SIF_CACHE_DIR` overrides it). The run is versioned (`version: 1`) and holds query text, target/retrieved paths and document ids, leg/language/length/split, grade, retrieval depth (`top_k`), corpus fingerprint and document counts, model identity, and replay paths. The document-derived text in the file is the query text itself: the title-leg query is the document title, and the body-leg query is a short normalized excerpt of the sampled document's later prose (at most 10 tokens, markup- and punctuation-stripped), stored so `--compare` can replay it. The file never contains full document bodies, snippets, or embeddings; it lives only on the local machine and is never uploaded. With a remote-capable embedding backend (`openai`/`modelscope`), document titles, body-sentence excerpts, and replay query history (when query history is enabled) are sent to that provider for embedding; the run discloses this on stderr and in the report notes, and `--bm25-only` keeps the run local. The `--json` payload carries `run_path`; the path itself is announced on stderr so stdout stays pipe-clean.

### Comparing against a saved run (`--compare`)

`sif eval --personal --compare <saved-run.json>` re-evaluates exactly the saved run's query set, in saved order, against the current engine. It performs no synthesis, no overlap filtering, and no split reassignment: the two arms answer the same queries over the same corpus by construction.

- **Corpus guard.** The current corpus fingerprint is recomputed from all in-scope document metadata and must equal the saved fingerprint. A mismatch refuses the comparison, naming both values; a silently compared different corpus would manufacture a delta.
- **Target identity.** Each saved target resolves by document id first, with an exact-path fallback only when exactly one current document has that path. Zero or multiple path matches refuse rather than guess (the same file may be indexed in two collections).
- **Id-keyed grading for both arms.** The baseline arm recomputes nDCG@10/Hit@10 from the saved `retrieved_doc_ids` against the saved `target_doc_id`; the current arm grades `evaluate_per_query` keys against the resolved current id. Repeated ids are deduped by first occurrence, so a path duplicated across collections cannot turn one arm's retrieval into a hit for the other and baseline nDCG@10 never exceeds 1.0.
- **Saved depth wins.** Both arms evaluate at the saved `top_k`; a different `-n` is reported on stderr and ignored. A saved-vs-current retrieval-mode difference warns on stderr and is recorded in the comparison JSON; a model-identity mismatch warns on stderr only. Only the corpus fingerprint refuses a comparison.
- **Auto-save.** The comparison auto-saves a new run built from the current arm (same query texts, count, and order as the compared run) unless `--no-save`.

### The paired-bootstrap noise gate

For every query the comparison computes the paired delta `round(current - baseline, 6)`. The mean delta is bootstrapped with `random.Random(0)` and exactly 10,000 resamples; the 95% interval uses the house `percentile` (linear interpolation). A winner is declared only when all four hold:

1. at least 10 paired queries (the same `SUPPRESS_BELOW` floor used for group suppression),
2. the 95% CI excludes zero,
3. `round(mean_delta, 6) >= 0.01`, and
4. the absolute mean delta is strictly above the displayed `1/N` noise floor.

Exactly 0.01 clears the tie rule when the floor is below it (N > 100); 0.0099 does not; a CI that includes zero never declares a winner. The floor is a real veto: at N=25 it is 0.04, so a 0.01 mean delta cannot win, and at N≈71 it is ~0.014. A gate below either floor is still reported with its N and `sufficient`/`winner` flags — `sufficient` is false below 10 paired queries — but can never set `warrants_default_change`.

Only the **held-out** summary gate can warrant a defaults change. Tuning and per-group gates are diagnostic and labeled so. Groups are leg × language × length-bucket combinations; groups with fewer than 10 queries are omitted and named on stderr, never rendered as a zero row.

### Replay stability

Replay compares each saved replay query's top-k path list with the current top-k for the same query: mean Jaccard@10 (order-insensitive) plus top-1 match (order-sensitive). With no saved replay snapshot, or no current results, the report says `available: false` with the reason rather than inventing a number. Replay never enters nDCG/Hit, splits, groups, or the gate.

### Comparability rules

- A fresh run is **not** comparable across an overlap-budget, sampling, or split change: the saved query set is the pairing contract, and a changed synthesizer produces a different set. Start a new baseline instead.
- Within the same corpus fingerprint, `--compare` is the only honest way to read a delta; the fingerprint refusal is deliberate.
- Auto-save always writes saved runs under the local cache directory; runs cited as evidence may additionally be committed deliberately (e.g. the tracked B0/B1 baselines under `.planning/milestones/v1.2-phases/19-search-correctness/bench/`).

## CORR-02 Per-Document Dedup

CORR-02 changed the default ranking contract of the vector and hybrid paths: `VectorSearcher` now groups duplicate chunk rows by document **before** RRF fusion, keeps the best-distance chunk, and reports how many pre-dedup rows collapsed into the result as `chunk_matches`. `SearchResult` also carries `chunk_id` and `sequence` (the display form is `path#sequence`), and `--per-chunk` on the `vsearch` and `query` subcommands of `sif search` (MCP `per_chunk` on `query`/`vec_search`) restores the ungrouped chunk rows. `sif search` and MCP `lex_search` stay document-level and expose no per-chunk flag.

This is a correctness contract change, not a tuning win: no default weight, `rrf_k`, or `top_k` moved. The change is recorded here rather than hidden, with before/after evidence below.

### B0 → B1 is the BM25 no-drift check

Both saved runs use `--bm25-only` on the same 150-document fixture corpus and scratch index (corpus fingerprint `8c006123784348d1`), with the same 100 auto-synthesized known-item queries at `top_k=10`. The dedup change lives in the vector leg, which `--bm25-only` never queries (it is constructed at pipeline init but never searched), so a zero delta here is the **expected** outcome and proves the CLI/MCP surface work introduced no ranking drift; it is not evidence that dedup changed ranking. B1 (`bench/b1.json`) is the post-dedup, pre-title saved run that the title work is measured against.

`--compare bench/b0.json`: overall n=100, nDCG@10 `0.948330165500004 → 0.948330165500004` (delta `0.0`, 95% CI `[0.0, 0.0]`), Hit@10 `1.0 → 1.0`, 100 unchanged, 0 helped, 0 hurt. The tuning split (n=51) and held-out split (n=49) are likewise unchanged at `0.9493432995098079` and `0.9472756790816368`. The two groups that clear the N ≥ 10 floor are unchanged: title/en/medium (n=39) `1.0 → 1.0` and body/en/long (n=46) `0.8876742728260958 → 0.8876742728260958`, both deltas `0.0` with CI `[0.0, 0.0]`. Three groups stay below the floor, so they are suppressed from the table and named on stderr rather than rendered as zero rows: title/en/short, title/mixed/long, body/mixed/long. `--compare bench/b1.json` (self-comparison) reports the same n=100 and mean delta `0.0`, confirming B1 is a stable saved baseline. The B0/B1 saved-run reports are committed under `.planning/milestones/v1.2-phases/19-search-correctness/bench/` (`b0.json`, `b1.json`); the scratch database and remaining raw reports stay untracked.

### Where the dedup effect is recorded

The committed held-out snapshot (`tests/fixtures/bench/heldout_defaults.json`) was regenerated for CORR-02 and records the before and after numbers in its `rationale`. On this deterministic fixture corpus every document has exactly one chunk, so there are no duplicate chunk rows to collapse and the numbers are identical:

- defaults (`rrf_k=60`, `bm25_weight=1.0`, `vector_weight=1.0`), held-out: nDCG@10 `0.8120158986791898 → 0.8120158986791898`, Hit@10 `0.85 → 0.85`; per-category nDCG@10/Hit@10 (the snapshot's actual dimension): keyword `0.9734983536077081/1.0 → same`, synonym `0.2745652411090509/0.4 → same`, multilingual `1.0/1.0 → same`, rival `1.0/1.0 → same`.
- sweep candidate (`rrf_k=20`, `bm25_weight=1.0`, `vector_weight=0.5`): held-out nDCG@10 `0.8186413102772627 → 0.8186413102772627`, Hit@10 `0.85 → 0.85`; the verdict stays `unchanged` with held-out delta `0.00662541159807295`.

The regenerated SC1 hybrid golden (`tests/unit/search/test_hybrid.py::TestHybridSC1PipelineGolden`) records the other half of the evidence: its `rrf_score` values are byte-identical (d3 `0.03252247488101534`; d1 `0.031754032258064516`) and the ranking and vector scores did not move, proving the RRF/fusion math is unchanged, while its `bm25_score` values moved under CORR-04's title-aware BM25 (d3 `0.9999989753435158 → 0.9999986250018905`; d1 `0.9999990673325406 → 0.9999986865688892`; the plan 19-12 score-direction fix moved them once more, to d3 `1.3749981093775994e-06` and d1 `1.313431110717347e-06`, see the score-direction note under CORR-04); the result contract gained `chunk_id`/`sequence`/`chunk_matches`. The behavioral dedup evidence is the chunky-document regression in `tests/integration/test_search_correctness.py`: a six-chunk document can no longer starve a `limit=10` default page below ten distinct documents, and its six chunk rows are individually addressable under `--per-chunk`.

## CORR-04 Title-Aware Ranking

CORR-04 made titles a first-class lexical signal. `documents_fts` gained a `title` column, the three document triggers carry `(rowid, content, title)`, and a detect-and-rebuild migration upgrades any pre-title index in place: `SchemaManager._fts_column_names()` parses the stored DDL, the vocab shadow is dropped before the FTS table, the two-column table is recreated, one FTS5 `'rebuild'` populates it, and only then are the vocab and triggers recreated. A fresh database gets the two-column DDL directly. BM25 binds `bm25(documents_fts, content_weight, title_weight)` with both weights as parameters; at 1.0/1.0 the weighted expression reproduces the old `rank` column exactly.

The one-time schema initialization now also runs at `SearchBackend` construction, using the backend's own settings dimension, so an MCP-only host (no CLI command, no watch) migrates the title column and the new `idx_documents_mtime` index on startup. `Database.init_schema(embedding_dim=...)` is the override the backend uses; a dimension mismatch still raises the existing clear `RuntimeError` instead of rebuilding at the wrong width.

The weight itself stays an internal constant (D-11): there is no `SIF_TITLE_WEIGHT` setting and no CLI flag. `SearchOptions.title_weight` exists only as the measurement override.

### D-12 title-weight sweep against B1

The 2–4× band was graded against B1's exact saved query set (100 known-item queries, `top_k=10`, `--bm25-only`, corpus fingerprint `8c006123784348d1`) through the real `compare_saved_run` path. The scratch index was first opened through `Database(...).init_schema()` — the same migration the MCP host now runs — and a pre-sweep guard aborts unless the stored `documents_fts` SQL has a `title` column; a one-column table silently ignores the extra `bm25()` weight and would record a false rejection at 1.0.

The D-12 gate reads each leg's held-out split: the title/known-item leg must be a winner under the Phase 18 noise gate, and the body held-out leg's rounded mean delta must not fall below −0.01.

| Title weight | Title held-out N | Title baseline → current nDCG@10 | Title mean delta | Title winner | Body held-out N | Body baseline → current nDCG@10 | Body mean delta | Body regression |
|---|---|---|---|---|---|---|---|---|
| 2.0 | 23 | 1.0 → 1.0 | 0.0 | no | 26 | 0.900634933653854 → 0.900634933653854 | 0.0 | no |
| 3.0 | 23 | 1.0 → 1.0 | 0.0 | no | 26 | 0.900634933653854 → 0.900634933653854 | 0.0 | no |
| 4.0 | 23 | 1.0 → 1.0 | 0.0 | no | 26 | 0.900634933653854 → 0.900634933653854 | 0.0 | no |

Every candidate produced 0 helped / 0 hurt and all queries unchanged, with 95% CI `[0.0, 0.0]` on both legs. The weighted scores do shift (for example a title query's top score moves `0.105703 → 0.0957` at weight 4.0), but no held-out rank moved: the title leg's baseline was already the bare `rank` ceiling of 1.0, and weighting titles cannot improve a perfect ranking. (Score-direction note, 2026-11-26: the two scores of this example were recorded with the earlier reciprocal BM25 display map, under which a stronger match shows a lower number; plan 19-12 replaced it with the magnitude over one plus the magnitude, which rises with relevance. Each recorded value therefore reads as one minus that value today, so the example corresponds to about `0.894297` and then `0.9043`, and the weight-1.0 value was re-measured at `0.894297`. The evidence is in `.planning/milestones/v1.2-phases/19-search-correctness/bench/g19-2-min-score.json`; the measurements, deltas and verdict are unchanged, because ranks never depended on the display map.) D-12 therefore **rejected the band with numbers** rather than claiming a win inside noise, and `_TITLE_WEIGHT` stays pinned at 1.0. `bench/d12-verdict.json` records every candidate's `GateResult` fields plus the accept/reject decision.

`--compare` now reports the per-leg and per-leg×split gates directly (`legs`, `leg_splits` in JSON; per-leg and compact leg × split tables in the text output); `warrants_default_change` remains only the held-out summary gate.

### Goldens at the pinned weight

Because the pinned value is 1.0, the committed held-out snapshot and the SC1 hybrid golden are unchanged from the title-column values recorded for Plan 08; their rationale/docstring now records the D-12 rejection. A future weight change must regenerate them (and record a new verdict), not just edit the constant.

### CJK scope and duplication caveat

The title-FTS claim is scoped to tokenized EN-style titles: FTS5's porter tokenizer treats contiguous CJK runs as single tokens, so no Chinese lexical title win is claimed or tested here; the ZH story remains the vector leg (research Pitfall 17). All 150 documents in the fixture corpus have an H1 identical to their title, so title text is indexed in both the content and title columns; that duplication (research Pitfall 16) is recorded rather than silently stripped, and Phase 24 QUAL-03 owns the title-breadcrumb experiment.

## Embedder Substitution Evidence

The shipped default embedder is held to the same evidence bar as the ranking defaults: a candidate model ships only when a two-arm comparison on the operator's own EN+ZH corpus clears the Phase 18 paired-bootstrap gate. The instrument is `scripts/harrier_eval.py`, which builds each arm in its own file-backed scratch database from an identical corpus snapshot, verifies each arm's stored embedder identity, and gates corpus adequacy before spending the embed budget. Only aggregate evidence is committed; arm databases and saved runs stay local.

### Harrier gated evaluation (Phase 23)

**Decision: `keep-qwen3` — the shipped default did not move.** The candidate `microsoft/harrier-oss-v1-0.6b` was compared against the `Qwen/Qwen3-Embedding-0.6B` baseline on a curated bilingual (EN+ZH) personal corpus. The committed aggregate artifact is `.planning/milestones/v1.2-phases/23-harrier-gated-evaluation/bench/harrier-verdict.json`; it contains no query text, saved-run records, or absolute paths, and the corpus is recorded as basename-only scope labels.

**Corpus and adequacy.** Corpus fingerprint `b5d50ce0c696ab3d`; 498 in-scope documents, 50 sampled for query synthesis. The seven scope roots (basenames) are 项目申请, 实验室项目, 课程教学, 评审, 学生论文, PPT, and Book. Adequacy was checked before any embedding: `adequate: true` with held-out counts `en = 42`, `zh = 11`, and `mixed = 3`. Both required languages cleared the per-language N >= 10 floor; an inadequate result would have written `insufficient-evidence` and exited 3 without spending the embed budget.

**The 101-query implication.** `min_heldout_for_epsilon_win = 101`: under the strict `1/N` noise floor, a held-out mean delta of exactly 0.01 is strictly above the floor only once at least 101 queries are paired. This run paired 56 held-out queries, so even a nominal +0.01 could not clear the floor at this sample size; the artifact pins the value so any rerun is read against the same bar.

**Arm identities.** Both identities are `source: verified`, normalized, last-token pooling, 1024-dimensional, and have different fingerprints, so the arms cannot share an embedding cache bucket.

| Arm | Model | Type | Query prompt | Document prompt | Revision / HF sha | Identity fingerprint |
|-----|-------|------|--------------|-----------------|-------------------|----------------------|
| Qwen3 baseline | `Qwen/Qwen3-Embedding-0.6B` | `modelscope` | none | none | not recorded | `d72e733a8fdee36b090fe88582cc836dffadccb13bfd40d0d9351637c92eb9c8` |
| Harrier candidate | `microsoft/harrier-oss-v1-0.6b` | `sentence_transformers` | `web_search_query` | none | `f9b9dc8d367d443f2479d27aa5d8d2850c0774ee` | `dbfc87b7dbee517b9702f3465fee13af348d76ce88d7d3fecb378b9616d47613` |

The comparison is paired by the query-set fingerprint `b71a4be84d2a8724` over the identical corpus fingerprint; the Qwen3 arm's pre-flip saved run is retained locally in the scratch cache (uncommitted) for plan 23-06's explicit-Qwen3 zero-delta proof.

**Gates.** All gates use the house paired bootstrap (`random.Random(0)`, 10,000 resamples) on mean nDCG@10 deltas at `top_k = 10`. Only the held-out summary gate can warrant a default change; tuning and group gates are diagnostic. The all-query `overall` leaf (n=99, delta +0.012168, 95% CI [-0.017173, +0.041248], 1/N floor 0.010101, `winner: false`) is diagnostic for the same reason.

| Held-out gate | N | nDCG@10 baseline → current | Mean delta | 95% CI | 1/N floor | Winner |
|---------------|---|----------------------------|------------|--------|-----------|--------|
| overall | 56 | 0.802843 → 0.812274 | +0.009430 | [-0.029587, +0.048389] | 0.017857 | no |
| `en` | 42 | 0.769298 → 0.783146 | +0.013848 | [-0.037717, +0.066995] | 0.023810 | no |
| `zh` | 11 | 0.877156 → 0.872290 | -0.004865 | [-0.014596, 0.000000] | 0.090909 | no |
| `mixed` (diagnostic) | 3 | 1.000000 → 1.000000 | 0.000000 | [0.000000, 0.000000] | 0.333333 | no (below N >= 10) |

The overall held-out split helped 8, hurt 6, and left 42 unchanged; `en` helped 8 / hurt 5 / unchanged 29, and `zh` helped 0 / hurt 1 / unchanged 10.

| Held-out leg | N | nDCG@10 baseline → current | Mean delta | 95% CI | 1/N floor | Winner |
|--------------|---|----------------------------|------------|--------|-----------|--------|
| `title` | 26 | 0.844285 → 0.866380 | +0.022095 | [-0.010072, +0.065790] | 0.038462 | no |
| `body` | 30 | 0.766928 → 0.765382 | -0.001545 | [-0.067319, +0.061951] | 0.033333 | no |

These are the held-out split gates (`gates.leg_splits[*].heldout`), so the Ns agree with the leg × language rows below; the all-split `gates.legs` values are diagnostic and never fund the verdict.

| Held-out leg × language | N | nDCG@10 baseline → current | Mean delta | 95% CI | 1/N floor | Winner |
|-------------------------|---|----------------------------|------------|--------|-----------|--------|
| `title` / `en` | 20 | 0.816024 → 0.844747 | +0.028724 | [-0.013093, +0.085527] | 0.050000 | no |
| `title` / `zh` | 5 | 0.926186 → 0.926186 | 0.000000 | [0.000000, 0.000000] | 0.200000 | no (below floor) |
| `title` / `mixed` | 1 | 1.000000 → 1.000000 | 0.000000 | [0.000000, 0.000000] | 1.000000 | no (below floor) |
| `body` / `en` | 22 | 0.726820 → 0.727146 | +0.000325 | [-0.088015, +0.085840] | 0.045455 | no |
| `body` / `zh` | 6 | 0.836297 → 0.827377 | -0.008920 | [-0.026760, 0.000000] | 0.166667 | no (below floor) |
| `body` / `mixed` | 2 | 1.000000 → 1.000000 | 0.000000 | [0.000000, 0.000000] | 0.500000 | no (below floor) |

Nine leg × language × length groups fell below the 10-pair reporting floor and are named here rather than rendered as zero rows: `title/en/short`, `title/en/medium`, `title/zh/medium`, `title/zh/long`, `title/mixed/medium`, `body/en/medium`, `body/zh/medium`, `body/zh/long`, and `body/mixed/long`. The `mixed` language itself (3 held-out queries) is likewise diagnostic only.

**Costs and provenance.** Both arms indexed the same 498 documents and 21,798 chunks from the frozen snapshot, and each embedded all 498 documents in its own scratch database.

| Arm | Documents | Chunks | Documents embedded | Embed wall | Cache hits | Cache rows before → after |
|-----|-----------|--------|--------------------|------------|------------|----------------------------|
| `qwen3` | 498 | 21,798 | 498 | 1328.186 s | 1453 | 997 → 21,342 |
| `harrier` | 498 | 21,798 | 498 | 1369.016 s | 1452 | 0 → 20,346 |

Environment: macOS-26.6.2-arm64, Python 3.13.9, torch 2.7.1, transformers 4.57.6, sentence-transformers 5.4.1, modelscope 1.36.0, device `mps:0`; git head `b7ddc02` with a dirty working tree at run time. Wall times are local wall-clock observations, not a performance benchmark. `replay.available: false` because the scratch arms have no `query_log` history; replay never enters the verdict, and the comparison is paired by the saved query set and corpus fingerprint alone.

**Why the default stays.** The overall held-out gate was `sufficient: true` but `winner: false`: its mean delta +0.009430 is below the 0.01 epsilon and below the 1/N noise floor 0.017857, and its 95% CI includes zero. The per-language deltas were `en` +0.013848 and `zh` -0.004865. Both clear the inclusive -0.01 language floor, so neither is a language veto, but neither funds a switch: `en`'s interval includes zero and sits below its own 0.023810 floor, while `zh` is negative (0 helped / 1 hurt / 10 unchanged). Because `adopt-harrier` requires an overall held-out winner plus every language floor, the decision is `keep-qwen3`. The artifact records the literal rejection reasons: overall held-out winner is false, the 95% CI includes zero, the mean delta is below 0.01, and the mean delta is not strictly above the 1/N noise floor. No default embedder setting changed; the shipped default remains Qwen3-Embedding-0.6B.

## Rerank States

Reranking is **explicit opt-in and defaults off**: pass `--rerank` or set `SIF_RERANK_ENABLED=1`. The off path never constructs a reranker model (zero-cost by construction).

When enabled:

- The pipeline over-fetches to `max(limit + offset, candidate_limit)` candidates before fusion, so the reranker sees a deeper pool than the page it returns.
- `candidate_limit` resolves through one shared clamp **5-50** (default 20; `SIF_RERANK_CANDIDATE_LIMIT`, or `-C` as in `sif search query -C 30`).
- A **normalized-score relative threshold** keeps candidates scoring at least `top_score * alpha` (`SIF_RERANK_RELATIVE_THRESHOLD`, default 0.5, `0 < alpha <= 1`), applied on descending-sorted raw scores before truncation — relative rather than absolute, so it needs no per-model score-distribution tuning.

`sif bench --rerank` measures the off and on states as two separate states (metrics + latency each) so the quality/latency trade-off is visible; a missing backend or model-load failure degrades to the off state with a warning.

## Chunk-Size/Overlap Sweep (QUAL-02)

Real six-arm sweep, 2026-11-17, on the authorized `books-markdown-papers-2026-11` corpus (610 Markdown documents: 2 English books plus 608 Chinese/English papers; 422 zh-dominant, 163 en-dominant, 23 mixed), corpus fingerprint `9ccbf4eea9263ed4`. Embedder: `modelscope:Qwen/Qwen3-Embedding-0.6B`, 1024 dimensions, `max_tokens=512`, batch 32; only chunk size/overlap varies. Adequacy: 200 documents sampled, 397 accepted queries (203 tuning, held-out **N=194**; language totals across all accepted queries: en=137, zh=244, mixed=16), above the `min_heldout_for_epsilon_win = 101` floor, so the 0.01 mean-delta gate is admissible; the 1/N noise floor is ≈0.00515. Selection rule: tuning-select-then-heldout-confirm; only the held-out confirmation can authorize a default change.

| Arm | Size/Overlap | Documents | Chunks | Vectors | Embed seconds | Cache hits | Tuning Δ | Held-out Δ | Held-out winner |
|-----|--------------|-----------|--------|---------|---------------|------------|----------|------------|-----------------|
| baseline-512-128 | 512/128 | 610 | 21,886 | 21,886 | 1,776.1 | 7,565 | — | — | — |
| overlap-64 | 512/64 | 610 | 20,980 | 20,980 | 707.1 | 13,506 | -0.003333 | -0.001350 | false |
| overlap-0 | 512/0 | 610 | 20,275 | 20,275 | 571.1 | 13,517 | **+0.000737** | -0.008605 | false |
| near-default-448-112 | 448/112 | 610 | 23,450 | 23,450 | 1,002.4 | 10,377 | -0.002688 | -0.002172 | false |
| smaller-384-96 | 384/96 | 610 | 25,611 | 25,611 | 1,244.6 | 10,003 | -0.002160 | -0.003904 | false |
| smallest-256-64 | 256/64 | 610 | 33,160 | 33,160 | 2,040.0 | 8,918 | -0.004722 | -0.003718 | false |

**Decision: `keep-default`.** The tuning split selected `overlap-0` with a +0.000737 mean delta, but its held-out confirmation was **-0.008605** (95% CI [-0.021559, +0.003094], helped 2 / hurt 9 / unchanged 183, N=194): no strict held-out winner, so `DEFAULT_CHUNK_SIZE=512` and `DEFAULT_CHUNK_OVERLAP=128` stay unchanged. Every non-baseline arm's held-out mean delta was negative or flat. No `chunking.contract` marker is written and no `sif index embed --force` migration is required.

The measurement is hardware- and version-dependent manual evidence (macOS arm64 Apple Silicon, 2026-11-17), never a CI gate. Artifact: `.planning/milestones/v1.2-phases/24-tuning-models-ux-install-docs/bench/chunk-sweep.json`. Limitation: the N=194 held-out sample clears the 101 floor; a larger or different corpus could still change the verdict.

## Title-Breadcrumb Experiment (QUAL-03)

Real single-arm ablation, 2026-11-17, on the same `books-markdown-papers-2026-11` corpus and Qwen3 identity, chunk 512/128, `embed_breadcrumb=True` for the arm. The baseline is the sweep's fresh 512/128 saved run (same corpus fingerprint and model identity). Held-out **N=194**.

| Gate | n | Mean Δ | 95% CI | Helped / hurt / unchanged | Sufficient | Winner |
|------|---|--------|--------|---------------------------|------------|--------|
| overall held-out | 194 | +0.014104 | [-0.005664, +0.035548] | 11 / 7 / 176 | true | **false** |
| title leg | 198 | +0.048521 | [+0.022742, +0.075609] | 21 / 5 / 172 | true | true |
| body leg | 199 | +0.006243 | [-0.007615, +0.021192] | 9 / 5 / 185 | true | false |

Replay stability: **unavailable** (`available=false`, no saved replay snapshot), so no replay gate is claimed. Duplicate-signal metrics over 21,886 chunks / 610 documents: `title_share=1.0`, `in_content_share=0.622955`, `subchunk_share=0.387919`, `title_equals_heading_share=0.026364`.

**Decision: `keep-breadcrumb-off`.** The overall held-out gate did not win (its CI includes zero), and the title leg's win is duplicate signal: the title is already indexed by the Phase 19 title FTS, the body leg did not win, and 62.3% of chunks already contain their current section-heading text in their content. The body-leg veto rejects a title-only gain even when the overall gate wins. `embed_breadcrumb` stays `False`; no `chunking.contract` marker is written and no re-embed is required.

The measurement is hardware- and version-dependent manual evidence, never a CI gate. Artifact: `.planning/milestones/v1.2-phases/24-tuning-models-ux-install-docs/bench/breadcrumb-verdict.json`. Limitation: held-out N=194 ≥ 101 and 1/N ≈ 0.00515; the corpus is 2 English books plus 608 Chinese/English papers, and a different corpus could change the rejection.

## Anchor Four-Arm Evidence Gate (Phase 27)

**Decision: keep-default - no default changed.** Evidence status: `sufficient`. The artifact's rejection reasons, verbatim: `personal_tuning_screen_failed`, `heldout_ci_includes_zero`, `heldout_mean_delta_below_epsilon`, `heldout_not_strictly_above_noise_floor`.

This section reports the Phase 27 four-arm evaluation of the anchor arm described in [Search Algorithms](search-algorithms.md#anchor-expansion-experimental-opt-in). The runbook injects four arms through the existing search entry point — `lex` (BM25 leg, no vector, no anchors), `anchor` (BM25 leg with zero-model rule anchors), `hybrid` (the shipped default: BM25 + vector fused by RRF), and `hybrid+anchor` (the default with anchors injected into the BM25 leg) — plus a fifth `vec:`+anchor diagnostic arm, and grades all of them on the same query set. Every number below comes from `.planning/milestones/v1.3-phases/27-evidence-gate-verdict/bench/anchor-verdict.json`; that file is authoritative and the CSV and report beside it are generated from it.

### Verdict track

The personal-corpus track, at held-out N ≥ 101, is the only track admissible for the adopt decision; the committed fixture track is a reproducible comparison and never decides the verdict. The artifact records `min_heldout_for_epsilon_win = 101`: under the strict `1/N` noise floor, a held-out mean delta of exactly 0.01 is strictly above the floor only once at least 101 queries are paired. The committed track's held-out main-pair delta is positive (+0.041700), so the committed comparison does not contradict the personal track; the verdict is read from the personal track, whose held-out main-pair delta is -0.003665 at N=105: `keep-default`, evidence status `sufficient`.

### Four arms

Mean scores over the committed fixture. `Recall@10` counts only judgments with grade greater than 0 in its denominator, so a grade-0 rival never inflates it.

| Split | Arm | Mean nDCG@10 | Mean Recall@10 | Mean Hit@10 |
|-------|-----|--------------|----------------|-------------|
| tuning | `lex` | 0.750000 | 0.750000 | 0.750000 |
| tuning | `anchor` | 0.877246 | 0.916667 | 0.916667 |
| tuning | `hybrid` | 0.865513 | 0.930556 | 0.944444 |
| tuning | `hybrid+anchor` | 0.912221 | 0.972222 | 0.972222 |
| tuning | `vec+anchor` (diagnostic) | 0.769967 | 0.819444 | 0.944444 |
| held-out | `lex` | 0.750000 | 0.750000 | 0.750000 |
| held-out | `anchor` | 0.791700 | 0.800000 | 0.800000 |
| held-out | `hybrid` | 0.812016 | 0.825000 | 0.850000 |
| held-out | `hybrid+anchor` | 0.848562 | 0.875000 | 0.900000 |
| held-out | `vec+anchor` (diagnostic) | 0.664290 | 0.725000 | 0.850000 |

### Gate results

A held-out gate declares a winner only when all three conditions hold at once: the rounded mean delta reaches the 0.01 tie rule, the 95% bootstrap interval excludes zero, and the absolute mean delta is strictly above the `1/N` noise floor. At held-out N=20 the floor is 0.05, which is five times the 0.01 epsilon, so no 0.01 win is reachable from the committed fixture by construction.

| Pair | Split | N | Baseline → current | Mean delta | 95% CI | 1/N floor | helped / hurt / unchanged | Sufficient | Winner |
|------|-------|---|--------------------|------------|--------|-----------|---------------------------|------------|--------|
| `anchor` vs `lex` (main) | tuning | 36 | 0.750000 → 0.877246 | +0.127246 | [0.045994, +0.231325] | 0.027778 | 6 / 0 / 30 | true | true |
| `anchor` vs `lex` (main) | held-out | 20 | 0.750000 → 0.791700 | +0.041700 | [0.000000, +0.125099] | 0.050000 | 1 / 0 / 19 | true | false |
| `hybrid+anchor` vs `hybrid` (secondary, diagnostic) | tuning | 36 | 0.865513 → 0.912221 | +0.046708 | [-0.018668, +0.120695] | 0.027778 | 4 / 2 / 30 | true | false |
| `hybrid+anchor` vs `hybrid` (secondary, diagnostic) | held-out | 20 | 0.812016 → 0.848562 | +0.036546 | [0.000000, +0.109639] | 0.050000 | 1 / 0 / 19 | true | false |

The main pair's held-out improvement is real but below the floor: +0.041700 at N=20 cannot clear 0.05, and its interval includes zero.

### Diagnostic arm and gain gap

The `vec:`+anchor arm injects the same anchor terms into the vector leg, where they are inert (anchors only widen the BM25 `MATCH`), so it equals a pure `vec:` arm query for query. It never enters the decision. Its gain gap against `hybrid+anchor` was:

| Gain gap (`hybrid+anchor` − `vec+anchor`) | Split | Absolute | Relative | Paired gate mean delta |
|-------------------------------------------|-------|----------|----------|------------------------|
| nDCG@10 | tuning | 0.142254 | 0.184753 | 0.142254 |
| nDCG@10 | held-out | 0.184272 | 0.277397 | 0.184272 |

The absolute gap is the difference of the two arm means; the paired gate is a distinct value computed over per-query deltas. Both are reported, and neither funds a verdict.

### Per-leg and per-language

On the committed track the per-leg grouping is the fixture `category`; every category has held-out N=5, below the 10-pair reporting floor, so all four are `insufficient`:

| Category | N | Mean delta | 1/N floor | Sufficient | Winner |
|----------|---|------------|-----------|------------|--------|
| keyword | 5 | 0.000000 | 0.200000 | false | false |
| synonym | 5 | 0.166798 | 0.200000 | false | false |
| multilingual | 5 | 0.000000 | 0.200000 | false | false |
| rival | 5 | 0.000000 | 0.200000 | false | false |

Per-language is `insufficient` on the committed track: the frozen fixture has no `language` field, and no field was added to it. Language evidence exists only on the personal track, below.

### Costs and latency

Every arm carries `generator_calls = 0`, `cache_hits = 0`, and no cache-hit rate: the zero-model rules backend is a pure function of the query and never touches the LLM cache. No hit rate is invented for a cache that is never consulted. Latency is a local observation — hardware-dependent and not reproducible, never asserted — recorded in the artifact and excluded from its content digest. The optional LLM generator arm is a diagnostic only: it is `not_run` (no local GGUF), `enters_decision: false`, and it never entered the adopt decision.

### Tuning adequacy and ranking

Tuning only screens; held-out decides. The adequacy preflight re-measured the injection direction on the 36 tuning queries: mean delta +0.127246 (95% CI [0.045994, +0.231325], helped 6 / hurt 0 / unchanged 30), `passed: true`, `heldout_read: false`. Phase 25's reference is +0.130203, measured with per-anchor BM25 probes fused by RRF; the shipped route uses a single-leg OR-alternative FTS `MATCH`. The two deltas come from different mechanisms, their difference is not a regression, and equality is never asserted.

Tuning ranking over all four arms:

| Rank | Arm | Mean nDCG@10 | Gap to best | Tie group |
|------|-----|--------------|-------------|-----------|
| 1 | `hybrid+anchor` | 0.912221 | 0.000000 | yes |
| 2 | `anchor` | 0.877246 | 0.034975 | no |
| 3 | `hybrid` | 0.865513 | 0.046708 | no |
| 4 | `lex` | 0.750000 | 0.162221 | no |

`hybrid+anchor` ranks first overall, but it is ANC-04's diagnostic arm and is not promotable; the only promotable candidate is `anchor`, which ranks first among promotable arms (second overall) and leads `lex` by more than the epsilon. The screen passed on tuning and the decision still came from held-out.

### Default proof

The shipped default arm is unchanged. On held-out it reproduces the committed snapshot exactly:

| Metric | Hybrid arm (held-out) | Snapshot | Absolute diff |
|--------|-----------------------|----------|---------------|
| nDCG@10 | 0.812016 | 0.812016 | 0.000000 |
| Hit@10 | 0.850000 | 0.850000 | 0.000000 |

The snapshot is `tests/fixtures/bench/heldout_defaults.json`, compared at tolerance `1e-9`. `bench/b0.json` is a BM25-only saved run, not the default baseline, and is not used for this comparison. At the contract layer the freeze holds: the 9 MCP frozen paths are zero-diff from `v1.2.5`, the MCP contract tests report `13 passed`, and `pyproject.toml` and `uv.lock` differ from `v1.2.5` only by the owner-approved Python 3.10 removal (`8babd7a1`). The zero-change proof is measured at this phase's own commit boundary: `git diff --exit-code 8babd7a1..51529ce6^ -- pyproject.toml uv.lock src` is empty, where `51529ce6` is the v1.3.0 release version bump (it touches only release metadata and `src/sif/_version.py`). Every later `src/` change belongs to the owner-approved 1.3.1-1.3.4 releases and quick tasks, and none of them is a Phase 27 commit, so the statement stays true and verifiable at any `HEAD`. The audit record for this scoping is T-27-17 in `.planning/milestones/v1.3-phases/27-evidence-gate-verdict/27-SECURITY.md`.

### Personal-corpus track

The verdict track ran on an operator-approved corpus:

- Corpus label `ScholarCopilot-Dev` (5341 documents), fingerprint `3a54adb528b4d8bc`; model `Qwen/Qwen3-Embedding-0.6B` (`modelscope`), retrieval `hybrid`, `top_k=10`, held-out N=105 (clears the 101 floor).
- Aggregate means, gates, fingerprints, and corpus basenames only: the artifact records no query text, document paths, or document ids.
- Regenerated on 2026-12-04 with instrument `8bf3874120`: the corpus content changed since the 2026-12-01 run (fingerprint `ac774aa32bb394d2` → `3a54adb528b4d8bc`, still 5341 documents), so the numbers below differ from the earlier record while the verdict does not.

| Pair | Split | N | Baseline → current | Mean delta | 95% CI | 1/N floor | helped / hurt / unchanged | Sufficient | Winner |
|------|-------|---|--------------------|------------|--------|-----------|---------------------------|------------|--------|
| `anchor` vs `lex` (main) | tuning | 93 | 0.747208 → 0.742577 | -0.004631 | [-0.013893, 0.000000] | 0.010753 | 0 / 1 / 92 | true | false |
| `anchor` vs `lex` (main) | held-out | 105 | 0.747932 → 0.744267 | -0.003665 | [-0.010334, 0.000000] | 0.009524 | 0 / 2 / 103 | true | false |
| `hybrid+anchor` vs `hybrid` (secondary, diagnostic) | tuning | 93 | 0.802876 → 0.802876 | 0.000000 | [0.000000, 0.000000] | 0.010753 | 0 / 0 / 93 | true | false |
| `hybrid+anchor` vs `hybrid` (secondary, diagnostic) | held-out | 105 | 0.805955 → 0.802440 | -0.003515 | [-0.010545, 0.000000] | 0.009524 | 0 / 1 / 104 | true | false |

The tuning screen failed (negative delta, helped 0 / hurt 1), and the held-out main pair fell by -0.003665 with a 95% CI of [-0.010334, 0.000000], so the gate's three held-out conditions — the CI excludes zero, the 0.01 epsilon and the 1/N floor — all fail. The ranking on the personal track is `hybrid` first, `hybrid+anchor` second, `lex` third, `anchor` fourth; `anchor` is again first among promotable arms but its tuning screen did not pass.

| Personal held-out group | N | Mean delta | 1/N floor | Sufficient | Winner |
|-------------------------|---|------------|-----------|------------|--------|
| leg `title` | 58 | -0.006634 | 0.017241 | true | false |
| leg `body` | 47 | 0.000000 | 0.021277 | true | false |
| language `en` | 105 | -0.003665 | 0.009524 | true | false |
| `title` / `en` | 58 | -0.006634 | 0.017241 | true | false |
| `body` / `en` | 47 | 0.000000 | 0.021277 | true | false |

Two groups fell below the 10-pair floor and are named rather than rendered as zero rows: `leg=body/language=en/length=medium` and `leg=title/language=en/length=long`. The personal costs are `generator_calls = 0` and `cache_hits = 0` for every arm, as on the committed track.

### Limitation

The committed bench fixture has 20 held-out queries, below the 101 needed for a 0.01 mean-delta win, so only keep-default or insufficient-evidence is reachable from this track. Threshold boundary: N=20 at mean delta 0.02, N=100 at 0.01 and N=9 at 0.1 do not win; N=101 at 0.01 does. `min_heldout_for_epsilon_win = 101`. The verdict track is the personal corpus track, which ran at held-out N=105.

### Declarations

The paper's numbers are not transferable to personal Markdown notes; they come from a code-search benchmark (+0.11 to +0.19 nDCG@10, 1.5 s/query, 158 queries) and SIF measures on the machine at hand. They are never a promise about SIF on your own notes.

The LFM3 GGUF is not bundled in the wheel or sdist and is never downloaded automatically; users fetch it themselves. `LFM Open License v1.0` Section 5 requires a separate commercial license for a Legal Entity with annual revenue of at least USD 10 million, and redistribution carries the obligation to include the license and NOTICE.

### Artifacts and reproduction

- `bench/anchor-verdict.json` — authoritative evidence; `content_sha256` starts `e23c048e6863` (instrument `8bf3874120`).
- `bench/four-arm-delta.csv` — paired delta rows, same source as the JSON.
- `27-VERDICT.md` — the generated report.

```bash
# Committed track: tuning adequacy first, then the four-arm run.
.venv/bin/python scripts/four_arm_eval.py --track committed --preflight-only --json
.venv/bin/python scripts/four_arm_eval.py --track committed --out-dir .planning/tmp/phase27-repro

# Personal track on an approved corpus (substitute the interpreter and corpus root).
{interpreter} scripts/four_arm_eval.py --track personal --run-stages --corpus {root}
```

Exit code 3 means the evidence is insufficient (the committed fixture alone, or a personal run below the held-out floor); it is the expected outcome for the committed track and is not an error. Artifacts above live under `.planning/milestones/v1.3-phases/27-evidence-gate-verdict/`. Without `--out-dir`, this command targets the committed evidence and is refused with exit 2 unless `--force` is passed; the fresh `--out-dir` above keeps the rerun away from it.

## Commands and Reproduction

The full recipe against your own corpus:

```bash
# 1. Register the corpus and build the index (BM25/FTS)
sif collection add /path/to/my-corpus -n my-corpus
sif index update

# 2. Embed for the vector leg
sif index embed

# 3. Run the bench (no sweep: current SIF_ settings as the configuration)
sif bench tests/fixtures/bench/queries.json --json

# 4. Sweep the grid on the tuning split (rerank states optional)
sif bench tests/fixtures/bench/queries.json --sweep --json
sif bench tests/fixtures/bench/queries.json --sweep --rerank --json

# 5. Personal bench on your own index (auto-saves under <cache_dir>/eval/)
sif eval --personal
sif eval --personal --json

# 6. Compare a later run against a saved baseline (both arms at its top_k)
sif eval --personal --compare <cache_dir>/eval/eval-<fingerprint>-<timestamp>.json

# 7. Four-arm anchor evidence (Phase 27 runbook; see Anchor Four-Arm Evidence Gate above)
.venv/bin/python scripts/four_arm_eval.py --track committed --preflight-only --json
.venv/bin/python scripts/four_arm_eval.py --track committed --out-dir .planning/tmp/phase27-repro
```

Use `--no-save` on a diagnostic run that should not become a comparison substrate, and `--bm25-only` when the embed extra is unavailable (the default hybrid path fails loudly with an install remedy). Hybrid is the default and also requires the scoped index to contain embeddings: if it has none, the run fails with the `sif index embed` remedy instead of silently reporting BM25 results as `hybrid`. Pass `--bm25-only` to measure the BM25 path explicitly.

Rerank latency probe on live search:

```bash
sif search query "kelpri protocol" --rerank -C 30
```

## Evidence Table

Deterministic evidence (concept embedder, committed pack, in-memory index — reproducible in CI):

| Measurement | Value |
|-------------|-------|
| Held-out queries | 20 (5 per category) |
| Shipped defaults | `rrf_k=60`, `bm25_weight=1.0`, `vector_weight=1.0` |
| Held-out nDCG@10 (defaults) | 0.8120 |
| Held-out Hit@10 (defaults) | 0.85 |
| — keyword / synonym / multilingual / rival nDCG@10 | 0.9735 / 0.2746 / 1.0000 / 1.0000 |
| Sweep winner (tuning) | `rrf_k=20`, `bm25_weight=1.0`, `vector_weight=0.5` — tuning nDCG@10 0.8680, tie group of 30/45, no single winner declared |
| Winner on held-out | nDCG@10 0.8186, delta **+0.0066 < 0.01** |
| Verdict | `unchanged` — the shipped defaults stay |
| Anchor four-arm gate (Phase 27) | held-out nDCG@10 lex 0.7500 / anchor 0.7917 / hybrid 0.8120 / hybrid+anchor 0.8486; main pair +0.0417 below the 0.05 floor at N=20; verdict `keep-default` |

Manual real-model evidence (a separate manual step, not a CI gate — model, hardware, and date must be recorded when run; never fabricated):

| Model | Hardware | Date | Command | Held-out nDCG@10 | p50/p95 |
|-------|----------|------|---------|-------------------|---------|
| Qwen/Qwen3-Embedding-0.6B (modelscope, dim 1024) | macOS arm64 (Apple Silicon), single-thread CPU | 2026-11-12 | In-process `SearchEvaluator` + `SearchPipeline` over the deterministic corpus index rebuilt with the real model (same evaluation path as `test_bench_snapshot`; equivalent to `sif bench` on a corpus index) | **0.9233** (Hit@10 1.0) | 94.3 / 117.6 ms |

The real model corroborates the deterministic gate: held-out nDCG@10 **0.9233 ≥ 0.8120** (no regression on the shipped defaults), with a per-category split of keyword 1.0000 / synonym 0.6933 / multilingual 1.0000 / rival 1.0000 and a 90.9 ms cold start. The synonym category is the weakest under both embedders, matching the deterministic snapshot's ordering. Latency is CPU single-thread; GPU/MPS runs will be faster.

## Related Documentation

- [Search Algorithms](search-algorithms.md) — ranking mechanics and the reranker
- [Configuration](configuration.md) — every `SIF_` setting including the fusion and rerank knobs
- [CLI Reference](cli-reference.md) — the full `sif bench` flag surface
