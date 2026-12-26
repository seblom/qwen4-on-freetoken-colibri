#!/usr/bin/env bash
set -Eeuo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
root=$PWD
set -a
source "${FT_ENV_FILE:-./.env}"
set +a
served_model=${FT_SERVED_MODEL:-Qwen4-35B-A3B}
model_file=${FT_MODEL_FILE:-}
log_prefix=${FT_LOG_PREFIX:-}
usage() {
  local launcher=${FT_LAUNCHER_NAME:-${BASH_SOURCE[0]##*/}}
  printf 'Usage: %s {start|stop|restart|status|logs|check} [--context N] [--dry-run] [--PARAM value]\n' "$launcher"
  echo 'Options from .env.example ( --context is an alias for --context-size ):'
  awk -F= '/^[A-Z_]+=/ {gsub(/_/, "-", $1); print "  --" tolower($1)}' .env.example
}
action=${1:---help}; shift || true
case "$action" in -h|--help) usage; exit;; esac
dry=0
while (($#)); do
  case "$1" in --dry-run) dry=1; shift; continue;; --context) key=CONTEXT_SIZE;; --help) usage; exit;; --*) key=${1#--}; key=${key^^}; key=${key//-/_};; *) usage; exit 2;; esac
  [[ $# -ge 2 && $key =~ ^[A-Z_]+$ ]] && grep -q "^${key}=" .env.example || { echo "Invalid option: $1" >&2; exit 2; }
  printf -v "$key" '%s' "$2"; shift 2
 done
for dep in docker nvidia-smi curl python3 flock; do command -v "$dep" >/dev/null || { echo "Missing dependency: $dep" >&2; exit 1; }; done
mkdir -p logs cache/freetoken/benchbw config
exec 9>logs/start.lock
flock -n 9 || { echo 'Startup operation already in progress'; exit 1; }
owned() { [[ $(docker inspect -f '{{index .Config.Labels "project"}}' "${1:-$CONTAINER_NAME}" 2>/dev/null || :) == test-freetoken ]]; }
stop() { if docker inspect "$CONTAINER_NAME" >/dev/null 2>&1; then owned || { echo 'Container belongs to another project'; exit 1; }; docker stop -t 20 "$CONTAINER_NAME" >/dev/null; docker logs "$CONTAINER_NAME" >"logs/${log_prefix}last-server.log" 2>&1; docker rm "$CONTAINER_NAME" >/dev/null; fi; }
# Require the configured GPU budget, including memory used by non-Docker processes.
check_gpu() {
  local memory
  memory=$(nvidia-smi --query-gpu=memory.total,memory.free --format=csv,noheader,nounits) || return 1
  if ! python3 - "$MEMORY_RATIO" "$memory" <<'PYGPU'
import math, sys
ratio = float(sys.argv[1])
if not 0 < ratio <= 1:
    sys.exit("MEMORY_RATIO must be greater than zero and at most 1")
for row in sys.argv[2].splitlines():
    total, free = map(int, row.split(","))
    required = math.ceil(total * ratio)
    print(f"Free VRAM: {free} MiB, required budget: {required} MiB")
    if free < required:
        sys.exit("Insufficient VRAM. Check active GPU processes.")
if not sys.argv[2].strip():
    sys.exit("No GPU detected")
PYGPU
  then
    nvidia-smi --query-compute-apps=pid,process_name,used_memory --format=csv >&2 || true
    return 1
  fi
}

check() {
  check_gpu
  docker image inspect "$IMAGE" >/dev/null
  nvidia-smi --query-gpu=name,uuid,memory.free --format=csv
  docker run --rm --pull never --device=nvidia.com/gpu=all --entrypoint nvidia-smi "$IMAGE" -L
  free -h
  if [[ -n $model_file ]]; then
    [[ -s "$MODEL_DIR/$model_file" ]] || { echo "Missing checkpoint: $MODEL_DIR/$model_file" >&2; exit 1; }
    if [[ -n ${FT_MODEL_BYTES:-} && $(stat -c %s "$MODEL_DIR/$model_file") != "$FT_MODEL_BYTES" ]]; then
      echo "Unexpected checkpoint size" >&2; exit 1
    fi
    echo "GGUF checkpoint: $MODEL_DIR/$model_file"
    return
  fi
  python3 - "$MODEL_DIR" <<'PY'
import json, pathlib, sys
p=pathlib.Path(sys.argv[1])
for name in ('config.json', 'model.safetensors.index.json'):
    if not (p / name).is_file():
        sys.exit(f'Incomplete checkpoint: missing {p / name}')
c=json.loads((p/'config.json').read_text()); assert 'Qwen4MoeForConditionalGeneration' in c['architectures']
w=json.loads((p/'model.safetensors.index.json').read_text())['weight_map']
missing = sorted(f for f in set(w.values()) if not (p/f).is_file() or not (p/f).stat().st_size)
if missing:
    sys.exit(f'Incomplete checkpoint: missing or empty shards: {missing}')
assert 'vision_config' in c
print('Checkpoint:', p, c['architectures'])
PY
}
case "$action" in stop) stop; exit;; status) docker ps -a --filter "name=^/${CONTAINER_NAME}$"; if [[ $(docker inspect -f '{{.State.Running}}' "$CONTAINER_NAME" 2>/dev/null || :) == true ]]; then curl -fsS --max-time 5 "http://127.0.0.1:$PORT/v1/models"; else echo 'Container stopped or absent'; fi; exit;; logs) docker logs -f "$CONTAINER_NAME"; exit;; check) check; exit;; restart) if (( ! dry )); then stop; fi;; start) :;; *) usage; exit 2;; esac
args=(ft serve --model "/model${model_file:+/$model_file}" --served-model-name "$served_model" --host 0.0.0.0 --port "$PORT" --max-seq-len-override "$CONTEXT_SIZE" --max-running-requests "$MAX_RUNNING_REQUESTS" --moe-strategy "$MOE_STRATEGY" --moe-hybrid-max-fetch "$MOE_HYBRID_MAX_FETCH" --moe-cpu-threads "$MOE_CPU_THREADS" --memory-ratio "$MEMORY_RATIO" --max-prefill-length "$MAX_PREFILL_LENGTH" --max-output-tokens "$MAX_OUTPUT_TOKENS" --page-size "$PAGE_SIZE" --cache-type "$CACHE_TYPE" --expert-load "$EXPERT_LOAD" --kv-cache-dtype "$KV_CACHE_DTYPE" --indexer-kv-dtype "$INDEXER_KV_DTYPE" --nvfp4-backend "$NVFP4_BACKEND" --cuda-graph-max-bs "$CUDA_GRAPH_MAX_BS" --mm-encoder-weights "$MM_ENCODER_WEIGHTS" --mm-embed-cache-device "$MM_EMBED_CACHE_DEVICE" --image-min-tokens "$IMAGE_MIN_TOKENS" --image-max-tokens "$IMAGE_MAX_TOKENS" --ple-backend "$PLE_BACKEND" --enable-cache-report --enable-timings-report --decode-log-interval 32)
if [[ -n $model_file ]]; then args+=(--reasoning-parser off --tool-call-parser qwen3_coder); fi
[[ $QUANT_BACKEND == auto ]] || args+=(--quant-backend "$QUANT_BACKEND")
[[ -z $NUM_TOKENS || -z $NUM_PAGES ]] || { echo 'NUM_TOKENS and NUM_PAGES are mutually exclusive'; exit 2; }
if [[ -z $NUM_TOKENS && -z $NUM_PAGES ]]; then NUM_TOKENS=$(( (CONTEXT_SIZE + PAGE_SIZE - 1) / PAGE_SIZE * PAGE_SIZE + PAGE_SIZE )); fi
[[ -z $NUM_TOKENS ]] || args+=(--num-tokens "$NUM_TOKENS")
[[ -z $NUM_PAGES ]] || args+=(--num-pages "$NUM_PAGES")
if [[ $MOE_CACHE_AUTO == 1 ]]; then args+=(--moe-cache-auto); elif [[ -n $MOE_CACHE_RATE ]]; then args+=(--moe-cache-rate "$MOE_CACHE_RATE"); elif [[ -n $MOE_CACHE_SIZE ]]; then args+=(--moe-cache-size "$MOE_CACHE_SIZE"); fi
[[ -z $KV_RESERVE_TOKENS ]] || args+=(--kv-reserve-tokens "$KV_RESERVE_TOKENS")
[[ $MOE_PREFILL_HIT_D2D != 1 ]] || args+=(--moe-prefill-hit-d2d)
[[ $DISABLE_MOE_PREFILL_OVERLAP != 1 ]] || args+=(--disable-moe-prefill-overlap)
if [[ -n ${FT_EMBED_WEIGHTS:-} ]]; then
  args+=(--embed-weights "$FT_EMBED_WEIGHTS")
