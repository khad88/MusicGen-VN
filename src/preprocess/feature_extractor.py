"""Bước 3: Trích xuất đặc trưng âm học tự động.

- Ước lượng tần số cơ bản F0 bằng thuật toán pYIN (librosa.pyin).
- Phân tích độ sáng/ấm của âm sắc qua Trọng tâm phổ (Spectral Centroid).
- Nhận diện kỹ thuật diễn tấu đặc thù của nhạc cụ (Đàn Bầu uốn cần / rung cần / ngân dài).
"""

from __future__ import annotations

from typing import Any, Dict, Optional

import numpy as np
import librosa


def extract_acoustic_features(
    seg_audio: np.ndarray,
    target_sr: int = 24000,
    min_voiced_ratio: float = 0.25,
    fmin_note: str = "C2",
    fmax_note: str = "C6",
) -> Optional[Dict[str, Any]]:
    """Ước lượng F0 (pYIN), Trọng tâm phổ (Spectral Centroid) và Kỹ thuật diễn tấu.
    
    Args:
        seg_audio: Mảng âm thanh 4 giây (float32).
        target_sr: Tần số lấy mẫu (Hz).
        min_voiced_ratio: Tỷ lệ tối thiểu các khung thời gian có nốt nhạc (voiced frames).
        fmin_note: Nốt giới hạn tần số dưới (mặc định C2 ~ 65.4 Hz).
        fmax_note: Nốt giới hạn tần số trên (mặc định C6 ~ 1046.5 Hz).
        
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
    voiced_f0 = f0[voiced_flag & ~np.isnan(f0)]
    voiced_ratio = len(voiced_f0) / len(f0) if len(f0) > 0 else 0.0

    # Nếu tỷ lệ nốt quá thấp, loại bỏ đoạn này
    if voiced_ratio < min_voiced_ratio or len(voiced_f0) == 0:
        return None

    median_f0 = float(np.median(voiced_f0))
    std_f0 = float(np.std(voiced_f0))
    note_en = librosa.hz_to_note(median_f0)

    # 2. Phân tích trọng tâm phổ (Spectral Centroid) - Đo độ sáng / ấm của âm sắc
    centroid = librosa.feature.spectral_centroid(y=seg_audio, sr=target_sr)
    mean_centroid = float(np.mean(centroid))

    if mean_centroid < 1500.0:
        timbre_en = "resonant warm"
        timbre_vi = "trầm ấm mộc mạc"
    elif mean_centroid <= 3000.0:
        timbre_en = "mellow resonant"
        timbre_vi = "ngân vang mượt mà"
    else:
        timbre_en = "bright harmonics"
        timbre_vi = "trong trẻo sáng rõ"

    # 3. Phân loại kỹ thuật diễn tấu đặc thù của Đàn Bầu dựa trên độ biến thiên cao độ
    # Cần uốn linh hoạt: độ dao động F0 cao thể hiện kỹ thuật uốn cần rung luyến
    if std_f0 > 25.0:
        technique_en = "slow pitch-bend"
        technique_vi = "uốn cần luyến láy đặc trưng"
    elif std_f0 > 10.0:
        technique_en = "vibrato"
        technique_vi = "rung cần ngân nga"
    else:
        technique_en = "sustained note"
        technique_vi = "ngân dài tự nhiên"

    return {
        "f0_hz": round(median_f0, 2),
        "f0_std": round(std_f0, 2),
        "note_en": note_en,
        "voiced_ratio": round(voiced_ratio, 3),
        "spectral_centroid_hz": round(mean_centroid, 2),
        "timbre_en": timbre_en,
        "timbre_vi": timbre_vi,
        "technique_en": technique_en,
        "technique_vi": technique_vi,
    }
