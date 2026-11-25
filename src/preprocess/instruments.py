"""Hồ sơ nhạc cụ dùng chung cho toàn pipeline (một nguồn sự thật duy nhất).

Dải tìm F0 (pYIN) được chọn theo âm vực nốt gốc thực tế của từng nhạc cụ, hẹp hơn dải cũ
(C2–C8) để pYIN ít nhảy quãng tám. Notebook huấn luyện nên đọc đường F0 đã xuất thay vì
tự chạy pYIN với dải khác.
"""

from __future__ import annotations

from typing import Dict, Tuple

import librosa

SAMPLE_RATE = 32_000      # EnCodec của facebook/musicgen-small chạy ở 32 kHz
FRAME_RATE = 50           # 50 khung EnCodec mỗi giây -> bước 640 mẫu ở 32 kHz

INSTRUMENTS: Dict[str, Dict[str, object]] = {
    "sao_truc": {
        "en": "Vietnamese bamboo flute", "vi": "Sáo trúc",
        "fmin": "G3", "fmax": "C7",            # ~196–2093 Hz
        "caption_names": (
            "the Vietnamese sao truc, a traditional bamboo flute",
            "a Vietnamese sao truc bamboo flute",
            "sao truc, a Vietnamese transverse bamboo flute",
        ),
    },
    "dan_bau": {
        "en": "Dan Bau", "vi": "Đàn Bầu",
        "fmin": "A2", "fmax": "C6",            # ~110–1047 Hz
        "caption_names": (
            "the Vietnamese dan bau, a traditional single-string zither (monochord)",
            "a Vietnamese dan bau monochord",
            "dan bau, a Vietnamese one-string zither",
        ),
    },
    "dan_tranh": {
        "en": "Dan Tranh", "vi": "Đàn Tranh",
        "fmin": "G2", "fmax": "C7",            # ~98–2093 Hz
        "caption_names": (
            "the Vietnamese dan tranh, a traditional zither with many strings",
            "a Vietnamese dan tranh zither",
            "dan tranh, a Vietnamese plucked zither",
        ),
    },
}

# Caption cố định đã dùng để huấn luyện run1/run2 (PROMPT_MODE="instrument"); giữ để tương thích.
LEGACY_CAPTIONS: Dict[str, str] = {
    "dan_bau": "A recording of the Vietnamese dan bau, a traditional single-string zither (monochord).",
    "dan_tranh": "A recording of the Vietnamese dan tranh, a traditional zither with many strings.",
    "sao_truc": "A recording of the Vietnamese sao truc, a traditional bamboo flute.",
}


def f0_search_range(instrument_id: str) -> Tuple[float, float]:
    """Dải tìm F0 (Hz) của nhạc cụ."""
    profile = INSTRUMENTS[instrument_id]
    return float(librosa.note_to_hz(profile["fmin"])), float(librosa.note_to_hz(profile["fmax"]))
