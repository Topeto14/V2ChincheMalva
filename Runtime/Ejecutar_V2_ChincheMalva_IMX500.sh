#!/bin/bash
set -euo pipefail

BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CONFIG_FILE="${CHINCHE_RUNTIME_CONFIG:-$BASE_DIR/config/runtime.env}"
if [[ -f "$CONFIG_FILE" ]]; then
  set -a
  # shellcheck disable=SC1090
  source "$CONFIG_FILE"
  set +a
fi

MODEL_DIR="${MODEL_DIR:-$BASE_DIR/Modelo/best_imx_model}"
MODEL_RPK="$MODEL_DIR/pack/network.rpk"
LABELS_TXT="$MODEL_DIR/labels.txt"
DISPLAY_MODE="${DISPLAY_MODE:-visual}"
PYTHON_IMX_BIN="${PYTHON_IMX:-/home/pi/env/bin/python}"

if [[ ! -f "$MODEL_RPK" ]]; then
  echo "No existe el modelo IMX500 esperado: $MODEL_RPK" >&2
  exit 1
fi

if [[ ! -f "$LABELS_TXT" ]]; then
  echo "No existe el fichero de etiquetas esperado: $LABELS_TXT" >&2
  exit 1
fi

if [[ ! -x "$PYTHON_IMX_BIN" ]]; then
  echo "No existe o no es ejecutable el Python IMX500: $PYTHON_IMX_BIN" >&2
  exit 1
fi

DISPLAY_ARGS=(--display)
if [[ "$DISPLAY_MODE" == "safe" ]]; then
  DISPLAY_ARGS=(--no-display)
fi

if [[ "${BBOX_SHRINK+x}" != "x" ]]; then
  if [[ "$DISPLAY_MODE" == "visual" ]]; then
    BBOX_SHRINK="0.35"
  else
    BBOX_SHRINK="1.0"
  fi
fi

exec ionice -c 2 -n 7 nice -n 10 "$PYTHON_IMX_BIN" "$BASE_DIR/Runtime/scripts/run_imx500_yolo.py" \
  --model "$MODEL_RPK" \
  --labels "$LABELS_TXT" \
  --imgsz "${IMGSZ:-384}" \
  --bbox-shrink "$BBOX_SHRINK" \
  --conf "${CONF:-0.70}" \
  --min-area "${MIN_AREA:-150}" \
  --fps "${FPS:-12}" \
  --sensor-python "${SENSOR_PYTHON:-/home/pi/mi_sensor/env/bin/python}" \
  "${DISPLAY_ARGS[@]}" \
  --status-interval "${STATUS_INTERVAL:-10}" \
  --max-seconds "${MAX_SECONDS:-0}"
