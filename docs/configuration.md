# Configuration

SIF can be configured through environment variables or a `.env` file. This guide covers all available configuration options.

## Configuration Methods

### Environment Variables

Set configuration directly in your shell:

```bash
export SIF_DB_PATH=/custom/path/sif.db
export SIF_LOG_LEVEL=DEBUG
```

### .env File

Create a `.env` file in your working directory:

```bash
# ./.env — read from the directory where you invoke sif
SIF_DB_PATH=~/.local/share/sif/sif.db
SIF_MODEL_NAME=Qwen/Qwen3-Embedding-0.6B
SIF_LOG_LEVEL=INFO
```

### Configuration Precedence

1. Environment variables (highest priority)
2. `.env` file in the working directory where you invoke `sif`
3. Default values (lowest priority)

## Configuration Options

Each environment variable maps to a lowercase Settings field: `SIF_CHUNK_SIZE` sets `chunk_size`, `SIF_EMBED_BREADCRUMB` sets `embed_breadcrumb`, and so on.

### Application Settings

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `SIF_APP_NAME` | str | `sif` | Application name |
| `SIF_DEBUG` | bool | `False` | Debug mode |
| `SIF_LOG_LEVEL` | str | `INFO` | Logging level (validated by `validate_log_level`) |

### Database Settings

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `SIF_DB_PATH` | Path \| None | `platformdirs user_data_dir('sif')/sif.db (computed; e.g. ~/.local/share/sif/sif.db on Linux, ~/Library/Application Support/sif/sif.db on macOS)` | Path to SQLite database file (validated by `expand_path`) |
| `SIF_LOCK_WAIT_TIMEOUT` | float | `30.0` | Seconds an index writer waits for a competing writer's lock before proceeding with its own pass anyway |

### Embedding Model Settings

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `SIF_MODEL_NAME` | str | `Qwen/Qwen3-Embedding-0.6B` | Embedding model name |
| `SIF_MODEL_PATH` | Path \| None | `None` | Path to embedding model file |
| `SIF_EMBEDDING_DIM` | int | `1024` | Embedding dimension |
| `SIF_MAX_TOKENS` | int | `512` | Maximum tokens per input |
| `SIF_BATCH_SIZE` | int | `32` | Batch size for inference |
| `SIF_MODEL_TYPE` | str | `modelscope` | Embedding model type (gguf, sentence_transformers, openai, modelscope) (validated by `validate_model_type`) |
| `SIF_N_GPU_LAYERS` | int | `0` | Number of GPU layers for GGUF models |
| `SIF_QUERY_PROMPT_NAME` | str \| None | `None` | Query-role prompt name passed to the embedding backend; unset uses the known-model default, an empty string disables it |
| `SIF_DOCUMENT_PROMPT_NAME` | str \| None | `None` | Document-role prompt name passed to the embedding backend; unset uses the known-model default, an empty string disables it |

#### Device Selection (CPU / GPU / XPU / MPS)

SIF exposes no device setting — each embedding backend picks its compute device automatically.

| Backend | Device behavior |
|---------|-----------------|
| `modelscope` (default), `sentence_transformers` | Device auto-detected at model load via torch: CUDA GPU if available, else Intel XPU if available, else Apple Metal (MPS) on arm64 macOS, else CPU. No configuration needed. |
| `gguf` | CPU only by default. `SIF_N_GPU_LAYERS` defaults to `0` (all layers on CPU); values greater than `0` offload that many layers via llama.cpp's GPU support (CUDA or Metal on Apple Silicon — llama.cpp's own path, not torch MPS). |
| anchor `gguf` (QMD / LFM3) | CPU by default. `SIF_ANCHOR_GPU_LAYERS` > 0 (or `-1` for all layers) offloads via llama.cpp CUDA or Metal. Intel XPU and other NPUs are not supported for this path. |
| `openai` | Embeddings are computed by the remote API; local hardware is unused. |

BM25/FTS5 keyword search and sqlite-vec vector search always run on CPU regardless of backend. MPS support ships in the torch wheel installed by the `embed` extra (`pip install "docsif[embed]"`); Intel XPU requires an XPU-enabled torch build (the standard wheel does not provide it). Apple's Neural Engine (ANE/NPU) is not used by any backend. See [Accelerators](accelerators.md) for the CUDA/MPS/NPU matrix, including the QMD anchor model.

### API Settings

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `SIF_API_KEY` | str \| None | `None` | API key for remote embedding models |
| `SIF_API_BASE` | str \| None | `None` | Base URL for remote embedding API (validated by `validate_api_base`) |

