# Anchor Models and Evaluation

This page consolidates the anchor-arm evidence and the practical choice between
the rule backend and the optional LLM generators. It does not change the
shipped default: the Phase 27 gate returned `keep-default`.

## Terminology

- **`rules` backend** — deterministic anchors derived from a checked-in table.
  No model, no network, no cache.
- **`anchor:` arm** — a BM25-only route that injects the resolved anchor terms
  as OR alternatives. With the default backend it uses `rules`; with
  `SIF_ANCHOR_BACKEND=gguf` or `openai` it uses a generator.
- **LLM generator** — an optional `gguf` model or an OpenAI-compatible endpoint
  that supplies the terms. It never changes the embedding or reranking models.

## Rule anchors vs the BM25 baseline

The measured comparison is `lex` (BM25, no anchors) vs `anchor` (BM25 with
rule anchors). `hybrid` and `hybrid+anchor` are secondary arms.

### Committed fixture

| Split | Arm | nDCG@10 | Recall@10 | Hit@10 |
|-------|-----|---------|-----------|--------|
| tuning | `lex` | 0.750000 | 0.750000 | 0.750000 |
| tuning | `anchor` | 0.877246 | 0.916667 | 0.916667 |
| held-out | `lex` | 0.750000 | 0.750000 | 0.750000 |
| held-out | `anchor` | 0.791700 | 0.800000 | 0.800000 |

Main pair:

| Split | N | lex → anchor | Mean delta | 95% CI | 1/N floor | helped/hurt/unchanged | Winner |
|-------|---|--------------|-----------:|--------|-----------|-----------------------|--------|
| tuning | 36 | 0.750000 → 0.877246 | +0.127246 | [0.045994, +0.231325] | 0.027778 | 6 / 0 / 30 | yes |
| held-out | 20 | 0.750000 → 0.791700 | +0.041700 | [0.000000, +0.125099] | 0.050000 | 1 / 0 / 19 | no |

The committed held-out delta is positive but below the 0.05 noise floor at
N=20; this track is a reproducible comparison, not the decision track.

### Personal corpus (decision track)

> **Regenerated 2026-12-04.** These numbers come from the artifact re-generated with instrument `8bf3874120…` (review fix round 3). The approved corpus content changed since the 2026-12-01 run (fingerprint `ac774aa32bb394d2` → `3a54adb528b4d8bc`, still 5341 documents), and the 2026-12-01 scratch DB and saved run were gone, so the track was re-run in full: held-out N 114 → 105 and the mean delta moved from 0.000000 to -0.003665. The verdict did not move — `keep-default` / `sufficient`, same four rejection reasons. The 2026-12-01 figures are kept in the phase SUMMARYs.

| Split | N | lex → anchor | Mean delta | 95% CI | 1/N floor | helped/hurt/unchanged | Winner |
|-------|---|--------------|-----------:|--------|-----------|-----------------------|--------|
| tuning | 93 | 0.747208 → 0.742577 | -0.004631 | [-0.013893, 0.000000] | 0.010753 | 0 / 1 / 92 | no |
| held-out | 105 | 0.747932 → 0.744267 | -0.003665 | [-0.010334, 0.000000] | 0.009524 | 0 / 2 / 103 | no |

The auxiliary `hybrid+anchor` vs `hybrid` pair is 0.000000 on the personal
tuning set and -0.003515 on the personal held-out set. The verdict is **`keep-default`** with evidence status
`sufficient`; rule anchors remain an opt-in experiment. Every rule-arm run
reports `generator_calls = 0` and `cache_hits = 0`.

