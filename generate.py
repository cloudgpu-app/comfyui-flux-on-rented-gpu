#!/usr/bin/env python3
"""Queue the FLUX.1 [schnell] workflow on a ComfyUI server and save the images.

Standard library only:
    python3 generate.py --prompt "a lighthouse at dawn" --seed 7
    python3 generate.py --server https://your-endpoint --width 768 --height 768
"""
import argparse
import json
import pathlib
import random
import sys
import time
import urllib.parse
import urllib.request
import uuid

HERE = pathlib.Path(__file__).resolve().parent


def http_json(url, data=None, timeout=60):
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def build_workflow(args):
    wf = json.loads((HERE / "workflows" / "flux_schnell_api.json").read_text())
    wf["6"]["inputs"]["text"] = args.prompt
    wf["27"]["inputs"].update(width=args.width, height=args.height, batch_size=args.batch)
    wf["31"]["inputs"]["seed"] = args.seed if args.seed is not None else random.randint(0, 2**32 - 1)
    wf["31"]["inputs"]["steps"] = args.steps
    if args.ckpt:
        wf["4"]["inputs"]["ckpt_name"] = args.ckpt
    return wf


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--server", default="http://127.0.0.1:8188")
    p.add_argument("--prompt", required=True)
    p.add_argument("--seed", type=int)
    p.add_argument("--steps", type=int, default=4)
    p.add_argument("--width", type=int, default=1024)
    p.add_argument("--height", type=int, default=1024)
    p.add_argument("--batch", type=int, default=1)
    p.add_argument("--ckpt", help="checkpoint filename in models/checkpoints")
    p.add_argument("--out", default="outputs")
    p.add_argument("--timeout", type=int, default=600)
    args = p.parse_args()

    server = args.server.rstrip("/")
    wf = build_workflow(args)
    resp = http_json(f"{server}/prompt", {"prompt": wf, "client_id": str(uuid.uuid4())})
    if resp.get("node_errors"):
        print("ComfyUI rejected the workflow:", json.dumps(resp["node_errors"], indent=2))
        return 1
    prompt_id = resp["prompt_id"]
    print("queued", prompt_id)

    deadline = time.time() + args.timeout
    while time.time() < deadline:
        hist = http_json(f"{server}/history/{prompt_id}")
        if prompt_id in hist:
            break
        time.sleep(1.5)
    else:
        print("timed out waiting for ComfyUI")
        return 1

    entry = hist[prompt_id]
    status = entry.get("status", {})
    if status.get("status_str") == "error":
        print("generation failed:", json.dumps(status.get("messages", []), indent=2)[:2000])
        return 1

    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    saved = 0
    for node in entry.get("outputs", {}).values():
        for img in node.get("images", []):
            q = urllib.parse.urlencode({"filename": img["filename"],
                                        "subfolder": img.get("subfolder", ""),
                                        "type": img.get("type", "output")})
            with urllib.request.urlopen(f"{server}/view?{q}", timeout=120) as r:
                (out / img["filename"]).write_bytes(r.read())
            print("saved", out / img["filename"])
            saved += 1
    return 0 if saved else 1


if __name__ == "__main__":
    sys.exit(main())
