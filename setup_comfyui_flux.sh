#!/usr/bin/env bash
# Install ComfyUI + FLUX.1 [schnell] FP8 checkpoint. Safe to re-run.
set -euo pipefail

COMFY_DIR="${COMFY_DIR:-$HOME/ComfyUI}"
CKPT_URL="https://huggingface.co/Comfy-Org/flux1-schnell/resolve/main/flux1-schnell-fp8.safetensors"
CKPT_PATH="$COMFY_DIR/models/checkpoints/flux1-schnell-fp8.safetensors"

command -v git >/dev/null || { echo "git is required"; exit 1; }
command -v python3 >/dev/null || { echo "python3 is required"; exit 1; }

if [ ! -d "$COMFY_DIR/.git" ]; then
  echo ">> cloning ComfyUI into $COMFY_DIR"
  git clone --depth 1 https://github.com/comfyanonymous/ComfyUI.git "$COMFY_DIR"
else
  echo ">> ComfyUI already present, pulling latest"
  git -C "$COMFY_DIR" pull --ff-only || true
fi

if [ ! -d "$COMFY_DIR/venv" ]; then
  echo ">> creating venv"
  python3 -m venv "$COMFY_DIR/venv"
fi
# shellcheck disable=SC1091
source "$COMFY_DIR/venv/bin/activate"
python -m pip install --upgrade pip wheel

# Keep a CUDA-enabled torch if the image already ships one; otherwise install it.
if ! python -c "import torch,sys; sys.exit(0 if torch.cuda.is_available() else 1)" 2>/dev/null; then
  echo ">> installing PyTorch with CUDA wheels"
  python -m pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu124
fi
python -m pip install -r "$COMFY_DIR/requirements.txt"

mkdir -p "$(dirname "$CKPT_PATH")"
if [ ! -s "$CKPT_PATH" ]; then
  echo ">> downloading FLUX.1 [schnell] FP8 checkpoint (large file)"
  if [ -n "${HF_TOKEN:-}" ]; then
    curl -fL --retry 3 -H "Authorization: Bearer $HF_TOKEN" -o "$CKPT_PATH.part" "$CKPT_URL"
  else
    curl -fL --retry 3 -o "$CKPT_PATH.part" "$CKPT_URL"
  fi
  mv "$CKPT_PATH.part" "$CKPT_PATH"
else
  echo ">> checkpoint already downloaded"
fi

python - <<'PY'
import torch
print("torch", torch.__version__, "cuda available:", torch.cuda.is_available())
PY
echo ">> done. Start with: bash start_comfyui.sh"
