#!/bin/bash
set -euo pipefail

BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONFIG_FILE="${CHINCHE_RUNTIME_CONFIG:-$BASE_DIR/config/runtime.env}"
if [[ -f "$CONFIG_FILE" ]]; then
  set -a
  # shellcheck disable=SC1090
  source "$CONFIG_FILE"
  set +a
fi

LOG_DIR="$BASE_DIR/data/logs"
DATA_DIR="$BASE_DIR/data"
RUNTIME_PID="$DATA_DIR/runtime.pid"
API_PID="$DATA_DIR/api.pid"
STATE_JSON="$DATA_DIR/latest_state.json"
SNAPSHOT_JPG="$DATA_DIR/latest_snapshot.jpg"
EVENTS_JSONL="$DATA_DIR/events.jsonl"
EVENTS_SQLITE="$DATA_DIR/events.db"
FRAME_BIN="/dev/shm/chinchemalva_latest_frame.bin"
FRAME_META_JSON="/dev/shm/chinchemalva_latest_frame_meta.json"
RUNTIME_PATTERN="/home/pi/Desktop/Proyecto2026/V2ChincheMalva/Runtime/scripts/run_imx500_yolo.py"
API_PATTERN="uvicorn camera_api.app:app"
mkdir -p "$LOG_DIR" "$DATA_DIR"

wait_until_gone() {
  local pattern="$1"
  local tries=0
  while pgrep -f "$pattern" >/dev/null 2>&1; do
    tries=$((tries + 1))
    if (( tries >= 20 )); then
      pkill -9 -f "$pattern" 2>/dev/null || true
      break
    fi
    sleep 0.5
  done
}

stop_previous_processes() {
  pkill -f "$RUNTIME_PATTERN" 2>/dev/null || true
  pkill -f "$API_PATTERN" 2>/dev/null || true
  wait_until_gone "$RUNTIME_PATTERN"
  wait_until_gone "$API_PATTERN"
  for pid_file in "$API_PID" "$RUNTIME_PID"; do
    if [[ -f "$pid_file" ]]; then
      pid="$(cat "$pid_file" 2>/dev/null || true)"
      if [[ -n "${pid:-}" ]] && kill -0 "$pid" 2>/dev/null; then
        kill "$pid" 2>/dev/null || true
        sleep 1
        if kill -0 "$pid" 2>/dev/null; then
          kill -9 "$pid" 2>/dev/null || true
        fi
      fi
      rm -f "$pid_file"
    fi
  done
}

enforce_single_runtime() {
  local keep_pid="$1"
  local found=0
  for pid in $(pgrep -f "$RUNTIME_PATTERN" 2>/dev/null || true); do
    if [[ "$pid" == "$$" || "$pid" == "$keep_pid" ]]; then
      continue
    fi
    found=1
    kill "$pid" 2>/dev/null || true
    sleep 0.3
    if kill -0 "$pid" 2>/dev/null; then
      kill -9 "$pid" 2>/dev/null || true
    fi
  done
  if [[ "$found" == "1" ]]; then
    wait_until_gone "$RUNTIME_PATTERN"
    if ! kill -0 "$keep_pid" 2>/dev/null; then
      echo "El runtime principal se ha cerrado al limpiar duplicados." >&2
      exit 1
    fi
  fi
}

cleanup() {
  stop_previous_processes
}
trap cleanup EXIT INT TERM

MODEL_DIR="$BASE_DIR/Modelo/best_imx_model"
MODEL_RPK="$MODEL_DIR/pack/network.rpk"
LABELS_TXT="$MODEL_DIR/labels.txt"

if [[ ! -f "$MODEL_RPK" || ! -f "$LABELS_TXT" ]]; then
  echo "Falta el modelo v2 exportado dentro de $MODEL_DIR" >&2
  exit 1
fi

stop_previous_processes

echo "Arrancando runtime de deteccion..."
PYTHON_IMX_BIN="${PYTHON_IMX:-/home/pi/env/bin/python}"
if [[ ! -x "$PYTHON_IMX_BIN" ]]; then
  echo "No existe o no es ejecutable el Python IMX500: $PYTHON_IMX_BIN" >&2
  exit 1
fi

ionice -c 2 -n 7 nice -n 10 "$PYTHON_IMX_BIN" "$BASE_DIR/Runtime/scripts/run_imx500_yolo.py" \
  --model "$MODEL_RPK" \
  --labels "$LABELS_TXT" \
  --imgsz "${IMGSZ:-384}" \
  --bbox-shrink "${BBOX_SHRINK:-0.35}" \
  --conf "${CONF:-0.30}" \
  --min-area "${MIN_AREA:-0}" \
  --fps "${FPS:-12}" \
  --camera-id "${CAMERA_ID:-imx500-rpi-01}" \
  --model-name "${MODEL_NAME:-chinche_malva_v2}" \
  --no-display \
  --sensor-python "${SENSOR_PYTHON:-/home/pi/mi_sensor/env/bin/python}" \
  --api-state-json "$STATE_JSON" \
  --api-snapshot-jpg "$SNAPSHOT_JPG" \
  --api-events-jsonl "$EVENTS_JSONL" \
  --api-events-sqlite "$EVENTS_SQLITE" \
  --api-frame-bin "$FRAME_BIN" \
  --api-frame-meta-json "$FRAME_META_JSON" \
  --api-write-interval "${API_WRITE_INTERVAL:-1}" \
  --api-frame-interval "${API_FRAME_INTERVAL:-0.08}" \
  --api-event-interval "${API_EVENT_INTERVAL:-10}" \
  --api-snapshot-interval "${API_SNAPSHOT_INTERVAL:-0.5}" \
  >> "$LOG_DIR/runtime.log" 2>&1 &
echo $! > "$RUNTIME_PID"
enforce_single_runtime "$(cat "$RUNTIME_PID")"

sleep 2

echo "Arrancando FastAPI..."
export CHINCHE_API_STATE_JSON="$STATE_JSON"
export CHINCHE_API_SNAPSHOT_JPG="$SNAPSHOT_JPG"
export CHINCHE_API_EVENTS_JSONL="$EVENTS_JSONL"
export CHINCHE_API_SQLITE_PATH="$EVENTS_SQLITE"
export CHINCHE_API_FRAME_BIN="$FRAME_BIN"
export CHINCHE_API_FRAME_META_JSON="$FRAME_META_JSON"
export CHINCHE_CAMERA_ID="${CAMERA_ID:-imx500-rpi-01}"
export CHINCHE_MODEL_NAME="${MODEL_NAME:-chinche_malva_v2}"

"$PYTHON_IMX_BIN" -m uvicorn camera_api.app:app \
  --app-dir "$BASE_DIR" \
  --host "${API_HOST:-0.0.0.0}" \
  --port "${API_PORT:-8090}" \
  >> "$LOG_DIR/api.log" 2>&1 &
echo $! > "$API_PID"

echo
echo "Servicio activo."
echo "API:     http://127.0.0.1:${API_PORT:-8090}/latest"
echo "Stream:  http://127.0.0.1:${API_PORT:-8090}/stream.mjpg"
echo "Health:  http://127.0.0.1:${API_PORT:-8090}/health"
echo
echo "Pulsa Ctrl+C para parar runtime y API."

wait "$(cat "$API_PID")"
