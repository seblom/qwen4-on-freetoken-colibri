#!/usr/bin/env bash
set -Eeuo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"

# ============================================================
# FreeToken + Qwen3-30B-A3B
# HP Omen / RTX 5070 Laptop 8 GB / 32 GB RAM
# ============================================================

IMAGE="freetoken:cuda13"
#MODEL="Qwen/Qwen3-30B-A3B"
MODEL="nvidia/Qwen3.6-35B-A3B-NVFP4"
#MODEL="oakmindai/Qwen3.6-35B-A3B-NVFP4-FTW"
PORT="1919"

BASE="$HOME/AI/freetoken"
FT_CACHE="$BASE/cache"
HF_CACHE="$BASE/huggingface"
LOGDIR="$BASE/logs"

DATE="$(date +%Y%m%d-%H%M%S)"
SERVER_LOG="$LOGDIR/qwen30b-server-$DATE.log"
BENCH_LOG="$LOGDIR/qwen30b-bench-$DATE.log"

CONTAINER="freetoken-qwen35b-nvfp4"

mkdir -p "$FT_CACHE" "$HF_CACHE" "$LOGDIR" logs

usage() { echo 'Usage: s_start_qwen30B.sh {start|stop|restart|status|logs|check}'; }
owned() {
    [[ $(docker inspect -f '{{.Config.Image}}' "$CONTAINER") == "$IMAGE" &&
       $(docker inspect -f '{{join .Config.Cmd " "}}' "$CONTAINER") == "ft serve --model $MODEL --host 0.0.0.0 --port $PORT "* ]]
}
stop() {
    if docker inspect "$CONTAINER" >/dev/null 2>&1; then
        owned || { echo 'Container belongs to another project' >&2; exit 1; }
        docker stop -t 20 "$CONTAINER" >/dev/null
        docker logs "$CONTAINER" >"$SERVER_LOG" 2>&1
        docker rm "$CONTAINER" >/dev/null
    fi
}
action=${1:-start}
case "$action" in
    help|--help|-h) usage; exit;;
    status) docker ps -a --filter "name=^/${CONTAINER}$"; if [[ $(docker inspect -f '{{.State.Running}}' "$CONTAINER" 2>/dev/null || :) == true ]]; then curl -fsS --max-time 5 "http://127.0.0.1:$PORT/v1/models"; else echo 'Container stopped or absent'; fi; exit;;
    logs) docker logs -f "$CONTAINER"; exit;;
    start|stop|restart|check) :;;
    *) usage; exit 2;;
esac
exec 9>logs/start.lock
flock -n 9 || { echo 'Operation already in progress' >&2; exit 1; }
if [[ $action == stop ]]; then stop; exit; fi
if [[ $action == restart ]]; then stop; fi
if [[ $action != check ]]; then
    other=$(docker ps --filter label=project=test-freetoken --format '{{.Names}}' | awk -v target="$CONTAINER" '$0 != target')
    if [[ -n $other ]]; then
        echo "Another FreeToken project container is running: $other. Stop it first." >&2
        exit 1
    fi
fi

echo
echo "============================================================"
echo " FREETOKEN + $MODEL"
echo " $(date --iso-8601=seconds)"
echo "============================================================"
echo

echo "== Host =="
free -h
echo
nvidia-smi
echo

# ------------------------------------------------------------
# Check image
# ------------------------------------------------------------

if ! docker image inspect "$IMAGE" >/dev/null 2>&1; then
    echo "ERROR: Docker image $IMAGE not found."
    exit 1
fi

echo
echo "== FreeToken =="
docker run --rm --gpus all "$IMAGE" ft --version
if [[ $action == check ]]; then exit; fi

# ------------------------------------------------------------
# Remove an existing stopped container
# ------------------------------------------------------------

if docker inspect "$CONTAINER" >/dev/null 2>&1; then
    owned || { echo 'Container belongs to another project' >&2; exit 1; }
    case $(docker inspect -f '{{.State.Status}}' "$CONTAINER") in
        exited|created) stop;;
        *) echo 'Container already exists; use restart or stop' >&2; exit 1;;
    esac
fi


# ------------------------------------------------------------
# Start server
# ------------------------------------------------------------

