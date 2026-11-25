"""Đường cao độ F0(t) theo khung EnCodec và các thuộc tính giai điệu của một clip.

Một clip 4 giây thường chứa nhiều nốt, nên một con số F0 trung vị không mô tả được clip.
Module này lưu cả đường F0 (50 khung/giây, khớp lưới token của MusicGen) và tóm tắt nó
thành các thuộc tính có thể kiểm tra được: quãng, số nốt ước lượng, hướng giai điệu, rung.
Mọi giá trị đều là ước lượng tự động (features_status = "estimated").
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import librosa
from scipy.signal import medfilt

from .instruments import FRAME_RATE

FEATURES_VERSION = 3
# Các trường mà contour_features() thêm vào metadata (cùng rms_db do feature_extractor thêm).
CONTOUR_FIELDS = (
    "f0_contour_hz", "f0_fps", "f0_search_hz", "contour_voiced_ratio", "contour_median_hz",
    "pitch_range_semitones", "n_notes_est", "contour_class", "melodic_class", "has_vibrato",
    "vibrato_rate_hz", "vibrato_extent_cents", "onset_rate_hz", "features_version", "features_status",
)
MIN_RUN_FRAMES = 3          # bỏ các đoạn có cao độ ngắn hơn 60 ms (thường là nhiễu pYIN)
NOTE_MIN_FRAMES = 5         # một nốt cần giữ cùng bán cung ít nhất 100 ms ...
NOTE_MAX_DRIFT = 0.6        # ... và trôi tổng cộng < 0,6 bán cung trong đoạn đó. Khi luyến, cao độ đi
                            # xuyên qua trọn bán cung (trôi ~1), nên các bán cung đi qua không bị tính.
VIBRATO_MIN_FRAMES = 30     # cần đoạn có cao độ >= 0,6 s mới đo được rung 4–8 Hz
VIBRATO_BAND_HZ = (4.0, 8.0)


def _hz_to_midi(hz: np.ndarray) -> np.ndarray:
    return 69.0 + 12.0 * np.log2(hz / 440.0)


def _midi_to_hz(midi: np.ndarray) -> np.ndarray:
    return 440.0 * np.power(2.0, (midi - 69.0) / 12.0)


def _voiced_runs(voiced: np.ndarray) -> List[Tuple[int, int]]:
    """Các đoạn liên tiếp có cao độ, dạng [start, end)."""
    runs, start = [], None
    for i, v in enumerate(voiced):
        if v and start is None:
            start = i
        elif not v and start is not None:
            runs.append((start, i))
            start = None
    if start is not None:
        runs.append((start, len(voiced)))
    return runs


def estimate_f0_contour(
    audio: np.ndarray, sr: int, fmin_hz: float, fmax_hz: float, n_frames: Optional[int] = None,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """pYIN theo lưới 50 khung/giây. Trả về (f0_hz, voiced, voiced_prob), mỗi mảng dài n_frames.

    f0_hz = 0 ở khung vô thanh. n_frames mặc định = độ dài audio × 50 (200 cho clip 4 s).
    """
    hop = sr // FRAME_RATE
    if n_frames is None:
        n_frames = int(round(len(audio) / sr * FRAME_RATE))
    f0, voiced, prob = librosa.pyin(
        np.asarray(audio, dtype=np.float32), fmin=fmin_hz, fmax=fmax_hz, sr=sr,
        frame_length=2048, hop_length=hop, center=True,
    )
    f0 = np.where(voiced & np.isfinite(f0), f0, 0.0)
    prob = np.nan_to_num(prob, nan=0.0)

    def fit(x):
        return np.pad(x, (0, max(0, n_frames - len(x))))[:n_frames]

    f0, prob = fit(f0), fit(prob)
    return f0.astype(np.float64), f0 > 0, prob.astype(np.float64)


def clean_contour(f0_hz: np.ndarray) -> np.ndarray:
    """Làm sạch đường F0: bỏ đoạn quá ngắn, sửa lỗi nhảy quãng tám cục bộ, lọc trung vị.

    Lỗi quãng tám của pYIN là 1–vài khung lệch đúng ±12 bán cung so với lân cận; một bước
    nhảy quãng tám thật thì kéo dài, nên trung vị cục bộ (0,5 s) cũng dịch theo và không bị sửa.
    """
    f0 = np.asarray(f0_hz, dtype=np.float64).copy()
    voiced = f0 > 0
    for start, end in _voiced_runs(voiced):
        if end - start < MIN_RUN_FRAMES:
            f0[start:end] = 0.0
    voiced = f0 > 0
    if not voiced.any():
        return f0

    midi = np.full_like(f0, np.nan)
    midi[voiced] = _hz_to_midi(f0[voiced])
    idx = np.flatnonzero(voiced)
    fixed = midi.copy()
    half = 12
    for k, i in enumerate(idx):
        neighbours = midi[idx[max(0, k - half): k + half + 1]]
        ref = float(np.nanmedian(neighbours))
        diff = midi[i] - ref
        octaves = round(diff / 12.0)
        if octaves != 0 and abs(diff - 12.0 * octaves) < 1.5:
            fixed[i] = midi[i] - 12.0 * octaves
    for start, end in _voiced_runs(voiced):
        if end - start >= 5:
            fixed[start:end] = medfilt(fixed[start:end], kernel_size=5)
    out = np.zeros_like(f0)
    out[voiced] = _midi_to_hz(fixed[voiced])
    return out


def _vibrato(midi: np.ndarray, voiced: np.ndarray) -> Tuple[bool, Optional[float], Optional[float]]:
    """Tìm rung 4–8 Hz trên đoạn có cao độ dài nhất có tỉ lệ năng lượng dải rung cao nhất."""
    best = (0.0, None, None)
    for start, end in _voiced_runs(voiced):
        n = end - start
        if n < VIBRATO_MIN_FRAMES:
            continue
        seg = midi[start:end]
        trend = np.convolve(np.pad(seg, 7, mode="edge"), np.ones(15) / 15, mode="valid")
        resid = seg - trend
        nfft = 256
        spec = np.abs(np.fft.rfft(resid * np.hanning(n), nfft)) ** 2
        freqs = np.fft.rfftfreq(nfft, d=1.0 / FRAME_RATE)
        band = (freqs >= VIBRATO_BAND_HZ[0]) & (freqs <= VIBRATO_BAND_HZ[1])
        total = spec[1:].sum()
        if total <= 0:
            continue
        ratio = float(spec[band].sum() / total)
        if ratio > best[0]:
            rate = float(freqs[band][np.argmax(spec[band])])
            extent_cents = float(np.sqrt(2.0) * np.std(resid) * 100.0)   # biên độ đỉnh của dao động sin
            best = (ratio, rate, extent_cents)
    ratio, rate, extent = best
    has = rate is not None and ratio >= 0.4 and extent >= 15.0
    return has, (round(rate, 2) if has else None), (round(extent, 1) if has else None)


def count_notes(midi: np.ndarray, voiced: np.ndarray) -> int:
    """Số nốt ước lượng: các đoạn giữ cùng một bán cung đủ lâu VÀ đứng yên.

    Khi luyến (đàn bầu uốn cần, sáo luyến hơi) cao độ trôi xuyên qua từng bán cung, nên độ trôi
    tổng (độ dốc × độ dài) của đoạn đó gần 1 bán cung và không bị tính là nốt, dù luyến nhanh
    hay chậm. Rung quanh một nốt có độ trôi tổng nhỏ nên vẫn được tính. Bắt đầu lại sau khoảng
    lặng là nốt mới.
    """
    notes = 0
    for start, end in _voiced_runs(voiced):
        seg = midi[start:end]
        q = np.round(seg)
        bounds = np.flatnonzero(np.diff(q)) + 1
        last_note = None
        for a, b in zip(np.r_[0, bounds], np.r_[bounds, len(q)]):
            length = b - a
            if length < NOTE_MIN_FRAMES or q[a] == last_note:
                continue
            drift = abs(np.polyfit(np.arange(length), seg[a:b], 1)[0]) * (length - 1)
            if drift < NOTE_MAX_DRIFT:
                notes += 1
                last_note = q[a]
    return notes


def describe_contour(f0_hz: np.ndarray, onset_rate_hz: Optional[float] = None) -> Dict[str, Any]:
    """Tóm tắt đường F0 đã làm sạch thành các thuộc tính giai điệu."""
    f0 = np.asarray(f0_hz, dtype=np.float64)
    voiced = f0 > 0
    n = len(f0)
    out: Dict[str, Any] = {
        "contour_voiced_ratio": round(float(voiced.mean()) if n else 0.0, 3),
        "contour_median_hz": None, "pitch_range_semitones": None, "n_notes_est": 0,
        "contour_class": None, "melodic_class": None,
        "has_vibrato": False, "vibrato_rate_hz": None, "vibrato_extent_cents": None,
        "onset_rate_hz": None if onset_rate_hz is None else round(float(onset_rate_hz), 2),
    }
    if voiced.sum() < NOTE_MIN_FRAMES:
        return out
    midi = np.zeros_like(f0)
    midi[voiced] = _hz_to_midi(f0[voiced])
    vm = midi[voiced]
    p10, p90 = np.percentile(vm, [10, 90])
    span = float(p90 - p10)
    notes = count_notes(midi, voiced)
    has_vib, vib_rate, vib_extent = _vibrato(midi, voiced)

    t = np.flatnonzero(voiced) / FRAME_RATE
    slope = float(np.polyfit(t, vm, 1)[0]) if t[-1] > t[0] else 0.0
    change = slope * (t[-1] - t[0])
    steady_limit = 1.5 if has_vib else 1.0
    if span < steady_limit:
        contour = "steady"
    elif change >= 3.0:
        contour = "rising"
    elif change <= -3.0:
        contour = "falling"
    else:
        contour = "winding"
    if notes <= 1 and span < steady_limit:
        melodic = "single_note"
    elif notes <= 4:
        melodic = "few_notes"
    else:
        melodic = "melodic"

    out.update(
        contour_median_hz=round(float(_midi_to_hz(np.median(vm))), 2),
        pitch_range_semitones=round(span, 2), n_notes_est=int(notes),
        contour_class=contour, melodic_class=melodic,
        has_vibrato=bool(has_vib), vibrato_rate_hz=vib_rate, vibrato_extent_cents=vib_extent,
    )
    return out


def onset_rate(audio: np.ndarray, sr: int) -> float:
    """Số onset mỗi giây (mật độ nốt gảy/tách)."""
    onsets = librosa.onset.onset_detect(y=np.asarray(audio, dtype=np.float32), sr=sr, units="time")
    return float(len(onsets) / (len(audio) / sr)) if len(audio) else 0.0


def contour_features(
    audio: np.ndarray, sr: int, fmin_hz: float, fmax_hz: float, raw_f0_hz: Optional[np.ndarray] = None,
) -> Dict[str, Any]:
    """Toàn bộ trường đường-cao-độ cho một clip, sẵn sàng ghi vào metadata.

    raw_f0_hz: đường pYIN đã tính sẵn (từ estimate_f0_contour) để khỏi chạy pYIN lần hai.
    """
    raw = raw_f0_hz if raw_f0_hz is not None else estimate_f0_contour(audio, sr, fmin_hz, fmax_hz)[0]
    cleaned = clean_contour(raw)
    feats = describe_contour(cleaned, onset_rate(audio, sr))
    feats.update(
        f0_contour_hz=[round(float(x), 1) for x in cleaned],
        f0_fps=FRAME_RATE,
        f0_search_hz=[round(fmin_hz, 2), round(fmax_hz, 2)],
        features_version=FEATURES_VERSION,
        features_status="estimated",
    )
    return feats
