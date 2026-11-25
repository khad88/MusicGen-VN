"""Bước 3: Trích xuất đặc trưng âm học tự động.

- Ước lượng F0 bằng pYIN trên lưới 50 khung/giây (khớp token EnCodec của MusicGen).
- Lưu cả đường F0(t) đã làm sạch và các thuộc tính giai điệu (quãng, số nốt, hướng, rung):
  một clip 4 giây thường gồm nhiều nốt nên F0 trung vị không đủ mô tả clip.
- Lưu Spectral Centroid dạng số đo; không tự gán tính từ âm sắc.
- Cao độ là ước lượng; kỹ thuật diễn tấu cần được người nghe xác nhận.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

import numpy as np
import librosa

from .instruments import INSTRUMENTS, SAMPLE_RATE
from .pitch_features import contour_features, estimate_f0_contour


def extract_acoustic_features(
    seg_audio: np.ndarray,
    target_sr: int = SAMPLE_RATE,
    min_voiced_ratio: float = 0.25,
    fmin_note: Optional[str] = None,
    fmax_note: Optional[str] = None,
    instrument_id: str = "sao_truc",
) -> Optional[Dict[str, Any]]:
    """Ước lượng F0 (pYIN), đường F0(t), thuộc tính giai điệu và Spectral Centroid.

    Args:
        seg_audio: Mảng âm thanh 4 giây (float32).
        target_sr: Tần số lấy mẫu (Hz), mặc định 32 kHz.
        min_voiced_ratio: Tỷ lệ tối thiểu các khung có cao độ để giữ clip.
        fmin_note / fmax_note: Dải tìm F0; mặc định lấy theo hồ sơ nhạc cụ (preprocess/instruments.py).
        instrument_id: Mã nhạc cụ; không tự xác định kỹ thuật diễn tấu.

    Returns:
        Dictionary các thuộc tính âm học, hoặc None nếu đoạn âm thanh không rõ nốt.
    """
    profile = INSTRUMENTS.get(instrument_id, INSTRUMENTS["sao_truc"])
    fmin_hz = float(librosa.note_to_hz(fmin_note or profile["fmin"]))
    fmax_hz = float(librosa.note_to_hz(fmax_note or profile["fmax"]))

    # 1. pYIN một lần trên lưới 50 khung/giây; dùng cho cả số đo tóm tắt và đường F0(t)
    raw_f0, voiced, voiced_probs = estimate_f0_contour(seg_audio, target_sr, fmin_hz, fmax_hz)
    voiced_f0 = raw_f0[voiced]
    voiced_ratio = len(voiced_f0) / len(raw_f0) if len(raw_f0) > 0 else 0.0

    # Nếu tỷ lệ khung có cao độ quá thấp, loại bỏ đoạn này
    if voiced_ratio < min_voiced_ratio or len(voiced_f0) == 0:
        return None

    median_f0 = float(np.median(voiced_f0))
    std_f0 = float(np.std(voiced_f0))
    note_en = librosa.hz_to_note(median_f0)

    # Centroid là số đo phổ, không phải phép đo độ vang hoặc sự mượt mà.
    centroid = librosa.feature.spectral_centroid(y=seg_audio, sr=target_sr)
    mean_centroid = float(np.mean(centroid))

    features = {
        "f0_hz": round(median_f0, 2),
        "f0_std": round(std_f0, 2),
        "f0_p10_hz": round(float(np.percentile(voiced_f0, 10)), 2),
        "f0_p90_hz": round(float(np.percentile(voiced_f0, 90)), 2),
        "pitch_status": "estimated",
        "note_en": note_en,
        "voiced_ratio": round(voiced_ratio, 3),
        "mean_voiced_probability": round(float(np.mean(voiced_probs[voiced])), 3),
        "spectral_centroid_hz": round(mean_centroid, 2),
        "timbre_en": None,
        "timbre_vi": None,
        "timbre_status": "not_inferred",
        "technique_en": None,
        "technique_vi": None,
        "technique_status": "not_inferred",
    }
    # 2. Đường F0(t) đã làm sạch + thuộc tính giai điệu (đều là ước lượng)
    features.update(contour_features(seg_audio, target_sr, fmin_hz, fmax_hz, raw_f0_hz=raw_f0))
    features["rms_db"] = round(float(20 * np.log10(np.sqrt(np.mean(np.square(seg_audio))) + 1e-9)), 2)
    return features