echo
echo "============================================================"
echo " STARTING $MODEL"
echo "============================================================"
echo
echo "The model must be present in the local cache."
echo "The Hugging Face cache is persistent:"
echo "  $HF_CACHE"
echo

swap0=$(awk '/SwapTotal:/{t=$2}/SwapFree:/{print int((t-$2)/1024)}' /proc/meminfo)
ssd0=$(awk 'NR>1 && $1 !~ /zram/ {used+=$4} END{print used+0}' /proc/swaps)

docker run -d \
    --pull never \
    --name "$CONTAINER" \
    --label project=test-freetoken \
    --gpus all \
    --ipc=host \
    --cpus="6.0" \
    --memory="20g" \
    --memory-swap="20g" \
    -p "127.0.0.1:$PORT:$PORT" \
    -e HF_HUB_OFFLINE=1 -e TRANSFORMERS_OFFLINE=1 \
    -v "$FT_CACHE:/root/.cache/freetoken" \
    -v "$HF_CACHE:/root/.cache/huggingface" \
    "$IMAGE" \
    ft serve \
       --model "$MODEL" \
       --host 0.0.0.0 \
       --port "$PORT" \
       --max-running-requests 1 \
       --expert-load serial \
       --moe-strategy auto \
       --moe-cache-auto \
       --kv-reserve-tokens 8192



echo
echo "Container started: $CONTAINER"
failed() { docker logs "$CONTAINER" >"$SERVER_LOG" 2>&1 || true; docker stop -t 10 "$CONTAINER" >/dev/null 2>&1 || true; echo "Startup interrupted. Log: $SERVER_LOG" >&2; }
trap 'failed; exit 1' ERR
trap 'failed; exit 130' INT TERM

# ------------------------------------------------------------
# Monitor loading
# ------------------------------------------------------------

echo
echo "============================================================"
echo " WAITING FOR SERVER"
echo "============================================================"

START=$(date +%s)
TIMEOUT=3600

while true; do

    if ! docker ps --format '{{.Names}}' | grep -qx "$CONTAINER"; then
        echo
        echo "ERROR: container exited."
        echo
        docker logs "$CONTAINER" | tee "$SERVER_LOG"
        exit 1
    fi

    # Update the log during startup
    docker logs "$CONTAINER" >"$SERVER_LOG" 2>&1 || true
    ram=$(awk '/MemAvailable:/{print int($2/1024)}' /proc/meminfo)
    swap_now=$(awk '/SwapTotal:/{t=$2}/SwapFree:/{print int((t-$2)/1024)}' /proc/meminfo)
    ssd_now=$(awk 'NR>1 && $1 !~ /zram/ {used+=$4} END{print used+0}' /proc/swaps)
    temp=$(nvidia-smi --query-gpu=temperature.gpu --format=csv,noheader,nounits | awk 'NR==1{print int($1)}')
    if (( ram < 2048 || swap_now-swap0 > 1024 || ssd_now > ssd0 || temp >= 85 )); then
        echo "Startup resource limit reached: RAM ${ram} MiB, swap growth $((swap_now-swap0)) MiB, GPU ${temp} °C" >&2
        failed
        exit 1
    fi

    if curl -fsS --max-time 5 \
        "http://127.0.0.1:$PORT/health" \
        >/tmp/freetoken-health.json 2>/dev/null; then

        if grep -q '"serving"' /tmp/freetoken-health.json; then
            echo
            echo "SERVER READY."
            cat /tmp/freetoken-health.json
            echo
            break
        fi
    fi

    NOW=$(date +%s)

    if (( NOW - START > TIMEOUT )); then
        echo
        echo "TIMEOUT after $TIMEOUT seconds."
        echo
        echo "Last 100 lines:"
        docker logs --tail 100 "$CONTAINER"
        failed
        exit 1
    fi

    printf "."

    sleep 5
done
trap - ERR INT TERM

# ------------------------------------------------------------
# Discover the served model
# ------------------------------------------------------------

echo
echo
echo "============================================================"
echo " MODEL INFO"
echo "============================================================"

MODELS_JSON=$(curl -fsS \
    "http://127.0.0.1:$PORT/v1/models")

echo "$MODELS_JSON"