### Reranker Settings

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `SIF_RERANKER_MODEL_NAME` | str | `Qwen/Qwen3-Reranker-0.6B` | Reranker model name |
| `SIF_RERANKER_MODEL_PATH` | Path \| None | `None` | Path to local reranker model file |
| `SIF_RERANKER_MODEL_TYPE` | str | `sentence_transformers` | Reranker model type (gguf, sentence_transformers) (validated by `validate_reranker_model_type`) |
| `SIF_RERANKER_BATCH_SIZE` | int | `32` | Batch size for reranker inference |
| `SIF_RERANK_ENABLED` | bool | `False` | Enable reranking on the sif search query command (the default keeps the zero-cost skip-rerank fast path; pass --rerank or set 1 to enable) |
| `SIF_RERANK_CANDIDATE_LIMIT` | int | `20` | Maximum candidates passed to the reranker when reranking is enabled; the pipeline over-fetches to this size before capping |
| `SIF_RERANK_RELATIVE_THRESHOLD` | float | `0.5` | Keep reranker candidates scoring at least top_score * alpha (0 < alpha <= 1); applied after score normalization |

### Chunking Settings

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `SIF_CHUNK_SIZE` | int | `512` | Default chunk size in tokens (converted to ~4 characters per token for the character-based chunkers) |
| `SIF_CHUNK_OVERLAP` | int | `128` | Default chunk overlap in tokens (converted to ~4 characters per token for the character-based chunkers) |
| `SIF_EMBED_BREADCRUMB` | bool | `False` | Prepend the document title and current heading path to each chunk's embedding text; stored content and full-text search stay unchanged |

### Search Settings

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `SIF_DEFAULT_SEARCH_TYPE` | str | `hybrid` | Default search type (bm25, vector, hybrid) (validated by `validate_default_search_type`) |
| `SIF_DEFAULT_LIMIT` | int | `10` | Default search result limit |
| `SIF_RRF_K` | int | `60` | RRF constant k for hybrid fusion (1/(k + rank)); smaller values differentiate top ranks more aggressively |
| `SIF_BM25_WEIGHT` | float | `1.0` | BM25 source weight in hybrid RRF fusion; 1.0 with an equal vector weight reproduces the unweighted default |
| `SIF_VECTOR_WEIGHT` | float | `1.0` | Vector source weight in hybrid RRF fusion; 1.0 with an equal BM25 weight reproduces the unweighted default |
| `SIF_QUERY_HISTORY_ENABLED` | bool | `True` | Log executed searches (query, result count, collections) locally to power history suggestions; 0 disables both the write and the read side globally |
| `SIF_QUERY_HISTORY_LIMIT` | int | `500` | Most-recent query_log rows kept; on insert overflow the oldest rows are deleted in the same write (trim-in-write) |
| `SIF_SEARCH_REFRESH_ENABLED` | bool | `True` | Stat-walk the searched collections before `sif search`/`vsearch`/`query` and BM25-refresh drifted files (never embeddings); disable to search the index exactly as stored |
| `SIF_SEARCH_REFRESH_MAX_FILES` | int | `100` | Upper bound on drifted files one pre-search refresh may re-index; above it nothing is refreshed and search proceeds on the current index with a warning (so a branch switch never becomes a hidden full reindex) |

### Anchor Settings

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `SIF_ANCHOR_BACKEND` | str | `rules` | Anchor term backend for the anchor search arm: 'rules' (the zero-model deterministic default), 'gguf' (a local GGUF generator), or 'openai' (an explicitly opted-in OpenAI-compatible endpoint that receives query text) (validated by `validate_anchor_backend`) |
| `SIF_ANCHOR_MODEL_PATH` | Path \| None | `None` | Absolute path to the local .gguf model used by the gguf anchor backend; the model is read in place and never downloaded (validated by `expand_anchor_model_path`) |
| `SIF_ANCHOR_API_BASE` | str \| None | `None` | Base URL of the OpenAI-compatible endpoint used by the openai anchor backend (explicit opt-in; query text leaves the machine) (validated by `validate_anchor_api_base`) |
| `SIF_ANCHOR_API_MODEL` | str \| None | `None` | Model name sent to the OpenAI-compatible anchor endpoint |
| `SIF_ANCHOR_API_KEY` | str \| None | `None` | API key for the OpenAI-compatible anchor endpoint |
| `SIF_ANCHOR_TIMEOUT_MS` | int | `5000` | Generation deadline in milliseconds for one anchor generation attempt; model loading happens outside this deadline |
| `SIF_ANCHOR_MAX_CALLS` | int | `100` | Hard budget of generator calls per anchor resolver instance; exceeding it raises instead of falling back (0 disables the cap) |
| `SIF_ANCHOR_MAX_TOKENS` | int | `64` | Maximum tokens the anchor generator may emit per call |
| `SIF_ANCHOR_CACHE_TTL` | int | `2592000` | Seconds an anchor cache row stays valid in llm_cache (default 30 days); 0 keeps rows until an explicit cleanup |
| `SIF_ANCHOR_VOCAB_GUARD` | bool | `False` | Drop anchor terms that match no indexed document (an independent opt-in A/B; off by default, matching the paper baseline) |
| `SIF_ANCHOR_GPU_LAYERS` | int | `0` | Layers of the gguf anchor model to offload to the GPU; 0 keeps CPU inference, -1 offloads every layer (requires a GPU-enabled llama.cpp build: CUDA on NVIDIA, Metal on Apple Silicon; NPU/XPU is not supported) |

