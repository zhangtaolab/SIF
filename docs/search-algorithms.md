# Search Algorithms

Deep dive into SIF's search algorithms and ranking mechanisms.

## Overview

SIF implements three search strategies:

1. **BM25** - Full-text search using SQLite FTS5
2. **Vector Search** - Semantic similarity using embeddings
3. **Hybrid Search** - Combined approach with RRF fusion

```
┌─────────────────────────────────────────────────────────────┐
│                      Search Pipeline                         │
│                                                              │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐  │
│  │    Query     │───►│   Strategy   │───►│   Results    │  │
│  │   Parsing    │    │  Selection   │    │   Ranking    │  │
│  └──────────────┘    └──────────────┘    └──────────────┘  │
│                              │                               │
│              ┌───────────────┼───────────────┐               │
│              ▼               ▼               ▼               │
│         ┌────────┐    ┌──────────┐    ┌──────────┐          │
│         │  BM25  │    │  Vector  │    │  Hybrid  │          │
│         └────────┘    └──────────┘    └──────────┘          │
└─────────────────────────────────────────────────────────────┘
```

## BM25 (Best Match 25)

BM25 is a probabilistic ranking function used for full-text search.

### Formula

```
score(D, Q) = Σ IDF(q_i) * (f(q_i, D) * (k1 + 1)) /
              (f(q_i, D) + k1 * (1 - b + b * |D| / avgdl))

Where:
- D: Document
- Q: Query (terms q_1 to q_n)
- f(q_i, D): Term frequency of q_i in D
- |D|: Document length (in tokens)
- avgdl: Average document length
- k1: Term frequency saturation parameter
- b: Length normalization parameter
```

### IDF Calculation

```
IDF(q_i) = log((N - n(q_i) + 0.5) / (n(q_i) + 0.5))

Where:
- N: Total number of documents
- n(q_i): Number of documents containing q_i
```

### Parameters

SIF does not expose k1/b configuration; document search scores with the weighted `bm25(documents_fts, ?, ?)` expression, whose internal content/title weights are pinned at 1.0/1.0, while FTS5 still supplies the built-in k1/b defaults:

| Parameter | Value | Description |
|-----------|-------|-------------|
| `k1` | 1.2 (FTS5 built-in default) | Controls term frequency saturation |
| `b` | 0.75 (FTS5 built-in default) | Controls length normalization |

### Tuning Guidelines

**High k1 (2.0-3.0):**
- Documents with many occurrences rank higher
- Good for: Technical documentation, long articles

**Low k1 (0.5-1.0):**
- Term frequency has less impact
- Good for: Short documents, titles

**High b (0.8-1.0):**
- Strong length normalization
- Good for: Mixed-length documents

**Low b (0.1-0.3):**
- Weak length normalization
- Good for: Uniform-length documents

### Implementation

```python
from sif.search.bm25 import BM25Searcher
from sif.core.models import SearchOptions

searcher = BM25Searcher(db_connection)
options = SearchOptions(limit=10)
results = searcher.search("python decorators", options)
```

### SQLite FTS5 Integration

SIF uses SQLite FTS5 for BM25 implementation:

```sql
-- Create FTS5 virtual table (external content; title is indexed second —
-- bm25() weights map left-to-right by column order: content, title)
CREATE VIRTUAL TABLE documents_fts USING fts5(
    content,
    title,
    content='documents',
    content_rowid='rowid',
    tokenize='porter'
);

-- Search with BM25 ranking (weights bind per column: content, then title)
SELECT rowid, bm25(documents_fts, ?, ?) as score
FROM documents_fts
WHERE documents_fts MATCH 'python decorators'
ORDER BY score;
```

## Vector Search

Vector search uses embeddings to find semantically similar documents.

### Cosine Similarity

```
similarity(A, B) = (A · B) / (||A|| * ||B||)

Where:
- A, B: Embedding vectors
- A · B: Dot product
- ||A||: Euclidean norm of A
```

### Implementation

```python
from sif.search.vector import VectorSearcher

searcher = VectorSearcher(db_connection, embedding_dim=1024)
results = searcher.search(query_embedding, options)
```

### Embedding Models

**Supported Models:**

| Model | Dimensions | Best For |
|-------|------------|----------|
| Qwen/Qwen3-Embedding-0.6B | 1024 | Default, high quality |
| sentence-transformers/all-MiniLM-L6-v2 | 384 | Fast, general purpose |

**Model Sources:**
- HuggingFace Hub
- ModelScope (alternative for China region)
- Local GGUF files
- OpenAI-compatible API endpoints

