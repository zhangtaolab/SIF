# Accelerators: CUDA, MPS, and NPU/XPU

SIF uses two different acceleration stacks. Keep them separate:

- **torch** — embeddings (`sentence_transformers`/`modelscope`) and the
  cross-encoder reranker.
- **llama.cpp** — GGUF embedding/reranking and the experimental GGUF anchor
  generator (QMD or LFM3).

## Support matrix

| Workload | CUDA (NVIDIA) | Metal (Apple Silicon) | Intel XPU | Apple ANE / other NPU | CPU |
|----------|---------------|-----------------------|-----------|------------------------|-----|
| Embeddings / reranker (torch) | Yes | Yes (MPS) | Yes, with an XPU-enabled torch build | No | Yes |
| GGUF embedding / reranker (llama.cpp) | Yes (CUDA build) | Yes (Metal build) | No | No | Yes |
| Anchor GGUF (QMD / LFM3) | Yes (CUDA build) | Yes (Metal build) | No | No | Yes (slower) |

torch picks its device automatically at model load, in this order:
**CUDA → Intel XPU → Apple MPS → CPU**. There is no device setting.

MPS and Metal are different paths: MPS accelerates torch models; GGUF models
use llama.cpp's own Metal backend. Apple's Neural Engine (ANE) is not used.

## Recommended anchor model: QMD

QMD query-expansion 1.7B is the recommended anchor generator. It is a
query-expansion model (unlike LFM3, which is a general instruct model) and it
produced usable terms with the default 64-token budget on the GB10 test.
`rules` remains the zero-model default; QMD is an explicit opt-in.

Mirror: [forrestzhang/qmd-query-expansion-1.7B-gguf](https://modelscope.cn/models/forrestzhang/qmd-query-expansion-1.7B-gguf)
(upstream: [tobil/qmd-query-expansion-1.7B-gguf](https://huggingface.co/tobil/qmd-query-expansion-1.7B-gguf)).

```bash
scripts/download_anchor_models.sh qmd ~/Models
export SIF_ANCHOR_BACKEND=gguf
export SIF_ANCHOR_MODEL_PATH="$HOME/Models/qmd-query-expansion-1.7B/qmd-query-expansion-1.7B-q4_k_m.gguf"
```

## NVIDIA CUDA

Build or install a CUDA-enabled `llama-cpp-python`, then offload the anchor
model:

```bash
export PATH=/usr/local/cuda/bin:$PATH
export CMAKE_ARGS="-DGGML_CUDA=on -DCMAKE_CUDA_ARCHITECTURES=native"
uv pip install --python .venv/bin/python --no-binary llama-cpp-python "llama-cpp-python>=0.3.37"
export SIF_ANCHOR_GPU_LAYERS=-1
```

On a GB10 (compute capability 12.1) the tested build used
`-DCMAKE_CUDA_ARCHITECTURES=121`; `native` also works when the build host has
the same GPU. llama.cpp reports each layer as `dev = CUDA0` when offload is
active. The same CUDA build serves GGUF embedding/reranking via
`SIF_N_GPU_LAYERS`.

## Apple Metal / MPS

- **torch models** (embeddings, cross-encoder reranker): the macOS wheel
  includes MPS; no flag is needed.
- **GGUF models** (anchor, GGUF embedding/reranker): use a Metal-enabled
  `llama-cpp-python` build, then set `SIF_ANCHOR_GPU_LAYERS=-1` (anchor) or
  `SIF_N_GPU_LAYERS=-1` (GGUF embedding/reranker). This is llama.cpp Metal, not
  torch MPS.

```bash
CMAKE_ARGS="-DGGML_METAL=on" uv pip install --python .venv/bin/python \
  --no-binary llama-cpp-python "llama-cpp-python>=0.3.37"
export SIF_ANCHOR_GPU_LAYERS=-1
```

## Intel XPU / NPU

Intel XPU is supported for **torch** models only, and only when torch itself is
an XPU-enabled build; the standard wheel does not provide it. The auto-selector
picks XPU after CUDA and before MPS.

The GGUF stack (including the anchor generator) has no XPU or NPU backend. On
an XPU/NPU-only host, run the anchor model on CPU
(`SIF_ANCHOR_GPU_LAYERS=0`) or use the remote `openai` anchor backend if
egress is acceptable. Apple ANE and other NPUs are not used by any SIF path.

## CPU

Both stacks run on CPU with no flags:

- torch: selected automatically when no accelerator is available.
- llama.cpp: `SIF_N_GPU_LAYERS=0` / `SIF_ANCHOR_GPU_LAYERS=0` (defaults).

CPU anchor generation is slower (about 1.4 s warm for QMD on the tested host)
and showed occasional empty or corrupted terms in the benchmark; use GPU for
the anchor model when possible.

## Tested status

| Path | Status |
|------|--------|
| Anchor QMD on NVIDIA GB10 (CUDA 13, sm_121) | Tested: 0-27 layers on `CUDA0`, 0.32 s warm, 7.9 terms |
| Anchor LFM3 on NVIDIA GB10 | Loads, but the frozen anchor prompt yields no usable terms; not recommended |
| Anchor QMD on Apple Metal | Not re-tested in this validation; llama.cpp Metal offload is the supported path |
| Anchor on Intel XPU / NPU | Not supported by llama.cpp; torch XPU covers embeddings/reranker only |
| Embeddings/reranker on CUDA/MPS/XPU | Covered by the torch auto-selector; XPU requires an XPU-enabled torch build |
