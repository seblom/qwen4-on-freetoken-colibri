#!/usr/bin/env bash
set -Eeuo pipefail

# Use the tested Q5 memory budget and the bundled Colibri launcher.
export COLI_CONTEXT=132000
export COLI_MAX_OUTPUT=16384
export COLI_CUDA_CHAIN_POOL_GB=9
export COLI_PORT=28082
export COLI_RAM_GB=20
export COLI_VRAM_GB=6.2
export Q38_MTP=0
action=${1:-help}
case "$action" in
  start|restart)
    # Check for other project containers before starting Colibri.

    active=$(docker ps --filter label=project=test-freetoken --format '{{.Names}}')
    if [[ -n $active ]]; then
      echo "FreeToken is running: $active" >&2
      exit 1
    fi
    if [[ $action == start ]]; then
      free=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits)
      if (( free < 6800 )); then
        echo "Insufficient free VRAM: $free MiB" >&2
        exit 1
      fi
    fi ;;
  help|-h|--help)
    echo 'Usage: s_start_qwen4_colibri_q5.sh {start|stop|restart|status|plan|logs|dry-run}'
    echo 'Q5_K_M, 132000 tokens, output 16384, 9 GiB cache, localhost:28082'
    exit 0 ;;
  stop|status|plan|logs|dry-run) ;;
  *) exit 2 ;;
esac
exec "$(dirname -- "${BASH_SOURCE[0]}")/colibri/s_start_qwen4_colibri.sh" "$action" q5
