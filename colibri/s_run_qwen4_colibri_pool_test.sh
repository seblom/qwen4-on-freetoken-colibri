#!/usr/bin/env bash
set -Eeuo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../coding-benchmark"
colibri=$(cd ../colibri && pwd)
baseline=${1:-qwen4-colibri-q5-high-132k}
exercise=${2:-P01}
trial=${3:-qwen4-colibri-q5-pool14-$(date +%Y%m%d-%H%M%S)}
python3 - "$baseline" "$exercise" <<'PY'
import json, sys
from pathlib import Path
run = json.loads((Path('runs') / sys.argv[1] / 'run.json').read_text())
assert any(a['id'] == sys.argv[2] and a['attempt'] == 1 for a in run['attempts']), 'Baseline exercise missing'
assert run['model']['id'] == 'Qwen4-35B-A3B-Colibri-UD-Q5_K_M'
PY
mkdir -p "$colibri/logs"
grep 'host pool, .*page-locked RAM' "$colibri/logs/server-q5.log" | tail -n 1 > "$colibri/logs/pool-test-baseline.txt" || true
if ! COLI_CUDA_CHAIN_POOL_GB=14 "$colibri/s_start_qwen4_colibri.sh" restart q5; then
  echo '14 GiB pool startup failed; restoring automatic configuration' >&2
  "$colibri/s_start_qwen4_colibri.sh" start q5
  exit 1
fi
grep 'host pool, .*page-locked RAM' "$colibri/logs/server-q5.log" | tail -n 1 > "$colibri/logs/pool-test-tuned.txt" || true
./s_run_coding_benchmark.sh --full --profile qwen4-colibri-q5 --exercise "$exercise" --retries 0 --timeout 1800 --run-id "$trial"
python3 benchmark.py --compare "$baseline" "$trial" --thinking high --compare-html "reports/comparison-$trial.html"
printf '\nPerformance comparison: %s/reports/comparison-%s.html\n' "$PWD" "$trial"
