"""Run generate.py against a tiny fake ComfyUI server (no GPU needed).

    python3 tests/test_generate_mock.py
"""
import json
import pathlib
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

ROOT = pathlib.Path(__file__).resolve().parents[1]
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 32
seen = {}


class Fake(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        seen["prompt"] = data["prompt"]
        self._send(200, json.dumps({"prompt_id": "abc", "number": 1, "node_errors": {}}).encode())

    def do_GET(self):
        if self.path.startswith("/history/abc"):
            body = {"abc": {"status": {"status_str": "success"},
                            "outputs": {"9": {"images": [{"filename": "flux_schnell_00001_.png",
                                                          "subfolder": "", "type": "output"}]}}}}
            self._send(200, json.dumps(body).encode())
        elif self.path.startswith("/view"):
            self._send(200, PNG, "image/png")
        else:
            self._send(404, b"{}")


def main():
    srv = HTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run([sys.executable, str(ROOT / "generate.py"),
                            "--server", f"http://127.0.0.1:{srv.server_port}",
                            "--prompt", "test fox", "--seed", "5", "--width", "768",
                            "--height", "512", "--out", tmp],
                           capture_output=True, text=True, timeout=60)
        print(r.stdout, r.stderr)
        assert r.returncode == 0, r.returncode
        assert (pathlib.Path(tmp) / "flux_schnell_00001_.png").read_bytes() == PNG
    wf = seen["prompt"]
    assert wf["6"]["inputs"]["text"] == "test fox"
    assert wf["31"]["inputs"]["seed"] == 5
    assert wf["27"]["inputs"]["width"] == 768 and wf["27"]["inputs"]["height"] == 512
    srv.shutdown()
    print("OK")


if __name__ == "__main__":
    main()
