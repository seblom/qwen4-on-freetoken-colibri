#!/usr/bin/env bash
set -Eeuo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/coding-benchmark"

case "${1:-}" in
  --help|-h)
    echo 'Usage: s_bench_qwen4_betterQ.sh [--quick|--full] [--resume ID]'
    echo 'Default: 50 high-reasoning exercises. To resume a quick run use --quick --resume ID.'
    exit 0 ;;
esac
mode=full
case "${1:-}" in
  --quick|--full) mode=${1#--}; shift ;;
esac
id="betterq-$mode-$(date +%Y%m%d-%H%M%S)"
resume=()
if [[ $# == 2 && $1 == --resume && $2 == betterq-"$mode"-* && $2 =~ ^[a-zA-Z0-9_-]+$ && -f runs/$2/run.json ]]; then
  id=$2
  resume=(--resume)
elif (( $# )); then
  echo 'Invalid arguments or ID. Use --help.' >&2
  exit 2
fi
model_dir="$HOME/AI/freetoken/qwen4/nvidia-Qwen4-35B-A3B-NVFP4"
mounted=$(docker inspect -f '{{.State.Running}} {{range .Mounts}}{{if eq .Destination "/model"}}{{.Source}}{{end}}{{end}}' qwen4-betterq)
[[ $mounted == "true $model_dir" ]] || { echo 'NVIDIA BetterQ is not running.' >&2; exit 1; }

echo "Run $id | report runs/$id/benchmark_report.html"
./s_run_coding_benchmark.sh "--$mode" --profile qwen4 --run-id "$id" "${resume[@]}" \
  --container qwen4-betterq --model Qwen4-35B-A3B --thinking high \
  --thinking-tokens 8192 --temperature 0 --top-p 1 --retries 2 \
  --baseline-run qwen4-valid --quantization 'NVIDIA NVFP4 experts / BF16 dense / FP8 PLE' |
  python3 -u betterq_progress.py "$id" | tee -a "runs/$id-progress.log"
