"""Bước 4a: Khung mẫu mô tả văn bản phân cấp (Structured Prompt Builder).

- Ánh xạ cao độ quốc tế sang hệ thống xướng âm nốt nhạc Việt Nam.
- Sinh prompt mô tả chuẩn theo đúng cấu trúc Đề Xuất 1 (song ngữ EN và VI).
"""

from __future__ import annotations

import math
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
    instrument_en: str = "Vietnamese bamboo flute",
    instrument_vi: str = "Sáo trúc",
) -> Tuple[str, str, str]:
    """Sinh văn bản mô tả theo khung mẫu cấu trúc phân cấp của Đề Xuất 1.
    
    Args:
        features: Dict chứa các trường 'note_en', 'f0_hz', 'timbre_en', 'technique_en',...
        instrument_en: Tên tiếng Anh của nhạc cụ (mặc định: 'Vietnamese bamboo flute').
        instrument_vi: Tên tiếng Việt của nhạc cụ (mặc định: 'Sáo trúc').
        
    Returns:
        Tuple chứa: (prompt_en, prompt_vi, note_vi).
    """
    note_en = features.get("note_en")
    note_vi = convert_note_to_vi(note_en) if note_en else ""
    f0_hz = features.get("f0_hz")
    # Tên nhạc cụ do người chạy cung cấp; chỉ mô tả số đo, không xác nhận cả câu nhạc là một nốt.
    prompt_en = f"A recording of {instrument_en}."
    prompt_vi = f"Âm thanh {instrument_vi}."
    if f0_hz is not None and math.isfinite(float(f0_hz)) and float(f0_hz) > 0:
        prompt_en += f" Estimated median pitch: {float(f0_hz):.1f} Hz"
        prompt_vi += f" Cao độ trung vị ước lượng: {float(f0_hz):.1f} Hz"
        if note_en:
            prompt_en += f" (nearest note: {note_en})"
            prompt_vi += f" (nốt gần nhất: {note_vi})"
        prompt_en += "."
        prompt_vi += "."
    # Chỉ đưa mô tả âm sắc/kỹ thuật vào caption khi có trạng thái đã được người nghe xác nhận.
    for field, en_label, vi_label in (("timbre", "Timbre", "Âm sắc"), ("technique", "Technique", "Kỹ thuật")):
        if features.get(f"{field}_status") == "reviewed":
            if features.get(f"{field}_en"):
                prompt_en += f" {en_label}: {features[f'{field}_en']}."
            if features.get(f"{field}_vi"):
                prompt_vi += f" {vi_label}: {features[f'{field}_vi']}."

    return prompt_en, prompt_vi, note_vi
