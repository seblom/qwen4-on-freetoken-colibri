#!/usr/bin/env bash
set -Eeuo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
# Keep input embeddings in host RAM to fit the 135168-token context.
export FT_EMBED_WEIGHTS=host
export FT_LAUNCHER_NAME=${BASH_SOURCE[0]##*/}
export FT_LOG_PREFIX=qwen4-betterq-
exec ./s_start_qwen4_freetoken.sh "${1:---help}" \
  --container-name qwen4-betterq \
  --model-dir "$HOME/AI/freetoken/qwen4/nvidia-Qwen4-35B-A3B-NVFP4" \
  --context 135168 --moe-cache-size 256 --disable-moe-prefill-overlap 1 \
  "${@:2}"
