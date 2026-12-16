"""Mục tiêu cao độ mô tả bằng nốt: giữ nốt, luyến, rung, giai điệu nhiều nốt.

Đường mục tiêu là cao độ theo bán cung (số MIDI, có thể lẻ) trên lưới 100 điểm/giây.
Tên nốt nhận cả kiểu phương Tây ("C4", "A#3", "Bb3") lẫn hệ Hò – Xự – Xang – Xê – Cống như Web Studio
(Hò = C, Xự = D, Xang = F, Xê = G, Cống = A; có hoặc không dấu, ví dụ "Hò4", "xang3", "Cong5").
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

import librosa
import numpy as np

GRID_RATE = 100                      # điểm mục tiêu mỗi giây
GLIDE_HOLD, GLIDE_END = 0.15, 0.55   # luyến: giữ nốt đầu tới 15% thời lượng, trượt tới 55%, rồi giữ nốt sau
VIBRATO_CENTS, VIBRATO_RATE = 35.0, 5.5
PORTAMENTO_S = 0.04                  # giai điệu: thời gian trượt giữa hai nốt liền nhau

VN_NOTES = {"ho": "C", "xu": "D", "xang": "F", "xe": "G", "cong": "A"}


@dataclass
class PitchTarget:
    times: np.ndarray       # giây
    midi: np.ndarray        # bán cung (MIDI), cùng độ dài với times
    spec: str = ""

    def hz(self) -> np.ndarray:
        return 440.0 * 2.0 ** ((self.midi - 69.0) / 12.0)


def _plain(text: str) -> str:
    text = unicodedata.normalize("NFD", text.strip().lower()).replace("đ", "d")
    return "".join(c for c in text if unicodedata.category(c) != "Mn")


def note_to_midi(name: str) -> float:
    """'C4' / 'A#3' / 'Bb3' / 'Hò4' / 'xang3' -> số MIDI."""
    m = re.fullmatch(r"([a-z]+)(-?\d)", _plain(name))
    if m and m.group(1) in VN_NOTES:
        return float(librosa.note_to_midi(VN_NOTES[m.group(1)] + m.group(2)))
    try:
        return float(librosa.note_to_midi(name.strip()))
    except Exception as exc:  # librosa ném ParameterError
        raise ValueError(f"Không hiểu tên nốt: {name!r}") from exc


def _grid(duration: float) -> np.ndarray:
    return np.arange(int(round(duration * GRID_RATE))) / GRID_RATE


def build_target(spec: str, duration: float = 4.0) -> PitchTarget:
    """Dựng đường cao độ mục tiêu từ mô tả ngắn:

    - ``hold:C4``                 giữ một nốt
    - ``glide:C4>G4``             luyến từ nốt đầu sang nốt sau
    - ``vibrato:A4`` / ``vibrato:A4:50:6``   rung quanh nốt (biên độ cent, tần số Hz)
    - ``melody:C4/1,D4/1,F4/2``   giai điệu; số sau "/" là độ dài tương đối
    """
    if duration <= 0:
        raise ValueError("duration phải > 0")
    kind, _, arg = spec.partition(":")
    kind = kind.strip().lower()
    t = _grid(duration)
    u = t / duration
    if kind == "hold":
        midi = np.full_like(t, note_to_midi(arg))
    elif kind == "glide":
        a, sep, b = arg.partition(">")
        if not sep:
            raise ValueError("glide cần dạng glide:<nốt>><nốt>, ví dụ glide:C4>G4")
        ma, mb = note_to_midi(a), note_to_midi(b)
        frac = np.clip((u - GLIDE_HOLD) / (GLIDE_END - GLIDE_HOLD), 0.0, 1.0)
        midi = ma + (mb - ma) * frac          # tuyến tính theo bán cung = theo log tần số
    elif kind == "vibrato":
        parts = arg.split(":")
        cents = float(parts[1]) if len(parts) > 1 else VIBRATO_CENTS
        rate = float(parts[2]) if len(parts) > 2 else VIBRATO_RATE
        midi = note_to_midi(parts[0]) + cents / 100.0 * np.sin(2 * np.pi * rate * t)
    elif kind == "melody":
        notes = []
        for item in arg.split(","):
            name, _, length = item.partition("/")
            notes.append((note_to_midi(name), float(length) if length else 1.0))
        if not notes or any(n[1] <= 0 for n in notes):
            raise ValueError("melody cần ít nhất một nốt, độ dài > 0")
        edges = np.cumsum([0.0] + [n[1] for n in notes]) / sum(n[1] for n in notes) * duration
        idx = np.clip(np.searchsorted(edges, t, side="right") - 1, 0, len(notes) - 1)
        midi = np.array([notes[i][0] for i in idx], dtype=float)
        k = max(1, int(round(PORTAMENTO_S * GRID_RATE)))
        if len(midi) > k:                     # làm mềm chỗ đổi nốt (trượt ngắn)
            midi = np.convolve(np.pad(midi, (k // 2, k - 1 - k // 2), mode="edge"), np.ones(k) / k, mode="valid")
    else:
        raise ValueError(f"Kiểu mục tiêu không hỗ trợ: {kind!r} (hold, glide, vibrato, melody)")
    return PitchTarget(times=t, midi=np.asarray(midi, dtype=float), spec=spec)
