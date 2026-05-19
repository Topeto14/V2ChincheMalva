#!/bin/bash
set -euo pipefail

BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

exec env FPS=12 CONF=0.45 MIN_AREA=60 "$BASE_DIR/V2_Visual.sh"