Full artifact: `.planning/milestones/v1.3-phases/27-evidence-gate-verdict/bench/anchor-verdict.json`
and [Benchmarking](benchmarking.md#anchor-four-arm-evidence-gate-phase-27).

## Generator choices

| Backend/model | Role | Runtime | Validated in this repo |
|---------------|------|---------|------------------------|
| `rules` | Default; deterministic anchors | None | Yes — Phase 27 evidence |
| QMD query-expansion 1.7B GGUF | Query-expansion candidate | `llama-cpp-python` (0.3.38 tested) | Yes — generator, resolver, CLI smoke test |
| LFM3-1.7B GGUF | General-instruct candidate / documented example | `llama-cpp-python >= 0.3.37` | Model load + generation only |
| OpenAI-compatible endpoint | Remote generator | Any compatible endpoint | No — fake transport tests only |

QMD and LFM3 occupy the same `SIF_ANCHOR_MODEL_PATH` slot: one process loads one
model, and there is no ensemble or per-query model routing.

**Recommended anchor model:** QMD query-expansion 1.7B. Set
`SIF_ANCHOR_BACKEND=gguf` and point `SIF_ANCHOR_MODEL_PATH` at the QMD file;
keep `rules` as the default for general use. See
[Accelerators](accelerators.md) for CUDA/Metal/NPU support.

### QMD vs LFM3

| Dimension | QMD query-expansion 1.7B | LFM3-1.7B |
|-----------|--------------------------|-----------|
| Purpose | Query expansion | General instruct |
| Architecture | Qwen3 (`general.architecture=qwen3`) | LFM3 (`lfm3`) |
| Quantization | Q4_K_M | Q4_K_M |
| File size | 1,282,438,912 bytes | 1,099,627,808 bytes |
| Runtime | 0.3.38 tested | 0.3.35 fails; 0.3.37+ required |
| License | Not recorded in this repo | LFM Open License v1.0 |
| Tested scope | Full anchor pipeline | Loads on GPU, but the SIF anchor prompt only echoes instructions and parses to no terms |

Use the QMD model for anchor generation. LFM3 loads on the GPU but does not
follow the frozen prompt (it echoes the instructions and yields no parsed
terms), so it is not a usable generator for SIF unless the prompt/parser is
redesigned. The local run details, commands, and the two defects found (an empty
chat-template stop and `<think>` markup tokens) are in
[Anchor Generator Validation](anchor-generator-validation.md).

## Downloading the GGUF models

The repository ships a small downloader that resumes partial files and verifies
the SHA-256 of each artifact:

```bash
# Both models into ~/Models/<model>/
scripts/download_anchor_models.sh all ~/Models

# Only QMD (ModelScope mirror: forrestzhang/qmd-query-expansion-1.7B-gguf)
scripts/download_anchor_models.sh qmd ~/Models

# Only LFM3 (ModelScope: LiquidAI/LFM3-1.7B-GGUF)
scripts/download_anchor_models.sh lfm3 ~/Models
```

QMD is mirrored at ModelScope
`forrestzhang/qmd-query-expansion-1.7B-gguf` (upstream:
`tobil/qmd-query-expansion-1.7B-gguf` on Hugging Face). LFM3 is downloaded
from ModelScope's `LiquidAI/LFM3-1.7B-GGUF` repository. Each model gets its own subdirectory:

```
~/Models/qmd-query-expansion-1.7B/qmd-query-expansion-1.7B-q4_k_m.gguf
~/Models/LFM3-1.7B/LFM3-1.7B-Q4_K_M.gguf
```

Both URLs support HTTP range requests, so an interrupted transfer resumes with
`curl -C -`. After downloading, point `SIF_ANCHOR_MODEL_PATH` at the chosen
file:

```bash
export SIF_ANCHOR_MODEL_PATH="$HOME/Models/qmd-query-expansion-1.7B/qmd-query-expansion-1.7B-q4_k_m.gguf"
```

Add `SIF_ANCHOR_GPU_LAYERS=-1` only with a CUDA-enabled `llama-cpp-python` build.

## How to choose

```
Need an LLM at all?
├─ No  → rules (default)
└─ Yes
   ├─ Query text must stay local
   │  ├─ Query-expansion task → gguf + QMD 1.7B
   │  └─ General model needed and license accepted → gguf + LFM3 (llama-cpp >= 0.3.37)
   └─ External endpoint approved → openai (last resort; still unvalidated)
```

Recommended QMD configuration:

```bash
export SIF_ANCHOR_BACKEND=gguf
export SIF_ANCHOR_MODEL_PATH="$HOME/Models/qmd-query-expansion-1.7B/qmd-query-expansion-1.7B-q4_k_m.gguf"
export SIF_ANCHOR_TIMEOUT_MS=30000
export SIF_ANCHOR_MAX_CALLS=50
export SIF_ANCHOR_VOCAB_GUARD=1
# export SIF_ANCHOR_GPU_LAYERS=-1   # only with a CUDA-enabled llama-cpp-python build
```

For LFM3, install `llama-cpp-python>=0.3.37` first and confirm the LFM Open
License terms; then point `SIF_ANCHOR_MODEL_PATH` at the file.

## Evaluation checklist

1. Run a `rules` baseline on your own index and query set.
2. Switch the generator, keep the same index and options.
3. Compare `lex:`, `anchor:` (rules), `anchor:` (generator), and `hybrid`.
4. Use `sif eval` or `sif bench` on held-out queries; do not judge from one query.
5. Record cold latency, cache-hit latency, memory, and fallback rate.
6. Adopt only when the held-out result is stable and licenses/runtime allow it;
   otherwise keep `rules` and `keep-default`.

## Operational notes

- `anchor:` cannot be combined with `--rerank`; the route is a pure BM25 leg.
- Use `--explain` to see `backend`, `calls`, `hits`, and `fallback`.
- Generated anchors are cached in `llm_cache` for 30 days by default; rule
  anchors are never cached.
- Prefer `SIF_ANCHOR_VOCAB_GUARD=1` with a generator to drop terms absent from
  the index vocabulary.
- Local GGUF keeps queries on the machine; the `openai` backend sends query
  text to the configured endpoint and prints a one-time disclosure.
