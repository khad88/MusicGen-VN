"""
run.py — Launcher for MusicGen-VN Web Studio.

    .venv/bin/python src/gui/run.py                # macOS/Linux, http://localhost:7860
    .venv/Scripts/python src/gui/run.py            # Windows
    PORT=8000 MUSICGEN_VN_DEVICE=cpu .venv/bin/python src/gui/run.py

Env vars:
  PORT                   (default 7860)
  HOST                   (default 127.0.0.1)
  MUSICGEN_VN_DEVICE     cpu | cuda | mps   (default: cuda fp16 if >=1.3 GB VRAM free, else mps on Apple Silicon, else cpu)
  MUSICGEN_VN_CKPT       checkpoint file (default: checkpoints/run5a/, then run4/, run3/ musicgen_vn_lora_best.pt)
  MUSICGEN_VN_CKPT_DIR   folder holding the run folders (default: <repo>/checkpoints)
  MUSICGEN_VN_REF_DIR    dataset export with test/metadata.jsonl for the real reference clips
                         (default: data/hf_snapshot/<checkpoint's dataset revision, 7 chars>)
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

GUI_DIR = Path(__file__).resolve().parent
if str(GUI_DIR) not in sys.path:
    sys.path.insert(0, str(GUI_DIR))


def run() -> None:
    import uvicorn

    port = int(os.environ.get("PORT", 7860))
    host = os.environ.get("HOST", "127.0.0.1")
    print("=" * 64)
    print("  MUSICGEN-VN · WEB STUDIO")
    print(f"  URL: http://localhost:{port}")
    print("  Mô hình được nạp nền sau khi server khởi động (~20 s).")
    print("=" * 64)
    # no reload: reloading would load the ~1.2 GB model twice
    uvicorn.run("app:app", host=host, port=port, app_dir=str(GUI_DIR), log_level="info")


if __name__ == "__main__":
    run()
