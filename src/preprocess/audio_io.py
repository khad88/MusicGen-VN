"""Bước 1: Trích xuất và chuẩn hóa tín hiệu âm thanh số.

- Tự động trích xuất âm thanh từ video/audio bằng FFmpeg.
- Resample về 32.000 Hz Mono (EnCodec của musicgen-small).
- Chuẩn hóa âm lượng ITU-R BS.1770-4 ở mức -16.0 LUFS và kiểm soát clipping.
"""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys

import numpy as np
import pyloudnorm as pyln
import librosa

# Tự động nạp imageio_ffmpeg nếu có sẵn
try:
    import imageio_ffmpeg
    FFMPEG_EXE = imageio_ffmpeg.get_ffmpeg_exe()
except ImportError:
    FFMPEG_EXE = "ffmpeg"


def extract_and_resample_audio(file_path: Path, target_sr: int = 32000) -> np.ndarray:
    """Trích xuất luồng âm thanh từ file video/audio, chuyển về Mono 32kHz dạng float32.
    
    Args:
        file_path: Đường dẫn tới file video (.mp4, .mkv) hoặc audio (.wav, .mp3).
        target_sr: Tần số lấy mẫu mục tiêu (mặc định 32000 Hz).
        
    Returns:
        Mảng numpy 1D float32 chứa dữ liệu âm thanh mono.
    """
    cmd = [
        FFMPEG_EXE,
        "-y",
        "-i", str(file_path),
        "-vn",                 # Bỏ video stream
        "-ac", "1",            # Trộn 2 kênh về Mono
        "-ar", str(target_sr), # Tần số lấy mẫu mục tiêu
        "-f", "f32le",         # Raw PCM 32-bit float
        "-"                    # Đẩy ra pipe stdout
    ]
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        raw_bytes, stderr = proc.communicate()
        if proc.returncode != 0:
            raise RuntimeError(f"Lỗi FFmpeg: {stderr.decode('utf-8', errors='ignore')}")
        audio = np.frombuffer(raw_bytes, dtype=np.float32)
        return audio
    except Exception as exc:
        print(f"[Cảnh báo] Lỗi FFmpeg ({exc}), chuyển sang đọc bằng librosa...", file=sys.stderr)
        audio, _ = librosa.load(str(file_path), sr=target_sr, mono=True)
        return audio.astype(np.float32)


def normalize_loudness(
    audio: np.ndarray,
    target_sr: int = 32000,
    target_lufs: float = -16.0,
) -> np.ndarray:
    """Chuẩn hóa âm lượng theo tiêu chuẩn phát thanh ITU-R BS.1770-4 (-16 LUFS).
    
    Args:
        audio: Mảng tín hiệu âm thanh float32.
        target_sr: Tần số lấy mẫu (Hz).
        target_lufs: Mức âm lượng chuẩn hóa (mặc định: -16.0 LUFS).
        
    Returns:
        Mảng tín hiệu âm thanh đã chuẩn hóa, đảm bảo biên độ cực đại <= 0.99 (chống vỡ âm).
    """
    meter = pyln.Meter(target_sr)
    try:
        loudness = meter.integrated_loudness(audio)
        if not np.isfinite(loudness) or loudness < -70.0:
            print("[Cảnh báo] Tín hiệu âm thanh quá nhỏ hoặc im lặng, bỏ qua đo LUFS.")
            return audio
        normalized = pyln.normalize.loudness(audio, loudness, target_lufs)
    except Exception as exc:
        print(f"[Cảnh báo] Không thể chuẩn hóa LUFS: {exc}. Dùng chuẩn hóa biên độ cực đại.")
        peak = np.max(np.abs(audio))
        if peak > 0:
            normalized = audio / peak * 0.95
        else:
            normalized = audio

    # Tránh hiện tượng clipping vượt ngưỡng [-1.0, 1.0]
    peak = np.max(np.abs(normalized))
    if peak > 0.99:
        normalized = normalized / peak * 0.99

    return normalized.astype(np.float32)
