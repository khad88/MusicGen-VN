"""Áp cao độ mục tiêu lên audio đã sinh và đo độ khớp.

Các cách:
- ``psola`` (Praat): áp đúng đường cao độ theo thời gian (giữ nốt, luyến, rung). Giữ âm sắc đàn bầu tốt; nhưng làm
  mất tiếng hơi của sáo trúc và tiếng gảy của đàn tranh (đo trên clip thật: sáo trúc chỉ còn 0,38–0,50 được bộ phân
  loại nhận là sáo, đa số thành "đàn bầu").
- ``transpose``: dịch giọng cả clip bằng phase vocoder sao cho cao độ trung vị khớp trung vị của mục tiêu; giữ giai
  điệu và âm sắc gốc (sáo trúc / đàn tranh vẫn 0,94–1,00), nhưng không áp hình dạng đường cao độ.
- ``world``: vocoder WORLD; thường mất phần có cao độ trên audio sinh ra, chỉ để so sánh.
- ``auto``: đàn bầu, đàn tranh -> psola; sáo trúc -> transpose (bảng đo ở PROPOSAL_VS_IMPLEMENTATION.md).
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
sys.path.insert(1, str(Path(__file__).resolve().parents[3] / "src"))  # preprocess/ của repo (bản lưu trữ)
from preprocess.instruments import f0_search_range  # noqa: E402  (dải cao độ của từng nhạc cụ)

DEFAULT_RANGE = (60.0, 2100.0)
METHODS = ("auto", "psola", "transpose", "world")
# Chọn theo đo trên 64 clip run6/nhạc cụ (eval_hybrid_p3p4, CREPE): PSOLA giữ âm sắc đàn bầu và đàn tranh
# (Top-1 1.00 / 0.98), nhưng làm hỏng sáo trúc (Top-1 0.23) nên sáo trúc chỉ dịch giọng cả đoạn.
AUTO_METHOD = {"dan_bau": "psola", "dan_tranh": "psola", "sao_truc": "transpose"}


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


def _transpose(x: np.ndarray, sr: int, target: PitchTarget, instrument: Optional[str]) -> np.ndarray:
    import librosa
    _, midi = measure_pitch(x, sr, instrument)
    if not np.isfinite(midi).any():
        return x.copy()
    steps = float(np.median(target.midi) - np.nanmedian(midi))
    return librosa.effects.pitch_shift(x.astype(np.float32), sr=sr, n_steps=steps).astype(np.float64)


def _note_error(times: np.ndarray, midi: np.ndarray, target: PitchTarget) -> float:
    """|trung vị cao độ đo được − trung vị mục tiêu| (cent)."""
    return float(abs(100.0 * (np.nanmedian(midi) - np.median(target.midi)))) if np.isfinite(midi).any() else float("nan")


def retune(audio: np.ndarray, sr: int, target: PitchTarget, instrument: Optional[str] = None,
           method: str = "auto") -> Tuple[np.ndarray, Dict[str, Dict[str, float]]]:
    """Chỉnh cao độ của ``audio`` theo ``target``. Trả (audio mới, báo cáo độ khớp trước/sau + cách đã dùng)."""
    if method not in METHODS:
        raise ValueError(f"method phải là một trong {METHODS}")
    if method == "auto":
        method = AUTO_METHOD.get(instrument or "", "psola")
    x = np.asarray(audio, dtype=np.float64)
    if x.ndim != 1:
        raise ValueError("Cần audio mono (mảng 1 chiều)")
    lo, hi = _range(instrument)
    # Mục tiêu nằm ngoài dải đo của nhạc cụ thì không đo/áp được: nới dải cho vừa (±1 bán cung).
    t_hz = target.hz()
    lo, hi = min(lo, float(t_hz.min()) / 1.06), max(hi, float(t_hz.max()) * 1.06)

    t0, m0 = measure_pitch(x, sr, instrument)
    before = {**pitch_accuracy(t0, m0, target), "note_cents": _note_error(t0, m0, target)}
    if method == "transpose":
        y = _transpose(x, sr, target, instrument)
    else:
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
    after = {**pitch_accuracy(times, midi, target), "note_cents": _note_error(times, midi, target)}
    return y.astype(np.float32), {"before": before, "after": after, "method": method}
