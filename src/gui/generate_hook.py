"""
generate_hook.py — Bridge between Web UI and MusicGen-VN model.

Usage modes:
  1. LOCAL / MOCK mode: Uses precomputed outputs from notebooks/run1_lora_baseline_no_f0
     or synthesizes timbre-accurate waveforms.
  2. KAGGLE / INFERENCE mode: Directly connects to `generate_musicgen_vn()`
     defined in notebooks/LoRA_MusicGen_VN.ipynb or run1_lora_baseline_no_f0.ipynb.
"""
from __future__ import annotations

import base64
import io
import time
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import app as gui_core

SAMPLE_RATE = 32_000  # EnCodec native sample rate

# Flag toggled when running inside Kaggle kernel with weights loaded
USE_REAL_MODEL = False
_model_fn = None


def register_model_generator(fn):
    """Register the notebook's generate_musicgen_vn function at runtime."""
    global USE_REAL_MODEL, _model_fn
    _model_fn = fn
    USE_REAL_MODEL = True


def generate(
    prompt: str,
    instrument: str = "Đàn Tranh",
    technique: str = "[rung_can]",
    duration: float = 4.0,
    cfg_scale: float = 3.5,
    mode: str = "lora",
) -> Dict[str, Any]:
    """
    Main generation interface called by FastAPI or CLI.
    If real model is registered, executes inference via PyTorch.
    Otherwise delegates to high-fidelity artifact lookup / synthesis in app.py.
    """
    if USE_REAL_MODEL and _model_fn is not None:
        t0 = time.perf_counter()
        # _model_fn signature: (prompt, duration_seconds, guidance_scale, use_lora)
        audio, sr = _model_fn(
            prompt=f"{instrument} {technique}: {prompt}",
            duration_seconds=duration,
            guidance_scale=cfg_scale,
            use_lora=(mode == "lora"),
        )
        elapsed = time.perf_counter() - t0
        rtf = elapsed / duration if duration > 0 else 0.0

        # Encode to WAV base64
        buf = io.BytesIO()
        try:
            import soundfile as sf
            sf.write(buf, audio, sr, format="WAV", subtype="PCM_16")
        except ImportError:
            import wave, struct
            with wave.open(buf, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(sr)
                packed = bytearray()
                for s in audio:
                    packed.extend(struct.pack("<h", int(max(-1.0, min(1.0, float(s))) * 32767)))
                wf.writeframes(packed)

        audio_b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
        spectrogram_url = gui_core._generate_spectrogram_data_url(instrument, duration)

        return {
            "audio_url": f"data:audio/wav;base64,{audio_b64}",
            "spectrogram_url": spectrogram_url,
            "rtf": round(rtf, 3),
            "duration_generated": round(duration, 2),
            "inference_time": round(elapsed, 2),
            "model_mode": "MusicGen-VN (LoRA)" if mode == "lora" else "Base Zero-shot",
        }

    # Delegate to app.py pipeline
    return gui_core.process_generate(
        prompt=prompt,
        instrument=instrument,
        technique=technique,
        duration=duration,
        cfg_scale=cfg_scale,
        mode=mode,
    )
