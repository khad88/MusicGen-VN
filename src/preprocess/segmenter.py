"""Bước 2: Cắt phân đoạn âm thanh cố định & Lọc tĩnh lặng / Nhiễu.

- Sử dụng cơ chế cửa sổ trượt (Sliding Window): 4.0 giây (128.000 mẫu ở 32kHz).
- Độ trượt bước (Hop): 2.0 giây (gối đầu 50% giúp nhân đôi dữ liệu).
- Đo mức năng lượng RMS để lọc các đoạn khoảng lặng hoặc âm lượng quá nhỏ.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List

import numpy as np


@dataclass
class AudioSegment:
    """Đại diện cho một phân đoạn âm thanh 4 giây sau khi cắt lọc."""
    index: int
    start_sample: int
    start_time_s: float
    end_time_s: float
    duration_s: float
    audio: np.ndarray
    rms_energy: float


def segment_and_filter(
    audio: np.ndarray,
    target_sr: int = 32000,
    segment_duration: float = 4.0,
    hop_duration: float = 2.0,
    min_rms: float = 0.015,
) -> List[AudioSegment]:
    """Cắt âm thanh thành các đoạn 4.0s (bước trượt 2.0s), lọc bỏ đoạn tĩnh lặng.
    
    Args:
        audio: Mảng tín hiệu âm thanh float32.
        target_sr: Tần số lấy mẫu (Hz).
        segment_duration: Độ dài mỗi đoạn (giây, mặc định 4.0s).
        hop_duration: Độ dịch bước trượt (giây, mặc định 2.0s).
        min_rms: Ngưỡng năng lượng RMS tối thiểu.
        
    Returns:
        Danh sách các đối tượng AudioSegment đạt tiêu chuẩn chất lượng.
    """
    window_samples = int(segment_duration * target_sr)
    hop_samples = int(hop_duration * target_sr)
    total_samples = len(audio)

    valid_segments: List[AudioSegment] = []
    start_sample = 0
    seg_idx = 0

    while start_sample + window_samples <= total_samples:
        end_sample = start_sample + window_samples
        seg_audio = audio[start_sample:end_sample]

        # Tính năng lượng RMS của phân đoạn
        rms = float(np.sqrt(np.mean(seg_audio**2)))

        # Kiểm tra ngưỡng năng lượng tối thiểu (khử khoảng lặng)
        if rms >= min_rms:
            start_s = start_sample / target_sr
            end_s = end_sample / target_sr
            valid_segments.append(
                AudioSegment(
                    index=seg_idx,
                    start_sample=start_sample,
                    start_time_s=round(start_s, 2),
                    end_time_s=round(end_s, 2),
                    duration_s=segment_duration,
                    audio=seg_audio,
                    rms_energy=round(rms, 4),
                )
            )

        start_sample += hop_samples
        seg_idx += 1

    return valid_segments
