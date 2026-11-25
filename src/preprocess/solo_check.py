"""Ước lượng clip có phải độc tấu một nhạc cụ đơn âm hay lẫn nhạc đệm / hòa âm.

Ý tưởng: với một nhạc cụ đơn âm (đàn bầu, sáo trúc), gần như toàn bộ năng lượng phổ ở khung có
cao độ nằm trên các bội số của F0. Nhạc đệm (đàn hòa âm, trống, giọng hát, nhạc cụ khác) đặt năng
lượng ra ngoài các vạch đó, nên tỉ lệ năng lượng hài âm (harmonic energy ratio) giảm.
Đây là heuristic: ngưỡng cần hiệu chỉnh bằng các nguồn đã được người nghe xác nhận là độc tấu.
"""

from __future__ import annotations

import numpy as np
import librosa

from .instruments import FRAME_RATE

N_FFT = 4096          # ~7,8 Hz/bin ở 32 kHz: đủ tách các hài âm của nốt từ ~110 Hz
MAX_FREQ = 8000.0
MAX_HARMONICS = 40
REL_WIDTH = 0.03      # nửa độ rộng cửa sổ quanh mỗi hài âm: 3% tần số (~±50 cent), tối thiểu 2 bin


def harmonic_ratio(audio: np.ndarray, sr: int, f0_contour_hz) -> float | None:
    """Tỉ lệ năng lượng nằm trên các hài âm của F0 trong các khung có cao độ (0–1). None nếu không đủ khung."""
    f0 = np.asarray(f0_contour_hz, dtype=np.float64)
    hop = sr // FRAME_RATE
    spec = np.abs(librosa.stft(np.asarray(audio, dtype=np.float32), n_fft=N_FFT, hop_length=hop, center=True)) ** 2
    freqs = librosa.fft_frequencies(sr=sr, n_fft=N_FFT)
    band = (freqs >= 50.0) & (freqs <= MAX_FREQ)
    bin_hz = freqs[1] - freqs[0]
    total_h, total_all = 0.0, 0.0
    for t in range(min(len(f0), spec.shape[1])):
        if f0[t] <= 0:
            continue
        frame = spec[:, t]
        energy = frame[band].sum()
        if energy <= 0:
            continue
        mask = np.zeros_like(band)
        for h in range(1, MAX_HARMONICS + 1):
            fh = h * f0[t]
            if fh > MAX_FREQ:
                break
            half = max(2 * bin_hz, REL_WIDTH * fh)
            mask |= (freqs >= fh - half) & (freqs <= fh + half)
        total_h += frame[mask & band].sum()
        total_all += energy
    return round(float(total_h / total_all), 4) if total_all > 0 else None   # float Python để ghi được JSON
