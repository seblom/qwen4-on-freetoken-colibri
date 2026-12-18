#!/usr/bin/env bash
set -Eeuo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
coli=${COLI_BIN:-$HOME/colibri/c/coli}
port=${COLI_PORT:-28082}
context=${COLI_CONTEXT:-132000}
max_output=${COLI_MAX_OUTPUT:-}
ram=${COLI_RAM_GB:-25}
vram=${COLI_VRAM_GB:-6.2}
chain_rows=${COLI_CUDA_CHAIN_ROWS:-64}
chain_segment=${COLI_CUDA_CHAIN_LAYERWISE_ROWS:-64}
chain_stage=${COLI_CUDA_CHAIN_PROMPT_STAGE_MB:-128}
mtp=${Q38_MTP:-0}
pool_gb=${COLI_CUDA_CHAIN_POOL_GB:-}
pool_env=()
if [[ -n "$pool_gb" ]]; then pool_env=(--setenv=COLI_CUDA_CHAIN_POOL_GB="$pool_gb"); fi
unit="qwen4-colibri-$port.service"
action=${1:-help}
variant=${2:-q4}
case "$variant" in
  q4) max_output=${max_output:-8192}; model_dir="$PWD/models/qwen4-35b"; model_id=Qwen4-35B-A3B-Colibri-UD-Q4_K_XL ;;
  q5) max_output=${max_output:-16384}; model_dir="$PWD/models/qwen4-35b-q5.colibri"; model_id=Qwen4-35B-A3B-Colibri-UD-Q5_K_M ;;
  *) echo "Unknown variant: $variant" >&2; exit 2 ;;
esac
mkdir -p logs
base="http://127.0.0.1:$port"
plan_args=(--model "$model_dir" --ctx "$context" --gpu 0 --ram "$ram" --vram "$vram" --policy quality)
serve_args=("${plan_args[@]}" --auto-tier --no-tune-profile --host 127.0.0.1 --port "$port" --model-id "$model_id" --effort high --think --temp 0 --topp 1 --ngen "$max_output" --kv-slots 1 --max-queue 1)
stop() {
  if systemctl --user is-active --quiet "$unit"; then systemctl --user stop "$unit"; else "$coli" stop --port "$port"; fi
}
case "$action" in
  help|--help|-h) echo 'Usage: s_start_qwen4_colibri.sh {start|stop|restart|status|plan|logs|dry-run} [q4|q5]'; exit ;;
  stop) stop; exit ;;
  status) curl -fsS --max-time 5 "$base/health"; echo; curl -fsS --max-time 5 "$base/v1/models"; echo; exit ;;
  logs) tail -f "logs/server-$variant.log"; exit ;;
  plan) "$coli" plan "${plan_args[@]}"; exit ;;
  dry-run) printf '%q ' "$coli" serve "${serve_args[@]}"; echo; exit ;;
  restart) stop ;;
  start) : ;;
  *) echo "Unknown action: $action" >&2; exit 2 ;;
esac
[[ -x "$coli" && -d "$model_dir" ]] || { echo "Missing Colibri executable or checkpoint: $model_dir" >&2; exit 1; }
if curl -sS --max-time 2 "$base/health" >/dev/null 2>&1; then
  echo "Port $port already in use: stop the server before starting" >&2; exit 1
fi
"$coli" plan "${plan_args[@]}" --json >"logs/plan-$variant.json"
"$coli" plan "${plan_args[@]}"
log="logs/server-$variant.log"
if [[ -f $log ]]; then cp "$log" "logs/server-$variant-$(date +%Y%m%d-%H%M%S).log"; fi
printf '%q ' env "COLI_CUDA_CHAIN_ROWS=$chain_rows" "COLI_CUDA_CHAIN_LAYERWISE_ROWS=$chain_segment" "COLI_CUDA_CHAIN_PROMPT_STAGE_MB=$chain_stage" "COLI_CUDA_CHAIN_POOL_GB=$pool_gb" "Q38_MTP=$mtp" "$coli" serve "${serve_args[@]}" >"logs/command-$variant.txt"; echo >>"logs/command-$variant.txt"
ssd_swap() { awk 'NR>1 && $1 !~ /zram/ {used+=$4} END{print used+0}' /proc/swaps; }
swap_mib() { awk '/SwapTotal:/{t=$2}/SwapFree:/{print int((t-$2)/1024)}' /proc/meminfo; }
swap0=$(swap_mib); ssd0=$(ssd_swap)
systemd-run --user --unit="$unit" --collect --property="WorkingDirectory=$PWD" \
  --property="StandardOutput=append:$PWD/$log" --property="StandardError=append:$PWD/$log" \
  --property=MemoryMax=26G --property=MemorySwapMax=0 \
  --setenv=COLI_CUDA_CHAIN_ROWS="$chain_rows" --setenv=COLI_CUDA_CHAIN_LAYERWISE_ROWS="$chain_segment" \
  --setenv=COLI_CUDA_CHAIN_PROMPT_STAGE_MB="$chain_stage" --setenv=Q38_MTP="$mtp" "${pool_env[@]}" \
  "$coli" serve "${serve_args[@]}"
failed() { stop || true; echo "Startup interrupted. Log: $log" >&2; }
trap 'failed; exit 1' ERR
trap 'failed; exit 130' INT TERM
start=$SECONDS
while :; do
  systemctl --user is-active --quiet "$unit"
  available=$(awk '/MemAvailable:/{print int($2/1024)}' /proc/meminfo)
  swap_now=$(swap_mib); ssd_now=$(ssd_swap)
  temp=$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader,nounits | awk 'NR==1{print int($1)}')
  (( available >= 2048 && swap_now-swap0 <= 1024 && ssd_now <= ssd0 && temp < 85 && SECONDS-start < 1800 ))
  if curl -fsS --max-time 3 "$base/health" >"logs/health-$variant.json" 2>/dev/null && python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); assert d["status"]=="ok" and d.get("context_tokens")==int(sys.argv[2])' "logs/health-$variant.json" "$context"; then
    curl -fsS --max-time 5 "$base/v1/models" >"logs/models-$variant.json"
    break
  fi
  sleep 3
done
trap - ERR INT TERM
printf 'API ready: %s/v1, context %s, model %s\n' "$base" "$context" "$model_id"