MODEL_ID=$(python3 -c '
import json,sys
x=json.load(sys.stdin)
print(x["data"][0]["id"])
' <<<"$MODELS_JSON")

echo
echo "Model ID API: $MODEL_ID"

# ------------------------------------------------------------
# Initial statistics
# ------------------------------------------------------------

echo
echo "============================================================"
echo " FREETOKEN STATS"
echo "============================================================"

curl -fsS \
    "http://127.0.0.1:$PORT/v1/stats" \
    | python3 -m json.tool || true

# ------------------------------------------------------------
# GPU before inference
# ------------------------------------------------------------

echo
echo "============================================================"
echo " GPU BEFORE TEST"
echo "============================================================"

nvidia-smi \
  --query-gpu=name,memory.used,memory.free,power.draw,temperature.gpu,utilization.gpu,clocks.sm,clocks.mem \
  --format=csv

# ------------------------------------------------------------
# First prompt
# ------------------------------------------------------------

echo
echo "============================================================"
echo " GENERATION TEST"
echo "============================================================"

PROMPT='Explain in about 300 words why a mixture-of-experts model does not use all parameters for every token. Clearly distinguish between total and active parameters.'

REQ=$(python3 - <<PY
import json

print(json.dumps({
    "model": "$MODEL_ID",
    "messages": [
        {
            "role": "user",
            "content": """$PROMPT"""
        }
    ],
    "temperature": 0,
    "max_tokens": 400
}))
PY
)

T0=$(date +%s.%N)

curl -fsS \
    "http://127.0.0.1:$PORT/v1/chat/completions" \
    -H 'Content-Type: application/json' \
    -d "$REQ" \
    -o /tmp/qwen30-response.json

T1=$(date +%s.%N)

echo
echo "RESPONSE:"
echo

python3 - <<'PY'
import json

p="/tmp/qwen30-response.json"
x=json.load(open(p))

print(x["choices"][0]["message"].get("content",""))

print()
print("=== USAGE ===")
print(json.dumps(x.get("usage",{}),indent=2))
PY

ELAPSED=$(python3 - <<PY
a=float("$T0")
b=float("$T1")
print(round(b-a,3))
PY
)

echo
echo "Request wall time: $ELAPSED s"

# ------------------------------------------------------------
# FreeToken statistics after generation
# ------------------------------------------------------------

echo
echo "============================================================"
echo " FREETOKEN STATS AFTER GENERATION"
echo "============================================================"

curl -fsS \
    "http://127.0.0.1:$PORT/v1/stats" \
    | python3 -m json.tool || true

# ------------------------------------------------------------
# Cache
# ------------------------------------------------------------

echo
echo "============================================================"
echo " CACHE STATUS"
echo "============================================================"

docker exec "$CONTAINER" \
    ft ctl \
    --base-url "http://127.0.0.1:$PORT" \
    cache || true

# ------------------------------------------------------------
# GPU / RAM after generation
# ------------------------------------------------------------

echo
echo "============================================================"
echo " GPU AFTER GENERATION"
echo "============================================================"

nvidia-smi \
  --query-gpu=name,memory.used,memory.free,power.draw,temperature.gpu,utilization.gpu,clocks.sm,clocks.mem \
  --format=csv

echo
echo "============================================================"
echo " RAM HOST"
echo "============================================================"

free -h

# ------------------------------------------------------------
# Server log
# ------------------------------------------------------------

docker logs "$CONTAINER" >"$SERVER_LOG" 2>&1

echo
echo "============================================================"
echo " COMPLETED"
echo "============================================================"
echo
echo "Container:     $CONTAINER"
echo "API:           http://127.0.0.1:$PORT"
echo "Model:         $MODEL_ID"
echo
echo "Server log:    $SERVER_LOG"
echo "Benchmark log: $BENCH_LOG"
echo
echo "Cache FT:      $FT_CACHE"
echo "Cache HF:      $HF_CACHE"
echo
echo "The server remains running."
echo
echo "Interactive chat:"
echo
echo "  docker exec -it $CONTAINER ft shell --server http://127.0.0.1:$PORT"
echo
echo "Stats:"
echo
echo "  docker exec $CONTAINER ft ctl --base-url http://127.0.0.1:$PORT stats"
echo
echo "Stop:"
echo
echo "  $0 stop"
echo
echo "Restart:"
echo
echo "  $0 restart"
echo
echo "============================================================"
