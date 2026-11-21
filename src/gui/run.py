"""
run.py — One-click launcher for MusicGen-VN Web Studio.
Supports both FastAPI/Uvicorn (when installed) and zero-dependency standard library server.
"""
from __future__ import annotations

import json
import os
import sys
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

# Ensure src/gui is on sys.path
GUI_DIR = Path(__file__).resolve().parent
if str(GUI_DIR) not in sys.path:
    sys.path.insert(0, str(GUI_DIR))

import app as gui_core

PORT = int(os.environ.get("PORT", 7860))
HOST = "0.0.0.0"


class BuiltinStudioHandler(SimpleHTTPRequestHandler):
    """Zero-dependency HTTP request handler for MusicGen-VN Web Studio."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(GUI_DIR), **kwargs)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            index_path = GUI_DIR / "templates" / "index.html"
            content = index_path.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
            return

        if self.path == "/health":
            self._send_json({"status": "ok", "mode": "builtin_server"})
            return

        if self.path == "/presets":
            self._send_json(gui_core.PRESETS)
            return

        if self.path.startswith("/static/"):
            return super().do_GET()

        super().do_GET()

    def do_POST(self):
        if self.path == "/presets":
            self._send_json(gui_core.PRESETS)
            return

        if self.path == "/generate":
            content_len = int(self.headers.get("Content-Length", 0))
            post_data = self.rfile.read(content_len).decode("utf-8") if content_len > 0 else "{}"
            try:
                body = json.loads(post_data)
                prompt = body.get("prompt", "").strip()
                if not prompt:
                    self._send_json({"error": "Prompt không được để trống."}, status=422)
                    return

                res = gui_core.process_generate(
                    prompt=prompt,
                    instrument=body.get("instrument", "Đàn Tranh"),
                    technique=body.get("technique", "[rung_can]"),
                    duration=float(body.get("duration", 4.0)),
                    cfg_scale=float(body.get("cfg_scale", 3.5)),
                    mode=body.get("mode", "lora"),
                )
                self._send_json(res)
            except Exception as exc:
                self._send_json({"error": str(exc)}, status=500)
            return

        self.send_error(404, "Not Found")

    def _send_json(self, data: dict | list, status: int = 200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        # Clean concise console log
        sys.stderr.write(f"[{self.log_date_time_string()}] {format % args}\n")


def run():
    print("=" * 65)
    print("             MUSICGEN-VN — WEB STUDIO LAUNCHER             ")
    print("=" * 65)

    try:
        import uvicorn
        import fastapi
        print("[*] FastAPI & Uvicorn detected. Starting high-performance ASGI server...")
        print(f"[*] Studio URL: http://localhost:{PORT}")
        print("=" * 65)
        uvicorn.run("app:app", host=HOST, port=PORT, reload=True, app_dir=str(GUI_DIR))
    except ImportError:
        print("[*] FastAPI/Uvicorn not installed in current environment.")
        print("[*] Launching robust zero-dependency Builtin Studio Server...")
        print(f"[*] Studio URL: http://localhost:{PORT}")
        print("=" * 65)
        server = HTTPServer((HOST, PORT), BuiltinStudioHandler)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\n[*] Studio server stopped.")
            server.server_close()


if __name__ == "__main__":
    run()