**Model Selection:**
- Use `Qwen/Qwen3-Embedding-0.6B` for best quality (default)
- Use `all-MiniLM-L6-v2` for faster inference
- Consider domain-specific models for specialized content

### Vector Index

SIF uses sqlite-vec for vector storage:

```sql
-- Create vector table
CREATE VIRTUAL TABLE document_embeddings USING vec0(
    embedding_id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL,
    chunk_id TEXT,
    embedding FLOAT[{dim}]  -- dimension from model (default: 1024)
);

-- Search similar vectors (vec0 KNN: k binds the neighbor count)
SELECT document_id, distance
FROM document_embeddings
WHERE embedding MATCH ? AND k = ?
ORDER BY distance;
```

## Hybrid Search

Hybrid search combines BM25 and vector search using Reciprocal Rank Fusion (RRF).

### Reciprocal Rank Fusion (RRF)

```
RRF_score(d) = Σ 1 / (k + rank_i(d))

Where:
- d: Document
- k: Constant (typically 60)
- rank_i(d): Rank of document d in result set i
```

### Why RRF?

1. **No score normalization needed**: Works with different score ranges
2. **Rank-based**: Focuses on relative ordering
3. **Simple and effective**: Proven performance

### Implementation

```python
from sif.search.hybrid import HybridSearcher
from sif.search.bm25 import BM25Searcher
from sif.search.vector import VectorSearcher

# Create component searchers
bm25 = BM25Searcher(db_connection)
vector = VectorSearcher(db_connection, embedding_dim=1024)

# Create hybrid searcher
hybrid = HybridSearcher(
    db_connection,
    embedder=embedder,
    embedding_dim=1024
)

# Search
results = hybrid.search("python decorators", options)
```

### RRF Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| `k` | 60 | Fusion constant |

**Tuning k:**
- Lower k (20-40): Emphasizes top ranks
- Higher k (80-100): More democratic fusion

### Weighted Fusion

RRF supports optional per-source weights. Weights scale each list's reciprocal-rank
contribution — they multiply `1/(k + rank)`, never the raw scores, and are never
normalized (normalizing would halve every score at equal weights and break the
byte-identical default):

```
score = Σ weight_i / (k + rank_i)
```

Defaults are equal weights (`1.0`) and `k = 60`; the unconfigured path is byte-identical
to plain RRF. Weights and `k` can be selected per query through:

- CLI (`sif search query --bm25-weight 0.7 --vector-weight 0.3 --rrf-k 40`)
- Environment: `SIF_BM25_WEIGHT`, `SIF_VECTOR_WEIGHT`, `SIF_RRF_K`
- Python: `RRFFusion.fuse(results_lists, limit, weights=[w_bm25, w_vector], k=...)`
- MCP `query` tool: `bm25_weight`, `vector_weight`, `rrf_k` request fields

Precedence is CLI flag / request field > `SIF_` setting > default. Only `query`
(hybrid fusion) exposes the weights; `search` (BM25) and `vsearch` (vector) are
single-source and take no weight flags.

## Query Expansion

Query expansion improves recall by adding related terms.

### Methods

1. **Synonym Expansion**: Add synonyms
2. **Word Embeddings**: Use similar words from embeddings
3. **Pseudo-relevance Feedback**: Expand using top results

### Implementation

```python
from sif.search.expansion import QueryExpansion

expander = QueryExpansion(embedding_manager=manager)

expanded = expander.expand("python decorators")
# Result: ["python decorators", "python decorators wrapper function"]
```

## Anchor Expansion (Experimental, Opt-In)

The anchor arm widens BM25 recall by adding a small set of related terms
("anchors") to the lexical leg. It is experimental and off by default: without
the prefix or flag a query behaves exactly as before, and the dedicated BM25
(`search`) and vector (`vsearch`) subcommands stay pure baselines.

### Triggering It

- **Prefix**: `sif search query "anchor:<query>"`, and the same `anchor:` prefix
  in the MCP `query` tool's query string (no MCP request field is added).
- **CLI flag**: `sif search query --anchor "<query>"`. The flag and the prefix
  are equivalent and inject the anchors once; `anchor:lex:foo` is literal text.

The anchors are OR alternatives to the original query, never AND-ed into it:
`(<query AND chain>) OR "<anchor1>"* OR "<anchor2>"*`. Only the BM25 leg sees
them; snippets and highlights are still extracted from the original query.

### Default: Zero-Model Rule Anchors

