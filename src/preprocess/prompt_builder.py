"""Bước 4a: Khung mẫu mô tả văn bản phân cấp (Structured Prompt Builder).

- Ánh xạ cao độ quốc tế sang hệ thống xướng âm nốt nhạc Việt Nam.
- Sinh prompt mô tả chuẩn theo đúng cấu trúc Đề Xuất 1 (song ngữ EN và VI).
"""

from __future__ import annotations

from typing import Any, Dict, Tuple


# Từ điển chuyển đổi tên nốt quốc tế sang hệ thống xướng âm Việt Nam
NOTE_MAPPING_VI: Dict[str, str] = {
    "C": "Đô",
    "C#": "Đô thăng",
    "C♯": "Đô thăng",
    "Db": "Rê giáng",
    "D♭": "Rê giáng",
    "D": "Rê",
    "D#": "Rê thăng",
    "D♯": "Rê thăng",
    "Eb": "Mi giáng",
    "E♭": "Mi giáng",
    "E": "Mi",
    "F": "Fa",
    "F#": "Fa thăng",
    "F♯": "Fa thăng",
    "Gb": "Sol giáng",
    "G♭": "Sol giáng",
    "G": "Sol",
    "G#": "Sol thăng",
    "G♯": "Sol thăng",
    "Ab": "La giáng",
    "A♭": "La giáng",
    "A": "La",
    "A#": "La thăng",
    "A♯": "La thăng",
    "Bb": "Si giáng",
    "B♭": "Si giáng",
    "B": "Si",
}


def convert_note_to_vi(note_name: str) -> str:
    """Chuyển đổi tên nốt quốc tế (VD: 'C4', 'D♯2') sang xướng âm tiếng Việt ('Đô 4', 'Rê thăng 2')."""
    pitch_class = ""
    octave = ""
    for char in note_name:
        if char.isdigit():
            octave += char
        else:
            pitch_class += char
    vi_pitch = NOTE_MAPPING_VI.get(pitch_class, pitch_class)
    return f"{vi_pitch} {octave}".strip()


def build_prompts(
    features: Dict[str, Any],
    instrument_en: str = "Dan Bau",
    instrument_vi: str = "Đàn Bầu",
) -> Tuple[str, str, str]:
    """Sinh văn bản mô tả theo khung mẫu cấu trúc phân cấp của Đề Xuất 1.
    
    Args:
        features: Dict chứa các trường 'note_en', 'f0_hz', 'timbre_en', 'technique_en',...
        instrument_en: Tên tiếng Anh của nhạc cụ (mặc định: 'Dan Bau').
        instrument_vi: Tên tiếng Việt của nhạc cụ (mặc định: 'Đàn Bầu').
        
    Returns:
        Tuple chứa: (prompt_en, prompt_vi, note_vi).
    """
    note_en = features["note_en"]
    note_vi = convert_note_to_vi(note_en)
    f0_hz = features["f0_hz"]

    # Khung mẫu tiếng Anh chuẩn Đề Xuất 1
    prompt_en = (
        f"A clean solo recording of {instrument_en}, playing note {note_en} "
        f"({f0_hz:.1f} Hz) with a {features['timbre_en']} timbre and "
        f"{features['technique_en']} technique, traditional Vietnamese music style."
    )

    # Khung mẫu tiếng Việt
    prompt_vi = (
        f"Đoạn độc tấu {instrument_vi} nốt {note_vi} ({f0_hz:.1f} Hz) "
        f"với âm sắc {features['timbre_vi']} và kỹ thuật {features['technique_vi']}, "
        f"phong cách âm nhạc cổ truyền Việt Nam."
    )

    return prompt_en, prompt_vi, note_vi
