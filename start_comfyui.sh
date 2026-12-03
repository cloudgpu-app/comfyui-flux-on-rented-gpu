#!/usr/bin/env bash
set -euo pipefail
COMFY_DIR="${COMFY_DIR:-$HOME/ComfyUI}"
PORT="${PORT:-8188}"
# shellcheck disable=SC1091
source "$COMFY_DIR/venv/bin/activate"
cd "$COMFY_DIR"
# EXTRA_ARGS lets you add e.g. --lowvram without editing this file
exec python main.py --listen 0.0.0.0 --port "$PORT" ${EXTRA_ARGS:-}