The default backend (`SIF_ANCHOR_BACKEND=rules`) derives deterministic anchors
from the query itself with a checked-in rule table. It loads and downloads no
model, so `anchor:` works in a base install with zero latency. The rule table
was tuned on Phase 25's tuning split; its generalisation was tested on Phase
27's held-out gate, and the measured evidence is recorded in
`docs/benchmarking.md` rather than in this document.

### Optional Generators

Both generators are explicit opt-ins; an unconfigured `anchor:` never tries to
load or download a model.

- **Local GGUF**: `SIF_ANCHOR_BACKEND=gguf` plus `SIF_ANCHOR_MODEL_PATH`, an
  absolute path to a `.gguf` file. `llama-cpp-python` must support the model
  architecture: Phase 25 measured that the locked `0.3.35` cannot load `lfm3`
  (`unknown model architecture: 'lfm3'`), while an isolated `0.3.37` loads the
  user-supplied `LFM3-1.7B-Q4_K_M.gguf` and produces greedy text. The generator
  renders the model's own chat template explicitly so it does not echo the
  prompt.
- **Remote OpenAI-compatible**: `SIF_ANCHOR_BACKEND=openai` plus
  `SIF_ANCHOR_API_BASE` and `SIF_ANCHOR_API_MODEL` (and optionally
  `SIF_ANCHOR_API_KEY`). This is an explicit opt-in; the query text and the
  anchors are sent to that base URL, and enabling it prints a one-time
  disclosure on stderr.

