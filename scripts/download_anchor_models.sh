#!/usr/bin/env bash
# Download the optional GGUF anchor models used by SIF.
#
#   scripts/download_anchor_models.sh [qmd|lfm3|all] [base directory]
#
# Layout: <base>/qmd-query-expansion-1.7B/<file>
#         <base>/LFM3-1.7B/<file>
#
# QMD is mirrored on ModelScope (forrestzhang/qmd-query-expansion-1.7B-gguf),
# with the upstream Hugging Face repository as a fallback
# (tobil/qmd-query-expansion-1.7B-gguf).
# LFM3 is downloaded from ModelScope (LiquidAI/LFM3-1.7B-GGUF).
set -euo pipefail

MODEL="${1:-all}"
BASE="${2:-${SIF_ANCHOR_MODEL_DIR:-$HOME/Models}}"

QMD_SUBDIR="qmd-query-expansion-1.7B"
QMD_NAME="qmd-query-expansion-1.7B-q4_k_m.gguf"
QMD_URL="https://www.modelscope.cn/models/forrestzhang/qmd-query-expansion-1.7B-gguf/resolve/master/${QMD_NAME}"
QMD_FALLBACK_URL="https://huggingface.co/tobil/qmd-query-expansion-1.7B-gguf/resolve/main/${QMD_NAME}"
QMD_SHA="000dfb1c06efa6a049e9f64ba921c3740e2454f62abab6fa10e77bd30bb2bcc0"

LFM3_SUBDIR="LFM3-1.7B"
LFM3_NAME="LFM3-1.7B-Q4_K_M.gguf"
LFM3_URL="https://www.modelscope.cn/models/LiquidAI/LFM3-1.7B-GGUF/resolve/master/${LFM3_NAME}"
LFM3_SHA="3793e1e6e2266919d6e015287221b41100175a98eddaba92e111aed3b05c93c4"

sha256_of() {
  if command -v sha256sum >/dev/null 2>&1; then sha256sum "$1" | awk '{print $1}'
  else shasum -a 256 "$1" | awk '{print $1}'; fi
}

download() {
  local subdir="$1" name="$2" url="$3" expected="$4" fallback="${5:-}"
  local dir="$BASE/$subdir"
  local target="$dir/$name"
  mkdir -p "$dir"
  if [ -f "$target" ]; then
    echo "[skip] $target exists"
  else
    echo "[get ] $name"
    echo "       $url"
    if ! curl -fL --retry 3 --retry-delay 2 -C - -o "$target.part" "$url"; then
      if [ -n "$fallback" ]; then
        echo "[warn] primary URL failed; trying $fallback"
        curl -fL --retry 3 --retry-delay 2 -C - -o "$target.part" "$fallback"
      else
        exit 1
      fi
    fi
    mv "$target.part" "$target"
  fi
  local actual
  actual="$(sha256_of "$target")"
  if [ "$actual" != "$expected" ]; then
    echo "[fail] SHA-256 mismatch for $target" >&2
    echo "       expected $expected" >&2
    echo "       actual   $actual" >&2
    exit 1
  fi
  echo "[ok  ] $target"
}

case "$MODEL" in
  qmd) download "$QMD_SUBDIR" "$QMD_NAME" "$QMD_URL" "$QMD_SHA" "$QMD_FALLBACK_URL" ;;
  lfm3) download "$LFM3_SUBDIR" "$LFM3_NAME" "$LFM3_URL" "$LFM3_SHA" ;;
  all)
    download "$QMD_SUBDIR" "$QMD_NAME" "$QMD_URL" "$QMD_SHA" "$QMD_FALLBACK_URL"
    download "$LFM3_SUBDIR" "$LFM3_NAME" "$LFM3_URL" "$LFM3_SHA"
    ;;
  *)
    echo "usage: $0 [qmd|lfm3|all] [base directory]" >&2
    exit 2
    ;;
esac

cat <<EOF

Use with SIF:

  export SIF_ANCHOR_BACKEND=gguf
  export SIF_ANCHOR_MODEL_PATH="$BASE/$QMD_SUBDIR/$QMD_NAME"
  # or: export SIF_ANCHOR_MODEL_PATH="$BASE/$LFM3_SUBDIR/$LFM3_NAME"
  # optional CUDA offload: export SIF_ANCHOR_GPU_LAYERS=-1

LFM3 requires llama-cpp-python >= 0.3.37 and acceptance of the
LFM Open License v1.0. The QMD query-expansion model is the recommended
choice for SIF's anchor prompt.
EOF
