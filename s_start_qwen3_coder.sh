#!/usr/bin/env bash
set -Eeuo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
# Unsloth Q5_K_M, revision b17cb02dd882d5b6ab62fc777ad2995f19668350.
export FT_SERVED_MODEL=Qwen3-Coder-30B-A3B-Instruct-Q5_K_M
export FT_LOG_PREFIX=qwen3-coder-
export FT_MODEL_BYTES=21725584544
export FT_MODEL_FILE=Qwen3-Coder-30B-A3B-Instruct-Q5_K_M.gguf
model_dir="$HOME/AI/freetoken/qwen3-coder/unsloth-Qwen3-Coder-30B-A3B-Instruct-GGUF"
if [[ ${1:-} == prepare ]]; then
  mkdir -p cache/freetoken/tvm-ffi
  [[ $(stat -c %s "$model_dir/$FT_MODEL_FILE") == "$FT_MODEL_BYTES" ]]
  docker run --rm --pull never --name qwen3-coder-kernel-build \
    --device=nvidia.com/gpu=all --memory 24g --memory-swap 24g \
    -e MAX_JOBS=4 -e TVM_FFI_CACHE_DIR=/root/.cache/freetoken/tvm-ffi \
    -v "$PWD/cache/freetoken:/root/.cache/freetoken" \
    --entrypoint /opt/freetoken-venv/bin/python freetoken:qwen4-cuda13 \
    -u -c 'from freetoken.kernel import ggml; ggml._module(); print("GGML CUDA kernel ready", flush=True)'
  exec docker run --rm --pull never --name qwen3-coder-profile \
    --device=nvidia.com/gpu=all --memory 24g --memory-swap 24g \
    -v "$PWD/cache/freetoken:/root/.cache/freetoken" -v "$model_dir:/model:ro" \
    -e TVM_FFI_CACHE_DIR=/root/.cache/freetoken/tvm-ffi -e MAX_JOBS=1 \
    freetoken:qwen4-cuda13 ft bench bw --model "/model/$FT_MODEL_FILE" --cpu-threads 8
fi
exec ./s_start_qwen4_freetoken.sh "${1:---help}" \
  --container-name qwen3-coder-freetoken --port 28081 \
  --model-dir "$model_dir" \
  --context 102400 --kv-cache-dtype fp8_per_token_head --indexer-kv-dtype auto \
  --moe-cache-size 192 --disable-moe-prefill-overlap 1 --max-prefill-length 256 \
  --moe-cpu-threads 8 --max-output-tokens 4096 --max-swap-growth-mib 1024 \
  "${@:2}"