QMD query-expansion 1.7B is the recommended generator, mirrored at
[forrestzhang/qmd-query-expansion-1.7B-gguf](https://modelscope.cn/models/forrestzhang/qmd-query-expansion-1.7B-gguf). See
[Accelerators](accelerators.md) for CUDA/Metal/NPU support, and
[Anchor Models and Evaluation](anchor-models-and-evaluation.md) for the
rule-vs-anchor numbers and how to choose a generator, and
[Anchor Generator Validation](anchor-generator-validation.md) for a real
local GGUF run (`llama-cpp-python` 0.3.38 with a 1.7B query-expansion model),
the two defects it found and fixed (an empty chat-template stop and
`<think>`-style markup tokens), the GPU run on an NVIDIA GB10, and the LFM3
dependency caveat. With a CUDA-enabled `llama-cpp-python` build, set
`SIF_ANCHOR_GPU_LAYERS=-1` to offload all layers.

### Cost, Cache, and Failure

- `llm_cache` in the main database stores the normalized query and the anchor
  JSON under an `anchor::<backend>::<model_id>` namespace. The SQLite table is
  the cross-process cache; a repeated query makes zero generator calls.
- `SIF_ANCHOR_CACHE_TTL` (default 30 days; `0` never expires) controls row
  lifetime, and `sif cleanup` removes expired rows.
- `SIF_ANCHOR_MAX_CALLS` is a hard per-run budget (default 100; `0` disables it)
  and `SIF_ANCHOR_TIMEOUT_MS` bounds one generation attempt.
- A timeout or generator failure fails open: the search falls back to the
  original query, warns once on stderr, does not retry, and reports the reason
  through `--explain` (`fallback=...`). Rule anchors are never cached because
  they are a pure function of the query.

### Vocabulary Guard (Independent A/B)

`SIF_ANCHOR_VOCAB_GUARD` is off by default. When on, anchor terms that do not
match the FTS vocabulary are dropped, suppressing hallucinated terms that would
dilute IDF. "In vocabulary" is judged by the same `porter` tokenizer retrieval
uses, so inflected words match through their stem and a contiguous CJK run is
one token. This is a deliberate deviation from the paper and the Phase 25
baseline and a standalone A/B switch: with it off, the anchor set is unchanged.

### License and Packaging

The LFM3 GGUF is not bundled in the wheel or sdist and is never downloaded
automatically; users fetch it themselves. `LFM Open License v1.0` Section 5
requires a separate commercial license for a Legal Entity with annual revenue
of at least USD 10 million, and redistribution carries the obligation to include
the license and NOTICE.

### Status

Experimental and off by default. Phase 27's held-out evidence gate recorded
`keep-default` with evidence status `sufficient`: no anchored arm became a
default, and the shipped default retrieval behaviour is unchanged. The measured
evidence is the Anchor Four-Arm Evidence Gate section of
`docs/benchmarking.md`.

## Result Reranking

Reranking improves result quality using a more sophisticated model.

### Opt-In, Off by Default

Reranking is an explicit opt-in: enable it per invocation with
`sif search query --rerank` (or set `SIF_RERANK_ENABLED=1`). The default keeps
the zero-cost skip-rerank fast path —
no reranker model is constructed unless reranking is requested.

### Over-Fetch and the Candidate Cap

When enabled, the pipeline over-fetches to `max(limit + offset, candidate_limit)`
candidates before fusion so the reranker sees a deeper pool than the page it
returns. `candidate_limit` resolves through one shared clamp (5-50, default 20;
`SIF_RERANK_CANDIDATE_LIMIT`, or `-C` on the CLI).

### Normalized-Score Relative Threshold

After sorting candidates by descending reranker score, only candidates scoring
at least `top_score * alpha` are kept (`SIF_RERANK_RELATIVE_THRESHOLD`,
default 0.5, `0 < alpha <= 1`), applied before truncation to `top_k`. The
threshold is relative to the top score, not absolute — no per-model
score-distribution tuning needed.

### Cross-Encoder Reranking

```
score = cross_encoder(query, document)
```

Cross-encoders:
- Jointly encode query and document
- More accurate than bi-encoders
- Slower (compute at query time)

### Implementation

```python
from sif.search.rerank import create_reranker
from sif.config.settings import get_settings

settings = get_settings()
reranker = create_reranker(settings)

# Rerank top-k results
reranked = reranker.rerank(
    query="python decorators",
    results=initial_results,
    top_k=10,
)
```

See [Benchmarking](benchmarking.md) for measuring rerank off/on as two states
with `sif bench --rerank`.

## Search Pipeline

Complete search flow with expansion, reranking, and snippet extraction:

```python
from sif.search.hybrid import SearchPipeline
from sif.search.expansion import QueryExpansion
from sif.search.rerank import create_reranker
from sif.search.snippets import SmartSnippetExtractor

pipeline = SearchPipeline(
    db_connection,
    embedder=manager._model,
    query_expander=QueryExpansion(embedding_manager=manager),
    reranker=create_reranker(settings),
    snippet_extractor=SmartSnippetExtractor(),
    embedding_dim=1024,
)

results = pipeline.search("python decorators", options)
```

The pipeline supports query prefix routing:
- `lex:` prefix for BM25-only search
- `vec:` prefix for vector-only search
- `hyde:` prefix for HyDE (hypothetical document embedding) search
- `expand:` prefix for expanded query search
- No prefix for hybrid search (default)

```
1. Parse Query (including prefix)
   │
   ▼
2. Expand Query (optional)
   │
   ▼
3. Generate Embedding (for vector/hybrid)
   │
   ▼
4. Execute Search Strategy
   │
   ├── BM25: Query FTS5 index
   │
   ├── Vector: Query vector index
   │
   └── Hybrid: Combine with RRF
   │
   ▼
5. Rerank Results (optional)
   │
   ▼
6. Extract Smart Snippets (optional)
   │
   ▼
7. Return Results
```

## Performance Optimization

### Indexing

- **Batch inserts**: Group document insertions
- **Parallel embedding**: Use multiple workers
- **Incremental updates**: Only index changed documents

### Querying

- **Caching**: Cache embeddings and results
- **Early termination**: Stop when score threshold reached
- **Prefetching**: Preload popular documents

### Configuration

```python
# Fast search
fast_options = SearchOptions(
    limit=10,
    include_highlights=False,
)

# Accurate search
accurate_options = SearchOptions(
    limit=20,
    include_highlights=True,
    candidate_limit=50,
)
```

## Benchmarks

Performance varies by hardware and collection size. Run your own benchmarks with:

```bash
sif bench fixture.json
```

## Comparison

| Feature | BM25 | Vector | Hybrid |
|---------|------|--------|--------|
| Keyword matching | Excellent | Poor | Good |
| Semantic matching | Poor | Excellent | Good |
| Speed | Fast | Medium | Medium |
| Memory | Low | High | High |
| Setup | Simple | Complex | Complex |

## Best Practices

1. **Use BM25 for**: Exact keyword matching, titles, short queries
2. **Use Vector for**: Conceptual search, long queries, semantic similarity
3. **Use Hybrid for**: General-purpose search, best overall quality
4. **Enable expansion for**: Short queries, low recall issues
5. **Enable reranking for**: High-precision requirements

## Related Documentation

- [API Reference](api-reference.md) - Search API usage
- [Models](models.md) - Search model definitions
- [Architecture](architecture.md) - Search architecture