### Watch Settings

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `SIF_WATCH_DEBOUNCE_INTERVAL` | float | `0.5` | Quiet window in seconds a filesystem event burst must settle for before `sif watch` runs one incremental update |
| `SIF_WATCH_IGNORE_PATTERNS` | list | `[]` | Global ignore-pattern additions applied to the shared scan/watch predicate (extends the scanner defaults for both) |
| `SIF_WATCH_UPDATE_DEPTH` | str | `bm25` | Default update depth for `sif watch`: 'bm25' (FTS only) or 'embed' (also write vectors for changed documents); the --embed / --no-embed flags override it (validated by `validate_watch_update_depth`) |
| `SIF_WATCH_RESTAT_INTERVAL` | float | `5.0` | Seconds between re-stat checks for watched collection roots that went missing while `sif watch` runs |
| `SIF_WATCH_RESCOPE_INTERVAL` | float | `60.0` | Seconds between collections-table rescope polls riding the watch tick in long-lived hosts; added collections start watching, removed ones stop |
| `SIF_WATCH_CHECKPOINT_INTERVAL` | float | `300.0` | Seconds between idle WAL checkpoint attempts in long-lived hosts; 0 disables (shutdown checkpointing stays the final word) |

### MCP Server Settings

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `SIF_MCP_WATCH` | bool | `False` | Run the index watcher inside the MCP server so assistant queries hit a fresh index (opt-in via SIF_MCP_WATCH=1; both transports, BM25-only by design) |
| `SIF_MCP_HOST` | str | `127.0.0.1` | MCP HTTP server host |
| `SIF_MCP_PORT` | int | `8080` | MCP HTTP server port |
| `SIF_MCP_TRANSPORT` | str | `stdio` | MCP transport type (stdio, http) (validated by `validate_mcp_transport`) |

### Cache Settings

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `SIF_CACHE_DIR` | Path \| None | `platformdirs user_cache_dir('sif') (computed; e.g. ~/.cache/sif on Linux, ~/Library/Caches/sif on macOS)` | Cache directory path (validated by `expand_path`) |
| `SIF_CACHE_EMBEDDINGS` | bool | `True` | Whether to cache embeddings |

## Validation Rules

SIF validates configuration on startup. Invalid values will raise errors:

| Field | Rule | Error Example |
|-------|------|---------------|
| `watch_update_depth` | Must be one of: `bm25`, `embed` | `Invalid watch_update_depth: xyz. Must be one of ['bm25', 'embed']` |
| `model_type` | Must be one of: `gguf`, `modelscope`, `openai`, `sentence_transformers` | `Invalid model_type: xyz. Must be one of ['gguf', 'modelscope', 'openai', 'sentence_transformers']` |
| `reranker_model_type` | Must be one of: `gguf`, `sentence_transformers` | `Invalid reranker_model_type: xyz. Must be one of ['gguf', 'sentence_transformers']` |
| `anchor_backend` | Must be one of: `gguf`, `openai`, `rules` | `Invalid anchor_backend: xyz. Must be one of ['gguf', 'openai', 'rules']` |
| `default_search_type` | Must be one of: `bm25`, `hybrid`, `vector` | `Invalid default_search_type: xyz. Must be one of ['bm25', 'hybrid', 'vector']` |
| `mcp_transport` | Must be one of: `http`, `stdio` | `Invalid mcp_transport: xyz. Must be one of ['http', 'stdio']` |
| `api_base` | Must start with `http://` or `https://` | `api_base must be an HTTP or HTTPS URL` |
| `log_level` | Must be one of: `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` | `Invalid log level: TRACE` |
| `chunk_size` | Minimum 100 | `Input should be greater than or equal to 100` |
| `chunk_overlap` | Minimum 0 | `Input should be greater than or equal to 0` |
| `default_limit` | 1 to 100 | `Input should be less than or equal to 100` |
| `rerank_candidate_limit` | 5 to 50 | `Input should be less than or equal to 50` |
| `rerank_relative_threshold` | Greater than 0 and at most 1 | `Input should be less than or equal to 1` |
| `mcp_port` | 1 to 65535 | `Input should be less than or equal to 65535` |

