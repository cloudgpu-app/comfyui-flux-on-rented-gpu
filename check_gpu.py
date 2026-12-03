#!/usr/bin/env python3
"""Report the local GPU and which FLUX.1 setup is likely to fit.

Works without PyTorch (falls back to nvidia-smi) and without a GPU.
"""
import shutil
import subprocess
import sys


def from_torch():
    try:
        import torch  # noqa: F401
    except Exception:
        return None
    import torch
    if not torch.cuda.is_available():
        return {"torch": torch.__version__, "cuda": None, "gpus": []}
    gpus = []
    for i in range(torch.cuda.device_count()):
        p = torch.cuda.get_device_properties(i)
        gpus.append({"name": p.name, "vram_gb": p.total_memory / 1024**3})
    return {"torch": torch.__version__, "cuda": torch.version.cuda, "gpus": gpus}


def from_nvidia_smi():
    if not shutil.which("nvidia-smi"):
        return None
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total,driver_version",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=20, check=True).stdout
    except Exception:
        return None
    gpus = []
    driver = None
    for line in out.strip().splitlines():
        name, mem, driver = [x.strip() for x in line.split(",")]
        gpus.append({"name": name, "vram_gb": float(mem) / 1024})
    return {"driver": driver, "gpus": gpus}


def suggestion(vram_gb):
    if vram_gb >= 23:
        return "flux1-schnell-fp8 all-in-one checkpoint at 1024x1024 (default)"
    if vram_gb >= 15:
        return "flux1-schnell-fp8 with offloading; add --lowvram if you hit OOM"
    if vram_gb >= 11:
        return "GGUF-quantized FLUX via the ComfyUI-GGUF custom node"
    return "SD 1.5 / SDXL-Turbo class models fit this card better than FLUX"


def main():
    info = from_torch()
    smi = from_nvidia_smi()
    if info:
        print(f"PyTorch {info['torch']}, CUDA runtime {info['cuda']}")
    if smi and smi.get("driver"):
        print(f"NVIDIA driver {smi['driver']}")
    gpus = (info or {}).get("gpus") or (smi or {}).get("gpus") or []
    if not gpus:
        print("No CUDA GPU detected. Run this on the GPU machine.")
        return 1
    for i, g in enumerate(gpus):
        print(f"GPU {i}: {g['name']}  {g['vram_gb']:.1f} GB")
        print(f"  -> {suggestion(g['vram_gb'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
