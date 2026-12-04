# Anchor Generator Validation

This page records a real, local end-to-end run of the experimental anchor
generator. For the rule-vs-anchor evaluation and how to choose between the
rule, QMD, LFM3, and OpenAI-compatible backends, see
[Anchor Models and Evaluation](anchor-models-and-evaluation.md). It is a smoke test of the GGUF path — not a relevance benchmark and
not a default change. The rule backend remains the shipped default; the Phase 27
evidence for rule anchors is separate (see [Benchmarking](benchmarking.md#anchor-four-arm-evidence-gate-phase-27)).

## Environment

| Item | Value |
|------|-------|
| Date | 2026-12-04 |
| Host | macOS arm64 (Apple Silicon) |
| Interpreter | `.venv/bin/python`, Python 3.13.9 |
| Generator runtime | `llama-cpp-python 0.3.38` (Metal wheel index), `jinja2 3.1.6` |
| Model | `qmd-query-expansion-1.7B-q4_k_m.gguf` |
| Model source | [ModelScope mirror](https://modelscope.cn/models/forrestzhang/qmd-query-expansion-1.7B-gguf) (upstream: `tobil/qmd-query-expansion-1.7B-gguf` on Hugging Face) |
| Model size | 1,282,438,912 bytes |
| Model SHA-256 | `000dfb1c06efa6a049e9f64ba921c3740e2454f62abab6fa10e77bd30bb2bcc0` |

The project `.venv` previously had no `llama-cpp-python`; it was installed
with:

```bash
uv pip install --python .venv/bin/python \
  --index https://abetlen.github.io/llama-cpp-python/whl/metal \
  --index-strategy unsafe-best-match "llama-cpp-python>=0.3.35"
```

The selected wheel was `llama-cpp-python 0.3.38`, which satisfies the
`all` extra floor of `>=0.3.35`.

## What was exercised

1. **Generator** — `LocalGGUFGenerator.generate(PROMPT_TEMPLATE.format(query="machine learning"))`.
2. **Resolver** — `AnchorResolver.resolve("machine learning")` against a fresh
   SQLite database, then the same query again to exercise the `llm_cache`.
3. **CLI end-to-end** — a three-document collection indexed with `sif index update`,
   then `sif search query "anchor:machine learning" --no-refresh --json` with
   `SIF_ANCHOR_BACKEND=gguf` and `SIF_ANCHOR_MODEL_PATH` pointing at the model.

## Results

### Generator and resolver

| Step | Result |
|------|--------|
| First generation | 1.32 s, 10 anchor terms (e.g. `machine learning models`, `supervised learning algorithms`) |
| First `resolve` | `backend=gguf`, `generator_calls=1`, `cache_hits=0`, 1.27 s |
| Second `resolve` | `backend=gguf`, `generator_calls=0`, `cache_hits=1`, ~0 s |
| Cache | one `llm_cache` row, namespace `anchor::gguf::<model-stem>`, response is a JSON term list with a 30-day expiry |

### CLI search

Three indexed documents (machine learning, deep learning, sourdough):

| Query | Results |
|-------|---------|
| `lex:machine learning` | 1 result — Machine Learning (0.4359) |
| `anchor:machine learning` | 2 results — Machine Learning (0.6875), Deep Learning (0.3224) |
| Second `anchor:` run (cache hit) | 0.18 s; `--explain` prints `anchor: backend=gguf calls=0 hits=1 fallback=none` |

`--json` reports `route: "bm25_only"` and `scores.bm25_score`, and no embedding
model was loaded (the 1.3.2 `lex:`/`anchor:` zero-construction path).

## Defects found and fixed

The real run surfaced two issues that the mock-based suite could not:

1. **Empty stop sequence stopped generation immediately.** The model's chat
   template EOS token detokenizes to an empty string, so
   `Jinja2ChatFormatter` returned `stop=['']`; llama.cpp treats an empty stop
   sequence as satisfied at position 0 and returned no text. `LocalGGUFGenerator.generate`
   now drops empty stop strings and relies on the formatter's stop token IDs.
   Regression test: `test_local_generator_drops_empty_stop_sequences`.
2. **Markup tokens were parsed as anchor terms.** The model emits a
   `<think>...</think>` scratchpad; `parse_terms` kept `<think>` and
   `</think>` as terms. Tag-only tokens are now discarded.
   Regression test: `test_parse_terms_drops_markup_only_tokens`.

## GPU run on spark9

A second run used the same QMD model on an NVIDIA GB10 host (spark9) to verify
that the GGUF path actually offloads to the GPU.

| Item | Value |
|------|-------|
| Host | spark9, aarch64, NVIDIA GB10, driver 580.178.04 |
| CUDA | 13.0 (`/usr/local/cuda`), compute capability 12.1 |
| Interpreter | `.venv/bin/python`, Python 3.13.16 |
| Runtime | `llama-cpp-python 0.3.38` built from source with `CMAKE_ARGS="-DGGML_CUDA=on -DCMAKE_CUDA_ARCHITECTURES=121"` |
| Model | same `qmd-query-expansion-1.7B-q4_k_m.gguf` from the ModelScope mirror (SHA-256 `000dfb1c…`) |

Observed evidence:

- llama.cpp reports every layer on the GPU: layers 0–27 as `dev = CUDA0`, and
  `CUDA : ARCHS = 1210 ... BLACKWELL_NATIVE_FP4 = 1`; model load took 0.97 s.
- `LocalGGUFGenerator(..., n_gpu_layers=-1)` generated 9 terms in 1.11 s.
- `AnchorResolver` with `anchor_gpu_layers=-1`: first call 0.6 s with
  `generator_calls=1`; the second call was a cache hit (0 s, `cache_hits=1`).
- CLI `anchor:` with `SIF_ANCHOR_GPU_LAYERS=-1` reports
  `backend=gguf calls=1`; results are model-dependent (QMD's terms did not
  include "statistical learning", so a toy corpus matched fewer documents than
  the rule backend — this is not a ranking comparison).

Set the offload with:

```bash
export SIF_ANCHOR_GPU_LAYERS=-1
```

The project's `.venv` on spark9 now has a CUDA-enabled `llama-cpp-python`;
other installations need a CUDA or Metal build for this setting to have any
effect. See [Accelerators](accelerators.md) for the full CUDA/MPS/NPU matrix;
this run tested CUDA only. The full test suite on spark9 passed: 3,534 passed,
1 skipped (153.5 s).

## LFM3 on the same GPU host

LFM3 was downloaded from ModelScope into
`~/Models/LFM3-1.7B/LFM3-1.7B-Q4_K_M.gguf` and tested on the same spark9 GPU:

- Direct llama.cpp load: 1.01 s, layers (including the recurrent cache) on
  `CUDA0`, `ARCHS = 1210`.
- SIF `LocalGGUFGenerator` with the frozen anchor prompt: 1.6 s, but the model
  echoed the instructions ("We need to expand the query …") instead of emitting
  terms; `parse_terms` returned `[]`.

LFM3 therefore loads and generates, but does not follow SIF's anchor format.
Use the QMD query-expansion model for anchor generation.

## Limitations

- The QMD run used `hf_tobil_qmd-query-expansion-1.7B-q4_k_m.gguf`; LFM3 did not
  produce usable anchor terms under the frozen prompt (see above). Results are
  model-specific.
- `llama-cpp-python 0.3.35` cannot load `lfm3` (`unknown model architecture: 'lfm3'`);
  Phase 25 measured that `0.3.37` can. The `all` extra allows `>=0.3.35`, so pin
  `llama-cpp-python>=0.3.37` when using an LFM3 GGUF.
- The OpenAI-compatible generator path remains covered only by fake-transport
  tests; no real endpoint was exercised here.
- This is a single-query smoke test. It does not measure ranking quality, and
  the Phase 27 verdict stays `keep-default`: rule anchors are the shipped
  default, and the anchor arm remains opt-in.
- When using a generator, consider `SIF_ANCHOR_VOCAB_GUARD=1` to drop anchor
  terms that do not exist in the index vocabulary; it is off by default.
