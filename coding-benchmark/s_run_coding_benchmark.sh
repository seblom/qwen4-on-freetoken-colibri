#!/usr/bin/env bash
set -Eeuo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
command -v python3 >/dev/null
command -v docker >/dev/null
if [[ ${1:-} == --help ]]; then
  echo 'Usage: s_run_coding_benchmark.sh [--quick|--full] [--profile qwen4|qwen3-coder|qwen4-colibri|qwen4-colibri-q5] [benchmark.py options]'
  python3 benchmark.py --help; exit
fi
mode=full
case "${1:-}" in --quick) mode=quick; shift;; --full) shift;; esac
profile=qwen4
if [[ ${1:-} == --profile ]]; then
  [[ $# -ge 2 ]] || { echo "Missing profile" >&2; exit 2; }
  profile=$2; shift 2
fi
case "$profile" in
  qwen4) defaults=() ;;
  qwen3-coder) defaults=(--base http://127.0.0.1:28081 --model Qwen3-Coder-30B-A3B-Instruct-Q5_K_M --container qwen3-coder-freetoken --thinking off --quantization "GGUF Q5_K_M (Unsloth, revisione b17cb02dd882d5b6ab62fc777ad2995f19668350)" --baseline-run qwen4-valid) ;;
  qwen4-colibri) defaults=(--base http://127.0.0.1:28082 --adapter colibri --thinking high --quantization "GGUF UD-Q4_K_XL (Unsloth)" --baseline-run qwen4-valid) ;;
  qwen4-colibri-q5) defaults=(--base http://127.0.0.1:28082 --adapter colibri --model Qwen4-35B-A3B-Colibri-UD-Q5_K_M --thinking high --thinking-tokens 16384 --max-tokens 16384 --quantization "GGUF UD-Q5_K_M (Unsloth)" --baseline-run qwen4-valid) ;;
  *) echo "Unknown profile: $profile" >&2; exit 2 ;;
esac
mkdir -p results reports runs
exec 9>runs/benchmark.lock
flock -n 9 || { echo 'Benchmark already running' >&2; exit 1; }
python3 private/reference.py
exec python3 -u benchmark.py --mode "$mode" "${defaults[@]}" "$@"
