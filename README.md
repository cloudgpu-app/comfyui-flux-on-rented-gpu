# ComfyUI + FLUX.1 [schnell] on a rented GPU

Set up ComfyUI with the FLUX.1 [schnell] all-in-one FP8 checkpoint on any Linux GPU box (a rented cloud GPU, a workstation, or a lab server), check that the card has enough VRAM, and generate images from a script through ComfyUI's HTTP API.

If you do not have a GPU, you can rent one on [CloudGPU](https://cloudgpu.app/rent-gpu-for-comfyui?utm_source=github&utm_medium=github&utm_campaign=v4) — there is also a ready [ComfyUI template](https://cloudgpu.app/templates/comfyui?utm_source=github&utm_medium=github&utm_campaign=v4). Billing is per-minute (1-minute minimum, stops when destroyed); see [pricing](https://cloudgpu.app/pricing?utm_source=github&utm_medium=github&utm_campaign=v4). Availability is shown on [/deploy](https://cloudgpu.app/deploy?utm_source=github&utm_medium=github&utm_campaign=v4). The scripts themselves work on any Linux machine with an NVIDIA GPU.

> Maintained by the CloudGPU team. Issues and PRs welcome.

## What is in this repo

| File | What it does |
|---|---|
| `check_gpu.py` | Prints GPU name, VRAM, driver/CUDA and PyTorch versions, and which FLUX setup fits the card. Safe to run anywhere (it reports "no CUDA" on a laptop). |
| `setup_comfyui_flux.sh` | Clones ComfyUI, creates a venv, installs requirements and downloads `flux1-schnell-fp8.safetensors` into `models/checkpoints`. Idempotent: re-running skips finished steps. |
| `start_comfyui.sh` | Starts ComfyUI on `0.0.0.0:8188` (or `PORT`). |
| `workflows/flux_schnell_api.json` | A FLUX.1 [schnell] text-to-image workflow in ComfyUI **API format** (4 steps, cfg 1.0, euler/simple). |
| `tests/test_generate_mock.py` | Runs `generate.py` against a fake ComfyUI server — no GPU needed (also runs in CI). |
| `generate.py` | Queues the workflow over HTTP with your prompt, waits for the result and saves the PNG(s) locally. Standard library only. |

## Quick start

```bash
git clone https://github.com/cloudgpu-app/comfyui-flux-on-rented-gpu.git
cd comfyui-flux-on-rented-gpu

python3 check_gpu.py                 # 1. is this card big enough?
bash setup_comfyui_flux.sh           # 2. install ComfyUI + FLUX.1 [schnell] FP8
bash start_comfyui.sh                # 3. start the server (keep it running)

# 4. in a second shell (or from your laptop through an SSH tunnel / public URL)
python3 generate.py --prompt "a red fox reading a newspaper in a cafe, film photo" --seed 42
```

Images are written to `./outputs/`. Open `http://<host>:8188` for the ComfyUI web UI; the same workflow can be loaded there with **Workflow → Open** (API-format files load fine).

### Remote access

ComfyUI has no authentication. On a cloud box either:

- tunnel it: `ssh -L 8188:localhost:8188 user@host` then open `http://localhost:8188`, or
- use the HTTPS endpoint your provider gives you and point `generate.py --server https://...` at it.

Do not expose port 8188 to the whole internet without a proxy that adds auth.

## How much VRAM do I need?

`check_gpu.py` uses these rules of thumb (they are guidance, not guarantees — your resolution, batch size and extra nodes change the peak):

| VRAM | Suggested setup |
|---|---|
| ≥ 24 GB | `flux1-schnell-fp8` all-in-one checkpoint (this repo's default), 1024×1024, batch 1–2 |
| 16 GB | same checkpoint with ComfyUI's automatic offloading (`--lowvram` if you hit OOM) |
| 12 GB | GGUF-quantized FLUX via the ComfyUI-GGUF custom node |
| < 12 GB | SD 1.5 / SDXL-Turbo class models are a better fit |

If you see `torch.OutOfMemoryError` / `CUDA out of memory`:

1. Lower `--width/--height` (try 768×768) or `--batch 1`.
2. Restart with `EXTRA_ARGS="--lowvram" bash start_comfyui.sh`.
3. Make sure no other process holds VRAM: `nvidia-smi`.

## Licences

- ComfyUI: GPL-3.0 (installed from the upstream repo, not vendored here).
- FLUX.1 [schnell]: Apache-2.0 (weights from `Comfy-Org/flux1-schnell` on Hugging Face).
- This repo: MIT.

## Related

- [CloudGPU GPU VRAM Calculator](https://cloudgpu.app/gpu-vram-calculator?utm_source=github&utm_medium=github&utm_campaign=v4) (estimate weights, KV cache, and overhead for 100 open-weight LLMs)
- [Rent a GPU for ComfyUI](https://cloudgpu.app/rent-gpu-for-comfyui?utm_source=github&utm_medium=github&utm_campaign=v4)
- [RTX 4090 rental page](https://cloudgpu.app/rent-rtx-4090?utm_source=github&utm_medium=github&utm_campaign=v4)
- [More CloudGPU examples](https://github.com/cloudgpu-app/cloudgpu-examples)
