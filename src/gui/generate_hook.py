"""
generate_hook.py — Programmatic entry point (CLI / notebook) to the same engine the Web Studio uses.

    from generate_hook import generate
    audio, sr, elapsed = generate("dan_bau", f0_hz=262.0)
"""
from __future__ import annotations

from typing import Optional, Sequence, Tuple, Union

import numpy as np

from model_engine import ENGINE, INSTRUMENT_CAPTIONS


def generate(
    instrument: str = "dan_bau",
    prompt: Optional[str] = None,
    *,
    use_lora: bool = True,
    duration: float = 4.0,
    cfg_scale: float = 3.5,
    temperature: float = 1.0,
    top_p: Optional[float] = None,
    seed: int = 0,
    f0_hz: Union[None, float, Sequence[float]] = None,
) -> Tuple[np.ndarray, int, float]:
    """Return (audio, sample_rate, elapsed_seconds) from the LoRA(+F0) checkpoint or the base model."""
    text = prompt or ENGINE.default_caption(instrument)
    return ENGINE.generate(text, use_lora=use_lora, duration=duration, guidance_scale=cfg_scale,
                           temperature=temperature, top_p=top_p, top_k=250, seed=seed, target_f0=f0_hz)


if __name__ == "__main__":
    import argparse

    import soundfile as sf

    ap = argparse.ArgumentParser(description="Generate one clip with MusicGen-VN")
    ap.add_argument("--instrument", default="dan_bau", choices=sorted(INSTRUMENT_CAPTIONS))
    ap.add_argument("--f0", type=float, default=None, help="target F0 in Hz (LoRA only)")
    ap.add_argument("--base", action="store_true", help="use the base model (adapter disabled)")
    ap.add_argument("--duration", type=float, default=4.0)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default="musicgen_vn.wav")
    a = ap.parse_args()
    y, sr, t = generate(a.instrument, use_lora=not a.base, duration=a.duration, seed=a.seed, f0_hz=a.f0)
    sf.write(a.out, y, sr)
    print(f"{a.out}: {len(y) / sr:.2f}s in {t:.1f}s (RTF {t / a.duration:.2f})")
