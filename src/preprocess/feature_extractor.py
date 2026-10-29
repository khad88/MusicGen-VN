"""Bước 3: Trích xuất đặc trưng âm học tự động.

- Ước lượng tần số cơ bản F0 bằng thuật toán pYIN (librosa.pyin).
- Lưu Spectral Centroid dạng số đo; không tự gán tính từ âm sắc.
- Cao độ là ước lượng; kỹ thuật diễn tấu cần được người nghe xác nhận.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

import numpy as np
import librosa


def extract_acoustic_features(
    seg_audio: np.ndarray,
    target_sr: int = 24000,
    min_voiced_ratio: float = 0.25,
    fmin_note: str = "C3",
    fmax_note: str = "C8",
    instrument_id: str = "sao_truc",
) -> Optional[Dict[str, Any]]:
    """Ước lượng F0 (pYIN), Trọng tâm phổ (Spectral Centroid) và Kỹ thuật diễn tấu.
    
    Args:
        seg_audio: Mảng âm thanh 4 giây (float32).
        target_sr: Tần số lấy mẫu (Hz).
        min_voiced_ratio: Tỷ lệ tối thiểu các khung thời gian có nốt nhạc (voiced frames).
        fmin_note: Giới hạn tìm kiếm dưới (mặc định C3 ~ 130.8 Hz cho sáo).
        fmax_note: Giới hạn tìm kiếm trên (mặc định C8 ~ 4186.0 Hz cho sáo).
        instrument_id: Mã nhạc cụ (mặc định sao_truc), không tự xác định kỹ thuật diễn tấu.
        
    Returns:
        Dictionary chứa các thuộc tính âm học hoặc None nếu đoạn âm thanh không rõ nốt.
    """
    # 1. Ước lượng F0 bằng thuật toán pYIN
    f0, voiced_flag, voiced_probs = librosa.pyin(
        seg_audio,
        fmin=librosa.note_to_hz(fmin_note),
        fmax=librosa.note_to_hz(fmax_note),
        sr=target_sr,
    )
    valid = voiced_flag & np.isfinite(f0)
    voiced_f0 = f0[valid]
    voiced_ratio = len(voiced_f0) / len(f0) if len(f0) > 0 else 0.0

    # Nếu tỷ lệ nốt quá thấp, loại bỏ đoạn này
    if voiced_ratio < min_voiced_ratio or len(voiced_f0) == 0:
        return None

    median_f0 = float(np.median(voiced_f0))
    std_f0 = float(np.std(voiced_f0))
    note_en = librosa.hz_to_note(median_f0)

    # Centroid là số đo phổ, không phải phép đo độ vang hoặc sự mượt mà.
    centroid = librosa.feature.spectral_centroid(y=seg_audio, sr=target_sr)
    mean_centroid = float(np.mean(centroid))

    return {
        "f0_hz": round(median_f0, 2),
        "f0_std": round(std_f0, 2),
        "f0_p10_hz": round(float(np.percentile(voiced_f0, 10)), 2),
        "f0_p90_hz": round(float(np.percentile(voiced_f0, 90)), 2),
        "pitch_status": "estimated",
        "note_en": note_en,
        "voiced_ratio": round(voiced_ratio, 3),
        "mean_voiced_probability": round(float(np.mean(voiced_probs[valid])), 3),
        "spectral_centroid_hz": round(mean_centroid, 2),
        "timbre_en": None,
        "timbre_vi": None,
        "timbre_status": "not_inferred",
        "technique_en": None,
        "technique_vi": None,
        "technique_status": "not_inferred",
    }
