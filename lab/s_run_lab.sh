#!/usr/bin/env bash
set -Eeuo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
case "${1:-test}" in
  test)
    node game/prismaTest.js
    exec python3 experiments/browser.py game ;;
  repair|targeted|functions|vision|run)
    # Both FreeToken checkpoints share a model ID. Check the actual mount.
    model=$(docker inspect -f '{{.State.Running}} {{range .Mounts}}{{if eq .Destination "/model"}}{{.Source}}{{end}}{{end}}' qwen4-betterq)
    [[ $model == 'true '*/nvidia-Qwen4-35B-A3B-NVFP4 ]] || {
      echo 'Start NVIDIA BetterQ with ../s_start_qwen4_betterQ.sh start first.' >&2
      exit 1
    }
    curl -fsS --max-time 5 http://127.0.0.1:28080/health >/dev/null
    exec python3 -u "experiments/$1.py" ;;
  --help|-h)
    echo 'Usage: ./s_run_lab.sh [test|repair|targeted|functions|vision|run]'
    echo 'test runs offline. Other modes require BetterQ and save a new run under runs/.'
    exit 0 ;;
  *) echo 'Unknown mode. Use --help.' >&2; exit 2 ;;
esac
