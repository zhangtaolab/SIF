#!/usr/bin/env bash
# Download the optional GGUF anchor models used by SIF.
#
#   scripts/download_anchor_models.sh [qmd|lfm3|all] [destination]
#
# QMD is published on Hugging Face (tobil/qmd-query-expansion-1.7B-gguf);
# no ModelScope mirror exists at the time of writing.
# LFM3 is downloaded from ModelScope (LiquidAI/LFM3-1.7B-GGUF).
set -euo pipefail

MODEL="${1:-all}"
DEST="${2:-${SIF_ANCHOR_MODEL_DIR:-$HOME/models}}"

QMD_NAME="qmd-query-expansion-1.7B-q4_k_m.gguf"
QMD_URL="https://huggingface.co/tobil/qmd-query-expansion-1.7B-gguf/resolve/main/${QMD_NAME}"
QMD_SHA="000dfb1c06efa6a049e9f64ba921c3740e2454f62abab6fa10e77bd30bb2bcc0"

LFM3_NAME="LFM3-1.7B-Q4_K_M.gguf"
LFM3_URL="https://www.modelscope.cn/models/LiquidAI/LFM3-1.7B-GGUF/resolve/master/${LFM3_NAME}"
LFM3_SHA="3793e1e6e2266919d6e015287221b41100175a98eddaba92e111aed3b05c93c4"

sha256_of() {
  if command -v sha256sum >/dev/null 2>&1; then sha256sum "$1" | awk '{print $1}'
  else shasum -a 256 "$1" | awk '{print $1}'; fi
}

download() {
  local name="$1" url="$2" expected="$3" target="$DEST/$1"
  mkdir -p "$DEST"
  if [ -f "$target" ]; then
    echo "[skip] $target exists"
  else
    echo "[get ] $name"
    echo "       $url"
    curl -fL --retry 3 --retry-delay 2 -C - -o "$target.part" "$url"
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
  qmd) download "$QMD_NAME" "$QMD_URL" "$QMD_SHA" ;;
  lfm3) download "$LFM3_NAME" "$LFM3_URL" "$LFM3_SHA" ;;
  all)
    download "$QMD_NAME" "$QMD_URL" "$QMD_SHA"
    download "$LFM3_NAME" "$LFM3_URL" "$LFM3_SHA"
    ;;
  *)
    echo "usage: $0 [qmd|lfm3|all] [destination]" >&2
    exit 2
    ;;
esac

cat <<EOF

Use with SIF:

  export SIF_ANCHOR_BACKEND=gguf
  export SIF_ANCHOR_MODEL_PATH="$DEST/$QMD_NAME"
  # or: export SIF_ANCHOR_MODEL_PATH="$DEST/$LFM3_NAME"
  # optional CUDA offload: export SIF_ANCHOR_GPU_LAYERS=-1

LFM3 requires llama-cpp-python >= 0.3.37 and acceptance of the
LFM Open License v1.0.
EOF