## Complete .env Example

A copyable template lives at `.env.example` in the repository root. The minimal
example below covers the common settings; the template adds the full anchor and
accelerator blocks.

```bash
# Database
SIF_DB_PATH=~/.local/share/sif/sif.db

# Embedding Model
SIF_MODEL_NAME=Qwen/Qwen3-Embedding-0.6B
SIF_EMBEDDING_DIM=1024
SIF_MODEL_TYPE=modelscope
SIF_BATCH_SIZE=32

# Reranker
SIF_RERANKER_MODEL_NAME=Qwen/Qwen3-Reranker-0.6B
SIF_RERANKER_MODEL_TYPE=sentence_transformers
SIF_RERANKER_BATCH_SIZE=32
SIF_RERANK_ENABLED=false
SIF_RERANK_CANDIDATE_LIMIT=20
SIF_RERANK_RELATIVE_THRESHOLD=0.5

# API (for OpenAI-compatible backends)
# SIF_API_KEY=your-api-key
# SIF_API_BASE=https://api.openai.com/v1

# Chunking
SIF_CHUNK_SIZE=512
SIF_CHUNK_OVERLAP=128

# Search
SIF_DEFAULT_SEARCH_TYPE=hybrid
SIF_DEFAULT_LIMIT=10
SIF_RRF_K=60
SIF_BM25_WEIGHT=1.0
SIF_VECTOR_WEIGHT=1.0

# Anchor arm (experimental, opt-in; QMD is the recommended model)
SIF_ANCHOR_BACKEND=rules
# SIF_ANCHOR_MODEL_PATH=~/Models/qmd-query-expansion-1.7B/qmd-query-expansion-1.7B-q4_k_m.gguf
# SIF_ANCHOR_GPU_LAYERS=0   # -1 = all layers; CUDA/Metal build only
SIF_ANCHOR_TIMEOUT_MS=5000
SIF_ANCHOR_MAX_CALLS=100
SIF_ANCHOR_MAX_TOKENS=64
SIF_ANCHOR_CACHE_TTL=2592000
SIF_ANCHOR_VOCAB_GUARD=false

# MCP Server
SIF_MCP_HOST=127.0.0.1
SIF_MCP_PORT=8080
SIF_MCP_TRANSPORT=stdio

# Logging
SIF_LOG_LEVEL=INFO

# Cache
SIF_CACHE_EMBEDDINGS=true
```

## Configuration Validation

SIF validates configuration on startup. Invalid configurations will produce errors:

```bash
$ export SIF_MODEL_TYPE=invalid
sif collection list
Error: Invalid model_type: invalid. Must be one of ['gguf', 'modelscope', 'openai', 'sentence_transformers']
```

## Viewing Current Configuration

`sif status` shows index state (path, collections, documents, watch, and vector lag) rather than configuration values. Configuration comes from `SIF_*` environment variables and a `.env` file in the current working directory. To see the resolved model settings (`model_name`, `model_type`, `api_base`, `dimension`, `cache_dir`), run `sif models status`.

## Best Practices

1. **Use .env files**: Keep configuration in version-controlled `.env.example` files
2. **Separate environments**: Use different databases for dev/staging/production
3. **Monitor logs**: Set appropriate log levels for your environment
4. **Tune chunk size**: Adjust based on your document characteristics
5. **Cache embeddings**: Enable `SIF_CACHE_EMBEDDINGS` for repeated indexing

## Troubleshooting Configuration

### Configuration Not Loading

SIF reads a file named exactly `.env` from the working directory where you invoke `sif`; no path override variable is supported:

```bash
# Check the file is named .env in the working directory
ls -la .env

# Verify file permissions
chmod 644 .env
```

### Environment Variables Not Applied

```bash
# Check if variable is set
echo $SIF_LOG_LEVEL

# Check in Python
python -c "import os; print(os.getenv('SIF_LOG_LEVEL'))"
```

## Related Documentation

- [CLI Reference](cli-reference.md) - Command-line options
- [Architecture](architecture.md) - System architecture
- [Development Guide](development.md) - Development configuration
