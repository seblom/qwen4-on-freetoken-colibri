#!/usr/bin/env bash
set -Eeuo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../coding-benchmark"
run_id=${1:-qwen4-colibri-q5-$(date +%Y%m%d-%H%M%S)}
./s_run_coding_benchmark.sh --full --profile qwen4-colibri-q5 --timeout 1800 --run-id "$run_id" --resume
python3 benchmark.py --compare qwen4-valid qwen4-colibri-q4-high-132k "$run_id" --thinking high --compare-html "reports/comparison-$run_id.html"
printf '\nReport: %s/runs/%s/benchmark_report.html\nComparison: %s/reports/comparison-%s.html\n' "$PWD" "$run_id" "$PWD" "$run_id"
