"""Áp đường cao độ mục tiêu lên audio đã sinh (PSOLA của Praat hoặc vocoder WORLD) và đo độ khớp.

Cả hai cách đều giữ đường bao phổ (âm sắc) và chỉ thay cao độ ở các đoạn có cao độ; đoạn lặng/tiếng hơi giữ
nguyên. Phù hợp với nhạc cụ một bè (đàn bầu, sáo trúc). Đàn tranh thường có nhiều dây ngân chồng nhau nên kết
quả kém hơn.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Dict, Optional, Tuple

import numpy as np
import parselmouth
from parselmouth.praat import call

from .notes import PitchTarget

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from preprocess.instruments import f0_search_range  # noqa: E402  (dải cao độ của từng nhạc cụ)

DEFAULT_RANGE = (60.0, 2100.0)
METHODS = ("psola", "world")


def _range(instrument: Optional[str]) -> Tuple[float, float]:
    return f0_search_range(instrument) if instrument else DEFAULT_RANGE


def measure_pitch(audio: np.ndarray, sr: int, instrument: Optional[str] = None,
                  step: float = 0.01) -> Tuple[np.ndarray, np.ndarray]:
    """Đo cao độ (Praat, tự tương quan). Trả (times, midi); khung không có cao độ = NaN."""
    lo, hi = _range(instrument)
    snd = parselmouth.Sound(np.asarray(audio, dtype=np.float64), sampling_frequency=sr)
    pitch = snd.to_pitch_ac(time_step=step, pitch_floor=lo, pitch_ceiling=hi)
    hz = pitch.selected_array["frequency"]
    midi = np.full(hz.shape, np.nan)
    voiced = hz > 0
    midi[voiced] = 69.0 + 12.0 * np.log2(hz[voiced] / 440.0)
    return pitch.xs(), midi


def pitch_accuracy(times: np.ndarray, midi: np.ndarray, target: PitchTarget, tol_cents: float = 50.0) -> Dict[str, float]:
    """So cao độ đo được với mục tiêu trên các khung có cao độ."""
    voiced = np.isfinite(midi)
    if not voiced.any():
        return {"accuracy": 0.0, "median_abs_cents": float("nan"), "voiced_ratio": 0.0}
    cents = 100.0 * (midi[voiced] - np.interp(times[voiced], target.times, target.midi))
    return {"accuracy": float(np.mean(np.abs(cents) <= tol_cents)),       # tỉ lệ khung lệch ≤ 50 cent
            "median_abs_cents": float(np.median(np.abs(cents))),
            "voiced_ratio": float(voiced.mean())}


def _psola(x: np.ndarray, sr: int, target: PitchTarget, lo: float, hi: float) -> np.ndarray:
    snd = parselmouth.Sound(x, sampling_frequency=sr)
    manip = call(snd, "To Manipulation", 0.01, lo, hi)
    tier = call(manip, "Extract pitch tier")
    call(tier, "Remove points between", 0.0, snd.duration)
    for t, hz in zip(target.times, target.hz()):
        call(tier, "Add point", float(t), float(hz))
    call([tier, manip], "Replace pitch tier")
    return call(manip, "Get resynthesis (overlap-add)").values[0]


def _world(x: np.ndarray, sr: int, target: PitchTarget, lo: float, hi: float) -> np.ndarray:
    import pyworld as pw
    period = 5.0
    f0, t = pw.harvest(x, sr, f0_floor=lo, f0_ceil=hi, frame_period=period)
    sp = pw.cheaptrick(x, f0, t, sr)
    ap = pw.d4c(x, f0, t, sr)
    new_f0 = np.where(f0 > 0, np.interp(t, target.times, target.hz()), 0.0)
    return pw.synthesize(new_f0, sp, ap, sr, period)


def retune(audio: np.ndarray, sr: int, target: PitchTarget, instrument: Optional[str] = None,
           method: str = "psola") -> Tuple[np.ndarray, Dict[str, Dict[str, float]]]:
    """Chỉnh cao độ của ``audio`` theo ``target``. Trả (audio mới, báo cáo độ khớp trước/sau)."""
    if method not in METHODS:
        raise ValueError(f"method phải là một trong {METHODS}")
    x = np.asarray(audio, dtype=np.float64)
    if x.ndim != 1:
        raise ValueError("Cần audio mono (mảng 1 chiều)")
    lo, hi = _range(instrument)
    # Mục tiêu nằm ngoài dải đo của nhạc cụ thì không đo/áp được: nới dải cho vừa (±1 bán cung).
    t_hz = target.hz()
    lo, hi = min(lo, float(t_hz.min()) / 1.06), max(hi, float(t_hz.max()) * 1.06)

    before = pitch_accuracy(*measure_pitch(x, sr, instrument), target)
    y = (_psola if method == "psola" else _world)(x, sr, target, lo, hi)
    y = np.pad(y, (0, max(0, len(x) - len(y))))[: len(x)]
    rms_in, rms_out = np.sqrt(np.mean(x ** 2)), np.sqrt(np.mean(y ** 2))
    if rms_out > 1e-9:
        y = y * (rms_in / rms_out)                      # giữ độ to như bản gốc
    peak = np.abs(y).max()
    if peak > 0.99:
        y = y * (0.99 / peak)
    lo_m, hi_m = _range(instrument)
    times, midi = measure_pitch(y, sr, instrument if lo_m <= t_hz.min() and t_hz.max() <= hi_m else None)
    after = pitch_accuracy(times, midi, target)
    return y.astype(np.float32), {"before": before, "after": after}
