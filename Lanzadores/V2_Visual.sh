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

LOG="$BASE_DIR/logs/imx500_launch_visual.log"
LOCK="/tmp/chinchemalva_imx500.lock"

PYTHON_IMX_BIN="${PYTHON_IMX:-/home/pi/env/bin/python}"
existing_pids="$(pgrep -f "$PYTHON_IMX_BIN $BASE_DIR/Runtime/scripts/run_imx500_yolo.py" || true)"
if [ -n "${existing_pids:-}" ]; then
  echo "La IMX500 ya esta ocupada por una ejecucion anterior:"
  ps -fp $existing_pids || true
  echo
  echo "Cierra esa ejecucion o usa el modo seguro luego."
  echo
  echo "Pulsa Enter para cerrar..."
  read -r _
  exit 1
fi

if [ -e "$LOCK" ]; then
  old_pid="$(cat "$LOCK" 2>/dev/null || true)"
  if [ -n "${old_pid:-}" ] && kill -0 "$old_pid" 2>/dev/null; then
    echo "Ya hay una prueba IMX500 visual en marcha (PID $old_pid)."
    echo "Cierra la ventana anterior antes de volver a abrirla."
    echo
    echo "Pulsa Enter para cerrar..."
    read -r _
    exit 1
  fi
fi

echo "$$" > "$LOCK"
cleanup() {
  rm -f "$LOCK"
}
trap cleanup EXIT

{
  echo "===== $(date '+%Y-%m-%d %H:%M:%S') ====="
  echo "Lanzando V2 ChincheMalva IMX500 visual"
  DISPLAY_MODE=visual FPS="${FPS:-12}" CONF="${CONF:-0.45}" MIN_AREA="${MIN_AREA:-60}" "$BASE_DIR/Runtime/Ejecutar_V2_ChincheMalva_IMX500.sh"
} 2>&1 | tee -a "$LOG"

status=${PIPESTATUS[0]}
if [ "$status" -ne 0 ]; then
  echo
  echo "La prueba visual ha fallado. Revisa el log:"
  echo "$LOG"
  echo
  echo "Pulsa Enter para cerrar..."
  read -r _
fi

exit "$status"
