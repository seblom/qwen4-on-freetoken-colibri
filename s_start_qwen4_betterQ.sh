#!/usr/bin/env bash
set -Eeuo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
# NVIDIA: NVFP4 experts, BF16 linear layers, FP8 PLE. Context still requires validation.
export FT_LOG_PREFIX=qwen4-betterq-
exec ./s_start_qwen4_freetoken.sh "${1:---help}" \
  --container-name qwen4-betterq \
  --model-dir "$HOME/AI/freetoken/qwen4/nvidia-Qwen4-35B-A3B-NVFP4" \
  --context 135168 --moe-cache-size 128 --disable-moe-prefill-overlap 1 \
  "${@:2}"