fi
extra_docker_args=()
if [[ -n $model_file ]]; then
  extra_docker_args=(-e TVM_FFI_CACHE_DIR=/root/.cache/freetoken/tvm-ffi -e MAX_JOBS=1 -e MALLOC_ARENA_MAX=2 -e MALLOC_TRIM_THRESHOLD_=65536 -e OMP_NUM_THREADS=1)
fi
cmd=(docker run -d --pull never --name "$CONTAINER_NAME" --label project=test-freetoken --device=nvidia.com/gpu=all --memory "$CONTAINER_MEMORY" --memory-swap "$CONTAINER_MEMORY" --shm-size 1g -p "$HOST_BIND:$PORT:$PORT" -e HF_HUB_OFFLINE=1 -e TRANSFORMERS_OFFLINE=1 "${extra_docker_args[@]}" -v "$MODEL_DIR:/model:ro" -v "$root/cache/freetoken:/root/.cache/freetoken" "$IMAGE" "${args[@]}")
printf '%q ' "${cmd[@]}"; echo
(( ! dry )) || exit 0
printf 'Configured context: %s tokens\n' "$CONTEXT_SIZE"
# Keep the original ID until all checks pass, then recreate the stopped container.
stopped_id=$(docker ps -a --no-trunc --filter "name=^/${CONTAINER_NAME}$" --format '{{.ID}}')
if [[ -n $stopped_id ]]; then
  owned "$stopped_id" || { echo 'Container belongs to another project'; exit 1; }
  case $(docker inspect -f '{{.State.Status}}' "$stopped_id") in
    exited|created) echo 'Stopped container found; recreating with the current configuration';;
    *) echo 'Container already exists; use restart or stop'; exit 1;;
  esac
fi
other=$(docker ps --filter label=project=test-freetoken --format '{{.Names}}')
if [[ -n $other ]]; then
  echo "Another FreeToken project container is running: $other. Stop it first." >&2
  exit 1
fi
check
python3 - "$PORT" <<'PY'
import socket,sys
with socket.socket() as s:
    s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
    s.bind(('0.0.0.0',int(sys.argv[1])))
PY
if [[ -n $stopped_id ]]; then
  docker logs "$CONTAINER_NAME" >"logs/${log_prefix}last-server.log" 2>&1
  docker rm "$CONTAINER_NAME" >/dev/null
fi
stamp=$(date +%Y%m%d-%H%M%S); log="logs/server-$stamp.log"
printf '%q ' "${cmd[@]}" >"logs/config-$stamp.txt"
swap0=$(awk '/SwapTotal:/{t=$2}/SwapFree:/{print int((t-$2)/1024)}' /proc/meminfo)
ssd_swap0=$(awk 'NR>1 && $1 !~ /zram/ {used+=$4} END{print used+0}' /proc/swaps)
failed() { docker logs "$CONTAINER_NAME" >"$log" 2>&1 || true; docker stop -t 10 "$CONTAINER_NAME" >/dev/null 2>&1 || true; echo "Startup interrupted. Log: $log" >&2; }
trap 'failed; exit 1' ERR
trap 'failed; exit 130' INT TERM
"${cmd[@]}"
start=$SECONDS
while :; do
  docker logs "$CONTAINER_NAME" >"$log" 2>&1
  [[ $(docker inspect -f '{{.State.Running}}' "$CONTAINER_NAME") == true ]]
  swap_now=$(awk '/SwapTotal:/{t=$2}/SwapFree:/{print int((t-$2)/1024)}' /proc/meminfo)
  temp=$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader,nounits | awk 'NR==1{print int($1)}')
  (( swap_now - swap0 <= MAX_SWAP_GROWTH_MIB )) || { echo "Swap growth: $((swap_now-swap0)) MiB (limit $MAX_SWAP_GROWTH_MIB MiB)" >&2; false; }
  (( temp < MAX_GPU_TEMP )) || { echo "GPU temperature: $temp °C (limit $MAX_GPU_TEMP °C)" >&2; false; }
  ssd_swap=$(awk 'NR>1 && $1 !~ /zram/ {used+=$4} END{print used+0}' /proc/swaps)
  (( ssd_swap <= ssd_swap0 )) || { echo 'SSD swap increased during startup' >&2; false; }
  ram=$(awk '/MemAvailable:/{print int($2/1024)}' /proc/meminfo)
  (( ram >= MIN_RAM_MIB )) || { echo "Available RAM: $ram MiB (minimum $MIN_RAM_MIB MiB)" >&2; false; }
  (( SECONDS-start < START_TIMEOUT )) || { echo "Startup timeout: $START_TIMEOUT s" >&2; false; }
  if curl -fsS --max-time 3 "http://127.0.0.1:$PORT/health" >"logs/${log_prefix}health.json" 2>/dev/null && python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); assert d.get("status") == "ok" and d.get("maintenance") == "serving"' "logs/${log_prefix}health.json" 2>/dev/null; then
    curl -fsS --max-time 5 "http://127.0.0.1:$PORT/v1/models" >"logs/${log_prefix}models.json"; break
  fi
  if grep -q "Backend supervisor:" "$log"; then false; fi
  sleep 3
done
python3 lib/query_client.py --port "$PORT" --query 'Reply with OK only.' --max-tokens 16 --timeout 120
printf '%s\n' "$((SECONDS-start))" >"logs/${log_prefix}load-seconds.txt"
docker logs "$CONTAINER_NAME" >"$log" 2>&1
trap - ERR INT TERM
echo "API ready: http://$HOST_BIND:$PORT"
